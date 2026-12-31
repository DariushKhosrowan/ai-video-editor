# Camera cutout — quality upgrade (branch `feature/camera-cutout-quality`)

Owner's ask (2026-12-30): appear on camera (above all in the Mazda Podcast) and look natural — no wall band round the
head, no stair-stepped edges, no ghosting hand; a "Blur background" and a "Dim & blur" look of his real room; a
background scan; Presenter polish; auto-framing; one Reset button.

## Resume here

* **Status (2026-12-31):** P0–P13 merged to `master` (commits table). P13 = speed without GPU stalls (worker GL copies
  measured against the CPU resize on the PC itself, one packed read-back for Best's classes, async stats read-backs,
  `copy · wait · … · draw` in the status line), the **colour guided filter** (no grey slivers between / along fingers or
  at the shoulder, Best's hair edge follows the picture), **colour decontamination** (no dark specks / bitten finger
  edges), brightness-adaptive eps and the hand detail pass on dim frames (dim-room hands). See "P13".
* **Next step:** a screenshot of the status line from his PC (Auto/Best, dim room): `person model Best (GPU) N ms
  (copy · wait · prep · model · post · face · detail · draw)` — the on-PC speed check still needs it (the sandbox has no
  GPU). If he still sees dark eyes: one frame of the raw camera (● recording raw camera) beside the composite. Then
  item 8, the **Personal model** (plan below, not started).
* **For the owner:** Person model **Auto** (Best on the RTX 3050) — nothing else to set; P13's new steps are on by
  default. **Re-scan the background** under the light you record with (Camera panel → Re-scan background).
  `docs/on-camera-guide.md`.
* **Verify:**
  ```bash
  cd khordegir-studio
  PY=/workspace/work/venv-cutout/bin/python   # any Python with numpy, scipy, pytest, Pillow, playwright (+ chromium), ai-edge-litert, onnxruntime
  export PLAYWRIGHT_BROWSERS_PATH=/workspace/work/pw-browsers
  $PY -m pytest -q tests/test_presenter_ml_matte.py tests/test_presenter_export_ml.py tests/test_presenter_export.py tests/test_presenter_camera_reset.py tests/test_presenter_p9_hands_lag.py tests/test_presenter_p10_dim_lag.py tests/test_presenter_p11_pocket.py tests/test_presenter_p12_face.py tests/test_presenter_p13_speed_edges.py
  npm run lint                                    # from the repo root
  ```
  (one file at a time if the 120-s command limit bites: `/workspace/work/perf/p13/tests.sh TAG REPO`, detached.)
  P13 harness: `/workspace/work/perf/p13/` — `gt.py` (ground truth + grey / dim / dark sets in `sets/`), `run_live.py`
  (real worker + engine, metrics → `out/live-*.json`), `gates.sh REPO TAG` (all gate runs → `out/gates-TAG.txt`),
  `colerr.sh` (edge colour on black), `band.py` (Dim & blur light band), `worker_bench.py` (worker ms by step, `--gpu
  force` = GPU delegate on SwiftShader), `engine_bench.py` (stage GPU cost), `montage.py`, `bg.sh` (detached runs).
  The P8–P12 harness folders (`p12`, `p11`, `p10`, `cutout-harness`) are gone from this sandbox.
* **Personal model (item 8) — plan, not started:**
  1. `python3 -m khordegir.cutout_teach` — records 2–3 min of the raw camera (Iriun 1280×720) while he talks, waves,
     raises both hands, turns his head, plus a fresh 5-s background scan; also under each light he records with.
  2. `cutout_train`: labels offline with the heavy teacher (BMV2 + the scan; frames whose scan check fails → MODNet +
     multiclass ensemble, the hand detail pass, the P11–P13 refinements), keeps frames whose teachers agree (IoU ≥ 0.97)
     as labels; fine-tunes a small student (MobileNetV3-LRASPP, 256×256, from the multiclass model's person head or
     ImageNet weights) on his RTX 3050 (PyTorch CUDA; ≈ 20–40 min) with augmentation (brightness 0.2–1.2×, warm/cool
     white balance, sensor noise, blur, flips, small crops); exports ONNX (opset 17, fp16) for the live worker
     (onnxruntime-web WebGL/WebGPU, vendored under `vendor/onnxruntime-web/`, no runtime network) and the export.
  3. `cutout_eval`: held-out frames (last 20 %) — IoU, hand-gap wall, edge error, face holes vs the current model; promote
     only if it beats it on all four; versions `Personal model vN` in `presenter/personal/`, `current` symlink, one-click
     roll-back.
  4. Docs with exact owner steps; then Studio buttons under Advanced → Person model ("Teach it my room").
* **Open decisions:** none blocking (see "Decisions").

## Diagnosis of the old pipeline (before this branch)

| | Live (Studio preview + what the take films) | Export ("Re-render slides crisp") |
|---|---|---|
| Where | `live_ui/presenter/cutout-gl.js` (WebGL2) in the stage page; Camera panel `camera-panel.js`, stage layer `presenter-layer.js` | `presenter_composite.py` + `matting.py` (numpy) |
| What decides alpha | a **room key**: white-wall YCbCr/brightness key against the calibrated (or auto-learned) plate, or the dark-room σ key. The person model only *gates* and *fills* it: `alpha = max(key · gate(dilated mask), eroded mask)` | MODNet (512 px) fused with the same wall key |
| Model | MediaPipe selfie segmenter **landscape, 256×144**, CPU wasm (worker), confidence mask | MODNet ONNX, downloaded at run time from Hugging Face (network!) |
| Resolution | key + refine at 640×360, matte bilinearly upsampled ×3 to the 1920×1080 output | full |

Why the owner sees a **grey band of wall** round head, shoulders and arms, **stair-steps** and a **ghosting hand**:

1. **The key, not the model, decides.** Any wall pixel the key calls "not wall" is kept wherever the *dilated* low-res
   mask passes the gate (`ss(0.04, 0.30, dil)` — a few % of confidence, dilated by up to 4.5 mask pixels ≈ 30 px at
   1080p). His room is not an even white wall (grey/beige wall with shelves, auto exposure brightening as he sits
   down, the stored calibration from different light), so the wall near him differs from the plate → keyed → the band.
   With "Wall tolerance"/"Shadow removal"/"Sensitivity" maxed, whole wall patches pass. The model gates only if it
   "agrees ≥ 60 %" with the key, else the gate is switched off entirely (`u_gate`), which is what happens on a busy room.
2. **Stair-steps:** the 256×144 mask is upsampled with bilinear filtering and then pushed through hard smoothsteps
   (`core`, `gate`) → its texels become 7.5×7.5 output-pixel blocks; the key is a hard 1-px transition at 640×360
   (×3 at output). The joint-bilateral snap runs only where alpha came from the mask, at processing size.
3. **Ghosting / tears on a moving hand:** "Stability" is an EMA on alpha whose motion test compares *the 3×3 luma at
   the processing size* with thresholds 0.015–0.06 (×3 in dark mode); at Stability 0.9 a hand moving across a
   similarly bright wall keeps 90 % of the old alpha → a smeared hand with holes. The mask from the worker is one or
   two frames old as well, and the gate uses the old mask on the new hand position.
4. **Sliders as foot-guns:** 14 expert sliders with no Reset to defaults that also clears the stored calibration
   (the existing "Reset to the look" kept the room plate and exposure lock).

## New pipeline

ML-first matte (default, "Person model" matte):

```
camera ─► person model (MediaPipe selfie, worker, square 256×256 by default since P8 · Fast 256×144 · multiclass "Best"
          on the GPU delegate); the worker returns the frame it saw, and THAT frame is composited (P8 sync)
       ─► FUSE: logit(mask) + background-scan evidence (noise-normalised difference to the scanned plate, re-lit with
          tracked exposure/white-balance gains) — the plate may REMOVE anywhere, may only ADD inside the model's band
          and only where its sure room still matches the scan (P8)
       ─► HAIR-AWARE BAND: the model's weak guesses (≤ 0.7) with nothing it is fairly sure of within ~11 processing px
          are pushed out (16 mask taps; a mural curl it half-took for hair) — real hair sits next to its sure head
       ─► COLOUR CHOKE (P8): a flat pixel in the model's unsure band whose colour matches its sure room nearby and none
          of its sure person nearby is pushed out (the blob between a raised hand and the head)
       ─► guided filter (He et al.) on the camera luma: coefficients at processing size, applied per output pixel on
          the full-resolution camera → hair-following, non-blocky edges
       ─► motion-aware temporal: per-pixel camera motion (frame difference) → no smoothing where anything moves
       ─► composite: slight feather, spill/halo suppression from the room colour beside the edge, light wrap,
          Presenter polish, background = set / slide / **blurred room** / **dim & blur room**
```

The old room key stays, selectable as Matte → "Room key (old)".

## Phases

- [x] P0 — diagnosis (this file)
- [x] P1 — evaluation harness + clips + old-pipeline baseline images (outside the repo: `/workspace/work/perf/cutout-harness`)
- [x] P2 — live ML matte (fusion, guided filter, motion-aware temporal) in cutout-gl.js
- [x] P3 — Blur background / Dim & blur looks (live), Presenter polish
- [x] P4 — Camera panel: Reset, Scan background flow, Advanced section, new controls; defaults per layout (Blur background for Full / calm)
- [x] P5 — export: vendored MODNet (pinned sha256), person-model matte + scan fusion + guided filter + temporal (`presenter_ml.py`), blur/dim looks, polish, engine choice, optional RVM
- [x] P6 — tests, comparison image, docs (STUDIO-FEATURES, `docs/on-camera-guide.md`), merge to master
- [x] P7 — edge polish: hair-aware band, edge colour guard on the person-model matte, dark-pixel motion in the temporal hold
- [x] P8 — hand gap and moving halo: matte/picture sync, stale-scan guard, square model by default, colour choke, shrink-only in motion
- [x] P9–P12 — hands / lag mode / pockets / face guard (sections below)
- [x] P13 — speed without GPU stalls, colour guided filter, colour decontamination, dim-room hands
- [ ] P14 — Personal model (plan in "Resume here")

### P7 — edge polish (what changed and why)

Seen in the comparison image (`/workspace/work/perf/cutout-compare.png`, real clip 8135343):

1. **Grey blob at the top-left of his hair (frame 13).** The person model itself gives a dark mural curl 0.4–0.7 — no
   guided filter can undo that. Fix (`FS_MLFUSE` / `presenter_ml.far_guess`, param `bandTight`, default 1): where the
   model's confidence is a weak guess (0.04…0.7), count how many of 16 taps (8 directions × 5 and 11 processing px at
   640 wide) land on something it is fairly sure of (≥ 0.65…0.85); with none, the logit drops by up to 3. Real hair and a
   sleeve the model gives ~0.7 have sure pixels within reach, the curl ~25 px out does not. Only the weak-guess band is
   computed (a few % of the frame; ~2.5 ms a frame in the export).
   *Tried and dropped:* a colour test against the model's sure room / person nearby (nearest-sample colour distance).
   It also removed the curl, but thinned every edge by about a pixel on the grey-room clip (live IoU 0.9862 → 0.9854,
   edge error 0.088 → 0.092) and showed nothing more on the real frames.
2. **Dark sliver beside the wrist (frame 8).** Not the matte: the composite's edge colour guard ("brighter than the
   person just inside = wall residue") repainted the white cuff, at alpha ≈ 0.97, with his dark wrist colour. On the
   person-model matte the guard's "brighter" test now applies to the soft tail only (fades out over alpha 0.5…0.8);
   the room key keeps the old rule (its hard key leaves wall at alpha 1). Export: `presenter_integrate.edge_extend(ml=True)`.
3. **Temporal hold on dark pixels.** The motion test compares luma, and a dark sleeve over a dark room moves by small
   steps: the motion is now weighted up to 3× on dark pixels (luma < 0.05 full, fading out by 0.3), JS and Python.
4. **Right shoulder / sleeve edge.** Less jagged as a side effect of 1 and 2 (the sliver and a sofa-coloured notch are
   gone); the remaining roughness is the cream sleeve against the near-identical beige wall, which neither the model nor
   the guided filter can separate without a background scan.

| Harness (live engine, grey-room clip 32 frames) | before (daeee2a) | after (P7) |
|---|---|---|
| no scan: IoU / edge error / wall kept / ghost | 0.9862 / 0.0884 / 0 % / 0.0139 | 0.9862 / 0.0885 / 0 % / 0.0138 |
| with scan: IoU / edge error / wall kept / ghost | 0.9873 / 0.0866 / 0 % / 0.0023 | 0.9873 / 0.0865 / 0 % / 0.0023 |
| export path (Python), no scan: IoU / ghost | 0.9875 / 0.0172 | 0.9876 / 0.0171 |

Live cost: no change measurable in the harness (SwiftShader ~800 ms a 1280×720 frame before and after; the band adds
16 mask taps on the weak-guess pixels only). Export: +~2.5 ms a frame on the matte step (~65 ms).

### P8 — hand gap and moving halo (what was wrong, what changed)

The owner's frames (Iriun 1280×720, look *Dark studio – warm lamp* / *Dark studio*, "room calibrated"): (1) holding an
open hand up beside his face in front of a bright white/grey wall, a large light-grey wall patch is kept between the
hand and his head and along the fingers; (2) moving, a thick (≈10–20 px) light-grey wall halo outlines his head, ear and
the whole hand, wall between the fingers, a jagged edge outside it. Google Meet cuts the same pose cleanly (the target).

**Causes (each reproduced in the harness):**

1. **The mask was older than the picture** (the moving halo). The person model runs in a worker: `segmenter.js` sent
   frame *N* and returned the newest finished mask (frame *N−1* or *N−2*), and the stage processed the **current** video
   frame with it. A hand moving 20–30 px a frame then carries a band of wall exactly as wide as the motion. Reproduced
   with `run_live.py --lag 1` on a fast lateral move (`hand-gap-move`, ≤ 27 px a frame): halo 4.3 px averaged over his
   whole outline (6.0 px with a stale scan), IoU 0.859.
2. **A stale scan ADDED the wall.** The fusion let the scan *add* him wherever the camera differs from the plate inside
   the model's (dilated) band. A scan from another room / camera / light differs from the wall everywhere, so the
   model's uncertain blob between hand and head became solid "him". The old stale check (`_plateStats`) needed ≥ 40
   room cells far from him and 6 votes — with him filling a 720p frame it never fired.
3. **The 256×144 model fuses fingers and the hand–head gap into one blob** at ≈1.0 confidence (not a weak guess, so
   the P7 hair band could not touch it). The square 256×256 model (vendored since P4, "Balanced") has 1.8× the rows on
   a 16:9 frame and separates them (Python export, same clip: gap kept 0.279 → 0.047). A person-ROI crop gave nothing
   here: he already fills the frame, so the crop is the whole frame.
4. The temporal hold was not the cause (it already takes the new value where the picture moves), but it could still
   keep the old value where the motion is slight — now it may only shrink there.

**Changes (live `cutout-gl.js` / `segmenter.js` / `presenter-layer.js` / `camera-panel.js`, export `presenter_ml.py`):**

* **Sync** — the worker hands back the full-resolution `ImageBitmap` of the frame it segmented with the mask; the stage
  and the panel preview composite **that** frame. A tick with no new mask re-composites the last processed frame (never
  the newer video frame). The picture is one model run behind the camera (~10–25 ms). Test:
  `test_mask_comes_back_with_the_frame_it_was_made_from` (a stand-in worker 30 ms behind a camera moving every 8 ms).
* **Stale scan guard** — (a) per pixel: the scan may add only where the 8 taps ~18 px round it that the model is sure
  are room still match the scan (`plate_agree`); no sure room in reach → the frame-wide agreement; (b) frame-wide: 12
  room cells are enough for a verdict, and an exposure / white-balance drift beyond 1.6× counts as stale; (c) camera:
  a scan now saves `presenter/plate.json` (`{cam: {label, w, h}}`, `POST /live/presenter/plate-meta`), every stage
  compares it with its camera and ignores a scan from another camera or size at once. The panel then says
  "⚠ Background scan out of date — re-scan (…)" and the status line "background scan out of date — re-scan" instead
  of "room calibrated". An old scan without `plate.json` is judged by (a) and (b).
* **Square model by default** (`presets.json` matte.model, `segWanted`, the export's `seg_model`); Low power and
  Advanced → Person model → *Fast* keep the landscape one.
* **Colour choke** (`colorChoke`, default 1): in the model's unsure band (0.03…0.985) a **flat** pixel whose colour
  matches the room the model is sure of nearby (< 0.04, 32 taps up to 60 px) and none of the person it is sure of
  nearby (> 0.96) loses up to 7 logits. Edge pixels (luma step > 0.025 over 4 px) are left to the guided filter, so
  real edges are not thinned (the P7 nearest-colour test without the flat gate cost 0.0008 IoU).
* **Shrink only in motion** — where the picture moves (frame difference ≥ 0.012…0.03): no dilated scan band, and the
  temporal hold takes `min(held, new)`.

| Harness (live engine, SwiftShader) | P7 (777e633, landscape, worker lag 1) | P8 (square, synced) |
|---|---|---|
| hand gap, no scan: IoU / gap kept / halo px | 0.9766 / 28.8 % / 0.50 | 0.9850 / 3.4 % / 0.03 |
| hand gap, stale scan (another room): IoU / gap kept / halo px | 0.9691 / 22.6 % / 0.40 | 0.9856 / 1.1 % / 0.02 |
| hand gap, fresh scan: IoU / gap kept | 0.9813 / 10.8 % | 0.9879 / 0.0 % |
| fast move, no scan: IoU / halo px / ghost | 0.8588 / 4.31 / 0.743 | 0.9830 / 0.02 / 0.017 |
| fast move, stale scan: IoU / halo px / ghost | 0.8636 / 5.96 / 0.760 | 0.9830 / 0.003 / 0.005 |
| grey-room clip, no scan, landscape model: IoU / edge / wall kept / ghost | 0.9862 / 0.0885 / 0 % / 0.0138 | 0.9864 / 0.0884 / 0 % / 0.0122 |
| grey-room clip, no scan, square model (new default) | — | 0.9841 / 0.0961 / 0 % / 0.0186 |
| grey-room clip, with scan, square model | — | 0.9868 / 0.0889 / 0 % / 0.0034 |

"gap kept" = room pixels inside the closing (28 px) of his true outline — the gap between hand and head and between
the fingers — kept > 0.3; "halo px" = room kept > 0.5 within 40 px of him per pixel of his outline (1280 px). The P7
moving rows use `--lag 1` (the worker's one-frame-old mask, as the owner had it). On the grey-room clip the engine
changes alone are neutral (landscape row); the square model is ≈1 px tighter at the shoulder there (IoU −0.002) —
the price of separating fingers. Cost: the square model is ≈1.8× the landscape one (Python LiteRT median 16.6 vs
9.0 ms; on his laptop ≈ 16–25 ms instead of 8.8–13.8 ms, in the worker, so the frame rate holds); the colour choke and
scan guard add a few texture taps on band pixels only (not measurable in SwiftShader); export matte +~5 %.

*Tried and dropped:* a person-ROI crop (previous matte's box, padded) before the model — identical numbers on this
framing (he fills the frame); a colour choke on the model's sure core (≥ 0.985) — it cannot tell a white shirt on a
white wall from wall between the fingers (both "look like the room and like his sure pixels"); a lower `mlLo` for the
square model (+0.0003 IoU, not worth a second set of defaults).

### P9 — hands, low light and latency (what was wrong, what changed)

**Causes.** (1) The live loop waited an extra tick: a camera frame was copied, segmented, and only composited on the
next animation frame, so the picture ran ~35–58 ms behind the camera and dropped every other frame once the model
took >1 frame. (2) The square/landscape models are coarse on fingers; in dim rooms the low-light lift pushed the
room into the hand edge (dark bites, wall between fingers). (3) Export used the multiclass LiteRT model with the
wrong input range / no softmax.

**Changes.** Each camera frame goes to the worker on `requestVideoFrameCallback` and is composited the moment its
mask lands (one transfer, no extra copy). *Best* (multiclass, GPU) is the default on a real GPU, plus a **hand detail
pass** (second model run on a crop round the raised hand) and small islands dropped. Gentler low-light lift for
multiclass, un-mix floor (no dark bites on soft finger edges), "Dim & blur" light band (room taken out of edge
pixels + soft-tail choke). **Lag mode** when the model is slower than the camera: newest frame + last mask, choked in
motion. Export: multiclass [-1,1]+softmax fix, always Best, hand detail + islands in Python, BMV2 (MIT) as first
engine with a fresh scan and a per-frame light-change guard → fallback; room unmix/choke parity.

| Latency (harness, 28 fps camera) | P8 camera→picture (mean / p95 / frames shown) | P9 |
|---|---|---|
| model 12 ms | 52.5 / 66.7 ms / 100 % | 16.0 / 18.7 ms / 100 % |
| **model 17.9 ms** (Best on the owner's GPU) | **52.8 / 65.4 ms** — 34.9 ms over the model | **21.3 / 21.5 ms** — 3.4 ms over |
| model 30 ms | 87.9 / 103 ms / 50 % (57.9 ms over) | 33.6 / 34.4 ms / 100 % |
| model 45 ms (slow computer) | 87.9 / 104.6 ms / 50 % | 69.8 / 85.4 ms / 70 % |

| Quality (live engine) | P8 (Balanced, square) | P9 (Best, multiclass) |
|---|---|---|
| bright, raised hand: IoU / gap kept / hand edge | 0.9743 / 3.1 % / 22.6 | 0.9940 / 0.01 % / 8.1 |
| dim warm room: IoU / gap kept / hand edge | 0.9743 / 10.3 % / 33.3 | 0.9792 / 3.0 % / 30.2 |
| dark face: IoU / gap kept | 0.9674 / 11.1 % | 0.9695 / 9.7 % |
| fist, dark: IoU / gap kept | 0.9702 / 9.3 % | 0.9719 / 8.3 % |
| fist, bright: IoU / gap kept | 0.9656 / 1.8 % | 0.9933 / 0.01 % |
| dim-room blur halo | 4.92 | 0.15 |
| fast move: halo px / ghost (gate ≤0.1 / ≤0.02) | — | 0.003 / 0.003 (square 0.024 / 0.017) ✔ |
| hand-gap clip: IoU / gap kept | 0.9850 / 3.4 % | 0.9822 / 0 % (square 0.9850 / 3.4 %) |
| grey-room clip: IoU / ghost (gate ≥0.984) | 0.9864 / 0.0122 | **0.9810 / 0.0205 ✘** (square 0.9841 / 0.0186 ✔) |
| lag mode, fast move (model 1 frame late) | no lag mode: IoU 0.855, ghost 0.53, halo 2.7 px | **IoU 0.807, person lost 77.6 % ✘**, ghost 0.11, halo 0.26 px |

**Open problem:** hands in dim / dark rooms are still weak (dim-warm hand edge 30, dark fist/face gap kept 8–10 %);
lag mode over-chokes; multiclass grey-room edge just under the gate. **Next idea:** guided-filter `eps` following scene
brightness (larger eps in the dark so the filter stops following sensor noise, smaller in bright light), and a much
softer lag-mode choke scaled by measured motion. Harness: `/workspace/work/perf/p9/` (`final.sh`, `runset.sh`,
`run9.py`; results in `out/final.txt`, `out/fin-*.txt`, `out/latency.txt`).

### P10 — slow-computer mode, dim-room hands, default model (what was wrong, what changed)

**Causes.** (1) Lag mode (the model slower than the camera: newest frame + last mask) choked the matte wherever the
picture moved — the inside of a moving body too, so 78 % of a waving presenter vanished. (2) The P9 hand detail pass
could cut holes inside a sure forearm (a dark watch / sleeve the crop model read as room): grey-room IoU of *Best*
0.981. (3) In a dim room the multiclass model gives the whole wall 0.04–0.15 "person", never the < 0.04 that the
colour choke counts as sure room — so in the dark the colour tests never ran and the wall between fingers, hand and
head stayed.

**Changes.**
* **Lag mode, motion-compensated** (`FS_FLOW`): block matching at a quarter of the processing size (5×5 luma blocks,
  ±15 px in 3-px steps, bias to "no move", flat blocks stay put) finds where each part of the picture was in the last
  frame; the stale mask is read there. A remaining choke works only along the old mask's edge and only on pixels
  whose colour matches the sure room more than the sure person (taps where the picture changed are ignored). Runs
  only in lag mode (half-float targets); `lagFlow: 0` turns it off.
* **Hand detail pass floor** (`capR`, `presenter_ml.merge_roi`): the crop's mask may not cut below the full mask where
  that is sure (≥ 0.8…0.95) 2.5 texels all round.
* **Mask floor** (`KhCutout.maskFloor`, `presenter_ml.mask_floor`): the mask's 15th percentile (≤ 0.2) is the room's
  level; the colour choke and the new colour key count "sure room" from it (the mask itself is not stretched — that
  tightened every finger edge).
* **Colour key** (`colorKey`, default 1; `presenter_ml.color_key`): in the model's unsure band a pixel whose colour is
  clearly nearer the sure room nearby than any sure part of him is room, and the other way round; mixed edge pixels
  and dark-shirt-on-dark-wall get no say.
* **Default model: Auto = Balanced** (square). *Best* stayed 0.0007 under the grey-room gate after two attempts, so
  per the stop rule it is opt-in (Advanced → Person model → Best). Export still always runs Best.
* Tried and dropped: a hand detail pass on dim frames with the crop denoised + levelled on its own (the crop model
  then drew a fat halo round the fingers: gap kept 9.7 → 16 %); guided-filter eps 0.0003 / radius 7 in the dark
  (no change: the 256-texel mask, not the filter, is the limit).

| Live engine (harness) | P9 | P10 |
|---|---|---|
| **Balanced** bright hand: IoU / gap kept / hand edge | 0.9743 / 3.1 % / 22.6 | 0.9790 / 1.2 % / 19.2 |
| Balanced dim warm: IoU / gap kept / hand edge | 0.9743 / 10.3 % / 33.3 | 0.9773 / 7.4 % / 30.7 |
| Balanced dark face: IoU / gap kept / notches | 0.9674 / 11.1 % / 7.6 % | 0.9690 / 10.8 % / 6.7 % |
| Balanced fist bright / dark: IoU | 0.9656 / 0.9702 | 0.9698 / 0.9716 |
| Balanced Dim & blur light band | +3.19 % | +1.58 % |
| Balanced grey room: IoU / ghost (gate ≥0.984 / ≤0.02) | 0.9841 / 0.0186 | **0.9847 / 0.0103 ✔** |
| Balanced fast move: halo px / ghost | 0.024 / 0.017 | 0.0003 / 0.0054 ✔ |
| **Best** dim warm: IoU / gap kept / hand edge | 0.9792 / 3.0 % / 30.2 | 0.9835 / 1.1 % / 25.5 |
| Best dark face: IoU / gap kept / notches | 0.9695 / 9.7 % / 15.8 % | 0.9712 / 9.5 % / 15.3 % |
| Best grey room: IoU / ghost | 0.9810 / 0.0205 ✘ | 0.9833 / 0.0102 (IoU still ✘ → opt-in) |
| **Lag mode** Best: IoU / person lost / ghost / halo | 0.807 / 77.6 % / 0.11 / 0.26 px | **0.962 / 1.5 % / 0.012 / 0.093 px** |
| Lag mode Balanced: IoU / person lost / ghost / halo | — | 0.978 / 0.6 % / 0.018 / 0.128 px |

**Still imperfect:** dark-room fingers (notches 15 % Best / 19 % Balanced in the dim warm room, gap kept ~10 % in
the dark face-lit room) — the full-frame 256-texel mask is the limit there and the detail pass is off on lifted
frames; lag-mode halo for Balanced 0.13 px (gate 0.1, normal mode 0.0003). Harness: `/workspace/work/perf/p10/`
(`final.sh`, `runset10.sh`, `run10.py` with `--noroi` / `--nodarkroi`, `lag.sh`, `gr.sh`, `one.sh`; results
`out/final.txt`, `out/fin-*.txt`).

### P11 — enclosed wall pockets between the hand and the face (what was wrong, what changed)

**Owner's frame (2026-12-31).** Modern studio, Balanced, "background scan out of date". An open hand in front of his
chin: a grey patch of his real wall stayed in the pocket closed in by the index finger, the thumb side and his cheek /
beard, with dark specks and ragged bits along the finger edges next to it.

**Cause.** The person model (256-texel mask over the frame) fills a small patch of wall that his hand and his face
close in on at ≈ 1.0 — it is SURE there. Every edge test downstream (colour choke, colour key, hair band) works only in
the model's unsure band, and with no valid scan nothing else touches a sure pixel, so the wall stayed. Its blurred rim
(finger edges mixed with the wall) became the grey haze and dark specks.

**Change — the pockets pass** (`KhHandRoi.pockets` in `hand-roi.js`, mirror `presenter_ml.pockets`; run in both
segmenter paths — main thread and worker — and in the export's `MediaPipeModel`, for every model), at the model's size
on the model's own copy of the frame (3×3-mean colours):
* *candidates*: cells the model calls him (≥ 0.5) whose colour is within 0.07 of the mean colour of the room the model
  is sure of (≤ floor + 0.04) in blocks of ≈ 40 camera px, ±4 blocks (≈ 160 px) round it;
* a connected patch of candidates opens (mask → the room's level) only when it is 12…4 % of the frame's cells, ≥ 75 %
  of its border is him (not the room), ≥ 30 % of that border is skin, he has skin or his dark beard on **both** sides
  of it (left and right, or above and below, each ≥ 1/5 of the border), ≥ 60 % of his colours round it (probed 3 cells
  out — the cell next to the patch is a mix) differ from the patch by > 0.1, the patch matches the room by ≤ 0.06 on
  average, and it is not dark (luma ≥ 0.2: hair, eyebrows, a wristband between skin match a dark wall);
* on a lifted (dark) frame it must be bigger (≥ 16 cells) and match closer (≤ 0.035): a shadowed forearm matched the
  lifted wall;
* *rim* (2 rounds): a cell of him next to an opened patch whose colour is nearer the patch than his own colour 3 cells
  further out opens too — the blurred finger edge mixed with the wall (the grey haze / dark specks beside it).
* Guards found on the harness: a grey shirt under the hand is one big patch bordered by shirt (stays); gaps in curly
  hair and a sleeve edge in the grey room are bordered by hair / the room (stay); in the dark face-lit clip the
  forehead hair, eyebrows, the wristband and a shadowed forearm stay (dark / lifted rules).
* With Best the multiclass classes decide instead of colour: a patch mostly bordered by his hair class is a gap in
  his hair (left), and the two sides count only his skin / face / hair classes (a watch between hand and sleeve has
  clothes on one side).
* **Best's cut at 0.4** (`cutout-gl.js` `maskModel`, `presenter_ml.MODEL_CUT`; segmenter results carry `model`): the
  grey room's misses with Best were its curly-hair edge, which the multiclass model gives 0.4…0.5. Attempt 1 (hair
  band off) 0.9836; attempt 2 (cut 0.4) 0.9852 (0.9851 in the final run) with every other Best gate held → Auto = Best on a real GPU again.
* Cost of the pockets pass: 29 ms → ≈ 3 ms a frame on the sandbox's slow CPU after optimising (separable colour mean,
  per-block room-colour lists built on demand and deduplicated, squared distances, frontier-only rim, reused buffers).
  In the browser harness (main thread, CPU, busy sandbox) the person-model step measured 33.1 → 37.1 ms with the pass
  on (+4.0 ms, A/B on the same clip, 2 runs each) — there the model step itself is 33 ms; scaled to the owner's
  13.6 ms model step that is ≈ +1.6 ms, inside the +3 ms budget, but it is not measured on his PC yet (Left / ideas).
* Dropped: the first rule set opened gaps in curly hair, sleeve edges (grey room 0.9847 → 0.9815) and, in the dark
  face-lit room, hair, eyebrows, a wristband and a shadowed forearm (−0.003 IoU) — all fixed by the rules above.

The owner frame was a screenshot of the composite, so the harness rebuilt a camera frame from it: his matte kept, the
virtual set replaced by a grey wall like his (the pocket's own grey). Before | after: `/workspace/work/perf/cutout-p11.png`.

| Live engine (harness) | P10 | P11 |
|---|---|---|
| Owner frame, pocket opened (Balanced / Best) | no / no | yes / yes (small grey remnant low between two fingers with Best) |
| Balanced bright hand: IoU / gap kept | 0.9790 / 1.2 % | 0.9794 / 0.4 % |
| Balanced dim warm: IoU / gap kept | 0.9773 / 7.4 % | 0.9784 / 4.4 % |
| Balanced dark face: IoU / gap kept / notches | 0.9690 / 10.8 % / 6.7 % | 0.9694 / 10.0 % / 6.7 % |
| Balanced fist dark / bright: IoU | 0.9716 / 0.9698 | 0.9716 / 0.9686 |
| Balanced Dim & blur light band | +1.58 % | +1.09 % |
| Balanced grey room: IoU / ghost | 0.9847 / 0.0103 | 0.9847 / 0.0103 ✔ |
| Balanced fast move: IoU / halo px / ghost | 0.9858 / 0.0003 / 0.0054 | 0.9866 / 0.0 / 0.0044 ✔ |
| Balanced hand gap wall: IoU / gap kept | 0.9881 / 0.22 % | 0.9886 / 0.16 % |
| Lag mode Balanced: person lost / ghost / halo | 0.6 % / 0.018 / 0.128 px | 0.57 % / 0.0175 / 0.127 px |
| **Best** grey room: IoU / ghost (gate ≥ 0.984 / ≤ 0.02) | 0.9833 ✘ / 0.0102 | **0.9851 ✔ / 0.0111** |
| Best fast move: IoU / halo px / ghost | 0.9834 / 0.0 / 0.0011 | 0.9836 / 0.0 / 0.0016 ✔ |
| Best hand gap wall: IoU | 0.9865 | 0.9869 |
| Lag mode Best: person lost / ghost / halo | 1.5 % / 0.012 / 0.093 px | 1.4 % / 0.0126 / 0.095 px ✔ |
| Best bright hand: IoU / hand edge | 0.9957 / 7.0 | 0.9948 / 7.9 |
| Best dim warm: IoU / gap kept / notches | 0.9835 / 1.1 % / 18.9 % | 0.9852 / 1.6 % / 15.3 % |
| Best dark face: IoU / gap kept / notches | 0.9712 / 9.5 % / 15.3 % | 0.9716 / 12.3 % / 8.8 % |
| Best fist dark / bright: IoU | 0.9726 / 0.9945 | 0.9730 / 0.9938 |

**Still imperfect:** a small grey remnant low between two fingers with Best on the owner frame (its mask there is
unsure, < 0.5, so it is not a "sure pocket"); dark-room gaps with Best (12 %); Balanced lag-mode halo 0.13 px.

### P12 — his eyes, the wrist hole and the slow Best (what was wrong, what changed)

**Owner's frames (2026-12-31, his PC, P11 master, Calm study, dim room, Balanced, scan out of date).** Both eyes
see-through / dark (eye whites and iris gone, like sunken sockets) — with the hand raised and with no hand at all; a
black ragged hole where his watch meets the sleeve; a doubled, smeared hand; status "person model Balanced (GPU)
34.8 ms · camera→picture 67 ms · Best was 79 ms a frame here → Balanced" (Best ran ≈ 18 ms there before).

**Cause — eyes.** Every step that opens "room-coloured" patches can take an eye in a dim room with a light grey wall:
the eye whites (and a shadowed socket) have the wall's colour, and at the model's size an eye is exactly what the P11
pockets pass looks for (a small wall-coloured patch with skin on both sides — the synthetic test face loses 70 % of
its eyes to it); and where the dim room leaves the model < 0.99 on his face, the colour choke / colour key in the GL
matte compare the eye with the wall nearby. Nothing protected the inside of the face. (Not reproduced from the
owner's screenshots themselves — they are composites; the harness's dim owner frame keeps its eyes before and after.)

**Change — the face guard** (JS `hand-roi.js` `faceOval` / `faceGuard` / `faceCrop`, segmenter worker + main thread,
`cutout-gl.js` `u_faceOv`; Python `presenter_ml.face_oval` / `face_guard` / `face_floor` / `FaceFinder`, export via
`MediaPipeModel` + `presenter_composite`):
* a face detector — **BlazeFace short range**, vendored (`vendor/mediapipe/blaze_face_short_range.tflite`, Apache-2.0,
  sha256 in MODELS.md, 230 kB) — on a 128×128 square crop (side = frame height) round the top of the last mask, every
  4th frame, on the CPU; in the worker it runs **after** the result is posted (off the camera→picture path). The
  export runs the same model on the LiteRT interpreter (decoded with its 896 SSD anchors).
* the **face oval**: centred between the eyes and the mouth across, on the box down; rx = 0.36 × box width, ry = 0.5 ×
  box height — eyes, brows, nose, mouth, not the cheeks' outer edge (the P11 hand pocket beside the cheek still opens);
* the mask is 1 inside the oval **where the model said him** (≥ 0.5 in the cell and its 8 neighbours, read before
  the pockets pass) — first try set the whole oval and a turned head's oval reached past his profile onto the wall
  (fast-move IoU 0.9865 → 0.9675, ghost 0.004 → 0.105); with the mask at 1 the colour choke / key / plate removal
  are off there;
* the composite keeps alpha ≥ the oval × smoothstep(0.6, 0.9, guarded mask) and no edge colour step (un-mix guard)
  inside it; in lag mode only where the motion-choked matte still has him (else it held his head where it was a
  frame ago: lag ghost 0.018 → 0.106).

**Wrist hole.** A dark probe counted as a "side" of a pocket (meant for his beard), so a wall-coloured watch face
between his hand (skin) and a dark sleeve was a pocket → opened. Now a dark side counts only within 1.9× the face
oval (no face found: never). Test: `test_watch_between_hand_and_dark_sleeve_stays`.

**Speed.** What made "Best was 79 ms": the step-down read a running average (0.8 / 0.2) that one spike (a GC, a
shader compile, a slow detail-pass frame) pushes over 30 ms for good. Now:
* the step-down needs the **median of the last 45 frames** > 30 ms (after 90 frames);
* the **hand detail pass** (a second model run on the hand crop, the costliest optional step) switches itself off
  when its median over 15 runs is > 8 ms — Best without it, not Balanced; the status line says "hand detail off (slow)";
* Best's pockets pass runs only with body skin (a hand / arm) outside the face in the picture, and the hair class
  and the frame colours are read back from the GPU / canvas only when it runs;
* the status line shows the model step **by part**: `person model Best (GPU) 18 ms (prep 2 · model 13 · post 1 ·
  face 1 · detail 3)` (face = the detector's last run, off the latency path in the worker) — the next screenshot from
  his PC says which part is slow.
* Not measured on his PC (no GPU here). In the sandbox (CPU, main thread) the face detector is ≈ 20 ms a run
  (≈ the square model's time here) every 4th frame; on his CPU ≈ 1–3 ms a run, ≈ 0.5 ms a frame on average, off the
  latency path in the worker. The post step (islands + pockets + guard) 2.4–3.8 ms here, as in P11.

| Live engine (harness) | P11 | P12 |
|---|---|---|
| Synthetic face, eye whites = wall colour: eye cells opened (pockets) | 70 % | 0 % (alpha 1) |
| Watch between hand and dark sleeve: opened | yes | no |
| **Balanced** grey room: IoU / ghost (gate ≥ 0.984) | 0.9847 / 0.0103 | **0.9848 ✔** / 0.0103 |
| **Best** grey room: IoU / ghost (gate ≥ 0.984) | 0.9851 / 0.0111 | **0.9851 ✔** / 0.0111 |
| Balanced fast move: IoU / halo px / ghost | 0.9866 / 0.0 / 0.0044 | 0.9865 / 0.0002 / 0.0044 ✔ |
| Best fast move: IoU / halo px / ghost | 0.9836 / 0.0 / 0.0016 | 0.9836 / 0.0 / 0.0016 ✔ |
| Lag mode Balanced: person lost / ghost / halo | 0.57 % / 0.0175 / 0.127 px | 0.57 % / 0.0175 / 0.128 px ✔ |
| Lag mode Best: person lost / ghost / halo | 1.4 % / 0.0126 / 0.095 px | 1.37 % / 0.0126 / 0.095 px ✔ |
| Hand gap wall: IoU Balanced / Best | 0.9886 / 0.9869 | 0.9885 / 0.9869 |
| Balanced bright / dim warm / dark face: IoU | 0.9794 / 0.9784 / 0.9694 | 0.9794 / 0.9782 / 0.9694 |
| Balanced dim warm: gap kept | 4.4 % | 5.1 % |
| Best bright / dim warm / dark face: IoU | 0.9948 / 0.9852 / 0.9716 | 0.9948 / 0.9852 / 0.9716 |
| Balanced Dim & blur light band | +1.09 % | +1.09 % |
| Owner frame (P11 montage): pocket opened Balanced / Best | yes / yes | yes / yes (unchanged) |

Comparison image (owner hand-over-chin frame, P11 | P12): `/workspace/work/perf/cutout-p12.png` — the same on that
(well-lit) frame; the face guard is for dim rooms. Harness: `/workspace/work/perf/p12/` — `final12.sh` (all gates →
`out/final.txt`, `out/fin-*.txt`, `out/tests.log`), `post.sh` (lag gate + owner frame + worker smoke),
`smoke_worker.py` (the worker path: face oval, steps), `owner12.sh` + `montage.py`, `run12.py` (passes `face` to the
engine), dim owner frames `owner/dim`, `owner/dimw`.

**Still imperfect / not done in P12:** the owner's eye holes were not reproduced from his screenshots (composites)
— the guard covers every cause that cuts the matte inside the face, but if a frame's eyes are dark in the camera
itself it cannot help; a face turned past ≈ 60° (no detection) has no guard; the speed numbers on his RTX 3050 are not
measured here — the new status-line split says which step is slow; Balanced dim-warm gap kept 4.4 → 5.1 %. The
earlier P12 edge goals (finger slivers, colour decontamination of finger edges, Best's blocky hair edge) were set
aside for this urgent pass.

### P13 — speed without GPU stalls, clean finger / shoulder edges, dim-room hands (what was wrong, what changed)

**Harness rebuilt.** The P8–P12 harness folders and venv were gone from the sandbox, so P13 has its own (outside the
repo, `/workspace/work/perf/p13/`): Pexels 4586958 (a man waving on a seamless backdrop) → ground truth from BMV2 with an
estimated clean plate (`gt.py`), composited over a synthetic **grey room** (`grey`), a **dim warm room** (`dim`, ×0.3 +
sensor noise) and a **dark room lit on his face** (`dark`); `run_live.py` runs the REAL segmenter worker (MediaPipe,
CPU in the sandbox) + `KhCutout` (640×360) per frame and scores the full-resolution matte view. Numbers are not
comparable with the P8–P12 tables (other clip, other metric code): every row below is P12 master (`daeeb91`) vs P13 on
the same harness. Metrics: *gap kept* = room inside the 28-px closing of his outline kept > 0.3; *halo px* = room
kept > 0.5 within 40 px of him per outline pixel; *ghost* = alpha left where he was a frame ago, ≥ 6 px from him now.

**1 · Speed (Best 79 ms / camera→picture 67 ms on his PC).** Not measurable here (no GPU: SwiftShader), so the cost was
taken apart in the code and with the worker harness (`worker_bench.py`, CPU delegate; `--gpu force` runs the GPU
delegate's code path on SwiftShader):
* **The model's copy was a lazy CPU resize.** `createImageBitmap(frame, {resizeWidth, resizeQuality: "high"})` returns
  at once (0.1 ms) and the real work — a read-back of the whole 1280×720 frame plus a high-quality CPU scale — is paid
  later, inside "prep" (the low-light read-back) or, with the lift off, inside "model": 15 of Balanced's 27 ms in the
  sandbox (`resizeQuality` low 9 ms). The worker now has its own WebGL2 copier (`makeResizer`): the frame is uploaded
  once, every copy (model 256², hand crop 256², face crop 128²) is a box-filtered draw + one small RGBA8 read-back, and
  the low-light lift works on that copy in place (no canvas, no second read-back). Which way is faster is **measured on
  the PC itself** (first 24 frames alternate, the faster median of prep + model is kept: the status line's `gl 1/0`);
  on SwiftShader the CPU resize wins (software GL), so the sandbox keeps the old path.
* **Best's class masks: 4 synchronous float read-backs → 1.** On the GPU delegate every `getAsFloat32Array()`
  (person, body skin, face skin, hair) was its own `readPixels` stall (1 MB a frame). `packRead` draws them into one
  RGBA8 picture in MediaPipe's own context (its GL state saved and restored) and reads 256 kB once; the detail pass's
  mask the same way. Checked on the GPU delegate (SwiftShader): identical to the float path (max difference 1/255).
* **No sync read-back on the stage thread.** The 32×18 stats (every 10th frame) and scan check (every 8th) now go
  through a pixel-pack buffer + fence and are picked up a frame or two later (`asyncRead: false` = old way); same numbers
  (test).
* **The status line says where the time goes** (for his screenshot): `copy` (page's frame copy) · `wait` (frame queued in
  the worker, e.g. behind the face detector) · `prep` · `model` · `post` · `face` · `detail` · `draw` (stage process +
  composite).
* Not done (no evidence without his screenshot): moving the face detector off the worker's queue; it shows as `wait`.

**3 · 4 · 5 · Grey slivers between / along fingers and at the shoulder, dark bites, blocky Best edge.** Cause: the guided
filter followed the camera **luma** — his orange shirt and his skin have about the wall's brightness, so there the
filter had no edge to follow and the blocky 256-texel mask showed through (jagged grey wall along the shoulder, grey in
finger gaps); the edge pixels were then un-mixed with a wall guess and divided by a small alpha (dark specks / bitten
finger edges, grey fringe). Changes:
* **Colour guided filter** (He et al. §3.5; `FS_GFPACK3` / `FS_BOX4` / `FS_GFCOEF3` / `FS_GFAPPLY3`, 4 half-float MRT
  targets, a 3×3 solve per pixel, coefficients applied per output pixel to the full-resolution colour; export
  `presenter_ml.color_gf_coef`, param `gfColor`, default 1). This is also the edge-aware upsampling of Best's mask
  (item 5): the hair top / ear follow the picture, not the 256 texels.
* **Colour decontamination** (`u_decon`, default 1): an edge pixel's colour = its un-mixed colour blended, the softer
  it is, toward his sure colours round it (8 directions × 3 radii, alpha ≥ 0.93, weighted by likeness) — never a
  mix with the wall; also in Blur / Dim & blur (room un-mix).
* Ablation: the matte gain is all the colour guided filter (Balanced grey with `gfColor: 0` = P12 exactly); the colour
  gain is decontamination.

**6 · Dim / dark-room hands.** * **eps follows the scene's brightness** (`gfAdapt`, eps × clamp((luma/0.42)², 0.35, 1);
an edge's contrast scales with the exposure, a fixed eps sent dim edges back to the mask). Floor 0.15 was tried first:
dark-room halo 0.26 → 0.29 px (sensor noise) → 0.35 (dark halo 0.17). * **The hand detail pass runs on lifted (dim)
frames** with the full frame's levels applied to the crop (`detailDim`, default on; P10's own-levels crop had failed):
dim gap kept 26.3 → 22.4 %, dark 37.8 → 31.8 %.

**2 · Dark eyes in a dim room.** Not reproduced in any pipeline step: on the dim and dark sets the composite's eye
regions are 4–6 % *brighter* than the camera's (the polish exposure lift), on the grey set 2–3 % darker (the gentle
contrast curve) — no step darkens the eyes more than the face, and the P12 face guard keeps alpha 1 there. So dark
eyes on his PC come from the camera picture (Iriun's exposure / noise reduction, or a ceiling lamp's shadow in the eye
sockets). Next step if he still sees it: a frame of the **raw** camera (● recording raw camera) next to the composite.

**7 · Dim & blur light band.** Light band (ring 1–10 px outside his true edge vs the room 14–30 px out, Best, dim set):
+6.8 % → +4.4 %. What is left is the wall still kept between his fingers in the dim room (gap kept 22 %), shown
undimmed against the dimmed room — not reached ~0.

| Clip | P12 (daeeb91) IoU / edge / gap kept / halo px / ghost | P13 IoU / edge / gap kept / halo px / ghost |
|---|---|---|
| Grey room, Balanced | 0.9889 / 0.115 / 28% / 0.073 / 0.039 | 0.9935 / 0.063 / 12% / 0.038 / 0.017 |
| Grey room, Best | 0.9912 / 0.105 / 11% / 0.013 / – | 0.9954 / 0.051 / 0.2% / 0.0001 / 0.0001 |
| Dim room, Best | 0.983 / – / 52% / 0.17 / – | 0.9892 / 0.098 / 24% / 0.069 / 0.032 |
| Dark face-lit room, Best | 0.975 / – / 56% / 0.26 / – | 0.9801 / 0.157 / 36% / 0.147 / 0.061 |
| Dim room, Balanced | 0.961 / – / 30% / – / – | 0.9647 / 0.149 / 18% / 0.060 / 0.009 |
| Lag mode (person lost) | – | Balanced 0.06%, Best 0.16% |
| Edge colour on black, grey room (specks / grey leak) | Balanced 21% / 8.7%, Best 22% / 6.7% | Balanced 1.7% / 3.1%, Best 1.2% / 1.0% |

New harness (/workspace/work/perf/p13, Pexels 4586958 over synthetic rooms, SwiftShader CPU): not comparable with P8–P12 tables. Live/export parity IoU 0.993 on a real frame. Presenter tests 67 passed; npm run lint clean.

## Commits

| Phase | Commit | What |
|---|---|---|
| P0 | d44de9d | diagnosis of the old pipeline + plan (this file) |
| P2 | dcf0443 | person-model matte in the live engine — scan fusion, guided filter at full camera resolution, motion-aware temporal |
| P3 | b79b710 | Blur background + Dim & blur looks, person-model params in presets, eye-line + cover framing (JS + Python) |
| P4 | 5f35908 | Camera panel — ↺ Reset, Scan background (5…1 countdown, warnings, stale scan), room blur/dim + polish controls, Advanced |
| P4/P5 | 8e873d4 | ML matte tests + stronger scan removal rule |
| P4/P5 | 8f8ef5e | JS↔Python parity test (presenter-core.js in a vm); room looks skip the edge un-mix |
| P4 | 2ea12d3 | no-person fallback (model loading / unavailable / stepped out → plain camera); scan no longer adds his cast shadow |
| P5 | 570bbc2 | export parity: `presenter_ml.py`, room looks + polish on Export, engine choice (auto: RVM > person model > MODNet > key), `install-rvm`, vendored MODNet |
| P6 | f89a6d4 | scan → status().plate at once (the panel no longer flips back to "Scan background" after "Background saved ✓") |
| P6 | (docs commit) | `docs/on-camera-guide.md`, STUDIO-FEATURES camera section, this table; merged to master |
| P7 | fc2b45f | edge polish: hair-aware band, edge colour guard on the person-model matte, dark-pixel motion (JS + Python) |
| P7 | (docs commit) | this file: Resume here, P7 section and numbers; merged to master |
| P8 | 4c672e3 | matte/picture sync, stale-scan guard (+ plate.json), colour choke, shrink-only in motion, square model default, tests |
| P8 | de9d90d | this file: Resume here, P8 section and numbers, on-camera guide, STUDIO-FEATURES; plate.json server test |
| P8 | d4869f6 | panel render guard (status null before the stage loads); live picture if the model stalls > 0.4 s |
| P8 | (docs commit) | this table; merged to master |
| P9 | a5ddea5 | live loop without the extra tick, Best + hand detail pass, lag mode, Dim & blur band, export fixes |
| P9 | 82e702d | this file: P9 section |
| P10 | b43af71 | motion-compensated lag mode (FS_FLOW), hand detail floor, mask floor + colour key (JS + Python), Auto = Balanced, tests, this file; merged to master |
| P11 | f89e5ee…(merge) | pockets pass (JS + Python + export), rim, guards, Best 0.4 cut, Auto = Best on GPU, P11 test, this file; merged to master |
| P12 | a564aba, (merge) | face guard (BlazeFace oval, mask + composite floor, JS + Python + export), beard side near the face only (wrist), sustained-median Best step-down, detail pass self-off, step timing in the status line, P12 test; merged to master |
| P13 | 356f4fa, (merge) | GPU copy for the model input (auto-picked), one read-back for Best class masks, non-blocking stats, colour-aware guided filter (live + export), colour decontamination at soft edges, brightness-adaptive eps, hand detail pass in dim rooms, step timing copy/wait/draw, P13 test; merged to master |

## Left / ideas

* Real-webcam check of the P11 pockets pass's cost on the owner's PC (status line: person model ms with Auto / Best).
* Real-webcam check on the owner's ROG Strix (RTX 3050): ms a frame with the Fast vs Best person model, and an RVM
  export with onnxruntime-gpu — not measurable in the sandbox (SwiftShader, no CUDA).
* A real clip of the owner waving in his own room (Iriun) as the regression clip; the P8 clips are Pexels 4586958
  (Ketut Subiyanto, Pexels licence) composited over a synthetic bright wall.
* The comparison clips are stock footage (Pexels 8135343 and a synthetic composite of it over a grey room); a short
  clip of the owner in his own room would be the best regression clip.
