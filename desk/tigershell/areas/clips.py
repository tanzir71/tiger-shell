"""Session file references and workspace metadata. Clipboard text belongs to Plasma."""
import asyncio
from dataclasses import dataclass
from hashlib import sha1
import json
import os
from pathlib import Path
import re
import stat
import time
from urllib.parse import unquote, urlsplit
from uuid import uuid4

from dbus_fast import MessageType

from .. import paths, settings
from ..arrivals import is_program
from ..cli import Request
from ..controls import ControlError
from ..portal import _call, require_unlocked
from ..run import launch
from ..typing import public_types
from . import front, workspaces

_KLIPPER = ("org.kde.klipper", "/klipper", "org.kde.klipper.klipper")
_FILE = paths.STATE / "clips.json"
_lock = asyncio.Lock()
_dirty = asyncio.Event()
_host = None
_meta = None
_last = None
_sequence = 0
_processed = 0
_shelf = {}


def bind(host):
    global _host
    _host = host
    _shelf.clear()


@dataclass
class _File:
    desktop: str
    path: Path
    identity: tuple[int, int]
    size: int

    @classmethod
    def dropped(cls, desktop, url):
        try:
            if not isinstance(url, str) or any(c in url for c in "\r\n\t"):
                raise ValueError
            parts = urlsplit(url)
            path = Path(unquote(parts.path, errors="strict"))
            if (parts.scheme != "file" or parts.netloc not in ("", "localhost") or parts.query
                    or parts.fragment or not path.is_absolute() or ".." in path.parts
                    or any(c in str(path) for c in "\r\n\0")):
                raise ValueError
            info = path.lstat()
            if stat.S_ISREG(info.st_mode) and os.access(path, os.R_OK):
                return cls(desktop, path, (info.st_dev, info.st_ino), info.st_size)
        except (ValueError, OSError):
            pass
        raise ControlError("Drop local files you can read.")

    def present(self):
        try:
            info = self.path.lstat()
            if (self.identity == (info.st_dev, info.st_ino) and stat.S_ISREG(info.st_mode)
                    and os.access(self.path, os.R_OK)):
                self.size = info.st_size
                return True
        except OSError:
            pass
        return False


def _files(places, every):
    names = {row["id"]: row["name"] for row in places}
    here = next(row["id"] for row in places if row["current"])
    rows = []
    for key, item in _shelf.items():
        if item.desktop == here or (every and item.desktop in names):
            there = item.present()
            rows.append({"id": key, "name": item.path.name, "size": item.size, "from": item.path.parent.name,
                         "workspace": names[item.desktop], "there": there})
    return {"shelf": rows, "otherShelves": any(item.desktop != here and item.desktop in names
                                              for item in _shelf.values())}


async def _on_shelf(args):
    action = args.get("action")
    async with _lock:
        await require_unlocked(_host.bus)
        places = await workspaces.desktops(_host.bus)
        here = next(row["id"] for row in places if row["current"])
        allowed = {row["id"] for row in places if row["current"] or args.get("every") is True}
        if action == "list":
            return await asyncio.to_thread(_files, places, args.get("every") is True)
        if action == "add":
            urls = args.get("urls")
            if not isinstance(urls, list) or not urls:
                raise ControlError("Drop files on the island.")
            # Reject the entire drop if any of the files cannot be used.
            files = await asyncio.to_thread(lambda: [_File.dropped(here, url) for url in urls])
            index = {f.path: k for k, f in _shelf.items() if f.desktop == here}
            for item in files:
                old = index.get(item.path)
                if old and _shelf[old].identity == item.identity:
                    continue
                _shelf.pop(old, None)
                index[item.path] = uuid4().hex
                _shelf[index[item.path]] = item
            _host.Changed("clips")
            return {"ok": True, "message": "On the shelf"}
        keys = args.get("ids")
        if (action not in ("drag", "open", "send", "remove") or not isinstance(keys, list) or not keys
                or (action == "open" and len(keys) != 1)
                or any(not isinstance(k, str) or k not in _shelf or _shelf[k].desktop not in allowed for k in keys)):
            raise ControlError("Choose a file on the shelf.")
        if action == "remove":
            for key in keys:
                _shelf.pop(key, None)
            _host.Changed("clips")
            return {"ok": True, "message": "Taken off the shelf"}
        files = [_shelf[k] for k in keys]
        if not await asyncio.to_thread(lambda: all(item.present() for item in files)):
            raise ControlError("It is no longer there.", 1)
    if action == "drag":
        # Only the panel receives this reply, for the duration of the native drag.
        return {"ok": True, "urls": [item.path.as_uri() for item in files]}
    if action == "send":
        return await _host.areas.call("phone", "send", {"id": args.get("phone"),
                                                        "files": [str(item.path) for item in files]})
    path = files[0].path
    try:
        if await asyncio.to_thread(is_program, path):
            raise ControlError("Open programs from Files.")
    except OSError as error:
        raise ControlError("Cannot read this file.", 1) from error
    result = await asyncio.to_thread(launch, ["xdg-open", path.as_uri()])
    if not result.ok:
        raise ControlError("Could not open the file.", 1)
    return {"ok": True}


def _identity(text):
    # Klipper's text UUID, used only for matching a row in its QML model.
    return sha1(text.encode("utf-8"), usedforsecurity=False).hexdigest()


def _load():
    try:
        data = json.loads(_FILE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    if not isinstance(data, dict):
        raise ValueError("Invalid clip index.")
    return {key: value for key, value in data.items() if re.fullmatch("[0-9a-f]{40}", key)
            and isinstance(value, dict) and isinstance(value.get("desktop"), str)
            and isinstance(value.get("name"), str) and type(value.get("pinned")) is bool}


async def _save(data):
    global _meta
    if data != _meta:
        await asyncio.to_thread(settings.write_private, _FILE, json.dumps(data, ensure_ascii=False) + "\n")
        _meta = data


async def counts():
    async with _lock:
        result = {}
        for entry in (_meta or {}).values():
            key = entry["desktop"]
            result[key] = result.get(key, 0) + 1
        return result


async def move_workspace(key, target):
    async with _lock:
        data = _meta if _meta is not None else await asyncio.to_thread(_load)
        await _save({k: ({**entry, "desktop": target["id"], "name": target["name"]}
                         if entry["desktop"] == key else entry) for k, entry in data.items()})
        for item in _shelf.values():
            if item.desktop == key:
                item.desktop = target["id"]


async def _read(every=False, include_shelf=False):
    global _meta, _last, _processed
    if _meta is None:
        _meta = await asyncio.to_thread(_load)
    places = await workspaces.desktops(_host.bus)
    names = {row["id"]: row["name"] for row in places}
    desktop = next(row["id"] for row in places if row["current"])
    name = names[desktop]
    sequence = _sequence
    result = {"workspace": name, "clips": [], "target": front.behind_panel().get("pid", 0)}
    if include_shelf:
        result.update(await asyncio.to_thread(_files, places, False) if _shelf else {"shelf": [], "otherShelves": False})
    # Klipper excludes x-kde-passwordManagerHint=secret. Suppress the whole
    # panel for a private current offer, including other vendors' MIME hints.
    try:
        await public_types()
    except ControlError as error:
        _processed = sequence
        if str(error).rstrip(".") != "Nothing is copied":
            result["message"] = str(error)
            return result
    try:
        menu, = await _call(_host.bus, *_KLIPPER, "getClipboardHistoryMenu")
    except (ControlError, TimeoutError):
        return {**result, "offline": True, "message": "Start Clipboard in Plasma’s system tray and try again."}
    ids = [_identity(text) if text else "" for text in menu]
    del menu
    if sequence != _sequence:
        raise ControlError("The clipboard changed. Choose the clip again.", 1)
    # A removal can expose an older item at the top. Keep its workspace.
    moved = bool(ids and (not _last or (ids[0] != _last[0] and
                 (_last[0] in ids or ids[0] not in _last))))
    data = {}
    for index, key in enumerate(ids):
        if not key or key in data:
            continue
        entry = _meta.get(key)
        if (index == 0 and moved and sequence != _processed and not _host.typing.lock.locked()
                and (not entry or (_last and key not in _last))):
            entry = {"desktop": desktop, "name": name, "pinned": bool(entry and entry["pinned"]),
                     "time": int(time.time()), "app": front.behind_panel().get("resourceClass", "")[:256]}
        if not entry:
            # Older unknown entries have no verified workspace or private-offer check.
            continue
        if entry["desktop"] in names:
            entry = {**entry, "name": names[entry["desktop"]]}
        if entry["desktop"] == desktop or (every and entry["desktop"] in names):
            result["clips"].append({"id": key, "pinned": entry["pinned"], "index": index,
                                    "workspace": entry["name"], "here": entry["desktop"] == desktop,
                                    "time": entry.get("time", 0), "app": entry.get("app", "")})
        data[key] = entry
    # Klipper can publish an empty model before restoring its on-disk history.
    if ids or _last:
        await _save(data)
    _last = ids
    _processed = sequence
    result["clips"].sort(key=lambda clip: not clip["pinned"])
    return result


async def state(every=False, include_shelf=True):
    async with _lock:
        try:
            return await _read(every=every, include_shelf=include_shelf)
        except (OSError, ValueError, KeyError, TimeoutError) as error:
            raise ControlError("Check clipboard history and workspace access in Plasma.", 4) from error


async def act(action, args):
    if action == "shelf":
        return await _on_shelf(args)
    if action == "search":
        await require_unlocked(_host.bus)
        return await state(every=True)
    key = args.get("id")
    if action not in ("pin", "copy", "paste", "put", "send") or not isinstance(key, str):
        raise ControlError("Select a clip first.")
    await require_unlocked(_host.bus)
    async with _lock:
        try:
            data = await _read(every=args.get("every") is True)
            clip = next((c for c in data["clips"] if c["id"] == key), None)
            if not clip:
                raise ControlError(data.get("message", "The clip moved. Choose it again."), 1)
            if action == "pin":
                pinned = args.get("pinned")
                if type(pinned) is not bool:
                    raise ControlError("Choose Pin or Unpin.")
                await _save({**_meta, key: {**_meta[key], "pinned": pinned}})
                return {"ok": True, "message": "Pinned" if pinned else "Unpinned"}
            text, = await _call(_host.bus, *_KLIPPER, "getClipboardHistoryItem", "i", [clip["index"]])
            if not text or _identity(text) != key:
                raise ControlError("Clipboard history changed. Select the clip again.", 1)
            await public_types()
            if action == "copy":
                await _call(_host.bus, *_KLIPPER, "setClipboardContents", "s", [text])
                return {"ok": True, "message": "Copied"}
        except (OSError, ValueError, TimeoutError, KeyError) as error:
            raise ControlError("Could not update the clipboard. Check Klipper and try again.", 1) from error
    if action == "put":
        return await _host.dispatch(Request("Put", (text,), 2))
    if action == "send":
        phone = _host.areas.modules.get("phone")
        if not phone:
            raise ControlError("Open Phone and check the connection.", 4)
        await phone.share_clip(args.get("phone"), text)
        return {"ok": True, "message": "Sent to KDE Connect."}
    target = args.get("target")
    if type(target) is not int or target != data["target"]:
        raise ControlError("Select the window to paste into and try again.", 1)
    await front.return_to(target)
    return await _host.dispatch(Request("Type", (text, False), 2))


async def watch():
    from dbus_fast import Message
    bus = _host.bus
    rules = [
        f"type='signal',sender='{name}',path='{path}',interface='{iface}'"
        for name, path, iface in (_KLIPPER, workspaces.KWIN)
    ]
    rules.append("type='signal',sender='org.freedesktop.DBus',interface='org.freedesktop.DBus',"
                 "member='NameOwnerChanged',arg0='org.kde.klipper'")

    def changed(message):
        global _sequence
        if message.message_type != MessageType.SIGNAL:
            return
        if message.interface == _KLIPPER[2] and message.member == "clipboardHistoryUpdated":
            _sequence += 1
        elif message.interface == workspaces.KWIN[2] and message.member in (
                "currentChanged", "desktopDataChanged", "desktopCreated", "desktopRemoved"):
            pass
        elif message.member == "NameOwnerChanged" and message.body[:1] == [_KLIPPER[0]]:
            pass
        else:
            return
        _dirty.set()

    def match(member, rule):
        return Message(destination="org.freedesktop.DBus", path="/org/freedesktop/DBus",
                       interface="org.freedesktop.DBus", member=member, signature="s", body=[rule])

    bus.add_message_handler(changed)
    try:
        for rule in rules:
            await bus.call(match("AddMatch", rule))
        _dirty.set()
        while True:
            await _dirty.wait()
            _dirty.clear()
            try:
                await state(include_shelf=False)
            except ControlError:
                pass  # Klipper may start after the desk or restart with Plasma.
            _host.Changed("clips")
            _host.Changed("workspaces")
    finally:
        bus.remove_message_handler(changed)
        if bus.connected:
            for rule in rules:
                await bus.call(match("RemoveMatch", rule))
