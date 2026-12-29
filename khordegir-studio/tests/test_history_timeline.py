"""Phase 4.1 — timeline engine (khordegir/history/timeline_math.py) and its JS twin, Stage.history.timeline in
khordegir/templates/history_timeline/template.js.

* ticks: never a year 0, BCE ordering on the axis, adaptive step, era boundary tick
* uncertain ends: the geometry the Stage draws for circa / decade / century / open / unknown ends and points
* stacking: deterministic (input order does not matter), no overlap in a row, simultaneous events stacked
* validation: lane references, axis range covering every item, reveal / camera / playhead inside the slide
* parity: the template's JS (run in node) gives the same dates, texts, ticks, camera, playhead, layout as Python
* the real example lints clean, and (Playwright, optional) the real stage.html shows Python's view + ticks
"""
from __future__ import annotations

import copy
import json
import math
import random
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from khordegir.history import contract as C
from khordegir.history import dates as DT
from khordegir.history import timeline_math as TM
from khordegir.history.validate import validate_scene

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "khordegir"
STAGE = PKG / "stage"
TPL = PKG / "templates" / "history_timeline"
EXAMPLE = ROOT / "examples" / "history-parallel-timeline"
TOL = 1e-12
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def _example_slide():
    return yaml.safe_load((EXAMPLE / "video.yaml").read_text(encoding="utf-8"))["slides"][0]


def _scene(**over):
    s = {
        "id": "scene.test", "duration": 10,
        "lanes": [{"id": "a", "label": "A", "color": "atlasRust"}, {"id": "b", "label": "B", "color": "atlasSea"}],
        "chronology": [
            {"id": "p1", "label": "Period one", "date": "500 BCE/100 BCE", "certainty": "low", "lane": "a"},
            {"id": "p2", "label": "Period two", "date": "c. 300 BCE/..", "certainty": "unknown", "lane": "b"},
            {"id": "e1", "label": "Event", "date": "44 BCE", "certainty": "low", "lane": "a"},
        ],
        "timeline": {"range": {"start": "600 BCE", "end": "200"}},
        "events": [{"id": "cue.axis", "action": "reveal", "at_s": 0, "duration_s": 0.5}],
    }
    s.update(over)
    return s


# ------------------------------------------------------------------------------------------- time axis + ticks
def test_year_zero_never_exists_on_the_axis():
    one_bce, one_ce = DT.parse_date("1 BCE"), DT.parse_date("1 CE")
    assert TM.date_span(one_bce) == (0.0, 1.0) and TM.date_span(one_ce) == (1.0, 2.0)  # contiguous, no gap, no year 0
    assert TM.year_label(0.5) == "1 BCE" and TM.year_label(1.0) == "1 CE" and TM.year_label(-0.0001) == "2 BCE"
    for lo, hi in [(-10, 10), (-0.5, 1.5), (-2000, 2000), (-3, 3), (-599, 701), (-1e5, 1e5)]:
        for step in TM.TICK_STEPS:
            if (hi - lo) / step > 2000:
                continue
            for tk in TM.ticks(lo, hi, step):
                assert tk["year"] >= 1, tk
                assert not re.match(r"^0 ", tk["label"]), tk
                assert lo <= tk["t"] <= hi
                assert tk["t"] == (tk["year"] if tk["era"] == "CE" else 1 - tk["year"])


def test_ticks_bce_ordering_and_era_boundary():
    tks = TM.ticks(-599, 701, 200)
    assert [t["label"] for t in tks] == ["600 BCE", "400 BCE", "200 BCE", "1 CE", "200 CE", "400 CE", "600 CE"]
    ts = [t["t"] for t in tks]
    assert ts == sorted(ts)
    bce = [t for t in tks if t["era"] == "BCE"]
    assert [t["year"] for t in bce] == sorted((t["year"] for t in bce), reverse=True)  # larger BCE year = further left
    # step 1: 1 BCE and 1 CE are neighbours, no extra boundary tick
    assert [t["label"] for t in TM.ticks(-2, 3, 1)] == ["3 BCE", "2 BCE", "1 BCE", "1 CE", "2 CE", "3 CE"]
    # step 2: '2 CE' is too close to the boundary for an extra '1 CE'
    assert "1 CE" not in [t["label"] for t in TM.ticks(-5, 5, 2)]
    # step 5: the boundary tick is added (4 years from 5 CE >= 0.6 * 5)
    assert [t["label"] for t in TM.ticks(-10, 10, 5)] == ["10 BCE", "5 BCE", "1 CE", "5 CE", "10 CE"]
    # a BCE-only window
    assert [t["label"] for t in TM.ticks(-499, -99, 100)] == ["500 BCE", "400 BCE", "300 BCE", "200 BCE", "100 BCE"]


def test_tick_step_adapts_to_zoom():
    fr = TM.frame(1920, 1080)
    wide = TM.axis_ticks((-599, 701), fr)
    narrow = TM.axis_ticks((-149, 301), fr)
    assert wide[0]["step"] == 200 and narrow[0]["step"] == 50
    for tks in (wide, narrow):
        xs = [t["x"] for t in tks]
        gaps = [b - a for a, b in zip(xs, xs[1:])]
        assert min(gaps) >= TM.LAYOUT["min_tick_px"] * TM.LAYOUT["era_tick_min"] - 1e-9  # labels never collide
    assert TM.tick_step(1e-9, 150) == TM.TICK_STEPS[-1]


def test_bce_dates_order_left_to_right():
    fr = TM.frame(1920, 1080)
    view = (-599.0, 701.0)
    seq = ["550 BCE", "c. 509 BCE", "5th century BCE", "53 BCE", "1 BCE", "1 CE", "260-06", "476", "7th century"]
    xs = [TM.x_of(TM.date_span(DT.parse_date(d))[0], view, fr) for d in seq]
    assert xs == sorted(xs)
    assert TM.x_of(view[0], view, fr) == fr["x0"] and TM.x_of(view[1], view, fr) == fr["x1"]


# ------------------------------------------------------------------------------------------- uncertain ends
def test_uncertain_edges_geometry():
    dom = (-599.0, 701.0)
    g = TM.geometry(DT.parse_temporal("c. 550 BCE/330 BCE"), dom)
    assert g["start"] == {"style": "circa", "outer": -549.0, "inner": -549.0}
    assert g["end"] == {"style": "hard", "inner": -328.0, "outer": -328.0}
    g = TM.geometry(DT.parse_temporal("5th century BCE/4th century BCE"), dom)
    assert g["start"] == {"style": "band", "outer": -499.0, "inner": -399.0}  # fades in across the 5th century
    assert g["end"] == {"style": "band", "inner": -399.0, "outer": -299.0}    # fades out across the 4th
    g = TM.geometry(DT.parse_temporal("224/.."), dom)
    assert g["end"] == {"style": "open", "inner": 701.0, "outer": 701.0}       # runs to the axis edge
    g = TM.geometry(DT.parse_temporal("260-06/?"), dom)
    assert g["end"]["style"] == "unknown" and g["end"]["inner"] == g["start"]["inner"] == 260 + 5 / 12  # June 260 CE starts 5/12 into astronomical year 260
    g = TM.geometry(DT.parse_temporal("?/27 BCE"), dom)
    assert g["start"]["style"] == "unknown" and g["start"]["inner"] == g["end"]["inner"] == -25.0
    g = TM.geometry(DT.parse_temporal("../c. 211 BCE"), dom)
    assert g["start"] == {"style": "open", "outer": -599.0, "inner": -599.0} and g["end"]["style"] == "circa"
    g = TM.geometry(DT.parse_temporal("1640s/1650s"), (1500.0, 1800.0))   # two bands that overlap → meet, never cross
    assert g["start"]["inner"] <= g["end"]["inner"]
    assert TM.geometry(DT.parse_temporal("c. 480 BCE"), dom) == {"kind": "point", "lo": -479.0, "hi": -478.0,
                                                                 "at": -478.5, "style": "circa"}
    assert TM.geometry(DT.parse_temporal("5th century BCE"), dom)["style"] == "band"
    assert TM.geometry(DT.parse_temporal("1066-10-14"), dom)["style"] == "hard"


def test_display_text_shows_uncertainty():
    assert TM.display_temporal(DT.parse_temporal("c. 550 BCE/330 BCE")) == "c. 550 BCE – 330 BCE"
    assert TM.display_temporal(DT.parse_temporal("260-06/?")) == "June 260 CE – ?"
    assert TM.display_temporal(DT.parse_temporal("224/..")) == "224 CE – …"
    assert TM.display_temporal(DT.parse_temporal("5th century BCE")) == "5th century BCE"
    assert TM.display_temporal(DT.parse_temporal("1066-10-14 [julian]")) == "14 October 1066 CE (julian)"
    assert TM.date_line({"certainty": "disputed"}, DT.parse_temporal("53 BCE")) == "53 BCE · disputed"
    assert TM.date_line({"certainty": "high", "date_label": "spring 53 BCE"}, DT.parse_temporal("53 BCE")) == "spring 53 BCE"


# ------------------------------------------------------------------------------------------- stacking
def test_stacking_is_deterministic_and_collision_free():
    s = _scene()
    s["chronology"] += [
        {"id": "e2", "label": "Same year", "date": "44 BCE", "certainty": "low", "lane": "a"},
        {"id": "e3", "label": "Same year too", "date": "44 BCE", "certainty": "low", "lane": "a"},
        {"id": "p3", "label": "Overlap", "date": "200 BCE/1 CE", "certainty": "low", "lane": "a"},
    ]
    base = TM.layout(TM.prepare(s), 1920, 1080)
    rnd = random.Random(7)
    for _ in range(12):
        sh = copy.deepcopy(s)
        rnd.shuffle(sh["chronology"])
        assert TM.layout(TM.prepare(sh), 1920, 1080) == base
    items = base["items"]
    # simultaneous events never share a row
    assert len({items[i]["row"] for i in ("e1", "e2", "e3")}) == 3
    gap = TM.LAYOUT["gap_px"] / base["ppy_min"]
    for lane in ("a", "b"):
        rows = {}
        for iid, pl in items.items():
            if pl["lane"] == lane:
                rows.setdefault(pl["row"], []).append((pl["lo"], pl["hi"]))
        for spans in rows.values():
            spans.sort()
            for (_, h1), (l2, _) in zip(spans, spans[1:]):
                assert h1 + gap <= l2 + 1e-9  # drawn extents (mark + label) never touch in one row
    ys = {lane["id"]: lane for lane in base["lanes"]}
    assert ys["a"]["y"] + ys["a"]["h"] <= ys["b"]["y"]  # lanes never overlap
    assert base["overflow_px"] == 0


def test_label_never_leaves_its_reserved_extent():
    assert TM.label_x(50, 900, 200, 8) == 50          # on screen: unchanged
    assert TM.label_x(-300, 900, 200, 8) == 8         # start scrolled off: label pinned at the edge
    assert TM.label_x(-300, 100, 200, 8) == -100      # but never past bar end − label width
    assert TM.label_x(-300, -400, 200, 8) == -300


def test_layout_overflow_is_reported():
    s = _scene(chronology=[{"id": f"x{i}", "label": "Same moment", "date": "44 BCE", "certainty": "low", "lane": "a"}
                           for i in range(12)])
    lay = TM.layout(TM.prepare(s), 1920, 1080)
    assert lay["rows"]["a"] == 12 and lay["overflow_px"] > 0
    assert any("do not fit" in m for _, m in TM.timeline_issues(s, 10))


# ------------------------------------------------------------------------------------------- camera, playhead, reveals
def test_view_playhead_and_reveal_math():
    dom = (-599.0, 701.0)
    move = {"from": (-599.0, 701.0), "to": (-149.0, 301.0), "at_s": 2.0, "duration_s": 3.0, "ease": "slow_in_out"}
    assert TM.view_at(0, move, dom) == (-599.0, 701.0)
    end = TM.view_at(9, move, dom)
    assert abs(end[0] + 149) < 1e-9 and abs(end[1] - 301) < 1e-9
    mid = TM.view_at(3.5, move, dom)
    assert abs((mid[1] - mid[0]) - math.sqrt(1300 * 450)) < 1e-9  # geometric zoom: half time = half log-span
    assert TM.clamp_view(-2000, -1900, dom) == (-599.0, -499.0)     # never leaves the axis range
    assert TM.clamp_view(0, 2, dom)[1] - TM.clamp_view(0, 2, dom)[0] == TM.MIN_SPAN_YEARS
    ph = {"from": -599.0, "to": 700.0, "at_s": 1.0, "duration_s": 7.0, "ease": "linear"}
    assert TM.playhead_at(0.5, ph) is None and TM.playhead_at(1.0, ph) == -599.0 and TM.playhead_at(8.0, ph) == 700.0
    ev = {"at_s": 2, "duration_s": 1, "ease": "linear"}
    assert [TM.progress(t, ev, 10) for t in (1, 2, 2.5, 3, 9)] == [0.0, 0.0, 0.5, 1.0, 1.0]
    assert TM.progress(5, None, 10) == 1.0 and TM.progress(5, None, 10, 0.0) == 0.0
    assert TM.progress(4, {"at": 0.5, "duration_s": 0}, 10) == 0.0 and TM.progress(5, {"at": 0.5, "duration_s": 0}, 10) == 1.0


# ------------------------------------------------------------------------------------------- validation
def _msgs(issues):
    return " | ".join(m for _, m in issues)


def test_timeline_validation_errors():
    assert TM.timeline_issues(_scene(), 10) == []
    assert "timeline: {range" in _msgs(TM.timeline_issues(_scene(timeline=None), 10))
    out = _msgs(TM.timeline_issues(_scene(timeline={"range": {"start": "300 BCE", "end": "200"}}), 10))
    assert "'p1' (500 BCE/100 BCE) lies outside timeline.range" in out
    s = _scene()
    del s["chronology"][0]["lane"]
    assert "every item names its lane" in _msgs(TM.timeline_issues(s, 10))
    s = _scene(events=[{"id": "late", "action": "reveal", "target": "p1", "at_s": 9.5, "duration_s": 1},
                       {"id": "spin", "action": "move", "target": "p1", "at_s": 1, "duration_s": 1},
                       {"id": "hl", "action": "highlight", "target": "a", "at_s": 1, "duration_s": 1},
                       {"id": "ghost", "action": "reveal", "target": "nope", "at_s": 1, "duration_s": 1}])
    out = _msgs(TM.timeline_issues(s, 10))
    for frag in ("'late' runs 9.5–10.5 s, outside the slide's 10 s", "action 'move' is not drawn",
                 "highlight needs a chronology item target", "target 'nope' is not a chronology item or lane"):
        assert frag in out
    s = _scene(timeline={"range": {"start": "600 BCE", "end": "200"},
                         "view": {"from": {"start": "900 BCE", "end": "1"}, "to": {"start": "10 BCE", "end": "5 BCE"},
                                  "at_s": 8, "duration_s": 5, "ease": "bounce"},
                         "playhead": {"from": "700 BCE", "to": "100", "at_s": 0, "duration_s": 3}, "zoom": 2})
    out = _msgs(TM.timeline_issues(s, 10))
    for frag in ("unknown key 'zoom'", "timeline.view.from leaves timeline.range", "timeline.view.to must span at least",
                 "timeline.view ends at 13 s", "timeline.view.ease 'bounce'", "timeline.playhead.from lies outside"):
        assert frag in out
    assert "year 0" in _msgs(TM.timeline_issues(_scene(timeline={"range": {"start": 0, "end": "200"}}), 10))
    assert "at least one dated item" in _msgs(TM.timeline_issues(_scene(chronology=[]), 10))


def test_scene_validation_lanes():
    s = _scene()
    s["chronology"][0]["lane"] = "c"
    s["lanes"].append({"id": "d", "label": "D", "color": "#ff0000", "kind": "kingdom"})
    out = validate_scene(TM_scene(s))
    msgs = _msgs([(lvl, m) for lvl, _, m in out])
    assert "'c' is not a declared lane id" in msgs
    assert "invalid color '#ff0000'" in msgs and "invalid kind 'kingdom'" in msgs
    # without declared lanes a chronology lane stays a free slug (HSD 1.1 data unchanged)
    s2 = _scene()
    del s2["lanes"]
    assert [i for i in validate_scene(TM_scene(s2)) if "lane" in i[2]] == []


def TM_scene(slide):
    return {k: v for k, v in slide.items() if k in C.SCENE_TOP_KEYS}


def test_contract_fields_added_without_version_bump():
    assert "lanes" in C.SCENE_COLLECTIONS and "timeline" in C.SCENE_TOP_KEYS
    assert C.SCENE_COLLECTIONS["lanes"]["factual"] is False
    assert set(C.LANE_COLORS) <= set(C.ATLAS_TOKENS)


# ------------------------------------------------------------------------------------------- example + template
def test_template_is_flagged_indexed_and_clean():
    schema = json.loads((TPL / "schema.json").read_text(encoding="utf-8"))
    assert schema["name"] == "history_timeline" and schema["history_scene"] is True
    assert '"name": "history_timeline"' in (PKG / "templates" / "_index.js").read_text(encoding="utf-8")
    src = (TPL / "template.js").read_text(encoding="utf-8")
    code = re.sub(r"/\*.*?\*/|//[^\n]*", "", src, flags=re.S)
    for bad in ("Math.random", "Date.now", "new Date", "performance.now", "fetch(", "XMLHttpRequest", "http://", "https://"):
        assert bad not in code.replace("http://www.w3.org/2000/svg", ""), bad


def test_example_lints_clean_and_uses_real_sourced_dates(tmp_path):
    from khordegir.lint import lint_video
    d = tmp_path / "ex"
    d.mkdir()
    shutil.copy(EXAMPLE / "video.yaml", d / "video.yaml")  # lint writes script.md: never into the checked-in folder
    assert [i for i in lint_video(d) if i[1] != "INFO"] == []
    s = _example_slide()
    assert all(it.get("source_refs") for it in s["chronology"])
    assert any(DT.parse_temporal(it["date"]).is_approximate for it in s["chronology"])  # circa dates are marked
    assert any(it["certainty"] == "disputed" for it in s["chronology"])
    # the schema's own example also lints without errors
    schema = json.loads((TPL / "schema.json").read_text(encoding="utf-8"))
    head = (EXAMPLE / "video.yaml").read_text(encoding="utf-8").split("slides:")[0]
    (tmp_path / "sx").mkdir()
    (tmp_path / "sx" / "video.yaml").write_text(head + yaml.safe_dump({"slides": [schema["example"]]}, allow_unicode=True),
                                               encoding="utf-8")
    assert [i for i in lint_video(tmp_path / "sx") if i[1] == "ERROR"] == []


def test_lint_reports_timeline_errors_through_the_real_gate(tmp_path):
    from khordegir.lint import lint_video
    doc = yaml.safe_load((EXAMPLE / "video.yaml").read_text(encoding="utf-8"))
    doc["slides"][0]["timeline"]["range"] = {"start": "100 BCE", "end": "700"}
    doc["slides"][0]["events"].append({"id": "cue.late", "action": "reveal", "at_s": 14.9, "duration_s": 1})
    (tmp_path / "video.yaml").write_text(yaml.safe_dump(doc, allow_unicode=True), encoding="utf-8")
    errs = [m for _, lvl, m in lint_video(tmp_path) if lvl == "ERROR"]
    assert any("lies outside timeline.range" in m for m in errs)
    assert any("'cue.late' runs 14.9–15.9 s" in m for m in errs)


# ------------------------------------------------------------------------------------------- parity (node)
def _harness(body: str) -> str:
    files = json.dumps([str(STAGE / "history-contract.js"), str(STAGE / "history-core.js"), str(TPL / "template.js")])
    return ("const vm=require('vm'),fs=require('fs');"
            "const sb={console,Math,JSON,Object,Array,Number,String,Error,URL,RegExp,parseInt};sb.window=sb;"
            "sb.Stage={fx:{rngFor:()=>()=>0.5},template:()=>{}};vm.createContext(sb);"
            f"for(const f of {files}) vm.runInContext(fs.readFileSync(f,'utf8'),sb,{{filename:f}});"
            "const TL=sb.Stage.history.timeline;" + body)


def _node(js: str, data):
    out = subprocess.run(["node", "-e", js], input=json.dumps(data), capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr[-2000:]
    return json.loads(out.stdout)


READ_IN = "const IN=JSON.parse(fs.readFileSync(0,'utf8'));"
DATES_OK = ["480 BCE", "480 BC", "44 B.C.", "AD 1066", "1066 CE", "1066", 1066, 1, "1 BCE", "c. 480 BCE", "ca. 480 BCE",
            "circa 480 BCE", "~480 BCE", "480s BCE", "1640s", "5th century BCE", "11th century", "1st century", "21st century",
            "331 BCE-10", "331 BCE-10-01", "1066-10-14", "1066-10-14 [julian]", "1600-02-29 [gregorian]", "5 BCE-02-29",
            "480 BCE/479 BCE", "../479 BCE", "c. 480 BCE/?", "260-06/?", "?/27 BCE", "c. 247 BCE/c. 224", "  480   BCE ",
            {"year": 480, "era": "BCE", "precision": "circa", "calendar": "julian"}, {"century": 5, "era": "BCE"},
            {"start": "c. 480 BCE", "end": "open"}, {"start": {"year": 10, "era": "CE"}, "end": "unknown"},
            "2nd century BCE/1st century", "5th century BCE/4th century BCE"]
DATES_BAD = [0, -480, "0 BCE", "BCE 480 BC", "480 XYZ", "c. 331 BCE-10", "485s BCE", "1066-02-30", "1500-01-01 [gregorian]",
             "0th century", "330 BCE/480 BCE", "a/b/c", "", True, 12.5, {"year": 1, "foo": 2}, {"start": "1"},
             "1066 [klingon]", {"century": 5, "year": 401}]


@needs_node
def test_date_parse_parity_and_rejections():
    js = _harness(READ_IN + "const out=IN.map(v=>{try{const t=TL.parseTemporal(v);return {ok:t}}catch(e){return {err:String(e.message)}}});"
                  "console.log(JSON.stringify(out));")
    res = _node(js, DATES_OK + DATES_BAD)
    for v, r in zip(DATES_OK, res[:len(DATES_OK)]):
        assert "ok" in r, (v, r)
        assert r["ok"] == DT.to_data(DT.parse_temporal(v)), v
    for v, r in zip(DATES_BAD, res[len(DATES_OK):]):
        with pytest.raises(DT.DateError):
            DT.parse_temporal(v)
        assert "err" in r, (v, r)


@needs_node
def test_text_tick_camera_parity():
    dom = [-599.0, 701.0]
    views = [[-599.0, 701.0], [-149.0, 301.0], [-3.0, 4.0], [-12.5, 9.25], [-1e4, 2e3], [0.3, 1.7], [1490.0, 1530.0]]
    move = {"from": [-599.0, 701.0], "to": [-149.0, 301.0], "at_s": 2.0, "duration_s": 3.0, "ease": "slow_in_out"}
    ph = {"from": -599.0, "to": 700.0, "at_s": 1.0, "duration_s": 7.0, "ease": "soft_in_out"}
    times = [i / 30 for i in range(0, 301, 7)] + [2.0, 3.5, 5.0, 8.0]
    evs = [{"at_s": 1.5, "duration_s": 1.2, "ease": "gentle_settle"}, {"at": 0.4, "duration_s": 0}, {"fallback_s": 2, "cue": "x", "duration_s": 0.5}]
    data = {"dates": [d for d in DATES_OK], "views": views, "move": move, "ph": ph, "times": times, "evs": evs, "dom": dom,
            "lx": [[50, 900, 200, 8], [-300, 900, 200, 8], [-300, 100, 200, 8], [-300, -400, 200, 8]]}
    js = _harness(READ_IN + """
      const fr=TL.frame(1920,1080);
      const out={
        disp: IN.dates.map(v=>TL.displayTemporal(TL.parseTemporal(v))),
        line: IN.dates.map(v=>TL.dateLine({certainty:'disputed'},TL.parseTemporal(v))),
        geom: IN.dates.map(v=>TL.geometry(TL.parseTemporal(v),IN.dom)),
        ticks: IN.views.map(v=>TL.axisTicks(v,fr)),
        frames: [1920,1080,1080,1920,1080,1080].reduce((a,_,i,arr)=>i%2?a:a.concat([TL.frame(arr[i],arr[i+1])]),[]),
        view: IN.times.map(t=>TL.viewAt(t,IN.move,IN.dom)),
        ph: IN.times.map(t=>TL.playheadAt(t,IN.ph)),
        prog: IN.times.map(t=>IN.evs.map(e=>TL.progress(t,e,10,0))),
        years: IN.times.map(t=>TL.yearLabel(t*97.3-600)),
        lx: IN.lx.map(a=>TL.labelX(a[0],a[1],a[2],a[3])),
        w: TL.textWidth('Ārdašīr — 𐎠𐎼𐎫', 24)};
      console.log(JSON.stringify(out));""")
    out = _node(js, data)
    parsed = [DT.parse_temporal(d) for d in DATES_OK]
    assert out["disp"] == [TM.display_temporal(v) for v in parsed]
    assert out["line"] == [TM.date_line({"certainty": "disputed"}, v) for v in parsed]
    assert out["geom"] == [json.loads(json.dumps(TM.geometry(v, tuple(dom)))) for v in parsed]
    fr = TM.frame(1920, 1080)
    assert out["ticks"] == [json.loads(json.dumps(TM.axis_ticks(v, fr))) for v in views]
    assert out["frames"] == [TM.frame(*wh) for wh in ((1920, 1080), (1080, 1920), (1080, 1080))]
    pmove = dict(move, **{"from": tuple(move["from"]), "to": tuple(move["to"])})
    for t, jv in zip(times, out["view"]):
        pv = TM.view_at(t, pmove, dom)
        assert abs(jv[0] - pv[0]) <= TOL * 1e3 and abs(jv[1] - pv[1]) <= TOL * 1e3  # exp/log: last-ulp tolerance at |t|~1e3
    for t, jp in zip(times, out["ph"]):
        pp = TM.playhead_at(t, ph)
        assert (jp is None and pp is None) or abs(jp - pp) <= TOL * 1e3
    for t, jr in zip(times, out["prog"]):
        for e, j in zip(evs, jr):
            assert abs(j - TM.progress(t, e, 10, 0.0)) <= TOL
    assert out["years"] == [TM.year_label(t * 97.3 - 600) for t in times]
    assert out["lx"] == [TM.label_x(*a) for a in data["lx"]]
    assert out["w"] == TM.text_width("Ārdašīr — 𐎠𐎼𐎫", 24)


@needs_node
def test_layout_parity_example_and_synthetic():
    scenes = [_example_slide(), _scene()]
    syn = _scene()
    syn["chronology"] += [
        {"id": "c1", "label": "A century", "date": "3rd century BCE", "certainty": "medium", "lane": "b"},
        {"id": "c2", "label": "Unknown start", "date": "?/100 BCE", "certainty": "disputed", "lane": "b"},
        {"id": "c3", "label": "A day", "date": "44 BCE-03-15 [julian]", "certainty": "low", "lane": "a"},
        {"id": "c4", "label": "Decade", "date": "40s BCE", "certainty": "low", "lane": "a", "date_label": "the 40s BCE"},
    ]
    syn["timeline"]["view"] = {"from": {"start": "600 BCE", "end": "200"}, "to": {"start": "100 BCE", "end": "50"},
                               "at_s": 1, "duration_s": 2}
    syn["timeline"]["playhead"] = {"from": "550 BCE", "to": "150", "at_s": 0.5, "duration_s": 6}
    scenes.append(syn)
    nolanes = _scene()
    del nolanes["lanes"]
    scenes.append(nolanes)
    js = _harness(READ_IN + "console.log(JSON.stringify(IN.map(s=>{const p=TL.prepare(s);"
                            "return {p, L:[[1920,1080],[1080,1920],[1080,1080]].map(([w,h])=>TL.layout(p,w,h))};})));")
    out = _node(js, scenes)
    for s, o in zip(scenes, out):
        p = TM.prepare(s)
        assert json.loads(json.dumps(p)) == o["p"]
        for (w, h), jl in zip(((1920, 1080), (1080, 1920), (1080, 1080)), o["L"]):
            assert json.loads(json.dumps(TM.layout(p, w, h))) == jl  # bit-identical: only + − × ÷ and comparisons


# ------------------------------------------------------------------------------------------- real browser (optional)
def test_real_stage_timeline_matches_python():
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    proj = load_project(EXAMPLE, auto_lipsync=False, fps=30)
    slide = _prepare_stage_slide(proj["slides"][0], "16:9", fps=30)
    times = [0.0, 1.0, 3.5, 7.0, 8.6, 10.0, 11.4, 14.9]
    try:
        with pw.sync_playwright() as p:
            from khordegir.browser import launch_chromium
            b = launch_chromium(p)
            page = b.new_page(viewport={"width": 1920, "height": 1080})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.route(re.compile(r"^https?://"), lambda r: r.abort())
            page.goto((STAGE / "stage.html").as_uri() + "?format=16:9", wait_until="load")
            info = page.evaluate("async ([s, th]) => await Stage.load(s, {theme: th, format: '16:9', fps: 30})",
                                 [slide, proj["theme"]])
            got = page.evaluate("ts => ts.map(t => { Stage.seek(t); return Stage._historyTimeline; })", times)
            b.close()
    except Exception as exc:
        if "Executable doesn't exist" in str(exc) or "playwright install" in str(exc):
            pytest.skip("Playwright Chromium not installed")
        raise
    assert abs(info["duration"] - 15.0) < 1e-9 and info["fit"] == []
    prep = TM.prepare(_example_slide())
    fr = TM.frame(1920, 1080)
    for t, g in zip(times, got):
        v = TM.view_at(t, prep["view"], prep["domain"])
        assert abs(g["view"][0] - v[0]) <= 1e-9 and abs(g["view"][1] - v[1]) <= 1e-9
        assert g["ticks"] == [tk["label"] for tk in TM.axis_ticks(v, fr)]
        ph = TM.playhead_at(t, prep["playhead"])
        assert (g["playhead"] is None) == (ph is None) and (ph is None or abs(g["playhead"] - ph) <= 1e-9)
    assert [e for e in errors if "net::ERR" not in e and "Failed to load resource" not in e] == []
