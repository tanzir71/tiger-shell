"""Explain a command from the active application's installed menu, without running it."""
import asyncio
from functools import lru_cache
from pathlib import Path
import re
import shlex

import yaml

from .. import paths
from ..controls import ControlError
from . import front

_enabled = False
_APPS = {"dolphin", "konsole", "wireshark", "firefox", "ark", "gwenview", "okular", "kate", "spectacle"}
_FIELDS = {"title", "command", "explain", "reads", "changes"}


@lru_cache(maxsize=10)
def _menu(app):
    try:
        data = yaml.safe_load((paths.REGISTRY / "xray" / f"{app}.yaml").read_text(encoding="utf-8"))
        if not isinstance(data, list) or not 10 <= len(data) <= 25:
            raise ValueError("Expected 10 to 25 entries.")
        for row in data:
            if (not isinstance(row, dict) or row.keys() != _FIELDS
                    or not all(isinstance(v, str) and v and v.isprintable() for v in row.values())):
                raise ValueError("Check the menu fields.")
            if re.search(r"[{}]", re.sub(r"\{(file|folder)\}", "", row["command"])):
                raise ValueError("Check the placeholders.")
        return data
    except (OSError, ValueError, yaml.YAMLError) as error:
        raise ControlError(f"Check the X-ray menu for {app}.", 1) from error


def _folder(title):
    # Dolphin can show a full local path, a short caption, or a remote URL.
    # Never resolve a short name relative to the service's working directory.
    name = re.sub(r" (?:—|–|-) Dolphin(?: <\d+>)?$", "", title)
    if not name.isprintable() or len(title) >= 512:
        return "FOLDER"
    if name in ("Home", "~"):
        name = str(Path.home())
    if name.startswith("~/"):
        name = str(Path.home()) + name[1:]
    if not name.startswith("/") or name.startswith("//"):
        return "FOLDER"
    return shlex.quote(name)


def state():
    current = next((w for w in front.state()["recent"] if w["resourceClass"].casefold()
                    not in {"", "plasmashell", "org.kde.plasmashell", "io.github.tanzir71.tigershell.ui",
                            "tiger shell"}), {})
    name = current.get("resourceClass", "").casefold().removesuffix(".desktop").split(".")[-1]
    if name == "firefox-esr":
        name = "firefox"
    app = name if name in _APPS else "desk"
    folder = _folder(current.get("title", "")) if app == "dolphin" else "FOLDER"
    rows = []
    if _enabled:
        for row in _menu(app):
            command = row["command"].replace("{file}", "FILE").replace("{folder}", folder)
            rows.append({**row, "command": command})
    return {"enabled": _enabled, "app": app, "rows": rows, "text": "on" if _enabled else "off"}


def act(action, args):
    global _enabled
    if args or action not in ("on", "off", "show"):
        raise ControlError("Choose desk xray on or desk xray off.")
    if action != "show":
        _enabled = action == "on"
    value = "on" if _enabled else "off"
    return {"ok": True, "message": "Saved", "text": value, "value": value}


async def watch():
    # The panel follows Changed("front") and requests only the visible menu.
    await asyncio.Future()
