# Camera cutout model bake-off (Dec 2026)

Helper scripts behind `report.md` (the report and the picture grid live outside the repo, with the media:
`/workspace/work/perf/bakeoff/`). No media and no weights are in git; the scripts expect them in
`$BAKEOFF_MODELS` (default `/workspace/work/perf/bakeoff/models`) and the test clips in `.../bakeoff/data`.

| script | what it does |
|---|---|
| `make_gs.py wave\|talk\|move` | ground-truth clips from a green-screen Pexels clip (chroma key → alpha that no model under test made), the person over a bright off-white wall, auto-exposure drift, noise, blur; `move` adds a fast lateral slide with matching motion blur on image and alpha |
| `models.py` | every candidate behind `m(frame) → alpha` (MediaPipe selfie landscape/square/multiclass via LiteRT, landscape + ROI crop ensembles, PP-HumanSeg v1/v2/portrait, PP-MattingV2, MODNet, RVM, BMV2 with the scan, U²-Net human) |
| `run.py <model> <clip…>` | raw matte + our export refinement (`presenter_ml.MlMatter`, no scan = `gf`, with the scan = `gfp`) for every frame |
| `metrics.py` | IoU, edge error, wall kept in closed gaps, halo width, person lost, temporal flicker vs ground truth |
| `timing.py` | CPU ms per frame (min of 3 rounds) at 720p / 1080p, and the refinement's own cost |
| `flops.py` | GMACs of the ONNX models (needs the `onnx` package) |
| `fix_adaptive_pool.py` | repairs Paddle adaptive-pool exports (AveragePool with stride 0) for a fixed input size; checked against Paddle (max diff 1.5e-6) |
| `grid.py` | the visual grid of hard frames |

## Weights (sha256, size) — download, never commit

| file | source | licence | sha256 |
|---|---|---|---|
| selfie_segmenter_landscape.tflite | MediaPipe (vendored) | Apache-2.0 | 490e9ea7… 250,177 B |
| selfie_segmenter.tflite | MediaPipe (vendored) | Apache-2.0 | 191ac952… 249,537 B |
| selfie_multiclass_256x256.tflite | MediaPipe (vendored) | Apache-2.0 | c6748b12… 16,371,837 B |
| modnet.onnx | ZHKKKe/MODNet (vendored) | Apache-2.0 | 07c308cf… 25,888,640 B |
| rvm_mobilenetv3_fp32.onnx | PeterL1n/RobustVideoMatting v1.0.0 | **GPL-3.0** (optional local install only) | 88d45312… 14,975,696 B |
| bmv2_hd.onnx | PeterL1n/BackgroundMattingV2 v1.0.0 `onnx_mobilenetv2_hd.onnx` (mirror: huggingface.co/onnx-community/BackgroundMattingV2-hd) | MIT | 6d6c3fbe… 20,007,646 B |
| pphumansegv2_portrait_256x144.onnx | PaddleSeg `portrait_pp_humansegv2_lite_256x144_inference_model_with_softmax.zip` → paddle2onnx 1.3.1 + `fix_adaptive_pool.py … 1,3,144,256 2,4` | Apache-2.0 | a3fce611… 3,814,934 B |
| pphumansegv2_lite.onnx / _320x192.onnx | huggingface.co/clickup/pp-humansegv2-lite-onnx (PaddleSeg general-human v2 lite) | Apache-2.0 | ce826915… / 8a0a6ec6… |
| pphumanseg_v1.onnx | huggingface.co/opencv/human_segmentation_pphumanseg (2023mar) | Apache-2.0 | 552d8a98… |
| ppmattingv2_human.onnx | PaddleSeg `ppmattingv2-stdc1-human_512.zip` → paddle2onnx (fixed 512×512) | Apache-2.0 | 8706b416… 35,943,227 B |
| u2net_human_seg.onnx | danielgatis/rembg release v0.0.0 (xuebinqin/U-2-Net) | Apache-2.0 | 01eb6a29… 175,997,641 B |
| BiRefNet_lite fp16 | huggingface.co/onnx-community/BiRefNet_lite-ONNX | MIT | not run: OOM at 1024² in a 7.9 GB box |

## Test media (kept out of git)

- Pexels 30400393 "Young Man Expressively Speaking on Green Screen", Hrutik Tidke, Pexels licence (free to use) — gs-wave / gs-talk / gs-move.
- Existing harness clips: Pexels 8135343 (real), Pexels 4586958 (hand-gap-wall, MODNet-made truth), hand-grey-room (MODNet-made truth, Poly Haven CC0 room).
