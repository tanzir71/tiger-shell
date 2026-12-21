"""The active Plasma window and the last ten activations, held in memory."""
import asyncio
from collections import deque

from contextlib import suppress
import tempfile
from uuid import UUID, uuid4

from dbus_fast import DBusError

from .. import paths
from ..portal import _call
from ..controls import ControlError

_recent = deque(maxlen=10)
_activation = asyncio.Event()
_files = {}
_host = None
reopen = []
_PANELS = {"", "plasmashell", "org.kde.plasmashell", "tiger shell", "io.github.tanzir71.tigershell.ui"}


def bind(host):
    global _host
    _host = host


def behind_panel():
    return next((w for w in _recent if not w.get("panel") and w["resourceClass"].casefold() not in _PANELS), {})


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


async def focus(bus, key):
    # Only a KWin-reported window id can be used here. The script has no app
    # names, captions or other free text, and is unloaded on every exit.
    try:
        identity = UUID(key)
    except ValueError:
        raise ControlError("Choose the window in the dock.") from None
    kwin = ("org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting")
    plugin = "tigershell-focus-" + uuid4().hex
    with tempfile.NamedTemporaryFile("w", suffix=".js", dir=paths.runtime()) as script:
        script.write('const target = workspace.windowList().find(w => '
                     'String(w.internalId).replace(/[{}]/g, "") === "' + str(identity) + '");\n'
                     'if (target) { target.minimized = false; workspace.activeWindow = target; }\n')
        script.flush()
        try:
            ident, = await _call(bus, *kwin, "loadScript", "ss", [script.name, plugin])
            if ident < 0:
                raise ControlError("Choose the window in the dock.")
            await _call(bus, "org.kde.KWin", f"/Scripting/Script{ident}", "org.kde.kwin.Script", "run")
        finally:
            with suppress(ControlError, DBusError, TimeoutError, OSError):
                await _call(bus, *kwin, "unloadScript", "s", [plugin])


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


def bar_window():
    """Keep temporary overlays out of the bar without changing the keyboard target."""
    for window in _recent:
        name = window["resourceClass"].casefold().removesuffix(".desktop")
        if window.get("desktop"):
            break
        if name in {"tiger shell", "io.github.tanzir71.tigershell.ui"}:
            title = window["title"]
            if not title or title in {"Launcher", "Capture", "X-ray", "Question", "SayDraft"} or window.get("panel"):
                continue
            return {"name": title, "id": name, "own": True}
        if name in _PANELS or window.get("panel"):
            continue
        label = {"org.kde.dolphin": "Files", "org.kde.konsole": "Terminal", "org.kde.kate": "Kate",
                 "org.keepassxc.keepassxc": "Vault", "firefox-esr": "Browser", "firefox": "Browser"}.get(name, "")
        return {"name": label, "id": name}
    return {"name": "Desk", "desktop": True}


def state():
    current = _recent[0] if _recent else {"resourceClass": "", "title": "", "pid": 0}
    return {**current, "recent": list(_recent), "bar": bar_window()}


def act(action, args):
    global reopen
    if action == "point":
        x, y = args.get("x"), args.get("y")
        if any(type(v) is not int or not 0 <= v <= 65535 for v in (x, y)):
            raise ControlError("Expected the pointer position on this screen.")
        _host.ShowWindow(f"shortcut.point:{x},{y}")
        return {"ok": True, "message": "Shown"}
    if isinstance(args.get("reopen"), list):
        reopen = [name for name in ("Wireshark", "Burp Suite") if name in args["reopen"]]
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
        for flag in ("modal", "unresponsive", "fullScreen"):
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
