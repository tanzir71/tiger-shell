# STATE_SHOTS=PhoneCompact in the disposable 1280 x 720 Plasma session.
[[ -f /.dockerenv ]] || exit 1
qdbus6 io.github.tanzir71.TigerShell /io/github/tanzir71/TigerShell io.github.tanzir71.TigerShell.Desk.Act look textSize '{"id":150}' | cut -c1-130
sleep 6
state Handset.photos
away
key super+shift+p
sleep 4
grab R20-start
source <(sed '/^state Pairing.search/,$d' /src/tests/states/R10.sh)
phone_position
echo "$phone_x,$phone_y"
phone_click 151 146
sleep 2
phone_click 110 230
phone_click 420 230
sleep 1
grab R20.7
click 1078 138
away
sleep 1.5
grab compact-perms
key Escape
sleep 1
grab compact-back
key Escape
sleep 1
key super+shift+p
sleep 2
grab compact-reopen
key Escape
qdbus6 io.github.tanzir71.TigerShell /io/github/tanzir71/TigerShell io.github.tanzir71.TigerShell.Desk.Act look textSize '{"id":100}' | cut -c1-130
state Bar.clear
