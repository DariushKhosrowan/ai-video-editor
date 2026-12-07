"""Cinematic edit (edit_style: cinematic): continuous camera, cross-transitions through the outgoing frame,
word-timed kinetic type, no slide chrome — on the renderer, the reel and the live OBS stage."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from khordegir.lint import lint_video  # noqa: E402
from khordegir.project import PKG_DIR, load_project  # noqa: E402
from khordegir.reel import plan_reel, reel_duration  # noqa: E402

PHOTO = "cafe-friends.jpg"
SLIDES = [
    {"template": "viral_podcast", "photo": PHOTO, "text": "Four friends. *One* table.", "act": 1, "chapter_title": "A",
     "say": "Picture four friends at a café table.", "shot": {"from": {"x": 47, "y": 80, "z": 2.0}, "to": {"x": 50, "y": 50, "z": 1.0}}},
    {"template": "viral_podcast", "photo": PHOTO, "text": "Phone up. *Recording.*", "act": 1, "chapter_title": "A", "continues": True,
     "say": "Someone lifts a phone to film the table.", "shot": {"from": {"x": 27, "y": 50, "z": 1.5}, "to": {"x": 28, "y": 47, "z": 1.8}, "badge": {"x": 27, "y": 42}}},
    {"template": "kinetic_text", "text": "Three forces behind the *pause*", "act": 1, "chapter_title": "A", "bg_image": PHOTO,
     "say": "Three forces explain that pause."},
    {"template": "chapter_card", "prefix": "FORCE", "number": "1", "title": "Fear *Inside* Your Head", "act": 2, "chapter_title": "B",
     "say": "Let's start with the person saying no."},
    {"template": "number_morph", "phase": "guess", "from_value": "7.2", "to_value": "2.3", "act": 2, "chapter_title": "B",
     "say": "They guessed they would ask 7.2 people."},
    {"template": "number_morph", "phase": "reality", "from_value": "7.2", "to_value": "2.3", "act": 2, "chapter_title": "B", "continues": True,
     "say": "In reality, they needed 2.3 people."},
]


def _project(tmp_path: Path, slides=None, **top) -> Path:
    vdir = tmp_path / "cine"
    vdir.mkdir(parents=True, exist_ok=True)
    doc = {"title": "Cine", "theme": "english-convey", "presenter": "hidden", "edit_style": "cinematic", "chapter_bar": False,
           "slides": slides or SLIDES}
    doc.update(top)
    (vdir / "video.yaml").write_text(json.dumps(doc), encoding="utf-8")
    return vdir


def test_edit_style_is_inherited_by_every_beat(tmp_path):
    proj = load_project(_project(tmp_path), auto_lipsync=False)
    assert all(s.get("edit_style") == "cinematic" for s in proj["slides"])


def test_reel_timing_follows_the_narration():
    assert reel_duration({"say": "one two three four five six seven eight nine ten"}) == pytest.approx(4.45)
    assert reel_duration({"say": "short (pause)"}) == pytest.approx(3.0)  # floor
    assert reel_duration({"say": " ".join(["w"] * 10) + " (pause)"}) == pytest.approx(5.85)
    assert reel_duration({"say": "x", "reel_duration": 7}) == 7
    plan = plan_reel({"slides": [{"say": "a b c d e f g h"}, {"say": "a b c d e f g h i j"}]}, 1, 2)
    assert plan[1]["start"] == pytest.approx(plan[0]["duration"])


def test_lint_cine_directives_and_repetition(tmp_path):
    issues = lint_video(_project(tmp_path))
    assert not [i for i in issues if i[1] == "ERROR"], issues
    assert not [i for i in issues if "unknown field" in i[2]], issues
    bad = [dict(SLIDES[0], cine_transition="wobble", shot={"from": {"x": 1, "y": 1, "z": 9}, "to": {}})]
    errs = [i[2] for i in lint_video(_project(tmp_path, bad)) if i[1] == "ERROR"]
    assert any("cine_transition" in e for e in errs) and any("shot" in e for e in errs)
    same = [{"template": "quote", "text": f"T{i}", "say": "x"} for i in range(4)]
    warns = [i for i in lint_video(_project(tmp_path, same)) if i[1] == "WARN" and "in a row" in i[2]]
    assert warns and warns[0][0] == 3
    cont = [dict(s, continues=True) if i else s for i, s in enumerate(same)]
    assert not [i for i in lint_video(_project(tmp_path, cont)) if "in a row" in i[2]]


def test_obs_stage_cross_transitions_instead_of_hard_swap():
    js = (PKG_DIR / "obs_stage" / "obs-stage.js").read_text(encoding="utf-8")
    assert "Stage.cine.isOn(slide)" in js and 'if (!cineEdit) stageSlot.classList.add("is-switching")' in js
    for html in ("stage/stage.html", "obs_stage/index.html", "editor/index.html"):
        txt = (PKG_DIR / html).read_text(encoding="utf-8")
        assert "cine.js" in txt
    core = (PKG_DIR / "stage" / "core.js").read_text(encoding="utf-8")
    assert "S.cine.capture(stage, slide)" in core and "S.cine.apply(" in core


def _stage(pw):
    from khordegir.reel import _payload  # noqa
    br = pw.chromium.launch(headless=True)
    page = br.new_page(viewport={"width": 1920, "height": 1080})
    page.goto((PKG_DIR / "stage" / "stage.html").as_uri() + "?format=16:9", wait_until="load")
    page.evaluate("() => Stage.cine.reset()")
    return br, page


def test_stage_cross_transitions_kinetic_words_and_no_chrome(tmp_path):
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.reel import _payload
    proj = load_project(_project(tmp_path), auto_lipsync=False)
    errors = []
    with pw.sync_playwright() as p:
        try:
            br, page = _stage(p)
        except Exception as exc:  # pragma: no cover - chromium missing
            pytest.skip(f"chromium unavailable: {exc}")
        page.on("pageerror", lambda e: errors.append(str(e)))
        infos = []
        for s in proj["slides"]:
            info = page.evaluate("async ([s, th]) => await Stage.load(s, { theme: th, format: '16:9', fps: 30 })", [_payload(s, 6), proj["theme"]])
            infos.append(info)
            state = page.evaluate("""() => ({
                ghost: !!document.querySelector('#stage > .cine-ghost'),
                world: !!document.querySelector('#stage .cine-tx > .cine-world'),
                rail: !!document.querySelector('#stage .stage-chapter-rail:not(.cine-ghost *)'),
                words: document.querySelectorAll('#stage .content .cw').length,
            })""")
            assert state["world"] and not state["rail"]
            if info["cine"]["transition"] not in ("none", "cut"):
                assert state["ghost"]
                T = info["cine"]["transitionDur"]
                page.evaluate("t => Stage.seek(t)", T + 0.05)
                hidden = page.evaluate("() => getComputedStyle(document.querySelector('#stage > .cine-ghost')).display")
                assert hidden == "none"
            page.evaluate("t => Stage.seek(t)", reel_duration(s) - 0.05)
        assert infos[0]["cine"]["transition"] == "none"
        assert infos[1]["cine"]["transition"] == "match"          # continues
        assert infos[3]["cine"]["transition"] == "burn"           # chapter change
        assert infos[5]["cine"]["transition"] == "match"          # number morph continues
        assert infos[0]["cine"]["words"] >= 4 and infos[2]["cine"]["words"] >= 4
        assert any(c["type"] == "riser-cinematic" and c["t"] < 0 for c in infos[3]["cues"])
        # determinism: the same seek gives the same frame
        page.evaluate("t => Stage.seek(t)", 1.234)
        a = hashlib.md5(page.screenshot(type="png")).hexdigest()
        page.evaluate("t => Stage.seek(t)", 0.4)
        page.evaluate("t => Stage.seek(t)", 1.234)
        b = hashlib.md5(page.screenshot(type="png")).hexdigest()
        assert a == b
        br.close()
    assert not errors, errors


@pytest.mark.parametrize("tpl", ["number_morph", "group_chat", "evidence_doc", "evidence_split", "asch_lines"])
def test_new_edit_templates_build_from_their_examples(tpl):
    pw = pytest.importorskip("playwright.sync_api")
    ex = json.loads((PKG_DIR / "templates" / tpl / "schema.json").read_text(encoding="utf-8"))["example"]
    errors = []
    with pw.sync_playwright() as p:
        try:
            br, page = _stage(p)
        except Exception as exc:  # pragma: no cover
            pytest.skip(f"chromium unavailable: {exc}")
        page.on("pageerror", lambda e: errors.append(str(e)))
        info = page.evaluate("async (s) => await Stage.load(s, { theme: 'english-convey', format: '16:9' })", dict(ex, template=tpl, edit_style="cinematic"))
        for t in (0.0, 1.0, 3.0, 6.0):
            page.evaluate("t => Stage.seek(t)", t)
        txt = page.evaluate("() => document.querySelector('#stage .content').textContent")
        br.close()
    assert not errors, errors
    assert info["duration"] > 1 and len(txt.strip()) > 3


def test_english_prompter_is_fully_ltr():
    """An LTR (English) theme gets an English, left-to-right teleprompter — not the Persian RTL chrome."""
    import re
    from khordegir.outputs import _prompter_html
    steps = [{"num": 1, "act": 1, "layout": "SLIDE", "file": "slide-01.mp4", "say": "Picture four friends at a café table."}]
    en = _prompter_html(steps, ltr=True)
    assert '<html lang="en" dir="ltr">' in en and "direction:rtl" not in en
    assert not re.search(r"[\u0600-\u06FF]", en.split("const S=")[0] + en.split("const S=")[1].split(";", 1)[1])
    fa = _prompter_html(steps, ltr=False)
    assert 'dir="rtl"' in fa
