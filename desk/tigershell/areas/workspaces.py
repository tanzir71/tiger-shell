"""KWin owns the desktop order, permanent IDs, names and current selection."""
import asyncio
import unicodedata

from dbus_fast import Variant

from ..controls import ControlError
from ..portal import _call

KWIN = ("org.kde.KWin", "/VirtualDesktopManager", "org.kde.KWin.VirtualDesktopManager")
PROPERTIES = "org.freedesktop.DBus.Properties"
LIMIT = 20  # KWin's virtual desktop limit
_lock = asyncio.Lock()


def bind(host):
    global _host
    _host = host


def checked_name(name):
    if not isinstance(name, str) or not name.strip() or len(name) > 24 or any(
            unicodedata.category(c) in ("Cc", "Cf", "Cs", "Zl", "Zp") for c in name):
        raise ControlError("Give the workspace a name up to 24 letters long.")
    return name.strip()


async def desktops(bus):
    try:
        props, = await _call(bus, *KWIN[:2], PROPERTIES, "GetAll", "s", [KWIN[2]])
        current = props["current"].value
        rows = [{"id": key, "name": title or f"Desktop {pos + 1}", "current": key == current}
                for pos, key, title in sorted(props["desktops"].value)]
        if any(row["current"] for row in rows):
            return rows
    except (TimeoutError, KeyError, ValueError) as error:
        raise ControlError("Check workspace access in Plasma.", 4) from error
    raise ControlError("The workspace changed. Open the list again.", 1)


async def state():
    from . import clips
    rows = await desktops(_host.bus)
    counts = await clips.counts()
    return [dict(row, clips=counts.get(row["id"], 0)) for row in rows]


async def _go(key):
    await _call(_host.bus, *KWIN[:2], PROPERTIES, "Set", "ssv", [KWIN[2], "current", Variant("s", key)])
    if not any(row["id"] == key and row["current"] for row in await desktops(_host.bus)):
        raise ControlError("Could not switch workspaces. Open the list again.", 1)


async def _create(rows, name):
    if len(rows) >= LIMIT:
        raise ControlError("Plasma allows up to 20 workspaces.")
    await _call(_host.bus, *KWIN, "createDesktop", "us", [len(rows), name])
    old = {row["id"] for row in rows}
    added = [row for row in await desktops(_host.bus) if row["id"] not in old]
    if len(added) != 1 or added[0]["name"] != name:
        raise ControlError("Check the new workspace in Plasma before continuing.", 1)
    return added[0]


async def _rename(key, name):
    await _call(_host.bus, *KWIN, "setDesktopName", "ss", [key, name])
    if not any(row["id"] == key and row["name"] == name for row in await desktops(_host.bus)):
        raise ControlError("Could not rename that workspace. Open the list again.", 1)


async def _remove(rows, index):
    from . import clips
    if len(rows) == 1:
        raise ControlError("Keep at least one workspace.")
    key = rows[index]["id"]
    target = rows[index + 1 if index + 1 < len(rows) else index - 1]
    await _call(_host.bus, *KWIN, "removeDesktop", "s", [key])
    if any(row["id"] == key for row in await desktops(_host.bus)):
        raise ControlError("Plasma kept that workspace. Open the list again.", 1)
    await clips.move_workspace(key, target)
    if rows[index]["current"]:
        await _go(target["id"])


async def act(action, args):
    async with _lock:
        try:
            rows = await desktops(_host.bus)
            key = args.get("id")
            if action == "new":
                key = (await _create(rows, checked_name(args.get("name"))))["id"]
                await _go(key)
            else:
                index = next((i for i, row in enumerate(rows) if row["id"] == key), None)
                if index is None or (action != "go" and not rows[index]["current"]):
                    raise ControlError("That workspace changed. Open the list again.", 1)
                if action == "go":
                    await _go(key)
                elif action == "name":
                    await _rename(key, checked_name(args.get("name")))
                elif action == "remove":
                    await _remove(rows, index)
                else:
                    raise ControlError("Choose a workspace action.")
            return {"ok": True, "id": key}
        except (TimeoutError, OSError, ValueError) as error:
            raise ControlError("Check workspaces in Plasma before trying again.", 1) from error


async def names():
    return [row["name"] for row in await desktops(_host.bus)]


async def apply_names(names, added):
    """Only remove IDs that this loadout added, even if another desktop has the same name."""
    async with _lock:
        rows = await desktops(_host.bus)
        if any(row["id"] not in added for row in rows[len(names):]):
            raise ControlError("The workspace list changed. Review the names again.", 1)
        for i, name in enumerate(names):
            if i == len(rows):
                rows.append(await _create(rows, checked_name(name)))
                added.append(rows[-1]["id"])
            elif rows[i]["name"] != name:
                await _rename(rows[i]["id"], checked_name(name))
        while len(rows) > len(names):
            await _remove(rows, len(rows) - 1)
            rows.pop()


async def watch():
    # clips.watch listens for KWin and Klipper changes together.
    await asyncio.Future()
