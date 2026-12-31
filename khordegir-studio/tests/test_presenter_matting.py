"""Presenter Studio — white-wall matte quality on synthetic footage with exact ground truth (export / numpy path).

Footage (khordegir/presenter_synth.py): a person with a hair fringe, a dark jacket and a WHITE SHIRT opening in front of
an off-white wall with a vignette, sensor noise and a soft cast shadow. Targets from docs/PRESENTER-STUDIO-PLAN.md."""
from __future__ import annotations

import numpy as np
import pytest

np_ = pytest.importorskip("numpy")
from khordegir import matting as m  # noqa: E402
from khordegir.presenter_synth import Synth  # noqa: E402


@pytest.fixture(scope="module")
def synth():
    return Synth(640, 360)


@pytest.fixture(scope="module")
def plate(synth):
    return synth.plate()


def test_key_alone_removes_wall_and_shadow_but_loses_the_white_shirt(synth, plate):
    f = synth.frame(1.0)
    key = m.wall_key(f["image"], plate, m.KeyParams())
    wall = f["alpha"] < 0.01
    shadow = wall & (synth.shadow_map(f["alpha"]) < 0.93)
    assert shadow.sum() > 2000, "the footage must really have a cast shadow"
    assert (key[shadow] > 0.5).mean() < 0.01, "the shadow on the wall must key out"
    assert (key[wall] > 0.5).mean() < 0.005
    assert m.recall(key, f["shirt"]) < 0.3, "a white shirt on a white wall is invisible to a pure key (why fusion exists)"


def test_fused_matte_quality(synth, plate):
    mt = m.Matter(plate=plate)
    f = synth.frame(1.0)
    a = mt.alpha(f["image"], f["seg"])
    assert m.iou(a, f["alpha"]) >= 0.97
    assert m.recall(a, f["shirt"], 0.9) >= 0.95, "fusion keeps the white shirt solid"
    assert m.edge_mae(a, f["alpha"]) < 0.06
    shadow = (f["alpha"] < 0.01) & (synth.shadow_map(f["alpha"]) < 0.93)
    assert (a[shadow] > 0.5).mean() < 0.01


def test_no_plate_falls_back_to_a_fitted_wall(synth):
    f = synth.frame(1.0)
    a = m.Matter().alpha(f["image"], f["seg"])
    assert m.iou(a, f["alpha"]) >= 0.95


def test_mask_gate_removes_marks_on_the_wall(synth, plate):
    f = synth.frame(1.0)
    img = f["image"].copy()
    img[40:70, 40:80] = [0.2, 0.2, 0.25]   # a dark picture frame / light switch far from the person
    a = m.Matter(plate=plate).alpha(img, f["seg"])
    assert a[40:70, 40:80].max() < 0.05
    a0 = m.Matter(plate=plate).alpha(img, None)
    assert a0[45:65, 45:75].mean() > 0.9, "without a mask the key alone keeps it (documented limitation)"


def test_still_subject_does_not_flicker(plate):
    s = Synth(640, 360, motion=0.0)
    out = {}
    for temporal in (0.0, 0.55):
        mt = m.Matter(params=m.KeyParams(temporal=temporal), plate=s.plate())
        al, gt = [], None
        for f in s.frames(14):
            al.append(mt.alpha(f["image"], f["seg"]))
            gt = f["alpha"]
        out[temporal] = m.flicker(al, m.edge_band(gt, 3))
    assert out[0.55] < 0.01
    assert out[0.55] < out[0.0] * 0.6, out


def test_moving_subject_does_not_ghost():
    s = Synth(640, 360, motion=1.0)
    mt = m.Matter(plate=s.plate())
    worst = 1.0
    for f in s.frames(24):
        worst = min(worst, m.iou(mt.alpha(f["image"], f["seg"]), f["alpha"]))
    assert worst >= 0.97


def test_dehalo_removes_the_white_fringe(synth, plate):
    f = synth.frame(1.0)
    mt = m.Matter(plate=plate)
    a = mt.alpha(f["image"], f["seg"])
    fg = mt.foreground(f["image"], a)
    edge = (a > 0.1) & (a < 0.9) & ~f["shirt"]
    # on the edge the un-mixed colour is darker than the raw pixel (the wall's white taken out), towards the true colour
    raw_err = np.abs(f["image"][edge] - f["fg"][edge]).mean()
    fixed_err = np.abs(fg[edge] - f["fg"][edge]).mean()
    assert fixed_err < raw_err * 0.7, (raw_err, fixed_err)


def test_filters_basic_properties():
    x = np.zeros((20, 30), np.float32); x[5:15, 10:20] = 1
    assert np.allclose(m.box(x, 0), x) and abs(m.box(x, 2).sum() - x.sum()) < 25
    assert m.grey_erode(x, 1).sum() == 8 * 8 and m.grey_dilate(x, 1).sum() == 12 * 12
    assert m.resize(x, 60, 40).shape == (40, 60)
    g = m.guided_filter(x, x, 2, 1e-4)
    assert np.abs(g - x).max() < 0.05  # edge-preserving on its own guide
