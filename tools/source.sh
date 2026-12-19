#!/bin/bash
# Shared checkout for the pinned applications. Sourced by their build scripts.
set -euo pipefail
tools=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
app=$(cd -- "$(dirname -- "${BASH_SOURCE[1]}")" && pwd -P)
name=${app##*/}
source "$tools/package.sh"
mapfile -t pin < <(python3 -I - "$app/pin.toml" <<'PY'
import sys, tomllib
with open(sys.argv[1], "rb") as f:
    pin = tomllib.load(f)
for field in ("repository", "commit", "version"):
    print(pin[field])
PY
)
[[ ${#pin[@]} == 3 && ${pin[0]} =~ ^https://github.com/[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+$ \
    && ${pin[1]} =~ ^[0-9a-f]{40}$ && ${pin[2]} =~ ^[0-9][a-zA-Z0-9.+~-]*$ ]] ||
    { echo "Check $name/pin.toml." >&2; exit 2; }
version=${pin[2]}
src=$build/source
git init -q "$src"
git -C "$src" fetch -q --depth=1 --no-tags "${pin[0]}.git" "${pin[1]}"
git -C "$src" -c core.autocrlf=false checkout -q --detach FETCH_HEAD
[[ $(git -C "$src" rev-parse HEAD) == "${pin[1]}" ]]
export SOURCE_DATE_EPOCH
SOURCE_DATE_EPOCH=$(git -C "$src" show -s --format=%ct HEAD)
for patch in "$app"/patches/*.patch; do
    git -C "$src" apply --whitespace=error "$patch"
done
