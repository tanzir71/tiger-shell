# 1280 x 720 Plasma, with disposable Qt windows. Only the native task manager
# creates groups and manages windows here. No security programs are started.
dock_window() { TIGER_DISPOSABLE_SESSION=1 python3 /src/tests/states/dock-window.py "$@" </dev/null >>/tmp/dock-window.log 2>&1 & win=$!; }
point() { DISPLAY=:99 xdotool mousemove "$1" "$2"; }
drop_three() {
    DISPLAY=:99 xdotool mousemove 385 220 mousedown 1
    sleep .4
    point 389 225
    sleep .25
    for p in '406 240' '444 280' '559 352' '703 491' '835 569' '912 659' '925 680'; do point $p; sleep .15; done
    sleep .9
}
if [[ ! -f /.dockerenv ]]; then exit 1; fi
state Dock.ready
away
grab R3.5
key super+alt+p
sleep .5
key super+alt+p
sleep .5
key Right Right Right Right Right Right Right Right
sleep .4
grab R3.12
key Escape
dock_window org.kde.dolphin "Test files"
files_pid=$win
sleep 1.6
place org.kde.dolphin 266 108 311 180
state Dock.drop
drop_three
grab R3.13
DISPLAY=:99 xdotool key Escape mouseup 1
away
state Dock.send
point 926 682
sleep .5
grab R3.14
away
state Dock.missing
point 580 681
sleep .6
grab R3.15
away
state Dock.failed
sleep .55
grab R3.10
state Dock.ready
dock_window io.github.tanzir71.tigershell.toolbox "Toolbox"
box_pid=$win
sleep 1.6
grab R3.7
click 345 188
away
sleep .6
grab R3.6
kill "$box_pid" || true
dock_window io.github.tanzir71.tigershell.ingle "Project" --alert
alert_pid=$win
sleep 1.2
click 317 177
away
sleep 1.7
grab R3.11
kill "$alert_pid" || true
dock_window org.kde.konsole "Home lab"
term_pid=$win
sleep 1.8
click 127 223
point 578 681
sleep .75
grab R3.1
state Dock.watch
point 694 680
sleep .75
grab R3.2
state Dock.ready
away
dock_window org.kde.kate "Notes"
other_pid=$win
sleep 1.8
click 121 224
away
sleep .45
grab R3.3
kill "$other_pid" || true
dock_window org.kde.konsole "Router report"
group_pid=$win
sleep 1.7
grab R3.8
point 462 681
sleep .85
grab R3.16
away
kill "$group_pid" || true
sleep .6
for pair in 4:padma 18:jonaki 19:neel; do
    desk theme "${pair#*:}"
    sleep 6
    if [[ $pair != 4:* ]]; then point 694 681; sleep .65; fi
    grab "R3.${pair%:*}"
    away
done
desk theme monsoon
sleep 6
mkdir -p "$HOME/.local/share/applications"
for app in shortcut nabbit saydraft; do
    printf '[Desktop Entry]\nType=Application\nName=%s\nIcon=tiger-%s\nExec=true\n' "$app" "$app" \
        > "$HOME/.local/share/applications/test-$app.desktop"
done
kbuildsycoca6 >/tmp/extra-dock.log 2>&1
extra_pids=()
for id in firefox-esr io.github.tanzir71.tigershell.toolbox org.wireshark.Wireshark kali-burpsuite \
          io.github.tanzir71.tigershell.{watch,ingle,slate,vault,phone} test-shortcut test-nabbit test-saydraft; do
    dock_window "$id" 'Sample window'
    extra_pids+=("$win")
    sleep .4
done
sleep 2
# Keep the last row of test windows away from a dock set to dodge them.
cat >/tmp/dock-layout.js <<'JS'
let offset = 0;
for (const w of workspace.windowList()) {
    if (!w.normalWindow) continue;
    w.frameGeometry = {x: 250 + offset, y: 110 + offset, width: 320, height: 180};
    offset += 14;
}
JS
layout_id=$(qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.loadScript /tmp/dock-layout.js "dock$RANDOM")
qdbus6 org.kde.KWin "/Scripting/Script$layout_id" org.kde.kwin.Script.run
click 121 224
away
sleep 1
grab R3.17
kill "$files_pid" "$term_pid" "${extra_pids[@]}" 2>/dev/null || true
sleep 1.5
# In this image the placeholder launcher runs true. Give it a slow, inert
# stand-in so Plasma exposes its startup phase long enough to photograph.
if grep -qx 'Exec=true' /usr/share/applications/kali-burpsuite.desktop; then
    slow="$HOME/.local/share/applications/kali-burpsuite.desktop"
    sed 's|^Exec=true$|Exec=/usr/bin/sleep 5\nStartupNotify=true|' /usr/share/applications/kali-burpsuite.desktop > "$slow"
    kbuildsycoca6 >/tmp/slow-dock.log 2>&1
    sleep 1.5
    click 636 681
    away
    sleep 1
    grab R3.9
fi
state Dock.clear
