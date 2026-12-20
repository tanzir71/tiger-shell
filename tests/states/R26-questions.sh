# Sourced in tests/desk-shots.sh only inside its disposable Plasma session.
[[ -f /.dockerenv && ${STATES_DISPLAY:-} = :99 ]] || return 1
# Keep the complete native window. It can be larger than the illustration, particularly with translations.
function question {
    away
    sleep .6
    local id box
    echo "let w = workspace.activeWindow; if (w) { let r = w.frameGeometry; print('DIALOG $1', r.x, r.y, r.width, r.height, w.caption); }" >/tmp/question.js
    id=$(qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.loadScript /tmp/question.js "dialog$RANDOM")
    qdbus6 org.kde.KWin "/Scripting/Script$id" org.kde.kwin.Script.run >/dev/null 2>&1 || true
    sleep .5
    box=$(grep -a "DIALOG $1 " /tmp/kwin.log | tail -1 | sed "s/.*DIALOG $1 //")
    echo "$1 $box"
    grab "$1-screen"
    if [[ -n $box ]]; then
        python3 -c 'import sys
from PIL import Image
name=sys.argv[1]
x,y,w,h=map(lambda n: round(float(n)),sys.argv[2:6])
im=Image.open("/out/"+name+"-screen.png")
im.crop((x-18,y-24,x+w+18,y+h+24)).save("/out/"+name+".png")' "$1" $box
    fi
}
function cancel_question {
    key Escape
    sleep 1
    kill "$1" 2>/dev/null || true
}
work=$(mktemp -d)
mkdir "$work/older" "$work/files"
printf 'Second copy\n' > "$work/router-notes.md"
printf 'Original\n' > "$work/older/router-notes.md"
touch -d yesterday "$work/older/router-notes.md"
dd if=/dev/zero of="$work/router-update.bin" bs=1M count=18 2>/dev/null
printf '\0\1\2\0' > "$work/sample.unknown"
kioclient --interactive copy "$work/router-notes.md" "$work/older/" >/tmp/copy.log 2>&1 &
client=$!
sleep 4
question R26.1
cancel_question "$client"
kioclient --interactive openProperties "$work/router-update.bin" >/tmp/props.log 2>&1 &
client=$!
sleep 3
question R26.5
cancel_question "$client"
kioclient --interactive exec "$work/sample.unknown" >/tmp/open.log 2>&1 &
client=$!
sleep 4
question R26.4
cancel_question "$client"
mkdir "$work/read-only"
chmod 555 "$work/read-only"
# KIO prints copy failures to stderr here. Let KDE show the actual error.
if ! message=$(LC_ALL=C cp -- "$work/router-notes.md" "$work/read-only/" 2>&1); then
    kdialog --error "$message" --title Error >/tmp/denied.log 2>&1 &
    client=$!
    sleep 3
    question R26.6
    cancel_question "$client"
fi
chmod 755 "$work/read-only"
printf '#!/bin/sh\nexit 0\n' > "$work/files/setup.sh"
chmod 755 "$work/files/setup.sh"
touch "$work/files/one" "$work/files/two"
dolphin "$work/files" >/tmp/asks.log 2>&1 &
files=$!
sleep 6
place org.kde.dolphin 470 165 640 460
click 750 240
key ctrl+a
key shift+Delete
sleep 2
question R26.2
key Escape; sleep 1
click 750 266
key Return
sleep 3
question R26.3
cancel_question "$files"
sleep 1
SHELL=/usr/bin/zsh konsole --profile TigerMonsoon >/tmp/terminal-questions.log 2>&1 &
term=$!
sleep 6
place org.kde.konsole 300 200 664 384
printf 'hello\001world' | wl-copy
sleep .6
key ctrl+shift+v
sleep 2
question R26.8
key Escape; sleep 1
key ctrl+c
DISPLAY=:99 xdotool type 'sleep 99'
key Return; sleep 1
key alt+F4
sleep 2
question R26.9
cancel_question "$term"
sleep 2
kate -n "$work/router-notes.md" >/tmp/hung.log 2>&1 &
editor=$!
sleep 6
place org.kde.kate 340 160 760 420
kill -STOP "$editor"
key alt+F4
sleep 8
question R26.10
kill -CONT "$editor" || true
cancel_question "$editor"
sleep 2
# The host handles core dumps outside this container. Replay the launcher's two-packet socket input.
python3 -Es - <<'PY' >/tmp/crash-notice.log 2>&1 &
import json, os, socket, sys
reader, writer = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
report = json.dumps({"COREDUMP_UID": str(os.getuid()), "COREDUMP_EXE": "/usr/bin/kate",
                     "COREDUMP_SIGNAL": "11"}).encode()
writer.sendall(report[:20])
writer.sendall(report[20:])
writer.close()
os.dup2(reader.fileno(), 3)
os.set_inheritable(3, True)
os.environ.update(LISTEN_PID=str(os.getpid()), LISTEN_FDS="1")
os.execv(sys.executable, [sys.executable, "-Es", "-m", "tigershell.crash"])
PY
crash=$!
sleep 4
away
grab R26.11 1240 100
click 1304 117
sleep .8
grab R26-details 1240 100
kill "$crash" 2>/dev/null || true
SHELL=/usr/bin/zsh konsole --profile TigerMonsoon >/tmp/share-target.log 2>&1 &
example=$!
sleep 5
for pair in R26.13:ScreenCast R26.14:RemoteDesktop R26.15:GlobalShortcuts; do
    python3 -Es /src/tests/states/portal-question.py "${pair#*:}" >"/tmp/${pair#*:}.log" 2>&1 &
    request=$!
    sleep 5
    question "${pair%%:*}"
    cancel_question "$request"
    sleep 1
done
kill "$example" || true
# Simulate a wallet created at login in this throw-away account. No real password or saved data.
qdbus6 org.kde.kwalletd6 /modules/kwalletd6 org.kde.KWallet.open kdewallet 0 desk-test >/dev/null 2>&1 &
sleep 3
click 514 466; sleep .6; click 820 635; sleep 1.5
secret=$(python3 -c 'import secrets;print(secrets.token_hex(10))')
DISPLAY=:99 xdotool type --delay 45 "$secret"; sleep .6
key Tab; sleep .4; DISPLAY=:99 xdotool type --delay 45 "$secret"; sleep .7
unset secret
click 856 645; sleep 3
# End the disposable wallet session, including Plasma 6's separate secrets service.
qdbus6 org.kde.kwalletd6 /modules/kwalletd6 org.kde.KWallet.closeAllWallets || true
pkill -x kwalletd6 || true
pkill -x ksecretd || true
sleep 2
kwallet-query -l kdewallet >/tmp/wallet.log 2>&1 &
wallet=$!
sleep 5
question R26.16
cancel_question "$wallet"
sleep 2
if command -v ksshaskpass >/dev/null; then
    ksshaskpass "Enter passphrase for key 'id_ed25519':" >/dev/null 2>/tmp/ssh.log &
    asker=$!
    sleep 3
    question R26.18
    cancel_question "$asker"
fi
