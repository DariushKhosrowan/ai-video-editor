"""Every candidate person model behind one call: m(frame float32 HxWx3 RGB 0..1) -> alpha/confidence float32 at the frame size.
Weights live in /workspace/work/perf/bakeoff/models (NOT in git). kind: 'seg' (a confidence mask, our engine firms it
with mlLo/mlHi) or 'mat' (a soft alpha: MODNet / RVM / BMV2 / BiRefNet / U2Net)."""
import os, time
import numpy as np, cv2
M = os.environ.get("BAKEOFF_MODELS", "/workspace/work/perf/bakeoff/models")
F32 = np.float32
def rs(x, w, h, interp=cv2.INTER_LINEAR): return cv2.resize(x, (w, h), interpolation=interp)
def ort_sess(name):
    import onnxruntime as ort
    o = ort.SessionOptions(); o.intra_op_num_threads = int(os.environ.get("BAKEOFF_THREADS", "2")); o.log_severity_level = 3
    return ort.InferenceSession(f"{M}/{name}", o, providers=["CPUExecutionProvider"])

class MediaPipe:
    kind = "seg"
    FILES = {"landscape": "selfie_segmenter_landscape.tflite", "square": "selfie_segmenter.tflite", "multiclass": "selfie_multiclass_256x256.tflite"}
    def __init__(self, which="landscape"):
        from ai_edge_litert.interpreter import Interpreter
        self.it = Interpreter(model_path=f"{M}/{self.FILES[which]}", num_threads=2); self.it.allocate_tensors()
        self.i = self.it.get_input_details()[0]; self.o = self.it.get_output_details()[0]
        _, self.h, self.w, _ = [int(v) for v in self.i["shape"]]
        self.multi = which == "multiclass"
    def raw(self, img):   # img already at any size -> model-size confidence
        x = rs(img, self.w, self.h)
        if self.multi: x = x * 2 - 1   # multiclass reads [-1, 1] and returns logits (the selfie models: [0, 1] -> confidence)
        self.it.set_tensor(self.i["index"], x[None].astype(F32)); self.it.invoke()
        out = self.it.get_tensor(self.o["index"])[0].astype(F32)
        if self.multi:
            e = np.exp(out - out.max(-1, keepdims=True)); return (1 - e[..., 0] / e.sum(-1)).astype(F32)
        return np.clip(out[..., 0], 0, 1)
    def __call__(self, f):
        H, W = f.shape[:2]; return rs(self.raw(f), W, H)

class MediaPipeROI:
    """The full-frame landscape pass every frame (cheap: finds him, covers anything outside the crop) + a second pass
    of the square (or multiclass) model on a crop around the previous frame's person, so he fills its 256x256 input."""
    kind = "seg"
    def __init__(self, roi_model="square", pad=0.18, fallback_full_roi=False):
        self.full = MediaPipe("landscape"); self.roi = MediaPipe(roi_model); self.pad = pad; self.prev = None
        self.ff = fallback_full_roi   # when he fills the frame (no useful crop): run the ROI model on the whole frame, not landscape
    def reset(self): self.prev = None
    def __call__(self, f):
        H, W = f.shape[:2]
        a = rs(self.full.raw(f), W, H)
        ref = a if self.prev is None else np.maximum(a, self.prev)
        ys, xs = np.where(ref > 0.5)
        if len(xs) < 200: self.prev = a; return a
        x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
        bw, bh = x1 - x0, y1 - y0; p = self.pad * max(bw, bh)
        x0, x1, y0, y1 = x0 - p, x1 + p, y0 - p, y1 + p
        s = max(x1 - x0, y1 - y0); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2   # square crop (may run off the frame: padded)
        x0, y0 = int(cx - s / 2), int(cy - s / 2); s = int(s)
        if s >= 0.98 * W:
            if self.ff: a = rs(self.roi.raw(f), W, H)
            self.prev = a; return a
        pad = cv2.copyMakeBorder(f, max(0, -y0), max(0, y0 + s - H), max(0, -x0), max(0, x0 + s - W), cv2.BORDER_REPLICATE)
        oy, ox = max(0, -y0), max(0, -x0)   # the padded frame's origin sits at (-ox, -oy)
        crop = pad[y0 + oy: y0 + oy + s, x0 + ox: x0 + ox + s]
        r = rs(self.roi.raw(crop), s, s)
        # paste back with a feathered border (the crop's own edge is less trusted), landscape pass outside
        wgt = np.ones((s, s), F32); e = max(4, s // 24)
        ramp = np.minimum(np.arange(s) / e, 1).astype(F32); wgt = np.minimum(ramp[None, :], ramp[None, ::-1]) * np.minimum(ramp[:, None], ramp[::-1, None])
        out = a.copy(); X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + s), min(H, y0 + s)
        rr, ww = r[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0], wgt[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
        out[Y0:Y1, X0:X1] = ww * rr + (1 - ww) * a[Y0:Y1, X0:X1]
        self.prev = out
        return out

class PPHumanSeg:
    kind = "seg"
    def __init__(self, file="pphumansegv2_lite.onnx", w=192, h=192):
        self.s = ort_sess(file); self.w, self.h = w, h; self.inp = self.s.get_inputs()[0].name
    def __call__(self, f):
        H, W = f.shape[:2]
        x = ((rs(f, self.w, self.h) - 0.5) / 0.5).transpose(2, 0, 1)[None].astype(F32)
        o = self.s.run(None, {self.inp: x})[0][0]
        return rs(np.clip(o[1], 0, 1).astype(F32), W, H)

class PPMatting:
    """PP-MattingV2 (STDC1, human, PaddleSeg) exported at a fixed 512x512 (the frame is stretched to it)."""
    kind = "mat"
    def __init__(self, file="ppmattingv2_human.onnx", n=512): self.s = ort_sess(file); self.n = n
    def __call__(self, f):
        H, W = f.shape[:2]
        x = ((rs(f, self.n, self.n, cv2.INTER_AREA) - 0.5) / 0.5).transpose(2, 0, 1)[None].astype(F32)
        return rs(np.clip(self.s.run(None, {"img": x})[0][0, 0], 0, 1).astype(F32), W, H, cv2.INTER_CUBIC).clip(0, 1)

class Modnet:
    kind = "mat"
    def __init__(self, w=896, h=512): self.s = ort_sess("modnet.onnx"); self.w, self.h = w, h
    def __call__(self, f):
        H, W = f.shape[:2]
        x = ((rs(f, self.w, self.h, cv2.INTER_AREA) - 0.5) / 0.5).transpose(2, 0, 1)[None].astype(F32)
        return rs(np.clip(self.s.run(None, {"input": x})[0][0, 0], 0, 1), W, H, cv2.INTER_CUBIC).clip(0, 1)

class Rvm:
    kind = "mat"
    def __init__(self, file="rvm_fp32.onnx", ratio=None): self.s = ort_sess(file); self.ratio = ratio; self.reset()
    def reset(self): z = np.zeros((1, 1, 1, 1), F32); self.rec = [z] * 4
    def __call__(self, f):
        H, W = f.shape[:2]
        dr = np.array([self.ratio or min(1.0, 512.0 / max(W, H))], F32)
        o = self.s.run(None, {"src": f.transpose(2, 0, 1)[None].astype(F32), "r1i": self.rec[0], "r2i": self.rec[1], "r3i": self.rec[2], "r4i": self.rec[3], "downsample_ratio": dr})
        _, pha, *self.rec = o
        return np.clip(pha[0, 0], 0, 1).astype(F32)

class Bmv2:
    """BackgroundMattingV2 (MobileNetV2, HD export: backbone at 1/4, refined at full res) with the background scan.
    The scan is gain-matched to the current exposure on surely-room pixels (previous alpha < 0.05), like our engine."""
    kind = "mat"
    def __init__(self, plate, file="bmv2_hd.onnx"):
        self.s = ort_sess(file); self.plate = plate; self.prev = None; self.g = np.ones(3, F32)
    def reset(self): self.prev = None; self.g = np.ones(3, F32)
    def __call__(self, f):
        H, W = f.shape[:2]; pl = self.plate if self.plate.shape[:2] == (H, W) else rs(self.plate, W, H)
        if self.prev is not None:
            sure = cv2.dilate((self.prev > 0.05).astype(np.uint8), np.ones((25, 25), np.uint8)) == 0
            if sure.sum() > 1000: self.g = np.clip(np.median(f[sure], 0) / np.maximum(np.median(pl[sure], 0), 1e-3), 0.7, 1.4).astype(F32)
        bg = np.clip(pl * self.g, 0, 1)
        o = self.s.run(["pha"], {"src": f.transpose(2, 0, 1)[None].astype(F32), "bgr": bg.transpose(2, 0, 1)[None].astype(F32)})[0]
        a = np.clip(o[0, 0], 0, 1).astype(F32); self.prev = a
        return a

class BiRefNet:
    kind = "mat"
    def __init__(self, file="birefnet_lite_fp16.onnx", size=1024): self.s = ort_sess(file); self.n = size
    def __call__(self, f):
        H, W = f.shape[:2]
        x = ((rs(f, self.n, self.n, cv2.INTER_AREA) - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]).transpose(2, 0, 1)[None].astype(F32)
        o = self.s.run(None, {"input_image": x})[0][0, 0].astype(F32)
        if o.min() < -0.01 or o.max() > 1.01: o = 1 / (1 + np.exp(-o))
        return rs(o, W, H, cv2.INTER_CUBIC).clip(0, 1)

class U2NetHuman:
    kind = "mat"
    def __init__(self): self.s = ort_sess("u2net_human_seg.onnx")
    def __call__(self, f):
        H, W = f.shape[:2]
        x = rs(f, 320, 320, cv2.INTER_AREA); x = x / max(x.max(), 1e-6)
        x = ((x - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]).transpose(2, 0, 1)[None].astype(F32)
        d = self.s.run(None, {"input.1": x})[0][0, 0]
        d = (d - d.min()) / max(d.max() - d.min(), 1e-6)
        return rs(d.astype(F32), W, H, cv2.INTER_CUBIC).clip(0, 1)

class Lag:
    """The same model, but the mask is one frame late (a segmenter worker that answers after the frame is drawn)."""
    def __init__(self, inner): self.m = inner; self.kind = inner.kind; self.prev = None
    def __call__(self, f):
        a = self.m(f); out = a if self.prev is None else self.prev; self.prev = a; return out

def make(name, plate=None):
    if name.endswith("-lag1"): return Lag(make(name[:-5], plate))
    return {
        "mp-landscape": lambda: MediaPipe("landscape"), "mp-square": lambda: MediaPipe("square"), "mp-multiclass": lambda: MediaPipe("multiclass"),
        "mp-land+roi-square": lambda: MediaPipeROI("square"), "mp-land+roi-multiclass": lambda: MediaPipeROI("multiclass"),
        "mp-roi-square": lambda: MediaPipeROI("square", fallback_full_roi=True), "mp-roi-multiclass": lambda: MediaPipeROI("multiclass", fallback_full_roi=True),
        "pphumanseg-v1": lambda: PPHumanSeg("pphumanseg_v1.onnx"), "pphumanseg-v2-192": lambda: PPHumanSeg("pphumansegv2_lite.onnx"),
        "pphumanseg-v2-320x192": lambda: PPHumanSeg("pphumansegv2_lite_320x192.onnx", 320, 192),
        "pphumanseg-v2-portrait-256x144": lambda: PPHumanSeg("pphumansegv2_portrait_256x144.onnx", 256, 144),
        "ppmatting-v2-human": lambda: PPMatting(),
        "modnet": lambda: Modnet(), "modnet-512x288": lambda: Modnet(512, 288),
        "rvm-mnv3": lambda: Rvm(), "bmv2-plate": lambda: Bmv2(plate), "birefnet-lite": lambda: BiRefNet(), "u2net-human": lambda: U2NetHuman(),
    }[name]()
