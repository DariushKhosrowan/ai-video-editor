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
    assert meta["pos"] in ("left", "right", "center") and len(meta["light"]["dir"]) == 2 and 0 < meta["deskY"] <= 1
    L = sets.load_set(sid)
    assert L["bg"].shape == (1080, 1920, 3)
    if sid in ("black", "neutral"):  # the simple backdrops: one layer, nothing in front of him
        assert "mid" not in L and "fg" not in L
        return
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


def test_black_and_neutral_backdrops_are_simple_and_natural():
    b = sets.load_set("black")["bg"]
    n = sets.load_set("neutral")["bg"]
    # Black: deep, never a crushed #000, a soft vignette (centre a little lifted), no glow anywhere
    assert 0.012 < b.mean() < 0.05 and b.min() > 0.0 and b.max() < 0.09
    assert b[400:600, 800:1100].mean() > b[:80, :80].mean()
    # Neutral: warm grey (red ≥ blue), lighter behind the head, darker at the edges, smooth (no hard detail)
    c, e = n[300:500, 860:1060].mean((0, 1)), n[:60, :60].mean((0, 1))
    assert c.mean() > e.mean() * 1.35 and c[0] >= c[2] and 0.2 < c.mean() < 0.4
    assert np.abs(np.diff(n.mean(-1), axis=1)).mean() < 0.01


def test_black_neutral_keys_and_full_default():
    assert ps.parse_bg("black") == {"kind": "set", "ref": "black"} and ps.parse_bg("neutral") == {"kind": "set", "ref": "neutral"}
    assert ps.find_preset("Black")["id"] == "black" and ps.find_preset("grey")["id"] == "neutral"
    ids = [p["id"] for p in ps.presets()]
    # his own room first (Blur background, Dim & blur — 2026-12-30), then the dark sets
    assert ids[:7] == ["blur-room", "dim-room", "dark-studio", "dark-studio-warm", "dark-studio-cool", "black", "neutral"]
    # Alt+4 / presenter: full from the corner bubble (no backdrop of its own) lands on Blur background (the default)
    st = ps.apply_spec({"layout": "corner", "bg": "none", "look": "corner-bubble"}, {"layout": "full"})
    assert st["layout"] == "full" and st["bg"] == "room-blur"
    st = ps.apply_spec(st, {"bg": "black"})
    assert st["bg"] == "black" and ps.parse_bg(st["bg"])["ref"] == "black"
    # a beat can ask for it in video.yaml
    spec = ps.beat_spec({"presenter": "full", "presenter_bg": "black"})
    assert spec == {"layout": "full", "bg": "set:black"}
    for look in ("black", "neutral"):
        L = ps.resolve_look(look)
        assert L["key"]["despill"] >= 1.0 and L["key"]["alphaGamma"] > 1 and L["light"]["wrap"] <= 0.15 and L["light"].get("rim", 0) <= 0.05
