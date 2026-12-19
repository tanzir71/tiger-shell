# M9 Test and fix

**Start here only when everything in M0 to M8 is built or paused.** The rule against testing ends here. From now on: use it, write down what breaks, fix it, use it again.

Where things go: each fault is a GitHub issue with one sentence, how to see it, and what should happen. Fix the ones that stop someone, lose work or tell a lie first. When an area holds, mark the items it covers: `python handover/state.py tested M3-02 "Four themes, two screen sizes"`. The roadmap page then says Tested.

Write tests now for what broke, and for the parts that could harm someone: the terminal line, loadouts, the stick setup, phone rules.

### M9-01 The website, everywhere
Widths 320 to 1920. Keyboard alone. A screen reader on the landing page, the Toolbox page and an article. A slow phone: first words in under two seconds. Every link. Light on JavaScript: what is left without it.

### M9-02 The desk on real Kali
A virtual machine with Kali rolling and KDE, then `desk/install.sh`. Use every window, every control, every key. Then `uninstall.sh`: the stock desk must be back. Sure to need work: global menus for GTK and Electron apps, the portal permission, the order of things at login.

### M9-03 Every theme, every screen
Four themes by every window, at 1280 by 720, 1920 by 1080 and 150% text. Contrast of every text colour. Compare with the pictures.

### M9-04 Bangla and English into every app
A Bangla sentence, an English one, and a line with both, into Konsole, Firefox, Slate, Ingle, Kate and VS Code: from speech, from a clip, and from the phone. The old clipboard must come back.

### M9-05 Phone and desk together
Our app and the official KDE Connect app. Pair, switch Wi-Fi off, carry on over Bluetooth, come back. A 2 GB file. The phone asleep. Two phones. A wrong code. Hotel Wi-Fi that keeps devices apart.

### M9-06 Memory and battery
A laptop with 4 GB, for a day. The service under 60 MB, the window host under 150 MB, nothing busy when the desk is idle. Start-up time from menu to desk, on a USB 2 stick and a USB 3 one.

### M9-07 Security review
Who can call the service, and what a harmful app could do with `Type`, `Put` and `Set`. Every admin helper: what it accepts, what it refuses. Files readable by others. What a paired phone can do, and a stolen one. What listens: `ss -ltnup` with everything on. What is left on the computer after Leave no trace and Touch nothing.

### M9-08 Three real computers
Different makes, one with Wi-Fi Kali finds hard. Start, set up saving, work, Save and eject, start on the next one. Then pull the stick out while it is working, and see what is lost. Secure Boot on and off: write what is true on the manual page.

### M9-09 The first build
The image from M8-02, with everything above fixed. `release.sh`. Check the download page as a visitor: download, check the fingerprint, make the stick, start it. Then tell the owner it is ready.
