import json, sys, time, os
code, src, out, preset = sys.argv[1:5]
sys.path.insert(0, code)
import khordegir.voice_enhance as v
import hashlib, shutil
pj = json.load(open("/workspace/work/podcast-voice-v2/src/probe.json")); pj["python"] = "/workspace/work/voice-venv/bin/python"
if "/v1code/" in code: pj = {k: pj[k] for k in pj if k not in ("dereverb", "breath")}
v._ML_CACHE.update(pj)
_real = v.run_ml
def cached(src, dst, *a, **k):
    h = hashlib.sha1(open(src, "rb").read() + repr((a[:5], sorted(k.items()) if k else None)).encode()).hexdigest()[:16]
    c = f"/workspace/work/podcast-voice-v2/cache/{h}"
    if os.path.exists(c + ".wav"):
        shutil.copy(c + ".wav", dst); return json.load(open(c + ".json"))
    r = _real(src, dst, *a, **k); os.makedirs(os.path.dirname(c), exist_ok=True); shutil.copy(dst, c + ".wav"); json.dump(r, open(c + ".json", "w")); return r
v.run_ml = cached
kw = {"preset": preset}
for a in sys.argv[5:]:
    k, val = a.split("=", 1)
    if k == "backend": kw["backend"] = val
    elif k == "lufs": kw["target_lufs"] = float(val)
    elif k == "tp": kw["true_peak"] = float(val)
    else: kw.setdefault("controls", {})[k] = val
rep = v.enhance(src, out, log=lambda m: print(m, flush=True), **kw)
json.dump(rep, open(out + ".report.json", "w"), indent=1)
print("DONE", rep["seconds"], flush=True)
