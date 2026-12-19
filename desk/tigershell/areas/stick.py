"""Report the writable filesystem used by this session, including a live overlay."""
import asyncio
import os
from pathlib import Path
import re
import shutil

from ..controls import ControlError
from ..stick import usage

_host = None


def bind(host):
    global _host
    _host = host


def state():
    if os.name != "posix" or not Path("/proc/self/mountinfo").is_file():
        raise ControlError("Check space from your Linux session.", 4)
    try:
        mounts = Path("/proc/self/mountinfo").read_text(encoding="utf-8").splitlines()
        live = any(row.split()[4] == "/run/live/medium" for row in mounts)
        saved = not live
        mode = "Installed system"
        if live:
            options = set(Path("/proc/cmdline").read_text(encoding="utf-8", errors="replace").split())
            mode = ("Touch nothing" if {"noswap", "noautomount"} <= options else
                    "My desk" if "persistence" in options else "Leave no trace")
            root = next((m for m in mounts if m.split()[4] == "/"), "")
            upper = re.search(r"(?:,| )upperdir=([^, ]+)", root)
            saved = bool(upper and upper[1].startswith(("/run/live/persistence/", "/lib/live/mount/persistence/")))
            if not saved:
                saved = any(m.split()[4] in ("/run/live/overlay", "/home")
                            and " - tmpfs " not in m and " /dev/" in m for m in mounts)
        usage = shutil.disk_usage(Path.home())
    except OSError as error:
        raise ControlError("Could not read the space in your home folder.", 1) from error
    label = mode + (" · Temporary" if mode == "My desk" and not saved else "")
    text = f"{usage.used / 1e9:.1f} of {usage.total / 1e9:.1f} GB used"
    return {"live": live, "saved": saved, "used": usage.used, "total": usage.total, "free": usage.free,
            "mode": mode, "label": label, "usage": text, "text": f"{label}. {text}."}


async def act(action, args):
    if args:
        raise ControlError("Review the stick in its own window.")
    if action == "usage":
        return await asyncio.to_thread(usage)
    if action == "setup":
        _host.ShowWindow("stick:setup")
        return {"ok": True, "message": "Review storage in the stick window."}
    raise ControlError("Use desk stick to check space.")


async def watch():
    await asyncio.Future()
