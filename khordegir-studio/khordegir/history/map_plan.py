"""The whole map-mode plan of a history_map slide, as the Stage computes it (Phase 2.1).

``plan(slide, width, height)`` = frame + resolved layer stack + symbols + label placement + legend box, from the slide
data and the viewport alone. ``stage/history-carto.js`` ``Stage.history.carto.plan`` computes the same object;
tests compare the two in node (labels, boxes and positions bit-identical; projected values ≤ 1e-12 where libm is
involved) and lint reports dropped labels from this Python side.
"""
from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional, Tuple

from . import cartography as K
from . import choreo as CH
from . import routes as R
from . import territories as T
from . import labels as L
from . import network as NW
from . import stage_math as M
from .projection import MapFrame, ProjectionError


def _parse(v: Any) -> Any:
    if isinstance(v, str):
        import json
        try:
            return json.loads(v)
        except ValueError:
            return None
    return v


def camera_samples(camera: Any, vp: Mapping[str, float], n: int = L.LABEL_SAMPLES) -> List[Dict[str, float]]:
    """The camera at n evenly spaced points of the move's progress (from → to), clamped. A still frame → n equal
    cameras. Linear in centre and zoom (only + − × ÷); labels are checked at each sample."""
    raw = _parse(camera) or {}
    if not isinstance(raw, Mapping):
        raw = {}
    a = M.clamp_camera(M.parse_camera(raw.get("from") or raw.get("to")), vp)
    b = M.clamp_camera(M.parse_camera(raw.get("to") or raw.get("from")), vp)
    out = []
    for k in range(n):
        e = k / (n - 1)
        out.append(M.clamp_camera({"x": a["x"] + (b["x"] - a["x"]) * e, "y": a["y"] + (b["y"] - a["y"]) * e,
                                   "zoom": a["zoom"] + (b["zoom"] - a["zoom"]) * e}, vp))
    return out


def legacy_as_choreography(camera: Any) -> Dict[str, Any]:
    """A Phase 1.3 single move (or none) as a choreography, so follow_route segments can join it."""
    raw = camera if isinstance(camera, Mapping) else {}
    out: Dict[str, Any] = {"start": M.parse_camera(raw.get("from") or raw.get("to")), "keyframes": []}
    d = raw.get("duration_s")
    if raw.get("to") is not None and isinstance(d, (int, float)) and not isinstance(d, bool) and d > 0:
        out["keyframes"].append({"id": "camera.move", "to": M.parse_camera(raw["to"]), "at_s": raw.get("at_s", 0),
                                 "duration_s": d, "ease": raw.get("ease", M.DEFAULT_EASE)})
    return out


def plan(slide: Mapping[str, Any], width: float, height: float) -> Optional[Dict[str, Any]]:
    spec = _parse(slide.get("map"))
    if not isinstance(spec, Mapping):
        return None
    try:
        frame = MapFrame(spec)
    except ProjectionError:
        return None
    scene = {"places": _parse(slide.get("places")) or [], "features": _parse(slide.get("features")) or []}
    for k in ("hubs", "links", "network"):  # Phase 4.2 networks
        if slide.get(k) is not None:
            scene[k] = _parse(slide.get(k))
    stack = K.layer_stack(_parse(slide.get("layers")))
    visible = [x["id"] for x in stack if x["visible"]]
    vp = M.viewport(width, height, frame.width, frame.height, "cover")
    camera = _parse(slide.get("camera"))
    track = None
    rest = None
    scene["events"] = _parse(slide.get("events")) or []
    scene["polities"] = _parse(slide.get("polities")) or []
    routes = R.plan_routes(scene, frame, frame.width, frame.height)  # Phase 2.2: animated routes
    terr = T.plan(scene, frame, frame.width, frame.height) if "territories" in visible else None  # Phase 2.3
    follow = R.follow_segments(scene, routes)
    bp = battle_plan(slide, frame)  # Phase 3.2: unit movements / phases (None without units or phases)
    net = NW.plan(scene, frame, frame.width, frame.height)  # Phase 4.2: hubs, links, flows (None without a network)
    if follow and not CH.is_choreography(camera):
        camera = legacy_as_choreography(camera)
    if CH.is_choreography(camera):  # Phase 2.2: keyframes (+ follow segments); labels checked along the whole path
        hooks = battle_hooks(bp)
        track = CH.build_track(camera, scene, frame, vp, follow, **hooks)
        samples = CH.track_samples(track, vp)
        cams = [c for c, _ in samples]
        rest = [r for _, r in samples]
    else:
        cams = camera_samples(slide.get("camera"), vp)
    syms = K.symbol_items(scene, frame, visible)
    for s in syms:
        s["pts"] = [list(M.to_viewport(s["u"], s["v"], c, vp)) for c in cams]
    legend = _parse(slide.get("legend")) or {}
    show_legend = "legend" in visible and legend.get("show", True) is True
    rows = K.legend_items(scene, visible, bool(spec.get("basemap"))) if show_legend else []
    if terr and show_legend:
        rows = T.legend_rows(rows, scene, terr, visible)
    if show_legend and net is not None:
        rows = rows + NW.legend_rows(scene)
    lbox = L.legend_box(rows, str(legend.get("title", "Legend")), str(legend.get("position", "bottom_right")),
                        width, height) if show_legend else None
    cbox = L.cartouche_box(str(slide.get("title") or ""), str(slide.get("period_label") or ""))
    obstacles: List[Any] = L.symbol_boxes(syms)
    if cbox:
        obstacles.append([cbox] * len(cams))
    if lbox:
        obstacles.append([lbox] * len(cams))
    chip = T.chip_box(terr, cbox) if terr else None
    if chip:
        obstacles.append([chip] * len(cams))
    pbox = None
    if bp is not None:  # Phase 3.2: the phase indicator and the unit tokens (where they rest) are fixed obstacles
        from . import battle as B
        pbox = B.phase_box(bp["phases"], width)
        if pbox:
            obstacles.append([pbox] * len(cams))
        obstacles.extend(unit_obstacles(slide, frame, bp, cams, vp))
    reqs = K.label_requests(scene, frame, visible)
    if terr:  # one label per polity instead of per state (a state's outline changes; its polity's label does not)
        sids = {x["id"] for x in terr["states"]}
        reqs = [q for q in reqs if q["id"] not in sids] + T.label_requests(terr, scene, frame, frame.width, frame.height, visible)
    reqs = reqs + NW.label_requests(net, visible)  # Phase 4.2: link labels
    for q in reqs:
        q["pts"] = [list(M.to_viewport(q["u"], q["v"], c, vp)) for c in cams]
    if net is not None:  # Phase 4.2: hub rings are obstacles; a hub site's label sits outside its ring
        obstacles.extend(NW.ring_boxes(net, cams, vp))
        NW.widen_hub_labels(reqs, net)
    placed = L.place(reqs, width, height, obstacles, rest)
    return {"frame": frame.describe(), "stack": stack, "cameras": cams, "symbols": syms, "labels": placed,
            "legend": {"rows": rows, "box": list(lbox) if lbox else None}, "cartouche": list(cbox) if cbox else None,
            "track": track, "rest": rest, "routes": routes, "territories": terr, "chip": list(chip) if chip else None,
            "battle": bp, "phase_box": list(pbox) if pbox else None,
            "network": net}


def battle_plan(slide: Mapping[str, Any], frame: Any) -> Optional[Dict[str, Any]]:
    """Phase 3.2: the battle timeline of a slide with units or phases (battle.plan on the map frame's aspect)."""
    units = _parse(slide.get("units"))
    phases = _parse(slide.get("phases"))
    if not (isinstance(units, list) and units) and not (isinstance(phases, list) and phases):
        return None
    from . import battle as B
    scene = {k: _parse(slide.get(k)) for k in ("units", "sides", "events", "phases", "unit_pack")}
    return B.plan(scene, frame.width / frame.height)


def battle_hooks(bp: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    """choreo.build_track hooks: units framed where they are when the camera arrives; keyframes "on" a phase."""
    if bp is None:
        return {}
    from . import battle as B
    return {"pos_at": (lambda t: B.positions_at(bp, t)) if bp["order"] else None,
            "extra_windows": {p["id"]: (p["t0"], p["t1"]) for p in bp["phases"]}}


def unit_obstacles(slide: Mapping[str, Any], frame: Any, bp: Mapping[str, Any], cams: List[Dict[str, float]],
                   vp: Mapping[str, float]) -> List[List[Tuple[float, float, float, float]]]:
    """Phase 3.2 (fixes the 3.1 open item "unit labels are outside the label placer"): every unit token (symbol, state
    tag, label, strength / losses lines; battle.token_box) is an obstacle for map labels at each place the unit rests
    (its anchor and the end of each move), at every camera sample. Conservative: a map label never covers a unit
    token where it stands still; tokens in motion are not sampled."""
    from . import battle as B
    from . import units as UN
    out: List[List[Tuple[float, float, float, float]]] = []
    items = {it["id"]: it for it in UN.plan(slide, frame.width / frame.height)}
    for uid in bp["order"]:
        it = items.get(uid)
        tr = bp["units"][uid]
        if it is None:
            continue
        box = B.token_box(it, tr["versions"], bool(tr["states"]))
        if box is None:
            continue
        rests = [tr["rest0"]] + [m["to"] for m in tr["moves"]]
        for r in rests:
            boxes = []
            for c in cams:
                x, y = M.to_viewport(r["u"], r["v"], c, vp)
                boxes.append((x + box[0], y + box[1], box[2], box[3]))
            out.append(boxes)
    return out


def dropped_labels(slide: Mapping[str, Any], width: float = 1920, height: float = 1080) -> List[str]:
    p = plan(slide, width, height)
    return [x["id"] for x in p["labels"] if not x["placed"]] if p else []
