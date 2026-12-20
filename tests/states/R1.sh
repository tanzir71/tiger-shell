# Top bar in the 1280 x 720 disposable desk. Test native status icon lookup
# with a temporary StatusNotifierItem on systems without the hardware.
point() { DISPLAY=:99 xdotool mousemove "$1" "$2"; }
bar_size() {
    qdbus6 io.github.tanzir71.TigerShell /io/github/tanzir71/TigerShell io.github.tanzir71.TigerShell.Desk.Act look textSize "{\"id\":$1}"
    sleep 2
}
click 210 107
away
state Bar.23
sleep .8
grab R1.4
desk ui toggle toolbox
sleep 1.5
grab R1.3
desk ui toggle toolbox
kate -n </dev/null >/tmp/bar-editor.log 2>&1 &
bar_editor=$!
sleep 3
place org.kde.kate 255 95 660 375
away
grab R1.1
bar_size 150
grab R1.2
bar_size 100

traytest() {
    TIGER_DISPOSABLE_SESSION=1 python3 /src/tests/states/tray-item.py "$1" </dev/null >/tmp/status.log 2>&1 &
    preview=$!
    sleep .95
}
endtray() {
    kill "$preview" 2>/dev/null || true
    away; sleep .45
}
state Bar.clear >/dev/null
for i in 5 6 7 8 9 10 13 15 16 17 18 19; do
    traytest "$i"
    if [[ $i == 9 || $i == 10 ]]; then point 1070 17; else point 1040 17; fi; sleep 1
    grab R1.$i
    endtray
done

for i in 11 12 14 20 21 23 24 25 26 27 28 37 39 41; do
    state Bar.$i
    sleep 1.2
    case "$i" in
        11|12|14|20|21|23|24|25|26|27) point 1034 16 ;;
        41) point 1012 17 ;;
        *) away ;;
    esac
    sleep .8
    grab "R1.$i"
    away
    sleep .2
done
state Bar.clear
quiet() { qdbus6 org.kde.kglobalaccel /component/plasmashell org.kde.kglobalaccel.Component.invokeShortcut "toggle do not disturb"; }
quiet
sleep .8
point 1034 16
sleep .8
grab R1.22
quiet
away
state Bar.37
sleep .6
point 1012 17
sleep .2
grab R1.38
away
key super+alt+p
sleep .4
key Tab Tab Tab
sleep .25
grab R1.40
key Escape
kill "$bar_editor" 2>/dev/null || true
state Bar.23
dolphin --new-window "$HOME" </dev/null >/tmp/bar-files.log 2>&1 &
bar_files=$!
sleep 3
place org.kde.dolphin 288 137 710 434
away
for pair in 42:padma 43:jonaki 44:neel; do
    desk theme "${pair#*:}"
    sleep 7
    grab "R1.${pair%:*}"
done
state Bar.clear
desk theme monsoon
kill "$bar_files" 2>/dev/null || true
