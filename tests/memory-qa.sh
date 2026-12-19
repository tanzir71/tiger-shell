#!/bin/bash
# M9-06 inside the disposable session that tests/desk-shots.sh starts: how much memory the desk's two
# processes hold and whether anything stays busy while the desk is idle. Run from tiger-shell:
#   docker run --rm --network none --shm-size=1g -v "${PWD}/desk:/src/desk:ro" -v "${PWD}/docs:/src/docs:ro" \
#     -v "${PWD}/tests:/src/tests:ro" -v "${PWD}/tests/session-qa.sh:/session.sh:ro" \
#     -v "${PWD}/tests/desk-shots.sh:/panel.sh:ro" -v "${PWD}/tests/memory-qa.sh:/integration.sh:ro" \
#     tiger-qa:apps bash /panel.sh
# PSS counts shared libraries once across processes, so it is the fair share of each. The limits are the
# M9-06 brief's: the service under 60 MB, the window host under 150 MB.
set -u
cd /src/desk
function desk { python3 -Es -m tigershell.cli "$@"; }
function pid_of { pgrep -f "tigershell.$1" | head -1; }
function pss {
    awk '/^Pss:/ { kb += $2 } END { printf "%.1f", kb / 1024 }' "/proc/$1/smaps_rollup" 2>/dev/null
}
function rss { awk '/^VmRSS:/ { printf "%.1f", $2 / 1024 }' "/proc/$1/status" 2>/dev/null; }
function ticks { awk '{ print $14 + $15 }' "/proc/$1/stat" 2>/dev/null; }
function measure {
    local label=$1 service ui
    service=$(pid_of service_main)
    ui=$(pid_of ui_main)
    printf '%-34s service PSS %6s MB (RSS %6s)   window host PSS %6s MB (RSS %6s)\n' "$label" \
        "$(pss "$service")" "$(rss "$service")" "$(pss "$ui")" "$(rss "$ui")"
}

sleep 20
measure "Idle after start"
# Every window once, as a person might in the first minutes, then closed again.
for w in launcher clips control cheats capture connections watch arrivals stick welcome toolbox look phone xray; do
    desk ui toggle "$w" >/dev/null 2>&1 || true
    sleep 2
    desk ui toggle "$w" >/dev/null 2>&1 || true
done
desk find "what is on my network" >/dev/null 2>&1 || true
sleep 10
measure "After opening every window"

# Idle: CPU time each process used over two quiet minutes, and the busiest other processes.
service=$(pid_of service_main)
ui=$(pid_of ui_main)
hz=$(getconf CLK_TCK)
declare -A before
for p in /proc/[0-9]*; do before[${p#/proc/}]=$(ticks "${p#/proc/}"); done
sleep 120
echo "CPU over 120 idle seconds (100% is one core the whole time):"
for p in /proc/[0-9]*; do
    id=${p#/proc/}
    [[ -n ${before[$id]:-} ]] || continue
    now=$(ticks "$id") || continue
    [[ -n $now ]] || continue
    used=$(( now - before[$id] ))
    (( used > 0 )) || continue
    printf '%s  %s\n' "$(awk -v u="$used" -v hz="$hz" 'BEGIN { printf "%8.2f%%", u / hz / 120 * 100 }')" \
        "$(tr '\0' ' ' < "$p/cmdline" | cut -c1-90)"
done | sort -rn | head -12
measure "After two idle minutes"
for id in "$service" "$ui"; do
    printf 'threads %-6s %s\n' "$(awk '/^Threads:/ { print $2 }' "/proc/$id/status")" \
        "$(tr '\0' ' ' < "/proc/$id/cmdline" | cut -c1-60)"
done
