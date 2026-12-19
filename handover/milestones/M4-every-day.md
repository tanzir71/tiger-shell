# M4 Every day

Our own windows are QML, hosted by one Python process (`desk/tigershell/ui_main.py`) with `python3-pyside6.qtquick`, `.qtqml`, `.qtdbus`. They are made once, hidden, and shown in a moment. Windows that sit on an edge use `import org.kde.layershell`. Widgets in the bar are Plasma widgets in `desk/plasma/plasmoids/`, and talk to the service with `import org.kde.plasma.workspace.dbus`.

### M4-01 Shared window parts
Files: `desk/ui/kit/`: `Theme.qml` (singleton, reads `theme.json`, follows `Changed("look")`), `Window`, `Panel`, `Button` (primary, quiet, stop), `Switch`, `Slider`, `Row`, `MenuItem`, `Field`, `Tile`, `Key` (a key cap), `Command` (colours a command line by part), `Icon` (tints `desk/icons/ui/*.svg`), `Notice`. Plus `ui_main.py`, `bus.py` and `desk/ui/main.qml`.

Sizes from the table in `03-DESIGN.md`. Each part works with the keyboard and shows focus. `Command` splits with the same rules as the recipe cards: the first word is the command, words starting with `-` are flags, the rest are values.

### M4-02 Launcher that understands plain words
Files: `desk/tigershell/find.py`, `desk/registry/intents.yaml`, `desk/ui/Launcher.qml`, `desk/apps/kglobalaccel/*.desktop`. Picture: `1.3-launcher`. Meta+Space.

`find.py` gathers apps (`.desktop` files), tools, recipe cards, controls, cheat lines, and Markdown files in Documents and Home. Score: exact name 1.0, name starts with 0.9, a whole phrase from `intents.yaml` 0.85, every word found 0.7, close spelling 0.4. Common words (what, is, my, the, how, do, i, to, on) count for nothing. Answers in under 50 ms from memory, and reloads when files change.

`intents.yaml`: 60 everyday phrases to a result, for example `what is on my network` to `recipe:map-my-network`, `is this download safe`, `who is using my wifi`, `my wifi stopped working` to `control:wifi.normal`, `turn off the mic`, `find hidden pages`, `recover deleted photos`. Ten of them in Bangla, with the English ones beside them.

The window: list left, preview right, as in the picture. Enter does the first action, Tab moves through the actions, Escape clears and then closes. A command is never run from here.

Manual page: `launcher`.

### M4-03 Control centre
Files: `desk/plasma/plasmoids/control/`, `desk/tigershell/areas/panel.py`. Picture: `4.3-control-centre`, without the parts listed as left out.

Everything on it is an entry in the controls list. Tiles: Wi-Fi, Bluetooth, VPN, Microphone. Then Wi-Fi cards: each card, what it is doing, and **Back to normal** when it is listening (`iw dev` gives type `monitor`). Then This stick: saved or not, how full, **Back up**. Then brightness and volume. Then Lock, Sleep, Save and eject. With X-ray on, pressing and holding any of them shows its command.

Manual page: `control-centre`.

### M4-04 X-ray
Files: `desk/plasma/plasmoids/xray/`, `desk/tigershell/areas/xray.py`, `desk/registry/xray/<app>.yaml`. Picture: `1.2-x-ray`.

The bar switch opens a panel under the app's menus. It lists what the app in front can do, with the command that does the same: title left, command right. Pick one to see one line on what it reads, changes or needs, then **Copy** and **Put in Terminal**. Placeholders are filled with what is selected where the app can tell us (Dolphin: the folder from its window title; no guess for the file), and shown as `FILE` otherwise.

Write these lists, 10 to 25 lines each: `dolphin`, `konsole`, `wireshark`, `firefox`, `ark`, `gwenview`, `okular`, `kate`, `spectacle`, and `desk` for our own controls. Shape: `- {title: Check fingerprint, command: "sha256sum {file}", explain: Reads the file and prints a short code that is unique to it., reads: The file, changes: Nothing}`. Only commands that exist on Kali.

Manual page: `x-ray`.

### M4-05 Clipboard in the bar
Files: `desk/plasma/plasmoids/island/`, `desk/tigershell/areas/clips.py`. Picture: `4.1-nabbit`. This is Nabbit, rebuilt for Linux.

Keep using Plasma's own clipboard history, through `org.kde.klipper` at `/klipper`: `getClipboardHistoryMenu`, `getClipboardHistoryItem`, `setClipboardContents`, and the signal `clipboardHistoryUpdated`. Add on top, in our state folder: pins, and the workspace each clip was copied in (the name of the current virtual desktop).

The island shows the workspace name and how many clips it has. Pressed, it opens the list: search, pinned first, then newest. Enter pastes into the app in front through `Type`. Delete removes. Clips marked secret are never listed or kept. Meta+V opens it.

Manual page: `clipboard`.

### M4-06 One key arranges the windows
Files: `desk/plasma/kwin/arrange/` (a KWin script), `desk/plasma/config/`. Picture: `1.4-tiled`.

Meta+Enter arranges the windows on this screen: one fills, two share half and half, three make one large and two stacked, four make a grid, more stack in the last cell. Again puts them back exactly where they were. Use `window.frameGeometry` with the area from `workspace.clientArea`, 10 px gaps, and remember the old places in the script. Dialogs and windows that can't be resized are left alone. Dragging to an edge is Plasma's own and stays on.

Also set here, and listed on the manual page `keys`: Meta+Space launcher, Meta+V clipboard, Meta+/ cheat-sheet, Meta+A control centre, Meta+P phone, Meta+T terminal, Meta+E files, Meta+L lock, Print capture, Meta+Left and Right halves. Conflicts with Plasma's defaults are moved off, not doubled.

Manual pages: `windows`, `keys`.

### M4-07 Capture
Files: `desk/ui/Capture.qml`, `desk/tigershell/areas/capture.py`. Picture: `4.2-capture`, without finding secrets.

A bar at the bottom edge: Area, Window, Screen, Record, Read text. It calls Spectacle, which does the work: `spectacle -b -n -r -o FILE` and `spectacle -R region`. Read text takes an area and runs `tesseract FILE - -l eng+ben`, then copies the words. Files go to `Pictures/Captures/` and `Videos/Captures/`, named by date and the app in front. A notice afterwards offers Copy, Open, Send to phone (from M7-02).

Manual page: `capture`.

### M4-08 Connections that come back
Files: `desk/tigershell/areas/networks.py`, `desk/ui/Connections.qml`. Picture: `4.4-connections`.

- When a network is saved, remove anything that ties it to this computer: `connection.interface-name` and `802-11-wireless.mac-address` are cleared, so it works on the next one
- Keep, in our state folder, the hardware address of each router a network was used with. Autoconnect is on only for those. Same name, unknown router: a notice says so and offers Connect and Not now. This stops a stranger's copy of your network
- The phone's hotspot can be marked as the spare: lowest priority, used when nothing else is there
- The window lists networks, devices and the phone, what each one is, when it was last used, and a switch for Come back by itself
- Started with "Leave no trace": the window says nothing is being saved

Bluetooth devices keep their pairing per computer, because each computer's radio has its own address. Say so in the window: "Earbuds need one press the first time they meet a new computer."

Manual page: `networks`.
