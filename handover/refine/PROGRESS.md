# What is left of the refinement

Written by `handover/state.py`. Do not edit by hand. Pictures are R, features are F. To see pictures beside ours: `python handover/state.py look`.

**583 of 629 finished.** 38 to do, 8 built, not checked, 484 checked, 99 left out.

| Item | Checked | Built, not checked | To do |
|---|---|---|---|
| M10-02 Shared parts, drop-down lists and the question window | 27 of 27 | - | - |
| M10-03 Menus | 26 of 26 | - | - |
| M10-04 The X-ray panel | 7 of 7 | - | - |
| M10-05 One widget theme for every program's windows | 6 of 6 | - | - |
| M10-06 What Files, Plasma and other programs ask | 17 of 17 | - | - |
| M10-07 Commands for every tool | 0 of 2 | - | F1, F2 |
| M10-08 Find a tool | 7 of 9 | - | R7.3, F3 |
| M10-09 The tool's own column | 17 of 21 | - | R7.5, R7.11-12, R24.11 |
| M10-10 Learn, and what you know | 5 of 5 | - | - |
| M10-11 The Toolbox in smaller windows | 6 of 6 | - | - |
| M10-12 Recipes that do what they say | 3 of 12 | - | F5, F6, F8, F9, F11, F12, F13, F14, F15 |
| M10-13 The recipe page | 19 of 19 | - | - |
| M10-14 The learning path, with real tools | 9 of 9 | - | - |
| M10-15 Before you leave | 6 of 6 | - | - |
| M10-16 Admin prompts that name their job | 7 of 7 | - | - |
| M11-01 Shortcut presses the keys | 23 of 23 | - | - |
| M11-02 Shortcut's own window | 11 of 11 | - | - |
| M11-03 The full sheet, with every command | 12 of 14 | - | F32, F33 |
| M11-04 The launcher | 15 of 16 | - | F36 |
| M11-05 The window frame | 9 of 9 | - | - |
| M11-06 Files and Terminal | 7 of 7 | - | - |
| M11-07 Other apps | 2 of 2 | - | - |
| M11-08 The bar | 36 of 36 | - | - |
| M11-09 The island, the clipboard and workspaces | 17 of 17 | - | - |
| M11-10 The dock | 19 of 19 | - | - |
| M11-11 The control centre | 12 of 12 | - | - |
| M11-12 The clock | 3 of 3 | - | - |
| M11-13 Wi-Fi | 8 of 8 | - | - |
| M11-14 Battery, Bluetooth and sound | 6 of 6 | - | - |
| M11-15 Notices | 23 of 23 | - | - |
| M11-16 Alt Tab, keys and screens | 19 of 19 | - | - |
| M11-17 Arranging windows | 8 of 8 | - | - |
| M12-01 Pairing | 9 of 9 | - | - |
| M12-02 The phone's window | 18 of 18 | - | - |
| M12-03 Arrivals | 19 of 19 | - | - |
| M12-04 The private start modes keep their word | 5 of 5 | - | - |
| M12-05 Watch | 7 of 7 | - | - |
| M12-06 Connections | 6 of 6 | - | - |
| M12-07 Capture | 12 of 12 | - | - |
| M12-08 Speaking | 13 of 13 | - | - |
| M12-09 Look and Loadouts | 13 of 13 | - | - |
| M12-10 Welcome | 10 of 10 | - | - |
| M12-11 The stick | 13 of 13 | - | - |
| M12-12 Put a copy back | 1 of 1 | - | - |
| M12-13 Practice sites | 6 of 6 | - | - |
| M12-14 The start menu, starting and leaving | 9 of 9 | - | - |
| M12-15 Signing in and the lock screen | 10 of 10 | - | - |
| M12-16 The service and its notices | 1 of 1 | - | - |
| M12-17 The website says what waits | 3 of 3 | - | - |
| M12-18 Small screens, and the last look | 1 of 1 | - | - |
| M12-19 The Shelf | 1 of 1 | - | - |
| M12-20 Phone switches | 0 of 18 | - | R29.1-14, F54, F55, F56, F57 |
| M13-01 Offline learning paths | 9 of 9 | - | - |
| M13-02 Three alarms in Watch | 11 of 11 | - | - |
| M13-03 Keep it in notes | 11 of 11 | - | - |
| M13-04 Cover before you share | 3 of 11 | X8.4-8, F68, F69, F70 | - |

## Left out, and why

- **R1.19 Battery low**: Low amber battery icon and 12% tip verified via tray fixture. No internal battery for Plasma to exercise inline percentage.
- **R5.1 With buttons**: The Plasma sample matches the size, buttons and all colours. Real arrival events report a file and folder without a reliable originating app. The desk gives the name and size and omits an unverified Browser attribution.
- **R5.5 It did not work**: The local failure sample matches the two lines and Try again. KDE Connect does not give the desk the remote storage failure reason on a lost reply. Actual retry asks the person to check the phone and choose the file again.
- **R5.12 A practice site**: The policy names the practice site and its scope. Plasma 6.7.4 QuickAuthDialog shows its own lock instead of the practice icon. policykitlistener.cpp ignores the policy icon.
- **R5.13 Watch**: The Watch approval names the network and interval. KDE policykitlistener.cpp supplies a lock in place of the Watch icon.
- **R5.14 The sign-in screen**: The sign-in approval explains the colour change. KDE policykitlistener.cpp ignores the policy icon and QuickAuthDialog shows a lock.
- **R5.15 Set up saving**: The storage approval names the stick operation. KDE policykitlistener.cpp ignores the policy icon and QuickAuthDialog shows a lock.
- **R5.16 Wrong passphrase**: KDE 6.7.4 QuickAuthDialog showed its own red failure banner, lock icon and OK button in the read-only layout check. No credentials were submitted.
- **R5.17 Caps Lock is on**: Confirmed Caps Lock on the virtual keyboard. The read-only KDE dialog was identical with it on or off. No amber warning appeared. A live agent session is still unverified.
- **R6.2 Results, and what the chosen one does**: Compared six results, group labels, highlighted row, preview, facts and actions. Used a local file recipe. Mapping commands and related actions excluded.
- **R6.4 The recipe needs something first**: A file recipe shows its missing download before opening the card. The pictured network action was excluded. The existing network permission stays in Recipes.
- **R6.5 A tool that is not installed**: Compared the missing-package badge, install preview and two actions with exifprobe. No offensive tool setup was added. The package database did not supply a download size.
- **R6.8 A command**: Tried ls -a in the real launcher. Saw the coloured line, flag explanation, admin status and editable delivery. Offensive command explanations excluded.
- **R6.10 A setting**: Compared the two inline switches, selected command and list. The current index offers Bluetooth and Night light. No connected earbud controls in this environment. A real X-ray switch changed in the test session.
- **R6.11 The phone**: The three permission-filtered rows and pairing fallback work. The third opens the clipboard picker instead of previewing or sending the most recent clip. No paired handset for a transfer.
- **R6.12 Padma**: Compared the Padma six-result layout using an offline file check. The network mapping action is excluded here too.
- **R7.4 Nothing found**: The empty results and the three suggestion buttons appeared. Two suggestions differ because the supported set uses local tasks. Their vertical position differs too.
- **R7.6 A tool with a window**: The app opens from the correct button. The live catalogue labels capture as possibly needing admin. The status dots, facts and follow-up wording differ.
- **R7.7 Described only**: The manual action and no-example hint appear. The catalogue description differs and the empty follow-up block is absent.
- **R7.8 The question**: The two-choice question is present. The live catalogue pairs different answers and the rows wrap differently.
- **R7.9 Right**: The confirmation colour and tick appear. The example has no runnable line. The command and next-tool buttons from the picture are absent.
- **R7.10 Not that one**: The wrong-answer cross and recovery action appear. The second answer and correction use a different comparison from the reference.
- **R7.13 One step open**: Live Toolbox showed the three help levels, a specific correction and disabled Put. Defensive examples, button placement and follow-up text differ from the drawing.
- **R8.6 Yours, and ready**: The marked network view was exercised with local traffic, but the depicted network mapping recipe is still unavailable under M10-12. Not claiming that command as verified.
- **R9.1 Terminal, with a command typed**: Compared all six tiles, five rows and footer at 1000 by 378 using Git. The pictured offensive examples are outside this pass.
- **R9.5 An unknown command**: Compared the same empty-state size and suggestion button. The brief requires hiding unknown text. The button opens the suggested local manual, and the requested offensive examples are absent.
- **R9.11 Padma**: Compared Padma with Git. Same two rows, selected second line, six tiles, pale fills and header. Pictured offensive examples excluded.
- **R10.1 Photos**: Native 185 by 104 gallery, 8 gaps and two selections compared. Completed rows include size and Show per the transfer brief. Only incoming copies expose byte progress and Stop. KDE Connect share reports aggregate outgoing counts.
- **R10.3 Messages**: Tested simulated SMS conversations and the real history reader against a simulated bus. M12-02 explicitly makes phone contents read-only, so reply stays on the handset despite the Send field in the drawing.
- **R10.4 Notices**: Same three notices with titles, app names and text in the native desktop. Followed the read-only brief over Reply and Dismiss. KDE Connect notification.h gives no posting time.
- **R10.7 Phones found**: Both discovery groups, the shared Galaxy entry, three Pair buttons and all nine colour samples match the fixture. The KDE Connect Device interface in core/device.h exposes activeProviderNames, not remote app identity or distance. Rows identify the link without claiming proximity or a particular remote app.
- **R10.9 Compare the code**: Verified the grouped 20 px mono code and buttons. Used They don't per the brief instead of the picture's No, and an instruction to check all eight characters instead of a guarantee. Stale-code test refused an outdated confirmation.
- **R10.10 Waiting for the phone**: Verified the waiting card, same size and Cancel, but kept manual retry wording. KDE Connect core/backends/pairinghandler.cpp expires its request at 30 seconds and does not automatically re-send it.
- **R10.14 Loading**: Real delayed request with three unanimated tiles after one second. SFTP has no reliable total until listing completes, so the loading line has no 1,204 count.
- **R10.17 The phone has not allowed it**: Same lock and retry. Guidance names KDE Connect and its folder permission instead of promising a one-time grant in a phone app that has no file provider here.
- **R10.18 Bluetooth only**: Native fixture exercises the Bluetooth warning and small photos. KDE Connect 26.08.3 plugins/sftp/mounter.cpp requires a LAN address to mount. A fresh Bluetooth-only link gets Wi-Fi guidance instead.
- **R10.20 Files held over the window**: Real Qt drag across the pane dimmed the gallery and showed Let go to send 3 files, 24 MB. Cancelled before release. Full native pane includes a Bluetooth banner and the strip falls below the 300 px reference crop.
- **R10.21 Every kind of transfer**: Compared all five statuses. Only local incoming copies expose byte progress and Stop. Outgoing uses KDE Connect handoff and never assumes a receipt. A lost response cannot be safely retried automatically.
- **R11.2 Still landing**: A live .part file progressed from Landing to the finished row on rename. The directory watcher can read the bytes written but has no download total to show.
- **R11.3 Copying to the other side**: The share API reports handoff and the eventual fingerprint message. It gives no per-file percentage or indication that the phone is calculating a fingerprint, so the row says it is waiting.
- **R11.9 Remove from here, when nobody else has it**: The brief requires a matching phone receipt before removal. Without it the row offers Copy to phone and never presents Move, even with a warning.
- **R11.10 Checking**: The real scan can be stopped. Clamscan does not provide a reliable per-file percentage, so progress moves while it runs and has no numeric position.
- **R11.12 Something found**: The flagged file warning and actions are in place. Move to bin remains disabled for a sole copy because the brief requires a matching phone receipt.
- **R12.1 A new device**: Compared the amber dot, new and known rows, naming and forget controls in KWin. Look closer still opens the existing local list. The device-specific active probing recipe from M10-12 remains out of scope.
- **R12.13 Padma**: Padma matches all eight colour points and the three device rows. The picture omits Add despite an active Bluetooth device. Kept the working pairing link on all themes when the adapter is present, adding 44 px.
- **R13.1 An area**: The 566 by 50 bar, Area and Photo match. Spectacle owns the rectangle and size label after the picker hides. Its native selection does not show these four corners alongside the bar.
- **R13.2 A window**: The Window and Photo segments align. capture.window uses Spectacle -a on the checked active window. Its Wayland backend lacks the on-click shutter for the requested live under-pointer title and highlight.
- **R13.4 Video: what to record with it**: Inspected installed Spectacle 6.7.4, spectacle.kcfg, SpectacleCore.cpp and VideoPlatformWayland.cpp. Background recording accepts region, window and screen with --pointer. No settings for recording mic or desk sound, so only the pointer switch is shown.
- **R13.5 Recording**: The simulated 42 s and 18 MB strip with Stop matches the five samples. Spectacle did not produce a WebM on nested KWin with PipeWire. No custom window corners. The secondary strip opens automatically only for a window so it cannot cover an area or full-screen capture.
- **R13.11 No room**: The full-storage notice and both actions match. Without a verified media duration a partial WebM gets Check the partial recording in Captures. The desk does not promise four usable minutes.
- **R13.15 From the phone**: Compared at 574,772. The simulated phone label, waveform and three colours agree, but KDE Connect sends finished Opus only. A live phone waveform and timer need a streaming protocol.
- **R16.2 Nearly full**: Compared amber meter and cleanup rows. The desk clears reviewed user previews instead of administrator package files. The Bin and old recordings stay unticked. Back returns to usage.
- **R16.10 It did not work**: Compared unchanged result, warning, two actions and guidance. The helper enforces the contracted minimum of 512 MiB rather than the illustrated 4 GB, so the explanation differs.
- **R16.15 Running**: The row, status, local address, flask and exit note were compared in KWin. Kept the two visible Copy glyphs required for discoverability by the brief. They are absent in the picture. Both sample values reached Klipper separately.
- **R16.17 Padma**: The Padma controls and value colours line up. Kept the two visible Copy controls from the brief and the logout reminder under the same row across themes. The picture ends before that reminder.
- **R17.4 The stick’s passphrase**: Eight synthetic keypresses produced eight dots in the right field. The pinned Plymouth toggles console details on Esc. Kept the working Ctrl+D cancel instruction and tested it in QEMU.
- **R17.18 The stick was pulled out too early**: Time-boxed in QEMU. Detaching the emulated USB caused an I/O error reading live-medium-eject after dropping guest caches, though the RAM kernel still ran. The packaged script only runs at shutdown and ignores USB mass storage. No reliable resident removal renderer.
- **R18.10 The list**: Compared 6/7. Plain headers, filled row and no Remote or Recent at a fresh login. Solid exposes the container root with no display name. No physical labeled volumes here, and Dolphin keeps its native header type size.
- **R18.11 As pictures**: Compared 6/7. All selected files share the fill. Dolphin shows a generic icon in this image despite enabled previews and does not publish the combined size in its title. Full paths remain for X-ray.
- **R18.13 Tabs, a selection and the scrollbar**: Compared 4/7. A real background completion added a dot and returning cleared it. Another scroll shot measured 6 px. Konsole preserves command colours but computes its own grey selection fill instead of exact accent.soft.
- **R18.18 Browser, and GTK apps**: Compared 6/7. The real Firefox ESR policy and GTK colours give a matching title and tab strip in Monsoon and Padma. ESR tokens-platform.css mixes its own toolbar and field colour. Monsoon address measures #25292e instead of #1c2733. No profile overrides.
- **R18.19 Opening and saving a file**: Verified FileChooser.OpenFile and SaveFile calls in both Firefox and Kate, plus Kate starting untitled. Compared 4/7. xdg-desktop-portal-kde uses the desk frame and fields but owns the toolbar, name at bottom, button order and minimum size. 600 by 282 clipped controls, so the live shot uses 760 by 362.
- **R20.3 Control centre with a notice**: The 502 by 628 panel and fixed footer worked while scrolling seven adapters. KWin placed a real Reply notice 8 px left. Plasma 6.7 notifications/global/Globals.qml in org.kde.plasma.notifications.so still sizes its own 352 px window and button row. Settings.popupPosition offers screen presets only. The reference shows a 480 px notice.
- **R20.7 Phone**: Verified 1216 by 628 at 150%, the horizontal strip, What it may do, Escape and remembering Photos on reopen. The brief requires the device title and transfer history, so the Phone caption and single transfer differ.
- **R22.3 Terminal**: The shortened Konsole popup shows Copy, Paste, Find and Split View Left-Right. This build exposes New Tab only on the main window, File menu and dock, and has no session action for command lookup. Merging the main XML broke the native popup.
- **R22.7 An app still sending its menu**: Plasma exports the menu when the app has supplied it. The applet has no loading state to display or capture. M10-03 permits this omission.
- **R22.17 VS Code and Ingle**: VS Code and Ingle use their own Electron popups and are absent from the desk test image. M10-03 explicitly allows leaving out this comparison.
- **R23.9 Off, or no card**: The off state has the same switch and spacing, but the sentence only says Wi-Fi is off. The reference promises complete radio invisibility even with Bluetooth active. The real no-adapter case was checked separately.
- **R23.11 Work or university**: The installed Plasma Handler.addAndActivateConnection takes a device, access point and one password. It has no identity or certificate fields. Verified eduroam opens systemsettings kcm_networkmanagement as the brief allows. The editor has its own layout.
- **R23.12 Battery**: Plasma with simulated 82% and four hours, all six colours, profiles and switch match. BatteryControlModel has no estimate of the additional time Quiet saves. Used a general savings note instead of claiming one hour.
- **R23.17 Icons from other apps**: After reloading Plasma the Tiger caret by Wi-Fi opens Ingle and Vault from the test StatusNotifierItems. Plasma systemtray HiddenItemsView.qml uses its own grid, title and system items. hiddenItems and shownItems control membership, not this layout.
- **R24.1 One job, with everything in it**: The grouped job list and filters appeared. Counts, starter and detail content differ from the reference. The pictured discovery example remains outside this change.
- **R24.2 Typing a name**: A name search filtered the list, but the trial used a shorter query with one result and no runnable example. The three-row reference remains unverified.
- **R24.6 Installing**: The local TestDisk trial showed the install handoff. Its instruction to press Enter and the back action differ from the pictured progress and Show Terminal.
- **R24.7 Just installed**: The local recovery trial showed the installed status. It includes the administrator and disk warnings and a different example.
- **R24.8 Can’t install: offline**: The offline warning and Wi-Fi action were present. The recovery trial showed an alternate local tool and an extra follow-up section.
- **R24.9 Can’t install: gone after shut down**: The temporary-install warning appeared in the local recovery trial. It has extra requirements and follow-up rows.
- **R24.12 Many parts**: The Foremost layout trial showed four parts, then expanded to six and kept both buttons in the foot. It uses a local recovery example and includes a warning, so the words and spacing differ from the picture.
- **R24.13 You know it now**: The second use showed a tick, the new count and Ask me again at once. Clicking opened the question, and a repeat use did not repeat the tick. The TestDisk example, line length and follow-up differ from the picture.
- **R24.16 The question, a third try**: The third-attempt hint appeared with the two recovery tools. The answers and wrapping differ from the reference.
- **R24.17 Which of the two?**: Compared the two local recovery cards. The tool names, comparison text and final guidance differ from the picture.
- **R24.18 Right-click on a tool**: The right-click menu opened over the local search results. It lacks Keep in dock and the row actions differ.
- **R24.21 With the keyboard**: Keyboard focus is visible on the local search result. The trial did not reproduce the example and lower shortcut hint row.
- **R25.14 Super P, or a screen was plugged in**: KScreen 6.7 osd/osd.cpp loads org.kde.kscreen.osd OsdSelector directly. Super P opens the native six choices in Tiger colours, Escape dismissed them. Package cannot supply the four illustrated options. One virtual display.
- **R25.15 Keep this?**: KScreen Display Configuration owns the countdown in its KCM. Tested 105% in the disposable session, saw Keep and Revert, Escape restored 100%. The native question has its own wording and dimensions.
- **R26.17 A drive that is locked**: The isolated test container has no loop block device. The locked-drive question needs a real device path and UDisks. M10-06 allows skipping it.
- **R26.19 Wi-Fi lost its password**: The isolated session exposes loopback only, no wireless interface and no NetworkManager mock with a wireless device. The device exception in M10-06 applies.
- **R28.11 Terminal**: The Terminal panel matches the grid and command row with ten colours passing. Exercised the live command slot using ls. The pictured scanner example set is outside this implementation.
- **X3.3 The sheet it makes**: Compared the working day sheet, note, command, image and speech in both columns. The live desktop thumbnail and counts differ and our review has an extra Open it in Slate button to reach the editor.
- **X3.5 Where it goes**: The island has the checked daily choice, named sheets, new sheet and Slate shortcut. Compared the live list. It adds Review sheet so the reader can reach the new preview. The list also includes the dated note.
- **F17 Step 2 uses WhatWeb**: Owner chose defensive exercises. Read the supplied server deployment record with grep offline.
- **F18 Step 3 uses ffuf**: Owner chose defensive exercises. Compared an existing site map with the menu in awk without requesting pages.
- **F19 Step 4 uses Burp Suite**: Owner chose defensive exercises. Followed a form edit in the recorded request log.
- **F20 Step 5 uses sqlmap**: Owner chose defensive exercises. Selected visitor-facing messages from a local error log using sed.
- **F21 Step 6 uses Nuclei**: Owner chose defensive exercises. Reviewed open findings in a saved report with cut.
- **F22 Step 7 writes a Nuclei check**: Owner chose defensive exercises. The new awk rule identifies a missing label in a supplied file.
- **F25 Each admin prompt names its job**: Nine installed actions checked with pkaction. Disposable Watch simulation made four requests on one approval across 30 simulated minutes. A real half hour with a signed-in Polkit agent was not verified.
- **F43 Memory is cleared in the two private modes**: Both menus set init_on_free=1 and the guest command lines confirmed it. Twelve isolated QEMU TCG boots to console login gave median overhead of 8.81% in Leave no trace and 11.56% in Touch nothing. The latter missed the 10% limit. Keep clearing enabled and measure on hardware.
- **F67 Pictures and speech**: Saved and reviewed a picture and dictation, rejected changed and expired inputs and verified the exact Markdown path passed to the Slate launcher. The desktop test image has no slate executable to verify the live editor window.

## Checked last

- **X8.1 What it found, already covered** (2026-12-21, codex): Same two panes, five solid masks and five switches. The fictional source uses documentation addresses. Blocks are square and padded to cover even the edge pixels of each character.
- **X8.2 You switch one off** (2026-12-21, codex): The first switch is off, the address has an amber mark and four places remain covered. KDE draws the frame and the example uses a different local address.
- **X8.3 You add your own** (2026-12-21, codex): The added rectangle covers the heading, the sixth switch says Your own and the count updates. Its edges follow the actual drag across this sample.
- **X3.1 Super N after a command** (2026-12-21, codex): The real KWin shortcut shows the check, daily sheet message and Undo in the island. Konsole draws its own title and prompt. The sample prints a local file of fictional devices with no live scan.
- **X3.2 Nothing to keep yet** (2026-12-21, codex): The empty prompt gives the same short instruction with an info icon. The title and cursor are the installed Konsole profile.
- **X3.4 A long result** (2026-12-21, codex): Same terminal block, first 20 summary, working full result link, time and status. Sample output comes from a local review log. KWin rounds the edges.
- **X3.6 From Capture** (2026-12-21, codex): Picture saved, detail and three actions including Keep in notes in the no-phone case. The running desktop and the software shadow differ behind the notice.
- **X3.7 Looks like a secret** (2026-12-21, codex): Same warning with the line number and three choices. No private text appears. The desktop behind the Plasma shadow is live.
- **X3.8 Padma** (2026-12-21, codex): Same light result card with a timestamp, three output lines and success mark. Sample is a local file with fictional addresses and an actual command completion label.
- **F65 Keep only on request** (2026-12-21, codex): Ran cat devices.txt in Konsole and used Super N. The Markdown had the command, three rows, time and Done in 0 s. Undo removed it. Tests also cover a blank result, a selection and an 812-line selection with a linked attachment.
- **F66 Private notes and undo** (2026-12-21, codex): Temporary homes verified midnight and separate workspace choices, undo expiry and subsequent edits, symlink refusal and a password warning before any file. All three answers and refusal of repeat actions passed.
- **X5.1 One alarm, explained before you trust it** (2026-12-21, codex): KWin at 860x470. All five colours agree. The four alarms, On switch, source, limits, actions and actual frequency are visible. Added a history entry and a return control for access without a network.
- **X5.2 What changed, and what now** (2026-12-21, codex): KWin, 7/7 colours. Compared before, now, gateway, possible causes and three actions. Live name, timestamp and hardware vary. The detail explains what Keep watching does and links back to the alarm.
- **X5.3 What you decided** (2026-12-21, codex): KWin, 3/4 colours. Three decisions with dates, Ask again and Let it type. The sidebar highlights history and the keyboard row names the only-keyboard exception.
- **X5.4 The router changed** (2026-12-21, codex): Plasma 340x98, 3/4 colours. Persistent router notice shows Look closer before Leave network. Live listener popup underneath is outside the measured card.
- **X5.5 A program opens a door** (2026-12-21, codex): Plasma 340x114, 3/4 colours. Same icon, port and two actions. The wording allows for a firewall and avoids claiming an unobserved launch source.
- **X5.6 A new keyboard** (2026-12-21, codex): Plasma 340x98, all four colours. Held keyboard with refusal first, then approval. Software shadow and text edges differ.
- **X5.7 Your only keyboard** (2026-12-21, codex): Plasma 340x114, all three colours. Neutral keyboard icon, only-keyboard explanation, unplug advice and acknowledgement. Software rendering differs.
- **F61 A changed router** (2026-12-21, codex): Replayed two MACs for one IPv4 gateway. Verified persistent notice, comparison, leave via exact NetworkManager object, trust across reload, Keep watching and refusal on changed MAC, token or disabled alarm. No real connection disconnected.
- **F62 A new listener** (2026-12-21, codex): In a network-disabled container, opened real wildcard and loopback listeners. Ignored baseline and loopback. Remembered approval and reversed it. Rejected wrong process identity, closed ports and unknown owners. Stopped only the verified child via pidfd.
- **F63 A new keyboard** (2026-12-21, codex): Simulated USB add, approval, refusal, review, unplug, node reuse, missing last keyboard and lease loss. Verified systemd units, udev rule and actual socket handshake in Docker. Physical USB and compositor timing remain untested.
- **F64 Review alarm decisions** (2026-12-21, codex): Verified opt-outs, private bus caller checks, notice actions, expired and stale decisions and private storage. Reviewed three KWin screens and four Plasma notices. 414 Linux desktop tests and 11 website tests passed.
- **X4.1 More than one path** (2026-12-21, codex): KWin 1180x690, 7/9 colours. Web apps first, three offline cards and progress. Account investigation changes the summary and tools. Added Back to Learn for small screens.
- **X4.2 A step with a file and an answer** (2026-12-21, codex): KWin 1180x760, 10/14 colours. Six selectable rows, file, command gap, finding and two help modes. Defensive recovery record replaces word list. Standard field and sidebar metrics shift the lower controls.
- **X4.3 Right** (2026-12-21, codex): Compared the answer section, 2/4 colours. Green interpretation and next action. Account recovery and its longer next step replace guessing.
- **X4.4 Not yet** (2026-12-21, codex): Compared the wrong finding, 2/3 colours. Amber clue points to a column in the local log and withholds the result. Uses a real field.
- **X4.5 The file is gone, or changed** (2026-12-21, codex): Compared the changed sample warning and restore action, 2/2 colours. It covers missing files too and names factors.log.
- **X4.6 The path is finished** (2026-12-21, codex): Compared the finish section, 2/3 colours. Outcome, review and Traffic. The first action revisits incident evidence as requested for defensive work.
- **F58 Check offline findings** (2026-12-21, codex): In a network-disabled Linux container, test_all_findings_offline ran 18 real commands. Each returned the expected finding. All 18 wrong findings got a clue without the answer and extra arguments were refused.
- **F59 Restore the sample** (2026-12-21, codex): test_restore_only_lesson_copy rejected missing, edited, symlinked and hard-linked samples for preview, Put and grading. Restore left the other file untouched. An altered installed original was refused.
- **F60 Keep separate progress** (2026-12-21, codex): All 18 findings survived a new state read without saved answers. Loadout import, snapshot and undo passed. Qt reopened a finished path, reviewed it and advanced to Traffic. 111 desktop and 11 website tests passed.
- **F23 Your line is compared like a command** (2026-12-21, codex): Five different invalid lines gave specific feedback on program, flag, value, file and extra words. None was delivered. All six trusted lines ran against local evidence with no network.
- **F52 The Shelf** (2026-12-21, codex): In Wayland Plasma, a Qt app dropped three files on Home. Reading listed none until All workspaces. Drag all delivered all three original URLs to a second Qt window, then a single drag preserved spaces, # and %. Moved file greyed, removal kept the file. Service restart cleared the Shelf. Repeated in reverse at 150% and opened the file in Kate. Phone handoff tested with a mock.
- **R20.1 What grows and what does not** (2026-12-21, codex): The reference is a sizing table. Checked the running Toolbox and Menu at 1280 by 720 with 150% text. Qt measured 28 px titles, 20 px icons, 502 px popups and a fixed question footer. The four-theme matrix gave 456 clean text checks. The separate 72-view rerun caught no missing or clipped lesson buttons.
- **F49 The site says what waits** (2026-12-21, codex): Opened the homepage, followed the Later links and checked all 18 marks against the brief. Ingle e6ca78d has manual Quiet and clears a single profile. Both missing workspace features have their own roadmap explanation.
- **F50 The download page is honest about the phone app** (2026-12-21, codex): At 320 px, false, missing and string signed flags gave Being signed. Not installable yet and no link. Only signed true and available true showed the APK. Checked the current file in a browser too.
- **F51 One number of tools** (2026-12-21, codex): Counted the 396 entries in data/tools.json once each. The landing page and Everything in Toolbox agree and explain the count. The offline desk indexes the same IDs. All 11 website tests passed.
- **F48 Only our window answers our notices** (2026-12-21, codex): On a private session bus a second subscriber saw no Notice and could not answer it or call the area callback. Current UI and Plasma owners succeeded once each. Repeats and former owners were refused. The Qt window host received one redacted notice. 384 tests passed.
- **R17.6 Signing in** (2026-12-21, codex): SDDM test mode shows one account, field, keyboard and simulated power capability in the pictured places. Time, date and account vary. Test callback selected the absolute plasma.desktop Wayland path with X11 also present.
- **R17.7 Locked, after a key or a move** (2026-12-21, codex): Space woke the native test locker. Same clock, account row, field and keyboard. Account and time are live. Wallpaper sampling and text edges differ slightly.
