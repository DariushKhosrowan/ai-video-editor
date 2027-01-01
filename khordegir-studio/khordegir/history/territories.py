"""Territory states and transitions for history_map map mode (Phase 2.3). Twin: ``stage/history-territories.js``
(``Stage.history.territories``).

A **territory state** is an ``empire`` / ``province`` polygon or multipolygon feature that names a ``polity`` and the
dates its outline is claimed to hold (``valid``, a §11.6 range). States change by events, never by a hidden clock:

    polities:
      - {id: pol.ptolemaic, label: "Ptolemaic kingdom", color: atlasGold, label_at: [30.5, 26.5]}
    features:
      - {id: st.ptol.301, kind: empire, polity: pol.ptolemaic, valid: "301 BCE/..", status: controlled,
         boundary: approximate, certainty: medium, source_refs: [...], geometry: {type: multipolygon, ...}}
      - {id: st.sel.claim, kind: province, polity: pol.seleucid, valid: "301 BCE/..", status: claimed, ...}
    events:
      - {id: ev.alex, action: reveal_territory, target: st.alex.323, at_s: 0.8, duration_s: 1.2, date_label: "323 BCE"}
      - {id: ev.split, action: transition_territory, from: [st.alex.323], to: [st.cass, st.lys, st.sel, st.ptol],
         change: fragmentation, mode: crossfade, at_s: 5, duration_s: 2.5, hold_s: 1.5, date_label: "301 BCE"}

* **What moves is what the data says.** ``crossfade`` (default) replaces one dated outline by another: the old states
  fade out while the new ones fade in; no intermediate border is drawn or implied. ``morph`` moves the vertices of one
  outline onto another of identical structure (same polygon / ring / vertex counts) and draws the in-between shape
  with an "interpolated" outline and legend row — the only case where a border is shown that no source dates.
* **Change kinds** decide the highlight, never the geometry: ``expansion`` shades the area the polity of the new
  state(s) gained (its new outline minus its old one, an SVG mask — no polygon clipping is computed; the states it
  absorbs may be listed in ``from`` too), ``loss`` the area the polity of the first ``from`` state lost,
  ``fragmentation`` flashes the new borders, ``merge`` the borders that disappear, ``replace`` nothing. Highlights rise
  with the transition, hold ``hold_s`` and fade over ``HIGHLIGHT_FADE_S``.
* **Competing claims**: a state with ``status: claimed`` is a claim, not control — no solid fill, hatched in its
  polity's colour at the polity's own hatch angle and outlined dash-dot. Two claims over one area cross-hatch, so the
  overlap reads without colour alone. Two *controlled* states of different polities overlapping at the same time
  are a lint WARN (one of them is a claim, or an outline is wrong).
* **Boundaries** (``boundary``, default from certainty): ``defined`` = crisp line; ``approximate`` = feathered edge
  (stacked soft strokes); ``conjectural`` = hatched band + dashed line. Low / disputed / unknown certainty also fills
  lighter (the 2.1 rule).
* **Labels**: one label per polity (its ``label`` at ``label_at``, else the label anchor of its largest state), placed
  once by the 2.1 placer against everything, faded with the polity's presence; a state's own ``label`` is not drawn.
* **Date chip**: the ``date_label`` of the latest reveal / transition, in a fixed box under the title cartouche.

Everything here is a pure function of the slide and the seek time (no clock, no randomness).
"""
from __future__ import annotations

import difflib
import math
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from . import cartography as K
from . import choreo as CH
from . import contract as C
from . import dates as DT
from . import labels as L
from . import stage_math as M

TERRITORY_KINDS = ("empire", "province")
STATE_KEYS = ("polity", "valid", "status", "boundary")
STATUSES = ("controlled", "claimed")
DEFAULT_STATUS = "controlled"
BOUNDARIES = ("defined", "approximate", "conjectural")
# explicit default boundary per certainty (a high-certainty claim with a known line; anything uncertain is conjectural)
DEFAULT_BOUNDARY = {"high": "defined", "medium": "approximate", "low": "conjectural", "disputed": "conjectural",
                    "unknown": "conjectural"}
CHANGES = ("expansion", "loss", "fragmentation", "merge", "replace")
MODES = ("crossfade", "morph")
DEFAULT_MODE = "crossfade"
ACTIONS = ("reveal_territory", "transition_territory")
TRANSITION_KEYS = ("from", "to", "change", "mode", "hold_s")
POLITY_KEYS = ("id", "label", "color", "label_at", "priority")
# highlight drawn by each change kind
HIGHLIGHT = {"expansion": "gain", "loss": "loss", "fragmentation": "new_border", "merge": "old_border", "replace": None}
POLITY_COLORS = ("atlasRust", "atlasSea", "atlasOlive", "atlasGold", "atlasNight", "atlasInkSoft")
HATCH_ANGLES = (35.0, -35.0, 75.0, -75.0, 10.0, -10.0)   # per polity index: overlapping claims cross-hatch
DEFAULT_HOLD_S = 1.2
MAX_HOLD_S = 10.0
HIGHLIGHT_FADE_S = 0.8
DEFAULT_PRIORITY = "secondary"
MAX_STATES = 80
OVERLAP_GRID = 48                # lint: samples per axis of the overlap test
OVERLAP_MIN_FRACTION = 0.02      # lint: overlap share of the smaller state's samples that counts as overlap

# drawing (template / history-territories.js read these through HISTORY_CONTRACT.territories); widths in screen px,
# hatch spacing in map px
DRAW = {
    "fill_opacity": 0.24,
    "hatch_spacing": 11.0, "hatch_width": 2.2, "hatch_opacity": 0.7,
    "defined_width": 2.6,
    "claimed_width": 2.4, "claimed_dash": [14.0, 5.0, 3.0, 5.0],
    "feather": [[16.0, 0.10], [9.0, 0.18], [2.4, 0.85]],
    "conjectural_band": 14.0, "conjectural_band_opacity": 0.45, "conjectural_width": 2.0, "conjectural_dash": [3.0, 6.0],
    "gain_color": "atlasHighlight", "gain_opacity": 0.5,
    "loss_color": "atlasNight", "loss_opacity": 0.3,
    "flash_color": "atlasHighlight", "flash_width": 5.0, "old_border_dash": [6.0, 5.0],
    "morph_dash": [8.0, 6.0], "morph_width": 2.6,
}
LEGEND_TEXT = {
    "claimed": "Claimed, not controlled",
    "approximate": "Border approximate",
    "conjectural": "Border conjectural",
    "gain": "Territory gained",
    "loss": "Territory lost",
    "new_border": "New border",
    "old_border": "Former border",
    "morph": "Outline interpolated between dates",
}
LEGEND_ORDER = ("claimed", "approximate", "conjectural", "gain", "loss", "new_border", "old_border", "morph")
CHIP_FADE_MAX_S = 1.3   # longest date-chip text fade (twin: history-territories.js CHIP_FADE_MAX_S)
CHIP = {"size": 30.0, "weight": 600, "pad_x": 18.0, "pad_y": 10.0, "gap": 14.0}

Issue3 = Tuple[str, str, str]


def _num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


# ------------------------------------------------------------------------------------------- data helpers
def is_state(f: Any) -> bool:
    """A territory state: an empire / province feature that names a polity."""
    return isinstance(f, Mapping) and f.get("kind") in TERRITORY_KINDS and f.get("polity") is not None


def polity_list(scene: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """Declared polities with their resolved colour and hatch angle (by declaration index)."""
    out = []
    raw = scene.get("polities") if isinstance(scene.get("polities"), list) else []
    for i, p in enumerate(raw):
        if not isinstance(p, Mapping) or not isinstance(p.get("id"), str):
            continue
        col = p.get("color") if p.get("color") in C.LANE_COLORS else POLITY_COLORS[i % len(POLITY_COLORS)]
        pr = p.get("priority") if p.get("priority") in K.PRIORITIES else DEFAULT_PRIORITY
        out.append({"id": p["id"], "label": p.get("label") if isinstance(p.get("label"), str) else None,
                    "color": col, "hatch": HATCH_ANGLES[i % len(HATCH_ANGLES)], "priority": pr,
                    "label_at": p.get("label_at")})
    return out


def _rings_px(geom: Mapping[str, Any], frame: Any, mw: float, mh: float) -> Tuple[List[List[List[float]]], List[List[int]]]:
    """Map-pixel rings of a polygon / multipolygon (flattened, drawn even-odd) + its structure [[ring lengths] per
    polygon] (what morph compares)."""
    f = K.to_unit_fn(frame, geom.get("space", "lonlat"))
    polys = [geom["coordinates"]] if geom.get("type") == K.POLYGON else geom["coordinates"]
    rings: List[List[List[float]]] = []
    shape: List[List[int]] = []
    for poly in polys:
        s = []
        for ring in poly:
            pts = []
            for q in ring:
                u, v = f(q[0], q[1])
                pts.append([u * mw, v * mh])
            rings.append(pts)
            s.append(len(ring))
        shape.append(s)
    return rings, shape


def _win(t0: float, d: float, ease: str) -> Dict[str, Any]:
    return {"t0": t0, "d": d, "ease": ease}


def _ease_of(ev: Mapping[str, Any]) -> str:
    return ev["ease"] if ev.get("ease") in M.EASES else M.DEFAULT_EASE


def _dur(ev: Mapping[str, Any]) -> float:
    return float(ev["duration_s"]) if _num(ev.get("duration_s")) and float(ev["duration_s"]) > 0 else 0.0


def _ids(v: Any) -> List[str]:
    return [x for x in v if isinstance(x, str)] if isinstance(v, list) else []


# ------------------------------------------------------------------------------------------- the plan (Stage twin)
def plan(scene: Mapping[str, Any], frame: Any, mw: float, mh: float) -> Optional[Dict[str, Any]]:
    """Polities, states (map-px rings, appear / vanish windows), transitions and the date chip. None when the scene
    has no territory state. ``Stage.history.territories.plan`` returns the same object (node parity)."""
    pols = polity_list(scene)
    pol_by = {p["id"]: p for p in pols}
    states: List[Dict[str, Any]] = []
    for f in scene.get("features") or []:
        if not is_state(f) or not isinstance(f.get("geometry"), Mapping) or f["geometry"].get("type") not in K.AREAS:
            continue
        pol = pol_by.get(f.get("polity"))
        if pol is None:
            continue
        try:
            rings, shape = _rings_px(f["geometry"], frame, mw, mh)
        except (TypeError, ValueError, IndexError, KeyError):
            continue
        cert = f.get("certainty")
        status = f.get("status") if f.get("status") in STATUSES else DEFAULT_STATUS
        boundary = f.get("boundary") if f.get("boundary") in BOUNDARIES else DEFAULT_BOUNDARY.get(cert, "conjectural")
        states.append({"id": str(f.get("id")), "polity": pol["id"], "kind": f["kind"], "status": status,
                       "boundary": boundary, "certainty": cert, "uncertain": cert in K.UNCERTAIN,
                       "color": pol["color"], "hatch": pol["hatch"], "rings": rings, "shape": shape,
                       "appear": None, "vanish": None})
    if not states:
        return None
    by_id = {s["id"]: s for s in states}
    evs = [e for e in (scene.get("events") if isinstance(scene.get("events"), list) else []) if isinstance(e, Mapping)]
    transitions: List[Dict[str, Any]] = []
    chip: List[Dict[str, Any]] = []
    for i, ev in enumerate(evs):
        act = ev.get("action")
        if act not in ACTIONS:
            continue
        t0, d, ease = CH.event_start(ev), _dur(ev), _ease_of(ev)
        if act == "reveal_territory":
            st = by_id.get(ev.get("target")) if isinstance(ev.get("target"), str) else None
            if st is None or st["appear"] is not None:
                continue
            st["appear"] = _win(t0, d, ease)
        else:
            frm = [x for x in _ids(ev.get("from")) if x in by_id]
            to = [x for x in _ids(ev.get("to")) if x in by_id]
            if not frm:
                continue
            change = ev.get("change") if ev.get("change") in CHANGES else "replace"
            mode = ev.get("mode") if ev.get("mode") in MODES else DEFAULT_MODE
            if mode == "morph" and not (len(frm) == 1 and len(to) == 1 and by_id[frm[0]]["shape"] == by_id[to[0]]["shape"]):
                mode = DEFAULT_MODE   # lint refuses it; the Stage never invents a correspondence
            hold = float(ev["hold_s"]) if _num(ev.get("hold_s")) and 0 <= float(ev["hold_s"]) <= MAX_HOLD_S else DEFAULT_HOLD_S
            for x in frm:
                if by_id[x]["vanish"] is None:
                    by_id[x]["vanish"] = _win(t0, 0.0, ease) if mode == "morph" else _win(t0, d, ease)
            for x in to:
                if by_id[x]["appear"] is None:
                    by_id[x]["appear"] = _win(t0 + d, 0.0, ease) if mode == "morph" else _win(t0, d, ease)
            subj = by_id[to[0]]["polity"] if change == "expansion" and to else by_id[frm[0]]["polity"]
            mine_from = [x for x in frm if by_id[x]["polity"] == subj]
            mine_to = [x for x in to if by_id[x]["polity"] == subj]
            shown, cut = (mine_to, mine_from) if change == "expansion" else (mine_from, mine_to) if change == "loss" else ([], [])
            transitions.append({"id": str(ev.get("id")), "change": change, "mode": mode, "t0": t0, "d": d,
                                "ease": ease, "hold": hold, "from": frm, "to": to, "highlight": HIGHLIGHT[change],
                                "subject": subj, "shown": shown, "cut": cut})
        if isinstance(ev.get("date_label"), str) and ev["date_label"].strip():
            chip.append({"t0": t0, "d": d, "ease": ease, "text": ev["date_label"].strip(), "i": i})
    chip.sort(key=lambda c: (c["t0"], c["i"]))
    for c in chip:
        del c["i"]
    used = []
    for p in pols:
        if any(s["polity"] == p["id"] for s in states):
            used.append(p)
    return {"polities": used, "states": states, "transitions": transitions, "chip": chip,
            "dynamic": any(s["appear"] is not None or s["vanish"] is not None for s in states)}


def alpha_at(win: Optional[Mapping[str, Any]], t: float) -> float:
    """Eased 0 → 1 over a window; None = always 1; a zero-length window is a step at t0."""
    if win is None:
        return 1.0
    if win["d"] <= 0:
        return 1.0 if t >= win["t0"] else 0.0
    return M.ease(win["ease"], (t - win["t0"]) / win["d"])


def state_alpha(st: Mapping[str, Any], t: float) -> float:
    a = alpha_at(st["appear"], t)
    if st["vanish"] is not None:
        a = a * (1.0 - alpha_at(st["vanish"], t))
    return a


def envelope(tr: Mapping[str, Any], t: float) -> float:
    """Highlight opacity factor: rises with the transition, holds hold_s, fades over HIGHLIGHT_FADE_S."""
    t0, d = tr["t0"], tr["d"]
    if t < t0:
        return 0.0
    if d > 0 and t < t0 + d:
        return M.ease(tr["ease"], (t - t0) / d)
    e = t - (t0 + d + tr["hold"])
    if e <= 0:
        return 1.0
    r = 1.0 - e / HIGHLIGHT_FADE_S
    return r if r > 0 else 0.0


def morph_progress(tr: Mapping[str, Any], t: float) -> Optional[float]:
    """Eased progress of a morph transition while it runs (t0 ≤ t < t0 + d), else None."""
    if tr["mode"] != "morph" or tr["d"] <= 0 or t < tr["t0"] or t >= tr["t0"] + tr["d"]:
        return None
    return M.ease(tr["ease"], (t - tr["t0"]) / tr["d"])


def morph_rings(a: Sequence[Sequence[Sequence[float]]], b: Sequence[Sequence[Sequence[float]]], p: float) -> List[List[List[float]]]:
    """Vertex-by-vertex interpolation of two outlines of identical structure (map px)."""
    return [[[q[0] + (r[0] - q[0]) * p, q[1] + (r[1] - q[1]) * p] for q, r in zip(ra, rb)] for ra, rb in zip(a, b)]


def polity_alpha(tp: Mapping[str, Any], polity: str, t: float) -> float:
    """A polity label's opacity: the summed presence of its states, at most 1 (a cross-fade between two of its own
    outlines keeps the label; a running morph counts as fully present)."""
    total = 0.0
    for s in tp["states"]:
        if s["polity"] == polity:
            total = total + state_alpha(s, t)
    for tr in tp["transitions"]:
        if morph_progress(tr, t) is not None:
            sid = tr["from"][0]
            if any(s["id"] == sid and s["polity"] == polity for s in tp["states"]):
                total = 1.0
    return total if total < 1.0 else 1.0


def _chip_half(c: Mapping[str, Any]) -> float:
    h = c["d"] / 2
    return h if h < CHIP_FADE_MAX_S else CHIP_FADE_MAX_S


def chip_alphas(tp: Mapping[str, Any], t: float) -> List[float]:
    """Opacity of each date-chip text: the old date fades out just before the middle of the next event, the new one in
    just after it (never two dates over each other). Each fade lasts half the event, at most CHIP_FADE_MAX_S, so a long
    transition does not leave an empty chip for seconds (render-coverage round: a 6.5 s morph in history-showcase)."""
    out = []
    ch = tp["chip"]
    for k, c in enumerate(ch):
        h = _chip_half(c)
        a = alpha_at({"t0": c["t0"] + c["d"] / 2, "d": h, "ease": c["ease"]}, t)
        if k + 1 < len(ch):
            n = ch[k + 1]
            hn = _chip_half(n)
            a = a * (1.0 - alpha_at({"t0": n["t0"] if hn == n["d"] / 2 else n["t0"] + n["d"] / 2 - hn, "d": hn,
                                     "ease": n["ease"]}, t))
        out.append(a)
    return out


# ------------------------------------------------------------------------------------------- labels, legend, chip
def polity_anchor(tp: Mapping[str, Any], scene: Mapping[str, Any], frame: Any, mw: float, mh: float,
                  pol: Mapping[str, Any]) -> Optional[List[float]]:
    """Normalised label anchor: label_at, else the label anchor of the polity's state with the largest bounding box
    of its largest part (first in data order on ties; claims count only when the polity has nothing else)."""
    la = pol.get("label_at")
    if isinstance(la, (list, tuple)) and len(la) == 2 and all(_num(v) for v in la):
        u, v = K.to_unit_fn(frame, "lonlat")(la[0], la[1])
        return [u, v]
    feats = {str(f.get("id")): f for f in scene.get("features") or [] if isinstance(f, Mapping)}
    mine = [s for s in tp["states"] if s["polity"] == pol["id"]]
    held = [s for s in mine if s["status"] == "controlled"] or mine
    best, best_area = None, -1.0
    for s in held:
        for ring in s["rings"]:
            x0 = min(q[0] for q in ring)
            x1 = max(q[0] for q in ring)
            y0 = min(q[1] for q in ring)
            y1 = max(q[1] for q in ring)
            a = (x1 - x0) * (y1 - y0)
            if a > best_area:
                best, best_area = s["id"], a
    if best is None:
        return None
    an = K.label_anchor(feats[best], frame)
    return [an[0], an[1]] if an else None


def label_requests(tp: Mapping[str, Any], scene: Mapping[str, Any], frame: Any, mw: float, mh: float,
                   visible: Sequence[str]) -> List[Dict[str, Any]]:
    if "labels" not in visible or "territories" not in visible:
        return []
    out = []
    lc = K.LABEL_CLASSES["territory"]
    for p in tp["polities"]:
        if not p["label"] or not p["label"].strip():
            continue
        an = polity_anchor(tp, scene, frame, mw, mh, p)
        if an is None:
            continue
        out.append({"id": p["id"], "text": p["label"], "cls": "territory", "u": an[0], "v": an[1],
                    "rank": K.PRIORITY_RANK[p["priority"]] + lc["rank"], "mode": "area", "r": 0.0})
    return out


def legend_rows(rows: Sequence[Mapping[str, Any]], scene: Mapping[str, Any], tp: Mapping[str, Any],
                visible: Sequence[str]) -> List[Dict[str, Any]]:
    """The 2.1 legend rows with the territory rows in the territories slot: one swatch per polity, then the styles
    present (claims, approximate / conjectural borders, transition highlights, interpolated outlines). The generic
    empire / province row stays only for features of that kind that are not states."""
    rows = [dict(r) for r in rows]
    if "territories" not in visible:
        return rows
    plain = {f.get("kind") for f in scene.get("features") or [] if isinstance(f, Mapping)
             and f.get("kind") in TERRITORY_KINDS and not is_state(f)}
    rows = [r for r in rows if not (r["layer"] == "territories" and r["key"] in TERRITORY_KINDS and r["key"] not in plain)]
    upto = visible[:visible.index("territories") + 1]
    pos = 0
    while pos < len(rows) and rows[pos]["layer"] in upto and rows[pos]["key"] not in ("route_uncertain", "uncertain"):
        pos += 1
    add: List[Dict[str, Any]] = [{"key": "polity:" + p["id"], "layer": "territories", "text": p["label"] or p["id"]}
                                 for p in tp["polities"]]
    present = set()
    for s in tp["states"]:
        if s["status"] == "claimed":
            present.add("claimed")
        if s["boundary"] in ("approximate", "conjectural"):
            present.add(s["boundary"])
    for tr in tp["transitions"]:
        if tr["highlight"]:
            present.add(tr["highlight"])
        if tr["mode"] == "morph":
            present.add("morph")
    for k in LEGEND_ORDER:
        if k in present:
            add.append({"key": "territory_" + k, "layer": "territories", "text": LEGEND_TEXT[k]})
    return rows[:pos] + add + rows[pos:]


def chip_box(tp: Mapping[str, Any], cbox: Optional[Sequence[float]]) -> Optional[Tuple[float, float, float, float]]:
    """Viewport box [x, y, w, h] of the date chip (None without date labels): under the title cartouche, else where
    the cartouche would be. Width from the bundled-font metrics of the widest date label."""
    if not tp["chip"]:
        return None
    w = 0.0
    for c in tp["chip"]:
        x = L.text_width(c["text"], CHIP["size"], CHIP["weight"])
        if x > w:
            w = x
    x0 = L.CART_LEFT
    y0 = cbox[1] + cbox[3] + CHIP["gap"] if cbox else L.CART_TOP
    return (x0, y0, w + 2 * CHIP["pad_x"], CHIP["size"] * L.LINE_HEIGHT + 2 * CHIP["pad_y"])


# ------------------------------------------------------------------------------------------- validation
def _rings_unit(geom: Mapping[str, Any], frame: Any) -> List[List[Tuple[float, float]]]:
    f = K.to_unit_fn(frame, geom.get("space", "lonlat"))
    polys = [geom["coordinates"]] if geom.get("type") == K.POLYGON else geom["coordinates"]
    return [[tuple(f(q[0], q[1])) for q in ring] for poly in polys for ring in poly]


def _inside(rings: Sequence[Sequence[Tuple[float, float]]], x: float, y: float) -> bool:
    c = False
    for ring in rings:
        n = len(ring)
        for i in range(n - 1):
            (x1, y1), (x2, y2) = ring[i], ring[i + 1]
            if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                c = not c
    return c


def overlap_fraction(a: Sequence[Sequence[Tuple[float, float]]], b: Sequence[Sequence[Tuple[float, float]]]) -> float:
    """Share of the smaller polygon's grid samples (OVERLAP_GRID² over the common bounding box) that lie inside both
    (even-odd). Lint only: shared borders do not count, real overlaps do."""
    def box(r):
        xs = [p[0] for ring in r for p in ring]
        ys = [p[1] for ring in r for p in ring]
        return min(xs), min(ys), max(xs), max(ys)
    ax0, ay0, ax1, ay1 = box(a)
    bx0, by0, bx1, by1 = box(b)
    x0, y0, x1, y1 = min(ax0, bx0), min(ay0, by0), max(ax1, bx1), max(ay1, by1)
    if ax1 <= bx0 or bx1 <= ax0 or ay1 <= by0 or by1 <= ay0:
        return 0.0
    n = OVERLAP_GRID
    ina = inb = both = 0
    for i in range(n):
        x = x0 + (x1 - x0) * (i + 0.5) / n
        for j in range(n):
            y = y0 + (y1 - y0) * (j + 0.5) / n
            pa, pb = _inside(a, x, y), _inside(b, x, y)
            ina += pa
            inb += pb
            both += pa and pb
    small = min(ina, inb)
    return both / small if small else 0.0


def _visible_window(st: Mapping[str, Any]) -> Tuple[float, float]:
    a = st["appear"]["t0"] if st["appear"] is not None else 0.0
    if st["vanish"] is None:
        return a, math.inf
    return a, st["vanish"]["t0"] + st["vanish"]["d"]


def _start(v: Any) -> Optional[DT.HistDate]:
    return v.start if isinstance(v, DT.DateRange) and isinstance(v.start, DT.HistDate) else None


def _end(v: Any) -> Optional[DT.HistDate]:
    return v.end if isinstance(v, DT.DateRange) and isinstance(v.end, DT.HistDate) else None


def _label_issue(label: Any, want: Optional[DT.HistDate], p: str) -> Optional[Issue3]:
    """A date_label that reads as a date must match the date it announces (the new states' valid start)."""
    if want is None or not isinstance(label, str):
        return None
    try:
        shown = DT.parse_temporal(label)
    except DT.DateError:
        return None   # free text ("After Ipsus") is not compared
    if shown == want:
        return None
    if want.is_approximate and not getattr(shown, "is_approximate", True):
        return ("WARN", f"{p}.date_label", f"uncertain date shown as exact: '{label}' but the states it shows are valid "
                                           f"from '{DT.format_temporal(want)}'")
    return ("WARN", f"{p}.date_label", f"'{label}' does not match the valid start '{DT.format_temporal(want)}' of the "
                                       "states it shows")


ACTIONS_SINCE = (1, 6)  # contract minor that introduced reveal_territory / transition_territory (fields: FIELD_SINCE)


def territory_issues(scene: Mapping[str, Any], frame: Any = None, contract: Optional[Tuple[int, int, int]] = None) -> List[Issue3]:
    """(level, path, message) for polities, territory-state fields and the two territory event actions. The generic
    collection loop in validate.py has already checked ids, unknown keys, enums, sources and certainty."""
    out: List[Issue3] = []
    pols = scene.get("polities")
    feats = [f for f in scene.get("features") or [] if isinstance(f, Mapping)]
    pol_ids = [p["id"] for p in pols if isinstance(p, Mapping) and isinstance(p.get("id"), str)] if isinstance(pols, list) else []
    if isinstance(pols, list):
        for i, p in enumerate(pols):
            if not isinstance(p, Mapping):
                continue
            q = f"polities[{i}]"
            if "label_at" in p:
                la = p["label_at"]
                if frame is None:
                    out.append(("ERROR", f"{q}.label_at", "label_at is lon/lat and needs the scene's map: frame"))
                elif not (isinstance(la, (list, tuple)) and len(la) == 2 and all(_num(v) for v in la)
                          and -180 <= float(la[0]) <= 180 and -90 <= float(la[1]) <= 90):
                    out.append(("ERROR", f"{q}.label_at", f"label_at must be [lon, lat] in degrees, got {la!r}"))
            if "label" in p and not (isinstance(p["label"], str) and p["label"].strip()):
                out.append(("ERROR", f"{q}.label", "label must be non-empty text"))
            if not any(is_state(f) and f.get("polity") == p.get("id") for f in feats):
                out.append(("WARN", q, f"polity '{p.get('id')}' has no territory state (features with polity: {p.get('id')})"))
    if pols is not None and scene.get("map") is None:
        out.append(("ERROR", "polities", "'polities' needs a map: frame (projection + bounds) in the same scene"))
    states: Dict[str, Tuple[int, Mapping[str, Any]]] = {}
    valid: Dict[str, Any] = {}
    period = None
    if scene.get("period") is not None:
        try:
            period = DT.parse_temporal(scene["period"])
        except DT.DateError:
            period = None
    for i, f in enumerate(feats):
        q = f"features[{i}]"
        keys = [k for k in STATE_KEYS if k in f]
        if not keys:
            continue
        if f.get("kind") not in TERRITORY_KINDS:
            out.append(("ERROR", q, f"{', '.join(keys)}: territory-state fields belong on an empire / province feature, "
                                    f"not a {f.get('kind')}"))
            continue
        if "polity" not in f:
            out.append(("ERROR", q, f"{', '.join(keys)} without polity: a territory state names the polity it belongs to"))
            continue
        fid = str(f.get("id"))
        states[fid] = (i, f)
        if not pol_ids:
            out.append(("ERROR", f"{q}.polity", "territory states need the scene's polities: [{id, label}]"))
        elif f["polity"] not in pol_ids:
            close = difflib.get_close_matches(str(f["polity"]), pol_ids, n=1, cutoff=0.6)
            out.append(("ERROR", f"{q}.polity", f"'{f['polity']}' is not a declared polity" +
                        (f" (did you mean '{close[0]}'?)" if close else "")))
        if f.get("status") is not None and f["status"] not in STATUSES:
            out.append(("ERROR", f"{q}.status", f"status must be one of {', '.join(STATUSES)}"))
        if f.get("boundary") is not None and f["boundary"] not in BOUNDARIES:
            out.append(("ERROR", f"{q}.boundary", f"boundary must be one of {', '.join(BOUNDARIES)}"))
        if f.get("boundary") == "defined" and f.get("certainty") in K.UNCERTAIN:
            out.append(("WARN", f"{q}.boundary", f"a defined (crisp) border on a {f.get('certainty')} state shows more "
                                                 "than is known — use approximate or conjectural"))
        if "valid" not in f:
            out.append(("ERROR", q, f"territory state '{fid}' needs valid: the date range its outline holds "
                                    "(e.g. '301 BCE/281 BCE'; '..' open, '?' unknown end)"))
        else:
            try:
                v = DT.parse_temporal(f["valid"])
            except DT.DateError as e:
                out.append(("ERROR", f"{q}.valid", f"invalid date range {f['valid']!r}: {e}"))
                v = None
            if v is not None and not isinstance(v, DT.DateRange):
                out.append(("ERROR", f"{q}.valid", f"valid must be a range (start/end), got the single date "
                                                   f"'{DT.format_temporal(v)}'; write e.g. '{DT.format_temporal(v)}/..'"))
            elif v is not None:
                valid[fid] = v
                if period is not None and (DT.order_relation(period, v) == "reversed" or DT.order_relation(v, period) == "reversed"):
                    out.append(("WARN", f"{q}.valid", f"'{DT.format_temporal(v)}' lies outside the scene period "
                                                      f"'{DT.format_temporal(period)}'"))
        if f.get("label") is not None:
            out.append(("WARN", f"{q}.label", "a territory state's own label is not drawn: the polity's label is "
                                              "(one label per polity, faded with its states)"))
        g = f.get("geometry")
        if isinstance(g, Mapping) and g.get("type") not in K.AREAS:
            out.append(("ERROR", f"{q}.geometry.type", "a territory state is a polygon or multipolygon"))
    if len(states) > MAX_STATES:
        out.append(("ERROR", "features", f"{len(states)} territory states; at most {MAX_STATES} per scene"))

    evs = scene.get("events") if isinstance(scene.get("events"), list) else []
    appear: Dict[str, Tuple[str, float]] = {}
    gone: Dict[str, str] = {}
    trans: List[Tuple[int, Mapping[str, Any]]] = []
    for i, ev in enumerate(evs):
        if not isinstance(ev, Mapping):
            continue
        p = f"events[{i}]"
        act = ev.get("action")
        if act not in ACTIONS:
            for k in TRANSITION_KEYS:
                if k == "to" and act == "move_unit":  # 2.3 + 3.2 merge: move_unit's own `to` point (battle.py)
                    continue
                if k in ev:
                    out.append(("ERROR", f"{p}.{k}", f"'{k}' is only used by transition_territory events"))
            if "date_label" in ev:
                out.append(("WARN", f"{p}.date_label", "date_label is shown only for reveal_territory / transition_territory"))
            continue
        if contract is not None and contract[0] == ACTIONS_SINCE[0] and contract[:2] < ACTIONS_SINCE:
            out.append(("ERROR", f"{p}.action", f"'{act}' needs contract {C.CONTRACT_NAME}/{ACTIONS_SINCE[0]}.{ACTIONS_SINCE[1]}.0 "
                                                f"or newer (declared {C.CONTRACT_NAME}/{'.'.join(map(str, contract))})"))
        if frame is None:
            out.append(("ERROR", f"{p}.action", f"{act} needs map mode (a map: frame)"))
        t0 = CH.event_start(ev)
        if act == "reveal_territory":
            for k in TRANSITION_KEYS + ("targets",):
                if k in ev:
                    out.append(("ERROR", f"{p}.{k}", f"reveal_territory takes one target (a territory state), not '{k}'"))
            tg = ev.get("target")
            if tg is None:
                out.append(("ERROR", p, "reveal_territory needs a target (a territory state id)"))
            elif tg not in states:
                if any(str(f.get("id")) == tg for f in feats):
                    out.append(("ERROR", f"{p}.target", f"'{tg}' is not a territory state (an empire / province with polity)"))
            elif tg in appear:
                out.append(("ERROR", f"{p}.target", f"state '{tg}' already appears by event '{appear[tg][0]}'"))
            else:
                appear[tg] = (str(ev.get("id")), t0)
                li = _label_issue(ev.get("date_label"), _start(valid.get(tg)), p)
                if li:
                    out.append(li)
            continue
        # transition_territory
        for k in ("target", "targets", "stagger_s"):
            if k in ev:
                out.append(("ERROR", f"{p}.{k}", f"a transition names its states in from / to, not '{k}'"))
        change = ev.get("change")
        if change is None:
            out.append(("ERROR", p, f"transition_territory needs change: {' | '.join(CHANGES)}"))
        elif change not in CHANGES:
            out.append(("ERROR", f"{p}.change", f"change must be one of {', '.join(CHANGES)}"))
        mode = ev.get("mode", DEFAULT_MODE)
        if mode not in MODES:
            out.append(("ERROR", f"{p}.mode", f"mode must be one of {', '.join(MODES)}"))
        if "hold_s" in ev and not (_num(ev["hold_s"]) and 0 <= float(ev["hold_s"]) <= MAX_HOLD_S):
            out.append(("ERROR", f"{p}.hold_s", f"hold_s must be seconds in [0, {MAX_HOLD_S:g}]"))
        lists: Dict[str, List[str]] = {}
        for key in ("from", "to"):
            v = ev.get(key)
            if v is None:
                v = []
                if key == "from" or change != "loss":
                    out.append(("ERROR", p, f"transition_territory needs {key}: [state ids]"
                                + (" (to may be empty only for change: loss)" if key == "to" else "")))
            if not (isinstance(v, list) and all(isinstance(x, str) for x in v)):
                out.append(("ERROR", f"{p}.{key}", f"{key} must be a list of territory state ids"))
                v = []
            if len(set(v)) != len(v):
                out.append(("ERROR", f"{p}.{key}", f"{key} lists a state twice"))
            for k, sid in enumerate(v):
                if sid not in states:
                    known = any(str(f.get("id")) == sid for f in feats)
                    out.append(("ERROR", f"{p}.{key}[{k}]", f"'{sid}' is " + ("not a territory state (an empire / province "
                                "with polity)" if known else "not a declared feature")))
            lists[key] = [x for x in v if x in states]
        frm, to = lists["from"], lists["to"]
        if not ev.get("from"):
            pass
        elif ev.get("to") == [] and change != "loss":
            out.append(("ERROR", f"{p}.to", "to may be empty only for change: loss (the polity leaves the map)"))
        both = set(frm) & set(to)
        if both:
            out.append(("ERROR", p, f"{', '.join(sorted(both))} is in both from and to"))
        pf = {states[x][1].get("polity") for x in frm}
        pt = {states[x][1].get("polity") for x in to}
        if change == "expansion" and to:
            if len(pt) > 1:
                out.append(("ERROR", f"{p}.change", f"expansion grows one polity: to names {', '.join(sorted(map(str, pt)))} "
                                                    "(use fragmentation or replace)"))
            elif not (pt & pf):
                out.append(("ERROR", f"{p}.change", f"expansion grows a polity already on the map: '{next(iter(pt))}' has "
                                                    "no state in from (the states it absorbs may be listed there too)"))
        if change == "loss" and frm:
            lost = states[frm[0]][1].get("polity")
            if any(states[x][1].get("polity") == lost for x in to) and len([x for x in to if states[x][1].get("polity") == lost]) > 1:
                out.append(("WARN", f"{p}.change", f"loss leaves '{lost}' with several states; the highlight is their union"))
        if change == "fragmentation" and not (len(to) >= 2 and len(to) >= len(frm)):
            out.append(("ERROR", f"{p}.change", "fragmentation breaks states into more pieces (to: ≥ 2 and at least as many "
                                                "states as from; the neighbours that take the pieces may be listed on both sides)"))
        if change == "merge" and not (len(frm) >= 2 and 1 <= len(to) < len(frm)):
            out.append(("ERROR", f"{p}.change", "merge joins states into fewer (from: ≥ 2, to: at least 1 and fewer than from)"))
        if mode == "morph":
            if not (len(frm) == 1 and len(to) == 1):
                out.append(("ERROR", f"{p}.mode", "morph moves one outline onto one other (from: 1, to: 1); use crossfade"))
            elif states[frm[0]][1].get("polity") != states[to[0]][1].get("polity"):
                out.append(("ERROR", f"{p}.mode", "morph keeps one polity; a change of polity is a replacement (crossfade)"))
            else:
                sa = _structure(states[frm[0]][1])
                sb = _structure(states[to[0]][1])
                if sa is None or sb is None or sa != sb:
                    out.append(("ERROR", f"{p}.mode", f"morph needs outlines of identical structure (polygons / rings / "
                                                      f"vertices): '{frm[0]}' is {sa}, '{to[0]}' is {sb}; use crossfade — "
                                                      "an invented vertex correspondence would draw borders no source dates"))
        for x in to:
            if x in appear:
                out.append(("ERROR", f"{p}.to", f"state '{x}' already appears by event '{appear[x][0]}'"))
            else:
                appear[x] = (str(ev.get("id")), t0)
        for x in frm:
            if x in gone:
                out.append(("ERROR", f"{p}.from", f"state '{x}' already left the map in event '{gone[x]}'"))
            else:
                gone[x] = str(ev.get("id"))
        trans.append((i, ev))
        for a in frm:
            for b in to:
                sa, sb = _start(valid.get(a)), _start(valid.get(b))
                if sa is not None and sb is not None and sb.bounds()[1] < sa.bounds()[0]:
                    out.append(("WARN", p, f"'{b}' (valid from {DT.format_date(sb)}) is dated before '{a}' "
                                           f"(valid from {DT.format_date(sa)}), which it replaces"))
        if to:
            li = _label_issue(ev.get("date_label"), _start(valid.get(to[0])), p)
        else:
            li = _label_issue(ev.get("date_label"), _end(valid.get(frm[0])) if frm else None, p)
        if li:
            out.append(li)
    # a state leaving the map must be on it first
    for i, ev in trans:
        t0 = CH.event_start(ev)
        for x in _ids(ev.get("from")):
            if x in appear and appear[x][1] > t0:
                out.append(("ERROR", f"events[{i}].from", f"state '{x}' is not on the map yet at {t0:g} s "
                                                          f"(it appears with event '{appear[x][0]}' at {appear[x][1]:g} s)"))
    out.extend(_overlap_issues(scene, frame))
    return out


def _structure(f: Mapping[str, Any]) -> Optional[List[List[int]]]:
    g = f.get("geometry")
    if not isinstance(g, Mapping) or g.get("type") not in K.AREAS:
        return None
    try:
        polys = [g["coordinates"]] if g["type"] == K.POLYGON else g["coordinates"]
        return [[len(r) for r in poly] for poly in polys]
    except (TypeError, KeyError):
        return None


def _overlap_issues(scene: Mapping[str, Any], frame: Any) -> List[Issue3]:
    """WARN: two *controlled* states of different polities overlap in space while both are on the map."""
    try:
        tp = plan(scene, frame, 1.0, 1.0)
    except Exception:  # invalid data is reported elsewhere
        return []
    if tp is None:
        return []
    feats = {str(f.get("id")): f for f in scene.get("features") or [] if isinstance(f, Mapping)}
    held = [s for s in tp["states"] if s["status"] == "controlled"]
    same_tr = set()
    for tr in tp["transitions"]:
        for a in tr["from"]:
            for b in tr["to"]:
                same_tr.add((a, b))
                same_tr.add((b, a))
    out: List[Issue3] = []
    for k, a in enumerate(held):
        for b in held[k + 1:]:
            if a["polity"] == b["polity"] or (a["id"], b["id"]) in same_tr:
                continue
            wa, wb = _visible_window(a), _visible_window(b)
            if not (wa[0] < wb[1] and wb[0] < wa[1]):
                continue
            try:
                fr = overlap_fraction(_rings_unit(feats[a["id"]]["geometry"], frame), _rings_unit(feats[b["id"]]["geometry"], frame))
            except (TypeError, ValueError, KeyError, IndexError, ZeroDivisionError):
                continue
            if fr >= OVERLAP_MIN_FRACTION:
                out.append(("WARN", "features", f"controlled states '{a['id']}' ({a['polity']}) and '{b['id']}' ({b['polity']}) "
                                                f"overlap ({fr:.0%} of the smaller) while both are on the map — mark the "
                                                "competing one status: claimed, or correct an outline"))
    return out


def timing_issues(scene: Mapping[str, Any], duration: Optional[float]) -> List[Tuple[str, str]]:
    """Per slide: a reveal / transition must end inside the slide (ERROR); its highlight should fade inside (WARN)."""
    if duration is None:
        return []
    out = []
    for i, ev in enumerate(scene.get("events") if isinstance(scene.get("events"), list) else []):
        if not isinstance(ev, Mapping) or ev.get("action") not in ACTIONS:
            continue
        end = CH.event_start(ev) + _dur(ev)
        if end > duration + 1e-9:
            out.append(("ERROR", f"events[{i}]: {ev.get('action')} '{ev.get('id')}' ends at {end:g} s, after the slide's "
                                 f"duration {duration:g} s"))
        elif ev.get("action") == "transition_territory" and HIGHLIGHT.get(ev.get("change")):
            hold = float(ev["hold_s"]) if _num(ev.get("hold_s")) else DEFAULT_HOLD_S
            if end + hold + HIGHLIGHT_FADE_S > duration + 1e-9:
                out.append(("WARN", f"events[{i}]: the {HIGHLIGHT[ev['change']].replace('_', ' ')} highlight of "
                                    f"'{ev.get('id')}' is still showing when the slide ends ({duration:g} s)"))
    return out
