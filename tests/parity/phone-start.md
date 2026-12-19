# phone-start

> Measured on 20 December 2026 from the pictures named in each heading, taken before the fixes listed
> under "Fixed in round 6" in `tests/PARITY.md`. `tiger-plasma\` is the output of a `PLASMA_SHOTS` run,
> `tiger-themes\` of a `THEME_SHOTS` run and `tiger-start\` of `tests/start-menu-shot.sh`. Line numbers
> are from that day; search for the quoted code if they have moved.

All measurements are in px at 1440 x 900. Design pictures are JPEG, so fills are matched to the nearest token. Text sizes come from string widths, checked against Geist rendered at known sizes: Figma draws about 3.5% narrower than Qt or PIL. "Card +x" means "from the card's left edge".

Window-only grabs have no title bar. The design content area starts under the 36 px title bar:
- 7.1: x 180, y 140, 1080 x 628
- 7.2: x 180, y 148
- 7.3: x 290, y 219, 860 x 452

Our phone grab is 860 x 452. It matches the 7.3 content rectangle to the pixel, so 7.3 is compared 1:1. The container has no phone, so both `phone` and `phone-pair` show the unpaired page. For 7.1, only the left column (picture, status line) can be measured. The paired-only parts (switch rows, drop zone, right column) are checked against the source and marked "from source".

Owner decision, noted once: the four browsing tabs (Photos, Files, Messages, Notices) are not built. Neither are the "Moving now" transfer list, the "2 chosen" count, or Arrivals as a tab of the Phone window. Rows that depend on that change are marked "decision (tabs)".

---

## 7.1 Phone (design theme: monsoon, compared with: tiger-themes/1440x900-100-monsoon-phone.png + Phone.qml)

| # | Region | Design (measured) | Ours (measured) | Verdict | Fix (file:line, value) |
|---|---|---|---|---|---|
| 1 | Window size | 1080 x 628 content, title "Tanzir's phone" | paired size in code is 1080 x 628, title = phone name (Phone.qml:12-15) | match | – |
| 2 | Left column | 280 wide, surface.sidebar #151d28; right column #10171f | 280 when paired (Phone.qml:139); shot (unpaired) 330, #151e28 / #10171f | match | – |
| 3 | Phone picture size | 132 x 272 at column +74, 22 below the content top | 132 x 272; y = 2 + 20 margin = 22 when paired | match | – |
| 4 | Phone picture corner | about 22 | ring radius 34 − 12 = 22 | match | – |
| 5 | Phone picture brightness | no dim: average of the lower picture #6c8a75 | 18% black overlay: same area #58705f (every channel × 0.82), so the picture looks grey and dull | FIX | Phone.qml:171 `opacity: 0` (or delete the dim Rectangle at :168-172). The design keeps the white clock readable without it |
| 6 | Clock size | "17:46" digits 16 px tall (cap): about 22 semibold, white | "21:36" digits 14 px tall: 20 semibold (Phone.qml:196) | FIX | Phone.qml:196 `font.pixelSize: 22` |
| 7 | Clock position | cap top 40 below the phone top | cap top 40 below the phone top (y: 34) | match | With size 22, use Phone.qml:187 `y: 33` to keep cap top at 40 |
| 8 | Date under clock | "Sat 19 Dec", 11, cap 8, 10 px under the clock digits (cap-to-cap pitch 25) | 11, cap 8, 14 px under the digits (pitch 27) | FIX | Phone.qml:188 `spacing: 1` |
| 9 | Status line | green dot 6 (state.ok) + "Near, 82%", 12 primary, centred, cap top 313 (20 under the phone) | dot 6 state.ok, 12 primary, centred; the word is "Here" | FIX | Phone.qml:221 `"Near"` instead of `"Here"` (keep "Away") |
| 10 | Status → link line | "Linked over Bluetooth and Wi-Fi", 11 secondary, cap-to-cap 19 | 11 secondary, same wording; cap-to-cap 26 (desk-name line in the shot, same layout) | FIX | Phone.qml:230 Detail `Layout.topMargin: -7` (column spacing 10 at :152 is too loose here) |
| 11 | Link line → first switch row | 36 cap-to-cap | from source: bottomMargin 8 + spacing 10, about 32 | match (±4) | – |
| 12 | Switch row layout | pitch 42; icon 16 (ink 14) secondary at x 20; label 12 primary at x 45; caption 11 secondary at x 45; label-to-caption cap pitch 15 | from source: icon 16 textSecondary at 20, text at 46, 12 / 11, inner spacing 2 (pitch about 17), row pitch about 41 | FIX (small) | Phone.qml:250 `spacing: 0` |
| 13 | Switch | 30 x 18 track at x 230-259 (20 from the right); on: accent track, knob accent.on 14 on the right; off: line.strong track (#3f464f), near-white knob on the left | Kit.Switch 30 x 18, same colours (Switch.qml:13-24), right edge 260 | match | – |
| 14 | Switch list | Trackpad and keyboard · Be my microphone · Share what I copy · Use its internet ("When Wi-Fi drops") · Be my screen ("Only if no monitor is found") | Trackpad and keyboard · Be my microphone · Share what I copy · Files · Notices · Quick commands (Phone.qml:28-35) | decision needed | "Be my screen" is left out (table, L03). "Use its internet" is not in M7-02. Files, Notices and Quick commands follow the M7-02 brief. The owner should choose the list, since Files and Notices may become tabs |
| 15 | Switch icons | keyboard, microphone, arrows-clockwise, broadcast, monitor | keyboard, microphone, arrows-clockwise, folder, bell, device-mobile | decision needed | Follows #14 |
| 16 | Right column | tabs Photos / Files / Messages / Notices (28 high, chosen = surface.hover #21272f), "2 chosen", photo grid, "Moving now" list with progress | title "Your phone", Ring phone, Make main phone, Arrivals, Forget phone, "Phones" list (Phone.qml:283, 325-425) | decision (tabs) | Built after the tabs decision; not counted here |
| 17 | Drop zone | 752 x 72, accent.soft (#243443), corner 12; one centred line, download glyph + "Drop files here to send them. Or drag them onto the phone in the dock.", 13 primary | from source: accent.soft, corner 10, padding 16; "Drop files here to send them to <name>." plus a **Choose files…** button below | FIX | Phone.qml:347 `radius: 12`. Phone.qml:363-364: put a `download-simple` glyph before the text. Text: `"Drop files here to send them. Or drag them onto the phone in the dock."` The button may stay (decision) |
| 18 | Window frame / outlines | none | none | match | – |

## 7.2 Arrivals (design theme: monsoon, compared with: tiger-themes/1440x900-100-monsoon-arrivals.png + Arrivals.qml)

Our Arrivals is a separate 890 x 600 window, and the container has no files. Only the tabs, status text and empty state can be measured. Rows, chips, buttons and the rule card are checked from source against the design numbers. Design coordinates are given from the panel's list edge, x 484.

| # | Region | Design (measured) | Ours (measured) | Verdict | Fix (file:line, value) |
|---|---|---|---|---|---|
| 1 | Where it lives | a tab inside the Phone window; panel inset 24 | own window 890 x 600, margins 20 (Arrivals.qml:12-13, 130) | decision (tabs) | – |
| 2 | Tabs | Arrivals · Photos · Files · Messages; 28 high, 12 text, chosen = surface.hover #1e252d; "Arrivals" tab 67 wide | Arrivals · Rules; 28 high, 12, chosen #21272f, "Arrivals" tab 63 wide | decision (tabs) + FIX | The "Rules" tab has no counterpart: the rule sits inline as a card (#14). Drop it once the card exists (Arrivals.qml:135) |
| 3 | Top-right status | `shield-check` glyph 11 in state.ok green, then "214 files kept on both, checked 17:31", 12 secondary; right-aligned at the list edge | "0 confirmed on both", 12 secondary, no glyph | FIX | Arrivals.qml:137-141: add `Kit.Icon { name: "shield-check"; tint: Kit.Theme.stateOk; edge: 14 }` before the text. Text: `n + " files kept on both, checked " + hh:mm` (time of the last receipt check) |
| 4 | Expanded card | 752 x 104, surface.raised #1d2733, corner about 10, padding 16 left/right and 12 top/bottom | Rectangle surface.raised, radius 12, padding 16 on all sides (Arrivals.qml:173-179) | FIX (small) | Arrivals.qml:174 `radius: 10`. Arrivals.qml:173 `+ (expanded ? 24 : 6)` (12 top and bottom) |
| 5 | Card icon | 38 x 38 tile (raised + 4% white, #252f3b), corner 8, `file-text` glyph 16 secondary, at card +16, +12 | a bare 16 glyph (Kit.Row inset 10) | FIX | Arrivals.qml:182: when `entry.expanded`, show a 38 x 38 Rectangle radius 8 colour `Qt.alpha(Kit.Theme.textPrimary, .04)` with the glyph centred (Kit.Row `tile` is only 26) |
| 6 | Card title / detail | "Lease agreement.pdf" 13 primary at card +67; "Landed on your phone from WhatsApp, just now. 2.4 MB" 12 secondary | title 12 (typeSize label), detail 11 caption | FIX | Arrivals.qml:185 `typeSize: entry.expanded ? Kit.Theme.body : Kit.Theme.label`. The detail needs a size property on Kit.Row (Row.qml:77 hard-codes caption) |
| 7 | Extra status sentence in the card | none: buttons follow the header directly (12 below) | "The phone confirmed the same fingerprint." / "No matching receipt…" line, 12 secondary (Arrivals.qml:198-207) | FIX | Remove, or show it only after "Check it" (as `root.note`) |
| 8 | Card buttons | Keep on both (primary accent #8fc1f0, 98 x 28) · Move to stick · Open here · Check it · Strip hidden details; quiet buttons are surface.hover on raised (#2c3640); gap 8; corner 6 | Keep on both / Send to phone (primary) · Offer for 5 minutes · Open here · Check it · Remove from here; quiet fill surfaceHover; gap 8 | decision needed | "Move to stick" and "Strip hidden details" are not in M7-03. "Offer for 5 minutes" and "Remove from here" are not in the picture. Colours and sizes match |
| 9 | Chips in the card | "● Phone" on: accent.soft on raised (#2d3f53); "● Stick" off: surface.hover on raised (#2c3640), tertiary text; 19-20 high, full pill, right-aligned and centred on the header | Mark: here = accentSoft, not here = surfaceSidebar (darker than the card) | FIX | Arrivals.qml:100 `color: here ? Kit.Theme.accentSoft : Kit.Theme.surfaceHover` |
| 10 | Chip shape and dot | 18 high, radius 9; filled dot 5 px (accent when here, grey when not), 6 px gap; text 11; padding 8 left, 10 right | about 22 high (caption + 8), radius 10; text glyphs "● " / "○ " in the text colour (hollow ring when absent, primary dot when present) | FIX | Arrivals.qml:99 `implicitHeight: 18`, :97 `radius: 9`. Replace the text glyph (:106) with a 5 x 5 Rectangle `radius: 2.5`, colour `here ? Kit.Theme.accentBase : Kit.Theme.textTertiary`, 6 before the label. Paddings 8 / 10 |
| 11 | Collapsed rows | no fill; pitch 48; glyph 16 at list +12; name 12 primary at +41; detail 11 secondary | from source: Kit.Row height 42 + 6 = 48 pitch; glyph at +10, text at +34 (inset 10, gap 8); name 12, detail 11 | FIX | Arrivals.qml:182 Kit.Row `inset: 12`. Add a `gap` property to Row.qml:44 (`spacing: row.tile ? 12 : row.gap`, default 8) and use `gap: 13` here |
| 12 | Row glyph choice | `download-simple` for browser downloads, `image` for photos and screenshots, `file-text` for documents | image or file-text only (Arrivals.qml:184) | FIX (small) | Arrivals.qml:184: `download-simple` when the row came from Downloads |
| 13 | Row detail wording | "Landed on the stick from Browser, 17:30" (time only for today, no size) | "Landed on the stick, 19 Dec, 17:30. 2.4 MB" | FIX | Arrivals.qml:187-188: `"Landed on the " + source + (app ? " from " + app : "") + ", " + (today ? "hh:mm" : "d MMM, hh:mm")`. Show the size only in the expanded card |
| 14 | Trailing action per row | after the chips (gap about 25): quiet button "Copy to phone" / "Keep on both" (12, 28 high, surface.hover #222931, 8 from the right edge), or "On both" as 12 state.ok text | nothing: actions show only when the row is expanded | FIX | Arrivals.qml:181-197: add a Kit.Button `surface: Kit.Theme.surfaceHover` after the Marks, shown when not expanded. When `phone && stick`, show a Text "On both" `color: Kit.Theme.stateOk` instead |
| 15 | "Copy to phone" wording | "Copy to phone" | "Send to phone" (Arrivals.qml:217, arrivals.py:253) | decision needed | The picture says Copy; M7-03 says Send |
| 16 | Rule card | inline below the list, 752 x 78, surface.raised, corner 12, padding 14; "Do it every time" 12-13 primary at +14,+15; switch 30 x 18 on the right | a separate "Rules" page: intro sentence, Flow of combos, **Save rule** primary, "Saving puts the rule first…", then a list of rules with **Remove rule** (Arrivals.qml:259-321) | FIX / decision | Show the first rule as the design card under the list. The switch enables or disables it in place of Save. Keeping several rules is a decision: M7-03 allows a list |
| 17 | Rule sentence words | "When" and "then" in accent (#8fc1f0), "lands on" in secondary; 12-13 | "When" and "lands on the" in primary 13; no "then" | FIX | Arrivals.qml:280 `color: Kit.Theme.accentBase`; :282 text `"lands on"`, `color: Kit.Theme.textSecondary`; add Label `"then"` accentBase before `outcome` |
| 18 | Rule combos | 28 high, fill surface.hover on raised (#29333f), corner 6; leading glyph 12-14 (image / link-simple / usb); text 12-13 primary; `caret-down` 6 wide in tertiary, 9 from the right | Basic ComboBox, 32 high (rowHeight + 6), fill surfaceRaised (same as the card, so invisible on it), Basic double-arrow indicator, no glyph | FIX | Arrivals.qml:115 `implicitHeight: 28`; :124 `Kit.Theme.surfaceHover`; add `indicator: Kit.Icon { name: "caret-down"; edge: 12; tint: Kit.Theme.textTertiary; x: choice.width - width - 9; anchors.verticalCenter: parent.verticalCenter }` and a leading Kit.Icon in `contentItem` |
| 19 | Rule option words | "A photo or PDF", "My phone", "Keep a copy on the stick" (capital first letter) | kinds from data, "phone" / "stick", "ask me" / "do nothing" / "keep a copy on the …" (Arrivals.qml:283, 287) | FIX | Arrivals.qml:283 model `["My phone", "The stick"]`; :287 `["Ask me", "Do nothing", "Keep a copy on the " + …]` (map back to the lower-case values on save) |
| 20 | Empty state | – (not shown) | "New downloads and files from your phone will appear here.", 13 secondary, centred | match (ours only) | – |
| 21 | Notice for a new arrival | dark card centred under the island: 412 x 58 at y 40, #08080a, corner about 18; icon tile 33 x 30 #1f2024; title = file name, 13 primary; "On your phone, from WhatsApp", 12 grey; pill buttons "Keep on both" (white fill, dark text, 98 x 30) and "Open" (#1e1f23) | Plasma's own notification popup (Desk.qml:37: "Notifications are handled by Plasma"). Title "Received from the phone" / "Landed on the phone", body = file name, buttons Open · Keep on both · Show (arrivals.py:255-257) | decision needed + FIX | Wording, arrivals.py:255-257: title = `row["name"]`, text = `"On your phone, from " + app`; order the choices `keep`, then `open`. Drawing it as an island card under the bar (Kit.Notice style) is an owner decision. Not in any of our screenshots |
| 22 | Outlines | none | none | match | – |

## 7.3 Pair a phone (design theme: monsoon, compared with: tiger-themes/1440x900-100-monsoon-phone-pair.png and -phone.png)

| # | Region | Design (measured) | Ours (measured) | Verdict | Fix (file:line, value) |
|---|---|---|---|---|---|
| 1 | Window | 860 x 452 content, left column 330 surface.sidebar, title "Pair a phone" | 860 x 452, 330, #151e28, title "Pair a phone" | match | – |
| 2 | Left column | QR card 191 x 191 + "Scan it" 15 semibold + "Uses whichever is there, and sets up both." 12 secondary | phone picture 132 x 272 (with clock), desk name 12 primary, "Choose this desk on your phone" 11 secondary, centred | decision (no QR) | No QR by decision; the substitute is fine |
| 3 | Title | "Or pick it from here", 20 semibold primary, x 358, cap top 33 | "Pick your phone", 20 semibold, x 359, cap top 33 | match | Wording adapted because there is no QR |
| 4 | Title → description | description cap top 62 (29 under the title cap) | 71 (38 under the title cap) | FIX | Phone.qml:288 description Detail `Layout.topMargin: -8` |
| 5 | Description wording | "Pair over Bluetooth or Wi-Fi. One pairing links both, so when one drops the other carries on." | "Open KDE Connect on your phone, on the same Wi-Fi or over Bluetooth. One pairing links both, so when one drops the other carries on." | FIX | Phone.qml:291 use the design sentence. The left column already says "Choose this desk on your phone" |
| 6 | Description type | 13 secondary, line pitch 19, wraps at 474 | 13 secondary #a9b7c6, line pitch 17 | FIX | Phone.qml:288-292 `lineHeight: 19; lineHeightMode: Text.FixedHeight` |
| 7 | "Looking for phones…" note | none | 12 secondary at y 118 (phone-pair shot) | match (state) | Transient note; acceptable |
| 8 | List heading | per link: `bluetooth` glyph 12 in accent (x 361-370) + "Bluetooth" 12 primary + "no network needed" 11 tertiary (8 gap); later `wifi-high` + "Wi-Fi" + "same network, or the stick's own hotspot" | one heading "Phones", 15 semibold, plus a **Look again** quiet button with glyph (106 x 28) on the right | FIX | Phone.qml:398-425: replace with two groups, filtered on `links.includes("bluetooth")` and `links.includes("lan")`. Each gets a RowLayout heading (Kit.Icon accentBase 12, Label 12, tertiary hint 11) |
| 9 | Look again button | none | present (Phone.qml:400-405) | decision needed | Keep as the only rescan, or drop to match |
| 10 | Device card | 474 x 48, surface.raised #1c252e, corner about 10 | Kit.Row 474 x 42, surface.raised, corner 6 | FIX | Phone.qml:410 Kit.Row `implicitHeight: 48; corner: 10` |
| 11 | Device card insides | `device-mobile` glyph 16 secondary at card +12; name 12 primary at +40; detail 11 secondary ("Very near" / "On Home 5G") | glyph at +10, text at +34 (gap 8), name 13 (default typeSize body), detail 11 | FIX | Phone.qml:410 `inset: 12; typeSize: Kit.Theme.label`, gap 12 (needs the Row.qml:44 `gap` property from 7.2 #11) |
| 12 | Pair button | quiet button "Pair" 12 primary, 48 x 28, surface.hover on raised (#2c3641), corner 6-7, 10 from the card's right and centred | hint text "Pair", 11 tertiary, no button (Phone.qml:417 via Row.qml:82-89) | FIX | In the delegate, add a trailing `Kit.Button { text: "Pair"; surface: Kit.Theme.surfaceHover }` (or "Check code") and drop `hint` |
| 13 | Gaps in the list | heading cap to card 22; card-to-card 8; card bottom to next heading cap 24 | uniform 14 (Phone.qml:282) | FIX | Phone.qml:282 group ColumnLayouts with `spacing: 8`; heading `Layout.topMargin: 10` |
| 14 | Code card position | under the lists (y 356, 20 under the last card) | above the list, right after the description (Phone.qml:293) | FIX | Move the `compare` Rectangle (Phone.qml:293-324) after the Repeater (:425) |
| 15 | Code card shape | 474 x 68, accent.soft (#243443), corner about 12, padding 14 | accent.soft, radius 10, about 129 high (stacked) | FIX | Phone.qml:298 `radius: 12`; height `implicitHeight: 68` |
| 16 | Code card layout | one row: on the left "Check both screens show this" 12 secondary, then the code under it; on the right "They match" primary 89 x 28, centred | stacked: sentence, code, then a buttons row | FIX | Phone.qml:299-323: RowLayout [ColumnLayout(caption, code) fill, buttons] |
| 17 | Code card caption | "Check both screens show this", 12 secondary | "Check the code on <name> and on this desk.", 13 primary (Phone.qml:304) | FIX | Phone.qml:304 `text: "Check both screens show this"; font.pixelSize: Kit.Theme.label; color: Kit.Theme.textSecondary` |
| 18 | Code type | "48 21 06", Geist (proportional) about 20 semibold, 80 wide, cap 15 | Geist Mono 29 semibold (Phone.qml:306-307) | FIX (+ decision on mono) | Phone.qml:307 `font.pixelSize: Kit.Theme.title`. The picture uses Geist and M7-02 says "large mono type": the owner decides the family |
| 19 | "They don't" button | not shown | shown next to "They match" (Phone.qml:318-321) | decision needed | M7-02 asks for both; the picture shows one |
| 20 | Description when a code is shown | still shown | hidden while `current.request` (Phone.qml:289) | FIX (small) | Phone.qml:289 `visible: !root.current.paired` |
| 21 | Outlines / scrollbars | none | none | match | – |

## 6.1 Start (design theme: kalo, dark, compared with: tiger-start/start-menu.ppm + theme.txt)

| # | Region | Design (measured) | Ours (measured) | Verdict | Fix (file:line, value) |
|---|---|---|---|---|---|
| 1 | Wallpaper | kalo, sample #111214 | same, #111214 | match | – |
| 2 | Block placement | tiger + 3 rows + timeout, centred (block 273-612) | tiger + 4 rows + timeout, centred (238-645), so every part sits 33 higher | match | A consequence of the More row |
| 3 | Tiger | 64 box; orange face area 54 x 44, black outline all round, white muzzle with the nose higher; 41 above row 1 | tiger.png (brand sprite) orange area 56 x 52, taller face with orange cheeks and a black chin under the muzzle; 39 above row 1 | decision needed | The sprite differs from the one in the picture. Owner picks which tiger.png is canonical (theme.txt:7-13) |
| 4 | Row size | 460 x 64, pitch 72 (gap 8), x 490-949 | 458 x 64, pitch 72, x 490-947 | match | – |
| 5 | Row corner | about 10 | about 10 | match | – |
| 6 | Chosen row fill | #26292e | #2b3036 (focus_*.png = 43,48,54), lighter and bluer | FIX | Repaint `theme/focus_*.png` to #26292e (38,41,46) |
| 7 | Other rows fill | #121317 | #121418 (row_*.png) | match | – |
| 8 | Row title size | 13 regular ("Leave no trace" 88 wide) | 14 ("Leave no trace" 97 wide) | FIX | theme.txt:95 `item_font = "Geist Regular 13"`; config.cfg:9 load `geist-13.pf2` (make it with grub-mkfont -s 13) |
| 9 | Row title colour | white on every row (#ffffff) | chosen #ffffff, others #e8ebef | FIX (small) | theme.txt:96 `item_color = "#FFFFFF"` |
| 10 | Title position | cap top 19 under the row top, x 539 | cap top 18, x 539 | match | – |
| 11 | Description | 12, #b8b9bd, cap top 37 under the row top, x 539 | 12, #b9bec5, cap top 35 | FIX (small) | theme.txt:18,27,36,45 `top` +2 (50%-82, 50%-10, 50%+62, 50%+134) |
| 12 | Icon size | 16-18 box (usb ink 18 x 14, eye-slash 16 x 12) | 20 box (usb ink 20 x 16, eye-slash 18 x 14) | FIX | theme.txt:101-102 `icon_width = 18`, `icon_height = 18`; :103 `item_icon_space = 14` (titles stay at x 539) |
| 13 | Icon vertical position | centred on the 64 row (usb centre 396.5, row centre 396.5) | 9 px high: centred on the 26 px title line (centre 354.5, row centre 363.5) | FIX | GRUB centres the icon on `item_height`. Set theme.txt:101-102 icon size 0 and draw the four icons as `+ image` parts at `left = 50%-216`, `top = 50%-95 / -23 / +49 / +121`, 18 x 18. Widen row_w/focus_w by 30 px so titles stay at 539 |
| 14 | Icon colour | grey on rows that aren't chosen (#abacb1); white on the chosen row | white on every row (#feffff) | FIX (partial) | GRUB has no chosen-icon variant. With the separate images from #13, make them #A9ACB1: 2 of 3 rows match, the chosen one stays grey |
| 15 | "Last used" | right of row 1 | absent | left out (table) | – |
| 16 | More row | – | 4th row, gear-six, "More / Other Kali start options and utilities" | match (brief M8-03) | – |
| 17 | Timeout line | "Starts My desk in 4 seconds. Use the arrow keys to change.", 12, #b7b8bc (same grey as descriptions), cap top 30 under the last row | same words (seconds from the QEMU run), 12, #d9dde1 (brighter), cap top 24 under the last row | FIX | theme.txt:62 `color = "#9EA3AA"`; :56 `top = 50%+190` |
| 18 | Edit hint keycap | about 19 x 19, #212528-#26292e, letter "E" centred (cap 851-859) | 20 x 18 at y 847, #252628; "E" sits at the top of the cap (848-856: 1 above, 8 below) | FIX | theme.txt:73 `top = 100%-50` |
| 19 | Edit hint text | "Edit how it starts", 12, #aeafb4, cap 852-859 | same words, 12, #b9bec5, cap 848-856 | FIX (small) | theme.txt:83 `top = 100%-49` |
| 20 | F2 hint | "F2 This computer's settings" | absent | match (brief: no firmware settings on BIOS) | – |
| 21 | Footer centring | two hints centred | one hint centred (x 658-784) | match | – |

## 6.2 Lock / sign-in (design theme: shimul wallpaper, pink; compared with: tiger-plasma/1440x900-monsoon-login.png and -lock.png, sddm/tiger-shell/Main.qml)

| # | Region | Design (measured) | Ours (measured) | Verdict | Fix (file:line, value) |
|---|---|---|---|---|---|
| 1 | Wallpaper | theme wallpaper, full bleed | monsoon wallpaper, full bleed | match | – |
| 2 | Clock size | "17:46" cap 47, about 64 semibold, white | "21:39" cap 50, 68 semibold, #eef3f8 | FIX | Main.qml:68 `Math.min(64, root.height * 0.071)` |
| 3 | Clock position | cap top 131, centred | cap top 136 | FIX (small) | Main.qml:62 `y: parent.height * 0.125` |
| 4 | Date | "Saturday 19 December", 15 semibold, 158 wide | same words, 16 semibold (root.size + 2), 170 wide | FIX | Main.qml:13 `readonly property int size: 13` (Geist metrics give 14 now); keep `+ 2` |
| 5 | Clock → date gap | 17 (digit bottom to date cap) | 25 | FIX | Main.qml:60 Column `spacing: -8` |
| 6 | Passphrase field | 300 x 42, x 570-869, corner 10, dark theme surface | 300 x 42, x 570-869, corner 10, surface.window #10171f | match | – |
| 7 | Field position | top 690 | top 687 (user box showing) | match (±3) | Main.qml:111 is fine once the user box hides |
| 8 | Placeholder | "Passphrase", 13, near-white (#dbced7 on #1c0c16), x 585 | "Passphrase", 14, text.secondary #a9b7c6, x 585 | FIX (size) + decision (colour) | Main.qml:13 → 13 (see #4). The colour reads like primary at about 85%; owner decides (Main.qml:142) |
| 9 | Arrow button | 28 x 28, 6 from the right, lighter fill, arrow 16 | 30 x 30 (height − 12), 6 from the right, config.Raised, arrow 16 | match | – |
| 10 | User-name box | absent | "builder" box shown (it has a 1 px #1c2733 outline) | match in source (already fixed: hidden for one user) | The outline returns when there are 2+ users (Rule 1). Main.qml:80-106: give the editable ComboBox a `contentItem: TextField { background: null … }` |
| 11 | "Or unlock from Tanzir's phone" pill | present | absent | left out (later idea, per task) | – |
| 12 | QR "New computer?" card | bottom right | absent | left out (later idea, per task) | – |
| 13 | Session and keyboard choosers | none in the picture | bottom right: "Plasma (X11)" 210 x 32 and "English (US)" 196 x 32, #10171f, corner 6, 20 from the edges | match (brief M3-05) | Basic up/down indicator nearly invisible (#1c2733 on #10171f): Main.qml:80 `indicator: Image { source: …caret-down.svg }` in config.Secondary. "Plasma (X11)" comes from the container (the brief wants the Wayland plasma.desktop) |
| 14 | Lock screen (Plasma's own) | – | monsoon wallpaper; clock and date in #eef3f8 (text.primary); Geist; Plasma layout and date format "Saturday, 19 December 2026" | match (decision: only wallpaper and colours are ours) | – |

## Windows with no picture of their own (checked against Rules and the visual language of 3.1, 4.3, 7.x)

### Watch (tiger-themes/1440x900-100-monsoon-watch.png, 800 x 570)

| # | Region | Design language | Ours (measured) | Verdict | Fix (file:line, value) |
|---|---|---|---|---|---|
| 1 | Scope | lists new devices only (3.1 and 3.2 left out) | sidebar "New on this network" + detail pane | match | – |
| 2 | Sidebar | 3.1: sidebar surface, about 252 wide, section labels 11 tertiary at x 20 | 240, #151e28, label 11 tertiary at x 21 | match | – |
| 3 | Sidebar label position | 3.1: first label cap about 26-29 from the top | cap top 19 | FIX (small) | Watch.qml:120 `topPadding: 12` |
| 4 | Empty list | – | "None yet", 12 tertiary, x 21 | match | – |
| 5 | Heading type | 20 semibold, padding 24-32 | 20 semibold at x 264 (24 from the sidebar), cap top 29 | match | – |
| 6 | Heading wording | Rule 8: the title says what it is for | "No single connection" (unclear: zero or several?) | FIX | Watch.qml:164 `root.dataSet.network \|\| "Not on one network"` |
| 7 | Detail | 12 secondary | "Connect to one Wi-Fi or wired network to start.", 12 secondary | match | – |
| 8 | Device rows | Rule 3: lists 42 | Kit.Row 42 with address detail and time hint | match | – |
| 9 | "Check my home network" card | cards are surface.raised (3.1 rule card, 7.2 cards) | surface.sidebar, radius 10 (Watch.qml:184) | FIX (small) | Watch.qml:184 `color: Kit.Theme.surfaceRaised`; :185 `radius: 12` |
| 10 | Buttons | quiet + primary bottom right (3.1) | Look closer + Save (primary), right-aligned | match | – |
| 11 | Outlines | none | none | match | – |

### Stick (tiger-themes/1440x900-100-monsoon-stick.png, 590 x 548)

| # | Region | Design language | Ours (measured) | Verdict | Fix (file:line, value) |
|---|---|---|---|---|---|
| 1 | Padding | 18-28 | 24 | match | – |
| 2 | Title | 20 semibold | "Installed system" 20 semibold, cap top 30 | match | – |
| 3 | Usage line | 4.3: "19 of 60 GB used", 12 secondary, whole numbers | "71.8 of 1081.1 GB used", 13 secondary, decimals | FIX (small) | Round to whole GB in the stick area's `usage` text (service side) |
| 4 | Bar | 4.3: 6 high, track line.strong (#444e5a on its card), accent fill | 6 high radius 3, track surface.raised #1c2733 (barely visible on the window), accent fill | FIX | Stick.qml:117 `color: Kit.Theme.lineStrong` |
| 5 | "Largest home folders" | Type: section 15 semibold (13 semibold is not in the scale) | 13 semibold primary | FIX | Stick.qml:127-129 add `font.pixelSize: Kit.Theme.section` |
| 6 | Folder list | values right-aligned in rows (3.1 counts) | ".cache: 10.1 MB" lines, 13 secondary, lineHeight 1.25 | FIX (small) | Stick.qml:131: a Repeater of RowLayouts (name primary 13, size secondary right) |
| 7 | Status sentence | 13 secondary | "Start from the USB stick to set up storage." 13 secondary | match | – |
| 8 | Outlines | none | none | match | – |

### Welcome (tiger-themes/1440x900-100-monsoon-welcome.png, 600 x 430)

| # | Region | Design language | Ours (measured) | Verdict | Fix (file:line, value) |
|---|---|---|---|---|---|
| 1 | Padding | 18-28 | 26 | match | – |
| 2 | Top line | – | "Welcome to Tiger Shell" 13 medium secondary (repeats the window title) + "1 of 5" right | decision needed | Could drop the repeated title (Welcome.qml:81) |
| 3 | Progress | 4.3: bar track line.strong | 5 segments 3 high, gap 6; done = accent, rest = surface.raised (faint) | FIX (small) | Welcome.qml:93 `Kit.Theme.lineStrong` for steps not reached |
| 4 | Step title | 20 semibold | "Language and keyboard" 20 semibold | match | – |
| 5 | Body | 13 secondary | 13 secondary | match | – |
| 6 | Choice chips | quiet buttons 28, corner 6; chosen = accent.soft | 28 high, chosen #253442 (accent.soft), others raised | match | – |
| 7 | Keyboard line | Rule 8: plain words, no jargon | "Keyboard · Fcitx 5 keeps your other layouts." | FIX | Welcome.qml:122 `"Keyboard. Your other layouts stay available."` |
| 8 | Buttons | quiet + primary, bottom right | Skip (quiet 47 x 28) + "Save language and keyboard" (primary 181 x 28), 26 from the edges | match | – |
| 9 | Outlines | none | none | match | – |

---

## Top 10 most visible differences in this group

1. **7.2 Rule card missing.** The design shows an inline "Do it every time" card: accent "When … then", 28 px combos with glyphs and carets, and an on/off switch. Ours hides rules on a separate "Rules" tab, with Basic 32 px combos coloured like the card (invisible), lower-case options and a Save rule button. Arrivals.qml:259-321, 110-127.
2. **7.2 Collapsed rows lack their right side.** There is no "Copy to phone" / "Keep on both" button and no green "On both" per row. The chips are wrong too: off chip in surface.sidebar (darker than the background), hollow ○ dot, about 22 high, where the design has surface.hover, filled 5 px dot and 18 high pills. Arrivals.qml:94-109, 181-197.
3. **7.3 Pairing list.** The design has no Bluetooth / Wi-Fi group headers, and its cards are 48 high (ours 42), corner 10 (ours 6) with a real 28 px **Pair** button where we show a faint 11 px tertiary "Pair". Ours instead adds a "Phones" heading and a "Look again" button. Phone.qml:398-425.
4. **7.3 Code card.** Ours stacks a 29 px mono code with two buttons above the list, about 129 high. The design is a 68 high row under the lists: "Check both screens show this" in 12 secondary, the code in 20 semibold, **They match** on the right. Phone.qml:293-324.
5. **7.2 Arrival notice.** The design shows a dark island card centred under the bar: file name, "On your phone, from WhatsApp", **Keep on both** / **Open**. Ours goes to Plasma's own popup titled "Received from the phone", with the buttons in a different order. arrivals.py:255-257 (wording); owner decision for the surface.
6. **6.1 Start icons.** They sit 9 px above row centre, are 2 px too large, and are white on every row (the design greys the rows that aren't chosen). The chosen row is lighter and bluer (#2b3036 vs #26292e). Row titles are 14 instead of 13. theme.txt:95, 101-103; focus_*.png.
7. **7.1 Phone picture.** Our 18% black dim makes the green picture look grey. The clock is 20 instead of 22, and the status says "Here" instead of "Near". Phone.qml:171, 196, 221.
8. **7.2 Expanded card.** There is no 38 px icon tile and an extra fingerprint sentence. The title is 12 (design 13) and the detail 11 (design 12). The button set differs ("Offer for 5 minutes" / "Remove from here" vs "Move to stick" / "Strip hidden details": decision). Arrivals.qml:182-255.
9. **6.2 Sign-in type.** Clock 68 (design 64), date 16 (15), placeholder 14 (13), clock-to-date gap 25 (17). The pickers for session and keyboard layout have an invisible Basic indicator. Main.qml:13, 60-77, 80-106.
10. **Wording and spacing on the pairing and Arrivals headers.** "0 confirmed on both" should read "214 files kept on both, checked 17:31" with a green shield glyph (Arrivals.qml:137-141). The 7.3 description should be "Pair over Bluetooth or Wi-Fi…", with a 19 px line pitch and 8 px less space under the title (Phone.qml:288-292). The 6.1 timeout line is too bright (#d9dde1 vs grey) and 6 px too close to the rows (theme.txt:56, 62).
