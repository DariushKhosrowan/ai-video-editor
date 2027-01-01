# Camera choice & camera settings — plan (branch `feature/camera-settings`)

Owner's ask (2026-12-29): *"How to choose the camera? Please fix all the bugs and problems and add full options and
settings for setting the camera. Please work on it deeply."* + *"Also add an option when I show myself with a lamp
zoomed on myself and the whole room and background is dark and dim so the studio must remove the rest automatically."*

Base: master `66102a1` (Presenter Studio PR #84, #85). Files: `khordegir-studio/khordegir/live_ui/presenter/*`,
`live_ui/studio.js`, `studio.html`, `live.py`, `presenter_composite.py`, `presenter_integrate.py`, `matting.py`,
`desktop/lib/recorder.js`.

## Phases & progress

- [x] 0. This plan doc pushed
- [x] 1. Audit — code read end-to-end + headless Chromium runs with a fake camera; findings below
- [x] 2. Camera picker & source — picker in the Camera panel (synced with Preferences), per-device thumbnails,
      hot-plug, per-project + global memory, clear errors with fix hints, ONE shared MediaStream
- [x] 3. Full camera settings — capabilities-driven controls, software fallbacks (live + export), presets,
      reset, white-wall auto-setup with histogram + zebra, recording options
- [x] 4. Cutout fixes — dark-hair rim (live), chair-back retention, segTrust auto-tune
- [ ] 4b. Dark room + lamp capture mode (`presenter_capture: white-wall|dark-room|auto`)
- [ ] 5. Tests — pytest + playwright with fake camera
- [ ] 6. Docs — STUDIO-FEATURES.md "Choosing and setting up your camera" + shots
- [ ] 7. Full suite in batches, PR, merge

## Audit findings (phase 1)

Run: `/workspace/work/camaudit/audit.py` (not in the repo) — LiveApp + headless Chromium, `--use-fake-device-for-media-stream`
(`device-count=3` for switching; `--use-file-for-fake-video-capture=wall.y4m`, a synthetic white wall + person, 1280×720),
getUserMedia instrumented with an init script that logs every call and every track. **Confirmed** = reproduced in the run.

| # | Finding | Evidence | Fix (phase) |
|---|---|---|---|
| A1 | **Camera 1080p toggle freezes the live cutout**: the panel stops its stream and opens a new one, but the stage layer keeps the dead one (`L.stream` tracks `ended`); `post({enabled:true})` is a no-op because `enabled` did not change | confirmed: layer video `["ended"]` after the toggle | layer subscribes to the shared camera's stream changes (2) |
| A2 | **Preferences → Camera does not switch the camera** that the cutout / raw recording uses: the panel keeps its open stream on the old device until the Studio reloads | confirmed: panel device `ed1d0fbb`, wanted `180df5f2` | one camera source, Preferences and the Camera panel picker both call `select()` (2) |
| A3 | **Unplugged / taken camera never recovers**: track `ended` → black cutout, no message, no retry | confirmed (`track.stop()` → layer `ended`, nothing live) | `ended` + `devicechange` → retry with back-off, re-open when the same camera (by label) is back, status + hint (2) |
| A4 | **The desktop app's off-screen recording stage and any stand-alone /stage page open a SECOND camera — the system default, at 1280×720** — `L.prefs` is never set in presenter-layer.js, so `prefs.camDev` is ignored there; with a non-default camera chosen, the take films a different camera than the preview and the raw file | confirmed: stand-alone stage `getUserMedia({video:{width:1280,…}})` without deviceId; code: `L.prefs` undefined | the chosen camera + mode go into the live presenter state (`camera`), every stage page opens exactly that device (by id, then by label) and mode (2) |
| A5 | Saved camera is an `exact` deviceId only: deviceIds are per origin (the Studio port) and change after clearing site data → `OverconstrainedError`, no camera at all | code (`deviceId: {exact}` everywhere) | id + label saved, label fallback, never a hard fail (2) |
| A6 | Camera errors shown raw (`Could not start video source`), no hint for in-use / permission / not found | code | `KhCamera.explain()` → plain message + fix hint (2) |
| A7 | No `devicechange` handling for cameras (mics/speakers have it) — a camera plugged in later is not listed until Preferences reopens | code | (2) |
| A8 | Device labels are empty before camera permission → Preferences shows "videoinput 1" | code (`d.label \|\| kind + i`) | "Camera 1 (allow camera to see names)" + Allow button (2) |
| A9 | Pan / tilt / zoom never requested (Chrome exposes PTZ only when getUserMedia asks `pan/tilt/zoom: true`) | fake camera caps: no pan/tilt/zoom without it | ask PTZ when available (3) |
| A10 | Resolution / fps: only 720p / 1080p ideal, nothing shows what the camera really gave; the 30 fps ask is silently 20 on the fake camera; no 4K / 1440p / 480p / 24 / 25 / 50 / 60 | confirmed: asked 30, got `frameRate: 20` — no warning | real modes from capabilities + "camera gave W×H @ fps" (3) |
| A11 | Lock exposure: locked state not remembered, lost when the stream re-opens; locks focus as a side effect; no exposure / WB / focus values | code | full hardware controls + re-applied on every open (3) |
| A12 | Mirror: one flag mirrors preview AND export (the shader mirrors the camera before keying; `Look.mirror` mirrors export). No way to mirror only the preview | code | `mirrorPreview` (live only) vs `mirror` (picture/recording) (3) |
| A13 | Raw camera file: codec / bitrate fixed (vp9, 0.4 bpp clamp 12–40 Mbps), can not be switched off, resolution = preview stream | code | recording options (3) |
| A14 | The non-cutout webcam PiP path opens its own camera again (`studio.js` startRecording) — fine while the cutout is off, but it ignores the shared stream | code | uses the shared source when it is open (2) |
| A15 | Status says "person model unavailable" while the model is still loading | confirmed: `model: "unavailable"` 4 s after enable | "loading" state (2) |
| A16 | A/V sync of the camera file: offset = MediaRecorder `onstart` on the take clock — correct; the file is VFR webm, export resamples at 30 fps by timestamp (ffmpeg) — OK. Pause/resume of the take pauses the recorder — OK | code read | none (documented) |
| A17 | Known: live dark-hair faint lighter rim; chair back next to the shoulder stays (cause: a big non-person object lowers the key/mask agreement below 0.6 and that switches the person-mask gate OFF for the whole frame); segTrust untuned | code read | (4) |


## Decisions

* **Master moved under us (2027-01-02 merge).** While phase 2 was open, master gained the dark-room cutout engine
  (docs/DARK-ROOM-CUTOUT-PLAN.md: Room = Auto · White wall · Dark room, Calibrate room with a noise map, low-light lift
  for the person model), the natural camera (background removal off by default), Smart look / Pro camera, Test camera
  (Alt+9) with its own picker and a red problem box, and `cameraErrorInfo()`. This branch builds ON those: the shared
  camera (camera-source.js) is what Test camera, the stage, the ready check and the raw recording use; camera errors
  are shown through master's red box / stage error card (one wording); phase 4b reuses the dark-room engine instead
  of writing a second one.
* `track.stop()` (and some drivers dropping a camera) fires no `ended` event → camera-source.js has a 0.7 s watchdog;
  a lost camera is retried after 0.25 / 1 / 2.5 / 5 / 8 / 12 s, and on every `devicechange`.
* Device ids differ per page (the Studio, its stage iframe and a stand-alone /stage tab) — the live presenter state
  carries the camera's **name** too, and every page matches by id, then by name.
* Bug found on the way: `p.presenter.camera = Object.assign({}, camCfg(), …)` — `camCfg()` calls `prefs()`, which
  replaces `p.presenter`, so the assignment landed on the old object and the 1080p switch never reached the camera.
* **Software camera settings = one function in three shaders + numpy** (`camSw`; camera_sw.py). Applied right after the
  camera is sampled (natural camera: after the Pro-camera cleanup, before Smart look; cutout: after the matte, before
  the look's grade) — the key / matte still read the untouched camera. Verified pixel-for-pixel: WebGL2 vs numpy
  within 3 code values. Stored with the camera (`camera.sw`) and sent as `params.camSw`, so each take's sidecar carries
  what the preview showed and Export repeats it.
* Hardware values are wishes: a preset applies what the camera has and says what it has not ("the software picture
  settings carry it"); a manual exposure time is snapped to whole light pulses (1/100 s at 50 Hz) unless Anti-flicker
  is Off, because Chrome exposes no power-line control on most cameras.
* `mirrorPreview` mirrors the Studio's stage only, never the desktop app's recording stage (capture=1) and never
  Export. In the browser's tab-capture recording the stage itself is filmed, so there the Export's re-cut from the raw
  camera file (default on) is what comes out un-mirrored.
* Auto-setup for white wall: auto exposure / WB settle 1.8 s → if the wall clips, exposure compensation down → lock
  exposure + WB at what the camera chose (+ anti-flicker) → meter the wall (top band + side columns) → software EV /
  warmth / tint so the wall sits at 86 % and neutral.
* **A17 chair back — regional gate.** The mask-vs-key agreement is measured per connected region of the key on the
  32×18 stats grid: ≥ 60 % covered, or spanned by the mask top-to-bottom (≥ 60 % of the region's height — him with a
  chair back against his shoulder) → the mask cuts there; touched only at the top (the model found just a head) →
  kept; not touched → cut when the model agreed with some region, else nothing is cut (the old fallback). Live: a
  32×18 gate texture (linear) smoothed 0.5 per stats pass; Export: the same cells, bilinear to full size. Synthetic
  live test: chair back at the shoulder alpha < 0.1 (was kept at 1.0 by the old global rule).
* segTrust auto-tune: on the stats grid, holes = key says wall two cells inside the mask (light shirt on a light
  wall → trust up, +1.5 × holes), spill = key says wall on the mask's outline (→ trust down above 40 %). Runs 3.5 s
  after Scan background (cutout on) or from the Auto-tune cutout button; stored in params.segTrust → the take's
  sidecar → Export.
* Dark-hair light rim: on synthetic footage (camera-soft edge, +0.08 luma rim in the input) the live output has no
  lighter rim already (the existing edge guard). The case left is real footage where the model calls the
  wall-mixed hair pixels sure (alpha ≥ 0.6, where the guard is a soft tail only): a colour-line un-mix (pixel on the
  line inside-colour → wall, 2–80 % of the way, far from it otherwise untouched) was added. **Needs his real camera to
  confirm.**

## Commits

| Phase | Commit |
|---|---|
| 0 plan | 06a4581 |
| 1 audit | 7b928fc |
| 2 WIP | 3215dd4 |
| merge master | 85424ef |
| 2 done | f0e5ef2 — A1–A8, A14, A15: stand-alone stage opens the chosen camera, recovery after unplug, 1080p/picker follow, tests/test_camera_source.py (14) |

| 3 | fda2178 — camera-settings.js (Camera settings section), camera_sw.py (Export), camSw in natural-cam / smart-look / cutout-gl, presets, Reset, Auto-setup for white wall, zebra + histogram + warnings, anti-flicker, Mirror the preview only, recording codec / bitrate / size; tests/test_camera_settings.py (11) |

| 4 | (this commit) — regional mask gate (matting.gate_cells = KhCutout.regionalGate, 32×18 gate texture), segTrust auto-tune (Auto-tune cutout + after Scan background), hair-rim un-mix (u_hairRim); tests/test_cutout_fixes.py (12) |

## Next steps

Phase 4b.
