#!/bin/bash
# M9-07 inside the disposable session that tests/desk-shots.sh starts: what listens with the desk, its windows
# and KDE Connect running, and which files of the person's others could read after the desk has written its
# own (a change with history, a clip, a saved loadout, a search). Run from tiger-shell:
#   docker run --rm --network none --shm-size=1g -v "${PWD}/desk:/src/desk:ro" -v "${PWD}/docs:/src/docs:ro" \
#     -v "${PWD}/tests:/src/tests:ro" -v "${PWD}/tests/session-qa.sh:/session.sh:ro" \
#     -v "${PWD}/tests/desk-shots.sh:/panel.sh:ro" -v "${PWD}/tests/security-qa.sh:/integration.sh:ro" \
#     tiger-qa:apps bash /panel.sh
# On a running stick, run the part after "sleep 15" by hand, as the live user. tests/SECURITY.md has the results.
set -u
cd /src/desk
function desk { python3 -Es -m tigershell.cli "$@"; }
sleep 15
pgrep -x kdeconnectd >/dev/null || (/usr/bin/kdeconnectd >/tmp/kdeconnectd.log 2>&1 &)
desk set sound.volume 40 >/dev/null 2>&1
desk set screen.night on >/dev/null 2>&1
desk undo >/dev/null 2>&1
printf 'secret clip 42' | wl-copy
sleep 3
rm -f "$HOME/security-check.toml"
desk loadout save "$HOME/security-check.toml" >/dev/null 2>&1 || echo "Saving a loadout failed"
desk find "wifi password" >/dev/null 2>&1
for w in clips control phone arrivals watch capture; do
    desk ui toggle "$w" >/dev/null 2>&1
    sleep 1.5
    desk ui toggle "$w" >/dev/null 2>&1
done
sleep 5

echo "== Who listens (TCP and UDP)"
ss -ltnup 2>/dev/null || echo "ss is missing"
echo "== Tiger Shell files and folders, with modes"
for d in "$HOME/.local/share/tigershell" "$HOME/.local/state/tigershell" "$HOME/.config/tigershell" \
         "$HOME/.cache/tigershell" "${XDG_RUNTIME_DIR}/tigershell"; do
    [[ -e $d ]] && find "$d" -printf '%m %y %p\n' 2>/dev/null
done
stat -c '%a %n' "$HOME/security-check.toml" 2>/dev/null
echo "== Anything else named for Tiger Shell"
find "$HOME" "${XDG_RUNTIME_DIR}" /tmp -user "$(id -u)" -iname '*tiger*' -printf '%m %y %p\n' 2>/dev/null \
    | grep -v -E '/(\.local/share|\.local/state|\.config|\.cache)/tigershell' | head -20
echo "== The home folder, which keeps everything inside from other accounts when it is 700"
stat -c '%a %U %n' "$HOME"
echo "== Files others could read inside it, if it were open (first 30)"
find "$HOME" "${XDG_RUNTIME_DIR}" -user "$(id -u)" -type f \( -perm -g=r -o -perm -o=r \) -printf '%m %p\n' \
    2>/dev/null | head -30
echo "== File mask of the desk's two processes (the units set 0077; this container starts them without systemd)"
for name in service_main ui_main; do
    pid=$(pgrep -f "tigershell.$name" | head -1)
    [[ -n $pid ]] && echo "$name $(awk '/^Umask/ { print $2 }' "/proc/$pid/status")"
done
echo "== done"
