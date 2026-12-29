# AI Coding-Agent Contract — Historical Visual System

Use this prompt when implementing the historical visual system in Khordegir. You have repository access and must preserve the existing application; this is not a greenfield motion-graphics project.

## Read before editing

1. khordegir-studio/PRINCIPLES.md
2. khordegir-studio/ARCHITECTURE.md
3. this feature's README, visual specification, scene-data contract and implementation roadmap
4. exact existing template schemas and template.js files that may be extended
5. Stage, core.js, template-lib.js, viral-kit.js, current themes and map helpers
6. relevant tests and gallery fixtures

Verify current code and recent changes. Do not rely on this design document alone.

## Mandatory architecture rules

- video.yaml remains the only project source of truth.
- Templates remain schema.json + template.js; themes remain Stage.defineTheme semantic token files.
- Reuse the existing Stage and deterministic seek path. Never make a separate renderer.
- AI writes structured slide data, not episode-specific JS, CSS, HTML or Python.
- Preserve current slide fields, old videos and aliases.
- Extend existing map/timeline/diagram/evidence templates before adding folders.
- Never add one template per visual variant, era, country, unit, vehicle or animation effect.
- Do not add a new template folder until the MVP loop is verified and the template-count red line/current catalogue are reviewed.
- A consolidated history_map is the only likely new-template candidate, and only after a documented reuse audit.
- Regenerate generated indices with python -m khordegir index; verify regeneration is identical.
- Use current Stage/VK APIs and approved easing names. No Math.random, Date.now, requestAnimationFrame, CSS animation clocks, remote fetches or arbitrary expressions.
- Preview and export must use the same Stage and match at the same seek time.
- Respect calm profile, 8–14 second visual rhythm, gentle transitions, 16:9/30fps render, SCAM safe zone, resolution cap and ambient rules.
- No new cloud service, paid API, map-tile service, remote font or runtime network dependency.
- Review library licences before introducing any dependency. The repository's GSAP licensing note remains open; do not expand third-party use without checking it.

## Visual-system requirements

Use mazda-living-atlas as an optional theme. Keep official Mazda brand, logo and current default theme unchanged. The theme uses the existing token contract. Templates read semantic tokens, not hard-coded colours.

Maps must:
- have local, versioned assets;
- declare period, projection, coordinate system, extent and calibration;
- distinguish exact points from uncertain corridors/areas;
- use period-appropriate geography;
- label disputed/approximate routes and boundaries.

Unit/soldier visuals must:
- come from local registered period/culture packs;
- record period, region, role, equipment references, view, pose, source and licence;
- use stable anchors and documented facing convention;
- use formation glyphs at map scale, not fake individual-soldier simulation;
- distinguish factions by pattern/label as well as colour;
- express uncertain strengths as ranges or “estimates vary”.

Timelines must:
- support exact, approximate, disputed, range and unknown dates;
- identify calendar conventions;
- distinguish proportional from editorial spacing;
- support parallel lanes without implying simultaneity where dates are uncertain.

Evidence and reconstruction:
- never fabricate a source, quote, translation, collection attribution, accession number, date or licence;
- label reconstructions and store provenance;
- never present generated imagery as archival evidence.

## Implementation workflow

1. State the roadmap phase and acceptance criteria.
2. Audit current templates and identify exact reusable functions/gaps.
3. Propose the smallest change that satisfies acceptance criteria.
4. Implement schema first; add/update template only after schema and fixture design are clear.
5. Keep all data in video.yaml.
6. Add fixtures and tests for validation, cross-reference checks and deterministic seeking.
7. Render a gallery example in the real Stage; compare browser preview and MP4 frame.
8. Run relevant existing tests and lint.
9. Update roadmap status only for work actually completed.
10. Summarise changed files, tests, previews, compatibility and known gaps.

## Required response before coding

Report:
- phase being implemented;
- current templates inspected;
- why extending an existing template is or is not sufficient;
- whether a new template folder is proposed;
- unverified historical or licensing assumptions;
- exact test/preview evidence to be produced.

If the task asks only for planning or documentation, do not implement templates. Do not claim a visual is reproducible in Studio until its template, schema, asset resolver, preview and export path exist and have been tested.
