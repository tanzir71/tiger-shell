"""KDE Connect owns discovery, pairing, authentication and choice of transport."""
import asyncio
from contextlib import suppress
import os
from pathlib import Path
import re
import stat
from time import monotonic, time

from dbus_fast import DBusError, Message, MessageFlag, MessageType

from .. import paths, settings, phone_link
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
_CMDLINE = Path("/proc/cmdline")
_ID = re.compile(r"[A-Za-z0-9_]{1,64}")
_CODE = re.compile(r"[0-9A-F]{8}")
_lock = asyncio.Lock()
_dirty = asyncio.Event()
_outgoing = {}
_totals = {}
_input_requests = {}
_input_notices = {}
_last_seen = {}
_host = None
_pending_off = False
_question = {}
PLUGINS = {"input": "mousepad", "clipboard": "clipboard", "files": "share",
           "notices": "sendnotifications", "microphone": "tigervoice", "ring": "findmyphone",
           "commands": "runcommand"}
_SETTINGS = ("clipboard", "files", "notices", "commands", "microphone", "input")
_NOTICES = {"send": "kdeconnect_sendnotifications", "receive": "kdeconnect_notifications"}


def bind(host):
    global _host
    _host = host


def _extras():
    return getattr(_host.areas, "modules", {}).get("phoneextras") if _host else None


def _path(key):
    if not isinstance(key, str) or not _ID.fullmatch(key):
        raise ControlError("Choose a phone in the list.")
    return ROOT + "/devices/" + key


async def _call(path, interface, method, signature="", body=None, *, destination=BUS):
    if destination == BUS and method != "quit" and not phone_link.enabled():
        raise ControlError("The phone link is off.", 4)
    try:
        # Status readers include the bar, search and the actions watcher. None is a request to start Phone.
        flags = MessageFlag.NO_AUTOSTART if destination == BUS else MessageFlag.NONE
        msg = Message(destination=destination, path=path, interface=interface, member=method,
                      signature=signature, body=body or [], flags=flags)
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


async def _running():
    return await _call("/org/freedesktop/DBus", _DBUS, "NameHasOwner", "s", [BUS], destination=_DBUS)


async def _open():
    prefs = phone_link.preferences()
    if not prefs["link"]:
        return
    if not prefs["start"] or _private():
        # The image also gates XDG and D-Bus activation. This permission lasts for this login only.
        settings.write_private(paths.runtime() / "phone-requested", "1\n")
    if not await _running():
        await _call("/org/freedesktop/DBus", _DBUS, "StartServiceByName", "su", [BUS, 0], destination=_DBUS)
    await _first_start()
    _dirty.set()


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
    permissions = {}
    directions = []
    if paired:
        supported = props.get("supportedPlugins", [])
        choices = {name: "kdeconnect_" + plugin for name, plugin in PLUGINS.items()
                   if name != "notices" and "kdeconnect_" + plugin in supported}
        directions = [key for key, plugin in _NOTICES.items() if plugin in supported]
        choices.update({key: _NOTICES[key] for key in directions})
        values = await asyncio.gather(*(_call(path, DEVICE, "isPluginEnabled", "s", [plugin])
                                        for plugin in choices.values()), return_exceptions=True)
        enabled = dict(zip(choices, values))
        permissions = {name: value for name, value in enabled.items() if type(value) is bool and name in PLUGINS}
        if directions and all(type(enabled[key]) is bool for key in directions):
            # Off must mean no notices in either direction.
            permissions["notices"] = any(enabled[key] for key in directions)
    if online and paired:
        with suppress(ControlError):
            info = await _properties(path + "/battery", DEVICE + ".battery")
            charge = info.get("charge", -1)
            if info.get("hasBattery") and 0 <= charge <= 100:
                battery, charging = charge, info.get("isCharging", False)
    extras = _extras() if paired else None
    return {"id": key, "name": _label(props.get("name", "")) or "Phone", "type": props["type"],
            "extras": await extras.choices(key) if extras else {},
            "paired": paired, "reachable": online, "links": links, "battery": battery, "charging": charging,
            "permissions": permissions, "noticeDirections": directions,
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
    if not selected and len(paired) == 1 and not any(isinstance(entry, Exception) for entry in entries):
        main = paired[0]
    for phone in phones:
        phone["main"] = main == phone["id"]
        if phone["paired"]:
            _remember_status(phone)
    return {"desk": _label(desk), "devices": phones, "main": main,
            "manual": (paths.DATA.parent / "manual/connect-your-phone/index.html").as_uri(),
            "picture": (paths.WALLPAPERS / "sundar.jpg").as_uri(),
            "bluetooth": providers.get("bluetooth", ("", "", False))[2],
            "wifi": providers.get("lan", ("", "", False))[2]}


def _remember_status(device):
    """Keep just the last live link and battery report for this session."""
    key = device["id"]
    if device["reachable"]:
        _last_seen[key] = {"time": int(time()), "links": device["links"],
                           "battery": device["battery"], "charging": device["charging"]}
    device["lastSeen"] = _last_seen.get(key, {})


def _dock_actions(paired, off=False):
    """Plasma reads desktop actions from disk. Keep the system launcher for unpaired users."""
    name = "io.github.tanzir71.tigershell.phone.desktop"
    original = Path("/usr/share/applications") / name
    override = paths.STATE.parent / "applications" / name
    marker = "# Tiger Shell paired phone menu\n"
    if not original.is_file() or override.is_symlink():
        return
    previous = override.read_text(encoding="utf-8") if override.exists() else None
    if previous is not None and not previous.startswith(marker):
        return  # A personal launcher always wins.
    if not paired and not off:
        override.unlink(missing_ok=True)
        return
    menu = marker + (paths.PLASMA / "menus" / ("phone-off.desktop" if off else "paired-phone.desktop")).read_text(encoding="utf-8")
    if previous != menu:
        settings.write_private(override, menu)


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
            prefs = phone_link.preferences()
            prefs.update(private=_private(), question=_question, pendingOff=_pending_off, alone=False)
            if not prefs["link"] or not await _running():
                return {**prefs, "desk": "", "main": "", "wifi": False, "bluetooth": False, "devices": [],
                        "sending": {}, "text": "Open Phone to look for devices." if prefs["link"] else "The phone link is off.",
                        "picture": (paths.WALLPAPERS / "sundar.jpg").as_uri(),
                        "manual": (paths.DATA.parent / "manual/connect-your-phone/index.html").as_uri()}
            data = await _snapshot()
            return {**prefs, **data, "alone": _alone(data), "text": _describe(data), "sending": transfer_status()}
        except (OSError, ValueError) as error:
            raise ControlError("Check the main phone setting.", 1) from error


async def _pairing(action, data, args):
    phone = _find(data, args.get("id", data["main"]), online=action not in ("forget", "main"))
    key = phone["id"]
    path = _path(key)
    if action in ("forget", "main"):
        if not phone["paired"]:
            raise ControlError("Choose a paired phone.")
        if action == "main":
            settings.write_private(_MAIN, key + "\n")
            return "Main phone saved."
        await _call(path, DEVICE, "unpair")
        if extras := _host.areas.modules.get("phoneextras"):
            extras.revoke(key, forget=True)
        _last_seen.pop(key, None)
        if "phonefiles" in _host.areas.modules:
            _host.areas.modules["phonefiles"].forget(key)
        if "speech" in _host.areas.modules:
            _host.areas.modules["speech"].revoke(key)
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
    if not phone["code"]:
        raise ControlError("Confirm the matching code on your phone.")
    if phone["request"] == "outgoing":
        return "Finish pairing on your phone."
    await _call(path, DEVICE, "acceptPairing")
    return "Pairing accepted."


async def _permission(data, args):
    phone = _find(data, args.get("id"), paired=True)
    name, enabled = args.get("name"), args.get("enabled")
    if (not isinstance(name, str) or name == "ring" or name not in phone["permissions"]
            or type(enabled) is not bool):
        raise ControlError("That setting is unavailable for this phone.")
    path = _path(phone["id"])
    plugins = ([_NOTICES[key] for key in phone["noticeDirections"]] if name == "notices"
               else ["kdeconnect_" + PLUGINS[name]])
    for plugin in plugins:
        await _call(path, DEVICE, "setPluginEnabled", "sb", [plugin, enabled])
        if not enabled and name in ("files", "input") and (extras := _extras()):
            extras.revoke(phone["id"])
        if name == "microphone" and not enabled and "speech" in _host.areas.modules:
            _host.areas.modules["speech"].revoke(phone["id"])
        if await _call(path, DEVICE, "isPluginEnabled", "s", [plugin]) is not enabled:
            raise ControlError("KDE Connect could not save that setting.", 1)
    return "Saved"


async def _finish(data, args):
    """Apply only the choices from Done, to that paired device. Revocations go first."""
    device = _find(data, args.get("id"), paired=True, online=True)
    choices = args.get("permissions")
    supported = {name for name in _SETTINGS if name in device["permissions"]}
    if (not isinstance(choices, dict) or set(choices) != supported
            or any(type(value) is not bool for value in choices.values())):
        raise ControlError("The available switches changed. Check them and press Done again.")
    for enabled in (False, True):
        for name in _SETTINGS:
            if choices.get(name) is enabled and (name == "notices" or device["permissions"][name] is not enabled):
                await require_unlocked(_host.bus)
                await _permission(data, {"id": device["id"], "name": name, "enabled": enabled})
    return "Saved"


async def _rename(name):
    if not isinstance(name, str) or not name.strip() or not name.isprintable() or len(name.strip()) > 32:
        raise ControlError("Use a name with 1 to 32 characters.")
    if re.search(r"""["',;:.!?()\[\]<>]""", name):
        raise ControlError("Choose a name without punctuation.")
    await _call(ROOT, DAEMON, "setAnnouncedName", "s", [name.strip()])
    return "Saved"


def _files(files):
    if not isinstance(files, list) or not 1 <= len(files) <= 100:
        raise ControlError("Choose one to 100 files.")
    urls = []
    for value in files:
        if not isinstance(value, str) or not value.isprintable() or not Path(value).is_absolute():
            raise ControlError("Choose local files using their full paths.")
        path = Path(value)
        if path.name.startswith("tiger-"):
            raise ControlError("Names beginning with tiger- are reserved. Rename the file first.")
        if not stat.S_ISREG(path.lstat().st_mode) or not os.access(path, os.R_OK):
            raise ControlError("Choose ordinary files you can read.")
        urls.append(path.as_uri())
    return urls


async def authorized(key, permission):
    """Check the live paired device, including changes made in KDE Connect itself."""
    path = _path(key)
    props = await _properties(path, DEVICE)
    if (props.get("type") not in ("phone", "smartphone", "tablet") or not props.get("isPaired")
            or not props.get("isReachable") or not await _call(
                path, DEVICE, "hasPlugin", "s", ["kdeconnect_" + PLUGINS[permission]])):
        raise ControlError("Check the phone connection and its permissions.", 4)
    return path


async def from_daemon(sender):
    return phone_link.enabled() and sender == await _call(
        "/org/freedesktop/DBus", _DBUS, "GetNameOwner", "s", [BUS], destination=_DBUS)


async def _input_prompts(data):
    requests = _input_requests.copy()
    _input_requests.clear()
    for key, sender in requests.items():
        with suppress(ControlError):
            if not await from_daemon(sender):
                continue
            phone = _find(data, key, paired=True, online=True)
            if phone["permissions"].get("input") is not False:
                continue
            for ident, (source, expiry) in list(_input_notices.items()):
                if source == key or expiry <= monotonic():
                    del _input_notices[ident]
            ident = await _host.notice("phone", f"Use {phone['name']} as a trackpad?",
                                       "It can move the pointer and type here.",
                                       [{"id": "skip", "title": "Not now"}, {"id": "allow", "title": "Allow"}],
                                       tag="input:" + key, timeout=15000)
            _input_notices[ident] = (key, monotonic() + 15)


async def _answer_input(args):
    record = _input_notices.pop(args.get("id"), None)
    if not record or monotonic() >= record[1]:
        raise ControlError("That phone request has ended.")
    if args.get("action") == "skip":
        return {"ok": True, "message": "Left off."}
    if args.get("action") != "allow":
        raise ControlError("Check the phone request.")
    key = record[0]
    await require_unlocked(_host.bus)
    data = await _snapshot()
    device = _find(data, key, paired=True, online=True)
    if device["permissions"].get("input") is not False or monotonic() >= record[1]:
        raise ControlError("Check the trackpad switch in Phone.")
    message = await _permission(data, {"id": key, "name": "input", "enabled": True})
    return {"ok": True, "message": message}


async def small_message(key, name, data):
    path = await authorized(key, "files")
    if not await _call(path + "/share", DEVICE + ".share", "sendTigerMessage", "say", [name, data]):
        raise ControlError("The phone could not take the message. Check the connection.", 4)


async def share_clip(key, text):
    """Send a selected clip only to the named paired phone with sharing enabled."""
    path = await authorized(key, "files")
    await _call(path + "/share", DEVICE + ".share", "shareText", "s", [text])


async def send_reviewed(files, recipient):
    """Called only by the single-use review notice. No public action accepts a review flag."""
    async with _lock:
        await require_unlocked(_host.bus)
        data = await _snapshot()
        args = {"id": recipient or data["main"], "files": [str(path) for path, _ in files]}
        message = await _transfer("send", data, args, reviewed=files)
        return {"ok": True, "message": message}


async def _transfer(action, data, args, *, reviewed=None):
    phone = _find(data, args.get("id", data["main"]), paired=True, online=True)
    path = _path(phone["id"])
    if action == "ring":
        if not phone["permissions"].get("ring"):
            raise ControlError("Turn on Find my phone in KDE Connect first.", 4)
        await _call(path + "/findmyphone", DEVICE + ".findmyphone", "ring")
        return "Asked the phone to ring."
    if not phone["permissions"].get("files"):
        raise ControlError("Turn on Files for this phone first.", 4)
    try:
        urls = await asyncio.to_thread(_files, args.get("files"))
    except OSError as error:
        raise ControlError("Check the files and their permissions.", 1) from error
    if reviewed is None:
        from . import cover
        if await cover.begin(args["files"], phone["id"]):
            return {"ok": True, "review": True, "message": "Review the picture before sending."}
    else:
        from .. import redaction
        if any(redaction.identity(file) != stamp for file, stamp in reviewed):
            raise ControlError("A reviewed file changed. Choose the files again.")
    share = path + "/share"
    _totals[share] = (_outgoing.get(share, ("", 0))[1] or 0) + len(urls)
    _outgoing[share] = (phone["name"], _totals[share])
    try:
        await _call(share, DEVICE + ".share", "shareUrls", "as", [urls])
    except ControlError:
        # A lost response can also mean the phone received the file. Never resend automatically.
        title = Path(args["files"][0]).name if len(urls) == 1 else "the files"
        await _host.notice("phone", "Could not confirm sending " + title,
                           "Check the phone first. If a file is missing, choose it again.",
                           [{"id": "retry", "title": "Try again"}], icon="tiger-warning",
                           tag="send:" + phone["id"])
        raise
    finally:
        _dirty.set()
    if "arrivals" in _host.areas.modules:
        _host.areas.modules["arrivals"].sent(phone["id"], args["files"])
    return "Sent to KDE Connect. Check the phone for the files."


def sending():
    return list(_outgoing.values())


def transfer_status():
    """KDE Connect reports files still in flight, not byte counts."""
    if not _outgoing:
        return {}
    if any(left is None for _, left in sending()):
        return {"unknown": True}
    total = sum(_totals.get(path, 0) for path in _outgoing)
    left = sum(count for _, count in sending())
    return {"files": total, "remaining": left, "percent": max(0, round(100 * (total - left) / max(total, 1)))}


async def _progress():
    # Under _lock, so a new send can't slip between checking the count and removing it.
    for path, (name, _) in list(_outgoing.items()):
        try:
            count = await _call(path, DEVICE + ".share", "tigerOutgoing")
        except ControlError:
            # A missing plugin or a lost link is not confirmation of completion.
            _outgoing[path] = (name, None)
        else:
            if count:
                _outgoing[path] = (name, count)
                _totals[path] = max(count, _totals.get(path, 0))
            else:
                del _outgoing[path]
                _totals.pop(path, None)


def _private():
    return "noautomount" in _CMDLINE.read_text(encoding="utf-8", errors="replace").split()


def _alone(data, key=None):
    inputs = [d["id"] for d in data["devices"] if d.get("paired") and d.get("reachable")
              and d.get("permissions", {}).get("input")]
    return bool(inputs) and (not key or inputs == [key]) and not phone_link.local_input()


def _ask(kind, key=""):
    global _question
    _question = {"kind": kind, "id": key}
    _host.ShowWindow("phone:settings")
    return {"ok": False, "alone": True, "message": "Nothing else can type here. Check Phone settings."}


def _clear_question():
    global _pending_off, _question
    _pending_off, _question = False, {}


def _moving():
    if (extras := _host.areas.modules.get("phoneextras")) and (moving := extras.moving()):
        return moving
    transfers = _host.areas.modules.get("phonefiles")
    if transfers and (job := transfers.moving()):
        return {"name": job["name"], "amount": job["done"] + " of " + job["size"]}
    if _outgoing:
        return {"name": "A file", "amount": ""}
    return {}


async def _stop():
    # Stop the current session bus owner only. Its launcher already checks the saved switch.
    if await _running():
        with suppress(ControlError):
            await _call("/MainApplication", "org.qtproject.Qt.QCoreApplication", "quit")
        for _ in range(40):
            if not await _running():
                return
            await asyncio.sleep(.1)
        raise ControlError("KDE Connect is still running. Close it or sign out.", 1)


def _file_actions(active, sharing=False):
    folder = paths.STATE.parent / "kio/servicemenus"
    target = folder / "tiger-phone.desktop"
    marker = "# Generated by Tiger Shell\n"
    if target.is_symlink() or (target.exists() and not target.read_text(encoding="utf8").startswith(marker)):
        return
    if not active:
        target.unlink(missing_ok=True)
        return
    text = marker + (paths.PLASMA / "menus/phone-files.desktop").read_text(encoding="utf8")
    if sharing:
        text = text.replace("Actions=tigerSend;", "Actions=tigerSend;tigerShare;")
        text += "\n[Desktop Action tigerShare]\nName=Share with phone\nIcon=folder\nExec=desk phone share %f\n"
    if not target.exists() or target.read_text(encoding="utf8") != text:
        settings.write_private(target, text)
        target.chmod(0o700)


async def _disable():
    phone_link.save(link=False)
    if extras := _host.areas.modules.get("phoneextras"):
        extras.revoke()
    _clear_question()
    (paths.runtime() / "phone-requested").unlink(missing_ok=True)
    _dirty.set()
    _outgoing.clear()
    _totals.clear()
    _input_requests.clear()
    _input_notices.clear()
    if transfers := _host.areas.modules.get("phonefiles"):
        transfers.disconnect()
    if speech := _host.areas.modules.get("speech"):
        for key in _last_seen:
            speech.revoke(key)
    await _stop()


async def _setting(action, args):
    global _pending_off, _question
    if action == "unpin":
        from . import setup
        pins = await setup.dock()
        await setup.dock([key for key in pins if key != "phone"])
        return {"ok": True, "message": "Removed from the dock"}
    if action == "resume":
        _clear_question()
        return {"ok": True, "message": "Kept on"}
    enabled = args.get("enabled")
    if type(enabled) is not bool or type(args.get("now", False)) is not bool:
        raise ControlError("Choose on or off.")
    if action == "link":
        if enabled:
            _clear_question()
            phone_link.save(link=True)
            _dirty.set()
            await _open()
        else:
            if phone_link.enabled() and not args.get("now"):
                if await _running() and _alone(await _snapshot()):
                    return _ask("link")
                if job := _moving():
                    _pending_off = True
                    _question = {"kind": "busy", **job}
                    _dirty.set()
                    _host.ShowWindow("phone:settings")
                    return {"ok": False, "busy": True, "message": "The link will turn off after the file arrives."}
            await _disable()
    elif not phone_link.enabled():
        raise ControlError("Turn on the phone link first.")
    elif action == "start":
        if not enabled:
            if await _running():
                settings.write_private(paths.runtime() / "phone-requested", "1\n")
        phone_link.save(start=enabled)
    elif action == "way":
        name = args.get("name")
        if name not in ("wifi", "bluetooth"):
            raise ControlError("Choose Wi-Fi or Bluetooth.")
        way = "lan" if name == "wifi" else name
        providers = await _providers()
        if way not in providers:
            raise ControlError("This connection is unavailable.")
        if not enabled and not args.get("now"):
            data = await _snapshot()
            if _alone(data) and not any(d["permissions"].get("input") and set(d["links"]) - {way}
                                        for d in data["devices"] if d["reachable"]):
                return _ask("way", name)
        await _call(ROOT, DAEMON, "setLinkProviderState", "sb", [providers[way][1], enabled])
        if (await _providers()).get(way, (None, None, None))[2] is not enabled:
            raise ControlError("KDE Connect could not change that connection.")
        if way == "bluetooth":
            settings.write_private(_BLUETOOTH, "1\n")
        _clear_question()
        _dirty.set()
    return {"ok": True, "message": "Saved"}


async def act(action, args):
    if action == "notice" and isinstance(args.get("id"), str):
        if args.get("action") == "retry":
            await require_unlocked(_host.bus)
            _host.ShowWindow("phone.send")
            return {"ok": True}
        async with _lock:
            return await _answer_input(args)
    if action == "list" and not args:
        return {"ok": True, **await state()}
    if action == "link" and not args:
        return {"ok": True, "text": "on" if phone_link.enabled() else "off"}
    if action not in ("pair", "accept", "reject", "forget", "main", "permission", "ring", "send", "refresh",
                      "link", "start", "way", "unpin", "resume",
                      "finish", "rename", "bluetooth", "open"):
        raise ControlError("Choose a phone and a pairing action.")
    async with _lock:
        try:
            await require_unlocked(_host.bus)
            if action in ("link", "start", "way", "unpin", "resume"):
                return await _setting(action, args)
            if action == "pair" and not args:
                await _setting("link", {"enabled": True})
                _host.ShowWindow("phone:pair")
                return {"ok": True, "message": "Choose a phone and compare the code on both screens."}
            if action in ("open", "refresh"):
                await _open()
                if action == "open":
                    return {"ok": True}
            if not phone_link.enabled():
                raise ControlError("Turn on the phone link first.", 4)
            if action == "rename":
                message = await _rename(args.get("name"))
                _dirty.set()
                return {"ok": True, "message": message}
            if action == "bluetooth":
                provider = (await _providers()).get("bluetooth")
                if not provider:
                    raise ControlError("Bluetooth is unavailable. Try Wi-Fi.")
                if not provider[2]:
                    await _call(ROOT, DAEMON, "setLinkProviderState", "sb", [provider[1], True])
                _dirty.set()
            if action in ("refresh", "bluetooth"):
                await _call(ROOT, DAEMON, "forceOnNetworkChange")
                return {"ok": True, "message": "Looking for phones…"}
            data = await _snapshot()
            if action == "finish":
                try:
                    message = await _finish(data, args)
                finally:
                    _dirty.set()
            elif action == "permission":
                if (args.get("name") == "input" and args.get("enabled") is False
                        and _alone(data, args.get("id")) and args.get("now") is not True):
                    return _ask("input", args.get("id"))
                message = await _permission(data, args)
                _clear_question()
            elif action in ("ring", "send"):
                message = await _transfer(action, data, args)
                if isinstance(message, dict):
                    return message
            else:
                message = await _pairing(action, data, args)
            _dirty.set()
            return {"ok": True, "message": message}
        except (ValueError, OSError) as error:
            raise ControlError("Could not save the main phone setting.", 1) from error


async def watch():
    global _question
    rules = (f"type='signal',sender='{BUS}',path_namespace='{ROOT}'",
             f"type='signal',sender='{_DBUS}',interface='{_DBUS}',member='NameOwnerChanged',arg0='{BUS}'")

    def changed(message):
        if message.message_type != MessageType.SIGNAL:
            return
        if message.interface == DEVICE and message.member == "inputRequested":
            key = (message.path or "").rsplit("/", 1)[-1]
            if _ID.fullmatch(key) and message.path == _path(key) and len(_input_requests) < 32:
                _input_requests[key] = message.sender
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
            if _outgoing or _pending_off:
                try:
                    await asyncio.wait_for(_dirty.wait(), 1)
                except TimeoutError:
                    if not _pending_off:
                        async with _lock:
                            before = transfer_status()
                            await _progress()
                            if before != transfer_status():
                                _host.Changed("phone")
                        continue
            else:
                await _dirty.wait()
            await asyncio.sleep(.15)
            _dirty.clear()
            async with _lock:
                await _progress()
                with suppress(ControlError, OSError, ValueError):
                    if _pending_off:
                        if job := _moving():
                            _question = {"kind": "busy", **job}
                        elif await _running() and _alone(await _snapshot()):
                            _clear_question()
                            _ask("link")
                        else:
                            await _disable()
                    if not phone_link.enabled():
                        await _stop()
                    elif await _running():
                        data = await _snapshot()
                        await _input_prompts(data)
                        if not _remembered() and data["main"]:
                            settings.write_private(_MAIN, data["main"] + "\n")
                        paired = next((d for d in data["devices"] if d.get("main")), None)
                        if not paired:
                            paired = next((d for d in data["devices"] if d["paired"]), None)
                        if paired and phone_link.preferences()["savedName"] != paired["name"]:
                            phone_link.save(pairedOnce=True, savedName=paired["name"])
                with suppress(OSError, ValueError):
                    prefs = phone_link.preferences()
                    extras = _host.areas.modules.get("phoneextras")
                    await asyncio.to_thread(_file_actions, prefs["link"], extras and extras.sharing())
                    if (paths.STATE / "panels.json").exists():
                        await asyncio.to_thread(_dock_actions, prefs["pairedOnce"], not prefs["link"] and prefs["pairedOnce"])
            _host.Changed("phone")
            if "commands" in _host.areas.modules:
                _host.areas.modules["commands"].refresh()
    finally:
        with suppress(OSError, ValueError):
            _dock_actions(False)
            _file_actions(False)
        _outgoing.clear()
        _totals.clear()
        _input_requests.clear()
        _input_notices.clear()
        _host.bus.remove_message_handler(changed)
        for rule in rules:
            with suppress(ControlError):
                await _call("/org/freedesktop/DBus", _DBUS, "RemoveMatch", "s", [rule], destination=_DBUS)
