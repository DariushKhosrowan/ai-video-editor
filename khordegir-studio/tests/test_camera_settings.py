"""Camera settings (docs/CAMERA-SETTINGS-PLAN.md, phase 3): Record → Camera & cutout… → Camera → Camera settings.

* camera_sw.py (Export) = the live shaders' camSw (natural-cam.js / smart-look.js / cutout-gl.js), pixel for pixel
  through WebGL2 in headless Chromium;
* metering, Auto-setup's wall correction, warnings, recording options (camera-settings.js in Node, camera_sw in numpy
  — the same numbers);
* the export path applies the take's recorded `camSw` (presenter_composite natural + cutout);
* browser with a fake camera: the settings panel lists the camera's real controls and modes, presets, Reset, zebra /
  histogram / warnings, a software change reaches the stage picture, a hardware value (exposure lock) is re-applied
  when the camera re-opens, Mirror the preview only mirrors the Studio's stage but not the recording stage (capture=1).
"""
import io
import json
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path

import numpy as np
import pytest

from khordegir import camera_sw
from khordegir.live import LiveApp

ROOT = Path(__file__).resolve().parents[1]
CS = ROOT / "khordegir" / "live_ui" / "presenter" / "camera-settings.js"


def _node(expr, file=CS):
    if not shutil.which("node"):
        pytest.skip("node not installed")
    js = ("const vm=require('vm'),fs=require('fs');const m={exports:{}};"
          "vm.runInNewContext(fs.readFileSync(%s,'utf8'),{module:m,globalThis:{},console,Math,Float32Array,Float64Array,Uint8Array,Array});"
          "const K=m.exports;process.stdout.write(JSON.stringify((%s)));") % (json.dumps(str(file)), expr)
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=30, cwd="/tmp")
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def _scene(w=160, h=90, wall=(0.93, 0.9, 0.8), seed=1):
    """A white wall (warm lamp cast) with a person-ish dark blob in the middle, plus sensor noise."""
    rng = np.random.default_rng(seed)
    img = np.ones((h, w, 3), np.float32) * np.array(wall, np.float32)
    yy, xx = np.mgrid[0:h, 0:w]
    person = (((xx - w / 2) / (w * 0.16)) ** 2 + ((yy - h * 0.62) / (h * 0.45)) ** 2) < 1
    img[person] = [0.35, 0.25, 0.22]
    img += rng.normal(0, 0.01, img.shape).astype(np.float32)
    return np.clip(img, 0, 1), person


# ------------------------------------------------------------------ camera_sw (numpy)
def test_sw_off_is_identity_and_clamped_ranges():
    img, _ = _scene()
    assert camera_sw.apply(img, None) is img
    assert camera_sw.apply(img, {"ev": 0, "warmth": 0}) is img
    assert camera_sw.normalize({"ev": 9, "sharpness": -1, "contrast": "x"}) == [2.0, 0, 0, 0, 0, 0, 0]


def test_sw_each_setting_moves_the_picture_the_right_way():
    img, person = _scene()
    y = lambda a: float((a @ camera_sw.LW).mean())
    assert y(camera_sw.apply(img, {"ev": -1})) < y(img) * 0.6
    assert y(camera_sw.apply(img, {"brightness": 0.3})) > y(img)
    warm = camera_sw.apply(img, {"warmth": 0.5})
    assert warm[..., 0].mean() > img[..., 0].mean() and warm[..., 2].mean() < img[..., 2].mean()
    mag = camera_sw.apply(img, {"tint": 0.5})
    assert mag[..., 1].mean() < img[..., 1].mean()
    grey = camera_sw.apply(img, {"saturation": -1})
    assert np.abs(grey[..., 0] - grey[..., 2]).max() < 1e-5
    sharp = camera_sw.apply(img, {"sharpness": 1.5})
    assert np.abs(np.diff(sharp[..., 1], axis=1)).mean() > np.abs(np.diff(img[..., 1], axis=1)).mean()


def test_meter_and_wall_correction_make_the_wall_white_and_neutral():
    img, person = _scene()
    m = camera_sw.meter(img)
    assert 0.85 < m["wallLuma"] < 0.95 and m["clip"] < 0.01
    dim = img * 0.55
    m2 = camera_sw.meter(dim)
    corr = camera_sw.wall_correction(m2)
    fixed = camera_sw.apply(dim, corr)
    m3 = camera_sw.meter(fixed)
    assert abs(m3["wallLuma"] - 0.86) < 0.05, m3["wallLuma"]
    r, g, b = m3["wallRGB"]
    assert max(abs(r - g), abs(b - g), abs(r - b)) < 0.03, m3["wallRGB"]      # warm lamp cast gone
    # a person mask: the wall is everything but the person
    m4 = camera_sw.meter(img, person.astype(np.float32))
    assert m4["wallLuma"] > m["wallLuma"] - 0.02


def test_js_meter_and_correction_equal_numpy():
    img, _ = _scene(64, 36)
    rgba = np.concatenate([np.round(img * 255), np.full(img.shape[:2] + (1,), 255)], axis=2).astype(np.uint8)
    arr = json.dumps(rgba.ravel().tolist())
    js = _node(f"(()=>{{const m=K.meter(new Uint8Array({arr}),64,36);return [m, K.wallCorrection(m)];}})()")
    q = np.round(img * 255) / 255
    py = camera_sw.meter(q)
    assert abs(js[0]["wallLuma"] - py["wallLuma"]) < 0.004
    assert abs(js[0]["clip"] - py["clip"]) < 1e-6 and abs(js[0]["crushed"] - py["crushed"]) < 1e-6
    assert abs(js[0]["noise"] - py["noise"]) < 0.002
    pc = camera_sw.wall_correction(py)
    for k in ("ev", "warmth", "tint"):
        assert abs(js[1][k] - pc[k]) < 0.02, (k, js[1], pc)


def test_warnings_rec_options_presets():
    r = _node("[K.warnings({wallLuma:0.99,wallClip:0.2,clip:0.2,crushed:0,noise:0.01},'white-wall'), K.warnings({wallLuma:0.1,wallClip:0,clip:0,crushed:0.6,noise:0.05},'dark-room'),"
              " K.warnings({wallLuma:0.3,wallClip:0,clip:0,crushed:0.05,noise:0.005},'white-wall'),"
              " K.recOptions({codec:'h264',mbps:24,res:'720'},{width:1920,height:1080,frameRate:30},(m)=>m.includes('vp9')),"
              " K.recOptions({},{width:1280,height:720,frameRate:30},(m)=>true), Object.keys(K.PRESETS), K.PRESETS['dark-lamp'].capture]")
    assert [w["code"] for w in r[0]] == ["wall-clip"]
    assert [w["code"] for w in r[1]] == ["noise"]                 # dark room: black is fine, noise is not
    assert "wall-grey" in [w["code"] for w in r[2]]
    assert r[3]["mime"] == "video/webm;codecs=vp9" and r[3]["bps"] == 24_000_000 and r[3]["scaleTo"] == {"width": 1280, "height": 720} and "H264" in r[3]["note"]
    assert r[4]["bps"] == 12_000_000 and r[4]["scaleTo"] is None
    assert r[5] == ["wall-day", "wall-lamp", "dark-lamp"] and r[6] == "dark-room"


# ------------------------------------------------------------------ export applies the recorded settings
def test_export_renderer_applies_camSw_natural(tmp_path):
    from khordegir import presenter_composite as pc
    img, _ = _scene(320, 180)
    side = {"params": {"cutout": False, "look": {"on": False}, "camSw": {"ev": -1}}, "events": []}
    side0 = {"params": {"cutout": False, "look": {"on": False}}, "events": []}
    out = []
    for sd in (side0, side):
        r = pc.Renderer({"slides": [{"say": "x"}]}, sd, None, None, None, (320, 180), 30.0, "fast", None, engine="natural")
        st = {"layout": "full", "look": "full-studio", "bg": "#101418", "pos": "br", "size": 1.0}
        for i in range(3):
            f = r.frame(img, st, None, i / 30)
        out.append(f)
    c0, c1 = out[0][300:780, 700:1220].mean(), out[1][300:780, 700:1220].mean()
    assert c1 < c0 * 0.62, (c0, c1)


# ------------------------------------------------------------------ browser
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
browser_only = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
ARGS = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required",
        "--no-proxy-server", "--enable-unsafe-swiftshader", "--use-angle=swiftshader", "--ignore-gpu-blocklist"]


@pytest.fixture(scope="module")
def browser():
    if not _HAVE_PW:
        pytest.skip("playwright not installed")
    with sync_playwright() as p:
        b = p.chromium.launch(args=ARGS)
        yield b
        b.close()


@pytest.fixture()
def server(tmp_path):
    proj = tmp_path / "proj"
    proj.mkdir()
    (proj / "video.yaml").write_text("title: t\nslides:\n  - say: hello there\n    title: One\n", encoding="utf-8")
    app = LiveApp(proj)
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", app
    srv.shutdown()


def _until(fn, what, timeout=20.0):
    end, last = time.time() + timeout, None
    while time.time() < end:
        last = fn()
        if last:
            return last
        time.sleep(0.2)
    raise AssertionError(f"timed out waiting for {what} (last: {last!r})")


@browser_only
@pytest.mark.parametrize("sw", [{"ev": -0.7, "warmth": 0.4, "contrast": 0.3}, {"tint": -0.5, "saturation": 0.6, "brightness": -0.1, "sharpness": 1.0}])
def test_live_shader_equals_export_numpy(browser, server, sw):
    """KhNaturalCam's camSw on a test image (full frame, no look) = camera_sw.apply, within 2 code values."""
    base, _ = server
    img, _ = _scene(192, 108, seed=3)
    img = img.copy()
    img[:, :40] = np.linspace(0, 1, 40, dtype=np.float32)[None, :, None]     # a ramp (clipping / contrast)
    rgba = np.concatenate([np.round(img * 255), np.full(img.shape[:2] + (1,), 255)], axis=2).astype(np.uint8)
    ctx = browser.new_context()
    page = ctx.new_page()
    page.goto(base + "/stage")
    page.wait_for_function("() => !!window.KhNaturalCam", timeout=30000)
    vec = [float(sw.get(k, 0)) for k in camera_sw.KEYS]
    got = page.evaluate("""([px, vec]) => {
        const src = document.createElement('canvas'); src.width = 192; src.height = 108;
        const g = src.getContext('2d'); const id = g.createImageData(192, 108); id.data.set(px); g.putImageData(id, 0, 0);
        const out = document.createElement('canvas'); out.width = 192; out.height = 108;
        const n = new KhNaturalCam(out); n.setSource(src); n.setOpacity(1); n.setParams({ sw: vec });
        n.setPlacement({ x: 0, y: 0, w: 1920, h: 1080 }, [0, 0, 1920, 1080], 0);
        // 1:1 texels: nearest filtering so the shader samples exact pixels
        const gl = n.gl; gl.bindTexture(gl.TEXTURE_2D, n.tex); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
        n.render(); const r = n.readPixels(); return Array.from(r.data);
    }""", [rgba.ravel().tolist(), vec])
    ctx.close()
    live = np.array(got, np.float32).reshape(108, 192, 4)[::-1, :, :3] / 255
    want = camera_sw.apply(np.round(img * 255) / 255, sw)
    d = np.abs(live - want)[2:-2, 2:-2]
    assert d.max() < 3 / 255 + 1e-6, float(d.max())


def _studio(browser, base):
    ctx = browser.new_context(viewport={"width": 1500, "height": 950}, permissions=["camera", "microphone"])
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(base + "/studio")
    page.wait_for_function("() => !!window.KhPresenterPanel && !!window.KhCamSettings", timeout=30000)
    page.evaluate("() => { KhPresenterPanel.open(); KhPresenterPanel.setEnabled(true); document.getElementById('cpCamSet').open = true; KhPresenterPanel.cameraSettings(); }")
    _until(lambda: page.evaluate("() => { const c = KhPresenterPanel.camera(); return !!c && c.live(); }"), "camera open", 30)
    return ctx, page, errs


@browser_only
def test_settings_panel_controls_presets_reset_and_check(browser, server):
    base, app = server
    ctx, page, errs = _studio(browser, base)
    try:
        page.evaluate("() => KhPresenterPanel.cameraSettings().render()")
        # the fake camera reports exposure / focus modes + values: they are listed; zoom is "not on this camera"
        hw = _until(lambda: page.evaluate("() => Array.from(document.querySelectorAll('#cpCamSetBody [data-hw]')).map(e => e.dataset.hw)"), "hardware controls")
        assert "exposureMode" in hw and "exposureTime" in hw and "focusMode" in hw
        assert "Zoom" in page.evaluate("() => document.getElementById('csHwNo').textContent")
        res = page.evaluate("() => Array.from(document.getElementById('csRes').options).map(o => [o.value, o.disabled])")
        assert ["1920x1080", False] in res and ["3840x2160", False] in res
        # asked 30 fps, the fake camera gives 20: said plainly
        _until(lambda: "asked" in page.evaluate("() => document.getElementById('csGot').textContent"), "fps warning")
        # the check: histogram + warnings update
        _until(lambda: page.evaluate("() => document.getElementById('csWarn').textContent.length > 10"), "check line")
        # preset Dark room + lamp → capture mode + room key + software picture in the live params and on the stage
        page.evaluate("() => KhPresenterPanel.cameraSettings().preset('dark-lamp')")
        _until(lambda: (app.state.presenter.get("params") or {}).get("capture") == "dark-room", "preset reached the live state")
        pr = app.state.presenter["params"]
        assert pr["room"] == "dark" and pr["camSw"]["contrast"] == 0.08
        assert page.evaluate("() => KhPresenterPanel.cameraConfig().preset") == "dark-lamp"
        # software slider → stage engine vector
        page.evaluate("() => KhPresenterPanel.cameraSettings().setSw({ ev: -1 })")
        _until(lambda: page.evaluate("() => { const w = document.getElementById('stageFrame').contentWindow; const n = w.KhPresenterLayer && w.KhPresenterLayer._L.nat; return n && n.p.sw && n.p.sw[0] === -1; }"), "stage picture got the software exposure")
        # Reset: all back
        page.evaluate("() => KhPresenterPanel.cameraSettings().reset()")
        _until(lambda: "camSw" not in (app.state.presenter.get("params") or {}), "reset cleared the software picture")
        cfg = page.evaluate("() => KhPresenterPanel.cameraConfig()")
        assert cfg["hw"] == {} and cfg["sw"] == {} and cfg["width"] == 1280
        assert not errs, errs
    finally:
        ctx.close()


@browser_only
def test_exposure_lock_is_reapplied_when_the_camera_reopens(browser, server):
    base, _ = server
    ctx, page, errs = _studio(browser, base)
    try:
        # anti-flicker 50 Hz (default): a manual 4 ms exposure is snapped to one whole light pulse, 1/100 s (Chrome: 100 µs units)
        page.evaluate("() => KhPresenterPanel.cameraSettings().setHw({ exposureMode: 'manual', exposureTime: 40 })")
        _until(lambda: page.evaluate("() => KhPresenterPanel.stream().getVideoTracks()[0].getSettings().exposureTime") == 100, "manual exposure applied, flicker-safe")
        page.evaluate("() => { KhPresenterPanel.saveCamera({ antiFlicker: 'off' }); return KhPresenterPanel.cameraSettings().setHw({ exposureTime: 40 }); }")
        _until(lambda: page.evaluate("() => KhPresenterPanel.stream().getVideoTracks()[0].getSettings().exposureTime") == 40, "anti-flicker off: the exact value")
        assert page.evaluate("() => KhPresenterPanel.cameraConfig().hw.exposureMode") == "manual"
        # re-open (mode change) and an unplug: the lock comes back by itself
        page.evaluate("() => KhPresenterPanel.setMode({ width: 1920, height: 1080 })")
        _until(lambda: page.evaluate("() => { const t = KhPresenterPanel.stream() && KhPresenterPanel.stream().getVideoTracks()[0]; return !!t && t.getSettings().height === 1080 && t.getSettings().exposureTime === 40; }"), "lock after a re-open")
        page.evaluate("() => KhPresenterPanel.stream().getVideoTracks()[0].stop()")
        time.sleep(1.0)
        _until(lambda: page.evaluate("() => { const t = KhPresenterPanel.stream() && KhPresenterPanel.stream().getVideoTracks()[0]; return !!t && t.readyState === 'live' && t.getSettings().exposureTime === 40; }"), "lock after an unplug", 15)
        assert not errs, errs
    finally:
        ctx.close()


@browser_only
def test_mirror_preview_only_not_on_the_recording_stage(browser, server):
    base, app = server
    ctx, page, errs = _studio(browser, base)
    try:
        page.evaluate("() => { document.getElementById('csMirPrev').checked = true; document.getElementById('csMirPrev').onchange(); }")
        _until(lambda: (app.state.presenter.get("params") or {}).get("mirrorPreview") is True, "mirrorPreview in the live params")
        _until(lambda: page.evaluate("() => { const w = document.getElementById('stageFrame').contentWindow, L = w && w.KhPresenterLayer && w.KhPresenterLayer._L; return !!(L && L.nat && L.nat.p.mirror); }"), "Studio stage mirrored")
        sp = ctx.new_page()
        sp.goto(base + "/stage?capture=1")
        sp.wait_for_function("() => !!window.KhPresenterLayer && KhPresenterLayer._L.params && KhPresenterLayer._L.params.mirrorPreview", timeout=30000)
        _until(lambda: sp.evaluate("() => !!KhPresenterLayer._L.nat && KhPresenterLayer._L.natRunning"), "recording stage running", 20)
        assert sp.evaluate("() => KhPresenterLayer._L.nat.p.mirror") is False     # the take is not mirrored
        sp.close()
        assert not errs, errs
    finally:
        ctx.close()
