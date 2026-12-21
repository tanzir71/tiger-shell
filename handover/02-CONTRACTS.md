# Contracts

Names and shapes that more than one part uses. Don't rename. Add new ones here in the same push. What M10 to M12 add is at the end, under "Refinement": where it differs from a section above, it replaces it once its item is built.

## Names

| Thing | Name |
|---|---|
| Python package | `tigershell`, in `desk/tigershell/` |
| Command | `desk` (entry point `tigershell.cli:main`) |
| Background service | `tigershell.service_main`, run by the user unit `app-io.github.tanzir71.tigershell.service` (this exact pattern lets the desktop give it permissions) |
| Window host | `tigershell.ui_main`, unit `app-io.github.tanzir71.tigershell.ui.service` |
| D-Bus name | `io.github.tanzir71.TigerShell`, object `/io/github/tanzir71/TigerShell`, session bus |
| Plasma widgets | `io.github.tanzir71.tigershell.<name>`: `island`, `xray`, `stick`, `control`, `dockstyle` (visuals for Plasma icontasks) |
| Theme ids | `monsoon`, `padma`, `jonaki`, `neel`. Plasma names: `TigerMonsoon` and so on |
| Installed files | `/usr/lib/tigershell/` (Python, QML), `/usr/share/tigershell/` (data) |
| Your files | `~/.config/tigershell/` settings, `~/.local/share/tigershell/` state, `$XDG_RUNTIME_DIR/tigershell/` short-lived |
| Packages | `tiger-shell` (pulls in all), `tiger-shell-core`, `-look`, `-learn`, `-phone`, `-apps` |

In code, find data with `tigershell.paths`: it returns the installed folder, or the repository folders when run from a checkout. Never hard-code either.

`themes/build.py` writes `themes/out/<id>/`. Each folder holds `Tiger<Name>.colors`, the Plasma style under `plasma/Tiger<Name>/`, `Tiger<Name>.colorscheme`, `Tiger<Name>.profile`, `Tiger<Name>.theme`, `kvantum/Tiger<Name>/`, `gtk.css`, `slate.css` and `theme.json`. The latter maps camel-case keys (`surfaceWindow`, `accentBase`, etc.) to opaque `#rrggbb` values for QML.

`tokens.json` `fixed` holds the colours that are the same in every theme: `island.surface` #08080A, `island.ink` #F4F7FA, `island.muted` #8D8E92, `island.chosen` #1C1D1F and `state.record` #FB5E33. `build.py` adds them to every `theme.json` (`islandSurface`, `islandInk`, `islandMuted`, `islandChosen`, `stateRecord`, also on `Theme` in QML). A local theme may leave them out.

Every Qt program's buttons, lists, fields and menus come from Kvantum: `themes/out/<id>/kvantum/Tiger<Name>/` holds `Tiger<Name>.svg` and `Tiger<Name>.kvconfig`, installed in `/usr/share/Kvantum/` (a local theme's in `~/.config/Kvantum/`). `desk theme` sets `kdeglobals [KDE] widgetStyle=kvantum` and `Kvantum/kvantum.kvconfig [General] theme=Tiger<Name>`, and `appearance.py` records both, so `desk setup --undo` gives Breeze back. Kate's editing area uses `Tiger<Name>.theme` (KSyntaxHighlighting), installed in `/usr/share/org.kde.syntax-highlighting/themes/`, through `katerc [KTextEditor Renderer] Color Theme`.

Window frames live in `plasma/aurorae/Tiger<Name>/`. In `kwinrc` the group `org.kde.kdecoration2` uses `library=org.kde.kwin.aurorae.v2`, `theme=__aurorae__svg__Tiger<Name>`, an empty `ButtonsOnLeft`, `ButtonsOnRight=IAX` and `BorderSize=Normal`. Normal keeps the frame's 4 px sides and bottom in `surface.sidebar` to match the title bar. This leaves room to round the bottom corners at 12 px. Aurorae cannot round the app itself.

The icon theme is `TigerShell` for dark themes and `TigerShell-Light` for Padma. Tiger Shell app icons use `tiger-<app>`; Kali apps keep the names in their own desktop files. `icons/build.py` maps the aliases.

SDDM and Plymouth both use the theme name `tiger-shell`. The SDDM `theme.conf` group `General` holds `Background` (an absolute wallpaper path), `Surface`, `Raised`, `Text`, `Secondary`, `Accent`, `OnAccent`, `Warning` and `Session=plasma.desktop`. Only that Wayland session is offered. Plymouth uses the supplied 128 px tiger mark as `tiger-shell.png`.

KScreenLocker owns authentication and loads the wallpaper from `kscreenlockerrc`. Plasma 6.7 resolves `lockscreenmainscript` from the shell package. The desk installs its own `/usr/share/plasma/shells/io.github.tanzir71.tigershell.desktop` with the look-and-feel’s `contents/lockscreen/LockScreen.qml`, the same `Greeter.qml` as SDDM and the standard Plasma desktop as fallback. Neither greeter sends responses to the desk. The locker shows counts only and counts down longer delays reported by PAM.

On first sign-in, the session environment sets `PLASMA_DEFAULT_SHELL=io.github.tanzir71.tigershell.desktop` only when no shell is selected and no standard Plasma panel file exists. Its panel file is `plasma-io.github.tanzir71.tigershell.desktop-appletsrc`. Existing profiles keep their own shell, lock screen and panel file. No system Plasma file is replaced.

`wallpaper.picture(choice, theme, palette)` returns a supplied JPEG or a private PNG in `wallpapers/` in the state folder. `mine` uses the current theme's recipe and primary display size. Build `wallpapers/weave.c` beside `delta.c` with `cc -O3 -ffast-math -fopenmp ... -lpng -lm` and install it as `/usr/lib/tigershell/weave`.

`State("look")` returns `theme`, `wallpaper`, `textSize` (100, 110, 125 or 150 percent), `colours`, `themes` (id, name, image URI, colours), `wallpapers` (id, name, image URI) and `refused` (folder to reason). Use `Act("look", "theme" | "wallpaper" | "textSize", {"id": ...})`. Only a supplied theme may take `login: true`, which runs `/usr/lib/tigershell/set-login-theme` with administrator approval. Under the configuration folder, `theme.json` feeds the desk and `slate.css` feeds Slate.

The four tabs in `Look.qml` share one sheet. Super+Shift+T (`io.github.tanzir71.tigershell.nexttheme.desktop`) runs `desk theme --next`, or `Act("look","next",{})`, in catalogue order. KWin’s front reports can include `reopen`, the names of open Wireshark and Burp Suite windows. After a theme change the notice can restore it via the same single-use offer.

`Act("look","wallpaper",{file})` takes an absolute local JPEG or PNG and keeps a private copy under a local id. The path and the copy stay out of portable loadouts. `{id:"mine",again:true}` requests another pattern. The look settings keep its `variation` and `pattern`. The renderer writes one byte per completed percent to a temporary file named by `TIGER_WEAVE_PROGRESS`. `State("look")` includes `pattern` and `weaving` (a percent during rendering, otherwise null). `Act("look","progress",{})` returns just the latter with `ok`.

An appearance change without login can return `previous` and a single-use `putBack` id. For six seconds, `Act("look","putBack",{id})` restores the previous choice, including the wallpaper when changing theme. A newer appearance change cancels the offer. `Kit.RowQuestion` holds a small confirmation or undo in the affected row.

A local theme lives under the state folder in `themes/<id>/theme.json`. Supply the same flat keys and opaque colours as a bundled theme. The first PNG or JPEG by name becomes the wallpaper. JSON and ordinary picture files only. The installed generator builds the system formats from the colours. The desk never loads a program from this folder.

## The list of controls: `desk/registry/controls.yaml`

Everything a person can switch or run is one entry. The control centre, launcher, X-ray, phone commands and `desk` all read it. Nothing on screen may run a system command that is not in here.

```yaml
- id: wifi                      # dotted, lower case, never reused
  title: Wi-Fi                  # what the control centre shows
  words: [wireless, internet]   # what people might type
  kind: switch                  # switch | range | choice | action
  get: "nmcli radio wifi"       # prints the current value
  on_value: enabled             # switch: the text in get that means on
  set: "nmcli radio wifi {value}"
  values: {"on": "on", "off": "off"}  # switch: what {value} becomes. Keep the quotes: bare on and off are true and false in YAML
  undo: "nmcli radio wifi {before}"
  explain: "Turns the wireless radio on or off. Saved networks stay saved."
  touches: This computer        # what it changes, in plain words
  admin: false                  # true shows a lock and asks for the password
```

An `on_value` that starts with `!` means on when that text is absent. `{before}` is whatever would restore the state `get` reported, in the same form as `{value}`. `range` adds `min`, `max`, `step`, `unit`. `choice` adds `options: [{id, title}]`. `action` has only `set`. Placeholders are always in braces. Values are passed as separate arguments, never pasted into a shell string. A command starting with `desk ` is run inside the service.

`power.battery` reads the combined battery state. `notifications.quiet` is Do not disturb. `screen.night` enables Plasma's night light schedule. Switch values are `on` and `off`. For a control that needs a named device, the `Set` value can be a JSON object with `value` and the required `network`, `vpn` or `card`. A single name is enough for an action. History in `~/.local/share/tigershell/history.json` records `what` (control id), `from`, `to`, `when` (UTC) and optional `context` for the selected device. Commands always come from the registry, including on undo.

## The `desk` command

```
desk                         short help
desk list [words]            controls that match
desk get ID | desk set ID VALUE | desk undo
desk why ID                  the command, what it touches, how to undo it
desk find "plain words"      same answer as the launcher
desk tool NAME               what it does, first command, what else does the job
desk put "command line"      place it in the terminal in front, without running it
desk type "text" [--terminal] put finished text into the app in front
desk theme [ID [--login] | --next]    show or change, optionally include the login screen
desk wallpaper [ID | mine]
desk phone list | pair | send FILE... | ring | forget | link [on|off]
desk arrivals | desk networks | desk devices
desk practice start|open|stop dvwa|juice-shop
desk loadout show | save FILE | check FILE | use FILE
desk stick | desk stick setup
desk setup [--undo]            turn the desk on for this user, or go back to stock Kali
desk app toolbox|watch|ingle|slate|vault|phone
desk ui toggle launcher|toolbox|cheats|control|capture|phone|connections|look|arrivals|watch|stick|clips|welcome
desk ui toggle toolbox.learn|toolbox.find|toolbox.recipes|toolbox.practice|phone.send
desk xray [on|off]
desk xray file PATH
desk capture area|window|screen|record|text
```

Every command takes `--json`. Output for people by default. Exit codes: 0 done, 1 could not, 2 wrong use, 3 needs admin, 4 not available here. Errors say what happened and what to do next.

`welcome-shown` in the user state folder prevents repeat starts of Welcome. `State("welcome")` lists `languages` and `keyboards`. `Act("welcome", "keyboard", {keyboard})` selects `us`, `probhat` or `khipro` in Fcitx 5 and retains existing group entries. `Act("welcome", "language", {language, keyboard?})` writes Plasma's translation preference (`en` or `bn`) for the next login and can select a keyboard at the same time. The other steps use the existing appearance, storage, phone and launcher interfaces.

On a live stick `State("stick").medium` gives an estimate for Welcome and This stick with `name`, `disk`, `total`, `free`, `freeLabel`, `required` (through the last partition), `locked` (partition 3 bytes) and `hasStorage` (an additional partition exists), or an empty object if unavailable. The storage helper checks the disk independently before offering setup.

`desk setup` saves the existing Plasma panels in `panels.json` in the state folder. `desk setup --undo` restores them. `appearance.json` in the same folder records each Plasma setting, desktop wallpaper and GTK import replaced by a theme, wallpaper or text size change and by the packaged first login: `{keys: [[file, groups, key, before, after]], wallpaper: {containment: [plugin, image, after]}, gtk: {version: created|added}}`, with `null` for an absent key. `desk setup --undo` puts back each one still set to `after` and treats values naming Tiger Shell files as absent. `desk.settings` opens Plasma settings. Dock launchers are `io.github.tanzir71.tigershell.<app>.desktop`. `desk app` opens the installed app, or a short description and a link to its milestone.

`io.github.tanzir71.tigershell.desktop` and `io.github.tanzir71.tigershell.ui.desktop` in `/usr/share/applications/` identify the two user services to desktop portals. Both stay out of menus. The first-login file under the user's autostart directory is separate.

The KWin script `io.github.tanzir71.tigershell.arrange` registers `Tiger Shell Arrange` on `Meta+Return` (Enter). Its snapshots stay in memory, one per output, desktop and activity. `plasma/config/shortcuts.json` maps each key to its KGlobalAccel component and action. `desk setup` and the first login marked by `shortcuts-first-login` under the configuration folder apply those bindings. In the state folder, `plasma-shortcuts.json` remembers displaced keys for `desk setup --undo`. A valid legacy backup array in `shortcuts.json` moves here on first use. Shortcut now keeps its own settings in the latter file.

`networks.panel` opens Connections. `State("networks")` returns `wifi`, `devices`, `vpns`, `live`, `temporary`, `errors` and `text`. Hardware fields when available are `hasWifi`, `wifiCount` (distinct visible names), `hasBluetooth` and `wired` (null or an object with `since`). Connected rows give `since` in local HH:MM or an empty string. Wi-Fi `automatic` needs a matching NetworkManager start and automatic activation. A different router adds `known`, `locked`, `newLocked`, `signal` and `newSignal` beside `unknown`. A missing signal is empty and an unknown lock state is null. Bluetooth rows include `powered` and `charge` (percent or null).

`Act("networks", action, args)` accepts `auto`, `spare` and `bluetooth` with `id` and boolean `enabled`, `connect` with `id` and the displayed `router`, and `selectVpn` with `id`. The action `menu` takes `name` of `wifi`, `bluetooth` or `phone` and sends `ShowWindow` with `connections.wifi`, `connections.bluetooth` or `phone:pair`. A Compare notice sends `connections:UUID/ROUTER`. The state file `networks.json` remembers router addresses, last connected signal category and preferences by connection UUID, and Bluetooth reconnect choices by adapter/device pair. Passwords and pairing keys stay with NetworkManager and BlueZ. A temporary live session keeps desk choices in memory.

For a locked profile and an open alternative, `connect` opens Compare unless it includes `allowOpen: true`. This asks for a volatile, user-only connection to the displayed router without the saved credentials or automatic joining. The locked profile stays unchanged. `otherActive` means the same Wi-Fi name is in use through a different profile.

The bar joins visible networks through Plasma's Handler. For hidden Wi-Fi only, `Act("networks", "hidden", {name, password})` sends a user-restricted profile to NetworkManager over D-Bus and returns `active` and `device` object paths. No shell command, saved desk setting, reply or notice includes the password. `Act("networks", "editor", {})` opens Plasma's network editor for enterprise settings. `Act("networks", "signIn", {})` opens Browser in a new window only while NetworkManager reports a portal. The address comes from its configured connectivity check URI.

## The service, over D-Bus

Interface `io.github.tanzir71.TigerShell.Desk`. Anything richer than a word is a JSON string, so QML stays simple.

| Method | In | Out |
|---|---|---|
| `List` | words `s` | controls `s` (JSON) |
| `Get` | id `s` | `{value, text}` |
| `Set` | id `s`, value `s` | `{ok, message, undo}` |
| `Undo` | | `{ok, message}` |
| `Why` | id `s` | `{command, explain, touches, undo, admin}` |
| `Find` | query `s` | results, see below |
| `Open` | result id `s`, action `s` | `{ok, message}` |
| `Put` | line `s` | `{ok, message}` |
| `Type` | text `s`, terminal `b` | `{ok, message}` |
| `State` | area `s` | JSON for one area: `clips`, `xray`, `phone`, `arrivals`, `networks`, `devices`, `stick`, `look`, `front`, `tools` |
| `Act` | area `s`, action `s`, args `s` (JSON) | `{ok, message}` |
| `Toggle` | window `s` | |

| Signal | Meaning |
|---|---|
| `Changed(area s)` | Ask `State` again |
| `Notice(json s)` | Something to tell the person: `{id, area, title, text, actions: [{id, title}]}` |
| `ShowWindow(window s)` | The window host shows or hides it |

The service only listens on the session bus. It has no network port of its own. Any program of the signed-in person can call every method. Treat the session as shared. `State("front")` shows the current window title and up to ten recent ones. `State("leave")` can show a waiting dialog title or a file name taken from a title. `State("xray")` can show the folder inferred from the Files title and a selected path. `Act` checks the caller for `front` (KWin), `speech` (the window host) and `notice` (below). These checks identify current bus name holders. They do not isolate programs that share the account.

For tests only, `TIGER_STATES` names a file of pictured states (`tests/states/R7.json`) or their folder (`desk/tigershell/states.py`, shape in `handover/refine/COMPARE.md`). The window host's bridge then answers from the file and never reaches the bus. The service answers what the file answers and does the rest itself, so Plasma widgets in `Desk.qml` see the same; `Act("states", "use", {"id": "R22.5"})` chooses the picture and sends `Changed` for each area it answers. Nothing on the stick sets it.

The command uses `Act` for `look` (`theme`, `wallpaper`, optional `id`), `phone` (action as written, `files` for send), `loadout` (`file` where needed), `setup` (`apply`, `undo`), `networks` (`vpn`), `stick` (`setup`), `tools` (`show`, `name`) and `xray` (`show`, `on`, `off`). File paths are absolute. Errors under `io.github.tanzir71.TigerShell.Error` end in `Failed`, `Usage`, `Admin` or `Unavailable`, matching exit codes 1 to 4.

Each installed module under `tigershell.areas` exports `state()`, `act(action, args)` and `async watch()`. Optional `bind(host)` receives the service before watches start. State and actions return JSON-compatible data and may be async. Raise `ControlError` for a normal refusal. An unexpected failure disables that area. `State("controls")` gives the registry; `Changed("controls")` follows a set or undo.

`State("panel")` gives `controls` keyed by id, `tiles` (key, title, icon, active, subtitle), available `sliders` by id, `blocked` (radio id to `hard` or `soft` from rfkill), `cards` (name, label, listening, text), `stick` (with a drive count `note` in Touch nothing), `canBackup` and `xray`. `wifi.cards` reads local adapter status. `Set("wifi.normal", card)` restores a named listening adapter. `stick.backup` opens the stick window when installed. `State("stick")` gives `live`, `saved`, byte counts `used`, `total`, `free`, and `label`, `usage`, `text`. `Act("networks", "vpn", {})` gives the selected profile's `uuid`, `active` and `name`. Plasma widgets share the session bridge in `plasma/tigershell/Desk.qml`.

`State("power")` gives supported `profiles` (power-saver, balanced, performance), `selected` and `awake`. `Act("power","profile",{id})` selects an offered profile. `Act("power","awake",{enabled})` holds or releases the desk's own session screen inhibitor. Both return the updated state.

`State("pairing")` gives only `busy`. `Act("pairing","begin",{device})` takes the selected BlueZ device path and returns a temporary `ticket`. The caller uses `check` with that ticket for mode (waiting, display, confirm, approve or done), code and message. `confirm` takes ticket and a boolean accept. Closing the popup calls `cancel` with the ticket. The temporary `org.bluez.Agent1` object at `/io/github/tanzir71/TigerShell/Pairing` handles only the chosen device and leaves the default agent in place. Neither code nor ticket belongs in a broadcast or a file.

The Qt host creates each window once in `desk/ui/main.qml`. In a window use `import "kit" as Kit`, `Kit.Theme.call(method, args, callback)` or `Kit.Theme.act(area, action, args, callback)`. The `desk` context object exposes `changed(area)`, `showWindow(name)`, `notice(record)` and `copy(text)`. `Kit.Icon` takes a `name` from `icons/ui/` without its suffix. `Kit.Command` takes a `line` and only copies it.

`State("xray")` returns `enabled`, `text` (`on` or `off`), `app`, `name`, `apps`, `window`, `file`, `why` and `rows` (title, command, preview, disabled reason, explain, reads, changes). `Act("xray", "show", {})` reads the session switch. Use `Set("xray", "on" | "off")` for a change with undo. `Xray.qml` follows `Changed("xray")` and `Changed("front")`. `Act("xray", "file", {path})` selects one absolute local file and opens the panel. KWin sends its internal id as `window` and the desktop flag as `desktop` on `front.changed`, then `front.closed` with the window id to forget its selection. The preview uses a short name. Copy and Put use the full, shell-quoted path. Neither executes it.

`await host.notice(area, title, text, actions)` returns a notice id. The service addresses `Notice` with `{id, area, title, text, actions: [{id, title}]}` only to `io.github.tanzir71.TigerShell.UI`, the window host. Plasma receives its separate `Notify` call. Only the current owner of that UI name or of `org.freedesktop.Notifications` can answer once with `Act("notice", id, {"action": choice})`. Plasma's `ActionInvoked` consumes the same answer. The originating area receives `act("notice", {"id": id, "action": choice})` internally. Calling this callback directly over the bus is refused.

Keyword arguments to `notice` include `tag` for replacement, `timeout` in milliseconds (zero waits for a decision), `urgent`, `resident` and `icon`. Replacement keeps the Plasma window and issues a fresh action id. `await host.dismiss(tag)` withdraws it. The clock loads the shared `kit/Notice.qml` in Plasma 6.7's NotificationPopup through `NoticeStack.qml`. Plasma owns the job controls, replies, history, expiry and Quiet. The power widget calls `Act("power","low",{percent, minutes})` once when an unplugged battery falls to 15 percent or lower.

KDE Connect's paired device emits `org.kde.kdeconnect.device.inputRequested()` when the disabled mousepad plugin drops an input request. No input is forwarded or replayed. Allow checks the requesting device and unlocked session again within 15 seconds. A transfer that exceeds the receiving volume's available space sends the targeted `org.kde.kdeconnect.device.share.NotEnoughSpace(s filename, x bytes)` signal to the desk before opening the file. Calls and incoming pairing questions remain in KDE Connect.

## Search results

### Toolbox progress

The private `tools.json` in the state folder maps package IDs to
`{"asked":"2026-12-20","used":2,"last":"2026-12-20"}`. Empty dates mean no answer or use yet.
The review picker can substitute one quoted absolute path for the final `--example` token. This counts as a use of the same reviewed line. A correct answer sets `asked`. A confirmed delivery of a reviewed tool line or a successful
window launch increments `used`. Neither a copy nor an install line counts. No commands,
selected files or destinations are stored. A known tool has an answer and at least two uses.
`State("tools")` returns progress, known IDs, job counts and six suggestions where available.
`Act("tools", "answer", {"name": id})` saves an answer. Starting over requires a confirmed reset.
Loadouts carry only the named progress records under `[tools]`. Applying one keeps unrelated
records and supports undo.

### Toolbox pins

`Act("tools", "pin", {"name": ID, "keep": true|false})` returns the list of `pinned` catalogue IDs, also read by `State("tools")`. Each shortcut uses `desk app tool-ID` to call `Act("tools", "visit", {"name": ID})`. The resulting `ShowWindow("tool:ID")` opens details without executing anything. Personal tool shortcuts persist independently of loadout app lists.

### Search terms

The launcher, Toolbox and website read `stopWords` and `asks` from `docs/data/tools.json`.
Each question has a sentence in `say` and an ordered list of package IDs in `tools`.
Count distinct words after removing stop words and folding case and curly apostrophes.
The first question with the largest overlap of at least two words supplies the suggestions.
The launcher also keeps exact names and explicit intents ahead of these suggestions.
The Toolbox applies the selected job and any filters to the results.

For “find hidden pages”, the launcher opens the local project review. The `review` flag takes priority over package availability. `Open("tool:ID", "visit")` opens the selected tool's details so the user can choose a local input. `put` sends the displayed example to an editable prompt. With the `>` prefix, only an exact match to a local example receives that example's explanations.

```json
{
  "id": "tool:ffuf",
  "kind": "Tool",
  "title": "ffuf",
  "text": "Local review · Find pages without an incoming link in a local website project.",
  "icon": "terminal",
  "score": 1.005,
  "actions": [
    {
      "id": "put",
      "title": "Put in Terminal"
    },
    {
      "id": "visit",
      "title": "Open in Toolbox"
    },
    {
      "id": "copy",
      "title": "Copy command"
    }
  ],
  "installed": false,
  "switch": false,
  "needs": "",
  "review": true,
  "preview": {
    "command": "desk review page-links --example",
    "explain": [
      [
        "desk",
        "Tiger Shell reads local evidence without starting the package."
      ],
      [
        "review",
        "Summarize a local input without changing it."
      ],
      [
        "page-links",
        "Find pages without an incoming link in a local website project."
      ],
      [
        "--example",
        "Use the sample or replace this flag with the path to a local website folder."
      ]
    ],
    "reads": "Built-in example",
    "changes": "Nothing",
    "time": "",
    "admin": false
  }
}
```

Kinds in tie order are `Recipe`, `Tool`, `App`, `Setting`, `Cheat-sheet`, `Shortcut`, `Sheet`, `File`. Best match first, then groups of at most four. A matching personal line comes first, followed by exact intents. Within a kind, results with all words in their own name or description precede matches through job names. Tools that still tie go easiest first. Supporting tools go last.

`Find` accepts `?` for lists and saved lines, `$` for settings, `>` for one editable command, `=` for sums, conversions and local IPv4 arithmetic, and `@` for supported phone actions. The last three return `Command`, `Sum` and `Phone` rows. Dynamic rows use the existing editable `Put`, local copy, or `Act("find", "phone", {id, phone})` after checking the selected device again. `Act("find", "recent", {})` returns up to two rows held in memory, excluding personal lines. `near` takes `query` for local spelling suggestions. Only the explicit `web` action opens an encoded web search. Lists use `ShowWindow("shortcut.list:APP")`. A missing reviewed tool can offer `install` for a rechecked package line. Switch results use `Get` and `Set`.

`registry/intents.yaml` entries have `say`, optional `bn` (Bangla), `to` (result id), optional `fallback` when a card is unavailable, and optional `value` for a switch or choice. `Open` accepts only the actions offered on the current result: `open` for a trusted desktop entry or Markdown file, `window` for a desk window, `put` for a reviewed line, `copy` for a name or line. Search never runs the line. A file in `~/Notes` is a Sheet. The index also reads Markdown in Documents and the top level of Home.

## Terminal

Lines are never typed or run by a program. Each shell started in our terminal loads `desk/shell/tiger.zsh`, which:

1. writes its process id and folder to `$XDG_RUNTIME_DIR/tigershell/shells/<pid>`, and removes it on exit
2. on signal `USR1`, reads `$XDG_RUNTIME_DIR/tigershell/line` into the editing buffer with the cursor at the end, and deletes the file
3. writes the first word being typed to `$XDG_RUNTIME_DIR/tigershell/typing`, only when that word changes

`Put` finds the newest shell whose window is in front, writes the file with mode 600, and sends the signal. No shell open? It opens Konsole and waits up to three seconds.

Each private `shells/<pid>` registration is NUL-separated: pid, parent pid, shell instance id, current directory, ready flag (`1` at a focused prompt, `0` otherwise), then a final NUL. Focus and prompt changes refresh the file. `line.target` names the shell instance allowed to take `line`. For a selected Shortcut example only, the instance id ends with `:WORD`. The shell accepts it only when the entire editing buffer still equals that one word. Other deliveries require an empty prompt. A recipe adds `:!recipe` to the instance id for a temporary ZLE hint outside the editable line. Removing `line` confirms delivery unless `line.answer` says `busy`. `.put.lock` protects this single delivery slot.

`State("cheats")` returns `app`, `name`, `target` (pid), `word`, `keys`, `examples` and `message`. It also returns the KWin id `window`, `fullScreen`, `className`, `unknown`, `private`, `enabled`, `deskKeys` and `line`. Terminal returns the first word only for an installed page, a reviewed fallback or an indexed local command manual. `known` is true for a recognized word. `review` selects the bundled `desk-review.1` manual and a local Tiger Shell example. All 94 reviewed catalogue IDs are recognized along with their utility names. The first token may differ from the typed name only when the entire line matches that reviewed entry. Zsh still compares the complete edit to the original word. `unknownCommand` and `suggestion` describe misses without echoing input. `manual` reports whether the command or suggestion has a local page. Examples from Toolbox include `parts`. `registry/keys/APP.yaml` is a list of `{keys, title}`. The package stages selected tldr-pages v2.3 sources with `python3 desk/fetch_tldr.py DESTDIR/usr/share/tigershell/tldr` for tealdeer 1.9. The package stages 191 pages. Shortcut indexes the installed `tldr-pages/pages.en/{linux,common}` directories at startup. Page retrieval is offline.

`Act("cheats", action, args)` accepts `mine` with `{}`, `add` with `title` and `line`, `remove` with `id`, `manual` with `word`, or `put` with `target`, `line` and either `id` or `word` and `index`. The private state file `mine.yaml` is a list of at most 200 `{id, title, line}` records of up to 600 characters per line. Saved lines are returned only on an explicit personal-list request or change. A value after `--password` gives `password: true` with a blank line in the list. The local file remains plain text. `put` rechecks the chosen row before delivering it to the editing buffer.

## Finished text

`Type` keeps the old clipboard, offers the new text and `x-kde-passwordManagerHint: secret` together through `org.freedesktop.portal.Clipboard`, presses paste, and puts the old clipboard back after one second. Paste is Ctrl+V, or Ctrl+Shift+V when the app in front is a terminal. Keys go through the desktop's remote-desktop portal (`org.freedesktop.portal.RemoteDesktop`, keyboard only, `persist_mode` 2, restore token kept in the state folder). Text marked secret by a password manager is never stored.

`State("clips")` returns `workspace`, `target` (destination pid) and `clips` (`id`, `index`, `pinned`, and `time` in seconds and `app`, the resource class in front, both recorded when the clip first appeared and 0 or empty for older clips). The island matches text UUIDs against Plasma's `HistoryModel` for display and single-row removal. `Act("clips", "pin" | "copy" | "paste", {"id": ...})` also takes `pinned` for pin and `target` for paste. `clips.json` in the state folder records Klipper identifiers, workspace id and name, and pin status. Clip contents remain in Plasma.

`State("capture")` gives `busy`, `mode`, `elapsed` (seconds since the recording file appeared, otherwise null), `bytes`, `target`, `pointer` and `modes` (id, title). `Act("capture", mode, {})` starts a capture. For `record`, optional `target` is `area`, `window` or `screen` and `pointer` is a boolean. For `screen`, optional `output` and `index` select a named KWin display and its zero-based shortcut. `cancelDelay` reports Escape during the local three-second countdown. `stop` activates the tray item belonging to the running Spectacle recorder after checking its process id.

The `capture.region` control opens the bar. `capture.area`, `capture.window`, `capture.screen`, `capture.record` and `capture.text` use `{file}` for the service-generated output path only. Text mode reads the result of `capture.area` locally. Pictures and recordings use the XDG media folders under `Captures/`. Local pictures and recognized text are copied on success. Depending on the result, the notice offers `copy`, `open`, `send`, `delete` (bin), `slate` (create a private Markdown note), `retry` or `room`. `Act("capture", "preview", {notification})` takes the Plasma notification number and gives a local `url` only while unlocked and the picture matches the live notice. Both this path and recognized words are omitted from the capture `Notice` signal.

`State("front").bar` supplies the app name for the bar. It looks past overlays such as Launcher and Capture. Only the original top-level window and process id can be used to target keystrokes. `Act("panel", "indicators", {})` returns `listening`, the display label for a local adapter in monitor mode or an empty string. When that is the only adapter, `onlyCard` gives its name for Back to normal. It reads the same adapter status as the control centre.

Shortcut opens on `desk ui toggle shortcut`. Terminal and `desk ui toggle cheats` open the full sheet. `Act("cheats", "allow", {target})` remembers permission for tiles. `press` takes `{target, id}` where target is the KWin window id, not the PID used by `put`. It resolves a current tile and checks focus, lock and password prompts. The keyboard-only restore token is `shortcut-keyboard.token`. `show` takes a recent window id in `target`. `lists` and `apps` take no arguments. `place` takes `value`. `line` takes `key` (show, place, opens, wait or press) and `value`. Per-app edits take `app`. `enable` takes `value`, `restore` removes the override, `saveKey` takes a `row`, optional existing `id` and a `name` for custom apps. `move`, `order` and `deleteKey` take `id`, with `index` for order.

KWin reports `fullScreen` on `front.changed` and sends `front.point` with screen-relative `{x, y}` on activation of `Tiger Shell Shortcut at Pointer`. The service emits `ShowWindow("shortcut.point:X,Y")`.

The launcher entry `desk:shortcut` opens the editor via `ShowWindow("shortcut.settings")`. `lists` includes `pinned` for apps shown in the sidebar. `apps` lists open apps before installed ones. `Act("cheats", "mouse", {key, value})` accepts `enabled`, `back`, `forward` and `middle` with boolean values under `line.mouse`. All default to false. When active, Plasma's `kcminputrc` group `[ButtonRebinds][Mouse]` uses `ExtraButton1`, `ExtraButton2` or `MiddleButton` with `Key,Meta+Ctrl+/`. This separate binding opens at the pointer while Super and / keeps its numbered view. A conflict leaves the other binding in place. Switching off or running `desk setup --undo` releases the assignments that still belong to Shortcut.

The KWin script `io.github.tanzir71.tigershell.front` sends `Act("front", "changed", {"resourceClass": string, "title": string, "pid": number})`. The service accepts it only from the connection that holds `org.kde.KWin`, because `Type`, `Put` and dictation trust it; any other caller gets `Error.Failed`. `State("front")` returns these fields plus `recent`, up to ten windows in memory, newest first. The state folder holds `keyboard.token` and `portal-<app id>` markers for permissions granted at installation. Only the two named apps `io.github.tanzir71.tigershell` and `org.kde.kdeconnect.daemon` are offered remembered permission. The clipboard portal serves all restored MIME types until the next copy.

## Recipe cards: `desk/registry/recipes/*.yaml`

```yaml
id: map-my-network
title: Map my network
group: On my network
order: 1
asks: List the devices Watch has recorded here, with their last known addresses and times.
needs:
  network: The connection marked in Watch
command: desk report inventory {network}
parts:
- - desk report inventory
  - Read the device history from Watch. Older records may belong to devices that have left.
- - '{network}'
  - Use only the current marked connection. Changing networks clears this choice.
touches: Watch history on this network
changes: Nothing
undo: Nothing to undo
time: A moment
admin: false
mine_only: true
next:
- who-is-using-my-wifi
- see-what-a-device-offers
```

Every card has a positive order and an undo sentence. Local inputs use file, folder or card. NetworkManager supplies interface, me and the IPv4 gateway (router). A network is an opaque connection token. Only a device selected from that connection’s Watch history is accepted. Look closer opens the device card with that record selected.

`desk report KIND SCOPE [INPUT]` reads local evidence. Inventory uses the current marked connection. Device adds a Watch hardware address, clients adds a router CSV. The stack, tls, pages and forms reports take a site origin and a local folder or file. With a built-in practice origin, `--example` reads a labelled teaching sample. These are local reports. The service rechecks each terminal request with `Act("recipes", "evidence", {words})` before the local reader starts.

Toolbox uses `choices` with field device or site, then passes the site or device with preview, copy and put. `markSite` accepts url and a boolean mine. Personal origins are kept in `sites` in private networks.json, in memory for a temporary session. Only the window host may change them. An HTTP or HTTPS origin has no path, credentials, query or fragment. The two built-in practice origins are always available.

`State("recipes")` gives `network` (`token`, `name`, `interface`, `mine`, `options`), `groups`, `cards` in reading order, `locked` summaries without commands, and `practice`. With several connections, `select` takes the opaque `id` of one current option. It leaves both connections active and grants no permission. Only one active wired or Wi-Fi connection can be marked. Its token expires when the connection set, local IPv4 address, access point or desk session changes.

`Act("recipes", "mark", {token, mine})` sets permission for the displayed connection. `open` takes `id` and emits `ShowWindow("recipe:ID")`, also used by the launcher action `card`. `preview` takes `id`, `value` and `token` and returns `line`. Local files also return the checked `path` and `size` in bytes. A missing path may return a `suggestion` for the person to accept. `copy` and `put` take the same fields and `line`, which must match the recalculated preview. Network commands and links to them are filtered before leaving the service.

### Run here

Each unlocked card includes `runHere`. This requires a matching id and command from `recipe_worker.COMMANDS`, no administrator access and no changes. A local preview also returns `identity` for eligible files or a `runReason` if the selection needs Terminal.

Only the window host can call these recipe actions. `run` takes the preview inputs, line and identity. The service rechecks permission, recalculates the line and starts one private job. It returns `job`, `phase` and `lines`. A new run replaces the previous result. No result is published through State or Changed.

- `poll` takes the job and optionally the last phase. Running jobs give the latest lines and elapsed seconds. Final phases `done`, `denied` and `error` give a summary, lines, completion time and duration. Repeating a final phase returns `unchanged`.
- `stop` takes the job and clears it, including when leaving the card. A running job expires after five seconds without a poll. Results expire after a minute without a poll.
- `copyResult` and `keep` take a completed job. They use the full text held by the service. Keep uses the usual Notes review and undo.

The Linux worker uses an argument list or the local report reader. It requires Landlock ABI 3 and libseccomp, enforces no new privileges and stops after 30 seconds or 256 KiB. Terminal delivery stays separate.

## Learning path: `desk/registry/paths/*.yaml`

In Web apps, steps 2–7 use local investigation samples. Their stable IDs retain existing progress. A file step adds `file`, `sha256` and a private `why` map for argument feedback. Its empty `check` list selects exact shell token comparison. `Act("learn", "put" | "restore", {id, line})` rechecks the line and fingerprint. Put builds a command from installed arguments and the private session copy. Restore replaces only that copy. No learner input is executed.

`{id, title, line, steps: [{id, title, tool, goal, where, guided, gaps, check, next_hint}]}`. `guided` is the full line. `gaps` is the same line with `____`. `check` is a list of words that must be in the person's own line. Progress is `~/.local/share/tigershell/learned.json`: `{step_id: {times_alone: 2, last: "2027-01-14"}}`. Twice alone counts as known.

`State("learn")` returns the path with `times_alone`, `last`, `known` in place of each step’s `check`. `Act("learn", "check", {id, mode, line})` accepts the short step id and `gaps` or `alone`. It returns `correct` and `message`, plus the updated `path` after a correct independent answer. Gap answers follow the example; independent answers match whole words in any order. These are observations about the local site. No answer is executed or saved. The progress key is `path-id/step-id`.

`State("learn").offline` lists `passwords`, `traffic` and `files` from `desk/registry/paths/<id>.yaml`. Each has a summary, an outcome and six steps. Each step includes a goal, tool, file, gaps, help, question, reason and done flag. The installed command, digest, finding, hint and interpretation stay out of the list. `Act("learn", action, {path, id})` accepts `sample` and `restore` for a checked location and preview, `put` with an extra `gap` for a checked Terminal line, and `answer` with an extra `answer` for a finding. A changed copy returns `changed` and requires restore. One correct finding saves `{solved: 1, last: "YYYY-MM-DD"}` in learned.json. Offline loadout counts are 0 or 1.

## Local practice sites

`State("practice")` returns `sites` with `id`, `name`, `url`, `installed`, `ready`, `busy`, `phase` (checking, approval, starting, stopping or empty), `since` (local HH:MM while ready), `error` and `owner` (help for an occupied practice port). `Act("practice", "start" | "open" | "stop", {site})` accepts `dvwa` (42001) and `juice-shop` (42000). `practice.start` and `practice.stop` use DVWA. Start waits for an HTTP response and opens the browser. Open rechecks a running site. Stop can cancel a start and releases only the calling desk's session. The bar flask returns to Practice sites. The two Copy controls put one sample sign-in value each on the clipboard.

The learn package installs `desk/practice/practice-session` as `/usr/lib/tigershell/practice-session` (0755) and the five units alongside it in `/usr/lib/systemd/system/` (0644, never enabled). The image provides `kali-linux-labs`; the host also needs `iproute2`, `pkexec`, systemd and `systemd-socket-proxyd`. The helper starts `tiger-practice-hold-PORT.service` with an anonymous pipe from the desk. `tiger-site-PORT.service` and `tiger-practice@PORT.service` share a private network namespace. `tiger-practice@PORT.socket` exposes only IPv4 loopback. The units stop when the pipe closes. Both sites, their proxies and the DVWA workers use PrivateTmp and ProtectHome. `tiger-practice-php.service` joins the DVWA network namespace, loading only the packaged 42001 pool via `/usr/lib/tigershell/practice-php.conf`. The server and workers bind `/run/tiger-dvwa` over `/run/php`. The pool uses MariaDB’s local Unix socket. Stop closes the private workers. The system `mariadb` service stays running on 127.0.0.1:3306. A pre-existing listener blocks start; the desk never stops someone else's service.

## Built-in apps

`tools/APP/build.sh` reads `repository`, `commit` and Debian `version` from `pin.toml`. The shared `tools/source.sh` fetches the exact revision into a fresh directory under `tools/work`, applies the patches in filename order and provides `pack PACKAGE`. The output is `tools/work/PACKAGE_VERSION_ARCH.deb`. Build scripts and patches stay in Git; upstream checkouts and packages do not.

`slate` opens the editor. `com.slate.workspace.desktop` accepts local Markdown files (`%F`). The Plasma session adds `/etc/xdg/tigershell-defaults` to `XDG_CONFIG_DIRS`; personal `mimeapps.list` entries win. Slate registers `~/Notes` on first use and creates `Welcome.md` only in a new folder. Its `desk_palette` bridge reads only hex colours from `tigershell/slate.css` under the user configuration directory. System appearance reloads them on focus.

`ingle` opens `com.tanziro.ingle`. Each open page has an in-memory background timer. The selected page, visible page and apps with `keep_awake` are exempt. After 600 seconds Ingle uses its usual sleep action. Selecting a sleeping app wakes it.

`saydraft type FILE` checks `State("front")` before and after recognition and sends the result to `Type`. Only mono, signed 16-bit, 16 kHz WAV up to 120 seconds is supported. Linux uses the desk for keys and recording. Meeting capture is off. `/opt/saydraft` is a Python 3.13 virtual environment. The command starts `saydraft.socket` on demand. Its private `%t/saydraft.sock` accepts audio bytes until EOF and returns UTF-8 JSON with `text` or `error`. The `saydraft.service` worker has no IP access, keeps the model warm for two idle minutes and never writes recordings or transcripts.

`tools/saydraft/model.sh small` builds the image's `saydraft-model-small` (multilingual Whisper Base). Optional `medium` and `large` packages use Whisper Small and Medium. Each installs in `/usr/share/saydraft/models/SIZE`. Only the package builder downloads weights, verifying all four files. The worker chooses the largest installed size at startup.

`saydraft transcribe FILE` prints UTF-8 text. `-` reads a WAV from standard input. The desk uses `pw-record` from `pipewire-bin`, the GlobalShortcuts portal action `dictate` (preferred `LOGO+h`) and the existing `Type` request. Only portal activation starts listening. `State("speech")` has `bound`, `phase` (`idle`, `starting`, `listening`, `writing`, `returning`, `pasting`, `written`, `changed`, `silent`, `missing`) and, during a recording or result, `id`, `app`, `phone`, `seconds`, `levels`, `source` and `sources` (id, name, icon and local PipeWire node name if present). State and signals carry no audio or transcript.

The desk window process owns `io.github.tanzir71.TigerShell.UI`. Only that connection can call `Act("speech", action, {id})`. `visible` and `hidden` confirm the indicator is present or has closed before pasting. `stop` finishes and writes, `cancel` discards. `source` also takes `source` from the list, switches a local recording while the shortcut is held or selects the next microphone after silence. A phone sends a completed recording from its own screen. `phone` opens Phone when no local input is available. `result` returns `words` only after recognition and the destination check, for four seconds after a paste or 15 seconds if the window changed. In the latter case `copy` explicitly leaves a private selection for manual paste. Lock, dismissal and a new recording clear the result.

## Phone

Opening Phone calls `Act("phone", "open", {})` after unlocking. Only an enabled link can start KDE Connect or configure its Bluetooth provider. A fresh home starts off. Pair a phone or `desk phone link on` enables it. Passive state reads, including Arrivals, never start it. Both XDG and D-Bus launch through `/usr/lib/tigershell/phone-start`. When startup is manual or the kernel has `noautomount`, opening Phone creates `$XDG_RUNTIME_DIR/tigershell/phone-requested` for this login. Actions `resume` and `unpin` dismiss the pending question and remove Phone from the dock respectively.

Build `tools/kdeconnect/build.sh` against the pinned Kali source. Install `kdeconnect`, `kdeconnect-libs` and `qml6-module-org-kde-kdeconnect` at `26.08.3-1+tiger2` together. Bluetooth is required at compile time. `phone-bluetooth-configured` in the configuration folder records the initial provider setup so later user preferences win. `main-phone` holds a KDE Connect device ID. A single paired phone becomes the main one. An offline main phone is never replaced with another reachable device.

`State("phone")` and `Act("phone", "list", {})` return `desk`, `main`, `wifi`, `bluetooth`, `text` and `devices`. Each device has `id`, `name`, `type`, `main`, `paired`, `reachable`, `links` (`lan` or `bluetooth`), `battery` (percent or null), `charging`, `request` (`incoming`, `outgoing` or empty) and `code` (eight characters while pairing). `pair`, `forget` and `main` take `{id}`. `accept` and `reject` take `{id, code}` from the displayed request. Only KDE Connect handles trust and transport.

Each phone's `permissions` maps the available `input`, `clipboard`, `files`, `notices`, `microphone`, `commands` and `ring` plugins to booleans. Its `noticeDirections` lists the supported directions (`send`, `receive`). The notices switch is on if either is enabled and changes both where supported. `Act("phone", "permission", {id, name, enabled})` changes any except `ring`. `refresh` asks KDE Connect to look again. `pair` without arguments opens `phone:pair`. `send` takes `{files}` (ordinary absolute paths), `ring` and `forget` need no arguments. All three use the main phone unless `id` is supplied. Success on send means KDE Connect took the request.

The Tiger build adds `kdeconnect_tigervoice`, disabled by default. It takes `tiger-voice-<ms>.ogg` out of the normal share path. Accepted packets arrive in memory as a targeted `org.kde.kdeconnect.device.tigervoice.Recording(ay)` signal on the paired device's object path. No extra packet types.

The voice plugin accepts a single recording up to 16 MiB. `State("speech")` sets `phone: true` during phone dictation. The service verifies the signal owner, live pairing, microphone plugin and screen lock before recognition and again before `Type`. `saydraft transcribe --phone -` takes mono Ogg Opus on standard input. The network-isolated worker checks the decoded duration (five minutes maximum), resamples to 16 kHz and keeps all audio in memory. Ordinary WAV input retains the two-minute limit.

### Quick commands

`State("commands")` returns the available keys and labels in `commands`. The Tiger version of KDE Connect's `runcommand` plugin accepts a live list from the owner of the Tiger Shell bus name at `devices/<id>/runcommand`, `org.kde.kdeconnect.device.runcommand.setDeskCommands(s)`. It replaces the list as a whole, leaves every `command` string empty, disables remote setup and directs `DeskCommand(s)` only to the desk. The regular KDE Connect command file is ignored and left intact for users returning to the stock package.

Only a paired phone with the `commands` permission can use the list. `lock` uses `power.lock`, `theme` cycles the built-in `look.theme` options, `arrange` invokes `desk.arrange`, `ring` plays `desk.ring` at the current volume. `capture` requires Files, a 30-second `phone.confirm` prompt and `capture.screen`. After review, a separate Send action sends only to the requesting phone. `temporary` explains how to choose Leave no trace. It cannot reboot the computer. No administrative entries.

## Arrivals

`State("arrivals")` gives `items`, `rules`, `kinds` and `text`. Up to 256 entries in private `arrivals.json` under the data folder. Public fields: `id`, `name`, `kind`, `when`, `size`, `sha256`, `source`, `stick`, `phone`, `confirmed`, `canRemove`. `Act("arrivals", "send" | "offer" | "keep" | "open" | "show" | "check", {id})` uses a current entry. `remove` requires `{id, confirmed: true}`, a matching receipt from the connected main phone and an unchanged local file. `rules` takes `{before, rules}` in loadout format. Only the service supplies `{file}` to `arrivals.open`, `arrivals.scan`, `arrivals.trash`.

The Tiger build of `org.kde.kdeconnect.device.share` sends targeted signals `FileArrived(s)` for completed local paths and `TigerMessage(say)` for bounded in-memory JSON files. `sendTigerMessage(say)` sends the same format. Unknown versions are ignored. An `arrived` message can include `origin`, an optional printable app label up to 60 characters, for display only. A phone's `want` is accepted only for a file explicitly offered to it within five minutes. Rules never delete. `desk ui toggle arrivals` opens the first tab of Phone, even before pairing. `ShowWindow("arrivals:ID")` selects an entry there.

In M12-03, `State("arrivals")` also gives `main` (the main phone ID), `stripAvailable` (mat2 installed) and `checked` (the last matching receipt time). Rows include `status`, `amount` (formatted size), `program`, `scan`, `other` (the previous confirmed fingerprint after a change), `checked`, `missing` (Unix seconds), `origin` and `detail`. A pending download has no fingerprint or actions. A missing file remains visible for a day. `Act("arrivals", "read" | "stop" | "strip", {id})` reads a program as text in Kate, stops a scan or waiting copy, or writes a separate cleaned copy using mat2. `downloads` takes no arguments. A scan reports its result in the row. Only an unchanged file with the matching main phone receipt can be moved to the bin.

## Debian packages

`bash packaging/container.sh` runs `packaging/build.sh` as an unprivileged user in the pinned Kali build container. The complete `image/work/repo/` contains the signed `tiger` distribution, `pool/`, `tiger-archive-keyring.gpg`, `SHA256SUMS` and `SHA256SUMS.sig`. The key is made for that build only. The separate `--desk-only` output in `image/work/desk-repo/` cannot be used for an image. The `packages.yml` workflow is started by hand.

`tiger-shell` is the metapackage. Its `/etc/skel/.config/autostart/io.github.tanzir71.tigershell.desktop` runs `/usr/lib/tigershell/first-login` once for new Plasma accounts. `desk setup` starts the packaged user services and enables them after installing the panels. `activation.json` in the state folder records the original enablement and running states and the two KWin switches for `desk setup --undo`. The learn package's practice services stay off until requested.

Both installers use `terminal-hook` under the state folder to mark an addition to `.zshrc` (`created` or `appended`). Undo removes only the unchanged block it added. A pre-existing hook, a symbolic link or a global Zsh loader needs no edit.

## Offline manual

`desk.help` opens `/usr/share/tigershell/docs/manual/index.html` with `xdg-open` from the tiger menu. `desk/offline.py` stages the written chapters from `docs/data/manual.json` with local paths, chapter navigation, search and command copying. External addresses appear as text.

The `desk` commands on manual pages follow the command table above. External examples are `ls`, `ls -a`, `pwd`, `exiv2 FILE` and `sha256sum -- FILE`. The release checks are `gpg --verify SHA256SUMS.sig SHA256SUMS`, `sha256sum -c SHA256SUMS` on Linux, `shasum -a 256 -c SHA256SUMS` on macOS or `Get-FileHash FILE` in PowerShell. The reader substitutes a local filename for `FILE`.

## Live image

My desk uses `persistence-media=tiger-stick` in GRUB and Syslinux. The image installs `/etc/initramfs-tools/hooks/tiger-persistence` to restrict live-boot to the disk mounted on `/run/live/medium`, partition 3, label `tiger-persistence`. If the disk cannot be identified, it skips persistence. The additional Kali choices under More keep their own options. The first seven fit on one page, with the generated live and utility entries reachable by scrolling. GRUB loads Geist 12–15 and the installer menu that live-build selects for graphical or text installation.

With Plymouth active, the live-boot hook passes the original options to cryptsetup over the same anonymous input pipe. It allows three prompts for the stick. Ctrl+D leaves the space closed. Other media keep the distribution’s prompt. The image includes Geist, `field.png` and `cursor.png` in the initramfs. The boot line appears after five seconds.

`/etc/systemd/system/plymouth-poweroff.service.d/tiger-stick.conf` keeps the live power-off renderer until the final hook with `SurviveFinalKillSignal=yes`, disables its boot log and selects `tiger-wait-slate` or `tiger-wait-storage`. Plymouth shows the wait detail after three seconds. The image’s `/usr/lib/systemd/system-shutdown/tiger-stick` only requests `tiger-stick-safe` at live power-off after checking mounts and swap, syncing, and checking for outstanding I/O. When a check fails the screen stays on Saving. The prompt is not a substitute for a successful unmount.

Leave no trace and Touch nothing set `systemd.swap=no init_on_free=1`. Touch nothing adds `noswap noautomount`. With `noautomount`, `90-tiger-touch-nothing.rules` sets UDisks system and no-auto hints, and `00-tiger-touch-nothing.rules` asks for fresh administrator authentication on UDisks mount and unlock requests. These cover Files, not writes by an administrator.

`desk stick` adds `folders` (up to six home folders with `name`, `bytes` and a formatted `size`) to the quick session state. Hidden folders count together as App files. `Act("stick", "usage", {})` counts those folders. `Act("stick", "setup", {})` opens `ShowWindow("stick:setup")` for local review. `desk stick setup` reviews the plan in a terminal. Neither accepts a target device, passphrase or confirmation over D-Bus.

`/usr/lib/tigershell/stick-storage` runs through `pkexec`, action `io.github.tanzir71.tigershell.stick`. Use `setup`, `copy`, `clone DEVICE` or `restore FILE`. One approval covers one request, and private pipes carry the confirmation and the data. The helper reports the boot device and exact partition boundaries, waits up to five minutes and checks the complete plan again. Setup supports the pinned ISO's two-partition DOS table on 512-byte-sector USB storage below 2 TiB, with at least 512 MiB available. Partition 3 has LUKS2 label `tiger-persistence`, inner ext4 label `persistence` and `/persistence.conf` containing `/ union`. Copy streams the locked partition to the signed-in user, who creates a new file on another physical drive.

The window and `desk stick copy DEVICE` invoke `clone DEVICE` locally under the separate admin action `io.github.tanzir71.tigershell.stick.clone`. A whole removable USB disk must be writable, unmounted, different from the boot medium and large enough for the original image and complete locked partition. Type its displayed name including the disk suffix to proceed. The helper checks the source and destination disk sequences again, writes and reads back the copy, then installs the boot sector with partition 3 extended to the last whole MiB. The encrypted filesystem retains its original size. Locked copies use the same passphrase. No key enters the copy operation.

Setup reports `{step: 1|2|3}` after review for partitioning, locking and checking. Clone reports `{percent}` while writing and comparing. Both finish with `{done: true}`. Stop during file backup removes only the incomplete new file. Space cleanup is local to This stick. It reviews regular files in the thumbnail cache, home Bin and recordings over 30 days old. Only previews start selected. Disks (`gnome-disk-utility`) handles Change passphrase for the live encrypted partition.

The window and `desk stick restore FILE` invoke `restore FILE` locally under `io.github.tanzir71.tigershell.stick.restore`. The helper opens the regular file as the signed-in user, verifies LUKS2 with label `tiger-persistence` on a separate drive and retains its descriptor. The file must be a whole number of MiB, at least 512 MiB and fit after the image. Only a fresh two-partition boot stick is eligible. Review and type the boot stick name. Steps 1 to 3 are creating the partition, writing the encrypted bytes and checking them by reading them back. Restore takes no passphrase.

`State("stick").mode` is `My desk`, `Leave no trace`, `Touch nothing` or `Installed system`. When mounted, `low` warns both the bar and Control Centre below 5 GB or 5 percent remaining. `freeLabel` and `usage` use decimal units, rounding to whole numbers from 10. `encrypted` indicates a confirmed encrypted live persistence mount. A detached live device has `missing: true` and `saved: false`. Use `saved` to decide whether changes survive shutdown.

`image/pin.toml` records the upstream revision, Kali mirror and signed snapshot digest, builder packages, required image versions and all 13 local packages. `TIGER_ARCHIVE_KEY` is the public fingerprint from the package build log. `bash image/build.sh` stages only the verified set under `image/work/live.*/kali-live/kali-config/variant-tiger/packages.chroot/`. `image/output/tiger-shell-VERSION-amd64.{iso,packages,size}` contains the image, the live filesystem's installed package list and the byte count.

## Signed downloads

`image/build.sh` also writes `tiger-shell-VERSION-amd64.commit` with the source revision. `bash image/release.sh prepare`, `sign DIRECTORY` (offline), `publish` and `verify` use `image/output/release-VERSION/`. See `image/README.md` for the environment. GitHub tag `vVERSION` points to the image source revision. `docs/data/release.json` stays at schema 1. `file`, `bytes`, `publicKey`, `fingerprint` (full primary key), `packages` and `notes` accompany `version`, `date`, `size`, `url`, `torrent`, `sha256`, `checksums`, `signature` and `available`. Only verified public downloads set `available: true`.

The unsigned preview path uses `python -I image/github_backup.py` with `prepare`, `check`, `publish` or `verify`. It preserves the full ISO, creates numbered backup files in `image/output/github-VERSION/` and sets `signed: false` for this desktop release. The website shows `backup` (GitHub URL), `parts` (count) and `partChecksums` in addition to the whole-image SHA-256. The signature, key and torrent fields are empty. `url` stays empty until an optional single-file mirror passes verification. Android follows its own release schedule.

## Cover before you share

The Capture notice adds `cover` for still pictures and `keep` for pictures or recognized words. Phone file sends can return `{ok:true, review:true, message}` to indicate a pending review. A phone screenshot request requires approval before capture, followed by review and a separate send action. A queued transfer handed to the reviewer uses status `review`.

`ShowWindow("cover:ID")` opens one local review. Only the desk UI can use `Act("cover", "read" | "save" | "original" | "cancel", {id})`. The read result includes a preview, oriented source width and height, reading status, suggestions, warnings and the number of pictures remaining. Save takes `boxes` in integer source pixels with `x, y, w, h`. The result can contain a `next` review ID. Original is available only when preparing a phone transfer. Reviews expire after ten minutes. Public state is empty.

The export is a fresh RGB PNG in Captures. A single-use notice offers Open, Keep in notes and, when available, Send to phone. Only an explicit send on that notice can hand the reviewed selection to KDE Connect. Changed files and changed pairings invalidate the selection. The authorization expires in five minutes.

## Keep in notes

KWin owns `Tiger Shell Keep` (Meta+N) and `Tiger Shell Open Sheet` (Meta+Shift+N). `Act("notes", "keep", {})` requires KWin and an unlocked seat. The idle Zsh widget responds over a short-lived private `keep-PID` socket only on request. The desk checks the peer, active Konsole tab, finished command and visible result. A selection can include scrollback. Nothing is rerun. Likely secrets require a single-use notice decision within 30 seconds.

The island uses `menu`, `choose` (workspace, name, create), `review`, `open` and `undo` (id). Only feedback and a six-second undo ID are in `State("notes")`. `ShowWindow("kept")` opens the review. Only the desk UI can `read` a sheet. Per-workspace destinations live in `note-sheets.json` under the state folder. Default sheets are `~/Notes/YYYY-MM-DD.md`. Pictures and long results use private relative links under `~/Notes/Kept/`. Capture and SayDraft each offer `keep` for their own live result.

## Watch

### Local alarms

`State("devices")` adds `alarms` (join, router, listener, keyboard), `alarmEvents` (live events with IDs, facts and allowed actions), `decisions`, `alarmNote` and `volatile`. Only the desk UI can call `Act("devices", "alarm", {id, enabled})`, `decide` with an event ID and action, or `review` with a decision ID. Plasma uses the existing single-use notice route. `ShowWindow("watch:alarm:ID")` opens the current detail. Alarm switches and up to 512 local records live in `~/.local/share/tigershell/watch-alarms.json`. Records expire after 30 days. Unsaved live sessions keep them in memory only.

Router compares a local IPv4 default route and completed ARP entry on the selected connection. Leave rechecks the active connection and gateway, then addresses that exact NetworkManager owner and object. Listener compares local TCP listening sockets, excluding loopback. Approval identifies the executable, bind address and port. Close rechecks the socket and process identity, then sends SIGTERM by pidfd. No process identifiers come from the UI.

Keyboard starts off. The Watch package installs `tiger-keyboard.socket`, `tiger-keyboard.service` and `91-tiger-keyboard.rules`. The local sequential packet socket `/run/tiger-keyboard.sock` accepts `add eventN` only from root. The service validates the USB keyboard and seat, then holds extra nodes with EVIOCGRAB before udev finishes its add event. It never reads key data. Only the active local user can poll, release a specific live ID, refuse it or switch off. Losing the last working keyboard releases a hold. Loss of the seat, service or 12-second session lease releases all holds.

Watch also returns `previous` (the name of the last approved connection after a change), `since`, `checked` (local ISO times), `wireless`, `tooLarge`, `awaiting` (waiting for approval), and `options` with `id`, `name` and `wireless`. Choose through the existing `Act("recipes", "select", {id})`. Selection never grants permission. The recipe network also reports `wireless` and `tooLarge`. Device rows add `count` (observations), `here` (seen in the last ten minutes on this connection) and `isNew` (introduced since the initial list and still unnamed). Old records default to one known observation. `Act("devices", "forget", {token, mac})` removes only that local history entry.

`State("devices")` returns `network`, `token`, `mine`, `checks`, `checking`, `note`, `text` and `devices`. Watch shares the active connection permission with Recipes. Actions take the current token: `mark` with `mine`, `checks` with `enabled`, `save` with `mac` and `label`, `look` with `mac`. `ShowWindow("watch:TOKEN:MAC")` selects the name field. The private `devices.json` in the data folder keeps `address`, `maker`, local `name`, `first`, `last` and `label` per hardware address per NetworkManager profile. Temporary sessions use memory.

The service supplies the interface for `watch.neighbours` and `watch.monitor`. `watch.check` uses `/usr/lib/tigershell/check-home-network` through pkexec. One approval covers only the current Watch pipe, the same active NetworkManager connection and one private IPv4 subnet of 4 to 256 addresses. The helper accepts no command arguments. After `ready`, each request supplies the same connection identity. The helper checks that identity again, returns address pairs followed by `done`, and refuses faster than ten-minute repeats. It stops on changed scope, a closed pipe or 15 minutes idle. Watch never retains permission for a later connection.

## Loadout: one TOML file

```toml
tiger_shell = 1
[look]
theme = "monsoon"
wallpaper = "mine"
[dock]
apps = ["files", "browser", "terminal", "toolbox", "wireshark", "burpsuite", "watch", "ingle", "slate", "vault", "phone"]
[keys]
launcher = "Meta+Space"
[controls]
"sound.mic" = "off"
[arrivals]
rules = [{when = "a photo or PDF", lands = "phone", do = "keep a copy on the stick"}]
[learned]
"web-apps/see-what-a-page-sends" = 2
```

Only these tables. Unknown keys are refused with their name. It never holds a password, a key or a command.

`tiger_shell = 1` is required. Tables and their fields are optional. The dock list uses the eleven IDs above. `keys` accepts `launcher`, `clips`, `cheats`, `control`, `phone` and `capture`. Use a single free Meta or Ctrl+Alt shortcut, Print, or `off`. `controls` takes quoted registry values for `wifi`, `bluetooth`, `sound.mic`, `sound.mute`, `sound.volume`, `screen.brightness`, `screen.night`, `notifications.quiet` and `xray`. `learned` keys must name installed steps. Counts are whole numbers; zero removes that step's progress.

`loadout.read_rules()` and `write_rules()` share `arrival-rules.json` in the configuration folder with Arrivals. `when` is `a photo or PDF`, `a photo`, `a PDF`, `a screenshot` or `a file`. `lands` is `phone` or `stick`. `do` is `ask me`, `do nothing` or `keep a copy on the stick` (or `phone` for the other direction). `enabled` is optional and defaults to true. The list replaces the old rules. The first enabled match wins, up to ten rules.

The show, save and check replies also include `rows`. Each has `label` and `after`, with `before` for a preview. An unavailable brightness control is marked `skipped` and omitted from the changes. The check still validates the complete file. A local picture id may be stored in the private undo record only.

`Act("loadout", "check", {file})` returns `text`, `changes` and a one-use `review` valid for five minutes. `use` takes `{file, review}` after confirmation, checks the file and affected settings again, then records a single `what: "loadout"` history row. `desk undo` handles it; `Act("loadout", "undo", {})` refuses to undo an unrelated change. `show` returns TOML in `text`. `save` creates a new private file. Loadouts are at most 64 KiB. Appearance uses `qml6-module-qtquick-dialogs`.

## Website data

| File | Read by | Written by |
|---|---|---|
| `docs/data/roadmap.json` | Roadmap page, chips | `handover/state.py` only |
| `docs/data/android.json` | Roadmap page, chips | The phone agent, through `state.py --track phone` |
| `docs/data/tools.json` | Toolbox page, Toolbox app, launcher | M5-01, by hand |
| `docs/data/tool-examples.json` | Reviewed examples for the same three readers | M5-02, by hand |
| `docs/data/manual.json` | Manual page, search | Whoever writes a page. Set `written: true` |
| `docs/data/release.json` | Download page, main buttons | M8-07 |
| `docs/data/android-release.json` | Download page | The phone agent, A5-04 |

A chip on a page: `<span data-feature="xray"></span>`. Feature words: `xray toolbox watch shortcut reports ingle phone connections arrivals look loadouts`.

## Tools: `docs/data/tools.json`

`{id, name, jobs[], does, level 0-3, first, start, instead: [{id, why}], home, plain}`. `id` is the Kali package. `does` is one plain sentence. `first` is the first command worth running, with placeholders from `fill`. `start` names the one job where this is the tool to begin with. `plain: false` means the sentence is still Kali's own and needs rewriting. Each job has exactly one `start`.

**Toolbox search order, on the website and on the desk.** Filter to the selected job first. Lowercase the query and split on whitespace. Every word must occur somewhere in the name, the description or any of the tool’s job titles or questions. Score each word once: two points for a name starting with that word, one for another match in the name, zero otherwise. Sort by total points descending, then the selected job’s starting tool, then levels 1, 2, 3, then supporting tools. Break ties by lowercase name in character order. An empty query gives everyone zero points.

`tool-examples.json` maps package id to `[reviewed template, explanation of the program, limitation, optional token explanations]`. A token explanation in this entry takes precedence over a shared meaning. Only reviewed examples reach the terminal (94 of 94 templates). Only an exact match with the entry’s `first` gets a command. 47 entries use ordinary utilities and allow installation previews. The other 47 carry a `review` with a topic and input kind. They run `desk review TOPIC --example` in Tiger Shell without installing the package. Substitute one local PATH for `--example` to review your own file or project. The optional `--json` returns topic, example, summary, lines, limit and input. Counts group unknown CSV values together and omit other columns. `State("tools")` returns `jobs` with counts, `tools` with `first` (filled or empty), `parts`, `limit`, `difficulty`, `instead`, `installed` (true, false or null if unknown) and `install`, and a list of `featured` ids. `Act("tools", "show", {"name": ...})` and `desk tool NAME` accept the package or displayed name. `Open("tool:ID", "learn")` sends `ShowWindow("toolbox:ID")` to open that tool’s question. Ordinary `ShowWindow("toolbox")` toggles the window.

## Shared parts: `desk/ui/kit/`

`Kit.Theme.grow(size, ceiling)` rounds the text-scaled size once, capped at the optional ceiling. `Kit.Theme.hold(size, ceiling)` keeps logical pixels fixed, with the same optional cap. Plasma's `Desk` exposes both through the same `Sizing.js`. At 150% the title stops at 28, the standard icon at 20, the bar at 38 and popups at 502. Keep 64 pixels free across the screen for window margins. `Kit.SideMenu` hosts a live sidebar below `menuThreshold` (1240 at 150%). In a short window, the body of a `Question` scrolls above the answers.

Every window builds from these, so the same thing looks and behaves the same everywhere (sheet R19, R22, R27). `tests/states/Parts.qml` shows each one as its picture draws it.

- `Choice {model, value; onPicked(id)}`: a drop-down list. `model` is a list of words or of `{id, title, text, why}`: `text` is said at the right, `why` greys the choice and says why beside it. From 9 choices a field on top filters, and 8 rows show before it scrolls. `emptyText` is the one grey line when there is nothing to choose. `currentIndex` and `currentText` work as in `ComboBox`
- `Question {title, text, facts, actions: [{id, title, kind}], field; onAnswered(id, value)}`: `kind` is `main`, `stop` or empty. The first action is the cautious one and takes Escape; `main` takes Enter. At most three actions. `value` is what was typed in `field`, the caption of a field that must say `match` before `main` works. Also `glyph`, `tone` (`stop` or `warn`), `factsTitle` (the link that opens `facts`, closed at first) and `rows: [{glyph, title, text}]`. An action with `verb` waits in place, saying it; then call `finish()`, or `fail({title, text, actions})` to say what went wrong in the same window. An action with `apart` stands alone on the left
- `ask(spec, done)` on `Window` and `Panel` shows one `Question` over the middle of that window, the window covered with 62% `surface.window`; `spec` holds the properties above, `done(id, value, question)` hears the answer. Asking again brings the first question forward. `asking` in `main.qml` (`kit/QuestionWindow.qml`) asks with nothing of ours in front
- `Theme.serviceDown` is true while nothing owns the desk's bus name, or a reply says `down: true` (`TIGER_STATES` can). Every `Window` and `Panel` then shows `Down.qml` over everything, and calls its `refresh()` when the service is back. `desk.restart()` runs `systemctl --user start app-io.github.tanzir71.tigershell.service`
- `Empty {glyph, failed, title, text, action, primary; onActed}` for nothing here, nothing matches, needs something first and did not work. `Wait {running, doing, usual, stoppable, blocker, fix, tiles}` is the clock for every wait; `Button {working, verb}` says its verb after 0.2 s
- `Tip {text, keys}` names a part on hover after 400 ms. `ScrollBar`, `Tick`, `Key` (writes Super for Meta and Enter for Return), `Row {offer, status, preview}`, `Button {kind: "icon"}`

## Refinement

Names fixed in advance for M10 to M12, so that items can be built in any order. When you build one, move its line up into the section it belongs to.

| Item | Name | Shape |
|---|---|---|
| All | `handover/refine/states.json` | `states`: `{id, item, title, sheet, note, status, said, by, at, compared, points, ours, picture, numbers, size, part}`. `checks`: `{id, item, from, title, want, have, where, prove, status, said, by, at}`. Status is `todo`, `built`, `seen` or `skip`. Only `state.py` and `compare.py` write it |
| M10-01 | `TIGER_STATES` | Path of a file in `tests/states/`. The QML bridge then answers from the file and never reaches the bus. Ignored unless `/.dockerenv` exists |
| M10-03 | `Act("clips", "put" \| "send", {id, phone})` | Put places one line in Terminal. Send needs the named phone id and checks pairing and Files access. The dock uses `plasma/menus/paired-phone.desktop` as a personal launcher while paired. |
| M10-04 | `desk xray file PATH`, `Act("xray", "file", {path})` | Sets `{file}` for the window in front, until it closes. `front.changed` includes `panel` for unnamed overlays. `State("xray")` adds `file` and `why` (`no-list`, `nothing-in-front`, empty) |
| M10-07 | `docs/data/tool-examples.json` | `{id: [template, what, limit, {token: words}]}`. The fourth part is optional and is read before `_WORDS` |
| M10-08 | `asks` in `docs/data/tools.json` | `[{say, job, tools: [id, ...]}]`, best tool first. Used by the Toolbox, the launcher and the website |
| M10-09 | `Put` with a half-typed line | `{ok: false, message, busy: true}`. The line is left alone |
| M10-10 | `~/.local/share/tigershell/tools.json` | `{id: {asked: date, used: number, last: date}}`. Known is `asked` and `used` of 2 or more. `Act("tools", "asked", {id})` |
| M10-12 | Recipe `needs` keys | Adds `network` (token of the marked connection), `device` (from Watch), `router`, `site` (a practice site, or one marked as yours). The service fills and checks all four. `undo` is required in every card |
| M10-12 | `Act("recipes", "markSite", {url, mine})` | Kept as `sites` beside the marked networks |
| M10-14 | Path steps | `why`: `{word: "what to say when it is missing"}`. `check` compares command lines by program, flags and values |
| M10-15 | Area `leave` | `State("leave")` gives `busy`: `[{id, title, text, glyph, progress?}]`, `temporary`, `mode` and, for a pending question, `pending`, `token` and optional `remaining` seconds. `Act("leave", "eject" \| "off" \| "logout" \| "sleep" \| "lock", {})`. Only the current question accepts `wait`, `show`, `stay` with its token or the same action with `{token, anyway: true}`. `desk ui toggle leave` opens the question. `power.logout`, `power.sleep` and `power.off` require the service. |
| M10-15 | Work in progress | KWin's `front.changed` can also report `modal` and `unresponsive`. Stick copies lock a private `backup-*` file in the desk runtime directory containing only a percentage. The Tiger KDE Connect share plugin exposes `tigerOutgoing() → int` on its device share interface for the number of outstanding file payloads. |
| M10-16 | Polkit ids | Under `io.github.tanzir71.tigershell`, `.practice` (DVWA), `.practice.juice-shop`, `.watch`, `.login` (Padma), `.login.monsoon`, `.login.jonaki`, `.login.neel`, `.stick` (setup), `.stick.copy`, `.stick.clone` and `.stick.restore`. The helper path and its fixed first argument choose the prompt. Watch takes no arguments. After approval the stick name and secret use the private pipe. |
| M11-01 | `desk ui toggle shortcut`, `Act("cheats", "press", {target, id})` | Presses the keys of a listed row in the window `target`. Refused with a sentence when that window is no longer in front |
| M11-02 | `~/.local/share/tigershell/shortcuts.json` | `{line: {place, opens, wait, press}, <app>: {enabled, keys: [{title, keys \| text \| open}]}}`. Only what the person changed |
| M11-03 | `State("cheats")` | `known` is true for any command with a tldr page, a line in `tools.json` or a manual page |
| M11-09 | Area `workspaces` | `State("workspaces")` gives `[{id, name, current, clips}]`. `Act("workspaces", "new" \| "name" \| "remove" \| "go", {id, name})` uses KWin IDs and names up to 24 characters. Loadout `[workspaces]` takes `names` in order, keeping extra desktops. |
| M11-09 | Clipboard search | `State("clips")` adds `offline` if Klipper is unavailable. `Act("clips", "search", {})` returns metadata across workspaces with `here` and `workspace`. Only this explicit search may pass `every: true` for clip actions. |
| M11-10 | Dock labels | `State("setup")` includes missing launcher IDs in `missing`, the last `failed` ID for ten seconds and `watchNotice`. `Act("setup", "failed", {name})` accepts one dock key. `desk app missing-KEY` offers the software manager for a missing launcher. `State("phone").sending` gives `files`, `remaining` and `percent` by file count, `{unknown: true}` for a lost link, or `{}` when idle. |
| M11-12 to M11-14 | Widgets | `clock`, `network`, `bluetooth`, `power`, beside `island`, `xray`, `stick`, `control` |
| M11-16 | Look-and-feel package | `io.github.tanzir71.tigershell.desktop` falls back to Breeze. In Plasma 6.7, shell/osd.cpp loads the compiled `org.kde.plasma.workspace.osd` module. The desk UI loads `contents/osd/Osd.qml` and listens for `osdProgress` and `osdText` on Plasma's `/org/kde/osdService`. KScreen loads its own OsdSelector and confirmation window. |
| M11-16 | Snap preview | `kwinrc` group `Outline`, key `QmlPath` names `kwin/outline/io.github.tanzir71.tigershell/outline.qml` |
| M11-16 | Window switcher | `io.github.tanzir71.tigershell.switcher` |
| M11-16 | Screen and phone shortcuts | Super + P opens KScreen (`org.kde.kscreen.desktop`, `ShowOSD`). Super + Shift + P opens Phone. Replaces the M4 binding. |
| M12-01 | Pair a phone | `State("phone").manual` is the local pairing guide. `Act("phone", "rename", {name})` changes KDE Connect's announced name. `bluetooth` enables its Bluetooth provider after the radio is on. `finish` takes `{id, permissions}` on Done, a boolean for each supported choice from `input`, `microphone`, `clipboard`, `files`, `notices`, `commands`. KDE Connect owns the request, verification code and trust. |
| M12-02 | Phone status | A paired device’s `lastSeen` in `State("phone")` is the most recent live report in this session (`time` in Unix seconds, `links`, `battery`, `charging`), or an empty object. Forget clears it. |
| M12-02 | Area `phonefiles` | `State("phonefiles")` gives `photos`, `files`, `messages`, `notices`, each with `items` and `why` when it can't |
| M12-02 | Changes | `Changed("phonefiles")` refreshes transfer rows. `Changed("phonecontent")` refreshes the open list of phone notices or conversations. |
| M12-02 | Folder counts | `Act("phonefiles", "count", {id, folder})` gives `count` of visible files and folders directly inside that one folder. |
| M12-02 | Open here | `Act("phonefiles", "open", {id, items})` takes one supported document or media item, saves a new copy in Downloads and opens the local copy. Photos open as read-only previews. |
| M12-02 | Read one tab | `Act("phonefiles", "browse", {id, tab, folder?, thread?})` returns one such list for a paired phone. Folder names are relative to its KDE Connect mount. File rows carry an id for Keep and a local URL for copy drags. Only small previews go in the grid. Threads use the phone's conversation ID as text. No message history is saved here. |
| M12-02 | Phone transfers | `Act("phonefiles", "keep", {id, items})` copies selected IDs into Downloads. `measure` and `send` take `{id, files}` (local paths). `transfers` takes `{id}`. `stop`, `retry` and `show` also take a `job`. `leave` clears finished rows. A queued send lasts this session only and checks that the paired phone and the selected files still match. |
| M12-11, M12-12 | Stick helper actions | `clone DEVICE` and `restore FILE`, beside those in `desk/polkit/stick-storage`. `desk stick copy DEVICE`, `desk stick restore FILE` |
| M12-17 | `signed` in `docs/data/android-release.json` | The download page shows a button only when `available` and `signed` are both true |
| M12-19 | `State("clips").shelf` | `[{id, name, size, from, workspace, there}]` for this workspace. Size in bytes, parent folder name only. `otherShelves` indicates files elsewhere. Paths stay in the service, never in history or state. |
| M12-19 | `Act("clips", "shelf", {action, …})` | Plasma panel only, while unlocked. `add` takes local file URLs in `urls`. `list` returns shelf metadata. `open`, `send` (with `phone` id), `remove` and `drag` take `ids`. Only a drag replies with temporary `urls` for the native copy gesture. `every: true` opts into all workspaces for listing and using files. |
| M12-20 | Registry entry `phone.link`, `desk phone link on \| off` | `State("phone")` adds `link`, `start` (with the desk) and `alone` (the only mouse and keyboard). `Act("phone", "link", {enabled, now})` returns `{ok: false, busy, message}` while a file moves and `{ok: false, alone, message}` before it locks someone out; `now: true` goes ahead. `Act("phone", "way", {name, enabled})` with `wifi` or `bluetooth`, `Act("phone", "start", {enabled})`. Kept in the configuration folder as `phone-link`, which `desk/phone-start` reads too |

## Optional phone features

For M13-07, `Act("phoneextras", "set", {id, name, enabled})` accepts `view` and `always` in addition to `folder`. Each defaults off and is scoped to the certificate pair. Always skips the Tiger question only. The XDG portal still controls a single monitor and pointer. Store its optional restore token privately with that choice. Only the UI may enable a feature or acknowledge the painted indicator with `Act("phoneextras", "visible", {id})`. `State("phoneextras").view` is empty or contains `id`, `name` and `since`. The UI or Plasma can end that session with `Act("phoneextras", "stop", {id})`. The share plugin accepts `tiger-view-<digits>.json`. The [Gemini Neon handoff](GEMINI-NEON-PHONE.md) specifies the request, picture and press formats.

For M13-06, `desk phone share FILE` calls `Act("phoneextras", "share", {path})` to copy one ordinary file into `~/Shared with phone`. The UI uses `Act("phoneextras", "set", {id, name, enabled})` and reads `State("phone").devices[].extras.folder`. The folder switch defaults off. The private configuration file `phone-extras.json` binds the choice to both device certificates. `State("phoneextras").sharing` controls the Dolphin action. The bounded share plugin accepts `tiger-folder-<digits>.json`. The [Gemini Neon handoff](GEMINI-NEON-PHONE.md) defines the version 1 payloads.
