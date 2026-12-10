# Podcast "Studio Voice" v3 — handoff (branch `voice/podcast-v3`, NOT merged)

Stopped early on purpose: the daily usage budget was near its limit (89 %+ of the daily quota, stop rule ≥ 95 %), and
v3 does **not yet beat v2 on every metric**, so no PR/merge was made. Everything below is committed on the branch.

## Done (in `khordegir-studio/khordegir/voice_enhance.py`, `live_ui/studio.js`, tests)
- 5 new adjustable stages, each with **Auto** (default) + slider, CLI flag, studio pref, included in *Reset to best*
  (Reset sets every pref to "auto", generic over `CONTROLS`):
  `plosive` (De-plosive, `--plosive`, `voicePlosive`), `hum` (Hum removal 50/60 Hz, `--hum`, `voiceHum`),
  `repair` (Clicks & crackle repair, `--repair`, `voiceRepair`), `level` (Level riding, `--level`, `voiceLevel`),
  `tube` (Tube warmth, `--tube`, `voiceTube`; Auto = off on Podcast/Light, 15 % on Studio max).
- Analysis: mains-hum detector (`HUM_PROBES`: Q20×2 band-passes at 40/50/60/70 Hz in the pauses → `hum_hz`, `hum_db`; hum if ≥ 8 dB).
- Hum: notches at f0 + 2nd harmonic (Q 30+6k, 4-20 dB) **before** the AI (`hum_stage` "pre"; "post" also supported).
  Measured: 20 notches up to 1 kHz → ESTOI 0.744→0.693; post-AI notches → ESTOI 0.728; f0+2nd pre-AI → 0.743.
- De-plosive: `adynamicequalizer` low shelf (detect < 60 Hz, adaptive threshold), Auto 20 %.
- Split-band de-ess: `adynamicequalizer` at 6.5 kHz (adaptive) at 0.5× the de-ess amount + the classic `deesser` at 0.6×.
- Clicks: `adeclick` now also driven by the Repair control (threshold from breath/repair).
- Declip: HF streak smoothing scales with clipping (12-20 dB afftdn above 8 kHz).
- Tube warmth: unity-slope asymmetric tanh via `aeval` (2nd harmonic) + DC high-pass + small 220 Hz lift.
- **Loudness lock** (`lock_loudness`): after the 2-pass loudnorm, measure and trim with gain + 4× oversampled limiter
  until within 0.1 LU → LUFS now exact (-16.0 on both takes; v2 was -16.3 on the bench). Gain only: sync unchanged.
- Tests: updated `test_dsp_filter_two_pass_chain` (HF nr scales), light preset keeps leveller off; plan/control tests pass
  (10/10 fast subset). **The full voice suite was not re-run after the last tuning** (2 failures earlier were fixed: see git log).
- Bench scripts: `bench/voice-v3/` (gen_hard.py = harder synthetic lav take; metrics3.py adds LSD, hum, plosive, sibilance).
- A/B sample (raw → v2 → v3, 10 s, hard take): `/workspace/work/podcast-voice-v3/samples/ab-hard-raw-then-v2-then-v3-10s.mp3`.

## Measurements (CPU, MossFormer2_SE_48K, Podcast Auto). ESTOI/DNSMOS vs clean reference; LSD lower = better;
plosive/sib = dB vs the clean voice (0 ideal)
| take | ver | LUFS | TP | floor dBFS | SNR | STOI | ESTOI | SIG | BAK | OVRL | LSD | plosive | sib |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| bench 20 s | v2 | -16.3 | -1.5 | -71.8 | 61.6 | 0.892 | 0.744 | 3.28 | 4.02 | 2.99 | 6.08 | -1.8 | 5.9 |
| bench 20 s | v3 | -16.0 | -1.3 | -72 | 62 | 0.893 | 0.743 | 3.26 | 3.98 | 2.96 | 6.10 | -2.9 | 1.3 |
| hard 20 s | raw | -15.2 | +0.1 | -36.1 | 28.1 | 0.805 | 0.585 | 3.37 | 2.53 | 2.37 | 15.45 | 9.9 | 5.6 |
| hard 20 s | v2 | -16.0 | -1.5 | -62.9 | 52.7 | 0.845 | 0.651 | 3.31 | 3.99 | 2.99 | 5.72 | 1.9 | 8.4 |
| hard 20 s | v3 | -16.0 | -1.4 | -59.9 | 49.7 | 0.846 | 0.656 | 3.32 | 4.01 | 3.02 | 5.58 | 0.7 | 4.6 |
Regressions still open: bench OVRL -0.03 / BAK -0.04 / ESTOI -0.001; hard noise floor +3 dB (SNR -3 dB).
Interesting: notching hum harmonics to 1 kHz before the AI gave bench DNSMOS OVRL 3.17, BAK 4.09, floor -75, SNR 65 but ESTOI 0.693.

## Exact next steps
1. Find the hard-take floor regression (-59.9 vs -62.9): ablate with `bench/voice-v3/abl2.py <src> <out> key=json…`
   (plan overrides: `hum_hz=0`, `plosive=0`, `deess_dyn=0`, `declip_hf_nr=12`, `hum_stage="post"`), measure with
   `metrics3.py clean.wav out.wav` and the report's `after.noise_floor`. Suspects: pre-AI hum notches changing the AI
   output, adaptive dynamic EQs, declip_hf_nr 20.
2. Bench DNSMOS: `deess_dyn=0` gave OVRL 2.95-3.0; consider enabling the split-band de-ess only when sibilance is
   excessive (needs a better detector than `tone.sib`: e.g. 95th-pct 5-9 kHz frame level over the speech median).
3. Run the full suite: `cd khordegir-studio && /workspace/work/voice-venv/bin/python -m pytest -q tests/test_podcast_voice.py`
   (takes > 2 min; run in the background), add tests for: hum detection (`summarize` with h40-h70 bands), `hum_filters`,
   `tube_filters`, `lock_loudness` (LUFS within 0.1), new controls in `PREFS_DEFAULTS`/CLI flags.
4. Re-check A/V sync with the alignment test (`-k align`): loudness lock is gain + `alimiter latency=1` only.
5. When v3 ≥ v2 on every metric: update README/STUDIO-FEATURES, PODCAST-VOICE-TODO.md, open PR to master, merge.
6. Still open from v2: real BOYA take by ear, AI dereverb (SGMSE+, GPU), rustle-specific repair (not implemented —
   only clicks/crackle; the AI removes most rustle), `lib/audioEnhance.js`, AppImage paths.
