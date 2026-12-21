"""First-login language and keyboard choices for Plasma Wayland."""
import asyncio
from pathlib import Path

from dbus_fast import DBusError

from ..controls import ControlError
from ..portal import _call, require_unlocked
from ..run import run

_bus = None
_lock = asyncio.Lock()
_LANGUAGES = {"en": "en_US", "bn": "bn:en_US"}
_METHODS = {"us": "keyboard-us", "probhat": "m17n_bn_probhat", "khipro": "m17n_bn_khipro-classic"}
_FCITX = ("org.fcitx.Fcitx5", "/controller", "org.fcitx.Fcitx.Controller1")
_DESKTOP = "/usr/share/applications/org.fcitx.Fcitx5.desktop"


def bind(host):
    global _bus
    _bus = host.bus


def state():
    return {"languages": list(_LANGUAGES), "keyboards": list(_METHODS)}


async def _config(command, file, group, key, *args):
    result = await asyncio.to_thread(run, [command, "--file", file, "--group", group, "--key", key, *args])
    if not result.ok:
        raise ControlError(result.message, 4)
    return result.output


def _input_name(current):
    # KWin stores a desktop id or a path. Only read names in the system catalogue.
    name = Path(current).name
    fallback = name.removesuffix(".desktop").split(".")[-1] or "Another keyboard"
    if name.endswith(".desktop"):
        try:
            with (Path(_DESKTOP).parent / name).open(encoding="utf-8") as desktop:
                for line in desktop:
                    if line.startswith("Name="):
                        return line[5:].strip()[:60] or fallback[:60]
        except (OSError, UnicodeError):
            pass
    return " ".join(fallback.split())[:60]


async def _keyboard(method):
    current = await _config("kreadconfig6", "kwinrc", "Wayland", "InputMethod", "--default", "")
    if current and current not in (_DESKTOP, "org.fcitx.Fcitx5.desktop",
                                  "fcitx5-wayland-launcher.desktop", "/usr/share/applications/fcitx5-wayland-launcher.desktop"):
        raise ControlError(f"{_input_name(current)} is active. Choose Fcitx 5 in Virtual Keyboard.", 4)
    if not current:
        if not Path(_DESKTOP).is_file():
            raise ControlError("Install Fcitx 5 and its m17n layouts before choosing a keyboard.", 4)
        await _config("kwriteconfig6", "kwinrc", "Wayland", "InputMethod", "--notify", _DESKTOP)
        await _call(_bus, "org.kde.KWin", "/KWin", "org.kde.KWin", "reconfigure")
    for attempt in range(12):
        running, = await _call(_bus, "org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus",
                               "NameHasOwner", "s", [_FCITX[0]])
        if running:
            break
        await asyncio.sleep(0.25)
    else:
        raise ControlError("Fcitx 5 has not started. Sign in again and reopen Welcome to choose the layout.", 4)
    methods, = await _call(_bus, *_FCITX, "AvailableInputMethods")
    if method not in {row[0] for row in methods}:
        raise ControlError("This layout is missing. Check fcitx5-m17n and m17n-db.", 4)
    group, = await _call(_bus, *_FCITX, "CurrentInputMethodGroup")
    default, entries = await _call(_bus, *_FCITX, "InputMethodGroupInfo", "s", [group])
    additions = [[key, ""] for key in dict.fromkeys(("keyboard-us", method))
                 if key not in {item[0] for item in entries}]
    if additions:
        await _call(_bus, *_FCITX, "SetInputMethodGroupInfo", "ssa(ss)", [group, default, entries + additions])
        _, saved = await _call(_bus, *_FCITX, "InputMethodGroupInfo", "s", [group])
        if not {row[0] for row in entries + additions} <= {row[0] for row in saved}:
            raise ControlError("Check your layouts in Fcitx 5. The group did not save.", 1)
    await _call(_bus, *_FCITX, "SetCurrentIM", "s", [method])
    selected, = await _call(_bus, *_FCITX, "CurrentInputMethod")
    if selected and selected != method:
        raise ControlError("Fcitx 5 kept the previous keyboard. Try again.", 4)


async def act(action, args):
    if (not all(isinstance(value, str) for value in args.values())
            or not (action == "keyboard" and set(args) == {"keyboard"}
                    or action == "language" and set(args) in ({"language"}, {"language", "keyboard"}))
            or "language" in args and args["language"] not in _LANGUAGES
            or "keyboard" in args and args["keyboard"] not in _METHODS):
        raise ControlError("Choose English or Bangla and a keyboard from Welcome.")
    async with _lock:
        try:
            await require_unlocked(_bus)
            if "keyboard" in args:
                await _keyboard(_METHODS[args["keyboard"]])
            if action == "keyboard":
                return {"ok": True, "keyboard": args["keyboard"]}
            await _config("kwriteconfig6", "plasma-localerc", "Translations", "LANGUAGE",
                          _LANGUAGES[args["language"]])
        except (OSError, TimeoutError, DBusError, EOFError, ValueError) as error:
            raise ControlError("Check the virtual keyboard in Plasma settings and try again.", 4) from error
    return {"ok": True, "message": "Saved. Sign in again for translated apps to use this language."}


async def watch():
    await asyncio.Future()
