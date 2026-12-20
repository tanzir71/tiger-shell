#!/bin/bash
# The checkout installer writes the skeleton. Packages use the new user's config at first login.
set -euo pipefail
config=${1:-/etc/skel/.config}
install -d "$config"
write() {
    kwriteconfig6 --file "$config/$1" --group "$2" --key "$3" "$4"
}
write kdeglobals KDE AnimationDurationFactor 0
write kdeglobals KDE SingleClick false
write kdeglobals KDE LookAndFeelPackage io.github.tanzir71.tigershell.desktop
write ksmserverrc General confirmLogout false
for profile in AC Battery LowBattery; do
    kwriteconfig6 --file "$config/powerdevilrc" --group "$profile" --group SuspendAndShutdown --key PowerButtonAction 0
done
write kiorc Confirmations ConfirmTrash false
write kiorc Confirmations ConfirmDelete true
write kiorc 'Executable scripts' behaviourOnLaunch alwaysAsk
write kwalletrc Wallet Enabled true
write kwalletrc Wallet 'First Use' false
write kwalletrc Wallet 'Default Wallet' kdewallet
write kwalletrc Wallet 'Local Wallet' kdewallet
write kwalletrc Wallet 'Use One Wallet' true
# KDED 6 still stores module autoload switches in kded5rc.
write kded5rc Module-kded_plasma_welcome autoload false
write KDE/UserFeedback.conf UserFeedback Enabled false
write kdeglobals Icons Theme TigerShell
# Every Qt program's buttons, lists and menus, drawn by Kvantum from the theme's own SVG.
write kdeglobals KDE widgetStyle kvantum
write Kvantum/kvantum.kvconfig General theme TigerMonsoon
# Files and Terminal keep surface.sidebar around their views: build.py SIDE_APPS.
write Kvantum/kvantum.kvconfig Applications TigerMonsoonSide dolphin,konsole
# Kate as in R18.17: a blank page, 16 px side icons, no address row or mini map, the theme's code colours,
# and only the line and the language at the foot.
write katerc General 'Show welcome view for new window' false
write katerc General 'Icon size for left and right sidebar buttons' 16
write katerc General 'Show Url Nav Bar' false
write katerc 'KTextEditor Renderer' 'Auto Color Theme Selection' false
write katerc 'KTextEditor Renderer' 'Color Theme' TigerMonsoon
for key in 'Scroll Bar MiniMap' 'Show Statusbar Input Mode' 'Show Statusbar Tab Settings' \
        'Show Statusbar Dictionary' 'Statusbar Line Column Compact Mode'; do
    write katerc 'KTextEditor View' "$key" false
done
# Qt 6 font strings. With only ten fields, Qt reads 400 on the old weight scale as Black.
for key in font menuFont toolBarFont smallestReadableFont; do
    write kdeglobals General "$key" 'Geist,10,-1,5,400,0,0,0,0,0,0,0,0,0,0,1'
done
write kdeglobals General menuFont 'Geist,9,-1,5,400,0,0,0,0,0,0,0,0,0,0,1'
write kdeglobals General fixed 'Geist Mono,10,-1,5,400,0,0,0,0,0,0,0,0,0,0,1'
write kdeglobals WM activeFont 'Geist,9,-1,5,500,0,0,0,0,0,0,0,0,0,0,1'
if ! grep -q '^\[Desktops\]' "$config/kwinrc" 2>/dev/null; then
    write kwinrc Desktops Number 1
    write kwinrc Desktops Name_1 Home
elif [[ $config == "${XDG_CONFIG_HOME:-$HOME/.config}" &&
        $(kreadconfig6 --file "$config/kwinrc" --group Desktops --key Number) == 1 &&
        -z $(kreadconfig6 --file "$config/kwinrc" --group Desktops --key Name_1) ]]; then
    # KWin already gave the new account its first desktop before packaged first login.
    manager=org.kde.KWin.VirtualDesktopManager
    first=$(qdbus6 org.kde.KWin /VirtualDesktopManager "$manager.current" 2>/dev/null || true)
    if [[ -n $first && $first == "$(kreadconfig6 --file "$config/kwinrc" --group Desktops --key Id_1)" ]]; then
        qdbus6 org.kde.KWin /VirtualDesktopManager "$manager.setDesktopName" "$first" Home
    fi
fi
decoration=org.kde.kdecoration2
write kwinrc "$decoration" library org.kde.kwin.aurorae.v2
write kwinrc "$decoration" theme __aurorae__svg__TigerMonsoon
write kwinrc "$decoration" ButtonsOnLeft ''
write kwinrc "$decoration" ButtonsOnRight IAX
write kwinrc "$decoration" BorderSizeAuto false
write kwinrc "$decoration" BorderSize Normal
write kwinrc Windows ElectricBorderTiling true
write kwinrc Windows ElectricBorderMaximize true
write kwinrc Plugins io.github.tanzir71.tigershell.arrangeEnabled true
write kwinrc Plugins desktopchangeosdEnabled false
write kwinrc TabBox LayoutName io.github.tanzir71.tigershell.switcher
write kwinrc TabBox ShowTabBox true
write kwinrc TabBox HighlightWindows false
write kwinrc Outline QmlPath kwin/outline/io.github.tanzir71.tigershell/outline.qml
install -D -m 0644 /dev/null "$config/tigershell/shortcuts-first-login"
for effect in blur contrast wobblywindows; do
    write kwinrc Plugins "${effect}Enabled" false
done
# Terminal and Files as in the pictures: no toolbars, scroll bar or status bar, and Files in rows.
# KXmlGui keeps toolbar visibility only in a QMainWindow.saveState() blob. Terminal's has both
# toolbars hidden. Files' is the one Dolphin saves, with the toolbar's shown flag cleared and the
# places panel 196 wide, its other panels closed. Dolphin reads [State], Konsole [MainWindow].
home=$(dirname "$config")
kwriteconfig6 --file "$home/.local/state/konsolestaterc" --group MainWindow --key State \
    'AAAA/wAAAAD9AAAAAAAAA+gAAAJYAAAABAAAAAQAAAAIAAAACPwAAAABAAAAAgAAAAIAAAAWAG0AYQBpAG4AVABvAG8AbABCAGEAcgAAAAAA/////wAAAAAAAAAAAAAAHABzAGUAcwBzAGkAbwBuAFQAbwBvAGwAYgBhAHIAAAAAEf////8AAAAAAAAAAA=='
# Kate's has its main toolbar and the one that holds the menu button hidden: the bar shows its menus.
kwriteconfig6 --file "$home/.local/state/katestaterc" --group MainWindow --key State \
    'AAAA/wAAAAD9AAAAAAAAAoAAAAGUAAAABAAAAAQAAAAIAAAACPwAAAABAAAAAgAAAAMAAAAWAG0AYQBpAG4AVABvAG8AbABCAGEAcgAAAAAA/////wAAAAAAAAAAAAAAGABoAGEAbQBiAHUAcgBnAGUAcgBCAGEAcgAAAAHx/////wAAAAAAAAAAAAAAGgBwAHIAbwBqAGUAYwB0AHAAbAB1AGcAaQBuAAAAAAD/////AAAAAAAAAAA='
kwriteconfig6 --file "$home/.local/state/dolphinstaterc" --group State --key State \
    'AAAA/wAAAAD9AAAAAwAAAAAAAADEAAAB5/wCAAAAAvsAAAAWAGYAbwBsAGQAZQByAHMARABvAGMAawAAAAAA/////wAAAAAA////+wAAABQAcABsAGEAYwBlAHMARABvAGMAawEAAAAuAAAB5wAAAFMA////AAAAAQAAAAAAAAAA/AIAAAAB+wAAABAAaQBuAGYAbwBEAG8AYwBrAAAAAAD/////AAAAAAD///8AAAADAAAAAAAAAAD8AQAAAAH7AAAAGAB0AGUAcgBtAGkAbgBhAGwARABvAGMAawAAAAAA/////wAAAAAA////AAABhAAAAecAAAAEAAAABAAAAAgAAAAI/AAAAAEAAAACAAAAAQAAABYAbQBhAGkAbgBUAG8AbwBsAEIAYQByAAAAAAD/////AAAAAAAAAAA='
write konsolerc TabBar TabBarVisibility ShowTabBarWhenNeeded
write dolphinrc DetailsMode ExpandableFolders false
write dolphinrc DetailsMode HighlightEntireRow true
write dolphinrc DetailsMode IconSize 16
write dolphinrc DetailsMode PreviewSize 22
write dolphinrc 'KFileDialog Settings' 'Places Icons Auto-resize' false
write dolphinrc 'KFileDialog Settings' 'Places Icons Static Size' 16
write dolphinrc General ShowStatusBar Disabled
write dolphinrc General GlobalViewProps true
write dolphinrc General ShowSelectionToggle false
# X-ray can resolve a folder from Dolphin's caption only when it is a full local path.
write dolphinrc General ShowFullPathInTitlebar true
views="$home/.local/share/dolphin/view_properties/global/.directory"
install -d "$(dirname "$views")"
for pair in Version=4 ViewMode=1 PreviewsShown=true \
            VisibleRoles=Details_text,Details_modificationtime,Details_size; do
    kwriteconfig6 --file "$views" --group Dolphin --key "${pair%%=*}" "${pair#*=}"
done
# Leave existing bookmarks and sidebar choices alone. The separator tells KIO
# to retain the group settings while adding its localized first-login places.
places="$home/.local/share/user-places.xbel"
if [[ ! -e $places && ! -L $places ]]; then
    (umask 077; set -C; cat "$(dirname "$0")/user-places.xbel" > "$places")
fi
kwriteconfig6 --file "$config/kscreenlockerrc" --group Greeter --key WallpaperPlugin org.kde.image
kwriteconfig6 --file "$config/kscreenlockerrc" --group Greeter --group Wallpaper \
    --group org.kde.image --group General --key Image file:///usr/share/tigershell/wallpapers/monsoon.jpg
