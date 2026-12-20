"""Ask the test desktop's real system tray to resolve hardware icon names."""
import asyncio
import os
import sys

from dbus_fast import Message, MessageType
from dbus_fast.aio import MessageBus
from dbus_fast.constants import PropertyAccess
from dbus_fast.service import ServiceInterface, dbus_property

ITEMS = {
    5: ("network-wireless-signal-excellent", "Home 5G"),
    6: ("network-wireless-signal-weak", "Home 5G, weak"),
    7: ("network-wireless-acquiring", "Joining Home 5G…"),
    8: ("network-wireless-80-limited", "Home 5G, no internet"),
    9: ("network-wireless-off", "Wi-Fi is off"),
    10: ("network-wired-activated", "Wired"),
    13: ("bluetooth-active", "Bluetooth is on"),
    15: ("bluetooth-disabled", "Bluetooth is off"),
    16: ("microphone-sensitivity-muted", "Microphone is off"),
    17: ("battery-080", "82%, about 4 hours"),
    18: ("battery-060-charging", "64%, charging"),
    19: ("battery-010", "12%, about 25 minutes"),
    20: ("tiger-ingle", "Ingle"),
    21: ("tiger-vault", "Vault"),
}


class Item(ServiceInterface):
    def __init__(self, number):
        super().__init__("org.kde.StatusNotifierItem")
        self.icon, self.title = ITEMS[number]
        self.application = number in (20, 21)

    @dbus_property(access=PropertyAccess.READ)
    def Id(self) -> "s":
        return self.title if self.application else "tiger-tray-test"

    @dbus_property(access=PropertyAccess.READ)
    def Category(self) -> "s":
        return "ApplicationStatus" if self.application else "Hardware"

    @dbus_property(access=PropertyAccess.READ)
    def Status(self) -> "s":
        return "Passive" if self.application else "Active"

    @dbus_property(access=PropertyAccess.READ)
    def Title(self) -> "s":
        return self.title

    @dbus_property(access=PropertyAccess.READ)
    def IconName(self) -> "s":
        return self.icon if self.application else self.icon + "-symbolic"

    @dbus_property(access=PropertyAccess.READ)
    def ToolTip(self) -> "(sa(iiay)ss)":
        return ["", [], self.title, {"Ingle": "3 new", "Vault": "locked"}.get(self.title, "")]

    @dbus_property(access=PropertyAccess.READ)
    def Menu(self) -> "o":
        return "/NO_DBUSMENU"


async def serve(number):
    bus = await MessageBus().connect()
    bus.export("/StatusNotifierItem", Item(number))
    watcher = "org.kde.StatusNotifierWatcher"
    result = await bus.call(Message(destination=watcher, path="/StatusNotifierWatcher",
                                    interface=watcher, member="RegisterStatusNotifierItem",
                                    signature="s", body=["/StatusNotifierItem"]))
    if result.message_type == MessageType.ERROR:
        sys.exit(result.body)
    await asyncio.sleep(25)


if __name__ == "__main__" and os.environ.get("TIGER_DISPOSABLE_SESSION") == "1":
    asyncio.run(serve(int(sys.argv[1])))
