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
* **Exports stay in the Studio** (they use the GPU / CPU and the recording priority logic); they are guarded instead:
  see *Quit / restart / update guard* below. They could be detached the same way later — the export chain is already
  resumable step by step — but that is not done.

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
