"""metrics.py -> out/metrics.json: per clip x model x variant (raw / gf / gfp), against the clip's alpha/ ground truth.
iou       IoU of alpha>0.5
edge      mean |alpha - gt| (x100) in a 4 px band around the true edge (hair, fingers, motion blur)
gap       mean alpha (x100) kept on the WALL inside the person's closed outline (between fingers, hand-head, arm-body)
halo      outward halo width in px: pixels with alpha>0.1 that are wall (gt<0.02) / length of the true outline
lost      % of surely-person pixels (gt>0.98) with alpha<0.7
flicker   mean |d alpha - d gt| frame to frame (x100) in the edge band (temporal noise that is not real motion)
real-8135343 has no ground truth: iou/edge against the RVM+MODNet consensus (raw), gap/halo not computed."""
import os, json, sys
import numpy as np, cv2
B = "/workspace/work/perf/bakeoff"
sys.path.insert(0, os.path.dirname(__file__)); from run import CLIPS
# scored at 640x360 (half the 720p frame); kernels and the halo width are in 720p pixels
K31 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21)); K9 = np.ones((5, 5), np.uint8); K81 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41))
ld = lambda p: cv2.resize(cv2.imread(p, 0), (640, 360), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
def gt_frames(clip):
    d = CLIPS[clip]
    if os.path.isdir(f"{d}/alpha"): return {n[:-4]: f"{d}/alpha/{n}" for n in sorted(os.listdir(f"{d}/alpha"))}, None
    return None, None
def score(clip, model, var, gts=None, cons=None):
    d = f"{B}/out/{clip}/{model}/{var}"
    if not os.path.isdir(d): return None
    names = sorted(os.listdir(d)); r = {k: [] for k in ("iou", "edge", "gap", "halo", "lost", "flicker")}
    pa = pg = None
    for i, n in enumerate(names):
        a = ld(f"{d}/{n}")
        g = ld(gts[n[:-4]]) if gts else cons[n[:-4]]
        if a.shape != g.shape: a = cv2.resize(a, (g.shape[1], g.shape[0]))
        P, G = a > 0.5, g > 0.5
        edge = ((g > 0.02) & (g < 0.98)) | (cv2.morphologyEx(G.astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0)
        band = cv2.dilate(edge.astype(np.uint8), K9) > 0
        if i >= 3:   # temporal warm-up
            r["iou"].append((P & G).sum() / max(1, (P | G).sum())); r["edge"].append(np.abs(a - g)[band].mean() * 100)
            if gts:
                gu8 = G.astype(np.uint8)
                closed = cv2.morphologyEx(cv2.copyMakeBorder(gu8, 20, 20, 20, 20, cv2.BORDER_REPLICATE), cv2.MORPH_CLOSE, K31)[20:-20, 20:-20] > 0
                gap = closed & (g < 0.02)
                gap = cv2.erode(gap.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
                if gap.sum() > 40: r["gap"].append(a[gap].mean() * 100)
                near = (cv2.dilate(gu8, K81) > 0) & (g < 0.02)
                outline = (cv2.morphologyEx(gu8, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0).sum() / 2
                r["halo"].append(2 * ((a > 0.1) & near).sum() / max(1, outline))
                r["lost"].append((a[g > 0.98] < 0.7).mean() * 100)
                if pa is not None:
                    bb = band | (cv2.dilate(((pg > 0.02) & (pg < 0.98)).astype(np.uint8), K9) > 0)
                    r["flicker"].append(np.abs((a - pa) - (g - pg))[bb].mean() * 100)
        pa, pg = a, g
    return {k: (round(float(np.mean(v)), 4) if v else None) for k, v in r.items()} | {"min_iou": round(float(np.min(r["iou"])), 4)}
if __name__ == "__main__":
    only = set(sys.argv[1:])
    mp = f"{B}/out/metrics.json"
    res = json.load(open(mp)) if os.path.exists(mp) else {}
    for clip in CLIPS:
        cd = f"{B}/out/{clip}"
        if not os.path.isdir(cd): continue
        gts, cons = gt_frames(clip)[0], None
        if gts is None:   # consensus of the two matting models
            r1, r2 = f"{cd}/rvm-mnv3/raw", f"{cd}/modnet/raw"
            if not (os.path.isdir(r1) and os.path.isdir(r2)): continue
            cons = {n[:-4]: (ld(f"{r1}/{n}") + ld(f"{r2}/{n}")) / 2 for n in sorted(os.listdir(r1))}
        for model in sorted(os.listdir(cd)):
            if only and model not in only: continue
            for var in ("raw", "gf", "gfp"):
                s = score(clip, model, var, gts, cons)
                if s:
                    t = json.load(open(f"{cd}/{model}/times.json")) if os.path.exists(f"{cd}/{model}/times.json") else {}
                    res.setdefault(clip, {}).setdefault(model, {})[var] = s | {"model_ms": round(t.get("model_ms", 0), 1), "gf_ms": round(t.get("gf_ms", 0), 1)}
        print(clip, "done", flush=True)
        cur = json.load(open(mp)) if os.path.exists(mp) else {}
        for c, mm in res.items(): cur.setdefault(c, {}).update(mm)
        json.dump(cur, open(mp, "w"), indent=1)
