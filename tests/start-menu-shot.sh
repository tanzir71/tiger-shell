#!/bin/bash
# Boots the stick's start menu (picture 6.1) from a small CD in QEMU and saves a picture of it.
# It uses the real menu, theme and fonts from image/; the kernel lines point nowhere, so it only shows the menu.
#
#   docker run --rm --network none -v "$PWD:/src:ro" -v OUT:/out tiger-qa:grub bash /src/tests/start-menu-shot.sh
#
# Needs grub-pc-bin, grub-common, xorriso, mtools and qemu-system-x86. Writes /out/start-menu.ppm and
# /out/start-more.ppm (the More submenu).
set -euo pipefail
if [[ ${1:-} == --plymouth ]]; then
    exec bash /src/tests/plymouth-shot.sh "${2:?kernel}" "${3:?Tiger initrd}"
fi
src=/src/image/variant-tiger/bootloaders/grub-pc
work=$(mktemp -d)
mkdir -p "$work/boot/grub"
cp -r "$src/theme" "$work/boot/grub/theme"
cp "$src/config.cfg" "$src/theme.cfg" "$work/boot/grub/"
for size in 12 13 14 15; do
    grub-mkfont -n Geist -s "$size" -r 0x20-0x7e,0x2019-0x2019 -o "$work/boot/grub/theme/geist-$size.pf2" \
        /src/desk/fonts/Geist-Variable.ttf
done
# Include the install entries and a generated live entry, like live-build.
for entry in grub install_start_gui; do
    target=${entry%_gui}
    sed -e 's|@KERNEL_[A-Z]*@|/live/vmlinuz|g' -e 's|@INITRD_[A-Z]*@|/live/initrd.img|g' \
        -e 's|@ENABLE_INSTALL_MENU@|true|g' -e 's|@ENABLE_MEMTEST@|false|g' \
        -e 's|@LINUX_LIVE@|menuentry "Live system" { linux /live/vmlinuz; }|' \
        -e 's|@[A-Z_]*@||g' "$src/$entry.cfg" > "$work/boot/grub/$target.cfg"
    grub-script-check "$work/boot/grub/$target.cfg"
done
# The pictures are 1440 by 900. A long wait so the menu is still there when the picture is taken.
sed -i -e 's/^set gfxmode=auto/set gfxmode=1440x900,auto/' -e 's/^set timeout=10/set timeout=60/' \
    "$work/boot/grub/config.cfg"
grub-mkrescue -o /tmp/start.iso "$work" >/tmp/mkrescue.log 2>&1 || { cat /tmp/mkrescue.log; exit 1; }
# With grub-efi-amd64-bin and ovmf-generic installed, TIGER_UEFI=1 also exercises fwsetup.
firmware=()
if [[ ${TIGER_UEFI:-0} == 1 ]]; then
    cp /usr/share/OVMF/OVMF_VARS_4M.fd /tmp/vars.fd
    firmware=(-drive if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd
              -drive if=pflash,format=raw,file=/tmp/vars.fd)
fi
qemu-system-x86_64 "${firmware[@]}" -cdrom /tmp/start.iso -m 256 -vga std -display none -no-reboot -nic none \
    -monitor unix:/tmp/monitor,server,nowait &
machine=$!
trap 'kill "$machine" 2>/dev/null || true' EXIT
monitor() {
    python3 - "$1" <<'PY'
import socket, sys, time
s = socket.socket(socket.AF_UNIX)
s.connect("/tmp/monitor")
time.sleep(.3)
s.recv(65536)
s.sendall((sys.argv[1] + "\n").encode())
time.sleep(1)
s.close()
PY
}
sleep 22
monitor "screendump /out/start-menu.ppm"
for key in down down down ret; do
    monitor "sendkey $key"
done
sleep 4
monitor "screendump /out/start-more.ppm"
monitor "sendkey end"
monitor "screendump /out/start-last.ppm"
monitor "sendkey esc"
monitor "screendump /out/start-back.ppm"
ls -l /out
