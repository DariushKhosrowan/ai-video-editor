#!/usr/bin/env python3
"""Build khordegir/history/data/content-maps.json: a coarse "how busy is the picture here" grid for every still image
asset of the history registry (Phase 5.2, content-aware callout placement).

Annotation callouts and detail insets go on the paper around an evidence still first. When nothing there is free
(often at 9:16), they have to sit on the image itself; the placer (history/annotate.py and its JS twin in
templates/history_evidence/template.js) then takes the place that covers the least image content, measured with this
grid. The grid is DATA, generated once at authoring time and checked in, so the Studio never rasterises anything to
place a label and Python and JS read the same integers (bit-identical plans).

Grid: ``cols`` = 32 columns over the image width, ``rows`` = round(32 × height / width); each cell 0 (flat paper /
sky) … 9 (dense detail: text, figures, edges). Measure, on the image rasterised by Chromium at 10 px per cell, white
behind transparency: per cell, the mean absolute luminance gradient (x + y) and the luminance standard deviation;
busy = min(9, floor(9 × min(1, grad / 24 + std / 64))). Each entry records the asset's sha256: a map whose asset
changed is ignored by the placer (and linted), so a stale map can never steer placement.

    python3 docs/historical-visual-system/tools/build_content_maps.py           # write
    python3 docs/historical-visual-system/tools/build_content_maps.py --check   # exit 1 if a map is missing / stale
    python3 docs/historical-visual-system/tools/build_content_maps.py --show illus.synthetic.letter

Needs Playwright Chromium (authoring time only).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[3]
REGISTRY = STUDIO / "khordegir" / "assets" / "history" / "registry.json"
ASSETS = REGISTRY.parent
OUT = STUDIO / "khordegir" / "history" / "data" / "content-maps.json"
COLS = 32
CELL_PX = 10
KINDS = ("illustration", "photo", "document", "image", "scan")   # still images a history_evidence slide can show
FORMATS = ("svg", "png", "jpg", "jpeg", "webp")
GRAD_FULL = 24.0
STD_FULL = 64.0

JS = """async ([src, w, h]) => {
  const img = new Image();
  img.src = src;
  await img.decode();
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  const g = c.getContext('2d');
  g.fillStyle = '#fff'; g.fillRect(0, 0, w, h);
  g.drawImage(img, 0, 0, w, h);
  const d = g.getImageData(0, 0, w, h).data;
  const out = new Array(w * h);
  for (let i = 0; i < w * h; i++) out[i] = Math.round(0.2126 * d[4 * i] + 0.7152 * d[4 * i + 1] + 0.0722 * d[4 * i + 2]);
  return out;
}"""


def stills():
    reg = json.loads(REGISTRY.read_text(encoding="utf-8"))
    for a in reg["assets"]:
        if a.get("kind") in KINDS and str(a.get("format", "")).lower() in FORMATS and a.get("file") \
                and isinstance(a.get("dimensions"), list) and len(a["dimensions"]) == 2:
            yield a


def grid_of(lum, cols, rows):
    w, h = cols * CELL_PX, rows * CELL_PX
    out = []
    for r in range(rows):
        line = ""
        for c in range(cols):
            n = 0
            s = s2 = gsum = 0.0
            for y in range(r * CELL_PX, (r + 1) * CELL_PX):
                for x in range(c * CELL_PX, (c + 1) * CELL_PX):
                    v = lum[y * w + x]
                    s += v
                    s2 += v * v
                    n += 1
                    if x + 1 < w:
                        gsum += abs(lum[y * w + x + 1] - v)
                    if y + 1 < h:
                        gsum += abs(lum[(y + 1) * w + x] - v)
            mean = s / n
            std = math.sqrt(max(0.0, s2 / n - mean * mean))
            busy = min(1.0, gsum / n / GRAD_FULL + std / STD_FULL)
            line += str(min(9, int(math.floor(9 * busy))))
        out.append(line)
    return out


def build():
    from playwright.sync_api import sync_playwright
    sys.path.insert(0, str(STUDIO))
    from khordegir.browser import launch_chromium
    maps = {}
    with sync_playwright() as p:
        b = launch_chromium(p)
        page = b.new_page()
        page.goto("about:blank")
        for a in stills():
            dw, dh = a["dimensions"]
            cols = COLS
            rows = max(1, int(math.floor(COLS * dh / dw + 0.5)))
            path = ASSETS / a["file"]
            mime = "image/svg+xml" if a["format"] == "svg" else "image/" + ("jpeg" if a["format"] in ("jpg", "jpeg") else a["format"])
            import base64
            src = "data:%s;base64,%s" % (mime, base64.b64encode(path.read_bytes()).decode())
            lum = page.evaluate(JS, [src, cols * CELL_PX, rows * CELL_PX])
            maps[a["id"]] = {"sha256": a["sha256"], "cols": cols, "rows": rows, "cells": grid_of(lum, cols, rows)}
        b.close()
    return {"about": "Phase 5.2 content maps (tools/build_content_maps.py): per still image asset, a cols × rows grid of "
                     "image busyness 0..9, row by row; the annotation placer covers the least content.",
            "cols": COLS, "scale": 9, "maps": maps}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--show")
    args = ap.parse_args()
    doc = build()
    text = json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
    if args.show:
        print("\n".join(doc["maps"][args.show]["cells"]))
        return 0
    if args.check:
        cur = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if cur != text:
            print(f"{OUT} is out of date — run {Path(__file__).name}", file=sys.stderr)
            return 1
        print("content maps current")
        return 0
    OUT.write_text(text, encoding="utf-8")
    print(OUT, len(doc["maps"]), "maps")
    return 0


if __name__ == "__main__":
    sys.exit(main())
