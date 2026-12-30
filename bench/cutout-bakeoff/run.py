"""run.py <model> <clip> [<clip> ...] -> out/<clip>/<model>/{raw,gf,gfp}/NNN.png + times.json
raw = the model alone; gf = + our export refinement (presenter_ml.MlMatter from origin/master: logit firming, temporal
hold, fast guided filter), no scan; gfp = the same with the background scan (plate) fused, when the clip has one."""
import sys, os, json, time
import numpy as np, cv2
sys.path.insert(0, "/workspace/work/wt-bakeoff/khordegir-studio"); sys.path.insert(0, os.path.dirname(__file__))
from khordegir import presenter_ml as pm
import models
B = "/workspace/work/perf/bakeoff"
CLIPS = {"gs-wave": f"{B}/data/gs-wave", "gs-talk": f"{B}/data/gs-talk", "gs-move": f"{B}/data/gs-move",
         "hand-gap-wall": "/workspace/work/perf/cutout-harness/syn/hand-gap-wall", "hand-grey-room": "/workspace/work/perf/cutout-harness/syn/hand-grey-room",
         "real-8135343": "/workspace/work/perf/cutout-harness/real/8135343",
         "hand-gap-wall-stale": "/workspace/work/perf/cutout-harness/syn/hand-gap-wall"}   # the same clip with a stale scan
PLATE = {"hand-gap-wall-stale": "plate-stale.jpg"}
rd = lambda p: cv2.cvtColor(cv2.imread(p), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
def run(model, clip):
    d = CLIPS[clip]; names = sorted(f for f in os.listdir(d) if f.endswith(".jpg") and f[0].isdigit())
    pf = PLATE.get(clip, "plate.jpg")
    plate = rd(f"{d}/{pf}") if os.path.exists(f"{d}/{pf}") else None
    if model.startswith("bmv2") and plate is None: return
    if plate is not None and plate.shape[:2] != (720, 1280): plate = cv2.resize(plate, (1280, 720), interpolation=cv2.INTER_AREA)
    out = f"{B}/out/{clip}/{model}"
    for k in ("raw", "gf") + (("gfp",) if plate is not None else ()): os.makedirs(f"{out}/{k}", exist_ok=True)
    m = models.make(model, plate); soft = m.kind == "mat"
    gf = pm.MlMatter(None); gfp = pm.MlMatter(plate) if plate is not None else None
    tm, tg = [], []
    for i, n in enumerate(names):
        f = rd(f"{d}/{n}")
        if f.shape[:2] != (720, 1280): f = cv2.resize(f, (1280, 720), interpolation=cv2.INTER_AREA)
        t = time.perf_counter(); a = m(f); tm.append(time.perf_counter() - t)
        t = time.perf_counter(); g = gf.alpha(f, a, soft_model=soft); tg.append(time.perf_counter() - t)
        cv2.imwrite(f"{out}/raw/{n[:-4]}.png", (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
        cv2.imwrite(f"{out}/gf/{n[:-4]}.png", (np.clip(g, 0, 1) * 255 + 0.5).astype(np.uint8))
        if gfp is not None:
            cv2.imwrite(f"{out}/gfp/{n[:-4]}.png", (np.clip(gfp.alpha(f, a, soft_model=soft), 0, 1) * 255 + 0.5).astype(np.uint8))
    json.dump({"model_ms": float(np.median(tm[1:]) * 1000), "gf_ms": float(np.median(tg[1:]) * 1000), "n": len(names)}, open(f"{out}/times.json", "w"))
    print(model, clip, round(np.median(tm[1:]) * 1000, 1), "ms", flush=True)
if __name__ == "__main__":
    for c in sys.argv[2:]: run(sys.argv[1], c)
