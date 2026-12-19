#!/bin/bash
# Applied to the skeleton only. Existing Plasma users keep their own preferences.
set -euo pipefail
config=/etc/skel/.config
install -d "$config"
write() {
    kwriteconfig6 --file "$config/$1" --group "$2" --key "$3" "$4"
}
write kdeglobals KDE AnimationDurationFactor 0
write kdeglobals KDE SingleClick false
for key in font menuFont toolBarFont smallestReadableFont; do
    write kdeglobals General "$key" 'Geist,10,-1,5,400,0,0,0,0,0'
done
write kdeglobals General fixed 'Geist Mono,10,-1,5,400,0,0,0,0,0'
write kdeglobals WM activeFont 'Geist,10,-1,5,500,0,0,0,0,0'
for effect in blur contrast wobblywindows; do
    write kwinrc Plugins "${effect}Enabled" false
done
