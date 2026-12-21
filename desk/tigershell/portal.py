"""One keyboard-only XDG desktop session shared by the user's paste requests."""
import asyncio
from contextlib import suppress
import os
import re
import sys
from uuid import uuid4

from dbus_fast import DBusError, Message, MessageType, Variant

from . import paths, settings
from .controls import ControlError

DESKTOP = "org.freedesktop.portal.Desktop"
ROOT = "/org/freedesktop/portal/desktop"
REMOTE = "org.freedesktop.portal.RemoteDesktop"
CLIPBOARD = "org.freedesktop.portal.Clipboard"
STORE = "org.freedesktop.impl.portal.PermissionStore"
APPS = ("io.github.tanzir71.tigershell", "org.kde.kdeconnect.daemon")
TOKEN = paths.STATE / "keyboard.token"
_MODIFIERS = {"Ctrl": 0xffe3, "Alt": 0xffe9, "Shift": 0xffe1, "Meta": 0xffeb, "Super": 0xffeb}
_KEYS = {"Left": 0xff51, "Up": 0xff52, "Right": 0xff53, "Down": 0xff54, "Home": 0xff50,
         "End": 0xff57, "Enter": 0xff0d, "Return": 0xff0d, "Space": 32, "Tab": 0xff09,
         "Backspace": 0xff08, "Del": 0xffff, "Delete": 0xffff, "Print": 0xff61, "Esc": 0xff1b,
         "PgUp": 0xff55, "PgDown": 0xff56, "Insert": 0xff63,
         **{f"F{n}": 0xffbd + n for n in range(1, 25)}}


def chords(sequence):
    """Validate the entire one- or two-step shortcut before pressing anything."""
    parts = re.split(r"(?<!\+),\s*", sequence) if isinstance(sequence, str) else []
    if not 1 <= len(parts) <= 2:
        raise ControlError("Choose a shortcut with one or two steps.")
    steps = []
    for part in parts:
        *mods, key = part.strip().split("+")
        symbol = _KEYS.get(key)
        if re.fullmatch(r"[a-zA-Z0-9,./;='\[\]\\\x60-]", key):
            symbol = ord(key.lower())
        if not symbol or any(m not in _MODIFIERS for m in mods):
            raise ControlError("This shortcut contains an unknown key.")
        modifiers = [_MODIFIERS[m] for m in mods]
        if len(set(modifiers)) != len(modifiers):
            raise ControlError("Use each modifier once.")
        steps.append([*modifiers, symbol])
    return steps


async def _call(bus, destination, path, interface, member, signature="", body=None):
    message = Message(destination=destination, path=path, interface=interface, member=member,
                      signature=signature, body=body or [])
    reply = await asyncio.wait_for(bus.call(message), 5)
    if reply.message_type == MessageType.ERROR:
        raise ControlError(f"{member} is unavailable. Check the desktop permissions in Plasma.", 4)
    return reply.body


async def require_unlocked(bus):
    # Never assume the screen is unlocked when the locker is unavailable.
    for path in ("/ScreenSaver", "/org/freedesktop/ScreenSaver"):
        try:
            active, = await _call(bus, "org.freedesktop.ScreenSaver", path,
                                  "org.freedesktop.ScreenSaver", "GetActive")
        except ControlError:
            continue
        if active:
            raise ControlError("Unlock the screen before sending text.", 1)
        return
    raise ControlError("Could not check the screen lock. Sign in to Plasma.", 4)


class Requests:
    """Match a portal reply to its unique owner and request path."""
    interface = REMOTE
    purpose = "Keyboard access"
    timeout = 20

    def __init__(self, bus):
        self.bus = bus

    async def _request(self, name, signature, args, options):
        # Subscribe before calling. A restored permission can respond before the method returns.
        token = "desk_" + uuid4().hex
        sender = self.bus.unique_name[1:].replace(".", "_")
        path = f"{ROOT}/request/{sender}/{token}"
        options["handle_token"] = Variant("s", token)
        rule = (f"type='signal',sender='{DESKTOP}',path='{path}',"
                "interface='org.freedesktop.portal.Request',member='Response'")
        dbus = ("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus")
        owner, = await _call(self.bus, *dbus, "GetNameOwner", "s", [DESKTOP])
        future = asyncio.get_running_loop().create_future()

        def response(message):
            if (message.message_type == MessageType.SIGNAL and message.path == path
                    and message.interface == "org.freedesktop.portal.Request"
                    and message.member == "Response" and message.sender == owner and not future.done()):
                future.set_result(message.body)

        await _call(self.bus, *dbus, "AddMatch", "s", [rule])
        self.bus.add_message_handler(response)
        try:
            actual, = await _call(self.bus, DESKTOP, ROOT, self.interface, name, signature, [*args, options])
            if actual != path:
                raise ControlError("The portal returned an unexpected request. Check the Plasma version.", 4)
            code, result = await asyncio.wait_for(future, self.timeout)
            if code:
                raise ControlError(f"{self.purpose} was cancelled or refused.", 3)
            return {key: value.value for key, value in result.items()}
        except (TimeoutError, asyncio.CancelledError):
            with suppress(ControlError, TimeoutError):
                await _call(self.bus, DESKTOP, path, "org.freedesktop.portal.Request", "Close")
            raise
        finally:
            self.bus.remove_message_handler(response)
            with suppress(ControlError, TimeoutError):
                await _call(self.bus, *dbus, "RemoveMatch", "s", [rule])


class Keyboard(Requests):
    def __init__(self, bus):
        super().__init__(bus)
        self.session = None
        self.clipboard = None
        self._session_proxy = None
        self._selection = {}
        self._transfers = set()
        self.revision = 0
        self.changed = asyncio.Event()

    async def start(self, *, keyboard_only=False):
        if self.session:
            return
        token = paths.STATE / "shortcut-keyboard.token" if keyboard_only else TOKEN
        if not keyboard_only:
            info = await self.bus.introspect(DESKTOP, ROOT)
            obj = self.bus.get_proxy_object(DESKTOP, ROOT, info)
            if not any(i.name == CLIPBOARD for i in info.interfaces):
                raise ControlError("This desktop cannot restore the clipboard. Update the KDE portal.", 4)
            clipboard = obj.get_interface(CLIPBOARD)
        session = await self._request("CreateSession", "a{sv}", [], {
            "session_handle_token": Variant("s", "desk_" + uuid4().hex)
        })
        self.session = session["session_handle"]
        try:
            info = await self.bus.introspect(DESKTOP, self.session)
            proxy = self.bus.get_proxy_object(DESKTOP, self.session, info)
            self._session_proxy = proxy.get_interface("org.freedesktop.portal.Session")
            self._session_proxy.on_closed(self._closed)
            options = {"types": Variant("u", 1), "persist_mode": Variant("u", 2)}
            if token.is_file():
                options["restore_token"] = Variant("s", token.read_text(encoding="utf-8").strip())
            await self._request("SelectDevices", "oa{sv}", [self.session], options)
            if not keyboard_only:
                await clipboard.call_request_clipboard(self.session, {})
            result = await self._request("Start", "osa{sv}", [self.session, ""], {})
            if keyboard_only and result.get("devices") != 1:
                raise ControlError("Allow keyboard access to press a shortcut.", 3)
            if not keyboard_only and (result.get("devices") != 1 or not result.get("clipboard_enabled")):
                raise ControlError("Allow keyboard and clipboard access to paste finished words.", 3)
            if result.get("restore_token"):
                settings.write_private(token, result["restore_token"])
            else:
                token.unlink(missing_ok=True)
            if keyboard_only:
                return
            self.clipboard = clipboard
            clipboard.on_selection_transfer(self._transfer)
            clipboard.on_selection_owner_changed(self._owner)
        except BaseException:
            await self.close()
            raise

    def _closed(self, details):
        if self.clipboard:
            self.clipboard.off_selection_transfer(self._transfer)
            self.clipboard.off_selection_owner_changed(self._owner)
        if self._session_proxy:
            self._session_proxy.off_closed(self._closed)
        self._session_proxy = self.session = self.clipboard = None
        self._selection = {}
        self.changed.set()

    async def close(self):
        if self.session:
            with suppress(DBusError, ControlError, TimeoutError, OSError):
                await _call(self.bus, DESKTOP, self.session, "org.freedesktop.portal.Session", "Close")
        self._closed({})
        for task in self._transfers:
            task.cancel()
        await asyncio.gather(*self._transfers, return_exceptions=True)

    async def paste(self, terminal):
        await self.press("Ctrl+Shift+V" if terminal else "Ctrl+V")

    async def press(self, sequence, check=None):
        session = self.session
        if not session:
            raise ControlError("Keyboard access ended. Choose the shortcut again.", 4)

        async def key(symbol, state):
            await _call(self.bus, DESKTOP, ROOT, REMOTE, "NotifyKeyboardKeysym",
                        "oa{sv}iu", [session, {}, symbol, state])

        for index, step in enumerate(chords(sequence)):
            if index:
                await asyncio.sleep(.03)
            pressed = []
            try:
                for symbol in step:
                    if check:
                        await check()
                    pressed.append(symbol)
                    await key(symbol, 1)
            finally:
                for symbol in reversed(pressed):
                    with suppress(DBusError, ControlError, OSError, TimeoutError):
                        await key(symbol, 0)

    def _owner(self, session, options):
        if session != self.session:
            return
        self.revision += 1
        self.changed.set()
        if not options.get("session_is_owner", Variant("b", False)).value:
            self._selection = {}

    @property
    def owns_selection(self):
        return bool(self._selection)

    async def restore(self, formats):
        # Wayland requests individual formats later, when the next app pastes.
        self._selection = formats
        try:
            await self.clipboard.call_set_selection(self.session, {"mime_types": Variant("as", list(formats))})
        except BaseException:
            self._selection = {}
            raise

    def _transfer(self, session, mime, serial):
        if session == self.session:
            task = asyncio.create_task(self._send(self.clipboard, session, serial, self._selection.get(mime)))
            self._transfers.add(task)
            task.add_done_callback(self._transfers.discard)

    async def _send(self, clipboard, session, serial, content):
        success = False
        try:
            if content is not None:
                fd = await clipboard.call_selection_write(session, serial)
                try:
                    await asyncio.to_thread(_write_pipe, fd, content)
                    success = True
                finally:
                    os.close(fd)
        except (DBusError, OSError):
            pass
        finally:
            with suppress(DBusError, OSError):
                await clipboard.call_selection_write_done(session, serial, success)


def _write_pipe(fd, content):
    import select
    os.set_blocking(fd, False)
    pending = memoryview(content)
    while pending:
        if not select.select([], [fd], [], 5)[1]:
            raise TimeoutError
        pending = pending[os.write(fd, pending):]


async def permission(app: str, remove: bool):
    """Installer only. Never grant access to an unnamed app or an entire desktop."""
    from dbus_fast.aio import MessageBus
    if app not in APPS or os.getuid() == 0:
        raise ControlError("Choose a named desktop app from your own session.")
    marker = paths.STATE / f"portal-{app}"
    if remove and not marker.is_file():
        return
    bus = await MessageBus().connect()
    try:
        location = (STORE, "/org/freedesktop/impl/portal/PermissionStore", STORE)
        if remove:
            await _call(bus, *location, "DeletePermission", "sss", ["kde-authorized", "remote-desktop", app])
            marker.unlink(missing_ok=True)
            if app == APPS[0]:
                TOKEN.unlink(missing_ok=True)
        else:
            existing = await bus.call(Message(destination=STORE, path=location[1], interface=STORE,
                                              member="Lookup", signature="ss", body=["kde-authorized", "remote-desktop"]))
            if existing.message_type == MessageType.ERROR:
                if not existing.error_name.endswith(".NotFound"):
                    raise ControlError("Could not check existing permissions.", 4)
            elif app in existing.body[0]:
                print("Keeping your existing permission choice.")
                return
            await _call(bus, *location, "SetPermission", "sbssas",
                        ["kde-authorized", True, "remote-desktop", app, ["yes"]])
            settings.write_private(marker, "yes\n")
    finally:
        bus.disconnect()


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("allow", "remove"):
        sys.exit("Choose allow or remove and a desktop app id.")
    try:
        asyncio.run(permission(sys.argv[2], sys.argv[1] == "remove"))
    except (ControlError, OSError, DBusError) as error:
        sys.exit(str(error))
