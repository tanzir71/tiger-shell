# M2 The core

Python 3.13 or newer, standard library plus what Kali packages: `python3-dbus-fast`, `python3-yaml`, `python3-tomlkit`, `python3-watchdog`, `python3-pyudev`. Never `pip install` on the desk. Read "Names", "The service" and "Terminal" in the contracts first.

Write it so it can run on a computer without Plasma and say "not available here", because that is where most of it will be written.

### M2-01 Project layout and installer
Files: `desk/tigershell/{__init__,paths,run,settings}.py`, `desk/install.sh`, `desk/uninstall.sh`, `desk/units/*.service`.

- `paths.py`: installed folders or checkout folders, as the contracts say
- `run.py`: runs a command as a list of arguments, with a timeout (10 s unless told otherwise), returns code, output and a plain message. The only place in the code that starts other programs. Fills `{placeholders}` per argument after splitting with `shlex`, never before
- `settings.py`: reads and writes `~/.config/tigershell/settings.toml`, whole file at a time, through a temporary file
- `install.sh`: for a running Kali with Plasma. Copies into `/usr/lib/tigershell` and `/usr/share/tigershell`, installs the units and the `desk` command, then prints what to do next. `uninstall.sh` puts stock Kali back, and leaves the person's files

### M2-02 One list of settings and commands
Files: `desk/tigershell/controls.py`. Data is ready: `desk/registry/controls.yaml`, 24 entries.

Loads and checks every entry against the contract, and names the entry and field when one is wrong. `get`, `set`, `undo`, `why`. Keeps the last 50 changes in `~/.local/share/tigershell/history.json`: what, from, to, when. `undo` takes the newest one back. Admin controls go through `pkexec`, so the person sees the system's own password window.

Add what the control centre needs and is missing: battery state, do not disturb, night light. Only with a command you can point to in a manual page.

### M2-03 The desk command
Files: `desk/tigershell/cli.py`. Every line of "The `desk` command" in the contracts, with `--json`. Commands whose part is not built yet answer "This comes with M7" and exit 4, and later items fill them in.

When the service is running, the command talks to it. When it isn't, the command does the job itself where it can. Help is written by hand, in plain words, and fits one screen. Zsh completion in `desk/shell/_desk`. Manual page: `desk-command`.

### M2-04 The background service
Files: `desk/tigershell/service_main.py`, `service.py`, `areas/__init__.py`. Library: `python3-dbus-fast`, one asyncio loop.

Implements the interface in the contracts. Each area (`clips`, `phone`, `networks`, ...) is a module in `areas/` with `state()`, `act()`, and an async `watch()`. A broken area is logged and switched off, and never takes the service down. Nothing polls faster than every 5 seconds, and nothing polls at all where a signal exists. Memory target: under 60 MB.

Notices: the service sends `Notice`, and also shows it with `org.freedesktop.Notifications`, so it works before our own windows exist. Buttons come back through `Act("notice", id, {"action": ...})`.

### M2-05 Commands land in the terminal, never run
Files: `desk/shell/tiger.zsh`, `desk/tigershell/terminal.py`. "Terminal" in the contracts says exactly how. In zsh, set the line with `zle -I; BUFFER=...; CURSOR=${#BUFFER}; zle -R` from a `TRAPUSR1` that calls a widget. The first word comes from `zle-line-pre-redraw`. Loaded from `/etc/zsh/zshrc.d/tiger.zsh`, or one line at the end of `~/.zshrc` when that folder isn't read.

A line with a newline in it is refused. So is a control character. Nothing is ever sent to a shell that is running a program: check that its foreground process group is the shell itself.

### M2-06 Finished text into any app
Files: `desk/tigershell/typing.py`, `desk/tigershell/portal.py`. "Finished text" in the contracts says what must happen.

- `portal.py`: CreateSession, SelectDevices (keyboard), Start, then `NotifyKeyboardKeysym`. One session for the life of the service. The permission is given once at install: call `SetPermission("kde-authorized", true, "remote-desktop", APPID, ["yes"])` on `org.freedesktop.impl.portal.PermissionStore`, path `/org/freedesktop/impl/portal/PermissionStore`, for our app id and for `org.kde.kdeconnect.daemon`
- Which app is in front: a tiny KWin script in `desk/plasma/kwin/front/` that calls our service with `callDBus` whenever the active window changes, sending its `resourceClass`, title and process id. Keep the last 10. This also serves X-ray and the cheat-sheet
- Terminals: `konsole`, `org.kde.konsole`, `kitty`, `alacritty`, `xterm`, `qterminal`
- Keep the old clipboard, all its types, and put it back
- Refuse when the screen is locked

Manual page: `type-in-bangla`.
