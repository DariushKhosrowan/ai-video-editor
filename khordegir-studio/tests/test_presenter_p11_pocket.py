"""Camera cutout P11 (docs/camera-cutout.md): enclosed room pockets between the raised hand and the face.

The owner's frame (2026-12-31): an open hand in front of his chin; the wall between the index finger, the thumb side
and his cheek / beard is closed in on all sides, the person model fills it at ≈ 1.0 and (no valid scan) nothing
downstream reached it — a grey patch of real wall in the virtual room. ``pockets`` (presenter_ml, mirror of
KhHandRoi.pockets in hand-roi.js) opens such a patch at the model's size from the frame's colours:

* the synthetic hand-over-face pocket opens (mask and final alpha), the hand, the face and the beard stay;
* a grey shirt in a grey room under the same hand is not opened (one big patch bordered by shirt, not by skin);
* the JS and the Python versions agree cell for cell.
"""
import json
import subprocess

import numpy as np
import pytest
from scipy.ndimage import gaussian_filter

from khordegir import matting as mt
from khordegir import presenter_ml as pml
from khordegir.project import PKG_DIR

PRES = PKG_DIR / "live_ui" / "presenter"
W, H = 640, 360
WALL = np.array([0.44, 0.43, 0.43], np.float32)
SKIN = np.array([0.76, 0.6, 0.52], np.float32)
BEARD = np.array([0.2, 0.15, 0.13], np.float32)
PINK = np.array([0.8, 0.62, 0.66], np.float32)


def pocket_scene(grey_shirt: bool = False, seed: int = 5):
    """640×360 frame: grey wall, his head (skin, a beard on the jaw) and body on the right, an open hand raised in
    front of his chin from the left — palm low, four fingers up, the index finger touching his cheek at its tip and
    the thumb side reaching his beard at the bottom: the wall between them is closed in on all sides.
    → (image, true alpha, the model's mask 256×144 with the pocket filled at 1.0, the pocket region)."""
    from scipy.ndimage import label
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    head = np.hypot(xx - 400, (yy - 140) * 0.8) < 75
    neck = (np.abs(xx - 400) < 50) & (yy > 180) & (yy < 262)
    head = head | neck
    beard = head & (yy > 185) & (yy < 240)
    body = (yy > 250) & (np.abs(xx - 400) < 170)
    palm = (np.abs(xx - 270) < 50) & (yy > 200) & (yy < 300)
    fingers = np.zeros_like(head)
    for cx in (232, 256, 280):   # three fingers up from the palm, apart from his face
        fingers |= (np.abs(xx - cx) < 9) & (yy > 110) & (yy < 215)
    index = (xx > 304) & (xx < 334) & (yy > 112) & (yy < 300)      # the index finger, its tip on his cheek
    thumb = (xx > 304) & (xx < 372) & (yy > 236) & (yy < 256)      # the thumb side, reaching his beard
    hand = palm | fingers | index | thumb
    a = (head | body | hand).astype(np.float32)
    lab, _ = label(a < 0.5)
    pocket = lab == lab[222, 346]                                    # the wall closed in by finger, cheek and thumb
    assert pocket.sum() < 3000
    col = np.where(beard[..., None], BEARD, SKIN)
    col = np.where((body & ~hand & ~head)[..., None], WALL * 0.98 if grey_shirt else PINK, col)
    if grey_shirt:   # his grey shirt runs up between the hand and the chin (in front of the thumb): the "pocket" is
        # his shirt now, one piece with the rest of it
        up = pocket | ((xx > 340) & (xx < 360) & (yy > 200) & (yy < 262))
        a = np.maximum(a, up.astype(np.float32))
        col = np.where(up[..., None], WALL * 0.98, col)
    a = gaussian_filter(a, 0.7)
    img = np.clip(a[..., None] * col + (1 - a[..., None]) * WALL + rng.normal(0, 0.008, (H, W, 3)).astype(np.float32), 0, 1)
    blob = np.maximum(gaussian_filter(a, 2.0), pocket.astype(np.float32))   # the model fills the closed-in wall
    seg = mt.resize(np.clip(blob, 0, 1).astype(np.float32), 256, 144)
    return img.astype(np.float32), a, seg, pocket


def _at_mask(region: np.ndarray) -> np.ndarray:
    return mt.resize(region.astype(np.float32), 256, 144) > 0.99


def test_pocket_between_hand_and_face_opens():
    img, gt, seg, pocket = pocket_scene()
    rgb = mt.resize(img, 256, 144)
    out = pml.pockets(seg, rgb)
    pk = _at_mask(pocket)
    assert pk.sum() > 12
    assert seg[pk].mean() > 0.9, seg[pk].mean()                 # the model's fill (sanity)
    assert out[pk].mean() < 0.15, out[pk].mean()                # the closed-in wall opens
    sure = _at_mask(gt > 0.99)
    assert (out[sure] >= seg[sure] - 1e-6).mean() > 0.97        # his hand, face and beard stay
    # and in the final matte (export path)
    m0, m1 = pml.MlMatter(), pml.MlMatter()
    for _ in range(3):
        a0, a1 = m0.alpha(img, seg), m1.alpha(img, out)
    inner = pocket & (gaussian_filter(pocket.astype(np.float32), 2.0) > 0.99)
    assert a0[inner].mean() > 0.5, a0[inner].mean()
    assert a1[inner].mean() < 0.2, a1[inner].mean()
    assert a1[gt > 0.98].mean() > 0.97


def test_grey_shirt_under_the_hand_stays():
    img, gt, seg, pocket = pocket_scene(grey_shirt=True)
    out = pml.pockets(seg, mt.resize(img, 256, 144))
    pk = _at_mask(pocket)
    assert out[pk].mean() > 0.9, out[pk].mean()
    body = _at_mask(gt > 0.99)
    assert (out[body] >= seg[body] - 1e-6).mean() > 0.99


@pytest.mark.skipif(subprocess.run(["which", "node"], capture_output=True).returncode != 0, reason="node not installed")
@pytest.mark.parametrize("grey", [False, True])
def test_pockets_js_python_parity(grey):
    img, _, seg, _ = pocket_scene(grey_shirt=grey)
    q = np.clip(np.round(seg * 255), 0, 255).astype(np.uint8)
    rgb = mt.resize(img, 256, 144)
    rgba = np.concatenate([np.clip(np.round(rgb * 255), 0, 255), np.full((144, 256, 1), 255)], -1).astype(np.uint8)
    src = (PRES / "hand-roi.js").read_text()
    prog = ("const vm=require('vm');const g={};vm.runInNewContext(" + json.dumps(src) + ",{globalThis:g,self:g});"
            "const p=Uint8Array.from(" + json.dumps(q.ravel().tolist()) + "),px=Uint8Array.from(" + json.dumps(rgba.ravel().tolist()) + ");"
            "g.KhHandRoi.pockets(p,px,256,144,null,null);console.log(JSON.stringify(Array.from(p)));")
    r = subprocess.run(["node", "-"], input=prog, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    js = np.array(json.loads(r.stdout), np.float32).reshape(144, 256) / 255
    py = pml.pockets(q.astype(np.float32) / 255, rgba[..., :3].astype(np.float32) / 255)
    assert (np.abs(js - py) < 1.5 / 255).mean() > 0.998
    assert ((js < 0.5) == (py < 0.5)).mean() > 0.999


def test_pocket_pass_is_wired_into_both_segmenter_paths():
    seg = (PRES / "segmenter.js").read_text()
    wk = (PRES / "segmenter-worker.js").read_text()
    assert "KhHandRoi.pockets(" in seg and "KhHandRoi.pockets(" in wk
    assert "pockets(" in (PKG_DIR / "presenter_ml.py").read_text()
