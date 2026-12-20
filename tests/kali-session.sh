#!/bin/bash
# Run inside an expendable, newly created Plasma account in the QA guest.
# This changes its panels and settings. Never run in a personal session.
set -euo pipefail
[[ ${TIGER_DISPOSABLE_SESSION:-} == 1 && $EUID != 0 && -n ${WAYLAND_DISPLAY:-} ]] || {
    echo 'Needs a disposable Plasma test session.' >&2
    exit 4
}
state=${XDG_DATA_HOME:-$HOME/.local/share}/tigershell
[[ ! -e $state/panels.json && ! -e $state/shortcuts.json && ! -e $state/plasma-shortcuts.json && ! -e $state/history.json ]] ||
    { echo 'Use a new account without saved panels, keys or history.' >&2; exit 4; }
for service in org.kde.KWin org.kde.plasmashell org.kde.kglobalaccel io.github.tanzir71.TigerShell; do
    gdbus wait --session --timeout 60 "$service"
done
panels() {
    qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript \
        'print(JSON.stringify(panels().map(p => [p.location, p.widgets().map(w => w.type)])))'
}
before=$(panels)
[[ -n $before && $before != '[]' && $before != *tigershell* ]]
trap 'desk setup --undo' EXIT
desk setup
after=$(panels)
[[ $after == *'"top"'* && $after == *'"bottom"'* && $after == *'"org.kde.plasma.icontasks"'* ]]
for widget in stick island control xray; do
    [[ $after == *"io.github.tanzir71.tigershell.$widget"* ]]
done
echo 'Bar, dock and all four widgets present'
python3 -I - <<'PY'
import asyncio
import json
import sys
from PySide6.QtGui import QKeySequence
from dbus_fast.aio import MessageBus

sys.path.insert(0, "/usr/lib/tigershell")
from tigershell import cli, shortcuts
from tigershell.portal import _call

async def check():
    bus = await MessageBus().connect()
    try:
        entries = json.loads(shortcuts._MAP.read_text(encoding="utf-8"))
        failures = []
        for label, owner in entries.items():
            code = QKeySequence.fromString(label)[0].toCombined()
            bound, = await _call(bus, *shortcuts._ACCEL, "globalShortcutsByKey", "(ai)(i)",
                                 [[[code, 0, 0, 0]], [0]])
            actual = [[info[2], info[0]] for info in bound]
            if actual != [owner]:
                failures.append((label, actual))
        print(f"Checked {len(entries)} shortcut owners. Unexpected: {failures}")
        for window in cli.WINDOWS:
            await cli.invoke(cli.parse(["ui", "toggle", window]))
        print(f"Sent {len(cli.WINDOWS)} window requests")
        for entry in await cli.invoke(cli.parse(["list"])):
            why = await cli.invoke(cli.parse(["why", entry["id"]]))
            assert why["command"] == entry["set"] and why["explain"]
        if failures:
            raise SystemExit("Inspect the shortcut owners above.")
    finally:
        bus.disconnect()
asyncio.run(check())
PY
for key in xray screen.night notifications.quiet; do
    original=$(desk get "$key")
    if [[ $original == on ]]; then change=off; else change=on; fi
    desk set "$key" "$change"
    [[ $(desk get "$key") == "$change" ]]
    desk undo
    [[ $(desk get "$key") == "$original" ]]
done
look() {
    (cd /usr/lib/tigershell && python3 -Es -c 'import json; from tigershell import appearance as a
print(json.dumps({f: sorted(map(list, a._read(f).items())) for f in a.FILES}, sort_keys=True))')
    qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript 'print(JSON.stringify(desktops().map(
        function (d) { d.currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
                       return [d.wallpaperPlugin, d.readConfig("Image", "")]; })))'
}
kwriteconfig6 --file konsolerc --group 'Desktop Entry' --key DefaultProfile Original.profile
original=$(look)
desk theme padma
desk theme monsoon
[[ $(kreadconfig6 --file plasmarc --group Theme --key name) == TigerMonsoon ]]
[[ $(look) != "$original" ]]
echo 'Theme applied'
desk setup --undo
trap - EXIT
[[ $(panels) == "$before" && ! -e $state/panels.json && ! -e $state/plasma-shortcuts.json ]]
echo 'Original panel locations and ordered widget lists restored'
[[ $(look) == "$original" && ! -e $state/appearance.json ]]
echo 'Original colours, frames, terminal profile, lock screen and wallpaper restored'
