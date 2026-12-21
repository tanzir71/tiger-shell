# The real greeters on a private display. No login or power requests.
[[ -f /.dockerenv ]] || exit 1
(
    set -eu
    Xvfb :97 -screen 0 644x380x24 -nolisten tcp >/tmp/greeter-x.log 2>&1 &
    server=$!
    trap 'kill "$server" 2>/dev/null || true' EXIT
    sleep 1
    login=$(mktemp -d)
    cp -r /src/desk/sddm/tiger-shell/. "$login/"
    shot() {
        DISPLAY=:97 QT_QPA_PLATFORM=xcb python3 /tmp/grab.py "/out/$1.png"
    }
    # SDDM has no power daemon, extra users or active login transaction in test mode.
    for n in 6 9 10 11 12 13; do
        case $n in
            6) fixture='screen.hasPower = true' ;;
            9) fixture='screen.problem = "That is not it. Try again."' ;;
            10) fixture='screen.keyboardLabel = "Probhat"' ;;
            11) fixture='typing.start()' ;;
            12) fixture='screen.cooldown = 28' ;;
            13) fixture='screen.people = [{name:"guest1",label:"Tanzir"},{name:"guest2",label:"Nadia"}]' ;;
        esac
        sed -e "/^    Component.onCompleted: {/a\\        $fixture" \
            -e '/^    Connections {/i\\    Timer { id: typing; interval: 1400; onTriggered: screen.pending = true }' \
            -e 's/sddm.login(user, response, index)/console.warn("Selected", sessions.valueAt(index))/' \
            /src/desk/sddm/tiger-shell/Main.qml >"$login/Main.qml"
        DISPLAY=:97 QT_QPA_PLATFORM=xcb sddm-greeter-qt6 --test-mode --theme "$login" >"/tmp/greeter-$n.log" 2>&1 &
        pid=$!
        sleep .95
        if [[ $n == 10 ]]; then DISPLAY=:97 xdotool key Caps_Lock; DISPLAY=:97 xdotool type xxxx; fi
        if [[ $n == 11 ]]; then DISPLAY=:97 xdotool type xxxxxxxx; fi
        sleep 1
        shot R17.$n
        if [[ $n == 6 ]]; then
            DISPLAY=:97 xdotool key Return
            sleep .4
            grep -F 'Selected /usr/share/wayland-sessions/plasma.desktop' "/tmp/greeter-$n.log"
        fi
        if [[ $n == 10 ]]; then DISPLAY=:97 xdotool key Caps_Lock; fi
        kill "$pid"
        wait "$pid" || true
        if grep -Ei 'Fallback to embedded|ReferenceError|TypeError|Cannot assign|Cannot override' "/tmp/greeter-$n.log"; then exit 1; fi
    done

    for theme in monsoon padma; do
        desk theme "$theme" >/dev/null
        sleep 4
        DISPLAY=:97 QT_QPA_PLATFORM=xcb /usr/lib/x86_64-linux-gnu/libexec/kscreenlocker_greet --testing \
            >"/tmp/greeter-$theme.log" 2>&1 &
        pid=$!
        sleep 4.5
        if [[ $theme == monsoon ]]; then shot R17.8; fi
        DISPLAY=:97 xdotool key space
        sleep .6
        if [[ $theme == monsoon ]]; then
            shot R17.7
            for app in Watch Messages; do
                gdbus call --session --dest org.freedesktop.Notifications --object-path /org/freedesktop/Notifications \
                    --method org.freedesktop.Notifications.Notify "$app" 0 "" "Private example" "Test message" "[]" "{}" 8000
            done
            sleep .6
            shot R17.14
        else
            shot R17.15
        fi
        kill "$pid"
        wait "$pid" || true
        if grep -Ei 'falling back|ReferenceError|TypeError|Cannot assign|Cannot override' "/tmp/greeter-$theme.log"; then exit 1; fi
    done
)
