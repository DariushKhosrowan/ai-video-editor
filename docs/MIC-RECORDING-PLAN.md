# Microphone recording — best possible voice takes (plan)

Owner request (2027-01-01): *"Please make sure that the microphone record is doing the records in the best possible way."*
Context: calm history narration / podcast voice recorded in the Studio (Record button, takes, Export → Podcast voice /
"Normalize only, -16 LUFS"). BOYA mini lav (often in a laptop combo jack), Europe (50 Hz mains).

Branch `feature/mic-recording` (worktree `/workspace/work/mic-recording`). Rule: commit + push after every phase /
meaningful step; this checklist carries the status and commit hashes.

## Phases

| # | Phase | Status | Commits |
|---|-------|--------|---------|
| 0 | This plan | done | (this commit) |
| 1 | Audit: full mic path traced + measured with a synthetic fake mic in headless Chromium; findings with repro | done | (this commit) |
| 2 | Fixes + mic settings (lossless raw voice capture, auto channel detect, toggles, level coach, test mic, per-device memory) | todo | |
| 3 | Export voice chain check (HPF, gentle denoise, de-ess, -16 LUFS / -1.5 dBTP, no double processing); room-tone test | todo | |
| 4 | Tests (pytest + Playwright fake mic) + docs "Setting up your microphone" in STUDIO-FEATURES.md | todo | |
| 5 | Related suites + batches of the full suite; PR + merge; local server on new master | todo | |

## Findings (phase 1)

Repro: `PLAYWRIGHT_BROWSERS_PATH=/workspace/work/.pw-browsers python3 khordegir-studio/tools/mic_audit.py --case default
stereo-left-auto browser-clean-on --seconds 10` (fake mic = synthetic 48 kHz file: room noise -62 dBFS, 50 Hz hum, DC
0.003, calm voice peaks ≈ -10 dBFS, two loud words ≈ -2 dBFS, 2 kHz sync clicks every 5.5 s). Report in `/tmp/mic-audit/report.json`.

Two recording paths:
* **Desktop app (Linux, native recorder)** — `desktop/lib/ffargs.js`: PulseAudio source straight into ffmpeg, 48 kHz
  24-bit, **lossless FLAC** in the take, no browser processing, wall-clock stamps + `aresample=async` (drift-safe). Good.
* **Browser / Studio page** — `live_ui/studio.js` `micStream()` → `MediaRecorder` (192 kb/s) → chunks to `/live/rec/append`.

What is already right (kept): browser echo cancel / noise suppression / AGC **off by default** (one "clean" switch);
native sample rate (no forced 48 kHz resampler); Left/Right channel pick through a WebAudio splitter; level meter
(peak + RMS + hold + clip ring) with clip / silence / too-quiet warnings while recording; Sound check (room tone,
noise floor, SNR, hum, RT60, one-sided stereo advice); idempotent chunk upload + IndexedDB crash copy; last chunk is
awaited before stop (file 11.97 s vs clock 12.03 s — nothing lost); no drift in a take (click gaps exactly 5.500 s).

Problems found (browser path unless stated):
1. **Lossy voice only** — the take's voice is Opus (Chromium: `audio/mp4` = Opus in MP4, 2 ch, ~200 kb/s) or AAC
   (Chrome builds with AAC). Transparent to the ear, but the Podcast voice chain then works on a decoded lossy copy and
   the export encodes a second time. No untouched lossless voice file exists (the desktop app has one).
2. **Mono mic recorded as 2 channels** — `channelCount: {ideal: 1}` is ignored (track settings: channelCount 2), so a
   mono lav is stored as two identical channels (half the bitrate per channel).
3. **One-sided stereo interface in Auto = voice in one ear** — stereo-left-auto: channel RMS [-28.4, -72.7] dBFS; the
   take is stereo with the voice on the left only. *Normalize only* keeps that stereo layout (finished podcast in one
   ear; EBU R128 reads it 3 LU low); Podcast voice downmixes at -3 dB and adds the empty input's hiss. The footer meter
   (AnalyserNode down-mix) reads it ~6 dB low, so the coach says "too quiet". Desktop app Auto = Pulse mono mix, same
   -6 dB + hiss. Detection existed only inside Sound check.
4. **Saved mic missing → Record fails** — `deviceId: {exact}` of an unplugged / renamed mic throws OverconstrainedError;
   no fallback by label or to the system default.
5. **Mic unplugged during a take** — no handler (except in the L/R splitter path): the take keeps recording silence;
   only the 8 s "no sound" warning fires. Device list not refreshed on `devicechange`.
6. **Browser processing is all-or-nothing** — one "clean" switch for echo cancel + noise suppression + AGC; cannot keep
   e.g. echo cancel for a call-style setup without AGC pumping.
7. **No quick "hear yourself" test** — Test microphone shows the meter only; no 5 s record + playback, no per-device
   memory of channel / processing.
8. Opus/AAC decoders overshoot a little on loud words (decoded peak can pass the captured peak) — irrelevant once the
   lossless voice is used.
9. `browser-clean-on` in headless Chromium: the fake device reports AEC/NS/AGC false even when requested (APM is not
   applied to the fake capture) — processing toggles can only be verified with a real mic.
10. Known failing `test_podcast_sound` room-tone test: **passes now** (16/16 in `tests/test_podcast_sound.py`).

## Decisions

_to be filled in_
