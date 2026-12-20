"""Minimal local MPRIS player for the isolated Plasma session. No media or network."""
import asyncio
import os

from dbus_fast import Variant
from dbus_fast.aio import MessageBus
from dbus_fast.constants import PropertyAccess
from dbus_fast.service import ServiceInterface, dbus_property, method

NAME = "org.mpris.MediaPlayer2"
READ = PropertyAccess.READ


class App(ServiceInterface):
    def __init__(self):
        super().__init__(NAME)

    @dbus_property(access=READ)
    def Identity(self) -> "s":
        return "Firefox"

    @dbus_property(access=READ)
    def DesktopEntry(self) -> "s":
        return "firefox-esr"


class Player(ServiceInterface):
    def __init__(self):
        super().__init__(NAME + ".Player")
        self.mode = "Paused"

    @dbus_property(access=READ)
    def PlaybackStatus(self) -> "s":
        return self.mode

    @dbus_property(access=READ)
    def Metadata(self) -> "a{sv}":
        return {"xesam:title": Variant("s", "Maker’s setup video"),
                "mpris:trackid": Variant("o", "/sample/one"), "mpris:length": Variant("x", 60000000)}

    @dbus_property(access=READ)
    def CanControl(self) -> "b":
        return True

    @dbus_property(access=READ)
    def CanPlay(self) -> "b":
        return True

    @dbus_property(access=READ)
    def CanPause(self) -> "b":
        return True

    @dbus_property(access=READ)
    def CanGoNext(self) -> "b":
        return True

    @dbus_property(access=READ)
    def CanGoPrevious(self) -> "b":
        return True

    @method()
    def PlayPause(self):
        self.mode = "Playing" if self.mode == "Paused" else "Paused"
        self.emit_properties_changed({"PlaybackStatus": self.mode})
        print(self.mode, flush=True)

    @method()
    def Next(self):
        self.mode = "Stopped"
        self.emit_properties_changed({"PlaybackStatus": self.mode})
        print(self.mode, flush=True)

    @method()
    def Previous(self):
        print("Previous", flush=True)


async def serve():
    bus = await MessageBus().connect()
    bus.export("/org/mpris/MediaPlayer2", App())
    bus.export("/org/mpris/MediaPlayer2", Player())
    await bus.request_name(NAME + ".test")
    await asyncio.sleep(45)


if __name__ == "__main__" and os.environ.get("TIGER_DISPOSABLE_SESSION") == "1":
    asyncio.run(serve())
