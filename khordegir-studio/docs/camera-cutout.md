# Camera cutout — quality upgrade (branch `feature/camera-cutout-quality`)

Owner's ask (2026-12-30): appear on camera (above all in the Mazda Podcast) and look natural — no wall band round the
head, no stair-stepped edges, no ghosting hand; a "Blur background" and a "Dim & blur" look of his real room; a
background scan; Presenter polish; auto-framing; one Reset button.

## Resume here

* **Done:** see the commit table at the bottom.
* **Next step:** see the first unchecked phase below.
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

- [ ] P0 — diagnosis (this file)
- [ ] P1 — evaluation harness + clips + old-pipeline baseline images
- [ ] P2 — live ML matte (fusion, guided filter, motion-aware temporal) in cutout-gl.js
- [ ] P3 — Blur background / Dim & blur looks (live), Presenter polish
- [ ] P4 — Camera panel: Reset, Scan background flow, Advanced section, new controls; defaults per layout
- [ ] P5 — export: bundled MODNet, ML matte + plate fusion + guided filter + temporal, blur/dim looks, polish
- [ ] P6 — tests, comparison image, docs (STUDIO-FEATURES, on-camera guide), podcast layouts, merge

## Commits

| Phase | Commit | What |
|---|---|---|
