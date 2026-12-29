"""Presenter Studio — photographic "plate" sets: a real dark room behind the presenter (docs/DARK-STUDIO-SET-PLAN.md).

The procedural sets (presenter_sets.py) are paintings; a plate set is a *photograph* of a real, dimly lit room:

* source: a CC0 HDRI (Poly Haven, linear light, unclipped practicals) — downloaded once, SHA-256 pinned, never
  committed (~100 MB). Only the baked 1920×1080 plates are in the repo.
* a rectilinear "lens" view is re-projected out of the panorama (yaw / pitch / horizontal field of view)
* the camera is focused on the presenter, ~1 m away: the room is out of focus. The lens blur is a disc (aperture)
  kernel convolved on the *linear HDR* picture, so the practical lights become real bokeh discs, as through a lens;
  the floor (nearer the lens) a little blurrier than the wall
* exposed down so the room is dim and the practicals still glow, white-balanced and graded per look, filmic
  tone-map, a soft vignette and fine film grain baked in

``python -m khordegir.presenter_plates`` (or ``khordegir presenter plates``) re-bakes every plate set into
``khordegir/assets/presenter/sets/<id>/`` (bg.jpg, thumb.jpg, set.json). Needs the HDRI (downloaded) and an .hdr
reader: OpenCV (``pip install opencv-python-headless``) or the small Radiance decoder below.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import shutil
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import numpy as np

from .presenter_sets import OUT_DIR

F32 = np.float32

# ---------------------------------------------------------------------------------------------------- the source
HDRIS: Dict[str, Dict[str, str]] = {
    "colorful_studio": {
        "name": "Colorful Studio",
        "url": "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/8k/colorful_studio_8k.hdr",
        "sha256": "cce42bcff0dc2118fe90d0fecbb66ba597e28a00134b73e91c60602b41c84064",
        "page": "https://polyhaven.com/a/colorful_studio",
        "author": "Sergej Majboroda",
        "licence": "CC0 1.0 (public domain dedication) — https://polyhaven.com/license",
    },
}

# Each look is one view of the room. Directions are in the panorama's own azimuth (degrees, 0 = its left edge),
# ``light`` is the key light the presenter receives from the room (dir: x right, y down; screen space).
PLATES: Dict[str, Dict[str, Any]] = {
    "dark-studio": {
        "name": "Dark studio", "hdri": "colorful_studio", "yaw": 152.0, "pitch": 2.0, "fov": 58.0,
        "ev": -2.45, "wb": [1.0, 0.96, 0.90], "sat": 0.78, "chromaCap": 0.25, "contrast": 1.06, "lift": 0.010,
        "blur": 21.0, "blurFloor": 30.0, "vignette": 0.42, "grain": 0.010,
        "light": {"dir": [-0.62, -0.42], "color": [1.0, 0.93, 0.84]},
        "pos": "center", "mood": "dark natural studio: charcoal brick, dim plaster wall, a floor lamp",
    },
    "dark-studio-warm": {
        "name": "Dark studio – warm lamp", "hdri": "colorful_studio", "yaw": 333.0, "pitch": 3.0, "fov": 60.0,
        "ev": -2.0, "wb": [1.0, 0.96, 0.90], "sat": 0.80, "contrast": 1.05, "lift": 0.010,
        "chromaCap": 0.8, "blur": 21.0, "blurFloor": 30.0, "vignette": 0.42, "grain": 0.011,
        "light": {"dir": [0.55, -0.55], "color": [1.0, 0.80, 0.58]},
        "pos": "center", "mood": "dark studio at night: warm Edison bulbs and a softly lit shelf behind",
    },
    "dark-studio-cool": {
        "name": "Dark studio – cool", "hdri": "colorful_studio", "yaw": 244.0, "pitch": 2.0, "fov": 58.0,
        "ev": -2.9, "wb": [0.86, 0.95, 1.10], "sat": 0.62, "chromaCap": 0.5, "contrast": 1.05, "lift": 0.010,
        "blur": 25.0, "blurFloor": 34.0, "vignette": 0.45, "grain": 0.010,
        "light": {"dir": [-0.70, -0.30], "color": [0.88, 0.94, 1.0]},
        "pos": "center", "mood": "dark studio, blue hour: plank wall, a plant, cool window light",
    },
}


def cache_dir() -> Path:
    return Path(os.environ.get("KHORDEGIR_HDRI_DIR") or (Path.home() / ".khordegir" / "hdri"))


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def fetch_hdri(hid: str, log: Callable[[str], None] = print) -> Path:
    src = HDRIS[hid]
    p = cache_dir() / f"{hid}_8k.hdr"
    if p.is_file() and _sha256(p) == src["sha256"]:
        return p
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".part")
    log(f"plates: downloading {src['name']} HDRI ({src['licence'].split(' ')[0]}, ~100 MB, once)…")
    with urllib.request.urlopen(src["url"], timeout=120) as r, tmp.open("wb") as f:
        shutil.copyfileobj(r, f)
    if _sha256(tmp) != src["sha256"]:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"{hid}: the downloaded HDRI did not match its checksum")
    os.replace(tmp, p)
    return p


def read_hdr(path: Path) -> np.ndarray:
    """Radiance .hdr → H×W×3 float32 linear RGB (OpenCV when installed, else a pure-numpy RLE decoder)."""
    try:
        import cv2  # type: ignore
        im = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
        if im is not None:
            return np.ascontiguousarray(im[..., ::-1]).astype(F32)
    except ImportError:
        pass
    return _read_rgbe(path)


def _read_rgbe(path: Path) -> np.ndarray:
    data = path.read_bytes()
    i = 0
    while True:  # header lines up to an empty line
        j = data.index(b"\n", i)
        line = data[i:j]
        i = j + 1
        if not line.strip():
            break
    j = data.index(b"\n", i)
    dims = data[i:j].split()
    i = j + 1
    h, w = int(dims[1]), int(dims[3])
    buf = np.frombuffer(data, np.uint8)
    out = np.empty((h, w, 4), np.uint8)
    for y in range(h):
        if buf[i] != 2 or buf[i + 1] != 2:  # flat (old-style) scanlines
            out[y] = buf[i:i + w * 4].reshape(w, 4)
            i += w * 4
            continue
        i += 4
        for c in range(4):
            x = 0
            row = out[y, :, c]
            while x < w:
                n = int(buf[i]); i += 1
                if n > 128:
                    n -= 128
                    row[x:x + n] = buf[i]; i += 1
                else:
                    row[x:x + n] = buf[i:i + n]; i += n
                x += n
    e = out[..., 3].astype(np.int32)
    f = np.where(e > 0, np.ldexp(1.0, e - 136), 0.0).astype(F32)
    return out[..., :3].astype(F32) * f[..., None]


# ---------------------------------------------------------------------------------------------------- the optics
def bilinear(img: np.ndarray, u: np.ndarray, v: np.ndarray, wrap_x: bool = True) -> np.ndarray:
    H, W = img.shape[:2]
    x0 = np.floor(u).astype(np.int64); y0 = np.floor(v).astype(np.int64)
    fx = (u - x0).astype(F32)[..., None]; fy = (v - y0).astype(F32)[..., None]
    x1 = x0 + 1
    if wrap_x:
        x0 %= W; x1 %= W
    else:
        x0 = np.clip(x0, 0, W - 1); x1 = np.clip(x1, 0, W - 1)
    y1 = np.clip(y0 + 1, 0, H - 1); y0 = np.clip(y0, 0, H - 1)
    a = img[y0, x0] * (1 - fx) + img[y0, x1] * fx
    b = img[y1, x0] * (1 - fx) + img[y1, x1] * fx
    return (a * (1 - fy) + b * fy).astype(F32)


def rectilinear(pano: np.ndarray, yaw: float, pitch: float, fov: float, w: int = 1920, h: int = 1080) -> np.ndarray:
    """A pinhole-lens view out of an equirectangular panorama (yaw: azimuth in degrees from the pano's left edge)."""
    f = w / 2 / math.tan(math.radians(fov) / 2)
    xs, ys = np.meshgrid(np.arange(w, dtype=F32) - w / 2 + 0.5, np.arange(h, dtype=F32) - h / 2 + 0.5)
    d = np.stack([xs, -ys, np.full_like(xs, f)], -1)
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    p = math.radians(pitch)
    dy = d[..., 1] * math.cos(p) + d[..., 2] * math.sin(p)
    dz = -d[..., 1] * math.sin(p) + d[..., 2] * math.cos(p)
    lon = np.arctan2(d[..., 0], dz) + math.radians(yaw)
    lat = np.arcsin(np.clip(dy, -1, 1))
    H, W = pano.shape[:2]
    u = (lon / (2 * math.pi) % 1.0) * W - 0.5
    v = (0.5 - lat / math.pi) * H - 0.5
    return bilinear(pano, u, v)


def disc_kernel(radius: float, soft: float = 1.0) -> np.ndarray:
    """An aperture: a disc with an anti-aliased rim and a faint bright edge (as real out-of-focus highlights have)."""
    r = int(math.ceil(radius + 2))
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1].astype(F32)
    d = np.sqrt(xx * xx + yy * yy)
    k = np.clip(radius + 0.5 * soft - d, 0, soft) / soft
    k *= 1 + 0.18 * np.clip((d / max(radius, 1)) ** 4, 0, 1)
    return (k / k.sum()).astype(F32)


def convolve_fft(img: np.ndarray, k: np.ndarray) -> np.ndarray:
    """2-D convolution, edges clamped (pad by reflection), every channel."""
    H, W = img.shape[:2]
    r = k.shape[0] // 2
    pad = np.pad(img, ((r, r), (r, r)) + ((0, 0),) * (img.ndim - 2), mode="reflect")
    ph, pw = pad.shape[:2]
    fh, fw = 1 << (ph - 1).bit_length(), 1 << (pw - 1).bit_length()
    K = np.fft.rfft2(k, (fh, fw))
    chans = [pad] if pad.ndim == 2 else [pad[..., c] for c in range(pad.shape[2])]
    out = []
    for c in chans:
        o = np.fft.irfft2(np.fft.rfft2(c, (fh, fw)) * K, (fh, fw))
        out.append(o[2 * r:2 * r + H, 2 * r:2 * r + W])
    res = out[0] if pad.ndim == 2 else np.stack(out, -1)
    return np.maximum(res, 0).astype(F32)


def lens_blur(lin: np.ndarray, radius: float, radius_floor: Optional[float] = None, floor_from: float = 0.62) -> np.ndarray:
    """Depth of field on linear light: the wall at ``radius`` px, blending to ``radius_floor`` toward the bottom."""
    a = convolve_fft(lin, disc_kernel(radius))
    if not radius_floor or radius_floor <= radius:
        return a
    b = convolve_fft(lin, disc_kernel(radius_floor))
    h = lin.shape[0]
    t = np.clip((np.arange(h, dtype=F32) / h - floor_from) / (1 - floor_from), 0, 1) ** 1.3
    return (a * (1 - t[:, None, None]) + b * t[:, None, None]).astype(F32)


def filmic(x: np.ndarray) -> np.ndarray:
    """ACES-like filmic curve (Narkowicz fit) → display-referred 0..1 sRGB."""
    x = np.maximum(x, 0)
    y = (x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14)
    y = np.clip(y, 0, 1)
    return np.where(y <= 0.0031308, 12.92 * y, 1.055 * np.power(y, 1 / 2.4) - 0.055).astype(F32)


def vignette(w: int, h: int, amount: float, cx: float = 0.5, cy: float = 0.45) -> np.ndarray:
    """Multiplier (h×w): 1 in the middle, ``1 - amount`` in the far corners, a smooth natural lens fall-off."""
    yy, xx = np.mgrid[0:h, 0:w].astype(F32)
    d = np.sqrt(((xx / w - cx) / 0.75) ** 2 + ((yy / h - cy) / 0.75 * (h / w) * 1.6) ** 2)
    return (1 - amount * np.clip(d, 0, 1.2) ** 2.4 / 1.2 ** 2.4).astype(F32)


def film_grain(h: int, w: int, amount: float, rng: np.random.Generator) -> np.ndarray:
    """Fine luminance grain (h×w, mean 0), slightly clumped like a sensor's (not single-pixel white noise)."""
    from .matting import gauss
    g = rng.normal(0, 1, (h, w)).astype(F32)
    g = 0.7 * g + 0.6 * gauss(g, 0.7)
    return g * amount


def bake_plate(pid: str, pano: Optional[np.ndarray] = None, w: int = 1920, h: int = 1080, log: Callable[[str], None] = print) -> Dict[str, Any]:
    """The plate picture (h×w×3 sRGB 0..1) and its set.json for one look."""
    P = PLATES[pid]
    if pano is None:
        pano = read_hdr(fetch_hdri(P["hdri"], log))
    s = w / 1920.0
    lin = rectilinear(pano, P["yaw"], P["pitch"], P["fov"], w, h)
    lin = lin * (2.0 ** P["ev"]) * np.asarray(P["wb"], F32)
    lin = lens_blur(lin, P["blur"] * s, P["blurFloor"] * s)
    img = filmic(lin)
    y = (0.299 * img[..., 0] + 0.587 * img[..., 1] + 0.114 * img[..., 2])[..., None]
    img = y + (img - y) * P["sat"]
    # loud furniture (a yellow sofa, a pink chair) would pull the eye off the presenter: compress strong chroma only
    cap = float(P.get("chromaCap", 1.0))
    if cap < 1.0:
        ch = np.abs(img - y).max(-1, keepdims=True)
        k = np.where(ch > 0.04, (0.04 + (ch - 0.04) * cap) / np.maximum(ch, 1e-4), 1.0)
        img = y + (img - y) * k
    img = np.clip((img - 0.18) * P["contrast"] + 0.18, 0, 1)
    img = P["lift"] + img * (1 - P["lift"])
    img = img * vignette(w, h, P["vignette"])[..., None]
    rng = np.random.default_rng(sum(map(ord, pid)) * 7919)
    img = img + film_grain(h, w, P["grain"], rng)[..., None] * (0.35 + 0.65 * np.sqrt(np.clip(img, 0, 1)))
    img = np.clip(img, 0, 1).astype(F32)
    src = HDRIS[P["hdri"]]
    meta = {"name": P["name"], "kind": "plate", "light": P["light"], "pos": P["pos"], "deskY": 1.0, "grain": P["grain"],
            "flicker": 0.0, "mood": P["mood"], "breathe": 0.004,
            "source": {"title": src["name"], "author": src["author"], "url": src["page"], "file": src["url"], "sha256": src["sha256"],
                       "view": {"yaw": P["yaw"], "pitch": P["pitch"], "fov": P["fov"]}},
            "licence": f"Photograph: '{src['name']}' HDRI by {src['author']}, Poly Haven, {src['licence']}; "
                       "re-projected, lens-blurred and graded by khordegir/presenter_plates.py (MIT)"}
    return {"bg": img, "meta": meta}


def write_plate(pid: str, L: Dict[str, Any], out_dir: Path = OUT_DIR) -> Path:
    from PIL import Image
    d = out_dir / pid
    d.mkdir(parents=True, exist_ok=True)
    img = L["bg"]
    h, w = img.shape[:2]
    u8 = (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)
    Image.fromarray(u8).save(d / "bg.jpg", quality=93, subsampling=0, optimize=True)
    Image.fromarray(u8).resize((480, 270), Image.LANCZOS).save(d / "thumb.jpg", quality=88)
    for k in ("mid", "fg"):
        (d / f"{k}.png").unlink(missing_ok=True)
    meta = dict(L["meta"])
    meta.update(id=pid, size=[w, h], layers={"bg": "bg.jpg"}, mean=[round(float(v), 4) for v in img.reshape(-1, 3).mean(0)])
    (d / "set.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    return d


def render_all(out_dir: Path = OUT_DIR, ids: Optional[List[str]] = None, log: Callable[[str], None] = print) -> List[Path]:
    out, panos = [], {}
    for pid in ids or list(PLATES):
        hid = PLATES[pid]["hdri"]
        if hid not in panos:
            panos[hid] = read_hdr(fetch_hdri(hid, log))
        out.append(write_plate(pid, bake_plate(pid, panos[hid], log=log), out_dir))
        log(f"plates: {pid} → {out[-1]}")
    return out


if __name__ == "__main__":  # pragma: no cover
    import sys
    render_all(ids=sys.argv[1:] or None)
