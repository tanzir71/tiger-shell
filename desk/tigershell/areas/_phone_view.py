"""Consent and bounded, single-use pictures for one paired phone at a time."""
import asyncio
import base64
from datetime import datetime
from html import escape
from time import monotonic
from uuid import uuid4

from dbus_fast import DBusError

from ..controls import ControlError
from ..phone_screen import Screen
from . import phone

_ERRORS = (ControlError, DBusError, OSError, ValueError, TimeoutError, EOFError, KeyError)


class View:
    def __init__(self, owner):
        self.owner = owner
        self.peer = ""
        self.phase = ""
        self.notice = ""
        self.retry = None
        self.task = None
        self.screen = None
        self.session = ""
        self.until = 0
        self.shown = 0
        self.frame = ""
        self.last_sent = 0

    def state(self):
        if self.phase != "active":
            return {}
        return {"id": self.session, "name": self.name, "since": self.since}

    def stop(self, peer=None):
        if not peer or self.retry and peer == self.retry[1]:
            self.retry = None
        if not self.peer or peer and self.peer != peer:
            return
        self.peer = self.phase = self.session = self.notice = self.frame = ""
        self.screen = None
        if self.task and self.task is not asyncio.current_task():
            self.task.cancel()
        self.task = None
        self.owner._host.Changed("phoneextras")

    async def _open(self, peer, approved=False):
        if self.peer:
            return
        await self.owner._allowed(peer, "view")
        props = await phone._properties(phone._path(peer), phone.DEVICE)
        if self.peer:
            return
        self.name = phone._label(props.get("name", "")) or "Phone"
        self.peer, self.session = peer, uuid4().hex
        self.phase = "asking"
        self.until = monotonic() + 30
        self.contact = monotonic()
        self.retry = None
        if approved or self.owner._load().get(peer, {}).get("always") is True:
            self._begin()
        else:
            token = self.session
            key = await self.owner._host.notice(
                "phoneextras", f"Show this screen on {escape(self.name)}?",
                "It can see and press everything until you stop it.",
                [{"id": "deny", "title": "Not now"}, {"id": "show", "title": "Show it"}],
                tag="phone-view", icon="tiger-phone", timeout=30000)
            if self.session == token:
                self.notice = key

    def _begin(self):
        self.notice = ""
        self.phase = "starting"
        self.until = monotonic() + 60
        self.task = asyncio.create_task(self._run(self.peer, self.session))

    async def _run(self, peer, token):
        screen = Screen()
        try:
            await self.owner._allowed(peer, "view")
            prefs = self.owner._load()[peer]
            remember = prefs.get("always") is True
            restore = await screen.start(remember, prefs.get("restore", ""))
            await self.owner._allowed(peer, "view")
            if self.session != token or screen.closed:
                return
            if remember:
                data = self.owner._load()
                if data.get(peer) == prefs:
                    data[peer]["restore"] = restore
                    self.owner._save(data)
            self.since = datetime.now().strftime("%H:%M")
            self.phase = "active"
            self.screen = screen
            self.shown = self.last_sent = 0
            self.started = self.last_press = monotonic()
            self.owner._host.Changed("phoneextras")
            await asyncio.Future()
        except _ERRORS:
            if self.session == token:
                self.stop()
                await self.owner._host.notice("phoneextras", "Screen sharing stopped",
                                              "Check the selected screen and Plasma permissions.", icon="tiger-phone")
        finally:
            if self.session == token:
                self.stop()
            await screen.close()

    async def local(self, action, args):
        if action in ("visible", "stop") and self.session and self.session == args.get("id"):
            if action == "stop":
                self.stop()
            elif self.phase == "active":
                self.shown = monotonic()
            return True
        if action == "notice":
            if self.notice and args.get("id") == self.notice:
                if args.get("action") == "show" and monotonic() < self.until:
                    self._begin()
                else:
                    self.stop()
                return True
            if self.retry and args.get("id") == self.retry[0]:
                _, peer, expiry = self.retry
                self.retry = None
                if args.get("action") == "again" and monotonic() < expiry:
                    await self._open(peer, approved=True)
                return True
        return False

    def visible(self):
        now = monotonic()
        return (self.phase == "active" and not self.screen.closed and self.shown > 0
                and now - self.shown < 3 and now - self.last_press < 600)

    async def message(self, peer, msg):
        op = msg.get("op")
        if op == "open":
            await self._open(peer)
        if self.peer != peer or op != "open" and msg.get("session") != self.session:
            return {"op": "stopped"}
        if op == "done":
            self.stop()
            return {"op": "stopped"}
        token = self.session
        reply = {"op": "pending", "session": token}
        self.contact = monotonic()
        if op == "open" or not self.visible():
            return reply
        if op == "press":
            x, y = msg.get("x"), msg.get("y")
            if (not self.frame or msg.get("frame") != self.frame or monotonic() - self.last_sent > self.max_age
                    or msg.get("button") not in ("left", "right")
                    or any(type(n) not in (int, float) or not 0 <= n < 1 for n in (x, y))):
                return {**reply, "op": "stale"}
            self.frame = ""
            await self.owner._allowed(peer, "view")
            if not self.visible() or self.session != token:
                return {"op": "stopped"}
            if monotonic() - self.last_sent > self.max_age:
                return {**reply, "op": "stale"}
            await self.screen.click(x, y, msg["button"] == "right")
            self.last_press = monotonic()
            return {**reply, "op": "pressed"}
        if op != "next":
            return reply
        slow = not await self.owner._lan(peer)
        interval = 4 if slow else 1
        if self.session != token or monotonic() - self.last_sent < interval:
            return reply
        picture = await self.screen.picture(slow)
        if not picture or self.session != token or not self.visible():
            return reply
        (w, h), data = picture
        self.last_sent = monotonic()
        self.max_age = 5 if slow else 2
        self.frame = uuid4().hex
        return {**reply, "op": "picture", "frame": self.frame, "width": w, "height": h,
                "seconds": interval, "jpeg": base64.b64encode(data).decode()}

    async def tick(self):
        if not self.peer:
            return
        peer, token = self.peer, self.session
        now = monotonic()
        if self.phase != "active":
            if now >= self.until:
                self.stop()
            return
        if (self.screen.closed or now - self.contact > 20 or now - (self.shown or self.started) > 3
                or now - (self.last_sent or self.started) > 25):
            self.stop()
            return
        if now - self.last_press >= 600:
            self.stop()
            key = await self.owner._host.notice(
                "phoneextras", "Your phone no longer shows the desk", "Nothing was pressed for 10 minutes.",
                [{"id": "again", "title": "Show it again"}], tag="phone-view", icon="tiger-phone", timeout=30000)
            if not self.peer:
                self.retry = (key, peer, monotonic() + 30)
            return
        try:
            await self.owner._allowed(peer, "view")
        except _ERRORS:
            if token == self.session:
                self.stop()
