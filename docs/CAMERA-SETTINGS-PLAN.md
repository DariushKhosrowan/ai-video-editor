# Camera choice & camera settings — plan (branch `feature/camera-settings`)

Owner's ask (2026-12-29): *"How to choose the camera? Please fix all the bugs and problems and add full options and
settings for setting the camera. Please work on it deeply."* + *"Also add an option when I show myself with a lamp
zoomed on myself and the whole room and background is dark and dim so the studio must remove the rest automatically."*

Base: master `66102a1` (Presenter Studio PR #84, #85). Files: `khordegir-studio/khordegir/live_ui/presenter/*`,
`live_ui/studio.js`, `studio.html`, `live.py`, `presenter_composite.py`, `presenter_integrate.py`, `matting.py`,
`desktop/lib/recorder.js`.

## Phases & progress

- [ ] 0. This plan doc pushed
- [ ] 1. Audit — code read end-to-end + headless Chromium runs with a fake camera; findings below
- [ ] 2. Camera picker & source — picker in the Camera panel (synced with Preferences), per-device thumbnails,
      hot-plug, per-project + global memory, clear errors with fix hints, ONE shared MediaStream
- [ ] 3. Full camera settings — capabilities-driven controls, software fallbacks (live + export), presets,
      reset, white-wall auto-setup with histogram + zebra, recording options
- [ ] 4. Cutout fixes — dark-hair rim (live), chair-back retention, segTrust auto-tune
- [ ] 4b. Dark room + lamp capture mode (`presenter_capture: white-wall|dark-room|auto`)
- [ ] 5. Tests — pytest + playwright with fake camera
- [ ] 6. Docs — STUDIO-FEATURES.md "Choosing and setting up your camera" + shots
- [ ] 7. Full suite in batches, PR, merge

## Audit findings (phase 1)

_(filled in by phase 1)_

## Decisions

_(filled in as they are made)_

## Commits

| Phase | Commit |
|---|---|
| 0 plan | (this commit) |

## Next steps

Phase 1 audit.
