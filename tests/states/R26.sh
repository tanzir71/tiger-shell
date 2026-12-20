# R26: what other programs ask, in the widget theme from M10-05. Sourced by tests/desk-shots.sh with
# STATE_SHOTS="R26": grab, framed, place, key, click and away, from desk-shots.sh. The words are the programs' own.
source /src/tests/states/R26-questions.sh

# Kate's own question when a changed document is closed: Save is the dialog's default button.
function close_unsaved {  # picture id, top of the question in the picture
    printf '# Router notes\n\nGateway 192.168.1.1\n' > "$HOME/router-notes.md"
    kate -n "$HOME/router-notes.md" >/tmp/kate.log 2>&1 &
    sleep 10
    place org.kde.kate 340 160 760 420
    click 700 420
    key ctrl+End
    DISPLAY=:99 xdotool type --delay 60 'x' 2>/dev/null || echo "type failed $1"
    sleep .5
    key ctrl+w
    sleep 2.5
    away
    sleep .5
    framed "$1" "Close Document" 18 "$2" 420 $((168 + 2 * $2))
    key Escape
    sleep .5
    pkill -9 -x kate || true
    sleep 1
}

close_unsaved R26.7 51
for pair in R26.20:padma R26.21:jonaki R26.22:neel; do
    desk theme "${pair#*:}" >/dev/null || echo "theme failed ${pair#*:}"
    sleep 6
    close_unsaved "${pair%%:*}" 36
done
desk theme monsoon >/dev/null || echo 'theme failed monsoon'
sleep 6

# Any small tool window: Qt's font question, which the KDE platform theme answers with its own.
python3 -c 'from PySide6.QtWidgets import QApplication, QFontDialog
app = QApplication([])
QFontDialog.getFont()' >/tmp/font.log 2>&1 &
sleep 6
away
framed R26.12 "Select Font" 42 23 420 270
pkill -f QFontDialog || true
