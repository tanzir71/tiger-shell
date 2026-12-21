"""Keep all theme changes off the session loop, including wallpaper rendering."""
import asyncio

from .. import theme, wallpaper
from ..controls import ControlError
from . import front

_host = _offer = None


def bind(host):
    global _host
    _host = host


async def state():
    try:
        return await asyncio.to_thread(theme.state)
    except (OSError, ValueError) as error:
        raise ControlError(f"Check the theme files: {error}", 1) from error


async def act(action, args):
    global _offer
    if action == "progress" and not args:
        return {"ok": True, "weaving": wallpaper.progress()}
    if action == "notice":
        if not _offer or args.get("id") != _offer[0] or args.get("action") != "restore":
            raise ControlError("That theme has changed again.")
        action, args = "putBack", {"id": _offer[1]}
    try:
        result = await asyncio.to_thread(theme.change, action, args)
    except (OSError, ValueError) as error:
        raise ControlError(f"Could not save this appearance: {error}", 1) from error
    if not _host or not result.get("ok") or not (args or action == "next"):
        return result
    if _offer:
        _offer = None
        await _host.dismiss("look")
    if action in ("theme", "next") and result.get("putBack") and (front.reopen or action == "next"):
        now, old = result["value"].title(), result["previous"].title()
        apps = " and ".join(front.reopen)
        detail = f"Was {old}."
        if apps:
            detail = (f"{apps} changes when you open it again." if len(front.reopen) == 1
                      else f"{apps} change when you open them again.")
        notice = await _host.notice("look", f"{now} is on", detail,
                                    [{"id": "restore", "title": f"Put {old} back"}],
                                    tag="look", icon="tiger-check", timeout=6000)
        _offer = notice, result["putBack"]
    return result


async def watch():
    await asyncio.Future()
