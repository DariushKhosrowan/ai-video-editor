# Camera cutout model bake-off: Khordegir Studio (30 Dec 2026)

Goal: get as close to Google Meet's cutout as possible (clean fingers, tight hair, no wall in the hand–head gap, no halo while moving, stable) with freely licensed models, within the owner's budget: Electron on Linux, an RTX 3050 Laptop GPU, Iriun 720p/1080p, a live preview under ~25 ms per frame, and an export engine that can be slower.
Picture grid: `/workspace/work/perf/bakeoff/bakeoff.png`. Scripts are on branch `feature/cutout-model-bakeoff` under `bench/cutout-bakeoff/`. No media or weights are in git.

## Main findings
1. **The hand–head gap is a model problem, and the multiclass model fixes it.** MediaPipe landscape, today's default, leaves **78 %** of the wall in the gap between a raised hand and the face (hand-gap clip, after our refinement). On the green-screen clips it leaves 12 %. The vendored **MediaPipe selfie multiclass** model leaves **1.7 %** and **1.9 %**. With the scan fused in, it leaves 0.5 %. Halo drops from 0.30 px to 0.08 px. It is already in the Studio as "Best — hair (GPU)".
2. **The halo while moving is mostly mask latency, not the model.** When the mask arrives one frame late (the test clips run at 13–15 fps, so this equals about two frames at 30 fps), IoU falls from 0.986 to 0.81. The halo grows from 0.02 px to **9 px** on the fast move, and the wall left in the gap rises to 39 %. The grid's "mask 1 frame late" column reproduces the owner's halo frame almost exactly. The live engine must use the mask from the **same** frame it draws, or warp a late mask by optical flow. No model choice makes up for that.
3. **The scan is the cheapest calibration available, and it works.** Our plate fusion (`gfp`) cuts the wall left in the gap for every model: landscape 12.4 → 6.9, square 7.0 → 4.1, multiclass 1.9 → 0.5, RVM 4.6 → 0.45. It **backfires when the scan is stale**, though. A scan from another light or camera pushed multiclass from 1.7 % to **23 %** wall in the gap. Fusion needs a staleness check (the residual on surely-room pixels) and should switch itself off when the scan no longer matches.
4. **BMV2 with the scan is the best matte measured, and it is MIT-licensed.** It reached IoU 0.989, edge error 4.3, 0.29 % wall in the gap, and 0.07 px halo. It held up with the stale scan too (0.26 % gap). It is too slow for the live preview in Electron, but it is ideal for export. Do **not** run our guided filter on top of it: that worsened its edge error from 4.3 to 5.3.
5. **Export bug found, not fixed (engine files are off-limits).** In `presenter_ml.MediaPipeModel`, the LiteRT fallback for multiclass feeds [0,1] input and reads the logits as probabilities. The model expects **[-1,1]** input and outputs **logits** that need a softmax. With the fix, IoU went from 0.94 to 0.99. The path that goes through the `mediapipe` package, and the JS path, are fine. The fix is `x*2-1` plus a softmax in the multiclass branch.
6. The PP-HumanSeg family (v1, v2 general, v2 portrait) is fast but fills the arm–body and hand gaps (43–71 % wall). Ruled out.

## Ranked table
Ranking is by the error index without a scan: **edge + gap/2 + 5 × halo**, averaged over the three green-screen clips with true alpha. Lower is better. Variant `gf` means the model plus our export refinement (`presenter_ml.MlMatter` from origin/master: logit firming, temporal hold, fast guided filter). BMV2 always uses the scan, so its row shows the raw model.
Columns: IoU; edge = mean |α−truth| ×100 in a 4 px band; wall in gap = mean α ×100 on wall inside his closed outline; halo = outward wall px / outline length (720p px); flicker = |Δα−Δtruth| ×100 in the edge band; fast-move IoU = IoU on the gs-move clip; † = hand-gap-wall clip, whose truth is MODNet-made (biased toward MODNet and RVM).

| # | model | licence | size | bundle | IoU (gf) | edge err | wall in gap | halo px | flicker | fast-move IoU | gap, hand-gap clip† | index no scan | index with scan | CPU ms 720p / 1080p | est. RTX 3050L ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | BMV2 MobileNetV2-HD + scan | MIT | 20.0 MB | yes | 0.9890 | 4.27 | 0.29 | 0.07 | 4.37 | 0.9703 | 0.23 | n/a (needs scan) | 4.76 | 432.3 / 851.8 | 10–20 (B) |
| 2 | PP-MattingV2 STDC1 human 512² | Apache-2.0 | 35.9 MB | yes | 0.9787 | 7.36 | 0.06 | 0.02 | 7.71 | 0.9410 | 0.78 | 7.50 | 7.45 | 521.8 / – | 25–40 (C) |
| 3 | RVM MobileNetV3 (r 0.4) | GPL-3.0 | 15.0 MB fp32 / 7.5 MB fp16 | no (optional install) | 0.9849 | 6.13 | 4.59 | 0.05 | 6.33 | 0.9596 | 1.85 | 8.66 | 6.74 | 150.4 / 264.9 | 9–14 (A) |
| 4 | MODNet 896×512 | Apache-2.0 | 25.9 MB | yes | 0.9529 | 8.12 | 0.90 | 0.08 | 9.14 | 0.8658 | 1.72 | 8.97 | 8.34 | 1400.0 / – | 20–45 (D) |
| 5 | MP landscape tracker + multiclass on a crop | Apache-2.0 | 0.25 + 16.4 MB | yes | 0.9751 | 8.21 | 0.72 | 0.08 | 8.57 | 0.9322 | 1.72 | 8.97 | 7.67 | 82.7 / 92.5 | 5–10 (WebGL) (E) |
| 6 | MP selfie multiclass 256² | Apache-2.0 | 16.4 MB | yes | 0.9801 | 7.94 | 1.90 | 0.08 | 8.06 | 0.9497 | 1.72 | 9.31 | 7.36 | 77.5 / 79.5 | 4–8 (WebGL) (E) |
| 7 | MP landscape tracker + square on a crop | Apache-2.0 | 0.25 + 0.25 MB | yes | 0.9858 | 7.16 | 6.60 | 0.15 | 7.43 | 0.9702 | 18.31 | 11.19 | 8.69 | 11.9 / 20.6 | 2–4 (WebGL) (E) |
| 8 | U²-Net human seg 320² | Apache-2.0 | 176 MB | yes (size!) | 0.9753 | 9.47 | 1.80 | 0.24 | 9.42 | 0.9350 | 6.16 | 11.57 | 10.04 | 2335.2 / – | 45–60 (F) |
| 9 | MP selfie square 256² | Apache-2.0 | 0.25 MB | yes | 0.9837 | 7.83 | 7.03 | 0.17 | 8.21 | 0.9770 | 18.04 | 12.19 | 9.53 | 3.3 / 3.4 | 1–3 (WebGL) (E) |
| 10 | MP selfie landscape 256×144 (today) | Apache-2.0 | 0.25 MB | yes | 0.9855 | 8.39 | 12.37 | 0.30 | 8.42 | 0.9812 | 77.73 | 16.08 | 11.96 | 1.7 / 2.1 | 1–2 (WebGL) (E) |
| 11 | PP-HumanSeg v2-lite general 320×192 | Apache-2.0 | 12.2 MB | yes | 0.9709 | 13.31 | 43.20 | 0.56 | 11.11 | 0.9417 | 2.45 | 37.69 | 17.19 | 15.4 / 16.0 | 1–2 (G) |
| 12 | PP-HumanSeg v1-lite (OpenCV zoo) 192² | Apache-2.0 | 6.2 MB | yes | 0.9707 | 12.74 | 50.33 | 0.79 | 11.22 | 0.9368 | 7.31 | 41.85 | 17.20 | 15.8 / 16.4 | 1–2 (G) |
| 13 | PP-HumanSeg v2-lite portrait 256×144 | Apache-2.0 | 3.8 MB | yes | 0.9738 | 13.12 | 56.37 | 0.77 | 10.52 | 0.9510 | 2.57 | 45.14 | 18.73 | 7.9 / 8.7 | 1–2 (G) |
| 14 | PP-HumanSeg v2-lite general 192² | Apache-2.0 | 12.2 MB | yes | 0.9757 | 13.67 | 70.94 | 0.68 | 10.57 | 0.9683 | 30.49 | 52.53 | 20.19 | 10.4 / 11.5 | 1–2 (G) |

Lower-ranked or superseded runs are in `out/summary.md`, which covers every variant, the landscape-first ROI variants, and the lag-1 runs.

**Agreement with the RVM+MODNet consensus on real clip 8135343** (curly hair on a busy mural, no truth, `gf`): RVM 0.994, MODNet 0.992, PP-MattingV2 0.991, multiclass 0.989, ROI-multiclass 0.988, U²-Net 0.989, landscape 0.967, square 0.910 (square drops parts of the mural-side hair).

**CPU ms**: 2 vCPU Neoverse-V2 (aarch64), onnxruntime 1.32 / LiteRT XNNPACK with 2 threads, the model call including its resizes, minimum over rounds (another agent shared the CPUs). Our numpy refinement costs about 100 ms (720p) or 135 ms (1080p) here. In the live engine that work runs in GL shaders instead.

### RTX 3050 Laptop estimates (not measured: no GPU here)
Assumption: an RTX 3050 Laptop is about 0.55–0.8 × a desktop RTX 2060 Super and about 0.6 × a GTX 1080 Ti. Times are native onnxruntime-gpu (CUDA) fp16. onnxruntime-web on WebGPU in Electron is typically 1.5–3 × slower.
- **A**: RVM README speed table, RTX 2060 Super FP16 HD at 134 fps (7.5 ms), https://github.com/PeterL1n/RobustVideoMatting
- **B**: RVM paper Table 4, GTX 1080 Ti FP32 at HD: BGMv2 (MobileNetV2) 70.6 fps against RVM 104.2 fps, so BMV2 ≈ 1.5 × RVM. https://arxiv.org/abs/2108.11515. BMV2 README: "HD 60fps on RTX 2080 Ti" (the ResNet variant), https://github.com/PeterL1n/BackgroundMattingV2
- **C**: no published GPU figure found. Scaled from the CPU ratio against RVM here (3.5×). Weakest estimate.
- **D**: RVM paper Table 4, MODNet at 512×288 runs 104.9 fps on a 1080 Ti (8.80 GMACs). Scaled ×3.1 for our 896×512 input.
- **E**: MediaPipe task benchmarks (Pixel 6 GPU, whole pipeline): landscape 33.55 ms, square 35.15 ms, multiclass 71.24 ms, so multiclass ≈ 2.1 × landscape on a GPU. https://ai.google.dev/edge/mediapipe/solutions/vision/image_segmenter. The desktop WebGL-delegate figures are my estimate. **Measure them in the Studio's own status line** ("person model … ms").
- **F**: U²-Net paper, about 30 fps at 320² on a 1080 Ti; 58.6 GMACs measured with `flops.py`.
- **G**: 0.19–0.58 GMACs (`flops.py`). PaddleSeg lists 2.67 ms on an NVIDIA GPU for PP-HumanSegV2-Mobile. https://github.com/PaddlePaddle/PaddleSeg/tree/release/2.9/contrib/PP-HumanSeg

## Recommendation
### Live engine (preview, under 25 ms)
**MediaPipe selfie multiclass on the GPU delegate, full frame, with its mask used on the same frame it is drawn.** Keep our guided filter, and keep scan fusion behind a staleness check. Estimated 4–8 ms for the model, plus the existing GL pass, fits the budget.
- Landscape stays as the Low-power / no-GPU fallback, as today.
- **Ensembles:** landscape tracker + multiclass on a crop only paid off when he is small in the frame. On the green-screen clips the wall in the gap fell 1.9 → 0.7, but fast-move IoU dropped 0.950 → 0.932 because the crop lagged him. When he fills the frame, as in the owner's framing, it falls back to full-frame multiclass and gains nothing. Use it only when his box is under about 60 % of the frame width. Landscape + square ROI is cheap (2–4 ms) but still leaves 18 % wall in the hand gap. **BMV2 with the scan is the best matte but too slow for the live preview in Electron.** Est. 10–20 ms native and 2–3 × that on WebGPU, plus a full-res src+bgr upload, would blow the budget with the rest of the frame. Keep it for export.
- Integration, for the engine owner (files I did not touch): `segmenter.js` / `segmenter-worker.js` should run multiclass on the GPU delegate synchronously or in step with the draw, so the mask is never a frame behind. If the worker must stay, warp its mask forward. `presenter-layer.js` should make multiclass the default when the GPU delegate starts, and landscape when it does not or when Low power is on. `camera-panel.js` labels need to follow. `cutout-gl.js` should add the scan-staleness gate on `plateFuse`.
- **Try it today:** Camera panel → Advanced → Person model → "Best — hair (GPU)". That is this exact model.

### Export engine (slower, best quality)
1. **Scan present → BMV2 MobileNetV2-HD (MIT, 20 MB, bundle-able).** Match the scan's gain to the current exposure on surely-room pixels. Do not run our guided filter on it, or run a very light one. Runtime: Python sidecar `presenter_ml.py` with onnxruntime-gpu (CUDA), est. 10–20 ms per frame on the 3050. CPU fallback is about 430 ms (720p) or 850 ms (1080p) per frame here, roughly 2 h of CPU time for 10 min of 30 fps video, so CUDA matters. Add a `Bmv2Model` class next to `RvmModel` (inputs `src`, `bgr` at full res, output `pha`).
2. **No scan → MediaPipe multiclass + our refinement** (cheap, index 9.3, bundled already) or **PP-MattingV2** (Apache-2.0, 36 MB, index 7.5, the least wall and halo, but fast-move IoU 0.941; it is exported at a fixed 512² stretch, so a native-aspect export may score better). MODNet (vendored) is worst on motion (fast-move IoU 0.866) and should give way to these.
3. **RVM** stays the optional GPL local install. It is strong without a scan (index 8.7) and lightest per pixel, but it can never be bundled.
4. Fix the LiteRT multiclass input range and softmax bug (finding 5) before relying on multiclass in export.

## Licences
- Bundle-able: MediaPipe selfie landscape, square, multiclass (Apache-2.0); MODNet (Apache-2.0, README states the code and models); BMV2 (MIT since Dec 2020, README); PP-HumanSeg / PP-MattingV2 (PaddleSeg, Apache-2.0); U²-Net (Apache-2.0); BiRefNet-lite (MIT).
- Optional install only: RVM (GPL-3.0). RVM weight hashes confirmed: fp16 6a0d5ce6cc17…, fp32 88d4531297…
- Test media (not in git): Pexels 30400393 "Young Man Expressively Speaking on Green Screen" by Hrutik Tidke (Pexels licence), https://www.pexels.com/video/young-man-expressively-speaking-on-green-screen-30400393 ; the existing harness clips Pexels 8135343 and 4586958 (Pexels licence); Poly Haven rooms (CC0).

## Method and caveats
- **Test set.** gs-wave (raised waving hand beside the face), gs-talk (gesturing hands, hair) and gs-move (fast lateral slide at 11–108 px per frame, 15 fps, with matching motion blur) were built by `make_gs.py`. Each is a chroma key of the green-screen clip, so the truth comes from no tested model, composited over the same bright off-white wall as prepare5, with exposure drift, noise and blur, at 1280×720 (plus 1080p frames for timing). Also used: hand-gap-wall and hand-grey-room (truth is MODNet-made) and real/8135343 (no truth). The keyed hair is a bit chunky, and fast motion blur carries some spill, so edge numbers are coarse.
- **Not run.** BiRefNet-lite (MIT): its 1024² fp16 ONNX ran out of memory twice on this 7.9 GB box, so it was ruled out for the live path and not measured; for export it would need the GPU. SINet: no maintained ONNX found, skipped. PP-HumanMatting v1: superseded by PP-MattingV2, which was tested.
- **Conversions.** PP-HumanSeg v2 portrait was converted with paddle2onnx 1.3.1 and its adaptive pools repaired by `fix_adaptive_pool.py`; it matches Paddle to 1.5e-6.
- **Timing caveats.** CPU timings come from aarch64 shared with another agent; ratios are more reliable than absolute numbers. All GPU figures are estimates; measure them on the owner's machine.
- **Training.** No network was trained (no GPU, no labelled data). The "self-calibration" tested is the scan: our plate fusion and BMV2's background input.

## Files
- `report.md` (this file), `bakeoff.png` (grid)
- `out/ranked.md`, `out/summary.md`, `out/summary.json`, `out/metrics.json`, `out/timing.json`, `out/gmacs.json`, `out/<clip>/<model>/{raw,gf,gfp}/NNN.png`
- `data/` (test clips; not in git), `models/` (kept: MediaPipe ×3, BMV2, PP-MattingV2, plus MODNet/RVM symlinks; deleted: U²-Net, PP-HumanSeg ×4, BiRefNet-lite)
- `scripts/`, the same files as `bench/cutout-bakeoff/` on the branch
