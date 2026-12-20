"""A temporary BlueZ agent for one device chosen in the Bluetooth popup."""
import asyncio
import re
from uuid import uuid4

from dbus_fast import BusType, Message, MessageType
from dbus_fast.aio import MessageBus

from ..connections import BLUEZ, DEVICE
from ..controls import ControlError
from ..portal import _call, require_unlocked

_AGENT = "/io/github/tanzir71/TigerShell/Pairing"
_INTERFACE = BLUEZ + ".Agent1"
_MANAGER = BLUEZ + ".AgentManager1"
_DBUS = "org.freedesktop.DBus"
_host = _current = None


def bind(host):
    global _host
    _host = host


def state():
    # Never broadcast a pairing code. The initiating popup uses its own ticket.
    return {"busy": bool(_current and not _current.done)}


def _reject(message):
    return Message.new_error(message, "org.bluez.Error.Rejected", "Pairing was not accepted.")


async def _check_session():
    try:
        await require_unlocked(_host.bus)
    except (TimeoutError, OSError, EOFError) as exc:
        raise ControlError("Could not check the screen lock. Sign in to Plasma.") from exc


class Pairing:
    def __init__(self, device):
        self.device = device
        self.ticket = uuid4().hex
        self.mode = "waiting"
        self.code = ""
        self.problem = ""
        self.pending = self.owner = self.bus = self.task = None
        self.done = False

    def receive(self, message):
        if (message.message_type != MessageType.METHOD_CALL or message.path != _AGENT
                or message.interface != _INTERFACE):
            return None
        if message.sender != self.owner or self.done:
            return _reject(message)
        if message.member in ("Release", "Cancel"):
            self.pending = None
            self.mode, self.code = "waiting", ""
            return Message.new_method_return(message)
        if not message.body or message.body[0] != self.device or self.pending:
            return _reject(message)
        if ((message.member == "DisplayPasskey" and message.signature == "ouq")
                or (message.member == "RequestConfirmation" and message.signature == "ou")):
            number = message.body[1]
            if number > 999999:
                return _reject(message)
            self.code = f"{number:06d}"
            if message.member == "RequestConfirmation":
                self.mode, self.pending = "confirm", message
                return True  # Reply only after an explicit choice in the popup.
            self.mode = "display"
        elif message.member == "DisplayPinCode" and message.signature == "os":
            if not re.fullmatch(r"[0-9]{1,16}", message.body[1]):
                return _reject(message)
            self.mode, self.code = "display", message.body[1]
        elif message.member == "RequestAuthorization" and message.signature == "o":
            self.mode, self.pending = "approve", message
            return True
        else:
            return _reject(message)
        return Message.new_method_return(message)

    def answer(self, accept):
        if not self.pending:
            raise ControlError("That Bluetooth question has ended.")
        reply = Message.new_method_return(self.pending) if accept else _reject(self.pending)
        self.bus.send(reply)
        self.pending = None
        self.mode, self.code = "waiting", ""

    def finished(self, task):
        # The popup can close before asyncio first enters run() and its finally block.
        if task.cancelled() or task.exception():
            self.problem = "Pairing stopped."
        self.mode, self.code, self.pending = "done", "", None
        self.done = True

    async def run(self):
        registered = False
        try:
            self.bus = await MessageBus(bus_type=BusType.SYSTEM).connect()
            self.owner, = await _call(self.bus, _DBUS, "/org/freedesktop/DBus", _DBUS,
                                      "GetNameOwner", "s", [BLUEZ])
            self.bus.add_message_handler(self.receive)
            # Register only for requests on this connection. KDE remains the default agent.
            await _call(self.bus, self.owner, "/org/bluez", _MANAGER, "RegisterAgent", "os",
                        [_AGENT, "DisplayYesNo"])
            registered = True
            reply = await asyncio.wait_for(self.bus.call(Message(destination=self.owner, path=self.device,
                                                              interface=DEVICE, member="Pair")), 90)
            if reply.message_type == MessageType.ERROR:
                raise ControlError("Could not pair.")
            self.code = ""
            try:
                await _call(self.bus, self.owner, self.device, DEVICE, "Connect")
            except (ControlError, OSError, EOFError):
                self.problem = "Paired. Choose the device again to connect."
        except (asyncio.CancelledError, TimeoutError):
            self.problem = "Pairing stopped."
            if registered:
                try:
                    await _call(self.bus, self.owner, self.device, DEVICE, "CancelPairing")
                except (ControlError, OSError, EOFError):
                    pass
        except (ControlError, OSError, EOFError):
            self.problem = "Could not pair. Check that the device is nearby and ready to add."
        finally:
            self.mode, self.code, self.pending = "done", "", None
            if self.bus:
                if registered:
                    try:
                        await _call(self.bus, self.owner, "/org/bluez", _MANAGER, "UnregisterAgent", "o", [_AGENT])
                    except (ControlError, OSError, EOFError):
                        pass
                self.bus.disconnect()
            self.done = True


async def act(action, args):
    global _current
    if action == "begin" and set(args) == {"device"}:
        path = args["device"]
        if not isinstance(path, str) or not re.fullmatch(r"/org/bluez/hci[0-9]+/dev_[0-9A-F]{2}(?:_[0-9A-F]{2}){5}", path):
            raise ControlError("Choose a nearby Bluetooth device.")
        await _check_session()
        if state()["busy"]:
            raise ControlError("Finish adding the other device first.")
        _current = Pairing(path)
        _current.task = asyncio.create_task(_current.run())
        _current.task.add_done_callback(_current.finished)
        return {"ok": True, "ticket": _current.ticket}
    pair = _current
    if not pair or args.get("ticket") != pair.ticket:
        raise ControlError("Choose the device again.")
    if action == "check":
        return {"ok": True, "mode": pair.mode, "code": pair.code, "message": pair.problem}
    if action == "cancel":
        if not pair.done and not pair.task.cancelling():
            pair.task.cancel()
    elif action == "confirm" and type(args.get("accept")) is bool:
        pending = pair.pending
        await _check_session()
        if pending is None or pending is not pair.pending:
            raise ControlError("That Bluetooth question has changed.")
        pair.answer(args["accept"])
    else:
        raise ControlError("Choose a Bluetooth action.")
    return {"ok": True}


async def watch():
    try:
        await asyncio.Future()
    finally:
        if _current and not _current.done:
            _current.task.cancel()
            await asyncio.gather(_current.task, return_exceptions=True)
