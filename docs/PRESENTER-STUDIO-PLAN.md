# Presenter Studio — plan & running notes

Branch: `feature/presenter-studio` · owner: Dariush Khosrowan · started 2026-12-29

> The owner has no green screen and no decorated room — only a plain white wall and a webcam. Goal: put him into
> his videos the way a professional video designer would: a clean, natural cutout, sitting *inside* a set that
> matches the episode (not pasted on top), switchable per part of the video, previewed live while recording and
> redone at full quality on export.

This file is the hand-off document: **anyone (human or agent) can continue from the branch by reading the
"Progress" section at the bottom.** It is updated and pushed after every phase.

---

## 1. Goals

1. **A cutout that looks natural** in front of a plain white / off-white wall: clean hair and shoulder edges, no
   white halo, no flicker, shadows on the wall removed, a white shirt not punched out.
2. **Live in the Studio** while recording (preview + what the browser/desktop recorder films), GPU (WebGL2),
   cheap on the CPU, honouring Low-power preview.
3. **High quality on export**: the raw camera is always recorded beside the take; Export redoes the matte with an
   offline matting model + the wall key, at full resolution, as a resumable background job.
4. **Virtual sets** that give him a room he does not have: per channel look, layered depth, licence-clean.
5. **Matched, not pasted**: white balance / exposure match, light wrap, contact shadow, gentle relight, matching
   grain, depth of field, composed framing with slow auto-reframing.
6. **Layouts per part of the video**: off · corner bubble · side presenter · full "in front of the screen" —
   from a hotkey while recording and per beat in `video.yaml`; calm transitions for `edit_style: calm`.

Non-goals (this branch): body tracking / gestures, 3D sets, multi-camera, lip-sync to the mascot.

## 2. Looks (named presets)

Each preset = layout + background (set or stage) + grade/light + framing. Same JSON drives the live engine and
the export compositor: `khordegir/assets/presenter/presets.json`.

| Preset id | Name | Layout | Background | Light / grade | For |
|---|---|---|---|---|---|
| `calm-study` | Calm study | full, presenter right third | procedural candlelit study (dark wood, shelves, candle bokeh, warm haze; desk-edge foreground) | warm key from the candle side (left), 3200 K tint, soft contrast, film grain 0.035, set DoF strong | Asho History / calm history |
| `library-window` | Library by window | full, presenter left third | procedural library: tall window light on the right, shelves, dust motes; foreground shelf edge | cool-daylight key from the window (right), warm fill, grain 0.03 | calm history (daytime chapters) |
| `modern-studio` | Modern studio | full or side | procedural clean studio: soft gradient wall, light panels, LED strip, plant silhouette | neutral 5000 K, crisp, grain 0.015 | English Convey |
| `slide` | In front of the slide | full, presenter right | the current slide/stage, depth-blurred (`stage-blur`) or sharp (`stage`) | match to the slide's mean colour, rim light, grain 0.02 | any explainer part |
| `corner-bubble` | Corner bubble | corner (PiP) | none (the stage stays fully visible) | soft drop shadow, subtle rim, round-rect or circle mask | default while presenting slides |

Backgrounds also accept `image:<file>` (still), `video:<file>` (loop), `color:#hex`, `set:<id>`.

## 3. Layouts

| Layout | What | Geometry (1920×1080 units) |
|---|---|---|
| `off` | no presenter (same as today's `presenter: hidden` for that beat) | — |
| `corner` | cutout or rounded-box bubble in a corner over the stage | `pos` tl/tr/bl/br, `size` 14–40 % of width, margin 36 px, optional shadow |
| `side` | presenter on the left/right ~38 % of the frame, stage scaled into the rest | stage box shrinks with an eased move; presenter on a set or a soft gradient panel |
| `full` | presenter stands in front of a chosen background (set / slide / image / video / blur) | framed on the rule of thirds, headroom ~9 %, eye line on the upper third |

Switching: Studio hotkeys while recording (`Alt+1` off · `Alt+2` corner · `Alt+3` side · `Alt+4` full · `Alt+5` cycle
looks), Camera panel buttons, and per beat in `video.yaml`:

```yaml
presenter_look: calm-study        # project default look (optional)
slides:
  - say: ...
    presenter: corner             # off | corner | side | full  (old visible/hidden still work)
  - say: ...
    presenter: full
    presenter_look: library-window
    presenter_bg: stage-blur      # stage | stage-blur | set:<id> | image:<f> | video:<f> | color:#hex
    presenter_pos: left           # left | right | center (full/side) · tl/tr/bl/br (corner)
```

Transitions: normal 0.6 s ease-in-out; `edit_style: calm` 1.6 s gentle ease (cross-dissolve of the background,
slow glide of the presenter, no scale pops, no whip moves). Auto-reframe in calm: time constant 3 s, dead-zone 4 %.

## 4. Pipeline

### 4.1 Live (browser / Electron, WebGL2)

```
camera (720p/1080p) ──► [segmenter: MediaPipe selfie (vendored, Apache-2.0), 256×144, CPU wasm, every frame or ½ in low power]
        │                                  │ low-res mask
        ▼                                  ▼
  [pass 1 KEY]  YCbCr distance to the calibrated clean plate (or a fitted wall model), shadow-aware
        ▼
  [pass 2 FUSE] alpha = max(key · gate(seg dilated), seg core)  → keeps white shirts, kills shadows / wall junk
        ▼
  [pass 3 REFINE] guided-filter-like edge snap at ½ res + choke/feather, upsampled
        ▼
  [pass 4 TEMPORAL] motion-adaptive EMA with the previous alpha (ping-pong FBO) → no edge flicker, no ghosting
        ▼
  [pass 5 COMPOSITE] unmix the wall colour out of edge pixels (de-halo/despill), WB/exposure match (wall = white
      reference), relight gradient + warmth, light wrap from the set, grain → premultiplied RGBA canvas
```

The person canvas sits inside the stage page (`live_ui/stage.html`) in a `#presenterLayer` above `#stage`, with
the set's background/mid layers below it and the foreground layer above it. Because it is inside the stage, the
tab capture (crop to `#stageBox`) and the desktop off-screen stage film it with no extra compositing; the Studio
canvas no longer draws a rectangular PiP when the cutout is on. "Stage blur" uses a GPU `backdrop-filter`.

Views: **Cutout** · **Before** (raw camera) · **Matte** (black/white alpha). One-click **Calibrate wall**: step out
of frame, the engine averages 20 frames into a clean plate (saved per project: `presenter/plate.png`).

Efficiency: nothing runs when the layout is `off`; segmentation at 256×144, refine at ½ res; Low-power preview →
segmentation every 2nd frame, 24 fps; stats readback (8×8 / 32×32) every 15 frames only.

### 4.2 Recording

Beside every take with the camera on: `<take>.camera.webm` (or `.mp4`) — the raw camera, high bitrate (VP9/H.264
~16–25 Mb/s at the camera's native size), and `<take>.presenter.json` — settings snapshot, plate reference, the
camera's start offset on the take clock, and the layout timeline `[{t, look, layout, bg, pos}]` (hotkey switches;
per-beat yaml layouts are re-derived from the beats sidecar at export).

### 4.3 Export (offline, numpy + onnxruntime)

`khordegir presenter composite <take>` and a Finish step `presenter` (after `visuals`, before `mux`) when slides
are re-rendered crisp:

1. decode the raw camera (ffmpeg pipe), align to the take clock;
2. matte per frame = MODNet portrait matting (ONNX, Apache-2.0, downloaded once to `~/.khordegir/models/`, sha256
   pinned) fused with the same white-wall key → guided filter at full res → temporal smoothing;
3. composite at 1920×1080 on the beat's background (crisp stage frame / set layers / image / video), same grade,
   light wrap, shadow, grain, framing as live;
4. chunked (10 s segments into the step's checkpoint dir) → resumable; progress through the jobs system;
5. no model / onnxruntime missing → falls back to key + guided filter ("live-quality matte"), logged.

## 5. Sets (virtual rooms)

Procedurally painted in numpy by `khordegir/presenter_sets.py` (deterministic seed, no third-party images →
licence-clean, original MIT work, logged in `LICENSES`). Each set has layers `bg.jpg` (far, pre-blurred for depth
of field), `mid.png` (props, alpha), optional `fg.png` (near foreground element, alpha, blurred), and `set.json`
(mean colour, key-light direction/colour, floor line, recommended presenter position, grain).

## 6. Phases

| # | Phase | Deliverable |
|---|---|---|
| 0 | Plan | this doc |
| 1 | Core config | `presenter_studio.py` (presets, layouts, per-beat timeline, yaml keys, calm timing, framing maths) + tests |
| 2 | Matte engine (Python) | `matting.py` (wall key, fusion, guided filter, temporal, de-halo) + synthetic footage generator + quality tests |
| 3 | Sets | `presenter_sets.py` + generated assets + LICENSES |
| 4 | Live engine | `live_ui/presenter/*.js` WebGL2 + vendored MediaPipe + stage layer + Camera panel + hotkeys + browser tests |
| 5 | Recording | raw camera + presenter sidecar (Studio + server endpoints; desktop native recorder) + tests |
| 6 | Export | HQ matting (MODNet ONNX), compositor, resumable Finish step + CLI + tests |
| 7 | Docs & shots | STUDIO-FEATURES "Camera & cutout", tips, screenshots/stills of every preset |
| 8 | PR & merge | PR into master, merge |

## 7. Test plan

* Synthetic footage (`khordegir/presenter_synth.py`): a person-like figure (head, hair fringe with fine strands,
  shoulders, a **white shirt** region, skin, dark jacket) moving slowly in front of an off-white wall with a
  vignette, sensor noise, and a **soft cast shadow** on the wall; exact ground-truth alpha per frame.
* Live path (headless Chromium, WebGL2 via SwiftShader): feed frames to the engine, read back alpha → IoU vs truth,
  mean abs error on edges, temporal flicker (mean |Δα| on a static subject).
* Export path (numpy): same metrics, plus the fused path with a simulated imperfect segmentation mask.
* Layout switching: `video.yaml` per-beat keys → timeline; calm vs normal transition times; old `presenter:
  hidden/visible` unchanged.
* Recording: `/live/rec/camera/*` writes `<take>.camera.webm` + `<take>.presenter.json`; recordings list ignores it.
* Finish: presenter step present only with a presenter sidecar; resumable; fallback without the model.
* Desktop: node tests if `desktop/` is touched (`npm run desktop:test`).

Targets: IoU ≥ 0.95 (key + fusion), white-shirt region recall ≥ 0.9 with fusion, edge flicker < 0.01 mean |Δα| on a
static subject, export ≥ live.

---

## Progress (running notes — update + push every phase)

| Phase | Status | Commit |
|---|---|---|
| 0 Plan | ✅ done | 6814138 |
| 1 Core config | ✅ done — `presenter_studio.py`, `assets/presenter/presets.json`, `tests/test_presenter_studio.py` (21 tests) | 098e00b |
| 2 Matte engine | ✅ done — `matting.py` (key, fusion, guided refine, temporal, de-halo, metrics), `presenter_synth.py`, `tests/test_presenter_matting.py` | c0f515b |
| 3 Sets | ✅ done — `presenter_sets.py`, `assets/presenter/sets/{calm-study,library-window,modern-studio}` (bg/mid/fg/set.json/thumb, ~270 KB each), LICENSES §15, `tests/test_presenter_sets.py` | 3f9defd |
| 4 Live engine | ✅ engine + stage layer + Camera panel + hotkeys working in headless Chromium; browser tests in phase 8a | 230ea1f |
| 5 Backdrops + export compositor | ✅ done — Black and Neutral backdrops (`sets/black`, `sets/neutral`; **Neutral is the default for the full layout**), dark-background edge tuning, `presenter_composite.py` (MODNet + wall key, resumable 10 s chunks), wall auto-learn fixes, `tests/test_presenter_backdrops.py` | bdd6ae6 |
| 5b Recording (server) | ✅ `Recorder.camera_start/stop` + `/live/rec/camera/start|stop`: `<take>.camera.webm|mp4` streamed through `/live/rec/append` with its own id, `<take>.presenter.json` (offset, settings, sorted layout timeline); recordings list ignores the camera file; an empty camera is dropped; `tests/test_presenter_recording.py` | c8f7ea3 |
| 6 Export job | ✅ Finish step `presenter` ("Cut out the presenter (high quality)") after `visuals`, before `mux`, only for single takes re-rendered crisp that have `<take>.presenter.json` + a camera file (cutout not switched off); resumable 10 s chunks in the step's checkpoint dir, cached on the sidecar + camera + slide content; progress through the jobs system; model missing → key matte, model error → retried with the live-quality matte, reason logged and in the result (`presenter.fallback`); `tests/test_presenter_export.py` | 5e0cc9a |
| 7a Browser tests | ✅ `tests/test_presenter_browser.py` (headless Chromium, SwiftShader WebGL2): live cutout on synthetic white-wall frames (IoU ≥ 0.95, white-shirt recall ≥ 0.9, < 1 % wall left), still-subject edge flicker < 0.01; Studio hotkeys Alt+1..4 layouts, Alt+5 cycles looks, Alt+0 toggles the cutout → server presenter state → stage layer. `desktop/` not touched, so no Node tests needed | 1b4d287 |
| 7 Docs & shots | ✅ STUDIO-FEATURES.md "Camera & cutout — Presenter Studio" (1ad67ed); before/after stills of all 7 looks + Camera panel screenshot in `shots/` (export compositor + MODNet on the licence-clean test frame `shots/src/`), edge fixes found on them + `tests/test_presenter_edges.py` | aa5af99 |
| 8 PR & merge | ✅ full suite in batches (see below), PR #84 → master | (merge commit in the PR) |

### Decisions & why

* **Cutout layer inside the stage page**, not the Studio canvas: the tab capture and the desktop off-screen stage
  both film the stage, so the presenter is in the take with zero extra copies; the preview is exactly the take.
* **MediaPipe selfie segmenter (Apache-2.0) live, MODNet (Apache-2.0) on export.** Robust Video Matting was
  rejected: GPL-3.0 weights in an MIT repo. MediaPipe wasm + the 250 KB model are vendored so it works offline.
* **The white wall is the white-balance reference**: the calibrated plate tells us the camera's colour cast, so the
  presenter is neutralised before the set's own light colour is applied.
* **Procedural sets** instead of downloaded photos: no licence risk, deterministic, any resolution, real depth layers.

### Known issues / next steps

* **Owner request (phase 5): "a neutral or black background, simple and natural."** Added two plain looks: `black`
  (near-black, very soft falloff, no props) and `neutral` (warm mid-grey seamless with a gentle vignette). Neutral is the
  default background whenever the layout is `full` and no look/bg is given; Black is one click away in the Camera panel.
  Dark backgrounds show any leftover white wall at the edge as a bright halo, so the de-halo/choke is stronger on dark
  sets (set.json `edge` tuning).
* Export uses the HQ cutout only when the slides are re-rendered crisp (the as-recorded picture already contains the live
  cutout filmed with the stage). Sessions (multi-part takes) keep the live cutout for now — each part has its own camera
  file; joining them is future work.
* **Edge fixes from the real-footage stills (phase 7):** (1) the export path un-mixed the wall twice (Matter.foreground
  and again in grade_person) → a black ring on dark hair / sweater edges on the Black set; now once, in
  `matting.unmix_edges`, which also takes the person's interior colour (pushed outward) where the un-mix leaves the colour
  range, α < ~0.5, or the pixel still looks like the wall (no white fringe). (2) Auto exposure brightened the face by
  +0.6 stop because a navy sweater pulled the mean down → capped so the brightest 1 % stays ≤ 0.9. (3) `place()` crashed
  (negative PIL box) on a fractional rect edge — hit by Calm study / Library / Modern studio framing.
* Still to do (live GPU engine): port the same edge-colour rule and highlight cap to `cutout-gl.js` (the live preview
  can still show a faint dark line on dark hair); the Camera panel's chips used undefined theme variables (dark text on
  dark chips in the light theme) — fixed to `--k-surface` / `--k-line-strong`.
* **Full test suite (2026-12-29, branch at aa5af99):** 1 121 tests in batches — everything passes except 7 failures that fail
  identically on current master (pre-existing, unrelated): `test_export_errors_visible` ×3 (sandbox `nice` permission,
  desktop main.js check, dialog), `test_playlists_publish::test_channel_yaml_defaults_and_rules_in_sync_with_principles`,
  `test_podcast_sound::test_room_tone_profile_lowers_the_noise_and_keeps_sync`,
  `test_publish_rules::test_congress_video_ships_with_zero_publish_warnings` (video dir not in the repo),
  `test_upload_only_mode` (timing). `test_voice_normalize::test_studio_normalize_preview_in_prefs_and_export` timed out
  once in the big batch and passed on re-run (flaky under load). The served 83-beat zero-console-error sweep passes on its own (182 s). The one-shot run was OOM-killed in the served deck sweep
  (stale `/tmp/pytest-of-*` filled the RAM-backed disk); batches after cleaning ran fine.
* Open follow-ups: port the edge-colour rule + highlight cap to the live GPU engine; HQ cutout for multi-part sessions;
  tune `segTrust` on a real recording of the owner.

* Phase 4 (live, WebGL2 in headless Chromium/SwiftShader): synthetic frames IoU 0.998, white-shirt recall 1.0, edge MAE
  0.045 — same quality as the numpy path. The person model runs in a **classic Web Worker** (MediaPipe's wasm loader
  needs importScripts, missing in module workers) so the stage animation never waits for it; main-thread fallback.
* The model only *gates* the key when it agrees with it (≥ 60 % of the keyed area): a model that finds only a head (the
  synthetic cartoon figure!) would otherwise cut the body away. It still fills holes. Tried gating always first — failed
  on synthetic footage, so a real person recording is needed to tune `segTrust` (owner).
* The person canvas fades with the GPU loop, not a CSS transition (a busy page delayed CSS transitions indefinitely).
* Presenter switches use their own long-poll feed (`/live/presenter/wait`), not the beat feed: putting them on the beat
  feed re-rendered the prompter and reset its scroll (tried first, reverted).

* Phase 2 numbers (640×360 synthetic, numpy): key+mask IoU 0.998, white-shirt recall 1.0 (key alone 0.0), edge MAE
  0.039, still-subject edge flicker 0.0014 (0.0037 without temporal), moving IoU ≥ 0.997, ~70 ms/frame on one CPU core.
* Fine single hair strands far from the head (coverage < 0.3) are lost by the live key — the price of removing wall
  shadows; the export pass uses MODNet's soft matte for hair.
* The guided filter is only applied where the alpha came from the mask (white shirt edges): on key edges it smeared
  the skin/hair boundary (tried first, reverted).

* Pushing: smart-HTTP `git push` from the sandbox breaks ("unexpected disconnect"), so commits are mirrored with the
  GitHub git-data API with identical SHAs (helper kept outside the repo). A normal `git push` works from any real machine.
* Hotkey rule (decided): a live switch holds until a later beat that sets its own presenter keys (beats without keys
  inherit), so one Alt+4 at the start of a part keeps him in front for the whole part.
