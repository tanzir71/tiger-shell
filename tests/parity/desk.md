# desk

> Measured on 20 December 2026 from the pictures named in each heading, taken before the fixes listed
> under "Fixed in round 6" in `tests/PARITY.md`. `tiger-plasma\` is the output of a `PLASMA_SHOTS` run,
> `tiger-themes\` of a `THEME_SHOTS` run and `tiger-start\` of `tests/start-menu-shot.sh`. Line numbers
> are from that day; search for the quoted code if they have moved.

Method: Pillow crops at 2–10x and pixel sampling (the helper scripts and crops were not kept). All coordinates are screen px at 1440 x 900. Repo paths are relative to `tiger-shell\`. In 1.1 the right-hand window is Slate, not Files, so our Dolphin window is checked against the Files window in `1.2-x-ray.jpg`. That window has exactly the same rectangle, 432–1391 x 404–799. Content from test data is not flagged. That covers workspace name, clip count, clock time, cwd, file rows, and the missing Wi-Fi, Bluetooth and battery in the container.

Two causes behind many rows:
- **Bar is 36 high, not 34.** Everything placed under it sits 2 px low: the island (+1), the launcher (+2), the X-ray panel (+2) and the tiled windows (+2).
- **Window frames have a 4 px `surface.window` strip** on the left, right and bottom (`EDGE = 4`). The app content stops 4 px short of the frame edge.

## 1.1 Desk (design theme: monsoon, compared with: tiger-plasma\1440x900-monsoon-desk.png; Files window vs 1.2-x-ray.jpg)

| # | Region | Design (measured) | Ours (measured) | Verdict | Fix (file:line, value) |
|---|---|---|---|---|---|
| 1 | Bar height | 34: bar y 0–33, wallpaper from y 34 | 36: bar y 0–35, wallpaper from y 36. Every theme, every shot | FIX | `desk/plasma/layout/org.kde.plasma.desktop-layout.js:22` asks for 34 but 36 is drawn. Likely causes: the 1 px top and bottom margin hints of the bar frame (`desk/themes/build.py:145` `margins = {"": 1, …}` → try `0`), or `bar.floatingApplets = true` (layout.js:26). Fix whichever one makes the drawn bar 34 |
| 2 | Bar fill | surface.bar over the wallpaper, #2d363f at x 300, no blur | #2c343d at x 300, no blur | match | – |
| 3 | Bar bottom edge | no hairline | no hairline | match | – |
| 4 | Tiger mark | 16 px pixel art at x 15–28, y 10–22. Crisp and solid: orange #e3a048, white face, dark outline | x 16–29, y 12–23. Every pixel is 75% opaque (PNG alpha 0xbf) and each row is smeared over two. Looks dull brown on Monsoon (#ad7d3c / #785a31) and washed out on Padma | FIX | `desk/icons/build.py:60-67` brand(): `docs/assets/brand/tiger-shell.svg` has `transform="translate(0 .5)"`, so a 16 x 16 render splits every row. Call `painter.translate(0, -0.5)` before `renderer.render`, or drop the offset, then rebuild `tiger-shell.png` in both icon themes |
| 5 | App name weight | "Terminal" / "Files": Geist 13 **Medium**. "Files" is 24 px wide, ink 71 | "Files": Geist 13 **DemiBold**, 27 px wide, ink 104 | FIX | `desk/plasma/plasmoids/stick/contents/ui/main.qml:120` `Font.DemiBold` → `Font.Medium` |
| 6 | App name x | text starts at x 50–51, 22 px after the tiger | x 46, 17 px after the tiger | FIX | stick main.qml:108 `Layout.preferredWidth: 36` → `41`, or add `Layout.leftMargin: 5` on the label at main.qml:111 |
| 7 | App menu spacing | 23 px from one word to the next (8 pad + 4 apart + 8 pad): Files 51–75, File 98, Edit 138, View 180, Go 226 | 18–20 px: Files 46–73, File 92, Edit 130, View 168, Go 215 | FIX | `org.kde.plasma.appmenu` takes its button padding from the desktop theme, which has no button frame of its own. Add a `widgets/button.svg` (toolbutton prefixes, side margin hint 8) in `build.py` `plasma()` (line 133+), with 4 px between items |
| 8 | App menu words | Terminal: Shell Edit View Recipes Window Help. Files: File Edit View Go Window Help | Dolphin's own: File Edit View Go Tools Settings Help Search | decision needed | Those are the apps' real menus. Matching the picture needs per-app ui.rc overrides |
| 9 | Island geometry | x 645–795 (150), y 5–28 (24), corner 12, centred at 720 | x 646–801, y 6–29 (1 low, from #1), centre 723.5 | match | In this shot only. See 1.4 #8 |
| 10 | Island words | name Geist 12 Medium white. Count Geist Mono 11, neutral #909194 | name ok. Count #9aa3ad, which is bluish | FIX | `desk/plasma/plasmoids/island/contents/ui/main.qml:210` `"#9aa3ad"` → `root.muted` (#8d8e92) |
| 11 | Island dot | ~7 px #94c9fb at x 778–784, 11 px from the right end | 6 px #8fc1f0 at x 786–791, 10 px from the end | match | (JPEG) |
| 12 | X-ray chip size | 64 x 24 at x 1063–1127, y 5–28, corner 6 | 73 x **34** at x 1168–1240, y 1–34. Fills the whole bar height | FIX | `desk/plasma/plasmoids/xray/contents/ui/main.qml:48-53`: the background stretches to the button. Give the Rectangle `height: Math.round(24 * desk.scale); anchors.verticalCenter: parent.verticalCenter; width: parent.width`, as island main.qml:188-193 does |
| 13 | X-ray chip fill (off) | ink at ≈7%: #2a3440 on #1a2430. Padma #e4e5e7 on #f1f2f4 | ink at 12%: #2d3540 on #121c27. Padma #d7d9da on #f2f4f4 | FIX | xray main.qml:52 `.12` → `.07`, hover `.18` → `.12` |
| 14 | X-ray label | Geist 12 Medium, "X-ray" 27 px wide. Scan glyph 10 px | Geist 13 Medium, 30 px wide. Glyph 11 px | FIX | xray main.qml:39 `13` → `12` |
| 15 | "Saved" stick chip | right of X-ray at x 1137–1192: green usb glyph and "Saved" in text.secondary 12 | none. The stick status is shown as text beside the tiger, and only on a live stick (stick main.qml:102-103) | decision needed | Not in M3-02's widget list. Pick one place for it |
| 16 | Tray icons | Wi-Fi 1208, Bluetooth 1241, battery 1268: thin line glyphs | only a Breeze "disconnected" icon with a red ✕ at 1254–1270 | not flagged | Container has no network, BT or battery |
| 17 | Control centre glyph | sidebar glyph 13 x 10 at x 1302–1314, y 12–21 | 18 x 16 at x 1290–1307, y 10–25. The icon is stretched to fill the button | FIX | `desk/plasma/plasmoids/control/contents/ui/main.qml:164-170`: as `contentItem` it fills the button. Use `contentItem: Item { K.Icon { anchors.centerIn: parent; width: 14; height: 14; … } }` |
| 18 | Clock | Geist **12 Medium**. "Sat 19 Dec  17:46" at x 1333–1425, cap y 12–20, 15 px from the right edge | Geist 10 pt = 13.3 px **Regular**, x 1320–1431, 9 px from the right edge | FIX | layout.js:56 `fontSize: 10` → `9`, `fontWeight: 400` → `500`. Add 6 px after the clock (panel right margin or a 6 px spacer) |
| 19 | Terminal window rect | x 88–751, y 124–507 | same | match | – |
| 20 | Title bar | 36 high (124–159), #151d28, top corners 12 | 36 high, #151e28, corners 12 | match | – |
| 21 | Title text | "Terminal" text.primary 13 Medium, then "Home lab" text.secondary, from x 102 | "desk — Konsole", one colour, from x 103 | decision needed | Aurorae draws one string in one colour. The app name comes after the place, with " — Konsole" |
| 22 | Window buttons | min 668–675, max 697–706 (9 x 9), close 728–735, y 137–146, ink #545c67 | 667–676, 697–706, 728–735, y 137–146, ink #566472 | match | – |
| 23 | Frame sides and bottom | terminal colour runs to the frame edge (x 88 #091016 → #0b1016). Bottom corners round 12 | 4 px strip of surface.window #10171f at x 88–91, 748–751 and y 504–507. Bottom curve 12 ok | FIX | `desk/themes/build.py:261` `EDGE = 4`. The strip is `decoration_svg` filling the side and bottom edges with `surface.window` (build.py:299, 309). Either `EDGE = 0` (square bottom corners) or paint the edge in the content colour. Trade-off: decision on the bottom corners |
| 24 | Terminal body | #0b1016 (surface.terminal) | #0b1016 | match | – |
| 25 | Terminal inset | first character cell at x 106 (18 from the frame), first line cap top y 180 (20 below the body) | x ≈ 113, 25 from the frame (EDGE 4 + margin 18 + bearing). Cap top y 183 | FIX | build.py:218 `TerminalMargin: 18` → `14` while EDGE is 4 (keep 18 if EDGE becomes 0) |
| 26 | Cursor | solid block 7 x 16 in accent.base #89bef4 (x 114–121, y 440–455) | hollow white box 7 x 23. Window unfocused, so hollow is right. Colour is the foreground. 23 tall because of LineSpacing 7 | FIX | build.py:217-225: add a profile group `"Cursor Options": {"UseCustomCursorColor": "true", "CustomCursorColor": c["accent.base"]}`. Cursor height comes with LineSpacing 7: decision needed |
| 27 | Prompt | "~" in text.tertiary, then the command | "/src/desk" in tertiary grey (container cwd) | match | – |
| 28 | Terminal content (recipe card, scan rows) | shown | empty terminal | not flagged | content |
| 29 | Window shadow | Monsoon: below #2e3641 → #4e5661, y +24. Padma at mid-height, 4 px left: wallpaper darkened ~19% (#8c9093 vs #aeb6b8). Faint shadow above (#ebecee) | Monsoon close: #34404c → #5b656f. Padma: sides ~4% (#a7abac), top none (#ffffff), 1 px below #8ba1ac vs design #637581 | FIX | build.py:279: sides and top too weak on light wallpaper. Raise the side and top stop at offset 0 (e.g. `.34` → `.45`), and give the top the `0 2 6 at 18%` part from 03-DESIGN |
| 30 | Files window rect | x 432–1391, y 404–799 | same | match | – |
| 31 | Files title | "Home lab" primary + "6 items" secondary | "Home — Dolphin" | decision needed | same as #21 |
| 32 | Files left edge | sidebar #151d28 runs to the frame edge | 4 px #10171f strip (x 432–435) before the sidebar #151e28 | FIX | same as #23 |
| 33 | Outlines in Files | none: sidebar and view separated by fill only | 1 px #404952 line under the title over the places panel (y 440), and between places and view (x 632) | FIX | Rule 1. `desk/plasma/config/defaults.sh` (after line 45): `kwriteconfig6 --file breezerc --group Style --key SidePanelDrawFrame false` and `DockWidgetDrawFrame false` |
| 34 | Places width | sidebar 432 → ~630, view from ~635 | 436–631 (196) + 1 px line | match | – |
| 35 | Places icons | 12–13 px line glyphs at x 451 | 17–18 px glyphs (22 px icon size) at x 442 | FIX | defaults.sh: `kwriteconfig6 --file "$config/dolphinrc" --group PlacesPanel --key IconSize 16` |
| 36 | Places text | x 474, Geist 13, rows 30 apart, first row y 463 | x 467, 13, rows 30 apart | FIX (partial) | Follows from #35. Dolphin's row padding can't be set, so a few px stay |
| 37 | Places selection | neutral surface.hover #262f38, 28 tall, x 442–617 (10 in from each side), corner ~6 | accent.soft-tinted #253442, 27 tall, x 438–629 (2 px from the line) | decision needed | Apps share one Selection colour (`build.py:75` accent.soft). The picture uses neutral for places and accent.soft for the file list |
| 38 | Places section headings and devices bar | none in the picture | Places / Remote / Recent / Devices, plus a storage bar | filed | #24–27 |
| 39 | Column header row and gutter | none | Name / Type / Size / Modified header, plus a 20 px empty gutter | filed | #24–27 |
| 40 | File rows | 32 apart, 13 px glyphs. Selected row: accent.soft #243443 fill, corner ~8, inset 10, no outline | ~21 tall. The current item is a 1 px rounded **outline** (#404952) with no fill | decision needed | Outline breaks rule 1 (Breeze focus frame). Row height: `dolphinrc [DetailsMode] IconSize=22` gives ~30 px rows |
| 41 | Files colours | sidebar #151d28, view #10171f | #151e28, #10171f | match | – |
| 42 | Dock size | 625 x 64 at x 407–1032, y 820–883. Tiles 44, 54 apart (gap 10), 8 px top padding | 674 x 60 at x 383–1056, y 830–889. Tiles 48, 60 apart (gap 12), 4 px top padding | decision needed | `build.py:168-170` notes Kirigami rounds to 48. Known compromise, but the dock is 49 px wider |
| 43 | Dock separators | 1 px line.strong (~#3a434e), ~28 tall, at x≈579 (after Terminal) and x≈806 (after Watch). Groups 20 apart | none | decision needed | layout.js:66-74. One icontasks can't hold separators. Three icontasks with `org.kde.plasma.marginsseparator` would repeat running apps |
| 44 | Dock from bottom | dock bottom at 883: 16 px (03-DESIGN table says 10) | 10 | decision needed | The picture and the table disagree |
| 45 | Dock tiles and order | Files, Browser, Terminal, Toolbox, Wireshark, Burp, Watch, Ingle, Slate, Vault, Phone | same | match | – |
| 46 | Running dots | 4 px text.primary (#d6e0ea), 5 px under the tile | 4 px (#eef3f8 focused, text.secondary others), 3 px under the tile | match | – |
| 47 | Dock fill and corner | surface.bar (#0e1520), corner 18 | #0f161f, corner 18 | match | – |
| 48 | Cheat-sheet handle | 72 x 3 at y 893–895 (4 px above the bottom edge), neutral text.tertiary #8c99a1 | 72 x 3 at y 897–899 (on the edge), **accent** #8fc1f0 | FIX | `desk/ui/Cheats.qml:44` `Kit.Theme.accentBase` → `Kit.Theme.textTertiary`. Add `LayerShell.Window.margins.bottom: 4` (after line 48). Ends round (radius 1.5) |
| 49 | Wallpaper | monsoon.jpg | same picture (7 sample points within 2/255) | match | – |
| 50 | Watch popup over the dock | Watch, 1 to decide, 3 rows | none | left out (table) | 3.1/3.2 Watch, M7-06 |
| 51 | Slate window (right) | Home lab · Slate | Dolphin in this grab | not flagged | another app |

## 1.2 X-ray (design theme: monsoon, compared with: tiger-plasma\1440x900-monsoon-xray-open.png and tiger-themes\1440x900-100-monsoon-xray.png)

| # | Region | Design (measured) | Ours (measured) | Verdict | Fix (file:line, value) |
|---|---|---|---|---|---|
| 1 | Panel open in session | panel at x 88–607, y 38–380, under the app menus. Chip on | **No panel.** Chip still off (#2d3540, same as the desk shot). Diff against the desk shot only covers the clock and Dolphin's Modified column | FIX | The chip press never turned X-ray on, or the grab came before `refresh()`. Check `xray/contents/ui/main.qml:69-76` (Set → refresh) and `desk/ui/Xray.qml:26-49` (shows only when `data.enabled`). Grab again |
| 2 | Chip, on | accent fill #8fc1f0 with dark accent.on words, 64 x 24 at x 1061–1125, y 5–28 | code uses accent + onAccent (correct) but draws 34 tall | FIX | same as 1.1 #12 |
| 3 | App "File" menu lit in the bar | "File" pill highlighted, panel below it | – | left out (table) | 1.2: commands sit in our panel, not in the app's menu |
| 4 | Panel position and size | 520 x 343 at x 88, 4 under the 34 bar | 520 x 345 at leftGap 88, gap 4 (Xray.qml:14-17). In session it would sit at y 40 because the bar is 36 | match | bar height, 1.1 #1 |
| 5 | Fill and corner | #141a26–#151c26, corner 10 | #141c26 (surface.menu), corner 10 | match | – |
| 6 | Outline | none | none | match | – |
| 7 | Rows | 28 tall. Title Geist 13 at x+15. Command Geist Mono 12, right-aligned, ending at x+502 | 28. Title x+15, command ends at x+504 | match | – |
| 8 | Selected row | accent fill, inset 5, corner 6. Title and command in accent.on, one colour | #8fc1f0 x 5–515, y 5–32, corner 6, accent.on | match | – |
| 9 | Command colours on other rows | command / flag / value colours | `Kit.Theme.command()` | match | – |
| 10 | Group hairlines | hairline + ~9 px space after "Open in Terminal" and after "Send to phone" | none. Rows run on without a break, only the footer hairline | FIX | `desk/registry/xray/*.yaml`: mark the first row of a group (e.g. `group: true`). In `desk/ui/Xray.qml:98-138` draw a 1 px `lineHairline` with 4 px margins above it, like stick main.qml:125-133 |
| 11 | Files rows | New folder, Open in Terminal · Check fingerprint, Compress, Send to phone · Rename, Move to Bin | dolphin.yaml: New folder, Open in Terminal, Check fingerprint, Show hidden files, File type, Properties, Folder size, Free space, Copy a file, Rename, Open a folder | FIX | `desk/registry/xray/dolphin.yaml`: add Compress (`zip`), Send to phone (`phone send`), Move to Bin (`gio trash`) |
| 12 | Greyed row "Strip hidden details" | dimmed row with a note | absent | match | Correctly absent: no disabled versions of later ideas |
| 13 | Check fingerprint explanation | "Reads the file and prints a short code that is unique to it. If the code matches the one on the maker's site, the download is genuine. Nothing on the stick changes." | "Compare this code with the SHA256 from the publisher." | FIX | `desk/registry/xray/dolphin.yaml:3` explain → the picture's words (M4-04 uses the same wording) |
| 14 | Placeholders | filled with router-update.bin | `{file}` → FILE when unknown | match | M4-04: no guess for the file |
| 15 | Footer | hairline at y+259 (inset 16), Geist 12 text.secondary. "Only reads" in state.ok with a 14 px shield. "Copy" and "Put in Terminal" accent links on the right | hairline y+270 (inset 14). Same parts. Hairline to text 11 (design 14), text to actions 21 (design 17) | match | (±3 px, one-line explanation) |
| 16 | Panel height | 343 | 345 (`260 + footer + 24`) | match | – |

## 1.3 Launcher (design theme: monsoon, compared with: tiger-plasma\1440x900-monsoon-launcher.png and tiger-themes\1440x900-100-monsoon-launcher-query.png)

| # | Region | Design (measured) | Ours (measured) | Verdict | Fix (file:line, value) |
|---|---|---|---|---|---|
| 1 | Bar name while the launcher is open | "Desk" (13 Medium) + File Edit View Go Window Help | tiger only, no name and no menus. The launcher is a layer-shell surface, not a task | FIX (name) / decision needed (menus) | `stick/contents/ui/main.qml:44-51`: when there is no active task, or it is our UI, return "Desk" |
| 2 | Panel rect | x 280–1159, y 150–669 (880 x 520) | x 280–1159, y 152–671 | FIX | 2 px low from bar height (1.1 #1). Launcher.qml:16 itself is right |
| 3 | Fill | #141b25 / #141c27 | #141c26 | match | – |
| 4 | Header and hairlines | header 56, hairline at y 206. Footer hairline y 635 | header 56, hairline y 208. Footer hairline y 636 | match | (bar offset) |
| 5 | Search glyph | 14 x 14 at x 300–313, text.secondary | 16 x 16 at x 300–315 | FIX | `desk/ui/Launcher.qml:112` `edge: 20` → `18` |
| 6 | Query text | Geist 15 Medium text.primary from x 329 | Geist 15 Medium from x 329 | match | – |
| 7 | Caret | 2 px accent | 2 px accent. When empty it sits over the "F" of the placeholder | match | – |
| 8 | Esc key cap | 30 x 20 at x 1112–1141, Geist Mono 11 text.secondary on ~9% ink, corner 4 | 32 x 21 at x 1110–1142 | match | – |
| 9 | Typed "who is on my network" | (picture types "what is on my network"): Best match, Tools, Also, and a preview | **"No matches. Try a shorter phrase."** | FIXED in round 6 | The real cause, found later in round 6: the bus hands QML a list as a sequence, and `Launcher.qml` dropped any reply where `Array.isArray` was false, so every search showed "No matches" on the real desk too. `Launcher.qml` now copies it with `Array.from`. The harness types the picture's words. First guess, kept for the record: `desk/tigershell/find.py:17` STOP lacks "who", and line 221 needs every remaining word, so "who" removes everything. Add `who` (and `are`, `there`) to STOP. Add `- {say: who is on my network, to: "recipe:map-my-network", fallback: "control:wifi"}` to `desk/registry/intents.yaml` |
| 10 | Best match for the picture's phrase | "Map my network · Lists every device, changes nothing · Recipe". Preview `nmap -sn 192.168.1.0/24` | map-my-network is `mine_only: true` (`desk/registry/recipes/map-my-network.yaml:15`) with `ip route show dev {interface}`. The launcher asks with mine=False, so the best match falls back to the Wi-Fi setting | decision needed | Recipe content and the mine-only rule against the picture |
| 11 | Result tile (code, not in grab) | Recipe shows the coloured Toolbox app tile (28). Tools and others show a glyph on a 26 raised tile | Row.qml:45-58: glyph `cards-three` on a 26 raised tile for recipes too | FIX | Recipes: use the `tiger-toolbox` app icon (find.py:143 icon) |
| 12 | Group headings (code) | "Best match", "Tools", "Also" | "Best match", then kind + "s" ("Recipes", "Settings", "Cheat-sheets", "Sheets") | decision needed | `desk/ui/Launcher.qml:160`. The picture folds the lesser kinds under "Also" |
| 13 | Preview facts line (code) | shield + "Only looks" in state.ok, clock + "About 3 s", lock + "No admin" in text.secondary | one text line joined by 4 spaces, no glyphs, all secondary (Launcher.qml:231-237) | FIX | Make it a RowLayout of Kit.Icon + Words: shield-check / clock / lock-simple, "Only looks" in `stateOk` |
| 14 | Preview buttons | "Run" (primary) + "Open recipe" | recipes give only "Open recipe" (find.py:67-68) | decision needed | M4-02: "A command is never run from here". The picture shows Run |
| 15 | Footer | prefix hints `>` `?` `=` `$` `@` | "Arrows choose a result. Tab moves through actions. You press Enter in Terminal." | filed | #24–27 |

## 1.4 Tiled (design theme: jonaki-like green, compared with: tiger-plasma\1440x900-monsoon-arranged.png; geometry and frames only)

| # | Region | Design (measured) | Ours (measured) | Verdict | Fix (file:line, value) |
|---|---|---|---|---|---|
| 1 | Column widths | 4 windows. Left x 10–715 (706), right x 726–1429 (704) | 3 windows. Left x 10–714 (705), right x 725–1429 (705) | match | – |
| 2 | Outer margins | left, right and bottom 10 (windows end at y 889). Top 44 = bar 34 + 10 | left, right, bottom 10. Top **46** = bar 36 + 10 | FIX | bar height (1.1 #1). `desk/plasma/kwin/arrange/contents/code/main.js:3` gap 10 is right |
| 3 | Gaps between windows | 10 | 10 (x 715–724, y 463–472) | match | – |
| 4 | Stack split | left 500 / 336, right 296 / 540 (uneven, 4 windows) | three windows: left full height, right 417 / 417 | match (brief) / decision needed (4 windows) | M4-06 says four make an even grid. The picture's four are uneven |
| 5 | Dock while tiled | hidden, windows reach y 889 | hidden (dodgewindows) | match | – |
| 6 | Window frames | title bars 36, corners 12, no strip, no lines | same title bars, plus the 4 px surface.window strip on every window (e.g. Kate x 10–13, Konsole x 725–728), plus Dolphin's 1 px panel lines | FIX | 1.1 #23, #33 |
| 7 | Island | centred at 720 | Kate's 13 menus push it to x 747–885 (centre 816). It is also squeezed: the clip dot (x 887–891) sits outside the black pill | FIX | `island/contents/ui/main.qml:183-185` add `Layout.minimumWidth: implicitWidth`. Centring: two flexible spacers (layout.js:31-33) only centre when both sides are equal. Let the island fill the gap and place its pill at `(Screen.width - pill.width) / 2 - island.mapToGlobal(0,0).x`, or cap the app menu width |
| 8 | Island content | "Watching 2 · all quiet", yellow dot | workspace + clips | left out (table) | Watch 3.1/3.2 |
| 9 | Tiling chooser popup | "Tile everything", 4 layout thumbnails, keys "Super G" | none | decision needed | Not in M4-06, which has Meta+Enter and Plasma's edge drag only. The picture's key (Super G) also differs from the brief's Meta+Enter |
| 10 | "This computer", "Home lab map" windows | shown | – | not flagged | not ours |

## 5.2 Desk, Padma (design theme: padma, compared with: tiger-plasma\1440x900-padma-desk.png)

| # | Region | Design (measured) | Ours (measured) | Verdict | Fix (file:line, value) |
|---|---|---|---|---|---|
| 1 | Bar fill | #f9fafc | #f8fbfb | match | – |
| 2 | Bar words | name #0f1316, clock #080b10 (text.primary) | #101a21 | match | – |
| 3 | Bar glyphs (X-ray scan, control centre) | dark #101a21 line glyphs | drawn in #eef3f8 (the dark-theme ink) on the white bar: **invisible**. Same #eef3f8 in all four themes | FIX | `desk/plasma/tigershell/Desk.qml:26` `icon()` always resolves the dark set, because isMask does nothing under software rendering. Return the TigerShell-Light file when `K.Theme.textColor` is dark (e.g. `K.Theme.textColor.hslLightness < .5`) |
| 4 | Tiger | solid colours on white | washed out (75% alpha) | FIX | 1.1 #4 |
| 5 | X-ray chip fill | #e4e5e7 | #d7d9da (darker, and 34 tall) | FIX | 1.1 #12, #13 |
| 6 | Island | black pill. Dot **accent.live #5fd3ee** (measured #5dd4f2) | black pill. Dot accent.base **#0f6e86** (dark teal, barely visible on black) | FIX | island main.qml:214 `desk.accent` → accent.live. Add a `live` colour to Desk.qml (read `accentLive` from the desk's theme.json). Only Padma's live differs from its accent |
| 7 | Terminal body | surface.terminal #fcfdfd, dark text, teal command colours | **#0b1016 (Monsoon terminal)** | FIX | `desk/tigershell/theme.py:250-251`: "Open terminals" (`_terminals`, 143-171) only reaches shells in our runtime folder, and DefaultProfile only affects new windows. Also call `setProfile` over D-Bus on every running Konsole session (`org.kde.konsole-*` `/Sessions/N`) |
| 8 | Terminal frame | none | 4 px **white** (#ffffff) ring round the black body | FIX | 1.1 #23 |
| 9 | Terminal cursor | teal block (accent) | hollow foreground box | FIX | 1.1 #26 |
| 10 | Title bar | #f2f6f7, title text #0c1114, buttons #afb3b4 | #f3f6f7, active #101a21, buttons #9da6ac | match | – |
| 11 | Dolphin place icons | (not in picture) | glyphs #e4eff2 on #e0ecef: invisible. Dolphin still has the dark-theme icons | FIX | theme.py:246-248: running apps get the icon theme one switch late (Jonaki shows the Light set). Notify after the write is on disk, e.g. run `kwriteconfig6` without `--notify`, then send KIconLoader's `iconChanged` D-Bus signal (`/KIconLoader org.kde.KIconLoader.iconChanged int32 0`) |
| 12 | Window shadow | stronger: #8c9093 beside, #637581 below | #a7abac beside, #8ba1ac below, none on top | FIX | 1.1 #29 |
| 13 | Dock | light fill, dark dots #2b3033, no outline | light fill, dark dots #101a21 | match | – |
| 14 | Cheat-sheet handle | neutral grey #4e5f67 | accent teal #0f6e86 on the screen edge | FIX | 1.1 #48 |
| 15 | Watch popup | shown | – | left out (table) | – |

## 5.3 Desk, Jonaki (design theme: jonaki, compared with: tiger-plasma\1440x900-jonaki-desk.png)

| # | Region | Design (measured) | Ours (measured) | Verdict | Fix (file:line, value) |
|---|---|---|---|---|---|
| 1 | Bar fill | #060f0c | #060e0b | match | – |
| 2 | Bar words and glyphs | #f0fbf7 / text.primary #ebf3ee | #ebf3ee, glyphs #eef3f8 | match | – |
| 3 | Island dot | #e8f373 (accent #dde86a) | #dde86a | match | – |
| 4 | Terminal body | #070d0b (surface.terminal #060d0b) | **#0b1016** (Monsoon, visibly blue-grey) | FIX | 5.2 #7 |
| 5 | Terminal frame | none | 4 px #0a1411 ring round the #0b1016 body | FIX | 1.1 #23 |
| 6 | Cursor | yellow block (accent) | hollow foreground box | FIX | 1.1 #26 |
| 7 | Title bar | #0f1b17, buttons #515d59 | #0f1b17, #50625a | match | – |
| 8 | Dolphin place icons | (not in picture) | dark Light-set glyphs (#182220) on #0f1b17: invisible | FIX | 5.2 #11 |
| 9 | Cheat-sheet handle | grey #849992 | yellow #dde86a | FIX | 1.1 #48 |
| 10 | Wallpaper with fireflies | jonaki.jpg | same | match | – |

## 5.4 Desk, Neel (design theme: neel, compared with: tiger-plasma\1440x900-neel-desk.png)

| # | Region | Design (measured) | Ours (measured) | Verdict | Fix (file:line, value) |
|---|---|---|---|---|---|
| 1 | Bar fill | #0f1545 | #0e1545 | match | – |
| 2 | Island dot | #ffc86a | #ffc46b | match | – |
| 3 | Terminal body | #0a0e31 (surface.terminal #0a0e30) | **#0b1016** | FIX | 5.2 #7 |
| 4 | Terminal frame | none | 4 px #0e1440 ring | FIX | 1.1 #23 |
| 5 | Cursor | amber block | hollow foreground box | FIX | 1.1 #26 |
| 6 | Title bar | #141b4f, buttons #5d6498 | #141b4f, #5b6399 | match | – |
| 7 | Dolphin icons | – | visible (by luck: the lag left the dark set, which is right here) | match | 5.2 #11 |
| 8 | Cheat-sheet handle | light grey-blue #b1bded | amber #ffc46b | FIX | 1.1 #48 |
| 9 | Wallpaper | neel.jpg | same | match | – |

## Bar and dock across the four themes

| # | Part | Design (all 4) | Ours (all 4) | Verdict | Fix |
|---|---|---|---|---|---|
| 1 | Bar height | 34 | 36 | FIX | 1.1 #1 |
| 2 | Bar fill | surface.bar of each theme | matches in every theme | match | – |
| 3 | Tiger | solid | 75% alpha, smeared | FIX | 1.1 #4 |
| 4 | App name | Medium | DemiBold | FIX | 1.1 #5 |
| 5 | Island | near-black pill, light words, dot = accent.live | pill ok. Count bluish. Padma dot uses accent.base | FIX | 1.1 #10, 5.2 #6 |
| 6 | X-ray chip | 24 tall, ink 7% | 34 tall, ink 12% | FIX | 1.1 #12–14 |
| 7 | Bar glyphs | text.primary of the theme | always #eef3f8: invisible on Padma | FIX | 5.2 #3 |
| 8 | Control centre glyph | 13 x 10 | 18 x 16 | FIX | 1.1 #17 |
| 9 | Clock | 12 Medium | 13.3 Regular | FIX | 1.1 #18 |
| 10 | Dock geometry | 625 x 64, 44 tiles, 2 separators | 674 x 60, 48 tiles, no separators | decision needed | 1.1 #42–43 |
| 11 | Dock fill and dots | surface.bar, text-coloured dots | matches in every theme | match | – |
| 12 | Cheat-sheet handle | neutral text.tertiary, 4 px above the edge | theme accent, on the edge | FIX | 1.1 #48 |

## Top 10 most visible differences in this group

1. **Konsole keeps the Monsoon colours in Padma, Jonaki and Neel.** On Padma the terminal is black where the picture is white. Fix: `desk/tigershell/theme.py:250-251` (`_terminals` only reaches our own shells). Set the profile on every running Konsole session over D-Bus.
2. **Icons don't follow the theme.**
   - Padma's bar glyphs (X-ray, control centre) are white on white. Fix: `desk/plasma/tigershell/Desk.qml:26` always uses the dark set.
   - Dolphin's place icons are invisible on Padma and Jonaki, because the icon theme reaches running apps one switch late. Fix: `theme.py:246-248`.
3. **4 px `surface.window` strip on the sides and bottom of every app window.** It shows as a white ring on Padma's terminal, coloured rings on Jonaki and Neel, and a strip beside Dolphin's sidebar. Fix: `desk/themes/build.py:261` `EDGE = 4` and the edge fills at `:299`/`:309`.
4. **X-ray never opened in the in-session grab.** The chip stays off and no panel is drawn. Check `xray/contents/ui/main.qml:69-76` and `desk/ui/Xray.qml:26-49`.
5. **Launcher answers "No matches" to every search.** Fixed in round 6: lists from the bus fail `Array.isArray` in QML, and `Launcher.qml` threw them away. The stop-word idea first written here was not the cause.
6. **X-ray chip is 34 tall and too bright.** The picture has a 24 tall chip with 7% ink; ours fills the bar with 12% ink. Fix: `xray/contents/ui/main.qml:48-53` (fixed height, centred) and `:52` (`.12` → `.07`).
7. **Island is off-centre and clipped with a long app menu.** With Kate's menus it sits at centre x 816, and the clip dot falls outside the pill. Fix: island `main.qml:183-185` (minimumWidth) and layout.js:31-33 (centring).
8. **Dock has no group separators and is bigger.** It is 674 x 60 with 48 px tiles 12 apart, against 625 x 64 with 44 px tiles 10 apart and two 1 px separators. See `layout.js:66-74` and `build.py:168-170` (decision).
9. **Cheat-sheet handle is a bright accent bar on the bottom edge.** The picture has a neutral grey 72 x 3 bar 4 px above the edge. Fix: `desk/ui/Cheats.qml:44` (`textTertiary`) and add a 4 px bottom margin.
10. **Tiger mark in the bar is 75% transparent and smeared.** The source SVG has a half-pixel `translate(0 .5)`. Fix: `desk/icons/build.py:60-67`.
