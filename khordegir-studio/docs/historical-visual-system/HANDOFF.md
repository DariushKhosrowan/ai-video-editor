# Historical Documentary Visual System — Progress & Handoff

Read this first in every new session, then verify it against `git log` and the code (never trust it blindly).
Branch: `feat/historical-visual-system-spec-v1` · target `master` (never merge without the owner's explicit approval).
Phase plan and status table: [IMPLEMENTATION-ROADMAP.md](IMPLEMENTATION-ROADMAP.md) (top section).

---

## Checkpoint: Phase 1.2 — Historical dates & uncertainty model (2026-12-27)

Commit `feat(history): add historical dates and uncertainty model` on branch `feat/history-1.2-dates` (from
`feat/historical-visual-system-spec-v1` @ `b9e01a1`). Built in parallel with Phase 1.3 (sibling branch
`feat/history-1.3-stage`); the owner's main agent merges both into the feature branch — not merged, no PR from here.

### 1. Implemented
| File | What |
|---|---|
| `khordegir/history/dates.py` (new) | `HistDate` / `DateRange`, parse (strings, numbers, mappings, PyYAML dates) + canonical format/data, astronomical sort key (1 BCE = 0), bounds per precision, leap rules per written calendar, `order_relation` (ok / reversed / uncertain). No calendar conversion, no clock, stdlib only |
| `khordegir/history/contract.py` | `CONTRACT_VERSION` `1.1.0`; `chronology` collection; scene `period`, `chronology_order`; `territories[].date`; `DATE_FIELDS`, `CHRONOLOGY_ORDERS`, `FIELD_SINCE` (1.1 fields refused in 1.0 data), `EDITORIAL_SOURCE_TYPES`, `DISPUTED_MIN_SOURCES`. `ENGINE_VERSION` untouched (1.3 owns that bump) |
| `khordegir/history/validate.py` | date parsing errors, period/label consistency, chronology order, certainty ↔ sources, contract-minor field gate, `sources[].year`; `SceneContext` carries source types/supports + declared contract; `history_scene_slides` / `scene_of` helpers |
| `khordegir/history/coverage.py` (new) | per-claim source-coverage report |
| `khordegir/history/__init__.py`, `khordegir/cli.py` | `source_coverage` in `history --json`; summary line in text mode |
| `tests/test_history_dates.py` (new) | 166 tests: year 0, BCE ordering, circa/decade/century bounds, calendars, ranges, round trip, errors, scene/lint/CLI/coverage |
| `tests/test_history_foundation.py` | CLI test reads the contract version from `contract.py` instead of a literal |
| docs | SCENE-DATA-CONTRACT §11 → HSD 1.1.0, new §11.6 dates, §11.7 coverage; roadmap 1.2 row + acceptance; README; new `schemas/historical-date.schema.json`; `tools/validate_examples.py` checks it against `dates.to_data` |

The fixture `examples/history-foundation` still declares `hsd/1.0.0` on purpose: it proves 1.0 projects load unchanged.

### 2. Verification (in `khordegir-studio/`)
- `python3 -m pytest -q tests/test_history_foundation.py tests/test_history_dates.py tests/test_news_history_kit.py` → all pass (88 + 166 + 22)
- `python3 docs/historical-visual-system/tools/validate_examples.py` → all checks pass (incl. historical-date schema)
- `python3 -m khordegir lint examples/history-foundation` → 0 errors, 0 warnings
- `python3 -m khordegir history examples/history-foundation --json` → contract `hsd/1.1.0`, `source_coverage` (0 scenes)
- Only `examples/history-foundation` has a `history:` block and no registered template declares `history_scene`, so no
  other project's lint output changes.

### 3. Known issues / decisions
- Calendars other than Julian/Gregorian (Solar Hijri, Islamic, Hebrew, regnal years) are **rejected**, not misread;
  they need their own era vocabulary (future minor).
- `circa` has no numeric width; ordering involving a compared circa endpoint is only a WARN.
- A bare year is CE (`1066`); negative years are refused. Decades/centuries are stored by their first year.
- The certainty ↔ sources rules are WARNs (not ERRORs) so existing 1.0 data with editorial-note sources keeps passing.
- Merge note: roadmap table rows 1.2/1.3 and the top of this file are adjacent to Phase 1.3's edits — expect a trivial
  text conflict when merging both branches.

### 4. Next
Phase 1.3 (in progress on its own branch), then Phase 2 (cartographic engine) — the first `history_scene` template;
Phase 4's timeline engine renders `chronology` (lanes, ranges, uncertain ends) from this model.

---

## Checkpoint: Phase 1.1 — Deterministic scene foundation (2026-12-27)

The checkpoint commit is the one that adds this file section: `feat(history): establish deterministic scene foundation`
(`git log --oneline -- khordegir-studio/khordegir/history`).

### 1. Completed
Phase **1.1** of the brief's Phase 1 (Architecture & foundation). Phase 1 was split into 1.1 / 1.2 / 1.3 because
the whole phase does not fit one verified session (see roadmap).

### 2. What was verified before starting
- PR #76 (spec, `mazda-living-atlas` theme, proposal schemas, examples, `tools/validate_examples.py`) was already
  merged into master (merge `ee6cc52`). The branch was fast-forwarded to `origin/master`; no history rewritten.
- Only the spec/theme existed. No historical engine code, no tests, no registry, no validation in the Studio.
- `tools/validate_examples.py` **failed** on the merged spec (map-asset example had `source_refs`/`notes` that the
  schema forbade) — fixed in this checkpoint.
- Real architecture (unchanged): `video.yaml` → `project.py` → one Chromium Stage (`stage/stage.html`, `core.js`,
  paused GSAP timelines, `Stage.seek(i/fps)`) for both editor preview and `render.py` export → ffmpeg.
  Themes = `themes/*.js` calling `Stage.defineTheme`, listed in `themes/_list.js` by `python3 -m khordegir index`.
  Templates = `templates/<name>/schema.json + template.js` (172 folders today). `lint.lint_video` is the pre-render
  gate (`cli._lint_gate` before build/render) and the Studio's "Lint deck" tool runs `khordegir lint`.

### 3. Implemented (all in the real app, no parallel prototype)
| File | What |
|---|---|
| `khordegir/history/contract.py` | HSD contract `1.0.0`, registry format `1.0.0`, engine `1.1.0`; semver compatibility rule; slug id rule; certainty, actions, easing tokens (→ GSAP names), source types, asset kinds/formats/rights/reconstruction vocabularies; `ATLAS_TOKENS` (explicit defaults = living-atlas values); table-driven scene collections (`places, routes, territories, edges, events`) |
| `khordegir/history/determinism.py` | canonical JSON + sha256 fingerprint; `hash32`/`mulberry32`/`rng_for` bit-identical to `stage/fx.js`; `seed_key(project, slide, seed, element)` |
| `khordegir/history/registry.py` | asset registry loader/merger/resolver: local relative paths only, file must exist, sha256 pinned, licence/rights/reconstruction rules, no id override, exact resolution with hint (never substitution), sorted output |
| `khordegir/history/themes.py` | registered themes as the Stage sees them (name, version, sha256, atlas tokens); `_list.js` freshness check |
| `khordegir/history/validate.py` | `theme_issues` (every project: unknown theme = ERROR instead of silent khordegir-dark fallback; `random` = WARN), `project_issues` (`history:` block), `validate_scene` (semantic scene rules), `slide_scene_issues` (lint hook for templates whose schema has `"history_scene": true`) |
| `khordegir/history/__init__.py` | `project_report` → fingerprint of contract + engine + theme sha + asset shas + parsed video.yaml |
| `khordegir/lint.py` | calls the three history checks at the end of `lint_video` |
| `khordegir/cli.py` | `python3 -m khordegir history <project> [--json] [--expect SHA]` |
| `khordegir/themes/mazda-living-atlas.js` | `version: "1.0.0"` (no visual change) |
| `khordegir/assets/history/registry.json`, `.../synthetic/open-valley.svg` | built-in registry + one synthetic hand-written SVG base map (MIT, `rights_status: synthetic`) |
| `examples/history-foundation/video.yaml` | fixture project (synthetic, existing templates, `history:` block) |
| `tests/test_history_foundation.py` | 88 tests |
| docs | `SCENE-DATA-CONTRACT.md` §11 (implemented contract) + theme row fix; `IMPLEMENTATION-ROADMAP.md` status; `README.md`; `schemas/asset-registry.schema.json` (now the real registry file format), new `schemas/history-project.schema.json`, `schemas/map-asset.schema.json` fix; `examples/asset-registry.example.json`; slide-level `theme:` removed from example fragments; `tools/validate_examples.py` also validates the real registry and fixture |

No AI image generation anywhere; the only image asset is hand-written SVG geometry.

### 4. Verification (commands run in `khordegir-studio/`)
- `python3 -m pytest -q tests/test_history_foundation.py` → **88 passed**
- `python3 -m khordegir lint examples/history-foundation` → `lint: 0 error(s), 0 warning(s), 0 info`
- `python3 -m khordegir history examples/history-foundation` → contract hsd/1.0.0, theme mazda-living-atlas 1.0.0,
  asset `map.synthetic.open_valley`, 0 errors, stable fingerprint (also asserted twice-equal in tests)
- `python3 docs/historical-visual-system/tools/validate_examples.py` (needs `jsonschema`) → all checks pass
- theme/history checks over all 59 checked-in `videos/*/video.yaml` + `examples/*/video.yaml` → no new issues
- `python3 -m khordegir catalog --check` → `viral-v2: lock OK` (no locked engine file touched)
- full suite `python3 -m pytest -q tests` (2 CPU sandbox, ~15 min) → **982 passed, 145 skipped, 4 failed**. The 4
  failures fail identically on the untouched base (`git stash -u` run), so they are pre-existing and unrelated:
  `test_export_errors_visible::…progress_event_gets_it_in_the_log` (sandbox `nice` permission),
  `test_export_provenance::test_crisp_cache_is_per_project_with_identical_take_names`,
  `test_playlists_publish::test_channel_yaml_defaults_and_rules_in_sync_with_principles` (PRINCIPLES.md out of sync
  with channel.yaml on master), `test_podcast_sound::test_room_tone_profile_lowers_the_noise_and_keeps_sync`.
  Browser/Playwright tests are skipped here (Playwright not installed in the sandbox).

### 5. Not completed in Phase 1 (next sub-phases)
- **1.2** dates & uncertainty: BCE/CE, approximate, ranges, calendars without implicit conversion; date validation;
  timeline-consistency (start ≤ end, ordering); per-claim source coverage report.
- **1.3** Stage side: `stage/history-core.js` (contract constants, normalised → stage transform, easing tokens,
  seeded RNG via `Stage.fx.rngFor`), Python↔JS parity tests, and one real preview + export smoke render.
- No historical data is rendered yet; `validate_scene` runs only for templates flagged `history_scene` (none exist).

### 6. Known issues (found, not changed — outside 1.1 scope)
- `theme: random` is resolved only by the editor (`editor.js resolvedThemeName`); `render.py` passes `"random"` to
  `Stage.useTheme`, which falls back to `khordegir-dark` → preview/export mismatch. Lint now WARNs; the fix belongs
  in `project.py` (resolve once, seeded) — candidate for Phase 7/8.
- A slide-level `theme:` is ignored by export (render passes the project theme) and lint reports it as unknown field.
- `PRINCIPLES.md` red line "~30 template folders" is already far exceeded (172). Phase 2 should still add at most
  one consolidated `history_map` template (owner rule in the roadmap) and must not add a folder per mode.
- GSAP licence warning in PRINCIPLES.md remains open.
- `tools/validate_examples.py` needs `jsonschema` (not a Studio dependency); the engine itself needs only PyYAML.

### 7. Next assignment
**Phase 1.2 — historical dates & uncertainty model.** First task: add `khordegir/history/dates.py` with a
structured date value (`{year: int, era: BCE|CE, precision: exact|year|decade|century|approximate, calendar:
"proleptic_gregorian"|"julian"|…}`, ranges `{start, end}`) as contract `hsd/1.1` (minor bump, backward compatible),
with an astronomical-year ordering key and tests for year 0 handling and BCE ordering; then wire date checks into
`validate_scene` (territory `date_label` + new machine dates) and `source_issues`.

### 8. Instructions for the next session
1. `git fetch origin && git checkout feat/historical-visual-system-spec-v1 && git pull --ff-only`; check
   `git log --oneline origin/master..HEAD` and the open PR "Historical documentary visual system (phased)".
2. Read this file, the roadmap status table, SCENE-DATA-CONTRACT §11.
3. Run `python3 -m pytest -q tests/test_history_foundation.py` and `python3 -m khordegir lint examples/history-foundation`.
4. Extend `contract.py` first (single source of vocabularies), then `validate.py`; keep everything table-driven.
   Bump `CONTRACT_VERSION` minor for additive fields, `ENGINE_VERSION` for any output-affecting change.
5. New assets: add to `khordegir/assets/history/registry.json` with sha256 (`sha256sum file`), licence, rights and
   reconstruction status. Never AI-generated images; never remote URLs at render time.
6. Do one sub-phase, test, update roadmap + this file, commit, push, verify with `git ls-remote`, update the PR, STOP.
