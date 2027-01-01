"""Small follow-ups:

* the lens cue ("Look at the lens") in the phone / second-screen prompter (/prompter): shown on hook beats, hidden on
  plain ones, 👁 Lens (L) switches it on that screen, and without its own choice it follows the Studio's View switch;
* Record → "Run Ready check before every take" (off by default): with it on, Record opens Ready to record? instead of
  starting, and its ● Record now starts the take; X's automatic retake is never held up.
"""
import json
import os
import shutil
import threading
import urllib.request
from pathlib import Path

import pytest

from khordegir.project import PKG_DIR

try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
needs_pw = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
LIVE_UI = PKG_DIR / "live_ui"
ROOT = PKG_DIR.parent


def _proj(tmp_path):
    proj = tmp_path / "p"
    proj.mkdir()
    (proj / "video.yaml").write_text(
        "title: t\nslides:\n"
        "  - say: Rome had a million people.\n    title: One\n"
        "  - say: The roads were paved with stone.\n    title: Two\n"
        "  - say: So why did it all fall apart?\n    title: Three\n", encoding="utf-8")
    return proj


def _server(app):
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def _go(base, n):
    req = urllib.request.Request(base + "/live/go", data=json.dumps({"action": "goto", "beat": n}).encode(), headers={"Content-Type": "application/json"})
    _NOPROXY.open(req, timeout=10).read()


def test_wiring_and_defaults():
    from khordegir.prefs_store import server_defaults
    assert server_defaults()["readyBeforeTake"] is False
    html = (LIVE_UI / "prompter.html").read_text(encoding="utf-8")
    assert "/live_ui/lens-cue.js" in html and 'id="bLens"' in html and "KhLensCue.onBeat(b, s.beat)" in html
    st = (LIVE_UI / "studio.html").read_text(encoding="utf-8")
    assert 'id="mReadyBeforeTake"' in st
    js = (LIVE_UI / "studio.js").read_text(encoding="utf-8")
    assert "readyBeforeTake: false" in js and "startRecording({ retake: true })" in js and '"readyBeforeTake", "soundOut"' in js
    feats = {f["id"] for f in json.loads((LIVE_UI / "studio-features.json").read_text(encoding="utf-8"))["features"]}
    assert {"ready_before_take", "lens_cue_phone"} <= feats


@needs_pw
def test_phone_prompter_shows_the_lens_cue(tmp_path):
    from khordegir.live import LiveApp
    app = LiveApp(_proj(tmp_path))
    srv, base = _server(app)
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=["--no-proxy-server"])
            ctx = b.new_context(viewport={"width": 420, "height": 800})
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(base + "/prompter?thumbs=0", wait_until="domcontentloaded")
            _go(base, 1)
            pg.wait_for_function("() => window.livePrompter.beat === 1", timeout=20000)
            pg.wait_for_selector("#read > #lensCue:not([hidden])", timeout=5000)
            assert "look at the lens" in pg.inner_text("#lensCue").lower()
            _go(base, 2)
            pg.wait_for_function("() => window.livePrompter.beat === 2", timeout=10000)
            assert pg.is_hidden("#lensCue")
            _go(base, 3)
            pg.wait_for_function("() => window.livePrompter.beat === 3", timeout=10000)
            assert pg.is_visible("#lensCue") and "fall apart" in pg.get_attribute("#lensCue", "title")
            # 👁 Lens (L): off on this screen, remembered
            pg.keyboard.press("l")
            assert pg.is_hidden("#lensCue") and pg.evaluate("localStorage.getItem('kp_lens')") == "0"
            pg.click("#bLens")
            assert pg.is_visible("#lensCue")
            # a tap on the text still turns the page (the cue never catches it)
            box = pg.locator("#read").bounding_box()
            pg.mouse.click(box["x"] + box["width"] * 0.25, box["y"] + 40)
            pg.wait_for_function("() => window.livePrompter.beat === 2", timeout=10000)
            assert not errs, errs
            ctx.close()
            # no choice of its own on this screen: it follows the Studio's View → Eye-contact cue
            app.save_prefs({"lensCue": False})
            ctx = b.new_context(viewport={"width": 420, "height": 800})
            pg = ctx.new_page()
            pg.goto(base + "/prompter?thumbs=0", wait_until="domcontentloaded")
            _go(base, 1)
            pg.wait_for_function("() => window.livePrompter.beat === 1", timeout=20000)
            pg.wait_for_function("() => !document.getElementById('bLens').classList.contains('on')", timeout=5000)
            assert pg.evaluate("(() => { const e = document.getElementById('lensCue'); return !e || e.hidden; })()")
            b.close()
    finally:
        srv.shutdown()


@needs_pw
def test_ready_check_before_every_take(tmp_path):
    from khordegir.live import LiveApp
    app = LiveApp(_proj(tmp_path))
    srv, base = _server(app)
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=["--no-proxy-server", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
            pg = b.new_page(viewport={"width": 1400, "height": 900})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(base + "/studio", wait_until="domcontentloaded")
            pg.wait_for_function("() => window.studio && window.studio.ready && !!window.KhReadyCheck", timeout=40000)
            assert pg.evaluate("studio.prefs().readyBeforeTake") is False and not pg.is_checked("#mReadyBeforeTake")
            # switched on: Record opens the check and does not start
            pg.evaluate("() => { const c = document.getElementById('mReadyBeforeTake'); c.checked = true; c.dispatchEvent(new Event('change')); }")
            assert pg.evaluate("studio.prefs().readyBeforeTake") is True
            pg.evaluate("studio.record()")
            pg.wait_for_selector("#readyCheck:not([hidden])", timeout=5000)
            assert pg.evaluate("!studio.rec && !studio.countingDown")
            # ● Record now: the check closes and the take starts (the countdown begins), without opening it again
            pg.click("#rcGo")
            pg.wait_for_function("() => !!studio.countingDown || !!studio.rec", timeout=15000)
            assert pg.evaluate("KhReadyCheck.isOpen()") is False and pg.evaluate("studio.readyGo") is False
            pg.evaluate("studio.record()")  # cancel the countdown / stop
            pg.wait_for_timeout(1500)
            if pg.evaluate("!!studio.rec"):
                pg.evaluate("studio.record()")
            pg.wait_for_function("() => !studio.rec && !studio.countingDown", timeout=20000)
            # Record pressed again while the check is open = Record now
            pg.evaluate("studio.record()")
            pg.wait_for_selector("#readyCheck:not([hidden])", timeout=5000)
            pg.evaluate("studio.record()")
            pg.wait_for_function("() => !!studio.countingDown || !!studio.rec", timeout=15000)
            assert pg.evaluate("KhReadyCheck.isOpen()") is False
            pg.evaluate("studio.record()")
            assert not [e for e in errs if "getUserMedia" not in e], errs
            b.close()
    finally:
        srv.shutdown()
