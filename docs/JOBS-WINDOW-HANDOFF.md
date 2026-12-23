# Jobs window / background exporter — handoff (2026-12-23)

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
