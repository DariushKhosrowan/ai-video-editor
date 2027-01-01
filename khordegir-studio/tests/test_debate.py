"""Debate format, host on camera, Iran-only editorial stance and the viral packaging gate (owner decisions 2027-01-01;
PRINCIPLES.md → "Asho History channel theme", #26, #35, #36; khordegir/debate.py)."""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from khordegir import channel as chn  # noqa: E402
from khordegir import debate as D  # noqa: E402
from khordegir.lint import lint_video  # noqa: E402

GOOD_PACKAGE = """# package
## 12. VIRAL PACKAGING GATE
### TREND PROOF
A new film about Cyrus opened on 2026-12-28 (https://example.org/film); searches for "Cyrus cylinder" tripled.
### TITLE CANDIDATES
""" + "\n".join(f"{i}. Title option {i} — score {15 + i % 5}/25" for i in range(1, 11)) + """
TOP 3: 4 (19/25), 9 (19/25), 3 (18/25)
### THUMBNAIL CONCEPTS
1. LIBERATOR? — host face beside the cylinder
2. WHOSE HERO? — split host vs relief
3. FIRST RIGHTS? — the cylinder alone
PICK: 1 — the face and the object tell the dispute at phone size
### HOOK VARIANTS
1. The first human-rights charter, or royal propaganda?
2. One clay cylinder. Two countries. One argument.
3. Cyrus freed the Jews — or did he?
PICK: 2 — concrete image first
### RETENTION PASS
ok
### VISUAL PASS
ok
### PERFECT HOOK CHECKLIST
Target emotion: pride and curiosity.
""" + "\n".join(f"{i}. ✔ Item {i} — justified" for i in range(1, 13)) + "\n"


def _slides():
    say_hook = "One clay cylinder, two stories about the first great king. I'm Dariush, and this is Asho History."
    sl = [{"template": "host_cam", "act": 1, "clip": "cam/hook.mp4", "say": say_hook}]
    for act in (2, 3, 4):
        sl.append({"template": "photo_beat", "act": act, "say": "But what does the cylinder really say? " + "word " * 180})
        sl.append({"template": "photo_beat", "act": act, "say": "word " * 450})
    sl.append({"template": "host_cam", "act": 5, "clip": "cam/end.mp4", "say": "So, Cyrus: liberator or conqueror?"})
    return sl


def _doc(**kw):
    d = {"title": "Cyrus: Liberator or Conqueror?", "episode_format": "debate", "style": "viral-v2",
         "debate": {"claim": "Cyrus wrote the first charter of human rights.", "sides": ["Iranian tradition", "Critics"],
                    "verdict": "A real policy of tolerance, not a modern charter",
                    "closing_question": "Cyrus — liberator or conqueror?", "shorts": ["a", "b", "c"]},
         "stance": {"iran_related": True, "opposing_view": "The cylinder is royal propaganda",
                    "answer": "Babylonian and Hebrew sources agree on the return"},
         "slides": _slides()}
    d.update(kw)
    return d


@pytest.fixture()
def vdir(tmp_path):
    root = tmp_path / "studio"
    root.mkdir()
    shutil.copy(ROOT / "channel.yaml", root / "channel.yaml")
    (root / "playlists").mkdir()
    v = root / "videos" / "cyrus-debate-en"
    v.mkdir(parents=True)
    (v / "package.md").write_text(GOOD_PACKAGE, encoding="utf-8")
    (v / "FACT-AUDIT.md").write_text("https://a.org https://b.org https://c.org\n", encoding="utf-8")
    return v


def _msgs(issues):
    return " | ".join(m for _, _, m in issues)


def test_channel_defaults_are_the_debate_format():
    ch = chn.load(ROOT)
    assert ch["name"] == "Asho History" and ch["format"]["type"] == "debate"
    assert ch["debate"]["style"] == "viral-v2" and ch["debate"]["closing_question"] == "either-or"
    assert ch["authenticity"]["host"]["sign_on"] == "I'm Dariush, and this is Asho History."
    assert ch["authenticity"]["host"]["on_camera"] is True
    st = ch["editorial_stance"]
    assert st["applies_to"] == "iran-related" and any("current politics" in g for g in st["guardrails"])
    assert any("no Iran angle" in g for g in st["guardrails"])          # not a mandate to bring Iran into other topics
    assert any(i.startswith("Viral packaging gate 1") for i in ch["authenticity"]["checklist"])
    assert chn.for_series(ch, "calm")["calm"]["edit_style"] == "calm"   # calm stays an engine option


def test_good_debate_episode_passes(vdir):
    doc = _doc()
    issues = D.lint_issues(vdir, doc, doc["slides"])
    assert issues == [], issues


def test_debate_warnings(vdir):
    doc = _doc(debate={"claim": "", "sides": ["only one"], "closing_question": "What do you think.", "shorts": ["a"]},
               edit_style="calm")
    doc["slides"] = [dict(s, template="photo_beat") for s in doc["slides"]]
    doc["slides"][0]["say"] = "Welcome to the channel. " + "word " * 10
    doc["slides"][-1]["say"] = "Thanks for watching."
    msgs = _msgs(D.debate_issues(vdir, doc, doc["slides"]))
    for frag in ("no `debate.claim`", "needs both sides", "no `debate.verdict`", "not an either/or", "1 Short(s)",
                 "calm engine", "first sentence greets", "no sign-on", "not a question", "no on-camera segment"):
        assert frag in msgs, (frag, msgs)


def test_on_camera_at_hook_and_close(vdir):
    doc = _doc()
    doc["slides"][0]["template"] = "photo_beat"
    doc["slides"].insert(3, {"template": "host_cam", "act": 2, "clip": "cam/mid.mp4", "say": "Here is my verdict so far?"})
    doc["slides"][-1]["template"] = "photo_beat"
    msgs = _msgs(D.debate_issues(vdir, doc, doc["slides"]))
    assert "not on camera at the hook" in msgs and "not on camera for the closing" in msgs
    assert D.on_camera({"layout": "SCAM"}) and D.on_camera({"on_camera": True}) and not D.on_camera({"layout": "SLIDE"})


def test_ai_likeness_in_thumbnail_warns(vdir):
    doc = _doc(youtube={"thumbnail": {"face": "ai-generated"}})
    assert "never an AI-generated likeness" in _msgs(D.debate_issues(vdir, doc, doc["slides"]))
    ok = _doc(youtube={"thumbnail": {"face": "host-photo"}})
    assert "likeness" not in _msgs(D.debate_issues(vdir, ok, ok["slides"]))


def test_stance_only_for_iran_related_episodes(vdir):
    doc = _doc(stance={"iran_related": True})
    msgs = _msgs(D.stance_issues(vdir, doc, doc["slides"]))
    assert "stance.opposing_view" in msgs and "stance.answer" in msgs
    (vdir / "FACT-AUDIT.md").unlink()
    assert "without FACT-AUDIT.md" in _msgs(D.stance_issues(vdir, doc, doc["slides"]))
    # not about Iran: never asked for a stance, even in the debate format
    other = _doc(title="Who Invented Pizza?", stance=None)
    other["slides"] = [{"say": "Naples or Rome? Who made the first pizza?"}]
    assert D.stance_issues(vdir, other, other["slides"]) == []
    assert D.iran_related({"title": "The Shahnameh and the Kings"}, []) is True
    assert D.iran_related({"title": "Pizza"}, [{"say": "A Persian rug once."}]) is False        # one passing mention
    assert D.iran_related({"title": "Cyrus", "stance": {"iran_related": False}}, []) is False   # explicit wins


def test_stance_skips_recorded_or_published_episodes(vdir):
    (vdir / "youtube-upload.json").write_text("{}", encoding="utf-8")
    doc = _doc(stance={"iran_related": True})
    assert D.stance_issues(vdir, doc, doc["slides"]) == []


def test_packaging_gate(vdir):
    assert D.packaging_issues(vdir) == []
    (vdir / "package.md").write_text("## 12. VIRAL PACKAGING GATE\n### TITLE CANDIDATES\n1. One — score 20/25\n", encoding="utf-8")
    msgs = _msgs(D.packaging_issues(vdir))
    for frag in ("no TREND PROOF", "1 scored title candidate", "TOP 3", "no THUMBNAIL CONCEPTS", "no HOOK VARIANTS"):
        assert frag in msgs, (frag, msgs)
    (vdir / "package.md").unlink()
    assert "no package.md" in _msgs(D.packaging_issues(vdir))


def test_lint_video_runs_the_checks_and_never_errors(vdir):
    doc = _doc(stance={"iran_related": True})
    doc.pop("style")
    (vdir / "video.yaml").write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
    issues = [i for i in lint_video(vdir) if i[2].startswith(("debate:", "stance:", "packaging:"))]
    assert issues and all(i[1] == "WARN" for i in issues)
    assert any("stance.opposing_view" in i[2] for i in issues)


def test_rules_mirrored_in_principles():
    p = (ROOT / "PRINCIPLES.md").read_text(encoding="utf-8")
    for frag in ("#35 Host perspective", "#36 Viral packaging gate", "Iran-related episodes only", "### TITLE CANDIDATES",
                 "commit and push small increments immediately", "never an AI-generated likeness of him"):
        assert frag in p, frag


def test_perfect_hook_checklist(vdir):
    doc = _doc()
    assert D.hook_issues(vdir, doc["slides"]) == []
    (vdir / "package.md").write_text(GOOD_PACKAGE.split("### PERFECT HOOK CHECKLIST")[0], encoding="utf-8")
    assert "no PERFECT HOOK CHECKLIST" in _msgs(D.hook_issues(vdir, doc["slides"]))
    (vdir / "package.md").write_text(GOOD_PACKAGE.replace("Target emotion: pride and curiosity.", "Target: viewers.")
                                     .replace("12. ✔", "12."), encoding="utf-8")
    msgs = _msgs(D.hook_issues(vdir, doc["slides"]))
    assert "11 of 12" in msgs and "no target emotion" in msgs
    long_first = [{"template": "host_cam", "act": 1, "say": "Hello everyone and welcome back, " + "word " * 25 + "done."}]
    msgs = _msgs(D.hook_issues(vdir, long_first))
    assert "words" in msgs and "greeting" in msgs


def test_hook_rule_in_principles_and_channel():
    p = (ROOT / "PRINCIPLES.md").read_text(encoding="utf-8")
    assert "#37 Perfect hook checklist" in p and "### PERFECT HOOK CHECKLIST" in p
    ch = chn.load(ROOT)
    assert any(i.startswith("Viral packaging gate 7") for i in ch["authenticity"]["checklist"])
