"""Phase 4.2 — historical networks (trade / migration): hubs, links, flows (history/network.py ↔ stage/history-network.js).

Python is the reference; the Stage twin is run in node and compared bit for bit (geometry, timing, flow marks, emphasis,
pulses, legend, labels and the whole map plan use only + − × ÷, sqrt and fmod). A Playwright test checks the real
stage.html draws what Python plans.
"""
from __future__ import annotations

import copy
import json
import math
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from khordegir.history import contract as C
from khordegir.history import map_plan as MP
from khordegir.history import network as NW
from khordegir.history import routes as R
from khordegir.history.projection import MapFrame
from khordegir.history.validate import SceneContext, validate_scene

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "khordegir" / "stage"
EX = ROOT / "examples" / "history-trade-network"
LAYERS = ROOT / "examples" / "history-map-layers"
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")

MAP = {"projection": "natural_earth", "bounds": [26, 22, 52, 38]}


def _toy():
    return {
        "map": dict(MAP),
        "features": [
            {"id": "site.a", "kind": "port", "label": "Alpha", "certainty": "low", "geometry": {"type": "point", "coordinates": [30, 31]}},
            {"id": "site.b", "kind": "city", "label": "Beta", "certainty": "low", "geometry": {"type": "point", "coordinates": [35.4, 30.3]}},
            {"id": "site.c", "kind": "city", "label": "Gamma", "certainty": "low", "geometry": {"type": "point", "coordinates": [38.3, 34.5]}},
            {"id": "site.d", "kind": "annotation", "label": "Delta", "geometry": {"type": "point", "coordinates": [44, 30]}},
        ],
        "hubs": [{"id": "hub.a", "site": "site.a", "importance": "major", "certainty": "low", "note": "toy"},
                 {"id": "hub.b", "site": "site.b", "importance": "secondary", "certainty": "low", "note": "toy"},
                 {"id": "hub.c", "site": "site.c", "importance": "minor", "certainty": "low", "note": "toy", "kind": "gateway"},
                 {"id": "hub.d", "site": "site.d", "importance": "minor", "certainty": "low", "note": "toy"}],
        "links": [
            {"id": "link.ab", "from": "hub.a", "to": "hub.b", "certainty": "low", "note": "n", "direction": "both", "curve": 0.2,
             "date": "c. 50 CE", "label": "Road", "volume": {"rank": "major", "certainty": "low", "basis": "editorial", "note": "n"}},
            {"id": "link.bc", "from": "hub.b", "to": "hub.c", "certainty": "disputed", "note": "n", "via": [[37, 32]], "date": "20 BCE"},
            {"id": "link.cd", "from": "hub.c", "to": "hub.d", "certainty": "low", "note": "n", "direction": "unknown", "kind": "migration",
             "groups": ["toy people"]},
            {"id": "link.bd", "from": "hub.d", "to": "hub.b", "certainty": "low", "note": "n", "direction": "reverse",
             "volume": {"rank": "minor", "certainty": "low", "basis": "modern_estimate"}},
        ],
        "events": [{"id": "ev.r", "action": "reveal", "at_s": 0, "duration_s": 0.8},
                   {"id": "ev.n", "action": "reveal_network", "at_s": 1, "duration_s": 1.5, "order": "date", "stagger_s": 0.5},
                   {"id": "ev.h", "action": "highlight_path", "path": ["hub.a", "hub.b", "hub.c"], "at_s": 6, "duration_s": 2}],
        "legend": {"title": "Toy"},
    }


def _scene(s):
    sc = {k: copy.deepcopy(v) for k, v in s.items() if k in C.SCENE_TOP_KEYS}
    sc["id"] = "scene.toy"
    return sc


def _example_slide():
    return yaml.safe_load((EX / "video.yaml").read_text(encoding="utf-8"))["slides"][0]


def _net(s):
    f = MapFrame(s["map"])
    return NW.plan(s, f, f.width, f.height), f


def _errors(issues, level="ERROR"):
    return [(p, m) for lv, p, m in issues if lv == level]


# ------------------------------------------------------------------------------------------- geometry
def test_link_geometry_straight_via_and_curve():
    f = MapFrame(MAP)
    a, b = (0.2, 0.5), (0.8, 0.5)
    straight = NW.link_points({}, a, b, f, 1000.0, 500.0)
    assert straight == [[200.0, 250.0], [800.0, 250.0]]
    via = NW.link_points({"via": [[39, 30]]}, a, b, f, 1000.0, 500.0)
    assert len(via) == 3 and via[0] == [200.0, 250.0] and via[-1] == [800.0, 250.0]
    u, v = f.to_unit(39, 30)
    assert via[1] == [u * 1000.0, v * 500.0]
    cur = NW.link_points({"curve": 0.25}, a, b, f, 1000.0, 500.0)
    assert len(cur) == NW.CURVE_STEPS + 1 and cur[0] == [200.0, 250.0] and cur[-1] == [800.0, 250.0]
    # bends to the left of from → to (y down: left of eastward is north = smaller y); apex half the control offset
    mid = cur[NW.CURVE_STEPS // 2]
    assert mid[0] == pytest.approx(500.0) and mid[1] == pytest.approx(250.0 - 0.25 * 600.0 / 2)
    neg = NW.link_points({"curve": -0.25}, a, b, f, 1000.0, 500.0)
    assert neg[NW.CURVE_STEPS // 2][1] > 250.0


def test_plan_measures_links_with_the_route_arc_length_code():
    net, f = _net(_toy())
    ab = next(l for l in net["links"] if l["id"] == "link.ab")
    pts = NW.link_points(_toy()["links"][0], [net["hubs"][0]["u"], net["hubs"][0]["v"]],
                         [net["hubs"][1]["u"], net["hubs"][1]["v"]], f, f.width, f.height)
    assert ab["geo"] == R.measure([pts])
    assert ab["n"] == max(1, math.floor(ab["geo"]["total"] / NW.SPACING["major"]))
    assert ab["sp"] * ab["n"] == pytest.approx(ab["geo"]["total"])
    assert ab["width"] == NW.WIDTH_PX["major"] and ab["color"] == "atlasRust"
    cd = next(l for l in net["links"] if l["id"] == "link.cd")
    assert cd["kind"] == "migration" and cd["color"] == "atlasSea" and cd["rank"] == "unknown" and cd["flow"] is False


# ------------------------------------------------------------------------------------------- timing
def test_reveal_order_by_date_listed_and_place_override():
    s = _toy()
    net, _ = _net(s)
    win = {l["id"]: l["win"]["t0"] for l in net["links"]}
    # by date: link.bc (20 BCE) first, link.ab (c. 50 CE) second, undated links after in data order
    assert win == {"link.bc": 1.0, "link.ab": 1.5, "link.cd": 2.0, "link.bd": 2.5}
    s["events"][1]["order"] = "listed"
    net, _ = _net(s)
    assert {l["id"]: l["win"]["t0"] for l in net["links"]} == {"link.ab": 1.0, "link.bc": 1.5, "link.cd": 2.0, "link.bd": 2.5}
    s["events"][1]["targets"] = ["link.cd", "hub.a", "link.ab"]
    s["events"].append({"id": "ev.p", "action": "place", "target": "link.bd", "at_s": 9, "duration_s": 0.5})
    net, _ = _net(s)
    w = {l["id"]: l["win"] for l in net["links"]}
    assert w["link.cd"]["t0"] == 1.0 and w["link.ab"]["t0"] == 2.0
    assert w["link.bc"]["t0"] == 0.8 and w["link.bc"]["dur"] == NW.DEFAULT_DRAW_S   # never revealed: with the map
    assert w["link.bd"]["t0"] == 9 and w["link.bd"]["dur"] == 0.5                   # explicit place wins
    hubs = {h["id"]: h["t"] for h in net["hubs"]}
    assert hubs["hub.a"] == 1.5           # targeted hub: its slot in the sequence
    assert hubs["hub.c"] == 1.0           # from-hub of link.cd as it leaves


def test_hub_times_follow_their_first_link():
    net, _ = _net(_toy())
    t = {h["id"]: h["t"] for h in net["hubs"]}
    # link.bc 1.0–2.5 (b leaves at 1.0, c arrives 2.5); link.ab 1.5–3.0 (a leaves 1.5); link.cd leaves c at 2.0
    assert t == {"hub.a": 1.5, "hub.b": 1.0, "hub.c": 2.0, "hub.d": 2.5}
    assert [h["pulse"] for h in net["hubs"]] == [True, False, False, False]


# ------------------------------------------------------------------------------------------- flows, pulses, emphasis
def test_flow_marks_are_a_pure_function_of_time():
    net, _ = _net(_toy())
    ab = next(l for l in net["links"] if l["id"] == "link.ab")
    assert all(p[6] == 0 for p in NW.particles(ab, 1.0))                  # before the link starts
    full = NW.particles(ab, 5.0)
    assert len(full) == 2 * ab["n"]                                        # both: two streams
    assert {p[0] for p in full} == {1.0, -1.0}
    a = NW.particles(ab, 5.0)
    b = NW.particles(ab, 5.0 + 1.0 / 30)
    assert a == full                                                       # same t → same marks
    for p, q in zip(a[:ab["n"]], b[:ab["n"]]):                             # forward stream moves FLOW_SPEED px/s
        d = (q[1] - p[1]) % ab["geo"]["total"]
        assert d == pytest.approx(NW.FLOW_SPEED / 30, abs=1e-9)
    mid = NW.particles(ab, 2.0)                                            # mid-draw: nothing past the drawn arc
    drawn = NW.drawn(ab, 2.0)
    assert 0 < drawn < ab["geo"]["total"]
    assert all(p[6] == 0 for p in mid if p[1] > drawn)
    for p in full:                                                         # fade at the link ends
        assert p[6] <= min(1.0, p[1] / NW.FLOW_FADE_PX + 1e-12, (ab["geo"]["total"] - p[1]) / NW.FLOW_FADE_PX + 1e-12)
    cd = next(l for l in net["links"] if l["id"] == "link.cd")
    assert NW.particles(cd, 5.0) == []                                     # direction unknown: no flow marks
    bd = next(l for l in net["links"] if l["id"] == "link.bd")
    rev = NW.particles(bd, 5.0)
    assert {p[0] for p in rev} == {-1.0}                                   # reverse: against from → to


def test_pulses_and_highlight_emphasis():
    net, _ = _net(_toy())
    a = net["hubs"][0]
    assert NW.hub_state(a, a["t"] - 0.1) == [0.0, a["r"], 0.0]
    s0 = NW.hub_state(a, a["t"] + 1.0)
    s1 = NW.hub_state(a, a["t"] + 1.0 + NW.PULSE_PERIOD_S)
    assert s0 == pytest.approx(s1)                                         # periodic
    assert NW.hub_state(net["hubs"][1], 9.0)[2] == 0.0                     # secondary hubs do not pulse (pulse: major)
    hl = net["highlights"][0]
    assert hl["links"] == ["link.ab", "link.bc"] and hl["hubs"] == ["hub.a", "hub.b", "hub.c"]
    assert NW.level(hl, 5.9) == 0 and NW.level(hl, 6.25) == pytest.approx(0.5) and NW.level(hl, 7) == 1
    assert NW.level(hl, 8.25) == pytest.approx(0.5) and NW.level(hl, 9) == 0
    em = NW.emphasis(net, 7.0)
    assert em["links"]["link.ab"] == [1.0, 1.0] and em["links"]["link.cd"] == [0.0, pytest.approx(NW.DIM_OPACITY)]
    assert em["hubs"]["hub.d"] == pytest.approx(NW.DIM_OPACITY) and em["hubs"]["hub.a"] == 1.0
    assert NW.emphasis(net, 3.0)["links"]["link.cd"] == [0.0, 1.0]


# ------------------------------------------------------------------------------------------- legend, labels, plan
def test_legend_rows_and_labels_in_the_map_plan():
    s = _toy()
    p = MP.plan(s, 1920, 1080)
    keys = [r["key"] for r in p["legend"]["rows"]]
    for k in ("net_trade", "net_migration", "net_flow", "net_width", "net_unknown", "net_uncertain", "net_undirected",
              "net_hub", "net_schematic"):
        assert k in keys
    width = next(r for r in p["legend"]["rows"] if r["key"] == "net_width")
    assert "editorial" in width["text"]                                    # an editorial rank says so
    assert any(q["id"] == "link.ab" for q in p["labels"])                  # link label through the 2.1 placer
    assert p["network"] is not None and len(p["network"]["links"]) == 4
    s["network"] = {"flow": False, "paths": "approximate"}
    keys = [r["key"] for r in MP.plan(s, 1920, 1080)["legend"]["rows"]]
    assert "net_flow" not in keys and "net_undirected" not in keys and "net_schematic" not in keys


def test_scenes_without_a_network_plan_exactly_as_before():
    s = yaml.safe_load((LAYERS / "video.yaml").read_text(encoding="utf-8"))["slides"][0]
    p = MP.plan(s, 1920, 1080)
    assert p["network"] is None
    assert not any(r["key"].startswith("net_") for r in p["legend"]["rows"])
    assert NW.legend_rows(s) == [] and NW.network_issues(s) == []


def test_hub_rings_keep_labels_off_them():
    p = MP.plan(_example_slide(), 1920, 1080)
    net = p["network"]
    cam = p["cameras"][0]
    from khordegir.history import stage_math as M
    f = MapFrame(_example_slide()["map"])
    vp = M.viewport(1920, 1080, f.width, f.height, "cover")
    for lab in p["labels"]:
        if not lab["placed"]:
            continue
        for h in net["hubs"]:
            x, y = M.to_viewport(h["u"], h["v"], cam, vp)
            r = h["r"] + 2
            assert not (lab["x"] < x + r and x - r < lab["x"] + lab["w"] and lab["y"] < y + r and y - r < lab["y"] + lab["h"]), (lab["id"], h["id"])


# ------------------------------------------------------------------------------------------- validation
def test_toy_scene_validates_clean():
    out = validate_scene(_scene(_toy()))
    assert _errors(out) == []


@pytest.mark.parametrize("mutate,needle", [
    (lambda s: s["hubs"][0].__setitem__("site", "site.nowhere"), "is not a place or point feature"),
    (lambda s: s["hubs"][1].__setitem__("site", "site.a"), "already the site of hub"),
    (lambda s: s["hubs"][0].__setitem__("importance", "huge"), "invalid importance"),
    (lambda s: s["hubs"][0].__setitem__("kind", "harbour"), "invalid hub kind"),
    (lambda s: s["links"][0].__setitem__("to", "hub.zz"), "is not a declared hub id"),
    (lambda s: s["links"][0].__setitem__("to", "hub.a"), "two different hubs"),
    (lambda s: s["links"][0].__setitem__("direction", "sideways"), "invalid direction"),
    (lambda s: s["links"][0].__setitem__("goods", []), "goods must be a non-empty list"),
    (lambda s: s["links"][1].__setitem__("curve", 0.2), "either via points or curve"),
    (lambda s: s["links"][0].__setitem__("curve", 2), "curve must be a bend"),
    (lambda s: s["links"][1].__setitem__("via", [[500, 2]]), "via[0]"),
    (lambda s: s["links"][0]["volume"].__setitem__("rank", "enormous"), "invalid rank"),
    (lambda s: s["links"][0]["volume"].pop("certainty"), "volume needs its own certainty"),
    (lambda s: s["links"][0]["volume"].__setitem__("value", 1200), "write a sourced figure as text in label"),
    (lambda s: s["links"][0].__setitem__("volume", {"rank": "major", "certainty": "high"}), "without its own source_refs"),
    (lambda s: s["links"][0]["volume"].__setitem__("label", "1,200 camels a year"), "a figure in a volume label"),
    (lambda s: s["links"][0].__setitem__("volume", "major"), "volume must be a mapping"),
    (lambda s: s["events"][2].__setitem__("path", ["hub.a", "hub.d"]), "no link joins"),
    (lambda s: s["events"][2].__setitem__("path", ["hub.a"]), "at least two hub ids"),
    (lambda s: s["events"][1].__setitem__("order", "random"), "invalid order"),
    (lambda s: s["events"][1].__setitem__("targets", ["link.zz"]), "is not a hub or link"),
    (lambda s: s["events"][2].update({"targets": ["hub.a"]}), "highlight_path targets are links"),
    (lambda s: s["events"][1].__setitem__("path", ["hub.a", "hub.b"]), "path belongs on a highlight_path"),
    (lambda s: s["events"][0].__setitem__("order", "date"), "only used by reveal_network"),
    (lambda s: s.__setitem__("network", {"kind": "trade", "speed": 2}), "unknown network key"),
    (lambda s: s.__setitem__("network", {"pulse": "always"}), "invalid pulse"),
    (lambda s: s["hubs"][0].__setitem__("certainty", "high"), "without source_refs"),
    (lambda s: s["links"][0].pop("certainty"), "missing required field 'certainty'"),
])
def test_network_validation_errors(mutate, needle):
    s = _toy()
    mutate(s)
    errs = _errors(validate_scene(_scene(s)))
    assert any(needle in m or needle in p for p, m in errs), errs


def test_network_validation_warnings_and_map_requirement():
    s = _toy()
    s["links"][1].pop("note")
    s["links"][0]["volume"].pop("note")
    s["links"][0]["goods"] = ["salt"]
    s["links"][2]["goods"] = ["salt"]
    s["links"][0]["volume"]["source_refs"] = []
    warns = [m for _, m in _errors(validate_scene(_scene(s)), "WARN")]
    assert any("uncertain link (disputed)" in m for m in warns)
    assert any("disputed link cites fewer than two sources" in m for m in warns)
    assert any("editorial volume ranking needs a note" in m for m in warns)
    assert any("goods on a migration link" in m for m in warns)
    s = _toy()
    s.pop("map")
    errs = _errors(validate_scene(_scene(s)))
    assert any("needs a map" in m for _, m in errs)


def test_network_events_pass_the_route_checks():
    """reveal_network / highlight_path take targets + stagger_s; routes.route_issues must not flag them."""
    s = _toy()
    s["events"][1]["targets"] = ["link.ab", "link.bc"]
    assert not [x for x in R.route_issues(_scene(s), MapFrame(MAP)) if "targets" in x[1] or "stagger_s" in x[1]]


def test_timing_lint_against_the_slide_length():
    s = _toy()
    f = MapFrame(MAP)
    assert NW.network_timing_issues(_scene(s), f, 10.0) == []
    msgs = [m for _, m in NW.network_timing_issues(_scene(s), f, 3.5)]
    assert any("still drawing" in m for m in msgs) and any("highlight 'ev.h'" in m for m in msgs)


def test_contract_fields_and_versions():
    # dated at the Phase 4.2 merge (after 2.3 and 3.2): hsd/1.8 = network, hubs, links, events order; engine 1.9 draws
    # them. The event key `path` was introduced at 1.7 by the 3.2 move_unit and is shared with highlight_path.
    assert C.parse_version(C.CONTRACT_VERSION) >= (1, 8, 0) and C.parse_version(C.ENGINE_VERSION) >= (1, 9, 0)
    assert "hubs" in C.SCENE_COLLECTIONS and "links" in C.SCENE_COLLECTIONS and "network" in C.SCENE_TOP_KEYS
    assert C.SCENE_COLLECTIONS["hubs"]["factual"] and C.SCENE_COLLECTIONS["links"]["factual"]
    assert {"reveal_network", "highlight_path"} <= set(C.VISUAL_ACTIONS)
    assert {"order", "path"} <= set(C.SCENE_COLLECTIONS["events"]["optional"])
    for k in (("scene", "hubs"), ("scene", "links"), ("scene", "network"), ("events", "order")):
        assert C.FIELD_SINCE[k] == (1, 8), k
    assert C.FIELD_SINCE[("events", "path")] == (1, 7)


def test_network_fields_need_contract_1_8():
    msgs = [f"{lv} {p} {m}" for lv, p, m in validate_scene(_scene(_toy()), SceneContext(contract=(1, 7, 0)))]
    for k in ("hubs", "links"):
        assert any(m.startswith(f"ERROR {k}") and "hsd/1.8" in m for m in msgs), (k, msgs)
    assert any("events[1].action 'reveal_network' needs contract hsd/1.8.0" in m for m in msgs)
    assert any("events[2].action 'highlight_path' needs contract hsd/1.8.0" in m for m in msgs)
    assert any(m.startswith("ERROR events[1].order") and "1.8" in m for m in msgs)
    assert not any(m.startswith("ERROR events[2].path") for m in msgs), msgs   # `path` exists since 1.7 (3.2)
    old = [f"{lv} {p} {m}" for lv, p, m in validate_scene(_scene(_toy()), SceneContext(contract=(1, 6, 0)))]
    assert any(m.startswith("ERROR events[2].path") and "1.7" in m for m in old)
    ok = [m for m in (f"{lv} {p} {m}" for lv, p, m in validate_scene(_scene(_toy()), SceneContext(contract=(1, 8, 0))))
          if "needs" in m and m.startswith("ERROR")]
    assert ok == []


def test_network_and_battle_events_share_path_without_errors():
    """4.2 merge (after 3.2): `path` is a battle key (move_unit: points) and a network key (highlight_path: hub ids).
    battle.SHARED_EVENT_FIELDS exempts highlight_path's `path`, network_issues exempts move_unit's `path`; the
    other battle keys stay refused on network events, and `path` stays refused on actions that take neither."""
    from khordegir.history import battle as B
    assert "path" in B.SHARED_EVENT_FIELDS["highlight_path"]
    assert not set(NW.NETWORK_EVENT_KEYS) - {"path"} & set(B.BATTLE_EVENT_FIELDS)   # only `path` is shared
    evs = [{"id": "ev.h", "action": "highlight_path", "path": ["hub.a", "hub.b"], "at_s": 1, "duration_s": 2},
           {"id": "ev.m", "action": "move_unit", "target": "u.x", "path": [[0.1, 0.1], [0.2, 0.2]], "at_s": 1, "duration_s": 2}]
    b = [(p, m) for _, p, m in B.battle_issues({"events": evs}, SceneContext()) if "only used by" in m]
    assert b == []
    n = [(p, m) for _, p, m in NW.network_issues({"events": evs}) if "only used by" in m]
    assert n == []
    bad = [{"id": "ev.h", "action": "highlight_path", "path": ["hub.a", "hub.b"], "label": "x", "at_s": 1, "duration_s": 2},
           {"id": "ev.r", "action": "reveal", "target": "x", "path": ["hub.a", "hub.b"], "at_s": 1, "duration_s": 2}]
    b = [p for _, p, m in B.battle_issues({"events": bad}, SceneContext()) if "only used by" in m]
    assert b == ["events[0].label", "events[1].path"]
    n = [p for _, p, m in NW.network_issues({"events": bad}) if "only used by" in m]
    assert n == ["events[1].path"]


# ------------------------------------------------------------------------------------------- example
def test_example_scene_validates_and_shows_uncertainty():
    s = _example_slide()
    doc = yaml.safe_load((EX / "video.yaml").read_text(encoding="utf-8"))
    sources = {x["id"] for x in doc["history"]["sources"]}
    out = validate_scene(_scene(s), SceneContext(sources=sources))
    errs = [x for x in _errors(out) if "registry" not in x[1] and "asset" not in x[1]]
    assert errs == []
    assert NW.network_issues(_scene(s), MapFrame(s["map"]), sorted(sources)) == []
    for it in s["hubs"] + s["links"]:
        assert it["certainty"] in C.CERTAINTY and it.get("source_refs"), it["id"]
        v = it.get("volume")
        if v:
            assert v["source_refs"] and v["basis"] == "ancient_source"
    assert any(l["certainty"] == "low" for l in s["links"])              # uncertain links are marked
    assert any(h["certainty"] == "disputed" for h in s["hubs"])
    net, _ = _net(s)
    ranks = {l["id"]: l["rank"] for l in net["links"]}
    assert sum(r == "unknown" for r in ranks.values()) >= 5               # volumes mostly unknown, never invented
    keys = [r["key"] for r in MP.plan(s, 1920, 1080)["legend"]["rows"]]
    assert {"net_unknown", "net_uncertain", "net_width", "net_schematic"} <= set(keys)
    assert set(MP.dropped_labels(s)) <= {"water.gulf", "water.red_sea"}   # only sea names give way; every site is labelled


def test_example_lint_gate():
    out = subprocess.run(["python3", "-m", "khordegir", "lint", str(EX)], capture_output=True, text=True, cwd=ROOT, timeout=300)
    text = out.stdout + out.stderr
    (EX / "script.md").unlink(missing_ok=True)
    assert "0 error(s)" in text, text[-2000:]
    warns = [ln for ln in text.splitlines() if " WARN " in ln]
    assert all("opening (first 60 s)" in ln or "label(s) have no free position" in ln for ln in warns), warns


# ------------------------------------------------------------------------------------------- stage twin
def test_stage_export_and_core_include():
    from khordegir.history.stage_export import stage_payload
    p = stage_payload()
    assert p["network"]["width_px"] == NW.WIDTH_PX and p["network"]["flow_speed"] == NW.FLOW_SPEED
    assert p["network"]["legend_text"] == NW.LEGEND_TEXT
    core = (STAGE / "history-core.js").read_text(encoding="utf-8")
    assert 'new URL("history-network.js", cs.src)' in core
    src = re.sub(r"/\*.*?\*/|//[^\n]*", "", (STAGE / "history-network.js").read_text(encoding="utf-8"), flags=re.S)
    assert "Math.random" not in src and "Date.now" not in src and "requestAnimationFrame" not in src
    assert "fetch(" not in src and "http" not in src


def _node(js: str):
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=90)
    assert out.returncode == 0, out.stderr[-3000:]
    return json.loads(out.stdout)


def _harness(body: str) -> str:
    files = json.dumps([str(STAGE / f) for f in ("history-contract.js", "history-geodata.js", "history-core.js",
                                                  "history-carto.js", "history-network.js")])
    return ("const vm=require('vm'),fs=require('fs');"
            "const sb={console,Math,JSON,Object,Array,Number,String,Error,URL,Promise};sb.window=sb;"
            "sb.Stage={fx:{rngFor:()=>()=>0}};vm.createContext(sb);"
            f"for(const f of {files}) vm.runInContext(fs.readFileSync(f,'utf8'),sb,{{filename:f}});"
            "const H=sb.Stage.history,Cc=H.carto,NW=H.network;" + body)


TIMES = [0, 1.0, 1.37, 2.0, 3.3, 4.25, 6.2, 7.5, 9, 14.6, 17.0, 21.3, 23.9]


@needs_node
@pytest.mark.parametrize("which,size", [("toy", (1920, 1080)), ("example", (1920, 1080)), ("example", (1080, 1920))])
def test_plan_and_frames_parity_python_vs_node(which, size):
    W, H = size
    s = _toy() if which == "toy" else _example_slide()
    js = _harness(f"const s={json.dumps(s)};const p=Cc.plan(s,{W},{H});const n=p.network;"
                  f"const fr={json.dumps(TIMES)}.map(t=>({{parts:n.links.map(l=>NW.particles(l,t)),em:NW.emphasis(n,t),"
                  "hs:n.hubs.map(h=>NW.hubState(h,t)),dr:n.links.map(l=>NW.drawn(l,t))}));"
                  "delete p._frame;delete p._vp;delete p._requests;console.log(JSON.stringify({p,fr}));")
    out = _node(js)
    p = json.loads(json.dumps(MP.plan(s, W, H)))
    n = MP.plan(s, W, H)["network"]
    fr = json.loads(json.dumps([{"parts": [NW.particles(l, t) for l in n["links"]], "em": NW.emphasis(n, t),
                                 "hs": [NW.hub_state(h, t) for h in n["hubs"]], "dr": [NW.drawn(l, t) for l in n["links"]]}
                                for t in TIMES]))
    assert out["p"] == p                      # whole map plan incl. the network, legend and labels: bit-identical
    assert out["fr"] == fr                    # flow marks, emphasis, pulses, drawn arcs: bit-identical


@needs_node
def test_date_keys_parity():
    vals = ["c. 25 BCE", "1st century CE", "c. 77 CE", "155 CE", "2nd century CE", "20 BCE/10 CE", "../50 CE", "50s CE",
            "331 BCE-10-01", 77, {"year": 3, "era": "BCE"}, "not a date", None, "0 CE"]
    js = _harness(f"console.log(JSON.stringify({json.dumps(vals)}.map(v=>NW.dateKey(v))));")
    assert _node(js) == [NW.date_key(v) for v in vals]


# ------------------------------------------------------------------------------------------- real stage
def test_real_stage_draws_the_network_like_python():
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    proj = load_project(EX, auto_lipsync=False, fps=30)
    slide = _prepare_stage_slide(proj["slides"][0], "16:9", fps=30)
    times = [0.5, 2.0, 6.0, 13.0, 17.0, 23.5]
    try:
        with pw.sync_playwright() as p:
            from khordegir.browser import launch_chromium
            b = launch_chromium(p)
            page = b.new_page(viewport={"width": 1920, "height": 1080})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.route(re.compile(r"^https?://"), lambda r: r.abort())
            page.goto((STAGE / "stage.html").as_uri() + "?format=16:9", wait_until="load")
            page.evaluate("async ([s, th]) => await Stage.load(s, {theme: th, format: '16:9', fps: 30})", [slide, proj["theme"]])
            got = []
            for t in times:
                page.evaluate("t => Stage.seek(t)", t)
                got.append(page.evaluate("""() => ({net: Stage._historyNetwork,
                  layers: Array.from(document.querySelectorAll('#stage svg[data-svg=routes] g[data-layer]')).map(g => g.getAttribute('data-layer')),
                  visible: Array.from(document.querySelectorAll('[data-link] g[data-part^=link]')).map(g =>
                    Array.from(g.querySelectorAll('line')).filter(l => l.getAttribute('visibility') === 'visible').length),
                  marks: Array.from(document.querySelectorAll('[data-flow] line')).filter(l => +l.getAttribute('stroke-opacity') > 0).length,
                  err: document.body.innerText.includes('history_map:')})"""))
            b.close()
    except Exception as exc:
        if "Executable doesn't exist" in str(exc) or "playwright install" in str(exc):
            pytest.skip("Playwright Chromium not installed")
        raise
    assert not errors and not any(g["err"] for g in got)
    s = _example_slide()
    n = MP.plan(s, 1920, 1080)["network"]
    layers = got[0]["layers"]
    assert layers.index("network") < layers.index("symbols") < layers.index("labels")
    for t, g in zip(times, got):
        em = NW.emphasis(n, t)
        assert [x["id"] for x in g["net"]["links"]] == [l["id"] for l in n["links"]]
        for x, l in zip(g["net"]["links"], n["links"]):
            assert x["a"] == pytest.approx(NW.drawn(l, t), abs=1e-9)
            assert x["alpha"] == pytest.approx(em["links"][l["id"]][1], abs=1e-12)
        for x, h in zip(g["net"]["hubs"], n["hubs"]):
            hs = NW.hub_state(h, t)
            assert x["ring"] == pytest.approx(hs[0] * em["hubs"][h["id"]]) and x["r"] == pytest.approx(hs[1])
        want = sum(1 for l in n["links"] for q in NW.particles(l, t) if q[6] * em["links"][l["id"]][1] > 0)
        assert g["marks"] == want
    assert got[0]["marks"] == 0 and all(v == 0 for v in got[0]["visible"])
    assert all(v > 0 for v in got[-1]["visible"])


def test_real_stage_draws_network_with_units_and_an_animated_route():
    """4.2 merge (after 2.2 + 3.1): a network, units and an animated route in one scene share the per-frame <svg>;
    every layer must be drawn in order (routes < network < symbols < units < labels < legend), nothing may throw,
    and the network must still follow the Python plan."""
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    proj = load_project(EX, auto_lipsync=False, fps=30)
    units_slide = yaml.safe_load((ROOT / "examples" / "history-units-formations" / "video.yaml").read_text(encoding="utf-8"))["slides"][1]
    raw = _example_slide()
    for k in ("unit_pack", "sides", "units"):
        raw[k] = copy.deepcopy(units_slide[k])
    raw["features"] = list(raw["features"]) + [
        {"id": "route.test", "kind": "trade_route", "label": "Test road", "certainty": "medium", "priority": "secondary",
         "geometry": {"type": "line", "coordinates": [[30, 31], [35.4, 30.3], [38.3, 34.5]]}}]
    raw["events"] = list(raw["events"]) + [
        {"id": "ev.rt", "action": "reveal_route", "target": "route.test", "at_s": 2, "duration_s": 15}]
    slide = copy.deepcopy(proj["slides"][0])
    for k in ("unit_pack", "sides", "units", "features", "events"):
        slide[k] = copy.deepcopy(raw[k])
    slide = _prepare_stage_slide(slide, "16:9", fps=30)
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
            page.evaluate("t => Stage.seek(t)", 9.0)
            got = page.evaluate("""() => {
              const top = document.querySelector('#stage svg[data-svg="routes"]');
              return { order: top ? Array.from(top.querySelectorAll('g[data-layer]')).map(g => g.getAttribute('data-layer')) : [],
                       units: document.querySelectorAll('#stage [data-unit]').length,
                       routes: (Stage._historyRoutes || []).map(r => [r.id, r.p]),
                       net: Stage._historyNetwork, err: document.body.innerText.includes('history_map:') };
            }""")
            b.close()
    except Exception as exc:
        if "Executable doesn't exist" in str(exc) or "playwright install" in str(exc):
            pytest.skip("Playwright Chromium not installed")
        raise
    assert not got["err"] and got["units"] == len(units_slide["units"])
    assert got["routes"] and got["routes"][0][0] == "route.test" and 0 < got["routes"][0][1] < 1
    o = got["order"]
    assert [x for x in o if x in ("routes", "network", "symbols", "units", "labels", "legend")] == \
        ["routes", "network", "symbols", "units", "labels", "legend"]
    n = MP.plan(raw, 1920, 1080)["network"]
    assert [x["id"] for x in got["net"]["links"]] == [l["id"] for l in n["links"]]
    for x, l in zip(got["net"]["links"], n["links"]):
        assert x["a"] == pytest.approx(NW.drawn(l, 9.0), abs=1e-9)
    assert [e for e in errors if "net::ERR" not in e and "Failed to load resource" not in e] == []


def test_real_stage_draws_network_over_changing_territories_and_units():
    """4.2 merge (after 2.3): a network on a scene whose territory states change goes into the same per-frame <svg> as
    the territories (territories < network < symbols < units < labels < legend); both twins must keep their plans."""
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    terr_dir = ROOT / "examples" / "history-territories"
    tproj = load_project(terr_dir, auto_lipsync=False, fps=30)
    raw = yaml.safe_load((terr_dir / "video.yaml").read_text(encoding="utf-8"))["slides"][0]
    nraw = _example_slide()
    uraw = yaml.safe_load((ROOT / "examples" / "history-units-formations" / "video.yaml").read_text(encoding="utf-8"))["slides"][1]
    tids = {f["id"] for f in raw["features"]}
    sites = {h["site"] for h in nraw["hubs"]}
    raw["features"] = raw["features"] + [f for f in nraw["features"] if f["id"] in sites and f["id"] not in tids]
    for k in ("network", "hubs", "links"):
        raw[k] = copy.deepcopy(nraw[k])
    raw["events"] = raw["events"] + [e for e in nraw["events"] if e["action"] in NW.NETWORK_ACTIONS]
    for k in ("unit_pack", "sides", "units"):
        raw[k] = copy.deepcopy(uraw[k])
    slide = copy.deepcopy(tproj["slides"][0])
    for k in ("features", "network", "hubs", "links", "events", "unit_pack", "sides", "units"):
        slide[k] = copy.deepcopy(raw[k])
    slide = _prepare_stage_slide(slide, "16:9", fps=30)
    plan = MP.plan(raw, 1920, 1080)
    assert plan["territories"] and plan["territories"]["dynamic"] and plan["network"]
    times = [3.0, 9.0, 16.0]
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
            page.evaluate("async ([s, th]) => await Stage.load(s, {theme: th, format: '16:9', fps: 30})", [slide, tproj["theme"]])
            got = []
            for t in times:
                page.evaluate("t => Stage.seek(t)", t)
                got.append(page.evaluate("""() => {
                  const top = document.querySelector('#stage svg[data-svg="routes"]');
                  return { order: top ? Array.from(top.querySelectorAll('g[data-layer]')).map(g => g.getAttribute('data-layer')) : [],
                           units: document.querySelectorAll('#stage [data-unit]').length, net: Stage._historyNetwork,
                           terr: !!Stage._historyTerritories, err: document.body.innerText.includes('history_map:') };
                }"""))
            b.close()
    except Exception as exc:
        if "Executable doesn't exist" in str(exc) or "playwright install" in str(exc):
            pytest.skip("Playwright Chromium not installed")
        raise
    n = plan["network"]
    for t, g in zip(times, got):
        assert not g["err"] and g["terr"] and g["units"] == len(uraw["units"])
        assert g["order"] == ["territories", "network", "symbols", "units", "labels", "legend"]
        assert [x["id"] for x in g["net"]["links"]] == [l["id"] for l in n["links"]]
        for x, l in zip(g["net"]["links"], n["links"]):
            assert x["a"] == pytest.approx(NW.drawn(l, t), abs=1e-9)
    assert [e for e in errors if "net::ERR" not in e and "Failed to load resource" not in e] == []


def test_real_stage_draws_network_with_a_battle_sharing_the_path_key():
    """4.2 merge (after 3.2): a network and a battle in one scene. Both use the event key `path` (move_unit: points,
    highlight_path: hub ids) — neither lint may reject the other's; the battle (units directly under labels) and the
    network (below symbols) share the per-frame <svg>; the frame stays a pure function of t and the network keeps the
    Python plan."""
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.history import battle as B
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    proj = load_project(EX, auto_lipsync=False, fps=30)
    braw = yaml.safe_load((ROOT / "examples" / "history-battle-phases" / "video.yaml").read_text(encoding="utf-8"))["slides"][0]
    raw = _example_slide()
    for k in ("unit_pack", "sides", "units", "phases"):
        raw[k] = copy.deepcopy(braw[k])
    bevs = [copy.deepcopy(e) for e in braw["events"] if e.get("action") in B.BATTLE_ACTIONS]
    assert any("path" in e for e in bevs) and any("path" in e for e in raw["events"] if e["action"] == "highlight_path")
    raw["events"] = list(raw["events"]) + bevs
    ctx = SceneContext()
    assert not [m for _, _, m in B.battle_issues(raw, ctx) if "only used by" in m]
    assert not [m for _, _, m in NW.network_issues(raw) if "only used by" in m or "belongs on" in m]
    assert not [m for _, p, m in validate_scene(_scene(raw), ctx) if "path" in p and m.startswith("'path' is only")]
    plan = MP.plan(raw, 1920, 1080)
    assert plan["network"] and plan["battle"] and plan["battle"]["order"]
    slide = copy.deepcopy(proj["slides"][0])
    for k in ("unit_pack", "sides", "units", "phases", "events"):
        slide[k] = copy.deepcopy(raw[k])
    slide = _prepare_stage_slide(slide, "16:9", fps=30)
    js = """() => {
      const top = document.querySelector('#stage svg[data-svg="routes"]');
      return { order: top ? Array.from(top.querySelectorAll('g[data-layer]')).map(g => g.getAttribute('data-layer')) : [],
               units: document.querySelectorAll('#stage [data-unit]').length, net: Stage._historyNetwork,
               battle: Stage._historyBattle || null, err: document.body.innerText.includes('history_map:') };
    }"""
    times = (16.0, 19.0, 6.0, 16.0, 19.0)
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
            seen = {}
            for t in times:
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
    n = plan["network"]
    for t in (6.0, 16.0, 19.0):
        g = seen[t]
        assert not g["err"] and g["units"] >= len(braw["units"]) and g["battle"]
        o = g["order"]
        assert o.index("network") < o.index("symbols") < o.index("units") == o.index("labels") - 1, o
        assert [x["id"] for x in g["net"]["links"]] == [l["id"] for l in n["links"]]
        em = NW.emphasis(n, t)
        for x, l in zip(g["net"]["links"], n["links"]):
            assert x["a"] == pytest.approx(NW.drawn(l, t), abs=1e-9)
            assert x["alpha"] == pytest.approx(em["links"][l["id"]][1], abs=1e-12)
    moved = {e["target"] for e in bevs if e.get("action") == B.MOVE}
    assert moved <= set(seen[16.0]["battle"]["units"])
    assert [e for e in errors if "net::ERR" not in e and "Failed to load resource" not in e] == []


def test_real_stage_draws_territories_units_battle_network_and_a_route_together():
    """Round 2 closeout: every round-two layer in one scene — changing territories (2.3), a battle with unit moves and
    phases (3.1 / 3.2), a network (4.2) and an animated route (2.2). Nothing may throw at any seek time, the layers keep
    their order in the per-frame <svg>, the network keeps the Python plan, and the DOM and the pixels at a time do not
    depend on the seeks before it."""
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.history import battle as B
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    terr_dir = ROOT / "examples" / "history-territories"
    tproj = load_project(terr_dir, auto_lipsync=False, fps=30)
    raw = yaml.safe_load((terr_dir / "video.yaml").read_text(encoding="utf-8"))["slides"][0]
    nraw = _example_slide()
    braw = yaml.safe_load((ROOT / "examples" / "history-battle-phases" / "video.yaml").read_text(encoding="utf-8"))["slides"][0]
    tids = {f["id"] for f in raw["features"]}
    sites = {h["site"] for h in nraw["hubs"]}
    raw["features"] = raw["features"] + [f for f in nraw["features"] if f["id"] in sites and f["id"] not in tids] + [
        {"id": "route.test", "kind": "trade_route", "label": "Test road", "certainty": "medium", "priority": "secondary",
         "geometry": {"type": "line", "coordinates": [[30, 31], [35.4, 30.3], [38.3, 34.5]]}}]
    for k in ("network", "hubs", "links"):
        raw[k] = copy.deepcopy(nraw[k])
    for k in ("unit_pack", "sides", "units", "phases"):
        raw[k] = copy.deepcopy(braw[k])
    bevs = [copy.deepcopy(e) for e in braw["events"] if e.get("action") in B.BATTLE_ACTIONS and float(e.get("at_s", 0)) < 22]
    raw["events"] = raw["events"] + [e for e in nraw["events"] if e["action"] in NW.NETWORK_ACTIONS] + bevs + [
        {"id": "ev.rt", "action": "reveal_route", "target": "route.test", "at_s": 2, "duration_s": 15}]
    raw["phases"] = [ph for ph in raw["phases"] if float(ph["at_s"]) + float(ph["duration_s"]) <= 22]
    lay = raw["layers"]
    raw["layers"] = lay[:lay.index("territories") + 1] + ["routes"] + lay[lay.index("territories") + 1:]
    slide = copy.deepcopy(tproj["slides"][0])
    for k in ("layers", "features", "network", "hubs", "links", "events", "unit_pack", "sides", "units", "phases"):
        slide[k] = copy.deepcopy(raw[k])
    slide = _prepare_stage_slide(slide, "16:9", fps=30)
    plan = MP.plan(raw, 1920, 1080)
    assert plan["territories"] and plan["territories"]["dynamic"] and plan["network"] and plan["battle"] and plan["routes"]
    js = """() => {
      const top = document.querySelector('#stage svg[data-svg="routes"]');
      return { order: top ? Array.from(top.querySelectorAll('g[data-layer]')).map(g => g.getAttribute('data-layer')) : [],
               units: document.querySelectorAll('#stage [data-unit]').length, net: Stage._historyNetwork,
               routes: (Stage._historyRoutes || []).map(r => [r.id, r.p]), terr: !!Stage._historyTerritories,
               battle: Stage._historyBattle || null, err: document.body.innerText.includes('history_map:'),
               dom: document.querySelector('#stage').innerHTML };
    }"""
    times = (0.0, 3.0, 9.0, 13.5, 17.6, 21.0, 9.0, 17.6, 3.0)
    try:
        with pw.sync_playwright() as p:
            from khordegir.browser import launch_chromium
            b = launch_chromium(p)
            page = b.new_page(viewport={"width": 1920, "height": 1080})
            page.add_init_script("window.__KHORDEGIR_CAPTURE__ = true")
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.route(re.compile(r"^https?://"), lambda r: r.abort())
            page.goto((STAGE / "stage.html").as_uri() + "?format=16:9", wait_until="load")
            page.evaluate("async ([s, th]) => await Stage.load(s, {theme: th, format: '16:9', fps: 30})", [slide, tproj["theme"]])
            seen = {}
            for t in times:
                page.evaluate("t => Stage.seek(t)", t)
                got = page.evaluate(js)
                got["png"] = page.screenshot(type="png")
                if t in seen:
                    assert got["dom"] == seen[t]["dom"], f"DOM at {t}s depends on earlier seeks"
                    assert got["png"] == seen[t]["png"], f"pixels at {t}s depend on earlier seeks"
                seen[t] = got
            b.close()
    except Exception as exc:
        if "Executable doesn't exist" in str(exc) or "playwright install" in str(exc):
            pytest.skip("Playwright Chromium not installed")
        raise
    n = plan["network"]
    for t in (3.0, 9.0, 13.5, 17.6, 21.0):
        g = seen[t]
        assert not g["err"] and g["terr"] and g["battle"] and g["units"] >= len(braw["units"])
        o = g["order"]
        assert o == ["territories", "routes", "network", "symbols", "units", "labels", "legend"], o
        assert g["routes"] and g["routes"][0][0] == "route.test"
        for x, l in zip(g["net"]["links"], n["links"]):
            assert x["a"] == pytest.approx(NW.drawn(l, t), abs=1e-9)
    assert 0 < seen[9.0]["routes"][0][1] < 1
    assert [e for e in errors if "net::ERR" not in e and "Failed to load resource" not in e] == []
