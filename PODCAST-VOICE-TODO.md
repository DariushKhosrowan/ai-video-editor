# Podcast voice — remaining tasks (handoff)

Branch: `feature/podcast-voice` (PR #16, stacked on `feature/logo-watermark`, PR #15).
**Status (2026-12-09):** implemented and verified on a synthetic noisy take; suite clean, UI checked, default OFF for Finish, declip streaks reduced. Open: real BOYA test by ear, AI dereverb, DeepFilterNet3, `lib/audioEnhance.js`, AppImage paths.

## What exists
- Engine: `khordegir-studio/khordegir/voice_enhance.py` (analysis, declip, podcast DSP chain, two-pass EBU R128 loudnorm to -16 LUFS, -1 dBTP limiter, video stream-copy remux).
- AI worker: `khordegir-studio/khordegir/voice_ml.py` (ClearerVoice MossFormer2_SE_48K default; MossFormer2_SR_48K for "Studio max"; optional Inworld Voice Isolator v1 on CUDA >=10 GB; DeepFilterNet3 support unverified). Falls back to ffmpeg afftdn if no models.
- CLI: `khordegir enhance-voice <file> [--preset podcast|light|max] [--strength auto|0-1] [--target-lufs -16] [-o out] [--preview [s]] [--analyze] [--check] [--download] [--backend ...] [--device ...]`; `khordegir finish --voice podcast|light|max|off --voice-strength --voice-lufs --voice-backend`.
- Studio UI: Export menu (toggle, Enhance last take, 15 s A/B, options), Recordings dialog (Enhance / A/B per take), Preferences > Voice tab.
- Install: `bash khordegir-studio/install-voice.sh` or `bash desktop/install-linux.sh --voice` (add `--isolator`). Weights cache: `~/.cache/khordegir/voice-models`.
- Tests: `khordegir-studio/tests/test_podcast_voice.py` (22 tests, all passed in the voice venv).
- Default: Podcast voice for Finish is **off** until switched on (Preferences → Voice / Export menu); Enhance voice and A/B always available.

## Measured (40 s synthetic BOYA-like take)
| | LUFS | TP dBTP | LRA | Noise floor | SNR |
|---|---|---|---|---|---|
| Raw | -22.7 | -0.2 | 16.7 | -41.9 dBFS | 22.6 dB |
| Podcast (AI) | -16.3 | -1.5 | 6.3 | -80.3 dBFS | 70.0 dB |
| Studio max (before the streak fix) | -16.2 | -1.5 | 5.9 | -77.0 dBFS | 66.5 dB |
| ffmpeg only | -16.2 | -1.4 | 6.5 | -38.9 dBFS | 28.6 dB |

## TODO
1. [x] Run the full Python suite cleanly: `cd khordegir-studio && pytest -q` (nothing else running, 2026-12-09): **148 passed, 2 skipped** in 6 min 15 s (skips: numpy-only voice test under system Python, jsonschema-only style-kit test). `test_studio_timeline` passed without changes — the earlier 0.4 s miss was CPU load from a parallel job, tolerance left as is. `tests/test_podcast_voice.py` in the voice venv (has numpy): 22 passed. Root `npm test`: 66/67 (stageRenderer fails: no headless Chromium, pre-existing). Desktop `npm test`: passed.
2. [x] Studio UI checked headless (Playwright, real voice venv, 2026-12-09) — screenshots in the handoff folder `ui-final-*.png`: Export menu voice items, Preferences → Voice (renders immediately; AI status line fills in after ~3 s), Recordings 🎙 Enhance voice / A/B, A/B preview (players + spectrograms). The earlier "Preferences didn't render" was screenshot timing, not a UI bug (the dialog and Voice pane render at once). Fixed: in the A/B result the long log pushed the players below the fold — the log is now capped (22vh, scrolled to its final ✓ lines) when the A/B players are shown. Note: 🎙 (and the existing Timeline icon) show as a box only in the headless sandbox, which has no emoji font; normal desktops render them.
3. [ ] **Open:** test on a REAL BOYA mini recording on the NVIDIA machine; judge by ear with the A/B preview; measure GPU speed and VRAM; tune preset EQ/compression if needed.
4. [x] Default decided: Podcast voice for Finish is now **OFF by default** (`PREFS_DEFAULTS['voice'] = False`, Studio `DEFAULTS.voice = false`); the user enables it in Preferences → Voice or Export → *Podcast voice on finished videos*. Preset/strength/loudness defaults unchanged (podcast · auto · -16 LUFS); Enhance voice / A/B always work. CLI `finish` was already opt-in (`--voice`). Tests + READMEs + STUDIO-FEATURES updated.
5. [x] Faint broadband streaks at declipped moments reduced: when a take clips, the podcast chain now splits off the band above 8 kHz (Linkwitz-Riley `acrossover`, sums flat) and runs an adaptive `afftdn` (nr 12, tn=1) on it only (`plan()['declip_hf_nr']`). On the 40 s synthetic take: HF spikes in the 1st clipped burst 66 → 38, HF level in the bursts −2 dB, the floor between words above 8 kHz −8 dB; sibilance outside the bursts −1.9 dB (de-esser follows anyway). Measurements unchanged: Podcast −16.3 LUFS · −1.5 dBTP · LRA 6.3 · floor −80.3 dBFS · SNR 70.0 dB; ffmpeg-only −16.2 · −1.4 · 6.5 · −38.9 · 28.6. The few bright full-height streaks inside the loudest clipped syllables remain (distortion the declipper cannot rebuild) — judge on the real BOYA take (item 3).
6. [ ] **Open:** room echo is a DSP expander only — consider an AI dereverb option (e.g. a ClearerVoice/other Apache/MIT dereverb model).
7. [ ] **Open:** DeepFilterNet3 backend: verify (no Py3.12 wheels; breaks on torchaudio >= 2.6) or remove.
8. [ ] **Open:** optionally connect the slide editor's Node voice-polish presets (`lib/audioEnhance.js`) to this engine.
9. [ ] **Open:** verify packaged AppImage paths for the voice venv and model cache.
