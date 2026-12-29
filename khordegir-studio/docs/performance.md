# Performance: a smooth app while exporting, GPU when it helps, battery-friendly on battery

**File → Preferences → Performance** (saved the moment you pick it; ↺ Reset this section to defaults).

## Performance mode

| Mode | What an export / render does |
|---|---|
| **Auto — GPU on AC power, power-saving on battery** (default) | Plugged in: encodes on the graphics card (NVIDIA **NVENC**, video decoded on **CUDA**), the onboard GPU (**VAAPI** / **Quick Sync**) as the next choice, the CPU last. On battery, below 30 %, or with the battery (≥ 45 °C) or the NVIDIA GPU (≥ 85 °C) hot: never the graphics card — the onboard GPU (or the CPU), half the threads, a lower priority (nice 15, idle-ish disk) and one export at a time. |
| **Prefer GPU** | The graphics card, else the onboard GPU, whatever the power source. |
| **CPU only** | libx264 on the CPU, never a GPU encoder. |
| **Keep my computer responsive** | A GPU encoder when there is one, the lowest priority (nice 19, ionice 7), half the cores, one job at a time. |

In **every** mode:

* exports, renders and the other heavy steps start **below the app's priority** — `nice -n 10 ionice -c2 -n4` on Linux
  (background exporter and in-Studio runs alike), a below-normal priority class on Windows, `nice` on macOS;
* ffmpeg gets **cores − 2 threads** (at least 1), so the window always has cores to draw with;
* when the whole computer is busy (CPU above 85 % for 5 s, smoothed over ~3 s; it lets go below 60 % for 10 s — no
  flapping), a step that would have run on the CPU goes to a GPU encoder the mode allows, the threads are halved, the
  priority drops a little more and only one export step runs at a time.

## The job panel line

A running job shows, under its progress, what encodes it and why — for example

* `⚡ Using GPU (NVENC · NVIDIA GeForce RTX 4060 Laptop GPU) — CPU 38% · on AC power`
* `🔋 Using onboard GPU (VAAPI · Intel (onboard)) — CPU 92% · power-saving: on battery 64% · lower priority so the app stays smooth`
* `🖥 Using CPU (6 threads) — CPU 71% · CPU only (your choice)`

The CPU figure is live (the background exporter samples `/proc/stat` every half second and writes
`~/.khordegir/perf-status.json`).

## Safe switching, no redone work

The encoder is chosen when each ffmpeg command starts — one per step, and one per rendered beat segment of a crisp
re-render — and never changes inside a file. Beat segments are re-encoded by the final concat, so a render whose
segments were made partly on the GPU and partly on the CPU is one consistent H.264 file. Finished steps and beats are
kept by the resumable step engine as before (`docs/resumable-jobs.md`).

**When the GPU fails** the command is run again on the CPU at once (same output, same quality) and that backend is
remembered as broken in `~/.khordegir/gpu-failures.json` (skipped until ffmpeg or the driver changes, or a week
passes; **Try the GPU again** in Preferences clears it). A streaming encode (frames piped from the slide renderer) cannot
be replayed: it prints `GPU encoder failed — retrying this step on the CPU`, the background exporter re-queues the step,
and the step resumes on the CPU at the beat it was on.

## Quality

The GPU encoders run in constant-quality modes matched to the libx264 CRF the export asks for:

| Backend | Arguments for CRF 18 |
|---|---|
| CPU (libx264) | `-preset medium -crf 18` |
| NVENC | `-preset p5 -tune hq -rc vbr -cq 19 -b:v 0 -spatial-aq 1 -temporal-aq 1 -bf 3` |
| VAAPI | `-rc_mode CQP -qp 20 -bf 2` (frames uploaded with `format=nv12,hwupload`) |
| Quick Sync | `-global_quality 20` (ICQ) |
| VideoToolbox (mac) | `-q:v 70` |
| AMF (Windows) | `-rc cqp -qp_i 18 -qp_p 20 -qp_b 22` |

The **Upload** quality level (Studio → Export → Quality, `khordegir finish --quality upload`, the default — see
[export-quality.md](export-quality.md)) is the same constant quality at CRF 21 with its own tuning, kept on every backend:
CPU `-preset medium -crf 21 -x264-params aq-mode=3 -maxrate 10M -bufsize 20M`; NVENC `-preset p6 -tune hq -rc vbr
-cq 22 -b:v 0 -maxrate 10M -bufsize 20M -rc-lookahead 32 -spatial-aq 1 -temporal-aq 1 -bf 3` (caps for 1080p30; 1.5x at
48-60 fps, 45M for 4K). The onboard encoders (VAAPI / Quick Sync / VideoToolbox / AMF) get its CRF in their own mapping.

Lossless / fixed-QP encodes (`-qp 0`) and stream copies are never touched.

## Detection

`ffmpeg -encoders` / `-hwaccels`, the DRM render nodes (`/sys/class/drm/renderD*`: Intel = onboard, AMD = onboard
when it is the boot GPU, NVIDIA = graphics card) and **a tiny real test encode per backend** (a listed encoder is not a
working one). Cached in `~/.khordegir/gpu-probe.json` for a week or until ffmpeg / the NVIDIA driver / the render nodes
change; **Detect again** in Preferences re-tests.

Check it on your computer:

```bash
python3 -m khordegir gpu --check
```

It prints the power state, every GPU encoder with ✓ / ✗ (and why), the hardware decoders and what an export would use now.

## The app's own drawing GPU (desktop app)

**Preferences → Performance → App drawing GPU** (`perfAppGpu`, applied when the desktop app starts):

* **Auto** (default) — the NVIDIA card (PRIME render offload) on AC power; the onboard GPU on battery, below 30 % or
  with a hot battery. When a "Launch using Discrete Graphics" menu entry forced the NVIDIA offload but the choice is
  the onboard GPU, the app removes that offload before its GPU process starts.
* **NVIDIA GPU always** — smoothest drawing.
* **Onboard GPU always** — saves battery.

`KHORDEGIR_GPU=nvidia|auto|onboard|off` still overrides it. Whatever draws, on a computer with the NVIDIA driver the app
keeps running through X11 (XWayland): NVIDIA + Wayland made Chromium's GPU process crash three times and fall back to
software drawing (commit 206074d) — that fix is unchanged. Help → Diagnostics says which GPU draws and why.

## What made the window lag during an export (found and fixed)

1. **Exports ran at the same priority as the app** (nice 0, all cores for libx264 and the headless slide renderer);
   only a take recording lowered them. They now always start below the app and leave two cores free.
2. **The job panel re-read the whole job twice a second, twice**: the Export dialog (600 ms) and the job dock
   (500 ms) each fetched `/live/run/<id>` with its full log (up to 60 kB) and rebuilt their HTML on every read, and
   the dialog re-set its 60 kB log text even while the Details box was closed. Now: `?tail=` sends only the last lines,
   both poll once a second (every 4 s while the window is hidden), the panel skips the rebuild when nothing changed,
   and the dialog's log is updated only while it is open (the whole log is read once at the end, for the report).

## For developers

* `khordegir/perf.py` — `decide()` (pure policy), `CpuMonitor`, `power_state()`, `probe()`, `prepare()` (rewrites a
  command written with `perf.cpu_args()`), `run()` (GPU, then CPU on failure), `popen_stream()` / `stream_failed()`,
  `priority_prefix()`, `tune_queue()` (background exporter), `summary()` (`GET /live/perf`; `POST /live/perf`
  `{action: "probe" | "clear-failures"}`).
* Call sites: `finish.py` (`_run_ff`, session stitch), `reel.py` (beat segments, single pass, concat), `render.py`,
  `playlists.py` (compile).
* Headless slide rendering on the GPU is opt-in for now: `KHORDEGIR_HEADLESS_GPU=1`.
* Tests: `tests/test_perf.py`, `desktop/test/gpu-choice.test.js`.
