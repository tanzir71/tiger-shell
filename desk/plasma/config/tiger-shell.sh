#!/bin/sh
# Sourced by Plasma before applications start.
# Use the desktop's FileChooser portal for toolkit-native open and save dialogs.
export GTK_USE_PORTAL="${GTK_USE_PORTAL:-1}"
export QT_QPA_PLATFORMTHEME="${QT_QPA_PLATFORMTHEME:-xdgdesktopportal}"
# KWin has no GTK shell protocol. On Wayland the module would hide menu bars that it cannot export.
if [ "${XDG_SESSION_TYPE:-}" = x11 ]; then
    case ":${GTK_MODULES:-}:" in
        *:appmenu-gtk-module:*) ;;
        *) export GTK_MODULES="${GTK_MODULES:+$GTK_MODULES:}appmenu-gtk-module" ;;
    esac
fi
