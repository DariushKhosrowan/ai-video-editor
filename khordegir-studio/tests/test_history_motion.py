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


# ------------------------------------------------------------------------------------------- routes (arc length)
from khordegir.history import routes as R  # noqa: E402


def _route_slide(follow=True):
    s = _layers_slide()
    for f in s["features"]:
        if f["id"] == "route.xerxes":
            f["segments"] = [{"from": 2, "to": 4, "certainty": "disputed"}]
            f["waypoints"] = ["site.sardis", "site.athens", "battle.marathon"]
    s["events"] = [
        {"id": "ev.reveal", "action": "reveal", "at_s": 0, "duration_s": 0.6},
        {"id": "ev.routes", "action": "reveal_route", "targets": ["route.xerxes", "road.royal"], "stagger_s": 0.7,
         "at_s": 0.5, "duration_s": 2.5, "ease": "soft_in_out", "route_style": {"trail_px": 80, "ghost": True}},
    ]
    if follow:
        s["events"].append({"id": "ev.follow", "action": "follow_route", "target": "route.xerxes", "at_s": 0.5,
                            "duration_s": 2.5, "zoom": 2.5, "offset": [0.05, -0.02], "blend_s": 0.6})
    s["camera"] = {"start": {"x": 0.5, "y": 0.5, "zoom": 1},
                   "keyframes": [{"id": "kf.back", "to": {"fit": ["route.xerxes", "road.royal"], "padding": 80},
                                  "on": "ev.routes", "on_edge": "end", "delay_s": 0.1, "duration_s": 1.0}]}
    return s


def test_arc_length_point_at_and_gaps():
    r = R.measure([[[0, 0], [3, 4], [3, 10]], [[100, 100], [100, 110]]])
    assert r["seg"] == [5.0, 6.0, 0.0, 10.0] and r["gap"] == [False, False, True, False] and r["total"] == 21.0
    assert r["cum"] == [0.0, 5.0, 11.0, 11.0, 21.0]
    assert R.point_at(r, 0) == [0.0, 0.0, 0.6, 0.8] and R.point_at(r, 2.5) == [1.5, 2.0, 0.6, 0.8]
    assert R.point_at(r, 11.0) == [3.0, 10.0, 0.0, 1.0]       # end of part 1, never inside the gap
    assert R.point_at(r, 16.0) == [100.0, 105.0, 0.0, 1.0]
    assert R.point_at(r, 99) == [100.0, 110.0, 0.0, 1.0] and R.point_at(r, -1)[:2] == [0.0, 0.0]
    cert = R.segment_certainty({"certainty": "high", "segments": [{"from": 1, "to": 2, "certainty": "low"}]}, 4)
    assert cert == ["high", "low", "high", "high"]
    rs = R.runs(r, cert)
    assert [(x["a"], x["b"], x["certainty"], x["uncertain"]) for x in rs] == [(0, 1, "high", False), (1, 2, "low", True),
                                                                              (3, 4, "high", False)]
    assert R.partial(r, rs[0], 0) == [] and R.partial(r, rs[0], 2.5) == [[0.0, 0.0], [1.5, 2.0]]
    assert R.partial(r, rs[1], 8) == [[3.0, 4.0], [3.0, 7.0]] and R.partial(r, rs[2], 21) == [[100.0, 100.0], [100.0, 110.0]]
    assert R.nearest(r, 10, 7) == (11.0 - 3.0, 7.0) and R.nearest(r, 90, 104)[0] == 15.0
    ch = R.chevrons(R.measure([[[0, 0], [400, 0]]]), 110)
    assert [c[0] for c in ch] == [55.0, 165.0, 275.0, 385.0] and all(c[3:] == [1.0, 0.0] for c in ch)


def test_progress_pass_time_and_stagger():
    s = _route_slide()
    w = R.windows(s["events"], ["route.xerxes", "road.royal"])
    assert w["route.xerxes"]["t0"] == 0.5 and w["road.royal"]["t0"] == 0.5 + 0.7
    assert w["road.royal"]["style"]["trail_px"] == 80 and w["road.royal"]["style"]["ghost"] is True and w["road.royal"]["style"]["head"]
    win = w["route.xerxes"]
    assert R.progress(win, 0.4) == 0 and R.progress(win, 3.0) == 1 and R.progress(win, 99) == 1
    for frac in (0.1, 0.37, 0.5, 0.93):
        t = R.pass_time(win, frac)
        assert R.progress(win, t) >= frac and R.progress(win, t - 1e-6) < frac + 1e-6


def test_route_plan_waypoints_label_and_runs():
    s = _route_slide()
    p = MP.plan(s, 1920, 1080)
    rt = {r["id"]: r for r in p["routes"]}
    assert set(rt) == {"route.xerxes", "road.royal"}
    x = rt["route.xerxes"]
    assert [r["certainty"] for r in x["runs"]] == ["medium", "disputed", "medium"] and x["runs"][1]["uncertain"]
    wp = {w["id"]: w for w in x["waypoints"]}
    assert wp["site.sardis"]["s"] == 0.0 and wp["site.sardis"]["d"] < 1e-9           # first vertex
    assert abs(wp["site.athens"]["s"] - x["geo"]["total"]) < 1e-9                         # last vertex
    assert 0 < wp["battle.marathon"]["d"] < R.WAYPOINT_MAX_PX * 3                        # near, not on, the route
    assert wp["site.sardis"]["t"] == 0.5 and x["label"] and x["win"]["t0"] < x["label"]["t"] < x["end"]
    # stage-independent totals: the sum of the drawn segments
    g = x["geo"]
    assert g["total"] == sum(g["seg"]) or abs(g["total"] - sum(g["seg"])) < 1e-9


def test_follow_route_camera_tracks_the_head():
    s = _route_slide()
    s["events"][-1].update({"smooth": 0, "offset": [0, 0], "blend_s": 0})
    p = MP.plan(s, 1920, 1080)
    f, vp = _vp(s)
    seg = [x for x in p["track"]["segs"] if x["kind"] == "follow"][0]
    x = {r["id"]: r for r in p["routes"]}["route.xerxes"]
    for t in (0.6, 1.0, 1.9, 2.95):
        cam = CH.camera_at_track(t, p["track"], vp)
        head = R.point_at(x["geo"], R.progress(x["win"], t) * x["geo"]["total"])
        want = M.clamp_camera({"x": head[0] / vp["mw"], "y": head[1] / vp["mh"], "zoom": 2.5}, vp)
        assert cam == want
    # the keyframe after it starts where the follow ended, and holds after
    kf = [x for x in p["track"]["segs"] if x["kind"] == "move"][0]
    assert kf["from"] == seg["end_view"] and kf["t0"] == 0.5 + 0.7 + 2.5 + 0.1


def test_follow_blend_is_continuous_and_offset_places_the_head():
    s = _route_slide()
    p = MP.plan(s, 1920, 1080)
    f, vp = _vp(s)
    seg = [x for x in p["track"]["segs"] if x["kind"] == "follow"][0]
    c0 = CH.camera_at_track(0.5, p["track"], vp)
    assert all(abs(c0[k] - seg["from"][k]) < 1e-12 for k in ("x", "y", "zoom"))
    a = CH.camera_at_track(0.5 + 0.6 - 1e-7, p["track"], vp)
    b = CH.camera_at_track(0.5 + 0.6, p["track"], vp)
    assert all(abs(a[k] - b[k]) < 1e-5 for k in ("x", "y", "zoom"))
    t = 1.3  # head in Thrace, far enough from the frame edge that the camera is not clamped
    cam = CH.camera_at_track(t, p["track"], vp)
    hx, hy = R.follow_point(seg, R.progress(seg["win"], t))
    s0 = vp["base"] * cam["zoom"]
    free = {"x": hx / vp["mw"] - 0.05 * 1920 / (s0 * vp["mw"]), "y": hy / vp["mh"] + 0.02 * 1080 / (s0 * vp["mh"]), "zoom": cam["zoom"]}
    assert M.clamp_camera(free, vp) == free
    sx, sy = M.to_viewport(hx / vp["mw"], hy / vp["mh"], cam, vp)
    assert abs(sx - (960 + 0.05 * 1920)) < 1e-6 and abs(sy - (540 - 0.02 * 1080)) < 1e-6


@needs_node
@pytest.mark.parametrize("size", [(1920, 1080), (1080, 1920)])
def test_route_plan_and_follow_parity(size):
    W, H = size
    s = _route_slide()
    times = [0, 0.5, 0.7, 1.05, 1.1, 1.6, 2.2, 2.99, 3.0, 3.6, 3.75, 4.0, 4.3, 4.81, 9]
    js = _harness(f"const s={json.dumps(s)};const p=Cc.plan(s,{W},{H});const RT=Cc.routes;"
                  f"const T={json.dumps(times)};"
                  "const cams=T.map(t=>Cc.choreo.cameraAt(t,p.track,p._vp));"
                  "const heads=T.map(t=>p.routes.map(r=>RT.pointAt(r.geo,RT.progress(r.win,t)*r.geo.total)));"
                  "const parts=p.routes.map(r=>r.runs.map(run=>RT.partial(r.geo,run,r.geo.total*0.61)));"
                  "delete p._frame;delete p._vp;delete p._requests;console.log(JSON.stringify({p,cams,heads,parts}));")
    out = _node(js)
    py = json.loads(json.dumps(MP.plan(s, W, H)))
    # the plan: geometry, runs, chevrons, waypoint arc lengths, samples, labels — bit-identical; pass times use the
    # ease (sine = libm cos) → compared within 1e-9
    def strip(p):
        q = copy.deepcopy(p)
        for r in q["routes"]:
            for w in r["waypoints"]:
                w.pop("t")
            if r["label"]:
                r["label"].pop("t")
        return q
    assert strip(out["p"]) == strip(py)
    for jr, pr in zip(out["p"]["routes"], py["routes"]):
        for a, b in zip(jr["waypoints"], pr["waypoints"]):
            assert abs(a["t"] - b["t"]) <= 1e-9
    f, vp = _vp(s, W, H)
    plan = MP.plan(s, W, H)
    for t, jc, jh in zip(times, out["cams"], out["heads"]):
        pc = CH.camera_at_track(t, plan["track"], vp)
        assert max(abs(jc[k] - pc[k]) for k in ("x", "y", "zoom")) <= 1e-9, t
        for r, h in zip(plan["routes"], jh):
            ph = R.point_at(r["geo"], R.progress(r["win"], t) * r["geo"]["total"])
            assert max(abs(a - b) for a, b in zip(h, ph)) <= 1e-9
    assert out["parts"] == [[R.partial(r["geo"], run, r["geo"]["total"] * 0.61) for run in r["runs"]] for r in plan["routes"]]


# ------------------------------------------------------------------------------------------- legend (route styles)
def test_legend_keys_uncertain_route_stretches_only_when_animated():
    from khordegir.history import cartography as K
    s = _route_slide()
    p = MP.plan(s, 1920, 1080)
    keys = [r["key"] for r in p["legend"]["rows"]]
    assert "route_uncertain" in keys and "military_route" in keys       # certain style + uncertain-stretch style
    assert keys.index("route_uncertain") > keys.index("military_route")
    assert K.LEGEND_TEXT["route_uncertain"] == "Uncertain stretch of route"
    still = _route_slide(follow=False)
    still["events"] = [e for e in still["events"] if e["action"] != "reveal_route"]
    assert "route_uncertain" not in [r["key"] for r in MP.plan(still, 1920, 1080)["legend"]["rows"]]  # static: no band
    hidden = _route_slide()
    hidden["layers"] = [x for x in hidden["layers"] if x not in ("routes", "roads")]
    assert "route_uncertain" not in [r["key"] for r in MP.plan(hidden, 1920, 1080)["legend"]["rows"]]
    assert set(K.ROUTE_KINDS_ANIMATED) == set(R.ROUTE_KINDS)
    # the legacy map example (no route events) keeps its Phase 2.1 legend
    assert "route_uncertain" not in [r["key"] for r in MP.plan(_layers_slide(), 1920, 1080)["legend"]["rows"]]


# ------------------------------------------------------------------------------------------- validation (HSD 1.4)
def _scene_issues(scene, contract=None):
    from khordegir.history import validate as V
    ctx = V.SceneContext(sources={"src.herodotus", "src.briant", "src.editorial.coords"}, contract=contract)
    return [i for i in V.validate_scene(V.scene_of(scene), ctx, strict_keys=False)
            if "asset_registry" not in i[2] and "registry" not in i[2]]


def test_route_validation_accepts_the_route_slide():
    s = _route_slide()
    for f in s["features"]:
        if f["id"] == "route.xerxes":
            f["segments"][0]["note"] = "stretch debated"
    assert [i for i in _scene_issues(s) if i[0] != "INFO"] == []


def test_route_validation_errors():
    s = _route_slide()
    s["events"] += [
        {"id": "ev.bad", "action": "reveal_route", "target": "site.athens", "at_s": 1, "duration_s": 1, "zoom": 3,
         "route_style": {"head": 1, "x": True, "trail_px": 9999}},
        {"id": "ev.bad2", "action": "follow_route", "targets": ["route.xerxes"], "at_s": 1, "duration_s": 1,
         "offset": [0.9, 0], "smooth": 0.5, "zoom": 50},
        {"id": "ev.twice", "action": "reveal_route", "targets": ["road.royal", "road.royal", "nope"], "at_s": 1, "duration_s": 1},
        {"id": "ev.lone", "action": "place", "target": "site.athens", "at_s": 1, "duration_s": 1, "stagger_s": 1},
    ]
    x = [f for f in s["features"] if f["id"] == "route.xerxes"][0]
    x["segments"] = [{"from": 2, "to": 4, "certainty": "disputed", "note": "n"}, {"from": 3, "to": 5, "certainty": "low", "note": "n"},
                     {"from": 4, "to": 9, "certainty": "maybe", "foo": 1}, {"from": 1, "to": 2, "certainty": "high", "source_refs": ["src.nope"]}]
    x["waypoints"] = ["site.athens", "nope", "site.susa", "site.athens"]
    s["features"][0]["segments"] = [{"from": 0, "to": 1, "certainty": "low"}]
    msgs = [f"{lv} {p} {m}" for lv, p, m in _scene_issues(s)]
    want = [
        "ERROR events[3].target 'site.athens' is a city point; reveal_route animates",
        "ERROR events[3].route_style.head head must be true or false",
        "ERROR events[3].route_style.x unknown route_style key",
        "ERROR events[3].route_style.trail_px trail_px must be map px",
        "ERROR events[3].zoom 'zoom' belongs on a follow_route event",
        "ERROR events[4].targets follow_route follows one route: use target",
        "ERROR events[4].offset offset must be",
        "ERROR events[4].smooth smooth must be",
        "ERROR events[4].zoom zoom must be in [1, 8]",
        "ERROR events[5].targets targets lists a route twice",
        "ERROR events[5].targets[1] route 'road.royal' is already revealed",
        "ERROR events[5].targets[2] 'nope' is not a declared feature",
        "ERROR events[6].stagger_s 'stagger_s' is only used by reveal_route / follow_route events",
        "ERROR features[0].segments 'segments' belong to a road / trade_route / military_route line",
        "ERROR features[14].segments[1] overlaps segments[0]",
        "ERROR features[14].segments[2].foo unknown segment key",
        "ERROR features[14].segments[2] to = 9 is past the last vertex (5)",
        "ERROR features[14].segments[2].certainty invalid certainty 'maybe'",
        "ERROR features[14].segments[3].source_refs 'src.nope' is not a declared source id",
        "ERROR features[14].waypoints waypoints lists a site twice",
        "ERROR features[14].waypoints[1] 'nope' is not a place or point feature",
        "WARN features[14].waypoints[2] 'site.susa' is",
    ]
    for w in want:
        assert any(m.startswith(w) for m in msgs), (w, msgs)


def test_route_fields_need_contract_1_4():
    from khordegir.history import contract as C
    # 2.2 introduced hsd/1.4 + engine 1.5; later phases bump further (Phase 3.1 merge: hsd/1.5.0, engine 1.6.0)
    assert C.parse_version(C.CONTRACT_VERSION) >= (1, 4, 0) and C.parse_version(C.ENGINE_VERSION) >= (1, 5, 0)
    for k in ("targets", "stagger_s", "route_style", "zoom", "offset", "smooth", "blend_s"):
        assert C.FIELD_SINCE[("events", k)] == (1, 4) and k in C.SCENE_COLLECTIONS["events"]["optional"]
    for k in ("segments", "waypoints"):
        assert C.FIELD_SINCE[("features", k)] == (1, 4)
    assert {"reveal_route", "follow_route"} <= set(C.VISUAL_ACTIONS)
    msgs = [f"{lv} {p} {m}" for lv, p, m in _scene_issues(_route_slide(), contract=(1, 3, 0))]
    assert any("events[1].action 'reveal_route' needs contract hsd/1.4.0" in m for m in msgs)
    assert any(m.startswith("ERROR features[14].segments") and "1.4" in m for m in msgs)
    assert any(m.startswith("ERROR events[1].targets") and "1.4" in m for m in msgs)


def test_lint_gate_checks_route_timing_and_follow_with_a_single_move(tmp_path):
    from khordegir.lint import lint_video
    doc = yaml.safe_load((LAYERS / "video.yaml").read_text(encoding="utf-8"))
    doc["history"]["contract"] = "hsd/1.4.0"
    s = doc["slides"][0]
    s["duration"] = 3.0
    s["events"] = [{"id": "ev.march", "action": "reveal_route", "target": "route.xerxes", "at_s": 0.5, "duration_s": 4},
                   {"id": "ev.follow", "action": "follow_route", "target": "route.xerxes", "at_s": 0.5, "duration_s": 2}]
    s["camera"] = {"from": {"x": 0.5, "y": 0.5, "zoom": 1}, "to": {"x": 0.4, "y": 0.5, "zoom": 2}, "at_s": 1, "duration_s": 1}
    (tmp_path / "p").mkdir()
    (tmp_path / "p" / "video.yaml").write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
    msgs = [m for _, lvl, m in lint_video(tmp_path / "p") if lvl == "ERROR"]
    assert any("route 'route.xerxes' is still drawing at 4.5 s, past the end of the slide (3 s)" in m for m in msgs), msgs
    assert any("must not overlap" in m for m in msgs), msgs   # the single move overlaps the follow segment


def test_yaml_bare_on_key_gets_a_quoting_hint():
    cam = yaml.safe_load("start: {x: 0.5}\nkeyframes:\n  - {id: k, to: {x: 0.4}, on: ev.reveal, duration_s: 1}\n")
    s = _choreo_slide()
    f, vp = _vp(s)
    msgs = [m for _, m in CH.choreography_issues(cam, s, 6, f, vp)]
    assert any("key 'on' was read as true" in m for m in msgs), msgs


# ------------------------------------------------------------------------------------------- example + real stage
ROUTE_EX = ROOT / "examples" / "history-route-campaign"


def _route_example_slide():
    return yaml.safe_load((ROUTE_EX / "video.yaml").read_text(encoding="utf-8"))["slides"][0]


def test_route_example_lints_clean_and_is_sourced(tmp_path):
    from khordegir.lint import lint_video
    from khordegir.history import project_report
    shutil.copytree(ROUTE_EX, tmp_path / "ex", ignore=shutil.ignore_patterns("script.md", "out"))
    assert [i for i in lint_video(tmp_path / "ex") if i[1] != "INFO"] == []
    rep = project_report(tmp_path / "ex")
    cov = rep["source_coverage"]["summary"]
    assert cov["invalid"] == 0 and cov["unsupported"] == 0 and cov["covered"] is True
    doc = yaml.safe_load((ROUTE_EX / "video.yaml").read_text(encoding="utf-8"))
    assert doc["history"]["contract"] == "hsd/1.4.0"
    srcs = {x["id"]: x for x in doc["history"]["sources"]}
    assert all(x.get("supports") for x in srcs.values() if x["type"] != "editorial_note")
    assert all(x["url"].startswith("https://") for x in srcs.values() if x["type"] != "editorial_note")
    s = _route_example_slide()
    route = s["features"][0]
    uncertain = [g for g in route["segments"] if g["certainty"] in ("low", "disputed", "unknown")]
    assert len(uncertain) == 3 and all(g.get("note") for g in uncertain)
    p = MP.plan(s, 1920, 1080)
    r = p["routes"][0]
    assert [x["uncertain"] for x in r["runs"]] == [False, True, False, True, False, True]
    assert all(w["d"] <= R.WAYPOINT_MAX_PX for w in r["waypoints"])           # every stop lies on the line
    assert [w["id"] for w in sorted(r["waypoints"], key=lambda w: w["t"])][0] == "site.pella"
    assert all(x["placed"] for x in p["labels"])
    assert "route_uncertain" in [x["key"] for x in p["legend"]["rows"]]


def test_real_stage_draws_routes_and_camera_like_python():
    pw = pytest.importorskip("playwright.sync_api")
    import re as _re
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    proj = load_project(ROUTE_EX, auto_lipsync=False, fps=30)
    slide = _prepare_stage_slide(proj["slides"][0], "16:9", fps=30)
    times = [0.0, 1.0, 1.6, 4.0, 9.3, 15.5, 19.6, 20.4, 23.9]
    try:
        with pw.sync_playwright() as p:
            from khordegir.browser import launch_chromium
            b = launch_chromium(p)
            page = b.new_page(viewport={"width": 1920, "height": 1080})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.route(_re.compile(r"^https?://"), lambda r: r.abort())
            page.goto((STAGE / "stage.html").as_uri() + "?format=16:9", wait_until="load")
            page.evaluate("async ([s, th]) => await Stage.load(s, {theme: th, format: '16:9', fps: 30})", [slide, proj["theme"]])
            got = []
            for t in times:
                page.evaluate("t => Stage.seek(t)", t)
                got.append(page.evaluate("""() => ({cam: Stage._historyCam, routes: Stage._historyRoutes,
                  runs: Array.from(document.querySelectorAll('[data-route] g[data-part^=run]')).map(g => [
                    Array.from(g.querySelectorAll('line')).filter(l => l.getAttribute('visibility') === 'visible').length,
                    g.querySelectorAll('line').length]),
                  bands: document.querySelectorAll('[data-route] g[data-part=band]').length,
                  chev: Array.from(document.querySelectorAll('[data-route-marks] > g:not([data-part])')).filter(g => +g.getAttribute('stroke-opacity') > 0).length,
                  layers: Array.from(document.querySelectorAll('#stage svg[data-svg=routes] g[data-layer]')).map(g => g.getAttribute('data-layer')),
                  head: (document.querySelector('[data-part=head]') || {getAttribute: () => null}).getAttribute('opacity'),
                  persepolis: getComputedStyle(document.querySelector('[data-label="site.persepolis"]')).opacity,
                  pella: getComputedStyle(document.querySelector('[data-label="site.pella"]')).opacity,
                  err: document.body.innerText.includes('history_map:')})"""))
            b.close()
    except Exception as exc:
        if "Executable doesn't exist" in str(exc) or "playwright install" in str(exc):
            pytest.skip("Playwright Chromium not installed")
        raise
    s = _route_example_slide()
    plan = MP.plan(s, 1920, 1080)
    f, vp = _vp(s)
    r = plan["routes"][0]
    wp = {w["id"]: w["t"] for w in r["waypoints"]}
    for t, g in zip(times, got):
        assert not g["err"]
        pc = CH.camera_at_track(t, plan["track"], vp)
        assert max(abs(g["cam"][k] - pc[k]) for k in ("x", "y", "zoom")) <= 1e-9, t
        js = g["routes"][0]
        assert abs(js["p"] - (R.progress(r["win"], t) if t >= r["win"]["t0"] else 0)) <= 1e-12
        if t >= r["win"]["t0"]:
            q = R.point_at(r["geo"], js["a"])
            hx, hy = M.to_viewport(q[0] / vp["mw"], q[1] / vp["mh"], pc, vp)
            assert abs(js["head"][0] - hx) < 1e-6 and abs(js["head"][1] - hy) < 1e-6
        assert g["bands"] == 3 and len(g["runs"]) == 6
        assert [n for _, n in g["runs"]] == [x["b"] - x["a"] for x in r["runs"]]        # one <line> per segment
        assert g["layers"] == ["routes", "symbols", "labels", "legend"]                 # the dynamic layers' own <svg>
        if t < r["win"]["t0"]:
            assert all(v == 0 for v, _ in g["runs"]) and g["chev"] == 0 and g["head"] == "0"
        if t >= r["end"] + 1:
            assert all(v == n for v, n in g["runs"]) and g["chev"] == len(r["chevrons"]) and g["head"] == "0.0000"
        # waypoints appear as the head passes them (0.5 s fade from the pass time)
        if t < wp["site.persepolis"]:
            assert float(g["persepolis"]) == 0.0
        if t >= wp["site.persepolis"] + 1:
            assert float(g["persepolis"]) == 1.0
        if t >= wp["site.pella"] + 1:
            assert float(g["pella"]) == 1.0
    assert [e for e in errors if "net::ERR" not in e and "Failed to load resource" not in e] == []
