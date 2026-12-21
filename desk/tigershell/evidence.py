"""Read-only training evidence. Only installed arguments can reach Terminal."""
import hashlib
import os
import re
import shlex
import stat

from . import paths, settings
from .controls import ControlError

SAMPLES = paths.REGISTRY / "paths" / "samples"
LIMIT = 65536


def validate(step):
    words = shlex.split(step["guided"])
    if (not re.fullmatch(r"[a-z0-9][a-z0-9.-]*", step["file"])
            or not re.fullmatch(r"[0-9a-f]{64}", step["sha256"])
            or not words or words[-1] != step["file"] or words[0] != step["tool"]):
        raise ValueError("Check the lesson file and command.")
    if "why" in step and (not isinstance(step["why"], dict) or set(words) != set(step["why"])
            or any(not isinstance(hint, str) or not hint for hint in step["why"].values())):
        raise ValueError("Check the lesson file and its argument explanations.")


def feedback(step, line):
    """Compare tokens, including quoted values. A successful match never returns user input."""
    if not isinstance(line, str) or not line.isprintable() or len(line) > 600:
        return "Write one line of up to 600 characters."
    try:
        words = shlex.split(line)
    except ValueError:
        return "Check the quotation marks and the end of your line."
    expected = shlex.split(step["guided"])
    for index, word in enumerate(expected):
        if index >= len(words) or words[index] != word:
            return step["why"][word] if "why" in step else step["help"]
    return "Remove everything after the file name." if len(words) != len(expected) else ""


def contents(path, step):
    try:
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > LIMIT:
            return None
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as source:
            if not os.path.samestat(info, os.fstat(source.fileno())):
                return None
            data = source.read(LIMIT + 1)
        if len(data) <= LIMIT and hashlib.sha256(data).hexdigest() == step["sha256"]:
            return data
    except OSError:
        return None


def copy_for(step, restore=False):
    """Only create the initial copy automatically. A missing copy is itself a finding."""
    try:
        folder = paths.runtime() / ("lesson-" + step["sha256"])
        try:
            folder.mkdir(mode=0o700)
            restore = True
        except FileExistsError:
            info = folder.lstat()
            if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
                raise ControlError("Check the private lesson folder.", 1)
        path = folder / step["file"]
        if restore:
            data = (SAMPLES / step["file"]).read_bytes()
            if len(data) > LIMIT or hashlib.sha256(data).hexdigest() != step["sha256"]:
                raise ControlError("The installed sample changed. Reinstall the lesson files.", 1)
            settings.write_private(path, data)
        return path if contents(path, step) is not None else None
    except OSError as error:
        raise ControlError("Could not prepare the private lesson file. Check space and permissions.", 1) from error


def command(step, path):
    # The student can re-quote the exercise but cannot change the delivered command.
    return shlex.join([*shlex.split(step["guided"])[:-1], str(path)])
