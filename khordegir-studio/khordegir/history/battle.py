"""Battle movements and phases (Phase 3.2): unit moves, formation / facing changes, unit states, strength changes,
engagements and named battle phases — data model, deterministic plan and validation.

Twin: ``stage/history-units.js`` ``Stage.history.units.battle`` (same operations in the same order; node parity in
``tests/test_history_battle.py``). Everything is a pure function of the slide data and the seek time ``t``.

Scene data (SCENE-DATA-CONTRACT §11.14; fields dated HSD 1.7 in ``contract.FIELD_SINCE`` / ``ACTION_SINCE``)
---------------------------------------------------------------------------------------------------------
* ``phases: [{id, label, at_s, duration_s, certainty, caption?, source_refs?}]`` — named battle phases with time
  windows in slide seconds. A phase **is a claim** (this happened, in this order): ``high|medium`` need sources. The
  phase indicator (top right) shows ``PHASE 2 / 5`` (+ ``ACCOUNT UNCERTAIN`` / ``ACCOUNTS DIFFER`` /
  ``SEQUENCE UNKNOWN`` for low / disputed / unknown), the label and the caption. Phases must not overlap.
* events (animation cues, ``events:``) with four new actions:

  - ``move_unit`` ``{target: <unit>, at_s, duration_s, ease?, to?: [x, y] | path?: [[x, y], …], formation?,
    facing?}`` — the unit travels from where it is along ``path`` (or straight to ``to``) by arc length (the Phase
    2.2 route math, ``routes.measure`` / ``routes.point_at``, measured on the map's aspect), under the ease; its
    facing turns the short way round; a new formation morphs block by block (same block count) or cross-fades.
    A move without ``to`` / ``path`` changes formation / facing in place.
  - ``unit_state`` ``{target: <unit>, state: routed|withdrawing|destroyed|active, certainty, source_refs?, note?}``
    — a claim; shown as a tag above the token (``routed``, ``routed?`` for low / unknown, ``routed (disputed)``)
    and a lighter formation; ``active`` clears it. ``duration_s`` is the fade.
  - ``unit_strength`` ``{target: <unit | side>, strength?: {…}, casualties?: {…}}`` — a new troop figure and / or
    losses, each its own claim with the Phase 3.1 strength model (certainty, value | range, label, basis,
    source_refs; never shown as exact when uncertain). ``duration_s`` is the cross-fade.
  - ``engage`` ``{target: <unit>, against: <unit>, certainty, source_refs?, label?, note?}`` — an attack arrow from
    the target to the unit it engages (drawn over ``min(0.8 s, 40 %)`` of the event) and a contact marker at its
    tip, both following the moving units, visible for ``duration_s`` then fading out; uncertain → dashed.

Positions are normalised map_viewbox; sizes and facings follow ``formations.py``. ``plan`` resolves every unit's
timeline once; ``unit_at`` / ``engage_at`` / ``phase_at`` read it at a time.
"""
from __future__ import annotations

import json
import math
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from . import contract as C
from . import formations as F
from . import routes as R
from . import stage_math as M

MOVE, STATE, STRENGTH, ENGAGE = "move_unit", "unit_state", "unit_strength", "engage"
BATTLE_ACTIONS = (MOVE, STATE, STRENGTH, ENGAGE)
UNIT_STATES = ("active", "routed", "withdrawing", "destroyed")
# formation fill factor per state (× the 3.1 block opacity); the token symbol keeps its own opacity except destroyed
STATE_FILL = {"active": 1.0, "routed": 0.45, "withdrawing": 0.8, "destroyed": 0.2}
STATE_SYMBOL = {"active": 1.0, "routed": 1.0, "withdrawing": 1.0, "destroyed": 0.45}
UNCERTAIN = ("low", "disputed", "unknown")
PHASE_TAGS = {"low": "account uncertain", "disputed": "accounts differ", "unknown": "sequence unknown"}
EVENT_KEYS = {  # keys an event of each battle action may carry beyond the generic ones (id, action, timing, ease)
    MOVE: ("target", "to", "path", "formation", "facing"),
    STATE: ("target", "state", "certainty", "source_refs", "note"),
    STRENGTH: ("target", "strength", "casualties", "note"),
    ENGAGE: ("target", "against", "certainty", "source_refs", "label", "note"),
}
BATTLE_EVENT_FIELDS = ("to", "path", "formation", "facing", "state", "strength", "casualties", "certainty",
                       "source_refs", "note", "label", "against")
# keys a battle event shares with another phase's events (2.3 + 3.2 merge): there they are that action's own key
SHARED_EVENT_FIELDS = {"transition_territory": ("to",),  # Phase 2.3: a territory transition's own `to`
                       "highlight_path": ("path",)}       # Phase 4.2: highlight_path's own `path` (hub ids)
GENERIC_EVENT_KEYS = ("id", "action", "duration_s", "cue", "fallback_s", "at_s", "at", "ease")
PHASE_FIELDS = ("id", "label", "at_s", "duration_s", "certainty", "caption", "source_refs")
MAX_PATH_POINTS = 32
MAX_PHASES = 12
ENGAGE_DRAW_S = 0.8          # the arrow is drawn over min(this, ENGAGE_DRAW_FRAC × duration)
ENGAGE_DRAW_FRAC = 0.4
ENGAGE_FADE_S = 0.5          # arrow + marker fade out after the event
ENGAGE_EASE = "soft_out"
# Phase 2.4: engagement label slots (map_plan.engage_label_offsets ↔ history-carto.js C.engageOffsets): offsets along the
# arrow's normal (px) × horizontal shifts (× label width), sampled moments, the label's font size / padding and the arrow's
# end insets (template.js ENG_START_PX / ENG_END_PX)
ENGAGE_LABEL = {"offsets": [22.0, -22.0, 44.0, -44.0, 66.0, -66.0], "shifts": [0.0, 0.5, -0.5], "samples": 8,
                "size": 19.0, "pad": 4.0, "start_px": 40.0, "end_px": 42.0}
PHASE_FADE_S = 0.4
MOVE_LINT_SAMPLES = 8        # overlap lint: samples inside every move (plus every event boundary)
# phase indicator box (viewport px; template.js reads these through HISTORY_CONTRACT.units.battle)
PHASE_BOX = {"right": 64.0, "top": 56.0, "pad_x": 24.0, "pad_y": 16.0, "kicker": 17.0, "kicker_ls": 0.1,
             "title": 30.0, "caption": 20.0, "gap": 6.0, "max_caption_px": 620.0}
# unit token box (viewport px, relative to the unit's anchor) used as an obstacle for map labels
TOKEN = {"symbol_px": 46.0, "label": 22.0, "label_weight": 600, "strength": 18.0, "line": 1.2, "gap": 8.0, "pad": 4.0,
         "tag": 16.0, "tag_gap": 6.0}

Issue3 = Tuple[str, str, str]


def _num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def _parse(v: Any) -> Any:
    if isinstance(v, str):
        try:
            return json.loads(v)
        except ValueError:
            return None
    return v


def _pt(p: Any) -> bool:
    return isinstance(p, list) and len(p) == 2 and all(C.is_unit(x) for x in p)


def event_start(ev: Mapping[str, Any]) -> float:
    if _num(ev.get("at_s")):
        return float(ev["at_s"])
    if _num(ev.get("fallback_s")):
        return float(ev["fallback_s"])
    return 0.0


def event_dur(ev: Mapping[str, Any]) -> float:
    d = ev.get("duration_s")
    return float(d) if _num(d) and float(d) > 0 else 0.0


def battle_events(events: Any) -> List[Tuple[int, Mapping[str, Any]]]:
    """(data index, event) of every battle event, sorted by (start, data index)."""
    out = [(i, e) for i, e in enumerate(events if isinstance(events, list) else [])
           if isinstance(e, Mapping) and e.get("action") in BATTLE_ACTIONS]
    out.sort(key=lambda r: (event_start(r[1]), r[0]))
    return out


def turn(f0: float, f1: float) -> float:
    """Signed shortest turn from facing f0 to f1, in (-180, 180]."""
    d = (f1 - f0 + 540.0) % 360.0 - 180.0
    return 180.0 if d == -180.0 else d + 0.0


def same_formation(a: Mapping[str, Any], b: Mapping[str, Any]) -> bool:
    return all(a[k] == b[k] for k in ("type",) + tuple(F.FORMATIONS[F.DEFAULT_FORMATION]))


def state_tag(state: str, certainty: Any) -> Optional[str]:
    """The tag over a unit's token: honest about the claim's certainty. Twin: stateTag."""
    if state == "active":
        return None
    if certainty in ("low", "unknown"):
        return state + "?"
    if certainty == "disputed":
        return state + " (disputed)"
    return state


def phase_kicker(index: int, count: int, certainty: Any) -> str:
    txt = f"Phase {index + 1} / {count}"
    if certainty in PHASE_TAGS:
        txt += " · " + PHASE_TAGS[certainty]
    return txt.upper()


# ------------------------------------------------------------------------------------------------ plan
def _strength_text(st: Any) -> Optional[str]:
    from .units import strength_label
    return strength_label(st) if isinstance(st, Mapping) else None


def plan(scene: Mapping[str, Any], aspect: float) -> Dict[str, Any]:
    """The battle timeline of a scene: {units: {id: track}, sides: {id: versions}, engagements, phases, end}.
    A unit track = {rest0, moves, states, versions, max_blocks}; invalid data is skipped (lint reports it)."""
    from .units import side_colors
    units = _parse(scene.get("units")) or []
    sides = _parse(scene.get("sides")) or []
    events = _parse(scene.get("events")) or []
    colors = side_colors(sides)
    tracks: Dict[str, Dict[str, Any]] = {}
    order: List[str] = []
    for u in units if isinstance(units, list) else []:
        if not (isinstance(u, Mapping) and isinstance(u.get("id"), str) and u.get("side") in colors and _pt(u.get("anchor"))):
            continue
        try:
            form = F.parse(u.get("formation"))
            facing = F.parse_facing(u.get("facing"))
        except F.FormationError:
            continue
        rest = {"u": float(u["anchor"][0]), "v": float(u["anchor"][1]), "formation": u.get("formation"),
                "spec": form, "facing": facing}
        st = u.get("strength") if isinstance(u.get("strength"), Mapping) else None
        tracks[u["id"]] = {"id": u["id"], "side": u["side"], "rest0": rest, "moves": [], "states": [],
                           "versions": [{"t0": 0.0, "dur": 0.0, "strength": _strength_text(st), "casualties": None}],
                           "max_blocks": len(F.layout(u.get("formation"), facing))}
        order.append(u["id"])
    side_versions: Dict[str, List[Dict[str, Any]]] = {}
    for sd in sides if isinstance(sides, list) else []:
        if isinstance(sd, Mapping) and isinstance(sd.get("id"), str):
            st = sd.get("strength") if isinstance(sd.get("strength"), Mapping) else None
            side_versions[sd["id"]] = [{"t0": 0.0, "dur": 0.0, "strength": _strength_text(st), "casualties": None}]
    engagements: List[Dict[str, Any]] = []
    cur = {uid: tracks[uid]["rest0"] for uid in order}
    for idx, ev in battle_events(events):
        act = ev.get("action")
        t0 = event_start(ev)
        dur = event_dur(ev)
        tg = ev.get("target")
        if act == MOVE and isinstance(tg, str) and tg in tracks:
            a = cur[tg]
            pts = []
            if _pt(ev.get("to")):
                pts = [ev["to"]]
            elif isinstance(ev.get("path"), list) and ev["path"] and all(_pt(p) for p in ev["path"]):
                pts = list(ev["path"])
            try:
                form1 = F.parse(ev["formation"]) if ev.get("formation") is not None else a["spec"]
                face1 = F.parse_facing(ev["facing"]) if ev.get("facing") is not None else a["facing"]
            except F.FormationError:
                continue
            b = {"u": float(pts[-1][0]) if pts else a["u"], "v": float(pts[-1][1]) if pts else a["v"],
                 "formation": ev["formation"] if ev.get("formation") is not None else a["formation"],
                 "spec": form1, "facing": face1}
            line = [[a["u"] * aspect, a["v"]]] + [[float(p[0]) * aspect, float(p[1])] for p in pts]
            geo = R.measure([line])
            ease = ev.get("ease") if ev.get("ease") in M.EASES else M.DEFAULT_EASE
            same = same_formation(a["spec"], form1)
            l0 = F._local(a["spec"])
            l1 = F._local(form1)
            mode = "keep" if same else ("morph" if len(l0) == len(l1) else "fade")
            tracks[tg]["moves"].append({"event": str(ev.get("id")), "t0": t0, "t1": t0 + dur, "ease": ease, "geo": geo,
                                        "from": a, "to": b, "turn": turn(a["facing"], face1), "mode": mode,
                                        "l0": l0, "l1": l1})
            n = len(l0) + len(l1) if mode == "fade" else len(l1)
            if n > tracks[tg]["max_blocks"]:
                tracks[tg]["max_blocks"] = n
            cur[tg] = b
        elif act == STATE and isinstance(tg, str) and tg in tracks and ev.get("state") in UNIT_STATES:
            tracks[tg]["states"].append({"event": str(ev.get("id")), "t0": t0, "dur": dur, "state": ev["state"],
                                         "certainty": ev.get("certainty"),
                                         "tag": state_tag(ev["state"], ev.get("certainty"))})
        elif act == STRENGTH and isinstance(tg, str) and (tg in tracks or tg in side_versions):
            vs = tracks[tg]["versions"] if tg in tracks else side_versions[tg]
            last = vs[-1]
            st = _strength_text(ev.get("strength")) if isinstance(ev.get("strength"), Mapping) else last["strength"]
            cs = _strength_text(ev.get("casualties")) if isinstance(ev.get("casualties"), Mapping) else last["casualties"]
            vs.append({"t0": t0, "dur": dur, "strength": st, "casualties": cs, "event": str(ev.get("id"))})
        elif act == ENGAGE and isinstance(tg, str) and tg in tracks and isinstance(ev.get("against"), str) \
                and ev["against"] in tracks and ev["against"] != tg:
            draw = ENGAGE_DRAW_S if ENGAGE_DRAW_S < ENGAGE_DRAW_FRAC * dur else ENGAGE_DRAW_FRAC * dur
            engagements.append({"id": str(ev.get("id")), "a": tg, "b": ev["against"], "t0": t0, "t1": t0 + dur,
                                "draw": draw, "certainty": ev.get("certainty"),
                                "uncertain": ev.get("certainty") in UNCERTAIN,
                                "label": ev.get("label") if isinstance(ev.get("label"), str) and ev["label"].strip() else None})
    phases = phase_plan(scene)
    end = 0.0
    for uid in order:
        for m in tracks[uid]["moves"]:
            end = m["t1"] if m["t1"] > end else end
        for s in tracks[uid]["states"]:
            end = s["t0"] + s["dur"] if s["t0"] + s["dur"] > end else end
    for e in engagements:
        end = e["t1"] + ENGAGE_FADE_S if e["t1"] + ENGAGE_FADE_S > end else end
    for p in phases:
        end = p["t1"] if p["t1"] > end else end
    return {"aspect": aspect, "order": order, "units": tracks, "sides": side_versions, "engagements": engagements,
            "phases": phases, "end": end}


def phase_plan(scene: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """Valid phases sorted by (at_s, data index): {id, label, caption, t0, t1, index, count, certainty, kicker}."""
    raw = _parse(scene.get("phases")) or []
    items = []
    for i, p in enumerate(raw if isinstance(raw, list) else []):
        if not (isinstance(p, Mapping) and isinstance(p.get("id"), str) and isinstance(p.get("label"), str)
                and _num(p.get("at_s")) and _num(p.get("duration_s")) and float(p["duration_s"]) > 0):
            continue
        items.append((float(p["at_s"]), i, p))
    items.sort(key=lambda r: (r[0], r[1]))
    out = []
    n = len(items)
    for k, (t0, _, p) in enumerate(items):
        out.append({"id": p["id"], "label": p["label"].strip(),
                    "caption": p["caption"].strip() if isinstance(p.get("caption"), str) and p["caption"].strip() else None,
                    "t0": t0, "t1": t0 + float(p["duration_s"]), "index": k, "count": n,
                    "certainty": p.get("certainty"), "kicker": phase_kicker(k, n, p.get("certainty"))})
    return out


# ------------------------------------------------------------------------------------------------ reading at t
def _rotate(local: Sequence[Sequence[float]], facing: float, U: float, V: float, aspect: float, o: float) -> List[Dict[str, float]]:
    c, s = F.cos_sin(facing)
    out = []
    for x, y, w, h, a in local:
        out.append({"u": U + ((x * c - y * s) + 0.0), "v": V + ((x * s + y * c) + 0.0) * aspect, "w": w, "h": h,
                    "a": (facing + a) % 360.0 + 0.0, "o": o})
    return out


def _rest_blocks(st: Mapping[str, Any], aspect: float) -> List[Dict[str, float]]:
    """Blocks of a resting unit: exactly units.unit_blocks (the Phase 3.1 drawing)."""
    out = []
    for b in F.layout(st["formation"], st["facing"]):
        out.append({"u": st["u"] + b["x"], "v": st["v"] + b["y"] * aspect, "w": b["w"], "h": b["h"], "a": b["a"], "o": 1.0})
    return out


def _lerp_local(l0: Sequence[Sequence[float]], l1: Sequence[Sequence[float]], e: float) -> List[List[float]]:
    out = []
    for p, q in zip(l0, l1):
        out.append([p[0] + (q[0] - p[0]) * e, p[1] + (q[1] - p[1]) * e, p[2] + (q[2] - p[2]) * e,
                    p[3] + (q[3] - p[3]) * e, p[4] + turn(p[4], q[4]) * e])
    return out


def unit_at(track: Mapping[str, Any], t: float, aspect: float) -> Dict[str, Any]:
    """{u, v, facing, moving, blocks: [{u, v, w, h, a, o}], state, fill, symbol, tags: [opacity per state event],
    versions: [opacity per strength version]} at time t."""
    rest = track["rest0"]
    active = None
    for m in track["moves"]:
        if t >= m["t1"]:
            rest = m["to"]
        elif t > m["t0"]:
            active = m
            break
        else:
            break
    if active is None:
        u, v, facing = rest["u"], rest["v"], rest["facing"]
        blocks = _rest_blocks(rest, aspect)
    else:
        m = active
        e = M.ease(m["ease"], (t - m["t0"]) / (m["t1"] - m["t0"]))
        a = m["from"]
        geo = m["geo"]
        if geo["total"] > 0:
            q = R.point_at(geo, e * geo["total"])
            u, v = q[0] / aspect, q[1]
        else:
            u, v = a["u"], a["v"]
        facing = (a["facing"] + m["turn"] * e) % 360.0 + 0.0
        if m["mode"] == "keep":
            blocks = _rotate(m["l0"], facing, u, v, aspect, 1.0)
        elif m["mode"] == "morph":
            blocks = _rotate(_lerp_local(m["l0"], m["l1"], e), facing, u, v, aspect, 1.0)
        else:
            blocks = _rotate(m["l0"], facing, u, v, aspect, 1.0 - e) + _rotate(m["l1"], facing, u, v, aspect, e)
    # state (latest state event started at or before t; fades over its duration)
    cur = -1
    for k, s in enumerate(track["states"]):
        if s["t0"] <= t:
            cur = k
    tags = [0.0] * len(track["states"])
    state, fill, sym = "active", 1.0, 1.0
    if cur >= 0:
        s = track["states"][cur]
        k = 1.0 if s["dur"] <= 0 else min(1.0, (t - s["t0"]) / s["dur"])
        prev = track["states"][cur - 1]["state"] if cur > 0 else "active"
        state = s["state"]
        fill = STATE_FILL[prev] + (STATE_FILL[state] - STATE_FILL[prev]) * k
        sym = STATE_SYMBOL[prev] + (STATE_SYMBOL[state] - STATE_SYMBOL[prev]) * k
        tags[cur] = k
        if cur > 0:
            tags[cur - 1] = 1.0 - k
    return {"u": u, "v": v, "facing": facing, "moving": active is not None, "blocks": blocks, "state": state,
            "fill": fill, "symbol": sym, "tags": tags, "versions": version_weights(track["versions"], t)}


def version_weights(vs: Sequence[Mapping[str, Any]], t: float) -> List[float]:
    """Opacity of each strength version at t (the current one fades in over its duration, the previous one out)."""
    cur = 0
    for k, v in enumerate(vs):
        if v["t0"] <= t and k > 0:
            cur = k
    out = [0.0] * len(vs)
    v = vs[cur]
    k = 1.0 if cur == 0 or v["dur"] <= 0 else min(1.0, (t - v["t0"]) / v["dur"])
    out[cur] = k
    if cur > 0:
        out[cur - 1] = 1.0 - k
    return out


def engage_at(eng: Mapping[str, Any], t: float) -> Dict[str, float]:
    """{p: arrow progress 0..1, o: opacity} of an engagement at t (geometry follows the units: unit_at)."""
    if t < eng["t0"]:
        return {"p": 0.0, "o": 0.0}
    p = 1.0 if eng["draw"] <= 0 else M.ease(ENGAGE_EASE, (t - eng["t0"]) / eng["draw"])
    o = 1.0 if t <= eng["t1"] else max(0.0, 1.0 - (t - eng["t1"]) / ENGAGE_FADE_S)
    return {"p": p, "o": o}


def phase_at(phases: Sequence[Mapping[str, Any]], t: float) -> List[float]:
    """Opacity of each phase card at t: fades in over PHASE_FADE_S from its start, out over PHASE_FADE_S to its end."""
    out = []
    for p in phases:
        if t < p["t0"] or t > p["t1"]:
            out.append(0.0)
            continue
        f = PHASE_FADE_S if PHASE_FADE_S < (p["t1"] - p["t0"]) / 2 else (p["t1"] - p["t0"]) / 2
        a = (t - p["t0"]) / f if f > 0 else 1.0
        b = (p["t1"] - t) / f if f > 0 else 1.0
        o = a if a < b else b
        out.append(1.0 if o > 1.0 else o)
    return out


def positions_at(bp: Mapping[str, Any], t: float) -> Dict[str, List[Tuple[float, float]]]:
    """unit id → its block corners (normalised) at t: what a camera `focus` / `fit` on a unit frames (choreo hook)."""
    from .units import block_corners_uv
    out: Dict[str, List[Tuple[float, float]]] = {}
    for uid in bp["order"]:
        st = unit_at(bp["units"][uid], t, bp["aspect"])
        pts: List[Tuple[float, float]] = []
        for b in st["blocks"]:
            pts.extend(block_corners_uv(b, bp["aspect"]))
        out[uid] = pts
    return out


def phase_windows(scene: Mapping[str, Any]) -> Dict[str, Tuple[float, float]]:
    """phase id → (start, end): camera keyframes may start "on" a phase (choreo hook)."""
    return {p["id"]: (p["t0"], p["t1"]) for p in phase_plan(scene)}


# ------------------------------------------------------------------------------------------------ boxes (viewport px)
def phase_box(phases: Sequence[Mapping[str, Any]], width: float) -> Optional[Tuple[float, float, float, float]]:
    """The phase indicator's fixed box [x, y, w, h] (top right; sized for the widest phase; None without phases)."""
    if not phases:
        return None
    from .labels import text_width
    B = PHASE_BOX
    w = 0.0
    cap = False
    for p in phases:
        for txt, size, weight, ls in ((p["kicker"], B["kicker"], 600, B["kicker_ls"]), (p["label"], B["title"], 600, 0.0),
                                      (p["caption"], B["caption"], 400, 0.0)):
            if txt is None:
                continue
            x = text_width(txt, size, weight, ls)
            if txt is p["caption"]:
                cap = True
                x = x if x < B["max_caption_px"] else B["max_caption_px"]
            w = x if x > w else w
    bw = w + 2 * B["pad_x"]
    bh = 2 * B["pad_y"] + B["kicker"] * 1.3 + B["gap"] + B["title"] * 1.2 + (B["gap"] + B["caption"] * 1.3 if cap else 0.0)
    return (width - B["right"] - bw, B["top"], bw, bh)


_PACKS: Dict[str, Any] = {}


def _viewbox(pack_id: Any) -> Optional[List[float]]:
    if not _PACKS:
        from .units import builtin_packs
        _PACKS.update(builtin_packs())
    p = _PACKS.get(pack_id) if isinstance(pack_id, str) else None
    return p["symbol"]["viewbox"] if p else None


def token_box(item: Mapping[str, Any], versions: Optional[Sequence[Mapping[str, Any]]] = None,
              tags: bool = False) -> Optional[List[float]]:
    """A unit token's box relative to its anchor [dx, dy, w, h] (viewport px): the symbol, the state tag above it
    (when the unit has state events), the label and every strength / losses line it will show below it — the layout
    template.js draws. None when its pack is not a built-in one (lint reports unknown packs)."""
    from .labels import text_width
    vb = _viewbox(item.get("pack"))
    if vb is None:
        return None
    T = TOKEN
    k = T["symbol_px"] / vb[3]
    x0 = vb[0] * k
    x1 = (vb[0] + vb[2]) * k
    y0 = vb[1] * k - (T["tag_gap"] + T["tag"] * T["line"] if tags else 0.0)
    widths: List[float] = []
    h = 0.0
    if item.get("label"):
        h = h + T["label"] * T["line"]
        widths.append(text_width(str(item["label"]), T["label"], 600))
    vs = versions if versions else [{"strength": item.get("strength_label"), "casualties": None}]
    vh = 0.0
    for v in vs:
        x = 0.0
        if v.get("strength"):
            x = x + T["strength"] * T["line"]
            widths.append(text_width(str(v["strength"]), T["strength"], 400))
        if v.get("casualties"):
            x = x + T["strength"] * T["line"]
            widths.append(text_width("losses: " + str(v["casualties"]), T["strength"], 400))
        vh = x if x > vh else vh
    for w in widths:
        x0 = -w / 2 if -w / 2 < x0 else x0
        x1 = w / 2 if w / 2 > x1 else x1
    y1 = (vb[1] + vb[3]) * k + T["gap"] + h + vh
    p = T["pad"]
    return [x0 - p, y0 - p, x1 - x0 + 2 * p, y1 - y0 + 2 * p]


# ------------------------------------------------------------------------------------------------ validation
def _claim_issues(what: str, cid: str, target: Any, ev: Mapping[str, Any], ctx, p: str, out: List[Issue3]) -> None:
    """certainty ↔ sources of a state / engagement claim carried by an event."""
    cert = ev.get("certainty")
    if cert is None:
        out.append(("ERROR", p, f"{what} is a claim: give certainty (high, medium, low, disputed, unknown)"))
    elif cert not in C.CERTAINTY:
        out.append(("ERROR", f"{p}.certainty", f"invalid certainty '{cert}' (expected {', '.join(C.CERTAINTY)})"))
    srcs = ev.get("source_refs")
    known: List[str] = []
    if srcs is not None:
        if not (isinstance(srcs, list) and all(isinstance(x, str) for x in srcs)):
            srcs = []  # reported by the generic event check
        known = [x for x in srcs if x in ctx.sources]  # unresolved ids: reported by the generic event check
    if cert in C.ASSERTIVE_CERTAINTY and not srcs:
        out.append(("ERROR", p, f"{what} '{cid}' asserts certainty '{cert}' without source_refs — cite it or mark it low, "
                                "disputed or unknown"))
    if cert == "high" and known and ctx.source_types and all(ctx.source_types.get(s) in C.EDITORIAL_SOURCE_TYPES for s in known):
        out.append(("WARN", p, f"{what} '{cid}' is 'high' but cites only editorial notes"))
    if cert == "disputed" and 0 < len(set(known)) < C.DISPUTED_MIN_SOURCES:
        out.append(("WARN", p, f"{what} '{cid}' is disputed but cites a single source — cite the sources that disagree"))
    for s in known:
        sup = ctx.source_supports.get(s)
        if sup is not None and cid not in sup and (target is None or str(target) not in sup):
            out.append(("WARN", f"{p}.source_refs", f"source '{s}' lists what it supports and neither '{cid}' nor "
                                                    f"'{target}' is among them"))


def battle_issues(scene: Mapping[str, Any], ctx) -> List[Issue3]:
    """Phase 3.2 checks beyond the table-driven ones in validate.validate_scene (ids, required / unknown fields,
    phase certainty ↔ sources, enums, generic event timing)."""
    from .units import scene_aspect, side_colors, strength_issues
    out: List[Issue3] = []
    units = scene.get("units") if isinstance(scene.get("units"), list) else []
    uids = {u.get("id"): u for u in units if isinstance(u, Mapping) and isinstance(u.get("id"), str)}
    sids = set(side_colors(scene.get("sides")))
    evs = scene.get("events") if isinstance(scene.get("events"), list) else []
    # phases
    phases = scene.get("phases")
    if isinstance(phases, list):
        if len(phases) > MAX_PHASES:
            out.append(("ERROR", "phases", f"{len(phases)} phases — at most {MAX_PHASES} per scene"))
        for i, ph in enumerate(phases):
            if not isinstance(ph, Mapping):
                continue
            p = f"phases[{i}]"
            if "at_s" in ph and not (_num(ph["at_s"]) and float(ph["at_s"]) >= 0):
                out.append(("ERROR", f"{p}.at_s", "at_s must be a number >= 0 (slide seconds)"))
            if "duration_s" in ph and not (_num(ph["duration_s"]) and float(ph["duration_s"]) > 0):
                out.append(("ERROR", f"{p}.duration_s", "duration_s must be a number > 0"))
            if "caption" in ph and not isinstance(ph["caption"], str):
                out.append(("ERROR", f"{p}.caption", "caption must be text"))
        pl = phase_plan(scene)
        for a, b in zip(pl, pl[1:]):
            if b["t0"] < a["t1"] - 1e-9:
                out.append(("ERROR", "phases", f"phase '{b['id']}' ({b['t0']:g} s) starts before '{a['id']}' ends "
                                               f"({a['t1']:g} s): phases must not overlap"))
        from .labels import text_width
        for ph in pl:
            if ph["caption"] and text_width(ph["caption"], PHASE_BOX["caption"], 400) > PHASE_BOX["max_caption_px"]:
                out.append(("WARN", "phases", f"the caption of phase '{ph['id']}' is wider than "
                                              f"{PHASE_BOX['max_caption_px']:g} px and will be cut — shorten it"))
    # events
    moves_by_unit: Dict[str, List[Tuple[float, float, str]]] = {}
    destroyed_at: Dict[str, float] = {}
    for i, ev in enumerate(evs):
        if not isinstance(ev, Mapping):
            continue
        p = f"events[{i}]"
        act = ev.get("action")
        eid = str(ev.get("id"))
        if act not in BATTLE_ACTIONS:
            for k in BATTLE_EVENT_FIELDS:
                if k in SHARED_EVENT_FIELDS.get(act, ()):  # e.g. transition_territory's own `to` (Phase 2.3)
                    continue
                if k in ev:
                    out.append(("ERROR", f"{p}.{k}", f"'{k}' is only used by battle events ({', '.join(BATTLE_ACTIONS)})"))
            continue
        for k in ev:
            if k in BATTLE_EVENT_FIELDS and k not in EVENT_KEYS[act]:
                out.append(("ERROR", f"{p}.{k}", f"'{k}' is not used by {act} (it takes {', '.join(EVENT_KEYS[act])})"))
        tg = ev.get("target")
        if act == STRENGTH:
            if tg is None:
                out.append(("ERROR", p, "unit_strength needs a target (a unit or side id)"))
            elif tg not in uids and tg not in sids:
                out.append(("ERROR", f"{p}.target", f"'{tg}' is not a unit or side of this scene"))
        elif tg is None:
            out.append(("ERROR", p, f"{act} needs a target (a unit id)"))
        elif tg not in uids:
            out.append(("ERROR", f"{p}.target", f"'{tg}' is not a unit of this scene ({act} acts on units)"))
        if not (_num(ev.get("duration_s")) and float(ev["duration_s"]) > 0):
            continue  # reported by the generic event check
        t0 = event_start(ev)
        if act == MOVE:
            has_to, has_path = "to" in ev, "path" in ev
            if has_to and has_path:
                out.append(("ERROR", p, "give either to or path, not both"))
            if has_to and not _pt(ev["to"]):
                out.append(("ERROR", f"{p}.to", f"to must be [x, y] with both in [0, 1] (normalised map_viewbox), got {ev['to']!r}"))
            if has_path:
                pth = ev["path"]
                if not (isinstance(pth, list) and pth):
                    out.append(("ERROR", f"{p}.path", "path must be a non-empty list of [x, y] points"))
                else:
                    if len(pth) > MAX_PATH_POINTS:
                        out.append(("ERROR", f"{p}.path", f"{len(pth)} points — at most {MAX_PATH_POINTS}"))
                    for j, q in enumerate(pth):
                        if not _pt(q):
                            out.append(("ERROR", f"{p}.path[{j}]", f"point must be [x, y] with both in [0, 1], got {q!r}"))
            if ev.get("formation") is not None:
                try:
                    F.parse(ev["formation"])
                except F.FormationError as e:
                    out.append(("ERROR", f"{p}.formation", str(e)))
            if ev.get("facing") is not None:
                try:
                    F.parse_facing(ev["facing"])
                except F.FormationError as e:
                    out.append(("ERROR", f"{p}.facing", str(e)))
            if not (has_to or has_path or ev.get("formation") is not None or ev.get("facing") is not None):
                out.append(("WARN", p, "move_unit with no to, path, formation or facing does nothing"))
            if isinstance(tg, str) and tg in uids:
                moves_by_unit.setdefault(tg, []).append((t0, t0 + float(ev["duration_s"]), eid))
                if tg in destroyed_at and t0 >= destroyed_at[tg]:
                    out.append(("WARN", p, f"unit '{tg}' moves after it was marked destroyed"))
        elif act == STATE:
            if ev.get("state") not in UNIT_STATES:
                out.append(("ERROR", f"{p}.state", f"state must be one of {', '.join(UNIT_STATES)}, got {ev.get('state')!r}"))
            _claim_issues("the unit state", eid, tg, ev, ctx, p, out)
            if ev.get("state") == "destroyed" and isinstance(tg, str):
                destroyed_at.setdefault(tg, t0)
        elif act == STRENGTH:
            if "strength" not in ev and "casualties" not in ev:
                out.append(("ERROR", p, "unit_strength needs strength (a new figure) and / or casualties (losses)"))
            for k in ("strength", "casualties"):
                if k in ev:
                    strength_issues(eid, ev[k], ctx, f"{p}.{k}", out)
        elif act == ENGAGE:
            ag = ev.get("against")
            if ag is None:
                out.append(("ERROR", p, "engage needs against: the unit the target engages"))
            elif ag not in uids:
                out.append(("ERROR", f"{p}.against", f"'{ag}' is not a unit of this scene"))
            elif ag == tg:
                out.append(("ERROR", f"{p}.against", "a unit cannot engage itself"))
            elif tg in uids and uids[tg].get("side") == uids[ag].get("side"):
                out.append(("WARN", f"{p}.against", f"'{tg}' and '{ag}' are on the same side"))
            if "label" in ev and not isinstance(ev["label"], str):
                out.append(("ERROR", f"{p}.label", "label must be text"))
            _claim_issues("the engagement", eid, tg, ev, ctx, p, out)
    for uid, ms in moves_by_unit.items():
        ms.sort()
        for a, b in zip(ms, ms[1:]):
            if b[0] < a[1] - 1e-9:
                out.append(("ERROR", "events", f"moves '{b[2]}' and '{a[2]}' of unit '{uid}' overlap in time "
                                               f"({b[0]:g} s < {a[1]:g} s): a unit makes one move at a time"))
    if any(lv == "ERROR" for lv, _, _ in out) or not moves_by_unit:
        return out
    out.extend(motion_issues(scene, scene_aspect(scene, getattr(ctx, "registry", None))))
    return out


def lint_times(bp: Mapping[str, Any]) -> List[float]:
    """Sample times of the motion lint: every move boundary and MOVE_LINT_SAMPLES points inside each move."""
    ts = set()
    for uid in bp["order"]:
        for m in bp["units"][uid]["moves"]:
            ts.add(m["t0"])
            ts.add(m["t1"])
            for k in range(1, MOVE_LINT_SAMPLES + 1):
                ts.add(m["t0"] + (m["t1"] - m["t0"]) * k / (MOVE_LINT_SAMPLES + 1))
    return sorted(ts)


def motion_issues(scene: Mapping[str, Any], aspect: float) -> List[Issue3]:
    """Overlap and map-edge lint during movement (WARN, once per pair / unit). Pairs in an active engagement and
    destroyed units are exempt (contact is the point there); the Phase 3.1 lint covers the units at rest at t = 0."""
    from .units import block_corners_uv
    out: List[Issue3] = []
    bp = plan(scene, aspect)
    first_move = {uid: (bp["units"][uid]["moves"][0]["t0"] if bp["units"][uid]["moves"] else None) for uid in bp["order"]}
    pairs_warned = set()
    edge_warned = set()
    for t in lint_times(bp):
        states = {uid: unit_at(bp["units"][uid], t, aspect) for uid in bp["order"]}
        polys = {uid: [block_corners_uv(b, aspect) for b in states[uid]["blocks"] if b["o"] > 0] for uid in bp["order"]}
        moved = {uid: first_move[uid] is not None and t > first_move[uid] for uid in bp["order"]}
        for uid in bp["order"]:
            if not moved[uid] or uid in edge_warned:
                continue
            eps = 1e-9
            if any(x < -eps or x > 1 + eps or y < -eps or y > 1 + eps for poly in polys[uid] for x, y in poly):
                edge_warned.add(uid)
                out.append(("WARN", "events", f"unit '{uid}' leaves the map during its movement (at {t:.2f} s)"))
        engaged = set()
        for e in bp["engagements"]:
            if e["t0"] <= t <= e["t1"] + ENGAGE_FADE_S:
                engaged.add((e["a"], e["b"]))
                engaged.add((e["b"], e["a"]))
        for i, a in enumerate(bp["order"]):
            for b in bp["order"][i + 1:]:
                if (a, b) in pairs_warned or not (moved[a] or moved[b]) or (a, b) in engaged:
                    continue
                if states[a]["state"] == "destroyed" or states[b]["state"] == "destroyed":
                    continue
                if any(F.polygons_overlap(x, y) for x in polys[a] for y in polys[b]):
                    pairs_warned.add((a, b))
                    out.append(("WARN", "events", f"units '{a}' and '{b}' overlap at {t:.2f} s while moving — tokens on "
                                                  "top of each other cannot be read; change the path or timing, or "
                                                  "add an engage event if they are meant to be in contact"))
    return out


def timing_issues(scene: Mapping[str, Any], duration: Optional[float]) -> List[Tuple[str, str]]:
    """Per slide: battle events and phases must end inside the slide."""
    out: List[Tuple[str, str]] = []
    if duration is None:
        return out
    for i, ev in battle_events(scene.get("events")):
        end = event_start(ev) + event_dur(ev)  # an engagement's fade-out may be cut by the slide end
        if end > duration + 1e-9:
            out.append(("ERROR", f"{ev.get('action')} '{ev.get('id')}' ends at {end:g} s, after the slide ({duration:g} s)"))
    for ph in phase_plan(scene):
        if ph["t1"] > duration + 1e-9:
            out.append(("ERROR", f"phase '{ph['id']}' ends at {ph['t1']:g} s, after the slide ({duration:g} s)"))
    return out
