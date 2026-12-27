#!/usr/bin/env python3
"""Developer tool: read the advance widths of the bundled Inter fonts (khordegir/fonts/Inter-400/600.woff2) into
khordegir/history/data/label-metrics.json, the table both label placers (history/labels.py and
stage/history-carto.js) measure text with. Needs fontTools + brotli at authoring time only; the Studio itself only
reads the JSON. Kerning is ignored (labels get a padding instead). Characters outside the fonts' cmap use
`fallback` (the mean advance of a–z), so a label in another script is measured, never skipped.

    python3 docs/historical-visual-system/tools/build_label_metrics.py
"""
import hashlib
import json
from pathlib import Path

from fontTools.ttLib import TTFont

STUDIO = Path(__file__).resolve().parents[3]
FONTS = STUDIO / "khordegir" / "fonts"
OUT = STUDIO / "khordegir" / "history" / "data" / "label-metrics.json"


def main():
    doc = {"font": "Inter", "kerning": "ignored", "weights": {}}
    for w in (400, 600):
        path = FONTS / f"Inter-{w}.woff2"
        f = TTFont(str(path))
        upm = f["head"].unitsPerEm
        cmap, hmtx = f.getBestCmap(), f["hmtx"]
        adv = {chr(cp): hmtx[g][0] for cp, g in sorted(cmap.items()) if cp >= 32 and cp != 127}
        lower = [adv[c] for c in "abcdefghijklmnopqrstuvwxyz"]
        doc["upm"] = upm
        doc["weights"][str(w)] = {"font_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                                  "fallback": round(sum(lower) / len(lower)), "advances": adv}
    OUT.write_text(json.dumps(doc, ensure_ascii=False, sort_keys=True, indent=0) + "\n", encoding="utf-8")
    print(OUT, OUT.stat().st_size)


if __name__ == "__main__":
    main()
