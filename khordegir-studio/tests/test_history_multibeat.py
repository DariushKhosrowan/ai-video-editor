"""Multi-beat map sequences (Phase 2.4): ``map_transition`` between history_map slides on one map frame.

* cut parity — the last frame of beat k and the first frame of beat k+1 of examples/history-map-sequence are the same
  picture (the base map at the same camera; the data layers cleared / not yet in; the paper grain seeded from the
  project + map frame, not the slide — before that fix the cuts differed by up to 27 levels in ~750 grain pixels);
* the data-layer opacity in the DOM follows ``transitions.overlay_alpha`` (Python ↔ JS twin);
* cross-slide lint of carry cuts (transitions.sequence_issues / field_issues through ``khordegir lint``);
* the generated example is current (``build_sequence_example.py --check``).
"""
from __future__ import annotations

import io
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "khordegir" / "stage"
EX_NAME = "history-map-sequence"
EX = ROOT / "examples" / EX_NAME
FPS = 30

from khordegir.history import transitions as TRN  # noqa: E402


def _doc():
    return yaml.safe_load((EX / "video.yaml").read_text(encoding="utf-8"))


def _lint(tmp_path, mutate=None):
    from khordegir.lint import lint_video
    d = tmp_path / EX_NAME
    shutil.copytree(EX, d)
    if mutate:
        doc = _doc()
        mutate(doc)
        (d / "video.yaml").write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return lint_video(d)


def _carry_msgs(issues):
    return [(no, lvl, m) for no, lvl, m in issues if "map_transition" in m]


# ------------------------------------------------------------------------------------------------ pure functions
def test_spec_normalises_and_overlay_alpha_ramps():
    assert TRN.spec({}) is None
    assert TRN.spec({"map_transition": "not json"}) is None
    sp = TRN.spec({"map_transition": '{"in": "carry", "out": "clear"}'})
    assert sp == {"in": "carry", "out": "clear", "duration_s": TRN.DEFAULT_S}
    assert TRN.spec({"map_transition": {"in": "x", "duration_s": -1}}) == {"in": "reveal", "out": "hold",
                                                                          "duration_s": TRN.DEFAULT_S}
    assert TRN.overlay_alpha(None, 0.0, 10.0) == 1.0
    assert TRN.overlay_alpha(sp, 0.0, 10.0) == 0.0
    assert TRN.overlay_alpha(sp, 0.4, 10.0) == pytest.approx(0.5)
    assert TRN.overlay_alpha(sp, 5.0, 10.0) == 1.0
    assert TRN.overlay_alpha(sp, 10.0, 10.0) == 0.0
    # with fps the out-fade reaches 0 on the clip's LAST frame, not one frame after it
    assert TRN.overlay_alpha(sp, 10.0 - 1 / FPS, 10.0) > 0
    assert TRN.overlay_alpha(sp, 10.0 - 1 / FPS, 10.0, FPS) == 0.0
    hold = TRN.spec({"map_transition": {"in": "carry"}})
    assert TRN.overlay_alpha(hold, 9.99, 10.0, FPS) == 1.0


def test_canonical_map_key_ignores_key_order():
    a = {"projection": "natural_earth", "bounds": [1, 2, 3, 4], "basemap": "b"}
    b = {"basemap": "b", "bounds": [1, 2, 3, 4], "projection": "natural_earth"}
    assert TRN.canonical_map_key(a) == TRN.canonical_map_key(b)
    assert TRN.canonical_map_key(a) != TRN.canonical_map_key(dict(a, bounds=[1, 2, 3, 5]))


# ------------------------------------------------------------------------------------------------ lint
def test_example_lints_clean_of_transition_issues(tmp_path):
    issues = _lint(tmp_path)
    assert not [i for i in issues if i[1] == "ERROR"], issues
    assert not _carry_msgs(issues), _carry_msgs(issues)


def test_field_issues():
    s = {"map": {"projection": "natural_earth"}, "map_transition": {"in": "fly", "out": "fade", "duration_s": 9, "x": 1}}
    msgs = " | ".join(m for _, m in TRN.field_issues(s))
    for frag in ("unknown key 'x'", "map_transition.in", "map_transition.out", "duration_s"):
        assert frag in msgs
    assert any("map mode" in m for _, m in TRN.field_issues({"map_transition": {"in": "carry"}}))
    assert TRN.field_issues({"map": {}, "map_transition": {"in": "carry", "out": "clear", "duration_s": 0.8}}) == []


def test_lint_camera_jump_at_a_carry_cut(tmp_path):
    def mut(doc):
        doc["slides"][2]["camera"]["start"] = {"x": 0.6, "y": 0.52, "zoom": 1.5}
        doc["slides"][2]["camera_formats"]["9:16"]["start"] = {"x": 0.6, "y": 0.52, "zoom": 1.5}   # HSD 1.10
    msgs = _carry_msgs(_lint(tmp_path, mut))
    assert any(no == 3 and lvl == "WARN" and "camera jumps" in m for no, lvl, m in msgs), msgs
    # checked at every export format (history.formats: 16:9 and 9:16)
    assert any("1920×1080" in m for _, _, m in msgs) and any("1080×1920" in m for _, _, m in msgs), msgs


def test_lint_carry_needs_the_same_map_frame(tmp_path):
    def mut(doc):
        doc["slides"][1]["map"] = dict(doc["slides"][1]["map"], bounds=[19.0, 27.0, 56.0, 44.0])
    msgs = _carry_msgs(_lint(tmp_path, mut))
    assert any(no == 2 and lvl == "ERROR" and "same map" in m for no, lvl, m in msgs), msgs


def test_lint_carry_on_the_first_slide_and_after_a_non_map_slide(tmp_path):
    def mut(doc):
        doc["slides"][0]["map_transition"] = {"in": "carry", "out": "clear", "duration_s": 0.8}
    msgs = _carry_msgs(_lint(tmp_path, mut))
    assert any(no == 1 and lvl == "ERROR" and "previous slide" in m for no, lvl, m in msgs), msgs


def test_lint_previous_slide_must_clear_and_have_a_duration(tmp_path):
    def mut(doc):
        doc["slides"][2]["map_transition"] = {"in": "carry", "duration_s": 0.8}   # beat 3 no longer clears
    msgs = _carry_msgs(_lint(tmp_path, mut))
    assert any(no == 4 and lvl == "WARN" and "does not clear" in m for no, lvl, m in msgs), msgs


def test_lint_base_layers_differ(tmp_path):
    def mut(doc):
        doc["slides"][1]["layers"] = [{"id": "rivers", "visible": False}]
    msgs = _carry_msgs(_lint(tmp_path, mut))
    assert any(no == 2 and "base layers" in m for no, _, m in msgs), msgs


def test_lint_clear_fade_overlaps_the_last_animation(tmp_path):
    def mut(doc):
        doc["slides"][0]["map_transition"] = {"out": "clear", "duration_s": 2.4}
        doc["slides"][1]["map_transition"]["duration_s"] = 0.8
    sp_end = TRN.spec(_doc()["slides"][0])
    assert sp_end["out"] == "clear"
    from khordegir.history.timing import timeline_end
    end, _ = timeline_end(_doc()["slides"][0])
    msgs = _carry_msgs(_lint(tmp_path, mut))
    if end > 12 - 2.4:
        assert any(no == 1 and "before the last animation" in m for no, _, m in msgs), msgs
    else:
        assert not [x for x in msgs if x[0] == 1], msgs


# ------------------------------------------------------------------------------------------------ example builder
def test_build_sequence_example_is_current():
    tool = ROOT / "docs" / "historical-visual-system" / "tools" / "build_sequence_example.py"
    r = subprocess.run([sys.executable, str(tool), "--check"], cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr


def test_example_is_one_map_frame_with_consistent_cameras():
    sl = _doc()["slides"]
    assert len(sl) >= 4 and all(s["template"] == "history_map" for s in sl)
    assert all(s["map"] == sl[0]["map"] for s in sl)
    assert TRN.spec(sl[0])["in"] == "reveal" and all(TRN.spec(s)["in"] == "carry" for s in sl[1:])
    assert all(TRN.spec(s)["out"] == "clear" for s in sl[:-1])
    assert set(_doc()["history"]["formats"]) == {"16:9", "9:16"}


# ------------------------------------------------------------------------------------------------ real stage
def _browser(p):
    from khordegir.browser import launch_chromium
    return launch_chromium(p)


def _load(b, slide, theme, fmt):
    w, h = (1080, 1920) if fmt == "9:16" else (1920, 1080)
    page = b.new_page(viewport={"width": w, "height": h})
    page.add_init_script("window.__KHORDEGIR_CAPTURE__ = true")
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.route(re.compile(r"^https?://"), lambda r: r.abort())
    page.goto((STAGE / "stage.html").as_uri() + f"?format={fmt}", wait_until="load")
    info = page.evaluate("async ([s, th, f]) => await Stage.load(s, {theme: th, format: f, fps: 30})", [slide, theme, fmt])
    return page, info, errors


def _seek_png(page, t):
    page.evaluate("async t => { Stage.seek(t); if (Stage.mediaReady) await Stage.mediaReady(); }", t)
    return page.screenshot(type="png")


def _arr(png):
    import numpy as np
    from PIL import Image
    return np.asarray(Image.open(io.BytesIO(png)).convert("RGB")).astype(int)


@pytest.mark.parametrize("fmt", ["16:9", "9:16"])
def test_carry_cuts_are_pixel_identical(fmt):
    """The cut frames of every carry cut of the example match exactly at 16:9 and at 9:16 (Phase 2.4 close-out: the
    9:16 beats have their own cameras, min_zoom: contain, the paper mat — still max 0)."""
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    proj = load_project(EX, auto_lipsync=False, fps=FPS)
    sl = [_prepare_stage_slide(s, fmt, fps=FPS) for s in proj["slides"]]
    try:
        with pw.sync_playwright() as p:
            b = _browser(p)
            ends, starts = {}, {}
            for k, s in enumerate(sl):
                page, info, errors = _load(b, s, proj["theme"], fmt)
                n = int(info.get("frames") or round(info["duration"] * FPS))
                if k > 0:
                    starts[k] = _seek_png(page, 0.0)
                    assert page.evaluate("+document.querySelector('[data-map-overlay]').style.opacity") == 0
                if k < len(sl) - 1:
                    ends[k] = _seek_png(page, (n - 1) / FPS)
                    assert page.evaluate("+document.querySelector('[data-map-overlay]').style.opacity") == 0
                assert not errors, errors
                page.close()
            b.close()
    except Exception as exc:
        if "Executable doesn't exist" in str(exc) or "playwright install" in str(exc):
            pytest.skip("Playwright Chromium not installed")
        raise
    for k in range(len(sl) - 1):
        d = abs(_arr(ends[k]) - _arr(starts[k + 1])).max()
        assert d == 0, f"cut {k + 1} -> {k + 2}: max difference {d} levels"


def test_overlay_opacity_follows_python_twin_and_grain_is_shared():
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    proj = load_project(EX, auto_lipsync=False, fps=FPS)
    grains = []
    try:
        with pw.sync_playwright() as p:
            b = _browser(p)
            for k in (0, 1):
                raw = proj["slides"][k]
                page, info, errors = _load(b, _prepare_stage_slide(raw, "16:9", fps=FPS), proj["theme"], "16:9")
                sp, dur = TRN.spec(raw), float(raw["duration"])
                for t in (0.0, 0.2, 0.4, 0.79, 3.0, dur - 0.8, dur - 0.4, dur - 1 / FPS):
                    page.evaluate("async t => { Stage.seek(t); if (Stage.mediaReady) await Stage.mediaReady(); }", t)
                    js = page.evaluate("+document.querySelector('[data-map-overlay]').style.opacity")
                    assert js == pytest.approx(round(TRN.overlay_alpha(sp, t, dur, FPS), 4), abs=1e-4), (k, t)
                # carry: no clip fade over the base map at t = 0 (the clip-fade veil is absent or transparent)
                if sp["in"] == "carry":
                    assert page.evaluate("Stage._noClipFade") is True
                grains.append(page.evaluate("""() => Array.from(document.querySelectorAll('[data-layer="land"] circle'))
                    .map((e) => [e.getAttribute('cx'), e.getAttribute('cy'), e.getAttribute('r')])"""))
                assert not errors, errors
                page.close()
            b.close()
    except Exception as exc:
        if "Executable doesn't exist" in str(exc) or "playwright install" in str(exc):
            pytest.skip("Playwright Chromium not installed")
        raise
    assert grains[0] and grains[0] == grains[1], "beats on one map frame must draw the same paper grain"
