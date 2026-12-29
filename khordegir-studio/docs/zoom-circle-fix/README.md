# Zoom-to-detail: the ring now lands on the subject

**Bug:** the ring was drawn at hand-typed `focus: {x, y}` coordinates. The AI writing `video.yaml` never sees the
pictures (and the importer picked random points from 38/50/62 × 40/50/58), so rings circled empty walls and sky.
Portrait pictures were also mapped wrong: `focus` is % of the image, but the ring was drawn at % of the 16:9 frame
after the cover crop.

**Fix**
- `khordegir/focus.py` — offline, Pillow-only subject finder (colour distinctness × detail, light sources and their
  glow suppressed, mild centre prior). Cached per image in `<project>/.khordegir-cache/focus.json`.
- The project loader adds `_callout {x, y, r, ring}` (frame %) to every `zoom_to_detail` slide:
  - `focus: auto` (or no focus) → the detected subject, ring sized to it; no clear subject → push-in, no ring/arrow/pop.
  - typed `focus` → kept when it circles something; circling an empty area → moved to the subject (or no ring).
  - `focus_lock: true` → the typed point exactly.
- Image % → frame % mapping fixed for non-16:9 pictures.
- `viral_podcast` / `photo_beat` camera paths (`shot`) are **never** rewritten; lint only warns when a close push-in
  ends on an empty area.
- Master prompt, examples, importer and `tools/visual_density.py` now write `focus: auto`.
- The 5 Christmas/pyramid decks' callouts were re-aimed by looking at each picture (see `after.jpg`).

`before-typed-focus.jpg` = the old typed points on each picture; `after.jpg` = the real rendered frames now.
