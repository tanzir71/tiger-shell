# Optional ideas

Not part of the refinement. Ten ideas in `handover/LATER.md` and three in `handover/android/LATER.md` were each cut down to the part people would use most. Then they were ranked for people who do security work, or are learning it. Eleven are offered here, and each one is designed.

`handover/FEATURE-PRIORITIES.md`, written by another agent the same day, ranks the L ideas in another order and adds gaps G01 to G09. This page has the order the owner asked for: what teaches or does security work comes first. Until the owner says which page leads, show them both.

**Don't start one on your own.** Show the owner this page and ask which one. Build only the one they name, one at a time. Refinement work (`python handover/state.py next`) comes first, unless the owner says otherwise.

## For the desk, most relevant first

| Id | From | Idea | What it is | Useful | Time | Needs first |
|---|---|---|---|---|---|---|
| X4 | L08 | A learning path that works offline | A second path in Learn. Each step comes with a file on the stick. You run the real line, read the result and write what you found. The answer is checked | 9 | 2 h | M10-14 |
| X5 | L02 | Three alarms that need no learning | In Watch: the router changed, a program opened a door, a new keyboard appeared. Each says what it looks at and what it can't know | 9 | 2 h | - |
| X6 | L01 | Run it here, when it only looks | Run here on recipes that change nothing and need no admin. The result stays in the card. Put in Terminal stays too | 9 | 2 h 30 | M10-12, M10-13 |
| X3 | L06 | Keep it: one key into your notes | Super N puts the last command, its result and the time into today's sheet. Undo for 6 seconds | 8 | 2 h | - |
| X8 | L07 | Cover before you share | Before a picture is shared or sent, what looks private is covered with solid blocks. Each can be switched off, and you can add your own | 7 | 3 h | - |
| X1 | L09 | Hold Alt to see the command | Hold Alt over the control centre or one of our menus. Each control shows the command behind it | 6 | 45 min | - |

**Check before building on a blocked item.** M10-12 and M10-14 are blocked now. Read why with `python handover/state.py states M10-12`, and tell the owner what X4 or X6 would rest on.

## Phone extras

Each is a switch under "More this phone can do" in Phone settings (X2.1), off at first. With the phone link off, the whole group is gone. All of them need M12-20 first. The phone's half belongs to the Android agent, in `handover/android/`: ask the owner before anything goes there.

| Id | From | Idea | What it is | Useful | Time | Needs first |
|---|---|---|---|---|---|---|
| X2 | P03 | Lock when I walk away | The desk locks when the paired phone has been gone for a while | 5 | 1 h | M12-20 |
| X9 | L04 | Text that goes straight in | Words written on the phone appear in the app as you write | 5 | 4 h | M12-20, phone app |
| X7 | P03 | Open the desk with your finger | Unlock with the phone's fingerprint. After a restart, or 5 wrong fingers, only the passphrase works | 4 | 1 h 45 | M12-20, phone app |
| X10 | L10 | A folder both can open | The phone sees names and sizes. A file comes across when it is pressed | 3 | 2 h 30 | M12-02, M12-20, phone app |
| X11 | L03, P01, P02 | A slow look at the desk | A picture of the desk every second on the phone, for when no monitor is near. Press to click | 3 | 4 h | M12-20, phone app |

**Not offered:** L05, a start menu that remembers. It saves one key press, and leaves a trace of how the stick was used. P01 and P02 are in X11, P03 in X2 and X7.

## How the numbers were made

Useful is out of 10: whether it teaches or does security work (up to 4), how often it helps (3), and how much it helps that time (3). Time is agent hours, building and checking together. It can be half off. The six for the desk give 71% of the use for 48% of the time.

## Pictures

70 pictures in `handover/design/optional/`, one folder per idea, with the numbers beside it (`X5-three-alarms.txt`). `menu.jpg` is this page as a chart. `handover/optional/states.json` lists every picture with its words, size and the part that counts. The same are in Figma, file Kali-UX, page Optional.

## When the owner has picked one

1. Check that what it needs first is shipped. If not, say so and ask again.
2. There is no brief yet. Write it as the next item of milestone M13, "Optional". Make the milestone the first time.
   - The brief goes in `handover/milestones/M13-optional.md`, under `### M13-01` and so on. Write it like the M12 briefs: pictures, features with a prove line, files, and what not to do
   - The item goes in `docs/data/roadmap.json`
   - Its pictures become parts in `handover/refine/states.json`. Copy them from `handover/optional/states.json`, with the fields R29.1 has
   - New names go in `handover/02-CONTRACTS.md`
   - `python handover/state.py check` must agree
3. Show the owner the brief. Build after they say yes, with the usual loop.
4. When it ships, add its item beside the idea in `LATER.md`, under "What this version does instead".
