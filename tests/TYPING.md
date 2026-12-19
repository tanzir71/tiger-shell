# Bangla and English into every app (M9-04)

The desk puts finished words into the app in front the same way for speech, a Nabbit clip and `desk type`:
the words go on the clipboard, the desk presses paste through the desktop portal, then puts the old clipboard
back (`desk/tigershell/typing.py`). `tests/type-qa.sh` checks that path in a disposable Plasma session.

## How to run

From `tiger-shell`, with Docker (the `tiger-qa:editors` image has Konsole, Kate, Firefox and VS Code):

```
docker run --rm --network none --shm-size=1g -v "${PWD}/desk:/src/desk:ro" -v "${PWD}/docs:/src/docs:ro" \
  -v "${PWD}/tests:/src/tests:ro" -v "${PWD}/tests/session-qa.sh:/session.sh:ro" \
  -v "${PWD}/tests/desk-shots.sh:/panel.sh:ro" -v "${PWD}/tests/type-qa.sh:/integration.sh:ro" \
  tiger-qa:editors bash /panel.sh
```

Add `-e TYPE_APPS="kate code"` to try only some of `konsole kate firefox code`. A full run takes about 15
minutes. Each line ends `ok` or `FAIL` with what was wanted, what arrived and what the clipboard held after.

The three lines: a Bangla sentence with conjuncts ("আমি আজ বাড়ি থেকে কাজ করছি, সন্ধ্যায় ফিরব।"), an English
one, and one with both ("Meeting at 3pm, ঠিক আছে? ফাইলটা পাঠাও।"). Before each paste the clipboard holds
"Copied earlier: ক্ষমা 42", and it must hold exactly that afterwards. Each app's text is read back and
compared byte for byte:

| App | How the test reads it back |
|---|---|
| Konsole | `cat` with the terminal in non-canonical mode, so each paste is written as it arrives |
| Kate | Kate's Save All action over D-Bus (`/kate/MainWindow_1/actions/file_save_all`), then the file |
| Firefox | A local page whose text area copies its words into the window title, read with a KWin script |
| VS Code | Auto save after 200 ms, then the file |

The container has no systemd, so the portal cannot tell which app is asking. On the stick the service runs as
`app-io.github.tanzir71.tigershell.service` and the portal knows it. The test starts a copy of the service
that names itself through the portal's registry, then grants it the same permission the installer does
(`python3 -m tigershell.portal allow io.github.tanzir71.tigershell`).

## Results, 20 December 2026

| App | `desk type` (speech and phone words use this) | Nabbit clip, Paste | Old clipboard back |
|---|---|---|---|
| Konsole | 3 of 3 | 3 of 3 | 6 of 6 |
| Kate | 3 of 3 | 3 of 3 | 6 of 6 |
| Firefox | 3 of 3 | 3 of 3 | 6 of 6 |
| VS Code | 3 of 3 | 3 of 3 | 6 of 6 |

Found and fixed on the way:

- Every paste and every Copy button timed out after 10 seconds, on a real desk as well. `wl-copy` leaves a
  child running to serve the clipboard, and that child held the service's captured output open, so
  `run()` waited until its timeout. `run(..., forks=True)` gives such a program no pipes; Typing, the
  launcher's Copy, recipe cards and Capture use it (`desk/tigershell/run.py`).
- When that failed, the clipboard kept the new words. The copy now happens inside the step that puts the
  old clipboard back, so a failure halfway still restores it (`desk/tigershell/typing.py`).
- Kate's read-back first used `file_save`, which belongs to the editor view and is not on the main window's
  D-Bus list. Save All is.

## Not covered here

| What | Why | Where it gets checked |
|---|---|---|
| Slate and Ingle | Their packages were still building from the pinned commits when M9-04 shipped (`bash tools/slate/build.sh` and `tools/ingle/build.sh` in `tigershell-packages:all`; that image runs as a normal user, so give pnpm a writable home: `corepack enable --install-directory /tmp/bin` and put `/tmp/bin` first on `PATH`). Recheck: install both packages into a copy of `tiger-qa:editors` and add a block to `tests/type-qa.sh` for each. Slate saves a sheet opened as `slate ~/Notes/Typing.md` to that file; Ingle is a browser, so read its page title as the Firefox block does | Next run of this file's test |
| From speech | SayDraft needs a microphone and its speech model. Its words go through the same `Type` request (`desk/tigershell/areas/speech.py`), which the table covers | On a laptop with a microphone (M9-08) |
| From the phone | The phone types through KDE Connect's remote input plugin, not through `Type` | With a paired phone (M9-05) |
| How Bangla looks | The test compares text, not pixels. Qt falls back to Noto Sans Bengali and shapes conjuncts; look at them in each app on real hardware | M9-08 |
