"""Launch pinned apps, or show their roadmap entry during the build."""
import asyncio
from shutil import which

from . import paths
from .cli import invoke, parse
from .controls import ControlError
from .run import launch, run

APPS = {
    "toolbox": ("Toolbox", 5, "Find a tool by the job you want to do."),
    "watch": ("Watch", 7, "See when a new device joins your own network."),
    "ingle": ("Ingle", 6, "Keep a separate workspace for each client."),
    "slate": ("Slate", 6, "Write and organise notes in Markdown."),
    "phone": ("Phone", 7, "Pair your phone and share files with the desk."),
    "vault": ("Vault", 8, "Store passwords in an encrypted KeePassXC database."),
}


def open_app(name):
    if name not in APPS:
        raise ControlError("Choose a dock app: " + ", ".join(APPS) + ".")
    title, milestone, description = APPS[name]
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
    result = run(["kdialog", "--title", title, "--yes-label", "View roadmap", "--no-label", "Close",
                  "--yesno", f"{description}\n\n{title} is not installed here."], timeout=300)
    if result.ok:
        result = launch(["xdg-open", f"https://tanzir71.github.io/tiger-shell/roadmap/#m{milestone}"])
    if not result.ok and result.code != 1:
        raise ControlError(result.message, result.code)
    return {"ok": True, "message": f"{title} comes with M{milestone}."}
