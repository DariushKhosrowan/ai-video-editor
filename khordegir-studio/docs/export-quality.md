# Export quality — "Smallest upload" and "Upload (smaller, same look)"

Studio → **Export… → Video → Quality** (or `khordegir finish --quality …`):

| Level | What it is | When |
|---|---|---|
| **Smallest upload (AV1/HEVC, recommended for slow connections)** (default) | SVT-AV1 preset 5 CRF 36 (or x265 slow CRF 24) + AAC 128k; H.264 Upload when neither encoder works here | slow upload lines: the smallest file that still looks the same |
| Upload — smaller, same look | x264 CRF 21 + `aq-mode=3` + a peak-bitrate cap near YouTube's recommended upload rate | everything that goes to YouTube |
| High | CRF 18 (the old default) | an archive copy, or a file you will edit again |
| Best | CRF 15 | the biggest file, a master |
| Smaller file | CRF 23 | visibly softer; previews only |

YouTube re-encodes every upload (to ~2.5–4 Mbit/s for 1080p), so the bits a CRF 18 file spends above what YouTube keeps
only make the upload longer and more fragile. The Upload level keeps the picture the same and drops that excess.

## What the Upload level does

* **CRF 21** instead of 18 — the main saving.
* **`-x264-params aq-mode=3`** — adaptive quantisation that also biases towards dark and flat areas: the vignettes,
  skies, dark gradients and titles of calm documentaries keep their bits (no banding), noise and fine paper texture give
  some up. At the same CRF it was both smaller and scored higher than the default AQ.
* **A peak cap** (`-maxrate` / `-bufsize` = 2× maxrate): 10 Mbit/s for 1080p30 (15 at 48–60 fps), 6 for 720p,
  18 for 1440p, 45 for 4K — a little above YouTube's recommended SDR upload rates (8 / 12 / 16 / 35–45). Calm footage
  never reaches it (same bytes with and without the cap outside a burst); it only holds back a pathological burst
  (a grainy pixel-dissolve) so the size stays predictable.
* Same `-preset medium` (preset *slow* saved only ~4% more for ~40% longer encodes), same AAC 192k, `+faststart`.
* **NVENC** (when Preferences → Performance picks the NVIDIA GPU): `-preset p6 -tune hq -rc vbr -cq 22 -b:v 0` + the same
  cap + `-rc-lookahead 32 -spatial-aq 1 -temporal-aq 1 -bf 3`. (`-b_ref_mode middle` / `-multipass` are left out: older
  GPUs reject them, and a rejected GPU encode falls back to the much slower CPU.) VAAPI / Quick Sync / VideoToolbox /
  AMF get CRF 21 in their own constant-quality mapping (docs/performance.md).
* Applied to every **final** encode of an export: the plain transcode, the logo burn-in, a flagged session joined as
  recorded, and the crisp re-render's final reel. Intermediates (per-beat segments, CRF 16) are untouched; the cache
  keys and step options of Best / High / Smaller are exactly what they were (the Upload level gets its own cache entry).
* Before a YouTube upload the log says the file's size and average bitrate; a file above the cap for its size gets a
  hint to re-export with Upload. Nothing is ever re-encoded behind your back.

**Default (v1)** — new installs and the built-in profiles used Upload (Smallest upload since v2, below). Settings saved before it existed had `high` only as
the old default, so that moves to Upload once (`exportQualityV` in prefs, `x-qualityV` in profiles); pick High again
and it stays High.

## Benchmark

1080p30, 60 s, made from the bundled photos the way the Studio's calm/documentary styles look: slow Ken Burns zoom +
pan over 4K-upscaled photos (handwriting, newspaper, a topographic map, landscapes), fading serif chapter titles,
1 s crossfades and one pixel-dissolve. A second clip adds per-frame film grain (`noise=alls=3`, harsher than the
stage's 12 fps grain tile). Reference: the lossless source. libx264 (ffmpeg 7.1), 2 CPU threads. No libvmaf in this
build, so SSIM, PSNR and XPSNR (perceptually weighted PSNR) are reported.

| Encode | Size | Saved vs CRF 18 | Mbit/s | SSIM vs source | PSNR vs source | SSIM vs the CRF 18 file | Encode time |
|---|---|---|---|---|---|---|---|
| **CRF 18 medium (old default)** | 50.9 MB | — | 6.79 | 0.9705 | 34.30 dB | — | 139 s |
| CRF 20 medium | 40.2 MB | 21% | 5.36 | 0.9685 | 34.21 dB | 0.988 | 126 s |
| CRF 20 medium aq3 | 38.1 MB | 25% | 5.07 | 0.9685 | 34.11 dB | 0.988 | 131 s |
| CRF 20 slow | 38.8 MB | 24% | 5.17 | 0.9688 | 34.22 dB | 0.989 | 175 s |
| CRF 21 medium aq3 | 33.4 MB | 34% | 4.46 | 0.9673 | 34.03 dB | 0.987 | 124 s |
| CRF 21 slow aq3 | 32.1 MB | 37% | 4.28 | 0.9677 | 34.04 dB | 0.988 | 170 s |
| CRF 21 medium aq3 + 8M cap | 25.9 MB | 49% | 3.45 | 0.9647 | 32.26 dB | 0.984 | 124 s |
| **Upload: CRF 21 medium aq3 + 10M cap** | **26.4 MB** | **48%** | 3.52 | 0.9652 | 32.60 dB | 0.985 | 189 s* |
| *grain clip (30 s)* CRF 18 medium | 35.6 MB | — | 9.49 | 0.9548 | 36.53 dB | — | 92 s |
| *grain clip (30 s)* **Upload** | **17.3 MB** | **51%** | 4.61 | 0.9525 | 36.36 dB | 0.983 | 81 s |

\* timings are noisy: the machine was running tests at the same time.

Where the cap acts: the 3 s pixel-dissolve alone was ~17 MB of the CRF 18 file (40 Mbit/s). **Outside it the capped and
uncapped Upload files are the same size (23.1 MB vs 34.0 MB for CRF 18: 32% smaller)** and score the same:

| Frames outside the dissolve | mean SSIM | mean PSNR | XPSNR (Y, whole clip) |
|---|---|---|---|
| CRF 18 | 0.9726 | 41.8 dB | 35.0 dB |
| Upload (CRF 21 aq3, with or without the cap) | 0.9697 | 40.5 dB | 34.3 dB (34.1 with the cap) |

So: about **a third smaller on clean calm footage, half on grainy footage, and burst-heavy files are bounded by the
cap**, for an SSIM change of ~0.003 against the source (SSIM ≥ 0.983 against the CRF 18 file). Side by side at 100%
(source / High / Upload) the frames are indistinguishable:

![source / High / Upload crops](export-quality/compare.jpg)

## Smallest upload (AV1 / HEVC) — the default

For a slow upload line (~50 KB/s) the upload, not the encode, is the long part, so the default spends encode time to
cut bytes: a newer codec that YouTube accepts and re-encodes anyway.

* **Encoder, picked at export time** (`perf.smallest_encoder`): the first of `libsvtav1` → `libx265` → `av1_nvenc` →
  `hevc_nvenc` that this ffmpeg lists **and** that makes a real tiny test encode; else **H.264 Upload** (the level
  above). Software first: per bit they clearly beat the GPU encoders. `KHORDEGIR_SMALLEST=av1|hevc|h264|<encoder>`
  forces a choice (when it works). If the AV1 / HEVC encoder fails mid-export, that step is re-run with H.264 Upload and
  the log says so — the export is never lost.
* **AV1** (SVT-AV1): `-preset 5 -crf 36 -g <10 s> -svtav1-params enable-overlays=1`, `-tag:v av01`. Film-grain synthesis
  off. **HEVC** (x265): `-preset slow -crf 24 -x265-params aq-mode=3:keyint=<10 s>`, `-tag:v hvc1`. NVENC AV1 / HEVC:
  `-preset p7 -tune hq -rc vbr -cq 36 / 27` + lookahead + spatial/temporal AQ (not benchmarked: no NVIDIA GPU here).
* **Audio AAC 128k** stereo (voice-led narration + a quiet bed) on every final step of this level — plain encode, mux,
  session join, voice swap, Podcast-voice clean-up of a session (was 256k), and the music mix. Other levels keep 192k.
* Own cache keys / step options (`q: smallest`), so switching levels never serves a stale file.

### Codecs compared

20 s 1080p30 calm-documentary clip (Ken Burns over photos, serif titles, crossfades), video only; reference = the lossless
source; ffmpeg 7.1, 2 CPU threads. Size per 10 min and upload time **include the audio** (192k for H.264 levels, 128k for
AV1 / HEVC), upload at **50 KB/s** (50,000 bytes/s). Quality gate: SSIM against the CRF 18 file ≥ 0.98, and SSIM against
the source within ~0.003 of CRF 18's.

| Encode | Video Mbit/s | **MB per 10 min** | **Upload at 50 KB/s, per 10 min of video** | SSIM vs source | SSIM vs CRF 18 | XPSNR Y | Encode speed |
|---|---|---|---|---|---|---|---|
| H.264 CRF 18 (High) | 4.71 | 367 MB | 122 min | 0.9734 | — | 35.63 dB | 13 fps |
| H.264 Upload (CRF 21 aq3 + cap) | 3.35 | 266 MB | 89 min | 0.9711 | 0.9885 | 35.01 dB | 14 fps |
| HEVC x265 slow CRF 24 | 1.50 | 122 MB | 41 min | 0.9703 | 0.9861 | 34.75 dB | 4.4 fps |
| AV1 SVT p5 CRF 34 | 1.11 | 93 MB | 31 min | 0.9730 | 0.9885 | 35.19 dB | 5–7 fps |
| **AV1 SVT p5 CRF 36 — Smallest upload** | **0.99** | **84 MB** | **28 min** | **0.9724** | **0.9880** | **35.00 dB** | 5–7 fps |
| AV1 SVT p5 CRF 38 | 0.89 | 76 MB | 25 min | 0.9717 | 0.9874 | 34.80 dB | 5–7 fps |

Grainy clip (10 s, per-frame film grain `noise=alls=3`):

| Encode | Video Mbit/s | MB per 10 min | Upload at 50 KB/s | SSIM vs source | SSIM vs CRF 18 | XPSNR Y | Encode speed |
|---|---|---|---|---|---|---|---|
| H.264 CRF 18 | 9.73 | 744 MB | 248 min | 0.9578 | — | 35.81 dB | 8.5 fps |
| AV1 CRF 34 | 0.98 | 83 MB | 28 min | 0.9594 | 0.9822 | 35.01 dB | 7.2 fps |
| AV1 CRF 34 + film-grain=8 (denoise 0) | 0.98 | 83 MB | 28 min | 0.9494 | **0.9717 ✗** | 35.46 dB | **2.2 fps** |
| **AV1 CRF 36** | **0.66** | **59 MB** | **20 min** | 0.9586 | 0.9814 | 34.84 dB | 7.3 fps |

**Choice: AV1 CRF 36.** It passes the gate on both clips, scores the same XPSNR as the H.264 Upload level already
accepted as "same look", and is **~77% smaller than High / ~68% smaller than Upload** (with audio: 84 vs 367 / 266 MB per
10 min → **~28 min instead of ~2 h** to upload 10 min of video at 50 KB/s). CRF 38 passed on the clean clip too but drops
below the Upload level's XPSNR, so it was not taken. Film-grain synthesis made the same size file that fails the gate
(the synthetic grain does not match the source's grain frame by frame) and encodes 3× slower, so it stays off. HEVC is the
fallback: ~45% bigger than AV1 at the same look.

Side by side at 100% (top: clean clip; bottom: grainy clip; left H.264 CRF 18, right AV1 CRF 36). AV1 smooths a little of
the grainiest noise; text, titles, edges and textures hold:

![H.264 CRF 18 vs Smallest upload AV1 CRF 36](export-quality/compare-smallest.jpg)

### Encode time

AV1 (SVT-AV1 preset 5) and HEVC (x265 slow) encode **2–3× slower than x264 medium** (5–7 fps vs 13–14 fps for 1080p30
on 2 threads; a modern 8-core CPU is several times faster). At a slow upload line this pays back many times over: a few
extra minutes of encoding save more than an hour of upload per 10 min of video. If the export time matters more than
the upload, pick **Upload** (H.264).

### Does my ffmpeg have AV1 / HEVC?

```
ffmpeg -hide_banner -encoders | grep -E "libsvtav1|libx265|av1_nvenc|hevc_nvenc"     # Windows: findstr instead of grep
```

`libsvtav1` (AV1) or `libx265` (HEVC) listed → Smallest upload uses it. On **Windows**, the Gyan.dev **"full"** builds
include libsvtav1 and libx265; the **"essentials"** builds may not have libsvtav1 — install the full build
(`winget install Gyan.FFmpeg`, or the `ffmpeg-release-full` zip) to get AV1. macOS Homebrew and most Linux distro
ffmpeg builds include both. With neither, Smallest upload exports with H.264 Upload and says so in the log
(`quality: smallest (libx264 — no AV1/HEVC encoder works here: H.264 Upload level)`).

### How to pick it

* Studio → **Export… → Video → Quality → "Smallest upload (AV1/HEVC, recommended for slow connections)"** — the first
  entry and the default.
* CLI: `khordegir finish take.webm` (default) or `khordegir finish take.webm --quality smallest`; force the codec with
  `KHORDEGIR_SMALLEST=hevc` (or `av1`, `h264`).

**Default migration** — saved settings whose quality was only an earlier default (`high` before v1, `upload` in v1) move
to Smallest upload once (`exportQualityV: 2` in prefs, `x-qualityV: 2` in profiles); a level chosen since stays.

Tests: `tests/test_export_quality.py`.
