"""Provide the local learning path to Toolbox."""
import asyncio

from .. import learn
from ..controls import ControlError


async def state():
    return await asyncio.to_thread(learn.snapshot)


async def act(action, args):
    if action != "check":
        raise ControlError("Choose Check my line in the learning path.")
    return await asyncio.to_thread(learn.check, args.get("id"), args.get("mode"), args.get("line"))


async def watch():
    # Re-read progress and check the installed path stamp on each visit.
    await asyncio.Future()
