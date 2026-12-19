# The link

The desk runs KDE Connect's own daemon. The app speaks the same protocol, **version 8**. So the app works with any KDE Connect desktop, and the desk works with the official app.

## Start from KDE Connect's code

Source: `https://github.com/KDE/kdeconnect-android`, commit `14c24c5` (19 December 2026). Licence: GPL-2.0-only OR GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL. Our app uses it under GPL-3.0. **Keep every SPDX header**, add one line under it saying what changed, and list the files in `android/link/NOTICE.md`.

About 3,000 lines are worth taking, from `src/main/java/org/kde/kdeconnect/`:

| File | Lines | For |
|---|---|---|
| `NetworkPacket.kt`, `DeviceInfo.kt`, `PairingHandler.kt` | 744 | Packets, identity, pairing and the code on both screens |
| `helpers/security/{SslHelper,RsaHelper,ConstantTimeCompare}.kt`, `helpers/{DeviceHelper,TrustedDevices,BoundedLineReader}.kt` | 573 | Certificate, trust, safe reading |
| `backends/{BaseLink,BaseLinkProvider}.kt` | 131 | The shape both links share |
| `backends/lan/*.kt` | 1,380 | Wi-Fi: finding, connecting, files |
| `backends/bluetooth/*.kt` | 1,192 | Bluetooth: finding, connecting, channels |

`Device.kt` and the plugin system stay behind. Replace them with one class of ours, `DeskConnection`, that holds the links to one desk, picks the best, and gives packets out as a Kotlin `Flow`. Cut every call to their settings screens, notifications and plugins.

## How a link starts over Wi-Fi

1. Each side broadcasts its identity packet over **UDP 1716**, with `tcpPort`, between 1716 and 1764. mDNS is used as well: keep their `MdnsDiscovery`
2. Whoever hears a broadcast opens a TCP connection to that port, and sends its own identity as one line of plain JSON, with `targetDeviceId` and `targetProtocolVersion` added
3. TLS starts. **The side that accepted the TCP connection is the TLS client.** The side that opened it is the TLS server
4. Version 8: both send their identity again, inside TLS. Only that one is believed. Same device id and same version as before, or hang up
5. A device id is 32 to 38 letters, digits, `_` or `-`, and is also the name in its certificate. A known desk must show the certificate we stored
6. After that: one JSON packet per line

`ACCESS_LOCAL_NETWORK` must be granted on new Android versions, or broadcasts are dropped without an error.

## Over Bluetooth

RFCOMM, service `185f3df4-3268-4e3f-9fca-d4d5059915bd` (look for the byte-reversed one too: their code does). One connection is split into channels by their `ConnectionMultiplexer`. The main channel is `a0d0aaf4-1072-4d81-aa35-902a954b1266`. Their app has this off by default. Ours has it on.

Kali's KDE Connect has no Bluetooth, so this works only with a desk that has the rebuilt package. When the service isn't found, the app says "This desk uses Wi-Fi only" and carries on.

## Pairing

`kdeconnect.pair` with `{"pair": true, "timestamp": SECONDS}`. Clocks may differ by 30 minutes at most. The answer is `pair` true or false within 30 seconds. Both screens show the same 8 characters:

> Take both public keys as bytes. Put the larger first, compared as unsigned bytes. Add the timestamp as text. SHA-256. The first 8 hex digits, in capitals.

Their `PairingHandler` does it. Use it as it is.

## Packets we use

Every packet: `{"id": ms, "type": "...", "body": {...}}`. With a file: `payloadSize`, and `payloadTransferInfo: {"port": N}` (from 1739 up, TLS, the sender listens).

| Type | Way | Body |
|---|---|---|
| `kdeconnect.mousepad.request` | to desk | Move `dx`, `dy`. Scroll: the same with `scroll: true`. Buttons: `singleclick`, `doubleclick`, `middleclick`, `rightclick`, `singlehold`, `singlerelease`, each `true`. Keys: `key` (one character or more) or `specialKey`, with `ctrl`, `alt`, `shift`, `super` |
| `kdeconnect.mousepad.keyboardstate` | from desk | `state`: whether it accepts keys |
| `kdeconnect.clipboard` | both | `content` |
| `kdeconnect.clipboard.connect` | both, once on connecting | `content`, `timestamp` in ms. Ignore when 0 or older than ours |
| `kdeconnect.share.request` | both | File: `filename`, `numberOfFiles`, `totalPayloadSize`, `lastModified`, plus the payload. Or `text`, or `url` |
| `kdeconnect.share.request.update` | both | `numberOfFiles`, `totalPayloadSize` |
| `kdeconnect.notification` | from desk | `id`, `appName`, `title`, `text`, `isCancel`, `actions` (names), `silent` |
| `kdeconnect.notification.action` | to desk | `key` (the id), `action` (the name) |
| `kdeconnect.battery` | both | `currentCharge`, `isCharging`, `thresholdEvent` |
| `kdeconnect.findmyphone.request` | from desk | Ring, at full volume, until stopped |
| `kdeconnect.runcommand` | from desk | `commandList`: JSON text, `{key: {name, command}}`. Show the name, never the command |
| `kdeconnect.runcommand.request` | to desk | `requestCommandList: true`, or `key` |
| `kdeconnect.ping` | both | Optional `message` |

List only the types we handle in `incomingCapabilities` and `outgoingCapabilities`.

Special keys: 1 Backspace, 2 Tab, 4 Left, 5 Up, 6 Right, 7 Down, 8 Page up, 9 Page down, 10 Home, 11 End, 12 Enter, 13 Delete, 14 Escape, 15 Print screen, 16 Scroll lock, 21 to 32 F1 to F12.

## Finished text

A whole sentence, in any language, as the phone's own keyboard wrote it:

1. `kdeconnect.clipboard` with the text
2. wait 120 ms
3. `kdeconnect.mousepad.request` with `key: "v"`, `ctrl: true`. For a terminal add `shift: true`

Never send words letter by letter: Bangla and swiped words break that way. Short Latin text of one character goes as a `key`.

## Small messages

Things KDE Connect has no packet for are sent as small files with `kdeconnect.share.request`. Both sides swallow files whose name starts with `tiger-`: they are never shown as received files, and are deleted after reading.

| Name | Way | What |
|---|---|---|
| `tiger-voice-<ms>.ogg` | to desk | Opus, mono, 16 kHz, 5 minutes at most. The desk turns it into words and types them |
| `tiger-receipt-<ms>.json` | both | `{"v": 1, "name": "lease.pdf", "size": 182044, "sha256": "...", "kept": true}`. "I have this file, whole." Sent after every received file |
| `tiger-arrived-<ms>.json` | both | `{"v": 1, "name": "...", "size": 0, "kind": "pdf", "sha256": "..."}`. "This landed here, do you want it?" |
| `tiger-want-<ms>.json` | both | `{"v": 1, "sha256": "..."}`. "Yes, send it" |

JSON messages are at most 64 KB. Unknown fields are ignored, an unknown `v` is dropped. The official KDE Connect app never sends these, so the desk must work without them.

## The plain Bluetooth trackpad

For a desk that isn't running our link yet, or is asking for its passphrase. The phone becomes an ordinary Bluetooth mouse and keyboard with `BluetoothHidDevice`: register with `SUBCLASS1_COMBO`, a boot-compatible report map with a mouse (3 buttons, X, Y, wheel) and a keyboard (8 bytes: modifiers, reserved, 6 keys), then pair from the phone's Bluetooth settings as with any keyboard. Latin letters only. Say so on the screen. Some phone makers leave this out of their Android: `getProfileProxy` then never connects, and the screen says "This phone can't act as a Bluetooth keyboard."
