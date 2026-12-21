"""One Qt process owns the persistent desk windows and their icons."""
import os
import re
import sys

from . import paths


def start(view="main.qml"):
    """Create the application and load every window. Returns the application and engine, or None."""
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QGuiApplication, QIcon, QImage, QPainter, QFontDatabase
    from PySide6.QtQml import QQmlApplicationEngine
    from PySide6.QtQuick import QQuickImageProvider
    from PySide6.QtSvg import QSvgRenderer
    from .bus import DeskBus, StatesBus
    from .states import from_environment
    from .stick_ui import StickStorage

    class Icons(QQuickImageProvider):
        def __init__(self):
            super().__init__(QQuickImageProvider.ImageType.Image)

        def requestImage(self, id, size, requestedSize):
            if re.fullmatch(r"app/[A-Za-z0-9_.-]+", id):
                name = id[4:]
                image = QImage(str(paths.ICONS / "TigerShell/32x32/apps" / (name + ".png")))
                if image.isNull():
                    image = QIcon.fromTheme(name, QIcon.fromTheme("application-x-executable")).pixmap(32).toImage()
                size.setWidth(image.width())
                size.setHeight(image.height())
                return image
            match = re.fullmatch(r"([a-z0-9-]+)/([0-9a-fA-F]{6})", id)
            if not match:
                return QImage()
            file = paths.ICONS / "ui" / (match[1] + ".svg")
            try:
                data = file.read_bytes().replace(b"currentColor", b"#" + match[2].encode())
            except OSError:
                return QImage()
            edge = max(16, min(256, requestedSize.width()))
            image = QImage(edge, edge, QImage.Format.Format_ARGB32_Premultiplied)
            image.fill(0)
            with QPainter(image) as painter:
                QSvgRenderer(data).render(painter)
            size.setWidth(edge)
            size.setHeight(edge)
            return image

    # The Wayland plugin registers the identity while creating the application.
    QGuiApplication.setApplicationName("Tiger Shell")
    QGuiApplication.setDesktopFileName("io.github.tanzir71.tigershell.ui")
    app = QGuiApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    for font in (paths.SHARE / "fonts").glob("*.ttf"):
        QFontDatabase.addApplicationFont(str(font))
    engine = QQmlApplicationEngine()
    states = from_environment()
    bus = StatesBus(states, app) if states else DeskBus(app)
    if not states and view == "main.qml":
        from .cli import BUS
        bus.connection.registerService(BUS + ".UI")
    engine.rootContext().setContextProperty("desk", bus)
    storage = StickStorage(app)
    engine.rootContext().setContextProperty("stickStorage", storage)
    app.aboutToQuit.connect(storage.dismiss)
    icons = Icons()
    engine.addImageProvider("tiger", icons)
    # Python owns these objects. Keep them for as long as the engine exists.
    engine.keep = (bus, storage, icons)
    engine.load(QUrl.fromLocalFile(str(paths.UI / view)))
    return (app, engine) if engine.rootObjects() else None


def main():
    if not os.environ.get("DBUS_SESSION_BUS_ADDRESS") or not os.environ.get("WAYLAND_DISPLAY"):
        print("Tiger Shell windows need a Plasma Wayland session.", file=sys.stderr)
        return 4
    created = start()
    return created[0].exec() if created else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ImportError, OSError) as error:
        sys.exit(f"Check the Tiger Shell window packages and Plasma session: {error}")
