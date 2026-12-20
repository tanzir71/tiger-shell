# What is left of the refinement

Written by `handover/state.py`. Do not edit by hand. Pictures are R, features are F. To see pictures beside ours: `python handover/state.py look`.

**109 of 569 finished.** 431 to do, 29 built, not checked, 103 checked, 6 left out.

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
| M10-13 The recipe page | 6 of 19 | R8.7-17, R20.6, R24.4 | - |
| M10-14 The learning path, with real tools | 0 of 9 | - | R7.13, R24.5, F17, F18, F19, F20, F21, F22, F23 |
| M10-15 Before you leave | 0 of 6 | - | R27.9-14 |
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

- **R8.1 A recipe about a file** (2026-12-20, codex): File card has picker, quoted preview, two-column parts, undo and a fixed action footer. Four of eight points agree. Uses the shared 216 sidebar in catalogue order and keeps actions in the foot as the brief requires.
- **R8.2 No file yet** (2026-12-20, codex): All six points agree. Drop or choose, dimmed file placeholder and disabled actions. The foot explains what is missing.
- **R8.3 That file is not there** (2026-12-20, codex): All six points agree. The inline amber suggestion offers Use it. No command is prepared until the person accepts a real path. Verified with a misspelled local file.
- **R8.4 It is a folder** (2026-12-20, codex): All six points agree. The folder warning and disabled actions stay in place, with the reason beside them.
- **R8.5 A file name with spaces** (2026-12-20, codex): Full absolute path with spaces quoted as one value in a picker chip. Four of six points agree. Retained the option terminator and full path for predictable handling in Terminal.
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
- **R24.20 The tools can’t be read** (2026-12-20, codex): Unavailable catalogue shows the warning, both sentences and Try again in one row. The live frame has title buttons and the narrow header still has the sidebar switch pending M10-11.
- **R26.18 A key file, or a signature** (2026-12-20, codex): The real ksshaskpass window names the example key and shows an empty password field with Cancel and OK. It uses its own lock icon and title. No key or connection was used.
- **R26.1 The file is already there** (2026-12-20, codex): KIO shows the themed title, both dates and the rename field. Its own two side-by-side columns, full paths and file-size comparison make the window larger than the stacked example.
- **R26.2 Delete for good** (2026-12-20, codex): Shift Delete brings up Delete Permanently with all three temporary files and a warning. Dolphin supplies the file list and confirmation checkbox. Both confirmation switches read back as set.
- **R26.3 A script was opened** (2026-12-20, codex): Dolphin asked about setup.sh before running anything. It offers Launch, Cancel and Open with Kate in its own order with Cancel focused. The script setting reads alwaysAsk.
- **R26.4 Which app should open it?** (2026-12-20, codex): Opening an unknown file brings up Choose Application with the desk palette and app icons. The KDE chooser lays out its own category grid, filter and default-app checkbox.
- **R26.5 About a file** (2026-12-20, codex): Properties has the same General, Permissions and Checksums tabs. KIO shows a file icon and more size and location fields, so the native body is taller.
- **R26.6 It could not be done** (2026-12-20, codex): A failed copy into a read-only test folder produced the permission error in a themed KDialog. Only the error icon is red. The system message includes the path and runs wider.
- **R26.8 Hidden characters in what you pasted** (2026-12-20, codex): Konsole stopped the paste and named U+0001. The native warning includes a list, a checkbox and longer labels including Paste without control characters. Cancelled without pasting.
- **R26.9 Something still runs in Terminal** (2026-12-20, codex): Closing Terminal during sleep 99 asked first. The themed controls and divider are present. Konsole shows the running process in a list and puts focus on Cancel.
- **R26.10 An app stopped answering** (2026-12-20, codex): Suspending Kate and asking it to close brought up Not Responding above the editor. KWin names the document, adds Details and expands to fit its warning. Resumed Kate after the grab.
- **R26.11 An app closed by itself** (2026-12-20, codex): All four colours, 340 by 98 panel, warning glyph, both actions and text match. Replayed DrKonqi socket packets because this host sends real crashes outside the container. The shadow is faint in software.
- **R26.13 To see your screen** (2026-12-20, codex): The real ScreenCast request names the caller in the themed chooser. KDE puts screens first here and software compositing leaves previews empty. Cancelled without sharing.
- **R26.14 To move the pointer and type** (2026-12-20, codex): The real Remote Control request names the test app, describes input control and offers Approve and Deny. KDE owns the longer explanation and button styles. Dismissed without granting access.
- **R26.15 To use a shortcut** (2026-12-20, codex): The Global Shortcuts dialog labels the caller and shows Meta+I and an amber conflict icon. KDE supplies its own tall list and buttons. The shortcut was not registered.
- **R26.16 The password store** (2026-12-20, codex): A locked throw-away kdewallet prompted for the password with the same 194 px height. Native KDE uses a separate label, wallet icon and OK. The Kali PAM package includes auto_start, but this container has no password login.
