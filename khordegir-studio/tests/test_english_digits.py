"""English videos show English digits (0-9, %, ',' '.'); Persian videos keep Persian digits (۰-۹, ٪, ٬ ٫).

Regression: an English video's first slide (hook_title) drew its big background stat watermark through
Stage.fa(), which always converted to Persian digits; English projects on the default (RTL) theme were also
treated as Persian everywhere. The decision is now per video (langdigits.py -> slide `_digits`) and the stage
latinises anything a template writes when the video is English.
"""
import json
import os
import re
import shutil
from pathlib import Path

import pytest

from khordegir.langdigits import project_uses_latin_digits, text_is_english, theme_is_latin, to_latin_digits
from khordegir.project import load_project

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "khordegir"
VIDEOS = ROOT / "videos"
BAD = re.compile(r"[۰-۹٠-٩٪٫٬]")
FA_DIGIT = re.compile(r"[۰-۹]")


# ------------------------------------------------------------------ the per-video decision (python side)
def test_to_latin_digits():
    assert to_latin_digits("۱۰:۰۰ · ۹۲٪ · ۱٬۲۳۴٫۵ · ٣") == "10:00 · 92% · 1,234.5 · 3"


def test_decision_is_per_video():
    assert theme_is_latin("english-convey") and not theme_is_latin("khordegir-dark")
    assert project_uses_latin_digits({"theme": "english-convey"}, [])
    assert project_uses_latin_digits({"theme": "khordegir-dark", "lang": "en"}, [])
    assert not project_uses_latin_digits({"theme": "english-convey", "lang": "fa"}, [])
    assert not project_uses_latin_digits({"theme": "english-convey", "digits": "persian"}, [])
    # an English video on the default (Persian/RTL) theme: its own words decide
    eng = [{"say": "How long should a YouTube video be? Ten minutes, maybe eight."}, {"title": "The 10:00 rule"}]
    assert text_is_english(eng) is True
    assert project_uses_latin_digits({"theme": "khordegir-dark"}, eng)
    fa = [{"say": "ویدیوی یوتیوب چقدر باید طول بکشد؟ ده دقیقه یا YouTube Shorts"}]
    assert not project_uses_latin_digits({"theme": "khordegir-dark"}, fa)


def _write_project(tmp: Path, theme: str, slides: list, extra: str = "") -> Path:
    lines = [f"title: Test", f"theme: {theme}", extra, "slides:"]
    for s in slides:
        first = True
        for k, v in s.items():
            lines.append(("- " if first else "  ") + f"{k}: {json.dumps(v, ensure_ascii=False)}")
            first = False
    (tmp / "video.yaml").write_text("\n".join(l for l in lines if l is not None) + "\n", encoding="utf-8")
    return tmp


EN_SLIDES = [
    {"template": "hook_title", "kicker": "THE 10-MINUTE MYTH", "title": "How long should a YouTube video be?", "stat": "10:00",
     "say": "How long should a YouTube video really be? Everyone says ten minutes."},
    {"template": "stat_counter", "value": "73", "suffix": "%", "label": "of viewers leave before 1,250 seconds",
     "say": "Seventy three percent of viewers leave early."},
    {"template": "chapter_card", "number": "2", "title": "The retention curve", "say": "Chapter two: the retention curve."},
]


def test_load_project_stamps_digits_on_every_slide(tmp_path):
    proj = load_project(_write_project(tmp_path, "khordegir-dark", EN_SLIDES), auto_lipsync=False)
    assert proj["digits"] == "latin" and proj["lang"] == "en"
    assert all(s["_digits"] == "latin" for s in proj["slides"])
    pfa = tmp_path / "fa"; pfa.mkdir()
    proj_fa = load_project(_write_project(pfa, "khordegir-dark", [{"template": "hook_title", "title": "ویدیو چقدر باید طول بکشد؟", "stat": "۱۰", "say": "ده دقیقه"}]), auto_lipsync=False)
    assert proj_fa["digits"] == "persian" and proj_fa["slides"][0]["_digits"] == "persian"


@pytest.mark.skipif(not (VIDEOS / "english-convey-video1" / "video.yaml").is_file(), reason="sample video not present")
def test_english_convey_sample_is_latin():
    proj = load_project(VIDEOS / "english-convey-video1", auto_lipsync=False)
    assert proj["digits"] == "latin" and {s["_digits"] for s in proj["slides"]} == {"latin"}


def test_prompter_and_raea_export_follow_the_video(tmp_path):
    from khordegir.outputs import _project_is_ltr
    from khordegir import raea_export as rx
    proj = load_project(_write_project(tmp_path, "khordegir-dark", EN_SLIDES), auto_lipsync=False)
    assert _project_is_ltr(proj) is True
    src = (PKG / "raea_export.py").read_text(encoding="utf-8")
    assert 'proj.get("dir") == "ltr"' not in src  # proj["dir"] is the folder path, never a text direction
    assert "const LATIN = DATA.latin" in rx.EDIT_TSX


# ------------------------------------------------------------------ the stage (headless Chromium)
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


CHROMIUM = _chromium_ok()
needs_browser = pytest.mark.skipif(not CHROMIUM, reason="headless Chromium not available")


@pytest.fixture(scope="module")
def stage_page():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        br = p.chromium.launch(headless=True)
        page = br.new_page(viewport={"width": 1920, "height": 1080})
        page.goto((PKG / "stage" / "stage.html").as_uri() + "?format=16:9", wait_until="load")
        yield page
        br.close()


def _render(page, slide, theme, times=(0.0, 0.4, 1.0, 2.0, 3.5, 6.0)):
    """Load a slide, scrub it (count-ups tween mid-way), return every frame's stage HTML (text, SVG, attributes)."""
    page.evaluate("async ([s, th]) => await Stage.load(s, { theme: th, format: '16:9', fps: 30 })", [slide, theme])
    out = []
    for t in times:
        page.evaluate("t => Stage.seek(t)", t)
        out.append(page.evaluate("() => document.getElementById('stage').outerHTML"))
    return out


# Number-heavy templates, several with Persian demo defaults / hard-coded ٪ that used to leak into English videos.
NUMERIC = [
    {"template": "hook_title", "kicker": "THE 10-MINUTE MYTH", "title": "How long should a YouTube video be?", "stat": "10:00"},
    {"template": "hook_title", "title": "Why 92% quit", "stat": "92%"},
    {"template": "stat_counter", "value": "1,250", "suffix": "%", "label": "seconds watched"},
    {"template": "chapter_card", "number": "2", "title": "The retention curve"},
    {"template": "three_cards", "title": "Three moves"},
    {"template": "by_the_numbers", "title": "By the numbers"},
    {"template": "quiz_poll", "title": "Which length wins?"},
    {"template": "funnel_diagram", "title": "Funnel"},
    {"template": "timeline_milestone", "title": "Milestones"},
    {"template": "percentage_ring", "title": "Watch time", "value": "64"},
    {"template": "waffle_chart", "title": "Share", "value": "37"},
    {"template": "ranking_podium", "title": "Top lengths"},
    {"template": "list_countdown", "title": "Countdown"},
    {"template": "breaking_news", "title": "Breaking", "timestamp": "۱۲:۳۰"},
]


@needs_browser
@pytest.mark.parametrize("slide", NUMERIC, ids=[f"{s['template']}-{i}" for i, s in enumerate(NUMERIC)])
def test_english_theme_never_draws_persian_digits(stage_page, slide):
    for html in _render(stage_page, dict(slide), "english-convey"):
        bad = sorted(set(BAD.findall(html)))
        assert not bad, f"{slide['template']}: Persian/Arabic digits in an English video: {bad}"


@needs_browser
def test_english_video_on_default_rtl_theme_is_latin(stage_page):
    """The YouTube-length case: English video, Persian default theme -> the project's `_digits` decision rules."""
    slide = dict(NUMERIC[0], _digits="latin", say="How long should a YouTube video be?")
    for html in _render(stage_page, slide, "khordegir-dark"):
        assert not BAD.search(html)
    assert "10:00" in html


@needs_browser
def test_persian_video_keeps_persian_digits(stage_page):
    slide = {"template": "hook_title", "title": "چرا ۹۰٪ ویدیوها قبل از ثانیه پنجم", "stat": "90%", "_digits": "persian"}
    html = _render(stage_page, slide, "khordegir-dark")[-1]
    assert "۹۰" in html and not re.search(r">\s*90%\s*<", html)
    # and the default (no stamp) Persian theme behaves exactly as before
    html2 = _render(stage_page, {"template": "chapter_card", "number": "3", "title": "فصل سوم"}, "khordegir-dark")[-1]
    assert FA_DIGIT.search(html2)


@needs_browser
def test_switching_projects_does_not_carry_digits_over(stage_page):
    _render(stage_page, {"template": "hook_title", "title": "چرا", "stat": "۹۰٪", "_digits": "persian"}, "khordegir-dark")
    for html in _render(stage_page, dict(NUMERIC[0]), "english-convey"):
        assert not BAD.search(html)
    html = _render(stage_page, {"template": "hook_title", "title": "چرا", "stat": "90", "_digits": "persian"}, "khordegir-dark")[-1]
    assert "۹۰" in html


@needs_browser
@pytest.mark.skipif(not (VIDEOS / "english-convey-video1" / "video.yaml").is_file(), reason="sample video not present")
def test_english_sample_video_renders_latin(stage_page):
    """Real English sample through load_project + render's slide prep: first slide and every number beat."""
    from khordegir.render import _prepare_stage_slide
    proj = load_project(VIDEOS / "english-convey-video1", auto_lipsync=False)
    slides = proj["slides"]
    pick = [slides[0]] + [s for s in slides if s.get("template") in ("hook_title", "chapter_map", "asch_lines", "stat_counter", "chapter_card")][:8]
    for s in pick:
        payload = _prepare_stage_slide(s, "16:9", fps=30)
        for html in _render(stage_page, payload, proj["theme"], times=(0.0, 1.0, 3.0)):
            bad = sorted(set(BAD.findall(html)))
            assert not bad, f"{s.get('template')}: {bad}"
