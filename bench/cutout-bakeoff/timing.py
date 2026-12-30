"""timing.py -> out/timing.json: CPU ms per frame here (2 vCPU Neoverse-V2 / aarch64, onnxruntime + LiteRT XNNPACK,
2 threads), model call incl. its resize in/out, on 720p and 1080p frames; min over 3 rounds of the median of 6 frames
(the min strips the noise of another agent's jobs sharing the 2 CPUs). Also our export refinement (MlMatter)."""
import sys, os, json, time
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, "/workspace/work/wt-bakeoff/khordegir-studio")
import models
from khordegir import presenter_ml as pm
D = "/workspace/work/perf/bakeoff/data/gs-wave"
rd = lambda p: cv2.cvtColor(cv2.imread(p), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
F720 = [rd(f"{D}/{i:03d}.jpg") for i in range(1, 7)]; F1080 = [rd(f"{D}/1080/{i:03d}.jpg") for i in range(1, 7)]
plate = rd(f"{D}/plate.jpg"); out = {}
names = sys.argv[1:] or ["mp-landscape", "mp-square", "mp-land+roi-square", "mp-multiclass", "mp-land+roi-multiclass", "pphumanseg-v1", "pphumanseg-v2-192",
                         "pphumanseg-v2-320x192", "pphumanseg-v2-portrait-256x144", "rvm-mnv3", "ppmatting-v2-human", "modnet", "bmv2-plate", "u2net-human"]
for n in names:
    r = {}
    for lab, fr in (("720", F720), ("1080", F1080)):
        if n in ("u2net-human", "modnet", "bmv2-plate", "ppmatting-v2-human") and lab == "1080" and n != "bmv2-plate": continue
        m = models.make(n, plate if lab == "720" else cv2.resize(plate, (1920, 1080)))
        m(fr[0]); best = 1e9
        rounds = 2 if n in ("u2net-human", "modnet", "bmv2-plate") else 3
        for _ in range(rounds):
            ts = []
            for f in (fr[:3] if rounds == 2 else fr):
                t = time.perf_counter(); m(f); ts.append((time.perf_counter() - t) * 1000)
            best = min(best, float(np.median(ts)))
        r[lab] = round(best, 1)
    out[n] = r; print(n, r, flush=True)
for lab, fr in (("720", F720), ("1080", F1080)):
    for soft in (False, True):
        g = pm.MlMatter(None); a = np.full(fr[0].shape[:2], 0.5, np.float32); g.alpha(fr[0], a, soft); best = 1e9
        for _ in range(3):
            ts = []
            for f in fr: t = time.perf_counter(); g.alpha(f, a, soft); ts.append((time.perf_counter() - t) * 1000)
            best = min(best, float(np.median(ts)))
        out[f"refine-{'mat' if soft else 'seg'}"] = out.get(f"refine-{'mat' if soft else 'seg'}", {}) | {lab: round(best, 1)}
tp = "/workspace/work/perf/bakeoff/out/timing.json"
cur = json.load(open(tp)) if os.path.exists(tp) else {}
if sys.argv[1:]: out = {k: v for k, v in out.items() if not k.startswith("refine-")}
cur.update(out); print(out); json.dump(cur, open(tp, "w"), indent=1)
