# Reproducible videos — style kit `viral-v1`

A new video is **only data**: one `video.yaml` (+ its images). Every animation, transition, camera move, sound
cue and layout comes from the frozen style kit `viral-v1`; nothing is animated by hand per video.

| What | Where |
|---|---|
| The preset (defaults, allowed components, devices, rules, **version lock**) | `khordegir/styles/viral-v1/style.json` |
| Machine-readable component catalog (params, types, defaults, limits, sounds, transitions) — generated | `khordegir/styles/viral-v1/catalog.json` |
| JSON Schema for `video.yaml` — generated | `khordegir/styles/viral-v1/video.schema.json` |
| Few-shot beats quoted in the prompt (from the English Convey deck) | `khordegir/styles/viral-v1/examples.yaml` |
| Master prompt for Gemini / AI Studio — generated, never hand-edited | `MASTER-PROMPT.md` (+ Creator Quest's *Copy* button) |
| Golden deck (rebuilt from yaml alone in the tests) | `videos/english-convey-video1/` + `golden/` |

## New video in 5 steps

```bash
cd khordegir-studio
# 1. prompt: copy MASTER-PROMPT.md (or Creator Quest → Copy master prompt) into https://aistudio.google.com,
#    fill TOPIC / AUDIENCE / VOICE, save Gemini's whole answer as package.md
python3 -m khordegir prompt                       # regenerates MASTER-PROMPT.md + quest.html from the catalog
# 2. new: create the project (video.yaml, image-prompts.txt, thumbnail prompt)
python3 -m khordegir new my-video --from package.md
# 3. images: generate each prompt in videos/my-video/image-prompts.txt, save under the exact name in drop/
python3 -m khordegir images videos/my-video        # validates + crops to 1920x1080 into img/
# 4. lint + review (fix loop: paste the repair prompt back into the same Gemini chat)
python3 -m khordegir lint videos/my-video
python3 -m khordegir prompt --repair videos/my-video
python3 -m khordegir stills videos/my-video        # contact-sheet.png + slides.pdf
# 5. record / render — in the studio, no OBS (details: "Record in the studio" below)
python3 -m khordegir live videos/my-video          # open http://127.0.0.1:8765/studio → R = record, → = next beat
python3 -m khordegir finish videos/my-video/recordings/take-….webm             # → MP4 (1080p30, H.264 + AAC)
python3 -m khordegir finish videos/my-video/recordings/take-….webm --rerender  # crisp re-rendered slides + your voice
python3 -m khordegir reel videos/my-video --from 1 --to 12   # or render the continuous edit
python3 -m khordegir golden videos/my-video --update         # snapshot = proof it rebuilds identically
```

## Record in the studio (no OBS)

1. `python3 -m khordegir live videos/my-video` → open **http://127.0.0.1:8765/studio** in **Chrome or Edge** (Windows: same).
   Main view = the stage + your prompter + **Record** and **Next**. Everything else is in the menu bar (File · Create ·
   Edit · Record · Export · View · Help) and **Preferences** (Ctrl+,) — inventory: `STUDIO-FEATURES.md`.
2. **Edit → Lint deck** (0 errors). **Record → Devices…** pick the microphone (optional webcam PiP, countdown, folder);
   **Record → Test microphone** — speak, the meter should reach the yellow.
3. Press **R** → the browser asks to share **this tab** → Share → 3-2-1 → recording: the stage, cropped from the tab and
   composed at 1920×1080 30 fps (+ webcam PiP), and your microphone (browser voice processing off by default).
4. Read; press **→ / Space / PageDown** (or a clicker) once per beat. **K** pauses. **12 Enter** jumps to beat 12.
   For the sharpest capture press **F** (stage only) and read from your phone (`View → Prompter on your phone`).
5. **R** stops. The take streams into `videos/my-video/recordings/take-YYYYMMDD-HHMMSS.webm` while you record (if the
   server is unreachable the browser downloads it), next to `…beats.json` — the time every beat appeared on the
   recording clock (pauses removed).
6. **Export → Finish last take → MP4**, or `khordegir finish <take>.webm [--rerender]`. `--rerender` re-renders the
   slides with the reel renderer at exactly the recorded beat timings and lays your recorded audio under them —
   pixel-perfect slides whatever the capture size (Record → Source "voice + beat timings" records only the voice and
   always finishes this way). A take that went back/jumped is re-rendered per beat with a warning (sync can drift there).

### Vibe music while recording (headphones only)

Calm music in your ears while you record, to get the mood — it is **never in the take**.

- Footer **🎧 ▶** plays / pauses it, **⏭** crossfades to the next track, **▾** opens its options (also **Record → Vibe
  music while recording…**): *Vibe music while recording* on = it starts with **R**; track (the bundled library + your
  project `music/` files, default ★ **Atlantis — Audionautix**, CC BY 4.0); volume; fade in / out; *Duck the music while I
  speak*; *Pause it when the recording is paused or stopped*. It loops with a crossfade. **↺ Reset to defaults** resets
  only these; they are saved with the other settings (`~/.khordegir/prefs.json`, global — not per project).
- **Use headphones so the mic doesn't pick it up.** The recorder takes the microphone track alone (and the tab capture
  asks for no audio); the player has its own audio graph that ends at your speakers, so the only way music can reach
  the take is through the air from loudspeakers.
- **The music remembers the take:** a fresh take starts the track from the top (with the countdown). While you record,
  the music's track and position are logged on the recording clock every 0.5 s (and at every loop / jump) — kept with
  the part in the session file (`segments[].vibe`) and in the sidecar (`vibe`). Continue from a flag or retake a beat
  (X) and the music resumes exactly where it was at that moment of the earlier part: it starts the pre-roll / countdown
  earlier so it is on the spot when the take rolls, and re-syncs with a 0.4 s crossfade if it drifted more than 0.25 s.
  Works in the browser player and the server player (`ffmpeg -ss`). Parts recorded before this have no log: the music
  just keeps playing there. Tests: `tests/test_vibe_resume.py`.
- **Self-detection (speakers):** when the music does reach the mic through the air, *Duck the music while I speak* and the
  footer level meter ignore it. `vibe-echo.js` compares the mic spectrum (16 bands, 150 Hz–7 kHz) with the music the
  player is sending out (an analyser tap after the duck + volume gains): it measures the speaker→mic delay (multi-band
  envelope correlation, confirmed for 0.5 s, only on music-only frames), models the room's echo tail, learns the room
  coupling per band (fast during the first 2.5 s — the Record countdown — then only on music-only frames), tracks the
  room noise, and widens its safety margin by itself in a noisy or distorting room. Speaking = your voice above the
  predicted music + noise in at least 2 voice bands (or the whole frame clearly not the music) for 100 ms. Clip
  warnings stay on the raw signal. Not in the server-player route (an output the page can't reach): there the old
  level-only ducking applies. Check a room: `node tools/vibe_echo_sim.cjs music.f32 voice.f32 --snr 0 --noise -45`
  (16 kHz mono float32). Tests: `tests/test_vibe_echo.py`.
- Its buttons never change slides; arrow keys pressed on its slider / picker still move the slides. Served by the local
  Studio server (`/live/music/file`, HTTP Range), so it works offline. Desktop app: same, the native recorder records
  only the microphone.
- **Output device** (▾): System default, **🔈 Laptop speakers** (listed even while a mic in the combo jack hides them),
  the jack, HDMI, USB / Bluetooth. Only the vibe music moves there; your pick is remembered (id + name) and falls back
  quietly to System default while the device is gone. **🔈 Make laptop speakers available** / `python3 -m khordegir audio
  speakers --on` (Linux) forces the hidden Speakers port and adds a "Laptop speakers" output (then, if still silent:
  auto-mute off → Pro Audio → a direct sink; `--next`, `--off` undoes all). Firefox can't choose outputs: the Studio
  server plays it into the sink instead. `python3 -m khordegir audio diagnose` for a bug report. Details:
  `docs/vibe-music-output.md`.

## The kit

`style: viral-v1` sets: `edit_style: cinematic`, `presenter: hidden`, 16:9, film grain, no burned captions,
progress chip. Components (core): `viral_podcast`, `montage`, `kinetic_text`, `hook_title`, `title_card`,
**`chapter_map`** (roadmap board: `overview` in the intro, `enter` at every chapter start — zoom out, tick
finished chapters, fly into the next card which becomes the title card — `complete` at the end with a `next`
ghost node), `big_number`, `number_morph`, `evidence_doc`, `evidence_split`, `group_chat`, `asch_lines`,
`zoom_to_detail` (circle/box + arrow callout), `bad_vs_good` (scribble + ✗ stamp → ✓), `checklist_reveal` /
`recap_stack`, `quote_highlight` (marker on spoken words), `end_screen`. Any beat: `cine_slam`, `cine_tease`
(+ `cine_tease_pos`), `cine_freeze` ("but wait" record-scratch freeze-frame), `cine_subscribe` (one reminder
chip), `cine_transition`, `cine_camera`, `shot` + `continues`, `sfx`. Extra (legacy-compatible) components are
listed in `catalog.json` with `"tier": "extra"`.

Timing is always the narration: every `*_at` / `word` field names a word of that beat's `say`; the engine
schedules it at that word (≈150 wpm clock), so text never has to be timed by hand.

## Version lock

`python3 -m khordegir catalog --style viral-v1 --check` (without `--style`: viral-v2) compares sha256 of the engine files and every component template with the
lock recorded at freeze time (`style.json → lock`). The test suite runs it. If you change the engine:
keep `viral-v1` files untouched and create `styles/viral-v2/` (then `catalog --freeze --style viral-v2`).
Bug fixes inside a frozen kit are allowed when they do not change a single frame of a valid deck; re-freeze and log
them here. **2026-12-08 · `chapter_map`**: a host that rendered slides straight from YAML (studio editor preview, OBS
stage) did not inject the deck's `_chapters`, so the board had zero chapters and `build` threw
"Cannot read properties of undefined (reading 'image')". The template now takes `chapters` → `_chapters` →
`Stage._deckChapters` → a list synthesized from `current`/`title`, never indexes past it, and the hosts now inject
`_chapters` (editor `buildStagePayload`, Node `liveHub`, `lib/project.js deckChapters`). Frames with chapters are
unchanged; lock re-frozen. Same day: the giant outline numeral on an `enter` card now shows `number` (the eyebrow's
number) instead of `current` — "FORCE 01" no longer sits on a giant "02" (only the chapter-opener cards change).
**2026-12-08 · `asch_lines` `plateau_label` / `plateau_at`** (documented in schema + catalog): the bars-mode plateau note is now a readable accent line (46 px, yellow) that can fade in on a narration word (`plateau_at`). The field was undocumented and unused by any frozen deck, so no existing frame changes; lock re-frozen. The golden deck `videos/english-convey-video1` is now narration v9 (83 beats, recurring AI-illustrated café cast `img/ill-*.jpg`); `golden/` re-snapshotted.
**2026-12-09 · `viral-v1` re-freeze for the viral-v2 work** (no frame of a valid v1 deck changes): `stage/cine.js`
gained the six v2 transitions (`flash blur ink push wipe punch`) and a v2 transition pool, both reachable only with
`cine_kit: v2` (set by `style: viral-v2`) or an explicit `cine_transition` — and `catalog.lint_style` rejects those six for a
`viral-v1` deck; `C.TRANSITIONS` is exported for tests. `stage/stage.html` (and the live/OBS stage hosts) now load
`stage/viral-kit.js`, which only registers helpers used by the v2 templates. `ENGINE_FILES` now also locks
`stage/viral-kit.js` and `themes/khordegir-dark.js`, so the v1 lock was re-frozen with those two entries added.
Verified: `catalog --check` OK for v1, golden deck `test_golden_full_reproduction` passes (steps, edit list, cues, frames).
The v1 master prompt moved to `MASTER-PROMPT-viral-v1.md` (`khordegir prompt --style viral-v1`).

Randomness: none at render time — camera moves, grain and transition choice are seeded per beat
(`<project>:<seed>:<beat>`), so the same yaml gives the same frames.

## Retention storytelling (script rules)

`style.json → storytelling` holds 12 rules (tension in 5 s, no hedging in the hook, "you" + felt moment by 20 s, a
truthful payoff promise, no spoilers, an open loop at every chapter end, a re-hook every 60–90 s, callbacks, tease the
last tip, hook payoff + comment question + next-episode loop at the end, exact directional stats, `(pause)` after the
twist). `khordegir prompt` writes them into MASTER-PROMPT.md / Creator Quest and asks Gemini for a ```retention map
(`retention-map.txt` after `khordegir new`). `khordegir lint` warns: hook > 40 s, no payoff promise in the first 10
beats, a chapter ending without an open loop / question, > 90 s without a re-hook device. Optional beat tag
`retention: <device>` helps the checks.

## Golden test

`tests/test_style_kit.py` rebuilds `videos/english-convey-video1` from its `video.yaml` and compares with
`golden/`: `steps.json` byte-exact, the edit list (transition + camera of beats 1–12) and the cue sheet exact,
and 8 settled frames as 64×36 greyscale thumbnails (mean abs diff ≤ 8/255). The browser part runs when headless
Chromium is available (`KHORDEGIR_SKIP_BROWSER=1` to skip).

## Style kit `viral-v2` (2026-12-09)

`style: viral-v2` (`khordegir/styles/viral-v2/`, version 2.0.0) is the default for new projects (`khordegir new`, `catalog`,
`prompt`). It keeps every v1 component and adds 19 templates (`chapter_overview chapter_title chapter_progress true_false
stat_counter timeline_track versus_split top_countdown question_hook map_pin define_term name_tag kinetic_words
annotate_text parallax_photo split_screen but_wait data_reveal quote_cinematic`), six transitions (`flash blur ink push
wipe punch`), a `pacing` block checked by `catalog.lint_pacing`, a `motion` block and a Persian-first `prompt` block.
`MASTER-PROMPT.md` + Creator Quest are now generated for viral-v2; `MASTER-PROMPT-viral-v1.md` keeps the v1 prompt.
Showcase deck: `examples/viral-v2-showcase/` (every v2 template, all six transitions; `lint` → 0 errors).

**2026-12-09 · `viral-v2` frozen** with `python3 -m khordegir catalog --style viral-v2 --freeze` (66 files: engine files +
every component template). Before freezing, two Persian aliases that shadowed older templates were renamed
(`chapter_overview`: `فهرست` → `فهرست_فصل‌ها`; `define_term`: `تعریف` → `تعریف_واژه`) and the catalogs, schemas and both master
prompts were regenerated (`catalog --style viral-v1|viral-v2`, `prompt`, `prompt --style viral-v1`).
`tests/test_viral_v2.py` checks the v2 lock, catalog/schema/prompt sync, the showcase lint and the pacing rules.
