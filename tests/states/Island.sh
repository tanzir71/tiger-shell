# STATE_SHOTS=Island on a fresh disposable desktop. KWin and Klipper stay live.
# Use fixtures only for the phone, missing service and a clip moving under the pointer.
center=$((${KWIN_WIDTH:-1280} / 2))
workspace_action() {
    qdbus6 io.github.tanzir71.TigerShell /io/github/tanzir71/TigerShell io.github.tanzir71.TigerShell.Desk.Act workspaces "$1" "$2"
}
workspace_id() { qdbus6 org.kde.KWin /VirtualDesktopManager org.kde.KWin.VirtualDesktopManager.current; }
set_name() { workspace_action name "{\"id\":\"$(workspace_id)\",\"name\":\"$1\"}"; sleep .4; }
sample_clip() { printf %s "$1" | wl-copy; sleep .6; }
clips_open() { away; key super+v; sleep .7; }
clips_close() { key Escape; sleep .4; away; }
home_id=$(workspace_id)
set_name 'Home lab'
away
grab R1.29
clips_open
grab R4.11
clips_close
state Bar.offline
sleep .6
grab R1.36
state Bar.clear
sample_clip 'Firmware 4.2.1, released 9 December'
sample_clip 'label.jpg'
state Bar.moved
clips_open
key ctrl+p
sleep .5
grab R4.13
clips_close
state R22.2
konsole --separate </dev/null >/tmp/island-terminal.log 2>&1 &
terminal_pid=$!
sleep 2
sample_clip 'ls -lh ~/Documents'
grab R1.31
sleep 1.8
grab R1.30
set_name 'Router report for Nad NW'
grab R1.32
set_name 'Home lab'
clips_open
grab R1.33
DISPLAY=:99 xdotool type --delay 40 'firmwear'
sleep .5
grab R4.12
clips_close
clips_close
key super+alt+p
sleep .5
key Tab Tab Tab
sleep .4
grab R1.35
key Escape
workspace_action new '{"name":"Client: Delta"}'
workspace_action new '{"name":"Reading"}'
workspace_action go "{\"id\":\"$home_id\"}"
sleep 1
click "$center" 17 3
sleep .5
away
grab R22.20
click "$center" 169
sleep .4
DISPLAY=:99 xdotool type --delay 40 'Client: Delta'
sleep .4
grab R22.21
clips_close
sample_clip '9f2c 41d7 a08e 5b13'
sleep 1.5
clips_open
key ctrl+p
sleep .7
grab R4.10
# Remove the chosen and next clip, leaving two real text rows.
key Delete
sleep .5
key Delete
sleep .5
clips_close
kill "$terminal_pid" 2>/dev/null || true
for pair in 14:padma 15:neel; do
    desk theme "${pair#*:}"
    sleep 7
    if [[ $pair == 14:* ]]; then grab R1.34; fi
    clips_open
    grab "R4.${pair%:*}"
    clips_close
done
state Bar.clear
desk theme monsoon
