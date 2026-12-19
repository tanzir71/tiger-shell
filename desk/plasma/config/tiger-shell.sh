#!/bin/sh
# Sourced by Plasma before applications start.
# KWin has no GTK shell protocol. On Wayland the module would hide menu bars that it cannot export.
if [ "${XDG_SESSION_TYPE:-}" = x11 ]; then
    case ":${GTK_MODULES:-}:" in
        *:appmenu-gtk-module:*) ;;
        *) export GTK_MODULES="${GTK_MODULES:+$GTK_MODULES:}appmenu-gtk-module" ;;
    esac
fi
