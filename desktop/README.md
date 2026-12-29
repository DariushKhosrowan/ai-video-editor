# Khordegir Studio — desktop app (Linux first)

The Studio as its own app instead of a browser tab. Built for recording without lag and without voice problems.

| | Browser tab (before) | Desktop app |
|---|---|---|
| Start | run the server, open Chrome | one click in the app menu — the app starts the Studio server itself |
| GPU | whatever Chrome picks (often the Intel iGPU on laptops) | NVIDIA card (PRIME offload set automatically) |
| Stage capture | share picker → tab capture → canvas → MediaRecorder | **native recorder**: the stage is rendered off-screen at exactly 1920×1080 and fed to ffmpeg — no picker, no canvas |
| Video encoding | VP9/H.264 on the CPU (Chrome on Linux cannot use NVENC) | **NVENC on the GPU** (falls back to VAAPI, then x264) — the CPU stays free |
| Microphone | through Chrome's WebRTC audio stack | **raw from PipeWire / PulseAudio**: 48 kHz 24-bit, no echo cancel / noise suppression / auto-gain, stored **lossless (FLAC)**; a mic on one side of a stereo interface is read on that side only (Preferences → Recording → Mic channel) |
| Other tabs & extensions | compete for CPU, throttle the page | none; background throttling disabled |
| Crash safety | chunks streamed to the server | each segment is Matroska (survives a crash); Stop remuxes to MP4 |

Everything else is the same Studio: prompter, beats, flags & retakes, pause, timeline, Export → Finish.
Takes land in `<project>/recordings/` as before, with the same `.beats.json` sidecar.

## Install (from this repo)

```bash
bash desktop/install-linux.sh          # checks ffmpeg/NVENC/PipeWire, installs, adds "Khordegir Studio" to the app menu
bash desktop/install-linux.sh --test   # same, then records a 6-second test take to prove it works
```

Then open **Khordegir Studio** from the app menu, or run `khordegir-studio` (optionally with a project folder).
The installer runs `python3 -m khordegir setup` (`.venv`, Python packages, Chromium for Finish, offline dictionary +
voice), and the Studio server repeats the check on every start and installs anything missing in the background
(see `khordegir-studio/docs/self-setup.md`).

Needs: Node.js 20+, Python 3.10+, `ffmpeg` (Ubuntu/Debian's build includes NVENC), `pactl` (`pulseaudio-utils`,
present on PipeWire desktops), NVIDIA driver for GPU encoding.

## Using it

* **R** records the stage + your voice straight away — no "choose what to share" dialog.
* The status bar shows the encoder (`h264_nvenc (GPU)`) and which microphone is being recorded.
* Pick the mic in *File → Preferences → Recording → Microphone* — the app records that same device through PipeWire.
* Keep *"Browser noise suppression / echo cancel"* **off** (default) for a natural voice.
* Webcam picture-in-picture works too (the app records the camera itself via V4L2).
* **Logo watermark**: *Export → Logo watermark on finished videos* turns it on/off; *File → Preferences → Logo* sets the
  opacity (default 35 %), size (default 12 % of the video width), margin, and the logo file (default: the English Convey
  logo with a transparent background). The stage shows a live preview; the logo is burned into the bottom-right corner
  when a take is finished (*Export → Finish … → MP4*), never into the raw recording.
* **Podcast voice** (smart voice enhancement for a lav such as the BOYA mini): *Export → Podcast voice on finished
  videos* (off by default — tick it here or in *Preferences → Voice*) analyses the take (noise, room echo, clipping, sibilance, tone, loudness) and enhances the
  voice before *Finish … → MP4*: AI clean-up on the NVIDIA GPU (ClearerVoice MossFormer2 48 kHz, Apache-2.0), podcast
  EQ / de-esser / compressor, -16 LUFS with true peak ≤ -1 dBTP. *Export → Enhance voice of the last take* writes
  `<take>-voice.mp4` (video copied, not re-encoded); *Export → Podcast voice A/B preview* plays 15 s before/after with
  spectrograms; *Recordings…* has **🎙 Enhance voice** and **A/B** per take. *File → Preferences → Voice*: preset
  (Podcast smart / Light clean / Studio max) as the starting point, then **every stage** — Auto (recommended: set per take
  from the analysis) or by hand: noise reduction, AI clean-up mix (wet/dry), echo / room reduction (WPE dereverb),
  high-pass, warmth, presence, air, de-esser, compression / levelling, breaths & mouth clicks — target loudness
  (-16 / -14 / -19 / -23 LUFS), true-peak ceiling (-3 … -0.5 dBTP), **↺ Reset to best (Auto)**, and which AI models + GPU
  it found. CLI: `khordegir enhance-voice <file> --denoise 70 --warmth -2 --deess 60 --true-peak -2` (finish: `--voice-…`). Install the AI models once (CUDA PyTorch into `<repo>/.venv`, which the app uses):
  `bash desktop/install-linux.sh --voice` (or `bash khordegir-studio/install-voice.sh`). Without them the ffmpeg voice
  chain is used. From a terminal: `khordegir enhance-voice <video> --preview`.
* *App → Diagnostics* (menu bar, press Alt) shows the GPU the app runs on, the encoder, and the microphones found.
* The Studio warns at start when Chromium fell back to software rendering (GPU compositing off): every stage frame is
  then drawn by the CPU, which is what makes the GPU process sit at 80 %+ CPU. Diagnostics → Open GPU report shows why.
* While the window is minimised or hidden, the Studio stops drawing its stage preview, and between takes the recorder's
  off-screen stage parks its frame loop (it resumes on the real clock just before the first recorded frame).
* *App → Slide editor* (Ctrl+E) opens the slide editor in its own window.
* *App → Update Khordegir Studio…* (or the Studio's *Help → Update…*, with an *Update available* badge) updates this
  checkout from GitHub — your changes are kept, only changed dependencies are reinstalled, a failure rolls back — and
  restarts the app. See `khordegir-studio/docs/self-update.md`.

## Settings (environment, optional)

| Variable | Meaning |
|---|---|
| `KHORDEGIR_GPU=nvidia\|auto\|onboard\|off` | overrides Preferences → Performance → App drawing GPU (default Auto: NVIDIA PRIME offload on AC power, the onboard GPU on battery / low / hot battery); `nvidia` forces the offload; `auto` / `onboard` leave it to the system; `off` disables GPU rendering |
| `KHORDEGIR_VOICE_PYTHON` | Python that has the Podcast voice AI models (default: this Python, then `<repo>/.venv`) |
| `KHORDEGIR_VOICE_MODELS` | Where the voice model weights are cached (default `~/.cache/khordegir/voice-models`) |
| `KHORDEGIR_VOICE_SEGMENT` | Seconds per piece for the Voice Isolator backend (default by GPU memory) |
| `KHORDEGIR_VOICE_ML=off` | Never use the AI models (ffmpeg voice chain only) |
| `KHORDEGIR_OZONE=x11\|wayland` | on NVIDIA the app runs on X11 (XWayland) because Chromium's GPU process crashes on NVIDIA + Wayland and falls back to slow software rendering; `wayland` to try native Wayland |
| `KHORDEGIR_ENCODER=h264_nvenc\|h264_vaapi\|libx264` | force an encoder instead of auto-detect |
| `KHORDEGIR_PYTHON=/path/to/python3` | Python for the Studio server (default: `.venv` in the repo, else `python3`) |
| `KHORDEGIR_FFMPEG=/path/to/ffmpeg` | a different ffmpeg build |

## If it feels slow

*App → Diagnostics* must say `GPU compositing: compositing enabled` with no GPU crashes. The log is at
`~/.config/Khordegir Studio/logs/khordegir-studio.log` (lines `gpu:` and `GPU process gone`).

## Packages (AppImage / .deb)

```bash
cd desktop && npm run dist     # → desktop/dist/Khordegir Studio-<v>.AppImage and .deb
```

The packaged app carries the Studio code; projects live wherever you open them from (*App → Open project…*).

## How the recorder works

```
Studio page (R) ──IPC──► main process
                          ├─ off-screen BrowserWindow: /stage?studio=1 at 1920×1080, synced to the beat over SSE
                          │     paint → newest BGRA frame
                          ├─ 30 fps pump → ffmpeg stdin (rawvideo bgra, wall-clock stamped; frames dropped, never queued)
                          └─ ffmpeg: -f pulse <your mic> + stage → h264_nvenc + FLAC (24-bit voice) → recordings/.parts/part-NNN.mkv
Stop ─► remux parts (pauses = separate parts) → recordings/<take>.mp4 (+faststart) → beat sidecar aligned to the file
```

Tests: `cd desktop && npm test` (command lines, mic/camera matching). End-to-end: `KHORDEGIR_E2E_RECORD=6 bin/khordegir-studio <project>`.

## Exports & Uploads window, shutdown blocking

* **App → Exports & Uploads…** (Ctrl+J), the tray, or by itself when an export / upload starts: a window of its own
  (`lib/jobswindow.js`, `preload-jobs.js`, page `/jobs`). Closing the Studio window while a job runs keeps the app
  running; closing the Jobs window / Quit while a job runs asks *Keep open · Hide to tray · Quit when finished · Pause
  job(s) and quit*. Exports and uploads themselves run in detached background workers and survive the app quitting.
* While a job runs the computer does not idle-sleep, and **only** then (`lib/inhibit.js`, reference counted: every
  hold is given back in a `finally`, on success, error or cancel). A shutdown / log-off is never refused:
  * Linux: one logind **delay** lock (`systemd-inhibit --mode=delay`, never `block`), so `poweroff` waits a few seconds
    (logind `InhibitDelayMaxSec`, 5 s by default) while the app saves and quits on `PrepareForShutdown`, then goes on.
    The lock process is tied to the app's PID by a watchdog, killed SIGTERM → SIGKILL when the job ends, and any lock
    an earlier crashed run left behind is killed when the app starts. A view the Studio server has not confirmed for
    20 s never keeps a lock.
  * Windows: `session-end` quits at once (no veto); `ShutdownBlockReasonCreate` (with `npm i koffi`) only labels a
    running job. macOS: `powerMonitor` 'shutdown' quits without asking.
  * Jobs are resumable: the background workers continue them on the next start.
  * **App → Release shutdown block** (also in the tray menu) drops every lock at once, stale ones included, until the
    running jobs end.
  * Check what holds the computer awake: `systemd-inhibit --list` (Linux), `powercfg /requests` (Windows, admin),
    `pmset -g assertions` (macOS). Clear a leftover Linux lock by hand: `pkill -u "$USER" -f -- '--who=Khordegir Studio'`.
* **Pause / Resume**: Pause on every job and Pause all in the Jobs window, **Pause all (n)** / **Resume all (n paused)**
  in the tray menu. A paused job stops at a safe point, releases the shutdown / sleep block, is not counted by the
  close warning, and stays paused over an app restart, an update and a reboot until Resume (see
  `khordegir-studio/docs/resumable-jobs.md`).
* **Export when plugged in** (`lib/acpower.js`): Export → *🔌 Export when plugged in* (or the setting *Wait for the
  charger before exporting on battery*). On battery the export waits in the Jobs window as **Waiting for power**
  (*Start now anyway* · *Cancel*; the tray tooltip counts it) and starts by itself when the charger is connected — also
  after the app is closed or restarted (the background exporter keeps it on disk and watches the power source). The
  app sends Electron's `powerMonitor` reading (`on-ac` / `on-battery` / `isOnBatteryPower()`) to the Studio server at
  start, on every change and every minute; on Linux the server trusts `/sys/class/power_supply` first. A waiting job
  holds no sleep / shutdown block. Pulling the charger out mid-export never stops it.
* **When all jobs finish**: Do nothing / Sleep / Shut down / Hibernate (Jobs window, tray, App menu) with a 60 s
  cancellable countdown and a notification.
