# Parity with the pictures

Every desk screen is compared with its picture in `handover/design/desk/` (the frames of the Figma file, at
1440 by 900). This file is the map for whoever refines the interface next: how to take our pictures, which
picture each one is held against, what has been fixed and why, what is still different, and what nobody has
looked at yet. The measured, line-by-line reports are in `tests/parity/`; how they were made is in
`tests/parity/README.md`.

Start here: read "Still different" below, then the report for the area you take. Retake the pictures before
trusting any line number.

## Taking the pictures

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

# The start menu, booted from a small CD in QEMU. tiger-qa:grub is tiger-qa:vm plus grub-pc-bin,
# grub-common, xorriso and mtools.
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
| The pictures did not cover half the screens | | Window states (Find, tool, path, recipe, pairing, launcher query, voice strip), X-ray open, arranged windows, login, lock, start menu, four themes; Toolbox and Phone reset between themes; commands with inline colours skipped by the contrast check | `tests/desk-shots.sh`, `tests/theme-windows.py`, `tests/start-menu-shot.sh` |

Owner decisions this round (in `handover/01-DECISIONS.md` and #25): the paired Phone window gets four tabs,
Photos, Files, Messages and Notices, with transfers and a drop zone; Arrivals becomes a tab there; no QR code
on the pairing page until the phone app and the desk agree what it holds. M9-03 may ship with #24 to #27
open.

## Still different, in the order a person notices

FIX means the report gives the exact change. Decision means the picture and a brief disagree, or the work is
larger than a fix; ask the owner before building. The report column names the file in `tests/parity/`.

### Theme changes (every theme but the first)

| # | Difference | Verdict | Report |
|---|---|---|---|
| 1 | Check that round 6's terminal and icon fixes hold in all four themes, including Kate and Firefox | verify | desk 5.x |
| 2 | Control centre: inactive tile icons, Lock and Sleep white instead of grey; the stick icon should be state.ok green. Kirigami icon `color` was ignored under software rendering; `FollowsColorScheme` may have fixed it | verify, then FIX | control 4.3 |
| 3 | Capture bar turns white in Padma; its fills are bluish where 4.2 is near-black neutral | FIX | control 4.2 |
| 4 | Island dot is accent.base; 4.1 uses accent.live | FIX | control 4.1 |

### Desk chrome

| # | Difference | Verdict | Report |
|---|---|---|---|
| 5 | Dock: ours 666 x 60 with 48 tiles at a 60 pitch, 4 above the tiles; 1.1 is 625 x 64, tiles 44 at a 54 pitch, 8 above, two 1 px group separators. See "The dock" below: needs our own dock widget | decision | desk 1.1 |
| 6 | Each window has a 4 px `surface.window` edge on its sides and bottom (the price of round bottom corners under Aurorae). It shows as a ring where the app's own colour differs: terminal, Files sidebar | decision: square bottoms, or keep | desk 1.1 #23 |
| 7 | X-ray chip 34 tall and 12% ink; 1.2 has 24 tall, 7% | FIX | desk 1.2 |
| 8 | Island goes off-centre with long menus (Kate) and its clip dot falls outside the pill | FIX | desk 1.4 #7 |
| 9 | Bar clock 13.3 regular; 1.1 has 12 medium, 15 from the right edge | FIX | desk 1.1 #18 |
| 10 | Cheat-sheet handle is an accent bar on the screen edge; 1.1 has a grey 72 x 3 bar 4 above it | FIX | desk 1.1 #48 |
| 11 | No app name in the bar while our own windows are in front; 1.3 shows "Desk" | FIX | desk 1.3 #1 |
| 12 | `desk xray` did not open the X-ray panel inside the session grab | investigate | desk 1.2 |
| 13 | Launcher: search glyph 16 (14), recipe results should use the Toolbox tile, the preview's facts line needs its icons and "Only looks" in state.ok; "Also" grouping | FIX / decision | desk 1.3 |
| 14 | Window titles in one colour ("desk — Konsole"); Files' column header and places sections | filed #27 | desk 1.1 |

### Popups

| # | Difference | Verdict | Report |
|---|---|---|---|
| 15 | No shadow under popups (4.1 and 4.3 show 0 14 36); popup corners 10 where the pictures measure about 14 | FIX | control 4.1, 4.3 |
| 16 | Clipboard: content 11 px low (Plasma's padding ignored), rows 20 in from the edge (10), times too faint, command clips mono 13 (12), "Copied" 12 (11), the island turns grey while open, a 1 px line along the top edge. Header pill against 4.1's tabs: decision | FIX / decision | control 4.1 |
| 17 | Control centre: Plasma's slider with handle instead of a 6 px bar without one; looser spacing (rows 6 apart, 10 in 4.3), link buttons push card headers down, bottom row 54 (43), subtitle colours | FIX | control 4.3 |
| 18 | Connections: corner 10 (14), title 4 px low, 29 px under the footer (17), wording of states | FIX | control 4.4 |

### Windows

| # | Difference | Verdict | Report |
|---|---|---|---|
| 19 | 2.6: the picture's own query finds nothing. The search contract needs every word, and "my" matches no tool. Change the rule in `02-CONTRACTS.md` (drop stop words) on the site and the desk together | FIX (contract) | learn 2.6 |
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
| 31 | 6.1 start menu: icons 9 px above row centre and 2 px large, chosen row `#26292E`, titles 13, countdown in the description grey and 6 px lower | FIX | phone-start 6.1 |

## The dock

What decides its size, found in round 6 from the installed Plasma 6.7:

- The task manager declares `CanFillArea`, so the panel gives it the full thickness, and in
  `LayoutMetrics.js` an icons-only task is `tasks.height + (left + right margins) x iconSpacing` wide. With
  `iconSpacing: 0` the pitch is exactly the dock's height. A 64 high dock gives a 64 pitch; 1.1 needs 54.
- `Panel.qml` pads other widgets by `min(thick margins + smallSpacing, (thickness - 22) / 2)` from the
  `thick` prefix of `widgets/panel-background`, which our SVG does not have. That padding does not reach the
  task manager.
- Separators between app groups are not something the task manager draws.

So the stock task manager cannot match 1.1. The way to match it is our own dock widget beside the others in
`desk/plasma/plasmoids/`, built on `org.kde.taskmanager` (`TasksModel` for launchers and windows): 44 tiles,
10 apart, 8 above, a 4 px dot 5 below the tile, two separators, the name on hover. Ask the owner: it
replaces `org.kde.plasma.icontasks` in `plasma/layout/` and the tasks SVG in `themes/build.py`.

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
