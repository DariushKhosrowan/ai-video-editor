"""Camera panel — one-click ↺ Reset and the Scan background flow (camera-cutout upgrade, docs/camera-cutout.md).

* server (no browser): the background scan (plate + noise map) is saved and Reset / Forget removes both files and the
  live state's plate, so no stage compares against a stale empty room;
* Studio in headless Chromium with a fake camera: after every setting was moved (sliders, matte, model, room blur,
  polish, view, guides, auto-frame, 1080p, a stored scan), ↺ Reset puts EVERY one back to its default, forgets the scan
  on the server and in the prefs, and lands on the default look for the layout (full → Blur background, corner →
  Corner bubble); it asks first (a "Cancel" changes nothing);
* Scan background: the 5…1 countdown, the scan saved to the server ("Background saved ✓", Re-scan button), the prefs
  remember when; Forget scan clears it again.
"""
import json
import os
import threading
import time
import urllib.request

import pytest

from khordegir.live import LiveApp

try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
browser_only = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")

_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
GL = ["--autoplay-policy=no-user-gesture-required", "--no-proxy-server", "--enable-unsafe-swiftshader", "--use-angle=swiftshader",
      "--ignore-gpu-blocklist", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"]
PNG1 = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360f8cf"
                     "c0f01f0005000201a5d5a0e30000000049454e44ae426082")


from khordegir import pro_camera as _pro
RESET_PARAMS = _pro.pro_default({"cutout": False})

def _proj(tmp_path):
    proj = tmp_path / "proj"
    proj.mkdir()
    (proj / "video.yaml").write_text("title: t\nslides:\n  - say: hello there\n    title: One\n", encoding="utf-8")
    return proj


# ------------------------------------------------------------------------------------------------ server
def test_scan_saved_then_forgotten_on_the_server(tmp_path):
    app = LiveApp(_proj(tmp_path))
    r = app.save_plate_noise(PNG1)
    assert r["noise"].startswith("/project/presenter/plate-noise.png")
    # which camera made the scan (P8: every stage ignores a scan from another camera / size)
    m = app.save_plate_meta(json.dumps({"cam": {"label": "Iriun Webcam", "w": 1280, "h": 720}, "luma": 0.6, "at": 5}).encode())
    assert m["meta"]["cam"] == {"label": "Iriun Webcam", "w": 1280, "h": 720}
    r = app.save_plate(PNG1)
    d = tmp_path / "proj" / "presenter"
    assert (d / "plate.png").is_file() and (d / "plate-noise.png").is_file()
    assert json.loads((d / "plate.json").read_text())["cam"]["w"] == 1280
    assert app.state.presenter["plate"].startswith("/project/presenter/plate.png")
    out = app.clear_plate()
    assert sorted(out["removed"]) == ["plate-noise.png", "plate.json", "plate.png"]
    assert not (d / "plate.png").exists() and not (d / "plate-noise.png").exists() and not (d / "plate.json").exists()
    assert app.state.presenter["plate"] == ""
    assert app.clear_plate()["removed"] == []          # forgetting twice is harmless


# ------------------------------------------------------------------------------------------------ browser
@pytest.fixture(scope="module")
def browser():
    if not _HAVE_PW:
        pytest.skip("playwright not installed")
    with sync_playwright() as p:
        b = p.chromium.launch(args=GL)
        yield b
        b.close()


@pytest.fixture()
def served(tmp_path):
    proj = _proj(tmp_path)
    app = LiveApp(proj)
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", proj
    srv.shutdown()


def _until(fn, what, timeout=25.0):
    end = time.time() + timeout
    last = None
    while time.time() < end:
        last = fn()
        if last:
            return last
        time.sleep(0.2)
    raise AssertionError(f"timed out waiting for {what} (last: {last!r})")


def _live(base):
    return json.loads(_NOPROXY.open(base + "/live/presenter", timeout=10).read())["state"]


def _studio(browser, base):
    ctx = browser.new_context(viewport={"width": 1400, "height": 900}, permissions=["camera", "microphone"])
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(base + "/studio", wait_until="domcontentloaded")
    page.wait_for_function("() => window.studio && window.studio.ready && !!window.KhPresenterPanel", timeout=40000)
    page.evaluate("() => { KhPresenterPanel.open(); KhPresenterPanel.setEnabled(true); KhPresenterPanel.switchTo({ layout: 'full', look: 'dark-studio' }); }")
    page.wait_for_function("() => { const w = document.getElementById('stageFrame').contentWindow; return w && w.KhPresenterLayer && w.KhPresenterLayer.status().state; }", timeout=40000)
    return ctx, page, errs


_MESS = """async () => {
  const P = KhPresenterPanel._P, pr = studio.prefs();
  P.state.params = { chroma: 0.11, shadow: 0.84, feather: 3.5, temporal: 0.9, despill: 0.1, segTrust: 0.2, exposure: 0.8, warmth: 0.3,
    mirror: true, matte: "key", segModel: "multiclass", bgBlur: 1, bgDim: 0.9, bgDesat: 1, polishOn: false, polish: 0.1, mlTemporal: 0.95, plateFuse: 0.2 };
  P.state.view = "matte"; P.state.autoFrame = false; P.state.guides = true;
  pr.presenter.quality = "1080p"; pr.presenter.scan = { at: 1, luma: 0.5, noise: 0.01, person: 0 };
  studio.savePrefs && studio.savePrefs();
  await fetch("/live/presenter/set", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ params: P.state.params, view: "matte", autoFrame: false }) });
  // a stored background scan on the server
  const png = await (await fetch("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGNg+M/AwAAFAAIBpdWg4wAAAABJRU5ErkJggg==")).blob();
  return (await (await fetch("/live/presenter/plate", { method: "POST", body: png })).json()).ok;
}"""


@browser_only
def test_reset_puts_every_setting_back_and_forgets_the_scan(browser, served):
    base, proj = served
    ctx, page, errs = _studio(browser, base)
    try:
        assert page.evaluate(_MESS) is True
        assert (proj / "presenter" / "plate.png").is_file()
        _until(lambda: _live(base).get("view") == "matte", "messed-up state on the server")
        # it asks first: Cancel changes nothing
        page.once("dialog", lambda d: d.dismiss())
        assert page.evaluate("() => KhPresenterPanel.resetAll()") is False
        assert page.evaluate("() => KhPresenterPanel._P.state.params.chroma") == 0.11
        # OK → everything back
        page.once("dialog", lambda d: d.accept())
        page.locator("#cpResetAll").click()
        _until(lambda: "Reset ✓" in page.locator("#cpScanStat").inner_text(), "reset finished")
        st = page.evaluate("""() => { const P = KhPresenterPanel._P, pr = studio.prefs().presenter;
          return { params: P.state.params, view: P.state.view, auto: P.state.autoFrame, guides: P.state.guides, locked: !!P.locked,
                   quality: pr.quality, scan: pr.scan || null, saved: pr.params, savedView: pr.view, stat: document.getElementById('cpScanStat').textContent,
                   scanBtn: document.getElementById('cpScan').textContent }; }""")
        # every setting back to the defaults; Background removal stays explicitly off (the natural camera's default)
        # Reset = out of the box: no cutout, Pro camera + Smart camera on (pro_camera.pro_default)
        assert st["params"] == RESET_PARAMS and st["saved"] == RESET_PARAMS
        assert st["view"] == "cutout" and st["savedView"] == "cutout"
        assert st["auto"] is True and st["guides"] is False and st["locked"] is False
        assert st["quality"] == "720p" and st["scan"] is None
        assert "Reset ✓" in st["stat"] and st["scanBtn"].startswith("Scan background")
        # the server forgot the scan and took the defaults; every stage follows
        assert not (proj / "presenter" / "plate.png").exists()
        live = _until(lambda: (lambda s: s if s.get("view") == "cutout" and (s.get("params") or {}) == RESET_PARAMS else None)(_live(base)), "server state reset")
        assert not live.get("plate") and live.get("autoFrame") is True
        _until(lambda: (_live(base).get("spec") or {}).get("look") == "blur-room", "full layout → Blur background")
        lay = page.evaluate("() => document.getElementById('stageFrame').contentWindow.KhPresenterLayer.status()")
        _until(lambda: page.evaluate("() => document.getElementById('stageFrame').contentWindow.KhPresenterLayer.status().plate") is False, "stage dropped the plate")
        assert lay["state"]["layout"] == "full"
        # corner → Corner bubble
        page.evaluate("() => KhPresenterPanel.switchTo({ layout: 'corner', look: 'dark-studio' })")
        _until(lambda: (_live(base).get("spec") or {}).get("layout") == "corner", "corner")
        _until(lambda: page.evaluate("() => (document.getElementById('stageFrame').contentWindow.KhPresenterLayer.status().state || {}).layout") == "corner", "stage in corner")
        assert page.evaluate("() => KhPresenterPanel.resetAll(true)") is True
        _until(lambda: (_live(base).get("spec") or {}).get("look") == "corner-bubble", "corner → Corner bubble")
        assert not errs, errs
    finally:
        ctx.close()


@browser_only
def test_scan_background_countdown_saves_and_forget_clears(browser, served):
    base, proj = served
    ctx, page, errs = _studio(browser, base)
    try:
        page.evaluate("() => { window.__scan = KhPresenterPanel.scanBackground(); }")
        # the big 5…1 countdown, then the scan itself
        _until(lambda: page.evaluate("() => !document.getElementById('cpCount').hidden && document.getElementById('cpCount').textContent") == "5", "countdown 5")
        assert page.locator("#cpScan").is_disabled()
        _until(lambda: page.evaluate("() => document.getElementById('cpCount').textContent") in ("2", "1"), "countdown runs", timeout=8)
        page.evaluate("() => window.__scan")
        _until(lambda: "Background saved ✓" in page.locator("#cpScanStat").inner_text() or "Could not" in page.locator("#cpScanStat").inner_text(), "scan done", timeout=60)
        assert "Background saved ✓" in page.locator("#cpScanStat").inner_text(), page.locator("#cpScanStat").inner_text()
        assert page.locator("#cpCount").is_hidden() and not page.locator("#cpScan").is_disabled()
        assert page.locator("#cpScan").inner_text().startswith("Re-scan")
        assert (proj / "presenter" / "plate.png").is_file()
        assert _live(base).get("plate", "").startswith("/project/presenter/plate.png")
        scan = page.evaluate("() => studio.prefs().presenter.scan")
        assert scan and scan["at"] > 0 and 0 <= scan["luma"] <= 1
        # Forget scan
        page.locator("#cpForget").click()
        _until(lambda: "Scan forgotten" in page.locator("#cpScanStat").inner_text(), "forgotten")
        assert not (proj / "presenter" / "plate.png").exists() and not _live(base).get("plate")
        assert page.evaluate("() => studio.prefs().presenter.scan || null") is None
        assert page.locator("#cpScan").inner_text().startswith("Scan background")
        assert not errs, errs
    finally:
        ctx.close()
