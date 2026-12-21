# Phone app progress

Written by `handover/state.py --track phone`. Do not edit by hand.

## Phone app: 29 of 30 built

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

### A8 Optional phone extras (2 of 2)

The shared folder and slow look at the desk, chosen by the owner.

| Item | State | Note |
|---|---|---|
| A8-01 Shared folder from the desk | Built | Added X10 shared folder browser over paired tiger-folder channel with SHA-256 verified copies, Stop, Bluetooth wait retry and offline Comes later |
| A8-02 Slow look at the desk | Built | Added X11 foreground slow-look desk viewer over paired tiger-view channel with zoom overview, single-use clicks and immediate clear |

### Later, phone app

- **Unlock the desk from the phone** (P03). Needs a careful security design before any code.
