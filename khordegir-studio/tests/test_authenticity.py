"""Authentic host + variety (PRINCIPLES.md #26–#30, #33–#34, channel.yaml `authenticity:`, khordegir/authenticity.py).

Soft WARNs only: a strong hook first (never a greeting, reflection or bland setup), a first-name sign-on right after it,
sparing host reflections apart from quoted sources, an angle, a hook type / title pattern / thumbnail composition that
differ from the previous episode, own voice, limited picture reuse. Also guards that the rules are mirrored in
PRINCIPLES.md and carried by the master prompt and the channel context."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml

from khordegir import authenticity as au
from khordegir import catalog
from khordegir import channel as chn

ROOT = Path(__file__).resolve().parents[1]
HOOK = "In 1691, the ruler of Japan asked a German doctor to dance for him. [pause 1s] So he did."
SIGN = "I'm Dariush, and this is Asho History. Pour yourself something warm, and settle in."
REFLECT = "The register says only 'absent, brewing beer.' [pause] I find it oddly comforting that someone needed a day off."
FILL = "The road ran along the coast, past rice fields and post towns, for nearly a month. " * 3


def _slides(first=HOOK, second=SIGN, reflect=True, n=12):
    out = [{"template": "viral_podcast", "act": 1, "say": first}, {"template": "viral_podcast", "act": 1, "say": second}]
    for k in range(n):
        out.append({"template": "viral_podcast", "act": 2, "say": REFLECT if (reflect and k % 6 == 0) else FILL})
    return out


def _doc(slides, opening="startling-fact", title="What Was a Day in Edo Like? | Calm History", composition="document",
         publish_at="", **extra):
    d = {"title": title, "edit_style": "calm", "slides": slides,
         "authenticity": {"opening": opening, "angle": "Why a city of wood still feels close"} if opening else {},
         "youtube": {"title": title, "thumbnail": {"file": "thumbnail.jpg", "composition": composition}}}
    if publish_at:
        d["youtube"]["publish_at"] = publish_at
    d.update(extra)
    return d


@pytest.fixture
def studio(tmp_path, monkeypatch):
    shutil.copy(ROOT / "channel.yaml", tmp_path / "channel.yaml")
    (tmp_path / "playlists").mkdir()
    (tmp_path / "videos").mkdir()
    monkeypatch.setenv("KHORDEGIR_ROOT", str(tmp_path))
    return tmp_path


def _write(studio: Path, slug: str, doc, licences: str = "") -> Path:
    d = studio / "videos" / slug
    (d / "img").mkdir(parents=True)
    (d / "video.yaml").write_text(yaml.safe_dump(doc, allow_unicode=True), encoding="utf-8")
    if licences:
        (d / "img" / "LICENSES.md").write_text(licences, encoding="utf-8")
    return d


def _msgs(issues):
    return "\n".join(f"{n}:{lvl}:{m}" for n, lvl, m in issues)


def test_a_good_episode_has_no_authenticity_warnings(studio):
    ch = chn.load(studio)
    v = _write(studio, "edo-en", _doc(_slides()))
    assert au.authenticity_issues(v, yaml.safe_load((v / "video.yaml").read_text()), _slides(), ch) == []


def test_hook_must_be_strong_and_first(studio):
    ch = chn.load(studio)
    for first, needle in [("Welcome back to Asho History. Tonight, settle in for a calm story about Edo.", "greets or sets up"),
                          ("Long ago, Japan was a very different place.", "bland opening"),
                          ("I've always found Japanese history fascinating.", "host reflection"),
                          ("I'm Dariush, and this is Asho History.", "signs on before the hook")]:
        sl = _slides(first=first, second=HOOK)
        text = _msgs(au.authenticity_issues(None, _doc(sl), sl, ch))
        assert f"1:WARN:authenticity: " in text and needle in text, (first, text)


def test_sign_on_first_name_only_and_in_the_opening(studio):
    ch = chn.load(studio)
    sl = _slides(second="Pour yourself something warm, and settle in.")
    assert "no host sign-on in the opening" in _msgs(au.authenticity_issues(None, _doc(sl), sl, ch))
    late = _slides(second=FILL * 2)
    late.insert(3, {"template": "viral_podcast", "say": SIGN})            # after ~45 s: too late
    assert "no host sign-on in the opening" in _msgs(au.authenticity_issues(None, _doc(late), late, ch))
    sl = _slides(second="I'm Dariush Khosrowan, and this is Asho History.")
    assert "first name only" in _msgs(au.authenticity_issues(None, _doc(sl), sl, ch))
    for variant in ("This is Asho History, and I'm Dariush.", "I'm Dariush. Welcome to Asho History."):
        sl = _slides(second=variant)
        assert "sign-on" not in _msgs(au.authenticity_issues(None, _doc(sl), sl, ch))


def test_host_reflections_present_sparing_and_never_from_quotes(studio):
    ch = chn.load(studio)
    sl = _slides(reflect=False)
    sl.append({"template": "viral_podcast", "say": "He wrote: \"I have seen the city burn, and I will not forget it.\""})
    assert "no first-person host line" in _msgs(au.authenticity_issues(None, _doc(sl), sl, ch))   # a quoted source is not the host
    many = [{"template": "viral_podcast", "say": HOOK}, {"template": "viral_podcast", "say": SIGN}] + \
           [{"template": "viral_podcast", "say": "I think this matters. " + FILL} for _ in range(12)]
    assert "reflections are sparing" in _msgs(au.authenticity_issues(None, _doc(many), many, ch))
    assert au.host_lines([{"say": SIGN}, {"say": "Settle in and join me."}, {"say": REFLECT}]) == [3]


def test_variety_against_the_previous_episode(studio):
    ch = chn.load(studio)
    _write(studio, "rome-en", _doc(_slides(), title="What Was a Day in Rome Like? | Calm History", publish_at="2026-12-21T20:00:00Z"))
    v = _write(studio, "edo-en", _doc(_slides(), publish_at="2026-12-23T20:00:00Z"))
    text = _msgs(au.authenticity_issues(v, yaml.safe_load((v / "video.yaml").read_text()), _slides(), ch))
    assert "same hook type 'startling-fact' as the previous episode (rome-en)" in text
    assert "same title pattern 'question-what'" in text and "same thumbnail composition 'document'" in text
    d = _doc(_slides(), opening="vivid-moment", title="Fire, Bells and the Dog Shogun | Calm History", composition="landscape",
             publish_at="2026-12-23T20:00:00Z")
    (v / "video.yaml").write_text(yaml.safe_dump(d), encoding="utf-8")
    assert "previous episode" not in _msgs(au.authenticity_issues(v, d, _slides(), ch))
    assert "no `authenticity.opening`" in _msgs(au.authenticity_issues(v, _doc(_slides(), opening=""), _slides(), ch))


def test_title_patterns_and_opening_guess():
    assert au.title_pattern("What Was a Normal Day Like in Edo? | Calm History") == "question-what"
    assert au.title_pattern("The Lamplighters: How Cities Learned to Light the Night | Calm History for Bedtime") == "name-colon-subtitle"
    assert au.title_pattern("How Medieval Peasants Got Through the Long Winter Nights") == "how-statement"
    assert au.guess_opening([{"say": "'Absent. Brewing beer.' That is the whole entry."}]) == "source-quote"
    assert au.guess_opening([{"say": "Why did they leave? Nobody knows."}]) == "mystery-question"


def test_own_voice_and_picture_reuse(studio):
    ch = chn.load(studio)
    lic = "- `a.jpg` — x · PD · https://commons.wikimedia.org/wiki/File:Hunters_in_the_Snow.jpg\n"
    _write(studio, "one-en", _doc(_slides()), lic)
    _write(studio, "two-en", _doc(_slides()), lic)
    v = _write(studio, "three-en", _doc(_slides(), voice="piper tts"), lic)
    doc = yaml.safe_load((v / "video.yaml").read_text())
    text = _msgs(au.authenticity_issues(v, doc, _slides(), ch))
    assert "already used across the channel" in text and "hunters_in_the_snow.jpg" in text
    assert "TTS / stock voice" in text
    doc["draft"] = True
    assert "TTS" not in _msgs(au.authenticity_issues(v, doc, _slides(), ch))


def test_lint_runs_it_only_on_calm_episodes_and_only_as_warnings(studio):
    from khordegir.lint import lint_video
    sl = _slides(first="Welcome to Asho History.", reflect=False)
    v = _write(studio, "calm-en", _doc(sl, opening=""))
    issues = [i for i in lint_video(v) if "authenticity" in i[2]]
    assert issues and all(lvl == "WARN" for _, lvl, _ in issues)
    d = _doc(sl, opening="")
    d.pop("edit_style")
    v2 = _write(studio, "fast-en", d)
    assert not [i for i in lint_video(v2) if "authenticity" in i[2]]


def test_rules_mirrored_in_principles_prompt_and_context(studio):
    ch = chn.load(ROOT)
    a = ch["authenticity"]
    principles = (ROOT / "PRINCIPLES.md").read_text(encoding="utf-8").replace("`", "")
    for rule in a["rules"]:
        key = rule.split(";")[0].split("(")[0].strip().rstrip(".")[:45]
        assert key in principles, f"authenticity rule not in PRINCIPLES.md: {key}"
    for n in range(26, 31):
        assert f"#{n} " in principles
    assert "#33 " in principles
    assert "#34 " in principles
    assert "#35 " in principles and "#36 " in principles                 # editorial stance, viral gate (2027-01-01)
    assert a["host"]["name"] == "Dariush" and a["channel_description_draft"]["status"] == "draft"
    assert "Khosrowan" not in a["channel_description_draft"]["text"] and "I'm Dariush" in a["channel_description_draft"]["text"]
    assert ch["rules"][0].startswith("Contested claim as the hook in the first 3 seconds")      # debate default (2027-01-01)
    calm = chn.for_series(ch, "calm")
    assert calm["rules"][0].startswith("Strong hook in the first 3 seconds")                       # calm kept as an option
    assert calm["music_profile"] == "sleep" and calm["title_pattern"] == "{story} | Calm History for Bedtime"
    prompt = (ROOT / "MASTER-PROMPT.md").read_text(encoding="utf-8")
    assert prompt == catalog.master_prompt(catalog.PROMPT_STYLE)                     # regenerated, not hand-edited
    assert "AUTHENTIC HOST" in prompt and "I'm Dariush, and this is Asho History." in prompt and "BAD" in prompt
    assert "host_cam" in prompt and "NEVER an AI-generated likeness" in prompt and "VIRAL PACKAGING GATE" in prompt
    assert "Iran-related episodes ONLY" in prompt and "### TITLE CANDIDATES" in prompt and "### HOOK VARIANTS" in prompt
    ctx = catalog.channel_context(studio)
    assert "Authentic host rules" in ctx and "AUTHENTICITY CHECKLIST" in ctx and "Host: Dariush" in ctx
    assert "Episode format: DEBATE" in ctx and "episode_format: debate" in ctx and "12–20 minutes" in ctx
    assert "EDITORIAL STANCE — applies ONLY when the episode's content is related to Iran" in ctx
    assert "Face on camera" in ctx and "never an AI-generated likeness" in ctx
    assert "Viral packaging gate 2" in ctx and "Both sides of the dispute" in ctx
    assert "no shock hook" not in ctx and "strong hook" in ctx
    assert "After the hook and short sign-on, go straight to both sides" in ctx
    assert "During the first 60 seconds, do not narrate a table of contents" in ctx
    assert "End on the verdict and the either/or question" in ctx
    assert "first 30 seconds" in ctx
    assert a["host"]["on_camera"] is True and "Asho History" in a["channel_description_draft"]["text"]
    doc_ = chn.for_series(ch, "documentary")["authenticity"]
    assert doc_["opening_types"][0] == "contradiction" and doc_["host"]["name"] == "Dariush"
