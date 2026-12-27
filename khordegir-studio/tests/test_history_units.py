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
