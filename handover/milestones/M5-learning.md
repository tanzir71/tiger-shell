# M5 Learning

Who this is for: someone who has never used Kali, and wants to become good at it. Say what a thing is for before its name. Never make the person feel slow.

### M5-01 Plain words for every tool
File: `docs/data/tools.json`. 396 tools, 62 done. Write the other 334, about 60 at a time, and `save` after each batch: this item is expected to take several sessions.

For each: `does` (one sentence, under 15 words, what a person gets from it), `level`, `first` (only if you are certain the command exists and only looks or opens the tool), `instead` (one or two, with the real difference). Set `plain: true`. Libraries and parts of other tools (`libfindrtp`, `python3-capstone`, `apache2`, `nasm`) get level 0 and a sentence that says they help other tools. Not sure what a package does? Read its home page. Never guess a flag.

Good: "Tests whether a login page accepts common passwords." Bad: "Parallelised network login cracker."

### M5-02 The Toolbox app
Files: `desk/ui/Toolbox.qml`, `desk/tigershell/areas/tools.py`. Pictures: `2.1-toolbox`, `2.6-find-a-tool`. The same data and the same search order as the website's page (M1-06), so move that order into one written rule in the contracts.

Left: Learn, Find a tool, then jobs with counts. Find a tool takes plain words and answers with a title that says it: "Five tools do this. Start with ffuf." Each row: name, what is good about it, what isn't. Right: what it does, the first command in colour, each part explained, **Learn it**, **Put in Terminal**, and what to try after this. A tool missing from the stick says so and offers the install line.

Manual page: `find-a-tool`.

### M5-03 Cheat-sheet that follows the terminal
Files: `desk/ui/Cheats.qml`, `desk/tigershell/areas/cheats.py`, `desk/registry/keys/<app>.yaml`. Picture: `2.3-cheat-sheet`. This is Shortcut, rebuilt for Linux.

A 72 by 3 line sits at the bottom centre. Point at it, or press Meta+/, and the sheet rises for the app in front. In a terminal it follows the first word being typed.

- Keys: our own lists for `konsole`, `firefox`, `wireshark`, `burpsuite`, `dolphin`, `kate`, `slate`, `ingle`, `desk`. 12 to 24 each, the useful ones first. Start from the matching apps in `src-tauri/data/seed-shortcuts.json` of `tanzir71/shortcut`
- Commands: tldr pages. `tealdeer` reads them from its cache folder. Fetch a fixed release of the pages at package time into `/usr/share/tigershell/tldr/`, so it works offline from the first minute. Credit line: "From tldr-pages, CC BY 4.0"
- My own: lines the person adds, in `~/.local/share/tigershell/mine.yaml`
- Full manual: `man TOOL` in a new tab

Arrows move, Enter puts the line in the terminal, and the footer always says it never runs by itself.

Manual page: `cheat-sheet`.

### M5-04 Recipe cards
Files: `desk/registry/recipes/*.yaml`, `desk/tigershell/recipes.py`, a page in `Toolbox.qml`. Picture: `2.2-recipe`, without Run. Shape in the contracts.

Write 24 cards. On my network: map my network, see what a device offers, watch my own traffic, who is using my Wi-Fi, is my router's page safe, check my Wi-Fi password. Files and evidence: is this download genuine, copy a drive exactly, bring back deleted files, what does this photo say about me, strip hidden details, what is inside this file. This computer: put Wi-Fi back to normal, make room on the stick, is anyone hidden in here, what starts by itself, what is listening, who is this computer talking to. Websites: what is this site built with, is its encryption current, find pages it doesn't link to. Practice: start a practice site, test a form there, stop it.

Cards with `mine_only` appear only when the person has marked the current network as theirs. Marking is one switch, with one sentence: "I own this network, or have written permission to test it."

Manual page: `recipe-cards`.

### M5-05 The first learning path
Files: `desk/registry/paths/web-apps.yaml`, `desk/tigershell/learn.py`, a page in `Toolbox.qml`. Picture: `2.7-learning-path`.

Eight steps, each on the practice site at `http://127.0.0.1:42001`: see what a page really sends (browser), name the technology behind a site (WhatWeb), find pages it doesn't link to (ffuf), stop a request and change it (Burp Suite), test a form for database leaks (sqlmap), check for known problems (Nuclei), write a check nobody has written (Nuclei), explain it so someone fixes it (Slate). For each, all three amounts of help: Guided, With gaps, On your own.

On your own: the person writes the line in our field, not the terminal. We compare words with `check`, in any order, and say what is missing in one sentence: "You left out where the words go. Add FUZZ to the address." Twice without help and the step counts as known. Nothing is locked: any step can be opened first.

Manual page: `web-apps-path`.

### M5-06 Practice sites on the stick
Files: `desk/tigershell/areas/practice.py`, the two controls that exist already. `dvwa` and `juice-shop` from Kali, part of `kali-linux-labs`. Start one from the Toolbox or the path, wait until it answers, open it. Before starting, check the service only listens on this computer: read `ss -ltnp` for its port, and stop it if the address is anything but 127.0.0.1 or ::1. Both stop when the desk does. Show the ready-made sign-in (`admin`, `password` for DVWA).

Manual page: `practice`.
