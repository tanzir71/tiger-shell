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
person can call all twelve methods; other accounts cannot reach a session bus. No method checks its caller.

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
| Any caller could claim to be the front window, which switched off the terminal check | Fixed after the review: only the connection holding `org.kde.KWin` may report it (`service.py`, `_front_gate`). In a session, a forged report from another connection was refused and the real front window stayed |
| Any client can answer a notice, such as Connect on the different-router warning | #34 |
| `Put` replaces a line the person is half-way through typing | #34, a decision |
| Typed and dictated words stay in Klipper's history | #34 |
| The contract doesn't say that every program of the person can call every method | #34 |

## 2. Admin helpers

| Helper | Accepts | Refuses | State |
|---|---|---|---|
| `stick-storage` (own polkit action) | `setup` or `copy` on standard input, then a name and a passphrase of 12 to 256 printable characters | Any argument; Touch nothing; anything but the boot stick with its pinned two-partition layout; existing storage; a changed stick (checked three times) | OK. Its prompt said "inspect this stick" for a job that writes a partition or copies the encrypted space; now it names both |
| `practice-session` | `dvwa` or `juice-shop` | Anything else | OK. Generic prompt: #35 |
| `check-home-network` | No arguments; one JSON line that must match NetworkManager's active connection | Anything that doesn't match; ranges outside private /24 to /30 | OK. Generic prompt every 10 minutes: #35 |
| `set-login-theme` | One of the four theme names | Anything else | OK. Generic prompt: #35 |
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
command after it, `tiger_shell = true`) are refused. Open: the practice units could be sandboxed further, in #33.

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
| KDE Connect | TCP and UDP 1716 on every network, in the session | #36, for Touch nothing |
| The desk service and window host | Nothing | |
| Practice sites | 127.0.0.1:42000 and 42001 only, while started; the desk refuses another listener on those ports | From the code |
| MariaDB | 127.0.0.1:3306 from DVWA's start until restart | Now said by the Stop control, the manual and the contract |
| DVWA's PHP | No port, but runs with full network reach | #33 |

The full list with everything on, on a running stick, is #36.

## 6. Leave no trace and Touch nothing

Neither mode opens the encrypted space, and the desk itself never mounts, swaps or writes to the computer's
disks. Touch nothing passes `noswap noautomount systemd.swap=no`, and the stick helper and windows refuse it.

| Finding | State |
|---|---|
| Leave no trace passed nothing to stop swap on the computer's disk. The pinned live-boot and systemd shouldn't use it anyway, but nothing said so | Fixed: `systemd.swap=no` on Leave no trace in both boot menus and the M8 brief |
| On Plasma, Kali's `noautomount` does nothing: it only changes a GNOME setting | #36 |
| My desk asks for the passphrase of any encrypted disk on the computer | #36 |
| Read-only probing at boot, LVM and RAID, swap, password-free root for the live user | #36, on a running stick |
| Memory is not cleared at shutdown | #36 |
