# Tiger Shell: instructions for coding agents

Tiger Shell is a desktop for Kali Linux that runs from a USB stick and explains itself. KDE Plasma underneath, our own bar, dock, launcher, learning tools and phone link on top. You are one of several agents who will build it, one after another. **You have no memory of the last session, and the next agent will have none of yours. The repository is the memory.**

Asked to work on the Android app? Stop here and read `handover/android/START.md` instead.

## Start every session like this

```
git pull --rebase --autostash origin main
python handover/state.py next
```

(`python3` or `py -3` if `python` is missing. No packages to install.) It prints one item, the file and line of its brief, and the last note left by whoever was here before. Read that brief, then the parts of `handover/02-CONTRACTS.md` it names. If it shows something on screen, open the picture it names. That is enough to start. Don't read the whole handover.

**The build is done (M0 to M9). You are refining it: M10, M11, M12.** Read "Refining" below before your first item. What was planned and what was really built is in `handover/refine/AUDIT.md`.

No repository yet? Then `next` says M0-01. Do that first.

## The loop

1. `python handover/state.py start M3-02 --by codex` (use your own name: codex, claude, gemini)
2. Build the item.
3. Pass the gate, below.
4. `python handover/state.py ship M3-02 "Top bar and dock, on every theme"`

`ship` marks the item built, updates the roadmap file that the website reads, commits everything and pushes to `main`. The website changes a minute later. Write the sentence for visitors: they read it under "Latest pushes".

5. Go back to `next`. Keep going until you are told to stop or run out of room.

## Refining: M10 and later

Each item is a list of small parts, in `handover/refine/states.json`: pictures (`R4.1`) and features (`F5`). `next` prints which are left, so you can stop after any of them, and someone else goes on from there.

1. `python handover/compare.py --numbers R4.1` gives sizes, words and colours as text. Build from that and the picture. (This script needs Pillow: `python -m pip install pillow`)
2. After every few parts: `python handover/state.py built R4.1 R4.2`. It commits and pushes
3. **Run the desk, take its picture, and hold it against ours:** `python handover/compare.py R4.1 shot.png`, then open `build/look/R4.1.png` and look. `handover/refine/COMPARE.md` has the seven questions, what may differ, and how to take each kind of shot
4. `python handover/state.py seen R4.1 "what is the same, what differs, why that is allowed"`
5. A feature is `seen` when its `prove` line was run. Say what came out

`ship` refuses while a part is neither `seen` nor skipped. Can't run Docker, or can't open pictures? Build anyway, then `ship M11-11 "..." --not-compared "No Docker on this computer"`. Whoever can, gets the list from `next`, and does those before new work. Found something wrong in a finished part? `reopen R4.1 "what"` puts its item back in the queue.

**Taking over from someone:** `next` shows unsaved files first. Read them with `git diff`: they belong to the item it prints. `python handover/state.py states M11-11` shows how far each part is, with the last sentence said about it. `handover/refine/PROGRESS.md` is the same on one page.

**Don't swap a feature for a smaller one.** That happened, and it is why M10 exists. If a brief asks for nmap and you place `ip route`, the item is not built. Can't do what it says? `skip` the part, or `block` the item, with the reason.

**Running low, or stopping halfway?** `python handover/state.py save M3-02 "Bar done. Dock list written, not placed yet. Next: desk/plasma/layout.js line 40"`. Say where the next agent should put their hands. Do this early. An unsaved session is lost work.

**Stuck after three honest attempts?** `python handover/state.py block M3-02 "Why, and what would unblock it"`, then take the next item.

## Rules

1. **Look at what you built.** Until M9 the rule was to build now and test later. That has ended. From M10 on, run the desk in the container and compare, as above. Still no test plans and no new test frameworks: the harness from M10-01 is enough.
2. **Build only what is in the roadmap file.** Everything in `handover/LATER.md` is off limits, even when it looks easy. Asked to build an optional idea? Read `handover/optional/MENU.md` and ask the owner which one. If an item needs a later idea, leave the place for it and move on.
3. **Commit straight to `main`.** No branches, no pull requests, no force push, no rewriting history. One item, one `ship`.
4. **Decisions are made.** `handover/01-DECISIONS.md` lists them. Don't reopen them. If one turns out to be impossible, `block` the item and say why.
5. **Names are fixed.** Commands, services, files and data shapes are in `handover/02-CONTRACTS.md`. Need a new public name? Add it there in the same push.
6. **Not your folders:** `android/`, `handover/android/`, `docs/data/android.json`, `docs/data/android-release.json`, `.github/workflows/android*.yml`. Another agent is working there at the same time.
7. **This repository is public.** No keys, tokens, passwords, personal paths, computer names or private project names. No file over 5 MB. Never commit an image of the system or a built package.
8. **Never run a security tool against anything real.** In the test container, against the practice sites or a second container on the same private network, is fine, and M10-12 and M10-14 need it. **This rule is about you, not about the desk.** The person gets the real tools, with their real commands, explained. Never leave one out because it sounds dangerous.
9. **When you ship an item that a manual page belongs to** (`docs/data/manual.json` says which), write that page in the same push.

## The gate

An item is ready to ship when all that apply are true:

- The files it names exist, and nothing is left as a stub or a TODO
- Python: `python -m compileall -q desk` is clean, and `tools` too once it exists
- JSON, YAML and TOML files load
- Shell scripts: `bash -n file.sh` is clean
- QML: if `qmllint` is on this computer, no syntax errors. If not, read it once more yourself
- Website: the page opens from `python handover/site.py serve`, with no errors in the console, and looks like the picture
- `python handover/state.py check` says state and briefs agree
- From M10 on: every part is `seen` or skipped, or you said why it could not be compared

Most of this can be written on Windows or a Mac. Only M8 needs Linux to finish, and it uses a container.

## How it should look and read

Full rules in `handover/03-DESIGN.md`. The ones people break:

- No outlines around containers. Separate with fill and space
- Thin corners: 6 for controls, 10 for menus, 12 for windows, 14 for popups, notices and questions
- Almost no movement, no blur, no gradients behind text, no italics
- Compact controls with room around them. More content is not the goal
- Plain words. "Who is on this network", not "Host discovery". Short sentences. No hype. Never say "simply" or "just"
- A control says what it does. After pressing Save, the message says Saved

## Map

| Where | What |
|---|---|
| `docs/` | The website, served by GitHub Pages as it is. No build step |
| `docs/data/` | Roadmap, tool list, manual list, release. Data the site and the desk share |
| `desk/` | Everything that runs on the stick: `registry/`, `tigershell/` (Python), `plasma/`, `ui/`, `themes/`, `icons/`, `wallpapers/` |
| `tools/` | Scripts that fetch and package SayDraft, Slate, Ingle and KDE Connect at fixed versions |
| `image/` | The recipe for the USB image |
| `android/` | The phone app. Not yours |
| `handover/` | Decisions, contracts, design, briefs, `state.py`, `site.py` |
| `handover/refine/` | The audit, the parts and how far each is, how to compare, and a page that shows every picture beside ours |
| `handover/design/refine/` | 543 pictures on 29 sheets, with their exact numbers (`R4-*.txt`) and the same as a web page (`R4-*.html`) |
