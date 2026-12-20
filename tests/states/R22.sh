# R22: menus, on the whole screen. Sourced by tests/desk-shots.sh with STATE_SHOTS="R22", which gives
#   grab ID [X Y] save the screen as /out/ID.png, or 600 by 900 around X,Y and the screen as ID-screen.png
#   state ID      the service answers as that entry of tests/states/R22.json
#   key KEYS      xdotool key on the test screen          click X Y [BUTTON]   move there and click
#   away          the pointer to the right edge, where nothing opens
# A menu closes when something else takes the pointer, so each grab happens with the pointer still.
# R22.9 to R22.12 are our own drop-down lists: tests/states/R22.json. R22.7 (a menu still on its way) and
# R22.17 (VS Code, not in tiger-qa:apps) may be skipped, as M10-03 says.

function place {  # resourceClass x y width height: put that window there, in front
    printf '%s\n' 'workspace.windowList().forEach(function (w) {' \
        "  if (w.resourceClass == \"$1\") { w.frameGeometry = {x: $2, y: $3, width: $4, height: $5}; workspace.activeWindow = w; }" \
        '});' > /tmp/place.js
    local id
    id=$(qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.loadScript /tmp/place.js "place$RANDOM") || true
    qdbus6 org.kde.KWin "/Scripting/Script$id" org.kde.kwin.Script.run >/dev/null 2>&1 || true
    sleep 1.5
}
function shut { key Escape; sleep .6; away; sleep .6; }
function title_menu {  # right-click the Terminal's title bar, which place puts at 300,200
    click 520 218 3
    sleep 1.5
}

state R22.1
SHELL=/usr/bin/zsh konsole --profile TigerMonsoon >/tmp/konsole.log 2>&1 &
sleep 8
place org.kde.konsole 300 200 664 384
away
# Where everything is, for whoever moves a step: the bar, the dock and its tiles.
grab R22-desk

title_menu; grab R22.1 520 218; shut
title_menu; DISPLAY=:99 xdotool mousemove 582 242 keydown alt || true; sleep .8; grab R22.8 520 218; DISPLAY=:99 xdotool keyup alt || true; shut
click 600 420 3; sleep 1.5; grab R22.3 600 420; shut

# Near the right edge, hover More Actions. Its submenu must open to the left.
place org.kde.konsole 1060 200 360 300
click 1240 218 3; sleep 1.2; DISPLAY=:99 xdotool mousemove 1360 319; sleep 1.5; grab R22.13 1240 218; shut; shut
# Near the bottom: the terminal's menu opens upward from the pointer.
place org.kde.konsole 300 500 664 360
click 600 832 3; sleep 1.5; grab R22.14 600 832; shut
place org.kde.konsole 300 200 664 384

# The hidden clipboard widget keeps Klipper on the bus. Only the phone is simulated.
state R22.2
printf 'Home lab' | wl-copy || echo 'copy failed'
sleep .6
printf 'Tanzir' | wl-copy || echo 'copy failed'
sleep 1
desk ui toggle clips >/dev/null || echo 'clips failed'
sleep 3
grab R22-clips
click 720 158 3; sleep 1.5; grab R22.2 720 158; shut
desk ui toggle clips >/dev/null 2>&1 || true
sleep 1

# The dock: Toolbox, then Phone with no phone paired. The places are for 1440 wide; R22-desk shows the tiles.
# A tile's own actions come before Plasma's Unpin and panel controls.
state R22.5
dock_y=$((${KWIN_HEIGHT:-720} - 33))
click "${R22_TOOLBOX_X:-602}" "$dock_y" 3; sleep 1.5; grab R22.4 "${R22_TOOLBOX_X:-602}" "$dock_y"; shut; shut; sleep 1
function phone_menu {
    DISPLAY=:99 xdotool mousemove "${R22_PHONE_X:-1007}" "$dock_y"
    sleep .5
    click "${R22_PHONE_X:-1007}" "$dock_y" 3
    sleep 1.5
    grab "$1" "${R22_PHONE_X:-1007}" "$dock_y"
    shut
}
phone_menu R22-unpaired
# Simulate the change of pairing state, without contacting any device.
python3 -Es -c 'from tigershell.areas.phone import _dock_actions; _dock_actions(True)'
kbuildsycoca6 --noincremental >/tmp/paired.log 2>&1
sleep 4
phone_menu R22.5
python3 -Es -c 'from tigershell.areas.phone import _dock_actions; _dock_actions(False)'

# Words selected in a field of ours: the launcher's search field.
desk ui toggle launcher >/dev/null || echo 'launcher failed'
sleep 3
DISPLAY=:99 xdotool type --delay 20 'what is on my network' || true
key ctrl+a
sleep .5
click 500 "${R22_FIELD_Y:-180}" 3; sleep 1.5; grab R22.6 500 "${R22_FIELD_Y:-180}"; shut
key Escape
key Escape
sleep 1

# The island: one row per workspace (M11-09), then naming one.
click "$((${KWIN_WIDTH:-1280} / 2))" 17 3; sleep 1.5; grab R22.20 "$((${KWIN_WIDTH:-1280} / 2))" 17; shut

# Firefox, a GTK program: its own rows, our colours.
printf '%s\n' '<a href="#report" style="display:block;height:100vh">Read the report</a>' > /tmp/report.html
firefox-esr --no-remote --new-instance --profile "$(mktemp -d)" file:///tmp/report.html >/tmp/firefox.log 2>&1 &
firefox=$!
sleep 15
place firefox-esr 200 120 1040 640
click 700 460 3; sleep 1.5; grab R22.16 700 460; shut
kill "$firefox" 2>/dev/null || true
sleep 2

# The title bar menu in the other themes, and at 150% text.
for pair in padma:R22.18 jonaki:R22.19; do
    desk theme "${pair%%:*}" >/dev/null || echo "theme failed ${pair%%:*}"
    sleep 6
    place org.kde.konsole 300 200 664 384
    title_menu; grab "${pair#*:}" 520 218; shut
done
desk theme monsoon >/dev/null || echo 'theme failed monsoon'
python3 -Es -c 'import asyncio
from tigershell.cli import Request, encode, invoke
print(asyncio.run(invoke(Request("Act", ("look", "textSize", encode({"id": 150})), 3))))' || echo 'text size failed'
sleep 6
place org.kde.konsole 300 200 664 384
click 600 420 3; sleep 1.5; grab R22.15 600 420; shut
python3 -Es -c 'import asyncio
from tigershell.cli import Request, encode, invoke
asyncio.run(invoke(Request("Act", ("look", "textSize", encode({"id": 100})), 3)))' || true
sleep 3
