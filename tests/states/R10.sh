# STATE_SHOTS=R10 in the disposable desktop at 1440 x 900. Keep real timers
# and actions in the window. Only KDE Connect and the hardware list are doubles.
[[ -f /.dockerenv ]] || exit 1
phone_position() {
    local sid where
    printf '%s\n' 'const w = workspace.activeWindow; print("PHONE_AT", w.frameGeometry.x, w.frameGeometry.y);' >/tmp/phone-position.js
    sid=$(qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.loadScript /tmp/phone-position.js "phone$RANDOM")
    qdbus6 org.kde.KWin "/Scripting/Script$sid" org.kde.kwin.Script.run
    sleep .6
    where=$(grep -a 'PHONE_AT ' /tmp/kwin.log | tail -1 | sed 's/.*PHONE_AT //')
    read -r phone_x phone_y <<<"$where"
}
phone_click() { click "$((phone_x + $1))" "$((phone_y + $2))"; away; }
state Pairing.search
away
key super+shift+p
sleep 3
phone_position
grab R10.5
sleep 30
grab R10.6
state Pairing.found
sleep 1.5
grab R10.7
state Pairing.off
sleep 1.5
grab R10.8
state Pairing.missing
sleep 1.5
grab R10-missing
state Pairing.compare
sleep 1.5
grab R10.9
phone_click 780 194
sleep 1.5
grab R10.10
state Pairing.paired
sleep 1.5
grab R10.13
phone_click 820 158
sleep .6
grab R10-opt-out
phone_click 820 158
phone_click 810 366
sleep 1.5
grab R10-done
key Escape
sleep .8
state Pairing.compare
key super+shift+p
sleep 3
phone_position
phone_click 780 194
sleep 30
state Pairing.expired
sleep 1.5
grab R10.12
state Pairing.incoming
sleep 1.5
phone_click 686 194
sleep 1.5
grab R10.11
key Escape
sleep 1
state Handset.near
away
key super+shift+p
sleep 4
phone_position
state Handset.away
sleep 2
grab R10.22
state Handset.low
sleep 1.5
grab R10.23
state Handset.many
sleep 1.5
grab R10.24
state Handset.near
sleep 1.5
phone_click 104 630
sleep 1
grab R10.25
key Escape
sleep 1
desk theme padma
sleep 9
grab R10.26
desk theme monsoon
sleep 8
key Escape
sleep 1
# Use the real tabs, folder navigation and Qt drag. Cancel before release.
state Handset.photos;key super+shift+p;sleep 3;click 561 203;away;sleep 2;click 540 272;click 741 272;away;sleep 1;grab R10.1
state Handset.root; sleep 1;click 622 203;away;sleep 1.6;grab R10-root
state Handset.download;sleep .8;DISPLAY=:99 xdotool mousemove 600 279 click --repeat 2 --delay 110 1;away;sleep 1.6;click 531 359;away;sleep .8;grab R10.2
state Handset.messages;sleep 1;click 692 203;away;sleep 1.6;grab R10.3
state Handset.notices;sleep 1;click 771 203;away;sleep 1.6;grab R10.4
state Handset.slow;sleep 1;click 560 204;away;sleep 1
TIGER_DISPOSABLE_SESSION=1 python3 /src/tests/states/dock-window.py org.kde.dolphin "Test files" </dev/null >/tmp/drag-files.log 2>&1 &
source_pid=$!
sleep 2.5
place org.kde.dolphin 24 290 270 180
sleep 1.5
DISPLAY=:99 xdotool mousemove 114 411 mousedown 1
sleep .4
for x in 121 148 200 284 390 485 545 650 716 880; do DISPLAY=:99 xdotool mousemove "$x" 412; sleep .15; done
sleep 2
grab R10.20
DISPLAY=:99 xdotool key Escape mouseup 1
away
kill "$source_pid" || true
sleep 1
key Escape
sleep 1
state Bar.clear
