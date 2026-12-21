"""Phone tabs. Read through the paired device and keep selections in this session."""
import asyncio
from contextlib import suppress
import os
from pathlib import Path
import re
import tempfile
from time import monotonic, time
from uuid import uuid4

from dbus_fast import MessageType

from .. import arrivals
from ..controls import ControlError
from ..portal import require_unlocked
from ..run import arguments, launch
from ..stick import format_size
from . import phone, _phone_storage as storage

_SMS = phone.DEVICE + ".conversations"
_NOTICES = phone.DEVICE + ".notifications"
_TABS = ("photos", "files", "messages", "notices")
_host = None
_sources = {}
_jobs = {}
_changed = asyncio.Event()


def bind(host):
    global _host
    _host = host


def _message(value):
    row = getattr(value, "value", value)
    if not isinstance(row, (tuple, list)) or len(row) < 8:
        return None
    _, body, addresses, date, kind, _, thread, uid = row[:8]
    if (not isinstance(body, str) or not body or not isinstance(addresses, list)
            or kind not in (1, 2) or type(date) is not int or type(thread) is not int or thread < 0):
        return None
    names = [phone._label(a[0]) for a in addresses[:12] if isinstance(a, (tuple, list)) and a]
    return {"id": str(thread), "name": ", ".join(names) or "Unknown number", "date": date // 1000,
            "text": body[:4096], "sent": kind == 2, "uid": str(uid)}


async def _messages(path, thread):
    latest = await phone._call(path, _SMS, "activeConversations")
    rows = [row for item in latest if (row := _message(item))]
    rows.sort(key=lambda item: -item["date"])
    if not rows:
        return {"items": [], "conversation": []}
    current = next((row for row in rows if row["id"] == thread), rows[0])
    history = {current["uid"]: current}
    owner = await phone._call("/org/freedesktop/DBus", phone._DBUS, "GetNameOwner", "s",
                              [phone.BUS], destination=phone._DBUS)

    def receive(msg):
        if (msg.message_type == MessageType.SIGNAL and msg.path == path and msg.sender == owner
                and msg.interface == _SMS and msg.member == "conversationUpdated" and msg.body):
            item = _message(msg.body[0])
            if item and item["id"] == current["id"] and len(history) < 50:
                history[item["uid"]] = item

    # phone.watch already subscribes to the daemon's signal namespace. KDE
    # streams the cached conversation, followed by older messages if available.
    _host.bus.add_message_handler(receive)
    try:
        await phone._call(path, _SMS, "requestConversation", "xii", [int(current["id"]), 0, 50])
        await asyncio.sleep(.45)
    finally:
        _host.bus.remove_message_handler(receive)
    return {"items": rows[:200], "thread": current["id"],
            "conversation": sorted(history.values(), key=lambda item: item["date"])}


async def _notices(path):
    base = path + "/notifications"
    ids = await phone._call(base, _NOTICES, "activeNotifications")

    async def one(key):
        with suppress(ControlError):
            item = await phone._properties(base + "/" + key, _NOTICES + ".notification")
            app = phone._label(item.get("appName", ""))
            title = phone._label(item.get("title", ""))
            return {"id": key, "name": title or app, "app": app if title and app != title else "",
                    "text": str(item.get("text", ""))[:4096]}
        return None

    rows = await asyncio.gather(*(one(key) for key in ids[:100] if phone._ID.fullmatch(key)))
    return {"items": [row for row in rows if row]}


async def _read(device, tab, args):
    key = device["id"]
    path = phone._path(key)
    if not device["reachable"]:
        raise ControlError("The phone is out of reach.", 4)
    if tab in ("photos", "files"):
        if not device["permissions"].get("files"):
            raise ControlError("Files is off for this phone.", 4)
        root, shared = await storage.mount(key, device.get("links") == ["bluetooth"])
        items, sources = await asyncio.to_thread(storage.listing, root, shared, tab == "photos", args.get("folder", ""))
        await phone.authorized(key, "files")
        _sources[key, tab] = sources
        return {"items": items}
    plugin = "kdeconnect_sms" if tab == "messages" else "kdeconnect_notifications"
    if not await phone._call(path, phone.DEVICE, "hasPlugin", "s", [plugin]):
        raise ControlError("Open KDE Connect on the phone and allow " + tab + ".", 4)
    return await (_messages(path, args.get("thread")) if tab == "messages" else _notices(path))


async def _browse(device, tab, args):
    try:
        result = await _read(device, tab, args)
        await require_unlocked(_host.bus)
        return {**result, "why": ""}
    except ControlError as error:
        return {"items": [], "why": str(error)}
    except (OSError, ValueError, RuntimeError):
        return {"items": [], "why": "The phone folder is unavailable. Check the link and try again."}


async def state():
    await require_unlocked(_host.bus)
    try:
        data = await phone.state()
        device = phone._find(data, data["main"], paired=True)
    except ControlError as error:
        return {tab: {"items": [], "why": str(error)} for tab in _TABS}
    # Serialize reads to avoid asking KDE Connect to mount twice.
    return {tab: await _browse(device, tab, {}) for tab in _TABS}


def _paths(files):
    try:
        phone._files(files)
        return [(Path(value), arrivals.identity(Path(value))) for value in files]
    except (ValueError, OSError) as error:
        raise ControlError("Choose ordinary files you can read.") from error


async def _identity(key):
    # The device ID can be reused after unpairing. Require the same certificates.
    info = await phone._call(phone._path(key), phone.DEVICE, "encryptionInfo")
    pair = re.findall(r"(?:[a-fA-F0-9]{2}:){31}[a-fA-F0-9]{2}", info or "")
    if len(pair) != 2 or pair[0] == pair[1]:
        raise ControlError("Connect the phone again before sending files.", 4)
    return tuple(pair)


def _row(job):
    status = job["status"]
    size = format_size(job["stamp"][2])
    amount = format_size(round(job["stamp"][2] * job["progress"]))
    if amount.split()[-1] == size.split()[-1]:
        amount = amount.split()[0]
    return {"id": job["id"], "name": job["source"].name, "direction": job["direction"],
            "size": size, "done": amount, "progress": job["progress"], "status": status,
            "why": job.get("why", ""), "time": job.get("time", 0),
            "action": {"failed": "retry", "waiting": "stop", "moving": "stop", "here": "show"}.get(status, "")}


def _set(job, status, why=""):
    job.update(status=status, why=why)
    _host.Changed("phonefiles")
    if job.get("arrival"):
        _host.Changed("arrivals")


async def _check(job):
    await require_unlocked(_host.bus)
    await phone.authorized(job["key"], "files")
    if job["identity"] != await _identity(job["key"]):
        raise ControlError("Pairing changed. Choose the file again.", 4)


async def _keep(job):
    path, stamp = job["source"], job["stamp"]
    root, _ = await storage.mount(job["key"])
    folder = arrivals.download_folder()
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    destination = folder / path.name
    if destination.exists():
        raise FileExistsError()
    _set(job, "moving")
    with await asyncio.to_thread(storage.read_source, root, path, stamp) as source:
        with tempfile.NamedTemporaryFile(dir=folder, prefix=".phone-", suffix=".part") as partial:
            count = 0
            last = monotonic()
            while chunk := await asyncio.to_thread(source.read, 256 * 1024):
                if job["status"] == "stopped":
                    return
                count += len(chunk)
                if count > stamp[2]:
                    raise ControlError("The file changed. Choose it again.")
                await asyncio.to_thread(partial.write, chunk)
                if monotonic() - last > .25:
                    job["progress"] = count / max(stamp[2], 1)
                    _host.Changed("phonefiles")
                    last = monotonic()
            await asyncio.to_thread(partial.flush)
            if count != stamp[2] or await asyncio.to_thread(arrivals.identity, path) != stamp:
                raise ControlError("The file changed. Choose it again.")
            await _check(job)
            if job["status"] == "stopped":
                return
            # This atomic link fails if another copy arrived in the meantime.
            os.link(partial.name, destination)
    job.update(progress=1, time=int(time()), local=destination)
    _set(job, "here")
    if job.get("open"):
        # Never give an editor a writable path on the phone.
        entry = _host.controls.entry("arrivals.open")
        command = arguments(entry["set"], {"file": str(destination)})
        result = await asyncio.to_thread(launch, command)
        if not result.ok:
            _set(job, "here", "Saved. Open it from Downloads.")
    if "arrivals" in _host.areas.modules:
        with suppress(ControlError, OSError, ValueError):
            await _host.areas.modules["arrivals"]._finished(destination, job["key"], arrivals.identity(destination))


async def _run(job):
    try:
        await _check(job)
        if job["status"] != "waiting":
            return
        if job["direction"] == "from":
            await _keep(job)
            return
        if await asyncio.to_thread(arrivals.identity, job["source"]) != job["stamp"]:
            raise ControlError("The file changed. Choose it again.")
        if job["status"] != "waiting":
            return
        # The share plugin reports only aggregate in-flight counts. A handoff
        # is neither progress in bytes nor a receipt from the other end.
        _set(job, "sending")
        if job.get("reviewed"):
            await phone.send_reviewed([(job["source"], tuple(job["stamp"]))], job["key"])
            _set(job, "handed")
        else:
            result = await _host.areas.call("phone", "send", {"id": job["key"], "files": [str(job["source"])]})
            _set(job, "review" if isinstance(result, dict) and result.get("review") else "handed")
    except FileExistsError:
        _set(job, "failed", "A file with that name is already in Downloads.")
    except ControlError as error:
        if job["status"] != "stopped":
            _set(job, "uncertain" if job["status"] == "sending" else "failed", str(error))
    except (OSError, ValueError) as error:
        if job["status"] != "stopped":
            _set(job, "failed", "There is not enough space in Downloads." if getattr(error, "errno", 0) == 28
                 else "Check the file and the phone link.")


def forget(key):
    for tab in _TABS:
        _sources.pop((key, tab), None)
    for token, job in list(_jobs.items()):
        if job["key"] == key:
            job["status"] = "stopped"
            del _jobs[token]


def _queue(key, direction, entries, identity, open_here=False, *, reviewed=False):
    if not entries:
        raise ControlError("Choose a file first.")
    if len(_jobs) + len(entries) > 256:
        raise ControlError("Finish the current transfers first.")
    for path, stamp in entries:
        token = uuid4().hex
        _jobs[token] = {"id": token, "key": key, "source": path, "stamp": stamp, "direction": direction,
                        "identity": identity, "status": "waiting", "progress": 0, "open": open_here,
                        "reviewed": reviewed}
    _changed.set()
    _host.Changed("phonefiles")
    return token


async def queue_arrival(key, path, stamp):
    """A waiting Arrivals row uses the same delivery and cancellation as a drop."""
    token = _queue(key, "to", [(path, stamp)], await _identity(key))
    _jobs[token]["arrival"] = True
    return token


def queued(token):
    return _jobs.get(token, {}).get("status", "")


def moving():
    return next((_row(job) for job in _jobs.values() if job["status"] in ("moving", "sending")), {})


def disconnect():
    _sources.clear()
    for job in _jobs.values():
        if job["status"] in ("waiting", "moving", "sending"):
            _set(job, "stopped")


async def act(action, args):
    await require_unlocked(_host.bus)
    key = args.get("id")
    phone._path(key)
    if action == "leave":
        for tab in _TABS:
            _sources.pop((key, tab), None)
        for token, job in list(_jobs.items()):
            if job["key"] == key and job["status"] not in ("waiting", "moving", "sending"):
                del _jobs[token]
        return {"ok": True}
    if action == "transfers":
        return {"ok": True, "items": [_row(job) for job in _jobs.values() if job["key"] == key]}
    if action in ("stop", "retry", "show"):
        job = _jobs.get(str(args.get("job")))
        if not job or key != job["key"] or _row(job)["action"] != action:
            raise ControlError("That transfer is no longer available.")
        if action == "show":
            await phone._call("/org/freedesktop/FileManager1", "org.freedesktop.FileManager1", "ShowItems",
                              "ass", [[job["local"].as_uri()], ""], destination="org.freedesktop.FileManager1")
        elif action == "stop":
            _set(job, "stopped")
        else:
            job["progress"] = 0
            _set(job, "waiting")
            _changed.set()
        return {"ok": True}
    device = phone._find(await phone.state(), key, paired=True)
    if action == "browse" and args.get("tab") in _TABS:
        return {"ok": True, **await _browse(device, args["tab"], args)}
    if action == "count" and device["permissions"].get("files"):
        try:
            root, _ = await storage.mount(key, device.get("links") == ["bluetooth"])
            count = await asyncio.to_thread(storage.count, root, args.get("folder"))
            await require_unlocked(_host.bus)
            return {"ok": True, "count": count}
        except (ValueError, OSError) as error:
            raise ControlError("The folder is unavailable.", 4) from error
    if action in ("measure", "send", "keep", "open"):
        if not device["permissions"].get("files"):
            raise ControlError("Turn on Files for this phone first.")
        if action in ("keep", "open"):
            ids = args.get("items")
            sources = {**_sources.get((key, "photos"), {}), **_sources.get((key, "files"), {})}
            if (not isinstance(ids, list) or not 1 <= len(ids) <= 100
                    or not all(isinstance(item, str) and item in sources for item in ids)):
                raise ControlError("Choose files from this phone again.")
            entries = [sources[item] for item in dict.fromkeys(ids)]
            if action == "open" and (len(entries) != 1 or entries[0][0].suffix.lower() not in
                                      (".txt", ".pdf", ".md", ".csv", ".mp3", ".mp4", ".ogg", ".wav")):
                raise ControlError("Keep a copy and review this file in Downloads first.")
        else:
            entries = await asyncio.to_thread(_paths, args.get("files"))
        if action == "measure":
            return {"ok": True, "size": format_size(sum(stamp[2] for _, stamp in entries))}
        if action == "send":
            from . import cover
            if await cover.begin([path for path, _ in entries], key):
                return {"ok": True, "message": "Review the picture before sending."}
        _queue(key, "to" if action == "send" else "from", entries, await _identity(key), action == "open")
        return {"ok": True, "message": ""}
    raise ControlError("Choose a phone tab or a transfer.")


async def watch():
    # React only to changes, including a previously unreachable phone rejoining.
    def signal(msg):
        if msg.message_type != MessageType.SIGNAL or not (msg.path or "").startswith(phone.ROOT):
            return
        if msg.interface in (phone.DAEMON, phone.DEVICE):
            _changed.set()
        if msg.interface == _NOTICES or (msg.interface == _SMS and msg.member in
                                         ("conversationCreated", "conversationRemoved")):
            _host.Changed("phonecontent")

    _host.bus.add_message_handler(signal)
    try:
        while True:
            await _changed.wait()
            _changed.clear()
            for job in list(_jobs.values()):
                if job["status"] != "waiting":
                    continue
                with suppress(ControlError):
                    props = await phone._properties(phone._path(job["key"]), phone.DEVICE)
                    if not props.get("isPaired"):
                        forget(job["key"])
                    elif props.get("isReachable"):
                        await _run(job)
    finally:
        _host.bus.remove_message_handler(signal)
        _jobs.clear()
        _sources.clear()
