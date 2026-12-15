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
