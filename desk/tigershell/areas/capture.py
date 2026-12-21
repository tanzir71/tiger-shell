"""Capture through Spectacle and read selected text locally with Tesseract."""
import asyncio
from contextlib import suppress
from datetime import datetime
import errno
from html import escape
import os
from pathlib import Path
import re
import shutil
import stat
from time import monotonic
from uuid import uuid4

from .. import notebook, paths
from ..controls import ControlError
from ..portal import _call, require_unlocked
from ..run import arguments, interactive, launch, run
from . import front, notes

_MODES = ("area", "window", "screen", "record", "text")
_host = None
_job = None
_mode = ""
_started = None
_output = None
_target = "area"
_pointer = True
_recorder = None
_notices = {}


def bind(host):
    global _host
    _host = host


def recording():
    if _mode == "record" and _job and not _job.done() and _started is not None:
        return int(monotonic() - _started)
    return None


def state():
    size = 0
    if _output and _mode == "record":
        with suppress(OSError):
            size = _output.lstat().st_size
    return {"busy": bool(_job and not _job.done()), "mode": _mode, "elapsed": recording(),
            "target": _target, "pointer": _pointer, "bytes": size,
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
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


class NoWords(ControlError):
    pass


async def _read_text(path):
    result = await asyncio.to_thread(run, arguments(_entry("text")["set"], {"file": str(path)}), timeout=90)
    if not result.ok:
        raise ControlError("Check the English and Bangla language packs.", 1)
    if not result.output.strip():
        raise NoWords("Choose a smaller part, with the text larger on the screen.", 1)
    return result.output.rstrip("\f\n")


async def _copy(path, mode):
    await require_unlocked(_host.bus)
    words = ""
    if mode == "text":
        words = await _read_text(path)
        data, mime = words.encode("utf-8"), "text/plain;charset=utf-8"
    elif mode == "record":
        data, mime = (path.as_uri() + "\r\n").encode("ascii"), "text/uri-list"
    else:
        data, mime = await asyncio.to_thread(path.read_bytes), "image/png"
    await require_unlocked(_host.bus)
    result = await asyncio.to_thread(run, ["wl-copy", "--type", mime], stdin=data, forks=True)
    if not result.ok:
        raise ControlError("Could not copy from this capture. Open the file to try again.", 1)
    return words


async def _result(path, mode, identity, title, detail, choices, *, icon="tiger-camera"):
    actions = [{"id": key, "title": label} for key, label in choices]
    key = await _host.notice("capture", title, detail, actions, icon=icon)
    if actions:
        while len(_notices) >= 128:
            _notices.pop(next(iter(_notices)))
        _notices[key] = (path, mode, identity, {action["id"] for action in actions})
    return key


def _arrived(path):
    if "arrivals" in _host.areas.modules:
        _host.areas.modules["arrivals"].captured(path)


async def _finished(path, mode):
    identity = _identity(path)
    _arrived(path)
    video = mode == "record"
    heading = "Recording saved" if video else "Picture saved"
    detail = "In Captures"
    choices = []
    if not video:
        try:
            words = await _copy(path, mode)
        except NoWords as error:
            return await _result(path, mode, identity, "No words found", str(error),
                                 [("retry", "Try again")], icon="tiger-text-aa")
        except ControlError as error:
            detail = f"Saved in Captures. {error}"
            choices.append(("copy", "Copy"))
        else:
            if mode == "text":
                count = len(words.split())
                short = " ".join(words.split())
                if len(short) > 66:
                    short = short[:65].rsplit(" ", 1)[0] + "…"
                return await _result(path, mode, identity, f"{count} word{'s' if count != 1 else ''} copied",
                                     "“" + escape(short, quote=False) + "”", [("slate", "Open in Slate"), ("keep", "Keep in notes")],
                                     icon="tiger-text-aa")
            detail = "In Captures, and copied"
    else:
        choices.append(("copy", "Copy"))
    if not video:
        choices.append(("cover", "Cover"))
        choices.append(("keep", "Keep in notes"))
    choices.append(("open", "Open"))
    from .. import phone_link
    if phone_link.enabled() and "phone" in _host.areas.modules and (paths.UI / "Phone.qml").is_file():
        choices.append(("send", "Send to phone"))
    if not video:
        choices.append(("delete", "Delete"))
    await _result(path, mode, identity, heading, detail, choices)


async def _no_room(path, mode):
    identity = None
    detail = "The stick is full. Make room and try again."
    choices = [("room", "Make room")]
    if path and mode == "record":
        with suppress(OSError, ControlError):
            identity = _identity(path)
            _arrived(path)
            detail = "The stick is full. Check the partial recording in Captures."
            choices.append(("open", "Show"))
    await _result(path, mode, identity, "The recording stopped" if mode == "record" else "No room for the picture",
                  detail, choices, icon="tiger-warning")


def _open_note(words):
    folder = Path.home() / "Notes"
    folder.mkdir(mode=0o700, exist_ok=True)
    note = folder / f"Capture {datetime.now():%Y-%m-%d %H-%M-%S} {uuid4().hex[:8]}.md"
    # Write a literal Markdown code block, even for recognized links or markup.
    with os.fdopen(os.open(note, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as stream:
        for line in words.splitlines():
            stream.write("    " + line + "\n")
    return launch(["slate", str(note)])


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


def _spectacle(mode, path):
    source = _entry("area" if mode == "text" else mode)
    argv = arguments(source["set"], {"file": str(path)})
    if mode == "record":
        argv[argv.index("-R") + 1] = {"area": "region", "screen": "screen", "window": "window"}[_target]
        if _pointer:
            argv.append("--pointer")
    return argv


async def _recording_progress(path):
    global _started
    # Spectacle creates the WebM after the selection. Its tray item also
    # becomes available at that point, not when the process is launched.
    while not path.is_file():
        await asyncio.sleep(.25)
    _started = monotonic()
    _host.Changed("capture")
    while True:
        await asyncio.sleep(1)
        with suppress(OSError, ControlError, TimeoutError):
            if _full(path):
                await _stop()
                return True


def _full(path):
    # Leave room for the recorder to finish its container and write the index.
    return shutil.disk_usage(path.parent).free < 8 * 1024 * 1024


async def _choose_screen(output):
    """Use Spectacle's active-screen mode only after KWin confirms the requested output."""
    name, index = output
    kwin = ("org.kde.KWin", "/KWin", "org.kde.KWin", "activeOutputName")
    active, = await _call(_host.bus, *kwin)
    if active != name:
        await _call(_host.bus, "org.kde.kglobalaccel", "/component/kwin", "org.kde.kglobalaccel.Component",
                    "invokeShortcut", "s", [f"Switch to Screen {index}"])
        for _ in range(8):
            await asyncio.sleep(.05)
            active, = await _call(_host.bus, *kwin)
            if active == name:
                break
        else:
            raise ControlError("The displays changed. Choose the screen again.")


async def _take(mode, app, pid, recipient="", output=None):
    global _mode, _recorder, _started, _output
    path = progress = None
    try:
        path = await asyncio.to_thread(_path, mode, app)
        _output = path
        if _full(path):
            await _no_room(path, mode)
            return
        await require_unlocked(_host.bus)
        if mode == "window":
            await front.return_to(pid)
        if output:
            await _choose_screen(output)
            await require_unlocked(_host.bus)
        # -i keeps this request independent of any already open Spectacle editor.
        if mode == "record":
            progress = asyncio.create_task(_recording_progress(path))
        options = {"started": _remember_recorder} if progress else {}
        result = await interactive(_spectacle(mode, path), **options)
        if progress:
            progress.cancel()
            with suppress(asyncio.CancelledError):
                if await progress:
                    await _no_room(path, mode)
                    return
        if _full(path) and (not result.ok or mode == "record" or not path.exists()):
            await _no_room(path, mode)
            return
        if not result.ok:
            raise ControlError(result.message, 1)
        if path.exists():
            if recipient:
                from . import cover, phone
                _identity(path)
                await require_unlocked(_host.bus)
                await phone.authorized(recipient, "commands")
                await cover.begin([path], recipient, remote=True)
                return
            await _finished(path, mode)
        else:
            await _host.notice("capture", "Nothing was captured", "No file was saved.", icon="tiger-camera")
    except (OSError, ValueError, ControlError, TimeoutError) as error:
        if isinstance(error, OSError) and error.errno in (errno.ENOSPC, errno.EDQUOT):
            await _no_room(path, mode)
        else:
            await _host.notice("capture", "Capture stopped", str(error), icon="tiger-warning")
    finally:
        if progress and not progress.done():
            progress.cancel()
            with suppress(asyncio.CancelledError):
                await progress
        _recorder = _started = _output = None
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
        if choice == "room":
            _host.ShowWindow("stick")
            return {"ok": True}
        if choice == "retry":
            return start("text")
        if _identity(path) != identity:
            raise ControlError("The file changed. Check it in Files first.", 1)
        if choice == "cover":
            from . import cover
            await cover.begin([path])
            return {"ok": True}
        if choice == "keep":
            if mode == "text":
                entry = notebook.Entry("Capture", await _read_text(path))
            else:
                entry = notebook.Entry("Capture", picture=await asyncio.to_thread(path.read_bytes))
            if _identity(path) != identity:
                raise ControlError("The picture changed. Choose it again.")
            return await notes.keep(entry)
        if choice == "send":
            if mode == "reviewed":
                from . import cover
                return await cover.send(key)
            return await _host.areas.call("phone", "send", {"files": [str(path)]})
        if choice == "open":
            result = await asyncio.to_thread(launch, ["xdg-open", str(path)])
            if not result.ok:
                raise ControlError(result.message, 1)
            return {"ok": True, "message": "Opened"}
        if choice == "delete":
            result = await asyncio.to_thread(run, ["gio", "trash", "--", str(path)])
            if not result.ok:
                raise ControlError("Could not move the picture to the bin.")
            return {"ok": True, "message": "Moved to the bin"}
        if choice == "slate":
            words = await _read_text(path)
            await require_unlocked(_host.bus)
            if _identity(path) != identity:
                raise ControlError("The picture changed. Read it again.")
            result = await asyncio.to_thread(_open_note, words)
            if not result.ok:
                raise ControlError("The words are in Notes. Check that Slate is installed.")
            return {"ok": True, "message": "Opened in Slate"}
        await _copy(path, mode)
        return {"ok": True, "message": "Copied"}
    except (OSError, ValueError, ControlError, TimeoutError) as error:
        await _host.notice("capture", "Check the saved capture", str(error))
        raise ControlError("Could not use the saved capture.", 1) from error


async def act(action, args):
    if action == "preview":
        number = args.get("notification")
        if type(number) is not int:
            raise ControlError("Choose a picture notification.")
        await require_unlocked(_host.bus)
        record = _notices.get(_host.notification_ids.get(number))
        if record and record[1] in ("area", "window", "screen"):
            path, _, identity, _ = record
            with suppress(OSError, ControlError):
                if identity and _identity(path) == identity:
                    return {"url": path.as_uri()}
        return {"url": ""}
    if action == "cancelDelay" and not args:
        await _host.notice("capture", "Nothing was captured", "You pressed Escape.", icon="tiger-camera")
        return {"ok": True}
    if action == "stop" and not args:
        return await _stop()
    if action == "notice":
        return await _respond(args)
    if action == "record":
        target = args.get("target", "area")
        pointer = args.get("pointer", _pointer)
        if set(args) - {"target", "pointer"} or target not in ("area", "window", "screen") or type(pointer) is not bool:
            raise ControlError("Choose a recording area, window or screen and a pointer setting.")
        return start(action, target=target, pointer=pointer)
    if action == "screen" and args:
        name, index = args.get("output"), args.get("index")
        if (set(args) != {"output", "index"} or not isinstance(name, str) or not name or len(name) > 128
                or type(index) is not int or not 0 <= index <= 7):
            raise ControlError("Choose an available screen.")
        return start(action, output=(name, index))
    if action not in _MODES or args:
        raise ControlError("Choose area, window, screen, record or text.")
    return start(action)


def start(action, recipient="", *, target="area", pointer=None, output=None):
    global _job, _mode, _target, _pointer
    if _job and not _job.done():
        raise ControlError("Finish the current capture in Spectacle first.", 1)
    current = front.behind_panel()
    _mode = action
    _target = target
    if pointer is not None:
        _pointer = pointer
    _job = asyncio.create_task(_take(action, current.get("resourceClass", ""), current.get("pid", 0), recipient, output))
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
