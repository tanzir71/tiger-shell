# For the owner

## Starting an agent

**The desk and the website** (Codex, Claude, or any other). Open it in the folder `tiger-shell` and say:

> Read AGENTS.md and follow it. Build the next items, ship each one, and keep going until you run out of room. Save before you stop.

When it runs out, open the next one in the same folder and say the same thing. It finds the place by itself. One agent at a time in this folder.

**The phone app** (Gemini). Start it once the repository is on GitHub, in an empty folder of its own, never in this one:

> Clone https://github.com/tanzir71/tiger-shell into this folder, read handover/android/START.md and follow it. Android only.

**Where things stand**, any time: the roadmap page, `ROADMAP.md`, or `python handover/state.py list`.

**The refinement, M10 to M12.** Same folder, same sentence. The agent needs Docker with the test image `tiger-qa:apps`, which is on the computer where M9 ran, and it must be able to look at pictures. Without one of the two it builds anyway, and the next agent that has both does the comparing.

**Watching it**: `python handover/state.py look`, then open the address it prints. Every picture beside the last screenshot of the real desk, with what is left. `handover/refine/PROGRESS.md` has the same as a list, on GitHub too. `handover/refine/AUDIT.md` says what was planned and what was really built.

**Not happy with something that was marked as checked?** `python handover/state.py reopen R4.1 "what is wrong"`. It goes back in the queue with your words.

**Questions that were open are answered** in `handover/01-DECISIONS.md`, "Decided for the refinement", so nobody has to wait for you. Read that table once. Change a line, and the agents follow your version.

The [optional ideas](optional/MENU.md) list what could come next, in your order, with the gaps in what is built. Say which one to build by its id.

**Changing the plan**: edit `docs/data/roadmap.json` and the brief, or ask an agent to. To build a later idea, move it from `later` into a milestone and write its brief.

## What only you can do

Agents can't do these. None of them stops the website.

| When | What |
|---|---|
| Before M0 | Be signed in to GitHub on this computer: `gh auth status`. If not, `gh auth login` |
| Before M8-02 | A Linux computer, virtual machine or WSL2 with 120 GB free, and Docker or Podman. The image can't be built on GitHub's free machines, because the unpacked system is larger than their disk |
| Before M8-07 | A signing key for releases (`gpg --full-generate-key`), kept off the build computer. And a Cloudflare R2 bucket, about 2 cents a month for a 12 GB image |
| Now, for A7-05 | An Android signing key, below. Until then nobody can install the phone app |
| M9 | Three PCs of different makes, and an Android phone |
| Any time | `tigershell.dev` and `tigershell.org` were free on 19 December 2026. The site works without them |

### The Android key, four steps

1. On your own computer, outside this folder: `keytool -genkeypair -v -keystore tiger-shell.jks -alias tiger -keyalg RSA -keysize 4096 -validity 10000`. It asks for a password. Keep the file and the password somewhere safe: without them, nobody who installed the app can ever update it
2. Turn the file into text: `base64 -w0 tiger-shell.jks` on Linux, or `[Convert]::ToBase64String([IO.File]::ReadAllBytes("tiger-shell.jks"))` in PowerShell
3. On GitHub: Settings, Secrets and variables, Actions. Add `ANDROID_KEYSTORE_BASE64` (that text), `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS` (`tiger`) and `ANDROID_KEY_PASSWORD`
4. Tell the phone agent the key is there

The licence is set to GPL-3.0-or-later because the phone app starts from KDE Connect's code. Changing it is easy until someone else contributes, and needs the link code rewritten.
