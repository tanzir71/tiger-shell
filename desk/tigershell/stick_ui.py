"""Local Qt storage bridge. Nothing here is exported on D-Bus."""
from pathlib import Path
from subprocess import TimeoutExpired
from threading import Event, Thread

from PySide6.QtCore import QObject, Signal, Slot, QTimer, QUrl

from . import paths
from .controls import ControlError
from .run import launch
from .stick import Storage, clear_room, describe, format_size, room, targets


class StickStorage(QObject):
    reviewed = Signal("QVariantMap")
    progress = Signal(int)
    stage = Signal(int)
    finished = Signal(bool, str)
    choices = Signal(str, "QVariantList")
    _ready = Signal(object)

    def __init__(self, parent):
        super().__init__(parent)
        self.session = None
        self.waiting = False
        self.cancelled = False
        self.files = {}
        self.stop_copy = Event()
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self._expire)
        self._ready.connect(self._review)

    def _expire(self):
        self.dismiss()
        self.finished.emit(False, "The plan expired. Review the stick again.")

    @Slot()
    def dismiss(self):
        self.timer.stop()
        self.cancelled = True
        self.files = {}
        if self.session:
            Thread(target=self.session.close, daemon=True).start()
            self.session = None

    @Slot(float, result=str)
    def size(self, count):
        return format_size(int(count))

    @Slot(str, result=bool)
    def open(self, what):
        if what == "make":
            return launch(["xdg-open", str(paths.DATA.parent / "manual/make-the-stick/index.html")]).ok
        if what == "manual":
            return launch(["xdg-open", str(paths.DATA.parent / "manual/save-your-work/index.html")]).ok
        if what == "files":
            return launch(["dolphin", Path.home().as_uri()]).ok
        if what == "restart":
            return launch(["qdbus6", "org.kde.LogoutPrompt", "/LogoutPrompt",
                           "org.kde.LogoutPrompt.promptReboot"]).ok
        if what == "passphrase":
            from .areas.stick import state
            try:
                current = state()
            except ControlError:
                return False
            disk = current.get("medium", {}).get("disk")
            if disk and current.get("encrypted"):
                return launch(["gnome-disks", "--block-device", disk + "3"]).ok
        return False

    def _work(self, fn):
        try:
            self._ready.emit(fn())
        except (OSError, ValueError, KeyError, ControlError, TimeoutExpired) as error:
            self._ready.emit(str(error))

    def _start(self, fn, writing=False):
        self.waiting = True
        self.cancelled = False
        Thread(target=self._work, args=(fn,), daemon=not writing).start()

    @Slot(str, str)
    def prepare(self, action, target):
        if self.waiting or self.session:
            self.finished.emit(False, "Wait for the storage check to finish.")
            return
        if action == "targets":
            self._start(lambda: ("targets", targets()))
        elif action == "room":
            self._start(lambda: ("room", *room()))
        else:
            self._start(lambda: Storage(action, target or None))

    @Slot(object)
    def _review(self, result):
        self.waiting = False
        if self.cancelled:
            if isinstance(result, Storage):
                Thread(target=result.close, daemon=True).start()
            self.finished.emit(False, "Cancelled. Nothing changed.")
        elif isinstance(result, str):
            self.finished.emit(False, result)
        elif isinstance(result, Storage):
            self.session = result
            self.timer.start(290000)
            p = result.plan
            self.reviewed.emit({"text": describe(p), "name": p["confirmation"], "action": p["action"],
                                "device": f"{p['name']}, {format_size(p['total'])}",
                                "size": p["size"], "total": p["total"], "start": p["start"] * 512,
                                "amount": format_size(p["size"]), "image": format_size(p["start"] * 512)})
        elif result[0] in ("targets", "room"):
            if result[0] == "room":
                self.files = result[2]
            self.choices.emit(result[0], result[1])
        else:
            self.finished.emit(True, result[1])

    @Slot("QStringList")
    def clear(self, keys):
        if self.waiting or self.session or not self.files:
            self.finished.emit(False, "Review the files again.")
            return
        snapshot, self.files = self.files, {}
        self._start(lambda: ("done", clear_room(snapshot, keys)), writing=True)

    def _commit(self, action, fn):
        session = self.session
        if not session or session.plan["action"] != action:
            self.finished.emit(False, "Review the stick again.")
            return
        self.timer.stop()
        self.session = None

        def apply():
            try:
                return "done", fn(session)
            finally:
                session.close()

        self._start(apply, writing=True)

    @Slot(str, str, str)
    def create(self, name, secret, repeat):
        self._commit("setup", lambda session: session.setup(name, secret, repeat, self.stage.emit))

    @Slot(str)
    def restore(self, name):
        self._commit("restore", lambda session: session.restore(name, self.stage.emit))

    @Slot(str)
    def clone(self, name):
        self._commit("clone", lambda session: session.clone(name, self.progress.emit))

    @Slot()
    def stop(self):
        self.stop_copy.set()

    @Slot(QUrl)
    def save(self, target):
        self.stop_copy.clear()

        def progress(percent):
            if self.stop_copy.is_set():
                raise ControlError("Copy stopped. The unfinished file was removed.")
            self.progress.emit(percent)

        self._commit("copy", lambda session: session.copy(target.toLocalFile(), progress))
