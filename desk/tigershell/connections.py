"""Read desktop connection metadata from NetworkManager and BlueZ, never their secrets."""
import asyncio
from datetime import datetime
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
    info.update(kind="wifi", ssid=ssid, auto=base.get("autoconnect", True),
                priority=base.get("autoconnect-priority", 0), pinned=_mac(radio.get("bssid")),
                bound=bool(base.get("interface-name") or radio.get("mac-address")),
                current=active.get(uid, ""), nearby=nearby.get(ssid, {}))
    return info


async def profiles(bus, temporary=False):
    objects, = await _call(bus, NM, "/org/freedesktop", MANAGER, "GetManagedObjects")
    nearby, addresses, active = {}, {}, {}
    # Use only NetworkManager's existing list. No requests for a wireless scan.
    for path, interfaces in objects.items():
        if NM + ".AccessPoint" in interfaces:
            ap = properties(interfaces[NM + ".AccessPoint"])
            mac = _mac(ap.get("HwAddress"))
            if mac:
                addresses[path] = mac
                nearby.setdefault(bytes(ap.get("Ssid", b"")), {})[mac] = ap.get("Strength", 0)
    for interfaces in objects.values():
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
    rows = []
    for path, interfaces in objects.items():
        if PROFILE not in interfaces:
            continue
        flags = properties(interfaces[PROFILE])
        if flags.get("Flags", 0) & 6 or not temporary and (flags.get("Unsaved") or flags.get("Flags", 0) & 1):
            continue  # Never promote an in-memory, generated or volatile connection to disk.
        item = await _profile(bus, path, active, nearby)
        if item:
            rows.append(item)
    return rows


async def bluetooth(bus):
    objects, = await _call(bus, BLUEZ, "/", MANAGER, "GetManagedObjects")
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
