# Design

The designs are finished. Build them, don't redesign them. Every screen is here as a picture at real size:

- `handover/design/desk/` 26 desk screens, 1440 by 900
- `handover/design/phone/` 11 phone screens, 390 by 844, saved at double size
- `handover/design/site/` 6 pages at 1440 wide, and 2 at 390

The Figma file is `zXWdTxqoXvkygDe19Asfa3`, for anyone with access. The pictures are enough.

**What the pictures show that this version does not do.** Some screens include later ideas. Leave those parts out, and close the gap. Don't show a disabled version of them.

| Screen | Leave out |
|---|---|
| 1.2 X-ray | The commands sit in our panel beside the menu, not inside the app's own menu |
| 2.2 Recipe | The Run button, and the line about saving into Slate |
| 2.4 Slate and SayDraft | The evidence panel that fills itself |
| 3.1, 3.2 Watch | All of it. The Watch app in this version lists new devices only (M7-06) |
| 4.2 Capture | Finding and covering secrets |
| 4.3 Control centre | Undercover, and the See-through slider |
| 6.1 Start | Remembering the last choice |
| 7.1, 7.2 Phone, Arrivals | Phone as a screen |
| 8.5 | Everything except the notice and its buttons |
| 8.6, 8.8, 8.9 | All of them |

## Rules

1. **No outlines around containers.** Separate with fill, space and, between rows that need it, the hairline colour at 1 px inside the container.
2. **Thin corners.** Controls 6, menus 10, windows 12, dock 18, tiles 12. Never a pill, except switches.
3. **Compact with room around it.** Text is 12 or 13. Rows are 26 high in menus, 42 in lists. Padding inside a window is 18 to 28. If something feels crowded, remove words, not space.
4. **Still.** No blur, no bounce, no slide, no pulsing. A window appears. Plasma's `AnimationDurationFactor` is 0.
5. **One accent colour per theme,** for the thing you can press or the thing that is on. If three things are accented, two are wrong.
6. **Nothing unexplained.** Every icon in the bar or dock has a name on hover. No decorative icons.
7. **No italics, no gradients behind text, no capitals for style.**
8. **Say it plainly.** Titles say what it is for. Sentences under 15 words. Numbers are numerals.
9. **Every screen works at 1280 by 720 and at 150% text.**

## Type

Geist for words, Geist Mono for commands and addresses, Noto Sans Bengali for Bangla. Files are in `desk/fonts/` and `docs/assets/fonts/`.

Desk: caption 11, label 12, body 13, section 15 semibold, title 20 semibold. Nothing else.
Site: in `docs/assets/tokens.css`.

## Colour

Desk: `desk/themes/tokens.json`, four themes with the same names. Use the names in code, never the values. In QML they arrive as `Theme.surfaceWindow`, `Theme.accentBase` and so on (M4-01).

Commands are coloured by part: `code.command`, `code.flag`, `code.value`. This is how people learn to read them, so do it everywhere a command appears.

## Measurements

| Part | Size |
|---|---|
| Top bar | 34 high, solid `surface.bar`. Menu items 26 high, 8 side padding, 4 apart |
| Island | 24 high, centred, corner 12. The only rounder thing in the bar |
| Dock | 64 high, 10 from the bottom, tiles 44, 10 apart, running dot 4 |
| Window title bar | 36 high, title at 14, buttons on the right, each 28 by 24 |
| Window body | Corner 12, shadow 0 24 60 at 34% of `#03080f`, plus 0 2 6 at 18% |
| Menu | 5 padding, rows 26, corner 10, shadow 0 14 36 at 32% |
| Launcher | 880 by 520, 150 from the top. Left list 430, right preview 449 |
| Control centre | 372 wide, 14 padding, 8 below the bar. Tiles 167 by 52 |
| Notice | 340 wide, 12 and 14 padding, corner 14, under the bar on the right |
| Switch | 30 by 18 |
| Button | 28 high, 12 side padding, corner 7 |

## Website

`docs/assets/site.css` already has the parts: `.section`, `.head`, `.row`, `.card`, `.three`, `.button`, `.command`, `.chip`. Use them before writing new ones. Sections alternate: no class, then `.white`. Screens on the site have corner 12 and the shadow `0 24px 60px rgb(3 8 15 / .28)`.

Below 960 px the side column goes under. Below 760 px everything is one column, and desk pictures are cropped to the part being described, so the words in them stay readable.
