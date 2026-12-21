"""Provide the local learning path to Toolbox."""
import asyncio

from .. import learn
from ..cli import Request
from ..controls import ControlError
from ..portal import require_unlocked

_host = None


def bind(host):
    global _host
    _host = host


async def state():
    return await asyncio.to_thread(learn.snapshot)


async def act(action, args):
    if "path" in args:
        if action in ("put", "restore"):
            await require_unlocked(_host.bus)
        reply = await asyncio.to_thread(learn.investigate, action, args)
        if "command" in reply:
            return await _host.dispatch(Request("Put", (reply["command"],), 2))
        return reply
    if action in ("put", "restore"):
        await require_unlocked(_host.bus)
        command = await asyncio.to_thread(learn.checked_command, args.get("id"), args.get("line"), action == "restore")
        if not command:
            return {"ok": False, "changed": True, "message": "The lesson file changed. Put back the original."}
        if action == "restore":
            return {"ok": True, "message": "Original restored"}
        return await _host.dispatch(Request("Put", (command,), 2))
    if action != "check":
        raise ControlError("Choose Check my line in the learning path.")
    return await asyncio.to_thread(learn.check, args.get("id"), args.get("mode"), args.get("line"))


async def watch():
    # Re-read progress and check the installed path stamp on each visit.
    await asyncio.Future()
