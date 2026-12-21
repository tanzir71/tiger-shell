"""Hold a portal shortcut to dictate. Audio and recognized text stay in memory."""
import asyncio
from contextlib import suppress
import io
import json
from pathlib import Path
import re
import signal
import time
from uuid import uuid4
import wave

from dbus_fast import DBusError, MessageType, Variant

from ..controls import ControlError
from ..portal import DESKTOP, ROOT, Requests, _call, require_unlocked
from ..run import run, session
from . import front, phone

_SHORTCUT = "dictate"
_RATE = 16000
_host = _current = None
_bound = False
_preferred = ""
_DEVICE = re.compile(phone.ROOT + r"/devices/([A-Za-z0-9_]{1,64})")


def bind(host):
    global _host
    _host = host


def _inputs():
    """Read source names and the default from one PipeWire graph, without changing it."""
    result = run(["pw-dump"], timeout=2)
    if not result.ok:
        return []
    try:
        graph = json.loads(result.output)
    except ValueError:
        return []
    default = ""
    sources = []
    for node in graph:
        if node.get("type") == "PipeWire:Interface:Metadata":
            for entry in node.get("metadata", []):
                if entry.get("key") == "default.audio.source" and isinstance(entry.get("value"), dict):
                    default = entry["value"].get("name")
        props = node.get("info", {}).get("props", {})
        serial = str(props.get("object.serial", ""))
        if props.get("media.class") != "Audio/Source" or not serial.isdecimal():
            continue
        name = props.get("node.name", "")
        label = props.get("node.description") or props.get("node.nick") or name or "Microphone"
        wireless = name.startswith("bluez") or props.get("device.api") == "bluez5"
        builtin = name.startswith("alsa_input.pci-") and "headset" not in label.casefold()
        sources.append({"id": serial, "name": "This laptop" if builtin else label[:128],
                        "icon": "headphones" if wireless or "headset" in label.casefold() else "microphone",
                        "node": name})
    return sorted(sources, key=lambda row: row["node"] != default)


async def _phones():
    # State does not start KDE Connect in a private session.
    try:
        async with asyncio.timeout(2):
            devices = (await phone.state())["devices"]
    except (ControlError, TimeoutError, DBusError):
        return []
    return [{"id": "phone:" + row["id"], "name": row["name"], "icon": "device-mobile"}
            for row in devices if row["paired"] and row["reachable"] and row["permissions"].get("microphone")]


def state():
    clip = _current
    if not clip:
        return {"phase": "idle", "bound": _bound}
    return {"phase": clip.phase, "bound": _bound, "id": clip.id, "phone": bool(clip.peer),
            "levels": list(clip.levels), "seconds": clip.frames // _RATE,
            "sources": [s for s in clip.sources if not s["id"].startswith("phone:") or phone.phone_link.enabled()],
            "link": phone.phone_link.enabled(), "source": clip.source, "app": clip.app}


async def act(action, args):
    global _preferred
    clip = _current
    if not clip or args.get("id") != clip.id:
        raise ControlError("That recording has finished.")
    if action == "cancel":
        clip.cancel()
        return {"ok": True, "message": "Discarded"}
    if action == "visible":
        clip.last_seen = time.monotonic()
        clip.visible.set()
        return {"ok": True, "message": "Shown"}
    if action == "hidden" and clip.phase == "returning":
        clip.hidden.set()
        return {"ok": True, "message": "Hidden"}
    if action == "stop" and clip.phase in ("starting", "listening"):
        clip.released.set()
        return {"ok": True, "message": "Stopped"}
    await clip.allowed()
    if clip is not _current or clip.task.cancelling():
        raise ControlError("That recording has finished.")
    if action == "result" and clip.phase in ("written", "changed"):
        return {"ok": True, "words": clip.words}
    if action == "keep" and clip.phase in ("written", "changed"):
        from ..notebook import Entry
        from . import notes
        result = await notes.keep(Entry("SayDraft", clip.words))
        clip.cancel()
        return result
    if action == "copy" and clip.phase == "changed":
        await _host.typing.copy_private(clip.words)
        clip.cancel()
        return {"ok": True, "message": "Copied"}
    if action == "source" and clip.phase in ("listening", "silent", "missing"):
        choice = next((item for item in clip.sources if item["id"] == args.get("source")), None)
        if not choice:
            raise ControlError("Choose an available microphone.")
        if choice["id"].startswith("phone:"):
            await phone.authorized(choice["id"][6:], "microphone")
            if clip is _current and clip.phase in ("listening", "silent", "missing"):
                clip.cancel()
                await _host.notice("speech", "Use the phone", "Record on " + choice["name"] + " and send the words here.")
        else:
            _preferred = choice["id"]
            if clip.phase == "listening":
                if choice["id"] != clip.source:
                    clip.source = choice["id"]
                    clip.switch.set()
            else:
                # A new recording always requires the shortcut.
                clip.cancel()
                await _host.notice("speech", "Microphone changed", "Hold the shortcut to speak into " + choice["name"] + ".")
        return {"ok": True, "message": "Source chosen"}
    if action == "phone" and phone.phone_link.enabled() and clip.phase in ("missing", "silent"):
        clip.cancel()
        _host.ShowWindow("phone")
        return {"ok": True, "message": "Opened Phone"}
    raise ControlError("Use the microphone shortcut to start recording.")


async def _stop(process):
    if process.returncode is None:
        with suppress(ProcessLookupError):
            process.kill()
    await process.communicate()


class Dictation:
    def __init__(self, peer="", sender="", recording=None):
        self.peer = peer
        self.sender = sender
        self.recording = recording
        self.id = uuid4().hex
        self.target = front.state()
        self.app = self.target["bar"]["name"]
        if not self.target["bar"].get("id", "").startswith("io.github.tanzir71.tigershell"):
            self.app = self.app.removesuffix(".desktop").split(".")[-1].capitalize()
        self.sources = []
        self.source = ""
        self.words = ""
        self.switch = asyncio.Event()
        self.phase = "starting"
        self.levels = [0] * 16
        self.frames = 0
        self.last_seen = time.monotonic()
        self.visible = asyncio.Event()
        self.hidden = asyncio.Event()
        self.released = asyncio.Event()
        self.task = asyncio.create_task(self.run())
        self.task.add_done_callback(self.finished)

    def finished(self, task):
        global _current
        self.recording = None
        self.words = ""
        if self is _current:
            _current = None
            _host.Changed("speech")

    def cancel(self):
        if self.phase != "pasting" and not self.task.cancelling():
            self.task.cancel()

    def update(self, phase):
        self.phase = phase
        _host.Changed("speech")

    async def read_audio(self, process, pcm):
        published = self.frames
        limit = 120 * _RATE * 2
        while chunk := await process.stdout.read(4096):
            pcm.extend(chunk[:limit - len(pcm)])
            self.frames = len(pcm) // 2
            if self.frames - published >= 1600:
                samples = memoryview(pcm)[published * 2:self.frames * 2].cast("h")
                self.levels = self.levels[1:] + [min(1.0, max(map(abs, samples)) / 10000)]
                del samples
                published = self.frames
                _host.Changed("speech")
            if len(pcm) == limit:
                self.released.set()
        if not self.released.is_set() and not self.switch.is_set():
            raise ControlError("The microphone stopped. Check the input device in Plasma.", 4)

    async def record_source(self, pcm, deadline):
        self.switch.clear()
        start = len(pcm)
        process = await session(["/usr/bin/pw-record", "--target", self.source,
                                 "--properties", "{ node.dont-reconnect = true }",
                                 "--rate=16000", "--channels=1", "--format=s16", "--raw", "-"])
        reader = asyncio.create_task(self.read_audio(process, pcm))
        release = asyncio.create_task(self.released.wait())
        switch = asyncio.create_task(self.switch.wait())
        try:
            self.update("listening")
            while not release.done() and not switch.done() and not reader.done():
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    self.released.set()
                    break
                await asyncio.wait((reader, release, switch), timeout=min(1, remaining),
                                   return_when=asyncio.FIRST_COMPLETED)
                if time.monotonic() - self.last_seen > 3:
                    raise ControlError("The recording indicator closed. The audio was discarded.", 1)
                await require_unlocked(_host.bus)
            if reader.done():
                await reader
            interrupted = False
            if process.returncode is None:
                with suppress(ProcessLookupError):
                    process.send_signal(signal.SIGINT)
                    interrupted = True
            async with asyncio.timeout(3):
                await reader
                code = await process.wait()
                # pw-record 1.6 exits 1 on SIGINT even after successfully delivering PCM.
                if code != 0 and not (interrupted and code in (1, -signal.SIGINT) and len(pcm) > start):
                    raise ControlError("Check the microphone and try again.", 1)
        finally:
            for task in (reader, release, switch):
                task.cancel()
            await asyncio.gather(reader, release, switch, return_exceptions=True)
            await _stop(process)

    async def record(self):
        pcm = bytearray()
        deadline = time.monotonic() + 120
        while not self.released.is_set():
            await self.record_source(pcm, deadline)
        if self.frames < _RATE // 5:
            return None
        data = io.BytesIO()
        with wave.open(data, "wb") as audio:
            audio.setparams((1, 2, _RATE, 0, "NONE", ""))
            audio.writeframes(pcm)
        return data.getvalue()

    async def recognize(self, audio):
        command = ["/usr/bin/saydraft", "transcribe"]
        if self.peer:
            command.append("--phone")
        process = await session([*command, "-"])
        try:
            words, _ = await asyncio.wait_for(process.communicate(audio), 315 if self.peer else 135)
            if process.returncode:
                if self.peer:
                    raise ControlError("Use a mono Opus clip up to five minutes. Check the local SayDraft model.", 4)
                raise ControlError("Could not read the recording. Check SayDraft and its local model.", 4)
            return words.decode().strip()
        finally:
            if process.returncode is None:
                await _stop(process)

    async def allowed(self):
        if self.peer:
            if not await phone.from_daemon(self.sender):
                raise ControlError("The phone link changed. The recording was discarded.", 4)
            await phone.authorized(self.peer, "microphone")
        await require_unlocked(_host.bus)

    async def result(self, phase):
        await self.allowed()
        self.update(phase)
        await asyncio.sleep(4 if phase == "written" else 15)

    async def write(self):
        self.update("returning")
        await asyncio.wait_for(self.hidden.wait(), 3)
        await self.allowed()
        try:
            await front.return_to(self.target["pid"])
        except ControlError:
            return await self.result("changed")
        current = front.state()
        if any(current.get(key) != self.target.get(key) for key in ("window", "pid", "resourceClass", "title")):
            return await self.result("changed")
        self.phase = "pasting"
        try:
            await _host.typing.send(self.words, expected=self.target.get("window"))
        except ControlError:
            if front.state().get("window") != self.target.get("window"):
                return await self.result("changed")
            raise
        await self.result("written")

    async def run(self):
        problem = ""
        try:
            if not self.target["pid"] or not self.target.get("window") or not self.target["resourceClass"]:
                raise ControlError("Click where you want the words to go first.", 1)
            await self.allowed()
            if self.released.is_set() or self.target != front.state():
                return
            self.update("starting")
            await asyncio.wait_for(self.visible.wait(), 3)
            if self.released.is_set():
                return
            if self.peer:
                # The phone sends a completed Opus file. Never simulate a live stream.
                self.sources = await _phones()
                self.source = "phone:" + self.peer
                audio, self.recording = self.recording, None
            else:
                local, remote = await asyncio.gather(asyncio.to_thread(_inputs), _phones())
                self.sources = local + remote
                if self.released.is_set():
                    return
                if not local:
                    return await self.result("missing")
                self.source = next((row["id"] for row in local if row["id"] == _preferred), local[0]["id"])
                await self.allowed()
                audio = await self.record()
                if not audio:
                    return await self.result("silent")
            self.update("writing")
            await self.allowed()
            self.words = await self.recognize(audio)
            del audio
            if not self.words:
                return await self.result("silent")
            await self.write()
        except TimeoutError:
            problem = "Recording timed out. Try again with a shorter sentence."
        except ControlError as error:
            problem = str(error)
        except (DBusError, OSError, ValueError, wave.Error):
            problem = "Check PipeWire, SayDraft and your desktop permissions."
        if problem:
            self.update("idle")
            await _host.notice("speech", "SayDraft stopped", problem)


class Shortcuts(Requests):
    interface = "org.freedesktop.portal.GlobalShortcuts"
    purpose = "The SayDraft shortcut"
    timeout = 120

    def __init__(self, bus):
        super().__init__(bus)
        self.handle = None
        self.closed = asyncio.Event()

    def pressed(self, handle, name, timestamp, options):
        global _current
        if _bound and handle == self.handle and name == _SHORTCUT:
            if _current and _current.phase in ("written", "changed", "silent", "missing"):
                _current.cancel()
                _current = None
            if _current is None:
                _current = Dictation()

    def released(self, handle, name, timestamp, options):
        if handle == self.handle and name == _SHORTCUT and _current and not _current.peer:
            _current.released.set()

    def end(self, details):
        self.closed.set()
        if _current and not _current.peer:
            _current.cancel()

    def locked(self, active):
        if active and _current:
            _current.cancel()

    def changed(self, handle, shortcuts):
        global _bound
        if handle == self.handle:
            _bound = any(key == _SHORTCUT for key, properties in shortcuts)
            if not _bound and _current and not _current.peer:
                _current.cancel()
            _host.Changed("speech")

    async def listen(self):
        global _bound
        info = await self.bus.introspect(DESKTOP, ROOT)
        if not any(i.name == self.interface for i in info.interfaces):
            raise ControlError("Update the Plasma desktop portal to use speech shortcuts.", 4)
        portal = self.bus.get_proxy_object(DESKTOP, ROOT, info).get_interface(self.interface)
        result = await self._request("CreateSession", "a{sv}", [], {
            "session_handle_token": Variant("s", "speech_" + uuid4().hex)
        })
        self.handle = result["session_handle"]
        session_info = await self.bus.introspect(DESKTOP, self.handle)
        proxy = self.bus.get_proxy_object(DESKTOP, self.handle, session_info)
        current = proxy.get_interface("org.freedesktop.portal.Session")
        current.on_closed(self.end)
        portal.on_activated(self.pressed)
        portal.on_deactivated(self.released)
        portal.on_shortcuts_changed(self.changed)
        try:
            binding = [_SHORTCUT, {"description": Variant("s", "Hold to speak in Bangla or English"),
                                   "preferred_trigger": Variant("s", "LOGO+h")}]
            result = await self._request("BindShortcuts", "oa(sa{sv})sa{sv}",
                                         [self.handle, [binding], ""], {})
            self.changed(self.handle, result.get("shortcuts", []))
            if not _bound:
                raise ControlError("Choose a SayDraft key in Plasma’s shortcut settings.", 3)
            await self.closed.wait()
        finally:
            _bound = False
            portal.off_activated(self.pressed)
            portal.off_deactivated(self.released)
            portal.off_shortcuts_changed(self.changed)
            current.off_closed(self.end)


async def _lock_screen(bus):
    name = "org.freedesktop.ScreenSaver"
    for path in ("/ScreenSaver", "/org/freedesktop/ScreenSaver"):
        try:
            info = await bus.introspect(name, path)
            if any(i.name == name for i in info.interfaces):
                return bus.get_proxy_object(name, path, info).get_interface(name)
        except DBusError:
            continue
    raise ControlError("Sign in to Plasma to use SayDraft.", 4)


def _recording(message):
    global _current
    if (_current or message.message_type != MessageType.SIGNAL or message.member != "Recording"
            or message.interface != phone.DEVICE + ".tigervoice" or message.signature != "ay"
            or message.destination not in (_host.bus.unique_name, "io.github.tanzir71.TigerShell")):
        return
    match = _DEVICE.fullmatch(message.path or "")
    data = message.body[0]
    if (match and isinstance(data, (bytes, bytearray)) and 0 < len(data) <= 16 * 1024 * 1024
            and data.startswith(b"OggS")):
        _current = Dictation(match[1], message.sender, data)


def revoke(key):
    if _current and _current.peer == key:
        _current.cancel()


async def watch():
    if not Path("/usr/bin/saydraft").is_file():
        return
    shortcuts = Shortcuts(_host.bus)
    lock = None
    try:
        lock = await _lock_screen(_host.bus)
        lock.on_active_changed(shortcuts.locked)
        _host.bus.add_message_handler(_recording)
        try:
            if Path("/usr/bin/pw-record").is_file():
                await shortcuts.listen()
        except (ControlError, DBusError, OSError, TimeoutError, KeyError):
            await _host.notice("speech", "Speech shortcut unavailable",
                               "Check the Plasma shortcut for SayDraft, then sign in again.")
        await asyncio.Future()
    except (ControlError, DBusError, OSError, TimeoutError, KeyError):
        await _host.notice("speech", "Dictation unavailable", "Check the Plasma screen lock and sign in again.")
    finally:
        if lock:
            _host.bus.remove_message_handler(_recording)
            lock.off_active_changed(shortcuts.locked)
        if _current:
            clip = _current
            clip.cancel()
            await asyncio.gather(clip.task, return_exceptions=True)
        if shortcuts.handle and not shortcuts.closed.is_set():
            with suppress(DBusError, ControlError, OSError, TimeoutError):
                await _call(_host.bus, DESKTOP, shortcuts.handle, "org.freedesktop.portal.Session", "Close")
