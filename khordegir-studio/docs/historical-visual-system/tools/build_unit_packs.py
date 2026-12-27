#!/usr/bin/env python3
"""Build the two built-in unit packs (Phase 3.1) — procedural, hand-written vector symbols, no images.

    python3 docs/historical-visual-system/tools/build_unit_packs.py            # write the packs, print sha256
    python3 docs/historical-visual-system/tools/build_unit_packs.py --check    # exit 1 when a file is stale

Writes khordegir/assets/history/units/{app6-neutral,classical-achaemenid-greek}.json. The output is byte-for-byte
deterministic (sorted keys, fixed number formatting), so the sha256 pinned in khordegir/assets/history/registry.json
is reproducible; tests/test_history_units.py rebuilds the packs and compares.

Every symbol is a list of primitive shapes ({el: path|circle|ellipse|rect|line|polyline|polygon, geometry,
fill/stroke paint, width}) — never raw SVG text, never an embedded or external image. Paints are roles the Stage
resolves from atlas tokens at draw time: ink (atlasInk), paper (atlasPaperLight), side (the side's colour token),
side_soft (the side colour, translucent), none.

Both packs are synthetic work of this repository (MIT, see LICENSE):
* units.app6.neutral — NATO APP-6-*inspired* neutral symbology: one rectangular frame for every side (no
  friend/hostile frame shapes: a historical side is never "the enemy"), simple type glyphs. Not an APP-6 implementation.
* units.classical.achaemenid_greek — illustrative Classical-era silhouettes for c. 550–300 BCE Greek, Macedonian and
  Achaemenid armies: generic roles (shield infantry, archer, horseman, scythed chariot, trireme …), deliberately
  simplified, never a depiction of a specific army's equipment, never archival evidence.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[3]
OUT = STUDIO / "khordegir" / "assets" / "history" / "units"
PACK_FORMAT = "1.0.0"


# ------------------------------------------------------------------------------------------- shape helpers
def path(d, fill="none", stroke="ink", width=2.5):
    return {"el": "path", "d": d, "fill": fill, "stroke": stroke, "width": width}


def line(x1, y1, x2, y2, stroke="ink", width=2.5):
    return {"el": "line", "x1": x1, "y1": y1, "x2": x2, "y2": y2, "fill": "none", "stroke": stroke, "width": width}


def circle(cx, cy, r, fill="none", stroke="ink", width=2.5):
    return {"el": "circle", "cx": cx, "cy": cy, "r": r, "fill": fill, "stroke": stroke, "width": width}


def ellipse(cx, cy, rx, ry, fill="none", stroke="ink", width=2.5):
    return {"el": "ellipse", "cx": cx, "cy": cy, "rx": rx, "ry": ry, "fill": fill, "stroke": stroke, "width": width}


def rect(x, y, w, h, fill="none", stroke="ink", width=2.5):
    return {"el": "rect", "x": x, "y": y, "width": w, "height": h, "fill": fill, "stroke": stroke, "width_": width}


def poly(points, fill="ink", stroke="none", width=0):
    return {"el": "polygon", "points": points, "fill": fill, "stroke": stroke, "width": width}


def _fix(sh):
    # rect uses "width" for its geometry; its stroke width is stored as "stroke_width" (renamed here)
    if sh["el"] == "rect":
        sh = dict(sh)
        sh["stroke_width"] = sh.pop("width_")
    elif "width" in sh:
        sh = dict(sh)
        sh["stroke_width"] = sh.pop("width")
    return sh


COMMON = {
    "pack_format": PACK_FORMAT,
    "version": "1.0.0",
    "license": "MIT (repository LICENSE); synthetic vector work of Khordegir Studio contributors, no third-party content",
    "creator": "Khordegir Studio contributors (procedural vector symbols, docs/historical-visual-system/tools/build_unit_packs.py)",
    "rights_status": "synthetic",
}
LABELS = {
    "infantry_heavy": "Heavy infantry", "infantry_light": "Light infantry", "archers": "Archers", "slingers": "Slingers",
    "cavalry_heavy": "Heavy cavalry", "cavalry_light": "Light cavalry", "horse_archers": "Horse archers",
    "chariots": "Chariots", "elephants": "War elephants", "siege": "Siege train", "ships": "Ships",
    "commander": "Commander / standard", "camp": "Camp", "baggage": "Baggage train",
}


# ------------------------------------------------------------------------------------------- neutral symbology
def neutral():
    X = [line(-24, -16, 24, 16), line(-24, 16, 24, -16)]
    SLASH = [line(-24, 16, 24, -16)]
    HEAVY = [rect(-24, 11, 48, 5, fill="ink", stroke="none", width=0)]
    bow = [path("M-8 -11 Q8 0 -8 11"), line(-12, 0, 11, 0, width=2), poly("13,0 7,-4 7,4")]
    t = {
        "infantry_heavy": X + HEAVY,
        "infantry_light": X,
        "archers": bow,
        "slingers": [path("M-14 6 Q-4 -14 8 -4", width=2), circle(10, -3, 3.5, fill="ink", stroke="none", width=0),
                     line(-14, 6, -6, 10, width=2)],
        "cavalry_heavy": SLASH + HEAVY,
        "cavalry_light": SLASH,
        "horse_archers": SLASH + [path("M-2 -12 Q12 -2 -2 9", width=2)],
        "chariots": SLASH + [circle(0, 4, 7, width=2), line(-7, 4, 7, 4, width=1.6), line(0, -3, 0, 11, width=1.6)],
        "elephants": [path("M-14 6 Q-14 -8 0 -8 Q12 -8 12 2 Q12 10 16 10", width=2.5),
                      line(-10, 6, -10, 12, width=2.5), line(6, 4, 6, 12, width=2.5)],
        "siege": [circle(0, 0, 7, fill="ink", stroke="none", width=0), line(-14, 12, 14, 12, width=2)],
        "ships": [path("M-16 -2 L16 -2 L10 8 L-12 8 Z", fill="ink", stroke="none", width=0),
                  line(-10, 8, -14, 14, width=1.6), line(-2, 8, -4, 14, width=1.6), line(6, 8, 6, 14, width=1.6)],
        "commander": [line(-24, 16, -24, 30, width=3), poly("-6,-10 12,-5 -6,0", fill="side"), line(-6, -12, -6, 10)],
        "camp": [path("M-14 10 L0 -10 L14 10 Z", fill="none"), line(0, -10, 0, 10, width=1.6), line(-18, 10, 18, 10)],
        "baggage": [line(-24, 6, 24, 6), circle(-9, 11, 3.2, fill="ink", stroke="none", width=0),
                    circle(9, 11, 3.2, fill="ink", stroke="none", width=0)],
    }
    return dict(COMMON, **{
        "id": "units.app6.neutral",
        "name": "Neutral unit symbology (NATO APP-6-inspired, synthetic)",
        "style": "symbology",
        "reconstruction": "synthetic",
        "culture": "none (abstract symbology)",
        "era": {"label": "any period (abstract symbols)", "range": None},
        "region": "any",
        "basis": ("Inspired by the frame-and-glyph grammar of NATO APP-6 joint military symbology (infantry cross, "
                  "cavalry diagonal, supply bar, headquarters staff). Neutral by design: one rectangular frame for "
                  "every side, no friend/hostile frame shapes; ancient types use simple invented glyphs. Not an "
                  "implementation of APP-6."),
        "notes": "Development and production use; never presented as a historical image.",
        "symbol": {"viewbox": [-28, -20, 56, 52], "anchor": [0, 0],
                   "frame": [_fix(rect(-24, -16, 48, 32, fill="paper", stroke="side", width=3.5))]},
        "types": {k: {"label": LABELS[k], "shapes": [_fix(s) for s in v]} for k, v in t.items()},
    })


# ------------------------------------------------------------------------------------------- classical silhouettes
def classical():
    S = "side"
    horse = [ellipse(-1, 4, 10, 4.5, fill=S, stroke="none", width=0),
             poly("6,2 12,-8 15,-7 11,4", fill=S),
             line(-8, 7, -9, 14, stroke=S, width=2.2), line(-4, 7, -4, 14, stroke=S, width=2.2),
             line(4, 7, 4, 14, stroke=S, width=2.2), line(8, 7, 9, 14, stroke=S, width=2.2),
             line(-11, 2, -15, 9, stroke=S, width=2)]
    rider = [circle(-1, -10, 3, fill=S, stroke="none", width=0), line(-1, -7, -1, 0, stroke=S, width=2.6)]
    figure = [circle(0, -11, 3.6, fill=S, stroke="none", width=0), path("M0 -7 L0 6 M0 6 L-4 15 M0 6 L4 15", stroke=S, width=2.6)]
    t = {
        "infantry_heavy": [circle(-2, -11, 3.6, fill=S, stroke="none", width=0), line(-2, -7, -2, 13, stroke=S, width=2.6),
                           circle(-4, 1, 8, fill=S, stroke="paper", width=1.6), line(9, -17, 3, 15, stroke="ink", width=1.8)],
        "infantry_light": figure + [path("M-11 -2 Q-5 6 1 -2 Q-5 1 -11 -2 Z", fill=S, stroke="none", width=0),
                                    line(6, -16, 9, 8, stroke="ink", width=1.6), line(9, -15, 12, 9, stroke="ink", width=1.6)],
        "archers": figure + [path("M8 -14 Q16 -2 8 10", stroke="ink", width=2), line(8, -14, 8, 10, stroke="ink", width=1)],
        "slingers": figure + [path("M0 -5 Q10 -18 14 -6", stroke="ink", width=1.6), circle(14, -6, 2.4, fill="ink", stroke="none", width=0)],
        "cavalry_heavy": horse + rider + [line(-16, -13, 15, -3, stroke="ink", width=1.8), circle(-5, -3, 4, fill=S, stroke="paper", width=1.2)],
        "cavalry_light": horse + rider + [line(3, -14, 7, -2, stroke="ink", width=1.6)],
        "horse_archers": horse + rider + [path("M4 -15 Q11 -7 4 1", stroke="ink", width=1.8)],
        "chariots": [circle(-6, 8, 7, fill="none", stroke=S, width=2.4), line(-13, 8, 1, 8, stroke=S, width=1.4),
                     line(-6, 1, -6, 15, stroke=S, width=1.4), rect(-13, -4, 14, 6, fill=S, stroke="none", width=0),
                     line(1, 2, 16, -2, stroke=S, width=2), line(-13, 8, -19, 12, stroke="ink", width=1.6),
                     circle(-7, -9, 3, fill=S, stroke="none", width=0)],
        "elephants": [ellipse(-2, 2, 12, 8, fill=S, stroke="none", width=0), circle(10, -4, 6, fill=S, stroke="none", width=0),
                      path("M14 -1 Q18 8 13 14", stroke=S, width=3), line(-9, 8, -9, 15, stroke=S, width=3.4),
                      line(5, 8, 5, 15, stroke=S, width=3.4), rect(-8, -11, 10, 5, fill="ink", stroke="none", width=0)],
        "siege": [rect(-8, -14, 16, 26, fill=S, stroke="none", width=0),
                  path("M-8 -14 L-8 -18 L-4 -18 L-4 -14 M0 -14 L0 -18 L4 -18 L4 -14", fill=S, stroke=S, width=1.4),
                  circle(-6, 14, 3, fill="ink", stroke="none", width=0), circle(6, 14, 3, fill="ink", stroke="none", width=0),
                  rect(-3, -6, 6, 7, fill="paper", stroke="none", width=0)],
        "ships": [path("M-17 2 L15 2 L19 5 L14 8 L-13 8 Z", fill=S, stroke="none", width=0), line(-1, 2, -1, -15, stroke="ink", width=1.6),
                  path("M-1 -14 L9 -12 L9 -3 L-1 -1 Z", fill="paper", stroke=S, width=1.4),
                  line(-12, 8, -15, 14, stroke=S, width=1.4), line(-6, 8, -8, 14, stroke=S, width=1.4),
                  line(0, 8, -1, 14, stroke=S, width=1.4), line(6, 8, 6, 14, stroke=S, width=1.4)],
        "commander": figure + [line(8, -18, 8, 15, stroke="ink", width=1.8), rect(8, -18, 10, 8, fill=S, stroke="none", width=0)],
        "camp": [path("M-17 10 L-8 -6 L1 10 Z", fill=S, stroke="none", width=0), path("M-1 10 L8 -10 L17 10 Z", fill=S, stroke="paper", width=1.2),
                 line(-19, 10, 19, 10, stroke="ink", width=2)],
        "baggage": [rect(-13, -6, 22, 10, fill=S, stroke="none", width=0), circle(-7, 8, 4, fill="paper", stroke="ink", width=1.8),
                    circle(4, 8, 4, fill="paper", stroke="ink", width=1.8), line(9, 0, 18, -3, stroke="ink", width=1.8)],
    }
    return dict(COMMON, **{
        "id": "units.classical.achaemenid_greek",
        "name": "Classical Greek, Macedonian and Achaemenid unit silhouettes (illustrative, synthetic)",
        "style": "silhouette",
        "reconstruction": "illustrative",
        "culture": "Greek, Macedonian and Achaemenid Persian armies (generic roles)",
        "era": {"label": "c. 550–300 BCE", "range": "c. 550 BCE/c. 300 BCE"},
        "region": "Aegean, Anatolia, Near East, Iran",
        "basis": ("Generic role silhouettes (round-shield spear infantry, light infantry with crescent shield and "
                  "javelins, archer, slinger, horseman with lance/javelins/bow, scythed chariot, elephant, siege tower, "
                  "trireme, standard) drawn as simple geometric vectors from general reference knowledge of the period; "
                  "no specific monument, artefact or reconstruction drawing was copied. Illustrative only: equipment "
                  "detail is deliberately omitted and must not be read as evidence."),
        "notes": "Silhouettes sit in a round frame stroked with the side colour; tinted from atlas tokens only.",
        "symbol": {"viewbox": [-26, -26, 52, 52], "anchor": [0, 0],
                   "frame": [_fix(circle(0, 0, 23, fill="paper", stroke="side", width=3.5))]},
        "types": {k: {"label": LABELS[k], "shapes": [_fix(s) for s in v]} for k, v in t.items()},
    })


PACKS = {"app6-neutral.json": neutral, "classical-achaemenid-greek.json": classical}


def render(doc) -> str:
    return json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=True) + "\n"


def main(argv) -> int:
    check = "--check" in argv
    OUT.mkdir(parents=True, exist_ok=True)
    stale = 0
    for name, fn in PACKS.items():
        text = render(fn())
        p = OUT / name
        if check:
            if not p.is_file() or p.read_text(encoding="utf-8") != text:
                print(f"STALE {p}")
                stale += 1
            continue
        p.write_text(text, encoding="utf-8")
        print(f"{hashlib.sha256(text.encode('utf-8')).hexdigest()}  units/{name}")
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
