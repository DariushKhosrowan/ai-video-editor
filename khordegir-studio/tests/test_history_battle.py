"""Phase 3.2 — battle movements and phases (khordegir/history/battle.py, Stage.history.units.battle in
stage/history-units.js, drawing in templates/history_map/template.js). Movement / morph / facing math, states,
strength versions, engagements, phases, validation (incl. the motion lint), camera hooks, label obstacles, source
coverage, Python ↔ JS parity and the real stage."""
from __future__ import annotations

import copy
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from khordegir.history import battle as B
from khordegir.history import contract as C
from khordegir.history import units as U

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "khordegir" / "stage"
EXAMPLE = ROOT / "examples" / "history-battle-phases"
ASPECT = 16.0 / 9.0
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
TOL = 1e-12


def _scene(**kw):
    s = {
        "id": "scene.test", "unit_pack": "units.app6.neutral",
        "sides": [{"id": "a", "label": "A"}, {"id": "b", "label": "B"}],
        "units": [
            {"id": "u1", "side": "a", "type": "infantry_heavy", "anchor": [0.3, 0.5], "certainty": "low", "formation": "line", "facing": "east"},
            {"id": "u2", "side": "b", "type": "cavalry_heavy", "anchor": [0.7, 0.5], "certainty": "low", "facing": "west"},
            {"id": "u3", "side": "b", "type": "archers", "anchor": [0.7, 0.2], "certainty": "low"},
        ],
        "phases": [{"id": "ph.a", "label": "Advance", "at_s": 0, "duration_s": 3, "certainty": "low"},
                   {"id": "ph.b", "label": "Clash", "caption": "Source 1.2", "at_s": 3, "duration_s": 3, "certainty": "disputed"}],
        "events": [
            {"id": "m1", "action": "move_unit", "target": "u1", "at_s": 0.5, "duration_s": 2, "path": [[0.4, 0.45], [0.55, 0.5]], "facing": 80, "formation": "column"},
            {"id": "m2", "action": "move_unit", "target": "u2", "at_s": 0.5, "duration_s": 2, "to": [0.62, 0.5], "formation": {"type": "line", "blocks": 2}},
            {"id": "e1", "action": "engage", "target": "u1", "against": "u2", "at_s": 3, "duration_s": 2, "certainty": "low", "label": "Clash"},
            {"id": "s1", "action": "unit_state", "target": "u2", "state": "routed", "at_s": 4, "duration_s": 0.5, "certainty": "disputed"},
            {"id": "c1", "action": "unit_strength", "target": "b", "at_s": 5, "duration_s": 0.5, "casualties": {"certainty": "disputed", "range": [100, 500]}},
            {"id": "c2", "action": "unit_strength", "target": "u1", "at_s": 5.2, "duration_s": 0.4, "strength": {"certainty": "low", "range": [800, 1200]}},
        ],
    }
    s.update(kw)
    return s


def _ctx(sources=()):
    from khordegir.history.registry import BUILTIN_REGISTRY, load_registry_file
    from khordegir.history.validate import SceneContext
    return SceneContext(sources=set(sources), registry=load_registry_file(BUILTIN_REGISTRY))


def _issues(scene, sources=()):
    from khordegir.history.validate import validate_scene
    return validate_scene(scene, _ctx(sources))


# ------------------------------------------------------------------------------------------- movement math
def test_rest_states_equal_the_phase_3_1_blocks_exactly():
    s = _scene()
    bp = B.plan(s, ASPECT)
    for u in s["units"]:
        st = B.unit_at(bp["units"][u["id"]], 0.0, ASPECT)
        want = [dict(b, o=1.0) for b in U.unit_blocks(u, ASPECT)]
        assert st["blocks"] == want and not st["moving"]
    # after the move: exactly the 3.1 layout at the end position / formation / facing
    st = B.unit_at(bp["units"]["u1"], 9.0, ASPECT)
    end = {"anchor": [0.55, 0.5], "formation": "column", "facing": 80}
    assert st["blocks"] == [dict(b, o=1.0) for b in U.unit_blocks(end, ASPECT)]
    assert (st["u"], st["v"], st["facing"]) == (0.55, 0.5, 80.0)


def test_move_follows_the_path_by_arc_length_under_the_ease():
    s = _scene()
    bp = B.plan(s, ASPECT)
    m = bp["units"]["u1"]["moves"][0]
    pts = [[0.3 * ASPECT, 0.5], [0.4 * ASPECT, 0.45], [0.55 * ASPECT, 0.5]]
    seg = [((pts[i + 1][0] - pts[i][0]) ** 2 + (pts[i + 1][1] - pts[i][1]) ** 2) ** 0.5 for i in range(2)]
    assert abs(m["geo"]["total"] - sum(seg)) < 1e-15
    from khordegir.history import stage_math as M
    for t in (0.6, 1.0, 1.5, 2.2):
        st = B.unit_at(bp["units"]["u1"], t, ASPECT)
        e = M.ease("soft_in_out", (t - 0.5) / 2)
        a = e * m["geo"]["total"]
        if a <= seg[0]:
            k = a / seg[0]
            want = (0.3 + (0.4 - 0.3) * k, 0.5 + (0.45 - 0.5) * k)
        else:
            k = (a - seg[0]) / seg[1]
            want = (0.4 + (0.55 - 0.4) * k, 0.45 + (0.5 - 0.45) * k)
        assert abs(st["u"] - want[0]) < 1e-12 and abs(st["v"] - want[1]) < 1e-12 and st["moving"]


def test_facing_turns_the_short_way_and_formations_morph_or_fade():
    assert B.turn(90, 80) == -10 and B.turn(350, 10) == 20 and B.turn(10, 350) == -20
    assert B.turn(90, 270) == 180 and B.turn(270, 90) == 180 and B.turn(0, 0) == 0
    bp = B.plan(_scene(), ASPECT)
    m1 = bp["units"]["u1"]["moves"][0]
    m2 = bp["units"]["u2"]["moves"][0]
    assert m1["mode"] == "morph" and m2["mode"] == "fade"          # line (4) → column (4); single (1) → line of 2
    st = B.unit_at(bp["units"]["u1"], 1.5, ASPECT)
    assert 80 < st["facing"] < 90 and len(st["blocks"]) == 4
    st2 = B.unit_at(bp["units"]["u2"], 1.5, ASPECT)
    ops = [b["o"] for b in st2["blocks"]]
    assert len(ops) == 3 and abs(ops[0] + ops[1] - 1) < 1e-15 and ops[1] == ops[2]  # cross-fade
    assert bp["units"]["u2"]["max_blocks"] == 3
    same = _scene()
    same["events"] = [{"id": "m", "action": "move_unit", "target": "u3", "at_s": 0, "duration_s": 1, "to": [0.6, 0.2]}]
    assert B.plan(same, ASPECT)["units"]["u3"]["moves"][0]["mode"] == "keep"


def test_states_versions_engagements_and_phases():
    bp = B.plan(_scene(), ASPECT)
    tr = bp["units"]["u2"]
    assert tr["states"][0]["tag"] == "routed (disputed)"
    assert B.state_tag("routed", "low") == "routed?" and B.state_tag("destroyed", "high") == "destroyed"
    assert B.state_tag("active", "high") is None
    st = B.unit_at(tr, 4.25, ASPECT)
    assert st["state"] == "routed" and abs(st["tags"][0] - 0.5) < 1e-12
    assert abs(st["fill"] - (1.0 + (B.STATE_FILL["routed"] - 1.0) * 0.5)) < 1e-12
    assert B.unit_at(tr, 3.9, ASPECT)["state"] == "active"
    sides = bp["sides"]["b"]
    assert [v["casualties"] for v in sides] == [None, "100–500 (disputed)"]
    assert B.version_weights(sides, 5.25) == [0.5, 0.5] and B.version_weights(sides, 4.0) == [1.0, 0.0]
    u1v = bp["units"]["u1"]["versions"]
    assert u1v[-1]["strength"] == "800–1,200 (low)"
    e = bp["engagements"][0]
    assert e["draw"] == 0.8 and e["uncertain"] and e["label"] == "Clash"
    assert B.engage_at(e, 2.9) == {"p": 0.0, "o": 0.0} and B.engage_at(e, 4.0)["p"] == 1.0
    assert B.engage_at(e, 5.25)["o"] == 0.5 and B.engage_at(e, 6.0)["o"] == 0.0
    ph = bp["phases"]
    assert [p["kicker"] for p in ph] == ["PHASE 1 / 2 · ACCOUNT UNCERTAIN", "PHASE 2 / 2 · ACCOUNTS DIFFER"]
    assert B.phase_at(ph, 0.2) == [0.5, 0.0] and B.phase_at(ph, 1.5) == [1.0, 0.0]
    assert B.phase_at(ph, 3.0) == [0.0, 0.0] and abs(B.phase_at(ph, 3.2)[1] - 0.5) < 1e-12
    box = B.phase_box(ph, 1920)
    assert box[0] + box[2] == 1920 - B.PHASE_BOX["right"] and box[1] == B.PHASE_BOX["top"]
    assert B.phase_box([], 1920) is None
    assert bp["end"] == 6.0


def test_positions_at_follow_the_units():
    bp = B.plan(_scene(), ASPECT)
    p0 = B.positions_at(bp, 0.0)["u1"]
    p1 = B.positions_at(bp, 9.0)["u1"]
    cx0 = sum(x for x, _ in p0) / len(p0)
    cx1 = sum(x for x, _ in p1) / len(p1)
    assert abs(cx0 - 0.3) < 1e-9 and abs(cx1 - 0.55) < 1e-9


# ------------------------------------------------------------------------------------------- validation
def _errs(iss):
    return [m for lv, _, m in iss if lv == "ERROR"]


def _warns(iss):
    return [m for lv, _, m in iss if lv == "WARN"]


def test_the_test_scene_is_valid():
    iss = _issues(_scene())
    assert _errs(iss) == [], iss


@pytest.mark.parametrize("ev,needle", [
    ({"action": "move_unit", "target": "nope", "to": [0.5, 0.5]}, "is not a unit of this scene"),
    ({"action": "move_unit", "target": "u3", "to": [0.5, 0.5], "path": [[0.1, 0.1]]}, "either to or path"),
    ({"action": "move_unit", "target": "u3", "path": [[0.1, 1.2]]}, "point must be [x, y]"),
    ({"action": "move_unit", "target": "u3", "to": [0.5, 0.5], "formation": "blob"}, "unknown formation"),
    ({"action": "move_unit", "target": "u3", "facing": "up"}, "facing must be"),
    ({"action": "move_unit", "target": "u3", "to": [0.5, 0.5], "state": "routed"}, "'state' is not used by move_unit"),
    ({"action": "unit_state", "target": "u3", "state": "fled", "certainty": "low"}, "state must be one of"),
    ({"action": "unit_state", "target": "u3", "state": "routed"}, "give certainty"),
    ({"action": "unit_state", "target": "u3", "state": "routed", "certainty": "high"}, "without source_refs"),
    ({"action": "engage", "target": "u3", "certainty": "low"}, "engage needs against"),
    ({"action": "engage", "target": "u3", "against": "u3", "certainty": "low"}, "cannot engage itself"),
    ({"action": "engage", "target": "u3", "against": "zz", "certainty": "low"}, "'zz' is not a unit"),
    ({"action": "unit_strength", "target": "u3"}, "needs strength"),
    ({"action": "unit_strength", "target": "zz", "strength": {"certainty": "low", "value": 3}}, "not a unit or side"),
    ({"action": "unit_strength", "target": "a", "casualties": {"value": 3}}, "own claim"),
    ({"action": "reveal", "against": "u1"}, "only used by battle events"),
])
def test_battle_event_errors(ev, needle):
    s = _scene()
    s["events"].append(dict({"id": "ev.bad", "at_s": 6, "duration_s": 1}, **ev))
    errs = _errs(_issues(s))
    assert any(needle in m for m in errs), errs


def test_overlapping_moves_phases_and_honesty_warnings():
    s = _scene()
    s["events"].append({"id": "m3", "action": "move_unit", "target": "u1", "at_s": 2.0, "duration_s": 1, "to": [0.5, 0.6]})
    assert any("overlap in time" in m for m in _errs(_issues(s)))
    s = _scene()
    s["phases"][1]["at_s"] = 2.5
    assert any("must not overlap" in m for m in _errs(_issues(s)))
    s = _scene()
    s["events"].append({"id": "c9", "action": "unit_strength", "target": "a", "at_s": 5, "duration_s": 0.5,
                        "casualties": {"certainty": "disputed", "value": 300, "source_refs": ["src.x"]}})
    w = _warns(_issues(s, ["src.x"]))
    assert any("uncertain troop figure shown as exact" in m for m in w)
    assert any("disputed but cites a single source" in m for m in w)
    s = _scene()
    s["events"].append({"id": "e9", "action": "engage", "target": "u2", "against": "u3", "at_s": 5, "duration_s": 0.5, "certainty": "low"})
    assert any("same side" in m for m in _warns(_issues(s)))
    s = _scene()
    s["events"].append({"id": "s9", "action": "unit_state", "target": "u2", "state": "destroyed", "at_s": 5, "duration_s": 0.5, "certainty": "low"})
    s["events"].append({"id": "m9", "action": "move_unit", "target": "u2", "at_s": 5.5, "duration_s": 0.5, "to": [0.8, 0.8]})
    assert any("after it was marked destroyed" in m for m in _warns(_issues(s)))


def test_motion_lint_overlap_edge_and_engagement_exemption():
    s = _scene()
    s["events"] = [{"id": "m", "action": "move_unit", "target": "u3", "at_s": 0, "duration_s": 2, "to": [0.7, 0.5]}]
    w = _warns(_issues(s))
    assert any("'u2' and 'u3' overlap" in m for m in w), w
    s["events"].append({"id": "e", "action": "engage", "target": "u3", "against": "u2", "at_s": 0, "duration_s": 3, "certainty": "low"})
    assert not any("overlap at" in m for m in _warns(_issues(s)))
    s = _scene()
    s["events"] = [{"id": "m", "action": "move_unit", "target": "u3", "at_s": 0, "duration_s": 2, "to": [0.99, 0.2]}]
    assert any("leaves the map" in m for m in _warns(_issues(s)))


def test_lint_gate_checks_battle_timing_against_the_slide(tmp_path):
    from khordegir.lint import lint_video
    doc = yaml.safe_load((EXAMPLE / "video.yaml").read_text(encoding="utf-8"))
    doc["slides"][0]["duration"] = 30
    (tmp_path / "p").mkdir()
    (tmp_path / "p" / "video.yaml").write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
    errs = [m for _, lvl, m in lint_video(tmp_path / "p") if lvl == "ERROR"]
    assert any("after the slide (30 s)" in m and "phase 'ph.pursuit'" in m for m in errs), errs
    assert any("move_unit 'ev.m.return'" in m for m in errs), errs


def test_battle_fields_are_dated_at_hsd_1_7():
    """Dated at the 3.2 merge (after 2.3): phases + battle event keys and actions need hsd/1.7 (engine 1.8.0 draws them);
    `to` is shared with the 2.3 territory events and stays dated 1.6."""
    assert C.parse_version(C.CONTRACT_VERSION) >= (1, 7, 0) and C.parse_version(C.ENGINE_VERSION) >= (1, 8, 0)
    assert "phases" in C.SCENE_COLLECTIONS and C.SCENE_COLLECTIONS["phases"]["factual"] is True
    for k in B.BATTLE_EVENT_FIELDS:
        assert k in C.SCENE_COLLECTIONS["events"]["optional"]
        assert C.FIELD_SINCE[("events", k)] == ((1, 6) if k == "to" else (1, 7))
    assert C.FIELD_SINCE[("scene", "phases")] == (1, 7)
    for a in B.BATTLE_ACTIONS:
        assert a in C.VISUAL_ACTIONS and C.ACTION_SINCE[a] == (1, 7)


def test_battle_data_declaring_hsd_1_6_is_an_error():
    from khordegir.history.validate import validate_scene
    scene = {"contract": "hsd/1.6", "phases": [{"id": "ph.a", "label": "A", "at_s": 0, "duration_s": 2, "certainty": "unknown"}],
             "events": [{"id": "e1", "action": "unit_state", "target": "u.x", "state": "routed", "at_s": 1,
                         "duration_s": 0.5, "certainty": "unknown"}]}
    errs = [m for lvl, _, m in validate_scene(scene) if lvl == "ERROR"]
    assert any("'phases' needs contract hsd/1.7" in m for m in errs), errs
    assert any("'state' needs contract hsd/1.7" in m for m in errs), errs
    assert any("'unit_state' needs contract hsd/1.7" in m for m in errs), errs
    scene["contract"] = "hsd/1.7"
    errs = [m for lvl, _, m in validate_scene(scene) if lvl == "ERROR"]
    assert not any("needs contract" in m for m in errs), errs


def test_battle_and_territory_events_share_to_without_errors():
    """2.3 + 3.2 merge bug: each phase's lint called the other's `to` "only used by" its own actions."""
    from khordegir.history import battle as BB, territories as TT
    mv = {"id": "m", "action": "move_unit", "target": "u.a", "at_s": 0, "duration_s": 1, "to": [0.5, 0.5]}
    tt = {"id": "t", "action": "transition_territory", "from": ["s.a"], "to": ["s.b"], "change": "replace",
          "at_s": 0, "duration_s": 1}
    scene = {"events": [mv, tt], "units": [], "sides": []}
    from khordegir.history.validate import SceneContext
    b_msgs = [m for _, _, m in BB.battle_issues(scene, SceneContext())]
    assert not any("only used by battle events" in m for m in b_msgs), b_msgs
    t_msgs = [m for _, _, m in TT.territory_issues({"events": [mv]}, None, None)]
    assert not any("only used by transition_territory" in m for m in t_msgs), t_msgs
    # still caught on an action that takes neither
    bad = {"id": "r", "action": "reveal", "at_s": 0, "duration_s": 1, "to": [0.5, 0.5]}
    assert any("'to' is only used by battle events" in m for _, _, m in BB.battle_issues({"events": [bad]}, SceneContext()))



# ------------------------------------------------------------------------------------------- camera, labels, coverage
def _map_slide(**kw):
    s = _scene(**kw)
    s.update({"map": {"projection": "equirectangular", "bounds": [40, 30, 50, 36]}, "layers": ["water", "land", "symbols", "labels"],
              "duration": 8})
    return s


def test_camera_focus_on_a_unit_lands_where_the_unit_is_and_keyframes_start_on_phases():
    from khordegir.history import map_plan as MP
    s = _map_slide(camera={"start": {"x": 0.5, "y": 0.5, "zoom": 1},
                           "keyframes": [{"id": "k1", "to": {"focus": "u1", "zoom": 2}, "on": "ph.b", "duration_s": 1}]})
    p = MP.plan(s, 1920, 1080)
    seg = p["track"]["segs"][0]
    assert seg["t0"] == 3.0 and seg["t1"] == 4.0
    pts = B.positions_at(p["battle"], 4.0)["u1"]
    xs = [x for x, _ in pts]
    ys = [y for _, y in pts]
    from khordegir.history import stage_math as M
    fr = MP.MapFrame(s["map"])
    vp = M.viewport(1920, 1080, fr.width, fr.height, "cover")
    want = M.clamp_camera({"x": (min(xs) + max(xs)) / 2, "y": (min(ys) + max(ys)) / 2, "zoom": 2.0}, vp)
    assert abs(seg["to"]["x"] - want["x"]) < 1e-12 and abs(seg["to"]["y"] - want["y"]) < 1e-12
    from khordegir.history import choreo as CH
    hooks = MP.battle_hooks(p["battle"])
    assert CH.choreography_issues(s["camera"], s, 8.0, None, None, None, **hooks) == []
    assert any("unknown target" in m for _, m in CH.choreography_issues(s["camera"], s, 8.0))  # without the hooks


def test_map_labels_avoid_unit_tokens_and_the_phase_card():
    from khordegir.history import map_plan as MP
    s = _map_slide()
    s["features"] = [{"id": "site.x", "kind": "city", "label": "A long city label here", "certainty": "low",
                      "geometry": {"type": "point", "coordinates": [43.0, 33.0]}}]
    bare = dict(s)
    for k in ("units", "sides", "events", "phases", "unit_pack"):
        bare.pop(k)
    p0 = MP.plan(bare, 1920, 1080)
    p1 = MP.plan(s, 1920, 1080)
    assert p0["battle"] is None and p0["phase_box"] is None
    assert p1["phase_box"] == list(B.phase_box(p1["battle"]["phases"], 1920))
    lab = p1["labels"][0]
    from khordegir.history import labels as L
    fr = MP.MapFrame(s["map"])
    tokens = MP.unit_obstacles(s, fr, p1["battle"], p1["cameras"], MP.M.viewport(1920, 1080, fr.width, fr.height, "cover"))
    if lab["placed"]:
        box = (lab["x"], lab["y"], lab["w"], lab["h"])
        assert not any(L._hit(box, o[0]) for o in tokens)
    assert len(tokens) == 3 + 2  # 3 units at rest + 2 move ends


def test_source_coverage_counts_figures_states_and_engagements():
    from khordegir.history.coverage import source_coverage
    doc = yaml.safe_load((EXAMPLE / "video.yaml").read_text(encoding="utf-8"))
    cov = source_coverage(doc, [(1, doc["slides"][0])])
    colls = {}
    for c in cov["claims"]:
        colls[c["collection"]] = colls.get(c["collection"], 0) + 1
    assert colls["phases"] == 5 and colls["events"] == 13 and colls["casualties"] == 3 and colls["strength"] == 3
    assert cov["summary"]["covered"] and cov["summary"]["unused_sources"] == []
    assert all(c["status"] == "sourced" for c in cov["claims"])


# ------------------------------------------------------------------------------------------- example
def test_example_lints_clean_and_every_claim_is_sourced(tmp_path):
    from khordegir.lint import lint_video
    shutil.copytree(EXAMPLE, tmp_path / "p")
    out = lint_video(tmp_path / "p")
    errs = [m for _, lvl, m in out if lvl == "ERROR"]
    warns = [m for _, lvl, m in out if lvl == "WARN"]
    # the generic pacing rule, and (Phase 2.4 framing lint, HANDOFF open item) the unit tokens this 16:9 camera leaves
    # under the phase card / cartouche / sides key or cut at the edge — reported, not yet re-framed (that changes the render)
    framing = [m for m in warns if "unit token(s) hidden where the camera rests" in m]
    assert errs == [] and len(framing) == 1 and all("opening (first 60 s)" in m for m in warns if m not in framing), out
    doc = yaml.safe_load((EXAMPLE / "video.yaml").read_text(encoding="utf-8"))
    s = doc["slides"][0]
    assert all(u.get("placement", "schematic") == "schematic" for u in s["units"])  # positions are never claimed
    disputed = {e["id"] for e in s["events"] if e.get("certainty") == "disputed"}
    assert {"ev.s.darius", "ev.e.charge"} <= disputed                                # Arrian vs the Astronomical Diary
    for e in s["events"]:
        if e["action"] == "unit_strength":
            fig = e.get("casualties") or e.get("strength")
            assert fig["certainty"] != "high" and fig.get("label")                    # never an exact count


# ------------------------------------------------------------------------------------------- Python ↔ JS parity
def _node(js: str):
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=90)
    assert out.returncode == 0, out.stderr[-3000:]
    return json.loads(out.stdout)


def _harness(body: str) -> str:
    files = json.dumps([str(STAGE / f) for f in ("history-contract.js", "history-geodata.js", "history-core.js",
                                                  "history-carto.js", "history-units.js")])
    return ("const vm=require('vm'),fs=require('fs');"
            "const sb={console,Math,JSON,Object,Array,Number,String,Error,URL,Promise};sb.window=sb;"
            "sb.Stage={fx:{rngFor:()=>()=>0}};vm.createContext(sb);"
            f"for(const f of {files}) vm.runInContext(fs.readFileSync(f,'utf8'),sb,{{filename:f}});"
            "const H=sb.Stage.history,BB=H.units.battle;" + body)


def _close_tree(a, b, tol=TOL, path="$"):
    if isinstance(a, dict):
        assert isinstance(b, dict) and sorted(a) == sorted(b), (path, sorted(a), sorted(b) if isinstance(b, dict) else b)
        for k in a:
            _close_tree(a[k], b[k], tol, f"{path}.{k}")
    elif isinstance(a, (list, tuple)):
        assert isinstance(b, list) and len(a) == len(b), (path, a, b)
        for i, (x, y) in enumerate(zip(a, b)):
            _close_tree(x, y, tol, f"{path}[{i}]")
    elif isinstance(a, float) or isinstance(b, float):
        assert abs(float(a) - float(b)) <= tol, (path, a, b)
    else:
        assert a == b, (path, a, b)


def _scenes():
    ex = yaml.safe_load((EXAMPLE / "video.yaml").read_text(encoding="utf-8"))["slides"][0]
    from khordegir.history.projection import MapFrame
    fr = MapFrame(ex["map"])
    return [(_scene(), ASPECT), (ex, fr.width / fr.height)]


@needs_node
def test_battle_plan_and_reading_parity():
    cases = _scenes()
    times = [0, 0.5, 0.7, 1.33, 2.5, 3.1, 4.2, 5.3, 8.4, 10.7, 12.9, 16.6, 19.95, 21.1, 23.7, 25.9, 27.3, 30.1, 33.0, 34.5, 40]
    js = _harness(f"const cases={json.dumps(cases)},T={json.dumps(times)};"
                  "console.log(JSON.stringify(cases.map(([s,a])=>{const bp=BB.plan(s,a);"
                  "return {plan:{order:bp.order,end:bp.end,phases:bp.phases,engagements:bp.engagements,sides:bp.sides,"
                  "units:Object.fromEntries(bp.order.map(id=>[id,{versions:bp.units[id].versions,states:bp.units[id].states,max:bp.units[id].max_blocks,"
                  "moves:bp.units[id].moves.map(m=>({t0:m.t0,t1:m.t1,mode:m.mode,turn:m.turn,total:m.geo.total}))}]))},"
                  "at:T.map(t=>({u:Object.fromEntries(bp.order.map(id=>[id,BB.unitAt(bp.units[id],t,a)])),"
                  "e:bp.engagements.map(e=>BB.engageAt(e,t)),p:BB.phaseAt(bp.phases,t),pos:BB.positionsAt(bp,t)})),"
                  "box:BB.phaseBox(bp.phases,1920)}})));")
    out = _node(js)
    for (s, a), got in zip(cases, out):
        bp = B.plan(s, a)
        want = {"order": bp["order"], "end": bp["end"], "phases": bp["phases"], "engagements": bp["engagements"], "sides": bp["sides"],
                "units": {uid: {"versions": bp["units"][uid]["versions"], "states": bp["units"][uid]["states"],
                                "max": bp["units"][uid]["max_blocks"],
                                "moves": [{"t0": m["t0"], "t1": m["t1"], "mode": m["mode"], "turn": m["turn"], "total": m["geo"]["total"]}
                                          for m in bp["units"][uid]["moves"]]} for uid in bp["order"]}}
        assert json.loads(json.dumps(want)) == got["plan"]  # bit-identical (no libm in the plan)
        for t, g in zip(times, got["at"]):
            w = {"u": {uid: B.unit_at(bp["units"][uid], t, a) for uid in bp["order"]},
                 "e": [B.engage_at(e, t) for e in bp["engagements"]], "p": B.phase_at(bp["phases"], t),
                 "pos": B.positions_at(bp, t)}
            _close_tree(json.loads(json.dumps(w)), g)  # ≤ 1e-12 (cos / sin of non-right angles, eases)
        box = B.phase_box(bp["phases"], 1920)
        assert (list(box) if box else None) == got["box"]


@needs_node
def test_token_box_and_map_plan_parity():
    from khordegir.history import map_plan as MP
    ex = yaml.safe_load((EXAMPLE / "video.yaml").read_text(encoding="utf-8"))["slides"][0]
    units_ex = yaml.safe_load((ROOT / "examples" / "history-units-formations" / "video.yaml").read_text(encoding="utf-8"))["slides"][1]
    slides = [ex, units_ex, _map_slide()]
    js = _harness(f"const S={json.dumps(slides)};"
                  "console.log(JSON.stringify(S.map(s=>{const p=H.carto.plan(s,1920,1080);"
                  "return {labels:p.labels,phase_box:p.phase_box,track:p.track,"
                  "tok:H.units.plan(s,p._frame.width/p._frame.height).map(it=>BB.tokenBox(it,p.battle?p.battle.units[it.id].versions:null,p.battle?p.battle.units[it.id].states.length>0:false))}})));")
    out = _node(js)
    for s, got in zip(slides, out):
        p = MP.plan(s, 1920, 1080)
        assert json.loads(json.dumps(p["labels"])) == got["labels"]
        assert (p["phase_box"] or None) == got["phase_box"]
        _close_tree(json.loads(json.dumps(p["track"])), got["track"], 1e-9)
        fr = MP.MapFrame(s["map"])
        items = U.plan(s, fr.width / fr.height)
        toks = [B.token_box(it, p["battle"]["units"][it["id"]]["versions"] if p["battle"] else None,
                            bool(p["battle"]["units"][it["id"]]["states"]) if p["battle"] else False) for it in items]
        assert json.loads(json.dumps(toks)) == got["tok"]


# ------------------------------------------------------------------------------------------- real stage
def _load_stage(page, slide, theme):
    page.route(re.compile(r"^https?://"), lambda r: r.abort())
    page.goto((STAGE / "stage.html").as_uri() + "?format=16:9", wait_until="load")
    page.evaluate("async ([s, th]) => await Stage.load(s, {theme: th, format: '16:9', fps: 30})", [slide, theme])


def test_real_stage_draws_the_battle_as_a_pure_function_of_time():
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    proj = load_project(EXAMPLE, auto_lipsync=False, fps=30)
    slide = _prepare_stage_slide(proj["slides"][0], "16:9", fps=30)
    times = [4.0, 12.0, 20.6, 26.0, 35.0]
    try:
        with pw.sync_playwright() as p:
            from khordegir.browser import launch_chromium
            b = launch_chromium(p)
            page = b.new_page(viewport={"width": 1920, "height": 1080})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            _load_stage(page, slide, proj["theme"])
            snap = "() => document.querySelector('#stage svg[data-svg=\"routes\"]').innerHTML"
            got = []
            doms = {}
            for t in times + [12.0, 4.0]:   # revisit: the DOM must not remember earlier seeks
                page.evaluate("t => Stage.seek(t)", t)
                st = page.evaluate("() => Stage._historyBattle")
                dom = page.evaluate(snap)
                if t in doms:
                    assert doms[t] == dom, t
                doms[t] = dom
                got.append((t, st))
            layers = page.evaluate("() => Array.from(document.querySelectorAll('#stage svg[data-svg=\"routes\"] g[data-layer]')).map(g => g.getAttribute('data-layer'))")
            card = page.evaluate("() => !!document.querySelector('#stage [data-phases]')")
            err = page.evaluate("() => document.body.innerText.includes('history_map:')")
            b.close()
    except Exception as exc:
        if "Executable doesn't exist" in str(exc) or "playwright install" in str(exc):
            pytest.skip("Playwright Chromium not installed")
        raise
    assert not err and card and layers.index("units") == layers.index("labels") - 1
    s = yaml.safe_load((EXAMPLE / "video.yaml").read_text(encoding="utf-8"))["slides"][0]
    from khordegir.history.projection import MapFrame
    fr = MapFrame(s["map"])
    a = fr.width / fr.height
    bp = B.plan(s, a)
    for t, st in got:
        for uid, js in st["units"].items():
            py = B.unit_at(bp["units"][uid], t, a)
            assert abs(js["u"] - py["u"]) < 1e-9 and abs(js["v"] - py["v"]) < 1e-9 and js["state"] == py["state"], (t, uid)
        assert [round(x, 9) for x in st["phases"]] == [round(x, 9) for x in B.phase_at(bp["phases"], t)]
        assert [round(e["p"], 9) for e in st["engagements"]] == [round(B.engage_at(e, t)["p"], 9) for e in bp["engagements"]]
    assert [e for e in errors if "net::ERR" not in e and "Failed to load resource" not in e] == []


def test_real_stage_keeps_the_sides_key_inside_the_frame_with_a_tall_legend():
    """3.1 open item: a tall legend pushed the sides key (stacked above it) off the top of the frame."""
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    proj = load_project(ROOT / "examples" / "history-units-formations", auto_lipsync=False, fps=30)
    s = copy.deepcopy(proj["slides"][1])
    s["legend"] = {"show": True, "title": "Legend", "position": "top_right"}
    feats = list(s["features"])
    for i, k in enumerate(["city", "capital", "port", "fortress", "river", "lake", "trade_route", "road", "empire", "province",
                           "mountain", "desert", "forest", "military_route"]):
        g = {"type": "point", "coordinates": [43.1 + i * 0.03, 36.3]} if k in ("city", "capital", "port", "fortress", "mountain") else \
            {"type": "line", "coordinates": [[43.1, 36.3 + i * 0.01], [43.2, 36.31 + i * 0.01]]} if k in ("river", "trade_route", "road", "military_route") else \
            {"type": "polygon", "coordinates": [[[43.1, 36.3], [43.12, 36.3], [43.12, 36.32], [43.1, 36.3]]]}
        feats.append({"id": f"f.{i}", "kind": k, "certainty": "low", "geometry": g})
    s["features"] = feats
    s["layers"] = ["water", "land", "terrain", "desert", "forest", "lakes", "rivers", "territories", "roads", "routes",
                   "symbols", "labels", "legend"]
    slide = _prepare_stage_slide(s, "16:9", fps=30)
    try:
        with pw.sync_playwright() as p:
            from khordegir.browser import launch_chromium
            b = launch_chromium(p)
            page = b.new_page(viewport={"width": 1920, "height": 1080})
            _load_stage(page, slide, proj["theme"])
            page.evaluate("t => Stage.seek(t)", 8.0)
            got = page.evaluate("""() => { const k = document.querySelector('#stage [data-units-key]').getBoundingClientRect();
              return [k.left, k.top, k.right, k.bottom]; }""")
            b.close()
    except Exception as exc:
        if "Executable doesn't exist" in str(exc) or "playwright install" in str(exc):
            pytest.skip("Playwright Chromium not installed")
        raise
    assert got[0] >= 23 and got[1] >= 23 and got[2] <= 1920 - 23 and got[3] <= 1080 - 23, got


def test_real_stage_draws_a_battle_with_an_animated_route_and_changing_territories():
    """3.2 on the merged 2.2 + 2.3 + 3.1 stack: a battle (moves, states, engagements, phases) in a scene that also
    animates a route and changes territories — all want the per-frame <svg>; everything must draw (territories <
    routes < units directly under labels), the shared `to` key must not trip either lint, and the frame must stay a
    pure function of t (revisited seeks give the same DOM)."""
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    route_proj = load_project(ROOT / "examples" / "history-route-campaign", auto_lipsync=False, fps=30)
    battle = load_project(EXAMPLE, auto_lipsync=False, fps=30)["slides"][0]
    slide = copy.deepcopy(route_proj["slides"][0])
    for k in ("unit_pack", "sides", "units", "phases"):
        slide[k] = copy.deepcopy(battle[k])
    slide["events"] = list(slide.get("events") or []) + [copy.deepcopy(e) for e in battle["events"]
                                                         if e.get("action") in B.BATTLE_ACTIONS]
    from khordegir.history import territories as T
    terr_slide = yaml.safe_load((ROOT / "examples" / "history-territories" / "video.yaml").read_text(encoding="utf-8"))["slides"][0]
    layers = list(slide["layers"])
    layers.insert(layers.index("graticule") + 1, "territories")
    slide["layers"] = layers
    slide["polities"] = copy.deepcopy(terr_slide["polities"])
    states = [f for f in terr_slide["features"] if f.get("polity")]
    slide["features"] = list(slide["features"]) + copy.deepcopy(states)
    slide["events"] += copy.deepcopy([e for e in terr_slide["events"] if e["action"] in T.ACTIONS])
    from khordegir.history.validate import SceneContext
    scene = {k: slide[k] for k in ("events", "units", "sides", "phases")}
    assert not [m for _, _, m in B.battle_issues(scene, SceneContext()) if "only used by" in m]
    assert not [m for _, _, m in T.territory_issues({"events": slide["events"]}) if "only used by" in m]
    slide = _prepare_stage_slide(slide, "16:9", fps=30)
    js = """() => {
      const top = document.querySelector('#stage svg[data-svg="routes"]');
      const order = top ? Array.from(top.querySelectorAll('g[data-layer]')).map(g => g.getAttribute('data-layer')) : [];
      return { order, units: document.querySelectorAll('#stage [data-unit]').length,
               routes: (Stage._historyRoutes || []).map(r => [r.id, r.p]),
               battle: Stage._historyBattle || null,
               states: document.querySelectorAll('#stage [data-state]').length,
               html: document.querySelector('#stage').innerHTML.length,
               err: document.body.innerText.includes('history_map:') };
    }"""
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
            seen = {}
            for t in (14.0, 19.0, 4.0, 14.0, 19.0):
                page.evaluate("t => Stage.seek(t)", t)
                got = page.evaluate(js)
                got["dom"] = page.evaluate("() => document.querySelector('#stage').innerHTML")
                if t in seen:
                    assert got["dom"] == seen[t]["dom"], f"DOM at {t}s depends on earlier seeks"
                seen[t] = got
            b.close()
    except Exception as exc:
        if "Executable doesn't exist" in str(exc) or "playwright install" in str(exc):
            pytest.skip("Playwright Chromium not installed")
        raise
    got = seen[14.0]
    assert not got["err"] and got["units"] >= len(battle["units"])
    assert got["routes"] and 0 < got["routes"][0][1] < 1   # the route is mid-draw at 14 s
    moved = {e["target"] for e in battle["events"] if e.get("action") == B.MOVE}
    assert got["battle"] and moved <= set(got["battle"]["units"]) <= {u["id"] for u in battle["units"]}
    assert seen[19.0]["battle"]["engagements"]              # the charge is on at 19 s
    assert got["states"] == len(states)
    o = got["order"]
    assert "territories" in o and "routes" in o and "units" in o and "labels" in o
    assert o.index("territories") < o.index("routes") < o.index("units") == o.index("labels") - 1
    assert [e for e in errors if "net::ERR" not in e and "Failed to load resource" not in e] == []


# ------------------------------------------------------------------------------------------- Phase 2.4: engagement labels
@needs_node
def test_engagement_label_slots_parity():
    from khordegir.history import map_plan as MP
    ex = yaml.safe_load((EXAMPLE / "video.yaml").read_text(encoding="utf-8"))["slides"][0]
    slides = [ex, _map_slide()]
    sizes = [(1920, 1080), (1080, 1920)]
    js = _harness(f"const S={json.dumps(slides)},Z={json.dumps(sizes)};"
                  "console.log(JSON.stringify(S.map(s=>Z.map(([w,h])=>H.carto.plan(s,w,h).engage_labels))));")
    out = _node(js)
    for s, got in zip(slides, out):
        for (w, h), g in zip(sizes, got):
            assert json.loads(json.dumps(MP.plan(s, w, h)["engage_labels"])) == g, (w, h)


def test_engagement_labels_avoid_unit_tokens_in_the_battle_example():
    """Round 2 open item: "The hardest cavalry fight" sat on the "Mazaeus" token (~31–33 s)."""
    from khordegir.history import map_plan as MP
    ex = yaml.safe_load((EXAMPLE / "video.yaml").read_text(encoding="utf-8"))["slides"][0]
    p = MP.plan(ex, 1920, 1080)
    slots = p["engage_labels"]
    assert set(slots) == {e["id"] for e in p["battle"]["engagements"] if e["label"]}
    assert slots["ev.e.return"] != [22.0, 0.0]
    assert slots["ev.e.charge"] == [22.0, 0.0]   # a label that was free keeps the 3.2 place


def test_real_stage_engagement_label_clears_the_mazaeus_token():
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    from khordegir.browser import launch_chromium
    proj = load_project(EXAMPLE, auto_lipsync=False, fps=30)
    slide = _prepare_stage_slide(proj["slides"][0], "16:9", fps=30)
    with pw.sync_playwright() as p:
        b = launch_chromium(p)
        page = b.new_page(viewport={"width": 1920, "height": 1080})
        _load_stage(page, slide, proj["theme"])
        for t in (31.6, 32.0, 32.6, 33.0):
            page.evaluate("t => Stage.seek(t)", t)
            r = page.evaluate("""() => {
              const box = (e) => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; };
              const lab = Array.from(document.querySelectorAll('[data-engage="ev.e.return"] text'))[0];
              const tok = document.querySelector('[data-unit-symbol="u.per.right"]');
              return {lab: box(lab), tok: box(tok), o: +lab.getAttribute('opacity')}; }""")
            la, tk = r["lab"], r["tok"]
            assert r["o"] > 0.5
            assert la[0] >= tk[2] or la[2] <= tk[0] or la[1] >= tk[3] or la[3] <= tk[1], (t, la, tk)
        b.close()
