"""One portal-selected monitor and pointer. Keep pictures exclusively in memory."""
import asyncio
from contextlib import suppress
from io import BytesIO
import os
from time import monotonic
from uuid import uuid4

from dbus_fast import Message, MessageType, Variant
from dbus_fast.aio import MessageBus
from PIL import Image

from . import portal
from .controls import ControlError

CAST = "org.freedesktop.portal.ScreenCast"


def encode(raw, size, slow):
    image = Image.frombytes("RGB", size, raw)
    if slow:
        image.thumbnail((640, 480))
    # Stay inside KDE Connect's 64 KiB envelope including base64 and JSON.
    for quality in (76, 56, 36, 30, 26):
        data = BytesIO()
        image.save(data, "JPEG", quality=quality)
        if data.tell() <= 46 * 1024:
            return image.size, data.getvalue()
        image.thumbnail((max(1, image.width * 3 // 4), max(1, image.height * 3 // 4)))
    raise ValueError("Picture too large.")


class Screen(portal.Requests):
    purpose = "Screen sharing"
    timeout = 40

    def __init__(self):
        super().__init__(None)
        self.process = None
        self.session = None
        self.closed = False
        self.latest = None
        self.reader = None

    async def start(self, remember, token):
        self.bus = await MessageBus(negotiate_unix_fd=True).connect()
        await self.bus.introspect(portal.DESKTOP, portal.ROOT)
        result = await self._request("CreateSession", "a{sv}", [], {
            "session_handle_token": Variant("s", "view_" + uuid4().hex)})
        self.session = result["session_handle"]
        info = await self.bus.introspect(portal.DESKTOP, self.session)
        proxy = self.bus.get_proxy_object(portal.DESKTOP, self.session, info)
        self.events = proxy.get_interface("org.freedesktop.portal.Session")
        self.events.on_closed(self._closed)
        options = {"types": Variant("u", 2)}  # pointer only
        if remember:
            options["persist_mode"] = Variant("u", 2)
            if token:
                options["restore_token"] = Variant("s", token)
        await self._request("SelectDevices", "oa{sv}", [self.session], options)
        self.interface = CAST
        await self._request("SelectSources", "oa{sv}", [self.session], {
            "types": Variant("u", 1), "multiple": Variant("b", False), "cursor_mode": Variant("u", 2)})
        self.interface = portal.REMOTE
        result = await self._request("Start", "osa{sv}", [self.session, ""], {})
        if len(result.get("streams", [])) != 1 or result.get("devices") != 2:
            raise ControlError("Select one screen and allow pointer access.", 4)
        self.node, props = result["streams"][0]
        self.width, self.height = props["size"].value
        if not 0 < self.width <= 32768 or not 0 < self.height <= 32768:
            raise ValueError("Missing screen geometry.")
        reply = await asyncio.wait_for(self.bus.call(Message(
            destination=portal.DESKTOP, path=portal.ROOT, interface=CAST, member="OpenPipeWireRemote",
            signature="oa{sv}", body=[self.session, {}])), 5)
        try:
            if reply.message_type != MessageType.METHOD_RETURN or len(reply.unix_fds) != 1:
                raise ControlError("Check the screen sharing permission.", 4)
            fd = reply.unix_fds[reply.body[0]]
            await self._start_reader(["pipewiresrc", f"fd={fd}", f"path={int(self.node)}",
                                      "do-timestamp=true", "keepalive-time=1000"], (fd,))
        finally:
            for fd in reply.unix_fds:
                os.close(fd)
        return result.get("restore_token", "")

    async def _start_reader(self, source, fds):
        scale = min(1, 1280 / self.width, 800 / self.height)
        # RGB rows in GStreamer are padded to a multiple of four bytes.
        self.size = max(4, int(self.width * scale) // 4 * 4), max(1, round(self.height * scale))
        w, h = self.size
        self.process = await asyncio.create_subprocess_exec(
            "gst-launch-1.0", "-q", *source, "!", "videorate", "drop-only=true", "max-rate=2",
            "!", "videoscale", "add-borders=false", "!", "videoconvert",
            "!", f"video/x-raw,format=RGB,width={w},height={h},pixel-aspect-ratio=1/1",
            "!", "fdsink", "fd=1", "sync=false", pass_fds=fds,
            stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE)
        self.reader = asyncio.create_task(self._read())

    async def _read(self):
        try:
            while True:
                data = await self.process.stdout.readexactly(self.size[0] * self.size[1] * 3)
                self.latest = (monotonic(), data)
        except (asyncio.IncompleteReadError, OSError):
            self.closed = True

    def _closed(self, details):
        self.closed = True

    async def picture(self, slow):
        if self.closed or not self.latest or monotonic() - self.latest[0] > 3:
            return None
        return await asyncio.to_thread(encode, self.latest[1], self.size, slow)

    async def click(self, x, y, right):
        async def send(name, sig, *values):
            await portal._call(self.bus, portal.DESKTOP, portal.ROOT, portal.REMOTE, name,
                               "oa{sv}" + sig, [self.session, {}, *values])
        await send("NotifyPointerMotionAbsolute", "udd", self.node, x * self.width, y * self.height)
        button = 273 if right else 272
        try:
            await send("NotifyPointerButton", "iu", button, 1)
        finally:
            await send("NotifyPointerButton", "iu", button, 0)

    async def close(self):
        self.closed = True
        self.latest = None
        if self.bus:
            # This private bus connection owns exactly one session and its outstanding requests.
            self.bus.disconnect()
        if self.process:
            if self.process.returncode is None:
                with suppress(ProcessLookupError):
                    self.process.kill()
            await self.process.wait()
        if self.reader:
            self.reader.cancel()
            await asyncio.gather(self.reader, return_exceptions=True)
        self.latest = None
