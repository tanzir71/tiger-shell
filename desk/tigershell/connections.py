"""Read desktop connection metadata from NetworkManager and BlueZ, never their secrets."""
import asyncio
from datetime import datetime
import json
import re
from uuid import UUID

from .controls import ControlError
from .portal import _call
from .run import run

NM = "org.freedesktop.NetworkManager"
BLUEZ = "org.bluez"
MANAGER = "org.freedesktop.DBus.ObjectManager"
PROFILE = NM + ".Settings.Connection"
DEVICE = BLUEZ + ".Device1"
_WIFI = "802-11-wireless"


def properties(props):
    return {key: v.value for key, v in props.items()}


def _mac(value):
    if isinstance(value, (bytes, list, bytearray)):
        value = bytes(value).hex(":")
    if isinstance(value, str) and re.fullmatch(r"(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}", value):
        return value.upper()
    return ""


def last_used(timestamp):
    try:
        return datetime.fromtimestamp(timestamp).strftime("%d %b %Y, %H:%M") if timestamp else "No date yet"
    except (OverflowError, TypeError, ValueError, OSError):
        return "No date yet"


def activation(uid):
    """Use this boot's latest matching start, never the autoconnect preference."""
    try:
        uid = str(UUID(uid))
    except (TypeError, ValueError, AttributeError):
        return None
    pattern = r"(?:auto-activating connection|Activation: starting connection) .*\(" + uid + r"\)$"
    result = run(["journalctl", "--boot", "--unit=NetworkManager.service", "--quiet", "--no-pager",
                  "--output=json", "--output-fields=MESSAGE", "--lines=2", "--grep=" + pattern], timeout=2)
    if not result.ok:
        return None
    try:
        entries = sorted((int(item["__REALTIME_TIMESTAMP"]), item["MESSAGE"])
                         for item in map(json.loads, result.output.splitlines()))
        if not entries or "Activation: starting connection" not in entries[-1][1]:
            return None
        start = entries[-1][0]
        automatic = (len(entries) == 2 and "auto-activating connection" in entries[0][1]
                     and start - entries[0][0] < 2_000_000)
        return datetime.fromtimestamp(start / 1e6).strftime("%H:%M"), automatic
    except (OSError, KeyError, TypeError, ValueError, OverflowError):
        return None


async def _profile(bus, path, active, nearby):
    try:
        # GetSettings omits secrets, unlike GetSecrets. Do not save the settings blob.
        settings, = await _call(bus, NM, path, PROFILE, "GetSettings")
    except ControlError:
        return None  # A private profile or one that was just removed.
    base = properties(settings.get("connection", {}))
    kind = base.get("type")
    if kind not in (_WIFI, "vpn", "wireguard"):
        return None
    try:
        uid = str(UUID(base["uuid"]))
    except (KeyError, ValueError):
        return None
    info = {"id": uid, "name": base.get("id", "Connection"), "kind": "vpn", "active": uid in active,
            "last": last_used(base.get("timestamp"))}
    if kind != _WIFI:
        return info
    radio = properties(settings.get(_WIFI, {}))
    ssid = bytes(radio.get("ssid", b""))
    if not ssid or radio.get("mode", "infrastructure") != "infrastructure":
        return None
    info.update(kind="wifi", ssid=ssid, locked=_WIFI + "-security" in settings,
                auto=base.get("autoconnect", True),
                priority=base.get("autoconnect-priority", 0), pinned=_mac(radio.get("bssid")),
                bound=bool(base.get("interface-name") or radio.get("mac-address")),
                current=active.get(uid, ""), nearby=nearby.get(ssid, {}))
    return info


async def profiles(bus, temporary=False, *, overview=None):
    objects, = await _call(bus, NM, "/org/freedesktop", MANAGER, "GetManagedObjects")
    nearby, addresses, active, locks, sessions = {}, {}, {}, {}, {}
    locations = {}
    wired = None
    # Use only NetworkManager's existing list. No requests for a wireless scan.
    for path, interfaces in objects.items():
        if NM + ".AccessPoint" in interfaces:
            ap = properties(interfaces[NM + ".AccessPoint"])
            mac = _mac(ap.get("HwAddress"))
            if mac:
                addresses[path] = mac
                if "Flags" in ap:
                    locks[mac] = bool(ap["Flags"] & 1 or ap.get("WpaFlags") or ap.get("RsnFlags"))
                nearby.setdefault(bytes(ap.get("Ssid", b"")), {})[mac] = ap.get("Strength", 0)
    for path, interfaces in objects.items():
        if NM + ".Device.Wireless" in interfaces:
            radio = properties(interfaces[NM + ".Device.Wireless"])
            for access in radio.get("AccessPoints", []):
                if access in addresses:
                    locations[addresses[access]] = path, access
        if NM + ".Connection.Active" not in interfaces:
            continue
        status = properties(interfaces[NM + ".Connection.Active"])
        if status.get("State") != 2:  # NM_ACTIVE_CONNECTION_STATE_ACTIVATED
            continue
        access = status.get("SpecificObject")
        for dev in status.get("Devices", []):
            wifi = objects.get(dev, {}).get(NM + ".Device.Wireless")
            if wifi:
                access = properties(wifi).get("ActiveAccessPoint", access)
        active[status.get("Uuid")] = addresses.get(access, "")
        sessions[status.get("Uuid")] = path
        if status.get("Type") == "802-3-ethernet":
            wired = {"id": status.get("Uuid"), "session": path}
    if overview is not None:
        overview.update(hasWifi=any(NM + ".Device.Wireless" in i for i in objects.values()),
                        wifiCount=sum(bool(name) for name in nearby), wired=wired)
    rows = []
    for path, interfaces in objects.items():
        if PROFILE not in interfaces:
            continue
        flags = properties(interfaces[PROFILE])
        if flags.get("Flags", 0) & 6 or not temporary and (flags.get("Unsaved") or flags.get("Flags", 0) & 1):
            continue  # Never promote an in-memory, generated or volatile connection to disk.
        item = await _profile(bus, path, active, nearby)
        if item:
            item["session"] = sessions.get(item["id"])
            item["locks"] = {mac: locks.get(mac) for mac in item.get("nearby", {})}
            item["locations"] = {mac: locations[mac] for mac in item.get("nearby", {}) if mac in locations}
            item["connected"] = set(active.values()).intersection(item.get("nearby", {}))
            rows.append(item)
    return rows


async def bluetooth(bus, *, overview=None):
    objects, = await _call(bus, BLUEZ, "/", MANAGER, "GetManagedObjects")
    if overview is not None:
        overview["hasBluetooth"] = any(BLUEZ + ".Adapter1" in i for i in objects.values())
    rows = []
    for path, interfaces in objects.items():
        if DEVICE not in interfaces:
            continue
        device = properties(interfaces[DEVICE])
        if not device.get("Paired") or device.get("Blocked"):
            continue
        host = properties(objects.get(device.get("Adapter"), {}).get(BLUEZ + ".Adapter1", {}))
        adapter, remote = _mac(host.get("Address")), _mac(device.get("Address"))
        if not adapter or not remote:
            continue
        icon = device.get("Icon", "")
        kind = {"phone": "Phone", "audio-headset": "Headset", "audio-headphones": "Headphones",
                "input-mouse": "Mouse", "input-keyboard": "Keyboard"}.get(icon, "Bluetooth device")
        rows.append({"id": adapter + "/" + remote, "kind": kind, "path": path,
                     "charge": properties(interfaces.get(BLUEZ + ".Battery1", {})).get("Percentage"),
                     "name": device.get("Alias") or device.get("Name") or kind,
                     "active": device.get("Connected", False), "powered": host.get("Powered", False)})
    return rows


async def modify(profile, router, auto, priority, *, temporary=False):
    """Apply the router constraint and adapter independence in a single profile update."""
    if router and not _mac(router):
        raise ControlError("Check the router address.", 1)
    if not router and auto:
        raise ControlError("Choose a router before enabling automatic connections.", 1)
    if (not profile["bound"] and profile["pinned"] == router and
            profile["auto"] == auto and profile["priority"] == priority):
        return
    args = ["nmcli", "connection", "modify", *(["--temporary"] if temporary else []), "uuid", profile["id"],
            "connection.interface-name", "", _WIFI + ".mac-address", "",
            _WIFI + ".bssid", router, "connection.autoconnect", "yes" if auto else "no",
            "connection.autoconnect-priority", str(priority)]
    result = await asyncio.to_thread(run, args)
    if not result.ok:
        raise ControlError("NetworkManager could not save this profile. Check your connection permissions.", 1)
    profile.update(bound=False, pinned=router, auto=auto, priority=priority)


async def connect(profile, router):
    if not _mac(router) or router not in profile["nearby"]:
        raise ControlError("That router is no longer in range.", 1)
    args = ["nmcli", "--wait", "18", "connection", "up", "uuid", profile["id"], "ap", router]
    result = await asyncio.to_thread(run, args, timeout=20)
    if not result.ok:
        raise ControlError("Could not join that router. Check the network in Plasma.", 1)


async def join_open_once(bus, profile, router):
    """Keep a locked profile intact when its owner explicitly accepts an open alternative."""
    import os
    import pwd
    from dbus_fast import Variant

    location = profile["locations"].get(router)
    if not location or profile["locks"].get(router) is not False or not _mac(router):
        raise ControlError("Check the router and its lock again.")
    user = pwd.getpwuid(os.getuid()).pw_name
    options = {"persist": Variant("s", "volatile")}
    settings = {
        "connection": {"id": Variant("s", profile["name"]), "type": Variant("s", _WIFI),
                       "permissions": Variant("as", [f"user:{user}:"]), "autoconnect": Variant("b", False)},
        _WIFI: {"ssid": Variant("ay", profile["ssid"]), "bssid": Variant("ay", bytes.fromhex(router.replace(":", ""))),
                "mode": Variant("s", "infrastructure")},
    }
    try:
        await _call(bus, NM, "/org/freedesktop/NetworkManager", NM, "AddAndActivateConnection2",
                    "a{sa{sv}}ooa{sv}", [settings, *location, options])
    except (ControlError, TimeoutError) as error:
        raise ControlError("Could not join this router. The saved connection is unchanged.") from error
