"""PRINCIPLES #20 addendum + #22 (2026-12-17): every slide shows a visible image, backdrops stay readable,
chapter_map tiles have photos, and circles sit only on real, logged, sourced evidence (khordegir/visuals.py)."""
from pathlib import Path

from khordegir import visuals as V

PKG = Path(__file__).resolve().parents[1] / "khordegir"


def _doc(slides, **kw):
    d = {"title": "T", "theme": "mazda-media", "slides": slides}
    d.update(kw)
    return d


def _warns(issues):
    return [m for (_, lvl, m) in issues if lvl == "WARN"]


def _licenses(tmp_path, text):
    (tmp_path / "img").mkdir(exist_ok=True)
    (tmp_path / "img" / "LICENSES.md").write_text(text, encoding="utf-8")


def test_text_card_without_picture_borrows_one_not_from_a_neighbour():
    slides = [
        {"template": "image_full", "image": "img/b001-a.jpg"},
        {"template": "image_full", "image": "img/b002-b.jpg"},
        {"template": "kinetic_words", "text": "no picture here"},
        {"template": "image_full", "image": "img/b004-c.jpg"},
    ]
    fb = V.plan_image_fallbacks(_doc(slides), slides)
    assert 2 in fb
    assert fb[2] not in ("img/b002-b.jpg", "img/b004-c.jpg")  # never the picture of beat N-1 / N+1
    assert fb[2] == "img/b001-a.jpg"


def test_legacy_theme_keeps_old_look_without_fallback():
    slides = [{"template": "image_full", "image": "img/b001-a.jpg"}, {"template": "kinetic_words", "text": "x"}]
    assert V.plan_image_fallbacks(_doc(slides, theme="english-convey"), slides) == {}


def test_beat_with_no_image_anywhere_warns(tmp_path):
    slides = [{"template": "kinetic_words", "text": "only text"}]
    w = _warns(V.image_issues(tmp_path, _doc(slides), slides, PKG))
    assert any("without a visible image" in m for m in w)


def test_too_dark_backdrop_warns_and_055_is_fine(tmp_path):
    dark = [{"template": "title_card", "title": "x", "image": "img/b001-a.jpg", "dim": 0.8}]
    ok = [{"template": "title_card", "title": "x", "image": "img/b001-a.jpg", "dim": 0.55}]
    assert any("too dark" in m for m in _warns(V.image_issues(tmp_path, _doc(dark), dark, PKG)))
    assert not any("too dark" in m for m in _warns(V.image_issues(tmp_path, _doc(ok), ok, PKG)))


def test_chapter_map_tiles_take_chapter_photos_and_empty_tiles_warn(tmp_path):
    chapters = [{"title": "THE RULES", "image": "img/b010-rules.jpg"}, {"title": "THE VOTE", "image": "img/b020-vote.jpg"}]
    slides = [{"template": "chapter_map", "chapters": [{"title": "THE RULES"}, {"title": "THE VOTE"}]}]
    tiles = V.fill_chapter_map_tiles(_doc(slides, chapters=chapters), slides)
    assert tiles == {(0, 0): "img/b010-rules.jpg", (0, 1): "img/b020-vote.jpg"}
    assert not any("chapter_map" in m for m in _warns(V.image_issues(tmp_path, _doc(slides, chapters=chapters), slides, PKG)))
    bare = [{"title": "THE RULES"}, {"title": "THE VOTE"}]
    w = _warns(V.image_issues(tmp_path, _doc(slides, chapters=bare), slides, PKG))
    assert any("chapter_map overview" in m for m in w)


def test_circle_on_ai_or_unlogged_picture_warns_real_sourced_is_clean(tmp_path):
    _licenses(tmp_path, "# Real photos (public domain)\n\n| file | source |\n|---|---|\n"
                        "| b001-constitution.jpg | National Archives, public domain |\n\n"
                        "# AI illustrations (symbolic)\n\n- b002-vote-board.jpg — AI-generated\n")
    real = [{"template": "zoom_to_detail", "image": "img/b001-constitution.jpg", "source": "National Archives"}]
    ai = [{"template": "zoom_to_detail", "image": "img/b002-vote-board.jpg", "source": "x"}]
    unlogged = [{"template": "zoom_to_detail", "image": "img/b003-mystery.jpg", "source": "x"}]
    nosrc = [{"template": "zoom_to_detail", "image": "img/b001-constitution.jpg"}]
    push_in = [{"template": "zoom_to_detail", "image": "img/b002-vote-board.jpg", "ring": False}]
    assert not any("#22" in m for m in _warns(V.image_issues(tmp_path, _doc(real), real, PKG)))
    assert any("AI-made" in m for m in _warns(V.image_issues(tmp_path, _doc(ai), ai, PKG)))
    assert any("not in img/LICENSES.md" in m for m in _warns(V.image_issues(tmp_path, _doc(unlogged), unlogged, PKG)))
    assert any("needs a `source:`" in m for m in _warns(V.image_issues(tmp_path, _doc(nosrc), nosrc, PKG)))
    assert not any("#22" in m for m in _warns(V.image_issues(tmp_path, _doc(push_in), push_in, PKG)))
