"""The whole map-mode plan of a history_map slide, as the Stage computes it (Phase 2.1).

``plan(slide, width, height)`` = frame + resolved layer stack + symbols + label placement + legend box, from the slide
data and the viewport alone. ``stage/history-carto.js`` ``Stage.history.carto.plan`` computes the same object;
tests compare the two in node (labels, boxes and positions bit-identical; projected values ≤ 1e-12 where libm is
involved) and lint reports dropped labels from this Python side.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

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


# Phase 2.4 (HSD 1.10) — per-format cameras. ``camera_formats: {"9:16": <camera>}`` replaces the slide's ``camera`` when
# the Stage renders at that format (the viewport's aspect equals the format's exactly); every other format keeps
# ``camera``, so adding a 9:16 camera never changes the 16:9 output. Twin: history-carto.js C.activeCamera.
FORMAT_SIZES = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080)}


def format_of(width: float, height: float) -> Optional[str]:
    """The export format whose aspect is exactly width:height (cross-multiplied), else None."""
    for k, (fw, fh) in FORMAT_SIZES.items():
        if fw * height == fh * width:
            return k
    return None


def active_camera(slide: Mapping[str, Any], width: float, height: float) -> Any:
    """The camera the Stage uses at this viewport: camera_formats[format] when given, else camera."""
    cf = _parse(slide.get("camera_formats"))
    if isinstance(cf, Mapping):
        fmt = format_of(width, height)
        if fmt is not None and fmt in cf:
            return _parse(cf[fmt])
    return _parse(slide.get("camera"))


# Phase 2.4 (HSD 1.11) — per-format labels. ``label_formats: {"9:16": {<label id>: {label: <text>, priority: <p>}}}``
# changes a label's text and / or priority at that format only (a narrower frame has less room: a shorter name, or a
# key site promoted over minor ones); every other format keeps the authored labels, so it never changes 16:9.
# Applied to the placer's requests (point, polity and link labels alike) before placement; the rank is recomputed
# from the new priority and the label's class. Twin: history-carto.js C.applyLabelFormats.
def apply_label_formats(reqs: List[Dict[str, Any]], slide: Mapping[str, Any], width: float, height: float) -> None:
    lf = _parse(slide.get("label_formats"))
    if not isinstance(lf, Mapping):
        return
    fmt = format_of(width, height)
    over = _parse(lf.get(fmt)) if fmt is not None else None
    if not isinstance(over, Mapping):
        return
    for q in reqs:
        o = over.get(q["id"])
        if not isinstance(o, Mapping):
            continue
        if isinstance(o.get("label"), str) and o["label"].strip():
            q["text"] = o["label"]
        if o.get("priority") in K.PRIORITY_RANK:
            q["rank"] = K.PRIORITY_RANK[o["priority"]] + K.LABEL_CLASSES[q["cls"]]["rank"]


def slide_viewport(camera: Any, width: float, height: float, frame: Any) -> Dict[str, float]:
    """The cover viewport with the camera's zoom floor (``min_zoom``, HSD 1.10) when it has one."""
    vp = M.viewport(width, height, frame.width, frame.height, "cover")
    if isinstance(camera, Mapping) and "min_zoom" in camera:
        vp = M.viewport_with_floor(vp, camera["min_zoom"])
    return vp


def free_rect(boxes: Sequence[Sequence[float]], width: float, height: float) -> Tuple[float, float, float, float]:
    """The frame's free band [x0, y0, x1, y1] for ``inset: boxes`` views: the full width, between the lowest bottom of
    the fixed boxes in the upper half (cartouche, date chip, phase card) and the highest top of those in the lower half
    (legend, sides key). Boxes are [x, y, w, h]."""
    top = 0.0
    bottom = float(height)
    for b in boxes:
        if b[1] + b[3] / 2 < height / 2:
            e = b[1] + b[3]
            top = e if e > top else top
        else:
            bottom = b[1] if b[1] < bottom else bottom
    if bottom < top:
        bottom = top
    return (0.0, top, float(width), bottom)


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


def _uses_inset(camera: Any) -> bool:
    if not CH.is_choreography(camera):
        return False
    views = [camera.get("start")] + [k.get("to") for k in (camera.get("keyframes") or []) if isinstance(k, Mapping)]
    return any(isinstance(v, Mapping) and v.get("inset") is not None for v in views)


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
    camera = active_camera(slide, width, height)
    vp = slide_viewport(camera, width, height, frame)
    track = None
    rest = None
    windows = None   # the time span each camera sample stands for (choreography only)
    scene["events"] = _parse(slide.get("events")) or []
    scene["polities"] = _parse(slide.get("polities")) or []
    routes = R.plan_routes(scene, frame, frame.width, frame.height)  # Phase 2.2: animated routes
    terr = T.plan(scene, frame, frame.width, frame.height) if "territories" in visible else None  # Phase 2.3
    follow = R.follow_segments(scene, routes)
    bp = battle_plan(slide, frame)  # Phase 3.2: unit movements / phases (None without units or phases)
    net = NW.plan(scene, frame, frame.width, frame.height)  # Phase 4.2: hubs, links, flows (None without a network)
    # fixed boxes (camera-independent; Phase 2.4: computed before the camera so `inset: boxes` views can avoid them)
    legend = _parse(slide.get("legend")) or {}
    show_legend = "legend" in visible and legend.get("show", True) is True
    rows = K.legend_items(scene, visible, bool(spec.get("basemap"))) if show_legend else []
    if terr and show_legend:
        rows = T.legend_rows(rows, scene, terr, visible)
    if show_legend and net is not None:
        rows = rows + NW.legend_rows(scene)
    portrait = height > width  # Phase 2.4: vertical layout of the fixed boxes (labels.PORTRAIT)
    layout: Dict[str, Any] = {"portrait": portrait, "title_lines": None, "period_lines": None, "legend_cols": 1,
                              "legend_col_w": None}
    l_title, l_pos = str(legend.get("title", "Legend")), str(legend.get("position", "bottom_right"))
    if l_pos not in K.LEGEND_POSITIONS:
        l_pos = K.LEGEND_POSITIONS[0]
    lfirst = None   # the default legend layout {cols, w, h, col_w}; placed with the sides key by layout.arrange_boxes
    if portrait:
        lp = L.legend_portrait(rows, l_title, l_pos, width, height) if show_legend else None
        if lp:
            lfirst = {"cols": lp["cols"], "w": lp["box"][2], "h": lp["box"][3], "col_w": lp["col_w"]}
        cp = L.cartouche_portrait(str(slide.get("title") or ""), str(slide.get("period_label") or ""), width)
        cbox = tuple(cp["box"]) if cp else None
        if cp:
            layout["title_lines"], layout["period_lines"] = cp["title_lines"], cp["period_lines"]
    else:
        lb0 = L.legend_box(rows, l_title, l_pos, width, height) if show_legend else None
        if lb0:
            lfirst = {"cols": 1, "w": lb0[2], "h": lb0[3], "col_w": None}
        cbox = L.cartouche_box(str(slide.get("title") or ""), str(slide.get("period_label") or ""))
    chip = T.chip_box(terr, cbox) if terr else None
    if chip and portrait and not cbox:
        chip = (chip[0], L.PORTRAIT["top"], chip[2], chip[3])
    pbox = None
    if bp is not None:  # Phase 3.2: the phase indicator
        from . import battle as B
        pbox = B.phase_box(bp["phases"], width)
        if pbox and portrait:  # under the cartouche / date chip, left-aligned, at most the frame's inner width
            below = max([L.PORTRAIT["top"] - L.PORTRAIT["gap"]] + [b[1] + b[3] for b in (cbox, chip) if b])
            pw = pbox[2] if pbox[2] < width - 2 * L.PORTRAIT["side"] else width - 2 * L.PORTRAIT["side"]
            pbox = (L.PORTRAIT["side"], below + L.PORTRAIT["gap"], pw, pbox[3])
    # legend + sides key around the top boxes (polish round: collision-aware, camera-independent — layout.py)
    from .layout import arrange_boxes, units_key_size
    lspec = ({"position": l_pos, "variants": L.legend_variants(rows, l_title, lfirst, width, height)}
             if lfirst else None)
    ar = arrange_boxes(width, height, [b for b in (cbox, chip, pbox) if b], lspec,
                       units_key_size(slide, bp, frame.width / frame.height))
    lbox = ar["legend"]
    kb = ar["key"]
    if lbox:
        layout["legend_cols"], layout["legend_col_w"] = ar["cols"], ar["col_w"]
    free = None
    if _uses_inset(camera):  # Phase 2.4: the free band between the fixed boxes (incl. the sides key)
        free = free_rect([b for b in (cbox, chip, pbox, lbox, kb) if b], width, height)
    if follow and not CH.is_choreography(camera):
        camera = legacy_as_choreography(camera)
    if CH.is_choreography(camera):  # Phase 2.2: keyframes (+ follow segments); labels checked along the whole path
        hooks = battle_hooks(bp)
        track = CH.build_track(camera, scene, frame, vp, follow, free=free, **hooks)
        samples = CH.track_samples(track, vp)
        cams = [c for c, _ in samples]
        rest = [r for _, r in samples]
        windows = CH.track_sample_windows(track, vp)
    else:
        cams = camera_samples(camera, vp)
    syms = K.symbol_items(scene, frame, visible)
    for s in syms:
        s["pts"] = [list(M.to_viewport(s["u"], s["v"], c, vp)) for c in cams]
    obstacles: List[Any] = L.symbol_boxes(syms)
    if cbox:
        obstacles.append([cbox] * len(cams))
    if lbox:
        obstacles.append([lbox] * len(cams))
    if chip:
        obstacles.append([chip] * len(cams))
    if kb:  # the sides key hides what is under it like the legend does
        obstacles.append([kb] * len(cams))
    if bp is not None:  # Phase 3.2: the phase indicator and the unit tokens (where they rest) are fixed obstacles
        if pbox:
            obstacles.append([pbox] * len(cams))
        obstacles.extend(unit_obstacles(slide, frame, bp, cams, vp, windows))
    reqs = K.label_requests(scene, frame, visible)
    if terr:  # one label per polity instead of per state (a state's outline changes; its polity's label does not)
        sids = {x["id"] for x in terr["states"]}
        reqs = [q for q in reqs if q["id"] not in sids] + T.label_requests(terr, scene, frame, frame.width, frame.height, visible)
    reqs = reqs + NW.label_requests(net, visible)  # Phase 4.2: link labels
    apply_label_formats(reqs, slide, width, height)  # Phase 2.4 (HSD 1.11): per-format label text / priority
    for q in reqs:
        q["pts"] = [list(M.to_viewport(q["u"], q["v"], c, vp)) for c in cams]
    if net is not None:  # Phase 4.2: hub rings are obstacles; a hub site's label sits outside its ring
        obstacles.extend(NW.ring_boxes(net, cams, vp))
        NW.widen_hub_labels(reqs, net)
    placed = L.place(reqs, width, height, obstacles, rest)
    eng = None
    if bp is not None and any(e["label"] for e in bp["engagements"]):  # Phase 2.4: engagement labels avoid unit tokens
        fixed = [b for b in (cbox, lbox, chip, pbox, kb) if b]
        eng = engage_label_offsets(slide, frame, bp, track, vp, placed, reqs, fixed, width, height)
    return {"frame": frame.describe(), "stack": stack, "cameras": cams, "symbols": syms, "labels": placed,
            "legend": {"rows": rows, "box": list(lbox) if lbox else None}, "cartouche": list(cbox) if cbox else None,
            "track": track, "rest": rest, "routes": routes, "territories": terr, "chip": list(chip) if chip else None,
            "battle": bp, "phase_box": list(pbox) if pbox else None, "units_key": list(kb) if kb else None,
            "network": net, "engage_labels": eng, "layout": layout, "free": list(free) if free else None}


# Phase 2.4 — engagement labels in the placer. template.js draws an engagement's label at the middle of its arrow,
# pushed off the arrow along its normal; before 2.4 always centred 22 px off, so "The hardest cavalry fight" sat on
# the "Mazaeus" token (history-battle-phases, ~31–33 s). Now a slot [normal offset, horizontal shift]: the label
# centred on that point (shift 0), or starting / ending there (shift ±w/2). The first slot whose box, at every
# sampled moment the label shows, overlaps no unit token (where the units are at that moment), no placed map label,
# no fixed box (cartouche, legend, date chip, phase card), no earlier engagement label and stays inside the safe frame;
# when none is free, the one with the fewest hits (ties: the earlier slot). [22, 0] first: a free label stays put.

def _camera_fn(slide: Mapping[str, Any], track: Optional[Mapping[str, Any]], vp: Mapping[str, float]):
    if track:
        return lambda t: CH.camera_at_track(t, track, vp)
    raw = active_camera(slide, vp["w"], vp["h"]) or {}
    raw = raw if isinstance(raw, Mapping) else {}
    move = {"from": M.parse_camera(raw.get("from") or raw.get("to")), "to": M.parse_camera(raw.get("to") or raw.get("from")),
            "at_s": float(raw.get("at_s") or 0), "duration_s": float(raw.get("duration_s") or 0),
            "ease": raw.get("ease") or M.DEFAULT_EASE}
    return lambda t: M.camera_at(t, move, vp)


def engage_label_offsets(slide: Mapping[str, Any], frame: Any, bp: Mapping[str, Any], track: Optional[Mapping[str, Any]],
                         vp: Mapping[str, float], placed: List[Dict[str, Any]], reqs: List[Dict[str, Any]],
                         fixed: List[Sequence[float]], width: float, height: float) -> Dict[str, List[float]]:
    """engagement id → [offset along the arrow's normal, horizontal shift] (px); twin of history-carto.js
    C.engageOffsets."""
    from . import battle as B
    from . import units as UN
    EL = B.ENGAGE_LABEL
    cam_at = _camera_fn(slide, track, vp)
    aspect = bp["aspect"]
    items = {it["id"]: it for it in UN.plan(slide, frame.width / frame.height)}
    toks = []
    for uid in bp["order"]:
        it = items.get(uid)
        tr = bp["units"][uid]
        box = B.token_box(it, tr["versions"], bool(tr["states"])) if it is not None else None
        if box is not None:
            toks.append((uid, box))
    req = {q["id"]: q for q in reqs}
    labs = [(req[x["id"]], x) for x in placed if x["placed"]]
    done: List[Tuple[Dict[str, Any], List[float], float]] = []   # (engagement, slot, label width)
    out: Dict[str, List[float]] = {}

    def geom(e: Mapping[str, Any], t: float, cam: Mapping[str, float]) -> Optional[Tuple[float, float, float, float]]:
        r = B.engage_at(e, t)
        if not (r["o"] * r["p"] > 0):
            return None
        a = B.unit_at(bp["units"][e["a"]], t, aspect)
        b = B.unit_at(bp["units"][e["b"]], t, aspect)
        ax, ay = M.to_viewport(a["u"], a["v"], cam, vp)
        bx, by = M.to_viewport(b["u"], b["v"], cam, vp)
        dx, dy = bx - ax, by - ay
        ln = math.sqrt(dx * dx + dy * dy)
        ux, uy = (dx / ln, dy / ln) if ln > 0 else (1.0, 0.0)
        if ln - EL["start_px"] - EL["end_px"] > 0:
            sx, sy = ax + ux * EL["start_px"], ay + uy * EL["start_px"]
            ex, ey = bx - ux * EL["end_px"], by - uy * EL["end_px"]
        else:
            sx, sy = (ax + bx) / 2, (ay + by) / 2
            ex, ey = sx, sy
        return (sx + ex) / 2, (sy + ey) / 2, ux, uy

    def box_at(g, slot: List[float], w: float) -> Tuple[float, float, float, float]:
        mx, my, ux, uy = g
        h = EL["size"] * L.LINE_HEIGHT + 2 * EL["pad"]
        return (mx - uy * slot[0] + slot[1] - w / 2, my + ux * slot[0] - h / 2, w, h)

    for e in bp["engagements"]:
        if not e["label"]:
            continue
        text = str(e["label"]) + (" (?)" if e["uncertain"] else "")
        w = L.text_width(text, EL["size"], 600) + 2 * EL["pad"]
        t_end = e["t1"] + B.ENGAGE_FADE_S
        times = [e["t0"] + (t_end - e["t0"]) * k / (EL["samples"] - 1) for k in range(EL["samples"])]
        frames = []
        for t in times:
            cam = cam_at(t)
            g = geom(e, t, cam)
            if g is None:
                continue
            obs: List[Sequence[float]] = list(fixed)
            for uid, tb in toks:
                st = B.unit_at(bp["units"][uid], t, aspect)
                x, y = M.to_viewport(st["u"], st["v"], cam, vp)
                obs.append((x + tb[0], y + tb[1], tb[2], tb[3]))
            for q, pl in labs:
                x, y = M.to_viewport(q["u"], q["v"], cam, vp)
                obs.append((x + pl["dx"], y + pl["dy"], pl["w"], pl["h"]))
            for pe, poff, pw in done:
                pg = geom(pe, t, cam)
                if pg is not None:
                    obs.append(box_at(pg, poff, pw))
            frames.append((g, obs))
        best, best_n = [EL["offsets"][0], 0.0], None
        slots = [[off, sh * w] for off in EL["offsets"] for sh in EL["shifts"]]
        for off in slots:
            n = 0
            for g, obs in frames:
                bx = box_at(g, off, w)
                if bx[0] < L.MARGIN or bx[1] < L.MARGIN or bx[0] + bx[2] > width - L.MARGIN or bx[1] + bx[3] > height - L.MARGIN:
                    n += 1
                n += sum(1 for o in obs if L._hit(bx, o))
            if best_n is None or n < best_n:
                best, best_n = off, n
            if n == 0:
                break
        out[e["id"]] = best
        done.append((e, best, w))
    return out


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


OFF_BOX = (-1e9, -1e9, 0.0, 0.0)   # an obstacle that is not there at this sample (hits nothing)


def unit_obstacles(slide: Mapping[str, Any], frame: Any, bp: Mapping[str, Any], cams: List[Dict[str, float]],
                   vp: Mapping[str, float], windows: Optional[Sequence[Tuple[float, float]]] = None
                   ) -> List[List[Tuple[float, float, float, float]]]:
    """Phase 3.2 (fixes the 3.1 open item "unit labels are outside the label placer"): every unit token (symbol, state
    tag, label, strength / losses lines; battle.token_box) is an obstacle for map labels at each place the unit rests
    (its anchor and the end of each move), at every camera sample. Conservative: a map label never covers a unit
    token where it stands still; tokens in motion are not sampled.

    ``windows`` (render-coverage round; one [t_a, t_b] per camera sample, choreo.track_sample_windows): a unit with a
    ``place`` event is not on the map before that event starts, so it is no obstacle at a sample whose whole span ends
    before it (history-showcase: the Tyre label was dropped at the wide opening view for fleet tokens that are only
    placed after the camera has moved in). Without windows every sample counts (unchanged)."""
    from . import battle as B
    from . import units as UN
    out: List[List[Tuple[float, float, float, float]]] = []
    items = {it["id"]: it for it in UN.plan(slide, frame.width / frame.height)}
    place_at: Dict[str, float] = {}   # first `place` event of each unit (as template.js times it)
    for ev in _parse(slide.get("events")) or []:
        if isinstance(ev, Mapping) and ev.get("action") == "place" and isinstance(ev.get("target"), str) \
                and ev["target"] not in place_at:
            place_at[ev["target"]] = CH.event_start(ev)
    for uid in bp["order"]:
        it = items.get(uid)
        tr = bp["units"][uid]
        if it is None:
            continue
        box = B.token_box(it, tr["versions"], bool(tr["states"]))
        if box is None:
            continue
        rests = [tr["rest0"]] + [m["to"] for m in tr["moves"]]
        on = place_at.get(uid, 0.0)
        for r in rests:
            boxes = []
            for k, c in enumerate(cams):
                if windows is not None and windows[k][1] <= on:
                    boxes.append(OFF_BOX)
                    continue
                x, y = M.to_viewport(r["u"], r["v"], c, vp)
                boxes.append((x + box[0], y + box[1], box[2], box[3]))
            out.append(boxes)
    return out


def dropped_labels(slide: Mapping[str, Any], width: float = 1920, height: float = 1080) -> List[str]:
    p = plan(slide, width, height)
    return [x["id"] for x in p["labels"] if not x["placed"]] if p else []
