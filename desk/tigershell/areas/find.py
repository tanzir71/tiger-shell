"""Reload search data on file changes and resolve actions against the current index."""
import asyncio
from datetime import datetime
import logging
from pathlib import Path
from urllib.parse import urlencode

from .. import find
from ..cli import Request
from ..controls import ControlError
from ..run import launch, run
from . import front

_host = None
_index = None
_recent = {}
_building = asyncio.Lock()
_log = logging.getLogger(__name__)


def bind(host):
    global _host
    _host = host
    _recent.clear()


def state():
    return {"count": len(_index.entries) if _index else 0}


def invalidate():
    global _index
    _index = None
    _host.Changed("find")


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
                    or any(str(n).lower().endswith((".md", ".markdown", ".yaml", ".desktop", "tools.json", "tool-examples.json", "/dpkg/status"))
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
    recipes = _host.areas.modules.get("recipes")
    mine = bool(recipes and recipes.marked())
    query = args.get("query")
    if action == "search":
        from .. import phone_link
        if isinstance(query, str) and not phone_link.enabled():
            key = query.lower().strip().lstrip("@$").strip()
            if key in ("ring", "ring my phone", "ring phone", "find my phone", "lost phone"):
                return [dict(find.Entry("resume:ring", "Setting", "Turn the phone link on, and ring it",
                                        "The phone link is off", "device-mobile").public(1),
                             actions=[{"id": "resume", "title": "Turn on and ring"}]),
                        dict(find.Entry("resume:manual", "Page", "Connect your phone", "Manual", "book").public(2),
                             actions=[{"id": "read", "title": "Read the manual"}])]
            if query.lstrip().startswith("@"):
                return []
            return [row for row in index.search(query, mine=mine) if row["id"] not in
                    ("control:phone.ring", "control:phone.confirm")]
        if isinstance(query, str) and len(query) <= 256 and query.lstrip().startswith("@"):
            return find.phone_rows(await _host.areas.call("phone"), query.lstrip()[1:].strip())
        return index.search(query, mine=mine)
    if action == "phone":
        state = await _host.areas.call("phone")
        row = next((r for r in find.phone_rows(state, "") if r["id"] == args.get("id")
                    and r["phone"] == args.get("phone")), None)
        if not row:
            raise ControlError("The phone changed. Choose it again.")
        choice = row["id"].partition(":")[2]
        if choice == "ring":
            return await _host.areas.call("phone", "ring", {"id": row["phone"]})
        if choice == "clip":
            return await _host.dispatch(Request("Toggle", ("clips",), 4))
        _host.ShowWindow({"pair": "phone:pair", "send": "phone.send", "open": "phone"}[choice])
        return {"ok": True, "message": "Opened Phone"}
    if action == "near":
        return {"ok": True, **index.near(query)}
    if action == "web":
        if not isinstance(query, str) or not 1 <= len(query) <= 256 or not query.isprintable():
            raise ControlError("Enter the words to search for.")
        url = "https://duckduckgo.com/?" + urlencode({"q": query})
        result = await asyncio.to_thread(launch, ["xdg-open", url])
        if not result.ok:
            raise ControlError(result.message, 4)
        return {"ok": True, "message": "Opened the browser"}
    if action == "recent":
        rows = []
        for key, when in reversed(_recent.items()):
            entry = index.entries.get(key)
            if entry and (mine or not entry.mine_only):
                rows.append(dict(entry.public(1), text="Last used " + when))
        return {"ok": True, "rows": rows, "tools": sum(e.kind == "Tool" for e in index.entries.values())}
    if action != "open":
        raise ControlError("Choose a search result first.")
    choice = args.get("action")
    if args.get("id") == "resume:manual" and choice == "read":
        from .. import paths
        result = await asyncio.to_thread(launch, ["xdg-open", str(paths.DATA.parent / "manual/connect-your-phone/index.html")])
        if not result.ok:
            raise ControlError(result.message, 4)
        return {"ok": True, "message": "Opened the manual"}
    if args.get("id") == "resume:ring" and choice == "resume":
        await _host.areas.call("phone", "link", {"enabled": True})
        for _ in range(12):
            data = await _host.areas.call("phone")
            if not data["link"]:
                break
            if any(d["main"] and d["reachable"] for d in data["devices"]):
                return await _host.areas.call("phone", "ring", {"id": data["main"]})
            await asyncio.sleep(.5)
        raise ControlError("The main phone is still away. Open Phone to check the link.")
    item = index.resolve(args.get("id"), choice)
    if item.mine_only and not mine:
        raise ControlError("The connection changed. Open Recipes to check it.")
    if item.id.startswith("mine:"):
        from . import cheats
        saved = await asyncio.to_thread(cheats._personal, "mine", {})
        if not any("mine:" + r["id"] == item.id and r["line"] == item.command for r in saved["rows"]):
            raise ControlError("That line changed. Choose it again.")
    result = await _open(item, choice)
    if result.get("ok") and choice != "copy" and not item.id.startswith("mine:"):
        _recent.pop(item.id, None)
        _recent[item.id] = datetime.now().strftime("%H:%M")
        if len(_recent) > 2:
            _recent.pop(next(iter(_recent)))
    return result


async def _open(item, choice):
    if choice == "visit":
        return await _host.areas.call("tools", "visit", {"name": item.id.removeprefix("tool:")})
    if choice == "card":
        return await _host.areas.call("recipes", "open", {"id": item.id.removeprefix("recipe:")})
    if choice == "learn":
        _host.ShowWindow("toolbox:" + item.id.removeprefix("tool:"))
        return {"ok": True, "message": "Opened in Toolbox"}
    if choice == "window":
        if item.id.startswith(("sheet:", "keys:")):
            await front.leave_launcher()
            _host.ShowWindow("shortcut.list:" + item.id.split(":")[1])
            return {"ok": True, "message": "Opened Shortcut"}
        if item.id == "desk:shortcut":
            await front.leave_launcher()
            _host.ShowWindow("shortcut.settings")
            return {"ok": True, "message": "Opened Shortcut"}
        if item.window in ("cheats", "shortcut"):
            await front.leave_launcher()
        return await _host.dispatch(Request("Toggle", (item.window,), 4))
    if choice in ("put", "install"):
        if item.kind == "Tool":
            from . import tools
            tool = tools.catalogue()[0].get(item.id.removeprefix("tool:"))
            if not tool:
                raise ControlError("The tool changed. Choose it again.")
            info = tools._availability(tool, await asyncio.to_thread(tools._packages))
            if info["installed"] != item.installed or item.command != (info["install"] if choice == "install" else info["first"]):
                raise ControlError("The tool changed. Choose it again.")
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
