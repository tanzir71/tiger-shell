#!/bin/bash
# Rebuild the same Kali source as the image. The Bluetooth backend lives in kdeconnect-libs.
set -euo pipefail
name=kdeconnect
source "$(dirname -- "$0")/../package.sh"
source_version=26.08.3-1
version=$source_version+tiger1
cd "$build"
apt-get source --only-source "kdeconnect=$source_version"
sha256sum --check - <<'SUMS'
f554a190cc15039f12af14b1f4ccdb3754a308327623a750bc3f4f59b59239fd  kdeconnect_26.08.3.orig.tar.xz
7e41f6c4e97d36e840fc95bbebf4a8c3b3f24ee5b04212c84d251dfa5b18abf5  kdeconnect_26.08.3-1.debian.tar.xz
SUMS
cd kdeconnect-26.08.3
[[ $(dpkg-parsechangelog -S Version) == "$source_version" ]]
# This revision already lists qt6-connectivity-dev. Keep it mandatory.
if ! grep -Eq '^[[:space:]]+qt6-connectivity-dev([ ,]|$)' debian/control; then
    sed -i '/^Build-Depends:/a\               qt6-connectivity-dev,' debian/control
fi
for patch in "$tools"/kdeconnect/patches/*.patch; do
    GIT_CEILING_DIRECTORIES="$build" git apply --whitespace=error "$patch"
done
cp -R -- "$tools/kdeconnect/tigervoice" plugins/
cp -- "$tools/kdeconnect/tigerfiles.h" plugins/share/
cp -- "$tools/kdeconnect/runcommandplugin.cpp" plugins/runcommand/
cat > debian/changelog.new <<EOF
kdeconnect ($version) kali-rolling; urgency=medium

  * Require the Bluetooth link provider for Tiger Shell.

 -- Tiger Shell <tanzir71@users.noreply.github.com>  Sat, 19 Dec 2026 00:00:00 +0000

EOF
cat debian/changelog >> debian/changelog.new
mv debian/changelog.new debian/changelog
export DEB_BUILD_OPTIONS="${DEB_BUILD_OPTIONS:-} nocheck"
dpkg-buildpackage -us -uc -b
cd "$build"
packages=(kdeconnect kdeconnect-libs qml6-module-org-kde-kdeconnect)
for package in "${packages[@]}"; do
    file="${package}_${version}_${arch}.deb"
    [[ $(dpkg-deb -f "$file" Version) == "$version" ]]
    [[ $(dpkg-deb -f "$file" Package) == "$package" ]]
done
[[ $(dpkg-deb -f "kdeconnect-libs_${version}_${arch}.deb" Depends) == *libqt6bluetooth6* ]]
for package in "${packages[@]}"; do
    mv -f -- "${package}_${version}_${arch}.deb" "$work/"
done
echo "Built KDE Connect $version with Bluetooth in $work"
