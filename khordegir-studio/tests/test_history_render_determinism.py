"""History frames are the same bytes in every browser process, whatever the load, the seek order or the host (polish round).

history-trade-network rendered c35eed46… / d82b016e… / 2de7d248… in different sessions (all first differing at frame
224, ~13 px at a flow mark tucking under the "Berenike" label halo), and history-battle-phases / history-route-campaign
had a cold-render flake (frames 179–249 near the route head). The DOM at a frame is a pure function of its time (the
same in every process and in every V8 tier: interpreter, --jitless, --always-turbofan); what differed was Chromium's
compositor. render.py therefore launches Chromium with ``browser.DETERMINISTIC_RENDER_ARGS``: every frame runs all
compositor stages (raster of every tile included) before it is drawn, an invalidated tile is rasterised from a cleared
buffer (no partial raster over a recycled tile), one raster thread, Skia's baseline (not host-CPU-picked) code paths,
sRGB output. On the 2-CPU arm64 sandbox these switches change no pixel; these tests pin that and the wiring.
"""
from __future__ import annotations

import hashlib
import random
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "khordegir" / "stage"
FPS = 30


def test_render_launches_chromium_with_the_deterministic_switches():
    from khordegir import browser
    src = (ROOT / "khordegir" / "render.py").read_text(encoding="utf-8")
    assert "launch_chromium(pw, deterministic=True)" in src
    for a in ("--run-all-compositor-stages-before-draw", "--disable-partial-raster", "--num-raster-threads=1",
              "--disable-skia-runtime-opts", "--force-color-profile=srgb"):
        assert a in browser.DETERMINISTIC_RENDER_ARGS
    # extra args are kept after the deterministic ones, duplicates dropped
    assert browser.deterministic_args(["--foo", "--disable-partial-raster"]) == list(browser.DETERMINISTIC_RENDER_ARGS) + ["--foo"]

    seen = {}

    class _Chromium:
        def launch(self, **kw):
            seen.update(kw)
            return "browser"

    class _PW:
        chromium = _Chromium()

    assert browser.launch_chromium(_PW(), deterministic=True, args=["--x"]) == "browser"
    assert seen["headless"] is True and seen["args"] == list(browser.DETERMINISTIC_RENDER_ARGS) + ["--x"]
    seen.clear()
    browser.launch_chromium(_PW())
    assert "args" not in seen   # previews / stills / tests: unchanged


def _slide(example):
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    proj = load_project(ROOT / "examples" / example, auto_lipsync=False, fps=FPS)
    return _prepare_stage_slide(proj["slides"][0], "16:9", fps=FPS), proj["theme"]


def _shots(p, slide, theme, frames, *, deterministic, throttle=None):
    """A fresh browser process: seek + screenshot every frame (as render.py does) → {frame: sha256}."""
    from khordegir.browser import launch_chromium
    b = launch_chromium(p, deterministic=deterministic)
    page = b.new_page(viewport={"width": 1920, "height": 1080})
    page.add_init_script("window.__KHORDEGIR_CAPTURE__ = true")
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.route(re.compile(r"^https?://"), lambda r: r.abort())
    page.goto((STAGE / "stage.html").as_uri() + "?format=16:9", wait_until="load")
    page.evaluate("async ([s, th]) => await Stage.load(s, {theme: th, format: '16:9', fps: 30, transparent: false})", [slide, theme])
    if throttle:   # a loaded machine: the main thread runs `throttle` times slower
        cdp = page.context.new_cdp_session(page)
        cdp.send("Emulation.setCPUThrottlingRate", {"rate": throttle})
    out = {}
    for f in frames:
        page.evaluate("async t => { Stage.seek(t); if (Stage.mediaReady) await Stage.mediaReady(); }", f / FPS)
        out[f] = hashlib.sha256(page.screenshot(type="png")).hexdigest()
    b.close()
    assert not errors, errors
    return out


def _run(fn):
    pw = pytest.importorskip("playwright.sync_api")
    try:
        with pw.sync_playwright() as p:
            return fn(p)
    except Exception as exc:
        if "Executable doesn't exist" in str(exc) or "playwright install" in str(exc):
            pytest.skip("Playwright Chromium not installed")
        raise


def test_trade_network_frame_224_is_the_same_in_every_process_load_and_order():
    slide, theme = _slide("history-trade-network")
    win = list(range(220, 229))
    shuffled = win[:]
    random.Random(224).shuffle(shuffled)

    def go(p):
        return (_shots(p, slide, theme, list(range(200, 229)), deterministic=True),         # warm, in order
                _shots(p, slide, theme, shuffled, deterministic=True, throttle=4),           # cold, shuffled, "loaded"
                _shots(p, slide, theme, win, deterministic=False))                           # Chromium defaults
    warm, cold, default = _run(go)
    for f in win:
        assert cold[f] == warm[f], f"frame {f} depends on the process / load / seek order"
        assert default[f] == warm[f], f"frame {f}: the deterministic switches changed pixels"


def test_battle_cold_render_window_matches_a_warm_render():
    """history-battle-phases frames 179–249 (the old cold-render flake window) — cold, sparse vs warm, sequential."""
    slide, theme = _slide("history-battle-phases")
    probe = [179, 200, 214, 233, 249]

    def go(p):
        return (_shots(p, slide, theme, probe[::-1], deterministic=True, throttle=4),
                _shots(p, slide, theme, list(range(170, 250, 1)), deterministic=True))
    cold, warm = _run(go)
    for f in probe:
        assert cold[f] == warm[f], f"battle frame {f} differs between a cold and a warm render"
