"""Shared policy for the desktop and the XDG and session bus launch gate."""
from pathlib import Path
import re

from . import paths, settings

FILE = paths.CONFIG / "phone-link"
INPUTS = Path("/proc/bus/input/devices")


def preferences():
    try:
        lines = FILE.read_text(encoding="utf8").splitlines()
    except (OSError, UnicodeError):
        lines = []
    return {"link": lines[:1] == ["on"], "start": "manual" not in lines,
            "pairedOnce": "paired" in lines,
            "savedName": next((s[5:] for s in lines if s.startswith("name=")), "")}


def enabled():
    return preferences()["link"]


def save(**changes):
    values = {**preferences(), **changes}
    lines = ["on" if values["link"] else "off", "auto" if values["start"] else "manual"]
    if values["pairedOnce"]:
        lines.append("paired")
    if name := values["savedName"]:
        lines.append("name=" + "".join(c for c in name if c.isprintable())[:90])
    settings.write_private(FILE, "\n".join(lines) + "\n")


def local_input():
    try:
        blocks = INPUTS.read_text(errors="replace").split("\n\n")
    except OSError:
        return False
    for record in blocks:
        if re.search(r"power button|sleep button|video bus|consumer control|hotkey|kdeconnect|virtual keyboard",
                     record, flags=re.I):
            continue
        if re.search(r"^H: Handlers=.*\b(mouse[0-9]+|kbd)\b", record, re.M):
            return True
    return False
