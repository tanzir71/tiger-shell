"""KDE Connect owns discovery, pairing, authentication and choice of transport."""
import asyncio
from contextlib import suppress
import re

from dbus_fast import DBusError, Message, MessageType

from .. import paths, settings
from ..controls import ControlError
from ..portal import require_unlocked

BUS = "org.kde.kdeconnect"
ROOT = "/modules/kdeconnect"
DAEMON = BUS + ".daemon"
DEVICE = BUS + ".device"
PROPERTIES = "org.freedesktop.DBus.Properties"
_DBUS = "org.freedesktop.DBus"
_MAIN = paths.CONFIG / "main-phone"
_BLUETOOTH = paths.CONFIG / "phone-bluetooth-configured"
_ID = re.compile(r"[A-Za-z0-9_]{1,64}")
_CODE = re.compile(r"[0-9A-F]{8}")
_lock = asyncio.Lock()
_dirty = asyncio.Event()
_host = None


def bind(host):
    global _host
    _host = host


def _path(key):
    if not isinstance(key, str) or not _ID.fullmatch(key):
        raise ControlError("Choose a phone in the list.")
    return ROOT + "/devices/" + key


async def _call(path, interface, method, signature="", body=None, *, destination=BUS):
    try:
        msg = Message(destination=destination, path=path, interface=interface, member=method,
                      signature=signature, body=body or [])
        reply = await asyncio.wait_for(_host.bus.call(msg), 5)
        if not reply or reply.message_type == MessageType.ERROR:
            raise ControlError("KDE Connect could not complete that request. Check the phone link.", 4)
        return reply.body[0] if reply.body else None
    except (OSError, DBusError, TimeoutError, EOFError) as error:
        raise ControlError("KDE Connect is unavailable. Sign in to Plasma and check the phone link.", 4) from error


async def _properties(path, interface):
    result = await _call(path, PROPERTIES, "GetAll", "s", [interface])
    return {name: value.value for name, value in result.items()}


async def _providers():
    providers = {}
    for line in await _call(ROOT, DAEMON, "linkProviders"):
        fields = line.split("|")
        if len(fields) in (2, 3) and fields[1].casefold() in ("lan", "bluetooth"):
            providers[fields[1].casefold()] = (fields[0], fields[1], fields[-1] != "disabled")
    return providers


async def _first_start():
    if _BLUETOOTH.exists():
        return
    provider = (await _providers()).get("bluetooth")
    if not provider:
        return
    if not provider[2]:
        await _call(ROOT, DAEMON, "setLinkProviderState", "sb", [provider[1], True])
        if not (await _providers()).get("bluetooth", ("", "", False))[2]:
            return
    settings.write_private(_BLUETOOTH, "1\n")


def _label(value):
    return "".join(c for c in str(value) if c.isprintable())[:90].strip()


async def _device(key, providers):
    path = _path(key)
    props = await _properties(path, DEVICE)
    if props.get("type") not in ("phone", "smartphone", "tablet"):
        return None
    online = bool(props.get("isReachable"))
    paired = bool(props.get("isPaired"))
    pending = ""
    if not paired and online:
        if props.get("isPairRequestedByPeer"):
            pending = "incoming"
        elif props.get("isPairRequested"):
            pending = "outgoing"
    code = props.get("verificationKey", "") if pending else ""
    names = props.get("activeProviderNames", [])
    links = [kind for kind, (label, ident, enabled) in providers.items()
             if enabled and online and (label in names or ident in names)]
    battery, charging = None, False
    if online and paired:
        with suppress(ControlError):
            info = await _properties(path + "/battery", DEVICE + ".battery")
            charge = info.get("charge", -1)
            if info.get("hasBattery") and 0 <= charge <= 100:
                battery, charging = charge, info.get("isCharging", False)
    return {"id": key, "name": _label(props.get("name", "")) or "Phone", "type": props["type"],
            "paired": paired, "reachable": online, "links": links, "battery": battery, "charging": charging,
            "request": pending, "code": code if _CODE.fullmatch(code) else ""}


def _remembered():
    try:
        key = _MAIN.read_text(encoding="ascii").strip()
        return key if _ID.fullmatch(key) else ""
    except FileNotFoundError:
        return ""


async def _snapshot():
    providers, desk, keys = await asyncio.gather(
        _providers(), _call(ROOT, DAEMON, "announcedName"), _call(ROOT, DAEMON, "devices", "bb", [False, False]))
    entries = await asyncio.gather(*(_device(key, providers) for key in keys if _ID.fullmatch(key)),
                                   return_exceptions=True)
    phones = sorted((item for item in entries if isinstance(item, dict)),
                    key=lambda row: (not row["request"], not row["paired"], not row["reachable"], row["name"]))
    paired = [item["id"] for item in phones if item["paired"]]
    selected = _remembered()
    main = selected if selected in paired else ""
    if not selected and len(paired) == 1:
        main = paired[0]
    for phone in phones:
        phone["main"] = main == phone["id"]
    return {"desk": _label(desk), "devices": phones, "main": main,
            "bluetooth": providers.get("bluetooth", ("", "", False))[2],
            "wifi": providers.get("lan", ("", "", False))[2]}


def _find(data, key, *, paired=False, online=False):
    phone = next((row for row in data["devices"] if row["id"] == key), None)
    if not phone or (paired and not phone["paired"]):
        raise ControlError("Choose a paired phone first." if paired else "Choose a phone in the list.", 4)
    if online and not phone["reachable"]:
        raise ControlError("The phone is offline. Check Wi-Fi or Bluetooth.", 4)
    return phone


def _describe(data):
    lines = []
    for device in data["devices"]:
        links = ["Wi-Fi" if kind == "lan" else "Bluetooth" for kind in device["links"]]
        state = ("main" if device["main"] else "paired") if device["paired"] else "not paired"
        link = " and ".join(links) or ("connected" if device["reachable"] else "offline")
        power = "" if device["battery"] is None else f", {device['battery']}%"
        lines.append(f"{device['name']}: {state}, {link}{power}")
    return "\n".join(lines) or "No phones found. Open KDE Connect on your phone."


async def state():
    async with _lock:
        try:
            data = await _snapshot()
            return {**data, "text": _describe(data)}
        except (OSError, ValueError) as error:
            raise ControlError("Check the main phone setting.", 1) from error


async def _pairing(action, data, args):
    phone = _find(data, args.get("id"), online=action not in ("forget", "main"))
    key = phone["id"]
    path = _path(key)
    if action in ("forget", "main"):
        if not phone["paired"]:
            raise ControlError("Choose a paired phone.")
        if action == "main":
            settings.write_private(_MAIN, key + "\n")
            return "Main phone saved."
        await _call(path, DEVICE, "unpair")
        if _remembered() == key:
            _MAIN.unlink(missing_ok=True)
        return "Phone forgotten."
    if phone["paired"]:
        raise ControlError("That phone is already paired.")
    if action == "pair":
        if phone["request"]:
            raise ControlError("Check the code on both screens first.")
        await _call(path, DEVICE, "requestPairing")
        return "Compare the code on both screens."
    if not phone["request"] or args.get("code") != phone["code"]:
        raise ControlError("The request changed. Compare the new code on both screens.")
    if action == "reject":
        await _call(path, DEVICE, "cancelPairing")
        return "Pairing cancelled."
    if phone["request"] != "incoming" or not phone["code"]:
        raise ControlError("Confirm the matching code on your phone.")
    await _call(path, DEVICE, "acceptPairing")
    return "Pairing accepted."


async def act(action, args):
    if action == "list" and not args:
        return {"ok": True, **await state()}
    if action not in ("pair", "accept", "reject", "forget", "main"):
        raise ControlError("Choose a phone and a pairing action.")
    async with _lock:
        try:
            await require_unlocked(_host.bus)
            data = await _snapshot()
            message = await _pairing(action, data, args)
            _dirty.set()
            return {"ok": True, "message": message}
        except (ValueError, OSError) as error:
            raise ControlError("Could not save the main phone setting.", 1) from error


async def watch():
    rules = (f"type='signal',sender='{BUS}',path_namespace='{ROOT}'",
             f"type='signal',sender='{_DBUS}',interface='{_DBUS}',member='NameOwnerChanged',arg0='{BUS}'")

    def changed(message):
        if message.message_type != MessageType.SIGNAL:
            return
        if ((message.interface == _DBUS and message.member == "NameOwnerChanged" and message.body[:1] == [BUS])
                or (message.path or "").startswith(ROOT) and message.interface in
                (DAEMON, DEVICE, DEVICE + ".battery", PROPERTIES)):
            _dirty.set()

    _host.bus.add_message_handler(changed)
    try:
        for rule in rules:
            await _call("/org/freedesktop/DBus", _DBUS, "AddMatch", "s", [rule], destination=_DBUS)
        _dirty.set()
        while True:
            await _dirty.wait()
            await asyncio.sleep(.15)
            _dirty.clear()
            async with _lock:
                with suppress(ControlError, OSError, ValueError):
                    await _first_start()
                    if not _remembered():
                        data = await _snapshot()
                        if data["main"]:
                            settings.write_private(_MAIN, data["main"] + "\n")
            _host.Changed("phone")
    finally:
        _host.bus.remove_message_handler(changed)
        for rule in rules:
            with suppress(ControlError):
                await _call("/org/freedesktop/DBus", _DBUS, "RemoveMatch", "s", [rule], destination=_DBUS)
