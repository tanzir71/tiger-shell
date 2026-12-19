# M6 Built-in apps

These apps live in their own public repositories under `tanzir71/`. Here we keep, per app, `tools/<app>/`: `pin.toml` (repository, exact commit, version), `patches/*.patch`, `build.sh` that fetches into `tools/work/`, applies the patches and makes one `.deb`, and `README.md` with two lines. Never copy their source into this repository.

Starting commits: SayDraft `7ab6009c8a1ae5993f81241248ce161321bfa489`, Slate `1e84b8880f837bea97c58d7b37c54f59d0da796b`, Ingle `e6ca78d39ddf8f1bd98e77c4d98eed9443a68e5d`.

### M6-01 Slate, your notes
Slate has no licence file, and doesn't need one to ship here: it belongs to the owner of this project, who decided on 19 December 2026 that it goes on the stick. Don't block on it, don't ask, and don't add a licence to it. Its package's copyright file says: Copyright Tanzir Rahman. Shipped in Tiger Shell by its owner.

A Tauri app that already builds for Linux (`pnpm build:desktop-preview` in its workflow file). Make a `.deb` from its release build with `libwebkit2gtk-4.1-0` as a dependency. Our package adds: default app for `text/markdown`, our theme file, a first folder `~/Notes` with one short welcome sheet, and the icon. Manual page: `slate`.

### M6-02 Ingle, one workspace per client
Tauri too, Linux supported, Apache-2.0, identifier `com.tanziro.ingle`. Its `bundle.targets` is `all`, so `pnpm tauri build --bundles deb` gives the package. Our package sets idle apps to sleep after 10 minutes, because 20 open apps used 1.4 GB in its own test. Calls don't work in its web engine on Linux: the manual page says to take them in the browser. Manual page: `ingle`.

### M6-03 SayDraft runs on Linux
Python and PySide6. Its speech parts already work on Linux: 4,484 of 4,579 tests passed there. What is Windows-only, by file: `saydraft/main.py:30,40` (start-up), `autostart.py`, `insert/inserter.py:42,52,248,254` (typing), `hotkeys/` (keys, all of it), `context/foreground.py:168` and `context/uia_*.py` (which app is in front), `meetings/audio.py:89,133`, `privacy/firewall*.py`.

Patches: a `linux` version of each, chosen by `sys.platform`:
- typing: call our service's `Type`
- keys: not here. M6-04
- app in front: `State("front")`
- meetings: switched off on Linux in this version
- network promise: start the speech process with `systemd-run --user --scope -p IPAddressDeny=any`, or `unshare -n` when that is refused
- start-up: a user unit

Package: its own virtual environment in `/opt/saydraft`, made at build time from its `requirements.txt` with exact versions, because `faster-whisper` isn't in Kali. Speech models are separate packages: `saydraft-model-small` (148 MB class) comes with the image, larger ones are fetched when asked for.

### M6-04 Hold a key and talk
Files: `desk/ui/Speak.qml`, `desk/tigershell/areas/speech.py`, a small command in the SayDraft patch that takes a sound file and prints text. Picture: the pill in `2.4-slate-saydraft`.

Hold Meta+H to talk, let go to write. Plasma sends both press and release through the GlobalShortcuts portal (`org.freedesktop.portal.GlobalShortcuts`: `Activated`, `Deactivated`). Record with `pw-record` at 16 kHz, mono. A small pill above the dock shows it is listening, and nothing else moves. The words go to `Type`. Escape throws them away. Bangla and English are both on, chosen per sentence by the model. Manual page: `saydraft`.

### M6-05 Loadouts
Files: `desk/tigershell/loadout.py`, a page in `Look.qml`. Shape in the contracts.

`show` prints yours. `check FILE` lists every change it would make, in plain words, and changes nothing. `use FILE` shows the same list, asks, then applies, and can be undone as one step. Unknown keys, commands and paths outside the list are refused by name. A file from the internet is treated exactly the same as your own. Manual page: `loadouts`.
