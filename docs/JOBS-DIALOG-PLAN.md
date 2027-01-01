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
- [x] Plan doc — commit `plan` (this file)
- [ ] Phase 1: float-window.js — click-to-front, dock-to-side, overlap avoidance, stable chips
- [ ] Phase 2: Jobs panel redesign (job-windows.js + CSS)
- [ ] Phase 3: Export dialog compact job strip + min-heights
- [ ] Phase 4: tests (pytest + playwright), small-window layouts, Esc
- [ ] Phase 5: STUDIO-FEATURES.md, PR, merge, restart local server

## Status / commits
(kept current below)
