# R18: other programs' windows in the desk's theme. Sourced by tests/desk-shots.sh with STATE_SHOTS="R18":
# grab, framed, place, key, click and away, from desk-shots.sh. M11-05 and M11-06 add the frames, Files and Terminal.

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
