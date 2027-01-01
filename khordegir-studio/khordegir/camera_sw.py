"""Camera software settings — the same maths as the live shaders' ``camSw`` (natural-cam.js, smart-look.js,
cutout-gl.js), so a take exports exactly as it looked in the Studio.

Camera panel → Camera settings → Picture: settings a camera's driver may not offer (or a webcam does badly) done in
software on the camera picture, before the look / the cutout's grade:

    sharpness  c += k · (c − mean of the 4 neighbours)
    exposure   c *= 2^ev
    warmth     r *= 1 + 0.25 w,  b *= 1 − 0.25 w
    tint       g *= 1 − 0.15 t            (+ = magenta, − = green)
    brightness c += 0.25 b
    contrast   c = (c − 0.5)(1 + k) + 0.5
    saturation c = Y + (c − Y)(1 + s)     (Rec. 709 luma)
    clamp 0…1

``sw`` is the dict the Camera panel keeps (``params.camSw``): {ev, warmth, tint, brightness, contrast, saturation,
sharpness}; missing keys are 0 and an all-zero dict is "off" (the picture is returned unchanged).
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

import numpy as np

KEYS = ("ev", "warmth", "tint", "brightness", "contrast", "saturation", "sharpness")
RANGES = {"ev": (-2.0, 2.0), "warmth": (-1.0, 1.0), "tint": (-1.0, 1.0), "brightness": (-1.0, 1.0),
          "contrast": (-0.8, 1.0), "saturation": (-1.0, 1.0), "sharpness": (0.0, 2.0)}
LW = np.array([0.2126, 0.7152, 0.0722], np.float32)


def normalize(sw: Any) -> Optional[List[float]]:
    """The settings as the shader's vector [ev, warmth, tint, brightness, contrast, saturation, sharpness], clamped to
    their ranges — ``None`` when every value is 0 (off)."""
    if not isinstance(sw, dict):
        return None
    out = []
    for k in KEYS:
        try:
            v = float(sw.get(k) or 0.0)
        except (TypeError, ValueError):
            v = 0.0
        if not np.isfinite(v):
            v = 0.0
        lo, hi = RANGES[k]
        out.append(min(hi, max(lo, v)))
    return out if any(abs(v) > 1e-6 for v in out) else None


def apply(frame: np.ndarray, sw: Any) -> np.ndarray:
    """``frame``: H×W×3 float32 0…1 (the camera picture) → the picture with the software settings applied."""
    v = normalize(sw)
    if v is None:
        return frame
    ev, warm, tint, bright, con, sat, sharp = v
    c = frame.astype(np.float32, copy=True)
    if sharp:
        p = np.pad(frame.astype(np.float32, copy=False), ((1, 1), (1, 1), (0, 0)), mode="edge")
        nb = 0.25 * (p[1:-1, 2:] + p[1:-1, :-2] + p[2:, 1:-1] + p[:-2, 1:-1])
        c += sharp * (c - nb)
    c *= np.float32(2.0 ** ev)
    c *= np.array([1.0 + 0.25 * warm, 1.0 - 0.15 * tint, 1.0 - 0.25 * warm], np.float32)
    c += np.float32(0.25 * bright)
    c = (c - 0.5) * np.float32(1.0 + con) + 0.5
    y = (c @ LW)[..., None]
    c = y + (c - y) * np.float32(1.0 + sat)
    return np.clip(c, 0.0, 1.0, out=c)


def meter(frame: np.ndarray, person: Optional[np.ndarray] = None) -> Dict[str, Any]:
    """What Auto-setup / the clipping and noise warnings read from a picture (same as camera-settings.js ``meter``):
    the wall (the picture outside ``person``, else the top band and the side columns), its brightness and colour, the
    share of clipped / crushed pixels, a 64-bin luma histogram and a noise estimate (σ of the Laplacian on the wall)."""
    f = np.asarray(frame, np.float32)
    h, w = f.shape[:2]
    y = f @ LW
    if person is not None:
        wall = np.asarray(person, np.float32) < 0.5
    else:
        wall = np.zeros((h, w), bool)
        wall[: max(1, h // 4)] = True
        wall[:, : max(1, w // 7)] = True
        wall[:, w - max(1, w // 7):] = True
    if not wall.any():
        wall[:] = True
    wy = y[wall]
    rgb = f[wall].mean(axis=0)
    lap = np.abs(4 * y[1:-1, 1:-1] - y[1:-1, 2:] - y[1:-1, :-2] - y[2:, 1:-1] - y[:-2, 1:-1])
    lw = wall[1:-1, 1:-1]
    noise = float(np.median(lap[lw]) * 1.4826 / np.sqrt(20.0)) if lw.any() else 0.0
    hist = np.histogram(y, bins=64, range=(0.0, 1.0))[0].astype(np.float64)
    return {"wallLuma": float(np.median(wy)), "wallRGB": [float(x) for x in rgb], "clip": float((y > 0.98).mean()),
            "wallClip": float((wy > 0.98).mean()), "crushed": float((y < 0.02).mean()), "noise": noise,
            "hist": (hist / max(1.0, hist.sum())).tolist()}


def wall_correction(m: Dict[str, Any], target: float = 0.86) -> Dict[str, float]:
    """Auto-setup for a white wall, the software half: the exposure that brings the wall to ``target`` (bright but not
    clipped) and the warmth / tint that make it neutral. (The hardware half — lock exposure / white balance — is the
    camera's; this corrects what is left.)"""
    wl = max(1e-3, float(m.get("wallLuma") or 0))
    ev = float(np.clip(np.log2(target / wl), -1.5, 1.5)) if m.get("wallClip", 0) < 0.02 or wl < target else -0.3
    r, g, b = [max(1e-3, float(x)) for x in (m.get("wallRGB") or [1, 1, 1])]
    # warmth w: r·(1+.25w) = b·(1−.25w) → w = (b − r) / (.25 (r + b));  tint t: g·(1−.15t) = (r+b)/2
    warm = float(np.clip((b - r) / (0.25 * (r + b)), -1, 1))
    tint = float(np.clip((g - (r + b) / 2) / (0.15 * g), -1, 1))
    return {"ev": round(ev, 3), "warmth": round(warm, 3), "tint": round(tint, 3)}
