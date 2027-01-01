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

import math
from typing import Any, Dict, List, Optional, Sequence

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


# ---------------------------------------------------------------------------------------------------- 3. operator
FACE_DEFAULT = [0.5, 0.38, 0.2, 0.36]     # cx, cy, w, h — camera fractions (a talking head, before anything is found)
HEADROOM = 0.42                           # the face centre's height in the window: eyes on the upper third line
FOLLOW_OMEGA = 2.5                        # the spring (rad/s): critically damped, ~1.5 s to settle, no overshoot
FOLLOW_DEADZONE = 0.03                    # of the window: the face moves this far before the camera follows


def face_box(d: np.ndarray) -> Optional[List[float]]:
    """The face from skin colour on a small RGB uint8 picture (96×54 like the meter) → [cx, cy, w, h] as fractions of
    the picture, or None. Skin in the central search area (a talking head; a beige sofa's Cr is lower than skin's), the
    column median, the top of the skin there and its spread for the size. smart-look.js faceBox is the same maths."""
    d = d.astype(np.float64)
    h, w = d.shape[:2]
    r, g, b = d[..., 0], d[..., 1], d[..., 2]
    Y = 0.299 * r + 0.587 * g + 0.114 * b
    cb = 128 - 0.168736 * r - 0.331264 * g + 0.5 * b
    cr = 128 + 0.5 * r - 0.418688 * g - 0.081312 * b
    yy, xx = np.mgrid[0:h, 0:w]
    fx, fy = (xx + 0.5) / w, (yy + 0.5) / h
    skin = (cb >= 77) & (cb <= 127) & (cr >= 140) & (cr <= 173) & (Y > 40) & (fx > 0.12) & (fx < 0.88) & (fy < 0.8)
    if int(skin.sum()) < 8:
        return None
    # row-major order, the same as the live loop
    xs, ys = fx[skin], fy[skin]
    sx = np.sort(xs)
    mx = float(sx[(len(sx) - 1) // 2])
    near = np.abs(xs - mx) < 0.15
    nx, ny = xs[near], np.sort(ys[near])
    top = float(ny[int(math.floor(0.1 * (len(ny) - 1)))])
    fw = min(0.45, max(0.08, 2.5 * float(np.abs(nx - mx).mean())))
    fh = min(0.6, fw * (w / h) * 1.25)
    return [mx, top + fh * 0.5, fw, fh]


def zoom_budget(vw: float, rect_w: float) -> float:
    """The largest zoom that stays sharp: ~1.15 camera pixels per output pixel, never below the Calm punch-in (×1.12)."""
    return max(1.12, 1.15 * float(vw) / max(1.0, float(rect_w)))


def low_res_warning(vh: float) -> bool:
    """A ≤1080p source (Iriun often sends 720p / 1080p): punch-ins are capped to stay sharp."""
    return 0 < float(vh) <= 1080


class FaceFollow:
    """smart-look.js FaceFollow: the pan (output px) that keeps the face centred at the headroom line — a dead-zone
    (the goal moves only when the face leaves it) and a critically damped spring toward the goal, clamped so the
    picture still covers the window."""

    def __init__(self) -> None:
        self.o = [0.0, 0.0]
        self.v = [0.0, 0.0]
        self.goal: Optional[List[float]] = None

    def update(self, face: Sequence[float], rz: Dict[str, float], win: Sequence[float], dt: float) -> List[float]:
        err = [(win[0] + win[2] / 2) - (rz["x"] + float(face[0]) * rz["w"]),
               (win[1] + HEADROOM * win[3]) - (rz["y"] + float(face[1]) * rz["h"])]
        lo = [win[0] + win[2] - rz["w"] - rz["x"], win[1] + win[3] - rz["h"] - rz["y"]]
        hi = [win[0] - rz["x"], win[1] - rz["y"]]
        if self.goal is None:
            self.goal = [min(hi[i], max(lo[i], err[i])) for i in range(2)]
            self.o = list(self.goal)
        dz = [FOLLOW_DEADZONE * win[2], FOLLOW_DEADZONE * win[3]]
        for i in range(2):
            if abs(err[i] - self.goal[i]) > dz[i]:
                self.goal[i] = err[i]
            self.goal[i] = min(hi[i], max(lo[i], self.goal[i]))
        n = max(1, int(math.ceil(max(0.0, float(dt)) / (1 / 60))))
        h = max(0.0, float(dt)) / n
        w = FOLLOW_OMEGA
        for _ in range(n):
            for i in range(2):
                a = w * w * (self.goal[i] - self.o[i]) - 2 * w * self.v[i]
                self.v[i] += a * h
                self.o[i] += self.v[i] * h
        for i in range(2):
            if self.o[i] < lo[i] or self.o[i] > hi[i]:
                self.o[i] = min(hi[i], max(lo[i], self.o[i]))
                self.v[i] = 0.0
        return [self.o[0], self.o[1]]
