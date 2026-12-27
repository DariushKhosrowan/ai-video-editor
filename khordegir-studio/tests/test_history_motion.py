"""Phase 2.2 — map camera choreography (choreo.py) and route animation (routes.py) for history_map map mode.

Python is the reference; stage/history-carto.js (Cc.choreo, Cc.routes) is run in node and compared: views, samples,
arc lengths, label placement and the whole plan bit-identical (only + − × ÷ and sqrt); cameras between keyframes
within 1e-12 (exp / log from each runtime's libm).
"""
from __future__ import annotations

import copy
import json
import math
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from khordegir.history import choreo as CH
from khordegir.history import map_plan as MP
from khordegir.history import stage_math as M
from khordegir.history.projection import MapFrame

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "khordegir" / "stage"
LAYERS = ROOT / "examples" / "history-map-layers"
TOL = 1e-12
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def _layers_slide():
    return yaml.safe_load((LAYERS / "video.yaml").read_text(encoding="utf-8"))["slides"][0]


CHOREO = {
    "start": {"fit": ["route.xerxes", "site.athens"], "padding": 120},
    "keyframes": [
        {"id": "kf.babylon", "to": {"focus": "site.babylon", "zoom": 3}, "at_s": 1.0, "duration_s": 2.0, "ease": "slow_in_out"},
        {"id": "kf.pan", "to": {"x": 0.6}, "on": "ev.reveal", "on_edge": "end", "delay_s": 2.4, "duration_s": 0.8},
        {"id": "kf.out", "to": {"x": 0.5, "y": 0.5, "zoom": 1}, "cue": "the empire", "fallback_s": 4.2, "duration_s": 1.2,
         "ease": "soft_in_out"},
    ],
}


def _choreo_slide():
    s = _layers_slide()
    s["camera"] = copy.deepcopy(CHOREO)
    s["events"] = [{"id": "ev.reveal", "action": "reveal", "at_s": 0, "duration_s": 0.8}]
    return s


def _vp(s, W=1920, H=1080):
    f = MapFrame(s["map"])
    return f, M.viewport(W, H, f.width, f.height, "cover")


# ------------------------------------------------------------------------------------------- camera choreography
def test_views_focus_fit_and_explicit():
    s = _choreo_slide()
    f, vp = _vp(s)
    pos = CH.item_positions({"places": [], "features": s["features"]}, f)
    prev = M.clamp_camera({"x": 0.5, "y": 0.5, "zoom": 2.0}, vp)
    foc = CH.resolve_view({"focus": "site.babylon", "zoom": 3}, prev, pos, vp)
    u, v = f.to_unit(44.42, 32.54)
    assert foc == M.clamp_camera({"x": u, "y": v, "zoom": 3}, vp) and foc["x"] == u
    keep = CH.resolve_view({"x": 0.4}, prev, pos, vp)
    assert keep["zoom"] == 2.0 and keep["x"] == 0.4 and keep["y"] == prev["y"]
    # fit: the union box ends up inside the padded frame and touches it on one axis
    fit = CH.resolve_view({"fit": ["route.xerxes", "site.athens"], "padding": 120}, prev, pos, vp)
    pts = pos["route.xerxes"] + pos["site.athens"]
    xy = [M.to_viewport(a, b, fit, vp) for a, b in pts]
    xs, ys = [p[0] for p in xy], [p[1] for p in xy]
    assert min(xs) >= 120 - 1e-6 and max(xs) <= 1920 - 120 + 1e-6 and min(ys) >= 120 - 1e-6 and max(ys) <= 1080 - 120 + 1e-6
    assert abs(min(ys) - 120) < 1e-6 or abs(min(xs) - 120) < 1e-6
    # fit beyond the zoom limit is clamped; unknown ids keep the previous view
    tiny = CH.resolve_view({"fit": ["site.babylon"]}, prev, pos, vp)
    assert tiny["zoom"] == 2.0  # a single point has no extent → previous zoom
    assert CH.resolve_view({"focus": "nope"}, prev, pos, vp) == prev


def test_keyframe_timing_by_seconds_cue_and_event():
    s = _choreo_slide()
    w = CH.event_windows(s["events"])
    assert w == {"ev.reveal": (0.0, 0.8)}
    k = s["camera"]["keyframes"]
    assert [CH.keyframe_start(x, w) for x in k] == [1.0, 0.8 + 2.4, 4.2]
    assert CH.event_window({"at_s": 1, "duration_s": 2, "targets": ["a", "b", "c"], "stagger_s": 0.5}) == (1.0, 4.0)
    assert CH.event_start({"cue": "x", "fallback_s": 2.5, "duration_s": 1}) == 2.5


def test_camera_track_holds_interpolates_and_matches_the_single_move():
    s = _choreo_slide()
    f, vp = _vp(s)
    scene = {"places": [], "features": s["features"], "events": s["events"]}
    tr = CH.build_track(s["camera"], scene, f, vp)
    assert [x["id"] for x in tr["segs"]] == ["kf.babylon", "kf.pan", "kf.out"]
    a = tr["segs"][0]
    assert CH.camera_at_track(0.5, tr, vp) == tr["start"]                       # hold before the first move
    assert CH.camera_at_track(3.05, tr, vp) == a["to"]                          # hold between moves
    assert CH.camera_at_track(99, tr, vp) == tr["segs"][-1]["to"]               # hold after the last
    assert tr["segs"][1]["from"] == a["to"] and tr["segs"][1]["to"]["zoom"] == 3  # starts where the last ended
    move = {"from": a["from"], "to": a["to"], "at_s": a["t0"], "duration_s": a["t1"] - a["t0"], "ease": a["ease"]}
    for t in (1.0, 1.3, 2.0, 2.71, 2.999):
        assert CH.camera_at_track(t, tr, vp) == M.camera_at(t, move, vp)           # same math as Phase 1.3
    # continuous at every boundary
    for seg in tr["segs"]:
        for edge, view in ((seg["t0"], seg["from"]), (seg["t1"], seg["to"])):
            c = CH.camera_at_track(edge - 1e-9, tr, vp) if edge == seg["t1"] else CH.camera_at_track(edge, tr, vp)
            assert all(abs(c[k] - view[k]) < 1e-6 for k in ("x", "y", "zoom")), (seg["id"], edge)


def test_samples_cover_keyframes_and_midpoints_and_flag_rest():
    s = _choreo_slide()
    f, vp = _vp(s)
    tr = CH.build_track(s["camera"], {"features": s["features"], "events": s["events"]}, f, vp)
    smp = CH.track_samples(tr, vp)
    assert len(smp) == 1 + 4 * 3
    assert [r for _, r in smp] == [True] + [False, False, False, True] * 3
    a = tr["segs"][0]
    mid = smp[2][0]
    assert mid["zoom"] == math.sqrt(a["from"]["zoom"] * a["to"]["zoom"])


def test_plan_places_labels_collision_free_along_the_whole_path():
    s = _choreo_slide()
    p = MP.plan(s, 1920, 1080)
    assert p["track"] and len(p["cameras"]) == len(p["rest"]) == 13
    reqs = {q["id"]: q for q in __import__("khordegir.history.cartography", fromlist=["x"]).label_requests(
        {"places": [], "features": s["features"]}, MapFrame(s["map"]), [x["id"] for x in p["stack"] if x["visible"]])}
    f, vp = _vp(s)
    placed = [x for x in p["labels"] if x["placed"]]
    assert placed
    for k, (cam, rest) in enumerate(zip(p["cameras"], p["rest"])):
        boxes = []
        for x in placed:
            ax, ay = M.to_viewport(reqs[x["id"]]["u"], reqs[x["id"]]["v"], cam, vp)
            b = (ax + x["dx"], ay + x["dy"], x["w"], x["h"])
            vis = b[0] < 1920 and b[1] < 1080 and b[0] + b[2] > 0 and b[1] + b[3] > 0
            if not vis:
                continue
            if rest:
                assert b[0] >= 24 and b[1] >= 24 and b[0] + b[2] <= 1896 and b[1] + b[3] <= 1056, (x["id"], k)
            boxes.append((x["id"], b))
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i][1], boxes[j][1]
                assert not (a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]), (boxes[i][0], boxes[j][0], k)


def test_legacy_single_move_plan_is_unchanged():
    s = _layers_slide()
    p = MP.plan(s, 1920, 1080)
    assert p["track"] is None and p["rest"] is None and len(p["cameras"]) == 5


def _lint(cam, duration=6, events=None):
    s = _choreo_slide()
    s["camera"] = cam
    if events is not None:
        s["events"] = events
    s["duration"] = duration
    from khordegir.history.validate import _choreography_lint
    return _choreography_lint(s, {})


def test_choreography_lint():
    assert [x for x in _lint(copy.deepcopy(CHOREO)) if x[0] != "INFO"] == []
    bad = copy.deepcopy(CHOREO)
    bad["start"] = {"focus": "site.atlantis"}
    bad["keyframes"][0]["to"] = {"fit": ["site.babylon", "site.nowhere"], "padding": 9999}
    bad["keyframes"][1]["on"] = "ev.missing"
    bad["keyframes"][2]["zoom"] = 3
    bad["keyframes"][2].pop("duration_s")
    msgs = " | ".join(m for lv, m in _lint(bad) if lv == "ERROR")
    for frag in ("unknown target 'site.atlantis'", "unknown target 'site.nowhere'", "padding must be", "'ev.missing' is not an event id",
                 "unknown key 'zoom'", "duration_s must be > 0"):
        assert frag in msgs, frag
    over = copy.deepcopy(CHOREO)
    over["keyframes"][0]["duration_s"] = 3.0           # 1.0–4.0 overlaps kf.pan at 3.2
    over["keyframes"][2]["fallback_s"] = 5.5           # 5.5–6.7 runs past a 6 s slide
    msgs = " | ".join(m for lv, m in _lint(over) if lv == "ERROR")
    assert "must not overlap" in msgs and "runs past the end of the slide" in msgs
    fast = {"start": {"x": 0.5, "y": 0.5, "zoom": 1}, "keyframes": [{"to": {"zoom": 8}, "at_s": 0, "duration_s": 0.5}]}
    warns = " | ".join(m for lv, m in _lint(fast) if lv == "WARN")
    assert "fast zoom" in warns
    assert any(lv == "ERROR" and "zoom must be a number in [1, 8]" in m
               for lv, m in _lint({"keyframes": [{"to": {"zoom": 9}, "at_s": 0, "duration_s": 1}]}))
    assert any("no timing" in m for _, m in _lint({"keyframes": [{"to": {"zoom": 2}, "duration_s": 1}]}))


def test_lint_gate_runs_choreography_on_a_project(tmp_path):
    from khordegir.lint import lint_video
    doc = yaml.safe_load((LAYERS / "video.yaml").read_text(encoding="utf-8"))
    doc["slides"][0]["camera"] = {"keyframes": [{"to": {"focus": "site.nope"}, "at_s": 0, "duration_s": 1}]}
    (tmp_path / "p").mkdir()
    (tmp_path / "p" / "video.yaml").write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
    errs = [m for _, lvl, m in lint_video(tmp_path / "p") if lvl == "ERROR"]
    assert any("unknown target 'site.nope'" in m for m in errs), errs


# ------------------------------------------------------------------------------------------- Python ↔ JS parity
def _node(js: str):
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=90)
    assert out.returncode == 0, out.stderr[-3000:]
    return json.loads(out.stdout)


def _harness(body: str) -> str:
    files = json.dumps([str(STAGE / "history-contract.js"), str(STAGE / "history-geodata.js"),
                        str(STAGE / "history-core.js"), str(STAGE / "history-carto.js")])
    return ("const vm=require('vm'),fs=require('fs');"
            "const sb={console,Math,JSON,Object,Array,Number,String,Error,URL,Promise};sb.window=sb;"
            "sb.Stage={fx:{rngFor:()=>()=>0}};vm.createContext(sb);"
            f"for(const f of {files}) vm.runInContext(fs.readFileSync(f,'utf8'),sb,{{filename:f}});"
            "const H=sb.Stage.history,Cc=H.carto;" + body)


@needs_node
@pytest.mark.parametrize("size", [(1920, 1080), (1080, 1920)])
def test_choreography_plan_parity(size):
    W, H = size
    s = _choreo_slide()
    times = [0, 0.5, 1.0, 1.37, 2.0, 2.99, 3.0, 3.3, 3.7, 4.1, 4.79, 4.8, 6]
    js = _harness(f"const s={json.dumps(s)};const p=Cc.plan(s,{W},{H});"
                  f"const cams={json.dumps(times)}.map(t=>Cc.choreo.cameraAt(t,p.track,p._vp));"
                  "delete p._frame;delete p._vp;delete p._requests;console.log(JSON.stringify({p,cams}));")
    out = _node(js)
    py = MP.plan(s, W, H)
    assert out["p"] == json.loads(json.dumps(py))  # views, samples, labels: bit-identical
    f, vp = _vp(s, W, H)
    for t, jc in zip(times, out["cams"]):
        pc = CH.camera_at_track(t, py["track"], vp)
        assert max(abs(jc[k] - pc[k]) for k in ("x", "y", "zoom")) <= TOL, t
