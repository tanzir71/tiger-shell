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
kill "$frame_terminal" "$frame_files" 2>/dev/null || true
sleep 1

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
