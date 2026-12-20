# Phone app progress

Written by `handover/state.py --track phone`. Do not edit by hand.

## Phone app: 19 of 28 built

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

### A6 Test and fix (0 of 4)

Nothing was tested on the way here. All of it happens now.

| Item | State | Note |
|---|---|---|
| A6-01 Three phones, two Android versions | Paused | Fixed all 6 lint API-level and TileService errors, verified emulator smoke test across all tabs, themes and Bangla, added :desk unit tests and CI lint+test; needs three physical phones (Android 9/10 and newest, two makers) paired with live Kali desk and plain KDE Connect |
| A6-02 Every keyboard we promise | Paused | Verified Type screen layout, DeskKeyStrip, finished-text clipboard-paste protocol and Bangla rendering on emulator; needs physical-device testing with Gboard, SwiftKey and Ridmik into browser, notes and terminal |
| A6-03 Large files and lost connections | Paused | Verified tiger-* wire protocol parity with desk tigerfiles.h/tigervoice.cpp, SHA-256 receipt rules and :desk unit tests; needs live 2 GB video, 200-photo batch, Wi-Fi-drop and full-storage tests with a paired desk |
| A6-04 Permissions and privacy | Paused | Added explicit no-backup dataExtractionRules/backup_rules, audited 0 internet URLs and minimal emulator private storage (28 B settings + 1.4 KB identity); needs physical-device permission cycling, stolen-phone desk test and packet-capture check |

### A7 Refine (0 of 5)

The states the first pictures did not show, and a file that installs.

| Item | State | Note |
|---|---|---|
| A7-01 Finding and pairing, in the desk's words | Planned |  |
| A7-02 When the link is not all there | Planned |  |
| A7-03 What the phone must allow | Planned |  |
| A7-04 Sending, speaking, and Padma | Planned |  |
| A7-05 An app that installs | Planned |  |

### Later, phone app

- **See the desk on the phone** (P01). For emergencies with no monitor near. It depends on the desk doing its part first.
- **Full screen and pinch to zoom the desk** (P02). Comes with seeing the desk.
- **Unlock the desk from the phone** (P03). Needs a careful security design before any code.
