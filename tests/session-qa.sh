#!/bin/bash
# In a disposable offline container as a non-root user. There is no system bus or device access.
set -eu
[[ -f /.dockerenv && $EUID != 0 ]]
export XDG_RUNTIME_DIR
XDG_RUNTIME_DIR=$(mktemp -d)
export XDG_SESSION_TYPE=wayland XDG_CURRENT_DESKTOP=KDE KDE_FULL_SESSION=true KDE_SESSION_VERSION=6
export LIBGL_ALWAYS_SOFTWARE=1 QT_QUICK_BACKEND=software KWIN_COMPOSE=Q
export WAYLAND_DISPLAY=wayland-test
export PYTHONDONTWRITEBYTECODE=1
cd /src/desk
cp /usr/bin/kwin_wayland "$XDG_RUNTIME_DIR/kwin_wayland"
"$XDG_RUNTIME_DIR/kwin_wayland" --virtual --width 1280 --height 720 --no-lockscreen --socket "$WAYLAND_DISPLAY" > /tmp/kwin.log 2>&1 &
kwin=$!
if ! timeout 18 gdbus wait --session org.kde.KWin; then
    tail -24 /tmp/kwin.log
    exit 1
fi
export QT_QPA_PLATFORM=wayland
dbus-update-activation-environment WAYLAND_DISPLAY QT_QPA_PLATFORM XDG_SESSION_TYPE XDG_CURRENT_DESKTOP XDG_RUNTIME_DIR KDE_FULL_SESSION KDE_SESSION_VERSION QT_QUICK_BACKEND LIBGL_ALWAYS_SOFTWARE
python3 -Es -m tigershell.service_main >/tmp/service.log 2>&1 &
service=$!
if ! timeout 15 gdbus wait --session io.github.tanzir71.TigerShell; then
    tail -30 /tmp/service.log
    exit 1
fi
python3 -Es -m tigershell.ui_main >/tmp/ui.log 2>&1 &
ui=$!
python3 -Es -m tigershell.cli list sound || true
python3 -Es -m tigershell.cli why desk.help || true
python3 -Es -m tigershell.cli loadout show | head -20
if kill -0 "$ui" 2>/dev/null; then
    for window in launcher welcome toolbox cheats look capture connections watch phone arrivals stick; do
        python3 -Es -m tigershell.cli ui toggle "$window" || true
    done
fi
for pid in "$ui" "$service"; do
    if test -f "/proc/$pid/status"; then
        grep -E '^(Name|VmRSS|RssAnon|Threads):' "/proc/$pid/status"
    fi
done
head -55 /tmp/ui.log
tail -28 /tmp/service.log
tail -6 /tmp/kwin.log
kill "$service" "$kwin"
kill "$ui"
