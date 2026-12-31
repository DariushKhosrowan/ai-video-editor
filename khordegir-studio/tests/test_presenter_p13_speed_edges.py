"""Camera cutout P13 (docs/camera-cutout.md): speed without new GPU stalls, and clean finger / shoulder edges.

* the colour guided filter (live FS_GFPACK3 … / export presenter_ml.color_gf_coef) follows an edge between two colours
  of the SAME brightness (his orange shirt or skin on a grey wall), where the luma guide fell back to the blocky mask —
  live and export agree;
* the guided filter's eps follows the scene's brightness (a dim room's edges no longer fall under a fixed eps);
* colour decontamination: a soft finger-edge pixel takes his sure colour beside it — no dark speck, no grey fringe;
* the 32×18 stats read-outs go through a pixel-pack buffer + fence (no synchronous readPixels on the stage thread)
  and give the same numbers;
* the worker's model copies are made on its own WebGL2 context and Best's class masks come back in one packed
  RGBA8 read-back (wired, with the old paths kept as fall-backs).
"""
import base64
import io
import os

import numpy as np
import pytest
from scipy.ndimage import gaussian_filter

from khordegir import presenter_ml as pml
from khordegir.project import PKG_DIR

PRES = PKG_DIR / "live_ui" / "presenter"
W, H = 640, 360
GREY = np.array([0.62, 0.62, 0.62], np.float32)
ORANGE = np.array([0.86, 0.56, 0.36], np.float32)      # luma ≈ 0.62: the same brightness as the wall


def edge_scene(seed=5):
    """An orange disc (his shoulder / hand) on a grey wall of the same luma; the model's mask is blocky (256×144,
    blurred, a little wide) → (image, true alpha, mask)."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    a = (np.hypot((xx - 330) / 150, (yy - 200) / 120) < 1).astype(np.float32)
    a = gaussian_filter(a, 0.8)
    img = a[..., None] * ORANGE + (1 - a[..., None]) * GREY + rng.normal(0, 0.005, (H, W, 3)).astype(np.float32)
    m = gaussian_filter(a, 6.0)
    from khordegir import matting as mt
    seg = mt.resize(np.clip(m * 1.15, 0, 1).astype(np.float32), 256, 144)
    return np.clip(img, 0, 1).astype(np.float32), a, seg


def _iou(a, g):
    pa, pg = a > 0.5, g > 0.5
    return (pa & pg).sum() / max(1, (pa | pg).sum())


def _edge_err(a, g):
    from scipy.ndimage import binary_dilation
    band = binary_dilation((g > 0.02) & (g < 0.98), iterations=4)
    return float(np.abs(a - g)[band].mean())


def test_python_colour_guided_filter_follows_an_equal_luma_edge():
    img, gt, seg = edge_scene()
    col = pml.MlMatter(params={"gfColor": 1, "mlTemporal": 0}).alpha(img, seg)
    lum = pml.MlMatter(params={"gfColor": 0, "mlTemporal": 0}).alpha(img, seg)
    assert _edge_err(col, gt) < 0.7 * _edge_err(lum, gt), (_edge_err(col, gt), _edge_err(lum, gt))
    assert _iou(col, gt) > _iou(lum, gt)


def test_eps_follows_brightness():
    assert pml.gf_eps(0.0012, 0.42) == pytest.approx(0.0012)
    assert pml.gf_eps(0.0012, 0.6) == pytest.approx(0.0012)                 # never above the look's own
    assert pml.gf_eps(0.0012, 0.3) == pytest.approx(0.0012 * (0.3 / 0.42) ** 2)   # less light → eps falls with contrast²
    assert pml.gf_eps(0.0012, 0.02) == pytest.approx(0.0012 * 0.35)         # floor: sensor noise stays out
    assert pml.gf_eps(0.0012, 0.1, adapt=0) == 0.0012


try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
browser_only = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
ARGS = ["--no-proxy-server", "--enable-unsafe-swiftshader", "--use-angle=swiftshader", "--ignore-gpu-blocklist"]


def _png(arr):
    from PIL import Image
    b = io.BytesIO(); Image.fromarray(np.clip(arr * 255 + 0.5, 0, 255).astype(np.uint8)).save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


_RUN = """async ([img, mask, mw, mh, params, n]) => {
  const load = (u) => new Promise((r) => { const i = new Image(); i.onload = () => r(i); i.src = u; });
  const c = document.createElement("canvas"); c.width = 640; c.height = 360;
  const e = new KhCutout(c, { procW: 640, procH: 360, preserve: true });
  e.setParams(Object.assign({ matte: "ml", mlTemporal: 0 }, params)); e.setOpacity(1); e.setRect({ x: 0, y: 0, w: 1920, h: 1080 });
  const im = await load(img); const mk = Uint8Array.from(atob(mask), (ch) => ch.charCodeAt(0));
  const st = [];
  for (let i = 0; i < n; i++) { e.setSource(im); e.setMask(mk, mw, mh); e.process(); st.push(e.stats() ? JSON.stringify(e.stats().bbox) + e.stats().coverage.toFixed(4) : null); }
  e.setView("matte"); e.composite();
  const px = new Uint8Array(640 * 360 * 4); e.gl.readPixels(0, 0, 640, 360, e.gl.RGBA, e.gl.UNSIGNED_BYTE, px);
  return { a: Array.from(px.filter((_, i) => i % 4 === 0)), st, col: !!e.gfCol, jobs: (e.rbJobs || []).length, bufs: Object.keys(e.rbBufs || {}).length };
}"""


@pytest.fixture(scope="module")
def browser():
    if not _HAVE_PW:
        pytest.skip("playwright not installed")
    with sync_playwright() as p:
        b = p.chromium.launch(args=ARGS)
        yield b
        b.close()


def _live(browser, img, seg, params, n=3):
    page = browser.new_page(); errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.set_content("<html><body></body></html>"); page.add_script_tag(path=str(PRES / "cutout-gl.js"))
    m = (np.clip(seg, 0, 1) * 255).astype(np.uint8)
    r = page.evaluate(_RUN, [_png(img), base64.b64encode(m.tobytes()).decode(), m.shape[1], m.shape[0], params, n])
    page.close()
    assert not errs, errs
    return np.asarray(r["a"], np.float32).reshape(360, 640)[::-1] / 255, r


@browser_only
def test_live_colour_guided_filter_and_export_parity(browser):
    img, gt, seg = edge_scene()
    col, r = _live(browser, img, seg, {})
    lum, _ = _live(browser, img, seg, {"gfColor": 0})
    assert r["col"], "colour guided filter active (half-float MRT available in SwiftShader)"
    assert _edge_err(col, gt) < 0.7 * _edge_err(lum, gt), (_edge_err(col, gt), _edge_err(lum, gt))
    assert _iou(col, gt) >= 0.97
    py = pml.MlMatter(params={"mlTemporal": 0}).alpha(img, seg)
    assert _iou(col, py) >= 0.97, _iou(col, py)                  # live / export parity


@browser_only
def test_stats_read_back_async_gives_the_same_numbers(browser):
    img, gt, seg = edge_scene()
    _, a = _live(browser, img, seg, {}, n=24)
    _, s = _live(browser, img, seg, {"asyncRead": False}, n=24)
    assert a["bufs"] >= 2                                       # the pixel-pack buffers were used
    assert a["st"][-1] == s["st"][-1]                           # same bbox / coverage once the fence passed


def test_worker_gl_copies_and_packed_read_back_are_wired():
    w = (PRES / "segmenter-worker.js").read_text(encoding="utf-8")
    assert "function makeResizer" in w and "function packRead" in w
    assert "rzT" in w and "rzUse" in w                          # GL vs createImageBitmap measured on the PC itself
    assert "createImageBitmap(full, { resizeWidth" in w          # the old copy stays as the fall-back
    assert "packRead(cm, [0, 2, 3, 1])" in w and "getAsFloat32Array" in w
    s = (PRES / "segmenter.js").read_text(encoding="utf-8")
    assert "t0abs" in s and "copyMs" in s
    p = (PRES / "camera-panel.js").read_text(encoding="utf-8")
    assert '"copy", "wait", "prep", "model", "post", "face", "detail", "draw"' in p
