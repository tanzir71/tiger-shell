"""One reviewed operation across the settings, panels and learning path."""
import asyncio
from pathlib import Path

from ..controls import ControlError
from ..loadout import Loadout
from . import setup


def bind(host):
    global _desk, _engine
    _desk = host
    _engine = Loadout(host)
    host.controls.restore_loadout = _engine.restore


async def state():
    return await act("show", {})


def changed(host):
    for area in ("look", "controls", "panel", "learn", "tools", "arrivals", "xray", "workspaces", "clips"):
        host.Changed(area)


def _run(action, args):
    if action == "show" and not args:
        return _engine.export()
    if action == "undo" and not args:
        return _desk.controls.undo(loadout_only=True)
    if action not in ("save", "check", "use") or set(args) - {"file", "review"}:
        raise ControlError("Choose show, save, check, use or undo.")
    file = args.get("file")
    if not isinstance(file, str) or not file.isprintable() or not Path(file).is_absolute():
        raise ControlError("Choose a local file by its full path.")
    path = Path(file)
    if action == "check":
        return _engine.check(path)
    if action == "save":
        return _engine.export(path)
    return _engine.use(path, args.get("review"))


async def act(action, args):
    async with _desk.control_lock, setup._lock:
        try:
            return await asyncio.to_thread(_run, action, args)
        except (OSError, ValueError, TypeError, ImportError, RecursionError) as error:
            raise ControlError("Check the loadout file, its permissions and the desktop packages.", 1) from error
        finally:
            if action in ("use", "undo"):
                changed(_desk)


async def watch():
    try:
        await asyncio.Future()
    finally:
        _engine.reviews.clear()
