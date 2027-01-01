"""Phase 2.4 close-out: 9:16 framing of map beats (HSD 1.10).

* ``camera_formats`` — a history_map camera per export format (``map_plan.active_camera``); 16:9 keeps ``camera``, so
  the 16:9 plan of a slide is identical with or without a 9:16 camera;
* camera ``min_zoom`` — zoom below the cover scale (``stage_math.viewport_with_floor``; the map becomes a framed
  inset, the template draws a paper mat + neatline and clips map-space layers to the frame); without it the clamp is
  the old one;
* views ``{fit | focus, inset: boxes}`` — fitted / centred inside the frame minus its fixed boxes
  (``map_plan.free_rect``: cartouche, date chip, phase card, legend, sides key);
* Python ↔ JS twins (clamp, floor, free band, inset views, sides key box, format / camera selection) bit-identical;
* the framing lint (``layout.framing_issues``): key sites shown at 16:9 but never in shot at 9:16, unit tokens under
  fixed boxes / out of the frame — it flags the pre-fix sequence and passes the fixed one;
* ``label_formats`` (HSD 1.11) — a label's text / priority per export format (``map_plan.apply_label_formats``):
  beat 2 keeps Granicus and Siwa at 9:16; 16:9 is unchanged; Python ↔ JS identical; lint errors;
* the real stage at 9:16 draws the mat only for min_zoom slides, and Egypt, Sardis, Babylon, Susa and Persepolis are
  inside the frame (not under a box) in the rendered beats.
"""
from __future__ import annotations

import copy
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from khordegir.history import choreo as CH
from khordegir.history import layout as LY
from khordegir.history import map_plan as MP
from khordegir.history import stage_math as M
from khordegir.history.projection import MapFrame

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "khordegir" / "stage"
EXAMPLES = ROOT / "examples"
EX = EXAMPLES / "history-map-sequence"
FPS = 30

needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def _doc():
    return yaml.safe_load((EX / "video.yaml").read_text(encoding="utf-8"))


def _without_formats(s):
    s = copy.deepcopy(s)
    s.pop("camera_formats", None)
    s.pop("label_formats", None)
    return s


# ------------------------------------------------------------------------------------------------ pure functions
def test_clamp_without_floor_is_unchanged_and_floor_allows_an_inset():
    vp = M.viewport(1080, 1920, 1600, 857.45, "cover")
    for cam in ({"x": 0.1, "y": 0.9, "zoom": 0.3}, {"x": 0.5, "y": 0.5, "zoom": 1}, {"x": 0.95, "y": 0.2, "zoom": 3}):
        old = M.clamp_camera(cam, vp)
        assert old["zoom"] >= 1 and old["y"] == 0.5 if old["zoom"] == 1 else True
    vf = M.viewport_with_floor(vp, "contain")
    assert vf["zmin"] == M.contain_zoom(vp) and 0.29 < vf["zmin"] < 0.31
    c = M.clamp_camera({"x": 0.6, "y": 0.8, "zoom": 0.2}, vf)
    assert c == {"zoom": vf["zmin"], "x": 0.6, "y": 0.8}          # floor; centre free on the map
    assert M.clamp_camera({"x": -0.4, "y": 1.7, "zoom": 2}, vf) == {"zoom": 2.0, "x": 0.0, "y": 1.0}
    assert M.viewport_with_floor(vp, 0.5)["zmin"] == 0.5
    for bad in (None, 1, 1.5, 0.01, "cover", True):
        assert "zmin" not in M.viewport_with_floor(vp, bad)
    # landscape: contain floor of a wide frame in 16:9 is close to 1; a frame wider than 16:9 still gets one
    assert "zmin" in M.viewport_with_floor(M.viewport(1920, 1080, 1600, 857.45, "cover"), "contain")


def test_format_of_and_active_camera():
    assert MP.format_of(1920, 1080) == "16:9" and MP.format_of(1080, 1920) == "9:16" and MP.format_of(1080, 1080) == "1:1"
    assert MP.format_of(1000, 700) is None
    s = {"camera": {"start": {"x": 0.5}}, "camera_formats": {"9:16": {"start": {"x": 0.3}}}}
    assert MP.active_camera(s, 1920, 1080) == {"start": {"x": 0.5}}
    assert MP.active_camera(s, 3840, 2160) == {"start": {"x": 0.5}}
    assert MP.active_camera(s, 1080, 1920) == {"start": {"x": 0.3}}
    assert MP.active_camera(s, 1080, 1080) == {"start": {"x": 0.5}}
    assert MP.active_camera({"camera_formats": json.dumps({"9:16": {"start": {}}})}, 540, 960) == {"start": {}}


def test_free_rect_is_the_band_between_top_and_bottom_boxes():
    boxes = [(64, 120, 600, 129), (64, 263, 400, 128), (64, 1371, 376, 309), (64, 1201, 458, 156)]
    assert MP.free_rect(boxes, 1080, 1920) == (0.0, 391, 1080.0, 1201)
    assert MP.free_rect([], 1080, 1920) == (0.0, 0.0, 1080.0, 1920.0)
    # boxes that leave no band: an empty band at the top boxes' bottom (a fit then only centres)
    assert MP.free_rect([(0, 0, 100, 1200), (0, 900, 100, 1000)], 1080, 1920) == (0.0, 1200, 1080.0, 1200)


def test_inset_fit_puts_the_targets_in_the_free_band():
    vp = M.viewport_with_floor(M.viewport(1080, 1920, 1600, 857.45, "cover"), "contain")
    pos = {"a": [(0.25, 0.30)], "b": [(0.92, 0.82)]}
    free = (0.0, 300.0, 1080.0, 1200.0)
    cam = CH.resolve_view({"fit": ["a", "b"], "inset": "boxes", "padding": 60}, M.clamp_camera(M.default_camera(), vp),
                          pos, vp, free)
    pts = [M.to_viewport(u, v, cam, vp) for u, v in (pos["a"][0], pos["b"][0])]
    for x, y in pts:
        assert 60 - 1e-6 <= x <= 1080 - 60 + 1e-6 and 300 + 60 - 1e-6 <= y <= 1200 - 60 + 1e-6, (x, y)
    assert abs((pts[0][0] + pts[1][0]) / 2 - 540) < 1e-6 and abs((pts[0][1] + pts[1][1]) / 2 - 750) < 1e-6
    # without inset the old fit (centred on the viewport, zoom clamped at 1 without a floor) is unchanged
    old = CH.resolve_view({"fit": ["a", "b"], "padding": 60}, {"x": 0.5, "y": 0.5, "zoom": 1.0}, pos,
                          M.viewport(1080, 1920, 1600, 857.45, "cover"))
    assert old["zoom"] == 1.0


def test_16_9_plan_does_not_depend_on_the_9_16_camera():
    for s in _doc()["slides"]:
        assert "camera_formats" in s and set(s["camera_formats"]) == {"9:16"}
        assert MP.plan(s, 1920, 1080) == MP.plan(_without_formats(s), 1920, 1080)
        assert MP.plan(s, 1080, 1920) != MP.plan(_without_formats(s), 1080, 1920)


# ------------------------------------------------------------------------------------------------ label_formats
def _placed(p):
    return {l["id"]: l["placed"] for l in p["labels"]}


def test_label_formats_keep_granicus_and_siwa_at_9_16_and_leave_16_9_alone():
    s = _doc()["slides"][1]
    assert set(s["label_formats"]["9:16"]) == {"battle.granicus", "site.siwa"}
    bare = copy.deepcopy(s)
    bare.pop("label_formats")
    v, v0 = MP.plan(s, 1080, 1920), MP.plan(bare, 1080, 1920)
    assert _placed(v)["battle.granicus"] and _placed(v)["site.siwa"]
    assert not _placed(v0)["battle.granicus"] and not _placed(v0)["site.siwa"]   # the 2.4 drop this fixes
    assert MP.plan(s, 1920, 1080) == MP.plan(bare, 1920, 1080)
    assert MP.plan(s, 1080, 1080) == MP.plan(bare, 1080, 1080)   # no 1:1 entry → authored labels
    # text and rank: the short text is measured (narrower box), the rank follows the new priority
    w = {l["id"]: l["w"] for l in v["labels"]}
    from khordegir.history import labels as L
    assert w["site.siwa"] == L.label_box_size("Siwa", "point")[0]
    reqs = [{"id": "site.siwa", "text": "Siwa (oracle of Amun)", "cls": "point", "rank": 1030},
            {"id": "x", "text": "X", "cls": "point", "rank": 1030}]
    MP.apply_label_formats(reqs, s, 1080, 1920)
    assert reqs[0]["text"] == "Siwa" and reqs[0]["rank"] == 30 and reqs[1] == {"id": "x", "text": "X", "cls": "point", "rank": 1030}


@needs_node
def test_label_formats_twin_bit_identical():
    s = _doc()["slides"][1]
    sizes = ((1080, 1920), (1920, 1080), (1080, 1080))
    py = [MP.plan(s, w, h)["labels"] for w, h in sizes]
    js = _harness(f"const s={json.dumps(s)};const C=H.carto;"
                  f"process.stdout.write(JSON.stringify({json.dumps(sizes)}.map(([w,h])=>C.plan(s,w,h).labels)));")
    assert _node(js) == json.loads(json.dumps(py))


def test_label_formats_lint_errors(tmp_path):
    from khordegir.lint import lint_video

    def run(mut):
        d = tmp_path / ("x" + str(len(list(tmp_path.iterdir())))) / EX.name
        shutil.copytree(EX, d)
        doc = _doc()
        mut(doc)
        (d / "video.yaml").write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
        return [m for no, lvl, m in lint_video(d) if lvl == "ERROR"]

    lf = lambda d: d["slides"][1]["label_formats"]  # noqa: E731
    assert run(lambda d: None) == []
    assert any("label_formats: unknown format '4:5'" in m for m in run(lambda d: lf(d).update({"4:5": {}})))
    assert any("site.nowhere: no feature" in m for m in run(lambda d: lf(d)["9:16"].update({"site.nowhere": {"label": "N"}})))
    assert any(".priority must be one of" in m for m in run(lambda d: lf(d)["9:16"]["site.siwa"].update({"priority": "top"})))
    assert any(".label must be non-empty" in m for m in run(lambda d: lf(d)["9:16"]["site.siwa"].update({"label": " "})))
    assert any("unknown key(s) size" in m for m in run(lambda d: lf(d)["9:16"]["site.siwa"].update({"size": 20})))
    assert any("with label and / or priority" in m for m in run(lambda d: lf(d)["9:16"].update({"site.siwa": {}})))
    assert any("label_formats" in m and "1.11" in m for m in run(lambda d: d["history"].update({"contract": "hsd/1.10.0"})))


# ------------------------------------------------------------------------------------------------ framing lint
def test_framing_lint_flags_the_pre_fix_sequence():
    slides = [_without_formats(s) for s in _doc()["slides"]]
    lost = [LY.framing_issues(s, "9:16", "16:9") for s in slides]
    txt = [" ".join(m for _, m in x) for x in lost]
    assert "cap.memphis" in txt[0] and "cap.pasargadae" in txt[0]                  # beat 1: Egypt … Persis
    assert "site.memphis" in txt[1] and "site.pella" in txt[1]                     # beat 2: the march's west
    assert "'u.mac' is under the sides key" in txt[2]                      # beat 3: Alexander under the key
    assert "site.sardis" in txt[3] and "site.persepolis" in txt[3] and "site.babylon" in txt[3]   # beat 4: the roads
    assert all(not LY.framing_issues(s, "16:9", "16:9") for s in slides)          # nothing to say at 16:9


def test_fixed_sequence_frames_every_key_site_at_9_16():
    for s in _doc()["slides"]:
        assert LY.framing_issues(s, "9:16", "16:9") == []
        assert LY.framing_issues(s, "16:9", "16:9") == []
    sl = _doc()["slides"]
    want = {0: ["cap.memphis", "cap.sardis", "cap.babylon", "cap.pasargadae"],
            2: ["site.babylon", "site.susa", "battle.gaugamela"],
            3: ["site.sardis", "site.babylon", "site.susa", "site.persepolis", "site.ecbatana"]}
    for i, ids in want.items():
        st = LY.framing_state(sl[i], "9:16")
        for sid in ids:
            assert st["sites"][sid][-1] is None, (i, sid, st["sites"][sid])   # in shot where the beat ends
    assert not LY.framing_state(sl[2], "9:16")["units"]


def test_framing_lint_reaches_khordegir_lint(tmp_path):
    from khordegir.lint import lint_video
    d = tmp_path / EX.name
    shutil.copytree(EX, d)
    doc = _doc()
    doc["slides"][3].pop("camera_formats")
    doc["slides"][3]["camera_formats"] = {"9:16": doc["slides"][3]["camera"]}
    (d / "video.yaml").write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
    msgs = [(no, lvl, m) for no, lvl, m in lint_video(d) if "never in shot at 9:16" in m]
    assert msgs and msgs[0][0] == 4 and msgs[0][1] == "WARN"
    for p in d.glob("script.md"):
        p.unlink()


def test_camera_formats_lint_errors(tmp_path):
    from khordegir.lint import lint_video

    def run(mut):
        d = tmp_path / ("x" + str(len(list(tmp_path.iterdir())))) / EX.name
        shutil.copytree(EX, d)
        doc = _doc()
        mut(doc)
        (d / "video.yaml").write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
        return [(no, lvl, m) for no, lvl, m in lint_video(d) if lvl == "ERROR"]

    assert run(lambda d: None) == []
    e = run(lambda d: d["slides"][0]["camera_formats"].update({"4:5": {"start": {"x": 0.5}}}))
    assert any("unknown format '4:5'" in m for _, _, m in e)
    e = run(lambda d: d["slides"][0]["camera_formats"]["9:16"].update({"min_zoom": 0.01}))
    assert any("min_zoom" in m for _, _, m in e)
    e = run(lambda d: d["slides"][0]["camera_formats"]["9:16"]["start"].update({"inset": "legend"}))
    assert any(".inset must be one of" in m for _, _, m in e)
    e = run(lambda d: d["slides"][1]["camera_formats"]["9:16"]["keyframes"][0]["to"].update({"zoom": 0.05}))
    assert any("zoom must be a number in" in m for _, _, m in e)
    e = run(lambda d: d["history"].update({"contract": "hsd/1.9.0"}))
    assert any("camera_formats" in m and "1.10" in m for _, _, m in e)
    # a min_zoom camera with zoom < 1 is fine; the same zoom without min_zoom is not
    e = run(lambda d: d["slides"][0]["camera_formats"]["9:16"].pop("min_zoom"))
    assert e == []   # a fit clamps; only explicit zooms are range-checked
    e = run(lambda d: d["slides"][0].update({"camera": {"start": {"x": 0.5, "y": 0.5, "zoom": 0.5}, "keyframes": []}}))
    assert any("zoom must be a number in [1" in m for _, _, m in e)


def test_carry_cuts_stay_continuous_at_9_16():
    from khordegir.history.transitions import sequence_issues
    sl = _doc()["slides"]
    assert sequence_issues(list(enumerate(sl, start=1)), [(1920, 1080), (1080, 1920)]) == []
    bad = copy.deepcopy(sl)
    bad[1]["camera_formats"]["9:16"]["start"] = {"x": 0.5, "y": 0.5, "zoom": 1}
    msgs = [m for _, _, m in sequence_issues(list(enumerate(bad, start=1)), [(1080, 1920)])]
    assert any("camera jumps at the cut" in m for m in msgs)


# ------------------------------------------------------------------------------------------------ JS twins
def _harness(body):
    files = json.dumps([str(STAGE / f) for f in ("history-contract.js", "history-geodata.js", "history-core.js",
                                                  "history-carto.js", "history-units.js", "history-territories.js",
                                                  "history-network.js")])
    return ("const vm=require('vm'),fs=require('fs');"
            "const sb={console,Math,JSON,Object,Array,Number,String,Error,URL,Promise};sb.window=sb;"
            "sb.Stage={fx:{rngFor:()=>()=>0}};vm.createContext(sb);"
            f"for(const f of {files}) vm.runInContext(fs.readFileSync(f,'utf8'),sb,{{filename:f}});"
            "const H=sb.Stage.history;" + body)


def _node(js):
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@needs_node
def test_twins_clamp_floor_free_rect_inset_bit_identical():
    import random
    rnd = random.Random(7)
    vps = [M.viewport(1080, 1920, 1600, 857.4503460158844, "cover"), M.viewport(1920, 1080, 1600, 857.4503460158844, "cover"),
           M.viewport(1080, 1080, 1000, 1400, "cover")]
    floors = ["contain", 0.5, 0.1, 1, None, 0.05]
    cams = [{"x": rnd.uniform(-0.5, 1.5), "y": rnd.uniform(-0.5, 1.5), "zoom": rnd.uniform(0.05, 9)} for _ in range(60)]
    views = [{"fit": ["a", "b"], "inset": "boxes", "padding": 60}, {"focus": "b", "inset": "boxes", "zoom": 2.5},
             {"fit": ["a"], "inset": "boxes"}, {"fit": ["a", "b"], "padding": 40}]
    pos = {"a": [[0.25, 0.30], [0.4, 0.1]], "b": [[0.92, 0.82]]}
    boxes = [[64, 120, 600, 129], [64, 263, 400, 128], [64, 1371, 376, 309], [700, 1500, 300, 200]]
    py = {"vps": [], "free": [list(MP.free_rect(boxes, 1080, 1920)), list(MP.free_rect(boxes[:1], 1920, 1080))]}
    for vp in vps:
        for f in floors:
            v2 = M.viewport_with_floor(vp, f)
            py["vps"].append({"vp": v2, "cams": [M.clamp_camera(c, v2) for c in cams],
                              "views": [CH.resolve_view(v, M.clamp_camera(M.default_camera(), v2),
                                                        {k: [tuple(p) for p in q] for k, q in pos.items()}, v2,
                                                        (0.0, 300.0, v2["w"], v2["h"] - 400.0)) for v in views]})
    js = _harness(
        f"const vps={json.dumps(vps)},floors={json.dumps(floors)},cams={json.dumps(cams)},views={json.dumps(views)},"
        f"pos={json.dumps(pos)},boxes={json.dumps(boxes)};const C=H.carto;"
        "const out={vps:[],free:[C.freeRect(boxes,1080,1920),C.freeRect(boxes.slice(0,1),1920,1080)]};"
        "for(const vp of vps) for(const f of floors){const v2=H.viewportWithFloor(vp,f===null?undefined:f);"
        "out.vps.push({vp:v2,cams:cams.map(c=>H.clampCamera(c,v2)),views:views.map(v=>C.choreo.resolveView(v,"
        "H.clampCamera({x:0.5,y:0.5,zoom:1},v2),pos,v2,[0,300,v2.w,v2.h-400]))});}"
        "process.stdout.write(JSON.stringify(out));")
    got = _node(js)
    assert got == json.loads(json.dumps(py))


@needs_node
def test_twins_units_key_box_and_active_camera():
    from khordegir.history.layout import units_key_box, units_key_size
    cases = []
    for p in sorted(EXAMPLES.glob("history-*")):
        doc = yaml.safe_load((p / "video.yaml").read_text(encoding="utf-8")) or {}
        for s in doc.get("slides") or []:
            if isinstance(s, dict) and s.get("map") and s.get("sides") and s.get("units"):
                cases.append(s)
    assert len(cases) >= 3
    py = []
    for s in cases:
        fr = MapFrame(s["map"])
        for w, h in ((1080, 1920), (1920, 1080), (1080, 1080)):
            p = MP.plan(s, w, h)
            py.append({"key": list(units_key_box(s, p, w, h)), "size": list(units_key_size(s, p["battle"], fr.width / fr.height)),
                       "cam": MP.active_camera(s, w, h), "fmt": MP.format_of(w, h)})
    js = _harness(
        f"const S={json.dumps(cases)};const C=H.carto;const out=[];"
        "for(const s of S){const fr=C.frame(s.map);for(const [w,h] of [[1080,1920],[1920,1080],[1080,1080]]){"
        "const p=C.plan(s,w,h);out.push({key:C.unitsKeyBox(p),size:C.unitsKeySize(s,p.battle,fr.width/fr.height),"
        "cam:C.activeCamera(s,w,h),fmt:C.formatOf(w,h)});}}process.stdout.write(JSON.stringify(out));")
    assert _node(js) == json.loads(json.dumps(py))


# ------------------------------------------------------------------------------------------------ real stage
def _run(fn):
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.browser import launch_chromium
    try:
        with pw.sync_playwright() as p:
            b = launch_chromium(p)
            try:
                return fn(b)
            finally:
                b.close()
    except Exception as exc:
        if "Executable doesn't exist" in str(exc) or "playwright install" in str(exc):
            pytest.skip("Playwright Chromium not installed")
        raise


def _open(b, slide, theme, fmt):
    w, h = (1080, 1920) if fmt == "9:16" else (1920, 1080)
    page = b.new_page(viewport={"width": w, "height": h})
    page.add_init_script("window.__KHORDEGIR_CAPTURE__ = true")
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.route(re.compile(r"^https?://"), lambda r: r.abort())
    page.goto((STAGE / "stage.html").as_uri() + f"?format={fmt}", wait_until="load")
    page.evaluate("async ([s, th, f]) => await Stage.load(s, {theme: th, format: f, fps: 30})", [slide, theme, fmt])
    return page, errors


MAT_JS = """() => {
  const m = document.querySelector('[data-map-mat]');
  if (!m) return null;
  const r = m.querySelector('rect');
  const clipped = [...document.querySelectorAll('g[data-space="map"]')].every(g => g.getAttribute('clip-path') === 'url(#hm-frame)');
  return {d: m.querySelector('path').getAttribute('d'), x: +r.getAttribute('x'), y: +r.getAttribute('y'),
          w: +r.getAttribute('width'), h: +r.getAttribute('height'), clipped, cam: Stage._historyCam};
}"""


def test_stage_draws_the_mat_only_for_min_zoom_cameras_and_sites_are_in_shot():
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    proj = load_project(EX, auto_lipsync=False, fps=FPS)
    raw = _doc()["slides"]
    sites = {0: ["cap.memphis", "cap.sardis", "cap.babylon", "cap.pasargadae"], 3: ["site.sardis", "site.babylon",
             "site.susa", "site.persepolis"], 2: ["site.babylon", "site.susa"]}

    def body(b):
        n = 0
        for i, s in enumerate(proj["slides"]):
            for fmt in ("9:16", "16:9"):
                w, h = (1080, 1920) if fmt == "9:16" else (1920, 1080)
                page, errors = _open(b, _prepare_stage_slide(s, fmt, fps=FPS), proj["theme"], fmt)
                t = float(raw[i]["duration"]) - 2.0
                page.evaluate("async t => { Stage.seek(t); if (Stage.mediaReady) await Stage.mediaReady(); }", t)
                got = page.evaluate(MAT_JS)
                syms = page.evaluate("() => Object.fromEntries([...document.querySelectorAll('[data-sym]')].map(e => "
                                     "[e.getAttribute('data-sym'), e.getAttribute('transform')]))")
                page.close()
                assert not errors, (i, fmt, errors)
                if fmt == "16:9":
                    assert got is None, i
                    continue
                assert got is not None and got["clipped"], i
                fr = MapFrame(raw[i]["map"])
                vp = MP.slide_viewport(MP.active_camera(raw[i], w, h), w, h, fr)
                cam = MP._camera_fn(raw[i], MP.plan(raw[i], w, h)["track"], vp)(t)
                assert all(abs(cam[k] - got["cam"][k]) <= 1e-12 for k in ("x", "y", "zoom")), (i, cam, got["cam"])
                mm = M.map_matrix(cam, vp)
                assert abs(got["x"] - (mm["tx"] - 1)) <= 0.006 and abs(got["y"] - (mm["ty"] - 1)) <= 0.006
                assert abs(got["w"] - (fr.width * mm["scale"] + 2)) <= 0.011
                p = MP.plan(raw[i], w, h)
                boxes = LY.fixed_boxes(raw[i], p, w, h)
                for sid in sites.get(i, []):
                    sy = next(x for x in p["symbols"] if x["id"] == sid)
                    x, y = M.to_viewport(sy["u"], sy["v"], cam, vp)
                    assert LY._in_shot(x, y, w, h, boxes) is None, (i, sid, x, y)
                    if syms:
                        tr = syms.get(sid)
                        if tr:
                            mx = re.match(r"translate\(([-\d.]+),([-\d.]+)\)", tr)
                            assert abs(float(mx.group(1)) - x) <= 0.006 and abs(float(mx.group(2)) - y) <= 0.006
                n += 1
        return n

    assert _run(body) == 4
    others = [s for p in sorted(EXAMPLES.glob("history-*")) if p.name != EX.name
              for s in (yaml.safe_load((p / "video.yaml").read_text(encoding="utf-8")) or {}).get("slides") or []
              if isinstance(s, dict) and s.get("map")]
    assert others and not any("camera_formats" in s or "min_zoom" in json.dumps(s.get("camera")) for s in others)
