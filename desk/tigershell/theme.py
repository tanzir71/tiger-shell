"""Install colour data and change independent parts of a Plasma session."""
from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import threading
import time
from uuid import uuid4

from themes import build
from . import appearance, paths, settings, wallpaper
from .controls import ControlError
from .run import Result, run

_LOCK = threading.Lock()
_undo = None
_USER = paths.STATE / "themes"
_BUILT = paths.THEMES / "out"
_CURRENT = paths.CONFIG / "theme.json"
_BUNDLED = ("monsoon", "padma", "jonaki", "neel")


@dataclass(frozen=True)
class Theme:
    id: str
    name: str
    palette: dict
    image: Path
    light: bool
    folder: Path


def _json(file):
    return json.loads(file.read_text(encoding="utf-8"))


def fixed_colours():
    """The colours that are the same in every theme, by their theme.json names (islandSurface, ...)."""
    fixed = _json(paths.THEMES / "tokens.json").get("fixed", {})
    return {re.sub(r"\.(.)", lambda m: m[1].upper(), k): v for k, v in fixed.items() if k != "about"}


def _builtin(key):
    folder = _BUILT / key
    return Theme(key, "Tiger" + key.title(), _json(folder / "theme.json"),
                 paths.WALLPAPERS / f"{key}.jpg", key == "padma", folder)


def _custom(folder):
    from PIL import Image

    if (folder.is_symlink() or not folder.is_dir() or not folder.name.isprintable()
            or folder.name.startswith((".", "-")) or folder.name in (*_BUNDLED, "mine")):
        raise ValueError("Choose a separate folder for the theme.")
    pictures = []
    palette = None
    for file in sorted(folder.iterdir()):
        info = file.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_mode & 0o111:
            raise ValueError("Only ordinary JSON files and pictures are allowed.")
        if file.suffix.lower() == ".json" and info.st_size <= 65536:
            data = _json(file)
            if file.name == "theme.json":
                palette = data
        elif file.suffix.lower() in (".png", ".jpg", ".jpeg") and info.st_size <= 32 * 1024 * 1024:
            with Image.open(file, formats=["JPEG", "PNG"]) as image:
                if image.width * image.height > 40000000:
                    raise ValueError("Choose a smaller wallpaper.")
                image.verify()
            pictures.append(file)
        else:
            raise ValueError("Keep only JSON, PNG and JPEG files in the theme folder.")
    fixed = fixed_colours()
    required = {k for k in _builtin("monsoon").palette if k not in fixed}
    if isinstance(palette, dict):
        palette = {k: v for k, v in palette.items() if k not in fixed}
    if not isinstance(palette, dict) or set(palette) != required:
        raise ValueError("Use all the colour names in the supplied theme.json.")
    if any(not isinstance(v, str) or not re.fullmatch("#[a-fA-F0-9]{6}", v) for v in palette.values()):
        raise ValueError("Each theme colour must be #rrggbb.")
    light = build.luminance(palette["surfaceWindow"]) > build.luminance(palette["textPrimary"])
    title = "TigerLocal" + sha256(folder.name.encode()).hexdigest()[:16]
    fallback = "padma" if light else "monsoon"
    image = pictures[0] if pictures else _builtin(fallback).image
    return Theme(folder.name, title, palette, image, light, paths.STATE / "generated" / title)


def catalogue():
    available = {key: _builtin(key) for key in _BUNDLED}
    refused = {}
    if _USER.is_dir() and not _USER.is_symlink():
        for folder in sorted(_USER.iterdir()):
            if not folder.is_dir():
                continue
            try:
                available[folder.name] = _custom(folder)
            except (ValueError, OSError, ImportError, SyntaxError, OverflowError, RecursionError) as error:
                refused[folder.name] = str(error)
            except Exception as error:
                # A damaged image decoder input must not take the built-in choices down.
                refused[folder.name] = f"Could not read that picture ({type(error).__name__})."
    return available, refused


def _install_custom(theme):
    tokens = _json(paths.THEMES / "tokens.json")
    raw = {re.sub("[A-Z]", lambda m: "." + m[0].lower(), k): v for k, v in theme.palette.items()}
    spec = {"name": theme.name[5:], "colour": raw}
    target = paths.STATE.parent
    with tempfile.TemporaryDirectory() as tmp:
        out, frames = Path(tmp) / "data", Path(tmp) / "frames"
        if not build.generate(spec, tokens, out, frames):
            raise ControlError("Some text has too little contrast. Adjust theme.json to reach 4.5:1.")
        for root, dest in ((out, theme.folder), (out / "plasma", target / "plasma/desktoptheme"),
                           (frames, target / "aurorae/themes"), (out / "kvantum", paths.CONFIG.parent / "Kvantum")):
            for file in root.rglob("*"):
                if file.is_file():
                    settings.write_private(dest / file.relative_to(root), file.read_bytes())
        for ext, dest in (("colors", "color-schemes"), ("colorscheme", "konsole"), ("profile", "konsole"),
                          ("theme", "org.kde.syntax-highlighting/themes")):
            filename = f"{theme.name}.{ext}"
            settings.write_private(target / dest / filename, (out / filename).read_bytes())


def state():
    available, refused = catalogue()
    prefs = settings.read().get("look", {})
    active = available.get(prefs.get("theme"), available["monsoon"])
    return {
        "theme": active.id, "wallpaper": prefs.get("wallpaper", active.id),
        "textSize": prefs.get("textSize", 100), "colours": active.palette,
        "themes": [{"id": t.id, "name": t.id.title() if t.id in _BUNDLED else t.id,
                    "image": t.image.as_uri(), "colours": t.palette} for t in available.values()],
        "wallpapers": [{"id": key, "name": key.title(), "image": (paths.WALLPAPERS / f"{key}.jpg").as_uri()}
                       for key in wallpaper.recipes()],
        "refused": refused, "pattern": prefs.get("pattern", ""), "weaving": wallpaper.progress(),
    }


def _gtk(theme, version):
    root = paths.CONFIG.parent / version
    css = root / "gtk.css"
    if css.is_symlink():
        raise ValueError(f"Add the Tiger Shell colours to your linked {version} stylesheet manually.")
    settings.write_private(root / "tiger-shell.css", (theme.folder / "gtk.css").read_bytes())
    existing = css.read_text(encoding="utf-8") if css.exists() else ""
    line = '@import url("tiger-shell.css");'
    if line not in existing.splitlines():
        settings.write_private(css, line + "\n" + existing)


def _terminals(name):
    """konsoleprofile prints an OSC colour change. Route only that sequence to our own Konsole PTYs."""
    from .terminal import _shells
    folder = paths.runtime() / "shells"
    if not folder.is_dir():
        return
    result = run(["konsoleprofile", "colors=" + name])
    if not result.ok:
        return result
    if result.output != f"\033]50;colors={name}\a":
        raise ValueError("Unexpected output from konsoleprofile.")
    for shell in _shells(folder):
        proc = Path("/proc") / str(shell.pid)
        try:
            if (Path("/proc") / str(shell.parent) / "exe").resolve().name != "konsole":
                continue
            tty = os.readlink(proc / "fd/0")
            if not re.fullmatch(r"/dev/pts/[0-9]+", tty):
                continue
            fd = os.open(tty, os.O_WRONLY | os.O_NOCTTY | os.O_NOFOLLOW | os.O_NONBLOCK)
            try:
                info = os.fstat(fd)
                if stat.S_ISCHR(info.st_mode) and info.st_uid == os.getuid() and os.path.samestat(
                        info, (proc / "fd/0").stat()):
                    os.write(fd, result.output.encode("ascii"))
            finally:
                os.close(fd)
        except (FileNotFoundError, ProcessLookupError):
            continue


def _konsoles(name, ours):
    """Konsole reads DefaultProfile for new windows only. Move open sessions that use one of our profiles."""
    services = run(["qdbus6"])
    if not services.ok:
        return services
    for service in services.output.split():
        if not re.fullmatch(r"org\.kde\.konsole(-[0-9]+)?", service):
            continue
        objects = run(["qdbus6", service])
        for path in objects.output.split() if objects.ok else ():
            if not re.fullmatch(r"/Sessions/[0-9]+", path):
                continue
            current = run(["qdbus6", service, path, "org.kde.konsole.Session.profile"])
            if current.ok and current.output.strip() in ours - {name}:
                run(["qdbus6", service, path, "org.kde.konsole.Session.setProfile", name])


def _config(file, groups, key, value):
    argv = ["kwriteconfig6", "--notify", "--file", file]
    for group in groups:
        argv.extend(["--group", group])
    return run([*argv, "--key", key, str(value)])


def change(action, args):
    global _undo
    if action == "next" and not args:
        action, args = "theme", {"id": "--next"}
    if action == "wallpaper" and set(args) == {"file"}:
        args = {"id": wallpaper.import_picture(args["file"])}
    again = action == "wallpaper" and args == {"id": "mine", "again": True}
    if again:
        args = {"id": "mine"}
    if action == "putBack" and set(args) != {"id"}:
        raise ControlError("Choose the last appearance change.")
    if action not in ("theme", "wallpaper", "textSize", "putBack") or set(args) - {"id", "login"}:
        raise ControlError("Choose theme, wallpaper or textSize.")
    if "login" in args and (type(args["login"]) is not bool or action != "theme" or "id" not in args):
        raise ControlError("Use --login with a supplied theme.")
    if "id" not in args:
        value = state()[action]
        return {"ok": True, "value": value, "text": str(value), "message": str(value)}
    if not os.environ.get("DBUS_SESSION_BUS_ADDRESS") or os.name != "posix":
        raise ControlError("Sign in to Plasma before changing the desktop.", 4)
    if not _LOCK.acquire(blocking=False):
        raise ControlError("A theme change is in progress. Try again in a moment.", 1)
    try:
        if action == "putBack":
            if not _undo or args["id"] != _undo[0] or time.monotonic() > _undo[1]:
                raise ControlError("That change can no longer be put back.")
            _, _, field, old, expected = _undo
            _undo = None
            if settings.read().get("look", {}) != expected:
                raise ControlError("Appearance has changed again.")
            return _apply(field, old[field], False, old["wallpaper"], variation=old["_variation"])
        _undo = None
        old = state()
        old["_variation"] = settings.read().get("look", {}).get("variation", "")
        choice = args["id"]
        if action == "theme" and choice == "--next" and "login" not in args:
            names = [row["id"] for row in old["themes"]]
            choice = names[(names.index(old["theme"]) + 1) % len(names)]
        result = _apply(action, choice, args.get("login", False), variation=uuid4().hex if again else None)
        if result["ok"] and not args.get("login") and (choice != old[action] or again):
            token = uuid4().hex
            _undo = (token, time.monotonic() + 6, action, old, settings.read().get("look", {}))
            result.update(putBack=token, previous=old[action])
        return result
    finally:
        _LOCK.release()


def _apply(action, choice, login, previous_picture=None, *, variation=None):
    prefs = settings.read()
    look = prefs.setdefault("look", {})
    available, refused = catalogue()
    failures = {}
    before = appearance.snapshot(wallpaper=action != "textSize")

    def step(label, function, *values, **kwargs):
        try:
            result = function(*values, **kwargs)
            if isinstance(result, Result) and not result.ok:
                failures[label] = result.message
                return False
            return True
        except (OSError, ValueError, ControlError) as error:
            failures[label] = str(error)
            return False

    if action == "textSize":
        if type(choice) is not int or choice not in (100, 110, 125, 150):
            raise ControlError("Choose 100, 110, 125 or 150 percent.")
        for key in ("font", "menuFont", "toolBarFont", "fixed"):
            font = "Geist Mono" if key == "fixed" else "Geist"
            size = (9 if key == "menuFont" else 10) * choice / 100
            # Qt 6 reads a ten-field font string on the old weight scale, where 400 means Black.
            step(key, _config, "kdeglobals", ["General"], key,
                 f"{font},{size:g},-1,5,400,0,0,0,0,0,0,0,0,0,0,1")
        step("Open apps", appearance.tell_apps, icons=False)
        step("Top bar", appearance.size_bar, choice)
        look["textSize"] = choice
    elif not isinstance(choice, str):
        raise ControlError("Use the name of a theme or picture.")
    else:
        if action == "theme":
            if choice not in available:
                raise ControlError(refused.get(choice, "Choose a theme: " + ", ".join(available) + "."))
            theme = available[choice]
            if choice not in _BUNDLED:
                if login:
                    raise ControlError("Choose a supplied theme for the login screen.")
                _install_custom(theme)
            name = theme.name
            for key, value in (("library", "org.kde.kwin.aurorae.v2"), ("theme", "__aurorae__svg__" + name),
                               ("ButtonsOnLeft", ""), ("ButtonsOnRight", "IAX"),
                               ("BorderSizeAuto", "false"), ("BorderSize", "Normal")):
                step("Window buttons", _config, "kwinrc", ["org.kde.kdecoration2"], key, value)
            icons = "TigerShell-Light" if theme.light else "TigerShell"
            step("Icons", _config, "kdeglobals", ["Icons"], "Theme", icons)
            # Kvantum draws every Qt program's buttons, lists and menus from the theme's own SVG.
            step("App widgets", _config, appearance.KVANTUM, ["General"], "theme", name)
            for other in {item.name for item in available.values()} - {name}:
                step("App widgets", run, ["kwriteconfig6", "--file", appearance.KVANTUM, "--group", "Applications",
                                          "--key", other + build.SIDE, "--delete"])
            step("App widgets", _config, appearance.KVANTUM, ["Applications"], name + build.SIDE, build.SIDE_APPS)
            # Qt ignores a style notification for the same plugin key. Use Kvantum's second key
            # during the palette change so long-lived apps, KWin and the global menu reload the SVG.
            if look.get("theme") != choice:
                step("App widgets", _config, "kdeglobals", ["KDE"], "widgetStyle", "kvantum-dark")
                step("App widgets", appearance.tell_apps, icons=False, fonts=False, style=True)
            # Let the first palette notification load the new widget SVG, including KWin's title menu.
            step("Bar and dock", run, ["plasma-apply-desktoptheme", name])
            step("Plasma colours", run, ["plasma-apply-colorscheme", name])
            previous = before["files"]["plasmarc"].get((("Theme",), "name"))
            if previous not in {item.name for item in available.values()} and "Bar and dock" not in failures:
                step("Dock spacing", appearance.refresh_dock_gap)
            step("App widgets", _config, "kdeglobals", ["KDE"], "widgetStyle", "kvantum")
            step("Icons", appearance.tell_apps, fonts=False, style=True)
            for key, value in (("Auto Color Theme Selection", "false"), ("Color Theme", name)):
                step("Text editor", _config, "katerc", ["KTextEditor Renderer"], key, value)
            step("Window manager", run, ["qdbus6", "org.kde.KWin", "/KWin", "reconfigure"])
            step("New terminals", _config, "konsolerc", ["Desktop Entry"], "DefaultProfile", name + ".profile")
            step("Open terminals", _terminals, name)
            step("Open terminals", _konsoles, name, {item.name for item in available.values()})
            for version in ("gtk-3.0", "gtk-4.0"):
                step(version, _gtk, theme, version)
            step("Slate", lambda: settings.write_private(paths.CONFIG / "slate.css",
                                                        (theme.folder / "slate.css").read_bytes()))
            if login:
                step("Login screen", run, ["/usr/bin/pkexec", "--disable-internal-agent",
                                           str(paths.LIB / "set-login-theme"), choice],
                     timeout=75)
            step("Desk colours", settings.write_private, _CURRENT, json.dumps(theme.palette, indent=2) + "\n")
            look["theme"] = choice
            picture = previous_picture or ("mine" if look.get("wallpaper") == "mine" else choice)
        else:
            theme = available.get(look.get("theme"), available["monsoon"])
            picture = choice
        try:
            variant = look.get("variation", "") if variation is None else variation
            path = (available[picture].image if picture in available else
                    wallpaper.picture(picture, theme.id, theme.palette, variation=variant))
            if not path.is_file():
                raise ControlError("The picture is missing. Choose another.", 4)
            step("Lock screen", _config, "kscreenlockerrc", ["Greeter", "Wallpaper", "org.kde.image", "General"],
                 "Image", path.as_uri())
            if step("Wallpaper", run, ["plasma-apply-wallpaperimage", str(path)]):
                look["wallpaper"] = picture
                if picture == "mine":
                    look["variation"] = variant
                    look["pattern"] = (path.name[:4] + "-" + path.name[4:8]).upper()
        except (OSError, ValueError, ControlError) as error:
            failures["Wallpaper"] = str(error)
    if action == "theme" and "Bar and dock" not in failures:
        step("Bar and dock", appearance.refresh_panels, name)
    step("Restore point", appearance.remember, before)
    step("Settings", settings.write, prefs)
    if failures:
        return {"ok": False, "code": 1, "message": "Could not change: " + ", ".join(failures) + ".",
                "failed": failures}
    return {"ok": True, "message": "Saved", "value": choice}
