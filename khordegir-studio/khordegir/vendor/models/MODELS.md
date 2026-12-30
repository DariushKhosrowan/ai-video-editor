# Bundled export models

| File | What | Licence | Size | SHA-256 |
|---|---|---|---|---|
| `bmv2_hd.onnx` | BackgroundMattingV2 MobileNetV2-HD (PeterL1n/BackgroundMattingV2), ONNX export by onnx-community (huggingface.co/onnx-community/BackgroundMattingV2-hd, `onnx/model.onnx`); export engine when a fresh background scan exists (P9) | MIT (`LICENSE-BMV2.txt`) | 20.0 MB | `6d6c3fbecbc330d070c3d89c7542ef476f849e7d5e7e8c914f85ba5730d744dd` |
| `modnet.onnx` | MODNet portrait matting (ZHKKKe/MODNet), ONNX export by Xenova (huggingface.co/Xenova/modnet, `onnx/model.onnx`) | Apache-2.0 | 25.9 MB | `07c308cf0fc7e6e8b2065a12ed7fc07e1de8febb7dc7839d7b7f15dd66584df9` |

Bundled so the export never needs the network (`presenter_composite.fetch_model` uses this file first, checked
against the hash above; the old download to `~/.khordegir/models` stays as a fallback).

The live person model (MediaPipe selfie segmenter, Apache-2.0) is in `../mediapipe/` (see its MODELS.md); the export
runs the same `.tflite` through the `mediapipe` or `ai-edge-litert` package.

**Not bundled:** Robust Video Matting (PeterL1n/RobustVideoMatting) is **GPL-3.0**. It is an optional "Best (RVM)"
export engine the owner installs locally with `python3 -m khordegir.presenter_composite install-rvm` (pinned:
fp16 `6a0d5ce6cc17702613be548559879b4521ed424cfe14ddc48d1acaa44d616f64`,
fp32 `88d4531297118f595bf2fd60f6f566aec2e559393802d1f436c380f0cbbd2828`).
