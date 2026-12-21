"""Tiger Shell's session-only D-Bus interface and notification bridge."""
import asyncio
import json
import logging
from uuid import uuid4

from dbus_fast import DBusError, Message, MessageFlag, MessageType, Variant
from dbus_fast.service import ServiceInterface, method, signal

from .areas import Areas
from .cli import BUS, INTERFACE, OBJECT, WINDOWS, Request, describe, encode, local, parse
from .controls import ControlError, Controls
from .run import Result
from .states import from_environment, merge
from .typing import Typing

log = logging.getLogger(__name__)
_ERRORS = {1: "Failed", 2: "Usage", 3: "Admin", 4: "Unavailable"}
_NOTIFICATIONS = "org.freedesktop.Notifications"
_DBUS = "org.freedesktop.DBus"
_UI = BUS + ".UI"
_CALLERS = {
    "front": (("org.kde.KWin",), "Only the window manager reports the window in front."),
    "speech": ((_UI,), "Use the SayDraft indicator."),
    "cover": ((_UI,), "Use Cover before you share."),
    "notice": ((_UI, _NOTIFICATIONS), "Use the buttons on the notification."),
}


def _caller(area, action):
    if (area, action) == ("phoneextras", "stop"):
        return (_UI, "org.kde.plasmashell"), "Use Stop on the desk."
    if area == "phoneextras" and action != "share":
        return (_UI,), "Use Phone settings on the desk."
    if area == "recipes" and action in ("markSite", "choices", "run", "poll", "stop", "copyResult", "keep"):
        return (_UI,), "Use the recipe card in Toolbox."
    if area == "notes":
        allowed = {"keep": ("org.kde.KWin",), "open": ("org.kde.KWin", "org.kde.plasmashell", _UI),
                   "read": (_UI,), "undo": ("org.kde.plasmashell",), "choose": ("org.kde.plasmashell",),
                   "menu": ("org.kde.plasmashell",), "review": ("org.kde.plasmashell",)}
        return allowed.get(action, ()), "Use Keep in the island or press Super N."
    if area == "devices" and action in ("alarm", "decide", "review"):
        return (_UI,), "Use the alarm controls in Watch."
    if (area, action) == ("clips", "shelf"):
        return ("org.kde.plasmashell",), "Use the Shelf in the bar."
    return _CALLERS.get(area)


def _error(error):
    return DBusError(f"{BUS}.Error.{_ERRORS.get(error.code, 'Failed')}", str(error))


class Desk(ServiceInterface):
    def __init__(self, bus):
        super().__init__(INTERFACE)
        self.bus = bus
        self.loop = asyncio.get_running_loop()
        self.areas = Areas(self)
        self.controls = Controls(self._internal)
        self.control_lock = asyncio.Lock()
        self.typing = Typing(bus)
        self.notifications = None
        self.notice_actions = {}
        self.notification_ids = {}
        self.notice_tags = {}
        self.notice_lock = asyncio.Lock()
        self.pending = set()
        self.states = from_environment()
        if self.states:
            log.warning("Answering from %s where it has an answer (TIGER_STATES, tests only)", self.states.place)
        bus.add_message_handler(self._caller_gate)

    def _caller_gate(self, message):
        """dbus-fast exposes the unique sender here, before method dispatch."""
        if (message.message_type != MessageType.METHOD_CALL or message.path != OBJECT
                or message.interface != INTERFACE or message.member != "Act"
                or message.signature != "sss" or not _caller(*message.body[:2])):
            return None
        task = self.loop.create_task(self._checked_act(message))
        self.pending.add(task)
        task.add_done_callback(self.pending.discard)
        return True

    async def _checked_act(self, message):
        names, refusal = _caller(*message.body[:2])
        try:
            # Resolve each time. A process can give up a name and stay connected.
            for name in names:
                owner = await self.bus.call(Message(destination=_DBUS, path="/org/freedesktop/DBus",
                                                    interface=_DBUS, member="GetNameOwner",
                                                    signature="s", body=[name]))
                if (message.sender and owner.message_type == MessageType.METHOD_RETURN
                        and owner.body == [message.sender]):
                    break
            else:
                raise _error(ControlError(refusal, 1))
            reply = Message.new_method_return(message, "s", [await self._reply("Act", *message.body)])
        except DBusError as error:
            reply = error._as_message(message)
        except Exception:
            log.exception("Could not check the caller")
            reply = Message.new_error(message, BUS + ".Error.Failed", refusal)
        self.bus.send(reply)

    async def close(self):
        self.bus.remove_message_handler(self._caller_gate)
        await self.typing.close()
        await self.areas.close()
        for task in self.pending:
            task.cancel()
        await asyncio.gather(*self.pending, return_exceptions=True)
        self._forget_notifications()

    def _internal(self, words):
        """Called only by a control worker. Route desk commands back to this loop."""
        request = parse([word for word in words if word != "--json"])
        if request.method in ("List", "Get", "Set", "Undo", "Why"):
            raise ControlError("A control cannot call another control.", 1)
        future = asyncio.run_coroutine_threadsafe(self.dispatch(request), self.loop)
        try:
            long_action = request.method == "Act" and request.args[0] in ("look", "practice")
            data = future.result(timeout=230 if long_action else 20)
        except TimeoutError as error:
            future.cancel()
            raise ControlError("The desktop did not answer in time.", 1) from error
        if isinstance(data, dict) and data.get("ok") is False:
            return Result(data.get("code", 1), "", data["message"])
        text = encode(data) if "--json" in words else describe(request, data)
        return Result(0, text, "Done")

    async def pictured(self, request):
        """(found, answer) from the TIGER_STATES file. Act("states", "use", {"id"}) chooses its entry."""
        args = request.args
        if request.method == "Act" and args[0] == "states":
            try:
                picture = json.loads(args[2]).get("id", "") if args[1] == "use" else ""
                areas = self.states.use(str(picture))
            except (AttributeError, KeyError, OSError, ValueError) as error:
                raise ControlError(f"Choose a state in the file: {error}") from error
            for area in areas:
                self.Changed(area)
            return True, {"ok": True, "message": f"Showing {picture}"}
        found, answer = self.states.lookup(request.method, args)
        if not found:
            return False, None
        if answer is None:
            await asyncio.Future()
        area = self.states.local(request.method, args, answer)
        if not area:
            return True, answer
        own = await (self.areas.call(area) if request.method == "State" else
                     self.areas.call(area, args[1], json.loads(args[2])))
        return True, merge(own, answer.get("change", {}))

    async def dispatch(self, request):
        args = request.args
        if self.states is not None:
            found, answer = await self.pictured(request)
            if found:
                return answer
        match request.method:
            case "Set" if args[0] in ("power.sleep", "power.off", "power.logout"):
                if args[1]:
                    raise ControlError("A power action takes no value.")
                action = {"power.off": "eject", "power.sleep": "sleep", "power.logout": "logout"}[args[0]]
                return await self.areas.call("leave", action, {})
            case "List" | "Get" | "Set" | "Undo" | "Why":
                async with self.control_lock:
                    data = await asyncio.to_thread(local, request, self.controls)
                if request.method == "Undo" and data.get("loadout"):
                    from .areas.loadout import changed
                    changed(self)
                    self.Changed("loadout")
                elif request.method in ("Set", "Undo"):
                    self.Changed("controls")
                return data
            case "State":
                if args[0] == "controls":
                    return self.controls.list()
                return await self.areas.call(args[0])
            case "Act":
                area, action, raw = args
                try:
                    params = json.loads(raw)
                except ValueError as error:
                    raise ControlError("Supply valid JSON for the action.") from error
                if not isinstance(params, dict):
                    raise ControlError("Supply an object for the action.")
                return await self.act(area, action, params)
            case "Find":
                return await self.areas.call("find", "search", {"query": args[0]})
            case "Open":
                return await self.areas.call("find", "open", {"id": args[0], "action": args[1]})
            case "Put":
                from .terminal import put
                front = await self.areas.call("front") if "front" in self.areas.modules else {}
                return await asyncio.to_thread(put, args[0], front.get("pid", 0), recipe=args[1:] == ("recipe",))
            case "Type":
                return await self.typing.send(args[0], args[1])
            case "Toggle":
                window = args[0]
                if window not in WINDOWS:
                    raise ControlError("Unknown window. Use desk ui toggle and a window name.")
                from .paths import UI, PLASMA
                widget = {"control": "control", "clips": "island"}.get(window)
                target = (PLASMA / "plasmoids" / widget / "metadata.json" if widget
                          else UI / (window.split(".")[0].title() + ".qml"))
                if not target.is_file():
                    raise ControlError(f"This comes with M{WINDOWS[window]}.", 4)
                self.ShowWindow(window)
                return {"ok": True, "message": "Done"}
            case _:
                raise ControlError("Unknown desktop request.")

    async def act(self, area, action, params):
        if area == "notice":
            choice = params.get("action")
            record = self.notice_actions.get(action)
            if not record or not isinstance(choice, str) or choice not in record[1]:
                raise ControlError("That notification action is no longer available.")
            self._discard(action)
            return await self.areas.call(record[0], "notice", {"id": action, "action": choice})
        if action == "notice":
            # The area callback is internal. Only the single-use path above may invoke it.
            raise ControlError("Use the buttons on the notification.", 1)
        return await self.areas.call(area, action, params)

    async def _reply(self, member, *args):
        try:
            return encode(await self.dispatch(Request(member, args, 2)))
        except ControlError as error:
            raise _error(error) from error
        except Exception as error:
            log.exception("Failed to answer %s", member)
            raise DBusError(f"{BUS}.Error.Failed", "The request failed. Check the desktop service log.") from error

    @method()
    async def List(self, words: "s") -> "s":
        return await self._reply("List", words)

    @method()
    async def Get(self, id: "s") -> "s":
        return await self._reply("Get", id)

    @method()
    async def Set(self, id: "s", value: "s") -> "s":
        return await self._reply("Set", id, value)

    @method()
    async def Undo(self) -> "s":
        return await self._reply("Undo")

    @method()
    async def Why(self, id: "s") -> "s":
        return await self._reply("Why", id)

    @method()
    async def Find(self, query: "s") -> "s":
        return await self._reply("Find", query)

    @method()
    async def Open(self, id: "s", action: "s") -> "s":
        return await self._reply("Open", id, action)

    @method()
    async def Put(self, line: "s") -> "s":
        return await self._reply("Put", line)

    @method()
    async def Type(self, text: "s", terminal: "b") -> "s":
        return await self._reply("Type", text, terminal)

    @method()
    async def State(self, area: "s") -> "s":
        return await self._reply("State", area)

    @method()
    async def Act(self, area: "s", action: "s", args: "s") -> "s":
        if rule := _caller(area, action):  # Never fall through if a call missed the sender check.
            raise _error(ControlError(rule[1], 1))
        return await self._reply("Act", area, action, args)

    @method()
    async def Toggle(self, window: "s"):
        await self._reply("Toggle", window)

    @signal()
    def Changed(self, area) -> "s":
        return area

    @signal()
    def Notice(self, payload) -> "s":
        # Keep the public signal in introspection. Calling the decorator would broadcast.
        raise RuntimeError("Notice requires a destination")

    @signal()
    def ShowWindow(self, window) -> "s":
        return window

    def _discard(self, key):
        record = self.notice_actions.pop(key, None)
        if record and record[0] == "devices":
            self.Changed("setup")
        for number, owner in list(self.notification_ids.items()):
            if owner == key:
                del self.notification_ids[number]

    def _closed(self, number, reason):
        for tag, current in list(self.notice_tags.items()):
            if current == number:
                del self.notice_tags[tag]
        key = self.notification_ids.pop(number, None)
        if key:
            self._discard(key)

    def _clicked(self, number, action):
        key = self.notification_ids.get(number)
        if not key or action not in self.notice_actions[key][1]:
            return
        # A close signal often follows the click in the same event-loop turn.
        self.notification_ids.pop(number)
        task = self.loop.create_task(self._respond(key, action))
        self.pending.add(task)
        task.add_done_callback(self.pending.discard)

    async def _respond(self, key, action):
        try:
            await self.act("notice", key, {"action": action})
        except ControlError as error:
            log.warning("Notification action failed: %s", error)

    def _forget_notifications(self):
        self.notice_tags.clear()
        self.notification_ids.clear()
        if self.notifications:
            self.notifications.off_action_invoked(self._clicked)
            self.notifications.off_notification_closed(self._closed)
            self.notifications = None

    async def dismiss(self, tag):
        async with self.notice_lock:
            number = self.notice_tags.get(tag)
            if number is None:
                return
            self._closed(number, 3)
            try:
                await asyncio.wait_for(self.notifications.call_close_notification(number), 3)
            except (DBusError, OSError, EOFError):
                self._forget_notifications()

    async def notice(self, area, title, text, actions=(), *, tag="", icon="", timeout=6000,
                     urgent=False, resident=False):
        """Replace a tagged event in Plasma, issuing a fresh single-use action id each time."""
        async with self.notice_lock:
            return await self._notify(area, title, text, actions, tag, icon, timeout, urgent, resident)

    async def _notify(self, area, title, text, actions, tag, icon, timeout, urgent, resident):
        key = uuid4().hex
        previous = self.notice_tags.get(tag, 0)
        if previous in self.notification_ids:
            self._discard(self.notification_ids[previous])
        icon = icon or {"arrivals": "org.kde.dolphin", "devices": "tiger-watch", "phone": "tiger-phone",
                        "networks": "tiger-warning", "tools": "tiger-toolbox",
                        "speech": "tiger-saydraft"}.get(area, "tiger-shell")
        buttons = [{"id": a["id"], "title": a["title"]} for a in actions]
        if buttons:
            while len(self.notice_actions) >= 128:
                self._discard(next(iter(self.notice_actions)))
            self.notice_actions[key] = (area, {button["id"] for button in buttons})
            if area == "devices":
                # The dock reads the badge from State("setup"), without receiving the notice.
                self.Changed("setup")
        # Recognized words and screenshot URLs belong only in Plasma's notification.
        payload = encode(dict(id=key, area=area, title=title, text="" if area == "capture" else text, actions=buttons))
        self.bus.send(Message(message_type=MessageType.SIGNAL, destination=_UI, path=OBJECT,
                              interface=INTERFACE, member="Notice", signature="s", body=[payload],
                              flags=MessageFlag.NO_AUTOSTART))
        try:
            async with asyncio.timeout(5):
                if self.notifications is None:
                    path = "/org/freedesktop/Notifications"
                    info = await self.bus.introspect(_NOTIFICATIONS, path)
                    if self.notifications is None:
                        proxy = self.bus.get_proxy_object(_NOTIFICATIONS, path, info)
                        self.notifications = proxy.get_interface(_NOTIFICATIONS)
                        self.notifications.on_action_invoked(self._clicked)
                        self.notifications.on_notification_closed(self._closed)
                flat = [field for button in buttons for field in (button["id"], button["title"])]
                hints = {"urgency": Variant("y", 2 if urgent else 1), "resident": Variant("b", resident)}
                number = await self.notifications.call_notify("Tiger Shell", previous, icon, title, text,
                                                               flat, hints, timeout)
                if tag:
                    while len(self.notice_tags) >= 128 and tag not in self.notice_tags:
                        self.notice_tags.pop(next(iter(self.notice_tags)))
                    self.notice_tags[tag] = number
                if key in self.notice_actions:
                    self.notification_ids[number] = key
        except Exception:
            self._forget_notifications()
            log.warning("Plasma notifications are unavailable", exc_info=True)
        return key
