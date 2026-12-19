#!/bin/bash
# This autostart entry is copied from /etc/skel only when a new account is created.
set -euo pipefail
config=${XDG_CONFIG_HOME:-$HOME/.config}
entry=$config/autostart/io.github.tanzir71.tigershell.desktop
[[ -f $entry && ! -L $entry ]] || exit 0
if ! cmp -s "$entry" /etc/skel/.config/autostart/io.github.tanzir71.tigershell.desktop; then
    exit 0
fi
# Wait for the actual Plasma session. A failed login leaves the entry for the next one.
gdbus wait --session --timeout 60 org.kde.plasmashell
/bin/bash /usr/share/tigershell/plasma/config/defaults.sh "$config"
/usr/bin/desk setup
/usr/bin/desk theme monsoon || echo 'Choose an appearance in Welcome.' >&2
rm -- "$entry"
