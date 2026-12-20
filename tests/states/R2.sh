# R2: the real panel and the active window reported by KWin. Source from desk-shots.sh.
# Run at 1440 wide for the standard view, below 1280 for the compact view in Padma.
function xray_files {
    mkdir -p "$HOME/Home lab"
    touch "$HOME/Home lab/$1"
    dolphin "$HOME/Home lab" >/tmp/dolphin.log 2>&1 &
    sleep 6
    place org.kde.dolphin 470 165 640 460
    away
}
if (( KWIN_WIDTH < 1280 )); then
    desk theme padma >/dev/null
    sleep 5
    xray_files router.bin
    desk xray file "$HOME/Home lab/router.bin"
    sleep 2
    grab R2.18
    desk xray off
    desk theme monsoon >/dev/null
    return
fi

source /src/tests/states/R2-menus.sh
desk xray on
sleep 2
grab R2.14
xray_files router-update.bin
grab R2.9
desk xray file "$HOME/Home lab/router-update.bin"
sleep 2
grab R2.8
click 479 310
away
sleep .25
grab R2.11
[[ $(wl-paste -n) == "sha256sum -- '$HOME/Home lab/router-update.bin'" ]] || echo 'X-ray copied the wrong line'
sleep 1.7
grab R2-copy-reset
click 158 232
away
sleep 1
grab R2.10
desk xray off
sleep 1
# An application without a command list. Use a stock Qt window with the missing app's id.
python3 -c 'from PySide6.QtWidgets import QApplication, QWidget
QApplication.setDesktopFileName("ingle")
app = QApplication([])
w = QWidget()
w.setWindowTitle("Ingle")
w.show()
app.exec()' >/tmp/unlisted.log 2>&1 &
unlisted=$!
sleep 3
desk xray on
sleep 2
grab R2.12
kill "$unlisted" || true
desk xray off
pkill -x dolphin || true
sleep 1
# Stop and bring back the disposable service so other sheets can still run afterwards.
desk xray on
sleep 1
kill "$service"
sleep 2
grab R2.13
TIGER_STATES=/src/tests/states python3 -Es -m tigershell.service_main >>/tmp/service.log 2>&1 &
service=$!
timeout 15 gdbus wait --session io.github.tanzir71.TigerShell
sleep 2
