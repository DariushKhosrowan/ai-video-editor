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
  its downloads use the resumable download above.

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
