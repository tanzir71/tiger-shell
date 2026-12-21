# What is left of the refinement

Written by `handover/state.py`. Do not edit by hand. Pictures are R, features are F. To see pictures beside ours: `python handover/state.py look`.

**21 of 22 finished.** 1 to do, 0 built, not checked, 21 checked, 0 left out.

| Item | Checked | Built, not checked | To do |
|---|---|---|---|
| A7-01 Finding and pairing, in the desk's words | 3 of 3 | - | - |
| A7-02 When the link is not all there | 3 of 3 | - | - |
| A7-03 What the phone must allow | 3 of 3 | - | - |
| A7-04 Sending, speaking, and Padma | 3 of 3 | - | - |
| A7-05 An app that installs | 0 of 1 | - | F53 |
| A8-01 Shared folder from the desk | 5 of 5 | - | - |
| A8-02 Slow look at the desk | 4 of 4 | - | - |

## Checked last

- **X10.1 The desk’s shared folder** (2026-12-21, gemini): Matches X10.1 on Monsoon (6 of 6 colour points agree: Files header, Shared with this phone, download icons, Home lab folder row, Send something and bottom bar); Android status bar and gesture pill are allowed differences.
- **X10.2 Getting one, and having it** (2026-12-21, gemini): Matches X10.2 on Monsoon (active 0.8 of 1.2 MB progress bar with Stop pill, rack.jpg Same fingerprint on both / On both, Home lab row and Send something); Android status bar, gesture pill and Stop text sampling are allowed differences.
- **X10.3 The desk is away** (2026-12-21, gemini): Matches X10.3 on Monsoon (5 of 5 colour points agree: Away since 16:10, Shared with this phone at 16:10, Comes later queued row, Look again button); Android status bar and gesture pill are allowed differences.
- **X10.5 Nothing shared yet** (2026-12-21, gemini): Matches X10.5 empty shared card on Monsoon (1 of 1 colour point agrees: r18 surface.raised card, Nothing is shared yet heading and right-click guidance); Android status bar overlay at 0,0 is allowed in standalone swatch capture.
- **X11.1 All of it** (2026-12-21, gemini): Matches X11.1 on Monsoon (2 of 2 colour points agree, every measured colour and size agrees: The desk header, A picture a second over Wi-Fi, 358x224 frame, hint caption and 5-item Point/Type/Zoom/Fit all/Done bottom bar); Android status bar, gesture pill and synthetic preview frame content are allowed differences.
- **X11.2 Closer** (2026-12-21, gemini): Matches X11.2 on Monsoon (3 of 3 colour points agree: 200%, over Wi-Fi header, 358x570 zoomed frame, 96x60 bottom-right overview with 50% accent viewport rect, Zoom active in bottom bar); Android status bar, gesture pill and synthetic preview frame are allowed differences.
- **X11.3 Over Bluetooth** (2026-12-21, gemini): Matches X11.3 on Monsoon (2 of 2 colour points agree, every measured colour and size agrees: Slow, over Bluetooth header, 358x224 frame, state.warn 4 seconds old caption and 5-item bottom bar); Android status bar, gesture pill and synthetic preview frame are allowed differences.
- **FX10 Shared folder protocol and safety** (2026-12-21, gemini): Verified via PhoneExtrasProtocolTest and PhoneExtrasManagersTest: strict peer+cert+request correlation across two desks and cert replacement, leaf name sanitization, zero-byte and multi-chunk SHA-256 copy, folder group download, Stop, Bluetooth wait/retry, ENOSPC disk full cleanup, changed-file prompt without name redirect, and offline Comes later queue.
- **FX11 Slow look protocol, coordinates and lifecycle** (2026-12-21, gemini): Verified via PhoneExtrasProtocolTest and PhoneExtrasManagersTest: deliberate open, denial without auto-reopen, 1s/4s polling with monotonic age, reverse letterbox/zoom/pan coordinate mapping, single-use frame press with stale/expiry rejection, FLAG_SECURE and immediate RAM frame clear on Done, background pause, lock, disconnect or permission loss.
- **R21.11 Nothing heard** (2026-12-21, gemini): Matches R21.11 on Monsoon (3 of 3 colour points agree, Bangla transcript kept at top, warn note and orange hold-to-talk mic button); Android status bar and gesture pill are allowed differences.
- **R21.12 Padma** (2026-12-21, gemini): Matches R21.12 on Padma light theme (crisp #ffffff/#f7f9f9/#0f6e86/#166e4c surfaces, progress bar, On both and Waiting for Wi-Fi); Android status bar and gesture pill are allowed differences.
- **R21.1 Nothing found** (2026-12-21, gemini): Matches R21.1 on Monsoon (7 of 7 colour points agree); Android status bar and gesture nav inset shift bottom buttons up slightly, which is allowed.
- **R21.2 Compare the code** (2026-12-21, gemini): Matches R21.2 on Monsoon (5 of 5 colour points agree, 44dp tiger icon, 8-char code 4F2A 91C7); Android status bar and gesture bar inset are allowed differences.
- **R21.3 The codes were different** (2026-12-21, gemini): Matches R21.3 on Monsoon (2 of 2 colour points agree, mismatch warning and Look again button); Android status bar and gesture nav inset are allowed differences.
- **R21.4 Out of reach** (2026-12-21, gemini): Matches R21.4 on Monsoon (5 of 5 colour points agree, out-of-reach card, waiting files row and Look again above bottom bar); Android status bar and gesture pill are allowed differences.
- **R21.5 Bluetooth only** (2026-12-21, gemini): Matches R21.5 on Monsoon (6 of 6 colour points agree, Bluetooth time estimate 20s and too-large waiting state); Android status bar and gesture pill are allowed differences.
- **R21.6 The desk is locked** (2026-12-21, gemini): Matches R21.6 on Monsoon (4 of 4 colour points agree, locked desk card with notices row and no unlock offered); Android status bar and gesture pill are allowed differences.
- **R21.7 Asking, with the reason first** (2026-12-21, gemini): Matches R21.7 on Monsoon (3 of 3 colour points agree, full-screen pre-permission prompt before Android's question); Android status bar and gesture nav inset are allowed differences.
- **R21.8 Said no before** (2026-12-21, gemini): Matches R21.8 on Monsoon (3 of 3 colour points agree, refused-before settings guidance and Open settings button); Android status bar and gesture nav inset are allowed differences.
- **R21.9 This phone may stop the link** (2026-12-21, gemini): Matches R21.9 on Monsoon (OEM battery stop banner with Open battery settings and Not now above Home rows); Android status bar, gesture pill and font anti-aliasing on button text are allowed differences.
- **R21.10 Every kind of transfer** (2026-12-21, gemini): Matches R21.10 on Monsoon (progress bar, On both, failure reason with Try again and link-dropped auto-resume); Android status bar, gesture pill and button glyph sampling are allowed differences.
