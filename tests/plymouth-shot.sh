#!/bin/bash
# Run from start-menu-shot.sh --plymouth, with a Kali kernel and the matching
# Tiger initrd in a disposable build container. No host disks or network.
set -euo pipefail
kernel=$(realpath "$1")
initrd=$(realpath "$2")
work=$(mktemp -d)
cd "$work"
mkdir extra
truncate -s 48M qa-usb
mkfs.ext4 -q -F qa-usb
cp /src/image/variant-tiger/includes.chroot/usr/lib/systemd/system-shutdown/tiger-stick extra/safe
cat >extra/test-init <<'INIT'
#!/bin/sh
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
mkdir -p /proc /sys /run /dev /tmp
mount -t proc proc /proc
mount -t sysfs sys /sys
mount -t devtmpfs dev /dev
mount -t tmpfs tmpfs /run
mkdir -p /dev/pts /dev/shm
mount -t devpts devpts /dev/pts
exec </dev/tty1 >/dev/ttyS0 2>&1
echo VM_START
mkdir -p /run/plymouth
/usr/lib/systemd/systemd-udevd --daemon
modprobe bochs
modprobe atkbd
for m in sd_mod xhci_pci usb_storage ext4;do modprobe $m;done
udevadm trigger --action=add
udevadm settle --timeout=3
mkdir -p /run/live/medium
mount -t ext4 /dev/sda /run/live/medium || { echo NO_USB;poweroff -f; }
start() {
    /usr/sbin/plymouthd --mode="$1" --tty=/dev/tty1 --ignore-serial-consoles --graphical-boot --no-boot-log --pid-file=/run/plymouth/pid || echo FAIL_START_$?
    plymouth --ping || echo FAIL_PING
    plymouth show-splash
    sleep 1
    plymouth --ping || echo FAIL_SHOW

}
start boot
echo QA_early
sleep 6
echo QA_R17.3
sleep 1.3
echo QA_R17.4
plymouth ask-for-password --prompt="Unlock your saved files" >/dev/null
echo FIRST_$?
echo QA_R17.5
plymouth ask-for-password --prompt="Unlock your saved files (2 tries left)" >/dev/null
echo CANCEL_$?
sleep .7
plymouth quit
sleep 1
start shutdown
plymouth display-message --text=tiger-wait-slate
sleep 4
echo QA_R17.16
sleep 1.4
echo BUSY
sh /safe poweroff
echo QA_protected
sleep .9
mount -o remount,ro /run/live/medium || echo REMOUNT_FAILED
sync
echo READONLY
# The image's plymouth-poweroff drop-in keeps the renderer until this hook.
plymouth --ping || echo FAIL_EARLY_EXIT
sh /safe poweroff &
safe=$!
sleep .9
echo QA_R17.17
wait "$safe"
echo QA_END
poweroff -f
INIT
chmod 755 extra/test-init
(cd extra && find . | busybox cpio -o -H newc | zstd -q) >extra.zst
cat "$initrd" extra.zst >initrd17

qemu-system-x86_64 -kernel "$kernel" -initrd initrd17 -m 820 -smp 2 -accel tcg -cpu max -display none -nic none -vga std -no-reboot \
    -device qemu-xhci -drive id=stick,if=none,format=raw,file=qa-usb,snapshot=on -device usb-storage,id=flash,drive=stick -append "rdinit=/test-init boot=live quiet splash loglevel=0 panic=-1" -monitor unix:/tmp/monitor,server,nowait -serial file:vm17.log >/tmp/q.log 2>&1 &
machine=$!
trap 'kill "$machine" 2>/dev/null || true' EXIT
python3 - <<'PY' || { tail -14 vm17.log; tail -4 /tmp/q.log;exit 1; }
import socket, time, pathlib
s=socket.socket(socket.AF_UNIX)
time.sleep(.6)
s.connect("/tmp/monitor")
s.settimeout(2)
s.recv(65536)
def command(line, delay=.12):
    s.sendall((line+"\n").encode())
    time.sleep(delay)
    s.recv(65536)
seen=set()
end=time.time()+90
while time.time()<end:
    time.sleep(.06)
    if b"Kernel panic" in pathlib.Path("vm17.log").read_bytes():raise SystemExit("guest failed")
    for row in pathlib.Path("vm17.log").read_text(errors="ignore").splitlines():
        if not row.startswith("QA_") or row in seen:continue
        seen.add(row)
        name=row[3:]
        if name=="END":quit()

        if name=="R17.4":
            time.sleep(.42)
            for _ in range(8):command("sendkey a 40",.12)
        time.sleep(.35)
        command(f"screendump /out/{name}.ppm")
        if name=="R17.4":command("sendkey ret")
        if name=="R17.5":command("sendkey ctrl-d")
raise SystemExit("timed out")
PY
tail -16 vm17.log
if grep -Eq "FAIL_|NO_USB|REMOUNT_FAILED" vm17.log; then exit 1; fi
cmp /out/R17.16.ppm /out/protected.ppm
if cmp -s /out/protected.ppm /out/R17.17.ppm; then echo "Missing removal message";exit 1;fi
