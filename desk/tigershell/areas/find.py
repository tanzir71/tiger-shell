"""Reload search data on file changes and resolve actions against the current index."""
import asyncio
import logging
from pathlib import Path

from .. import find
from ..cli import Request
from ..controls import ControlError
from ..run import launch, run
from . import front

_host = None
_index = None
_building = asyncio.Lock()
_log = logging.getLogger(__name__)


def bind(host):
    global _host
    _host = host


def state():
    return {"count": len(_index.entries) if _index else 0}


async def _load(force=False):
    global _index
    async with _building:
        if _index is None or force:
            try:
                fresh = await asyncio.to_thread(find.Index, _host.controls)
            except Exception as error:
                _log.exception("Could not reload the launcher index")
                raise ControlError("Check the launcher data and file permissions.", 1) from error
            _index = fresh
    return _index


async def watch():
    from watchdog.events import FileSystemEventHandler
    from watchdog.observers import Observer
    loop = asyncio.get_running_loop()
    dirty = asyncio.Event()

    class Changes(FileSystemEventHandler):
        def on_any_event(self, event):
            if event.event_type not in ("created", "deleted", "moved", "modified"):
                return
            names = (event.src_path, getattr(event, "dest_path", ""))
            if (event.is_directory and event.event_type != "modified"
                    or any(str(n).lower().endswith((".md", ".markdown", ".yaml", ".desktop", "tools.json", "tool-examples.json"))
                           for n in names)):
                loop.call_soon_threadsafe(dirty.set)

    observer = Observer()
    handler = Changes()
    watched = {}

    def subscribe():
        for directory, recursive in find.watch_roots():
            if directory not in watched:
                watched[directory] = observer.schedule(handler, str(directory), recursive=recursive)

    await asyncio.to_thread(subscribe)
    await asyncio.to_thread(observer.start)
    try:
        while True:
            try:
                await _load(force=True)
                _host.Changed("find")
            except ControlError:
                pass  # Keep the last good snapshot while a data file is being replaced.
            await dirty.wait()
            await asyncio.sleep(.25)
            dirty.clear()
            await asyncio.to_thread(subscribe)
    finally:
        observer.stop()
        await asyncio.to_thread(observer.join)


async def act(action, args):
    index = _index or await _load()
    if action == "search":
        recipes = _host.areas.modules.get("recipes")
        return index.search(args.get("query"), mine=bool(recipes and recipes.marked()))
    if action != "open":
        raise ControlError("Choose a search result first.")
    choice = args.get("action")
    item = index.resolve(args.get("id"), choice)
    if choice == "card":
        return await _host.areas.call("recipes", "open", {"id": item.id.removeprefix("recipe:")})
    if choice == "learn":
        _host.ShowWindow("toolbox:" + item.id.removeprefix("tool:"))
        return {"ok": True, "message": "Opened in Toolbox"}
    if choice == "window":
        if item.id == "desk:shortcut":
            await front.leave_launcher()
            _host.ShowWindow("shortcut.settings")
            return {"ok": True, "message": "Opened Shortcut"}
        if item.window in ("cheats", "shortcut"):
            await front.leave_launcher()
        return await _host.dispatch(Request("Toggle", (item.window,), 4))
    if choice == "put":
        await front.leave_launcher()
        return await _host.dispatch(Request("Put", (item.command,), 2))
    if choice == "copy":
        result = await asyncio.to_thread(run, ["wl-copy"], stdin=(item.command or item.title).encode(), forks=True)
    else:
        file = item.path
        if not file or file.is_symlink() or not file.is_file():
            raise ControlError("This file has moved. Search again.", 4)
        if item.kind == "App":
            if (file.resolve().parent not in (Path("/usr/share/applications"), Path("/usr/local/share/applications"))
                    or file.stat().st_uid != 0 or file.stat().st_mode & 0o022):
                raise ControlError("The app entry changed. Open it from Plasma instead.", 4)
            command = ["gio", "launch", str(file)]
        else:
            if file.suffix.lower() not in (".md", ".markdown") or not file.resolve().is_relative_to(Path.home()):
                raise ControlError("Choose a Markdown file in your home folder.")
            command = ["xdg-open", str(file)]
        result = await asyncio.to_thread(launch, command)
    if not result.ok:
        raise ControlError(result.message, 4 if result.code == 4 else 1)
    return {"ok": True, "message": "Copied" if choice == "copy" else "Opened"}
