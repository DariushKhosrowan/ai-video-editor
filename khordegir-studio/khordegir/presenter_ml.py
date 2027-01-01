"""Presenter Studio — the export's person-model matte: the SAME path as the live engine (cutout-gl.js, Matte = "Person
model", docs/camera-cutout.md), in numpy, so what he sees live is what he gets in the export.

    camera frame ─► person model (MediaPipe selfie segmenter, the vendored .tflite — no network) ─► FUSE with the
    background scan (noise-normalised difference to the re-lit plate; may REMOVE anywhere, ADD only inside the model's
    band, never for his cast shadow) ─► motion-aware temporal ─► fast guided filter: coefficients at the processing
    size, applied to the FULL-resolution camera luma (no stair-steps)

Engines (``engine=``): ``mediapipe`` (default; the ``mediapipe`` package, or ``ai-edge-litert`` running the same
.tflite), ``modnet`` (MODNet ONNX, bundled when the file is in the repo, else downloaded once and sha256-checked),
``rvm`` ("Best", Robust Video Matting — GPL-3.0, so never bundled: the owner installs it with
``python3 -m khordegir.presenter_composite install-rvm``; onnxruntime-gpu CUDA when present, ~720p inference, alpha upsampled), ``key``
(the old room key). ``auto`` = rvm if installed, else mediapipe, else modnet, else key.

Real-room looks (Blur background, Dim & blur) and Presenter polish: ``room_background`` and ``polish`` mirror the
live shaders (normalised-convolution blur that never pulls his colour into the room, dim + desaturate, a gentle
vignette; skin noise bilateral, 2-px detail lift, soft contrast, a touch of warmth).
"""
from __future__ import annotations

import hashlib
import math
import os
from pathlib import Path
from typing import Any, Callable, Dict, Optional, Tuple

import numpy as np

from . import matting as mt
from .project import PKG_DIR

F32 = np.float32
MP_DIR = PKG_DIR / "vendor" / "mediapipe"
MODELS_DIR = PKG_DIR / "vendor" / "models"
MP_FILES = {"landscape": "selfie_segmenter_landscape.tflite", "square": "selfie_segmenter.tflite", "multiclass": "selfie_multiclass_256x256.tflite"}
# Robust Video Matting (PeterL1n/RobustVideoMatting, GPL-3.0): NOT bundled; pinned so a local install is verified
RVM = {
    "fp16": {"file": "rvm_mobilenetv3_fp16.onnx", "sha256": "6a0d5ce6cc17702613be548559879b4521ed424cfe14ddc48d1acaa44d616f64",
             "url": "https://github.com/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/rvm_mobilenetv3_fp16.onnx"},
    "fp32": {"file": "rvm_mobilenetv3_fp32.onnx", "sha256": "88d4531297118f595bf2fd60f6f566aec2e559393802d1f436c380f0cbbd2828",
             "url": "https://github.com/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/rvm_mobilenetv3_fp32.onnx"},
}
# the live engine's defaults (cutout-gl.js DEF / paramsFromLook)
FACE_FILE = "blaze_face_short_range.tflite"   # P12: the face guard's detector (vendor/mediapipe/MODELS.md)
MODEL_CUT = {"multiclass": 0.1}   # P11: how far below 0.5 a model's mask is cut (live: cutout-gl.js)
DEFAULTS = {"plateFuse": 1.0, "mlTemporal": 0.5, "gfRadius": 4, "gfEps": 0.0012, "gfColor": 1, "gfAdapt": 1, "edgeLo": 0.03, "edgeHi": 0.97, "mlLo": 0.2, "mlHi": 0.8,
            "sensitivity": 1.0, "bandTight": 1.0, "colorChoke": 1.0, "bgBlur": 0.6, "bgDim": 0.45, "bgDesat": 0.55, "bgStill": 0.2, "polishOn": True, "polish": 0.6}


def ss(e0: float, e1: float, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# the hair-aware band's 16 taps: 8 directions × 2 radii (processing pixels at 640 wide) — cutout-gl.js BT
BAND_TAPS = [(int(round(math.cos(i * math.pi / 4) * r)), int(round(math.sin(i * math.pi / 4) * r))) for r in (5, 11) for i in range(8)]


def far_guess(m: np.ndarray, pw: int) -> np.ndarray:
    """Hair-aware band (mirror of FS_MLFUSE): how much of the model's confidence here is a weak guess (≤ 0.7) far from
    anything it is fairly sure of — a dark mural curl it half-took for hair. Real hair sits a few pixels from its
    sure head; a sleeve the model gives 0.7 counts as sure for its neighbours. Only the band's pixels are computed."""
    u = ss(0.04, 0.12, m) * (1 - ss(0.6, 0.75, m))
    out = np.zeros(m.shape, F32)
    ys, xs = np.nonzero(u > 0)
    if ys.size:
        h, w = m.shape
        s = pw / 640.0
        nf = np.zeros(ys.shape, F32)
        for dx, dy in BAND_TAPS:
            nf += ss(0.65, 0.85, m[np.clip(ys + int(math.floor(dy * s + 0.5)), 0, h - 1), np.clip(xs + int(math.floor(dx * s + 0.5)), 0, w - 1)])
        out[ys, xs] = u[ys, xs] * (1 - ss(0.5, 3.0, nf))
    return out


# the colour choke's 32 taps: 8 directions × 4 radii (processing pixels at 640 wide) — cutout-gl.js CT
COLOR_TAPS = [(8, 0), (6, 6), (0, 8), (-6, 6), (-8, 0), (-6, -6), (0, -8), (6, -6),
              (18, 0), (13, 13), (0, 18), (-13, 13), (-18, 0), (-13, -13), (0, -18), (13, -13),
              (34, 0), (24, 24), (0, 34), (-24, 24), (-34, 0), (-24, -24), (0, -34), (24, -24),
              (60, 0), (42, 42), (0, 60), (-42, 42), (-60, 0), (-42, -42), (0, -60), (42, -42)]


def _tap(a: np.ndarray, ys: np.ndarray, xs: np.ndarray, dx: int, dy: int, s: float) -> np.ndarray:
    h, w = a.shape[:2]
    return a[np.clip(ys + int(math.floor(dy * s + 0.5)), 0, h - 1), np.clip(xs + int(math.floor(dx * s + 0.5)), 0, w - 1)]


def color_choke(m: np.ndarray, cam: np.ndarray, y: np.ndarray, pw: int, mfl: float = 0.0) -> np.ndarray:
    """Colour choke (mirror of FS_MLFUSE): how much of the model's unsure band here is plainly the room — a FLAT pixel
    whose colour matches the room the model is sure of nearby (< 0.04) and none of the person it is sure of nearby
    (> 0.96). The 256×144 blob between a raised hand and the head, and between the fingers. Edge pixels (a mix) are
    left to the guided filter, so real edges are not thinned. Only the band's flat pixels are computed."""
    u = ss(mfl + 0.03, mfl + 0.1, m) * (1 - ss(0.985, 0.998, m))
    out = np.zeros(m.shape, F32)
    ys, xs = np.nonzero(u > 0)
    if not ys.size:
        return out
    s = pw / 640.0
    t = lambda a, dx, dy: _tap(a, ys, xs, dx, dy, 1.0)
    gr = np.maximum(np.maximum(np.abs(t(y, 2, 0) - t(y, -2, 0)), np.abs(t(y, 0, 2) - t(y, 0, -2))),
                    np.maximum(np.abs(t(y, 2, 2) - t(y, -2, -2)), np.abs(t(y, 2, -2) - t(y, -2, 2))))
    flat = 1 - ss(0.025, 0.06, gr)
    k = flat > 0
    ys, xs, flat, uu = ys[k], xs[k], flat[k], u[ys[k], xs[k]]
    if not ys.size:
        return out
    c = cam[ys, xs]
    dB = np.full(ys.shape, 9.0, F32); dF = np.full(ys.shape, 9.0, F32)
    nB = np.zeros(ys.shape, F32); nF = np.zeros(ys.shape, F32)
    for dx, dy in COLOR_TAPS:
        mt = _tap(m, ys, xs, dx, dy, s)
        d = np.sqrt(((c - _tap(cam, ys, xs, dx, dy, s)) ** 2).sum(-1))
        b, f = mt < mfl + 0.04, mt > 0.96
        dB = np.where(b, np.minimum(dB, d), dB); nB += b
        dF = np.where(f, np.minimum(dF, d), dF); nF += f
    push = np.where((nB > 0.5) & (nF > 0.5), (1 - ss(0.05, 0.1, dB)) * ss(0.14, 0.26, dF), 0.0)
    out[ys, xs] = uu * flat * push
    return out


def mask_floor(mask: np.ndarray) -> float:
    """P10 (mirror of KhCutout.maskFloor): the dim room's wall level in the model's mask — its 15th percentile (as
    0..255 steps), at most 0.2. A dim room's multiclass mask gives the whole wall 0.04…0.15, never the < 0.04 the
    colour choke / colour key count as sure room; they count from this floor instead. ≈ 0 in a normally lit room."""
    q = np.clip(np.round(np.asarray(mask, F32) * 255), 0, 255).astype(np.int32).ravel()
    if not q.size:
        return 0.0
    h = np.bincount(q, minlength=256)
    f = int(np.searchsorted(np.cumsum(h), 0.15 * q.size))
    return min(f, 51) / 255.0


def color_key(m: np.ndarray, cam: np.ndarray, pw: int, mfl: float = 0.0) -> Tuple[np.ndarray, np.ndarray]:
    """P10 colour key (mirror of FS_MLFUSE): in the model's unsure band a pixel whose colour is clearly nearer the
    room it is sure of nearby than any part of him it is sure of nearby is the room, and the other way round (the
    blurred fingers and the wall between hand, arm and head in a dim room). Returns (target logit, weight)."""
    u2 = ss(mfl + 0.02, mfl + 0.1, m) * (1 - ss(0.9, 0.99, m))
    tgt = np.zeros(m.shape, F32); wgt = np.zeros(m.shape, F32)
    ys, xs = np.nonzero(u2 > 0)
    if not ys.size:
        return tgt, wgt
    s = pw / 640.0
    c = 0.2 * (_tap(cam, ys, xs, 0, 0, 1.0) + _tap(cam, ys, xs, 1, 0, 1.0) + _tap(cam, ys, xs, -1, 0, 1.0)
               + _tap(cam, ys, xs, 0, 1, 1.0) + _tap(cam, ys, xs, 0, -1, 1.0))
    dB = np.full(ys.shape, 9.0, F32); dF = np.full(ys.shape, 9.0, F32)
    for dx, dy in COLOR_TAPS:
        mt_ = _tap(m, ys, xs, dx, dy, s)
        d = np.sqrt(((c - _tap(cam, ys, xs, dx, dy, s)) ** 2).sum(-1))
        dB = np.where(mt_ < mfl + 0.04, np.minimum(dB, d), dB)
        dF = np.where(mt_ > 0.96, np.minimum(dF, d), dF)
    ok = (dB < 8.0) & (dF < 8.0)
    key = dB / np.maximum(dB + dF, 1e-3)
    conf = ss(0.05, 0.12, np.maximum(dB, dF)) * ss(0.45, 0.75, np.abs(dB - dF) / np.maximum(dB + dF, 1e-3))
    tgt[ys, xs] = 7.0 * (2.0 * key - 1.0)
    wgt[ys, xs] = np.where(ok, u2[ys, xs] * conf, 0.0)
    return tgt, wgt


def plate_agree(m: np.ndarray, cam: np.ndarray, plg: np.ndarray, sig_s: np.ndarray, pw: int, glob: float,
                where: Optional[np.ndarray] = None) -> np.ndarray:
    """Does the background scan still describe the room HERE (mirror of FS_MLFUSE)? Share of the 8 taps ~18 px round
    this pixel that the model is sure are room and that match the (re-lit) scan; no sure room in reach: ``glob``.
    ``where``: compute only these pixels (the rest = 1)."""
    out = np.ones(m.shape, F32)
    ys, xs = np.nonzero(where if where is not None else np.ones(m.shape, bool))
    if not ys.size:
        return out
    s = pw / 640.0
    ss_ = sig_s[ys, xs] * 1.6
    nb = np.zeros(ys.shape, F32); ok = np.zeros(ys.shape, F32)
    for dx, dy in COLOR_TAPS[8:16]:
        sb = 1 - ss(0.03, 0.08, _tap(m, ys, xs, dx, dy, s))
        dd = np.sqrt(((_tap(cam, ys, xs, dx, dy, s) - _tap(plg, ys, xs, dx, dy, s)) ** 2).sum(-1))
        nb += sb; ok += sb * (1 - ss(3.0, 5.0, dd / ss_))
    out[ys, xs] = np.where(nb > 0.5, ok / np.maximum(nb, 1e-6), glob)
    return out


# ------------------------------------------------------------------------------------------------ person models
# ------------------------------------------------------------------------------------- P9: hands (hand-roi.js)
def islands(person: np.ndarray, skin: Optional[np.ndarray], face: Optional[np.ndarray]) -> np.ndarray:
    """Mirror of KhHandRoi.islands: drop the model's blobs apart from him that are not a person (a dark room's lifted
    noise / a door frame at full confidence). ``person`` 0..1 at the model size; returns a copy."""
    from scipy import ndimage as ndi
    lab, n = ndi.label(person >= 64 / 255.0)
    if n < 2:
        return person
    idx = np.arange(1, n + 1)
    area = ndi.sum(np.ones_like(person), lab, idx)
    sk = ndi.sum((skin > 0.5).astype(F32), lab, idx) if skin is not None else np.zeros(n)
    fc = ndi.sum((face > 0.5).astype(F32), lab, idx) if face is not None else np.zeros(n)
    big = area.max()
    keep = (area == big) | (area >= 0.3 * big) | (fc >= 4) | ((sk >= 0.3 * area) & (area >= 6))
    out = person.copy()
    out[np.isin(lab, idx[~keep])] = 0
    return out


def _skin_like(c: np.ndarray) -> np.ndarray:
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    return (0.299 * r + 0.587 * g + 0.114 * b > 0.2) & (r - g > 0.07) & (g >= b * 0.8) & (r - b > 0.1 * r)


_NO_DETECTOR = object()


def pockets(person: np.ndarray, rgb: np.ndarray, skin: Optional[np.ndarray] = None, face: Optional[np.ndarray] = None,
            lifted: bool = False, hair: Optional[np.ndarray] = None, oval: Any = _NO_DETECTOR) -> np.ndarray:
    """P11 (mirror of KhHandRoi.pockets): enclosed room pockets — a small patch of wall his hand and his face close in
    on, which the person model fills at ≈ 1.0 (no edge test reaches it; no valid scan). A patch of "person" whose
    colour (3×3 mean) matches the sure room's colour nearby (blocks of ≈ 40 camera px, ±4 blocks), mostly bordered by
    him, a good share of that border skin, and clearly unlike the parts of him round it, drops to the room's level.
    ``person`` 0..1 at the model size, ``rgb`` the model's copy of the frame at that size (0..1); ``lifted``: a dark
    frame lifted for the model (a bigger patch and a closer colour match are asked: a dark wristband and a shadowed
    forearm matched the lifted wall). Returns a copy."""
    from scipy import ndimage as ndi
    mh, mw = person.shape
    n = mw * mh
    q = np.clip(np.round(np.asarray(person, F32) * 255), 0, 255).astype(np.int32)
    f = min(int(np.searchsorted(np.cumsum(np.bincount(q.ravel(), minlength=256)), 0.15 * n)), 51)
    room = q < f + 10
    col = ndi.uniform_filter(np.asarray(rgb, F32)[..., :3], size=(3, 3, 1), mode="nearest")
    bw, bh = max(1, int(round(mw / 32))), max(1, int(round(mh / 18)))
    nbx, nby = -(-mw // bw), -(-mh // bh)
    yy, xx = np.mgrid[0:mh, 0:mw]
    bj = (yy // bh) * nbx + (xx // bw)
    bc = np.bincount(bj[room], minlength=nbx * nby).astype(F32)
    bm = np.stack([np.bincount(bj[room], col[..., c][room], minlength=nbx * nby) for c in range(3)], -1) / np.maximum(bc, 1)[:, None]
    ok = bc >= 3
    # each block's room colours within ±4 blocks, as a short list (a mean within 0.01 of one already listed is left out)
    lists = []
    for by_ in range(nby):
        for bx_ in range(nbx):
            L = []
            for v in range(max(0, by_ - 4), min(nby - 1, by_ + 4) + 1):
                for u in range(max(0, bx_ - 4), min(nbx - 1, bx_ + 4) + 1):
                    j = v * nbx + u
                    if not ok[j]:
                        continue
                    c = bm[j].astype(F32)
                    if any(float(((c - e) ** 2).sum()) < 1e-4 for e in L):
                        continue
                    L.append(c)
            lists.append(np.array(L, F32).reshape(-1, 3))
    ys, xs = np.nonzero(q >= 128)
    dB = np.full(ys.shape, 9.0, F32)
    bi = (ys // bh) * nbx + (xs // bw)
    c0 = col[ys, xs]
    for j in np.unique(bi):
        L = lists[j]
        if not len(L):
            continue
        k = bi == j
        dB[k] = np.sqrt(((c0[k][:, None, :] - L[None]) ** 2).sum(-1).min(1))
    cand = np.zeros((mh, mw), bool); dmap = np.zeros((mh, mw), F32)
    k = dB < 0.07
    cand[ys[k], xs[k]] = True; dmap[ys[k], xs[k]] = dB[k]
    if not cand.any():
        return person
    lab, nl = ndi.label(cand)
    idx = np.arange(1, nl + 1)
    area = np.bincount(lab.ravel(), minlength=nl + 1).astype(F32)
    cs = np.stack([np.bincount(lab.ravel(), col[..., c].ravel(), minlength=nl + 1) for c in range(3)], -1)
    sd = np.bincount(lab.ravel(), dmap.ravel(), minlength=nl + 1)
    sk = _skin_like(col)
    if skin is not None:
        sk = sk | (skin > 0.5)
    if face is not None:
        sk = sk | (face > 0.5)
    nRoom = np.zeros(nl + 1); nPers = np.zeros(nl + 1); nSkin = np.zeros(nl + 1); nHair = np.zeros(nl + 1); nUn = np.zeros(nl + 1); sD = np.zeros((4, nl + 1))
    cmean = cs / np.maximum(area, 1)[:, None]
    pers = (q >= 128) & ~cand
    dark = (col * np.array([0.299, 0.587, 0.114], F32)).sum(-1) < 0.2   # his beard / hair (for the both-sides test)
    if oval is not _NO_DETECTOR:   # P12: a dark probe counts as a side (his beard) only near his face — not a watch / sleeve
        dark = dark & near_oval(oval, mw, mh, 1.9)
    for di, (dx, dy) in enumerate(((-1, 0), (1, 0), (0, -1), (0, 1))):
        y0, y1 = max(0, -dy), mh - max(0, dy)
        x0, x1 = max(0, -dx), mw - max(0, dx)
        la = lab[y0:y1, x0:x1]
        jy, jx = np.mgrid[y0:y1, x0:x1]
        jy, jx = jy + dy, jx + dx
        src = la > 0
        r_ = src & ~cand[jy, jx] & (q[jy, jx] < 128)
        p_ = src & pers[jy, jx]
        # his colour there: 3 cells further out (the cell next to the patch is a mix of him and the wall)
        y3, x3 = jy + 3 * dy, jx + 3 * dx
        inb = (y3 >= 0) & (y3 < mh) & (x3 >= 0) & (x3 < mw)
        y3c, x3c = np.clip(y3, 0, mh - 1), np.clip(x3, 0, mw - 1)
        use3 = inb & pers[y3c, x3c]
        ty, tx = np.where(use3, y3c, jy), np.where(use3, x3c, jx)
        nRoom += np.bincount(la[r_], minlength=nl + 1)
        nPers += np.bincount(la[p_], minlength=nl + 1)
        nSkin += np.bincount(la[p_ & sk[ty, tx]], minlength=nl + 1)
        if hair is not None:
            nHair += np.bincount(la[p_ & (hair[ty, tx] > 0.5)], minlength=nl + 1)
        # the sides: with the multiclass classes, only his skin, face or hair (beard) classes — a watch between his hand
        # and a sleeve has clothes on one side; without them, skin-coloured or dark (beard) probes
        side = ((skin[ty, tx] > 0.5) | (face[ty, tx] > 0.5) | (hair[ty, tx] > 0.5)) if (hair is not None and skin is not None and face is not None) else (sk[ty, tx] | dark[ty, tx])
        sD[di] = np.bincount(la[p_ & side], minlength=nl + 1)
        un = np.sqrt(((col[ty, tx] - cmean[la]) ** 2).sum(-1)) > 0.1
        nUn += np.bincount(la[p_ & un], minlength=nl + 1)
    a_ = area[idx]; nP = nPers[idx]; nR = nRoom[idx]; nS = nSkin[idx]
    # clearly unlike him round it: most of the border's probes differ from the patch's mean colour
    # with the multiclass model's hair class: a patch mostly in his hair is a gap in it (not opened), and the sides need
    # only 2 probes each; without it (Balanced) each side needs a fifth of the border (hair highlights look like skin)
    sm = np.full(nP.shape, 2.0) if hair is not None else np.maximum(2, 0.2 * nP)
    noHair = nHair[idx] < 0.4 * np.maximum(nP, 1)
    acc = ((a_ >= (16 if lifted else 12)) & (a_ <= 0.04 * n) & (nR <= 0.25 * (nP + nR)) & (nS >= 0.3 * nP) & (sd[idx] / np.maximum(a_, 1) <= (0.035 if lifted else 0.06))
           & (nUn[idx] >= 0.6 * nP) & (nP > 0) & noHair
           # not a dark patch: in a dark room his hair, an eyebrow or a wristband between skin matches the dark wall
           & ((cmean[idx] * np.array([0.299, 0.587, 0.114], F32)).sum(-1) >= 0.2)
           # closed in BETWEEN him: skin (or his dark beard) on both sides, each ≥ a fifth of the border — left and
           # right, or above and below — not the edge of a sleeve or a gap in his hair (mostly hair round it)
           & (((sD[0, idx] >= sm) & (sD[1, idx] >= sm)) | ((sD[2, idx] >= sm) & (sD[3, idx] >= sm))))
    if not acc.any():
        return person
    out = np.asarray(person, F32).copy()
    okL = np.zeros(nl + 1, bool); okL[idx[acc]] = True
    sel = okL[lab]
    out[sel] = np.minimum(out[sel], f / 255.0)
    # the rim (2 rounds): a cell of "him" next to an opened patch whose colour is nearer the patch than his own colour
    # 3 cells further out is the wall mixed into a blurred finger edge (the grey haze / dark specks left beside it)
    lab = np.where(sel, lab, 0)
    for _ in range(2):
        newL = np.zeros((mh, mw), np.int64)
        free = (q >= 128) & (lab == 0)
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):   # the JS's order: the first direction that opens it wins
            ky, kx = np.mgrid[0:mh, 0:mw]
            jy, jx, hy, hx = ky + dy, kx + dx, ky - 3 * dy, kx - 3 * dx
            inb = (jy >= 0) & (jy < mh) & (jx >= 0) & (jx < mw) & (hy >= 0) & (hy < mh) & (hx >= 0) & (hx < mw)
            L = np.where(inb, lab[np.clip(jy, 0, mh - 1), np.clip(jx, 0, mw - 1)], 0)
            h = col[np.clip(hy, 0, mh - 1), np.clip(hx, 0, mw - 1)]
            dP = np.sqrt(((col - cmean[L]) ** 2).sum(-1)); dH = np.sqrt(((col - h) ** 2).sum(-1))
            hit = free & (newL == 0) & (L > 0) & (dP < dH)
            newL[hit] = L[hit]
        if not newL.any():
            break
        lab = np.where(newL > 0, newL, lab)
        out[newL > 0] = np.minimum(out[newL > 0], f / 255.0)
    return out


def face_oval(det: Optional[Dict[str, Any]], crop: Tuple[int, int, int], W: int, H: int) -> Optional[Tuple[float, float, float, float]]:
    """P12 (mirror of KhHandRoi.faceOval): the face oval (cx, cy, rx, ry in 0..1 of the frame) from a detection on a
    square crop (``det``: score, box [x, y, w, h] and kp [[x, y] × 6] in 0..1 of the crop; crop = x0, y0, side in px):
    the eyes, brows, nose and mouth — inside the cheeks' outer edge, where a hand pocket can sit."""
    if not det or det.get("score", 0) < 0.5:
        return None
    bx, by, bw, bh = det["box"]
    x0, y0, s = crop
    kp = det.get("kp") or []
    ex = 0.25 * (kp[0][0] + kp[1][0]) + 0.5 * kp[3][0] if len(kp) >= 4 else bx + bw / 2
    return ((x0 + ex * s) / W, (y0 + (by + bh / 2) * s) / H, 0.36 * bw * s / W, 0.5 * bh * s / H)


def near_oval(ov: Optional[Tuple[float, float, float, float]], mw: int, mh: int, k: float = 1.0) -> np.ndarray:
    """The cells of an mw×mh grid over the frame inside the oval scaled by k (cell centres; mirror of KhHandRoi.near)."""
    if ov is None:
        return np.zeros((mh, mw), bool)
    cx, cy, rx, ry = ov
    yy, xx = np.mgrid[0:mh, 0:mw]
    return (((xx + 0.5) / mw - cx) / (rx * k)) ** 2 + (((yy + 0.5) / mh - cy) / (ry * k)) ** 2 <= 1.0


def face_guard(person: np.ndarray, ov: Optional[Tuple[float, float, float, float]], pre: Optional[np.ndarray] = None) -> np.ndarray:
    """P12 (mirror of KhHandRoi.faceGuard): the mask is 1 inside the face oval where the model said "him" (≥ 0.5 in the
    cell and its 8 neighbours) before any pass opened something (``pre``; default the mask itself) — the owner's eyes
    went see-through in a dim room; a turned head's oval past his profile stays wall. Returns a copy."""
    if ov is None:
        return person
    from scipy import ndimage as ndi
    out = np.asarray(person, F32).copy()
    b = np.clip(np.round(np.asarray(out if pre is None else pre, F32) * 255), 0, 255) >= 128
    ok = ndi.binary_erosion(b, np.ones((3, 3), bool), border_value=1)
    out[near_oval(ov, out.shape[1], out.shape[0]) & ok] = 1.0
    return out


def face_floor(alpha: np.ndarray, ov: Optional[Tuple[float, float, float, float]], mask: Optional[np.ndarray] = None) -> np.ndarray:
    """P12 (cutout-gl.js u_faceOv): alpha is at least (1 − smoothstep(0.92, 1.05, oval distance)) × smoothstep(0.6, 0.9,
    the guarded mask) — 1 inside his face, nothing past his profile."""
    if ov is None:
        return alpha
    H, W = alpha.shape[:2]
    cx, cy, rx, ry = ov
    yy, xx = np.mgrid[0:H, 0:W]
    e = np.sqrt((((xx + 0.5) / W - cx) / rx) ** 2 + (((yy + 0.5) / H - cy) / ry) ** 2)
    f = 1.0 - ss(0.92, 1.05, e)
    if mask is not None:
        f = f * ss(0.6, 0.9, mt.resize(np.asarray(mask, F32), W, H) if mask.shape[:2] != (H, W) else np.asarray(mask, F32))
    return np.maximum(alpha, f).astype(F32)


def face_crop(person: Optional[np.ndarray], W: int, H: int) -> Tuple[int, int, int]:
    """Where to look for his face (mirror of KhHandRoi.faceCrop): a square of the frame's height round the top of the
    person mask (0..1 at the model size; the last frame's)."""
    s = min(W, H)
    cx = W / 2
    if person is not None:
        mh, mw = person.shape
        rows = np.nonzero((person > 128 / 255).sum(1) >= 3)[0]
        if len(rows):
            y0 = int(rows[0]); y1 = min(mh, y0 + max(2, int(round(0.2 * mh))))
            ys, xs = np.nonzero(person[y0:y1] > 128 / 255)
            if len(xs):
                cx = (xs.mean() + 0.5) / mw * W
    return int(round(max(0, min(W - s, cx - s / 2)))), int(round((H - s) / 2)), s


class FaceFinder:
    """BlazeFace short range (vendor/mediapipe, Apache-2.0) on the LiteRT interpreter: the best face on a 128×128
    picture → {score, box, kp} in 0..1 (the live engine runs the same model through MediaPipe's FaceDetector)."""

    def __init__(self) -> None:
        try:
            from ai_edge_litert.interpreter import Interpreter  # type: ignore
        except ImportError:
            from tflite_runtime.interpreter import Interpreter  # type: ignore
        self._it = Interpreter(model_path=str(MP_DIR / FACE_FILE), num_threads=1)
        self._it.allocate_tensors()
        self._in = self._it.get_input_details()[0]["index"]
        outs = {o["name"]: o["index"] for o in self._it.get_output_details()}
        self._reg, self._cls = outs["regressors"], outs["classificators"]
        an = []
        for stride, k in ((8, 2), (16, 6)):
            g = 128 // stride
            for y in range(g):
                for x in range(g):
                    an += [((x + 0.5) / g, (y + 0.5) / g)] * k
        self._an = np.array(an, F32)

    def __call__(self, img: np.ndarray) -> Optional[Dict[str, Any]]:
        x = mt.resize(np.asarray(img, F32)[..., :3], 128, 128) * 2.0 - 1.0
        self._it.set_tensor(self._in, x[None].astype(F32))
        self._it.invoke()
        reg = self._it.get_tensor(self._reg)[0]
        cls = self._it.get_tensor(self._cls)[0][:, 0]
        i = int(np.argmax(cls))
        score = float(1.0 / (1.0 + math.exp(-max(-80.0, min(80.0, float(cls[i]))))))
        a = self._an[i]
        cx, cy, w, h = reg[i, 0] / 128 + a[0], reg[i, 1] / 128 + a[1], reg[i, 2] / 128, reg[i, 3] / 128
        kp = [[float(reg[i, 4 + 2 * k] / 128 + a[0]), float(reg[i, 5 + 2 * k] / 128 + a[1])] for k in range(6)]
        return {"score": score, "box": [float(cx - w / 2), float(cy - h / 2), float(w), float(h)], "kp": kp}


def hand_roi(skin: np.ndarray, person: np.ndarray, W: int, H: int, face: Optional[np.ndarray] = None) -> Optional[Tuple[int, int, int]]:
    """Mirror of KhHandRoi.find: the square crop (x, y, s) in camera pixels round his raised hand, or None."""
    from scipy import ndimage as ndi
    mh, mw = skin.shape
    sel = (skin > 0.5) & (person > 128 / 255.0)
    lab, n = ndi.label(sel)
    if n == 0:
        return None
    if face is not None and (face > 0.5).any():
        fy, fx = np.where(face > 0.5)
        fx0, fx1, fy0, fy1 = fx.min(), fx.max(), fy.min(), fy.max()
    else:
        fx0 = fx1 = fy0 = fy1 = None
    best = None
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        comp = lab[sl] == i
        area = int(comp.sum())
        if area < 24:
            continue
        y0, x0, y1, x1 = sl[0].start, sl[1].start, sl[0].stop - 1, sl[1].stop - 1
        if fx0 is not None:
            cx, fw = (x0 + x1) / 2, fx1 - fx0 + 1
            if fx0 - 0.15 * fw < cx < fx1 + 0.15 * fw and y0 >= (fy0 + fy1) / 2:
                continue   # his neck under the face
        if best is None or y0 < best[1]:
            best = (i, y0)
    if best is None:
        return None
    i, y0 = best
    sx, sy, kH = W / mw, H / mh, H / 720.0
    comp = lab == i
    rows_top = max(2, int(math.floor(min(330 * kH, max(110 * kH, 0)) / sy + 0.5)))
    cols = np.where(comp[y0:min(mh, y0 + rows_top)].any(0))[0]
    w_top = 0.0
    for y in range(y0, min(mh, y0 + rows_top)):
        xs = np.where(comp[y])[0]
        if xs.size:
            w_top = max(w_top, (xs.max() - xs.min() + 1) * sx)
    hand_h = max(110 * kH, min(330 * kH, w_top * 1.3))
    y_end = min(mh - 1, y0 + int(math.ceil(hand_h / sy)))
    ys, xs = np.where(comp[y0:y_end + 1])
    if xs.size == 0 or cols.size == 0:
        return None
    bx0, bx1, by0, by1 = xs.min() * sx, (xs.max() + 1) * sx, y0 * sy, (y0 + ys.max() + 1) * sy
    big = max(bx1 - bx0, by1 - by0)
    if big > 0.62 * H:
        return None
    rnd = lambda v: int(math.floor(v + 0.5))   # Math.round (JS), not banker's rounding
    s = rnd(min(max(160 * kH, min(big * 1.6, 0.62 * H)), W, H))
    x = rnd((bx0 + bx1) / 2 - s / 2); y = rnd((by0 + by1) / 2 - s / 2)
    return max(0, min(W - s, x)), max(0, min(H - s, y)), s


def merge_roi(m: np.ndarray, m2: np.ndarray, box: Tuple[int, int, int], W: int, H: int, out_w: int = 640) -> np.ndarray:
    """The full-frame mask (model size) upsampled to out_w and the detail pass's crop mask pasted in — faded in over
    the crop's outer 8 %, capped by the full mask's reach (+1.5 of its texels): mirror of FS_MLFUSE mk()/msk()."""
    oh = max(2, int(round(H * out_w / W)))
    mh, mw = m.shape
    up = mt.resize(m.astype(F32), out_w, oh)
    k = max(1, int(round(1.5 * out_w / mw)))
    cap = mt.resize(mt.grey_dilate(m.astype(F32), 1), out_w, oh)
    cap = np.maximum(cap, mt.grey_dilate(up, k))
    x, y, s = box
    fx, fy = out_w / W, oh / H
    X0, Y0 = int(round(x * fx)), int(round(y * fy))
    X1, Y1 = min(out_w, int(round((x + s) * fx))), min(oh, int(round((y + s) * fy)))
    if X1 - X0 < 4 or Y1 - Y0 < 4:
        return up
    r2 = mt.resize(m2.astype(F32), X1 - X0, Y1 - Y0)
    u = (np.arange(X1 - X0) + 0.5) / (X1 - X0); v = (np.arange(Y1 - Y0) + 0.5) / (Y1 - Y0)
    e = np.minimum(np.minimum(u, 1 - u)[None, :], np.minimum(v, 1 - v)[:, None])
    w = ss(0.0, 0.08, e)
    seg = up[Y0:Y1, X0:X1]
    # P10: nor cut a hole where the full mask is sure for 2.5 of its texels all round (FS_MLFUSE capR: a dark watch /
    # sleeve the crop model read as room)
    ero = up.copy(); dd = 2.5 * out_w / mw
    for i in range(8):
        an = i * 0.785398
        ox, oy = int(round(math.cos(an) * dd)), int(round(math.sin(an) * dd))
        sh = np.pad(up, ((abs(oy), abs(oy)), (abs(ox), abs(ox))), mode="edge")[abs(oy) + oy:abs(oy) + oy + oh, abs(ox) + ox:abs(ox) + ox + out_w]
        ero = np.minimum(ero, sh)
    floor = ero * ss(0.8, 0.95, ero)
    up[Y0:Y1, X0:X1] = seg + (np.maximum(np.minimum(r2, cap[Y0:Y1, X0:X1]), floor[Y0:Y1, X0:X1]) - seg) * w
    return up.astype(F32)


class MediaPipeModel:
    """The live engine's person model on a full frame → its confidence mask (model size, e.g. 256×144). The
    multiclass model (P9): its islands dropped, and the raised hand's detail pass merged in (a 640-wide mask then)."""

    def __init__(self, model: str = "landscape", detail: bool = True) -> None:
        self.detail = detail
        self.skip_detail = False   # set per frame: the frame was lifted (a dark room) — no detail pass, as live
        self.model = model if model in MP_FILES else "landscape"
        path = MP_DIR / MP_FILES[self.model]
        self.kind = ""
        self._seg = None
        self._it = None
        err = None
        try:  # the mediapipe package (Windows / macOS / Linux x86_64 / aarch64)
            import mediapipe as mp  # type: ignore
            from mediapipe.tasks.python import BaseOptions, vision  # type: ignore
            opts = vision.ImageSegmenterOptions(base_options=BaseOptions(model_asset_path=str(path)), output_confidence_masks=True,
                                                running_mode=vision.RunningMode.IMAGE)
            self._seg = vision.ImageSegmenter.create_from_options(opts)
            self._mp = mp
            self.kind = "mediapipe"
        except Exception as e:  # not installed, or no GL libraries on a headless box
            err = e
        if self._seg is None:
            try:  # the same .tflite on the LiteRT interpreter (no GL needed)
                from ai_edge_litert.interpreter import Interpreter  # type: ignore
            except ImportError:
                try:
                    from tflite_runtime.interpreter import Interpreter  # type: ignore
                except ImportError:
                    raise RuntimeError(f"neither mediapipe nor ai-edge-litert can run the person model ({err})")
            self._it = Interpreter(model_path=str(path), num_threads=max(1, (os.cpu_count() or 2) - 1))
            self._it.allocate_tensors()
            self._in = self._it.get_input_details()[0]
            self._out = self._it.get_output_details()
            _, self.h, self.w, _ = [int(v) for v in self._in["shape"]]
            self.kind = "litert"
        self.provider = self.kind
        # P12: the face guard (his face oval is always him); none when the detector cannot load
        self.face_oval: Optional[Tuple[float, float, float, float]] = None
        self._last: Optional[np.ndarray] = None
        try:
            self._ff: Optional[FaceFinder] = FaceFinder() if (MP_DIR / FACE_FILE).exists() else None
        except Exception:
            self._ff = None

    def _face(self, frame: np.ndarray) -> Any:
        ff = getattr(self, "_ff", None)   # (a model built without __init__, as in the tests: no face detector)
        if ff is None:
            return _NO_DETECTOR
        H, W = frame.shape[:2]
        x0, y0, s = face_crop(getattr(self, "_last", None), W, H)
        self.face_oval = face_oval(ff(np.asarray(frame, F32)[y0:y0 + s, x0:x0 + s]), (x0, y0, s), W, H)
        return self.face_oval

    def __call__(self, frame: np.ndarray) -> np.ndarray:
        out = self._call(frame)
        self._last = out
        return out

    def _classes(self, frame: np.ndarray) -> np.ndarray:
        """Per-class confidence at the model size (H×W×C; C = 1 for the selfie models, 6 for multiclass)."""
        if self._seg is not None:
            img = self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=np.ascontiguousarray(mt.to_u8(frame)))
            masks = self._seg.segment(img).confidence_masks
            return np.stack([np.asarray(mk.numpy_view(), F32).squeeze() for mk in masks], -1)
        x = mt.resize(frame, self.w, self.h).astype(F32)
        if self.model == "multiclass":
            x = x * 2.0 - 1.0   # the multiclass model reads [-1, 1] (the selfie models [0, 1]) — the P8 bake-off's bug
        self._it.set_tensor(self._in["index"], x[None])
        self._it.invoke()
        out = np.asarray(self._it.get_tensor(self._out[0]["index"]), F32)[0]
        if out.shape[-1] > 1:   # multiclass: logits → softmax (it does not output probabilities)
            e = np.exp(out - out.max(-1, keepdims=True))
            return (e / e.sum(-1, keepdims=True)).astype(F32)
        return np.clip(out, 0, 1).astype(F32)

    def _call(self, frame: np.ndarray) -> np.ndarray:
        ov = self._face(frame)
        g = None if ov is _NO_DETECTOR else ov
        c = self._classes(frame)
        # P11: the model's copy of the frame at its size, for the enclosed-pocket test (pockets)
        rgb = mt.resize(np.asarray(frame, F32)[..., :3], c.shape[1], c.shape[0])
        if c.shape[-1] == 1 or self.model != "multiclass":
            m0 = c[..., 0] if c.shape[-1] == 1 else c[..., -1]
            return face_guard(pockets(m0, rgb, lifted=self.skip_detail, oval=ov), g, m0)
        person = islands(np.clip(1.0 - c[..., 0], 0, 1), c[..., 2], c[..., 3])   # 0 = background
        pre = person.copy()
        # P12: the pockets pass only with a hand / arm (body skin outside the face) in the picture
        if int(((c[..., 2] > 0.5) & (c[..., 3] < 0.5)).sum()) >= 24:
            person = pockets(person, rgb, c[..., 2], c[..., 3], lifted=self.skip_detail, hair=c[..., 1], oval=ov)
        person = face_guard(person, g, pre)
        if not self.detail or self.skip_detail:
            return person
        H, W = frame.shape[:2]
        box = hand_roi(c[..., 2], person, W, H, c[..., 3])
        if box is None:
            return person
        x, y, s = box
        c2 = self._classes(frame[y:y + s, x:x + s])
        return merge_roi(person, np.clip(1.0 - c2[..., 0], 0, 1), box, W, H)


class RvmModel:
    """Robust Video Matting (recurrent): alpha for the whole frame at its own resolution (~720p inference, the
    downsample ratio picks the internal size), upsampled to the camera size."""

    def __init__(self, path: Path, infer_h: int = 720) -> None:
        import onnxruntime as ort  # type: ignore
        prov = [p for p in ("CUDAExecutionProvider", "DmlExecutionProvider", "CoreMLExecutionProvider") if p in ort.get_available_providers()]
        self.sess = ort.InferenceSession(str(path), providers=prov + ["CPUExecutionProvider"])
        self.provider = self.sess.get_providers()[0]
        self.fp16 = "fp16" in path.name
        self.infer_h = infer_h
        self.reset()

    def reset(self) -> None:
        z = np.zeros((1, 1, 1, 1), np.float16 if self.fp16 else F32)
        self.rec = [z, z, z, z]

    def __call__(self, frame: np.ndarray) -> np.ndarray:
        h, w = frame.shape[:2]
        s = min(1.0, self.infer_h / float(h))
        iw, ih = max(64, int(round(w * s))), max(64, int(round(h * s)))
        x = mt.resize(frame, iw, ih).transpose(2, 0, 1)[None]
        x = x.astype(np.float16 if self.fp16 else F32)
        dr = np.array([min(1.0, 512.0 / max(iw, ih))], F32)
        out = self.sess.run(None, {"src": x, "r1i": self.rec[0], "r2i": self.rec[1], "r3i": self.rec[2], "r4i": self.rec[3], "downsample_ratio": dr})
        _, pha, *self.rec = out
        a = np.asarray(pha[0, 0], F32)
        return mt.resize(a, w, h) if (iw, ih) != (w, h) else a


BMV2 = {"file": "bmv2_hd.onnx", "sha256": "6d6c3fbecbc330d070c3d89c7542ef476f849e7d5e7e8c914f85ba5730d744dd"}
BUNDLED_BMV2 = PKG_DIR / "vendor" / "models" / BMV2["file"]


def bmv2_path() -> Optional[Path]:
    """The bundled BackgroundMattingV2 MobileNetV2-HD (MIT, 20 MB, vendor/models/MODELS.md), verified; None if absent."""
    p = BUNDLED_BMV2
    if p.is_file() and (os.environ.get("KHORDEGIR_BMV2_NOCHECK") == "1" or _sha256(p) == BMV2["sha256"]):
        return p
    return None


class Bmv2Model:
    """BackgroundMattingV2 (P9 export engine): the camera frame AND the background scan in, alpha out at full
    resolution — the best matte measured in the P8 bake-off (IoU 0.989, 0.3 % wall in the hand gap). The scan is
    matched to the current exposure / white balance on surely-room pixels first. Its alpha is used as it is (our guided
    filter on top made its edges worse). A frame where the scan no longer describes the room (the light changed — a lamp
    on or off —, the camera moved: the matched residual on the sure room stays large, or the gains drift beyond 1.6×)
    goes to the fallback model (multiclass + the live refinement) instead; ``used`` says which ran. The fallback model's
    sure core is kept in any case (camouflage: a white shirt on a white wall reads as wall to a background matte)."""

    kind = "bmv2"

    def __init__(self, path: Path, plate: np.ndarray, fallback: Any = None) -> None:
        import onnxruntime as ort  # type: ignore
        prov = [p for p in ("CUDAExecutionProvider", "DmlExecutionProvider", "CoreMLExecutionProvider") if p in ort.get_available_providers()]
        o = ort.SessionOptions(); o.log_severity_level = 3
        self.sess = ort.InferenceSession(str(path), o, providers=prov + ["CPUExecutionProvider"])
        self.provider = self.sess.get_providers()[0]
        self.plate = plate.astype(F32)
        self.fallback = fallback
        self.model = "bmv2"
        self.reset()

    def reset(self) -> None:
        self.prev: Optional[np.ndarray] = None
        self.g = np.ones(3, F32)
        self.used = "bmv2"
        self.stale = 0
        self.frames = {"bmv2": 0, "fallback": 0}

    def scan_ok(self, frame: np.ndarray) -> bool:
        """Gain-match the scan on surely-room pixels; False when it no longer describes the room."""
        H, W = frame.shape[:2]
        pl = self.plate if self.plate.shape[:2] == (H, W) else mt.resize(self.plate, W, H)
        self._pl = pl
        sw, sh = 160, max(2, int(round(160 * H / W)))
        f, p = mt.resize(frame, sw, sh), mt.resize(pl, sw, sh)
        if self.prev is not None:
            sure = mt.grey_dilate(mt.resize(self.prev, sw, sh), 4) < 0.05
        else:   # first frame: the frame's outer border (he sits in the middle)
            sure = np.zeros((sh, sw), bool); b = max(2, sw // 12); sure[:, :b] = sure[:, -b:] = True; sure[:b] = True
        if sure.sum() < 40:
            return self.stale < 3
        g = np.median(f[sure], 0) / np.maximum(np.median(p[sure], 0), 1e-3)
        self.g = np.clip(g, 0.3, 3.0).astype(F32)
        res = float(np.median(np.abs(f[sure] - p[sure] * self.g).mean(-1)))
        drift = max(abs(math.log2(max(float(self.g.mean()), 1e-3))), abs(math.log2(max(float(self.g[0] / max(self.g[2], 1e-3)), 1e-3))) * 2)
        bad = res > 0.06 or drift > 0.7
        self.stale = self.stale + 1 if bad else 0
        return self.stale < 3

    def __call__(self, frame: np.ndarray, lifted: Optional[np.ndarray] = None) -> np.ndarray:
        if not self.scan_ok(frame) and self.fallback is not None:
            self.used = "fallback"; self.frames["fallback"] += 1
            m = self.fallback(lifted if lifted is not None else frame)
            return m
        bg = np.clip(self._pl * self.g[None, None, :], 0, 1)
        H, W = frame.shape[:2]
        src = frame
        if (H // 4) * (W // 4) < 5200:   # the HD refiner picks 5000 patches at 1/4 size: a tiny frame is scaled up first
            k = math.sqrt(5200 * 16 / float(H * W)); tw, th = int(math.ceil(W * k / 4) * 4), int(math.ceil(H * k / 4) * 4)
            src, bg = mt.resize(frame, tw, th), mt.resize(bg, tw, th)
        o = self.sess.run(["pha"], {"src": src.transpose(2, 0, 1)[None].astype(F32), "bgr": bg.transpose(2, 0, 1)[None].astype(F32)})[0]
        a = np.clip(o[0, 0], 0, 1).astype(F32)
        if a.shape != (H, W):
            a = mt.resize(a, W, H)
        if self.fallback is not None:
            # camouflage guard: where the person model is SURE of him (a white shirt on a white wall, which a background
            # matte reads as wall), he stays — its sure core only, eroded, so the edges remain BMV2's
            mm = self.fallback(lifted if lifted is not None else frame)
            mm = mt.resize(mm.astype(F32), W, H) if mm.shape[:2] != (H, W) else mm.astype(F32)
            core = np.clip((mm - 0.85) / 0.1, 0, 1)
            core = 1.0 - mt.grey_dilate(1.0 - core, max(2, W // 160))
            a = np.maximum(a, core).astype(F32)
        self.prev = a; self.used = "bmv2"; self.frames["bmv2"] += 1
        return a


def rvm_path(variant: Optional[str] = None) -> Optional[Path]:
    """The owner's local RVM install (models dir), verified against its pinned sha256; None when absent/mismatched."""
    from .presenter_composite import models_dir
    for v in ([variant] if variant else ["fp16", "fp32"]):
        meta = RVM.get(v)
        if not meta:
            continue
        p = models_dir() / meta["file"]
        if p.is_file() and (os.environ.get("KHORDEGIR_RVM_NOCHECK") == "1" or _sha256(p) == meta["sha256"]):
            return p
    return None


def install_rvm(variant: str = "fp16", log: Callable[[str], None] = print, src: Optional[Path] = None) -> Path:
    """One command (``python3 -m khordegir.presenter_composite install-rvm``): download (or copy ``src``) the RVM ONNX into the models dir,
    verify its pinned sha256. GPL-3.0: it stays on his machine, never in the repo or a build."""
    import shutil
    import urllib.request
    from .presenter_composite import models_dir
    meta = RVM[variant]
    dst = models_dir() / meta["file"]
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(".part")
    if src:
        shutil.copyfile(src, tmp)
    else:
        log(f"downloading {meta['file']} (Robust Video Matting, GPL-3.0 — installed locally, never bundled)…")
        with urllib.request.urlopen(meta["url"], timeout=120) as r, tmp.open("wb") as f:
            shutil.copyfileobj(r, f)
    got = _sha256(tmp)
    if got != meta["sha256"]:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"{meta['file']}: sha256 {got[:12]}… does not match the pinned {meta['sha256'][:12]}…")
    os.replace(tmp, dst)
    try:
        import onnxruntime as ort  # type: ignore
        prov = ort.get_available_providers()
        log("onnxruntime providers: " + ", ".join(prov) + ("" if "CUDAExecutionProvider" in prov else
            "  (no CUDA: pip install onnxruntime-gpu for the RTX GPU; RVM also runs on the CPU, slowly)"))
    except ImportError:
        log("onnxruntime is not installed: pip install onnxruntime-gpu (NVIDIA) or onnxruntime")
    log(f"installed {dst} ✓ — the export uses it as the Best (RVM) engine")
    return dst


def export_seg_model(recorded: Optional[str]) -> str:
    """The export's person model. The live choice (Fast / Balanced) is about the laptop's CPU while recording; the
    export has no such limit and is never lower quality than live, so it runs Best (multiclass + the hand detail pass)
    unless KHORDEGIR_EXPORT_SEG names another (P9)."""
    env = os.environ.get("KHORDEGIR_EXPORT_SEG", "").strip().lower()
    if env in MP_FILES:
        return env
    return "multiclass"


def load_engine(engine: str, log: Callable[[str], None], seg_model: str = "auto", plate: Optional[np.ndarray] = None,
                fresh_scan: bool = False) -> Tuple[str, Any]:
    """(kind, model) for the export matte. kind ∈ bmv2 | rvm | mediapipe | modnet | key. Auto (P9): BMV2 when a fresh
    background scan exists (``plate`` + ``fresh_scan``: its camera / size match the recording) > RVM (if installed) >
    the person model (multiclass + the hand detail pass + the live refinement) > MODNet > the room key."""
    engine = (engine or "auto").lower()
    seg_model = export_seg_model(seg_model)
    order = {"auto": ["bmv2", "rvm", "mediapipe", "modnet"], "best": ["bmv2", "rvm", "mediapipe", "modnet"], "bmv2": ["bmv2", "rvm", "mediapipe", "modnet"],
             "rvm": ["rvm", "mediapipe", "modnet"],
             "mediapipe": ["mediapipe", "modnet"], "ml": ["mediapipe", "modnet"], "modnet": ["modnet", "mediapipe"], "key": []}.get(engine, ["mediapipe", "modnet"])
    for k in order:
        try:
            if k == "bmv2":
                p = bmv2_path()
                if p is None or plate is None or not fresh_scan:
                    if engine == "bmv2":
                        log("presenter: BMV2 needs a fresh background scan (Camera panel → Scan background) — using the next engine")
                    continue
                fb = None
                try:
                    fb = MediaPipeModel(seg_model)
                except Exception as e:  # no person model: BMV2 alone (a stale frame then keeps BMV2)
                    log(f"presenter: no fallback person model for BMV2 ({e})")
                m = Bmv2Model(p, plate, fb)
                log(f"presenter: BMV2 matting with the background scan on {m.provider} (fallback: {'person model' if fb else 'none'})")
                return "bmv2", m
            if k == "rvm":
                p = rvm_path()
                if not p:
                    if engine == "rvm":
                        log("presenter: RVM is not installed (python3 -m khordegir.presenter_composite install-rvm) — using the person model")
                    continue
                m = RvmModel(p)
                log(f"presenter: Best (RVM) matting on {m.provider}")
                return "rvm", m
            if k == "mediapipe":
                m = MediaPipeModel(seg_model)
                log(f"presenter: person model (MediaPipe {m.model}, {m.kind}) — the live engine's matte at full resolution")
                return "mediapipe", m
            if k == "modnet":
                from .presenter_composite import load_model
                m = load_model(True, log)
                if m is not None:
                    return "modnet", m
        except Exception as e:  # optional dependency missing / model failed to load
            log(f"presenter: {k} unavailable ({e})")
    log("presenter: no person model available — the room key (live quality)")
    return "key", None


def lamp_logit(L: np.ndarray, m: np.ndarray, y: np.ndarray, prev_y: Optional[np.ndarray], room_y: float, pw: int,
               amount: float = 1.0) -> Tuple[np.ndarray, np.ndarray]:
    """Dark room + lamp capture (docs/CAMERA-SETTINGS-PLAN.md phase 4b; cutout-gl.js FS_MLFUSE u_lamp): only he is lit.
    Low-light temporal denoise of the luma (still pixels average with the last frame's denoised luma), then the
    luminance cue: lit pixels right next to the person model are him, far from him everything is room (even a lamp or a
    window), dark AND unsure near him is room, and the model's confidence beats darkness (dark hair / a black sweater it
    is sure of stay). → (new logit, the denoised luma to keep for the next frame)."""
    yl = y
    if prev_y is not None and prev_y.shape == y.shape:
        dv = y - prev_y
        yl = y + (prev_y - y) * (0.6 * np.exp(-dv * dv / (0.03 * 0.03)))
    # the 8 near taps of the band (5 px at 640 wide), as the shader's BT[0..7]
    bs = pw / 640.0
    dl = m.copy()
    for dx, dy in BAND_TAPS[:8]:
        ox, oy = int(np.floor(dx * bs + 0.5)), int(np.floor(dy * bs + 0.5))
        dl = np.maximum(dl, np.roll(np.roll(_edge_pad_shift(m, ox, oy), 0, 0), 0, 1))
    ry = float(np.clip(room_y, 0.005, 0.25))
    lit = ss(ry * 1.6 + 0.02, ry * 2.6 + 0.07, yl)
    near = ss(0.03, 0.3, dl)
    conf = ss(0.5, 0.8, m)
    Ll = 4.0 * lit * near * (1 - conf) - 6.0 * (1 - near) - 3.0 * (1 - lit) * (1 - ss(0.2, 0.5, m)) * near
    out = np.maximum(L + Ll, 6.0 * conf - 3.0)
    return (L + (out - L) * float(amount)).astype(F32), yl.astype(F32)


def _edge_pad_shift(a: np.ndarray, ox: int, oy: int) -> np.ndarray:
    """a sampled at (x + ox, y + oy) with the edge clamped (the shader's CLAMP_TO_EDGE)."""
    h, w = a.shape
    ys = np.clip(np.arange(h) + oy, 0, h - 1)
    xs = np.clip(np.arange(w) + ox, 0, w - 1)
    return a[ys][:, xs]


def grid_stats(y: np.ndarray, a: np.ndarray, gw: int = 32, gh: int = 18) -> Tuple[np.ndarray, np.ndarray]:
    """The live engine's 32×18 stats grid (cutout-gl.js _statsDraw): per-cell mean luma and mean matte."""
    h, w = y.shape
    ys = np.minimum((np.arange(h) * gh) // h, gh - 1)
    xs = np.minimum((np.arange(w) * gw) // w, gw - 1)
    idx = (ys[:, None] * gw + xs[None, :]).ravel()
    n = np.bincount(idx, minlength=gw * gh).astype(np.float64)
    cy = np.bincount(idx, weights=y.ravel().astype(np.float64), minlength=gw * gh) / np.maximum(n, 1)
    ca = np.bincount(idx, weights=a.ravel().astype(np.float64), minlength=gw * gh) / np.maximum(n, 1)
    return cy.astype(F32), ca.astype(F32)


def lamp_levels(cy: np.ndarray, ca: np.ndarray) -> Tuple[float, float, float]:
    """(room luma, his LIT luma, coverage) from the stats grid — the mirror of KhCutout.lampLevels. The room is the
    matte-weighted mean outside him; his level is the mean of his brightest 15 % of cells (the lamp-lit face and
    hair), NOT his average: a dark sweater fills most of him and dragged the average down to the room's level
    (the synthetic lamp scene: room 0.042, his average 0.08 → Auto-detect never switched on)."""
    cy = np.asarray(cy, F32).ravel()
    ca = np.asarray(ca, F32).ravel()
    sw = float((1 - ca).sum())
    room = float((cy * (1 - ca)).sum() / max(sw, 1e-3))
    me = np.sort(cy[ca > 0.5])[::-1]
    lit = float(me[:max(3, int(np.ceil(0.15 * me.size)))].mean()) if me.size >= 4 else 0.0
    return room, lit, float(ca.mean())


def lamp_auto(room_y: float, lit_y: float, coverage: float, on: bool) -> bool:
    """Capture Auto-detect (cutout-gl.js KhCutout.lampAuto): a dim room with his lit face clearly brighter than it.
    On: room < 0.12 and his lit cells > max(0.15, 3 × room). Off: room > 0.18, or the lit cells < max(0.10, 2 × room)."""
    if coverage <= 0.03:
        return on
    if not on and room_y < 0.12 and lit_y > max(0.15, 3.0 * room_y):
        return True
    if on and (room_y > 0.18 or lit_y < max(0.10, 2.0 * room_y)):
        return False
    return on


# ------------------------------------------------------------------------------------------------ the matte
class MlMatter:
    """Stateful export matte, mirror of KhCutout._mlMatte (+ _plateStats gains). ``alpha(frame, mask)`` → alpha at the
    camera's full resolution. ``mask``: the model's confidence at any size (MediaPipe 256×144, MODNet / RVM full)."""

    def __init__(self, plate: Optional[np.ndarray] = None, noise: Optional[np.ndarray] = None, params: Optional[Dict[str, Any]] = None,
                 proc_w: int = 640) -> None:
        self.p = dict(DEFAULTS)
        self.p.update({k: v for k, v in (params or {}).items() if v is not None})
        self.plate_full = plate
        self.noise_full = noise
        self.proc_w = proc_w
        self.reset()

    def reset(self) -> None:
        self.prev_a: Optional[np.ndarray] = None
        self.prev_y: Optional[np.ndarray] = None
        self.gains = np.ones(3, F32)
        self.s0 = 0.02
        self._plate = None
        self._noise = None
        self.plate_off = 0.5
        self.n = 0
        self.lamp_y: Optional[np.ndarray] = None   # Dark room + lamp: the denoised luma
        self.room_y: Optional[float] = None
        self.lamp_on = False
        self.lit_y: Optional[float] = None

    def _proc(self, frame: np.ndarray) -> Tuple[int, int]:
        h, w = frame.shape[:2]
        pw = min(self.proc_w, w)
        return pw, max(2, int(round(h * pw / w)))

    def alpha(self, frame: np.ndarray, mask: Optional[np.ndarray], soft_model: bool = False, model: str = "") -> np.ndarray:
        """``soft_model``: the mask is already a full-resolution alpha (MODNet / RVM) — no firm logit on it."""
        p = self.p
        H, W = frame.shape[:2]
        pw, ph = self._proc(frame)
        cam = mt.resize(frame, pw, ph)
        y = mt.luma(cam)
        if mask is None:
            m = np.zeros((ph, pw), F32)
        else:
            m = mt.resize(mask.astype(F32), pw, ph) if mask.shape[:2] != (ph, pw) else mask.astype(F32)
        if soft_model:
            L = np.log(np.clip(m, 0.002, 0.998) / (1 - np.clip(m, 0.002, 0.998)))
        else:
            # P11: Best's (multiclass) mask is cut at 0.4 (mirror of cutout-gl.js maskModel): its curly-hair edge sat at 0.4…0.5
            mco = MODEL_CUT.get(model, 0.0)
            mm = np.clip((m - p["mlLo"] + mco) / max(1e-3, p["mlHi"] - p["mlLo"]), 0.002, 0.998)
            L = np.log(mm / (1 - mm))
        # camera motion (frame difference, 4 neighbours, 3× on dark pixels): where he moves the matte may only shrink
        moving = np.zeros(m.shape, F32)
        mo = None
        if self.prev_y is not None and self.prev_y.shape == y.shape:
            mo = np.abs(y - self.prev_y)
            k2 = max(1, int(round(2 * pw / 640)))
            for dy, dx in ((0, k2), (0, -k2), (k2, 0), (-k2, 0)):
                mo = np.maximum(mo, np.abs(np.roll(y, (dy, dx), (0, 1)) - np.roll(self.prev_y, (dy, dx), (0, 1))))
            # dark pixels move by small luma steps (a dark sleeve over a dark room): up to 3× as sensitive there
            mo = mo * (1 + 2 * (1 - ss(0.05, 0.3, np.maximum(y, self.prev_y))))
            moving = ss(0.012, 0.03, mo)
        plate_w = float(p["plateFuse"])
        if self.plate_full is not None and plate_w > 0:
            if self._plate is None or self._plate.shape[:2] != (ph, pw):
                self._plate = mt.resize(self.plate_full, pw, ph)
                self._noise = mt.resize(self.noise_full, pw, ph) if self.noise_full is not None else None
            pl = self._plate
            # exposure / white balance since the scan, on surely-room pixels (far from the model's person)
            sure = mt.grey_dilate(m, max(2, pw // 40)) < 0.06
            if self.n % 4 == 0:
                self.gains = mt.exposure_gains(cam, pl, sure, None if self.n == 0 else self.gains)
            plg = pl * self.gains[None, None, :]
            cm, pm = mt.box(cam, 1), mt.box(plg, 1)
            d = cm - pm
            if self._noise is not None:
                sig = np.maximum(self._noise, 0.004)
            else:
                if sure.sum() > 200 and self.n % 8 == 0:   # the camera's noise, measured on the room (3×3 mean σ)
                    r = (cm - pm)[sure]
                    self.s0 = float(np.clip(1.4826 * np.median(np.abs(r - np.median(r, 0))) * 2.2, 0.004, 0.08))
                sig = np.maximum(self.s0 * (0.35 + np.sqrt(np.maximum(mt.luma(pm), 0))), 0.004)
            s = sig / 2.2 + 0.012
            z = np.sqrt((d * d).sum(-1)) / s * float(p["sensitivity"])
            fg = ss(2.5, 6.0, z)
            dil = np.maximum(mt.grey_dilate(m, max(1, int(round(3 * pw / 256)))), m)
            band = ss(0.03, 0.3, dil + (m - dil) * moving)      # moving: the model's own extent, never dilated
            core = ss(0.93, 0.99, m)
            rt = mt.luma(cm) / np.maximum(mt.luma(pm), 0.02)
            cn = cm / np.maximum(cm.sum(-1, keepdims=True), 1e-3)
            pn = pm / np.maximum(pm.sum(-1, keepdims=True), 1e-3)
            shade = ss(0.22, 0.38, rt) * (1 - ss(0.93, 0.985, rt)) * (1 - ss(0.012, 0.03, np.sqrt(((cn - pn) ** 2).sum(-1))))
            # the scan may ADD only where the sure room round this pixel still matches it (a stale scan kept the wall
            # between his hand and head); globally: the share of room cells that match (plate_off)
            if self.n % 8 == 0 and sure.sum() > 200:
                off = (np.abs(cm - pm).mean(-1)[sure] > 0.09).mean()
                self.plate_off = 0.7 * self.plate_off + 0.3 * float(off)
            add = fg * band * (1 - shade)
            agree = plate_agree(m, cam, plg, s, pw, 1.0 - self.plate_off, add > 0)
            L = L + plate_w * (5.0 * add * ss(0.6, 0.9, agree) - 9.0 * (1 - fg) * (1 - 0.85 * core))
        bt = float(p.get("bandTight", 1.0))
        if bt > 0 and mask is not None:
            # the model's weak guesses far from its sure person are not him (a colour test against its sure room /
            # person nearby was tried and dropped: it thinned every edge by a pixel, IoU −0.0008 on the test clip)
            L = L - bt * 3.0 * far_guess(m, pw)
        ct = float(p.get("colorChoke", 1.0))
        mfl = mask_floor(mask) if mask is not None and not soft_model and p.get("maskFloor", 1) != 0 else 0.0
        if ct > 0 and mask is not None and not soft_model:
            L = L - ct * 7.0 * color_choke(m, cam, y, pw, mfl)
        kt = float(p.get("colorKey", 1.0))
        if kt > 0 and mask is not None and not soft_model:
            tgt, wk = color_key(m, cam, pw, mfl)
            L = L + (tgt - L) * (kt * wk)
        cap = str(p.get("capture") or "")
        if cap in ("dark-room", "auto") and mask is not None:
            # the room's brightness and his LIT level on the live engine's 32×18 grid, weighted by the last matte
            # (live: _stats reads the matte it drew; the first frame: the person model), smoothed as live
            prev = self.prev_a if self.prev_a is not None and self.prev_a.shape == y.shape else m
            ry, py, cov = lamp_levels(*grid_stats(y, prev))
            self.room_y = ry if self.room_y is None else self.room_y * 0.7 + ry * 0.3
            self.lit_y = py
            self.lamp_on = lamp_auto(self.room_y, py, cov, self.lamp_on)
            if cap == "dark-room" or self.lamp_on:
                L, self.lamp_y = lamp_logit(L, m, y, self.lamp_y, self.room_y, pw)
        a = 1.0 / (1.0 + np.exp(-L))
        if mask is None and self.plate_full is None:
            a = np.zeros_like(a)
        tmp = float(np.clip(p["mlTemporal"], 0, 0.9))
        if self.prev_a is not None and self.prev_a.shape == a.shape and tmp > 0 and mo is not None:
            # anything moving takes the new value; where the picture moves the hold may only shrink the matte
            k = (1 - tmp) + tmp * ss(0.012, 0.045, mo)
            held = self.prev_a + (a - self.prev_a) * k
            a = held + (np.minimum(held, a) - held) * moving
        self.prev_a, self.prev_y = a.astype(F32), y
        self.n += 1
        # fast guided filter: coefficients at the processing size, applied to the full-resolution picture
        r = max(1, min(8, int(round(float(p["gfRadius"]) * pw / 640))))
        eps = gf_eps(float(p["gfEps"]), float(y.mean()), p.get("gfAdapt", 1))
        if p.get("gfColor", 1):
            A3, B = color_gf_coef(cam - 0.5, a, r, eps)
            if (W, H) != (pw, ph):
                A3 = np.stack([mt.resize(A3[..., k], W, H) for k in range(3)], -1); B = mt.resize(B, W, H)
                C = frame - 0.5
            else:
                C = cam - 0.5
            out = np.clip((A3 * C).sum(-1) + B, 0, 1)
            return ss(float(p["edgeLo"]), float(p["edgeHi"]), out).astype(F32)
        I = y - 0.5
        mI, mp_ = mt.box(I, r), mt.box(a, r)
        cov = mt.box(I * a, r) - mI * mp_
        var = np.maximum(mt.box(I * I, r) - mI * mI, 0)
        A = cov / (var + eps)
        B = mp_ - A * mI
        A, B = mt.box(A, r), mt.box(B, r)
        if (W, H) != (pw, ph):
            A, B = mt.resize(A, W, H), mt.resize(B, W, H)
            Y = mt.luma(frame) - 0.5
        else:
            Y = I
        out = np.clip(A * Y + B, 0, 1)
        return ss(float(p["edgeLo"]), float(p["edgeHi"]), out).astype(F32)


def gf_eps(eps0: float, mean_luma: float, adapt: Any = 1) -> float:
    """P13 (mirror of cutout-gl.js): the guided filter's eps follows the scene's brightness — an edge's contrast scales
    with the exposure, so a dim room's edges fell under a fixed eps and back to the blocky mask; floor 0.35× (0.15× let
    a very dark room's sensor noise widen the halo)."""
    if not adapt:
        return eps0
    return eps0 * max(0.35, min(1.0, (max(mean_luma, 1e-3) / 0.42) ** 2))


def color_gf_coef(I: np.ndarray, p: np.ndarray, r: int, eps: float) -> Tuple[np.ndarray, np.ndarray]:
    """P13 colour guided filter (He et al. 2010 §3.5; mirror of FS_GFPACK3 / FS_GFCOEF3): I = the picture − 0.5 (H×W×3),
    p = the fused matte → smoothed coefficients (a: H×W×3, b: H×W); alpha = a·(I) + b."""
    b_ = lambda x: mt.box(x.astype(F32), r)
    mi = np.stack([b_(I[..., k]) for k in range(3)], -1); mp_ = b_(p)
    S = np.empty(p.shape + (3, 3), F32)
    for i in range(3):
        for j in range(i, 3):
            v = b_(I[..., i] * I[..., j]) - mi[..., i] * mi[..., j]
            if i == j:
                v = np.maximum(v, 0) + eps
            S[..., i, j] = S[..., j, i] = v
    cv = np.stack([b_(I[..., k] * p) - mi[..., k] * mp_ for k in range(3)], -1)
    a = np.linalg.solve(S, cv[..., None])[..., 0].astype(F32)
    bb = mp_ - (a * mi).sum(-1)
    a = np.stack([b_(a[..., k]) for k in range(3)], -1)
    return a, b_(bb)


def no_person(alpha: np.ndarray) -> bool:
    """Nobody in the picture (the export mirror of the live no-person fallback): < 1 % of the frame."""
    return float((mt.resize(alpha, 64, 36) > 0.5).mean()) < 0.01


# ------------------------------------------------------------------------------------------------ the looks
class RoomBlur:
    """The real room behind him, blurred (Blur background) or dimmed + desaturated (Dim & blur): normalised
    convolution weighted by (1 − his matte, slightly grown) so his colour never bleeds into the blur, plus the live
    engine's strong temporal average (the room stays still and noise-free)."""

    def __init__(self) -> None:
        self.prev: Optional[np.ndarray] = None

    def __call__(self, frame: np.ndarray, alpha: np.ndarray, mode: str, p: Dict[str, Any], polish: float) -> np.ndarray:
        H, W = frame.shape[:2]
        rw, rh = 320, max(2, int(round(320 * H / W)))
        a = mt.grey_dilate(mt.resize(alpha, rw, rh), 3)
        w = (1 - a) ** 2
        c = mt.resize(frame, rw, rh)
        strength = float(np.clip(p.get("bgBlur", 0.6), 0, 1))
        sig = 1.5 + strength * 13
        num = mt.gauss(c * w[..., None], sig)
        den = mt.gauss(w, sig)
        wide_n, wide_d = mt.gauss(c * w[..., None], sig * 4), mt.gauss(w, sig * 4)
        wide = np.where(wide_d[..., None] > 0.002, wide_n / np.maximum(wide_d, 1e-6)[..., None], 0.3)
        rb = np.where(den[..., None] > 0.02, num / np.maximum(den, 1e-6)[..., None], wide)
        lo = (den > 0.002) & (den <= 0.02)
        rb[lo] = (wide + (num / np.maximum(den, 1e-6)[..., None] - wide) * (den / 0.02)[..., None])[lo]
        if self.prev is not None and self.prev.shape == rb.shape:
            k0 = float(np.clip(p.get("bgStill", 0.2), 0.05, 1))
            dd = np.sqrt(((rb - self.prev) ** 2).sum(-1))
            k = k0 + (0.6 - k0) * ss(0.08, 0.25, dd)
            rb = self.prev + (rb - self.prev) * k[..., None]
        self.prev = rb.astype(F32)
        out = mt.resize(rb, W, H)
        self.raw = out.astype(F32)   # the blurred room before dim / vignette: what an edge pixel of him holds (room_unmix)
        if mode == "dim":
            y = mt.luma(out)[..., None]
            out = y + (out - y) * (1 - float(p.get("bgDesat", 0.55)))
            out = out * (1 - float(p.get("bgDim", 0.45)))
        yy, xx = np.mgrid[0:H, 0:W].astype(F32)
        vc = np.hypot((xx / W - 0.5), (yy / H - 0.5) * 0.75) * 1.4
        out = out * (1 - (0.10 + (0.25 if mode == "dim" else 0)) * polish * ss(0.35, 0.95, vc))[..., None]
        out = out * (1 + (np.array([0.985, 1.0, 1.02], F32) - 1) * polish)
        return np.clip(out, 0, 1).astype(F32)


def room_unmix(pic: np.ndarray, alpha: np.ndarray, room_raw: np.ndarray) -> np.ndarray:
    """His edge pixels over his own room (Blur / Dim & blur, P9): they hold his colour AND the sharp room behind; the room
    drawn there is blurred, and in Dim darkened + desaturated — so the room is taken out of the edge (F = (I − (1−α)·R)/α,
    R = the blurred room without him) before the drawn room goes in. Without it, a light band of undimmed wall glowed round
    him in Dim & blur. Out-of-range colours (the matte too soft on his real skin) take his own nearby colour (unmix_edges)."""
    return mt.unmix_edges(pic, alpha, room_raw, 1.0)


def room_choke(cam: np.ndarray, alpha: np.ndarray, room_raw: np.ndarray) -> np.ndarray:
    """Mirror of the FS_COMP room choke (P9): the soft tail of the matte on pixels that look just like the (blurred)
    room there is the room — it glowed as a light band round him in Dim & blur."""
    d2 = ((cam - room_raw) ** 2).sum(-1)
    like = np.exp(-d2 / (2 * 0.045 ** 2))
    return (alpha * (1 - like * (1 - np.clip((alpha - 0.5) / 0.4, 0, 1)))).astype(F32)


def polish(c: np.ndarray, alpha: np.ndarray, strength: float, face: Optional[Tuple[float, float, float]] = None) -> np.ndarray:
    """Presenter polish (natural, not a beauty filter) — mirror of the live shader: a light 3×3 bilateral on the
    skin's sensor noise, the 2-px detail lifted a little, gentle S-curve contrast, a touch of warmth, a soft key-light
    falloff toward the face."""
    if strength <= 0:
        return c
    H, W = c.shape[:2]
    acc = np.zeros_like(c)
    ws = np.zeros(c.shape[:2], F32)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            t = np.roll(c, (dy, dx), (0, 1))
            d = t - c
            w = np.exp(-(d * d).sum(-1) / (2 * 0.03 * 0.03))
            acc += t * w[..., None]
            ws += w
    dn = acc / ws[..., None]
    ring = 0.25 * (np.roll(c, 2, 1) + np.roll(c, -2, 1) + np.roll(c, 2, 0) + np.roll(c, -2, 0))
    out = c + (dn - c) * 0.45 * strength + np.clip(dn - ring, -0.06, 0.06) * 0.35 * strength
    cc = np.clip(out, 0, 1)
    out = out + (cc * cc * (3 - 2 * cc) - out) * 0.14 * strength
    out = out * (1 + (np.array([1.025, 1.004, 0.975], F32) - 1) * strength)
    if face is not None:
        fx, fy, fr = face
        yy, xx = np.mgrid[0:H, 0:W].astype(F32)
        fd = np.hypot((xx / W - fx) * (W / H), (yy / H - fy)) / max(fr, 0.05)
        out = out * (1 + 0.05 * strength * (1 - ss(0.4, 1.8, fd)) - 0.05 * strength * ss(1.6, 3.4, fd))[..., None]
    return np.where(alpha[..., None] > 0.01, out, c).astype(F32)


def face_from_bbox(bbox) -> Tuple[float, float, float]:
    """(x, y, radius) of the face in 0..1 frame coordinates from the person's box (head ≈ the top of the box)."""
    x0, y0, x1, y1 = bbox
    w = max(0.05, x1 - x0)
    return ((x0 + x1) / 2, y0 + 0.22 * w * 16 / 9, 0.22 * w)
