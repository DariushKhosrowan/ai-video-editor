# Camera cutout — quality upgrade (branch `feature/camera-cutout-quality`)

Owner's ask (2026-12-30): appear on camera (above all in the Mazda Podcast) and look natural — no wall band round the
head, no stair-stepped edges, no ghosting hand; a "Blur background" and a "Dim & blur" look of his real room; a
background scan; Presenter polish; auto-framing; one Reset button.

## Resume here

* **Status (2026-12-30):** P0–P6 done; merged to `master` (fast-forward). Commits in the table at the bottom.
* **Next step:** nothing blocking. Optional follow-ups under "Left / ideas" at the bottom.
* **For the owner:** `docs/on-camera-guide.md` (light, clothes, which look, Scan background, ↺ Reset, Export matte /
  RVM, the GPU check on Linux). Comparison image (old vs new, looks, matte, fast hand) was made with the harness
  outside the repo (`/workspace/work/perf/cutout-harness`: `run_live.py`, `montage.py`, clip Pexels 8135343).
* **Verify:**
  ```bash
  cd khordegir-studio
  PY=/workspace/work/venv-cutout/bin/python   # any Python with numpy, scipy, pytest, Pillow, playwright (+ chromium)
  $PY -m pytest -q tests/test_presenter_ml_matte.py tests/test_presenter_camera_reset.py
  $PY -m pytest -q tests/ -k presenter            # the whole presenter batch (~3 min)
  npm run lint                                    # from the repo root
  ```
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
camera ─► person model (MediaPipe selfie, worker, 256×144 · or multiclass 256×256 "Best" on the GPU delegate)
       ─► FUSE: logit(mask) + background-scan evidence (noise-normalised difference to the scanned plate, re-lit with
          tracked exposure/white-balance gains) — the plate may REMOVE anywhere, may only ADD inside the model's band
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

## Left / ideas

* Real-webcam check on the owner's ROG Strix (RTX 3050): ms a frame with the Fast vs Best person model, and an RVM
  export with onnxruntime-gpu — not measurable in the sandbox (SwiftShader, no CUDA).
* The comparison clips are stock footage (Pexels 8135343 and a synthetic composite of it over a grey room); a short
  clip of the owner in his own room would be the best regression clip.
