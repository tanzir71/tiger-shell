"""Open a real KDE portal question on the disposable desktop. Never grant the request."""
import asyncio
from pathlib import Path
import sys

from dbus_fast import Variant
from dbus_fast.aio import MessageBus

sys.path.insert(0, "/src/desk")
from tigershell.portal import DESKTOP, ROOT, Requests, _call
from tigershell.controls import ControlError


async def show(name):
    bus = await MessageBus().connect()
    try:
        # GlobalShortcuts needs an application identity, even outside a sandbox.
        app = "org.example.TigerPortalQuestion"
        entry = Path.home() / ".local/share/applications" / (app + ".desktop")
        entry.parent.mkdir(exist_ok=True, parents=True)
        entry.write_text("[Desktop Entry]\nType=Application\nName=Portal test\nExec=true\n")
        await _call(bus, DESKTOP, ROOT, "org.freedesktop.host.portal.Registry", "Register", "sa{sv}", [app, {}])
        portal = Requests(bus)
        portal.interface = "org.freedesktop.portal." + name
        data = await portal._request("CreateSession", "a{sv}", [], {"session_handle_token": Variant("s", "question")})
        session = data["session_handle"]
        if name == "GlobalShortcuts":
            keys = [["show", {"description": Variant("s", "Show the app"),
                              "preferred_trigger": Variant("s", "LOGO+i")}]]
            await portal._request("BindShortcuts", "oa(sa{sv})sa{sv}", [session, keys, ""], {})
        else:
            if name == "ScreenCast":
                await portal._request("SelectSources", "oa{sv}", [session], {"types": Variant("u", 3)})
            else:
                await portal._request("SelectDevices", "oa{sv}", [session], {"types": Variant("u", 3)})
            await portal._request("Start", "osa{sv}", [session, ""], {})
    except ControlError as error:
        print(error)
    finally:
        bus.disconnect()


if __name__ == "__main__" and Path("/.dockerenv").exists():
    asyncio.run(show(sys.argv[1]))
