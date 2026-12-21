# Roadmap

Written by `handover/state.py`. Do not edit by hand. The same data drives the roadmap page on the website.

Built means the code is in. Tested comes at the end, for everything at once.

## The desk: 117 of 125 built

### M0 Open the repo (2 of 2)

A public home for the code, and an address for this page.

| Item | State | Note |
|---|---|---|
| M0-01 The public repository | Built | The code has a public home |
| M0-02 The website goes live | Built | Follow each push on the live roadmap |

### M1 The website (9 of 9)

Landing page, this roadmap, downloads, manual and the tool finder.

| Item | State | Note |
|---|---|---|
| M1-01 Landing page, first half | Tested | The opening reached first contentful paint in 0.68 to 1.09 seconds on a simulated slow phone. |
| M1-02 Landing page, second half | Tested | Checked heading order, screenshots, links and narrow layouts across the feature sections. |
| M1-03 Landing page, the rest | Tested | Checked the comparison, inline links and closing buttons with keyboard navigation and axe. |
| M1-04 Roadmap page | Tested | All 13 contents links opened their sections and no progress label was clipped at 1100 pixels. |
| M1-05 Download page | Tested | Checked all four desktop and phone release combinations using local sample data. |
| M1-06 Toolbox page | Tested | Opened 396 entries, all 16 filters and a search by keyboard. Orca read the results in Firefox. |
| M1-07 Manual and the first pages | Tested | Checked all 32 articles and the chapter list with scripts off. Orca read headings and copy buttons. |
| M1-08 Every page on a phone | Tested | Checked 38 pages at 14 widths from 320 to 1920 pixels with no horizontal page overflow. |
| M1-09 Finishing touches | Tested | Verified 38 unique titles, one main heading and description per page, the error page and 37 sitemap entries. |

### M2 The core (6 of 6)

The parts under the desk that everything else uses.

| Item | State | Note |
|---|---|---|
| M2-01 Project layout and installer | Tested | Installed and removed on a systemd Kali guest; system files gone after uninstall |
| M2-02 One list of settings and commands | Tested | Every control dispatched with undo; Wi-Fi-free switches toggled and restored in Plasma 6.7.4 |
| M2-03 The desk command | Tested | desk list, why, get, set, undo, setup and theme in a Kali Plasma session |
| M2-04 The background service | Tested | Service and windows ran under systemd user units through setup, undo and theme changes |
| M2-05 Commands land in the terminal, never run | Tested | Real interactive Zsh prompt received lines without running them |
| M2-06 Finished text into any app | Tested | Bangla, English and mixed lines reached Konsole, Kate, Firefox, VS Code, Slate and Ingle whole, typed and pasted from a clip, with the old clipboard back every time: 33 of 33 again after the desk began taking the window in front only from KWin |

### M3 The look (7 of 7)

Four themes, the bar, the dock, window buttons, login and wallpaper.

| Item | State | Note |
|---|---|---|
| M3-01 Four themes from one colour file | Tested | All 76 desk windows in each of the four themes at 1280 by 720 with 100% and 150% text, 1440 by 900 and 1920 by 1080, with no clipped or faint text |
| M3-02 Top bar and dock | Tested | Bar, dock and four widgets placed, then the original panels restored |
| M3-03 Window buttons and corners | Built | All four themes now have rounded title bars and window buttons on the right |
| M3-04 App icons | Built | Dock apps now have matching tiles and clear small icons in light and dark themes |
| M3-05 Login, lock and start-up screens | Built | A still tiger at start-up and a keyboard-friendly sign-in screen with a Caps Lock warning |
| M3-06 A wallpaper from your own stick | Built | Weave a wallpaper from this stick and keep it at the size of your screen |
| M3-07 One switch repaints everything | Built | Change the whole desk with one command and choose separately whether to update the login screen |

### M4 Every day (8 of 8)

What you touch all day.

| Item | State | Note |
|---|---|---|
| M4-01 Shared window parts | Built | Choose themes, wallpapers and text size in the new Appearance window with shared keyboard controls |
| M4-02 Launcher that understands plain words | Built | Find apps, settings, tools and notes with everyday phrases in English and Bangla |
| M4-03 Control centre | Built | Check Wi-Fi cards, mute the microphone and see what the stick saves from Control centre |
| M4-04 X-ray | Built | Read 103 commands for nine apps and the desk, then copy a line or place it in Terminal |
| M4-05 Clipboard in the bar | Built | Search, pin and paste text from the clipboard on each workspace |
| M4-06 One key arranges the windows | Built | Arrange windows with Meta and Enter, press again to put them back, and find all twelve shortcuts in the manual |
| M4-07 Capture | Built | Capture a window, record an area or copy English and Bangla words from the screen |
| M4-08 Connections that come back | Built | Choose which Wi-Fi networks and paired devices reconnect, check a new router and keep a hotspot as a spare |

### M5 Learning (6 of 6)

Find a tool, understand it, then use it without help.

| Item | State | Note |
|---|---|---|
| M5-01 Plain words for every tool | Built | Read what all 396 tools do in under 15 words each and compare them with related tools |
| M5-02 The Toolbox app | Built | Search 396 tools offline, compare their uses and send one of 42 explained examples to Terminal for editing |
| M5-03 Cheat-sheet that follows the terminal | Built | See 133 shortcuts across nine lists, read offline examples for 63 commands and save your own lines |
| M5-04 Recipe cards | Built | Read 24 recipe cards, check what each command changes and place the line in Terminal for review |
| M5-05 The first learning path | Built | Practise eight web app checks with examples, fill-in-the-blank notes and progress saved on your desk |
| M5-06 Practice sites on the stick | Built | Start DVWA or Juice Shop from Toolbox with a local address check and automatic shutdown when the desk closes |

### M6 Built-in apps (5 of 5)

Notes, client workspaces, speech, and your setup in one file.

| Item | State | Note |
|---|---|---|
| M6-01 Slate, your notes | Built | Package Slate with a welcome sheet in Notes, Markdown file associations and colours that follow the desk |
| M6-02 Ingle, one workspace per client | Built | Let Ingle put background apps to sleep after ten minutes and choose which ones stay awake for alerts |
| M6-03 SayDraft runs on Linux | Built | Package SayDraft for offline Bangla and English speech with a local model and an isolated Linux worker |
| M6-04 Hold a key and talk | Built | Hold Meta+H to speak in Bangla or English, release to write, or press Escape to discard the recording |
| M6-05 Loadouts | Built | Save your desk in one readable loadout, review each change in Appearance or Terminal and undo the whole set together |

### M7 The phone, from the desk (6 of 6)

Pairing, files, the microphone and a word when something new appears.

| Item | State | Note |
|---|---|---|
| M7-01 One link over Wi-Fi and Bluetooth | Built | Use one KDE Connect pairing over Wi-Fi and Bluetooth and remember your main phone when it goes offline |
| M7-02 The phone panel | Built | Compare pairing codes, choose what your phone can do, ring it and send files from the dock or Terminal |
| M7-03 Arrivals | Built | Review arrivals on both devices, set copy rules and check the receipt from your phone before moving a file to the bin |
| M7-04 The phone as a microphone | Built | Dictate from a paired phone with SayDraft, cancel with Escape and keep recordings out of Downloads |
| M7-05 Quick commands | Built | Lock, change themes, arrange windows or ring the desk from your phone, and approve screenshot requests on the desk |
| M7-06 A new device joined | Built | See new devices on a network you own, recognise private addresses and save a name for each device in Watch |

### M8 The stick (7 of 7)

Everything above, on one USB stick that starts any PC.

| Item | State | Note |
|---|---|---|
| M8-01 Packages | Built | Add the Debian package builder, signed local package source and one-time setup for new Plasma accounts |
| M8-02 An image with every Kali tool | Built | Pin the Kali snapshot and add the live image recipe with every Kali tool. The ISO has not been built yet. |
| M8-03 Three ways to start | Built | Choose My desk, Leave no trace or Touch nothing at startup and check the current mode beside the tiger. |
| M8-04 Save your work, locked | Built | Review the boot stick before creating encrypted storage, see what fills it and save a locked copy on another drive. |
| M8-05 Your first ten minutes | Built | Choose a keyboard and theme, set up saving, connect your phone and try a search in the five-step welcome guide. |
| M8-06 The manual, offline | Built | Open Help from the tiger menu to search and read all 32 manual pages without a connection. |
| M8-07 Signed downloads | Built | Prepare signed downloads and a torrent, then show the release only after every public file has been verified. No image is out yet. |

### M9 Test and fix (6 of 9)

Nothing was tested on the way here. All of it happens now.

| Item | State | Note |
|---|---|---|
| M9-01 The website, everywhere | Tested | Seven browser tests passed. Orca read the home page, Toolbox and a manual article in Firefox on Kali. |
| M9-02 The desk on real Kali | Built | Tested on Kali with Plasma: install, every key and window, setup undo that brings back your colours and wallpaper, and a clean uninstall |
| M9-03 Every theme, every screen | Built | Every desk window checked in all four themes at 1280 by 720, 1920 by 1080 and 150% text, and every screen compared with its picture. The launcher now shows its search results, Copy buttons and pasting finished words no longer time out, and the dock, popups, control centre, login and start menu sit closer to the pictures. What is left is listed in issues #24 to #31. |
| M9-04 Bangla and English into every app | Built | Bangla, English and mixed lines now go into Konsole, Kate, Firefox and VS Code whole, from finished speech words and from a Nabbit clip, and the clipboard you had comes back each time. Launcher results also rank closer to the picture: nmap shows for what is on my network. Slate, Ingle, the phone and the microphone get checked on real hardware. |
| M9-05 Phone and desk together | Paused | Needs hardware: two Android phones (one with our app, one with the official KDE Connect app), a laptop with Wi-Fi and Bluetooth running the stick, a 2 GB file, and a Wi-Fi network that keeps devices apart (a hotel or guest network). Unblock: run the brief's steps on that hardware. In a container only KDE Connect listens (TCP and UDP 1716, see tests/MEMORY.md and the M9-07 notes), and the desk's phone rules pass their tests. |
| M9-06 Memory and battery | Built | Measured the desk at rest: the service holds 43 MB and the window host 111 MB after every window has been opened, both inside their limits, and neither does anything while you are idle. A full day on a 4 GB laptop and the start-up time from USB sticks are measured on real hardware; tests/MEMORY.md says how. |
| M9-07 Security review | Built | Security review done. Commands placed in Terminal can no longer hide what they do behind invisible direction marks, admin prompts always come from the real pkexec, and the desk notices when another program takes its name. Leave no trace no longer swaps onto the computer's disk. The phone's defaults, DVWA's network and the admin prompts are open as issues 32 to 36. |
| M9-08 Three real computers | Paused | Needs hardware: the built ISO on a USB stick and three computers of different makes, one with Wi-Fi that Kali finds hard. Unblock: run the brief there (start, set up saving, work, Save and eject, start on the next; pull the stick out while working; Secure Boot on and off, then replace the manual's 'may need to be off' in make-the-stick with what was seen). Do issue 36's checks on the same stick: password-free root, ss -ltnup with everything on, swap, read-only probing, LVM and RAID. |
| M9-09 The first build | Paused | Needs the owner: an amd64 Linux build host with Docker and 120 GB free (image/README.md), the offline release key (TIGER_SIGNER), and an R2 bucket with rclone set up (TIGER_R2_DEST, TIGER_PUBLIC_BASE). It also waits for M9-05 and M9-08, since the brief wants everything above fixed first. Unblock: build with image/build.sh, sign with image/release.sh sign on the offline signer, publish, then check the download page as a visitor. |

### M10 Refine the Toolbox (13 of 16)

The Toolbox, menus and questions, held against the design, with the thinner parts finished.

| Item | State | Note |
|---|---|---|
| M10-01 Every state on demand, and held against its picture | Built | Any screen can now be shown in a test without a phone, a weak signal or a full stick, and held against its picture: the test images are built from one file, and the Toolbox, the menus and the shared parts are the first sheets with every state on demand. |
| M10-02 Shared parts, drop-down lists and the question window | Built | One shape everywhere for buttons, switches, ticks, sliders, fields, rows, tips, scroll bars and key caps. New drop-down lists that filter and say why a choice is grey, one question window that stays over its own window, one look for empty lists, waits and a stopped desk service, and keys that say Super instead of Meta. |
| M10-03 Menus | Built | Right-click a clip, select text, or open Toolbox and Phone actions from the dock. Menus follow the four desk themes. |
| M10-04 The X-ray panel | Built | Choose Show the command in Files or drop a file on X-ray. The panel remembers it for that window, explains changes and keeps the command in view after you copy it. |
| M10-05 One widget theme for every program's windows | Built | Files, Terminal and Kate now share the desk’s buttons, menus and lists across all four themes. Kate opens a blank document and uses the desk’s colours for code. |
| M10-06 What Files, Plasma and other programs ask | Built | Files asks before permanent deletion and launching scripts. A short crash notice offers to reopen supported apps. |
| M10-07 Commands for every tool | Built | All 94 starting lines are explained, with offline reviews for local files and a starter for every job. |
| M10-08 Find a tool | Building now | Shared stop words and 12 local questions verified in the launcher and on the website. Groups, filters, keyboard navigation, menu and empty results are built. Seven desktop comparisons, no harness warnings. F3 and the full search examples require directed offensive discovery or credential guidance. Leave the other comparisons open for the detail and responsive work. The menu still lacks dock pinning. |
| M10-09 The tool's own column | Paused | Real Konsole kept the half-typed line in F24. Checked the file picker, install states, collapsed and expanded parts, and second-use feedback. Layout trials used local recovery examples. R7.5, R7.11, R7.12 and R24.11 still depend on the unavailable offensive examples. |
| M10-10 Learn, and what you know | Built | Learn remembers the tools you know, suggests what to try next and carries progress in your loadout. |
| M10-11 The Toolbox in smaller windows | Built | Toolbox keeps search and navigation within reach in smaller windows and at larger text sizes. |
| M10-12 Recipes that do what they say | Built | Review devices recorded by Watch, compare router exports and check website files offline. |
| M10-13 The recipe page | Built | Search all 24 recipes, check the file or connection and see why a button is unavailable. |
| M10-14 The learning path, with real tools | Built | Learn to investigate web app records with six local commands and feedback on each argument |
| M10-15 Before you leave | Built | Check what is still recording, copying or sending before you leave. You can wait for it to finish or stay at the desk. |
| M10-16 Admin prompts that name their job | Paused | Nine installed actions checked with pkaction. Four simulated Watch checks shared one approval. Read-only KDE 6.7.4 previews showed its lock icon and failure banner with no Caps Lock warning. A signed-in logind session is needed for live verification including the half-hour approval check. |

### M11 Refine the desk (15 of 17)

Shortcut presses keys again, and every part of the desk has its quiet states.

| Item | State | Note |
|---|---|---|
| M11-01 Shortcut presses the keys | Built | Point below the dock or press Super and / to see shortcuts and use one in the app in front. |
| M11-02 Shortcut's own window | Built | Make your own shortcut tiles, choose where the panel opens and try the lists for eight more apps. |
| M11-03 The full sheet, with every command | Paused | The full sheet, personal lines, command completion, 70 selected pages and reviewed file examples are in place. F32 and F33 still lack the requested offensive-tool examples and scanner-specific proof. Verified the local manual through ls in offline Plasma. Do not count this as full coverage. |
| M11-04 The launcher | Paused | Launcher and five prefix modes tested. The loop resolves all 60 configured intents and ten Bangla variants. F36 still lacks the specific hidden-page discovery retargeting. Operational scanner actions, direct clipboard send and earbud checks not claimed. |
| M11-05 The window frame | Built | Window edges match the title bar in all four themes, and Close turns red under the pointer. |
| M11-06 Files and Terminal | Built | Files opens with simpler Places, and Terminal marks finished tabs, shows errors and keeps recipe lines editable. |
| M11-07 Other apps | Built | Firefox uses the desk title bar and tab colours. Firefox and Kate now share KDE’s file chooser. |
| M11-08 The bar | Built | The bar keeps the active app’s name in view and shows when the screen is being recorded or the stick is nearly full. |
| M11-09 The island, the clipboard and workspaces | Built | Right-click the middle of the bar to name a workspace. Super V finds its clips, even after you sign in again. |
| M11-10 The dock | Built | The dock groups windows, shows their names on hover and marks apps that need attention. |
| M11-11 The control centre | Built | Control Centre names your connections, hides missing devices and keeps power controls in reach at large text sizes. |
| M11-12 The clock | Built | Open the clock for the calendar and recent notices, or turn on Quiet for an hour, until morning or until you switch it off. |
| M11-13 Wi-Fi | Built | Choose Wi-Fi from the bar, correct a password in place and open sign-in pages in a separate Browser window. |
| M11-14 Battery, Bluetooth and sound | Built | Choose a power mode, add Bluetooth devices and switch speakers or control playback from the bar. |
| M11-15 Notices | Built | New notices stack under the bar, show transfer progress and let you reply or undo a change in place. |
| M11-16 Alt Tab, keys and screens | Built | Switch windows with Alt+Tab, see volume and brightness under the bar, and preview where windows will land |
| M11-17 Arranging windows | Built | Arrange respects each app’s minimum width and leaves older windows within reach |

### M12 Refine phone and start (20 of 20)

The less common moments, and the last look at all of them.

| Item | State | Note |
|---|---|---|
| M12-01 Pairing | Built | Find phones by Wi-Fi or Bluetooth, compare the code and choose what to share |
| M12-02 The phone's window | Built | Browse a paired phone’s files, photos, texts and notices, and keep selected copies in Downloads |
| M12-03 Arrivals | Built | Arrivals groups downloads, captures and phone files with copy rules and a check before removal |
| M12-04 The private start modes keep their word | Built | Touch nothing waits for Phone and asks before opening drives. My desk asks only for the stick’s encrypted space |
| M12-05 Watch | Built | Watch puts new devices first and keeps names and history separate for each connection |
| M12-06 Connections | Built | Connections shows when devices joined, compares a changed router and opens pairing from the same panel. |
| M12-07 Capture | Built | Capture stays dark in every theme, switches between Photo and Video, and lets you delay a shot or copy words from a picture. |
| M12-08 Speaking | Built | SayDraft names your microphone, keeps spoken words out of clipboard history and lets you recover them if you switch windows. |
| M12-09 Look and Loadouts | Built | Appearance now puts themes, wallpaper, text size and loadouts in one sheet with a preview before you apply a loadout. |
| M12-10 Welcome | Built | Try a Bangla keyboard, see themes change and check where your files will stay in the five steps of Welcome. |
| M12-11 The stick | Built | See which folders use the most space, check a passphrase as you type and make a bootable copy on another stick. |
| M12-12 Put a copy back | Built | Put an encrypted backup on a fresh stick and check every byte before restarting into My desk. |
| M12-13 Practice sites | Built | Practice sites show when they are running, with separate Copy buttons and a private PHP service for DVWA |
| M12-14 The start menu, starting and leaving | Built | More opens without an error, the stick counts down unlock tries and shutdown checks for writes before showing when to unplug |
| M12-15 Signing in and the lock screen | Built | Sign-in and locking share a quieter clock and keyboard warnings, with only counts for notices on the lock screen |
| M12-16 The service and its notices | Built | Only the window host receives desk notices, and only it or Plasma can answer their buttons |
| M12-17 The website says what waits | Built | See which features are still ideas, how Toolbox counts its tools and when the phone app can be installed |
| M12-18 Small screens, and the last look | Built | Larger text leaves room for the main buttons and folds sidebars into Menu on small screens |
| M12-19 The Shelf | Built | Drop files on the island and drag them out in another workspace |
| M12-20 Phone switches | Built | Turn the phone link on or off, choose when it starts and keep local Arrivals available. |

### M13 Optional (7 of 7)

Offline investigations, local alarms, notes and screenshot privacy.

| Item | State | Note |
|---|---|---|
| M13-01 Offline learning paths | Built | Investigate account events, recorded traffic and files in 18 offline lessons. |
| M13-02 Three alarms in Watch | Built | Watch can warn you about router changes, new listening programs and extra USB keyboards. |
| M13-03 Keep it in notes | Built | Keep a terminal result, selected words, a picture or dictation in the notes for your workspace. |
| M13-04 Cover before you share | Built | Review pictures before sending them to your phone and save a covered copy with private details removed. |
| M13-05 Run here and review the result | Built | Run read-only recipes in Toolbox, watch results arrive and keep a copy in Notes. |
| M13-06 A folder both can open | Built | Share a folder in Home with selected phones and let large copies wait for Wi-Fi. |
| M13-07 A slow look at the desk | Built | Choose which phone may see the desk, approve sharing and stop it from the panel or bar. |

### Later, the desk

- **Recipes that run, with undo** (L01). Explaining a command is easy. Promising to undo one is not. It waits until it can be tested properly.
- **Watch, by behaviour** (L02). The desk first tells you a new device joined. Learning what is normal for it comes after.
- **The phone as the only screen** (L03). For the day no monitor is near. It needs a graphics session of its own.
- **Any phone keyboard, live in any app** (L04). Today text goes across as finished words. Live typing needs changes inside KDE.
- **A start menu that remembers** (L05). Today it offers the three choices each time.
- **A notebook that fills itself** (L06). Commands and results written into Slate as you work.
- **Screenshots that hide secrets** (L07). Finds addresses and names, and covers them with solid blocks.
- **Learning paths for every field** (L08). Web apps is first. The others follow the same shape.
- **X-ray inside every real menu** (L09). Today it opens beside the menu. Inside it means changing other people's apps.
- **Browse the desk from the phone** (L10). Today files are sent. Looking through folders needs a secure file service on the desk.

## Phone app: 27 of 28 built

### A1 Pairing (5 of 5)

Find the desk, check the code, stay connected.

| Item | State | Note |
|---|---|---|
| A1-01 The app and its look | Built | The app opens in four themes with our own UI kit and bottom bar |
| A1-02 Link over Wi-Fi | Built | Encrypted Wi-Fi discovery, TLS handshake, pairing, and file streaming in :link |
| A1-03 Find my desk | Built | Find my desk screen with pairing code check, refusal guidance, and manual address fallback |
| A1-04 Link over Bluetooth | Built | Bluetooth RFCOMM link with automatic Wi-Fi priority, 5-second packet queue, and 20 MB Wi-Fi threshold |
| A1-05 Stay connected | Built | Foreground connectedDevice service with 10-minute idle stop, companion presence, opt-in boot start, and battery guidance |

### A2 Trackpad and typing (4 of 4)

Control the desk from the sofa.

| Item | State | Note |
|---|---|---|
| A2-01 Trackpad | Built | Multi-touch trackpad with acceleration, 60 Hz batching, scroll inertia, right scroll strip, and settings |
| A2-02 Type a finished sentence | Built | Finished-text typing with native keyboard, Terminal switch, Undo, and in-memory history with pinning |
| A2-03 Keys you don't have on a phone | Built | Extra key strip with sticky Ctrl, Alt, Shift, Super, arrows, F1-F12, and one-tap desk shortcuts |
| A2-04 Works before the desk is awake | Built | Plain Bluetooth HID combo trackpad, keys, and hidden passphrase entry before the desk wakes |

### A3 Files (3 of 3)

Send, receive, and keep a copy in both places.

| Item | State | Note |
|---|---|---|
| A3-01 Send to the desk | Built | Streaming file sends from picker and Android share sheet with cancelable progress notice |
| A3-02 Receive from the desk | Built | Receive files into Downloads/Tiger Shell via MediaStore pending writes, SHA-256 receipts, and Open/Share/Delete notices |
| A3-03 Arrivals | Built | Arrivals watcher with MediaStore detection, tiger-arrived/want flow, SHA-256 verified marks, and copy-only rules |

### A4 Speaking and answering (3 of 3)

Talk to the desk, and hear from it.

| Item | State | Note |
|---|---|---|
| A4-01 Hold to talk | Built | Hold-to-talk Opus OGG voice recording with slide-to-cancel, waveform, microphone FGS, and desk confirmation |
| A4-02 Notices from the desk | Built | Desk notifications in one channel with action buttons and two-way dismiss sync |
| A4-03 Quick commands | Built | Desk battery, quick commands by name only, Trackpad Quick Settings tile, and full-volume Ring my phone |

### A5 Finish (4 of 4)

The parts that make it feel done.

| Item | State | Note |
|---|---|---|
| A5-01 Larger text with two fingers | Built | Two-finger pinch text and row scaling from 85% to 160% on all screens except the trackpad |
| A5-02 Settings and paired desks | Built | Settings screen with per-desk bidirectional switches, Forget desk, theme, trackpad tuning, language, and licences |
| A5-03 Bangla and English | Built | Bangla and English strings in parity, localized digits and units, per-app language persistence, and 1.5x line height |
| A5-04 A file you can install | Built | Published unsigned shrunk 0.1.0 release APK (5.8 MB) with SHA-256 checksum on GitHub Releases |

### A6 Test and fix (4 of 4)

Nothing was tested on the way here. All of it happens now.

| Item | State | Note |
|---|---|---|
| A6-01 Three phones, two Android versions | Tested | Tested on Android 9 (API 28) and Android 16 (API 36) emulators plus Docker upstream kdeconnectd v8; physical Bluetooth radio and OEM ROMs not in emulator |
| A6-02 Every keyboard we promise | Tested | Tested live wire parity and Compose IME Bangla/emoji/shell/Terminal suite on Android 9 and Android 16 emulators |
| A6-03 Large files and lost connections | Tested | Tested 2 GiB TLS streaming SHA-256, 200/200 photo batch on Android 9 and 16, mid-transfer drop cleanup and ENOSPC full-disk cleanup |
| A6-04 Permissions and privacy | Tested | Tested refused/granted permission cycling with 0 crashes, private storage audit, 0 external app-UID sockets and -tcpdump captures on Android 9 and Android 16 |

### A7 Refine (4 of 5)

The states the first pictures did not show, and a file that installs.

| Item | State | Note |
|---|---|---|
| A7-01 Finding and pairing, in the desk's words | Built | Finding and pairing screens now match the desk's wording, 30-second help, 8-character code and mismatch warning |
| A7-02 When the link is not all there | Built | Out-of-reach, Bluetooth-only file cost and locked-desk states now keep the last tab and explain what waits |
| A7-03 What the phone must allow | Built | Permission pre-prompts, settings guidance and manufacturer battery recovery banner are in place |
| A7-04 Sending, speaking, and Padma | Built | File transfer states, Hold-to-talk nothing-heard recovery and Padma light theme match the reference screens |
| A7-05 An app that installs | Paused | Waiting for the owner's key |

### Later, phone app

- **See the desk on the phone** (P01). For emergencies with no monitor near. It depends on the desk doing its part first.
- **Full screen and pinch to zoom the desk** (P02). Comes with seeing the desk.
- **Unlock the desk from the phone** (P03). Needs a careful security design before any code.
