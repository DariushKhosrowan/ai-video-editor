#!/usr/bin/env python3
"""Build the Phase 5.2 synthetic document fixture `assets/history/synthetic/trade-letter.svg` (deterministic).

A made-up merchant's note in French, written for the annotation tests and the `history-annotations` example: ruled
paper, five lines of text, a round seal and a margin note in a second ink. It is NOT a historical document: the text
was written by Khordegir Studio contributors (its transcription and English translation are editorial facts about
this fixture, not claims about the past). The glyphs are the bundled Inter outlines converted to SVG paths, so the
image never depends on system fonts.

    python3 docs/historical-visual-system/tools/build_annotation_fixture.py           # write
    python3 docs/historical-visual-system/tools/build_annotation_fixture.py --check   # exit 1 if out of date

Needs fontTools + brotli (to read the woff2 files). The geometry of each line (for the example's annotation boxes) is
printed in normalised image coordinates.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FONT = ROOT / "khordegir" / "fonts" / "Inter-400.woff2"
OUT = ROOT / "khordegir" / "assets" / "history" / "synthetic" / "trade-letter.svg"
W, H = 1200, 1500
LINES = [  # (text, x, baseline y, size)
    ("À Tabriz, le trois du mois.", 150, 350, 46),
    ("Reçu dix ballots de soie grège", 150, 470, 52),
    ("et deux caisses d'indigo.", 150, 590, 52),
    ("Payé quarante écus au chamelier.", 150, 710, 52),
    ("Le facteur", 640, 950, 46),
]
NOTE = ("vérifié", 960, 520, 40)   # margin note, second ink, rotated


def _glyph_paths(font, text, x, y, size):
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen
    gs = font.getGlyphSet()
    cmap = font.getBestCmap()
    upm = font["head"].unitsPerEm
    s = size / upm
    out = []
    pen_x = 0.0
    for ch in text:
        g = cmap.get(ord(ch))
        if g is None:
            continue
        sp = SVGPathPen(gs, lambda v: ("%.2f" % v).rstrip("0").rstrip("."))
        gs[g].draw(TransformPen(sp, (s, 0, 0, -s, x + pen_x * s, y)))
        d = sp.getCommands()
        if d:
            out.append(d)
        pen_x += font["hmtx"][g][0]
    return " ".join(out), pen_x * s


def build() -> str:
    from fontTools.ttLib import TTFont
    font = TTFont(str(FONT))
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
             f'<rect width="{W}" height="{H}" fill="#E9E1D2"/>',
             '<rect x="70" y="70" width="1060" height="1360" fill="#F1E6CF" stroke="#B9A57E" stroke-width="4"/>']
    for i in range(9):
        y = 358 + i * 120
        parts.append(f'<line x1="130" y1="{y}" x2="1070" y2="{y}" stroke="#D7C7A5" stroke-width="2"/>')
    geo = []
    for text, x, y, size in LINES:
        d, w = _glyph_paths(font, text, x, y, size)
        parts.append(f'<path d="{d}" fill="#3A3226"/>')
        geo.append((text, x, y - size * 0.78, w, size * 1.02))
    text, x, y, size = NOTE
    d, w = _glyph_paths(font, text, 0, 0, size)
    parts.append(f'<g transform="translate({x} {y}) rotate(-12)"><path d="{d}" fill="#8E3B2E"/></g>')
    parts.append('<circle cx="930" cy="1130" r="120" fill="#A0453A" opacity="0.88"/>')
    parts.append('<circle cx="930" cy="1130" r="96" fill="none" stroke="#F1E6CF" stroke-width="6"/>')
    for k in range(8):
        parts.append(f'<rect x="922" y="1052" width="16" height="16" fill="#F1E6CF" '
                     f'transform="rotate({k * 45} 930 1130)"/>')
    parts.append('<path d="M930 1085 L945 1115 L975 1130 L945 1145 L930 1175 L915 1145 L885 1130 L915 1115 Z" '
                 'fill="#F1E6CF"/>')
    parts.append("</svg>")
    build.geometry = geo
    return "\n".join(parts) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    svg = build()
    for text, x, y, w, h in build.geometry:
        print(f"{text!r}: box [{x / W:.4f}, {y / H:.4f}, {w / W:.4f}, {h / H:.4f}]")
    if a.check:
        cur = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if cur != svg:
            print("trade-letter.svg is out of date", file=sys.stderr)
            return 1
        return 0
    OUT.write_text(svg, encoding="utf-8")
    import hashlib
    print("sha256", hashlib.sha256(svg.encode("utf-8")).hexdigest())
    return 0


if __name__ == "__main__":
    sys.exit(main())
