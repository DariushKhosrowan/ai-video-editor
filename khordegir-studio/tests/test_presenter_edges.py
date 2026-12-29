"""Edge regressions found on the real-footage stills (shots/): no dark ring on dark hair, no white fringe where a soft
edge still shows the wall, no blown-out face when dark clothes pull the mean down, fractional placement rects."""
import numpy as np

from khordegir import matting as m
from khordegir import presenter_composite as pc


def _scene(h=120, w=160):
    wall = np.full((h, w, 3), 0.9, np.float32)
    hair = np.array([0.08, 0.07, 0.06], np.float32)
    gt = np.zeros((h, w), np.float32)
    gt[:, 60:] = 1.0
    gt[:, 58:60] = 0.5
    img = gt[..., None] * hair + (1 - gt[..., None]) * wall
    return img, wall, gt, hair


def test_dark_hair_edge_with_underestimated_alpha_is_not_black():
    img, wall, gt, hair = _scene()
    a = gt.copy()
    a[:, 60:63] = 0.45  # the matte edge sits a little inside the hair
    f = m.unmix_edges(img, a, wall, 1.0)
    band = f[:, 60:63]
    assert band.min() > 0.03  # the plain un-mix gives (hair − 0.55·wall)/0.45 < 0 → clipped to black
    assert np.abs(band - hair).max() < 0.1  # it takes the hair's own colour


def test_soft_edge_over_plain_wall_takes_the_person_colour_not_the_wall():
    img, wall, gt, hair = _scene()
    a = gt.copy()
    a[:, 52:58] = 0.4  # alpha spilled onto pixels that are pure wall
    f = m.unmix_edges(img, a, wall, 1.0)
    assert m.luma(f[:, 52:58]).max() < 0.3  # not the white wall (a white fringe once composited on a dark set)


def test_white_shirt_edge_stays_white():
    h, w = 120, 160
    wall = np.full((h, w, 3), 0.88, np.float32)
    shirt = np.array([0.96, 0.96, 0.95], np.float32)
    gt = np.zeros((h, w), np.float32); gt[:, 60:] = 1
    img = gt[..., None] * shirt + (1 - gt[..., None]) * wall
    a = gt.copy(); a[:, 57:60] = 0.4
    f = m.unmix_edges(img, a, wall, 1.0)
    assert m.luma(f[:, 57:60]).min() > 0.85


def test_exposure_never_blows_out_a_face_above_dark_clothes():
    h, w = 72, 128
    fr = np.full((h, w, 3), 0.9, np.float32)
    a = np.zeros((h, w), np.float32)
    a[30:, 30:100] = 1; fr[30:, 30:100] = 0.08   # navy sweater: most of the person
    a[8:30, 52:76] = 1; fr[8:30, 52:76] = 0.78    # the face, already bright
    lk = pc.Look("black")
    gr = pc.Grader(); gr.update(fr, a, lk)
    assert 0.78 * 2 ** gr.exp <= 0.92  # the mean alone would ask for about +0.6 stop


def test_place_with_a_fractional_rect_edge():
    p = np.ones((90, 160, 3), np.float32) * 0.5
    a = np.ones((90, 160), np.float32)
    P, A = pc.place(p * a[..., None], a, {"x": 412.37, "y": 61.8, "w": 1012.5, "h": 569.5})
    assert A[300, 900] > 0.99 and A[10, 10] == 0
