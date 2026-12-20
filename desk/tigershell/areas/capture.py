"""Capture through Spectacle and read selected text locally with Tesseract."""
import asyncio
from contextlib import suppress
from datetime import datetime
from pathlib import Path
import re
import stat
from time import monotonic
from uuid import uuid4

from .. import paths
from ..controls import ControlError
from ..portal import _call, require_unlocked
from ..run import arguments, interactive, launch, run
from . import front

_MODES = ("area", "window", "screen", "record", "text")
_host = None
_job = None
_mode = ""
_started = 0
_recorder = None
_notices = {}


def bind(host):
    global _host
    _host = host


def recording():
    if _mode == "record" and _job and not _job.done():
        return int(monotonic() - _started)
    return None


def state():
    return {"busy": bool(_job and not _job.done()), "mode": _mode, "elapsed": recording(),
            "modes": [{"id": mode, "title": _entry(mode)["title"]} for mode in _MODES]}


def _entry(mode):
    return _host.controls.entry("capture." + mode)


def folder(video):
    folder = "Videos" if video else "Pictures"
    root = Path.home() / folder
    config = paths.CONFIG.parent / "user-dirs.dirs"
    if config.is_file():
        for line in config.read_text(encoding="utf-8").splitlines():
            match = re.fullmatch(f'XDG_{folder.upper()}_DIR="([^"]+)"', line)
            if match:
                directory = Path(match[1].replace("$HOME/", str(Path.home()) + "/", 1))
                if directory.is_absolute() and directory != Path.home() and ".." not in directory.parts:
                    root = directory
    return root / "Captures"


def _path(mode, app):
    video = mode == "record"
    dest = folder(video)
    dest.mkdir(mode=0o700, parents=True, exist_ok=True)
    if dest.is_symlink():
        raise ControlError("Choose an ordinary Captures folder in your media folder.", 1)
    label = re.sub(r"[^A-Za-z0-9_-]+", "-", app.split(".")[-1]).strip("-")[:48] or "Desktop"
    stamp = datetime.now().strftime("%Y-%m-%d %H-%M-%S")
    return dest / f"{stamp} {label} {uuid4().hex[:8]}.{'webm' if video else 'png'}"


def _identity(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size == 0:
        raise ControlError("The capture is empty or has moved.", 1)
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns


async def _copy(path, mode):
    await require_unlocked(_host.bus)
    if mode == "text":
        result = await asyncio.to_thread(run, arguments(_entry(mode)["set"], {"file": path}), timeout=90)
        if not result.ok or not result.output.strip():
            raise ControlError("No words copied. Check the selection and the English and Bangla language packs.", 1)
        data, mime = result.output.rstrip("\f\n").encode("utf-8"), "text/plain;charset=utf-8"
    elif mode == "record":
        data, mime = (path.as_uri() + "\r\n").encode("ascii"), "text/uri-list"
    else:
        data, mime = await asyncio.to_thread(path.read_bytes), "image/png"
    await require_unlocked(_host.bus)
    result = await asyncio.to_thread(run, ["wl-copy", "--type", mime], stdin=data, forks=True)
    if not result.ok:
        raise ControlError("Could not copy from this capture. Open the file to try again.", 1)


async def _finished(path, mode):
    identity = _identity(path)
    if "arrivals" in _host.areas.modules:
        _host.areas.modules["arrivals"].captured(path)
    heading = "Recording saved" if mode == "record" else "Picture saved"
    detail = path.name
    if mode == "text":
        try:
            await _copy(path, mode)
            heading = "Text copied"
        except ControlError as error:
            detail = f"{path.name}\n{error}"
    actions = [{"id": "copy", "title": "Copy"}, {"id": "open", "title": "Open"}]
    if "phone" in _host.areas.modules and (paths.UI / "Phone.qml").is_file():
        actions.append({"id": "send", "title": "Send to phone"})
    key = await _host.notice("capture", heading, detail, actions)
    while len(_notices) >= 128:
        _notices.pop(next(iter(_notices)))
    _notices[key] = (path, mode, identity, {a["id"] for a in actions})


def _remember_recorder(process):
    global _recorder
    _recorder = process


async def _stop():
    """Activate the recording tray item of this exact Spectacle instance."""
    await require_unlocked(_host.bus)
    process = _recorder
    if process is None or process.returncode is not None or recording() is None:
        raise ControlError("There is no recording to stop.")
    watcher = "org.kde.StatusNotifierWatcher"
    dbus = "org.freedesktop.DBus"
    items, = await _call(_host.bus, watcher, "/StatusNotifierWatcher", dbus + ".Properties",
                         "Get", "ss", [watcher, "RegisteredStatusNotifierItems"])
    for address in items.value:
        service, _, path = address.partition("/")
        if not service:
            continue
        try:
            owner, = await _call(_host.bus, dbus, "/org/freedesktop/DBus", dbus,
                                 "GetNameOwner", "s", [service])
            pid, = await _call(_host.bus, dbus, "/org/freedesktop/DBus", dbus,
                               "GetConnectionUnixProcessID", "s", [owner])
        except ControlError:
            continue  # An unrelated tray item may already have disappeared.
        if pid == process.pid and process is _recorder and process.returncode is None:
            await _call(_host.bus, owner, "/" + (path or "StatusNotifierItem"),
                        "org.kde.StatusNotifierItem", "Activate", "ii", [0, 0])
            return {"ok": True, "message": "Finishing the recording…"}
    raise ControlError("Finish selecting the area or stop the recording in Spectacle.")


async def _take(mode, app, pid, recipient=""):
    global _mode, _recorder
    try:
        path = await asyncio.to_thread(_path, mode, app)
        source = _entry("area" if mode == "text" else mode)
        await require_unlocked(_host.bus)
        if mode == "window":
            await front.return_to(pid)
        # -i keeps this request independent of any already open Spectacle editor.
        options = {"started": _remember_recorder} if mode == "record" else {}
        result = await interactive(arguments(source["set"], {"file": path}), **options)
        if not result.ok:
            raise ControlError(result.message, 1)
        if path.exists():
            if recipient:
                from . import phone
                _identity(path)
                await require_unlocked(_host.bus)
                await phone.authorized(recipient, "commands")
                await _host.areas.call("phone", "send", {"id": recipient, "files": [str(path)]})
                await _host.notice("capture", "Picture sent to KDE Connect", path.name)
                return
            await _finished(path, mode)
        else:
            await _host.notice("capture", "Capture cancelled", "No file was saved.")
    except (OSError, ValueError, ControlError, TimeoutError) as error:
        await _host.notice("capture", "Capture stopped", str(error))
    finally:
        _recorder = None
        _mode = ""
        _host.Changed("capture")


async def _respond(args):
    key, choice = args.get("id"), args.get("action")
    record = _notices.pop(key, None) if isinstance(key, str) else None
    if not record or not isinstance(choice, str) or choice not in record[3]:
        raise ControlError("Choose an action from the capture notification.")
    path, mode, identity, _ = record
    try:
        await require_unlocked(_host.bus)
        if _identity(path) != identity:
            raise ControlError("The file changed. Check it in Files first.", 1)
        if choice == "send":
            return await _host.areas.call("phone", "send", {"files": [str(path)]})
        if choice == "open":
            result = await asyncio.to_thread(launch, ["xdg-open", str(path)])
            if not result.ok:
                raise ControlError(result.message, 1)
            return {"ok": True, "message": "Opened"}
        await _copy(path, mode)
        return {"ok": True, "message": "Copied"}
    except (OSError, ValueError, ControlError, TimeoutError) as error:
        await _host.notice("capture", "Check the saved capture", str(error))
        raise ControlError("Could not use the saved capture.", 1) from error


async def act(action, args):
    if action == "stop" and not args:
        return await _stop()
    if action == "notice":
        return await _respond(args)
    if action not in _MODES or args:
        raise ControlError("Choose area, window, screen, record or text.")
    return start(action)


def start(action, recipient=""):
    global _job, _mode, _started
    if _job and not _job.done():
        raise ControlError("Finish the current capture in Spectacle first.", 1)
    current = front.behind_panel()
    _mode = action
    _started = monotonic()
    _job = asyncio.create_task(_take(action, current.get("resourceClass", ""), current.get("pid", 0), recipient))
    _host.Changed("capture")
    return {"ok": True, "message": "Capture requested"}


async def watch():
    try:
        await asyncio.Future()
    finally:
        if _job:
            _job.cancel()
            with suppress(asyncio.CancelledError):
                await _job
        _notices.clear()
