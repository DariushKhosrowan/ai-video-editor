"""Series types (channel.yaml `series_types:`): the documentary exception for "One Past, Two Memories".

A playlist with `series_type: documentary` publishes, pre-flights and lints its episodes with the documentary profile (no
"| Calm History for Bedtime" suffix, documentary tags and music, ~145 wpm, the series bible's lint WARNs); every other
playlist keeps the calm channel profile exactly as before. Also guards the playlist file itself (exact description, the
season-1 order, slots that collide with nothing) and that the series name lives in one place."""
from __future__ import annotations

import ast
import datetime as dt
import re
import shutil
from pathlib import Path

import pytest
import yaml

from khordegir import channel as chn
from khordegir import playlists as pls
from khordegir import youtube as yt
from khordegir import youtube_preflight as pf
from khordegir.series import series_issues

ROOT = Path(__file__).resolve().parents[1]
UTC = dt.timezone.utc
SLUG = "one-past-two-memories"
DESCRIPTION = """Every historical event leaves more than one memory.

In this series, Asho History explores how different societies remember the same rulers, wars, empires and turning points — and why their interpretations of the past can be so different.

Through historical sources, forgotten perspectives and carefully researched storytelling, we look beyond familiar versions of history to understand how memory, identity and power shape the stories we inherit.

The past happened once. Its meaning did not."""
SEASON_1 = ["alexander", "british-empire", "ww2", "constantinople", "vietnam-war", "adwa", "vikings", "genghis-khan",
            "partition", "cyrus", "saladin", "ottoman-rule", "arab-conquest-persia"]


@pytest.fixture
def studio(tmp_path, monkeypatch):
    shutil.copy(ROOT / "channel.yaml", tmp_path / "channel.yaml")
    (tmp_path / "playlists").mkdir()
    for f in ("calm-medieval-life.yaml", f"{SLUG}.yaml"):
        shutil.copy(ROOT / "playlists" / f, tmp_path / "playlists")
    (tmp_path / "videos").mkdir()
    monkeypatch.setenv("KHORDEGIR_ROOT", str(tmp_path))
    return tmp_path


def _ep(studio: Path, slug: str, title: str, tags, say="A line.") -> Path:
    from PIL import Image
    ep = studio / "videos" / slug
    (ep / "img").mkdir(parents=True)
    doc = {"title": title, "slides": [{"template": "viral_podcast", "say": say}],
           "youtube": {"title": title, "alternate_titles": [f"{title} {i}" for i in range(4)], "description": "About.\n\nSources\n- x",
                       "tags": tags, "thumbnail": {"file": "thumbnail.jpg", "text": "TWO LEGACIES"}, "playlist": SLUG,
                       "playlist_position": 1, "publish_at": "2027-01-01T20:00:00Z", "synthetic_media": False,
                       "chapters": ["0:00 A", "1:00 B", "2:00 C"]}}
    (ep / "video.yaml").write_text(yaml.safe_dump(doc, allow_unicode=True), encoding="utf-8")
    Image.new("RGB", (1280, 720), (30, 30, 60)).save(ep / "thumbnail.jpg")
    (ep / "final.mp4").write_bytes(b"\0" * 1024)
    return ep


# ------------------------------------------------------------------ the profile merge
def test_documentary_series_type_drops_the_bedtime_rules_only_for_its_playlist():
    ch = chn.load(ROOT)
    assert ch["title_suffix"] == "" and "_series_type" not in ch          # the channel default is the debate format (2027-01-01)
    d = chn.for_series(ch, "documentary")
    assert d["_series_type"] == "documentary" and d["title_suffix"] == "" and d["title_pattern"] == "{story}"
    assert "history for bedtime" not in d["default_tags"] and "history documentary" in d["default_tags"]
    assert d["format"]["wpm"] == 145 and d["format"]["words"] == [1600, 2000] and d["format"]["max_minutes"] == 14
    assert d["music_profile"] == "documentary" and d["name"] == "Asho History" and chn.slots(d) == chn.slots(ch)
    assert d["calm"]["edit_style"] == "calm"                                    # the picture engine is kept
    assert chn.for_series(d, "documentary") is d                                # idempotent
    assert chn.for_series(ch, "") is ch and chn.for_series(ch, "no-such-type") is ch
    assert chn.apply_title_pattern(d, "Why X?") == "Why X?"
    assert chn.apply_title_pattern(ch, "Why X?") == "Why X?"
    assert chn.apply_title_pattern(chn.for_series(ch, "calm"), "Why X?") == "Why X? | Calm History for Bedtime"


def test_for_episode_reads_the_playlist_series_type(studio):
    ch = chn.load(studio)
    assert chn.series_type_of(studio / "videos" / "alexander-two-memories-en", studio) == "documentary"
    assert chn.series_type_of(studio / "videos" / "medieval-christmas-en", studio) == "calm"     # calm playlists opt in (2027-01-01)
    assert chn.for_episode(ch, studio / "videos" / "medieval-winter-nights-en", studio)["_series_type"] == "calm"
    # an episode folder not listed in any playlist falls back to its video.yaml youtube.playlist
    ep = _ep(studio, "not-listed-en", "Why Y?", ["history documentary", "history explained", "asho history"])
    assert chn.for_episode(ch, ep, studio)["_series_type"] == "documentary"
    pl = pls.load(SLUG, studio)
    assert pl["series_type"] == "documentary" and pl["subtitle"] == "An Asho History series"
    pls.save(pl, studio)                                                       # round-trips through save()
    assert pls.load(SLUG, studio)["tagline"] == "The past happened once. Its meaning did not."


def test_gather_and_block_check_use_the_documentary_profile(studio):
    title = "Why Do Persian and Greek Histories Tell Different Stories About Alexander the Great?"
    ep = _ep(studio, "alexander-two-memories-en", title, ["alexander the great", "history documentary", "history explained", "asho history"])
    m = yt.gather(ep, root=studio, now=dt.datetime(2026, 12, 25, tzinfo=UTC))
    assert m["title"] == title                                                  # no bedtime suffix appended
    assert "history for bedtime" not in m["tags"] and "calm history" not in m["tags"]
    assert not any("Calm History" in w or "default tags" in w for w in m["checks"]["warnings"]), m["checks"]["warnings"]
    doc = yaml.safe_load((ep / "video.yaml").read_text(encoding="utf-8"))
    b = yt.validate_block(doc["youtube"], chn.for_episode(chn.load(studio), ep, studio))
    assert not any("pattern" in w for w in b["warnings"]) and not b["errors"]
    calm = yt.validate_block(doc["youtube"], chn.for_series(chn.load(studio), "calm"))   # the calm profile would still flag it
    assert any("pattern" in w for w in calm["warnings"])


def test_preflight_title_and_sleep_checks_follow_the_series(studio):
    title = "Why Does Every Country Tell a Different Story About World War II?"
    ep = _ep(studio, "ww2-two-memories-en", title, ["history documentary", "history explained", "asho history"],
             say="Soldiers slept in the snow before the attack.")
    (ep / "script.md").write_text("Soldiers slept in the snow before the attack.\n", encoding="utf-8")
    meta = {"folder": str(ep), "title": title, "description": "x", "tags": ["a"], "video": "", "chapters": []}
    res = pf.run(meta, chn.load(studio))
    by = {c["id"]: c for c in res["checks"]}
    assert by["title"]["status"] == "pass" and by["no_sleep"]["status"] == "pass"
    assert "documentary" in by["no_sleep"]["detail"]


# ------------------------------------------------------------------ the series bible in lint
def test_series_lint_warns_on_the_bible_breaches(studio):
    ep = _ep(studio, "alexander-two-memories-en", "T", ["history documentary"])
    ch = chn.for_episode(chn.load(studio), ep, studio)
    slides = [{"say": "Welcome to Asho History. Tonight, a shocking story."},
              {"say": "The Iranians believe one thing and the Greeks remembered another."}]
    msgs = " | ".join(m for _, _, m in series_issues(ep, {"title": "X | Calm History"}, slides, ch))
    for frag in ("hype phrase 'shocking'", "'The Iranians believe'", "'the Greeks remembered'", "beat 1 greets", "script is",
                 "calm suffix"):
        assert frag in msgs, (frag, msgs)
    good = [{"say": "Ancient Greek writers called him great. " * 1}, {"say": "word " * 1700}]
    assert series_issues(ep, {"title": "Fine"}, good, ch) == []
    assert series_issues(studio / "videos" / "medieval-christmas-en", {}, slides) == []   # calm episodes: untouched


# ------------------------------------------------------------------ the playlist file
def test_playlist_file_name_description_and_season_one():
    pl = pls.load(SLUG, ROOT)
    assert pl["title"] == "One Past, Two Memories" and pl["description"] == DESCRIPTION
    assert pl["subtitle"] == "An Asho History series" and pl["tagline"] == "The past happened once. Its meaning did not."
    assert pl["series_type"] == "documentary" and pl["edit_style"] == "calm"
    slugs = [e["slug"] for e in pl["episodes"]]
    assert slugs == [f"{s}-two-memories-en" for s in SEASON_1]
    assert all("Calm History" not in e["title"] and len(e["title"]) <= 100 for e in pl["episodes"])


def test_playlist_slots_are_channel_slots_and_collide_with_nothing():
    pl = pls.load(SLUG, ROOT)
    ch = chn.load(ROOT)
    mine = [chn.parse_when(e["publish_at"]) for e in pl["episodes"] if e.get("publish_at")]
    assert mine[0] == dt.datetime(2027, 1, 1, 20, 0, tzinfo=UTC) and len(set(mine)) == len(mine)
    for d in mine:
        assert (d.weekday(), d.hour, d.minute) in chn.slots(ch)
    others = [chn.parse_when(t) for t in pls.taken_slots(ROOT) if t] if hasattr(pls, "taken_slots") else []
    others = [t for t in others if t not in mine]
    # slots other series only announce in their PLAN.md prose ("Monday 4 January 2027, 20:00 UTC") count as taken too
    prose = []
    for plan in (ROOT / "videos").glob("*/PLAN.md"):
        if plan.parent.name.endswith("-two-memories-en"):
            continue
        for d, mon, y in re.findall(r"(\d{1,2}) (January|Jan) (2027), 20:00 UTC", plan.read_text(encoding="utf-8")):
            prose.append(dt.datetime(int(y), 1, int(d), 20, 0, tzinfo=UTC))
    for d in mine:
        assert all(abs((d - o).total_seconds()) >= 3600 for o in others + prose), d


def test_series_name_lives_in_one_place():
    """Every made episode reads the playlist title/tagline from the playlist YAML: its description, pinned comment and
    end screen carry the current name, and no episode hard-codes an old one."""
    pl = pls.load(SLUG, ROOT)
    for e in pl["episodes"]:
        vy = ROOT / "videos" / e["slug"] / "video.yaml"
        if e["status"] == "planned" or not vy.is_file():
            continue
        doc = yaml.safe_load(vy.read_text(encoding="utf-8"))
        y = doc["youtube"]
        assert pl["title"] in y["description"] and pl["tagline"] in y["description"], e["slug"]
        assert pl["title"] in y["pinned_comment"] and pl["title"] in y["end_screen"]["text"], e["slug"]
        assert y["playlist"] == SLUG and y["title"] == e["title"], e["slug"]
        tree = ast.parse((ROOT / "videos" / e["slug"] / "process" / "gen_en.py").read_text(encoding="utf-8"))
        doc = tree.body[0].value.value if tree.body and isinstance(tree.body[0], ast.Expr) else ""   # the raw module docstring
        literals = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value != doc]
        assert not any(pl["title"] in s for s in literals), f"{e['slug']}: gen_en.py hard-codes the series name — read it from the playlist"
        for old in ("Same Past, Different Stories", "One History. Two Memories."):
            assert old not in vy.read_text(encoding="utf-8")


def test_series_rules_mirrored_in_principles_and_bible():
    d = chn.for_series(chn.load(ROOT), "documentary")
    principles = (ROOT / "PRINCIPLES.md").read_text(encoding="utf-8").replace("`", "")
    for rule in d["rules"]:
        assert rule.split(";")[0][:45] in principles, rule
    bible = (ROOT / "playlists" / f"{SLUG}.md").read_text(encoding="utf-8")
    for must in ("cinematic historical inquiry", "Never treat a country as one person", "End with understanding, not a verdict",
                 "0:00–0:30", "No flags, maps, arrows or collages", "What is different from the calm format"):
        assert must in bible, must
