# HANDOFF — Khordegir Studio

Self-contained folder meant to be merged into the `ai-video-editor` repo (e.g. as `ai_video_editor/studio/` + a `slides`
subcommand calling `khordegir.cli.main`). All static assets (stage, templates, themes, fonts, GSAP, js-yaml, editor,
OBS prompter template) live **inside** the `khordegir/` package so they ship with `pip install -e`. When merging, add
package-data for `khordegir/**/*.{js,css,html,json,woff2,png,jpg,yaml}`. Python Playwright (sync API) is the renderer.
See also: [ARCHITECTURE.md](ARCHITECTURE.md) · [ROADMAP.md](ROADMAP.md) · [README-fa.md](README-fa.md).


## Prompter voice v2 (2027-01-02) — branch `feat/prompter-voice-v2` (slices merged to master: c021e64 P0–P5+P11, 93f0804 P6–P8)

Owner asks: strip always centred, Voice follow on by default with auto next slide, auto model install + status chip +
mic meter + mic picker, fa/en, ≤300 ms latency, **reverse flow** (current line on top, spoken lines kept below, dimmed),
minimal slide preview while recording, in every recording surface (incl. editor `recording-studio-ui.js`, phone /prompter).
Full plan, checklist, file map and tests: [docs/plans/prompter-voice-v2.md](docs/plans/prompter-voice-v2.md).
Done in /studio: centred strip, reverse flow, 🎙 Voice follow toggle, auto next slide, slide thumbnail while recording,
status chip (Listening ● / Recogniser stalled — resyncing / Model downloading n% / Fallback: voice level / Mic not found),
mic level meter, recognised-word glow, stall re-sync (`resyncStep`), ⚙ mic picker (same input as the recording by
default), speech model auto-install on first use (`/live/asr/model/{status,install}`, desktop prewarm at project open).
Tests: camera-close + flow 37 passed, 1 skipped; desktop camclose 6. Next: P10 editor recording window + phone /prompter
(shared module), P12 latency/CPU numbers, P13 docs, P14 final merge. Sandbox test setup: see plan log.

## Research: small-channel breakouts (2027-01-01) — branch `research/small-channel-breakouts`

Packaging research for Asho History lives in [research/](research/README.md) (cases, every channel looked at incl. rejects, patterns,
History on Trial scoring + recommended order, sources, raw notes, tools). Its own handoff: [research/HANDOFF.md](research/HANDOFF.md).
New rule PRINCIPLES.md #39: every `package.md` cites ≥ 2 `research:<key>` entries (MASTER-PROMPT.md → VIRAL PACKAGING GATE item 1).

## Status (2027-01-01) — branch `feat/pro-camera-default`: Pro camera ON by default for every recording
* **Owner's ask:** every recording uses the full Pro camera look and the smart features automatically, no setup; never
  background removal / segmentation.
* **Done:** `smart-look.js proDefault` = `pro_camera.pro_default` (+ `PRO_OFF`, `proOn`/`pro_on`, `PRO_DEFAULT_GRADE`
  "natural"): a `params.look` without `pro` gets `pro_look(0.7)` with the Natural grade (user keys win); `pro: 0` is an
  explicit off and is kept; `smartCam` → on/Calm unless `on` was set; `cutout` only ever stays as set. The Camera panel
  applies it at boot (persisted, posted to the stages, lands in the take sidecar → export) and on Reset. Badge
  `#khProBadge` "🎬 Pro camera: On ✕" (bottom left, natural camera on) and the `#cpPro` button toggle on/off; turning on
  keeps a picked grade. Cache-busters → `20270101p2`. Doc: `docs/pro-camera-look.md` "On by default".
* **Tests:** new `tests/test_pro_camera_default.py` (5: defaults, explicit off / user keys / idempotent, JS ↔ Python
  parity in node, export really applies it, panel wiring). Updated: `test_pro_camera.py` browser flow (default on,
  badge off, off survives reload, on again), `test_presenter_camera_reset.py` (Reset = defaults),
  `test_smart_camera.py` (Smart camera on by default, then explicit off). Green: test_pro_camera 26, default 5,
  camera_reset 3, smart_camera 19, visuals_off 14, presenter_camera 13 (+1 skip), dark_studio + natural_look 24,
  p13 5, presenter_recording 2, presenter_browser 2 of 3 — `test_live_cutout_still_subject_does_not_flicker` fails
  (0.019 vs 0.01): it loads only `cutout-gl.js` (background-removal path, untouched here), so it is pre-existing.
* **Left:** nothing for this ask.

## Status (2027-01-01) — branch `feat/record-prompter-top`: camera-close prompter with offline voice-following scroll
* **Owner's ask:** "in the record hide the top menu bar to make the prompter much more closer to the camera to top" — he
  reads from the Studio with a phone webcam (Iriun) on top of the laptop screen; then: auto-scroll with his voice, fully
  offline.
* **Done:** `live_ui/camera-close.js` (strip docked at the top edge, top chrome hidden, controls as a bottom-right pill,
  keys, ⚙ settings persisted as `cc*` prefs), `live_ui/prompter-align.js` (pure matcher / VAD pacer / smoothing /
  fallback), `live_ui/prompter-mic-worklet.js` (level + 16 kHz PCM), `prompter_asr.py` + `/live/asr/*` routes + CLI
  `prompter-model` (Vosk small model with the script as grammar; faster-whisper fallback), `desktop/lib/camclose.js`
  (native menu bar hidden + full screen, IPC `kd:camclose`). Hooks in studio.js: countdown / rolling / pause / stop /
  beat. Docs: [docs/camera-close-prompter.md](docs/camera-close-prompter.md), START-HERE-GUIDE §6, STUDIO-FEATURES, Help
  → Keyboard shortcuts.
* **Shortcuts:** C toggle · Space pause scroll · + / − WPM · ↑ / ↓ and D / U lines · wheel · V mode · Esc leave.
* **CPU:** Vosk + grammar ≈ 1.5–2 % of one core; page cost within noise (the strip only animates while moving).
* **Tests:** `lib/prompterAlign.test.js` (18, node --test), `desktop/test/camclose.test.js` (5),
  `tests/test_camera_close_prompter.py` (16 + 1 real-Vosk test when `KHORDEGIR_VOSK_MODEL` is set).
* **Suite run before merge (2027-01-01):** root `npm test` 101/101, desktop 121/121, lint ok; 30 related pytest files
  (studio record, settings, theme, export, lens cue, vibe, timeline, presenter, branding, …) green except pre-existing /
  load-dependent ones that fail the same on origin/master: `test_export_errors_visible::test_dialog_shows_the_reason…`
  (jobDock intercepts the click), `test_upload_only_mode::…pauses_everything…` (poll timing), `test_branding::
  test_finish_through_the_job_system` (ffmpeg in the sandbox); `test_studio_record::test_every_beat_served_stage_prompter_studio…`
  needs > 2 min on the shared box (crash / timeout, not related: /stage and /prompter do not load the new scripts).
* **Left / ideas:** voice follow on the phone /prompter page; per-beat grammar for very long scripts.

## Status (2027-01-01) — branch `feat/pro-camera`: the Pro camera look (natural camera, no segmentation)
* **Owner's ask:** "make the camera look much more expert, like a real, well-experienced camera man is behind my camera"
  (a phone through Iriun Webcam), then "his room isn't a good YouTube set". **Changed by the owner:** no background
  removal or segmentation of any kind (heavy and inaccurate) — the real room kept, polished. Phase 4 (mask blur) and
  6b/6c (replace background, mask quality), mask rim light / separation and procedural backdrops are **dropped** (none
  was ever committed).
* **Done (each its own commit, pushed):** `khordegir/pro_camera.py` (export) + the Smart look shader and helpers in
  `live_ui/presenter/smart-look.js` (live), same maths, every step a `params.look` switch (off by default):
  1 grade (`grade` natural / cinematic-warm / moody, `gradeAmt`; S-curve, lift, warmth, saturation, skin protected) ·
  2 cleanup (`tdn` temporal denoise with the last frame — two swapped textures live, `_prev_view` on export; `sharpen`
  cored luma-only; `deband`) · 3 operator (`follow`: face from skin colour on the meter's 96×54 picture, critically
  damped spring + 3 % dead-zone, headroom 0.42; `followZoom`; `zoomCap` resolution budget; Smart camera Calm does the
  punch-ins / sentence-break cuts) · 4 room polish (`subject` light around the face box, `edge` falloff, `roll`
  highlight roll-off, `split` tone, optional `wash` amber/teal/purple + `washAmt` + `washSide`, optional `grain` —
  Wang hash, bit-identical live/export) · 5 one-click **Pro camera** (`pro_look(strength)` / `proLook`, default 0.7)
  in the Camera panel (Smart camera section) with a switch per part, pickers, a low-res hint; `smart-look.js` now also
  loads in studio.html; cache-busters bumped. Doc: `docs/pro-camera-look.md` (Iriun tips + "Make the real room look
  better").
* **Tests:** `tests/test_pro_camera.py` (per phase: maths, JS ↔ Python parity in node, shader ↔ export parity in
  Chromium/WebGL2, export determinism hashes, the Camera panel one-click flow, the doc).
* **Export cost:** 1080p full-screen natural camera ≈0.68 s/frame with the preset vs 0.35 s plain Smart look (≈1.9×) on
  the sandbox CPU; live preview is GPU.
* **Frames:** `/workspace/work/procam-*.png` (grade / cleanup / operator / room before–after, full preset).
* **Tests on the branch (final):** general suite (browser skipped) **1198 passed / 0 failed / 195 skipped**;
  `test_pro_camera.py` 26/26 and `test_smart_camera.py` 19/19 with Chromium; camera/presenter browser tests run in
  chunks **94 passed / 2 failed**, both failing identically on master (pre-existing, not from this branch):
  `test_presenter_browser.py::test_live_cutout_still_subject_does_not_flicker` (background-removal engine only, flicker
  0.019 > 0.01) and `test_presenter_crop.py::test_stage_layer_runs_the_natural_camera_with_no_model` (headless Chromium
  page closes mid-glide — `TargetClosedError` — on the sandbox's software GPU; same on origin/master).
  `test_presenter_visuals_off.py::test_uncalibrated_dim_wall_with_lamp_is_cut_cleanly` needs >2 min (3 params, 106 s
  alone) — give it a longer limit. History suite not rerun for this branch (no history code touched).
* **Latest master merged in** (Jobs panel / Export dialog #101 + #102; studio.html auto-merged, no conflicts). Rerun
  after the merge: `test_pro_camera` 26/26, `test_smart_camera` 19/19, `test_export_queue` 9/9,
  `test_jobs_panel_layout` 4/4, `test_export_dialog` 7/7, `test_export_floating` 13/13, `test_system_theme` 8/8,
  `npm run build` OK. `test_upload_only_mode.py::test_upload_only_mode_pauses_everything_but_the_jobs_and_resume_restores_it`
  fails (dock polls 1–2× in 3 s, wants ≥4) — **also fails with master's own studio.html / presenter files** on this
  loaded sandbox (timing under headless software GL); pre-existing, not from this branch.
* **Merged** to master `--no-ff`.

## Status (2027-01-01) — branch `feat/camera-vignette`: stronger corner shadow on the camera frame
* **Owner's ask:** darker, more cinematic corners on the camera (presenter) frame — visible but tasteful, face never darker.
* **Done:** `smart_look.vignette_in_window(win, amount, ow, oh, radius)` (export) and `vig()` in the Smart look shader
  (`live_ui/presenter/smart-look.js`, live) share one formula: corner falloff `smoothstep(0.55, 1.40, r)` (r = the
  window-normalised radius, y × 0.9; nothing inside 0.55 → the face is untouched) × a soft inner shadow along the rounded
  edges (width 7 % of the short side, 0.5 × the strength). Default `look.vignette` **0.4** (was 0.18); Camera panel →
  Smart camera → **Corner shadow** slider 0…1. Also fixed: the live natural camera drew black with Smart look off
  (mipmap min filter without mipmaps).
* **Tests:** `tests/test_smart_camera.py` (visible default, face untouched, smooth, hashed determinism, slider/default in
  the panel, shader ↔ export parity in Chromium/WebGL2). Before/after: `/workspace/work/vignette-{before,after}.png`.
* **Merged** to master as fcf3bb0 (general suite 1175 passed / 0 failed / 192 skipped).

## Status (2027-01-01) — branch `feat/timeline-editing`: trim, split, cut range and crop on the Studio timeline
* **What the owner asked:** "edit on the timeline … cropping or trimming … cut some part of the last of my video".
  The Studio Timeline (`live_ui/timeline.js`, Record → Timeline / T) now edits the session's video: drag a clip's edge
  to trim, **S** split, **Delete** ripple-delete the selected clip or the I–O range, **Q / W** trim to the playhead
  (W on the last clip = cut off the end), **I / O / X** cut a range, **C** crop (drag / exact edges / 16:9 · 9:16 ·
  1:1 · 4:5), **Ctrl/⌘+Z** undo, **Ctrl/⌘+Shift+Z / Ctrl+Y** redo, Reset edits. Snapping toggle moved from S to **N**.
  User guide + contract: `docs/timeline-editing.md`; START-HERE-GUIDE §5.
* **Model:** `khordegir/timeline_edits.py` + JS twin `live_ui/timeline-edits.js` (pure functions, same rounding;
  shared cases `tests/fixtures/timeline_edits_cases.json` run through both, outputs compared). Stored as optional
  `session.edits` (v1: `clips[{part,in,out}]`, `known`, `crop{x,y,w,h}` on the 1920×1080 frame). No key = v0 = no
  edits (old sessions unchanged); identity edits are removed; newer `v` refused. The server normalises on save.
  Retakes on an edited session: dropped parts lose their clips, new parts are appended whole.
* **Export:** `finish.session_plan` → edited program; `stitch_session` cuts each clip with `-ss/-t` and concats video +
  audio together (sync), merged beats on the edited clock (crisp re-render follows), crop before the logo; crisp path
  crops in `mux_visuals`; crop + plan in the step options (cache invalidation). All paths (Studio Finish, background
  exporter, CLI, `take_length`) go through it. An edited session is always exported as the session (Export source
  "last take" included); edits win over Best takes picks.
* **Tests:** `tests/test_timeline_edits.py` (model, migration, JS parity, server save), `tests/test_timeline_edits_export.py`
  (last seconds cut → duration + flash/beep sync via ffprobe/signalstats/silencedetect; split+delete+9:16 = 606×1080;
  numeric crop; crisp mux crop; old session unchanged; merged beats), `tests/test_timeline_editing_ui.py` (the real
  page: W, undo/redo, S+Delete, I/O/X, edge drag, crop preset + numeric, then Finish = the timeline's length and size),
  `lib/timelineEdits.test.js` (root `npm test`: model + History).
* **Verified** (2027-01-01, branch tip on `origin/master` `5cb7540`, 2-CPU arm64 sandbox, file-by-file runs): general suite
  (`KHORDEGIR_SKIP_BROWSER=1`, `-k "not history"`) 1174 passed / 0 failed / 190 skipped; history tests (browser)
  785 passed / 1 skipped (`NATURAL_EARTH_DIR` not set); `test_timeline_editing_ui.py` + `test_timeline_project_switch.py` with the browser 5 / 5; desktop
  `node --test` 114 / 114; root `npm test` 83 / 83. Fixed on the way (all also failing on master, none caused by the
  timeline work): (1) `perf.runnable_prefix` probed the nice/ionice wrapper by running `sys.executable -c ""` — the
  export tests stand a slow script in for Python, so the probe blocked the first export of a process up to 10 s and its
  grandchild was taken for the export's; `test_export_floating::test_stop_ends_the_command…` and
  `test_export_queue::test_exports_queue_one_at_a_time…` failed whenever they ran first in a process. The probe now
  execs `true` (regression test `test_perf.py::test_priority_probe_never_runs_the_python_executable`); test_export_queue
  ×5 and test_export_floating ×3 green after it. (2) `test_vibe_music` anchored on `startRecording() {`, which #98 made
  `startRecording(opts)`. (3) two queue-only `test_export_worker` tests let a real worker pick up the queued step (race).
  Sandbox note: `ai-edge-litert`, `brotli` and `shapely` had to be reinstalled (`test_presenter_p12_face` fails and two
  history tests skip without them).
* **Limits / open:** one crop for the whole video (no per-clip crop, no keyframed reframing); no clip reordering, no
  gaps, no speed/fade per clip; the timeline needs Flags on (the default) — with Flags off a take has no session to
  edit; undo history lasts while the timeline is open; the slide Editor's separate voice NLE (`lib/nleTimeline.js`,
  node editor) is untouched.

## Status (2026-12-09) — branch `quest-dopamine`: Creator Quest motivation layer + YouTube stats
* **Engine** `khordegir/creator_quest.py` (stdlib, pure functions; state `.creator/quest-state.json`, gitignored,
  `KHORDEGIR_CREATOR_DIR` overrides): XP/levels (100 XP, ×1.35 per level, Persian level names), **weekly** upload
  streak (Saturday weeks, goal 1–3/week; current week pending; freeze tokens: start 1, +1 per 4 kept weeks, max 2,
  used automatically), deterministic daily (3 of 11) / weekly (publish + 2 of 6) quests, some auto-verified
  (`auto:` rules), cosmetic variable rewards (tips / page themes / bonus XP, 25 % + pity every 4, toggle), 20
  achievements with progress (`ACHIEVEMENTS`), milestones (subs/views/videos), personal bests (celebrated only when
  the record-holder video changes), momentum bonus (+30 XP for starting the next video ≤ 48 h after a publish),
  weekly recap, "rest" message when today's quests are done. `apply_action` / `ingest_stats` return *effects*
  (xp, levelup, quest, loot, achievement, pb, publish, momentum…) that the page plays.
* **YouTube** `khordegir/youtube_stats.py`: OAuth 2.0 installed-app flow (loopback redirect to
  `http://127.0.0.1:<port>/creator/yt/callback`, PKCE S256, `access_type=offline`), scopes `youtube.readonly` +
  `yt-analytics.readonly`; client from `.creator/youtube-client.json` (Google's downloaded JSON) or
  `KHORDEGIR_YT_CLIENT_ID/SECRET` / `KHORDEGIR_YT_CLIENT_FILE`; refresh token `.creator/youtube-token.json` (0600).
  Fetch: channels(mine) → uploads playlist → 12 recent videos (views/likes/comments/duration); Analytics: 7/28-day
  totals (views, minutes, avg duration, avg %, subs ±), 28-day daily views, per-video metrics, first-48-hour views
  per video. Cache `.creator/youtube-cache.json` (refresh interval from settings, default 15 min; `?force=1`).
  Analytics failure keeps Data API stats (warning); revoked/expired token → token removed, last stats + error shown.
  Offline: manual entry (`.creator/manual-stats.json`) and YouTube Studio *Table data.csv* import (EN + some FA headers).
* **HTTP** `khordegir/creator_api.py`: `/creator/state|action|yt/connect|yt/callback|yt/disconnect|stats/manual|
  stats/csv`, **loopback clients only** (403 otherwise). Mounted in `live.py` by two isolated 3-line hooks (top of
  `do_GET` / `do_POST`); standalone `python3 -m khordegir.creator_api [--port 8766]` serves `/quest` without a project.
* **Page** `live_ui/quest.src.html` (→ `quest.html` via `images.build_quest_html`, which `khordegir prompt` runs):
  Persian-first RTL in Vazirmatn; HUD (weekly streak, freezes, level bar, today ring), momentum + personal-best
  banners, streak strip (8 weeks), daily/weekly quests, channel card (milestones, 7/28-day tiles, sparkline, insights,
  recent videos with retention bars, connect/refresh/disconnect/manual/CSV), weekly recap, the existing 12-stage video
  plan (translated; ticks give server XP once per task), achievements, themes + tips, settings (sound, motion,
  surprises, weekly goal, quests per day, refresh minutes). Overlays: publish, loot chest, level-up (rays + WebAudio
  fanfare), personal best. Opened as a file it falls back to the old local-only plan + an "offline" note.
* **Tests** `tests/test_creator_dopamine.py` (34: levels, streak/grace/freeze, quests, loot pity, momentum,
  achievements/milestones/48-h insight/PB from stats, mocked Google OAuth + Data + Analytics, cache, revoked token,
  CSV, HTTP routes standalone + via `live.py`, non-loopback 403, Chromium page served + file mode with no JS errors).
  Demo data / screenshot: `python3 tests/quest_demo.py out.png [width]`.
* **Not done**: not run against the real Google APIs (only mocked); Persian YouTube Studio CSV headers are guesses;
  "reply to comments" quests are self-reported (read-only scopes can't verify replies); no OS notifications by design;
  `cli.py` has no `quest` subcommand (use `python3 -m khordegir.creator_api`) to keep cli.py untouched.

## Status (2026-12-09) — branch `viral-visuals-raea`: style kit viral-v2 + optional RAEA export
* **viral-v2** (`khordegir/styles/viral-v2/`, frozen; default for `new`/`catalog`/`prompt`): all viral-v1 components +
  19 templates — `chapter_overview`, `chapter_title`, `chapter_progress`, `true_false`, `stat_counter`, `timeline_track`,
  `versus_split`, `top_countdown`, `question_hook`, `map_pin`, `define_term`, `name_tag`, `kinetic_words`, `annotate_text`,
  `parallax_photo`, `split_screen`, `but_wait`, `data_reveal`, `quote_cinematic` — on the shared `stage/viral-kit.js`.
* **Transitions** in `stage/cine.js`: `flash blur ink push wipe punch` added to `cut match whip zoom mask leak burn glitch
  carry dim`. The new six only appear with `cine_kit: v2` (the v2 style sets it) or an explicit `cine_transition`; a
  viral-v1 deck may not use them (lint error). viral-v1 frames are unchanged (golden test passes); lock re-frozen.
* **Pacing lint** (`catalog.lint_pacing`, `style.json → pacing`): hook change ≤ 3 s, static beat > 6.5 s, pattern
  interrupt every 20–40 s, `but_wait` ≤ 3, photo beats ≥ 35 %. Retention lint now reads Persian too.
* **Master prompt**: `MASTER-PROMPT.md` is generated for viral-v2 (Persian-first, full schema, allowed values, pacing
  rules, worked example); v1's is `MASTER-PROMPT-viral-v1.md`. Never hand-edit; `python3 -m khordegir prompt [--style viral-v1]`.
* **RAEA export** `python3 -m khordegir raea <project>` → `out/raea/{edit.tsx, beats.json, public/}`. Optional; RAEA
  (FSL-1.1-ALv2) is not bundled; never run against real RAEA (only `tests/raea_mock/` stand-in); Persian shaping in RAEA
  unverified; the Chromium stage remains the reference renderer.
* **Showcase** `examples/viral-v2-showcase/video.yaml` (23 beats, every v2 template, all six new transitions; lint 0
  errors); preview `examples/viral-v2-showcase/preview/contact-sheet.jpg`.
* **Tests** `tests/test_viral_v2.py` (templates build in Chromium with no errors, transitions settle, catalog/schema/prompt
  /lock in sync, showcase lint, pacing on a bad deck, RAEA export; stand-in render needs esbuild + react + react-dom in
  `tests/raea_mock/node_modules` or `RAEA_MOCK_NODE_MODULES`, else skipped).
* **Open**: real RAEA render + Persian check on a GPU machine; showcase photo-beat share is 3/23 (lint INFO, below the
  35 % aim); two `test_stage_render.mjs` motion-token count tests and the `stageRenderer` Chromium-binary npm test fail
  on master too (unrelated to this branch).

## Status (2026-11-25)
* Working: stage + Python Playwright frame-seek renderer + ffmpeg (verified: `videos/ensaf-mehrabani/out/slides/slide-15.mp4`,
  1920×1080, 30 fps, 180 frames, H.264 yuv420p, 6.0 s; frames at 0.1/0.5/1.0/5.9 s checked: fade-in, count-up 0→80٪ in Persian
  tabular digits, mask entrance, clean final frame). Also `examples/out/public-goods.mp4` (Fehr & Gächter 2000 line chart).
* `python3 -m khordegir build videos/ensaf-mehrabani` builds all 33 slides + PDF + `steps_data.lua` (38 steps, identical
  layout/slide sequence to `slides/studio/steps.json`) + prompter from the **corrected** `script-v3-natural.md`.
  The 33 MP4s currently in `videos/ensaf-mehrabani/out/slides/` were rendered before `fx.js` existed (no variants/grain);
  only slide-15 is from the current engine. Re-run the build to refresh (~30 s per slide per core; incremental cache).
  Nothing was copied into `slides/studio/` (yaml has `copy: [mp4]`; run with `--copy-to` when wanted).
* Render speed: ~0.15–0.3 s per frame (screenshot-bound). 2 parallel workers (`--jobs`).

## File layout
```
khordegir-studio/
  build.sh, khordegir-studio.desktop     double-click build (Persian prompts/errors)
  requirements.txt, .gitignore           (out/, node_modules/, caches)
  videos/<name>/video.yaml (+ img/, out/) one folder per video; ensaf-mehrabani = real worked example, _new-video = starter
  examples/public-goods.json             standalone chart spec example (render command)
  khordegir/
    cli.py project.py render.py index.py outputs.py importer.py gallery.py
    stage/   stage.html core.js charts.js fx.js template-lib.js stage.css
    templates/<name>/{schema.json, template.js, [template.css], preview.png}  + _index.js (generated)
    themes/  khordegir-dark.js + _list.js (generated)
    fonts/   Vazirmatn Regular/Bold/Black .woff2      vendor/ gsap.min.js (3.15.1, GSAP standard no-charge license), js-yaml.min.js (MIT)
    editor/  index.html editor.css importer.js editor.js(stub)
    obs/prompter_template.html   starter/video.yaml   gallery/{GALLERY.md, gallery.png, samples/}
```

## Template contract (drop-in folder)
`templates/<name>/schema.json`
```json
{ "name": "big_number", "label": "عدد بزرگ", "description": "…", "category": "عدد", "order": 20, "version": 1,
  "aliases": ["big-number", "عدد"],
  "fields": [ {"key": "number", "label": "عدد", "type": "text", "required": true},
              {"key": "color", "label": "رنگ", "type": "select", "options": [["accent","زرد"],["danger","قرمز"]], "default": "accent"} ],
  "example": { "number": "80", "suffix": "٪", "layout": "SCAM" } }
```
Field types used: `text, textarea, number, select(options), image, list (one per line), table(columns), series`.
`templates/<name>/template.js`
```js
Stage.template({ name: "big_number", build(s, A) { /* s = slide fields; A = API */ } });
```
After adding a folder run any command (or `python3 -m khordegir index`) to regenerate `_index.js`; `gallery` makes `preview.png`.
External folders: `KHORDEGIR_TEMPLATES=/a:/b`.

### Build API `A` (core.js)
* geometry: `A.W/H`, `A.L` (theme layout), `A.scam`, `A.area {x,y,w,h,left,right,bottom,camTop}` — in SCAM `area.left`=650 keeps the camera box `[24,740,584,1055]` empty.
* DOM: `A.el(tag, cls, parent, style)`, `A.box(...)`, `A.text(parent, str, role, cls, style)` (markup `*accent* ~danger~ _muted_ ==highlight== __underline__`, Persian digits, Latin runs isolated LTR), `A.fit(box, minScale)` auto-shrinks text.
* motion: `A.enter(el, role, i, extra, over)` roles: `eyebrow title body card bubble badge image note` (timings from theme.motion; variant from fx.js); `A.at(role,i)`; `A.count(el,{to,from,prefix,suffix,decimals,at,dur})`; `A.image(parent, src, x,y,w,h, {motion,fit,border,dim,radius})` (frame reveal + Ken Burns on `Stage.amb`); `A.draw(svgPath, at, dur)`, `A.pop(el)`, `A.svg/A.svgEl`.
* charts: `Stage.chart(A, box, spec, t0)` → `Stage.charts.{bar,hbar,line,counter,compare}`; add a type by assigning `Stage.charts.<type> = (A, box, spec, t0) => {...}` (e.g. inside a template.js).
* shared helpers: `Stage.T.header/data/list/pairs/series/lineSpec/tone` (template-lib.js).
* Stage-level extras applied to every slide: `source`, `note`, `background {image, dim, color}`, `duration`, `glow:false`.

## Motion grammar (enforced by API usage)
* Entrances only: text/cards/bars/lines tween in once (≤ ~1.2 s, counters 1.15 s, bars 0.65 s, lines 1.2 s) and then **never move/scale**.
* Only images inside frames (Ken Burns linear 1→1.055, x 0→−14 px over 20 s, or zoom-out/pan) and background layers (glow sine 12 s, dust, grain, leak, depth backdrop) keep moving.
* Easing: power4.out (0.16,1,0.3,1) entrances; power3.out (0.22,1,0.36,1) counters/charts; back.out(1.2) bubbles/badges.
* Accent #FFD600 = key/positive only; #E53935 = negative only (red text bold ≥28 px, `.dng` uses #FF5252).

## Seeded variant / atmosphere hooks (fx.js) — implemented minimally
* `Stage.fx.setup(slide)` picks per slide from seed `"<video-folder>:<slide-no>"` + `slide.seed`: `variant` (rise|slide|mask|blur|scale), image `motion` (breathe|zoom-out|pan-left|pan-right|depth), glow position, `leak`, `dust`, `accentFx`. Slide overrides: `variant`, `motion`, `seed`, `fx:{leak,dust,grain,accent}`. Theme defaults: `theme.fx`.
* `FX.from(role, m)` returns entrance from-vars per variant; `FX.atmosphere`, `FX.grain`, `FX.depth`, `FX.post` (highlighter/underline sweeps), `FX.cue` (sound cues → `out/sound_cues.json|txt`).
* Live-background library, "alive" image mode and OBS loop export are **not** implemented (see TODO).

## TODO (everything requested, not done)
1. **Template catalog** (waiting for Gemini catalog): maps (world/Iran/Europe choropleth, pins, routes, city dots), all chart types (stacked/grouped bar, area, pie/donut, scatter, histogram, waterfall, slope, dumbbell, funnel, gauge, sparkline, heatmap, sankey, waffle/pictogram, tree-map), curves & math (functions, distributions, before/after curves), diagrams (flowchart, cycle, venn, pyramid, matrix 2×2, mind-map, timeline vertical, process steps, decision tree), shapes/annotations (arrows, callouts, circles on images, zoom-in loupe), documents (paper/headline/tweet/news/article/receipt/contract mockups with highlight), people (quote card with portrait, lower-third, versus card), checklists/scorecards. Each = one folder.
2. **Variants**: per-template variant sets beyond the global 5 entrance styles; idle variants; verify every variant × template visually (gallery matrix).
3. **Alive images**: seeded in-place drift/rotation ±0.5°, float, parallax layers (`A.image(..., {alive:true})`).
4. **Live backgrounds**: `background: bokeh|dust|aurora|mesh|rays|grid|flowfield|shapes|orbs|random`, dark, dimmed under text areas, seeded/time-based; `khordegir bg <name> --loop 10` → seamless loop MP4 for OBS (make all ambient tweens periodic over the loop length).
5. **Editor** (`editor/index.html`): gallery modal, schema-driven Persian forms (table/list/image pickers), drag reorder, theme dropdown, live iframe preview (bridge already in core.js: `postMessage({cmd:'load', slide, theme, camGuide})`), YAML load/save via js-yaml, script importer UI (importer.js done), blob-URL image mapping. Currently a stub that previews template examples.
6. **Importer**: `---` separators and `>>>` lines done; add `[قالب | key=value]` for every new template; round-trip tests.
7. **OBS integration**: copy rules in yaml (`studio`, `copy`), MP4 + PNG fallback already supported by hark_studio.lua; add audio cue track export (WAV with ticks/whooshes from `sound_cues.json`).
8. Performance: screenshot-bound (~0.2 s/frame). Options: CDP `Page.captureScreenshot` with `optimizeForSpeed`, hold-frame reuse when nothing ambient moves, lower-res ambient layers.
9. Tests: pytest for project/importer/index; golden-frame tests for templates.
10. Retired: the earlier Pillow prototype in `../chart-animator/` (kept only because `slides/studio/layers/slide-12.json` references its `specs/slide-12.json`).
