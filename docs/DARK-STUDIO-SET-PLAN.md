# Dark studio set — plan & progress

Branch: `feature/dark-studio-set` (from master 168ae43, after PR #84 Presenter Studio).

**Owner's ask:** "Find a really great background that can be so much natural for this cutout. I want it to seem like
a dark natural studio that I'm recording in, not like a simple background removal that looks like a really shitty one."

Today Black / Neutral are flat procedural gradients: the presenter reads as pasted on (pale wall rim on the sweater,
no light relationship with the room, clean digital person on a noiseless field).

## Goal

A new **Dark studio** look (+ **Dark studio – warm lamp** and **Dark studio – cool** variants), the default background
for the full layout, that reads as a real dimly lit room the presenter is sitting in — in both the live engine
(`live_ui/presenter/cutout-gl.js`) and the export compositor (`khordegir/presenter_composite.py`).

## Decisions

1. **Background source: a real photographed room, CC0.** Poly Haven HDRI *Colorful Studio* (Sergej Majboroda,
   CC0 1.0, https://polyhaven.com/a/colorful_studio) — a dark-walled photo/lounge studio with practical lights
   (pendants, a floor lamp, a bar with Edison bulbs, charcoal brick, a plank wall with a plant). An HDRI is *real
   linear light*, so a lens blur done on it gives true bokeh discs from the practicals (an LDR jpeg cannot), and any
   view direction can be re-projected as a rectilinear 1920×1080 "lens" (~58° horizontal, a 35 mm-ish view).
   The 100 MB HDRI is **not committed**: `khordegir/presenter_plates.py` downloads it (SHA-256 pinned) and bakes
   `bg.jpg` + `set.json` per look; the baked plates are committed. Logged in `LICENSES` (img licences section).
2. **Three views of the same room** = three looks, each with its own key-light direction / colour in `set.json`:
   * `dark-studio` — charcoal brick + dark plaster wall, a floor lamp left: neutral-warm, key from the left.
   * `dark-studio-warm` — the bar wall with a row of warm Edison bulbs + a softly lit shelf: warm lamp bokeh.
   * `dark-studio-cool` — the plank wall with a plant, the window glow graded cool / blue hour.
3. **Optics:** expose down (−2…−3 EV) so the room is dim and the practicals stay bright, physically based disc
   lens blur (FFT, on linear HDR → real bokeh), extra blur toward the bottom (floor nearer the lens), filmic
   tone-map, gentle vignette baked in, fine grain baked in.
4. **Integration (so he does not look cut out)** — new `khordegir/presenter_integrate.py`, mirrored in the shader:
   * **inner-colour edge extension** (replaces / follows the un-mix on dark sets): edge pixels take the person's own
     colour from just inside the matte → no white-wall rim (metric: white-wall residue in the rim < 0.01), no dark
     line on dark hair (the un-mix clip), no pale fringe at the ear;
   * edge softening to the camera's blur level (no razor edge on a soft webcam picture);
   * **relight** from the set's practical: darker on the side away from the lamp (falloff), warm tint on the lamp
     side, soft set-coloured rim on the lamp-facing edge;
   * exposure / white balance / contrast match to the set (subject level below a white wall's, slightly lifted
     blacks like the plate);
   * **contact shadow + ambient occlusion** on the room near the shoulders/body (he blocks the room's light);
   * minimal set-coloured light wrap; **one grain over the whole frame** (person and room share the same noise);
   * very slow, very small background breathing (export + live), off by default except where calm.
5. **Default:** `channelDefaults.full` → `dark-studio`. `presenter_bg: dark-studio` / `set:dark-studio-warm` …
   work in video.yaml; aliases `dark studio`, `studio dark`, `warm lamp`, `cool studio`.

## Phases & progress

- [x] P0 — plan doc pushed
- [x] P1 — plate builder (`presenter_plates.py`): HDRI fetch, reprojection, lens blur, grade → 3 sets baked + licence log
- [x] P2 — integration functions (numpy) + export compositor wiring + presets (3 looks, default for full)
- [x] P3 — live path: cutout-gl.js (edge extension, falloff relight, AO, grain), presenter-core / camera panel / layer
- [x] P4 — tests (asset loading, relight / grain / shadow, edge residue on dark bg < 0.01, no regressions)
- [x] P5 — shots before/after for each look, honest comparison vs Black, iterate
- [x] P6 — docs (STUDIO-FEATURES.md Camera & cutout), PR → master, merge

## Commits

| Phase | Commit | What |
|---|---|---|
| P0 | 71f5d08 | plan |
| P1 | 2821f10 | plate builder + 3 baked plates + licence log |
| P3 | b0289aa | live path (cutout-gl.js engine-drawn room, edge guard, falloff) + layer + Camera panel |
| P4 | 5da50ea | tests: tests/test_presenter_dark_studio.py (18) |
| P5–P6 | (docs commit) | shots reviewed (outside the repo), STUDIO-FEATURES.md, PR |
| P2 | d0ed518 | integration (numpy) + export wiring + 3 looks, default for full; shipped missing set depth PNGs |

## Results

* White-wall rim residue on the dark set (real test frame, export path, `presenter_integrate.rim_residue`):
  Black (current) 0.0050 → Dark studio 0.0004, warm 0.0003, cool 0.0004. Synthetic worst case (matte tail spilled
  3 px onto the wall): naive 0.27 → < 0.01 (test).
* Shots (not committed): `/workspace/work/dark-studio/shots/` — `<look>-before-after.jpg`, `<look>-after.jpg`,
  `<look>-live.jpg`, `<look>-export-vs-live.jpg`, `compare-black-vs-dark-studio.jpg`.

## Decisions made on the way

* Occlusion only low on the body: a darkening round the head read as a dark aura (a cut-out tell), so it is gated to
  below ~40 % of the person's height.
* Wall choke uses the *local* wall colour next to the edge (the global wall fit was 0.15 off near the head).
* The live key's edge is hard (alpha 1 → 0 within one processing pixel), so the edge guard also works a thin band
  *inside* alpha 1, and the live edge softening is 1.2 processing px.
* Fixed on the way: the procedural sets' `mid.png` / `fg.png` depth layers were never committed (`*.png` in
  .gitignore) — Calm study / Library / Modern studio shipped without their props. Now shipped (gitignore exception).

## Next steps / left open

* Live: a chair back beside the shoulder is kept by the live key in the test harness (the key sees "not wall" and the
  mask fed there was MODNet's); the same on Black, i.e. pre-existing live behaviour, not new.
* The faint lighter rim on the outermost dark-hair pixels in the live preview is reduced, not gone (Export is clean).
* Dark studio main view keeps a muted magenta chair / beige sofa at the frame edges (real room); could be cropped by a
  different yaw if it distracts.

