#!/bin/bash
# Remove only files owned by the checkout installer. Keep all user settings and data.
set -euo pipefail
lib=/usr/lib/tigershell
if [[ ! -f $lib/.checkout-install ]]; then
    echo 'This copy was not installed by desk/install.sh. Check the package manager.' >&2
    exit 4
fi
if (( EUID != 0 )); then
    if [[ -f $lib/tigershell/cli.py ]]; then
        if ! desk setup --undo; then
            state=${XDG_DATA_HOME:-$HOME/.local/share}/tigershell
            if [[ -e $state/panels.json || -e $state/plasma-shortcuts.json || -e $state/appearance.json ]] ||
                    grep -q '^[[:space:]]*\[' "$state/shortcuts.json" 2>/dev/null; then
                echo 'Restore your panels, shortcuts and appearance from Plasma with desk setup --undo before removing Tiger Shell.' >&2
                exit 1
            fi
        fi
    fi
    systemctl --user disable --now app-io.github.tanzir71.tigershell{.ui,}.service
    for app in io.github.tanzir71.tigershell org.kde.kdeconnect.daemon; do
        (cd "$lib" && /usr/bin/python3 -Es -m tigershell.portal remove "$app") ||
            echo "Check the saved remote desktop permission for $app in Plasma."
    done
    (cd "$lib" && /usr/bin/python3 -Es -c 'from tigershell.activation import _shell; _shell(True)')
    sudo -- /bin/bash "$lib/uninstall.sh" --system
    systemctl --user daemon-reload
    echo 'Removed Tiger Shell. Your files are still here. Sign out and back in.'
    exit 0
fi
if [[ ${1:-} != --system ]]; then
    echo "Run $lib/uninstall.sh without sudo from your Plasma session." >&2
    exit 2
fi
if [[ $(readlink /usr/bin/desk || true) == "$lib/desk" ]]; then
    rm -- /usr/bin/desk
fi
rm -f -- /usr/lib/systemd/user/app-io.github.tanzir71.tigershell{,.ui}.service
rm -f -- /usr/lib/systemd/system/tiger-practice@.{service,socket}
rm -f -- /usr/lib/systemd/system/tiger-practice-php.service
rm -f -- /usr/lib/systemd/system/tiger-site-{42000,42001}.service
rm -f -- /usr/share/polkit-1/actions/io.github.tanzir71.tigershell.{stick,practice,login,watch}.policy
systemctl daemon-reload
rm -f -- /usr/share/zsh/vendor-completions/_desk
rm -f -- /etc/zsh/zshrc.d/tiger.zsh
rm -rf -- /usr/share/kwin/scripts/io.github.tanzir71.tigershell.{front,arrange}
rm -rf -- /usr/share/kwin/tabbox/io.github.tanzir71.tigershell.switcher
rm -rf -- /usr/share/kwin/outline/io.github.tanzir71.tigershell
rm -rf -- /usr/share/plasma/look-and-feel/io.github.tanzir71.tigershell.desktop
rm -rf -- /usr/share/plasma/shells/io.github.tanzir71.tigershell.desktop
rm -f -- /etc/skel/.config/tigershell/shortcuts-first-login
rm -rf -- /usr/share/aurorae/themes/Tiger{Monsoon,Padma,Jonaki,Neel}
for theme in Tiger{Monsoon,Padma,Jonaki,Neel}; do
    rm -rf -- "/usr/share/plasma/desktoptheme/$theme"
    rm -f -- "/usr/share/color-schemes/$theme.colors" "/usr/share/konsole/$theme."{profile,colorscheme}
done
rm -rf -- /usr/share/plasma/plasmoids/io.github.tanzir71.tigershell.{stick,island,xray,control,clock,network,dockstyle,power,bluetooth}
rm -f -- /usr/share/plasma/tigershell/{Desk,ActionMenu}.qml /usr/share/plasma/tigershell/Sizing.js
rm -rf -- /usr/share/fonts/truetype/tigershell
rm -f -- /usr/share/applications/io.github.tanzir71.tigershell.{toolbox,watch,ingle,slate,vault,phone}.desktop
rm -f -- /usr/share/applications/io.github.tanzir71.tigershell{,.ui}.desktop
rm -f -- /usr/share/kio/servicemenus/tiger-file.desktop
if cmp -s /usr/share/kxmlgui5/konsole/sessionui.rc /usr/share/tigershell/plasma/menus/sessionui.rc; then
    rm -f -- /usr/share/kxmlgui5/konsole/sessionui.rc
fi
rm -f -- /usr/share/kglobalaccel/io.github.tanzir71.tigershell.{launcher,clips,cheats,control,phone,capture,leave}.desktop
rm -f -- /usr/share/icons/hicolor/scalable/apps/tiger-shell.svg
rm -rf -- /usr/share/icons/TigerShell{,-Light}
rm -f -- /usr/share/icons/hicolor/256x256/apps/tiger-{toolbox,watch,ingle,slate,phone}.png
rm -f -- /etc/xdg/plasma-workspace/env/tiger-shell.sh
if command -v plymouth-set-default-theme >/dev/null && [[ $(plymouth-set-default-theme) == tiger-shell ]]; then
    plymouth-set-default-theme --reset --rebuild-initrd
fi
rm -rf -- /usr/share/plymouth/themes/tiger-shell /usr/share/sddm/themes/tiger-shell
rm -f -- /etc/sddm.conf.d/tiger-shell.conf
if cmp -s /etc/firefox-esr/tiger-shell.js /usr/share/tigershell/plasma/config/tiger-shell.js; then
    rm -f -- /etc/firefox-esr/tiger-shell.js
fi
if [[ -f /usr/share/tigershell/plasma/config/browser-policy.sh ]]; then
    sh /usr/share/tigershell/plasma/config/browser-policy.sh remove
fi
if cmp -s /etc/skel/.local/share/user-places.xbel /usr/share/tigershell/plasma/config/user-places.xbel; then
    rm -f -- /etc/skel/.local/share/user-places.xbel
fi
for file in kdeglobals kwinrc kscreenlockerrc kiorc kwalletrc kded5rc KDE/UserFeedback.conf \
        autostart/org.kde.discover.notifier.desktop; do
    if cmp -s "/etc/skel/.config/$file" "$lib/skel/$file.installed"; then
        if [[ -e $lib/skel/$file.absent ]]; then
            rm -f -- "/etc/skel/.config/$file"
        else
            install -m 0644 "$lib/skel/$file" "/etc/skel/.config/$file"
        fi
    fi
done
rm -rf -- /usr/share/tigershell "$lib"
