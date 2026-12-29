"""A history_map frame's PNG is a pure function of its seek time: the same whatever was drawn before it (polish round).

history-trade-network rendered c35eed46… / d82b016e… / 2de7d248… in different sessions (all first differing at frame
224, ~13 px where a flow mark tucks under the "Berenike" label halo), and history-battle-phases / history-route-campaign
had a "cold render" flake (frames 179–249 near the route head). The DOM at a frame is identical whatever the seek
history (and in every V8 tier: interpreter, --jitless, --always-turbofan); the raster was not. Round 2 re-inserted only
the per-frame <svg>'s wrapper; the base <svg>, its compositing and the overlay were still painted incrementally, and
Chromium's raster of a frame depended on the frames painted before it: history-map-layers frame 15 gave three different
PNGs after seeking 15, 14 → 15 or 0 … 15 (identical DOM), with or without Chromium's determinism switches
(--disable-partial-raster, --run-all-compositor-stages-before-draw, …). history_map now re-inserts its whole map box
every frame (new layout objects / paint clients / compositing each frame), so every frame is painted like a first one.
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


def _slide(example):
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    proj = load_project(ROOT / "examples" / example, auto_lipsync=False, fps=FPS)
    return _prepare_stage_slide(proj["slides"][0], "16:9", fps=FPS), proj["theme"]


def _shots(browser, slide, theme, frames):
    """A fresh page: seek + screenshot every frame in ``frames`` (as render.py does) → {frame: sha256}."""
    page = browser.new_page(viewport={"width": 1920, "height": 1080})
    page.add_init_script("window.__KHORDEGIR_CAPTURE__ = true")
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.route(re.compile(r"^https?://"), lambda r: r.abort())
    page.goto((STAGE / "stage.html").as_uri() + "?format=16:9", wait_until="load")
    page.evaluate("async ([s, th]) => await Stage.load(s, {theme: th, format: '16:9', fps: 30, transparent: false})", [slide, theme])
    out = {}
    for f in frames:
        page.evaluate("async t => { Stage.seek(t); if (Stage.mediaReady) await Stage.mediaReady(); }", f / FPS)
        out.setdefault(f, hashlib.sha256(page.screenshot(type="png")).hexdigest())
    page.close()
    assert not errors, errors
    return out


def _run(fn):
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.browser import launch_chromium
    try:
        with pw.sync_playwright() as p:
            b = launch_chromium(p)
            try:
                return fn(b)
            finally:
                b.close()
    except Exception as exc:
        if "Executable doesn't exist" in str(exc) or "playwright install" in str(exc):
            pytest.skip("Playwright Chromium not installed")
        raise


def test_map_layers_frame_15_does_not_depend_on_the_frames_drawn_before():
    """Failed before the fix: three different PNGs for frame 15 (identical DOM)."""
    slide, theme = _slide("history-map-layers")

    def go(b):
        return [_shots(b, slide, theme, hist)[15] for hist in ([15], [14, 15], list(range(16)), [40, 15])]
    got = _run(go)
    assert len(set(got)) == 1, got


def test_trade_network_frame_224_is_the_same_cold_warm_and_shuffled():
    slide, theme = _slide("history-trade-network")
    win = list(range(220, 229))
    shuffled = win[:]
    random.Random(224).shuffle(shuffled)

    def go(b):
        return (_shots(b, slide, theme, list(range(200, 229))),        # warm, in order (as render.py)
                _shots(b, slide, theme, shuffled),         # cold, shuffled
                _shots(b, slide, theme, [224]))                        # frame 224 first
    warm, cold, first = _run(go)
    for f in win:
        assert cold[f] == warm[f], f"frame {f} depends on the seek history"
    assert first[224] == warm[224]


def test_battle_cold_render_window_matches_a_warm_render():
    """history-battle-phases frames 179–249 (the old cold-render flake window): cold, sparse, reversed vs warm, in order."""
    slide, theme = _slide("history-battle-phases")
    probe = [179, 201, 215, 233, 249]

    def go(b):
        return (_shots(b, slide, theme, probe[::-1]), _shots(b, slide, theme, list(range(171, 250, 2))))
    cold, warm = _run(go)
    for f in probe:
        assert cold[f] == warm[f], f"battle frame {f} differs between a cold and a warm render"


def test_history_map_reinserts_its_map_box_every_frame():
    src = (ROOT / "khordegir" / "templates" / "history_map" / "template.js").read_text(encoding="utf-8")
    assert "host.removeChild(box); host.insertBefore(box, next);" in src
