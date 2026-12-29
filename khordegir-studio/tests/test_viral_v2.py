"""Style kit viral-v2: the 19 new templates load, catalog + MASTER-PROMPT are in sync with the kit, the showcase deck
lints clean, the pacing validator fires on a bad deck, and the optional RAEA export works (its stand-in render runs
only when esbuild + react are installed for tests/raea_mock — otherwise skipped)."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from khordegir import catalog as C  # noqa: E402
from khordegir.index import load_template_entries  # noqa: E402
from khordegir.lint import lint_video  # noqa: E402

PKG = ROOT / "khordegir"
TPL = PKG / "templates"
SHOWCASE = ROOT / "examples" / "viral-v2-showcase"
MOCK = ROOT / "tests" / "raea_mock"
V2_TEMPLATES = (
    "chapter_overview", "chapter_title", "chapter_progress", "true_false", "stat_counter", "timeline_track",
    "versus_split", "top_countdown", "question_hook", "map_pin", "define_term", "name_tag", "kinetic_words",
    "annotate_text", "parallax_photo", "split_screen", "but_wait", "data_reveal", "quote_cinematic",
)
V2_TRANSITIONS = ("flash", "blur", "ink", "push", "wipe", "punch")


# ------------------------------------------------------------------ templates
@pytest.mark.parametrize("name", V2_TEMPLATES)
def test_template_folder_schema_and_index(name):
    schema = json.loads((TPL / name / "schema.json").read_text(encoding="utf-8"))
    js = (TPL / name / "template.js").read_text(encoding="utf-8")
    assert schema["name"] == name and schema.get("label") and isinstance(schema.get("example"), dict)
    assert f'name: "{name}"' in js
    assert "Math.random(" not in js, "templates must be deterministic"
    assert name in {e["name"] for e in load_template_entries()}
    assert f'"name": "{name}"' in (TPL / "_index.js").read_text(encoding="utf-8")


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
        errors: list = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        # core.js catches a throwing build(), logs it with console.error and draws "خطا در قالب …" — count that too
        page.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" and "Failed to load resource" not in m.text else None)
        page.goto((PKG / "stage" / "stage.html").as_uri() + "?format=16:9", wait_until="load")
        page.evaluate("() => Stage.cine.reset()")
        yield page, errors
        br.close()


@needs_browser
@pytest.mark.parametrize("name", V2_TEMPLATES)
def test_template_builds_from_its_example_without_errors(stage_page, name):
    page, errors = stage_page
    errors.clear()
    ex = json.loads((TPL / name / "schema.json").read_text(encoding="utf-8"))["example"]
    slide = dict(ex, template=name, edit_style="cinematic", cine_kit="v2")
    info = page.evaluate("async (s) => await Stage.load(s, { theme: 'khordegir-dark', format: '16:9', fps: 30 })", slide)
    for t in (0.0, 0.5, 1.5, 3.0, 6.0):
        page.evaluate("t => Stage.seek(t)", t)
    n = page.evaluate("() => document.querySelectorAll('#stage .content *').length")
    txt = page.evaluate("() => document.querySelector('#stage').textContent")
    assert not errors, f"{name}: {errors}"
    assert "خطا در قالب" not in txt, f"{name}: template build threw"
    assert info["duration"] > 0.5 and n > 0, name


@needs_browser
@pytest.mark.parametrize("tr", V2_TRANSITIONS)
def test_new_transitions_run_and_settle(stage_page, tr):
    page, errors = stage_page
    errors.clear()
    page.evaluate("() => Stage.cine.reset()")
    a = {"template": "kinetic_words", "say": "first beat words here", "text": "first *beat*", "edit_style": "cinematic", "cine_kit": "v2"}
    b = {"template": "kinetic_words", "say": "second beat words here", "text": "second *beat*", "edit_style": "cinematic",
         "cine_kit": "v2", "cine_transition": tr}
    page.evaluate("async (s) => await Stage.load(s, { theme: 'khordegir-dark', format: '16:9', fps: 30 })", a)
    page.evaluate("t => Stage.seek(t)", 2.0)
    info = page.evaluate("async (s) => await Stage.load(s, { theme: 'khordegir-dark', format: '16:9', fps: 30 })", b)
    assert info["cine"]["transition"] == tr
    T = info["cine"]["transitionDur"]
    assert T > 0
    for t in (0.0, T * 0.3, T * 0.6, T + 0.05, T + 1.0):
        page.evaluate("t => Stage.seek(t)", t)
    assert not errors, f"{tr}: {errors}"


# ------------------------------------------------------------------ catalog / prompt / lock
def test_v2_catalog_schema_prompt_and_lock_in_sync():
    cat = C.build_catalog("viral-v2")
    d = C.style_dir("viral-v2")
    assert json.loads((d / "catalog.json").read_text(encoding="utf-8")) == json.loads(json.dumps(cat)), "run: python3 -m khordegir catalog --style viral-v2"
    assert json.loads((d / "video.schema.json").read_text(encoding="utf-8")) == json.loads(json.dumps(C.video_schema(cat)))
    for n in V2_TEMPLATES:
        assert n in cat["components"] and cat["components"][n]["tier"] == "core", n
    for t in V2_TRANSITIONS:
        assert t in cat["transitions"], t
    mp = (ROOT / "MASTER-PROMPT.md").read_text(encoding="utf-8")
    assert mp == C.master_prompt("viral-v2"), "MASTER-PROMPT.md drifted: run python3 -m khordegir prompt"
    assert "style: viral-v2" in mp and "REPAIR PROMPT" in mp and "Viral-editor pacing" in mp
    for n in V2_TEMPLATES:
        assert f"`{n}`" in mp, n
    quest = (PKG / "live_ui" / "quest.html").read_text(encoding="utf-8")
    assert "viral-v2" in quest
    assert C.check_lock("viral-v2") == [], "viral-v2 lock broken: re-freeze with catalog --style viral-v2 --freeze"
    assert C.check_lock("viral-v1") == []


def test_v1_deck_cannot_use_v2_transitions():
    doc = {"style": "viral-v1", "slides": [{"template": "title_card", "say": "a b c", "title": "x", "cine_transition": "ink"}]}
    issues = C.lint_style(doc, C.build_catalog("viral-v1"))
    assert any(lvl == "ERROR" and "cine_transition" in msg for _, lvl, msg in issues), issues


# ------------------------------------------------------------------ showcase + pacing
def _showcase():
    import yaml
    return yaml.safe_load((SHOWCASE / "video.yaml").read_text(encoding="utf-8"))


def test_showcase_lints_with_zero_errors():
    issues = lint_video(SHOWCASE)
    errs = [i for i in issues if i[1] == "ERROR"]
    assert errs == [], errs
    used = {s.get("template") for s in _showcase()["slides"]}
    assert set(V2_TEMPLATES) <= used, set(V2_TEMPLATES) - used


def test_pacing_warnings_fire_on_a_bad_deck():
    long_say = " ".join(["word"] * 40)  # ≈16 s of narration on one static picture
    slides = [{"template": "title_card", "act": 1, "say": long_say, "title": "static"} for _ in range(6)]
    for i, s in enumerate(slides):
        s["say"] = f"{long_say} beat{i}"
    slides += [{"template": "but_wait", "act": 1, "say": "but wait", "text": "but wait"} for _ in range(4)]
    doc = {"style": "viral-v2", "slides": slides}
    issues = C.lint_style(doc, C.build_catalog("viral-v2"))
    pacing = [m for _, _, m in issues if m.startswith("pacing:")]
    assert any("beat 1 holds one picture" in m for m in pacing), issues
    assert any("static picture" in m for m in pacing), issues
    assert any("without a pattern interrupt" in m for m in pacing), issues
    assert any("but_wait used 4 times" in m for _, _, m in issues), issues
    # the same checks are silent on the showcase
    good = C.lint_style(_showcase(), C.build_catalog("viral-v2"))
    assert not [m for _, lvl, m in good if lvl == "WARN" and m.startswith("pacing:")]


# ------------------------------------------------------------------ RAEA export
@pytest.fixture(scope="module")
def raea_export(tmp_path_factory):
    from khordegir.raea_export import export_raea
    out = tmp_path_factory.mktemp("raea")
    info = export_raea(SHOWCASE, out, start=1, end=6)
    return out, info


def test_raea_export_writes_edit_tsx_and_beats_json(raea_export):
    out, info = raea_export
    assert info["beats"] == 6 and info["frames"] > 0
    beats = json.loads((out / "beats.json").read_text(encoding="utf-8"))
    assert beats["fps"] == 30 and beats["width"] == 1920 and beats["rtl"] is True and len(beats["beats"]) == 6
    assert sum(b["frames"] for b in beats["beats"]) == info["frames"]
    tsx = (out / "edit.tsx").read_text(encoding="utf-8")
    assert "/*@@DATA@@*/" not in tsx and 'from "raea"' in tsx
    assert (out / "README.md").is_file()
    assert any((out / "public" / "img").iterdir()) and any((out / "public" / "fonts").iterdir())


def test_raea_render_without_raea_reports_cleanly(raea_export, monkeypatch):
    from khordegir import raea_export as R
    out, _ = raea_export
    monkeypatch.setattr(R.shutil, "which", lambda _x: None)
    r = R.render_with_raea(out, frame=10)
    assert r["ok"] is False and "not installed" in r["error"]


def _mock_node_modules():
    for cand in (os.environ.get("RAEA_MOCK_NODE_MODULES"), str(MOCK / "node_modules")):
        if cand and all((Path(cand) / m).is_dir() for m in ("esbuild", "react", "react-dom")):
            return cand
    return None


@pytest.mark.skipif(shutil.which("node") is None or _mock_node_modules() is None,
                    reason="RAEA stand-in needs node + esbuild/react/react-dom (npm i esbuild react react-dom in tests/raea_mock or set RAEA_MOCK_NODE_MODULES)")
def test_raea_stand_in_render(raea_export, request):
    out, info = raea_export
    frames = [0, 45, max(1, info["frames"] - 2)]
    env = dict(os.environ, RAEA_MOCK_NODE_MODULES=_mock_node_modules())
    r = subprocess.run(["node", str(MOCK / "render_frames.mjs"), str(out), ",".join(map(str, frames))],
                       capture_output=True, text=True, env=env, timeout=120)
    assert r.returncode == 0, r.stderr
    for f in frames:
        html = (out / "mock-frames" / f"f{f}.html").read_text(encoding="utf-8")
        assert "<body>" in html and len(html) > 500, f
    if CHROMIUM:  # screenshot one stand-in frame (shares the module's browser; a second sync_playwright can't nest)
        page, errs = request.getfixturevalue("stage_page")
        errs.clear()
        page.goto((out / "mock-frames" / f"f{frames[1]}.html").as_uri(), wait_until="load")
        png = page.screenshot(type="png")
        assert not errs and len(png) > 10_000


def test_v2_aliases_do_not_shadow_other_templates():
    entries = load_template_entries()
    names = {e["name"] for e in entries}
    owner: dict = {}
    for e in entries:
        for al in e.get("schema", {}).get("aliases", []) or []:
            assert al not in owner, f"alias '{al}' of {e['name']} already belongs to {owner[al]}"
            assert al not in names or al == e["name"], f"alias '{al}' of {e['name']} is another template's name"
            owner[al] = e["name"]
