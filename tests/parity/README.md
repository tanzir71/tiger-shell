# How a parity audit is done

The reports in this folder were written by four auditors working in parallel, one per group of pictures:
`desk.md` (1.x, 5.x), `learn.md` (2.x), `control.md` (4.x, 5.1) and `phone-start.md` (6.x, 7.x, and the
windows with no picture). Run the next round the same way, from fresh pictures (`tests/PARITY.md` says how
to take them), and replace these files.

## What each auditor is told

- Find every visible difference between the picture and our shot, detail by detail. Edit nothing; write a
  report.
- The pictures in `handover/design/desk/` are the Figma frames at 1440 by 900, 1 px to 1 px. Window-only
  shots must first be located inside the full-screen picture.
- Measure, don't eyeball. Crop and zoom with Pillow at 2 to 3 times, sample pixel colours, and put the
  picture and our shot side by side for small things: icons, type weight, corners, padding.
- For each region check position and size, insets, gaps, corner radius, fill, text size, weight, colour and
  wording, icon shape and colour, alignment, separators (no outlines around containers), states (chosen,
  hover, accent), and anything present in one but missing in the other.
- Then open the source and give the exact place to fix: file, line and the value to use.

## What not to flag

- The "Leave out" table in `handover/03-DESIGN.md`.
- Test data from the container: device names, counts, dates, clips, files, networks. The container has no
  network, phone, Bluetooth or Wi-Fi hardware. Fixed words in the interface do count.
- Decisions already recorded in `handover/01-DECISIONS.md` and open issues; note those as "filed".
- Antialiasing from software rendering and JPEG noise.

## Report format

One section per picture, `## <id and name> (design theme, compared with <shot>)`, then a table:

| # | Region | Design (measured) | Ours (measured) | Verdict | Fix (file:line, value) |
|---|---|---|---|---|---|

Verdicts: match, FIX, left out (table), filed, decision needed. Be specific ("title 20 semibold at x 24
y 22", not "title looks big"). End with the ten differences a person would notice first. 15 to 40 rows per
picture is normal.
