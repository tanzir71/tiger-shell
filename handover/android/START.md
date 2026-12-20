# The phone app: start here

You are building **Tiger Shell for Android**: the phone side of a Kali Linux desktop that runs from a USB stick. One pairing gives a trackpad, typing in any language, files both ways and a microphone for the desk. Another agent is building the desk and the website at the same time, in the same repository. You never need to wait for it.

**You have no memory of earlier sessions, and the next one will have none of yours. The repository is the memory.**

## Your own copy

Two agents in one folder will overwrite each other. Work in your own clone, never in the desk agent's folder:

```
git clone https://github.com/tanzir71/tiger-shell tiger-shell-android
cd tiger-shell-android
```

If that repository doesn't exist yet, stop and tell the owner: the desk agent has to finish M0-01 first. It takes a few minutes.

## Start every session like this

```
git pull --rebase --autostash origin main
python handover/state.py next --track phone
```

(`python3` or `py -3` if `python` is missing.) It prints one item, where its brief is, and the last note left. Read that brief, the part of `PROTOCOL.md` it names, and the picture it names. That is enough.

## The loop

1. `python handover/state.py start A1-01 --track phone --by gemini`
2. Build it.
3. Pass the gate, below.
4. `python handover/state.py ship A1-01 "The app opens, in four themes" --track phone`

`ship` marks it built, commits only your folders, joins in whatever the desk agent pushed meanwhile, and pushes to `main`. The roadmap on the website changes by itself. Write the sentence for visitors.

5. Go back to `next`, until you are told to stop.

**Stopping halfway, or running low?** `python handover/state.py save A1-02 "Copied the link code. Next: LanLink.kt still calls Device.kt" --track phone`. Say where the next hands should go.

**Stuck after three honest attempts?** `... block A1-04 "Why, and what would unblock it" --track phone`, then take the next one.

## Rules

1. **Only these paths are yours:** `android/`, `handover/android/`, `docs/data/android.json`, `docs/data/android-release.json`, and the two workflows `.github/workflows/android.yml` and `android-release.yml`. Read anything. Change nothing else, not even to fix it. Found a fault elsewhere? Put it in your note.
2. **Look at what you built.** Until A6 the rule was to build now and test later. That has ended. A7 is made of pictures, and each is held against a screenshot from the emulator. How: the top of A7 in `BRIEFS.md`, and `handover/refine/COMPARE.md`. `handover/android/STATES.md` shows what is left.
3. **Only what is in the roadmap.** `LATER.md` is off limits. No screen mirroring, no unlocking the desk, no keyboard of our own.
4. **Straight to `main`.** No branches, no pull requests, no force push.
5. **`PROTOCOL.md` is shared with the desk.** Don't change it. If it can't work, `block` the item and say why.
6. **Public repository.** No signing keys, passwords, personal paths or device names. `local.properties` and keystores are ignored by Git. Keep it that way.
7. **No accounts, no analytics, no ads, no Firebase, no crash reporting, no internet address of any kind.** The app talks to the paired desk and nothing else.
8. Versions: look up the current stable Android Gradle Plugin, Kotlin, Compose and libraries once, in A1-01, pin them in `gradle/libs.versions.toml`, and leave them.

## The gate

- `./gradlew :app:assembleDebug` succeeds from a clean checkout. If this computer has no Android SDK, say so in the note and make sure the GitHub workflow from A1-01 is green instead
- No stub and no TODO left in the files the item names
- Every word on screen comes from `strings.xml`, in English and Bangla
- `python handover/state.py check` says state and briefs agree

## Settled

| Question | Answer |
|---|---|
| Language | Kotlin, Jetpack Compose, one activity. No XML layouts |
| Id | `com.tanziro.tigershell`. App name: Tiger Shell |
| Android | Minimum 9 (28), because the Bluetooth trackpad needs it. Target and compile 37 |
| Licence | GPL-3.0-or-later, so the link code can start from KDE Connect |
| Structure | Modules `:app` (screens), `:link` (everything from KDE Connect), `:desk` (our own logic, no Android views) |
| Design | Compose with our own theme. No Material colours, no ripple, no elevation tints, no dynamic colour |
| Background | One foreground service, type `connectedDevice`, running only while a desk is in reach |
| Storage | DataStore for settings, the Android keystore for nothing: KDE Connect keeps its own certificate in app storage |

## Design

Pictures: `handover/design/phone/`, 390 by 844, saved at double size. Build them, don't redesign them. Colours: `desk/themes/tokens.json`, four themes. Copy it into `android/app/src/main/assets/` at build time with a Gradle task, so there is one source. Fonts: `desk/fonts/` for Geist and Geist Mono. Android has its own Bangla font. Icons: `desk/icons/ui/*.svg`, turned into vector drawables.

- No outlines around containers. Separate with fill and space
- Corners: 12 for cards, 10 for fields, 8 for buttons. Full round only for switches
- Compact, with room around it. 13 and 15 for text, 20 for titles. Touch targets stay at least 48 high even when the thing looks smaller
- Almost no movement: 120 ms fades at most. No bouncing, no sliding pages
- One accent colour, for the thing you can press or the thing that is on
- Plain, short words. No hype, no "simply", no italics
- One hand: the things you press often are in the lower half

Not in this version, though you will see them in the pictures: 8.6, 8.8 and 8.9 entirely, and the four parts of Watch in 8.5. Leave them out and close the gap.
