# Historical Visual System — Implementation Roadmap

## Status — phased delivery (master implementation brief, 2026-12-26)

The owner's master brief defines **eight phases**, delivered one phase or numbered sub-phase per session on branch
`feat/historical-visual-system-spec-v1`, each tested, documented, committed, pushed and handed off
(`HANDOFF.md` in this folder). Its numbering is authoritative; the older "Phase 0–7" plan in §3 below is kept as
design input and is mapped in the last column.

**Standing rule (owner, 2026-12-29): merge first, then move on.** Every finished phase or sub-phase branch
(`feat/history-<n>`) is merged `--no-ff` into `feat/historical-visual-system-spec-v1` (PR #77) and pushed — after its
tests pass and its HANDOFF checkpoint is committed — *before* the next phase starts, so no development is ever left
stranded on a side branch. Each next phase branches from the updated PR #77 head. With the owner's approval, PR #77 (phases 1.1–5.1)
was merged into `master` as `cc7d7cf` (2026-12-29); polish/fix work since then branches off `origin/master`
(`fix/history-<topic>`) and is merged back into `master` once tested.

**Owner rule (2026-12-29): never wait for the owner's approval between phases.** When a phase or sub-phase is done
(tests green, HANDOFF checkpoint committed), always merge it `--no-ff` into `feat/historical-visual-system-spec-v1`
(PR #77), push, and immediately start the next phase from the updated head. Roadmap rows never say "for review; not
merged": a finished row says where it was merged.

**Owner rule (2026-12-29): master merges are automatic.** After each finished phase is merged into `feat/historical-visual-system-spec-v1` (PR #77) and pushed, merge that
branch `--no-ff` into `master` and push `master` too, automatically — after the full test suite passes on the merge
result (`KHORDEGIR_SKIP_BROWSER=1` for the general suite, plus the history tests with browser; the known pre-existing
failure `test_channel_yaml_defaults_and_rules_in_sync_with_principles` may be ignored — fixed on 2026-12-31 by
`fix/master-test-failures`: the whole suite is green on master now, so no failure is ignored any more). Then start the next phase.

**Owner rule (2026-12-29): never leave anything unpushed locally.** Commit and push the working branch after every
meaningful step (at minimum every commit is pushed right away); before any session ends nothing may be uncommitted or
unpushed.

**How the rules apply now that PR #77 is merged (2026-12-31).** PR #77 is closed (merged into `master` as `cc7d7cf`),
so "merge into PR #77" now means: merge the finished `feat/history-<n>` / `fix/history-<topic>` branch `--no-ff` into
`master` (after the full suite passes on the merge result), push `master`, and start the next phase off `origin/master`.

| Phase | Scope | Status | Older plan (§3) |
|---|---|---|---|
| 0 (spec) | Theme `mazda-living-atlas`, spec, contract draft, proposal schemas, examples | **Done** — PR #76, merged into master (ee6cc52) | Phase 0 (theme part) |
| **1.1** | Deterministic scene foundation: HSD contract versioning, asset registry (local, sha256-pinned, licensed), semantic validation in the real lint gate, theme registration check, fx.js-identical seeded RNG, fingerprint CLI, tests | **Done** — this checkpoint | — |
| **1.2** | Historical dates & uncertainty model (BCE/CE, approximate, ranges, calendars — no implicit conversion), date validation, timeline-consistency checks, source/claim coverage report | **Done** — merged into the feature branch (contract `hsd/1.1.0`) | Phase 2 (date parts) |
| **1.3** | Stage-side foundation: `stage/history-core.js` loaded by stage.html (contract constants, seeded RNG via `Stage.fx`, normalised-coordinate → stage transform, easing tokens), Python/JS parity tests, one real preview+export smoke render through `render.py` | **Done** — merged into the feature branch (engine `1.2.0`) | Phase 1 |
| **2.1** | Cartographic data model (points / lines / polygons / multipolygons, lon/lat or normalised, feature kinds, dates, certainty, sources, labels), projections (equirectangular, web_mercator, natural_earth) with explicit bounds and a deterministic lon/lat → normalised → viewport chain (Python + JS twins), ordered configurable layer stack styled from atlas tokens, collision-free deterministic labels, legend, Natural Earth 1:50m basemap in the registry; `history_map` map mode; example `history-map-layers` | **Done** — merged into the feature branch (contract `hsd/1.2.0`, engine `1.3.0`) | Phases 1, 3 |
| **2.2** | Map camera choreography (`start` + keyframes: `{x,y,zoom}` / `focus` / `fit` views timed by `at_s`, `cue` + `fallback_s` or `"on"` an event, holds between moves, follow-a-route segments) and route animation (`reveal_route` / `follow_route` events: arc-length draw-on, per-stretch certainty `segments` drawn dashed over an uncertainty band, ghost, trail, fixed direction chevrons, head; `waypoints` + route label revealed at pass times; legend row for uncertain stretches); labels checked along the whole camera path; Python ↔ JS twins; lint; example `history-route-campaign` | **Done** — merged into the feature branch (contract `hsd/1.4.0`, engine `1.5.0`) | Phase 3 |
| **2.3** | Territory states and transitions: scene `polities`; `empire` / `province` features as dated states (`polity`, `valid` range, `status` controlled / claimed, `boundary` defined / approximate / conjectural); `reveal_territory` / `transition_territory` events (`expansion, loss, fragmentation, merge, replace`; `crossfade` or structure-checked `morph`) with gain / loss / border highlights; claims hatched per polity (overlaps cross-hatch); one label per polity, a date chip, legend rows; validation + per-slide timing lint; JS twin `stage/history-territories.js` with node parity; example `history-territories` (Persia 553–525 BCE; partition after Ipsus 301 BCE) | **Done** — merged into the feature branch (contract `hsd/1.6.0`: `polities`, state + territory-event fields in `FIELD_SINCE`, territory actions from 1.6; engine `1.7.0`) | Phase 3 |
| **2.4** | Map integration and export: multi-beat map projects (`map_transition`: carry the base map across beats, clear the data layers; grain seeded per map frame — carry cuts pixel-identical; cross-slide carry lint incl. camera continuity at every export format), `history.formats` + vertical 9:16 layouts of cartouche / chip / phase card / legend / sides key with a layout lint, engagement-label placer, clip-timing lint, networks-in-image-mode lint error, pinned x264 threads; tests for multi-beat cuts, 9:16 plan parity, preview ↔ export parity (identical) and a performance budget on a stress scene; example `history-map-sequence` (4 sourced beats, 16:9 + 9:16) ; **9:16 framing close-out**: per-format cameras (`camera_formats`), camera `min_zoom: contain` (inset map on a paper mat), `fit` / `focus` with `inset: boxes`, framing lint (key sites shown at 16:9 in shot at 9:16; unit tokens not under fixed boxes / cut by the edge), per-format labels (`label_formats`) | **Done** — merged into the feature branch from `feat/history-2.4-export` (contract `hsd/1.11.0`: `map_transition`, `history.formats` (1.9), `camera_formats` (1.10), `label_formats` (1.11) in `FIELD_SINCE`; engine `1.12.0`; SCENE-DATA-CONTRACT §11.16–§11.18) | Phases 3, 7 |
| **3.1** | Military unit packs, symbols and formations: unit pack format v1 (registry kind `unit_pack`, sha256-pinned, procedural vector shapes painted from atlas tokens), two synthetic MIT packs (APP-6-inspired neutral; Classical Achaemenid/Greek silhouettes), formation presets with facing (`formations.py`), scene `sides` / `units` / `unit_pack` with an honest strength model (its own certainty, sources, basis), validation, JS twin `stage/history-units.js` with node parity, units drawn in `history_map` map mode in their own `units` layer; example `history-units-formations` (Gaugamela 331 BCE) | **Done** — merged into the feature branch (contract `hsd/1.5.0`: `sides`, `units`, `unit_pack` in `FIELD_SINCE`; engine `1.6.0`) | Phase 4 |
| **3.2** | Battle movements and phases: `move_unit` (path / `to` by arc length on the 2.2 route math, short-way facing turns, formation morph or cross-fade), `unit_state` (routed / withdrawing / destroyed, honest tags), `unit_strength` (strength + casualties over time, never exact when uncertain), `engage` (attack arrow + contact marker following moving units), named `phases` with a phase card; overlap / map-edge lint during movement; camera `focus` / `fit` on units and keyframes `"on"` a phase; unit tokens + phase card as label obstacles; `battle.py` ↔ `Stage.history.units.battle` parity; example `history-battle-phases` (Gaugamela, Arrian 3.13–15) | **Done** — merged into the feature branch after 2.3 (contract `hsd/1.7.0`: `phases` + battle event keys in `FIELD_SINCE`, actions in `ACTION_SINCE`; engine `1.8.0`) | Phase 4 |
| **4.1** | Timeline engine: one template `history_timeline` rendering `chronology` on a BCE/CE axis — parallel `lanes`, period bars + point events, adaptive ticks (never a year 0), uncertain ends drawn honestly (circa feather, decade/century band, open chevron, unknown "?" stub), certainty styling, deterministic stacking, playhead, camera over time, explicit reveals; `timeline_math.py` ↔ JS twin parity; validation; real example | **Done** — merged into the feature branch (contract `hsd/1.3.0`, engine `1.4.0`) | Phase 2 |
| **4.2** | Historical networks: trade and migration — scene `network` settings, `hubs` at sites (importance, kind), `links` between hubs (goods / migrating groups, direction, ordinal volume claim with its own certainty — never an invented number; via / curve geometry on the 2.2 arc-length code), `reveal_network` (listed / date order, stagger) and `highlight_path` events, deterministic flow marks, hub pulses, legend rows; JS twin `stage/history-network.js` with node parity; drawn in `history_map` map mode; example `history-trade-network` (Red Sea and caravan trade of the Roman Near East) | **Done** — merged into the feature branch after 2.3 and 3.2 (contract `hsd/1.8.0`: `network`, `hubs`, `links`, event `order` in `FIELD_SINCE`, event `path` shared with 3.2 at 1.7; engine `1.9.0`; SCENE-DATA-CONTRACT §11.15) | Phase 3 |
| **5.1** | Evidence / reconstruction provenance + on-screen labels: a scene's `evidence` records (what each still / document / object is — authentic, replica, restoration, reconstruction, illustrative, synthetic — its asset, sources, the date of the thing (not of the image), where it is held or what it is based on), an honest on-screen provenance label drawn by a new `history_evidence` template (never by the frozen `evidence_doc` / `parallax_photo`), lint that no reconstruction is presented as evidence | **Done** — branch `feat/history-5.1-evidence`, merged into the feature branch (86a4fd1): contract `hsd/1.12.0` (`evidence`, `evidence_view` in `FIELD_SINCE`), engine `1.13.0`, template `history_evidence`, SCENE-DATA-CONTRACT §11.19, example `history-evidence` | Phase 5 |
| **5.2** | Annotations on images and documents: points, boxes, underlines and callouts in image space on a `history_evidence` still, sourced, timed by events, collision-checked | **Done** — branch `feat/history-5.2-annotations`, merged `--no-ff` into `master` (2026-12-31; PR #77 was already merged, see HANDOFF "Phase 5.2 checkpoint"): contract `hsd/1.13.0` (`evidence_annotations`, actions `reveal_annotation` / `hide_annotation`), engine `1.14.0`, `khordegir/history/annotate.py` + JS twin in `history_evidence`, content-aware placement on per-asset content maps, SCENE-DATA-CONTRACT §11.20, example `history-annotations` | Phase 5 |
| **5.3** | Documentary scene transitions: map ↔ evidence ↔ timeline hand-overs (match cut on a place, push into a document, carry the paper), lint for continuity | Planned | Phase 5 |
| **5.4** | Living-scene template reuse: everyday-life beats from the existing layers / parallax / photo templates through additive `history_*` wrappers (no edits to viral-v1/v2-locked templates), with reconstruction labels | Planned | Phase 5 |
| **5.5** | Five demo projects mixing maps, timeline, evidence, reconstruction and living scenes, each sourced, linted and rendered twice | Planned | Phase 5 |
| 6 | AI scene authoring (structured data only, never images) | Planned | Phase 6 |
| 7 | Studio integration (editor panels, asset browser, validation feedback, preview/export) | Planned | Phase 6 |
| 8 | Production verification (all tests, determinism, preview/export parity, real video exports) | Planned | Phase 7 |

**Polish — render determinism (2026-12-29):** `history_map` re-inserts its whole map box every frame, so each frame is
rasterised from scratch and its PNG no longer depends on the frames drawn before it (map-layers frame 15 had three
variants); most history reference hashes changed once (trade-network stays `d949956d…`). HANDOFF.md "Polish: render
determinism".

**Round 2 closeout (2026-12-29)** — round two (2.2, 2.3, 3.1, 3.2, 4.1, 4.2) is merged and closed: example clips end
at their declared durations; the history-trade-network render flake is fixed (the per-frame `<svg>` is re-rasterised
by re-inserting its wrapper instead of a sub-pixel shift that made glyphs depend on earlier frames); `render.py`
drains ffmpeg's stderr while streaming; every history example renders the same bytes twice. Details, render hashes
and open items: HANDOFF.md "Round 2 closeout". **2.4** map integration & export is done (HANDOFF.md "Phase 2.4
checkpoint" and "Phase 2.4 portrait framing"). Next: **5** documentary visual system, split into 5.1–5.5 (rows
above). Constraint for every Phase 5 step: `evidence_doc`, `parallax_photo` and the other viral-v1/v2-locked
templates are not edited — new behaviour goes into new `history_*` code, or a lock is re-frozen additively (as 2.4
did for `stage/core.js`).

### Phase 5.2 acceptance (verified 2026-12-31 on the merge with master, branch `feat/history-5.2-annotations`)

- [x] Scene collection `evidence_annotations` (shape point / circle / box / polygon / underline / detail in image
      fractions, label, reading observation / interpretation, transcription / translation / credit strip, zoom,
      callout, certainty, sources) and events `reveal_annotation` / `hide_annotation`; contract `hsd/1.13.0`,
      engine `1.14.0`.
- [x] Drawn by `history_evidence` (no viral-v1/v2-locked file edited; `catalog --check` lock OK): marks, leaders,
      callout labels, detail insets (crop of the same image, zoom shrinks to fit), strips, all in the image group
      and under the provenance tag; interpretations dashed and labelled "interpretation" (+ uncertain / disputed).
- [x] Placement reuses the label placer's measuring, safe frame and collision rule; time-span aware; leaders never
      cross a text box; a callout with no free place is dropped with its mark (WARN).
- [x] Lint: geometry outside the image; annotation on an image without an evidence record; uncited claim (label,
      transcription, translation); a mark over the provenance tag; event targets / duplicates / order / slide end;
      strips together, marks under a strip, raster over-magnification, cut text (WARN).
- [x] Python ↔ JS plan and progress bit-identical (3 sizes, 4 variants, every shape); real stage draws the planned
      boxes at 16:9 and 9:16, nothing wraps; the 5.1 example renders the same bytes as before.
- [x] Example `history-annotations` lints clean and renders the same bytes twice per format (HANDOFF "Phase 5.2
      checkpoint", hashes there).
- [x] Content-aware callout placement: per-asset content maps (`data/content-maps.json`, `tools/build_content_maps.py
      --check`, pinned by sha256); on the image a callout / inset takes the quietest free place (ring slots, grid
      search, long-leader paper before busy content), Python ↔ JS `busy` and plans bit-identical; lint WARNs for a
      callout left over busy content and for a missing / stale map. The 9:16 arcade callout now sits on quiet floor.
- [x] Render checks: a frame's PNG is independent of the frames painted before it (history_evidence re-inserts its
      whole slide box every frame — an annotated frame used to depend on seek history); `render --format-type
      png-seq` = the stage at the same time, 16:9 and 9:16, tolerance 0 (`tests/test_history_annotations_render.py`).

### Polish: map overlay layout (2026-12-29, branch `fix/history-legend-layout`)
- [x] Legend + sides key placed collision-aware around cartouche / date chip / phase card (`layout.arrange_boxes`,
      twin `H.carto.arrangeBoxes`, bit-identical): key stacked below a top legend instead of off the top, beside it /
      free corner otherwise, always inside the safe frame; legend moves under top boxes, shrinks to two columns or
      changes corner only when needed; camera-independent (no jitter).
- [x] Map labels and engagement labels avoid the sides key.
- [x] Tests `tests/test_history_legend_layout.py` (plan math, twins, real stage across a zoom at 16:9 / 9:16);
      example 16:9 layouts unchanged (render hashes kept).

### Polish: render coverage (2026-12-29, branch `fix/history-render-coverage`)
- [x] Example `history-showcase` (generated by `tools/build_showcase_example.py`): territory morph + cross-fade + route
      + units (Alexander 334–333 BCE) and network + battle (Tyre 332 BCE) rendered in full through the real pipeline.
- [x] Fixed from the frames: morph highlight follows the moving outline; morph fill opacity eases; date-chip fades
      capped at 1.3 s; unit tokens are label obstacles only from their `place` event (Python ↔ JS twins, parity).
- [x] Merged with the legend/key layout and determinism rounds; showcase framing adjusted for the key obstacle
      (Macedon label) and the title cartouche (Rhodes hub). Tests `tests/test_history_render_coverage.py` (11).
- [x] Renders the same bytes on every run (HANDOFF "Render coverage", hashes there).
- [ ] Open: framing lint does not report a key site under a fixed box within the reference format (HANDOFF).

### Phase 5.1 acceptance (verified 2026-12-29, branch `feat/history-5.1-evidence`)

- [x] Scene collection `evidence` (kind, status, label, asset, date of the thing, holder / accession, basis, certainty,
      sources) and slide key `evidence_view`; contract `hsd/1.12.0`, engine `1.13.0`.
- [x] New template `history_evidence` (no viral-v1/v2-locked file or template edited: `evidence_doc`,
      `parallax_photo` untouched; `catalog --check` lock OK): image + provenance tag in one group (the tag fades with
      the image) + caption card; 16:9 and 9:16.
- [x] Lint: no image shown as more authentic than its registry record; reconstruction never a photograph; holder +
      sources for originals; accession only with a museum / archive record; basis + sources for reconstructions; tag
      hidden only on originals.
- [x] Python ↔ JS plan bit-identical (3 sizes, 9 variants incl. every status); real stage draws the planned boxes.
- [x] Example `history-evidence` lints clean and renders the same bytes twice per format (HANDOFF "Phase 5.1").
- [ ] Not yet: an authentic original from a verified-rights asset (needs a rights-cleared image; 5.5 demos).

### Phase 2.4 acceptance (verified 2026-12-29, branch `feat/history-2.4-export`)

- [x] Multi-beat map projects: `map_transition` carry / clear; carry cuts pixel-identical (raster max 0) at 16:9 and 9:16.
- [x] `history.formats`; 9:16 layouts of the fixed boxes; layout lint; clip-timing lint; engagement-label placer.
- [x] Per-format cameras (`camera_formats`), `min_zoom: contain` (inset + paper mat, map layers clipped), `inset: boxes`
      views; Python ↔ JS twins bit-identical; 16:9 plans identical with and without them.
- [x] Framing lint: key sites in shot at every format; unit tokens not under fixed boxes / cut by the edge.
- [x] Per-format labels (`label_formats`): 9:16 keeps Granicus and Siwa in `history-map-sequence` beat 2.
- [x] `history-map-sequence` renders the same bytes twice at 16:9 and 9:16; 16:9 hashes unchanged by the framing work;
      frames inspected: Egypt / Memphis, Sardis, Babylon, Susa, Persepolis in shot at 9:16, nothing under the legend /
      sides key.
- [ ] Open: beat 4's "Royal Road: 111 stations" link label at 9:16; `history-battle-phases` framing WARNs (HANDOFF).

### Phase 1.1 acceptance (verified 2026-12-27)

- [x] `khordegir/history/` package: `contract.py`, `determinism.py`, `registry.py`, `themes.py`, `validate.py`.
- [x] Contract `hsd/1.0.0`, registry format `1.0.0`, engine `1.1.0`, theme `mazda-living-atlas` `1.0.0`; version
      compatibility rule enforced (SCENE-DATA-CONTRACT §11).
- [x] Built-in asset registry `khordegir/assets/history/registry.json` with one synthetic hand-written SVG base map,
      sha256-pinned; registry rejects URLs, absolute/`..` paths, missing files, hash mismatches, unknown licences,
      rejected rights, mislabelled synthetic assets; never overrides or substitutes ids.
- [x] Semantic validation inside `lint.lint_video` (the gate `build`/`render` run and the Studio "Lint deck" tool):
      theme registration for every project, `history:` block, scene payloads of templates flagged `history_scene`.
- [x] `python3 -m khordegir history <project>` — validation + reproducibility fingerprint (`--expect` check).
- [x] Seeded RNG bit-identical to `stage/fx.js` (tested by running fx.js in node).
- [x] Fixture `examples/history-foundation` lints 0 errors / 0 warnings; 88 new tests pass; doc schema tool passes.
- [ ] Not in 1.1 (by design): dates/calendars (1.2), any Stage/JS rendering of historical data (1.3+).

### Phase 1.2 acceptance (verified 2026-12-27)

- [x] `khordegir/history/dates.py`: `HistDate` (year ≥ 1 + era BCE/CE, month/day when known, precision
      `day|month|year|circa|decade|century`, calendar `unspecified|julian|gregorian|proleptic_gregorian`), `DateRange`
      (ends: date, `open`, `unknown`), astronomical sort key (1 BCE = 0), parse/format of YAML strings, numbers,
      mappings and PyYAML dates; canonical text and data forms round-trip; no calendar conversion anywhere.
- [x] Contract `hsd/1.1.0` (additive minor; 1.0 projects unchanged): `chronology` collection (dated historical
      events, separate from animation `events`), scene `period` + `chronology_order`, optional `territories[].date`;
      a 1.0-declaring scene/project using a 1.1 field is an ERROR. `ENGINE_VERSION` unchanged (owned by 1.3).
- [x] `validate.py`: invalid dates / year 0 / negative years / end-before-start ranges = ERROR; chronology listed
      out of order when `chronology_order: chronological` = ERROR (WARN when circa dates or mixed calendars make it
      undecidable); date label vs machine date ("uncertain fact shown as exact") and dates outside the scene period
      = WARN; certainty ↔ sources: `high` backed only by editorial notes, `disputed` with a single source, a source
      whose `supports` list omits the claim = WARN; `sources[].year` must be a valid date.
- [x] `python3 -m khordegir history <project> [--json]` adds `source_coverage` (per-claim status, per-source
      citations, unused sources, `supports` ids nobody cites).
- [x] `schemas/historical-date.schema.json`; `tools/validate_examples.py` checks it against the Python data form.
- [x] `tests/test_history_dates.py` (166 tests) + `tests/test_history_foundation.py` (88) pass.
- [ ] Not in 1.2: rendering dates (Phase 4 timeline engine), non-Julian/Gregorian calendars (e.g. Solar Hijri,
      Islamic) — they need their own era vocabulary and are rejected today rather than misread.

### Phase 1.3 acceptance (verified 2026-12-27, branch `feat/history-1.3-stage`)

- [x] `stage/history-core.js` (`Stage.history`) loaded by `stage/stage.html` (export + editor preview iframe), `live_ui/stage.html`
      and `obs_stage/index.html`, after `fx.js` and the generated `stage/history-contract.js`.
- [x] Contract constants + built-in asset registry exported to JS by `python3 -m khordegir index`
      (`history/stage_export.py`); a test fails when the generated file is stale.
- [x] Easing tokens, normalised `map_viewbox` ↔ viewport transform, camera `{x, y, zoom}` (clamp, geometric zoom) and
      seeded keys implemented twice (`history/stage_math.py` / `history-core.js`) and compared in node: bit-identical for
      + − × ÷ paths, ≤ 1e-12 where libm (`cos`, `exp`, `log`) is involved; each token also equals its GSAP ease.
- [x] One template `history_map` (`"history_scene": true`): registry base map, place markers + labels from data, one
      deterministic camera move; camera move linted (`stage_math.camera_issues`).
- [x] `examples/history-stage-smoke` rendered by `python3 -m khordegir render`: 1920×1080, 30 fps, 150 frames, 5.000 s;
      two renders byte-identical (file sha256 and per-frame `framemd5`). Editor preview (real `server.js` → editor →
      stage iframe) loads it with no history errors and the same camera values.
- [x] Engine `1.2.0`; `viral-v1` / `viral-v2` locks re-frozen for the `stage.html` script tags only (frames of 8 locked
      templates byte-identical before/after).

### Phase 2.1 acceptance (verified 2026-12-27, branch `feat/history-2.1-map`)

- [x] Phase 2 split into 2.1 (data model, projections, static layers), 2.2 (camera choreography + route animation),
      2.3 (territory states + transitions), 2.4 (map integration tests + export).
- [x] Map feature data model in the contract (`features`, HSD **1.2.0**, additive; 1.0 / 1.1 data unchanged, 1.2 fields
      refused in data declaring an older minor): point / line / multiline / polygon / multipolygon, `space: lonlat |
      normalized`, 21 kinds (land … annotation), `date` + `certainty` (§11.6 rules), `source_refs`, `label`, `label_at`,
      `priority`, `style` (atlas tokens only). Validation errors: bad coordinates, unknown kind (did-you-mean), wrong
      geometry for a kind, unclosed / short polygon ring, lon/lat without a frame, historical kind without certainty,
      bad date, raw colours, unknown / duplicate layers, bad legend; `map` XOR `map_asset`.
- [x] Projections `equirectangular`, `web_mercator`, `natural_earth` with explicit bounds and explicit defaults;
      exact projected bounding box → normalised `map_viewbox` → viewport (Phase 1.3 camera); inverses; Python
      (`projection.py`) and JS (`history-carto.js`) twins — natural_earth bit-identical, libm projections ≤ 1e-12.
- [x] Ordered, independently configurable layer stack (17 layers, default order, explicit `layers:` with
      `visible` / `opacity`), styles from atlas tokens; terrain hatching, desert stipple, forest dots; territories
      clipped to the basemap's land; uncertain claims dashed; symbols for capital / city / port / fortress / battle /
      mountain; collision-free deterministic labels (font-metric widths, 8 / 3 slots, checked at 5 camera samples,
      dropped never overlapped, lint WARN); automatic legend. Whole map plan Python ↔ JS bit-identical (node).
- [x] Natural Earth 1:50m basemap `geo.ne50m.east_med` (public domain; 85 KB; sha256, licence, source URL at a
      pinned commit, input hashes; modern canals / reservoirs removed) + build tool; generated `stage/history-geodata.js`
      loaded on demand (no network at runtime).
- [x] `history_map` grown (no new template): image mode unchanged (smoke frames identical to Phase 1.3), map mode added.
- [x] Example `examples/history-map-layers` (Eastern Mediterranean & Near East, c. 600–450 BCE, illustrative; every
      historical feature has certainty + sources) lints 0/0; rendered twice through `python3 -m khordegir render`
      (ffprobe + per-frame framemd5 identical).
- [x] `tests/test_history_map.py` (projection math, layer order, validation errors, label determinism, Python ↔ JS
      parity, basemap registry, real Stage draw); engine **1.3.0**; `python3 -m khordegir index` regenerated.
- [ ] Not in 2.1: camera choreography / route draw-on (2.2), territory transitions (2.3), multi-beat / 9:16 map
      export checks (2.4); antimeridian-crossing frames; label placement along curved lines; non-Latin label metrics
      (measured with a fallback width).

### Phase 2.2 acceptance (verified 2026-12-27, branch `feat/history-2.2-camera-routes`)

- [x] Multi-step camera: `start` + keyframes (`{x,y,zoom}` / `focus` / `fit`), timed by `at_s`, `cue` + `fallback_s` or
      `"on"` an event, holds between moves; labels checked along the whole camera path; Python ↔ JS bit-identical plan.
- [x] Routes by arc length in projected map px, per-stretch certainty `segments` (uncertain = dashed over a band),
      ghost, trail, fixed chevrons, head; `waypoints` + route label at pass times; `follow_route` camera segments.
- [x] Legend row "Uncertain stretch of route" (Python + JS).
- [x] Lint: `route_issues` + per-slide checks (routes finish inside the slide, `follow_route` overlap); YAML `on:` → `true` hint.
- [x] Contract `hsd/1.4.0`, engine `1.5.0`, new fields in `FIELD_SINCE`, `history-contract.js` regenerated.
- [x] Example `history-route-campaign` (Alexander, Pella → Persepolis, 334–330 BCE) lints 0/0/0; two renders
      byte-identical (sha256 `a03519ec…50775`, 720 frames, 24.000 s, 1920×1080 30 fps); `history-map-layers` (`c18b47a4…`)
      and `history-stage-smoke` (`c6965d35…`) unchanged.
- [x] Tests: `test_history_motion.py` 25 (incl. node parity + real `stage.html` Playwright = Python); history suites 186 passed / 1 skipped.
- [ ] Not in 2.2: title box fades during a follow (sites under it lose labels; the example uses the legend title
      instead); diagonal label slots next to large capital/battle symbols; seek-vs-playback colour drift ≤ 9 levels.

### Phase 2.3 acceptance (verified 2026-12-28, branch `feat/history-2.3-territories`)

- [x] Dated territory states: `empire` / `province` features with `polity` + `valid` (a §11.6 range, open end allowed),
      one polity label per polity (2.1 placer), date chip under the cartouche.
- [x] Expansion / loss / fragmentation (+ merge, replace) as `transition_territory` change kinds that decide the
      highlight only (gained / lost area masks, new / former border flashes); crossfade by default, `morph` only
      between outlines of identical structure, drawn and legended as interpolated.
- [x] Competing claims: `status: claimed` hatched at the polity's own angle (overlapping claims cross-hatch), dash-dot
      outline; overlapping *controlled* states of two polities at the same time = lint WARN.
- [x] Uncertain boundaries: `defined` / `approximate` (feathered) / `conjectural` (hatched band + dashes), default
      from certainty; a crisp border on an uncertain state = WARN.
- [x] Validation in the lint gate (`territory_issues`, per-slide `timing_issues`), contract enums, export payload
      `HISTORY_CONTRACT.territories`, Python ↔ JS plan parity (node) and real `stage.html` = Python plan (Playwright).
- [x] Example `history-territories` (2 beats, 7 sources, 25/25 claims sourced; outlines schematic unions built by
      `tools/build_territory_example.py`, `--check` reproducible) lints 0 errors (2 accepted pacing WARNs, 1 INFO).
- [x] Tests: `test_history_territories.py` 57 on the branch (incl. node parity, Playwright, build-tool reproducibility);
      59 after the merge (+ hsd/1.5 refusal, + territories × animated route × units on the real stage).
- [x] Merged: contract `hsd/1.6.0` (fields in `FIELD_SINCE`, territory actions from 1.6), engine `1.7.0`.
- [ ] Not in 2.3: polygon clipping for highlights is an SVG mask (no computed geometry); the example uses crossfade
      only (morph is covered by tests, not rendered); example outlines are schematic (not traced from an atlas).
### Phase 4.2 acceptance (verified 2026-12-27, branch `feat/history-4.2-networks`)

- [x] Network data model in the contract (additive; dated `hsd/1.8.0` at the merge, engine `1.9.0`): scene key `network {kind, paths, pulse, flow}`,
      collections `hubs {id, site, importance, certainty, kind?, source_refs?, note?}` and `links {id, from, to, certainty,
      kind?, direction?, goods?, groups?, volume?, via? | curve?, date?, date_label?, label?, source_refs?, note?}`; volume =
      `{rank: major|moderate|minor|unknown, certainty, basis?, source_refs?, note?, label?}` — ordinal only, a figure only as
      sourced text; events `reveal_network` (`targets`, `stagger_s`, `order: listed|date`) and `highlight_path` (`path` | `targets`).
- [x] Link geometry through via points or a flattened quadratic curve, measured with the Phase 2.2 route arc-length code.
- [x] Deterministic rendering in `history_map` map mode (own `network` group in the per-frame `<svg>`): links growing
      from → to, rank widths, faint "volume not known", uncertain links banded + dashed, flow marks at fixed arc positions
      (two streams for `both`, none for `unknown`), hub rings + pulses, highlight underlay + dimming; legend rows.
- [x] Lint: `network.network_issues` (in `validate.map_issues`) + per-slide timing; route checks accept `targets` /
      `stagger_s` on network events.
- [x] Python ↔ JS twin (`stage/history-network.js`): whole plan, flow marks, emphasis, pulses bit-identical (node, 16:9 + 9:16).
- [x] Example `history-trade-network` lints 0 errors (accepted WARNs: opening pacing, two sea-name labels dropped); two renders
      byte-identical; existing renders unchanged (route, map-layers, units slide-02).
- [x] Tests: `tests/test_history_network.py` 50 (incl. node parity + real `stage.html`); 55 after the merge (+ hsd/1.8 dating, + shared `path` with 3.2,
      + network × units × animated route, network × changing territories × units, network × battle in the real `stage.html`).
- [x] Merged after 2.3 and 3.2: contract `hsd/1.8.0`, engine `1.9.0`, SCENE-DATA-CONTRACT §11.15 (written as §11.13 on the
      branch); the event key `path` (3.2 `move_unit` points, 4.2 `highlight_path` hub ids) stays dated 1.7.
- [ ] Not in 4.2: networks in image mode; a 9:16 layout check of the example (the plan is computed and parity-tested at 9:16,
      not rendered); curved labels along links; time-varying networks (links that close, e.g. after 227 CE) — would need
      link `until`/state changes; volumes as numbers (deliberately absent).

### Phase 3.2 acceptance (verified 2026-12-27, branch `feat/history-3.2-battle`)

- [x] `khordegir/history/battle.py` (plan, `unit_at`, `engage_at`, `phase_at`, `positions_at`, `phase_box`,
      `token_box`, `battle_issues`, `motion_issues`, `timing_issues`) and its twin `Stage.history.units.battle`
      (`stage/history-units.js`); node parity: plan bit-identical, readings ≤ 1e-12.
- [x] Unit moves along paths / to positions with eases, short-way facing, formation morph / cross-fade; at rest the
      Phase 3.1 blocks exactly; states, strength / casualty versions, engagements, phases drawn in `history_map`
      (DOM a pure function of t, checked by revisiting seeks in Playwright).
- [x] Honest certainty: state / engagement / phase / figure claims carry certainty + sources; uncertain shown on
      screen (`routed (disputed)`, dashed arrows, `ACCOUNTS DIFFER`, ranges); coverage report counts them.
- [x] Lint: event / phase errors, overlap + map-edge during movement, timing inside the slide.
- [x] Camera coordination with 2.2 (units in `focus` / `fit` at the keyframe's end; keyframes `"on"` phases).
- [x] 3.1 open items: unit tokens are label obstacles; the sides key moves beside a tall legend instead of off-frame.
- [x] Example `history-battle-phases` lints with only the generic pacing WARN; rendered twice byte-identically;
      units / route / map-layers renders unchanged (see HANDOFF).
- [x] Merged after 2.3: contract `hsd/1.7.0`, engine `1.8.0`; the shared event key `to` (territory transitions /
      `move_unit`) no longer trips the other phase's lint; battle × territories × route on the real stage tested.
- [ ] Not in 3.2: unit labels placed by the 2.1 placer (they stay under their symbol; map labels avoid them);
      tokens in motion are not label obstacles; follow-a-unit camera segments; per-block casualties.

### Phase 4.1 acceptance (verified 2026-12-27, branch `feat/history-4.1-timeline`)

- [x] One new template `history_timeline` (`"history_scene": true`) — no template per mode — rendering a scene's
      `chronology` through the real Stage (export and editor preview alike).
- [x] Parallel lanes `lanes: [{id, label, color (atlas token), kind}]` (≤ 6); every item names a declared lane; items
      without lanes go to one implicit lane.
- [x] Period bars for ranges, dots for single dates, proportional BCE/CE axis; ticks at round historical years with
      the step adapting to the zoom, the era boundary shown as `1 CE`, **never a year 0**.
- [x] Uncertainty drawn, never hidden: circa = feathered edge + "c.", decade/century = edge fading across the stated
      interval, open = chevron to the axis edge, unknown = dashed "?" stub; certainty `low` / `disputed` / `unknown` get
      their own fill and a note under the label; no fake exact point.
- [x] Overlapping and simultaneous items stack into rows by first fit at the widest view, sorted by (start, end, id):
      deterministic for any input order, no mark/label overlap at any zoom the camera reaches (labels clipped to the
      estimate the stacking reserved; core's text fit is opted out for the timeline layers).
- [x] `timeline.view` (camera over time: centre linear, span geometric), `timeline.playhead`, `events`
      `reveal` / `place` / `highlight` with explicit times; period highlight = band across all lanes.
- [x] `khordegir/history/timeline_math.py` ↔ `Stage.history.timeline` (in `templates/history_timeline/template.js`,
      constants from `HISTORY_CONTRACT.timeline`): date parsing, texts, ticks, geometry, layout bit-identical in node;
      camera/playhead ≤ 1e-12 relative (exp/log).
- [x] Validation in the lint gate: lane references, axis range covering every item, view/playhead inside the range,
      event actions/targets, every reveal / camera / playhead inside the slide duration, rows fitting the frame.
- [x] Contract: scene collection `lanes`, scene key `timeline` (no version bump in this sub-phase — see HANDOFF).
- [x] `examples/history-parallel-timeline` — Rome alongside Achaemenid, Parthian and Sasanian Iran, real dates with
      certainty and reference-work sources; lint 0/0/0; rendered twice through `khordegir render`, byte-identical.
- [ ] Not in 4.1: trade/migration networks (4.2, needs Phase 2), a structured timeline editor panel (Phase 7),
      non-proportional ("editorial") spacing, label wrapping.

## 0. Goal and current scope

Goal: make reusable historical maps, timelines, formations, trade networks, evidence scenes and everyday-life explainers available through Khordegir's normal theme/template workflow. AI should create new episodes by filling structured slide data; it should not write per-video rendering code.

PR #76 (merged) included the optional Mazda theme, generated theme-list entry, specification, scene-data contract, future schemas, fixtures and AI implementation brief. It does **not** implement new map/battle templates.

Not the goal: rebuild Khordegir, add a second project format, create an independent animation renderer, make twelve new template folders, copy another channel's signature art or simulate battles as a game.

## 1. Current repository baseline

Verified current foundations:
- Project source of truth: video.yaml.
- One shared browser Stage used by preview and export.
- Paused Stage timelines and deterministic seek(frameTime) rendering.
- Theme contract in themes/*.js, registered through Stage.defineTheme.
- Theme manifest themes/_list.js generated by python -m khordegir index.
- Template contract templates/<name>/schema.json + template.js.
- Relevant existing templates: map_pin, map_dots, map_choropleth, flight_route, globe_spin, timeline, cycle_diagram, flowchart, mind_map, pyramid_hierarchy, compare, docu_evidence, evidence_doc, passage_highlight, layers, parallax_photo, image_full, photo_beat.

Important distinctions:
- chapter_map is a chapter roadmap, not a geographic map.
- map_pin is a one-place map-card reveal.
- map_dots is a sequence of markers.
- map_choropleth renders region values using the map chart helper.
- flight_route is a stop-to-stop route visual.
- timeline is a simple chronological sequence, not a full parallel chronology system.

## 2. Hard architectural constraints

1. video.yaml remains the only project source of truth.
2. Extend existing templates before adding a template directory.
3. Never add one template folder for each era, country, vehicle, soldier type, colourway or animation mode.
4. The proposed consolidated history_map is the only likely new-template candidate. Add it only after a reuse audit demonstrates that extending existing map templates would be more complex / less maintainable.
5. Review the current template-folder count and the repository's approximately 30-folder red line before any new folder is approved.
6. No new template/effect work may undermine the working import → preview → edit → render loop.
7. Same Stage for preview and export; deterministic seek; seeded variation only.
8. No runtime network, map tiles, paid APIs, cloud rendering or external fonts.
9. Preserve 16:9 / 30fps renderer and 9:16 adaptation conventions; do not silently break SCAM safe zone.
10. Review third-party licences before adding dependencies. The repository's GSAP licensing note remains open; do not expand use without checking it.
11. Every new path has schema, fixture, automated test and rendered preview/golden frame.
12. No merge to master without owner approval, as required by PRINCIPLES.md.

## 3. Deliverables by phase

### Phase 0 — Baseline audit and theme smoke test

Work:
- Verify clean-environment import → preview → edit → save → render loop.
- Inventory current templates, count folders and identify existing map/timeline helpers.
- Verify mazda-living-atlas appears in the theme picker and can render existing templates.
- Verify adding the theme does not change existing projects or defaults.
- Regenerate themes/_list.js with python -m khordegir index and verify the checked-in manifest is identical.

Acceptance:
- New theme is selectable.
- Existing theme IDs, channel.yaml default, old project files and old exports remain unchanged.
- Sample video.yaml with theme: mazda-living-atlas builds.
- No new template folder is added.

### Phase 1 — Shared map/data primitives (no new template folder)

Work:
- Extract/implement only necessary shared helpers behind existing map templates: map asset loader, coordinate calibration/projection adapter, normalised viewBox transform, route path geometry, label layout, uncertainty style, legend and camera bounds.
- Preserve old map_pin, map_dots, map_choropleth and flight_route YAML.
- Add a map-asset manifest for local map files and period overlays.
- Add semantic lints for coordinate ranges and asset resolution.

Acceptance:
- Legacy map examples render pixel-identically or have approved golden updates.
- Three different historical map scenes are created from data only.
- Same map data + seed + Stage seek time yields the same frame.
- No runtime network calls.
- Calibration errors and missing maps block render with actionable messages.

### Phase 2 — Timeline and historical chronology

Work:
- Extend timeline through schema fields/modes; do not replace it.
- Support single lane, parallel lanes (2–4), date ranges, uncertain/disputed labels, calendar note and proportional vs editorial scale.
- Align visual events to narration using the current narration clock.
- Provide orientation, reveal, held state and optional comparison.

Acceptance:
- Existing timeline projects remain compatible.
- Fixtures cover one sequence, parallel regions/civilisations, overlapping reigns and uncertain periods.
- Linter warns when editorial spacing is presented as proportional.
- Date conversions are never implicit.

### Phase 3 — Consolidated historical map modes

Work:
- Only after Phase 1 proves shared map helpers, decide if one history_map template is justified.
- If justified, one schema + template.js supports controlled modes: establish, route, territory, network, campaign, battle.
- Reuse projection, layer, label, route, camera, source and legend primitives.
- AI emits ordinary video.yaml slide fields; no KSS runner or second project representation.

Acceptance:
- Every mode is driven by structured data.
- Existing map templates remain backward compatible.
- No mode requires episode-specific JS.
- User can edit labels, stops, lines, boundary states and timing in Studio fields/tables.
- At least three topics reuse exact template code with different YAML.

### Phase 4 — Soldier / formation pack

Work:
- Build an asset registry and period/culture-specific unit packs, not one-off AI soldier drawings.
- Start with one researched period pack and a synthetic development fixture.
- Add formation layout algorithms to shared map engine: line, column, block, wedge, shieldwall, skirmish, crescent, screen, camp, ship_line, siege_line.
- Add faction line/pattern labels, orientation, deployment and movement events.
- Use force-level glyphs at map scale; do not simulate individual combatants.
- Keep scenes calm and non-graphic.

Acceptance:
- All assets have provenance, licence, period and role metadata.
- Units reject unsupported view/pose/period combinations.
- Factions are distinguishable without colour alone.
- Strength labels support ranges and “estimates vary”.
- Two battle fixtures are generated without template-code changes.
- No unsupported exact troop positions or casualty counters.

### Phase 5 — Historical everyday-life explainers

Work:
- Reuse layers, parallax_photo, image_full, photo_beat, docu_evidence and evidence_doc for living scenes, buildings and artefacts first.
- Add asset packs for a small period/region only from rights-cleared artwork and sourced references.
- Consider a new living_scene or artifact_story template only if test projects show current templates cannot represent recurring data cleanly.
- Add reconstruction labels, source/rights notes and evidence references.

Acceptance:
- A complete small episode mixes authentic evidence, labelled reconstruction, maps, timeline and still scenes.
- No reconstruction is presented as archival evidence.
- Assets are local, versioned and reusable.
- A new episode can reuse the same asset pack without making scenes interchangeable.

### Phase 6 — AI scene planner and editor experience

Work:
- Give AI the authoring prompt, current template catalogue, video.yaml schema, local asset registry, research audit and narration.
- AI chooses an existing scene type first; suggests new mode only when justified; emits structured fields; runs lints; lists missing assets/research questions separately.
- Forms/tables expose places, routes, timeline lanes, factions, units, phases and sources.
- Provide preview with fixed-seed reroll and safe field editing.
- Keep code/template authoring out of ordinary episode creation.

Acceptance:
- AI-generated YAML validates for fixture set.
- Editor can edit core fields without manual YAML/JavaScript.
- Re-render after editing exactly matches browser preview.
- Missing facts/assets are surfaced instead of fabricated.

### Phase 7 — Quality, performance and release

Work:
- Add golden-frame tests at 0%, 25%, 50%, 75%, 100%.
- Test 1920x1080 and 1080x1920; verify SCAM layout and text safe zones.
- Check low-end CPU mode, memory, large map images, SVG complexity and render duration.
- Check theme manifest regeneration and clean installs.
- Update gallery, Studio docs, feature catalog and coding-agent prompt.
- Ship one small demo video project as fixture.

Acceptance:
- All tests pass; no visual drift between preview and export.
- Offline rebuild from committed video.yaml + local assets.
- Assets/fonts/licences listed.
- No new feature silently changes existing Mazda theme defaults.
- Remaining warnings are documented and accepted.

## 4. First end-to-end demonstration

Use a synthetic test route first, not a real historical battle:

1. Existing map asset with known calibration.
2. Three place markers.
3. One approximate corridor route.
4. One timeline scene with two lanes.
5. One trade-network diagram.
6. One layered illustration scene.
7. One artifact evidence card.

This tests authoring/rendering without unsupported historical claims. Then create a factual production demo from a well-sourced episode topic. Build a real battle scene only after period-specific unit assets and sources pass review.

## 5. Definition of done

- Theme is listed and selectable.
- Script-to-scene AI fills structured fields without generating source code.
- At least three episodes can use the same map template/helpers and visual profile.
- Same templates render with existing Mazda themes without regression.
- Every factual map, timeline event, boundary, unit and artifact traces to the research audit.
- Coordinate spaces and projection calibration are explicit.
- Every asset is local, licensed, versioned and period-appropriate.
- Same input and seed gives identical output.
- Stage preview = final render.
- Existing projects rebuild without AI or network access.
- Human owner review is required before merge/release.

## 6. Required PR contents for each implementation phase

- Change summary and compatibility notes.
- Updated template schema and renderer.
- Fixture project / video.yaml.
- Unit/schema/linter tests.
- Browser preview screenshot and rendered sample.
- Golden-frame update with explanation.
- Asset manifest and provenance/licence notes.
- Architecture note naming which current template was extended and why.
- Confirmation that project source of truth, deterministic seek, offline build and calm-edit constraints are preserved.
