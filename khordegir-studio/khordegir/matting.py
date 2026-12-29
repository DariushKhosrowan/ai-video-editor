"""White-wall presenter matting (numpy) — the export path of Presenter Studio; the live WebGL2 engine
(``live_ui/presenter/cutout-gl.js``) runs the same steps on the GPU.

Steps, per frame (all images float32 0..1, H×W×3; alphas H×W):

1. **wall key** against a clean plate of the empty wall (``Calibrate wall``) — or a smooth wall model fitted from the
   frame's border when there is no plate. Chroma is compared *normalised by luma*, so a shadow (the same wall, only
   darker) keys out as wall, while hair / a dark jacket (much darker than any shadow) stay.
2. **fusion** with a person mask (MediaPipe live, MODNet on export): the mask *adds* what the key cannot see (a white
   shirt on a white wall) and *gates* what the key wrongly keeps far away from the person (marks on the wall, a deep
   shadow). Edges still come from the key where the key is sure.
3. **refine**: guided filter (He et al. 2010) snaps the alpha to the picture's edges; choke + feather.
4. **temporal**: motion-adaptive smoothing with the previous alpha — still parts do not flicker, moving parts do not ghost.
5. **de-halo**: the wall colour is un-mixed out of the semi-transparent edge pixels, so no white fringe on a dark set.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Optional, Tuple

import numpy as np

F32 = np.float32


@dataclass
class KeyParams:
    chroma: float = 0.050    # chroma distance (wall units) where the key starts to see the person
    luma: float = 0.30       # brightness difference (fraction of the wall) that is surely the person
    shadow: float = 0.62     # a pixel darker than this fraction of the wall is the person, lighter is a shadow on the wall
    softness: float = 0.06   # width of the key's soft ramps
    choke: float = 0.04      # pull the edge in a little (0..0.2)
    feather: float = 1.2     # edge softness in pixels at 720p
    temporal: float = 0.55   # how much a still edge leans on the previous frame (0 = off)
    despill: float = 0.85    # how much of the wall colour is removed from edge pixels
    seg_trust: float = 0.85  # how much the person mask may fill holes (white shirt)
    guided_radius: int = 0   # 0 = auto (≈ 1/160 of the width)
    guided_eps: float = 2e-3
    alpha_gamma: float = 1.0  # > 1 thins the semi-transparent rim (Black / Neutral: no white-wall residue on a dark backdrop)

    @classmethod
    def from_look(cls, look: Optional[Dict[str, Any]]) -> "KeyParams":
        k = dict((look or {}).get("key") or {})
        ren = {"segTrust": "seg_trust", "alphaGamma": "alpha_gamma"}
        kw = {ren.get(a, a): float(v) for a, v in k.items() if ren.get(a, a) in cls.__dataclass_fields__}
        return cls(**kw)


def smoothstep(e0: float, e1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - e0) / (e1 - e0 + 1e-12), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def luma(img: np.ndarray) -> np.ndarray:
    return (0.299 * img[..., 0] + 0.587 * img[..., 1] + 0.114 * img[..., 2]).astype(F32)


def _chroma_n(img: np.ndarray, y: np.ndarray) -> np.ndarray:
    cb = (img[..., 2] - y) * 0.564
    cr = (img[..., 0] - y) * 0.713
    d = np.maximum(y, 0.06)
    return np.stack([cb / d, cr / d], axis=-1)


# ---------------------------------------------------------------------------------------------------- filters
def box(img: np.ndarray, r: int) -> np.ndarray:
    """Mean over a (2r+1)² window, edge-normalised (cumulative sums, O(1) per pixel)."""
    if r <= 0:
        return img.astype(F32, copy=True)
    a = img.astype(np.float64)
    pad = [(r + 1, r), (r + 1, r)] + [(0, 0)] * (a.ndim - 2)
    c = np.pad(a, pad, mode="edge").cumsum(0).cumsum(1)
    s = c[2 * r + 1:, 2 * r + 1:] - c[:-2 * r - 1, 2 * r + 1:] - c[2 * r + 1:, :-2 * r - 1] + c[:-2 * r - 1, :-2 * r - 1]
    return (s / float((2 * r + 1) ** 2)).astype(F32)


def gauss(img: np.ndarray, sigma: float) -> np.ndarray:
    if sigma <= 0.05:
        return img.astype(F32, copy=True)
    r = max(1, int(round(sigma * 3)))
    x = np.arange(-r, r + 1, dtype=F32)
    k = np.exp(-0.5 * (x / sigma) ** 2)
    k /= k.sum()
    a = img.astype(F32)
    p = np.pad(a, [(r, r), (0, 0)] + [(0, 0)] * (a.ndim - 2), mode="edge")
    a = sum(k[i] * p[i:i + a.shape[0]] for i in range(2 * r + 1))
    p = np.pad(a, [(0, 0), (r, r)] + [(0, 0)] * (a.ndim - 2), mode="edge")
    return sum(k[i] * p[:, i:i + a.shape[1]] for i in range(2 * r + 1)).astype(F32)


def grey_erode(a: np.ndarray, r: int) -> np.ndarray:
    if r <= 0:
        return a
    out = a.copy()
    for ax in (0, 1):
        p = np.pad(out, [(r, r) if i == ax else (0, 0) for i in range(2)], mode="edge")
        out = np.min(np.stack([np.take(p, range(i, i + a.shape[ax]), axis=ax) for i in range(2 * r + 1)]), axis=0)
    return out


def grey_dilate(a: np.ndarray, r: int) -> np.ndarray:
    return 1.0 - grey_erode(1.0 - a, r)


def resize(img: np.ndarray, w: int, h: int) -> np.ndarray:
    """Bilinear resize (align-corners false), any channel count."""
    a = img.astype(F32)
    H, W = a.shape[:2]
    if (W, H) == (w, h):
        return a.copy()
    ys = (np.arange(h, dtype=F32) + 0.5) * H / h - 0.5
    xs = (np.arange(w, dtype=F32) + 0.5) * W / w - 0.5
    y0 = np.clip(np.floor(ys).astype(int), 0, H - 1); y1 = np.clip(y0 + 1, 0, H - 1)
    x0 = np.clip(np.floor(xs).astype(int), 0, W - 1); x1 = np.clip(x0 + 1, 0, W - 1)
    wy = np.clip(ys - y0, 0, 1)[:, None]; wx = np.clip(xs - x0, 0, 1)[None, :]
    if a.ndim == 3:
        wy, wx = wy[..., None], wx[..., None]
    top = a[y0][:, x0] * (1 - wx) + a[y0][:, x1] * wx
    bot = a[y1][:, x0] * (1 - wx) + a[y1][:, x1] * wx
    return (top * (1 - wy) + bot * wy).astype(F32)


def guided_filter(guide: np.ndarray, src: np.ndarray, r: int, eps: float) -> np.ndarray:
    """Grey-guide guided filter (He, Sun, Tang 2010)."""
    I = guide.astype(F32); p = src.astype(F32)
    mI, mp = box(I, r), box(p, r)
    cov = box(I * p, r) - mI * mp
    var = box(I * I, r) - mI * mI
    a = cov / (var + eps)
    b = mp - a * mI
    return box(a, r) * I + box(b, r)


# ---------------------------------------------------------------------------------------------------- wall
def wall_model(frame: np.ndarray, border: float = 0.08, grid: int = 6) -> np.ndarray:
    """A smooth wall estimate when there is no clean plate: the frame's left/right/top border strips (where the person
    rarely is) fitted with a low-order surface. Good enough for an evenly lit wall; Calibrate wall is better."""
    h, w = frame.shape[:2]
    small = resize(frame, 64, 36)
    m = np.zeros((36, 64), bool)
    bx, by = max(1, int(64 * border * 2)), max(1, int(36 * border * 2))
    m[:, :bx] = True; m[:, -bx:] = True; m[:by, :] = True
    yy, xx = np.mgrid[0:36, 0:64].astype(F32)
    xn, yn = xx / 63 - 0.5, yy / 35 - 0.5
    A = np.stack([np.ones_like(xn), xn, yn, xn * xn, yn * yn, xn * yn], -1)
    out = np.empty((36, 64, 3), F32)
    for c in range(3):
        coef, *_ = np.linalg.lstsq(A[m], small[..., c][m], rcond=None)
        out[..., c] = A @ coef
    return resize(np.clip(out, 0, 1), w, h)


def clean_plate(frames) -> np.ndarray:
    """Calibrate wall: the median of a few frames of the empty wall (noise drops, a passing flicker is ignored)."""
    st = np.stack([np.asarray(f, F32) for f in frames])
    return np.median(st, axis=0).astype(F32)


def wall_key(frame: np.ndarray, plate: np.ndarray, p: KeyParams, strong_out: Optional[list] = None) -> np.ndarray:
    yf, yp = luma(frame), np.maximum(luma(plate), 0.02)
    cn = _chroma_n(frame, yf) - _chroma_n(plate, yp)
    dc = np.sqrt((cn ** 2).sum(-1)) * yp * np.clip(yf / 0.25, 0, 1)  # chroma means little in near-black pixels
    ratio = yf / yp
    s_chroma = smoothstep(p.chroma * 0.6, p.chroma * 1.6, dc)
    s_dark = 1.0 - smoothstep(p.shadow - p.softness, p.shadow + p.softness, ratio)
    s_bright = smoothstep(1.0 + p.luma * 0.25, 1.0 + p.luma * 0.6, ratio)
    if strong_out is not None:  # clearly not the wall: much darker than any shadow, or strongly coloured
        strong_out.append((ratio < 0.45) | (dc > p.chroma * 3.0))
    return np.maximum(np.maximum(s_chroma, s_dark), s_bright).astype(F32)


def fuse(key: np.ndarray, seg: Optional[np.ndarray], p: KeyParams) -> np.ndarray:
    """Key + person mask. ``seg`` is a 0..1 mask at any resolution (upsampled here)."""
    return fuse_parts(key, seg, p)[0]


def fuse_parts(key: np.ndarray, seg: Optional[np.ndarray], p: KeyParams, strong: Optional[np.ndarray] = None) -> Tuple[np.ndarray, np.ndarray]:
    """(fused alpha, where the alpha came from the mask rather than the key — 0..1). ``strong``: the pixels that are
    clearly not the wall (wall_key's strong_out) — the mask may gate only when it covers most of them."""
    if seg is None:
        return key, np.zeros_like(key)
    h, w = key.shape
    s = resize(seg, w, h) if seg.shape != key.shape else seg.astype(F32)
    rr = max(1, w // 160)
    gate = smoothstep(0.04, 0.30, grey_dilate(s, rr * 3))             # nothing survives far from the person
    # …but only when the mask agrees with the key: a model that found just a head (a cartoon, a turned back) must
    # not cut the rest away — then it only fills holes (same rule as cutout-gl.js)
    kc = strong if strong is not None else key > 0.5
    agree = float((kc & (s > 0.35)).sum() / kc.sum()) if kc.sum() > 50 else 1.0
    if agree < 0.6:
        gate = np.ones_like(gate)
    t = float(np.clip(p.seg_trust, 0.0, 1.0))                         # more trust = the mask fills holes sooner
    core = smoothstep(0.92 - 0.40 * t, 1.0 - 0.12 * t, grey_erode(s, rr))  # a little inside the mask's soft edge
    kg = key * gate
    return np.maximum(kg, core).astype(F32), np.clip(core - kg, 0.0, 1.0).astype(F32)


def fuse_model(key: np.ndarray, mat: np.ndarray, p: KeyParams, has_plate: bool) -> Tuple[np.ndarray, np.ndarray]:
    """Export: a full-resolution soft matte from a matting model (MODNet) is the base — it already knows hair, a white
    shirt and shadows. With a calibrated wall the key, which is pixel-exact on a white wall, sharpens the edge band."""
    h, w = key.shape
    m = resize(mat, w, h) if mat.shape != key.shape else mat.astype(F32)
    band = grey_dilate(((m > 0.04) & (m < 0.96)).astype(F32), max(1, w // 320))
    wk = (0.55 if has_plate else 0.0) * band
    gate = smoothstep(0.02, 0.30, grey_dilate(m, max(1, w // 160)))
    a = m * (1 - wk) + (key * gate) * wk
    return np.clip(a, 0, 1).astype(F32), (band * 0.5).astype(F32)


# ---------------------------------------------------------------------------------------------------- engine
@dataclass
class Matter:
    """Stateful per-take matting (keeps the previous frame for temporal smoothing)."""
    params: KeyParams = field(default_factory=KeyParams)
    plate: Optional[np.ndarray] = None
    prev_alpha: Optional[np.ndarray] = None
    prev_luma: Optional[np.ndarray] = None

    def reset(self) -> None:
        self.prev_alpha = self.prev_luma = None

    def alpha(self, frame: np.ndarray, seg: Optional[np.ndarray] = None, model: bool = False) -> np.ndarray:
        """``seg``: a person mask (live model, low-res) or, with ``model=True``, a full-resolution matte (MODNet)."""
        p = self.params
        f = frame.astype(F32)
        h, w = f.shape[:2]
        plate = self.plate if self.plate is not None and self.plate.shape == f.shape else None
        if plate is None:
            plate = wall_model(f)
            self.plate = plate
            self.auto_plate = True
        if getattr(self, "auto_plate", False) and seg is not None:
            # no Calibrate wall: the wall teaches itself — every pixel the person mask is sure is wall updates the plate
            sm = resize(seg, w, h) if seg.shape != (h, w) else seg
            sure = (grey_dilate(sm, max(2, w // 80)) < 0.05)[..., None]
            k = 0.5 if self.prev_alpha is None else 0.08
            self.plate = plate = np.where(sure, plate + (f - plate) * k, plate).astype(F32)
        strong: list = []
        key = wall_key(f, plate, p, strong)
        if model and seg is not None:
            a, from_mask = fuse_model(key, seg, p, not getattr(self, "auto_plate", False))
        else:
            a, from_mask = fuse_parts(key, seg, p, strong[0])
        # refine: where the alpha came from the (blurry, low-res) mask, snap it to the picture's edges with a guided
        # filter; where the key decided, its edge already follows the picture and stays as it is
        y = luma(f)
        r = p.guided_radius or max(2, w // 160)
        if from_mask.any():
            wgt = np.clip(gauss(from_mask, r) * 2.0, 0, 1)
            a = a * (1 - wgt) + np.clip(guided_filter(y, a, r, p.guided_eps), 0, 1) * wgt
        if p.choke > 0:
            a = np.clip((a - p.choke) / max(1e-3, 1 - 2 * p.choke), 0, 1)
        a = gauss(a, p.feather * w / 1280.0)
        a = np.where(a < 0.015, 0.0, np.where(a > 0.985, 1.0, a)).astype(F32)
        # temporal: lean on the last frame where the picture did not move
        if p.temporal > 0 and self.prev_alpha is not None and self.prev_alpha.shape == a.shape:
            motion = smoothstep(0.015, 0.06, gauss(np.abs(y - self.prev_luma), 1.5 * w / 1280.0))
            k = (1.0 - p.temporal) + p.temporal * motion
            a = self.prev_alpha + k * (a - self.prev_alpha)
        self.prev_alpha, self.prev_luma = a, y
        return a.astype(F32)

    def foreground(self, frame: np.ndarray, alpha: np.ndarray) -> np.ndarray:
        """De-halo: un-mix the wall colour from the edge pixels: F = (I − (1−α)·wall) / α (see :func:`unmix_edges`)."""
        f = frame.astype(F32)
        plate = self.plate if self.plate is not None else wall_model(f)
        return unmix_edges(f, alpha, plate, self.params.despill)


def unmix_edges(f: np.ndarray, alpha: np.ndarray, plate: np.ndarray, k: float = 1.0) -> np.ndarray:
    """Edge colours with the wall taken out. Where the un-mix leaves the colour range (the matte edge sits a little inside
    dark hair → a black ring; a little outside → a white fringe) or α is too small to divide by, the colour comes from
    the person's own confident interior pushed outward instead (a blurred, normalised fg colour estimate)."""
    a = np.clip(alpha, 0, 1).astype(F32)
    A = a[..., None]
    raw = (f - (1 - A) * plate) / np.maximum(A, 0.08)
    edge = ((a > 0.002) & (a < 0.985))
    if not edge.any():
        return f
    excess = np.maximum(np.maximum(-raw, raw - 1), 0).max(-1)
    h, w = a.shape
    sw, sh = max(8, w // 4), max(8, h // 4)
    core = resize((a > 0.9).astype(F32), sw, sh)
    sig = max(1.5, sw / 160)
    fs = resize(f, sw, sh) * core[..., None]
    num, den = gauss(fs, sig), gauss(core, sig)[..., None]
    num2, den2 = gauss(fs, sig * 5), gauss(core, sig * 5)[..., None]  # far from the core: a wider neighbourhood
    glob = (fs.reshape(-1, 3).sum(0) / max(1.0, float(core.sum()))) if core.any() else np.full(3, 0.4, F32)
    est = np.where(den > 2e-2, num / np.maximum(den, 1e-6), np.where(den2 > 1e-3, num2 / np.maximum(den2, 1e-6), glob))
    est = resize(est.astype(F32), w, h)
    # a soft edge pixel that still looks exactly like the wall: un-mixing returns the wall itself (a white fringe), so it
    # takes the person's colour from inside instead (on a white shirt that colour is white anyway)
    d2 = ((f - plate) ** 2).sum(-1)
    like_wall = np.exp(-d2 / (2 * 0.07 ** 2))
    wt = np.maximum.reduce([np.clip(excess * 4, 0, 1), np.clip(1.2 - a / 0.5, 0, 1), like_wall])[..., None]
    un = np.clip(raw, 0, 1) * (1 - wt) + est * wt
    return np.where(edge[..., None], f * (1 - k) + un * k, f).astype(F32)


# ---------------------------------------------------------------------------------------------------- metrics
def iou(a: np.ndarray, gt: np.ndarray, t: float = 0.5) -> float:
    A, G = a > t, gt > t
    u = (A | G).sum()
    return float((A & G).sum() / u) if u else 1.0


def edge_band(gt: np.ndarray, r: int = 3) -> np.ndarray:
    hard = (gt > 0.5).astype(F32)
    return (grey_dilate(hard, r) - grey_erode(hard, r)) > 0.5


def edge_mae(a: np.ndarray, gt: np.ndarray, r: int = 3) -> float:
    band = edge_band(gt, r)
    return float(np.abs(a - gt)[band].mean()) if band.any() else 0.0


def flicker(alphas, region: Optional[np.ndarray] = None) -> float:
    """Mean |Δα| between consecutive frames (inside ``region``): 0 = rock steady."""
    d = [np.abs(b - a) for a, b in zip(alphas, alphas[1:])]
    if not d:
        return 0.0
    m = np.mean(d, axis=0)
    return float(m[region].mean() if region is not None else m.mean())


def recall(a: np.ndarray, region: np.ndarray, t: float = 0.5) -> float:
    return float((a[region] > t).mean()) if region.any() else 1.0


def to_f32(img_u8: np.ndarray) -> np.ndarray:
    return (img_u8.astype(F32) / 255.0)


def to_u8(img: np.ndarray) -> np.ndarray:
    return (np.clip(img, 0, 1) * 255.0 + 0.5).astype(np.uint8)


def stats(frame: np.ndarray, alpha: np.ndarray) -> Tuple[np.ndarray, float]:
    """Mean colour and mean luma of the person (alpha-weighted): what the colour match works from."""
    w = alpha[..., None]
    s = float(w.sum()) + 1e-6
    mean = (frame * w).reshape(-1, 3).sum(0) / s
    return mean.astype(F32), float(luma(mean[None, None, :])[0, 0])
