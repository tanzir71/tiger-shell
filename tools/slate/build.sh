#!/bin/bash
set -euo pipefail
source "$(dirname -- "$0")/../source.sh"
cd "$src"
install -m 0644 "$app/tiger.rs" "$app/Welcome.md" apps/desktop/src-tauri/src/
install -m 0644 "$tools/../desk/themes/out/monsoon/slate.css" apps/desktop/src-tauri/src/monsoon.css
python3 -I "$app/markdown.py" "$src"
[[ $(pnpm --version) == 10.14.0 ]] || { echo 'Slate needs pnpm 10.14.0.' >&2; exit 4; }
pnpm install --frozen-lockfile
export CARGO_TARGET_DIR="$build/target"
pnpm --filter @slate/desktop exec tauri build --no-bundle --no-sign --ci -- --locked

install -Dm0755 "$CARGO_TARGET_DIR/release/slate-desktop" "$stage/usr/bin/slate"
install -Dm0644 "$tools/../desk/icons/slate.png" "$stage/usr/share/icons/hicolor/256x256/apps/slate.png"
install -Dm0644 "$app/com.slate.workspace.desktop" "$stage/usr/share/applications/com.slate.workspace.desktop"
install -Dm0644 "$app/mimeapps.list" "$stage/etc/xdg/tigershell-defaults/mimeapps.list"
install -Dm0644 "$app/slate-defaults.sh" "$stage/etc/xdg/plasma-workspace/env/slate-defaults.sh"
install -d "$stage/usr/share/doc/slate"
printf '%s\n' 'Copyright Tanzir Rahman. Shipped in Tiger Shell by its owner.' > "$stage/usr/share/doc/slate/copyright"

cd "$build"
mkdir debian
cat > debian/control <<'EOF'
Source: slate
Section: editors
Priority: optional
Maintainer: Tiger Shell <tanzir71@users.noreply.github.com>

Package: slate
Architecture: any
Description: Markdown notes in local folders
EOF
deps=$(dpkg-shlibdeps -O -e"$stage/usr/bin/slate")
deps=${deps#shlibs:Depends=}
[[ $deps == *libwebkit2gtk-4.1-0* ]] || deps="libwebkit2gtk-4.1-0, $deps"
cat > "$stage/DEBIAN/control" <<EOF
Package: slate
Version: $version
Architecture: $arch
Section: editors
Priority: optional
Maintainer: Tiger Shell <tanzir71@users.noreply.github.com>
Depends: $deps
Homepage: ${pin[0]}
Description: Write and organise Markdown notes on the Tiger Shell desk
EOF
printf '%s\n' /etc/xdg/tigershell-defaults/mimeapps.list /etc/xdg/plasma-workspace/env/slate-defaults.sh > "$stage/DEBIAN/conffiles"
pack slate
