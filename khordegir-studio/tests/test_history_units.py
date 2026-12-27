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
