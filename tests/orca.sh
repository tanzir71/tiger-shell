#!/bin/bash
# Run only in an isolated Kali container with docs mounted read-only at /pages,
# network disabled, and a private display: dbus-run-session -- xvfb-run -a bash /tests/orca.sh
# Packages: firefox-esr orca speech-dispatcher-espeak-ng openbox xdotool xvfb xauth dbus-x11 python3
set -euo pipefail
[[ -f /.dockerenv && -d /pages && $EUID != 0 ]] || exit 4
export XDG_RUNTIME_DIR
XDG_RUNTIME_DIR=$(mktemp -d)
export MOZ_ACCESSIBILITY_ATSPI=1 GSETTINGS_BACKEND=memory
cd "$XDG_RUNTIME_DIR"
openbox >wm.log 2>&1 &
python3 -m http.server 8000 --bind 127.0.0.1 -d /pages >http.log 2>&1 &
mkdir profile
cat > profile/user.js <<'PREFS'
user_pref("accessibility.force_disabled", -1);
user_pref("browser.shell.checkDefaultBrowser",false);
user_pref("browser.startup.homepage_override.mstone","ignore");
user_pref("browser.aboutwelcome.enabled",false);
user_pref("datareporting.policy.dataSubmissionPolicyBypassNotification",true);
PREFS
orca --debug-file "$PWD/speech.log" >orca.log 2>&1 &
reader=$!
firefox-esr -profile "$PWD/profile" --no-remote http://127.0.0.1:8000/ \
    http://127.0.0.1:8000/toolbox/ http://127.0.0.1:8000/manual/desk-command/ >firefox.log 2>&1 &
timeout 30 xdotool search --sync --onlyvisible --name 'Tiger Shell.*Firefox' >/dev/null
xdotool key --delay 300 ctrl+Home h h ctrl+Home h h
for tab in 1 2 3; do
    # Leave time for Firefox accessibility events and speech generation between keystrokes.
    xdotool key --delay 360 ctrl+Home h h ctrl+Home h h ctrl+Home h h b b
    echo "Tab $tab: $(xdotool getactivewindow getwindowname)"
    xdotool key --delay 160 ctrl+Tab
done
xdotool key --delay 360 ctrl+shift+Tab ctrl+Home h h b b b ctrl+Home
kill "$reader"
grep 'SPEECH OUTPUT:' speech.log >phrases
for words in 'A security desk' 'Every menu shows' 'Find the tool by' '396 tools' \
             'The desk command' 'Find a setting' 'Copy command: desk list sound'; do
    grep -i -m1 -F "$words" phrases || {
        echo "Missing spoken label: $words" >&2
        grep -Ei 'heading|tool|desk|command|menu|setting|7zip|button|article' phrases | cut -c1-109 | tail -45 >&2
        exit 1
    }
done
