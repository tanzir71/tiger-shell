"""Local notices for the isolated Plasma desktop. No transfers, phone, disk or network access."""
import asyncio
import os
import sys

from dbus_fast.aio import MessageBus

sys.path.insert(0, "/src/desk")
from tigershell.service import Desk

ARRIVAL = ("arrivals", "Landed on the stick", "router-update.bin, 18 MB, from Browser", ["Send to phone", "Check it"])
ROUTER = "Cafe Guest has a different router"
WATCH = ("devices", "A new device joined Home lab", "Calls itself pi-lab. First seen 17:12.", ["I know it", "Look closer"])
REPLY = ("phone", "Rafi", "Did the router update go through?", ["Reply"])
CASES = {
    "X11.4": ("phoneextras", "Show this screen on Tanzir’s phone?",
              "It can see and press everything until you stop it.", ["Not now", "Show it"], "tiger-phone"),
    "X11.6": ("phoneextras", "Your phone no longer shows the desk",
              "Nothing was pressed for 10 minutes.", ["Show it again"], "tiger-phone"),
    "X10.6": ("phoneextras", "Home lab is 1.4 GB", "It waits for Wi-Fi, so it doesn’t take hours.",
              ["Send it now", "Wait for Wi-Fi"], "tiger-phone"),
    "R29.9": ("capture", "Picture saved", "In Captures, and copied",
              ["Cover", "Keep in notes", "Open", "Delete"], "tiger-camera"),
    "X8.7": ("capture", "A covered copy is ready", "5 places are gone from it, and its details too.",
             ["Send to phone", "Open", "Keep in notes"], "tiger-shield-check"),
    "X3.6": ("capture", "Picture saved", "In Captures, and copied",
             ["Cover", "Keep in notes", "Open", "Delete"], "tiger-camera"),
    "X3.7": ("notes", "Line 4 looks like a password", "It would be in your notes as plain words.",
             ["Don’t keep", "Cover it", "Keep it"], "tiger-lock-simple"),
    "X5.4": ("devices", "Another device answers as your router", "Home 5G. Same address, other hardware.",
             ["Look closer", "Leave network"], "tiger-network"),
    "X5.5": ("devices", "python3 opened a door", "Port 8000. Other devices on Home 5G may reach it.",
             ["It was me", "Close it"], "tiger-terminal"),
    "X5.6": ("devices", "A new keyboard is waiting", "“USB Keyboard”. It can’t type until you say yes.",
             ["Keep it off", "Let it type"], "tiger-keyboard"),
    "X5.7": ("devices", "A new keyboard", "It is the only one here, so it works. Not yours? Pull it out.",
             ["It is mine"], "tiger-keyboard"),
    "R13.8": ("capture", "42 words copied", "“Firmware 4.2.1, released 9 December. Before you update, save the…”",
              ["Open in Slate"], "tiger-text-aa"),
    "R13.9": ("capture", "No words found", "Choose a smaller part, with the text larger on the screen.",
              ["Try again"], "tiger-text-aa"),
    "R13.10": ("capture", "Nothing was captured", "You pressed Escape.", [], "tiger-camera"),
    "R13.11": ("capture", "The recording stopped", "The stick is full. Check the partial recording in Captures.",
               ["Make room", "Show"], "tiger-warning"),
    "R13.12": ("capture", "Picture saved", "In Captures, and copied", ["Open", "Send to phone"], "tiger-camera"),
    "R5.1": ARRIVAL,
    "R5.2": ("tools", "Map my network finished", "5 devices answered. One is new since Thursday and has no name yet. "
             "It joined at 17:12 and has asked the router for its address 4 times since then.", ["See what changed"]),
    "R5.4": ("networks", ROUTER, "The name matches one you saved, but the router does not. Someone may be copying it.",
             ["Not now", "Compare", "Connect"]),
    "R5.5": ("phone", "Could not send router-manual.pdf", "The phone’s storage is full. Make room on it, then try again.",
             ["Try again"], "tiger-warning"),
    "R5.6": ("networks", ROUTER, "Left alone. The desk will ask again next time.", [], "tiger-check"),
    "R5.7": REPLY,
    "R5.8": REPLY,
    "R5.9": REPLY,
    "R5.10": REPLY,
    "R5.11": ("power", "Battery at 12%", "About 25 minutes left. Plug in or save your work.", [], "tiger-battery-low"),
    "R27.15": ("phone", "Rafi is calling", "On Tanzir’s phone", ["Silence", "Reply with a message"]),
    "R27.16": ("phone", "“Pixel 9” wants to connect", "Check the phone shows 4F2A 91C7.", ["Not mine", "It matches"]),
    "R27.17": ("phone", "Use Tanzir’s phone as a trackpad?", "It can move the pointer and type here.", ["Not now", "Allow"]),
    "R27.18": ("stick", "Kingston, 32 GB", "Plugged in. Nothing on it was opened.", ["Open", "Look, change nothing"], "tiger-usb"),
    "R27.19": ("sound", "Earbuds are connected", "64%. Sound goes there now.", [], "tiger-headphones"),
    "R27.20": ("stick", "The stick is full", "router-manual.pdf was not saved. It needs 18 MB.",
               ["Make room", "Not now"], "tiger-warning")
}


async def transfer(bus):
    name = "org.kde.JobViewServer"

    async def interface(path, suffix):
        info = await bus.introspect(name, path)
        return bus.get_proxy_object(name, path, info).get_interface("org.kde." + suffix)

    server = await interface("/JobViewServer", "JobViewServer")
    path = await server.call_request_view("KDE Connect", "kdeconnect", 1)
    job = await interface(path, "JobViewV2")
    job.on_cancel_requested(lambda: print("stopped", flush=True))
    await job.call_set_info_message("Sending to Tanzir’s phone")
    await job.call_set_description_field(0, "File", "router-manual.pdf")
    await job.call_set_total_amount(1, "files")
    await job.call_set_total_amount(18000000, "bytes")
    await job.call_set_processed_amount(11000000, "bytes")
    await job.call_set_percent(61)
    return job


async def show(which):
    bus = await MessageBus().connect()
    desk = Desk(bus)
    tags = []

    async def send(area, title, detail, labels, icon="", tag=""):
        if not tag:
            tag = str(len(tags) + 1)
        tags.append(tag)
        buttons = [{"id": "inline-reply" if label == "Reply" else str(i), "title": label}
                   for i, label in enumerate(labels)]
        persistent = which in ("X5.4", "X5.6")
        await desk.notice(area, title, detail, buttons, tag=tag, icon=icon,
                          timeout=0 if persistent else 10000, urgent=persistent or which == "R5.11",
                          resident=persistent or which == "R5.4")
        await asyncio.sleep(.14)

    if which == "R5.8":
        await send(*ARRIVAL)
        await send(*CASES["R27.19"])
    if which in ("R5.7", "R5.8"):
        await send(*WATCH)
    job = None
    if which == "R5.3":
        job = await transfer(bus)
        await asyncio.sleep(1)
    elif which in ("R5.21", "R5.22", "R5.23"):
        await send("networks", ROUTER, "The name matches, but the router does not.", ["Not now", "Compare"])
        await send(*ARRIVAL)
    else:
        if which == "R5.6":
            await send(*CASES["R5.4"], tag="1")
        await send(*CASES[which], tag="main" if which != "R5.6" else "1")
    print("ready", flush=True)
    for _ in range(160):
        if os.path.exists("/tmp/end-notices"):
            break
        await asyncio.sleep(.1)
    for tag in tags:
        await desk.dismiss(tag)
    if job:
        await job.call_terminate("")
    await desk.close()
    bus.disconnect()


if __name__ == "__main__" and os.environ.get("TIGER_DISPOSABLE_SESSION") == "1":
    asyncio.run(show(sys.argv[1]))
