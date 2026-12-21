"""Launch pinned apps and explain unavailable packages."""
import asyncio
from contextlib import suppress
from shutil import which

from . import paths
from .cli import Request, encode, invoke, parse
from .controls import ControlError
from .run import launch, run

APPS = ("toolbox", "watch", "ingle", "slate", "phone", "vault")


def _missing(name):
    titles = {"files": "Files", "browser": "Browser", "terminal": "Terminal",
              "burpsuite": "Burp Suite", "wireshark": "Wireshark"}
    titles.update({key: key.title() for key in APPS})
    if name not in titles:
        raise ControlError("Choose a pinned app.")
    title = titles[name]
    store = which("plasma-discover")
    if not store:
        result = run(["kdialog", "--title", title, "--sorry",
                      f"{title} is not installed. Check your software manager."], timeout=300)
        if not result.ok and result.code != 1:
            raise ControlError(result.message, result.code)
        return {"ok": True, "message": f"{title} is not installed."}
    result = run(["kdialog", "--title", title, "--yes-label", "Find software", "--no-label", "Close",
                  "--yesno", f"{title} is not installed. Look for it in Discover?"], timeout=300)
    if result.ok:
        result = launch([store, "--search", title])
    if not result.ok and result.code != 1:
        raise ControlError(result.message, result.code)
    return {"ok": True, "message": f"{title} is not installed."}


def open_app(name):
    if name.startswith("tool-"):
        return asyncio.run(invoke(Request("Act", ("tools", "visit", encode({"name": name[5:]})), 5)))
    key = name.removeprefix("missing-")
    try:
        return _missing(key) if key != name else _open(name)
    except (ControlError, OSError):
        with suppress(ControlError, OSError, RuntimeError):
            asyncio.run(invoke(Request("Act", ("setup", "failed", encode({"name": key})), 11)))
        raise


def _open(name):
    if name not in APPS:
        raise ControlError("Choose a dock app: " + ", ".join(APPS) + ".")
    title = name.title()
    if name in ("watch", "toolbox", "phone"):
        if (paths.UI / f"{title}.qml").is_file():
            return asyncio.run(invoke(parse(["ui", "toggle", name])))
    else:
        command = "keepassxc" if name == "vault" else name
        if which(command):
            result = launch([command])
            if not result.ok:
                raise ControlError(result.message, result.code)
            return {"ok": True, "message": f"Opened {title}"}
    return _missing(name)
