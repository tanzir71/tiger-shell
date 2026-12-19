# M7 The phone, from the desk

The link is KDE Connect's. Our service talks to its daemon over D-Bus: `org.kde.kdeconnect`, `/modules/kdeconnect` and `/modules/kdeconnect/devices/<id>`. The phone app is built by another agent, from `handover/android/PROTOCOL.md`. If you need to change anything in that file, `block` the item and say what: both sides depend on it. Until our app is ready, the official KDE Connect app works with everything here.

### M7-01 One link over Wi-Fi and Bluetooth
Files: `tools/kdeconnect/build.sh`, `tools/kdeconnect/patches/`, `desk/tigershell/areas/phone.py`.

Kali builds KDE Connect without Bluetooth. Rebuild its own source package: `apt-get source kdeconnect`, add `qt6-connectivity-dev` to `Build-Depends`, version suffix `+tiger1`, `dpkg-buildpackage -us -uc -b`. The sources then turn Bluetooth on by themselves. At first start, our service calls `setLinkProviderState` with the Bluetooth provider's id (read `linkProviders()`: each line is `name|id`, plus `|disabled`), because it is off by default.

`phone.py`: `devices`, `isReachable`, `isPaired`, `activeProviderNames`, battery, pair requests with `verificationKey`, `acceptPairing`, `unpair`. One phone is the main one.

### M7-02 The phone panel
Files: `desk/ui/Phone.qml`. Pictures: `7.1-phone`, `7.3-pair-a-phone`.

Pairing: the desk's name, the phone's name, the code in large mono type on both screens, **They match** and **They don't**. Paired: battery, how it is connected (Wi-Fi, Bluetooth or both), and switches for trackpad and typing, clipboard, files, notices, microphone. Each switch is a KDE Connect plugin turned on or off with `setPluginEnabled`. Commands: `desk phone list | pair | send | ring | forget`. Manual page: `connect-your-phone`.

### M7-03 Arrivals
Files: `desk/tigershell/areas/arrivals.py`, `desk/ui/Arrivals.qml`. Pictures: `7.2-arrivals`, `8.4-arrivals`.

Watches Downloads and the folder KDE Connect receives into (`incoming_path`). A finished file (its size still for two seconds, no `.part` or `.crdownload`) gets an entry: name, kind, size, when, where it came from, SHA-256. Received from the phone: the notice offers Open, Keep on both, Show. Landed on the desk: offers Send to phone, Open, Check it (the fingerprint, and `clamscan` if it is installed).

Where it lives is two marks, stick and phone. "Remove from here" is offered only when the phone has answered that its copy has the same fingerprint (`PROTOCOL.md`, "Receipts"). Rules are one line each: when a *kind* lands on *device*, do *action*. Three actions: keep a copy on the other device, ask me, do nothing. Never delete by rule. Manual page: `arrivals`.

### M7-04 The phone as a microphone
File: `desk/tigershell/areas/speech.py`. The phone sends a short sound file whose name starts with `tiger-voice-`. It never shows up in Arrivals: it goes straight to SayDraft, the words go to `Type`, and the file is deleted. Only from a paired phone, only when the microphone switch is on, and never while the desk is locked. Longer than five minutes is refused.

### M7-05 Quick commands
Files: `desk/tigershell/areas/commands.py`. Writes KDE Connect's run-command list for the paired phone: Lock, Next theme, Arrange windows, Capture screen and send, Ring the desk, Start Leave no trace (a plain sentence, not a command). Only entries from the controls list that need no password. The phone shows them by name and can't send a command of its own. Remove every other entry KDE Connect adds by default.

### M7-06 A new device joined
Files: `desk/tigershell/areas/devices.py`, `desk/ui/Watch.qml`. This is the Watch app in this version, and the only part of it: L02 is later.

Only on networks marked as yours (M5-04). Watches `ip monitor neigh` for new hardware addresses, and once every 10 minutes runs `arp-scan --localnet` through the admin helper, if the person allowed it. Keeps, per network: address, maker (from `ieee-data`), name from mDNS or DHCP, first and last seen, and the name the person gives it. Phones change their address on purpose: when bit 2 of the first byte is set, say "This may be a phone you know, using a private address".

The notice: "A new device joined Home: Raspberry Pi, 192.168.1.44." Buttons: **I know it** (asks for a name), **Look closer** (opens the recipe card for it), **Not now**. No alarm words. The window is the list. Manual page: `new-devices`.
