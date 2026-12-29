"""Presenter Studio — the simple, natural backdrops (Black, Neutral): no white-wall residue on the edge, no glow,
steady edges. Synthetic footage with exact ground truth (khordegir/presenter_synth.py)."""
from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("PIL")
from khordegir import matting as m  # noqa: E402
from khordegir import presenter_composite as pc  # noqa: E402
from khordegir.presenter_synth import Synth  # noqa: E402

RECT = {"x": 0, "y": 0, "w": 1920, "h": 1080}


@pytest.fixture(scope="module")
def shot():
    s = Synth(640, 360)
    f = s.frame(1.0)
    gt = m.resize(f["alpha"], 1920, 1080)
    hard = m.resize(m.grey_dilate((f["alpha"] > 0.5).astype(np.float32), 2), 1920, 1080) > 0.5
    ring = (gt < 0.02) & hard  # just outside the true edge: where a white fringe would show
    return s, f, s.plate(), ring


def _render(look_id, f, plate, naive=False):
    lk = pc.Look(look_id)
    if naive:
        lk.key.despill, lk.gamma, lk.key.choke = 0.0, 1.0, 0.0
    mt = m.Matter(params=lk.key, plate=plate)
    a = mt.alpha(f["image"], f["seg"])
    gr = pc.Grader(); gr.update(f["image"], a, lk)
    p, pa = pc.grade_person(mt.foreground(f["image"], a), a, plate, lk, gr, np.random.default_rng(1))
    P, A = pc.place(p, pa, RECT)
    bg, fg, blur, _ = pc.Backgrounds().compose({"layout": "full", "bg": "set:" + look_id}, None)
    return pc.composite(bg, blur, P, A, lk, fg), bg


@pytest.mark.parametrize("look", ["black", "neutral"])
def test_no_white_wall_residue_on_the_edge(shot, look):
    _, f, plate, ring = shot
    out, bg = _render(look, f, plate)
    naive, _ = _render(look, f, plate, naive=True)
    res = (m.luma(out) - m.luma(bg))[ring]
    res0 = (m.luma(naive) - m.luma(bg))[ring]
    assert abs(res.mean()) < 0.015, res.mean()            # no visible fringe on average
    assert np.percentile(res, 95) < 0.07
    assert res.mean() < res0.mean() * 0.5 or res0.mean() < 0.01  # despill + alpha gamma really help


def test_black_is_deep_not_crushed_and_has_no_glow(shot):
    _, f, plate, ring = shot
    out, bg = _render("black", f, plate)
    far = np.ones(out.shape[:2], bool); far[:, 500:1500] = False  # well away from the person
    assert out[far].mean() < 0.05 and out[far].min() >= 0.0 and np.percentile(out[far], 1) > 0.002
    assert abs(out[far].mean() - bg[far].mean()) < 0.004   # no light wrap / glow spilling onto the backdrop


def test_black_and_neutral_looks_are_tuned_for_dark_backdrops():
    for look in ("black", "neutral"):
        lk = pc.Look(look)
        assert lk.key.despill >= 1.0 and lk.gamma > 1.0 and lk.wrap <= 0.15 and lk.rim <= 0.05 and lk.key.temporal >= 0.6
    assert pc.Look("neutral").shadow > 0 and pc.Look("black").shadow == 0  # Neutral: a soft floor shadow, Black: none
