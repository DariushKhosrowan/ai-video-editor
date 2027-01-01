"""Synthetic presenter footage with exact ground truth — for the cutout tests and the demo stills.

A person-like figure (head with a hair fringe of fine strands, neck, shoulders, a dark jacket with a **white shirt**
opening that is almost the wall's colour, skin with soft shading) in front of an **off-white wall** that has a
vignette, uneven light, sensor noise and a **soft cast shadow** of the person. Every frame comes with its true alpha,
the white-shirt region, and a simulated imperfect person mask like a small segmentation model gives (low resolution,
blurry, a little too big, jittering).
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, Iterator, Optional, Tuple

import numpy as np

F32 = np.float32
WALL = np.array([0.925, 0.915, 0.885], F32)      # warm off-white paint
SHIRT = np.array([0.95, 0.945, 0.93], F32)       # a white shirt — within a few % of the wall
JACKET = np.array([0.16, 0.18, 0.24], F32)
SKIN = np.array([0.80, 0.60, 0.48], F32)
HAIR = np.array([0.10, 0.075, 0.06], F32)


@dataclass
class Synth:
    w: int = 640
    h: int = 360
    seed: int = 7
    noise: float = 0.012          # sensor noise (σ, 0..1)
    shadow: float = 0.22          # how much the cast shadow darkens the wall
    shadow_dx: float = 0.07       # shadow offset (fraction of the width): the light is to the left
    motion: float = 1.0           # 0 = perfectly still subject (flicker test)
    strands: int = 26             # fine hair strands at the top / sides of the head
    # palette (class attributes so a subclass can dress the scene differently)
    WALL = WALL
    SHIRT = SHIRT
    JACKET = JACKET
    SKIN = SKIN
    HAIR = HAIR

    def __post_init__(self) -> None:
        self.rng = np.random.default_rng(self.seed)
        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(F32)
        self.xx, self.yy = xx, yy
        # the wall: vignette + a soft light falloff from the upper left + a faint large-scale unevenness
        xn, yn = xx / self.w - 0.5, yy / self.h - 0.5
        vig = 1.0 - 0.10 * (xn ** 2 + yn ** 2) * 2.2
        fall = 1.0 + 0.035 * (-xn - yn)
        lr = np.random.default_rng(self.seed + 1)
        blob = np.zeros_like(xx)
        for _ in range(5):
            cx, cy, s, a = lr.uniform(0, 1), lr.uniform(0, 1), lr.uniform(0.2, 0.5), lr.uniform(-0.012, 0.012)
            blob += a * np.exp(-((xx / self.w - cx) ** 2 + (yy / self.h - cy) ** 2) / (2 * s * s))
        self.wall = np.clip(self.WALL[None, None, :] * (vig * fall + blob)[..., None], 0, 1).astype(F32)
        sr = np.random.default_rng(self.seed + 2)
        self._strands = [(sr.uniform(-1.0, 1.0), sr.uniform(0.6, 1.25), sr.uniform(-0.5, 0.5), sr.uniform(0.6, 1.4))
                         for _ in range(self.strands)]

    # ------------------------------------------------------------------ geometry
    def _pose(self, t: float) -> Tuple[float, float, float]:
        m = self.motion
        cx = 0.5 + m * 0.05 * math.sin(t * 0.9) + m * 0.015 * math.sin(t * 2.3)
        cy = 0.0 + m * 0.010 * math.sin(t * 1.7)
        tilt = m * 0.05 * math.sin(t * 0.7)
        return cx, cy, tilt

    def _cov(self, d: np.ndarray, px: float = 1.0) -> np.ndarray:
        """Signed distance (pixels, negative inside) → anti-aliased coverage."""
        return np.clip(0.5 - d / px, 0.0, 1.0).astype(F32)

    def layers(self, t: float) -> Dict[str, np.ndarray]:
        w, h = self.w, self.h
        cx, cy, tilt = self._pose(t)
        X, Y = self.xx, self.yy
        s = h / 360.0
        hx, hy = cx * w, (0.30 + cy) * h           # head centre
        rx, ry = 52 * s, 66 * s
        ct, st = math.cos(tilt), math.sin(tilt)
        u, v = ((X - hx) * ct + (Y - hy) * st), (-(X - hx) * st + (Y - hy) * ct)
        d_head = (np.sqrt((u / rx) ** 2 + (v / ry) ** 2) - 1.0) * min(rx, ry)
        # neck
        nx = hx + st * 40 * s
        d_neck = np.maximum(np.abs(X - nx) - 22 * s, np.maximum((hy + 40 * s) - Y, Y - (hy + 105 * s)))
        # shoulders/torso: a wide rounded shape from y≈0.55h to the bottom
        top = hy + 88 * s
        sx = 150 * s
        d_tor = np.maximum(((np.abs(X - cx * w) / sx) ** 2.2 + (np.maximum(0, top + 60 * s - Y) / (60 * s)) ** 2) ** (1 / 2.2) - 1.0, top - Y) * 60 * s
        d_tor = np.where(Y > top + 60 * s, np.abs(X - cx * w) - sx - (Y - top - 60 * s) * 0.18, d_tor)
        body = np.maximum(np.maximum(self._cov(d_head), self._cov(d_neck)), self._cov(d_tor))
        # hair: the upper part of the head + a fringe of strands with partial coverage
        hair_cap = self._cov(d_head - 6 * s) * (v < -ry * 0.25)
        hair = np.maximum(hair_cap, self._cov(d_head) * (v < -ry * 0.35))
        strands = np.zeros_like(X)
        for (ang, ln, curl, wid) in self._strands:
            a0 = -math.pi / 2 + ang * 1.25
            bx0, by0 = math.cos(a0) * rx * 0.95, math.sin(a0) * ry * 0.95
            L = ln * 18 * s
            for k in range(6):
                f = k / 5.0
                px = bx0 + math.cos(a0 + curl * f) * L * f
                py = by0 + math.sin(a0 + curl * f) * L * f
                gx, gy = hx + px * ct - py * st, hy + px * st + py * ct
                d = np.sqrt((X - gx) ** 2 + (Y - gy) ** 2)
                strands = np.maximum(strands, np.clip(1.0 - d / (0.9 * wid * s), 0, 1) * 0.55 * (1 - 0.6 * f))
        alpha = np.clip(np.maximum(body, strands), 0, 1).astype(F32)
        hair_a = np.maximum(hair, strands)
        # white shirt: a V opening in the jacket below the neck
        vx = np.abs(X - nx)
        shirt = ((Y > top - 4 * s) & (vx < (Y - (top - 10 * s)) * 0.55 + 6 * s) & (vx < 46 * s) & (Y < top + 190 * s)).astype(F32) * self._cov(d_tor)
        skin = np.maximum(self._cov(d_head), self._cov(d_neck)) * (1 - shirt)
        # colours: jacket by default, then shirt, skin, hair; soft key light from the left
        shade = np.clip(1.0 + 0.18 * (-(X - hx) / (rx * 3)) - 0.05 * ((Y - hy) / (ry * 4)), 0.75, 1.15)[..., None]
        fg = np.broadcast_to(self.JACKET, alpha.shape + (3,)).copy()
        fg = fg * (1 - shirt[..., None]) + self.SHIRT * shirt[..., None]
        skin_m = np.clip(skin - hair_a, 0, 1)[..., None]
        fg = fg * (1 - skin_m) + self.SKIN * skin_m * shade
        fg = fg * (1 - hair_a[..., None]) + self.HAIR * hair_a[..., None]
        # shirt folds: a faint darker crease so it is not a flat patch
        crease = 0.985 - 0.02 * np.exp(-((X - nx) ** 2) / (2 * (5 * s) ** 2))
        fg = np.where(shirt[..., None] > 0, fg * crease[..., None], fg)
        return {"alpha": alpha, "fg": np.clip(fg, 0, 1).astype(F32), "shirt": shirt > 0.5, "hair": hair_a > 0.2}

    def shadow_map(self, alpha: np.ndarray) -> np.ndarray:
        from .matting import gauss
        dx = int(round(self.shadow_dx * self.w))
        sh = np.zeros_like(alpha)
        sh[:, dx:] = alpha[:, :-dx] if dx > 0 else alpha
        sh = gauss(sh, self.w / 70.0)
        return (1.0 - self.shadow * sh).astype(F32)

    def frame(self, t: float, rng: Optional[np.random.Generator] = None) -> Dict[str, np.ndarray]:
        L = self.layers(t)
        a = L["alpha"][..., None]
        wall = self.wall * self.shadow_map(L["alpha"])[..., None]
        img = L["fg"] * a + wall * (1 - a)
        r = rng or self.rng
        img = img + r.normal(0, self.noise, img.shape).astype(F32) * (0.6 + 0.4 * img)
        L["image"] = np.clip(img, 0, 1).astype(F32)
        L["seg"] = self.fake_segmentation(L["alpha"], t)
        return L

    def plate(self, n: int = 12) -> np.ndarray:
        """The empty wall as Calibrate wall would average it (no person, no shadow)."""
        r = np.random.default_rng(self.seed + 99)
        frames = [np.clip(self.wall + r.normal(0, self.noise, self.wall.shape).astype(F32) * (0.6 + 0.4 * self.wall), 0, 1) for _ in range(n)]
        from .matting import clean_plate
        return clean_plate(frames)

    def fake_segmentation(self, alpha: np.ndarray, t: float, size: Tuple[int, int] = (256, 144)) -> np.ndarray:
        """What a small selfie-segmentation model returns: 256×144, soft, ~2 px (model pixels) too big, a frame-to-frame
        jitter of its edge, no fine hair."""
        from .matting import resize, gauss, grey_dilate
        small = resize(alpha, *size)
        small = (small > 0.35).astype(F32)
        small = grey_dilate(small, 1)
        small = gauss(small, 1.6 + 0.35 * math.sin(t * 5.1))
        return np.clip(small * (1.0 + 0.05 * math.sin(t * 3.3)), 0, 1).astype(F32)

    def frames(self, n: int, fps: float = 30.0) -> Iterator[Dict[str, np.ndarray]]:
        for i in range(n):
            yield self.frame(i / fps)


@dataclass
class DarkRoomSynth(Synth):
    """The phone lamp switched off: a **dark room** (charcoal wall, a bookshelf with dark books, a sofa back, a faint
    lamp glow far away), the presenter lit only by the monitor in front (a dim, cool face), a **dark hoodie and dark
    hair** that are a few code values from the shelf behind them, **ISO noise** (luma + chroma, stronger in the
    shadows), and the camera's **auto exposure / white balance drifting** when he sits down. Exact ground truth."""
    noise: float = 0.028          # high-ISO sensor noise (σ at mid grey)
    shadow: float = 0.06          # the monitor is in front: hardly any cast shadow
    exposure_drift: float = 0.18  # ± auto exposure swing over the clip (fraction)
    wb_drift: float = 0.06        # ± auto white balance swing (red vs blue)
    noise_corr: float = 0.0       # > 0: spatially correlated noise like a real webcam (demosaic + denoise + compression), px
    WALL = np.array([0.085, 0.080, 0.078], F32)
    SHIRT = np.array([0.20, 0.20, 0.215], F32)     # a dark grey tee under the hoodie
    JACKET = np.array([0.055, 0.058, 0.066], F32)  # black hoodie — almost the shelf's colour
    SKIN = np.array([0.36, 0.30, 0.29], F32)       # monitor-lit: dim and a little cool
    HAIR = np.array([0.035, 0.030, 0.028], F32)

    def __post_init__(self) -> None:
        super().__post_init__()
        X, Y, w, h = self.xx, self.yy, self.w, self.h
        room = self.wall.copy()
        # a bookshelf on the left third: dark wood frame, rows of books in muted dark colours
        lr = np.random.default_rng(self.seed + 5)
        shelf = (X < 0.30 * w) & (Y > 0.08 * h)
        room[shelf] = np.array([0.050, 0.040, 0.032], F32)
        for row in range(5):
            y0 = (0.12 + row * 0.17) * h
            x = 0.02 * w
            while x < 0.28 * w:
                bw = lr.uniform(0.010, 0.025) * w
                col = np.array([lr.uniform(0.03, 0.14), lr.uniform(0.03, 0.11), lr.uniform(0.03, 0.12)], F32)
                m = (X >= x) & (X < x + bw) & (Y >= y0) & (Y < y0 + lr.uniform(0.10, 0.14) * h)
                room[m] = col
                x += bw + 1
        # a sofa back across the bottom right, very dark fabric
        sofa = (Y > 0.78 * h) & (X > 0.55 * w)
        room[sofa] = np.array([0.045, 0.042, 0.050], F32)
        # a faint warm lamp glow in the far right corner and the window's last light top right
        glow = np.exp(-(((X / w - 0.93) ** 2) / 0.004 + ((Y / h - 0.35) ** 2) / 0.02))[..., None]
        room = room + glow * np.array([0.30, 0.20, 0.10], F32)
        self.wall = np.clip(room, 0, 1).astype(F32)

    def _noise(self, r: np.random.Generator, shape) -> np.ndarray:
        """Unit-σ sensor noise; with ``noise_corr`` blurred (then renormalised) — neighbouring pixels share their noise."""
        n = r.normal(0, 1, shape).astype(F32)
        if self.noise_corr > 0:
            from .matting import gauss
            n = gauss(n, self.noise_corr)
            n = n / max(1e-6, float(n.std()))
        return n

    def _cam(self, t: float) -> np.ndarray:
        """Auto exposure + white balance at time t: per-channel gains (the drift starts once he is in the picture)."""
        e = 1.0 + self.exposure_drift * math.sin(t * 0.8)
        wb = self.wb_drift * math.sin(t * 0.5 + 1.0)
        return np.array([e * (1 + wb), e, e * (1 - wb)], F32)

    def frame(self, t: float, rng: Optional[np.random.Generator] = None) -> Dict[str, np.ndarray]:
        L = self.layers(t)
        a = L["alpha"][..., None]
        # the monitor light falls on him from the front: a cool, soft wash, brighter on the face than the body
        lit = np.clip(1.15 - 0.6 * (self.yy / self.h), 0.55, 1.15)[..., None]
        fg = L["fg"] * lit * np.array([0.96, 1.0, 1.08], F32)
        wall = self.wall * self.shadow_map(L["alpha"])[..., None]
        img = (fg * a + wall * (1 - a)) * self._cam(t)
        r = rng or self.rng
        y = img.mean(-1, keepdims=True)
        sig = self.noise * (0.35 + np.sqrt(np.clip(y, 0, 1)))          # shot noise: √signal, plus a read-noise floor
        img = img + self._noise(r, img.shape[:2] + (1,)) * sig + self._noise(r, img.shape) * sig * 0.6
        L["image"] = np.clip(img, 0, 1).astype(F32)
        L["seg"] = self.fake_segmentation(L["alpha"], t, dark=True)
        return L

    def plate(self, n: int = 24) -> np.ndarray:
        return self.plate_frames(n)[0]

    def plate_frames(self, n: int = 24) -> Tuple[np.ndarray, list]:
        """Calibrate room: n noisy frames of the empty room at the camera's exposure before he sat down."""
        r = np.random.default_rng(self.seed + 99)
        cam = self._cam(-math.pi / 1.6)   # the exposure while the room was empty (brighter than when he is in)
        out = []
        for _ in range(n):
            img = self.wall * cam
            y = img.mean(-1, keepdims=True)
            sig = self.noise * (0.35 + np.sqrt(np.clip(y, 0, 1)))
            img = img + self._noise(r, img.shape[:2] + (1,)) * sig + self._noise(r, img.shape) * sig * 0.6
            out.append(np.clip(img, 0, 1).astype(F32))
        from .matting import clean_plate
        return clean_plate(out), out

    def fake_segmentation(self, alpha: np.ndarray, t: float, size: Tuple[int, int] = (256, 144), dark: bool = False) -> np.ndarray:
        """In the dark the small model is less sure: softer edges, and it shaves a little off the dark shoulders."""
        m = super().fake_segmentation(alpha, t, size)
        if dark:
            from .matting import gauss
            yy = np.linspace(0, 1, size[1], dtype=F32)[:, None]
            m = gauss(m, 1.2) * np.clip(1.08 - 0.25 * np.clip(yy - 0.6, 0, 1) * 2.5, 0.6, 1.0)
        return np.clip(m, 0, 1).astype(F32)


def person_like_rgba(w: int = 1280, h: int = 720, t: float = 1.0, seed: int = 7) -> Tuple[np.ndarray, np.ndarray]:
    """(image, alpha) of one synthetic frame — the demo stills use it when no real recording is around."""
    s = Synth(w=w, h=h, seed=seed)
    f = s.frame(t)
    return f["image"], f["alpha"]


@dataclass
class LampRoomSynth(DarkRoomSynth):
    """"Dark room + lamp" (docs/CAMERA-SETTINGS-PLAN.md phase 4b): the owner zoomed in with a **desk lamp on him**
    (warm, 45° from the left, a little above eye level), the rest of the room dark and dim — **no white wall, no
    calibration**. A **dark sweater and dark hair** a few code values from the dark room, a **lit lampshade** in the
    background (bright, but not him), ISO noise, a gently drifting auto exposure. Exact ground truth."""
    noise: float = 0.024
    exposure_drift: float = 0.08
    wb_drift: float = 0.03
    JACKET = np.array([0.045, 0.042, 0.048], F32)  # a dark sweater — the room's own level
    SHIRT = np.array([0.07, 0.065, 0.07], F32)
    SKIN = np.array([0.62, 0.48, 0.40], F32)       # lamp-lit skin (the lamp is the key light)
    HAIR = np.array([0.030, 0.026, 0.024], F32)

    def __post_init__(self) -> None:
        super().__post_init__()
        X, Y, w, h = self.xx, self.yy, self.w, self.h
        room = self.wall * 0.55                         # dimmer than the monitor-lit room
        # a lit lampshade top right (a practical in the background — bright, and not him)
        shade = ((X / w - 0.86) / 0.05) ** 2 + ((Y / h - 0.22) / 0.07) ** 2 < 1
        room[shade] = np.array([0.78, 0.62, 0.38], F32)
        halo = np.exp(-(((X / w - 0.86) ** 2) / 0.006 + ((Y / h - 0.24) ** 2) / 0.012))[..., None]
        room = room + halo * np.array([0.18, 0.12, 0.06], F32)
        self.wall = np.clip(room, 0, 1).astype(F32)

    def frame(self, t: float, rng: Optional[np.random.Generator] = None) -> Dict[str, np.ndarray]:
        L = self.layers(t)
        a = L["alpha"][..., None]
        # the lamp: warm, from the upper left, falling off across him (face bright, the sweater low in the frame dim)
        d = np.sqrt(((self.xx - 0.30 * self.w) / self.w) ** 2 + ((self.yy - 0.10 * self.h) / self.h) ** 2)
        lit = np.clip(1.25 - 1.3 * d, 0.35, 1.2)[..., None] * np.array([1.05, 1.0, 0.9], F32)
        fg = L["fg"] * lit
        img = (fg * a + self.wall * (1 - a)) * self._cam(t)
        r = rng or self.rng
        y = img.mean(-1, keepdims=True)
        sig = self.noise * (0.35 + np.sqrt(np.clip(y, 0, 1)))
        img = img + self._noise(r, img.shape[:2] + (1,)) * sig + self._noise(r, img.shape) * sig * 0.6
        L["image"] = np.clip(img, 0, 1).astype(F32)
        L["seg"] = self.fake_segmentation(L["alpha"], t, dark=True)
        return L

    def fake_segmentation(self, alpha: np.ndarray, t: float, size: Tuple[int, int] = (256, 144), dark: bool = False) -> np.ndarray:
        """The small person model on a dark, lamp-lit frame: unsure on the dark sweater (0.6–0.7), a soft spill onto the
        dark room round his shoulders (0.3–0.55), and a false guess on the bright lampshade in the background."""
        from .matting import gauss, resize
        m = Synth.fake_segmentation(self, alpha, t, size)
        mw, mh = size
        yy, xx = np.mgrid[0:mh, 0:mw].astype(F32)
        L = self.layers(t)
        fgl = resize((L["fg"] @ np.array([0.299, 0.587, 0.114], F32)).astype(F32), mw, mh)
        dark_me = (fgl < 0.12) & (m > 0.5)
        m = np.where(dark_me, m * 0.68, m)                                   # unsure on the dark sweater
        spill = np.clip(gauss((m > 0.3).astype(F32), 3.0) * 1.1, 0, 1) * (yy > 0.45 * mh)
        m = np.maximum(m, spill * 0.55)                                      # spill onto the dark room at the shoulders
        lamp = np.exp(-(((xx / mw - 0.86) ** 2) / 0.003 + ((yy / mh - 0.22) ** 2) / 0.006))
        m = np.maximum(m, lamp * 0.62)                                       # the lampshade "looks like a head"
        return np.clip(m, 0, 1).astype(F32)
