# System theme — handoff (branch feature/system-theme)

Stopped at the daily credit limit. NOT merged.

## Done
- khordegir/live_ui/theme.css: design tokens, dark (= the old colours exactly) + light (AA contrast). Core tokens --k-bg/surface/panel/raised/control/hover/text/text-dim/line/acc/acc-fill/acc-line/focus/ok/danger/warn/info/shadow/scrim, prompter --p-*, timeline --k-tl-*, meter --k-meter-*; generated long tail --k-<role>-<hex>. Old names --bg/--fg/--dim/--acc/--panel/--line alias the chrome tokens.
- theme.js (head, blocking, before first paint): html[data-color-scheme], System follows prefers-color-scheme live, storage event syncs windows, KhordegirTheme.set/token.
- studio.css + wordplay.css converted (tools/theme_convert.py); studio.html/js: Preferences → Appearance → Theme (System default / Light / Dark) + "Prompter always dark" (default ON: read on camera / beam-splitter glass); prefs.theme / prefs.prompterDark, applied+saved on change, per-section reset. User's own prompter colours always win.
- timeline.js canvas reads tokens; setup-status.js; prompter.html (all prompter → follows Prompter always dark); quest.src.html + rebuilt quest.html (fallbacks for file:// use).
- Stage/video untouched: stage.html, #stageArea/#stageBox/#camPreview/#nextThumb .th, recorder window, recording canvas.
- desktop/lib/theme.js + main.js/preload.js: nativeTheme.themeSource from the choice (kept in config.json for the next launch), window backgroundColor per theme, splash in theme, kd:theme IPC, repaint on nativeTheme "updated". Editor window stays dark (its page is dark-only).
- Tests: tests/test_system_theme.py (6 pass: tokens defined, no literals left, WCAG AA both themes, browser light/dark zero errors + live switch + persistence + prompter, stage byte-identical across themes); desktop/test/theme.test.js (desktop suite 41/41 pass).
- Screenshots: /workspace/work/theme-shots/ (studio, dictionary, preferences, light+dark).

## Remaining (exact steps)
1. Finish the existing studio suite: files run so far (26/81) all passed. Run the rest: `cd khordegir-studio && python3 -m pytest -q tests/` (run in chunks; known noise: BrokenPipe tracebacks from the test server).
2. Docs: add "Appearance → Theme" + "Prompter always dark" to khordegir-studio/STUDIO-FEATURES.md, studio-features.json (live_ui/studio-features.json, features prefs.theme, prefs.prompter_dark) and README-fa.md if it lists features; check test_settings_sections / feature-list tests still pass.
3. Not visually verified: timeline canvas in light (needs a recording), job cards with a live job, Word Play mid-game, Channel/YouTube/analytics dialogs. Shoot them in light and fix any token with tools/theme_convert.py logic or a hand override in theme.css light block.
4. PR #50 (jobs window, feature/upload-daemon) was still open. After it merges: rebase onto master, link /live_ui/theme.css + theme.js in the head of its jobs page (before its CSS), convert its colours (`python3 tools/theme_convert.py <its .css or .html> --tokens khordegir/live_ui/theme.css --write`, do NOT pass theme.css as an input), set its BrowserWindow backgroundColor via winBg() in desktop/main.js, re-run tests.
5. Merge only after 1–4 and the user's go-ahead stands; verify master contains the merge.
