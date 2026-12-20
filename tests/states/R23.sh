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
