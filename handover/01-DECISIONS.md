# Decisions and facts

Settled before the build. If the code and this page disagree, this page wins until the owner says otherwise.

## What we are making

A live USB stick that starts any 64-bit PC into Kali Linux with a friendlier desk. It teaches as it goes, so a beginner can become an expert on the same stick. Nothing is stripped out: every Kali tool is on it.

## Settled

| Question | Answer |
|---|---|
| Base | Kali rolling, KDE Plasma 6.7 on Wayland. We add to it. We fork nothing |
| Name | Tiger Shell. English only, no translated name |
| Command | `desk`. The name `tiger` is taken: Kali ships a security checker called that |
| Language for desk code | Python 3 and QML. One background service, one command, one window host |
| Repository | One public repository for everything, GPL-3.0-or-later. The phone app reuses KDE Connect code, which needs that licence |
| Tools | All of them (`kali-linux-everything`). No kits to switch on, no "light" edition |
| Motion and effects | No blur, no wobble, no slide. Plasma's animation speed is set to instant |
| Dock | Files, Browser, Terminal, Toolbox, Wireshark, Burp Suite, Watch, Ingle, Slate, Vault (KeePassXC), Phone. Nothing else. No separators in this version |
| Dock size | Plasma's own task manager, not a widget of ours. Each task is as wide as the dock is high, so the dock is 58 high with 44 px tiles 14 apart, close to picture 1.1 (64 high, 10 apart). Owner's choice, 20 December 2026; `tests/PARITY.md` has the measurements |
| Our own apps on Linux | Nabbit and Shortcut are rebuilt here as parts of the desk. SayDraft, Slate and Ingle stay in their own repositories and are packaged from a fixed version, with patches kept in `tools/` |
| Slate's licence | None needed. It is the owner's own app, and it ships |
| Phone link | The KDE Connect protocol, over Wi-Fi and Bluetooth, with our own Android app. The official KDE Connect app also works with the desk |
| Stolen phone | Not something the desk guards against. A paired phone is trusted with everything its switches allow, KDE Connect's defaults included. Instead, the manual (Connect your phone, Security) and the download page recommend a Pixel with GrapheneOS, for privacy and in case the phone is lost or stolen (owner, during M9-07) |
| Text from the phone or from speech | Goes to the clipboard, then the desk presses paste. This is the only way that keeps Bangla and swiped words whole today |
| The Phone window once paired | Browses the phone in four tabs, Photos, Files, Messages and Notices, with the transfers and a drop zone, as picture 7.1. Arrivals becomes a tab there too. Pairing shows no QR code until the phone app and the desk agree what it holds (issue #25) |
| Where the image lives | Outside Git, on Cloudflare R2, with a torrent. Fingerprints and signature are on GitHub releases |
| Accounts, analytics, crash reports | None, on the site, the desk or the phone |
| Website | Plain HTML, CSS and JavaScript in `docs/`. No framework, no build step, no outside fonts or scripts |

## Decided for the refinement, 20 December 2026

The designs in `handover/design/refine/` settle the questions that were left open in `tests/PARITY.md`, and issues 24 to 35. The owner asked for the designs and can change any line here. Until he does, build it like this.

| Question | Answer | Where |
|---|---|---|
| Square or round window bottoms | Round stays. The 4 px edge takes the title bar's colour, so it stops looking like a ring | M11-05 |
| Window titles in two colours | One colour. Aurorae draws no more, and a decoration of our own isn't worth it | M11-05 |
| Look | One sheet 1120 wide above the dock, without a title bar, with Loadouts as a fourth tab. Super Shift T is the next theme | M12-09 |
| Capture | The small bar stays, with a switch for Photo and Video. No Scroll, no drawing | M12-07 |
| The speaking pill | Names its source, with a list to change it. No words while you speak: there are none yet | M12-08 |
| The Phone window | Five tabs: Arrivals first, then Photos, Files, Messages, Notices | M12-02 |
| Name of the cheat-sheet | **Shortcut**, the name of the owner's app. Small panel with six keys at the line, the full sheet in Terminal. Its tiles press the keys | M11-01 |
| What "known" means | Its question was answered, and it was used twice | M10-10 |
| A sentence in Find | Stop words go, then questions per job with their tools in order | M10-08 |
| Tools' commands on the desk | All 94 that the website shows, each part explained | M10-07 |
| Recipes about a network or a site | The real tool, on a network or site marked as yours, with the target filled in by us | M10-12 |
| Buttons, lists and menus in KDE programs | One generated Kvantum theme. It did not fight Plasma in the test session, so Breeze is not the fallback. Kvantum gives a default button the words of every other button, so it is filled with `accent.soft`, not `accent.base`. Kvantum counts a window without a menu bar or toolbar at its top left as a dialog and gives it `surface.window`: Kate, Files and Terminal too | M10-05 |
| Clock, Wi-Fi, battery, Bluetooth in the bar | Our own small popups, not Plasma's long ones | M11-12 to M11-14 |
| What gives way when the bar is narrow | The word Saved, then the word X-ray, then the date. Menus fold into More. The island never moves | M11-08 |
| Workspaces | KWin's own desktops, named from the island. One to start with, called Home | M11-09 |
| Questions | In the middle of their own window, the cautious button first and on Escape, at most three buttons. What can be undone is done, with Put back | M10-02 |
| The phone, once paired | All six switches on, shown once at the end of pairing. As decided under "Stolen phone", above: nothing is held back, and nothing asks again | M12-01 |
| The phone is an extra | What needs a phone is optional, and is switched from the desk (owner, 20 December). From that follows: one switch turns all of it off, and it then leaves the screen. On a new stick the link is off until Pair a phone is pressed. Anything new that needs a phone gets its own switch, off at first | M12-20 |
| The phone link in the private modes | Off until Phone is opened. Strangers on the network are a different matter from a paired phone (issue 36) | M12-04 |
| Lock screen | Ours, in our own look-and-feel package. Never a replaced Plasma file | M12-15 |
| The Shelf | Built last, from picture 4.1 | M12-19 |

## Checked against Kali's real packages, 19 December 2026

These were read from the packages themselves, not from memory.

- Plasma 6.7.4, KDE Frameworks 6.32, Qt 6.11.2, KDE Connect 26.08.3, Konsole 26.08.3, Spectacle 6.7.4, SDDM 0.21, live-build 20250814+kali4
- `kali-desktop-kde` pulls in **kwin-x11**, so `kwin-wayland` must be listed by us. The Wayland session file is `/usr/share/wayland-sessions/plasma.desktop`
- Panel scripting has `lengthMode`, `floating`, `hiding`, `opacity`, `alignment`, `offset`, `location`, `minimumLength`, `maximumLength`
- A `.desktop` file in `/usr/share/kglobalaccel/` with `X-KDE-Shortcuts=Meta+Space` registers a global key. `spectacle` and `krunner` do it this way
- QML can call D-Bus: `import org.kde.plasma.workspace.dbus` gives `SessionBus.asyncCall` with typed values
- Widgets outside the panels can sit on a screen edge: `import org.kde.layershell`, from `qml6-module-org-kde-layershell`
- Spectacle takes `-f -m -a -r -u`, and records with `-R region|screen|window`
- Konsole refuses typed text over D-Bus unless a security setting is on. We don't use it. See "Terminal" in the contracts
- **Kali's KDE Connect is built without Bluetooth.** Its sources support it when `qt6-connectivity-dev` is present, so we rebuild the package. Bluetooth is also off by default in its settings
- That version has no direct text path either, which is why text goes by clipboard and paste
- `flatpak permission-set kde-authorized remote-desktop "" yes` lets desk programs press keys without a question each time. It is in KDE's own documentation, since Plasma 6.3
- Practice sites: `dvwa` listens on 127.0.0.1:42001 and refuses other computers
- Every Kali tool: about 11.5 GB to download, 33 GB installed. The image will be 12 to 15 GB
- Not in Kali: `fcitx5-openbangla`, `navi`, `python3-faster-whisper`. Bangla layouts that are: Probhat, Khipro, Jatiya, Unijoy (in `m17n-db`)
- If Kali's nearest server is dead, the installer moves to the next one. If a package was altered, it is refused. Both were tried

## Not checked

The desk has run in a container and in a virtual machine, never on a real computer. What is still open there: M9-05, M9-08, M9-09.

- Where Plasma 6.7 loads the volume pill, the screen chooser and the lock screen from, and whether a small look-and-feel package is enough (M11-16, M12-15)
- Whether the rebuilt KDE Connect keeps a Bluetooth link with our Android app
- Memory use on an old laptop over a full day. At rest the service holds 43 MB and the window host 111 MB
- Secure Boot. Kali's own advice has been to turn it off. The manual page must say what is true on release day

## For the owner, not for agents

See `handover/OWNER.md`.
