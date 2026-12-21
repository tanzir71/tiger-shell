# Bangla and English into every app (M9-04)

The desk puts finished words into the app in front the same way for speech, a Nabbit clip and `desk type`:
the words go on the clipboard, the desk presses paste through the desktop portal, then puts the old clipboard
back (`desk/tigershell/typing.py`). `tests/type-qa.sh` checks that path in a disposable Plasma session.

## How to run

From `tiger-shell`, with Docker (the `tiger-qa:editors` image has Konsole, Kate, Firefox and VS Code):

```
docker run --rm --network none --shm-size=1g -e TYPE_QA=1 -v "${PWD}/desk:/src/desk:ro" -v "${PWD}/docs:/src/docs:ro" \
  -v "${PWD}/tests:/src/tests:ro" -v "${PWD}/tests/session-qa.sh:/session.sh:ro" \
  -v "${PWD}/tests/desk-shots.sh:/panel.sh:ro" -v "${PWD}/tests/type-qa.sh:/integration.sh:ro" \
  tiger-qa:editors bash /panel.sh
```

Add `-e TYPE_APPS="kate code"` to try only some of `konsole kate firefox code slate ingle`. A full run takes
about 15 minutes. Each line ends `ok` or `FAIL` with what was wanted, what arrived and what the clipboard held
after.

Slate and Ingle are ours, so they are not in `tiger-qa:editors`. Build their packages from the pinned commits
in `tigershell-packages:all`, which runs as a normal user, so give pnpm a writable place first:

```
docker run --rm -v "${PWD}:/src:ro" -v "<out>:/out" tigershell-packages:all bash -c \
  'cp -r /src /tmp/ts && cd /tmp/ts && mkdir -p /tmp/bin && corepack enable --install-directory /tmp/bin &&
   export PATH=/tmp/bin:$PATH && corepack prepare pnpm@10.14.0 --activate && bash tools/slate/build.sh &&
   cp tools/work/*.deb /out/'
```

Ingle is the same with `pnpm@10.28.0` and `tools/ingle/build.sh`; each takes about 25 minutes. Then put both
`.deb` files next to a Dockerfile that reads `FROM tiger-qa:editors`, `USER root`, `COPY *.deb /tmp/debs/` and
`RUN apt-get update && apt-get install -y --no-install-recommends /tmp/debs/*.deb`, build it as
`tiger-qa:typing`, and run the command above with that image. Ingle's block also needs
`-e PLASMA_SHOTS=none -v "<out>:/out"`: it clicks Ingle's field and saves pictures through the session's X
display.

The three lines: a Bangla sentence with conjuncts ("আমি আজ বাড়ি থেকে কাজ করছি, সন্ধ্যায় ফিরব।"), an English
one, and one with both ("Meeting at 3pm, ঠিক আছে? ফাইলটা পাঠাও।"). Before each paste the clipboard holds
"Copied earlier: ক্ষমা 42", and it must hold exactly that afterwards. Each app's text is read back and
compared byte for byte. Nabbit uses different public lines in the same three languages so its deliberate
copy cannot hide a leak. After each Type paste the test reads Klipper’s history. It requires the earlier
public copy and rejects any of the three private lines. The same check runs on Klipper’s saved files
and SQLite journal. Missing apps fail the check. Ingle needs visual read-back.

| App | How the test reads it back |
|---|---|
| Konsole | `cat` with the terminal in non-canonical mode, so each paste is written as it arrives |
| Kate | Kate's Save All action over D-Bus (`/kate/MainWindow_1/actions/file_save_all`), then the file |
| Firefox | A local page whose text area copies its words into the window title, read with a KWin script |
| VS Code | Auto save after 200 ms, then the file |
| Slate | Opened as `slate ~/Notes/Typing.md`; Slate saves the sheet to that file as you type |
| Ingle | Ingle's words stay inside its pages, so nothing can read them back. The test clicks the address field on its first page, empties it before each line and saves a picture after each (`/out/ingle-1.png` to `-3`) for a person to read. The clipboard is still checked |

WebKit's sandbox cannot start inside Docker, so the test starts Slate and Ingle with
`WEBKIT_DISABLE_SANDBOX_THIS_IS_DANGEROUS=1`. On the stick they run with it.

The container has no systemd, so the portal cannot tell which app is asking. On the stick the service runs as
`app-io.github.tanzir71.tigershell.service` and the portal knows it. The test starts a copy of the service
that names itself through the portal's registry, then grants it the same permission the installer does
(`python3 -m tigershell.portal allow io.github.tanzir71.tigershell`).

## Private paste, 21 December 2026

In the offline `tiger-qa:typing` Plasma session the six apps passed all 52 checks. These included 33
paste and restore checks, 18 live Klipper history checks and one scan of its saved data including
the SQLite journal. I read the three Ingle pictures as well. The earlier public copy was present
and none of the three private lines appeared in history or storage.

In another session a PipeWire loopback fed the real recorder for two minutes. The shortcut event
and recognition result were simulated. The indicator showed 12 seconds left, stopped on time and
pasted into Kate. After a window switch the desk offered Copy the words. It served a private
selection with the hint set to `secret`. A separate D-Bus client could not read the transcript.
Neither a physical microphone nor phone audio was used.

## Earlier results, 20 December 2026

| App | `desk type` (speech uses this, from the laptop's microphone or the phone's) | Nabbit clip, Paste | Old clipboard back |
|---|---|---|---|
| Konsole | 3 of 3 | 3 of 3 | 6 of 6 |
| Kate | 3 of 3 | 3 of 3 | 6 of 6 |
| Firefox | 3 of 3 | 3 of 3 | 6 of 6 |
| VS Code | 3 of 3 | 3 of 3 | 6 of 6 |
| Slate | 3 of 3 | 3 of 3 | 6 of 6 |
| Ingle | 3 of 3, read from the pictures | not tried: a clip pastes the same way | 3 of 3 |

Run again after M9-07's change, where only KWin may report the window in front: 33 of 33, with the gate
refusing none of KWin's 43 reports. One Konsole-only run in that round failed all 6: `desk type` said
Pasted and gave the old clipboard back, but nothing reached Konsole. Three more Konsole runs with the same
code passed, and so did one without the change. If it comes back, compare KWin's `workspace.activeWindow`
with `State("front")` at the moment of the paste: the paste goes to KWin's focus, while the desk checks its
own record.

In Ingle's pictures each line is whole, Bangla conjuncts included: "আমি আজ বাড়ি থেকে কাজ করছি, সন্ধ্যায় ফিরব।",
"The report is ready, please check page 3." and "Meeting at 3pm, ঠিক আছে? ফাইলটা পাঠাও।".

Found and fixed on the way:

- Every paste and every Copy button timed out after 10 seconds, on a real desk as well. `wl-copy` leaves a
  child running to serve the clipboard, and that child held the service's captured output open, so
  `run()` waited until its timeout. `run(..., forks=True)` gives such a program no pipes; Typing, the
  launcher's Copy, recipe cards and Capture use it (`desk/tigershell/run.py`).
- When that failed, the clipboard kept the new words. The copy now happens inside the step that puts the
  old clipboard back, so a failure halfway still restores it (`desk/tigershell/typing.py`).
- Kate's read-back first used `file_save`, which belongs to the editor view and is not on the main window's
  D-Bus list. Save All is.
- Ingle opens with no field focused, so pasted words went nowhere and the clipboard check alone still passed.
  That is why its block clicks the field and saves pictures. Someone who says a sentence into a fresh Ingle
  window without clicking first loses it the same way, as in any app with nothing focused.

## Not covered here

| What | Why | Where it gets checked |
|---|---|---|
| From speech | SayDraft needs a microphone and its speech model. Its words go through the same `Type` request (`desk/tigershell/areas/speech.py`), which the table covers | On a laptop with a microphone (M9-08) |
| The phone's keyboard | Words spoken into the phone come back as a recording; SayDraft writes them down and they go through `Type` like the laptop's (`speech.py`, `_recording` and `Dictation`). Typing on the phone's keyboard goes through KDE Connect's remote input plugin instead, not through `Type` | With a paired phone (M9-05) |
| How Bangla looks | The test compares text, not pixels. Qt falls back to Noto Sans Bengali and shapes conjuncts; look at them in each app on real hardware | M9-08 |
