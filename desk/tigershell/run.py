"""The only process boundary in the desk. No command goes through a shell."""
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
        env: Mapping[str, str] | None = None) -> Result:
    """Run an argument vector, returning stdout separately from the error or success message."""
    argv = _argv(args)
    try:
        process = subprocess.run(argv, timeout=timeout, input=stdin, capture_output=True,
                                 env={**os.environ, **(env or {})}, check=False)
    except subprocess.TimeoutExpired:
        return Result(1, "", f"{argv[0]} took longer than {timeout:g} seconds. Try again.")
    except OSError as error:
        return _failure(error)
    output = process.stdout.decode("utf-8", "replace").rstrip("\r\n")
    detail = process.stderr.decode("utf-8", "replace").strip()
    if process.returncode == 0:
        return Result(0, output, "Done")
    if argv[0] == "pkexec" and process.returncode in (126, 127):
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
