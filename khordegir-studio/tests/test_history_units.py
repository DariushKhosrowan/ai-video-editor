"""Phase 3.1 — military unit packs, symbols and formations (khordegir/history/{formations,units}.py,
stage/history-units.js). Formation geometry, unit packs + registry, the unit data model and its validation,
Python ↔ JS parity, the example project."""
from __future__ import annotations

import itertools
import json
import math

import pytest

from khordegir.history import formations as F


# ------------------------------------------------------------------------------------------- formation geometry
@pytest.mark.parametrize("t", F.FORMATION_TYPES)
def test_every_preset_lays_out_its_blocks_without_overlap(t):
    blocks = F.layout(t, 0)
    assert len(blocks) == F.FORMATIONS[t]["blocks"]
    for a, b in itertools.combinations(blocks, 2):
        assert not F.polygons_overlap(F.corners(a), F.corners(b)), t
    x0, y0, x1, y1 = F.footprint(blocks)
    # centred on the anchor, inside the declared frontage x depth (crescent: chord = frontage)
    assert abs((x0 + x1) / 2) < 1e-12
    ys = [b["y"] for b in blocks]  # block centres are centred on the anchor (crescent: tilted blocks)
    assert abs((min(ys) + max(ys)) / 2) < 1e-12 if t == "crescent" else abs((y0 + y1) / 2) < 1e-12
    assert x1 - x0 <= F.FORMATIONS[t]["frontage"] + 0.02


def test_line_column_and_phalanx_dimensions():
    line = F.layout({"type": "line", "blocks": 5, "frontage": 0.1, "depth": 0.01, "spacing": 0.25})
    bw = 0.1 / (5 + 0.25 * 4)
    assert [round(b["w"], 15) for b in line] == [round(bw, 15)] * 5
    assert abs(line[1]["x"] - line[0]["x"] - bw * 1.25) < 1e-15
    col = F.layout({"type": "column", "blocks": 3, "frontage": 0.02, "depth": 0.06, "spacing": 0.0})
    assert [b["y"] for b in col] == [-0.02, 0.0, 0.02]
    ph = F.layout({"type": "phalanx", "blocks": 7, "ranks": 2})
    ys = sorted({b["y"] for b in ph})
    assert len(ys) == 2 and sum(1 for b in ph if b["y"] == ys[0]) == 4 and sum(1 for b in ph if b["y"] == ys[1]) == 3


def test_wedge_apex_forward_and_crescent_horns_forward():
    w = F.layout({"type": "wedge", "blocks": 6}, 0)
    front = min(b["y"] for b in w)
    assert [b for b in w if b["y"] == front] == [w[0]] and w[0]["x"] == 0.0  # one block at the apex, in front
    c = F.layout("crescent", 0)
    assert c[0]["y"] < c[len(c) // 2]["y"] and c[-1]["y"] < c[len(c) // 2]["y"]  # horns ahead of the centre


@pytest.mark.parametrize("facing,expect", [(0, (0, -1)), (90, (1, 0)), (180, (0, 1)), (270, (-1, 0)),
                                           ("east", (1, 0)), ("south", (0, 1)), (-90, (-1, 0)), (450, (1, 0))])
def test_facing_rotates_the_front_exactly_at_right_angles(facing, expect):
    # a 2-rank phalanx: the front rank lies in the facing direction from the anchor
    blocks = F.layout({"type": "phalanx", "blocks": 2, "ranks": 2}, facing)
    front = blocks[0]
    assert (math.copysign(1, front["x"]) if front["x"] else 0, math.copysign(1, front["y"]) if front["y"] else 0) == expect
    assert front["a"] == F.parse_facing(facing)


def test_square_blocks_face_outwards():
    sq = F.layout({"type": "square", "blocks": 8}, 0)
    assert sorted({b["a"] for b in sq}) == [0.0, 90.0, 180.0, 270.0]
    for b in sq:  # each block's outward normal points away from the centre
        nx, ny = {0.0: (0, -1), 90.0: (1, 0), 180.0: (0, 1), 270.0: (-1, 0)}[b["a"]]
        assert b["x"] * nx + b["y"] * ny > 0


def test_layout_is_deterministic_and_json_stable():
    for t in F.FORMATION_TYPES:
        a = json.dumps(F.layout(t, 33.5))
        assert all(json.dumps(F.layout(t, 33.5)) == a for _ in range(3))
        assert "-0.0," not in json.dumps(F.layout(t, 0))


@pytest.mark.parametrize("bad,msg", [
    ("blob", "unknown formation"), ({"type": "line", "blocks": 0}, "outside"), ({"type": "line", "blocks": 2.5}, "whole"),
    ({"type": "square", "blocks": 6}, "multiple of 4"), ({"type": "phalanx", "blocks": 2, "ranks": 3}, "ranks"),
    ({"type": "line", "width": 3}, "unknown formation field"), ({"type": "crescent", "curve": 200}, "outside"),
    ({"type": "single", "blocks": 2}, "exactly 1"), (["line"], "preset name or a mapping")])
def test_bad_formations_are_refused(bad, msg):
    with pytest.raises(F.FormationError, match=msg):
        F.parse(bad)


def test_bad_facing_is_refused():
    with pytest.raises(F.FormationError):
        F.parse_facing("up")
    with pytest.raises(F.FormationError):
        F.parse_facing(True)


# ------------------------------------------------------------------------------------------- unit packs + registry
import copy  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

from khordegir.history import contract as C  # noqa: E402
from khordegir.history import units as U  # noqa: E402
from khordegir.history.registry import BUILTIN_REGISTRY, load_registry_file  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PACK_TOOL = ROOT / "docs" / "historical-visual-system" / "tools" / "build_unit_packs.py"
PACK_IDS = ("units.app6.neutral", "units.classical.achaemenid_greek")


def test_builtin_packs_are_registered_pinned_and_complete():
    reg = load_registry_file(BUILTIN_REGISTRY)
    assert [m for lv, m in reg.issues if lv == "ERROR"] == []
    packs = U.builtin_packs()
    assert sorted(packs) == sorted(PACK_IDS)
    for pid, doc in packs.items():
        rec = reg.assets[pid].record
        assert rec["kind"] == "unit_pack" and rec["format"] == "json" and len(rec["sha256"]) == 64
        assert rec["rights_status"] == "synthetic" and rec["license"].startswith("MIT")
        assert sorted(doc["types"]) == sorted(U.UNIT_TYPES)  # every engine type, both packs
        assert U.pack_issues(doc, pid, rec) == []
    assert packs["units.app6.neutral"]["era"]["range"] is None
    assert packs["units.classical.achaemenid_greek"]["reconstruction"] == "illustrative"


def test_pack_build_tool_is_byte_reproducible():
    r = subprocess.run([sys.executable, str(PACK_TOOL), "--check"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr


def test_unit_pack_kind_is_in_the_contract():
    assert "unit_pack" in C.ASSET_KINDS


def _pack():
    return copy.deepcopy(U.builtin_packs()["units.app6.neutral"])


@pytest.mark.parametrize("mutate,msg", [
    (lambda d: d.update(license="unknown"), "licence"),
    (lambda d: d.update(reconstruction="authentic"), "authentic"),
    (lambda d: d.update(pack_format="2.0.0"), "major"),
    (lambda d: d.update(extra=1), "unknown field 'extra'"),
    (lambda d: d["types"].update(musketeers={"label": "x", "shapes": [{"el": "circle", "cx": 0, "cy": 0, "r": 1, "fill": "ink", "stroke": "none", "stroke_width": 0}]}), "unknown unit type"),
    (lambda d: d["types"]["archers"]["shapes"].append({"el": "image", "href": "x.png"}), "never an image"),
    (lambda d: d["types"]["archers"]["shapes"].append({"el": "path", "d": "M0 0 url(#x)", "fill": "ink", "stroke": "none", "stroke_width": 0}), "plain path data"),
    (lambda d: d["types"]["archers"]["shapes"].append({"el": "circle", "cx": 0, "cy": 0, "r": 2, "fill": "#ff0000", "stroke": "none", "stroke_width": 0}), "raw colour"),
    (lambda d: d.update(era={"label": "x", "range": "0 BCE/1 CE"}), "era.range"),
    (lambda d: d.update(era="any"), "era must be"),
])
def test_bad_packs_are_refused(mutate, msg):
    d = _pack()
    mutate(d)
    errs = [m for lv, m in U.pack_issues(d) if lv == "ERROR"]
    assert any(msg in m for m in errs), errs


def test_pack_must_agree_with_its_registry_entry():
    reg = load_registry_file(BUILTIN_REGISTRY)
    rec = dict(reg.assets["units.app6.neutral"].record, rights_status="verified")
    assert any("rights_status differs" in m for _, m in U.pack_issues(_pack(), "p", rec))


def test_resolve_pack_is_exact_and_never_substitutes():
    reg = load_registry_file(BUILTIN_REGISTRY)
    doc, iss = U.resolve_pack("units.app6.neutral", reg)
    assert doc is not None and iss == []
    doc, iss = U.resolve_pack("units.app6.nuetral", reg)
    assert doc is None and "did you mean 'units.app6.neutral'" in iss[0][1]
    doc, iss = U.resolve_pack("geo.ne50m.east_med", reg)
    assert doc is None and "not a unit_pack" in iss[0][1]


def test_an_edited_pack_is_refused_by_its_pin(tmp_path):
    import json as _j
    import shutil
    d = tmp_path / "reg"
    (d / "units").mkdir(parents=True)
    shutil.copy(ROOT / "khordegir/assets/history/units/app6-neutral.json", d / "units" / "app6-neutral.json")
    rec = dict(load_registry_file(BUILTIN_REGISTRY).assets["units.app6.neutral"].record)
    (d / "registry.json").write_text(_j.dumps({"registry_version": "1.0.0", "assets": [rec]}), encoding="utf-8")
    assert [m for lv, m in load_registry_file(d / "registry.json").issues if lv == "ERROR"] == []
    with open(d / "units" / "app6-neutral.json", "a", encoding="utf-8") as fh:
        fh.write(" ")
    errs = [m for lv, m in load_registry_file(d / "registry.json").issues if lv == "ERROR"]
    assert any("sha256 mismatch" in m for m in errs)


# ------------------------------------------------------------------------------------------- scene data: sides, units
from khordegir.history import validate as V  # noqa: E402


def _ctx(**kw):
    base = dict(sources={"src.a", "src.b", "src.note"}, registry=load_registry_file(BUILTIN_REGISTRY),
                source_types={"src.a": "primary_source", "src.b": "scholarly_source", "src.note": "editorial_note"})
    base.update(kw)
    return V.SceneContext(**base)


def _scene(**over):
    sc = {"id": "scene.units", "unit_pack": "units.app6.neutral",
          "sides": [{"id": "side.a", "label": "A"}, {"id": "side.b", "label": "B", "color": "atlasSea"}],
          "units": [
              {"id": "u.a1", "side": "side.a", "type": "infantry_heavy", "anchor": [0.3, 0.5], "certainty": "medium",
               "source_refs": ["src.a"], "formation": "phalanx", "facing": 90},
              {"id": "u.b1", "side": "side.b", "type": "cavalry_light", "anchor": [0.7, 0.5], "certainty": "low",
               "formation": "line", "facing": "west",
               "strength": {"certainty": "disputed", "range": [10000, 30000], "source_refs": ["src.a", "src.b"]}},
          ]}
    sc.update(over)
    return sc


def _errs(issues, level="ERROR"):
    return [f"{p}: {m}" for lv, p, m in issues if lv == level]


def test_a_valid_unit_scene_is_clean():
    iss = V.validate_scene(_scene(), _ctx())
    assert _errs(iss) == [] and _errs(iss, "WARN") == []


def test_units_and_sides_are_scene_collections_and_unit_pack_a_scene_key():
    assert "sides" in C.SCENE_COLLECTIONS and "units" in C.SCENE_COLLECTIONS and "unit_pack" in C.SCENE_TOP_KEYS
    assert C.SCENE_COLLECTIONS["units"]["factual"] is True and C.SCENE_COLLECTIONS["sides"]["factual"] is False
    # dated at the 2.2 + 3.1 merge: hsd/1.4 = 2.2 route/camera fields, hsd/1.5 = 3.1 sides / units / unit_pack
    for k in ("sides", "units", "unit_pack"):
        assert C.FIELD_SINCE[("scene", k)] == (1, 5)
    assert C.parse_version(C.CONTRACT_VERSION) >= (1, 5, 0) and C.parse_version(C.ENGINE_VERSION) >= (1, 6, 0)


@pytest.mark.parametrize("mutate,needle", [
    (lambda s: s["units"][1].update(side="side.c"), "'side.c' is not a declared side id"),
    (lambda s: s["units"][1].update(side="side.bb"), "did you mean 'side.b'"),
    (lambda s: s["units"][0].update(type="infantry_hevy"), "did you mean 'infantry_heavy'"),
    (lambda s: s["units"][0].update(type="musketeers"), "unknown unit type 'musketeers'"),
    (lambda s: s.update(unit_pack="units.app6.nuetral"), "did you mean 'units.app6.neutral'"),
    (lambda s: s.update(unit_pack="geo.ne50m.east_med"), "not a unit_pack"),
    (lambda s: s.pop("unit_pack"), "has no unit pack"),
    (lambda s: s["units"][0].update(anchor=[1.2, 0.5]), "anchor must be [x, y]"),
    (lambda s: s["units"][0].update(formation="blob"), "unknown formation"),
    (lambda s: s["units"][0].update(facing="up"), "facing must be"),
    (lambda s: s["units"][0].update(certainty="high", source_refs=[]), "asserts certainty 'high'"),
    (lambda s: s["units"][0].update(placement="attested", source_refs=None), "attested"),
    (lambda s: s["units"][0].update(placement="exact"), "invalid placement"),
    (lambda s: s["units"][0].update(colour="red"), "unknown field 'colour'"),
    (lambda s: s["sides"][0].update(color="#ff0000"), "invalid color"),
    (lambda s: s.update(sides=[]), "units need declared sides"),
    (lambda s: s["units"][1]["strength"].pop("certainty"), "give strength.certainty"),
    (lambda s: s["units"][1]["strength"].update(certainty="high", source_refs=[]), "asserts certainty 'high' without source_refs"),
    (lambda s: s["units"][1]["strength"].update(range=[30000, 10000]), "must be below high"),
    (lambda s: s["units"][1]["strength"].update(value=5), "either value or range"),
    (lambda s: s["units"][1]["strength"].update(range=None, value=None) or s["units"][1]["strength"].pop("range")
     or s["units"][1]["strength"].update(value=-3), "whole number > 0"),
    (lambda s: s["units"][1]["strength"].update(basis="legend"), "invalid basis"),
    (lambda s: s["units"][1]["strength"].update(source_refs=["src.zz"]), "unresolved source id 'src.zz'"),
    (lambda s: s["units"][1].update(strength=[1, 2]), "strength must be a mapping"),
])
def test_unit_scene_errors(mutate, needle):
    s = copy.deepcopy(_scene())
    mutate(s)
    errs = _errs(V.validate_scene(s, _ctx()))
    assert any(needle in e for e in errs), errs


@pytest.mark.parametrize("mutate,needle", [
    (lambda s: s["units"][1].update(anchor=[0.305, 0.5]), "overlaps unit 'u.a1'"),
    (lambda s: s["units"][0].update(anchor=[0.005, 0.5]), "extends outside the map"),
    (lambda s: s["units"][1].update(strength={"certainty": "low", "value": 40000}), "shown as exact"),
    (lambda s: s["units"][1].update(strength={"certainty": "disputed", "range": [1, 9], "source_refs": ["src.a"]}), "single source"),
    (lambda s: s["units"][1].update(strength={"certainty": "high", "value": 9, "source_refs": ["src.note"]}), "only editorial"),
    (lambda s: s["units"][1].update(strength={"certainty": "high", "value": 9, "basis": "ancient_source", "source_refs": ["src.a"]}), "ancient"),
    (lambda s: s.update(period="1200 CE/1300 CE", unit_pack="units.classical.achaemenid_greek"), "outside the scene period"),
])
def test_unit_scene_warnings(mutate, needle):
    s = copy.deepcopy(_scene())
    mutate(s)
    warns = _errs(V.validate_scene(s, _ctx()), "WARN")
    assert any(needle in w for w in warns), warns


def test_strength_supports_accepts_the_unit_or_its_strength_claim():
    s = _scene()
    ctx = _ctx(source_supports={"src.a": ("u.b1.strength", "u.a1"), "src.b": ("u.b1",)})
    assert _errs(V.validate_scene(s, ctx), "WARN") == []
    ctx = _ctx(source_supports={"src.a": ("u.a1",), "src.b": ("u.a1",)})
    assert any("u.b1.strength" in w for w in _errs(V.validate_scene(s, ctx), "WARN"))


def test_an_unpinned_pack_is_refused_with_its_reason(tmp_path):
    import shutil
    d = tmp_path / "reg"
    (d / "units").mkdir(parents=True)
    shutil.copy(ROOT / "khordegir/assets/history/units/app6-neutral.json", d / "units" / "app6-neutral.json")
    rec = dict(load_registry_file(BUILTIN_REGISTRY).assets["units.app6.neutral"].record, id="units.local.neutral")
    rec.pop("sha256")
    (d / "registry.json").write_text(json.dumps({"registry_version": "1.0.0", "assets": [rec]}), encoding="utf-8")
    s = _scene(unit_pack="units.local.neutral")
    errs = _errs(V.validate_scene(s, _ctx(registry=load_registry_file(d / "registry.json"))))
    assert any("refused there" in e and "sha256" in e for e in errs), errs


def test_strength_labels_keep_the_uncertainty_visible():
    assert U.strength_label({"certainty": "high", "value": 1200}) == "1,200"
    assert U.strength_label({"certainty": "medium", "value": 40000}) == "c. 40,000"
    assert U.strength_label({"certainty": "disputed", "range": [50000, 100000]}) == "50,000–100,000 (disputed)"
    assert U.strength_label({"certainty": "unknown"}) == "strength unknown"
    assert U.strength_label({"certainty": "low", "value": 3, "label": " Arrian: 40,000 "}) == "Arrian: 40,000"


def test_plan_lays_units_out_in_map_viewbox_with_the_aspect():
    p = U.plan(_scene(), 2.0)
    assert [x["id"] for x in p] == ["u.a1", "u.b1"]
    assert p[0]["color"] == "atlasRust" and p[1]["color"] == "atlasSea"  # default by position / declared token
    assert p[1]["facing"] == 270.0 and p[0]["placement"] == "schematic" and p[1]["pack"] == "units.app6.neutral"
    raw = F.layout("phalanx", 90)
    for b, r in zip(p[0]["blocks"], raw):
        assert b["u"] == 0.3 + r["x"] and b["v"] == 0.5 + r["y"] * 2.0 and (b["w"], b["h"], b["a"]) == (r["w"], r["h"], r["a"])
    assert p[1]["strength_label"] == "10,000–30,000 (disputed)"
    bad = _scene()
    bad["units"][0]["side"] = "nobody"
    assert [x["id"] for x in U.plan(bad, 2.0)] == ["u.b1"]  # undrawable units are skipped (lint reports them)


def test_scene_aspect_follows_the_map():
    reg = load_registry_file(BUILTIN_REGISTRY)
    assert U.scene_aspect({}, reg) == U.DEFAULT_ASPECT
    assert U.scene_aspect({"map_asset": "map.synthetic.open_valley"}, reg) == 1600 / 900
    from khordegir.history.projection import MapFrame
    spec = {"projection": "equirectangular", "bounds": [43.0, 36.3, 43.8, 36.8]}
    fr = MapFrame(spec)
    assert U.scene_aspect({"map": spec}, reg) == fr.width / fr.height


# ------------------------------------------------------------------------------------------- Python ↔ JS parity
import re  # noqa: E402
import shutil  # noqa: E402

STAGE = ROOT / "khordegir" / "stage"
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
TOL = 1e-12  # cos/sin of non-right angles: libm may differ by an ulp between Python and V8


def _node(js: str):
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=90)
    assert out.returncode == 0, out.stderr[-3000:]
    return json.loads(out.stdout)


def _harness(body: str) -> str:
    files = json.dumps([str(STAGE / "history-contract.js"), str(STAGE / "history-core.js"), str(STAGE / "history-units.js")])
    return ("const vm=require('vm'),fs=require('fs');"
            "const sb={console,Math,JSON,Object,Array,Number,String,Error,URL,Promise};sb.window=sb;"
            "sb.Stage={fx:{rngFor:()=>()=>0}};vm.createContext(sb);"
            f"for(const f of {files}) vm.runInContext(fs.readFileSync(f,'utf8'),sb,{{filename:f}});"
            "const H=sb.Stage.history,UJ=H.units;" + body)


def _close_tree(a, b, tol=TOL):
    if isinstance(a, dict):
        assert isinstance(b, dict) and sorted(a) == sorted(b), (a, b)
        for k in a:
            _close_tree(a[k], b[k], tol)
    elif isinstance(a, list):
        assert isinstance(b, list) and len(a) == len(b), (a, b)
        for x, y in zip(a, b):
            _close_tree(x, y, tol)
    elif isinstance(a, float) or isinstance(b, float):
        assert abs(float(a) - float(b)) <= tol, (a, b)
    else:
        assert a == b, (a, b)


FORMATION_CASES = [(t, fa) for t in F.FORMATION_TYPES for fa in (0, 90, 180, 270, 33.5, -45, "southwest")] + [
    ({"type": "line", "blocks": 5, "frontage": 0.1, "depth": 0.01, "spacing": 0.25}, 0),
    ({"type": "phalanx", "blocks": 7, "ranks": 3, "spacing": 0.0}, 120),
    ({"type": "wedge", "blocks": 10, "frontage": 0.06, "depth": 0.05}, 200),
    ({"type": "crescent", "blocks": 9, "curve": 120}, 15),
    ({"type": "square", "blocks": 12, "frontage": 0.05}, 45),
    ({"type": "skirmish", "blocks": 5, "depth": 0.004}, 300),
    ({"type": "column", "blocks": 1}, 90), (None, None)]


@needs_node
def test_formation_geometry_parity():
    js = _harness(f"const cases={json.dumps(FORMATION_CASES)};"
                  "console.log(JSON.stringify(cases.map(([f,fa])=>UJ.layout(f,fa))));")
    out = _node(js)
    for (f, fa), jb in zip(FORMATION_CASES, out):
        pb = json.loads(json.dumps(F.layout(f, fa)))
        right = fa is None or (isinstance(fa, (int, float)) and fa % 90 == 0)
        if right and not (isinstance(f, str) and f == "crescent") and not (isinstance(f, dict) and f.get("type") == "crescent"):
            assert jb == pb, (f, fa)  # exact at right angles (no libm)
        else:
            _close_tree(pb, jb)


@needs_node
def test_facing_formation_rejections_and_overlap_parity():
    bad = ["blob", {"type": "line", "blocks": 0}, {"type": "line", "blocks": 2.5}, {"type": "square", "blocks": 6},
           {"type": "phalanx", "blocks": 2, "ranks": 3}, {"type": "line", "width": 3}, {"type": "crescent", "curve": 200},
           {"type": "single", "blocks": 2}, ["line"], {"type": "line", "blocks": True}]
    facings = [0, 90, -90, 450, 359.5, "EAST", " north ", "up", True, None]
    polys = [[F.corners(a), F.corners(b)] for a, b in itertools.combinations(F.layout("square", 30) + F.layout("wedge", 0), 2)]
    js = _harness(f"const bad={json.dumps(bad)},fac={json.dumps(facings)},polys={json.dumps(polys)};"
                  "const rej=bad.map(b=>{try{UJ.parse(b);return null}catch(e){return e instanceof UJ.FormationError}});"
                  "const fa=fac.map(f=>{try{return UJ.parseFacing(f)}catch(e){return 'ERR'}});"
                  "console.log(JSON.stringify({rej,fa,ov:polys.map(([p,q])=>UJ.polygonsOverlap(p,q))}));")
    out = _node(js)
    assert out["rej"] == [True] * len(bad)
    for b in bad:
        with pytest.raises(F.FormationError):
            F.parse(b)
    py = []
    for f in facings:
        try:
            py.append(F.parse_facing(f))
        except F.FormationError:
            py.append("ERR")
    assert out["fa"] == py
    assert out["ov"] == [F.polygons_overlap([tuple(x) for x in p], [tuple(x) for x in q]) for p, q in polys]


@needs_node
@pytest.mark.parametrize("aspect", [16 / 9, 1.0, 2.37])
def test_unit_plan_and_strength_label_parity(aspect):
    sc = _scene()
    sc["units"] += [
        {"id": "u.a2", "side": "side.a", "type": "cavalry_heavy", "anchor": [0.2, 0.3], "certainty": "low",
         "formation": {"type": "wedge", "blocks": 6}, "facing": 45, "unit_pack": "units.classical.achaemenid_greek",
         "strength": {"certainty": "medium", "value": 1800, "source_refs": ["src.a"]}, "label": "Companions"},
        {"id": "u.b2", "side": "side.b", "type": "elephants", "anchor": [0.8, 0.2], "certainty": "disputed",
         "formation": "crescent", "facing": 200, "strength": {"certainty": "unknown"}, "placement": "approximate"},
        {"id": "u.bad", "side": "nobody", "type": "archers", "anchor": [0.5, 0.5], "certainty": "low"},
        {"id": "u.bad2", "side": "side.a", "type": "archers", "anchor": [0.5, 1.5], "certainty": "low"},
        {"id": "u.bad3", "side": "side.a", "type": "archers", "anchor": [0.5, 0.5], "certainty": "low", "formation": "blob"},
        {"id": "u.big", "side": "side.b", "type": "infantry_light", "anchor": [0.5, 0.9], "certainty": "low",
         "strength": {"certainty": "high", "value": 1234567, "source_refs": ["src.a"]}}]
    js = _harness(f"const sc={json.dumps(sc)};const a={aspect!r};"
                  "console.log(JSON.stringify({p:UJ.plan(sc,a),s:UJ.plan(Object.assign({},sc,{units:JSON.stringify(sc.units),"
                  "sides:JSON.stringify(sc.sides)}),a)}));")
    out = _node(js)
    py = json.loads(json.dumps(U.plan(sc, aspect)))
    _close_tree(py, out["p"])
    _close_tree(py, out["s"])  # slide fields arrive as JSON text from the editor
    assert [x["strength_label"] for x in py] == [None, "10,000–30,000 (disputed)", "c. 1,800", "strength unknown", "1,234,567"]


@needs_node
def test_js_pack_resolution_is_exact_and_hash_checked():
    js = _harness("console.log(JSON.stringify({ok:Object.keys(UJ.resolvePack('units.app6.neutral').pack.types).length,"
                  "a:UJ.resolvePack('units.app6.nuetral'),b:UJ.resolvePack('geo.ne50m.east_med'),c:UJ.resolvePack(''),"
                  "sym:UJ.symbol('units.classical.achaemenid_greek','elephants'),miss:UJ.symbol('units.app6.neutral','musketeers'),"
                  "d:(()=>{sb.HISTORY_CONTRACT.units.packs['units.app6.neutral'].sha256='0';return UJ.resolvePack('units.app6.neutral')})()}));")
    out = _node(js)
    packs = U.builtin_packs()
    assert out["ok"] == len(packs["units.app6.neutral"]["types"])
    assert "unknown unit pack" in out["a"]["error"] and "did you mean 'units.app6.neutral'" in out["a"]["error"]
    assert "unknown unit pack" in out["b"]["error"] and "non-empty" in out["c"]["error"]
    assert out["sym"]["shapes"] == packs["units.classical.achaemenid_greek"]["types"]["elephants"]["shapes"]
    assert out["sym"]["frame"] == packs["units.classical.achaemenid_greek"]["symbol"]["frame"]
    assert "no symbol for 'musketeers'" in out["miss"]["error"] and "sha256" in out["d"]["error"]


def test_stage_export_embeds_the_pinned_packs():
    from khordegir.history import stage_export as X
    p = X.stage_payload()["units"]
    reg = load_registry_file(BUILTIN_REGISTRY)
    assert sorted(p["packs"]) == sorted(PACK_IDS)
    for pid in PACK_IDS:
        assert p["packs"][pid]["sha256"] == reg.assets[pid].record["sha256"]
    assert p["formation_fields"] == list(F.FORMATIONS["single"]) and p["unit_types"] == list(U.UNIT_TYPES)
    ok, msg = X.is_current()
    assert ok, msg


def test_units_js_is_loaded_by_history_core_and_has_no_clock_randomness_or_network():
    core = (STAGE / "history-core.js").read_text(encoding="utf-8")
    assert 'new URL("history-units.js", cs.src)' in core
    src = re.sub(r"/\*.*?\*/|//[^\n]*", "", (STAGE / "history-units.js").read_text(encoding="utf-8"), flags=re.S)
    for bad in ("Math.random", "Date.now", "new Date", "performance.now", "fetch(", "XMLHttpRequest", "getBBox", "measureText"):
        assert bad not in src, bad


# ------------------------------------------------------------------------------------------- example + real Stage
import yaml  # noqa: E402

EXAMPLE = ROOT / "examples" / "history-units-formations"


def _example():
    return yaml.safe_load((EXAMPLE / "video.yaml").read_text(encoding="utf-8"))


def test_side_strength_is_its_own_claim():
    s = _scene()
    s["sides"][0]["strength"] = {"certainty": "high", "value": 47000}
    errs = _errs(V.validate_scene(s, _ctx()))
    assert any("sides[0].strength" in e and "without source_refs" in e for e in errs), errs
    s["sides"][0]["strength"] = {"certainty": "disputed", "range": [240000, 1200000], "source_refs": ["src.a", "src.b"]}
    assert _errs(V.validate_scene(s, _ctx())) == []


def test_example_lints_clean_and_every_claim_is_sourced():
    from khordegir.lint import lint_video
    items = lint_video(EXAMPLE)
    assert [m for _, lvl, m in items if lvl == "ERROR"] == []
    # the only warnings are the generic opening-pacing rule (a history beat holds longer than ~5 s)
    assert all("opening (first 60 s)" in m for _, lvl, m in items if lvl == "WARN"), items
    (EXAMPLE / "script.md").unlink(missing_ok=True)  # lint writes a script preview; not part of the example
    doc = _example()
    srcs = {s["id"]: s for s in doc["history"]["sources"]}
    assert all(s.get("url", "").startswith("https://") and s.get("supports") for s in srcs.values())
    units = [u for sl in doc["slides"] for u in sl.get("units", [])]
    assert len(units) == 13 and all(u.get("source_refs") for u in units)
    assert all(u.get("placement", "schematic") == "schematic" for u in units)  # positions are not claimed
    per = next(sd for sd in doc["slides"][1]["sides"] if sd["id"] == "side.per")
    assert per["strength"]["certainty"] == "disputed" and "range" in per["strength"]  # ancient figures, disputed
    for u in units:  # every troop figure is an ancient author's, marked as such, never 'high'
        st = u.get("strength")
        if st:
            assert st["basis"] == "ancient_source" and st["certainty"] != "high" and "Arrian" in st["label"]


def test_units_in_image_mode_are_flagged(tmp_path):
    from khordegir.lint import lint_video
    doc = _example()
    s = doc["slides"][1]
    for k in ("map", "features", "layers", "legend"):
        s.pop(k)
    s["map_asset"] = "map.synthetic.open_valley"
    doc["slides"] = [s]
    (tmp_path / "p").mkdir()
    (tmp_path / "p" / "video.yaml").write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
    warns = [m for _, lvl, m in lint_video(tmp_path / "p") if lvl == "WARN"]
    assert any("units are drawn in map mode only" in m for m in warns), warns


def test_real_stage_draws_the_units_in_their_own_layer():
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.history import cartography as K
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    proj = load_project(EXAMPLE, auto_lipsync=False, fps=30)
    slide = _prepare_stage_slide(proj["slides"][1], "16:9", fps=30)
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
            page.evaluate("t => Stage.seek(t)", 7.0)
            got = page.evaluate("""() => ({
              layers: Array.from(document.querySelectorAll('#stage svg > g[data-layer]')).map(g => g.getAttribute('data-layer')),
              units: Array.from(document.querySelectorAll('#stage [data-unit]')).map(g => [g.getAttribute('data-unit'), g.querySelectorAll('path').length]),
              symbols: document.querySelectorAll('#stage [data-unit-symbol]').length,
              key: document.querySelectorAll('#stage [data-units-key] text').length,
              loaded: !!(Stage.history && Stage.history.units),
              err: document.body.innerText.includes('history_map:')})""")
            b.close()
    except Exception as exc:
        if "Executable doesn't exist" in str(exc) or "playwright install" in str(exc):
            pytest.skip("Playwright Chromium not installed")
        raise
    from khordegir.history.projection import MapFrame
    s = _example()["slides"][1]
    fr = MapFrame(s["map"])
    py = U.plan(s, fr.width / fr.height)
    assert got["loaded"] and not got["err"]
    assert got["units"] == [[x["id"], len(x["blocks"])] for x in py]
    assert got["symbols"] == len(py) and got["key"] == 2 + 2 + 1  # 2 sides, 2 strength lines, 1 note
    visible = [x for x in got["layers"] if x != "units"]
    assert got["layers"].index("units") == got["layers"].index("labels")  - 1 if "labels" in got["layers"] else True
    assert set(visible) <= set(K.LAYERS) and "units" not in K.LAYERS  # the 2.1 layer stack is unchanged
    assert [e for e in errors if "net::ERR" not in e and "Failed to load resource" not in e] == []


def test_real_stage_draws_units_next_to_animated_routes():
    """2.2 + 3.1 merge: with an animated route the labels / legend live in the second (per-frame) <svg>; the unit
    layer must go in next to them (above the routes, below the labels) instead of failing to insert."""
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    route_proj = load_project(ROOT / "examples" / "history-route-campaign", auto_lipsync=False, fps=30)
    units_slide = _example()["slides"][1]
    slide = copy.deepcopy(route_proj["slides"][0])
    for k in ("unit_pack", "sides", "units"):
        slide[k] = copy.deepcopy(units_slide[k])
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
            page.evaluate("async ([s, th]) => await Stage.load(s, {theme: th, format: '16:9', fps: 30})",
                          [slide, route_proj["theme"]])
            page.evaluate("t => Stage.seek(t)", 14.0)
            got = page.evaluate("""() => {
              const top = document.querySelector('#stage svg[data-svg="routes"]');
              const order = top ? Array.from(top.querySelectorAll('g[data-layer]')).map(g => g.getAttribute('data-layer')) : [];
              return { order, units: document.querySelectorAll('#stage [data-unit]').length,
                       routes: (Stage._historyRoutes || []).map(r => [r.id, r.p]),
                       err: document.body.innerText.includes('history_map:') };
            }""")
            b.close()
    except Exception as exc:
        if "Executable doesn't exist" in str(exc) or "playwright install" in str(exc):
            pytest.skip("Playwright Chromium not installed")
        raise
    assert not got["err"] and got["units"] == len(units_slide["units"])
    assert got["routes"] and 0 < got["routes"][0][1] < 1   # the route is mid-draw at 14 s
    o = got["order"]
    assert "units" in o and "labels" in o and o.index("units") == o.index("labels") - 1
    assert [e for e in errors if "net::ERR" not in e and "Failed to load resource" not in e] == []
