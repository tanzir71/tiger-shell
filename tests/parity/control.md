# control

> Measured on 20 December 2026 from the pictures named in each heading, taken before the fixes listed
> under "Fixed in round 6" in `tests/PARITY.md`. `tiger-plasma\` is the output of a `PLASMA_SHOTS` run,
> `tiger-themes\` of a `THEME_SHOTS` run and `tiger-start\` of `tests/start-menu-shot.sh`. Line numbers
> are from that day; search for the quoted code if they have moved.

Method: Pillow crops at 2 to 8x, pixel runs and ink boxes, and font widths checked against Geist and Geist Mono (`desk/fonts`). Coordinates are screen px (1440 x 900) unless marked "in". Figma's text measures about 3% narrower than the font file, and ours about 5% narrower, so sizes were matched with both factors.

Notes that apply to every popup:

* Our bar is 36 high, against 34 in the picture (this belongs to the bar audit). Every popup below it therefore starts 2 px lower than the picture, and the gaps under the bar are correct.
* `K.Icon { color }` is ignored under software rendering. The bar widgets' glyphs come out in the colour scheme's text colour instead of the colour the code asks for. Monsoon's clipboard search icon draws #dde2e7 where the code asks for #8d8e92. The control centre's sun icon draws #dde3e8 where the code asks for `desk.muted`. In Padma the clipboard icons draw #101920 on the black panel. This contradicts the comment at `desk/plasma/tigershell/Desk.qml:23-26`. Fix it once: give the glyph component `K.Theme.inherit: false` and `K.Theme.textColor: <wanted colour>` (Kirigami repaints ColorScheme-Text from the attached theme). The alternative is a light copy of the glyphs for the black island panel. Rows below refer to this as "tint fix".

## 4.1 Nabbit, left column only (design theme: monsoon, compared with: tiger-plasma\1440x900-monsoon-clips.png)

Our clipboard is empty in the container. Row measurements therefore come from the code, and the header and frame were measured on screen.

| # | Region | Design (measured) | Ours (measured) | Verdict | Fix (file:line, value) |
|---|---|---|---|---|---|
| 1 | Popup position | Centred under the island (x 290..1149, centre 720). Top at y 40, 6 under the bar | x 480..959, centre 719.5. Top at y 42, 6 under our 36-px bar | match | none |
| 2 | Popup width | 860 including the shelf. The left column alone is 470: 10 + 450 rows + 10 | 480 (460 + Plasma's 10 + 10). Rows are 440 wide | FIX | `island/contents/ui/main.qml:223` `Layout.preferredWidth: Math.round(450 * scale)` |
| 3 | Popup height (5 rows) | 327: 81 to the first row, 5 x 46 - 2, then 18 under the last row | Formula gives 11 + 81 + 230 + 14 + 10 = 346. Empty state is 162 | FIX | `:224` `Math.round((76 + shown * 46) * scale)` |
| 4 | Corner radius | About 14 to 15 (the curve reaches the side 14 to 15 px down) | 10 | FIX | `:259-262` 10 → 14, and the Plasma dialog frame radius with it (see 4.3 row 2), otherwise the frame colour shows in the corners |
| 5 | Top edge | Black right to the edge | A 1 px #141c26 line (Plasma frame, surface.menu) along the whole top edge at y 42. White #fbfcfc in Padma | FIX | `:255` `anchors.topMargin: -panel.padTop - 1`, or read the frame's real top margin |
| 6 | Shadow | Dark falloff under the popup (#232a32 → #a5afb8 over 50 px) | None: the pixels beside the popup are identical to the desk shot without it | FIX | see 4.3 row 3 (build.py dialog frame) |
| 7 | Fill | #08080a | #08080a | match | none |
| 8 | Header content | Tabs: "Everything" (chosen pill), "Notes", "Downloads", "Tools" | One pill holding the workspace name ("Desktop 1"). No tabs | decision needed | Tabs are not in M4-05. Keep the pill, or build the four filters |
| 9 | Header pill size | x 308..392 (18 in), 26 high, radius 13, fill #1e1f23 | x 498..581 (18 in), 24 high, radius 12, fill #1a1b20 | FIX | `:274` radius 13, `:276` implicitHeight 26, `:275` colour #1e1f23 (or keep `root.pill` and change it at `:38`) |
| 10 | Header pill text | "Everything" Geist 12 medium #feffff, 13 px padding | "Desktop 1" Geist 13 medium #f4f7fa, 13 px padding | FIX | `:285` `font.pixelSize: Math.round(12 * panel.scale)` |
| 11 | Unchosen tabs | 12 regular, #a5a5a7, at x 410, 472 and 562 | none | decision needed | Only if row 8 is built |
| 12 | Header vertical place | Pill top 11 below the popup top, centre 23.5 below | Pill top 23 below the top: 12 px low. The y values were measured from the popup edge but are applied inside Plasma's ~11 px padding | FIX | `:268` `y: 0` |
| 13 | Search and pin icons | 12 x 12 and 11 x 11 at x 1069 and 1098, 29 apart, grey #9b9b9d | Same sizes and 29 apart at x 892 and 921, 13 px lower. Search draws #dde2e7, pin draws #707072 (disabled: no clip) | FIX | `:268` as row 12. Colours: tint fix on `Glyph` `:147-154` |
| 14 | Accent dot in the header | 8 px dot #91bef7 at x 1124, after the pin | none | decision needed | Unexplained in the picture (Rule 6). Leave it out unless it gets a meaning |
| 15 | "Copied" label | Geist 11 #8e8f91, x 312 (22 in), cap top 61 below the popup top | Geist 12 #8d8e92, x 502 (22 in), cap 71 below the top | FIX | `:357` size 11, `:348` `y: 47` |
| 16 | Shortcut hint | "Ctrl Shift V", Geist Mono 11, #89898b, right edge 13 in from the row edge | "Meta V", Geist Mono 11, #8d8e92 | match | Wording follows M4-05/M4-06 (Meta+V). Keep it |
| 17 | List placement | Rows x 300..749, 10 in from the popup edge, first row 81 below the top | Code: list x 10 plus padding 10 puts rows 20 in, 440 wide, first row 92 below the top | FIX | `:368` `x: 0`, `:370` `width: parent.width`, `:369` `y: 70`, `:371` `height: parent.height - y - 8` |
| 18 | Row box | 44 high, pitch 46, radius about 8, selected fill #1c1d21 | 44, spacing 2, radius 8, chosen #1c1d1f | match | none |
| 19 | Row glyph | 14 px box at 13 in, grey #8d8e92. Terminal `>_`, file, `#` | 14 px at x 12, `root.muted` | match (code) | Colour needs the tint fix |
| 20 | Command clip title | "nmap -sV 192.168.1.44" in Geist Mono 12 (150 px wide), white, x 340 (40 in) | Geist Mono 13 for terminal clips, x 39 in | FIX | `:432` `font.pixelSize: Math.round((clip.glyph === "terminal" ? 12 : 13) * panel.scale)` |
| 21 | Hash clip title | "9f2c 41d7 a08e 5b13" in Geist (sans) 13 (124 px wide) | Geist Mono for `hash` | FIX | `:431` `font.family: clip.glyph === "terminal" ? "Geist Mono" : "Geist"` |
| 22 | Text clip title | Geist 13 regular white ("Firmware 4.2.1, released 9 December" 215 px) | Geist 13, #f4f7fa | match | none |
| 23 | Row subtitle | Geist 11, #8c8d91, at 39 in | Geist 11, `root.muted` #8d8e92 | match | none |
| 24 | Time stamp | Geist Mono 11, #939498 (same grey as the subtitle), right edge 12 in from the row edge, lined up with the shortcut hint | Geist Mono 11, `root.faint` #6e6f73. The hint and the stamp line up only after row 17 | FIX | `:451` `color: root.muted` |
| 25 | Bottom padding | 18 under the last row | 14 + 10 frame = 24 | FIX | Covered by rows 3 and 17 |
| 26 | Image clip row ("label.jpg", "From Tanzir's phone") | Listed with an image glyph | Only text clips are listed (`:96`) | decision needed | M4-05 does not say. Leave out or add image rows |
| 27 | Secret clip row ("Password, hidden", "Clears in 40 s") | Listed, hidden, with a countdown | Never listed | match | M4-05: "Clips marked secret are never listed or kept" |
| 28 | Empty state | not shown | "Nothing is copied", 12 grey, centred | match | No picture. Test data |
| 29 | Island while open | The island stays black (#050505) while the popup is open | Island turns #1d2126 while expanded | FIX | `:192` drop `\|\| root.expanded` |
| 30 | Shelf, column divider | Shelf on the right | none | left out (brief) | none |

## 4.1 Same popup in the other themes (tiger-plasma\1440x900-padma|jonaki|neel-clips.png)

| # | Region | Design (measured) | Ours (measured) | Verdict | Fix (file:line, value) |
|---|---|---|---|---|---|
| 31 | Panel and text colours | Near-black in every theme (comment at `:30`) | #08080a, text #f4f7fa and #8d8e92 in all four themes | match | none |
| 32 | Padma: search and pin icons | Grey on black | #101920 and #0f0f10 on #08080a: nearly invisible | FIX | Tint fix on `Glyph` `:147-154` (Padma's TigerShell-Light glyphs are dark) |
| 33 | Padma: island dot | 5.2: #5dd4f2 (accent.live #5fd3ee) | #0f6e86 (accent.base) on near-black: low contrast | FIX | `:214` use accent.live. Desk.qml has no such token: add `live`, for example in the clips state from `clips.py` (tokens `accent.live`). Use it for `:172` and `:461` too |
| 34 | Jonaki and Neel: island dot | 5.3 #e8f373, 5.4 #ffc86a | #dde86a, #ffc46b | match | none |
| 35 | Padma: top edge line | none | 1 px #fbfcfc line over the black | FIX | As row 5 |
| 36 | Popup x in Padma, Jonaki and Neel | Centred at 720 | x 484..963 (centre 723.5), 4 px right of Monsoon with the same island | FIX (low) | Check where Plasma places the popup. The island is at 642..797 in every theme |

## 4.2 Capture (design theme: monsoon, compared with: tiger-themes\1440x900-100-monsoon-capture.png)

| # | Region | Design (measured) | Ours (measured) | Verdict | Fix (file:line, value) |
|---|---|---|---|---|---|
| 1 | Bar size | 1040 x 54 at x 200..1239, y 800..853 | 512 x 54 | decision needed | Width follows the controls (rows 13 to 17). Height matches |
| 2 | Bar place | Centred, bottom edge 46 above the screen bottom | `margins.bottom: 46`, centred | match | none |
| 3 | Dock during capture | Not shown in 4.2 | Not checked (window-only grab). At 46 from the bottom the bar would cover the dock's top 28 px | decision needed | Hide or lower the dock while the bar is up, or accept the overlap |
| 4 | Corner | About 14 to 16 | 14 | match | none |
| 5 | Bar fill | Near-black neutral #08090b, the island's family | #0b1016 (surface.terminal, bluish) | FIX | `Capture.qml:12` `fill: "#08080a"` (as the island), unless it should follow the theme (see row 21) |
| 6 | Shot group | Group 9 in, 36 high, radius about 8, fill #1d1e22 | 9 in, 36 high, radius 8, fill #151e28 (surface.sidebar) | FIX | `:99` `color: "#1c1d21"` |
| 7 | Chosen segment | 68 x 30, inset 3 in the group, fill #35363b | 72 x 28, inset 4, fill #21272f (surface.hover flattened over the window) | FIX | `:101` `shotRow.implicitWidth + 6`. Segment height 30 (Choice `implicitHeight: 30`). Fill #35363b for a chosen segment on this bar |
| 8 | Chosen label and icon | "Area" 12 medium, white #feffff. Icon #ebecf1 | "Area" 12 medium #eef3f8. Icon #bac0c6 (thin 16 px glyph) | match | Icon size: row 9 |
| 9 | Segment icons | 14 px box (ink 11 to 13 px). Gap to the label 9 | 16 px box (ink 13 to 15 px). Gap 8 | FIX | `kit/Button.qml:46-53` has no size override (Icon edge 16). Add `property int glyphEdge: 16` and set 14 in `Capture.qml:80-92` |
| 10 | Unchosen labels | 12 regular, neutral grey #acadb2 | 12, #a9b7c6 (text.secondary, bluish) | FIX (low) | With row 5: neutral #a9aaaf on this bar |
| 11 | Unchosen icons | #8d8e92 | #8d9dae (text.tertiary) | FIX (low) | `Button.qml:50` tint for this bar #8d8e92 |
| 12 | Segment pitch | Icons at 224, 296, 386, 472 (72, 90, 86 apart). Text 12 in from the segment edge | Icons at 27, 99, 190 (72, 91 apart) | match | none |
| 13 | Shot modes | Area, Window, Screen, Scroll | Area, Window, Screen | decision needed | Scroll is not in M4-07 |
| 14 | Separators | 1 x 22, #202020, 14 px each side | 1 x 22, #262c33, 13 px each side | match | none |
| 15 | Photo / Video | Segmented toggle with Photo chosen, 36 high group | A plain "Record" button with a play glyph | decision needed | M4-07 lists Record. Keep it |
| 16 | Mask | "Mask" with its icon | none | left out (table) | none |
| 17 | Show keys, Draw | Plain buttons in the tools cluster, 31 px apart | none | decision needed | Not in M4-07 |
| 18 | Read text | "Aa" glyph, 12 grey, in the tools cluster | "Aa" glyph, 12, after its own separator | match | none |
| 19 | Save to Slate | Primary accent button at the right end after a separator, 9 in from the edge | none | decision needed | Not in M4-07 (the notice afterwards offers Copy, Open, Send) |
| 20 | Selection frame, "760 × 230" size chip, masked-words notice | On screen | Spectacle's own selection. Masking left out | left out (table) | none |
| 21 | Padma bar | No picture | Bar #fcfdfd (white), group #f3f6f7 | decision needed | If the bar is the island's near-black in every theme (as 4.2 suggests), use fixed neutrals as the island does |

## 4.3 Control centre (design theme: monsoon, compared with: tiger-plasma\1440x900-monsoon-control.png)

| # | Region | Design (measured) | Ours (measured) | Verdict | Fix (file:line, value) |
|---|---|---|---|---|---|
| 1 | Popup box | x 1058..1429 (372 wide). Top at 42, 8 under the bar. 10 from the screen's right edge | x 1056..1431 (376 wide). Top at 44, 8 under our bar. 8 from the right | FIX | `control/contents/ui/main.qml:178` `Math.round(352 * desk.scale)`. Right gap 8 vs 10: `:177` sets the same margin to both edges (low) |
| 2 | Popup corner | About 14 (the curve reaches the side 14 px down) | 10 (Plasma dialog frame) | FIX | `desk/themes/build.py:149` `dialogs/background` radius 14 instead of `radii["menu"]`. 03-DESIGN says menus are 10, but every popup in 4.1, 4.3 and 4.4 measures 14 |
| 3 | Popup shadow | Below the popup the light wallpaper falls to #6f8090 and recovers over about 50 px (0 14 36) | None. Pixels left of the popup are identical with and without it | FIX | `build.py:99-130`: `frame()` writes no `shadow-*` elements for `dialogs/background`. Add them at 32% of #03080f, blur 36, offset 14 |
| 4 | Popup fill | surface.menu over the wallpaper (#141e2a) | #141c26 | match | none |
| 5 | Insets to the cards | 14 left, right and top | 16 left and right, 17 top | FIX | `:188-190` `x: 4; y: 3; width: view.width - 8` |
| 6 | Tiles | 167 x 52, 10 apart, radius about 10 | 167 x 52, 10 apart, radius 12 | match | Rule says tiles 12 |
| 7 | Tile and card fill | #1c2632 (surface.raised #1c2733) | #1c232b: ink tinted into the background, less blue | FIX | `desk/plasma/tigershell/Desk.qml:20`: read the Button colour set's background (= surface.raised in `build.py:71`) from an item with `K.Theme.colorSet: K.Theme.Button; K.Theme.inherit: false` |
| 8 | Tile "on" fill | #2c3a47 | `desk.chosen` gives #273645 | match | Close. Can't see "on" in the container |
| 9 | Tile icon circle | 28 at 12 in. Accent when on, #2b3541 when off | 28 at 12 in, alpha(ink .08) #2d333c | match | none |
| 10 | Tile icon colour | Off: grey (#a8b2be, about text.secondary). On: dark accent.on | White #eef3f8 (`desk.ink`). The "on" colour `desk.onAccent` is not applied under software rendering (would be white on light blue) | FIX | `:224` `color: tileButton.active ? desk.onAccent : desk.muted` (or a new `desk.secondary`), plus the tint fix |
| 11 | Tile title | 12 regular primary at x +50 ("Bluetooth" 54 px) | 12 primary at x +50 | match | none |
| 12 | Tile subtitle colour | 11, #a2b2c2 (text.secondary #a9b7c6) | 11, #8d9dae (`desk.muted` = text.tertiary) | FIX | `:236` secondary. `Desk.qml` has no secondary: add `readonly property color secondary: Qt.tint(K.Theme.disabledTextColor, Qt.alpha(K.Theme.textColor, .3))`. That gives #aab7c4 in Monsoon; better, pass the token |
| 13 | Tile subtitle wording when on | Wi-Fi "Home 5G" (the network). Bluetooth "Phone only" (what is connected) | "On" | FIX | `:233-234` show what it is connected to when on. Off shows "Off" in both |
| 14 | Title-to-subtitle step | Baselines 15 apart | 16 apart | match | 1 px |
| 15 | Fourth tile | Undercover | Microphone | left out (table) | M4-03 lists Microphone |
| 16 | "Unavailable" tiles | n/a | Same layout as "Off" | match | Test data |
| 17 | Cards gap | 10 | 10 | match | none |
| 18 | Rows inside a card | 10 apart (stick card: header, +10 bar, +10 usage, 82 tall) | 6 apart (`Group` spacing) | FIX | `:156` `spacing: 10` |
| 19 | Card header | "Wi-Fi cards" 12 primary, 12 in, cap 15 below the card top | 12 primary, 12 in, cap 18 below (the 28-high "Change" button sets the row height). Storage header 13 below | FIX | `:130` `implicitHeight: button.kind === "link" ? Math.round(18 * desk.scale) : Math.round(28 * desk.scale)` |
| 20 | "Change" link | 12 accent, right edge 13 in (lined up with "Saved and locked") | 12 #8fc1f0, right edge 17 in | FIX | `:120-121` 0 padding for `kind === "link"` (keep the hover fill if wanted) |
| 21 | Wi-Fi card rows | Icon 16 at 12 in, text at 37 in (gap 10). "Built in": wifi glyph in state.ok. "USB adapter": broadcast glyph `((•))` in state.warn | Icon 16, RowLayout default gap 5 (text would sit at 33 in). wifi-high for both states | FIX | `:261` `spacing: 10`, `:266` `desk.icon(adapter.modelData.listening ? "broadcast" : "wifi-high")` |
| 22 | Card row subtitle | "Online" in text.secondary. "Listening, cannot browse" in state.warn, 11 | Muted (tertiary) or warn, 11 | FIX | `:279` secondary instead of `desk.muted` |
| 23 | "Back to normal" | 110 x 28, ink 10% fill, 12 text, right-aligned | Same in code | match | Not visible (test data) |
| 24 | Empty Wi-Fi cards | n/a | "No Wi-Fi cards found", 12 tertiary | match | Test data |
| 25 | Stick header icon | usb glyph in state.ok (green) beside "Saved and locked". Gap to the label 8 | usb glyph in ink (white). Gap 5 | FIX | `:300` `color: root.panel.stick.saved ? desk.ok : desk.warning`, `:295` `spacing: 8` (tint fix needed for colour) |
| 26 | "This stick" / "Storage", "Saved and locked" / "Installed system" | 12 primary; 12 state.ok | Same sizes and colours | match | Words are test data (not a live stick) |
| 27 | Usage bar | 6 high, radius 3, full width. Track #434b56. Fill in two parts: accent #8fc1f0, then code.flag #c6b2f1 | 6 high, radius 3, full width. Track #464d54. One accent part | decision needed | Two parts are not in M4-03 (it says "how full") |
| 28 | Usage text | "19 of 60 GB used", Geist 11, secondary (#b0bac6) | Geist 12, tertiary #8d9dae | FIX | `:321-324` `font.pixelSize: Math.round(11 * desk.scale)`, colour secondary |
| 29 | Stick links | "Back up", "Make a copy", 12 accent, right-aligned | "Back up" only when live | decision needed | "Make a copy" is not in M4-03 |
| 30 | Brightness and volume sliders | Fill white #ecf3f9 (text.primary) on a 6-px track #3c4652, radius 3, no handle. Starts 12 after the icon (x 1111). Rows 29 apart | `PC.Slider` (Plasma style: accent groove and round handle) | FIX | `:353-392` give the slider a custom `background`/`handle` like `desk/ui/kit/Slider.qml:13-35` (6 high, line.strong track, ink fill, handle only on focus) |
| 31 | Slider icons | sun and speaker 14 to 16 px, grey #a7b1bd | Bright #dde3e8, although the code asks for `desk.muted` | FIX | Tint fix (`:343`) |
| 32 | Unavailable slider rows | n/a (layout should match the slider rows) | "Brightness: unavailable" 12 in ink (white). Rows 22 apart. Text 7 after the icon | FIX | `:333` `spacing: 12`, row `Layout.preferredHeight: 19`. `:345-352` `color: desk.muted` |
| 33 | See-through | Third slider | none | left out (table) | none |
| 34 | Power row text | "Lock" and "Sleep" 12 grey (#bdc7d3, secondary). "Save and eject" 12 white, possibly medium | All three 12 white #eef3f8 | FIX | `:127` secondary for `power.lock` and `power.sleep`. Ink stays on `power.off` |
| 35 | Power row places | Lock text at x 1077 (5 in from the card edge). Sleep at 1121 (19 after Lock). Save and eject ends at 1411 | Lock 1083, Sleep 1135 (28 after), Save and eject ends at 1405 | FIX | `:120-121` 6 px side padding for these three, `:403` `spacing: 8` |
| 36 | Bottom area | Lock caps 16 below the last card; popup bottom 27 below the caps (row 22 high). 43 from card to edge | 20 and 34 (28-high buttons, `contentHeight + 12`). 54 from card to edge | FIX | Power buttons 22 high. `:181` `contentHeight: column.implicitHeight + 4` |
| 37 | Bar button | Sidebar icon about 13 x 10 | 18 x 16 glyph (16 box) | FIX (low) | `:168-169` 14, or leave to the bar audit |
| 38 | Notices on the left of 4.3 | Rafi and "Map my network finished" | n/a (notices, not the control centre) | n/a | none |

## 4.3 Same popup in the other themes (tiger-plasma\1440x900-padma|jonaki|neel-control.png)

| # | Region | Design (measured) | Ours (measured) | Verdict | Fix (file:line, value) |
|---|---|---|---|---|---|
| 39 | Card and tile fill | surface.raised: Padma #f7f9f9, Jonaki #15241f, Neel #1b2462 | Padma #f2f2f3 (grey, darker), Jonaki #16201d, Neel #1a204b (clearly less blue) | FIX | `Desk.qml:20`, as 4.3 row 7 |
| 40 | Icon colour in dark themes | Theme ink: Jonaki #ebf3ee, Neel #f1f3ff | #e7ebf0 and #e7ebf1 (Monsoon's ink from the TigerShell icon theme, which is built with Monsoon colours at `desk/icons/build.py:146`) | FIX (low) | Tint fix |
| 41 | Subtitles and usage | text.secondary per theme | text.tertiary in all four (Padma #566570, Jonaki #859c91, Neel #959fd6) | FIX | As 4.3 rows 12 and 28 |
| 42 | Accent, link, state colours | accent.base, state.ok per theme | "Change" and the bar fill are accent: Padma #0f6e86, Jonaki #dde86a, Neel #ffc46b. "Installed system" is state.ok in each | match | none |
| 43 | Popup fill | surface.menu | #fbfcfc, #0d1815, #111747 | match | none |

## 4.4 Connections (design theme: monsoon, compared with: tiger-themes\1440x900-100-monsoon-networks.png)

The container has no network and no Bluetooth, so row content is checked against the code.

| # | Region | Design (measured) | Ours (measured) | Verdict | Fix (file:line, value) |
|---|---|---|---|---|---|
| 1 | Panel width | 420 (x 1010..1429) | 420 | match | none |
| 2 | Panel place | Top 42 (8 under the bar), 10 from the right | Panel `gap: 8`, `margins.right: 10` | match (code) | Window-only grab |
| 3 | Panel corner | About 14 (the curve reaches the side 14 px down) | 10 (`kit/Panel.qml:13`) | FIX | `Connections.qml` add `corner: 14` (or change Panel's default to 14 for every popup panel) |
| 4 | Fill | surface.menu over the wallpaper (#16202c) | #141c26 | match | none |
| 5 | Panel height and bottom | Footer text bottom 575, panel bottom 592 (17). 14 of padding under the footer row | Window 290 because of the minimum. 29 under the footer | FIX | `:13` `height: Math.min(screen.height - 100, content.implicitHeight + 28)` (drop `Math.max(290, …)`) |
| 6 | Title | "Connections" Geist 15 semibold white, x 24, cap top 20 below the panel top | Same font, x 24, cap 24 below the top | FIX | `:193` `Layout.topMargin: 2` |
| 7 | "Saved on this stick" | 11 state.ok, right edge 25 in, centred on the title | 11 #7ed0a8, right edge 26 in, centred | match | none |
| 8 | Error message under the title | n/a | Two lines, 12 secondary, at x 14 (the title is at 24) | FIX (low) | `:207` `Layout.leftMargin: 10` |
| 9 | Groups | x 14..405 (392), 10 apart, radius about 10, surface.raised | 392, 10 apart, radius 10, #1c2733 | match | none |
| 10 | Group heading and hint | "Wi-Fi" / "Join by itself" 11 tertiary, 14 in, caps 15 below the group top | Same | match | none |
| 11 | Device rows | Icon 16 at 15 in. Name at 42 in, Geist 12 white. Subtitle Geist 11 secondary. Pitch 46 | Same in code (RowLayout spacing 12, min height 42 + 4) | match (code) | Not visible (test data) |
| 12 | Switches | 30 x 18, accent track, 14 knob in accent.on | `kit/Switch.qml` the same | match | none |
| 13 | Unknown-router row | Warning glyph and subtitle in state.warn, "Same name, different router. Asked you first." "Compare" button 73 x 28, surface.hover fill, 12 text | Same words, colours and button in code | match (code) | none |
| 14 | Subtitle wording, joined network | "Joined by itself at 17:02" | "Connected now" | FIX | `:126` `"Joined by itself at " + time` when it joined by itself |
| 15 | Subtitle wording, Bluetooth | "Connected at 17:03, 64%", "On Bluetooth and Wi-Fi" | `row.kind + ", connected"` / `", last used …"` ("Headphones, connected") | FIX | `:126-127` lead with what happened and when, as the picture |
| 16 | Subtitle "Not in range", "Backup when Wi-Fi drops" | As written | Same words | match | none |
| 17 | Empty Wi-Fi group | n/a | "Choose a network from the Wi-Fi icon in the bar." 12 white | FIX (low) | `:217-221` use 11 tertiary like the Bluetooth empty line (`:232-233`), so both empty states look alike |
| 18 | "Pair something new" row | Plus glyph, "Pair something new" / "Phone, headphones, keyboard or mouse", chevron at the right, last row of Bluetooth | none | decision needed | Not in M4-08 |
| 19 | First-time hint | In the device's subtitle ("First time on this computer. Press its button once.") | A caption line under the list ("Earbuds need one press…") | match | M4-08 asks for that sentence |
| 20 | Footer | Shield glyph state.ok at 25 in. "Leave no trace uses none of these and saves nothing new." 12 secondary at 49 in, 15 below the last group | Same: glyph at 26, text at 49, 16 below | match | none |
| 21 | "Back where you left off" notice | Notice at the top centre | n/a | decision needed | Not in M4-08 |
| 22 | VPN group | none | Shown only when VPNs exist | n/a | none |

## 5.1 Look (design theme: padma, compared with: tiger-themes\1440x900-100-padma-look.png)

Design sheet: x 160..1279, y 519..801. Coordinates below are relative to the sheet ("in").

| # | Region | Design (measured) | Ours (measured) | Verdict | Fix (file:line, value) |
|---|---|---|---|---|---|
| 1 | Kind of window | Borderless sheet docked above the dock: bottom 99 px above the screen bottom, centred, corner about 14, with a shadow | `Kit.Window` (`Look.qml:9`): an ordinary window, with KWin's title bar "Appearance" and KWin placement (not in the grab) | decision needed | To match, make it a `Kit.Panel` anchored to the bottom (as Capture), `corner: 14` |
| 2 | Size | 1120 x 283 | 1120 x 440 | FIX / decision | Follows rows 7, 13, 14 and 18 |
| 3 | Fill | #f2f6f9 (surface.sidebar #f3f6f7) | #f3f6f7 | match | none |
| 4 | Tabs | Themes / Bar and dock / Motion / Low power | Themes / Loadouts | decision needed | Loadouts is a roadmap item. The other three are not |
| 5 | Tab place | Pill x 18, top 16, 28 high | x 18, top 18 (all content sits 2 px low) | FIX | `Look.qml:165` add `anchors.topMargin: 16` |
| 6 | Chosen tab fill | #e3e8ec (surface.hover over the sheet) | #f0f1f1: surface.hover flattened over white, too faint on the sidebar colour. The "100%" chip shows the same | FIX | `kit/Button.qml:28` `Qt.alpha(Theme.textPrimary, .07)` instead of `Theme.surfaceHover` for plain checked/down |
| 7 | Tab text | 12. Chosen primary #0b1014; others secondary | 12. Primary / #4c5c68 | match | none |
| 8 | "Next theme" hint | Right side: "Next theme" 12 secondary, key caps "Super" and "T" (Geist Mono 11, raised caps) | none | decision needed | Not in M3-07 |
| 9 | Picture rows | One row of 8 themed tiles (Monsoon, Padma, Jonaki, Neel, Kash, Shimul, Sundar, Kalo), each with its dots | Row 1: four theme tiles with dots. Row 2: eight wallpaper tiles without dots, which repeats Monsoon to Neel | decision needed | M3-07 asks for four themes plus wallpapers. To look like the picture: one row of 4 themes plus the 4 extra pictures (Kash to Kalo) |
| 10 | Tile geometry | 132 wide, pitch 136. Picture 120 x 96 at 6,6, radius 8. Tile radius 12. Label 12 at 10 in. Check 12 at the right, 10 in | Same | match | none |
| 11 | Chosen tile fill | #d4e2e5 (accent.soft over the sheet) | #e0ecef (accent.soft flattened over white) | FIX | `Look.qml:64` `Qt.tint(Kit.Theme.surfaceSidebar, Qt.alpha(Kit.Theme.accentBase, .13))` |
| 12 | Theme dots | Pill 50 x 20 at 8 in, 8 from the bottom. Dots 10 px, pitch 13. Padma pill white with #086287, #6f4bb9, #8a5a05 | Same size and place. #106f86, #6b4cb0, #8f5e06 | match | none |
| 13 | Gap from tiles to cards | 16 | 8 | FIX | `Look.qml:203` `spacing: 16` (or a top margin on `cards`) |
| 14 | Cards | Two cards 536 x 56, 12 apart, radius about 10, #f7f9f9 | 538 x 60, 8 apart | FIX | `:223` `spacing: 12`. `:227` and `:236` height 56 |
| 15 | Card 1 | 36 x 36 thumbnail of the woven picture (radius about 6) at 14 in. "Woven from this stick" 12 primary at 62 in. "Pattern 7F3A-22C1. No other stick has it." 11 secondary. "Weave again" 12 accent link, 15 from the right | usb-fill glyph. "From this stick" / "Weave a picture in the current theme's colours." No link: the whole card is the button | FIX / decision | `:225-233`: thumbnail and "Weave again" link as the picture. The pattern code needs a decision (M3-06 has a seed, but nothing shows it) |
| 16 | Card 2 | git-branch glyph. "Add a theme from a link" / "Colours and pictures only. A theme can't run code." "Paste link" link | "Text size" with 100% / 110% / 125% / 150% | decision needed | M3-07 asks for text size. Theme from a link is not in the roadmap |
| 17 | Card text sizes | Title 12 regular primary, subtitle 11 secondary, title-to-subtitle step 17 | 12 / 11, step 18 | match | none |
| 18 | Bottom padding | 18 under the cards | 37 (the height formula counts 18 three times) | FIX | `Look.qml:14` `stack.implicitHeight + pages.height + 18 * 2 + 14` |
| 19 | Check mark colour | Accent | #3f8b9d (accent) | match | none |

## Top 10 most visible differences in this group

1. **5.1 Look's layout differs from the picture (decision needed).** We show two rows of pictures, and the second row repeats the four theme pictures. The picture has one row of 8 themes. Tabs, the "Next theme Super T" hint and both cards also differ (Loadouts and Text size against Bar and dock / Motion / Low power, "Woven from this stick … Weave again" and "Add a theme from a link"). The sheet is 440 high against 283. We also use a titled window where the picture has a borderless sheet above the dock.
2. **4.2 Capture bar is half the size and bluish (mostly decision needed).** It is 512 wide with Area / Window / Screen | Record | Read text. The picture is 1040 wide with Scroll, a Photo/Video toggle, Show keys, Draw and Save to Slate. Our fill is bluish (#0b1016, segments #151e28, chosen #21272f) against near-black neutrals (#08090b / #1d1e22 / #35363b). In Padma the bar is white.
3. **4.1 Clipboard header and spacing.** The header shows a "Desktop 1" pill where the picture has the Everything / Notes / Downloads / Tools tabs (decision needed). Everything sits about 11 px too low, because the y values ignore Plasma's padding: pill 23 vs 11 below the top, "Copied" 71 vs 61, first row 92 vs 81. Rows sit 20 in from the edge instead of 10, and the corner is 10 instead of about 14 (`island main.qml:224,259-262,268,348,368-371`).
4. **Padma clipboard icons are invisible, and the island dot is too dark.** Search and pin draw #101920 on #08080a. The island dot is #0f6e86 where the design uses accent.live #5fd3ee. The cause is that `K.Icon` colour is ignored under software rendering, so bar glyphs take the scheme's text colour. This also turns the control centre's grey icons white and would put white icons on the accent "on" circle.
5. **Popups have no drop shadow and corners that are too tight.** The design shows a 0 14 36 shadow under the clipboard and control centre; ours has none (`build.py:99-151`). The corners are 10 where the clipboard, control centre and Connections measure about 14.
6. **4.3 Control centre text and icon colours.** Lock and Sleep are white instead of grey. Tile subtitles and the usage line are text.tertiary instead of text.secondary, and the usage line is 12 instead of 11. Inactive tile icons are white instead of grey, and the stick icon is white instead of state.ok green.
7. **4.3 Brightness and volume.** We use Plasma's own slider (accent groove and handle) instead of the 6-px white bar without a handle. The unavailable rows are white text rows 22 apart, against grey rows 29 apart with the control 12 after the icon (`control main.qml:333-392`).
8. **4.3 Control centre is looser overall.** It is 376 wide with 16 and 17 px insets (design 372 and 14). Rows inside cards are 6 apart (10), and 28-high link buttons push card headers down (caps 18 vs 15 below the card top). The bottom row area is 54 vs 43. The Wi-Fi card icon gap is 5 vs 10. Card and tile fills drift from surface.raised in every theme (Neel #1a204b vs #1b2462).
9. **4.1 Clipboard row details.**
   * Time stamps are faint #6e6f73 instead of the subtitle grey #8d8e92.
   * Command clips are Geist Mono 13 instead of 12, and hashes are mono instead of sans.
   * "Copied" is 12 instead of 11.
   * The island turns #1d2126 while open; the picture keeps it black.
   * A 1 px #141c26 line runs along the popup's top edge (white in Padma).
10. **4.4 Connections.**
    * Corner is 10 instead of 14, and the title is 4 px low.
    * The 290 px minimum height leaves 29 px under the footer instead of 17.
    * "Pair something new" is missing (decision needed).
    * Wording differs: "Connected now" / "Headphones, connected" against "Joined by itself at 17:02" / "Connected at 17:03, 64%".
