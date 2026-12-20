#!/bin/sh
# Sourced by Plasma before applications start.
# Use the desktop's FileChooser portal for toolkit-native open and save dialogs.
export GTK_USE_PORTAL="${GTK_USE_PORTAL:-1}"
export QT_QPA_PLATFORMTHEME="${QT_QPA_PLATFORMTHEME:-xdgdesktopportal}"
# Last place Plasma looks for launcher IDs. Real packages always win.
fallback=/usr/share/tigershell/plasma/fallback
case ":${XDG_DATA_DIRS:-}:" in
    *:"$fallback":*) ;;
    *) export XDG_DATA_DIRS="${XDG_DATA_DIRS:-/usr/local/share:/usr/share}:$fallback" ;;
esac
unset fallback
# KWin has no GTK shell protocol. On Wayland the module would hide menu bars that it cannot export.
if [ "${XDG_SESSION_TYPE:-}" = x11 ]; then
    case ":${GTK_MODULES:-}:" in
        *:appmenu-gtk-module:*) ;;
        *) export GTK_MODULES="${GTK_MODULES:+$GTK_MODULES:}appmenu-gtk-module" ;;
    esac
fi
