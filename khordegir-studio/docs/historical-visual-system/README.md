# Historical Visual System — Mazda Podcast / Khordegir Studio

**Working name:** The Annotated Living Atlas.  
**Status:** Optional theme shipped (PR #76). Phase 1 (foundation: contract, registry, validation, dates, Stage core) is complete; Phase 2.1 adds the cartographic data model, projections, map layers, labels and legend to `history_map` (map mode, Natural Earth basemap; `examples/history-map-layers`). Camera choreography, territory transitions, battle and timeline renderers are not implemented yet — see [roadmap status](IMPLEMENTATION-ROADMAP.md) and [handoff](HANDOFF.md).

Three connected visual worlds:
1. **The Atlas:** geography, historical borders, routes, trade, migration, campaign context and troop formations.
2. **The Chronicle:** timelines, parallel developments, dynasties, causes, consequences, processes and historical change.
3. **The Living Archive:** everyday scenes, homes, workshops, objects, documents, food, occupations and material evidence.

This is an original Mazda visual language, not a copy of any history channel's scripts, maps, soldier artwork, compositions or thumbnails.

## Included now

- Optional selectable theme: `mazda-living-atlas`, preserving Mazda's charcoal/gold core brand and adding parchment, ink, rust, olive and sea tokens.
- Theme manifest registration.
- Visual-system specification, scene-data contract, development roadmap and AI coding-agent brief.
- Machine-readable contracts for proposed map data, timeline extensions, asset provenance, map calibration and period-specific unit packs.
- Example data distinguishing current templates from future proposals.

The theme is selected per project/video. It does not change the default theme or any existing video.

## Existing templates to reuse

`map_pin`, `map_dots`, `map_choropleth`, `flight_route`, `globe_spin`, `timeline`, `cycle_diagram`, `flowchart`, `mind_map`, `compare`, `docu_evidence`, `evidence_doc`, `layers`, `parallax_photo`, `image_full`, `photo_beat`.

Do not create a folder per visual mode. Only after a reuse audit and MVP gate, consider one consolidated `history_map` template with modes `establish/route/territory/network/campaign/battle`.

## Documents

- [Visual system specification](VISUAL-SYSTEM-SPEC.md)
- [Declarative scene-data contract](SCENE-DATA-CONTRACT.md)
- [Implementation roadmap](IMPLEMENTATION-ROADMAP.md)
- [AI coding-agent contract](AI-AUTHORING-PROMPT.md)
- [Progress / handoff report](HANDOFF.md)
- Engine code: `khordegir/history/` · built-in asset registry: `khordegir/assets/history/registry.json` · fixture: `examples/history-foundation/`
- Schemas: `schemas/`
- Examples: `examples/`
- Validation tool: `tools/validate_examples.py`

## Core rules

- `video.yaml` stays the only source of truth.
- Templates remain `schema.json + template.js`; themes remain `Stage.defineTheme`.
- AI writes declarative slide data, never per-episode code.
- Preview and export share the same Stage and deterministic seek path.
- Maps/soldiers/buildings/artefacts/documents are local, licensed, versioned and sourced assets.
- Historical uncertainty is explicit; no false precision in borders, routes, dates or troop counts.
- No runtime network, remote map tiles or external fonts.
- Preserve calm-edit, 16:9 / 30fps, SCAM safe zone and the existing MVP workflow.
- Extend templates before adding any new template. Every new template requires audit, schema, fixture, tests and preview/export parity.

## Select the theme

Choose **Mazda Podcast · Annotated Living Atlas** in the Studio theme picker, or set the project's existing theme field:

```yaml
theme: mazda-living-atlas
```

The theme provides palette, typography and motion profile. It does not itself implement geographical maps, soldiers or historical illustrations.

## Validation

Engine checks (no extra dependencies): `python3 -m khordegir lint <project>` validates the `history:` block, assets and theme before any render; `python3 -m khordegir history <project>` adds the reproducibility fingerprint; `python3 -m pytest tests/test_history_foundation.py tests/test_history_dates.py`. Dates/uncertainty: SCENE-DATA-CONTRACT §11.6.

Doc schemas: install validation dependencies and run `python tools/validate_examples.py`. The checks prove schema/example structure, not historical accuracy, local asset existence, rights, map calibration, registered template support or render parity.

**Implementation boundary:** the theme is included; historical map/battle renderers, period-specific asset packs, parallel timeline mode and AI scene-generation UI are planned, not implemented.
