#!/bin/bash
set -euo pipefail
source "$(dirname -- "$0")/../source.sh"
cd "$src"
[[ $(pnpm --version) == 10.28.0 ]] || { echo 'Ingle needs pnpm 10.28.0.' >&2; exit 4; }
pnpm install --frozen-lockfile
export CARGO_TARGET_DIR="$build/target"
pnpm tauri build --bundles deb --ci --no-sign -- --locked
shopt -s nullglob
packages=("$CARGO_TARGET_DIR"/release/bundle/deb/*.deb)
[[ ${#packages[@]} == 1 ]] || { echo 'Expected one Ingle release package.' >&2; exit 1; }
# The shared stage starts with an empty control folder. Take Tauri's package metadata instead.
rmdir -- "$stage/DEBIAN"
dpkg-deb --raw-extract "${packages[0]}" "$stage"
[[ -x "$stage/usr/bin/ingle" ]]
[[ $(dpkg-deb -f "${packages[0]}" Architecture) == "$arch" ]]
[[ $(dpkg-deb -f "${packages[0]}" Version) == "${version%%-*}" ]]
sed -i -e 's/^Package: .*/Package: ingle/' \
    -e "s/^Version: .*/Version: $version/" \
    -e 's/^Maintainer:.*/Maintainer: Tiger Shell <tanzir71@users.noreply.github.com>/' \
    "$stage/DEBIAN/control"
grep -q '^Maintainer:' "$stage/DEBIAN/control" ||
    sed -i '1iMaintainer: Tiger Shell <tanzir71@users.noreply.github.com>' "$stage/DEBIAN/control"
# Tauri leaves these out, and the package archive refuses a package without a section.
grep -q '^Section:' "$stage/DEBIAN/control" || sed -i '/^Version:/aSection: utils' "$stage/DEBIAN/control"
grep -q '^Priority:' "$stage/DEBIAN/control" || sed -i '/^Section:/aPriority: optional' "$stage/DEBIAN/control"
# Keep the upstream desktop identity for window matching. The desk provides the visible launcher.
entries=("$stage"/usr/share/applications/*.desktop)
[[ ${#entries[@]} == 1 ]]
sed -i -e '/^NoDisplay=/d' -e '/^\[Desktop Entry\]$/aNoDisplay=true' "${entries[0]}"
install -Dm0644 "$tools/../desk/icons/ingle.png" "$stage/usr/share/icons/hicolor/256x256/apps/ingle.png"
install -d "$stage/usr/share/doc/ingle"
{
    printf '%s\n\n' 'Ingle by Tanzir Rahman. Tiger Shell adds a ten-minute sleep timer and a Keep awake switch.'
    cat LICENSE
} > "$stage/usr/share/doc/ingle/copyright"
if [[ -f NOTICE ]]; then install -m0644 NOTICE "$stage/usr/share/doc/ingle/NOTICE"; fi
if [[ -f $stage/DEBIAN/md5sums ]]; then
    (cd "$stage" && find . -type f ! -path './DEBIAN/*' -printf '%P\0' | sort -z | xargs -0 -r md5sum) > "$stage/DEBIAN/md5sums"
fi
pack ingle
