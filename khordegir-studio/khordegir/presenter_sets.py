"""Presenter Studio virtual sets — painted procedurally (numpy + Pillow), so they are original MIT work with no licence
risk, deterministic and re-renderable at any size.

Every set is three depth layers + a description, written to ``khordegir/assets/presenter/sets/<id>/``:

* ``bg.jpg``  — the far room, already softened for depth of field (the camera is focused on the presenter)
* ``mid.png`` — props at middle distance (RGBA), lightly softened
* ``fg.png``  — an optional near element in front of the presenter (RGBA), e.g. the desk edge he sits behind
* ``set.json`` — mean colour, key-light direction / colour, desk line, recommended presenter side, grain, flicker

Regenerate: ``python -m khordegir presenter sets`` (or ``python -m khordegir.presenter_sets``).
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

import numpy as np

from .project import PKG_DIR

OUT_DIR = PKG_DIR / "assets" / "presenter" / "sets"
F32 = np.float32


# ---------------------------------------------------------------------------------------------------- painting kit
class Canvas:
    def __init__(self, w: int, h: int, seed: int) -> None:
        self.w, self.h = w, h
        self.rng = np.random.default_rng(seed)
        yy, xx = np.mgrid[0:h, 0:w].astype(F32)
        self.x, self.y = xx / w, yy / h   # 0..1
        self.s = h / 1080.0

    def noise(self, sx: float, sy: float, octaves: int = 3, seed: Optional[int] = None) -> np.ndarray:
        """Smooth value noise (0..1) with feature size sx × sy (fractions of the frame)."""
        from PIL import Image
        r = np.random.default_rng(seed if seed is not None else int(self.rng.integers(1 << 30)))
        out = np.zeros((self.h, self.w), F32)
        amp, tot = 1.0, 0.0
        for o in range(octaves):
            gw, gh = max(2, int(1 / sx * 2 ** o) + 2), max(2, int(1 / sy * 2 ** o) + 2)
            g = r.random((gh, gw)).astype(F32)
            im = Image.fromarray(g, mode="F").resize((self.w, self.h), Image.BICUBIC)
            out += amp * np.asarray(im, F32)
            tot += amp
            amp *= 0.5
        return np.clip(out / tot, 0, 1)

    def radial(self, cx: float, cy: float, rx: float, ry: Optional[float] = None, power: float = 2.0) -> np.ndarray:
        ry = rx if ry is None else ry
        d = np.sqrt(((self.x - cx) / rx) ** 2 + ((self.y - cy) / ry) ** 2)
        return np.exp(-(d ** power)).astype(F32)

    def rect(self, x0: float, y0: float, x1: float, y1: float, soft: float = 1.0) -> np.ndarray:
        px = soft / self.w
        py = soft / self.h
        a = np.clip((self.x - x0) / px + 0.5, 0, 1) * np.clip((x1 - self.x) / px + 0.5, 0, 1)
        b = np.clip((self.y - y0) / py + 0.5, 0, 1) * np.clip((y1 - self.y) / py + 0.5, 0, 1)
        return (a * b).astype(F32)

    def rrect(self, x0: float, y0: float, x1: float, y1: float, r: float, soft: float = 1.5) -> np.ndarray:
        X, Y = self.x * self.w, self.y * self.h
        cx, cy = (x0 + x1) / 2 * self.w, (y0 + y1) / 2 * self.h
        hx, hy = (x1 - x0) / 2 * self.w - r, (y1 - y0) / 2 * self.h - r
        qx, qy = np.maximum(np.abs(X - cx) - hx, 0), np.maximum(np.abs(Y - cy) - hy, 0)
        d = np.sqrt(qx * qx + qy * qy) - r
        return np.clip(0.5 - d / soft, 0, 1).astype(F32)

    def ellipse(self, cx: float, cy: float, rx: float, ry: float, soft: float = 1.5) -> np.ndarray:
        X, Y = self.x * self.w, self.y * self.h
        d = (np.sqrt(((X - cx * self.w) / (rx * self.w)) ** 2 + ((Y - cy * self.h) / (ry * self.h)) ** 2) - 1) * min(rx * self.w, ry * self.h)
        return np.clip(0.5 - d / soft, 0, 1).astype(F32)


def over(dst: np.ndarray, col, a: np.ndarray) -> np.ndarray:
    c = np.asarray(col, F32)
    if c.ndim == 1:
        c = c[None, None, :]
    return dst * (1 - a[..., None]) + c * a[..., None]


def blur(img: np.ndarray, sigma: float) -> np.ndarray:
    """Gaussian blur; big radii run on a reduced copy (same look, a fraction of the work)."""
    from .matting import gauss, resize
    if sigma <= 0.3:
        return img
    a = np.asarray(img, F32)
    if sigma <= 4:
        return gauss(a, sigma)
    f = sigma / 2.5
    h, w = a.shape[:2]
    small = resize(a, max(2, int(w / f)), max(2, int(h / f)))
    return resize(gauss(small, 2.5), w, h)


def blur_rgba(rgb: np.ndarray, a: np.ndarray, sigma: float) -> Tuple[np.ndarray, np.ndarray]:
    """Depth-of-field blur of a layer with alpha (premultiplied, so edges do not go dark)."""
    pa = blur(a, sigma)
    prgb = blur(rgb * a[..., None], sigma)
    return np.clip(prgb / np.maximum(pa[..., None], 1e-4), 0, 1), np.clip(pa, 0, 1)


def grade(img: np.ndarray, lift=(0, 0, 0), gain=(1, 1, 1), gamma: float = 1.0) -> np.ndarray:
    x = np.clip(img, 0, 1) ** (1 / gamma)
    return np.clip(np.asarray(lift, F32) + x * (np.asarray(gain, F32) - np.asarray(lift, F32)), 0, 1)


def wood(cv: Canvas, base, planks: int, vertical: bool = True, contrast: float = 0.18) -> np.ndarray:
    base = np.asarray(base, F32)
    t = cv.x if vertical else cv.y
    idx = np.floor(t * planks)
    rnd = np.random.default_rng(int(cv.rng.integers(1 << 30))).random(planks + 2).astype(F32)
    val = rnd[np.clip(idx.astype(int), 0, planks + 1)]
    grain = cv.noise(0.002, 0.25, 3) if vertical else cv.noise(0.25, 0.002, 3)
    seam = np.abs((t * planks) % 1.0 - 0.5) * 2
    seam = np.clip((seam - 0.94) / 0.06, 0, 1)
    k = 1 + contrast * (val - 0.5) + 0.22 * (grain - 0.5) - 0.35 * seam
    return np.clip(base[None, None, :] * k[..., None], 0, 1)


BOOK_PALETTE = [(0.42, 0.10, 0.08), (0.25, 0.28, 0.12), (0.55, 0.38, 0.14), (0.12, 0.16, 0.30), (0.36, 0.22, 0.12),
                (0.50, 0.44, 0.32), (0.20, 0.10, 0.08), (0.30, 0.32, 0.30), (0.62, 0.52, 0.36), (0.16, 0.22, 0.18)]


def shelves(cv: Canvas, img: np.ndarray, x0: float, x1: float, y0: float, y1: float, rows: int, wood_col, light: float = 1.0,
            palette=BOOK_PALETTE, fill: float = 0.92) -> np.ndarray:
    """A bookcase: case sides, shelf boards, rows of book spines with highlights, bands and the odd leaning book."""
    r = np.random.default_rng(int(cv.rng.integers(1 << 30)))
    W, H = cv.w, cv.h
    case = cv.rect(x0, y0, x1, y1)
    inner_dark = np.asarray(wood_col, F32) * 0.35
    img = over(img, inner_dark, case)
    row_h = (y1 - y0) / rows
    X, Y = cv.x, cv.y
    for i in range(rows):
        ry0, ry1 = y0 + i * row_h + row_h * 0.08, y0 + (i + 1) * row_h - row_h * 0.06
        x = x0 + 0.012
        while x < x1 - 0.012:
            bw = r.uniform(0.006, 0.017)
            if r.random() > fill:
                x += bw * r.uniform(1.5, 3.5)
                continue
            bh = (ry1 - ry0) * r.uniform(0.70, 0.97)
            col = np.asarray(palette[r.integers(len(palette))], F32) * r.uniform(0.6, 1.15)
            lean = r.random() < 0.05
            if lean:
                ang = r.uniform(0.12, 0.3)
                u = (X - x) * math.cos(ang) + (Y - ry1) * math.sin(ang)
                v = -(X - x) * math.sin(ang) + (Y - ry1) * math.cos(ang)
                m = np.clip((u * W) + 0.5, 0, 1) * np.clip(((bw - u) * W) + 0.5, 0, 1) * np.clip((-v * H) + 0.5, 0, 1) * np.clip(((v + bh) * H) + 0.5, 0, 1)
                m = m.astype(F32)
                x += bw + 0.02
            else:
                m = cv.rect(x, ry1 - bh, x + bw, ry1, 1.2)
                x += bw + r.uniform(0.0004, 0.002)
            img = over(img, col, m)
            if not lean:
                # rounded spine shading + a gilded band or two
                sh = np.clip(1 - np.abs((X - x + bw / 2 + 0.0003) / (bw / 2 + 1e-6)) ** 2 * 0.45, 0.5, 1.0)
                img = img * np.where(m[..., None] > 0, (sh * 0.85 + 0.15)[..., None], 1.0)
                for _ in range(int(r.integers(0, 3))):
                    by = ry1 - bh * r.uniform(0.1, 0.9)
                    band = cv.rect(x - bw - 0.0003, by, x - 0.0004, by + 0.004 * cv.s + 0.002, 1.0) * m
                    img = over(img, (0.62, 0.48, 0.22), band * 0.55)
        # shelf board
        board = cv.rect(x0, y0 + (i + 1) * row_h - row_h * 0.06, x1, y0 + (i + 1) * row_h, 1.2)
        img = over(img, np.asarray(wood_col, F32) * 1.05, board)
        lip = cv.rect(x0, y0 + (i + 1) * row_h - row_h * 0.06, x1, y0 + (i + 1) * row_h - row_h * 0.045, 1.0)
        img = over(img, np.asarray(wood_col, F32) * 1.5, lip * 0.6)
    sides = np.maximum(cv.rect(x0, y0, x0 + 0.012, y1), cv.rect(x1 - 0.012, y0, x1, y1))
    img = over(img, np.asarray(wood_col, F32) * 0.9, sides)
    return img


def candle(cv: Canvas, rgb: np.ndarray, a: np.ndarray, cx: float, base_y: float, hgt: float, wid: float, glow: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    body = cv.rrect(cx - wid / 2, base_y - hgt, cx + wid / 2, base_y, 3 * cv.s)
    sh = np.clip(1 - ((cv.x - cx) / (wid / 2 + 1e-6)) ** 2 * 0.5, 0.45, 1)
    rgb = over(rgb, np.stack([0.93 * sh, 0.86 * sh, 0.70 * sh], -1), body)
    a = np.maximum(a, body)
    flame = cv.ellipse(cx, base_y - hgt - 0.018, 0.0042, 0.016, 2 * cv.s)
    core = cv.ellipse(cx, base_y - hgt - 0.012, 0.0022, 0.008, 2 * cv.s)
    rgb = over(rgb, (1.0, 0.72, 0.30), flame)
    rgb = over(rgb, (1.0, 0.97, 0.85), core)
    a = np.maximum(a, flame)
    glow += 0.85 * cv.radial(cx, base_y - hgt - 0.02, 0.07, 0.09, 1.6) + 0.35 * cv.radial(cx, base_y - hgt, 0.25, 0.3, 1.4)
    return rgb, a


def finish(img: np.ndarray, cv: Canvas, grain: float, vignette: float) -> np.ndarray:
    v = 1 - vignette * (((cv.x - 0.5) * 1.15) ** 2 + ((cv.y - 0.48) * 1.25) ** 2) * 1.6
    img = img * np.clip(v, 0.25, 1)[..., None]
    # a painterly canvas: tiny value variation at brush scale
    tex = cv.noise(0.004, 0.004, 2) - 0.5
    img = img * (1 + 0.035 * tex[..., None])
    g = np.random.default_rng(int(cv.rng.integers(1 << 30))).normal(0, grain, img.shape[:2]).astype(F32)
    return np.clip(img + g[..., None] * (0.3 + 0.7 * img), 0, 1)


# ---------------------------------------------------------------------------------------------------- the sets
def calm_study(w: int, h: int) -> Dict[str, object]:
    """Candlelit study / scriptorium: dark wood panelling, a bookcase, candles on a writing desk at the left, warm
    haze; the presenter sits on the right third behind the desk edge."""
    cv = Canvas(w, h, 1101)
    img = wood(cv, (0.20, 0.12, 0.07), 9, True, 0.25)
    # wainscot rail and lower panels
    img = over(img, (0.14, 0.085, 0.05), cv.rect(0, 0.62, 1, 1))
    img = over(img, (0.30, 0.19, 0.10), cv.rect(0, 0.615, 1, 0.632, 1.5))
    for i in range(7):
        x0 = 0.02 + i * 0.142
        img = over(img, (0.17, 0.10, 0.06), cv.rrect(x0, 0.66, x0 + 0.12, 0.96, 6 * cv.s, 3) * 0.8)
    img = shelves(cv, img, 0.04, 0.42, 0.06, 0.60, 4, (0.24, 0.14, 0.08))
    img = shelves(cv, img, 0.80, 1.02, 0.02, 0.60, 4, (0.22, 0.13, 0.07))
    # a tall arched window glimpse (night: deep blue) between the cases
    win = cv.rrect(0.52, 0.06, 0.70, 0.56, 40 * cv.s, 2)
    sky = np.stack([0.06 + 0.04 * cv.y, 0.08 + 0.05 * cv.y, 0.16 + 0.06 * cv.y], -1)
    img = img * (1 - win[..., None]) + sky * win[..., None]
    mull = np.maximum(cv.rect(0.6075, 0.06, 0.6125, 0.56), cv.rect(0.52, 0.30, 0.70, 0.306))
    img = over(img, (0.10, 0.06, 0.04), mull * win)
    img = over(img, (0.18, 0.11, 0.06), np.clip(cv.rrect(0.512, 0.05, 0.708, 0.57, 44 * cv.s, 2) - win, 0, 1))
    # warm light: the candles at the left, a faint moon cool from the window
    light = 0.30 + 1.10 * cv.radial(0.22, 0.62, 0.42, 0.55, 1.5) + 0.25 * cv.radial(0.62, 0.30, 0.25, 0.4)
    img = img * light[..., None] * np.array([1.05, 0.92, 0.78], F32)
    img = finish(img, cv, 0.012, 0.55)
    bg = blur(img, 7.0 * cv.s)
    # mid: the writing desk at the left with candles, a book stack, an inkwell
    mid = np.zeros((h, w, 3), F32); ma = np.zeros((h, w), F32); glow = np.zeros((h, w), F32)
    desk = cv.rect(-0.02, 0.74, 0.46, 1.02, 2)
    mid = over(mid, (0.16, 0.09, 0.05), desk); ma = np.maximum(ma, desk)
    top = cv.rect(-0.02, 0.735, 0.46, 0.76, 1.5)
    mid = over(mid, (0.36, 0.22, 0.12), top)
    y = 0.735
    for (bx, bw_, bh_, col) in ((0.29, 0.11, 0.026, (0.40, 0.12, 0.08)), (0.297, 0.10, 0.024, (0.22, 0.26, 0.14)), (0.302, 0.09, 0.022, (0.52, 0.38, 0.17))):
        b = cv.rrect(bx, y - bh_, bx + bw_, y, 3 * cv.s, 1.5)
        mid = over(mid, col, b); ma = np.maximum(ma, b)
        pages = cv.rect(bx + bw_ * 0.97, y - bh_ * 0.8, bx + bw_ * 1.0, y - bh_ * 0.2)
        mid = over(mid, (0.85, 0.78, 0.60), pages * b)
        y -= bh_
    mid, ma = candle(cv, mid, ma, 0.12, 0.738, 0.11, 0.022, glow)
    mid, ma = candle(cv, mid, ma, 0.165, 0.738, 0.075, 0.018, glow)
    mid, ma = candle(cv, mid, ma, 0.215, 0.738, 0.14, 0.024, glow)
    ink = cv.ellipse(0.40, 0.722, 0.012, 0.016, 2)
    mid = over(mid, (0.05, 0.05, 0.07), ink); ma = np.maximum(ma, ink)
    lit = 0.55 + 0.9 * cv.radial(0.17, 0.66, 0.30, 0.25, 1.5)
    mid = np.clip(mid * lit[..., None] * np.array([1.08, 0.9, 0.72], F32), 0, 1)
    mid, ma = blur_rgba(mid, ma, 2.2 * cv.s)
    # candle glow is light, not a prop: added into the background and the mid layer's colour
    g = np.clip(glow, 0, 2)[..., None] * np.array([1.0, 0.62, 0.25], F32)
    bg = np.clip(bg + blur(g, 18 * cv.s) * 0.55, 0, 1)
    mid = np.clip(mid + blur(g, 6 * cv.s) * 0.35 * ma[..., None], 0, 1)
    # fg: the near desk edge the presenter sits behind (right side, out of focus), a warm rim on its edge
    fg = np.zeros((h, w, 3), F32)
    fa = cv.rect(0.43, 0.905, 1.05, 1.05, 3)
    fg = over(fg, (0.11, 0.065, 0.035), fa)
    edge = cv.rect(0.43, 0.905, 1.05, 0.918, 2)
    fg = over(fg, (0.42, 0.25, 0.12), edge * 0.9)
    fg = fg * (0.7 + 0.5 * cv.radial(0.3, 0.9, 0.6, 0.3))[..., None]
    fg, fa = blur_rgba(fg, fa, 4.0 * cv.s)
    return {"bg": bg, "mid": (mid, ma), "fg": (fg, fa),
            "meta": {"name": "Calm study", "light": {"dir": [-0.85, -0.25], "color": [1.0, 0.76, 0.5]}, "pos": "right",
                     "deskY": 0.905, "grain": 0.035, "flicker": 0.05, "mood": "warm candlelit study, night"}}


def library_window(w: int, h: int) -> Dict[str, object]:
    """Old library by a tall window: daylight from the right, shelves, light shafts and dust; presenter on the left third."""
    cv = Canvas(w, h, 2202)
    img = wood(cv, (0.34, 0.24, 0.15), 7, True, 0.15)
    img = shelves(cv, img, -0.02, 0.55, 0.0, 0.92, 5, (0.30, 0.19, 0.11), palette=BOOK_PALETTE)
    # window: tall, mullioned, bright sky with a hint of trees
    win = cv.rect(0.66, 0.03, 0.93, 0.86, 2)
    sky = np.stack([0.84 + 0.1 * (1 - cv.y), 0.90 + 0.07 * (1 - cv.y), 0.98 + 0.0 * cv.y], -1)
    trees = cv.noise(0.05, 0.05, 3)
    tm = np.clip((trees - 0.55) * 4, 0, 1) * np.clip((cv.y - 0.45) * 3, 0, 1)
    sky = sky * (1 - 0.35 * tm[..., None]) + np.array([0.45, 0.55, 0.40], F32) * 0.35 * tm[..., None]
    img = img * (1 - win[..., None]) + np.clip(sky, 0, 1) * win[..., None]
    for xm in (0.75, 0.84):
        img = over(img, (0.28, 0.20, 0.13), cv.rect(xm - 0.004, 0.03, xm + 0.004, 0.86) * win)
    for ym in (0.30, 0.58):
        img = over(img, (0.28, 0.20, 0.13), cv.rect(0.66, ym - 0.005, 0.93, ym + 0.005) * win)
    frame = np.clip(cv.rect(0.645, 0.015, 0.945, 0.875, 2) - win, 0, 1)
    img = over(img, (0.36, 0.25, 0.15), frame)
    sill = cv.rect(0.63, 0.86, 0.96, 0.89, 2)
    img = over(img, (0.55, 0.42, 0.28), sill)
    # light: daylight pours from the right, shafts falling to the left
    light = 0.42 + 0.85 * cv.radial(0.80, 0.45, 0.45, 0.7, 1.4)
    img = img * light[..., None] * np.array([0.98, 1.0, 1.03], F32)
    # god rays
    u = (cv.x - 0.80) * 0.8 + (cv.y - 0.2) * 0.6
    rays = (np.sin(u * 60) * 0.5 + 0.5) ** 6 * cv.radial(0.55, 0.55, 0.5, 0.6) * (cv.x < 0.68)
    img = img + blur(rays, 14 * cv.s)[..., None] * np.array([0.55, 0.52, 0.45], F32) * 0.55
    img = finish(img, cv, 0.010, 0.40)
    bg = blur(img, 6.0 * cv.s)
    # dust motes in the light
    r = np.random.default_rng(55)
    motes = np.zeros((h, w), F32)
    for _ in range(int(260 * cv.s)):
        mx, my = r.uniform(0.35, 0.8), r.uniform(0.1, 0.8)
        motes = np.maximum(motes, cv.radial(mx, my, r.uniform(0.6, 1.8) / w * 1080 / 1080 * 2.0, None, 2) * r.uniform(0.2, 0.7))
    bg = np.clip(bg + blur(motes, 1.0)[..., None] * 0.6 * rays.clip(0.15, 1)[..., None], 0, 1)
    # mid: a library ladder leaning on the shelves and a reading chair back
    mid = np.zeros((h, w, 3), F32); ma = np.zeros((h, w), F32)
    for xr in (0.47, 0.53):
        rail = cv.rect(xr, 0.05, xr + 0.009, 1.0, 1.5)
        mid = over(mid, (0.30, 0.19, 0.11), rail); ma = np.maximum(ma, rail)
    for k in range(9):
        yr = 0.12 + k * 0.1
        rung = cv.rect(0.47, yr, 0.539, yr + 0.010, 1.5)
        mid = over(mid, (0.36, 0.23, 0.13), rung); ma = np.maximum(ma, rung)
    lit = 0.55 + 0.8 * cv.radial(0.8, 0.45, 0.45, 0.7)
    mid = np.clip(mid * lit[..., None], 0, 1)
    mid, ma = blur_rgba(mid, ma, 2.5 * cv.s)
    # fg: an open book and the reading-table edge at the bottom right, out of focus
    fg = np.zeros((h, w, 3), F32)
    fa = cv.rect(0.48, 0.92, 1.05, 1.05, 3)
    fg = over(fg, (0.22, 0.14, 0.08), fa)
    fg = over(fg, (0.60, 0.46, 0.30), cv.rect(0.48, 0.92, 1.05, 0.932, 2) * 0.9)
    book = cv.rrect(0.70, 0.885, 0.88, 0.935, 6 * cv.s, 2)
    fg = over(fg, (0.70, 0.64, 0.54), book); fa = np.maximum(fa, book)
    fg = over(fg, (0.6, 0.55, 0.45), cv.rect(0.788, 0.885, 0.792, 0.935) * book)
    fg = fg * (0.65 + 0.55 * cv.radial(0.85, 0.85, 0.5, 0.4))[..., None]
    fg, fa = blur_rgba(fg, fa, 4.5 * cv.s)
    return {"bg": bg, "mid": (mid, ma), "fg": (fg, fa),
            "meta": {"name": "Library by window", "light": {"dir": [0.9, -0.35], "color": [0.92, 0.96, 1.0]}, "pos": "left",
                     "deskY": 0.92, "grain": 0.03, "flicker": 0.0, "mood": "old library, soft daylight from a tall window"}}


def modern_studio(w: int, h: int) -> Dict[str, object]:
    """Clean modern studio: a deep blue-grey wall, soft light panels, wooden acoustic slats with an LED strip, a plant;
    presenter on the right third behind a light desk."""
    cv = Canvas(w, h, 3303)
    base = np.stack([0.10 + 0.05 * cv.x, 0.14 + 0.05 * cv.x, 0.18 + 0.04 * (1 - cv.y)], -1)
    img = base * (1 + 0.04 * (cv.noise(0.3, 0.3, 2) - 0.5))[..., None]
    # acoustic slats on the left
    slats = cv.rect(0.03, 0.08, 0.36, 0.80)
    sx = ((cv.x - 0.03) * 70) % 1.0
    sl = np.clip(np.abs(sx - 0.5) * 2 - 0.25, 0, 1) * 0 + (sx < 0.62)
    img = over(img, (0.55, 0.38, 0.24), slats * sl * 0.92)
    img = over(img, (0.06, 0.06, 0.07), slats * (1 - sl) * 0.9)
    # LED strip under the slats + its wash on the wall
    led = cv.rect(0.03, 0.80, 0.36, 0.806, 1.5)
    img = over(img, (1.0, 0.78, 0.45), led)
    img = img + blur(led, 22 * cv.s)[..., None] * np.array([1.0, 0.62, 0.28], F32) * 2.2
    # two soft light panels on the right wall + a round accent light
    for (x0, x1) in ((0.56, 0.66), (0.86, 0.96)):
        p = cv.rrect(x0, 0.10, x1, 0.62, 14 * cv.s, 3)
        img = over(img, (0.70, 0.75, 0.80), p * 0.85)
        img = img + blur(p, 40 * cv.s)[..., None] * np.array([0.35, 0.40, 0.48], F32) * 0.6
    ring = np.clip(cv.ellipse(0.46, 0.30, 0.055, 0.098, 3) - cv.ellipse(0.46, 0.30, 0.047, 0.084, 3), 0, 1)
    img = over(img, (0.40, 0.85, 0.95), ring * 0.9)
    img = img + blur(ring, 25 * cv.s)[..., None] * np.array([0.2, 0.55, 0.65], F32) * 1.4
    # floor-ish lower wall darker, a shelf with objects
    img = img * (1 - 0.35 * np.clip((cv.y - 0.7) * 3, 0, 1))[..., None]
    img = over(img, (0.75, 0.72, 0.68), cv.rect(0.40, 0.56, 0.52, 0.572, 1.5))
    img = over(img, (0.92, 0.90, 0.86), cv.rrect(0.42, 0.50, 0.445, 0.56, 4 * cv.s))
    img = over(img, (0.20, 0.22, 0.26), cv.rrect(0.455, 0.47, 0.50, 0.56, 3 * cv.s))
    img = finish(img, cv, 0.008, 0.35)
    bg = blur(img, 6.5 * cv.s)
    # mid: a tall plant on the left
    mid = np.zeros((h, w, 3), F32); ma = np.zeros((h, w), F32)
    pot = cv.rrect(0.075, 0.80, 0.175, 0.98, 8 * cv.s, 2)
    mid = over(mid, (0.85, 0.84, 0.80), pot); ma = np.maximum(ma, pot)
    r = np.random.default_rng(77)
    for _ in range(26):
        ang = r.uniform(-2.6, -0.5)
        ln = r.uniform(0.16, 0.42)
        bx, by = 0.125, 0.80
        ex, ey = bx + math.cos(ang) * ln * 0.55, by + math.sin(ang) * ln
        mx, my = (bx + ex) / 2, (by + ey) / 2
        lw = r.uniform(0.012, 0.022)
        u = (cv.x - mx) * math.cos(ang) * 1.0 + (cv.y - my) * math.sin(ang)
        v = -(cv.x - mx) * math.sin(ang) + (cv.y - my) * math.cos(ang)
        L = math.hypot(ex - bx, ey - by) / 2
        leaf = np.clip(1 - (u / L) ** 2 - (v / (lw * (1 - (u / L) ** 2).clip(0.05, 1))) ** 2, 0, 1)
        leaf = np.clip(leaf * 6, 0, 1).astype(F32)
        g = r.uniform(0.6, 1.1)
        mid = over(mid, (0.12 * g, 0.32 * g, 0.16 * g), leaf); ma = np.maximum(ma, leaf)
    lit = 0.6 + 0.6 * cv.radial(0.3, 0.8, 0.4, 0.4)
    mid = np.clip(mid * lit[..., None], 0, 1)
    mid, ma = blur_rgba(mid, ma, 2.4 * cv.s)
    # fg: light oak desk edge across the bottom
    fg = np.zeros((h, w, 3), F32)
    fa = cv.rect(-0.05, 0.925, 1.05, 1.05, 3)
    fg = over(fg, (0.62, 0.50, 0.38), fa)
    fg = over(fg, (0.86, 0.78, 0.66), cv.rect(-0.05, 0.925, 1.05, 0.935, 2) * 0.9)
    fg = fg * (0.8 + 0.25 * cv.radial(0.6, 0.9, 0.6, 0.3))[..., None]
    fg, fa = blur_rgba(fg, fa, 4.0 * cv.s)
    return {"bg": bg, "mid": (mid, ma), "fg": (fg, fa),
            "meta": {"name": "Modern studio", "light": {"dir": [-0.5, -0.5], "color": [1.0, 0.98, 0.96]}, "pos": "right",
                     "deskY": 0.925, "grain": 0.015, "flicker": 0.0, "mood": "clean modern studio, soft panels"}}


def _backdrop(cv: Canvas, centre, edge, cx: float, cy: float, rx: float, ry: float, grain: float, floor: Optional[Tuple[float, float]] = None) -> np.ndarray:
    """A seamless studio backdrop: one smooth radial falloff from a lifted centre to darker edges, no props, no glow."""
    c, e = np.asarray(centre, F32), np.asarray(edge, F32)
    d = np.clip(np.sqrt(((cv.x - cx) / rx) ** 2 + ((cv.y - cy) / ry) ** 2), 0, 1.6)
    t = np.clip(d / 1.25, 0, 1) ** 1.6
    img = c[None, None, :] * (1 - t[..., None]) + e[None, None, :] * t[..., None]
    if floor:  # the paper sweep: the floor part a touch darker, blending in without a line
        y0, k = floor
        img = img * (1 - k * np.clip((cv.y - y0) / (1 - y0), 0, 1) ** 1.5)[..., None]
    # very light paper texture + fine grain (dithered: no banding in a smooth gradient)
    tex = cv.noise(0.08, 0.08, 3) - 0.5
    img = img * (1 + 0.012 * tex[..., None])
    g = np.random.default_rng(int(cv.rng.integers(1 << 30))).normal(0, grain, img.shape[:2]).astype(F32)
    return np.clip(img + g[..., None], 0, 1)


def black(w: int, h: int) -> Dict[str, object]:
    """Black: a clean deep near-black (never a crushed #000) with a very soft vignette — the presenter alone."""
    cv = Canvas(w, h, 4404)
    bg = _backdrop(cv, (0.052, 0.050, 0.050), (0.018, 0.017, 0.018), 0.5, 0.42, 0.75, 0.95, 0.004)
    z = np.zeros((h, w), F32)
    return {"bg": bg, "mid": None, "fg": None,
            "meta": {"name": "Black", "light": {"dir": [-0.55, -0.4], "color": [1.0, 0.97, 0.93]}, "pos": "center",
                     "deskY": 1.0, "grain": 0.008, "flicker": 0.0, "mood": "clean deep black, natural light", "_z": z.shape}}


def neutral(w: int, h: int) -> Dict[str, object]:
    """Neutral: a warm-grey / charcoal portrait-studio paper backdrop, lighter behind the head, soft floor sweep."""
    cv = Canvas(w, h, 5505)
    bg = _backdrop(cv, (0.335, 0.318, 0.298), (0.135, 0.128, 0.122), 0.5, 0.38, 0.62, 0.85, 0.006, floor=(0.78, 0.18))
    return {"bg": bg, "mid": None, "fg": None,
            "meta": {"name": "Neutral", "light": {"dir": [-0.55, -0.4], "color": [1.0, 0.97, 0.93]}, "pos": "center",
                     "deskY": 1.0, "grain": 0.012, "flicker": 0.0, "mood": "warm grey paper backdrop, portrait studio"}}


SETS: Dict[str, Callable[[int, int], Dict[str, object]]] = {
    "black": black, "neutral": neutral,
    "calm-study": calm_study, "library-window": library_window, "modern-studio": modern_studio}


def compose(layers: Dict[str, object]) -> np.ndarray:
    img = np.asarray(layers["bg"], F32)
    for k in ("mid", "fg"):
        if layers.get(k):
            rgb, a = layers[k]
            img = img * (1 - a[..., None]) + rgb * a[..., None]
    return img


def render(set_id: str, out_dir: Path = OUT_DIR, w: int = 1920, h: int = 1080) -> Path:
    from PIL import Image
    L = SETS[set_id](w, h)
    d = out_dir / set_id
    d.mkdir(parents=True, exist_ok=True)
    u8 = lambda x: (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)  # noqa: E731
    Image.fromarray(u8(L["bg"])).save(d / "bg.jpg", quality=95 if L.get("mid") is None else 92, subsampling=0, optimize=True)
    for k in ("mid", "fg"):
        if not L.get(k):
            (d / f"{k}.png").unlink(missing_ok=True)
            continue
        rgb, a = L[k]
        Image.fromarray(np.dstack([u8(rgb), u8(a)]), "RGBA").save(d / f"{k}.png", optimize=True)
    full = compose(L)
    Image.fromarray(u8(full)).resize((480, 270), Image.LANCZOS).save(d / "thumb.jpg", quality=88)
    meta = {k: v for k, v in L["meta"].items() if not k.startswith("_")}
    meta.update(id=set_id, size=[w, h], layers={k: f for k, f in (("bg", "bg.jpg"), ("mid", "mid.png"), ("fg", "fg.png")) if k == "bg" or L.get(k)},
                mean=[round(float(v), 4) for v in full.reshape(-1, 3).mean(0)],
                licence="Original procedural artwork (khordegir/presenter_sets.py), MIT — no third-party images")
    (d / "set.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    return d


def render_all(out_dir: Path = OUT_DIR, w: int = 1920, h: int = 1080) -> List[Path]:
    return [render(k, out_dir, w, h) for k in SETS]


def load_set(set_id: str, out_dir: Path = OUT_DIR) -> Dict[str, object]:
    """bg (H×W×3), mid / fg as (rgb, alpha), meta — float32 0..1, as the export compositor uses them."""
    from PIL import Image
    d = out_dir / set_id
    meta = json.loads((d / "set.json").read_text(encoding="utf-8"))
    bg = np.asarray(Image.open(d / "bg.jpg").convert("RGB"), F32) / 255
    out: Dict[str, object] = {"bg": bg, "meta": meta}
    for k in ("mid", "fg"):
        p = d / f"{k}.png"
        if p.is_file():
            a = np.asarray(Image.open(p).convert("RGBA"), F32) / 255
            out[k] = (a[..., :3], a[..., 3])
    return out


if __name__ == "__main__":  # pragma: no cover
    for p in render_all():
        print(p)
