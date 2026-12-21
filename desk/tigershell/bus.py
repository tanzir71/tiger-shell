"""Asynchronous Qt bridge to the desk on the session bus."""
import json

from PySide6.QtCore import QObject, Property, Signal, Slot, SLOT, QProcess, QTimer, QUrl
from PySide6.QtDBus import QDBusConnection, QDBusMessage, QDBusPendingCallWatcher, QDBusServiceWatcher
from PySide6.QtGui import QGuiApplication, QKeySequence

from . import paths, settings
from .cli import BUS, INTERFACE, OBJECT

UNIT = "app-io.github.tanzir71.tigershell.service"
OSD = ("org.kde.plasmashell", "/org/kde/osdService", "org.kde.osdService")
FIXED = ("islandSurface", "islandInk", "islandMuted", "islandChosen", "stateRecord")
# The bus says one of these when nothing owns our name: the service stopped (R19.9).
GONE = ("org.freedesktop.DBus.Error.ServiceUnknown", "org.freedesktop.DBus.Error.NameHasNoOwner",
        "org.freedesktop.DBus.Error.Disconnected")


class DeskBus(QObject):
    changed = Signal(str)
    showWindow = Signal(str)
    feedback = Signal(str, str, int, int)
    notice = Signal("QVariantMap")
    reply = Signal(int, "QVariant")
    appearanceChanged = Signal()
    downChanged = Signal()
    # The service is back after it stopped: open windows ask again.
    back = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.connection = QDBusConnection.sessionBus()
        self.sequence = 0
        self.pending = {}
        self._down = False
        self._restarting = False
        self.watcher = QDBusServiceWatcher(BUS, self.connection, QDBusServiceWatcher.WatchModeFlag.WatchForOwnerChange, self)
        self.watcher.serviceRegistered.connect(lambda *_: self._set_down(False))
        self.watcher.serviceUnregistered.connect(lambda *_: self._set_down(True))
        self._default = json.loads((paths.THEMES / "out/monsoon/theme.json").read_text(encoding="utf-8"))
        self._appearance = {}
        self._reload()
        for signal, slot in (("Changed", "_changed"), ("ShowWindow", "_show")):
            if not self._subscribe((BUS, OBJECT, INTERFACE), signal, f"{slot}(QString)"):
                raise OSError(f"Could not subscribe to {signal}. Check the Plasma session bus.")

    def register_window_host(self):
        if not self._subscribe((BUS, OBJECT, INTERFACE), "Notice", "_notice(QString)"):
            raise OSError("Could not subscribe to desk notices.")
        if not self.connection.registerService(BUS + ".UI"):
            raise OSError("Could not own the desk window name. Check for another window host.")

    def _subscribe(self, source, signal, slot):
        signature = SLOT(slot)
        try:
            return self.connection.connect(*source, signal, self, signature)
        except TypeError:
            return self.connection.connect(*source, signal, self, signature.encode())

    @Property(QUrl, constant=True)
    def feedbackUrl(self):
        return QUrl.fromLocalFile(str(paths.LOOK_AND_FEEL / "contents/osd/Osd.qml"))

    @Slot()
    def listenForFeedback(self):
        # Only take over from Plasma when the pill actually loaded. StatesBus stays offline.
        if not hasattr(self, "connection") or getattr(self, "_listening", False):
            return
        self._listening = True
        self._subscribe(OSD, "osdProgress", "_progress(QString,int,int,QString)")
        self._subscribe(OSD, "osdText", "_text(QString,QString)")

    @Slot(str, int, int, str)
    def _progress(self, icon, value, maximum, label):
        if icon in ("video-display-brightness", "input-keyboard-brightness") or icon.startswith(
                ("audio-volume-", "microphone-sensitivity-")):
            self.connection.send(QDBusMessage.createMethodCall(*OSD, "hide"))
            self.feedback.emit(icon, label, value, maximum)

    @Slot(str, str)
    def _text(self, icon, label):
        # The island already shows workspace changes. Keep other OSDs, including
        # brightness reports for several displays and media player names, in Plasma.
        if icon in ("", "caps-lock", "input-caps-on", "input-caps-off"):
            self.connection.send(QDBusMessage.createMethodCall(*OSD, "hide"))
        elif icon in ("audio-volume-muted", "microphone-sensitivity-muted", "keyboard-layout"):
            self.connection.send(QDBusMessage.createMethodCall(*OSD, "hide"))
            self.feedback.emit(icon, label, 0, 0)

    @Property("QVariantMap", notify=appearanceChanged)
    def appearance(self):
        return self._appearance

    @Property(bool, notify=downChanged)
    def down(self):
        return self._down

    @Property(bool, notify=downChanged)
    def restarting(self):
        return self._restarting

    def _set_down(self, down):
        was = self._down
        self._down, self._restarting = down, self._restarting and down
        self.downChanged.emit()
        if was and not down:
            self.back.emit()

    @Slot()
    def restart(self):
        """Start it again (R19.9). systemd says nothing useful here: the card goes when the name comes back."""
        self._restarting = True
        self.downChanged.emit()
        QProcess.startDetached("systemctl", ["--user", "start", UNIT])
        QTimer.singleShot(20000, self._gave_up)

    def _gave_up(self):
        if self._down and self._restarting:
            self._restarting = False
            self.downChanged.emit()

    def _reload(self):
        colours, scale = self._default, 100
        try:
            scale = settings.read().get("look", {}).get("textSize", 100)
            data = json.loads((paths.CONFIG / "theme.json").read_text(encoding="utf-8"))
            if isinstance(data, dict):
                # A theme chosen before the fixed colours existed takes them from the bundled one.
                data = {**{k: self._default[k] for k in FIXED if k in self._default}, **data}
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

    @Slot(int, int, result=str)
    def keyName(self, key, modifiers):
        return QKeySequence(key | modifiers).toString(QKeySequence.SequenceFormat.PortableText)

    @Slot(str)
    def copy(self, text):
        QGuiApplication.clipboard().setText(text)

    @Slot(QUrl, result=str)
    def localPath(self, url):
        return url.toLocalFile() if url.isLocalFile() and not url.host() else ""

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
        if response.type() == QDBusMessage.MessageType.ErrorMessage and response.errorName() in GONE:
            data = {"ok": False, "down": True, "message": "The desk service stopped."}
            if not self._down:
                self._set_down(True)
        elif response.type() == QDBusMessage.MessageType.ErrorMessage and response.errorName().endswith(".NoReply"):
            data = {"ok": False, "message": "The desk service did not answer. It may be busy with a long job."}
        elif response.type() == QDBusMessage.MessageType.ErrorMessage:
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
        self._down = False
        self._restarting = False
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
        self._down = False
        self.downChanged.emit()
        for area in areas:
            self.changed.emit(area)

    @Slot(result=str)
    def firstLogin(self):
        return "seen"

    @Slot()
    def restart(self):
        """Shows "Starting" and stays down: a picture of a stopped service never starts anything."""
        self._restarting = True
        self.downChanged.emit()

    @Slot(str, "QVariantList", result=int)
    def request(self, method, args):
        self.sequence += 1
        ticket = self.sequence
        data = self.states.answer(method, list(args))
        if isinstance(data, dict) and data.get("down") and not self._down:
            self._set_down(True)
        if data is not None:
            QTimer.singleShot(0, lambda: self.reply.emit(ticket, data))
        return ticket
