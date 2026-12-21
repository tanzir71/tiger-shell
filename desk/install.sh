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
    /usr/bin/python3 -Es -c 'from tigershell.activation import _shell; _shell(False)'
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
session=/usr/share/kxmlgui5/konsole/sessionui.rc
if [[ -L $session || ( -e $session && ! -f $lib/.checkout-install ) ]] ||
        { [[ -e $session ]] && ! cmp -s "$session" "$share/plasma/menus/sessionui.rc"; }; then
    echo "Existing Konsole menu at $session. Keep a copy and move it before installing." >&2
    exit 1
fi
if [[ ! -f $lib/.checkout-install ]]; then
    for target in "$lib" "$share" /usr/bin/desk /usr/share/zsh/vendor-completions/_desk /etc/zsh/zshrc.d/tiger.zsh \
                  /usr/share/kwin/tabbox/io.github.tanzir71.tigershell.switcher \
                  /usr/share/kwin/outline/io.github.tanzir71.tigershell \
                  /usr/share/plasma/look-and-feel/io.github.tanzir71.tigershell.desktop \
                  /usr/share/plasma/shells/io.github.tanzir71.tigershell.desktop \
                  /usr/share/kwin/scripts/io.github.tanzir71.tigershell.{front,arrange} "$units"/app-io.github.tanzir71.tigershell{,.ui}.service; do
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
    file mawk zsh konsole dolphin wl-clipboard xdg-desktop-portal-kde qt6-xdgdesktopportal-platformtheme \
    libseccomp2 libimage-exiftool-perl openssl \
    qt5-xdgdesktopportal-platformtheme libkf6config-bin systemsettings kdialog \
    appmenu-gtk3-module qml6-module-org-kde-plasma-workspace keepassxc fonts-noto-core kwin-style-aurorae \
    sddm libpam-kwallet5 ksshaskpass kwin-wayland qml6-module-qtquick-controls qml6-module-qtquick-layouts qml6-module-qtquick-templates \
    plymouth plymouth-label plymouth-themes gcc libc6-dev libpng-dev kscreen libkscreen-bin \
    qdbus-qt6 pkexec python3-pil python3-pyside6.qtquick python3-pyside6.qtqml python3-pyside6.qtdbus \
    python3-pyside6.qtsvg python3-pyside6.qtquickcontrols2 qml6-module-org-kde-layershell \
    qml6-module-qtquick-window qml6-module-qtquick-effects qml6-module-qtquick-dialogs qml6-module-qtqml qml6-module-qtqml-workerscript \
    plasma-pa qml6-module-org-kde-pipewire qml6-module-org-kde-notificationmanager network-manager plasma-nm iw bluez wireplumber pipewire-bin brightnessctl upower qml6-module-qtqml-models \
    qml6-module-org-kde-bluezqt power-profiles-daemon \
    kde-spectacle tesseract-ocr tesseract-ocr-eng tesseract-ocr-ben xdg-utils xdg-user-dirs \
    tealdeer man-db iproute2 kdeconnect libglib2.0-bin sound-theme-freedesktop ieee-data avahi-daemon arp-scan \
    cryptsetup-bin fdisk util-linux e2fsprogs udev udisks2 gnome-disk-utility fcitx5 fcitx5-m17n m17n-db qt-style-kvantum

install -d "$lib" "$share" "$units"
/usr/bin/python3 -I fetch_tldr.py "$share/tldr"
install -m 0644 /dev/null "$lib/.checkout-install"
cc -O3 -ffast-math -fopenmp wallpapers/weave.c -o "$lib/weave.new" -lpng -lm
mv -f "$lib/weave.new" "$lib/weave"
copy_tree() {
    local source=$1 destination=$2 file
    [[ -d $source ]] || return 0
    while IFS= read -r -d '' file; do
        install -D -m 0644 -- "$file" "$destination/${file#"$source"/}"
    done < <(find "$source" -type f ! -name '*.pyc' ! -path '*/__pycache__/*' -print0)
}
for folder in tigershell ui; do copy_tree "$folder" "$lib/$folder"; done
install -D -m 0644 themes/{__init__,build}.py -t "$lib/themes"
for theme in themes/out/*; do
    install -D -m 0644 "$theme"/*.colors -t /usr/share/color-schemes
    install -D -m 0644 "$theme"/*.colorscheme "$theme"/*.profile -t /usr/share/konsole
    copy_tree "$theme/plasma" /usr/share/plasma/desktoptheme
    copy_tree "$theme/kvantum" /usr/share/Kvantum
    install -D -m 0644 "$theme"/*.theme -t /usr/share/org.kde.syntax-highlighting/themes
done
for folder in registry themes wallpapers fonts plasma shell; do copy_tree "$folder" "$share/$folder"; done
copy_tree icons/ui "$share/icons/ui"
install -m 0644 icons/*.png "$share/icons/"
for theme in TigerShell TigerShell-Light; do
    copy_tree "icons/$theme" "/usr/share/icons/$theme"
done
copy_tree ../docs "$share/docs"
python3 -I offline.py "$share/docs"
copy_tree plasma/kwin/front /usr/share/kwin/scripts/io.github.tanzir71.tigershell.front
copy_tree plasma/kwin/arrange /usr/share/kwin/scripts/io.github.tanzir71.tigershell.arrange
copy_tree plasma/tabbox/tiger /usr/share/kwin/tabbox/io.github.tanzir71.tigershell.switcher
copy_tree plasma/outline /usr/share/kwin/outline/io.github.tanzir71.tigershell
copy_tree plasma/look-and-feel /usr/share/plasma/look-and-feel/io.github.tanzir71.tigershell.desktop
shell_theme=/usr/share/plasma/shells/io.github.tanzir71.tigershell.desktop
install -Dm0644 plasma/lock/metadata.json "$shell_theme/metadata.json"
install -Dm0644 plasma/look-and-feel/contents/lockscreen/LockScreen.qml sddm/tiger-shell/Greeter.qml \
    -t "$shell_theme/contents/lockscreen"
copy_tree plasma/aurorae /usr/share/aurorae/themes
copy_tree sddm/tiger-shell /usr/share/sddm/themes/tiger-shell
install -m 0755 sddm/set-login-theme "$lib/set-login-theme"
install -m 0755 practice/practice-session "$lib/practice-session"
install -m 0644 practice/practice-php.conf "$lib/practice-php.conf"
install -m 0755 watch/check-home-network "$lib/check-home-network"
install -m 0755 phone-start "$lib/phone-start"
install -Dm0644 watch/tiger-keyboard.{socket,service} -t /usr/lib/systemd/system
install -Dm0644 udev/91-tiger-keyboard.rules -t /usr/lib/udev/rules.d
if [[ -d /run/systemd/system ]]; then
    systemctl daemon-reload
    systemctl enable --now tiger-keyboard.socket
    udevadm control --reload-rules
else
    systemctl enable tiger-keyboard.socket
fi
install -m 0755 polkit/stick-storage "$lib/stick-storage"
install -Dm0644 polkit/*.policy -t /usr/share/polkit-1/actions/
install -m 0644 practice/*.{socket,service} -t /usr/lib/systemd/system/
systemctl daemon-reload
install -D -m 0644 sddm/tiger-shell.conf /etc/sddm.conf.d/tiger-shell.conf
copy_tree plymouth/tiger-shell /usr/share/plymouth/themes/tiger-shell
install -m 0644 ../docs/assets/brand/tiger-shell-128.png /usr/share/plymouth/themes/tiger-shell/tiger-shell.png
copy_tree plasma/tigershell /usr/share/plasma/tigershell
install -Dm0644 ui/kit/ActionMenu.qml ui/kit/Notice.qml ui/kit/Sizing.js -t /usr/share/plasma/tigershell
for widget in plasma/plasmoids/*; do
    copy_tree "$widget" "/usr/share/plasma/plasmoids/io.github.tanzir71.tigershell.${widget##*/}"
done
install -D -m 0644 apps/*.desktop -t /usr/share/applications
install -Dm0644 plasma/menus/tiger-file.desktop -t /usr/share/kio/servicemenus
install -Dm0644 plasma/menus/sessionui.rc -t /usr/share/kxmlgui5/konsole
install -D -m 0644 apps/kglobalaccel/*.desktop -t /usr/share/kglobalaccel
install -D -m 0644 fonts/*.ttf -t /usr/share/fonts/truetype/tigershell
install -D -m 0644 ../docs/assets/brand/tiger-shell.svg /usr/share/icons/hicolor/scalable/apps/tiger-shell.svg
for app in toolbox watch ingle slate phone; do
    install -D -m 0644 "icons/$app.png" "/usr/share/icons/hicolor/256x256/apps/tiger-$app.png"
done
install -D -m 0644 plasma/config/tiger-shell.sh /etc/xdg/plasma-workspace/env/tiger-shell.sh
skel_files=(kdeglobals kwinrc kscreenlockerrc kiorc kwalletrc kded5rc KDE/UserFeedback.conf
            autostart/org.kde.discover.notifier.desktop)
for file in "${skel_files[@]}"; do
    if [[ ! -e $lib/skel/$file && ! -e $lib/skel/$file.absent ]]; then
        if [[ -f /etc/skel/.config/$file ]]; then
            install -D -m 0600 "/etc/skel/.config/$file" "$lib/skel/$file"
        else
            install -D -m 0600 /dev/null "$lib/skel/$file.absent"
        fi
    fi
done
/bin/bash plasma/config/defaults.sh
install -Dm0644 plasma/config/tiger-shell.js -t /etc/firefox-esr
sh plasma/config/browser-policy.sh install
install -Dm0644 plasma/config/silent.desktop /etc/skel/.config/autostart/org.kde.discover.notifier.desktop
for file in "${skel_files[@]}"; do
    install -m 0600 "/etc/skel/.config/$file" "$lib/skel/$file.installed"
done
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
if [[ -z ${SUDO_USER:-} || $SUDO_USER == root ]]; then
    echo 'For editable terminal lines, run desk/install.sh as the signed-in user.'
fi
echo 'Installed. Sign out and back in for the active window script.'
echo 'To start the desk at login, run: systemctl --user enable --now app-io.github.tanzir71.tigershell.service app-io.github.tanzir71.tigershell.ui.service'
echo 'To replace your panels with the Tiger Shell bar and dock, run: desk setup'
echo 'To use the new start-up screen, run: sudo plymouth-set-default-theme -R tiger-shell'
echo "To return to stock Kali, run: $lib/uninstall.sh"
