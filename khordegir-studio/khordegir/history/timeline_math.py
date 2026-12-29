"""Timeline engine math (Phase 4.1) — the Python twin of ``Stage.history.timeline`` in
``khordegir/templates/history_timeline/template.js``.

The ``history_timeline`` template draws a scene's ``chronology`` on a time axis: parallel ``lanes``, period bars for
ranges, point events, BCE/CE ticks, uncertain ends drawn honestly, a playhead and a camera over the time axis. Every
number the Stage draws comes from the functions below, written once here and once in JS with the same operations in
the same order; ``tests/test_history_timeline.py`` runs the JS in node and compares.

Time coordinate ``t`` (float years, astronomical numbering — internal only, never shown):
year ``ay`` covers ``[ay, ay + 1)``; 1 BCE = ``[0, 1)``, 1 CE = ``[1, 2)``. A month covers ``ay + (m-1)/12 … ay + m/12``,
a day ``1/372`` of a year inside its month (a fixed, calendar-free subdivision: dates are never converted, and the
axis has no sub-year resolution that would need one). A decade / century covers its stated bounds.

Uncertainty is drawn, never hidden (SCENE-DATA-CONTRACT §11.10):
* range end ``hard`` (day / month / year) — a crisp edge at the bound;
* ``circa`` — a feathered edge ``feather_px`` wide centred on the year (no invented width in years) + "c." in the label;
* ``band`` (decade / century) — the edge fades across the whole stated interval (the end lies somewhere inside it);
* ``open`` — the bar runs to the edge of the axis range and ends in a chevron (ongoing / unbounded);
* ``unknown`` — the bar stops at the last known value and continues as a dashed stub ``unknown_px`` long with "?".
Point events: exact = solid dot, circa = dashed ring, decade / century = a soft band over the stated interval.

Stacking: items of one lane are laid into rows by first fit on their *drawn* extent (bar or dot + label width
estimate) at the most zoomed-out view of the scene, sorted by (start, end, id) — deterministic, no overlap at any
zoom the camera reaches. Label widths are an explicit estimate (``char_em`` × font size × code points) and the Stage
clips a label to that width, so the estimate is a guarantee, not a hope.

Parity: + − × ÷, comparisons, floor/ceil are IEEE-identical in CPython and V8 → bit-identical; the camera's
geometric zoom uses ``exp`` / ``log`` (≤ 1e-12, like ``stage_math.camera_at``). Pure stdlib, no I/O, no clock.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from . import contract as C
from . import dates as DT
from .stage_math import DEFAULT_EASE, ease

# ---------------------------------------------------------------------------------------------- constants
# Exported to the Stage (stage_export → HISTORY_CONTRACT.timeline). Pixel values are for a 1080-px short side and
# scale with min(W, H) / 1080.
LAYOUT = {
    "margin_x": 64.0, "gutter": 250.0, "top": 200.0, "bottom": 130.0,
    "row_h": 76.0, "lane_pad": 12.0, "lane_gap": 10.0,
    "name_font": 24.0, "date_font": 17.0, "tick_font": 20.0, "char_em": 0.6,
    "name_y": 0.0, "bar_y": 30.0, "bar_h": 16.0, "date_y": 50.0, "dot_r": 9.0,
    "feather_px": 56.0, "unknown_px": 90.0, "gap_px": 22.0, "chevron_px": 18.0,
    "min_tick_px": 150.0, "era_tick_min": 0.6,
}
TICK_STEPS = (1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000, 2500, 5000, 10000, 20000, 25000, 50000, 100000)
MIN_SPAN_YEARS = 10.0
MAX_LANES = 6
MAX_ITEMS = 40
TIMELINE_KEYS = ("range", "view", "playhead")
VIEW_KEYS = ("from", "to", "at_s", "duration_s", "ease")
PLAYHEAD_KEYS = ("from", "to", "at_s", "duration_s", "ease")
EVENT_ACTIONS = ("reveal", "place", "highlight")  # what history_timeline does with scene events
CERTAINTY_NOTE = {"low": "uncertain", "disputed": "disputed", "unknown": "unknown"}
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")
DEFAULT_LANE = "_"


def scale_of(width: float, height: float) -> float:
    return (width if width < height else height) / 1080.0


# ---------------------------------------------------------------------------------------------- time positions
def date_span(d: DT.HistDate) -> Tuple[float, float]:
    """[lo, hi) of a date on the t axis."""
    ay = d.astro_year
    if d.precision == "day":
        return ay + (d.month - 1) / 12 + (d.day - 1) / 372, ay + (d.month - 1) / 12 + d.day / 372
    if d.precision == "month":
        return ay + (d.month - 1) / 12, ay + d.month / 12
    if d.precision in ("decade", "century"):
        (a, _, _), (b, _, _) = d.bounds()
        return float(a), float(b + 1)
    return float(ay), float(ay + 1)


def _end_style(d) -> str:
    if not isinstance(d, DT.HistDate):
        return str(d)  # open | unknown
    if d.precision == "circa":
        return "circa"
    if d.precision in ("decade", "century"):
        return "band"
    return "hard"


def geometry(v: DT.Temporal, domain: Tuple[float, float]) -> Dict[str, Any]:
    """What to draw for one chronology date, in t units (px-based extensions are added by ``extent``).

    point: {kind: point, lo, hi, at, style: hard|circa|band}
    range: {kind: range, start: {style, outer, inner}, end: {style, inner, outer}} — solid between the inners,
    fading between inner and outer (band), feathered around the inner (circa), chevron at the outer (open),
    dashed stub beyond the inner (unknown)."""
    if isinstance(v, DT.HistDate):
        lo, hi = date_span(v)
        return {"kind": "point", "lo": lo, "hi": hi, "at": (lo + hi) / 2, "style": _end_style(v)}
    dlo, dhi = domain
    s, e = v.start, v.end
    ss, es = _end_style(s), _end_style(e)
    if isinstance(s, DT.HistDate):
        a, b = date_span(s)
        s_outer, s_inner = a, (b if ss == "band" else a)
    else:
        s_outer = s_inner = dlo if ss == "open" else None
    if isinstance(e, DT.HistDate):
        a, b = date_span(e)
        e_inner, e_outer = (a if es == "band" else b), b
    else:
        e_inner = e_outer = dhi if es == "open" else None
    # an unknown end sits on the other end's inner edge (nothing known beyond it)
    if s_inner is None and e_inner is None:  # '?/?': nothing to place but the axis start
        s_inner = e_inner = dlo
    if s_inner is None:
        s_outer = s_inner = e_inner
    if e_inner is None:
        e_inner = e_outer = s_inner
    if s_inner > e_inner:  # two bands that overlap: meet in the middle, never cross
        mid = (s_inner + e_inner) / 2
        s_inner = e_inner = mid
    return {"kind": "range", "start": {"style": ss, "outer": s_outer, "inner": s_inner},
            "end": {"style": es, "inner": e_inner, "outer": e_outer}}


def known_span(v: DT.Temporal) -> Tuple[Optional[float], Optional[float]]:
    """[lo, hi) of what the date states (None for an open / unknown end) — for the axis-coverage check."""
    if isinstance(v, DT.HistDate):
        return date_span(v)
    lo = date_span(v.start)[0] if isinstance(v.start, DT.HistDate) else None
    hi = date_span(v.end)[1] if isinstance(v.end, DT.HistDate) else None
    return lo, hi


# ---------------------------------------------------------------------------------------------- display text
def _ordinal(n: int) -> str:
    suf = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suf}"


def display_year(year: int, era: str) -> str:
    return f"{year} {era}"


def year_label(t: float) -> str:
    """The year a t position falls in ('212 BCE', '1 CE'); never year 0."""
    y, era = DT.from_astronomical(int(math.floor(t)))
    return display_year(y, era)


def display_date(d: DT.HistDate) -> str:
    if d.precision == "century":
        s = f"{_ordinal(d.century)} century {d.era}"
    elif d.precision == "decade":
        s = f"{d.year}s {d.era}"
    else:
        s = display_year(d.year, d.era)
        if d.precision == "circa":
            s = "c. " + s
        if d.month is not None:
            s = MONTHS[d.month - 1] + " " + s
        if d.day is not None:
            s = f"{d.day} " + s
    if d.calendar != DT.DEFAULT_CALENDAR:
        s += f" ({d.calendar.replace('_', ' ')})"
    return s


def display_temporal(v: DT.Temporal) -> str:
    """Human text for the date line: '53 BCE', 'c. 550 BCE – 330 BCE', 'June 260 CE – ?', '224 CE – …'."""
    if isinstance(v, DT.HistDate):
        return display_date(v)

    def end(e) -> str:
        if isinstance(e, DT.HistDate):
            return display_date(e)
        return "…" if e == DT.OPEN else "?"
    return end(v.start) + " – " + end(v.end)


def date_line(item: Mapping[str, Any], v: DT.Temporal) -> str:
    """The small line under an item: its date_label (or the displayed date) + the certainty note."""
    lab = item.get("date_label")
    s = str(lab) if lab not in (None, "") else display_temporal(v)
    note = CERTAINTY_NOTE.get(str(item.get("certainty") or ""))
    return s + (" · " + note if note else "")


def label_x(lx: float, bar_right: float, w: float, pad: float) -> float:
    """A range whose start scrolled off the left edge keeps its label in view (at ``pad``), but never past its own
    bar end minus the label width — so the label stays inside the extent stacking reserved for it."""
    if lx >= pad:
        return lx
    lim = lx if lx > bar_right - w else bar_right - w
    return pad if pad < lim else lim


def text_width(text: str, font_px: float, char_em: float = LAYOUT["char_em"]) -> float:
    """Deterministic label-width estimate (the Stage clips each label to it). Counts code points."""
    return len(str(text)) * font_px * char_em


# ---------------------------------------------------------------------------------------------- axis + ticks
def frame(width: float, height: float) -> Dict[str, float]:
    k = scale_of(width, height)
    L = LAYOUT
    return {"k": k, "x0": (L["margin_x"] + L["gutter"]) * k, "x1": width - L["margin_x"] * k,
            "y0": L["top"] * k, "y1": height - L["bottom"] * k, "w": float(width), "h": float(height)}


def x_of(t: float, view: Sequence[float], fr: Mapping[str, float]) -> float:
    return fr["x0"] + (t - view[0]) * (fr["x1"] - fr["x0"]) / (view[1] - view[0])


def tick_step(ppy: float, min_px: float) -> int:
    """Smallest nice step (years) whose spacing is at least ``min_px``."""
    for s in TICK_STEPS:
        if s * ppy >= min_px:
            return s
    return TICK_STEPS[-1]


def ticks(lo: float, hi: float, step: int) -> List[Dict[str, Any]]:
    """Ticks in [lo, hi] at round historical years: k·step CE (t = k·step) and k·step BCE (t = 1 − k·step),
    k >= 1 — so there is never a year 0 — plus the era boundary '1 CE' (t = 1) when no tick is closer than
    ``era_tick_min`` × step. Sorted by t."""
    out: List[Dict[str, Any]] = []
    for k in range(max(1, math.ceil(lo / step)), math.floor(hi / step) + 1):
        out.append({"t": float(k * step), "year": k * step, "era": "CE"})
    for k in range(max(1, math.ceil((1 - hi) / step)), math.floor((1 - lo) / step) + 1):
        out.append({"t": float(1 - k * step), "year": k * step, "era": "BCE"})
    if lo <= 1 <= hi and all(abs(tk["t"] - 1) >= LAYOUT["era_tick_min"] * step for tk in out):
        out.append({"t": 1.0, "year": 1, "era": "CE"})
    out.sort(key=lambda tk: tk["t"])
    for tk in out:
        tk["label"] = display_year(tk["year"], tk["era"])
    return out


def axis_ticks(view: Sequence[float], fr: Mapping[str, float]) -> List[Dict[str, Any]]:
    ppy = (fr["x1"] - fr["x0"]) / (view[1] - view[0])
    step = tick_step(ppy, LAYOUT["min_tick_px"] * fr["k"])
    out = ticks(view[0], view[1], step)
    for tk in out:
        tk["x"] = x_of(tk["t"], view, fr)
        tk["step"] = step
    return out


# ---------------------------------------------------------------------------------------------- camera over time
def window(spec: Any) -> Tuple[float, float]:
    """A view endpoint ``{start, end}`` (dates) → (lo, hi) on the t axis. Raises DateError / ValueError."""
    if not isinstance(spec, Mapping) or "start" not in spec or "end" not in spec:
        raise ValueError("a view is {start: <date>, end: <date>}")
    lo = date_span(DT.parse_date(spec["start"]))[0]
    hi = date_span(DT.parse_date(spec["end"]))[1]
    if not lo < hi:
        raise ValueError("view end must be after its start")
    return lo, hi


def clamp_view(lo: float, hi: float, domain: Sequence[float]) -> Tuple[float, float]:
    """Span within [MIN_SPAN_YEARS, domain span]; the window never leaves the axis range."""
    dspan = domain[1] - domain[0]
    span = hi - lo
    span = MIN_SPAN_YEARS if span < MIN_SPAN_YEARS else span
    span = dspan if span > dspan else span
    c = (lo + hi) / 2
    half = span / 2
    c = domain[0] + half if c < domain[0] + half else domain[1] - half if c > domain[1] - half else c
    return c - half, c + half


def view_at(time: float, move: Optional[Mapping[str, Any]], domain: Sequence[float]) -> Tuple[float, float]:
    """Visible window at a time. ``move = {from: (lo, hi), to: (lo, hi), at_s, duration_s, ease}`` (windows already
    parsed); None = the whole axis range. Centre linear, span geometric, both by the eased progress."""
    if not move:
        return float(domain[0]), float(domain[1])
    a = clamp_view(move["from"][0], move["from"][1], domain)
    b = clamp_view(move["to"][0], move["to"][1], domain)
    dur = float(move.get("duration_s", 0.0))
    at = float(move.get("at_s", 0.0))
    p = 1.0 if dur <= 0 else (time - at) / dur
    e = ease(str(move.get("ease", DEFAULT_EASE)), p)
    ca, cb = (a[0] + a[1]) / 2, (b[0] + b[1]) / 2
    sa, sb = a[1] - a[0], b[1] - b[0]
    span = math.exp(math.log(sa) + (math.log(sb) - math.log(sa)) * e)
    c = ca + (cb - ca) * e
    return clamp_view(c - span / 2, c + span / 2, domain)


def widest_span(move: Optional[Mapping[str, Any]], domain: Sequence[float]) -> float:
    if not move:
        return domain[1] - domain[0]
    a = clamp_view(move["from"][0], move["from"][1], domain)
    b = clamp_view(move["to"][0], move["to"][1], domain)
    sa, sb = a[1] - a[0], b[1] - b[0]
    return sa if sa > sb else sb


def playhead_at(time: float, ph: Optional[Mapping[str, Any]]) -> Optional[float]:
    """Playhead t at a time; ``ph = {from: t, to: t, at_s, duration_s, ease}``; None before it starts / no playhead."""
    if not ph:
        return None
    at = float(ph.get("at_s", 0.0))
    if time < at:
        return None
    dur = float(ph.get("duration_s", 0.0))
    p = 1.0 if dur <= 0 else (time - at) / dur
    e = ease(str(ph.get("ease", "linear")), p)
    return ph["from"] + (ph["to"] - ph["from"]) * e


def event_start(ev: Mapping[str, Any], duration: Optional[float]) -> float:
    if ev.get("at_s") is not None:
        return float(ev["at_s"])
    if ev.get("at") is not None and duration:
        return float(ev["at"]) * float(duration)
    if ev.get("fallback_s") is not None:
        return float(ev["fallback_s"])
    return 0.0


def progress(time: float, ev: Optional[Mapping[str, Any]], duration: Optional[float], default: float = 1.0) -> float:
    """Eased progress of a reveal/highlight event at a time (``default`` when there is no event)."""
    if not ev:
        return default
    at = event_start(ev, duration)
    dur = float(ev.get("duration_s") or 0.0)
    p = 1.0 if dur <= 0 else (time - at) / dur
    if dur <= 0 and time < at:
        p = 0.0
    return ease(str(ev.get("ease") or "soft_out"), p)


# ---------------------------------------------------------------------------------------------- layout
def _extent(item: Dict[str, Any], ppy: float, k: float) -> Tuple[float, float]:
    """Drawn extent (t) of one item at ``ppy`` px/year: mark + label, with the px-sized decorations."""
    L = LAYOUT
    g = item["geom"]
    label_w = item["label_w"] / ppy
    if g["kind"] == "point":
        r = L["dot_r"] * k / ppy
        lo = (g["lo"] if g["style"] == "band" else g["at"] - r)
        hi = (g["hi"] if g["style"] == "band" else g["at"] + r)
        return lo, (hi if hi > lo + label_w else lo + label_w)
    s, e = g["start"], g["end"]
    lo = s["outer"]
    if s["style"] == "circa":
        lo = lo - L["feather_px"] * k / 2 / ppy
    elif s["style"] == "unknown":
        lo = lo - L["unknown_px"] * k / ppy
    hi = e["outer"]
    if e["style"] == "circa":
        hi = hi + L["feather_px"] * k / 2 / ppy
    elif e["style"] == "unknown":
        hi = hi + L["unknown_px"] * k / ppy
    elif e["style"] == "open":
        hi = hi + L["chevron_px"] * k / ppy
    label_lo = s["outer"]
    return lo, (hi if hi > label_lo + label_w else label_lo + label_w)


def prepare(scene: Mapping[str, Any]) -> Dict[str, Any]:
    """Parse a scene for drawing: domain, lanes, items (geometry + texts), view move, playhead, events.
    Raises DateError / ValueError on data lint would reject (lint runs first; this never guesses)."""
    tl = scene.get("timeline") or {}
    rng = tl.get("range") or {}
    domain = (date_span(DT.parse_date(rng["start"]))[0], date_span(DT.parse_date(rng["end"]))[1])
    lanes_in = [ln for ln in (scene.get("lanes") or []) if isinstance(ln, Mapping)]
    lanes = [{"id": str(ln["id"]), "label": str(ln.get("label") or ""), "color": str(ln.get("color") or "atlasInk")}
             for ln in lanes_in] or [{"id": DEFAULT_LANE, "label": "", "color": "atlasInk"}]
    lane_ids = {ln["id"] for ln in lanes}
    items = []
    for it in scene.get("chronology") or []:
        if not isinstance(it, Mapping):
            continue
        lane = str(it.get("lane") or DEFAULT_LANE) if lanes_in else DEFAULT_LANE
        if lane not in lane_ids:
            continue
        v = DT.parse_temporal(it["date"])
        name = str(it.get("label") or "")
        dl = date_line(it, v)
        items.append({"id": str(it["id"]), "lane": lane, "certainty": str(it.get("certainty") or ""),
                      "name": name, "date_text": dl, "geom": geometry(v, domain),
                      "name_w": text_width(name, LAYOUT["name_font"]), "date_w": text_width(dl, LAYOUT["date_font"])})
    view = None
    if isinstance(tl.get("view"), Mapping):
        vm = tl["view"]
        view = {"from": window(vm.get("from") or vm.get("to")), "to": window(vm.get("to") or vm.get("from")),
                "at_s": float(vm.get("at_s") or 0), "duration_s": float(vm.get("duration_s") or 0),
                "ease": str(vm.get("ease") or DEFAULT_EASE)}
    ph = None
    if isinstance(tl.get("playhead"), Mapping):
        pm = tl["playhead"]
        ph = {"from": date_span(DT.parse_date(pm["from"]))[0], "to": date_span(DT.parse_date(pm["to"]))[0],
              "at_s": float(pm.get("at_s") or 0), "duration_s": float(pm.get("duration_s") or 0),
              "ease": str(pm.get("ease") or "linear")}
    return {"domain": domain, "lanes": lanes, "items": items, "view": view, "playhead": ph}


def layout(prep: Mapping[str, Any], width: float, height: float) -> Dict[str, Any]:
    """Rows per lane (first fit at the widest view) and the vertical geometry. ``overflow`` > 0 = rows that do not
    fit (lint ERROR)."""
    fr = frame(width, height)
    k = fr["k"]
    L = LAYOUT
    ppy = (fr["x1"] - fr["x0"]) / widest_span(prep["view"], prep["domain"])
    gap = L["gap_px"] * k / ppy
    rows_of: Dict[str, int] = {}
    placed: Dict[str, Dict[str, Any]] = {}
    for lane in prep["lanes"]:
        mine = []
        for it in prep["items"]:
            if it["lane"] != lane["id"]:
                continue
            it = dict(it)
            it["label_w"] = (it["name_w"] if it["name_w"] > it["date_w"] else it["date_w"]) * k
            lo, hi = _extent(it, ppy, k)
            mine.append((lo, hi, it["id"], it))
        mine.sort(key=lambda m: (m[0], m[1], m[2]))
        ends: List[float] = []
        for lo, hi, iid, it in mine:
            row = None
            for r, last in enumerate(ends):
                if last + gap <= lo:
                    row = r
                    break
            if row is None:
                row = len(ends)
                ends.append(hi)
            else:
                ends[row] = hi
            placed[iid] = {"lane": lane["id"], "row": row, "lo": lo, "hi": hi}
        rows_of[lane["id"]] = len(ends) if ends else 1
    n = len(prep["lanes"])
    base = [rows_of[ln["id"]] * L["row_h"] * k + 2 * L["lane_pad"] * k for ln in prep["lanes"]]
    total = sum(base) + (n - 1) * L["lane_gap"] * k
    avail = fr["y1"] - fr["y0"]
    overflow = total - avail
    extra = 0.0
    if overflow < 0:
        extra = -overflow / n
        extra = L["row_h"] * k if extra > L["row_h"] * k else extra
    used = sum(base) + n * extra + (n - 1) * L["lane_gap"] * k
    y = fr["y0"] + (avail - used) / 2 if used < avail else fr["y0"]
    lanes_out = []
    for ln, h in zip(prep["lanes"], base):
        lanes_out.append({"id": ln["id"], "y": y, "h": h + extra, "rows": rows_of[ln["id"]]})
        y = y + h + extra + L["lane_gap"] * k
    lane_y = {ln["id"]: ln for ln in lanes_out}
    for iid, pl in placed.items():
        ln = lane_y[pl["lane"]]
        pl["y"] = ln["y"] + L["lane_pad"] * k + extra / 2 + pl["row"] * L["row_h"] * k
    return {"frame": fr, "ppy_min": ppy, "lanes": lanes_out, "items": placed,
            "overflow_px": overflow if overflow > 0 else 0.0,
            "rows": {lid: rows_of[lid] for lid in sorted(rows_of)}}


# ---------------------------------------------------------------------------------------------- lint
def _dur_ok(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def _date_or_issue(value: Any, where: str, out: List[Tuple[str, str]]) -> Optional[DT.HistDate]:
    try:
        return DT.parse_date(value)
    except DT.DateError as e:
        out.append(("ERROR", f"{where}: {e}"))
        return None


def _timed(spec: Mapping[str, Any], where: str, duration: Optional[float], out: List[Tuple[str, str]]) -> None:
    for key in ("at_s", "duration_s"):
        v = spec.get(key, 0)
        if not _dur_ok(v) or not 0 <= float(v) <= C.MAX_EVENT_DURATION_S:
            out.append(("ERROR", f"{where}.{key} must be a number of seconds in [0, {C.MAX_EVENT_DURATION_S:g}], got {v!r}"))
    e = spec.get("ease")
    if e is not None and e not in C.EASE_TOKENS:
        out.append(("ERROR", f"{where}.ease '{e}' is not a contract easing token ({', '.join(C.EASE_TOKENS)})"))
    if duration and _dur_ok(spec.get("at_s", 0)) and _dur_ok(spec.get("duration_s", 0)):
        end = float(spec.get("at_s", 0)) + float(spec.get("duration_s", 0))
        if end > duration + 1e-9:
            out.append(("ERROR", f"{where} ends at {end:g} s, after the slide's {duration:g} s"))


def timeline_issues(scene: Mapping[str, Any], duration: Optional[float] = None, width: float = 1920.0,
                    height: float = 1080.0) -> List[Tuple[str, str]]:
    """Lint rules for a ``history_timeline`` slide beyond ``validate_scene``: the ``timeline`` block (axis range,
    view, playhead), every chronology item inside the axis range, lanes named on every item, event actions and
    targets, every reveal / camera / playhead inside the slide duration, and the stacked rows fitting the frame."""
    out: List[Tuple[str, str]] = []
    tl = scene.get("timeline")
    if not isinstance(tl, Mapping):
        return [("ERROR", "timeline: {range: {start, end}} is required — the axis range is stated, never guessed")]
    for k in tl:
        if k not in TIMELINE_KEYS:
            out.append(("ERROR", f"timeline: unknown key '{k}' (expected {', '.join(TIMELINE_KEYS)})"))
    rng = tl.get("range")
    domain = None
    if not isinstance(rng, Mapping) or "start" not in rng or "end" not in rng:
        out.append(("ERROR", "timeline.range must be {start: <date>, end: <date>}"))
    else:
        for k in rng:
            if k not in ("start", "end"):
                out.append(("ERROR", f"timeline.range: unknown key '{k}'"))
        a = _date_or_issue(rng["start"], "timeline.range.start", out)
        b = _date_or_issue(rng["end"], "timeline.range.end", out)
        if a and b:
            domain = (date_span(a)[0], date_span(b)[1])
            if not domain[0] < domain[1]:
                out.append(("ERROR", "timeline.range: end must be after start"))
                domain = None
            elif domain[1] - domain[0] < MIN_SPAN_YEARS:
                out.append(("ERROR", f"timeline.range must span at least {MIN_SPAN_YEARS:g} years"))
    lanes = [ln for ln in (scene.get("lanes") or []) if isinstance(ln, Mapping)]
    lane_ids = {ln.get("id") for ln in lanes}
    if len(lanes) > MAX_LANES:
        out.append(("ERROR", f"lanes: {len(lanes)} lanes; a timeline shows at most {MAX_LANES}"))
    items = [it for it in (scene.get("chronology") or []) if isinstance(it, Mapping)]
    ids = {it.get("id") for it in items}
    if not items:
        out.append(("ERROR", "chronology: a timeline needs at least one dated item"))
    if len(items) > MAX_ITEMS:
        out.append(("ERROR", f"chronology: {len(items)} items; a timeline shows at most {MAX_ITEMS} (split the scene)"))
    for i, it in enumerate(items):
        if lanes and not it.get("lane"):
            out.append(("ERROR", f"chronology[{i}] '{it.get('id')}': lanes are declared, so every item names its lane"))
        if domain is None or it.get("date") is None:
            continue
        try:
            v = DT.parse_temporal(it["date"])
        except DT.DateError:
            continue  # validate_scene reports it
        lo, hi = known_span(v)
        if (lo is not None and lo < domain[0]) or (hi is not None and hi > domain[1]) or \
                (lo is not None and lo >= domain[1]) or (hi is not None and hi <= domain[0]):
            out.append(("ERROR", f"chronology[{i}] '{it.get('id')}' ({DT.format_temporal(v)}) lies outside timeline.range "
                                 f"({DT.format_temporal(DT.parse_date(rng['start']))} – {DT.format_temporal(DT.parse_date(rng['end']))}); "
                                 "widen the range — items are never clipped silently"))
    for key, keys in (("view", VIEW_KEYS), ("playhead", PLAYHEAD_KEYS)):
        spec = tl.get(key)
        if spec is None:
            continue
        if not isinstance(spec, Mapping):
            out.append(("ERROR", f"timeline.{key} must be a mapping {{{', '.join(keys)}}}"))
            continue
        for k in spec:
            if k not in keys:
                out.append(("ERROR", f"timeline.{key}: unknown key '{k}' (expected {', '.join(keys)})"))
        if "from" not in spec and "to" not in spec:
            out.append(("ERROR", f"timeline.{key} needs from and/or to"))
        _timed(spec, f"timeline.{key}", duration, out)
        for end in ("from", "to"):
            if end not in spec:
                continue
            if key == "view":
                try:
                    lo, hi = window(spec[end])
                except (DT.DateError, ValueError) as e:
                    out.append(("ERROR", f"timeline.view.{end}: {e}"))
                    continue
                if domain and (lo < domain[0] or hi > domain[1]):
                    out.append(("ERROR", f"timeline.view.{end} leaves timeline.range"))
                if hi - lo < MIN_SPAN_YEARS:
                    out.append(("ERROR", f"timeline.view.{end} must span at least {MIN_SPAN_YEARS:g} years"))
            else:
                d = _date_or_issue(spec[end], f"timeline.playhead.{end}", out)
                if d and domain and not domain[0] <= date_span(d)[0] <= domain[1]:
                    out.append(("ERROR", f"timeline.playhead.{end} lies outside timeline.range"))
    targets = ids | lane_ids
    for i, ev in enumerate(e for e in (scene.get("events") or []) if isinstance(e, Mapping)):
        p = f"events[{i}] '{ev.get('id')}'"
        if ev.get("action") not in EVENT_ACTIONS:
            out.append(("ERROR", f"{p}: action '{ev.get('action')}' is not drawn by history_timeline "
                                 f"(expected {', '.join(EVENT_ACTIONS)})"))
        t = ev.get("target")
        if t is not None and t not in targets:
            out.append(("ERROR", f"{p}: target '{t}' is not a chronology item or lane"))
        if ev.get("action") == "highlight" and t not in ids:
            out.append(("ERROR", f"{p}: highlight needs a chronology item target"))
        if duration:
            start = event_start(ev, duration)
            d = ev.get("duration_s")
            end = start + (float(d) if _dur_ok(d) else 0.0)
            if start >= duration or end > duration + 1e-9:
                out.append(("ERROR", f"{p} runs {start:g}–{end:g} s, outside the slide's {duration:g} s"))
    if not any(lvl == "ERROR" for lvl, _ in out) and domain is not None:
        try:
            lay = layout(prepare(scene), width, height)
        except (DT.DateError, ValueError, KeyError, TypeError):
            return out  # validate_scene reports the bad datum
        if lay["overflow_px"] > 0:
            rows = ", ".join(f"{k}: {v}" for k, v in lay["rows"].items())
            out.append(("ERROR", f"stacked rows do not fit the frame ({rows}; {lay['overflow_px']:.0f} px too tall) — "
                                 "fewer overlapping items per lane, more lanes, or a split scene"))
    return out
