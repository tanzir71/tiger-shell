"""Deliver one editable line to an idle, registered Zsh prompt on Linux."""
from dataclasses import dataclass
import os
from pathlib import Path
import re
import signal
import stat
import threading
from time import monotonic
import unicodedata

from . import paths, settings
from .controls import ControlError
from .run import launch

# Marks that reorder text, so a line could show one command and hold another. Bangla's joiners stay allowed.
BIDI = frozenset("\u061c\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069")
LONGEST = 4096
HALF_TYPED = "There is a half-typed line in Terminal. Finish or clear it first."


@dataclass(frozen=True)
class Shell:
    pid: int
    parent: int
    token: str
    folder: str
    ready: bool
    updated: int
    editing: bool = False

    def idle(self) -> bool:
        try:
            proc = Path("/proc") / str(self.pid)
            if proc.stat().st_uid != os.getuid() or (proc / "exe").resolve().name != "zsh":
                return False
            # /proc/pid/stat after the final ')': state, ppid, pgrp, session, tty_nr, tpgid.
            fields = (proc / "stat").read_text().rsplit(")", 1)[1].split()
            return (self.ready and int(fields[1]) == self.parent and int(fields[4]) != 0
                    and int(fields[2]) == self.pid == int(fields[5]) and fields[0] not in ("T", "Z"))
        except (OSError, ValueError, IndexError):
            return False


def _shells(folder: Path) -> list[Shell]:
    shells = []
    for file in folder.iterdir():
        if not file.name.isdecimal():
            continue
        try:
            info = file.lstat()
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                    or info.st_mode & 0o077 or info.st_size > 16384):
                continue
            pid, parent, token, cwd, ready, end = file.read_bytes().decode().split("\0")
            if end or pid != file.name or not token.startswith(pid + "-"):
                continue
            shell = Shell(int(pid), int(parent), token, cwd, ready == "1", info.st_mtime_ns, ready == "2")
            if (Path("/proc") / pid).exists():
                shells.append(shell)
        except (OSError, ValueError):
            continue
    return sorted(shells, key=lambda shell: shell.updated, reverse=True)


def _changed(directory: Path, event: threading.Event):
    """Wait for registrations and receipt by filesystem event, with no polling loop."""
    from watchdog.events import FileSystemEventHandler
    from watchdog.observers import Observer

    class Updates(FileSystemEventHandler):
        def on_any_event(self, change):
            if change.event_type in {"moved", "created", "deleted"} and not change.is_directory:
                event.set()

    observer = Observer()
    observer.schedule(Updates(), str(directory), recursive=True)
    observer.start()
    return observer


def _select(folder, front_pid, event):
    shells = _shells(folder)
    if shells and (not front_pid or any(shell.parent == front_pid for shell in shells)):
        for shell in shells:
            if (not front_pid or shell.parent == front_pid) and shell.idle():
                return shell
        if any(s.editing and (not front_pid or s.parent == front_pid) for s in shells):
            raise ControlError(HALF_TYPED, 1)
        raise ControlError("Focus an empty terminal prompt. Wait for the current program to finish.", 1)

    # Toolbox or Recipes may just have taken focus from an unfinished edit.
    if shells and shells[0].editing:
        raise ControlError(HALF_TYPED, 1)
    # A panel over a non-terminal app needs a visible prompt of its own.
    existing = {s.pid for s in shells}
    result = launch(["konsole", "--separate", "-e", "zsh", "-i"])
    if not result.ok:
        raise ControlError(result.message, result.code)
    deadline = monotonic() + 3
    while True:
        event.clear()
        for shell in _shells(folder):
            if shell.pid not in existing and shell.idle():
                return shell
        if not event.wait(max(0, deadline - monotonic())):
            raise ControlError("Konsole did not open a prompt in three seconds. Check the zsh setup.", 4)


def put(line: str, front_pid: int = 0, *, complete: str = "", recipe: bool = False) -> dict:
    result = _deliver(line, front_pid, complete, recipe)
    # Never invite another delivery just because saving its progress failed.
    from . import tool_progress
    try:
        progress = tool_progress.delivered(line)
    except ControlError as error:
        result["warning"] = str(error)
    else:
        if progress:
            result["progress"] = progress
    return result


def _deliver(line: str, front_pid: int, complete: str = "", recipe: bool = False) -> dict:
    if not isinstance(line, str) or not line.strip() or any(
            unicodedata.category(c) in {"Cc", "Cs", "Zl", "Zp"} or c in BIDI for c in line):
        raise ControlError("Supply one line without control characters or line breaks.")
    if len(line) > LONGEST:
        raise ControlError(f"Supply one line of at most {LONGEST} characters.")
    if complete:
        if not re.fullmatch(r"[a-z0-9][a-z0-9._+-]{0,63}", complete) or front_pid <= 0:
            raise ControlError("Choose an example for the command in front.")
        if line.partition(" ")[0] != complete:
            # A package name can expand only to its own reviewed Tiger Shell example.
            from .areas.cheats import _fallback
            if not any(row["line"] == line for row in _fallback(complete)):
                raise ControlError("Choose an example for the command in front.")
    if not hasattr(os, "pidfd_open") or not hasattr(signal, "pidfd_send_signal"):
        raise ControlError("This needs a Linux desktop with a running zsh prompt.", 4)
    import fcntl
    directory = paths.runtime()
    folder = directory / "shells"
    folder.mkdir(mode=0o700, exist_ok=True)
    if folder.is_symlink() or folder.stat().st_uid != os.getuid() or folder.stat().st_mode & 0o077:
        raise ControlError("The terminal folder must be private. Sign in again.", 4)
    event = threading.Event()
    with (directory / ".put.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise ControlError("Another line is on its way. Try again.", 1) from error
        try:
            observer = _changed(directory, event)
        except ImportError as error:
            raise ControlError("Terminal delivery needs the Kali package python3-watchdog.", 4) from error
        target, payload = directory / "line.target", directory / "line"
        answer = directory / "line.answer"
        try:
            answer.unlink(missing_ok=True)
            target.unlink(missing_ok=True)
            payload.unlink(missing_ok=True)
            shell = _select(folder, front_pid, event)
            # A pidfd cannot signal another process if the selected shell exits and its pid is reused.
            descriptor = os.pidfd_open(shell.pid)
            try:
                settings.write_private(payload, line)
                suffix = ":!recipe" if recipe else (":" + complete if complete else "")
                settings.write_private(target, shell.token + suffix)
                if not shell.idle() or shell not in _shells(folder):
                    raise ControlError("The terminal changed. Choose the prompt again.", 1)
                signal.pidfd_send_signal(descriptor, signal.SIGUSR1)
                deadline = monotonic() + 2
                while True:
                    event.clear()
                    if not payload.exists():
                        # The shell publishes the refusal before acknowledging the payload.
                        if answer.exists() and answer.read_bytes() == b"busy":
                            raise ControlError(HALF_TYPED, 1)
                        return {"ok": True, "message": "Placed in Terminal. Read the line and press Enter when ready."}
                    if not event.wait(max(0, deadline - monotonic())):
                        raise ControlError("The terminal did not confirm receipt. Check the prompt.", 1)
            finally:
                os.close(descriptor)
        finally:
            target.unlink(missing_ok=True)
            payload.unlink(missing_ok=True)
            answer.unlink(missing_ok=True)
            observer.stop()
            observer.join()
