"""The only process boundary in the desk. No command goes through a shell."""
import asyncio
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import os
import re
import shlex
import subprocess


@dataclass(frozen=True, slots=True)
class Result:
    code: int
    output: str
    message: str

    @property
    def ok(self) -> bool:
        return self.code == 0


_FIELD = re.compile(r"\{([a-z][a-z0-9_]*)\}")


def arguments(template: str, values: Mapping[str, object] | None = None) -> list[str]:
    """Split trusted registry syntax first. A substituted value always stays in its argument."""
    parts = shlex.split(template)
    if not parts or not parts[0] or _FIELD.search(parts[0]):
        raise ValueError("The command needs a fixed program name.")

    def replace(match: re.Match) -> str:
        key = match[1]
        if values is None or key not in values:
            raise ValueError(f"Supply a value for {key}.")
        return str(values[key])

    return [_FIELD.sub(replace, part) for part in parts]


def _argv(args: Sequence[str]) -> list[str]:
    if isinstance(args, (str, bytes)) or not args or not args[0]:
        raise ValueError("Pass a program and its arguments as a list.")
    if any(not isinstance(arg, str) or "\0" in arg for arg in args):
        raise ValueError("Check the command arguments for invalid text.")
    return list(args)


def _failure(error: OSError) -> Result:
    if isinstance(error, FileNotFoundError):
        return Result(4, "", f"{error.filename} is not available here. Check the installed packages.")
    if isinstance(error, PermissionError):
        return Result(3, "", "Permission denied. Check your access to this program.")
    return Result(1, "", f"Could not start the program: {error.strerror}.")


def run(args: Sequence[str], *, timeout: float = 10, stdin: bytes = b"",
        env: Mapping[str, str] | None = None, forks: bool = False) -> Result:
    """Run an argument vector, returning stdout separately from the error or success message.

    `forks` is for a program that leaves a child running, as wl-copy does to serve the clipboard. The
    child would hold captured output open until the timeout, so it gets none."""
    argv = _argv(args)
    pipe = subprocess.DEVNULL if forks else subprocess.PIPE
    try:
        process = subprocess.run(argv, timeout=timeout, input=stdin, stdout=pipe, stderr=pipe,
                                 env={**os.environ, **(env or {})}, check=False)
    except subprocess.TimeoutExpired:
        return Result(1, "", f"{argv[0]} took longer than {timeout:g} seconds. Try again.")
    except OSError as error:
        return _failure(error)
    output = (process.stdout or b"").decode("utf-8", "replace").rstrip("\r\n")
    detail = (process.stderr or b"").decode("utf-8", "replace").strip()
    if process.returncode == 0:
        return Result(0, output, "Done")
    if argv[0] in ("pkexec", "/usr/bin/pkexec") and process.returncode in (126, 127):
        return Result(3, output, "Administrator approval was cancelled or refused.")
    return Result(process.returncode, output, detail or f"{argv[0]} could not finish. Check its settings.")


def launch(args: Sequence[str]) -> Result:
    """Start a window without tying its lifetime or file descriptors to the caller."""
    try:
        subprocess.Popen(_argv(args), start_new_session=True, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as error:
        return _failure(error)
    return Result(0, "", "Opened")


async def session(args: Sequence[str]) -> asyncio.subprocess.Process:
    """Pass an anonymous pipe to a child whose lifetime ends on EOF."""
    return await asyncio.create_subprocess_exec(*_argv(args), stdin=asyncio.subprocess.PIPE,
                                                stdout=asyncio.subprocess.PIPE,
                                                stderr=asyncio.subprocess.DEVNULL, umask=0o077)


async def isolated_worker(args: Sequence[str]) -> asyncio.subprocess.Process:
    """Stream from a private worker with a clean environment and its own process group."""
    return await asyncio.create_subprocess_exec(
        *_argv(args), cwd="/", start_new_session=True, umask=0o077,
        env={"PATH": "/usr/bin:/bin", "HOME": "/nonexistent", "LC_ALL": "C.UTF-8",
             "SYSTEMD_PAGER": "cat", "SYSTEMD_COLORS": "0", "COLUMNS": "120"},
        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)


async def interactive(args: Sequence[str], *, started=None) -> Result:
    """Wait for a user-driven process, including a recording of arbitrary length."""
    argv = _argv(args)
    try:
        process = await asyncio.create_subprocess_exec(*argv, stdin=asyncio.subprocess.DEVNULL,
                                                       stdout=asyncio.subprocess.DEVNULL,
                                                       stderr=asyncio.subprocess.DEVNULL, umask=0o077)
    except OSError as error:
        return _failure(error)
    try:
        if started is not None:
            started(process)
        code = await process.wait()
    except asyncio.CancelledError:
        if process.returncode is None:
            try:
                process.terminate()
                await asyncio.wait_for(process.wait(), 3)
            except TimeoutError:
                process.kill()
                await process.wait()
            except ProcessLookupError:
                pass
        raise
    return Result(code, "", "Done" if not code else f"{argv[0]} could not finish.")
