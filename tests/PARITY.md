# Parity with the pictures

**From M10 on, `handover/refine/` takes over.** It has 529 newer pictures, the list of what is left, and `handover/refine/COMPARE.md` on how to compare. This page stays for two things: the commands that take our pictures, and the measured rows marked FIX, which belong to whichever M10 to M12 item covers that screen. Where a row here and a newer picture disagree, the newer picture wins. The rows marked "decision" were decided on 20 December: see "Decided for the refinement" in `handover/01-DECISIONS.md`.

Every desk screen is compared with its picture in `handover/design/desk/` (the frames of the Figma file, at
1440 by 900). This file is the map for whoever refines the interface next: how to take our pictures, which
picture each one is held against, what has been fixed and why, what is still different, and what nobody has
looked at yet. The measured, line-by-line reports are in `tests/parity/`; how they were made is in
`tests/parity/README.md`.

Start here: read "Still different" below, then the report for the area you take. Retake the pictures before
trusting any line number.

## Taking the pictures

The images are built from `tests/container/Dockerfile`, which pins the same Kali snapshot as `packaging/`:
`docker build -t tiger-qa:apps --target apps tests/container`, and `--target grub` or `--target editors`
for the start menu and the typing test (`tests/TYPING.md`). The pictures of `handover/refine/` are taken with
`STATE_SHOTS="R7"` and the files in `tests/states/`: how, in `handover/refine/COMPARE.md`.

All of it runs in the offline `tiger-qa:apps` container: Plasma on a virtual X screen under KWin with
software rendering (QPainter), no network, no phone, no Bluetooth or Wi-Fi hardware. Shader effects, Kirigami
`isMask` and MultiEffect masks do nothing there; use techniques without shaders. `OUT` is an empty folder.

```
# The whole screen in each theme: desk (Terminal + Files), control centre, clipboard, launcher; then in
# Monsoon the X-ray panel, three arranged windows, the login screen and the lock screen. About 10 minutes.
docker run --rm --network none --shm-size=1g -e "PLASMA_SHOTS=monsoon padma jonaki neel" \
  -e KWIN_WIDTH=1440 -e KWIN_HEIGHT=900 -v "OUT:/out" -v "$PWD/desk:/src/desk:ro" \
  -v "$PWD/docs:/src/docs:ro" -v "$PWD/tests:/src/tests:ro" -v "$PWD/tests/session-qa.sh:/session.sh:ro" \
  -v "$PWD/tests/desk-shots.sh:/panel.sh:ro" tiger-qa:apps timeout 1200 bash /panel.sh

# Every desk window and its states (WINDOWS and STATES in tests/theme-windows.py) in the four themes, plus a
# JSON report of shortened, cut-off and faint text. Same mounts, -e THEME_SHOTS=100 instead of PLASMA_SHOTS.
# THEME_SHOTS=150 for 150% text; KWIN_WIDTH/KWIN_HEIGHT 1280 720 or 1920 1080 for the other screens.

# Every state a sheet of pictures draws, from tests/states/R7.json (our windows, with KWin's frame) and
# tests/states/R22.sh (menus on the whole screen): /out/R7.1.png and so on. Same mounts as above, with
# -e STATE_SHOTS="R7 R22" instead of PLASMA_SHOTS. Then python handover/compare.py R7.1 OUT/R7.1.png.

# The start menu, booted from a small CD in QEMU. tiger-qa:grub is the grub stage of tests/container:
# tiger-qa:vm plus grub-pc-bin, grub-common, xorriso and mtools.
docker run --rm --network none -v "$PWD:/src:ro" -v "OUT:/out" tiger-qa:grub bash /src/tests/start-menu-shot.sh
```

Contrast is checked at build time: `python -m themes.build` prints the lowest text contrast per theme
(all four are above 4.5:1 on 81 pairs).

## Which picture against which shot

| Picture | Our shot | In scope |
|---|---|---|
| 1.1 desk | `<size>-monsoon-desk` | Bar, island, Terminal, Files, frames, dock |
| 1.2 X-ray | `<size>-monsoon-xray-open`, window `xray` | The panel beside the menu |
| 1.3 launcher | `<size>-monsoon-launcher`, window `launcher-query` | Search, results, preview. Prefix hints: #26 |
| 1.4 tiled | `<size>-monsoon-arranged` | The arrangement and its gaps (M4-06). The chooser popup is not in the brief |
| 2.1 Toolbox | window `toolbox` (Neel) | Learn page. Progress data: #24 |
| 2.2 recipe | window `toolbox-recipe` | All but the Run button and the Slate line |
| 2.3 cheat-sheet | window `cheats` | Header, tabs, keys, rows. Header details: #26 |
| 2.4 Slate and SayDraft | window `speak` (the voice strip) | Slate and SayDraft are not in the test image |
| 2.5 Ingle | not taken | Not in the test image |
| 2.6 find a tool | windows `toolbox-find`, `toolbox-tool` | Headline, rows, detail |
| 2.7 learning path | window `toolbox-path` | Steps, the help panel |
| 3.1, 3.2 Watch | window `watch` | Left out; Watch lists new devices (M7-06) |
| 4.1 clipboard | `<size>-monsoon-clips` | The left column. The Shelf is not in the brief |
| 4.2 Capture | window `capture` | All but finding secrets |
| 4.3 control centre | `<size>-monsoon-control` | All but Undercover and See-through |
| 4.4 Connections | window `networks` | All. "Pair something new": #27 |
| 5.1 Look | window `look` (Padma) | All |
| 5.2 to 5.4 themes | `<size>-<theme>-desk` | Colours of everything above |
| 6.1 start | `start-menu.ppm` | All but "Last used" and F2. More stays (M8-03) |
| 6.2 lock | `<size>-monsoon-login`, `-lock` | Login per M3-05. Lock stays Plasma's own. Phone unlock is later |
| 7.1 Phone | window `phone` | Side column now; the four tabs are decided (#25) |
| 7.2 Arrivals | window `arrivals` | Rows and rule card; becomes a Phone tab (#25) |
| 7.3 pair a phone | window `phone-pair` | Lists and code card. No QR code yet (#25) |

## Earlier rounds

Rounds 1 to 5 are in `git log --grep M9-03`: the window harness, the bar and dock made photographable, dock
tiles and frames, round window bottoms (Aurorae 4 px frame), bar glyphs as `tiger-<name>` theme icons,
floating popups, the clipboard rebuilt to 4.1, the Find a tool rows, the Learn page widths, the minimal
terminal prompt.

## Fixed in round 6 (20 December 2026)

| What was wrong | Cause | Change | Where |
|---|---|---|---|
| Control centre cards 20 px from the popup edge, 12 in 4.3 | Plasma's 10 px frame plus our 14 | Inset 6, popup 356 so cards are 344 | `plasma/plasmoids/control/contents/ui/main.qml` near "12 from the popup's edge" |
| Start menu showed no descriptions under the choices | GRUB adds each theme component to the front of its list, so later ones are drawn first: the menu's row boxes covered the labels | Labels listed before `boot_menu` | `image/variant-tiger/bootloaders/grub-pc/theme/theme.txt` |
| Start menu wording, grey and icons differed from 6.1 | | 6.1's sentences, `#9EA3AA`, grey icons (`#A8AAAF`), an "E Edit how it starts" hint on a key cap | same file, `theme/key.png`, `theme/icons/*.png` |
| Login showed an editable name box above the passphrase: two fields | | One user: the box hides and the field reads "Passphrase for NAME". Clock 64, body 13, date 15, clock-to-date gap closed by 8, a visible chevron on the session and keyboard lists | `desk/sddm/tiger-shell/Main.qml` |
| After a theme change, open terminals kept the old colours (Padma's terminal stayed black) | `_terminals` only reaches shells registered by our zsh hook, and `DefaultProfile` only affects new windows | Every open Konsole session on one of our profiles is moved with Konsole's D-Bus `setProfile` | `desk/tigershell/theme.py` `_konsoles` |
| Bar glyphs white on Padma's white bar; Dolphin's place icons invisible on Padma and Jonaki | Our icon themes lacked `FollowsColorScheme=true`, so apps never recoloured `ColorScheme-Text`; each glyph kept the colour in its file, and apps pick up the icon theme one change late | Both themes declare it; apps recolour from their own palette | `desk/icons/build.py` index |
| Tiger mark in the bar dull and smeared | The SVG's squares sit half a pixel down and Qt ignores `crispEdges`, so every row was split over two at 75% | Drawn from the SVG's squares on the pixel grid | `desk/icons/build.py` `brand()` |
| Launcher: "who is on my network" found nothing | Every non-stop word must match, and "who" was not a stop word | `who`, `are`, `there` added | `desk/tigershell/find.py` `STOP` |
| Phone clock date faint at 150% text | Light picture behind white text | Flat 18% dim and a wider round ring. The phone audit says this makes 7.1's picture dull: see below | `desk/ui/Phone.qml` |
| The pictures did not cover half the screens | | Window states (Find, tool, path, recipe, pairing, launcher query, voice strip), X-ray open, arranged windows, login, lock, start menu, four themes; Toolbox and Phone reset between themes, typed words cleared; commands with inline colours skipped by the contrast check | `tests/desk-shots.sh`, `tests/theme-windows.py`, `tests/start-menu-shot.sh` |
| Start menu icons 9 px above each row's middle; chosen row too light and blue; titles 14; countdown bright and close | GRUB centres a menu icon on the title line and cannot move it alone | The menu keeps an empty icon slot (`item_icon_space` 32) and each icon is its own image, centred on its row; chosen row `#26292E`; titles 13 (a `geist-13.pf2` is built); countdown in the description grey, 6 lower | `theme.txt`, `theme/focus_*.png`, `config.cfg`, `image/build.sh` |
| X-ray chip filled the bar's 34 height at 12% ink | The panel stretches the button | Background 24 high, centred; 7% ink, 12% on hover | `plasma/plasmoids/xray/contents/ui/main.qml` |
| Bar clock 13.3 regular, 9 from the edge | | 9 pt (12 px) medium, then a fixed 6 px spacer | `plasma/layout/org.kde.plasma.desktop-layout.js` |
| Cheat-sheet handle an accent bar on the screen's edge | | Grey (text.tertiary) 72 x 3, round ends, 4 above the edge | `desk/ui/Cheats.qml` handle |
| Popup corners 10 where 4.1, 4.3 and 4.4 measure 14 | Plasma popups used the menu radius | New token `shape.radius.panel: 14` for popups and notices; Plasma's popup frame and the clipboard's black cover use it | `desk/themes/tokens.json`, `themes/build.py`, `island/contents/ui/main.qml` |
| Control centre: white subtitles, icons, Lock and Sleep; loose rows; Plasma's slider; tall bottom row | The bridge had no secondary colour; link buttons were 28 high | `desk.secondary` (text.secondary) for subtitles, usage (now 11), unavailable rows, inactive tile icons, Lock and Sleep; rows 10 apart; links 18 high and flush; Wi-Fi rows 10 apart with the broadcast glyph when listening; the stick icon green or amber; a 6 px ink bar with the handle only while used; power buttons 22 high | `control/contents/ui/main.qml`, `plasma/tigershell/Desk.qml` |
| Connections: corner 10, 29 px under the footer, title 4 low, the two empty states styled differently | A 290 minimum height | Corner 14, height from the content, title margin 2, error lines aligned with the title, the Wi-Fi empty line 11 tertiary like Bluetooth's | `desk/ui/Connections.qml` |
| Dock: top too tight, sides too wide (owner) | Plasma's task manager makes each task as wide as the dock is high, and Kirigami rounds icon slots down to 48 | Owner's choice: keep Plasma's task manager with smaller tiles. The 48 px dock picture holds a 44 tile; the dock is 58 high with 5 above and below the icon slot, so tiles sit 7 below its top and 14 apart; the running dot is on whole pixels, clear of the edge | `desk/icons/build.py` `DOCK_TILE`, `themes/build.py` `DOCK`, `plasma/layout` |
| The launcher showed "No matches" for every search, on the real desk as well as in the pictures | A list from the bus reaches QML as a sequence, and `Array.isArray` is false for it; the launcher threw the reply away. Round 6's first guess (stop words) was wrong | `Array.from` on any reply with a length. Checked in a session: 11 results for 1.3's words | `desk/ui/Launcher.qml` |
| Toolbox rows cut the description at 150% on 1280 x 720 | One line, elided | Up to two lines; the row grows | `desk/ui/Toolbox.qml` |
| Launcher tools that tie were listed by name ("0trace", "above"); nmap fell out of the first four | No order inside a kind | Words in a result's own name or description first, then easiest first, tools that only support others last; written into the contract | `desk/tigershell/find.py`, `02-CONTRACTS.md` |
| Launcher groups 36 apart where 1.3 has 40 (same 42 row pitch, same text sizes at 100%) | | 4 more above each section label after Best match | `desk/ui/Launcher.qml` |

Checked in the pictures of 20 December: Padma's terminal is white and Neel's navy after a theme change, Dolphin's
place icons and the bar glyphs follow each theme, the tiger mark has only solid pixels, the login shows one
field, the start menu matches 6.1 row for row except the More row. Taken again after the last batch: the X-ray
chip is 24 high with a faint fill, the clock 12 medium about 15 from the edge, the handle grey 4 above the
edge, popups round at 14, and the control centre's subtitles, inactive icons, Lock and Sleep grey with the
stick icon green. The login's `size` property, lost in one edit, was put back after its warnings showed in
the run's log: read `/tmp/sddm.log` lines in the Plasma run's output after changing the login screen.

The window matrix that M9-03's brief asks for, run on 20 December after the fixes above (every desk window
and its states, four themes; `tests/theme-windows.py` reports text that is cut, shortened, overflowing or
below 4.5:1):

| Screen | Text size | Windows | Findings |
|---|---|---|---|
| 1920 x 1080 | 100% | 76 | none |
| 1280 x 720 | 100% | 76 | none |
| 1280 x 720 | 150% | 76 | none after two fixes: 4 Toolbox rows were shortened (they now wrap to two lines); then the launcher's results, showing for the first time, shortened their one-line descriptions. Those repeat in full in the preview, as in 1.3, so `Kit.Row` marks them `previewed` and the report skips them |
| 1440 x 900 | 100% | 76 | none (the earlier round) |

Owner decisions this round (in `handover/01-DECISIONS.md` and #25): the paired Phone window gets four tabs,
Photos, Files, Messages and Notices, with transfers and a drop zone; Arrivals becomes a tab there; no QR code
on the pairing page until the phone app and the desk agree what it holds. M9-03 may ship with #24 to #27
open.

## Still different, in the order a person notices

FIX means the report gives the exact change. Decision means the picture and a brief disagree, or the work is
larger than a fix; ask the owner before building. The report column names the file in `tests/parity/`.

Filed on GitHub when M9-03 shipped: rows 1 to 4, 8, 11 to 13 and 31 in #30; 6, 19 to 21 and 32 (owner
decisions) in #31; 15 to 18 in #28; 22 to 26 in #29; 27 in #24; 28 to 30 in #25; 14 in #27. Close a row's
issue line when its fix is checked in a picture.

### Theme changes (every theme but the first)

| # | Difference | Verdict | Report |
|---|---|---|---|
| 1 | Check that round 6's terminal and icon fixes hold in all four themes, including Kate and Firefox | verify | desk 5.x |
| 2 | Control centre colours: changed in round 6 (secondary colour, green stick icon). Check that Kirigami applies an icon `color` now that the icon themes follow the colour scheme; tile and card fills still drift from surface.raised (`Desk.qml` `raised`) | verify, FIX | control 4.3 #7, #39 |
| 3 | Capture bar turns white in Padma; its fills are bluish where 4.2 is near-black neutral | FIX | control 4.2 |
| 4 | Island dot is accent.base; 4.1 uses accent.live | FIX | control 4.1 |

### Desk chrome

| # | Difference | Verdict | Report |
|---|---|---|---|
| 5 | Dock: smaller tiles in round 6 (owner: keep Plasma's task manager). Now 58 high, 44 tiles 14 apart, 7 below the top, 12 in from the ends; 1.1 is 64 high, 44 tiles 10 apart, 8 below the top, 10 in. The rest is the price of the stock task manager (see "The dock"). 1.1's group separators stay out (`01-DECISIONS.md`) | accepted | desk 1.1 |
| 6 | Each window has a 4 px `surface.window` edge on its sides and bottom (the price of round bottom corners under Aurorae). It shows as a ring where the app's own colour differs: terminal, Files sidebar | decision: square bottoms, or keep | desk 1.1 #23 |
| 7 | X-ray chip: fixed in round 6 (24 tall, 7%) | check | desk 1.1 #12 |
| 8 | Island goes off-centre with long menus (Kate) and its clip dot falls outside the pill | FIX | desk 1.4 #7 |
| 9 | Bar clock: fixed in round 6 (12 medium, 15 from the edge) | check | desk 1.1 #18 |
| 10 | Cheat-sheet handle: fixed in round 6 (grey, 4 above the edge) | check | desk 1.1 #48 |
| 11 | No app name in the bar while our own windows are in front; 1.3 shows "Desk" | FIX | desk 1.3 #1 |
| 12 | `desk xray` did not open the X-ray panel inside the session grab | investigate | desk 1.2 |
| 13 | Launcher: results show since round 6. "what is on my network" keeps one word, "network", which 127 tools hold through their jobs; ties now go to results with the words in their own name or description, then easiest first, so the tools read arp-scan, netmask, Nmap, Wireshark (1.3: nmap, arp-scan). The best match is Wi-Fi until a network is marked as yours, because the Map my network recipe is for marked networks only. Compare the launcher with the 100% shot: at 150% its rows grow with the text, as they should. Search glyph 16 (14), recipe results should use the Toolbox tile, the preview's facts line needs its icons and "Only looks" in state.ok; "Also" grouping | FIX / decision | desk 1.3 |
| 14 | Window titles in one colour ("desk — Konsole"); Files' column header and places sections | filed #27 | desk 1.1 |

### Popups

| # | Difference | Verdict | Report |
|---|---|---|---|
| 15 | No shadow under popups (4.1 and 4.3 show 0 14 36 at 32% of `#03080F`). `frame()` writes no `shadow-*` elements for `dialogs/background`: render the shadow once with Pillow (Gaussian blur), slice it into the eight pieces with hint margins (top 22, sides 36, bottom 50). Corners: fixed in round 6 | FIX | control 4.3 #3 |
| 16 | Clipboard: content 11 px low (Plasma's padding ignored), rows 20 in from the edge (10), times too faint, command clips mono 13 (12), "Copied" 12 (11), the island turns grey while open, a 1 px line along the top edge. Header pill against 4.1's tabs: decision | FIX / decision | control 4.1 |
| 17 | Control centre: slider, spacing, links, bottom row and colours changed in round 6. Still open: the popup is 356 wide where 4.3 is 372 with 14 insets (Plasma's frame adds 10; recheck after the corner change), tile subtitles say "On" where 4.3 names the network or device, the bar button glyph is 16 where 4.3 has about 13 | FIX | control 4.3 #1, #5, #13, #37 |
| 18 | Connections: layout fixed in round 6. Still open: state wording ("Joined by itself at 17:02", "Connected at 17:03, 64%") | FIX | control 4.4 #14, #15 |

### Windows

| # | Difference | Verdict | Report |
|---|---|---|---|
| 19 | 2.6: the picture's own query, "find pages my site doesn't link to", finds nothing: the search contract needs every word, and "my" matches no tool. Dropping stop words alone finds only ffuf (checked in round 6), because no job's `question` in `docs/data/tools.json` mentions pages or links. The picture's five tools (ffuf, gobuster, feroxbuster, dirsearch, wfuzz) need a job whose question is that sentence, plus the stop-word rule in `02-CONTRACTS.md`, `docs/assets/js/toolbox.js` and `desk/ui/Toolbox.qml` together | decision (content) | learn 2.6 |
| 20 | 5.1 Look: one row of eight themes, tabs, "Next theme Super T", other cards, a borderless sheet 283 high above the dock. Ours: two rows (the second repeats), 440 high, titled window | decision | control 5.1 |
| 21 | 4.2 Capture: 1040 wide with Scroll, Photo/Video, Show keys, Draw, Save to Slate; ours 512 with Area/Window/Screen, Record, Read text | decision (brief M4-07) | control 4.2 |
| 22 | 2.7 path: the help panel is a lesson form, the picture has three fading-help cards and "Start step 3"; steps are two-line rows; extra Learn and Practice buttons; titles differ from the picture and M5-05 | FIX / decision | learn 2.7 |
| 23 | 2.2 recipe: values as chips with steppers in a 54 tall mono 13 command, flag rows with title and detail and hairlines, one facts row with icons and the buttons on the right; sidebar 232 wide, a glyph per recipe, no Toolbox row or permission button | FIX | learn 2.2 |
| 24 | 2.6 tool detail and rows: level dots, flags in two columns in the flag colour, "After this" as one sentence at the bottom, "Start here" / "N recipes" on the right, the drawback as the second line | FIX | learn 2.6 |
| 25 | Toolbox sidebar: extra Recipe cards and Practice sites rows, labels 13 primary (12 secondary), accent selection (neutral), footer wording | FIX | learn 2.1 |
| 26 | 2.3 cheat-sheet: six 155 px tiles with 1-6 numbers and titles at the bottom, no paging arrows, hairlines under the header and above the footer | FIX | learn 2.3 |
| 27 | 2.1 Learn: level legend, placeholder and "Plain words work", empty dots too strong, bottom note; progress data filed | FIX / filed #24 | learn 2.1 |
| 28 | 7.3 pairing: phones grouped under Bluetooth and Wi-Fi, 48 tall cards, corner 10, a real Pair button each, no "Phones" heading or "Look again"; the code card is one 68 px row under the lists (code Geist 20, "They match") | FIX | phone-start 7.3 |
| 29 | 7.2 Arrivals: the inline "Do it every time" card, buttons on each row, 18 px Phone/Stick pills with filled dots, header wording with a shield; the new-file notice is Plasma's, the picture draws its own card | FIX / decision | phone-start 7.2 |
| 30 | 7.1 Phone: the dim dulls the picture (use a text shadow or a dim on the clock area only), clock 22, "Near" | FIX | phone-start 7.1 |
| 31 | 6.1 start menu: fixed in round 6 except the icons, which are still 20 where 6.1 has 18 | FIX (small) | phone-start 6.1 |
| 32 | 2.4 voice strip: it ends with "Listening" where 2.4 shows the audio source ("Tanzir's phone" with a chevron); 2.4 adds a live transcript bubble above ("Bangla" and the words so far); the stop button is `state.stop` `#F08C84`, 2.4's record button is `#FB5E33`, which no token holds | decision (a `state.record` token; transcript preview in scope?) | not audited in a report yet |

## The dock

What decides its size, found in round 6 from the installed Plasma 6.7:

- The task manager declares `CanFillArea`, so the panel gives it the full thickness, and in
  `LayoutMetrics.js` an icons-only task is `tasks.height + (left + right margins) x iconSpacing` wide. With
  `iconSpacing: 0` the pitch is exactly the dock's height. A 64 high dock gives a 64 pitch; 1.1 needs 54.
- `Panel.qml` pads other widgets by `min(thick margins + smallSpacing, (thickness - 22) / 2)` from the
  `thick` prefix of `widgets/panel-background`, which our SVG does not have. That padding does not reach the
  task manager.
- Separators between app groups are not something the task manager draws.

So the stock task manager cannot match 1.1 exactly. An exact match would need our own dock widget built on
`org.kde.taskmanager` (`TasksModel`). The owner chose to keep Plasma's task manager with smaller tiles
(20 December): the 48 px picture in `desk/icons/build.py` holds a 44 tile (`DOCK_TILE`), and `DOCK` in
`desk/themes/build.py` sets 58 high with 5 above and below the slot.

| | Dock end to first tile | Between tiles | Dock top to tile | Height |
|---|---|---|---|---|
| 1.1 | 10 | 10 | 8 | 64 |
| Before round 6 | 11 | 12 | 4 | 60 |
| Now | 12 | 14 | 7 | 58 |

Measured on row 850 of the 1440 x 900 pictures. Plasma adds 5 px at each end of the panel. A taller dock widens
the gaps by the same amount, so 58 is the balance point.

## Not looked at yet: the next round

- Slate, SayDraft and Ingle (2.4, 2.5): add their packages (built in `tigershell-packages:all`) to the test
  image and open them in `desk-shots.sh`. The voice strip is captured (`speak`) but not yet audited.
- The paired Phone (7.1) and Arrivals with real rows (7.2): the container has no phone. A small stand-in for
  `State("phone")` and `State("arrivals")` would show those states.
- Hover, focus and keyboard states: dock names on hover (rule 6), focus rings, chosen rows.
- Menus from the bar: app menus (rows 26, corner 10, 5 padding, shadow), the tiger menu, right-click menus.
- Notices (340 wide, corner 14) and dialogs, in each theme.
- Plasma popups at 1280 x 720 and 150% text (only the desk windows were checked at those).
- Inactive and maximised windows, window button hover.
- GTK and Electron apps (Firefox, VS Code) and Kate in each theme.
- The lock screen with its password field shown (press a key in `kscreenlocker_greet --testing`).
- Konsole tabs, scrollbar and selection; Dolphin's icon view, hover and selection.
- Welcome, Stick setup, Loadouts and Practice have no picture: `phone-start.md` has a first pass against
  the rules.
- Exact numbers from Figma: the pictures are exports, and measurements came from them. With a signed-in
  browser, Figma's inspect panel gives exact paddings, sizes and colours.
