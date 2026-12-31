# Dark-room cutout — plan & progress

Branch: `feature/dark-room-cutout` (from master 8964ef5). Merged into master at the end (and at safe milestones).

**Owner's ask (2026-12-30):** "Sometimes I wanna turn off the lamp of my phone and cut out the dark stuff in the room
perfectly — make the camera background cutout a really advanced option, the best the Studio has."

## Why the current cutout fails in a dark room

The key (`matting.wall_key`, `cutout-gl.js FS_KEY`) is a **white-wall key**: a pixel much darker than the wall is
"the person", a pixel a little darker is "a shadow on the wall". In a dark room that logic inverts:

* the room itself is dark (wall, shelves, sofa, a monitor's black frame) → it is "much darker than the wall" → kept;
* with a plate, every comparison is drowned in **sensor noise**: at ISO 3200 a black wall is luma 0.04 ± 0.03, so a
  ratio test (`frame / plate`) swings from 0.3 to 2 on the empty room → speckle, boiling edges;
* the camera's **auto exposure / auto white balance** drifts the moment you sit down (your face fills the frame) →
  the whole room no longer matches the plate → the key keeps it all;
* the person model (MediaPipe selfie, trained on normally lit faces) gets a nearly black 256×144 frame → it misses
  shoulders and dark hair;
* dark hair / a dark hoodie on a dark room differ by a few code values — colour (chroma) is meaningless that dark.

## The dark-room engine (same steps in numpy and WebGL2)

1. **Room calibration with noise statistics** — Calibrate room stores the empty room's mean **and its per-pixel
   noise σ** (`presenter/plate.png` + `presenter/plate-noise.png`). Without calibration σ comes from a sensor-noise
   model fitted to the picture (σ(y) = σ0 · (0.35 + √y)).
2. **Exposure / white-balance tracking** — per-channel gains between the current frame and the plate, measured only
   on pixels that are surely room (far outside the person), smoothed; the plate is re-lit with them every frame.
3. **Low-light denoise** — motion-adaptive temporal denoise of the camera before the key (still room pixels average
   over ~6 frames → noise /2.4), and the difference is averaged over a 3×3 neighbourhood (noise /3).
4. **Noise-normalised key** — the difference to the re-lit plate is measured in units of that pixel's noise
   (a statistical background test): 2.5σ starts, 5σ is surely the person. Chroma only counts where there is light.
   Shadow logic of the white-wall key is off in dark mode (there is no lit wall to cast on).
5. **Person model on an enhanced frame** — the 256×144 copy for MediaPipe gets auto levels + gamma (a dark frame is
   lifted to a normal exposure) so the model sees shoulders and hair again.
6. **Dark fusion** — where the key cannot decide (|diff| < 3σ: dark hair on a dark shelf) the model decides, snapped
   to the picture's edges by a guided filter on a *log-luma* guide (edges in the shadows are visible to it).
7. **Plate learning** — surely-room pixels slowly update the plate (a lamp switched on/off, the screen glow), never
   pixels near the person.
8. **Auto room mode** — Room: Auto · White wall · Dark room. Auto picks Dark room when the plate / the picture is
   dim (mean luma < 0.22) or noisy.

UI (Camera panel → Room): mode selector, **Calibrate room** with a 3-2-1 countdown and noise read-out, sensitivity,
"too dark" hints (gain needed, noise level), live matte quality.

Export (`presenter_composite.py`): the same room key + MODNet on the enhanced frame, noise plate loaded with the plate.

## P6 — real webcams: correlated noise

A real webcam's noise is spatially correlated (demosaic, in-camera denoise, compression): a 3×3 mean of it is far
noisier than σ/3, which the key had assumed (÷2.4). On `DarkRoomSynth(noise_corr=1.2)` that dropped IoU to 0.905
(calibrated) / 0.85 (not). Now:

* Calibrate room measures the noise **of the 3×3 mean itself** and stores it white-noise-equivalent (× 3), so every
  formula keeps its units (numpy `plate_noise`, JS `calibrate`);
* without calibration it is measured live: numpy — the 3×3-mean change of the still room against the denoised past;
  GPU — the 3×3-mean raw-vs-plate difference on the room. (A first GPU version measured raw − *denoised*: a too-small
  σ made the denoiser treat noise as motion, which shrank the difference, which shrank σ — it collapsed to a third.)

| correlated noise 1.2 px | before P6 | P6 |
|---|---|---|
| numpy, calibrated | 0.905 | **0.981** |
| numpy, not calibrated | 0.852 | 0.929 |
| GPU, calibrated | — | **0.982** |
| GPU, not calibrated | 0.86 | 0.97 |
| GPU, auto + plate, no noise map | 0.81 | 0.968 |

White noise is unchanged (0.985).

## Next steps / left open

* Tune on a real recording of the owner in his dark room (real webcam noise is spatially correlated and compressed;
  the 3×3 averaging factor 2.4 and k_lo/k_hi 2.5/5 are from synthetic noise). The Room read-out shows the measured
  noise and exposure to make that easy.
* Multi-part sessions still keep the live cutout on export (unchanged from Presenter Studio).

## Phases & progress

- [x] P0 — this plan
- [x] P1 — numpy engine: `matting.py` room statistics, gain tracking, temporal denoise, noise-normalised key, dark
      fusion, auto mode; `presenter_synth.DarkRoomSynth` (dark wall + shelves + dim lamp, monitor-lit person, dark
      hoodie + hair, ISO noise, auto-exposure drift) + tests vs the old key
- [x] P2 — live engine: cutout-gl.js (noise texture, denoise pass, gains, room key, dark fusion, plate learning),
      segmenter low-light enhancement (worker + main thread), browser tests on dark synthetic footage
- [x] P3 — Studio: Camera panel Room section (mode, Calibrate room with countdown + noise plate upload, sensitivity,
      hints), server endpoints (`/live/presenter/plate-noise`), presenter.json sidecar keys
- [x] P4 — export path: room key + noise plate + enhanced MODNet input in `presenter_composite.py` + tests
- [x] P5 — docs (STUDIO-FEATURES.md), full presenter test batch, merge into master

## Commits

| Phase | Commit | What |
|---|---|---|
| P0 | de30845 | plan |
| P1 | 2516353 | numpy engine + DarkRoomSynth + tests |
| P2+P3 | 5755fd7 | live GPU engine, low-light lift, Calibrate room noise map, Camera panel Room section, browser tests (merged to master as a safe milestone) |
| P4 | 47801d9 | export path, van Herk min/max filter |
| P5 | 763b058 | person coloured from the denoised picture (live + export), docs, merged |
| P6 | (this commit) | webcam-like correlated noise measured, not assumed (Calibrate room + live), merged |

## Results

P1 (numpy, 640×360 `DarkRoomSynth`, 14–16 frames, last frames):

| | IoU | edge MAE | room kept (false +) |
|---|---|---|---|
| old white-wall key + plate | 0.75 | 0.45 | 10.4 % |
| dark room, Calibrate room (plate + noise σ) | **0.985** | **0.16** | **0.12 %** |
| dark room, not calibrated (room learned) | 0.97 | 0.23 | 0.8 % |
| dark room, calibrated, no person model | 0.84 | 0.20 | 0.14 % (the black hoodie on the black sofa is lost — the model is what keeps it) |

Exposure / white-balance drift tracked within 6 %; plate noise σ measured within ±25 %; temporal denoise halves the
noise of the still room; a lamp switched on after calibration is learned into the plate with no false + left.

Live GPU (headless Chromium, SwiftShader, same footage): white-wall key IoU 0.77 / room kept 9.7 % → dark room
calibrated **0.985 / 0.2 %**, uncalibrated 0.97 / 0.7 %, auto mode picks it by itself; gains tracked within 8 %.
Export dark path 0.56 s a frame at 1280×720 (numpy, one core).

## Decisions made on the way

* GPU: a faint key haze (an unsure key on an unlearned plate) blocked the room learning and the gain / noise stats
  (they required alpha < 0.02) → thresholds 0.1 / 0.12 and a 1 px despeckle in the refine pass; the person mask gates
  from the first dark frame.
* The person is coloured from the temporally denoised picture (+ clipped fine detail from the camera): ISO noise on
  the face was the most visible "cheap webcam in the dark" tell left after the matte was clean.
* Calibrate room is posted noise-map first, then the plate: the plate's save makes every stage reload the plate, and it
  looks for `plate-noise.png` beside it.

* **Camouflage, not "small difference", decides when the mask wins.** A pixel that matches the room is room — unless
  the person's own nearby colour would ALSO match the room there (black hoodie on a black sofa). The first version
  let the blurry mask win wherever the difference was small → a soft 5 px halo round the head. Now the person's
  colour just inside the mask is compared with the room at each pixel (`matting.camouflage`).
* Without calibration the room behind him is unknown; it is filled from the room around (normalised convolution,
  ~1/32 of the width) and trusted up to 0.92 → edge MAE 0.27 → 0.20.
* Temporal denoise motion test is |3×3 mean of Δ| in noise units (a 3×3 mean of |Δ| never falls below ~0.8σ, so the
  first version denoised almost nothing).
* First frame with no mask: a robust gain over the whole picture → one key pass → the gain measured again on the
  room it found (no deadlock when the exposure changed since calibration).
