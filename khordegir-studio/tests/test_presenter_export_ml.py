"""Export parity (camera-cutout upgrade, docs/camera-cutout.md P5): the export redoes the cutout with the SAME
person-model path as the live engine — the MediaPipe mask fused with the background scan, motion-aware temporal, a
guided filter at the camera's full resolution — and the same Blur background / Dim & blur looks and Presenter polish.

* numpy matte on synthetic footage with exact truth: keeps him, drops the wall, the scan removes a wall patch the model
  kept and never adds his cast shadow, a fast hand never ghosts, the full-resolution edge follows the true line;
* live ↔ export: the same frames through cutout-gl.js (headless Chromium) and presenter_ml give the same matte;
* the real room behind him: opaque, blurred, no halo of his colour; Dim & blur darker and greyer;
* the Renderer end to end with a stand-in model (room look → his room blurred behind him; nobody → the plain camera);
* models: the vendored .tflite runs (mediapipe or ai-edge-litert, skipped when neither is installed), MODNet is
  bundled and found with no network, an RVM install is verified against its pinned sha256 (GPL-3.0: never bundled).
"""
import hashlib
from pathlib import Path

import numpy as np
import pytest

from khordegir import matting as mt
from khordegir import presenter_composite as pc
from khordegir import presenter_ml as pml
from khordegir import presenter_studio as ps
from khordegir.presenter_synth import Synth

W, H = 640, 360


def _iou(a, gt):
    return mt.iou(a, gt)


# ------------------------------------------------------------------------------------------------ the matte
def test_export_ml_matte_keeps_him_and_drops_the_wall():
    s = Synth(w=W, h=H, seed=7)
    fr = [s.frame(1.0 + i / 30) for i in range(6)]
    m = pml.MlMatter()
    for f in fr:
        a = m.alpha(f["image"], f["seg"])
    gt = fr[-1]["alpha"]
    assert _iou(a, gt) >= 0.95, _iou(a, gt)
    shirt = fr[-1]["shirt"] > 0.5
    assert ((a > 0.5) & shirt).sum() / shirt.sum() >= 0.9
    assert (a[gt < 0.02] > 0.5).mean() < 0.01


def test_export_scan_removes_the_kept_patch_and_never_adds_his_shadow():
    s = Synth(w=W, h=H, seed=11, motion=0.2)
    fr = [s.frame(1.0 + i / 30) for i in range(6)]
    masks = []
    for f in fr:
        mk = f["seg"].copy()
        mh, mw = mk.shape
        mk[int(mh * 0.35):int(mh * 0.75), int(mw * 0.05):int(mw * 0.22)] = 0.85
        masks.append(mk)
    no, scan = pml.MlMatter(), pml.MlMatter(plate=s.plate())
    for f, mk in zip(fr, masks):
        a0, a1 = no.alpha(f["image"], mk), scan.alpha(f["image"], mk)
    gt = fr[-1]["alpha"]
    patch = np.zeros_like(gt, bool)
    patch[int(H * 0.38):int(H * 0.72), int(W * 0.07):int(W * 0.2)] = True
    patch &= gt < 0.02
    assert a0[patch].mean() > 0.5 and a1[patch].mean() < 0.1, (a0[patch].mean(), a1[patch].mean())
    # Synth casts a soft shadow of him on the wall: with the scan it must not come back as a band beside him
    s2 = Synth(w=W, h=H, seed=7)
    fr2 = [s2.frame(1.0 + i / 30) for i in range(6)]
    m0, m1 = pml.MlMatter(), pml.MlMatter(plate=s2.plate())
    for f in fr2:
        b0, b1 = m0.alpha(f["image"], f["seg"]), m1.alpha(f["image"], f["seg"])
    g2 = fr2[-1]["alpha"]
    assert _iou(b1, g2) >= _iou(b0, g2) - 0.002 and _iou(b1, g2) >= 0.975, (_iou(b0, g2), _iou(b1, g2))


def test_export_fast_hand_never_ghosts():
    s = Synth(w=W, h=H, seed=5, motion=0.0)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    m = pml.MlMatter(params={"mlTemporal": 0.8})
    ghosts, prev = [], None
    for i in range(10):
        f = s.frame(1.0)
        cx, cy = W * (0.12 + 0.07 * i), H * 0.3
        d = np.clip(1.0 - (np.hypot(xx - cx, yy - cy) - 38) / 1.5, 0, 1)
        img = f["image"] * (1 - d[..., None]) + np.array([0.78, 0.58, 0.46], np.float32) * d[..., None]
        gt = np.maximum(f["alpha"], d)
        a = m.alpha(img, mt.resize(gt, 256, 144))
        if prev is not None and i >= 3:
            left = (prev > 0.5) & (mt.grey_dilate(gt, 3) < 0.02)
            if left.sum() >= 200:
                ghosts.append(float(a[left].mean()))
            assert a[gt > 0.98].mean() > 0.9
        prev = gt
    assert len(ghosts) >= 5 and max(ghosts) < 0.08, ghosts


def test_export_edges_full_resolution_not_stair_stepped():
    H2, W2 = 720, 1280
    yy, xx = np.mgrid[0:H2, 0:W2].astype(np.float32)
    edge = np.clip((xx - (W2 * 0.3 + yy * 0.45)) / 1.2 + 0.5, 0, 1)
    img = (0.9 * (1 - edge[..., None]) + np.array([0.2, 0.22, 0.3], np.float32) * edge[..., None]).astype(np.float32)
    seg = mt.resize(edge, 256, 144)
    m = pml.MlMatter()
    for _ in range(3):
        a = m.alpha(img, seg)
    assert a.shape == (H2, W2)
    errs = []
    for y in range(100, 620, 3):
        row = a[y]
        xs = np.where((row[:-1] < 0.5) & (row[1:] >= 0.5))[0]
        if len(xs):
            errs.append(abs(xs[0] + 0.5 - (W2 * 0.3 + y * 0.45)))
    assert len(errs) > 100 and np.percentile(errs, 95) < 1.6, np.percentile(errs, 95)


# ------------------------------------------------------------------------------------------------ live ↔ export
def test_live_and_export_give_the_same_matte():
    pw = pytest.importorskip("playwright.sync_api")
    import os
    if os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1":
        pytest.skip("browser tests off")
    import sys
    sys.path.insert(0, str(Path(__file__).parent))
    import test_presenter_ml_matte as T  # noqa: E402
    s = Synth(w=W, h=H, seed=7)
    fr = [s.frame(1.0 + i / 30) for i in range(6)]
    plate = s.plate()
    with pw.sync_playwright() as p:
        b = p.chromium.launch(args=T.ARGS)
        try:
            live, _, _ = T._run(b, [f["image"] for f in fr], [f["seg"] for f in fr], W, H, {"matte": "ml"}, plate=plate)
        finally:
            b.close()
    m = pml.MlMatter(plate=plate)
    for f in fr:
        ex = m.alpha(f["image"], f["seg"])
    gt = fr[-1]["alpha"]
    # live readAlpha is the processing-size matte (q = Ā·I + B̄) before the edge smoothstep; compare the shapes
    assert _iou(ex, live[-1]) >= 0.97, _iou(ex, live[-1])
    assert abs(_iou(ex, gt) - _iou(live[-1], gt)) < 0.02, (_iou(ex, gt), _iou(live[-1], gt))


# ------------------------------------------------------------------------------------------------ room looks
def _busy(seed=9):
    s = Synth(w=W, h=H, seed=seed, motion=0.0)
    fr = [s.frame(1.0) for _ in range(5)]
    yy, xx = np.mgrid[0:H, 0:W]
    stripes = (((xx // 6) % 2) * 0.25).astype(np.float32)[..., None]
    return [(np.clip(f["image"] - stripes * (1 - f["alpha"][..., None]), 0, 1), f) for f in fr]


def test_room_blur_is_blurred_without_halo_and_dim_is_darker():
    seq = _busy()
    m, rb = pml.MlMatter(), pml.RoomBlur()
    for img, f in seq:
        a = m.alpha(img, f["seg"])
        room = rb(img, a, "blur", {"bgBlur": 0.6}, 0.0)
    gt = seq[-1][1]["alpha"]
    out = room * (1 - a[..., None]) + seq[-1][0] * a[..., None]
    lum = out.mean(-1)
    far = (gt < 0.01) & (mt.grey_dilate(gt, 20) < 0.01)
    assert np.abs(lum - mt.box(lum, 3))[far].mean() < 0.01            # the 6-px stripes are gone
    ring = (gt < 0.01) & (mt.grey_dilate(gt, 6) > 0.5)
    ref = (gt < 0.01) & (mt.grey_dilate(gt, 20) > 0.5) & ~(mt.grey_dilate(gt, 12) > 0.5)
    assert lum[ring].mean() > lum[ref].mean() - 0.06, (lum[ring].mean(), lum[ref].mean())
    dim = pml.RoomBlur()(seq[-1][0], a, "dim", {"bgBlur": 0.75, "bgDim": 0.5, "bgDesat": 0.6}, 0.6)
    sat = lambda x: (x.max(-1) - x.min(-1))[far].mean()
    assert dim[far].mean() < room[far].mean() * 0.7 and sat(dim) <= sat(room) + 1e-3


def test_polish_is_gentle_and_only_on_him():
    rng = np.random.default_rng(1)
    img = np.clip(0.55 + rng.normal(0, 0.02, (H, W, 3)), 0, 1).astype(np.float32)
    a = np.zeros((H, W), np.float32)
    a[60:, 200:440] = 1
    out = pml.polish(img, a, 0.6, (0.5, 0.35, 0.1))
    assert np.allclose(out[a < 0.01], img[a < 0.01])                   # the room is untouched
    inside = mt.grey_erode(a, 4) > 0.99
    hp = lambda x: np.abs(mt.luma(x) - mt.box(mt.luma(x), 2))[inside].mean()
    assert hp(out) <= hp(img) * 1.02                                    # never sharpened noise …
    assert abs(out[inside].mean() - img[inside].mean()) < 0.05         # … not a different picture


# ------------------------------------------------------------------------------------------------ the renderer
class _FakeModel:
    """Stands in for the person model: the true matte at the model's size."""
    def __init__(self, seq):
        self.seq, self.i = seq, 0

    def __call__(self, frame):
        g = self.seq[min(self.i, len(self.seq) - 1)]
        self.i += 1
        return mt.resize(g, 256, 144)


def test_renderer_room_look_end_to_end_and_nobody_shows_the_camera():
    seq = _busy()
    side = {"params": {}}
    data = {"edit_style": "calm"}
    model = _FakeModel([f["alpha"] for _, f in seq] * 3)
    r = pc.Renderer(data, side, None, model, None, (W, H), 30.0, "hq", engine="mediapipe")
    state = {"look": "blur-room", "layout": "full", "bg": "room-blur", "pos": "center"}
    for i in range(len(seq)):
        out = r.frame(seq[i][0], state, None, i / 30)
    assert out.shape == (1080, 1920, 3) and r.matte_kind == "mediapipe"
    # the frame is his room (no black edge) and the room is blurred (no 6-px stripes left far from him)
    assert min(out[:6].mean(), out[:, :6].mean(), out[:, -6:].mean()) > 0.3
    lum = out.mean(-1)
    assert np.abs(lum - mt.box(lum, 4))[:200, :200].mean() < 0.02
    # nobody in the picture for a second: the plain camera eases in, never an empty cut-out
    empty = np.full((H, W, 3), 0.5, np.float32)
    r2 = pc.Renderer({}, side, None, lambda f: np.zeros((144, 256), np.float32), None, (W, H), 10.0, "hq", engine="mediapipe")
    st2 = {"look": "corner-bubble", "layout": "corner", "bg": "none", "pos": "br"}
    stage = np.zeros((1080, 1920, 3), np.float32)
    for i in range(40):
        o2 = r2.frame(empty, st2, stage, i / 10)
    assert r2.whole > 0.9
    assert o2[700:1080, 1400:1920].mean() > 0.2                        # the corner shows the (grey) camera


def test_look_carries_the_recorded_camera_panel_choices():
    lk = pc.Look("blur-room", None, {"bgBlur": 0.9, "polishOn": False, "edgeSoft": 1.0, "matte": "ml"})
    assert lk.matte == "ml" and lk.polish == 0 and lk.ml["bgBlur"] == 0.9 and lk.ml["edgeLo"] == 0
    assert pc.Look("dark-studio", None, {"matte": "key"}).matte == "key"
    assert pc.Look("corner-bubble").polish == pytest.approx(0.6)


# ------------------------------------------------------------------------------------------------ models
def test_person_model_runs_the_vendored_tflite():
    try:
        m = pml.MediaPipeModel("landscape")
    except RuntimeError as e:
        pytest.skip(str(e))
    s = Synth(w=1280, h=720, seed=3)
    f = s.frame(1.0)
    mk = m(f["image"])
    assert mk.ndim == 2 and mk.dtype == np.float32 and 0 <= mk.min() and mk.max() <= 1


def test_modnet_is_bundled_and_needs_no_network(monkeypatch, tmp_path):
    monkeypatch.setenv("KHORDEGIR_MODELS_DIR", str(tmp_path))
    monkeypatch.setenv("KHORDEGIR_NO_MODEL_DOWNLOAD", "1")
    p = pc.fetch_model(allow_download=False)
    assert p == pc.BUNDLED_MODNET and p.is_file()
    table = (p.parent / "MODELS.md").read_text(encoding="utf-8")
    assert pc.MODEL_SHA256 in table and "Apache-2.0" in table and "GPL-3.0" in table


def test_rvm_is_never_bundled_and_its_install_is_verified(monkeypatch, tmp_path):
    root = Path(pc.__file__).resolve().parents[1]
    assert not list(root.rglob("rvm_*.onnx")), "RVM is GPL-3.0: it must never ship in the repo"
    monkeypatch.setenv("KHORDEGIR_MODELS_DIR", str(tmp_path / "models"))
    assert pml.rvm_path() is None
    fake = tmp_path / "rvm.onnx"
    fake.write_bytes(b"not the model")
    with pytest.raises(RuntimeError):
        pml.install_rvm("fp16", lambda m: None, fake)
    assert pml.rvm_path() is None and not (tmp_path / "models" / "rvm_mobilenetv3_fp16.onnx").exists()
    # the right bytes install (pin swapped for the fake file's hash for the test)
    monkeypatch.setitem(pml.RVM, "fp16", dict(pml.RVM["fp16"], sha256=hashlib.sha256(b"not the model").hexdigest()))
    dst = pml.install_rvm("fp16", lambda m: None, fake)
    assert dst.is_file() and pml.rvm_path("fp16") == dst


def test_engine_choice_falls_back_cleanly(monkeypatch, tmp_path):
    monkeypatch.setenv("KHORDEGIR_MODELS_DIR", str(tmp_path))
    logs = []
    kind, model = pml.load_engine("key", logs.append)
    assert kind == "key" and model is None
    kind, model = pml.load_engine("rvm", logs.append)        # not installed → the person model (or MODNet / key)
    assert kind in ("mediapipe", "modnet", "key")
    assert any("RVM is not installed" in m for m in logs)


# ------------------------------------------------------------------------------------------------ hand gap (P8)
def hand_gap_scene(seed=3):
    """The owner's frame (P8, docs/camera-cutout.md): an open hand raised beside his head in front of a bright wall.
    → (image 640×360, true alpha, the model's mask 256×144 with its blob: the wall between hand and head at 0.8,
    the gap region box, the old room's scan = a stale plate from another room)."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    wall = np.array([0.86, 0.86, 0.84], np.float32) * (0.92 + 0.08 * (1 - yy / H))[..., None]
    head = np.hypot(xx - 420, (yy - 150) * 0.85) < 62
    body = (yy > 230) & (np.abs(xx - 420) < 150 - (360 - yy) * 0.2)
    arm = (np.abs(xx - (250 + (yy - 120) * 0.25)) < 18) & (yy > 120) & (yy < 300)
    palm = (np.abs(xx - 255) < 34) & (yy > 60) & (yy < 150)
    a = (head | body | arm | palm).astype(np.float32)
    from scipy.ndimage import gaussian_filter
    a = gaussian_filter(a, 0.7)
    skin, shirt = np.array([0.72, 0.52, 0.42], np.float32), np.array([0.16, 0.17, 0.2], np.float32)
    person = np.where(body[..., None], shirt, skin)
    img = np.clip(a[..., None] * person + (1 - a[..., None]) * wall + rng.normal(0, 0.01, (H, W, 3)).astype(np.float32), 0, 1)
    gap = (xx > 300) & (xx < 352) & (yy > 70) & (yy < 200)          # wall between the hand and the head
    blob = np.maximum(gaussian_filter(a, 6), gap * 0.8)                   # the 256×144 model blurs them into one
    seg = mt.resize(np.clip(blob, 0, 1).astype(np.float32), 256, 144)
    stale = np.clip(np.stack([0.45 + 0.3 * ((xx // 40) % 2), 0.42 + 0.0 * xx, 0.38 + 0.2 * ((yy // 30) % 2)], -1), 0, 1).astype(np.float32)
    return img.astype(np.float32), a, seg, gap & (a < 0.02), stale


def test_export_colour_choke_opens_the_gap_between_hand_and_head():
    img, gt, seg, gap, _ = hand_gap_scene()
    a0 = a1 = None
    m0, m1 = pml.MlMatter(params={"colorChoke": 0, "colorKey": 0}), pml.MlMatter()
    for _ in range(3):
        a0, a1 = m0.alpha(img, seg), m1.alpha(img, seg)
    assert a0[gap].mean() > 0.5, a0[gap].mean()                          # the model's blob shows without it (sanity)
    assert a1[gap].mean() < 0.3, a1[gap].mean()                          # most of the wall between hand and head goes
    assert a1[gt > 0.98].mean() > 0.97                                   # the hand and the head stay whole
    # and on the standard synthetic person (white shirt on a white wall) it thins nothing
    s = Synth(w=W, h=H, seed=7)
    fr = [s.frame(1.0 + i / 30) for i in range(5)]
    n0, n1 = pml.MlMatter(params={"colorChoke": 0}), pml.MlMatter()
    for f in fr:
        b0, b1 = n0.alpha(f["image"], f["seg"]), n1.alpha(f["image"], f["seg"])
    g = fr[-1]["alpha"]
    assert _iou(b1, g) >= _iou(b0, g) - 0.001, (_iou(b0, g), _iou(b1, g))
    shirt = fr[-1]["shirt"] > 0.5
    assert ((b1 > 0.5) & shirt).sum() / shirt.sum() >= 0.9


def test_export_stale_scan_never_adds_the_wall():
    """A scan from another room / camera ("room calibrated" from before): it differs from the wall everywhere, so the
    old rule ADDED the wall inside the model's band (the grey patch between his hand and head). The scan's own sure
    room no longer matches it → it adds nothing; the person model decides."""
    img, gt, seg, gap, stale = hand_gap_scene()
    full = mt.resize(seg, W, H)
    full[70:200, 300:352] = np.minimum(full[70:200, 300:352], 0.45)       # the model is unsure in the gap
    weak = mt.resize(full, 256, 144)
    m0, m1 = pml.MlMatter(params={"colorChoke": 0}), pml.MlMatter(plate=stale, params={"colorChoke": 0})
    for _ in range(4):
        a0, a1 = m0.alpha(img, weak), m1.alpha(img, weak)
    assert a1[gap].mean() <= a0[gap].mean() + 0.05, (a0[gap].mean(), a1[gap].mean())
    assert a1[gap].mean() < 0.15, a1[gap].mean()                         # the old rule added ~0.33 here
    assert _iou(a1, gt) >= 0.97, _iou(a1, gt)
