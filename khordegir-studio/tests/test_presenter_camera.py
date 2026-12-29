"""Presenter Studio — the presenter is actually SEEN, and a camera that fails says so.

Report (2026-12-29): Layout "Full" (Alt+4) showed no camera at all. The stage page loaded its web fonts with a
render-blocking <link> to fonts.googleapis.com; where that host never answers (filtered networks, offline) the stage's
parser waited on it, so presenter-layer.js never ran — the Camera panel posted the switch, nothing drew it.

Headless Chromium with a fake camera (--use-fake-device-for-media-stream: a green test pattern) and WebGL2 via
SwiftShader:

* the presenter has visible pixels in its area for Off / Corner / Side / Full, with the Cutout view and the raw (Before)
  view, Auto-frame on and off — read from the composited page, the way a viewer sees it;
* the same through the Studio (Alt+4) while fonts.googleapis.com hangs — the reported case;
* Test camera (Alt+9): raw feed, camera list, resolution / fps; and the plain messages for permission denied, no camera,
  camera in use — in the Test camera panel, the panel's red box and the stage's own error card (never a blank stage).

Needs Playwright + Chromium (`python3 -m playwright install chromium`); skipped otherwise.
"""
import io
import json
import os
import threading
import time
import urllib.request

import numpy as np
import pytest

from khordegir.live import LiveApp

try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
pytestmark = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")

_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
GL = ["--autoplay-policy=no-user-gesture-required", "--no-proxy-server", "--enable-unsafe-swiftshader", "--use-angle=swiftshader",
      "--ignore-gpu-blocklist"]
FAKE = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"]
W, H = 1920, 1080

# getUserMedia failures, injected before any page script (Chromium has no switch for "no camera" / "camera busy")
_FAIL = """(() => {
  const kind = %r;
  const md = navigator.mediaDevices; if (!md) return;
  const err = { denied: ["NotAllowedError", "Permission denied"], none: ["NotFoundError", "Requested device not found"],
                busy: ["NotReadableError", "Could not start video source"] }[kind];
  md.getUserMedia = () => Promise.reject(new DOMException(err[1], err[0]));
  if (kind === "none") md.enumerateDevices = () => Promise.resolve([]);
})();"""


@pytest.fixture(scope="module")
def pw():
    with sync_playwright() as p:
        yield p


@pytest.fixture(scope="module")
def browser(pw):
    b = pw.chromium.launch(args=GL + FAKE)
    yield b
    b.close()


@pytest.fixture()
def server(tmp_path):
    proj = tmp_path / "proj"
    proj.mkdir()
    # a light slide, so the presenter (the fake camera's saturated green) is told apart from the stage by colour
    (proj / "video.yaml").write_text("title: t\nslides:\n  - say: hello there\n    title: One\n  - say: two\n    title: Two\n", encoding="utf-8")
    app = LiveApp(proj)
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def _post(base, change):
    req = urllib.request.Request(base + "/live/presenter/set", data=json.dumps(change).encode(), method="POST",
                                 headers={"Content-Type": "application/json"})
    return json.loads(_NOPROXY.open(req, timeout=10).read())


def _until(fn, what, timeout=25.0):
    end = time.time() + timeout
    last = None
    while time.time() < end:
        last = fn()
        if last:
            return last
        time.sleep(0.2)
    raise AssertionError(f"timed out waiting for {what} (last: {last!r})")


def _shot(page, clip=None):
    from PIL import Image
    png = page.screenshot(clip=clip) if clip else page.screenshot()
    return np.asarray(Image.open(io.BytesIO(png)).convert("RGB")).astype(np.int16)


def _green(img):
    """Share of pixels of the fake camera's saturated green (nothing on the stage or the sets is that colour)."""
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    return float(((g > 90) & (g > r + 45) & (g > b + 45)).mean())


def _area(rect):
    """The presenter's on-screen box (the camera picture ∩ the 1920×1080 frame), as a screenshot clip."""
    x0, y0 = max(0, rect["x"]), max(0, rect["y"])
    x1, y1 = min(W, rect["x"] + rect["w"]), min(H, rect["y"] + rect["h"])
    assert x1 - x0 > 40 and y1 - y0 > 40, f"presenter off screen: {rect}"
    return {"x": x0, "y": y0, "width": x1 - x0, "height": y1 - y0}


def _stage(browser, base, init_script=None):
    ctx = browser.new_context(viewport={"width": W, "height": H}, permissions=["camera", "microphone"])
    if init_script:
        ctx.add_init_script(init_script)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(base + "/stage")
    page.wait_for_function("() => window.liveStage && window.liveStage.ready && window.KhPresenterLayer && KhPresenterLayer.status().state", timeout=30000)
    return ctx, page, errs


def _status(page):
    return page.evaluate("() => KhPresenterLayer.status()")


# ------------------------------------------------------------------ visible in every layout
@pytest.mark.parametrize("view,auto", [("cutout", True), ("cutout", False), ("before", True), ("before", False)])
def test_presenter_visible_in_every_layout(browser, server, view, auto):
    ctx, page, errs = _stage(browser, server)
    try:
        _post(server, {"enabled": False, "spec": {"layout": "off"}})
        _until(lambda: _status(page)["enabled"] is False, "presenter off")
        time.sleep(0.8)
        off = _green(_shot(page))
        assert off < 0.002, f"green on the stage with the presenter off: {off}"
        seen = {}
        for layout in ("corner", "side", "full"):
            _post(server, {"enabled": True, "view": view, "autoFrame": auto, "spec": {"layout": layout}})
            st = _until(lambda: (lambda s: s if s["state"]["layout"] == layout and s["opacity"] >= 0.99 and s["rect"] and s["fps"] > 0 else None)(_status(page)),
                        f"{layout} drawn ({view}, auto-frame {auto})")
            time.sleep(1.2)  # the layout glide (0.6 s) has landed
            st = _status(page)
            assert not st["error"], st["error"]
            assert st["visible"] > 0.04, f"{layout}: presenter covers {st['visible']:.3f} of the frame: {st['rect']}"
            box = _area(st["rect"])
            g = _green(_shot(page, box))
            seen[layout] = g
            # Cutout: the fake camera has no white wall, so it is all foreground; Before: the raw camera. Either way
            # most of the presenter's box is the camera's picture (the corner bubble shares its box with the slide)
            assert g > 0.25, f"{layout} ({view}, auto-frame {auto}): only {g:.3f} of the presenter's box shows the camera"
        _post(server, {"spec": {"layout": "off"}})
        _until(lambda: _status(page)["state"]["layout"] == "off", "back to off")
        _until(lambda: _status(page)["opacity"] == 0 or not _status(page)["running"], "faded out")
        time.sleep(0.5)
        assert _green(_shot(page)) < 0.002, "presenter still drawn after Off"
        assert not errs, errs
    finally:
        ctx.close()


# ------------------------------------------------------------------ the reported case, through the Studio
def _studio(browser, base, init_script=None, hang_fonts=False):
    ctx = browser.new_context(viewport={"width": 1400, "height": 900}, permissions=["camera", "microphone"])
    if init_script:
        ctx.add_init_script(init_script)
    held = []
    if hang_fonts:  # fonts.googleapis.com never answers (a filtered network): the request is held, never fulfilled
        ctx.route("https://fonts.googleapis.com/**", lambda r: held.append(r))
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(base + "/studio", wait_until="domcontentloaded")
    page.wait_for_function("() => window.studio && window.studio.ready && !!window.KhPresenterPanel", timeout=40000)
    page.locator("body").click(position={"x": 5, "y": 5})
    return ctx, page, errs


_LAYER = "() => { const w = document.getElementById('stageFrame').contentWindow; return w && w.KhPresenterLayer ? w.KhPresenterLayer.status() : null }"


def test_studio_alt4_shows_presenter_even_when_web_fonts_hang(browser, server):
    ctx, page, errs = _studio(browser, server, hang_fonts=True)
    try:
        page.evaluate("() => KhPresenterPanel.open()")
        page.keyboard.press("Alt+4")
        st = _until(lambda: (lambda s: s if s and (s.get("state") or {}).get("layout") == "full" and s["opacity"] >= 0.99 and s["fps"] > 0 else None)(page.evaluate(_LAYER)),
                    "the embedded stage draws the presenter in Full", timeout=40)
        time.sleep(1.2)
        st = page.evaluate(_LAYER)
        box = page.locator("#stageBox").bounding_box()
        s = box["width"] / W
        r = st["rect"]
        x0, y0 = max(0, r["x"]) * s, max(0, r["y"]) * s
        x1, y1 = min(W, r["x"] + r["w"]) * s, min(H, r["y"] + r["h"]) * s
        g = _green(_shot(page, {"x": box["x"] + x0, "y": box["y"] + y0, "width": x1 - x0, "height": y1 - y0}))
        assert g > 0.25, f"Full: only {g:.3f} of the presenter's box shows the camera"
        # the panel shows the layout it is in (the report's panel had no layout lit at all)
        assert page.evaluate("() => (document.querySelector('#cpLayouts .on') || {}).dataset.layout") == "full"
        assert page.locator("#cpErr").is_hidden()
        assert not errs, errs
    finally:
        ctx.close()


# ------------------------------------------------------------------ Test camera
def test_camera_test_panel_shows_raw_feed_devices_and_format(browser, server):
    ctx, page, errs = _studio(browser, server)
    try:
        page.keyboard.press("Alt+9")
        page.wait_for_selector("#cpTest:not([hidden])")
        _until(lambda: page.evaluate("() => document.getElementById('cpTestVideo').videoWidth") > 0, "raw feed plays")
        _until(lambda: "fps measured" in page.locator("#cpTestInfo").inner_text(), "measured fps")
        info = page.locator("#cpTestInfo").inner_text()
        assert "×" in info and "fps" in info, info
        assert "Camera works" in page.locator("#cpTestMsg").inner_text()
        opts = page.evaluate("() => [...document.querySelectorAll('#cpTestDev option')].map(o => [o.value, o.textContent])")
        assert opts and opts[0][0], opts  # at least the fake camera, with a real device id
        # the raw feed is the camera: mostly the fake camera's green
        assert _green(_shot(page, page.locator("#cpTestVideo").bounding_box())) > 0.3
        # picking a camera keeps it for next time (prefs.camDev, shared with the webcam PiP) and reopens the feed
        page.select_option("#cpTestDev", opts[0][0])
        _until(lambda: page.evaluate("() => window.studio.prefs().camDev") == opts[0][0], "camera choice saved")
        _until(lambda: "Camera works" in page.locator("#cpTestMsg").inner_text(), "feed reopened")
        # also from the Record menu button and the panel's own button
        page.locator("#cpTestClose").click()
        assert page.locator("#cpTest").is_hidden()
        page.evaluate("() => studio.act('cameraTest')")
        page.wait_for_selector("#cpTest:not([hidden])")
        assert page.locator("[data-feature='record.camera_test']").count() >= 1
        assert not errs, errs
    finally:
        ctx.close()


@pytest.mark.parametrize("kind,title", [("denied", "Camera permission denied"), ("none", "No camera found"), ("busy", "Camera in use by another app")])
def test_camera_test_panel_explains_failures(browser, server, kind, title):
    ctx, page, errs = _studio(browser, server, init_script=_FAIL % kind)
    try:
        page.keyboard.press("Alt+9")
        page.wait_for_selector("#cpTest:not([hidden])")
        _until(lambda: title in page.locator("#cpTestMsg").inner_text(), f"Test camera says {title}")
        assert "bad" in page.get_attribute("#cpTestMsg", "class")
        # the panel's red box says it too (with Retry), and turning the cutout on keeps saying it on the stage
        _until(lambda: page.locator("#cpErr").is_visible() and title in page.locator("#cpErrT").inner_text(), "red box in the panel")
        page.keyboard.press("Alt+4")
        _until(lambda: page.locator("#cpErr").is_visible() and title in page.locator("#cpErrT").inner_text(), "red box while on")
        assert not errs, errs
    finally:
        ctx.close()


@pytest.mark.parametrize("kind,title", [("denied", "Camera permission denied"), ("none", "No camera found"), ("busy", "Camera in use by another app")])
def test_stage_shows_camera_error_instead_of_blank(browser, server, kind, title):
    ctx, page, errs = _stage(browser, server, init_script=_FAIL % kind)
    try:
        _post(server, {"enabled": True, "spec": {"layout": "full"}})
        _until(lambda: (_status(page).get("cameraError") or {}).get("title") == title, f"stage knows: {title}")
        card = page.locator("#plErr")
        _until(lambda: card.is_visible(), "error card on the stage")
        assert title in card.inner_text() and "Test camera" in card.inner_text()
        # Off hides the card again: nothing is wanted from the camera
        _post(server, {"spec": {"layout": "off"}})
        _until(lambda: card.is_hidden(), "card hidden when off")
        assert not errs, errs
    finally:
        ctx.close()


def test_real_permission_denial_without_fake_ui(pw, server):
    """No --use-fake-ui-for-media-stream and no camera permission: Chromium itself refuses the camera (the full Chromium
    in new headless mode answers a prompt nobody sees with NotAllowedError; the headless shell has no prompt at all)."""
    try:
        b = pw.chromium.launch(channel="chromium", args=GL + ["--use-fake-device-for-media-stream"])
    except Exception as e:  # pragma: no cover - only the headless shell installed
        pytest.skip(f"full Chromium not installed: {e}")
    try:
        ctx = b.new_context(viewport={"width": W, "height": H})
        page = ctx.new_page()
        page.goto(server + "/stage")
        page.wait_for_function("() => window.KhPresenterLayer && KhPresenterLayer.status().state", timeout=30000)
        _post(server, {"enabled": True, "spec": {"layout": "full"}})
        st = _until(lambda: _status(page).get("cameraError"), "the refusal reaches the stage")
        assert st["code"] == "denied", st
        assert "NotAllowedError" in st.get("detail", ""), st
        assert page.locator("#plErr").is_visible()
        ctx.close()
    finally:
        b.close()


def test_camera_unplugged_mid_show_is_reported_and_retried(browser, server):
    ctx, page, errs = _stage(browser, server)
    try:
        _post(server, {"enabled": True, "spec": {"layout": "full"}})
        _until(lambda: _status(page)["fps"] > 0, "drawing")
        page.evaluate("() => KhPresenterLayer._L.stream.getVideoTracks().forEach(t => { t.stop(); t.onended && t.onended(); })")
        _until(lambda: (_status(page).get("cameraError") or {}).get("code") == "in-use", "the stopped camera is reported")
        # the layer opens the camera again by itself (3 s retry) and the card goes away
        _until(lambda: not _status(page).get("cameraError") and _status(page)["running"], "camera back", timeout=20)
        assert page.locator("#plErr").is_hidden()
        assert not errs, errs
    finally:
        ctx.close()
