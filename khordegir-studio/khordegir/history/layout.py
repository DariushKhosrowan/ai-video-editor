"""Fixed boxes of a history_map frame and their lint at each export format (Phase 2.4).

The title cartouche, date chip, phase card and legend come from ``map_plan.plan`` (16:9 or the vertical layout of
``labels.PORTRAIT``); the sides key is drawn by ``templates/history_map/template.js`` (``buildUnits``) and measured
here the same way (bundled-font metrics, same paddings) — ``tests/test_history_vertical.py`` compares it with the drawn
DOM box. ``layout_issues`` warns when a box leaves the frame or two boxes overlap: what does not fit a 9:16 frame
is reported before a render, never drawn off-screen silently.
"""
from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from . import labels as L

FORMAT_SIZES = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080)}
FORMATS = tuple(FORMAT_SIZES)
# sides key (template.js buildUnits)
KEY = {"pad": 14.0, "row": 30.0, "sub": 22.0, "sw": 22.0, "ts": 20.0, "ss": 16.0, "gap": 14.0, "note": 24.0}


def _parse(v: Any) -> Any:
    if isinstance(v, str):
        import json
        try:
            return json.loads(v)
        except ValueError:
            return None
    return v


def units_key_box(slide: Mapping[str, Any], plan: Mapping[str, Any], width: float, height: float
                  ) -> Optional[Tuple[float, float, float, float]]:
    """The sides key's box [x, y, w, h] as template.js places it (None without sides)."""
    from . import units as UN
    sides = [x for x in (_parse(slide.get("sides")) or []) if isinstance(x, Mapping)]
    units = _parse(slide.get("units"))
    if not sides or not (isinstance(units, list) and units):
        return None
    bp = plan.get("battle")
    fr = plan["frame"]
    items = UN.plan(slide, fr["size"][0] / fr["size"][1])
    note = "Unit positions schematic" if any(x.get("placement") == "schematic" for x in items) else None
    w = 0.0
    bh = KEY["pad"] * 2 + (KEY["note"] if note else 0.0)

    def v_lines(v: Mapping[str, Any]) -> List[str]:
        return [x for x in (v.get("strength"), ("losses: " + str(v["casualties"])) if v.get("casualties") else None) if x]

    for x in sides:
        t = str(x.get("label") or x.get("id"))
        st = UN.strength_label(x["strength"]) if isinstance(x.get("strength"), Mapping) else None
        vs = bp["sides"].get(x.get("id")) if bp and len(bp["sides"].get(x.get("id")) or []) > 1 else None
        tw = L.text_width(t, KEY["ts"], 400)
        w = tw if tw > w else w
        n_sub = 0
        if vs:
            for v in vs:
                for ln in v_lines(v):
                    sx = L.text_width(ln, KEY["ss"], 400)
                    w = sx if sx > w else w
            n_sub = max(len(v_lines(v)) for v in vs)
        elif st:
            sx = L.text_width(st, KEY["ss"], 400)
            w = sx if sx > w else w
            n_sub = 1
        bh = bh + KEY["row"] + KEY["sub"] * n_sub
    if note:
        tw = L.text_width(note, KEY["ss"], 400)
        if tw > w + KEY["sw"] + 10:
            w = tw - KEY["sw"] - 10
    bw = KEY["pad"] * 2 + KEY["sw"] + 10 + w
    lb = plan["legend"]["box"]
    portrait = height > width
    x0 = (lb[0] + lb[2] - bw if lb[0] + lb[2] / 2 > width / 2 else lb[0]) if lb else 64.0
    x0 = max(24.0, min(x0, width - 24 - bw))
    if not lb and portrait:
        x0 = max(24.0, min(L.PORTRAIT["side"], width - 24 - bw))
    y0 = lb[1] - bh - KEY["gap"] if lb else height - (L.PORTRAIT["bottom"] if portrait else 64.0) - bh
    if lb and y0 < 24:
        right = lb[0] + lb[2] / 2 > width / 2
        x0 = lb[0] - KEY["gap"] - bw if right else lb[0] + lb[2] + KEY["gap"]
        x0 = max(24.0, min(x0, width - 24 - bw))
        y0 = max(24.0, lb[1] + lb[3] - bh)
    return (x0, y0, bw, bh)


def fixed_boxes(slide: Mapping[str, Any], plan: Mapping[str, Any], width: float, height: float
                ) -> List[Tuple[str, Sequence[float]]]:
    out: List[Tuple[str, Sequence[float]]] = []
    for name, b in (("title cartouche", plan.get("cartouche")), ("date chip", plan.get("chip")),
                    ("phase card", plan.get("phase_box")), ("legend", plan["legend"]["box"])):
        if b:
            out.append((name, b))
    kb = units_key_box(slide, plan, width, height)
    if kb:
        out.append(("sides key", kb))
    return out


def layout_issues(slide: Mapping[str, Any], fmt: str) -> List[Tuple[str, str]]:
    """WARN for a fixed box outside the frame (MARGIN safe frame) or two fixed boxes overlapping, at format fmt;
    in a vertical frame also for a phase card narrower than its text (clipped)."""
    from . import map_plan as MP
    width, height = FORMAT_SIZES.get(fmt, FORMAT_SIZES["16:9"])
    p = MP.plan(slide, width, height)
    if p is None:
        return []
    out: List[Tuple[str, str]] = []
    boxes = fixed_boxes(slide, p, width, height)
    m = L.MARGIN
    for name, b in boxes:
        if b[0] < m - 1e-9 or b[1] < m - 1e-9 or b[0] + b[2] > width - m + 1e-9 or b[1] + b[3] > height - m + 1e-9:
            out.append(("WARN", f"{fmt}: the {name} ({b[2]:.0f}×{b[3]:.0f} px at {b[0]:.0f}, {b[1]:.0f}) overflows the "
                                f"{width}×{height} frame — shorten its text"))
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            if L._hit(boxes[i][1], boxes[j][1]):
                out.append(("WARN", f"{fmt}: the {boxes[i][0]} and the {boxes[j][0]} overlap — shorten their text or "
                                    f"move the legend (legend.position)"))
    bp = p.get("battle")
    if bp and p.get("phase_box") and height > width:
        from . import battle as B
        full = B.phase_box(bp["phases"], width)
        if full and full[2] > p["phase_box"][2] + 1e-9:
            out.append(("WARN", f"{fmt}: a phase label / kicker is wider than the frame's phase card "
                                f"({full[2]:.0f} > {p['phase_box'][2]:.0f} px) and is cut — shorten it"))
    gone = [x["id"] for x in p["labels"] if not x["placed"]]
    if gone:
        out.append(("WARN", f"{len(gone)} label(s) have no free position at {fmt} and are not drawn: {', '.join(gone)} "
                            "(raise their priority, shorten them or zoom in)"))
    return out


# Phase 2.4 (HSD 1.10) — framing lint: what a 9:16 render crops out or hides under its fixed boxes. Closes the 2.4 lint
# gap "unit tokens under fixed boxes (legend / sides key / phase card) are not checked (labels are)" and the 9:16
# crop of history-map-sequence (Egypt, Susa, Persepolis outside the portrait frame).
def _rest_times(track: Optional[Mapping[str, Any]], slide: Mapping[str, Any], width: float, height: float) -> List[float]:
    """When the camera rests: t = 0 and the end of every camera segment (single move: its end)."""
    from . import map_plan as MP
    out = [0.0]
    if track:
        out.extend(float(sg["t1"]) for sg in track["segs"])
    else:
        raw = MP.active_camera(slide, width, height)
        if isinstance(raw, Mapping) and isinstance(raw.get("duration_s"), (int, float)) and raw.get("duration_s"):
            out.append(float(raw.get("at_s") or 0) + float(raw["duration_s"]))
    return sorted(set(out))


def _in_shot(x: float, y: float, width: float, height: float, boxes: Sequence[Tuple[str, Sequence[float]]]) -> Optional[str]:
    """None when (x, y) is inside the safe frame and under no fixed box; else what hides it."""
    m = L.MARGIN
    if x < m or y < m or x > width - m or y > height - m:
        return "outside the frame"
    for name, b in boxes:
        if b[0] <= x <= b[0] + b[2] and b[1] <= y <= b[1] + b[3]:
            return f"under the {name}"
    return None


def _priorities(slide: Mapping[str, Any]) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for coll in ("places", "features"):
        for it in _parse(slide.get(coll)) or []:
            if isinstance(it, Mapping) and it.get("id") is not None:
                out[str(it["id"])] = str(it.get("priority") or "")
    return out


def _reveal_end(slide: Mapping[str, Any]) -> float:
    """End of the slide's first `reveal` event (units and symbols are shown from then on; 0 without one)."""
    from .choreo import event_window
    for ev in _parse(slide.get("events")) or []:
        if isinstance(ev, Mapping) and ev.get("action") == "reveal":
            return event_window(ev)[1]
    return 0.0


def framing_state(slide: Mapping[str, Any], fmt: str) -> Optional[Dict[str, Any]]:
    """At format fmt: {sites: {id: [why hidden at each rest time, None = in shot]}, units: [(unit id, t, why)], times}.
    Key sites are the drawn point symbols (places, point features, hub sites) whose priority is not minor."""
    from . import map_plan as MP
    from .projection import MapFrame
    from . import stage_math as M
    width, height = FORMAT_SIZES.get(fmt, FORMAT_SIZES["16:9"])
    p = MP.plan(slide, width, height)
    if p is None:
        return None
    fr = MapFrame(_parse(slide["map"]))
    vp = MP.slide_viewport(MP.active_camera(slide, width, height), width, height, fr)
    cam_at = MP._camera_fn(slide, p["track"], vp)
    times = _rest_times(p["track"], slide, width, height)
    boxes = fixed_boxes(slide, p, width, height)
    pri = _priorities(slide)
    sites: Dict[str, List[Optional[str]]] = {}
    cams = [cam_at(t) for t in times]
    for sy in p["symbols"]:
        if pri.get(str(sy.get("id"))) == "minor":
            continue
        sites[str(sy["id"])] = [_in_shot(*M.to_viewport(sy["u"], sy["v"], c, vp), width, height, boxes) for c in cams]
    units: List[Tuple[str, float, str]] = []
    bp = p.get("battle")
    if bp is not None and bp["order"]:
        from . import battle as B
        from . import units as UN
        items = {it["id"]: it for it in UN.plan(slide, fr.width / fr.height)}
        shown = _reveal_end(slide)   # units appear with the map reveal
        for uid in bp["order"]:
            it, tr = items.get(uid), bp["units"][uid]
            box = B.token_box(it, tr["versions"], bool(tr["states"])) if it is not None else None
            if box is None:
                continue
            ts = sorted(set(t for t in times + [float(mv["t1"]) for mv in tr["moves"]] if t >= shown - 1e-9))
            for t in ts:
                st = B.unit_at(tr, t, bp["aspect"])
                x, y = M.to_viewport(st["u"], st["v"], cam_at(t), vp)
                r = (x + box[0], y + box[1], box[2], box[3])
                if not (r[0] < width and r[1] < height and r[0] + r[2] > 0 and r[1] + r[3] > 0):
                    continue   # off screen: the camera frames another part of the field (its choice, not a flaw)
                why = None
                for name, b in boxes:
                    if L._hit(r, b):
                        why = f"is under the {name}"
                        break
                if why is None and (r[0] < 0 or r[1] < 0 or r[0] + r[2] > width or r[1] + r[3] > height):
                    why = "is cut by the frame edge"
                if why:
                    units.append((uid, t, why))
                    break
    return {"sites": sites, "units": units, "times": times}


def framing_issues(slide: Mapping[str, Any], fmt: str, ref: Optional[str] = None) -> List[Tuple[str, str]]:
    """WARN at format fmt for (a) a unit token on screen that sits under a fixed box (legend, sides key, phase card,
    cartouche, date chip) or is cut by the frame edge where the camera rests or a move of the unit ends (after the map
    reveal; a token wholly off screen is the camera's framing, not a flaw); (b) when ``ref`` (the reference format,
    normally 16:9) is another format: a key site that is in shot at some camera rest at ``ref`` but at none at fmt —
    the 9:16 frame crops out what the 16:9 frame shows (fit the beat with camera_formats + inset: boxes)."""
    try:
        st = framing_state(slide, fmt)
    except Exception:  # noqa: BLE001 — malformed data is reported by the scene checks
        return []
    if st is None:
        return []
    out: List[Tuple[str, str]] = []
    if st["units"]:
        out.append(("WARN", f"{fmt}: {len(st['units'])} unit token(s) hidden where the camera rests: "
                            + ", ".join(f"'{uid}' {why} at {t:g} s" for uid, t, why in st["units"])
                            + " — frame the units clear of the fixed boxes (camera fit / focus with inset: boxes, "
                              "legend.position)"))
    if ref and ref != fmt:
        try:
            rs = framing_state(slide, ref)
        except Exception:  # noqa: BLE001
            rs = None
        if rs is not None:
            lost = []
            for sid, whys in rs["sites"].items():
                if any(w is None for w in whys) and sid in st["sites"] and all(w is not None for w in st["sites"][sid]):
                    lost.append((sid, st["sites"][sid][-1]))
            if lost:
                out.append(("WARN", f"{fmt}: {len(lost)} key site(s) shown at {ref} are never in shot at {fmt} where the "
                                    "camera rests: " + ", ".join(f"{s} ({w})" for s, w in lost)
                                    + " — give camera_formats." + fmt + " a view that fits them (fit + inset: boxes; "
                                    "min_zoom: contain for a wide frame)"))
    return out
