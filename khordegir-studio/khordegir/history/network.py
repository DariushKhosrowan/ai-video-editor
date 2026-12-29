"""Historical networks — trade and migration: hubs, links, flows (Phase 4.2). Twin: ``stage/history-network.js``
(``Stage.history.network``), drawn by ``templates/history_map/template.js`` in map mode.

    network: {kind: trade, paths: schematic, pulse: major, flow: true}     # scene key (all optional)
    hubs:                                                                 # scene collection (claims)
      - {id: hub.petra, site: site.petra, importance: major, kind: caravan_city, certainty: high, source_refs: [...]}
    links:                                                                # scene collection (claims)
      - id: link.leuke_petra
        from: hub.leuke_kome
        to: hub.petra
        certainty: medium
        kind: trade                     # trade | migration | other
        direction: forward              # forward | reverse | both | unknown (unknown: no flow marks)
        goods: [incense, myrrh]         # trade; migrating `groups` for a migration link
        volume: {rank: unknown, certainty: unknown}   # ordinal / qualitative only — never an invented number
        via: [[36.2, 27.4]]             # optional intermediate lon/lat points; or curve: -0.5..0.5 (bend)
        date: c. 50 CE                  # optional; used by reveal order "date"
        source_refs: [src.periplus]
    events:
      - {id: ev.net, action: reveal_network, at_s: 1, duration_s: 1.2, stagger_s: 0.5, order: date, targets?: [...]}
      - {id: ev.path, action: highlight_path, path: [hub.a, hub.b, hub.c], at_s: 9, duration_s: 4}

* **Geometry**: a link runs from its ``from`` hub's site to its ``to`` hub's site (a place or point feature), through
  its ``via`` points, or as a quadratic curve (``curve`` × the chord, to the left of from → to) flattened into
  ``CURVE_STEPS`` straight pieces; measured in projected map px with the Phase 2.2 route arc-length code
  (``routes.measure`` / ``point_at``; only + − × ÷ and sqrt, so Python and V8 agree bit for bit).
* **Weight**: the line width keys the volume *rank* (``major | moderate | minor``), an ordinal claim with its own
  certainty, basis and sources; ``unknown`` (the default when ``volume`` is absent) is drawn faint, never as small.
  Numbers appear only as text in ``volume.label`` and then need sources.
* **Reveal**: ``reveal_network`` draws its links (all, or ``targets``) one after another, ``stagger_s`` apart, in data
  order or by ``date``; each link grows from → to over ``duration_s`` (arc length). An explicit ``place`` event on a
  link or hub wins. A hub appears with its first link (the ``to`` hub when that link arrives); anything never revealed
  appears with the map. **Flow** marks move along a revealed link at fixed arc positions that are a pure function of
  t (``particles``); ``both`` = two opposite streams side by side; ``unknown`` direction = none.
* **Pulse**: a ring that grows and fades every ``PULSE_PERIOD_S`` around major hubs (``network.pulse``).
* **Highlight**: ``highlight_path`` ramps a highlight on the links joining its hubs (or its link ``targets``) and
  dims the rest; it fades out ``HIGHLIGHT_FADE_S`` after the event.
"""
from __future__ import annotations

import difflib
import math
import re
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from . import cartography as K
from . import choreo as CH
from . import contract as C
from . import routes as R
from . import stage_math as M

NETWORK_KEYS = ("kind", "paths", "pulse", "flow")
NETWORK_KINDS = ("trade", "migration", "mixed")
PATH_MODES = ("schematic", "approximate")
PULSE_MODES = ("major", "all", "none")
HUB_KINDS = ("port", "market", "caravan_city", "capital", "city", "waystation", "origin", "destination", "gateway")
IMPORTANCE = ("major", "secondary", "minor")
LINK_KINDS = ("trade", "migration", "other")
DIRECTIONS = ("forward", "reverse", "both", "unknown")
RANKS = ("major", "moderate", "minor", "unknown")
VOLUME_KEYS = ("rank", "certainty", "basis", "source_refs", "note", "label")
VOLUME_BASIS = ("ancient_source", "modern_estimate", "editorial")
NETWORK_ACTIONS = ("reveal_network", "highlight_path")
ORDERS = ("listed", "date")
NETWORK_EVENT_KEYS = ("targets", "stagger_s", "order", "path")
MAX_HUBS = 40
MAX_LINKS = 80
MAX_VIA = 24
MAX_CURVE = 0.5
CURVE_STEPS = 16
DEFAULT_STAGGER_S = 0.35
DEFAULT_DRAW_S = 1.0          # a link nobody reveals is drawn over this long when the map appears
DEFAULT_EASE = "soft_in_out"
# drawing (template.js reads these through HISTORY_CONTRACT.network; widths / lengths in screen px unless "map px")
WIDTH_PX = {"major": 7.0, "moderate": 4.5, "minor": 2.5, "unknown": 3.0}
UNKNOWN_OPACITY = 0.55        # stroke opacity of a link whose volume is not known
SPACING = {"major": 48.0, "moderate": 72.0, "minor": 104.0, "unknown": 104.0}   # map px between flow marks
FLOW_SPEED = 56.0             # map px / s
FLOW_FADE_PX = 24.0           # map px: flow marks fade in / out near the link ends
MARK_LEN_PX = 9.0             # + the link width
BOTH_GAP_PX = 1.5             # the two streams of a `both` link sit ± (width / 2 + gap) from the line
HUB_RING_PX = {"major": 21.0, "secondary": 16.0, "minor": 12.0}
HUB_FADE_S = 0.5
PULSE_PERIOD_S = 2.4
PULSE_GROW_PX = 26.0
PULSE_OPACITY = 0.55
HIGHLIGHT_FADE_S = 0.5
HIGHLIGHT_EXTRA_PX = 8.0
HIGHLIGHT_OPACITY = 0.6
DIM_OPACITY = 0.3             # links / hubs off a highlighted path, at full highlight
LINK_COLORS = {"trade": "atlasRust", "migration": "atlasSea", "other": "atlasInkSoft"}
LEGEND_TEXT = {"net_trade": "Trade link", "net_migration": "Migration route", "net_other": "Link",
               "net_flow": "Moving marks: direction of flow",
               "net_width": "Line width: relative volume (qualitative)",
               "net_width_editorial": "Line width: relative volume (editorial ranking)",
               "net_unknown": "Volume not known", "net_uncertain": "Uncertain link",
               "net_undirected": "Direction not known (no flow marks)", "net_hub": "Hub (ring size: importance)",
               "net_schematic": "Link lines schematic, not exact tracks"}

Issue3 = Tuple[str, str, str]


def _num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def _list(v: Any) -> List[Any]:
    return v if isinstance(v, list) else []


def _maps(v: Any) -> List[Mapping[str, Any]]:
    return [x for x in _list(v) if isinstance(x, Mapping)]


def _close(x: Any, options: Sequence[str]) -> str:
    m = difflib.get_close_matches(str(x), list(options), n=1, cutoff=0.6)
    return f" (did you mean '{m[0]}'?)" if m else ""


def has_network(scene: Mapping[str, Any]) -> bool:
    return bool(_maps(scene.get("links")) or _maps(scene.get("hubs")))


def settings(scene: Mapping[str, Any]) -> Dict[str, Any]:
    n = scene.get("network") if isinstance(scene.get("network"), Mapping) else {}
    return {"kind": n.get("kind") if n.get("kind") in NETWORK_KINDS else "trade",
            "paths": n.get("paths") if n.get("paths") in PATH_MODES else "schematic",
            "pulse": n.get("pulse") if n.get("pulse") in PULSE_MODES else "major",
            "flow": n.get("flow") is not False}


def rank_of(link: Mapping[str, Any]) -> str:
    v = link.get("volume")
    r = v.get("rank") if isinstance(v, Mapping) else None
    return r if r in RANKS else "unknown"


# ------------------------------------------------------------------------------------------- dates (reveal order)
def date_key(value: Any) -> Optional[float]:
    """Start of a link's `date` on the timeline t axis (timeline_math.date_span; an open start sorts first);
    None when absent or unreadable (those links keep data order after the dated ones)."""
    from . import dates as DT
    from . import timeline_math as TM
    if value is None:
        return None
    try:
        v = DT.parse_temporal(value)
    except Exception:
        return None
    d = v if isinstance(v, DT.HistDate) else v.start
    if not isinstance(d, DT.HistDate):
        return -1.0e9
    return TM.date_span(d)[0]


# ------------------------------------------------------------------------------------------- geometry
def link_points(link: Mapping[str, Any], a: Sequence[float], b: Sequence[float], frame: Any,
                mw: float, mh: float) -> List[List[float]]:
    """Map-px vertices from hub a to hub b (both [u, v] normalised): via points, else the flattened curve."""
    p0 = [a[0] * mw, a[1] * mh]
    p1 = [b[0] * mw, b[1] * mh]
    via = link.get("via")
    if isinstance(via, list) and via:
        f = K.to_unit_fn(frame, "lonlat")
        out = [p0]
        for q in via:
            u, v = f(q[0], q[1])
            out.append([u * mw, v * mh])
        out.append(p1)
        return out
    c = float(link["curve"]) if _num(link.get("curve")) else 0.0
    if c == 0:
        return [p0, p1]
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    cx = (p0[0] + p1[0]) / 2 + c * dy       # left of from → to on a y-down map
    cy = (p0[1] + p1[1]) / 2 - c * dx
    out = []
    for k in range(CURVE_STEPS + 1):
        s = k / CURVE_STEPS
        w0 = (1 - s) * (1 - s)
        w1 = 2 * (1 - s) * s
        w2 = s * s
        out.append([w0 * p0[0] + w1 * cx + w2 * p1[0], w0 * p0[1] + w1 * cy + w2 * p1[1]])
    return out


# ------------------------------------------------------------------------------------------- timing
def _evt_start(ev: Mapping[str, Any]) -> float:
    return CH.event_start(ev)


def reveal_window(events: Any) -> Tuple[float, float]:
    """(start, duration) of the map's `reveal` (the template's rule: first reveal event; none → 0, 0.8)."""
    for ev in _maps(events):
        if ev.get("action") == "reveal":
            d = float(ev["duration_s"]) if _num(ev.get("duration_s")) and float(ev["duration_s"]) != 0 else 0.8
            return _evt_start(ev), d
    return 0.0, 0.8


def _sequence(ev: Mapping[str, Any], links: Sequence[Mapping[str, Any]], hub_ids: Sequence[str]) -> List[str]:
    tg = ev.get("targets")
    if isinstance(tg, list):
        ids = [str(x) for x in tg if isinstance(x, str)]
    else:
        ids = [str(l.get("id")) for l in links]
    if ev.get("order") == "date":
        by = {str(l.get("id")): l for l in links}
        keyed = []
        for i, x in enumerate(ids):
            k = date_key(by[x].get("date")) if x in by else None
            keyed.append((0 if k is not None else 1, k if k is not None else 0.0, i, x))
        keyed.sort()
        ids = [x for _, _, _, x in keyed]
    return ids


def plan(scene: Mapping[str, Any], frame: Any, mw: float, mh: float) -> Optional[Dict[str, Any]]:
    """Hubs (position, appear time, pulse), links (measured geometry, reveal window, width, colour, flow spacing)
    and highlights of a scene, or None without hubs / links."""
    if not has_network(scene):
        return None
    st = settings(scene)
    pos = CH.item_positions(scene, frame)
    hubs_in = [h for h in _maps(scene.get("hubs")) if isinstance(h.get("id"), str)]
    links_in = [l for l in _maps(scene.get("links")) if isinstance(l.get("id"), str)]
    hub_pos: Dict[str, List[float]] = {}
    for h in hubs_in:
        p = pos.get(str(h.get("site")))
        if p:
            hub_pos[h["id"]] = [p[0][0], p[0][1]]
    links_ok = [l for l in links_in if str(l.get("from")) in hub_pos and str(l.get("to")) in hub_pos
                and str(l.get("from")) != str(l.get("to"))]
    hub_ids = [h["id"] for h in hubs_in if h["id"] in hub_pos]
    events = _maps(scene.get("events"))
    r0, rd = reveal_window(events)
    default_t = r0 + rd
    # link reveal windows: explicit place > first reveal_network event > with the map
    win: Dict[str, Dict[str, Any]] = {}
    hub_t: Dict[str, float] = {}
    link_ids = [str(l["id"]) for l in links_ok]
    for ev in events:
        if ev.get("action") != "place" or not isinstance(ev.get("target"), str):
            continue
        tid = ev["target"]
        dur = float(ev["duration_s"]) if _num(ev.get("duration_s")) and float(ev["duration_s"]) > 0 else DEFAULT_DRAW_S
        if tid in link_ids and tid not in win:
            win[tid] = {"t0": _evt_start(ev), "dur": dur, "ease": ev.get("ease") if ev.get("ease") in M.EASES else DEFAULT_EASE}
        elif tid in hub_ids and tid not in hub_t:
            hub_t[tid] = _evt_start(ev)
    for ev in events:
        if ev.get("action") != "reveal_network":
            continue
        t0 = _evt_start(ev)
        dur = float(ev["duration_s"]) if _num(ev.get("duration_s")) and float(ev["duration_s"]) > 0 else DEFAULT_DRAW_S
        stg = float(ev["stagger_s"]) if _num(ev.get("stagger_s")) else DEFAULT_STAGGER_S
        ease = ev.get("ease") if ev.get("ease") in M.EASES else DEFAULT_EASE
        k = 0
        for x in _sequence(ev, links_ok, hub_ids):
            if x in link_ids:
                if x not in win:
                    win[x] = {"t0": t0 + stg * k, "dur": dur, "ease": ease}
                k += 1
            elif x in hub_ids:
                if x not in hub_t:
                    hub_t[x] = t0 + stg * k
                k += 1
    links: List[Dict[str, Any]] = []
    implicit: Dict[str, float] = {}
    for l in links_ok:
        lid = str(l["id"])
        w = win.get(lid) or {"t0": default_t, "dur": DEFAULT_DRAW_S, "ease": DEFAULT_EASE}
        a, b = str(l["from"]), str(l["to"])
        geo = R.measure([link_points(l, hub_pos[a], hub_pos[b], frame, mw, mh)])
        if geo["total"] <= 0:
            continue
        rank = rank_of(l)
        kind = l.get("kind") if l.get("kind") in LINK_KINDS else ("migration" if st["kind"] == "migration" else "trade")
        direction = l.get("direction") if l.get("direction") in DIRECTIONS else "forward"
        n = int(math.floor(geo["total"] / SPACING[rank]))
        n = n if n > 1 else 1
        label = None
        if isinstance(l.get("label"), str) and l["label"].strip():
            q = R.point_at(geo, geo["total"] / 2)
            label = {"u": q[0] / mw, "v": q[1] / mh, "t": w["t0"] + w["dur"], "text": l["label"]}
        links.append({"id": lid, "from": a, "to": b, "kind": kind, "color": LINK_COLORS[kind], "rank": rank,
                      "width": WIDTH_PX[rank], "certainty": l.get("certainty"),
                      "uncertain": l.get("certainty") in K.UNCERTAIN, "direction": direction, "geo": geo,
                      "win": w, "end": w["t0"] + w["dur"], "n": n, "sp": geo["total"] / n,
                      "flow": st["flow"] and direction != "unknown", "label": label})
        for hid, at in ((a, w["t0"]), (b, w["t0"] + w["dur"])):   # from-hub as the link leaves, to-hub as it arrives
            if hid not in implicit or at < implicit[hid]:
                implicit[hid] = at
    hubs: List[Dict[str, Any]] = []
    for h in hubs_in:
        if h["id"] not in hub_pos:
            continue
        imp = h.get("importance") if h.get("importance") in IMPORTANCE else "secondary"
        t = hub_t[h["id"]] if h["id"] in hub_t else implicit[h["id"]] if h["id"] in implicit else default_t
        pulse = st["pulse"] == "all" or (st["pulse"] == "major" and imp == "major")
        hubs.append({"id": h["id"], "site": str(h.get("site")), "u": hub_pos[h["id"]][0], "v": hub_pos[h["id"]][1],
                     "importance": imp, "kind": h.get("kind") if h.get("kind") in HUB_KINDS else "city",
                     "r": HUB_RING_PX[imp], "uncertain": h.get("certainty") in K.UNCERTAIN, "t": t, "pulse": pulse})
    return {"settings": st, "hubs": hubs, "links": links, "highlights": highlights(events, links),
            "end": max([x["end"] for x in links] + [0.0])}


def highlights(events: Sequence[Mapping[str, Any]], links: Sequence[Mapping[str, Any]]) -> List[Dict[str, Any]]:
    out = []
    for i, ev in enumerate(events):
        if ev.get("action") != "highlight_path":
            continue
        ids: List[str] = []
        hubs: List[str] = []
        path = ev.get("path")
        if isinstance(path, list):
            hubs = [str(x) for x in path if isinstance(x, str)]
            for a, b in zip(hubs, hubs[1:]):
                for l in links:
                    if (l["from"] == a and l["to"] == b) or (l["from"] == b and l["to"] == a):
                        if l["id"] not in ids:
                            ids.append(l["id"])
                        break
        for x in _list(ev.get("targets")):
            for l in links:
                if l["id"] == x and x not in ids:
                    ids.append(x)
                    for hh in (l["from"], l["to"]):
                        if hh not in hubs:
                            hubs.append(hh)
        t0 = _evt_start(ev)
        dur = float(ev["duration_s"]) if _num(ev.get("duration_s")) and float(ev["duration_s"]) > 0 else 0.0
        out.append({"id": str(ev.get("id") or f"highlight.{i}"), "t0": t0, "t1": t0 + dur, "links": ids, "hubs": hubs})
    return out


# ------------------------------------------------------------------------------------------- per-frame values
def progress(link: Mapping[str, Any], t: float) -> float:
    w = link["win"]
    if t < w["t0"]:
        return 0.0
    if w["dur"] <= 0:
        return 1.0
    return M.ease(w["ease"], (t - w["t0"]) / w["dur"])


def drawn(link: Mapping[str, Any], t: float) -> float:
    """Arc length drawn at t (map px); -1 before the link starts."""
    if t < link["win"]["t0"]:
        return -1.0
    return progress(link, t) * link["geo"]["total"]


def level(hl: Mapping[str, Any], t: float) -> float:
    """0 → 1 → 0 highlight ramp of one highlight_path event."""
    if t < hl["t0"]:
        return 0.0
    up = (t - hl["t0"]) / HIGHLIGHT_FADE_S
    up = 1.0 if up > 1 else up
    if t <= hl["t1"]:
        return up
    down = 1 - (t - hl["t1"]) / HIGHLIGHT_FADE_S
    down = 0.0 if down < 0 else down
    return up if up < down else down


def emphasis(net: Mapping[str, Any], t: float) -> Dict[str, Any]:
    """{links: id → (highlight level, alpha), hubs: id → alpha}: a highlighted item gets its level; every item off
    an active highlight is dimmed by the strongest highlight that leaves it out."""
    lk: Dict[str, List[float]] = {}
    hb: Dict[str, float] = {}
    for l in net["links"]:
        hi = 0.0
        dim = 0.0
        for h in net["highlights"]:
            v = level(h, t)
            if l["id"] in h["links"]:
                hi = v if v > hi else hi
            elif v > dim:
                dim = v
        lk[l["id"]] = [hi, 1 - (1 - DIM_OPACITY) * (dim if dim > hi else 0.0)]
    for x in net["hubs"]:
        on = 0.0
        dim = 0.0
        for h in net["highlights"]:
            v = level(h, t)
            if x["id"] in h["hubs"]:
                on = v if v > on else on
            elif v > dim:
                dim = v
        hb[x["id"]] = 1 - (1 - DIM_OPACITY) * (dim if dim > on else 0.0)
    return {"links": lk, "hubs": hb}


def particles(link: Mapping[str, Any], t: float) -> List[List[float]]:
    """Every flow mark of a link at t: [stream (+1 along from → to / −1 against), s, x, y, ux, uy, opacity] in map px.
    Fixed count per stream (n), evenly spaced (sp), moving FLOW_SPEED map px/s from the link's start; hidden (opacity
    0) before the link starts, beyond the drawn arc, or for links without flow. Pure function of t."""
    geo = link["geo"]
    L = geo["total"]
    n, sp = link["n"], link["sp"]
    streams = [] if not link["flow"] else [1.0] if link["direction"] == "forward" else [-1.0] \
        if link["direction"] == "reverse" else [1.0, -1.0]
    a = drawn(link, t)
    ph = FLOW_SPEED * (t - link["win"]["t0"]) / sp if a >= 0 else 0.0
    out: List[List[float]] = []
    for sgn in streams:
        for k in range(n):
            q = math.fmod(k + (0.5 if sgn < 0 and link["direction"] == "both" else 0.0) + ph, n) * sp
            s = q if sgn > 0 else L - q
            op = s / FLOW_FADE_PX
            e = (L - s) / FLOW_FADE_PX
            op = e if e < op else op
            op = 1.0 if op > 1 else 0.0 if op < 0 else op
            if a < 0 or s > a:
                op = 0.0
            p = R.point_at(geo, s)
            out.append([sgn, s, p[0], p[1], p[2] * sgn, p[3] * sgn, op])
    return out


def hub_state(hub: Mapping[str, Any], t: float) -> List[float]:
    """[ring opacity, pulse radius, pulse opacity] at t (screen px)."""
    op = (t - hub["t"]) / HUB_FADE_S
    op = 1.0 if op > 1 else 0.0 if op < 0 else op
    if not hub["pulse"] or t < hub["t"]:
        return [op, hub["r"], 0.0]
    f = math.fmod(t - hub["t"], PULSE_PERIOD_S) / PULSE_PERIOD_S
    return [op, hub["r"] + PULSE_GROW_PX * f, PULSE_OPACITY * (1 - f) * op]


# ------------------------------------------------------------------------------------------- legend + labels
def legend_rows(scene: Mapping[str, Any]) -> List[Dict[str, str]]:
    if not has_network(scene):
        return []
    st = settings(scene)
    links = [l for l in _maps(scene.get("links"))]
    rows: List[Dict[str, str]] = []
    kinds = []
    for l in links:
        k = l.get("kind") if l.get("kind") in LINK_KINDS else ("migration" if st["kind"] == "migration" else "trade")
        if k not in kinds:
            kinds.append(k)
    for k in LINK_KINDS:
        if k in kinds:
            rows.append({"key": "net_" + k, "layer": "network", "text": LEGEND_TEXT["net_" + k]})
    if st["flow"] and any(l.get("direction") != "unknown" for l in links):
        rows.append({"key": "net_flow", "layer": "network", "text": LEGEND_TEXT["net_flow"]})
    ranked = [l for l in links if rank_of(l) != "unknown"]
    if ranked:
        ed = any(isinstance(l.get("volume"), Mapping) and l["volume"].get("basis") == "editorial" for l in ranked)
        key = "net_width_editorial" if ed else "net_width"
        rows.append({"key": "net_width", "layer": "network", "text": LEGEND_TEXT[key]})
    if any(rank_of(l) == "unknown" for l in links):
        rows.append({"key": "net_unknown", "layer": "network", "text": LEGEND_TEXT["net_unknown"]})
    if any(l.get("certainty") in K.UNCERTAIN for l in links):
        rows.append({"key": "net_uncertain", "layer": "network", "text": LEGEND_TEXT["net_uncertain"]})
    if st["flow"] and any(l.get("direction") == "unknown" for l in links):
        rows.append({"key": "net_undirected", "layer": "network", "text": LEGEND_TEXT["net_undirected"]})
    if _maps(scene.get("hubs")):
        rows.append({"key": "net_hub", "layer": "network", "text": LEGEND_TEXT["net_hub"]})
    if links and st["paths"] == "schematic":
        rows.append({"key": "net_schematic", "layer": "network", "text": LEGEND_TEXT["net_schematic"]})
    return rows


def label_requests(net: Optional[Mapping[str, Any]], visible_layers: Sequence[str]) -> List[Dict[str, Any]]:
    """Link labels (class `route`, at the middle of the link's arc) for the 2.1 placer."""
    if not net or "labels" not in visible_layers:
        return []
    lc = K.LABEL_CLASSES["route"]
    out = []
    for l in net["links"]:
        if l["label"] is None:
            continue
        out.append({"id": l["id"], "text": l["label"]["text"], "cls": "route",
                    "u": l["label"]["u"], "v": l["label"]["v"],
                    "rank": K.PRIORITY_RANK["secondary"] + lc["rank"], "mode": "area", "r": 0.0})
    return out


def ring_boxes(net: Mapping[str, Any], cams: Sequence[Mapping[str, float]], vp: Mapping[str, float]
               ) -> List[List[Tuple[float, float, float, float]]]:
    """Per hub, its ring's viewport box at every camera sample (labels never cover a hub ring)."""
    out = []
    for h in net["hubs"]:
        r = h["r"] + 2
        boxes = []
        for c in cams:
            x, y = M.to_viewport(h["u"], h["v"], c, vp)
            boxes.append((x - r, y - r, 2 * r, 2 * r))
        out.append(boxes)
    return out


def widen_hub_labels(reqs: List[Dict[str, Any]], net: Mapping[str, Any]) -> None:
    """A hub site's point label is offset from the ring, not from the (smaller) site symbol."""
    ring = {h["site"]: h["r"] + 2 for h in net["hubs"]}
    for q in reqs:
        if q["mode"] == "point" and q["id"] in ring and ring[q["id"]] > q["r"]:
            q["r"] = ring[q["id"]]


# ------------------------------------------------------------------------------------------- lint
_DIGIT = re.compile(r"\d")


def network_issues(scene: Mapping[str, Any], frame: Any = None, sources: Optional[Sequence[str]] = None,
                   declared: Optional[Tuple[int, ...]] = None) -> List[Issue3]:
    """(level, path, message) for the Phase 4.2 network data. Generic checks (required keys, enums, certainty vs
    sources, dates, declared source ids) are done by validate_scene from contract.SCENE_COLLECTIONS."""
    out: List[Issue3] = []
    net = scene.get("network")
    hubs = scene.get("hubs")
    links = scene.get("links")
    evs = _maps(scene.get("events"))
    uses = any(e.get("action") in NETWORK_ACTIONS for e in evs)
    if net is None and hubs is None and links is None and not uses:
        return out
    if declared is not None and tuple(declared[:2]) < (1, 8) and declared[0] == 1:  # HSD 1.8 (Phase 4.2 merge, after 2.3 + 3.2)
        raw = scene.get("events") if isinstance(scene.get("events"), list) else []
        for i, ev in enumerate(raw):
            if isinstance(ev, Mapping) and ev.get("action") in NETWORK_ACTIONS:
                out.append(("ERROR", f"events[{i}].action", f"'{ev.get('action')}' needs contract hsd/1.8.0 or newer "
                                                            f"(declared hsd/{'.'.join(map(str, declared))})"))
    if net is not None:
        if not isinstance(net, Mapping):
            out.append(("ERROR", "network", f"network must be a mapping of {', '.join(NETWORK_KEYS)}"))
        else:
            for k, v in net.items():
                if k not in NETWORK_KEYS:
                    out.append(("ERROR", f"network.{k}", f"unknown network key '{k}' (expected {', '.join(NETWORK_KEYS)})"))
            for k, opts in (("kind", NETWORK_KINDS), ("paths", PATH_MODES), ("pulse", PULSE_MODES)):
                if k in net and net[k] not in opts:
                    out.append(("ERROR", f"network.{k}", f"invalid {k} '{net[k]}' (expected {', '.join(opts)})" + _close(net[k], opts)))
            if "flow" in net and not isinstance(net["flow"], bool):
                out.append(("ERROR", "network.flow", "flow must be true or false"))
        if not _maps(links) and not _maps(hubs):
            out.append(("WARN", "network", "network settings without hubs or links"))
    places = {str(p.get("id")) for p in _maps(scene.get("places"))}
    points = {str(f.get("id")) for f in _maps(scene.get("features"))
              if isinstance(f.get("geometry"), Mapping) and f["geometry"].get("type") == K.POINT}
    hub_ids: List[str] = []
    sites: Dict[str, str] = {}
    hl = _list(hubs)
    if len(hl) > MAX_HUBS:
        out.append(("ERROR", "hubs", f"{len(hl)} hubs (at most {MAX_HUBS} per scene)"))
    for i, h in enumerate(hl):
        if not isinstance(h, Mapping):
            continue
        p = f"hubs[{i}]"
        hid = str(h.get("id"))
        hub_ids.append(hid)
        site = h.get("site")
        if site is not None:
            if not isinstance(site, str) or (site not in places and site not in points):
                out.append(("ERROR", f"{p}.site", f"'{site}' is not a place or point feature of this scene"
                            + _close(site, sorted(places | points))))
            elif site in sites:
                out.append(("ERROR", f"{p}.site", f"site '{site}' is already the site of hub '{sites[site]}'"))
            else:
                sites[site] = hid
        if "importance" in h and h["importance"] not in IMPORTANCE:
            out.append(("ERROR", f"{p}.importance", f"invalid importance '{h['importance']}' (expected {', '.join(IMPORTANCE)})"))
        if "kind" in h and h["kind"] not in HUB_KINDS:
            out.append(("ERROR", f"{p}.kind", f"invalid hub kind '{h['kind']}' (expected {', '.join(HUB_KINDS)})" + _close(h["kind"], HUB_KINDS)))
        if h.get("certainty") in K.UNCERTAIN and not (isinstance(h.get("note"), str) and h["note"].strip()):
            out.append(("WARN", p, f"uncertain hub ({h.get('certainty')}) '{hid}' has no note saying why"))
    ll = _list(links)
    if len(ll) > MAX_LINKS:
        out.append(("ERROR", "links", f"{len(ll)} links (at most {MAX_LINKS} per scene)"))
    if ll and not hub_ids:
        out.append(("ERROR", "links", "links need hubs: declare the hubs they join"))
    pairs: Dict[Tuple[str, str, str], str] = {}
    link_ids: List[str] = []
    linked = set()
    for i, l in enumerate(ll):
        if not isinstance(l, Mapping):
            continue
        p = f"links[{i}]"
        lid = str(l.get("id"))
        link_ids.append(lid)
        ends = []
        for k in ("from", "to"):
            v = l.get(k)
            if v is None:
                continue
            if v not in hub_ids:
                out.append(("ERROR", f"{p}.{k}", f"'{v}' is not a declared hub id" + _close(v, hub_ids)))
            else:
                ends.append(str(v))
                linked.add(str(v))
        if len(ends) == 2 and ends[0] == ends[1]:
            out.append(("ERROR", p, "a link joins two different hubs (from = to)"))
        if len(ends) == 2:
            key = (ends[0], ends[1], str(l.get("kind") or ""))
            if key in pairs:
                out.append(("WARN", p, f"'{lid}' repeats link '{pairs[key]}' ({ends[0]} → {ends[1]})"))
            else:
                pairs[key] = lid
        if "kind" in l and l["kind"] not in LINK_KINDS:
            out.append(("ERROR", f"{p}.kind", f"invalid link kind '{l['kind']}' (expected {', '.join(LINK_KINDS)})"))
        if "direction" in l and l["direction"] not in DIRECTIONS:
            out.append(("ERROR", f"{p}.direction", f"invalid direction '{l['direction']}' (expected {', '.join(DIRECTIONS)})"))
        for k in ("goods", "groups"):
            if k in l:
                v = l[k]
                if not (isinstance(v, list) and v and all(isinstance(x, str) and x.strip() for x in v)):
                    out.append(("ERROR", f"{p}.{k}", f"{k} must be a non-empty list of names"))
        kind = l.get("kind") or ("migration" if isinstance(net, Mapping) and net.get("kind") == "migration" else "trade")
        if "goods" in l and kind == "migration":
            out.append(("WARN", f"{p}.goods", "goods on a migration link (migrating groups go in groups)"))
        if "groups" in l and kind == "trade":
            out.append(("WARN", f"{p}.groups", "groups on a trade link (traded goods go in goods)"))
        if "via" in l and "curve" in l:
            out.append(("ERROR", p, "give either via points or curve, not both"))
        if "via" in l:
            v = l["via"]
            if not (isinstance(v, list) and 0 < len(v) <= MAX_VIA):
                out.append(("ERROR", f"{p}.via", f"via must be a list of 1–{MAX_VIA} [lon, lat] points"))
            else:
                proj = frame.projection if frame is not None else None
                for j, q in enumerate(v):
                    msg = K._position_issue(q, "lonlat", proj)
                    if msg:
                        out.append(("ERROR", f"{p}.via[{j}]", msg))
        if "curve" in l and not (_num(l["curve"]) and abs(float(l["curve"])) <= MAX_CURVE):
            out.append(("ERROR", f"{p}.curve", f"curve must be a bend in [-{MAX_CURVE:g}, {MAX_CURVE:g}] (× the chord)"))
        cert = l.get("certainty")
        note = isinstance(l.get("note"), str) and l["note"].strip()
        if cert in K.UNCERTAIN and not note:
            out.append(("WARN", p, f"uncertain link ({cert}) '{lid}' has no note saying why"))
        if cert == "disputed" and len(set(_list(l.get("source_refs")))) < 2 and not note:
            out.append(("WARN", p, "disputed link cites fewer than two sources — cite the sources that disagree"))
        if "volume" in l:
            out.extend(_volume_issues(lid, l["volume"], f"{p}.volume", sources))
    for i, h in enumerate(hl):
        if isinstance(h, Mapping) and str(h.get("id")) not in linked and ll:
            out.append(("WARN", f"hubs[{i}]", f"hub '{h.get('id')}' has no links"))
    # events
    revealed: Dict[str, str] = {}
    net_ids = set(hub_ids) | set(link_ids)
    for i, ev in enumerate(_list(scene.get("events"))):
        if not isinstance(ev, Mapping):
            continue
        p = f"events[{i}]"
        act = ev.get("action")
        if act not in NETWORK_ACTIONS:
            for k in ("order", "path"):
                if k == "path" and act == "move_unit":  # Phase 3.2: move_unit's own `path` (points; battle.py)
                    continue
                if k in ev:
                    out.append(("ERROR", f"{p}.{k}", f"'{k}' is only used by reveal_network / highlight_path events"))
            continue
        if not ll:
            out.append(("ERROR", f"{p}.action", f"{act} needs links in the scene"))
        if "target" in ev:
            out.append(("ERROR", f"{p}.target", f"{act} takes targets (a list) or no target, not target"))
        tg = ev.get("targets")
        if tg is not None:
            if not (isinstance(tg, list) and tg and all(isinstance(x, str) for x in tg)):
                out.append(("ERROR", f"{p}.targets", "targets must be a non-empty list of hub / link ids"))
                tg = []
            elif len(set(tg)) != len(tg):
                out.append(("ERROR", f"{p}.targets", "targets lists an id twice"))
            for j, x in enumerate(tg):
                if x not in net_ids:
                    out.append(("ERROR", f"{p}.targets[{j}]", f"'{x}' is not a hub or link of this scene" + _close(x, sorted(net_ids))))
                elif act == "highlight_path" and x not in link_ids:
                    out.append(("ERROR", f"{p}.targets[{j}]", f"highlight_path targets are links; '{x}' is a hub (use path)"))
        if "stagger_s" in ev and not (_num(ev["stagger_s"]) and 0 <= float(ev["stagger_s"]) <= 30):
            out.append(("ERROR", f"{p}.stagger_s", "stagger_s must be seconds in [0, 30]"))
        if act == "reveal_network":
            if "path" in ev:
                out.append(("ERROR", f"{p}.path", "path belongs on a highlight_path event"))
            if "order" in ev and ev["order"] not in ORDERS:
                out.append(("ERROR", f"{p}.order", f"invalid order '{ev['order']}' (expected {', '.join(ORDERS)})"))
            if ev.get("order") == "date":
                ids = tg if isinstance(tg, list) else link_ids
                by = {str(l.get("id")): l for l in ll if isinstance(l, Mapping)}
                undated = [x for x in ids if x in by and date_key(by[x].get("date")) is None]
                if undated:
                    out.append(("WARN", f"{p}.order", f"order: date, but {len(undated)} link(s) have no readable date "
                                                      f"and are revealed last in data order: {', '.join(undated)}"))
            for x in (tg if isinstance(tg, list) else link_ids):
                if x in revealed:
                    out.append(("WARN", p, f"'{x}' is already revealed by event '{revealed[x]}' (the first one wins)"))
                else:
                    revealed[x] = str(ev.get("id"))
        else:
            for k in ("order",):
                if k in ev:
                    out.append(("ERROR", f"{p}.{k}", f"'{k}' belongs on a reveal_network event"))
            path = ev.get("path")
            if path is None and tg is None:
                out.append(("ERROR", p, "highlight_path needs path (hub ids in order) or targets (link ids)"))
            if path is not None:
                if not (isinstance(path, list) and len(path) >= 2 and all(isinstance(x, str) for x in path)):
                    out.append(("ERROR", f"{p}.path", "path must list at least two hub ids in order"))
                else:
                    for j, x in enumerate(path):
                        if x not in hub_ids:
                            out.append(("ERROR", f"{p}.path[{j}]", f"'{x}' is not a declared hub id" + _close(x, hub_ids)))
                    for j, (a, b) in enumerate(zip(path, path[1:])):
                        if a in hub_ids and b in hub_ids and not any(
                                isinstance(l, Mapping) and {str(l.get("from")), str(l.get("to"))} == {a, b} for l in ll):
                            out.append(("ERROR", f"{p}.path[{j + 1}]", f"no link joins '{a}' and '{b}' (a path follows links)"))
    return out


def _volume_issues(lid: str, v: Any, p: str, sources: Optional[Sequence[str]]) -> List[Issue3]:
    out: List[Issue3] = []
    if not isinstance(v, Mapping):
        return [("ERROR", p, "volume must be a mapping {rank, certainty, basis?, source_refs?, note?, label?} — "
                             "ordinal / qualitative, never an invented number")]
    for k in v:
        if k not in VOLUME_KEYS:
            hint = " (a volume is a rank; write a sourced figure as text in label)" if k in ("value", "range", "amount") else ""
            out.append(("ERROR", f"{p}.{k}", f"unknown volume key '{k}' (expected {', '.join(VOLUME_KEYS)})" + hint))
    rank = v.get("rank")
    if rank is None:
        out.append(("ERROR", p, "volume needs rank (major | moderate | minor | unknown)"))
    elif rank not in RANKS:
        out.append(("ERROR", f"{p}.rank", f"invalid rank '{rank}' (expected {', '.join(RANKS)})"))
    cert = v.get("certainty")
    if cert is None:
        out.append(("ERROR", p, "volume needs its own certainty (a volume is a claim of its own)"))
    elif cert not in C.CERTAINTY:
        out.append(("ERROR", f"{p}.certainty", f"invalid certainty '{cert}' (expected {', '.join(C.CERTAINTY)})"))
    if "basis" in v and v["basis"] not in VOLUME_BASIS:
        out.append(("ERROR", f"{p}.basis", f"invalid basis '{v['basis']}' (expected {', '.join(VOLUME_BASIS)})"))
    refs = v.get("source_refs")
    if refs is not None and not (isinstance(refs, list) and all(isinstance(x, str) for x in refs)):
        out.append(("ERROR", f"{p}.source_refs", "source_refs must be a list of source ids"))
        refs = None
    elif refs is not None and sources is not None:
        for x in refs:
            if x not in sources:
                out.append(("ERROR", f"{p}.source_refs", f"'{x}' is not a declared source id"))
    has_refs = bool(refs)
    if rank in ("major", "moderate", "minor") and cert in C.ASSERTIVE_CERTAINTY and not has_refs:
        out.append(("ERROR", p, f"volume rank '{rank}' of '{lid}' asserts certainty '{cert}' without its own source_refs"))
    if rank in ("major", "moderate", "minor") and "basis" not in v:
        out.append(("WARN", p, f"volume rank '{rank}' of '{lid}' has no basis (ancient_source | modern_estimate | editorial)"))
    if v.get("basis") == "editorial" and not (isinstance(v.get("note"), str) and v["note"].strip()):
        out.append(("WARN", p, "an editorial volume ranking needs a note saying what it rests on"))
    label = v.get("label")
    if label is not None and not isinstance(label, str):
        out.append(("ERROR", f"{p}.label", "label must be text"))
    elif isinstance(label, str) and _DIGIT.search(label):
        if not has_refs:
            out.append(("ERROR", f"{p}.label", "a figure in a volume label needs the volume's own source_refs "
                                               "(never an invented number)"))
        elif cert not in ("high",) and not re.search(r"\b(c\.|about|reportedly|according|claims?|says?|:)", label, re.I):
            out.append(("WARN", f"{p}.label", "a figure shown with certainty below high — attribute it in the label "
                                              "(e.g. 'Strabo: …') so it does not read as exact"))
    return out


def network_timing_issues(scene: Mapping[str, Any], frame: Any, duration: Optional[float]) -> List[Tuple[str, str]]:
    """Per slide: links finish drawing and highlights end inside the slide."""
    out: List[Tuple[str, str]] = []
    if duration is None or frame is None or not has_network(scene):
        return out
    net = plan(scene, frame, frame.width, frame.height)
    if not net:
        return out
    for l in net["links"]:
        if l["end"] > duration + 1e-9:
            out.append(("ERROR", f"link '{l['id']}' is still drawing at {l['end']:g} s, past the end of the slide ({duration:g} s)"))
    for h in net["highlights"]:
        if h["t1"] > duration + 1e-9:
            out.append(("ERROR", f"highlight '{h['id']}' ends at {h['t1']:g} s, past the end of the slide ({duration:g} s)"))
    return out
