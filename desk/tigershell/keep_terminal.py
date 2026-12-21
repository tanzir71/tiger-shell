"""Read one completed prompt only in response to the Keep shortcut."""
import asyncio
import os
import re
import signal
import socket
import struct

from . import notebook, paths, terminal
from .controls import ControlError
from .portal import _call
from .run import run

EMPTY = "Run a command first, or select some words"


def _request(pid):
    root = paths.runtime()
    if not (root / "shells").is_dir():
        return None
    shells = [s for s in terminal._shells(root / "shells") if s.parent == pid and s.idle()]
    if len(shells) != 1:
        return None
    shell = shells[0]
    address = root / f"keep-{shell.pid}"
    with socket.socket(socket.AF_UNIX) as server:
        server.bind(str(address))
        try:
            server.listen(1)
            server.settimeout(1)
            if not shell.idle():
                return None
            os.kill(shell.pid, signal.SIGUSR1)
            conn, _ = server.accept()
            with conn:
                peer, uid, _ = struct.unpack("3i", conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
                if uid != os.getuid() or peer != shell.pid:
                    return None
                conn.settimeout(1)
                with conn.makefile("rb") as stream:
                    data = stream.read(20000).decode().split("\0")
            if len(data) != 8 or data[0] != shell.token or data[-1] or not shell.idle():
                return None
            _, service, session, window, code, seconds, command, _ = data
            if (not re.fullmatch(r":\d+\.\d+|org\.kde\.konsole-\d+", service)
                    or not re.fullmatch(r"/Sessions/\d+", session) or not re.fullmatch(r"/Windows/\d+", window)
                    or not command or not command.isprintable()):
                return None
            return shell, service, session, window, int(code), int(seconds), command
        finally:
            address.unlink(missing_ok=True)


def selection():
    # The primary selection is separate from the clipboard and its history.
    args = ["wl-paste", "--primary"]
    types = run(args + ["--list-types"], timeout=2)
    if not types.ok or "text/plain" not in types.output or "passwordmanagerhint" in types.output.casefold():
        return ""
    result = run(args + ["--no-newline", "--type", "text/plain"], timeout=2)
    if result.ok and len(result.output.encode()) <= notebook.LIMIT:
        return result.output
    return ""


def extract(command, screen, selected, code, seconds):
    rows = screen.rstrip().splitlines()
    if code and len(rows) >= 3 and rows[-3].strip() == f"{code} Super / shows commands with a name like this":
        del rows[-3:-1]
    matches = [i for i, line in enumerate(rows[:-1]) if line.rstrip().endswith(" " + command)]
    if matches:
        output = "\n".join(rows[matches[-1] + 1:-1]).rstrip()
        if selected.strip() and selected.strip() in screen and selected.strip() != output.strip():
            return notebook.Entry("Selection", selected)
    elif selected and len(rows) >= 2 and rows[-2].strip() and rows[-2].strip() in selected:
        # A selection can span more lines than Konsole's visible-text API.
        output = selected
    elif selected:
        return notebook.Entry("Selection", selected)
    else:
        raise ControlError("Select the full result in Terminal and press Super N again.")
    return notebook.Entry("Terminal", output, command, seconds, code)


async def read(bus, window):
    pid = window.get("pid")
    app = window.get("resourceClass", "").lower()
    if not pid or "keepass" in app or "vault" in app:
        raise ControlError(EMPTY)
    selected = await asyncio.to_thread(selection)
    if app.removesuffix(".desktop") in ("konsole", "org.kde.konsole"):
        try:
            info = await asyncio.to_thread(_request, pid)
        except TimeoutError:
            info = None
        if info:
            shell, service, session, win, code, seconds, command = info
            owner, = await _call(bus, "org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus",
                                 "GetConnectionUnixProcessID", "s", [service])
            if owner != pid:
                raise ControlError(EMPTY)
            iface = "org.kde.konsole.Session"
            current, = await _call(bus, service, win, "org.kde.konsole.Window", "currentSession")
            process, = await _call(bus, service, session, iface, "processId")
            if process != shell.pid or session != f"/Sessions/{current}":
                raise ControlError(EMPTY)
            screen, = await _call(bus, service, session, iface, "getAllDisplayedText", "b", [True])
            if not shell.idle() or not any(s == shell for s in terminal._shells(paths.runtime() / "shells")):
                raise ControlError("The prompt changed. Try again.")
            return extract(command, screen, selected, code, seconds)
    if not selected.strip():
        raise ControlError(EMPTY)
    return notebook.Entry("Selection", selected)
