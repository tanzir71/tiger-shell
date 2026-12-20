"""Plain, resizable Qt client for the real KWin arrange shortcut."""
from pathlib import Path
import os
import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QWidget

if not Path("/.dockerenv").is_file() or os.getenv("TIGER_DISPOSABLE_SESSION") != "1":
    raise SystemExit("Only for the disposable desktop.")

app = QApplication(["arrange-test"])
app.setDesktopFileName("org.kde.kate")
window = QWidget()
window.setWindowTitle("Sample " + sys.argv[1])
window.setMinimumWidth(int(sys.argv[2]))
window.resize(360, 260)
window.show()
QTimer.singleShot(300000, app.quit)
app.exec()
