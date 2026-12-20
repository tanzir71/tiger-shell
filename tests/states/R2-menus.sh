# Menus in the disposable 1440 x 900 session. No power action is invoked.
click 24 17
sleep .8
DISPLAY=:99 xdotool mousemove 120 234
sleep .4
grab R2.1 20 17
key Escape
# Simulate signing back in. Plasma loads containment actions when it creates the desktop.
plasmashell --replace >/tmp/menu-plasma.log 2>&1 &
sleep 3
timeout 30 gdbus wait --session org.kde.plasmashell || echo 'Plasma restart timed out'
sleep 10
click 199 355 3; sleep 2; grab R2.6 199 355; key Escape

# HTML has more than one handler here (Firefox and Kate), so Dolphin builds the submenu.
mkdir -p "$HOME/Home lab"
printf '<title>Report</title>\n' > "$HOME/Home lab/Report.html"
xray_files Report.html
function file_menu {
    click 101 17
    sleep 1
    DISPLAY=:99 xdotool mousemove 155 216
    sleep .4
    grab "$1" 101 17
    key Escape
    sleep .6
}
file_menu R2.2
click 750 240 3
sleep 1
DISPLAY=:99 xdotool mousemove 910 289
sleep 1
grab R2.7 750 240
key Escape; key Escape
for pair in padma:R2.15 jonaki:R2.16 neel:R2.17; do
    desk theme "${pair%%:*}" >/dev/null || echo "theme failed ${pair%%:*}"
    sleep 5
    place org.kde.dolphin 470 165 640 460
    file_menu "${pair#*:}"
done
desk theme monsoon >/dev/null
sleep 5
# Exercise the same applet setting that setup uses for narrow screens.
function compact_menu {
    qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "
        panels().forEach(function(p) { p.widgets().forEach(function(w) {
            if (w.type === 'org.kde.plasma.appmenu') {
                w.currentConfigGroup = ['General'];
                w.writeConfig('compactView', $1);
            }
        }); });"
    sleep 1
}
compact_menu true
click 95 17; sleep 1; grab R2.3 95 17; key Escape
compact_menu false
pkill -x dolphin || true
rm -f -- "$HOME/Home lab/Report.html"
sleep 2

# A plain Qt menu populated from the machine's fonts, taller than the screen.
python3 - <<'PY' >/tmp/long-menu.log 2>&1 &
from PySide6.QtWidgets import QApplication, QMainWindow
from PySide6.QtGui import QFontDatabase
app = QApplication([])
app.setApplicationName("Fonts")
window = QMainWindow()
menu = window.menuBar().addMenu("Fonts")
for family in QFontDatabase.families():
    menu.addAction(family)
window.show()
app.exec()
PY
fonts=$!
sleep 4
click 128 17
sleep 1
DISPLAY=:99 xdotool mousemove 220 875
sleep 1
grab R2-scroll 128 17
DISPLAY=:99 xdotool mousemove 220 785
sleep .4
grab R2.4 128 17
key Escape
kill "$fonts" || true
sleep 1

SHELL=/usr/bin/zsh konsole --profile TigerMonsoon --workdir "$HOME/Home lab" >/tmp/lab.log 2>&1 &
SHELL=/usr/bin/zsh konsole --profile TigerMonsoon --workdir "$HOME" >/tmp/home.log 2>&1 &
sleep 6
place org.kde.konsole 300 200 664 384
DISPLAY=:99 xdotool mousemove 545 867
sleep .5
click 545 867 3; sleep 1; grab R2.5 545 867; key Escape
pkill -x konsole || true
away; sleep 2
