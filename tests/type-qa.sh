#!/bin/bash
# M9-04 inside the disposable session that tests/desk-shots.sh starts. A Bangla sentence, an English one and
# a line with both go into Konsole, Kate, Firefox, VS Code, Slate and Ingle the way the desk sends finished
# words: `desk type` (what speech uses, from the laptop's microphone or the phone's) and Nabbit's Paste on a
# clip. Both put the words on the clipboard, press paste and put the old clipboard back. Each app's text is
# read back and compared, and the clipboard must hold what it held before. Run from tiger-shell;
# tiger-qa:editors is the image with VS Code, tiger-qa:typing adds Slate and Ingle (tests/TYPING.md):
#   docker run --rm --network none --shm-size=1g -v "${PWD}/desk:/src/desk:ro" -v "${PWD}/docs:/src/docs:ro" \
#     -v "${PWD}/tests:/src/tests:ro" -v "${PWD}/tests/session-qa.sh:/session.sh:ro" \
#     -v "${PWD}/tests/desk-shots.sh:/panel.sh:ro" -v "${PWD}/tests/type-qa.sh:/integration.sh:ro" \
#     -e TYPE_QA=1 tiger-qa:editors bash /panel.sh
# Add -e TYPE_APPS="kate code" to try some of konsole, kate, firefox, code, slate and ingle.
set -u
[[ ${TIGER_DISPOSABLE_SESSION:-} == 1 && -f /.dockerenv ]] || exit 1
cd /src/desk
function desk { python3 -Es -m tigershell.cli "$@"; }
LINES=("আমি আজ বাড়ি থেকে কাজ করছি, সন্ধ্যায় ফিরব।" "The report is ready, please check page 3." \
       "Meeting at 3pm, ঠিক আছে? ফাইলটা পাঠাও।")
OLD="Copied earlier: ক্ষমা 42"
PUBLIC=("আজ বই পড়ব।" "Read the book." "Book তিনটি।")
work=$(mktemp -d)
checks=0
function wanted { [[ " ${TYPE_APPS:-konsole kate firefox code slate ingle} " == *" $1 "* ]]; }
failures=0

# On the stick systemd names the service to the portal (app-io.github.tanzir71.tigershell.service). This
# container has no systemd, so a copy of the service names itself through the portal's registry instead.
pkill -f tigershell.service_main || true
timeout 10 bash -c 'while gdbus introspect --session --dest io.github.tanzir71.TigerShell --object-path / \
    >/dev/null 2>&1; do sleep .3; done'
python3 -Es - >/tmp/service.log 2>&1 <<'PY' &
import runpy
from dbus_fast import Message
from dbus_fast.aio import MessageBus

connect = MessageBus.connect


async def named(self):
    bus = await connect(self)
    reply = await bus.call(Message(destination="org.freedesktop.portal.Desktop",
                                   path="/org/freedesktop/portal/desktop",
                                   interface="org.freedesktop.host.portal.Registry", member="Register",
                                   signature="sa{sv}", body=["io.github.tanzir71.tigershell", {}]))
    print("portal registry:", reply.message_type.name, reply.body, flush=True)
    return bus

MessageBus.connect = named
runpy.run_module("tigershell.service_main", run_name="__main__")
PY
timeout 15 gdbus wait --session io.github.tanzir71.TigerShell || { tail -20 /tmp/service.log; exit 1; }
python3 -Es -m tigershell.portal allow io.github.tanzir71.tigershell || echo 'portal allow failed'
kwriteconfig6 --file kwinrc --group Windows --key FocusStealingPreventionLevel 0
qdbus6 org.kde.KWin /KWin reconfigure >/dev/null

function kwin_js {
    printf '%s\n' "$2" > "$work/$1.js"
    local id
    id=$(qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.loadScript "$work/$1.js" "$1-$RANDOM")
    qdbus6 org.kde.KWin "/Scripting/Script$id" org.kde.kwin.Script.run >/dev/null 2>&1 \
        || qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.start >/dev/null
}
# The window script that tells the service which window is in front, as on the stick.
kwin_js front "$(cat plasma/kwin/front/contents/code/main.js)"
function raise {
    kwin_js raise "workspace.windowList().forEach(function (w) {
        if (String(w.resourceClass).toLowerCase().indexOf('$1') >= 0 && w.normalWindow) workspace.activeWindow = w; });"
    sleep 1.5
}
function caption {
    local mark="CAPTION$RANDOM"
    kwin_js caption "workspace.windowList().forEach(function (w) {
        if (String(w.resourceClass).toLowerCase().indexOf('$1') >= 0 && w.normalWindow) print('$mark' + w.caption); });"
    sleep .7
    grep -a "$mark" /tmp/kwin.log | tail -1 | sed "s/^.*$mark//"
}
function wait_for {
    for _ in $(seq 60); do
        [[ -n $(caption "$1") ]] && return 0
        sleep 1
    done
    echo "no window for $1"
    return 1
}
function report {
    checks=$((checks + 1))
    if [[ $2 == "$3" && $4 == "$OLD" ]]; then
        echo "ok    $1"
    else
        failures=$((failures + 1))
        printf 'FAIL  %s\n      wanted [%s]\n      got    [%s]\n      clipboard after [%s] %s\n' "$1" "$2" "$3" "$4" "$5"
    fi
}

# A public control must be present, so a stopped clipboard manager cannot pass this check.
function history_check {
    local menu line
    checks=$((checks + 1))
    menu=$(qdbus6 org.kde.klipper /klipper org.kde.klipper.klipper.getClipboardHistoryMenu)
    if ! grep -Fxq "$OLD" <<<"$menu"; then
        echo "FAIL  $1: cannot confirm clipboard history is active"
        failures=$((failures + 1))
        return
    fi
    for line in "${LINES[@]}"; do
        if grep -Fq "$line" <<<"$menu"; then
            echo "FAIL  $1: a private paste reached Klipper"
            failures=$((failures + 1))
            return
        fi
    done
    echo "ok    $1: Klipper kept the public copy and no private lines"
}

# Each way in, then each line, into the app in front. The reader prints everything the app holds so far.
function feed {
    local app=$1 class=$2 reader=$3 sofar="" how line answer i
    raise "$class"
    for how in type clip; do
        for i in "${!LINES[@]}"; do
            printf '%s' "$OLD" | wl-copy
            sleep .6
            if [[ $how == type ]]; then
                line=${LINES[i]}
                answer=$(desk type "$line" 2>&1)
            else
                # Nabbit deliberately copies public words. Keep them distinct from Type.
                line=${PUBLIC[i]}
                answer=$(python3 -Es /src/tests/type-clip.py "$line" "$OLD" 2>&1)
            fi
            sleep 1.5
            sofar+=$line
            report "$app, $how: ${line:0:28}" "$sofar" "$($reader)" "$(wl-paste -n 2>/dev/null)" "$answer"
            if [[ $how == type ]]; then history_check "$app"; fi
        done
    done
}

# Konsole: cat reads each paste as it arrives, without waiting for Enter.
if wanted konsole; then
    konsole --separate -e bash -c "stty -icanon -echo; exec cat > $work/konsole.txt" >/tmp/konsole.log 2>&1 &
    wait_for konsole && feed Konsole konsole "cat $work/konsole.txt"
fi

# Kate saves through its own Save All action over D-Bus before each read. Save on its own belongs to the
# editor view, which the main window does not publish.
: > "$work/kate.txt"
kate=0
function kate_text {
    local name="org.kde.kate-$kate"
    qdbus6 "$name" /kate/MainWindow_1/actions/file_save_all trigger >/dev/null 2>&1 \
        || qdbus6 "$name" /kate/MainWindow_1 org.kde.KMainWindow.activateAction file_save_all >/dev/null 2>&1 \
        || echo "Kate's Save All is not on D-Bus" >&2
    sleep .8
    cat "$work/kate.txt"
}
if wanted kate; then
    kate -n "$work/kate.txt" >/tmp/kate.log 2>&1 &
    kate=$!
    wait_for kate && feed Kate kate kate_text
fi

# Firefox shows the text area's words in the window title.
mkdir -p "$work/firefox"
printf '%s\n' 'user_pref("browser.shell.checkDefaultBrowser", false);' \
    'user_pref("browser.startup.homepage_override.mstone", "ignore");' \
    'user_pref("browser.aboutwelcome.enabled", false);' \
    'user_pref("datareporting.policy.dataSubmissionPolicyBypassNotification", true);' \
    'user_pref("toolkit.telemetry.reportingpolicy.firstRun", false);' > "$work/firefox/user.js"
printf '%s' '<!doctype html><meta charset="utf-8"><title>-</title><textarea autofocus' \
    ' oninput="document.title = &quot;T:&quot; + this.value"></textarea>' > "$work/type.html"
function firefox_text { caption firefox | sed -e 's/^T://' -e 's/ [—-] [^—-]*$//'; }
if wanted firefox; then
    MOZ_ENABLE_WAYLAND=1 firefox --no-remote --profile "$work/firefox" "file://$work/type.html" \
        >/tmp/firefox.log 2>&1 &
    wait_for firefox && sleep 4 && feed Firefox firefox firefox_text
fi

# VS Code saves by itself 200 ms after each change.
if ! wanted code; then
    :
elif command -v code >/dev/null; then
    mkdir -p "$work/code/User"
    printf '%s\n' '{"files.autoSave": "afterDelay", "files.autoSaveDelay": 200, "files.insertFinalNewline": false,' \
        '"workbench.startupEditor": "none", "security.workspace.trust.enabled": false,' \
        '"telemetry.telemetryLevel": "off", "update.mode": "none", "workbench.tips.enabled": false}' \
        > "$work/code/User/settings.json"
    : > "$work/code.txt"
    code --user-data-dir "$work/code" --extensions-dir "$work/code-ext" --disable-extensions --disable-gpu \
        --no-sandbox --ozone-platform=wayland --new-window "$work/code.txt" >/tmp/code.log 2>&1 &
    wait_for code && sleep 5 && feed "VS Code" code "cat $work/code.txt"
else
    echo 'VS Code is not in this image: use tiger-qa:editors'
fi

# Slate saves the sheet it has open to its file. WebKit's sandbox cannot start inside this container.
if ! wanted slate; then
    :
elif command -v slate >/dev/null; then
    mkdir -p "$HOME/Notes"
    : > "$HOME/Notes/Typing.md"
    WEBKIT_DISABLE_SANDBOX_THIS_IS_DANGEROUS=1 WEBKIT_DISABLE_DMABUF_RENDERER=1 slate "$HOME/Notes/Typing.md" \
        >/tmp/slate.log 2>&1 &
    function slate_text { sleep 1.5; cat "$HOME/Notes/Typing.md"; }
    wait_for slate && sleep 8 && feed Slate slate slate_text
else
    echo 'Slate is not in this image: install its package from tools/slate'
fi

# Ingle is a browser whose words stay inside its pages, so the test pastes into the field it focuses and saves
# a picture of the screen after each line for a person to read (/out/ingle-*.png). The clipboard is checked.
# Pictures need the X display the session uses with -e PLASMA_SHOTS=none and -v somewhere:/out.
if ! wanted ingle; then
    :
elif command -v ingle >/dev/null; then
    WEBKIT_DISABLE_SANDBOX_THIS_IS_DANGEROUS=1 WEBKIT_DISABLE_DMABUF_RENDERER=1 ingle >/tmp/ingle.log 2>&1 &
    if wait_for ingle; then
        sleep 10
        raise ingle
        # Ingle starts on its first-run page with no field focused. Click its address field, as a person would
        # (centre of the field on the 1280x720 screen).
        DISPLAY=:99 xdotool mousemove 600 352 click 1 2>/dev/null ||
            echo 'The click needs the X display: add -e PLASMA_SHOTS=none'
        sleep 2
        python3 -Es /src/tests/workspace-shot.py /out/ingle-before.png
        n=0
        for line in "${LINES[@]}"; do
            n=$((n + 1))
            # One line at a time in an empty field, so each picture shows a whole line.
            DISPLAY=:99 xdotool key ctrl+a BackSpace 2>/dev/null
            printf '%s' "$OLD" | wl-copy
            sleep .6
            answer=$(desk type "$line" 2>&1)
            sleep 1.5
            report "Ingle, type (read /out/ingle-$n.png): ${line:0:28}" "$OLD" "$OLD" "$(wl-paste -n 2>/dev/null)" \
                "$answer"
            python3 -Es /src/tests/workspace-shot.py "/out/ingle-$n.png"
            history_check Ingle
        done
    fi
else
    echo 'Ingle is not in this image: install its package from tools/ingle'
fi

expected=0
for app in konsole kate firefox code slate ingle; do
    if wanted "$app"; then
        if [[ $app == ingle ]]; then expected=$((expected + 6)); else expected=$((expected + 9)); fi
    fi
done
if [[ $checks != "$expected" ]]; then
    echo "FAIL  expected $expected checks, ran $checks"
    failures=$((failures + 1))
fi
history="$HOME/.local/share/klipper"
checks=$((checks + 1))
if ! grep -aFrq "$OLD" "$history/data"; then
    echo "FAIL  could not confirm persisted Klipper history"
    failures=$((failures + 1))
elif printf '%s\n' "${LINES[@]}" | grep -aFrq -f - "$history"; then
    echo "FAIL  private words reached Klipper storage"
    failures=$((failures + 1))
else
    echo "ok    Klipper storage kept the public copy and no private lines"
fi
echo "M9-04 / F44: $checks checks, $failures failed"
grep -iE 'registry|Traceback|Error' /tmp/service.log | cut -c1-220 | head -8
[[ $failures == 0 && $checks -gt 1 ]]
