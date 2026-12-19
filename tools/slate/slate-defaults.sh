#!/bin/sh
# Plasma reads this on sign-in. A personal choice in ~/.config still wins.
if [ -x /usr/bin/slate ]; then
    case ":${XDG_CONFIG_DIRS:-/etc/xdg}:" in
        *:/etc/xdg/tigershell-defaults:*) ;;
        *) export XDG_CONFIG_DIRS="/etc/xdg/tigershell-defaults:${XDG_CONFIG_DIRS:-/etc/xdg}" ;;
    esac
fi
