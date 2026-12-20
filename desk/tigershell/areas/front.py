"""The active Plasma window and the last ten activations, held in memory."""
import asyncio
from collections import deque

from ..controls import ControlError

_recent = deque(maxlen=10)
_activation = asyncio.Event()
_files = {}
_PANELS = {"", "plasmashell", "org.kde.plasmashell", "tiger shell", "io.github.tanzir71.tigershell.ui"}


def behind_panel():
    return next((w for w in _recent if w["resourceClass"].casefold() not in _PANELS), {})


def for_commands():
    """Look through panels but stop at the wallpaper. Never use a PID as a window id."""
    for w in _recent:
        if w.get("desktop"):
            break
        if not w.get("panel") and w["resourceClass"].casefold() not in _PANELS:
            return w, _files.get(w.get("window"), "")
    return {}, ""


def choose_file(path):
    window = for_commands()[0].get("window")
    if not window:
        raise ControlError("Open a window in Files and choose a file there.", 1)
    _files[window] = path


async def return_to(pid):
    """Wait for the panel to give focus back. Never paste into a different application."""
    try:
        async with asyncio.timeout(1):
            while _recent and _recent[0]["resourceClass"].casefold() in _PANELS:
                _activation.clear()
                await _activation.wait()
    except TimeoutError:
        raise ControlError("Click the destination window and open the clipboard again.", 1) from None
    if not pid or state()["pid"] != pid:
        raise ControlError("The destination changed. Select the window and try again.", 1)


async def leave_launcher():
    """Let KWin return focus after a launcher closes, without polling the window."""
    try:
        async with asyncio.timeout(.5):
            while _recent and _recent[0]["resourceClass"].casefold() in (
                    "", "tiger shell", "io.github.tanzir71.tigershell.ui"):
                _activation.clear()
                await _activation.wait()
    except TimeoutError:
        return


def state():
    current = _recent[0] if _recent else {"resourceClass": "", "title": "", "pid": 0}
    return {**current, "recent": list(_recent)}


def act(action, args):
    key = args.get("window", "")
    if not isinstance(key, str) or len(key) > 80:
        raise ControlError("Expected a window id.")
    if action == "closed" and key:
        _files.pop(key, None)
        for old in list(_recent):
            if old.get("window") == key:
                _recent.remove(old)
        _activation.set()
        return {"ok": True, "message": "Updated"}
    name, title, pid = (args.get(k) for k in ("resourceClass", "title", "pid"))
    if (action != "changed" or not isinstance(name, str) or not isinstance(title, str)
            or type(pid) is not int or pid < 0):
        raise ControlError("Expected a window name, title and process number.")
    window = {"resourceClass": name[:256], "title": title[:512], "pid": pid}
    if key:
        window.update(window=key, desktop=args.get("desktop") is True, panel=args.get("panel") is True)
        for flag in ("modal", "unresponsive"):
            if args.get(flag) is True:
                window[flag] = True
    if not _recent or window != _recent[0]:
        if (_recent and _recent[0]["pid"] == pid and _recent[0]["resourceClass"] == name
                and _recent[0].get("window", "") == key):
            _recent.popleft()
        _recent.appendleft(window)
        _activation.set()
    return {"ok": True, "message": "Updated"}


async def watch():
    # KWin sends activations via Act; there is no polling.
    try:
        await asyncio.Future()
    finally:
        _recent.clear()
        _files.clear()
