"""Smart look + smart camera on Export — the mirror of live_ui/presenter/smart-look.js and smart-camera.js.

The natural camera (Background removal off) on Export gets the same treatment as the live preview: exposure and white
balance from the face (skin-weighted, in the crop's head area, smoothed over ~1 s), even lighting (a dark side lifted
toward its neighbourhood, a hot spot tamed, highlights rolled off), natural skin, low-light denoise, the optional warm
history grade, light stabilization, a soft vignette in the camera window and a drop shadow under a corner bubble / side
window. The Smart camera's moves recorded with the take are replayed with ``smart_zoom_at`` (smart-camera.js zoomAt).

All images float32 0..1 unless noted.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from . import pro_camera as pro

F32 = np.float32
LW = np.array([0.2126, 0.7152, 0.0722], F32)
LOOK_DEFAULTS: Dict[str, Any] = {"on": True, "even": 0.45, "skin": 0.5, "warm": 0.0, "denoise": -1.0, "vignette": 0.4, "shadow": 0.6,
                                 "stabilize": True,
                                 # Pro camera look (pro_camera.py) — every step off by default; the Pro camera preset turns them on
                                 "grade": "off", "gradeAmt": 1.0, "tdn": 0.0, "sharpen": 0.0, "deband": 0.0,
                                 "follow": False, "followZoom": 1.08, "zoomCap": False,
                                 "subject": 0.0, "edge": 0.0, "roll": 0.0, "split": 0.0, "wash": "off", "washAmt": 0.35,
                                 "washSide": "right", "grain": 0.0, "pro": 0.0}
STAB_ZOOM = 1.03
SW, SH, R = 80, 45, 4


def look_params(params: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """The take's Smart look settings (Camera panel → Smart look; params.look) over the defaults."""
    out = dict(LOOK_DEFAULTS)
    lk = (params or {}).get("look")
    if isinstance(lk, dict):
        for k, v in lk.items():
            if k in out and v is not None:
                out[k] = v
    return out


def _small(img_u8: np.ndarray, w: int, h: int) -> np.ndarray:
    from PIL import Image
    return np.asarray(Image.fromarray(img_u8).resize((w, h), Image.BILINEAR), np.float64)


def face_stats(d: np.ndarray, region: Sequence[float] = (0.3, 0.1, 0.7, 0.6)) -> Dict[str, Any]:
    """``d``: a small RGB image, uint8 (96×54 like live). Same maths as KhSmartLook.faceStats."""
    d = d.astype(np.float64)
    h, w = d.shape[:2]
    r, g, b = d[..., 0], d[..., 1], d[..., 2]
    Y = 0.299 * r + 0.587 * g + 0.114 * b
    mean_luma = float(Y.mean()) / 255
    ok = (r < 246) & (g < 246) & (b < 246) & (Y > 16)
    m = [float(c[ok].mean()) if ok.any() else 128.0 for c in (r, g, b)]
    x0, x1 = int(math.floor(region[0] * w)), int(math.ceil(region[2] * w))
    y0, y1 = int(math.floor(region[1] * h)), int(math.ceil(region[3] * h))
    sr, sg, sb, sY = r[y0:y1, x0:x1], g[y0:y1, x0:x1], b[y0:y1, x0:x1], Y[y0:y1, x0:x1]
    cb = 128 - 0.168736 * sr - 0.331264 * sg + 0.5 * sb
    cr = 128 + 0.5 * sr - 0.418688 * sg - 0.081312 * sb
    skin = (cb >= 77) & (cb <= 127) & (cr >= 133) & (cr <= 173) & (sY > 40)
    wt = np.where(skin, 1.0, 0.15)
    fw = float(wt.sum())
    face = [float((c * wt).sum()) / fw for c in (sr, sg, sb)] if fw else [128.0, 128.0, 128.0]
    face_luma = (0.299 * face[0] + 0.587 * face[1] + 0.114 * face[2]) / 255
    exp = min(2.2, max(0.75, (0.47 / max(face_luma, 0.03)) ** 0.8))
    my = sum(m) / 3
    wb = [1 + (min(1.25, max(0.8, my / max(c, 1))) - 1) * 0.5 for c in m]
    wy = 0.299 * wb[0] + 0.587 * wb[1] + 0.114 * wb[2]
    wb = [v / wy for v in wb]
    n_reg = skin.size
    return {"gain": [v * exp for v in wb], "exposure": exp, "wb": wb, "faceLuma": face_luma, "meanLuma": mean_luma,
            "denoise": min(1.0, max(0.0, (0.28 - mean_luma) / 0.18)), "skin": float(skin.sum()) / n_reg if n_reg else 0.0}


def face_region(src: Optional[Dict[str, float]], cam_w: float, cam_h: float) -> Tuple[float, float, float, float]:
    if not src:
        return (0.3, 0.1, 0.7, 0.6)
    return ((src["x"] + 0.3 * src["w"]) / cam_w, (src["y"] + 0.08 * src["h"]) / cam_h,
            (src["x"] + 0.7 * src["w"]) / cam_w, (src["y"] + 0.6 * src["h"]) / cam_h)


class Meter:
    """Stats every frame (the export has every frame), smoothed over ~1 s like live (which reads every 250 ms)."""

    def __init__(self, fps: float = 30.0) -> None:
        self.fps, self.stats = fps, None

    def update(self, cam: np.ndarray, src: Optional[Dict[str, float]]) -> Dict[str, Any]:
        h, w = cam.shape[:2]
        small = _small((np.clip(cam, 0, 1) * 255 + 0.5).astype(np.uint8), 96, 54)
        s = face_stats(small, face_region(src, w, h))
        fb = pro.face_box(small.astype(np.uint8))                                  # Pro camera 3: where the face is
        if self.stats is None:
            self.stats = dict(s, face=fb or list(pro.FACE_DEFAULT))
        else:
            a = 1 - math.exp(-(1.0 / self.fps) / 1.0)
            af = 1 - math.exp(-(1.0 / self.fps) / 0.35)
            o = self.stats
            face = [v + (fb[i] - v) * af for i, v in enumerate(o["face"])] if fb else o["face"]
            self.stats = dict(s, gain=[v + (s["gain"][i] - v) * a for i, v in enumerate(o["gain"])], denoise=o["denoise"] + (s["denoise"] - o["denoise"]) * a,
                              face=face)
        return self.stats


def _blur_small(img: np.ndarray, k: int) -> np.ndarray:
    """A neighbourhood average ~ the live shader's mip level (downscale ×k with area averaging, bilinear back up)."""
    from PIL import Image
    h, w = img.shape[:2]
    sw, sh = max(1, w // k), max(1, h // k)
    out = []
    for c in range(img.shape[2]):
        ch = Image.fromarray(img[..., c].astype(F32), "F").resize((sw, sh), Image.BOX).resize((w, h), Image.BILINEAR)
        out.append(np.asarray(ch, F32))
    return np.stack(out, -1)


def denoise(c: np.ndarray, amount: float) -> np.ndarray:
    """Edge-preserving 3×3 (the live shader's sampleDn)."""
    if amount <= 0.001:
        return c
    h, w = c.shape[:2]
    pad = np.pad(c, ((1, 1), (1, 1), (0, 0)), mode="edge")
    acc, ws = c.copy(), np.ones((h, w, 1), F32)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            if i == 0 and j == 0:
                continue
            n = pad[1 + j:1 + j + h, 1 + i:1 + i + w]
            e = n - c
            wt = np.exp(-(e * e).sum(-1, keepdims=True) * 90.0)
            acc += n * wt
            ws += wt
    return (c + (acc / ws - c) * amount).astype(F32)


def apply_look(cam: np.ndarray, stats: Dict[str, Any], lk: Dict[str, Any], prev: Optional[np.ndarray] = None,
               geom: Optional[Dict[str, Any]] = None) -> np.ndarray:
    """The look on the camera picture (camera resolution) — smart-look.js look(). ``prev``: the same area of the last
    frame (Pro camera temporal denoise). ``geom``: where the picture lands — {ox, oy, k, win, face} (the output position
    of pixel (0, 0)'s corner, output px per camera px, the window, the face in window fractions) for the room polish."""
    if not lk.get("on"):
        return cam
    dn = float(lk["denoise"]) if float(lk.get("denoise", -1)) >= 0 else float(stats.get("denoise", 0))
    raw = cam.astype(F32)
    c = pro.temporal(raw, prev, float(lk.get("tdn") or 0))                       # Pro camera 2: phone-camera cleanup
    c = denoise(c, dn)
    c = pro.sharpen_deband(c, raw, float(lk.get("sharpen") or 0), float(lk.get("deband") or 0))
    gain = np.array(stats.get("gain") or [1, 1, 1], F32)
    k = max(2, int(round(max(cam.shape[:2]) / 24)))
    lm = (_blur_small(cam.astype(F32), k) * gain) @ LW
    c = c * gain
    even = float(lk["even"])
    lift = even * np.clip((0.42 - lm) / 0.42, 0, 1)
    tame = even * np.clip((lm - 0.70) / 0.30, 0, 1)
    c = c * ((1 + 0.9 * lift) / (1 + 0.6 * tame))[..., None]
    hi = np.maximum(c - 0.8, 0)
    c = c - hi + 0.2 * (1 - np.exp(-hi * 5.0))
    Y = c @ LW
    rg, gb, rb = c[..., 0] - c[..., 1], c[..., 1] - c[..., 2], c[..., 0] - c[..., 2]
    ss = lambda e0, e1, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - e0) / (e1 - e0), 0, 1))
    skin_l = ss(0.02, 0.08, rg) * ss(0.0, 0.05, gb) * (1 - ss(0.25, 0.4, rb))
    des = Y[..., None] + (c - Y[..., None]) * 0.88
    sk = (float(lk["skin"]) * skin_l)[..., None]
    c = c + (des - c) * sk
    warm = float(lk.get("warm") or 0)
    if warm > 0:
        wv = np.power(np.maximum(c, 0), np.array([0.97, 1.0, 1.06], F32)) * np.array([1.06, 1.0, 0.88], F32)
        wy = (wv @ LW)[..., None]
        wv = wy + (wv - wy) * 0.9 + (1 - Y)[..., None] * np.array([0.02, 0.012, 0.0], F32)
        c = c + (wv - c) * warm
    sk = None
    if geom is not None and pro.polish_on(lk):                                    # Pro camera 4: room polish
        sk = pro.skin_mask(c)
        h, w = c.shape[:2]
        win = geom["win"]
        wx = ((geom["ox"] + (np.arange(w, dtype=F32) + 0.5) * geom["k"] - win[0]) / win[2])[None, :]
        wy = ((geom["oy"] + (np.arange(h, dtype=F32) + 0.5) * geom["k"] - win[1]) / win[3])[:, None]
        c = pro.polish(c, sk, wx, wy, geom.get("face") or [0.5, 0.42, 0.2, 0.36], lk)
    gp = pro.grade_params(lk.get("grade"), lk.get("gradeAmt"))
    if gp != (0.0, 0.0, 0.0, 1.0) or float(lk.get("split") or 0) > 0:             # Pro camera 1: the cinematic grade
        sk = pro.skin_mask(c) if sk is None else sk
        c = pro.grade(np.clip(c, 0, 1), gp, sk)
        c = pro.split_tone(c, float(lk.get("split") or 0), sk)
    return np.clip(c, 0, 1).astype(F32)


def _sd_round(win: Sequence[float], radius: float, ow: int, oh: int, dy: float = 0.0) -> np.ndarray:
    x, y, w, h = win
    yy, xx = np.mgrid[0:oh, 0:ow].astype(F32)
    xx += 0.5
    yy += 0.5 - dy
    cx, cy = x + w / 2, y + h / 2
    dxx, dyy = np.abs(xx - cx) - (w / 2 - radius), np.abs(yy - cy) - (h / 2 - radius)
    return np.sqrt(np.maximum(dxx, 0) ** 2 + np.maximum(dyy, 0) ** 2) + np.minimum(np.maximum(dxx, dyy), 0) - radius


VIG_CORNER = (0.55, 1.40)   # the corner falloff: nothing inside 0.55 of the half-window (the face), full at the corners
VIG_EDGE = 0.07             # the soft inner shadow along the edges: its width, a fraction of the window's short side
VIG_EDGE_K = 0.5            # ... and its strength relative to the corners


def vignette_in_window(win: Sequence[float], amount: float, ow: int, oh: int, radius: float = 0.0) -> np.ndarray:
    """Multiplier (oh×ow): the camera window's corner + edge vignette — darker corners with a smooth falloff and a soft
    inner shadow along the (rounded) edges; exactly 1 in the centre and outside the window's influence.
    Same maths as the shader in live_ui/presenter/smart-look.js (vig())."""
    if amount <= 0:
        return np.ones((oh, ow), F32)
    x, y, w, h = win
    yy, xx = np.mgrid[0:oh, 0:ow].astype(F32)
    dx = (xx + 0.5 - (x + w / 2)) / (w / 2)
    dy = (yy + 0.5 - (y + h / 2)) / (h / 2) * 0.9
    r = np.sqrt(dx * dx + dy * dy)
    t = np.clip((r - VIG_CORNER[0]) / (VIG_CORNER[1] - VIG_CORNER[0]), 0, 1)
    corner = t * t * (3 - 2 * t)
    ew = max(8.0, VIG_EDGE * min(w, h))
    e = np.clip(-_sd_round(win, radius, ow, oh) / ew, 0, 1)
    e = 1 - e * e * (3 - 2 * e)
    return ((1 - amount * corner) * (1 - VIG_EDGE_K * amount * e * e)).astype(F32)


def shadow_alpha(win: Sequence[float], radius: float, amount: float, ow: int, oh: int) -> np.ndarray:
    """The drop shadow's darkening outside a corner bubble / side window (0 inside)."""
    if amount <= 0:
        return np.zeros((oh, ow), F32)
    sd = _sd_round(win, radius, ow, oh, dy=10.0)
    t = np.clip((sd + 6.0) / 36.0, 0, 1)
    cov = np.clip(0.5 - _sd_round(win, radius, ow, oh), 0, 1)
    return (amount * 0.55 * (1 - t * t * (3 - 2 * t)) * (1 - cov)).astype(F32)


# ---------------------------------------------------------------------------------------------------- stabilization
def luma_small(cam: np.ndarray) -> np.ndarray:
    u8 = (np.clip(cam, 0, 1) * 255 + 0.5).astype(np.uint8)
    d = _small(u8, SW, SH)
    return (0.299 * d[..., 0] + 0.587 * d[..., 1] + 0.114 * d[..., 2]).astype(np.float64)


def best_shift(a: np.ndarray, b: np.ndarray) -> Tuple[int, int]:
    best, bs = (0, 0), math.inf
    m = R + 4
    core = a[m:SH - m, m:SW - m]
    for dy in range(-R, R + 1):
        for dx in range(-R, R + 1):
            s = float(np.abs(b[m + dy:SH - m + dy, m + dx:SW - m + dx] - core).sum())
            if s < bs - 1e-6 or (abs(s - bs) < 1e-6 and abs(dx) + abs(dy) < abs(best[0]) + abs(best[1])):
                bs, best = s, (dx, dy)
    return best


class Stabilizer:
    """KhSmartLook.Stabilizer: the correction in small (80×45) pixels."""

    def __init__(self) -> None:
        self.prev: Optional[np.ndarray] = None
        self.raw = [0.0, 0.0]
        self.smooth = [0.0, 0.0]

    def step(self, y: np.ndarray, dt: float) -> Tuple[float, float]:
        if self.prev is not None:
            dx, dy = best_shift(self.prev, y)
            self.raw[0] += dx
            self.raw[1] += dy
        self.prev = y
        a = 1 - math.exp(-(dt or 1 / 30) / 0.5)
        lim = (SW * 0.02, SH * 0.02)
        out = []
        for i in range(2):
            self.smooth[i] += (self.raw[i] - self.smooth[i]) * a
            d = self.smooth[i] - self.raw[i]
            out.append(max(-lim[i], min(lim[i], d)))
            if abs(d) > lim[i] * 3:
                self.smooth[i] = self.raw[i]
        return out[0], out[1]


# ---------------------------------------------------------------------------------------------------- smart camera
def _ease01(k: float) -> float:
    return 0.0 if k <= 0 else 1.0 if k >= 1 else k * k * (3 - 2 * k)


def smart_moves(side: Optional[Dict[str, Any]]) -> List[Dict[str, float]]:
    """The Smart camera's moves recorded with a take (sidecar events with ``smartZoom``), sorted."""
    out = []
    for e in (side or {}).get("events") or []:
        if isinstance(e, dict) and e.get("smartZoom") is not None:
            try:
                out.append({"t": float(e.get("t") or 0), "zoom": float(e["smartZoom"]), "ease": float(e.get("smartEase") or 0)})
            except (TypeError, ValueError):
                pass
    return sorted(out, key=lambda m: m["t"])


def smart_zoom_at(moves: Sequence[Dict[str, float]], t: float) -> float:
    """smart-camera.js zoomAt: each move eases from the value it found to its zoom over ``ease`` s (0 = a cut)."""
    z, frm, cur = 1.0, 1.0, None
    for m in moves:
        if float(m["t"]) > t:
            break
        if cur is not None:
            k = _ease01((float(m["t"]) - float(cur["t"])) / float(cur["ease"])) if float(cur["ease"]) > 0 else 1.0
            z = frm + (float(cur["zoom"]) - frm) * k
        frm, cur = z, m
    if cur is None:
        return 1.0
    k = _ease01((t - float(cur["t"])) / float(cur["ease"])) if float(cur["ease"]) > 0 else 1.0
    return frm + (float(cur["zoom"]) - frm) * k
