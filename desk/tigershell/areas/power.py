"""Power profiles and a session-owned screen inhibition."""
import asyncio
import re

from ..controls import ControlError
from ..portal import _call, require_unlocked
from ..run import run

_host = None
_cookie = None
_lock = asyncio.Lock()
_PROFILES = ("power-saver", "balanced", "performance")
_SAVER = ("org.freedesktop.ScreenSaver", "/ScreenSaver", "org.freedesktop.ScreenSaver")


def bind(host):
    global _host, _cookie
    _host = host
    _cookie = None


def _profiles():
    result = run(["powerprofilesctl", "list"], timeout=3)
    if not result.ok:
        return [], ""
    supported, selected = [], ""
    for line in result.output.splitlines():
        match = re.fullmatch(r"\s*(\*?)\s*([a-z-]+):\s*", line)
        if match and match[2] in _PROFILES:
            supported.append(match[2])
            if match[1]:
                selected = match[2]
    return [name for name in _PROFILES if name in supported], selected


async def state():
    profiles, selected = await asyncio.to_thread(_profiles)
    return {"profiles": profiles, "selected": selected, "awake": _cookie is not None}


async def _release():
    global _cookie
    if _cookie is not None:
        await _call(_host.bus, *_SAVER, "UnInhibit", "u", [_cookie])
        _cookie = None


async def act(action, args):
    if action == "low" and set(args) == {"percent", "minutes"}:
        percent, minutes = args["percent"], args["minutes"]
        if type(percent) is not int or not 0 <= percent <= 15 or type(minutes) is not int or minutes < 0:
            raise ControlError("Check the battery level.")
        estimate = f"About {minutes} minute{'s' if minutes != 1 else ''} left. " if minutes else ""
        await _host.notice("power", f"Battery at {percent}%", estimate + "Plug in or save your work.",
                           tag="battery", icon="tiger-battery-low", urgent=True)
        return {"ok": True}
    try:
        return await _change(action, args)
    except (TimeoutError, OSError, EOFError) as exc:
        raise ControlError("Could not reach the power settings. Try again.") from exc


async def _change(action, args):
    global _cookie
    async with _lock:
        await require_unlocked(_host.bus)
        if action == "profile" and set(args) == {"id"} and args["id"] in _PROFILES:
            if args["id"] not in (await state())["profiles"]:
                raise ControlError("That power setting is not available here.")
            result = await asyncio.to_thread(run, ["powerprofilesctl", "set", args["id"]], timeout=5)
            if not result.ok:
                raise ControlError("Could not change the power setting. Check the power cable.")
        elif action == "awake" and set(args) == {"enabled"} and type(args["enabled"]) is bool:
            if args["enabled"] and _cookie is None:
                _cookie, = await _call(_host.bus, *_SAVER, "Inhibit", "ss",
                                       ["Tiger Shell", "Keep the screen on"])
            elif not args["enabled"]:
                await _release()
        else:
            raise ControlError("Choose a power setting from the battery menu.")
        return {"ok": True, **await state()}


async def watch():
    try:
        await asyncio.Future()
    finally:
        if _cookie is not None:
            try:
                await _release()
            except (OSError, ControlError, EOFError):
                pass  # The session bus also releases it when the service exits.
