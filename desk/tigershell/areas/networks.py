"""Bind automatic Wi-Fi connections to previously approved routers."""
import asyncio
from copy import deepcopy
from datetime import datetime
import json
from time import time

from dbus_fast import BusType, Message, MessageType
from dbus_fast.aio import MessageBus

from .. import connections as net, paths, settings, wifi as wireless
from ..controls import ControlError
from ..portal import _call, require_unlocked
from ..run import run
from . import stick

_FILE = paths.STATE / "networks.json"
_host = _bus = _prefs = _previous = None
_lock = asyncio.Lock()
_dirty = asyncio.Event()
_asked = set()
_attempted = set()
_connected = set()
_connected_at = {}
_sessions = {}
_audio_ready = False
_notices = {}
_snapshot = None
_portal_notice = None


def bind(host):
    global _host
    _host = host


def system_bus():
    return _bus


def _temporary():
    session = stick.state()
    return session["live"] and not session["saved"]


def _load():
    if _temporary() or not _FILE.is_file():
        return {"wifi": {}, "devices": {}}
    data = json.loads(_FILE.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not all(isinstance(data.get(key), dict) for key in ("wifi", "devices")):
        raise ValueError("Check networks.json.")
    return data


def _save(data):
    global _prefs
    if data != _prefs:
        if not _temporary():
            settings.write_private(_FILE, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        _prefs = data


def sites():
    values = (_prefs if _prefs is not None else _load()).get("sites", [])
    if not isinstance(values, list) or not all(isinstance(url, str) for url in values):
        raise ControlError("Check the saved site permissions.")
    return list(values)


async def mark_site(url, mine):
    async with _lock:
        data = deepcopy(_prefs if _prefs is not None else _load())
        values = set(data.get("sites", []))
        if mine:
            values.add(url)
        else:
            values.discard(url)
        if len(values) > 128:
            raise ControlError("Remove a site before adding another.")
        data["sites"] = sorted(values)
        _save(data)


def vpn():
    result = run(["nmcli", "-t", "-e", "no", "-f", "UUID,TYPE,ACTIVE,NAME", "connection", "show"],
                 env={"LC_ALL": "C"})
    if not result.ok:
        raise ControlError("Open NetworkManager and check your saved VPNs.", 4)
    profiles = []
    for line in result.output.splitlines():
        fields = line.split(":", 3)
        if len(fields) == 4 and fields[1] in ("vpn", "wireguard"):
            profiles.append({"uuid": fields[0], "active": fields[2] == "yes", "name": fields[3]})
    if len(profiles) == 1:
        return profiles[0]
    active = [p for p in profiles if p["active"]]
    if len(active) == 1:
        return active[0]
    selected = (_prefs if _prefs is not None else _load()).get("vpn")
    for profile in profiles:
        if profile["uuid"] == selected:
            return profile
    raise ControlError("Choose a VPN in Connections first." if profiles else "Save a VPN in NetworkManager first.", 4)


def _new(profile):
    router = profile["current"] or profile["pinned"]
    return {"routers": [router] if router else [], "auto": profile["auto"],
            "ssid": profile["ssid"].hex(), "priority": profile["priority"]}


def _best(profile, record):
    known = record["routers"]
    if profile["current"] in known:
        return profile["current"]
    available = [addr for addr in known if addr in profile["nearby"]]
    if available:
        return max(available, key=profile["nearby"].get)
    return known[-1] if known else ""


def _unknown(profile, record):
    if profile["active"] or profile.get("connected") or any(r in profile["nearby"] for r in record["routers"]):
        return ""
    return max(profile["nearby"], key=profile["nearby"].get, default="")


async def _apply(profile, record, spare):
    router = _best(profile, record)
    priority = -999 if spare else record["priority"]
    await net.modify(profile, router, bool(router and record["auto"]), priority, temporary=_temporary())


async def _warn(profile, router):
    pair = (profile["id"], router)
    if pair in _asked:
        return
    _asked.add(pair)
    text = "The name matches one you saved, but the router does not. Someone may be copying it."
    key = await _host.notice("networks", profile["name"] + " has a different router", text,
                             [{"id": "skip", "title": "Not now"}, {"id": "compare", "title": "Compare"},
                              {"id": "connect", "title": "Connect"}], tag="router:" + profile["id"],
                             timeout=0, urgent=True, resident=True)
    while len(_notices) >= 64:
        _notices.pop(next(iter(_notices)))
    _notices[key] = pair


async def _load_live():
    global _prefs
    if not _bus or not _bus.connected:
        raise ControlError("Wait for the desktop connection service to start.", 4)
    if _prefs is None:
        _prefs = _load()
    errors, overview = [], {}
    available = True
    try:
        profiles = await net.profiles(_bus, _temporary(), overview=overview)
    except (ControlError, TimeoutError):
        profiles = []
        available = False
        errors.append("Open NetworkManager to check Wi-Fi.")
    bluetooth_available = True
    try:
        devices = await net.bluetooth(_bus, overview=overview)
    except (ControlError, TimeoutError):
        bluetooth_available = False
        devices = []
        errors.append("Bluetooth is unavailable.")
    return profiles, devices, errors, available, bluetooth_available, overview


def _signal(value):
    if value is None:
        return ""
    return "Very strong" if value >= 80 else "Good" if value >= 55 else "Fair" if value >= 30 else "Weak"


def _comparison(profile, record, unknown):
    known = _best(profile, record) if record else ""
    if known and profile["current"] == known and known in profile["nearby"]:
        record["signal"] = _signal(profile["nearby"][known])
        record["lastRouter"] = known
    if not unknown:
        return {}
    return {"known": known, "locked": profile["locked"], "newLocked": profile["locks"].get(unknown),
            "signal": record.get("signal", "") if record.get("lastRouter") == known else "",
            "newSignal": _signal(profile["nearby"].get(unknown))}


async def _joined(profile, sessions):
    key = (profile["id"], profile["session"])
    if key in _sessions:
        info = _sessions[key]
    else:
        info = await asyncio.to_thread(net.activation, profile["id"])
        if not info:
            info = (datetime.now().strftime("%H:%M") if _previous is not None else "", False)
    sessions[key] = info
    return info


async def _headphones(device):
    current = await asyncio.to_thread(run, ["wpctl", "inspect", "@DEFAULT_AUDIO_SINK@"], timeout=3)
    charge = device.get("charge")
    text = f"{charge}%. " if type(charge) is int and 0 <= charge <= 100 else ""
    address = device["id"].split("/")[-1].upper()
    playing = current.ok and address in current.output.upper().replace("_", ":")
    text += "Sound goes there now." if playing else "Choose them in Sound."
    await _host.notice("networks", device["name"] + " are connected", text,
                       tag="headphones", icon="tiger-headphones", timeout=3000)


async def _refresh():
    global _previous, _snapshot, _audio_ready
    profiles, devices, errors, available, bluetooth_available, overview = await _load_live()
    sessions = {}
    if overview.get("wired"):
        since, _ = await _joined(overview["wired"], sessions)
        overview["wired"] = {"since": since}
    session = stick.state()
    temporary = session["live"] and not session["saved"]
    data = deepcopy(_prefs)
    wifi, vpns, paired = [], [], []
    visible = set()
    seen = set(_previous or ())
    for profile in profiles:
        uid = profile["id"]
        if profile["kind"] == "vpn":
            vpns.append({"id": uid, "name": profile["name"], "active": profile["active"],
                         "selected": data.get("vpn") == uid})
            continue
        seen.add(uid)
        record = data["wifi"].get(uid)
        if record and record["ssid"] != profile["ssid"].hex():
            del data["wifi"][uid]
            if data.get("spare") == uid:
                del data["spare"]
            record = None
        # Existing installed-system profiles stay under Plasma until explicitly adopted.
        if not record and (session["live"] or _previous is not None and uid not in _previous):
            record = _new(profile)
            data["wifi"][uid] = record
        spare = uid == data.get("spare")
        unknown = ""
        problem = ""
        if record:
            try:
                if not record["routers"] and profile["current"]:
                    # A newly saved profile can appear before the first join completes.
                    record["routers"].append(profile["current"])
                await _apply(profile, record, spare)
                unknown = _unknown(profile, record)
                if unknown:
                    visible.add((uid, unknown))
                    if record["auto"]:
                        await _warn(profile, unknown)
            except ControlError as error:
                problem = str(error)
        since, automatic = await _joined(profile, sessions) if profile["active"] else ("", False)
        wifi.append({"id": uid, "name": profile["name"], "active": profile["active"],
                     "otherActive": bool(profile.get("connected") and not profile["active"]),
                     "since": since, "automatic": automatic, **_comparison(profile, record, unknown),
                     "last": profile["last"], "managed": bool(record), "unknown": unknown,
                     "auto": bool(record and record["auto"]), "spare": spare,
                     "inRange": bool(profile["nearby"]), "error": problem})
    if available:
        # A profile can disappear briefly while NetworkManager restarts or
        # permissions change. Its return is not consent to manage it.
        _previous = seen
        _sessions.clear()
        _sessions.update(sessions)
        _asked.intersection_update(visible)
    powered = set()
    for device in devices:
        uid = device["id"]
        prefs = data["devices"].setdefault(uid, {"auto": False, "last": 0})
        if device["powered"]:
            powered.add(uid)
        if device["active"]:
            if uid not in _connected:
                if _audio_ready:
                    prefs["last"] = int(time())
                    _connected_at[uid] = datetime.now().strftime("%H:%M")
                if _audio_ready and device["kind"] in ("Headset", "Headphones"):
                    await _headphones(device)
            _attempted.add(uid)
        elif device["powered"] and prefs["auto"] and uid not in _attempted:
            _attempted.add(uid)
            try:
                await _call(_bus, net.BLUEZ, device["path"], net.DEVICE, "Connect")
            except (ControlError, TimeoutError):
                errors.append("Check that the paired device is awake and nearby.")
        charge = device.get("charge")
        paired.append({"id": uid, "kind": device["kind"], "name": device["name"],
                       "since": _connected_at.get(uid, "") if device["active"] else "",
                       "charge": charge if type(charge) is int and 0 <= charge <= 100 else None,
                       "powered": device["powered"],
                       "active": device["active"], "auto": prefs["auto"], "last": net.last_used(prefs["last"])})
    _attempted.intersection_update(powered)
    if bluetooth_available:
        _audio_ready = True
        _connected.clear()
        _connected.update(d["id"] for d in devices if d["active"])
        for uid in _connected_at.keys() - _connected:
            del _connected_at[uid]
    _save(data)
    summary = [f"{row['name']}: {'Connected' if row['active'] else row['last']}" for row in wifi + paired]
    _snapshot = {**overview, "wifi": wifi, "devices": paired, "vpns": vpns, "temporary": temporary,
                 "live": session["live"],
                 "errors": errors, "text": "\n".join(summary + errors) or "No saved connections."}
    return _snapshot


async def state():
    async with _lock:
        try:
            return _snapshot or await _refresh()
        except (KeyError, TypeError, OSError, ValueError) as error:
            raise ControlError("Check networks.json and your desktop permissions.", 1) from error


async def _change(action, args):
    if action == "notice":
        key = args.get("id")
        pair = _notices.pop(key, None) if isinstance(key, str) else None
        if not pair or args.get("action") not in ("connect", "compare", "skip"):
            raise ControlError("This router notice has expired.")
        if args["action"] == "compare":
            await require_unlocked(_host.bus)
            await _host.dismiss("router:" + pair[0])
            _host.ShowWindow("connections:" + pair[0] + "/" + pair[1])
            return
        if args["action"] == "skip":
            name = next((row["name"] for row in (_snapshot or {}).get("wifi", []) if row["id"] == pair[0]), "Wi-Fi")
            message = "Left alone. The desk will ask again next time."
            await _host.notice("networks", name + " has a different router", message,
                               tag="router:" + pair[0], timeout=4000, icon="tiger-check")
            return
        await _host.dismiss("router:" + pair[0])
        action, args = "connect", {"id": pair[0], "router": pair[1]}
    uid = args.get("id")
    if not isinstance(uid, str):
        raise ControlError("Choose a saved connection.")
    await require_unlocked(_host.bus)
    profiles, devices, *_ = await _load_live()
    data = deepcopy(_prefs)
    value = args.get("enabled")
    if action in {"auto", "bluetooth", "spare"} and type(value) is not bool:
        raise ControlError("Choose on or off.")
    if action == "bluetooth":
        if not any(d["id"] == uid for d in devices):
            raise ControlError("Pair the device with this computer first.")
        prefs = data["devices"].setdefault(uid, {"last": 0})
        prefs["auto"] = value
        _attempted.discard(uid)
        _save(data)
        return
    profile = next((p for p in profiles if p["id"] == uid), None)
    if not profile:
        raise ControlError("Check the saved connections in Plasma.")
    if action == "selectVpn" and profile["kind"] == "vpn":
        data["vpn"] = uid
        _save(data)
        return
    if profile["kind"] != "wifi":
        raise ControlError("Choose a saved Wi-Fi network.")
    record = data["wifi"].setdefault(uid, _new(profile))
    if record["ssid"] != profile["ssid"].hex():
        raise ControlError("The network changed. Reopen Connections.")
    if action == "connect":
        router = args.get("router")
        if not router or router != _unknown(profile, record):
            raise ControlError("The router changed. Check the network name and address again.")
        if profile["locked"] and profile["locks"].get(router) is False:
            if args.get("allowOpen") is not True:
                _host.ShowWindow("connections:" + uid + "/" + router)
                return
            await net.join_open_once(_bus, profile, router)
            return
        if args.get("allowOpen"):
            raise ControlError("The router lock changed. Compare again before joining.")
        previous = profile["pinned"], profile["auto"], profile["priority"]
        await net.modify(profile, router, False, profile["priority"], temporary=_temporary())
        try:
            await net.connect(profile, router)
        except ControlError:
            await net.modify(profile, *previous, temporary=_temporary())
            raise
        record["routers"].append(router)
        profile["current"] = router
    elif action == "auto":
        record["auto"] = value
        if not value and data.get("spare") == uid:
            del data["spare"]
    elif action == "spare":
        old = data.get("spare")
        if value:
            if old and old != uid:
                prior = next((p for p in profiles if p["id"] == old), None)
                if prior and old in data["wifi"]:
                    await _apply(prior, data["wifi"][old], False)
            data["spare"] = uid
            record["auto"] = True
        elif uid == old:
            del data["spare"]
    else:
        raise ControlError("Choose a connection action.")
    await _apply(profile, record, uid == data.get("spare"))
    _save(data)


async def _check_portal():
    global _portal_notice
    current = next((row["id"] for row in (_snapshot or {}).get("wifi", []) if row["active"]), None)
    if not current or not await wireless.portal(_bus):
        _portal_notice = None
    elif not _portal_notice or _portal_notice[0] != current:
        key = await _host.notice("networks", "Wi-Fi needs a sign-in", "Open the network’s page to go online.",
                                 [{"id": "later", "title": "Not now"}, {"id": "signIn", "title": "Sign in"}])
        _portal_notice = (current, key)


async def act(action, args):
    async with _lock:
        try:
            if action == "menu":
                targets = {"wifi": "connections.wifi", "bluetooth": "connections.bluetooth", "phone": "phone:pair"}
                name = args.get("name")
                if not isinstance(name, str) or name not in targets:
                    raise ControlError("Choose Wi-Fi, Bluetooth or Phone.")
                await require_unlocked(_host.bus)
                _host.ShowWindow(targets[name])
                return {"ok": True}
            if action == "notice" and args.get("action") in ("later", "signIn"):
                if not _portal_notice or _portal_notice[1] != args.get("id"):
                    raise ControlError("This network has changed.")
                if args["action"] == "later":
                    return {"ok": True}
                action, args = "signIn", {}
            if action in ("hidden", "signIn", "editor"):
                await require_unlocked(_host.bus)
                if action == "editor" and not args:
                    return wireless.editor()
                if not _bus or not _bus.connected:
                    raise ControlError("Wait for the desktop connection service to start.", 4)
                if action == "hidden":
                    return await wireless.hidden(_bus, args, _temporary())
                if action == "signIn" and not args:
                    return await wireless.sign_in(_bus)
                raise ControlError("Choose a network in the Wi-Fi menu.")
            if action == "vpn" and not args:
                return await asyncio.to_thread(vpn)
            await _change(action, args)
            await _refresh()
            return {"ok": True, "message": "Saved"}
        except (OSError, KeyError, TypeError, ValueError) as error:
            raise ControlError("Check the connection and your desktop permissions.", 1) from error
        except ControlError as error:
            if action == "notice":
                await _host.notice("networks", "Could not connect", str(error))
            raise


async def watch():
    global _bus
    _bus = await MessageBus(bus_type=BusType.SYSTEM).connect()

    def changed(message):
        if message.message_type != MessageType.SIGNAL:
            return
        if message.member in {"InterfacesAdded", "InterfacesRemoved", "Updated", "StateChanged",
                              "AccessPointAdded", "AccessPointRemoved", "NameOwnerChanged"}:
            _dirty.set()
        elif message.member == "PropertiesChanged" and len(message.body) == 3:
            keys = {"Connected", "Paired", "Powered", "Blocked", "Percentage", "ActiveAccessPoint", "ActiveConnections",
                    "Ssid", "HwAddress", "Unsaved", "Flags", "Alias", "Ip4Config", "AddressData", "Connectivity"}
            if keys.intersection(message.body[1]) or keys.intersection(message.body[2]):
                _dirty.set()

    _bus.add_message_handler(changed)
    try:
        for name in (net.NM, net.BLUEZ):
            for rule in (f"type='signal',sender='{name}'",
                         f"type='signal',interface='org.freedesktop.DBus',member='NameOwnerChanged',arg0='{name}'"):
                await _bus.call(Message(destination="org.freedesktop.DBus", path="/org/freedesktop/DBus",
                                        interface="org.freedesktop.DBus", member="AddMatch", signature="s", body=[rule]))
        _dirty.set()
        while True:
            await _dirty.wait()
            if "recipes" in _host.areas.modules:
                _host.areas.modules["recipes"].network_changed()
            await asyncio.sleep(.35)  # Group the signals from one profile save.
            _dirty.clear()
            if "recipes" in _host.areas.modules:
                _host.areas.modules["recipes"].network_changed()
            async with _lock:
                try:
                    await _refresh()
                except (ControlError, OSError, ValueError, KeyError, TypeError):
                    continue
                try:
                    await _check_portal()
                except (ControlError, OSError, ValueError):
                    pass
            _host.Changed("networks")
    finally:
        _bus.disconnect()
        _bus = None
        if "recipes" in _host.areas.modules:
            _host.areas.modules["recipes"].network_changed()
