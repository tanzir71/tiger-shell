# STATE_SHOTS=R25, 1280x720. These inert Qt windows supply captions to KWin.
[[ -f /.dockerenv ]] || exit 1
point() { DISPLAY=:99 xdotool mousemove "$1" "$2"; }
newwin() {
    TIGER_DISPOSABLE_SESSION=1 python3 /src/tests/states/dock-window.py "$@" </dev/null >>/tmp/dock-window.log 2>&1 &
    win=$!
    windows25+=("$win")
    sleep 1.1
}
close25() {
    kill "${windows25[@]}" 2>/dev/null || true
    windows25=()
    sleep .7
}
switcher() {
    DISPLAY=:99 xdotool keydown Alt_L key "${2:-Tab}"
    sleep .75
    grab "$1"
    DISPLAY=:99 xdotool key Escape keyup Alt_L
    sleep .4
}
windows25=()
away
newwin org.kde.konsole Terminal
switcher R25.3
snap() {
    place org.kde.konsole 408 221 260 140
    sleep .6
    DISPLAY=:99 xdotool mousemove "$1" 236 mousedown 1 mousemove 547 230
    sleep .25
    point "$2" "$3"
    sleep .75
    grab "$4"
    DISPLAY=:99 xdotool key Escape mouseup 1
    sleep .7
    away
}
snap 468 0 209 R25.16-drag
snap 496 1279 0 R25.17-drag
close25
# Re-run that same KWin outline over a 644 x 240 sample of the session so
# compare.py can see the corners at the dimensions of the reference.
preview25() {
    local sid
    printf 'workspace.hideOutline();\n%s\n' "$1" >/tmp/outline.js
    sid=$(qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.loadScript /tmp/outline.js "outline$RANDOM")
    qdbus6 org.kde.KWin "/Scripting/Script$sid" org.kde.kwin.Script.run
    sleep .6
}
konsole --separate -p LocalTabTitleFormat=Terminal -e sleep 50 >/tmp/outline-term.log 2>&1 </dev/null &
term25=$!
sleep 3
away
place org.kde.konsole 220 270 260 140
preview25 'workspace.showOutline(280,200,328,240);'
grab R25.16
preview25 ''
place org.kde.konsole 710 240 260 140
preview25 'workspace.showOutline(596,200,328,125);'
grab R25.17
preview25 ''
kill "$term25" 2>/dev/null || true
newwin org.kde.konsole root
newwin org.kde.konsole ffuf
newwin org.kde.konsole '~/lab'
switcher R25.4 grave
close25
newwin io.github.tanzir71.tigershell.toolbox Toolbox
newwin org.kde.dolphin Captures
newwin firefox-esr 'Practice site'
newwin org.kde.konsole Terminal
newwin io.github.tanzir71.tigershell.slate 'Router notes.md'
newwin io.github.tanzir71.tigershell.toolbox Toolbox
newwin org.kde.dolphin Captures
newwin firefox-esr 'Practice site'
newwin org.kde.konsole Terminal
DISPLAY=:99 xdotool keydown Alt_L key Tab
sleep .4
DISPLAY=:99 xdotool key --repeat 6 --delay 140 Tab
sleep .8
grab R25.2
DISPLAY=:99 xdotool key Escape keyup Alt_L
kill "${windows25[@]:0:4}"
sleep 1
switcher R25.1
close25
key super+p
sleep 2
grab R25.14
key Escape
# Display Configuration, one virtual output. Increase its scale once and revert.
systemsettings kcm_kscreen >/tmp/display-configuration.log 2>&1 </dev/null &
settings25=$!
sleep 10
click 973 162
sleep .6
click 1044 690
sleep 2
grab R25.15
key Escape
sleep 2
kill "$settings25" 2>/dev/null || true
# A real workspace, three Klipper entries and a simulated phone link.
deskact25() {
    qdbus6 io.github.tanzir71.TigerShell /io/github/tanzir71/TigerShell io.github.tanzir71.TigerShell.Desk.Act "$@"
}
id25=$(qdbus6 org.kde.KWin /VirtualDesktopManager org.kde.KWin.VirtualDesktopManager.current)
deskact25 workspaces name "{\"id\":\"$id25\",\"name\":\"Home lab\"}"
for sample in one two three; do printf %s "$sample" | wl-copy; sleep .6; done
state Bar.14
sleep 2.5
# Invoke only feedback. These calls never change the hardware.
osd() { busctl --user call org.kde.plasmashell /org/kde/osdService org.kde.osdService "$@"; sleep .24; }
away
osd volumeChanged i 39
osd volumeChanged i 64; grab R25.5
osd volumeChanged i 0; grab R25.6
osd brightnessChanged i 40; grab R25.7
osd microphoneVolumeChanged i 0; grab R25.8
osd kbdLayoutChanged s "Bangla";grab R25.9
sleep 1.4; osd virtualDesktopChanged s "Home lab";grab R25.11
konsole --separate --fullscreen -e sleep 9 >/tmp/film.log 2>&1 </dev/null &
film=$!
sleep 2.5
osd volumeChanged i 64; grab R25.12
sleep 1.45; key Caps_Lock; sleep .3; grab R25.13; key Caps_Lock
kill "$film" 2>/dev/null || true
desk theme padma
sleep 10
osd volumeChanged i 64; grab R25.10
state Bar.clear
newwin io.github.tanzir71.tigershell.toolbox Toolbox
box_pid=$win
newwin org.kde.dolphin Captures
newwin firefox-esr "Practice site"
browser_pid=$win
newwin org.kde.konsole Terminal
sleep 1.3
switcher R25.18
kill "$browser_pid" "$box_pid" || true
desk theme neel
sleep 8
switcher R25.19
close25
desk theme monsoon
