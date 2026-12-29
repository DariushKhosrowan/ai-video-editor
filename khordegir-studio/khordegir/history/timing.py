"""When a history_map slide's last animation ends — the Stage timeline's length, computed in Python (Phase 2.4).

``Stage.load`` makes a clip last ``max(duration, timeline end + theme clip.hold)`` (stage/core.js). A beat that ends
later than ``duration - hold`` (a territory highlight, a battle phase, a camera keyframe, a late `place`) therefore
stretches the rendered clip past the slide's declared duration — the first renders of history-territories and
history-battle-phases did. ``timeline_end`` mirrors what ``templates/history_map/template.js`` puts on ``Stage.tl``
(title cartouche, reveal, symbol / unit / label entrances, camera, routes, territory changes, network, battle) from the
same plans (``map_plan.plan``), so lint can warn before a render; ``tests/test_history_export.py`` checks it equals
``Stage.tl.duration()`` on every history_map example.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple

DEFAULT_HOLD_S = 2.4          # mazda-living-atlas clip.hold (themes/*.js `clip: {…, hold: …}`)
CART_IN = (0.2, 0.6)          # title cartouche fade: at, duration (template.js)
PLACE_DUR, LABEL_DELAY = 0.6, 0.35   # an explicit `place` event's default duration; labels start 0.35 × dur later
AUTO_DUR, AUTO_STAGGER = 0.5, 0.03  # untimed symbols / units / labels: 0.5 s each, 0.03 s apart after the reveal
KEY_DUR = 0.6                 # legend / sides key fade after the reveal
REVEAL_DUR = 0.8


def _parse(v: Any) -> Any:
    if isinstance(v, str):
        import json
        try:
            return json.loads(v)
        except ValueError:
            return None
    return v


def _num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def theme_hold(theme: Any) -> float:
    """``clip.hold`` of a registered theme (seconds); DEFAULT_HOLD_S when the theme file or the key is missing."""
    try:
        from .themes import registered_themes
        from ..index import STUDIO_PKG_DIR
        info = registered_themes().get(str(theme or ""))
        if info is None:
            return DEFAULT_HOLD_S
        js = (Path(STUDIO_PKG_DIR) / "themes" / info.file).read_text(encoding="utf-8")
    except Exception:  # noqa: BLE001 — lint never fails on a theme lookup
        return DEFAULT_HOLD_S
    m = re.search(r"clip:\s*\{[^}]*hold:\s*([0-9.]+)", js)
    return float(m.group(1)) if m else DEFAULT_HOLD_S


def _ev_at(e: Mapping[str, Any]) -> float:
    if _num(e.get("at_s")):
        return float(e["at_s"])
    if _num(e.get("fallback_s")):
        return float(e["fallback_s"])
    return 0.0


def timeline_end(slide: Mapping[str, Any], width: float = 1920, height: float = 1080) -> Tuple[float, str]:
    """(end of the slide's last animation in seconds, what ends there) for a history_map slide."""
    ends: List[Tuple[float, str]] = [(0.0, "nothing")]
    add = lambda t, what: ends.append((float(t), what))  # noqa: E731
    if slide.get("title") or slide.get("period_label"):
        add(CART_IN[0] + CART_IN[1], "the title cartouche")
    evs = [e for e in (_parse(slide.get("events")) or []) if isinstance(e, Mapping)]
    reveal = next((e for e in evs if e.get("action") == "reveal"), None)
    r_at = _ev_at(reveal) if reveal else 0.0
    r_dur = (float(reveal["duration_s"]) if reveal and _num(reveal.get("duration_s")) and reveal["duration_s"] else REVEAL_DUR)
    add(r_at + r_dur, "the map reveal")
    places = {}
    for e in evs:
        if e.get("action") == "place" and isinstance(e.get("target"), str) and e["target"] not in places:
            d = float(e["duration_s"]) if _num(e.get("duration_s")) and e["duration_s"] else PLACE_DUR
            places[e["target"]] = (_ev_at(e), d)
    if slide.get("map") in (None, ""):  # image mode: pins (dot, then label 0.35 × dur later) and the camera move
        pl = [p for p in (_parse(slide.get("places")) or []) if isinstance(p, Mapping)]
        for i, p in enumerate(pl):
            at, d = places.get(p.get("id"), (r_at + r_dur + 0.15 * i, PLACE_DUR))
            add(at + d * LABEL_DELAY + d, f"place '{p.get('id')}'")
        cam = _parse(slide.get("camera")) or {}
        if isinstance(cam, Mapping) and _num(cam.get("duration_s")) and cam["duration_s"] > 0:
            add(float(cam.get("at_s") or 0) + float(cam["duration_s"]), "the camera move")
        return max(ends, key=lambda x: x[0])
    from . import map_plan as MP
    from . import network as NW
    from . import territories as T
    from . import units as UN
    from . import choreo as CH
    p = MP.plan(slide, width, height)
    if p is None:
        return max(ends, key=lambda x: x[0])
    pass_at: Dict[str, float] = {}
    for r in p["routes"] or []:
        add(r["win"]["t0"] + r["win"]["dur"], f"route '{r['id']}'")
        for wp in r["waypoints"]:
            if wp["id"] not in pass_at or wp["t"] < pass_at[wp["id"]]:
                pass_at[wp["id"]] = wp["t"]
        if r["label"] and r["id"] not in pass_at:
            pass_at[r["id"]] = r["label"]["t"]
    net = p["network"]
    if net is not None:
        end = max([net["end"]] + [h["t1"] + NW.HIGHLIGHT_FADE_S for h in net["highlights"]] +
                  [h["t"] + NW.HUB_FADE_S for h in net["hubs"]])
        if end > 0:
            add(end, "the network")
        for h in net["hubs"]:
            if h["site"] not in pass_at:
                pass_at[h["site"]] = h["t"]
        for ln in net["links"]:
            if ln["label"] and ln["id"] not in pass_at:
                pass_at[ln["id"]] = ln["label"]["t"]
    terr = p["territories"]
    if terr:
        end = 0.0
        for tr in terr["transitions"]:
            e = tr["t0"] + tr["d"] + (tr["hold"] + T.HIGHLIGHT_FADE_S if tr["highlight"] else 0.0)
            end = e if e > end else end
        for st in terr["states"]:
            for w in (st["appear"], st["vanish"]):
                if w and w["t0"] + w["d"] > end:
                    end = w["t0"] + w["d"]
        if end > 0:
            add(end, "a territory change")
    k = [0]

    def timing(iid: str) -> Tuple[float, float]:
        if iid in places:
            return places[iid]
        if iid in pass_at:
            return pass_at[iid], AUTO_DUR
        at = r_at + r_dur + AUTO_STAGGER * k[0]
        k[0] += 1
        return at, AUTO_DUR

    visible = [x["id"] for x in p["stack"] if x["visible"]]
    timed: Dict[str, Tuple[float, float]] = {}
    for sy in p["symbols"]:
        if (sy["kind"] == "mountain" and "terrain" not in visible) or (sy["kind"] != "mountain" and "symbols" not in visible):
            continue
        timed[sy["id"]] = timing(sy["id"])
        add(timed[sy["id"]][0] + timed[sy["id"]][1], f"symbol '{sy['id']}'")
    units = _parse(slide.get("units"))
    if isinstance(units, list) and units:
        fr = p["frame"]
        for it in UN.plan(slide, fr["size"][0] / fr["size"][1]):
            timed[str(it["id"])] = timing(str(it["id"]))
            add(timed[str(it["id"])][0] + timed[str(it["id"])][1], f"unit '{it['id']}'")
        sides = [x for x in (_parse(slide.get("sides")) or []) if isinstance(x, Mapping)]
        if sides:
            add(r_at + r_dur + KEY_DUR, "the sides key")
    tlabels = {x["id"] for x in terr["polities"]} if terr else set()  # polity labels fade with their states, not on Stage.tl
    if "labels" in visible:
        for pl in p["labels"]:
            if not pl["placed"] or pl["id"] in tlabels:
                continue
            at, d = timed[pl["id"]] if pl["id"] in timed else timing(pl["id"])
            add(at + d * LABEL_DELAY + d, f"label '{pl['id']}'")
    if p["legend"]["box"] and "legend" in visible:
        add(r_at + r_dur + KEY_DUR, "the legend")
    if p["track"]:
        add(CH.track_end(p["track"]), "the camera choreography")
    else:
        cam = MP.active_camera(slide, width, height) or {}
        if isinstance(cam, Mapping) and _num(cam.get("duration_s")) and cam["duration_s"] > 0:
            add(float(cam.get("at_s") or 0) + float(cam["duration_s"]), "the camera move")
    bp = p["battle"]
    if bp is not None and bp["end"] > 0 and _battle_motion(bp):
        add(bp["end"], "the battle (moves, states, engagements, phases)")
    return max(ends, key=lambda x: x[0])


def _battle_motion(bp: Mapping[str, Any]) -> bool:
    """template.js battleMotion: the battle timeline is on Stage.tl only when something in it changes over time."""
    return bool(bp["engagements"] or bp["phases"] or
                any(bp["units"][u]["moves"] or bp["units"][u]["states"] or len(bp["units"][u]["versions"]) > 1
                    for u in bp["order"]) or any(len(v) > 1 for v in bp["sides"].values()))


def timing_issues(slide: Mapping[str, Any], duration: Optional[float], hold: float,
                  width: float = 1920, height: float = 1080) -> List[Tuple[str, str]]:
    """WARN when the last animation + the theme's hold runs past the declared duration (the clip would be longer)."""
    if duration is None:
        return []
    try:
        end, what = timeline_end(slide, width, height)
    except Exception:  # noqa: BLE001 — malformed data is reported by the scene checks
        return []
    if end + hold > duration + 1e-9:
        return [("WARN", f"the last animation ({what}) ends at {end:g} s; with the theme's hold of {hold:g} s the clip "
                         f"runs {end + hold:g} s, longer than duration {duration:g} s — end the beat by "
                         f"{duration - hold:g} s or set duration: {end + hold:g}")]
    return []
