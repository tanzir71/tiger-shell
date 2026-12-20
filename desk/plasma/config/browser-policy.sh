#!/bin/sh
# Firefox reads one policy file. Leave an existing system or distributor policy in charge.
set -eu
file=/etc/firefox/policies/policies.json
ours=/usr/share/tigershell/plasma/config/policies.json
case "$1" in
    install)
        for policy in "$file" /usr/lib/firefox/distribution/policies.json /usr/lib/firefox-esr/distribution/policies.json; do
            if [ -e "$policy" ] || [ -L "$policy" ]; then exit 0; fi
        done
        install -d /etc/firefox/policies
        ln -sT "$ours" "$file"
        ;;
    remove)
        if [ "$(readlink "$file" || true)" = "$ours" ]; then rm -- "$file"; fi
        ;;
    *) exit 2 ;;
esac
