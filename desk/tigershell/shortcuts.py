"""Apply the desk's key map through KGlobalAccel, keeping unrelated bindings."""
import json

from . import paths, settings
from .controls import ControlError
from .portal import _call

FIRST = paths.CONFIG / "shortcuts-first-login"
SAVED = paths.STATE / "shortcuts.json"
_MAP = paths.PLASMA / "config/shortcuts.json"
_ACCEL = ("org.kde.kglobalaccel", "/kglobalaccel", "org.kde.KGlobalAccel")


async def _keys(bus, action):
    sequences, = await _call(bus, *_ACCEL, "shortcutKeys", "as", [action])
    return [seq[0] for seq in sequences if any(seq[0])]


async def _assign(bus, action, keys):
    await _call(bus, *_ACCEL, "setForeignShortcutKeys", "asa(ai)", [action, [[key] for key in keys]])


def _saved():
    if not SAVED.is_file():
        return []
    rows = json.loads(SAVED.read_text(encoding="utf-8"))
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
