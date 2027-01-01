"""Documentary scene transitions (Phase 5.3, HSD 1.14 slide key ``doc_transition``).

A documentary hands over between KINDS of scene: a map ends on a place and the next shot is the document about it; a
timeline pushes forward into a record; a record clears back to the paper and the map draws itself again. Each slide is
its own clip, so without this the cut shows the theme's clip fade (a dip through the dark theme background) and a new,
different paper grain. With

    doc_transition: {in: cut | carry | push | match, out: cut | clear | push, duration_s: 0.8, place: <id>, focus: [x, y]}

on a ``history_map``, ``history_evidence`` or ``history_timeline`` slide:

* every such slide draws a full-frame **document paper** under its content: the atlas paper colour with a paper grain
  seeded from the PROJECT only (``<project>:doc:paper``, the same 70 specks on every slide and at every format size of
  one project), and the template's own paper frame (evidence / timeline) draws the same grain. No clip fade: the clip
  opens on its own first frame (``Stage._noClipFade``);
* ``out: clear`` — over the slide's last ``duration_s`` (reaching 0 on the clip's LAST frame) everything but the
  document paper fades out: the clip ends on bare paper;
* ``out: push`` — the same fade while the content scales up by ``PUSH`` about ``focus`` (frame fractions, default the
  centre): the camera pushes forward into the paper;
* ``in: carry`` — the clip opens on bare paper (content opacity 0) and the content fades in over ``duration_s``;
  after an ``out: clear`` / ``out: push`` the two cut frames are the same picture;
* ``in: push`` — as carry, while the content scales from ``1 - PUSH`` to 1 about ``focus``: the forward push carries
  on across the cut (push into a document);
* ``in: match`` — a match cut after a map that ends on a place: the content opens through an iris centred where the
  previous map slide's place ``place`` is on screen at its last frame (per export size, worked out here from that
  slide's camera and written into the slide as ``_doc_match`` by ``annotate_project``), growing to the whole frame over
  ``duration_s``; a ring marks the place and fades as the iris opens;
* ``in: cut`` / ``out: cut`` — a plain documentary cut (no clip dip, nothing fades at the end).

Opacity, scale and iris radius are pure functions of t (twins: ``stage/history-core.js`` ``H.doc``), set as CSS
opacity / transform / clip-path on one HTML wrapper of the template's content (never SVG group opacity: no
history-dependent raster); the wrapper and the paper are re-inserted every frame. Cross-slide continuity lint:
``sequence_issues``.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

TEMPLATES = ("history_map", "history_evidence", "history_timeline")
IN_MODES = ("cut", "carry", "push", "match")
OUT_MODES = ("cut", "clear", "push")
KEYS = ("in", "out", "duration_s", "place", "focus")
DEFAULT_S = 0.8
MAX_S = 2.4          # at most the theme's hold (the out-fade lives in the hold after the last beat)
PUSH = 0.08          # push: content scale change over duration_s (out: 1 → 1 + PUSH; in: 1 - PUSH → 1)
GRAIN_N = 70         # document paper specks (the same count as the evidence / timeline paper)
RING = {"r": 22.0, "width": 3.0}   # match ring at 1080 px on the short side (scaled by k = short side / 1080)
MATCH_SAFE = 0.04    # a match place must sit at least this fraction of the short side inside the frame
MATCH_CENTRE = 0.30  # WARN when the place is further than this fraction of the short side from the frame centre


def _parse(v: Any) -> Any:
    if isinstance(v, str):
        import json
        try:
            return json.loads(v)
        except ValueError:
            return None
    return v


def _num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def spec(slide: Mapping[str, Any]) -> Optional[Dict[str, Any]]:
    """The normalised doc_transition of a slide or None: {in, out, duration_s, place, focus}."""
    raw = _parse(slide.get("doc_transition"))
    if not isinstance(raw, Mapping):
        return None
    d = raw.get("duration_s", DEFAULT_S)
    d = float(d) if _num(d) and d > 0 else DEFAULT_S
    f = raw.get("focus")
    focus = [float(f[0]), float(f[1])] if (isinstance(f, (list, tuple)) and len(f) == 2 and all(_num(x) for x in f)
                                           and all(0 <= x <= 1 for x in f)) else [0.5, 0.5]
    return {"in": raw.get("in", "cut") if raw.get("in", "cut") in IN_MODES else "cut",
            "out": raw.get("out", "cut") if raw.get("out", "cut") in OUT_MODES else "cut",
            "duration_s": d, "place": raw.get("place") if isinstance(raw.get("place"), str) else None,
            "focus": focus}


def _smooth(u: float) -> float:
    u = 0.0 if u < 0 else 1.0 if u > 1 else u
    return u * u * (3 - 2 * u)


def _out_u(sp: Mapping[str, Any], t: float, duration: Optional[float], fps: Optional[float]) -> float:
    """0 → 1 over the out-fade (1 on the clip's last frame), 0 when the slide does not clear / push."""
    if sp["out"] not in ("clear", "push") or duration is None:
        return 0.0
    end = duration - (1.0 / fps if fps else 0.0)
    return 1.0 - _smooth((end - t) / sp["duration_s"])


def content_alpha(sp: Optional[Mapping[str, Any]], t: float, duration: Optional[float],
                  fps: Optional[float] = None) -> float:
    """Opacity of the content wrapper at t (the document paper under it is always 1)."""
    if not sp:
        return 1.0
    a = _smooth(t / sp["duration_s"]) if sp["in"] in ("carry", "push") else 1.0
    b = 1.0 - _out_u(sp, t, duration, fps)
    return a if a < b else b


def push_scale(sp: Optional[Mapping[str, Any]], t: float, duration: Optional[float],
               fps: Optional[float] = None) -> float:
    """Scale of the content wrapper about ``focus`` at t."""
    if not sp:
        return 1.0
    s = 1.0
    if sp["in"] == "push":
        s = 1.0 - PUSH * (1.0 - _smooth(t / sp["duration_s"]))
    if sp["out"] == "push":
        s = s * (1.0 + PUSH * _out_u(sp, t, duration, fps))
    return s


def iris_radius(sp: Optional[Mapping[str, Any]], t: float, width: float, height: float,
                at: Sequence[float]) -> Optional[float]:
    """Iris radius in px at t for ``in: match`` (None = no clip: no match, or the iris has opened past the corners)."""
    if not sp or sp["in"] != "match":
        return None
    u = _smooth(t / sp["duration_s"])
    if u >= 1.0:
        return None
    x, y = float(at[0]), float(at[1])
    far = max(math.hypot(x - cx, y - cy) for cx in (0.0, width) for cy in (0.0, height))
    return u * far


def ring_alpha(sp: Optional[Mapping[str, Any]], t: float) -> float:
    if not sp or sp["in"] != "match":
        return 0.0
    return 1.0 - _smooth(t / sp["duration_s"])


def size_key(width: float, height: float) -> str:
    return f"{int(round(width))}x{int(round(height))}"


# ------------------------------------------------------------------------------------------------ match point
def _end_state(slide: Mapping[str, Any], width: float, height: float, t: float):
    from . import map_plan as MP
    from .projection import MapFrame
    p = MP.plan(slide, width, height)
    fr = MapFrame(_parse(slide["map"]))
    vp = MP.slide_viewport(MP.active_camera(slide, width, height), width, height, fr)
    cam = MP._camera_fn(slide, p["track"], vp)(t)
    return p, cam, vp


def place_point(slide: Mapping[str, Any], place: str, width: float, height: float, t: float
                ) -> Optional[Tuple[float, float]]:
    """Screen position (px) of map symbol ``place`` at time t of a history_map slide in map mode, or None."""
    from . import stage_math as M
    p, cam, vp = _end_state(slide, width, height, t)
    for s in p["symbols"]:
        if s.get("id") == place:
            x, y = M.to_viewport(s["u"], s["v"], cam, vp)
            return (float(x), float(y))
    return None


def _last_frame_t(slide: Mapping[str, Any], fps: float = 30.0) -> Optional[float]:
    d = slide.get("duration")
    if not (_num(d) and d > 0):
        return None
    return max(0.0, float(d) - 1.0 / fps)


def annotate_project(slides: List[Dict[str, Any]], fps: float = 30.0) -> None:
    """Write ``_doc_match`` ({"WxH": [x, y] px} for every export size) into each ``in: match`` slide whose previous
    slide is a history_map in map mode showing the place; the stage opens the iris there (centre otherwise)."""
    from .layout import FORMAT_SIZES
    for i, s in enumerate(slides):
        if not isinstance(s, dict):
            continue
        sp = spec(s)
        if not sp or sp["in"] != "match" or not sp["place"] or i == 0:
            continue
        prev = slides[i - 1]
        if not isinstance(prev, dict) or prev.get("template") != "history_map" or prev.get("map") in (None, ""):
            continue
        t = _last_frame_t(prev, fps)
        if t is None:
            continue
        out = {}
        for w, h in FORMAT_SIZES.values():
            try:
                pt = place_point(prev, sp["place"], w, h, t)
            except Exception:  # noqa: BLE001 — malformed map data is reported by lint
                pt = None
            if pt is not None:
                out[size_key(w, h)] = [round(pt[0], 3), round(pt[1], 3)]
        if out:
            s["_doc_match"] = out


# ------------------------------------------------------------------------------------------------ lint
def field_issues(slide: Mapping[str, Any], template: str) -> List[Tuple[str, str]]:
    if slide.get("doc_transition") is None:
        return []
    raw = _parse(slide.get("doc_transition"))
    if not isinstance(raw, Mapping):
        return [("ERROR", "doc_transition must be a mapping {in: cut|carry|push|match, out: cut|clear|push, duration_s}")]
    out: List[Tuple[str, str]] = []
    for k in raw:
        if k not in KEYS:
            out.append(("ERROR", f"doc_transition: unknown key '{k}' (expected {', '.join(KEYS)})"))
    if raw.get("in", "cut") not in IN_MODES:
        out.append(("ERROR", f"doc_transition.in must be one of {', '.join(IN_MODES)}"))
    if raw.get("out", "cut") not in OUT_MODES:
        out.append(("ERROR", f"doc_transition.out must be one of {', '.join(OUT_MODES)}"))
    d = raw.get("duration_s", DEFAULT_S)
    if not (_num(d) and 0 < d <= MAX_S):
        out.append(("ERROR", f"doc_transition.duration_s must be a number in (0, {MAX_S:g}] seconds"))
    if template not in TEMPLATES:
        out.append(("ERROR", f"doc_transition is drawn by {', '.join(TEMPLATES)} only (not {template or 'this template'})"))
    if slide.get("map_transition") is not None:
        out.append(("ERROR", "a slide takes doc_transition or map_transition, not both (map_transition carries a base "
                             "map between map beats; doc_transition hands over between kinds of scene on the paper)"))
    if raw.get("in") == "match":
        if not isinstance(raw.get("place"), str) or not raw.get("place"):
            out.append(("ERROR", "doc_transition.in: match needs place: the id of the place on the previous map slide "
                                 "where the match cut opens"))
    elif raw.get("place") is not None:
        out.append(("WARN", "doc_transition.place is used by in: match only"))
    f = raw.get("focus")
    if f is not None:
        if not (isinstance(f, (list, tuple)) and len(f) == 2 and all(_num(x) and 0 <= x <= 1 for x in f)):
            out.append(("ERROR", "doc_transition.focus must be [x, y] frame fractions in 0..1"))
        elif raw.get("in") != "push" and raw.get("out") != "push":
            out.append(("WARN", "doc_transition.focus is used by push only"))
    return out


def _animation_end(slide: Mapping[str, Any]) -> Tuple[float, str]:
    """End of a slide's last timed animation (events at_s + duration_s, timeline view / playhead, evidence fade)."""
    tpl = slide.get("template")
    if tpl == "history_map":
        from .timing import timeline_end
        try:
            return timeline_end(slide)
        except Exception:  # noqa: BLE001
            return (0.0, "")
    ends: List[Tuple[float, str]] = [(0.0, "nothing")]
    for e in _parse(slide.get("events")) or []:
        if isinstance(e, Mapping):
            at = e.get("at_s", e.get("fallback_s", 0))
            dd = e.get("duration_s", 0)
            if _num(at):
                ends.append((float(at) + (float(dd) if _num(dd) else 0.0), f"event '{e.get('id')}'"))
    tl = _parse(slide.get("timeline"))
    if isinstance(tl, Mapping):
        for k in ("view", "playhead"):
            m = tl.get(k)
            if isinstance(m, Mapping) and _num(m.get("at_s")) and _num(m.get("duration_s")):
                ends.append((float(m["at_s"]) + float(m["duration_s"]), f"the timeline {k}"))
    if tpl == "history_evidence":
        from . import evidence as EV
        fade = float(EV.LAYOUT["fade_s"])
        ends.append((0.1 + fade * 1.5, "the evidence fade-in"))
    return max(ends, key=lambda x: x[0])


def _dur(s: Mapping[str, Any]) -> Optional[float]:
    d = s.get("duration")
    return float(d) if _num(d) and d > 0 else None


def sequence_issues(slides: List[Tuple[int, Mapping[str, Any]]], fmt_sizes: List[Tuple[int, int]],
                    theme: Optional[str] = None) -> List[Tuple[int, str, str]]:
    """Cross-slide continuity of documentary transitions: (slide number, level, message). ``slides``: (1-based number,
    slide) in project order; match points are checked at every export size."""
    out: List[Tuple[int, str, str]] = []
    by_no = dict(slides)
    th = lambda s: s.get("theme") or theme  # noqa: E731
    for no, s in slides:
        sp = spec(s)
        nxt = by_no.get(no + 1)
        # a slide that carries a base map in after a slide that cleared to the paper: the base map is gone
        if _parse(s.get("map_transition")) and isinstance(_parse(s.get("map_transition")), Mapping):
            prev = by_no.get(no - 1)
            psp = spec(prev) if prev else None
            if (_parse(s.get("map_transition")) or {}).get("in") == "carry" and psp and psp["out"] in ("clear", "push"):
                out.append((no, "ERROR", "map_transition.in: carry after a slide whose doc_transition clears to the "
                                         "paper — its base map is gone at the cut; use doc_transition: {in: carry} here"))
        if sp is None or s.get("template") not in TEMPLATES:
            continue
        dur = _dur(s)
        if sp["out"] in ("clear", "push"):
            if dur is None:
                out.append((no, "ERROR", f"doc_transition.out: {sp['out']} needs the slide's duration: (the content "
                                         f"fades out over its last duration_s)"))
            else:
                end, what = _animation_end(s)
                if end > dur - sp["duration_s"] + 1e-9:
                    out.append((no, "WARN", f"doc_transition.out: {sp['out']} starts fading at "
                                            f"{dur - sp['duration_s']:g} s, before the last animation ({what}) ends at "
                                            f"{end:g} s"))
            nsp = spec(nxt) if isinstance(nxt, Mapping) else None
            if isinstance(nxt, Mapping) and (nsp is None or nsp["in"] not in ("carry", "push")):
                out.append((no + 1, "WARN", f"slide {no} clears to the document paper (doc_transition.out: "
                                            f"{sp['out']}) but this slide does not open on it (doc_transition.in: "
                                            f"carry | push) — a hard cut from bare paper"))
        if sp["in"] in ("carry", "push"):
            if sp["duration_s"] > (dur or 1e9):
                out.append((no, "ERROR", "doc_transition.duration_s is longer than the slide"))
            prev = by_no.get(no - 1)
            if prev is None:
                out.append((no, "ERROR", f"doc_transition.in: {sp['in']} on the first slide — there is no previous "
                                         f"paper to open on"))
                continue
            if prev.get("template") not in TEMPLATES:
                out.append((no, "ERROR", f"doc_transition.in: {sp['in']} needs the previous slide to be one of "
                                         f"{', '.join(TEMPLATES)} (the shared document paper); slide {no - 1} is "
                                         f"{prev.get('template') or 'another template'}"))
                continue
            psp = spec(prev)
            if psp is None or psp["out"] not in ("clear", "push"):
                out.append((no, "WARN", f"doc_transition.in: {sp['in']} — the previous slide does not clear to the "
                                        f"paper (doc_transition.out: clear | push), so its content vanishes in a hard "
                                        f"cut"))
            if th(prev) != th(s):
                out.append((no, "ERROR", f"doc_transition.in: {sp['in']} — the previous slide uses theme "
                                         f"'{th(prev)}', this one '{th(s)}': the paper colour changes at the cut"))
        if sp["in"] == "match":
            prev = by_no.get(no - 1)
            if prev is None or prev.get("template") != "history_map" or prev.get("map") in (None, ""):
                out.append((no, "ERROR", "doc_transition.in: match needs the previous slide to be a history_map in map "
                                         "mode that ends on the place"))
                continue
            psp = spec(prev)
            if psp and psp["out"] in ("clear", "push"):
                out.append((no, "WARN", "doc_transition.in: match — the previous map clears / pushes away at its end, "
                                        "so the place is gone before the match cut (use out: cut on the map)"))
            t = _last_frame_t(prev)
            if t is None:
                out.append((no, "ERROR", "doc_transition.in: match — the previous map slide has no duration:, so "
                                         "where the place is at the cut is not known"))
                continue
            if not sp["place"]:
                continue
            for w, h in fmt_sizes:
                try:
                    pt = place_point(prev, sp["place"], w, h, t)
                except Exception:  # noqa: BLE001 — malformed map data is reported elsewhere
                    continue
                if pt is None:
                    out.append((no, "ERROR", f"doc_transition.place '{sp['place']}' is not a place / point feature "
                                             f"drawn on slide {no - 1}"))
                    break
                short = min(w, h)
                m = MATCH_SAFE * short
                if not (m <= pt[0] <= w - m and m <= pt[1] <= h - m):
                    out.append((no, "ERROR", f"doc_transition.in: match — at {w}×{h} '{sp['place']}' is off screen "
                                             f"when slide {no - 1} ends (x {pt[0]:.0f}, y {pt[1]:.0f}); end that "
                                             f"map's camera on the place"))
                elif math.hypot(pt[0] - w / 2, pt[1] - h / 2) > MATCH_CENTRE * short:
                    out.append((no, "WARN", f"doc_transition.in: match — at {w}×{h} slide {no - 1} does not end on "
                                            f"'{sp['place']}' (x {pt[0]:.0f}, y {pt[1]:.0f}, "
                                            f"{math.hypot(pt[0] - w / 2, pt[1] - h / 2) / short:.2f} of the short side "
                                            f"from the centre); end the camera with a focus on it"))
    return out


def stage_payload() -> Dict[str, Any]:
    return {"templates": list(TEMPLATES), "in": list(IN_MODES), "out": list(OUT_MODES), "default_s": DEFAULT_S,
            "push": PUSH, "grain_n": GRAIN_N, "ring": dict(RING)}
