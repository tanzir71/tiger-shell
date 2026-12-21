# Optional features for the next release

Reviewed against commit `52a04a6`. **Awaiting the owner's selections.** The rankings below are recommendations. The original [Later list](LATER.md) rates all ten ideas as high effort and leaves their priority open.

Use these IDs when choosing work. **L01–L10** come from the [roadmap](../docs/data/roadmap.json). **G01–G09** identify gaps and possible extensions in this document only. Keep the IDs stable even if priorities change.

## High priority

| ID | Feature | Current behaviour | Proposed change |
|---|---|---|---|
| L06 | Automatic notebook | Slate opens Markdown notes and exports PDFs. | Collect selected commands, results, screenshots and dictated notes into one timestamped report. Let the user review what gets saved and exclude sensitive input. |
| L07 | Screenshot privacy | Capture takes screenshots and reads text from images. | Flag likely secrets, addresses and machine names for review. Cover selected areas with solid blocks before export. Offer a key display for recordings that suppresses sensitive input. |
| L02 | Behaviour alerts in Watch | Watch flags new devices on a network the user owns. | Warn about unusual device behaviour, suspicious USB activity and unexpected local changes. Explain the evidence and possible false alarms before offering an action. |
| L08 | More learning paths | The existing path focuses on web apps. Some planned exercises remain incomplete. | Add guided paths for Linux fundamentals, networking, forensics and defensive security, with progress and review for each. |
| L01 | Reversible recipes | Cards explain a command, show undo guidance and place the line in Terminal for the user to run. | Offer signed, reviewed recipes for supported system tasks. Preview the change, record the outcome and offer rollback only where it has been tested. |
| L10 | Browse desktop files from the phone | Files can travel both ways. The desktop can browse a phone that shares its folders. | Let a paired phone browse only desktop folders the user explicitly shares, with an easy way to revoke access. |
| L03 | Phone as the only monitor | A phone can control the desktop, but it needs another screen to see the session. | Start a graphical session without a connected monitor and display it on the phone with touch controls and zoom. |

## Gaps and extensions in existing features

| ID | Feature | What remains | Evidence |
|---|---|---|---|
| G01 | Screen recording | Add microphone and system audio choices. Verify that recordings finish as playable files and report partial saves accurately. The tested Spectacle backend only exposed the pointer option. | [R13.4–5 and R13.11](refine/PROGRESS.md) |
| G02 | Live phone microphone | SayDraft receives a completed Opus recording. Live dictation needs streaming from the phone, with a waveform and timer based on real input. | [R13.15](refine/PROGRESS.md) and [speech service](../desk/tigershell/areas/speech.py) |
| G03 | Phone file transfers | Show progress and allow cancellation for each outgoing file after handoff. Support browsing over Bluetooth alone. Incoming copies already have progress and Stop. | [R10.18 and R10.21](refine/PROGRESS.md) and [file service](../desk/tigershell/areas/phonefiles.py) |
| G04 | Ingle workspace privacy | Quiet mode is manual and clearing data applies to one profile. Add automatic silence during screen sharing and a confirmed action to sign out and erase a whole workspace. | [F49](refine/PROGRESS.md) |
| G05 | Early USB removal warning | The safe removal screen exists. Make the warning work after an unexpected unplug, even when the system can no longer read the stick. Verify it on physical media. | [Shutdown findings](../tests/SECURITY.md#10-starting-and-removing-a-stick-m12-14) |
| G06 | Guided desktop upgrades | Turn the current backup, reimage and restore procedure into a guided upgrade that preserves saved settings and files. | [M12-12](milestones/M12-refine-phone-and-start.md) |
| G07 | Nabbit extras | Add quick notes, image conversion and timers to the island alongside the clipboard and Shelf. | [Original app comparison](refine/AUDIT.md#in-the-owners-own-apps-but-never-planned-here) |
| G08 | Phone replies and dismissals | Allow replies to messages and dismissal of phone notices from the desktop. This would change the deliberate read-only decision in M12-02. | [Phone window brief](milestones/M12-refine-phone-and-start.md) |
| G09 | SayDraft meetings | Add meeting recording and transcription. The current package deliberately disables meeting capture. | [Original app comparison](refine/AUDIT.md#in-the-owners-own-apps-but-never-planned-here) |

## Lower priority

| ID | Feature | Proposed change |
|---|---|---|
| L04 | Live phone keyboard | Send live edits into desktop apps while preserving the existing finished-text path for Bangla and swipe typing. |
| L05 | Remember the boot mode | Remember the previous startup choice across restarts, accounting for the fact that encrypted storage is still locked at the boot menu. |
| L09 | X-ray inside application menus | Show explanations inside supported applications' menus. X-ray currently opens a separate panel beside them. |

## Suggested implementation order

1. **L06 + L07** let people build a report and review sensitive content before sharing.
2. **G01 + G02** complete screen recording and phone dictation.
3. **G03 + L10** improve file transfers and let the phone browse approved folders.
4. **L02** adds explanations and behaviour alerts to Watch.
5. **G05 + G06** improve recovery and upgrades for a portable system.
6. **L03** makes the phone usable as the only screen.

The remaining choices have no suggested sequence yet. The owner can select any combination by ID. After a selection, follow the [owner guide](OWNER.md) to update the roadmap and milestone brief. Record the milestone beside its ID here so future sessions can trace the decision.

## Review sources

The [decisions](01-DECISIONS.md), [implementation audit](refine/AUDIT.md), [refinement tracker](refine/PROGRESS.md) and [desktop review](../tests/PARITY.md) document existing behaviour and test limits. The original planning documents were *Kali Linux desktop redesign feasibility.md* and *Linux port and repo plan.md*, kept outside this repository.
