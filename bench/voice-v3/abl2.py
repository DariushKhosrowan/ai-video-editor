import sys, json, runpy
# usage: abl2.py src out key=json ...   (overrides on the plan dict, after Auto)
code = "/workspace/work/ai-video-editor/khordegir-studio"; sys.path.insert(0, code)
from khordegir import voice_enhance as v
ov = {a.split("=", 1)[0]: json.loads(a.split("=", 1)[1]) for a in sys.argv[3:]}
_plan = v.plan
def plan(*a, **k):
    p = _plan(*a, **k); p.update(ov); return p
v.plan = plan
sys.argv = ["run.py", code, sys.argv[1], sys.argv[2], "podcast"]
runpy.run_path("/workspace/work/podcast-voice-v3/src/run.py", run_name="__main__")
