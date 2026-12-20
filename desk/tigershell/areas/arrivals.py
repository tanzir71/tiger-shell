"""Observe finished downloads and paired file transfers. Rules can copy, never remove."""
import asyncio
from contextlib import suppress
from datetime import datetime
from html import escape
import json
from pathlib import Path
import re
from shutil import which
import time
from uuid import uuid4

from dbus_fast import MessageType
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from .. import arrivals as files, loadout, paths, settings
from ..controls import ControlError
from ..portal import require_unlocked
from ..run import arguments, launch, run
from ..stick import format_size
from . import phone, stick

INDEX = paths.STATE / "arrivals.json"
_SHARE = phone.DEVICE + ".share"
_DEVICE = re.compile(phone.ROOT + r"/devices/([A-Za-z0-9_]{1,64})/share")
_lock = asyncio.Lock()
_roots = set()
_notices = {}
_space_notice = None
_offers = {}
_rows = []
_last = 0


def bind(host):
    global _host, _rows
    _host = host
    try:
        rows = json.loads(INDEX.read_text(encoding="utf-8"))
        required = {"id", "name", "size", "kind", "when", "sha256", "source", "path", "stamp", "peer", "receipt"}
        if isinstance(rows, list):
            _rows = [r for r in rows[:256] if isinstance(r, dict) and required <= r.keys()
                     and files.normal(r["name"]) and isinstance(r["path"], str)]
    except (OSError, ValueError, RecursionError):
        _rows = []


def _save():
    del _rows[256:]
    settings.write_private(INDEX, json.dumps(_rows, ensure_ascii=False) + "\n")
    _host.Changed("arrivals")


def sent(peer, names):
    """Record transfers started from Phone, Capture, Terminal or an arrival action."""
    changed = False
    for row in _rows:
        if row["path"] in names and _present(row):
            row.update(sent=peer, receipt="")
            changed = True
    if changed:
        with suppress(OSError):
            _save()


def _present(row):
    if not row["path"]:
        return False
    path = Path(row["path"])
    try:
        return (path.name == row["name"] and path.parent in _roots and path.parent.resolve() == path.parent
                and files.identity(path) == row["stamp"])
    except (OSError, ValueError, RuntimeError):
        return False


async def _local(row):
    if not _present(row):
        raise ControlError("That copy changed or moved. Check the folder in Files.", 1)
    path = Path(row["path"])
    if await asyncio.to_thread(files.fingerprint, path, row["stamp"]) != row["sha256"]:
        raise ControlError("The fingerprint changed. Check the new file.", 1)
    return path


def _public(row, main):
    here = _present(row)
    confirmed = bool(main and row["receipt"] == main)
    there = confirmed or bool(main and row["peer"] == main and row["source"] == "phone")
    return {**{k: row[k] for k in ("id", "name", "size", "kind", "when", "source", "sha256")},
            "stick": here, "phone": there, "confirmed": confirmed, "canRemove": confirmed and here}


async def state():
    try:
        async with _lock:
            main = phone._remembered()
            rows = [_public(row, main) for row in _rows]
            text = "\n".join(f"{r['name']} · {r['size']} bytes · {r['when']} · from {r['source']}" for r in rows)
            return {"items": rows, "rules": loadout.read_rules(), "kinds": list(loadout.KINDS),
                    "text": text or "No new arrivals."}
    except (ValueError, OSError, RecursionError) as error:
        raise ControlError("Check the saved arrival rules and phone settings.", 1) from error


def _row(key):
    row = next((row for row in _rows if row["id"] == key), None)
    if not row:
        raise ControlError("Choose a current arrival.")
    return row


def _add(**values):
    row = {"id": uuid4().hex, "peer": "", "path": "", "stamp": [], "receipt": "",
           "when": datetime.now().astimezone().isoformat(timespec="seconds"), **values}
    _rows.insert(0, row)
    _save()
    return row


async def _message(key, action, row):
    global _last
    body = {"v": 1, "sha256": row["sha256"]}
    if action != "want":
        body.update(name=row["name"], size=row["size"])
        if action == "receipt":
            body["kept"] = True
        else:
            body["kind"] = row["kind"]
    _last = max(time.time_ns() // 1_000_000, _last + 1)
    await phone.small_message(key, f"tiger-{action}-{_last}.json", json.dumps(body).encode())


async def _copy(row, action, main):
    if not main or main != phone._remembered():
        raise ControlError("Choose a main phone before sharing files.", 4)
    if not row["path"]:
        if row["peer"] != main:
            raise ControlError("Choose the phone this file came from first.")
        await _message(main, "want", row)
        return "Asked the phone for a copy."
    path = await _local(row)
    await require_unlocked(_host.bus)
    if action == "offer":
        await _message(main, "arrived", row)
        _offers[main, row["sha256"]] = (row["id"], time.monotonic() + 300)
        return "Offered for five minutes. The phone can ask for this file."
    if action == "keep" and row["peer"] == main:
        await _message(main, "receipt", row)
        return "Told the phone this copy is here."
    await _host.areas.call("phone", "send", {"id": main, "files": [str(path)]})
    return "Sent to KDE Connect. Waiting for a matching receipt."


def _command(action, path):
    item = _host.controls.entry("arrivals." + action)
    return arguments(item["set"], {"file": str(path)})


async def _action(row, action, main):
    await require_unlocked(_host.bus)
    if action == "show":
        _host.ShowWindow("arrivals:" + row["id"])
        return "Shown"
    if action in ("send", "keep", "offer"):
        return await _copy(row, action, main)
    path = await _local(row)
    if action == "check":
        result = "ClamAV is not installed."
        if which("clamscan"):
            scan = await asyncio.to_thread(run, _command("scan", path), timeout=120)
            if scan.ok:
                result = "ClamAV found no matching threats."
            elif scan.code == 1 and " FOUND" in scan.output:
                result = "ClamAV flagged this file. Leave it closed."
            else:
                result = "ClamAV could not finish the check."
        if not _present(row):
            raise ControlError("The file changed during the check.", 1)
        return f"SHA-256: {row['sha256']}\n{result}"
    await require_unlocked(_host.bus)
    if action == "open":
        if path.suffix.lower() in (".desktop", ".sh", ".appimage", ".exe", ".lnk") or path.stat().st_mode & 0o111:
            raise ControlError("Review this program in Files before opening it.")
        result = await asyncio.to_thread(launch, _command("open", path))
        if not result.ok:
            raise ControlError(result.message, 1)
        return "Opened"
    if action == "remove":
        if not main or main != phone._remembered() or row["receipt"] != main:
            raise ControlError("The main phone has not confirmed the same fingerprint.")
        await phone.authorized(main, "files")
        if not _present(row):
            raise ControlError("The local file changed. Both copies were kept.")
        result = await asyncio.to_thread(run, _command("trash", path))
        if not result.ok:
            raise ControlError("Could not move the file to the bin. Check it in Files.", 1)
        row.update(path="", stamp=[])
        _save()
        return "Moved the local copy to the bin."
    raise ControlError("Choose an action in Arrivals.")


async def act(action, args):
    global _space_notice
    notice = action == "notice"
    if notice and _space_notice and args.get("id") == _space_notice:
        _space_notice = None
        if args.get("action") == "room":
            await require_unlocked(_host.bus)
            _host.ShowWindow("stick")
        return {"ok": True}
    try:
        if action == "rules":
            await require_unlocked(_host.bus)
            async with _host.control_lock:
                if args.get("before") != loadout.read_rules():
                    raise ControlError("The rules changed. Open Arrivals again.")
                loadout.write_rules(args.get("rules"))
            return {"ok": True, "message": "Saved"}
        key = args.get("id")
        if not isinstance(key, str):
            raise ControlError("Choose an arrival.")
        main = phone._remembered()
        if notice:
            record = _notices.pop(key, None)
            action = args.get("action")
            if not record or action not in record[2]:
                raise ControlError("That notice is no longer available.")
            key, main = record[:2]
        if action == "remove" and args.get("confirmed") is not True:
            raise ControlError("Confirm removal in Arrivals first.")
        async with _lock:
            message = await _action(_row(key), action, main)
        if notice and action != "show":
            await _host.notice("arrivals", "File check" if action == "check" else "Arrivals", escape(message),
                               tag="arrival:" + key, timeout=4000, icon="tiger-check")
        return {"ok": True, "message": message}
    except (ControlError, ValueError, OSError, TypeError, RecursionError) as error:
        problem = error if isinstance(error, ControlError) else ControlError("Check the folder and file permissions.", 1)
        if notice and isinstance(args.get("id"), str):
            await _host.notice("arrivals", "Check the file", escape(str(problem)),
                               tag="arrival:" + key, icon="tiger-warning")
        raise problem


async def _announce(row):
    main = phone._remembered()
    decision = files.decision(loadout.read_rules(), row)
    if decision == "do nothing":
        return
    if decision.startswith("keep a copy") and main and (not row["peer"] or row["peer"] == main):
        if row["source"] == "phone" and row["path"]:
            return
        try:
            await require_unlocked(_host.bus)
            await _copy(row, "keep", main)
            return
        except ControlError:
            pass
    if row["source"] == "stick":
        title = "Landed on the stick"
        choices = [("send", "Send to phone"), ("check", "Check it")]
    else:
        title = "Received from the phone" if row["path"] else "Landed on the phone"
        choices = ([("open", "Open")] if row["path"] else []) + [("keep", "Keep on both"), ("show", "Show")]
    detail = escape(row["name"]) + ", " + format_size(row["size"])
    key = await _host.notice("arrivals", title, detail, [{"id": i, "title": t} for i, t in choices],
                             tag="arrival:" + row["id"], resident=row["source"] == "stick")
    while len(_notices) >= 128:
        _notices.pop(next(iter(_notices)))
    _notices[key] = (row["id"], main, [i for i, _ in choices])


async def _finished(path, peer, stamp):
    digest = await asyncio.to_thread(files.fingerprint, path, stamp)
    async with _lock:
        if files.identity(path) != stamp or any(r["path"] == str(path) and r["stamp"] == stamp for r in _rows):
            return
        if peer:
            _rows[:] = [r for r in _rows if r["path"] or r["peer"] != peer or r["sha256"] != digest]
        row = _add(path=str(path), stamp=stamp, name=path.name, kind=files.kind(path.name),
                   size=stamp[2], sha256=digest, source="phone" if peer else "stick", peer=peer)
        if peer:
            with suppress(ControlError):
                await _message(peer, "receipt", row)
        await _announce(row)


async def _no_space(name, size):
    global _space_notice
    if not files.normal(name) or size <= 0:
        return
    live = (await asyncio.to_thread(stick.state))["live"]
    _space_notice = await _host.notice("arrivals", "The stick is full" if live else "The drive is full",
                                       f"{escape(name)} was not saved. It needs {format_size(size)}.",
                                       [{"id": "room", "title": "Make room"}, {"id": "later", "title": "Not now"}],
                                       tag="storage-full", icon="tiger-warning", urgent=True, timeout=0)


async def _incoming(peer, packet):
    if not packet or phone._remembered() != peer:
        return
    action, data = packet
    digest = data["sha256"]
    async with _lock:
        if action == "want":
            # Knowing a digest alone never authorizes reading a file from the desk.
            offer = _offers.pop((peer, digest), None)
            if offer and time.monotonic() <= offer[1]:
                await _copy(_row(offer[0]), "send", peer)
            return
        matches = [r for r in _rows if r["sha256"] == digest and r["size"] == data["size"]
                   and r["name"] == data["name"]]
        if action == "receipt":
            for row in matches:
                if peer in (row.get("sent"), row["peer"], row["receipt"]):
                    row["receipt"] = peer if data["kept"] else ""
            _save()
        elif not any(r["peer"] == peer or _present(r) for r in matches):
            await _announce(_add(peer=peer, source="phone", **data))


class Changes(FileSystemEventHandler):
    def __init__(self, schedule):
        self.schedule = schedule

    def on_any_event(self, event):
        if not event.is_directory and event.event_type in ("created", "closed", "moved", "deleted"):
            path = event.dest_path if event.event_type == "moved" else event.src_path
            _host.loop.call_soon_threadsafe(self.schedule, Path(path))


async def watch():
    observer = Observer()
    watches, waiting = {}, {}
    queue = asyncio.Queue(maxsize=128)

    def schedule(path, peer=""):
        if path.parent not in _roots or not files.normal(path.name):
            return
        try:
            stamp = files.identity(path)
        except (OSError, ValueError):
            waiting.pop(path, None)
            _host.Changed("arrivals")
            return
        if path not in waiting and len(waiting) >= 512:
            return
        previous = waiting.get(path)
        if previous and previous[0][:2] == stamp[:2]:
            peer = peer or previous[1]
        waiting[path] = (stamp, peer, time.monotonic() + 2)

    def signal(message):
        if (message.message_type == MessageType.SIGNAL and message.interface == _SHARE
                and (message.member, message.signature) in (("TigerMessage", "say"), ("FileArrived", "s"),
                                                            ("NotEnoughSpace", "sx"))
                and _DEVICE.fullmatch(message.path or "") and not queue.full()):
            queue.put_nowait(message)

    async def receive():
        while True:
            message = await queue.get()
            with suppress(ControlError, OSError, ValueError, RecursionError):
                if not await phone.from_daemon(message.sender):
                    continue
                peer = _DEVICE.fullmatch(message.path)[1]
                await phone.authorized(peer, "files")
                if message.member == "TigerMessage":
                    await _incoming(peer, files.parse(*message.body))
                elif message.member == "NotEnoughSpace":
                    await _no_space(*message.body)
                else:
                    path = Path(message.body[0])
                    if path.parent not in _roots:
                        _roots.update(await asyncio.to_thread(files.directories))
                    schedule(path, peer)

    handler = Changes(schedule)
    observer.start()
    _host.bus.add_message_handler(signal)
    incoming = asyncio.create_task(receive())
    try:
        next_refresh = 0
        while True:
            now = time.monotonic()
            if now >= next_refresh:
                with suppress(OSError, ValueError, RuntimeError):
                    roots = await asyncio.to_thread(files.directories)
                    _roots.clear()
                    _roots.update(roots)
                    for folder in list(watches):
                        if folder not in roots or not folder.is_dir():
                            observer.unschedule(watches.pop(folder))
                    for folder in roots - watches.keys():
                        if folder.is_dir():
                            watches[folder] = observer.schedule(handler, str(folder), recursive=False)
                for key, value in list(_offers.items()):
                    if now > value[1]:
                        _offers.pop(key, None)
                next_refresh = now + 10
            for path, (stamp, peer, ready) in list(waiting.items()):
                if now < ready or waiting.get(path) != (stamp, peer, ready):
                    continue
                del waiting[path]
                with suppress(OSError, ValueError, ControlError, RecursionError):
                    if path.parent not in _roots or path.parent.resolve() != path.parent:
                        continue
                    if files.identity(path) != stamp:
                        schedule(path, peer)
                        continue
                    await _finished(path, peer, stamp)
            await asyncio.sleep(.3)
    finally:
        _host.bus.remove_message_handler(signal)
        incoming.cancel()
        await asyncio.gather(incoming, return_exceptions=True)
        observer.stop()
        await asyncio.to_thread(observer.join)
        _offers.clear()
