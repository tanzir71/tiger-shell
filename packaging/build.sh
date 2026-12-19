#!/bin/bash
# Run as a regular user inside the Kali builder. Only the signed repository leaves the build.
set -euo pipefail
umask 022
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
out=${TIGER_WORK:-$root/image/work}
[[ $# == 0 || ( $# == 1 && $1 == --desk-only ) ]] || { echo 'Usage: build.sh [--desk-only]' >&2; exit 2; }
[[ $EUID != 0 && $(dpkg --print-architecture) == amd64 ]] ||
    { echo 'Use the unprivileged amd64 Kali package builder.' >&2; exit 4; }
mkdir -p "$out"
exec 9>"$out/.package-lock"
flock -n 9 || { echo 'Another package build is running.' >&2; exit 1; }
work=$(mktemp -d)
repo=$(mktemp -d "$out/.repo.XXXXXXXX")
cleanup() {
    if [[ -d $work/key ]]; then GNUPGHOME=$work/key gpgconf --kill all || true; fi
    rm -rf -- "$work" "$repo"
}
trap cleanup EXIT
mkdir -p "$work/source" "$work/debs"
cd "$work/source"
tar -C "$root" --exclude='__pycache__' --exclude='*.pyc' --exclude='tools/work' \
    -cf - desk docs tools packaging/debian LICENSE | tar -xf -
mv packaging/debian .
# Windows bind mounts can mark all files executable. Install scripts get explicit modes.
find desk docs -type f -exec chmod 0644 {} +
chmod 0755 debian/rules
export DEB_BUILD_OPTIONS="nocheck noautodbgsym parallel=${JOBS:-2}"
export CARGO_BUILD_JOBS=${JOBS:-2}
python3 -I desk/fetch_tldr.py "$PWD/tldr"
dpkg-buildpackage -us -uc -b
packages=(tiger-shell tiger-shell-{core,look,learn,phone,apps})
for package in "${packages[@]}"; do
    mv "$work/${package}_"*.deb "$work/debs/"
done

pnpm_for() {
    local version=$1 digest=$2 dest="$work/pnpm-$1"
    mkdir -p "$dest"
    curl -qfsSL --retry 3 --proto '=https' --proto-redir '=https' \
        "https://registry.npmjs.org/pnpm/-/pnpm-$version.tgz" -o "$dest/archive"
    [[ $(openssl dgst -sha512 -binary "$dest/archive" | openssl base64 -A) == "$digest" ]] ||
        { echo "Unexpected pnpm $version archive." >&2; exit 1; }
    tar -xzf "$dest/archive" -C "$dest" --strip-components=1
    ln -s bin/pnpm.cjs "$dest/pnpm"
    export PATH="$dest:$PATH"
}

if [[ $# == 0 ]]; then
    export CI=true
    bash tools/kdeconnect/build.sh
    bash tools/saydraft/build.sh
    bash tools/saydraft/model.sh small
    pnpm_for 10.14.0 'rSenlkG0nD5IGhaoBbqnGBegS74Go40X5g4urug/ahRsamiBJfV5LkjdW6MOfaUqXNpMOZK5zPMz+c4iOvhHSA=='
    bash tools/slate/build.sh
    pnpm_for 10.28.0 'Bd9x0UIfITmeBT/eVnzqNNRG+gLHZXFEG/wceVbpjjYwiJgtlARl/TRIDU2QoGaLwSNi+KqIAApk6D0LDke+SA=='
    bash tools/ingle/build.sh
    packages+=(kdeconnect kdeconnect-libs qml6-module-org-kde-kdeconnect saydraft saydraft-model-small slate ingle)
    mv tools/work/*.deb "$work/debs/"
fi

# Use a fresh build key, independent of the owner's offline release key.
export GNUPGHOME=$work/key
install -d -m0700 "$GNUPGHOME"
gpg --batch --pinentry-mode loopback --passphrase '' --quick-generate-key \
    'Tiger Shell local package source' ed25519 sign 0
key=$(gpg --batch --with-colons --list-secret-keys | awk -F: '$1 == "fpr" && !seen++ { print $10 }')
[[ $key =~ ^[0-9A-F]{40}$ ]]
gpg --batch --export "$key" > "$repo/tiger-archive-keyring.gpg"
mkdir -p "$repo/conf"
cat > "$repo/conf/distributions" <<EOF
Origin: Tiger Shell
Label: Tiger Shell
Codename: tiger
Architectures: amd64
Components: main
Description: Packages for the Tiger Shell live image
SignWith: $key
EOF
files=("$work"/debs/*.deb)
[[ ${#files[@]} == ${#packages[@]} ]]
for package in "${packages[@]}"; do
    file=("$work/debs/${package}_"*.deb)
    [[ ${#file[@]} == 1 && $(dpkg-deb -f "${file[0]}" Package) == "$package" ]]
done
reprepro -b "$repo" includedeb tiger "${files[@]}"
reprepro -b "$repo" check tiger
gpgv --keyring "$repo/tiger-archive-keyring.gpg" "$repo/dists/tiger/InRelease"
cd "$repo"
find pool -type f -name '*.deb' -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS
gpg --batch --detach-sign --local-user "$key" SHA256SUMS
chmod 0755 "$repo"
cd "$out"
target=repo
if [[ $# == 1 ]]; then target=desk-repo; fi
[[ ! -e $target || ( -d $target && ! -L $target && -f $target/tiger-archive-keyring.gpg ) ]] ||
    { echo "Move the unrelated $target directory first." >&2; exit 1; }
if [[ -d $target ]]; then mv "$target" "$repo.previous"; fi
if ! mv "$repo" "$target"; then
    if [[ -d $repo.previous ]]; then mv "$repo.previous" "$target"; fi
    exit 1
fi
rm -rf -- "$repo.previous"
echo "Signed ${#files[@]} packages in $out/$target. Local key: $key"
