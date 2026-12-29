"""A history_map frame is a pure function of its time, whatever was rasterised before it (Round 2 closeout).

history-trade-network rendered twice gave two different MP4s: from about frame 237 the "… ships to India" link label
differed by up to 40 levels. The DOM was identical; the raster was not. The dynamic layers' <svg> was re-rasterised
whole every frame by a per-time SUB-PIXEL shift of its content (Phase 2.2, < 1e-4 px). That shift moves text across
Skia's sub-pixel glyph bins, and a glyph run cached at an earlier frame's shift could be reused, so a glyph near a bin
edge depended on which frames had been rasterised before (and on cache timing). The shift is now a whole pixel
(0 / 1 px by frame parity) inside the <svg>, undone by the same whole pixel on the <svg> itself.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "khordegir" / "stage"
EX = ROOT / "examples" / "history-trade-network"
FPS = 30


def _page(p, slide, theme):
    from khordegir.browser import launch_chromium
    b = launch_chromium(p)
    page = b.new_page(viewport={"width": 1920, "height": 1080})
    page.add_init_script("window.__KHORDEGIR_CAPTURE__ = true")
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.route(re.compile(r"^https?://"), lambda r: r.abort())
    page.goto((STAGE / "stage.html").as_uri() + "?format=16:9", wait_until="load")
    page.evaluate("async ([s, th]) => await Stage.load(s, {theme: th, format: '16:9', fps: 30, transparent: false})", [slide, theme])
    return b, page, errors


def _shots(p, slide, theme, frames):
    """Seek + screenshot every frame in ``frames`` (as render.py does), return {frame: png}."""
    b, page, errors = _page(p, slide, theme)
    out = {}
    for f in frames:
        page.evaluate("async t => { Stage.seek(t); if (Stage.mediaReady) await Stage.mediaReady(); }", f / FPS)
        out[f] = page.screenshot(type="png")
    b.close()
    assert not errors, errors
    return out


def test_network_frames_do_not_depend_on_earlier_frames():
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    proj = load_project(EX, auto_lipsync=False, fps=FPS)
    slide = _prepare_stage_slide(proj["slides"][0], "16:9", fps=FPS)
    check = list(range(236, 246))
    try:
        with pw.sync_playwright() as p:
            long_run = _shots(p, slide, proj["theme"], list(range(196, 246)))   # many earlier rasters
            short_run = _shots(p, slide, proj["theme"], check)                 # none
            jump = _shots(p, slide, proj["theme"], [244, 236, 241, 237])       # out of order
    except Exception as exc:
        if "Executable doesn't exist" in str(exc) or "playwright install" in str(exc):
            pytest.skip("Playwright Chromium not installed")
        raise
    for f in check:
        assert long_run[f] == short_run[f], f"frame {f} depends on the frames rasterised before it"
    for f, png in jump.items():
        assert png == long_run[f], f"frame {f} depends on the seek order"


def test_dynamic_layer_is_reinserted_each_frame_and_never_moved():
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    proj = load_project(EX, auto_lipsync=False, fps=FPS)
    slide = _prepare_stage_slide(proj["slides"][0], "16:9", fps=FPS)
    try:
        with pw.sync_playwright() as p:
            b, page, errors = _page(p, slide, proj["theme"])
            page.evaluate("""() => { window.__wrapMoves = 0; const g = document.querySelector('[data-frame-wrap]');
                new MutationObserver((rs) => rs.forEach((r) => { if (Array.from(r.addedNodes).includes(g)) window.__wrapMoves++; }))
                  .observe(g.parentNode, { childList: true }); }""")
            got = []
            for f in (0, 1, 237, 238, 237, 719):
                page.evaluate("t => Stage.seek(t)", f / FPS)
                got.append(page.evaluate("""() => { const g = document.querySelector('[data-frame-wrap]'), s = g.parentNode;
                    return {g: g.getAttribute('transform'), s: s.style.transform, w: s.getAttribute('width'),
                            vb: s.getAttribute('viewBox'), moves: window.__wrapMoves, last: s.lastChild === g}; }"""))
            b.close()
    except Exception as exc:
        if "Executable doesn't exist" in str(exc) or "playwright install" in str(exc):
            pytest.skip("Playwright Chromium not installed")
        raise
    assert not errors
    for i, g in enumerate(got):
        assert g["g"] is None and g["s"] == ""          # nothing is shifted: no sub-pixel (or whole-pixel) transform
        assert g["w"] == "1920" and g["vb"] == "0 0 1920 1080" and g["last"]
        assert g["moves"] >= i + 1                       # re-inserted on every seek (new paint clients: full re-raster)
