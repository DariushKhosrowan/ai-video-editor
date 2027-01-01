"""Map camera choreography for history_map map mode (Phase 2.2). Twin: ``stage/history-carto.js`` (``Cc.choreo``).

A ``camera:`` with ``start`` and/or ``keyframes`` is a **choreography** (the Phase 1.3 single move
``{from, to, at_s, duration_s, ease}`` keeps its own code path, unchanged):

    camera:
      start: {fit: [route.march], padding: 96}          # or {x, y, zoom} or {focus: <id>, zoom}
      keyframes:
        - {to: {focus: site.babylon, zoom: 3}, at_s: 2, duration_s: 2.5, ease: slow_in_out}
        - {to: {x: 0.5, y: 0.5, zoom: 1}, on: ev.follow, on_edge: end, delay_s: 0.4, duration_s: 2}

* **Views** (``resolve_view``): explicit ``{x, y, zoom}`` (normalised centre, zoom 1–8; a missing key keeps the
  previous view's value), ``{focus: id, zoom?}`` (fly to the bounding-box centre of a place / feature), or
  ``{fit: [ids], padding?}`` (the union bounding box of the items, fitted with ``padding`` screen px on every side;
  the zoom is clamped to [1, 8]). Every view is clamped (``stage_math.clamp_camera``): what is planned is what is shown.
* **Timing** (``keyframe_start``): ``at_s``; or ``cue`` + ``fallback_s`` (the fallback is used: deterministic without
  speech alignment); or ``on: <event id>`` (+ ``on_edge: start | end``, ``delay_s``). Keyframes are sorted by
  (start, list order). Between moves the camera **holds**.
* **Moves** interpolate exactly like ``stage_math.camera_at``: centre linear, zoom geometric, by the eased progress.
* **Follow segments** (``follow_route`` events, Phase 2.2 routes) join the same track (``routes.follow_view``).
* **Samples** (``track_samples``): the start view, then per move the eased-progress points 0.25 / 0.5 / 0.75 and the
  end; the zoom at those points is ``sqrt`` of products (geometric mean), so samples use only + − × ÷ and ``sqrt``
  (IEEE-exact: bit-identical in CPython and V8). Rest samples (start, move ends) are where labels must not be cut.

No clock, no randomness: the track is a pure function of the slide data and the viewport.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from . import cartography as K
from . import contract as C
from . import stage_math as M

VIEW_KEYS = ("x", "y", "zoom", "focus", "fit", "padding", "inset")  # inset: HSD 1.10 (Phase 2.4)
INSETS = ("boxes",)
KEYFRAME_KEYS = ("id", "to", "at_s", "cue", "fallback_s", "on", "on_edge", "delay_s", "duration_s", "ease")
CAMERA_KEYS = ("start", "keyframes", "min_zoom")  # min_zoom: HSD 1.10 (Phase 2.4)
EDGES = ("start", "end")
DEFAULT_FIT_PADDING = 96.0
MAX_PADDING = 400.0
SAMPLE_EASES = (0.25, 0.5, 0.75)
# lint: a move faster than this is hard to read (and labels may meet between samples)
MAX_ZOOM_RATE = 1.5   # octaves (doublings of zoom) per second
MAX_PAN_RATE = 1.5    # viewport widths per second (at the slower end's scale)


def is_choreography(camera: Any) -> bool:
    return isinstance(camera, Mapping) and ("start" in camera or "keyframes" in camera)


def _num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


# ------------------------------------------------------------------------------------------- scene geometry
def item_positions(scene: Mapping[str, Any], frame: Any) -> Dict[str, List[Tuple[float, float]]]:
    """id → every normalised position of a place or feature (what focus / fit / waypoints can name)."""
    out: Dict[str, List[Tuple[float, float]]] = {}
    for pl in scene.get("places") or []:
        if isinstance(pl, Mapping) and _num(pl.get("x")) and _num(pl.get("y")) and pl.get("id") is not None:
            out[str(pl["id"])] = [(float(pl["x"]), float(pl["y"]))]
    for ft in scene.get("features") or []:
        if not (isinstance(ft, Mapping) and isinstance(ft.get("geometry"), Mapping) and ft.get("id") is not None):
            continue
        g = ft["geometry"]
        try:
            pts = K.positions(g)
        except (TypeError, ValueError, IndexError, KeyError):
            continue
        f = K.to_unit_fn(frame, g.get("space", "lonlat"))
        try:
            out[str(ft["id"])] = [tuple(f(x, y)) for x, y in pts]
        except Exception:  # invalid data: lint reports it
            continue
    return out


def bbox(points: Sequence[Tuple[float, float]]) -> Optional[Tuple[float, float, float, float]]:
    if not points:
        return None
    x0 = x1 = points[0][0]
    y0 = y1 = points[0][1]
    for u, v in points:
        if u < x0:
            x0 = u
        if u > x1:
            x1 = u
        if v < y0:
            y0 = v
        if v > y1:
            y1 = v
    return x0, y0, x1, y1


def resolve_view(view: Any, prev: Mapping[str, float], pos: Mapping[str, List[Tuple[float, float]]],
                 vp: Mapping[str, float], free: Optional[Sequence[float]] = None) -> Dict[str, float]:
    """A view spec → clamped camera. Unknown ids / bad values fall back to the previous view (lint reports them).
    ``free`` (Phase 2.4): the frame's free rect [x0, y0, x1, y1] (``map_plan.free_rect``: the viewport minus the fixed
    boxes) that a view with ``inset: boxes`` fits / centres its targets in."""
    v = view if isinstance(view, Mapping) else {}
    x, y, z = prev["x"], prev["y"], prev["zoom"]
    if v.get("inset") == "boxes" and (v.get("fit") is not None or v.get("focus") is not None):
        return _resolve_inset(v, prev, pos, vp, free if free is not None else (0.0, 0.0, vp["w"], vp["h"]))
    if v.get("fit") is not None:
        pts: List[Tuple[float, float]] = []
        for i in v["fit"] if isinstance(v["fit"], list) else []:
            pts.extend(pos.get(str(i), []))
        b = bbox(pts)
        if b is not None:
            pad = float(v["padding"]) if _num(v.get("padding")) else DEFAULT_FIT_PADDING
            x = (b[0] + b[2]) / 2
            y = (b[1] + b[3]) / 2
            bw = (b[2] - b[0]) * vp["mw"] * vp["base"]
            bh = (b[3] - b[1]) * vp["mh"] * vp["base"]
            zx = (vp["w"] - 2 * pad) / bw if bw > 0 else None
            zy = (vp["h"] - 2 * pad) / bh if bh > 0 else None
            if zx is not None and zy is not None:
                z = zx if zx < zy else zy
            elif zx is not None:
                z = zx
            elif zy is not None:
                z = zy
            if _num(v.get("zoom")):
                z = float(v["zoom"])
    elif v.get("focus") is not None:
        b = bbox(pos.get(str(v["focus"]), []))
        if b is not None:
            x = (b[0] + b[2]) / 2
            y = (b[1] + b[3]) / 2
        if _num(v.get("zoom")):
            z = float(v["zoom"])
    else:
        if _num(v.get("x")):
            x = float(v["x"])
        if _num(v.get("y")):
            y = float(v["y"])
        if _num(v.get("zoom")):
            z = float(v["zoom"])
    return M.clamp_camera({"x": x, "y": y, "zoom": z}, vp)


def _resolve_inset(v: Mapping[str, Any], prev: Mapping[str, float], pos: Mapping[str, List[Tuple[float, float]]],
                   vp: Mapping[str, float], free: Sequence[float]) -> Dict[str, float]:
    """fit / focus inside the free rect: the targets' box is fitted to the rect minus padding and its centre is put
    at the rect's centre (not the viewport's). Clamped like every view (a map edge may still shift it)."""
    x, y, z = prev["x"], prev["y"], prev["zoom"]
    pts: List[Tuple[float, float]] = []
    if v.get("fit") is not None:
        for i in v["fit"] if isinstance(v["fit"], list) else []:
            pts.extend(pos.get(str(i), []))
    else:
        pts.extend(pos.get(str(v["focus"]), []))
    b = bbox(pts)
    if b is None:
        return M.clamp_camera({"x": x, "y": y, "zoom": z}, vp)
    rw = free[2] - free[0]
    rh = free[3] - free[1]
    if v.get("fit") is not None:
        pad = float(v["padding"]) if _num(v.get("padding")) else DEFAULT_FIT_PADDING
        bw = (b[2] - b[0]) * vp["mw"] * vp["base"]
        bh = (b[3] - b[1]) * vp["mh"] * vp["base"]
        zx = (rw - 2 * pad) / bw if bw > 0 else None
        zy = (rh - 2 * pad) / bh if bh > 0 else None
        if zx is not None and zy is not None:
            z = zx if zx < zy else zy
        elif zx is not None:
            z = zx
        elif zy is not None:
            z = zy
    if _num(v.get("zoom")):
        z = float(v["zoom"])
    floor = vp["zmin"] if "zmin" in vp else M.MIN_ZOOM
    z = floor if z < floor else M.MAX_ZOOM if z > M.MAX_ZOOM else z
    s = vp["base"] * z
    cx = (free[0] + free[2]) / 2
    cy = (free[1] + free[3]) / 2
    x = (b[0] + b[2]) / 2 - (cx - vp["w"] / 2) / (vp["mw"] * s)
    y = (b[1] + b[3]) / 2 - (cy - vp["h"] / 2) / (vp["mh"] * s)
    return M.clamp_camera({"x": x, "y": y, "zoom": z}, vp)


# ------------------------------------------------------------------------------------------- timing
def event_start(ev: Mapping[str, Any]) -> float:
    """The template's event start: at_s, else the cue's fallback_s, else 0 (same rule as history_map's evAt)."""
    if _num(ev.get("at_s")):
        return float(ev["at_s"])
    if _num(ev.get("fallback_s")):
        return float(ev["fallback_s"])
    return 0.0


def event_window(ev: Mapping[str, Any]) -> Tuple[float, float]:
    """(start, end) of an event; a multi-target event lasts stagger_s × (targets − 1) longer."""
    t0 = event_start(ev)
    d = float(ev["duration_s"]) if _num(ev.get("duration_s")) else 0.0
    extra = 0.0
    tg = ev.get("targets")
    if isinstance(tg, list) and len(tg) > 1 and _num(ev.get("stagger_s")):
        extra = float(ev["stagger_s"]) * (len(tg) - 1)
    return t0, t0 + extra + d


def event_windows(events: Any) -> Dict[str, Tuple[float, float]]:
    out: Dict[str, Tuple[float, float]] = {}
    for ev in events if isinstance(events, list) else []:
        if isinstance(ev, Mapping) and isinstance(ev.get("id"), str) and ev["id"] not in out:
            out[ev["id"]] = event_window(ev)
    return out


def keyframe_start(kf: Mapping[str, Any], windows: Mapping[str, Tuple[float, float]]) -> float:
    if _num(kf.get("at_s")):
        return float(kf["at_s"])
    if kf.get("on") is not None:
        w = windows.get(str(kf["on"]), (0.0, 0.0))
        t = w[1] if kf.get("on_edge") == "end" else w[0]
        if _num(kf.get("delay_s")):
            t = t + float(kf["delay_s"])
        return t
    if _num(kf.get("fallback_s")):
        return float(kf["fallback_s"])
    return 0.0


# ------------------------------------------------------------------------------------------- track
def interp(a: Mapping[str, float], b: Mapping[str, float], e: float, vp: Mapping[str, float]) -> Dict[str, float]:
    """The camera between two clamped views at eased progress e (centre linear, zoom geometric) — camera_at's body."""
    z = math.exp(math.log(a["zoom"]) + (math.log(b["zoom"]) - math.log(a["zoom"])) * e)
    return M.clamp_camera({"x": a["x"] + (b["x"] - a["x"]) * e, "y": a["y"] + (b["y"] - a["y"]) * e, "zoom": z}, vp)


def _positions(pos: Mapping[str, Any], pos_at: Any, t: float) -> Mapping[str, Any]:
    if pos_at is None:
        return pos
    out = dict(pos)
    out.update(pos_at(t))
    return out


def build_track(camera: Any, scene: Mapping[str, Any], frame: Any, vp: Mapping[str, float],
                follow: Any = None, pos_at: Any = None, extra_windows: Any = None,
                free: Optional[Sequence[float]] = None) -> Dict[str, Any]:
    """Resolve a choreography into {start, segs}. segs: moves {kind: move, id, t0, t1, from, to, ease} and, when a
    ``follow`` hook is given (routes.follow_segments), follow segments; sorted by (t0, order); each starts from the
    view the previous one ended on. Phase 3.2 hooks: ``pos_at(t)`` → {id: points} of moving items (units), merged
    over the static positions when a view is resolved (at t = 0 for start, at a keyframe's end for its `to`);
    ``extra_windows`` {id: (start, end)} (battle phases) that keyframes may start "on" (events win a shared id)."""
    cam = camera if isinstance(camera, Mapping) else {}
    pos = item_positions(scene, frame)
    windows = dict(extra_windows or {})
    windows.update(event_windows(scene.get("events")))
    start = resolve_view(cam.get("start"), M.clamp_camera(M.default_camera(), vp), _positions(pos, pos_at, 0.0), vp, free)
    pending: List[Tuple[float, int, Dict[str, Any]]] = []
    kfs = cam.get("keyframes") if isinstance(cam.get("keyframes"), list) else []
    for i, kf in enumerate(kfs):
        if not isinstance(kf, Mapping):
            continue
        t0 = keyframe_start(kf, windows)
        d = float(kf["duration_s"]) if _num(kf.get("duration_s")) and float(kf["duration_s"]) > 0 else 0.0
        ease = str(kf.get("ease", M.DEFAULT_EASE))
        if ease not in C.EASE_TOKENS:
            ease = M.DEFAULT_EASE
        pending.append((t0, len(pending), {"kind": "move", "id": str(kf.get("id") or f"keyframe.{i}"), "t0": t0,
                                           "t1": t0 + d, "ease": ease, "_to": kf.get("to")}))
    for seg in (follow or []):
        pending.append((seg["t0"], len(pending), seg))
    pending.sort(key=lambda r: (r[0], r[1]))
    segs: List[Dict[str, Any]] = []
    prev = start
    for _, _, seg in pending:
        seg = dict(seg)
        seg["from"] = prev
        if seg["kind"] == "move":
            seg["to"] = resolve_view(seg.pop("_to"), prev, _positions(pos, pos_at, seg["t1"]), vp, free)
            prev = seg["to"]
        else:
            from . import routes as R
            prev = R.finish_follow(seg, prev, vp)["end_view"]
        segs.append(seg)
    return {"start": start, "segs": segs}


def camera_at_track(t: float, track: Mapping[str, Any], vp: Mapping[str, float]) -> Dict[str, float]:
    """The camera at time t: holds between segments; a move interpolates like stage_math.camera_at."""
    cam = track["start"]
    for seg in track["segs"]:
        if t < seg["t0"]:
            break
        if t >= seg["t1"]:
            cam = seg["to"] if seg["kind"] == "move" else seg["end_view"]
            continue
        if seg["kind"] == "move":
            dur = seg["t1"] - seg["t0"]
            return interp(seg["from"], seg["to"], M.ease(seg["ease"], (t - seg["t0"]) / dur), vp)
        from . import routes as R
        return R.follow_camera(t, seg, vp)
    return cam


def _sample_zoom(za: float, zb: float, e: float) -> float:
    zm = math.sqrt(za * zb)
    if e == 0.5:
        return zm
    if e == 0.25:
        return math.sqrt(za * zm)
    return math.sqrt(zm * zb)


def track_samples(track: Mapping[str, Any], vp: Mapping[str, float]) -> List[Tuple[Dict[str, float], bool]]:
    """(camera, rest) pairs where labels are checked: start; per move e = 0.25 / 0.5 / 0.75 and its end (rest);
    follow segments add their own samples (routes.follow_samples)."""
    out: List[Tuple[Dict[str, float], bool]] = [(track["start"], True)]
    for seg in track["segs"]:
        if seg["kind"] == "move":
            a, b = seg["from"], seg["to"]
            for e in SAMPLE_EASES:
                out.append((M.clamp_camera({"x": a["x"] + (b["x"] - a["x"]) * e, "y": a["y"] + (b["y"] - a["y"]) * e,
                                            "zoom": _sample_zoom(a["zoom"], b["zoom"], e)}, vp), False))
            out.append((b, True))
        else:
            from . import routes as R
            out.extend(R.follow_samples(seg, vp))
    return out


def track_sample_windows(track: Mapping[str, Any], vp: Mapping[str, float]) -> List[Tuple[float, float]]:
    """The time span [t_a, t_b] each sample of ``track_samples`` stands for (same order): the start view until the first
    segment, a sample inside a segment its whole segment, a segment's resting end until the next segment (inf after the
    last). Lets the label placer ignore an obstacle that is not on the map while the camera is there (render-coverage
    round: unit tokens placed late)."""
    segs = list(track["segs"])
    starts = [s["t0"] for s in segs] + [math.inf]
    out: List[Tuple[float, float]] = [(0.0, starts[0])]
    for i, seg in enumerate(segs):
        if seg["kind"] == "move":
            n = len(SAMPLE_EASES) + 1
        else:
            from . import routes as R
            n = len(R.follow_samples(seg, vp))
        out.extend([(seg["t0"], seg["t1"])] * (n - 1))
        out.append((seg["t1"], starts[i + 1] if starts[i + 1] > seg["t1"] else seg["t1"]))
    return out


def track_end(track: Mapping[str, Any]) -> float:
    return max([0.0] + [s["t1"] for s in track["segs"]])


# ------------------------------------------------------------------------------------------- lint
def _view_issues(v: Any, p: str, ids: Sequence[str], zmin: float = M.MIN_ZOOM) -> List[Tuple[str, str]]:
    out: List[Tuple[str, str]] = []
    if not isinstance(v, Mapping):
        return [("ERROR", f"{p} must be a view mapping {{x, y, zoom}} | {{focus, zoom}} | {{fit, padding}}")]
    for k in v:
        if k not in VIEW_KEYS:
            out.append(("ERROR", f"{p}: unknown key '{k}' (expected {', '.join(VIEW_KEYS)})"))
    kinds = [k for k in ("focus", "fit") if k in v]
    if len(kinds) > 1:
        out.append(("ERROR", f"{p}: give focus or fit, not both"))
    if kinds and any(k in v for k in ("x", "y")):
        out.append(("ERROR", f"{p}: x / y cannot be combined with {kinds[0]}"))
    for k in ("x", "y"):
        if k in v and not C.is_unit(v[k]):
            out.append(("ERROR", f"{p}.{k} must be a normalised value in [0, 1], got {v[k]!r}"))
    if "zoom" in v and not (_num(v["zoom"]) and zmin <= float(v["zoom"]) <= M.MAX_ZOOM):
        out.append(("ERROR", f"{p}.zoom must be a number in [{zmin:g}, {M.MAX_ZOOM:g}], got {v['zoom']!r}"
                             + ("" if zmin < M.MIN_ZOOM else " (camera min_zoom allows less)")))
    if "inset" in v:
        if v["inset"] not in INSETS:
            out.append(("ERROR", f"{p}.inset must be one of {', '.join(INSETS)} (fit / focus inside the frame minus its "
                                 "fixed boxes)"))
        elif "fit" not in v and "focus" not in v:
            out.append(("WARN", f"{p}.inset is used only with fit or focus"))
    if "focus" in v and str(v["focus"]) not in ids:
        out.append(("ERROR", f"{p}.focus: unknown target '{v['focus']}' (not a place or feature id of this scene)"))
    if "fit" in v:
        if not (isinstance(v["fit"], list) and v["fit"]):
            out.append(("ERROR", f"{p}.fit must be a non-empty list of place / feature ids"))
        else:
            for i in v["fit"]:
                if str(i) not in ids:
                    out.append(("ERROR", f"{p}.fit: unknown target '{i}' (not a place or feature id of this scene)"))
    if "padding" in v:
        if "fit" not in v:
            out.append(("WARN", f"{p}.padding is used only with fit"))
        if not (_num(v["padding"]) and 0 <= float(v["padding"]) <= MAX_PADDING):
            out.append(("ERROR", f"{p}.padding must be screen pixels in [0, {MAX_PADDING:g}]"))
    return out


def choreography_issues(camera: Any, scene: Mapping[str, Any], duration: Optional[float],
                        frame: Any = None, vp: Optional[Mapping[str, float]] = None, follow: Any = None,
                        pos_at: Any = None, extra_windows: Any = None,
                        free: Optional[Sequence[float]] = None) -> List[Tuple[str, str]]:
    """Lint a choreography: keys, view targets, timing (cue / event references, inside the slide), zoom limits,
    overlapping segments (ERROR) and fast large zooms / pans (WARN)."""
    out: List[Tuple[str, str]] = []
    if not isinstance(camera, Mapping):
        return [("ERROR", "camera must be a mapping")]
    for k in camera:
        if k not in CAMERA_KEYS:
            out.append(("ERROR", f"camera: unknown key '{k}' (a choreography has {', '.join(CAMERA_KEYS)}; "
                                 "the single-move form is {from, to, at_s, duration_s, ease})"))
    zmin = M.MIN_ZOOM
    if "min_zoom" in camera:
        mz = camera["min_zoom"]
        if mz == "contain":
            zmin = M.MIN_ZOOM_FLOOR
        elif _num(mz) and M.MIN_ZOOM_FLOOR <= float(mz) <= M.MIN_ZOOM:
            zmin = float(mz)
        else:
            out.append(("ERROR", f"camera.min_zoom must be \"contain\" or a number in [{M.MIN_ZOOM_FLOOR:g}, 1], "
                                 f"got {mz!r}"))
    pos_ids = sorted(set(item_positions(scene, frame)) | set(pos_at(0.0) if pos_at is not None else ()))
    evs = scene.get("events") if isinstance(scene.get("events"), list) else []
    ev_ids = [e.get("id") for e in evs if isinstance(e, Mapping)] + list(extra_windows or ())
    if "start" in camera:
        out.extend(_view_issues(camera["start"], "camera.start", pos_ids, zmin))
    kfs = camera.get("keyframes", [])
    if not isinstance(kfs, list):
        return out + [("ERROR", "camera.keyframes must be a list")]
    for i, kf in enumerate(kfs):
        p = f"camera.keyframes[{i}]"
        if not isinstance(kf, Mapping):
            out.append(("ERROR", f"{p} must be a mapping"))
            continue
        for k in kf:
            if k is True:  # YAML 1.1 reads a bare `on:` key as the boolean true
                out.append(("ERROR", f"{p}: key 'on' was read as true — quote it in YAML: \"on\": <event id>"))
            elif k not in KEYFRAME_KEYS:
                out.append(("ERROR", f"{p}: unknown key '{k}' (expected {', '.join(KEYFRAME_KEYS)})"))
        if "to" not in kf:
            out.append(("ERROR", f"{p}: missing 'to' (the view to move to)"))
        else:
            out.extend(_view_issues(kf["to"], f"{p}.to", pos_ids, zmin))
        timings = [k for k in ("at_s", "cue", "on") if kf.get(k) not in (None, "")]
        if not timings:
            out.append(("ERROR", f"{p}: no timing — give at_s, cue + fallback_s, or on: <event id>"))
        elif len(timings) > 1:
            out.append(("ERROR", f"{p}: give one of at_s, cue, on (got {', '.join(timings)})"))
        if "at_s" in kf and not (_num(kf["at_s"]) and float(kf["at_s"]) >= 0):
            out.append(("ERROR", f"{p}.at_s must be a number >= 0"))
        if kf.get("cue") not in (None, "") and not (_num(kf.get("fallback_s")) and float(kf["fallback_s"]) >= 0):
            out.append(("ERROR", f"{p}: a cue needs a numeric fallback_s >= 0 (deterministic without speech alignment)"))
        if "on" in kf and kf["on"] not in ev_ids:
            out.append(("ERROR", f"{p}.on: '{kf['on']}' is not an event id of this scene"))
        if "on_edge" in kf and kf["on_edge"] not in EDGES:
            out.append(("ERROR", f"{p}.on_edge must be start or end"))
        if ("on_edge" in kf or "delay_s" in kf) and "on" not in kf:
            out.append(("WARN", f"{p}: on_edge / delay_s are used only with on"))
        if "delay_s" in kf and not (_num(kf["delay_s"]) and 0 <= float(kf["delay_s"]) <= C.MAX_EVENT_DURATION_S):
            out.append(("ERROR", f"{p}.delay_s must be seconds in [0, {C.MAX_EVENT_DURATION_S:g}]"))
        d = kf.get("duration_s")
        if not (_num(d) and 0 < float(d) <= C.MAX_EVENT_DURATION_S):
            out.append(("ERROR", f"{p}.duration_s must be > 0 and <= {C.MAX_EVENT_DURATION_S:g} seconds, got {d!r}"))
        if "ease" in kf and kf["ease"] not in C.EASE_TOKENS:
            out.append(("ERROR", f"{p}.ease '{kf['ease']}' is not a contract easing token ({', '.join(C.EASE_TOKENS)})"))
    if any(lv == "ERROR" for lv, _ in out) or frame is None or vp is None:
        return out
    # resolved track: order, overlaps, slide bounds, speed
    track = build_track(camera, scene, frame, vp, follow, pos_at, extra_windows, free)
    last = None
    for seg in track["segs"]:
        what = f"camera {seg['kind']} '{seg['id']}' ({seg['t0']:g}–{seg['t1']:g} s)"
        if last is not None and seg["t0"] < last["t1"] - 1e-9:
            out.append(("ERROR", f"{what} starts before '{last['id']}' ends ({last['t1']:g} s): camera segments must "
                                 "not overlap"))
        if duration is not None and seg["t1"] > duration + 1e-9:
            out.append(("ERROR", f"{what} runs past the end of the slide ({duration:g} s)"))
        if seg["kind"] == "move":
            a, b, dur = seg["from"], seg["to"], seg["t1"] - seg["t0"]
            if dur > 0:
                octs = abs(math.log2(b["zoom"] / a["zoom"]))
                if octs / dur > MAX_ZOOM_RATE:
                    out.append(("WARN", f"{what}: fast zoom ×{b['zoom'] / a['zoom']:.2f} in {dur:g} s "
                                        f"({octs / dur:.2f} doublings/s > {MAX_ZOOM_RATE:g}); slow it down or split it"))
                z = a["zoom"] if a["zoom"] < b["zoom"] else b["zoom"]
                dx = (b["x"] - a["x"]) * vp["mw"] * vp["base"] * z / vp["w"]
                dy = (b["y"] - a["y"]) * vp["mh"] * vp["base"] * z / vp["w"]
                pan = math.sqrt(dx * dx + dy * dy)
                if pan / dur > MAX_PAN_RATE:
                    out.append(("WARN", f"{what}: fast pan ({pan / dur:.2f} screen widths/s > {MAX_PAN_RATE:g})"))
        last = seg
    return out
