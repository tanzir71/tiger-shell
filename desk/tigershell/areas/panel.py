"""Collect read-only status for the Plasma control centre on demand."""
import asyncio
from pathlib import Path
import re

from .. import paths
from ..controls import ControlError
from . import stick

_host = None
_sys = Path("/sys/class")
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
        if name in (".", "..") or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,15}", name):
            continue
        kind = re.search(r"(?m)^\s*type\s+(\S+)", entry)
        listening = bool(kind and kind[1] == "monitor")
        connected = bool(re.search(r"(?m)^\s*ssid\s+\S", entry))
        if not connected:
            try:
                connected = (_sys / "net" / name / "operstate").read_text().strip() == "up"
            except OSError:
                pass
        label = "Listening, cannot browse" if listening else "Online" if connected else "Not connected"
        if kind and kind[1] == "AP":
            label = "Sharing a connection"
        device = (_sys / "net" / name / "device").resolve()
        usb = any(p.name.startswith("usb") for p in device.parents)
        result.append({"name": name, "label": "USB adapter" if usb else "Built in",
                       "listening": listening, "text": label})
    return result


def _read(key, present=None):
    item = _host.controls.entry(key)
    data = {name: item[name] for name in ("title", "min", "max", "step", "unit", "values") if name in item}
    data.update(_host.controls.why(key))
    if present is not None and key in ("wifi", "bluetooth") and key not in present:
        data["error"] = "No adapter found."
    elif key in _TILES + _RANGES + ("wifi.cards",):
        try:
            data.update(_host.controls.get(key))
        except (OSError, ValueError, ControlError) as error:
            data.update(error=str(error))
    return key, data


def _read_sys(path):
    try:
        return path.read_text().strip()
    except OSError:
        return ""


def _hardware():
    """Use the kernel's local device and rfkill state, including powered-down radios."""
    present, blocked = set(), {}
    for radio in (_sys / "rfkill").glob("rfkill*"):
        key = {"wlan": "wifi", "bluetooth": "bluetooth"}.get(_read_sys(radio / "type"))
        if not key:
            continue
        present.add(key)
        if _read_sys(radio / "hard") == "1":
            blocked[key] = "hard"
        elif _read_sys(radio / "soft") == "1":
            blocked.setdefault(key, "soft")
    if any((_sys / "bluetooth").glob("hci*")):
        present.add("bluetooth")
    for port in (_sys / "net").glob("*"):
        if (port / "wireless").exists() or (port / "phy80211").exists():
            present.add("wifi")
        elif (port / "device").exists() and _read_sys(port / "type") == "1":
            present.add("wired")
            if _read_sys(port / "carrier") == "1":
                present.add("connected")
    return present, blocked


def _drive_note():
    # Only count kernel entries. Never open a disk or claim it is unmounted without checking.
    disks = [p for p in (_sys / "block").glob("*") if (p / "device").exists()
             and not (p / "partition").exists() and _read_sys(p / "removable") == "0"
             and not any(d.name.startswith("usb") for d in p.resolve().parents)]
    count = len(disks)
    note = f"{count} drive{'s' if count != 1 else ''} found in this computer."
    mounted = _read_sys(Path("/proc/self/mountinfo"))
    if mounted and count:
        devices = {m.split()[2] for m in mounted.splitlines()}
        for disk in disks:
            for part in [disk, *disk.glob(disk.name + "*")]:
                if _read_sys(part / "dev") in devices or any((part / "holders").glob("*")):
                    return note
        note += " None opened."
    return note


def _tiles(values, present, blocked, networks):
    tiles = []
    if "wired" in present:
        online = "connected" in present
        tiles.append({"key": "networks.panel", "title": "Wired", "icon": "network",
                      "active": online, "subtitle": "Connected" if online else "Not connected"})
    for key, icon, group in (("wifi", "wifi-high", "wifi"), ("bluetooth", "bluetooth", "devices"),
                             ("vpn", "shield-check", "vpns"), ("sound.mic", "microphone", "")):
        if key in ("wifi", "bluetooth") and key not in present:
            continue
        if "error" in values[key] and not blocked.get(key):
            continue
        enabled = values[key].get("value") == "on"
        if group:
            name = next((r["name"] for r in networks.get(group, []) if r["active"]), "")
            subtitle = (name or "Not connected") if enabled else "Off"
        else:
            subtitle = "On" if enabled else "Muted"
        if not enabled:
            icon = {"wifi": "wifi-slash", "bluetooth": "bluetooth-slash",
                    "sound.mic": "microphone-slash"}.get(key, icon)
        tiles.append({"key": key, "title": values[key]["title"], "icon": icon,
                      "active": enabled, "subtitle": subtitle})
    return tiles


async def state():
    present, blocked = await asyncio.to_thread(_hardware)
    keys = _TILES + _RANGES + _BUTTONS + ("wifi.cards",)
    values = dict(await asyncio.gather(*(asyncio.to_thread(_read, key, present) for key in keys)))
    try:
        storage = await asyncio.to_thread(stick.state)
    except ControlError as error:
        storage = {"live": False, "saved": False, "label": "Storage", "usage": str(error)}
    if storage.get("mode") == "Touch nothing":
        storage["note"] = await asyncio.to_thread(_drive_note)
    try:
        networks = await _host.areas.call("networks")
    except ControlError:
        networks = {}
    xray = False
    if "xray" in _host.areas.modules:
        try:
            xray = (await _host.areas.call("xray", "show")).get("value") == "on"
        except ControlError:
            pass
    adapters = await asyncio.to_thread(cards, values["wifi.cards"].pop("value", ""))
    values["wifi.cards"].pop("text", None)
    return {"controls": values, "cards": adapters, "blocked": blocked,
            "tiles": _tiles(values, present, blocked, networks),
            "sliders": [k for k in _RANGES if "error" not in values[k]],
            "stick": storage, "xray": xray,
            "canBackup": storage["live"] and storage.get("mode") != "Touch nothing" and (paths.UI / "Stick.qml").is_file()}


async def act(action, args):
    if action == "indicators" and not args:
        # The bar needs one adapter status, not every slider and switch.
        _, info = await asyncio.to_thread(_read, "wifi.cards")
        adapters = cards(info.get("value", ""))
        for adapter in adapters:
            if adapter["listening"]:
                return {"listening": "USB adapter" if adapter["label"] == "USB adapter" else "Wi-Fi card",
                        "onlyCard": adapter["name"] if len(adapters) == 1 else ""}
        return {"listening": ""}
    raise ControlError("Use Set with the control id to make a change.")


async def watch():
    # Refresh on NetworkManager changes. Only a pending radio switch needs a timer.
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
