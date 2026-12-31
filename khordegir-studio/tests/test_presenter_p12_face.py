"""Camera cutout P12 (docs/camera-cutout.md): his face is never cut, and a watch by the wrist is no "pocket".

The owner's frames (2026-12-31, dim room, Calm study, Balanced): both eyes see-through / dark — his eye whites and
the shadowed sockets matched his grey wall, and the steps that open room-coloured patches cut them (the P11 pockets
pass: an enclosed wall-coloured patch with skin on both sides is exactly what an eye looks like at the model's size).
And a black ragged hole where his watch meets the sleeve. P12:

* a face detector (BlazeFace short range, vendored) gives his face oval; the mask is 1 inside it (face_guard /
  KhHandRoi.faceGuard) and the composite keeps alpha 1 there (face_floor / cutout-gl.js u_faceOv);
* a dark probe counts as a "side" of a pocket (his beard) only near his face — a dark sleeve by a watch does not;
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
WALL = np.array([0.62, 0.61, 0.6], np.float32)       # his light grey wall (a dim room, lifted for the model)
WHITE = np.array([0.63, 0.62, 0.6], np.float32)      # eye whites in that light: the wall's colour
SKIN = np.array([0.7, 0.52, 0.42], np.float32)
DARK = np.array([0.12, 0.1, 0.09], np.float32)       # iris / lashes / a dark sleeve
SHIRT = np.array([0.35, 0.42, 0.38], np.float32)
NODE = subprocess.run(["which", "node"], capture_output=True).returncode == 0


def face_scene(seed: int = 3):
    """640×360: a light grey wall, his head (skin) with two eyes — whites the wall's colour, a dark iris in each — and
    his shirt; the model's mask is sure over the whole head. → (image, true alpha, mask 256×144, eyes region, face oval)."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    head = np.hypot((xx - 320) / 70, (yy - 150) / 95) < 1
    body = (yy > 235) & (np.abs(xx - 320) < 180 - 0.0 * yy)
    eyes = np.zeros((H, W), bool); iris = np.zeros((H, W), bool)
    for ex in (292, 348):
        eyes |= np.hypot((xx - ex) / 22, (yy - 130) / 9) < 1
        iris |= np.hypot(xx - ex, yy - 130) < 4
    a = (head | body).astype(np.float32)
    col = np.where(body[..., None], SHIRT, SKIN)
    col = np.where(eyes[..., None], WHITE, col)
    col = np.where(iris[..., None], DARK, col)
    a = gaussian_filter(a, 0.7)
    img = np.clip(a[..., None] * col + (1 - a[..., None]) * WALL + rng.normal(0, 0.006, (H, W, 3)).astype(np.float32), 0, 1)
    seg = mt.resize(np.clip(gaussian_filter(a, 2.0), 0, 1).astype(np.float32), 256, 144)
    oval = pml.face_oval({"score": 0.9, "box": [0.37, 0.125, 0.26, 0.25], "kp": [[0.456, 0.203], [0.544, 0.203], [0.5, 0.234], [0.5, 0.297]]},
                         (0, 0, 640), W, H)   # a 640-px crop of a 640×360 frame (only its top 360 rows hold the picture)
    return img.astype(np.float32), a, seg, eyes, oval


def _at_mask(region: np.ndarray) -> np.ndarray:
    return mt.resize(region.astype(np.float32), 256, 144) > 0.5


def test_face_oval_covers_the_eyes_not_the_cheek_edge():
    _, _, _, eyes, ov = face_scene()
    inside = pml.near_oval(ov, W, H)
    assert inside[eyes].mean() > 0.97
    cx, cy, rx, ry = ov
    assert 0.03 < rx < 0.12 and 0.1 < ry < 0.4


def test_eyes_matching_the_wall_are_never_opened():
    img, gt, seg, eyes, ov = face_scene()
    rgb = mt.resize(img, 256, 144)
    ek = _at_mask(eyes)
    assert ek.sum() >= 12
    old = pml.pockets(seg, rgb)                         # P11 (no face detector): the eyes are "pockets"
    assert old[ek].mean() < 0.5, old[ek].mean()          # — the owner's see-through eyes
    new = pml.face_guard(pml.pockets(seg, rgb, oval=ov), ov, seg)
    assert new[ek].min() > 0.99, new[ek].min()
    # the final matte (export path) and the composite floor: alpha 1 on the eyes
    m = pml.MlMatter()
    for _ in range(3):
        a = m.alpha(img, new)
    a = pml.face_floor(a, ov, new)
    assert a[eyes].min() > 0.99, a[eyes].min()
    assert a[gt > 0.98].mean() > 0.97
    # the floor is 1 inside the oval, nothing outside it
    f = pml.face_floor(np.zeros((H, W), np.float32), ov)
    assert f[eyes].min() > 0.99 and f[(gt < 0.01)].max() < 0.01


def wrist_scene():
    """Mask-size (256×144) colours: a raised forearm — skin above, a wall-coloured watch face band, a dark sleeve
    below — over the wall; the model is sure over the whole arm. → (mask, rgb, watch region)."""
    mh, mw = 144, 256
    yy, xx = np.mgrid[0:mh, 0:mw]
    arm = (np.abs(xx - 60) < 14) & (yy > 30) & (yy < 140)
    watch = arm & (yy >= 80) & (yy < 88)
    sleeve = arm & (yy >= 88)
    rgb = np.where(arm[..., None], SKIN, WALL)
    rgb = np.where(watch[..., None], WALL * 1.01, rgb)
    rgb = np.where(sleeve[..., None], DARK, rgb)
    m = gaussian_filter(arm.astype(np.float32), 0.6)
    m[arm] = 1.0
    return m.astype(np.float32), rgb.astype(np.float32), watch


def test_turned_head_oval_never_adds_wall():
    """A head in profile: the oval (centred between the eyes and the mouth) reaches past his profile onto the wall —
    the guard raises only cells the model already called him, and the floor follows the guarded mask."""
    img, gt, seg, eyes, ov = face_scene()
    cx, cy, rx, ry = ov
    side = (cx - 1.6 * rx, cy, rx, ry)                    # an oval half over the wall left of his head
    out = pml.face_guard(seg, side, seg)
    wall = _at_mask(gt < 0.01)
    assert out[wall].max() <= seg[wall].max() + 1e-6
    f = pml.face_floor(np.zeros((H, W), np.float32), side, out)
    assert f[gt < 0.01].max() < 0.05


def test_watch_between_hand_and_dark_sleeve_stays():
    m, rgb, watch = wrist_scene()
    old = pml.pockets(m, rgb)                            # P11: skin above + "beard" (dark) below → opened
    assert old[watch].mean() < 0.5, old[watch].mean()
    far_face = (0.7, 0.3, 0.06, 0.15)                    # his face elsewhere: the dark sleeve is no beard
    assert pml.pockets(m, rgb, oval=far_face)[watch].min() > 0.99
    assert pml.pockets(m, rgb, oval=None)[watch].min() > 0.99   # no face found: dark never counts


def _js(fn: str, q: np.ndarray, rgba: np.ndarray, ov) -> np.ndarray:
    src = (PRES / "hand-roi.js").read_text()
    o = "null" if ov is None else json.dumps({"cx": ov[0], "cy": ov[1], "rx": ov[2], "ry": ov[3]})
    prog = ("const vm=require('vm');const g={};vm.runInNewContext(" + json.dumps(src) + ",{globalThis:g,self:g});"
            "const p=Uint8Array.from(" + json.dumps(q.ravel().tolist()) + "),px=Uint8Array.from(" + json.dumps(rgba.ravel().tolist()) + ");"
            f"const ov={o};const pre=Uint8Array.from(p);g.KhHandRoi.pockets(p,px,256,144,null,null,false,null,ov);"
            + ("g.KhHandRoi.faceGuard(p,256,144,ov,pre);" if fn == "guard" else "") + "console.log(JSON.stringify(Array.from(p)));")
    r = subprocess.run(["node", "-"], input=prog, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return np.array(json.loads(r.stdout), np.float32).reshape(144, 256) / 255


def _rgba(rgb):
    return np.concatenate([np.clip(np.round(rgb * 255), 0, 255), np.full((144, 256, 1), 255)], -1).astype(np.uint8)


@pytest.mark.skipif(not NODE, reason="node not installed")
def test_face_guard_js_python_parity():
    img, _, seg, eyes, ov = face_scene()
    q = np.clip(np.round(seg * 255), 0, 255).astype(np.uint8)
    rgba = _rgba(mt.resize(img, 256, 144))
    js = _js("guard", q, rgba, ov)
    py = pml.face_guard(pml.pockets(q.astype(np.float32) / 255, rgba[..., :3].astype(np.float32) / 255, oval=ov), ov, q.astype(np.float32) / 255)
    assert (np.abs(js - py) < 1.5 / 255).mean() > 0.998
    assert js[_at_mask(eyes)].min() > 0.99


@pytest.mark.skipif(not NODE, reason="node not installed")
def test_wrist_js_python_parity():
    m, rgb, watch = wrist_scene()
    q = np.clip(np.round(m * 255), 0, 255).astype(np.uint8)
    rgba = _rgba(rgb)
    for ov in (None, (0.7, 0.3, 0.06, 0.15)):
        js = _js("pockets", q, rgba, ov)
        py = pml.pockets(q.astype(np.float32) / 255, rgba[..., :3].astype(np.float32) / 255, oval=ov)
        assert ((js < 0.5) == (py < 0.5)).mean() > 0.999
        assert js[watch].min() > 0.99


def test_face_detector_is_vendored_and_wired():
    ff = pml.FaceFinder()
    noise = np.random.default_rng(1).uniform(0, 1, (128, 128, 3)).astype(np.float32)
    d = ff(noise)
    assert d is not None and pml.face_oval(d, (0, 0, 128), 128, 128) is None   # no face in noise
    for f in ("segmenter.js", "segmenter-worker.js"):
        s = (PRES / f).read_text()
        assert "blaze_face_short_range.tflite" in s and "faceGuard(" in s
    assert "u_faceOv" in (PRES / "cutout-gl.js").read_text()
    assert "face_floor(" in (PKG_DIR / "presenter_composite.py").read_text()
