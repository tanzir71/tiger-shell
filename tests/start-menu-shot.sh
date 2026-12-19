#!/bin/bash
# Boots the stick's start menu (picture 6.1) from a small CD in QEMU and saves a picture of it.
# It uses the real menu, theme and fonts from image/; the kernel lines point nowhere, so it only shows the menu.
#
#   docker run --rm --network none -v "$PWD:/src:ro" -v OUT:/out tiger-qa:grub bash /src/tests/start-menu-shot.sh
#
# Needs grub-pc-bin, grub-common, xorriso, mtools and qemu-system-x86. Writes /out/start-menu.ppm and
# /out/start-more.ppm (the More submenu).
set -euo pipefail
src=/src/image/variant-tiger/bootloaders/grub-pc
work=$(mktemp -d)
mkdir -p "$work/boot/grub"
cp -r "$src/theme" "$work/boot/grub/theme"
cp "$src/config.cfg" "$src/theme.cfg" "$work/boot/grub/"
for size in 12 13 14; do
    grub-mkfont -n Geist -s "$size" -r 0x20-0x7e -o "$work/boot/grub/theme/geist-$size.pf2" \
        /src/desk/fonts/Geist-Variable.ttf
done
sed -e 's|@KERNEL_[A-Z]*@|/live/vmlinuz|g' -e 's|@INITRD_[A-Z]*@|/live/initrd.img|g' \
    -e 's|@ENABLE_[A-Z_]*@|false|g' -e 's|@[A-Z_]*@||g' "$src/grub.cfg" > "$work/boot/grub/grub.cfg"
# The pictures are 1440 by 900. A long wait so the menu is still there when the picture is taken.
sed -i -e 's/^set gfxmode=auto/set gfxmode=1440x900,auto/' -e 's/^set timeout=10/set timeout=60/' \
    "$work/boot/grub/config.cfg"
grub-mkrescue -o /tmp/start.iso "$work" >/tmp/mkrescue.log 2>&1 || { cat /tmp/mkrescue.log; exit 1; }
qemu-system-x86_64 -cdrom /tmp/start.iso -m 256 -vga std -display none -no-reboot \
    -monitor unix:/tmp/monitor,server,nowait &
machine=$!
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
sleep 25
monitor "screendump /out/start-menu.ppm"
for key in down down down ret; do
    monitor "sendkey $key"
done
sleep 4
monitor "screendump /out/start-more.ppm"
kill "$machine"
ls -l /out
