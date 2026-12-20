"""Check the work that belongs to this sign-in before asking Plasma to end it."""
import asyncio
from contextlib import suppress
import math
import os
from pathlib import Path
import re
import tempfile
from time import monotonic
from uuid import UUID, uuid4

from dbus_fast import DBusError

from .. import paths
from ..controls import ControlError
from ..portal import _call, require_unlocked
from ..run import run
from . import capture, front, stick

_host = None
_lock = asyncio.Lock()
_request = {}
_warned = False
_SUPPLIES = Path("/sys/class/power_supply")
_ACTIONS = ("eject", "off", "logout", "sleep", "lock")


def bind(host):
    global _host, _warned
    _host = host
    _request.clear()
    _warned = False


def _critical():
    # Exclude mouse/headset batteries and systems with another charged pack.
    levels = []
    discharging = False
    for source in _SUPPLIES.glob("*"):
        try:
            kind = (source / "type").read_text().strip()
            if kind != "Battery":
                if (source / "online").exists() and (source / "online").read_text().strip() == "1":
                    return None
                continue
            if (source / "scope").exists() and (source / "scope").read_text().strip() == "Device":
                continue
            if (source / "present").exists() and (source / "present").read_text().strip() == "0":
                continue
            status = (source / "status").read_text().strip()
            if status == "Charging":
                return None
            discharging |= status == "Discharging"
            levels.append(int((source / "capacity").read_text()))
        except (OSError, ValueError):
            return None
    if discharging and min(levels) >= 0 and max(levels) <= 3:
        return max(levels)
    return None


def _copies():
    import fcntl
    try:
        flags = list(paths.runtime().glob("backup-*"))
    except OSError:
        return
    for flag in flags:
        try:
            with os.fdopen(os.open(flag, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
                try:
                    fcntl.flock(stream, fcntl.LOCK_SH | fcntl.LOCK_NB)
                except BlockingIOError:
                    amount = stream.read(3)
                    yield min(int(amount), 100) if amount.isdigit() else 0
                # An unlocked file belongs to a process that has already stopped.
        except OSError:
            continue


def _busy():
    rows = []
    elapsed = capture.recording()
    if elapsed is not None:
        rows.append(dict(id="record", glyph="record", title="Recording the screen",
                         text=f"{elapsed // 60}:{elapsed % 60:02d}, not saved yet"))
    for pct in _copies():
        rows.append(dict(id="copy", glyph="copy", title="Copying this stick", progress=pct,
                         text=f"{pct}%" if pct < 100 else "Saving the last changes"))
    phone = _host.areas.modules.get("phone")
    for name, count in phone.sending() if phone else ():
        title = f"Sending {count} file{'s' if count != 1 else ''} to {name}" if count else f"Files for {name}"
        rows.append(dict(id="phone", glyph="device-mobile", title=title,
                         text="Sending…" if count else "Check the phone link"))
    return rows


def _drive(pid):
    """Konsole's shell, not Konsole itself, holds the current folder open."""
    if pid <= 0:
        return ""
    try:
        mounts = [Path(row.split()[4].replace(r"\040", " ")) for row in
                  Path("/proc/self/mountinfo").read_text().splitlines()
                  if row.split()[4].startswith(("/run/media/", "/media/")) and " /dev/" in row]
        if not mounts:
            return ""
        children = Path(f"/proc/{pid}/task/{pid}/children").read_text().split()
        for child in children:
            try:
                cwd = Path(os.readlink(f"/proc/{child}/cwd"))
            except OSError:
                continue
            for mount in mounts:
                if cwd.is_relative_to(mount):
                    return mount.name
    except (OSError, UnicodeError):
        pass
    return ""


def _blocker(action):
    seen = set()
    for window in front.state()["recent"]:
        key = window.get("window")
        if not key or key in seen or window.get("panel") or window.get("desktop"):
            continue
        seen.add(key)
        name = window["resourceClass"].split(".")[-1]
        if name.lower() in ("konsole", "terminal") and action == "eject":
            drive = _drive(window["pid"])
            if drive:
                return dict(mode="drive", app="Terminal", window=key, drive=drive,
                            text="Terminal is open in one of its folders.")
        if not name or name.lower() in ("plasmashell", "tiger shell", "ksmserver", "ui"):
            continue
        title = window["title"]
        modified = re.search(r"\[modified\]|\(modified\)|^\*|^●|\s\*\s+[—–-]", title, re.I)
        if window.get("unresponsive"):
            text = "The app is not responding."
        elif modified:
            file = re.split(r"\s+[—–-]\s+", title)[0]
            file = re.sub(r"\[modified\]|\(modified\)", "", file, flags=re.I).strip(" ●*")
            text = f"{file or 'This file'} has changes that are not saved."
        elif window.get("modal"):
            text = title or "Answer its question before leaving."
        else:
            continue
        return dict(mode="app", app=name[:1].upper() + name[1:], window=key, text=text)
    return {}


def state():
    try:
        temporary = not stick.state()["saved"]
    except ControlError:
        temporary = True
    data = {"mode": "choose", "temporary": temporary, "busy": _busy(), **_request}
    data.pop("jobs", None)
    until = data.pop("until", None)
    if until is not None:
        data["remaining"] = max(0, math.ceil(until - monotonic()))
    return data


def _ask(action, mode, **details):
    _request.clear()
    _request.update(pending=action, mode=mode, token=uuid4().hex, **details)
    _host.ShowWindow("leave")


async def _focus(key):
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
            ident, = await _call(_host.bus, *kwin, "loadScript", "ss", [script.name, plugin])
            if ident < 0:
                raise ControlError("Choose the window in the dock.")
            await _call(_host.bus, "org.kde.KWin", f"/Scripting/Script{ident}", "org.kde.kwin.Script", "run")
        finally:
            with suppress(ControlError, DBusError, TimeoutError, OSError):
                await _call(_host.bus, *kwin, "unloadScript", "s", [plugin])


async def _perform(action):
    if action in ("lock", "sleep"):
        cmd = ["loginctl", "lock-session"] if action == "lock" else ["systemctl", "suspend"]
        result = await asyncio.to_thread(run, cmd)
        if not result.ok:
            raise ControlError(result.message, result.code)
        return
    # Plasma lets apps veto the request. Never terminate a process or force power off.
    member = "logout" if action == "logout" else "logoutAndShutdown"
    await _call(_host.bus, "org.kde.Shutdown", "/Shutdown", "org.kde.Shutdown", member)


async def _unlocked():
    try:
        await require_unlocked(_host.bus)
    except (ControlError, DBusError, OSError, TimeoutError, EOFError) as error:
        raise ControlError("Check that the desk is unlocked and try again.") from error


async def _proceed(action, *, accepted=(), skip_window="", critical=False):
    if not critical:
        await _unlocked()
        jobs = tuple(row["id"] for row in _busy())
        if action != "lock" and jobs and jobs != accepted:
            _ask(action, "busy", jobs=jobs)
            return
    if action not in ("lock", "sleep") and not critical:
        problem = _blocker(action)
        if problem and problem["window"] != skip_window:
            _ask(action, **problem, jobs=accepted, until=monotonic() + 60)
            return
    _request.clear()
    try:
        await _perform(action)
    except (OSError, TimeoutError, DBusError, EOFError) as error:
        raise ControlError("Plasma could not finish the request. Check the session.") from error
    if action not in ("lock", "sleep"):
        # Plasma can still ask a client to save. Observe the next modal window.
        _request.update(mode="closing", pending=action, until=monotonic() + 60, previous=skip_window)


async def act(action, args):
    async with _lock:
        mode, pending = _request.get("mode"), _request.get("pending")
        token = args.get("token")
        if token is not None and token != _request.get("token"):
            raise ControlError("This question has changed. Check it again.")
        if mode in ("app", "drive") and monotonic() >= _request["until"]:
            _request.clear()
            raise ControlError("The desk stayed open. Choose again when you are ready.")
        if action in ("stay", "show") and mode != "closing":
            if mode and not token:
                raise ControlError("Check the current question first.")
            if action == "show" and mode not in ("app", "drive"):
                raise ControlError("This window is no longer waiting.")
            if action == "show":
                await _unlocked()
                try:
                    await _focus(_request["window"])
                except (OSError, TimeoutError, DBusError, EOFError) as error:
                    raise ControlError("Choose the window in the dock.") from error
            if mode == "battery" and _critical() is not None:
                raise ControlError("The battery is still running down. Check the power cable.")
            _request.clear()
        elif action == "wait" and mode == "busy" and token:
            await _unlocked()
            _ask(pending, "wait")
        elif action in _ACTIONS and not mode and not args.get("anyway"):
            await _proceed(action)
        elif (mode in ("app", "busy", "battery") and token and pending == action
              and args.get("anyway") is True):
            await _proceed(action, accepted=_request.get("jobs", ()), skip_window=_request.get("window", ""),
                           critical=mode == "battery")
        else:
            raise ControlError("Check the current question before leaving.")
        return {"ok": True, "message": "Done", "mode": _request.get("mode", "done")}


async def _tick():
    global _warned
    level = _critical()
    if level is None:
        _warned = False
        if _request.get("mode") == "battery":
            _request.clear()
    elif not _warned and _request.get("mode") != "closing":
        _warned = True
        _ask("off", "battery", level=level, until=monotonic() + 60)
    mode = _request.get("mode")
    if not mode:
        return
    expired = monotonic() >= _request.get("until", math.inf)
    if mode == "battery":
        _request["level"] = level
        if expired and _critical() is not None:
            await _proceed("off", critical=True)
    elif mode == "wait" and not _busy():
        await _proceed(_request["pending"])
    elif expired:
        _request.clear()
    elif mode == "closing":
        problem = _blocker(_request["pending"])
        if problem and problem["window"] != _request["previous"]:
            _ask(_request["pending"], **problem, until=_request["until"])


async def watch():
    while True:
        await asyncio.sleep(1 if _request else 3)
        async with _lock:
            before = dict(_request)
            try:
                await _tick()
            except (ControlError, OSError, TimeoutError, DBusError, EOFError):
                _ask("", "failed", text="The desk stayed open. Check the session and try again.")
            if before != _request or _request.get("mode") in ("wait", "busy", "battery"):
                _host.Changed("leave")
