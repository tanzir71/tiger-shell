"""Publish named, non-administrative controls to paired phones. No command text crosses the link."""
import asyncio
from contextlib import suppress
import json
import re
import time

from dbus_fast import MessageType

from ..cli import Request
from ..controls import ControlError
from ..portal import require_unlocked
from ..run import arguments, interactive
from . import capture, phone

_INTERFACE = phone.DEVICE + ".runcommand"
_PATH = re.compile(phone.ROOT + r"/devices/([A-Za-z0-9_]{1,64})/runcommand")
_GUIDE = "Restart the stick and choose Leave no trace at the start menu."
_MENU = {
    "lock": ("Lock", ("power.lock",)),
    "theme": ("Next theme", ("look.theme",)),
    "arrange": ("Arrange windows", ("desk.arrange",)),
    "capture": ("Capture screen and send", ("capture.screen", "phone.confirm")),
    "ring": ("Ring the desk", ("desk.ring",)),
    "temporary": (_GUIDE, ()),
}
_dirty = asyncio.Event()
_cooldown = {}


def bind(host):
    global _host
    _host = host


def refresh():
    _dirty.set()


def _menu():
    entries = _host.controls.entries
    return {key: label for key, (label, ids) in _MENU.items()
            if all(name in entries and entries[name]["admin"] is False for name in ids)}


def state():
    return {"commands": _menu()}


def act(action, args):
    raise ControlError("Choose a quick command on a paired phone.")


async def _publish():
    while True:
        await _dirty.wait()
        _dirty.clear()
        try:
            keys = await phone._call(phone.ROOT, phone.DAEMON, "devices", "bb", [True, True])
        except ControlError:
            continue
        for key in keys:
            with suppress(ControlError):
                path = await phone.authorized(key, "commands")
                names = _menu()
                if not await phone._call(path, phone.DEVICE, "hasPlugin", "s", ["kdeconnect_share"]):
                    names.pop("capture", None)
                await phone._call(path + "/runcommand", _INTERFACE, "setDeskCommands", "s", [json.dumps(names)])


async def _run(peer, key):
    if key not in _menu():
        return
    await phone.authorized(peer, "commands")
    if key == "temporary":
        await _host.notice("commands", "Leave no trace", _GUIDE)
        return
    if key not in ("ring", "lock"):
        await require_unlocked(_host.bus)
    if key == "capture":
        await phone.authorized(peer, "files")
        command = arguments(_host.controls.entry("phone.confirm")["set"])
        result = await asyncio.wait_for(interactive(command), 30)
        if not result.ok:
            return
        await require_unlocked(_host.bus)
        await phone.authorized(peer, "commands")
        await phone.authorized(peer, "files")
        capture.start("screen", peer)
        _host.Changed("capture")
        return
    name = _MENU[key][1][0]
    value = ""
    if key == "theme":
        options = [option["id"] for option in _host.controls.entries[name]["options"]]
        current = (await _host.dispatch(Request("Get", (name,), 7)))["value"]
        value = options[(options.index(current) + 1) % len(options)] if current in options else options[0]
    await _host.dispatch(Request("Set", (name, value), 7))


async def watch():
    requests = asyncio.Queue(maxsize=8)

    def signal(message):
        if (message.message_type != MessageType.SIGNAL or message.interface != _INTERFACE
                or message.member != "DeskCommand" or message.signature != "s" or requests.full()):
            return
        match = _PATH.fullmatch(message.path or "")
        if match and message.body[0] in _MENU:
            requests.put_nowait((message.sender, match[1], message.body[0], time.monotonic()))

    _host.bus.add_message_handler(signal)
    worker = asyncio.create_task(_publish())
    refresh()
    try:
        while True:
            sender, peer, key, sent = await requests.get()
            try:
                if time.monotonic() - sent > 3 or not await phone.from_daemon(sender):
                    continue
                if _cooldown.get(key, 0) > sent:
                    continue
                _cooldown[key] = sent + (30 if key == "capture" else 2)
                await _run(peer, key)
            except TimeoutError:
                await _host.notice("commands", "Request expired", "No picture was sent.")
            except (ControlError, OSError, ValueError) as error:
                await _host.notice("commands", "Quick command stopped", str(error))
    finally:
        _host.bus.remove_message_handler(signal)
        worker.cancel()
        await asyncio.gather(worker, return_exceptions=True)
        _cooldown.clear()
