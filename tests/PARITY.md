# Parity with the pictures

**From M10 on, `handover/refine/` takes over.** It has 529 newer pictures, the list of what is left, and `handover/refine/COMPARE.md` on how to compare. This page keeps the capture commands, the earlier measurements and the current review by issue. Where a row here and a newer picture disagree, the newer picture wins. The rows marked "decision" were decided on 20 December: see "Decided for the refinement" in `handover/01-DECISIONS.md`.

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

## Large text and the last look

On 21 December the matrix ran all 19 window states in Monsoon, Padma, Jonaki and Neel at 1280 × 720, 1440 × 900 and 1920 × 1080. Each screen ran at 100% and 150% text. The first pass found a faint disabled message on the light recipe page. With the secondary text colour, the 456 captures had no text, contrast or window-size findings.

Visual review caught a whole row disappearing after a lesson replaced the inline tool details. The row now moves into a separate fixed foot with its own coordinates. The harness checks the bounds of the Back to the tool button. The follow-up ran the three affected Toolbox views at all six screen and text combinations in the four themes. Separate tests cover the 28 px title, 20 px icon, 502 px popup and scrolling above the answers to a long question. The comparison for R20.1 shows a live 150% Toolbox against the sizing table.

The R27.1 capture also flagged the dimmed Review again button behind the question. The modal intentionally covers the inactive owner. The active question and its answers were legible. No real monitor or hardware compositor was used.

## Still different, in the order a person notices

The 21 December review covered the 517 desktop pictures in `state.py look`. The gallery also loads the separate Android track. [The refinement list](../handover/refine/PROGRESS.md) has the current status of each part, including missing comparisons. A skipped picture still describes a difference. The older round 6 measurements above explain the starting point.

### Where to look first

Start at 1280 × 720 with text at 150%, open Toolbox and use Menu to switch between Learn and Find a tool.
Choose a recovery tool and scroll its description while watching the buttons at the bottom.
Switch to Padma and check that the waiting message on a recipe is readable.
Open Phone and check Arrivals beside the four browsing tabs, especially what you can do with a message.
Before relying on the stick, try the full start, save, eject and recovery sequence on the three machines in M9-08.

### Review by issue

| Issue | Verified work | What still differs or needs a check |
|---|---|---|
| [#24](https://github.com/tanzir71/tiger-shell/issues/24) | M10-10 and M10-11 added saved progress, use counts, the level key and the next step. | The newer R7.1 and R7.2 keep Recipes and Practice sites in the sidebar. The older two-row sidebar was superseded. |
| [#25](https://github.com/tanzir71/tiger-shell/issues/25) | M12-01 to M12-03 added five phone tabs, the permission page, pairing and arrival rules. | Photos, transfers and Bluetooth-only browsing still need handsets. Messages and notices are read-only. A phone screen share is still a later idea. |
| [#26](https://github.com/tanzir71/tiger-shell/issues/26) | M10-04, M11-01, M11-03 and M11-04 cover grouped X-ray commands, the sheet header, prefix hints and the launcher preview. | Some search results, examples and associated actions remain absent. See R6 and R9. |
| [#27](https://github.com/tanzir71/tiger-shell/issues/27) | M11-05 and M11-06 kept the native frame and improved Files and Terminal. M12-06 added Bluetooth pairing. | Aurorae has one title colour. Native column headings, places, thumbnails, browser menus and file dialogs still differ. See R18 and R26. |
| [#28](https://github.com/tanzir71/tiger-shell/issues/28) | M11-09, M11-11 and M12-06 cover clipboard placement, popup sizes and connection details. | Software rendering changes shadows. The extra Bluetooth action remains. The seven-adapter control centre and simultaneous notice in R20.3 need a matching session. |
| [#29](https://github.com/tanzir71/tiger-shell/issues/29) | M10-08 to M10-14 added filters, grouped tools, progress, recipe details and narrow layouts. | R7 and R24 show different starter choices, questions, package states and follow-ups. The tool menu lacks Keep in dock. Only the reviewed local examples are available. |
| [#30](https://github.com/tanzir71/tiger-shell/issues/30) | M11-08 to M11-12 fixed the bar, island, dock and popups. The Watch badge reads a boolean without listening to private notices. | The low-battery label in R1.19 and some capture modes are unverified. A full theme change across external apps on hardware still needs review. |
| [#31](https://github.com/tanzir71/tiger-shell/issues/31) | The [owner decisions](../handover/01-DECISIONS.md) keep round edges, one title colour, the native task manager, a small capture bar and a source picker for speech. | R13.15 shows a live phone microphone. The current handoff receives a completed recording. KWin recording with the software renderer did not produce a verified WebM. |
| [#33](https://github.com/tanzir71/tiger-shell/issues/33) | F47 and M12-13 isolate DVWA's PHP in the web server's private network. Both sites have private temporary storage. See [the systemd run](SECURITY.md#9-private-practice-workers-m12-13-33). | The test used a disposable Kali container and simulated approval. |
| [#34](https://github.com/tanzir71/tiger-shell/issues/34) | F24, F44 and F48 cover the prompt, clipboard and notice answers. Only KWin reports focus. See [session access](SECURITY.md#1-who-can-call-the-service-and-type-put-and-set). | Session bus names identify current owners. Programs sharing the account can still call the service and read window titles. |
| [#35](https://github.com/tanzir71/tiger-shell/issues/35) | M10-16 installed separate actions. The Watch helper reused one approval for four simulated requests. | KDE 6.7.4 supplies a lock icon and its own failure message. In the read-only QuickAuthDialog preview, toggling Caps Lock on the virtual keyboard produced identical images. No amber warning appeared. A signed-in Polkit session and a real 30-minute Watch check remain unverified. |

### Startup and hardware

The GRUB menus were exercised under BIOS and UEFI. Plymouth's skip key is Ctrl+D, since Escape switches to details. An early physical pull may leave the final message unreadable. R17.18 remains open. The VM exercises for encrypted copies, restore and the last write used disposable drives. Sign-in and lock checks used the native test modes. See [hardware and performance checks](SECURITY.md) before drawing conclusions about a release stick.

## The dock

What decides its size, found in round 6 from the installed Plasma 6.7:

- The task manager declares `CanFillArea`, so the panel gives it the full thickness, and in
  `LayoutMetrics.js` an icons-only task is `tasks.height + (left + right margins) x iconSpacing` wide. With
  `iconSpacing: 0` the pitch is exactly the dock's height. A 64 high dock gives a 64 pitch; 1.1 needs 54.
- `Panel.qml` pads other widgets by `min(thick margins + smallSpacing, (thickness - 22) / 2)` from the
  `thick` prefix of `widgets/panel-background`, which our SVG does not have. That padding does not reach the
  task manager.
- Separators between app groups are not something the task manager draws.

M11-10 retains Plasma’s task manager and adds a passive widget for labels and indicators. The owner chose to keep Plasma's task manager with smaller tiles
(20 December): the 48 px picture in `desk/icons/build.py` holds a 44 tile (`DOCK_TILE`), and `DOCK` in
`desk/themes/build.py` sets 58 high with 5 above and below the slot.

| | Dock end to first tile | Between tiles | Dock top to tile | Height |
|---|---|---|---|---|
| 1.1 | 10 | 10 | 8 | 64 |
| Before round 6 | 11 | 12 | 4 | 60 |
| Now | 12 | 14 | 7 | 58 |

Measured on row 850 of the 1440 x 900 pictures. Plasma adds 5 px at each end of the panel. A taller dock widens
the gaps by the same amount, so 58 is the balance point.
