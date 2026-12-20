# Disposable desktop, 1280 x 720. Send two local test notices, then clear only this session's history.
[[ -f /.dockerenv ]] || exit 1
clock_open() {
    click 1234 17
    away
    sleep .6
}
clock_press() {
    click "$1" "$2"
    away
    sleep .45
}
quiet_status() {
    busctl --user get-property org.freedesktop.Notifications /org/freedesktop/Notifications org.freedesktop.Notifications Inhibited
}
weeks=$(python3 -c 'import calendar, datetime
d = datetime.date.today()
print(len(calendar.monthcalendar(d.year, d.month)))')
offset=$(((weeks - 5) * 30))
python3 -Es - <<'PY'
import asyncio
from dbus_fast import Message, Variant
from dbus_fast.aio import MessageBus
async def notify():
    bus = await MessageBus().connect()
    for app, title, text in (("watch", "A new device joined Home lab", "You said you know it"),
                             ("phone", "Rafi", "Did the router update go through?")):
        reply = await bus.call(Message(destination="org.freedesktop.Notifications", path="/org/freedesktop/Notifications",
            interface="org.freedesktop.Notifications", member="Notify", signature="susssasa{sv}i",
            body=[app.title(), 0, "tiger-" + app, title, text, [],
                  {"desktop-entry": Variant("s", "io.github.tanzir71.tigershell." + app)}, 1200]))
        print(reply.body)
        await asyncio.sleep(.25)
    bus.disconnect()
asyncio.run(notify())
PY
sleep 3.5
clock_open
grab R23.1
clock_press 1230 $((305 + offset))
clock_press 1020 $((359 + offset))
clock_press 1020 $((398 + offset))
quiet_status | grep -qx 'b true'
grab R23.2
clock_press 1020 $((359 + offset))
clock_press 1020 $((483 + offset))
quiet_status | grep -qx 'b false'
key Escape
desk theme padma >/dev/null
sleep 5
clock_open
grab R23.3
key Escape
desk theme monsoon >/dev/null
sleep 5

# The disposable provider reports the centre of its bar slot. The time and
# the number of system tray icons vary even on two consecutive test logins.
state Wifi.4
sleep .5
wifi_x=$(grep -ah 'WIFI_BUTTON [0-9]' /tmp/plasma.log /tmp/repl.log 2>/dev/null | tail -1 | awk '{print $NF}')
[[ $wifi_x =~ ^[0-9]+$ ]] && ((wifi_x > 850 && wifi_x < 1160)) || exit 1
wifi_press() {
    click "$((wifi_x + $1))" "$2"
    away
    sleep .4
}
wifi_press 0 17
grab R23.4
state Wifi.5
sleep .4
wifi_press -42 162
grab R23.5
DISPLAY=:99 xdotool type --delay 28 sample001
wifi_press 82 191
key Return
sleep .4
grab R23.6
key End BackSpace 2 Return
sleep .6
state Wifi.7
sleep 15
grab R23.7
wifi_press 128 191
state Wifi.8
sleep .5
grab R23.8
state Wifi.9
sleep .5
grab R23.9
state Wifi.4
sleep .4
wifi_press 116 333
grab R23.10
key Escape
sleep .4
state Wifi.11
sleep .4
wifi_press -43 118
sleep 2
grab R23.11
state Wifi.clear
key alt+F4
sleep .6

# Recorded charge and nearby devices. The service answers with an inert pairing code.
state Devices.battery
wifi_press 64 17
sleep .4
grab R23.12
key Escape
sleep .5
state Devices.add
wifi_press 32 17
wifi_press -80 166
grab R23.13
wifi_press 173 161
sleep .7
grab R23.14
click 705 362
state Devices.clear
sleep .6

# Exercise real Pulse and MPRIS clients, using only this container's virtual speakers and player.
state Control.2
pipewire >/tmp/audio.log 2>&1 </dev/null & sleep .6
wireplumber >/tmp/session-audio.log 2>&1 </dev/null &
pipewire-pulse >/tmp/pulse.log 2>&1 </dev/null &
sleep 1
speaker() {
    pw-cli create-node adapter "{ factory.name=support.null-audio-sink node.name=$1 node.description=\"$2\" media.class=Audio/Sink object.linger=true audio.position=[ FL FR ] }"
    sleep .55
}
speaker Speakers "This laptop"
speaker Headphones Earbuds
speaker MonitorHDMI "DELL U2723"
sleep 1
sink_id() {
    wpctl status | grep -F "$1" | grep -oE '[0-9]+\.' | head -1 | tr -d .
}
wpctl set-default "$(sink_id 'This laptop')"
wpctl set-volume "$(sink_id Earbuds)" 0.64

key super+a
sleep .7
clock_press 1237 230
clock_press 1003 161
grab R23.15
wpctl status | grep -E '\*.*Earbuds'
key Escape
sleep .45
key Escape
sleep .5
TIGER_DISPOSABLE_SESSION=1 python3 -Es /src/tests/states/player.py >/tmp/player.log 2>&1 </dev/null &
sleep 1.6
key super+a
away
sleep .7
grab R23.16
clock_press 1210 237
clock_press 1238 237
grep -qx Playing /tmp/player.log
grep -qx Stopped /tmp/player.log
key Escape
sleep .4
state Control.clear

# Plasma instantiates its configured tray containment when reloading the panel.
plasmashell --replace >/tmp/repl.log 2>&1 </dev/null &
sleep 7
for item in 20 21; do
    TIGER_DISPOSABLE_SESSION=1 python3 -Es /src/tests/states/tray-item.py "$item" </dev/null >/tmp/tray-"$item".log 2>&1 &
done
sleep 1.2
state Wifi.4
sleep .6
wifi_x=$(grep -a 'WIFI_BUTTON [0-9]' /tmp/repl.log | tail -1 | awk '{print $NF}')
[[ $wifi_x =~ ^[0-9]+$ ]] && ((wifi_x > 850 && wifi_x < 1160)) || exit 1
wifi_press -30 17
sleep 1
grab R23.17
key Escape
state Wifi.clear
