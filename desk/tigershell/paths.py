"""One map for the source tree, system installation and each user's files."""
import os
from pathlib import Path
import stat


LIB = Path(__file__).resolve().parent.parent
CHECKOUT = (LIB / "registry" / "controls.yaml").is_file()
SHARE = LIB if CHECKOUT else Path("/usr/share/tigershell")
REGISTRY = SHARE / "registry"
DATA = LIB.parent / "docs" / "data" if CHECKOUT else SHARE / "docs" / "data"
UI = LIB / "ui"
THEMES = SHARE / "themes"
WALLPAPERS = SHARE / "wallpapers"
ICONS = SHARE / "icons"
PLASMA = SHARE / "plasma"
LOOK_AND_FEEL = (PLASMA / "look-and-feel" if CHECKOUT else
                 Path("/usr/share/plasma/look-and-feel/io.github.tanzir71.tigershell.desktop"))


def _xdg(key: str, default: Path) -> Path:
    value = Path(os.environ.get(key, ""))
    return value if value.is_absolute() else default


CONFIG = _xdg("XDG_CONFIG_HOME", Path.home() / ".config") / "tigershell"
STATE = _xdg("XDG_DATA_HOME", Path.home() / ".local/share") / "tigershell"
SETTINGS = CONFIG / "settings.toml"
HISTORY = STATE / "history.json"


def runtime() -> Path:
    """Short-lived files must stay in the signed-in user's private session."""
    root = Path(os.environ.get("XDG_RUNTIME_DIR", ""))
    if not root.is_absolute() or not hasattr(os, "getuid"):
        raise OSError("No desktop session here. Sign in to Plasma first.")
    target = root / "tigershell"
    for folder in (root, target):
        if folder == target:
            folder.mkdir(mode=0o700, exist_ok=True)
        info = folder.lstat()
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid()
                or info.st_mode & 0o077):
            raise PermissionError("The session folder is not private. Sign out and back in.")
    return target
