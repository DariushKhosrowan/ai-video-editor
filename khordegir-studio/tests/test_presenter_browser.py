"""Presenter Studio in a real browser (headless Chromium, WebGL2 via SwiftShader):

* the live GPU cutout (cutout-gl.js) on synthetic white-wall footage with exact ground truth: IoU, white-shirt recall,
  matte view, and a still subject that does not flicker;
* the Studio hotkeys Alt+0..5 switch the layout / look, reach the server's presenter state and the stage page's layer.

Needs Playwright + Chromium (`python3 -m playwright install chromium`); skipped otherwise.
"""
import base64
import io
import json
import os
import threading
import time
import urllib.request
from pathlib import Path

import numpy as np
import pytest

from khordegir.live import LiveApp
from khordegir.project import PKG_DIR
from khordegir.presenter_synth import Synth

try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
pytestmark = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")

_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
PRES = PKG_DIR / "live_ui" / "presenter"
ARGS = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required",
        "--no-proxy-server", "--enable-unsafe-swiftshader", "--use-angle=swiftshader", "--ignore-gpu-blocklist"]


def _png(arr):
    from PIL import Image
    b = io.BytesIO()
    a = np.clip(arr * 255 + 0.5, 0, 255).astype(np.uint8)
    Image.fromarray(a).save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(args=ARGS)
        yield b
        b.close()


_RUN = """async ([frames, plate, masks, w, h]) => {
  const load = (u) => new Promise((r, j) => { const i = new Image(); i.onload = () => r(i); i.onerror = j; i.src = u; });
  const c = document.createElement("canvas"); c.width = w; c.height = h; document.body.appendChild(c);
  const e = new KhCutout(c, { procW: w, procH: h });
  e.setPlate(await load(plate)); e.setOpacity(1);
  const out = [];
  for (let i = 0; i < frames.length; i++) {
    e.setSource(await load(frames[i]));
    const m = masks[i]; e.setMask(Uint8Array.from(atob(m[0]), (ch) => ch.charCodeAt(0)), m[1], m[2]);
    e.render();
    out.push(Array.from(e.readAlpha()));
  }
  e.setView("matte"); e.render();
  return { alphas: out, gl2: !!c.getContext("webgl2") || true };
}"""


def _run_engine(browser, frames, plate, segs, w, h):
    page = browser.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.set_content("<html><body style='margin:0;background:#000'></body></html>")
    page.add_script_tag(path=str(PRES / "cutout-gl.js"))
    masks = [[base64.b64encode((np.clip(s, 0, 1) * 255).astype(np.uint8).tobytes()).decode(), s.shape[1], s.shape[0]] for s in segs]
    r = page.evaluate(_RUN, [[_png(f) for f in frames], _png(plate), masks, w, h])
    page.close()
    assert not errs, errs
    return [np.asarray(a, np.float32).reshape(h, w) / 255 for a in r["alphas"]]


def test_live_cutout_quality_on_synthetic_white_wall(browser):
    w, h = 640, 360
    s = Synth(w=w, h=h, seed=7)
    fr = [s.frame(1.0 + i / 30) for i in range(6)]
    al = _run_engine(browser, [f["image"] for f in fr], s.plate(), [f["seg"] for f in fr], w, h)
    a, gt = al[-1], fr[-1]["alpha"]
    pa, pg = a > 0.5, gt > 0.5
    iou = (pa & pg).sum() / max(1, (pa | pg).sum())
    shirt = fr[-1]["shirt"] > 0.5
    recall = (pa & shirt).sum() / max(1, shirt.sum())
    assert iou >= 0.95, iou
    assert recall >= 0.9, recall  # a white shirt in front of a white wall is kept (the person mask fills it)
    wall = gt < 0.02
    assert (a[wall] > 0.5).mean() < 0.01  # no wall / cast shadow left in the matte


def test_live_cutout_still_subject_does_not_flicker(browser):
    w, h = 640, 360
    s = Synth(w=w, h=h, seed=3, motion=0.0)
    fr = [s.frame(1.0 + i / 30) for i in range(8)]
    al = _run_engine(browser, [f["image"] for f in fr], s.plate(), [f["seg"] for f in fr], w, h)
    gt = fr[-1]["alpha"]
    edge = (gt > 0.02) & (gt < 0.98)
    flick = np.mean([np.abs(al[i] - al[i - 1])[edge].mean() for i in range(4, len(al))])
    assert flick < 0.01, flick


# ------------------------------------------------------------------ Studio hotkeys → server → stage layer
def _proj(tmp_path):
    proj = tmp_path / "proj"
    proj.mkdir()
    (proj / "video.yaml").write_text("title: t\nslides:\n  - say: hello there\n    title: One\n  - say: two\n    title: Two\n", encoding="utf-8")
    return proj


def _state(base):
    return json.loads(_NOPROXY.open(base + "/live/presenter", timeout=10).read())


def _until(fn, what, timeout=10.0):
    end = time.time() + timeout
    last = None
    while time.time() < end:
        last = fn()
        if last:
            return last
        time.sleep(0.15)
    raise AssertionError(f"timed out waiting for {what}")


def test_hotkeys_switch_layouts_and_looks(browser, tmp_path):
    app = LiveApp(_proj(tmp_path))
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    ctx = browser.new_context(viewport={"width": 1400, "height": 900}, permissions=["camera", "microphone"])
    try:
        studio, stage = ctx.new_page(), ctx.new_page()
        errs = []
        for pg, tag in ((studio, "studio"), (stage, "stage")):
            pg.on("pageerror", lambda e, tag=tag: errs.append(f"{tag}: {e}"))
        studio.goto(base + "/studio")
        studio.wait_for_function("() => !!window.KhPresenterPanel")
        stage.goto(base + "/stage")
        stage.wait_for_function("() => !!window.KhPresenterLayer")
        studio.bring_to_front()
        studio.locator("body").click(position={"x": 5, "y": 5})

        def spec():
            return _state(base)["state"].get("spec") or {}

        def on():
            return _state(base)["state"].get("enabled")
        for key, layout in (("Alt+4", "full"), ("Alt+2", "corner"), ("Alt+3", "side"), ("Alt+1", "off"), ("Alt+4", "full")):
            studio.keyboard.press(key)
            _until(lambda: spec().get("layout") == layout, f"{key} → {layout}")
        assert on() is True  # Alt+2..4 turn the cutout on
        _until(lambda: stage.evaluate("() => (KhPresenterLayer.status().state || {}).layout") == "full", "stage layer follows")
        looks = set()
        for _ in range(3):
            before = spec().get("look")
            studio.keyboard.press("Alt+5")
            looks.add(_until(lambda: spec().get("look") not in (None, before) and spec().get("look"), "Alt+5 next look"))
        assert len(looks) == 3  # three different looks in a row
        studio.keyboard.press("Alt+0")
        _until(lambda: on() is False, "Alt+0 → cutout off")
        _until(lambda: stage.evaluate("() => KhPresenterLayer.status().enabled") is False, "stage layer off")
        studio.keyboard.press("Alt+0")
        _until(lambda: on() is True, "Alt+0 → cutout on again")
        assert not errs, errs
    finally:
        ctx.close()
        srv.shutdown()
