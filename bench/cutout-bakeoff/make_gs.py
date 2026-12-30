"""Ground-truth test clips from a green-screen Pexels clip (an alpha that does NOT come from any model under test).
Source: Pexels 30400393 "Young Man Expressively Speaking on Green Screen" by Hrutik Tidke, Pexels licence (free to use),
https://www.pexels.com/video/young-man-expressively-speaking-on-green-screen-30400393 . Media stays OUT of git.
Chroma key at 1920x1080 -> alpha GT; despilled person composited over a bright off-white wall (the owner's room),
auto-exposure drift, sensor noise, slight blur; written at 1280x720 (and the raw 1080p for timing).
  gs-wave/  : the raised waving hand beside the face (0.0-2.7 s)
  gs-talk/  : hands gesturing in front of the body, hair (20-23 s)
  gs-move/  : fast lateral slide (up to 70 px/frame at 720p) with matching motion blur on image AND alpha
each: NNN.jpg, alpha/NNN.png, plate.jpg (= the correct background scan), meta.json"""
import os, sys, json, subprocess
import numpy as np, cv2
from scipy import ndimage as ndi
D = "/workspace/work/perf/bakeoff/data"; SRC = f"{D}/gs30400393.mp4"
W, H = 1280, 720
def wall(seed=3, base=(0.86, 0.86, 0.84), lo=0.80, hi=1.0, gx=0.6):   # same off-white wall as cutout-harness/prepare5.py
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    g = lo + (hi - lo) * (1 - np.hypot((xx / W - gx) * 1.2, yy / H - 0.35))
    tex = cv2.resize((rng.normal(0.5, 0.15, (H // 8, W // 8))).clip(0, 1).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    p = np.clip(g, 0.5, 1.05)[..., None] * np.array(base, np.float32) * (1 + (tex[..., None] - 0.5) * 0.03)
    p[300:360, 1130:1170] = p[300:360, 1130:1170] * 0.92 + 0.06
    p[:, 60:72] *= 0.88
    return np.clip(p, 0, 1).astype(np.float32)
def key(rgb):   # rgb float 0..1 HxWx3 -> alpha, despilled fg
    R, G, B = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    k = (G - (R + B) / 2) / np.maximum(G, 0.05)
    a = 1 - np.clip((k - 0.10) / (0.36 - 0.10), 0, 1)
    # garbage matte: keep the person's connected blob(s), drop specks of spill/noise
    lab, n = ndi.label(a > 0.5)
    if n > 1:
        sz = ndi.sum(np.ones_like(a), lab, range(1, n + 1)); keep = np.isin(lab, 1 + np.where(sz > 0.002 * a.size)[0])
        near = ndi.binary_dilation(keep, iterations=6)
        a = np.where(near, a, 0); a = np.where(ndi.binary_fill_holes(keep) & (a > 0.3), np.maximum(a, ndi.binary_erosion(ndi.binary_fill_holes(keep), iterations=3)), a)
    a = np.where(a < 0.03, 0, np.where(a > 0.97, 1, a)).astype(np.float32)
    fg = rgb.copy(); fg[..., 1] = np.minimum(G, np.maximum(R, B) * 1.02 + 0.01)   # despill
    return a, fg
def frames(start, n, fps):
    p = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(start), "-i", SRC, "-vf", f"fps={fps}", "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(p, np.uint8).reshape(-1, 1080, 1920, 3)
def build(name, start, n, fps=15, shifts=None, noise=0.012, gain=(1.0, 1.08)):
    out = f"{D}/{name}"; os.makedirs(out + "/alpha", exist_ok=True); os.makedirs(out + "/1080", exist_ok=True)
    pl = wall(); cv2.imwrite(f"{out}/plate.jpg", cv2.cvtColor((pl * 255).astype(np.uint8), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 95])
    rng = np.random.default_rng(1); fr = frames(start, n, fps)
    for i, f in enumerate(fr):
        rgb = f.astype(np.float32) / 255
        a, fg = key(rgb)
        a = cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA); fg = cv2.resize(fg, (W, H), interpolation=cv2.INTER_AREA)
        if shifts is not None:
            s = int(shifts[i]); v = int(shifts[i] - (shifts[i - 1] if i else 0))
            M = np.float32([[1, 0, s], [0, 1, 0]])
            a = cv2.warpAffine(a, M, (W, H)); fg = cv2.warpAffine(fg, M, (W, H))
            fga = fg * a[..., None]
            if abs(v) > 2:   # motion blur along x on premultiplied colour and alpha (what a 1/60 s shutter does)
                k = np.ones((1, abs(v) // 2 + 1), np.float32); k /= k.sum()
                fga = cv2.filter2D(fga, -1, k); a = cv2.filter2D(a, -1, k)
        else:
            fga = fg * a[..., None]
        g = gain[0] + (gain[1] - gain[0]) * min(1, i / max(1, n * 0.6))
        comp = fga + (1 - a[..., None]) * pl * g
        comp = cv2.GaussianBlur(comp, (0, 0), 0.6) + rng.normal(0, noise, comp.shape).astype(np.float32)
        comp = np.clip(comp, 0, 1)
        cv2.imwrite(f"{out}/{i+1:03d}.jpg", cv2.cvtColor((comp * 255 + 0.5).astype(np.uint8), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 92])
        cv2.imwrite(f"{out}/alpha/{i+1:03d}.png", (a * 255 + 0.5).astype(np.uint8))
        if i < 8:   # a few 1080p frames for timing at the owner's other camera mode
            cv2.imwrite(f"{out}/1080/{i+1:03d}.jpg", cv2.cvtColor((cv2.resize(comp, (1920, 1080), interpolation=cv2.INTER_CUBIC) * 255).astype(np.uint8), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 92])
    json.dump({"source": "https://www.pexels.com/video/young-man-expressively-speaking-on-green-screen-30400393", "author": "Hrutik Tidke",
               "licence": "Pexels licence (free to use)", "start": start, "n": n, "fps": fps, "shift_px": None if shifts is None else [int(x) for x in shifts]},
              open(f"{out}/meta.json", "w"), indent=1)
if __name__ == "__main__":
    w = sys.argv[1]
    if w == "wave": build("gs-wave", 0.0, 36, 13)
    if w == "talk": build("gs-talk", 20.0, 30, 10)
    if w == "move":
        t = np.arange(30); sh = 260 * np.sin(2 * np.pi * t / 15)   # peak ~110 px/frame at 15 fps ≈ a fast lean
        build("gs-move", 8.0, 30, 15, shifts=sh)
