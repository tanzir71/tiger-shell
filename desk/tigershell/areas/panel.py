"""Collect read-only status for the Plasma control centre on demand."""
import asyncio
from pathlib import Path
import re

from .. import paths
from ..controls import ControlError
from . import stick

_host = None
_TILES = ("wifi", "bluetooth", "vpn", "sound.mic")
_RANGES = ("screen.brightness", "sound.volume")
_BUTTONS = ("wifi.normal", "networks.panel", "stick.space", "stick.backup", "power.lock", "power.sleep",
            "power.logout", "power.off")


def bind(host):
    global _host
    _host = host


def cards(text):
    result = []
    for entry in re.split(r"(?m)^\s*Interface\s+", text)[1:]:
        name = entry.splitlines()[0].strip()
        if not re.fullmatch(r"[A-Za-z0-9_.:-]{1,15}", name):
            continue
        kind = re.search(r"(?m)^\s*type\s+(\S+)", entry)
        listening = bool(kind and kind[1] == "monitor")
        connected = bool(re.search(r"(?m)^\s*ssid\s+\S", entry))
        if not connected:
            try:
                connected = (Path("/sys/class/net") / name / "operstate").read_text().strip() == "up"
            except OSError:
                pass
        label = "Listening, cannot browse" if listening else "Online" if connected else "Not connected"
        if kind and kind[1] == "AP":
            label = "Sharing a connection"
        result.append({"name": name, "listening": listening, "text": label})
    return result


def _read(key):
    item = _host.controls.entry(key)
    data = {name: item[name] for name in ("title", "min", "max", "step", "unit", "values") if name in item}
    data.update(_host.controls.why(key))
    if key in _TILES + _RANGES + ("wifi.cards",):
        try:
            data.update(_host.controls.get(key))
        except (OSError, ValueError, ControlError) as error:
            data.update(error=str(error), text="Unavailable")
    return key, data


async def state():
    keys = _TILES + _RANGES + _BUTTONS + ("wifi.cards",)
    values = dict(await asyncio.gather(*(asyncio.to_thread(_read, key) for key in keys)))
    try:
        storage = await asyncio.to_thread(stick.state)
    except ControlError as error:
        storage = {"live": False, "saved": False, "label": "Unavailable", "usage": str(error)}
    xray = False
    if "xray" in _host.areas.modules:
        try:
            xray = bool((await _host.areas.call("xray")).get("enabled"))
        except ControlError:
            pass
    adapters = cards(values["wifi.cards"].pop("value", ""))
    values["wifi.cards"].pop("text", None)
    return {"controls": values, "cards": adapters,
            "stick": storage, "xray": xray,
            "canBackup": storage["live"] and storage.get("mode") != "Touch nothing" and (paths.UI / "Stick.qml").is_file()}


async def act(action, args):
    if action == "indicators" and not args:
        # The bar needs one adapter status, not every slider and switch.
        _, info = await asyncio.to_thread(_read, "wifi.cards")
        for adapter in cards(info.get("value", "")):
            if adapter["listening"]:
                path = Path("/sys/class/net") / adapter["name"] / "device"
                usb = any(p.name.startswith("usb") for p in path.resolve().parents)
                return {"listening": "USB adapter" if usb else "Wi-Fi card"}
        return {"listening": ""}
    raise ControlError("Use Set with the control id to make a change.")


async def watch():
    # Refresh an open panel on a NetworkManager change. Never poll the adapters.
    from dbus_fast import BusType, Message, MessageType
    from dbus_fast.aio import MessageBus
    bus = await MessageBus(bus_type=BusType.SYSTEM).connect()
    rule = ("type='signal',sender='org.freedesktop.NetworkManager',"
            "interface='org.freedesktop.DBus.Properties',member='PropertiesChanged',"
            "path='/org/freedesktop/NetworkManager'")

    def changed(message):
        if (message.message_type == MessageType.SIGNAL and message.member == "PropertiesChanged"
                and message.path == "/org/freedesktop/NetworkManager"):
            _host.Changed("panel")

    try:
        bus.add_message_handler(changed)
        await bus.call(Message(destination="org.freedesktop.DBus", path="/org/freedesktop/DBus",
                               interface="org.freedesktop.DBus", member="AddMatch", signature="s", body=[rule]))
        await bus.wait_for_disconnect()
    finally:
        bus.disconnect()
