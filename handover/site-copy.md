# Landing page: words, pictures and layout

Picture of the finished page: `handover/design/site/landing.jpg` (1440 wide). Phone: `landing-phone.jpg`. Use these words as they are. `/` in a title is a line break on wide screens.

Every part starts with a small line: number, name, then its state chip, for example
`<p class="kicker"><span>01&ensp;X-ray</span> <span data-feature="xray"></span></p>`. The chip fills itself in.

Two layouts. **Wide**: picture across the full 1200, then three columns of text. **Side**: picture 776 wide, text column 380, gap 44. The side the picture sits on is given. Pictures are in `docs/assets/img/`, at 2000 and 1000 wide:
`<img src="assets/img/desk/1.1-desk.webp" srcset="assets/img/desk/1.1-desk@1000.webp 1000w, assets/img/desk/1.1-desk.webp 2000w" sizes="(max-width: 1280px) 92vw, 1200px" width="2000" height="1250" loading="lazy" alt="...">`. Write a real `alt` for each: say what the screen shows.

## Opening (dark)

- Title: A security desk / you carry in your pocket
- Lead: All of Kali's tools, on a desktop that explains itself. Plug a USB stick into any computer, do the work, and leave with everything saved or with no trace.
- Right card, title "Don't take our word for it", then `$ gpg --verify SHA256SUMS.sig` and `$ sha256sum -c SHA256SUMS`
- Buttons: **See the roadmap** (`data-release`, becomes Get the first build by itself), **Read the case file** (goes to `#xray`)
- Under the buttons: In development. Every part below says whether it is built yet.
- Picture: `desk/1.1-desk`, wide, not lazy

## Numbers (4 columns)

| 396 | 11.5 GB | 72,000+ | 1 file |
|---|---|---|---|
| tools in the offline Toolbox. Each catalogue entry counts once, even if it covers several jobs. | is the room they take, compressed. A 32 GB stick leaves space for your work. | packages from Kali still one search away. Nothing is taken from you. | holds your whole setup, readable by you, ready for the next stick. |

## 01 X-ray `id="xray"` feature `xray`, wide, page colour

- Title: Every menu shows the command behind it
- Lead: Graphical tools ask for trust and hide their work. This one shows it, in place, in the same menu you were already using. [Later](../docs/roadmap/index.html#L09)
- Picture: `desk/1.2-x-ray`
- The problem: Click a button in most security tools and you can't say what ran. That is no use in a report, and no way to learn.
- What it does: Turn on X-ray and every menu item shows its command, with one line on what it reads, changes or needs. Copy it, or send it to the terminal.
- Under the hood: Label, command and undo live in one list. The menu, the launcher and the recipes all read from it, so the command you see is the one that runs.

## 02 Toolbox `id="toolbox"` feature `toolbox`, white, three side rows

- Title: Every Kali tool is here, / and it teaches you to use them
- Lead: Search the offline catalogue. Ask in plain words, compare the tools that do the job, and learn one at a time.
- Row 1, picture left `desk/2.1-toolbox`
  - The problem: Kali sorts its tools by stage of attack. You need to know the craft before you can find the tool.
  - What it does: Say what you want to do. It shows which tools do it, how they differ, and which one to start with.
  - Small card with two bars: On the stick, compressed 11.5 GB (35%). The same tools on a hard drive 33 GB (100%)
  - Link: Find a tool now, to `toolbox/`
- Row 2, picture right `desk/2.7-learning-path`
  - The help fades as you learn: First the command is written for you. Then you fill the gaps. Then you write it, and it is checked before it runs.
  - Practise where it is safe: Practice sites come on the stick, broken on purpose and shut off from your network.
  - Nothing is locked: Levels only sort the list. If you already know the tool, go straight to the command.
- Row 3, picture left `desk/2.2-recipe`
  - Recipes explain before they run: Every flag in plain words. Every value you can change, marked. What it touches, how long it takes, and how to undo it. [Later](../docs/roadmap/index.html#L01)
  - Scope is checked first: A recipe only runs on networks and devices you have marked as yours. It prevents mistakes. It doesn't replace permission.
  - Under the hood: Recipes are text files you can read. Opening one never runs it. They are signed before they reach you. [Later](../docs/roadmap/index.html#L01)

## 03 Watch `id="watch"` feature `watch`, wide, page colour

- Title: It notices behaviour, then helps you decide [Later](../docs/roadmap/index.html#L02)
- Lead: Names can be faked. Habits are harder. Watch looks at how a device or a keyboard behaves, tells you what changed, and waits for your call. [Later](../docs/roadmap/index.html#L02)
- Picture: `desk/3.2-flag-to-decision`
- The problem: Alerts arrive without a reason, so people learn to close them. A blocked address with no context is how you cut off your own printer.
- What it does: Four steps show what changed, how certain it is, the context and your choices. [Later](../docs/roadmap/index.html#L02) It shows possible innocent explanations and what each action affects. [Later](../docs/roadmap/index.html#L02)
- Under the hood: Sensors run on the stick and send nothing out. Each rule starts by asking only. [Later](../docs/roadmap/index.html#L02) Every decision is logged with its reason and can be undone. [Later](../docs/roadmap/index.html#L02)

## 04 Shortcut `id="shortcut"` feature `shortcut`, white, side, picture right `desk/2.3-cheat-sheet`

- Title: Forgot the flag? It's already on screen
- Lead: Type a tool's name and its cheat-sheet rises from the bottom edge. No new tab, no search, no lost train of thought.
- The problem: Everyone forgets syntax. The usual fix is a browser tab, an advert, and a command copied from a stranger.
- What it does: Keys and commands for whatever is in front of you. Enter puts the line in the terminal and never presses run.
- Under the hood: Community cheat-sheets that work offline, then the manual already on your stick, so the text matches your version.

## 05 Slate, SayDraft, Capture `id="reports"` feature `reports`, page colour, two side rows

- Title: The report is half written before you start it
- Lead: Commands, results, screenshots and spoken notes land in one Markdown sheet as you work, with the time on each. [Later](../docs/roadmap/index.html#L06)
- Row 1, picture left `desk/2.4-slate-saydraft`
  - The problem: Good testers lose marks and clients on paperwork. Evidence sits in four apps and nobody wrote down when.
  - What it does: Run a block inside your notes. [Later](../docs/roadmap/index.html#L06) Hold a key and talk, or talk into your phone, in Bangla or English. Send it as a PDF when you are done.
  - Under the hood: Plain Markdown files on your stick. Speech is turned into text on the device, not in a cloud.
- Row 2, picture right `desk/4.2-capture`
  - Screenshots that keep secrets [Later](../docs/roadmap/index.html#L07): Addresses, hardware IDs and machine names are found and covered before you save. [Later](../docs/roadmap/index.html#L07) You check the result before it leaves.
  - Record the screen too: The same bar records video and reads text from images. It also shows the keys you press. [Later](../docs/roadmap/index.html#L07)
  - Solid blocks, never blur [Later](../docs/roadmap/index.html#L07): Blurred text can sometimes be recovered. Covered text can't.

## 06 Ingle `id="ingle"` feature `ingle`, white, side, picture left `desk/2.5-ingle`

- Title: Every client gets / a workspace of its own
- Lead: Chat, mail and any web app in one window, sorted by client. Each app keeps its own sign-in, so accounts never mix.
- The problem: Two clients, the same chat app, one browser. Sooner or later a message goes to the wrong one.
- What it does: Ctrl Alt 1 to 9 switches client. You can silence a workspace or clear an app’s sign-in data. Ingle goes quiet while you share your screen. [Later](../docs/roadmap/index.html#ingle) When the job ends, one button signs out and erases the workspace. [Later](../docs/roadmap/index.html#ingle)
- Under the hood: Open source, written in Rust. Sign-ins travel on the locked stick, so you stay signed in on the next computer. Take calls in the browser for now.

## 07 Phone `id="phone"` feature `phone`, dark, five phones in a row, then three columns

- Title: Your phone is the keyboard, the trackpad, / the microphone and, if needed, the screen
- Lead: Pair once, over Bluetooth or Wi-Fi. Swipe, speak or type phonetic Bangla on the keyboard you already like, and finished words appear on the desk.
- Pictures, 216 wide, 30 apart, corner 18: `phone/8.1-trackpad`, `8.2-type`, `8.4-arrivals`, `8.6-no-monitor`, `8.9-pinch-zoom`. On small screens the row scrolls sideways inside itself
- The problem: A plain Bluetooth keyboard sends key presses, not words. Swipe typing and Bangla never survive the trip.
- What it does: Trackpad gestures, finished text in any language, a microphone for SayDraft. No monitor? The phone shows the desk, and you pinch to zoom. [Later](../docs/roadmap/index.html#L03)
- Under the hood: One pairing sets up both links, and if one drops the other carries on. Wi-Fi is the faster, so files and the picture prefer it. Both are encrypted.

## 08 Connections `id="connections"` feature `connections`, page colour, side, picture right `desk/4.4-connections`

- Title: Plug in anywhere, and your / Wi-Fi and phone are back
- Lead: They return seconds after you unlock, even on a computer you have never used. Earbuds and mice need one press the first time they meet it.
- The problem: A live USB forgets. Every start means the same Wi-Fi password, the same pairing, the same five minutes.
- What it does: Networks and devices you approve come back by themselves. If Wi-Fi drops, your phone's hotspot takes over.
- Under the hood: Saved on the stick, behind your passphrase. A known name on a strange router asks first. Leave no trace saves nothing.

## 09 Arrivals `id="arrivals"` feature `arrivals`, white, side, picture left `desk/7.2-arrivals`

- Title: A file lands on one device, / and the other already knows
- Lead: A lease arrives on WhatsApp. Your desk offers to keep it on both, move it, open it or check it. It works the other way too.
- The problem: Files get emailed to yourself, then forgotten. Nobody is sure which copy is the real one.
- What it does: Each file shows where it lives. One tap copies, moves or backs it up, and one rule does it every time.
- Under the hood: Copies are compared by fingerprint before the original can be removed. Nothing passes through a server.

## 10 Look `id="look"` feature `look`, page colour, four pictures 2 by 2 (588 wide, 24 apart), then three columns

- Title: One switch repaints everything
- Lead: Bar, windows, terminal, notes, lock screen and start menu change together. Your wallpaper is woven from your own stick's number.
- Captions: `1.1-desk` Monsoon. Rain on a tin roof. `5.2-desk-padma` Padma. The river at first light. `5.3-desk-jonaki` Jonaki. Fireflies over a dark river. `5.4-desk-neel` Neel. Bengal indigo.
- The problem: Making Linux beautiful usually means a weekend of config files, and an update that undoes it.
- What it does: Pick a theme and the whole desk changes at once. Prefer tiles to floating windows? One key arranges everything.
- Under the hood: A theme is one file of colours and some pictures. It can't run code, so you can take one from a stranger.

## 11 Loadouts `id="loadouts"` feature `loadouts`, white, side, picture left `desk/6.1-start`

- Title: Lose the stick, keep the desk
- Lead: Your theme, tools, keys and rules live in one file you can read. Put it on a new stick and you are back where you were.
- Dark card with the file, in mono:
  ```
  # My desk
  theme   Monsoon
  tools   all
  dock    files browser terminal
          toolbox wireshark burp
          watch ingle slate vault phone
  phone   trackpad on
  ```
- Three ways to start: My desk saves your work behind a passphrase. Leave no trace forgets it all. Touch nothing never opens the computer's own drives.
- Under the hood: A loadout can only pick from known settings. It shows every change first, and it never holds a password.

## How it's built, page colour

- Title: Built on Kali, not instead of it
- Lead: We didn't fork an operating system. Updates, drivers and tools still come from the people who make them.
- Four stacked bars, 8 apart, corner 10: name, what it holds, who keeps it

| Bar | Fill | Text | Right |
|---|---|---|---|
| Your loadout | `--accent`, light text | Theme, keys, watch rules, what you have learned | yours |
| Tiger Shell | `#152430`, light text | Bar, launcher, X-ray, recipes, Watch, phone link | ours to maintain |
| KDE Plasma 6.7 | `#d3d9de` | Windows, panels, settings, screen sharing | kept as it is |
| Kali Linux | `#dde5e8` | Tools, kernel, drivers, security updates | kept as it is |

## Side by side, white

- Title: What changes on the same stick
- Lead: Kali is the right base. These are the parts it leaves to you.
- A real `<table>`, rows filled, no lines

| | Kali live stick today | Tiger Shell |
|---|---|---|
| Saving your work | Choose the saving entry at every start | On once you set it up, and always shown in the bar |
| What a button runs | Look it up | X-ray shows it |
| Learning a tool | The manual page | A card with every flag explained |
| Undoing a setting | Up to you | Kept in History, one command |
| Typing from a phone | Add KDE Connect yourself | Trackpad, swipe typing and Bangla, built in |
| Tools on the stick | The standard set, more by download | All of them, from the start |

## Due diligence, page colour, 6 questions, 3 by 2

- Title: Questions your security team will ask
- Lead: Good. Here are straight answers.
- Who signs it? Every release has a fingerprint and a signature. Anything unsigned says so.
- What does it send home? Nothing. No account, no analytics. The phone link stays between your two devices.
- What if the stick is lost? Saved work, networks and pairings are locked with your passphrase. Without it, the finder has a USB stick.
- Can another phone take over? Only one you paired, with matching codes on both screens. Unknown phones are refused.
- Can I remove it? Yes. One command puts the stock Kali desktop back.
- Am I allowed to use these tools? On systems you own, or have written permission to test. The manual says where the line is.

## Closing, wallpaper `kalo.jpg` (make a 2000 wide WebP of it), dark, centred

- The tiger, 48
- Title: Your desk fits on a stick
- Lead: Try it on the computer you have. Pull the stick out and nothing is left behind on it.
- Buttons: See the roadmap (`data-release`), Read the source
