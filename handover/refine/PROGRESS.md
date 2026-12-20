# What is left of the refinement

Written by `handover/state.py`. Do not edit by hand. Pictures are R, features are F. To see pictures beside ours: `python handover/state.py look`.

**64 of 569 finished.** 503 to do, 2 built, not checked, 61 checked, 3 left out.

| Item | Checked | Built, not checked | To do |
|---|---|---|---|
| M10-02 Shared parts, drop-down lists and the question window | 27 of 27 | - | - |
| M10-03 Menus | 24 of 26 | R22.18-19 | - |
| M10-04 The X-ray panel | 7 of 7 | - | - |
| M10-05 One widget theme for every program's windows | 6 of 6 | - | - |
| M10-06 What Files, Plasma and other programs ask | 0 of 17 | - | R26.1-6, R26.8-11, R26.13-19 |
| M10-07 Commands for every tool | 0 of 2 | - | F1, F2 |
| M10-08 Find a tool | 0 of 9 | - | R7.3-4, R24.1-2, R24.18-21, F3 |
| M10-09 The tool's own column | 0 of 21 | - | R7.5-12, R24.6-17, F24 |
| M10-10 Learn, and what you know | 0 of 5 | - | R7.1-2, R7.14, R24.3, F4 |
| M10-11 The Toolbox in smaller windows | 0 of 6 | - | R20.4-5, R24.22-25 |
| M10-12 Recipes that do what they say | 0 of 12 | - | F5, F6, F7, F8, F9, F10, F11, F12, F13, F14, F15, F16 |
| M10-13 The recipe page | 0 of 19 | - | R8.1-17, R20.6, R24.4 |
| M10-14 The learning path, with real tools | 0 of 9 | - | R7.13, R24.5, F17, F18, F19, F20, F21, F22, F23 |
| M10-15 Before you leave | 0 of 6 | - | R27.9-14 |
| M10-16 Admin prompts that name their job | 0 of 7 | - | R5.12-17, F25 |
| M11-01 Shortcut presses the keys | 0 of 23 | - | R28.1-19, R28.27-28, F26, F27 |
| M11-02 Shortcut's own window | 0 of 11 | - | R28.20-26, F28, F29, F30, F31 |
| M11-03 The full sheet, with every command | 0 of 14 | - | R9.1-11, F32, F33, F34 |
| M11-04 The launcher | 0 of 16 | - | R6.1-12, R20.2, F35, F36, F37 |
| M11-05 The window frame | 0 of 9 | - | R18.1-9 |
| M11-06 Files and Terminal | 0 of 7 | - | R18.10-16 |
| M11-07 Other apps | 0 of 2 | - | R18.18-19 |
| M11-08 The bar | 0 of 36 | - | R1.1-28, R1.37-44 |
| M11-09 The island, the clipboard and workspaces | 0 of 17 | - | R1.29-36, R4.10-15, R22.20-21, F38 |
| M11-10 The dock | 0 of 19 | - | R3.1-19 |
| M11-11 The control centre | 0 of 12 | - | R4.1-8, R4.16-18, R20.3 |
| M11-12 The clock | 0 of 3 | - | R23.1-3 |
| M11-13 Wi-Fi | 0 of 8 | - | R23.4-11 |
| M11-14 Battery, Bluetooth and sound | 0 of 6 | - | R23.12-17 |
| M11-15 Notices | 0 of 23 | - | R5.1-11, R5.18-23, R27.15-20 |
| M11-16 Alt Tab, keys and screens | 0 of 19 | - | R25.1-19 |
| M11-17 Arranging windows | 0 of 8 | - | R18.20-27 |
| M12-01 Pairing | 0 of 9 | - | R10.5-13 |
| M12-02 The phone's window | 0 of 18 | - | R10.1-4, R10.14-26, R20.7 |
| M12-03 Arrivals | 0 of 19 | - | R11.1-19 |
| M12-04 The private start modes keep their word | 0 of 5 | - | F39, F40, F41, F42, F43 |
| M12-05 Watch | 0 of 7 | - | R12.1-7 |
| M12-06 Connections | 0 of 6 | - | R12.8-13 |
| M12-07 Capture | 0 of 12 | - | R13.1-12 |
| M12-08 Speaking | 0 of 13 | - | R13.13-24, F44 |
| M12-09 Look and Loadouts | 0 of 13 | - | R14.1-13 |
| M12-10 Welcome | 0 of 10 | - | R15.1-10 |
| M12-11 The stick | 0 of 13 | - | R16.1-12, F45 |
| M12-12 Put a copy back | 0 of 1 | - | F46 |
| M12-13 Practice sites | 0 of 6 | - | R16.13-17, F47 |
| M12-14 The start menu, starting and leaving | 0 of 9 | - | R4.9, R17.1-5, R17.16-18 |
| M12-15 Signing in and the lock screen | 0 of 10 | - | R17.6-15 |
| M12-16 The service and its notices | 0 of 1 | - | F48 |
| M12-17 The website says what waits | 0 of 3 | - | F49, F50, F51 |
| M12-18 Small screens, and the last look | 0 of 1 | - | R20.1 |
| M12-19 The Shelf | 0 of 1 | - | F52 |

## Left out, and why

- **R22.3 Terminal**: The shortened Konsole popup shows Copy, Paste, Find and Split View Left-Right. This build exposes New Tab only on the main window, File menu and dock, and has no session action for command lookup. Merging the main XML broke the native popup.
- **R22.7 An app still sending its menu**: Plasma exports the menu when the app has supplied it. The applet has no loading state to display or capture. M10-03 permits this omission.
- **R22.17 VS Code and Ingle**: VS Code and Ingle use their own Electron popups and are absent from the desk test image. M10-03 explicitly allows leaving out this comparison.

## Checked last

- **R22.15 At 150% text** (2026-12-20, codex): The Monsoon menu scales to 329 px across at 150 percent. The long labels and shortcuts fit. Konsole draws its own shortcut font and sizes rows to the scaled type.
- **R22.16 Browser, right-click** (2026-12-20, codex): Right-clicking the local link shows open, save and copy. Firefox ESR paints extra rows and a grey internal surface. Verified separately that a native GTK 3 entry uses the rounded Monsoon menu, 26 px rows and grey disabled Paste.
- **R2.1 The tiger** (2026-12-20, codex): All eight labels, 26 px rows, Lock shortcut and blue Save and eject above Shut down agree. Plasma rounds the outer frame and the software shadow is faint.
- **R2.2 An app’s menu** (2026-12-20, codex): The Files menu has rounded corners, disabled grey text, 26 px rows and right-aligned shortcuts. Dolphin supplies its own icons, Create New and additional actions. Hover was outside Rename in this grab.
- **R2.3 Menus that did not fit** (2026-12-20, codex): A narrow bar uses the compact Plasma menu, the fallback in M11-08. Each File, Edit and other app entry opens to the side. Plasma collapses the entire list and sizes it to the names.
- **R2.4 A longer menu than the screen** (2026-12-20, codex): The native font list scrolled under a stationary pointer. At the bottom its 26 px blue row and down caret agree. Font names make the menu wider than weekdays.
- **R2.5 A running app in the dock** (2026-12-20, codex): A running Terminal offers Open New Window, Unpin and Close in a rounded menu above the dock. Plasma uses separate window tiles and adds More and panel settings.
- **R2.6 The wallpaper** (2026-12-20, codex): After signing in again, the desktop keeps Create New, Paste, Open Terminal, Desktop and Wallpaper and Display Configuration. Plasma adds Icons and Undo and chooses their order.
- **R2.7 A file, with Open with** (2026-12-20, codex): Dolphin includes Show the command and Send to phone. Open With gives Kate and Other Application for the HTML file. The native Wayland popup leaves a gap despite the 4 px Kvantum overlap setting.
- **R2.15 Padma** (2026-12-20, codex): Padma now has a light menu, dark type and teal File tab immediately after switching. Dolphin supplies the longer list and icons. The screenshot lacks Rename hover.
- **R2.16 Jonaki** (2026-12-20, codex): Jonaki uses the green menu and yellow File tab on the same open Dolphin window. Plasma displays the app icons, order and shortcuts. Rename is not hovered in the grab.
- **R2.17 Neel** (2026-12-20, codex): The same open menu now uses the Neel blue fill and orange active tab. The unhighlighted Rename and extra rows are from the live Files menu.
- **R22.1 A title bar** (2026-12-20, codex): The title menu has Monsoon fill, 26 px rows and a divider before Close. KWin draws square outside corners in this session, adds icons and groups the secondary actions under More Actions.
- **R22.2 A clip, in the clipboard** (2026-12-20, codex): With two real clipboard entries and the simulated phone, all six labels, two dividers and four mono hints line up in the 236 by 184 popup. The island is behind it instead of the wallpaper.
- **R22.4 Toolbox in the dock** (2026-12-20, codex): The four Toolbox actions and icons agree, including Practice sites. Checked each target via the launcher command. Plasma adds its Unpin and panel rows, so the menu grows.
- **R22.5 Phone in the dock** (2026-12-20, codex): With pairing simulated the first three actions are Send a file, Open Arrivals and Ring it with the desk icons. Without pairing there is only Pair a phone before the native Plasma rows.
- **R22.6 Words you have selected** (2026-12-20, codex): Cut, Copy, Paste and Select all have the same positions, divider, mono hints and 200 by 123 rounded surface. The actual selected launcher text shows behind the menu.
- **R22.8 Keys in a menu** (2026-12-20, codex): The native title menu has no mnemonic underlines at rest. With Alt held its letters are underlined and the hovered row is blue. KWin supplies its own accelerator letters.
- **R22.13 Near the right edge** (2026-12-20, codex): More Actions opens left of the highlighted row at the right edge. The full capture shows both surfaces. KWin uses a wider list of window commands and controls their placement.
- **R22.14 Near the bottom** (2026-12-20, codex): At the bottom the Terminal popup shifts up so its last row stays on screen. The native rows and placement around the pointer differ from the four file actions.
- **R2.8 A file is chosen** (2026-12-20, codex): Dolphin with a selected file. Same seven rows, groups, fingerprint selection, two-line explanation and green fact. We ask for comparison with the maker's code without promising authenticity. The apparent extra height is the matching sidebar behind the 520 by 291 panel.
- **R2.9 No file is chosen** (2026-12-20, codex): With only the folder selected, the file rows are grey, the folder command uses the actual home path and the foot gives the instruction and Needs a file. The lower-right edge overlaps Dolphin's matching fill.
- **R2.10 A row that changes something** (2026-12-20, codex): Clicked Rename in the live panel. The amber warning and one-file change replace the green fact. The 26 px rows and two link buttons align within a pixel, with Files behind the panel.
- **R2.11 Copied** (2026-12-20, codex): Clicked Copy. Copied replaced it on the same row, and reset after 1.6 seconds without closing the panel. wl-paste gave the quoted full path. The fingerprint advice is the same as R2.8.
- **R2.12 No list for this app** (2026-12-20, codex): Same 360 by 130 card and See the list button. A stock Qt window identified as Ingle exercised the real KWin and service path. The fill measurement runs into the background at the right.
- **R2.13 The desk service stopped** (2026-12-20, codex): Stopped the service in the container. The panel stayed up with one restart button, the two lines and the same title. The failed colour point is under the button lettering. The service was restarted after capture.
- **R2.14 Nothing in front** (2026-12-20, codex): On an empty desktop the 360 by 114 card gives the two lines, Open Files and Open Terminal in the same places. The wallpaper and bar beyond the corners differ.
- **R2.18 X-ray in Padma** (2026-12-20, codex): Padma on a narrow screen has four visible rows, a 356 by 188 panel, the short explanation and the green shield. Other commands stay available by scrolling. The bright wallpaper makes the edge measurement wider.
- **R18.17 Kate, and every KDE app** (2026-12-20, unnamed): Kate in the Kvantum theme with defaults.sh: no toolbar, address row or mini map, no Breeze frames, tabs as fills with corner 6, side icons 16, the editing area in the theme's own code colours (Tiger<Name>.theme: import and print in code.flag, the string in code.value, line numbers in text.tertiary), and only the line and the language at the foot, as Line 5, Column 1 and Python. A new window opens on Untitled, not the welcome page. Differs: the strip of side buttons is surface.window, since Kvantum treats Kate as a dialog; Kate's own back, forward and split buttons on the tab row, its bottom tool buttons and the file encoding at the foot (its words); our test opens the file with the cursor on line 5.
- **R26.12 Choose a colour, a font or a date** (2026-12-20, unnamed): Qt's own Select Font window (the KDE platform theme gives no smaller one here): title bar, body in surface.window, lists with the chosen row as an accent.soft fill with corner 6, fields and the drop-down in surface.raised, Effects and Sample as titles over space with no group frame, Cancel and OK at the foot with OK at the right and filled as the default. Differs: Qt's window has more parts than the one drawn (style, size, effects, sample), so it is larger and the colour points for the buttons land on its body; OK is filled with accent.soft, not accent.base, as in R26.7.
- **R26.22 Neel** (2026-12-20, unnamed): Neel. Kate's own Close Document question, drawn by the new Kvantum theme: title bar in surface.sidebar, body in surface.window, buttons 30 tall with corner 6 in surface.raised, no outlines and no blue glow, focus as the 2 px line in the foot. The rest is Kate's: its words in one paragraph, Breeze's warning triangle in place of the tile (the icon theme has no dialog icons; M10-06), and its buttons Cancel, Discard, Save in one row, because Discard has the No role, not Destructive, so no style can stand it apart or make it red. Kate marks this question as risky, so Cancel is its default and is the one filled, in accent.soft: Kvantum gives a default button the same words as every button, so accent.base with accent.on can't be had (01-DECISIONS). The colour points land on the body where the picture has buttons, because Kate's buttons sit higher.
- **R26.7 Close without saving?** (2026-12-20, unnamed): Monsoon. Kate's own Close Document question, drawn by the new Kvantum theme: title bar in surface.sidebar, body in surface.window, buttons 30 tall with corner 6 in surface.raised, no outlines and no blue glow, focus as the 2 px line in the foot. The rest is Kate's: its words in one paragraph, Breeze's warning triangle in place of the tile (the icon theme has no dialog icons; M10-06), and its buttons Cancel, Discard, Save in one row, because Discard has the No role, not Destructive, so no style can stand it apart or make it red. Kate marks this question as risky, so Cancel is its default and is the one filled, in accent.soft: Kvantum gives a default button the same words as every button, so accent.base with accent.on can't be had (01-DECISIONS). The colour points land on the body where the picture has buttons, because Kate's buttons sit higher.
- **R26.20 Padma** (2026-12-20, unnamed): Padma. Kate's own Close Document question, drawn by the new Kvantum theme: title bar in surface.sidebar, body in surface.window, buttons 30 tall with corner 6 in surface.raised, no outlines and no blue glow, focus as the 2 px line in the foot. The rest is Kate's: its words in one paragraph, Breeze's warning triangle in place of the tile (the icon theme has no dialog icons; M10-06), and its buttons Cancel, Discard, Save in one row, because Discard has the No role, not Destructive, so no style can stand it apart or make it red. Kate marks this question as risky, so Cancel is its default and is the one filled, in accent.soft: Kvantum gives a default button the same words as every button, so accent.base with accent.on can't be had (01-DECISIONS). The colour points land on the body where the picture has buttons, because Kate's buttons sit higher.
- **R26.21 Jonaki** (2026-12-20, unnamed): Jonaki. Kate's own Close Document question, drawn by the new Kvantum theme: title bar in surface.sidebar, body in surface.window, buttons 30 tall with corner 6 in surface.raised, no outlines and no blue glow, focus as the 2 px line in the foot. The rest is Kate's: its words in one paragraph, Breeze's warning triangle in place of the tile (the icon theme has no dialog icons; M10-06), and its buttons Cancel, Discard, Save in one row, because Discard has the No role, not Destructive, so no style can stand it apart or make it red. Kate marks this question as risky, so Cancel is its default and is the one filled, in accent.soft: Kvantum gives a default button the same words as every button, so accent.base with accent.on can't be had (01-DECISIONS). The colour points land on the body where the picture has buttons, because Kate's buttons sit higher.
- **R22.9 Closed, and open** (2026-12-20, unnamed): Same list from the new kit/Choice.qml: label, the field in accent.soft while open, menu fill corner 10 with a shadow, rows 26, the current choice lit in accent.base, the tick column kept. The popup opens over its own field as R22.10-12 draw it, so it sits 4 px lower than this picture. Arrivals' rules use it in place of the old ComboBox.
- **R22.10 More than 8 choices** (2026-12-20, unnamed): Same: from 9 choices a field on top with the magnifier filters as you type, the first match lit, 8 rows before it scrolls. Ours has no blinking cursor in the grab, and no clear button, as drawn.
- **R22.11 Some can’t be chosen** (2026-12-20, unnamed): Same rows: Backup drive lit with 412 GB free in mono at the right, Kingston and This stick grey with their reasons at the right, not in a tip. Grey rows can't be chosen by pointer or keys.
- **R22.12 Nothing to choose** (2026-12-20, unnamed): Same: one grey line, Plug a card in, and it shows up here, in a menu one row tall over the field, which keeps its place.
- **R27.1 Over its own window** (2026-12-20, unnamed): Same question from kit/Question.qml asked by the real Stick window through Window.ask(): 372 wide, corner 14, centred, the window behind under 62% surface.window, red drive tile, the name field with the rest of Backup faint after Back, Erase and copy grey until it matches. The Stick window behind is today's, not the one drawn (its own item), and our grab has KWin's title bar, so the colour points land 24 px off.
- **R27.2 Nothing is in front** (2026-12-20, unnamed): Same card from kit/QuestionWindow.qml (asking in main.qml), with no cover over the desk; on the stick it sits a third of the way down the screen through the layer shell. In the X11 test session the window's corners and shadow show black, as every Panel does there. The points that disagree are on letters and that shadow.
