# Podcast voice — status and remaining tasks (handoff)

## Normalize only + instant A/B (branch `feat/voice-normalize-only`) — 2026-12-22
Loudness normalisation that does NOT change the sound: `voice_enhance.normalize_only` (preset/mode `normalize`).
Two passes: `ebur128` (integrated LUFS + 4× true peak) on the whole take → ONE `volume` gain to the target (default
-16 LUFS); only when `true peak + gain` would pass the ceiling (`min(user ceiling, -1.5 dBTP)`) a 4×-oversampled
`alimiter` (no make-up, `latency=1`) catches the peaks; ≤ 2 gain-only trims put the loudness back within 0.1 LU.
Channels and sample rate are kept; video stream copied. Everywhere a voice preset is chosen: Preferences → Voice,
Export → Podcast voice, `finish --voice normalize`, `enhance-voice --preset normalize [--analyze|--preview]`.
Music under the voice: `finish` passes `voice_lufs` to the mix when the voice target is not -16, so the bed level and
the ducking threshold move with the voice (unchanged graph at -16).
Instant A/B: `POST /live/voice/normalize-preview` {recording, start|"auto", seconds, lufs, truePeak, warm} → the
take is scanned once (loudness + the 25 s with most speech, cached in `<recordings>/.voice-preview/scan-*.json`), then
only the excerpt is cut and gained (~0.6 s; 20-min take: first scan ~7 s, done in the background when the panel opens).
UI: *Hear it first* panel (Original / Normalized on one playhead, level-matched option, before/after LUFS + true peak).
Tests: `tests/test_voice_normalize.py` (15).
**Open:** heavy-crest takes (e.g. -38.5 LUFS / -19.4 dBTP → +22.5 dB) need ~4-5 dB of true-peak limiting on the
loudest peaks at -16 LUFS — judge by ear with the A/B; a lower target (-19) avoids it.

## v3 (branch `voice/podcast-v3`, merged to master) — 2026-12-10
See `docs/PODCAST-VOICE-V3-HANDOFF.md`. New De-plosive / Hum / Clicks & crackle / Level riding / Tube warmth controls,
split-band de-ess, loudness lock (exact LUFS), harder synthetic lav benchmark (`bench/voice-v3/`).
**Done:** hard-take noise floor regression fixed (hum notches moved after the AI + 2 dB deeper pause expander:
-64.6 dBFS vs v2 -62.9); split-band de-ess and de-plosive now Auto only on takes with excess sibilance (`sib_peak` ≥ -3 dB)
or pops (`pop_db` ≥ 17 dB) → bench DNSMOS ≥ v2; v3 ≥ v2 on every metric on both takes (ESTOI/STOI within 0.002 at the
best alignment); 4 new tests (detectors, hum placement, controls/prefs/CLI, loudness lock + 0 ms sync with all v3 stages).
**Open:**
1. [ ] Judge v3 by ear on a REAL BOYA mini take (A/B) — all numbers so far are synthetic; check the `sib_peak` / `pop_db`
   thresholds on real takes (they were set on two synthetic takes with ~2-4 dB margin).
2. [ ] Rustle-specific repair (only clicks/crackle are repaired; the AI removes most rustle).
3. [ ] Hum detector on the 20 s bench (no injected hum) fires at 9.6 dB (likely low rumble); harmless after the AI, but
   worth a stricter probe on real takes.

## v2 (branch `feature/podcast-voice-v2`, PR "Podcast voice v2: auto-tuned, fully adjustable") — 2026-12-09
**Done:**
- Every stage adjustable (`voice_enhance.CONTROLS`), persisted in studio prefs (`voiceDenoise`, `voiceAiMix`, `voiceDereverb`,
  `voiceHighpass`, `voiceWarmth`, `voicePresence`, `voiceAir`, `voiceDeess`, `voiceCompress`, `voiceBreath`, `voiceTruePeak`,
  `voiceLufs`), CLI flags (`enhance-voice --denoise/--ai-mix/--dereverb/--highpass/--warmth/--presence/--air/--deess/--compress/--breath/--true-peak`,
  `finish --voice-…`), Studio Preferences → Voice (Auto tick + slider per stage, true-peak slider, LUFS -14/-16/-19/-23,
  **↺ Reset to best**) and Export menu (*Podcast voice: reset to best*). Presets (podcast/light/max) = starting points for Auto.
- **Auto** = default/best: `plan()` sets every stage from the analysis (SNR → noise reduction + AI wet/dry, RT60 → dereverb,
  rumble/low-end → high-pass, tone/tilt/sibilance → warmth/chest/presence/air/de-esser, LRA → compression, clipping → declip).
  Amount/value sliders override; tone sliders are dB offsets on Auto. Tuned for a BOYA mini lav (chest dip 800 Hz, 90 Hz HP on
  boomy takes, de-harsh 7.5 kHz, air only after the AI removed the hiss, breaths only ducked, slow soft-knee dynamics).
- Dereverb: **no permissive AI dereverb model was installed/verified** (ClearerVoice has none; SGMSE+/StoRM are heavy diffusion
  models, not tried). Added **WPE** (nara-wpe, MIT, numpy, CPU ~0.08× real time) in the voice worker + expander; ESTOI +0.02 on the test take.
- **DeepFilterNet3 removed** (deepfilterlib has no Py3.12 wheel / needs Rust; df breaks on torchaudio ≥ 2.6).
- Fixed A/V alignment: afftdn delayed audio by 25 ms (pad+trim now), alimiter by 3 ms (`latency=1`); limiter now 4× oversampled.
- Breath ducking (numpy) + mouth-click repair (adeclick) behind the *Breaths & mouth clicks* control.
- Measurements v1 vs v2 (20 s synthetic BOYA-like take, CPU): see `/workspace/work/podcast-voice-v2/measurements.md`
  (v2 Podcast: ESTOI 0.744 vs 0.726, DNSMOS OVRL 2.99 vs 2.95, noise floor -71.8 vs -67.7 dBFS, A/V shift 0 vs 2.9 ms).
- Tests: `tests/test_podcast_voice.py` 30 tests (8 new: controls, Auto, true peak, prefs→CLI, breaths, WPE, alignment, end-to-end).

**Open (v2):**
1. [ ] Judge v2 by ear on a REAL BOYA mini take (A/B preview) on the NVIDIA machine; adjust Auto targets in `PRESETS` /
   `plan()` if needed (esp. `snr_target`, chest dip, air lift, breath detector thresholds in `voice_ml.breath_mask`).
2. [ ] Studio UI headless screenshots of the v2 Voice pane: not taken — the sandbox's Chromium lacked system libs
   (libatk, libXcomposite, libXdamage, libatspi) and apt had no package lists. Script ready: `/workspace/work/podcast-voice-v2/src/ui_v2.py`.
3. [ ] "Studio max" (SR_48K super-resolution) not re-measured in v2: too slow on the 2-core sandbox CPU (>115 s for 20 s).
4. [ ] Optional: try a permissive AI dereverb on GPU (e.g. SGMSE+ WSJ0-Reverb checkpoint, MIT) and compare with WPE.

## v1 (merged, PR #16)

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
6. [x] v2: WPE dereverb (nara-wpe, MIT) added; no permissive AI dereverb verified (see v2 notes).
7. [x] v2: DeepFilterNet3 backend removed (not installable on Py3.12 / torchaudio >= 2.6).
8. [ ] **Open:** optionally connect the slide editor's Node voice-polish presets (`lib/audioEnhance.js`) to this engine.
9. [ ] **Open:** verify packaged AppImage paths for the voice venv and model cache.
