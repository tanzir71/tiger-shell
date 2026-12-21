# M11 Refine: Shortcut, the launcher, the bar and the windows

The same way of working as M10: read the top of `M10-refine-toolbox.md` if you start here. Parts in `handover/refine/states.json`, each held against its picture.

### M11-01 Shortcut presses the keys
Pictures: R28.1-19, R28.27-28. Features: F26, F27. Files: new `desk/ui/Shortcut.qml`, `Cheats.qml` (the handle moves out of it), `areas/cheats.py`, `portal.py`, `cli.py`.

This is the owner's own app (`tanzir71/shortcut`, its `HANDOVER.md` has every rule of the original), rebuilt here in M5-03 as "Cheat-sheet". Three things were lost: its name, its small panel, and pressing a tile. The window, handle, manual page title and launcher entry say **Shortcut** from now on. Internal names (`cheats`, `desk ui toggle cheats`) stay, and `desk ui toggle shortcut` is added.

- Pointing at the line for 120 ms opens the small panel: 528 wide, six tiles, the app's tab and the desk's tab. It leaves 280 ms after the pointer does. It never takes the keyboard
- A tile presses its keys in the app in front: `portal.Keyboard` has the session and sends Ctrl V today through `NotifyKeyboardKeysym`. Add `press("Ctrl+Shift+T")`: modifiers down in order, the key, everything up in reverse, 30 ms between steps of a two-step key. Check that the window in front is still the one the panel opened for, before and after
- Super / opens it with numbers. In Terminal it opens the full sheet (M11-03)
- F27: asks once inside the panel, remembered in settings. Refuses when the front window's class is polkit's agent, kwalletd, ksshaskpass, pinentry or keepassxc's unlock window, and on a locked screen
- Tiles are 164 by 46, three in a row, and a pressed one shows a tick for 600 ms
- Full screen hides the line, but Super / still opens the panel. The dock and the line never overlap: 4 above the edge, under the dock's 10 px gap

### M11-02 Shortcut's own window
Pictures: R28.20-26. Features: F28-F31. Files: new `desk/ui/ShortcutSettings.qml`, `areas/cheats.py`, `registry/keys/*.yaml`, `02-CONTRACTS.md`.

`shortcuts.json` in the state folder holds only what the person changed: `{"dolphin": {"enabled": true, "keys": [{"title": "Compress", "keys": "Ctrl+Shift+N"}]}, "line": {"place": "middle", "opens": "point", "wait": "normal", "press": true}}`. An entry has `title` and one of `keys`, `text` (typed through `Type`) or `open` (a file or link, through `xdg-open`). Put the list back removes the app's entry.

Recording keys: a focused field that takes every key press until Enter or a click elsewhere. Say when the app's own list already has them. Add an app: open windows first (`State("front").recent`), then installed apps. Eight more lists, 12 each, from the apps' own shortcut pages in the container.

Mouse buttons, off at first: Plasma has this built in, `kcminputrc [ButtonRebinds][Mouse] ExtraButton1=Key,Meta+/`. The same for every app. Opening at the pointer: the front KWin script adds `workspace.cursorPos` to what it sends. If a layer window can't be placed there, open from the line and mark R28.19 with that.

### M11-03 The full sheet, with every command

**Defensive workflow revision for M11-03 and M11-04.** Use the same 94 reviewed examples as Toolbox. The 47 offline reviews open the local review manual. Stage general utility pages from the pinned archive and discover installed pages from the cache. Keep the launcher’s page question on the offline project review, use permission-filtered phone choices and leave clipboard selection to the person. These details replace the operational examples below.
Pictures: R9.1-11. Features: F32-F34. Files: `Cheats.qml`, `areas/cheats.py`, `fetch_tldr.py`, `registry/tldr.txt`.

Now: `tldr.txt` names 63 everyday commands, and the service treats any other word as nothing. So typing `nmap` shows an empty sheet, which is the one thing picture 2.3 promises. `fetch_tldr.py` already downloads the whole pinned archive: keep every page in `pages/linux` and `pages/common` whose command exists in Kali (compare with `Contents-amd64` or simply keep all, about 4 MB), and build `_supported` from the installed folder instead of the list. `_examples` drops lines with `;`, `|`, `$` or an output flag. Keep dropping those that chain commands, but let `-o FILE` through: nmap without it loses its best example. The order stays the page's own.

No page: the tool's first line and its parts from M10-07, then the manual. Full manual works for any word that `man -w` finds. The word at the prompt still never leaves memory, and is shown only if it is a known command.

Layout: the sheet is as tall as what is in it. Six tiles, 155 wide, no paging arrows. Command rows 34, descriptions in a second column. Hairlines under the header and above the foot.

### M11-04 The launcher
Pictures: R6.1-12, R20.2. Features: F35-F37. Files: `Launcher.qml`, `find.py`, `areas/find.py`, `intents.yaml`.

Now: it opens as an empty 880 by 520 box. Do: what you used last and three things to try (R6.1), then results. The preview says what the chosen one does, its line, and its buttons. A tool that isn't installed, a recipe that needs something, no match, the service not ready and the service stopped each have a picture.

F35: yield `Cheat-sheet` entries for the registry's key lists and the person's own lines (yours first). F36: ten more phrases, and "find hidden pages" goes to `tool:ffuf`. F37: a sign at the start narrows to one kind. `=` works out sums with a small parser of your own (numbers, + - * / ( ) and units), never `eval`.

Rows 42, section labels 4 lower after Best match, the list takes the extra width at 150%.

### M11-05 The window frame
Pictures: R18.1-9. Files: `themes/build.py` `decoration_svg()` near line 267.

The 4 px edge on the sides and bottom is `surface.window`, a third colour that shows as a ring around Terminal and Files. Draw it in `surface.sidebar`, the title bar's colour: frame and title become one piece. That is the decision on PARITY row 6: round bottoms stay. Buttons 28 by 24 with 12 px marks, hover `surface.hover`, close hover `state.stop` only under the pointer, behind windows change ink only. Maximised: square corners, no shadow, the middle button changes its mark. Titles are one colour with Aurorae. Don't write a new decoration for it.

### M11-06 Files and Terminal
Pictures: R18.10-16. Files: `defaults.sh`, `themes/build.py` `konsole()` line 210, `desk/shell/tiger.zsh`, `desk/shell/` prompt.

Files: column names 11 in `text.tertiary` without lines, the current row without Dolphin's outline (Kvantum, M10-05), Places without Remote and Recent, a name for every device. Terminal: tabs only when there are two, a dot on a tab where something finished, selection in `accent.soft`, a 6 px scroll bar. Our prompt shows root in amber and, after a command that failed, its number and "Super / for help". A line put there by a recipe is followed by grey words that go at the first key press. An empty folder keeps Dolphin's words: allowed.

### M11-07 Other apps
Pictures: R18.18-19. Files: `themes/build.py` GTK maps, `defaults.sh`, Firefox policies in `packaging/`.

Firefox: tab strip `surface.sidebar`, address field `surface.raised`, our title bar (`browser.tabs.inTitlebar 0`), through a policy file and the GTK theme. Never touch a person's profile. The open and save window comes from the portal in every app, so M10-05 shapes it. Kate starts with an empty sheet, not its welcome page.

### M11-08 The bar
Pictures: R1.1-28, R1.37-44. Files: the four widgets in `desk/plasma/plasmoids/`, `layout/…js`, `icons/build.py`, `areas/front.py`.

- One of our own windows in front: its name shows, with no menus (PARITY row 11)
- Menus that don't fit go into one last row, "More", instead of pushing the island aside (row 8). If `org.kde.plasma.appmenu` can't do it, switch it to its compact form under 1400 px and say so
- What gives way when it is narrow, in this order: the word Saved, the word X-ray, the date
- Icons say the state: weak signal, joining, no internet, off, wired, listening, VPN, phone linked, mic muted, charging, low. Plasma's tray asks the icon theme for names such as `network-wireless-signal-weak`: map each in `icons/build.py` `place()`. Today the bar shows Breeze's icon with a red x
- The red record mark while the screen is recorded or shared, the mic mark while something listens
- The stick widget: saved, nearly full (amber), Leave no trace, Touch nothing, pulled out, installed

### M11-09 The island, the clipboard and workspaces
Pictures: R1.29-36, R4.10-15, R22.20-21. Features: F38. Files: `island/contents/ui/main.qml`, new `areas/workspaces.py`, `defaults.sh`.

- Colours from the new `island.*` tokens: it is #060708 and turns #1d2126 while open. The dot is `accent.live`, and only when a phone is linked. Nothing copied shows no "0 clips". "Meta V" becomes "Super V" (line 360)
- The list: content 11 px higher, rows 10 in from the edge, command clips mono 12, times `island.muted`, no line along the top, the shadow
- Workspaces: today nobody can make or name one, so clips per workspace mean nothing. Right-click the island: the list, New workspace, Rename this one, Remove this one. `org.kde.KWin /VirtualDesktopManager`: `createDesktop`, `setDesktopName`, `removeDesktop`, `current`. New accounts start with one, named Home. Names up to 24 letters. Ctrl Super Left and Right are Plasma's own keys: add them to the manual page `keys`. A loadout keeps the names

### M11-10 The dock
Pictures: R3.1-19. Files: `themes/build.py` `tasks()` line 175, `layout/…js`.

It stays Plasma's task manager, 58 high with 44 px tiles (owner's decision). What it can show through the `widgets/tasks` SVG prefixes: `normal`, `hover`, `focus`, `attention`, `minimized`, `progress`. Give each its picture: a dot, a wider dot in front, two dots for two windows, an accent dot for asking, a 2 px line for progress. Names on hover 24 high without Plasma's big tooltip. Missing package: the tile at 40% and "Not installed" as its name. What Plasma draws differently with the same meaning is allowed.

### M11-11 The control centre
Pictures: R4.1-8, R4.16-18, R20.3. Files: `control/contents/ui/main.qml`, `areas/panel.py`.

- 372 wide: Plasma's frame adds 10 a side, so the content is 352 and the cards 344. Today it measures 384 by 418 with 20 px margins
- What this computer doesn't have isn't shown. No tile says Unavailable and no slider says unavailable (lines 225-444). A wired computer gets a Wired tile. Two columns close up
- Subtitles name the network, the device or the VPN, not On. Cards are Built in and USB adapter, not wlan0. The word is "Not connected", and "Listening, cannot browse" with Back to normal
- "71.8 of 1081.1 GB" becomes "72 GB of 1.1 TB". One rule for sizes everywhere: whole numbers from 10 up, TB from 1,000 GB
- Turning on takes time: "Turning on…", then after 10 s what is in the way (`rfkill`)
- Save and eject replaces the panel's contents (R4.8), then M10-15. At 1280 by 720 and 150% the middle scrolls and the foot stays

### M11-12 The clock
Pictures: R23.1-3. Files: new `plasmoids/clock/`, `layout/…js`.

One popup instead of Plasma's calendar and its separate notice list: the month, what you missed, Quiet. `org.kde.notificationmanager` has the history and the Do not disturb setting. Quiet offers 1 hour, until morning, until I turn it off, and says when it ends. Hide Plasma's notification icon for good.

### M11-13 Wi-Fi
Pictures: R23.4-11. Files: new `plasmoids/network/`, `layout/…js`.

The bar's icon opens our list, not Plasma's. `org.kde.plasma.networkmanagement` gives QML the networks and `Handler.addAndActivateConnection(device, path, password)`, so a password never becomes a command's argument. The row grows for the password and keeps it after a wrong one. After 15 s it says the signal is weak. A sign-in page opens in a Browser window of its own (NetworkManager's `portal` state). Networks joined here are managed by Connections like any other (`areas/networks.py`). R23.11 needs the 802.1x fields: if the handler can't take them, the row opens Plasma's editor, and the part is marked with that.

### M11-14 Battery, Bluetooth and sound
Pictures: R23.12-17. Files: new `plasmoids/power/`, `plasmoids/bluetooth/`, the control widget.

Battery: percent, time left, Quiet, Balanced, Fast (`powerprofilesctl`), Keep the screen on. Bluetooth: our own list in place of the wizard, through `org.kde.bluezqt`, with an agent that shows a code where the device needs one. If KDE's own agent can't be replaced, R23.14 is its window in our colours. Sound: the devices behind a caret beside the volume bar. Playing: one card from MPRIS in the control centre, gone when it ends. Tray icons of other apps sit under one caret (Plasma's own expander, our icon).

### M11-15 Notices
Pictures: R5.1-11, R5.18-23, R27.15-20. Files: `themes/build.py`, `service.py`, `areas/*.py`, `kit/Notice.qml`.

Plasma draws them: 340 wide, corner 14, our colours, under the bar on the right. Ours are the words, the order of the buttons (the cautious one first, never in accent), what replaces what, and how long. One thing that changes has one notice that changes (`replaces_id`). Four or more fold after two. While the control centre is open they stand left of it, if Plasma lets us move them. Else mark R5.10 with that. Small questions stay in their row (R5.18, R5.19). What can be undone is done, with Put back for 6 seconds.

New ones: a call (KDE Connect telephony), a phone that asks to pair, a phone that tries the trackpad while its switch is off (R27.17: only then, a phone with the switch on is never asked), a drive plugged in (nothing opens by itself), headphones, the stick is full.

### M11-16 Alt Tab, keys and screens
Pictures: R25.1-19. Files: new `desk/plasma/tabbox/tiger/`, `desk/plasma/look-and-feel/`, `desk/plasma/outline/`, `defaults.sh`.

- Alt Tab: a KWin window switcher package (`KPackageStructure: KWin/WindowSwitcher`, `contents/ui/main.qml` with `TabBoxSwitcher`), installed in `/usr/share/kwin/tabbox/`, chosen with `kwinrc [TabBox] LayoutName`. Pictures of windows are empty with software drawing: allowed in the container, the app's icon stands in
- The pill for volume, brightness, mic and keyboard: Plasma's on-screen display comes from the look-and-feel package's `contents/osd/`. Make a small package that holds only that and falls back to Breeze for the rest. If 6.7 loads it from elsewhere, find where, write it down, and use that
- Where a window will land: `kwinrc [Outline] QmlPath`, one flat shape in `accent.soft`
- Super P: the same package, if it can hold the screen chooser. Else Plasma's in our colours, marked so. Keep this? is Plasma's too
- Caps Lock shows nothing on the desk

### M11-17 Arranging windows
Pictures: R18.20-27. Files: `kwin/arrange/contents/code/main.js`.

One, two, three and four are right. Five or more: the oldest go behind the last place with their edges showing, 12 px each. A window that won't shrink keeps its smallest width (`minSize`) and the others share the rest. At 1280 by 720, two side by side at most. The gap of 10 stays. Again puts all back: also those that were maximised or halved.
