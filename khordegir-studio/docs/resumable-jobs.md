# Resumable jobs — never redo finished work

**Principle:** every multi-step job in Khordegir Studio is resumable. A job that fails (or is killed, or the computer
loses power) continues from the failed step; the steps that finished are kept.

## For users

* **Studio → Export…**: when a job stops, the job panel shows its steps (✓ done · ✗ failed · • not yet) with the
  reason and a fix hint, and three buttons:
  * **Resume from failed step** (default): finished steps are kept, the failed step and what follows run.
  * **Retry this step only**: reruns just that step (handy after a fix, to test it).
  * **Start over**: forgets the finished steps of this job.
* **After a Studio restart** (or a crash) the job dock lists unfinished jobs, e.g.
  *"Resume Finish → MP4 for take-20261219-193546.webm (stopped at step 5/7: Background music)"*.
* **Fix-and-resume**: `git pull`, restart the Studio, press **Resume**. Code updates never invalidate finished steps;
  only a change to the step's own inputs/options (or a developer bumping that step's `version`) does.
* **Command line**: running the same `khordegir finish …` again resumes automatically (`--resume` is the default).
  `--restart` starts over, `--only STEP` reruns one step. `khordegir jobs` lists unfinished jobs,
  `khordegir resume <id>` continues one (`--only STEP`, `--restart`).

## The job panel

One component (`live_ui/job-panel.js`) for every job: overall % and the current step's own %
(*Step 3/7 · Re-render the slides crisp · beat 41 (41/76) · frame 1230/2280 · 54%*), elapsed + ETA (from the progress
rate and from past timings of the same step), speed (fps for renders/encodes, MB/s for downloads), the vertical step
list with durations, a live log that expands, a mini bar when collapsed, and a desktop notification + short sound when
a job finishes or fails. Progress is real: ffmpeg runs with `-progress pipe:1`, the crisp render reports every frame it
captures; a phase that cannot be measured shows a pulsing "working…" instead of a fake bar.

## For developers: `khordegir/steps.py`

```python
from khordegir.steps import Job, Step
job = Job("finish-take-…", root=recordings_folder, kind="finish", log=print, progress=emit)
job.add(Step("voice", enhance, outputs={"wav": "voice.wav"}, inputs=[take], options=voice_spec, cache=True))
job.add(Step("music", mix, deps=["mux"], outputs={"out": final_mp4}, final=("out",), options=music_spec))
job.run()                # resume (default) · job.run(resume=False) · job.run(only="music")
```

* **Manifest** `<root>/.khordegir-jobs/<job-id>.json` (atomic: tmp + fsync + `os.replace`): per step its status
  (pending/running/done/failed/blocked), `version`, input fingerprint, outputs (size + quick content hash), result,
  timings, attempts and error (one-line reason, fix hint, full traceback). A registry entry in `~/.khordegir/jobs/`
  makes it listable after a restart.
* **Skip rule**: a step is kept only if it is `done`, has the same `version`, its fingerprint (options + input file
  content + the output signatures of its deps) still matches, and its **final** outputs exist and validate (non-empty,
  same size/hash, ffprobe-readable for media). Otherwise it reruns **with its downstream steps only** — independent
  branches are kept, and a downstream step whose inputs come out byte-identical is kept too.
* **Intermediate outputs** (not in `final`) may be cleaned up; a missing one is rebuilt only when a step that needs it
  has to run.
* **Atomic outputs**: a step writes to `ctx.out(role)` (a `.part-…` name next to the target, same extension); the engine
  validates it and moves it into place. A killed process never leaves a half-written file at the real name, and the
  manifest never says `done` for it. Stale `.part-*` files are removed on the next run / Studio start.
* **Internal checkpoints**: long steps use `ctx.checkpoint_dir()`. The crisp render (`reel.render_reel(segments=…,
  skip_done=True)`) writes one segment per beat (marker `seg-NNN.json` written last); a resumed render replays the
  finished beats without frames (so transitions match) and the joined result is bit-identical.
* **`version`**: bump a step's `version` only when its output format changes. Ordinary code changes do not.
* **Cache**: `cache=True` stores outputs content-addressed (step + version + options + input content) in
  `~/.khordegir/cache/steps/` so identical work is reused across jobs (e.g. the same voice clean-up for a re-export).
* **Retries**: transient errors (network, timeouts, busy files, HTTP 429/5xx, browser closed) are retried with
  exponential backoff (`retries`, default 2); deterministic errors fail fast.
* **DAG**: `deps` make a graph; independent steps run in parallel (`parallel=2`).
* **Lock**: `<job-id>.lock` (pid + host) prevents two runs of the same job; a lock of a dead process is taken over.
* **Progress**: `ctx.progress(done, total, unit, rate, rate_unit, note)`; `steps.run_ffmpeg(args, duration=…, progress=…)`
  for ffmpeg. With `KHORDEGIR_PROGRESS=1` (the Studio sets it) commands print `@@kh {json}` lines that the Studio parses.
* **Housekeeping**: `cleanup_stale()` (Studio start) removes temp files of crashed runs, work folders of jobs finished
  more than 3 days ago, and cache entries unused for 30 days.

## Finish → MP4 steps

| step | what | output |
|---|---|---|
| picture | check the recorded picture shows this project's slides (as recorded) | result |
| stitch | join a flagged session's parts | `<session>.stitched.mp4` / work file |
| voice | Podcast voice clean-up, or your enhanced voice file lined up | `voice.wav` (cached) |
| visuals | re-render the slides crisp, per-beat checkpoints | `visuals.mp4` (+ project cache) |
| mux / encode / swap | the MP4 with logo | `body.mp4` (or the final MP4 when there is no music) |
| music | background music under the voice | the final MP4 + `.music-credits.txt` |
| provenance | the `.provenance.json` report | next to the MP4 |

A take finished by an older Studio (no manifest) whose MP4 was written but whose music mix crashed is **adopted**: the
MP4 is kept as the finished picture + voice and only music + report run.

## Other jobs on the engine

* **Render / build** (`khordegir render|build`): one step per clip; a render that died at clip 31 continues at clip 31,
  a damaged clip is redone, an edited slide (or one of its media files) re-renders only its own clip. `--restart`,
  `--only clip-031-16:9`.
* **Downloads** (`steps.download`, used by the offline dictionary and the read-aloud voice): an interrupted download
  keeps `<file>.part` and continues with an HTTP Range request (now, after a transient error, or next time), checked
  by size + SHA-256 before it is moved into place; a wrong file is never kept.
* **Setup** (`khordegir setup`) is idempotent: every item is checked first and only missing ones are installed, and
  its downloads use the resumable download above (on the engine since 4/n — see below).

## Project generation (`khordegir generate`)

`<project>/generate.yaml` lists the pictures (and optionally the spoken guide); `python3 -m khordegir generate
videos/<slug>` (Studio: Create → Generate pictures, licences + check) makes them on the engine:

| step | what | output |
|---|---|---|
| `lic-<file>` | Wikimedia Commons: picture URL + licence, author, source page (one API call, cached) | `gen/licences/<file>.json` |
| `img-<file>` | download (resumable `steps.download`, kept in the job's checkpoint folder) + crop (focus-y, box, or whole picture on a blurred copy) + resize | `img/<file>` |
| `ai-<file>` | AI picture (`KHORDEGIR_AI_IMAGE_CMD`, else Gemini with `GEMINI_API_KEY`), or your drop-in `drop/<file>` | `img/<file>` |
| `tts-NNN` → `guide` | spoken guide per beat (offline voice, content-cached) → one guide track | `audio/guide/beat-NNN.wav`, `audio/guide-track.wav` (never committed) |
| `licences` | the managed block of `img/LICENSES.md` (your own text around it is kept) | `img/LICENSES.md` |
| `lint` | `khordegir lint`; errors stop the build with the first one and a fix | `out/generate-lint.json` |
| `build` | `stills` (contact sheet + PDF, itself resumable per slide) or `render` (slide clips) | `out/stills/contact-sheet.png` |

```yaml
size: [1920, 1080]
images:
  - {file: b002-riemann.jpg, beat: 2, commons: "File:Bernhard Riemann 2.jpg", crop: 0.3}
  - {file: b003-laptop.jpg, beat: 3, ai: "a laptop on a desk at night, cinematic, no logos"}
  - {file: b010-chart.png, url: "https://…/chart.png", licence: {name: CC BY 4.0, author: …, source: …}}
  - {file: b011-scan.jpg, local: raw/scan.jpg, licence: {name: Public domain}}
tts: {beats: all, rate: 1.0}
build: stills
```

* `grade: calm` (plan-wide, or per picture; `none` = as is) gives pictures from many archives one look: warm, dim,
  soft vignette — the calm night-time edit. It is part of the picture step's options only when set, so older plans keep
  their finished pictures.
* A box crop `[x0, y0, x1, y1]` is in the ORIGINAL file's pixels (what Commons shows); it is scaled to the downloaded
  rendition automatically.

Every beat is its own step, cached by content (source + crop + size): a resume redoes only missing or changed beats,
an edited crop reruns that one picture (then licences + lint), a deleted picture comes back from the cache, a failed
picture blocks only lint/build while the other pictures still finish. `--plan` shows what would run and why;
`--restart`, `--only img-b002-riemann`, `--build none|stills|render`, `--tts`. The manifest names outputs by role (no
absolute paths), so it travels with the project. A `local:` source must be committed for that to hold on another
checkout.

## Stills, voice, Shorts, setup

* **Stills** (`khordegir stills`): one step per slide (`slide-NN`) + the contact sheet / PDF step. An edited slide (or
  one of its pictures) re-shoots only its own still; a crash continues at the next slide; a second run with nothing
  changed starts no browser.
* **Voice** (`khordegir enhance-voice <take>`, Studio → Enhance voice): `voice` (analysis + clean-up + loudness → WAV,
  content-cached) then `mux` (video stream-copied). A crash in the mux keeps the enhanced voice; a changed setting
  reruns both. The A/B preview stays a one-shot.
* **Shorts** (`khordegir shorts <project>`, Studio → Export → Shorts): one 9:16 short per `metadata.json` `shorts` entry
  (`{"beats": [first, last], "title", "hook_caption"}`): `clips-N` renders its beats (render's own per-clip resume; a
  beat shared by two shorts is rendered once), `short-N` joins them → `out/shorts/short-N.mp4` + `short-N.txt`.
* **Setup** (`khordegir setup`, and the Studio's background setup): one step per item (venv, packages, dictionary,
  voice, Chromium). Every item is checked first and installed only when missing, so the steps always run (a done item
  costs a check); a failed one keeps its reason + fix and the others still run. The Studio shows it in the job panel
  (Resume = run the missing items again).
* In the Studio every resumable tool (generate, stills, build, voice, Shorts) runs as a job of the job panel with
  Resume / Retry this step only / Start over.

## Scheduled builds (`khordegir autobuild`)

The twice-weekly scheduled video build works on a claim branch `video/<slug>` that carries
`videos/<slug>/BUILD-STATE.json` (claimed by, status building/done, "stopped at step 41/88: AI picture …") and the
generate manifest (force-added; `.khordegir-jobs/` is otherwise ignored) next to the committed pictures.

* `autobuild status` — interrupted builds: local claims + `origin/video/*` branches whose state says building.
* `autobuild claim SLUG [--push]` — a new claim branch from origin/master, or continue the existing one.
* `autobuild resume [SLUG] [--push]` — check the claim branch out (on any checkout, a fresh clone included) and run
  `generate` from the manifest: the beats finished before are kept, only the missing or changed ones are made.
* `autobuild checkpoint SLUG [--push]` — commit the progress (state + manifest + project files).
* `autobuild release SLUG` — finished: drop the claim + manifest from the branch before the merge to master.

## YouTube uploads: the background uploader (`khordegir/upload_worker.py`)

The upload step of **Export → Upload + schedule on YouTube** does not run inside the Studio. The Studio hands it to the
**background uploader** and only watches it, so **closing the Studio or the desktop app, a restart, a crash of the
Studio and a self-update never stop an upload**.

* **Hand-over**: the chain step `publish …` is queued as an upload job (`upload_worker.enqueue`, id `up-<hash of
  chain:step>`, idempotent) and the worker is started if none runs (`ensure_worker`). The job panel mirrors the
  worker's job (publish stages, %, MB, speed, ETA, its log) and says *“↗ in the background uploader — safe to close,
  restart or update the Studio”*. Stop / Cancel in the Studio cancels it in the worker; **Resume** queues it again (the
  upload session continues from the same byte).
* **Detached process**: `python -m khordegir upload-worker run`, started in its own session (`setsid`; Windows:
  `DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP`, breakaway from the job object when allowed), stdin/stdout not tied to
  the Studio; it exits by itself after 90 s with nothing to do (`KHORDEGIR_UPLOAD_WORKER_IDLE`). The Studio quitting
  (SIGTERM, the quit guard, Ctrl+C) leaves its uploads running; their chain step ends as *“continues in the background
  uploader”*.
* **One worker per user**: `worker.lock` is held with `flock` (Windows `msvcrt.locking`) for the worker's life — a second
  worker exits at once; an OS lock dies with its process, so a crash never leaves a stale lock.
* **Queue on disk** in `~/.khordegir/upload-queue/` (`KHORDEGIR_CONFIG_DIR`): `jobs/<id>.json` (state queued / running /
  done / failed / cancelled, attempts, next retry, last progress, the resumable session URI + byte offset, result,
  error; mode 0600 — the session URI lets its holder upload to that video, so it is never sent to a page),
  `logs/<id>.log`, `cancel/<id>` flags, `settings.json` (how many at once: the Jobs & queue panel's *Upload
  simultaneously* / limit), `worker.json` (pid, code), `worker.log`. Every write is atomic and made under `queue.lock`.
* **Resumable protocol**: each run is a normal `khordegir publish`; its upload saves the session URI before the first
  byte (`youtube.session_file`), and a rerun asks YouTube which bytes it has (`PUT Content-Range: bytes */size` → `308
  Range`) and goes on from there; the steps after the upload (captions, thumbnail, playlist, schedule) are their own
  resumable `steps.Job`, so a rerun never uploads twice.
* **Retries**: a run that ends on a network-type error (timeouts, connection resets, HTTP 5xx / 429 …) is queued again
  after 30 s, 2, 5, 15, 30 min (6 attempts; the upload itself also rides out short drops for 45 min); a run that was
  killed (signal) resumes after 3 s; a real error (pre-flight, duplicate, sign-in, quota) fails the job with its reason.
* **Crash / reboot**: a worker that died leaves `running` jobs behind; the next worker (started by the next Studio, or
  `khordegir upload-worker ensure`) stops a publish run its predecessor left (so two runs never send the same upload)
  and re-queues them — they resume from the confirmed byte. Nothing restarts the worker at boot by itself: the Studio
  does when it opens.
* **Re-attach**: at start the Studio (`Jobs.reattach_uploads`) picks up every export chain whose upload is still queued
  / running — or finished while no Studio was open — as a job of the job panel again (`keep_done`: the finished export
  steps are kept, nothing is re-encoded), shows its live progress, and acknowledges the result when it ends.
* **Pinned code**: a job runs from a snapshot of the `khordegir` package taken when it was queued
  (`upload-queue/code/<content hash>/khordegir/`, the big asset folders left out), and so does the worker — a self-update
  that rewrites the git checkout (or an AppImage whose mount goes away when the app closes) cannot hand a running upload
  half-updated modules. Snapshots no queued / running job needs are pruned after 2 days. The Python interpreter (the
  venv) is shared: an update that reinstalls Python packages mid-upload is the remaining (small) risk — `publish` uses
  only the standard library for the upload itself.
* **CLI**: `khordegir upload-worker status [--json]` · `ensure` · `cancel ID` · `retry ID` · `dismiss ID` · `run`.
  Studio API: `GET /live/uploads`, `POST /live/uploads {action: cancel|retry|dismiss, id}`.
* `KHORDEGIR_UPLOAD_WORKER=0` turns it off (the upload runs as a child of the Studio, as before, and is guarded like an
  export). Channel → Publish to YouTube… still uploads inside the Studio; it is guarded like an export.
* Exports run in the **background exporter** the same way — see the next section.

## Exports: the background exporter (`khordegir/export_worker.py`)

Every step of an **Export…** chain except the upload (Finish → MP4, contact sheet, cues, build, golden) is handed to
the background exporter: `python -m khordegir export-worker run`, detached like the uploader, queue in
`~/.khordegir/export-queue/` (ids `ex-<hash of chain:step>`), one worker per user (`worker.lock`). Both workers share
one engine, `khordegir/bg_worker.py` (`BgQueue`). **Closing the Studio or the app, a restart, a crash of the Studio and
a self-update never stop an export.**

* **Resumable**: each step runs with `--resume`; a worker that was killed (crash, reboot, out of memory) is followed by
  the next one, which stops the orphaned run (its own process group) and runs the step again — the steps that finished
  are kept (up to 4 crashes, then the job fails with “killed 5× — out of memory?”). A real error fails at once.
* **The chain goes on without a Studio**: when a step ends (done, or failed and not `required`) the worker queues the
  next step itself — another export step, or the `publish` step in the background uploader — with the key the Studio
  would use, so an open Studio and the worker never run a step twice. *Retry this step only* does not continue.
* **Re-attach** (`Jobs.reattach_workers`): a Studio start picks up every chain whose export / upload a worker still runs
  or finished unseen; finished steps are kept (nothing is encoded again). A finished export whose result a Studio took
  runs again only when the same chain runs again (`finish --resume` then keeps what is still valid).
* **Pinned code**: the snapshot copies the package (templates, gallery, live_ui) and links `assets/` (symlink, Windows
  junction); under an AppImage the assets are copied once per content stamp into `export-queue/data/`.
* **Priority / limit**: while a take records the worker renices its runs (`settings.json` `nice`); the export limit /
  *Exports in parallel* of Jobs & queue is the worker's limit. Reordering / *Start now* apply to in-Studio queues only.
* **CLI**: `khordegir export-worker status [--json]` · `ensure` · `cancel ID` · `retry ID` · `dismiss ID` · `run`.
  `KHORDEGIR_EXPORT_WORKER=0`: exports run inside the Studio again (guarded by the quit guard).

## Exports & Uploads — the Jobs window

`/jobs` (`live_ui/jobs.html|js|css`, data `GET /live/jobs-window?detail=<ids>`): every export / upload — compact (one
row: kind, name, step, progress bar, %, ETA, speed, state, Stop / Retry) or detailed (+ the steps as segments); a row
expands (click, Enter, →) to its step timeline with durations, file paths, bytes uploaded, retry history, live log and
actions (Stop, Cancel, Resume, Start over, Open file, Show in folder, Open on YouTube, Dismiss). Filters All / Running /
Queued / Paused / Done / Failed (1–6), Pause / Resume (P / U), Pause all / Resume all, Expand / Collapse all (E / C), ↑↓ / Home / End, S stop, R retry; density, filter and
expanded rows are remembered. Rows are updated in place (no re-render); bars animate with `transform` only; all colours
are custom properties (the Studio's `--k-*` theme tokens when loaded, else own dark values + a `prefers-color-scheme:
light` block).

* **Desktop app**: its own `BrowserWindow` (own taskbar entry, title, icon; `desktop/lib/jobswindow.js`), opened by
  itself when an export / upload starts, from App → *Exports & Uploads…* (Ctrl+J) and from the tray. Closing the Studio
  window while a job runs closes only that window; the app keeps running while the Jobs window or the tray is alive.
  Closing the Jobs window, the tray's Quit or Ctrl+Q while a job runs asks: **Keep open** · **Hide to tray (keeps
  working)** · **Quit when finished** · **Pause job(s) and quit** (each stops at its next safe point and stays paused until Resume).
* **Browser**: Export → *Exports & Uploads window…* opens it as a pop-out (`window.open`), also by itself when a job
  starts if the browser allows it (else a small chip offers it); it talks to the server, so it works with the tab closed.

## Pause / Resume — stop now, continue any time later (`khordegir/pausectl.py`, `bg_worker.py`)

**Where**: a **Pause** button on every running / queued row of the Exports & Uploads window (and **P**), **Pause all**
in its toolbar; **Pause all (n)** in the desktop tray menu; **Pause** in the Studio's job panel, each job window and the
Jobs & queue panel (which also has **Pause all**). A paused job shows **Paused** with its progress (step, %, bytes
kept) and a **Resume** button (**U**; **Resume all** in the window, the tray and Jobs & queue). Terminal:
`khordegir export-worker|upload-worker pause ID | resume ID | pause-all | resume-all`.

**How a pause stops** — at a *safe point*, so nothing done is lost and CPU / GPU / network are released:

| job | safe point | what is kept | what Resume does |
|---|---|---|---|
| any export chain | between two steps (`steps.Job`) | every finished step | continues with the next step |
| crisp render (Re-render the slides) | after each beat (`reel.render_reel`, per-beat checkpoints) | every rendered beat | continues at the next beat; joined result bit-identical |
| a step with no inner checkpoint (an ffmpeg encode, voice clean-up) | none inside: given `KHORDEGIR_PAUSE_GRACE` s (90 s; uploads 180 s) to finish, then stopped | the finished steps before it | redoes only that step |
| YouTube upload | after the chunk being sent (4 MiB) | the resumable session URI + the byte offset YouTube confirmed | asks YouTube for the offset, sends the next byte — same session, no byte sent twice |

A session older than about a week (`SESSION_MAX_AGE`, 6 days) or one YouTube no longer knows is started again
cleanly from the first byte (logged: *“the earlier upload session is older than YouTube keeps one … starting this
upload again from the first byte”*).

**What survives**: the paused state lives in the worker queue on disk (`jobs/<id>.json` state `paused` + the
`pause/<id>` flag), so it survives closing the Studio, quitting / restarting the app, a self-update (the job keeps its
pinned code snapshot, never pruned while paused) and a reboot. A Studio that opens re-attaches the chain and shows it
as Paused. Resume works any time later.

**What a paused job does not do**: it is not *active* — the worker exits when only paused jobs are left, the shutdown /
sleep inhibitor is released, the close / quit warning does not count it, and **When all jobs finish** treats the batch
as finished without it (a paused job never keeps the computer awake).

**Mechanics** (for developers): `BgQueue.pause(id)` writes `pause/<id>`; a queued job becomes `paused` at once; a
running one gets `KHORDEGIR_PAUSE_FILE` in its environment and `pausectl.check()` raises `pausectl.Paused` (a
`BaseException`, so no `except Exception` swallows it) at the safe points above; `python -m khordegir` exits with code
**75**; `steps.Job` marks the step `paused` (not failed) and the manifest `paused`. The worker records `state: paused`,
the progress and `pause_point` (*safe point* or *stopped*). `BgQueue.resume(id)` removes the flag and queues it again;
`Jobs.resume_paused(chain)` does that for every worker job of a chain and continues the chain with its finished steps
kept. A job running inside the Studio (`KHORDEGIR_EXPORT_WORKER=0`) is stopped at once on Pause (its step is redone on
Resume) and shows as Paused until the Studio closes; after that it is listed under Unfinished jobs.

Tests: `tests/test_pause_resume.py` — pause mid-export, kill the worker, resume later → streams identical to an
uninterrupted run; pause an upload after a chunk, restart the Studio, resume → the same session, byte-identical; an
expired session starts again cleanly; a `steps.Job` stops with code 75 between steps and continues there.

## Export when plugged in — wait for the charger on battery (`khordegir/plugged.py`, `bg_worker.WAITING`)

**Where**: Export → **🔌 Export when plugged in** (next to Export: this export only), or Export → Output → **Wait for
the charger before exporting on battery** (the pref `exportWhenPlugged`: every Export; the Export button then reads
*Export (waits for the charger)* while on battery). On AC power the export starts at once, as normal.

**On battery** the chain's first step is handed to the background exporter in the state **`waiting_power`**: the Jobs
window shows it as **Waiting for power** (amber, under the *Queued* filter, *n waiting for power* in the summary,
🔋 / 🔌 power chip) with **Start now anyway** and **Cancel** (also Pause / ✕ Remove); the Studio's job panel shows
*🔌 Waiting for power — starts by itself when the charger is connected* with the same two buttons. CLI:
`khordegir export-worker start-now ID`. API: `POST /live/queue {action: "start-now", id}`, `POST /live/bg {queue:
"export", action: "start-now", id}`, `GET /live/power`, `POST /live/power {onBattery, source}`.

* **Survives**: the waiting job is a normal job file of `~/.khordegir/export-queue/` (`state: waiting_power`,
  `waiting_since`, `when_plugged`), so closing the Studio, quitting / restarting the app, an update and a reboot keep
  it; a Studio that opens re-attaches the chain (still waiting) and starts the worker for it.
* **Starts by itself**: the worker stays alive while a job waits (its idle exit does not count it), reads the power
  source every `KHORDEGIR_POWER_POLL` s (5) and queues every waiting job once the charger is in
  (`BgQueue.release_waiting`, logged *🔌 plugged in — starting*). The desktop app also tells the server the moment
  Electron sees `on-ac` (`desktop/lib/acpower.js` → `POST /live/power`), which starts them at once. Nothing starts the
  worker at boot by itself (as for every job): after a reboot the next Studio start does.
* **Not active**: a waiting job holds no shutdown / sleep inhibitor, is not counted by the close / quit warning and is
  not part of the *When all jobs finish* batch (like a paused job).
* **Unplugged mid-export**: a job that has started keeps going (no work is thrown away); its log notes *🔋 on battery
  now — the export keeps going*. Only the first chain step ever waits: the next steps follow as soon as it ends.
* **Power source** (`plugged.state()`): `KHORDEGIR_POWER=ac|battery|unknown` (override) → Linux
  `/sys/class/power_supply` (`KHORDEGIR_POWER_SUPPLY_DIR`; trusted over Electron, whose UPower reading can lag) →
  the desktop app's hint (`~/.khordegir/power.json`, fresh for 3 min, refreshed every minute) → Windows
  `GetSystemPowerStatus` / macOS `pmset` → a plain browser's `navigator.getBattery()` sent by the Studio page. Unknown
  → the export is never held back, and the page disables the option with a tooltip.
* **In-Studio exports** (`KHORDEGIR_EXPORT_WORKER=0`): the chain waits inside the Studio instead (same labels and
  buttons); that wait does not survive a Studio restart.

Tests: `tests/test_export_when_plugged.py` (power sources, the waiting queue, a real detached worker that keeps a
waiting job across a "restart" and starts it when a fake sysfs charger comes online, Jobs window rows / counts,
Start now anyway / Cancel, in-Studio wait), `desktop/test/acpower.test.js`.

## No shutdown / sleep while a job runs (`desktop/lib/inhibit.js`)

While any export / upload is queued or running the desktop app holds: `powerSaveBlocker('prevent-app-suspension')`;
on **Linux** a logind lock — `systemd-inhibit --what=shutdown:sleep:idle --who="Khordegir Studio" --why="Exporting
<name> — 45%" --mode=block` (falls back to `--mode=delay` where polkit refuses block), refreshed every ≥30 s as the %
changes, released when the last job ends; on **Windows** `query-session-end` is refused (`preventDefault`), so Windows
lists Khordegir Studio as preventing shutdown, and `ShutdownBlockReasonCreate` sets the reason text when the optional
`koffi` module is installed (`npm i koffi` in `desktop/`; without it Windows shows the window title, which carries the
same text); on **macOS** a logout / shutdown asks the app to quit — it is cancelled while busy and the close warning
shows. **An OS can still force a shutdown** (holding the power button, `shutdown -f` / “Force shut down”, an admin
policy, a flat battery, logind's `delay` timeout): then the jobs stop where they are and the workers resume them.

## When all jobs finish: Do nothing / Sleep / Shut down / Hibernate (`khordegir/power_after.py`)

In the Jobs window (and the tray / App menu): the choice is for the **current batch** (*always* keeps it for every
batch). The Studio server waits until every queued / running export and upload has ended — done or failed — then
starts a **60-second countdown** (the Jobs window shows it with **Cancel**; the desktop app also shows a notification
with Cancel). A job that starts meanwhile stops the countdown. The desktop app's shutdown inhibitor is already released
then (nothing is active). Commands, no sudo: Linux `systemctl suspend|poweroff|hibernate` (logind; Hibernate only
where `CanHibernate` says yes), Windows `rundll32 powrprof.dll,SetSuspendState` / `shutdown /s /t 0` / `shutdown /h`,
macOS `pmset sleepnow` / `osascript -e 'tell app "System Events" to shut down'`. A failed job does not stop it, but
the result notes it; the outcome is kept in `~/.khordegir/after-jobs.json` and the next start shows it in the Jobs
window. API: `GET/POST /live/after-jobs` (`{action, permanent}`, `{cancel: true}`, `{ack: true}`).

## Quit / restart / update guard

While an **export** runs (or an upload that runs inside the Studio), nothing ends it without asking:

| way out | where | what happens |
|---|---|---|
| window ×, App → Quit, Ctrl+Q, tray → Quit | desktop `main.js` + `lib/quitguard.js` | dialog with the job, step, % and ETA: Keep working · Hide window · **Quit when finished** · Stop the job and quit |
| Help → Update… → Restart now (desktop) | `kd:restart` IPC | same dialog for *restart*: **Restart when finished** relaunches by itself when the export ends |
| App → Restart Studio server / Open project (server restart) | `openProject` | same dialog for *server* |
| Help → Update… → Restart now (browser) | `POST /live/update/restart` | `{busy, reason, lines}` → the page asks; `{when_idle: true}` queues it, `{cancel: true}` drops it |
| Help → Update… → Update now | `POST /live/update` | refused while an export runs (the checkout would change under it); `when_idle` queues it |
| automatic update | `POST /live/update {auto}` | deferred (`{deferred: true}`), tried again at the next check |
| Ctrl+C in the terminal | `serve_guarded` | asks for a second Ctrl+C |

Exports and uploads in the background workers carry `blocksQuit: false`, so restart / update / server restart no longer
wait for them; the guard remains the fallback for anything still in the Studio (`KHORDEGIR_EXPORT_WORKER=0`, Channel →
Publish). Quitting the desktop app while a job runs shows the Jobs window's close warning instead (see above).

A queued “… when finished” is shown in the App menu (*Cancel “Restart when finished”*) and in `GET /live/jobs`
(`whenIdle`). Uploads in the background uploader carry `blocksQuit: false` in `/live/jobs` and never block any of these.
A signal (SIGTERM, the session ending) never asks.

## Editor autosave + crash recovery

The slide editor (`/editor/`, `server.js`) keeps every unsaved edit twice: at once in the browser (localStorage
`khordegir_editor_draft:<project>`) and debounced on the server (`PUT /api/projects/<name>/draft`, 1.2 s, at most 8 s
in a burst; a closing tab sends the last edit with `sendBeacon`) in `<project>/.khordegir-drafts/editor.json`
(atomic, previous copy as `.bak`, a late older draft never overwrites a newer one). When the project opens and the
newest draft differs from video.yaml, a bar asks **"Restore unsaved changes from <time>?"** — Restore (undo goes back
to the saved file; the draft is kept until Save) or Discard. A draft made on an older video.yaml says so. Save clears
both copies. Module: `editor/autosave.js`; store: `lib/editorDraft.js`.

## Settings that are remembered

* **Reset to defaults per section**: every Preferences tab and every Export section has its own reset (only that
  section changes; your uploaded logo file stays; in Export a profile-managed setting goes back to the profile's value
  for this project). `POST /live/prefs/reset {"keys": [...]}`.
* **Per project**: View → *Remember view & prompter for this project only* (also Preferences → Prompter) keeps layout,
  split, text size, font, line height, read-aloud speed/gap/stop and the View toggles for this project
  (`~/.khordegir/project-prefs.json`); the global prefs stay your defaults for the other projects; Export settings /
  Import settings carry them. `GET/POST /live/prefs/project`.
* **Preferences → Profiles**: the language → export profile map (same as Export → Profile), add / forget a language,
  reset to the defaults.

## Recording recovery

A take is streamed to the server in 1-second chunks. Each chunk is sent with its byte offset, so a retry after a lost
answer never duplicates data (`/live/rec/append?id&offset`, gaps are refused). While recording, the page sends the
beats so far to the take's journal (`<take>.recording.json`, every 3 s, on every beat change, and on tab close).
Chunks the server could not take are also kept in the browser's IndexedDB.

After a Studio crash, a closed tab or a power cut, the Studio shows the interrupted take:

* **Continue take** — the take is repaired (stream copy) and kept with its beats; a flagged session is made whose last
  flag is the end of the take, so pressing **R** records on from that beat; Finish session joins both parts.
* **Keep as it is** — it becomes a normal take (exportable).
* **Discard**.

Parts kept only in the browser are offered as **Save it to the recordings folder** / **Download**. A Studio restart
mid-take keeps accepting the page's chunks (the journal maps the take id to its file).

## Tests

`tests/test_resumable_engine.py` (crash at every step, invalidation, corruption, kill mid-write, retries, lock, cache,
versions), `tests/test_resumable_finish.py` (Finish crash/resume with identical output, legacy adoption, CLI),
`tests/test_resumable_reel.py` (per-beat render checkpoints), `tests/test_resumable_studio.py` (Studio restart +
resume, job panel model, browser buttons), `tests/test_resumable_render.py`, `tests/test_resumable_download.py`, `tests/test_recording_recovery.py` (idempotent chunks, Studio crash
mid-take, Continue / Keep / Discard, browser-kept chunks).
`tests/test_resumable_generate.py` (crash injection at every kind of generation step, identical output, edited beat,
drop-in, manifest on another checkout), `tests/test_resumable_pipelines.py` (stills, voice, Shorts, setup, Studio
panel jobs), `tests/test_autobuild_resume.py` (cut off on one clone, continued on a fresh one),
`tests/test_editor_recovery.py` + `lib/editorDraft.test.js` (autosave, restore, save clears),
`tests/test_settings_sections.py` (section resets, per-project view, Profiles tab).
`tests/test_upload_worker.py` (+ `tests/fake_youtube.py`, a local fake of the resumable upload protocol): queue,
redaction, code snapshot, one worker per user, the guard (refuse / “when finished” / cancel), and real `khordegir publish`
runs in other processes — the Studio-like parent SIGKILLed mid-upload (the upload completes byte-identical in one
session and a new Studio re-attaches to a done chain), the worker SIGKILLed mid-upload (the next one resumes from the
confirmed byte), cancel + retry. `desktop/test/quitguard.test.js`: “… when finished”, `blocksQuit: false`.
`tests/test_export_worker.py`: snapshot (assets linked / copied under AppImage), the worker continuing the chain, a
real `finish` in the worker with the Studio-like parent SIGKILLed mid-export (finishes, next step run by the worker, a
new Studio re-attaches without re-encoding), the worker SIGKILLed mid-export (the next one resumes), crash limit.
`tests/test_jobs_window.py`: the window view, the page (in-place updates, expand, keyboard, filters, density), When all
jobs finish with mocked OS commands. `desktop/test/jobswindow.test.js`, `desktop/test/inhibit.test.js`: auto-open,
close warning, stop, keep-alive, logind / Windows / macOS inhibitor with mocks.
