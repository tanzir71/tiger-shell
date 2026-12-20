# R18: other programs' windows in the desk's theme. Sourced by tests/desk-shots.sh with STATE_SHOTS="R18":
# grab, framed, place, key, click and away, from desk-shots.sh.

# R18.7 is the old decoration. Run with FRAME_BASELINE=1 and the previous
# desk/plasma/aurorae directory mounted over that path for the before shot.
mkdir -p "$HOME/Home lab"
printf '# Devices\n' > "$HOME/Home lab/Devices.md"
dolphin --new-window "$HOME/Home lab" >/tmp/frame-files.log 2>&1 &
frame_files=$!
konsole --separate --workdir "$HOME/Home lab" >/tmp/frame-terminal.log 2>&1 &
frame_terminal=$!
sleep 5
place org.kde.dolphin 254 208 420 190
place org.kde.konsole 698 208 420 190
away
sleep .5
if [[ ${FRAME_BASELINE:-} == 1 ]]; then
    grab R18.7
    return
fi
grab R18.8
desk theme padma >/dev/null || echo 'theme failed padma'
sleep 5
grab R18.9
desk theme monsoon >/dev/null || echo 'theme failed monsoon'
sleep 5
place org.kde.konsole 698 208 372 190
grab R18.1
click 422 225
away
sleep .6
grab R18.2
click 792 225
sleep .4
DISPLAY=:99 xdotool mousemove 1020 226
sleep .09
grab R18.3
away
sleep .6
DISPLAY=:99 xdotool mousemove 1048 226
sleep .09
grab R18.4
click 1020 226
away
sleep 1.2
grab R18.5
DISPLAY=:99 xdotool mousemove 450 55 click --repeat 2 --delay 85 1
away
sleep 1
frame_folder=evidence-2026-12-20-archive-of-the-previous-router-update.bin
mkdir -p "$HOME/Home lab/$frame_folder"
DISPLAY=:99 xdotool type --delay 18 "cd $frame_folder"
key Return
sleep 2.5
key ctrl+l
sleep .5
grab R18.6
mkdir -p "$HOME/Home lab/Notes"
touch "$HOME/Home lab/Router report.md" "$HOME/Home lab/router-update.bin"
cp /usr/share/icons/hicolor/256x256/apps/tiger-slate.png "$HOME/Home lab/network-map.png"
place org.kde.dolphin 340 180 760 420
click 620 285
away
sleep .4
grab R18.10
key ctrl+1
sleep .8
key ctrl+a
away
sleep .4
grab R18.11
key ctrl+2
key ctrl+l
DISPLAY=:99 xdotool type --delay 10 "$HOME/Home lab/Notes"
key Return
place org.kde.dolphin 340 180 760 360
away
grab R18.12
place org.kde.konsole 340 180 760 220
DISPLAY=:99 xdotool type --delay 12 'cd ..'
key Return
sleep .4
key ctrl+l
DISPLAY=:99 xdotool type --delay 12 missing-demo
key Return
sleep .4
grab R18.15
place org.kde.konsole 340 180 760 300
DISPLAY=:99 xdotool type --delay 15 'sleep 3'
key Return
key ctrl+shift+t
sleep 3.5
DISPLAY=:99 xdotool type --delay 12 'seq 1 120'
key Return
sleep .5
DISPLAY=:99 xdotool type --delay 12 'printf "%s\n" "Notes ready"'
key Return
sleep .5
DISPLAY=:99 xdotool mousemove 355 389 mousedown 1 mousemove --sync 487 407 mouseup 1
sleep .2
grab R18.13
key shift+Left
sleep .5
grab tab-return
kill "$frame_terminal" "$frame_files" 2>/dev/null || true
sleep 1
desk theme padma >/dev/null
sleep 4
konsole --separate --workdir "$HOME/Home lab" >/tmp/padma.log 2>&1 &
frame_terminal=$!
sleep 2
place org.kde.konsole 340 180 760 160
mkdir -p "$HOME/Downloads"
touch "$HOME/Downloads/router-update.bin"
frame_recipe() {
    qdbus6 io.github.tanzir71.TigerShell /io/github/tanzir71/TigerShell io.github.tanzir71.TigerShell.Desk.Act recipes "$1" "$2"
}
recipe_args='{"id":"is-this-download-genuine","value":"/home/builder/Downloads/router-update.bin"}'
preview=$(frame_recipe preview "$recipe_args")
reviewed=$(python3 -c 'import json,sys; print(json.dumps(dict(json.loads(sys.argv[1]),line=json.loads(sys.argv[2])["line"])))' "$recipe_args" "$preview")
frame_recipe put "$reviewed"
away
sleep .5
grab R18.16
key Left
sleep .3
grab recipe-hint-gone
key ctrl+u
kill "$frame_terminal" 2>/dev/null || true
desk theme monsoon >/dev/null
sleep 4

# R18.17: Kate with a short script and a second document, in the widget theme from M10-05.
mkdir -p "$HOME/Home lab"
printf 'import ipaddress\n\nnet = ipaddress.ip_network("192.168.1.0/24")\nprint(net.num_addresses)\n' \
    > "$HOME/Home lab/notes.py"
printf '# Devices\n' > "$HOME/Home lab/Devices.md"
kate -n "$HOME/Home lab/notes.py" "$HOME/Home lab/Devices.md" >/tmp/kate.log 2>&1 &
sleep 10
place org.kde.kate 340 160 760 340
key ctrl+Page_Up
click 600 450
key ctrl+End
away
sleep 1
framed R18.17 notes.py 24 20 808 384
pkill -9 -x kate || true
sleep 1

# A fresh Kate window should have a document. Check the caller of the dialog
# as well as its appearance so the native KDE fallback cannot mask a missing portal.
dbus-monitor --session "type='method_call',interface='org.freedesktop.portal.FileChooser'" > /tmp/r18-portal.log 2>&1 &
portal_monitor=$!
kate -n >/tmp/r18-editor.log 2>&1 &
editor=$!
sleep 4
place org.kde.kate 340 180 760 400
grab kate-untitled
for shortcut in ctrl+o ctrl+shift+s; do
    key "$shortcut"
    sleep 1.5
    grab "kate-$shortcut"
    key Escape
    sleep .5
done
kill "$editor" 2>/dev/null || true
printf '%s\n' '<!doctype html><meta charset="utf-8"><title>Maker’s downloads</title>' >/tmp/downloads.html
firefox-esr --no-remote --new-instance --profile "$(mktemp -d)" file:///tmp/downloads.html >/tmp/r18-browser.log 2>&1 &
browser=$!
sleep 10
place firefox-esr 340 180 760 400
away
sleep .5
grab R18.18
key ctrl+o
sleep 1.5
grab browser-open
key Escape
sleep .5
key ctrl+s
sleep 1.5
place org.freedesktop.impl.portal.desktop.kde 340 180 760 362
away
grab R18.19
key Escape
kill "$portal_monitor" "$browser" 2>/dev/null || true
for method in OpenFile SaveFile; do
    [[ $(grep -c "member=$method" /tmp/r18-portal.log) -ge 2 ]] || echo "Missing portal request: $method"
done
