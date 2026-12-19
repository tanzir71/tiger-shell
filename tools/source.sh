#!/bin/bash
# Shared checkout for the pinned applications. Sourced by their build scripts.
set -euo pipefail
tools=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
app=$(cd -- "$(dirname -- "${BASH_SOURCE[1]}")" && pwd -P)
name=${app##*/}
work=$tools/work
[[ $(uname -s) == Linux ]] || { echo 'Build the packages in Kali Linux.' >&2; exit 4; }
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
arch=$(dpkg --print-architecture)
mkdir -p "$work"
build=$(mktemp -d "$work/$name.XXXXXXXX")
trap 'rm -rf -- "$build"' EXIT
src=$build/source
stage=$build/package
mkdir -p "$stage/DEBIAN"
git init -q "$src"
git -C "$src" fetch -q --depth=1 --no-tags "${pin[0]}.git" "${pin[1]}"
git -C "$src" -c core.autocrlf=false checkout -q --detach FETCH_HEAD
[[ $(git -C "$src" rev-parse HEAD) == "${pin[1]}" ]]
export SOURCE_DATE_EPOCH
SOURCE_DATE_EPOCH=$(git -C "$src" show -s --format=%ct HEAD)
for patch in "$app"/patches/*.patch; do
    git -C "$src" apply --recount --whitespace=error "$patch"
done

pack() {
    local package=$1
    local output="${package}_${version}_${arch}.deb"
    dpkg-deb --root-owner-group --build "$stage" "$build/$output"
    [[ $(dpkg-deb -f "$build/$output" Package) == "$package" ]]
    [[ $(dpkg-deb -f "$build/$output" Version) == "$version" ]]
    mv -f -- "$build/$output" "$work/$output"
    echo "Built $work/$output"
}
