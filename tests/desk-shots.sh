#!/bin/bash
# Starts the desk inside a disposable container (Plasma on a virtual screen, software rendering) and takes
# the pictures that tests/PARITY.md compares with handover/design/desk/. How to run it is in that file.
#   PLASMA_SHOTS="monsoon padma"  the whole screen: desk, control centre, clipboard, launcher, then X-ray,
#                                 arranged windows, login and lock in Monsoon
#   THEME_SHOTS="100 150"         every desk window and its states in each theme (tests/theme-windows.py)
#   STATE_SHOTS="R22 R7"          every state a sheet of pictures draws: tests/states/R22.sh on the whole
#                                 screen, tests/states/R7.json in our windows. handover/refine/COMPARE.md
#   STATE_ONLY="R22.9 R27.1"      with STATE_SHOTS: only these pictures of our windows, and no whole-screen steps
set -eu
test -f /.dockerenv
cd /src/desk
if (( EUID == 0 )); then
    install -Dm0644 apps/*.desktop -t /usr/share/applications
    install -Dm0644 plasma/config/tiger-shell.js -t /etc/firefox-esr
    install -Dm0644 plasma/menus/tiger-file.desktop -t /usr/share/kio/servicemenus
    install -Dm0644 plasma/menus/sessionui.rc -t /usr/share/kxmlgui5/konsole
    install -Dm0644 apps/kglobalaccel/*.desktop -t /usr/share/kglobalaccel
    printf '%s\n' '#!/bin/bash' 'cd /src/desk' 'exec /usr/bin/python3 -Es -m tigershell.cli "$@"' > /usr/bin/desk
    chmod 755 /usr/bin/desk
    cp -r plasma/tigershell /usr/share/plasma/
    install -Dm0644 ui/kit/ActionMenu.qml ui/kit/Notice.qml ui/kit/Sizing.js -t /usr/share/plasma/tigershell
    for widget in plasma/plasmoids/*; do
        cp -r "$widget" "/usr/share/plasma/plasmoids/io.github.tanzir71.tigershell.${widget##*/}"
    done
    if [[ " ${STATE_SHOTS:-} " == *" R23 "* ]]; then
        # Replace hardware providers only in this isolated screenshot session.
        cp /src/tests/states/WifiSource.qml /usr/share/plasma/plasmoids/io.github.tanzir71.tigershell.network/contents/ui/
        cp /src/tests/states/Charge.qml /usr/share/plasma/plasmoids/io.github.tanzir71.tigershell.power/contents/ui/
        cp /src/tests/states/Radio.qml /usr/share/plasma/plasmoids/io.github.tanzir71.tigershell.bluetooth/contents/ui/
    fi
    if [[ ${DESK_DEBUG:-} ]]; then
        sed -i 's|^    signal changed(string area)|    Timer { running: true; interval: 4000; repeat: true; onTriggered: console.warn("TIGERDEBUG", K.Theme.textColor, K.Theme.backgroundColor, bridge.ink, bridge.raised, bridge.parent, bridge.Window.window) }\n&|' /usr/share/plasma/tigershell/Desk.qml
        if [[ $DESK_DEBUG == visible ]]; then sed -i 's/^    visible: false$/    visible: true/' /usr/share/plasma/tigershell/Desk.qml; fi
        grep -n TIGERDEBUG /usr/share/plasma/tigershell/Desk.qml | cut -c1-80
    fi
    mkdir -p /usr/share/kwin/{scripts,tabbox,outline} /usr/share/plasma/look-and-feel
    cp -r plasma/tabbox/tiger /usr/share/kwin/tabbox/io.github.tanzir71.tigershell.switcher
    cp -r plasma/outline /usr/share/kwin/outline/io.github.tanzir71.tigershell
    cp -r plasma/look-and-feel /usr/share/plasma/look-and-feel/io.github.tanzir71.tigershell.desktop
    shell_theme=/usr/share/plasma/shells/io.github.tanzir71.tigershell.desktop
    install -Dm0644 plasma/lock/metadata.json "$shell_theme/metadata.json"
    install -Dm0644 plasma/look-and-feel/contents/lockscreen/LockScreen.qml sddm/tiger-shell/Greeter.qml \
        -t "$shell_theme/contents/lockscreen"
    # The SDDM session model only enumerates Wayland when this directory exists.
    if [[ " ${STATE_SHOTS:-} " == *" R17 "* ]]; then mkdir -p /dev/dri; fi
    for script in plasma/kwin/*; do
        cp -r "$script" "/usr/share/kwin/scripts/io.github.tanzir71.tigershell.${script##*/}"
    done
    ln -s /src/desk /usr/share/tigershell
    sh plasma/config/browser-policy.sh install
    ln -s /src/desk /usr/lib/tigershell
    for theme in themes/out/*; do
        install -Dm0644 "$theme"/*.colors -t /usr/share/color-schemes
        install -Dm0644 "$theme"/*.colorscheme "$theme"/*.profile -t /usr/share/konsole
        cp -r "$theme"/plasma/* /usr/share/plasma/desktoptheme/
        mkdir -p /usr/share/Kvantum
        cp -r "$theme"/kvantum/* /usr/share/Kvantum/
        install -Dm0644 "$theme"/*.theme -t /usr/share/org.kde.syntax-highlighting/themes
    done
    cp -r icons/TigerShell* /usr/share/icons/
    install -Dm0644 ../docs/assets/brand/tiger-shell.svg /usr/share/icons/hicolor/scalable/apps/tiger-shell.svg
    # As desk/install.sh does: window frames, app tiles and the session environment.
    mkdir -p /usr/share/aurorae/themes
    cp -r plasma/aurorae/* /usr/share/aurorae/themes/
    for app in toolbox watch ingle slate phone; do
        install -Dm0644 "icons/$app.png" "/usr/share/icons/hicolor/256x256/apps/tiger-$app.png"
    done
    install -Dm0644 plasma/config/tiger-shell.sh /etc/xdg/plasma-workspace/env/tiger-shell.sh
    # The terminal hook, loaded last from ~/.zshrc as activation.py adds it.
    install -Dm0644 shell/tiger.zsh /etc/zsh/zshrc.d/tiger.zsh
    printf '\n# Tiger Shell: editable terminal lines\n[[ -r /etc/zsh/zshrc.d/tiger.zsh ]] && source /etc/zsh/zshrc.d/tiger.zsh\n' >> /home/builder/.zshrc
    # Wireshark and Burp are on the stick, not in this image. Their launchers name the same icons.
    for pair in 'org.wireshark.Wireshark:Wireshark' 'kali-burpsuite:Burp Suite'; do
        id=${pair%%:*}
        [[ -f /usr/share/applications/$id.desktop ]] || printf '%s\n' '[Desktop Entry]' 'Type=Application' \
            "Name=${pair#*:}" 'Exec=true' "Icon=$id" > "/usr/share/applications/$id.desktop"
    done
    gtk-update-icon-cache -q /usr/share/icons/hicolor 2>/dev/null || true
    install -Dm0644 fonts/*.ttf -t /usr/share/fonts/truetype/tigershell
    mkdir -p /run/dbus
    dbus-daemon --system --fork
    exec runuser -u builder -- dbus-run-session -- bash /panel.sh
fi
export KWIN_SCREENSHOT_NO_PERMISSION_CHECKS=1
# Plasma reads Places before the first-login service runs.
if [[ ! -e $HOME/.local/share/user-places.xbel ]]; then
    install -Dm0600 plasma/config/user-places.xbel -t "$HOME/.local/share"
fi
kwriteconfig6 --file kscreenlockerrc --group Daemon --key Autolock false
backend=--virtual
if [[ ${PLASMA_SHOTS:-}${STATE_SHOTS:-} ]]; then
    # KWin draws into an Xvfb window, so the whole composited desk can be read from the X root.
    Xvfb :99 -screen 0 "${KWIN_WIDTH:-1280}x${KWIN_HEIGHT:-720}x24" -nolisten tcp >/tmp/xvfb.log 2>&1 &
    sleep 2
    backend='--x11-display :99 --scale 1'
fi
source <(head -20 /session.sh | sed -e 's/--no-lockscreen //' -e "s/--virtual/$backend/" -e "s/--width 1280 --height 720/--width ${KWIN_WIDTH:-1280} --height ${KWIN_HEIGHT:-720}/")
source plasma/config/tiger-shell.sh
function showlogs {
    for log in /tmp/{kwin,plasma,service,ui}.log; do
        if [[ -f $log ]]; then
            echo "$log"
            grep -Ei 'tiger|^error|[a-z]Error:|Traceback|\.qml:|Failed to start|SIGSEGV' "$log" | cut -c1-250 | tail -22
        fi
    done
}
trap showlogs EXIT
kbuildsycoca6 > /tmp/sycoca 2>&1
/usr/lib/x86_64-linux-gnu/libexec/kactivitymanagerd >/tmp/activity 2>&1 &
timeout 15 gdbus wait --session org.kde.ActivityManager
kded6 >/tmp/kded 2>&1 &
plasmashell >/tmp/plasma.log 2>&1 &
timeout 25 gdbus wait --session org.kde.plasmashell
if ! timeout 2 gdbus wait --session org.kde.kglobalaccel; then
    /usr/lib/x86_64-linux-gnu/libexec/kglobalacceld >/tmp/accel 2>&1 &
    timeout 6 gdbus wait --session org.kde.kglobalaccel
fi
states_env=''
if [[ ${STATE_SHOTS:-} ]]; then
    # The service answers what tests/states/*.json answers once a step chooses a picture (state R22.2).
    states_env='TIGER_STATES=/src/tests/states '
fi
if [[ ${STATE_SHOTS:-}${TYPE_QA:-} ]]; then
    # Pictures open Welcome on purpose. A first-run panel steals the editor's keyboard focus.
    mkdir -p ~/.local/share/tigershell
    touch ~/.local/share/tigershell/welcome-shown
fi
source <(sed -n '21,28p' /session.sh | sed "s|^python3 -Es -m tigershell.service_main|${states_env}&|")
function desk { python3 -Es -m tigershell.cli "$@"; }
if [[ -f /integration.sh ]]; then
    TIGER_DISPOSABLE_SESSION=1 bash /integration.sh
    exit
fi
function panels { qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript 'print(JSON.stringify(panels().map(function(p){return [p.location,p.floating,p.floatingApplets]})))'; qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript 'print(JSON.stringify(panels().map(function(p){return [p.location,p.widgets().map(function(w){return w.type;})]})))'; }
qdbus6 org.kde.plasmashell /PlasmaShell | grep -iE 'layout|script'
qdbus6 org.kde.kglobalaccel /kglobalaccel | grep -iE 'shortcutkeys|globalshortcutsbykey'
qdbus6 org.kde.kglobalaccel | grep -E 'tiger|konsole|dolphin|ksmserver'
function keys { python3 -Es - <<'PY'
import asyncio,json
from dbus_fast.aio import MessageBus
from tigershell.shortcuts import _call,_ACCEL,_MAP
from PySide6.QtGui import QKeySequence
async def inspect():
    bus=await MessageBus().connect()
    for label,(component,action) in json.loads(_MAP.read_text()).items():
        key=[QKeySequence.fromString(label)[0].toCombined(),0,0,0]
        owners,=await _call(bus,*_ACCEL,'globalShortcutsByKey','(ai)(i)',[[key],[0]])
        print(label,[(info[2],info[0],key[0] in info[7]) for info in owners])
        if label=='Meta+L':
            print((await _call(bus,*_ACCEL,'allActionsForComponent','as',[[component,'','','']]))[0][:6])
    bus.disconnect()
asyncio.run(inspect())
PY
}
keys
panels
if [[ ${PLASMA_SHOTS:-}${STATE_SHOTS:-} ]]; then
    # The packaged first login (packaging/debian/first-login.sh), after Plasma has started with stock settings.
    python3 -Es -m tigershell.appearance defaults || echo defaults-failed
fi
desk setup || echo setup-failed
if [[ ${STATE_SHOTS:-} ]]; then
    desk theme monsoon >/dev/null || echo first-theme-failed
    cat > /tmp/grab.py <<'PY'
import sys
from PySide6.QtGui import QGuiApplication
app = QGuiApplication(sys.argv)
image = app.primaryScreen().grabWindow(0)
if not image.save(sys.argv[1]):
    sys.exit("could not save " + sys.argv[1])
PY
    # For the steps in tests/states/R*.sh: grab R22.1 saves the whole screen as /out/R22.1.png. With the
    # place the step clicked, grab R22.1 520 218 keeps the screen as R22.1-screen.png and saves 600 by 900
    # around that place as R22.1.png, where compare.py finds a small menu at once. state R22.2 makes the
    # service answer as that picture in tests/states/R22.json.
    function grab {
        if ! DISPLAY=:99 QT_QPA_PLATFORM=xcb python3 /tmp/grab.py "/out/$1.png" 2>/dev/null; then
            echo "grab failed $1"
            return 0
        fi
        if [[ ${2:-} ]]; then
            python3 -c 'import sys
from PIL import Image
name, x, y = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
screen = Image.open(f"/out/{name}.png")
screen.save(f"/out/{name}-screen.png")
left, top = min(max(0, x - 100), max(0, screen.width - 600)), min(max(0, y - 450), max(0, screen.height - 900))
screen.crop((left, top, left + 600, top + 900)).save(f"/out/{name}.png")
print(f"{name}: the click is at {x - left},{y - top} in it. A menu opens there: compare.py {name} OUT/{name}.png --at {x - left + 1},{y - top + 1}")' "$1" "$2" "$3" || echo "crop failed $1"
        fi
        echo "grabbed $1"
    }
    function place {  # resourceClass x y width height: put that window there, in front
        printf '%s\n' 'workspace.windowList().forEach(function (w) {' \
            "  if (w.resourceClass == \"$1\") { w.frameGeometry = {x: $2, y: $3, width: $4, height: $5}; workspace.activeWindow = w; }" \
            '});' > /tmp/place.js
        local id
        id=$(qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.loadScript /tmp/place.js "place$RANDOM") || true
        qdbus6 org.kde.KWin "/Scripting/Script$id" org.kde.kwin.Script.run >/dev/null 2>&1 || true
        sleep 1.5
    }
    function framed {  # id caption x y width height: grab, then cut the screen so the window whose caption starts
        # with that text sits where the picture has it: x,y into a picture width by height
        grab "$1"
        printf '%s\n' 'workspace.windowList().forEach(function (w) {' \
            "  if (w.caption.indexOf(\"$2\") === 0) print(\"FRAME $1\", w.frameGeometry.x, w.frameGeometry.y);" \
            '});' > /tmp/frame.js
        local id
        id=$(qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.loadScript /tmp/frame.js "frame$RANDOM") || true
        qdbus6 org.kde.KWin "/Scripting/Script$id" org.kde.kwin.Script.run >/dev/null 2>&1 || true
        sleep .8
        local at
        at=$(grep -a "FRAME $1 " /tmp/kwin.log | tail -1 | sed "s/.*FRAME $1 //")
        if [[ -z $at ]]; then
            echo "no window called $2 for $1"
            return 0
        fi
        python3 -c 'import sys
from PIL import Image
name, fx, fy, x, y, w, h = sys.argv[1], *map(float, sys.argv[2:])
screen = Image.open(f"/out/{name}.png")
screen.save(f"/out/{name}-screen.png")
left, top = round(fx - x), round(fy - y)
screen.crop((left, top, left + int(w), top + int(h))).save(f"/out/{name}.png")
print(f"{name}: the window is at {fx:g},{fy:g} on the screen")' "$1" $at "$3" "$4" "$5" "$6" || echo "crop failed $1"
    }
    function state { python3 -Es -c 'import asyncio, json, sys
from tigershell.cli import Request, invoke
print(asyncio.run(invoke(Request("Act", ("states", "use", json.dumps({"id": sys.argv[1]})), 3))))' "$1" || echo "state failed $1"; }
    function key { DISPLAY=:99 xdotool key "$@" 2>/dev/null || echo "key failed $*"; }
    function click { DISPLAY=:99 xdotool mousemove "$1" "$2" click "${3:-1}" 2>/dev/null || echo "click failed $*"; }
    function away { DISPLAY=:99 xdotool mousemove "$((${KWIN_WIDTH:-1280} - 1))" "$((${KWIN_HEIGHT:-720} / 2))" 2>/dev/null || true; }
    export STATES_DISPLAY=:99
    sleep 4
    away
    windows=()
    for sheet in $STATE_SHOTS; do
        [[ -f /src/tests/states/$sheet.sh && -z ${STATE_ONLY:-} ]] && source "/src/tests/states/$sheet.sh"
        [[ -f /src/tests/states/$sheet.json ]] && windows+=("$sheet")
        [[ -f /src/tests/states/$sheet.sh || -f /src/tests/states/$sheet.json ]] || echo "No tests/states/$sheet.json or .sh"
    done
    if (( ${#windows[@]} )); then
        kill "$ui"
        for sheet in "${windows[@]}"; do
            only=()
            for id in ${STATE_ONLY:-}; do [[ $id == "$sheet".* ]] && only+=("$id"); done
            [[ ${STATE_ONLY:-} && ${#only[@]} -eq 0 ]] && continue
            TIGER_DISPOSABLE_SESSION=1 python3 -Es /src/tests/theme-windows.py --states "$sheet" /out "${only[@]}"
        done
    fi
    exit
fi
if [[ ${PLASMA_SHOTS:-} ]]; then
    desk theme monsoon >/dev/null || echo first-theme-failed
    sleep 3
    SHELL=/usr/bin/zsh konsole --profile TigerMonsoon >/tmp/konsole.log 2>&1 &
    dolphin "$HOME" >/tmp/dolphin.log 2>&1 &
    sleep 8
    qdbus6 org.kde.KWin /KWin org.kde.KWin.supportInformation 2>&1 | grep -iE 'compositing|alpha|decoration|plugin|theme|border|shadow|qpainter|opengl' | head -30
    printf '%s\n' 'workspace.windowList().forEach(function (w) { print("WIN", w.caption, "|", w.resourceClass, "|", w.desktopFileName, "|", w.skipTaskbar, w.normalWindow, w.frameGeometry.x, w.frameGeometry.y, w.frameGeometry.width, w.frameGeometry.height, w.noBorder); });' > /tmp/windows.js
    sid=$(qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.loadScript /tmp/windows.js tigerwindows)
    qdbus6 org.kde.KWin "/Scripting/Script$sid" org.kde.kwin.Script.run 2>/dev/null || qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.start
    sleep 1
    grep -a 'WIN' /tmp/kwin.log | cut -c1-200
    cat ~/.local/state/konsolestaterc ~/.local/state/dolphinstaterc 2>&1 | cut -c1-80
    grep -iE 'aurorae|decoration' /tmp/kwin.log | sort | uniq -c | head -8
    # The first-run welcome opens behind the apps; the desk picture has none.
    desk ui toggle welcome >/dev/null || echo 'welcome toggle failed'
    sleep 2
    # Where 1.1 puts Terminal and 1.2 puts Files, so the pictures compare at the same place.
    printf '%s\n' 'workspace.windowList().forEach(function (w) {' \
        '  if (w.resourceClass == "org.kde.konsole") w.frameGeometry = {x: 88, y: 124, width: 664, height: 384};' \
        '  if (w.resourceClass == "org.kde.dolphin") { w.frameGeometry = {x: 432, y: 404, width: 960, height: 396}; workspace.activeWindow = w; }' \
        '});' > /tmp/place.js
    place=$(qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.loadScript /tmp/place.js tigerplace)
    qdbus6 org.kde.KWin "/Scripting/Script$place" org.kde.kwin.Script.run 2>/dev/null || true
    sleep 2
    cat > /tmp/grab.py <<'PY'
import sys
from PySide6.QtGui import QGuiApplication
app = QGuiApplication(sys.argv)
image = app.primaryScreen().grabWindow(0)
if not image.save(sys.argv[1]):
    sys.exit("could not save " + sys.argv[1])
PY
    function grab { DISPLAY=:99 QT_QPA_PLATFORM=xcb python3 /tmp/grab.py "/out/$1.png" 2>/dev/null || echo "grab failed $1"; }
    grep -iE 'compositing|opengl|egl|qpainter' /tmp/kwin.log | head -4
    label="${KWIN_WIDTH:-1280}x${KWIN_HEIGHT:-720}"
    if [[ ${THEME_LOOP:-} ]]; then
        for round in 1 2 3 4; do
            for theme in padma monsoon; do
                desk theme "$theme" >/dev/null || echo "theme failed $theme"
                sleep "${THEME_LOOP}"
                grab loop
                echo "round $round $theme bar $(python3 -c 'from PIL import Image; print(Image.open("/out/loop.png").convert("RGB").getpixel((300, 10)))' 2>/dev/null || echo '?')"
            done
        done
        exit
    fi
    DISPLAY=:99 xdotool mousemove "$((${KWIN_WIDTH:-1280} - 1))" "$((${KWIN_HEIGHT:-720} / 2))" 2>/dev/null || true
    for theme in ${PLASMA_SHOTS}; do
        desk theme "$theme" --json | python3 -c 'import json,sys; d=json.load(sys.stdin); print("theme", d.get("ok"), d.get("message","")[:200], d.get("failed", {}))' || echo "theme failed $theme"
        echo "plasmarc: $(kreadconfig6 --file plasmarc --group Theme --key name) colours: $(kreadconfig6 --file kdeglobals --group General --key ColorScheme) shell: $(qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript 'print(theme)' 2>&1)"
        sleep 6
        grab "$label-$theme-desk"
        for w in control clips launcher; do
            desk ui toggle "$w" >/dev/null || echo "failed $w"
            if [[ $w == control ]]; then sleep 14; else sleep 4; fi
            grab "$label-$theme-$w"
            desk ui toggle "$w" >/dev/null || true
            sleep 1
        done
    done
    desk theme monsoon >/dev/null || echo 'theme failed monsoon'
    sleep 6
    # 1.2: ask for the panel. Bare "desk xray" only reads the switch for the control registry.
    desk xray on >/dev/null || echo 'xray failed'
    sleep 5
    grab "$label-monsoon-xray-open"
    DISPLAY=:99 xdotool key Escape 2>/dev/null || true
    sleep 1
    # 1.4: three windows, then the arrange key.
    kate -n >/tmp/kate.log 2>&1 &
    sleep 10
    qdbus6 org.kde.kglobalaccel /component/kwin org.kde.kglobalaccel.Component.invokeShortcut 'Tiger Shell Arrange' \
        || echo 'arrange failed'
    sleep 3
    grab "$label-monsoon-arranged"
    # 6.2: the login screen in SDDM's test mode, then Plasma's own lock screen.
    cp -r /src/desk/sddm/tiger-shell /tmp/sddm-theme
    DISPLAY=:99 QT_QPA_PLATFORM=xcb sddm-greeter-qt6 --test-mode --theme /tmp/sddm-theme >/tmp/sddm.log 2>&1 &
    greeter=$!
    sleep 10
    grab "$label-monsoon-login"
    kill "$greeter" 2>/dev/null || true
    grep -iE 'error|warning|qml' /tmp/sddm.log | cut -c1-200 | head -8
    /usr/lib/x86_64-linux-gnu/libexec/kscreenlocker_greet --testing >/tmp/lock.log 2>&1 &
    locker=$!
    sleep 10
    grab "$label-monsoon-lock"
    kill "$locker" 2>/dev/null || true
    grep -iE 'error|qml' /tmp/lock.log | cut -c1-200 | head -6
    panels
    grep -iE 'xray|tigershell|desktoptheme|qml' /tmp/plasma.log | sort | uniq -c | sort -rn | cut -c1-260 | head -25
    exit
fi
if [[ ${THEME_SHOTS:-} ]]; then
    kill "$ui"
    bash plasma/config/defaults.sh "$HOME/.config"
    for size in $THEME_SHOTS; do
        TIGER_DISPOSABLE_SESSION=1 python3 -Es /src/tests/theme-windows.py /out "${KWIN_WIDTH:-1280}x${KWIN_HEIGHT:-720}" "$size"
    done
    exit
fi
if [[ ${SHOT_TEST:-} ]]; then
    grep -i screenshot /tmp/kwin.log | head -3
    desk ui toggle launcher || true
    sleep 6
    for method in CaptureActiveScreen CaptureArea CaptureWorkspace; do
        SHOT_METHOD=$method timeout 30 python3 -Es /shot.py "/out/$method.png" || echo "shot failed $method"
    done
    grep -iE 'screenshot|ScreenShot' /tmp/kwin.log | tail -5
    dir=$(find /tmp -maxdepth 1 -type d -newer /session.sh -name 'kwin_wayland*' -o -maxdepth 1 -type d -name '*-??????' 2>/dev/null | head -5)
    echo "dirs: $dir"
    find /tmp -name '*.png' -newer /tmp/kwin.log 2>/dev/null | sort -V | tail -3
    latest=$(find /tmp -name '*.png' -newer /tmp/kwin.log 2>/dev/null | sort -V | tail -1)
    [[ -n $latest ]] && cp "$latest" /out/launcher.png
    exit
fi
if [[ ${MENU_TEST:-} ]]; then
    echo "GTK_MODULES=${GTK_MODULES:-}"
    GDK_BACKEND=wayland timeout 40 python3 /gtkmenu.py || echo 'gtk check failed'
    GTK_MODULES= GDK_BACKEND=wayland timeout 40 python3 /gtkmenu.py || echo 'gtk check failed'
    kate -n >/tmp/kate.log 2>&1 &
    app=$!
    sleep 15
    echo "Kate menu: $(gdbus introspect --session --dest "org.kde.kate-$app" --object-path /MenuBar 2>&1 | grep -c com.canonical.dbusmenu)"
    kill $app
    exit
fi
if [[ ${TEST_THEME:-} ]]; then
    cd "$HOME"
    wall='print(JSON.stringify(desktops().map(function(d){d.currentConfigGroup=["Wallpaper","org.kde.image","General"];return [d.id,d.wallpaperPlugin,d.readConfig("Image","")];})))'
    kwriteconfig6 --file kdeglobals --group Icons --key Theme breeze-dark
    kwriteconfig6 --file konsolerc --group 'Desktop Entry' --key DefaultProfile Original.profile
    printf 'window { margin: 1px; }\n' | install -D -m 0600 /dev/stdin .config/gtk-3.0/gtk.css
    cp -r .config start
    echo "Wallpaper before: $(qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$wall")"
    /usr/bin/desk theme padma --json || echo theme-failed
    /usr/bin/desk theme monsoon --json || echo theme-failed
    echo "Wallpaper themed: $(qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$wall")"
    python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print(len(d["keys"]), "keys", d["gtk"], d["wallpaper"])' .local/share/tigershell/appearance.json
    kwriteconfig6 --file konsolerc --group 'Desktop Entry' --key DefaultProfile Mine.profile
    /usr/bin/desk setup --undo || echo undo-failed
    echo "Wallpaper restored: $(qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$wall")"
    for f in kdeglobals kwinrc plasmarc konsolerc kscreenlockerrc Kvantum/kvantum.kvconfig katerc gtk-3.0/gtk.css gtk-4.0/gtk.css; do
        echo "=== $f"
        diff -u "start/$f" ".config/$f" 2>&1 | grep -E '^[-+][a-zA-Z@\\[]|^diff|No such' | head -20 || true
    done
    ls .config/gtk-3.0 .local/share/tigershell
    exit
fi
keys
panels
desk loadout show || echo loadout-failed
for switch in xray screen.night notifications.quiet; do
    echo "Switch $switch"
    desk get "$switch" || true
    desk set "$switch" on || true
    desk get "$switch" || true
    desk undo || true
    desk get "$switch" || true
done
for w in clips control launcher cheats capture connections watch arrivals stick welcome toolbox look phone; do
    desk ui toggle "$w" || echo "failed $w"
done
if command -v gtk3-demo >/dev/null; then
    GDK_BACKEND=wayland WAYLAND_DEBUG=client gtk3-demo-application >/tmp/gtk3.log 2>&1 &
    gtk=$!
    timeout 5 gdbus wait --session org.gtk.Demo || true
    grep -iE 'set_dbus_properties|appmenu|menubar|ERROR' /tmp/gtk3.log | head -10 || true
    grep libappmenu /proc/$gtk/maps | cut -d/ -f7- | sort -u || true
    qdbus6 com.canonical.AppMenu.Registrar /com/canonical/AppMenu/Registrar || true
    kill "$gtk" || true
fi
if command -v code-oss >/dev/null; then
    timeout 15 env WAYLAND_DEBUG=client code-oss --ozone-platform=wayland --disable-gpu --disable-extensions --user-data-dir=/tmp/editor --wait > /tmp/editor.log 2>&1 || true
    grep -iE 'set_dbus_properties|appmenu|menubar|FATAL|ERROR|sandbox|set_title' /tmp/editor.log | cut -c1-190 | tail -12 || true
fi
qdbus6 org.freedesktop.ScreenSaver /ScreenSaver GetActive || true
qdbus6 org.freedesktop.portal.Desktop /org/freedesktop/portal/desktop | grep -E 'Clipboard|RemoteDesktop.*SelectDevices|GlobalShortcuts.*BindShortcuts' || true
for a in io.github.tanzir71.tigershell org.kde.kdeconnect.daemon; do
    python3 -Es -m tigershell.portal allow "$a" && python3 -Es -m tigershell.portal remove "$a" && echo "Portal round trip: $a" || echo 'portal failed'
done
grep -E 'tiger|^_launch=' ~/.config/kglobalshortcutsrc || true
desk setup --undo || echo undo-failed
keys
panels
kill "$ui" "$service"
