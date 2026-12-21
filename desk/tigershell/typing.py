"""Paste a completed string and restore the original selection without writing it to disk."""
import asyncio
import os
import select
from time import monotonic
import unicodedata

from dbus_fast import DBusError

from .areas import front
from .controls import ControlError
from .portal import Keyboard, require_unlocked
from .run import run
from .terminal import BIDI

TERMINALS = {"konsole", "org.kde.konsole", "kitty", "alacritty", "xterm", "qterminal"}
_PRIVATE = {"x-kde-passwordmanagerhint", "application/x-kde-passwordmanagerhint",
            "application/x-keepassxc", "application/x-kde-clipboard-password",
            "application/x-secret", "application/x-qt-windows-mime;value=\"excludeclipboardcontentfrommonitorprocessing\""}
_LIMIT = 16 * 1024 * 1024


def _private_offer(text):
    # Offer both types together. A later hint cannot undo a Klipper history entry.
    content = text.encode("utf-8")
    return {"text/plain;charset=utf-8": content, "text/plain": content,
            "x-kde-passwordManagerHint": b"secret"}


async def public_types():
    """Check the offer before reading data, including hints from non-KDE password managers."""
    types = (await _clipboard("wl-paste", "--list-types")).splitlines()
    if any(t.lower() in _PRIVATE or "passwordmanager" in t.lower() for t in types):
        raise ControlError("The clipboard holds a secret. Clear it before sending text.", 1)
    return types


def _read_pipe(fd, remaining):
    deadline = monotonic() + 5
    try:
        data = bytearray()
        while True:
            if not select.select([fd], [], [], max(0, deadline - monotonic()))[0]:
                raise ControlError("The clipboard did not answer. Try again.", 1)
            block = os.read(fd, 65536)
            if not block:
                return bytes(data)
            if len(block) + len(data) > remaining:
                raise ControlError("The clipboard is too large to restore. Save it and clear it first.", 1)
            data.extend(block)
    finally:
        os.close(fd)


async def _clipboard(*args, data=b""):
    result = await asyncio.to_thread(run, list(args), stdin=data, env={"LC_ALL": "C"}, forks=args[0] == "wl-copy")
    if result.ok:
        return result.output
    if args[0] == "wl-paste" and "no selection" in result.message.lower():
        return ""
    raise ControlError(result.message, 4 if result.code == 4 else 1)


class Typing:
    def __init__(self, bus):
        self.keyboard = Keyboard(bus)
        self.lock = asyncio.Lock()

    async def _snapshot(self):
        keyboard = self.keyboard
        revision = keyboard.revision
        types = await public_types()
        saved = {}
        remaining = _LIMIT
        for mime in dict.fromkeys(types):
            if keyboard.revision != revision:
                raise ControlError("The clipboard changed. Try again.", 1)
            fd = await keyboard.clipboard.call_selection_read(keyboard.session, mime)
            saved[mime] = await asyncio.to_thread(_read_pipe, fd, remaining)
            remaining -= len(saved[mime])
        if keyboard.revision != revision:
            raise ControlError("The clipboard changed. Try again.", 1)
        return saved

    async def send(self, text: str, terminal=False, *, expected=None):
        if not text or "\0" in text:
            raise ControlError("Supply some text without null characters.")
        if self.lock.locked():
            raise ControlError("Another paste is finishing. Try again in a moment.", 1)
        async with self.lock:
            try:
                return await self._paste(text, terminal, expected)
            except (DBusError, OSError, TimeoutError) as error:
                raise ControlError("Paste failed. Check the Plasma session and clipboard permissions.", 4) from error

    async def copy_private(self, text):
        """An explicit recovery copy. Leave the selection in place for a manual paste."""
        async with self.lock:
            try:
                await require_unlocked(self.keyboard.bus)
                await self.keyboard.start()
                await public_types()
                await require_unlocked(self.keyboard.bus)
                await self.keyboard.restore(_private_offer(text))
            except (DBusError, OSError, TimeoutError) as error:
                raise ControlError("Could not copy the words. Check clipboard permissions.", 4) from error

    async def _paste(self, text, terminal, expected=None):
        keyboard = self.keyboard
        await require_unlocked(keyboard.bus)
        target = front.state()
        if expected is not None and target.get("window") != expected:
            raise ControlError("The intended window is no longer in front.", 1)
        if not target["pid"] or not target["resourceClass"]:
            raise ControlError("Focus a window first. Check that the Tiger Shell window script is enabled.", 4)
        terminal = terminal or target["resourceClass"].casefold() in TERMINALS
        if terminal and any(unicodedata.category(c) in ("Cc", "Zl", "Zp") or c in BIDI for c in text):
            raise ControlError("Send one line without control characters to a terminal.")
        await keyboard.start()
        await require_unlocked(keyboard.bus)
        if target != front.state():
            raise ControlError("The active window changed. Select the intended window and try again.", 1)
        saved = await self._snapshot()
        keyboard.changed.clear()
        revision = keyboard.revision
        try:
            await keyboard.restore(_private_offer(text))
            await asyncio.wait_for(keyboard.changed.wait(), 2)
            if keyboard.revision != revision + 1 or not keyboard.owns_selection:
                raise ControlError("The clipboard changed. The text was not pasted.", 1)
            await require_unlocked(keyboard.bus)
            if target != front.state() or keyboard.revision != revision + 1:
                raise ControlError("The active window changed. The text was not pasted.", 1)
            await keyboard.paste(terminal)
            await asyncio.sleep(1)
        finally:
            # Respect a fresh user copy even if it happened during the one-second delay.
            if keyboard.owns_selection and keyboard.revision == revision + 1 and keyboard.session:
                if saved:
                    await keyboard.restore(saved)
                else:
                    await _clipboard("wl-copy", "--clear")
        return {"ok": True, "message": "Pasted"}

    async def close(self):
        async with self.lock:
            await self.keyboard.close()
