"""Playlists (YAML model, CLI, compile), channel.yaml posting slots, YouTube publish (API mocked), the master prompt's
channel context and the `youtube:` block check."""
from __future__ import annotations

import datetime as dt
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from khordegir import channel as chn
from khordegir import playlists as pls
from khordegir import youtube as yt
from khordegir.cli import main

ROOT = Path(__file__).resolve().parents[1]
UTC = dt.timezone.utc
HAS_FF = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


@pytest.fixture
def studio(tmp_path, monkeypatch):
    """A throwaway studio root: the repo's channel.yaml + a copy of the seeded playlist."""
    shutil.copy(ROOT / "channel.yaml", tmp_path / "channel.yaml")
    (tmp_path / "playlists").mkdir()
    shutil.copy(ROOT / "playlists" / "calm-medieval-life.yaml", tmp_path / "playlists")
    # freeze the seeded state (episode 1 scripted, 2-5 planned, nothing scheduled) so these tests don't depend on how far
    # the real playlist has moved on as episodes are made
    pl = pls.load("calm-medieval-life", tmp_path)
    pl["episodes"][0].update(status="scripted", url="")
    for k in ("video_id", "published_at", "youtube_title", "publish_at"):
        pl["episodes"][0].pop(k, None)
    for e in pl["episodes"][1:]:
        e.update(status="planned", url="")
        for k in ("video_id", "published_at", "youtube_title", "publish_at"):
            e.pop(k, None)
    pls.save(pl, tmp_path, force=True)  # a deliberate reset (force): the guard refuses any other way back
    (tmp_path / "videos").mkdir()
    monkeypatch.setenv("KHORDEGIR_ROOT", str(tmp_path))
    return tmp_path


# ------------------------------------------------------------------ seeded playlist + YAML model
def test_seeded_playlist_has_christmas_first_and_four_planned():
    pl = pls.load("calm-medieval-life", ROOT)
    assert pl["title"] == "Calm Medieval Life | History for Bedtime"
    eps = pl["episodes"]
    assert len(eps) == 5 and eps[0]["slug"] == "medieval-christmas-en" and eps[0]["status"] in pls.STATUSES[1:]
    # published episodes keep their link (restored 2026-12-25 from the channel's public feed; docs/episode-status.md)
    assert all(e["url"].startswith("https://youtu.be/") for e in eps if e["status"] == "published")
    assert [e["slug"] for e in eps[1:]] == ["medieval-winter-nights-en", "medieval-monastery-day-en",
                                            "medieval-village-food-en", "medieval-peasant-cottage-en"]
    assert all(e["status"] in pls.STATUSES for e in eps[1:])     # planned until made, then moved forward
    sched = [e["publish_at"] for e in eps if e.get("publish_at")]
    assert len(sched) == len(set(sched))                          # never two episodes in one slot
    titles = [e["title"] for e in eps]
    assert len(set(titles)) == 5 and all(t.endswith(" | Calm History for Bedtime") and len(t) <= 100 for t in titles)
    assert all(e["slug"].endswith("-en") for e in eps)


def test_model_add_move_remove_status(studio):
    pls.new("Calm Viking Life | History for Bedtime", "Norse days", ["vikings"], root=studio)
    pl = pls.load("calm-viking-life", studio)
    assert pl["episodes"] == [] and pl["tags"] == ["vikings"]
    (studio / "videos" / "viking-yule-en").mkdir()
    (studio / "videos" / "viking-yule-en" / "video.yaml").write_text("title: Viking Yule\nslides: []\n", encoding="utf-8")
    pls.add("calm-viking-life", "viking-yule-en", root=studio)                       # a folder → scripted, title from video.yaml
    pls.add("calm-viking-life", title="How Vikings Kept Warm at Night", root=studio)  # planned, no folder
    pls.add("calm-viking-life", title="A Viking Market Day", position=1, root=studio)
    pl = pls.load("calm-viking-life", studio)
    assert [e["slug"] for e in pl["episodes"]] == ["a-viking-market-day-en", "viking-yule-en", "how-vikings-kept-warm-at-night-en"]
    assert pl["episodes"][1]["status"] == "scripted" and pl["episodes"][1]["title"] == "Viking Yule"
    assert pl["episodes"][0]["status"] == "planned"
    pls.move("calm-viking-life", "3", "1", studio)
    pls.move("calm-viking-life", "viking-yule-en", "up", studio)
    assert [e["slug"] for e in pls.load("calm-viking-life", studio)["episodes"]]== ["how-vikings-kept-warm-at-night-en", "viking-yule-en", "a-viking-market-day-en"]
    pls.set_status("calm-viking-life", "viking-yule-en", "published", "https://youtu.be/abc", studio)
    pls.remove("calm-viking-life", "a-viking-market-day-en", studio)
    pl = pls.load("calm-viking-life", studio)
    assert len(pl["episodes"]) == 2 and pl["episodes"][1]["url"] == "https://youtu.be/abc"
    with pytest.raises(ValueError):
        pls.set_status("calm-viking-life", "1", "viral", root=studio)
    with pytest.raises(ValueError):
        pls.add("calm-viking-life", "viking-yule-en", root=studio)
    txt = pls.export_text("calm-viking-life", studio)
    assert "2. Viking Yule — https://youtu.be/abc" in txt and "(coming soon)" in txt


def test_auto_status_only_moves_forward(studio):
    ep = studio / "videos" / "medieval-christmas-en"
    ep.mkdir()
    assert pls.auto_status(ep, "planned") == []
    assert pls.auto_status(ep, "recorded") == ["calm-medieval-life"]
    assert pls.auto_status(ep, "scripted") == []
    assert pls.load("calm-medieval-life", studio)["episodes"][0]["status"] == "recorded"
    assert pls.next_planned(studio)["slug"] == "medieval-winter-nights-en"


def test_playlist_cli(studio, capsys):
    assert main(["playlist", "--root", str(studio), "list"]) == 0
    assert "calm-medieval-life" in capsys.readouterr().out
    assert main(["playlist", "--root", str(studio), "add", "calm-medieval-life", "--title", "How Medieval Monks Kept Time"]) == 0
    assert main(["playlist", "--root", str(studio), "move", "calm-medieval-life", "6", "2"]) == 0
    assert main(["playlist", "--root", str(studio), "status", "calm-medieval-life", "medieval-christmas-en", "published",
                 "--url", "https://youtu.be/xyz"]) == 0
    assert main(["playlist", "--root", str(studio), "remove", "calm-medieval-life", "3"]) == 0
    capsys.readouterr()
    assert main(["playlist", "--root", str(studio), "show", "calm-medieval-life", "--json"]) == 0
    pl = json.loads(capsys.readouterr().out)
    assert pl["episodes"][1]["title"] == "How Medieval Monks Kept Time" and len(pl["episodes"]) == 5
    out = studio / "pl.txt"
    assert main(["playlist", "--root", str(studio), "export", "calm-medieval-life", "-o", str(out)]) == 0
    assert "https://youtu.be/xyz" in out.read_text(encoding="utf-8")
    assert main(["playlist", "--root", str(studio), "status", "calm-medieval-life", "nope", "recorded"]) == 1


# ------------------------------------------------------------------ compile
def _clip(path: Path, secs: float, color: str, audio: bool = True, size: str = "320x180") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    args = ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c={color}:s={size}:r=30:d={secs}"]
    if audio:
        args += ["-f", "lavfi", "-i", f"sine=frequency=330:duration={secs}", "-c:a", "aac", "-shortest"]
    args += ["-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(path)]
    subprocess.run(args, check=True)


def _dur(p: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(p)],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


@pytest.mark.skipif(not HAS_FF, reason="ffmpeg not installed")
def test_compile_dissolves_music_bed_and_chapters(studio, capsys):
    v = studio / "videos"
    _clip(v / "medieval-christmas-en" / "final.mp4", 5, "red")
    _clip(v / "medieval-winter-nights-en" / "recordings" / "take-1-final.mp4", 5, "blue", size="640x360")  # other size → scaled
    _clip(v / "medieval-village-food-en" / "exports" / "ep.mp4", 6, "green", audio=False)                  # no audio → silence
    out = studio / "out" / "medieval.mp4"
    assert main(["playlist", "--root", str(studio), "compile", "calm-medieval-life", "--out", str(out), "--preset", "ultrafast"]) == 0
    log = capsys.readouterr().out
    assert "skipped #3 medieval-monastery-day-en" in log and "skipped #5" in log
    assert out.is_file() and abs(_dur(out) - (5 + 5 + 6 - 2 * 2)) < 0.6
    ch = (studio / "out" / "medieval.chapters.txt").read_text(encoding="utf-8").splitlines()
    assert ch[0].startswith("0:00 What Christmas") and ch[1].startswith("0:03 How Medieval Peasants") and ch[2].startswith("0:06 What Medieval Villagers")
    assert (studio / "out" / "medieval.music-credits.txt").is_file()  # the channel's sleep bed went under it
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(out)],
                       capture_output=True, text=True)
    assert r.stdout.strip().rstrip(",") == "320,180"


@pytest.mark.skipif(not HAS_FF, reason="ffmpeg not installed")
def test_compile_keeps_episode_music_and_errors_when_nothing_rendered(studio):
    with pytest.raises(RuntimeError):
        pls.compile_playlist("calm-medieval-life", studio / "x.mp4", studio, log=lambda m: None)
    v = studio / "videos" / "medieval-christmas-en" / "final.mp4"
    _clip(v, 4, "gray")
    v.with_name("final.music-credits.txt").write_text("Music\n", encoding="utf-8")  # already has a bed
    res = pls.compile_playlist("calm-medieval-life", studio / "one.mp4", studio, music_mode="auto", preset="ultrafast", log=lambda m: None)
    assert res["music"] is False and res["episodes"] == ["medieval-christmas-en"] and len(res["skipped"]) == 4
    assert any("3 or more" in w for w in res["warnings"])


# ------------------------------------------------------------------ channel.yaml + slots
def test_channel_yaml_defaults_and_rules_in_sync_with_principles():
    ch = chn.load(ROOT)
    assert ch["name"] == "Asho History" and ch["language"] == "en" and ch["category_id"] == "27" and ch["made_for_kids"] is False
    assert ch["music_profile"] == "documentary" and ch["title_pattern"] == "{story}" and ch["format"]["type"] == "debate"
    assert ch["debate"]["style"] == "viral-v2" and ch["debate"]["shorts_min"] >= 3 and ch["editorial_stance"]["applies_to"] == "iran-related"
    calm = chn.for_series(ch, "calm")                  # the retired calm format, kept as an engine option for calm playlists
    assert calm["music_profile"] == "sleep" and calm["title_pattern"] == "{story} | Calm History for Bedtime"
    assert chn.slots(ch) == [(0, 20, 0), (2, 20, 0), (4, 20, 0), (6, 20, 0)]
    principles = (ROOT / "PRINCIPLES.md").read_text(encoding="utf-8")
    for sect in (ch, ch["authenticity"]):
        for lst in ("rules", "checklist"):
            # every rule is one string: an unquoted "- Text: more" list item is parsed by YAML as a {Text: more} mapping
            # and printed into the master prompt as a Python dict
            bad = [r for r in sect.get(lst) or [] if not isinstance(r, str)]
            assert not bad, f"channel.yaml {lst} item is not a string (quote it): {bad}"
    for rule in ch["rules"] + calm["rules"]:
        key = rule.split(";")[0].split("(")[0].strip().rstrip(".")[:45].replace("`", "")
        assert key in principles.replace("`", ""), f"channel.yaml rule not in PRINCIPLES.md: {key}"
    for tag in ch["default_tags"] + calm["default_tags"]:
        assert tag in principles
    for sect in (calm,):
        bad = [r for r in sect.get("rules") or [] if not isinstance(r, str)]
        assert not bad
    assert "| Calm History for Bedtime" in principles and "15 minutes maximum" in principles


def test_next_free_slot_skips_taken_and_respects_lead_time():
    ch = chn.load(ROOT)
    mon = dt.datetime(2026, 12, 21, 12, 0, tzinfo=UTC)                     # Monday noon
    assert chn.iso(chn.next_free_slot(ch, [], mon)) == "2026-12-21T20:00:00Z"
    assert chn.iso(chn.next_free_slot(ch, ["2026-12-21T20:00:00Z"], mon)) == "2026-12-23T20:00:00Z"
    assert chn.iso(chn.next_free_slot(ch, ["2026-12-21T20:15Z", "2026-12-23 20:00"], mon)) == "2026-12-25T20:00:00Z"
    late = dt.datetime(2026, 12, 21, 18, 30, tzinfo=UTC)                   # 1.5 h before the slot < min_lead_hours 2
    assert chn.iso(chn.next_free_slot(ch, [], late)) == "2026-12-23T20:00:00Z"
    sun = dt.datetime(2026, 12, 27, 21, 0, tzinfo=UTC)                     # after Sunday's slot → next Monday
    assert chn.iso(chn.next_free_slot(ch, ["junk"], sun)) == "2026-12-28T20:00:00Z"
    assert chn.next_free_slot({"schedule": {"slots": []}}, [], mon) is None


def test_taken_slots_come_from_playlists_and_uploads(studio):
    pls.set_status("calm-medieval-life", "2", "published", "https://youtu.be/a", studio, publish_at="2026-12-21T20:00:00Z")
    (studio / "videos" / "other").mkdir()
    (studio / "videos" / "other" / "youtube-upload.json").write_text(json.dumps({"publish_at": "2026-12-23T20:00:00Z"}))
    taken = pls.taken_slots(studio)
    assert set(taken) == {"2026-12-21T20:00:00Z", "2026-12-23T20:00:00Z"}
    slot = chn.next_free_slot(chn.load(studio), taken, dt.datetime(2026, 12, 21, 9, 0, tzinfo=UTC))
    assert chn.iso(slot) == "2026-12-25T20:00:00Z"


# ------------------------------------------------------------------ master prompt + youtube block
def test_master_prompt_has_context_slot_and_youtube_block(studio):
    from khordegir import catalog as cat
    mp = (ROOT / "MASTER-PROMPT.md").read_text(encoding="utf-8")
    assert cat.CONTEXT_PLACEHOLDER in mp
    for k in ("youtube:", "alternate_titles", "playlist_position", "publish_at", "synthetic_media", "chapters"):
        assert k in mp
    full = cat.prompt_with_context(root=studio)
    assert cat.CONTEXT_PLACEHOLDER not in full
    assert "CHANNEL PROFILE" in full and "Asho History" in full and "never mentions sleep" in full
    assert "TOPIC / SCRIPT: How Medieval Peasants Got Through the Long Winter Nights" in full
    assert "1. [scripted] What Christmas Was Really Like" in full and "NEXT FREE PUBLISH SLOT: 20" in full
    assert "LANGUAGE: English (en)" in full


def test_new_without_package_writes_prompt_for_next_planned(studio, capsys):
    assert main(["new", "--videos", str(studio / "videos")]) == 0
    p = studio / "videos" / "medieval-winter-nights-en" / "PROMPT.md"
    assert p.is_file() and "THIS EPISODE: \"How Medieval Peasants Got Through the Long Winter Nights" in p.read_text(encoding="utf-8")
    assert "khordegir new medieval-winter-nights-en --from package.md" in capsys.readouterr().out


GOOD_BLOCK = {
    "title": "How Medieval Peasants Got Through the Long Winter Nights | Calm History for Bedtime",
    "alternate_titles": [f"Alt {i} | Calm History for Bedtime" for i in range(4)],
    "description": "Welcome…\n\nChapters\n0:00 Welcome\n2:10 The hearth\n6:00 Stories\n\nSources\nhttps://example.org\n",
    "tags": ["medieval winter", "calm history", "history for bedtime", "history stories", "relaxing history"],
    "thumbnail": {"file": "thumbnail.jpg", "text": "WINTER BY FIRELIGHT", "concept": "a cottage hearth"},
    "playlist": "calm-medieval-life", "playlist_position": 2, "publish_at": "2026-12-23T20:00:00Z",
    "synthetic_media": False, "chapters": ["0:00 Welcome", "2:10 The hearth", "6:00 Stories"],
}


def test_validate_youtube_block():
    ch = chn.for_series(chn.load(ROOT), "calm")      # a Calm Medieval Life episode (series_type: calm since 2027-01-01)
    ok = yt.validate_block(GOOD_BLOCK, ch)
    assert ok == {"errors": [], "warnings": []}
    bad = dict(GOOD_BLOCK, title="x" * 101, alternate_titles=["One"], tags=["t" * 30] * 20, publish_at="soon",
               chapters=["0:30 Late"], synthetic_media="maybe")
    del bad["description"]
    r = yt.validate_block(bad, ch)
    joined = " | ".join(r["errors"])
    for frag in ("description is missing", "101 characters", "tags total", "not a date-time", "start at 0:00", "true or false"):
        assert frag in joined, frag
    assert any("4 A/B" in w for w in r["warnings"]) and any("pattern" in w for w in r["warnings"])
    assert yt.validate_block(None, ch)["errors"]


# ------------------------------------------------------------------ PLAN.md parsing + gather + dry run
PLAN = """# PLAN — medieval christmas

## 1. Recommended title
**What Christmas Was Really Like for Medieval Peasants | Calm History for Bedtime**

Alternates:
- Option B: …

## Description
```text
Welcome to Asho History.

Chapters
0:00 Welcome
3:00 The Twelve Days
```

- **Tags:** medieval christmas, medieval peasants, twelve days of christmas
- Thumbnail: thumbnails/thumb-a.png
- Publish: 2027-01-04T20:00Z
- Contains synthetic media: yes
- Playlist: calm-medieval-life
"""


def test_parse_plan_robust():
    p = yt.parse_plan(PLAN)
    assert p["title"] == "What Christmas Was Really Like for Medieval Peasants | Calm History for Bedtime"
    assert p["description"].startswith("Welcome to Asho History.") and "0:00 Welcome" in p["description"]
    assert p["tags"] == ["medieval christmas", "medieval peasants", "twelve days of christmas"]
    assert p["thumbnail"] == {"file": "thumbnails/thumb-a.png"}
    assert p["publish_at"] == "2027-01-04T20:00Z" and p["synthetic_media"] is True and p["playlist"] == "calm-medieval-life"
    y = yt.parse_plan("Notes\n```yaml\nyoutube:\n  title: From YAML | Calm History for Bedtime\n  tags: [a, b]\n```\n")
    assert y["title"] == "From YAML | Calm History for Bedtime" and y["tags"] == ["a", "b"]
    assert yt.parse_plan("nothing useful here") == {}


def _episode(studio: Path, plan: bool = False, block: bool = True) -> Path:
    from PIL import Image
    ep = studio / "videos" / "medieval-christmas-en"
    (ep / "img").mkdir(parents=True, exist_ok=True)
    if block:
        doc = {"title": "x", "slides": [{"template": "viral_podcast", "say": "Hello."}], "youtube": dict(GOOD_BLOCK, title=
               "What Christmas Was Really Like for Medieval Peasants | Calm History for Bedtime", publish_at="2020-01-01T20:00:00Z",
               playlist="calm-medieval-life", playlist_position=1)}
        import yaml
        (ep / "video.yaml").write_text(yaml.safe_dump(doc, allow_unicode=True), encoding="utf-8")
    if plan:
        (ep / "PLAN.md").write_text(PLAN, encoding="utf-8")
        (ep / "thumbnails").mkdir(exist_ok=True)
        Image.new("RGB", (1920, 1080), (120, 80, 30)).save(ep / "thumbnails" / "thumb-a.png")
    Image.new("RGB", (1600, 1000), (30, 30, 60)).save(ep / "thumbnail.jpg")
    (ep / "final.mp4").write_bytes(b"\0" * (300 * 1024))  # stand-in: the API is mocked, nothing decodes it
    (ep / "final.music-credits.txt").write_text("Music\n\"Relaxing Piano\" by Someone — licensed under CC BY 4.0\nhttps://x\n", encoding="utf-8")
    (ep / "img" / "LICENSES.md").write_text("| File | Subject | Author | Licence | Source |\n|---|---|---|---|---|\n"
                                            "| b1.jpg | Manor hall | Jane Doe | CC BY-SA 4.0 | https://commons.wikimedia.org/a |\n"
                                            "| b2.jpg | Book of Hours | Limbourg | Public domain | https://commons.wikimedia.org/b |\n",
                                            encoding="utf-8")
    return ep


def test_gather_fills_every_field_and_picks_next_free_slot(studio):
    ep = _episode(studio)
    now = dt.datetime(2026, 12, 21, 12, 0, tzinfo=UTC)
    m = yt.gather(ep, root=studio, now=now)
    assert m["title"].startswith("What Christmas") and m["category_id"] == "27" and m["default_language"] == "en"
    assert m["default_audio_language"] == "en" and m["made_for_kids"] is False and m["contains_synthetic_media"] is False
    assert m["privacy"] == "private" and m["publish_at"] == "2026-12-21T20:00:00Z"        # past youtube.publish_at → next free slot
    assert m["sources"]["publish_at"] == "next free channel slot"
    assert "Relaxing Piano" in m["description"] and "Manor hall — Jane Doe (CC BY-SA 4.0)" in m["description"]
    assert "1 public-domain image" in m["description"]
    assert m["playlist"] == "calm-medieval-life" and m["thumbnail"].endswith("thumbnail.jpg") and m["video"].endswith("final.mp4")
    assert m["checks"]["errors"] == []
    m2 = yt.gather(ep, when="2027-02-01T20:00Z", root=studio, now=now, overrides={"title": "Edited | Calm History for Bedtime"})
    assert m2["publish_at"] == "2027-02-01T20:00:00Z" and m2["title"] == "Edited | Calm History for Bedtime"
    assert m2["sources"]["title"] == "edited in the Studio"


def test_gather_from_plan_md_only(studio):
    ep = _episode(studio, plan=True, block=False)
    m = yt.gather(ep, root=studio, now=dt.datetime(2026, 12, 21, tzinfo=UTC))
    assert m["sources"]["title"] == "PLAN.md" and m["title"].endswith("| Calm History for Bedtime")
    assert m["publish_at"] == "2027-01-04T20:00:00Z" and m["contains_synthetic_media"] is True
    assert "medieval christmas" in m["tags"] and "calm history" in m["tags"]                 # channel default tags added
    assert m["thumbnail"].endswith("thumb-a.png")


def test_validate_limits():
    m = {"title": "t" * 101, "description": "é" * 2600, "tags": ["a b"] * 200, "video": "", "thumbnail": "",
         "publish_at": "2020-01-01T00:00:00Z", "privacy": "public", "chapters": ["0:05 x"], "playlist": ""}
    e = " | ".join(yt.validate(m)["errors"])
    for frag in ("max 100", "5200 bytes", "max 500", "no rendered video", "in the past", "must be uploaded as private"):
        assert frag in e, frag
    assert yt.tags_length(["calm history", "x"]) == len("calm history") + 2 + 1 + 1


def test_publish_dry_run_cli(studio, capsys):
    ep = _episode(studio)
    assert main(["publish", str(ep), "--dry-run", "--no-preflight", "--when", "2030-01-06T20:00Z"]) == 0
    out = capsys.readouterr().out
    assert "dry run" in out and "27 (Education)" in out and "2030-01-06T20:00:00Z" in out and "✓ ready to upload" in out
    assert main(["publish", str(ep), "--dry-run", "--no-preflight", "--when", "2001-01-01T20:00Z"]) == 1


def test_upload_kit(studio):
    ep = _episode(studio)
    res = yt.write_kit(ep, studio / "kit", when="2030-01-06T20:00Z", root=studio)
    k = Path(res["kit"])
    assert (k / "title.txt").read_text(encoding="utf-8").startswith("What Christmas")
    assert (k / "tags.txt").read_text(encoding="utf-8").strip().count(",") >= 4
    assert "2030-01-06T20:00:00Z" in (k / "schedule.txt").read_text(encoding="utf-8")
    from PIL import Image
    im = Image.open(k / "thumbnail.jpg")
    assert im.size == (1280, 720) and (k / "thumbnail.jpg").stat().st_size < 2 * 1024 * 1024
    assert "0:00 Welcome" in (k / "chapters.txt").read_text(encoding="utf-8")


# ------------------------------------------------------------------ upload with the API mocked
class FakeGoogle:
    """The Data API as far as publish needs it: resumable upload, thumbnails, playlists, captions, the channel's uploads
    list (empty unless ``videos`` is given) and the processing check (``processing`` = the status it reports)."""
    def __init__(self, videos=None, processing=None):
        self.calls = []
        self.received = 0
        self.playlists = 0
        self.videos = videos or []
        self.processing = processing or {"uploadStatus": "processed", "privacyStatus": "private"}

    def __call__(self, method, url, headers=None, data=None, timeout=300):
        self.calls.append((method, url, dict(headers or {}), data))
        if "upload/youtube/v3/videos" in url and method == "POST":
            return 200, {"location": "https://upload.example/session1"}, b""
        if url == "https://upload.example/session1":
            self.received += len(data or b"")
            total = int(headers["Content-Range"].split("/")[1])
            if self.received < total:
                return 308, {"range": f"bytes=0-{self.received - 1}"}, b""
            return 200, {}, json.dumps({"id": "VID123", "status": {"privacyStatus": "private"}}).encode()
        if "thumbnails/set" in url:
            return 200, {}, b'{"items": []}'
        if "upload/youtube/v3/captions" in url:
            return 200, {}, b'{"id": "CAP1"}'
        if "/playlists?" in url and method == "POST":
            self.playlists += 1
            return 200, {}, b'{"id": "PL999"}'
        if "/playlists?" in url:
            return 200, {}, json.dumps({"items": [{"id": "PL999", "snippet": {"title": "x"}, "contentDetails": {"itemCount": 1}}]
                                                  if self.playlists else []}).encode()
        if "/playlistItems?" in url and method == "POST":
            return 200, {}, b'{"id": "PI1"}'
        if "/playlistItems?" in url:
            return 200, {}, json.dumps({"items": [{"contentDetails": {"videoId": v["id"]}} for v in self.videos]}).encode()
        if "/videos?" in url and "processingDetails" in url:
            return 200, {}, json.dumps({"items": [{"id": "VID123", "status": self.processing, "processingDetails": {}}]}).encode()
        if "/videos?" in url:
            return 200, {}, json.dumps({"items": self.videos}).encode()
        if "channels?" in url:
            return 200, {}, b'{"items": [{"id": "UC1", "snippet": {"title": "Asho History"}, "contentDetails": {"relatedPlaylists": {"uploads": "UU1"}}}]}'
        return 404, {}, b'{"error": {"message": "unexpected"}}'


def _signed_in():
    yt.token_file().parent.mkdir(parents=True, exist_ok=True)
    yt.token_file().write_text(json.dumps({"access_token": "tok", "refresh_token": "r", "expires_at": 9e12, "scope": " ".join(yt.SCOPES)}))


def test_publish_uploads_sets_thumbnail_and_playlist(studio, monkeypatch):
    ep = _episode(studio)
    fake = FakeGoogle()
    monkeypatch.setattr(yt, "http", fake)
    monkeypatch.setattr(yt, "CHUNK", 256 * 1024)  # two chunks → one 308 resume
    _signed_in()
    seen = []
    monkeypatch.setattr(yt, "POLL_INTERVAL", 0)
    res = yt.publish(ep, when="2030-01-06T20:00Z", root=studio, log=lambda m: None, progress=seen.append, preflight=False)
    assert res["url"] == "https://youtu.be/VID123" and res["playlist_id"] == "PL999" and res["warnings"] == []
    assert res["processing"]["state"] == "ready"
    init = next(c for c in fake.calls if "upload/youtube/v3/videos" in c[1])
    assert "uploadType=resumable" in init[1] and "notifySubscribers=true" in init[1] and "part=snippet%2Cstatus" in init[1]
    body = json.loads(init[3])
    sn, st = body["snippet"], body["status"]
    assert sn["categoryId"] == "27" and sn["defaultLanguage"] == "en" and sn["defaultAudioLanguage"] == "en"
    assert sn["title"].startswith("What Christmas") and "calm history" in sn["tags"]
    assert st == {"privacyStatus": "private", "publishAt": "2030-01-06T20:00:00Z", "selfDeclaredMadeForKids": False,
                  "containsSyntheticMedia": False, "embeddable": True, "license": "youtube"}
    assert body["paidProductPlacementDetails"] == {"hasPaidProductPlacement": False} and "paidProductPlacementDetails" in init[1]
    assert init[2]["Authorization"] == "Bearer tok" and init[2]["X-Upload-Content-Length"] == str(300 * 1024)
    assert seen[-1] == 1.0 and len(seen) >= 2
    th = next(c for c in fake.calls if "thumbnails/set" in c[1])
    assert "videoId=VID123" in th[1] and th[2]["Content-Type"] == "image/jpeg" and len(th[3]) < 2 * 1024 * 1024
    item = json.loads(next(c for c in fake.calls if "/playlistItems?" in c[1] and c[0] == "POST")[3])
    assert item["snippet"] == {"playlistId": "PL999", "resourceId": {"kind": "youtube#video", "videoId": "VID123"}}
    pl = pls.load("calm-medieval-life", studio)
    assert pl["youtube_playlist_id"] == "PL999"
    e0 = pl["episodes"][0]
    assert e0["status"] == "published" and e0["url"] == "https://youtu.be/VID123" and e0["publish_at"] == "2030-01-06T20:00:00Z"
    assert json.loads((ep / "youtube-upload.json").read_text())["video_id"] == "VID123"
    # a second episode reuses the playlist and takes the NEXT free slot
    ep2 = studio / "videos" / "medieval-winter-nights-en"
    shutil.copytree(ep, ep2)
    (ep2 / "youtube-upload.json").unlink()
    m = yt.gather(ep2, root=studio, now=dt.datetime(2030, 1, 6, 9, 0, tzinfo=UTC))
    assert m["publish_at"] == "2030-01-07T20:00:00Z"                                    # Sunday 6 Jan is taken → Monday
    yt.publish(ep2, root=studio, log=lambda m: None, overrides={"publish_at": m["publish_at"], "title": "Winter Nights | Calm History for Bedtime"},
               preflight=False)
    assert fake.playlists == 1


def test_publish_refuses_invalid_and_needs_login(studio, monkeypatch):
    ep = _episode(studio)
    monkeypatch.setattr(yt, "http", FakeGoogle())
    # a too-long title no longer blocks: it is trimmed to YouTube's limit, and the run goes on to the sign-in check
    with pytest.raises(yt.YouTubeError, match="not signed in"):
        yt.publish(ep, root=studio, overrides={"title": "x" * 120}, log=lambda m: None)
    with pytest.raises(yt.YouTubeError, match="not signed in"):
        yt.publish(ep, when="2030-01-06T20:00Z", root=studio, log=lambda m: None, preflight=False)


def test_token_refresh_and_whoami(monkeypatch, tmp_path):
    cs = tmp_path / "client_secret.json"
    cs.write_text(json.dumps({"installed": {"client_id": "cid", "client_secret": "sec", "token_uri": "https://oauth2.googleapis.com/token"}}))
    yt.secret_file().parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(cs, yt.secret_file())
    yt.token_file().write_text(json.dumps({"access_token": "old", "refresh_token": "r1", "expires_at": 0}))
    calls = []

    def fake(method, url, headers=None, data=None, timeout=300):
        calls.append((url, data))
        if "oauth2" in url:
            return 200, {}, b'{"access_token": "new", "expires_in": 3600}'
        return FakeGoogle()(method, url, headers, data)
    monkeypatch.setattr(yt, "http", fake)
    assert yt.whoami()["title"] == "Asho History"
    assert b"grant_type=refresh_token" in calls[0][1]
    tok = json.loads(yt.token_file().read_text())
    assert tok["access_token"] == "new" and tok["refresh_token"] == "r1"
    assert str(yt.token_file()).startswith(str(yt.config_dir())) and ROOT not in yt.token_file().parents
    url = yt.auth_url(yt._client(), "http://127.0.0.1:5000", "st", "ch")
    assert "code_challenge=ch" in url and "youtube.upload" in url and "access_type=offline" in url
    assert yt.logout() is True and not yt.token_file().exists()


# ------------------------------------------------------------------ Studio back end
def test_live_publish_backend(studio, monkeypatch):
    from khordegir import live_publish as lp
    ep = _episode(studio)

    class App:
        pdir = ep
    doc = lp.playlists_doc(App)
    assert doc["playlists"][0]["episodes"][0]["current"] and doc["playlists"][0]["episodes"][0]["render"]
    doc = lp.playlists_action(App, {"action": "move", "playlist": "calm-medieval-life", "episode": "medieval-christmas-en", "to": "down"})
    assert doc["playlists"][0]["episodes"][1]["slug"] == "medieval-christmas-en"
    pv = lp.preview(App)["meta"]
    assert pv["limits"]["title"] == 100 and "dry run" in pv["text"]
    assert lp.thumb_file(App).name == "thumbnail.jpg"
    r = lp.publish(App, {"mode": "dry", "overrides": {"title": "x" * 101}})
    assert any("max 100" in e for e in r["meta"]["checks"]["errors"])
    assert lp.youtube_status()["signed_in"] is False
