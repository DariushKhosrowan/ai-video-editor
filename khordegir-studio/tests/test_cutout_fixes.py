"""Cutout fixes (docs/CAMERA-SETTINGS-PLAN.md, phase 4 — audit A17):

* chair back beside the shoulder: the person-mask gate is decided per connected region of the key (matting.gate_cells
  = cutout-gl.js KhCutout.regionalGate), not for the whole frame — a big non-person object no longer switches it off;
  a model that found just a head still keeps the body;
* segTrust auto-tune from the calibrate shot (matting.tune_seg_trust = KhCutout.tuneTrust);
* the live dark-hair lighter rim (cutout-gl.js u_hairRim) — measured in headless Chromium on synthetic footage with a
  camera-soft edge, before / after.
"""
import base64
import json
import os
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from khordegir import matting as mt
from khordegir.presenter_synth import Synth

ROOT = Path(__file__).resolve().parents[1]
CUT = ROOT / "khordegir" / "live_ui" / "presenter" / "cutout-gl.js"


def _node(expr):
    if not shutil.which("node"):
        pytest.skip("node not installed")
    js = ("const vm=require('vm'),fs=require('fs');const ctx={console,Math,Float32Array,Uint8Array,Int32Array,Array,Object,JSON,window:undefined};ctx.globalThis=ctx;"
          "vm.createContext(ctx);vm.runInContext(fs.readFileSync(%s,'utf8'),ctx);const K=ctx.KhCutout;process.stdout.write(JSON.stringify((%s)));") % (json.dumps(str(CUT)), expr)
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=30, cwd="/tmp")
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def _km(k, m):
    """32×18 cells → the stats read-out layout (RGBA, R = key, G = mask), row 0 first."""
    out = np.zeros((18, 32, 4), np.uint8)
    out[..., 0] = np.where(k, 255, 0)
    out[..., 1] = np.where(m, 255, 0)
    return out.ravel().tolist()


def _cells(person=True, chair=None, head_only=False):
    k = np.zeros((18, 32), bool)
    m = np.zeros((18, 32), bool)
    k[4:18, 12:20] = True                     # the person (head + body)
    if head_only:
        m[4:8, 14:18] = True                  # the model found just the head
    elif person:
        m[4:18, 12:20] = True
    if chair == "apart":
        k[6:18, 22:31] = True                 # a big chair back, not touching him
    elif chair == "touching":
        k[6:18, 20:29] = True                 # a big chair back right against the shoulder
    return k, m


@pytest.mark.parametrize("case", ["apart", "touching"])
def test_chair_back_is_cut_by_the_mask(case):
    k, m = _cells(chair=case)
    old_agree = (k & m).sum() / k.sum()
    assert old_agree < 0.6                     # the old global rule switched the gate off for the whole frame here
    w = mt.gate_cells(k, m)
    assert w[6:18, 23:29].min() == 1.0         # chair cells: the mask may cut them
    assert w[4:18, 12:20].min() == 1.0


def test_head_only_model_keeps_the_body():
    k, m = _cells(head_only=True)
    w = mt.gate_cells(k, m)
    assert w[8:18, 12:20].max() == 0.0          # the body region: not gated (kept by the key)


def test_no_agreement_anywhere_falls_back_to_no_gate():
    k, _ = _cells()
    w = mt.gate_cells(k, np.zeros_like(k))
    assert w.max() == 0.0


@pytest.mark.parametrize("case", [dict(chair="apart"), dict(chair="touching"), dict(head_only=True), dict(person=False)])
def test_js_regional_gate_equals_python(case):
    k, m = _cells(**case)
    js = _node(f"Array.from(K.regionalGate({json.dumps(_km(k, m))}, 32, 18).w)")
    assert np.array_equal(np.array(js, np.float32).reshape(18, 32), mt.gate_cells(k, m))


def test_fuse_parts_cuts_the_chair_back_at_full_resolution():
    h, w = 360, 640
    key = np.zeros((h, w), np.float32)
    seg = np.zeros((h, w), np.float32)
    key[80:, 240:400] = 1.0
    seg[80:, 240:400] = 1.0                     # the model has him
    key[180:, 400:540] = 1.0                    # chair back against his shoulder, the key sees it
    strong = key > 0.5
    a, _ = mt.fuse_parts(key, seg, mt.KeyParams(), strong)
    assert a[250:, 450:540].mean() < 0.05       # chair gone (before: kept at 1.0)
    assert a[120:, 260:380].mean() > 0.98       # he is whole
    # the model found just his head: the body is kept by the key
    seg2 = np.zeros_like(seg)
    seg2[80:150, 280:360] = 1.0
    a2, _ = mt.fuse_parts(key, seg2, mt.KeyParams(), strong)
    assert a2[200:, 260:380].mean() > 0.95


def test_tune_seg_trust_from_the_calibrate_shot():
    k, m = _cells()
    base = mt.tune_seg_trust(k, m, 0.6)
    assert base["holes"] == 0 and base["trust"] == 0.6
    k2 = k.copy()
    k2[9:14, 14:18] = False                     # white shirt: the key calls the middle of him "wall"
    r = mt.tune_seg_trust(k2, m, 0.6)
    assert r["holes"] > 0.2 and r["trust"] > 0.85
    m3 = m.copy()
    m3[3:18, 10:22] = True                      # the model spills a cell onto the wall all round
    r3 = mt.tune_seg_trust(k, m3, 0.6)
    assert r3["spill"] > 0.45 and r3["trust"] < 0.6
    assert mt.tune_seg_trust(np.zeros_like(k), np.zeros_like(m)) is None
    for kk, mm in ((k, m), (k2, m), (k, m3)):
        js = _node(f"K.tuneTrust({json.dumps(_km(kk, mm))}, 0.6)")
        py = mt.tune_seg_trust(kk, mm, 0.6)
        assert js == py, (js, py)


# ------------------------------------------------------------------ live: dark-hair rim + chair in the engine
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
browser_only = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
ARGS = ["--autoplay-policy=no-user-gesture-required", "--no-proxy-server", "--enable-unsafe-swiftshader", "--use-angle=swiftshader", "--ignore-gpu-blocklist"]
W, H = 640, 360


def _png(arr):
    import io
    from PIL import Image
    b = io.BytesIO()
    Image.fromarray(np.clip(arr * 255 + 0.5, 0, 255).astype(np.uint8)).save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


_RUN = """async ([frames, plate, masks, w, h, params]) => {
  const load = (u) => new Promise((r, j) => { const i = new Image(); i.onload = () => r(i); i.onerror = j; i.src = u; });
  const c = document.createElement("canvas"); c.width = w; c.height = h; document.body.appendChild(c);
  const e = new KhCutout(c, { procW: w, procH: h, preserve: true });
  e.setParams(params); e.setPlate(await load(plate)); e.setOpacity(1); e.setBackground(null, [0, 0, 0]);
  e.setRect({ x: 0, y: 0, w: 1920, h: 1080 });
  for (let i = 0; i < frames.length; i++) {
    e.setSource(await load(frames[i]));
    const m = masks[i]; e.setMask(Uint8Array.from(atob(m[0]), (ch) => ch.charCodeAt(0)), m[1], m[2]);
    e.render();
  }
  const alpha = Array.from(e.readAlpha());
  const gl = e.gl, px = new Uint8Array(w * h * 4); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
  return { alpha, rgba: Array.from(px), gate: e.gateInfo || null };
}"""


@pytest.fixture(scope="module")
def browser():
    if not _HAVE_PW:
        pytest.skip("playwright not installed")
    with sync_playwright() as p:
        b = p.chromium.launch(args=ARGS)
        yield b
        b.close()


def _soft(img, sigma=1.1):
    """A webcam's own softness (the lens + demosaic): the wall bleeds into the outermost hair pixels."""
    k = np.exp(-0.5 * (np.arange(-3, 4) / sigma) ** 2)
    k /= k.sum()
    out = img.copy()
    for ax in (0, 1):
        out = sum(np.roll(out, i - 3, axis=ax) * k[i] for i in range(7))
    return out.astype(np.float32)


def _run(browser, frames, plate, masks, params):
    page = browser.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.set_content("<html><body style='margin:0;background:#000'></body></html>")
    page.add_script_tag(path=str(CUT))
    enc = [[base64.b64encode((np.clip(m, 0, 1) * 255).astype(np.uint8).tobytes()).decode(), m.shape[1], m.shape[0]] for m in masks]
    r = page.evaluate(_RUN, [[_png(f) for f in frames], _png(plate), enc, W, H, params])
    page.close()
    assert not errs, errs
    a = np.array(r["alpha"], np.float32).reshape(H, W) / 255.0
    rgba = np.array(r["rgba"], np.float32).reshape(H, W, 4)[::-1] / 255.0
    return a, rgba, r["gate"]


def _hair_scene(n=6):
    s = Synth(w=W, h=H, seed=5)
    frames, masks, gts = [], [], []
    for i in range(n):
        f = s.frame(i / 30.0)
        frames.append(_soft(f["image"]))
        masks.append(f["alpha"][::2, ::2] > 0.5)       # a good person mask (the model)
        gts.append(f)
    return s, frames, [m.astype(np.float32) for m in masks], gts


@browser_only
def test_live_dark_hair_has_no_lighter_rim(browser):
    """The camera's softness makes the outermost dark-hair pixels lighter than the hair (wall mixed in, +0.08 luma on
    this footage); the live cutout must not show that rim. The relight / rim light / wrap / polish are off so only the
    edge colour is measured. (On this synthetic footage the existing edge guard already removes it; the extra u_hairRim
    un-mix targets the real-camera case where the model calls those pixels sure — it must never make things worse.)"""
    s, frames, masks, gts = _hair_scene()
    plate = s.plate()
    gt = gts[-1]
    hair = gt["hair"] & (gt["alpha"] > 0.6)
    er = mt.grey_erode(gt["alpha"].astype(np.float32), 3) > 0.5
    rim, inner = hair & ~er, hair & er
    yw = np.array([0.299, 0.587, 0.114], np.float32)
    yin = frames[-1] @ yw
    assert yin[rim].mean() - yin[inner].mean() > 0.05          # the camera picture has the light rim
    neutral = {"wrap": 0, "rim": 0, "lightStrength": 0, "grain": 0, "polishOn": False, "autoMatch": 0, "shadowAmt": 0}
    res = {}
    for k, hr in (("off", 0.0), ("on", 1.0)):
        a, rgba, _ = _run(browser, frames, plate, masks, dict(neutral, hairRim=hr))
        keep = rgba[..., 3] > 0.5
        col = rgba[..., :3] / np.maximum(rgba[..., 3:4], 1e-3)
        y = col @ yw
        res[k] = float(y[rim & keep].mean() - y[inner & keep].mean())
    assert res["on"] < 0.02, res                                # no lighter rim
    assert res["on"] <= res["off"] + 0.005, res                 # the hair-rim un-mix never lightens it


@browser_only
def test_live_engine_cuts_a_chair_back_beside_the_shoulder(browser):
    s, frames, masks, gts = _hair_scene(8)
    plate = s.plate()
    chair = np.zeros((H, W), bool)
    chair[170:, 470:600] = True                        # a dark chair back against his right shoulder
    frames = [np.where(chair[..., None], np.array([0.16, 0.12, 0.13], np.float32), f) for f in frames]
    a, _, gate = _run(browser, frames, plate, masks, {})
    assert a[chair].mean() < 0.1, (a[chair].mean(), gate)
    assert a[gts[-1]["alpha"] > 0.95].mean() > 0.9
