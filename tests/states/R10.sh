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
state Bar.clear
