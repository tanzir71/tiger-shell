# Holding ours against the picture

A part is finished when someone **looked at both, side by side**. Reading the code and believing it is right does not count. It is how the first round went wrong: the code was right, and the screen was not.

`state.py seen` refuses a picture that was not compared after it was last built.

## Five steps

1. **Read the numbers.** `python handover/compare.py --numbers R4.1` prints every size, corner, word and colour name of the picture. Build from these, not from guessing at pixels.
2. **Bring the state up** in the container, with the same theme, size and text. The first line of the numbers says which. How: the table below.
3. **Compare.** `python handover/compare.py R4.1 shot.png`. It finds the part in your screenshot, prints what is the wrong colour or size, and writes `build/look/R4.1.png`.
4. **Open `build/look/R4.1.png` and look.** Left the picture, middle ours, right the difference: black is the same, bright is not. Answer the seven questions.
5. **Fix what is ours, take it again.** When only allowed differences are left: `python handover/state.py seen R4.1 "..."`.

If you can't open pictures, you can't do step 4. Then leave the part at `built` and ship with `--not-compared "I can't see pictures"`. The next agent gets the list.

## The seven questions

Answer each one in your head, every time. Any "no" that isn't in "Allowed" below gets fixed.

1. **Nothing missing, nothing extra?** Count the rows, buttons and icons in both
2. **The same words?** Letter by letter, also the small grey ones. The script can't see this
3. **The same places?** Left edges line up, the same gaps, the same height of rows. Look for the bright edges in the difference
4. **The same colours, by name?** An accent where the picture has grey is the most common mistake
5. **The same letters?** Size, weight, and which words are in the mono font
6. **The same corners, and no outline?** Look at the four corners. Look for a 1 px line around fields, buttons and lists
7. **The same icon?** Not only the same size: the same drawing

## What to write

Say what is the same, what differs, and why that is allowed. One or two sentences.

- Good: `"Same rows, words and colours. Plasma's frame adds 1 px at the top, and the shadow is lighter without a graphics card."`
- Not good: `"Looks good"`, `"Matches"`, `"Implemented as designed"`

## Allowed differences

- **Software drawing.** The container has no graphics card: shadows can be lighter, and text edges a little different
- **Live values.** Times, percentages, file sizes, names of networks. Their place, length and style still count
- **Words that belong to other programs.** Plasma, Dolphin, Konsole, Firefox and Android write their own questions. The shape is ours, where the brief says so
- **Rows Plasma adds to a menu by itself**, where the brief says so
- **Small pictures of windows** in Alt Tab and the dock, which stay empty in the container
- **Up to 1 px** anywhere, and 2 px where Plasma rounds to its own grid

Everything else is a fix. If it can't be done, `skip` it and say what you tried. "Plasma can't" needs the file or the setting you looked at.

## How to take each kind of shot

| Pictures | What | How |
|---|---|---|
| R6 to R16, R19, R20, R24, R27, R28 | Our own windows | `STATE_SHOTS="R8"` with `tests/states/R8.json`, below |
| R1, R3, R4, R23 | Bar, dock and popups | `STATE_SHOTS="R4"` with steps in `tests/states/R4.sh`, below |
| R2, R22 | Menus | The same. A menu closes when something else takes the mouse, so grab without moving it |
| R5, R25 | Notices, Alt Tab, the pill | The same, with the key held down (`xdotool keydown alt key Tab`) while you grab |
| R18, R26 | Other programs | The same, with the program open in front: `tests/states/R26.sh`. `framed R26.7 "Close Document" 18 51 420 270` cuts the screen so that window sits where the picture has it. How to bring each question up is in M10-06 |
| R17.1 to R17.5 | Start menu, passphrase, starting | `tests/start-menu-shot.sh`, in QEMU |
| R17.6 to R17.15 | Signing in, lock screen | `tests/desk-shots.sh` takes both |
| R21 | The phone | An emulator, `adb exec-out screencap -p` |

The commands are in `tests/PARITY.md`. Most pictures are Monsoon at 100%: the others say so in the first line of their numbers. Screens at 1440 by 900 unless it says 1280 by 720.

## Every state on demand: `tests/states/`

One command takes every picture of a sheet, from the sheet's file in `tests/states/`. Build the image once:

```
docker build -t tiger-qa:apps --target apps tests/container
docker run --rm --network none --shm-size=1g -e STATE_SHOTS="R7" -e KWIN_WIDTH=1440 -e KWIN_HEIGHT=900 \
  -v "OUT:/out" -v "$PWD/desk:/src/desk:ro" -v "$PWD/docs:/src/docs:ro" -v "$PWD/tests:/src/tests:ro" \
  -v "$PWD/tests/session-qa.sh:/session.sh:ro" -v "$PWD/tests/desk-shots.sh:/panel.sh:ro" \
  tiger-qa:apps timeout 1500 bash /panel.sh
python handover/compare.py R7.3 OUT/R7.3.png
```

`OUT/R7.3.png` is the whole window with KWin's frame, cut from the screen KWin draws into, as the pictures are. `OUT/R7.json` lists shortened and faint words, and steps that found nothing to click. R7 takes about 6 minutes. `STATE_SHOTS="R22 R19"` takes several sheets. Add `-e STATE_ONLY="R22.9 R27.1"` to take only those pictures of our windows, without the whole-screen steps: a few minutes. `OUT/R22-desk.png` is the plain screen, to find where the dock tiles are.

**Our windows: `tests/states/R7.json`.** One entry per picture, and `shared`, which every entry starts from:

| Field | What |
|---|---|
| `window` | A window in `desk/ui/main.qml` (`toolbox`), or a QML file made for one sheet (`tests/states/Parts.qml` lays out R19's parts) |
| `size` | The frame, as the picture: KWin puts the window in the middle of the screen at that size |
| `theme`, `text` | Monsoon and 100 unless the numbers say otherwise. The real theme is set too, for KWin's frame |
| `reset` | Script in `main.qml` before the window opens, so it forgets the last picture |
| `open` | Script after it opens (for a QML file, its own properties: `page = 'keys'`) |
| `inside` | `{"LearningPath": "choose(2, true)"}`: script inside the first visible part of that QML type |
| `field`, `type` | Words put in the first field, inside the part `field` names if it names one |
| `then` | Script after typing |
| `click` | Words on buttons to press, in order. The press runs the window's own code |
| `wait` | Seconds before the picture, 1.5 |
| `answers` | What the window is told when it asks the service |

With `TIGER_STATES` set, the windows' bridge (`desk/tigershell/bus.py`) answers from the file and never reaches the bus. The key of an answer is the method and its words, and the longest that matches wins: `Act phone pair`, then `Act phone`, then `Act`. The value is:

- an object: the answer, as the service would give it
- `{"from": "desk", "change": {...}}`: the desk's own answer for `State` or `Act` of `tools` and `learn`, worked out from the stick's files, then changed. In a list of records a key names the record with that `id`, and `*` every record: `{"tools": {"*": {"installed": true}, "wfuzz": {"installed": false}}}`
- `null`: no answer ever comes, as a call that hangs. For waits
- no key: the answer a stopped service gives, and `states: R7.3 has no answer for ...` in the log
- an object with `"down": true`: the service has stopped, so every window shows the card of R19.9 until the next picture

**Fake only what the container can't have:** a phone, a signal, saved progress, what is installed, a stopped service. Words, lists and example lines come from the desk's own files. An answer that holds the picture's words hides exactly what the item has to build.

**The whole screen: `tests/states/R22.sh`.** Menus, notices and the bar. `desk-shots.sh` sources it with `grab R22.1` (the screen to `OUT/R22.1.png`), `click X Y [BUTTON]`, `key KEYS`, `away` (the pointer to the right edge) and `state R22.5`. The service runs with `TIGER_STATES=tests/states`, and `state R22.5` makes it answer as that entry of `R22.json` and send `Changed`, so Plasma widgets (`Desk.qml`) show it. What the file doesn't answer, the service does itself. Entries without `window` are only for these steps.

The item that takes a sheet writes its file. R7, R19 and R22 exist.

## When the script is unsure

- **"Not sure this is it".** It is the wrong state, size or theme, or it is very far off. If it is the right one, give the place: `--at X,Y`, the top left corner of the part in your screenshot. Very small parts (R25.7, R25.10) need this
- **Text at 150%** must be taken at 150%. Never scale a screenshot
- **Another theme.** Every picture is drawn in one theme. After it is right there, run it again with `--theme padma` and a Padma screenshot: it looks the colours up in `tokens.json`
- **The points agree, but it looks wrong.** You are right, the script isn't. It measures fills. It can't read

## An example

```
$ python handover/compare.py --numbers R4.1
== R4.1  A laptop with everything  [monsoon]
20,14 372x476 r14 surface.menu shadow @24,252
84,55.5 47x14 "Home 5G" 11/14 400 text.secondary
...
$ python handover/compare.py R4.1 out/1440-monsoon-control.png
R4.1  A laptop with everything
Found at 1058,42 in the screenshot. 24 of 31 colour points agree.
Does not match (positions are in the picture):
  colour  34,90 167x52 surface.raised: want #22262d, have #1b1f25
  size    the whole part: want 372 wide, have about 356
```

Then look at the picture. The script did not say that the second line reads "On" where the picture has "Home 5G", or that two tiles read "Unavailable". You have to see that. Both are question 2.

## Seeing all of it

`python handover/state.py look`, then open the address it prints. Every picture beside the last screenshot taken of it, with filters for what is left. The owner uses the same page.
