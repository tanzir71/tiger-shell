# Briefs for the phone app

# A1 Pairing

### A1-01 The app and its look
`android/`: Gradle project with `:app`, `:link`, `:desk`, versions pinned in `gradle/libs.versions.toml`, the Gradle wrapper. And `.github/workflows/android.yml`: builds a debug APK on each push that touches `android/**`, and keeps it as an artifact for 14 days.

Theme from `tokens.json`: `TigerTheme.colours.surfaceWindow` and so on, four themes, following the desk's when connected. Parts in `app/ui/kit/`: button (primary, quiet, stop), switch, row, field, tile, sheet, notice, key. Bottom bar with four places, as in the pictures: Trackpad, Type, Files, Desk. Edge to edge. Icons and the launcher icon from `docs/assets/brand/tiger-shell-512.png`, kept sharp: it is pixel art, so scale by whole numbers only.

### A1-02 Link over Wi-Fi
`:link`. "Start from KDE Connect's code" and "How a link starts over Wi-Fi" in `PROTOCOL.md`. Ends with: `DeskFinder` (a `StateFlow` of desks in reach), `DeskConnection` (`state`, `packets`, `send(packet)`, `sendFile(uri)` with progress), `Trust` (paired desks). Permission: `ACCESS_LOCAL_NETWORK` where it exists, asked with one sentence on why.

### A1-03 Find my desk
Picture: `8.11-find-my-desk`. Desks in reach by name, with what they are. Press one: the code in large mono type, "The desk must show the same", **They match**, **They don't**. A refusal says what it may mean. Nothing found after 8 seconds: three short things to try (same Wi-Fi, the phone's hotspot, Bluetooth), and a field for an address. Opening the app with a paired desk in reach skips this screen.

### A1-04 Link over Bluetooth
`:link`. "Over Bluetooth" in `PROTOCOL.md`. `DeskConnection` keeps both links and uses Wi-Fi when it has it. When one drops, the other carries on with nothing lost: packets wait up to 5 seconds for a link. Files above 20 MB wait for Wi-Fi unless the person says otherwise. The Desk screen says Wi-Fi, Bluetooth or both. Permissions: `BLUETOOTH_CONNECT`, `BLUETOOTH_SCAN` with `neverForLocation`.

### A1-05 Stay connected
The foreground service, `connectedDevice`. Runs while a paired desk is in reach, and stops 10 minutes after it goes. Its notice is quiet: the desk's name and how it is connected. Started by the app, by Android's companion device presence where the desk is associated (`CompanionDeviceManager`), and after a restart only if the person turned that on. Clear words if the phone's maker stops it in the background, with a button to the right settings screen.

# A2 Trackpad and typing

### A2-01 Trackpad
Picture: `8.1-trackpad`. One finger moves, with speed that grows gently. Tap clicks. Two-finger tap is right click, three is middle. Two fingers scroll, both ways, and keep rolling a little. Tap, then hold and move, drags. Send movement at most 60 times a second, adding up what is in between. Two wide buttons at the bottom, and a thin strip on the right that scrolls. Volume keys can click, if turned on. The screen stays awake while a finger is down, then dims. Settings: speed, scroll direction, tap to click.

### A2-02 Type a finished sentence
Picture: `8.2-type`. One field that uses the person's own keyboard, so swipe, speech and phonetic Bangla all work. **Send** puts the whole text into the app in front on the desk: "Finished text" in `PROTOCOL.md`. Below it: a switch for **Terminal**, remembered; **Send and press Enter**; the last ten things sent, to send again. The field clears after sending, and Undo brings it back. Backspace in an empty field sends Backspace to the desk. Nothing typed is saved to disk unless the person pins it.

### A2-03 Keys you don't have on a phone
A row above the keyboard: Esc, Tab, Ctrl, Alt, arrows, and more when pulled sideways: Home, End, Page up, Page down, Delete, F1 to F12. Ctrl, Alt, Shift and Super stay on until the next key. A second row of one-tap shortcuts: copy, paste, undo, close window, switch window, launcher (Super+Space), arrange (Super+Enter).

### A2-04 Works before the desk is awake
"The plain Bluetooth trackpad" in `PROTOCOL.md`. Reached from Find my desk: **The desk isn't answering yet**. The same trackpad and keys, and a plain field for a passphrase that hides what is typed, sends it key by key, and forgets it. It moves to the full link by itself when the desk appears.

# A3 Files

### A3-01 Send to the desk
Picture: `8.3-files`. From any app's share button, one or many files, links and text. Streams from the `Uri`: never copies into memory. Progress in the notice, with Cancel. The Files screen: **Send a file**, what is moving now, and what went both ways. It does not show the desk's folders: that is later.

### A3-02 Receive from the desk
Into Downloads/Tiger Shell with `MediaStore`, first as pending, shown only when it is whole. Same name: adds a number. After each, send a `tiger-receipt`. The notice: Open, Share, Delete. A file that ends early is removed, and the notice says so.

### A3-03 Arrivals
Picture: `8.4-arrivals`. New files that land on the phone (Downloads, and pictures if allowed, through `MediaStore`): a quiet notice offers **Keep on the desk too**, and **Always for this kind**. Files that landed on the desk arrive as `tiger-arrived`, and can be fetched with `tiger-want`. Each row shows two marks, phone and desk, true only after a receipt with the same SHA-256. Rules are one sentence each: "Photos and PDFs: keep a copy on the desk." Never deletes by rule.

# A4 Speaking and answering

### A4-01 Hold to talk
Picture: `8.10-speak`. Hold the button, speak, let go. Records Opus in OGG, mono, 16 kHz with `MediaRecorder`, and sends it as `tiger-voice`. Slide away to cancel. Waits for the desk's answer by watching for it to say it typed (a notification packet from Tiger Shell), and shows "Written on the desk". Uses the microphone only while held, with the foreground service type `microphone` for that time. Desk not in reach: says so before recording, not after.

### A4-02 Notices from the desk
Picture: `8.5-decide`, only the notice and its buttons. Packets of type `kdeconnect.notification` become Android notifications in one channel, with the desk's buttons. Closing on one side closes on the other. "A new device joined Home: Raspberry Pi" gets its three buttons: I know it, Look closer, Not now.

### A4-03 Quick commands
On the Desk screen: battery, how it is connected, then the commands the desk offers, by name. Lock, Next theme, Arrange windows, Capture and send, Ring the desk. A Quick Settings tile for the trackpad. The phone never shows or sends a command line of its own. **Ring my phone** from the desk rings at full volume, even when silent, until touched.

# A5 Finish

### A5-01 Larger text with two fingers
Picture: `8.7-larger-text`. Pinch on any screen except the trackpad: text and rows grow from 85% to 160% in small steps, and stay that way. Layouts must hold at 160%, and with Android's own largest font.

### A5-02 Settings and paired desks
Per desk: trackpad and typing, clipboard, files, notices, microphone, each a switch. Forget this desk. Then: theme (same as the desk, or one of four), start by itself, trackpad settings, language, licences with the KDE Connect credit, and the version. Off means off in both directions.

### A5-03 Bangla and English
Every word in `values/` and `values-bn/`. Write the Bangla as people speak it, not word for word. Digits follow the language. Android's per-app language setting works. Check that no Bangla word is cut at its top or bottom: give lines 1.5 times the text size.

### A5-04 A file you can install
`.github/workflows/android-release.yml`: on a tag `android-v*`, builds a signed, shrunk APK with the key from the repository's secrets, and puts it on a GitHub release with its SHA-256. Keep the size under 15 MB. Reproducible as far as Gradle allows. Then fill in `docs/data/android-release.json` and set `available` to true once the address answers. That turns on the link on the download page.

# A6 Test and fix

**Start only when everything above is built or paused.** The rule against testing ends here.

### A6-01 Three phones, two Android versions
Android 9 or 10, and the newest. Two makers, one of them strict about background apps. Pair, sleep an hour, wake, walk out of range, come back, restart both. With our desk, and with a plain KDE Connect desktop.

### A6-02 Every keyboard we promise
Gboard, SwiftKey, Ridmik. Swipe, speech, phonetic Bangla, emoji. Into a browser, a notes app and a terminal. What was sent and what arrived must be the same, letter for letter.

### A6-03 Large files and lost connections
A 2 GB video, 200 photos at once, Wi-Fi off in the middle, storage full. Nothing half-arrives, and the marks for phone and desk are always true.

### A6-04 Permissions and privacy
Each permission refused, then given. What is in app storage after a day. What a stolen, unlocked phone can do to the desk. Nothing leaves for any address but the desk: check with a traffic recorder.

# A7 Refine

The desk's refinement (M10 to M12) has a small part for the phone: 12 pictures on one sheet, `R21`. They are states the first pictures did not show. Each is a line in `handover/android/states.json`, and an item is finished when each of its lines is. `python handover/state.py next --track phone` prints what is left.

Here the emulator is needed. For every picture:

1. `python handover/compare.py --numbers R21.1` prints sizes, words and colours
2. Build it, then `python handover/state.py built R21.1 --track phone`
3. Bring the state up in the emulator and take `adb exec-out screencap -p > shot.png`. An emulator of 390 by 844 dp at density 2 gives the picture's own size
4. `python handover/compare.py R21.1 shot.png`, open `build/look/R21.1.png`, answer the 7 questions in `handover/refine/COMPARE.md`, fix, repeat
5. `python handover/state.py seen R21.1 "Same, with Android's own status bar" --track phone`

Add a debug-only way to open each state without a desk: an intent extra, `adb shell am start -n com.tanziro.tigershell/.MainActivity --es state R21.4`. It must not exist in the release build. Every new word in `values/` and `values-bn/`. Android's own questions and status bar are allowed differences.

### A7-01 Finding and pairing, in the desk's words
Pictures: R21.1-3. After 30 seconds without a desk: the same three reasons as the desk's own page, in the same order (same Wi-Fi, guest networks keep devices apart, Bluetooth). The code is 8 letters and numbers in fours, at the same moment as the desk. Different codes: what it may mean, and Start again. The desk's side is M12-01: if its words change there, they change here.

### A7-02 When the link is not all there
Pictures: R21.4-6. Out of reach: the last tab stays, with what waits and a button to look again. Bluetooth only: say what a file will take before it is sent, with Wait for Wi-Fi first. The desk is locked: the trackpad waits. Don't offer to unlock, that is P03.

### A7-03 What the phone must allow
Pictures: R21.7-9. Our own sentence before Android's question, one permission at a time, only when the thing that needs it is used. Refused before: the button opens the right settings page. Stopped by the phone's maker: shown after it happened once, with the button for that maker.

### A7-04 Sending, speaking, and Padma
Pictures: R21.10-12. Every transfer says one of five things: its size, Waiting, On both, the reason it failed, or Try again. Nothing heard is not an error: the words already there stay. Padma is the light theme: check the dark key strip and the waveform in it.

### A7-05 An app that installs
Feature: F53. The release has an **unsigned** APK, and Android refuses to install those, while the download page offers it. The workflow is ready. Only the owner can make the key: `handover/OWNER.md` says how, in four steps. Until the four secrets exist, do this much: set `signed` to false and `available` to false in `docs/data/android-release.json`, then `block` the item with "Waiting for the owner's key". When they exist: run the workflow on a new tag, check with `apksigner verify --print-certs`, install the file itself on an emulator, fill in the size and SHA-256, and set both to true.

# A8 Optional phone extras

The owner chose two optional phone extensions (`X10` and `X11`) to pair with desktop milestones `M13-06` and `M13-07`. Full contract in `handover/GEMINI-NEON-PHONE.md`.

### A8-01 Shared folder from the desk
Pictures: X10.1-3, X10.5. Feature: FX10. Read-only `tiger-folder-<digits>.json` catalogue on the paired KDE Connect share channel (v1, bounded 4096/65536 bytes, strict device + certificate + request correlation, requires Files permission). Browse root and nested folders, show breadcrumb, progress, Stop, SHA-256 verified On both copy, Bluetooth >= 10 MiB wait retry, and cached offline listing with Comes later.

### A8-02 Slow look at the desk
Pictures: X11.1-3. Feature: FX11. Foreground-only `tiger-view-<digits>.json` viewer on the paired share channel (requires Files and Trackpad/typing, `FLAG_SECURE`, in-memory frames only). Deliberate open, pending poll, 1 s Wi-Fi / 4 s Bluetooth picture updates with monotonic age warning, pinch and button zoom with overview, Fit all, single-use frame-bound left/right press with reverse coordinate mapping, existing Type flow, and immediate clear on Done, pause, lock, disconnect or timeout.
