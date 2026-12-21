# Security review (M9-07)

The brief: who can call the service, and what a harmful app could do with `Type`, `Put` and `Set`. Every
admin helper: what it accepts, what it refuses. Files readable by others. What a paired phone can do, and a
stolen one. What listens. What is left on the computer after Leave no trace and Touch nothing.

How it was done, 20 December 2026: a full reading of the code and of the upstream packages it relies on
(KDE Connect, Kali's `dvwa` and `kali-defaults`, the pinned kali-live and live-boot), and a disposable Plasma
session in Docker for what listens and which files others could read. No security tool was run against
anything. "A harmful app" below means any program the signed-in person runs, for example one downloaded and
started from Terminal. Such a program can already edit `~/.zshrc` or run `nmcli`, so something counts as a
risk only when the desk gives it more than that, or when the desk breaks its own promise.

## How to run the session part

```
docker run --rm --network none --shm-size=1g -v "${PWD}/desk:/src/desk:ro" -v "${PWD}/docs:/src/docs:ro" \
  -v "${PWD}/tests:/src/tests:ro" -v "${PWD}/tests/session-qa.sh:/session.sh:ro" \
  -v "${PWD}/tests/desk-shots.sh:/panel.sh:ro" -v "${PWD}/tests/security-qa.sh:/integration.sh:ro" \
  tiger-qa:apps bash /panel.sh
```

`tests/security-qa.sh` makes a change and undoes it, copies a clip, saves a loadout, searches and opens six
windows, then lists who listens and every file of the person's that others could read.

## 1. Who can call the service, and `Type`, `Put` and `Set`

The service is on the session bus only, with no port and no D-Bus activation. Every program of the signed-in
person can call all twelve methods. See the contract for the window titles returned by State. Act checks
the current bus name owner for focus updates, speech and notice answers. A name alone does not establish
which executable holds it.

- **`Type`** refuses empty text, a locked screen and no window in front, and in a terminal anything that is
  not one plain line. It presses only paste, never Enter, and puts the old clipboard back.
- **`Put`** places one line at an idle zsh prompt of the same person, through a private runtime folder and
  a pidfd signal. It never presses Enter. Root shells never register.
- **`Set`** takes registry entries only, checks each value by kind, runs argument lists with no shell, and
  wraps admin entries in `pkexec`. Without a prompt, a harmful app can turn Wi-Fi, Bluetooth or the VPN off,
  forget networks, unmute the microphone or power off: what `nmcli` and `systemctl` would let it do anyway.

| Finding | State |
|---|---|
| `Put` let through marks that reorder text (U+202E, U+2066 to U+2069 and others), so a line could show one command and hold another, and had no length limit | Fixed: refused, with lines over 4096 characters, by `Put` and by `Type` into terminals. Bangla's joiners stay allowed (`terminal.py`, `typing.py`, tests in `test_session.py`) |
| If another program took the desk's bus name first, the service exited quietly with success, so systemd never tried again and that program received every desk request, voice recording and phone message | Fixed: it logs an error and fails, and systemd retries every 5 seconds (`service_main.py`) |
| Admin commands ran whatever `pkexec` came first on the service's path, which a program can change with `systemctl --user set-environment` | Fixed: `/usr/bin/pkexec` (`controls.py`, `theme.py`) |
| Any caller could claim to be the front window, which switched off the terminal check | Only the connection holding `org.kde.KWin` may report it (`service.py`, `_caller_gate`). In a session, a report from another connection was refused and the real front window stayed |
| Any client could answer a notice | F48. On a private bus only the UI received Notice. Another subscriber, a direct area callback, a repeated answer and former owners were refused. UI and notification service each answered once. See `test_notices.py`. |
| `Put` replaced a line the person was typing | F24. A half-typed line and cursor stayed intact in Konsole. |
| Typed and dictated words stayed in Klipper's history | F44. The clipboard carries a secret hint. The Klipper checks across six editors found no dictated text in history. |
| Session access and title visibility were undocumented | F48. See the session bus section of `02-CONTRACTS.md`. |

## 2. Admin helpers

| Helper | Accepts | Refuses | State |
|---|---|---|---|
| `stick-storage` | One argument, `setup` or `copy`. The name and any passphrase travel over standard input | Other arguments, Touch nothing, an unexpected or changed boot stick | Separate prompts for setup and copy |
| `practice-session` | `dvwa` or `juice-shop` | Anything else | Names the chosen local site |
| `check-home-network` | No arguments. Each request on the same pipe must match the original connection and NetworkManager | Changed scope, requests less than ten minutes apart, ranges outside private /24 to /30 | One approval per Watch session. The helper exits on EOF or idle timeout |
| `set-login-theme` | One of the four theme names | Anything else | Names the chosen theme |
| `airmon-ng stop` (`wifi.normal`) | A card that is listening | Other cards. Starting listen mode is never reachable | OK |
| `apt update` (`stick.update`) | Nothing | Any value | OK |

The stick accepts no device or passphrase over D-Bus, as the contract says.

## 3. Files readable by others

Everything the desk writes goes through `settings.write_private` (0600 in a 0700 folder) or opens with 0600
and `O_EXCL`; both units set `UMask=0077`. In the session:

| Path | Mode |
|---|---|
| `~/.local/share/tigershell/` and `~/.config/tigershell/` | 700, every file 600 |
| A saved loadout | 600 |
| The runtime folder | 700 |
| `.history.lock` | 644 under the container's 0022 mask; empty and inside a 700 folder; 600 under the units' mask |
| `~/.cache/Tiger Shell` (Qt's cache for the window host) | 755 under the container's mask; 700 under the units' |
| The home folder | 700 (`HOME_MODE 0700`), so no other account reaches anything inside |

New tests in `test_session.py`: a loadout that is a link, a special file or over 64 KiB is refused, saving
never replaces an existing file or follows a link, and harmful values (paths in names, a shortcut with a
command after it, `tiger_shell = true`) are refused. The practice changes for #33 are in section 9.

## 4. A paired phone, and a stolen one

The quick commands, voice, file messages and Arrivals rules hold to the contract: no admin commands, no
command text crosses the link, voice is checked twice and never saved, files are never opened by themselves.
Forget works while the phone is away. Pairing lives in the home folder, so only My desk keeps it.

With KDE Connect's own defaults, a paired phone also gets the trackpad and keyboard, every copy (password
manager secrets included), links that open by themselves, text that replaces the clipboard, and plugins the
Phone window doesn't show. The owner decided that a stolen phone is not something the desk guards against: a
paired phone is trusted with all of that (`handover/01-DECISIONS.md`, "Stolen phone"), so none of it is a
finding. Instead, the manual's Connect your phone and Security pages and the download page recommend a Pixel
with GrapheneOS, whose auto restart, duress PIN and USB-C lock protect a phone that is lost or stolen.

Two things about the phone link are not about theft, and stay open in #36: it turns its Bluetooth link on by
itself in every fresh session, Leave no trace and Touch nothing included, and KDE Connect listens on every
network in every mode, so strangers on the same network can ask to pair.

## 5. What listens

| Listener | Seen | Where |
|---|---|---|
| KDE Connect | TCP and UDP 1716 in the session. In Touch nothing, waits for Phone | QEMU, M12-04 |
| The desk service and window host | Nothing | |
| Practice sites | 127.0.0.1:42000 and 42001 only, while started; the desk refuses another listener on those ports | From the code |
| MariaDB | 127.0.0.1:3306 from DVWA's start until restart | Now said by the Stop control, the manual and the contract |
| DVWA's PHP | Private socket, shares the web server’s isolated loopback | M12-13, section 9 |

The full list with everything on, on a running stick, is #36.

## 6. Leave no trace and Touch nothing

Neither mode opens the encrypted space, and the desk itself never mounts, swaps or writes to the computer's
disks. Touch nothing passes `noswap noautomount systemd.swap=no init_on_free=1`, and the stick helper and windows refuse it.

| Finding | State |
|---|---|
| Leave no trace passed nothing to stop swap on the computer's disk. The pinned live-boot and systemd shouldn't use it anyway, but nothing said so | Fixed: `systemd.swap=no` on Leave no trace in both boot menus and the M8 brief |
| On Plasma, Kali's `noautomount` does nothing: it only changes a GNOME setting | M12-04 adds UDisks hints and a Polkit rule with a fresh administrator challenge |
| My desk asks for the passphrase of any encrypted disk on the computer | M12-04 limits persistence discovery to the boot disk and its labeled partition 3 |
| Read-only probing at boot, LVM and RAID, swap, password-free root for the live user | #36, on a running stick |
| Memory is not cleared at shutdown | M12-04 sets `init_on_free=1` in the two private modes. It covers pages as they are freed, not all RAM on power loss. |

### M12-04 guest observations

The disposable QEMU guest used the Kali 7.2.15 kernel, live-boot 20250815, a live filesystem from the
QA container, the Tiger KDE Connect packages and the image's initramfs hook. It had no network adapter.
The guest booted directly with the menu arguments. This was not a full release ISO or a physical USB test.

- In a fresh Leave no trace login, KDE Connect reported LAN enabled and Bluetooth disabled. Starting the
  desk service and reading Phone left Bluetooth disabled. There was no radio in the guest.
- With Touch nothing, `ss -ltnup` had no listener on 1716 after XDG startup, the desk's state request or
  opening Arrivals. Opening Phone enabled the Bluetooth provider and started TCP and UDP 1716.
- A second writable ext4 disk had `UDISKS_AUTO=0` and `UDISKS_SYSTEM=1`. Clicking TestDrive in Dolphin
  twice brought up the KDE administrator prompt naming the disk and mount operation both times. After
  cancellation it remained unmounted. The entire disk matched its pre-boot SHA-256 after shutdown.
- My desk asked once for the boot disk's third partition. The second disk had its own LUKS2 partition 3
  with the same label. It was never requested and its whole-disk SHA-256 stayed unchanged. The result
  was the same with a second disk encrypted as a whole.

The two private menu entries both carried `init_on_free=1`. I timed 12 separate boots, alternating
the order of each pair. The guest used QEMU TCG, two virtual CPUs, 3 GiB of RAM, no other VMs running
and the same kernel and initramfs. Times are guest uptime at the first automatic console login, before
Plasma. Each row shows three measurements in seconds for each setting, then the change in the median.

| Start mode | Without clearing | With clearing | Median change |
|---|---|---|---|
| Leave no trace | 37.66, 36.52, 36.99 | 40.75, 40.25, 40.07 | 36.99 to 40.25 (+8.81%) |
| Touch nothing | 43.12, 36.33, 35.98 | 41.99, 40.52, 40.53 | 36.33 to 40.53 (+11.56%) |

Touch nothing exceeded the 10% goal under software emulation. Memory clearing remains enabled.
Issue 36 still needs an expendable computer and real USB media. Check live-user administrator privileges,
listeners with all services running, swap, probing and mount times, LVM and RAID, home and download permissions,
and starting from a USB SSD that reports itself as fixed. Repeat the drive, phone and boot-time checks there.

## 7. Copy a bootable stick (M12-11)

Ran the storage helper inside a disposable Kali 7.2.15 QEMU guest with no network, physical disks or
host USB devices. The test medium was a small GRUB hybrid ISO with the two-entry DOS partition
layout and a test initramfs. The helper created a 572 MiB encrypted space on a 660 MiB removable
USB disk. Mounted it, wrote a marker, unmounted and closed it before invoking clone.

The helper refused the source itself, a partition, a 256 MiB disk, a non-removable disk,
a mounted target and a wrong typed name. On the approved 738 MiB target, the first two entries
were unchanged and partition 3 spanned sectors 180224 through 1511423. The second boot used
only the copy, with no kernel or initrd passed to QEMU. SeaBIOS started GRUB, which loaded the
guest from USB. The original passphrase opened the copied filesystem. Both the marker and
`/persistence.conf` with `/ union` were intact. This checks BIOS boot and storage independently
of the release image, UEFI firmware and physical flash hardware.

## 8. Restore the locked space (M12-12)

In the same QEMU guest, the copy helper streamed 599,785,472 bytes from the closed partition to a
new file on a separate 880 MiB virtual USB drive. After shutdown the original virtual disk was
replaced with the two-partition test ISO and extended to 720 MiB. No saved partition remained.
The test invoked the installed helper code directly with the guest user id that pkexec would set.

Restore refused a text file, an unreadable root-owned backup and a symlink. The user-readable
LUKS2 file passed. The helper created partition 3, wrote the locked bytes and compared them by
reading the new partition back. A second restore was refused because partition 3 existed.
The original passphrase opened the restored filesystem. The marker and `/persistence.conf` were
intact. The approval dialog and migration between two published releases were outside this test.

## 9. Private practice workers (M12-13, #33)

Ran Kali’s DVWA 2.5-0kali1, nginx, PHP 8.4 FPM and MariaDB in a disposable
systemd 262 container on an internal network with a second HTTP container.
Without permission to create the network namespace, the start condition
refused to serve the site. With private networking available, nginx and the
dedicated PHP workers had the same network namespace, different from PID 1.
Both reported PrivateTmp, PrivateNetwork and ProtectHome enabled.

A temporary test page could read the other container’s static page under
command-line PHP. The same check through DVWA’s web server and private pool
could not reach it. The login page returned HTTP 200 with the database on
its Unix socket. Only 127.0.0.1:42001 listened for DVWA. Repeated through
the desk’s start, open and stop calls with approval and browser launch
simulated. Stop closed nginx, the private workers and the socket. MariaDB
stayed active and system PHP stayed inactive. No login or physical stick
was used. Juice Shop was not part of this network test.

## 10. Starting and removing a stick (M12-14)

The QEMU GRUB test used a menu-only CD in BIOS and OVMF. More opened without
an error. End scrolled to the generated live entry and Esc returned. No
installer or firmware action was invoked.

The QEMU Plymouth test boots a Kali kernel with a temporary initramfs entry
point. It types synthetic keys and supplies both password prompts, without
a user's files or a real account. The live-boot 20250815 hook also ran
separately with simulated cryptsetup outcomes for success, cancellation
and three unsuccessful attempts. Original read-only options were preserved.

In the guest, the shutdown hook withheld the removal message with a writable
ext4 USB volume. After a read-only remount, sync and the outstanding I/O
check, Plymouth displayed the last frame. Terminating the renderer first
left an unchangeable frame. The image therefore keeps the power-off renderer
until this hook. The drop-in passed systemd-analyze verify on Kali systemd
262.2. This was not a complete live-image shutdown or physical media test.

In a separate run, after dropping guest caches and detaching only the
emulated USB device, the kernel still responded. Reading live-medium-eject
from the detached volume failed with an I/O error. The live-tools 20240525
script runs at shutdown and explicitly ignores USB mass storage. There is
no dependable early-removal warning (R17.18).
