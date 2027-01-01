"""Documentary scene transitions (Phase 5.3, HSD 1.14 ``doc_transition``, history/doc_transitions.py, H.doc).

* pure functions: spec normalisation, content opacity / push scale / iris radius / ring curves;
* field lint and cross-slide continuity lint through ``khordegir lint`` (carry / push need a previous history slide that
  clears to the paper, same theme; a match needs a previous map slide that ends on the place, at every export size;
  a map_transition carry after a slide that cleared to the paper; a cleared slide followed by a hard cut);
* ``annotate_project`` writes the match point the stage opens the iris at;
* real stage: the carry and push cuts of examples/history-doc-transitions are pixel-identical at 16:9 and 9:16, the
  DOM follows the Python twins, every slide draws the same project-seeded paper grain, the match iris opens at the
  place's screen position.
"""
from __future__ import annotations

import copy
import io
import re
import shutil
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "khordegir" / "stage"
EX_NAME = "history-doc-transitions"
EX = ROOT / "examples" / EX_NAME
FPS = 30

from khordegir.history import doc_transitions as DT  # noqa: E402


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


def _msgs(issues, word="doc_transition"):
    return [(no, lvl, m) for no, lvl, m in issues if word in m]


# ------------------------------------------------------------------------------------------------ pure functions
def test_spec_normalises():
    assert DT.spec({}) is None
    assert DT.spec({"doc_transition": "nope"}) is None
    assert DT.spec({"doc_transition": '{"in": "carry", "out": "clear"}'}) == {
        "in": "carry", "out": "clear", "duration_s": DT.DEFAULT_S, "place": None, "focus": [0.5, 0.5]}
    sp = DT.spec({"doc_transition": {"in": "x", "out": "y", "duration_s": -2, "focus": [2, 0]}})
    assert sp["in"] == "cut" and sp["out"] == "cut" and sp["duration_s"] == DT.DEFAULT_S and sp["focus"] == [0.5, 0.5]
    assert DT.spec({"doc_transition": {"in": "match", "place": "p"}})["place"] == "p"


def test_curves():
    carry = DT.spec({"doc_transition": {"in": "carry", "out": "clear", "duration_s": 1.0}})
    assert DT.content_alpha(None, 0.0, 5.0) == 1.0
    assert DT.content_alpha(carry, 0.0, 5.0, FPS) == 0.0
    assert DT.content_alpha(carry, 0.5, 5.0, FPS) == pytest.approx(0.5)
    assert DT.content_alpha(carry, 2.0, 5.0, FPS) == 1.0
    assert DT.content_alpha(carry, 5.0 - 1.0 / FPS, 5.0, FPS) == 0.0   # bare paper on the clip's last frame
    push = DT.spec({"doc_transition": {"in": "push", "out": "push", "duration_s": 1.0}})
    assert DT.push_scale(push, 0.0, 5.0, FPS) == pytest.approx(1 - DT.PUSH)
    assert DT.push_scale(push, 2.0, 5.0, FPS) == 1.0
    assert DT.push_scale(push, 5.0 - 1.0 / FPS, 5.0, FPS) == pytest.approx(1 + DT.PUSH)
    cut = DT.spec({"doc_transition": {"in": "cut"}})
    assert DT.content_alpha(cut, 0.0, 5.0, FPS) == 1.0 and DT.push_scale(cut, 0.0, 5.0, FPS) == 1.0
    match = DT.spec({"doc_transition": {"in": "match", "place": "p", "duration_s": 1.0}})
    assert DT.content_alpha(match, 0.0, 5.0, FPS) == 1.0
    assert DT.iris_radius(match, 0.0, 1920, 1080, (960, 540)) == 0.0
    far = (960 ** 2 + 540 ** 2) ** 0.5
    assert DT.iris_radius(match, 0.5, 1920, 1080, (960, 540)) == pytest.approx(0.5 * far)
    assert DT.iris_radius(match, 1.0, 1920, 1080, (960, 540)) is None   # open: no clip
    assert DT.iris_radius(match, 0.5, 1920, 1080, (0, 0)) == pytest.approx(0.5 * (1920 ** 2 + 1080 ** 2) ** 0.5)
    assert DT.ring_alpha(match, 0.0) == 1.0 and DT.ring_alpha(match, 1.0) == 0.0 and DT.ring_alpha(carry, 0.0) == 0.0


def test_field_issues():
    f = lambda dt, tpl="history_evidence", **kw: DT.field_issues(dict({"doc_transition": dt}, **kw), tpl)  # noqa: E731
    assert f({"in": "carry", "out": "clear"}) == []
    assert any("unknown key 'speed'" in m for _, m in f({"speed": 1}))
    assert any("doc_transition.in must be" in m for _, m in f({"in": "dissolve"}))
    assert any("doc_transition.out must be" in m for _, m in f({"out": "fade"}))
    assert any("duration_s must be" in m for _, m in f({"duration_s": 9}))
    assert any("drawn by" in m for _, m in f({"in": "carry"}, "image_full"))
    assert any("not both" in m for _, m in f({"in": "carry"}, "history_map", map_transition={"in": "carry"}))
    assert any(lvl == "ERROR" and "needs place" in m for lvl, m in f({"in": "match"}))
    assert any(lvl == "WARN" and "place is used by in: match" in m for lvl, m in f({"in": "carry", "place": "x"}))
    assert any("focus must be" in m for _, m in f({"in": "push", "focus": [1.5, 0]}))
    assert any(lvl == "WARN" and "focus is used by push" in m for lvl, m in f({"in": "carry", "focus": [0.2, 0.2]}))
    assert any(lvl == "ERROR" for lvl, _ in f("not a mapping"))


# ------------------------------------------------------------------------------------------------ project lint
def test_example_lints_clean_of_transition_issues(tmp_path):
    iss = _lint(tmp_path)
    assert [x for x in iss if x[1] == "ERROR"] == []
    assert _msgs(iss) == [] and _msgs(iss, "map_transition") == []


def test_lint_carry_on_first_slide_and_after_a_non_history_slide(tmp_path):
    def first(doc):
        doc["slides"] = doc["slides"][2:]
    assert any(lvl == "ERROR" and "first slide" in m for _, lvl, m in _msgs(_lint(tmp_path / "a", first)))

    def other(doc):
        doc["slides"].insert(3, {"template": "quote", "say": "A pause.", "quote": "A pause.", "duration": 3})
    iss = _msgs(_lint(tmp_path / "b", other))
    assert any(no == 5 and lvl == "ERROR" and "the shared document paper" in m for no, lvl, m in iss), iss


def test_lint_previous_slide_must_clear(tmp_path):
    def noclear(doc):
        doc["slides"][2]["doc_transition"] = {"in": "push", "out": "cut"}
    iss = _msgs(_lint(tmp_path, noclear))
    assert any(no == 4 and lvl == "WARN" and "does not clear to the paper" in m for no, lvl, m in iss), iss


def test_lint_cleared_slide_followed_by_a_hard_cut(tmp_path):
    def hard(doc):
        del doc["slides"][3]["doc_transition"]
    iss = _msgs(_lint(tmp_path, hard))
    assert any(no == 4 and lvl == "WARN" and "hard cut from bare paper" in m for no, lvl, m in iss), iss


def test_lint_theme_change_at_a_carry_cut(tmp_path):
    def theme(doc):
        doc["slides"][3]["theme"] = "khordegir-dark"
    iss = _msgs(_lint(tmp_path, theme))
    assert any(no == 4 and lvl == "ERROR" and "paper colour changes" in m for no, lvl, m in iss), iss


def test_lint_clear_needs_duration_and_fades_after_the_last_animation(tmp_path):
    def late(doc):
        doc["slides"][1]["events"][-1]["at_s"] = 6.5
    iss = _msgs(_lint(tmp_path / "a", late))
    assert any(no == 2 and lvl == "WARN" and "before the last animation" in m for no, lvl, m in iss), iss


def test_lint_match_needs_a_map_that_ends_on_the_place(tmp_path):
    def notmap(doc):
        doc["slides"][2]["doc_transition"] = {"in": "match", "place": "battle.carrhae", "out": "clear"}
    iss = _msgs(_lint(tmp_path / "a", notmap))
    assert any(no == 3 and lvl == "ERROR" and "history_map in map mode" in m for no, lvl, m in iss), iss

    def missing(doc):
        doc["slides"][1]["doc_transition"]["place"] = "site.nowhere"
    iss = _msgs(_lint(tmp_path / "b", missing))
    assert any(no == 2 and lvl == "ERROR" and "is not a place" in m for no, lvl, m in iss), iss

    def offcentre(doc):  # the map ends somewhere else: Carrhae off the centre (16:9), off the frame (9:16)
        doc["slides"][0]["camera"]["keyframes"][0]["to"] = {"x": 0.22, "y": 0.5, "zoom": 1.2}
    iss = _msgs(_lint(tmp_path / "c", offcentre))
    assert any(no == 2 and "does not end on 'battle.carrhae'" in m or "is off screen" in m for no, _, m in iss), iss

    def cleared(doc):
        doc["slides"][0]["doc_transition"] = {"out": "clear"}
    iss = _msgs(_lint(tmp_path / "d", cleared))
    assert any(no == 2 and lvl == "WARN" and "the place is gone" in m for no, lvl, m in iss), iss


def test_lint_map_transition_carry_after_a_paper_clear(tmp_path):
    def mt(doc):
        s = doc["slides"][3]
        del s["doc_transition"]
        s["map_transition"] = {"in": "carry"}
        doc["slides"][2]["template"] = "history_map"   # keep the map_transition rule's own checks quiet-ish
    iss = _lint(tmp_path, mt)
    assert any(no == 4 and lvl == "ERROR" and "base map is gone" in m for no, lvl, m in iss), iss


def test_contract_version_gate(tmp_path):
    def old(doc):
        doc["history"]["contract"] = "hsd/1.13.0"
    iss = _lint(tmp_path, old)
    assert any(lvl == "ERROR" and "doc_transition" in m for _, lvl, m in iss), iss


# ------------------------------------------------------------------------------------------------ match point
def test_annotate_project_writes_the_match_point():
    from khordegir.project import load_project
    proj = load_project(EX, auto_lipsync=False, fps=FPS)
    m = proj["slides"][1]["_doc_match"]
    assert set(m) == {"1920x1080", "1080x1920", "1080x1080"}
    pt = DT.place_point(proj["slides"][0], "battle.carrhae", 1920, 1080, 6.0 - 1 / FPS)
    assert m["1920x1080"] == [round(pt[0], 3), round(pt[1], 3)]
    # an off-centre end: the point follows the camera
    s0 = copy.deepcopy(proj["slides"][0])
    s0["camera"]["keyframes"][0]["to"] = {"x": 0.45, "y": 0.5, "zoom": 1.2}
    slides = [s0, copy.deepcopy(proj["slides"][1])]
    slides[1].pop("_doc_match", None)
    DT.annotate_project(slides, FPS)
    assert slides[1]["_doc_match"]["1920x1080"][0] > 1000   # Carrhae right of the centre now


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


def _run(fn):
    pw = pytest.importorskip("playwright.sync_api")
    try:
        with pw.sync_playwright() as p:
            b = _browser(p)
            try:
                return fn(b)
            finally:
                b.close()
    except Exception as exc:
        if "Executable doesn't exist" in str(exc) or "playwright install" in str(exc):
            pytest.skip("Playwright Chromium not installed")
        raise


def _slides(fmt):
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    proj = load_project(EX, auto_lipsync=False, fps=FPS)
    return proj, [_prepare_stage_slide(s, fmt, fps=FPS) for s in proj["slides"]]


@pytest.mark.parametrize("fmt", ["16:9", "9:16"])
def test_paper_cuts_are_pixel_identical(fmt):
    """push → push (2 → 3) and clear → carry (3 → 4): the last frame of one clip = the first frame of the next."""
    proj, sl = _slides(fmt)

    def go(b):
        ends, starts = {}, {}
        for k in (1, 2, 3):
            page, info, errors = _load(b, sl[k], proj["theme"], fmt)
            n = int(info.get("frames") or round(info["duration"] * FPS))
            if k > 1:
                starts[k] = _seek_png(page, 0.0)
                assert page.evaluate("+document.querySelector('[data-doc-content]').style.opacity") == 0
            if k < 3:
                ends[k] = _seek_png(page, (n - 1) / FPS)
                assert page.evaluate("+document.querySelector('[data-doc-content]').style.opacity") == 0
            assert page.evaluate("Stage._noClipFade") is True
            assert not errors, errors
            page.close()
        return ends, starts
    ends, starts = _run(go)
    for k in (1, 2):
        d = abs(_arr(ends[k]) - _arr(starts[k + 1])).max()
        assert d == 0, f"cut {k + 1} -> {k + 2}: max difference {d} levels"


def test_dom_follows_python_twin_and_grain_is_shared():
    proj, sl = _slides("16:9")

    def go(b):
        grains = []
        for k in (1, 2, 3):
            raw = proj["slides"][k]
            page, info, errors = _load(b, sl[k], proj["theme"], "16:9")
            sp, dur = DT.spec(raw), float(raw["duration"])
            at = raw.get("_doc_match", {}).get("1920x1080", [960, 540])
            for t in (0.0, 0.2, 0.4, 0.79, 3.0, dur - 0.8, dur - 0.4, dur - 1 / FPS):
                page.evaluate("async t => { Stage.seek(t); if (Stage.mediaReady) await Stage.mediaReady(); }", t)
                st = page.evaluate("Stage._historyDoc")
                assert st["alpha"] == pytest.approx(DT.content_alpha(sp, t, dur, FPS), abs=1e-9), (k, t)
                assert st["scale"] == pytest.approx(DT.push_scale(sp, t, dur, FPS), abs=1e-9), (k, t)
                ir = DT.iris_radius(sp, t, 1920, 1080, at)
                assert (st["iris"] is None) == (ir is None) and (ir is None or st["iris"] == pytest.approx(ir, abs=1e-6))
                if sp["in"] == "match":
                    assert st["at"] == pytest.approx(at)
            grains.append(page.evaluate("""() => Array.from(document.querySelectorAll('[data-doc-paper] circle'))
                .map((e) => [e.getAttribute('cx'), e.getAttribute('cy'), e.getAttribute('r')])"""))
            assert not errors, errors
            page.close()
        return grains
    grains = _run(go)
    assert len(grains[0]) == DT.GRAIN_N and grains[0] == grains[1] == grains[2]


def test_match_cut_opens_on_paper_with_the_ring_at_the_place():
    proj, sl = _slides("16:9")

    def go(b):
        page, info, errors = _load(b, sl[1], proj["theme"], "16:9")
        png = _arr(_seek_png(page, 0.0))
        ring = page.evaluate("""() => { const r = document.querySelector('[data-doc-ring]').getBoundingClientRect();
            return [r.left + r.width / 2, r.top + r.height / 2, +document.querySelector('[data-doc-ring]').style.opacity]; }""")
        clip = page.evaluate("document.querySelector('[data-doc-content]').style.clipPath")
        assert not errors, errors
        page.close()
        return png, ring, clip
    png, ring, clip = _run(go)
    at = proj["slides"][1]["_doc_match"]["1920x1080"]
    assert ring[0] == pytest.approx(at[0], abs=0.5) and ring[1] == pytest.approx(at[1], abs=0.5) and ring[2] == 1
    assert clip.startswith("circle(0")
    # away from the ring the first frame is bare paper: the atlas paper colour with grain specks only
    import numpy as np
    corner = png[:200, :200].reshape(-1, 3)
    assert (np.abs(corner - np.median(corner, axis=0)).max(axis=1) <= 40).mean() > 0.97
