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

**Dark room** (the phone lamp off — ``KeyParams.room`` = ``dark``, or ``auto`` on a dim / noisy picture): the white-wall
logic above inverts in a dark room (everything is "darker than the wall", sensor noise swamps every ratio, auto
exposure drifts), so the dark-room engine replaces step 1–2 with a *statistical* background test:

* the room plate carries its per-pixel **noise σ** (Calibrate room) or a fitted sensor-noise model;
* **exposure / white-balance gains** are tracked on pixels that are surely room and the plate is re-lit with them;
* a **motion-adaptive temporal denoise** cleans the still room before the key, the difference is averaged 3×3;
* the key is the difference in **units of that pixel's noise** (2.5σ starts, 5σ is surely him);
* the person mask decides where the key cannot (dark hair on a dark shelf), snapped by a guided filter on a
  **log-luma** guide; surely-room pixels keep teaching the plate (a lamp switched on, the screen glow).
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
    # ---- dark room (see the module doc)
    room: str = "auto"        # auto | wall | dark
    sensitivity: float = 1.0  # > 1 sees fainter differences (more of a dark hoodie, more risk of room speckle)
    k_lo: float = 2.5         # noise units where the room key starts to see the person …
    k_hi: float = 5.0         # … and where it is sure
    denoise: float = 0.8      # temporal denoise of the still room before the key (0 = off)
    learn: float = 0.03       # how fast surely-room pixels update the plate (a lamp switched on / off)

    @classmethod
    def from_look(cls, look: Optional[Dict[str, Any]]) -> "KeyParams":
        k = dict((look or {}).get("key") or {})
        ren = {"segTrust": "seg_trust", "alphaGamma": "alpha_gamma", "kLo": "k_lo", "kHi": "k_hi"}
        kw: Dict[str, Any] = {}
        for a, v in k.items():
            n = ren.get(a, a)
            if n not in cls.__dataclass_fields__:
                continue
            kw[n] = str(v) if n == "room" else float(v)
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
    """Square min filter of radius r (separable; van Herk / Gil-Werman: 3 comparisons a pixel whatever the radius)."""
    if r <= 0:
        return a
    out = np.asarray(a, F32)
    k = 2 * r + 1
    for ax in (0, 1):
        x = np.moveaxis(out, ax, 0)
        n = x.shape[0]
        m = -(-(n + 2 * r) // k) * k                               # padded length, a multiple of the window
        p = np.pad(x, [(r, m - n - r)] + [(0, 0)] * (x.ndim - 1), mode="edge")
        blk = p.reshape((m // k, k) + x.shape[1:])
        g = np.minimum.accumulate(blk, axis=1).reshape(p.shape)                  # prefix min inside each block
        h = np.minimum.accumulate(blk[:, ::-1], axis=1)[:, ::-1].reshape(p.shape)  # suffix min inside each block
        res = np.minimum(h[:n], g[k - 1:k - 1 + n])
        out = np.moveaxis(res, 0, ax)
    return np.ascontiguousarray(out, dtype=F32)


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


GATE_W, GATE_H = 32, 18


def gate_cells(key_cells: np.ndarray, mask_cells: np.ndarray) -> np.ndarray:
    """Regional mask gate (docs/CAMERA-SETTINGS-PLAN.md A17; same as cutout-gl.js KhCutout.regionalGate) on the
    32×18 stats grid. ``key_cells``: where the key is clearly not the wall, ``mask_cells``: where the person model is.
    Returns a 0/1 weight per cell — 1 = the person mask may cut the key away there.

    The old rule was global: when the model covered < 60 % of everything the key saw, the mask stopped gating the whole
    frame — so one big non-person object (a chair back beside the shoulder, a sofa) switched the gate off and stayed
    in the picture. Now the agreement is measured per connected region of the key:
      · a region the mask mostly covers (≥ 60 %) — the person, and anything touching him → the mask gates it;
      · a region the mask mostly misses but spans top to bottom (≥ 60 % of its height) — him with a chair back
        against his shoulder → the mask gates it (the chair is cut);
      · a region the mask touches but mostly misses, only at its top — the model found just a head → kept;
      · a region the mask does not touch at all (a chair, a lamp) → cut, when the model has found the person in
        another region; when the model agrees with no region at all it is not trusted anywhere (the old behaviour)."""
    k = np.asarray(key_cells, bool)
    m = np.asarray(mask_cells, bool)
    h, w = k.shape
    if k.sum() <= 8:
        return np.ones((h, w), np.float32)
    lab = -np.ones((h, w), np.int32)
    comps = []
    for j in range(h):
        for i in range(w):
            if not k[j, i] or lab[j, i] >= 0:
                continue
            n = len(comps)
            stack, cells = [(j, i)], []
            lab[j, i] = n
            while stack:
                y, x = stack.pop()
                cells.append((y, x))
                for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                    if 0 <= yy < h and 0 <= xx < w and k[yy, xx] and lab[yy, xx] < 0:
                        lab[yy, xx] = n
                        stack.append((yy, xx))
            mys = [y for (y, x) in cells if m[y, x]]
            ys = [y for (y, x) in cells]
            ag = len(mys) / len(cells)
            # the mask spans most of the region's height: it has the whole person, the rest is something attached to
            # him (a chair back against the shoulder) → cut; it covers only the top (just a head found) → keep
            span = (max(mys) - min(mys) + 1) / (max(ys) - min(ys) + 1) if mys else 0.0
            comps.append((len(cells), ag, span))
    good = any(size >= 3 and (ag >= 0.6 or (ag > 0 and span >= 0.6)) for size, ag, span in comps)
    wt = np.full((h, w), 1.0 if good else 0.0, np.float32)
    for n, (size, ag, span) in enumerate(comps):
        wt[lab == n] = 1.0 if (ag >= 0.6 or (ag > 0 and span >= 0.6)) else (0.0 if ag > 0 else (1.0 if good else 0.0))
    return wt


def tune_seg_trust(key_cells: np.ndarray, mask_cells: np.ndarray, base: float = 0.85) -> Optional[Dict[str, float]]:
    """segTrust auto-tune from the calibrate shot (same as cutout-gl.js KhCutout.tuneTrust) on the 32×18 grid:
    holes = share of the mask's inner cells (two cells in) the key calls wall (a white shirt on a white wall → trust the model more),
    spill = share of its outline cells the key calls wall (the model spilling onto the wall → trust it less)."""
    k = np.asarray(key_cells, bool)
    m = np.asarray(mask_cells, bool)
    def erode(a: np.ndarray) -> np.ndarray:
        e = np.zeros_like(a)
        e[1:-1, 1:-1] = a[1:-1, 1:-1] & a[:-2, 1:-1] & a[2:, 1:-1] & a[1:-1, :-2] & a[1:-1, 2:]
        return e
    e1 = erode(m)
    inner = erode(e1)                      # two cells in: well inside him, never his outline
    band = m & ~e1                         # his outline (one cell)
    ni = int(inner.sum())
    if ni < 4:
        return None
    holes = float((inner & ~k).sum() / ni)
    spill = float((band & ~k).sum() / band.sum()) if band.any() else 0.0
    trust = float(np.clip(base + 1.5 * holes - 0.6 * max(0.0, spill - 0.4), 0.1, 0.95))
    return {"trust": round(trust, 2), "holes": round(holes, 3), "spill": round(spill, 3), "n": ni}


def regional_gate(strong: np.ndarray, s: np.ndarray) -> np.ndarray:
    """``strong`` (H×W bool: clearly not the wall) + the person mask ``s`` (H×W 0..1) → a 0..1 weight per pixel: how far
    the mask may gate there (gate_cells on the 32×18 grid, bilinear back to H×W — the live engine samples its 32×18
    gate texture with linear filtering)."""
    h, w = strong.shape

    def area(a: np.ndarray) -> np.ndarray:   # the mean of each cell (the stats shader averages 4×4 samples per cell)
        ys = (np.arange(GATE_H + 1) * h) // GATE_H
        xs = (np.arange(GATE_W + 1) * w) // GATE_W
        r = np.add.reduceat(a.astype(np.float64), ys[:-1], axis=0)
        r = np.add.reduceat(r, xs[:-1], axis=1)
        return r / (np.diff(ys)[:, None] * np.diff(xs)[None, :])
    if h < GATE_H or w < GATE_W:
        kc = resize(strong.astype(np.float32), GATE_W, GATE_H) > 0.5
        mc = resize((s > 0.35).astype(np.float32), GATE_W, GATE_H) > 0.35
    else:
        kc = area(strong) > 0.5
        mc = area(s > 0.35) > 0.35
    return resize(gate_cells(kc, mc), w, h)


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
    # …but only where the mask agrees with the key: a model that found just a head (a cartoon, a turned back) must
    # not cut the rest away — judged per region, so a chair back beside him no longer switches the gate off for the
    # whole frame (regional_gate; same rule as cutout-gl.js)
    kc = strong if strong is not None else key > 0.5
    wg = regional_gate(kc, s)
    gate = wg * gate + (1.0 - wg)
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


# ---------------------------------------------------------------------------------------------------- dark room
DARK_LUMA = 0.22      # a room plate / picture dimmer than this (mean luma) is a dark room in ``room: auto``
NOISE_FLOOR = 0.004   # compression / quantisation: no pixel is ever quieter than this


def plate_noise(frames, plate: Optional[np.ndarray] = None) -> np.ndarray:
    """Calibrate room: the luma noise σ of the empty room (H×W, white-noise-equivalent, see below), from the calibration frames. Each frame's
    global brightness is matched to the plate first (auto exposure can breathe during the 2 s), and σ is smoothed over
    a small neighbourhood so one lucky pixel does not become a hole in the key."""
    fr = [np.asarray(f, F32) for f in frames]
    pl = plate if plate is not None else clean_plate(fr)
    yp = luma(pl)
    res = []
    for f in fr:
        yf = luma(f)
        g = float(np.median(yf) / max(1e-4, float(np.median(yp))))
        res.append(box(yf - yp * g, 1))
    # what the key actually compares is a 3×3 mean, so its noise is measured directly: a real webcam's noise is
    # spatially correlated (demosaic, in-camera denoise, compression) and a 3×3 mean of it is far noisier than σ/3.
    # Stored as the per-pixel σ that white noise would need for the same 3×3 noise (× 3), so every formula keeps σ units
    sd3 = np.sqrt(np.mean(np.square(np.stack(res)), axis=0)) * np.sqrt(len(fr) / max(1, len(fr) - 1))
    return np.maximum(box(sd3 * 3.0, 2), NOISE_FLOOR).astype(F32)


def noise_model(img: np.ndarray) -> np.ndarray:
    """No calibration: a sensor-noise σ map fitted to one picture. Shot noise grows with √signal on top of a read-noise
    floor, so σ(y) = σ0 · (0.35 + √y); σ0 comes from the robust spread (MAD) of the picture's finest detail."""
    y = luma(img)
    hp = y - box(y, 1)
    mad = float(np.median(np.abs(hp - np.median(hp))))
    s_hp = 1.4826 * mad / np.sqrt(1.0 - 1.0 / 9.0)          # σ of one pixel from the 3×3 high-pass
    ym = float(np.median(y))
    s0 = s_hp / (0.35 + np.sqrt(max(ym, 1e-4)))
    return np.maximum(s0 * (0.35 + np.sqrt(np.clip(box(y, 3), 0, 1))), NOISE_FLOOR).astype(F32)


def is_dark_room(img: np.ndarray, sigma: Optional[np.ndarray] = None) -> bool:
    """``room: auto`` — a dim picture, or one whose noise is large next to its brightness (high ISO)."""
    y = luma(img)
    ym = float(y.mean())
    if ym < DARK_LUMA:
        return True
    if sigma is not None and float(np.median(sigma)) / max(ym, 1e-3) > 0.08:
        return True
    return False


def exposure_gains(frame: np.ndarray, plate: np.ndarray, sure: np.ndarray, prev: Optional[np.ndarray] = None,
                   smooth: float = 0.35) -> np.ndarray:
    """Per-channel gains frame ≈ plate · g, measured on pixels that are surely the room (auto exposure / white balance
    moved since Calibrate). Robust (median of ratios on lit enough pixels), clamped, smoothed over frames."""
    m = sure & (luma(plate) > 0.02)
    if m.sum() < 200:
        return prev if prev is not None else np.ones(3, F32)
    g = np.array([np.median(frame[..., c][m] / np.maximum(plate[..., c][m], 1e-3)) for c in range(3)], F32)
    # a ratio of two noisy numbers is biased; the ratio of sums is the steadier estimate where there is light
    g2 = np.array([frame[..., c][m].sum() / max(1e-6, float(plate[..., c][m].sum())) for c in range(3)], F32)
    g = np.clip(0.5 * g + 0.5 * g2, 0.35, 3.0).astype(F32)
    return g if prev is None else (prev + (g - prev) * smooth).astype(F32)


class TemporalDenoiser:
    """Motion-adaptive recursive denoise: a pixel that did not change (beyond its noise) averages with the past —
    ``strength`` 0.8 ≈ a 6-frame average on the still room (noise / 2.4) — a pixel that moved takes the new frame."""

    def __init__(self, strength: float = 0.8) -> None:
        self.strength = float(strength)
        self.prev: Optional[np.ndarray] = None

    def reset(self) -> None:
        self.prev = None

    def __call__(self, f: np.ndarray, sigma: np.ndarray) -> np.ndarray:
        if self.prev is None or self.prev.shape != f.shape or self.strength <= 0:
            self.prev = f.astype(F32, copy=True)
            return self.prev
        d = np.abs(box(luma(f) - luma(self.prev), 1)) / (sigma / 2.4 + 1e-4)   # |3×3 mean of Δ| in noise units
        moved = smoothstep(1.0, 2.5, d)[..., None]
        k = (1.0 - self.strength) + self.strength * moved
        self.prev = (self.prev + (f - self.prev) * k).astype(F32)
        return self.prev


def room_key(frame: np.ndarray, plate: np.ndarray, sigma: np.ndarray, gains: np.ndarray, p: KeyParams,
             denoised: float = 0.0) -> Tuple[np.ndarray, np.ndarray]:
    """(key, distance in noise units). The difference to the re-lit plate, averaged 3×3, measured against the noise
    that difference would have on the empty room. ``denoised``: the temporal denoise strength the frame went through
    (its noise is lower by about √(averaged frames))."""
    pg = plate * gains[None, None, :]
    d = box(frame - pg, 1)
    dy = luma(d)
    dch = d - dy[..., None]
    light = np.clip(luma(pg) / 0.12, 0.0, 1.0)              # colour means little where there is no light
    dist = np.sqrt(dy * dy + 0.6 * light * (dch * dch).sum(-1))
    nf = 1.0 / np.sqrt(1.0 + 4.0 * max(0.0, denoised))     # the temporal average lowered the noise
    s_eff = np.maximum(sigma * nf / 2.4, NOISE_FLOOR * 0.75)  # 3×3 mean of correlated webcam noise: ≈ σ / 2.4
    dn = dist / s_eff
    sens = max(0.2, float(p.sensitivity))
    key = smoothstep(p.k_lo / sens, p.k_hi / sens, dn)
    return key.astype(F32), dn.astype(F32)


def lift_low_light(img: np.ndarray, mode: str = "auto", min_gamma: float = 0.35) -> Tuple[np.ndarray, Dict[str, Any]]:
    """The person model's copy of a dark frame, lifted to a normal exposure: auto levels (1st → 99.5th percentile of
    luma) and a gamma that brings the median near 0.42 — mirror of live_ui/presenter/lowlight.js. A normally lit frame
    (median > 0.30) is returned as it is in ``auto``."""
    if mode == "off":
        return img, {"lifted": False}
    y = luma(img)
    lo, hi, med = (float(v) for v in np.percentile(y, [1.0, 99.5, 50.0]))
    if mode != "on" and med > 0.30:
        return img, {"lifted": False, "median": med}
    hi = max(hi, lo + 8 / 255)
    mn = float(np.clip((med - lo) / (hi - lo), 0.02, 0.98))
    gamma = float(np.clip(np.log(0.42) / np.log(mn), min_gamma, 1.0))   # multiclass: 0.6 (lowlight.js, P9)
    out = np.power(np.clip((img - lo) / (hi - lo), 0, 1), gamma) * 0.96
    return out.astype(F32), {"lifted": True, "gamma": gamma, "median": med}


def log_guide(y: np.ndarray) -> np.ndarray:
    """A guide image in which edges in the shadows count as much as edges in the light (log luma, 0..1)."""
    g = np.log(np.clip(y, 0, 1) + 0.02)
    lo, hi = np.log(0.02), np.log(1.02)
    return ((g - lo) / (hi - lo)).astype(F32)


def camouflage(frame: np.ndarray, lit_plate: np.ndarray, core: np.ndarray, s_eff: np.ndarray) -> np.ndarray:
    """How far (in noise units) the person's own nearby colour is from the room at each pixel. Small = camouflage:
    if he were there he would look like the room (a black hoodie on a black sofa), so a small difference proves
    nothing and the person mask must decide. Large = the key's verdict counts (a face on a dark wall)."""
    h, w = core.shape
    sw, sh = max(8, w // 4), max(8, h // 4)
    c = resize(core, sw, sh)
    fs = resize(frame, sw, sh) * c[..., None]
    sig = max(1.5, sw / 80)
    num, den = gauss(fs, sig), gauss(c, sig)[..., None]
    num2, den2 = gauss(fs, sig * 4), gauss(c, sig * 4)[..., None]
    glob = (fs.reshape(-1, 3).sum(0) / max(1.0, float(c.sum()))) if c.any() else np.full(3, 0.1, F32)
    est = np.where(den > 2e-2, num / np.maximum(den, 1e-6), np.where(den2 > 1e-3, num2 / np.maximum(den2, 1e-6), glob))
    est = resize(est.astype(F32), w, h)
    d = est - lit_plate
    dy = luma(d)
    return (np.abs(dy) + 0.5 * np.sqrt(((d - dy[..., None]) ** 2).sum(-1))) / s_eff


def fuse_dark(key: np.ndarray, dn: np.ndarray, seg: Optional[np.ndarray], p: KeyParams,
              known: Optional[np.ndarray] = None, camo: Optional[np.ndarray] = None) -> Tuple[np.ndarray, np.ndarray]:
    """Dark-room fusion → (alpha, where it came from the mask). The room key is exact where it is sure (≥ k_hi σ); where
    the picture cannot tell him from the room (dark hair on a dark shelf, |Δ| < ~3σ) the person mask decides. The mask
    also gates: room speckle far from him never survives. ``known``: 0..1, how well the plate knows each pixel (an
    unlearned plate behind him knows nothing → the mask decides there too)."""
    if seg is None:
        return key, np.zeros_like(key)
    h, w = key.shape
    s = resize(seg, w, h) if seg.shape != key.shape else seg.astype(F32)
    rr = max(1, w // 160)
    gate = smoothstep(0.03, 0.25, grey_dilate(s, rr * 3))
    strong = dn > p.k_hi * 2.0
    wg = regional_gate(strong, s)                             # a mask that only found a head must not cut the body —
    gate = wg * gate + (1.0 - wg)                             # judged per region (a chair beside him is still cut)
    t = float(np.clip(p.seg_trust, 0.0, 1.0))
    core = smoothstep(0.80 - 0.30 * t, 0.98 - 0.10 * t, grey_erode(s, rr))
    # the key cannot tell here: the difference is small AND he would look like the room at this pixel (camouflage)
    unsure = (1.0 - smoothstep(p.k_lo * 0.8, p.k_hi * 0.9, dn))
    unsure = unsure * (1.0 - smoothstep(p.k_lo, p.k_hi * 1.2, camo)) if camo is not None else unsure * 0.0
    conf = 1.0 - unsure                                   # how much the key's verdict counts at each pixel
    if known is not None:
        conf = conf * known                               # … and only where the plate knows the room
    kg = key * gate
    soft = smoothstep(0.35, 0.75, s) * gate               # the mask's own edge, where the key cannot tell
    a = conf * np.maximum(kg, core) + (1.0 - conf) * np.maximum(soft, core)
    from_mask = np.clip(np.maximum(core, (1.0 - conf) * soft) - kg, 0.0, 1.0)
    return np.clip(a, 0, 1).astype(F32), from_mask.astype(F32)


# ---------------------------------------------------------------------------------------------------- engine
@dataclass
class Matter:
    """Stateful per-take matting (keeps the previous frame for temporal smoothing)."""
    params: KeyParams = field(default_factory=KeyParams)
    plate: Optional[np.ndarray] = None
    prev_alpha: Optional[np.ndarray] = None
    prev_luma: Optional[np.ndarray] = None
    noise: Optional[np.ndarray] = None       # Calibrate room: the plate's per-pixel noise σ (H×W), see plate_noise()
    mode: str = ""                           # the room mode in use: wall | dark (decided on the first frame in auto)

    def reset(self) -> None:
        self.prev_alpha = self.prev_luma = None
        self._dn = None
        self._gains = None

    def alpha(self, frame: np.ndarray, seg: Optional[np.ndarray] = None, model: bool = False) -> np.ndarray:
        """``seg``: a person mask (live model, low-res) or, with ``model=True``, a full-resolution matte (MODNet)."""
        p = self.params
        f = frame.astype(F32)
        h, w = f.shape[:2]
        if not self.mode:
            ref = self.plate if self.plate is not None and self.plate.shape == f.shape else f
            self.mode = p.room if p.room in ("wall", "dark") else ("dark" if is_dark_room(ref, self.noise) else "wall")
        if self.mode == "dark":
            return self._alpha_dark(f, seg, model)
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

    # ------------------------------------------------------------------ dark room
    def _alpha_dark(self, f: np.ndarray, seg: Optional[np.ndarray], model: bool) -> np.ndarray:
        p = self.params
        h, w = f.shape[:2]
        calibrated = self.plate is not None and self.plate.shape == f.shape and not getattr(self, "auto_plate", False)
        sm = None
        if seg is not None:
            sm = resize(seg, w, h) if seg.shape != (h, w) else seg.astype(F32)
        # the noise σ map: calibrated, else fitted to the first picture
        sigma = self.noise if (self.noise is not None and self.noise.shape == (h, w)) else None
        if sigma is None:
            sigma = getattr(self, "_sigma_fit", None)
            if sigma is None or sigma.shape != (h, w):
                sigma = self._sigma_fit = noise_model(self.plate if calibrated else f)
        if getattr(self, "_dn", None) is None:
            self._dn = TemporalDenoiser(p.denoise)
        fd_prev = self._dn.prev
        if self.noise is None or self.noise.shape != (h, w):
            sigma = sigma * float(getattr(self, "_sig_scale", 1.0))
        fd = self._dn(f, sigma)
        # where he surely is not: far from the last matte and from the person mask
        rr = max(2, w // 60)
        far = np.ones((h, w), bool)
        near_ok = np.ones((h, w), bool)        # a tighter margin, for teaching an uncalibrated plate right up to his edge
        if self.prev_alpha is not None and self.prev_alpha.shape == (h, w):
            far &= grey_dilate(self.prev_alpha, rr) < 0.02
            near_ok &= grey_dilate(self.prev_alpha, max(2, w // 200)) < 0.01
        if sm is not None:
            far &= grey_dilate(sm, rr) < 0.05
            near_ok &= grey_dilate(sm, max(2, w // 160)) < 0.04
        # the plate: calibrated, or learned from the picture where he surely is not (known = how sure each pixel is)
        if not calibrated:
            self.auto_plate = True
            if self.plate is None or self.plate.shape != f.shape or getattr(self, "_known", None) is None:
                self.plate = fd.copy()
                self._known = far.astype(F32) if (sm is not None or self.prev_alpha is not None) else np.zeros((h, w), F32)
            else:
                teach = far | (near_ok & (self.prev_alpha is not None))
                k = np.where(self._known > 0.5, 0.12, 0.6).astype(F32)[..., None]
                self.plate = np.where(teach[..., None], self.plate + (fd - self.plate) * k, self.plate).astype(F32)
                self._known = np.where(teach, np.minimum(1.0, self._known + 0.25), self._known).astype(F32)
            kn = self._known
            # the plate behind him is unknown: fill it from the room around (normalised convolution) — a dark wall is
            # smooth, so the filled estimate is good near his edge and the key can still decide there, a little less sure
            sg = max(3.0, w / 32.0)
            num, den = gauss(self.plate * kn[..., None], sg), gauss(kn, sg)
            fill = num / np.maximum(den, 1e-4)[..., None]
            plate = np.where(kn[..., None] > 0.5, self.plate, fill).astype(F32)
            known = np.maximum(gauss(kn, 1.0), 0.92 * smoothstep(0.03, 0.25, den)).astype(F32)
        else:
            known = None
            plate = self.plate
        if known is None:
            plate = self.plate
        # no noise map: the fitted σ only sees the finest detail, so a webcam's spatially correlated noise is measured
        # live — the 3×3-mean change of the still room against the denoised past, in σ-equivalent units (× 3)
        if (self.noise is None or self.noise.shape != (h, w)) and fd_prev is not None and fd_prev.shape == f.shape:
            room = far & ((known > 0.9) if known is not None else True)
            if room.sum() > 500:
                e3 = box(luma(f) - luma(fd_prev), 1)[room]
                kk = 1.0 - max(0.0, min(0.95, p.denoise))
                s3 = float(np.sqrt(np.mean(e3 * e3))) / np.sqrt(1.0 + kk / (2.0 - kk))
                base = float(np.median(getattr(self, "_sigma_fit")[room]))
                want = float(np.clip(3.0 * s3 / max(base, 1e-4), 0.5, 4.0))
                cur = float(getattr(self, "_sig_scale", 1.0))
                self._sig_scale = cur + (want - cur) * (0.5 if self.prev_alpha is None or cur == 1.0 else 0.2)
        # exposure / white balance tracking on the surely-room pixels
        g_prev = getattr(self, "_gains", None)
        sure = far & ((known > 0.9) if known is not None else True)
        if g_prev is None or sure.sum() < 200:
            # nothing known yet (first frame, no mask): the person is a minority of the picture, so a robust gain over
            # every pixel is close; one key pass with it finds the room, and the gain is measured again on that room
            g0 = exposure_gains(fd, plate, luma(plate) > 0.02, None)
            k0, _ = room_key(fd, plate, sigma, g0, p, 0.0)
            room0 = (grey_dilate(k0, rr) < 0.2) & far if (sm is not None or self.prev_alpha is not None) else grey_dilate(k0, rr) < 0.2
            self._gains = exposure_gains(fd, plate, room0, None) if room0.sum() >= 200 else g0
        else:
            self._gains = exposure_gains(fd, plate, sure, g_prev)
        key, dn = room_key(fd, plate, sigma, self._gains, p, p.denoise if self.prev_alpha is not None else 0.0)
        if model and sm is not None:
            # a full-resolution matte (MODNet): it is the base; the room key sharpens it where it is sure
            band = grey_dilate(((sm > 0.04) & (sm < 0.96)).astype(F32), max(1, w // 320))
            sure = smoothstep(p.k_hi, p.k_hi * 2.0, dn) * (known if known is not None else 1.0)
            wk = 0.5 * band * sure
            gate = smoothstep(0.02, 0.30, grey_dilate(sm, max(1, w // 160)))
            a = sm * (1 - wk) + (key * gate) * wk
            from_mask = band * 0.5
        else:
            camo = None
            if sm is not None:
                nf = 1.0 / np.sqrt(1.0 + 4.0 * (p.denoise if self.prev_alpha is not None else 0.0))
                s_eff = np.maximum(sigma * nf / 2.4, NOISE_FLOOR * 0.75)
                core0 = (grey_erode(sm, max(1, w // 80)) > 0.85).astype(F32)
                camo = camouflage(fd, plate * self._gains[None, None, :], core0, s_eff)
            a, from_mask = fuse_dark(key, dn, sm, p, known, camo)
        guide = log_guide(luma(fd))
        r = p.guided_radius or max(2, w // 160)
        if from_mask.any():
            wgt = np.clip(gauss(from_mask, r) * 2.0, 0, 1)
            a = a * (1 - wgt) + np.clip(guided_filter(guide, a, r, p.guided_eps * 0.5), 0, 1) * wgt
        # clean-up: isolated speckle (an open), then choke + feather
        a = np.minimum(a, grey_dilate(grey_erode(a, 1), 1))
        if p.choke > 0:
            a = np.clip((a - p.choke) / max(1e-3, 1 - 2 * p.choke), 0, 1)
        a = gauss(a, p.feather * w / 1280.0)
        a = np.where(a < 0.015, 0.0, np.where(a > 0.985, 1.0, a)).astype(F32)
        y = luma(fd)
        if p.temporal > 0 and self.prev_alpha is not None and self.prev_alpha.shape == a.shape:
            mot = gauss(np.abs(y - self.prev_luma), 1.5 * w / 1280.0) / (sigma / 2.4 + 1e-4)
            motion = smoothstep(1.5, 5.0, mot)
            k = (1.0 - p.temporal) + p.temporal * motion
            a = self.prev_alpha + k * (a - self.prev_alpha)
        # the room keeps teaching a calibrated plate too (a lamp switched on, the screen glow), never near him
        if calibrated and p.learn > 0 and self.prev_alpha is not None:
            dg = fd / np.maximum(self._gains, 1e-3)[None, None, :]
            self.plate = np.where(far[..., None], plate + (dg - plate) * p.learn, plate).astype(F32)
        self.prev_alpha, self.prev_luma = a.astype(F32), y
        self.last_dn = dn
        self.last_denoised = fd
        return a.astype(F32)

    def person_picture(self, frame: np.ndarray, mix: float = 0.7) -> np.ndarray:
        """The picture the person is coloured from: in a dark room mostly the temporally denoised frame (the ISO noise
        on a still face is gone; anything that moved is the new frame anyway), elsewhere the frame itself."""
        dn = getattr(self, "last_denoised", None)
        if self.mode != "dark" or dn is None or dn.shape != frame.shape or mix <= 0:
            return frame
        return (frame * (1 - mix) + dn * mix).astype(F32)

    def lit_plate(self) -> Optional[np.ndarray]:
        """The room as the camera sees it NOW (dark room: the plate re-lit with the tracked exposure / white balance)."""
        if self.plate is None:
            return None
        g = getattr(self, "_gains", None)
        return (self.plate * g[None, None, :]).astype(F32) if (self.mode == "dark" and g is not None) else self.plate

    def foreground(self, frame: np.ndarray, alpha: np.ndarray) -> np.ndarray:
        """De-halo: un-mix the wall colour from the edge pixels: F = (I − (1−α)·wall) / α (see :func:`unmix_edges`)."""
        f = frame.astype(F32)
        plate = self.lit_plate() if self.plate is not None else wall_model(f)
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
