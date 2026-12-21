"""Observe finished downloads and paired file transfers. Rules can copy, never remove."""
import asyncio
from contextlib import suppress
from datetime import datetime
from html import escape
import json
import os
from pathlib import Path
import re
from shutil import copyfile, which
import tempfile
import time
from uuid import uuid4

from dbus_fast import MessageType
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from .. import arrivals as files, loadout, paths, settings
from ..controls import ControlError
from ..portal import require_unlocked
from ..run import arguments, launch, run, session
from ..stick import format_size
from . import capture, phone, stick

INDEX = paths.STATE / "arrivals.json"
_SHARE = phone.DEVICE + ".share"
_DEVICE = re.compile(phone.ROOT + r"/devices/([A-Za-z0-9_]{1,64})/share")
_lock = asyncio.Lock()
_roots = set()
_notices = {}
_space_notice = None
_offers = {}
_rows = []
_landing = {}
_scans = {}
_pending = {}
_captures = {}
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
            row.update(sent=peer, receipt="", sentAt=time.time())
            changed = True
    if changed:
        with suppress(OSError):
            _save()


def captured(path):
    """Only finished captures reported by the local service join the feed."""
    with suppress(OSError, ValueError):
        if path.parent == capture.folder(path.suffix == ".webm") and len(_captures) < 32:
            _captures[path] = files.identity(path)


def _known(row, path):
    return path.parent in _roots or (row.get("source") == "stick" and row.get("origin") == "Capture" and
                                     path.parent == capture.folder(path.suffix == ".webm"))


def _present(row):
    if not row["path"]:
        return False
    path = Path(row["path"])
    try:
        return (path.name == row["name"] and _known(row, path) and path.parent.resolve() == path.parent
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
    status = ""
    other = row.get("other", "") if main and main == row.get("otherPeer") else ""
    if row["id"] in _scans:
        status = "checking"
    elif here and confirmed:
        status = "both"
    elif here and other:
        status = "changed"
    elif row.get("missing"):
        status = "gone"
    elif row["id"] in _pending:
        _, job = _pending[row["id"]]
        module = getattr(_host.areas, "modules", {}).get("phonefiles")
        if module and module.queued(job) == "waiting":
            status = "waiting"
    if not status and main and row.get("sent") == main and time.time() - row.get("sentAt", 0) < 300:
        status = "copying"
    return {**{k: row[k] for k in ("id", "name", "size", "kind", "when", "source", "sha256")},
            "status": status, "amount": format_size(row["size"]), "other": other,
            "program": row.get("program", files.program_name(row["name"])), "scan": row.get("scan", ""),
            "detail": row.get("detail", ""), "checked": row.get("checked", ""), "missing": row.get("missing", 0),
            "origin": row.get("origin", ""),
            "stick": here, "phone": there, "confirmed": confirmed, "canRemove": confirmed and here}


def _expire(now):
    changed = False
    for row in list(_rows):
        if row["path"] and _known(row, Path(row["path"])) and not _present(row) and not row.get("missing"):
            row["missing"] = now
            changed = True
        if row.get("missing") and now - row["missing"] >= 86400:
            _rows.remove(row)
            _pending.pop(row["id"], None)
            changed = True
    if changed:
        _save()


async def state():
    try:
        async with _lock:
            main = phone._remembered()
            _expire(time.time())
            rows = list(_landing.values()) + [_public(row, main) for row in _rows]
            if not phone.phone_link.enabled():
                main = ""
                rows = [dict(r, phone=False, confirmed=False, canRemove=False, other="", source="stick")
                        for r in rows if r["stick"] or r.get("status") == "landing"]
            rows = rows[:256]
            checked = max((r.get("checked", "") for r in rows if r.get("confirmed") and r["stick"]), default="")
            text = "\n".join(f"{r['name']} · {r['size']} bytes · {r['when']} · from {r['source']}" for r in rows)
            return {"items": rows, "main": main, "checked": checked, "stripAvailable": bool(which("mat2")),
                    "rules": loadout.read_rules(), "kinds": list(loadout.KINDS),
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
    if not row["path"] or (not _present(row) and action == "keep"):
        if main not in (row["peer"], row["receipt"]):
            raise ControlError("Choose the phone this file came from first.")
        await _message(main, "want", row)
        row.update(sent=main, sentAt=time.time())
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
    transfers = getattr(_host.areas, "modules", {}).get("phonefiles")
    if transfers:
        peer, job = _pending.get(row["id"], ("", None))
        if job and transfers.queued(job) in ("waiting", "sending"):
            if main != peer:
                raise ControlError("This file is already queued for another phone.")
            return "Waiting for the phone."
        props = await phone._properties(phone._path(main), phone.DEVICE)
        if props.get("isPaired") and not props.get("isReachable"):
            job = await transfers.queue_arrival(main, path, row["stamp"])
            _pending[row["id"]] = (main, job)
            return "Waiting for the phone."
    response = await _host.areas.call("phone", "send", {"id": main, "files": [str(path)]})
    if isinstance(response, dict) and response.get("review"):
        return response["message"]
    return "Sent to KDE Connect. Waiting for a matching receipt."


def _command(action, path):
    item = _host.controls.entry("arrivals." + action)
    return arguments(item["set"], {"file": str(path)})


async def _scan(row, path):
    """Keep the UI responsive and stop only the scan this row started."""
    process = None
    try:
        process = await session(_command("scan", path))
        output, _ = await asyncio.wait_for(process.communicate(), 120)
        match = re.search(r": ([^\r\n]{1,160}) FOUND\s*$", output.decode("utf8", "replace"))
        if not _present(row):
            return "The file changed during the check."
        if process.returncode == 0:
            row.update(scan="clear", detail=datetime.now().strftime("%H:%M"))
            return "ClamAV found no matching threats."
        if process.returncode == 1 and match:
            row.update(scan="flagged", detail=phone._label(match[1]))
            return "ClamAV flagged this file. Leave it closed."
        raise OSError()
    except asyncio.CancelledError:
        return "Stopped"
    except (OSError, TimeoutError):
        if row.get("scan") != "flagged":
            row.update(scan="failed", detail="ClamAV could not finish the check.")
        return "ClamAV could not finish the check."
    finally:
        if process and process.returncode is None:
            with suppress(ProcessLookupError):
                process.kill()
            await process.wait()
        _scans.pop(row["id"], None)
        with suppress(OSError):
            _save()


def _strip(row, path):
    if row["kind"] not in ("photo", "screenshot", "pdf") or not which("mat2"):
        raise ControlError("Install mat2 to clean a copy of this picture or PDF.", 4)
    # mat2 writes beside its input. Isolate that output, then publish only a
    # new file. A previous cleaned copy is never overwritten.
    target = path.with_name(path.stem + ".cleaned" + path.suffix)
    with tempfile.TemporaryDirectory(dir=path.parent, prefix=".arrival-") as folder:
        source = Path(folder) / path.name
        copyfile(path, source, follow_symlinks=False)
        if not _present(row) or source.is_symlink():
            raise ControlError("The file changed. Choose it again.")
        result = run(["mat2", str(source)], timeout=120)
        cleaned = Path(folder) / target.name
        if not result.ok or not cleaned.is_file() or cleaned.is_symlink() or not _present(row):
            raise ControlError("Could not clean this copy. The original is unchanged.", 1)
        try:
            os.link(cleaned, target)
        except FileExistsError as error:
            raise ControlError("There is already a cleaned copy here.") from error
    return "Saved " + target.name + ". Check it before sharing."


async def _action(row, action, main):
    await require_unlocked(_host.bus)
    if action == "show":
        _host.ShowWindow("arrivals:" + row["id"])
        return "Shown"
    if action in ("send", "keep", "offer"):
        return await _copy(row, action, main)
    if action == "stop":
        if row["id"] in _scans:
            _scans[row["id"]].cancel()
        elif row["id"] in _pending:
            peer, job = _pending[row["id"]]
            await _host.areas.call("phonefiles", "stop", {"id": peer, "job": job})
            _pending.pop(row["id"], None)
        else:
            raise ControlError("That task has finished.")
        return "Stopped"
    if not row["path"] and action in ("open", "read", "strip", "check"):
        await _copy(row, "keep", main)
        return "Asked the phone for a copy. Choose the action again when it arrives."
    path = await _local(row)
    if action == "check":
        if not which("clamscan"):
            raise ControlError("ClamAV is not installed. Install it to check the file.", 4)
        if row["id"] not in _scans:
            _scans[row["id"]] = asyncio.create_task(_scan(row, path))
            _scans[row["id"]].add_done_callback(
                lambda task: _scans.pop(row["id"], None) if _scans.get(row["id"]) is task else None)
            _host.Changed("arrivals")
        return ""
    await require_unlocked(_host.bus)
    if action in ("open", "read", "strip"):
        if row.get("scan") == "flagged" or row["id"] in _scans:
            raise ControlError("Leave this file closed.")
        if action == "strip":
            return await asyncio.to_thread(_strip, row, path)
        if action == "open" and files.is_program(path):
            raise ControlError("Read this program in Kate first. It cannot run from Arrivals.")
        command = ["kate", "--", str(path)] if action == "read" else _command("open", path)
        result = await asyncio.to_thread(launch, command)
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
        row.update(path="", stamp=[], missing=time.time())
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
        if action == "downloads":
            await require_unlocked(_host.bus)
            folder = files.download_folder()
            folder.mkdir(mode=0o700, parents=True, exist_ok=True)
            result = await asyncio.to_thread(launch, ["dolphin", str(folder)])
            if not result.ok:
                raise ControlError(result.message, 1)
            return {"ok": True, "message": "Opened Downloads"}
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
        if notice and action == "check" and key in _scans:
            message = await _scans[key]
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
    main = phone._remembered() if phone.phone_link.enabled() else ""
    decision = files.decision(loadout.read_rules(), row)
    if decision == "do nothing" or (row.get("origin") == "Capture" and decision == "ask me"):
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
        choices = ([("send", "Send to phone")] if main else []) + [("check", "Check it")]
    else:
        title = "Received from the phone" if row["path"] else "Landed on the phone"
        choices = ([("open", "Open")] if row["path"] else []) + [("keep", "Keep on both"), ("show", "Show")]
    detail = escape(row["name"]) + ", " + format_size(row["size"])
    key = await _host.notice("arrivals", title, detail, [{"id": i, "title": t} for i, t in choices],
                             tag="arrival:" + row["id"], resident=row["source"] == "stick")
    while len(_notices) >= 128:
        _notices.pop(next(iter(_notices)))
    _notices[key] = (row["id"], main, [i for i, _ in choices])


async def _finished(path, peer, stamp, origin=""):
    digest = await asyncio.to_thread(files.fingerprint, path, stamp)
    async with _lock:
        if files.identity(path) != stamp or any(r["path"] == str(path) and r["stamp"] == stamp for r in _rows):
            return
        if peer:
            _rows[:] = [r for r in _rows if r["path"] or r["peer"] != peer or r["sha256"] != digest]
        previous = next((r for r in _rows if r["path"] == str(path) and r["receipt"]), None)
        prior = {}
        if previous:
            if previous["sha256"] == digest:
                prior.update(receipt=previous["receipt"], checked=previous.get("checked", ""))
            else:
                prior.update(other=previous["sha256"], otherPeer=previous["receipt"])
            _rows.remove(previous)
        kind = "screenshot" if origin == "Capture" and path.suffix == ".png" else files.kind(path.name)
        row = _add(path=str(path), stamp=stamp, name=path.name, kind=kind, origin=origin,
                   size=stamp[2], sha256=digest, source="phone" if peer else "stick", peer=peer,
                   program=files.is_program(path), **prior)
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
                    row["checked"] = datetime.now().astimezone().isoformat(timespec="seconds") if data["kept"] else ""
                    row.pop("sentAt", None)
                    if _pending.get(row["id"], (None,))[0] == peer:
                        _pending.pop(row["id"], None)
            _save()
        elif not any(r["peer"] == peer or _present(r) for r in matches):
            await _announce(_add(peer=peer, source="phone", **data))


class Changes(FileSystemEventHandler):
    def __init__(self, schedule):
        self.schedule = schedule

    def on_any_event(self, event):
        if not event.is_directory and event.event_type in ("created", "modified", "closed", "moved", "deleted"):
            if event.event_type == "moved":
                _host.loop.call_soon_threadsafe(self.schedule, Path(event.src_path))
            path = event.dest_path if event.event_type == "moved" else event.src_path
            origin = "Browser" if event.event_type == "moved" and event.src_path.endswith((".part", ".crdownload")) else ""
            _host.loop.call_soon_threadsafe(self.schedule, Path(path), "", origin)


async def watch():
    observer = Observer()
    watches, waiting = {}, {}
    queue = asyncio.Queue(maxsize=128)

    def schedule(path, peer="", origin=""):
        if path.parent not in _roots:
            return
        if path.suffix.lower() in (".part", ".crdownload") and files.normal(path.stem):
            if len(_landing) >= 32 and path not in _landing:
                return
            try:
                size = files.identity(path)[2]
                if path not in _landing:
                    _landing[path] = {"id": uuid4().hex, "status": "landing", "name": path.stem,
                                      "kind": files.kind(path.stem), "source": "stick", "origin": "Browser", "stick": False,
                                      "phone": False, "canRemove": False, "confirmed": False, "sha256": "",
                                      "when": datetime.now().astimezone().isoformat(timespec="seconds")}
                _landing[path].update(size=size, amount=format_size(size))
            except (ValueError, OSError):
                _landing.pop(path, None)
            return
        if not files.normal(path.name):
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
            origin = origin or previous[3]
        waiting[path] = (stamp, peer, time.monotonic() + 2, origin)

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
                    extras = _host.areas.modules.get("phoneextras")
                    if extras and extras.receive(peer, *message.body):
                        continue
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
        last_landing = {}
        while True:
            now = time.monotonic()
            sizes = {path: row["size"] for path, row in _landing.items()}
            if sizes != last_landing:
                last_landing = sizes
                _host.Changed("arrivals")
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
            for path in list(_captures):
                stamp = _captures.pop(path)
                with suppress(OSError, ValueError, ControlError):
                    if path.parent.resolve() == path.parent:
                        await _finished(path, "", stamp, "Capture")
            for path, (stamp, peer, ready, origin) in list(waiting.items()):
                if now < ready or waiting.get(path) != (stamp, peer, ready, origin):
                    continue
                del waiting[path]
                with suppress(OSError, ValueError, ControlError, RecursionError):
                    if path.parent not in _roots or path.parent.resolve() != path.parent:
                        continue
                    if files.identity(path) != stamp:
                        schedule(path, peer, origin)
                        continue
                    await _finished(path, peer, stamp, origin)
            await asyncio.sleep(.3)
    finally:
        _host.bus.remove_message_handler(signal)
        incoming.cancel()
        scans = list(_scans.values())
        for scan in scans:
            scan.cancel()
        await asyncio.gather(incoming, *scans, return_exceptions=True)
        _landing.clear()
        _captures.clear()
        _pending.clear()
        observer.stop()
        await asyncio.to_thread(observer.join)
        _offers.clear()
