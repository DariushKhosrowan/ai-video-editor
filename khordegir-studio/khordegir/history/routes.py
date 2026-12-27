"""Route animation for history_map map mode (Phase 2.2). Twin: ``stage/history-carto.js`` (``Cc.routes``).

A route is a ``road`` / ``trade_route`` / ``military_route`` feature (line or multiline). Animating it:

    events:
      - {id: ev.march, action: reveal_route, target: route.march, at_s: 1, duration_s: 6, ease: linear,
         route_style: {head: true, chevrons: true, ghost: false, trail_px: 120}}
      - {id: ev.more, action: reveal_route, targets: [route.a, route.b], stagger_s: 0.8, at_s: 8, duration_s: 3}
      - {id: ev.follow, action: follow_route, target: route.march, at_s: 1, duration_s: 6, zoom: 2.4,
         offset: [0.08, 0], smooth: 0.03, blend_s: 0.8}
    features:
      - {id: route.march, kind: military_route, certainty: medium, source_refs: [...],
         geometry: {type: line, coordinates: [...]},
         segments: [{from: 3, to: 5, certainty: disputed, source_refs: [...], note: "..."}],   # per-segment certainty
         waypoints: [site.a, site.b]}                                                          # revealed as passed

* **Arc length** in projected map pixels (normalised u × map width, v × map height — the space the line is drawn in,
  straight between projected vertices). Lengths use ``sqrt`` (IEEE-exact), so Python and V8 agree bit for bit.
  A multiline's parts are walked in order; the jump between parts has no length and is never drawn.
* **Progress** p(t) = ease(token, (t − at) / duration) of the route's ``reveal_route`` event (a ``follow_route`` on a
  route nobody reveals reveals it itself); the head is at arc length p × total. Before ``at`` nothing is drawn.
* **Segments**: vertex index ranges ``[from, to)`` → segment certainty (default: the feature's). The line is drawn
  as runs of equal certainty; uncertain runs (low / disputed / unknown) are dashed over a soft uncertainty band.
* **Chevrons** every ``CHEVRON_SPACING`` map px along the path (fixed positions: they never slide), shown once the
  head passed them; **waypoints** (place / point-feature ids) and the route's label appear when the head passes the
  nearest point of the route (``pass_time``, a fixed 40-step bisection of the ease).
* **Follow**: the camera centre = the (smoothed: mean of ``FOLLOW_SMOOTH_SAMPLES`` points within ± smooth × length)
  head, shifted so the head sits at ``offset`` (viewport fractions from the centre), at the event's ``zoom``
  (default: the zoom it starts from); the first ``blend_s`` seconds ease in from the previous view.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from . import cartography as K
from . import choreo as CH
from . import contract as C
from . import stage_math as M

ROUTE_KINDS = ("road", "trade_route", "military_route")
ROUTE_ACTIONS = ("reveal_route", "follow_route")
NETWORK_ACTIONS = ("reveal_network", "highlight_path")  # Phase 4.2 (network.py) — also take targets / stagger_s
SEGMENT_KEYS = ("from", "to", "certainty", "source_refs", "note")
ROUTE_STYLE_KEYS = ("head", "chevrons", "ghost", "trail_px")
ROUTE_STYLE_DEFAULTS = {"head": True, "chevrons": True, "ghost": False, "trail_px": 120.0}
MAX_TRAIL_PX = 600.0
CHEVRON_SPACING = 110.0          # map px between direction chevrons
FOLLOW_SMOOTH_SAMPLES = 9
DEFAULT_SMOOTH = 0.03            # ± fraction of the route length averaged for the followed centre
MAX_SMOOTH = 0.25
DEFAULT_BLEND_S = 0.8
MAX_OFFSET = 0.45
FOLLOW_SAMPLES = 8               # label samples along a follow (k = 0..8)
PASS_STEPS = 40
WAYPOINT_MAX_PX = 30.0           # map px; farther = lint WARN (the waypoint is not on the route)
FOLLOW_BLEND_EASE = "soft_in_out"
# drawing (template.js reads these through HISTORY_CONTRACT.carto.routes; widths in screen px, lengths in map px)
BAND_WIDTH_PX = 16.0             # soft uncertainty band under an uncertain run
BAND_OPACITY = 0.30
GHOST_OPACITY = 0.22             # the whole route, faint and dotted, before the head reaches it (route_style.ghost)
TRAIL_OPACITY = 0.65             # highlight over the last trail_px map px behind the head
HEAD_FADE_S = 0.6                # head + trail fade out after the route is fully drawn
CHEVRON_FADE_PX = 30.0           # a chevron fades in over this much arc after the head passes it


def _num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


# ------------------------------------------------------------------------------------------- geometry
def route_parts(item: Mapping[str, Any], frame: Any, mw: float, mh: float) -> List[List[List[float]]]:
    g = item.get("geometry") or {}
    f = K.to_unit_fn(frame, g.get("space", "lonlat"))
    c = g.get("coordinates")
    lines = [c] if g.get("type") == K.LINE else c if g.get("type") == K.MULTILINE else []
    out = []
    for ln in lines:
        pts = []
        for q in ln:
            u, v = f(q[0], q[1])
            pts.append([u * mw, v * mh])
        out.append(pts)
    return out


def measure(parts: Sequence[Sequence[Sequence[float]]]) -> Dict[str, Any]:
    """Flatten parts → {pts, seg (length per segment; 0 across a part gap), gap (bool per segment), cum, total}."""
    pts: List[List[float]] = []
    gap: List[bool] = []
    for part in parts:
        for i, p in enumerate(part):
            if pts:
                gap.append(i == 0)
            pts.append([float(p[0]), float(p[1])])
    seg: List[float] = []
    cum: List[float] = [0.0]
    for j in range(len(pts) - 1):
        if gap[j]:
            L = 0.0
        else:
            dx = pts[j + 1][0] - pts[j][0]
            dy = pts[j + 1][1] - pts[j][1]
            L = math.sqrt(dx * dx + dy * dy)
        seg.append(L)
        cum.append(cum[j] + L)
    return {"pts": pts, "seg": seg, "gap": gap, "cum": cum, "total": cum[-1]}


def point_at(r: Mapping[str, Any], a: float) -> List[float]:
    """[x, y, ux, uy] at arc length a (clamped); (ux, uy) = unit direction of the segment it lies on."""
    total = r["total"]
    a = 0.0 if a <= 0 else total if a >= total else a
    seg, cum, pts = r["seg"], r["cum"], r["pts"]
    last = -1
    for j in range(len(seg)):
        if seg[j] > 0:
            last = j
    if last < 0:
        p = pts[0] if pts else [0.0, 0.0]
        return [p[0], p[1], 1.0, 0.0]
    for j in range(len(seg)):
        L = seg[j]
        if L <= 0:
            continue
        if a <= cum[j] + L or j == last:
            t = (a - cum[j]) / L
            t = 0.0 if t < 0 else 1.0 if t > 1 else t
            x0, y0 = pts[j]
            x1, y1 = pts[j + 1]
            return [x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, (x1 - x0) / L, (y1 - y0) / L]
    return [pts[0][0], pts[0][1], 1.0, 0.0]  # unreachable


def nearest(r: Mapping[str, Any], x: float, y: float) -> Tuple[float, float]:
    """(arc length, distance) of the route point nearest to (x, y) (first segment wins a tie)."""
    seg, cum, pts = r["seg"], r["cum"], r["pts"]
    best_s, best_d2 = 0.0, None
    if len(pts) == 1 or not any(L > 0 for L in seg):
        dx, dy = x - pts[0][0], y - pts[0][1]
        return 0.0, math.sqrt(dx * dx + dy * dy)
    for j in range(len(seg)):
        L = seg[j]
        if L <= 0:
            continue
        x0, y0 = pts[j]
        ex = pts[j + 1][0] - x0
        ey = pts[j + 1][1] - y0
        t = ((x - x0) * ex + (y - y0) * ey) / (ex * ex + ey * ey)
        t = 0.0 if t < 0 else 1.0 if t > 1 else t
        qx = x0 + ex * t
        qy = y0 + ey * t
        d2 = (x - qx) * (x - qx) + (y - qy) * (y - qy)
        if best_d2 is None or d2 < best_d2:
            best_d2 = d2
            best_s = cum[j] + L * t
    return best_s, math.sqrt(best_d2)


def segment_certainty(item: Mapping[str, Any], nseg: int) -> List[Optional[str]]:
    cert = [item.get("certainty")] * nseg
    for sg in item.get("segments") or []:
        if not isinstance(sg, Mapping) or not (isinstance(sg.get("from"), int) and isinstance(sg.get("to"), int)):
            continue
        for j in range(max(0, sg["from"]), min(nseg, sg["to"])):
            cert[j] = sg.get("certainty", cert[j])
    return cert


def runs(r: Mapping[str, Any], cert: Sequence[Optional[str]]) -> List[Dict[str, Any]]:
    """Maximal runs of drawn segments with one certainty: {a, b (vertex indices), certainty, uncertain}."""
    out: List[Dict[str, Any]] = []
    cur = None
    for j in range(len(r["seg"])):
        if r["gap"][j]:
            cur = None
            continue
        if cur is not None and cur["certainty"] == cert[j]:
            cur["b"] = j + 1
            continue
        cur = {"a": j, "b": j + 1, "certainty": cert[j], "uncertain": cert[j] in K.UNCERTAIN}
        out.append(cur)
    return out


def partial(r: Mapping[str, Any], run: Mapping[str, Any], a: float) -> List[List[float]]:
    """The run's vertices drawn up to arc length a (the head point appended); [] before the run starts."""
    cum, pts = r["cum"], r["pts"]
    if a <= cum[run["a"]]:
        return []
    out = [pts[run["a"]]]
    for k in range(run["a"] + 1, run["b"] + 1):
        if cum[k] <= a:
            out.append(pts[k])
        else:
            p = point_at(r, a)
            out.append([p[0], p[1]])
            break
    return out


def chevrons(r: Mapping[str, Any], spacing: float = CHEVRON_SPACING) -> List[List[float]]:
    """[s, x, y, ux, uy] every `spacing` map px (first at spacing / 2), skipping part gaps."""
    out = []
    k = 0
    while True:
        s = spacing / 2 + k * spacing
        if s >= r["total"]:
            break
        out.append([s] + point_at(r, s))
        k += 1
    return out


# ------------------------------------------------------------------------------------------- timing
def windows(events: Any, ids: Sequence[str]) -> Dict[str, Dict[str, Any]]:
    """route id → {t0, dur, ease, event, style} from reveal_route events (stagger per target); routes only followed
    are revealed by their follow_route event. First event wins (lint refuses a route revealed twice)."""
    out: Dict[str, Dict[str, Any]] = {}
    evs = [e for e in (events if isinstance(events, list) else []) if isinstance(e, Mapping)]
    for action in ROUTE_ACTIONS:
        for ev in evs:
            if ev.get("action") != action:
                continue
            tg = ev.get("targets") if isinstance(ev.get("targets"), list) else [ev.get("target")]
            st = float(ev["stagger_s"]) if _num(ev.get("stagger_s")) else 0.0
            t0 = CH.event_start(ev)
            dur = float(ev["duration_s"]) if _num(ev.get("duration_s")) and float(ev["duration_s"]) > 0 else 0.0
            ease = ev.get("ease") if ev.get("ease") in M.EASES else M.DEFAULT_EASE
            style = dict(ROUTE_STYLE_DEFAULTS)
            if isinstance(ev.get("route_style"), Mapping):
                for k in ROUTE_STYLE_KEYS:
                    v = ev["route_style"].get(k)
                    if k == "trail_px" and _num(v):
                        style[k] = float(v)
                    elif k != "trail_px" and isinstance(v, bool):
                        style[k] = v
            for k, rid in enumerate(tg):
                if not isinstance(rid, str) or rid not in ids or rid in out:
                    continue
                out[rid] = {"t0": t0 + st * k, "dur": dur, "ease": ease, "event": str(ev.get("id")), "style": style}
    return out


def progress(win: Mapping[str, Any], t: float) -> float:
    if win["dur"] <= 0:
        return 1.0 if t >= win["t0"] else 0.0
    return M.ease(win["ease"], (t - win["t0"]) / win["dur"])


def pass_time(win: Mapping[str, Any], frac: float) -> float:
    """Earliest time the head reaches `frac` of the length (fixed bisection on the ease; deterministic)."""
    if win["dur"] <= 0 or frac <= 0:
        return win["t0"]
    lo, hi = 0.0, 1.0
    for _ in range(PASS_STEPS):
        mid = (lo + hi) / 2
        if M.ease(win["ease"], mid) >= frac:
            hi = mid
        else:
            lo = mid
    return win["t0"] + hi * win["dur"]


# ------------------------------------------------------------------------------------------- plan
def animated_ids(events: Any) -> List[str]:
    out: List[str] = []
    for ev in events if isinstance(events, list) else []:
        if isinstance(ev, Mapping) and ev.get("action") in ROUTE_ACTIONS:
            tg = ev.get("targets") if isinstance(ev.get("targets"), list) else [ev.get("target")]
            out.extend(str(x) for x in tg if isinstance(x, str) and str(x) not in out)
    return out


def plan_routes(scene: Mapping[str, Any], frame: Any, mw: float, mh: float) -> List[Dict[str, Any]]:
    """Every animated route (in feature order): geometry measured in map px, runs, chevrons, timing, waypoint and
    label pass times. Routes that are not animated are drawn statically (Phase 2.1) and are not listed."""
    events = scene.get("events")
    want = animated_ids(events)
    feats = [f for f in scene.get("features") or [] if isinstance(f, Mapping) and f.get("kind") in ROUTE_KINDS
             and str(f.get("id")) in want and isinstance(f.get("geometry"), Mapping)
             and f["geometry"].get("type") in K.LINES]
    wins = windows(events, [str(f["id"]) for f in feats])
    pos = CH.item_positions(scene, frame)
    out = []
    for f in feats:
        rid = str(f["id"])
        r = measure(route_parts(f, frame, mw, mh))
        if r["total"] <= 0 or rid not in wins:
            continue
        win = wins[rid]
        cert = segment_certainty(f, len(r["seg"]))
        wps = []
        for wid in f.get("waypoints") or []:
            p = pos.get(str(wid))
            if not p:
                continue
            s, d = nearest(r, p[0][0] * mw, p[0][1] * mh)
            wps.append({"id": str(wid), "s": s, "d": d, "t": pass_time(win, s / r["total"])})
        label = None
        if isinstance(f.get("label"), str) and f["label"].strip():
            anc = K.label_anchor(f, frame)
            if anc is not None:
                s, _ = nearest(r, anc[0] * mw, anc[1] * mh)
                label = {"s": s, "t": pass_time(win, s / r["total"])}
        out.append({"id": rid, "kind": f["kind"], "certainty": f.get("certainty"), "geo": r, "cert": cert,
                    "runs": runs(r, cert), "chevrons": chevrons(r), "win": win, "waypoints": wps, "label": label,
                    "end": win["t0"] + win["dur"]})
    return out


# ------------------------------------------------------------------------------------------- follow (camera)
def follow_segments(scene: Mapping[str, Any], routes: Sequence[Mapping[str, Any]]) -> List[Dict[str, Any]]:
    by_id = {r["id"]: r for r in routes}
    out = []
    for i, ev in enumerate(scene.get("events") or []):
        if not (isinstance(ev, Mapping) and ev.get("action") == "follow_route"):
            continue
        r = by_id.get(str(ev.get("target")))
        if r is None:
            continue
        t0 = CH.event_start(ev)
        dur = float(ev["duration_s"]) if _num(ev.get("duration_s")) and float(ev["duration_s"]) > 0 else 0.0
        off = ev.get("offset")
        off = [float(off[0]), float(off[1])] if isinstance(off, list) and len(off) == 2 and all(_num(v) for v in off) else [0.0, 0.0]
        blend = float(ev["blend_s"]) if _num(ev.get("blend_s")) else DEFAULT_BLEND_S
        out.append({"kind": "follow", "id": str(ev.get("id") or f"follow.{i}"), "t0": t0, "t1": t0 + dur,
                    "route": r["id"], "zoom": float(ev["zoom"]) if _num(ev.get("zoom")) else None, "offset": off,
                    "smooth": float(ev["smooth"]) if _num(ev.get("smooth")) else DEFAULT_SMOOTH,
                    "blend": blend if blend < dur else dur, "win": r["win"],
                    "geo": {k: r["geo"][k] for k in ("pts", "seg", "cum", "total")}})
    return out


def follow_point(seg: Mapping[str, Any], p: float) -> List[float]:
    g = seg["geo"]
    a = p * g["total"]
    if seg["smooth"] <= 0:
        q = point_at(g, a)
        return [q[0], q[1]]
    h = (FOLLOW_SMOOTH_SAMPLES - 1) / 2
    w = seg["smooth"] * g["total"]
    sx = 0.0
    sy = 0.0
    for k in range(FOLLOW_SMOOTH_SAMPLES):
        q = point_at(g, a + (k - h) / h * w)
        sx = sx + q[0]
        sy = sy + q[1]
    return [sx / FOLLOW_SMOOTH_SAMPLES, sy / FOLLOW_SMOOTH_SAMPLES]


def follow_view(seg: Mapping[str, Any], p: float, vp: Mapping[str, float]) -> Dict[str, float]:
    x, y = follow_point(seg, p)
    z = seg["zoom"]
    s = vp["base"] * z
    return M.clamp_camera({"x": x / vp["mw"] - seg["offset"][0] * vp["w"] / (s * vp["mw"]),
                           "y": y / vp["mh"] - seg["offset"][1] * vp["h"] / (s * vp["mh"]), "zoom": z}, vp)


def finish_follow(seg: Dict[str, Any], prev: Mapping[str, float], vp: Mapping[str, float]) -> Dict[str, Any]:
    """Called by choreo.build_track once the view it starts from is known."""
    if seg["zoom"] is None:
        seg["zoom"] = prev["zoom"]
    seg["zoom"] = M.clamp_camera({"zoom": seg["zoom"]}, vp)["zoom"]
    seg["end_view"] = follow_view(seg, progress(seg["win"], seg["t1"]), vp)
    return seg


def follow_camera(t: float, seg: Mapping[str, Any], vp: Mapping[str, float]) -> Dict[str, float]:
    F = follow_view(seg, progress(seg["win"], t), vp)
    if seg["blend"] > 0 and t < seg["t0"] + seg["blend"]:
        return CH.interp(seg["from"], F, M.ease(FOLLOW_BLEND_EASE, (t - seg["t0"]) / seg["blend"]), vp)
    return F


def follow_samples(seg: Mapping[str, Any], vp: Mapping[str, float]) -> List[Tuple[Dict[str, float], bool]]:
    p0 = progress(seg["win"], seg["t0"])
    p1 = progress(seg["win"], seg["t1"])
    out: List[Tuple[Dict[str, float], bool]] = []
    first = follow_view(seg, p0, vp)
    if seg["blend"] > 0:
        a = seg["from"]
        out.append((M.clamp_camera({"x": (a["x"] + first["x"]) / 2, "y": (a["y"] + first["y"]) / 2,
                                    "zoom": math.sqrt(a["zoom"] * first["zoom"])}, vp), False))
    for k in range(FOLLOW_SAMPLES + 1):
        out.append((follow_view(seg, p0 + (p1 - p0) * k / FOLLOW_SAMPLES, vp), k == FOLLOW_SAMPLES))
    return out


# ------------------------------------------------------------------------------------------- lint (HSD 1.4)
def _evt_targets(ev: Mapping[str, Any]) -> List[Any]:
    return ev["targets"] if isinstance(ev.get("targets"), list) else [ev.get("target")] if "target" in ev else []


def route_issues(scene: Mapping[str, Any], frame: Any = None, sources: Optional[Sequence[str]] = None,
                 contract: Optional[Tuple[int, int, int]] = None) -> List[Tuple[str, str, str]]:
    """(level, path, message) for the Phase 2.2 route data: reveal_route / follow_route events, feature `segments`
    and `waypoints`. The generic event checks (timing, duration, `target` exists) live in validate.py; timing
    against the slide length and the camera track is checked per slide (``route_timing_issues``)."""
    out: List[Tuple[str, str, str]] = []
    feats = [f for f in scene.get("features") or [] if isinstance(f, Mapping)]
    by_id = {str(f.get("id")): f for f in feats}
    places = {str(p.get("id")) for p in scene.get("places") or [] if isinstance(p, Mapping)}
    point_feats = {str(f.get("id")) for f in feats if isinstance(f.get("geometry"), Mapping) and f["geometry"].get("type") == K.POINT}
    evs = scene.get("events") if isinstance(scene.get("events"), list) else []
    old = contract is not None and contract[:2] < (1, 4)
    revealed: Dict[str, str] = {}
    followed: Dict[str, str] = {}
    for i, ev in enumerate(evs):
        if not isinstance(ev, Mapping):
            continue
        p = f"events[{i}]"
        act = ev.get("action")
        if act not in ROUTE_ACTIONS:
            for k in ("targets", "stagger_s", "route_style", "zoom", "offset", "smooth", "blend_s"):
                if k in ("targets", "stagger_s") and act in NETWORK_ACTIONS:
                    continue  # Phase 4.2: reveal_network / highlight_path take targets + stagger_s (network.py)
                if k in ev:
                    out.append(("ERROR", f"{p}.{k}", f"'{k}' is only used by reveal_route / follow_route events"))
            continue
        if old:
            out.append(("ERROR", f"{p}.action", f"'{act}' needs contract hsd/1.4.0 or newer (declared "
                                                f"hsd/{'.'.join(map(str, contract))})"))
        if "target" in ev and "targets" in ev:
            out.append(("ERROR", p, "give either target or targets, not both"))
        if "targets" in ev:
            tg = ev["targets"]
            if act == "follow_route":
                out.append(("ERROR", f"{p}.targets", "follow_route follows one route: use target"))
            elif not (isinstance(tg, list) and tg and all(isinstance(x, str) for x in tg)):
                out.append(("ERROR", f"{p}.targets", "targets must be a non-empty list of route feature ids"))
                tg = []
            elif len(set(tg)) != len(tg):
                out.append(("ERROR", f"{p}.targets", "targets lists a route twice"))
        elif "target" not in ev:
            out.append(("ERROR", p, f"{act} needs a target (a road / trade_route / military_route feature id)"))
        for k, rid in enumerate(_evt_targets(ev)):
            if not isinstance(rid, str):
                continue
            q = f"{p}.targets[{k}]" if "targets" in ev else f"{p}.target"
            f = by_id.get(rid)
            if f is None:
                if "targets" in ev:
                    out.append(("ERROR", q, f"'{rid}' is not a declared feature"))
                continue  # an unknown single target is reported by the generic event check
            g = f.get("geometry") if isinstance(f.get("geometry"), Mapping) else {}
            if f.get("kind") not in ROUTE_KINDS or g.get("type") not in K.LINES:
                out.append(("ERROR", q, f"'{rid}' is a {f.get('kind')} {g.get('type') or ''}".rstrip() +
                            f"; {act} animates a line or multiline of kind {', '.join(ROUTE_KINDS)}"))
                continue
            if act == "reveal_route":
                if rid in revealed:
                    out.append(("ERROR", q, f"route '{rid}' is already revealed by event '{revealed[rid]}' (one reveal per route)"))
                else:
                    revealed[rid] = str(ev.get("id"))
            else:
                if rid in followed:
                    out.append(("WARN", q, f"route '{rid}' is already followed by event '{followed[rid]}'"))
                followed[rid] = str(ev.get("id"))
        if "stagger_s" in ev:
            st = ev["stagger_s"]
            if not (_num(st) and 0 <= float(st) <= 30):
                out.append(("ERROR", f"{p}.stagger_s", "stagger_s must be seconds in [0, 30]"))
            elif "targets" not in ev:
                out.append(("WARN", f"{p}.stagger_s", "stagger_s is used only with targets"))
        rs = ev.get("route_style")
        if rs is not None:
            if act != "reveal_route":
                out.append(("ERROR", f"{p}.route_style", "route_style belongs on the reveal_route event"))
            elif not isinstance(rs, Mapping):
                out.append(("ERROR", f"{p}.route_style", f"route_style must be a mapping of {', '.join(ROUTE_STYLE_KEYS)}"))
            else:
                for k, v in rs.items():
                    if k not in ROUTE_STYLE_KEYS:
                        out.append(("ERROR", f"{p}.route_style.{k}", f"unknown route_style key (expected {', '.join(ROUTE_STYLE_KEYS)})"))
                    elif k == "trail_px" and not (_num(v) and 0 <= float(v) <= MAX_TRAIL_PX):
                        out.append(("ERROR", f"{p}.route_style.trail_px", f"trail_px must be map px in [0, {MAX_TRAIL_PX:g}]"))
                    elif k != "trail_px" and not isinstance(v, bool):
                        out.append(("ERROR", f"{p}.route_style.{k}", f"{k} must be true or false"))
        follow_only = ("zoom", "offset", "smooth", "blend_s")
        if act == "reveal_route":
            for k in follow_only:
                if k in ev:
                    out.append(("ERROR", f"{p}.{k}", f"'{k}' belongs on a follow_route event"))
            continue
        if "zoom" in ev and not (_num(ev["zoom"]) and M.MIN_ZOOM <= float(ev["zoom"]) <= M.MAX_ZOOM):
            out.append(("ERROR", f"{p}.zoom", f"zoom must be in [{M.MIN_ZOOM:g}, {M.MAX_ZOOM:g}]"))
        off = ev.get("offset")
        if off is not None and not (isinstance(off, list) and len(off) == 2 and all(_num(v) and abs(float(v)) <= MAX_OFFSET for v in off)):
            out.append(("ERROR", f"{p}.offset", f"offset must be [dx, dy] viewport fractions in [-{MAX_OFFSET:g}, {MAX_OFFSET:g}]"))
        if "smooth" in ev and not (_num(ev["smooth"]) and 0 <= float(ev["smooth"]) <= MAX_SMOOTH):
            out.append(("ERROR", f"{p}.smooth", f"smooth must be a fraction of the route length in [0, {MAX_SMOOTH:g}]"))
        if "blend_s" in ev:
            b = ev["blend_s"]
            if not (_num(b) and float(b) >= 0):
                out.append(("ERROR", f"{p}.blend_s", "blend_s must be seconds >= 0"))
            elif _num(ev.get("duration_s")) and float(b) > float(ev["duration_s"]):
                out.append(("WARN", f"{p}.blend_s", "blend_s is longer than the event; it is cut to duration_s"))
    # features: segments / waypoints
    animated = set(revealed) | set(followed)
    for i, f in enumerate(scene.get("features") or []):
        if not isinstance(f, Mapping):
            continue
        p = f"features[{i}]"
        rid = str(f.get("id"))
        g = f.get("geometry") if isinstance(f.get("geometry"), Mapping) else {}
        is_route = f.get("kind") in ROUTE_KINDS and g.get("type") in K.LINES
        for key in ("segments", "waypoints"):
            if key in f and not is_route:
                out.append(("ERROR", f"{p}.{key}", f"'{key}' belong to a road / trade_route / military_route line"))
            elif key in f and rid not in animated:
                out.append(("WARN", f"{p}.{key}", f"'{key}' take effect only when the route is animated "
                                                  "(reveal_route / follow_route); a static route is drawn whole"))
        nseg = None
        if is_route and frame is not None:
            try:
                nseg = len(measure(route_parts(f, frame, 1.0, 1.0))["seg"])
            except Exception:  # bad geometry is reported by the feature checks
                nseg = None
        if "segments" in f and is_route:
            sgs = f["segments"]
            if not isinstance(sgs, list) or not sgs:
                out.append(("ERROR", f"{p}.segments", "segments must be a non-empty list of {from, to, certainty}"))
                sgs = []
            spans: List[Tuple[int, int, int]] = []
            for j, sg in enumerate(sgs):
                q = f"{p}.segments[{j}]"
                if not isinstance(sg, Mapping):
                    out.append(("ERROR", q, "segment must be a mapping {from, to, certainty, source_refs?, note?}"))
                    continue
                for k in sg:
                    if k not in SEGMENT_KEYS:
                        out.append(("ERROR", f"{q}.{k}", f"unknown segment key (expected {', '.join(SEGMENT_KEYS)})"))
                a, b = sg.get("from"), sg.get("to")
                ok = all(isinstance(v, int) and not isinstance(v, bool) for v in (a, b))
                if not ok or a < 0 or b <= a:
                    out.append(("ERROR", q, "from / to must be vertex indices with 0 <= from < to (the stretch "
                                            "from vertex `from` to vertex `to` of the flattened line)"))
                elif nseg is not None and b > nseg:
                    out.append(("ERROR", q, f"to = {b} is past the last vertex ({nseg}) of '{rid}'"))
                else:
                    spans.append((a, b, j))
                cert = sg.get("certainty")
                if cert is None:
                    out.append(("ERROR", q, "segment needs certainty (high | medium | low | disputed | unknown)"))
                elif cert not in C.CERTAINTY:
                    out.append(("ERROR", f"{q}.certainty", f"invalid certainty '{cert}' (expected {', '.join(C.CERTAINTY)})"))
                elif cert in UNCERTAIN_SET and not (isinstance(sg.get("note"), str) and sg["note"].strip()):
                    out.append(("WARN", q, f"uncertain stretch ({cert}) of '{rid}' has no note saying why"))
                refs = sg.get("source_refs")
                if refs is not None:
                    if not (isinstance(refs, list) and all(isinstance(x, str) for x in refs)):
                        out.append(("ERROR", f"{q}.source_refs", "source_refs must be a list of source ids"))
                    elif sources is not None:
                        for x in refs:
                            if x not in sources:
                                out.append(("ERROR", f"{q}.source_refs", f"'{x}' is not a declared source id"))
                if cert in C.ASSERTIVE_CERTAINTY and not refs and not f.get("source_refs"):
                    out.append(("ERROR", q, f"stretch asserts certainty '{cert}' without source_refs on it or its route"))
                if cert == "disputed" and isinstance(refs, list) and len(set(refs)) == 1 and \
                        not (isinstance(sg.get("note"), str) and sg["note"].strip()):
                    out.append(("WARN", q, "disputed stretch cites a single source — cite the sources that disagree, "
                                           "or say in note which accounts that source reports"))
            spans.sort()
            for (a0, b0, j0), (a1, b1, j1) in zip(spans, spans[1:]):
                if a1 < b0:
                    out.append(("ERROR", f"{p}.segments[{j1}]", f"overlaps segments[{j0}] ({a0}–{b0}); give each stretch once"))
        if "waypoints" in f and is_route:
            wps = f["waypoints"]
            if not (isinstance(wps, list) and wps and all(isinstance(x, str) for x in wps)):
                out.append(("ERROR", f"{p}.waypoints", "waypoints must be a non-empty list of place / point-feature ids"))
                continue
            if len(set(wps)) != len(wps):
                out.append(("ERROR", f"{p}.waypoints", "waypoints lists a site twice"))
            pos = CH.item_positions(scene, frame) if frame is not None else {}
            r = None
            if frame is not None:
                try:
                    r = measure(route_parts(f, frame, frame.width, frame.height))
                except Exception:
                    r = None
            for j, wid in enumerate(wps):
                if wid not in places and wid not in point_feats:
                    out.append(("ERROR", f"{p}.waypoints[{j}]", f"'{wid}' is not a place or point feature of this scene"))
                    continue
                if r is not None and r["total"] > 0 and wid in pos:
                    _, d = nearest(r, pos[wid][0][0] * frame.width, pos[wid][0][1] * frame.height)
                    if d > WAYPOINT_MAX_PX:
                        out.append(("WARN", f"{p}.waypoints[{j}]", f"'{wid}' is {d:.0f} map px from '{rid}' (> "
                                                                   f"{WAYPOINT_MAX_PX:g}); it is revealed when the head is nearest"))
    return out


UNCERTAIN_SET = frozenset(K.UNCERTAIN)


def route_timing_issues(scene: Mapping[str, Any], frame: Any, duration: Optional[float]) -> List[Tuple[str, str]]:
    """Per slide: route runs inside the slide."""
    out: List[Tuple[str, str]] = []
    if duration is None or frame is None:
        return out
    for r in plan_routes(scene, frame, frame.width, frame.height):
        if r["end"] > duration + 1e-9:
            out.append(("ERROR", f"route '{r['id']}' is still drawing at {r['end']:g} s, past the end of the slide ({duration:g} s)"))
    return out
