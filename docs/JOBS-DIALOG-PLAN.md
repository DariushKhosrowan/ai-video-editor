# Jobs & queue panel + Export dialog layout — plan

Owner complaint: clicking "☰ Jobs & queue · 1 running" shows a big job panel (steps + expanded log) that crushes the
Export form into a tiny strip; the fields can't be seen or edited; the floating pill overlaps the log; the video behind
can't be watched.

## Problems found (reproduced in headless Chromium, fake running export+upload job)
1. Export: `#exProgress` (job card with 10 steps + open log) has no height cap; `.ex-grid` is `flex:1; min-height:0`,
   so it collapses to 24–31 px at 1366×768 / 1280×720 / 1920×1080. Fields unreachable.
2. The Jobs dock (`#jobDock`, bottom-right, z-index 900) sits ON TOP of the Export panel and the Jobs & queue panel
   and repeats the same job (3 copies of the same progress on screen).
3. The floating dock (`#floatDock`, z 30) sits above floating panels (z 15) → the pill overlaps dialog content
   (and the Record button bar).
4. The dock's chips are rebuilt (innerHTML) on every job tick (1×/s) → a click on the pill can land on a detached
   node and do nothing (flaky clicks; Playwright "element was detached").
5. Jobs & queue is a 760 px-wide 7-column table: cramped, no progress bars, no log, opens under the Jobs dock.
6. Floating panels don't come to the front when clicked (Jobs & queue hides behind Export or vice-versa).
7. No way to keep a panel out of the video's way (dock to a side).

## Design
- **Jobs panel** (Jobs & queue, `#dlgQueue`): compact non-modal floating panel; one card per job (state icon, name,
  project, progress bar, step · % · ETA, actions Pause/Resume/Cancel/Retry/Open file/Remove, Show log collapsed with
  its own scroll area). Filter: All / Active / Done / Failed. Dock-to-right / dock-to-left / float buttons; remembered.
  While it is open the Jobs dock and the pill hide (no duplicates).
- **Export dialog**: job shown as a compact strip (title · bar · % · step · ETA · Pause · Details ▾ · Jobs panel);
  details (steps + log) collapsed by default and capped with their own scroll; the form keeps a min height and stays
  editable, with a note "Changes apply to the next export". Dock-to-side button; size/position remembered (KhFloat).
- **No overlap**: floating panels above the docks; docks (pill + Jobs dock) move to a free corner when a panel covers
  them (collapse when no corner is free); Jobs dock auto-collapses while a panel shows the same job.
- Click-to-front for floating panels; Esc closes the top panel only (never the job).
- Dock chips re-render only when their HTML changes.

## Checklist
- [x] Plan doc — 1d330e9
- [x] Phase 1: float-window.js — click-to-front, dock-to-side (Studio makes room), overlap avoidance, stable chips — ae7d477
- [x] Phase 2: Jobs panel redesign (job-windows.js + CSS), J hotkey — d399a7f
- [x] Phase 3: Export dialog compact job strip + min-heights — b56657b
- [x] Phase 4: tests/test_jobs_panel_layout.py (1366×768, 1280×720), J forward, title-bar focus → Esc — 84fffd2;
      Jobs dock steps aside while a panel is open, narrow/docked wrap — 25c9f4a; docked controls wrap — 697e703;
      minimised job window keeps its chip — (queue test fix) ; features inventory — c26442b
- [x] Phase 5a: STUDIO-FEATURES.md — a86e27a
- [x] Phase 5b: PR #101 merged → master 66e2eb3; local server restarted on 66e2eb3 (:8765 → 200)
- [x] Follow-up: .q-bar rename (test_system_theme literal-colour rule) — 760905b (PR #102)
- [~] Full suite in batches (2-CPU sandbox, ~2 h for all files): see Status

## Status
Related suites green: test_jobs_panel_layout, test_export_queue, test_export_floating, test_job_autoclose,
test_resumable_studio, test_remove_job, test_export_next_episode, test_export_dialog, test_export_sections,
test_jobs_window, test_export_errors_visible. test_upload_only_mode: 1 pre-existing failure (same on master 66102a1:
"normal mode reads a running job every ~0.5 s").
