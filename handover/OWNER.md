# For the owner

## Starting an agent

**The desk and the website** (Codex, Claude, or any other). Open it in the folder `tiger-shell` and say:

> Read AGENTS.md and follow it. Build the next items, ship each one, and keep going until you run out of room. Save before you stop.

When it runs out, open the next one in the same folder and say the same thing. It finds the place by itself. One agent at a time in this folder.

**The phone app** (Gemini). Start it once the repository is on GitHub, in an empty folder of its own, never in this one:

> Clone https://github.com/tanzir71/tiger-shell into this folder, read handover/android/START.md and follow it. Android only.

**Where things stand**, any time: the roadmap page, `ROADMAP.md`, or `python handover/state.py list`.

**Changing the plan**: edit `docs/data/roadmap.json` and the brief, or ask an agent to. To build a later idea, move it from `later` into a milestone and write its brief.

## What only you can do

Agents can't do these. None of them stops the website.

| When | What |
|---|---|
| Before M0 | Be signed in to GitHub on this computer: `gh auth status`. If not, `gh auth login` |
| Before M8-02 | A Linux computer, virtual machine or WSL2 with 120 GB free, and Docker or Podman. The image can't be built on GitHub's free machines, because the unpacked system is larger than their disk |
| Before M8-07 | A signing key for releases (`gpg --full-generate-key`), kept off the build computer. And a Cloudflare R2 bucket, about 2 cents a month for a 12 GB image |
| Before A5-04 | An Android signing key. Put it in the repository's secrets, never in a file |
| M9 | Three PCs of different makes, and an Android phone |
| Any time | `tigershell.dev` and `tigershell.org` were free on 19 December 2026. The site works without them |

The licence is set to GPL-3.0-or-later because the phone app starts from KDE Connect's code. Changing it is easy until someone else contributes, and needs the link code rewritten.
