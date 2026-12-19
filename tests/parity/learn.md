# learn

> Measured on 20 December 2026 from the pictures named in each heading, taken before the fixes listed
> under "Fixed in round 6" in `tests/PARITY.md`. `tiger-plasma\` is the output of a `PLASMA_SHOTS` run,
> `tiger-themes\` of a `THEME_SHOTS` run and `tiger-start\` of `tests/start-menu-shot.sh`. Line numbers
> are from that day; search for the quoted code if they have moved.

All design measurements are in window-body coordinates: the design window was located and cropped first (2.1, 2.6, 2.7 at x130-1310, y128-782; 2.2 at x160-1280, y166-714; 2.3 panel at x220-1220, y516-886). Our grabs use the same body coordinates. Type sizes were checked by measuring rendered text widths against Geist and Geist Mono at 11, 12, 13, 15 and 20 px. Helper scripts and zoomed side-by-side crops are in `parity\learn_*.py` / `learn_s*.png`.

Notes on our shots:
- **`1440x900-100-neel-toolbox.png` does not show the Learn page.** It shows the recipe "Is this download genuine?", and so do padma and jonaki; only monsoon shows Learn. `tests/theme-windows.py` takes the plain `toolbox` shot after the previous theme's last state, `toolbox-recipe`, and Toolbox keeps `page: "recipes"` while hidden. For 2.1 the layout was measured on `1440x900-100-monsoon-toolbox.png`. The colours were checked against the neel tokens and the neel recipe grab (sidebar #141b4f, window #0e1440, same as the picture).
- `toolbox-recipe` shows "Is this download genuine?" with "This card is no longer available on the current connection.". This is expected because the container has no network, and "See what a device offers" only appears on a network marked as yours. This report compares structure only.
- `toolbox-find` shows "No tools found" (see 2.6 #1). `toolbox-tool` is ffuf in its question state (openLesson). The ffuf row shows "Missing" because ffuf is not installed in the container, which is test data.
- `cheats` is the Desk sheet (no terminal in front), so it has no command rows. Rows are compared against `Cheats.qml`.

## 2.1 Toolbox (design theme: Neel, compared with: 1440x900-100-neel-toolbox.png, layout from 1440x900-100-monsoon-toolbox.png)
| # | Region | Design (measured) | Ours (measured) | Verdict | Fix (file:line, value) |
|---|---|---|---|---|---|
| 1 | Shot | Learn page | Neel/padma/jonaki `toolbox` grabs show the recipe page | FIX | `tests/theme-windows.py:197-201`: call `toolbox.browse('', true)` before the plain toolbox grab. Or decide whether `Toolbox.qml:151` `onVisibleChanged` should return to Learn when the window reopens |
| 2 | Window body | 1180 x 654 | 1180 x 654 | match | |
| 3 | Columns | sidebar 0-213 (214), main 214-929, right panel 930-1179 (250) | same | match | |
| 4 | Fills (neel) | sidebar #141b4f, main #0d1440, right #141b4f, field and cards #1a2462 | surface.sidebar / window / raised tokens (#141b4f / #0e1440 / #1b2462) | match | |
| 5 | Sidebar nav | Two rows, Learn (y12-42) and Find a tool (y43-72); "By job" at y89 | Four rows: adds Recipe cards and Practice sites; "By job" at y151, so every job row is 62 px lower | decision needed | `Toolbox.qml:253-266` would need removing; recipe cards and practice sites then need another way in |
| 6 | Nav label type | 12 px; unselected text.secondary (peak #b2baeb neel, #b0bac6 monsoon); selected text.primary. "Find a tool" 58 px wide | 13 px, unselected text.primary (#eef3f8). "Find a tool" 62 px wide | FIX | `Toolbox.qml:237-252`: add `typeSize: Kit.Theme.label` and `ink: selected ? Kit.Theme.textPrimary : Kit.Theme.textSecondary` (as the job rows at 289-290) |
| 7 | Selected nav row fill | Neutral surface.hover over sidebar: #292f5f neel; #252e37 (2.6) and #262f38 (2.7) monsoon | accent.soft: #373247 neel, #253442 monsoon | FIX | `kit/Row.qml:32`: add `property color selectedFill: Theme.accentSoft` and use it. Set `selectedFill: Kit.Theme.surfaceHover` on `Toolbox.qml:237` and `:245`. The recipe list (2.2 #293b49) and step list (2.7 #243443) keep accent.soft |
| 8 | Selected nav icon | book-open in accent | accent | match | |
| 9 | Selected row box | x8-205, 30 high, corner ~6 | x8-205, 30 high | match | |
| 10 | "By job" caption | 11 tertiary, x19, 16 below the last nav row | same | match | |
| 11 | Job rows | 12 secondary, count 11 tertiary ending x≈195, pitch 29 ("Take programs apart" 113 px wide) | same (112 px) | match | |
| 12 | Job names | 13 jobs: See what is out there, Web apps, Passwords, Weak points, Read traffic, Once inside, Wi-Fi, Bluetooth, Databases, Phones and calls, Take programs apart, Radio and hardware, Evidence | 15 jobs: Look around a network, Test a web app, Crack or check passwords … Hide and find hidden data, Write it up | decision needed | `docs/data/tools.json` "jobs" (shared with the website, M1-06) |
| 13 | Sidebar footer | "Everything is on this stick" 12 medium primary (y608-618) + "No downloads. Works offline." 11 secondary (y626-634), x19 | "396 tools · Search works offline", 11 secondary (y624-631) | FIX | `Toolbox.qml:299-306`: two lines with the design wording, label/Medium/textPrimary, then caption/textSecondary |
| 14 | Title | "What do you want to do?" 20 semibold, cap y27-41, 227 px wide | cap y30-43, 235 px wide | FIX (minor) | `Toolbox.qml:324`: keep `Layout.margins: 24` and add `Layout.topMargin: 21`. The 8 px width gap is tracking: the design sets 20 px titles about -0.3 px per letter. Optional `font.letterSpacing: -0.3` in Heading (`Toolbox.qml:189-193`) |
| 15 | Search field box | x238-904, y60-101 (42), raised, corner 6 | x238-905, y64-105 | FIX (4 px) | follows #14 |
| 16 | Field placeholder | "Find pages my site doesn't link to", tertiary | "Try “photo” or “wireless devices”" | FIX | `Toolbox.qml:340` |
| 17 | Field hint | "Plain words work", 11 tertiary, right-aligned 14 from the field edge, only while empty | missing | FIX | `Toolbox.qml:335-359`: add a child Text anchored right (rightMargin 14, caption, textTertiary, `visible: !query.text`) and `rightPadding: 120` |
| 18 | Field icon | magnifier x253-265, y74-87 (15 in from field edge), secondary | x251-264 (13 in) | FIX (minor) | `Toolbox.qml:344` `x: 14` |
| 19 | Carry-on card | accent.soft card y120-206 (86): "Carry on: Web apps, step 3 of 8" 12 secondary; "Find pages a site doesn't link to" 15 semibold; "Open step 3" primary on the right; accent progress bar on a line.strong track | intro card "Learn one tool at a time" + sentence, accent.soft, y121-188 | filed (#24) | `Toolbox.qml:381-399` |
| 20 | Path entry row | none (the carry-on card opens the path) | extra raised row "Web apps, step by step / Eight steps · Choose how much help you want", y204-257 | filed (#24) | `Toolbox.qml:400-408` goes once the carry-on card exists |
| 21 | Section heading | "Good next tools for you", 15 semibold, y228-242 | "Tools to start with" (15 semibold) | filed (#24) | `Toolbox.qml:409` (wording follows the personal list) |
| 22 | Level legend | Right of the heading: "• Starting  •• Working  ••• Advanced". 5 px dots + 12 secondary words, x663-904 | missing | FIX | `Toolbox.qml:409`: RowLayout { Heading; Item { fillWidth }; 3 x (Dots { level: n }; Words { label, textSecondary }) } |
| 23 | Card grid | 3 columns 215 wide, gap ~11, rows y255-352 / 362-458, corner 10, raised | 216 wide, gap 10, corner 10 | match | |
| 24 | Card top padding | name cap 14 below the card top | 16 below | FIX (minor) | `Toolbox.qml:443` `y: 12`, `:424` `+ 26` |
| 25 | Card type | name 13 medium; description 12 secondary, line pitch 16; third line 11 | same | match | |
| 26 | Card third line | "Used 2 times" (green) / "New to you" (tertiary) | difficulty word ("First steps") in accent | filed (#24) | `Toolbox.qml:451-456` |
| 27 | Featured tools | ffuf, Burp Suite, Wireshark, Nuclei, sqlmap, Ghidra (chosen for the person) | ExifTool, hashdeep, rfkill, sqlitebrowser, ClamAV, Binwalk (fixed) | filed (#24) | `desk/tigershell/areas/tools.py:14` |
| 28 | Empty level dots | 5 px, gap 3; filled accent; empty very faint (#2e306d on #1a2462, about line.hairline) | empty dots use line.strong and are clearly visible | FIX | `Toolbox.qml:206` → `Kit.Theme.lineHairline` |
| 29 | Note under cards | "Levels only sort the list. Nothing is locked." 12 secondary (229 px) | 13 (247 px) | FIX | `Toolbox.qml:461-465`: add `font.pixelSize: Kit.Theme.label` |
| 30 | Right panel top | "You know 14 tools" 15 semibold (cap y26), "A tool counts once you have used it without help." 12 secondary, six job rows (12 primary + "6 of 8"/"Not started" 11 tertiary + 3 px bar), pitch 40 | "This session", "0 questions answered", the 6 featured tools again with book icons, pitch 38 | filed (#24) | `Toolbox.qml:565-581` |
| 31 | Right panel bottom | "Practice sites included" 12 semibold + "Broken on purpose, and shut off from your network. Learn there first." 12 secondary, last line ends y629 | "Before you start" 13 DemiBold + "Use copies of your own files. You decide when to press Enter in Terminal." 13 secondary | FIX | `Toolbox.qml:583-588`: design wording and `font.pixelSize: Kit.Theme.label` on both |
| 32 | Right panel inset | x950 (20), heading cap y26 | x950, cap y24 | match (2 px) | |
| 33 | Title bar | "Toolbox" | "Toolbox" (outside the grab) | match | |

## 2.2 Recipe (design theme: Monsoon, compared with: 1440x900-100-monsoon-toolbox-recipe.png)
| # | Region | Design (measured) | Ours (measured) | Verdict | Fix (file:line, value) |
|---|---|---|---|---|---|
| 1 | Window | Recipe drawn in a smaller window: body 1120 x 548 | Page inside the 1180 x 654 Toolbox window | decision needed | Keep the shared Toolbox window unless recipes become their own window |
| 2 | Sidebar width | 232 | 264 | FIX | `Recipes.qml:138` `232 * Kit.Theme.scale` |
| 3 | Sidebar top | First group caption "On my network" at y25; no back row | "← Toolbox" row y12-44, first caption at y62 | FIX | `Recipes.qml:143-149`: remove. Escape already goes back (`Toolbox.qml:163`) |
| 4 | Sidebar bottom | nothing | "Network permission" button with shield, y616-643 | FIX | `Recipes.qml:175-184`: remove. The switch stays in the scope card |
| 5 | Group captions | 11 tertiary, x19; about 37 px from the last row to the next caption | same (header rows `rowHeight + 12` = 38) | match | |
| 6 | Group name | "Practice lab" | "Practice" | FIX | `desk/tigershell/recipes.py:12` → "Practice lab" |
| 7 | Recipe row type | 13 px ("Copy a drive exactly" 119 px wide) | 12 px (110 px) | FIX | `Recipes.qml:165` `typeSize: enabled ? Kit.Theme.body : Kit.Theme.caption` |
| 8 | Recipe row icons | One icon per recipe, 16 px secondary: network map, scan frame, pulse, fingerprint, drive, undo arrow, eye-slash, Wi-Fi, USB, flask | One icon per group: every Files row is file-text, every This computer row hard-drives, Websites book-open | FIX | `Recipes.qml:50-55`: use a per-card `icon` field (add to `desk/registry/recipes/*.yaml` and pass it through `recipes.py`) |
| 9 | Row box | pitch 31, selected x10-222, corner 6, text x43, icon x≈20 | pitch 31, x10-254, text x44 | match (width follows #2) | |
| 10 | Selected recipe | accent.soft #293b49 | accent.soft | match | |
| 11 | Recipe titles | No question mark: "Is this download genuine" | "Is this download genuine?", "What is inside this file?" … | decision needed | `desk/registry/recipes/*.yaml` titles |
| 12 | Order in group | By use: Is this download genuine, Copy a drive exactly, Bring back deleted files, Strip hidden details | alphabetical | decision needed | `desk/tigershell/recipes.py` card order |
| 13 | Content inset | Text starts 33 from the sidebar edge; right edge inset 32 | 30 / 30 | FIX (minor) | `Recipes.qml:200` `x: root.narrow ? 16 : 32` |
| 14 | Title | 20 semibold, cap y32-48 | cap y35-52 | FIX (minor) | `Recipes.qml:201` `y: 27` (it is `y: x` now) |
| 15 | Title to ask line | Ask cap y64, 32 below the title cap | 38 below | FIX | `Recipes.qml:215`: add `Layout.topMargin: -6` |
| 16 | Ask line | 13 secondary | 13 secondary | match | |
| 17 | Scope card | y97-133 (36), raised, corner ~8. Shield in state.ok; "192.168.1.44 is inside Home lab. You marked this network as yours on 2 Dec." 12 regular primary; "Change scope" 12 accent link on the right | 36 high, corner 6, text 12 DemiBold. With a network: name · interface, the sentence and a Switch | FIX (weight, corner) and decision needed (switch vs "Change scope") | `Recipes.qml:218` `radius: 8`; `:234` remove `font.weight: Font.DemiBold`; `:244-251` Switch. M5-04 asks for one switch; the picture shows the marked state as a sentence + link |
| 18 | Value input | Values are edited inside the command: "100" and "192.168.1.44" chips (fill ≈ #1a1f23, corner 6, code.value text) with up/down steppers | Separate "Full path to the download" caption + Field above the command | FIX | `Recipes.qml:254-276`: draw `needs` values as chips inside the command row, with steppers for numbers and choices. A free file path can stay a field |
| 19 | Command block | y151-205 (54 tall), surface.terminal, corner ~10. Text inset 19, Geist Mono 13, ~12 px between parts. sudo tertiary, program code.command, flags code.flag; the explained flag (-sV) sits on a raised chip | 36 tall, corner 6, padding 10, mono 12, single spaces | FIX | `kit/Command.qml:7-28`: add size/padding properties (font Theme.body, padding 18, radius 10) and use them in `Recipes.qml:270-276` |
| 20 | Flag rows | 3 rows, pitch 59, 1 px line.hairline between rows (y281, y340). Flag mono 13 (code.flag, sudo tertiary) at x0; title 13 primary at x169 with a 12 secondary detail under it. Only flags and sudo are explained | pitch 31, no hairlines. One 13 primary sentence at x186. Every token explained, the program too | FIX | `Recipes.qml:277-295`: `:287` width 151 (+18 spacing = 169); 1 px lineHairline between rows; second line for the detail. Needs `[token, title, detail]` parts in the recipe yaml |
| 21 | Facts | One row, y425-436, ~20 px apart: broadcast icon + "Touches one device" (state.warn); clock + "About 20 s"; undo arrow + "Nothing to undo" (secondary); 12 px | Two lines: "Touches: One local file" (warn), "Changes: Nothing · Depends on file size" (secondary) | FIX | `Recipes.qml:296-305`: one RowLayout of Kit.Icon + Words; no "Touches:" / "Changes:" labels |
| 22 | Buttons | Same row as the facts, right-aligned: Copy x864-917, Put in Terminal x926-1032, y416-444. Quiet fill = surface.hover (#20272f on the window) | Own row under the facts, left-aligned. Quiet fill surface.raised (#1c2733) | FIX | `Recipes.qml:306-311`: move into the facts row after `Item { Layout.fillWidth: true }`. `kit/Button.qml:12` quiet `surface` → `Theme.surfaceHover` (2.6 "Just run it" is #262f38, also hover) |
| 23 | Put in Terminal kind | quiet (Run is the primary) | `kind: "primary"` | decision needed | `Recipes.qml:310`: with Run left out, decide whether Put in Terminal becomes the primary |
| 24 | Run button | shown | absent | left out (table) | |
| 25 | Slate line | shown | absent | left out (table) | |
| 26 | Under the buttons | nothing apart from the Slate line | "Read the line in Terminal. You decide when to press Enter." | FIX | `Recipes.qml:312-316`: show only `root.message` |
| 27 | Try next | none | "Try next" + caret rows | decision needed | `Recipes.qml:317-328` |
| 28 | Disabled buttons, error message | – | Copy and Put in Terminal disabled; "no longer available" in accent | match (no network in the container) | |

## 2.3 Cheat-sheet (design theme: Monsoon, compared with: 1440x900-100-monsoon-cheats.png)
| # | Region | Design (measured) | Ours (measured) | Verdict | Fix (file:line, value) |
|---|---|---|---|---|---|
| 1 | Panel | 1000 x 370, 14 above the screen bottom, corner ~14, surface.menu #141a26 | 1000 x 370, #141c26, corner 14 | match | |
| 2 | Header mark | 22 px black app tile with the Terminal glyph | keyboard / terminal-window line icon | filed (#26) | `Cheats.qml:168` |
| 3 | Header name | "nmap" 15 semibold + "in Terminal" 12 tertiary | "Desk" 15 semibold; in Terminal it reads "nmap in Terminal", all 15 semibold | filed (#26) | `Cheats.qml:169-176` |
| 4 | Tabs | Centred segmented group on a raised track (x395-697, y9-37); selected tab surface.hover, others secondary | Group starts at x157, no track; selected tab filled | filed (#26) | `Cheats.qml:179-215` |
| 5 | Header right | pin icon + "Esc" key cap | raised X close button | filed (#26) | `Cheats.qml:208-214` |
| 6 | Header hairline | 1 px line.hairline, full width, y46 | none | filed (#26) | |
| 7 | Key tile row | 6 tiles fill the width with no arrows: x14-168, 177-331, 341-495, 504-658, 668-821, 831-985 (155 wide, gap 8) | ‹ › paging buttons (x14-53, x946-986) + 6 tiles 140 wide (x61-938) | decision needed | `Cheats.qml:221-226`, `:261-266`. The picture has no paging, but the keys lists hold 12-24 entries (M5-03) |
| 8 | Tile top | y61 (14 below the header line) | y52 | FIX | Follows the header (#26). Keep 14 below the hairline |
| 9 | Tile number | "1"…"6" top-right, Geist Mono 11 tertiary, 12 from the right edge | none | FIX | `Cheats.qml:242-251`: add a right-aligned Text (mono, caption, textTertiary) with `keyPage * perPage + index + 1` beside the key Flow |
| 10 | Tile padding | key caps at +12 x, +10 y | +8 x, +14 y | FIX | `Cheats.qml:240` `anchors.margins: 12; anchors.topMargin: 10` |
| 11 | Tile title | 12 primary, sits at the tile bottom (y112-122, 12 above the edge) | 12 primary straight under the keys (y101-112); wraps ("Arrange or restore / windows") | FIX | `Cheats.qml:252`: put `Item { Layout.fillHeight: true }` before the title |
| 12 | Key caps | 20 tall, mono 11, fill ≈ #2c3642, corner 4, gap 4 | 21 tall, #2e3944, gap 3-4 | match | |
| 13 | Tile corner | ~8 | 10 | FIX (minor) | `Cheats.qml:237` `radius: 8` |
| 14 | Command rows | 5 rows, 34 tall, no gap, x14-985. Command mono 12 at +13; description 12 at x374 (fixed 360 column) | Rows ≥36 tall, spacing 3, command at +8, two flexible columns (300 : 395) | FIX | `Cheats.qml:320` `spacing: 0`; `:332` `Math.max(34, …)`; `:340` `x: 12`; `:347` `Layout.preferredWidth: 348`, `Layout.fillWidth: false` |
| 15 | Row corner | ~6 | 8 | FIX | `Cheats.qml:333` `radius: 6` |
| 16 | Current row | accent.soft #283847; its description turns text.primary | accent.soft; description stays secondary | FIX | `Cheats.qml:359` `color: row.ListView.isCurrentItem ? Kit.Theme.textPrimary : Kit.Theme.textSecondary` |
| 17 | Row action | "Put in Terminal" 12 accent text with no fill + "Enter" key cap, on the current row | Filled quiet button "Put in Terminal", no key cap; also shows on hover | FIX | `Cheats.qml:363-369`: `kind: "link"`; add `Kit.Key { text: "Enter" }` after it |
| 18 | Command colours | program code.command, flags code.flag, <values> code.value | `Kit.Theme.command()` | match | |
| 19 | Footer hairline | 1 px line.hairline, full width, y333 | none | FIX | `Cheats.qml:379`: add a 1 px lineHairline Rectangle above the footer with `Layout.leftMargin: -14; Layout.rightMargin: -14` |
| 20 | Footer text | "Enter puts the line in the terminal. It never runs by itself." 12 tertiary, x17, y347-357 (304 px) | "Enter puts the line in Terminal. It never runs by itself." 11 secondary, x15, y344-353 | FIX | `Cheats.qml:384-386`: design wording, `Kit.Theme.label`, `Kit.Theme.textTertiary` |
| 21 | Credit | "From tldr-pages, CC BY 4.0" 11 tertiary, ends x982 | 11 secondary, ends x984 | FIX | `Cheats.qml:388` `color: Kit.Theme.textTertiary` |
| 22 | Desk hint | – (Terminal sheet) | "Use the arrows to see more keys. Open Terminal for command examples." | match (Desk sheet, not in the picture) | |

## 2.6 Find a tool (design theme: Monsoon, compared with: 1440x900-100-monsoon-toolbox-find.png and -toolbox-tool.png)
| # | Region | Design (measured) | Ours (measured) | Verdict | Fix (file:line, value) |
|---|---|---|---|---|---|
| 1 | The picture's query | "find pages my site doesn't link to" → "Five tools do this. Start with ffuf." with ffuf, gobuster, feroxbuster, dirsearch, wfuzz | "No tools found / Use fewer words or choose a different job." | FIX (contract) | `handover/02-CONTRACTS.md:326` requires every word to match, and "my" is in no tool's text. Change the rule to ignore common short words (my, a, the, to, it, of, on, in, for…) in `Toolbox.qml:90-95` and the website's search. dirsearch is not in `docs/data/tools.json` |
| 2 | Sidebar | Learn, Find a tool (selected, hover fill #252e37), By job… | Four nav rows, 13 primary, accent fill #253442 | FIX | see 2.1 #5-#7 |
| 3 | Search field | x238-865, y22-63, raised #1d2733; query 13 primary; icon x253 | y24-65; icon x251 | FIX (2 px) | `Toolbox.qml:324` `Layout.topMargin: 22`; `:344` `x: 14` |
| 4 | Headline | "Five tools do this. Start with ffuf." 20 semibold, cap y85 | cap y86 ("One match: ffuf" in the tool grab) | match | wording comes from `Toolbox.qml:143-150` |
| 5 | Headline to subline | Subline cap y113 (28 below the headline cap) | y124 (38 below) | FIX | `Toolbox.qml:469`: add `Layout.topMargin: -10` |
| 6 | Subline wording | "They all guess page names from a list. Here is how they differ." 13 secondary | "Best matches first", or the job question | decision needed | Needs a line per group of results in the data (`Toolbox.qml:473-475`) |
| 7 | Result rows | 58 tall, gap 8, x238-866, corner 10, raised; selected accent.soft #243443; first row top y144 | 58, gap 8, corner 10; first row y151 (follows #5) | match | |
| 8 | Row columns | name x252 (13); second column x352: line 1 13 primary, line 2 12 secondary; dots; label right-aligned at 852 | same x positions | match | |
| 9 | Row content | line 1 = its strength ("Fast, and works on almost any part of an address"); line 2 = its catch ("You choose the word list") | line 1 = does ("Finds pages a site doesn't link to, by trying names from a list."); line 2 = "Gobuster: Simpler options, the same job." | decision needed (data) | M5-02 asks for "what is good about it, what isn't". Add `good` / `catch` to `docs/data/tools.json` and read them at `Toolbox.qml:528`, `:536` |
| 10 | Row right label | First row "Start here" 12 accent; others "2 recipes" / "1 recipe" 12 tertiary | Difficulty word ("First steps") in tertiary; "Missing" (container) | FIX | `Toolbox.qml:544-545`: show the number of recipe cards that use the tool (count in `desk/tigershell/areas/tools.py`) |
| 11 | Dots to label gap | 19 | 15 | FIX (minor) | `Toolbox.qml:543`: add `Layout.leftMargin: 4` |
| 12 | Empty dots | faint (#2b3541 on #1c2733) | line.strong (#3b4550) | FIX | `Toolbox.qml:206` (as 2.1 #28) |
| 13 | Row text block | y160-185 (26), line 2 right under line 1 | y165-194 (30) | FIX (minor) | `Toolbox.qml:525` `spacing: 0` |
| 14 | Detail panel | x890-1180 (290), sidebar fill | 290, sidebar fill | match | |
| 15 | Detail inset | content x910 (20); title cap y27 | x908 (18); cap y24 | FIX | `ToolDetail.qml:66` `anchors.margins: 20; anchors.topMargin: 21` |
| 16 | Title row | "ffuf" 20 semibold (33 px wide) + level dots right-aligned at x≈1140-1160 | title only (34 px wide) | FIX | `ToolDetail.qml:88-92`: RowLayout { title; Item { fillWidth }; Dots { level } }. Move Dots from `Toolbox.qml:194-209` into the kit |
| 17 | Status line | none | "First steps · Missing from this system" (or "· Installed" / "· Installation unknown"), 12 secondary | FIX | `ToolDetail.qml:93-96`: drop the difficulty word, since the dots show it. Show the line only when the tool is missing |
| 18 | Description | 13 text.secondary, 2 lines y58-87 | 13 text.primary | FIX | `ToolDetail.qml:97` `color: Kit.Theme.textSecondary` |
| 19 | Learn it | After the command and parts, beside the second button (y268-295); no icon | Straight under the description, alone, with a book-open icon | FIX | `ToolDetail.qml:99-108` + `:192-198`: one RowLayout after the parts; remove `glyph` (`:102`, `:196`) |
| 20 | Second button | "Just run it", quiet, fill #262f38 (surface.hover) | "Put in Terminal" with terminal icon, raised fill | match on wording (the M5-02 brief says Put in Terminal and AGENTS.md bans "just"); FIX icon and fill | `ToolDetail.qml:196` remove glyph; `kit/Button.qml:12` (see 2.2 #22) |
| 21 | "First command" heading | none | "First command" 13 semibold | FIX | `ToolDetail.qml:163-168`: remove |
| 22 | Command block | 250 x 68 at y108, surface.terminal, corner ~10, mono 12, coloured by part; the long line breaks after the list with a 2-space indent and a 26 px line pitch | Kit.Command corner 6, wraps at the edge with ~16 px pitch. ffuf has no reviewed example, so no command shows | FIX + data | `kit/Command.qml:24` `radius: 10`; add ffuf to `docs/data/tool-examples.json` |
| 23 | Parts | Two columns: flag mono 12 in code.flag at x910, explanation 12 secondary at x935, ~28 px apart | Stacked: flag mono 12 in accent, explanation underneath | FIX | `ToolDetail.qml:176-191`: RowLayout (flag `Layout.preferredWidth: 25`, `color: Kit.Theme.codeFlag`) |
| 24 | Hint under buttons | none | "The line stays editable until you press Enter." / "This entry has a description and comparison only." | FIX | `ToolDetail.qml:199-202`: show only `root.message` |
| 25 | After this | Pinned to the panel bottom: "After this" 12 semibold (y583) + one 12 secondary sentence ("feroxbuster, which goes into folders by itself. Then Burp Suite, to look at what you found."), last line ends y629 | In the flow at y370: "After this" 13 semibold + an arrow button per tool, each with its reason | FIX | `ToolDetail.qml:203-222`: add `Item { Layout.fillHeight: true }` before it (column at least the panel height), `font.pixelSize: Kit.Theme.label`, one sentence with tool names as accent links |
| 26 | Question state | – (the picture shows the normal state) | "Close question", "Which description fits Gobuster?", two options | match (state of the grab) | |
| 27 | Title bar | "Toolbox" + "Find a tool" in secondary | always "Toolbox" (outside the grab) | FIX | `Toolbox.qml:10`: set the title from the page ("Find a tool", "Web apps"). Check how the frame draws the second part |

## 2.7 Learning path (design theme: Monsoon, compared with: 1440x900-100-monsoon-toolbox-path.png)
| # | Region | Design (measured) | Ours (measured) | Verdict | Fix (file:line, value) |
|---|---|---|---|---|---|
| 1 | Columns | sidebar 214 + steps 214-840 + help panel 840-1180 (340) | sidebar + steps 214-775 + panel 775-1180 (405) | FIX | `LearningPath.qml:169` `Math.min(root.width * .51, 340 * Kit.Theme.scale)` |
| 2 | Top buttons | none; the title is first | "← Learn" and "Practice sites" buttons, y24-52 | FIX | `LearningPath.qml:120-126`: remove. Sidebar Learn and Escape go back |
| 3 | Title | "Web apps, from first look to your own checks", 20 semibold, cap y27 | "Web apps, from a first look to a report", cap y70 | FIX | `desk/registry/paths/web-apps.yaml:2`; position follows #2 |
| 4 | Line | "Every step runs on a practice site on this stick, never on someone else's." 13 secondary, one line, cap y56 (29 below the title cap) | "Practise on the site on this stick. Use made-up details and leave passwords out of your notes." 2 lines, 35 below | FIX | `web-apps.yaml:3`; `LearningPath.qml:132` `Layout.topMargin: -6` |
| 5 | Step list start | first row y85 | y148 | FIX | follows #2-#4 |
| 6 | Step rows | One line, 44 tall, pitch 47, x238-815 | Two lines, 48 tall, pitch 51, x238-751 | FIX | `LearningPath.qml:150` `Kit.Theme.listHeight + 2` |
| 7 | Step marker | Number 12 at x250 (current step accent, others tertiary); a known step shows a check in state.ok; title at x270 | "1. " inside the title text; check only when known, in the default glyph colour | FIX | `LearningPath.qml:152-153`: number as its own Text; check tint `stateOk` |
| 8 | Step text | Title 13 primary + tool 12 tertiary on the same line, 8 px after ("Find pages it doesn't link to  ffuf") | Title on line 1, tool on line 2 (11 secondary) | FIX | `LearningPath.qml:146-162`: own row delegate (Kit.Row has no inline detail) |
| 9 | Step right side | level dots (accent / faint) | "0/2" (11 tertiary) | FIX | `LearningPath.qml:156`: needs a `level` per step in web-apps.yaml. The 0/2 progress is #24 data |
| 10 | Current step | accent.soft #243443, x238-815 | accent.soft #253442 | match | |
| 11 | Step content | Browser, WhatWeb, ffuf, Burp Suite, sqlmap, Nuclei, Nuclei, Slate (as the M5-05 brief) | Seven Browser steps + Slate, with other titles ("Find a page missing from a menu", "Change a form before sending it", "Write your own keyboard check"…) | decision needed | `desk/registry/paths/web-apps.yaml:4-76`. No note in the repo says why it differs from M5-05 |
| 12 | Footer | "Finish a step twice without help and it counts as known." 12 secondary, y619-629 | "0 of 8 known. Finish a step twice on your own to mark it known." y616-627 | FIX | `LearningPath.qml:164` wording. The count is #24 data |
| 13 | Panel heading | "The help fades as you learn" 15 semibold (cap y26, x860) + "Same recipe, three amounts of help. Change it any time." 12 secondary, 2 lines | "Step 1 · Browser" 12, step title 15 semibold, goal 13, address in mono | FIX | `LearningPath.qml:191-194` |
| 14 | Help cards | Three cards 300 wide, gap 12, corner 10, padding 14. Guided y90-216 in accent.soft with "You are here" 12 accent on the right; With gaps y228-337 and On your own y350-475 in raised. Each card: title 13 medium, one 12 secondary sentence, its own terminal block (34 tall, corner 6, mono 12) | Three Kit.Rows 48 tall (check on the chosen one, help as caption) + one shared example block | FIX | `LearningPath.qml:196-227`: a Repeater of cards, each with its own sample line |
| 15 | Help words | "The command is written for you, with every part explained." / "You fill in the parts that matter." / "You write it. It is checked before it runs, and tells you what you missed." | "Read a complete example." / "Replace each blank with a word." / "Write a line in your own words." | FIX | `LearningPath.qml:25-29` |
| 16 | Sample colours | Coloured by part (ffuf code.command, -w code.flag…); blanks "____" in state.warn; On your own is an empty block with "~" | Whole sample in code.command, blanks too | FIX | `LearningPath.qml:217-226`: use `Kit.Theme.command()`, colour "____" with `stateWarn` |
| 17 | Primary action | "Start step 3" primary, pinned bottom-left of the panel (x859-950, y603-632) | "Try with gaps" primary + "Next step" quiet in the flow at y491-518 | FIX + decision needed | `LearningPath.qml:246-274`. The picture starts the step from a pinned button and does not show where the answer field goes |
| 18 | Lesson body | none (no goal, address, hint, answer field or "Toolbox checks words only…") | all of these | decision needed | `LearningPath.qml:193-245` |
| 19 | Sidebar | Learn selected with hover fill, two nav rows | as 2.1 #5-#7 | FIX | see 2.1 |
| 20 | Title bar | "Toolbox" + "Web apps" | "Toolbox" | FIX | `Toolbox.qml:10` (see 2.6 #27) |

## Shared kit changes found in this group
- `kit/Row.qml:32`: the selected fill needs to be configurable. Sidebar navigation uses surface.hover; recipe and step lists keep accent.soft.
- `kit/Button.qml:12`: in the pictures the quiet button fill is surface.hover, a neutral white tint: 2.2 #20272f on the window, 2.6 #262f38 on the sidebar. Ours uses surface.raised. Check with the other groups before changing it.
- `kit/Command.qml:24,28`: command blocks in 2.2 and 2.6 have corner ~10. The recipe command uses mono 13 with 18 px padding; the tool detail uses mono 12.
- Toolbox `Dots` (`Toolbox.qml:194-209`): empty dots should be line.hairline. Move Dots to the kit so the tool detail (2.6) and the step list (2.7) can use them.

## Top 10 most visible differences in this group
1. **2.6 search returns nothing for the picture's own query.** "find pages my site doesn't link to" shows "No tools found" instead of five tools, because the search contract requires every word ("my" matches nothing). Fix: `handover/02-CONTRACTS.md:326`, `Toolbox.qml:95`.
2. **2.7 help panel is a different screen.** Ours is a lesson form 405 wide. The picture is 340 wide: "The help fades as you learn" with three cards, each with its own coloured sample (blanks in state.warn), and "Start step 3" pinned at the bottom.
3. **2.7 step list differs.** Ours has two-line rows with "1." and "0/2"; the picture has one line with a number or a check, the tool name inline and level dots. Ours also adds "← Learn" / "Practice sites" buttons that push everything 43 px down. The path title, line and steps differ from the picture and the M5-05 brief.
4. **2.2 recipe body is laid out differently.** Values sit in a separate field instead of chips with steppers inside a 54 px mono-13 command. Flag rows are single lines with no title/detail and no hairlines. Facts are two plain lines with buttons on their own row, instead of one icon row with the buttons on the right.
5. **2.6 tool detail panel.** No level dots by the title. An extra "First steps · Missing…" line. The description is primary instead of secondary. Parts are stacked in accent instead of two columns in code.flag. "Learn it" sits alone above the command with an icon. "After this" is buttons in the flow instead of one sentence pinned to the bottom.
6. **Toolbox sidebar (2.1, 2.6, 2.7).** The extra "Recipe cards" and "Practice sites" rows push the job list down 62 px. Nav labels are 13 primary instead of 12 secondary. The selected row has an accent tint instead of the neutral hover tint. Job names and count (15 vs 13) and the footer wording differ.
7. **2.3 key tiles.** Paging arrows make the tiles 140 wide instead of six 155 px tiles filling the width. The 1-6 numbers are missing, and titles sit under the keys instead of at the tile bottom. There are no hairlines under the header or above the footer. The footer is 11 secondary with different wording instead of 12 tertiary. (The header itself is filed as #26.)
8. **2.1 Learn page fixed parts.** The "• Starting •• Working ••• Advanced" legend is missing. The field shows the wrong placeholder and lacks the "Plain words work" hint. There is an extra "Web apps, step by step" row. The note is 13 instead of 12, and empty level dots are drawn too strong. The bottom note reads "Before you start…" instead of "Practice sites included…". (Progress data is filed as #24.)
9. **2.2 recipe sidebar.** It has a "← Toolbox" row and a "Network permission" button that the picture doesn't have. It uses one icon per group instead of one per recipe. It is 264 wide instead of 232, recipe titles are 12 instead of 13, and the group reads "Practice" instead of "Practice lab".
10. **2.6 result rows.** The right label shows the difficulty instead of "Start here" / "N recipes". Line 2 shows a comparison instead of the tool's catch. The subline sits 10 px too far below the headline, so all rows are 7 px low.
