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
DEFAULTS = {"plateFuse": 1.0, "mlTemporal": 0.5, "gfRadius": 4, "gfEps": 0.0012, "edgeLo": 0.03, "edgeHi": 0.97, "mlLo": 0.2, "mlHi": 0.8,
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


def color_choke(m: np.ndarray, cam: np.ndarray, y: np.ndarray, pw: int) -> np.ndarray:
    """Colour choke (mirror of FS_MLFUSE): how much of the model's unsure band here is plainly the room — a FLAT pixel
    whose colour matches the room the model is sure of nearby (< 0.04) and none of the person it is sure of nearby
    (> 0.96). The 256×144 blob between a raised hand and the head, and between the fingers. Edge pixels (a mix) are
    left to the guided filter, so real edges are not thinned. Only the band's flat pixels are computed."""
    u = ss(0.03, 0.1, m) * (1 - ss(0.985, 0.998, m))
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
        b, f = mt < 0.04, mt > 0.96
        dB = np.where(b, np.minimum(dB, d), dB); nB += b
        dF = np.where(f, np.minimum(dF, d), dF); nF += f
    push = np.where((nB > 0.5) & (nF > 0.5), (1 - ss(0.05, 0.1, dB)) * ss(0.14, 0.26, dF), 0.0)
    out[ys, xs] = uu * flat * push
    return out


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
class MediaPipeModel:
    """The live engine's person model on a full frame → its confidence mask (model size, e.g. 256×144)."""

    def __init__(self, model: str = "landscape") -> None:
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

    def __call__(self, frame: np.ndarray) -> np.ndarray:
        if self._seg is not None:
            img = self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=np.ascontiguousarray(mt.to_u8(frame)))
            r = self._seg.segment(img)
            masks = r.confidence_masks
            if self.model == "multiclass":   # 0 = background: person = 1 − background
                return (1.0 - np.asarray(masks[0].numpy_view(), F32)).squeeze()
            return np.asarray(masks[0].numpy_view(), F32).squeeze()
        x = mt.resize(frame, self.w, self.h)[None].astype(F32)
        self._it.set_tensor(self._in["index"], x)
        self._it.invoke()
        out = np.asarray(self._it.get_tensor(self._out[0]["index"]), F32)[0]
        if out.shape[-1] > 1:   # multiclass: channel 0 = background
            return np.clip(1.0 - out[..., 0], 0, 1).astype(F32)
        return np.clip(out[..., 0], 0, 1).astype(F32)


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


def load_engine(engine: str, log: Callable[[str], None], seg_model: str = "square") -> Tuple[str, Any]:
    """(kind, model) for the export matte. kind ∈ rvm | mediapipe | modnet | key."""
    engine = (engine or "auto").lower()
    order = {"auto": ["rvm", "mediapipe", "modnet"], "best": ["rvm", "mediapipe", "modnet"], "rvm": ["rvm", "mediapipe", "modnet"],
             "mediapipe": ["mediapipe", "modnet"], "ml": ["mediapipe", "modnet"], "modnet": ["modnet", "mediapipe"], "key": []}.get(engine, ["mediapipe", "modnet"])
    for k in order:
        try:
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

    def _proc(self, frame: np.ndarray) -> Tuple[int, int]:
        h, w = frame.shape[:2]
        pw = min(self.proc_w, w)
        return pw, max(2, int(round(h * pw / w)))

    def alpha(self, frame: np.ndarray, mask: Optional[np.ndarray], soft_model: bool = False) -> np.ndarray:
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
            mm = np.clip((m - p["mlLo"]) / max(1e-3, p["mlHi"] - p["mlLo"]), 0.002, 0.998)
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
        if ct > 0 and mask is not None and not soft_model:
            L = L - ct * 7.0 * color_choke(m, cam, y, pw)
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
        # fast guided filter: coefficients at the processing size, applied to the full-resolution luma
        r = max(1, min(8, int(round(float(p["gfRadius"]) * pw / 640))))
        I = y - 0.5
        mI, mp_ = mt.box(I, r), mt.box(a, r)
        cov = mt.box(I * a, r) - mI * mp_
        var = np.maximum(mt.box(I * I, r) - mI * mI, 0)
        A = cov / (var + float(p["gfEps"]))
        B = mp_ - A * mI
        A, B = mt.box(A, r), mt.box(B, r)
        if (W, H) != (pw, ph):
            A, B = mt.resize(A, W, H), mt.resize(B, W, H)
            Y = mt.luma(frame) - 0.5
        else:
            Y = I
        out = np.clip(A * Y + B, 0, 1)
        return ss(float(p["edgeLo"]), float(p["edgeHi"]), out).astype(F32)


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
        if mode == "dim":
            y = mt.luma(out)[..., None]
            out = y + (out - y) * (1 - float(p.get("bgDesat", 0.55)))
            out = out * (1 - float(p.get("bgDim", 0.45)))
        yy, xx = np.mgrid[0:H, 0:W].astype(F32)
        vc = np.hypot((xx / W - 0.5), (yy / H - 0.5) * 0.75) * 1.4
        out = out * (1 - (0.10 + (0.25 if mode == "dim" else 0)) * polish * ss(0.35, 0.95, vc))[..., None]
        out = out * (1 + (np.array([0.985, 1.0, 1.02], F32) - 1) * polish)
        return np.clip(out, 0, 1).astype(F32)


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
