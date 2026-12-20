"""Asynchronous Qt bridge to the desk on the session bus."""
import json

from PySide6.QtCore import QObject, Property, Signal, Slot, SLOT, QTimer
from PySide6.QtDBus import QDBusConnection, QDBusMessage, QDBusPendingCallWatcher
from PySide6.QtGui import QGuiApplication

from . import paths, settings
from .cli import BUS, INTERFACE, OBJECT


class DeskBus(QObject):
    changed = Signal(str)
    showWindow = Signal(str)
    notice = Signal("QVariantMap")
    reply = Signal(int, "QVariant")
    appearanceChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.connection = QDBusConnection.sessionBus()
        self.sequence = 0
        self.pending = {}
        self._default = json.loads((paths.THEMES / "out/monsoon/theme.json").read_text(encoding="utf-8"))
        self._appearance = {}
        self._reload()
        for signal, slot in (("Changed", "_changed"), ("Notice", "_notice"), ("ShowWindow", "_show")):
            args = (BUS, OBJECT, INTERFACE, signal, self)
            signature = SLOT(f"{slot}(QString)")
            try:
                connected = self.connection.connect(*args, signature)
            except TypeError:
                connected = self.connection.connect(*args, signature.encode())
            if not connected:
                raise OSError(f"Could not subscribe to {signal}. Check the Plasma session bus.")

    @Property("QVariantMap", notify=appearanceChanged)
    def appearance(self):
        return self._appearance

    def _reload(self):
        colours, scale = self._default, 100
        try:
            scale = settings.read().get("look", {}).get("textSize", 100)
            data = json.loads((paths.CONFIG / "theme.json").read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.keys() == self._default.keys():
                colours = data
        except (OSError, ValueError, AttributeError):
            pass
        self._appearance = {**colours, "scale": scale / 100 if scale in (100, 110, 125, 150) else 1}
        self.appearanceChanged.emit()

    @Slot(str)
    def _changed(self, area):
        if area == "look":
            self._reload()
        self.changed.emit(area)

    @Slot(str)
    def _show(self, window):
        self.showWindow.emit(window)

    @Slot(str)
    def _notice(self, payload):
        try:
            data = json.loads(payload)
            if isinstance(data, dict) and {"id", "title", "text", "actions"} <= data.keys():
                self.notice.emit(data)
        except ValueError:
            pass

    @Slot(str)
    def copy(self, text):
        QGuiApplication.clipboard().setText(text)

    @Slot(result=str)
    def firstLogin(self):
        """Wait for the initial layout and theme, then claim the welcome screen once per home."""
        marker = paths.STATE / "welcome-shown"
        if marker.exists():
            return "seen"
        if (paths.CONFIG.parent / "autostart/io.github.tanzir71.tigershell.desktop").is_file():
            return "pending"
        try:
            marker.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            marker.touch(mode=0o600, exist_ok=False)
        except OSError:
            return "seen"
        return "show"

    @Slot(str, "QVariantList", result=int)
    def request(self, method, args):
        """An integer ticket keeps replies separate when several windows update together."""
        self.sequence += 1
        ticket = self.sequence
        msg = QDBusMessage.createMethodCall(BUS, OBJECT, INTERFACE, method)
        msg.setArguments(args)
        call = self.connection.asyncCall(msg, 240000 if method in ("Set", "Undo", "Act") else 30000)
        watcher = QDBusPendingCallWatcher(call, self)
        self.pending[ticket] = watcher
        watcher.finished.connect(lambda *_: self._finish(ticket))
        if watcher.isFinished():
            QTimer.singleShot(0, lambda: self._finish(ticket))
        return ticket

    def _finish(self, ticket):
        watcher = self.pending.pop(ticket, None)
        if watcher is None:
            return
        response = watcher.reply()
        watcher.deleteLater()
        if response.type() == QDBusMessage.MessageType.ErrorMessage:
            data = {"ok": False, "message": response.errorMessage() or "The desk service is unavailable."}
        elif not response.arguments():
            data = {"ok": True, "message": "Done"}
        else:
            try:
                data = json.loads(response.arguments()[0])
            except (TypeError, ValueError):
                data = {"ok": False, "message": "The desk returned an unreadable answer."}
        self.reply.emit(ticket, data)


class StatesBus(DeskBus):
    """For tests (TIGER_STATES): answers from a file of pictured states, never from the bus."""

    def __init__(self, states, parent=None):
        QObject.__init__(self, parent)
        self.states = states
        self.sequence = 0
        self.pending = {}
        self._default = json.loads((paths.THEMES / "out/monsoon/theme.json").read_text(encoding="utf-8"))
        self._appearance = {}
        self._look()

    def _look(self):
        entry = self.states.entry()
        colours = json.loads((paths.THEMES / f"out/{entry.get('theme', 'monsoon')}/theme.json")
                             .read_text(encoding="utf-8"))
        scale = entry.get("text", 100)
        self._appearance = {**colours, "scale": scale / 100 if scale in (100, 110, 125, 150) else 1}
        self.appearanceChanged.emit()

    @Slot(str)
    def use(self, picture):
        """Answer as in this picture from now on, and tell the windows to ask again."""
        areas = self.states.use(picture)
        self._look()
        for area in areas:
            self.changed.emit(area)

    @Slot(result=str)
    def firstLogin(self):
        return "seen"

    @Slot(str, "QVariantList", result=int)
    def request(self, method, args):
        self.sequence += 1
        ticket = self.sequence
        data = self.states.answer(method, list(args))
        if data is not None:
            QTimer.singleShot(0, lambda: self.reply.emit(ticket, data))
        return ticket
