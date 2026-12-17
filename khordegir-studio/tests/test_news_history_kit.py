"""Reusable templates built for the "Can Congress Stop Trump's War?" video: vote_tally, stamp_sequence, map_dots,
split_crack, subscribe_nudge, rehook_card. Each is a real template folder (schema + deterministic template.js), is in
the viral-v2 catalog with a copy-paste example in MASTER-PROMPT.md, builds from its own example without errors in the
stage, and the gallery deck (examples/news-history-kit) that shows each one once lints with 0 errors / 0 warnings."""
from __future__ import annotations

import json
import os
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
KIT = ROOT / "examples" / "news-history-kit"
NEW = ("vote_tally", "stamp_sequence", "map_dots", "split_crack", "subscribe_nudge", "rehook_card")


@pytest.mark.parametrize("name", NEW)
def test_template_folder_schema_index_and_determinism(name):
    schema = json.loads((TPL / name / "schema.json").read_text(encoding="utf-8"))
    js = (TPL / name / "template.js").read_text(encoding="utf-8")
    assert schema["name"] == name and schema.get("label") and isinstance(schema.get("example"), dict)
    assert schema["example"].get("say"), "the example must carry narration so it is copy-paste ready"
    assert f'name: "{name}"' in js and "Math.random(" not in js and "Date.now(" not in js
    assert name in {e["name"] for e in load_template_entries()}


def test_vote_tally_avoids_yaml_boolean_keys():
    keys = {f["key"] for f in json.loads((TPL / "vote_tally" / "schema.json").read_text(encoding="utf-8"))["fields"]}
    assert {"yeas", "nays"} <= keys and not ({"yes", "no"} & keys), "YAML 1.1 reads bare yes/no keys as booleans"


def test_catalog_and_master_prompt_document_each_with_a_yaml_example():
    cat = C.build_catalog("viral-v2")
    mp = (ROOT / "MASTER-PROMPT.md").read_text(encoding="utf-8")
    assert mp == C.master_prompt("viral-v2"), "MASTER-PROMPT.md drifted: run python3 -m khordegir prompt"
    assert "Copy-paste examples for the newer components" in mp
    for n in NEW:
        assert n in cat["components"] and cat["components"][n]["tier"] == "core", n
        assert cat["components"][n].get("show_example"), n
        assert f"- template: {n}" in mp, f"{n}: no copy-paste YAML example in MASTER-PROMPT.md"
        assert n in load_style_pacing(), f"{n} should count as a pattern interrupt"
    assert C.check_lock("viral-v2") == [], "re-freeze: python3 -m khordegir catalog --style viral-v2 --freeze"


def load_style_pacing():
    return set(C.load_style("viral-v2")["pacing"]["interrupt_templates"])


def test_gallery_uses_each_new_template_and_lints_clean():
    import yaml
    doc = yaml.safe_load((KIT / "video.yaml").read_text(encoding="utf-8"))
    used = {s["template"] for s in doc["slides"]}
    assert set(NEW) <= used, set(NEW) - used
    issues = lint_video(KIT)
    bad = [i for i in issues if i[1] in ("ERROR", "WARN")]
    assert bad == [], bad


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
def stage_page():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        br = p.chromium.launch(headless=True)
        page = br.new_page(viewport={"width": 1920, "height": 1080})
        errors: list = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" and "Failed to load resource" not in m.text else None)
        page.goto((PKG / "stage" / "stage.html").as_uri() + "?format=16:9", wait_until="load")
        yield page, errors
        br.close()


@needs_browser
@pytest.mark.parametrize("name", NEW)
@pytest.mark.parametrize("theme", ["english-convey", "khordegir-dark"])
def test_builds_from_its_example_and_settles(stage_page, name, theme):
    page, errors = stage_page
    errors.clear()
    ex = json.loads((TPL / name / "schema.json").read_text(encoding="utf-8"))["example"]
    slide = dict(ex, template=name, edit_style="cinematic", cine_kit="v2")
    info = page.evaluate("async (s) => await Stage.load(s, { theme: '%s', format: '16:9', fps: 30 })" % theme, slide)
    for t in (0.0, 0.4, 1.2, 2.5, 4.0, info["duration"] - 0.05, 0.3):  # also seeks backwards: pure function of t
        page.evaluate("t => Stage.seek(t)", t)
    txt = page.evaluate("() => document.querySelector('#stage').textContent")
    n = page.evaluate("() => document.querySelectorAll('#stage .vk-root *').length")
    assert not errors, f"{name}: {errors}"
    assert "خطا در قالب" not in txt and n > 5 and info["duration"] > 2, name


@needs_browser
def test_question_hook_glyph_is_decorative(stage_page):
    page, errors = stage_page
    ex = json.loads((TPL / "question_hook" / "schema.json").read_text(encoding="utf-8"))["example"]
    page.evaluate("async (s) => await Stage.load(s, { theme: 'english-convey', format: '16:9', fps: 30 })", dict(ex, template="question_hook", edit_style="cinematic", cine_kit="v2"))
    assert page.evaluate("() => !!document.querySelector('#stage [data-decorative]')"), "the giant ? must opt out of the safe-area auto-fit"
