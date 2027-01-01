"""Presenter Studio — the export pass: redo the cutout at full quality from the raw camera and composite it at
1920×1080 (docs/PRESENTER-STUDIO-PLAN.md §4.3).

    khordegir presenter composite <take> [--visuals visuals.mp4] [--out out.mp4] [--quality hq|fast] [--no-model]

Per frame: MODNet portrait matting (ONNX, Apache-2.0, downloaded once to ~/.khordegir/models, SHA-256 pinned) fused
with the white-wall key (matting.py) → guided refine → temporal → the same look as live: de-halo, white balance from the
wall, exposure match, relight + rim, light wrap, shadow, alpha gamma (no white rim on Black / Neutral), grain; placed by
the same framing rules; over the beat's background (crisp stage frame, a set, an image, a colour, a blurred stage).
No model / no onnxruntime → the key + guided filter alone ("live-quality matte"), logged.

Inside Finish (finish.py) it is the ``presenter`` step after ``visuals``: chunked in 10-second segments in the step's
checkpoint folder, so a crash resumes where it stopped.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import shutil
import subprocess
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple

import numpy as np

from . import camera_sw
from . import matting as mt
from . import presenter_integrate as pi
from . import presenter_ml as pml
from . import presenter_studio as ps
from . import pro_camera as pro
from . import smart_look as sl
from .ffstream import FfmpegStream

F32 = np.float32
OUT_W, OUT_H = 1920, 1080
MODEL_URL = os.environ.get("KHORDEGIR_MODNET_URL", "https://huggingface.co/Xenova/modnet/resolve/main/onnx/model.onnx")
MODEL_SHA256 = "07c308cf0fc7e6e8b2065a12ed7fc07e1de8febb7dc7839d7b7f15dd66584df9"
CHUNK_S = 10.0
BUNDLED_MODNET = Path(__file__).resolve().parent / "vendor" / "models" / "modnet.onnx"


def sidecar_path(take: Path) -> Path:
    return take.with_name(take.stem + ".presenter.json")


def camera_path(take: Path, side: Optional[Dict[str, Any]] = None) -> Optional[Path]:
    side = side if side is not None else load_sidecar(take)
    name = (side or {}).get("camera")
    cands = ([take.with_name(name)] if name else []) + [take.with_name(take.stem + ".camera.webm"), take.with_name(take.stem + ".camera.mp4")]
    for c in cands:
        if c.is_file() and c.stat().st_size > 0:
            return c
    return None


def load_sidecar(take: Path) -> Dict[str, Any]:
    p = sidecar_path(take)
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


# ---------------------------------------------------------------------------------------------------- the model
def is_natural(side: Optional[Dict[str, Any]]) -> bool:
    """The take was recorded with Background removal OFF (Camera panel; the default since the natural camera): the real
    camera picture, cropped — no matte at all. Older takes carry no ``cutout`` key: they were cutout takes."""
    return ((side or {}).get("params") or {}).get("cutout") is False


def take_crop(side: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """The take's camera crop (Camera panel → Crop, or ``khordegir presenter crop``), or None when it has none (a cutout
    take without one keeps the automatic person framing)."""
    c = ((side or {}).get("params") or {}).get("crop")
    return ps.normalize_crop(c) if c is not None else None


def window_mask(win: Tuple[float, float, float, float], radius: float, ow: int = OUT_W, oh: int = OUT_H) -> np.ndarray:
    """Coverage of the camera window (rounded rectangle, 1 px anti-aliased edge) — natural-cam.js's winCover."""
    x, y, w, h = win
    yy, xx = np.mgrid[0:oh, 0:ow].astype(F32)
    xx += 0.5
    yy += 0.5
    cx, cy = x + w / 2, y + h / 2
    hx, hy = w / 2 - radius, h / 2 - radius
    dx, dy = np.abs(xx - cx) - hx, np.abs(yy - cy) - hy
    out = np.sqrt(np.maximum(dx, 0) ** 2 + np.maximum(dy, 0) ** 2) + np.minimum(np.maximum(dx, dy), 0) - radius
    return np.clip(0.5 - out, 0, 1).astype(F32)


def apply_crop(take: Path, crop: Any, cutout: Optional[bool] = None) -> Dict[str, Any]:
    """Set the camera crop (and optionally Background removal on/off) of an EXISTING take: written into its
    ``<take>.presenter.json`` (the original is kept once as ``<take>.presenter.orig.json``); the next Export crops the
    take's raw ``.camera.webm`` at full resolution with it. ``crop`` None removes the crop."""
    from .steps import atomic_write_text
    sp = sidecar_path(take)
    if not sp.is_file():
        raise FileNotFoundError(f"{take.name} has no presenter sidecar ({sp.name}) — it was recorded without the camera")
    side = load_sidecar(take)
    orig = take.with_name(take.stem + ".presenter.orig.json")
    if not orig.exists():
        shutil.copy2(sp, orig)
    params = dict(side.get("params") or {})
    if crop is None:
        params.pop("crop", None)
    else:
        params["crop"] = ps.normalize_crop(crop)
    if cutout is not None:
        params["cutout"] = bool(cutout)
    side["params"] = params
    atomic_write_text(sp, json.dumps(side, ensure_ascii=False, indent=1))
    return {"take": take.name, "camera": (camera_path(take, side) or Path("")).name or None, "crop": params.get("crop"),
            "cutout": params.get("cutout", True), "sidecar": str(sp)}


def takes_with_camera(paths: List[Path]) -> List[Path]:
    """Takes (files or folders of them) that have a presenter sidecar and a raw camera file beside them."""
    out: List[Path] = []
    for p in paths:
        cands = sorted(p.glob("*.presenter.json")) if p.is_dir() else [sidecar_path(p)]
        for sp in cands:
            stem = sp.name[: -len(".presenter.json")]
            take = next((sp.with_name(stem + e) for e in (".webm", ".mp4", ".mkv") if sp.with_name(stem + e).is_file()), sp.with_name(stem + ".webm"))
            if sp.is_file() and camera_path(take) and take not in out:
                out.append(take)
    return out


def models_dir() -> Path:
    base = os.environ.get("KHORDEGIR_MODELS_DIR") or str(Path.home() / ".khordegir" / "models")
    return Path(base)


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def fetch_model(log: Callable[[str], None] = lambda m: None, allow_download: bool = True) -> Optional[Path]:
    """MODNet ONNX in the models folder (downloaded once, checked against its SHA-256). None when unavailable."""
    # bundled with the app (Apache-2.0, sha256 pinned in vendor/models/MODELS.md): no network at export time
    b = BUNDLED_MODNET
    if b.is_file() and _sha256(b) == MODEL_SHA256:
        return b
    p = models_dir() / "modnet.onnx"
    if p.is_file() and (os.environ.get("KHORDEGIR_MODNET_NOCHECK") == "1" or _sha256(p) == MODEL_SHA256):
        return p
    if not allow_download or os.environ.get("KHORDEGIR_NO_MODEL_DOWNLOAD") == "1":
        return None
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".part")
    try:
        log("presenter: downloading the MODNet matting model (26 MB, once)…")
        with urllib.request.urlopen(MODEL_URL, timeout=60) as r, tmp.open("wb") as f:
            shutil.copyfileobj(r, f)
        if _sha256(tmp) != MODEL_SHA256:
            tmp.unlink(missing_ok=True)
            log("presenter: the downloaded model did not match its checksum — using the live-quality matte")
            return None
        os.replace(tmp, p)
        return p
    except Exception as e:  # offline, blocked…
        tmp.unlink(missing_ok=True)
        log(f"presenter: model download failed ({e}) — using the live-quality matte")
        return None


class Modnet:
    """MODNet portrait matting: a soft alpha for the whole frame (hair included)."""

    def __init__(self, path: Path, ref: int = 512) -> None:
        import onnxruntime as ort  # optional dependency
        prov = [p for p in ("CUDAExecutionProvider", "DmlExecutionProvider", "CoreMLExecutionProvider") if p in ort.get_available_providers()]
        so = ort.SessionOptions()
        so.intra_op_num_threads = max(1, (os.cpu_count() or 2) - 1)
        self.sess = ort.InferenceSession(str(path), so, providers=prov + ["CPUExecutionProvider"])
        self.ref = ref
        self.provider = self.sess.get_providers()[0]

    def __call__(self, frame: np.ndarray) -> np.ndarray:
        h, w = frame.shape[:2]
        s = self.ref / max(h, w)
        rh, rw = max(32, int(round(h * s / 32)) * 32), max(32, int(round(w * s / 32)) * 32)
        x = mt.resize(frame, rw, rh)
        x = ((x - 0.5) / 0.5).transpose(2, 0, 1)[None].astype(F32)
        out = self.sess.run(None, {"input": x})[0][0, 0]
        return mt.resize(np.clip(out, 0, 1).astype(F32), w, h)


def load_noise(path: Path, cw: int, ch: int) -> Optional[np.ndarray]:
    """Calibrate room's noise map (grey PNG, value = σ × 4, measured at 640×360) at the export's camera size. A
    full-resolution pixel is noisier than the 640×360 average it was measured on: σ scales with √(pixels per sample)."""
    if not path.is_file():
        return None
    try:
        from PIL import Image
        g = np.asarray(Image.open(path).convert("L"), F32) / 255.0 / 4.0
    except (OSError, ValueError):
        return None
    h0, w0 = g.shape
    scale = math.sqrt(max(1.0, (cw * ch) / float(w0 * h0)))
    return np.maximum(mt.resize(g, cw, ch) * scale, mt.NOISE_FLOOR).astype(F32)


def load_model(use_model: bool, log: Callable[[str], None]) -> Optional[Modnet]:
    if not use_model:
        return None
    try:
        import onnxruntime  # noqa: F401
    except ImportError:
        log("presenter: onnxruntime not installed (pip install onnxruntime) — using the live-quality matte")
        return None
    p = fetch_model(log)
    if not p:
        return None
    try:
        m = Modnet(p)
        log(f"presenter: MODNet matting on {m.provider}")
        return m
    except Exception as e:
        log(f"presenter: the model could not be loaded ({e}) — using the live-quality matte")
        return None


# ---------------------------------------------------------------------------------------------------- the look
class Look:
    """Everything the compositor needs for one look, numpy-side (mirror of KhCutout.paramsFromLook)."""

    def __init__(self, look_id: str, set_meta: Optional[Dict[str, Any]] = None, overrides: Optional[Dict[str, Any]] = None) -> None:
        L = ps.resolve_look(look_id)
        self.raw = L
        k, g, li, sh = L.get("key", {}), L.get("grade", {}), L.get("light", {}), L.get("shadow", {})
        o = dict(overrides or {})
        d = li.get("dir") or [-0.6, -0.3]
        n = math.hypot(d[0], d[1]) or 1.0
        self.dir = np.array([d[0] / n, d[1] / n], F32)
        self.key = mt.KeyParams.from_look(L)
        for a, b in (("chroma", "chroma"), ("shadow", "shadow"), ("feather", "feather"), ("choke", "choke"), ("temporal", "temporal"),
                     ("despill", "despill"), ("segTrust", "seg_trust"), ("sensitivity", "sensitivity"), ("denoise", "denoise")):
            if o.get(a) is not None:
                setattr(self.key, b, float(o[a]))
        if o.get("room") in ("auto", "wall", "dark"):       # Camera panel → Room, as recorded in the sidecar
            self.key.room = str(o["room"])
        self.lowlight = str(o.get("lowlight") or "auto")
        self.exposure = float(g.get("exposure", 0)) + float(o.get("exposure") or 0)
        self.warmth = float(g.get("warmth", 0)) + float(o.get("warmth") or 0)
        self.tint = float(g.get("tint", 0))
        self.contrast = float(g.get("contrast", 1))
        self.sat = float(g.get("saturation", 1))
        self.auto = float(o.get("autoMatch", g.get("autoMatch", 0.7)))
        self.light_color = np.array(li.get("color", [1, 1, 1]), F32)
        self.strength = float(o.get("lightStrength", li.get("strength", 0)))
        self.rim = float(o.get("rim", li.get("rim", 0)))
        self.rim_color = np.array(li.get("rimColor", [1, 1, 1]), F32)
        self.wrap = float(o.get("wrap", li.get("wrap", 0)))
        self.shadow = float(sh.get("contact", 0)) + float(sh.get("drop", 0))
        self.grain = float(o.get("grain", L.get("grain", 0)))
        self.gamma = float(k.get("alphaGamma", 1) or 1)
        mean = (set_meta or {}).get("mean")
        my = 0.299 * mean[0] + 0.587 * mean[1] + 0.114 * mean[2] if mean else 0.32
        self.subject = float(L.get("subjectLuma") or max(0.34, min(0.52, 0.30 + my * 0.55)))
        self.mirror = bool(o.get("mirror", False))
        # "into the room" integration (Dark studio looks): presenter_integrate.py
        it = L.get("integrate") or {}
        self.integrate = bool(it)
        self.edge_extend = float(it.get("edgeExtend", 0))
        self.edge_soften = float(it.get("edgeSoften", 0))
        self.falloff = float(o.get("falloff", it.get("falloff", 0)))
        self.ambient_k = float(it.get("ambient", 0))
        self.ambient = np.array(mean if mean else [0.5, 0.5, 0.5], F32)
        self.ao = float(o.get("ao", it.get("ao", 0)))
        self.ao_radius = float(it.get("aoRadius", 0.05))
        self.contact = float(it.get("contact", 0))
        self.frame_grain = float(o.get("frameGrain", it.get("frameGrain", 0)))
        self.vignette = float(it.get("vignette", 0))
        self.breathe = float(it.get("breathe", 0))
        self.breathe_period = float(it.get("breathePeriod", 26))
        # person-model matte, real-room looks, Presenter polish (camera-cutout upgrade; mirror of paramsFromLook +
        # presenter-layer.js lookParams: the Camera panel's recorded params override the look)
        ma, rm, po = L.get("matte") or {}, L.get("room") or {}, L.get("polish") or {}
        self.matte = "key" if o.get("matte") == "key" else (o.get("matte") or ma.get("mode") or "ml")
        self.ml = {"plateFuse": ma.get("plateFuse"), "mlTemporal": ma.get("temporal"), "gfRadius": ma.get("gfRadius"), "gfEps": ma.get("gfEps"),
                   "edgeLo": ma.get("edgeLo"), "edgeHi": ma.get("edgeHi"), "mlLo": ma.get("mlLo"), "mlHi": ma.get("mlHi"),
                   "bgBlur": rm.get("blur"), "bgDim": rm.get("dim"), "bgDesat": rm.get("desat"), "bgStill": rm.get("still")}
        for k in ("plateFuse", "mlTemporal", "bgBlur", "bgDim", "bgDesat", "sensitivity"):
            if o.get(k) is not None:
                self.ml[k] = float(o[k])
        if o.get("edgeSoft") is not None:
            e = max(0.0, min(1.0, float(o["edgeSoft"])))
            self.ml.update(gfEps=0.0002 + e * 0.002, edgeLo=0.06 * (1 - e), edgeHi=1 - 0.06 * (1 - e))
        self.seg_model = str(o.get("segModel") or ma.get("model") or "auto")
        on = po.get("on", True) if o.get("polishOn") is None else bool(o.get("polishOn"))
        self.polish = float(o.get("polish", po.get("strength", 0.6))) if on else 0.0


class Grader:
    """Temporal state of the colour match (white balance from the wall, exposure toward the look's subject level)."""

    def __init__(self) -> None:
        self.wb = np.ones(3, F32)
        self.exp = 0.0
        self.n = 0

    def update_ml(self, frame: np.ndarray, alpha: np.ndarray, look: Look) -> None:
        """Person-model matte (mirror of the live _stats): the room is not a white reference. Presenter polish keeps
        exposure and white balance safe for skin — a partial grey world (at most ±6 %) and the face toward a natural
        level (−0.35 … +0.5 stop); with polish off, nothing moves."""
        pol = max(0.0, min(1.0, look.polish))
        small_f, small_a = mt.resize(frame, 64, 36), mt.resize(alpha, 64, 36)
        allc = small_f.reshape(-1, 3).mean(0)
        gy = float(allc.mean())
        g = 1 + np.clip(gy / np.maximum(allc, 1e-3) - 1, -0.06, 0.06) * 0.6 * pol
        self.wb = g.astype(F32) if self.n == 0 else (self.wb + (g - self.wb) * 0.3).astype(F32)
        fw = small_a[..., None]
        if fw.sum() > 4:
            fg = (small_f * fw).reshape(-1, 3).sum(0) / fw.sum()
            y = 0.299 * fg[0] + 0.587 * fg[1] + 0.114 * fg[2]
            want = float(np.clip(math.log2(max(0.02, look.subject) / max(0.02, y)), -0.35, 0.5)) * pol
            self.exp = want if self.n == 0 else self.exp + (want - self.exp) * 0.2
        self.n += 1

    def update(self, frame: np.ndarray, alpha: np.ndarray, look: Look) -> None:
        small_f, small_a = mt.resize(frame, 64, 36), mt.resize(alpha, 64, 36)
        wall_w = (1 - small_a)[..., None]
        if wall_w.sum() > 20:
            wall = (small_f * wall_w).reshape(-1, 3).sum(0) / wall_w.sum()
            g = np.clip(wall.mean() / np.maximum(wall, 1e-3), 0.7, 1.4)
            want = 1 + (g - 1) * look.auto
            self.wb = want if self.n == 0 else self.wb + (want - self.wb) * 0.3
        fw = small_a[..., None]
        if fw.sum() > 4:
            fg = (small_f * fw).reshape(-1, 3).sum(0) / fw.sum()
            y = 0.299 * fg[0] + 0.587 * fg[1] + 0.114 * fg[2]
            want = float(np.clip(math.log2(max(0.02, look.subject) / max(0.02, y)), -1, 1)) * look.auto
            # dark clothes pull the person's mean down: never brighten the highlights (the face) past ~0.9 (the brightest 1 %: face, collar)
            ys = mt.luma(small_f)[small_a > 0.5]
            if ys.size > 8:
                hi = float(np.percentile(ys, 99))
                want = min(want, math.log2(0.9 / max(0.05, hi)))
            self.exp = want if self.n == 0 else self.exp + (want - self.exp) * 0.25
        self.n += 1


def grade_person(frame: np.ndarray, alpha: np.ndarray, plate: np.ndarray, look: Look, gr: Grader, rng: np.random.Generator,
                 raw: Optional[np.ndarray] = None, ml: bool = False) -> Tuple[np.ndarray, np.ndarray]:
    """(premultiplied rgb, alpha) of the person at camera resolution, with the look applied. ``ml``: the alpha is the
    person-model matte (cutout-gl.js u_ml) — the edge colour guard then touches its soft tail only."""
    a = np.clip(alpha, 0, 1).astype(F32)
    c = frame.astype(F32)
    # ``frame`` is already de-haloed (Matter.foreground / matting.unmix_edges): un-mixing it a second time pushed dark
    # hair edges to black (a dark ring on the Black set) and bright edges to white; ``plate`` is kept for the API
    h, w = a.shape
    if look.edge_extend > 0:  # the matte tail over plain wall is not him (a glow / pale halo on a dark set)
        a = pi.wall_choke(a, (raw if raw is not None else frame).astype(F32), plate if raw is not None else None)
    if look.edge_soften > 0:  # the matte edge as soft as the camera picture (before the colour fix: it widens the edge)
        a = pi.soften_alpha(a, look.edge_soften * w / 1280)
    if look.edge_extend > 0:  # wall residue / un-mix clip on the edge → the person's own colour from just inside
        c = pi.edge_extend(c, a, look.edge_extend, ml=ml)
    # grade
    c = c * gr.wb[None, None, :] * (2.0 ** (look.exposure + gr.exp))
    c = c * np.array([1 + look.warmth * 0.5, 1 + look.tint * 0.5, 1 - look.warmth * 0.5], F32)
    c = (c - 0.5) * look.contrast + 0.5
    y = mt.luma(c)[..., None]
    c = y + (c - y) * look.sat
    # relight across the person's box + rim on the edges facing the light
    x0, y0, x1, y1 = ps.bbox_from_alpha(mt.resize(a, 64, 36))
    if look.integrate:
        c = pi.relight(c, a, (x0, y0, x1, y1), look.dir, look.light_color, look.strength, look.falloff, look.ambient, look.ambient_k)
        c = pi.rim_light(c, a, look.dir, look.rim_color, look.rim)
        c = np.clip(c, 0, 1)
        if look.grain > 0:
            c = np.clip(c + rng.normal(0, 1, a.shape).astype(F32)[..., None] * 0.29 * look.grain * (0.3 + 0.7 * c), 0, 1)
        a = a ** look.gamma if look.gamma != 1 else a
        return (c * a[..., None]).astype(F32), a.astype(F32)
    yy, xx = np.mgrid[0:h, 0:w].astype(F32)
    pcx = (xx / w - (x0 + x1) / 2) / max(0.05, x1 - x0)
    pcy = (yy / h - (y0 + y1) / 2) / max(0.05, y1 - y0)
    lf = 1 + look.strength * np.clip((pcx * look.dir[0] + pcy * look.dir[1]) * 1.4, -1, 1)
    tint = 1 + (look.light_color - 1) * min(1.0, look.strength * 2)
    c = c * tint[None, None, :] * lf[..., None]
    if look.rim > 0:
        r = max(1.0, w / 640 * 3)
        ab = mt.gauss(a, r)
        gy, gx = np.gradient(ab)
        gn = np.sqrt(gx * gx + gy * gy) + 1e-6
        facing = np.clip((-gx / gn) * look.dir[0] + (-gy / gn) * look.dir[1], 0, 1) * 1.2 + 0.15
        rim_edge = np.clip(a * (1 - mt.grey_erode(a, int(r))) * 1.6, 0, 1)
        c = c + look.rim_color * (look.rim * rim_edge * np.clip(facing, 0, 1))[..., None]
    if look.grain > 0:
        c = c + rng.normal(0, 1, a.shape).astype(F32)[..., None] * 0.29 * look.grain * (0.3 + 0.7 * c)
    c = np.clip(c, 0, 1)
    a = a ** look.gamma if look.gamma != 1 else a
    return (c * a[..., None]).astype(F32), a.astype(F32)


def place(prgb: np.ndarray, a: np.ndarray, rect: Dict[str, float], ow: int = OUT_W, oh: int = OUT_H, mirror: bool = False) -> Tuple[np.ndarray, np.ndarray]:
    """Resample the camera picture into its rect on the output frame (only the visible part is resampled)."""
    from PIL import Image
    ch, cw = a.shape
    out_p = np.zeros((oh, ow, 3), F32)
    out_a = np.zeros((oh, ow), F32)
    rx, ry, rw, rh = rect["x"], rect["y"], rect["w"], rect["h"]
    vx0, vy0 = max(0, int(math.floor(rx))), max(0, int(math.floor(ry)))
    vx1, vy1 = min(ow, int(math.ceil(rx + rw))), min(oh, int(math.ceil(ry + rh)))
    if vx1 <= vx0 or vy1 <= vy0:
        return out_p, out_a
    sx, sy = cw / rw, ch / rh
    # a fractional rect edge: floor() reaches a hair outside the picture, which PIL refuses (negative box offset)
    box = (max(0.0, (vx0 - rx) * sx), max(0.0, (vy0 - ry) * sy), min(float(cw), (vx1 - rx) * sx), min(float(ch), (vy1 - ry) * sy))
    size = (vx1 - vx0, vy1 - vy0)
    chans = [prgb[..., i] for i in range(3)] + [a]
    if mirror:
        chans = [np.ascontiguousarray(c[:, ::-1]) for c in chans]
    res = [np.asarray(Image.fromarray(c.astype(F32), "F").resize(size, Image.BICUBIC, box=box), F32) for c in chans]
    out_p[vy0:vy1, vx0:vx1] = np.clip(np.stack(res[:3], -1), 0, 1)
    out_a[vy0:vy1, vx0:vx1] = np.clip(res[3], 0, 1)
    return out_p, out_a


# ---------------------------------------------------------------------------------------------------- backgrounds
class Backgrounds:
    """The beat's background at 1920×1080: sets (cached), images, colours, the stage frame (sharp / blurred / card)."""

    def __init__(self, project: Optional[Path] = None) -> None:
        self.project = project
        self.cache: Dict[str, Any] = {}

    def set_layers(self, ref: str) -> Dict[str, Any]:
        key = "set:" + ref
        if key not in self.cache:
            from . import presenter_sets as sets
            L = sets.load_set(ref)
            bg = L["bg"]
            if bg.shape[:2] != (OUT_H, OUT_W):
                bg = mt.resize(bg, OUT_W, OUT_H)
            L["bg"] = bg
            L["blur"] = mt.resize(mt.gauss(mt.resize(bg, 240, 135), 3.0), OUT_W, OUT_H)
            self.cache[key] = L
        return self.cache[key]

    def image(self, ref: str) -> np.ndarray:
        key = "img:" + ref
        if key not in self.cache:
            from PIL import Image
            p = Path(ref)
            if not p.is_absolute() and self.project:
                p = self.project / ref
            im = Image.open(p).convert("RGB")
            # cover-fit
            s = max(OUT_W / im.width, OUT_H / im.height)
            im = im.resize((int(im.width * s + 0.5), int(im.height * s + 0.5)), Image.LANCZOS)
            l, t = (im.width - OUT_W) // 2, (im.height - OUT_H) // 2
            self.cache[key] = np.asarray(im.crop((l, t, l + OUT_W, t + OUT_H)), F32) / 255
        return self.cache[key]

    @staticmethod
    def blur_small(img: np.ndarray, sigma_small: float = 3.0) -> np.ndarray:
        return mt.resize(mt.gauss(mt.resize(img, 240, 135), sigma_small), OUT_W, OUT_H)

    def compose(self, state: Dict[str, Any], stage: Optional[np.ndarray]) -> Tuple[np.ndarray, Optional[Tuple[np.ndarray, np.ndarray]], np.ndarray, Optional[Dict[str, Any]]]:
        """(background under the person, foreground layer or None, blurred background for light wrap, set meta)."""
        lay = state.get("layout", "off")
        bg = ps.parse_bg(state.get("bg")) or {"kind": "none"}
        st = stage if stage is not None else np.full((OUT_H, OUT_W, 3), 0.06, F32)
        meta, fg = None, None
        room = None
        if bg["kind"] == "set":
            L = self.set_layers(bg["ref"])
            meta = L["meta"]
            room = L["bg"]
            if L.get("mid") is not None:
                rgb, a = L["mid"]
                room = room * (1 - a[..., None]) + rgb * a[..., None]
            fg = L.get("fg")
        elif bg["kind"] == "image":
            room = self.image(bg["ref"])
        elif bg["kind"] == "color":
            room = np.broadcast_to(np.array(_hex(bg["ref"]), F32), (OUT_H, OUT_W, 3)).copy()
        if lay == "full":
            if room is not None:
                out = room.copy()
            elif bg["kind"] == "stage-blur":
                out = self.blur_small(st, 3.0) * 0.82
            else:
                out = st.copy()
        elif lay == "side":
            back = room.copy() if room is not None else _gradient()
            x, y, w, h = ps.stage_rect("side", state.get("pos") or "right")
            from PIL import Image
            card = np.asarray(Image.fromarray((np.clip(st, 0, 1) * 255).astype(np.uint8)).resize((int(w), int(h)), Image.LANCZOS), F32) / 255
            xi, yi = int(round(x)), int(round(y))
            # the card's soft shadow on the set
            sh = np.zeros((OUT_H, OUT_W), F32)
            sh[yi + 30:yi + 30 + card.shape[0], xi:xi + card.shape[1]] = 1
            sh = self.blur_small(np.dstack([sh] * 3), 4.0)[..., 0] * 0.45
            back = back * (1 - sh[..., None])
            back[yi:yi + card.shape[0], xi:xi + card.shape[1]] = card
            out = back
        else:  # corner / off: the stage as it is
            out = st.copy()
        blur = self.blur_small(out, 3.0)
        return out, fg if lay in ("full", "side") else None, blur, meta


def _hex(h: str) -> List[float]:
    m = str(h or "").lstrip("#")
    if len(m) == 3:
        m = "".join(c * 2 for c in m)
    try:
        return [int(m[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    except ValueError:
        return [0.1, 0.1, 0.1]


def _gradient() -> np.ndarray:
    yy, xx = np.mgrid[0:OUT_H, 0:OUT_W].astype(F32)
    t = (xx / OUT_W + yy / OUT_H) / 2
    a, b = np.array([0.114, 0.141, 0.188], F32), np.array([0.051, 0.067, 0.090], F32)
    return a * (1 - t[..., None]) + b * t[..., None]


def composite(bg: np.ndarray, blur: np.ndarray, prgb: np.ndarray, a: np.ndarray, look: Look, fg: Optional[Tuple[np.ndarray, np.ndarray]] = None,
              opacity: float = 1.0, shadow_off: Optional[Tuple[float, float]] = None, rng: Optional[np.random.Generator] = None) -> np.ndarray:
    """The person (already placed, premultiplied) over the background, with shadow, light wrap and the foreground.
    Integrated looks also get the room's occlusion around him, then one vignette and one grain over the whole frame."""
    a = a * opacity
    p = prgb * opacity
    out = bg
    if look.ao > 0 or look.contact > 0:
        out = out * (1 - pi.occlusion(a, look.ao, look.ao_radius, look.contact, look.dir)[..., None])
    if look.shadow > 0:
        dx = int(round((shadow_off or (-look.dir[0] * 0.02, 0.0))[0] * OUT_W * 0.5))
        dy = int(round((shadow_off or (0.0, abs(look.dir[1]) * 0.02 + 0.01))[1] * OUT_H * 0.5))
        sh = np.roll(np.roll(a, dy, 0), dx, 1)
        sh = mt.resize(mt.gauss(mt.resize(sh, 480, 270), 3.0), OUT_W, OUT_H) * look.shadow
        out = out * (1 - (sh * (1 - a))[..., None])
    if look.wrap > 0:
        ab = mt.resize(mt.gauss(mt.resize(a, 480, 270), 1.2), OUT_W, OUT_H)
        edge = np.clip(4 * a * (1 - ab), 0, 1) * look.wrap * 0.6
        f = p / np.maximum(a, 1e-3)[..., None]
        p = p + (a * edge)[..., None] * (blur - f)
    out = out * (1 - a[..., None]) + p
    if fg is not None:
        rgb, fa = fg
        out = out * (1 - fa[..., None]) + rgb * fa[..., None]
    if look.vignette > 0:
        out = out * pi.vignette_mul(out.shape[1], out.shape[0], look.vignette)[..., None]
    if look.frame_grain > 0:
        out = pi.frame_grain(out, look.frame_grain, rng if rng is not None else np.random.default_rng(7))
    return np.clip(out, 0, 1).astype(F32)


# ---------------------------------------------------------------------------------------------------- video io
def probe(path: Path) -> Dict[str, Any]:
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate:format=duration",
                        "-of", "json", str(path)], capture_output=True, text=True)
    d = json.loads(r.stdout or "{}")
    st = (d.get("streams") or [{}])[0]
    num, _, den = str(st.get("r_frame_rate") or "30/1").partition("/")
    fps = float(num) / float(den or 1) if float(num or 0) else 30.0
    dur = float((d.get("format") or {}).get("duration") or 0) or None
    return {"w": int(st.get("width") or 0), "h": int(st.get("height") or 0), "fps": fps if 1 < fps < 121 else 30.0, "duration": dur}


def frames(path: Path, w: int, h: int, fps: float, start: float = 0.0, dur: Optional[float] = None) -> Iterator[np.ndarray]:
    args = ["ffmpeg", "-v", "error", "-ss", f"{max(0.0, start):.3f}", "-i", str(path)]
    if dur:
        args += ["-t", f"{dur:.3f}"]
    args += ["-vf", f"fps={fps},scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    n = w * h * 3
    try:
        while True:
            b = p.stdout.read(n)
            if len(b) < n:
                break
            yield np.frombuffer(b, np.uint8).reshape(h, w, 3).astype(F32) / 255
    finally:
        p.stdout.close()
        p.kill()
        p.wait()


class Writer:
    def __init__(self, out: Path, fps: float, crf: int = 16) -> None:
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OUT_W}x{OUT_H}", "-r", f"{fps}",
                                   "-i", "-", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p", str(out)],
                                  stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        # stderr drained (error text kept), stalled encoder killed, bounded wait at close (khordegir/ffstream.py)
        self.fs = FfmpegStream(self.p, label=f"ffmpeg (presenter composite {out.name})")

    def write(self, img: np.ndarray) -> None:
        self.fs.write(mt.to_u8(img).tobytes())

    def close(self) -> None:
        self.fs.finish()  # FfmpegError (a RuntimeError) with ffmpeg's own words on failure

    def abort(self) -> None:
        """Kill and reap the encoder (the render failed part-way)."""
        self.fs.abort()


# ---------------------------------------------------------------------------------------------------- the render
class Renderer:
    """One take's presenter composite, frame by frame (stateful: temporal matte, reframer, colour match)."""

    def __init__(self, data: Dict[str, Any], side: Dict[str, Any], plate: Optional[np.ndarray], model: Any, project: Optional[Path],
                 cam_size: Tuple[int, int], fps: float, quality: str = "hq", noise: Optional[np.ndarray] = None, engine: Optional[str] = None) -> None:
        self.data, self.side, self.model, self.fps, self.quality = data, side, model, fps, quality
        self.cw, self.ch = cam_size
        self.bgs = Backgrounds(project)
        self.params = dict(side.get("params") or {})
        self.matter = mt.Matter(plate=plate, noise=noise)
        self.grader = Grader()
        self.rng = np.random.default_rng(1234)
        self.looks: Dict[str, Look] = {}
        fr = ps.resolve_look("neutral").get("framing", {})
        calm = ps.is_calm(data)
        self.calm = calm
        self.reframer = ps.Reframer(fr.get("tauCalm", 3.0) if calm else fr.get("tau", 1.2), fr.get("deadzone", 0.03))
        self.auto_frame = side.get("autoFrame", True) is not False
        self.prev_state: Optional[Dict[str, Any]] = None
        self.trans: Optional[Dict[str, Any]] = None
        self.trans_s = ps.transition_seconds(data)
        self.last_seg: Optional[np.ndarray] = None
        self.n = 0
        # the matte engine: mediapipe (the live person model) | modnet | rvm | key
        self.engine = engine or ("modnet" if model is not None else "key")
        if hasattr(model, "reset"):   # a recurrent model (RVM) starts each chunk fresh (the chunk's warm-up second settles it)
            model.reset()
        self.matte_kind = self.engine
        self.ml = pml.MlMatter(plate=plate, noise=noise)
        # Dark room + lamp capture: the take's choice, else the project's presenter_capture (live: presenter-layer lookParams)
        self.capture = ps.capture_mode(self.params.get("capture") or "") or ps.capture_mode(data)
        self.room = pml.RoomBlur()
        self.whole = 0.0
        self.lost = 0
        # Background removal off → the natural camera (no matte); the crop applies in both modes
        self.natural = is_natural(side)
        self.crop = take_crop(side)
        if self.natural and self.crop is None:
            self.crop = ps.normalize_crop("wide")
        self.mirror = bool(self.params.get("mirror")) if self.params.get("mirror") is not None else None
        # Smart look (exposure / WB from the face, even light, skin, denoise, grade, stabilization, vignette, shadow) and
        # the Smart camera's moves recorded with the take — the live preview's own maths (smart_look.py)
        self.lk = sl.look_params(self.params)
        self.meter = sl.Meter(fps)
        self.stab = sl.Stabilizer() if self.lk.get("on") and self.lk.get("stabilize") else None
        self.smart = sl.smart_moves(side)

    def look(self, look_id: str, meta: Optional[Dict[str, Any]]) -> Look:
        k = f"{look_id}|{(meta or {}).get('id', '')}"
        if k not in self.looks:
            self.looks[k] = Look(look_id, meta, self.params)
        return self.looks[k]

    def _ease(self, state: Dict[str, Any], target: Dict[str, float], t: float) -> Tuple[Dict[str, float], float]:
        """The rect eased across a layout change + the presenter's opacity (fade on / off) — the live layer's glide."""
        lay = state.get("layout", "off")
        sk = {k: state.get(k) for k in ("look", "layout", "bg", "pos", "size")}
        if self.prev_state is not None and sk != self.prev_state:
            self.trans = {"t0": t, "from": dict(self.reframer.cur or target), "off": lay == "off", "on": self.prev_state.get("layout") == "off"}
        self.prev_state = sk
        rect = self.reframer.update(target, 1.0 / self.fps)
        opacity = 1.0
        if self.trans:
            k = min(1.0, (t - self.trans["t0"]) / max(1e-3, self.trans_s))
            e = k * k * (3 - 2 * k)
            rect = {kk: self.trans["from"][kk] + (target[kk] - self.trans["from"][kk]) * e for kk in ("x", "y", "w", "h")}
            if self.trans["off"]:
                opacity = 1 - e
            elif self.trans["on"]:
                opacity = e
            if k >= 1:
                self.trans = None
                self.reframer.cur = dict(target); self.reframer.goal = dict(target)
        elif lay == "off":
            opacity = 0.0
        return rect, opacity

    def natural_frame(self, cam: np.ndarray, state: Dict[str, Any], stage: Optional[np.ndarray], t: float) -> np.ndarray:
        """Background removal off: the camera picture itself, cropped from the full-resolution frame into its window
        (full screen, side panel or the rounded corner bubble) over the beat's background — natural-cam.js live."""
        lay = state.get("layout", "off")
        bg, _fg, _blur, meta = self.bgs.compose(state, stage)
        eff = dict(state, layout=lay if lay != "off" else (self.prev_state or {}).get("layout", "corner"))
        win = ps.camera_window(eff)
        target = ps.crop_placement(self.crop, self.cw, self.ch, win)
        rect, opacity = self._ease(state, target, t)
        self.n += 1
        if opacity <= 0.001:
            return stage if stage is not None else bg
        mirror = self.mirror if self.mirror is not None else bool(self.look(state.get("look") or "corner-bubble", meta).mirror)
        view = np.ascontiguousarray(cam[:, ::-1]) if mirror else cam      # crop / look / place in view orientation
        # the Smart camera's punch-in + the stabilizer's margin and correction (zoomed about the window's centre)
        z = sl.smart_zoom_at(self.smart, t) * (sl.STAB_ZOOM if self.stab is not None else 1.0)
        dx = dy = 0.0
        if self.stab is not None:
            cx, cy = self.stab.step(sl.luma_small(view), 1.0 / self.fps)
            k = rect["w"] * z / self.cw
            dx, dy = cx * self.cw / sl.SW * k, cy * self.ch / sl.SH * k
        # Pro camera 3: the virtual operator — a little zoom for room, the face followed (spring + dead-zone, headroom),
        # the zoom kept in the source's resolution budget; the face from the meter's last reading (live does the same)
        if self.lk.get("on") and self.lk.get("follow"):
            z *= max(1.0, float(self.lk.get("followZoom") or 1.08))
        if self.lk.get("zoomCap"):
            z = min(z, pro.zoom_budget(self.cw, rect["w"]))
        if self.lk.get("on") and self.lk.get("follow") and self.meter.stats is not None and self.trans is None:
            if not hasattr(self, "follow"):
                self.follow = pro.FaceFollow()
            rz = ps.zoom_placement(rect, win, z)
            fdx, fdy = self.follow.update(self.meter.stats["face"], rz, win, 1.0 / self.fps)
            dx, dy = dx + fdx, dy + fdy
        if z > 1.0001 or dx or dy:
            rect = ps.zoom_placement(rect, win, z, dx, dy)
        # only the part of the camera that shows is processed (plus a margin for the look's neighbourhood)
        k = rect["w"] / self.cw
        x0 = int(max(0, math.floor((win[0] - rect["x"]) / k) - 16)); x1 = int(min(self.cw, math.ceil((win[0] + win[2] - rect["x"]) / k) + 16))
        y0 = int(max(0, math.floor((win[1] - rect["y"]) / k) - 16)); y1 = int(min(self.ch, math.ceil((win[1] + win[3] - rect["y"]) / k) + 16))
        if self.trans is not None or x1 <= x0 or y1 <= y0:
            x0, y0, x1, y1 = 0, 0, self.cw, self.ch
        sub = camera_sw.apply(view[y0:y1, x0:x1], self.params.get("camSw"))   # Camera settings → Picture (live: camSw)
        if self.lk.get("on"):
            src = {"x": (win[0] - rect["x"]) / k, "y": (win[1] - rect["y"]) / k, "w": win[2] / k, "h": win[3] / k}
            st = self.meter.update(view, src)
            pv = getattr(self, "_prev_view", None)
            prev = pv[y0:y1, x0:x1] if pv is not None and pv.shape == view.shape else None
            geom = {"ox": rect["x"] + x0 * k, "oy": rect["y"] + y0 * k, "k": k, "win": win,
                    "face": pro.face_in_window(st.get("face") or pro.FACE_DEFAULT, rect, win)}
            sub = sl.apply_look(sub, st, self.lk, prev, geom)
            self._prev_view = view if float(self.lk.get("tdn") or 0) > 0 else None
        srect = {"x": rect["x"] + x0 * k, "y": rect["y"] + y0 * k, "w": (x1 - x0) * k, "h": (y1 - y0) * k}
        P, A = place(sub, np.ones(sub.shape[:2], F32), srect)
        radius = ps.window_radius(eff)
        if self.trans is None:   # the window clips the picture (during a glide the picture glides whole, as live)
            key = (tuple(round(v, 3) for v in win), radius)
            wm = getattr(self, "_wm", {})
            if key not in wm:
                vig = sl.vignette_in_window(win, float(self.lk.get("vignette") or 0), OUT_W, OUT_H, radius)
                shd = sl.shadow_alpha(win, radius, float(self.lk.get("shadow") or 0), OUT_W, OUT_H) if (radius > 0 or win[2] < OUT_W - 1) else None
                wm = self._wm = {key: (window_mask(win, radius), vig, shd)}   # one window at a time is cached
            mask, vig, shd = wm[key]
            A = A * mask
            P = P * vig[..., None]
            if shd is not None:
                bg = bg * (1 - shd * opacity)[..., None]
        gr = float(self.lk.get("grain") or 0) if self.lk.get("on") else 0.0
        if gr > 0:   # Pro camera 4: light film grain over the window (the shader's hash, bit-identical)
            gx0, gy0 = max(0, int(math.floor(win[0]))), max(0, int(math.floor(win[1])))
            gx1, gy1 = min(OUT_W, int(math.ceil(win[0] + win[2]))), min(OUT_H, int(math.ceil(win[1] + win[3])))
            if gx1 > gx0 and gy1 > gy0:
                P[gy0:gy1, gx0:gx1] += (gr * 2) * pro.grain_noise(gx0, gy0, gx1, gy1, self.n)[..., None]
        A = A * opacity
        return np.clip(bg * (1 - A[..., None]) + P * A[..., None], 0, 1).astype(F32)

    def frame(self, cam: np.ndarray, state: Dict[str, Any], stage: Optional[np.ndarray], t: float) -> np.ndarray:
        if self.natural:
            return self.natural_frame(cam, state, stage, t)
        lay = state.get("layout", "off")
        bg, fg, blur, meta = self.bgs.compose(state, stage)
        lk = self.look(state.get("look") or "corner-bubble", meta)
        self.matter.params = lk.key
        bgk = ps.parse_bg(state.get("bg")) or {}
        room_mode = bgk.get("ref") if bgk.get("kind") == "room" and lay in ("full", "side") else None
        use_ml = self.model is not None and self.engine != "key" and (lk.matte != "key" or room_mode)
        # the matte: the model every frame (hq) or every 2nd frame (fast)
        seg = None
        if self.model is not None:
            if self.quality == "hq" or self.n % 2 == 0 or self.last_seg is None:
                # a dark frame (the phone lamp off) is lifted to a normal exposure for the model only
                mdl = getattr(self.model, "fallback", None) if self.engine == "bmv2" else self.model
                multi = getattr(mdl, "model", "") == "multiclass"
                lifted, info = mt.lift_low_light(cam, getattr(lk, "lowlight", "auto"), 0.6 if multi else 0.35)
                if hasattr(mdl, "skip_detail"):
                    mdl.skip_detail = bool(info.get("lifted"))   # no hand detail pass on a dark frame (live does the same)
                # BMV2 reads the real picture and the scan; the person model the lifted copy
                self.last_seg = self.model(cam, lifted) if self.engine == "bmv2" else self.model(lifted)
            seg = self.last_seg
        if use_ml:
            # the live engine's person-model matte (presenter_ml.py): fused with the scan, motion-aware, guided
            self.ml.p.update({k: v for k, v in lk.ml.items() if v is not None})
            self.ml.p["capture"] = self.capture
            if self.engine == "bmv2" and getattr(self.model, "used", "") == "bmv2" and seg is not None:
                # BMV2's own alpha at full resolution, as it is (our guided filter on top made its edges worse, P8)
                a = seg if seg.shape == cam.shape[:2] else mt.resize(seg, cam.shape[1], cam.shape[0])
            else:
                a = self.ml.alpha(cam, seg, soft_model=self.engine in ("modnet", "rvm"),
                                  model=str(getattr(self.model, "model", "") or "") if self.engine == "mediapipe" else "")
            # P12: his face oval is always him (the live composite's u_faceOv)
            if self.engine == "mediapipe" and getattr(self.model, "face_oval", None) is not None:
                a = pml.face_floor(a, self.model.face_oval, seg)
            # nobody in the picture for ~1 s → the plain camera eases in (the live no-person fallback)
            self.lost = self.lost + 1 if pml.no_person(a) else 0
            self.whole += ((1.0 if self.lost >= self.fps else 0.0) - self.whole) * 0.12
            if self.whole > 0.003:
                a = a + (1 - a) * self.whole
            pic = cam
            if lk.polish > 0:
                pic = pml.polish(cam, a, lk.polish, pml.face_from_bbox(ps.bbox_from_alpha(mt.resize(a, 64, 36))))
            # his own room behind him: the edge pixels already hold that room → no un-mix (it made a dark ring);
            # a cut-out over a set / the slide: de-halo against the scan (or the wall model)
            if room_mode:   # P9: the room taken out of his edge pixels (the drawn room is blurred / dimmed) — no light band
                rb = self.room(cam, a, room_mode, self.ml.p, lk.polish)
                a = pml.room_choke(cam, a, self.room.raw)
                fgc = pml.room_unmix(pic, a, self.room.raw)
            else:
                fgc = self.matter.foreground(pic, a)
            self.grader.update_ml(cam, a, lk)
        else:
            if seg is not None and seg.shape != cam.shape[:2]:
                seg = mt.resize(seg, cam.shape[1], cam.shape[0])
            a = self.matter.alpha(cam, seg, model=self.engine in ("modnet", "rvm"))
            fgc = self.matter.foreground(self.matter.person_picture(cam, float(self.params.get("personDenoise", 0.7))), a)
            self.grader.update(cam, a, lk)
        fgc = camera_sw.apply(fgc, self.params.get("camSw"))   # Camera settings → Picture (live: cutout-gl camSw)
        prgb, pa = grade_person(fgc, a, self.matter.lit_plate(), lk, self.grader, self.rng, raw=cam, ml=use_ml)
        # framing (same rules as live), eased across a layout change
        sk = {k: state.get(k) for k in ("look", "layout", "bg", "pos", "size")}
        bbox = ps.bbox_from_alpha(mt.resize(a, 64, 36)) if self.auto_frame else (0.3, 0.12, 0.7, 1.0)
        eff = dict(state, layout=lay if lay != "off" else (self.prev_state or {}).get("layout", "corner"))
        target = ps.frame_target(bbox, self.cw, self.ch, eff, lk.raw) if self.crop is None else \
            ps.crop_placement(self.crop, self.cw, self.ch, ps.camera_window(eff))
        if self.prev_state is not None and sk != self.prev_state:
            self.trans = {"t0": t, "from": dict(self.reframer.cur or target), "off": lay == "off", "on": self.prev_state.get("layout") == "off"}
        self.prev_state = sk
        rect = self.reframer.update(target, 1.0 / self.fps)
        opacity = 1.0
        if self.trans:
            k = min(1.0, (t - self.trans["t0"]) / max(1e-3, self.trans_s))
            e = k * k * (3 - 2 * k)
            rect = {kk: self.trans["from"][kk] + (target[kk] - self.trans["from"][kk]) * e for kk in ("x", "y", "w", "h")}
            if self.trans["off"]:
                opacity = 1 - e
            elif self.trans["on"]:
                opacity = e
            if k >= 1:
                self.trans = None
                self.reframer.cur = dict(target); self.reframer.goal = dict(target)
        elif lay == "off":
            opacity = 0.0
        self.n += 1
        if opacity <= 0.001:
            return stage if stage is not None else bg
        P, A = place(prgb, pa, rect, mirror=lk.mirror)
        if room_mode and use_ml:
            # Blur background / Dim & blur: his real room, blurred (normalised convolution, never his colour), placed
            # with the same rect as him; the framing makes the picture cover the frame
            Rp, Ra = place(rb, np.ones(a.shape, F32), rect, mirror=lk.mirror)
            bg = Rp + bg * (1 - Ra[..., None])
            blur = Backgrounds.blur_small(bg, 3.0)
        if lk.breathe > 0 and self.calm and lay == "full":  # calm episodes only: the room breathes, very slowly
            bg = pi.breathe(bg, t, lk.breathe, lk.breathe_period)
        return composite(bg, blur, P, A, lk, fg, opacity, rng=self.rng)


def render_take(take: Path, out: Path, *, data: Dict[str, Any], visuals: Optional[Path] = None, quality: str = "hq", use_model: bool = True,
                checkpoint: Optional[Path] = None, log: Callable[[str], None] = lambda m: None,
                progress: Optional[Callable[..., None]] = None, project: Optional[Path] = None, engine: Optional[str] = None) -> Dict[str, Any]:
    """Render the presenter composite for a take → ``out`` (video only, 1920×1080). ``visuals``: the crisp stage
    (re-rendered slides) on the take clock; without it the stage behind is a dark frame (set layouts are unaffected).
    Resumable: 10-second chunks in ``checkpoint``."""
    from PIL import Image
    side = load_sidecar(take)
    cam = camera_path(take, side)
    if not cam:
        raise FileNotFoundError(f"no raw camera next to {take.name} (expected {take.stem}.camera.webm)")
    beats = {}
    try:
        beats = json.loads(take.with_name(take.stem + ".beats.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    info = probe(cam)
    fps = 30.0
    dur = float(side.get("duration") or beats.get("duration") or 0) or ((info["duration"] or 0) + float(side.get("offset") or 0))
    overrides = [e for e in side.get("events") or [] if isinstance(e, dict) and any(k in e for k in ("look", "layout", "bg", "pos", "size"))]
    segs = ps.timeline(data, beats.get("events") or [{"t": 0, "beat": 1}], overrides, dur)
    if side.get("enabled") is False:
        segs = [dict(s, layout="off") for s in segs]
    cw, ch = (info["w"] or 1280), (info["h"] or 720)
    if quality == "hq" and ch > 1080:
        cw, ch = int(cw * 1080 / ch), 1080
    plate = None
    pp = (project / str(side.get("plate") or "presenter/plate.png")) if project else None
    noise = None
    if pp and pp.is_file():
        plate = mt.resize(np.asarray(Image.open(pp).convert("RGB"), F32) / 255, cw, ch)
        noise = load_noise(pp.with_name(pp.stem + "-noise.png"), cw, ch)
    # the matte engine: the take's recorded choice (Camera panel), else auto = Best (RVM) when installed, else the live
    # person model (MediaPipe) at full resolution, else MODNet; --no-model / use_model=False = the room key
    want = engine or os.environ.get("KHORDEGIR_PRESENTER_ENGINE") or str((side.get("params") or {}).get("exportEngine") or "auto")
    if (side.get("params") or {}).get("matte") == "key" and not engine:
        want = "modnet"   # the owner picked the old room key live: the export keeps its MODNet-fused key
    # a fresh background scan (P9 → BMV2): the scan exists and was made with this camera at this size (plate.json);
    # a light change during the take is caught frame by frame (Bmv2Model.scan_ok → the person model for those frames)
    fresh = False
    if plate is not None and pp is not None:
        fresh = True
        try:
            pm = json.loads(pp.with_name("plate.json").read_text(encoding="utf-8")).get("cam") or {}
            if pm.get("w") and pm.get("h") and (int(pm["w"]), int(pm["h"])) != (int(info["w"] or cw), int(info["h"] or ch)):
                fresh = False
                log("presenter: the background scan was made with another camera size — not used for BMV2")
        except (OSError, ValueError, TypeError):
            pass
    if is_natural(side):   # Background removal off: no matte, no model — the camera picture cropped at full resolution
        kind, model = "natural", None
    else:
        kind, model = pml.load_engine(want if use_model else "key", log, str((side.get("params") or {}).get("segModel") or "auto"),
                                      plate=plate, fresh_scan=fresh)
    offset = float(side.get("offset") or 0)
    ck = Path(checkpoint) if checkpoint else out.with_name(out.stem + ".presenter-parts")
    ck.mkdir(parents=True, exist_ok=True)
    n_chunks = max(1, int(math.ceil(dur / CHUNK_S)))
    parts: List[Path] = []
    done_frames = 0
    total_frames = int(round(dur * fps))
    for ci in range(n_chunks):
        part = ck / f"part-{ci:04d}.mp4"
        parts.append(part)
        t0, t1 = ci * CHUNK_S, min(dur, (ci + 1) * CHUNK_S)
        nfr = int(round((t1 - t0) * fps))
        if part.is_file() and part.stat().st_size > 0 and (ck / f"part-{ci:04d}.ok").is_file():
            done_frames += nfr
            continue
        # each chunk starts its temporal state a second early (warm-up frames are not written) → seamless joins
        warm = min(t0, 1.0)
        rend = Renderer(data, side, plate, model, project, (cw, ch), fps, quality, noise, engine=kind)
        w = Writer(part, fps)
        cam_it = frames(cam, cw, ch, fps, start=t0 - warm - offset if t0 - warm - offset > 0 else 0.0)
        lead = max(0, int(round((offset - (t0 - warm)) * fps)))  # camera started after this point: no picture yet
        vis_it = frames(visuals, OUT_W, OUT_H, fps, start=t0 - warm) if visuals and Path(visuals).is_file() else None
        blank = np.zeros((ch, cw, 3), F32)
        try:
            for i in range(int(round(warm * fps)) + nfr):
                t = t0 - warm + i / fps
                c = blank if i < lead else next(cam_it, None)
                if c is None:
                    c = blank
                st = next(vis_it, None) if vis_it else None
                img = rend.frame(c, ps.state_at(segs, t), st, t)
                if t >= t0 - 1e-6:
                    w.write(img)
                    done_frames += 1
                    if progress and done_frames % 15 == 0:
                        progress(done_frames, total_frames, "frames")
            w.close()
        except BaseException:
            w.abort()  # never leave an encoder running on a half-written part
            raise
        (ck / f"part-{ci:04d}.ok").write_text("ok", encoding="utf-8")
        log(f"presenter: {min(t1, dur):.0f} / {dur:.0f} s")
    lst = ck / "parts.txt"
    lst.write_text("".join(f"file '{p.name}'\n" for p in parts), encoding="utf-8")
    tmp = out.with_name(out.stem + ".tmp" + out.suffix)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(tmp)], check=True)
    os.replace(tmp, out)
    names = {"natural": "none (background removal off — natural camera, cropped)", "bmv2": "BMV2 with the background scan", "rvm": "Best (RVM)", "mediapipe": "person model (live engine, full resolution)", "modnet": "modnet", "key": "key (live quality)"}
    return {"out": str(out), "frames": total_frames, "matte": names.get(kind, kind), "engine": kind, "timeline": ps.describe(segs),
            "camera": cam.name, "crop": take_crop(side) if not is_natural(side) else (take_crop(side) or ps.normalize_crop("wide"))}


def main(argv: Optional[List[str]] = None) -> int:
    import argparse
    from .project import load_project
    ap = argparse.ArgumentParser(prog="khordegir presenter", description="Presenter Studio: sets, high-quality cutout composite")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("composite", help="redo the cutout of a take at full quality and composite it at 1920×1080")
    c.add_argument("take"); c.add_argument("--visuals"); c.add_argument("--out"); c.add_argument("--project")
    c.add_argument("--quality", choices=("hq", "fast"), default="hq"); c.add_argument("--no-model", action="store_true")
    c.add_argument("--engine", choices=("auto", "bmv2", "mediapipe", "modnet", "rvm", "key"), default=None,
                   help="matte engine (default: the take's choice, else auto = RVM when installed, else the live person model)")
    r_ = sub.add_parser("install-rvm", help="install Robust Video Matting locally (GPL-3.0, not bundled) as the Best (RVM) export engine")
    r_.add_argument("--variant", choices=("fp16", "fp32"), default="fp16"); r_.add_argument("--from", dest="src", help="a downloaded .onnx to verify and install")
    cr = sub.add_parser("crop", help="set the camera crop of existing takes (their raw .camera.webm is cropped at full resolution on Export)")
    cr.add_argument("takes", nargs="+", help="take files (.webm / .mp4) or folders of takes")
    cr.add_argument("--preset", choices=("tight", "medium", "wide"), default=None)
    cr.add_argument("--zoom", type=float, default=None, help="1 (wide) … 4")
    cr.add_argument("--center", default=None, help="cx,cy — the crop's centre, 0…1 of the picture (default: the preset's)")
    g = cr.add_mutually_exclusive_group()
    g.add_argument("--natural", action="store_true", help="background removal off for these takes (the real camera picture)")
    g.add_argument("--cutout", action="store_true", help="background removal on for these takes")
    cr.add_argument("--clear", action="store_true", help="remove the crop (cutout takes go back to automatic framing)")
    sub.add_parser("sets", help="re-paint the virtual sets (assets/presenter/sets)")
    sub.add_parser("plates", help="re-bake the photographic Dark studio sets from their CC0 HDRI (downloads ~100 MB once)")
    sub.add_parser("model", help="download the MODNet matting model now (26 MB)")
    a = ap.parse_args(argv)
    if a.cmd == "sets":
        from . import presenter_sets
        for p in presenter_sets.render_all():
            print(p)
        return 0
    if a.cmd == "plates":
        from . import presenter_plates
        for p in presenter_plates.render_all():
            print(p)
        return 0
    if a.cmd == "install-rvm":
        try:
            pml.install_rvm(a.variant, print, Path(a.src) if a.src else None)
        except Exception as e:
            print(f"install-rvm failed: {e}")
            return 1
        return 0
    if a.cmd == "crop":
        crop: Any = None
        if not a.clear:
            crop = {"preset": a.preset or ("custom" if a.zoom or a.center else "medium")}
            if a.zoom is not None:
                crop["zoom"] = a.zoom
            if a.center:
                cx, cy = (float(v) for v in a.center.split(","))
                crop.update(cx=cx, cy=cy)
        n = 0
        for t in takes_with_camera([Path(x) for x in a.takes]):
            print(json.dumps(apply_crop(t, crop, True if a.cutout else (False if a.natural else None)), ensure_ascii=False))
            n += 1
        if not n:
            print("no takes with a raw camera (<take>.camera.webm + <take>.presenter.json) found")
        return 0 if n else 1
    if a.cmd == "model":
        p = fetch_model(print)
        print(p or "model unavailable")
        return 0 if p else 1
    take = Path(a.take).resolve()
    pdir = Path(a.project).resolve() if a.project else take.parent.parent
    data = {}
    try:
        data = load_project(pdir, auto_lipsync=False).get("raw") or {}
    except Exception:
        pass
    out = Path(a.out) if a.out else take.with_name(take.stem + ".presenter.mp4")
    r = render_take(take, out, data=data, visuals=Path(a.visuals) if a.visuals else None, quality=a.quality, use_model=not a.no_model,
                    engine=a.engine, log=print, project=pdir, progress=lambda d, t, u: print(f"PROGRESS {d}/{t} {u}", flush=True))
    print(json.dumps(r, ensure_ascii=False))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
