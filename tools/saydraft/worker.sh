#!/bin/bash
# Keep the listener on fd 0. Never start the model in an unrestricted process.
set -eu
worker=(/opt/saydraft/bin/python3 -I -B -m saydraft --worker)
if /usr/bin/systemd-run --quiet --user --scope -p IPAddressDeny=any "${worker[@]}"; then
    exit 0
fi
exec /usr/bin/unshare --user --map-current-user --net -- "${worker[@]}" --private-network
