import subprocess, sys
from pathlib import Path

from khordegir.script_md import build_script, write_script

PKG = Path(__file__).resolve().parents[2]


def test_build_script_groups_chapters_and_strips_markup():
    data = {"title": "T", "slides": [
        {"chapter_title": "ONE", "say": "Hello *world*."},
        {"chapter_title": "ONE", "say": "Second line?"},
        {"chapter_title": "TWO", "say": "Third.", "text": "on screen only"},
        {"template": "end_screen"},
    ]}
    md = build_script(data)
    assert md.startswith("# T\n")
    assert "## ONE" in md and "## TWO" in md
    assert "Hello world. Second line?" in md
    assert "on screen only" not in md and "*" not in md.split("\n", 3)[3].replace("**", "")
    assert "5 words" in md


def test_write_script_for_every_deck_and_cli(tmp_path):
    proj = tmp_path / "p"
    proj.mkdir()
    (proj / "video.yaml").write_text("title: X\nslides:\n- template: title_card\n  say: Only line.\n", encoding="utf-8")
    r = subprocess.run([sys.executable, "-m", "khordegir", "script", str(proj)], cwd=PKG, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "Only line." in (proj / "script.md").read_text(encoding="utf-8")
    for y in (PKG / "videos").glob("*/video.yaml"):
        out = write_script(y.parent)
        assert out and out.read_text(encoding="utf-8").startswith("# ")
