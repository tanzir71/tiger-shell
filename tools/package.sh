#!/bin/bash
# Stage a Debian package in a private directory, then publish a complete file.
set -euo pipefail
tools=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
work=$tools/work
[[ $(uname -s) == Linux ]] || { echo 'Build the packages in Kali Linux.' >&2; exit 4; }
arch=$(dpkg --print-architecture)
mkdir -p "$work"
build=$(mktemp -d "$work/$name.XXXXXXXX")
trap 'rm -rf -- "$build"' EXIT
stage=$build/package
mkdir -p "$stage/DEBIAN"

pack() {
    local package=$1
    local output="${package}_${version}_${arch}.deb"
    chmod 0755 "$stage" "$stage/DEBIAN"
    dpkg-deb --root-owner-group --build "$stage" "$build/$output"
    [[ $(dpkg-deb -f "$build/$output" Package) == "$package" ]]
    [[ $(dpkg-deb -f "$build/$output" Version) == "$version" ]]
    mv -f -- "$build/$output" "$work/$output"
    echo "Built $work/$output"
}
