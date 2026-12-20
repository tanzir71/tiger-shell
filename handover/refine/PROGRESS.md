# What is left of the refinement

Written by `handover/state.py`. Do not edit by hand. Pictures are R, features are F. To see pictures beside ours: `python handover/state.py look`.

**125 of 569 finished.** 424 to do, 20 built, not checked, 119 checked, 6 left out.

| Item | Checked | Built, not checked | To do |
|---|---|---|---|
| M10-02 Shared parts, drop-down lists and the question window | 27 of 27 | - | - |
| M10-03 Menus | 26 of 26 | - | - |
| M10-04 The X-ray panel | 7 of 7 | - | - |
| M10-05 One widget theme for every program's windows | 6 of 6 | - | - |
| M10-06 What Files, Plasma and other programs ask | 17 of 17 | - | - |
| M10-07 Commands for every tool | 0 of 2 | - | F1, F2 |
| M10-08 Find a tool | 2 of 9 | R7.4, R24.1-2, R24.18, R24.21 | R7.3, F3 |
| M10-09 The tool's own column | 4 of 21 | R7.6-10, R24.6-9, R24.16-17 | R7.5, R7.11-12, R24.11-13 |
| M10-10 Learn, and what you know | 5 of 5 | - | - |
| M10-11 The Toolbox in smaller windows | 6 of 6 | - | - |
| M10-12 Recipes that do what they say | 3 of 12 | - | F5, F6, F8, F9, F11, F12, F13, F14, F15 |
| M10-13 The recipe page | 19 of 19 | - | - |
| M10-14 The learning path, with real tools | 1 of 9 | - | R7.13, F17, F18, F19, F20, F21, F22, F23 |
| M10-15 Before you leave | 2 of 6 | R27.11-14 | - |
| M10-16 Admin prompts that name their job | 0 of 7 | - | R5.12-17, F25 |
| M11-01 Shortcut presses the keys | 0 of 23 | - | R28.1-19, R28.27-28, F26, F27 |
| M11-02 Shortcut's own window | 0 of 11 | - | R28.20-26, F28, F29, F30, F31 |
| M11-03 The full sheet, with every command | 0 of 14 | - | R9.1-11, F32, F33, F34 |
| M11-04 The launcher | 0 of 16 | - | R6.1-12, R20.2, F35, F36, F37 |
| M11-05 The window frame | 0 of 9 | - | R18.1-9 |
| M11-06 Files and Terminal | 0 of 7 | - | R18.10-16 |
| M11-07 Other apps | 0 of 2 | - | R18.18-19 |
| M11-08 The bar | 0 of 36 | - | R1.1-28, R1.37-44 |
| M11-09 The island, the clipboard and workspaces | 0 of 17 | - | R1.29-36, R4.10-15, R22.20-21, F38 |
| M11-10 The dock | 0 of 19 | - | R3.1-19 |
| M11-11 The control centre | 0 of 12 | - | R4.1-8, R4.16-18, R20.3 |
| M11-12 The clock | 0 of 3 | - | R23.1-3 |
| M11-13 Wi-Fi | 0 of 8 | - | R23.4-11 |
| M11-14 Battery, Bluetooth and sound | 0 of 6 | - | R23.12-17 |
| M11-15 Notices | 0 of 23 | - | R5.1-11, R5.18-23, R27.15-20 |
| M11-16 Alt Tab, keys and screens | 0 of 19 | - | R25.1-19 |
| M11-17 Arranging windows | 0 of 8 | - | R18.20-27 |
| M12-01 Pairing | 0 of 9 | - | R10.5-13 |
| M12-02 The phone's window | 0 of 18 | - | R10.1-4, R10.14-26, R20.7 |
| M12-03 Arrivals | 0 of 19 | - | R11.1-19 |
| M12-04 The private start modes keep their word | 0 of 5 | - | F39, F40, F41, F42, F43 |
| M12-05 Watch | 0 of 7 | - | R12.1-7 |
| M12-06 Connections | 0 of 6 | - | R12.8-13 |
| M12-07 Capture | 0 of 12 | - | R13.1-12 |
| M12-08 Speaking | 0 of 13 | - | R13.13-24, F44 |
| M12-09 Look and Loadouts | 0 of 13 | - | R14.1-13 |
| M12-10 Welcome | 0 of 10 | - | R15.1-10 |
| M12-11 The stick | 0 of 13 | - | R16.1-12, F45 |
| M12-12 Put a copy back | 0 of 1 | - | F46 |
| M12-13 Practice sites | 0 of 6 | - | R16.13-17, F47 |
| M12-14 The start menu, starting and leaving | 0 of 9 | - | R4.9, R17.1-5, R17.16-18 |
| M12-15 Signing in and the lock screen | 0 of 10 | - | R17.6-15 |
| M12-16 The service and its notices | 0 of 1 | - | F48 |
| M12-17 The website says what waits | 0 of 3 | - | F49, F50, F51 |
| M12-18 Small screens, and the last look | 0 of 1 | - | R20.1 |
| M12-19 The Shelf | 0 of 1 | - | F52 |

## Left out, and why

- **R8.6 Yours, and ready**: The marked network view was exercised with local traffic, but the depicted network mapping recipe is still unavailable under M10-12. Not claiming that command as verified.
- **R22.3 Terminal**: The shortened Konsole popup shows Copy, Paste, Find and Split View Left-Right. This build exposes New Tab only on the main window, File menu and dock, and has no session action for command lookup. Merging the main XML broke the native popup.
- **R22.7 An app still sending its menu**: Plasma exports the menu when the app has supplied it. The applet has no loading state to display or capture. M10-03 permits this omission.
- **R22.17 VS Code and Ingle**: VS Code and Ingle use their own Electron popups and are absent from the desk test image. M10-03 explicitly allows leaving out this comparison.
- **R26.17 A drive that is locked**: The isolated test container has no loop block device. The locked-drive question needs a real device path and UDisks. M10-06 allows skipping it.
- **R26.19 Wi-Fi lost its password**: The isolated session exposes loopback only, no wireless interface and no NetworkManager mock with a wireless device. The device exception in M10-06 applies.

## Checked last

- **R27.9 Something is not finished** (2026-12-20, codex): Three 40 px rows and all actions align. Qt rounds labels by a pixel and the layer capture omits wallpaper. Tested real copy locks and simulated capture and transfer updates.
- **R27.10 An app will not close** (2026-12-20, codex): The file name and three choices align. A real Kate edit was detected and KWin switched to a chosen window. Uses title, modal and response changes, so silent vetoes without a window are not named. Tested the 60 second expiry with a fake clock.
- **R24.5 A path is finished** (2026-12-20, codex): Quiet completion card, four outcomes and review link. Five of seven colour points agree. Shows the skills the installed course actually covers, opens Slate and suggests review without promising an automatic reminder or saved answers. Tested two independent answers per step and verified that reviewing preserves counts.
- **R8.11 Two values to choose** (2026-12-20, codex): The active adapter chip offers the two live connections. Three of five points agree. The installed recipe uses the verified, local-only traffic preview from F7, so its duration and address are also visible.
- **R8.12 In Terminal** (2026-12-20, codex): Three of four points agree. The green confirmation replaces the facts for six seconds after a successful Put reply. The file chip contains the absolute checked path.
- **R8.13 Terminal has a half-typed line** (2026-12-20, codex): All four points agree. The half-typed reply gives the amber warning with Copy and Try again. The command includes the selected full path.
- **R8.14 Asks for admin** (2026-12-20, codex): All four points agree. The installed local check is rkhunter. Its sudo row explains the need to read protected files, and its facts include the saved report and admin requirement.
- **R8.15 A very long line** (2026-12-20, codex): Three of four points agree. A long command from the installed certificate card wraps between words with a two-character indent. The service retains the single unwrapped string for copy and placement.
- **R8.16 Padma** (2026-12-20, codex): All six Padma points agree. Same file picker and enabled buttons on light surfaces. The path uses the checked absolute location.
- **R8.17 Neel** (2026-12-20, codex): Six of seven Neel points agree. Same off switch, raised permission area and disabled actions. The command stays hidden until permission is given.
- **R8.1 A recipe about a file** (2026-12-20, codex): File card has picker, quoted preview, two-column parts, undo and a fixed action footer. Four of eight points agree. Uses the shared 216 sidebar in catalogue order and keeps actions in the foot as the brief requires.
- **R8.2 No file yet** (2026-12-20, codex): All six points agree. Drop or choose, dimmed file placeholder and disabled actions. The foot explains what is missing.
- **R8.3 That file is not there** (2026-12-20, codex): All six points agree. The inline amber suggestion offers Use it. No command is prepared until the person accepts a real path. Verified with a misspelled local file.
- **R8.4 It is a folder** (2026-12-20, codex): All six points agree. The folder warning and disabled actions stay in place, with the reason beside them.
- **R8.5 A file name with spaces** (2026-12-20, codex): Full absolute path with spaces quoted as one value in a picker chip. Four of six points agree. Retained the option terminator and full path for predictable handling in Terminal.
- **R8.7 Connected, not marked** (2026-12-20, codex): Six of seven colour samples match. The permission switch is off and the foot explains why both actions are off. The service withholds the command until the connection is marked.
- **R8.8 Not connected** (2026-12-20, codex): Six of six samples match. No network yet offers Open Connections. The line is withheld pending permission, and the footer says why.
- **R8.9 Two networks at once** (2026-12-20, codex): Both current connections appear without preselection. Five of seven samples agree. The buttons sit closer to the question and the line stays hidden. Service tests confirm choosing one grants no permission.
- **R8.10 The network changed while this was open** (2026-12-20, codex): Six of six colour samples agree. Amber warning names both connections and clears the old preview. Review connection checks the current one without automatically reconnecting to the prior network.
- **R20.6 A recipe** (2026-12-20, codex): At 150% the file, command, parts, undo and footer actions all fit. Seven of eleven colour points agree. The path expands to an absolute value and the extra Recipes back link keeps the list accessible.
- **R24.4 The recipes, as a list** (2026-12-20, codex): Nine of ten colour points match, with the shared sidebar, recipe search, filters and full-width rows. The actual 24 cards are in registry order with an extra filter for Practice. Checked search and opening a result.
- **F7 Watch my own traffic** (2026-12-20, codex): In a network-isolated container the saved preview captured exactly 200 packets while a local test page loaded, contained the loopback server port and exited. The service ignored a caller address and invalidated the old preview on lease change.
- **F10 Check my Wi-Fi password** (2026-12-20, codex): The actual password prompt in an isolated zsh PTY gave 4.585 and 79.209 bits for two synthetic samples. The command was in history. Neither input appeared in the terminal transcript, history or home files.
- **F16 How to undo it** (2026-12-20, codex): The installed registry check loaded 24 cards, found a nonempty undo sentence for every card, and verified group and reading order. 115 tests passed.
- **R20.4 Toolbox, a tool chosen** (2026-12-20, codex): 150% on 1280 by 720 keeps Menu, results and detail together. The recovery query has three real results and a file picker in place of the reference command, so 8 of 24 colour points agree. Bar contents reflect the session.
- **R20.5 Toolbox, the menu open** (2026-12-20, codex): 360-wide navigation over the dimmed selection, with four fixed places and scrolling jobs. Seven of eight colour points agree. Job totals are live. Escape and a press outside both restored the chosen tool.
- **R24.22 Under 1000 wide** (2026-12-20, codex): Four of five points agree at 836 wide. Sidebar and search stay visible. Group headings and filters remain available in the job list. Opening a result replaced the list and kept navigation.
- **R24.23 Under 640 wide** (2026-12-20, codex): Five of six points agree at 388 wide. Menu, search, back count and bottom actions fit in one column. Tested with local recovery so its file picker replaces the reference inputs. Back returned to the results.
- **R24.24 One job, Padma** (2026-12-20, codex): Padma job has all three columns, selected job and installed filter. Ten of twelve points agree. The full catalogue lists all twelve starters and offers the manual for its first tool, which has no reviewed example.
- **R24.25 One job, Jonaki** (2026-12-20, codex): Jonaki job has the same three columns and selected filter with green surfaces. Ten of twelve points agree. The real first tool offers the manual and the complete group continues below the fold.
- **R7.14 Padma** (2026-12-20, codex): Padma shows six cards, progress by job and 14 known, with raised field and cards on white. Twelve of thirteen colour points agree. Suggestions and counts use real reviewed tools and saved progress.
- **R7.1 With some progress** (2026-12-20, codex): Learn shows 14 known, a per-job summary, course progress and six suggestions. Actual tool names, job totals and the current step come from the saved progress and catalogue. Twelve of thirteen colour points match.
- **R7.2 The first time** (2026-12-20, codex): New profile shows zero known tools and three instructions in place of the bars. All thirteen colour points match. Suggestions are drawn from the reviewed starters and the longer descriptions wrap.
- **R24.3 Tools you know** (2026-12-20, codex): All four colour points match. The count opens newest-first names, dots, descriptions and dates. Fourteen live rows push Nearly there below the fold. Pressing Start over showed confirmation and kept the saved record untouched.
- **F4 What you know** (2026-12-20, codex): Answered the Foremost question in Toolbox, placed its reviewed line twice in Konsole and cleared both without running them. Reopening Learn after restarting the UI showed Foremost in the known list and a new next-level suggestion. Loadout restore, undo, refusal and privacy tests passed.
- **R24.10 It needs a file** (2026-12-20, codex): Same Binwalk prompt and two actions, Put disabled until a file is chosen. The command and 44 px chooser use the shared controls. The action row is sixteen pixels higher in this run.
- **R24.14 A name that is too long** (2026-12-20, codex): The column shows a two-line title, description and a single working manual button. Geist fits the full title on two lines here. The result row elides in the middle with a tooltip as intended.
- **R24.15 Part of a set** (2026-12-20, codex): Same package name, two sentences and one Go to Binwalk action, with no command. The live text wraps to the same lines. The action sits ten pixels higher.
- **F24 A half-typed line is never replaced** (2026-12-20, codex): Typed echo keep into real Konsole and pressed Put in Toolbox. The full warning appeared, the edit and cursor were unchanged and only one shell stayed registered. The PTY regression also refused a focused prompt and accepted a cleared prompt.
- **R24.19 Still reading the tools** (2026-12-20, codex): The four pairs of grey bars use the result row height after a real unanswered request. All ten colour samples match. KWin adds title buttons and the current narrow sidebar switch affects the search field pending M10-11.
