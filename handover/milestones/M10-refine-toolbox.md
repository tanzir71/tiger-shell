# M10 Refine: the Toolbox, menus and questions

M0 to M9 built the desk. The real Plasma pictures and an audit against the plan (`handover/refine/AUDIT.md`) then showed two kinds of work left: screens that don't look like their pictures or have states nobody drew, and features that came out thinner than planned. M10 to M12 finish both. **M10 is first because the owner named it first: menus, the Toolbox, and every question the system asks.**

**Rule 1 in `AGENTS.md` (don't run the desk) ended with M9.** From here on you run the desk, take its picture, and hold it against ours. How: `handover/refine/COMPARE.md`. Read it once before your first item.

Every item is a list of parts in `handover/refine/states.json`: pictures (`R4.1`) and features (`F5`). `python handover/state.py next` prints what is left of yours. Work like this:

1. `python handover/compare.py --numbers R22.1` gives every size, word and colour of a picture as text
2. Build a few parts, then `python handover/state.py built R22.1 R22.2`. This commits and pushes, so a stop costs you little
3. Take the shot, `python handover/compare.py R22.1 shot.png`, open `build/look/R22.1.png`, answer the 7 questions, fix, repeat
4. `python handover/state.py seen R22.1 "Same. Two more rows of Plasma's at the end, which is allowed"`
5. A feature is `seen` when its `prove` line was really run. Say what came out

Each item also covers the rows of `tests/PARITY.md` and `tests/parity/*.md` marked FIX for its screen. Where those and a picture here disagree, the picture here wins: it is newer.

New icons are in `handover/design/refine/icons/`. Copy the ones you use to `desk/icons/ui/` and run `python -m icons.build` in `desk/`.

### M10-01 Every state on demand, and held against its picture
Files: `tests/container/Dockerfile`, `tests/states/R*.json`, `tests/theme-windows.py`, `tests/desk-shots.sh`, `handover/refine/COMPARE.md`.

First, the test image itself. `tiger-qa:apps` and `tiger-qa:grub` exist only on the computer where M9 was done, and nothing here says how they were made. Run `docker history --no-trunc tiger-qa:apps` there, and write `tests/container/Dockerfile` from it, one stage for each (`apps`, `grub`, `vm`), with `docker build -t tiger-qa:apps --target apps tests/container` in `tests/PARITY.md`. If the image is gone, start from `kalilinux/kali-rolling` and install what `tests/desk-shots.sh` calls. Every later item needs this. Add `wireshark`, `kate`, `firefox-esr` and `qt-style-kvantum` while you are there.

Most pictures show a state the test container can't reach by itself: a phone, a weak signal, a full stick. Make them reachable without hardware. Windows ask the service through `Theme.call` and `Theme.act` (`desk/tigershell/bus.py`, `desk.request(ticket, ...)` answered by `reply(ticket, data)`). Add a test double for that bridge: with `TIGER_STATES=tests/states/R8.json` the bridge answers from the file and never reaches the bus. Shape, one entry per picture:

`{"R8.7": {"window": "toolbox", "open": "toolbox.openRecipe('map-my-network')", "size": [1180, 690], "theme": "monsoon", "text": 100, "answers": {"State recipes": {...}}, "then": "", "type": "", "wait": 1.5}}`

- `tests/theme-windows.py --states R8 OUT` opens each and saves `OUT/R8.7.png`. `STATES` in that file stays for the matrix run
- Plasma widgets read the same data through `Desk.qml`. Give it the same switch, read from the environment at start
- Whole-screen states (menus, notices, Alt Tab): `desk-shots.sh` takes `STATE_SHOTS="R22 R5"` and runs `tests/states/R22.sh`, a list of small steps with `xdotool`, each ending in `grab R22.1`
- The name in every file is `Tanzir` and nothing more personal. No real addresses beyond 192.168.1.x

Write the double, the two runners and the files for R19, R7 and R22. Later items write the file for their own sheets. Done when one command makes a folder of `R7.*.png` and `handover/compare.py` accepts them.

### M10-02 Shared parts, drop-down lists and the question window
Pictures: R19.1-12, R22.9-12, R27.1-8, R27.21-23. Files: `desk/ui/kit/*`, new `kit/Choice.qml`, `kit/Question.qml`, `desk/themes/tokens.json`, `themes/build.py`.

- Every button and field corner 6, also where a window draws its own (`grep -rn "radius:" desk/ui`). `kit/Button.qml` is right already. Focus is one mark everywhere: `accent.soft` behind and a 2 px line inside the foot. No ring
- A switch that waits says Wait and does not move until the change is true (R19.2)
- `Choice.qml` replaces `C.ComboBox` (`Arrivals.qml:110`) and later ones. It opens over its own row with the current choice where it was, uses the menu shape, filters from 9 choices up, and gives the reason beside a grey choice
- `Question.qml`: 372 wide, corner 14, over the middle of its own window, the window behind covered with 62% `surface.window`. Enter is the filled button, Escape is the cautious one. At most 3 buttons. Only one at a time: asking again brings the first one forward
- Waits have one clock (R19.8): nothing under 0.2 s, then the button itself says the verb ("Saving…"), after 1 s a line of words or grey shapes where the result will be, after 5 s how long and Stop, after 10 s what may be in the way. Empty, failed and "the service stopped" have one shape each (R19.7, R19.9). Delete every raw message such as "no answer within 5 s"
- New fixed colours in `tokens.json`, the same in all themes: `island.surface` #08080A, `island.ink` #F4F7FA, `island.muted` #8D8E92, `island.chosen` #1C1D1F, `state.record` #FB5E33. Add them to `02-CONTRACTS.md`

### M10-03 Menus
Pictures: R2.1-7, R2.14-17, R22.1-8, R22.13-19. Files: `themes/build.py` (Kvantum, see M10-05, and the GTK map from line 232), `stick/contents/ui/main.qml`, `layout/org.kde.plasma.desktop-layout.js`, `desk/apps/*.desktop`, new `desk/plasma/menus/`.

Most menus here are Qt's own, so M10-05's widget theme gives them their shape. Do M10-05 first if you take both. What is left is the rows:

- The tiger menu (R2.1) is ours: Save and eject first, no Restart, rows 26, shadow from `frame()` (PARITY row 15 has the recipe: one blurred picture, 8 slices, margins top 22, sides 36, bottom 50)
- Wallpaper (R2.6): the containment's `[ActionPlugins]` settings for `org.kde.contextmenu` switch single rows off. Leave Change the wallpaper and Look
- Files (R2.7): our two rows through a Dolphin service menu in `/usr/share/kio/servicemenus/`: Send to phone, and **Show the command**, which runs `desk xray file PATH`. M10-04 needs it
- Dock apps of ours (R22.4, R22.5): `Actions=` in their `.desktop` files. Plasma adds Keep in dock and Close
- Terminal (R22.3): Konsole reads its right-click menu from `sessionui.rc`. Ship ours in `/usr/share/kxmlgui5/konsole/`
- A clip (R22.2): `island/contents/ui/main.qml`. Our fields (R22.6): `kit/Field.qml`
- GTK (R22.16): `menu`, `.context-menu` and `menuitem` in the GTK css

Allowed differences: rows that Plasma, Firefox or VS Code add by themselves, and their own words. May be skipped with the reason: R22.7, R22.17, and the look-up row in R22.3 if Konsole can't hold it.

### M10-04 The X-ray panel
Pictures: R2.8-13, R2.18. Files: `desk/ui/Xray.qml`, `areas/xray.py`, `cli.py`.

Now: the panel never knows which file is chosen, so every file row shows FILE, and an app without a list shows an empty panel. Do: `desk xray file PATH` (from the service menu above, or a file dropped on the panel) sets the file for this window until it closes. Rows that need a file are grey before that and the foot says so. The chosen row has its sentence and facts under the list, amber when it changes something. No list for this app, the service stopped and nothing in front each get their picture's one card. Copied replaces the word Copy for 1.6 s and the panel stays. Investigate PARITY row 12 (`desk xray` did not open it inside the grab) while you are here.

### M10-05 One widget theme for every program's windows
Pictures: R18.17, R26.7, R26.12, R26.20-22. Files: `themes/build.py`, output `themes/out/<id>/kvantum/`, `desk/install.sh`, `packaging/debian/control`, `theme.py`.

Kate, Files, Terminal, Wireshark and every KDE question draw their buttons, lists and menus with Breeze: outlines, corner 5, blue glow. Kvantum draws them from one SVG and one settings file instead, so one generated theme changes them all. The package is `qt-style-kvantum` (`qt6-style-kvantum` is only an empty one that points to it).

- `build.py` writes `TigerMonsoon.svg` and `TigerMonsoon.kvconfig` per theme from `tokens.json`: button, line edit, menu and menu item, tab, check box, radio, scroll bar, progress, list row, group box without a frame. No outlines: give frame parts the fill's colour. Menus corner 10, buttons and fields 6
- `kdeglobals [KDE] widgetStyle=kvantum`, `~/.config/Kvantum/kvantum.kvconfig` with the theme, both switched by `desk theme`, both recorded by `appearance.py` so `setup --undo` gives Breeze back
- The filled button is the dialog's default button. A destructive one can't be told apart by the style: its red is an allowed difference

Time box: two sessions. If Kvantum fights Plasma (wrong colours in the panel, crashes), keep Breeze with our colours, switch off what `breezerc [Style]` can switch off, and mark the pictures `seen` with what differs. Decide once, write it in `01-DECISIONS.md`.

### M10-06 What Files, Plasma and other programs ask
Pictures: R26.1-6, R26.8-11, R26.13-19. Files: mostly none. `desk/plasma/config/defaults.sh`, `packaging/`.

The words belong to those programs. Ours are the shape (M10-05), which of them appear at all, and the defaults:

| Picture | How to bring it up in the container | What is ours |
|---|---|---|
| R26.1 | `kioclient copy a.txt folder/` where it exists | shape |
| R26.2 | Shift Del in Dolphin | `kiorc [Confirmations] ConfirmTrash=false`, `ConfirmDelete=true` |
| R26.3 | double click a script | `kiorc [Executable scripts] behaviourOnLaunch=alwaysAsk` |
| R26.4, R26.5 | `kioclient exec x.unknown`, `kioclient openProperties x` | shape |
| R26.8 | paste text with a hidden control character into Konsole | shape |
| R26.9 | close Konsole while `sleep 99` runs | shape |
| R26.10 | `kill -STOP` a window's process, then close it | shape |
| R26.11 | `kill -SEGV` Kate | our notice instead of the crash window: find how the installed Plasma starts it (`systemctl --user cat 'drkonqi-coredump-launcher@'`) and put our own small program in its place with a drop-in |
| R26.13 to R26.15 | call the portal (ScreenCast, RemoteDesktop, GlobalShortcuts) with `gdbus` | shape |
| R26.16 | `kwallet-query` | `kwalletrc`: no first-run wizard, one wallet, opened by the sign-in password through `pam_kwallet6` |
| R26.17 to R26.19 | a small LUKS file on a loop device, `ksshaskpass`, NetworkManager's mock | shape. May be skipped if the container can't hold the device |

Also keep these from ever showing: Plasma's Welcome Centre, Discover's update notice, KDE's feedback question, the browser's "make me the default".

### M10-07 Commands for every tool
**Defensive workflow revision.** Apply the defensive scope to M10-07 through M10-09. All 94 starting lines must run or accept local evidence. For the 47 remaining packages provide an explicitly labelled Tiger Shell review, with a built-in example and an equivalent review of the person's own files. These reviews work independently of the named package. Use local projects for the five web matches and the consent example. Preserve real package installation states using the ordinary utilities. This replaces the earlier requirements below for unchanged operational examples.

Features: F1, F2. Files: `docs/data/tool-examples.json`, `areas/tools.py`.

**The largest gap in the desk.** `tools.json` has a first line for 94 tools. The desk shows one only if `tool-examples.json` has reviewed it, and that file holds 42 harmless utilities. So nmap, ffuf, Burp Suite, sqlmap, hashcat and 47 more say they have "a description and comparison only", while the website shows their line. The owner's rule is that nothing needed is taken away: a beginner becomes advanced by seeing the real command, explained.

Add the other 52: `[template, what the program does here, its limit]`. Every token needs an explanation: `_WORDS` is shared by all tools and `-u` means different things, so let an example carry its own words: a fourth field, `{"-u": "The address. FUZZ is the part it changes.", "-w": "The list of names to try."}`, read before `_WORDS`. Explain from each tool's own manual page in the container, never from memory. The lines stay as they are in `tools.json`: they point at this computer, a sample range or the practice site, and the person presses Enter. Tools that touch a network or a site get a limit that says so: "Only on a network you own or may test."

`save` after every ten. Update the counts on the manual page `find-a-tool`, and the sentence "Only reviewed examples reach the terminal" in the contracts: it stays true, with 94.

### M10-08 Find a tool
Pictures: R7.3-4, R24.1-2, R24.18-21. Features: F3. Files: `Toolbox.qml`, `areas/tools.py`, `find.py`, `docs/assets/js/toolbox.js`, `02-CONTRACTS.md` Search results.

- Stop words, one list for all three readers: what, is, my, the, a, an, how, do, i, to, on, in, of, for, who, are, there, that, this, it, its, with, can, does, doesn't, don't, site's (PARITY row 19 explains why this alone finds only ffuf)
- Then a new job question. Add to `tools.json` `asks`: a list of `{say, tools}`, first "find pages my site doesn't link to": ffuf, gobuster, feroxbuster, dirsearch, wfuzz. Write 30, two for each job. A sentence that shares two or more words with one of them, after stop words, lists its tools in that order, with the heading "5 tools find pages a site doesn't link to"
- Rows: name, what it does, the drawback as the second line (`limit`, else the other tool and why), level dots, then Start here, the number of recipes, or Not installed (now "Missing")
- A job opens as four parts by level, only the first open (R24.1). The chips filter by facts the data has: installed, has a ready line, no `sudo`
- Typed letters in `accent.base`. Nothing found: three examples to press. Loading: grey rows of the real height

### M10-09 The tool's own column
Pictures: R7.5-12, R24.6-17. Features: F24. Files: `ToolDetail.qml`, `tiger.zsh`, `terminal.py`.

Now: every state stacks in one long column, "Close question" is the filled button, the result of Put is a small grey line at the end. Do: name and dots, one sentence, command, its parts in two columns (the flag in `code.flag`), facts, the buttons, and After this as one sentence at the foot. The main button is always the next sensible thing. While a question is open there is no main button.

F24: in `tiger.zsh` `_tiger_receive`, when `$BUFFER` is not empty write a one-word answer file `busy` instead of setting it, and `terminal.put` returns "There is a half-typed line in Terminal. Finish or clear it first." Every place that uses Put shows that sentence: Toolbox, Recipes, X-ray, Shortcut, launcher.

Installing (R24.6, R24.7): watch `/var/lib/dpkg/status` with the watcher the service already has. Offline and Leave no trace are said before the line, not after.

### M10-10 Learn, and what you know
Pictures: R7.1-2, R7.14, R24.3. Features: F4. Files: `Toolbox.qml`, `areas/tools.py`, new state file `tools.json` in the state folder, `02-CONTRACTS.md`.

Now: Learn repeats the same six utilities on the right under "This session". Do: `{"ffuf": {"asked": "2026-12-20", "used": 2, "last": "2026-12-20"}}`, written by the question and by every Put of a tool's line. Known is asked and used twice. Learn suggests six: the next level in the jobs you have started, then the starting tool of jobs you have not. The right column is per job, first time it explains how this works in three lines. "You know 14 tools" opens the list (R24.3). A loadout carries it, like the path's progress.

### M10-11 The Toolbox in smaller windows
Pictures: R20.4-5, R24.22-25. Files: `Toolbox.qml` `compact` and `narrow`.

Under 1000 wide the right column opens over the list, with Back. Under 640 the sidebar goes behind Menu: today that button says Jobs and hides Learn, Find, Recipes and Practice sites too. At 150% text the sidebar goes behind Menu under 1240 (R20.4), so the limits grow with the text. The sidebar's jobs scroll, its four places don't.

### M10-12 Recipes that do what they say
Features: F5-F16. Files: `desk/registry/recipes/*.yaml`, `recipes.py`, `areas/recipes.py`, `areas/devices.py`, `02-CONTRACTS.md` Recipe cards.

The owner requested defensive workflows for the open items. This revision keeps the original IDs and the 24-card order. It uses local evidence and labelled examples. The earlier active probing and automated form testing brief is superseded. Never describe old Watch observations as a live count. No report contacts a website, gateway or other device.

- F5. Summarize Watch history on the marked connection, including last observations. A known device and its address appear. An old connection token fails.
- F6. Open the selected record from Look closer and show first and last observation, name and count. Select an existing record and reject an address absent from Watch.
- F8. Compare a router client CSV with Watch on the marked connection. An unseen hardware address in a local export is flagged and invalid rows are counted.
- F9. Check a saved PEM certificate against the active IPv4 gateway with OpenSSL. Use a synthetic local certificate and check the gateway match, dates and changed permission.
- F11. Read stack indicators in project and server configuration files. Identify PHP and Nginx from the sample and local project, plus Express from the other example.
- F12. Read explicitly configured TLS versions from saved server settings. Show TLSv1.2 and TLSv1.3 from a local file and leave out comments.
- F13. Compare saved HTML and PHP pages with links in the same project. Find an unlinked sample page and leave out linked pages and symlinks.
- F14. Read form methods, names and types in a local HTML document. Show a search field in the labelled example and omit values from a local form.
- F15. Choose a built-in example or a site marked with explicit permission. An unmarked or revoked origin cannot be used. Temporary sessions leave no mark on disk.

Keep F7 (own traffic in Terminal), F10 (private estimate) and F16 (order and undo) as verified. Each saved site is one HTTP or HTTPS origin. The two practice choices use built-in examples and work offline. Network permission still applies to one active connection. The person can copy a reviewed line or place it in Terminal.

### M10-13 The recipe page
Pictures: R8.1-17, R20.6, R24.4. Files: `Recipes.qml`, `Toolbox.qml`, `areas/recipes.py`.

- The network card shows only for cards that need the network (`Recipes.qml:217`). Today a recipe about a photo talks about Wi-Fi
- The command is one block, 54 high, mono 13. Values are chips in it, with a list where there is one to choose from. Wraps between words only
- Parts are rows with the flag in two columns. One facts row with icons. The buttons sit in the foot
- "This card is no longer available on the current connection." (line 66) becomes the amber sentence of R8.10 when the network changed
- A button that can't be pressed says why beside it
- The list (R24.4) opens first. The sidebar stays the Toolbox's 216 wide one, not a second 138 wide one

### M10-14 The learning path, with real tools
Pictures: R7.13, R24.5. Features: F17-F23. Files: `registry/paths/web-apps.yaml`, `learn.py`, `LearningPath.qml`, the manual page `web-apps-path`.

**Owner direction for M13-01.** Use defensive investigation for the six middle steps. The shipped path reads a deployment record, compares the menu with an inventory, follows a request edit, separates public errors, selects open findings and writes a local check for form labels. Keep the same step IDs, the first browser observation and the final report. The original F17–22 tool requirements below are superseded and recorded as skipped. F23 still applies to the local commands.

Seven of the eight steps never touch a tool: they ask for words in a sentence about a form. M5-05 asked for the real thing, on the practice sites, with help that fades.

| Step | Tool | The full line |
|---|---|---|
| 1 See what a page really sends | Browser | as now |
| 2 Name the technology behind a site | WhatWeb | `whatweb http://127.0.0.1:42001` |
| 3 Find pages it doesn't link to | ffuf | `ffuf -w /usr/share/wordlists/dirb/common.txt -u http://127.0.0.1:42001/FUZZ` |
| 4 Stop a request and change it | Burp Suite | a sentence: Turn Intercept on, change the username, press Forward |
| 5 Test a form for database leaks | sqlmap | `sqlmap --batch -u "http://127.0.0.1:42000/rest/products/search?q=apple"` |
| 6 Check for known problems | Nuclei | `nuclei -u http://127.0.0.1:42001 -t http/technologies/` |
| 7 Write a check nobody has written | Nuclei | `nuclei -u http://127.0.0.1:42001 -t my-check.yaml`, with a starting file that has one gap |
| 8 Explain it so someone can fix it | Slate | as now |

Check each line in the container first, and that Nuclei's templates are on the stick and work offline. `check()` splits with `shlex`, knows the program, its flags and their values, and answers with a sentence per missing part from a new `why` map in the step: `{"FUZZ": "You left out where the words go. Add FUZZ to the address."}`. Then Put in Terminal wakes up. `where` may be either practice site. Saved progress keeps its step ids: map the old ones to the new in `progress()`.

### M10-15 Before you leave
Pictures: R27.9-14. Files: new `areas/leave.py`, `kit/Question.qml`, `control` and `stick` widgets, `defaults.sh`.

Save and eject, Shut down, Log out and Sleep go through one function. It asks what would be lost: a recording (`areas/capture.py`), a copy of the stick, files on their way (`areas/phone.py`), and shows R27.9 only if something would be. Wait, then leave does it by itself. An app that refuses to close is named at once (R27.10): Plasma's session end tells us which. After 60 s nothing is forced: the desk stays. The power button and Ctrl Alt Del open R27.14: `ksmserverrc [General] confirmLogout=false`, the power button in `powerdevilrc` set to do nothing, and both keys bound to `desk ui toggle leave`. At 3% battery the desk counts 60 seconds (R27.13).

### M10-16 Admin prompts that name their job
Pictures: R5.12-17. Features: F25. Files: `desk/polkit/*.policy`, the three callers, `packaging/`.

Three new policies beside the stick's: `…practice.policy`, `…watch.policy`, `…login.policy`, each with its helper's `exec.path`, an icon and the sentence in the picture. Install them, and add the ids to `02-CONTRACTS.md`.

Watch: `auth_admin_keep` lasts about 5 minutes and Watch looks every 10, so it would still ask every time. Start one long-lived helper per sign-in instead: approved once, it waits on its pipe, does one check when told, and ends when the pipe closes. `practice-session` already works this way.

The prompt's window is Plasma's, so its layout is an allowed difference. The words, the icon and the colours are not.
