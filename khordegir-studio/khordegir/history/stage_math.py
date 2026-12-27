"""Python twin of the math in ``khordegir/stage/history-core.js`` (Phase 1.3).

The browser Stage draws historical scenes; Python validates, plans and (later) pre-computes them. Both sides must
agree on three things, so each is written once here and once in history-core.js with the same operations in the
same order, and ``tests/test_history_stage.py`` runs the JS in node and compares:

* **Easing** — the contract's easing tokens (``contract.EASE_TOKENS``) as pure functions of progress ``p`` in [0, 1].
  Each equals the GSAP ease it maps to (``power2.out`` = cubic out, ``power3.inOut`` = quart in-out,
  ``power4.out`` = quint out, ``sine.inOut``); history-core.js never asks GSAP or the theme for these curves, so a
  theme's ``ease`` table or a slide's ``motionCurve`` can never change a historical camera move.
* **Transform** — normalised ``map_viewbox`` coordinates ([0, 1] x [0, 1], origin top-left, SCENE-DATA-CONTRACT §11)
  to viewport pixels and back, through a camera ``{x, y, zoom}`` (normalised centre, zoom >= 1).
* **Seeded randomness** — keys from ``determinism.seed_key``; the Stage derives the same key from the slide that
  ``project.py`` stamps (``_seed = "<project>:<project seed>:<slide no>"``) and draws through ``Stage.fx.rngFor``.

Parity: + - * / and comparisons are IEEE-754 identical in CPython and V8, so the power eases, the transform and the
linear parts of the camera are bit-identical. ``cos`` / ``exp`` / ``log`` come from each runtime's libm and may
differ in the last ulp; tests allow 1e-12 for those (documented in SCENE-DATA-CONTRACT §11.6).
"""
from __future__ import annotations

import math
import re
from typing import Any, Callable, Dict, Mapping, Optional, Tuple

from . import contract as C
from .determinism import seed_key

FITS = ("cover", "contain")
MIN_ZOOM = 1.0
MAX_ZOOM = 8.0


# ------------------------------------------------------------------ easing (contract tokens → pure curves)
def _power_in(p: float, n: int) -> float:
    r = 1.0
    for _ in range(n):
        r = r * p
    return r


def _linear(p: float) -> float:
    return p


def _sine_in_out(p: float) -> float:
    return -(math.cos(math.pi * p) - 1.0) / 2.0


def _power2_out(p: float) -> float:   # GSAP power2 = cubic
    return 1.0 - _power_in(1.0 - p, 3)


def _power3_in_out(p: float) -> float:  # GSAP power3 = quart
    return _power_in(p * 2.0, 4) / 2.0 if p < 0.5 else 1.0 - _power_in((1.0 - p) * 2.0, 4) / 2.0


def _power4_out(p: float) -> float:   # GSAP power4 = quint
    return 1.0 - _power_in(1.0 - p, 5)


_BY_GSAP: Dict[str, Callable[[float], float]] = {
    "none": _linear,
    "sine.inOut": _sine_in_out,
    "power2.out": _power2_out,
    "power3.inOut": _power3_in_out,
    "power4.out": _power4_out,
}
# every contract token must have a curve (checked at import so a new token can never ship without one)
EASES: Dict[str, Callable[[float], float]] = {tok: _BY_GSAP[g] for tok, g in C.EASE_TOKENS.items()}
DEFAULT_EASE = "soft_in_out"


def ease(token: str, p: float) -> float:
    """Eased progress for a contract token; p is clamped to [0, 1]. Unknown token → ValueError (never guessed)."""
    fn = EASES.get(token)
    if fn is None:
        raise ValueError(f"unknown easing token '{token}' (expected one of {', '.join(C.EASE_TOKENS)})")
    p = 0.0 if p <= 0 else 1.0 if p >= 1 else float(p)
    return fn(p)


# ------------------------------------------------------------------ viewport + camera transform
def viewport(width: float, height: float, map_w: float, map_h: float, fit: str = "cover") -> Dict[str, float]:
    """Base frame: the map scaled to cover (no letterbox, default) or fit inside the viewport at zoom 1."""
    if fit not in FITS:
        raise ValueError(f"unknown fit '{fit}' (expected {', '.join(FITS)})")
    if min(width, height, map_w, map_h) <= 0:
        raise ValueError("viewport and map sizes must be positive")
    sx = width / map_w
    sy = height / map_h
    base = (sx if sx > sy else sy) if fit == "cover" else (sx if sx < sy else sy)
    return {"w": float(width), "h": float(height), "mw": float(map_w), "mh": float(map_h), "base": base}


def clamp_camera(cam: Mapping[str, float], vp: Mapping[str, float]) -> Dict[str, float]:
    """Zoom into [1, 8]; centre kept so the view never leaves the map (centred when the map is smaller)."""
    z = float(cam.get("zoom", 1.0))
    z = MIN_ZOOM if z < MIN_ZOOM else MAX_ZOOM if z > MAX_ZOOM else z
    s = vp["base"] * z
    out = {"zoom": z}
    for axis, size, msize in (("x", vp["w"], vp["mw"]), ("y", vp["h"], vp["mh"])):
        half = size / (2.0 * s * msize)
        c = float(cam.get(axis, 0.5))
        if half >= 0.5:
            c = 0.5
        elif c < half:
            c = half
        elif c > 1.0 - half:
            c = 1.0 - half
        out[axis] = c
    return out


def map_matrix(cam: Mapping[str, float], vp: Mapping[str, float]) -> Dict[str, float]:
    """Map pixel (mx, my) → viewport (mx*scale + tx, my*scale + ty). The Stage applies it as one CSS transform."""
    s = vp["base"] * cam["zoom"]
    return {"scale": s, "tx": vp["w"] / 2.0 - cam["x"] * vp["mw"] * s, "ty": vp["h"] / 2.0 - cam["y"] * vp["mh"] * s}


def to_viewport(u: float, v: float, cam: Mapping[str, float], vp: Mapping[str, float]) -> Tuple[float, float]:
    m = map_matrix(cam, vp)
    return u * vp["mw"] * m["scale"] + m["tx"], v * vp["mh"] * m["scale"] + m["ty"]


def from_viewport(x: float, y: float, cam: Mapping[str, float], vp: Mapping[str, float]) -> Tuple[float, float]:
    m = map_matrix(cam, vp)
    return (x - m["tx"]) / (m["scale"] * vp["mw"]), (y - m["ty"]) / (m["scale"] * vp["mh"])


def camera_at(t: float, move: Mapping[str, Any], vp: Mapping[str, float]) -> Dict[str, float]:
    """Camera at time t for a move ``{from, to, at_s, duration_s, ease}``: centre interpolated linearly, zoom
    geometrically (equal ratios per equal time, so a zoom never seems to accelerate), both by the eased progress.
    Both endpoints are clamped first, so what is interpolated is what is shown."""
    a = clamp_camera(move["from"], vp)
    b = clamp_camera(move["to"], vp)
    dur = float(move.get("duration_s", 0.0))
    at = float(move.get("at_s", 0.0))
    p = 1.0 if dur <= 0 else (t - at) / dur
    e = ease(str(move.get("ease", DEFAULT_EASE)), p)
    z = math.exp(math.log(a["zoom"]) + (math.log(b["zoom"]) - math.log(a["zoom"])) * e)
    return clamp_camera({"x": a["x"] + (b["x"] - a["x"]) * e, "y": a["y"] + (b["y"] - a["y"]) * e, "zoom": z}, vp)


# ------------------------------------------------------------------ seeded keys from what the Stage sees
_STAMP = re.compile(r"^(.*):(-?\d+):(\d+)$")


def seed_key_for_slide(slide: Mapping[str, Any], scope: str = "") -> str:
    """The Stage's key for a slide element: project folder and slide number come from project.py's ``_seed`` stamp
    (``<project>:<project seed>:<slide no>``), the seed is the slide's explicit ``seed`` (0 when absent).
    Same result as ``determinism.seed_key(project, slide_no, seed, scope)``."""
    m = _STAMP.match(str(slide.get("_seed", "")))
    project, slide_no = (m.group(1), int(m.group(3))) if m else ("", int(slide.get("_num") or 0))
    raw = slide.get("seed", 0)
    seed = int(raw) if isinstance(raw, (int, float)) and not isinstance(raw, bool) else 0
    return seed_key(project, slide_no, seed, scope)


def default_camera() -> Dict[str, float]:
    return {"x": 0.5, "y": 0.5, "zoom": 1.0}


def parse_camera(value: Optional[Mapping[str, Any]]) -> Dict[str, float]:
    if not isinstance(value, Mapping):
        return default_camera()
    out = default_camera()
    for k in ("x", "y", "zoom"):
        v = value.get(k)
        if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v)):
            out[k] = float(v)
    return out


CAMERA_KEYS = ("from", "to", "at_s", "duration_s", "ease")


def camera_issues(value: Any) -> list:
    """Lint rules for a history_map ``camera`` move (template-level, not part of the HSD scene contract):
    known keys, normalised centre, zoom within [MIN_ZOOM, MAX_ZOOM], non-negative timing, a contract easing token."""
    if value is None:
        return []
    if not isinstance(value, Mapping):
        return [("ERROR", "camera must be a mapping {from, to, at_s, duration_s, ease}")]
    res = [("ERROR", f"camera: unknown key '{k}' (expected {', '.join(CAMERA_KEYS)})") for k in value if k not in CAMERA_KEYS]
    for end in ("from", "to"):
        c = value.get(end)
        if c is None:
            continue
        if not isinstance(c, Mapping):
            res.append(("ERROR", f"camera.{end} must be a mapping {{x, y, zoom}}"))
            continue
        for k in c:
            if k not in ("x", "y", "zoom"):
                res.append(("ERROR", f"camera.{end}: unknown key '{k}' (expected x, y, zoom)"))
        for k in ("x", "y"):
            if k in c and not C.is_unit(c[k]):
                res.append(("ERROR", f"camera.{end}.{k} must be a normalised value in [0, 1], got {c[k]!r}"))
        z = c.get("zoom", 1.0)
        if isinstance(z, bool) or not isinstance(z, (int, float)) or not MIN_ZOOM <= float(z) <= MAX_ZOOM:
            res.append(("ERROR", f"camera.{end}.zoom must be a number in [{MIN_ZOOM:g}, {MAX_ZOOM:g}], got {z!r}"))
    for k in ("at_s", "duration_s"):
        v = value.get(k, 0)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= float(v) <= C.MAX_EVENT_DURATION_S:
            res.append(("ERROR", f"camera.{k} must be a number of seconds in [0, {C.MAX_EVENT_DURATION_S:g}], got {v!r}"))
    e = value.get("ease", DEFAULT_EASE)
    if e not in C.EASE_TOKENS:
        res.append(("ERROR", f"camera.ease '{e}' is not a contract easing token ({', '.join(C.EASE_TOKENS)})"))
    return res
