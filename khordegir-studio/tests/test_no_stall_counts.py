"""No-stall rule (2026-12-17): a count-up never sits at 0 in the Studio / live stage / editor.

Root cause of the bug: VK.clock treated every bare number as SECONDS, so `count_at: "213"` (the spoken word "213")
started the vote_tally count 213 s (3½ minutes) into the beat on the live stage. Now a number is a word of say first,
the count starts within 0.3 s (vote_tally lands by 0.6 s), and a stalled / undriven playback clock settles at the
reveal's end instead of showing 0."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
STAGE = ROOT / "khordegir" / "stage" / "stage.html"

BEAT1 = {
    "template": "vote_tally", "say": "213 to 208. On December 10, members of the US House voted",
    "body": "US HOUSE OF REPRESENTATIVES · DEC 10, 2026", "subtitle": "Lawmakers vote: bring US forces *home* from the Iran war?",
    "yeas": 213, "nays": 208, "unit": "lawmakers", "result": "PASSED", "result_at": "voted", "count_at": "213",
    "presenter": "hidden", "layout": "SLIDE",
}
NUMS = ("[...document.querySelectorAll('.vk-vote_tally div')]"
        ".filter(e => e.children.length === 0 && /^\\d+$/.test(e.textContent)).map(e => e.textContent)")


def _chromium_ok():
    if os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1":
        return False
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            pw.chromium.launch(headless=True).close()
        return True
    except Exception:
        return False


needs_browser = pytest.mark.skipif(not _chromium_ok(), reason="headless Chromium not available")


@pytest.fixture(scope="module")
def page():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True)
        pg = b.new_page(viewport={"width": 1920, "height": 1080})
        pg.goto(STAGE.as_uri() + "?format=16:9", wait_until="load")
        pg.wait_for_function("window.Stage && Stage.VK")
        yield pg
        b.close()


@needs_browser
def test_vote_tally_final_numbers_at_0_6s(page):
    page.evaluate("async (s) => { await Stage.load(s, { theme: 'mazda-media', format: '16:9' }); Stage.seek(0.6); }", BEAT1)
    assert page.evaluate(NUMS) == ["213", "208"]
    page.evaluate("Stage.seek(0.05)")
    assert page.evaluate(NUMS) == ["0", "0"]  # scrubbing to the very start is honest; 0.05 s later it rolls


@needs_browser
def test_numeric_count_at_is_a_word_not_seconds(page):
    # without say (the live stage never receives the narration) "213" must not become 213 s
    slide = {k: v for k, v in BEAT1.items() if k != "say"}
    page.evaluate("async (s) => { await Stage.load(s, { theme: 'mazda-media', format: '16:9' }); Stage.seek(0.6); }", slide)
    assert page.evaluate(NUMS) == ["213", "208"]
    assert page.evaluate("Stage._dur") < 30


@needs_browser
def test_stalled_clock_shows_finals(page):
    # a stage nothing drives (no play, no seek) on the live loop: it settles at the reveal's end, never 0 / 0
    page.evaluate("async (s) => { await Stage.load(s, { theme: 'mazda-media', format: '16:9', liveLoop: true }); }", BEAT1)
    page.wait_for_timeout(1700)
    assert page.evaluate(NUMS) == ["213", "208"]
    # playback whose frame loop never fires (rAF throttled: hidden window / off-screen recorder): the watchdog
    # keeps the picture on real elapsed time
    page.evaluate("async (s) => { await Stage.load(s, { theme: 'mazda-media', format: '16:9', liveLoop: true }); }", BEAT1)
    page.evaluate("() => { window.__raf = window.requestAnimationFrame; window.requestAnimationFrame = () => 0; Stage.play(0, { liveLoop: true }); }")
    page.wait_for_timeout(1300)
    try:
        assert page.evaluate(NUMS) == ["213", "208"]
    finally:
        page.evaluate("() => { Stage.stop(); window.requestAnimationFrame = window.__raf; }")


@needs_browser
def test_capture_mode_stays_pure_function_of_t(page):
    # headless render/stills: no watchdog, no idle settle (frames stay deterministic)
    page.evaluate("async (s) => { window.__KHORDEGIR_CAPTURE__ = true; await Stage.load(s, { theme: 'mazda-media', format: '16:9', liveLoop: true }); }", BEAT1)
    page.wait_for_timeout(1500)
    try:
        assert page.evaluate("Stage._t") == 0
    finally:
        page.evaluate("window.__KHORDEGIR_CAPTURE__ = false")
