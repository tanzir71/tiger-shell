"""Remember the Plasma settings the desk replaces. Put back only the ones nobody changed since."""
import json
import os
import re
import sys

from . import paths, settings
from .controls import ControlError
from .run import run

KVANTUM = "Kvantum/kvantum.kvconfig"
TIGER_SHELL = "io.github.tanzir71.tigershell.desktop"
APPLETS = ("plasma-" + TIGER_SHELL + "-appletsrc" if os.environ.get("PLASMA_DEFAULT_SHELL") == TIGER_SHELL
           else "plasma-org.kde.plasma.desktop-appletsrc")
FILES = ("kdeglobals", "kwinrc", "konsolerc", "kscreenlockerrc", "plasmarc", KVANTUM, "katerc", "dolphinrc",
         APPLETS, "kiorc", "kwalletrc", "kded5rc", "KDE/UserFeedback.conf")
_GTK = ("gtk-3.0", "gtk-4.0")
_IMPORT = '@import url("tiger-shell.css");'
_IMAGE = "org.kde.image"
_GROUP = re.compile(r"\[((?:[^\]\\]|\\.)*)\]")
_ESCAPES = {"s": " ", "t": "\t", "n": "\n", "r": "\r", "\\": "\\"}
# Values that name something the desk installs. Removing the desk removes what they point to.
_OURS = re.compile(r"Tiger(Shell|Monsoon|Padma|Jonaki|Neel|Local[0-9a-f]{16})|/tigershell/|^Geist( Mono)?,"
                   r"|^io\.github\.tanzir71\.tigershell\.(?:switcher|desktop)$|^kwin/outline/io\.github\.tanzir71\.tigershell/")
_DECORATION = ("kwinrc", ("org.kde.kdecoration2",))
_LABELS = {"kdeglobals": "colours, icons and text size", "kwinrc": "window frames", "konsolerc": "terminal profile",
           "kscreenlockerrc": "lock screen picture", "plasmarc": "Plasma style", KVANTUM: "widget theme",
           "katerc": "text editor", "dolphinrc": "Files", "wallpaper": "wallpaper", APPLETS: "desktop menu",
           "kiorc": "file questions", "kwalletrc": "password store", "kded5rc": "Welcome Centre",
           "KDE/UserFeedback.conf": "feedback",
           "gtk-3.0": "GTK 3 colours", "gtk-4.0": "GTK 4 colours"}
_READ = """print(JSON.stringify(desktops().map(function (d) {
    d.currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    return [String(d.id), String(d.wallpaperPlugin), String(d.readConfig("Image", ""))];
})));"""
_WRITE = """(function (saved) {
    const done = [];
    desktops().forEach(function (d) {
        const old = saved[String(d.id)];
        if (!old) return;
        d.currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
        if (d.wallpaperPlugin !== "org.kde.image" || String(d.readConfig("Image", "")) !== old[2]) return;
        d.writeConfig("Image", old[1]);
        if (old[0] !== "org.kde.image") d.wallpaperPlugin = old[0];
        done.push(String(d.id));
    });
    print(JSON.stringify(done));
})(%s);"""


def _file():
    return paths.STATE / "appearance.json"


def _folder():
    return paths.CONFIG.parent


def _unescape(text):
    """KConfig's file escapes. List separators keep their backslash, as in KConfig."""
    out = []
    i = 0
    while i < len(text):
        if text[i] == "\\" and i + 1 < len(text):
            following = text[i + 1]
            if following in _ESCAPES:
                out.append(_ESCAPES[following])
                i += 2
                continue
            if following == "x" and re.fullmatch("[0-9a-fA-F]{2}", text[i + 2:i + 4]):
                out.append(chr(int(text[i + 2:i + 4], 16)))
                i += 4
                continue
        out.append(text[i])
        i += 1
    return "".join(out)


def _read(name):
    """Plain keys from one file in the person's folder. Flagged and translated keys are left alone."""
    values = {}
    try:
        text = (_folder() / name).read_text(encoding="utf-8", errors="replace")
    except (FileNotFoundError, NotADirectoryError):
        return values
    groups = ("<default>",)
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("["):
            groups = tuple(_unescape(n) for n in _GROUP.findall(line) if not n.startswith("$")) or ("<default>",)
            continue
        # The same file holds the entire panel layout, managed separately by setup.
        if name == APPLETS and groups != ("ActionPlugins", "0", "RightButton;NoModifier"):
            continue
        key, found, value = line.partition("=")
        key = key.strip()
        if found and key and "[" not in key:
            values[(groups, key)] = _unescape(value.strip())
    return values


def _gtk_state(version):
    css = _folder() / version / "gtk.css"
    if css.is_symlink():
        return "linked"
    try:
        return "with" if _IMPORT in css.read_text(encoding="utf-8").splitlines() else "without"
    except FileNotFoundError:
        return "absent"


def _plasma(script):
    result = run(["qdbus6", "org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell.evaluateScript", script],
                 timeout=45)
    if not result.ok:
        raise ControlError(result.message, 4)
    return json.loads(result.output)


def size_bar(percent):
    """Apply the height only to the panel containing our Tiger menu."""
    if (paths.STATE / "panels.json").is_file():
        height = 38 if percent == 150 else 34
        _plasma("""(function () {
            if (!locked) panels().forEach(function (p) {
                if (p.location === "top" && p.widgets().some(w => w.type === "io.github.tanzir71.tigershell.stick"))
                    p.height = %d;
            });
            print("true");
        })();""" % height)


def refresh_panels(expected):
    """Invalidate Plasma 6's cached panel SVGs before the next frame, without moving either panel."""
    if not _plasma("""(function () {
        const selected = theme;
        if (selected !== %s) { print("false"); return; }
        // Assigning the selected name again is a no-op. Both writes run in one shell event.
        theme = selected === "TigerMonsoon" ? "TigerPadma" : "TigerMonsoon";
        theme = selected;
        print(JSON.stringify(theme === selected));
    })();""" % json.dumps(expected)):
        raise ControlError("The panel theme changed again. Choose it once more.", 1)


def refresh_dock_gap():
    """Resample floating margins after moving from Plasma's theme to ours.

    Plasma 6 can keep the old 8 px inset in PanelView while Panel.qml already
    draws the new 10 px padding. Recalculate only our floating task panel.
    """
    if (paths.STATE / "panels.json").is_file():
        _plasma("""(function () {
            if (!locked) panels().forEach(function (p) {
                if (p.location !== "bottom" || !p.floating || p.height !== 58) return;
                const widgets = p.widgets();
                if (!widgets.some(w => w.type === "org.kde.plasma.icontasks") ||
                    !widgets.every(w => ["org.kde.plasma.icontasks",
                        "io.github.tanzir71.tigershell.dockstyle"].includes(w.type))) return;
                p.floating = false;
                p.floating = true;
            });
            print("true");
        })();""")


def _desktops():
    rows = _plasma(_READ)
    if not isinstance(rows, list) or not all(
            isinstance(row, list) and len(row) == 3 and all(isinstance(v, str) for v in row) for row in rows):
        raise ValueError("Unexpected wallpaper list from Plasma.")
    return {key: [plugin, image] for key, plugin, image in rows}


def load():
    try:
        data = json.loads(_file().read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {"keys": [], "wallpaper": {}, "gtk": {}}
    except (OSError, ValueError) as error:
        raise ControlError("Check appearance.json in the Tiger Shell data folder.", 1) from error
    text = (str, type(None))
    if (not isinstance(data, dict) or set(data) != {"keys", "wallpaper", "gtk"}
            or not isinstance(data["keys"], list) or not isinstance(data["wallpaper"], dict)
            or not isinstance(data["gtk"], dict)
            or not all(isinstance(e, list) and len(e) == 5 and e[0] in FILES and isinstance(e[1], list)
                       and e[1] and all(isinstance(g, str) and g for g in e[1]) and isinstance(e[2], str)
                       and e[2] and isinstance(e[3], text) and isinstance(e[4], text) for e in data["keys"])
            or not all(isinstance(v, list) and len(v) == 3 and all(isinstance(s, str) for s in v)
                       for v in data["wallpaper"].values())
            or not all(k in _GTK and v in ("created", "added") for k, v in data["gtk"].items())):
        raise ControlError("Check appearance.json in the Tiger Shell data folder.", 1)
    return data


def snapshot(wallpaper=False):
    load()
    shot = {"files": {name: _read(name) for name in FILES},
            "gtk": {version: _gtk_state(version) for version in _GTK}, "wallpaper": None}
    if wallpaper:
        try:
            shot["wallpaper"] = _desktops()
        except (ControlError, ValueError):
            pass
    return shot


def remember(before):
    """Record what changed since the snapshot. Earlier records keep their original value."""
    after = snapshot(before["wallpaper"] is not None)
    data = load()
    entries = {(f, tuple(g), k): [old, new] for f, g, k, old, new in data["keys"]}
    for name in FILES:
        old, new = before["files"][name], after["files"][name]
        for groups, key in old.keys() | new.keys():
            if old.get((groups, key)) == new.get((groups, key)):
                continue
            entry = entries.setdefault((name, groups, key), [old.get((groups, key)), None])
            entry[1] = new.get((groups, key))
    data["keys"] = [[f, list(g), k, old, new] for (f, g, k), (old, new) in entries.items() if old != new]
    for version in _GTK:
        if before["gtk"][version] in ("absent", "without") and after["gtk"][version] == "with":
            data["gtk"].setdefault(version, "created" if before["gtk"][version] == "absent" else "added")
    for key, (plugin, image) in (after["wallpaper"] or {}).items():
        previous = (before["wallpaper"] or {}).get(key)
        if plugin != _IMAGE or not previous or previous == [plugin, image]:
            continue
        data["wallpaper"].setdefault(key, [*previous, image])[2] = image
    if data["keys"] or data["wallpaper"] or data["gtk"]:
        settings.write_private(_file(), json.dumps(data, indent=1) + "\n")
    else:
        _file().unlink(missing_ok=True)


def tell_apps(icons=True, fonts=True, style=False):
    """Running apps switch icons, fonts and widget theme only when told, as Plasma's own settings do.
    Otherwise at next login. Told the style changed, they load it again, and Kvantum its theme."""
    signals = []
    if style:
        signals.append(("/KGlobalSettings", "org.kde.KGlobalSettings.notifyChange", "2", "0"))
    if icons:
        signals += [("/KGlobalSettings", "org.kde.KGlobalSettings.notifyChange", "4", "0"),
                    ("/KIconLoader", "org.kde.KIconLoader.iconChanged", "0")]
    if fonts:
        signals.append(("/KDEPlatformTheme", "org.kde.KDEPlatformTheme.refreshFonts"))
    results = [run(["gdbus", "emit", "--session", "--object-path", path, "--signal", name, *args])
               for path, name, *args in signals]
    return next((result for result in results if not result.ok), results[-1] if results else None)


def _write(spot, value):
    name, groups, key = spot
    argv = ["kwriteconfig6", "--notify", "--file", name]
    for group in groups:
        argv.extend(["--group", group])
    return run([*argv, "--key", key, *(["--delete"] if value is None else ["--", value])])


def restore():
    """Put back unchanged settings. Returns the parts that could not be restored and keeps them."""
    if not _file().exists():
        return []
    data = load()
    current = {name: _read(name) for name in FILES}
    recorded = {(f, tuple(g), k): [f, g, k, old, new] for f, g, k, old, new in data["keys"]}
    targets = {}
    for spot, (_, _, _, old, new) in recorded.items():
        if current[spot[0]].get(spot[1:]) == new:
            targets[spot] = None if old is not None and _OURS.search(old) else old

    def final(key):
        spot = (*_DECORATION, key)
        return targets[spot] if spot in targets else current["kwinrc"].get((_DECORATION[1], key))

    # Without its theme, the Aurorae engine draws a bare frame. Plasma's own default is Breeze.
    if final("theme") is None and final("library") == "org.kde.kwin.aurorae.v2":
        targets[(*_DECORATION, "library")] = None
    failed = set()
    kept = []
    for spot, value in targets.items():
        if not _write(spot, value).ok:
            failed.add(spot[0])
            if spot in recorded:
                kept.append(recorded[spot])
    wallpaper = {}
    if data["wallpaper"]:
        saved = {key: [plugin, "" if _OURS.search(image) else image, ours]
                 for key, (plugin, image, ours) in data["wallpaper"].items()}
        try:
            _plasma(_WRITE % json.dumps(saved))
        except (ControlError, ValueError):
            failed.add("wallpaper")
            wallpaper = data["wallpaper"]
    gtk = {}
    for version, how in data["gtk"].items():
        folder = _folder() / version
        css = folder / "gtk.css"
        try:
            if not css.is_symlink() and css.is_file():
                lines = css.read_text(encoding="utf-8").splitlines(keepends=True)
                remaining = [line for line in lines if line.rstrip("\r\n") != _IMPORT]
                if not "".join(remaining).strip() and how == "created":
                    css.unlink()
                elif remaining != lines:
                    settings.write_private(css, "".join(remaining))
            (folder / "tiger-shell.css").unlink(missing_ok=True)
        except OSError:
            failed.add(version)
            gtk[version] = how
    run(["qdbus6", "org.kde.KWin", "/KWin", "reconfigure"])
    tell_apps(style=True)
    if kept or wallpaper or gtk:
        settings.write_private(_file(), json.dumps({"keys": kept, "wallpaper": wallpaper, "gtk": gtk}, indent=1)
                               + "\n")
    else:
        _file().unlink()
    return sorted(_LABELS[part] for part in failed)


def defaults():
    """First login on a packaged desk: apply the defaults and remember what they replaced."""
    before = snapshot()
    result = run(["/bin/bash", str(paths.PLASMA / "config/defaults.sh"), str(_folder())], timeout=90)
    remember(before)
    if not result.ok:
        raise ControlError(result.message, 1)
    # Plasma is already running at first login. Without this the dock keeps the old icons until the next login.
    tell_apps(style=True)


if __name__ == "__main__":
    if sys.argv[1:] != ["defaults"]:
        sys.exit("Usage: python3 -m tigershell.appearance defaults")
    try:
        defaults()
    except (ControlError, OSError, ValueError) as error:
        sys.exit(str(error))
