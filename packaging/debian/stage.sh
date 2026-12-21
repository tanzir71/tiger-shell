#!/bin/bash
# Run inside the clean source directory created by packaging/build.sh.
set -euo pipefail
base=$PWD/debian/tiger-shell
core=$base-core
look=$base-look
learn=$base-learn
phone=$base-phone
apps=$base-apps
lib=/usr/lib/tigershell
share=/usr/share/tigershell
prefix=io.github.tanzir71.tigershell
tree() {
    local src=$1 dest=$2
    test -d "$src"
    install -d "$dest"
    cp -R -- "$src"/. "$dest"/
}
tree docs "$core$share/docs"
tree desk/plasma/tabbox/tiger "$core/usr/share/kwin/tabbox/$prefix.switcher"
tree desk/plasma/outline "$core/usr/share/kwin/outline/$prefix"
tree desk/plasma/look-and-feel "$core/usr/share/plasma/look-and-feel/$prefix.desktop"
shell_theme=$core/usr/share/plasma/shells/$prefix.desktop
install -Dm0644 desk/plasma/lock/metadata.json "$shell_theme/metadata.json"
install -Dm0644 desk/plasma/look-and-feel/contents/lockscreen/LockScreen.qml desk/sddm/tiger-shell/Greeter.qml \
    -t "$shell_theme/contents/lockscreen"
python3 -I desk/offline.py "$core$share/docs"
tree tldr "$learn$share/tldr"
install -Dm0644 docs/assets/fonts/OFL-Geist.txt -t "$look/usr/share/doc/tiger-shell-look"
install -Dm0644 desk/icons/ui/LICENSE-Phosphor.txt -t "$look/usr/share/doc/tiger-shell-look"
install -Dm0755 weave "$look$lib/weave"
install -Dm0755 debian/desk "$core$lib/desk"
install -d "$core/usr/bin"
ln -s ../lib/tigershell/desk "$core/usr/bin/desk"
install -Dm0644 debian/first-login.desktop "$base/etc/skel/.config/autostart/$prefix.desktop"
install -Dm0755 debian/first-login.sh "$base$lib/first-login"
install -Dm0644 desk/plasma/config/tiger-shell.js -t "$base/etc/firefox-esr"
# KDED starts before first-login.sh. Disable its Welcome Centre for new accounts from the first frame.
install -Dm0644 desk/plasma/config/kded5rc -t "$base/etc/skel/.config"
install -Dm0644 desk/plasma/config/user-places.xbel -t "$base/etc/skel/.local/share"
install -Dm0644 desk/plasma/config/silent.desktop "$base/etc/skel/.config/autostart/org.kde.discover.notifier.desktop"
install -Dm0644 docs/assets/brand/tiger-shell.svg "$look/usr/share/icons/hicolor/scalable/apps/tiger-shell.svg"
install -Dm0644 docs/assets/brand/tiger-shell-128.png "$look/usr/share/plymouth/themes/tiger-shell/tiger-shell.png"
cd desk
for folder in tigershell ui; do tree "$folder" "$core$lib/$folder"; done
for folder in plasma registry shell; do tree "$folder" "$core$share/$folder"; done
for file in arrivals commands devices phone phoneextras _phone_view; do
    install -d "$phone$lib/tigershell/areas"
    mv "$core$lib/tigershell/areas/$file.py" "$phone$lib/tigershell/areas/"
done
install -d "$apps$lib/tigershell/areas"
mv "$core$lib/tigershell/areas/speech.py" "$apps$lib/tigershell/areas/"
install -Dm0644 units/*.service -t "$core/usr/lib/systemd/user"
install -Dm0644 apps/"$prefix"{,.ui}.desktop -t "$core/usr/share/applications"
install -Dm0644 plasma/menus/tiger-file.desktop -t "$core/usr/share/kio/servicemenus"
install -Dm0644 plasma/menus/sessionui.rc -t "$core/usr/share/kxmlgui5/konsole"
install -Dm0644 shell/_desk "$core/usr/share/zsh/vendor-completions/_desk"
install -Dm0644 shell/tiger.zsh "$core/etc/zsh/zshrc.d/tiger.zsh"
install -Dm0644 plasma/config/tiger-shell.sh "$core/etc/xdg/plasma-workspace/env/tiger-shell.sh"
install -Dm0644 apps/kglobalaccel/*.desktop -t "$core/usr/share/kglobalaccel"
tree plasma/tigershell "$core/usr/share/plasma/tigershell"
install -Dm0644 ui/kit/ActionMenu.qml ui/kit/Notice.qml ui/kit/Sizing.js -t "$core/usr/share/plasma/tigershell"
for widget in plasma/plasmoids/*; do
    tree "$widget" "$core/usr/share/plasma/plasmoids/$prefix.${widget##*/}"
done
for script in front arrange; do
    tree "plasma/kwin/$script" "$core/usr/share/kwin/scripts/$prefix.$script"
    sed -i 's/"EnabledByDefault": true/"EnabledByDefault": false/' \
        "$core/usr/share/kwin/scripts/$prefix.$script/metadata.json"
done
for folder in themes wallpapers fonts; do tree "$folder" "$look$share/$folder"; done
install -Dm0644 themes/{__init__,build}.py -t "$look$lib/themes"
for theme in themes/out/*; do
    install -Dm0644 "$theme"/*.colors -t "$look/usr/share/color-schemes"
    install -Dm0644 "$theme"/*.colorscheme "$theme"/*.profile -t "$look/usr/share/konsole"
    tree "$theme/plasma" "$look/usr/share/plasma/desktoptheme"
    tree "$theme/kvantum" "$look/usr/share/Kvantum"
    install -Dm0644 "$theme"/*.theme -t "$look/usr/share/org.kde.syntax-highlighting/themes"
done
tree icons/ui "$look$share/icons/ui"
install -m0644 icons/*.png -t "$look$share/icons"
for theme in TigerShell TigerShell-Light; do tree "icons/$theme" "$look/usr/share/icons/$theme"; done
tree plasma/aurorae "$look/usr/share/aurorae/themes"
tree sddm/tiger-shell "$look/usr/share/sddm/themes/tiger-shell"
tree plymouth/tiger-shell "$look/usr/share/plymouth/themes/tiger-shell"
install -Dm0755 sddm/set-login-theme "$look$lib/set-login-theme"
install -Dm0644 sddm/tiger-shell.conf "$look/usr/lib/sddm/sddm.conf.d/tiger-shell.conf"
install -Dm0644 fonts/*.ttf -t "$look/usr/share/fonts/truetype/tigershell"
install -Dm0755 practice/practice-session "$learn$lib/practice-session"
install -Dm0644 practice/practice-php.conf "$learn$lib/practice-php.conf"
install -Dm0644 practice/*.{socket,service} -t "$learn/usr/lib/systemd/system"
install -Dm0755 watch/check-home-network "$phone$lib/check-home-network"
install -Dm0644 watch/tiger-keyboard.{socket,service} -t "$phone/usr/lib/systemd/system"
install -Dm0644 udev/91-tiger-keyboard.rules -t "$phone/usr/lib/udev/rules.d"
install -Dm0755 polkit/stick-storage "$core$lib/stick-storage"
install -Dm0755 phone-start "$phone$lib/phone-start"
install -Dm0644 udev/90-tiger-touch-nothing.rules -t "$core/usr/lib/udev/rules.d"
install -Dm0644 polkit/00-tiger-touch-nothing.rules -t "$core/usr/share/polkit-1/rules.d"
install -Dm0644 "polkit/$prefix.stick.policy" -t "$core/usr/share/polkit-1/actions"
install -Dm0644 "polkit/$prefix.login.policy" -t "$look/usr/share/polkit-1/actions"
install -Dm0644 "polkit/$prefix.practice.policy" -t "$learn/usr/share/polkit-1/actions"
install -Dm0644 "polkit/$prefix.watch.policy" -t "$phone/usr/share/polkit-1/actions"
for app in toolbox watch phone ingle slate vault; do
    case $app in
        toolbox) dest=$learn ;;
        watch|phone) dest=$phone ;;
        *) dest=$apps ;;
    esac
    install -Dm0644 "apps/$prefix.$app.desktop" -t "$dest/usr/share/applications"
    if [[ $app != vault ]]; then
        install -Dm0644 "icons/$app.png" "$dest/usr/share/icons/hicolor/256x256/apps/tiger-$app.png"
    fi
done
