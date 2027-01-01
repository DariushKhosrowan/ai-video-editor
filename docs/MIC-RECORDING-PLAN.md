# Microphone recording — best possible voice takes (plan)

Owner request (2027-01-01): *"Please make sure that the microphone record is doing the records in the best possible way."*
Context: calm history narration / podcast voice recorded in the Studio (Record button, takes, Export → Podcast voice /
"Normalize only, -16 LUFS"). BOYA mini lav (often in a laptop combo jack), Europe (50 Hz mains).

Branch `feature/mic-recording` (worktree `/workspace/work/mic-recording`). Rule: commit + push after every phase /
meaningful step; this checklist carries the status and commit hashes.

## Phases

| # | Phase | Status | Commits |
|---|-------|--------|---------|
| 0 | This plan | done | (this commit) |
| 1 | Audit: full mic path traced + measured with a synthetic fake mic in headless Chromium; findings with repro | todo | |
| 2 | Fixes + mic settings (lossless raw voice capture, auto channel detect, toggles, level coach, test mic, per-device memory) | todo | |
| 3 | Export voice chain check (HPF, gentle denoise, de-ess, -16 LUFS / -1.5 dBTP, no double processing); room-tone test | todo | |
| 4 | Tests (pytest + Playwright fake mic) + docs "Setting up your microphone" in STUDIO-FEATURES.md | todo | |
| 5 | Related suites + batches of the full suite; PR + merge; local server on new master | todo | |

## Findings (phase 1)

_to be filled in_

## Decisions

_to be filled in_
