# In the offline Plasma session. Real layer surface and four tabs.
[[ -f /.dockerenv ]] || exit 1
middle=$((${KWIN_WIDTH:-1280} / 2))
bottom=$((${KWIN_HEIGHT:-720} - 78))
desk theme monsoon >/dev/null
desk wallpaper monsoon >/dev/null
sleep 2
away
desk ui toggle look
sleep 1.5
grab R14.1
click "$((middle-430))" "$((bottom-198))"
away
desk wallpaper kash >/dev/null
sleep 1.3
grab R14.2
click "$((middle-354))" "$((bottom-218))"
away
sleep .8
grab R14.3
click "$((middle-514))" "$((bottom-146))"
away
sleep .4
key Escape
sleep .5
desk theme padma >/dev/null
sleep 4
desk ui toggle look
sleep 1.3
grab R14.13
key Escape
desk theme monsoon >/dev/null
sleep 4

# Two empty windows with the relevant desktop IDs. No tools are started.
for app in org.wireshark.Wireshark kali-burpsuite;do
python3 -Es - "$app" >/tmp/"$app".log 2>&1 <<'PY' &
import sys
from PySide6.QtGui import QGuiApplication
from PySide6.QtQuick import QQuickWindow
from PySide6.QtCore import QTimer
app=QGuiApplication(sys.argv)
app.setDesktopFileName(sys.argv[1])
w=QQuickWindow()
w.setTitle("Test window")
w.resize(240,160)
w.show()
QTimer.singleShot(13500,app.quit)
app.exec()
PY
done
sleep 2
key super+shift+t
sleep 3.6
grab R14.7
click "$((${KWIN_WIDTH:-1280}-250))" 131
away
sleep 6
