# Plan: camera-close prompter v2 — centred, reverse flow, reliable voice follow, auto slide advance

Branch: `feat/prompter-voice-v2` (from origin/master 9ea2744). Base feature: camera-close prompter merged in 30ba0e3,
Pro camera default since b7a4602. Existing doc: `docs/camera-close-prompter.md`.

**Resume rule:** this file is the source of truth. Anyone can resume from origin alone: read the checklist, pick the
first unchecked item, commit + push after every small change, tick the box here in the same commit.

## Owner feedback (verbatim gist)

1. "Make it always go to the centre of the screen horizontally."
2. "An option that anytime it's on, the prompter scrolls the prompts based on my voice and even changes the slide at
   the appropriate time. It must detect my speech."
3. Spoken words/sentences must NOT disappear (he may still be on them). **Reverse flow**: the current line sits at the
   TOP, nearest the lens, with the upcoming words on it; lines already spoken move DOWN below it (3–5 past lines,
   dimmed by age, still readable, never removed instantly). Matcher must tolerate going back to a past line.
   Reverse flow is the default; the old layout stays as an option.
4. While recording, the slide/screen preview is low priority: shrink it to a minimal thumbnail in a corner so the
   prompter gets the space.

## Requirements

### R1 Centring (every surface)
- Strip always horizontally centred under the camera: `left:50%; transform:translateX(-50%)` (or
  `margin-inline:auto`), default width 50 % of the screen (setting range 30–100 %), text `text-align:center` for both
  LTR and RTL.
- Width setting kept, but it can only change width, never offset. Remove/ignore any saved left/offset value.
- Applies in /studio, desktop app, editor recording window, phone /prompter page.

### R2 Every recording surface, one shared module
- Surfaces: `live_ui` /studio (camera-close.js), desktop app (desktop/lib/camclose.js = window chrome only),
  editor recording window (`khordegir/editor/recording-studio-ui.js`, currently its own "Big Active Teleprompter"),
  phone /prompter (`live_ui/prompter.html`), OBS console prompter (`obs_console/prompter.js`) if it records.
- One module: `live_ui/camera-close.js` exported as a mountable component
  (`mountCameraClosePrompter(host, {getScript, onNextBeat, micDeviceId, ...})`); pure logic in
  `live_ui/prompter-align.js` (+ new `prompter-flow.js` for layout/auto-advance pure functions). Other surfaces import
  it (served by the same server route) — no copies.

### R3 Voice follow toggle
- One clear "🎙 Voice follow" toggle, ON by default, saved in settings (localStorage + server settings).
- While on: scroll by recognised words AND auto-advance to the next slide/beat when the final words of the beat have
  been spoken: grace 0.6 s (range 0.4–0.8 s) after the final matched word or a detected pause; never mid-sentence
  (requires ≥ ~85 % of the beat's last sentence matched incl. last 2 content words); manual Next still works.
- Auto-advance ON by default whenever Voice follow is on (sub-toggle "Auto next slide", saved).

### R4 Reliable speech detection
- Model auto-install on first use / app start: server endpoint `POST /live/asr/model/install` (background, reuses
  `prompter-model --install` logic) + `GET /live/asr/model/status` with progress %; the desktop app triggers it at
  start. Offline after that. Lang picked from script (en / fa; both if mixed).
- No silent fallback: status chip on the strip: "Listening ●", "Model downloading 40%", "Mic not found",
  "Fallback: voice level", "Recogniser stalled — resyncing".
- Live mic level meter + highlight of recognised words (spoken = bright/underlined briefly, current word accent).
- Mic picker: defaults to the same input device as the recording (`deviceId` from the recorder); selectable in ⚙.
- Persian + English scripts (RTL rendering, fa normalisation: ي→ی, ك→ک, ZWNJ, diacritics, Persian/Arabic digits).
- Latency target ≤300 ms speech→scroll: 100 ms worklet chunks, partial results used for scroll, measure and log
  p50/p95 in ⚙ debug.
- Stall: if no recogniser result for 2 s while voice level says speaking → chip "resyncing", pace-based drift capped,
  re-sync on next matched phrase (≥3 consecutive words) anywhere in ±2 beats.
- Recogniser audio never goes into the take (separate muted audio graph; recorder path untouched) — test asserts it.

### R5 Reverse-flow layout (default)
- Current line at the TOP of the strip (nearest lens) with upcoming words; spoken lines stack BELOW it, newest first,
  3–5 past lines (default 4), opacity by age (1.0 → 0.75 → 0.6 → 0.5 → 0.4), still readable; lines leave only when
  pushed past the limit, with a fade (no instant removal).
- Re-read: if matcher jumps back to a past line, that line becomes current again (moves to top), the rest re-stack.
- Option "Layout: Reverse flow (default) / Classic scroll" in ⚙, saved.

### R6 Minimal slide/screen preview while recording
- During a take, the slide/screen preview shrinks to a small corner thumbnail (~160 px wide, bottom-left, click to
  enlarge temporarily) in every surface; restored when the take stops.

## Checklist

- [x] P0 Plan written and pushed (this file)
- [x] P1 Worktree: fast partial clone in `/tmp/pv2-wt` (`git clone --filter=blob:none --sparse`, sparse dirs live_ui, docs/plans, tests). pytest not in the sandbox python: `pip install --target /tmp/pv2-pylib pytest`, run with `PYTHONPATH=/tmp/pv2-pylib`
- [x] P2 Pure functions in `live_ui/prompter-flow.js`: `reverseFlowLines(lines, cur, keep)`, `shouldAutoAdvance(state)`,
      `centredStripStyle(widthPct)`; node tests — done: `tests/test_prompter_flow_v2.py` 10 passed (loads the module via node vm, repo is ESM `"type":"module"`)
- [x] P3 Centring in camera-close.js: `#ccStrip` left 50% + translateX(-50%) forced `!important`, default width 50vw (clamp 30–100), `#ccText` text-align centre. Other surfaces get it in P10 via the shared module.
- [x] P4 Reverse-flow layout + Classic option in camera-close.js — `#ccText` stays the hidden measuring layer, `#ccFlow` holds one block per measured line + an end block; `paintFlow()` orders/dims blocks via `KhPrompterFlow.reverseFlowLines`; lines beyond the limit sink (order 98) and fade (.45 s opacity + max-height). ⚙ Layout select (`ccY`→ccLayout) + Past lines (`ccP`→ccPast 3–5). Test `test_v2_reverse_flow_current_line_on_top_past_lines_below`.
- [x] P5 Voice follow toggle + auto-advance — prefs defaults + `migrateV2()`; visible `#ccVoiceBtn` "🎙 Voice follow" in the pill (aria-pressed, off → voice pace / manual, saved `ccVoice`, restarts the engine); `checkAdvance()` uses `KhPrompterFlow.advanceStep` on `asrPos` (matched words only → never mid-sentence), called from `hear()` + every level frame + a 120 ms re-check timer; reset on beat change and manual moves. Test `test_v2_voice_follow_toggle_and_auto_next_slide`.
- [x] P6 Status chip + mic meter + recognised-word highlight — `#ccStatus` chip via `statusOf()` (Listening ● / Recogniser stalled — resyncing / Model downloading n% / Fallback: voice level / Mic not found / Voice level / Manual); `#ccMeter` level bar (-60…-6 dBFS, yellow while speaking, shown when the mic tap is live: body.cc-mic); matched words get `.heard` for 0.7 s (`glow()`); stall = follow + speaking + no match 2 s (`stallCheck()`). Test `test_v2_mic_meter_word_glow_and_stall_resync_chip`. (Downloading % state is fed by P8 `cc.install`.)
- [x] P7 Mic picker (same device as recording) — ⚙ `#ccMic` select (pref `ccMic`, "" = same as the recording: the take's live stream from `studio.micStream()` or the Studio's `prefs.mic`), list from enumerateDevices on ⚙ open, restart engine on change. Test `test_v2_mic_picker_defaults_to_the_recording_input`.
- [x] P8 Model auto-install endpoints + progress — `prompter_asr.install_async/install_status/langs_of/auto_install_allowed` (vosk pkg via pip if missing, then the small model, md5 checked, progress %); routes `GET /live/asr/model/status`, `POST /live/asr/model/install` (langs from the beats, both when mixed ≥20 %); page `autoInstall()` when no model → chip "Model downloading n%", restarts into follow when done; desktop `prewarmPrompterModel()` after project open (config `prompterModelAutoInstall:false` / env `KHORDEGIR_ASR_NO_AUTOINSTALL=1` off). Never downloads under pytest unless `KHORDEGIR_ASR_AUTOINSTALL_TESTS=1` + fake `_urlopen`. Tests: 2 unit + `test_v2_first_use_installs_the_model_then_voice_follow` + desktop camclose.test.js.
- [~] P9 fa normalisation in matcher; stall re-sync — DONE: `resyncStep()` in prompter-align.js (≥3 consecutive script words anywhere in the beat, needs a content word, nearest repeat wins), used by hear() when stalled or the windowed matcher finds nothing; fa normalisation (ي/ك/ZWNJ/diacritics/digits) was already in normWord — node tests added. LEFT: latency measurement (P12); cross-beat (±2 beats) resync not done — manual Next/Prev covers it.
- [ ] P10 Share module into recording-studio-ui.js (editor window) and phone /prompter
- [~] P11 Minimal slide preview thumbnail while recording — /studio DONE (`thumb()` in camera-close.js, body `cc-rec`/`cc-big`, `studio.stageCaptured()` in studio.js guards tab-crop takes; test `test_v2_slide_preview_is_a_corner_thumbnail_while_recording`). LEFT: editor recording window + phone (with P10).
- [ ] P12 Tests (below) green; latency/CPU measured
- [ ] P13 Docs (`docs/camera-close-prompter.md`), Help shortcuts, HANDOFF.md updated
- [ ] P14 Merge latest origin/master in, merge --no-ff to master, push

## File map

| File | Change |
|---|---|
| `khordegir-studio/khordegir/live_ui/camera-close.js` | centred strip, reverse flow, voice toggle, chip, meter, mic picker, mount API |
| `khordegir-studio/khordegir/live_ui/prompter-align.js` | fa normalisation, re-read tolerance, stall re-sync |
| `khordegir-studio/khordegir/live_ui/prompter-flow.js` (new) | pure layout + auto-advance functions |
| `khordegir-studio/khordegir/live_ui/prompter-mic-worklet.js` | 100 ms chunks, level for meter |
| `khordegir-studio/khordegir/prompter_asr.py` | partials, model status/install endpoints, progress |
| `khordegir-studio/khordegir/editor/recording-studio-ui.js` | mount shared prompter; thumbnail preview while recording |
| `khordegir-studio/khordegir/live_ui/prompter.html` | phone page mounts shared prompter |
| `desktop/lib/camclose.js` | trigger model install at app start |
| `khordegir-studio/docs/camera-close-prompter.md`, Help shortcuts, `HANDOFF.md` | docs |

## Tests

- Pure (node, via pytest wrapper): end of beat detected → advance after grace; no advance on ad-lib pause mid-beat;
  re-read goes back (line returns to top in reverse flow); skip ahead; reverse-flow keeps 3–5 past lines dimmed by age,
  none removed instantly; fa normalisation.
- Browser (playwright): strip centred (|centre − viewport centre| ≤ 2 px) at widths 40/50/100 % in /studio, editor
  recording window, phone /prompter; reverse flow default DOM order; classic option; slide preview becomes thumbnail
  while recording.
- Status chip states (model missing → "Fallback: voice level", downloading %, mic not found, listening).
- Fallback test (no model → voice pace, chip visible, not silent).
- Recogniser audio not routed to the take.
- Suites: `tests/test_camera_close_prompter.py`, `tests/test_prompter_above_stage.py`, new `tests/test_prompter_voice_v2.py`.
  Run in < 2-min chunks, `--basetemp /tmp/pv2-*`. Known pre-existing failures: test_live_cutout_still_subject_does_not_flicker,
  test_upload_only_mode timing, test_export_errors_visible.

## Merge

`git merge --no-ff feat/prompter-voice-v2 -m "Merge feat/prompter-voice-v2: centred prompter with reliable voice follow and auto slide advance"`

## Progress log

- 2027-01-01: plan written (P0). Git on /workspace JuiceFS is very slow (ls-tree / status take > 1 min); use plumbing
  (temp index + commit-tree) or a sparse worktree.
- 2027-01-01: P2 done — `live_ui/prompter-flow.js` (clampWidth/centredStripStyle, reverseFlowLines keep 3–5 with age opacity 1→0.4, classicLines, createAdvance/advanceStep grace 0.6 s clamped 0.4–0.8, pause shortcut 0.35 s, fires once, reset on re-read). Next: P3 wire centring + reverse flow into camera-close.js.
- 2027-01-01: P3 done + P5 defaults (commit on branch). Next: P4 reverse-flow render in camera-close.js `render()`/scroll (use `KhPrompterFlow.reverseFlowLines` over `cc.lines`; with reverse flow the strip shows current line at top and past lines below, so scroll target is replaced by reordering line blocks), then finish P5, P6.
- 2027-01-01: P4 done. Browser tests now run in the sandbox: `pip install --target /tmp/pv2-pylib playwright`, `PLAYWRIGHT_BROWSERS_PATH=/tmp/pv2-pw python3 -m playwright install chromium-headless-shell`, `sudo apt-get install libatk1.0-0 libxcomposite1 libxdamage1 libatspi2.0-0`; sparse dirs added: stage, editor, history, starter, styles, templates, themes. Two console errors come from dirs still missing in the sparse checkout (presenter plate JSON, stage render) — same on the pre-P4 commit; filtered locally only with `-p pv2env` (/tmp/pv2-pylib/pv2env.py, not in the repo). Run: `cd khordegir-studio && PYTHONPATH=/tmp/pv2-pylib:. PLAYWRIGHT_BROWSERS_PATH=/tmp/pv2-pw python3 -m pytest -q -p pv2env tests/test_camera_close_prompter.py`. test_strip_docks updated for the v2 50 % centred default.
- 2027-01-01: P5 done; camera-close + flow suites 28 passed, 1 skipped. Next: P11 (slide thumbnail while recording), then merge the usable slice, then P6.
- 2027-01-01: P11 (/studio) done; camera-close + flow + above-stage 30 passed, 2 skipped. Merging the usable slice (P0–P5, P11 studio) into master; branch continues with P6.
- 2027-01-01: usable slice merged to master --no-ff as c021e64 (origin/master 9ea2744 had not moved). Branch continues: next P6 status chip.
- 2027-01-01: P6 status chip slice done (camera-close + flow 29 passed, 1 skipped). Next: mic meter (level from onFrame db → a bar in #ccInfo), then P7.
- 2027-01-02: P6 done (meter, glow, stall chip); P9 resyncStep + fa tests. flow 13 passed; new browser test green. Next: P7 mic picker.
- 2027-01-02: P7 done. Next: P8 model install endpoints.
- 2027-01-02: P8 done (sparse dir `desktop` added to the worktree). Next: P10 share module into editor recording window + phone /prompter.
