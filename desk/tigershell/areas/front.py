"""The active Plasma window and the last ten activations, held in memory."""
import asyncio
from collections import deque

from ..controls import ControlError

_recent = deque(maxlen=10)
_activation = asyncio.Event()
_PANELS = {"", "plasmashell", "org.kde.plasmashell", "tiger shell", "io.github.tanzir71.tigershell.ui"}


def behind_panel():
    return next((w for w in _recent if w["resourceClass"].casefold() not in _PANELS), {})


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
    name, title, pid = (args.get(k) for k in ("resourceClass", "title", "pid"))
    if (action != "changed" or not isinstance(name, str) or not isinstance(title, str)
            or type(pid) is not int or pid < 0):
        raise ControlError("Expected a window name, title and process number.")
    window = {"resourceClass": name[:256], "title": title[:512], "pid": pid}
    if not _recent or window != _recent[0]:
        if _recent and _recent[0]["pid"] == pid and _recent[0]["resourceClass"] == name:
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
