"""table.py -> out/ranked.md: the ranked table for report.md (from summary.json + timing.json + the static facts below)."""
import json
B = "/workspace/work/perf/bakeoff/out"
S = json.load(open(f"{B}/summary.json")); T = json.load(open(f"{B}/timing.json"))
# name: (label, licence, size, bundle-able, est. RTX 3050 Laptop ms (native ORT-CUDA fp16 unless noted), basis)
F = {
 "bmv2-plate": ("BMV2 MobileNetV2-HD + scan", "MIT", "20.0 MB", "yes", "10–20", "B"),
 "ppmatting-v2-human": ("PP-MattingV2 STDC1 human 512²", "Apache-2.0", "35.9 MB", "yes", "25–40", "C"),
 "rvm-mnv3": ("RVM MobileNetV3 (r 0.4)", "GPL-3.0", "15.0 MB fp32 / 7.5 MB fp16", "no (optional install)", "9–14", "A"),
 "modnet": ("MODNet 896×512", "Apache-2.0", "25.9 MB", "yes", "20–45", "D"),
 "mp-roi-multiclass": ("MP landscape tracker + multiclass on a crop", "Apache-2.0", "0.25 + 16.4 MB", "yes", "5–10 (WebGL)", "E"),
 "mp-multiclass": ("MP selfie multiclass 256²", "Apache-2.0", "16.4 MB", "yes", "4–8 (WebGL)", "E"),
 "mp-roi-square": ("MP landscape tracker + square on a crop", "Apache-2.0", "0.25 + 0.25 MB", "yes", "2–4 (WebGL)", "E"),
 "u2net-human": ("U²-Net human seg 320²", "Apache-2.0", "176 MB", "yes (size!)", "45–60", "F"),
 "mp-square": ("MP selfie square 256²", "Apache-2.0", "0.25 MB", "yes", "1–3 (WebGL)", "E"),
 "mp-landscape": ("MP selfie landscape 256×144 (today)", "Apache-2.0", "0.25 MB", "yes", "1–2 (WebGL)", "E"),
 "pphumanseg-v2-320x192": ("PP-HumanSeg v2-lite general 320×192", "Apache-2.0", "12.2 MB", "yes", "1–2", "G"),
 "pphumanseg-v1": ("PP-HumanSeg v1-lite (OpenCV zoo) 192²", "Apache-2.0", "6.2 MB", "yes", "1–2", "G"),
 "pphumanseg-v2-portrait-256x144": ("PP-HumanSeg v2-lite portrait 256×144", "Apache-2.0", "3.8 MB", "yes", "1–2", "G"),
 "pphumanseg-v2-192": ("PP-HumanSeg v2-lite general 192²", "Apache-2.0", "12.2 MB", "yes", "1–2", "G"),
}
f = lambda x, d=2: "–" if x is None else f"{x:.{d}f}"
rows = [m for m in F if m in S]
rows.sort(key=lambda m: S[m]["gf"]["index"])
L = ["| # | model | licence | size | bundle | IoU (gf) | edge err | wall in gap | halo px | flicker | fast-move IoU | gap, hand-gap clip† | index no scan | index with scan | CPU ms 720p / 1080p | est. RTX 3050L ms |",
     "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for i, m in enumerate(rows, 1):
    lab, lic, size, bun, gpu, basis = F[m]; g = S[m]["gf"]; p = S[m].get("gfp", {}); r = S[m].get("raw", {})
    t = T.get(m, {}); cpu = f"{t.get('720', '–')} / {t.get('1080', '–')}"
    idx_scan = p.get("index") if m != "bmv2-plate" else r.get("index")
    gf_idx = g["index"] if m != "bmv2-plate" else r["index"]
    gg = g if m != "bmv2-plate" else r
    L.append(f"| {i} | {lab} | {lic} | {size} | {bun} | {f(gg['iou'],4)} | {f(gg['edge'])} | {f(gg['gap'])} | {f(gg['halo'])} | {f(gg['flicker'])} | {f(gg['move_iou'],4)} | {f(gg['hgw_gap'])} | {('n/a (needs scan)' if m=='bmv2-plate' else f(gf_idx))} | {f(idx_scan)} | {cpu} | {gpu} ({basis}) |")
open(f"{B}/ranked.md", "w").write("\n".join(L) + "\n"); print("\n".join(L))
