"""Presenter Studio virtual sets: licence-clean procedural rooms with depth layers (khordegir/presenter_sets.py)."""
from __future__ import annotations

import json

import numpy as np
import pytest

pytest.importorskip("PIL")
from khordegir import presenter_sets as sets  # noqa: E402
from khordegir import presenter_studio as ps  # noqa: E402


@pytest.mark.parametrize("sid", sorted(sets.SETS))
def test_shipped_set_has_its_layers_and_description(sid):
    d = sets.OUT_DIR / sid
    meta = json.loads((d / "set.json").read_text(encoding="utf-8"))
    assert meta["id"] == sid and meta["size"] == [1920, 1080] and "MIT" in meta["licence"]
    assert meta["pos"] in ("left", "right") and len(meta["light"]["dir"]) == 2 and 0 < meta["deskY"] < 1
    L = sets.load_set(sid)
    assert L["bg"].shape == (1080, 1920, 3)
    for k in ("mid", "fg"):
        rgb, a = L[k]
        assert rgb.shape == (1080, 1920, 3) and a.shape == (1080, 1920)
        assert 0.002 < a.mean() < 0.4, f"{k} layer is a partial element, not empty and not a full cover"
    # the foreground sits low (a desk edge he is behind): it never covers the presenter's face area
    assert L["fg"][1][: int(1080 * 0.8)].max() < 0.05
    # the far room is softened for depth of field: little fine detail left
    bg = L["bg"].mean(-1)
    assert np.abs(np.diff(bg, axis=1)).mean() < 0.01


def test_sets_are_deterministic_and_regenerable():
    a = sets.SETS["modern-studio"](192, 108)
    b = sets.SETS["modern-studio"](192, 108)
    assert np.array_equal(a["bg"], b["bg"]) and np.array_equal(a["fg"][1], b["fg"][1])


def test_every_set_named_by_a_look_exists():
    for p in ps.presets():
        bg = ps.parse_bg(p["bg"])
        if bg and bg["kind"] == "set":
            assert (sets.OUT_DIR / bg["ref"] / "set.json").is_file(), p["id"]
    # the look's key light comes from the same side as the set's light
    for sid in sets.SETS:
        meta = json.loads((sets.OUT_DIR / sid / "set.json").read_text(encoding="utf-8"))
        look = ps.resolve_look(sid)
        assert np.sign(look["light"]["dir"][0]) == np.sign(meta["light"]["dir"][0])
        assert look["pos"] == meta["pos"]
