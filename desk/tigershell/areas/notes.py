"""Private keeps from KWin, Capture and SayDraft. Public state contains feedback only."""
import asyncio
from datetime import datetime
from time import monotonic
from uuid import uuid4

from .. import keep_terminal, notebook
from ..controls import ControlError
from ..portal import require_unlocked
from ..run import launch
from . import front, workspaces

_host = None
_lock = asyncio.Lock()
_pending = {}
_undo = None
_flash = {}


def bind(host):
    global _host
    _host = host


def state():
    return _flash if monotonic() < _flash.get("deadline", 0) else {}


def flash(text, undo=None, error=False):
    global _undo, _flash
    _undo = undo
    _flash = dict(message=text, undo=uuid4().hex if undo else "", error=error,
                  deadline=undo.deadline if undo else monotonic() + 4)
    _host.Changed("notes")
    return {"ok": True, "message": text}


async def _workspace():
    rows = await workspaces.desktops(_host.bus)
    return next(row for row in rows if row["current"])


async def _save(entry, path, now):
    await require_unlocked(_host.bus)
    change = await asyncio.to_thread(notebook.append, path, entry, now)
    label = "today’s sheet" if path.stem == now.date().isoformat() else path.stem
    return flash("Kept in " + label, change)


async def _offer(entry, workspace):
    now = datetime.now()
    path = notebook.destination(workspace, now)
    lines = entry.suspicious()
    if not lines:
        return await _save(entry, path, now)
    _pending.clear()
    key = await _host.notice("notes", f"Line {lines[0]} looks like a password",
                             "It would be in your notes as plain words.",
                             [{"id": "discard", "title": "Don’t keep"}, {"id": "cover", "title": "Cover it"},
                             {"id": "keep", "title": "Keep it"}], tag="keep-private", icon="tiger-lock-simple",
                             timeout=30000)
    _pending[key] = (monotonic() + 30, workspace, path, entry, now)
    asyncio.get_running_loop().call_later(30, _pending.pop, key, None)
    return {"ok": True, "message": "Check the private line first."}


async def keep(entry):
    async with _lock:
        try:
            await require_unlocked(_host.bus)
            return await _offer(entry, (await _workspace())["id"])
        except (OSError, ValueError) as error:
            raise ControlError("Could not save the note. Check space and permissions.", 1) from error


async def _act(action, args):
    await require_unlocked(_host.bus)
    who = await _workspace()
    workspace = who["id"]
    if action == "keep":
        window = front.state()
        entry = await keep_terminal.read(_host.bus, window)
        if window.get("window") != front.state().get("window") or (await _workspace())["id"] != workspace:
            raise ControlError("The window changed. Try again.")
        return await _offer(entry, workspace)
    if action == "notice":
        key = args.get("id")
        pending = _pending.pop(key, None) if isinstance(key, str) else None
        choice = args.get("action")
        if not pending or pending[0] <= monotonic() or workspace != pending[1]:
            raise ControlError("That choice expired. Keep the result again.")
        _, _, path, entry, now = pending
        if choice == "discard":
            return flash("Left out")
        if choice not in ("cover", "keep") or path != notebook.destination(workspace, now):
            raise ControlError("The sheet changed. Keep the result again.")
        return await _save(entry.covered() if choice == "cover" else entry, path, now)
    if action == "undo":
        if not _undo or not args.get("id") or args["id"] != state().get("undo"):
            raise ControlError("The six seconds have passed.")
        await asyncio.to_thread(_undo.apply)
        return flash("Removed from notes")
    if action == "menu":
        return dict(ok=True, workspace=workspace, **notebook.sheets(workspace))
    if action == "choose":
        if workspace != args.get("workspace"):
            raise ControlError("The workspace changed. Choose again.")
        notebook.select(workspace, args.get("name"), args.get("create") is True)
        return flash("Sheet selected")
    now = datetime.now()
    path = notebook.destination(workspace, now)
    if action in ("open", "read") and args.get("sheet"):
        path = notebook.folder() / (notebook.name(args["sheet"]) + ".md")
        if not path.is_file():
            raise ControlError("That sheet moved. Choose another one.")
    if action == "open":
        notebook.ensure(path, now)
        result = await asyncio.to_thread(launch, ["slate", str(path)])
        if not result.ok:
            raise ControlError("Check that Slate is installed.")
        return {"ok": True}
    if action == "review":
        _host.ShowWindow("kept")
        return {"ok": True}
    if action == "read":
        rows = await asyncio.to_thread(notebook.review, path)
        await require_unlocked(_host.bus)
        return dict(ok=True, workspace=who["name"], title=path.stem, rows=rows,
                    today=now.date().isoformat(), **notebook.sheets(workspace))
    raise ControlError("Choose an action in Notes.")


async def act(action, args):
    async with _lock:
        try:
            return await _act(action, args)
        except (ControlError, OSError, ValueError, TimeoutError) as error:
            message = str(error) if isinstance(error, ControlError) else "Check Notes, available space and permissions."
            flash(message, error=True)
            raise ControlError(message, 1) from error


async def watch():
    try:
        await asyncio.Future()
    finally:
        _pending.clear()
