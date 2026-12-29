# Architecture

> Current engine below. **Target architecture for the MVP and Phase 2** is at the end of this file. Principles: PRINCIPLES.md.

```mermaid
flowchart LR
  subgraph Authoring
    Y[video.yaml<br/>slides: template + fields + say/layout/steps]
    S[script.txt with markers] -->|khordegir import| Y
    J[layer / chart JSON] -->|file: / spec:| Y
    E[editor/index.html<br/>(stub)] -.save.-> Y
  end
  subgraph Library
    T[templates/&lt;name&gt;/<br/>schema.json + template.js (+css, preview.png)]
    TH[themes/*.js<br/>colors, type, motion, fx]
    IDX[templates/_index.js<br/>auto-generated manifest]
    T --> IDX
  end
  subgraph Stage["stage/ (Chromium page, file://)"]
    C[core.js<br/>Stage.load / seek, API A.*]
    CH[charts.js<br/>bar, hbar, line, counter, compare]
    FX[fx.js<br/>seeded variants, grain, dust, leak, depth, cues]
    L[template-lib.js<br/>header, data parsers]
  end
  Y -->|project.py: normalise, resolve images, number slides, seed| P[payload JSON per slide]
  P -->|render.py: Playwright| C
  IDX --> C
  TH --> C
  C -->|seek i/30 → screenshot| F[frames]
  F -->|ffmpeg libx264 yuv420p CRF18| MP4[slide-NN.mp4]
  C --> PNG[slide-NN.png final frame]
  PNG --> PDF[slides.pdf]
  Y -->|outputs.py| OBS[steps_data.lua · steps.json · prompter.html · prompter.txt]
  C --> CUE[sound_cues.json/txt]
  MP4 & PNG & OBS -->|--copy-to| HS[HarkStudio folder → OBS Lua script plays slide-NN.mp4]
```

## Rendering model
* One HTML stage (`stage/stage.html`, 1920×1080, `dir=rtl`, Vazirmatn woff2) is used by **both** the renderer and the editor preview → preview == output.
* `Stage.load(slide)` builds DOM for the slide's template and fills two **paused** GSAP timelines:
  `Stage.tl` (entrances) and `Stage.amb` (ambient: Ken Burns, glow, dust, grain, leak).
* `Stage.seek(t)` sets both timelines to `t`. The renderer never plays in real time: frame *i* = `seek(i/30)` + screenshot → deterministic.
* Clip length = `max(slide.duration || theme.clip.min (6 s), entrances_end + theme.clip.hold (2.5 s))`. The last 2.5 s have no entrance motion; only image/background ambience continues and OBS freezes on the last frame.
* Randomness is seeded only (`fx.js`, mulberry32 on `"<video-folder>:<slide-no>:<seed>"`).

## Python package (`khordegir/`)
| file | role |
|---|---|
| `cli.py` / `__main__.py` | `build`, `render`, `import`, `new`, `gallery`, `index`, `templates`, `editor` |
| `project.py` | reads `video.yaml`, aliases, slide numbering, steps for OBS, image search paths → `file://` URIs, render layout (SCAM if any step is SCAM) |
| `render.py` | Playwright Chromium, `Stage.load`, per-frame seek+screenshot (JPEG q95 or PNG) → ffmpeg pipe |
| `index.py` | scans template folders (+ `KHORDEGIR_TEMPLATES` env), writes `templates/_index.js`, `themes/_list.js`, per-template hash for incremental builds |
| `outputs.py` | `steps_data.lua`, `steps.json`, `prompter.txt`, `prompter.html` (from `obs/prompter_template.html`), `slides.pdf` |
| `importer.py` | script-with-markers → video.yaml (JS twin: `editor/importer.js`) |
| `gallery.py` | renders each template's `example` → `templates/<n>/preview.png`, `gallery/gallery.png`, `gallery/GALLERY.md` |


## Target architecture (v2, 2026-11-25)

```mermaid
flowchart LR
  L[Desktop launcher<br/>khordegir-studio.desktop / .bat] --> SV
  subgraph Local["khordegir editor (127.0.0.1:8765)"]
    SV[server.py · stdlib ThreadingHTTPServer]
    API[/api: health · projects CRUD · images · import-script · build jobs + progress/]
    SV --> API
  end
  B[Browser: editor/index.html<br/>slide list · Persian forms from schema.json · canvas handles] -->|fetch JSON| API
  B -->|iframe, postMessage| ST[stage/stage.html · same as renderer]
  API -->|atomic write| Y[videos/&lt;name&gt;/video.yaml + img/]
  API -->|job thread| R[render.py → ffmpeg]
  API --> IM[importer.py · single parser]
  R --> OUT[out/: MP4 · PNG · PDF · prompter · steps_data.lua]
```

### Contracts
* **Field wrapper:** `A.field(key, el)` returns an outer `[data-field-wrap=key]` element. Overrides `slides[i].overrides.<key> = {x, y, scale}` (px on the 1920×1080 stage, scoped per layout `SLIDE|SCAM`) are applied to the wrapper only; `fx.js` animates the inner node.
* **Schema flags:** `schema.json` fields gain `editable: true` (canvas-movable text/image) vs data-only.
* **Theme tokens:** `themes/<id>.js` exports `{tokens: {bg, surface, text, muted, accent, danger, isDark}, type, motion, fx}`; `theme: random` resolves with the video seed.
* **Reroll:** `slides[i].seed` integer; the editor's «انیمیشن دیگر» increments it.
* **Build jobs:** `POST /api/projects/<n>/build` → `{job}`; `GET /api/jobs/<id>` → `{state, progress 0..1, outputs[]}`.
* **Safety:** server binds 127.0.0.1 only, rejects path traversal, writes YAML via temp file + `os.replace`, returns 400 on invalid YAML without touching the file.

## Cinematic edit layer (2026-12-07) — `stage/cine.js`
`edit_style: cinematic` (top-level in video.yaml, inherited by every slide) turns a deck into one continuous edit.
* **Ghost cut:** `Stage.load` calls `Stage.cine.capture()` before clearing `#stage` (a clone of the outgoing frame,
  canvases copied) and `hold()` re-attaches it, so the live stage never shows a blank/“switching” frame.
  `Stage.cine.apply()` (end of load) wraps every layer in `.cine-tx > .cine-world` and drives, from one seek hook:
  the transition (ghost vs. incoming), the camera (per-act personality + move), parallax/DOF, kinetic words, grain/
  vignette/letterbox. Pure function of `t` → deterministic renders.
* **Transition choice** `Stage.cine.pick(prev, cur, history)`: explicit `cine_transition` › chapter change → `burn`
  › `continues` → `match` › previous beat ends with “(pause)” → `cut` › shared headline word → `carry` › data beat →
  `glitch` (≤1 in 14) › photo→photo `match|whip|zoom` › else `whip|zoom|mask|leak` (never the last two used).
* **Timing:** words and template events use the narration clock (`Stage.sayClock(slide)`, ~150 wpm, “(pause)” =
  1.4 s). `khordegir reel` renders beats back-to-back on one page at narration length (`reel.reel_duration`) and
  writes the absolute cue sheet; `khordegir build` replays the previous beats (no frames) so every `slide-NN.mp4`
  opens with the real transition; the OBS live stage (`obs_stage/obs-stage.js`) skips the dim swap for cine decks.
* **Edit templates:** `number_morph`, `group_chat`, `evidence_doc`, `evidence_split`, `asch_lines` (root marked
  `data-cine-keep`: the layer does not strip or re-time them).
* **Lint:** `cine_transition` / `shot` validated; same composition (template + mode/phase) > 2 in a row warns
  unless the beat `continues` the previous shot.

## Style kit viral-v2 (2026-12-09) — `styles/viral-v2/`, `stage/viral-kit.js`
`style: viral-v2` (default for `khordegir new`, `catalog`, `prompt`) = every viral-v1 component + 19 "viral editor"
templates + 6 transitions + a pacing validator + an optional RAEA export. `viral-v1` stays frozen and renders unchanged.
* **Shared kit** `stage/viral-kit.js` (`Stage.VK`, loaded after `template-lib.js` by `stage/stage.html`,
  `live_ui/stage.html`, `obs_stage/index.html`): narration clock (`VK.clock`, ≈150 wpm, "(pause)" = 1.4 s, Persian
  punctuation/ZWNJ/ی‑ي/ک‑ك folded), RTL helpers (`VK.dirOf`, logical start/end), `VK.fit`, easing presets
  (snap, glide, pop, spring, slam, drift, silk) and font preloading so build-time measurement is identical every run.
  Contract: pure function of the seek time — one `Stage.onSeek` hook per template, no `Math.random`/`Date`/rAF.
* **Templates** (`templates/<name>/`, all build on VK): structure — `chapter_overview` (modes overview / active /
  complete), `chapter_title` (every chapter start), `chapter_progress` (2–4 s "you are here"); open loops & quizzes —
  `question_hook`, `true_false`, `but_wait` (freeze + glitch + slam, ≤ 3 per video), `top_countdown` (reveal mode keeps
  higher ranks as "???"); numbers & data — `stat_counter` (odometer), `data_reveal` (bar/line + callout),
  `timeline_track` (camera dolly), `versus_split`, `map_pin`; words — `kinetic_words`, `annotate_text` (circle /
  highlight / underline / strike / box / arrow on `at` words), `define_term`, `quote_cinematic`; photos —
  `parallax_photo` (2.5D far/subject/near planes), `split_screen` (2–4 panels), `name_tag` (lower third).
  Images inside `items[]` and the new `fg_image` / `map` fields are resolved by `project.py` / `render.py`.
* **Transitions** (`stage/cine.js`): v1 set `cut match whip zoom mask leak burn glitch carry dim` + v2 `flash` (white
  flash cut), `blur` (cross-blur), `ink` (seeded organic mask), `push` (slide push), `wipe` (edge-bar wipe), `punch`
  (zoom punch with a seeded jolt). The v2 ones are used only when a beat has `cine_kit: v2` (set by the style) or an
  explicit `cine_transition`; `catalog.lint_style` rejects them in a viral-v1 deck. `Stage.cine.TRANSITIONS` lists all.
* **Pacing** (`style.json → pacing`, checked by `catalog.lint_pacing`, same 150 wpm clock as `reel`): hook — beat 1 must
  change within ~3 s (WARN); a beat > 6.5 s with no internal event (`*_at`, `cine_slam`, list items, …) → INFO; a pattern
  interrupt (`interrupt_templates`, `cine_slam`, `cine_freeze`) every 20–40 s (WARN past 40 s); `but_wait` ≤ 3 (WARN);
  photo beats ≥ 35 % (INFO). Re-hook every 60–90 s and open-loop checks come from the retention lint, which now also
  understands Persian phrasing and `?`/`؟`.
* **Prompt** `catalog._master_prompt_v2` (styles with a `prompt` block) → `MASTER-PROMPT.md` + Creator Quest; the v1
  prompt is `MASTER-PROMPT-viral-v1.md`. Same output sections, so `khordegir new --from package.md` is unchanged.
* **Lock** `ENGINE_FILES` now includes `stage/viral-kit.js` and `themes/khordegir-dark.js`; both kits frozen
  (`catalog --check` / `--style viral-v1 --check`). Log: REPRODUCE.md.

## Optional RAEA backend (2026-12-09) — `khordegir/raea_export.py`
`python3 -m khordegir raea <project> [--from N --to M] [-o dir] [--render [--frame F]]` writes `out/raea/`:
`edit.tsx` (one self-contained React/TS composition: the beats as a `DATA` constant, one renderer per beat *kind* —
photo, words, number, chapter, list, quiz, quote, versus, card — and every studio transition as a pure function of the
frame), `beats.json` (same data), `public/{img,fonts}` and a README. Beat lengths = the reel's narration clock.
Nothing else imports it. Limits: RAEA is FSL-1.1-ALv2, so it is **not bundled** — `--render` only calls the user's own
`raea`; the export is a simplified port (the **Chromium stage stays the reference renderer**); it has **not been run
against real RAEA** (only a test stand-in, `tests/raea_mock/`: a minimal fake `raea` package bundled with esbuild and
rendered as static HTML in Chromium); Persian shaping/bidi in RAEA's text engine is **unverified**.

## Text auto-fit and tolerant images (2026-12-15)

**No text can leave the frame.** `Stage.load` (stage/core.js) ends with one shared pass, `Stage.fitText`, so the
editor preview, the live/prompter stage, OBS, stills, reels and the final render all get it — no template does its
own. At the settled frame (template entrances done, cinematic camera neutralised) every text block — the template's
`t-*` text element, a caption, a tease tag or a word slam — is checked against its own box and the safe area
(frame minus 16/10 px; inside the cine letterbox bars and pulled in by the cine camera's push/track/dutch move over
the whole beat, `Stage.cine.safeRect`). A block that does not fit is (1) shrunk with all its descendants (font size
and line height) down to 60 % (never below 16 px), (2) moved back inside the safe area (its positioned container,
via the `translate` property so GSAP transforms keep working), (3) allowed to wrap, (4) as a last resort cut at a
word with "…". Text that is hidden, parked off-frame, scrolled away inside a panel or inside a template's own zoom
(chapter_map fly-in) is left alone; `data-no-fit` opts an element out, `auto_fit: false` a beat.
`Stage.load` returns what it did as `fit: [{text, scale, wrapped, ellipsized, moved}]`.

`khordegir stills` writes it to `<project>/out/fit_report.json` (and its QA now measures glyphs, letterbox
included); `khordegir lint --fit` measures every slide without screenshots. Lint WARNs when auto-fit had to
shrink a text below 75 % or cut it, so a too-long field is fixed in video.yaml rather than silently shrunk.

**Any picture, any name.** `khordegir/imageref.py` (Python: project loading, stills, render, live, lint, images)
and `lib/imageResolve.js` (Node editor server: `/projects/<name>/img/*`, uploads, project validation) resolve an
image reference by exact path, then other letter case, then the same stem with any image extension (`photo.png`
finds `photo.jpg`). png/jpg/jpeg/webp/avif/gif/bmp/svg are used as they are; tiff/heic/heif/jfif/… are converted
once to `<stem>.jpg` (quality 88) beside the original. A reference that resolves to nothing is a lint ERROR.
Project pictures are tracked by git whatever their format (`.gitignore` re-includes `khordegir-studio/videos/**/img/**`
and `videos/*/thumbnail.*`; `out/` stays ignored), and `tools/import_deck_package.py` always writes JPEG.

## Creator Quest motivation layer (2026-12-09) — `creator_quest.py`, `youtube_stats.py`, `creator_api.py`
```mermaid
flowchart LR
  P[/quest page<br/>quest.src.html → quest.html/] -->|GET /creator/state · POST /creator/action| API[creator_api.py<br/>loopback-only routes]
  API --> E[creator_quest.py<br/>XP · weekly streak + freezes · quests · loot · achievements · recap]
  API --> Y[youtube_stats.py<br/>OAuth loopback+PKCE · Data API v3 · Analytics v2 · cache · CSV/manual]
  Y -->|snapshot| E
  E --> S[(.creator/quest-state.json)]
  Y --> T[(.creator/youtube-token.json · youtube-cache.json)]
  L[live.py] -.mounts /creator/*.-> API
```
The engine is pure (state dict + `Ctx(today, now, rng, snapshot)` → effects); the page only renders `view()` and
plays effects. Stats snapshots are normalised (`channel`, `videos[]`, `period.d7/d28`, `daily[]`) whatever the source
(YouTube, manual, CSV), so quests and achievements never care where numbers came from.
