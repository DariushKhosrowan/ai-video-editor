"""Publish-ready rules (PRINCIPLES #21, style viral-v2 `publish` block): the measurable ones are WARNs in
`khordegir lint` — number/shock in the first 3 s, an open question in the hook, one subscribe nudge at 30–60 %,
an end_screen with 2 videos, 3 titles <= 60 chars, thumbnail text <= 4 words, sources, 3 Shorts, short sentences,
no loaded words on a political video, and a licence line for every project picture. MASTER-PROMPT.md carries them."""
from __future__ import annotations

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from khordegir import catalog as C  # noqa: E402
from khordegir.lint import lint_video, license_issues  # noqa: E402

CONGRESS = ROOT / "videos" / "can-congress-stop-the-war"


def _beat(i, say, tpl="viral_podcast", **k):
    return {"template": tpl, "act": 1, "chapter_title": "A", "say": say, "photo": f"b{i:03d}.jpg", **k}


def _long_deck():
    words = "this is a calm line about history that keeps going for a while"
    slides = [_beat(i, f"{words} beat{i}.") for i in range(1, 30)]  # ~29 × 5.6 s ≈ 2:40+, all one chapter
    slides += [_beat(i, f"{words} more{i}.") for i in range(30, 40)]
    return slides


def _pub(doc):
    return [m for _, lvl, m in C.lint_style(doc, C.build_catalog("viral-v2")) if lvl == "WARN" and m.startswith("publish:")]


def test_bad_deck_fires_each_publish_warning():
    slides = _long_deck()
    slides[5]["say"] = " ".join(["word"] * 40) + "."
    doc = {"style": "viral-v2", "slides": slides, "youtube": {
        "title": "A very long title that goes on and on well past the sixty character limit",
        "political": True, "thumbnail": {"text": "THIS IS FAR TOO MANY WORDS"}, "shorts": [{"beats": [1, 3]}],
        "description": "no list here"}}
    slides[7]["say"] = "Critics say the plan destroys everything."
    msgs = " | ".join(_pub(doc))
    for frag in ("number or a shock", "open question", "no mid-video subscribe", "last beat should be an end_screen",
                 "-word sentence", "loaded word 'destroys'", "title option", "characters (max 60)",
                 "thumbnail text has 6 words", "no sources", "Short(s)"):
        assert frag in msgs, (frag, msgs)


def test_good_deck_is_silent():
    slides = _long_deck()
    slides[0]["say"] = "213 to 208. Five votes."
    slides[1]["say"] = "So who really decides when America goes to war?"
    mid = len(slides) // 2
    slides[mid] = _beat(mid + 1, "If you're enjoying this, subscribe. It helps a small channel.", "subscribe_nudge", at="subscribe")
    slides[-1] = _beat(len(slides), "Who should decide? Tell me in the comments.", "end_screen", question="Who decides?",
                       videos=[{"title": "a"}, {"title": "b"}])
    doc = {"style": "viral-v2", "slides": slides, "sources": ["https://example.org"], "youtube": {
        "title": "Can Congress Stop Trump's War?", "alternate_titles": ["B title", "C title"], "political": True,
        "thumbnail": {"text": "WHO DECIDES WAR?"}, "shorts": [{}, {}, {}]}}
    assert _pub(doc) == []


def test_subscribe_nudge_outside_the_window_warns():
    slides = _long_deck()
    slides[1] = _beat(2, "If you're enjoying this, subscribe. It helps a small channel.", "subscribe_nudge", at="subscribe")
    assert any("subscribe nudge sits at" in m for m in _pub({"style": "viral-v2", "slides": slides}))


def test_licence_log_is_required_for_project_pictures(tmp_path):
    (tmp_path / "img").mkdir()
    (tmp_path / "img" / "b001-a.jpg").write_bytes(b"x")
    slides = [_beat(1, "one two three", photo="b001-a.jpg")]
    doc = {"style": "viral-v2", "slides": slides}
    assert any("no img/LICENSES.md" in m for _, _, m in license_issues(tmp_path, doc, slides))
    (tmp_path / "img" / "LICENSES.md").write_text("# licences\n- other.jpg\n")
    assert any("missing from img/LICENSES.md" in m for _, _, m in license_issues(tmp_path, doc, slides))
    (tmp_path / "img" / "LICENSES.md").write_text("- b001-a.jpg — public domain\n")
    assert license_issues(tmp_path, doc, slides) == []


def test_congress_video_ships_with_zero_publish_warnings():
    issues = lint_video(CONGRESS)
    assert [i for i in issues if i[1] in ("ERROR", "WARN")] == []
    doc = yaml.safe_load((CONGRESS / "video.yaml").read_text(encoding="utf-8"))
    assert len(doc["youtube"]["shorts"]) == 3 and doc["youtube"]["political"] is True


def test_master_prompt_carries_the_publish_rules():
    mp = (ROOT / "MASTER-PROMPT.md").read_text(encoding="utf-8")
    assert mp == C.master_prompt("viral-v2")
    for frag in ("Publish-ready rules", "Real photos first", "img/LICENSES.md", "Hook formula", "40–50%",
                 "Thumbnail text ≤ 4 words", "neutral", "24–48 h", "3 Shorts per video", "REAL |"):
        assert frag in mp, frag
    assert C.check_lock("viral-v2") == [] and C.check_lock("viral-v1") == []
