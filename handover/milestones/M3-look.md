# M3 The look

Pictures: `1.1-desk`, `5.1-look`, `5.2` to `5.4`, `6.2-lock`. Colours and sizes: `desk/themes/tokens.json` and the measurements in `03-DESIGN.md`. Themes are data. No theme file runs code.

### M3-01 Four themes from one colour file
Files: `desk/themes/build.py`, output in `desk/themes/out/<id>/` (committed, so nobody has to run it). From `tokens.json`, for each theme:

| Makes | Notes |
|---|---|
| `TigerMonsoon.colors` | KDE colour scheme. Sections: `ColorEffects:Disabled`, `ColorEffects:Inactive`, `Colors:Button`, `:Complementary`, `:Header`, `:Header][Inactive`, `:Selection`, `:Tooltip`, `:View`, `:Window`, then `General`, `KDE`, `WM`. Each colour section needs BackgroundNormal, BackgroundAlternate, DecorationFocus, DecorationHover, and Foreground Normal, Inactive, Active, Link, Visited, Negative, Neutral, Positive. Values are `r,g,b` |
| Plasma style | Folder with `metadata.json`, `colors` (the same sections), `plasmarc` with `[ContrastEffect] enabled=false` and no blur, and flat SVG backgrounds for `widgets/panel-background`, `widgets/background`, `dialogs/background`, `widgets/tooltip`: one solid shape, our corners, no border element |
| `TigerMonsoon.colorscheme`, `.profile` | Konsole. Command, flag and value colours become Color4, Color5, Color2. `Blur=false`, `Opacity=1`. Font Geist Mono 11 |
| `gtk.css` | For GTK 3 and 4 apps, only named colours |
| `slate.css` | The colours under the names Slate uses. Read its `packages/` for them |
| `theme.json` | The flattened colours, for our own windows |

Colours with transparency are flattened over `surface.window` wherever the target can't do alpha. Every text colour on its usual background must reach 4.5 to 1. Print the pairs that don't, and adjust the theme file, not the script.

### M3-02 Top bar and dock
Files: `desk/plasma/layout/org.kde.plasma.desktop-layout.js`, `desk/plasma/plasmoids/stick/`, defaults in `desk/plasma/config/`.

Top panel: location top, height 34, `lengthMode` fill, not floating, opacity opaque. In order: the tiger (our `stick` widget: opens a short menu with About this stick, Settings, Lock, Sleep, Save and eject), `org.kde.plasma.appmenu`, spacer, a place for the island (M4-05), spacer, a place for X-ray (M4-04), `org.kde.plasma.systemtray` showing network, Bluetooth, battery only, a place for control centre (M4-03), `org.kde.plasma.digitalclock` as `Sat 19 Dec  17:46`.

Bottom panel: floating, `lengthMode` fit, alignment center, height 58 (see "Dock size" in `01-DECISIONS.md`), `hiding` dodgewindows, `org.kde.plasma.icontasks` with the launchers in the order in `01-DECISIONS.md`, no labels, no grouping popups with pictures. Watch, Toolbox, Phone and Vault get `.desktop` files in `desk/apps/`. An app not built yet opens a small window that says what it will do and links to the roadmap.

Defaults, written with `kwriteconfig6` by the installer, for new users in `/etc/skel/.config/`: `kdeglobals [KDE] AnimationDurationFactor=0`, `kwinrc [Plugins] blurEnabled=false contrastEnabled=false wobblywindowsEnabled=false`, fonts Geist 10 and Geist Mono 10, single click selects and double click opens. `GTK_MODULES` gets `appmenu-gtk-module` so GTK menus reach the bar.

Manual page: `bar-and-dock`.

### M3-03 Window buttons and corners
Files: `desk/plasma/aurorae/TigerMonsoon/` and three more, built by `themes/build.py`. Needs `kwin-style-aurorae`. `decoration.svg` (flat `surface.sidebar` title bar, corner 12 at the top), `minimize.svg`, `maximize.svg`, `restore.svg`, `close.svg` with plain, hover and pressed states, and the `rc` file: title left, buttons right in the order minimise, maximise, close, title height 36, buttons 28 by 24. Close goes to `state.stop` on hover. No outline on inactive windows, only the shadow.

### M3-04 App icons
Files: `desk/icons/TigerShell/` as an icon theme that inherits `breeze-dark` (and `TigerShell-Light` for Padma). Tiles are ready at 256 in `desk/icons/*.png`: make 16 to 256 with Pillow in `desk/icons/build.py`. At 22 and below use the plain glyph from `desk/icons/ui/` instead of the tile. Map the names apps really ask for: `system-file-manager`, `firefox-esr`, `utilities-terminal`, `org.wireshark.Wireshark` and `wireshark`, `kali-burpsuite` and `burpsuite`, `keepassxc`, and ours. Check each in the app's `.desktop` file inside its Kali package.

### M3-05 Login, lock and start-up screens
Files: `desk/sddm/tiger-shell/`, `desk/plymouth/tiger-shell/`. Pictures: `6.2-lock`.

SDDM theme in QML, for Qt 6, starting from nothing: wallpaper, clock, name, one field, session and keyboard layout choices in a corner. It must work with the keyboard alone and show the caps lock state. Reads its colours from `theme.conf`, which `desk theme` rewrites. Plymouth: the tiger still in the centre on the dark colour, and a passphrase field. No spinner. The lock screen stays Plasma's own, with our wallpaper and colours. Session: `plasma.desktop` from the Wayland folder, set in `/etc/sddm.conf.d/tiger-shell.conf`.

### M3-06 A wallpaper from your own stick
Files: `desk/wallpapers/weave.c` (start from the working `delta.c` beside it), `desk/tigershell/wallpaper.py`, `desk/wallpapers/recipes.json` (the settings that made each of the eight pictures: take them from the table below).

Finds the stick's serial with pyudev from the device under `/run/live/medium`. Off a stick, uses `/etc/machine-id`. A hash of it picks the seed and turns the angle, warp and scale a little. Colours always come from the theme. Renders once at the screen's size, at low priority, and keeps it. `cc -O3 -ffast-math -fopenmp` at package time.

| Picture | seed rot fx fy warp scale bump | colours, then highlight | spec gloss fireflies vignette rim |
|---|---|---|---|
| monsoon | 5 -0.5 0.5 1.15 1.9 0.62 0.62 | 0A1119 18283A 44627C A3BDD0 DDEBF6 | 0.50 3.0 0 0.30 0.10 |
| padma | 8 0.35 0.5 1.2 2.0 0.62 0.60 | 9FBBC8 C6D8DE E3ECEC F6F8F7 FFFFFF | 0.30 2.6 0 0.03 0.30 |
| jonaki | 88 -0.35 0.42 1.1 1.8 0.52 0.62 | 040807 0A1815 143229 2B5A49 A9E0C4 | 0.22 3.0 30 0.40 0.10 |
| neel | 27 0.55 0.45 1.1 2.0 0.60 0.66 | 080C33 16237F 3655E3 9BB2FF E9EEFF | 0.42 3.0 0 0.22 0.14 |
| kash | 40 0.2 0.5 1.2 2.0 0.60 0.60 | 5C6A74 96A3AA C9D0D1 EDEFEC FFFFFF | 0.30 2.8 0 0.08 0.2 |
| shimul | 19 -0.6 0.5 1.1 2.0 0.60 0.66 | 1C0B18 47193A 9A3F63 E2A0AC FBE6E8 | 0.40 3.0 0 0.28 0.12 |
| sundar | 31 0.4 0.45 1.15 2.0 0.60 0.62 | 08130F 173A2E 4B7F62 B3CDB2 EAF4E6 | 0.36 3.0 0 0.25 0.1 |
| kalo | 22 -0.4 0.5 1.1 2.0 0.60 0.66 | 060607 111214 26282C 5A5E66 DADDE4 | 0.34 3.2 0 0.30 0.08 |

### M3-07 One switch repaints everything
Files: `desk/tigershell/theme.py`, `desk/tigershell/areas/look.py`, and the window `desk/ui/Look.qml` once M4-01 exists. Picture: `5.1-look`.

`desk theme padma` does, in order: `plasma-apply-colorscheme`, `plasma-apply-desktoptheme`, the window buttons and icon theme with `kwriteconfig6`, then `qdbus6 org.kde.KWin /KWin reconfigure`, Konsole's default profile for new windows and `konsoleprofile colors=TigerPadma` for open ones, GTK css, Slate, the login theme (admin, so only when asked), then `plasma-apply-wallpaperimage`. Each step may fail alone: the rest go on, and the answer names what didn't change. Reads `theme.json` from any folder in `~/.local/share/tigershell/themes/`, and refuses one with files other than JSON and pictures.

The window is small: four theme tiles, the wallpaper choices with "From this stick" first, text size. Ship this item without the window if M4-01 isn't built, and add the window there.

Manual page: `themes`.
