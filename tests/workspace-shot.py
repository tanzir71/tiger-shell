"""Save the test session's screen as PNG. Used by tests/type-qa.sh inside the session tests/desk-shots.sh starts.

With PLASMA_SHOTS set, that session draws KWin into an X display (:99) and the picture is read from its root
window. Otherwise it asks KWin's screenshot interface, which the virtual screen may refuse.

    python3 -Es tests/workspace-shot.py OUTPUT.png
"""
import asyncio
import os
from pathlib import Path
import sys

from dbus_fast import Message, MessageType, Variant
from dbus_fast.aio import MessageBus


def from_x(target):
    os.environ.update(DISPLAY=":99", QT_QPA_PLATFORM="xcb")
    from PySide6.QtGui import QGuiApplication
    app = QGuiApplication(sys.argv[:1])
    image = app.primaryScreen().grabWindow(0)
    if not image.save(target):
        sys.exit("Could not save " + target)
    print(f"Saved {target} {image.width()}x{image.height()}")


async def from_kwin(target):
    from PySide6.QtGui import QImage
    bus = await MessageBus(negotiate_unix_fd=True).connect()
    read, write = os.pipe()
    options = {"include-cursor": Variant("b", False)}
    reply = await bus.call(Message(
        destination="org.kde.KWin", path="/org/kde/KWin/ScreenShot2", interface="org.kde.KWin.ScreenShot2",
        member="CaptureWorkspace", signature="a{sv}h", body=[options, 0], unix_fds=[write]))
    os.close(write)
    if reply.message_type == MessageType.ERROR:
        sys.exit(f"Screenshot refused: {reply.error_name} {reply.body}")
    info = {key: value.value for key, value in reply.body[0].items()}
    data = bytearray()
    loop = asyncio.get_running_loop()
    while chunk := await loop.run_in_executor(None, os.read, read, 1 << 20):
        data.extend(chunk)
    image = QImage(bytes(data), info["width"], info["height"], info["stride"], QImage.Format(info["format"]))
    image.copy().save(target)
    print(f"Saved {target} {info['width']}x{info['height']}")
    bus.disconnect()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    if Path("/tmp/.X11-unix/X99").exists():
        from_x(sys.argv[1])
    else:
        asyncio.run(from_kwin(sys.argv[1]))
