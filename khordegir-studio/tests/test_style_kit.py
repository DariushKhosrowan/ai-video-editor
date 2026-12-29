"""Style kit viral-v1: catalog = single source of truth, version lock, generated prompt never drifts, style lint,
and the golden reproducibility check of the English Convey deck."""
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from khordegir import catalog as C  # noqa: E402
from khordegir import golden as G  # noqa: E402
from khordegir.lint import lint_video  # noqa: E402
from khordegir.project import load_project  # noqa: E402

DECK = ROOT / "videos" / "english-convey-video1"
NEW = ("chapter_map", "zoom_to_detail", "bad_vs_good", "checklist_reveal", "quote_highlight", "end_screen")


def test_catalog_lists_every_component_with_params():
    cat = C.build_catalog("viral-v1")
    for n in NEW + ("montage", "number_morph", "group_chat", "evidence_doc", "evidence_split", "asch_lines", "viral_podcast"):
        assert n in cat["components"], n
        assert cat["components"][n]["params"], n
    assert cat["components"]["chapter_map"]["params"]["mode"]["options"] == ["overview", "enter", "complete"]
    assert "recap_stack" in cat["components"]["checklist_reveal"]["aliases"]
    assert "vinyl-stop" in cat["sfx"]["engine"] and "whip" in cat["transitions"]


def test_generated_files_are_in_sync():
    cat = C.build_catalog("viral-v1")
    d = C.style_dir("viral-v1")
    assert json.loads((d / "catalog.json").read_text(encoding="utf-8")) == json.loads(json.dumps(cat)), "run: python3 -m khordegir catalog"
    assert json.loads((d / "video.schema.json").read_text(encoding="utf-8")) == json.loads(json.dumps(C.video_schema(cat)))
    # MASTER-PROMPT.md is now the viral-v2 prompt; the frozen v1 prompt lives in MASTER-PROMPT-viral-v1.md
    mp = (ROOT / "MASTER-PROMPT-viral-v1.md").read_text(encoding="utf-8")
    assert mp == C.master_prompt("viral-v1"), "MASTER-PROMPT-viral-v1.md drifted: run python3 -m khordegir prompt --style viral-v1"
    for n in NEW:
        assert f"`{n}`" in mp
    assert "REPAIR PROMPT" in mp and "style: viral-v1" in mp
    quest = (ROOT / "khordegir" / "live_ui" / "quest.html").read_text(encoding="utf-8")
    assert "khordegir prompt" in quest and "chapter_map" in quest and "viral-v2" in quest


def test_version_lock_holds():
    assert C.check_lock("viral-v1") == [], "engine changed after viral-v1 was frozen: revert or freeze viral-v2"


def test_style_defaults_and_chapters_are_applied():
    proj = load_project(DECK, auto_lipsync=False)
    s = proj["slides"][11]  # v9 beat 12: chapter 2 opener
    assert proj["style"] == "viral-v1"
    assert s["edit_style"] == "cinematic" and s["progress_chip"] is True
    assert s["template"] == "chapter_map" and s.get("cine_camera") == "lock"
    assert [c["short"] for c in s["_chapters"]][:2] == ["The pause", "Fear in your head"]
    assert proj["slides"][40]["_chapter_index"] == 3


def test_deck_lints_clean_under_the_style():
    # retention-storytelling WARNs are script advice for the next narration pass (narration is frozen for now)
    errs = [i for i in lint_video(DECK) if i[1] in ("ERROR", "WARN") and not str(i[2]).startswith(("retention:", "visual density:", "opening (first"))]
    assert errs == []


def test_style_lint_catches_mistakes(tmp_path):
    (tmp_path / "video.yaml").write_text(
        "title: t\nstyle: viral-v1\nslides:\n"
        "  - {template: bullet_wall, say: one two}\n"
        "  - {template: viral_podcast, photo: assets/cafe-friends.jpg, say: we pause here, cine_freeze: {word: banana}, cine_subscribe: {word: pause}}\n"
        "  - {template: chapter_map, mode: sideways, say: next, cine_subscribe: true}\n", encoding="utf-8")
    msgs = [m for _, lvl, m in lint_video(tmp_path) if lvl in ("ERROR", "WARN")]
    assert any("not part of style viral-v1" in m or "unknown template" in m for m in msgs)
    assert any("cine_freeze word 'banana'" in m for m in msgs)
    assert any("chapter_map.mode" in m for m in msgs)
    assert any("cine_subscribe used 2 times" in m for m in msgs)
    rp = C.repair_prompt(tmp_path)
    assert "Do not change any `say` text" in rp and "banana" in rp


def test_schema_validates_the_deck():
    jsonschema = pytest.importorskip("jsonschema")
    import yaml
    doc = yaml.safe_load((DECK / "video.yaml").read_text(encoding="utf-8"))
    jsonschema.validate(doc, C.video_schema(C.build_catalog("viral-v1")))


def test_golden_steps_reproduce_from_yaml_alone():
    assert G.compare(DECK, browser=False) == []


def _chromium_ok():
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            pw.chromium.launch(headless=True).close()
        return True
    except Exception:
        return False


@pytest.mark.skipif(os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1" or not _chromium_ok(), reason="headless Chromium not available")
def test_golden_full_reproduction():
    assert G.compare(DECK) == []
