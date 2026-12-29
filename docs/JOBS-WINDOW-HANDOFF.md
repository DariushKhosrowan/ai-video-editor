# Jobs window / background exporter — handoff (2026-12-23, updated 2026-12-24)

Branch `feature/upload-daemon` (PR #50). Stopped here because the daily agent credit reached ~90–95 %.

## Done (pushed)
* `khordegir/bg_worker.py` — shared engine; `upload_worker.py` is now a facade over it (its 12 tests pass).
* `khordegir/export_worker.py` — background exporter; `live.py` hands every non-upload step of an Export… chain to it,
  `reattach_workers`, `window_view`, `/jobs`, `/live/jobs-window`, `/live/after-jobs`, `/live/bg`; `cli.py export-worker`.
* `khordegir/power_after.py` — When all jobs finish (mocked tests).
* `live_ui/jobs.html|css|js`, `jobs-popout.js`, `jobs-icon.svg`; Export menu item `jobsWindow`.
* `desktop/lib/jobswindow.js`, `lib/inhibit.js`, `preload-jobs.js`, `main.js` wiring; `desktop/test/*.test.js` 48/48 pass.
* Tests passing: `tests/test_export_worker.py` (13), `tests/test_jobs_window.py` (6), `tests/test_upload_worker.py` (12).
* Docs: resumable-jobs.md, self-update.md, STUDIO-FEATURES.md, studio-features.json, desktop/README.md.
* Screenshots: /workspace/work/jobs-window-shots/ (compact, detailed, expanded, light, small).

## Remaining, in order
1. Run the whole Python suite in chunks (`cd khordegir-studio && python3 -m pytest -q tests/<group>`; `playwright install-deps`
   if Chromium is missing) — especially `test_export_queue.py`, `test_resumable_studio.py`, `test_upload_worker.py`,
   `test_quit_guard*`; conftest sets `KHORDEGIR_EXPORT_WORKER=0` so existing tests keep in-Studio exports. Fix any break.
2. `cd desktop && npm test` (48 pass now) and `npm run check`.
3. Manual check in the real Electron app (not done here: no display): Jobs window opens on export start, closing the
   Studio window keeps the app alive, close warning, tray menu, systemd-inhibit visible in `systemd-inhibit --list`.
4. Fetch master; if `feature/system-theme` landed, merge it in, add `<link rel="stylesheet" href="/live_ui/theme.css">`
   + theme.js to `jobs.html` (jobs.css already reads the `--k-*` tokens), re-run tests.
5. Update PR #50 title/description, then merge it (the user gave the go-ahead) and verify master contains it.

## 2026-12-24 — merged latest master, Pause / Resume added
* `master` merged in (only new video content; no conflicts).
* **Pause / Resume** (`khordegir/pausectl.py`, `bg_worker.BgQueue.pause/resume/pause_all/resume_all`, `live.Jobs.pause /
  resume_paused / pause_all / resume_all`, `/live/queue` actions `pause` (now a real pause) · `stop` · `pause-all` ·
  `resume-all`, `/live/bg` `pause|resume`): safe points between steps, after each crisp-render beat, after each upload
  chunk; grace `KHORDEGIR_PAUSE_GRACE`; exit code 75; state `paused` (not active, not ended). UI: Jobs window (Pause,
  Resume, Pause all, Resume all, Paused tab, P / U), tray (Pause all / Resume all), job panel + job windows + Jobs & queue.
  The close warning's last button is now *Pause job(s) and quit*. Docs in `docs/resumable-jobs.md`.
* Tests: `tests/test_pause_resume.py` (8). Fixed a race in `test_export_worker::test_the_worker_queues_the_next_chain_step_itself`
  (a worker could run the queued step meanwhile; it also failed on the pre-merge branch).
* Not verified here (no display / no Windows / macOS / no real YouTube): the real Electron app, tray menu, Windows and
  macOS shutdown behaviour, a real YouTube upload.

## 2026-12-29 — Export when plugged in (branch `feat/export-when-plugged-in`)
* New job state **`waiting_power`** in `bg_worker.BgQueue` (`WAITING`; `enqueue(wait_power=True)`, `start_now`,
  `release_waiting`; the worker stays alive for it and starts it when the charger is connected). Not active, not ended.
* `khordegir/plugged.py` — the power source (override → Linux sysfs → desktop hint → Windows/macOS → browser hint).
* `live.py`: `export()` takes `whenPlugged` (or the pref `exportWhenPlugged`); only the chain's first step waits;
  Jobs window state **`waiting`** (counts.waiting, not in `active`), `/live/queue {action: "start-now"}`,
  `/live/bg … start-now`, `GET/POST /live/power`; in-Studio exports (`KHORDEGIR_EXPORT_WORKER=0`) wait in the chain.
* UI: Export dialog *🔌 Export when plugged in* + *Wait for the charger before exporting on battery*; job panel and
  Jobs window *Waiting for power* with Start now anyway / Cancel. Desktop: `lib/acpower.js` (powerMonitor → server).
* Tests: `tests/test_export_when_plugged.py` (12), `desktop/test/acpower.test.js` (5).
* Not verified here (no display / no laptop): a real plug / unplug on hardware with the Electron app, Windows / macOS.
