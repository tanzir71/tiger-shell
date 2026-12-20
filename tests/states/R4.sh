# 1280 x 720 disposable Plasma session. The radio and power requests below
# are intercepted by Control.json. Never confirm a sleep or power action.
[[ -f /.dockerenv ]] || exit 1
control_state() {
    qdbus6 io.github.tanzir71.TigerShell /io/github/tanzir71/TigerShell io.github.tanzir71.TigerShell.Desk.State panel
}
control_case() {
    state "Control.$1"
    control_state | grep -q '"tiles"' || exit 1
    away
    key super+a
    sleep .65
}
control_case 1
grab R4.1
click 1198 498
away
sleep .45
grab R4.8
key Escape
sleep .4
grab control-restored
key Escape
for i in 2 3 5 6 7; do
    control_case "$i"
    grab "R4.$i"
    key Escape
done
control_case 4
control_state | grep -q '"hard"' || exit 1
click 992 81
sleep 7
click 1142 81
away
sleep 4
grab R4.4
key Escape
for item in 16-padma 17-jonaki 18-neel; do
    desk theme "${item#*-}" >/dev/null
    sleep 5
    control_case 1
    grab "R4.${item%-*}"
    key Escape
done
desk theme monsoon >/dev/null
qdbus6 io.github.tanzir71.TigerShell /io/github/tanzir71/TigerShell io.github.tanzir71.TigerShell.Desk.Act look textSize '{"id":150}'|cut -c1-155
sleep 5
control_case 1
python3 -Es - <<'PY' &
import asyncio
from dbus_fast import Message
from dbus_fast.aio import MessageBus
async def notify():
    bus = await MessageBus().connect()
    reply = await bus.call(Message(destination="org.freedesktop.Notifications", path="/org/freedesktop/Notifications",
        interface="org.freedesktop.Notifications", member="Notify", signature="susssasa{sv}i",
        body=["Phone", 0, "smartphone", "Rafi", "Did the router update go through?", ["respond", "Reply"], {}, 5000]))
    print(reply.body)
    await asyncio.sleep(5)
    bus.disconnect()
asyncio.run(notify())
PY
sleep 1.6
grab R20.3
state Control.scroll
sleep .5
grab control-top
DISPLAY=:99 xdotool mousemove 986 448 click --repeat 6 5
away
sleep .5
grab control-bottom
key Escape
qdbus6 io.github.tanzir71.TigerShell /io/github/tanzir71/TigerShell io.github.tanzir71.TigerShell.Desk.Act look textSize '{"id":100}'|cut -c1-155
state Control.clear
