# Smart mix — background music under the voice, set automatically

**Where:** Export… → Background music → *Level: Auto (smart)* (the default) · *Strength: Subtle / Balanced /
Music-forward* · Export… → 🎧 Listen to the mix → *Mix* row (the same two settings) · Preferences → Music.
**Engine:** `khordegir/smart_mix.py` (analysis, plan, render, limiter), wired in `music.smart_mix` (Finish's music step and
`khordegir music`) and `mix_preview._music` (Listen to the mix).
**CLI:** `khordegir finish take.webm --music dark-secret [--music-mix auto|manual] [--music-strength subtle|balanced|forward]`,
`khordegir music video.mp4 --track strain [--mix auto|manual] [--strength …]`.

You choose the music; Smart mix decides how loud it is, moment by moment, the way a broadcast or podcast engineer rides
a bed under a presenter. Nothing to set by hand.

## What it does

1. **Listens first.** The voice: where you speak (energy above the room's noise floor + spectral flatness, smoothed —
   breaths and commas stay "speech"), its loudness (ITU-R BS.1770 / EBU R128: K-weighting, gated integrated,
   momentary 400 ms, short-term 3 s), its spectral centroid and formant energy. The music bed as it lies under the
   video: loudness, how much of its energy sits in the 1–4 kHz speech-presence band, its section changes, and each
   track's tempo. Analysis runs at 16 kHz in 10 ms frames and streams, so a 2-hour video never sits in memory.
2. **Sets the levels** relative to the voice (LU = loudness units under the voice's integrated loudness):

   | | Subtle | Balanced (default) | Music-forward |
   |---|---|---|---|
   | under speech | 21–27 LU | **18–24 LU** | 15–21 LU |
   | pauses ≥ 1.2 s rise toward | 11–15 LU | **8–12 LU** | 5–9 LU |
   | intro, outro, gaps ≥ 4 s | 7 LU | **4 LU** | 1 LU |

   Within each range, music that is busier in the speech band goes lower. Loud sections of the music are ridden down
   (half their excess over the bed, at most 4 dB).
3. **Ducks like a person.** The gain curve is computed from the analysis, not by a compressor: the duck starts 0.25 s
   before the first word (look-ahead), attack ~80 ms, hold 0.25 s after the words, release ~500 ms. Gaps under 1.2 s
   never move the music, so breaths and commas don't pump. The curve is smoothed and interpolated per sample (no
   zipper noise).
4. **Carves room for the words.** While speech is active the music gets a 2–5 dB dynamic EQ dip (Q 1) centred on your
   voice's measured centroid (clamped to 1–4 kHz) — deeper for busy music or a dull voice — and a gentle −1.5 dB on
   the music's centre (mid/side), so it widens away from the centred voice. Both let go when you stop talking.
5. **Musical edits.** Fades in and out (never an abrupt cut), a gentle swell in the pause at a chapter change (from the
   take's beat timings + the project's chapter titles, when both exist), and a bed shorter than the video loops on
   whole bars with a bar-long crossfade (tempo from the track; tracks without a clear beat loop before their tail).
6. **Lands on the target.** The whole mix is gained to the profile's loudness (−16 LUFS podcast, −14 YouTube … the
   Podcast voice / voice file loudness) and passes a look-ahead true-peak limiter (4× oversampled peak detection,
   ceiling −1.5 dBFS so the AAC stays ≤ −1 dBTP). If the measured result is more than 0.3 LU off, it renders once more
   with the gain corrected. Same input → bit-identical output.
7. **Reports.** `<video>.smart-mix.json` next to the MP4 (voice LUFS, music LU under the voice in speech and in pauses,
   duck depth, carve, sections, loops, final LUFS / dBTP, limiter work) and one line in the Export result and in
   Listen to the mix: *Smart mix: music 21 LU under voice, ducks 9 dB, final −14.0 LUFS / −1.6 dBTP*.

## Manual still works

*Level: Manual* (or `--music-mix manual`, or an explicit `--music-level` / `--music-duck`) mixes exactly as before: the
level in dB under the speech reference and the side-chain duck. Settings saved before Smart mix existed keep their
manual mix when their level or duck had been moved off the old defaults (−14 dB / 9 dB); the **Sleep Stories** profile and
the `sleep` preset stay a constant, unducked bed. Everything else is Auto.

## Speed and memory

Rendering streams 5 s chunks between ffmpeg pipes (voice, the bed + its band-pass at the carve frequency, the encoder);
peak memory ~100 MB whatever the length. A 10-minute synthetic video mixes in ~24 s on the test machine, most of it
ffmpeg decoding the music and encoding AAC. numpy is required (`pip install numpy`); without it the classic manual mix runs
and the log says so.

## Measured on the synthetic test signals (tests/test_smart_mix.py)

Harmonic "voice" with syllable rhythm, 4 s talk / 1.5 s pause; a bed with a chord, a 120 BPM hi-hat and a 2 kHz line:

| target | strength | music under speech | in pauses | final (ffmpeg ebur128) |
|---|---|---|---|---|
| −14 LUFS | Balanced | 22.4 LU | 8.9 LU | −14.0 LUFS / −6.0 dBTP |
| −16 LUFS | Balanced | 22.4 LU | 8.9 LU | −16.0 LUFS / −8.0 dBTP |
| −14 LUFS | Subtle / Music-forward | 25.4 / 19.4 LU | 11.9 / 5.9 LU | −14.0 LUFS |
| −14 LUFS, 14 dB plosive spikes | Balanced | 22 LU | — | −14.0 LUFS / −1.4 dBTP (limiter −9 dB on the spikes) |

## Export page tidy-up (same release)

Each optional section of Export… (Listen to the mix, Podcast voice, External voice enhance, Background music, Logo
watermark, Extras, Upload + schedule) is one header row — its switch and a one-line summary such as
*Auto (smart) · Balanced · Dark Secret*. The details show only while the section is switched on; the ▸ button (click,
Enter / Space) or a click on the header folds and unfolds it by hand, remembered per section. A section that is off stays
folded. No setting was renamed or removed.
