"""Phase 5.2 — annotations on images and documents (HSD 1.13, engine 1.14.0).

An annotation is a sourced claim drawn in IMAGE space on the evidence still a ``history_evidence`` slide shows: a
point with a callout, a highlight box or polygon, a circle, an underline under a document line, a zoom-to-detail
inset, and optionally a transcription / translation strip. Coordinates are normalised to the image (0..1 of its
width / height), so the same data fits every export format.

    evidence_annotations:
      - id: an.line2
        record: ev.letter                     # the evidence record it is drawn on (never an asset without one)
        shape: underline                  # point | circle | box | polygon | underline | detail
        box: [0.125, 0.286, 0.616, 0.035] # box / underline / detail: [u, v, w, h]; point / circle: point: [u, v];
                                          # circle: r (fraction of the image width); polygon: points: [[u, v] …]
        label: "Line 2: the goods received"
        reading: observation              # observation | interpretation (an interpretation is labelled as such)
        transcription: "Reçu dix ballots de soie grège"   # optional strip; translation: …, credit: …
        translation: "Received ten bales of raw silk"
        credit: "editorial translation"
        zoom: 2.0                         # detail only (1.25 … 4)
        callout: near                     # near (default): paper beside the image only with a short leader; paper:
                                          # always prefer the paper around the image (long leaders allowed)
        certainty: high
        source_refs: [src.editorial.letter]
    events:
      - {id: e.line2, action: reveal_annotation, target: an.line2, at_s: 2.0, duration_s: 1.2}
      - {id: e.line2.off, action: hide_annotation, target: an.line2, at_s: 6.0, duration_s: 0.6}

Honesty on screen: a callout reads "<label>" for an observation, "<label> · interpretation" for an interpretation
(", uncertain" / ", disputed" with that certainty); an observation of low / disputed / unknown certainty says
"uncertain" / "disputed" / "unverified". Interpretations are drawn dashed in rust, observations solid in sea.
Annotations are children of the image group (they fade with the image) and sit UNDER the provenance tag, which no
mark may cover.

Placement (``plan``): the image / tag / caption boxes come from ``evidence.plan`` (unchanged). Strips sit inside
the image's bottom edge; detail insets take the first free candidate (beside the image, above / below it, then
inside its corners); each callout label takes the first free slot of two rings of 8 slots around its mark's box —
the label placer's rules (``labels.text_width`` measuring, the safe frame ``labels.MARGIN``, ``labels._hit``
collisions, list order as rank, a label with no free slot is dropped and reported, never drawn over another).
Obstacles: the provenance tag, the caption card, every mark's box, strips, insets and the labels already placed.
Content-aware: when a callout or inset has to sit ON the image, it takes the free place covering the least image
content, measured on the asset's content map (``data/content-maps.json``, a 0..9 busyness grid made by
docs/historical-visual-system/tools/build_content_maps.py and pinned to the asset's sha256): ring slots, then a grid
search around the mark, then the paper with a long leader, and only then busy content (linted). No map → list order.
Only + − × ÷, sqrt and comparisons, so Python and the template's JS twin (``Stage.history.annotations``) agree bit
for bit (tests/test_history_annotations.py).

Timing (``schedule``): an annotation no event targets is shown with the image; ``reveal_annotation`` draws it on
(mark over the first 60 % of the event, the leader + label over the last 60 %), ``hide_annotation`` fades it out.
Event start = ``at_s``, else a cue's ``fallback_s``, else ``at`` × the slide duration; ``targets`` + ``stagger_s``.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from . import evidence as EV
from .labels import MARGIN, _hit, text_width

SHAPES = ("point", "circle", "box", "polygon", "underline", "detail")
READINGS = ("observation", "interpretation")
ACTIONS = ("reveal_annotation", "hide_annotation")
GEOMETRY_KEYS = {"point": ("point",), "circle": ("point", "r"), "box": ("box",), "polygon": ("points",),
                 "underline": ("box",), "detail": ("box",)}
ALL_GEOMETRY = ("point", "r", "box", "points")
COLOR = {"observation": "atlasSea", "interpretation": "atlasRust"}
QUALIFIER = {("interpretation", "low"): "interpretation, uncertain",
             ("interpretation", "disputed"): "interpretation, disputed",
             ("interpretation", "unknown"): "interpretation, unverified",
             ("observation", "low"): "uncertain", ("observation", "disputed"): "disputed",
             ("observation", "unknown"): "unverified"}
SLOTS = ("E", "W", "NE", "SE", "NW", "SW", "N", "S")
RASTER_MAX_MAG = 2.0  # a raster scan magnified more than this (screen px per source px) shows nothing new
QUIET = 0.25          # content cost (0 = flat paper … 1 = dense detail everywhere) a callout may cover on the image
CONTENT_FILE = Path(__file__).resolve().parent / "data" / "content-maps.json"

# px at 1080 p (× k = min(W, H) / 1080)
LAYOUT = {
    "label_size": 24.0, "label_pad": 6.0, "label_border": 1.5, "label_max_w": 520.0, "label_line": 1.2,
    "leader": 44.0, "ring2": 2.4, "paper_rows": 3, "paper_max_leader": 360.0, "marker_r": 9.0, "stroke": 3.0, "region_pad": 4.0, "underline_gap": 6.0,
    "fill_alpha": 0.14, "dash": 9.0, "dash_gap": 6.0, "min_leader": 2.0, "margin": MARGIN,
    "inset_max_w": 0.85, "inset_max_h": 0.25, "zoom_steps": 4, "zoom_shrink": 0.8, "inset_gap": 28.0, "inset_in": 18.0, "inset_border": 3.0, "inset_text": 18.0, "inset_pad": 6.0,
    "zoom": 2.0, "min_zoom": 1.25, "max_zoom": 4.0,
    "strip_in": 18.0, "strip_pad": 12.0, "strip_tr": 26.0, "strip_tl": 22.0, "strip_credit": 16.0, "strip_line": 1.3,
    "strip_border": 2.0, "reveal_mark": 0.6, "reveal_label0": 0.4,
    "scan_step": 0.5, "scan_lead_w": 0.2,   # content-aware search: grid step (× label height), leader-length weight
}


def _num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


# ------------------------------------------------------------------------------------------------ content maps
def _load_content() -> Dict[str, Dict[str, Any]]:
    try:
        doc = json.loads(CONTENT_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    maps = doc.get("maps") if isinstance(doc, Mapping) else None
    return dict(maps) if isinstance(maps, Mapping) else {}


CONTENT: Dict[str, Dict[str, Any]] = _load_content()   # asset id -> {sha256, cols, rows, cells: ["0123…", …]}


def content_map(asset: Optional[Mapping[str, Any]]) -> Optional[Dict[str, Any]]:
    """The content map of an image asset — only when it was made from exactly this file (sha256), else None (the
    placer then falls back to list order, and lint says placement was not content-aware)."""
    if not isinstance(asset, Mapping):
        return None
    cm = CONTENT.get(str(asset.get("id")))
    if not isinstance(cm, Mapping) or not asset.get("sha256") or cm.get("sha256") != asset.get("sha256"):
        return None
    return {"cols": int(cm["cols"]), "rows": int(cm["rows"]), "cells": [[int(ch) for ch in row] for row in cm["cells"]]}


def busy(cm: Optional[Mapping[str, Any]], img: Sequence[float], b: Sequence[float]) -> float:
    """How much image content box b covers: Σ cell busyness × overlap area / (9 × box area) — 0 on flat paper or off
    the image, 1 over dense detail. Same loops and operations as the JS twin (bit-identical)."""
    if cm is None or b[2] <= 0 or b[3] <= 0:
        return 0.0
    cols, rows, cells = cm["cols"], cm["rows"], cm["cells"]
    cw = img[2] / cols
    ch = img[3] / rows
    tot = 0.0
    for r in range(rows):
        y0 = img[1] + r * ch
        oy = min(b[1] + b[3], y0 + ch) - max(b[1], y0)
        if oy <= 0:
            continue
        row = cells[r]
        for c in range(cols):
            v = row[c]
            if v == 0:
                continue
            x0 = img[0] + c * cw
            ox = min(b[0] + b[2], x0 + cw) - max(b[0], x0)
            if ox <= 0:
                continue
            tot += v * ox * oy
    return tot / (9 * b[2] * b[3])


def items(slide: Mapping[str, Any]) -> List[Dict[str, Any]]:
    a = slide.get("evidence_annotations")
    return [dict(x) for x in a if isinstance(x, Mapping)] if isinstance(a, list) else []


def qualifier(an: Mapping[str, Any]) -> str:
    return QUALIFIER.get((an.get("reading") or "observation", an.get("certainty")), "interpretation"
                         if an.get("reading") == "interpretation" else "")


def zoom_text(z: float) -> str:
    """×z with one decimal, half up (same in JS: Math.round)."""
    q = math.floor(z * 10 + 0.5) / 10
    return "×" + (str(int(q)) if q == math.floor(q) else str(q))


def _fit(text: str, size: float, weight: int, max_w: float) -> Tuple[str, bool]:
    t = EV._fit_text(text, size, weight, max_w)
    return t, t != text


# ------------------------------------------------------------------------------------------------ geometry
def _mark(an: Mapping[str, Any], img: Sequence[float], k: float) -> Optional[Dict[str, Any]]:
    """The mark in frame px: its drawn geometry, bounding box [x, y, w, h] and stroke perimeter."""
    L = LAYOUT
    ix, iy, iw, ih = img
    sh = an.get("shape")
    if sh in ("point", "circle"):
        p = an.get("point")
        x = ix + float(p[0]) * iw
        y = iy + float(p[1]) * ih
        r = L["marker_r"] * k if sh == "point" else float(an["r"]) * iw
        return {"kind": sh, "cx": x, "cy": y, "r": r, "bbox": [x - r, y - r, 2 * r, 2 * r],
                "perimeter": 2 * math.pi * r}
    if sh in ("box", "underline", "detail"):
        b = an.get("box")
        x = ix + float(b[0]) * iw
        y = iy + float(b[1]) * ih
        w = float(b[2]) * iw
        h = float(b[3]) * ih
        if sh == "underline":
            ly = y + h + L["underline_gap"] * k
            return {"kind": sh, "x1": x, "x2": x + w, "y": ly, "bbox": [x, y, w, ly - y], "perimeter": w}
        return {"kind": sh, "x": x, "y": y, "w": w, "h": h, "bbox": [x, y, w, h], "perimeter": 2 * (w + h)}
    if sh == "polygon":
        pts = [[ix + float(p[0]) * iw, iy + float(p[1]) * ih] for p in an.get("points")]
        x0 = min(p[0] for p in pts)
        y0 = min(p[1] for p in pts)
        x1 = max(p[0] for p in pts)
        y1 = max(p[1] for p in pts)
        per = 0.0
        n = len(pts)
        for i in range(n):
            a, b = pts[i], pts[(i + 1) % n]
            per += math.sqrt((b[0] - a[0]) * (b[0] - a[0]) + (b[1] - a[1]) * (b[1] - a[1]))
        return {"kind": sh, "pts": pts, "bbox": [x0, y0, x1 - x0, y1 - y0], "perimeter": per}
    return None


def _pad(b: Sequence[float], p: float) -> List[float]:
    return [b[0] - p, b[1] - p, b[2] + 2 * p, b[3] + 2 * p]


def _slot(s: str, b: Sequence[float], w: float, h: float, g: float) -> Tuple[float, float]:
    bx, by, bw, bh = b
    cx, cy = bx + bw / 2, by + bh / 2
    d = g * 0.7
    if s == "E":
        return bx + bw + g, cy - h / 2
    if s == "W":
        return bx - g - w, cy - h / 2
    if s == "NE":
        return bx + bw + d, by - d - h
    if s == "SE":
        return bx + bw + d, by + bh + d
    if s == "NW":
        return bx - d - w, by - d - h
    if s == "SW":
        return bx - d - w, by + bh + d
    if s == "N":
        return cx - w / 2, by - g - h
    return cx - w / 2, by + bh + g  # S


def _inside(b: Sequence[float], width: float, height: float, m: float) -> bool:
    return b[0] >= m and b[1] >= m and b[0] + b[2] <= width - m and b[1] + b[3] <= height - m


def _leader(mark: Mapping[str, Any], target: Sequence[float]) -> Optional[List[float]]:
    """[sx, sy, ex, ey]: from the mark's edge towards the target box's centre, to the box's nearest point."""
    tx, ty = target[0] + target[2] / 2, target[1] + target[3] / 2
    if mark["kind"] in ("point", "circle"):
        dx, dy = tx - mark["cx"], ty - mark["cy"]
        ln = math.sqrt(dx * dx + dy * dy)
        if ln <= 0:
            return None
        sx = mark["cx"] + dx * mark["r"] / ln
        sy = mark["cy"] + dy * mark["r"] / ln
    else:
        b = mark["bbox"]
        cx, cy = b[0] + b[2] / 2, b[1] + b[3] / 2
        dx, dy = tx - cx, ty - cy
        t = 1.0
        if dx != 0:
            t = min(t, (b[2] / 2) / abs(dx))
        if dy != 0:
            t = min(t, (b[3] / 2) / abs(dy))
        sx = cx + dx * t
        sy = cy + dy * t
    ex = min(max(sx, target[0]), target[0] + target[2])
    ey = min(max(sy, target[1]), target[1] + target[3])
    return [sx, sy, ex, ey]


def _seg_hits(s: Optional[Sequence[float]], b: Sequence[float]) -> bool:
    """The segment passes through the inside of box b (Liang–Barsky; touching an edge does not count)."""
    if s is None:
        return False
    x0, y0 = s[0], s[1]
    dx, dy = s[2] - s[0], s[3] - s[1]
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, x0 - b[0]), (dx, b[0] + b[2] - x0), (-dy, y0 - b[1]), (dy, b[1] + b[3] - y0)):
        if p == 0:
            if q <= 0:
                return False
        else:
            r = q / p
            if p < 0:
                if r >= t1:
                    return False
                if r > t0:
                    t0 = r
            else:
                if r <= t0:
                    return False
                if r < t1:
                    t1 = r
    return t0 < t1


def _meet(a: Sequence[float], b: Sequence[float]) -> bool:
    """Two on-screen time spans overlap."""
    return a[0] < b[1] and b[0] < a[1]


def _len(seg: Optional[Sequence[float]]) -> float:
    if seg is None:
        return 0.0
    dx, dy = seg[2] - seg[0], seg[3] - seg[1]
    return math.sqrt(dx * dx + dy * dy)


# ------------------------------------------------------------------------------------------------ timing
def _start(ev: Mapping[str, Any], duration: float) -> float:
    if _num(ev.get("at_s")):
        return float(ev["at_s"])
    if _num(ev.get("fallback_s")):
        return float(ev["fallback_s"])
    if _num(ev.get("at")):
        return float(ev["at"]) * duration
    return 0.0


def schedule(slide: Mapping[str, Any]) -> Dict[str, Dict[str, Any]]:
    """Per annotation id: {reveal: [start, dur] | None (shown with the image), hide: [start, dur] | None}."""
    dur = float(slide["duration"]) if _num(slide.get("duration")) else 0.0
    out: Dict[str, Dict[str, Any]] = {str(a.get("id")): {"reveal": None, "hide": None} for a in items(slide)}
    evs = slide.get("events") if isinstance(slide.get("events"), list) else []
    for ev in evs:
        if not isinstance(ev, Mapping) or ev.get("action") not in ACTIONS:
            continue
        tg = ev.get("targets") if isinstance(ev.get("targets"), list) else ([ev["target"]] if ev.get("target") else [])
        t0 = _start(ev, dur)
        d = float(ev["duration_s"]) if _num(ev.get("duration_s")) else 0.0
        st = float(ev["stagger_s"]) if _num(ev.get("stagger_s")) else 0.0
        key = "reveal" if ev["action"] == "reveal_annotation" else "hide"
        for i, t in enumerate(tg):
            if str(t) in out and out[str(t)][key] is None:
                out[str(t)][key] = [t0 + i * st, d]
    return out


def progress(win: Mapping[str, Any], t: float) -> Dict[str, float]:
    """Raw (un-eased) progress of the mark draw, the label / leader draw and the hide fade at time t (JS applies the
    soft_out ease to each)."""
    L = LAYOUT
    if win.get("reveal") is None:
        mark = lab = 1.0
    else:
        s, d = win["reveal"]
        p = 1.0 if d <= 0 else min(1.0, max(0.0, (t - s) / d))
        mark = min(1.0, p / L["reveal_mark"])
        lab = min(1.0, max(0.0, (p - L["reveal_label0"]) / (1 - L["reveal_label0"])))
    hide = 0.0
    if win.get("hide") is not None:
        s, d = win["hide"]
        hide = (1.0 if t >= s else 0.0) if d <= 0 else min(1.0, max(0.0, (t - s) / d))
    return {"mark": mark, "label": lab, "hide": hide}


def window_span(win: Mapping[str, Any]) -> Tuple[float, float]:
    """(first visible, last visible) time of an annotation (inf when never hidden)."""
    s = win["reveal"][0] if win.get("reveal") else 0.0
    e = win["hide"][0] + win["hide"][1] if win.get("hide") else float("inf")
    return s, e


def _scan(mk: Mapping[str, Any], base: Sequence[float], w: float, h: float, cm: Mapping[str, Any],
          img: Sequence[float], k: float, free: Any) -> Optional[Tuple[str, List[float], float]]:
    """The content-aware search: label boxes centred on a grid around the mark (step scan_step × h, out to
    paper_max_leader), each free one costed busy + scan_lead_w × leader / paper_max_leader; the cheapest wins, ties
    to the earlier grid place. → ("Q", box, busy) or None."""
    L = LAYOUT
    st = L["scan_step"] * h
    rmax = L["paper_max_leader"] * k
    n = int(math.floor(rmax / st))
    cx, cy = base[0] + base[2] / 2, base[1] + base[3] / 2
    best = None
    for iy in range(-n, n + 1):
        for ix in range(-n, n + 1):
            b = [cx + ix * st - w / 2, cy + iy * st - h / 2, w, h]
            if _hit(b, base):
                continue
            ln = _len(_leader(mk, b))
            if ln > rmax or not free("Q", b, False):
                continue
            bz = busy(cm, img, b)
            cost = bz + L["scan_lead_w"] * ln / rmax
            if best is None or cost < best[3]:
                best = ("Q", b, bz, cost)
    return None if best is None else (best[0], best[1], best[2])


# ------------------------------------------------------------------------------------------------ plan
def plan(slide: Mapping[str, Any], asset: Optional[Mapping[str, Any]], width: float, height: float) -> Dict[str, Any]:
    """Every annotation of the shown evidence record placed in frame px (see the module docstring)."""
    L = LAYOUT
    ep = EV.plan(slide, asset, width, height)
    k = ep["k"]
    img = ep["image"]
    ix, iy, iw, ih = img
    m = L["margin"] * k
    shown = ep["id"]
    win = schedule(slide)
    cm = content_map(asset)
    # every obstacle carries the time span it is on screen: annotations shown at different times never block each
    # other (the provenance tag and the caption are there all the time)
    ALL = (0.0, float("inf"))
    obst: List[Tuple[List[float], Tuple[float, float]]] = []
    texts: List[Tuple[List[float], Tuple[float, float]]] = []   # boxes holding text: a leader never crosses one
    leads: List[Tuple[List[float], Tuple[float, float]]] = []   # leaders drawn: a later label / inset never sits on one
    if ep["tag_box"]:
        obst.append((list(ep["tag_box"]), ALL))
        texts.append((list(ep["tag_box"]), ALL))
    if ep["caption_box"]:
        obst.append((list(ep["caption_box"]), ALL))
        texts.append((list(ep["caption_box"]), ALL))
    ans = [a for a in items(slide) if a.get("record") == shown]
    out: List[Dict[str, Any]] = []
    for a in ans:
        mk = _mark(a, img, k)
        rd = a.get("reading") or "observation"
        out.append({"id": str(a.get("id")), "shape": a.get("shape"), "reading": rd, "qualifier": qualifier(a),
                    "color": COLOR.get(rd, "atlasRust"), "dashed": rd == "interpretation", "mark": mk,
                    "label": None, "leader": None, "leader_len": 0.0, "inset": None, "strip": None,
                    "window": win.get(str(a.get("id")), {"reveal": None, "hide": None})})
        if mk is not None:
            obst.append((_pad(mk["bbox"], L["region_pad"] * k), window_span(out[-1]["window"])))
    # strips: inside the image's bottom edge
    for a, o in zip(ans, out):
        if not (a.get("transcription") or a.get("translation")):
            continue
        sin, pad, bd = L["strip_in"] * k, L["strip_pad"] * k, L["strip_border"] * k
        sw = iw - 2 * sin
        lines = []
        for role, key, size, weight in (("transcription", "transcription", L["strip_tr"], 600),
                                        ("translation", "translation", L["strip_tl"], 400),
                                        ("credit", "credit", L["strip_credit"], 400)):
            if not a.get(key):
                continue
            text = str(a[key])
            if role == "transcription":
                text = "“" + text + "”"
            elif role == "translation":
                text = "Translation: " + text
            t, cut = _fit(text, size * k, weight, sw - 2 * pad - 2 * bd)
            lines.append({"role": role, "text": t, "cut": cut, "size": size * k, "weight": weight,
                          "h": size * k * L["strip_line"]})
        sh = 0.0
        for ln in lines:  # an explicit loop: Python 3.12's sum() of floats is compensated, JS adds plainly
            sh += ln["h"]
        sh = sh + 2 * pad + 2 * bd
        o["strip"] = {"box": [ix + sin, iy + ih - sin - sh, sw, sh], "lines": lines}
        sp = window_span(o["window"])
        obst.append((list(o["strip"]["box"]), sp))
        texts.append((list(o["strip"]["box"]), sp))
    # detail insets
    for a, o in zip(ans, out):
        mk = o["mark"]
        if a.get("shape") != "detail" or mk is None:
            continue
        sp = window_span(o["window"])
        z0 = float(a["zoom"]) if _num(a.get("zoom")) else L["zoom"]
        rw, rh = mk["w"], mk["h"]
        cap_w = (width - 2 * m) * L["inset_max_w"]
        cap_h = height * L["inset_max_h"]
        ts, tp = L["inset_text"] * k, L["inset_pad"] * k
        q = o["qualifier"]
        band = ts * 1.25 * (2 if q else 1) + 2 * tp   # label · ×zoom, then the qualifier on its own line
        g, ins = L["inset_gap"] * k, L["inset_in"] * k
        box = None
        bz = 0.0
        busiest = None   # (box, zoom, cost): the quietest inside-corner place over QUIET, the last resort
        z = z0
        if rw * z > cap_w:
            z = cap_w / rw
        if rh * z > cap_h:
            z = cap_h / rh
        w, h = rw * z, rh * z + band

        def free_inset(b: List[float]) -> bool:
            if not _inside(b, width, height, m):
                return False
            if any(_hit(b, t) for t, ts2 in obst if _meet(sp, ts2)):
                return False
            seg = _leader(mk, b)
            return not (any(_seg_hits(seg, t) for t, ts2 in texts if _meet(sp, ts2)) or
                        any(_seg_hits(s2, b) for s2, ts2 in leads if _meet(sp, ts2)))

        for step in range(L["zoom_steps"]):   # the zoom shrinks (× zoom_shrink) until the inset fits somewhere
            if step > 0:
                z = z * L["zoom_shrink"]
                if z < L["min_zoom"]:
                    break
            w, h = rw * z, rh * z + band
            outside = [(ix + iw + g, iy), (ix - g - w, iy), (ix + iw + g, iy + ih - h), (ix - g - w, iy + ih - h),
                       (ix + iw - w, iy - g - h), (ix + iw / 2 - w / 2, iy - g - h), (ix, iy - g - h),
                       (ix + iw - w, iy + ih + g)]
            corners = [(ix + iw - ins - w, iy + ins), (ix + iw - ins - w, iy + ih - ins - h), (ix + ins, iy + ih - ins - h)]
            for cx, cy in outside:   # the paper around the image, in list order
                b = [cx, cy, w, h]
                if free_inset(b):
                    box = b
                    break
            if box is None:          # inside a corner of the image: the one covering the least content
                best = None
                for cx, cy in corners:
                    b = [cx, cy, w, h]
                    if free_inset(b):
                        c2 = busy(cm, img, b)
                        if best is None or c2 < best[1]:
                            best = (b, c2)
                if best is not None:
                    if best[1] <= QUIET:
                        box, bz = best
                    elif busiest is None or best[1] < busiest[2]:
                        busiest = (best[0], z, best[1])
            if box is not None:
                break
        if box is None and busiest is not None:   # no quiet place at any zoom: the least busy corner seen
            box, z, bz = busiest
            w, h = rw * z, rh * z + band
        tail = " · " + zoom_text(z)
        lab, cut = _fit(str(a.get("label") or ""), ts, 400, w - 2 * tp - text_width(tail, ts, 400))
        note, cut2 = _fit(q, ts, 400, w - 2 * tp) if q else ("", False)
        cut = cut or cut2
        o["inset"] = {"placed": box is not None, "box": box, "zoom": z, "zoom_text": zoom_text(z),
                      "src": [mk["x"], mk["y"], rw, rh], "band": band, "text": lab + tail, "note": note, "cut": cut,
                      "text_size": ts, "busy": bz}
        if box is not None:
            obst.append((box, sp))
            texts.append((box, sp))
            o["leader"] = _leader(mk, box)
            o["leader_len"] = _len(o["leader"])
            if o["leader"] is not None:
                leads.append((o["leader"], sp))
    # callout labels (every shape but detail, whose text sits in its inset)
    for a, o in zip(ans, out):
        mk = o["mark"]
        if a.get("shape") == "detail" or mk is None:
            continue
        sp = window_span(o["window"])
        size, pad = L["label_size"] * k, L["label_pad"] * k
        q = o["qualifier"]
        tail = (" · " + q) if q else ""
        lab, cut = _fit(str(a.get("label") or ""), size, 400, L["label_max_w"] * k - 2 * pad - text_width(tail, size, 400))
        text = lab + tail
        w = text_width(text, size, 400) + 2 * pad
        h = size * L["label_line"] + 2 * pad
        base = _pad(mk["bbox"], L["region_pad"] * k)
        g = L["leader"] * k
        ring: List[Tuple[str, List[float]]] = []
        for rk in (1.0, L["ring2"]):
            for s in SLOTS:
                x, y = _slot(s, base, w, h, g * rk)
                ring.append((s if rk == 1.0 else s + "2", [x, y, w, h]))
        cx, cy = base[0] + base[2] / 2, base[1] + base[3] / 2
        px = min(max(cx - w / 2, m), width - m - w)
        paper = [("PE", [ix + iw + g, cy - h / 2, w, h]), ("PW", [ix - g - w, cy - h / 2, w, h])]
        for j in range(L["paper_rows"]):   # rows of the paper band above / below the image
            paper.append(("PN" + str(j), [px, iy - g - h - j * (h + g / 2), w, h]))
            paper.append(("PS" + str(j), [px, iy + ih + g + j * (h + g / 2), w, h]))
        # on the paper first (a slot of the two rings off the image, then the paper beside / above / below the
        # image), on the image last — a callout covers the evidence only when nothing else is free
        off = [c for c in ring if not _hit(c[1], img)]
        on = [c for c in ring if _hit(c[1], img)]

        def free_label(name: str, b: List[float], long_ok: bool) -> bool:
            if not _inside(b, width, height, m):
                return False
            if any(_hit(b, t) for t, ts2 in obst if _meet(sp, ts2)):
                return False
            seg = _leader(mk, b)
            if name[0] == "P" and not long_ok and _len(seg) > L["paper_max_leader"] * k:
                return False   # the paper beside the image only when the leader stays short
            return not (any(_seg_hits(seg, t) for t, ts2 in texts if _meet(sp, ts2)) or
                        any(_seg_hits(s2, b) for s2, ts2 in leads if _meet(sp, ts2)))

        # 1. off the image: the ring slots, then the paper beside / above / below it (short leaders unless
        #    callout: paper); 2. on the image, the free slot covering the least content (content map) if that is
        #    quiet; 3. the paper with a long leader rather than over busy content; 4. the least busy slot on the image
        hit = None
        lb = 0.0
        for name, b in off + paper:
            if free_label(name, b, a.get("callout") == "paper"):
                hit = (name, b)
                break
        best = None
        if hit is None:
            for name, b in on:
                if free_label(name, b, False):
                    c2 = busy(cm, img, b)
                    if best is None or c2 < best[2]:
                        best = (name, b, c2)
            if best is not None and best[2] <= QUIET:
                hit, lb = (best[0], best[1]), best[2]
        if hit is None and cm is not None:
            # 2b. with a content map: search a grid of places around the mark (leaders up to paper_max_leader) for
            #     the one covering the least content, short leaders preferred: cost = busy + scan_lead_w × len / max
            q = _scan(mk, base, w, h, cm, img, k, free_label)
            if q is not None and q[2] <= QUIET:
                hit, lb = (q[0], q[1]), q[2]
            if q is not None and (best is None or q[2] < best[2]):
                best = q
        if hit is None and a.get("callout") != "paper":
            for name, b in paper:
                if free_label(name, b, True):
                    hit = (name, b)
                    break
        if hit is None and best is not None:
            hit, lb = (best[0], best[1]), best[2]
        o["label"] = {"text": text, "label": lab, "tail": tail, "cut": cut, "size": size, "pad": pad,
                      "placed": hit is not None, "slot": hit[0] if hit else None, "box": hit[1] if hit else None,
                      "busy": lb}
        if hit is not None:
            obst.append((hit[1], sp))
            texts.append((hit[1], sp))
            seg = _leader(mk, hit[1])
            if seg is not None and _len(seg) >= L["min_leader"] * k:
                o["leader"] = seg
                o["leader_len"] = _len(seg)
                leads.append((seg, sp))
    return {"id": shown, "k": k, "image": img, "tag_box": ep["tag_box"], "caption_box": ep["caption_box"],
            "annotations": out}


# ------------------------------------------------------------------------------------------------ validation
def _unit(v: Any) -> bool:
    return _num(v) and 0.0 <= float(v) <= 1.0


def annotation_issues(scene: Mapping[str, Any], registry: Any = None) -> List[Tuple[str, str, str]]:
    """Scene-level rules (ERROR unless noted): an annotation is drawn on an evidence record, inside the image, with
    the geometry its shape needs, and every claim it makes is cited."""
    out: List[Tuple[str, str, str]] = []
    anns = scene.get("evidence_annotations")
    ev_ids: Dict[str, Mapping[str, Any]] = {}
    for e in scene.get("evidence") if isinstance(scene.get("evidence"), list) else []:
        if isinstance(e, Mapping) and isinstance(e.get("id"), str):
            ev_ids[e["id"]] = e
    ids = set()
    if isinstance(anns, list):
        for i, a in enumerate(anns):
            if not isinstance(a, Mapping):
                continue
            p = f"evidence_annotations[{i}]"
            ids.add(a.get("id"))
            on = a.get("record")
            if on not in ev_ids:
                out.append(("ERROR", f"{p}.record", f"'{on}' is not an evidence record of this scene — an annotation is drawn "
                                                "only on an image whose provenance is recorded (evidence: [...])"))
            sh = a.get("shape")
            need = GEOMETRY_KEYS.get(sh)
            if need is not None:
                for g in need:
                    if a.get(g) is None:
                        out.append(("ERROR", f"{p}.{g}", f"a {sh} annotation needs {g}"))
                for g in ALL_GEOMETRY:
                    if g not in need and a.get(g) is not None:
                        out.append(("ERROR", f"{p}.{g}", f"{g} is not used by a {sh} annotation (it uses {', '.join(need)})"))
            if "point" in a and a["point"] is not None:
                pt = a["point"]
                if not (isinstance(pt, list) and len(pt) == 2 and all(_num(v) for v in pt)):
                    out.append(("ERROR", f"{p}.point", "point must be [u, v] (fractions of the image width / height)"))
                elif not all(_unit(v) for v in pt):
                    out.append(("ERROR", f"{p}.point", f"point {pt} is outside the image bounds (u, v in [0, 1])"))
            if "box" in a and a["box"] is not None:
                b = a["box"]
                if not (isinstance(b, list) and len(b) == 4 and all(_num(v) for v in b)) or b[2] <= 0 or b[3] <= 0:
                    out.append(("ERROR", f"{p}.box", "box must be [u, v, w, h] with w, h > 0 (fractions of the image)"))
                elif not (b[0] >= 0 and b[1] >= 0 and b[0] + b[2] <= 1.0 + 1e-9 and b[1] + b[3] <= 1.0 + 1e-9):
                    out.append(("ERROR", f"{p}.box", f"box {b} reaches outside the image bounds"))
            if "points" in a and a["points"] is not None:
                pts = a["points"]
                if not isinstance(pts, list) or len(pts) < 3:
                    out.append(("ERROR", f"{p}.points", "a polygon needs at least 3 points [u, v]"))
                else:
                    for j, pt in enumerate(pts):
                        if not (isinstance(pt, list) and len(pt) == 2 and all(_num(v) for v in pt)):
                            out.append(("ERROR", f"{p}.points[{j}]", "point must be [u, v]"))
                        elif not all(_unit(v) for v in pt):
                            out.append(("ERROR", f"{p}.points[{j}]", f"point {pt} is outside the image bounds"))
            if "r" in a and a["r"] is not None:
                r = a["r"]
                if not (_num(r) and 0 < r <= 0.5):
                    out.append(("ERROR", f"{p}.r", "r must be a fraction of the image width in (0, 0.5]"))
                elif isinstance(a.get("point"), list) and len(a["point"]) == 2 and all(_unit(v) for v in a["point"]):
                    u, v = a["point"]
                    rv = None
                    ev = ev_ids.get(on)
                    if registry is not None and ev is not None and isinstance(ev.get("asset_ref"), str):
                        rec, err = registry.resolve(ev["asset_ref"])
                        dims = rec.record.get("dimensions") if rec is not None and not err else None
                        if isinstance(dims, list) and len(dims) == 2 and dims[1]:
                            rv = r * dims[0] / dims[1]
                    if u - r < -1e-9 or u + r > 1 + 1e-9 or (rv is not None and (v - rv < -1e-9 or v + rv > 1 + 1e-9)):
                        out.append(("ERROR", f"{p}.r", "the circle reaches outside the image bounds"))
            if a.get("zoom") is not None:
                if sh != "detail":
                    out.append(("ERROR", f"{p}.zoom", "zoom is used by a detail annotation only"))
                elif not (_num(a["zoom"]) and LAYOUT["min_zoom"] <= a["zoom"] <= LAYOUT["max_zoom"]):
                    out.append(("ERROR", f"{p}.zoom", f"zoom must be in [{LAYOUT['min_zoom']:g}, {LAYOUT['max_zoom']:g}]"))
            refs = [r for r in (a.get("source_refs") or []) if isinstance(r, str)]
            claims = [k for k in ("label", "transcription", "translation") if a.get(k)]
            if claims and not refs:
                out.append(("ERROR", f"{p}.source_refs", f"uncited claim in annotation '{a.get('id')}' ({', '.join(claims)}): "
                                                         "every annotation cites what it says (source_refs)"))
            if a.get("translation") and not a.get("credit"):
                out.append(("WARN", f"{p}.credit", "a translation on screen should say whose it is (credit)"))
            if a.get("credit") and not (a.get("transcription") or a.get("translation")):
                out.append(("WARN", f"{p}.credit", "credit is shown in the transcription / translation strip only"))
        if registry is not None:   # content-aware placement needs a current content map of each annotated image
            for rid in sorted({a.get("record") for a in anns if isinstance(a, Mapping) and a.get("record") in ev_ids}):
                aid = ev_ids[rid].get("asset_ref")
                view = asset_view(registry, aid)
                if view is None or view.get("format") not in ("svg", "png", "jpg", "jpeg", "webp"):
                    continue
                if content_map(view) is None:
                    why = "is stale (the asset changed)" if str(aid) in CONTENT else "is missing"
                    out.append(("WARN", f"evidence[{rid}]", f"the content map of '{aid}' {why}: callouts on it are placed "
                                                          "in list order, not where the image is quiet — run "
                                                          "docs/historical-visual-system/tools/build_content_maps.py"))
    evs = scene.get("events") if isinstance(scene.get("events"), list) else []
    seen: Dict[Tuple[str, str], int] = {}
    for i, ev in enumerate(evs):
        if not isinstance(ev, Mapping):
            continue
        act = ev.get("action")
        tg = ev.get("targets") if isinstance(ev.get("targets"), list) else ([ev["target"]] if ev.get("target") else [])
        if act in ACTIONS:
            if not tg:
                out.append(("ERROR", f"events[{i}]", f"{act} needs target or targets (annotation ids)"))
            for t in tg:
                if t not in ids:
                    out.append(("ERROR", f"events[{i}].target", f"{act} targets '{t}', which is not an annotation"))
                    continue
                key = (str(t), act)
                if key in seen:
                    out.append(("ERROR", f"events[{i}]", f"'{t}' already has a {act} (events[{seen[key]}]); one each"))
                else:
                    seen[key] = i
        elif act is not None:
            for t in tg:
                if t in ids:
                    out.append(("ERROR", f"events[{i}].action", f"'{t}' is an annotation: time it with "
                                                                "reveal_annotation / hide_annotation, not {act}"))
    if isinstance(anns, list) and any(isinstance(a, Mapping) for a in anns):
        sch = schedule(dict(scene, duration=scene.get("duration")))
        for aid, w in sch.items():
            if w["reveal"] and w["hide"] and w["hide"][0] < w["reveal"][0] + w["reveal"][1]:
                out.append(("ERROR", "events", f"'{aid}' is hidden before its reveal ends"))
    return out


def asset_view(registry: Any, aid: Any) -> Optional[Dict[str, Any]]:
    from .stage_export import ASSET_FIELDS
    if registry is None or not isinstance(aid, str):
        return None
    a, err = registry.resolve(aid)
    if err or a is None:
        return None
    return {k: a.record[k] for k in ASSET_FIELDS if k in a.record}


def slide_issues(slide: Mapping[str, Any], fmt: str, width: float, height: float,
                 registry: Any = None) -> List[Tuple[str, str]]:
    """Per export format, on a history_evidence slide: dropped callouts / insets, cut text, a mark over the
    provenance tag (ERROR), overlapping strips, marks under a strip, an over-magnified raster detail, timing."""
    anns = items(slide)
    if not anns:
        return []
    out: List[Tuple[str, str]] = []
    ev = EV.record(slide)
    if ev is None:
        return out
    shown = ev.get("id")
    for a in anns:
        if a.get("record") != shown and a.get("record") is not None:
            out.append(("WARN", f"annotation '{a.get('id')}' is on '{a.get('record')}', which this slide does not show — "
                                "not drawn"))
    asset = asset_view(registry, ev.get("asset_ref"))
    try:
        p = plan(slide, asset, width, height)
    except Exception:  # invalid geometry is reported by annotation_issues
        return out
    dur = float(slide["duration"]) if _num(slide.get("duration")) else None
    tag = p["tag_box"]
    strips = []
    for o in p["annotations"]:
        aid = o["id"]
        if o["label"] is not None:
            if not o["label"]["placed"]:
                out.append(("WARN", f"{fmt}: callout '{aid}' has no free place (tag, caption, marks, other labels) — "
                                    "dropped with its mark; shorten the label or move the mark"))
            elif o["label"]["cut"]:
                out.append(("WARN", f"{fmt}: callout '{aid}' is cut on screen ('{o['label']['text']}')"))
            if o["label"]["placed"] and o["label"]["busy"] > QUIET:
                out.append(("WARN", f"{fmt}: callout '{aid}' covers busy image content ({o['label']['busy']:.0%} of its "
                                    "box) — no quiet place was free; shorten the label, set callout: paper or reveal "
                                    "fewer annotations at once"))
        if o["inset"] is not None:
            if not o["inset"]["placed"]:
                out.append(("WARN", f"{fmt}: detail inset '{aid}' has no free place — dropped with its mark; lower its "
                                    "zoom or shrink its box"))
            elif o["inset"]["cut"]:
                out.append(("WARN", f"{fmt}: detail inset '{aid}' label is cut ('{o['inset']['text']}')"))
            if o["inset"]["placed"] and o["inset"]["busy"] > QUIET:
                out.append(("WARN", f"{fmt}: detail inset '{aid}' sits over busy image content "
                                    f"({o['inset']['busy']:.0%}) — lower its zoom or shrink its box"))
            if asset and asset.get("format") not in ("svg",) and asset.get("dimensions"):
                src_w = o["mark"]["w"] / p["image"][2] * float(asset["dimensions"][0])
                if src_w > 0 and o["inset"]["box"] is not None and o["inset"]["box"][2] / src_w > RASTER_MAX_MAG:
                    out.append(("WARN", f"{fmt}: detail '{aid}' magnifies the scan {o['inset']['box'][2] / src_w:.1f}× "
                                        "its own resolution — it shows nothing the source does not"))
        if o["strip"] is not None:
            if any(ln["cut"] for ln in o["strip"]["lines"]):
                out.append(("WARN", f"{fmt}: the transcription / translation of '{aid}' is cut on screen — shorten it"))
            strips.append(o)
        if tag and o["mark"] is not None and _hit(o["mark"]["bbox"], tag):
            out.append(("ERROR", f"{fmt}: annotation '{aid}' covers the provenance tag — the tag must stay readable"))
        if dur is not None:
            w = o["window"]
            for key in ("reveal", "hide"):
                if w.get(key) and w[key][0] + w[key][1] > dur + 1e-9:
                    out.append(("ERROR", f"annotation '{aid}': its {key} ends at {w[key][0] + w[key][1]:g} s, after the "
                                         f"slide ({dur:g} s)"))
    for i, a in enumerate(strips):
        sa = window_span(a["window"])
        for b in strips[i + 1:]:
            sb = window_span(b["window"])
            if sa[0] < sb[1] and sb[0] < sa[1]:
                out.append(("WARN", f"{fmt}: the strips of '{a['id']}' and '{b['id']}' are on screen together "
                                    "(same place) — hide one before revealing the other"))
    for s in strips:
        for o in p["annotations"]:
            if o is s or o["mark"] is None:
                continue
            ss, so = window_span(s["window"]), window_span(o["window"])
            if ss[0] < so[1] and so[0] < ss[1] and _hit(o["mark"]["bbox"], s["strip"]["box"]):
                out.append(("WARN", f"{fmt}: '{o['id']}' lies under the transcription strip of '{s['id']}' while both "
                                    "are on screen"))
    return out


def stage_payload() -> Dict[str, Any]:
    """Constants the template's JS twin reads from HISTORY_CONTRACT.annotations."""
    return {"shapes": list(SHAPES), "readings": list(READINGS), "actions": list(ACTIONS), "color": dict(COLOR),
            "qualifier": {f"{r}|{c}": q for (r, c), q in QUALIFIER.items()}, "slots": list(SLOTS),
            "layout": dict(LAYOUT), "quiet": QUIET,
            "content": {aid: {"sha256": cm.get("sha256"), "cols": cm.get("cols"), "rows": cm.get("rows"),
                              "cells": list(cm.get("cells", []))} for aid, cm in sorted(CONTENT.items())}}


__all__: Sequence[str] = ("SHAPES", "READINGS", "ACTIONS", "QUIET", "plan", "schedule", "progress", "qualifier",
                          "content_map", "busy",
                          "annotation_issues", "slide_issues", "stage_payload")
