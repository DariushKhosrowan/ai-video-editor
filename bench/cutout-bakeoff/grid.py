"""grid.py -> bakeoff.png: the owner's reference frames (ours vs Google Meet) on top, then the same hard frames
(raised hand with finger gaps, fast lateral move, curly hair on a busy wall, the raised hand beside the face on the
off-white wall) for the top models, each cut out over a dark studio colour (a wall halo shows as a bright rim) with
the cropped region enlarged. Columns given as model:variant:label on the command line."""
import sys, os, json
import numpy as np, cv2
B = "/workspace/work/perf/bakeoff"; U = "/workspace/files/uploads"
sys.path.insert(0, os.path.dirname(__file__)); from run import CLIPS
ROWS = [("gs-wave", "020", (230, 20, 760, 380), "raised hand, finger gaps (green-screen truth)"),
        ("gs-move", "014", (250, 0, 1050, 450), "fast lateral move, 54 px/frame at 15 fps (truth)"),
        ("real-8135343", "020", (330, 0, 950, 349), "curly hair on a busy mural (no truth)"),
        ("hand-gap-wall", "020", (0, 140, 760, 568), "hand beside face on off-white wall")]
cols = [c.split(":") for c in sys.argv[1:]]
TW, TH = 380, 214; BG = np.array([0.10, 0.085, 0.075], np.float32)  # the dark warm studio look
font = cv2.FONT_HERSHEY_SIMPLEX
def label(img, t, y=18, s=0.5):
    cv2.putText(img, t, (6, y), font, s, (0, 0, 0), 3, cv2.LINE_AA); cv2.putText(img, t, (6, y), font, s, (255, 255, 255), 1, cv2.LINE_AA); return img
def tile(frame, a, rect):
    x0, y0, x1, y1 = rect
    c = frame * a[..., None] + BG * (1 - a[..., None])
    c = c[y0:y1, x0:x1]; c = cv2.resize(c, (TW, TH), interpolation=cv2.INTER_AREA if (x1 - x0) > TW else cv2.INTER_CUBIC)
    return (np.clip(c, 0, 1) * 255).astype(np.uint8)
rows = []
# banner: the owner's own frames
refs = [("image-bdca77c8fc3f.webp", "OURS: raised hand, wall in the gap"), ("image-c922e98cd9df.webp", "OURS: halo while moving"),
        ("image-1d81c08c2b4f.webp", "GOOGLE MEET: clean (target)"), ("image-32bc9e2043a1.webp", "GOOGLE MEET: blur")]
W = TW * (len(cols) + 1); bw = W // 4; ban = []
for f, t in refs:
    im = cv2.imread(f"{U}/{f}") if f.endswith(".png") else cv2.cvtColor(np.asarray(__import__("PIL.Image", fromlist=["Image"]).open(f"{U}/{f}").convert("RGB")), cv2.COLOR_RGB2BGR)
    h, w = im.shape[:2]
    if "OURS" in t: crop = im[int(h * 0.04):int(h * 0.57), 0:int(w * 0.74)]
    elif "clean" in t: crop = im[int(h * 0.17):int(h * 0.93), int(w * 0.085):int(w * 0.855)]
    else: crop = im[int(h * 0.17):int(h * 0.93), 0:int(w * 0.745)]
    bh = int(bw * crop.shape[0] / crop.shape[1]); ban.append(label(cv2.resize(crop, (bw, bh), interpolation=cv2.INTER_AREA), t, s=0.55))
bh = max(b.shape[0] for b in ban); ban = np.hstack([np.pad(b, ((0, bh - b.shape[0]), (0, 0), (0, 0))) for b in ban])
ban = np.pad(ban, ((0, 0), (0, W - ban.shape[1]), (0, 0)))
rows.append(ban)
for clip, fr, rect, title in ROWS:
    d = CLIPS[clip]; frame = cv2.imread(f"{d}/{fr}.jpg").astype(np.float32) / 255
    if frame.shape[:2] != (720, 1280): frame = cv2.resize(frame, (1280, 720), interpolation=cv2.INTER_AREA)
    gtp = f"{d}/alpha/{fr}.png"
    first = (label(tile(frame, cv2.resize(cv2.imread(gtp, 0), (1280, 720)).astype(np.float32) / 255, rect), "truth" + (" (MODNet-made)" if clip == "hand-gap-wall" else ""))
             if os.path.exists(gtp) else label((cv2.resize(frame[rect[1]:rect[3], rect[0]:rect[2]], (TW, TH)) * 255).astype(np.uint8), "input"))
    label(first, title, y=TH - 8, s=0.42)
    ts = [first]
    for m, v, lab in cols:
        p = f"{B}/out/{clip}/{m}/{v}/{fr}.png"
        if not os.path.exists(p) and v == "gfp": p = f"{B}/out/{clip}/{m}/gf/{fr}.png"
        if not os.path.exists(p): ts.append(label(np.full((TH, TW, 3), 40, np.uint8), f"{lab}: n/a")); continue
        a = cv2.imread(p, 0).astype(np.float32) / 255
        ts.append(label(tile(frame, a, rect), lab))
    rows.append(np.hstack(ts))
img = np.vstack([np.pad(r, ((0, 4), (0, 0), (0, 0)), constant_values=255) for r in rows])
cv2.imwrite(f"{B}/bakeoff.png", img); print(img.shape)
