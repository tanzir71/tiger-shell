"""Apply the desk's key map through KGlobalAccel, keeping unrelated bindings."""
import asyncio
from contextlib import suppress
import json

from . import paths, settings
from .controls import ControlError
from .portal import _call
from .run import run

FIRST = paths.CONFIG / "shortcuts-first-login"
SAVED = paths.STATE / "plasma-shortcuts.json"
PREFERENCES = paths.STATE / "shortcuts.json"
_MAP = paths.PLASMA / "config/shortcuts.json"
_ACCEL = ("org.kde.kglobalaccel", "/kglobalaccel", "org.kde.KGlobalAccel")
PORTABLE = ("launcher", "clips", "cheats", "control", "phone", "capture")
_BUTTONS = {"back": ("ExtraButton1", "BackButton", "XButton1"),
            "forward": ("ExtraButton2", "ForwardButton", "XButton2"),
            "middle": ("MiddleButton", "MidButton")}
_POINTER = "Tiger Shell Shortcut at Pointer"
# Keep the number layer's Meta+/ separate. Only acquire this key while a mouse
# button actually uses it, and never displace somebody else's global binding.
_KEY = "Meta+Ctrl+/"
_GROUP = ["--file", "kcminputrc", "--group", "ButtonRebinds", "--group", "Mouse"]
_mouse_lock = asyncio.Lock()


async def portable(bus, name, value=None, *, check=False):
    """Read or replace one Tiger Shell key without moving another app's keys."""
    from PySide6.QtGui import QKeySequence

    if name not in PORTABLE:
        raise ControlError("Unknown shortcut.")
    component = f"io.github.tanzir71.tigershell.{name}.desktop"
    actions, = await _call(bus, *_ACCEL, "allActionsForComponent", "as", [[component, "", "", ""]])
    action = next((row for row in actions if row[:2] == [component, "_launch"]), None)
    if not action:
        raise ControlError(f"Run desk setup before changing keys.{name}.", 4)
    keys = await _keys(bus, action)
    if len(keys) > 1 or (keys and any(keys[0][1:])):
        raise ControlError(f"Keep one shortcut for keys.{name} in Plasma first.")
    fmt = QKeySequence.SequenceFormat.PortableText
    current = QKeySequence(keys[0][0]).toString(fmt) if keys else "off"
    if value is None or value == current:
        return current
    wanted = []
    if value != "off":
        sequence = QKeySequence.fromString(value, fmt)
        if sequence.count() != 1 or sequence.toString(fmt) != value:
            raise ControlError(f"Check keys.{name}.")
        code = sequence[0].toCombined()
        wanted = [[code, 0, 0, 0]]
        conflicts, = await _call(bus, *_ACCEL, "globalShortcutsByKey", "(ai)(i)", [wanted, [0]])
        if any((info[2], info[0]) != (component, "_launch") for info in conflicts):
            raise ControlError(f"Another app uses {value}. Choose a different key for keys.{name}.")
    if not check:
        rows = _saved()
        for key in keys + wanted:
            if not any(row["action"][:2] == action[:2] and row["key"] == key[0] for row in rows):
                rows.append({"action": action, "key": key[0], "had": key in keys})
        settings.write_private(SAVED, json.dumps(rows, indent=2) + "\n")
        await _assign(bus, action, wanted)
        if await _keys(bus, action) != wanted:
            raise ControlError(f"Plasma could not change keys.{name}.", 1)
    return current


async def _keys(bus, action):
    sequences, = await _call(bus, *_ACCEL, "shortcutKeys", "as", [action])
    return [seq[0] for seq in sequences if any(seq[0])]


async def _assign(bus, action, keys):
    await _call(bus, *_ACCEL, "setForeignShortcutKeys", "asa(ai)", [action, [[key] for key in keys]])


def preferences():
    if not PREFERENCES.is_file():
        return {}
    if PREFERENCES.is_symlink() or PREFERENCES.stat().st_size > 1024 * 1024:
        raise ControlError("Check the Shortcut settings file.", 1)
    try:
        data = json.loads(PREFERENCES.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ControlError("Check the Shortcut settings file.", 1) from error
    if isinstance(data, list):
        # M5 stored the displaced Plasma bindings here. Keep them for setup --undo.
        if SAVED.exists():
            raise ControlError("There are two Plasma shortcut backups. Check them before changing keys.", 1)
        _validate(data)
        PREFERENCES.rename(SAVED)
        return {}
    if not isinstance(data, dict) or any(not isinstance(entry, dict) for entry in data.values()):
        raise ControlError("Check the Shortcut settings file.", 1)
    line = data.get("line", {})
    _active(line.get("mouse", {}))
    if (any(key in line and type(line[key]) is not bool for key in ("show", "press"))
            or line.get("place", "middle") not in ("left", "middle", "right")
            or line.get("opens", "point") not in ("point", "key")
            or line.get("wait", "normal") not in ("short", "normal", "long")):
        raise ControlError("Check the line in Shortcut settings.", 1)
    return data


def _active(mouse):
    if (not isinstance(mouse, dict) or set(mouse) - set(_BUTTONS) - {"enabled"}
            or any(type(value) is not bool for value in mouse.values())):
        raise ControlError("Check the mouse choices in Shortcut settings.")
    return {name for name in _BUTTONS if mouse.get("enabled") and mouse.get(name)}


def _changes(old, new):
    planned = []
    for name in sorted(old ^ new):
        key, *aliases = _BUTTONS[name]
        values = []
        for option in (key, *aliases):
            result = run(["kreadconfig6", *_GROUP, "--key", option])
            if not result.ok:
                raise ControlError("Could not read Plasma’s mouse buttons.")
            values.append(result.output.strip())
        if name in new:
            if any(values):
                raise ControlError("Plasma already uses this button. Choose a different one.")
            planned.append((key, True))
        elif values[0] == "Key," + _KEY:
            # Do not remove a later change made in System Settings.
            planned.append((key, False))
    return planned


def _button(key, on):
    result = run(["kwriteconfig6", "--notify", *_GROUP, "--key", key, "Key," + _KEY if on else "--delete"])
    if not result.ok:
        raise ControlError("Plasma could not change that mouse button.", 1)


async def _pointer(bus, on):
    from PySide6.QtGui import QKeySequence

    options, = await _call(bus, *_ACCEL, "allActionsForComponent", "as", [["kwin", "", "", ""]])
    action = next((row for row in options if row[1] == _POINTER), None)
    if not action:
        if not on:
            return False
        raise ControlError("Sign in again to load Shortcut in the window manager.", 4)
    key = [QKeySequence.fromString(_KEY)[0].toCombined(), 0, 0, 0]
    keys = await _keys(bus, action)
    if on:
        conflicts, = await _call(bus, *_ACCEL, "globalShortcutsByKey", "(ai)(i)", [[key], [0]])
        if keys or conflicts:
            raise ControlError("The key for the pointer panel is already in use. Check Plasma’s shortcuts.")
    elif key not in keys:
        return False
    wanted = [key] if on else [k for k in keys if k != key]
    await _assign(bus, action, wanted)
    if await _keys(bus, action) != wanted:
        raise ControlError("Plasma could not change the shortcut for the pointer panel.", 1)
    return True


async def mouse(bus, name, value):
    if not isinstance(name, str) or name not in (*_BUTTONS, "enabled") or type(value) is not bool:
        raise ControlError("Choose a mouse button.")
    async with _mouse_lock:
        data = preferences()
        choices = data.setdefault("line", {}).setdefault("mouse", {})
        old = _active(choices)
        choices[name] = value
        new = _active(choices)
        changes = await asyncio.to_thread(_changes, old, new)
        saved = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        if len(saved.encode()) > 1024 * 1024:
            raise ControlError("Remove a shortcut before changing the mouse buttons.")
        rollback = []
        try:
            if new and not old and await _pointer(bus, True):
                rollback.append((_pointer, bus, False))
            for key, on in changes:
                await asyncio.to_thread(_button, key, on)
                rollback.append((asyncio.to_thread, _button, key, not on))
            if old and not new and await _pointer(bus, False):
                rollback.append((_pointer, bus, True))
            settings.write_private(PREFERENCES, saved)
        except (Exception, asyncio.CancelledError):
            for undo, *args in reversed(rollback):
                with suppress(ControlError, OSError):
                    await undo(*args)
            raise
        return {"ok": True, "message": "Saved"}


def _saved():
    if not SAVED.exists():
        preferences()
    if not SAVED.is_file():
        return []
    return _validate(json.loads(SAVED.read_text(encoding="utf-8")))


def _validate(rows):
    if not isinstance(rows, list):
        raise ControlError("Check the shortcut backup before changing keys.", 1)
    for row in rows:
        if (not isinstance(row, dict) or not isinstance(row.get("action"), list) or len(row["action"]) != 4
                or not all(isinstance(v, str) for v in row["action"])
                or type(row.get("had")) is not bool or type(row.get("key")) is not int):
            raise ControlError("Check the entries in the shortcut backup.", 1)
    return rows


async def restore(bus):
    rows = _saved()
    if preferences().get("line", {}).get("mouse", {}).get("enabled"):
        await mouse(bus, "enabled", False)
    # Remove the new owners first, then put the displaced keys back. Do not
    # overwrite any unrelated shortcuts the user changed in the meantime.
    for row in sorted(rows, key=lambda record: record["had"]):
        action, key = row["action"], [row["key"], 0, 0, 0]
        keys = await _keys(bus, action)
        if row["had"] and key not in keys:
            await _assign(bus, action, keys + [key])
        elif not row["had"] and key in keys:
            await _assign(bus, action, [k for k in keys if k != key])
    SAVED.unlink(missing_ok=True)
    FIRST.unlink(missing_ok=True)


async def apply(bus):
    from PySide6.QtGui import QKeySequence

    wanted = json.loads(_MAP.read_text(encoding="utf-8"))
    rows = _saved()
    missing = []
    changes = []
    actions = {}
    for label, (component, name) in wanted.items():
        if component not in actions:
            options, = await _call(bus, *_ACCEL, "allActionsForComponent", "as", [[component, "", "", ""]])
            actions[component] = {action[1]: action for action in options}
        target = actions[component].get(name)
        if not target:
            missing.append(label)
            continue
        sequence = QKeySequence.fromString(label, QKeySequence.SequenceFormat.PortableText)
        if sequence.count() != 1 or sequence[0].toCombined() <= 0:
            raise ControlError(f"Check the shortcut for {name}.", 1)
        code = sequence[0].toCombined()
        key = [code, 0, 0, 0]
        conflicts, = await _call(bus, *_ACCEL, "globalShortcutsByKey", "(ai)(i)", [[key], [0]])
        others = [info for info in conflicts if (info[2], info[0]) != (component, name)]
        # Leave a person's custom binding in place. Only move default bindings.
        if any(code not in info[7] for info in others):
            missing.append(label)
            continue
        for action, friendly, owner, title, *_ in others:
            changes.append(([owner, action, title, friendly], code, False))
        changes.append((target, code, True))

    for action, code, enable in changes:
        keys = await _keys(bus, action)
        key = [code, 0, 0, 0]
        had = key in keys
        tiger = action[0].startswith("io.github.tanzir71.tigershell.") or action[1] == "Tiger Shell Arrange"
        if (had != enable or tiger) and not any(r["action"][:2] == action[:2] and r["key"] == code for r in rows):
            rows.append({"action": action, "key": code, "had": had and not tiger})
            settings.write_private(SAVED, json.dumps(rows, indent=2) + "\n")
        if had != enable:
            await _assign(bus, action, keys + [key] if enable else [k for k in keys if k != key])
            if (key in await _keys(bus, action)) != enable:
                raise ControlError("Plasma could not assign a shortcut. Check Settings → Shortcuts.", 1)
    if not missing:
        FIRST.unlink(missing_ok=True)
    return missing
