# Podcast voice — remaining tasks (handoff)

Branch: `feature/podcast-voice` (stacked on `feature/logo-watermark`, PR #15).
Feature is implemented and was verified on a synthetic noisy take; these items remain.

## What exists
- Engine: `khordegir-studio/khordegir/voice_enhance.py` (analysis, declip, podcast DSP chain, two-pass EBU R128 loudnorm to -16 LUFS, -1 dBTP limiter, video stream-copy remux).
- AI worker: `khordegir-studio/khordegir/voice_ml.py` (ClearerVoice MossFormer2_SE_48K default; MossFormer2_SR_48K for "Studio max"; optional Inworld Voice Isolator v1 on CUDA >=10 GB; DeepFilterNet3 support unverified). Falls back to ffmpeg afftdn if no models.
- CLI: `khordegir enhance-voice <file> [--preset podcast|light|max] [--strength auto|0-1] [--target-lufs -16] [-o out] [--preview [s]] [--analyze] [--check] [--download] [--backend ...] [--device ...]`; `khordegir finish --voice podcast|light|max|off --voice-strength --voice-lufs --voice-backend`.
- Studio UI: Export menu (toggle, Enhance last take, 15 s A/B, options), Recordings dialog (Enhance / A/B per take), Preferences > Voice tab.
- Install: `bash khordegir-studio/install-voice.sh` or `bash desktop/install-linux.sh --voice` (add `--isolator`). Weights cache: `~/.cache/khordegir/voice-models`.
- Tests: `khordegir-studio/tests/test_podcast_voice.py` (22 tests, all passed in the voice venv).

## Measured (40 s synthetic BOYA-like take)
| | LUFS | TP dBTP | LRA | Noise floor | SNR |
|---|---|---|---|---|---|
| Raw | -22.7 | -0.2 | 16.7 | -41.9 dBFS | 22.6 dB |
| Podcast (AI) | -16.3 | -1.4 | 6.4 | -80.3 dBFS | 70.0 dB |
| Studio max | -16.2 | -1.5 | 5.9 | -77.0 dBFS | 66.5 dB |
| ffmpeg only | -16.3 | -1.5 | 6.5 | -38.9 dBFS | 28.5 dB |

## TODO
1. [x] Run the full Python suite cleanly: `cd khordegir-studio && pytest -q` (nothing else running, 2026-12-09): **148 passed, 2 skipped** in 6 min 15 s (skips: numpy-only voice test under system Python, jsonschema-only style-kit test). `test_studio_timeline` passed without changes — the earlier 0.4 s miss was CPU load from a parallel job, tolerance left as is. `tests/test_podcast_voice.py` in the voice venv (has numpy): 22 passed. Root `npm test`: 66/67 (stageRenderer fails: no headless Chromium, pre-existing). Desktop `npm test`: passed.
2. [ ] Visually check the Studio UI: Preferences > Voice tab, Export menu items, Recordings dialog buttons, A/B preview player. The Preferences screenshot did not render in headless testing.
3. [ ] Test on a REAL BOYA mini recording on the NVIDIA machine; judge by ear with the A/B preview; measure GPU speed and VRAM; tune preset EQ/compression if needed.
4. [x] Default decided: Podcast voice for Finish is now **OFF by default** (`PREFS_DEFAULTS['voice'] = False`, Studio `DEFAULTS.voice = false`); the user enables it in Preferences → Voice or Export → *Podcast voice on finished videos*. Preset/strength/loudness defaults unchanged (podcast · auto · -16 LUFS); Enhance voice / A/B always work. CLI `finish` was already opt-in (`--voice`). Tests + READMEs + STUDIO-FEATURES updated.
5. [ ] Reduce faint broadband streaks left at declipped moments.
6. [ ] Room echo is a DSP expander only — consider an AI dereverb option (e.g. a ClearerVoice/other Apache/MIT dereverb model).
7. [ ] DeepFilterNet3 backend: verify (no Py3.12 wheels; breaks on torchaudio >= 2.6) or remove.
8. [ ] Optionally connect the slide editor's Node voice-polish presets (`lib/audioEnhance.js`) to this engine.
9. [ ] Verify packaged AppImage paths for the voice venv and model cache.
