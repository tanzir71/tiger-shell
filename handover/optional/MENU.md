# Optional ideas

Not part of the refinement. Ten ideas in `handover/LATER.md` and three in `handover/android/LATER.md` were each cut down to the part people would use most. Then they were ranked for people who do security work, or are learning it. Eleven are offered here, and each one is designed.

This is the one list of what could come next. It also holds G01 to G09, gaps in what is already built. It replaces `FEATURE-PRIORITIES.md`, and keeps its ids. The order is the owner's: what teaches or does security work comes first.

**Don't start one on your own.** Show the owner this page and ask which one. Build only the one they name, one at a time. Refinement work (`python handover/state.py next`) comes first, unless the owner says otherwise.

## For the desk, most relevant first

| Id | From | Idea | What it is | Useful | Time | Needs first |
|---|---|---|---|---|---|---|
| X4 [**M13-01**](../milestones/M13-optional.md) | L08 | A learning path that works offline | A second path in Learn. Each step comes with a file on the stick. You run the real line, read the result and write what you found. The answer is checked | 9 | 2 h | M10-14 |
| X5 [**M13-02**](../milestones/M13-optional.md) | L02 | Three alarms that need no learning | In Watch: the router changed, a program opened a door, a new keyboard appeared. Each says what it looks at and what it can't know | 9 | 2 h | - |
| X6 [**M13-05**](../milestones/M13-optional.md) | L01 | Run it here, when it only looks | Run here on recipes that change nothing and need no admin. The result stays in the card. Put in Terminal stays too | 9 | 2 h 30 | M10-12, M10-13 |
| X3 [**M13-03**](../milestones/M13-optional.md) | L06 | Keep it: one key into your notes | Super N puts the last command, its result and the time into today's sheet. Undo for 6 seconds | 8 | 2 h | - |
| X8 [**M13-04**](../milestones/M13-optional.md) | L07 | Cover before you share | Before a picture is shared or sent, what looks private is covered with solid blocks. Each can be switched off, and you can add your own | 7 | 3 h | - |
| X1 | L09 | Hold Alt to see the command | Hold Alt over the control centre or one of our menus. Each control shows the command behind it | 6 | 45 min | - |

X4 uses the defensive Web apps lessons in M10-14. X6 uses the local evidence workflows in M10-12.

## Phone extras

Each is a switch under "More this phone can do" in Phone settings (X2.1), off at first. With the phone link off, the whole group is gone. All of them need M12-20 first. The phone's half belongs to the Android agent, in `handover/android/`: ask the owner before anything goes there.

| Id | From | Idea | What it is | Useful | Time | Needs first |
|---|---|---|---|---|---|---|
| X2 | P03 | Lock when I walk away | The desk locks when the paired phone has been gone for a while | 5 | 1 h | M12-20 |
| X9 | L04 | Text that goes straight in | Words written on the phone appear in the app as you write | 5 | 4 h | M12-20, phone app |
| X7 | P03 | Open the desk with your finger | Unlock with the phone's fingerprint. After a restart, or 5 wrong fingers, only the passphrase works | 4 | 1 h 45 | M12-20, phone app |
| X10 [**M13-06**](../milestones/M13-optional.md) | L10 | A folder both can open | The phone sees names and sizes. A file comes across when it is pressed | 3 | 2 h 30 | M12-02, M12-20, phone app |
| X11 [**M13-07**](../milestones/M13-optional.md) | L03, P01, P02 | A slow look at the desk | A picture of the desk every second on the phone, for when no monitor is near. Press to click | 3 | 4 h | M12-20, phone app |

## Gaps in what is built

Found by reviewing commit `52a04a6`. These have no pictures and no score yet. Ask the owner whether one needs a design first.

G02, G03 and G08 need the phone, so they go when the phone link is off (M12-20). G08 is new, so it gets its own switch, off at first. It also changes the read-only decision of M12-02, and only the owner can change that.

| ID | Feature | What remains | Evidence |
|---|---|---|---|
| G01 | Screen recording | Add microphone and system audio choices. Verify that recordings finish as playable files and report partial saves accurately. The tested Spectacle backend only exposed the pointer option. | [R13.4–5 and R13.11](../refine/PROGRESS.md) |
| G02 | Live phone microphone | SayDraft receives a completed Opus recording. Live dictation needs streaming from the phone, with a waveform and timer based on real input. | [R13.15](../refine/PROGRESS.md) and [speech service](../../desk/tigershell/areas/speech.py) |
| G03 | Phone file transfers | Show progress and allow cancellation for each outgoing file after handoff. Support browsing over Bluetooth alone. Incoming copies already have progress and Stop. | [R10.18 and R10.21](../refine/PROGRESS.md) and [file service](../../desk/tigershell/areas/phonefiles.py) |
| G04 | Ingle workspace privacy | Quiet mode is manual and clearing data applies to one profile. Add automatic silence during screen sharing and a confirmed action to sign out and erase a whole workspace. | [F49](../refine/PROGRESS.md) |
| G05 | Early USB removal warning | The safe removal screen exists. Make the warning work after an unexpected unplug, even when the system can no longer read the stick. Verify it on physical media. | [Shutdown findings](../../tests/SECURITY.md#10-starting-and-removing-a-stick-m12-14) |
| G06 | Guided desktop upgrades | Turn the current backup, reimage and restore procedure into a guided upgrade that preserves saved settings and files. | [M12-12](../milestones/M12-refine-phone-and-start.md) |
| G07 | Nabbit extras | Add quick notes, image conversion and timers to the island alongside the clipboard and Shelf. | [Original app comparison](../refine/AUDIT.md#in-the-owners-own-apps-but-never-planned-here) |
| G08 | Phone replies and dismissals | Allow replies to messages and dismissal of phone notices from the desktop. This would change the deliberate read-only decision in M12-02. | [Phone window brief](../milestones/M12-refine-phone-and-start.md) |
| G09 | SayDraft meetings | Add meeting recording and transcription. The current package deliberately disables meeting capture. | [Original app comparison](../refine/AUDIT.md#in-the-owners-own-apps-but-never-planned-here) |

**Not offered:** L05, a start menu that remembers. It saves one key press, and leaves a trace of how the stick was used. P01 and P02 are in X11, P03 in X2 and X7.

## How the numbers were made

Useful is out of 10: whether it teaches or does security work (up to 4), how often it helps (3), and how much it helps that time (3). Time is agent hours, building and checking together. The G gaps are not scored. It can be half off. The six for the desk give 71% of the use for 48% of the time.

## Pictures

70 pictures in `handover/design/optional/`, one folder per idea, with the numbers beside it (`X5-three-alarms.txt`). `menu.jpg` is this page as a chart. `handover/optional/states.json` lists every picture with its words, size and the part that counts. The same are in Figma, file Kali-UX, page Optional.

## When the owner has picked one

1. Check that what it needs first is shipped. If not, say so and ask again. A G gap with no picture: ask whether to design it first.
2. There is no brief yet. Write it as the next item of milestone M13, "Optional". Make the milestone the first time.
   - The brief goes in `handover/milestones/M13-optional.md`, under `### M13-01` and so on. Write it like the M12 briefs: pictures, features with a prove line, files, and what not to do
   - The item goes in `docs/data/roadmap.json`
   - Its pictures become parts in `handover/refine/states.json`. Copy them from `handover/optional/states.json`, with the fields R29.1 has
   - New names go in `handover/02-CONTRACTS.md`
   - `python handover/state.py check` must agree
3. Show the owner the brief. Build after they say yes, with the usual loop.
4. Write the new item beside its id on this page, so later sessions can see what was chosen. When it ships, add it to `LATER.md` too, under "What this version does instead".

The [Gemini Neon handoff](../GEMINI-NEON-PHONE.md) covers the APK for X10 and X11. Desktop milestones track only the desktop parts.

## Where the gaps come from

The [decisions](../01-DECISIONS.md), the [audit](../refine/AUDIT.md), the [refinement tracker](../refine/PROGRESS.md) and the [desk review](../../tests/PARITY.md) say what is built and what could not be tested.
