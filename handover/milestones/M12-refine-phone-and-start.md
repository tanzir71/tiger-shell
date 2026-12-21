# M12 Refine: the phone, capture, the stick, and starting up

The same way of working as M10. Parts in `handover/refine/states.json`, each held against its picture.

### M12-01 Pairing
Pictures: R10.5-13. Files: `Phone.qml`, `areas/phone.py`.

Phones in two groups, Wi-Fi and Bluetooth, each a 48 high card with its own Pair button. The code is 8 letters and numbers in two groups, the same on both screens, with They match and They don't. Looking, nothing after 30 s, Bluetooth off or missing, waiting for the phone, refused, no answer, and codes that differ each have a picture. No QR code: both sides haven't agreed what it holds. The last step shows the six switches, all on: the owner trusts a paired phone. Done applies what is shown, so the microphone, which our build starts with off, goes on here.

### M12-02 The phone's window
Pictures: R10.1-4, R10.14-26, R20.7. Files: `Phone.qml`, `areas/phone.py`, new `areas/phonefiles.py`.

The window's title is the phone's name. Five tabs: Arrivals, Photos, Files, Messages, Notices (owner's decision of 20 December, issue #25, with Arrivals as the first). KDE Connect has all four: `kdeconnect_sftp` mounts the phone for Photos and Files, `kdeconnect_sms` the messages, `kdeconnect_notifications` the notices. The official app allows these today. Our own app answers for files later: where it doesn't, show R10.17. Photos are read as thumbnails from `DCIM/.thumbnails` first, never all at full size.

The clock over the phone's picture gets a text shadow, not a dim (PARITY row 30). Away: what it last said, with the time. Every transfer row says which way, how much, and what went wrong. Anything on the phone is only read, unless the person drags it.

### M12-03 Arrivals
Pictures: R11.1-19. Files: `Arrivals.qml`, `areas/arrivals.py`.

Becomes a tab, and `desk ui toggle arrivals` opens it there. Buttons on each row, Phone and Stick as 18 px marks with a filled dot for "it is there", the card "Do it every time" in place under the row it is about, rules as sentences in one list. Remove from here asks in its row, and only after the phone answered with the same fingerprint.

### M12-04 The private start modes keep their word
Features: F39-F43. Files: `areas/phone.py`, `image/variant-tiger/bootloaders/`, `image/` hooks, `desk/polkit/`, the manual pages `three-ways-to-start` and `security`.

Five points of issue 36 that can be built without hardware. The start menu promises "Never opens this computer's own drives", and on Plasma that is not true yet: Kali's `noautomount` only changes a GNOME setting. Build and prove them in QEMU with a second disk, then say in issue 36 what is left for a real stick.

**What is not in here, on purpose.** Issue 32 is closed. The owner decided that a paired phone is trusted with everything its switches allow, KDE Connect's defaults included. Don't turn trackpad, typing, clipboard or links off by default, and don't add questions to them.

### M12-05 Watch
Pictures: R12.1-7. Files: `Watch.qml`, `areas/devices.py`.

Known devices, new ones first, with the maker, when it came, and the name you gave it. Not marked as yours, on a network with more than 256 addresses, approval refused, nothing new, and two connections at once each have a picture. Look closer opens the recipe from M10-12 with that device filled in. No alarm words.

### M12-06 Connections
Pictures: R12.8-13. Files: `Connections.qml`, `areas/networks.py`.

State lines say what happened: "Joined by itself at 17:02", "Connected at 17:03, 64%" (PARITY row 18, issues #27 and #28). Pair something new opens M11-14's list. A second router with a known name, nothing saved yet, one card that must choose between browsing and listening, and Leave no trace have pictures.

### M12-07 Capture
Pictures: R13.1-12. Files: `Capture.qml`, `areas/capture.py`.

The bar stays small (owner's decision on PARITY row 21): Area, Window, Screen, Read text, and a Photo and Video switch that replaces Record. #08080A in every theme: in Padma it turns white today. Video shows what to record with it: the screen's sound, the mic, the pointer. Spectacle takes these from its settings file: if a choice can't be passed, leave its button out and skip R13.4 with that. Recording shows time and Stop in the bar. A 3 second wait, no words found, stopped early and no room left have pictures.

### M12-08 Speaking
Pictures: R13.13-24. Features: F44. Files: `Speak.qml`, `areas/speech.py`, `typing.py`.

The pill names its source with a caret: this laptop, a headset, the phone. Red is `state.record`. The words appear in a bubble only when they are written: there is no live text, and the picture doesn't promise one. Starting, writing, written, nothing heard, no microphone, the window changed while you spoke, and the last 15 seconds before the limit of 2 minutes have pictures. F44: offer the words through the portal's clipboard with `x-kde-passwordManagerHint: secret`, then run `tests/type-qa.sh` for all six apps.

### M12-09 Look and Loadouts
Pictures: R14.1-13. Files: `Look.qml`, `Loadouts.qml`, `areas/look.py`.

One sheet, 1120 wide, above the dock, without a title bar, with four tabs: Themes, Wallpaper, Text size, Loadouts (owner's decision on PARITY row 20). Super Shift T is the next theme. The second row of repeated tiles goes. Weaving a wallpaper says so and finishes by itself. An app that must be opened again is named. A theme change can be put back for 6 seconds.

### M12-10 Welcome
Pictures: R15.1-10. Files: `Welcome.qml`, `areas/welcome.py`.

Five steps, each can be skipped, with the dots at the foot. Save your work has four forms: not set up, already on, started in Leave no trace, installed on a computer. The keyboard didn't change says which app was in the way. The last step opens the launcher with words already typed.

### M12-11 The stick
Pictures: R16.1-12. Features: F45. Files: `Stick.qml`, `stick.py`, `stick_ui.py`, `desk/polkit/stick-storage`.

Largest folders as rows with bars, not a block of text (".cache: 10.1 MB", "Desktop: 0.0 MB"). What will happen is three rows before the passphrase. A letter the start-up keyboard can't type is said while typing.

F45: the copy goes to a file, or onto a second stick that then starts by itself. The helper gets one more action, `clone`: the target must be a whole removable disk, not the one we run from, not smaller than what is used, with nothing mounted. It copies the live image's partitions, makes the encrypted one to the target's size, and copies the locked space block by block, so the passphrase never opens. The question is R27.1: its name must be typed. Refusals are R16.12.

### M12-12 Put a copy back
Features: F46. Files: the same, and the manual page `save-your-work`.

A saved copy that nothing can read again is not a copy. `desk stick restore FILE`, and Put a copy back in the window when this stick has no saved space yet. The helper checks that the file is a LUKS2 space that fits, makes the partition as setup does, writes it, and checks it by reading it back. It never writes over a space that exists. Use the shapes of R16.5, R16.8 and R16.9. Test in QEMU with two small disks. The manual page `save-your-work` then says how to move to a newer release: save a copy, make the new stick, put the copy back.

### M12-13 Practice sites
Pictures: R16.13-17. Features: F47. Files: `Practice.qml`, `desk/practice/`, `areas/practice.py`.

Both sites as rows with their state, the sign-in with a Copy each, and Stop. F47, issue #33: DVWA's PHP runs in the normal network. Give it its own `php-fpm` unit with `JoinsNamespaceOf=tiger-site-42001.service` and `PrivateNetwork=yes`, plus `ProtectHome=yes` and `PrivateTmp=yes` on both sites. Try it in a container with systemd.

### M12-14 The start menu, starting and leaving
Pictures: R17.1-5, R17.16-18, R4.9. Files: `image/variant-tiger/bootloaders/`, `desk/plymouth/`, `tests/start-menu-shot.sh`.

- More shows "error: requested to scale to a size w/ a zero dimension. Press any key to continue". The likely cause: `icon_width = 0` and `icon_height = 0` (`theme.txt` lines 129-130 and the same in `more.txt`) together with the `--class` entries in `grub.cfg`. Give the icons a size of 1, or drop the classes
- What comes after that key press was never photographed, because `start-menu-shot.sh` stops at the error. `grub.cfg` already loads `theme/more.txt` for this page. Take the shot once the error is gone, and compare with R17.2: one line for each entry, 34 high, no icons, and none of the first page's sentences
- Icons 18. The passphrase screen names the stick, not a device. A line appears only after 5 s. Wrong: how many tries are left
- Saving and Safe to pull out are Plymouth's last screens. Pulled out too early is drawn from memory by `live-medium-eject`: time box one session, skip R17.18 with the reason if the kernel is gone first

### M12-15 Signing in and the lock screen
Pictures: R17.6-15. Files: `desk/sddm/tiger-shell/Main.qml`, the look-and-feel package from M11-16.

Signing in: clock 64, date 15 without the year, the field 72 below it, "Plasma (X11)" hidden. The lock screen matches it: find where the installed Plasma loads `LockScreen.qml` (the shell package or look-and-feel), and override it in our own package. Never replace a packaged file. Only the clock until a key or a move. Caps Lock and the keyboard are said before the mistake. Too many tries counts down. Notices while locked are counts, without names or words. If it can't be overridden cleanly: our wallpaper and colours stay, and the parts are skipped with what you found.

### M12-16 The service and its notices
Features: F48. Files: `service.py`, `bus.py`, `02-CONTRACTS.md`.

The rest of issue #34. `Notice` is sent to the window host's own bus name instead of to everybody, and an answer is accepted only from it or from `org.freedesktop.Notifications`. Write into the contracts, beside "session bus only", that any program of the signed-in person can call every method, and which ones show window titles.

### M12-17 The website says what waits
Features: F49-F51. Files: `docs/index.html`, `docs/assets/landing.css`, `docs/download/`, `docs/assets/js/`, `site-copy.md`.

The audit found sentences on the front page that describe later ideas as if they were there. Each chip already says "part later". Say it at the sentence too: a small `Later` after it, with the roadmap's L number as its link. The sentences: how to undo it, until M10-12 ships, and "signed before they reach you" (L01). "It notices behaviour", its four steps and its log (L02). "The phone shows the desk" (L03). "Commands, results, screenshots and spoken notes land in one Markdown sheet" and "Run a block inside your notes" (L06). "Screenshots that keep secrets", "Solid blocks" and "shows the keys you press" (L07). "In the same menu you were already using" (L09). Check Ingle's "goes quiet while you share" and "signs out and erases it" in the pinned version, and mark them if they aren't there. `state.py ship` for a later idea then only has to remove a mark.

F50: until the phone app's file is signed (A7-05), the download row says "Being signed. Not installable yet", with no button. The data file belongs to the phone agent: read its `signed`, and take a missing one as false. F51: count the tools once, the same way for both, and write how beside the number.

### M12-18 Small screens, and the last look
Pictures: R20.1. Files: everything that still has a part.

Text size 150% does not multiply everything: R20.1 has the table. Words, rows and the space in them grow, titles only from 20 to 28, icons from 16 to 20, popups up to 502 wide. The bar stops at 38. Corners, gaps, shadows and the dock's tiles never change. The main button stays in a foot that doesn't scroll. Put the rule in `Theme.qml` as two functions, `grow()` and `hold()`, and use them everywhere.

Then the last look. `python handover/state.py states` must show nothing built and waiting. Run the matrix of M9-03 again (4 themes, 3 screens, 150%), open `state.py look`, and walk through all pictures once as the owner would. Whatever is off: `reopen` it. Close what is still open of issues #24 to #35 with the parts that settled them, and update `tests/PARITY.md`'s "Still different" to what is left. Then write the owner five sentences: what he should look at first.

### M12-19 The Shelf
Features: F52. Files: `island/contents/ui/main.qml`, `areas/clips.py`.

Picture 4.1 shows it beside the clipboard, and it is part of Nabbit. Files dropped on the island are held as references, not copies, in a second column: name, size, where from. Drag one out, or all. Send to phone, Open, Take off the shelf. It belongs to the workspace, and forgets everything when you sign out. A file that moved is grey with "It is no longer there". Rows and colours as the clips beside it.

### M12-20 Phone switches
Pictures: R29.1-14. Features: F54-F57. Files: `Phone.qml`, `areas/phone.py`, `desk/phone-start`, `controls.yaml`, `control/contents/ui/main.qml`, `cli.py`, the manual page `connect-your-phone`.

M12-01 to M12-04 are built: build on them. Owner's decision of 20 December: the phone is an extra, and whoever uses the desk can switch it off. There are two layers.

- **The link**, new: one switch for everything about phones. It is in Phone settings (R29.1), the control centre (R29.4, R29.5), the dock's menu (R29.6, R29.7), the launcher, and `desk phone link on|off`. All are the one registry entry `phone.link`, so a loadout can carry it
- **The six switches** in the left column stay as they are: what one paired phone may do, all on after pairing

Phone settings opens from a new button at the foot of the left column. The pictures R10.1-4 and R10.22-26 are older and don't show that button: it is an allowed difference there. Wi-Fi and Bluetooth are KDE Connect's own link providers (`setLinkProviderState`). "Start with the desk" off means the link waits until Phone is opened. In the two private modes it always waits (M12-04).

**Off means off.** KDE Connect starts in two ways: at sign-in, and whenever any program asks D-Bus for `org.kde.kdeconnect`. M12-04 already sends both through `desk/phone-start`. Add one check there, before the private-mode one: when `phone-link` in the configuration folder says off, exit. Then stop the running `kdeconnectd`. With "Start with the desk" off, the script waits for `phone-requested`, as it does in the private modes, and `_open()` writes it. With the link off, `_open()` does neither, and Phone opens on R29.2. Our own `_call` must not ask while the link is off: the gate holds, but the person would see an error sentence.

**Gone, not grey** (rule 10 in `03-DESIGN.md`). `State("phone").link` is the one answer. Send to phone, Ring, the phone as a microphone, "@ phone" in the launcher, the phone's side of Arrivals and the shelf: all ask it, and leave when it is false. Arrivals still opens, because those files are here. The dock keeps its Phone tile until the person takes it out.

**Two bad moments.** A file is moving: the link goes off when it has arrived, and says so (R29.12). The phone is the only mouse and keyboard: ask first, with Keep it on as the cautious answer (R29.13). The same question comes before Trackpad and keyboard alone is switched off.

Leave a place under "When it starts" for a group called More this phone can do. Ideas from `LATER.md` that need a phone get their switch there when one is built, off at first. Show no empty group now.
