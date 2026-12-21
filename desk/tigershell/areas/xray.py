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
_APPS = {"dolphin": "Files", "konsole": "Terminal", "firefox": "Browser", "kate": "Kate",
         "wireshark": "Wireshark", "ark": "Ark", "gwenview": "Gwenview", "okular": "Okular",
         "spectacle": "Spectacle", "desk": "Tiger Shell"}
_DOCUMENTS = {".png", ".jpeg", ".jpg", ".pdf", ".docx", ".xlsx", ".pptx", ".odt", ".ods", ".odp", ".tiff"}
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
    return name


def _row(row, file, folder):
    # Expand once. Braces in a filename must never be taken for another placeholder.
    template = row["command"]
    command = template.format(file=shlex.quote(file) if file else "file", folder=shlex.quote(folder))
    reason = ""
    if "{file}" in template and not file:
        reason = "Needs a file"
    elif "{folder}" in template and folder == "FOLDER":
        reason = "Needs a folder"
    if template.startswith("mat2 ") and Path(file).suffix.lower() not in _DOCUMENTS:
        reason = "photos and documents only"

    # The menu shows the name, while Copy and Put need the full path in any working directory.
    short = template.replace(" -- ", " ").replace("desk phone ", "phone ")
    short = short.replace('mkdir {folder}/', 'mkdir ').replace("mv -i {file} {folder}/NEWNAME", "mv {file} …")
    home = str(Path.home()) + "/"
    where = shlex.quote(folder)
    if folder.startswith(home):
        relative = folder[len(home):]
        where = "~/" + (relative.replace(" ", "\\ ") if re.fullmatch(r"[\w./ -]+", relative)
                        else shlex.quote(relative))
    preview = short.format(file=shlex.quote(Path(file).name) if file else "file", folder=where)
    return {**row, "command": command, "preview": preview, "disabled": reason}


def state():
    current, file = front.for_commands()
    name = current.get("resourceClass", "").casefold().removesuffix(".desktop").split(".")[-1]
    if name == "firefox-esr":
        name = "firefox"
    app = "desk" if name == "tigershell" else name
    if file and (app not in _APPS or not any("{file}" in r["command"] for r in _menu(app))):
        app = "dolphin"
    why = "" if app in _APPS else "no-list" if current else "nothing-in-front"
    folder = str(Path(file).parent) if file else _folder(current.get("title", "")) if app == "dolphin" else "FOLDER"
    rows = []
    if _enabled and not why:
        from .. import phone_link
        rows = [_row(row, file, folder) for row in _menu(app)
                if not row["command"].startswith("desk phone ") or phone_link.enabled()]
    return {"enabled": _enabled, "app": app, "name": _APPS.get(app, name.capitalize()),
            "apps": list(_APPS.values()), "window": current.get("window", ""), "why": why,
            "file": file, "rows": rows, "text": "on" if _enabled else "off"}


def act(action, args):
    global _enabled
    if action == "file" and args.keys() == {"path"}:
        path = args["path"]
        if (not isinstance(path, str) or not path.isprintable() or not path.startswith("/")
                or path.startswith("//") or len(path.encode("utf-8")) > 4095):
            raise ControlError("Choose one local file with a printable name.")
        try:
            if not Path(path).is_file():
                raise ControlError("Choose a file that still exists.", 1)
        except OSError as error:
            raise ControlError("This file could not be opened.", 1) from error
        front.choose_file(path)
        _enabled = True
    elif args or action not in ("on", "off", "show"):
        raise ControlError("Choose desk xray on, off or file PATH.")
    elif action != "show":
        _enabled = action == "on"
    value = "on" if _enabled else "off"
    return {"ok": True, "message": "Saved", "text": value, "value": value}


async def watch():
    # The panel follows Changed("front") and requests only the visible menu.
    await asyncio.Future()
