#!/bin/bash
# Keep Kali's build scripts in their own fresh directory. No disk is written by this command.
set -euo pipefail
cd -- "$(dirname -- "$0")"
here=$PWD
[[ $(uname -s) == Linux && $(uname -m) == x86_64 && $EUID != 0 ]] ||
    { echo 'Use an amd64 Linux host with Docker access as a regular user.' >&2; exit 4; }
for tool in git docker python3 dpkg-deb gpgv flock; do command -v "$tool" >/dev/null; done
mkdir -p work output
revision=$(git rev-parse HEAD)
inputs=$(git -C .. status --porcelain -- image packaging desk tools docs)
[[ -z $inputs ]] ||
    { echo 'Commit the image inputs before building a release.' >&2; exit 4; }
exec 9>work/.image-lock
flock -n 9 || { echo 'Another image build is running.' >&2; exit 1; }
[[ $(df -B1 --output=avail work | tail -1) -ge 120000000000 ]] ||
    { echo 'Make at least 120 GB available on the Linux build filesystem.' >&2; exit 4; }
case $(stat -f -c %T work) in
    9p|drvfs|fuseblk|vfat|exfat|ntfs*) echo 'Use a Linux filesystem for the live-build chroot.' >&2; exit 4 ;;
esac
[[ -f work/repo/SHA256SUMS.sig && -n ${TIGER_ARCHIVE_KEY:-} ]] ||
    { echo 'Build the packages and set TIGER_ARCHIVE_KEY to the printed fingerprint.' >&2; exit 4; }
mapfile -t pins < <(python3 -I prepare.py pins)
[[ ${#pins[@]} == 7 ]] || exit 1
url=${pins[0]} commit=${pins[1]} mirror=${pins[2]} suite=${pins[3]}
version=${pins[4]} arch=${pins[5]} snapshot=${pins[6]}
[[ $commit =~ ^[0-9a-f]{40}$ && $version =~ ^[0-9]+[.][0-9]+[.][0-9]+$ && $arch == amd64 ]]
export IMAGE="tigershell-live:${snapshot:0:16}" CONTAINER=docker
docker build --target live --build-arg "SNAPSHOT=$snapshot" -t "$IMAGE" ../packaging
docker run --rm --network none "$IMAGE" dpkg-query -W | python3 -I prepare.py builder
job=$(mktemp -d "$here/work/live.XXXXXXXX")
source=$job/kali-live
git clone --no-checkout "$url" "$source"
git -C "$source" -c core.autocrlf=false checkout --detach "$commit"
[[ $(git -C "$source" rev-parse HEAD) == "$commit" ]]
variant=$source/kali-config/variant-tiger
cp -a variant-tiger "$variant"
for size in 12 13 14 15; do
    docker run --rm --network none --user "$(id -u):$(id -g)" \
        -v "$here/../desk/fonts:/fonts:ro" -v "$variant/bootloaders/grub-pc/theme:/theme" \
        "$IMAGE" grub-mkfont -n Geist -s "$size" -r 0x20-0x7e,0x2019-0x2019 \
        -o "/theme/geist-$size.pf2" /fonts/Geist-Variable.ttf
done
python3 -I prepare.py stage "$here/work/repo" "$variant/packages.chroot" "$TIGER_ARCHIVE_KEY"
mkdir "$job/output"
(
    cd "$source"
    ./build-in-container.sh --variant tiger --arch "$arch" --branch "$suite" --mirror "$mirror" \
        --output "$job/output" --version "$version"
)
images=("$job/output/"*.iso)
[[ ${#images[@]} == 1 && -s ${images[0]} ]]
file=${images[0]##*/}
stem=tiger-shell-$version-$arch
docker run --rm --network none --user "$(id -u):$(id -g)" -v "$job/output:/out" "$IMAGE" \
    xorriso -osirrox on -indev "/out/$file" -extract /live/filesystem.packages "/out/$stem.packages"
python3 -I prepare.py finish "$job/output/$stem.packages"
stat -c %s "${images[0]}" > "$job/output/$stem.size"
printf '%s\n' "$revision" > "$job/output/$stem.commit"
for ext in iso packages size commit; do
    [[ ! -e output/$stem.$ext ]] || { echo "Move output/$stem.$ext before replacing it." >&2; exit 1; }
done
mv "$job/output/$stem."{size,packages,commit} output/
mv "${images[0]}" "output/$stem.iso"
echo "Built output/$stem.iso ($(cat "output/$stem.size") bytes). Package list: output/$stem.packages"
