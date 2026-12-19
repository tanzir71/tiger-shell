#!/bin/bash
# Install the checkout system-wide. The desktop layout belongs to the signed-in user.
set -euo pipefail
cd -- "$(dirname -- "$0")"
if [[ $(uname -s) != Linux ]] || ! command -v plasmashell >/dev/null; then
    echo 'Tiger Shell needs a Linux computer with KDE Plasma.' >&2
    exit 4
fi
if (( EUID != 0 )); then
    exec sudo -- /bin/bash "$PWD/install.sh"
fi
umask 022
lib=/usr/lib/tigershell
share=/usr/share/tigershell
units=/usr/lib/systemd/user
if [[ ! -f $lib/.checkout-install ]]; then
    for target in "$lib" "$share" /usr/bin/desk "$units"/app-io.github.tanzir71.tigershell{,.ui}.service; do
        if [[ -e $target || -L $target ]]; then
            echo "Already installed: $target. Remove the existing installation first." >&2
            exit 1
        fi
    done
fi
if ! /usr/bin/python3 -c 'import sys; sys.exit(sys.version_info < (3, 13))'; then
    echo 'Use Kali with Python 3.13 or newer.' >&2
    exit 4
fi
apt-get install --no-install-recommends python3-dbus-fast python3-yaml python3-tomlkit python3-watchdog python3-pyudev

install -d "$lib" "$share" "$units"
install -m 0644 /dev/null "$lib/.checkout-install"
copy_tree() {
    local source=$1 destination=$2 file
    [[ -d $source ]] || return 0
    while IFS= read -r -d '' file; do
        install -D -m 0644 -- "$file" "$destination/${file#"$source"/}"
    done < <(find "$source" -type f ! -name '*.pyc' ! -path '*/__pycache__/*' -print0)
}
for folder in tigershell ui; do copy_tree "$folder" "$lib/$folder"; done
for folder in registry themes wallpapers icons fonts plasma shell; do copy_tree "$folder" "$share/$folder"; done
copy_tree ../docs "$share/docs"
install -m 0644 units/*.service "$units/"
install -m 0755 uninstall.sh "$lib/uninstall.sh"
cat > "$lib/desk" <<'PY'
#!/usr/bin/python3 -I
from pathlib import Path
import sys

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root))
if not (root / "tigershell/cli.py").exists():
    print("The desk command comes with M2-03.", file=sys.stderr)
    sys.exit(4)
from tigershell.cli import main
sys.exit(main())
PY
chmod 0755 "$lib/desk"
ln -sfnT "$lib/desk" /usr/bin/desk
echo 'Installed. In your Plasma session, run: systemctl --user daemon-reload'
echo 'When the desktop layout is available, run: desk setup'
echo "To return to stock Kali, run: $lib/uninstall.sh"
