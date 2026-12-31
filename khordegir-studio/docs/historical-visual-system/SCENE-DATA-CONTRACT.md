# Declarative Historical Scene Data Contract

## 1. Principle

AI describes historical scenes as structured data inside the existing video.yaml. Khordegir's current contract remains authoritative:

- a slide names a registered template;
- its schema.json declares editable/data fields;
- template.js renders through the shared Stage API;
- the project loader normalises and resolves local assets;
- the same Stage serves editor preview and deterministic export.

There is no second project file, hidden database, per-episode JavaScript or independent renderer.

The term Historical Scene Data (HSD) describes this schema-backed authoring convention. It is LaTeX-like in spirit—compact declarative source produces a designed result—but uses YAML because Khordegir already uses video.yaml.

## 2. Current versus future envelope

A currently registered route example:

    - id: demo-trade-route
      template: flight_route
      duration: 13
      say: "The journey connected a chain of markets across the region."
      seed: 17
      title: "An overland trading route"
      stops:
        - place: "City A"
          label: "City A"
        - place: "City B"
          label: "City B"
          at: "City B"
        - place: "City C"
          label: "City C"
          at: "City C"
      mode: ship
      unit: km
      show_distance: "false"

This is a synthetic fixture using the current flight_route fields. City names are placeholders.

Future consolidated map template proposal (not currently registered):

    - id: medieval-route
      template: history_map
      mode: route
      duration: 14
      say: "The route connected several trading cities across the region."
      seed: 17
      map_asset: map.central_asia.period_a
      period_label: "Researched period label"
      places:
        - {id: city_a, label: "City A", x: 0.18, y: 0.70, certainty: high}
        - {id: city_b, label: "City B", x: 0.49, y: 0.49, certainty: medium}
      routes:
        - id: main_route
          points: [[0.18, 0.70], [0.31, 0.61], [0.49, 0.49]]
          style: corridor
          certainty: medium
          source_refs: [src_route_01]
      events:
        - id: route_reveal
          action: draw
          target: main_route
          cue: "connected several trading cities"
          fallback_s: 2.0
          duration_s: 2.5
      source_refs: []
      asset_refs: [map.central_asia.period_a]

This target shape becomes valid only after the history_map template and its schema/renderer/fields are implemented and registered.

## 3. Shared field rules

| Field | Rule |
|---|---|
| id | Stable unique slug; never use visible label as unique key. |
| template | Must name a registered current or approved future template. |
| mode | Controlled enum in the template schema; no arbitrary mode strings. |
| duration | Positive seconds within project/export limits. |
| say | Narration used for cue matching. |
| theme | **Project-level** (`video.yaml → theme:`), never per slide: build/render pass the project theme to every slide, so a slide-level `theme:` is ignored by export (and lint warns it is an unknown field). Must name a registered theme (lint ERROR otherwise). mazda-living-atlas does not change old videos. |
| seed | Stable integer; all decorative variation must repeat from it. |
| x,y | Normalised map-viewBox values 0–1, origin top-left. |
| certainty | high, medium, low, disputed or unknown. |
| source_refs | Stable IDs into the slide's evidence records or project research audit. |
| asset_refs | Stable local asset IDs, never guessed filenames or remote runtime URLs. |

## 4. Animation cues are not historical events

The historical fact and its visual reveal are separate. A historical date belongs to the event/timeline data. An animation cue belongs to the scene and controls when an element appears.

Example visual cue:

    events:
      - id: reveal-route
        action: draw
        target: main_route
        cue: "the route connected the cities"
        fallback_s: 2.0
        duration_s: 2.5
        ease: slow_in_out

Allowed actions: reveal, draw, place, move, fill, shift, highlight, connect, compare, settle.

Allowed easing tokens: linear, soft_in_out, soft_out, slow_in_out, gentle_settle. These map to tested Stage/VK definitions; AI never emits arbitrary GSAP strings.

Cue policy:
- If cue is found in narration, align to it using the existing narration clock.
- Every cue has numeric fallback_s so missing speech alignment stays deterministic.
- Explicit timing can use at_s; normalised scene progress can use at between 0 and 1.
- Unresolved cues become a linter warning; do not silently guess a different phrase.

## 5. Map payload contract

The future history_map template uses one shared data model and a mode switch, not one template for every map effect.

Modes: establish, route, territory, network, campaign, battle.

Core fields:
- map_asset, period_label, projection and camera;
- places: stable ID, label, x, y, kind, priority, certainty and sources;
- routes: stable ID, points, style, direction, certainty and sources;
- territories: dated states, polygons or calibrated overlay references, certainty and sources;
- edges: graph links between declared place IDs, flow type, direction, certainty and sources;
- factions: ID, label, style token, line/pattern identity;
- units: faction ID, unit-pack ID, unit type, formation, anchor, facing, optional strength label/range, certainty and sources;
- phases: labelled tactical state with short visual actions and narration cues;
- legend, events, sources and assets.

Rules:
- all references resolve to declared IDs;
- every route/boundary/unit claim has a source or explicit uncertainty;
- map coordinate system and calibration come from the map manifest;
- map data is local and offline;
- labels have priority; low-priority labels may be hidden rather than shrunk;
- line style communicates certainty/type in addition to colour;
- no unverified modern-border overlay on an ancient or medieval map.

## 6. Battle / unit payload

A battle scene references a reusable unit pack, not a fresh per-episode character illustration.

Fields include faction, unit_pack, unit_type, formation, anchor [x,y], facing, optional strength label/range, certainty and sources. Phases contain named actions and paths.

Formation presets: line, column, block, wedge, shieldwall, skirmish, crescent, screen, camp, ship_line, siege_line.

Screen-space facing convention: 0° up, 90° right, 180° down, 270° left. A directional/asymmetric symbol needs approved view variants instead of arbitrary rotation.

This data describes an editorial explanation, not a combat simulation. A token represents a unit or group unless a documented scale says otherwise. Do not invent exact troop strengths or positions.

## 7. Timeline payload

Extend the existing timeline template rather than replace it.

Proposed modes:
- single;
- parallel (two to four lanes);
- ranges (uncertain start/end periods, overlapping reigns/phases).

Each event can include date_label, optional machine start/end, calendar, certainty and source_refs. No implicit calendar conversion.

Scale:
- proportional means visual spacing represents time;
- editorial means spacing is adjusted for readability and must be identified as non-proportional when necessary.

## 8. Asset and provenance contract

An asset is local, stable and versioned. Record:
- ID and asset kind;
- local file path;
- licence and rights verification status;
- source URL or collection record;
- creator/rights holder where known;
- period, region and culture;
- reconstruction/authentic/replica status;
- dimensions and file hash on ingest.

AI must not invent asset IDs or licence fields. Asset resolution checks that every ID exists and the local file is present. Unverified rights block production export; synthetic fixture assets may be used for development only.

## 9. Deterministic contract

- Every scene is a pure function of slide data + theme + asset registry + time + explicit seed.
- No runtime network requests, real-time clock, uncontrolled random numbers, CSS keyframe clocks or requestAnimationFrame.
- All animation uses the existing paused Stage timeline/seek API.
- Same input, toolchain and seed yields identical frames.
- Same Stage for browser preview and final render.
- Fonts, map files, images, symbols and overlays are local before rendering.

## 10. Validation requirements

Blocking errors:
- unknown field/mode/action;
- missing required data;
- duplicate or unresolved IDs;
- coordinate-space mismatch or out-of-range map point;
- missing local asset or invalid asset reference;
- movement to undeclared target;
- faction ID missing from a unit;
- invalid time/duration;
- no source or explicit uncertainty for factual map boundaries, troop figures, object attribution or historical claims.

Warnings:
- uncertain fact shown as exact;
- current national border used for an earlier period;
- too many labels / overlapping callouts;
- unit pack period/region mismatch;
- route drawn as exact road though evidence supports only a corridor;
- same template/composition repeated without narrative reason;
- no readable hold after scene reveal;
- rights metadata incomplete.

Schema validation proves structure only; it does not prove that the facts are true or assets are licensed.

## 11. Implemented contract — HSD 1.13.0 (Phases 1.1–1.3, 2.1–2.4, 3.1, 3.2, 4.1, 4.2, 5.1, 5.2)

Everything above is the design. This section states what the code enforces today. The single machine-readable
source is `khordegir/history/contract.py`; the JSON Schemas in `schemas/` mirror it for external tools.

### 11.1 Versions

| Version | Value | Where | Rule |
|---|---|---|---|
| HSD contract | `1.13.0` (1.1 = dates, Phase 1.2; 1.2 = map frame / features / layers / legend, Phase 2.1; 1.3 = timeline lanes + `timeline`, Phase 4.1; 1.4 = route animation events, `segments`, `waypoints`, Phase 2.2; 1.5 = `sides`, `units`, `unit_pack`, Phase 3.1; 1.6 = `polities`, territory-state fields `polity` / `valid` / `status` / `boundary`, territory events and their fields, Phase 2.3; 1.7 = battle `phases` + `move_unit` / `unit_state` / `unit_strength` / `engage` events and their fields, Phase 3.2; 1.8 = `network`, `hubs`, `links`, event `order`, actions `reveal_network` / `highlight_path` (the event key `path` is 1.7, shared with `move_unit`), Phase 4.2; 1.9 = slide key `map_transition` + project key `history.formats`, Phase 2.4; 1.10 = slide key `camera_formats`, Phase 2.4 9:16 framing; 1.11 = slide key `label_formats`, Phase 2.4 9:16 labels; 1.12 = scene collection `evidence` + slide key `evidence_view`, Phase 5.1; 1.13 = scene collection `evidence_annotations` + actions `reveal_annotation` / `hide_annotation`, Phase 5.2) | `video.yaml → history.contract` (`hsd/1.13.0`, `hsd/1.13` or `1.13`; `1.0`–`1.12` still accepted) | same MAJOR, MINOR not newer than the Studio's; anything else is a blocking lint error, never reinterpreted. A field added in a later minor (`contract.FIELD_SINCE`) is an ERROR in data that declares an older minor |
| Asset registry format | `1.0.0` | `registry.json → registry_version` | same rule |
| Engine | `1.14.0` (1.1.0 = Phase 1.1; 1.2.0 = Phase 1.3 Stage core; 1.3.0 = Phase 2.1 cartographic layers; 1.4.0 = Phase 4.1 timeline; 1.5.0 = Phase 2.2 camera choreography + route animation; 1.6.0 = Phase 3.1 units drawn in `history_map`; 1.7.0 = Phase 2.3 territory states + transitions; 1.8.0 = Phase 3.2 battle movements, states, engagements, phase card; 1.9.0 = Phase 4.2 networks drawn in `history_map`; 1.10.0 = Phase 2.4 vertical layouts, engagement-label placer, map transitions, pinned x264 threads; 1.11.0 = Phase 2.4 per-format cameras, camera `min_zoom` (inset map + paper mat), `inset: boxes` views, framing lint; 1.12.0 = Phase 2.4 per-format labels `label_formats`; 1.13.0 = Phase 5.1 template `history_evidence`; 1.14.0 = Phase 5.2 annotations drawn on `history_evidence` stills) | `contract.ENGINE_VERSION` | part of every fingerprint; bump on any behaviour change that can alter output |
| Theme | `mazda-living-atlas` `1.0.0` | `version:` in `Stage.defineTheme({...})` | bump on any token/type/motion change; the theme file's sha256 is part of the fingerprint |

### 11.2 Project block (`video.yaml`, schema `schemas/history-project.schema.json`)

    theme: mazda-living-atlas          # project level; must be a registered theme
    history:
      contract: hsd/1.0.0              # required
      asset_registry: builtin          # default; or a JSON path inside the project folder (merged, never overriding)
      assets: [map.synthetic.open_valley]   # asset ids the project pins; each must resolve
      sources:                         # source records scenes cite by id
        - {id: src.example, title: "…", type: scholarly_source, note: "what it supports", author: "…", year: 1999}

Unknown keys, an unknown source `type`, duplicate ids, an unresolved asset or an unreadable registry are blocking
errors. A project without `history:` is not affected (only the theme check applies to every project).

### 11.3 Asset registry (schema `schemas/asset-registry.schema.json`)

Built-in registry: `khordegir/assets/history/registry.json`. Required per asset: `id, name, kind, file, format,
sha256, license, creator, rights_status, attribution, reconstruction, period` (optional: `region, culture, category,
themes, source_url, license_url, historical_refs, dimensions, notes`).

- `file` is relative to the registry folder: no URL, no absolute path, no `..`; it must exist and match `sha256`.
- `rights_status`: `verified` (production), `synthetic` (own vector fixture, development), `pending` (WARN; development
  only, will block production export), `rejected` (ERROR).
- `reconstruction`: `authentic | replica | reconstruction | illustrative | synthetic` — a synthetic asset can never be
  labelled authentic.
- Licence `""/unknown/unspecified/none/all rights reserved` is an ERROR.
- Resolution is exact; an unknown id gets a "did you mean" hint and is never substituted.

### 11.4 Scene payload (validated now, rendered from Phase 2)

`validate_scene` checks the keys `id, contract, seed, period_label, period, chronology_order, coordinate_space,
map_asset, source_refs, asset_refs, map, layers, legend, timeline, unit_pack, network, places, routes, territories, edges, features, chronology,
lanes, sides, units, polities, phases, hubs, links, evidence, events`
with the rules of §3–§5 and §10 (dates: §11.6, maps: §11.9): slug ids unique per scene,
normalised `[0, 1]` coordinates, controlled enums, `certainty: high|medium` requires `source_refs` (or lower the
certainty), every reference resolves (sources, places, event targets, assets), every event has explicit timing
(`cue` + `fallback_s`, `at_s` or `at`; never both `at_s` and `at`), `0 < duration_s <= 30`, easing only from
`linear, soft_in_out, soft_out, slow_in_out, gentle_settle` (mapped to GSAP names in `contract.EASE_TOKENS`).

Lint runs it on every slide whose template `schema.json` declares `"history_scene": true` — today `history_map`
(Phase 1.3), which also gets its `camera` move checked (§11.8), and `history_timeline` (Phase 4.1), which
also gets its `timeline`, `lanes` and timing checked (§11.10). `sides`, `units` and `unit_pack` (Phase 3.1) are
checked by `units.unit_issues` (§11.12); `polities`, territory states and territory events (Phase 2.3) by
`territories.territory_issues` (§11.13); battle `phases` and the battle events (Phase 3.2) by
`battle.battle_issues` (§11.14); `network`, `hubs` and `links` (Phase 4.2) by `network.network_issues` (§11.15).

### 11.5 Determinism utilities

- `determinism.canonical_json` / `fingerprint`: sorted keys, no whitespace, NaN rejected → sha256.
- `determinism.rng_for(key)`: bit-identical to `Stage.fx.rngFor` (fx.js), tested against fx.js in node.
- Random keys come only from `seed_key(project, slide_no, seed, element_id)`.
- `python3 -m khordegir history <project> [--json] [--expect SHA]` prints contract/engine/theme/asset hashes and
  the project fingerprint (contract + engine + theme sha + asset shas + parsed video.yaml).

### 11.6 Historical dates and uncertainty (HSD 1.1, `khordegir/history/dates.py`, schema `schemas/historical-date.schema.json`)

A historical date is data, not a timestamp: year (≥ 1, never 0) + era, month/day only when known, the precision the
sources allow, and the calendar it is written in. **Calendars are never converted**: a Julian date keeps its Julian
numbers; a date without a calendar is `unspecified` (never assumed Gregorian).

| Written | Meaning | Canonical text |
|---|---|---|
| `480 BCE`, `480 BC`, `44 B.C.` | year, BCE | `480 BCE` |
| `1066`, `1066 CE`, `AD 1066`, `1066` (number) | year, CE (a bare year is CE) | `1066` |
| `c. 480 BCE`, `ca.`, `circa`, `~` | `circa`: approximate year, no invented width | `c. 480 BCE` |
| `480s BCE`, `1640s` | `decade` (489–480 BCE; 1640–1649) | `480s BCE` |
| `5th century BCE`, `11th century`, `{century: 5, era: BCE}` | `century` (500–401 BCE; 1001–1100) | `5th century BCE` |
| `331 BCE-10`, `331 BCE-10-01`, `1066-10-14`, unquoted YAML `1066-10-14` | `month` / `day` | `331 BCE-10-01` |
| `… [julian]` / `{calendar: julian}` | calendar `julian`, `gregorian` (only from 1582-10-15), `proleptic_gregorian`, `unspecified` | `1066-10-14 [julian]` |
| `480 BCE/479 BCE`, `{start, end}` | range; an end may be `open` (`..`) or `unknown` (`?`) | `c. 480 BCE/?` |
| `{year, era, month, day, precision, calendar}` | structured form (also the canonical data form, `dates.to_data`) | — |

Rejected (ERROR, never guessed): year `0` in any form, negative years (`-480` is ambiguous between BCE and
astronomical numbering), a range whose end is before its start, a day outside the month of its calendar (leap rule of
the written calendar; `unspecified` uses the Julian rule), a Gregorian date before 1582-10-15, `circa` with a month,
unknown calendars, unknown keys.

Ordering uses **astronomical year numbering** (1 BCE = 0, 480 BCE = −479) on the earliest bound, then finer precision,
then calendar — a deterministic total order (`dates.sort_key`). `dates.order_relation(a, b)` answers whether `a` may
be listed before `b`: `reversed` only when `a` certainly starts after `b` ends; `uncertain` when the compared endpoint is
`circa`, or when day/month dates in different calendars fall in the same year (no conversion, so undecidable).

Scene fields (1.1):
- `chronology: [{id, label, date, certainty, date_label?, lane?, source_refs?}]` — dated historical claims, separate
  from the animation `events` (§4); factual (certainty/source rule applies); event `target` may name one.
- `chronology_order: chronological | editorial` — `chronological` asserts the list is in time order and is checked
  (reversed = ERROR, undecidable = WARN); `editorial` or absent = not checked.
- `period` — the scene's machine date/range next to `period_label`; a dated item certainly outside it = WARN.
- `territories[].date` — machine date next to the required `date_label`.
- A `date_label` / `period_label` that itself reads as a date must say the same: exact label on an approximate date =
  WARN "uncertain fact shown as exact"; another date = WARN. Free text ("Late period") is not compared.

Certainty ↔ sources (in addition to "high/medium need `source_refs`", ERROR): `high` backed only by `editorial_note`
sources = WARN; `disputed` citing exactly one source = WARN (zero sources stays the explicit "uncertain, unsourced"
marker); a cited source whose `supports` list omits the claim id = WARN. `history.sources[].year` must parse as a date.

### 11.7 Source-coverage report

`python3 -m khordegir history <project> --json` → `source_coverage`: `claims` (every factual item of every
`history_scene` slide: `claim` = `<scene id>/<item id>`, slide, collection, certainty, canonical date, sorted
`source_refs`, `status` = `sourced | uncertain | unsupported | unresolved | invalid`), `sources` (per source: type,
title, `cited_by`, declared `supports`, `supports_uncited`), `summary` (counts, `unused_sources`, `covered` = every
claim is sourced or explicitly uncertain). Text mode prints one summary line. Sorted and deterministic; not part of
the fingerprint (it is derived from the same data).

### 11.8 Stage side (Phase 1.3, engine 1.2.0)

- `stage/history-contract.js` (generated by `python3 -m khordegir index` from `contract.py` + the built-in registry):
  `window.HISTORY_CONTRACT` = versions, easing tokens, atlas tokens, camera limits, registry assets (id, kind, format,
  file, sha256, dimensions, rights/reconstruction status). Never hand-edited; a test fails when it is stale.
- `stage/history-core.js` → `Stage.history` (loaded after `fx.js` by every Stage page):
  - `ease(token, p)` / `gsapEase(token)` — only contract tokens; unknown token throws (lint blocks it first).
  - `viewport(W, H, mapW, mapH, fit)` (`cover` default, `contain`), `clampCamera`, `mapMatrix`, `toViewport`,
    `fromViewport`, `cameraAt(t, move, vp)`. Camera = normalised centre `x, y` + `zoom` in [1, 8]; the view never
    leaves the map; zoom interpolates geometrically, centre linearly, both by the eased progress.
  - `seedKeyForSlide(slide, scope)` = `determinism.seed_key(project, slide_no, slide.seed, scope)` from project.py's
    `_seed` stamp; `rng(slide, scope)` draws only through `Stage.fx.rngFor`.
  - `asset(id)` — exact registry lookup → `{asset, url}` or `{error}`; `rejected` assets refused; never substituted;
    URLs resolve against the script, so `file://` export and the editor's HTTP preview load the same file.
- Python twin: `khordegir/history/stage_math.py`. Parity (tests/test_history_stage.py, node): bit-identical where only
  + − × ÷ are used (power eases, transform, clamp, keys, RNG); ≤ 1e-12 where libm is used (`sine.inOut`, geometric
  zoom). Template code has no clock, `Math.random`, network URL or font outside `khordegir/fonts`.
- `history_map` `camera:` (template field, not a scene-contract key): `{from: {x, y, zoom}, to: {x, y, zoom}, at_s,
  duration_s, ease}`; `0 <= at_s, duration_s <= 30`; `ease` a contract token.
- Project-local registries (`history.asset_registry: <path>`) are validated by lint but not yet exported to the
  Stage; `history_map` draws built-in registry assets only (Phase 2).

### 11.9 Maps — cartographic data model, projections and layers (HSD 1.2, engine 1.3.0, Phase 2.1)

`history_map` has two modes. **Image mode** (`map_asset`, Phase 1.3) is unchanged. **Map mode** (`map:`) draws
every layer from data. `map` and `map_asset` are mutually exclusive; `features`, `layers` and `legend` need `map`.
Python: `khordegir/history/{projection,cartography,labels,map_plan}.py`; Stage twin: `stage/history-carto.js`
(`Stage.history.carto`, included by `history-core.js`). Tables (kinds, layers, styles, label classes, font metrics)
are exported to the Stage in `history-contract.js` (`carto`), so they are written once.

**Frame and projection chain** — `map: {projection, bounds: [west, south, east, north], center_lon?,
standard_parallel?, basemap?, graticule_step?}`:

| Projection | Kind | Formula (λ = lon − center_lon, φ = lat, radians) | Parity Python ↔ JS |
|---|---|---|---|
| `equirectangular` | plate carrée | x = λ·cos φ₁ (φ₁ = `standard_parallel`), y = φ | ≤ 1e-12 (one `cos`) |
| `web_mercator` | conformal | x = λ, y = ln tan(π/4 + φ/2); \|lat\| ≤ 85.05112878 | ≤ 1e-12 (`log`, `tan`) |
| `natural_earth` | compromise (Natural Earth I, Šavrič et al. 2011) | polynomials in φ | bit-identical (+ − × ÷ only) |

Explicit defaults: `center_lon` = middle of the bounds, `standard_parallel` = middle latitude, `graticule_step` = 5°.
Bounds must have west < east (no antimeridian crossing) and south < north. lon/lat → projected → normalised
`map_viewbox` [0, 1]² over the **exact projected bounding box** of the bounds (origin top-left, north up) → map
pixels (`MAP_WIDTH` 1600 × 1600·height/width) → viewport through the Phase 1.3 camera (`stage_math`, cover fit). Inverses:
closed form, natural_earth by a fixed 12-step Newton iteration. Keep the bounds ≥ 1° inside a basemap's coverage:
on curved meridians (natural_earth) the projected box shows a little beyond the bounds' corners.

**Features** — `features: [{id, kind, geometry: {type, coordinates, space}, label?, label_at?, priority?, certainty?,
date?, date_label?, source_refs?, style?}]` (one id namespace with the other collections; event `target` may name one):

| Kind | Geometry | Layer | Historical claim (certainty required) | Label class |
|---|---|---|---|---|
| `land`, `water`, `lake` | point (label only) / polygon / multipolygon | land / water / lakes | no | area / water |
| `coastline` | line / multiline | coastline | no | water |
| `river` | point (label only) / line / multiline | rivers | no | water |
| `mountain` | point (symbol) / line / polygon | terrain (hatched) | no | area (point: point) |
| `forest`, `desert` | point (label only) / polygon | forest (dots) / desert (stipple) | no | area |
| `border_modern` | line | borders_modern | no | area |
| `border_historical` | line | borders_historical | **yes** | area |
| `empire`, `province` | polygon / multipolygon | territories (clipped to the basemap's land) | **yes** | territory / territory_minor |
| `city`, `capital`, `port`, `fortress`, `battle` | point (symbol) | symbols | **yes** | point / point_major / point_battle |
| `road`, `trade_route`, `military_route` | line / multiline | roads / routes | **yes** | route |
| `annotation` | point | labels | no | annotation |

- `geometry.type`: `point | line | multiline | polygon | multipolygon` (GeoJSON nesting). `space`: `lonlat`
  (default; needs the frame) or `normalized` ([0, 1]). lon ∈ [-180, 180], lat ∈ [-90, 90] (web_mercator ±85.05…).
  A polygon ring needs ≥ 4 positions and must be **closed** (first = last); a line ≥ 2.
- Historical kinds require `certainty`; `high | medium` require `source_refs`; low / disputed / unknown are drawn
  **dashed** (outlines, lines, hollow dashed symbols) with lighter fills, and the legend explains the dash.
  Physical kinds may carry certainty / sources but need not. `date` uses §11.6 (bad dates are ERRORs).
- `style: {color: <atlas token>, line: solid|dashed|dotted, width: 0.5–12 px}` — raw colours are refused (the
  theme's atlas tokens are the only palette). `priority: primary|secondary|minor` (default secondary).
- Places (`places`, normalised) are drawn in map mode as symbols too (`kind` city/settlement/landmark/region → city,
  port → port, fort/camp → fortress).
- ERROR: unknown kind (with a "did you mean"), wrong geometry for the kind, bad coordinates, unclosed ring, lon/lat
  without a frame, unknown fields. WARN: a lon/lat feature entirely outside the bounds.

**Layer stack** — fixed vocabulary and default order (bottom → top): `water, land, terrain, desert, forest, lakes,
rivers, coastline, graticule, territories, borders_modern, borders_historical, roads, routes, symbols, labels, legend`.
`layers:` replaces it with an explicit ordered list of ids or `{id, visible, opacity}` — only listed layers are drawn,
in that order (unknown / duplicate id = ERROR; `land` before `water` or anything after `labels` = WARN). Strokes and
dashes are in screen pixels (constant while the camera zooms); fills, hatching and stipple are in map space. Styles:
`cartography.LAYER_STYLES` / `KIND_STYLES` (atlas tokens only; a theme without them gets the §11.1 contract defaults).

**Basemap** — `map.basemap`: a registry asset of kind `map_base` and format `geojson` whose features carry
`properties.kind` in `land | coastline | river | lake`. Built-in: `geo.ne50m.east_med` — Natural Earth 1:50m
(public domain, pinned commit and input hashes in the registry / file), clipped to lon 16–56°E, lat 20–46°N,
simplified (Douglas–Peucker 0.02°, 3 decimals, 85 KB) by `tools/build_naturalearth_geodata.py`; modern canals and
reservoirs removed. **Modern geography**: ancient shorelines differed; a scene must say so (the example does). The
Stage reads the generated `stage/history-geodata.js` (on demand, by `<script>`, never the network); it refuses a
basemap whose sha256 differs from the registry. Unlabelled: names are added as features.

**Labels** — every feature/place with `label` whose layer and the `labels` layer are visible. Width = Σ advance
widths of the bundled Inter 400/600 (`history/data/label-metrics.json`, from the font files by
`tools/build_label_metrics.py`; unknown characters use the mean a–z advance) + letter-spacing + padding. Requests
sorted by (priority rank + class rank, id); a point label tries E, W, NE, SE, NW, SW, N, S around its symbol, an
area/water/route/annotation label its centre, then above / below. A slot is accepted only if, at **each of 5 camera
samples** along the move, it lies inside the 24 px safe frame and overlaps no placed label, symbol, title cartouche or
legend; otherwise the label is **dropped**, never overlapped (lint WARNs with the ids, at 16:9). Offsets stay
constant in screen pixels while the camera moves. Anchors: `label_at`; a point; the middle vertex of the longest line
part; the bounding-box centre of the largest polygon part.

**Legend** — `legend: {show (default true), title (default "Legend"), position: bottom_right | bottom_left |
top_right | top_left}`; rows in stack order for each visible layer / symbol kind present, plus "Dashed: uncertain /
disputed" when a historical feature is uncertain. Its box is computed from the same font metrics (labels avoid it).

**Parity and determinism** — `map_plan.plan(slide, W, H)` and `Stage.history.carto.plan` return the same frame,
stack, camera samples, symbol positions, label placement and legend box; for natural_earth the whole plan is
bit-identical (tests/test_history_map.py, node). The template draws one SVG (each layer a `<g>` in stack order, map
layers under one camera matrix), no DOM measuring, no clock, no `Math.random` (paper grain via `Stage.history.rng`).
Phase 2.2 adds camera choreography and route animation (§11.11); Phase 2.3 territory states and transitions (§11.13); Phase 2.4 map export tests.

### 11.10 Timeline (HSD 1.3, engine 1.4.0, Phase 4.1, template `history_timeline`, `khordegir/history/timeline_math.py`)

New scene fields (added to `contract.py` **without** a contract-version bump in this sub-phase; the next minor that
ships them should also list them in `contract.FIELD_SINCE` — see HANDOFF):
- `lanes: [{id, label, color?, kind?}]` — scene collection (not a claim; shares the scene's id namespace).
  `color` is an atlas token from `contract.LANE_COLORS` (never a raw colour); `kind` ∈ `contract.LANE_KINDS`
  (`civilization, empire, state, dynasty, ruler, war, politics, economy, culture, religion, other`). When `lanes` is
  declared, a `chronology[].lane` naming an undeclared lane is an ERROR (scene validation); without `lanes` the lane
  stays a free slug as in HSD 1.1.
- `timeline: {range, view?, playhead?}` — scene key:
  - `range: {start, end}` (dates, §11.6) — the stated axis; **required** for `history_timeline`; ≥ 10 years.
  - `view: {from: {start, end}, to: {start, end}, at_s, duration_s, ease}` — the camera over time; both windows
    inside `range`, each ≥ 10 years; centre interpolates linearly, span geometrically, by the eased progress.
  - `playhead: {from: <date>, to: <date>, at_s, duration_s, ease (default linear)}` — a year cursor + chip.
- `events` on a timeline: `reveal` without target = axis + lanes; `reveal` / `place` with a lane or chronology
  target = that lane / item; `highlight` with a chronology target = a band across all lanes over the item's span.
  An item without its own event appears with its lane; a lane without one with the axis; no axis event = visible at 0.

Time coordinate (internal, never shown): astronomical year `ay` covers `[ay, ay+1)` (1 BCE = `[0, 1)`, 1 CE = `[1, 2)`);
a month covers `ay + (m−1)/12 … ay + m/12`; a day `1/372` of a year inside its month (a calendar-free subdivision —
dates are never converted); decade / century cover their stated bounds.

Drawing rules (what the Stage draws is what the data says):

| Data | Drawn as |
|---|---|
| range end `day` / `month` / `year` | crisp edge at the bound |
| range end `circa` | feathered edge `feather_px` wide centred on the year + "c." in the date line (no invented width in years) |
| range end `decade` / `century` | edge fading across the whole stated interval |
| range end `open` (`..`) | bar runs to the axis-range edge and ends in a chevron |
| range end `unknown` (`?`) | bar stops at the last known value; dashed stub `unknown_px` long + "?" |
| single date exact / circa / decade–century | solid dot / dashed ring / soft band over the interval |
| certainty `high` / `medium` | solid fill |
| certainty `low` / `disputed` / `unknown` | lighter fill / hatched fill / dashed outline; date line ends "· uncertain" / "· disputed" / "· unknown" |

Axis: ticks at round historical years `k·step BCE` and `k·step CE` (k ≥ 1 — never a year 0), plus the era boundary
`1 CE` when no tick is within `0.6·step`; `step` is the smallest of `1, 2, 5, 10, 20, 25, 50, 100, …` whose spacing is
≥ `min_tick_px`; ticks are recomputed from the view every frame. Labels read `600 BCE`, `1 CE`, `200 CE`.

Layout: plot from `margin_x + gutter` to `W − margin_x`, `top` to `H − bottom` (px at a 1080-px short side, scaled by
`min(W, H)/1080`); lanes stacked top to bottom. In each lane items take rows by first fit on their drawn extent (mark +
uncertainty decoration + label-width estimate `char_em × font × code points`) at the widest view of the scene, sorted
by (start, end, id) with a `gap_px` gap — deterministic and collision-free at every zoom the camera reaches. Labels are
clipped to that estimate; a range whose start scrolled off the left edge keeps its label pinned at the edge but never
past its own bar end (`label_x`). Rows that do not fit the frame are a lint ERROR.

Lint (`timeline_math.timeline_issues`, run by `slide_scene_issues` for `history_timeline` slides; ERROR unless noted):
missing/invalid `timeline.range`; an item whose stated span lies outside the range (open/unknown ends exempt);
lanes declared but an item without `lane`; > 6 lanes or > 40 items; view windows outside the range or < 10 years;
playhead dates outside the range; `at_s`/`duration_s` outside [0, 30] or a non-contract easing token; any event, view
or playhead ending after the slide's `duration` (INFO when the slide has no explicit duration); event actions other
than `reveal`/`place`/`highlight`, unknown targets, `highlight` without a chronology target; stacked rows taller than
the frame.

Stage side: `Stage.history.timeline` is defined at the top of `templates/history_timeline/template.js` (so no locked
Stage file changes); its constants (`layout`, `tick_steps`, `min_span_years`, `certainty_note`, `months`,
`event_actions`, `lane_colors`) come from `HISTORY_CONTRACT.timeline`, generated by `python3 -m khordegir index`.
It carries a twin of the `dates.py` parser. Parity (`tests/test_history_timeline.py`, node): date parsing (incl. the
same rejections), display texts, geometry, ticks, frame and the whole layout are bit-identical; view and playhead
≤ 1e-12 relative (exp/log). `Stage._historyTimeline` exposes `{view, playhead, ticks}` per seek for tests/preview.

### 11.11 Camera choreography and route animation (HSD 1.4, engine 1.5.0, Phase 2.2, `history_map` map mode)

Code: `khordegir/history/choreo.py` (camera), `khordegir/history/routes.py` (routes), joined in `map_plan.plan`;
Stage twins `Stage.history.carto.choreo` / `.routes` (`stage/history-carto.js`); drawing in
`templates/history_map/template.js`. Everything is a pure function of the seek time; no clock, no randomness.

**Camera choreography** (slide `camera:`; the Phase 1.3 single move `{from, to, at_s, duration_s, ease}` is unchanged
and still accepted):

```yaml
camera:
  start: {fit: [route.alexander], padding: 90}          # or {focus: <id>, zoom?} or {x, y, zoom}
  keyframes:
    - {id: kf.babylon, to: {focus: site.babylon, zoom: 3}, at_s: 1.0, duration_s: 2.0, ease: slow_in_out}
    - {id: kf.pan, to: {x: 0.6}, "on": ev.reveal, on_edge: end, delay_s: 0.4, duration_s: 0.8}
    - {id: kf.out, to: {fit: [a, b], padding: 120}, cue: "the empire", fallback_s: 4.2, duration_s: 1.2}
```

- Views: `{x, y, zoom}` (missing keys keep the previous view), `{focus: id, zoom?}` (centre of the item's bbox),
  `{fit: [ids], padding? (px, default 96, ≤ 400), zoom?}` (bbox of all their points). Zoom is clamped to [1, 8] and
  the view to the map (no blank paper).
- Timing (exactly one): `at_s`; `cue` + `fallback_s` (deterministic without speech alignment); `"on": <event id>`
  with `on_edge: start | end` and `delay_s`. **Quote `"on"` in YAML** — YAML 1.1 reads a bare `on:` as `true`
  (lint says so). Between keyframes the camera holds; centre moves linearly and zoom geometrically under the ease.
- Lint (ERROR unless noted): unknown keys, missing `to`, no / several timings, unknown `on` event or view ids,
  `duration_s` ∉ (0, 30], non-contract ease, **overlapping segments** (keyframes and follow segments), segments past
  the slide's `duration` (INFO when none), WARN for a zoom faster than 1.5 doublings/s or a pan faster than 1.5
  viewport widths/s.
- Labels are placed once for the whole track: samples at every keyframe (rest) and at eased progress 0.25/0.5/0.75 of
  each move, 9 along each follow. A label must overlap nothing wherever it is visible, and lie inside the safe frame
  where the camera rests; otherwise it is dropped (lint WARN). Fixed screen boxes (title cartouche, legend) count, so
  a long follow that carries sites under the cartouche drops their labels — the route example therefore has no
  cartouche and puts the period in the legend title.

**Route animation** — a `road` / `trade_route` / `military_route` line or multiline animated by events:

```yaml
features:
  - id: route.alexander
    kind: military_route
    certainty: medium
    source_refs: [src.arrian, src.britannica]
    geometry: {type: line, coordinates: [[22.52, 40.76], ...]}
    segments:                         # per-stretch certainty over vertex spans [from, to) of the flattened line
      - {from: 17, to: 18, certainty: disputed, source_refs: [src.arrian], note: "two ancient accounts"}
    waypoints: [site.pella, battle.granicus, ...]   # places / point features revealed when the head passes them
events:
  - {id: ev.march, action: reveal_route, target: route.alexander, at_s: 1.6, duration_s: 18, ease: soft_in_out,
     route_style: {head: true, chevrons: true, ghost: true, trail_px: 140}}
  - {id: ev.more, action: reveal_route, targets: [route.a, route.b], stagger_s: 0.8, at_s: 8, duration_s: 3}
  - {id: ev.follow, action: follow_route, target: route.alexander, at_s: 1.6, duration_s: 18, zoom: 1.6,
     offset: [0.1, 0.2], smooth: 0.04, blend_s: 1.4}
```

- Progress p(t) = ease((t − at) / duration); the head is at arc length p × total, measured in projected map pixels
  (straight between projected vertices; a multiline's parts are walked in order, the jump between parts is not drawn).
- Drawing per certainty run: the line drawn up to the head (kind style; uncertain runs dashed `[3, 6]`) over a soft
  `atlasUncertain` band 16 px wide at 0.30 opacity for uncertain runs (low / disputed / unknown); optional ghost (the
  whole route faint and dotted once the reveal starts); a highlight trail over the last `trail_px` map px (≤ 600); direction
  chevrons every 110 map px at fixed arc positions (they never slide), fading in over 30 px of arc after the head
  passes; the head (ring + dot). Head and trail fade out 0.6 s after the route is complete. Stroke widths and dashes are
  screen pixels at every zoom. Animated routes are drawn only by this path; static routes keep the Phase 2.1 drawing.
- Reproducible frames (engine 1.5.0): route runs, bands, trail and ghost are one `<line>` per projected segment (only
  the segment under the head moves), chevrons are `<line>`s, fades use `stroke-opacity` (never group opacity), and every
  hidden mark is reset each frame, so the DOM is a pure function of t. The dynamic layers (from the first animated route
  layer up) are drawn in a second `<svg>` on its own compositing layer with a sub-pixel per-time shift, so it is
  re-rasterised whole each frame. Sequential exports are byte-identical; a seek straight to a frame can differ from
  frame-by-frame playback by a few colour levels (≤ 9) near the route — fine for exports, visible only when scrubbing.
- Waypoints and the route label appear (0.5 s) at their **pass time** — when the head first reaches the route point
  nearest to them (fixed 40-step bisection of the ease); an explicit `place` event still wins.
- `follow_route` adds a camera segment: centre = the head (smoothed: mean of 9 points within ± `smooth` × length,
  default 0.03, ≤ 0.25), shifted so the head sits at `offset` (viewport fractions from the centre, |·| ≤ 0.45), at
  `zoom` (default: the zoom it starts from); the first `blend_s` seconds (default 0.8, cut to the event) ease in from
  the previous view. A route that is only followed is revealed by its follow event.
- Legend: a visible layer with an animated route that has an uncertain run gets a row **"Uncertain stretch of route"**
  (band + dashed line) after the route rows; the route kind row keys the certain (solid) style.

Validation (`routes.route_issues`, from `validate.map_issues`; ERROR unless noted): the two actions need contract
≥ 1.4; `target` xor `targets` (`follow_route`: one `target`); targets must be route-kind lines; a route revealed twice;
a route followed twice (WARN); `stagger_s` ∈ [0, 30] (WARN without `targets`); `route_style` only on `reveal_route`,
keys `head | chevrons | ghost` (booleans) and `trail_px` ∈ [0, 600]; `zoom` ∈ [1, 8], `offset`, `smooth`, `blend_s`
only on `follow_route` (WARN when `blend_s` > `duration_s`); `segments` / `waypoints` only on route lines (WARN when
the route is not animated); segment keys `from, to, certainty, source_refs, note`, `0 ≤ from < to ≤ last vertex`,
valid certainty, no overlapping spans, declared sources, `high`/`medium` need sources on the stretch or its route,
uncertain stretches without `note` WARN, a `disputed` stretch with one source and no `note` WARN; waypoints must be
declared places / point features, listed once, WARN when > 30 map px from the line. Per slide: a route still drawing
after the slide's `duration` is an ERROR, and follow segments join the choreography lint (also when the slide uses a
single move, which is then checked for overlap with the follow).

Contract 1.4 fields (`contract.FIELD_SINCE`): events `targets`, `stagger_s`, `route_style`, `zoom`, `offset`,
`smooth`, `blend_s`; features `segments`, `waypoints`. Parity (`tests/test_history_motion.py`, node): plan, views,
samples, arc lengths, runs, chevrons, waypoint arc lengths, labels and legend bit-identical; cameras and pass times
≤ 1e-9 (libm). A Playwright test checks the real `stage.html` against Python (camera, head, runs, reveals).
`Stage._historyRoutes` exposes `[{id, p, a, head}]` per seek for tests / preview. Example:
`examples/history-route-campaign`.

### 11.12 Military units, sides and formations (HSD 1.5, engine 1.6.0, Phase 3.1, `khordegir/history/{units,formations}.py`, `stage/history-units.js`)

New scene fields, **HSD 1.5 / engine 1.6.0** (dated at the Phase 2.2 + 3.1 merge: `contract.FIELD_SINCE`
`("scene", "sides")`, `("scene", "units")`, `("scene", "unit_pack")` = 1.5; data declaring `hsd/1.4` or older may
not use them):

- `unit_pack: <registry id>` — scene key: the unit pack every unit draws from unless it names its own.
- `sides: [{id, label, color?, strength?, source_refs?}]` — scene collection, not a claim (shares the scene's id
  namespace). `color` ∈ `contract.LANE_COLORS` (atlas tokens, never a raw colour); default by position
  `units.SIDE_COLORS` (`atlasRust, atlasSea, atlasOlive, atlasGold, atlasNight, atlasInkSoft`). `strength` = the
  army total, a claim with the strength rules below.
- `units: [{id, side, type, anchor: [x, y], certainty, label?, unit_pack?, formation?, facing?, placement?, strength?,
  source_refs?}]` — scene collection; a unit **is a claim** (it was there, of that type): `certainty: high|medium`
  needs `source_refs`, `disputed` should cite ≥ 2. `type` ∈ `units.UNIT_TYPES` (`infantry_heavy, infantry_light,
  archers, slingers, cavalry_heavy, cavalry_light, horse_archers, chariots, elephants, siege, ships, commander, camp,
  baggage`) and must have a symbol in the resolved pack. `anchor` is normalised map_viewbox. `placement` says how the
  position is known: `schematic` (default — an explanatory arrangement, not a position), `approximate`, `attested`
  (needs `source_refs`).
- `formation`: a preset name or `{type, blocks, frontage, depth, spacing, ranks, curve}`; presets `single` (default),
  `line, column, wedge, phalanx, crescent, square, skirmish` with explicit defaults in `formations.FORMATIONS`.
  A formation is a layout primitive, not a claim. Sizes are **map-width units** (fractions of the map width; vertical
  offsets are scaled by the map aspect so blocks keep their shape). `facing`: degrees clockwise from up (0 up, 90
  right, 180 down, 270 left) or a compass word (`north … northwest`; north = up). Multiples of 90° rotate exactly.
- `strength: {certainty, value | range: [lo, hi], label?, basis?, source_refs?, note?}` — a troop figure is its own
  claim, never inheriting the unit's sources. `basis` ∈ `ancient_source, modern_estimate, editorial`. Shown text:
  the `label`, else derived so the uncertainty stays visible (`c. 40,000`, `50,000–100,000 (disputed)`,
  `strength unknown`; exact numbers only for `high`).

Pack resolution: exact registry id of kind `unit_pack` (format `json`, sha256-pinned); never substituted. The Stage
reads the built-in packs embedded in `HISTORY_CONTRACT.units.packs` with the sha256 they are pinned by.

Validation (`units.unit_issues`, called from `validate_scene`). ERROR: unknown side / type / pack (did-you-mean),
a unit without any pack, a pack that is not a `unit_pack`, a pack the registry refused (unpinned, hash mismatch —
the registry's reason is quoted), a type the pack has no symbol for, anchor outside `[0, 1]`, invalid formation or
facing, `placement: attested` without sources, units without declared sides, > 60 units, strength without
`certainty`, `high|medium` strength without its own `source_refs`, bad value/range/basis, unresolved strength
sources. WARN: strength `high` citing only editorial notes; `disputed` strength with one source; a source whose
`supports` names neither `<id>.strength` nor `<id>`; an exact `value` with certainty below `high` and no label that
shows it (`uncertain troop figure shown as exact`); an ancient author's figure marked `high`; a pack whose era lies
(possibly) outside the scene `period`; a unit whose formation crosses the map edge; two units whose blocks overlap
(separating-axis test); `unit_pack` / `sides` without units. Lint WARN: units on a `history_map` in image mode
(validated, not drawn).

Drawing (`history_map`, **map mode only**): one `<g data-layer="units">` inserted before the `labels` layer — not
part of the 2.1 layer stack (`cartography.LAYERS` unchanged). Formation blocks are map-space paths (side colour at
0.55 opacity, ink outline, side-coloured front edge marking the facing; certainty `low|disputed|unknown` → half the
fill and a dashed outline); the pack symbol (46 px), the unit label and its strength text stay constant-size in
viewport space and follow the camera. A sides key (swatch, label, army strength, "Unit positions schematic" when any
unit is schematic) is placed with the legend (see "Overlay layout" below): above a bottom legend / below a top legend,
aligned to its outer edge, else beside it, else a free corner — always inside the safe frame; map labels avoid it. Units appear with `place` events that target
them (else after the reveal, like symbols). With an animated route (§11.11) the unit layer goes into the per-frame route `<svg>`,
directly under `labels` (above the routes). Geometry is `units.plan` ↔ `Stage.history.units.plan` (node parity:
exact at right angles, ≤ 1e-12 otherwise).

### 11.13 Territory states and transitions (HSD 1.6, engine 1.7.0, Phase 2.3, `khordegir/history/territories.py`, `stage/history-territories.js`)

New fields, **HSD 1.6 / engine 1.7.0** (dated at the Phase 2.3 merge in `contract.FIELD_SINCE`; data declaring
`hsd/1.5` or older may not use them — ERROR): scene collection `polities`; on `features`: `polity`, `valid`,
`status`, `boundary`; on `events`: `from`, `to`, `change`, `mode`, `hold_s`, `date_label`. New visual actions
`reveal_territory`, `transition_territory` (also refused below 1.6: `territories.ACTIONS_SINCE`).

- `polities: [{id, label, color?, label_at?: [lon, lat], priority?}]` — scene collection, not a claim (each state is
  the claim). `color` ∈ `contract.LANE_COLORS`, default by position `territories.POLITY_COLORS`; each polity also
  gets a hatch angle by position (`HATCH_ANGLES` 35°, −35°, 75°, −75°, 10°, −10°) so overlapping claims cross-hatch.
  Needs a `map:` frame.
- **Territory state** = an `empire` / `province` polygon or multipolygon feature with `polity`. `valid` is a §11.6
  date **range** (`"301 BCE/.."` open end allowed; a single date is an ERROR) — the dates its outline is claimed to
  hold. `status`: `controlled` (default) | `claimed` (a claim, not control: hatched in the polity colour, no solid
  fill, dash-dot outline). `boundary`: `defined` (crisp line) | `approximate` (feathered edge) | `conjectural`
  (hatched band + dashed line); default from certainty (`high` → defined, `medium` → approximate, else conjectural).
  A state's own `label` is not drawn (WARN): one label per polity, at the polity's `label_at`, else the label
  anchor of its largest state, placed once by the 2.1 placer and faded with the polity's presence.
- `reveal_territory {target: <state id>, at_s | cue + fallback_s, duration_s, ease?, date_label?}` — a state appears.
- `transition_territory {from: [state ids], to: [state ids], change, mode?, hold_s?, date_label?, at_s …, duration_s}`.
  `change` decides the highlight, never the geometry: `expansion` (one polity grows; to names one polity already on
  the map; shades the gained area = new outline minus old, an SVG mask), `loss` (shades what the first `from`
  polity lost; `to` may be empty — the polity leaves the map), `fragmentation` (to ≥ 2 and ≥ from; flashes the new
  borders), `merge` (from ≥ 2, 1 ≤ to < from; dashes the borders that disappear), `replace` (no highlight).
  Highlights rise with the transition, hold `hold_s` (default 1.2, max 10) and fade over 0.8 s.
  `mode`: `crossfade` (default; old states fade out while new ones fade in, no in-between border is drawn) |
  `morph` (from 1 → to 1, same polity, outlines of identical structure — same polygon / ring / vertex counts; the
  in-between shape is drawn dashed with the legend row "Outline interpolated between dates", the only case where a
  border no source dates is shown). The moving fill eases from the old state's fill opacity to the new one's (a
  claim has none), and a morph's gain / loss highlight follows the moving outline (gained so far = moving shape minus
  the old outline; lost so far = old outline minus the moving shape) — never the end state ahead of the border
  (render-coverage round, engine drawing only).
- Date chip: the `date_label` of the latest reveal / transition, in a fixed box under the title cartouche (an
  obstacle for the label placer). The old date fades out just before the middle of the next event and the new one
  in just after it, each over half the event, at most 1.3 s (`territories.CHIP_FADE_MAX_S`). Lint WARNs when a `date_label` disagrees with the `valid` start of the states it
  shows, or shows an uncertain date as exact.

Validation (`territories.territory_issues` from `validate_scene`, `territories.timing_issues` per slide). ERROR:
state fields on a non-territory feature or without `polity`; undeclared polity (did-you-mean); bad `status` /
`boundary` / `change` / `mode` / `hold_s`; missing or non-range `valid`; a state that is not a polygon /
multipolygon; > 80 states; territory events without a `map:` frame; a reveal with other than one target, a target
that is not a state, a state appearing twice; transition `from` / `to` not lists of state ids, duplicates, an id in
both; change-kind shape rules above; morph rules above; `from` naming a state not yet on the map or already gone;
a reveal / transition ending after the slide. WARN: a `defined` border on a low / disputed / unknown state; `valid`
outside the scene `period`; a `to` state dated before the `from` state it replaces; a loss whose polity has several
states (the highlight is their union); two **controlled** states of different polities overlapping at the same time
(grid sample, ≥ 2 % of the smaller); a highlight still showing when the slide ends; a polity with no state;
`date_label` on other actions.

Drawing (`history_map` map mode): the states are drawn by `Stage.history.territories.draw` in the `territories`
layer (clipped to land when a basemap is set), built once and re-styled on every seek (fill-/stroke-opacity per
element, never group opacity; widths and dashes in screen px). When any state appears or vanishes the territories
layer goes into the per-frame `<svg>` with the animated routes (§11.11) so frames do not depend on render history.
Legend rows (only those used): claimed, approximate, conjectural, gained, lost, new border, former border,
interpolated. Plan = `territories.plan` ↔ `Stage.history.territories.plan` (node parity); the real `stage.html`
draws exactly the Python plan (Playwright test).
### 11.14 Battle movements and phases (HSD 1.7, engine 1.8.0, Phase 3.2, `khordegir/history/battle.py`, `Stage.history.units.battle`)

New fields, **HSD 1.7 / engine 1.8.0** (dated at the Phase 3.2 merge: `contract.FIELD_SINCE` and, for the actions,
`contract.ACTION_SINCE`; data declaring `hsd/1.6` or older that uses them is a lint ERROR): scene collection `phases`;
event actions `move_unit`, `unit_state`, `unit_strength`, `engage`; event keys `path, formation, facing, state,
strength, casualties, certainty, source_refs, note, label, against` (and `to`, already dated 1.6 by the territory
events of §11.13 — on `move_unit` it is a point `[x, y]`, on `transition_territory` a list of state ids).

```yaml
phases:   # named time windows (slide seconds); a phase is a claim: certainty + sources
  - {id: ph.cavalry, label: "Cavalry fight on the flank", caption: "Arrian 3.13.2–6", at_s: 7, duration_s: 7.6,
     certainty: low, source_refs: [src.arrian, src.livius]}
events:
  - {id: m1, action: move_unit, target: u.mac.companions, at_s: 15.2, duration_s: 3, ease: soft_in_out,
     path: [[0.47, 0.76], [0.545, 0.69]], facing: 45, formation: wedge}        # or to: [x, y]; or neither (turn / re-form in place)
  - {id: s1, action: unit_state, target: u.per.centre, state: routed, at_s: 20.2, duration_s: 0.8,
     certainty: disputed, source_refs: [src.arrian, src.livius], note: "…"}      # routed | withdrawing | destroyed | active
  - {id: c1, action: unit_strength, target: side.mac, at_s: 34, duration_s: 0.8,  # target: a unit or a side
     casualties: {certainty: disputed, range: [100, 500], basis: ancient_source, label: "100–500 killed (…)", source_refs: [...]}}
  - {id: e1, action: engage, target: u.mac.companions, against: u.per.centre, at_s: 18, duration_s: 3.4,
     certainty: disputed, source_refs: [...], label: "Alexander's charge (Arrian)"}
```

- **Movement**: from where the unit is (its anchor, or the end of its previous move) along `path` (≤ 32 points) or
  straight to `to`, by arc length measured on the map's aspect (the Phase 2.2 `routes.measure` / `routes.point_at`),
  progress = ease(token, (t − at) / duration). `facing` turns the short way (`turn` ∈ (−180, 180]); a new
  `formation` morphs block by block when the block count is the same (centres, sizes and block turns interpolated in
  the local frame, then rotated by the current facing), else the old blocks fade out while the new ones fade in.
  Outside a move the blocks are exactly the Phase 3.1 layout (`units.unit_blocks`) at the rest position. One move at
  a time per unit (overlap = ERROR).
- **States**: `unit_state` is a claim; the token gets a tag above it — `routed`, `routed?` (low / unknown),
  `routed (disputed)` — and a lighter formation (fill × `STATE_FILL`: routed 0.45, withdrawing 0.8, destroyed 0.2;
  destroyed also dims the symbol); `duration_s` is the cross-fade; `active` clears it.
- **Strength over time**: `unit_strength` adds a version {strength, casualties} (each the Phase 3.1 strength model,
  each its own claim, the label derived so uncertainty stays visible); the token's strength line and its
  `losses: …` line (or the side's lines in the sides key, space reserved for every version) cross-fade over
  `duration_s`.
- **Engagements**: an attack arrow (viewport space, constant width, side colour over a paper halo) from the target to
  the unit it engages, drawn over `min(0.8 s, 40 %)` of the event with `soft_out`, its ends kept 40 / 42 px off the
  two tokens, a contact marker (ring + rays) at its tip once 70 % drawn, optional italic label at its middle; visible
  for `duration_s`, then fading over 0.5 s; both ends follow moving units; uncertain (low / disputed / unknown) →
  dashed arrow, dashed ring, label + `(?)`.
- **Phases**: a card in the top right (fixed box sized for the widest phase: `battle.phase_box`): kicker
  `PHASE 2 / 5` (+ `· ACCOUNT UNCERTAIN` / `ACCOUNTS DIFFER` / `SEQUENCE UNKNOWN` for low / disputed / unknown,
  in rust), label, italic caption (cut at 620 px; lint WARN); fades in / out over 0.4 s at its window's edges.
- **Camera (2.2 hooks)**: `focus` / `fit` may name units — resolved at the keyframe's **end** time from where the
  units are then (`battle.positions_at`; `start` at t = 0); a keyframe may start `"on"` a phase id (its window; an
  event with the same id wins). `choreo.build_track(…, pos_at, extra_windows)`, twin `Cc.choreo.buildTrack`.
- **Labels (3.1 open item)**: every unit token (symbol, state tag, label, every strength / losses line;
  `battle.token_box`) is an obstacle for map labels at each place the unit rests (anchor + every move end), and the
  phase card is a fixed obstacle. Tokens in motion are not sampled. A unit with a `place` event is no obstacle at a
  camera sample whose whole time span ends before that event (`choreo.track_sample_windows`; camera choreography
  only — a static camera keeps every sample).
- **Drawing**: dynamic units keep a fixed pool of block paths / front lines (`max_blocks`), rewritten every frame;
  opacities only on leaves. A scene with any battle motion (moves, states, strength versions, engagements, phases)
  puts the unit layer and everything above it in the per-frame `<svg>` (as animated routes do) so frames do not
  depend on earlier frames; static scenes are drawn exactly as in Phase 3.1. `Stage._historyBattle` exposes
  `{units: {id: {u, v, facing, state, moving, xy}}, engagements: [{id, p, o, tip, contact}], phases: [opacity]}`.

Validation (`battle.battle_issues`, ERROR unless noted): battle keys on other actions, or a key the action does
not take; targets (`unit_strength`: unit or side; else a unit); `to` xor `path`, points in [0, 1], ≤ 32 path points,
valid formation / facing; overlapping moves of one unit; `state` ∈ states; state / engagement certainty required,
`high|medium` need sources, `disputed` with one source WARN, `supports` lists (event id or target) WARN, `high`
citing only editorial notes WARN; `against` required, a unit, not the target (same side WARN); `unit_strength`
needs `strength` and / or `casualties` (each checked with the 3.1 strength rules — an exact uncertain figure WARNs);
phases: `at_s ≥ 0`, `duration_s > 0`, no overlaps, ≤ 12, caption too wide WARN. Motion lint (WARN, once per pair /
unit): units overlapping (separating axis) at any move boundary or 8 samples inside each move, unless an engagement
between them is active or one is destroyed; a unit leaving the map while moving; a move after `destroyed`. Per
slide: battle events and phases must end inside the slide's `duration`. Source coverage (§11.7) now also lists
unit / side strengths (`<id>.strength`), state and engagement events and `unit_strength` figures as claims.

Parity (`tests/test_history_battle.py`, node): plan bit-identical; unit states, engagements, phases and positions
over 21 times ≤ 1e-12; phase box, token boxes, map-plan labels and the camera track identical. Example:
`examples/history-battle-phases`.

### 11.15 Historical networks — trade and migration (HSD 1.8, engine 1.9.0, Phase 4.2, `khordegir/history/network.py`, `stage/history-network.js`)

New scene fields, **HSD 1.8 / engine 1.9.0** (dated at the Phase 4.2 merge, after 2.3 and 3.2: `contract.FIELD_SINCE`
`("scene", "network")`, `("scene", "hubs")`, `("scene", "links")`, `("events", "order")` = 1.8; the event key `path` is
1.7 (introduced by the 3.2 `move_unit`, a list of points there, a list of hub ids in `highlight_path`); a
`reveal_network` / `highlight_path` event in data declaring `hsd/1.7` or older is an ERROR from `network_issues`,
like the 1.4 route actions). Built as "§11.13" on its branch; renumbered at the merge because 2.3 territories (§11.13)
and 3.2 battle (§11.14) merged first. The draft `edges` collection (§5, links between places, not drawn) is unchanged.

```yaml
network: {kind: trade, paths: schematic, pulse: major, flow: true}     # scene key, every key optional
hubs:
  - {id: hub.petra, site: site.petra, importance: major, kind: caravan_city, certainty: high, source_refs: [src.unesco.petra]}
links:
  - id: link.myos_india
    from: hub.myos_hormos
    to: hub.gate_red_sea
    certainty: high
    kind: trade                         # trade | migration | other (default: from network.kind)
    direction: both                     # forward | reverse | both | unknown
    goods: [pepper, malabathrum]        # or groups: [...] for migrating groups
    volume: {rank: major, certainty: medium, basis: ancient_source, source_refs: [src.strabo.2], label: "Strabo: as many as 120 vessels"}
    via: [[35.4, 25.0], [37.0, 23.4]]   # optional lon/lat points; or curve: -0.5..0.5
    date: c. 25 BCE                     # optional; orders a reveal `order: date`
    label: "Strabo: up to 120 ships to India"
    source_refs: [src.strabo.2]
events:
  - {id: ev.net, action: reveal_network, at_s: 1.2, duration_s: 1.6, stagger_s: 0.95, order: date}   # targets: [...] optional
  - {id: ev.path, action: highlight_path, path: [hub.gate_red_sea, hub.myos_hormos, hub.coptos], at_s: 14.5, duration_s: 6.5}
```

- `network` (scene key, not a claim): `kind` `trade | migration | mixed` (default link kind), `paths` `schematic`
  (default; legend says "Link lines schematic, not exact tracks") `| approximate`, `pulse` `major` (default) `| all |
  none`, `flow` (default true).
- `hubs` (collection, **claims**): `{id, site, importance, certainty, kind?, source_refs?, note?}`. `site` is a place or
  a point feature of the scene (it keeps its own symbol and label); one hub per site. `importance` ∈ `major | secondary
  | minor` (ring 21 / 16 / 12 px); `kind` ∈ `port, market, caravan_city, capital, city, waystation, origin,
  destination, gateway` (a gateway stands for a route that continues off the map; drawn as a dashed ring).
- `links` (collection, **claims**): `{id, from, to, certainty, kind?, direction?, goods?, groups?, volume?, via? | curve?,
  date?, date_label?, label?, source_refs?, note?}` between two different declared hubs.
- **Volume is ordinal, never an invented number**: `volume: {rank, certainty, basis?, source_refs?, note?, label?}`,
  `rank` ∈ `major | moderate | minor | unknown` keys the line width (7 / 4.5 / 2.5 px); a link without `volume` is
  `unknown` and drawn at 3 px, 0.55 opacity — faint, never "small". The volume is its own claim with its own certainty
  and sources. A figure may appear only as text in `label`, with the volume's own `source_refs`; no numeric field exists.
- Geometry: hub site → `via` points → hub site, or a quadratic curve (`curve` × the chord, left of from → to on a
  y-down map) flattened into 16 pieces; measured in projected map px with the Phase 2.2 arc-length code
  (`routes.measure` / `point_at`).

Timing (all pure functions of the seek time):
- `reveal_network` draws its links (all, or `targets` — hub and link ids) one after another, `stagger_s` (default 0.35)
  apart, in data / `targets` order or `order: date` (start of the link's `date` on the timeline axis; undated links
  last, in order); each grows from → to over `duration_s` by arc length. An explicit `place` event on a link or hub
  wins; the first reveal wins. A link nobody reveals is drawn over 1 s when the map appears.
- A hub appears (0.5 s) when its first link leaves it (`from`) or arrives (`to`), unless targeted or placed; its site's
  symbol and label appear with it (an explicit `place` on the site still wins). A link label appears when its link arrives.
- **Flow marks**: `n = max(1, ⌊L / spacing⌋)` marks per stream (spacing 48 / 72 / 104 / 104 map px by rank), evenly
  spaced (`L / n`), moving 56 map px/s along the link from its reveal start: `s_k = fmod(k + 56·(t − t0)/sp, n)·sp`
  (`both`: a second stream against the line, half a step apart, the two streams offset to either side of the line);
  visible only on the drawn part, fading over 24 map px at the ends; none for `direction: unknown` or `flow: false`.
  Drawn as short light dashes (`atlasPaperLight`, 9 px + the link width) in viewport space.
- **Pulse**: a ring growing 26 px and fading from 0.55 every 2.4 s around pulsing hubs.
- **highlight_path**: the links joining consecutive `path` hubs (either direction; `targets` = link ids also work) get
  an `atlasHighlight` underlay (width + 8 px, 0.6 opacity); every link and hub off the path is dimmed to 0.3; the
  highlight ramps in and out over 0.5 s.

Drawing (`history_map` map mode): one `<g data-layer="network">` in the per-frame `<svg>` (§11.11), inserted below
`symbols` (or `labels` / `legend`) — `cartography.LAYERS` unchanged; a scene with a network always gets the per-frame
`<svg>` (from `symbols` up). Links in map space as one `<line>` per segment (a soft `atlasUncertain` band + dashes for
uncertain links, as for routes); marks, rings and pulses in viewport space. Colours: trade `atlasRust`, migration
`atlasSea`, other `atlasInkSoft`. Hub rings are label obstacles and a hub site's label is offset from its ring.
Legend rows (after the map rows): link kinds, "Moving marks: direction of flow", "Line width: relative volume
(qualitative)" (or "(editorial ranking)" when a rank's basis is editorial), "Volume not known", "Uncertain link",
"Direction not known (no flow marks)", "Hub (ring size: importance)", "Link lines schematic, not exact tracks" — each
only when present. `Stage._historyNetwork` exposes `{links: [{id, a, hl, alpha}], hubs: [{id, ring, r, pulse, xy}]}`.

Validation (`network.network_issues`, from `validate.map_issues`; generic required keys / enums / certainty-vs-sources
from `contract.SCENE_COLLECTIONS`). ERROR: unknown `network` key or value; hub site not a place / point feature, a site
used twice, bad importance / kind; link end not a hub, from = to, bad kind / direction, empty `goods` / `groups`, `via`
and `curve` together, bad `via` point, `curve` outside ±0.5; volume not a mapping, unknown key (`value`, `range`,
`amount` get a hint), missing rank / certainty, a rank `high | medium` without its own `source_refs`, a figure in
`label` without them; > 40 hubs / > 80 links, links without hubs; network events without links, `target` (use
`targets`), unknown targets, hub targets on `highlight_path`, a `path` with < 2 hubs, an unknown hub or two consecutive
hubs no link joins, `order` not `listed | date`, `path` / `order` on the wrong action; network fields without a map.
WARN: uncertain hub / link without `note`, disputed link with < 2 sources, repeated link, hub without links, goods on a
migration link / groups on a trade link, rank without `basis`, editorial rank without `note`, a figure shown with
certainty below high and no attribution, `order: date` with undated links, a link revealed twice. Per slide: a link
still drawing or a highlight still running after the slide's `duration` is an ERROR.

Parity (`tests/test_history_network.py`, node): the whole map plan with the network, flow marks, emphasis, pulses and
drawn arcs bit-identical at 16:9 and 9:16; date keys (a copy of the timeline twin of `dates.py`) identical; a
Playwright test checks the real `stage.html` against Python. Example: `examples/history-trade-network`.

### 11.16 Map integration and export — multi-beat maps, 9:16, export (HSD 1.9, engine 1.10.0, Phase 2.4, `khordegir/history/{transitions,layout,timing}.py`)

New keys, **HSD 1.9 / engine 1.10.0** (`contract.FIELD_SINCE` `("scene", "map_transition")` and `("project", "formats")`
= 1.9; either in data declaring `hsd/1.8` or older is an ERROR). Both are additive: a project without them renders
exactly as before.

**`history.formats`** (project block, §11.2) — the formats the project is authored and exported for:

```yaml
history:
  contract: hsd/1.9.0
  formats: ['16:9', '9:16']          # any of 16:9, 9:16, 1:1; default: the slide's / project's format (16:9)
```

Every per-format check runs at each listed format (`validate.export_formats`): label drops, the fixed-box layout lint
and the carry-cut camera check below. It does not render anything by itself; `khordegir render … -f 9:16` does.

**Vertical layout** (`labels.PORTRAIT` = top 120, bottom 240, side 64, gap 14 px, legend at most 0.3 of the height,
legend column gap 24 px; `map_plan.plan` → `plan.layout`, twin `H.carto.plan`). In a frame taller than wide the title
cartouche, date chip, phase card, legend and sides key are re-laid for the frame: the cartouche wraps its title /
period onto planned lines (`labels.cartouche_portrait`), the chip sits under it, the phase card spans the frame width
under the top inset, a tall legend splits into two columns (`labels.legend_portrait`), the legend and the sides key
sit above the bottom inset (240 px, clear of platform UI). Whole-plan parity Python ↔ JS at 1080×1920 and 1920×1080 on
every example: `tests/test_history_vertical.py`.

**Overlay layout** (polish round; `layout.arrange_boxes` / `place_key` / `legend_at`, `labels.legend_variants`; twin
`H.carto.arrangeBoxes` / `placeKey` / `legendAt` / `legendVariants`, bit-identical in node). The title cartouche, date chip
and phase card ("top boxes") keep their places; the legend and the sides key are placed around them once per slide and
format — camera-independent, so they never move between frames (no jitter during a zoom):
1. the legend starts at `legend.position`; a top-corner legend that would cover a top box moves down just under it.
   If it then leaves the safe frame or still covers a top box, it is tried in two columns (as `legend_portrait`
   splits them), then at the other corners (vertical flip, horizontal flip, diagonal), one then two columns each;
2. the sides key (`layout.units_key_size`, measured as `template.js` draws it): stacked on the legend's inner side —
   above a bottom legend, below a top legend, outer edges aligned — else beside it towards the middle, else the free
   corners (bottom-left, bottom-right, top-right, top-left; a top corner under the top boxes). Every candidate is clamped
   into the 24 px safe frame; the first that covers no other fixed box wins, else the least-overlap one;
3. the first clean layout (legend and key inside the frame, no overlap with any fixed box) is used; with none, the
   least-overlap one, and the layout lint WARNs.
The plan carries the key box as `plan.units_key` (`template.js` draws it there) and the legend's columns in
`plan.layout.legend_cols` / `legend_col_w` at any format. Map labels (and engagement labels) treat the sides key as a
fixed obstacle like the legend. Scenes whose layout was already clean are laid out exactly as before (example render
hashes unchanged); before this round the key was always stacked above the legend, so above a tall top-right legend it
was placed off the top of the frame (3.2 moved it beside the legend, onto the map), and at 9:16 it could cover the legend.

Layout lint (`layout.layout_issues`, per format of `history.formats`): WARN when the cartouche, chip, phase card,
legend or sides key (`plan.units_key`) leaves the safe frame or two of them overlap, when a phase label / kicker is wider than the vertical phase card (cut), and when labels have no free
position at that format (not drawn).

**`map_transition`** (slide key, `history_map` map mode; `transitions.py`, twin `template.js` `mapTransition` /
`overlayAlpha`) — a documentary map sequence is several `history_map` slides on ONE base map, one beat per slide
(territories, then a route, then units, then a network):

```yaml
map_transition: {in: carry, out: clear, duration_s: 0.8}   # in: reveal | carry; out: hold | clear; 0 < duration_s ≤ 2.4
```

* `out: clear` — over the slide's last `duration_s`, ending on its last frame (`duration − 1/fps`), every data layer
  (the stack from the first non-base layer up: territories, borders, roads, routes, symbols, network, units, labels
  with the date chip, legend, sides key, phase card) and the title cartouche fade to 0: the clip ends on the bare base map at the camera's
  final view.
* `in: carry` — no clip fade (`Stage._noClipFade`); the base map (`water, land, terrain, desert, forest, lakes, rivers,
  coastline, graticule`) is on screen at full opacity from t = 0 and the data layers fade in over `duration_s`.
* The data layers sit in their own HTML layer (`[data-map-overlay]`) whose CSS opacity is a pure function of t
  (smoothstep; `Stage._historyOverlay`), never an SVG group opacity. Not on `Stage.tl`: the fade does not lengthen
  the clip.
* With a `map_transition` the paper grain is seeded from the project + the map frame (`transitions.canonical_map_key`,
  sorted-key JSON) instead of the slide, so every beat on the frame draws the same specks. Without it the grain stays
  seeded per slide (`H.rng(s, "paper")`) and older renders are unchanged.

Result: the last frame of beat k and the first frame of beat k+1 are the same picture. Measured on
`examples/history-map-sequence` (`tests/test_history_multibeat.py`, and a cut-diff tool): max difference **0 levels**
at 16:9 and 9:16 on all three cuts (before the grain fix: up to 27 levels in ~750 grain pixels per cut).

Lint (`transitions.field_issues`, `transitions.sequence_issues`, from `validate.slide_scene_issues`). ERROR: not a
mapping, unknown key, bad `in` / `out`, `duration_s` outside (0, 2.4], a transition in image mode, `out: clear`
without the slide's `duration`, `in: carry` on the first slide or after a slide that is not a map-mode `history_map`,
or with a different `map:` frame (projection, bounds, basemap). WARN: the base layers' visibility / opacity differ
from the previous slide's; the previous slide does not `clear` (hard cut of the data layers) or has no `duration`; the
camera jumps at the cut at any format of `history.formats` (the previous camera at its `duration` ≠ this camera at 0,
tolerance 1e-6) — start each beat's camera where the previous one ends; a `clear` fade that starts before the slide's
last animation ends.

**Clip timing** (`timing.py`): `Stage.load` makes a clip `max(duration, timeline end + theme clip.hold)`;
`timing.timeline_end` mirrors the `history_map` timeline in Python and lint WARNs when a beat plus the theme's hold
(2.4 s in `mazda-living-atlas`) overruns the slide's `duration` (the clip would render longer than declared). Equal to
`Stage.tl.duration()` on every example (`tests/test_history_export.py`).

**Export.** x264 runs single-threaded for history renders (`contract.X264_THREADS = 1`; env `KHORDEGIR_X264_THREADS`,
`0` = let the encoder decide) so the same frames give the same MP4 bytes; the render manifest records it. A network
(`network`, `hubs`, `links`) in image mode is a lint ERROR. Engagement labels (§11.14) are placed by the label placer
along the arrow normal, avoiding unit tokens, labels and fixed boxes (Python ↔ JS twin).

**Preview ↔ export.** The Studio preview (stage.html in the editor's iframe, editor bridge `load` / `seek`, not
capture mode) and a png-seq export give identical frames at sampled times of every beat, inside the transition fades
too (`tests/test_history_parity.py`, tolerance 0). The editor's `_seed` formula equals `project.py`'s (guarded).

**Performance** (`tests/test_history_perf.py`, stress scene with 112 labels, 36 units, 51 links, 7 routes over
changing territories and battle phases; 2-CPU arm64, Chromium): Python plan 33 ms; `Stage.load` ~0.3 s; per-frame
`Stage.seek` median ~18 ms (p95 ≤ 31 ms); seek + PNG screenshot ~0.3 s per frame. Budgets ~4× those.

Example: `examples/history-map-sequence` — four sourced beats on one natural_earth frame (Persia 539 → 525 BCE;
Alexander's march to Gaugamela; after Gaugamela, Arrian 3.16; the Achaemenid roads), authored for 16:9 and 9:16,
generated by `tools/build_sequence_example.py` (`--check` in CI).

### 11.17 Framing each beat for every format — per-format cameras (HSD 1.10, engine 1.11.0, Phase 2.4 close-out, `khordegir/history/{map_plan,choreo,stage_math,layout}.py`)

A landscape map frame at zoom ≥ 1 (cover) shows only a central vertical strip of itself in a 9:16 frame: the 16:9
views of `history-map-sequence` lost Egypt, Sardis, Susa and Persepolis at 9:16, and beat 3's Alexander token sat
under the sides key. Three additive pieces fix it; a slide without them renders exactly as before (16:9 render hashes
of every example unchanged).

**`camera_formats`** (slide key, `history_map` map mode; `contract.FIELD_SINCE ("scene", "camera_formats")` = 1.10,
an ERROR in data declaring `hsd/1.9` or older):

```yaml
camera: {start: {x: 0.5, y: 0.5, zoom: 1}, keyframes: []}            # 16:9 (and every format not listed below)
camera_formats:
  '9:16':                                                            # a format of history.formats: 16:9 | 9:16 | 1:1
    min_zoom: contain
    start: {fit: [cap.memphis, cap.sardis, cap.pasargadae, cap.babylon], inset: boxes, padding: 72}
    keyframes: []
```

The Stage uses `camera_formats[<format>]` when its viewport's aspect equals that format exactly
(`map_plan.format_of` / `active_camera`, twin `H.carto.formatOf` / `activeCamera`), else `camera`. A 9:16 camera
therefore never changes the 16:9 plan (`tests/test_history_framing.py` checks the 16:9 plan is identical with and
without it). Every consumer reads the active camera: the planner, the template's legacy single move, the clip-timing
lint, the carry-cut camera check (`transitions._end_camera`) and the camera lint (each entry linted at its format's
size, messages prefixed `camera_formats.<fmt>:`). ERROR: not a mapping, unknown format, image mode (one camera there),
an entry that is not a camera mapping; WARN: an entry for a format the project is not authored for.

**Camera `min_zoom`** (choreography or single move): `"contain"` (the zoom at which the whole frame fits the viewport:
contain scale / cover scale, `stage_math.contain_zoom`) or a number in [0.1, 1]. The viewport gets a floor
`vp.zmin` (`stage_math.viewport_with_floor`, twin `H.viewportWithFloor`): zoom is clamped to [zmin, 8] and the camera
centre only has to stay on the map (x, y in [0, 1]) — the map becomes a **framed inset**. The template then draws a
paper mat (`atlasPaper`, `[data-map-mat]`) over everything outside the frame's screen rectangle, right above the base
layers, with a 2 px neatline just outside the frame (off-screen when a frame edge is on the screen edge), and clips
every map-space layer to the frame (`#hm-frame`: no territory, route or road on the mat). Labels, symbols, units and
the fixed boxes draw over the mat. The rule is box-independent, so two beats with the same `min_zoom` clamp a carried
view alike. Without `min_zoom` the clamp is the old one (zoom ≥ 1, centred when the map is smaller). With `min_zoom`
explicit view / keyframe zooms may go down to the floor (lint range [floor, 8]).

**View `inset: boxes`** (with `fit` or `focus`; `choreo._resolve_inset`, twin `H.carto.choreo.resolveInset`): the
targets are fitted to (fit) and centred in the frame's **free band** (`map_plan.free_rect`, twin `H.carto.freeRect`):
the full width between the lowest bottom of the fixed boxes in the upper half (title cartouche, date chip, phase card)
and the highest top of those in the lower half (legend, sides key — `plan.units_key`, placed by
`layout.arrange_boxes` / `H.carto.arrangeBoxes`). `padding` is kept on all four sides of the band; the fit's zoom is clamped to [zmin, 8]; the
camera is then clamped like every view (a map edge can still shift it). The fixed boxes are camera-independent, so
the planner computes them before the camera (`plan.free` = the band, or null when no view uses `inset`). Moving units
are fitted where they are when the view is resolved (`pos_at`, §11.14).

**Carry cuts at every format.** A beat that carries in starts on the previous beat's END view at each format. For a
9:16 sequence the carried start views are written as explicit `{x, y, zoom}` resolved from the previous beat (the
example's build tool does it, `portrait_views()`); `transitions.sequence_issues` checks every format of
`history.formats` (tolerance 1e-6). Cut frames: max difference **0 levels** at 16:9 and at 9:16
(`tests/test_history_multibeat.py`, both formats).

**Framing lint** (`layout.framing_issues`, every map slide, every format of `history.formats`; reference format = 16:9
when listed, else the first) — closes the 2.4 gap "unit tokens under fixed boxes are not checked":

* **Key sites** — the drawn point symbols (places, point features, hub sites) whose priority is not `minor`. WARN at a
  format when a key site is in shot (inside the 24 px safe frame and under no fixed box) at some camera rest of the
  reference format but at none of this format's rests (t = 0 and the end of every camera segment): the 9:16 frame crops
  out what 16:9 shows. The message names each site and why (outside the frame / under the legend …).
* **Unit tokens** — WARN when a token on screen (`battle.token_box` at the unit's position at that time) overlaps a
  fixed box (cartouche, date chip, phase card, legend, sides key) or is cut by the frame edge, at the camera rests and
  at the end of each of the unit's moves, from the end of the map reveal on. A token wholly off screen is the
  camera's framing, not a flaw. One WARN per slide and format listing every unit.

The lint flags the pre-fix sequence (beats 1, 2, 4: sites; beat 3: `u.mac` under the sides key) and passes the fixed
one; on `history-battle-phases` (16:9) it reports 8 tokens under the phase card / cartouche / sides key or cut at the
edge during the camera's zoom-ins (an open item: re-framing that camera changes its render).

Python ↔ JS parity (`tests/test_history_framing.py`): clamp with and without a floor, `viewport_with_floor`,
`free_rect`, inset views, `units_key_box`, `format_of` / `active_camera` bit-identical; the whole-plan parity at
1080×1920 / 1920×1080 (`tests/test_history_vertical.py`) covers the example's per-format cameras; the real stage at 9:16
draws the mat at the planned frame rectangle and the planned camera (≤ 1e-12), not at 16:9, and Egypt (Memphis),
Sardis, Babylon, Susa, Persepolis are in shot.

### 11.18 Labels per format (HSD 1.11, engine 1.12.0, Phase 2.4 close-out, `map_plan.apply_label_formats`)

A 9:16 frame fitted to a beat (§11.17) has less room than the 16:9 one, so the placer drops labels there that 16:9
draws (beat 2 of `history-map-sequence`: Granicus, Siwa, Halicarnassus, Miletus). **`label_formats`** (slide key,
`history_map` map mode; `contract.FIELD_SINCE ("scene", "label_formats")` = 1.11) changes a label's text and / or
priority at one export format only:

```yaml
label_formats:
  '9:16':                                   # a format of history.formats
    battle.granicus: {label: Granicus, priority: primary}      # was "Granicus 334", secondary
    site.siwa: {label: Siwa, priority: primary}                # was "Siwa (oracle of Amun)"
```

The keys are label ids: features, `places`, `polities` (one label per polity) and network `links`. The override is
applied to the placer's requests before placement (`map_plan.apply_label_formats`, twin `H.carto.applyLabelFormats`),
when the viewport's aspect equals the format exactly (`format_of`, §11.17): the text replaces the drawn text (and so
the measured box); the rank becomes `PRIORITY_RANK[priority] + LABEL_CLASSES[cls].rank`. Every other format keeps the
authored labels, so 16:9 plans and renders are unchanged. Lint (ERROR): not a mapping, image mode, unknown format,
an id that is not labelled in the scene, an entry without `label` / `priority`, an unknown key, empty text, an unknown
priority; WARN: a format the project is not authored for. A shortened label is the same name, not a different claim:
the full label (and its date or note) stays in the 16:9 cut and the sources.

Result on `history-map-sequence` at 9:16: Granicus and Siwa placed (the minor ports Miletus and Halicarnassus still
give way). Not solved by it: beat 4's link label "Royal Road: 111 stations" — at t = 0 (the carried start view, a rest
sample) the link's midpoint is off the left edge, and the placer does not know a link label only appears when its link
is revealed (open item). Tests: `tests/test_history_framing.py` (9:16 placed, 16:9 / 1:1 plan identical, Python ↔ JS
labels bit-identical at three sizes, lint errors).

### 11.19 Evidence and reconstruction provenance (HSD 1.12, engine 1.13.0, Phase 5.1, `khordegir/history/evidence.py`, template `history_evidence`)

What a still on screen IS is data, checked against the asset registry, and always said on screen.

```yaml
evidence:                                   # scene collection; a claim (attribution, date): certainty + sources
  - id: ev.courtyard
    kind: site                              # object | document | inscription | manuscript | photograph | map | site | artwork | coin
    status: illustrative                    # authentic | replica | restoration | reconstruction | illustrative | synthetic
    label: A caravanserai courtyard
    asset_ref: illus.synthetic.caravanserai # registry asset (artifact_photo / document_scan / illustration)
    date: c. 1600                           # optional: the date of the THING (dates.py), not of the image; date_label shown
    holder: …                               # authentic / restoration / replica: where it is held (shown)
    accession: …                            # only with a museum_record / archive_record source
    basis: a generic four-iwan courtyard …  # reconstruction / illustrative: what it is based on (shown)
    certainty: low
    source_refs: [src.editorial.evidence]
evidence_view: {show: ev.courtyard, provenance: shown, caption: shown}   # slide key: the one record on screen
```

**On screen** (`history_evidence`): the registry image fitted on the atlas paper (aspect kept, centred above the
caption), a **provenance tag** inside the image's top-left corner, and a caption card under the image. The tag says
what the image is — `ORIGINAL`, `ARCHIVAL PHOTOGRAPH` (authentic photograph), `RESTORED ORIGINAL` / `RESTORED
PHOTOGRAPH`, `REPLICA` ("a copy, not the original"), `RECONSTRUCTION` ("not an original record"), `ILLUSTRATION`
("imagined from sources, not a record"), `SYNTHETIC FIXTURE` ("not a historical image") — in ink for originals, sea
for replicas, rust with a dashed frame for anything made later. The tag is a child of the image's group, so it fades
in and out with the image: a reconstruction is never on screen unlabelled. Caption lines: label · date_label; the
holder (+ accession) for originals or "Based on: …" for reconstructions / illustrations; the registry credit
(attribution · licence). A line wider than the card's maximum is cut at a word with " …". Timing: the image group
fades in from 0.1 s over `fade_s` (0.6 s), the caption half a fade later. `provenance: hidden` (no tag) is allowed only
for an authentic original (WARN: the narration must say what it is); `caption: hidden` drops the card.

**Lint** (`evidence.evidence_issues`, `slide_issues`; ERROR unless noted) — no reconstruction presented as evidence:
* `status` agrees with the asset's registry `reconstruction`: authentic / restoration ← `authentic`; replica ←
  `replica`; reconstruction ← `reconstruction`; illustrative ← `illustrative` or `reconstruction`; synthetic ←
  `synthetic` or `illustrative` (an image is never shown as more authentic than its record);
* the asset kind fits: `artifact_photo` / `document_scan` for originals, replicas, restorations; `illustration` for the
  rest; a synthetic-rights asset (own fixture) is never shown as an original; pending rights is a WARN;
* `kind: photograph` only for an authentic or restored photograph (never a replica, reconstruction, illustration or
  fixture);
* originals: `holder` and `source_refs`; `accession` only on an original and only with a `museum_record` /
  `archive_record` source among its `source_refs`; reconstruction / illustrative: `basis` and `source_refs`;
  `holder` on a made image is a WARN (not shown);
* `evidence_view`: known keys, `show` an evidence id of the scene, `provenance` / `caption` ∈ shown | hidden;
  `provenance: hidden` on anything but an authentic record is an ERROR; a `history_evidence` slide shows exactly one
  record (one, or `show` set); `evidence_view` on another template is a WARN.

Registry: `illus.synthetic.caravanserai` (illustration, reconstruction `illustrative`) and `illus.synthetic.tablet`
(illustration, `synthetic`), both own vector fixtures (rights `synthetic`). The Stage's asset payload now carries
`attribution`, `creator`, `license` (the credit line). Python ↔ JS: the plan (`evidence.plan`, twin
`Stage.history.evidence.plan` in `templates/history_evidence/template.js`, no locked file changed) is bit-identical
at 1920×1080, 1080×1920 and 1080×1080 (`tests/test_history_evidence.py`). Example `examples/history-evidence`
(illustration + synthetic fixture, 16:9 and 9:16).


### 11.20 Annotations on images and documents (HSD 1.13, engine 1.14.0, Phase 5.2, `khordegir/history/annotate.py`, template `history_evidence`)

An annotation is a sourced claim drawn in **image space** on the evidence record a `history_evidence` slide shows.
Coordinates are fractions of the image (u of its width, v of its height), so one set of data fits every format.

```yaml
evidence_annotations:                       # scene collection (not `annotations`: that slide key is the core fx callouts)
  - id: an.line2
    record: ev.letter                       # the evidence record it is drawn on (not `on:` — YAML 1.1 reads it as true)
    shape: underline                        # point | circle | box | polygon | underline | detail
    box: [0.125, 0.2863, 0.6164, 0.0354]    # box / underline / detail: [u, v, w, h]
    # point: [u, v]  (point, circle) · r: 0.105 (circle, fraction of the image WIDTH) · points: [[u, v] …] (polygon, ≥ 3)
    label: "Line 2: the goods received"     # required: the callout (detail: the inset's caption)
    reading: observation                    # observation (default) | interpretation
    transcription: "Reçu dix ballots de soie grège"   # optional strip inside the image's bottom edge
    translation: "Received ten bales of raw silk"
    credit: "Editorial transcription and translation of the fixture's own text"
    # zoom: 2                               # detail only, 1.25 … 4 (shrinks to fit, see below)
    # callout: near                         # near (default) | paper: always prefer the paper around the image
    certainty: medium
    source_refs: [src.editorial.annotations]
events:
  - {id: e.line2, action: reveal_annotation, target: an.line2, at_s: 1.2, duration_s: 1.2}   # targets + stagger_s too
  - {id: e.line2.off, action: hide_annotation, target: an.line2, at_s: 4.2, duration_s: 0.6}
```

**On screen.** Observations are drawn solid in sea, interpretations dashed in rust. A callout label is a paper box
with a leader line from the mark's edge; its text is the label, plus — in rust — " · interpretation" (", uncertain"
/ ", disputed" / ", unverified" with low / disputed / unknown certainty), or for an observation " · uncertain" /
" · disputed" / " · unverified". A `detail` draws its region and a magnified inset (a crop of the same registry
image, never a different picture) with a band "label · ×zoom" and the qualifier on a second line. A transcription /
translation strip sits inside the image's bottom edge: "“transcription”", "Translation: …", the credit. Everything is
a child of the image group (it fades with the image) and is inserted **before the provenance tag**, so the tag is
always drawn on top. A slide without annotations builds exactly the 5.1 DOM. Every frame, the template removes and
re-inserts its paper, its image group (annotation layer and tag included) and its caption, so each frame gets new
layout objects / paint clients and is rasterised like a first, cold frame: a frame's PNG is a pure function of its
seek time (an annotated frame at 16:9 came out differently after the 20 frames before it had been painted; the same
cure as `history_map`'s map box in `fix/history-network-determinism`; `tests/test_history_annotations_render.py`).

**Timing.** An annotation no event targets is shown with the image. `reveal_annotation` draws the mark over the first
60 % of `duration_s` (solid strokes draw on along their perimeter; dashed ones fade) and the leader + label / inset /
strip over the last 60 %; `hide_annotation` fades it all. Start = `at_s`, else a cue's `fallback_s`, else `at` × the
slide duration; `targets` + `stagger_s`. Eased with `soft_out` in the template (the plan compares the raw progress).

**Placement** (`annotate.plan`, twin `Stage.history.annotations.plan` in `templates/history_evidence/template.js`,
bit-identical at 1920×1080, 1080×1920, 1080×1080). Image, tag and caption boxes come from `evidence.plan`
(unchanged). Every placed thing carries the time span it is on screen; only things on screen at the same time block
each other (the tag and caption always). Order: strips; detail insets (first free of: beside the image, above it,
below it, then inside its corners; the zoom is capped to 85 % of the frame width / 25 % of its height and shrinks ×0.8
up to three times until it fits); callout labels (the label placer's measuring `labels.text_width`, safe frame
`labels.MARGIN`, collision rule `labels._hit` and list order as rank: first the two rings of 8 slots around the mark
that are off the image, then the paper beside / above / below the image (three rows; only with a leader ≤ 360 px
unless `callout: paper`), then the image itself — content-aware, below). A candidate is refused when it overlaps the
tag, the caption, a mark, a strip, an inset or a label, when its leader would cross a text box (tag, caption, strip,
label, inset — Liang–Barsky), or when an earlier leader crosses it. A callout or inset with no free place is
**dropped with its mark** (never an unexplained mark).

**Content-aware placement on the image.** Every still image asset of the registry has a **content map**
(`khordegir/history/data/content-maps.json`, built by `docs/historical-visual-system/tools/build_content_maps.py`,
`--check`): a grid of 32 columns × round(32 × h / w) rows, each cell 0 (flat paper / sky) … 9 (text, figures, edges),
measured once on the image rasterised by Chromium (luminance gradient + spread per cell) and stored with the asset's
sha256 — a map whose asset changed is ignored. `annotate.busy(map, image box, box)` = Σ cell × overlap area / (9 ×
box area): 0 off the image or over flat paper, 1 over dense detail. When a callout cannot go on the paper, the placer
(1) takes the ring slot on the image covering the least content if that is ≤ `QUIET` (0.25); (2) otherwise searches
a grid of label places around the mark (step ½ label height, leaders ≤ 360 px × k) for the lowest busy + 0.2 ×
leader / 360 px, again only if ≤ `QUIET`; (3) otherwise the paper with a long leader (`callout: near`) rather than
busy content; (4) only then the least busy place found, with a lint WARN. Detail insets that must sit inside the image
take the quietest free corner (≤ `QUIET`, else after the zoom has shrunk, else the least busy one, WARN). Ties keep
list order. With no (current) map every cost is 0 and placement is the list order above — exactly the earlier plans.
The maps reach the JS twin through `HISTORY_CONTRACT.annotations.content`; `busy` and the plans are bit-identical.

**Lint** (`annotate.annotation_issues`, `annotate.slide_issues` per `history.formats`; ERROR unless noted):
* `record` must be an evidence id of the scene — no annotation on an image without an evidence record;
* the shape's geometry keys (and no others); every point / box / polygon vertex / circle inside the image (the circle's
  vertical extent uses the asset's aspect); `zoom` only on a detail, in [1.25, 4];
* **uncited claim**: a label, transcription or translation with no `source_refs`; a translation without `credit` is a
  WARN; `credit` without a strip is a WARN;
* events: `reveal_annotation` / `hide_annotation` target annotations only (and annotations are timed only by them),
  one of each per annotation, a hide not before its reveal ends, both ending within the slide;
* per format: a mark over the provenance tag (ERROR); a dropped callout / inset, cut text, two strips on screen
  together, a mark under a visible strip, a raster detail magnified > 2× its source resolution, a callout or inset
  left over busy image content (busy > 0.25) (WARN);
* a missing or stale content map for an annotated image (WARN: placement falls back to list order);
  an annotation on a record the slide does not show, or on another template (WARN).

Also: `density.shot_count` counts each `reveal_annotation` target of a `history_evidence` slide as a shot (a new
mark / callout / inset changes the picture). Registry: `illus.synthetic.letter` (illustration, `synthetic`): a made-up
French merchant's note as Inter glyph outlines (`tools/build_annotation_fixture.py`, `--check`). Example
`examples/history-annotations` (courtyard illustration: box, polygon, point, interpretive detail; synthetic letter:
underline + strip, interpretive box, circle, detail; 16:9 and 9:16).
