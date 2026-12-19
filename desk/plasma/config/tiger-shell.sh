#!/bin/sh
# Sourced by Plasma before applications start.
case ":${GTK_MODULES:-}:" in
    *:appmenu-gtk-module:*) ;;
    *) export GTK_MODULES="${GTK_MODULES:+$GTK_MODULES:}appmenu-gtk-module" ;;
esac
