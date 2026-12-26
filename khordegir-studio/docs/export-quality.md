# Export quality — "Upload (smaller, same look)"

Studio → **Export… → Video → Quality** (or `khordegir finish --quality …`):

| Level | What it is | When |
|---|---|---|
| **Upload — smaller, same look** (default) | x264 CRF 21 + `aq-mode=3` + a peak-bitrate cap near YouTube's recommended upload rate | everything that goes to YouTube |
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

**Default** — new installs and the built-in profiles use Upload. Settings saved before it existed had `high` only as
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

HEVC (libx265 / hevc_nvenc) was not added: YouTube accepts it, but H.264 is the safest upload and the Upload level
already reaches the target without a codec change.

Tests: `tests/test_export_quality.py`.
