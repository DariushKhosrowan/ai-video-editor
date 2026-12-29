"""Low-CPU stage preview (2026-12-21): the Studio's embedded stage draws at most 30 fps, less in Low-power preview,
nothing while hidden / off screen, and the frame loop resumes on the real clock. Only the PREVIEW changes: what a
recording or an export contains is a pure function of t and is never capped."""
from __future__ import annotations

import os
import re
import shutil
import threading
from pathlib import Path

import pytest

from khordegir.live import LiveApp
from khordegir.project import PKG_DIR

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
LIVE_UI = PKG_DIR / "live_ui"
CORE = (PKG_DIR / "stage" / "core.js").read_text(encoding="utf-8")
STAGE_HTML = (LIVE_UI / "stage.html").read_text(encoding="utf-8")
STUDIO_JS = (LIVE_UI / "studio.js").read_text(encoding="utf-8")
STUDIO_HTML = (LIVE_UI / "studio.html").read_text(encoding="utf-8")
RECORDER = (ROOT.parent / "desktop" / "lib" / "recorder.js")

try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
needs_browser = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
needs_deck = pytest.mark.skipif(not (DECK / "video.yaml").is_file(), reason="deck not present")


def test_cap_only_on_the_studio_preview():
    # the cap is opt-in: core.js defaults to every frame, only stage.html?studio=1 (never capture=1 or a thumbnail) sets 30
    assert "S._preview = { fps: 0, ambientFps: 0, paused: false };" in CORE
    m = re.search(r'if \(q\.get\("studio"\) === "1" && q\.get\("capture"\) !== "1" && !thumb && Stage\.setPreview\) \{\s*Stage\.setPreview\(\{ fps: 30 \}\);', STAGE_HTML)
    assert m, "the embedded preview must default to 30 fps, the desktop capture stage must not"
    # the export / stills path seeks frame by frame and never runs the play loop
    for f in ("render.py", "reel.py", "stills.py"):
        p = PKG_DIR / f
        if p.is_file():
            assert "Stage.play(" not in p.read_text(encoding="utf-8"), f


def test_studio_never_throttles_a_preview_that_is_being_filmed():
    assert "const previewFilmed = () =>" in STUDIO_JS
    assert "const cfg = filmed ? { fps: 0, ambientFps: 0, paused: false, lite: false }" in STUDIO_JS
    assert 'id="mLowPower"' in STUDIO_HTML and 'id="mLowPowerAuto"' in STUDIO_HTML
    assert "lowPower: false, lowPowerAuto: true" in STUDIO_JS


def test_desktop_capture_stage_runs_uncapped_while_recording():
    js = RECORDER.read_text(encoding="utf-8")
    assert "paused: ${on ? \"false\" : \"true\"}, fps: 0, ambientFps: 0" in js
    # resumed before the first painted frame of a take
    assert re.search(r"await this\._stageAnimate\(true\);\s*wc\.startPainting\(\);", js)


def _serve(app):
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


@needs_browser
@needs_deck
def test_preview_loop_caps_pauses_and_resumes_on_the_real_clock(tmp_path):
    proj = tmp_path / DECK.name
    shutil.copytree(DECK, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings"))
    srv, base = _serve(LiveApp(proj))
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=["--no-proxy-server"])
            page = b.new_page(viewport={"width": 1280, "height": 720})
            page.goto(base + "/stage?studio=1&mute=1")
            page.wait_for_function("window.liveStage && window.liveStage.ready && Stage._playing", timeout=30000)
            # seeks per second next to the display frames (rAF callbacks) they had: a loaded CI box may run rAF slower
            count = """async (ms) => { let n = 0, f = 0; const s = Stage.seek, r = window.requestAnimationFrame;
                Stage.seek = function () { n++; return s.apply(this, arguments); };
                window.requestAnimationFrame = (cb) => r.call(window, (t) => { f++; cb(t); });
                await new Promise((res) => setTimeout(res, ms)); Stage.seek = s; window.requestAnimationFrame = r;
                return { seeks: n * 1000 / ms, frames: f * 1000 / ms }; }"""
            assert page.evaluate("() => Stage._preview.fps") == 30
            c = page.evaluate(count, 1500)
            assert 0 < c["seeks"] <= 33, c  # never above 30 fps, whatever the display rate
            if c["frames"] >= 50:
                assert c["seeks"] <= 0.7 * c["frames"], c  # a 60 Hz display: every other frame is skipped
            page.evaluate("() => Stage.setPreview({ paused: true })")
            assert page.evaluate(count, 800)["seeks"] == 0  # hidden / off screen: nothing drawn, no watchdog either
            t_before = page.evaluate("() => Stage._t")
            page.wait_for_timeout(700)
            page.evaluate("() => Stage.setPreview({ paused: false })")
            # resumed on the real clock: the first frame is already ~0.7 s later, not where it stopped
            assert page.evaluate("() => Stage._t") - t_before >= 0.6
            page.evaluate("() => Stage.setPreview({ fps: 0 })")
            c = page.evaluate(count, 1500)
            assert c["seeks"] >= 0.85 * c["frames"] > 0, c  # uncapped (the desktop recording stage): every display frame
            b.close()
    finally:
        srv.shutdown()
