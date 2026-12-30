"""Dark-room cutout in a real browser (headless Chromium, WebGL2 via SwiftShader): the live GPU engine
(cutout-gl.js, room "dark" / "auto") on synthetic dark-room footage with exact ground truth, against the old white-wall
key on the same frames; and the low-light lift (lowlight.js) that the person model sees."""
import base64
import os

import numpy as np
import pytest

from khordegir import matting as mt
from khordegir.presenter_synth import DarkRoomSynth, Synth

try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
pytestmark = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")

from test_presenter_browser import ARGS, PRES, _png  # noqa: E402

W, H, N = 640, 360, 12

_RUN = """async ([frames, plate, noise, masks, w, h, params]) => {
  const load = (u) => new Promise((r, j) => { const i = new Image(); i.onload = () => r(i); i.onerror = j; i.src = u; });
  const c = document.createElement("canvas"); c.width = w; c.height = h; document.body.appendChild(c);
  const e = new KhCutout(c, { procW: w, procH: h });
  // these tests are about the room KEY (dark mode); since 2026-12-30 the default matte is the person model, the key
  // stays selectable as Matte → "Room key (old)"
  e.setParams(Object.assign({ matte: "key" }, params));
  if (plate) e.setPlate(await load(plate));
  if (noise) e.setNoise(await load(noise));
  e.setOpacity(1);
  let last = null;
  for (let i = 0; i < frames.length; i++) {
    e.setSource(await load(frames[i]));
    const m = masks[i]; if (m) e.setMask(Uint8Array.from(atob(m[0]), (ch) => ch.charCodeAt(0)), m[1], m[2]);
    e.render();
  }
  last = Array.from(e.readAlpha());
  e.setView("cutout"); e.render();
  return { alpha: last, room: e.room() };
}"""


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(args=ARGS)
        yield b
        b.close()


@pytest.fixture(scope="module")
def footage():
    s = DarkRoomSynth()
    plate, pf = s.plate_frames()
    noise = mt.plate_noise(pf, plate)
    fr = [s.frame(i / 30.0) for i in range(N)]
    return s, plate, noise, fr


def _masks(fr):
    return [[base64.b64encode((np.clip(f["seg"], 0, 1) * 255).astype(np.uint8).tobytes()).decode(), f["seg"].shape[1], f["seg"].shape[0]] for f in fr]


def _engine(browser, fr, plate, noise, params):
    page = browser.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    page.set_content("<html><body style='margin:0;background:#000'></body></html>")
    page.add_script_tag(path=str(PRES / "cutout-gl.js"))
    nz = _png(np.repeat(np.clip(noise * 4, 0, 1)[..., None], 3, -1)) if noise is not None else None
    r = page.evaluate(_RUN, [[_png(f["image"]) for f in fr], _png(plate) if plate is not None else None, nz, _masks(fr), W, H, params])
    page.close()
    assert not errs, errs
    return np.array(r["alpha"], np.float32).reshape(H, W) / 255.0, r["room"]


def _fp(a, gt):
    return float((a[gt < 0.01] > 0.5).mean())


def test_live_dark_room_key_beats_the_white_wall_key(browser, footage):
    s, plate, noise, fr = footage
    gt = fr[-1]["alpha"]
    a_wall, _ = _engine(browser, fr, plate, None, {"room": "wall"})
    a, room = _engine(browser, fr, plate, noise, {"room": "dark"})
    assert room["active"] == "dark"
    assert mt.iou(a_wall, gt) < 0.85
    assert mt.iou(a, gt) >= 0.975, mt.iou(a, gt)
    assert _fp(a, gt) < 0.004
    assert mt.edge_mae(a, gt) < 0.6 * mt.edge_mae(a_wall, gt)
    want = s._cam((N - 1) / 30.0) / s._cam(-np.pi / 1.6)
    assert np.allclose(room["gains"], want, rtol=0.08), (room["gains"], want)   # auto exposure / WB tracked


def test_live_dark_room_without_calibration_learns_the_room(browser, footage):
    s, plate, noise, fr = footage
    gt = fr[-1]["alpha"]
    a, room = _engine(browser, fr, None, None, {"room": "dark"})
    assert mt.iou(a, gt) >= 0.95, mt.iou(a, gt)
    assert _fp(a, gt) < 0.012
    assert float((a[gt < 0.01] > 0.02).mean()) < 0.06            # no faint speckle haze over the room
    assert 0.012 < room["s0"] < 0.06                               # the sensor noise was measured live


def test_live_auto_mode_switches_to_dark_in_a_dark_room_and_stays_wall_on_a_white_wall(browser, footage):
    s, plate, noise, fr = footage
    a, room = _engine(browser, fr, plate, None, {"room": "auto"})
    assert room["mode"] == "dark" and room["active"] == "dark"
    assert mt.iou(a, fr[-1]["alpha"]) >= 0.97
    w = Synth()
    wf = [w.frame(i / 30.0) for i in range(6)]
    a2, room2 = _engine(browser, wf, w.plate(), None, {"room": "auto"})
    assert room2["active"] == "wall"
    assert mt.iou(a2, wf[-1]["alpha"]) >= 0.95


def test_low_light_lift_brings_a_dark_frame_to_a_normal_exposure(browser, footage):
    s, plate, noise, fr = footage
    page = browser.new_page()
    page.set_content("<html><body></body></html>")
    page.add_script_tag(path=str(PRES / "lowlight.js"))
    r = page.evaluate("""async (src) => {
      const im = await new Promise((r) => { const i = new Image(); i.onload = () => r(i); i.src = src; });
      const c = document.createElement("canvas"); c.width = 256; c.height = 144; const g = c.getContext("2d");
      g.drawImage(im, 0, 0, 256, 144); const d = g.getImageData(0, 0, 256, 144);
      const med = (dd) => { const v = []; for (let k = 0; k < dd.data.length; k += 4) v.push(dd.data[k + 1]); v.sort((a, b) => a - b); return v[v.length >> 1] / 255; };
      const before = med(d); const info = KhLowLight.enhance(d, "auto"); const after = med(d);
      const bright = g.createImageData(4, 4); bright.data.fill(170);
      return { before, after, info, keep: KhLowLight.enhance(bright, "auto").lifted, off: KhLowLight.enhance(g.getImageData(0, 0, 8, 8), "off").lifted };
    }""", _png(fr[0]["image"]))
    page.close()
    assert r["before"] < 0.15 and r["info"]["lifted"]
    assert 0.3 < r["after"] < 0.6
    assert r["keep"] is False and r["off"] is False


def test_live_engine_measures_webcam_like_correlated_noise(browser):
    s = DarkRoomSynth(noise_corr=1.2)
    plate, pf = s.plate_frames()
    fr = [s.frame(i / 30.0) for i in range(N)]
    gt = fr[-1]["alpha"]
    a, _ = _engine(browser, fr, plate, mt.plate_noise(pf, plate), {"room": "dark"})
    assert mt.iou(a, gt) >= 0.975 and _fp(a, gt) < 0.005
    a2, room = _engine(browser, fr, None, None, {"room": "dark"})      # no calibration: σ measured live on the room
    assert mt.iou(a2, gt) >= 0.95 and _fp(a2, gt) < 0.012
    assert room["s0"] > 0.04
