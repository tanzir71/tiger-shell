"""Local Qt storage bridge. Nothing here is exported on D-Bus."""
from threading import Thread

from PySide6.QtCore import QObject, Signal, Slot, QTimer, QUrl

from .controls import ControlError
from .stick import Storage, describe


class StickStorage(QObject):
    reviewed = Signal("QVariantMap")
    progress = Signal(int)
    finished = Signal(bool, str)
    _ready = Signal(object)

    def __init__(self, parent):
        super().__init__(parent)
        self.session = None
        self.waiting = False
        self.cancelled = False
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
        if self.session:
            Thread(target=self.session.close, daemon=True).start()
            self.session = None

    def _work(self, fn):
        try:
            fn()
        except (OSError, ValueError, KeyError, ControlError) as error:
            self._ready.emit(str(error))

    @Slot(str)
    def prepare(self, action):
        if self.waiting or self.session or action not in ("setup", "copy"):
            return
        self.waiting = True
        self.cancelled = False
        Thread(target=self._work, args=(lambda: self._ready.emit(Storage(action)),), daemon=True).start()

    @Slot(object)
    def _review(self, result):
        self.waiting = False
        if isinstance(result, str):
            self.finished.emit(False, result)
        elif isinstance(result, Storage):
            self.session = result
            if self.cancelled:
                self.dismiss()
                self.finished.emit(False, "Cancelled. Nothing changed.")
                return
            self.timer.start(290000)
            self.reviewed.emit({"text": describe(result.plan), "name": result.plan["confirmation"],
                                "action": result.plan["action"]})
        else:
            self.finished.emit(True, result[0])

    def _commit(self, action, fn):
        session = self.session
        if not session or session.plan["action"] != action:
            self.finished.emit(False, "Review the stick again.")
            return
        self.timer.stop()
        self.session = None
        self.waiting = True

        def apply():
            try:
                message = fn(session)
            finally:
                session.close()
            self._ready.emit((message,))

        Thread(target=self._work, args=(apply,), daemon=False).start()

    @Slot(str, str, str)
    def create(self, name, secret, repeat):
        self._commit("setup", lambda session: session.setup(name, secret, repeat))

    @Slot(QUrl)
    def save(self, target):
        self._commit("copy", lambda session: session.copy(target.toLocalFile(), self.progress.emit))
