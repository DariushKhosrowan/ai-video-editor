"""Presenter Studio — putting the presenter *into* a dark room instead of on top of it (docs/DARK-STUDIO-SET-PLAN.md).

What makes a cutout read as "background removal": a pale wall rim around the body, a razor edge on a soft webcam
picture, a flat front-lit person in a room lit from the side, a person floating with no shadow, and a clean
noiseless person on a grainy photo. Each function here takes one of those away. The export compositor
(presenter_composite.py) uses them directly; cutout-gl.js mirrors them in its composite shader.

All images float32 0..1, camera resolution unless noted.
"""
from __future__ import annotations

import math
from typing import Optional, Sequence, Tuple

import numpy as np

from . import matting as mt

F32 = np.float32


# ---------------------------------------------------------------------------------------------------- edges
def inner_colour(c: np.ndarray, a: np.ndarray, core_t: float = 0.97) -> np.ndarray:
    """The person's own colour carried outward from the confident interior (normalised blur of the core), so every
    edge pixel has "what the person looks like just inside here" to compare with."""
    h, w = a.shape
    sw, sh = max(8, w // 2), max(8, h // 2)
    core = mt.resize((a > core_t).astype(F32), sw, sh)
    core = mt.grey_erode(core, 1)
    fs = mt.resize(c, sw, sh) * core[..., None]
    sig = max(1.2, sw / 400)
    num, den = mt.gauss(fs, sig), mt.gauss(core, sig)[..., None]
    num2, den2 = mt.gauss(fs, sig * 4), mt.gauss(core, sig * 4)[..., None]
    glob = (fs.reshape(-1, 3).sum(0) / max(1.0, float(core.sum()))) if core.any() else np.full(3, 0.3, F32)
    est = np.where(den > 0.03, num / np.maximum(den, 1e-6), np.where(den2 > 1e-3, num2 / np.maximum(den2, 1e-6), glob))
    return mt.resize(est.astype(F32), w, h)


def edge_ring(a: np.ndarray, px: float) -> np.ndarray:
    """1 on the semi-transparent edge and a few pixels inside it, 0 deep inside the person and outside."""
    r = max(1, int(round(px)))
    soft = ((a > 0.003) & (a < 0.985)).astype(F32)
    inside = (a >= 0.985).astype(F32)
    near = mt.grey_dilate(soft, r) * inside
    return np.clip(soft + near, 0, 1).astype(F32)


def edge_extend(c: np.ndarray, a: np.ndarray, strength: float = 1.0, px: Optional[float] = None,
                est: Optional[np.ndarray] = None, ml: bool = False) -> np.ndarray:
    """Inner-colour edge extension. On the ring: a pixel brighter than the person just inside it is wall residue
    (pulled to the inner colour); a pixel much darker than it at low alpha is the un-mix clip (the dark line on dark
    hair, lifted to it); the thinnest alpha takes the inner colour outright. A white shirt's edge stays white (its
    inner colour is white)."""
    if strength <= 0:
        return c
    h, w = a.shape
    px = px if px is not None else max(1.5, w / 640 * 2.0)
    est = inner_colour(c, a) if est is None else est
    ring = edge_ring(a, px)
    yc, ye = mt.luma(c), mt.luma(est)
    brighter = np.clip((yc - ye - 0.01) / 0.02, 0, 1)                 # wall residue: pale fringe, white rim
    if ml:  # person-model matte: a pixel it is sure of is him (a white cuff beside his dark wrist) → soft tail only
        t = np.clip((a - 0.5) / 0.3, 0, 1)
        brighter = brighter * (1 - t * t * (3 - 2 * t))
    darker = np.clip((ye * 0.6 - yc) / np.maximum(ye * 0.1, 0.005), 0, 1) * (a < 0.7)  # un-mix clip: black line on dark hair
    thin = np.clip((0.6 - a) / 0.5, 0, 1)                            # the outermost soft alpha: mostly wall light
    wgt = np.clip(np.maximum.reduce([brighter, darker, thin]) * ring * strength, 0, 1)[..., None]
    return (c * (1 - wgt) + est * wgt).astype(F32)


def outer_colour(frame: np.ndarray, a: np.ndarray, t: float = 0.01) -> np.ndarray:
    """The wall's colour carried inward from where the matte is sure it is wall (normalised blur of the outside):
    a local clean plate right next to the edge, better than a global wall fit (a wall is rarely evenly lit)."""
    h, w = a.shape
    sw, sh = max(8, w // 2), max(8, h // 2)
    out = mt.grey_erode(mt.resize((a < t).astype(F32), sw, sh), 1)
    fs = mt.resize(frame, sw, sh) * out[..., None]
    sig = max(1.2, sw / 300)
    num, den = mt.gauss(fs, sig), mt.gauss(out, sig)[..., None]
    num2, den2 = mt.gauss(fs, sig * 5), mt.gauss(out, sig * 5)[..., None]
    glob = (fs.reshape(-1, 3).sum(0) / max(1.0, float(out.sum()))) if out.any() else np.full(3, 0.9, F32)
    est = np.where(den > 0.03, num / np.maximum(den, 1e-6), np.where(den2 > 1e-3, num2 / np.maximum(den2, 1e-6), glob))
    return mt.resize(est.astype(F32), w, h)


def wall_choke(a: np.ndarray, frame: np.ndarray, plate: Optional[np.ndarray] = None, tol: float = 0.05, protect: float = 0.6) -> np.ndarray:
    """A soft matte tail that sits on pixels which look exactly like the wall next to them is not the person: on a dark
    set it shows as a glow / pale halo around the head. Where the camera pixel matches the local wall colour (and
    ``plate``, when calibrated) the alpha goes to 0; a hair strand over the wall is darker than the wall, so it keeps
    its alpha, and the confident inside is never touched."""
    wall = outer_colour(frame, a)
    like = np.exp(-((frame - wall) ** 2).sum(-1) / (2 * tol * tol))
    # as bright as the wall beside it, or brighter (a wall lit unevenly near the head): wall light, not skin or hair
    yf, yw = mt.luma(frame), mt.luma(wall)
    like = np.maximum(like, np.clip((yf - 0.94 * yw) / 0.04, 0, 1) * (yw > 0.45))
    if plate is not None and plate.shape == frame.shape:
        like = np.maximum(like, np.exp(-((frame - plate) ** 2).sum(-1) / (2 * tol * tol)))
    keep = np.clip((a - protect) / max(1e-3, 0.95 - protect), 0, 1)     # 1 = confident: untouched
    return (a * (1 - like.astype(F32) * (1 - keep))).astype(F32)


def soften_alpha(a: np.ndarray, sigma: float) -> np.ndarray:
    """The matte edge blurred to the camera's own softness (a webcam picture is never razor sharp)."""
    if sigma <= 0.05:
        return a
    s = mt.gauss(a, sigma)
    # soften only the edge: the inside stays solid, nothing new appears far outside
    return np.where(a >= 0.999, np.maximum(a, s), s).astype(F32)


def rim_residue(out: np.ndarray, alpha: np.ndarray, ref_fg: np.ndarray, bg: np.ndarray, r: int = 4) -> float:
    """White-wall residue in the edge band of a composite: how much brighter than *both* the person's own colour and
    the background the band is (mean luma excess). A clean edge on a dark set scores ~0; a pale rim scores > 0.02."""
    band = mt.edge_band(alpha, r)
    if not band.any():
        return 0.0
    ref = np.maximum(mt.luma(ref_fg), mt.luma(bg))
    ex = np.clip(mt.luma(out) - ref - 0.01, 0, None)
    return float(ex[band].mean())


# ---------------------------------------------------------------------------------------------------- light
def box_coords(a: np.ndarray, box: Sequence[float]) -> Tuple[np.ndarray, np.ndarray]:
    h, w = a.shape
    x0, y0, x1, y1 = box
    yy, xx = np.mgrid[0:h, 0:w].astype(F32)
    pcx = (xx / w - (x0 + x1) / 2) / max(0.05, x1 - x0)
    pcy = (yy / h - (y0 + y1) / 2) / max(0.05, y1 - y0)
    return pcx, pcy


def relight(c: np.ndarray, a: np.ndarray, box: Sequence[float], direction: Sequence[float], color: Sequence[float],
            strength: float, falloff: float = 0.0, ambient: Optional[Sequence[float]] = None, ambient_k: float = 0.0) -> np.ndarray:
    """Light from the set's practical: the lamp side a touch brighter and tinted by the lamp, the far side falls off
    (``falloff``: extra darkening away from the lamp) and takes a little of the room's ambient colour."""
    pcx, pcy = box_coords(a, box)
    d = np.clip((pcx * direction[0] + pcy * direction[1]) * 1.4, -1, 1)
    lit = np.clip(d, 0, 1)[..., None]
    away = np.clip(-d, 0, 1)[..., None]
    col = np.asarray(color, F32)
    k = min(1.0, strength * 2)
    c = c * (1 + (col - 1) * k * (0.5 + 0.5 * lit))                  # the lamp's colour, strongest on its side
    c = c * np.clip(1 + strength * lit - (strength * 0.6 + falloff) * away * (2 - away) * 0.5, 0.3, 2)
    if ambient is not None and ambient_k > 0:
        amb = np.asarray(ambient, F32)
        amb = amb / max(1e-3, float(amb.mean()))
        c = c * (1 + (amb - 1) * ambient_k * (0.4 + 0.6 * away))
    return c.astype(F32)


def rim_light(c: np.ndarray, a: np.ndarray, direction: Sequence[float], color: Sequence[float], amount: float) -> np.ndarray:
    """A soft rim on the edges that face the light (thin, set-coloured: a practical behind / beside him)."""
    if amount <= 0:
        return c
    h, w = a.shape
    r = max(1.0, w / 640 * 3)
    ab = mt.gauss(a, r)
    gy, gx = np.gradient(ab)
    gn = np.sqrt(gx * gx + gy * gy) + 1e-6
    facing = np.clip(((-gx / gn) * direction[0] + (-gy / gn) * direction[1]) * 1.2 + 0.1, 0, 1)
    rim_edge = np.clip(a * (1 - mt.grey_erode(a, int(r))) * 1.6, 0, 1)
    return (c + np.asarray(color, F32) * (amount * rim_edge * facing)[..., None]).astype(F32)


def occlusion(a_out: np.ndarray, amount: float, radius: float = 0.05, contact: float = 0.0,
              direction: Sequence[float] = (-0.6, -0.4)) -> np.ndarray:
    """Darkening of the room around the person (output frame): soft ambient occlusion (he blocks the room light that
    would reach the wall near him, strongest at the shoulders / body, fading with distance) plus a contact shadow cast
    away from the key light. Returns the multiplier's *loss* (0 = untouched), already zero inside the person."""
    h, w = a_out.shape
    sw, sh = 320, 180
    small = mt.resize(a_out, sw, sh)
    sig = max(1.0, radius * sw)
    ao = mt.gauss(small, sig) * amount
    # the wall is a couple of metres behind him: no visible occlusion around the head (that reads as a dark aura, a
    # cut-out tell) — only low on the body, where the chair / desk / shoulders block the room's bounce light
    rows = np.where((small > 0.5).any(1))[0]
    if rows.size:
        top, bot = rows[0] / sh, max(rows[-1] / sh, rows[0] / sh + 0.1)
        yy = (np.arange(sh, dtype=F32) / sh)[:, None]
        ao = ao * np.clip((yy - (top + 0.42 * (bot - top))) / (0.4 * (bot - top)), 0, 1)
    if contact > 0:
        dx, dy = int(round(-direction[0] * sw * 0.012)), int(round(abs(direction[1]) * sh * 0.012 + sh * 0.006))
        sh_ = np.roll(np.roll(small, dy, 0), dx, 1)
        ao = ao + mt.gauss(sh_, sig * 0.35) * contact
    loss = mt.resize(np.clip(ao, 0, 0.85), w, h)
    return (loss * (1 - a_out)).astype(F32)


def frame_grain(img: np.ndarray, amount: float, rng: np.random.Generator) -> np.ndarray:
    """One grain over the whole composed frame (room and person share the same noise, as one sensor would make),
    luminance only, stronger in the mid-tones, slightly clumped."""
    if amount <= 0:
        return img
    h, w = img.shape[:2]
    g = rng.normal(0, 1, (h // 2 + 1, w // 2 + 1)).astype(F32)
    g = mt.resize(g, w, h) * 0.75 + rng.normal(0, 1, (h, w)).astype(F32) * 0.45
    y = mt.luma(img)
    k = amount * (0.35 + 0.65 * np.sqrt(np.clip(y, 0, 1))) * (1.15 - 0.5 * y)
    return np.clip(img + (g * k)[..., None], 0, 1).astype(F32)


def vignette_mul(w: int, h: int, amount: float) -> np.ndarray:
    yy, xx = np.mgrid[0:h, 0:w].astype(F32)
    d = np.sqrt(((xx / w - 0.5) / 0.72) ** 2 + ((yy / h - 0.46) / 0.72 * (h / w) * 1.6) ** 2)
    return (1 - amount * np.clip(d, 0, 1.25) ** 2.2 / 1.25 ** 2.2).astype(F32)


def breathe(bg: np.ndarray, t: float, amount: float, period: float = 26.0) -> np.ndarray:
    """A very slow, very small push-in / pull-out of the room only (a hand-held-on-tripod feel, never noticed as motion)."""
    if amount <= 0:
        return bg
    s = 1.0 + amount * (0.5 + 0.5 * math.sin(2 * math.pi * t / max(4.0, period)))
    h, w = bg.shape[:2]
    from PIL import Image
    cw, ch = w / s, h / s
    box = ((w - cw) / 2 + amount * 0.25 * w * math.sin(2 * math.pi * t / (period * 1.7)), (h - ch) / 2, 0, 0)
    box = (box[0], box[1], box[0] + cw, box[1] + ch)
    chans = [np.asarray(Image.fromarray(bg[..., i].astype(F32), "F").resize((w, h), Image.BICUBIC, box=box), F32) for i in range(3)]
    return np.clip(np.stack(chans, -1), 0, 1).astype(F32)
