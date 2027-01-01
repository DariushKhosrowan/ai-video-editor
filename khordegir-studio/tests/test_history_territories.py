"""Phase 2.3 — territory states and transitions (khordegir/history/territories.py, stage/history-territories.js,
history_map map mode). Data model + validation, the plan (windows, alphas, highlights, morph, labels, legend, date
chip), Python ↔ JS parity in node, the example project and the real Stage."""
from __future__ import annotations

import copy
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from khordegir.history import contract as C
from khordegir.history import map_plan as MP
from khordegir.history import territories as T
from khordegir.history import validate as V
from khordegir.history.projection import MapFrame

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "khordegir" / "stage"
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
TOL = 1e-12
SRC = ["src.a", "src.b"]


def sq(x0, y0, x1, y1):
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]


def _scene():
    return {
        "id": "scene.terr", "map": {"projection": "natural_earth", "bounds": [20, 25, 50, 42]},
        "polities": [{"id": "pol.a", "label": "Realm A"}, {"id": "pol.b", "label": "Realm B", "color": "atlasSea"},
                     {"id": "pol.c", "label": "Realm C", "label_at": [41.5, 33]}],
        "features": [
            {"id": "st.a1", "kind": "empire", "polity": "pol.a", "valid": "550 BCE/540 BCE", "certainty": "medium",
             "source_refs": SRC, "geometry": {"type": "polygon", "coordinates": [sq(30, 30, 36, 36)]}},
            {"id": "st.a2", "kind": "empire", "polity": "pol.a", "valid": "540 BCE/530 BCE", "certainty": "medium",
             "source_refs": SRC, "geometry": {"type": "polygon", "coordinates": [sq(28, 29, 40, 37)]}},
            {"id": "st.a3", "kind": "empire", "polity": "pol.a", "valid": "530 BCE/..", "certainty": "high",
             "boundary": "defined", "source_refs": SRC,
             "geometry": {"type": "polygon", "coordinates": [sq(27, 28, 41, 38)]}},
            {"id": "st.b1", "kind": "empire", "polity": "pol.b", "valid": "c. 550 BCE/..", "certainty": "low",
             "geometry": {"type": "multipolygon", "coordinates": [[sq(42, 30, 46, 34)], [sq(43, 36, 45, 38)]]}},
            {"id": "st.c1", "kind": "province", "polity": "pol.c", "valid": "540 BCE/..", "certainty": "disputed",
             "status": "claimed", "source_refs": SRC, "geometry": {"type": "polygon", "coordinates": [sq(39, 31, 44, 35)]}},
            {"id": "city.x", "kind": "city", "label": "Xtown", "certainty": "high", "source_refs": SRC,
             "geometry": {"type": "point", "coordinates": [33, 33]}},
        ],
        "events": [
            {"id": "ev.reveal", "action": "reveal", "at_s": 0, "duration_s": 0.8},
            {"id": "ev.a1", "action": "reveal_territory", "target": "st.a1", "at_s": 1, "duration_s": 1,
             "date_label": "550 BCE"},
            {"id": "ev.grow", "action": "transition_territory", "from": ["st.a1"], "to": ["st.a2"],
             "change": "expansion", "at_s": 3, "duration_s": 2, "ease": "slow_in_out", "date_label": "540 BCE"},
            {"id": "ev.morph", "action": "transition_territory", "from": ["st.a2"], "to": ["st.a3"],
             "change": "expansion", "mode": "morph", "at_s": 7, "duration_s": 2, "hold_s": 0.5,
             "date_label": "530 BCE"},
        ],
    }


def _ctx():
    return V.SceneContext(sources={"src.a", "src.b"})


def _issues(s, level=None):
    out = V.validate_scene(s, _ctx())
    return [f"{p}: {m}" for lv, p, m in out if level is None or lv == level]


def _feat(s, fid):
    return next(f for f in s["features"] if f["id"] == fid)


def _ev(s, eid):
    return next(e for e in s["events"] if e["id"] == eid)


# ------------------------------------------------------------------------------------------- contract + validation
def test_contract_carries_the_territory_fields_dated_at_hsd_1_6():
    assert "polities" in C.SCENE_COLLECTIONS and not C.SCENE_COLLECTIONS["polities"]["factual"]
    assert "polities" in C.SCENE_TOP_KEYS
    for k in T.STATE_KEYS:
        assert k in C.SCENE_COLLECTIONS["features"]["optional"]
    for k in T.TRANSITION_KEYS + ("date_label",):
        assert k in C.SCENE_COLLECTIONS["events"]["optional"]
    assert set(T.ACTIONS) <= set(C.VISUAL_ACTIONS)
    assert C.ENUMS[("features", "status")] == T.STATUSES and C.ENUMS[("features", "boundary")] == T.BOUNDARIES
    assert C.ENUMS[("events", "change")] == T.CHANGES and C.ENUMS[("events", "mode")] == T.MODES
    # dated at the merge into the feature branch: hsd/1.6 + engine 1.7 (later phases bump further)
    assert C.parse_version(C.CONTRACT_VERSION) >= (1, 6, 0) and C.parse_version(C.ENGINE_VERSION) >= (1, 7, 0)
    assert C.FIELD_SINCE[("scene", "polities")] == (1, 6) and T.ACTIONS_SINCE == (1, 6)
    for k in T.STATE_KEYS:
        assert C.FIELD_SINCE[("features", k)] == (1, 6)
    for k in T.TRANSITION_KEYS + ("date_label",):
        assert C.FIELD_SINCE[("events", k)] == (1, 6)


def test_territory_data_declaring_hsd_1_5_is_refused():
    s = _scene()
    s["contract"] = "hsd/1.5.0"
    errs = _issues(s, "ERROR")
    assert any(e.startswith("polities: 'polities' needs contract hsd/1.6") for e in errs), errs
    assert any(".polity: 'polity' needs contract hsd/1.6" in e for e in errs)
    assert any(".valid: 'valid' needs contract hsd/1.6" in e for e in errs)
    assert any(".action: 'transition_territory' needs contract hsd/1.6.0" in e for e in errs)
    assert any(".action: 'reveal_territory' needs contract hsd/1.6.0" in e for e in errs)
    s["contract"] = "hsd/1.6.0"
    assert _issues(s, "ERROR") == []


def test_a_valid_territory_scene_is_clean():
    assert _issues(_scene()) == []


def _set(path, value):
    """'<item id>:<key>' (a feature or event id) or 'polities[<i>]:<key>'."""
    where, key = path.split(":")

    def f(s):
        m = re.fullmatch(r"(\w+)\[(\d+)\]", where)
        if m:
            obj = s[m.group(1)][int(m.group(2))]
        else:
            obj = next(x for x in s["features"] + s["events"] if x["id"] == where)
        if value is _DEL:
            obj.pop(key, None)
        else:
            obj[key] = value
    return f


_DEL = object()


@pytest.mark.parametrize("mutate,needle", [
    (_set("city.x:polity", "pol.a"), "territory-state fields belong on an empire / province"),
    (_set("st.a1:polity", "pol.zz"), "'pol.zz' is not a declared polity"),
    (_set("st.a1:polity", "pol.aa"), "did you mean 'pol.a'"),
    (_set("st.a1:valid", _DEL), "needs valid"),
    (_set("st.a1:valid", "550 BCE"), "valid must be a range"),
    (_set("st.a1:valid", "540 BCE/550 BCE"), "invalid date range"),
    (_set("st.a1:status", "occupied"), "status"),
    (_set("st.a1:boundary", "fuzzy"), "boundary"),
    (_set("ev.grow:change", _DEL), "needs change"),
    (_set("ev.grow:change", "growth"), "change"),
    (_set("ev.grow:to", ["st.a2", "st.b1"]), "expansion grows one polity"),
    (_set("ev.grow:from", ["st.b1"]), "expansion grows a polity already on the map"),
    (_set("ev.grow:change", "fragmentation"), "fragmentation breaks states into more pieces"),
    (_set("ev.grow:change", "merge"), "merge joins states into fewer"),
    (_set("ev.grow:to", []), "to may be empty only for change: loss"),
    (_set("ev.grow:from", _DEL), "needs from"),
    (_set("ev.grow:target", "st.a1"), "names its states in from / to"),
    (_set("ev.grow:to", ["city.x"]), "not a territory state"),
    (_set("ev.grow:to", ["st.a1"]), "in both from and to"),
    (_set("ev.a1:target", "city.x"), "is not a territory state"),
    (_set("ev.a1:target", "st.a2"), "already appears by event"),
    (_set("ev.morph:from", ["st.a1"]), "already left the map"),
    (_set("ev.a1:at_s", 4), "is not on the map yet"),
    (_set("ev.reveal:change", "merge"), "only used by transition_territory"),
    (_set("ev.grow:hold_s", 12), "hold_s must be seconds"),
    (_set("polities[2]:label_at", [400, 3]), "label_at must be [lon, lat]"),
])
def test_territory_errors(mutate, needle):
    s = _scene()
    mutate(s)
    errs = _issues(s, "ERROR")
    assert any(needle in e for e in errs), errs


def test_morph_needs_one_polity_and_one_to_one():
    s = _scene()
    _ev(s, "ev.morph")["to"] = ["st.a3", "st.b1"]
    assert any("morph moves one outline onto one other" in e for e in _issues(s, "ERROR"))
    s = _scene()
    _feat(s, "st.a3")["polity"] = "pol.b"
    _ev(s, "ev.morph")["change"] = "replace"
    assert any("morph keeps one polity" in e for e in _issues(s, "ERROR"))


def test_polities_and_states_need_map_mode():
    s = _scene()
    s.pop("map")
    errs = _issues(s, "ERROR")
    assert any("'polities' needs a map: frame" in e for e in errs)
    assert any("reveal_territory needs map mode" in e for e in errs)
    s = _scene()
    s.pop("polities")
    assert any("territory states need the scene's polities" in e for e in _issues(s, "ERROR"))


@pytest.mark.parametrize("mutate,needle", [
    (_set("ev.grow:date_label", "530 BCE"), "does not match the valid start"),
    (_set("st.a2:valid", "c. 540 BCE/530 BCE"), "uncertain date shown as exact"),
    (_set("st.b1:boundary", "defined"), "a defined (crisp) border on a low state"),
    (_set("st.c1:status", "controlled"), "overlap"),
    (_set("st.a1:label", "Realm A 550"), "own label is not drawn"),
    (_set("st.a2:valid", "560 BCE/530 BCE"), "is dated before"),
])
def test_territory_warnings(mutate, needle):
    s = _scene()
    mutate(s)
    warns = _issues(s, "WARN")
    assert any(needle in w for w in warns), warns


def test_overlap_is_checked_only_while_both_states_are_on_the_map():
    s = _scene()
    _feat(s, "st.c1")["status"] = "controlled"
    assert any("'st.a3' (pol.a) and 'st.c1' (pol.c) overlap" in w for w in _issues(s, "WARN"))
    # a state that left the map before the other appeared does not overlap it
    s["features"].append({"id": "st.d", "kind": "empire", "polity": "pol.b", "valid": "560 BCE/550 BCE", "certainty": "low",
                          "geometry": {"type": "polygon", "coordinates": [sq(31, 31, 35, 35)]}})
    s["events"].append({"id": "ev.dgo", "action": "transition_territory", "from": ["st.d"], "change": "loss", "at_s": 0.2,
                        "duration_s": 0.5})
    assert not any("'st.d'" in w and "overlap" in w for w in _issues(s, "WARN"))
    # shared borders are not an overlap
    s = _scene()
    s["features"].append({"id": "st.e", "kind": "empire", "polity": "pol.b", "valid": "530 BCE/..", "certainty": "low",
                          "geometry": {"type": "polygon", "coordinates": [sq(41, 28, 42, 38)]}})
    assert not any("'st.e'" in w and "overlap" in w for w in _issues(s, "WARN"))


def test_polity_without_states_warns():
    s = _scene()
    s["polities"].append({"id": "pol.none", "label": "Nobody"})
    assert any("'pol.none' has no territory state" in w for w in _issues(s, "WARN"))


def test_slide_timing():
    s = _scene()
    assert T.timing_issues(s, 20) == []
    assert any("ends at 9 s" in m for lv, m in T.timing_issues(s, 8) if lv == "ERROR")
    assert any("gain highlight of 'ev.morph'" in m for lv, m in T.timing_issues(s, 9.5) if lv == "WARN")
    assert T.timing_issues(s, None) == []


# ------------------------------------------------------------------------------------------- the plan
def _plan(s=None, mw=None, mh=None):
    s = s or _scene()
    fr = MapFrame(s["map"])
    return T.plan(s, fr, mw or fr.width, mh or fr.height)


def test_plan_windows_follow_the_events():
    tp = _plan()
    st = {x["id"]: x for x in tp["states"]}
    assert st["st.a1"]["appear"] == {"t0": 1.0, "d": 1.0, "ease": "soft_in_out"}
    assert st["st.a1"]["vanish"] == {"t0": 3.0, "d": 2.0, "ease": "slow_in_out"}      # crossfade: fades out ...
    assert st["st.a2"]["appear"] == {"t0": 3.0, "d": 2.0, "ease": "slow_in_out"}      # ... while the new one fades in
    assert st["st.a2"]["vanish"] == {"t0": 7.0, "d": 0.0, "ease": "soft_in_out"}      # morph: replaced by the moving shape
    assert st["st.a3"]["appear"] == {"t0": 9.0, "d": 0.0, "ease": "soft_in_out"}      # ... until it lands
    assert st["st.b1"]["appear"] is None and st["st.b1"]["vanish"] is None           # on the map from the start
    assert [x["boundary"] for x in tp["states"]] == ["approximate", "approximate", "defined", "conjectural", "conjectural"]
    assert [x["status"] for x in tp["states"]] == ["controlled"] * 4 + ["claimed"]
    assert [x["color"] for x in tp["states"]] == ["atlasRust"] * 3 + ["atlasSea", "atlasOlive"]
    assert [x["hatch"] for x in tp["states"]] == [35.0] * 3 + [-35.0, 75.0]
    assert [(x["id"], x["highlight"], x["mode"]) for x in tp["transitions"]] == [("ev.grow", "gain", "crossfade"),
                                                                                 ("ev.morph", "gain", "morph")]
    assert [c["text"] for c in tp["chip"]] == ["550 BCE", "540 BCE", "530 BCE"] and tp["dynamic"] is True


def test_plan_is_none_without_states_and_static_scenes_are_not_dynamic():
    s = _scene()
    for f in s["features"]:
        f.pop("polity", None)
        for k in T.STATE_KEYS:
            f.pop(k, None)
    assert _plan(s) is None
    s = _scene()
    s["events"] = [e for e in s["events"] if e["action"] == "reveal"]
    assert _plan(s)["dynamic"] is False


def test_alpha_envelope_and_morph():
    tp = _plan()
    st = {x["id"]: x for x in tp["states"]}
    a1, a2, a3 = st["st.a1"], st["st.a2"], st["st.a3"]
    assert T.state_alpha(a1, 0.99) == 0.0 and T.state_alpha(a1, 2.0) == 1.0 and T.state_alpha(a1, 5.0) == 0.0
    assert abs(T.state_alpha(a1, 4.0) + T.state_alpha(a2, 4.0) - 1.0) < 1e-15   # a cross-fade sums to one
    assert T.state_alpha(a2, 6.9) == 1.0 and T.state_alpha(a2, 7.0) == 0.0
    assert T.state_alpha(a3, 8.99) == 0.0 and T.state_alpha(a3, 9.0) == 1.0
    grow, morph = tp["transitions"]
    assert T.envelope(grow, 2.9) == 0.0 and T.envelope(grow, 6.0) == 1.0
    assert abs(T.envelope(grow, 5 + 1.2 + 0.4) - 0.5) < 1e-12 and T.envelope(grow, 8) == 0.0
    assert T.morph_progress(grow, 4) is None and T.morph_progress(morph, 6.99) is None
    assert T.morph_progress(morph, 7.0) == 0.0 and T.morph_progress(morph, 9.0) is None
    assert T.morph_rings(a2["rings"], a3["rings"], 0.0) == a2["rings"]
    assert T.morph_rings(a2["rings"], a3["rings"], 1.0) == a3["rings"]
    assert T.polity_alpha(tp, "pol.a", 8.0) == 1.0          # the moving outline keeps its label
    assert T.polity_alpha(tp, "pol.a", 0.5) == 0.0 and T.polity_alpha(tp, "pol.b", 0.5) == 1.0
    al = T.chip_alphas(tp, 3.5)
    assert al[0] > 0 and al[1] == 0 and al[2] == 0          # 3.5 s: the old date still fading out, the new not in yet
    assert T.chip_alphas(tp, 4.6)[0] == 0 and T.chip_alphas(tp, 4.6)[1] > 0   # never two dates at once
    assert T.chip_alphas(tp, 0.5) == [0.0, 0.0, 0.0] and T.chip_alphas(tp, 10) == [0.0, 0.0, 1.0]


def test_invalid_morph_falls_back_to_crossfade_in_the_plan():
    s = _scene()
    _ev(s, "ev.grow")["mode"] = "morph"   # structures differ? no: both are 5-vertex squares → allowed
    assert _plan(s)["transitions"][0]["mode"] == "morph"
    _feat(s, "st.a2")["geometry"]["coordinates"] = [[[28, 29], [40, 29], [40, 37], [34, 38], [28, 37], [28, 29]]]
    assert _plan(s)["transitions"][0]["mode"] == "crossfade"   # never an invented vertex correspondence
    assert any("identical structure" in e for e in _issues(s, "ERROR"))


def test_map_plan_legend_labels_and_chip():
    s = _scene()
    s["title"] = "Test realms"
    s["legend"] = {"title": "Key"}
    p = MP.plan(s, 1920, 1080)
    keys = [r["key"] for r in p["legend"]["rows"]]
    assert keys[:3] == ["city", "polity:pol.a", "polity:pol.b"] or "polity:pol.a" in keys
    assert "empire" not in keys and "province" not in keys      # every empire / province here is a state
    for k in ("territory_claimed", "territory_approximate", "territory_conjectural", "territory_gain", "territory_morph"):
        assert k in keys
    assert keys.index("polity:pol.c") < keys.index("territory_claimed") < keys.index("uncertain")
    ids = [x["id"] for x in p["labels"]]
    assert "pol.a" in ids and "pol.c" in ids and not any(i.startswith("st.") for i in ids)
    assert p["chip"] and p["chip"][1] > p["cartouche"][1] + p["cartouche"][3]   # under the cartouche
    for lab in p["labels"]:   # nothing is placed over the chip
        if lab["placed"]:
            x, y, w, h = lab["x"], lab["y"], lab["w"], lab["h"]
            cx, cy, cw, ch = p["chip"]
            assert not (x < cx + cw and cx < x + w and y < cy + ch and cy < y + h), lab["id"]
    # a plain (non-state) empire keeps its generic legend row
    s["features"].append({"id": "emp.plain", "kind": "empire", "certainty": "low",
                          "geometry": {"type": "polygon", "coordinates": [sq(21, 26, 24, 29)]}})
    assert "empire" in [r["key"] for r in MP.plan(s, 1920, 1080)["legend"]["rows"]]


def test_scenes_without_states_plan_exactly_as_before():
    import yaml
    for ex in ("history-map-layers", "history-route-campaign"):
        doc = yaml.safe_load((ROOT / "examples" / ex / "video.yaml").read_text(encoding="utf-8"))
        for sl in doc["slides"]:
            if sl.get("map"):
                p = MP.plan(sl, 1920, 1080)
                assert p["territories"] is None and p["chip"] is None
                assert not any(r["key"].startswith(("polity:", "territory_")) for r in p["legend"]["rows"])


# ------------------------------------------------------------------------------------------- Python ↔ JS parity
def _node(js: str):
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=90)
    assert out.returncode == 0, out.stderr[-3000:]
    return json.loads(out.stdout)


def _harness(body: str) -> str:
    files = json.dumps([str(STAGE / n) for n in ("history-contract.js", "history-geodata.js", "history-core.js",
                                                  "history-carto.js", "history-territories.js")])
    return ("const vm=require('vm'),fs=require('fs');"
            "const sb={console,Math,JSON,Object,Array,Number,String,Error,URL,Promise};sb.window=sb;"
            "sb.Stage={fx:{rngFor:()=>()=>0}};vm.createContext(sb);"
            f"for(const f of {files}) vm.runInContext(fs.readFileSync(f,'utf8'),sb,{{filename:f}});"
            "const H=sb.Stage.history,Cc=H.carto,TR=H.territories;" + body)


TIMES = [0, 0.5, 1.0, 1.3, 2.0, 2.99, 3.0, 3.7, 4.4, 5.0, 5.9, 6.6, 7.0, 7.5, 8.2, 8.999, 9.0, 9.7, 12.0]


def _variants():
    a = _scene()
    b = _scene()   # merge + fragmentation + loss, normalized geometry, explicit colours, a camera following events
    b["features"] += [
        {"id": "st.m1", "kind": "province", "polity": "pol.b", "valid": "520 BCE/510 BCE", "certainty": "medium",
         "source_refs": SRC, "geometry": {"type": "polygon", "space": "normalized",
                                          "coordinates": [sq(0.1, 0.6, 0.2, 0.7)]}},
        {"id": "st.m2", "kind": "province", "polity": "pol.b", "valid": "520 BCE/510 BCE", "certainty": "medium",
         "source_refs": SRC, "geometry": {"type": "polygon", "space": "normalized",
                                          "coordinates": [sq(0.2, 0.6, 0.3, 0.7)]}},
        {"id": "st.m3", "kind": "empire", "polity": "pol.b", "valid": "510 BCE/500 BCE", "certainty": "medium",
         "source_refs": SRC, "geometry": {"type": "polygon", "space": "normalized",
                                          "coordinates": [sq(0.1, 0.6, 0.3, 0.7)]}},
        {"id": "st.f1", "kind": "empire", "polity": "pol.c", "valid": "500 BCE/..", "certainty": "unknown",
         "geometry": {"type": "polygon", "space": "normalized", "coordinates": [sq(0.1, 0.6, 0.2, 0.7)]}},
        {"id": "st.f2", "kind": "empire", "polity": "pol.a", "valid": "500 BCE/..", "certainty": "unknown",
         "geometry": {"type": "polygon", "space": "normalized", "coordinates": [sq(0.2, 0.6, 0.3, 0.7)]}},
    ]
    b["events"] += [
        {"id": "ev.m", "action": "transition_territory", "from": ["st.m1", "st.m2"], "to": ["st.m3"], "change": "merge",
         "at_s": 2, "duration_s": 1.5, "ease": "gentle_settle", "date_label": "510 BCE"},
        {"id": "ev.f", "action": "transition_territory", "from": ["st.m3"], "to": ["st.f1", "st.f2"],
         "change": "fragmentation", "at_s": 6, "duration_s": 1, "ease": "linear", "hold_s": 0},
        {"id": "ev.l", "action": "transition_territory", "from": ["st.b1"], "change": "loss", "at_s": 8,
         "duration_s": 1.5, "ease": "soft_out"},
    ]
    b["camera"] = {"start": {"fit": ["st.a1"], "padding": 60},
                   "keyframes": [{"id": "kf.grow", "to": {"fit": ["st.a2", "st.c1"]}, "on": "ev.grow", "duration_s": 2},
                                 {"id": "kf.m", "to": {"focus": "st.m3", "zoom": 3}, "on": "ev.morph", "on_edge": "end",
                                  "delay_s": 0.2, "duration_s": 1.5}]}
    b["title"] = "Variant B"
    b["period_label"] = "c. 550–500 BCE"
    return [a, b]


@needs_node
@pytest.mark.parametrize("k", [0, 1])
def test_territory_plan_and_timing_parity(k):
    s = _variants()[k]
    fr = MapFrame(s["map"])
    js = _harness(f"const s={json.dumps(s)};const fr=Cc.frame(s.map);const tp=TR.plan(s,fr,fr.width,fr.height);"
                  f"const ts={json.dumps(TIMES)};"
                  "const al=ts.map(t=>tp.states.map(x=>TR.stateAlpha(x,t)));"
                  "const env=ts.map(t=>tp.transitions.map(x=>TR.envelope(x,t)));"
                  "const mp=ts.map(t=>tp.transitions.map(x=>TR.morphProgress(x,t)));"
                  "const pa=ts.map(t=>tp.polities.map(p=>TR.polityAlpha(tp,p.id,t)));"
                  "const ca=ts.map(t=>TR.chipAlphas(tp,t));"
                  "const mr=tp.transitions.filter(x=>x.mode==='morph').map(x=>{const a=tp.states.find(q=>q.id===x.from[0]),"
                  "b=tp.states.find(q=>q.id===x.to[0]);return [0.25,0.5,0.9].map(p=>TR.morphRings(a.rings,b.rings,p));});"
                  "console.log(JSON.stringify({tp,al,env,mp,pa,ca,mr}));")
    out = _node(js)
    tp = T.plan(s, fr, fr.width, fr.height)
    assert out["tp"] == json.loads(json.dumps(tp))   # rings (natural_earth), windows, transitions, chip: bit-identical
    for i, t in enumerate(TIMES):
        for a, b in zip(out["al"][i], [T.state_alpha(x, t) for x in tp["states"]]):
            assert abs(a - b) <= TOL, t
        for a, b in zip(out["env"][i], [T.envelope(x, t) for x in tp["transitions"]]):
            assert abs(a - b) <= TOL, t
        for a, b in zip(out["mp"][i], [T.morph_progress(x, t) for x in tp["transitions"]]):
            assert (a is None and b is None) or abs(a - b) <= TOL, t
        for a, b in zip(out["pa"][i], [T.polity_alpha(tp, p["id"], t) for p in tp["polities"]]):
            assert abs(a - b) <= TOL, t
        for a, b in zip(out["ca"][i], T.chip_alphas(tp, t)):
            assert abs(a - b) <= TOL, t
    morphs = [x for x in tp["transitions"] if x["mode"] == "morph"]
    for jm, tr in zip(out["mr"], morphs):
        a = next(q for q in tp["states"] if q["id"] == tr["from"][0])
        b = next(q for q in tp["states"] if q["id"] == tr["to"][0])
        assert jm == [T.morph_rings(a["rings"], b["rings"], p) for p in (0.25, 0.5, 0.9)]


@needs_node
@pytest.mark.parametrize("k,size", [(0, (1920, 1080)), (1, (1920, 1080)), (1, (1080, 1920))])
def test_whole_map_plan_parity_with_territories(k, size):
    W, H = size
    s = _variants()[k]
    js = _harness(f"const s={json.dumps(s)};const p=Cc.plan(s,{W},{H});"
                  "delete p._frame;delete p._vp;delete p._requests;console.log(JSON.stringify(p));")
    out = _node(js)
    py = json.loads(json.dumps(MP.plan(s, W, H)))
    # labels, legend rows + box, chip, territories: bit-identical; camera values within libm tolerance
    for key in ("labels", "legend", "chip", "territories", "symbols", "stack", "cartouche", "frame"):
        assert out[key] == py[key], key


def test_territories_js_is_loaded_by_core_and_has_no_clock_randomness_or_network():
    core = (STAGE / "history-core.js").read_text(encoding="utf-8")
    assert 'new URL("history-territories.js", cs.src)' in core
    src = re.sub(r"/\*.*?\*/|//[^\n]*", "", (STAGE / "history-territories.js").read_text(encoding="utf-8"), flags=re.S)
    for bad in ("Math.random", "Date.now", "new Date", "performance.now", "fetch(", "XMLHttpRequest", "getBBox", "measureText"):
        assert bad not in src, bad


def test_stage_export_carries_the_territory_tables():
    from khordegir.history import stage_export as SE
    p = SE.stage_payload()["territories"]
    assert p["changes"] == list(T.CHANGES) and p["draw"] == T.DRAW and p["highlight"] == T.HIGHLIGHT
    ok, msg = SE.is_current()
    assert ok, msg


def test_a_conquest_highlights_only_the_conqueror_own_gain():
    s = _scene()
    g = _ev(s, "ev.grow")
    g["from"] = ["st.a1", "st.b1"]        # pol.a absorbs pol.b's state while growing
    assert _issues(s, "ERROR") == []
    tr = _plan(s)["transitions"][0]
    assert tr["subject"] == "pol.a" and tr["shown"] == ["st.a2"] and tr["cut"] == ["st.a1"]
    s = _scene()
    s["events"].append({"id": "ev.lose", "action": "transition_territory", "from": ["st.b1", "st.a3"], "to": ["st.a2"],
                        "change": "loss", "at_s": 10, "duration_s": 1})
    tr = _plan(s)["transitions"][-1]
    assert tr["subject"] == "pol.b" and tr["shown"] == ["st.b1"] and tr["cut"] == []


# ------------------------------------------------------------------------------------------- example + real Stage
import yaml  # noqa: E402

EXAMPLE = ROOT / "examples" / "history-territories"
BUILD_TOOL = ROOT / "docs" / "historical-visual-system" / "tools" / "build_territory_example.py"


def _example():
    return yaml.safe_load((EXAMPLE / "video.yaml").read_text(encoding="utf-8"))


def test_example_lints_clean_and_every_claim_is_sourced():
    from khordegir.lint import lint_video
    items = lint_video(EXAMPLE)
    (EXAMPLE / "script.md").unlink(missing_ok=True)  # lint writes a script preview; not part of the example
    assert [m for _, lvl, m in items if lvl == "ERROR"] == []
    # the only warnings are the generic opening-pacing rule (a history beat holds longer than ~5 s); no dropped labels
    assert all("opening (first 60 s)" in m for _, lvl, m in items if lvl == "WARN"), items
    doc = _example()
    srcs = {s["id"]: s for s in doc["history"]["sources"]}
    assert all(s.get("url", "").startswith("https://") and s.get("supports") for s in srcs.values()
               if s["type"] != "editorial_note")
    states = [f for sl in doc["slides"] for f in sl["features"] if T.is_state(f)]
    assert len(states) == 19 and all(f.get("source_refs") for f in states)
    for f in states:   # every state is cited by a source that says it supports it (beyond the editorial note)
        assert any(f["id"] in srcs[r].get("supports", []) for r in f["source_refs"]), f["id"]
    by = {f["id"]: f for f in states}
    # Media's extent is disputed, and every Persian state containing it says so with conjectural borders
    assert by["st.media.553"]["certainty"] == "disputed"
    assert all(by[i]["certainty"] == "disputed" and by[i]["boundary"] == "conjectural"
               for i in ("st.persia.550", "st.persia.547", "st.persia.539", "st.persia.525"))
    claim = by["st.seleucus.claim"]
    assert claim["status"] == "claimed" and claim["polity"] == "pol.seleucus"
    evs = {e["id"]: e for sl in doc["slides"] for e in sl["events"]}
    assert evs["ev.lydia"]["date_label"] == "547 or 546 BCE"   # the source's own uncertainty, not a chosen year
    assert [evs[i]["change"] for i in ("ev.merge", "ev.lydia", "ev.babylon", "ev.egypt", "ev.ipsus")] == \
        ["merge", "expansion", "expansion", "expansion", "fragmentation"]


def test_example_build_tool_is_reproducible():
    pytest.importorskip("shapely")
    r = subprocess.run(["python3", str(BUILD_TOOL), "--check"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr


def _stage(slide_index, times, extra=""):
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    proj = load_project(EXAMPLE, auto_lipsync=False, fps=30)
    slide = _prepare_stage_slide(proj["slides"][slide_index], "16:9", fps=30)
    out = []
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
            page.evaluate("async ([s, th]) => await Stage.load(s, {theme: th, format: '16:9', fps: 30})", [slide, proj["theme"]])
            for t in times:
                page.evaluate("t => Stage.seek(t)", t)
                out.append(page.evaluate("""() => ({
                  state: Stage._historyTerritories,
                  states: Array.from(document.querySelectorAll('#stage [data-state]')).map(g => [g.getAttribute('data-state'), g.getAttribute('visibility')]),
                  hl: Array.from(document.querySelectorAll('#stage [data-highlight]')).map(g => [g.getAttribute('data-highlight'), g.getAttribute('data-transition')]),
                  chip: Array.from(document.querySelectorAll('#stage [data-territory-chip] text')).map(t => [t.textContent, +t.getAttribute('fill-opacity')]),
                  labels: Array.from(document.querySelectorAll('#stage [data-label]')).map(g => [g.getAttribute('data-label'), g.getAttribute('opacity')]),
                  layers: Array.from(document.querySelectorAll('#stage svg g[data-layer]')).map(g => g.getAttribute('data-layer')),
                  routesSvg: !!document.querySelector('#stage svg[data-svg="routes"] g[data-layer="territories"]'),
                  err: document.body.innerText.includes('history_map:')})"""))
            b.close()
    except Exception as exc:
        if "Executable doesn't exist" in str(exc) or "playwright install" in str(exc):
            pytest.skip("Playwright Chromium not installed")
        raise
    return out, [e for e in errors if "net::ERR" not in e and "Failed to load resource" not in e]


def test_real_stage_draws_the_territory_plan():
    doc = _example()
    s = doc["slides"][0]
    times = [0.5, 3.5, 5.8, 10.1, 16.0, 23.0]
    got, errors = _stage(0, times)
    assert errors == []
    fr = MapFrame(s["map"])
    tp = T.plan(s, fr, fr.width, fr.height)
    for t, g in zip(times, got):
        assert not g["err"]
        py = [[x["id"], T.state_alpha(x, t)] for x in tp["states"]]
        assert [x[0] for x in g["state"]] == [x[0] for x in py]
        for (_, a), (_, b) in zip(g["state"], py):
            assert abs(a - b) <= 1e-12, t
        assert [x[0] for x in g["states"]] == [x["id"] for x in tp["states"]]
        # one label per polity, faded with its states (the 4 dropped-free polity labels of slide 1)
        lab = dict(g["labels"])
        for p in tp["polities"]:
            if p["id"] in lab:
                assert abs(float(lab[p["id"]]) - T.polity_alpha(tp, p["id"], t)) <= 1e-4, (t, p["id"])
        chip = [round(a, 4) for _, a in g["chip"]]
        assert chip == [round(a, 4) for a in T.chip_alphas(tp, t)]
    assert ["old_border", "ev.merge"] in got[0]["hl"] and ["gain", "ev.lydia"] in got[0]["hl"]
    assert got[0]["routesSvg"]                    # dynamic territories re-rasterise in the per-frame <svg>
    assert "units" not in got[0]["layers"] and "territories" in got[0]["layers"]


def test_real_stage_draws_the_claim_over_the_partition():
    got, errors = _stage(1, [3.0, 8.0, 12.5])
    assert errors == []
    st = [dict(g["state"]) for g in got]
    assert st[0]["st.antigonus.303"] == 1.0 and st[0]["st.seleucus.claim"] == 0.0
    assert st[1]["st.antigonus.303"] == 0.0 and st[1]["st.ptolemy.301"] == 1.0
    assert st[2]["st.seleucus.claim"] == 1.0 and st[2]["st.ptolemy.301"] == 1.0   # claim drawn over control
    assert ["new_border", "ev.ipsus"] in got[0]["hl"]


def test_real_stage_draws_territories_with_an_animated_route_and_units():
    """2.3 merge (with 2.2 routes + 3.1 units): changing territories, an animated route and units in one scene. The
    territories layer joins the per-frame <svg> (it sits below the routes), the units go in next to the labels there,
    and all three draw — no layer goes missing and nothing throws."""
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    route_proj = load_project(ROOT / "examples" / "history-route-campaign", auto_lipsync=False, fps=30)
    terr_slide = _example()["slides"][0]
    units_doc = yaml.safe_load((ROOT / "examples" / "history-units-formations" / "video.yaml").read_text(encoding="utf-8"))
    units_slide = units_doc["slides"][1]
    slide = copy.deepcopy(route_proj["slides"][0])
    layers = list(slide["layers"])
    layers.insert(layers.index("graticule") + 1, "territories")
    slide["layers"] = layers
    slide["polities"] = copy.deepcopy(terr_slide["polities"])
    states = [f for f in terr_slide["features"] if f.get("polity")]
    slide["features"] = list(slide["features"]) + copy.deepcopy(states)
    slide["events"] = list(slide["events"]) + copy.deepcopy(
        [e for e in terr_slide["events"] if e["action"] in T.ACTIONS])
    for k in ("unit_pack", "sides", "units"):
        slide[k] = copy.deepcopy(units_slide[k])
    slide = _prepare_stage_slide(slide, "16:9", fps=30)
    times = [5.8, 14.0]
    out = []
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
            page.evaluate("async ([s, th]) => await Stage.load(s, {theme: th, format: '16:9', fps: 30})",
                          [slide, route_proj["theme"]])
            for t in times:
                page.evaluate("t => Stage.seek(t)", t)
                out.append(page.evaluate("""() => {
                  const top = document.querySelector('#stage svg[data-svg="routes"]');
                  return {
                    order: top ? Array.from(top.querySelectorAll('g[data-layer]')).map(g => g.getAttribute('data-layer')) : [],
                    units: document.querySelectorAll('#stage [data-unit]').length,
                    states: document.querySelectorAll('#stage [data-state]').length,
                    alphas: (Stage._historyTerritories || []).map(x => x[1]),
                    routes: (Stage._historyRoutes || []).map(r => [r.id, r.p]),
                    err: document.body.innerText.includes('history_map:') };
                }"""))
            b.close()
    except Exception as exc:
        if "Executable doesn't exist" in str(exc) or "playwright install" in str(exc):
            pytest.skip("Playwright Chromium not installed")
        raise
    assert [e for e in errors if "net::ERR" not in e and "Failed to load resource" not in e] == []
    for g in out:
        assert not g["err"]
        assert g["units"] == len(units_slide["units"]) and g["states"] == len(states)
        assert any(a > 0 for a in g["alphas"])
        o = g["order"]
        assert "territories" in o and "routes" in o and "units" in o and "labels" in o
        assert o.index("territories") < o.index("routes") < o.index("units") == o.index("labels") - 1
    assert 0 < out[1]["routes"][0][1] < 1   # the route is mid-draw at 14 s
