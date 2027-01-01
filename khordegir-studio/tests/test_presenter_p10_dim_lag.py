"""Camera cutout P10 (docs/camera-cutout.md): dim-room hands, the hand detail floor, slow-computer mode, default model.

* mask floor: a dim room's multiclass mask gives the wall 0.04…0.15 — its level is found (≈ 0 in a lit room);
* colour key: with that floor the wall between the hand and the head opens in a dim room;
* the hand detail pass may not cut a hole where the full mask is sure (the dark watch read as room);
* lag mode is motion-compensated (FS_FLOW) and Auto = Balanced (square) in segmenter.js.
"""
import numpy as np

from khordegir import presenter_ml as pml
from khordegir.project import PKG_DIR
from test_presenter_export_ml import hand_gap_scene

PRES = PKG_DIR / "live_ui" / "presenter"


def test_mask_floor_finds_a_dim_rooms_wall_level_and_none_in_a_lit_room():
    lit = np.zeros((144, 256), np.float32); lit[40:, 100:180] = 1.0
    dim = lit * 0.9 + 0.1
    assert pml.mask_floor(lit) < 0.01
    assert 0.08 < pml.mask_floor(dim) < 0.12
    assert pml.mask_floor(np.full((10, 10), 0.6, np.float32)) <= 0.2 + 1e-6


def test_colour_key_opens_the_hand_head_gap_in_a_dim_room():
    img, gt, seg, gap, _ = hand_gap_scene()
    img = img * 0.25                                   # the lamp off: everything a quarter as bright
    seg = np.clip(seg * 0.88 + 0.1, 0, 1)              # and the model's wall floor at 0.1
    m0, m1 = pml.MlMatter(params={"colorChoke": 0, "colorKey": 0}), pml.MlMatter()
    for _ in range(3):
        a0, a1 = m0.alpha(img, seg), m1.alpha(img, seg)
    assert a0[gap].mean() > 0.5, a0[gap].mean()
    assert a1[gap].mean() < 0.3, a1[gap].mean()
    assert a1[gt > 0.98].mean() > 0.95                 # he stays


def test_hand_detail_pass_cannot_hole_a_sure_forearm():
    m = np.zeros((144, 256), np.float32); m[30:144, 60:140] = 1.0
    m2 = np.ones((256, 256), np.float32); m2[100:160, 100:160] = 0.0   # the crop model's hole (a dark watch)
    W, H = 1280, 720
    box = (300, 200, 400)
    out = pml.merge_roi(m, m2, box, W, H)
    fx = 640 / W
    cx, cy = int((300 + 130 * 400 / 256) * fx), int((200 + 130 * 400 / 256) * fx)
    assert out[cy, cx] > 0.9, out[cy, cx]


def test_lag_mode_is_motion_compensated_and_auto_picks_by_gpu():
    gl = (PRES / "cutout-gl.js").read_text()
    assert "const FS_FLOW" in gl and "u_hasFlow" in gl and "KhCutout.maskFloor" in gl and "u_keyT" in gl
    seg = (PRES / "segmenter.js").read_text()
    # P11: Auto = Best (multiclass) again on a real GPU (its 0.4 cut passes the grey-room gate), Balanced without one
    assert 'const model = auto ? (opts.gpu === false ? "square" : "multiclass") : opts.model;' in seg
    assert 'KhSegmenterWorker.create(base, url, "multiclass", "require")' in seg
