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
write kdeglobals Icons Theme TigerShell
# Qt 6 font strings. With only ten fields, Qt reads 400 on the old weight scale as Black.
for key in font menuFont toolBarFont smallestReadableFont; do
    write kdeglobals General "$key" 'Geist,10,-1,5,400,0,0,0,0,0,0,0,0,0,0,1'
done
write kdeglobals General fixed 'Geist Mono,10,-1,5,400,0,0,0,0,0,0,0,0,0,0,1'
write kdeglobals WM activeFont 'Geist,10,-1,5,500,0,0,0,0,0,0,0,0,0,0,1'
decoration=org.kde.kdecoration2
write kwinrc "$decoration" library org.kde.kwin.aurorae.v2
write kwinrc "$decoration" theme __aurorae__svg__TigerMonsoon
write kwinrc "$decoration" ButtonsOnLeft ''
write kwinrc "$decoration" ButtonsOnRight IAX
write kwinrc "$decoration" BorderSizeAuto false
write kwinrc "$decoration" BorderSize None
write kwinrc Windows ElectricBorderTiling true
write kwinrc Windows ElectricBorderMaximize true
write kwinrc Plugins io.github.tanzir71.tigershell.arrangeEnabled true
install -D -m 0644 /dev/null "$config/tigershell/shortcuts-first-login"
for effect in blur contrast wobblywindows; do
    write kwinrc Plugins "${effect}Enabled" false
done
kwriteconfig6 --file "$config/kscreenlockerrc" --group Greeter --key WallpaperPlugin org.kde.image
kwriteconfig6 --file "$config/kscreenlockerrc" --group Greeter --group Wallpaper \
    --group org.kde.image --group General --key Image file:///usr/share/tigershell/wallpapers/monsoon.jpg
