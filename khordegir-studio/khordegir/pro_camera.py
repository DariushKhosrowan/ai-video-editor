"""Pro camera look — the natural camera (Background removal off) made to look like a real camera operator and colourist
were behind it. No segmentation of any kind: every step is full-frame, cheap and deterministic, and each one is its own
switch in ``params.look`` (0 / "off" = off). The live preview runs the same maths in the Smart look shader
(live_ui/presenter/smart-look.js); the export runs it here, called from smart_look.apply_look / presenter_composite.

Phases (docs/pro-camera-look.md):
  1. cinematic colour grade — S-curve contrast, lifted blacks, warmth, saturation, skin protected; presets
     "natural", "cinematic-warm", "moody" scaled by ``gradeAmt``
  2. phone-camera cleanup — a light motion-adaptive temporal denoise (``tdn``, this frame + the last), a mild luma-only
     unsharp mask (``sharpen``) and flat-area deband / compression softening (``deband``) — 5 taps, cheap

All images float32 0..1, RGB.
"""
from __future__ import annotations

from typing import Any, Dict, Sequence

import numpy as np

F32 = np.float32
LW = np.array([0.2126, 0.7152, 0.0722], F32)

# ---------------------------------------------------------------------------------------------------- 1. colour grade
# contrast: S-curve mix · lift: black level · warmth: R up / B down (luma kept) · sat: saturation (skin keeps ~its own)
GRADES: Dict[str, Dict[str, float]] = {
    "natural": {"contrast": 0.12, "lift": 0.015, "warmth": 0.015, "sat": 1.03},
    "cinematic-warm": {"contrast": 0.32, "lift": 0.035, "warmth": 0.08, "sat": 0.95},
    "moody": {"contrast": 0.45, "lift": 0.06, "warmth": -0.01, "sat": 0.78},
}
GRADE_NAMES = {"off": "Off", "natural": "Natural", "cinematic-warm": "Cinematic warm", "moody": "Moody"}


def grade_params(name: Any, amount: Any = 1.0) -> Sequence[float]:
    """(contrast, lift, warmth, sat) of a preset scaled by ``amount`` (0..1); identity for "off" / unknown."""
    g = GRADES.get(str(name or "off"))
    a = max(0.0, min(1.0, float(amount if amount is not None else 1.0)))
    if not g or a <= 0:
        return (0.0, 0.0, 0.0, 1.0)
    return (g["contrast"] * a, g["lift"] * a, g["warmth"] * a, 1.0 + (g["sat"] - 1.0) * a)


def _ss(e0: float, e1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def skin_mask(c: np.ndarray) -> np.ndarray:
    """The Smart look's skin likelihood (smart-look.js skinL): R > G > B with a moderate R–B spread."""
    rg, gb, rb = c[..., 0] - c[..., 1], c[..., 1] - c[..., 2], c[..., 0] - c[..., 2]
    return _ss(0.02, 0.08, rg) * _ss(0.0, 0.05, gb) * (1 - _ss(0.25, 0.4, rb))


def grade(c: np.ndarray, gp: Sequence[float], sk: np.ndarray) -> np.ndarray:
    """smart-look.js gradeC(): the cinematic grade; ``sk`` the skin mask of the picture before the grade."""
    k, lift, warm, sat = (float(v) for v in gp)
    if k == 0 and lift == 0 and warm == 0 and sat == 1:
        return c
    c = np.clip(c, 0, 1)
    c = c + (c * c * (3 - 2 * c) - c) * k                                         # gentle S-curve
    c = lift + c * (1 - lift)                                                     # lifted blacks
    s3 = sk[..., None]
    we = warm * (1 - 0.8 * s3)                                                    # skin keeps most of its own tone
    y0 = (c @ LW)[..., None]
    c2 = c * np.concatenate([1 + we, np.ones_like(we), 1 - we], -1)
    c = c2 * (y0 / np.maximum((c2 @ LW)[..., None], 1e-4))
    se = sat + (1 - sat) * 0.8 * s3                                               # skin saturation protected
    y = (c @ LW)[..., None]
    return np.clip(y + (c - y) * se, 0, 1).astype(F32)


# ---------------------------------------------------------------------------------------------------- 2. cleanup
def temporal(c: np.ndarray, prev: np.ndarray, amount: float) -> np.ndarray:
    """smart-look.js: this frame blended with the last where they agree (still areas) — at most 50 %, never on motion."""
    if amount <= 0 or prev is None or prev.shape != c.shape:
        return c
    d = c - prev
    w = (amount * 0.5) * np.exp(-(d * d).sum(-1, keepdims=True) * 120.0)
    return (c + (prev - c) * w).astype(F32)


def _neigh4(raw: np.ndarray):
    pad = np.pad(raw, ((1, 1), (1, 1), (0, 0)), mode="edge")
    h, w = raw.shape[:2]
    return pad[1:h + 1, 0:w], pad[1:h + 1, 2:w + 2], pad[0:h, 1:w + 1], pad[2:h + 2, 1:w + 1]


def sharpen_deband(c: np.ndarray, raw: np.ndarray, sharpen: float, deband: float) -> np.ndarray:
    """smart-look.js cleanC(): 4 neighbours of the raw picture → flat areas softened toward their mean (banding, block
    edges of a compressed phone feed), detail areas sharpened on luma only (no colour fringes), cored so noise is not
    sharpened, halos clamped."""
    if sharpen <= 0 and deband <= 0:
        return c
    nl, nr, nu, nd = _neigh4(raw)
    m4 = (nl + nr + nu + nd) * 0.25
    y0 = raw @ LW
    g = np.maximum.reduce([np.abs(n @ LW - y0) for n in (nl, nr, nu, nd)])
    flat = (1 - _ss(0.008, 0.04, g))[..., None]
    if deband > 0:
        c = c + ((c + 4 * m4) / 5 - c) * (deband * flat)
    if sharpen > 0:
        dt = (c @ LW) - (m4 @ LW)
        dt = dt - np.clip(dt, -0.01, 0.01)                                        # cored: noise is not detail
        det = np.clip(dt, -0.06, 0.06)[..., None]
        c = c + sharpen * 1.2 * det * (1 - flat)
    return c.astype(F32)
