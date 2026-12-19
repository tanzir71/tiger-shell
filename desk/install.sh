#!/bin/bash
# Install the checkout system-wide. The desktop layout belongs to the signed-in user.
set -euo pipefail
cd -- "$(dirname -- "$0")"
if [[ $(uname -s) != Linux ]] || ! command -v plasmashell >/dev/null; then
    echo 'Tiger Shell needs a Linux computer with KDE Plasma.' >&2
    exit 4
fi
if (( EUID != 0 )); then
    sudo -- /bin/bash "$PWD/install.sh"
    cd /usr/lib/tigershell
    systemctl --user daemon-reload
    if [[ -t 0 && -n ${DBUS_SESSION_BUS_ADDRESS:-} ]]; then
        for app in io.github.tanzir71.tigershell org.kde.kdeconnect.daemon; do
            echo "Plasma can remember remote desktop permission for $app."
            echo 'This lets the app request control without another prompt. You can also approve each session.'
            if read -r -p "Remember permission for $app? [y/N] " answer && [[ $answer == [yY] ]]; then
                /usr/bin/python3 -Es -m tigershell.portal allow "$app" || echo 'Plasma will ask when needed.'
            fi
        done
    fi
    exit 0
fi
umask 022
lib=/usr/lib/tigershell
share=/usr/share/tigershell
units=/usr/lib/systemd/user
if [[ ! -f $lib/.checkout-install ]]; then
    for target in "$lib" "$share" /usr/bin/desk /usr/share/zsh/vendor-completions/_desk /etc/zsh/zshrc.d/tiger.zsh \
                  /usr/share/kwin/scripts/io.github.tanzir71.tigershell.front "$units"/app-io.github.tanzir71.tigershell{,.ui}.service; do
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
apt-get install --no-install-recommends python3-dbus-fast python3-yaml python3-tomlkit python3-watchdog python3-pyudev \
    zsh konsole wl-clipboard xdg-desktop-portal-kde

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
copy_tree plasma/kwin/front /usr/share/kwin/scripts/io.github.tanzir71.tigershell.front
install -m 0644 units/*.service "$units/"
install -m 0755 uninstall.sh "$lib/uninstall.sh"
cat > "$lib/desk" <<'PY'
#!/usr/bin/python3 -I
from pathlib import Path
import sys

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root))
from tigershell.cli import main
sys.exit(main())
PY
chmod 0755 "$lib/desk"
ln -sfnT "$lib/desk" /usr/bin/desk
install -D -m 0644 shell/_desk /usr/share/zsh/vendor-completions/_desk
install -D -m 0644 shell/tiger.zsh /etc/zsh/zshrc.d/tiger.zsh
if ! grep -Eq '^[[:space:]]*[^#[:space:]].*zshrc\.d/' /etc/zsh/zshrc; then
    if [[ -n ${SUDO_USER:-} && $SUDO_USER != root ]]; then
        # Edit the login user's file with their own permissions, never as root.
        runuser -u "$SUDO_USER" -- /bin/bash -c '
            line="[[ -r /etc/zsh/zshrc.d/tiger.zsh ]] && source /etc/zsh/zshrc.d/tiger.zsh"
            grep -Fqx -- "$line" "$HOME/.zshrc" 2>/dev/null || printf "\n%s\n" "$line" >> "$HOME/.zshrc"
        '
    else
        echo 'Add this line to your ~/.zshrc:'
        echo '[[ -r /etc/zsh/zshrc.d/tiger.zsh ]] && source /etc/zsh/zshrc.d/tiger.zsh'
    fi
fi
echo 'Installed. Sign out and back in for the active window script.'
echo 'To start the service at login, run: systemctl --user enable --now app-io.github.tanzir71.tigershell.service'
echo 'When the desktop layout is available, run: desk setup'
echo "To return to stock Kali, run: $lib/uninstall.sh"
