# Audit: what was planned, and what was built

20 December 2026, at commit `81fa03c`. Every low and medium effort item of the plan, held against the code, the data files and the real Plasma screenshots. **Use this to cross-check:** each row says which refinement item takes it, and each gap is a line in `states.json` with its own proof (`python handover/state.py states F5`).

**How it was done.** Each brief was read beside the files it produced. Recipes, tools, paths, intents, shortcut lists and the tldr list were counted and read line by line. Screens were judged from the screenshots taken in the container. Nothing was run on a real computer or phone, so "As planned" means the code does what the brief says, not that it was seen working on hardware. M9-05, M9-08 and A6 are for that.

## In short

| | As planned | Works, looks different | Thinner than planned | Waits for the owner |
|---|---|---|---|---|
| Desk, 65 items | 39 | 11 | 12 | 3 |
| Phone, 23 items | 18 | 0 | 1 | 4 |

The base is sound: the service, the list of controls, packages, themes, phone link, speech and security work match their briefs. **What came out thin is the part that makes this more than a theme: learning.** Four items were marked built while their content was swapped for something smaller and safer.

1. **The Toolbox has no command for the tools people open it for.** nmap, ffuf, Burp Suite, sqlmap: "description and comparison only". The website shows their first line. The desk leaves it out
2. **Ten recipes do less than their title.** "Map my network" prints this computer's own routes. "What is this site built with" prints 80 lines of a file
3. **The learning path never uses a tool.** Step 5, about sqlmap in the plan, asks for the sentence "Show a useful message and keep database details in a private log"
4. **Shortcut became a list of labels.** The owner's app presses keys. This one shows them

**Why it happened, so it doesn't happen again.** `AGENTS.md` says never to run a security tool against anything. That rule is about the agent's own work. It looks as if it was read as a reason not to show these tools to the person. The plan says the opposite: nothing is stripped out, so that a beginner can become an expert. Second, M0 to M8 were built without looking at the result, as asked, and M9 checked that things work, not that they are what was planned. `AGENTS.md` now says both plainly, and `state.py ship` asks for proof of each part.

## Verdicts, item by item

- **As planned**: does what the brief says. Small things may still be listed
- **Works, looks different**: the function is there, the screen is not like its picture, or has moments nobody drew
- **Thinner than planned**: something the brief asked for is missing or was replaced
- **Waits**: needs hardware, a key or an account that an agent doesn't have

**M0 Open the repo**

| Item | Verdict | What is different | Where it goes |
|---|---|---|---|
| M0-01 The public repository | As planned | - | - |
| M0-02 The website goes live | As planned | - | - |

**M1 The website**

| Item | Verdict | What is different | Where it goes |
|---|---|---|---|
| M1-01 Landing page, first half | **Thinner than planned** | Sentences on L01, L02, L03, L06 and L07 read as if those ideas exist | M12-17, F49 |
| M1-02 Landing page, second half | **Thinner than planned** | The same | M12-17, F49 |
| M1-03 Landing page, the rest | As planned | Says 600+ tools, the Toolbox says 396 | M12-17, F51 |
| M1-04 Roadmap page | As planned | - | - |
| M1-05 Download page | **Thinner than planned** | Offers a phone app that Android refuses to install | M12-17, F50 |
| M1-06 Toolbox page | As planned | Has the first line of 94 tools, which the desk does not. Finds nothing for a sentence | M10-08, F3 |
| M1-07 Manual and the first pages | As planned | - | - |
| M1-08 Every page on a phone | As planned | - | - |
| M1-09 Finishing touches | As planned | - | - |

**M2 The core**

| Item | Verdict | What is different | Where it goes |
|---|---|---|---|
| M2-01 Project layout and installer | As planned | - | - |
| M2-02 One list of settings and commands | As planned | - | - |
| M2-03 The desk command | As planned | - | - |
| M2-04 The background service | As planned | Any program can answer its notices (issue 34) | M12-16, F48 |
| M2-05 Commands land in the terminal, never run | As planned | Replaces a half-typed line (issue 34) | M10-09, F24 |
| M2-06 Finished text into any app | As planned | Spoken words stay in the clipboard history (issue 34) | M12-08, F44 |

**M3 The look**

| Item | Verdict | What is different | Where it goes |
|---|---|---|---|
| M3-01 Four themes from one colour file | As planned | Covers our windows and Plasma. Buttons and lists in Kate, Files and KDE questions are still Breeze | M10-05 |
| M3-02 Top bar and dock | Works, looks different | Shadows, states of every icon, what gives way when it is narrow. Menus of GTK and Electron apps can't reach the bar on Wayland: settled | M11-08, M11-10 |
| M3-03 Window buttons and corners | Works, looks different | A 4 px ring in a third colour around Terminal and Files | M11-05 |
| M3-04 App icons | As planned | - | - |
| M3-05 Login, lock and start-up screens | Works, looks different | The lock screen is Plasma's own | M12-14, M12-15 |
| M3-06 A wallpaper from your own stick | As planned | - | - |
| M3-07 One switch repaints everything | As planned | - | - |

**M4 Every day**

| Item | Verdict | What is different | Where it goes |
|---|---|---|---|
| M4-01 Shared window parts | Works, looks different | Drop-down lists, questions, waits and empty states have no shared shape | M10-02 |
| M4-02 Launcher that understands plain words | **Thinner than planned** | 50 of 60 phrases. Cheat-sheet lines and your own lines can't be found. No signs at the start | M11-04, F35-F37 |
| M4-03 Control centre | Works, looks different | Tiles that say Unavailable, subtitles that say On | M11-11 |
| M4-04 X-ray | Works, looks different | Never knows which file you chose, so every file row says FILE | M10-04 |
| M4-05 Clipboard in the bar | **Thinner than planned** | Clips per workspace, but nothing makes, names or switches a workspace. The Shelf of picture 4.1 was not in the brief | M11-09, F38; M12-19, F52 |
| M4-06 One key arranges the windows | As planned | Five windows or more, and windows that won't shrink | M11-17 |
| M4-07 Capture | Works, looks different | White in Padma. Owner chose the small bar with Photo and Video | M12-07 |
| M4-08 Connections that come back | Works, looks different | Wording of what happened and when | M12-06 |

**M5 Learning**

| Item | Verdict | What is different | Where it goes |
|---|---|---|---|
| M5-01 Plain words for every tool | As planned | - | - |
| M5-02 The Toolbox app | **Thinner than planned** | **42 of 94 tools have their first line.** Missing: nmap, ffuf, Gobuster, sqlmap, WhatWeb, Nuclei, Burp Suite, Hydra, hashcat, John and 42 more, and 10 of the 15 starting tools. Nothing remembers what you know. A sentence finds nothing | M10-07 to M10-11, F1-F4 |
| M5-03 Cheat-sheet that follows the terminal | **Thinner than planned** | **Shortcut lost its name, its small panel and its point: pressing a tile does nothing.** No editing, no adding apps. Commands: 63 everyday ones, so nmap shows an empty sheet | M11-01 to M11-03, F26-F34 |
| M5-04 Recipe cards | **Thinner than planned** | **10 of 24 cards do something smaller than their title says.** No card says how to undo | M10-12, M10-13, F5-F16 |
| M5-05 The first learning path | **Thinner than planned** | **7 of 8 steps never touch a tool.** They ask for words about a web form | M10-14, F17-F23 |
| M5-06 Practice sites on the stick | As planned | DVWA's PHP can reach the network (issue 33) | M12-13, F47 |

**M6 Built-in apps**

| Item | Verdict | What is different | Where it goes |
|---|---|---|---|
| M6-01 Slate, your notes | As planned | Export to PDF is there | - |
| M6-02 Ingle, one workspace per client | As planned | "Signs out and erases" on the site was not found in the code | M12-17 |
| M6-03 SayDraft runs on Linux | As planned | - | - |
| M6-04 Hold a key and talk | Works, looks different | Doesn't name its source, and most moments have no picture | M12-08 |
| M6-05 Loadouts | As planned | Says nothing about what it can't restore | M12-09 |

**M7 The phone, from the desk**

| Item | Verdict | What is different | Where it goes |
|---|---|---|---|
| M7-01 One link over Wi-Fi and Bluetooth | As planned | Starts Bluetooth and listens before anyone opens Phone, also in the private modes (issue 36) | M12-04, F39, F40 |
| M7-02 The phone panel | Works, looks different | Owner chose four tabs after it was built. Only transfers are there | M12-01, M12-02 |
| M7-03 Arrivals | Works, looks different | - | M12-03 |
| M7-04 The phone as a microphone | As planned | - | - |
| M7-05 Quick commands | As planned | - | - |
| M7-06 A new device joined | As planned | Look closer opens the wrong recipe. Asks for the password every 10 minutes (issue 35) | M10-12, F6; M10-16, F25; M12-05 |

**M8 The stick**

| Item | Verdict | What is different | Where it goes |
|---|---|---|---|
| M8-01 Packages | As planned | - | - |
| M8-02 An image with every Kali tool | As planned | The recipe is there. No image was ever built | M9-09, owner |
| M8-03 Three ways to start | **Thinner than planned** | **Touch nothing does not stop Plasma from opening the computer's drives**, and My desk asks for the passphrase of every encrypted disk (issue 36). More shows an error from GRUB | M12-04, F39-F43; M12-14 |
| M8-04 Save your work, locked | **Thinner than planned** | A copy goes into a file, not onto a second stick. Nothing can put a copy back | M12-11, M12-12, F45, F46 |
| M8-05 Your first ten minutes | As planned | Some of its moments have no picture | M12-10 |
| M8-06 The manual, offline | As planned | New pages are needed as M10 to M12 ship | - |
| M8-07 Signed downloads | As planned | Scripts only, never used for real | M9-09, owner |

**M9 Test and fix**

| Item | Verdict | What is different | Where it goes |
|---|---|---|---|
| M9-01 The website, everywhere | As planned | - | - |
| M9-02 The desk on real Kali | As planned | In a container and a virtual machine | - |
| M9-03 Every theme, every screen | **Thinner than planned** | Shipped with the 32 differences in tests/PARITY.md open | M10 to M12 |
| M9-04 Bangla and English into every app | As planned | - | - |
| M9-05 Phone and desk together | Waits | Two Android phones, a laptop | Owner |
| M9-06 Memory and battery | As planned | At rest, in a container. No battery was measured | M9-08 |
| M9-07 Security review | As planned | Left issues 33 to 36 open | F24, F25, F39-F44, F47, F48 |
| M9-08 Three real computers | Waits | Three computers and a stick | Owner |
| M9-09 The first build | Waits | A Linux computer with 120 GB free, the release key, the storage | Owner |

## The phone app

**A1 Pairing**

| Item | Verdict | What is different | Where it goes |
|---|---|---|---|
| A1-01 The app and its look | As planned | - | - |
| A1-02 Link over Wi-Fi | As planned | - | - |
| A1-03 Find my desk | As planned | No picture for nothing found or different codes | A7-01 |
| A1-04 Link over Bluetooth | As planned | - | - |
| A1-05 Stay connected | As planned | No picture for a stopped link | A7-02, A7-03 |

**A2 Trackpad and typing**

| Item | Verdict | What is different | Where it goes |
|---|---|---|---|
| A2-01 Trackpad | As planned | - | - |
| A2-02 Type a finished sentence | As planned | - | - |
| A2-03 Keys you don't have on a phone | As planned | - | - |
| A2-04 Works before the desk is awake | As planned | - | - |

**A3 Files**

| Item | Verdict | What is different | Where it goes |
|---|---|---|---|
| A3-01 Send to the desk | As planned | Waiting, failed and Bluetooth only have no picture | A7-02, A7-04 |
| A3-02 Receive from the desk | As planned | - | - |
| A3-03 Arrivals | As planned | - | - |

**A4 Speaking and answering**

| Item | Verdict | What is different | Where it goes |
|---|---|---|---|
| A4-01 Hold to talk | As planned | Nothing heard has no picture | A7-04 |
| A4-02 Notices from the desk | As planned | - | - |
| A4-03 Quick commands | As planned | - | - |

**A5 Finish**

| Item | Verdict | What is different | Where it goes |
|---|---|---|---|
| A5-01 Larger text with two fingers | As planned | - | - |
| A5-02 Settings and paired desks | As planned | - | - |
| A5-03 Bangla and English | As planned | - | - |
| A5-04 A file you can install | **Thinner than planned** | The APK is unsigned, so Android refuses it | A7-05, F53 |

**A6 Test and fix**

| Item | Verdict | What is different | Where it goes |
|---|---|---|---|
| A6-01 Three phones, two Android versions | Waits | Real phones and a desk | Owner |
| A6-02 Every keyboard we promise | Waits | Real phones and a desk | Owner |
| A6-03 Large files and lost connections | Waits | Real phones and a desk | Owner |
| A6-04 Permissions and privacy | Waits | Real phones and a desk | Owner |

## Issues on GitHub

| Issue | About | Where it goes |
|---|---|---|
| 24 | Progress in the Toolbox | M10-10 |
| 25 | Phone window, tabs | M12-01 to M12-03 |
| 26 | Launcher signs, header of the sheet | M11-03, M11-04 |
| 27, 28 | Window titles, popups, Connections | M11-05, M11-06, M11-09, M11-11, M12-06 |
| 29 | The Toolbox against its pictures | M10-08 to M10-14 |
| 30 | Bar, island, Padma | M11-08, M11-09, M12-07, M12-14 |
| 31 | Owner's decisions | Taken in `01-DECISIONS.md`, built in M11-05, M12-07 to M12-09 |
| 32 | What a paired phone may do | Closed by the owner: a paired phone is trusted. Nothing to build. Two of its points moved to 36 |
| 33 | Practice site | M12-13 |
| 34 | Notices, half-typed lines, spoken words. Its first point is fixed already | M10-09, M12-08, M12-16 |
| 35 | Admin prompts | M10-16 |
| 36 | Start modes | What can be built now: M12-04. What needs a real stick: M9-08 |

Close an issue when the parts that settle it are `seen`, and say which picture or command showed it.

## In the owner's own apps, but never planned here

Not gaps. Nobody decided on them, so they are listed for the owner and **not to be built** until he moves one into the roadmap.

| App | What it has that the desk doesn't |
|---|---|
| Nabbit | Watching the downloads folder, turning pictures into other formats, a timer, quick notes |
| Shortcut | 39 apps with lists. The desk has 9, M11-02 makes it 17. Only apps that exist on Linux make sense |
| SayDraft | Meeting capture. Switched off on purpose in `tools/saydraft` |

**Also planned by nobody:** a way to update the stick itself to a newer release. "Check for updates" refreshes lists, and the manual doesn't say how to move to a new release. Once M12-12 is built there is an answer: save a copy, make the new stick, put the copy back. M12-12 writes that into the manual.
