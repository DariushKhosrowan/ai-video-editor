"""summarize.py -> out/summary.md + out/summary.json: per model, the mean over the three green-screen clips (true alpha)
for raw / gf (our refinement, no scan) / gfp (with the scan), the MODNet-truth hand-gap clip and the real clip's
agreement with the RVM+MODNet consensus, plus CPU timing. Error index = edge + gap/2 + 5 x halo (lower is better)."""
import json, os
B = "/workspace/work/perf/bakeoff/out"
R = json.load(open(f"{B}/metrics.json")); T = json.load(open(f"{B}/timing.json")) if os.path.exists(f"{B}/timing.json") else {}
GS = ["gs-wave", "gs-talk", "gs-move"]
models = sorted({m for c in GS for m in R.get(c, {})})
def mean(vals): vals = [v for v in vals if v is not None]; return sum(vals) / len(vals) if vals else None
out = {}
for m in models:
    o = {}
    for v in ("raw", "gf", "gfp"):
        rows = [R[c][m][v] for c in GS if m in R.get(c, {}) and v in R[c][m]]
        if len(rows) < len(GS) and not m.endswith("lag1"): continue
        if not rows: continue
        s = {k: mean([r[k] for r in rows]) for k in ("iou", "edge", "gap", "halo", "lost", "flicker", "min_iou")}
        s["index"] = s["edge"] + 0.5 * s["gap"] + 5 * s["halo"]
        s["move_halo"] = R["gs-move"][m][v]["halo"] if m in R.get("gs-move", {}) and v in R["gs-move"][m] else None
        s["move_iou"] = R["gs-move"][m][v]["iou"] if m in R.get("gs-move", {}) and v in R["gs-move"][m] else None
        hg = R.get("hand-gap-wall", {}).get(m, {}).get(v); s["hgw_gap"] = hg["gap"] if hg else None; s["hgw_iou"] = hg["iou"] if hg else None
        rc = R.get("real-8135343", {}).get(m, {}).get(v); s["real_iou"] = rc["iou"] if rc else None
        o[v] = s
    o["cpu"] = T.get(m, {})
    out[m] = o
json.dump(out, open(f"{B}/summary.json", "w"), indent=1)
f = lambda x, d=2: "–" if x is None else f"{x:.{d}f}"
L = ["| model | var | IoU | edge | gap | halo px | flicker | move IoU | move halo | gap (hand-gap-wall†) | real IoU‡ | index |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
for m in sorted(out, key=lambda k: out[k].get("gf", out[k].get("raw", {"index": 99}))["index"]):
    for v in ("raw", "gf", "gfp"):
        s = out[m].get(v)
        if s: L.append(f"| {m} | {v} | {f(s['iou'],4)} | {f(s['edge'])} | {f(s['gap'])} | {f(s['halo'])} | {f(s['flicker'])} | {f(s['move_iou'],4)} | {f(s['move_halo'])} | {f(s['hgw_gap'])} | {f(s['real_iou'],4)} | {f(s['index'])} |")
open(f"{B}/summary.md", "w").write("\n".join(L) + "\n"); print("\n".join(L))
