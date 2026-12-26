# Visual System Specification — The Annotated Living Atlas

## 1. Creative brief

Build an original visual language for Mazda Podcast: calm, human-centred historical documentaries with a recognisable illustrated-atlas / evidence-archive identity.

A scene should feel like a page from a carefully researched historical atlas gently animated by a documentary editor. It should be informative without feeling like a strategy game, news dashboard or generic AI infographic.

**Audience promise:** see where events happened, understand when they happened, discover how societies worked, and imagine ordinary human experiences—without pretending uncertain reconstructions are facts.

### Three visual worlds

| World | Explains | Typical scenes |
|---|---|---|
| The Atlas | Where | Maps, borders, routes, trade, migration, campaign geography, settlement locations |
| The Chronicle | When / how change happened | Timelines, dynasties, simultaneous events, processes, before/after |
| The Living Archive | Who / what / how people lived | Homes, workshops, objects, documents, food, occupations, evidence |

All three share typography, palette, annotation style, source labels and motion personality.

## 2. Reference analysis, not imitation

Study these general production mechanisms:

- Kings and Generals / HistoryMarche: map orientation, force identity, tactical phases, movement paths and battlefield context.
- History on Maps / House of History: geography and temporal change made legible through map states and sourced layers.
- History Atlas: archival images, artefacts, manuscripts, maps and restrained editorial motion.
- History with Dave: repeatable illustrated-world consistency across periods and subjects.

Do not copy their scripts, compositions, maps, icons, soldier art, thumbnail layouts, transitions, chapter order or distinctive style. Competitor research identifies explanatory needs and audience demand; it is not a production blueprint.

## 3. Mazda visual signature

### 3.1 Stage and composition

- Keep Mazda's charcoal + antique-gold brand and existing channel logo.
- Use warm parchment and ink as the map/evidence surface, not as a compulsory full-screen background for every shot.
- Historical maps may appear as a centred parchment board on a quiet charcoal stage. Illustrated life scenes may fill the frame. Authentic archival imagery should retain its real appearance except for restrained grading required by the calm edit.
- Paper grain is subtle and static. No flickering texture, noisy dust or excessive vignette.
- Each scene has one visual question and one primary focal point.

### 3.2 Semantic palette

Templates must read theme tokens, never scatter hex values through code.

| Token | Value | Meaning |
|---|---|---|
| bg | #0A0E15 | Mazda charcoal stage |
| surface | #171E29 | Dark panel |
| text | #F5F0E7 | Warm light text |
| muted | #B1A995 | Secondary labels |
| accent | #D4A52A | Antique-gold emphasis |
| atlasPaper | #E9E1D2 | Map/document surface |
| atlasPaperDeep | #D8CBB6 | Inset / raised paper |
| atlasInk | #292923 | Map linework and dark labels |
| atlasInkSoft | #5D5A50 | Secondary map labels |
| atlasRust | #965447 | Primary route / historical emphasis |
| atlasSea | #607A83 | Water / secondary route |
| atlasOlive | #788064 | Land / agriculture / secondary group |
| atlasGold | #B99A61 | Artefact detail / date |
| atlasLine | #8A8173 | Borders / annotation rules |
| atlasUncertain | #858174 | Uncertain or approximate geography |

Use no more than two high-emphasis colours in a single non-multivariate scene. Colour never carries meaning alone: pair it with a label, pattern, line type, shape or icon. Faction colours communicate identity, never good/evil.

### 3.3 Typography

Use the current bundled fonts and font-loading path. Do not introduce remote fonts.

- Display serif or restrained editorial display face for title/date moments.
- Existing readable sans-serif for body and labels.
- Tabular numerals for years and quantities.
- Short map labels; sentence-length explanations belong in narration or a separate evidence card.
- Avoid distressed body fonts, curved labels and dense all-caps.

1080p starting sizes: display 72–80 px; H1 48–56 px; H2 36–42 px; body 29–33 px; map labels 21–25 px; source captions 18–21 px. Respect current SCAM layout and safe zones.

### 3.4 Shape and line language

- Map borders: thin and continuous for well-established boundaries; dashed for disputed/approximate boundaries.
- Routes: ink or rust line with small directional cue; corridor shading where exact route is unknown.
- Callouts: fine leader line, small anchor dot, short label; avoid oversized cards on the map.
- Units: simplified, period-specific glyphs; faction identity by banner/outline/pattern, not arbitrary clothing recolour.
- Dates: large but not theatrical; a small date rail may persist across a sequence.
- Sources: unobtrusive readable note, with full references in the episode research audit/description.

### 3.5 Scene density

- One dominant explanation per scene.
- One main focal point and normally no more than three secondary labels visible at once.
- Use a legend only when multiple symbol meanings appear.
- Split complex maps into stages rather than shrinking labels.
- End with a calm readable hold after the key reveal.
- Never add decorative motion that competes with narration.

## 4. Motion grammar

Historical explainers inherit the existing calm edit: an approximately 8–14 second visual rhythm, slow eased camera movement, gentle transitions and ambient scene life.

Allowed reusable movement primitives:
- slow camera push/pull;
- limited pan or map traverse;
- draw-on for routes and borders;
- place/fade for markers;
- fill/wipe for region-state changes;
- small weighted settle for a pin or unit group;
- gentle cross-dissolve between map states;
- reveal/highlight for evidence annotations;
- quiet match-cut from a map/diagram into a living-scene illustration.

Avoid bounce-heavy pin effects, slot-machine counters, rapid zooms, game HUDs, combat simulation, whip pans, glowing neon routes, explosive territorial fills and perpetual motion.

All animation must be a pure function of timeline seek time. No CSS keyframe clock, requestAnimationFrame, Date.now, Math.random, network load or real-time simulation. Variation uses a stable slide seed. Preview and export must match.

## 5. Scene library and reusable jobs

These are scene jobs, not instructions to create one folder per row.

| Scene job | First choice in current Studio | Reuse / extension plan |
|---|---|---|
| Establish a place / region | map_pin, globe_spin | Calibrated map asset + short label. |
| Multiple places | map_dots | Period label, uncertainty style and source refs. |
| Journey / route | flight_route | Reuse route/stop visual language; corridors and cue data. |
| Historical data by region | map_choropleth | Add period boundaries and provenance before old-geography use. |
| Border / empire over time | map_choropleth or compare | Reusable state snapshots; only add mode if needed. |
| Battle / army formation | No exact current template identified | Candidate mode in one consolidated history_map after MVP/architecture gate. |
| Single / parallel chronology | timeline | Extend for lanes, ranges, certainty and scale mode. |
| Trade / movement network | map_dots, flight_route, mind_map | Add connected-edge data to shared map helper. |
| Seasonal / daily cycle | cycle_diagram | Reuse stages, order, images and narration cues. |
| Cause / process / institution | flowchart, mind_map, pyramid_hierarchy | Reuse editable nodes and edges. |
| Building / room / ship | layers, parallax_photo, compare | Layered cutaway or floor-plan image with evidence labels. |
| Artefact / document | docu_evidence, evidence_doc, passage_highlight | Object zoom, annotation points, provenance. |
| Everyday moment | image_full, parallax_photo, photo_beat, layers | Reuse approved scene/character/prop kits. |
| Before / after | compare | Matched view, scale, period label and sources. |

## 6. Historical map design

### Layer stack

1. paper / neutral field;
2. water / sea;
3. land / terrain / relief;
4. coastlines, rivers, mountains;
5. period-specific regions and boundaries;
6. roads, routes, corridors and frontiers;
7. settlements, ports and forts;
8. event markers / army symbols;
9. labels, callouts and legend;
10. date, source and uncertainty indicator.

Every layer has an ID, period, z-order, style token, local asset or geometry reference, confidence and source references.

### Coordinate rules

- Geographic source data may be WGS84 [longitude, latitude].
- Render coordinates are normalised map-viewBox points [x,y] in the range 0–1, origin top-left.
- A map manifest declares source coordinate system, projection, extent, calibration method and render-space mapping.
- Image-based maps need documented calibration points; no visual guesswork.
- Never use contemporary country borders as a substitute for historical boundaries.
- An approximate route is a corridor, not an exact road. A disputed boundary is dashed/shaded, not precise.
- Runtime map tiles and remote APIs are forbidden. Resolve all map data locally before rendering.

### Route grammar

- Solid line: broadly attested route.
- Dashed line: uncertain or alternative path.
- Shaded corridor: route zone rather than exact path.
- Nodes: start, stop, destination, optional date/dwell label.
- Motion: line draws in narration order; marker moves only if useful; every stop is held long enough to understand.
- Marker animation does not imply exact speed or a day-by-day itinerary.

## 7. Soldiers, fleets and formations

Build one versioned asset pack per period/culture/region/role, not a generic “medieval army” collection.

Minimum reusable roles: infantry, ranged infantry, light cavalry, heavy cavalry, commander/standard bearer, support/baggage, siege and naval.

Every asset records:
- stable ID and local file;
- period range, culture and region;
- unit role and equipment note;
- top-down / side / front view availability;
- supported poses (idle, march, defend, aim, ride, carry, work, sail, siege);
- normalised anchor and facing convention;
- source / reconstruction basis;
- licence and rights status.

### Formation presets

line, column, block, wedge, shieldwall, skirmish, crescent, screen, camp, ship_line, siege_line.

These are layout primitives, not historical facts. The scene must source whether a named formation was used in that battle/period.

### Scale and movement

- Strategic view: unit blocks/arrows/fronts/regions, never individual-soldier simulation.
- Tactical detail: limited symbolic formations; use a clear scale legend.
- A token normally represents a force/unit group, not one exact soldier.
- Allowed moves: deploy, advance, hold, turn, wheel, flank, withdraw, retreat, pursue, encircle, cross, embark, disembark, breach, rally.
- Interpolate only the declared start/end/path. No physics engine or invented combat micro-movement.
- If troop totals are disputed, show a sourced range or “estimates vary”.

### Historical safeguards

No gore. No fantasy armour. No modern flags for earlier polities. Do not conflate states, dynasties, ethnicities, religions and modern nations. Faction colours communicate identity only.

## 8. Timeline and systems diagrams

Extend the existing timeline template rather than replace it.

Modes:
- single: one chronology;
- parallel: two to four lanes, events and optional date-range bars;
- ranges: uncertain start/end ranges or overlapping reigns/phases.

Every event may include display label, machine date (if known), calendar, exact/approximate/disputed/range/unknown certainty and sources.

Scale modes:
- proportional: visual spacing represents duration/time interval;
- editorial: event order matters, but spacing is adjusted for readability. Label it editorial if viewers might assume proportional spacing.

Cycle, flow and social-system diagrams reuse current templates. Keep one clear flow direction, consistent node grammar and short labels.

## 9. Living Archive and evidence treatment

Prefer primary-source photographs, museum records, excavation photos, manuscripts, maps and public-domain/CC material when they illuminate the claim. Use original illustrations for scenes that cannot be photographed.

Every asset records creator, rights holder where known, licence, source URL/collection record, access date, local file, hash on ingest, period/cultural attribution and whether it is authentic, replica, restoration or illustration.

An AI reconstruction must not masquerade as an archival photo. Mark it as an illustration/reconstruction in the asset record and, where ambiguity is possible, on screen. Never invent a document, quote, inscription, object attribution or museum accession number.

## 10. Theme implementation

The optional theme file is khordegir/themes/mazda-living-atlas.js. It:
- calls the existing Stage.defineTheme contract;
- retains Mazda's official channel/handle/logo and charcoal/gold core brand;
- defines atlas paper/ink/rust/olive/sea semantic tokens;
- uses the existing theme typography/motion/FX/clip/layout contract;
- introduces no external assets, libraries, fonts or runtime network needs;
- does not change the default theme for existing videos.

Templates must consume current theme tokens (A.th.colors / supported theme API) rather than embed palette values. The theme is a visual profile, not a substitute for historical data or a scene renderer.
