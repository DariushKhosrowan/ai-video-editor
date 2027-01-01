"""Camera cutout P9 (docs/camera-cutout.md): hands, lag, the Dim & blur light band, the export engines.

* hand detail pass: KhHandRoi (hand-roi.js) and presenter_ml.hand_roi find the same crop round a raised hand, skip his
  neck; the model's islands (a dark room's lifted noise taken for a body) are dropped — JS and Python agree;
* the un-mix never paints dark specks on his real skin where the matte is too soft (the dark bites along the fingers);
* Dim & blur: no light band of undimmed wall round him (the room taken out of his edge pixels, the soft tail choked);
* lag: with the P9 loop a result is composited the moment it lands and the next camera frame goes out at once — the
  picture trails the camera by the model's run (+ a few ms), not by an extra animation tick;
* export: the multiclass LiteRT fallback reads [-1, 1] and applies a softmax (the P8 bake-off's bug); the export runs
  Best (multiclass) whatever the live CPU choice; BMV2 is bundled (MIT, pinned), chosen first with a fresh scan, and a
  light change (lamp off) sends the frame to the fallback model.
"""
import json
import os
import subprocess

import numpy as np
import pytest

from khordegir import matting as mt
from khordegir import presenter_ml as pml
from khordegir.project import PKG_DIR

PRES = PKG_DIR / "live_ui" / "presenter"

try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except Exception:  # pragma: no cover
    _HAVE_PW = False
browser_only = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
ARGS = ["--no-proxy-server", "--enable-unsafe-swiftshader", "--use-angle=swiftshader", "--ignore-gpu-blocklist"]


def _node(js: str):
    src = (PRES / "hand-roi.js").read_text()
    prog = "const vm=require('vm');const g={};vm.runInNewContext(" + json.dumps(src) + ",{globalThis:g,self:g});const H=g.KhHandRoi;" + js
    out = subprocess.run(["node", "-"], input=prog, capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def _scene():
    """Model-size class maps (256×256 over a 1280×720 frame): a face, his neck under it, a raised hand to the left."""
    mw = mh = 256
    person = np.zeros((mh, mw), np.float32); skin = np.zeros_like(person); face = np.zeros_like(person)
    person[40:256, 100:170] = 1                       # head + body
    face[50:110, 112:158] = 0.9
    skin[112:140, 125:145] = 0.9                       # the neck, right under the face
    person[60:200, 55:85] = 1; skin[60:140, 58:82] = 0.9   # the raised hand + forearm
    return person, skin, face


# ------------------------------------------------------------------------------------------------ hands
@pytest.mark.skipif(subprocess.run(["which", "node"], capture_output=True).returncode != 0, reason="node not installed")
def test_hand_roi_finds_the_raised_hand_not_the_neck_js_and_python_agree():
    person, skin, face = _scene()
    js = _node("const sk=" + json.dumps(skin.round(2).ravel().tolist()) + ",fc=" + json.dumps(face.round(2).ravel().tolist())
               + ",pe=Uint8Array.from(" + json.dumps((person * 255).astype(int).ravel().tolist()) + ");"
               + "console.log(JSON.stringify(H.find(sk,pe,256,256,1280,720,fc)));")
    py = pml.hand_roi(skin, person, 1280, 720, face)
    assert js is not None and py is not None
    assert (js["x"], js["y"], js["s"]) == py, (js, py)
    x, y, s = py
    # the crop holds the hand (texels 58..82 → 290..410 px) and not the neck (625..725 px)
    assert x <= 290 and x + s >= 410 and x + s < 625, py
    assert 160 <= s <= 0.62 * 720


@pytest.mark.skipif(subprocess.run(["which", "node"], capture_output=True).returncode != 0, reason="node not installed")
def test_islands_drop_the_noise_blobs_and_keep_him_and_a_cut_off_hand():
    person, skin, face = _scene()
    person[150:190, 220:250] = 1                       # a "person" blob in the dark room's noise: no face, no skin
    person[20:30, 20:28] = 1; skin[20:30, 20:28] = 0.9  # a hand the model cut off his arm: mostly skin → kept
    js = _node("const p=Uint8Array.from(" + json.dumps((person * 255).astype(int).ravel().tolist()) + "),sk=" + json.dumps(skin.ravel().tolist())
               + ",fc=" + json.dumps(face.ravel().tolist()) + ";H.islands(p,sk,fc,256,256);console.log(JSON.stringify(Array.from(p)));")
    pj = np.asarray(js, np.float32).reshape(256, 256) / 255
    pp = pml.islands(person, skin, face)
    for out in (pj, pp):
        assert out[150:190, 220:250].max() == 0           # the blob is gone
        assert out[60:200, 100:170].min() > 0.9           # he stays
        assert out[20:30, 20:28].min() > 0.9              # the cut-off hand stays
    assert np.abs(pj - pp).max() < 0.01


def test_lowlight_lift_is_gentler_for_the_multiclass_model():
    img = np.full((72, 128, 3), 0.04, np.float32); img[20:50, 40:80] = 0.12
    _, a = mt.lift_low_light(img, "auto")
    _, b = mt.lift_low_light(img, "auto", 0.6)
    assert a["lifted"] and b["lifted"] and b["gamma"] >= 0.6 > a["gamma"]


# ------------------------------------------------------------------------------------------------ live engine
@pytest.fixture(scope="module")
def browser():
    if not _HAVE_PW:
        pytest.skip("playwright not installed")
    with sync_playwright() as p:
        b = p.chromium.launch(args=ARGS)
        yield b
        b.close()


def _png(arr):
    import base64, io
    from PIL import Image
    b = io.BytesIO(); Image.fromarray(np.clip(arr * 255 + 0.5, 0, 255).astype(np.uint8)).save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


_RUN = """async ([img, mask, mw, mh, params]) => {
  const load = (u) => new Promise((r, j) => { const i = new Image(); i.onload = () => r(i); i.onerror = j; i.src = u; });
  const c = document.createElement("canvas"); c.width = 640; c.height = 360; document.body.appendChild(c);
  const e = new KhCutout(c, { procW: 320, procH: 180, preserve: true });
  e.setParams(params); e.setOpacity(1); e.setRect({ x: 0, y: 0, w: 1920, h: 1080 }); e.setBackground(null, [0.6, 0.3, 0.1]);
  const im = await load(img), m = Uint8Array.from(atob(mask), (ch) => ch.charCodeAt(0));
  for (let i = 0; i < 4; i++) { e.setSource(im); e.setMask(m, mw, mh); e.process(); }
  e.setView("cutout"); e.composite();
  const px = new Uint8Array(640 * 360 * 4); e.gl.readPixels(0, 0, 640, 360, e.gl.RGBA, e.gl.UNSIGNED_BYTE, px);
  return Array.from(px);
}"""


def _cut(browser, img, seg, params):
    import base64
    page = browser.new_page(); errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.set_content("<html><body style='margin:0'></body></html>")
    page.add_script_tag(path=os.environ.get("KH_P9_ENGINE") or str(PRES / "cutout-gl.js"))
    m = base64.b64encode((np.clip(seg, 0, 1) * 255).astype(np.uint8).tobytes()).decode()
    r = page.evaluate(_RUN, [_png(img), m, seg.shape[1], seg.shape[0], params])
    page.close()
    assert not errs, errs
    return np.asarray(r, np.float32).reshape(360, 640, 4)[::-1] / 255


@browser_only
def test_unmix_never_paints_dark_specks_on_his_skin(browser):
    """A finger (skin) against a bright wall with a mask that is too soft on the finger itself: the un-mix used to
    return 'skin minus most of the wall' = black (the dark bites along the owner's fingers)."""
    yy, xx = np.mgrid[0:360, 0:640].astype(np.float32)
    skin = np.array([0.78, 0.55, 0.45], np.float32)
    wall = np.array([0.88, 0.87, 0.85], np.float32)
    fing = (np.abs(xx - 300) < 7) & (yy > 80)                       # a 14-px finger
    body = xx > 420
    img = np.where((fing | body)[..., None], skin, wall).astype(np.float32)
    from PIL import Image
    seg = np.zeros((144, 256), np.float32)
    seg[:, 170:] = 1.0
    seg[32:, 116:124] = 0.4                                          # the model's weak, soft finger (wider than it)
    seg = np.asarray(Image.fromarray((seg * 255).astype(np.uint8)).resize((256, 144), Image.BILINEAR), np.float32) / 255
    cut = _cut(browser, img, seg, {"matte": "ml", "polishOn": False, "despill": 1.0, "colorChoke": 0, "bandTight": 0, "grain": 0, "frameGrain": 0, "lightStrength": 0, "rim": 0, "wrap": 0})
    a = cut[..., 3]
    rgb = cut[..., :3] / np.maximum(a[..., None], 1e-3)
    lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    on = fing & (a > 0.1)
    assert on.sum() > 50, (on.sum(), a[fing].max())
    sk = float(skin @ np.array([0.299, 0.587, 0.114], np.float32))
    # nothing on the finger darker than 0.5 × its own colour (before P9 most of it clipped to near black)
    assert np.mean(lum[on] < 0.5 * sk) < 0.02, (np.mean(lum[on] < 0.5 * sk), np.percentile(lum[on], 5))


@browser_only
def test_dim_and_blur_has_no_light_band_round_him(browser):
    """Dim & blur over a bright wall, the model's mask a little wide (a soft tail 6 px out): the band just outside him
    must be as dark as the dimmed room farther out (the owner's glowing halo)."""
    yy, xx = np.mgrid[0:360, 0:640].astype(np.float32)
    wall = np.array([0.86, 0.85, 0.83], np.float32)
    shirt = np.array([0.08, 0.08, 0.09], np.float32)
    him = ((xx - 320) ** 2 / 110 ** 2 + (yy - 260) ** 2 / 170 ** 2) < 1
    img = np.where(him[..., None], shirt, wall).astype(np.float32)
    from PIL import Image
    wide = mt.gauss(him.astype(np.float32), 5.0)                     # soft + wide mask
    seg = np.asarray(Image.fromarray((np.clip(wide * 1.3, 0, 1) * 255).astype(np.uint8)).resize((256, 144), Image.BILINEAR), np.float32) / 255
    cut = _cut(browser, img, seg, {"matte": "ml", "bgMode": "dim", "bgDim": 0.45, "bgDesat": 0.55, "polishOn": False, "grain": 0, "frameGrain": 0,
                                   "lightStrength": 0, "rim": 0, "wrap": 0, "vignette": 0})
    lum = cut[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32)
    from scipy.ndimage import distance_transform_edt
    d = distance_transform_edt(~him)
    near = (d > 1) & (d <= 6) & (yy < 300)
    far = (d > 20) & (d <= 40) & (yy < 300)
    assert lum[near].mean() < lum[far].mean() * 1.03 + 0.01, (lum[near].mean(), lum[far].mean())


_LAT = """async ([model, fps]) => {
  class FakeWorker {
    constructor() { this.onmessage = null; }
    postMessage(d) {
      if (d.init) { setTimeout(() => this.onmessage({ data: { ready: true, delegate: "CPU" } }), 0); return; }
      if (d.frame) {
        const c = new OffscreenCanvas(1, 1), g = c.getContext("2d"); g.drawImage(d.frame, 0, 0, 1, 1);
        const r = g.getImageData(0, 0, 1, 1).data; const id = r[0] + 256 * r[1];
        setTimeout(() => this.onmessage({ data: { mask: new Uint8Array([id & 255, id >> 8]), w: 2, h: 1, ms: model, frame: d.frame } }), model);
      }
    }
    terminate() {}
  }
  window.Worker = FakeWorker;
  const seg = await KhSegmenter.create({ base: "/x", workerUrl: "/x.js", model: "square", lowlightUrl: "data:text/javascript,", handRoiUrl: "data:text/javascript," });
  const cam = document.createElement("canvas"); cam.width = 64; cam.height = 36; const g = cam.getContext("2d");
  const born = [], lat = []; let idx = 0, running = true;
  seg.onresult = (m) => { const id = m.data[0] + 256 * m.data[1]; lat.push(performance.now() - born[id]); if (m.frame) m.frame.close(); };
  const t = setInterval(() => { if (!running) return; const id = idx++; g.fillStyle = `rgb(${id & 255},${id >> 8},0)`; g.fillRect(0, 0, 64, 36); born[id] = performance.now(); seg.run(cam, born[id], born[id]); }, 1000 / fps);
  await new Promise((r) => setTimeout(r, 2500)); running = false; clearInterval(t);
  return { n: lat.length, frames: idx, mean: lat.reduce((a, b) => a + b, 0) / Math.max(1, lat.length), worker: !!seg.worker };
}"""


@browser_only
def test_picture_trails_the_camera_by_the_model_run_only(browser):
    """P8 composited a result at the next 30 fps tick (≈ +40 ms over the model on the owner's laptop, every 2nd frame
    dropped once the model passed ~25 ms). P9: each camera frame goes out the moment it exists and its result is
    handed over the moment it lands."""
    page = browser.new_page()
    page.set_content("<html><body></body></html>")
    page.add_script_tag(path=str(PRES / "segmenter.js"))
    r = page.evaluate(_LAT, [18, 28])
    page.close()
    assert r["worker"], r
    assert r["n"] >= 0.9 * r["frames"] - 2, r                 # every camera frame reaches the picture
    assert r["mean"] < 18 + 12, r                              # ≈ the model's run, not + a tick
    src = (PRES / "presenter-layer.js").read_text()
    assert "s.onresult" in src and "requestVideoFrameCallback" in src and "drawFresh" in src


# ------------------------------------------------------------------------------------------------ export
class _FakeIt:
    def __init__(self, n_out):
        self.n_out = n_out; self.x = None
    def get_input_details(self): return [{"index": 0, "shape": [1, 256, 256, 3]}]
    def get_output_details(self): return [{"index": 1}]
    def allocate_tensors(self): pass
    def set_tensor(self, i, x): self.x = x
    def invoke(self): pass
    def get_tensor(self, i):
        o = np.zeros((1, 256, 256, self.n_out), np.float32)
        o[..., 0] = 2.0                         # background logit 2, person classes 0 → background prob = e²/(e²+5)
        return o


def test_export_multiclass_litert_reads_minus_one_to_one_and_softmaxes():
    m = pml.MediaPipeModel.__new__(pml.MediaPipeModel)
    m.model, m._seg, m.detail, m.skip_detail = "multiclass", None, False, False
    m._it = _FakeIt(6); m._in = m._it.get_input_details()[0]; m._out = m._it.get_output_details(); m.h = m.w = 256
    frame = np.full((72, 128, 3), 0.5, np.float32); frame[:, :10] = 0.0; frame[:, -10:] = 1.0
    out = m(frame)
    assert m._it.x.min() < -0.9 and m._it.x.max() > 0.9         # [-1, 1], not [0, 1]
    pb = np.exp(2.0) / (np.exp(2.0) + 5.0)
    assert np.allclose(out, 1 - pb, atol=1e-4), out.mean()       # 1 − softmax(background), not 1 − raw logit


def test_export_runs_best_whatever_the_live_cpu_choice(monkeypatch):
    monkeypatch.delenv("KHORDEGIR_EXPORT_SEG", raising=False)
    for rec in ("auto", "square", "landscape", None, "multiclass"):
        assert pml.export_seg_model(rec) == "multiclass"
    monkeypatch.setenv("KHORDEGIR_EXPORT_SEG", "square")
    assert pml.export_seg_model("auto") == "square"


def test_bmv2_is_bundled_mit_and_pinned():
    p = pml.bmv2_path()
    assert p is not None and p.stat().st_size > 15e6
    lic = (PKG_DIR / "vendor" / "models" / "LICENSE-BMV2.txt").read_text()
    assert "MIT License" in lic
    assert pml.BMV2["sha256"] in (PKG_DIR / "vendor" / "models" / "MODELS.md").read_text()


def test_engine_order_bmv2_with_a_fresh_scan_else_the_person_model(monkeypatch):
    pytest.importorskip("onnxruntime")
    logs = []
    monkeypatch.setattr(pml, "rvm_path", lambda variant=None: None)
    plate = np.full((144, 256, 3), 0.8, np.float32)
    kind, m = pml.load_engine("auto", logs.append, "auto", plate=plate, fresh_scan=True)
    assert kind == "bmv2" and isinstance(m, pml.Bmv2Model), logs
    kind2, _ = pml.load_engine("auto", logs.append, "auto", plate=plate, fresh_scan=False)
    assert kind2 != "bmv2"
    kind3, _ = pml.load_engine("auto", logs.append, "auto", plate=None, fresh_scan=True)
    assert kind3 != "bmv2"


def test_bmv2_cuts_him_with_the_scan_and_a_light_change_goes_to_the_fallback():
    pytest.importorskip("onnxruntime")
    from khordegir.presenter_synth import Synth
    s = Synth(w=320, h=180, seed=3, motion=0.0)
    f = s.frame(1.0)
    plate = s.plate()
    seg = f["seg"]

    class Fb:
        model = "multiclass"; skip_detail = False; calls = 0
        def __call__(self, x):   # the person model: here the synthetic stand-in mask (256×144, soft, a bit wide)
            Fb.calls += 1
            return seg
    m = pml.Bmv2Model(pml.bmv2_path(), plate, Fb())
    a = None
    for _ in range(3):
        a = m(f["image"], f["image"])
    # the white shirt on the white wall (camouflage) is kept by the person model's sure core; the edges are BMV2's
    assert m.used == "bmv2" and mt.iou(a, f["alpha"]) > 0.93, mt.iou(a, f["alpha"])
    calls = Fb.calls
    # the reading lamp only (the ceiling lamp off): the whole frame 0.3× and warmer — the scan no longer describes the room
    dim = np.clip(f["image"] * np.array([0.35, 0.28, 0.2], np.float32), 0, 1)
    for _ in range(4):
        m(dim, dim)
    assert m.used == "fallback" and Fb.calls > calls
