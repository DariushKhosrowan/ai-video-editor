"""Transitions between history_map beats (Phase 2.4, HSD 1.9 slide key ``map_transition``).

A documentary map sequence is several slides on the SAME base map: one beat draws territories, the next a route,
then a battle, then a network. Each slide renders as its own clip, so a cut between two map slides used to show the
theme's clip fade (a dip through the dark theme background) and the whole map fading in from paper again. With

    map_transition: {in: carry, out: clear, duration_s: 0.8}

* ``out: clear`` — over the slide's last ``duration_s`` (ending at ``duration``) every data layer (territories, modern
  and historical borders, roads, routes, symbols, labels, legend, units, network, phase card, title cartouche — every
  layer from the first non-base layer of the stack up) fades out, so the clip ends on
  the bare base map at the camera's final view;
* ``in: carry`` — the base map (water, land, terrain, desert, forest, lakes, rivers, coastline, graticule) is on screen at
  full opacity from t = 0 with no clip fade; the data layers fade in over ``duration_s``. Lint checks that the
  previous slide is a map slide on the same frame (projection, bounds, basemap, base layers) whose camera ENDS where
  this one STARTS (``consistent camera``), and that it clears its data layers.

Then the last frame of one clip and the first frame of the next show the same base map at the same camera: the
clips join without a visible cut. Data-layer opacity is a pure function of t (``overlay_alpha``; twin:
``template.js`` ``overlayAlpha``), applied as CSS opacity on the data layers' own compositing layer (never a
group's SVG opacity: no history-dependent raster). Not on ``Stage.tl``: the out-fade does not lengthen the clip.
"""
from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional, Tuple

IN_MODES = ("reveal", "carry")
OUT_MODES = ("hold", "clear")
KEYS = ("in", "out", "duration_s")
DEFAULT_S = 0.8
MAX_S = 2.4  # at most the theme's hold (the out-fade lives in the hold after the last beat)
# the layers that stay on screen across a carry cut (cartography.LAYERS minus the data layers)
BASE_LAYERS = ("water", "land", "terrain", "desert", "forest", "lakes", "rivers", "coastline", "graticule")
CAMERA_TOL = 1e-6


def canonical_map_key(map_spec: Any) -> str:
    """The map frame as canonical JSON (sorted keys): with a map_transition the paper grain is seeded from the project +
    this key instead of the slide, so every beat on the same frame draws the same specks (twin: template.js)."""
    import json
    return json.dumps(_parse(map_spec), sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _parse(v: Any) -> Any:
    if isinstance(v, str):
        import json
        try:
            return json.loads(v)
        except ValueError:
            return None
    return v


def spec(slide: Mapping[str, Any]) -> Optional[Dict[str, Any]]:
    """The normalised map_transition of a slide ({in, out, duration_s}) or None."""
    raw = _parse(slide.get("map_transition"))
    if not isinstance(raw, Mapping):
        return None
    d = raw.get("duration_s", DEFAULT_S)
    d = float(d) if isinstance(d, (int, float)) and not isinstance(d, bool) and d > 0 else DEFAULT_S
    return {"in": raw.get("in", "reveal") if raw.get("in", "reveal") in IN_MODES else "reveal",
            "out": raw.get("out", "hold") if raw.get("out", "hold") in OUT_MODES else "hold",
            "duration_s": d}


def overlay_alpha(sp: Optional[Mapping[str, Any]], t: float, duration: Optional[float],
                  fps: Optional[float] = None) -> float:
    """Opacity of the data layers at t: ramps in from 0 (carry) and out to 0 at the slide's end (clear); smoothstep.
    With ``fps`` the out-fade reaches 0 on the clip's LAST FRAME (t = duration - 1/fps), so the frame before a carry cut
    is exactly the bare base map."""
    if not sp:
        return 1.0
    a = 1.0
    d = sp["duration_s"]
    if sp["in"] == "carry":
        u = t / d
        u = 0.0 if u < 0 else 1.0 if u > 1 else u
        a = u * u * (3 - 2 * u)
    if sp["out"] == "clear" and duration is not None:
        end = duration - (1.0 / fps if fps else 0.0)
        u = (end - t) / d
        u = 0.0 if u < 0 else 1.0 if u > 1 else u
        b = u * u * (3 - 2 * u)
        a = a if a < b else b
    return a


def field_issues(slide: Mapping[str, Any]) -> List[Tuple[str, str]]:
    raw = _parse(slide.get("map_transition"))
    if raw is None:
        return []
    out: List[Tuple[str, str]] = []
    if not isinstance(raw, Mapping):
        return [("ERROR", "map_transition must be a mapping {in: reveal|carry, out: hold|clear, duration_s}")]
    for k in raw:
        if k not in KEYS:
            out.append(("ERROR", f"map_transition: unknown key '{k}' (expected {', '.join(KEYS)})"))
    if raw.get("in", "reveal") not in IN_MODES:
        out.append(("ERROR", f"map_transition.in must be one of {', '.join(IN_MODES)}"))
    if raw.get("out", "hold") not in OUT_MODES:
        out.append(("ERROR", f"map_transition.out must be one of {', '.join(OUT_MODES)}"))
    d = raw.get("duration_s", DEFAULT_S)
    if not (isinstance(d, (int, float)) and not isinstance(d, bool) and 0 < d <= MAX_S):
        out.append(("ERROR", f"map_transition.duration_s must be a number in (0, {MAX_S:g}] seconds"))
    if slide.get("map") in (None, ""):
        out.append(("ERROR", "map_transition needs map mode (a map: frame) — image mode has no base / data layer split"))
    return out


def _end_camera(slide: Mapping[str, Any], width: float, height: float, t: float):
    from . import map_plan as MP
    from .projection import MapFrame
    from . import stage_math as M
    p = MP.plan(slide, width, height)
    fr = MapFrame(_parse(slide["map"]))
    vp = MP.slide_viewport(MP.active_camera(slide, width, height), width, height, fr)  # Phase 2.4: per-format camera
    return MP._camera_fn(slide, p["track"], vp)(t)


def _base_stack(slide: Mapping[str, Any]) -> List[Tuple[str, bool, float]]:
    from . import cartography as K
    return [(x["id"], bool(x["visible"]), float(x["opacity"])) for x in K.layer_stack(_parse(slide.get("layers")))
            if x["id"] in BASE_LAYERS]


def sequence_issues(slides: List[Tuple[int, Mapping[str, Any]]], fmt_sizes: List[Tuple[int, int]]
                    ) -> List[Tuple[int, str, str]]:
    """Cross-slide checks of carry cuts: (slide number, level, message). ``slides``: (1-based number, slide) of the
    project in order; checked at every export size (a camera that matches at 16:9 can jump at 9:16 when clamped)."""
    out: List[Tuple[int, str, str]] = []
    by_no = dict(slides)
    for no, s in slides:
        sp = spec(s)
        if sp is None or s.get("map") in (None, ""):
            continue
        dur = s.get("duration")
        dur = float(dur) if isinstance(dur, (int, float)) and not isinstance(dur, bool) and dur > 0 else None
        if sp["out"] == "clear":
            if dur is None:
                out.append((no, "ERROR", "map_transition.out: clear needs the slide's duration: (the data layers fade "
                                         "out over its last duration_s)"))
            else:
                from .timing import timeline_end
                try:
                    end, what = timeline_end(s)
                except Exception:  # noqa: BLE001
                    end, what = 0.0, ""
                if end > dur - sp["duration_s"] + 1e-9:
                    out.append((no, "WARN", f"map_transition.out: clear starts fading at {dur - sp['duration_s']:g} s, "
                                            f"before the last animation ({what}) ends at {end:g} s"))
        if sp["in"] != "carry":
            continue
        prev = by_no.get(no - 1)
        if prev is None or prev.get("template") != "history_map" or prev.get("map") in (None, ""):
            out.append((no, "ERROR", "map_transition.in: carry needs the previous slide to be a history_map in map mode "
                                     "(the base map it carries over)"))
            continue
        pm, sm = _parse(prev.get("map")), _parse(s.get("map"))
        if pm != sm:
            out.append((no, "ERROR", "map_transition.in: carry needs the same map: frame (projection, bounds, basemap) "
                                     "as the previous slide — the base map would change at the cut"))
            continue
        if _base_stack(prev) != _base_stack(s):
            out.append((no, "WARN", "map_transition.in: carry — the base layers (water, land, rivers, …; visibility / "
                                    "opacity) differ from the previous slide's, so the base map changes at the cut"))
        psp = spec(prev)
        if not psp or psp["out"] != "clear":
            out.append((no, "WARN", "map_transition.in: carry — the previous slide does not clear its data layers "
                                    "(map_transition.out: clear), so they vanish in a hard cut"))
        pd = prev.get("duration")
        if not (isinstance(pd, (int, float)) and not isinstance(pd, bool) and pd > 0):
            out.append((no, "WARN", "map_transition.in: carry — the previous slide has no duration:, so its camera at "
                                    "the cut is not known"))
            continue
        for w, h in fmt_sizes:
            try:
                a = _end_camera(prev, w, h, float(pd))
                b = _end_camera(s, w, h, 0.0)
            except Exception:  # noqa: BLE001 — malformed camera data is reported elsewhere
                continue
            if any(abs(a[k] - b[k]) > CAMERA_TOL for k in ("x", "y", "zoom")):
                out.append((no, "WARN", f"map_transition.in: carry — at {w}×{h} the camera jumps at the cut: the previous "
                                        f"slide ends at x {a['x']:.4f}, y {a['y']:.4f}, zoom {a['zoom']:.4f}, this one "
                                        f"starts at x {b['x']:.4f}, y {b['y']:.4f}, zoom {b['zoom']:.4f} — start this "
                                        f"slide's camera where the previous one ends"))
    return out
