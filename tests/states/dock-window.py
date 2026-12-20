"""Small, local Qt windows for Plasma grouping, attention, startup and file drag pictures."""
from pathlib import Path
import os
import sys
import tempfile
from PySide6.QtCore import QMimeData, QTimer, Qt, QUrl
from PySide6.QtGui import QDrag
from PySide6.QtWidgets import QApplication, QLabel

if not Path("/.dockerenv").is_file() or os.getenv("TIGER_DISPOSABLE_SESSION") != "1":
    raise SystemExit("Only for the disposable desk.")


class Source(QLabel):
    def mouseMoveEvent(self, event):
        if not event.buttons() & Qt.LeftButton:
            return
        mime = QMimeData()
        mime.setUrls([QUrl.fromLocalFile(str(p)) for p in Path(folder.name).glob("*.txt")])
        drag = QDrag(self)
        drag.setMimeData(mime)
        drag.exec(Qt.CopyAction)


identifier, title = sys.argv[1:3]
app = QApplication([identifier])
app.setDesktopFileName(identifier)
folder = tempfile.TemporaryDirectory()
for n in range(3):
    Path(folder.name, f"sample-{n}.txt").write_text(f"Local example {n}")
window = Source(title)
window.setWindowTitle(title)
window.setAlignment(Qt.AlignCenter)
window.resize(260, 150)
window.show()
if "--alert" in sys.argv:
    QTimer.singleShot(2000, lambda: app.alert(window, 25000))
QTimer.singleShot(120000, app.quit)
app.exec()
