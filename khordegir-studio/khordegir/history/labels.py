"""Deterministic, collision-free label placement for history_map (Phase 2.1). Twin: ``stage/history-carto.js``.

* **Measuring**: text width = Σ advance(char) of the bundled Inter weight (``data/label-metrics.json``, read from
  the font files by ``tools/build_label_metrics.py``; unknown characters use the weight's mean a–z advance) ×
  size / unitsPerEm + letter-spacing × size × (characters − 1) + 2·PAD. Integer sums, then one × and ÷, so Python
  and V8 agree bit for bit. Kerning is ignored; PAD absorbs it.
* **Camera samples**: the camera move is sampled at LABEL_SAMPLES evenly spaced points of its (eased) progress —
  centre and zoom interpolated linearly between the clamped ends, then clamped (only + − × ÷, so bit-identical).
  A slot must be free and inside the frame at every sample, so a label never slides under the title, the legend,
  a symbol or another label, nor out of the frame, while the camera moves.
* **Placement**: requests sorted by (rank, id). A point label tries 8 slots around its symbol (E, W, NE, SE, NW, SW,
  N, S, in that order); an area / water / route / annotation label tries its centre, then just above and below.
  The first slot fully inside the safe frame (MARGIN from every edge) that overlaps no placed label, no symbol
  and no reserved box (title cartouche, legend) wins; a label with no free slot is **dropped** (reported, never
  drawn on top of another). Only + − × ÷ and comparisons → bit-identical in both runtimes.
* The chosen offset from the anchor is kept in screen pixels while the camera moves (labels never jump).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from .cartography import LABEL_CLASSES, LEGEND_POSITIONS

METRICS_FILE = Path(__file__).resolve().parent / "data" / "label-metrics.json"
PAD = 4.0          # px around every label box
GAP = 6.0          # px between a symbol and its label
MARGIN = 24.0      # px safe frame
LINE_HEIGHT = 1.2
LABEL_SAMPLES = 5
POINT_SLOTS = ("E", "W", "NE", "SE", "NW", "SW", "N", "S")
AREA_SLOTS = ("C", "CN", "CS")
# legend layout (px)
LEGEND_PAD = 18.0
LEGEND_ROW = 34.0
LEGEND_SWATCH = 34.0
LEGEND_TEXT_SIZE = 20.0
LEGEND_TITLE_SIZE = 22.0
LEGEND_MARGIN = 40.0
# title cartouche (history_map, same box the template draws)
CART_LEFT = 64.0
CART_TOP = 56.0
CART_PAD_X = 28.0
CART_PAD_TOP = 18.0
CART_PAD_BOTTOM = 20.0
CART_TITLE = 46.0
CART_PERIOD = 22.0
CART_PERIOD_LS = 0.06

# Phase 2.4 — vertical (9:16, any height > width) layout of the fixed boxes. Same boxes as 16:9, re-stacked for a tall,
# narrow frame: title cartouche wrapped to the frame width (explicit lines, measured with the bundled metrics, so
# Python, the Stage and the drawn box agree) below a top inset that keeps clear of a phone app's top bar; date chip
# and phase card stacked under it; legend above a bottom inset (captions / app controls), in two columns when one
# would be taller than legend_max_h × height. 16:9 layouts are unchanged.
PORTRAIT = {"top": 120.0, "bottom": 240.0, "side": 64.0, "gap": 14.0, "legend_max_h": 0.3, "legend_col_gap": 24.0}
# sides key (template.js buildUnits draws it with these; layout.units_key_size measures it): padding, row and
# sub-row heights, swatch width, title / sub text sizes, gap to the boxes it is stacked on, "schematic" note height
KEY = {"pad": 14.0, "row": 30.0, "sub": 22.0, "sw": 22.0, "ts": 20.0, "ss": 16.0, "gap": 14.0, "note": 24.0}

_METRICS: Optional[Dict[str, Any]] = None


def metrics() -> Dict[str, Any]:
    global _METRICS
    if _METRICS is None:
        _METRICS = json.loads(METRICS_FILE.read_text(encoding="utf-8"))
    return _METRICS


def text_width(text: str, size: float, weight: int = 400, ls: float = 0.0) -> float:
    """Advance width in px of `text` (no padding)."""
    m = metrics()
    w = m["weights"][str(400 if int(weight) < 600 else 600)]
    adv = w["advances"]
    fb = w["fallback"]
    units = 0
    n = 0
    for ch in text:
        units += adv.get(ch, fb)
        n += 1
    out = units * size / m["upm"]
    if n > 1 and ls:
        out = out + ls * size * (n - 1)
    return out


def label_box_size(text: str, cls: str) -> Tuple[float, float]:
    lc = LABEL_CLASSES[cls]
    return (text_width(text, lc["size"], lc["weight"], lc["ls"]) + 2 * PAD,
            lc["size"] * LINE_HEIGHT + 2 * PAD)


def _slot(slot: str, x: float, y: float, w: float, h: float, r: float) -> Tuple[float, float]:
    d = r + GAP
    k = d * 0.7
    if slot == "E":
        return x + d, y - h / 2
    if slot == "W":
        return x - d - w, y - h / 2
    if slot == "NE":
        return x + k, y - k - h
    if slot == "SE":
        return x + k, y + k
    if slot == "NW":
        return x - k - w, y - k - h
    if slot == "SW":
        return x - k - w, y + k
    if slot == "N":
        return x - w / 2, y - d - h
    if slot == "S":
        return x - w / 2, y + d
    if slot == "C":
        return x - w / 2, y - h / 2
    if slot == "CN":
        return x - w / 2, y - h / 2 - h
    return x - w / 2, y - h / 2 + h  # CS


def _hit(a: Sequence[float], b: Sequence[float]) -> bool:
    """Boxes [x, y, w, h] overlap (touching edges do not count)."""
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def place(requests: Sequence[Mapping[str, Any]], width: float, height: float,
          obstacles: Sequence[Sequence[Sequence[float]]] = (), rest: Optional[Sequence[bool]] = None
          ) -> List[Dict[str, Any]]:
    """requests: [{id, text, cls, rank, mode: point|area, r, pts: [[x, y] per camera sample]}] in viewport px.
    obstacles: one list of boxes [x, y, w, h] per obstacle, one box per camera sample (a fixed obstacle repeats its
    box). A slot is taken only when, at every camera sample, it lies inside the safe frame and overlaps nothing.
    → [{id, placed, slot, x, y, w, h, dx, dy}] sorted by (rank, id); x/y = the box at the first sample,
    dx/dy = box origin − anchor (constant in screen pixels).

    ``rest`` (Phase 2.2 camera choreography, one flag per sample): the camera travels far, so a label may leave the
    frame. Then a sample only constrains a box that is visible (intersects the viewport): it must overlap nothing
    there, and at a rest sample (where the camera holds) it must also lie inside the safe frame (never cut by the
    edge while the view is still). ``rest=None`` keeps the Phase 2.1 rule (inside the safe frame at every sample)."""
    if rest is not None:
        return _place_travel(requests, width, height, obstacles, rest)
    order = sorted(requests, key=lambda q: (q["rank"], q["id"]))
    taken: List[Sequence[Sequence[float]]] = [list(o) for o in obstacles]
    out: List[Dict[str, Any]] = []
    for q in order:
        w, h = label_box_size(q["text"], q["cls"])
        slots = POINT_SLOTS if q["mode"] == "point" else AREA_SLOTS
        pts = q["pts"]
        hit = None
        for s in slots:
            ox, oy = _slot(s, 0.0, 0.0, w, h, q["r"])
            boxes = []
            ok = True
            for k, (x, y) in enumerate(pts):
                bx = x + ox
                by = y + oy
                if bx < MARGIN or by < MARGIN or bx + w > width - MARGIN or by + h > height - MARGIN:
                    ok = False
                    break
                box = (bx, by, w, h)
                if any(_hit(box, t[k]) for t in taken):
                    ok = False
                    break
                boxes.append(box)
            if ok:
                hit = (s, ox, oy, boxes)
                break
        if hit is None:
            out.append({"id": q["id"], "placed": False, "slot": None, "x": 0.0, "y": 0.0, "w": w, "h": h, "dx": 0.0, "dy": 0.0})
            continue
        s, ox, oy, boxes = hit
        taken.append(boxes)
        out.append({"id": q["id"], "placed": True, "slot": s, "x": boxes[0][0], "y": boxes[0][1], "w": w, "h": h,
                    "dx": ox, "dy": oy})
    return out


def symbol_boxes(symbols: Sequence[Mapping[str, Any]]) -> List[List[Tuple[float, float, float, float]]]:
    """Per symbol, its viewport box at every camera sample ({r, pts: [[x, y]…]} px): labels never cover a symbol."""
    return [[(x - s["r"] - 3, y - s["r"] - 3, 2 * s["r"] + 6, 2 * s["r"] + 6) for x, y in s["pts"]] for s in symbols]


def legend_box(rows: Sequence[Mapping[str, Any]], title: str, position: str, width: float, height: float
               ) -> Optional[Tuple[float, float, float, float]]:
    """The legend's box [x, y, w, h] in viewport px (None when there is nothing to show)."""
    if not rows:
        return None
    if position not in LEGEND_POSITIONS:
        position = LEGEND_POSITIONS[0]
    tw = 0.0
    for r in rows:
        x = text_width(r["text"], LEGEND_TEXT_SIZE, 400)
        if x > tw:
            tw = x
    th = 0.0
    if title:
        th = text_width(title, LEGEND_TITLE_SIZE, 600, 0.08)
    w = LEGEND_PAD * 2 + LEGEND_SWATCH + 12 + tw
    if th + LEGEND_PAD * 2 > w:
        w = th + LEGEND_PAD * 2
    h = LEGEND_PAD * 2 + len(rows) * LEGEND_ROW + (LEGEND_TITLE_SIZE * 1.6 if title else 0)
    x = width - LEGEND_MARGIN - w if position.endswith("right") else LEGEND_MARGIN
    y = height - LEGEND_MARGIN - h if position.startswith("bottom") else LEGEND_MARGIN
    return (x, y, w, h)


def cartouche_box(title: str, period_label: str) -> Optional[Tuple[float, float, float, float]]:
    """Box of the title cartouche the template draws (a measured estimate; the drawn box sizes itself to the text)."""
    if not title and not period_label:
        return None
    w = 0.0
    h = CART_PAD_TOP + CART_PAD_BOTTOM
    if title:
        w = text_width(title, CART_TITLE, 600)
        h = h + CART_TITLE * 1.1
    if period_label:
        pw = text_width(period_label.upper(), CART_PERIOD, 400, CART_PERIOD_LS)
        if pw > w:
            w = pw
        h = h + 6 + CART_PERIOD * 1.2
    return (CART_LEFT, CART_TOP, w + 2 * CART_PAD_X + 8, h + 8)


def wrap_lines(text: str, size: float, weight: int, ls: float, max_w: float) -> List[str]:
    """Greedy word wrap on spaces with the bundled metrics (a word longer than max_w stays on its own line)."""
    words = [w for w in str(text).split(" ") if w != ""]
    lines: List[str] = []
    cur = ""
    for w in words:
        cand = w if cur == "" else cur + " " + w
        if cur != "" and text_width(cand, size, weight, ls) > max_w:
            lines.append(cur)
            cur = w
        else:
            cur = cand
    if cur != "":
        lines.append(cur)
    return lines


def cartouche_portrait(title: str, period_label: str, width: float) -> Optional[Dict[str, Any]]:
    """The vertical-frame title cartouche: {box, title_lines, period_lines} (None without a title or period)."""
    if not title and not period_label:
        return None
    side = PORTRAIT["side"]
    max_w = width - 2 * side - 2 * CART_PAD_X - 8
    tl = wrap_lines(title, CART_TITLE, 600, 0.0, max_w) if title else []
    pl = wrap_lines(period_label.upper(), CART_PERIOD, 400, CART_PERIOD_LS, max_w) if period_label else []
    w = 0.0
    h = CART_PAD_TOP + CART_PAD_BOTTOM
    for ln in tl:
        x = text_width(ln, CART_TITLE, 600)
        w = x if x > w else w
    h = h + CART_TITLE * 1.1 * len(tl)
    for ln in pl:
        x = text_width(ln, CART_PERIOD, 400, CART_PERIOD_LS)
        w = x if x > w else w
    if pl:
        h = h + 6 + CART_PERIOD * 1.2 * len(pl)
    return {"box": [side, PORTRAIT["top"], w + 2 * CART_PAD_X + 8, h + 8], "title_lines": tl, "period_lines": pl}


def legend_portrait(rows: Sequence[Mapping[str, Any]], title: str, position: str, width: float, height: float
                    ) -> Optional[Dict[str, Any]]:
    """The vertical-frame legend: {box, cols} — above the bottom inset, two columns when one is too tall and two fit."""
    if not rows:
        return None
    if position not in LEGEND_POSITIONS:
        position = LEGEND_POSITIONS[0]
    tw = 0.0
    for r in rows:
        x = text_width(r["text"], LEGEND_TEXT_SIZE, 400)
        tw = x if x > tw else tw
    th = text_width(title, LEGEND_TITLE_SIZE, 600, 0.08) if title else 0.0
    head = LEGEND_TITLE_SIZE * 1.6 if title else 0.0
    col = LEGEND_SWATCH + 12 + tw
    cols = 1
    w = LEGEND_PAD * 2 + col
    h = LEGEND_PAD * 2 + len(rows) * LEGEND_ROW + head
    w2 = LEGEND_PAD * 2 + 2 * col + PORTRAIT["legend_col_gap"]
    if h > PORTRAIT["legend_max_h"] * height and len(rows) > 1 and w2 <= width - 2 * PORTRAIT["side"]:
        cols = 2
        w = w2
        h = LEGEND_PAD * 2 + ((len(rows) + 1) // 2) * LEGEND_ROW + head
    if th + LEGEND_PAD * 2 > w:
        w = th + LEGEND_PAD * 2
    x = width - PORTRAIT["side"] - w if position.endswith("right") else PORTRAIT["side"]
    y = height - PORTRAIT["bottom"] - h if position.startswith("bottom") else PORTRAIT["top"]
    return {"box": [x, y, w, h], "cols": cols, "col_w": col}


def legend_variants(rows: Sequence[Mapping[str, Any]], title: str, first: Mapping[str, Any], width: float,
                    height: float) -> List[Dict[str, Any]]:
    """The legend layouts layout.arrange_boxes may use: ``first`` (the default one: {cols, w, h, col_w}), then the
    two-column one when the default has one column, more than one row and two columns fit inside the frame's side
    insets (columns as legend_portrait splits them)."""
    out: List[Dict[str, Any]] = [dict(first)]
    if first["cols"] != 1 or len(rows) < 2:
        return out
    tw = 0.0
    for r in rows:
        x = text_width(r["text"], LEGEND_TEXT_SIZE, 400)
        tw = x if x > tw else tw
    th = text_width(title, LEGEND_TITLE_SIZE, 600, 0.08) if title else 0.0
    head = LEGEND_TITLE_SIZE * 1.6 if title else 0.0
    col = LEGEND_SWATCH + 12 + tw
    w = LEGEND_PAD * 2 + 2 * col + PORTRAIT["legend_col_gap"]
    h = LEGEND_PAD * 2 + ((len(rows) + 1) // 2) * LEGEND_ROW + head
    if th + LEGEND_PAD * 2 > w:
        w = th + LEGEND_PAD * 2
    side = PORTRAIT["side"] if height > width else LEGEND_MARGIN
    if w <= width - 2 * side:
        out.append({"cols": 2, "w": w, "h": h, "col_w": col})
    return out


def _place_travel(requests: Sequence[Mapping[str, Any]], width: float, height: float,
                  obstacles: Sequence[Sequence[Sequence[float]]], rest: Sequence[bool]) -> List[Dict[str, Any]]:
    order = sorted(requests, key=lambda q: (q["rank"], q["id"]))
    taken: List[Sequence[Sequence[float]]] = [list(o) for o in obstacles]
    out: List[Dict[str, Any]] = []
    for q in order:
        w, h = label_box_size(q["text"], q["cls"])
        slots = POINT_SLOTS if q["mode"] == "point" else AREA_SLOTS
        pts = q["pts"]
        hit = None
        for s in slots:
            ox, oy = _slot(s, 0.0, 0.0, w, h, q["r"])
            boxes = []
            ok = True
            for k, (x, y) in enumerate(pts):
                bx = x + ox
                by = y + oy
                box = (bx, by, w, h)
                boxes.append(box)
                if not (bx < width and by < height and bx + w > 0 and by + h > 0):
                    continue  # off screen at this sample
                if rest[k] and (bx < MARGIN or by < MARGIN or bx + w > width - MARGIN or by + h > height - MARGIN):
                    ok = False
                    break
                if any(_hit(box, t[k]) for t in taken):
                    ok = False
                    break
            if ok:
                hit = (s, ox, oy, boxes)
                break
        if hit is None:
            out.append({"id": q["id"], "placed": False, "slot": None, "x": 0.0, "y": 0.0, "w": w, "h": h, "dx": 0.0, "dy": 0.0})
            continue
        s, ox, oy, boxes = hit
        taken.append(boxes)
        out.append({"id": q["id"], "placed": True, "slot": s, "x": boxes[0][0], "y": boxes[0][1], "w": w, "h": h,
                    "dx": ox, "dy": oy})
    return out
