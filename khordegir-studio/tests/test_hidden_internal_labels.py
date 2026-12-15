"""Production words ("hook", "cold open", "00:00 HOOK", "re-hook", "4 camera shots", «قلاب») never reach the frame."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from khordegir.lint import internal_label_parts

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "khordegir" / "stage" / "core.js"
PROBE = Path(__file__).with_name("visible_label_probe.mjs")


@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_stage_hides_internal_labels():
    cases = ["THE HOOK", "00:00 HOOK · YOUR EVERYDAY MOMENT", "Cold Open · Why This Matters Today",
             "FORCE 1 · FEAR IN YOUR HEAD", "Hooked on phonics", "قلاب ۱۵ ثانیه اول · زندگی روزمره",
             "VIRAL PODCAST SCENE · 4 CAMERA SHOTS", "Re-hook", "10:30 AM meeting", "SAYING NO CALMLY"]
    out = subprocess.run(["node", str(PROBE), str(CORE), json.dumps(cases)], capture_output=True, text=True, check=True).stdout.splitlines()
    got = json.loads(out[0])
    assert got == ["", "YOUR EVERYDAY MOMENT", "Why This Matters Today", "FORCE 1 · FEAR IN YOUR HEAD", "Hooked on phonics",
                   "زندگی روزمره", "", "", "10:30 AM meeting", "SAYING NO CALMLY"]
    slide = json.loads(out[1])
    assert "kicker" not in slide and slide["_chapter_title_visible"] == "" and slide["_chapters"][0]["title"] == ""


def test_lint_flags_internal_labels():
    assert internal_label_parts("THE HOOK") == ["THE HOOK"]
    assert internal_label_parts("00:00 HOOK · YOUR EVERYDAY MOMENT") == ["00:00 HOOK"]
    assert internal_label_parts("FORCE 1 · FEAR IN YOUR HEAD") == []


def test_master_prompt_never_teaches_hook_as_a_chapter_title():
    src = (ROOT / "khordegir" / "catalog.py").read_text(encoding="utf-8")
    assert 'chapter_title: \\"THE HOOK\\"' not in src and "Never use production words" in src


def test_presets_carry_no_production_eyebrows():
    js = (ROOT.parent / "lib" / "aliveStudioTools.js").read_text(encoding="utf-8")
    for bad in ("00:00 HOOK", "Cold Open ·", "VIRAL PODCAST SCENE", "PODCAST VISUAL REEL", "قلاب ۱۵"):
        assert bad not in js


@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_future_labels_become_private_notes():
    """Anything added later — a writer_note or a new "HOOK" eyebrow — is kept as a note and never drawn."""
    js = r"""
const fs = require("fs"); const src = fs.readFileSync(process.argv[1], "utf8");
const a = src.indexOf("  /* Internal production labels"), b = src.indexOf("  S.scrubInternalLabels = ");
const c = src.indexOf("\n  };\n", b) + 5; const S = {}; new Function("S", src.slice(a, c))(S);
console.log(JSON.stringify(S.scrubInternalLabels({ writer_note: "hook: the stare", eyebrow: "HOOK · REAL TITLE", title: "Keep me" })));
"""
    out = json.loads(subprocess.run(["node", "-e", js, str(CORE)], capture_output=True, text=True, check=True).stdout)
    assert "writer_note" not in out and out["eyebrow"] == "REAL TITLE" and out["title"] == "Keep me"
    assert out["_internal_labels"] == ["hook: the stare", "HOOK · REAL TITLE"]


def test_prompter_shows_the_note_and_stage_never_gets_it():
    from khordegir.live import _writer_note
    s = {"writer_note": "cold open on the phone", "eyebrow": "00:00 HOOK · YOUR MOMENT", "chapter_title": "THE HOOK"}
    assert _writer_note(s) == "cold open on the phone · 00:00 HOOK · THE HOOK"
    src = (ROOT / "khordegir" / "live.py").read_text(encoding="utf-8")
    assert '"writer_note", "teleprompter"' in src  # popped from the stage payload


@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_clean_screen_is_default_and_toggleable():
    js = r"""
const fs = require("fs"); const src = fs.readFileSync(process.argv[1], "utf8");
const a = src.indexOf("  /* Clean screen (default ON)"), b = src.indexOf("  S.scrubInternalLabels = ");
const S = {}; new Function("S", src.slice(a, b))(S);
const mk = () => ({ eyebrow: "STUDY 3 · THE REASON", kicker: "THE QUESTION", chapter_bar: true, progress_chip: true, chapter_total: 5, title: "Why resent someone" });
console.log(JSON.stringify([S.applyCleanScreen(mk()), S.applyCleanScreen(Object.assign(mk(), { presentation_labels: true }))]));
"""
    clean, labels = json.loads(subprocess.run(["node", "-e", js, str(CORE)], capture_output=True, text=True, check=True).stdout)
    for k in ("eyebrow", "kicker", "chapter_bar", "progress_chip", "chapter_total"):
        assert k not in clean
    assert clean["title"] == "Why resent someone" and clean["_clean_screen"] is True
    assert clean["_internal_labels"] == ["STUDY 3 · THE REASON", "THE QUESTION"]
    assert labels["eyebrow"] == "STUDY 3 · THE REASON" and labels["_clean_screen"] is False
    html = (ROOT / "khordegir" / "live_ui" / "studio.html").read_text(encoding="utf-8")
    assert 'id="mLabels"' in html
