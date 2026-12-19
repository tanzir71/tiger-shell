"""Keep all theme changes off the session loop, including wallpaper rendering."""
import asyncio

from .. import theme
from ..controls import ControlError


async def state():
    try:
        return await asyncio.to_thread(theme.state)
    except (OSError, ValueError) as error:
        raise ControlError(f"Check the theme files: {error}", 1) from error


async def act(action, args):
    try:
        return await asyncio.to_thread(theme.change, action, args)
    except (OSError, ValueError) as error:
        raise ControlError(f"Could not save this appearance: {error}", 1) from error


async def watch():
    # The service emits Changed("look") after the action finishes.
    await asyncio.Future()
