"""Episode status only moves forward and published links are never lost (khordegir/episode_status.py, playlists.py,
docs/episode-status.md).

The bug (2026-12-25): "When I publish a video and ask Hark to write new episodes, it overwrites all of them as
'scripted' and removes the links of the published videos." These tests pin the fix: the forward-only merge, the
byte-for-byte writer, the upload-receipt evidence, the Studio-update snapshot, and the regression "publish ep 1, then add
ep 7 from an older copy of the playlist"."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from khordegir import episode_status as est
from khordegir import playlists as pls
from khordegir.cli import main

ROOT = Path(__file__).resolve().parents[1]

HEADER = "# Playlist · Test Series — series plan: playlists/test-series.md\n# Edit with `python3 -m khordegir playlist …`\n"
YAML = HEADER + """title: Test Series
description: 'A long description that a full YAML dump would reflow differently from how it was written by hand, which is
  exactly what turned a one-line status change into a whole-file change.'
tags:
- history
youtube_playlist_id: ''
privacy: public
episodes:
""" + "".join(f"""- slug: ep{n}-en
  title: Episode {n}
  status: {'scripted' if n <= 6 else 'planned'}
  url: ''
""" for n in range(1, 8))

MD = """# Test series

## Episodes

<!-- episode-status:begin -->
<!-- episode-status:end -->

## Notes
Hand-written notes stay as they are.
"""


@pytest.fixture
def studio(tmp_path, monkeypatch):
    (tmp_path / "playlists").mkdir()
    (tmp_path / "videos").mkdir()
    (tmp_path / "playlists" / "test-series.yaml").write_text(YAML, encoding="utf-8")
    (tmp_path / "playlists" / "test-series.md").write_text(MD, encoding="utf-8")
    monkeypatch.setenv("KHORDEGIR_ROOT", str(tmp_path))
    return tmp_path


def _file(studio: Path) -> str:
    return (studio / "playlists" / "test-series.yaml").read_text(encoding="utf-8")


def _ep(studio: Path, slug: str) -> dict:
    return next(e for e in pls.load("test-series", studio, receipts=False)["episodes"] if e["slug"] == slug)


# ------------------------------------------------------------------ the merge rules (unit)
def test_rank_order():
    assert est.RANK == ("planned", "scripted", "recorded", "exported", "published") == pls.STATUSES
    assert est.rank("published") > est.rank("exported") > est.rank("recorded") > est.rank("scripted") > est.rank("planned")


def test_merge_episode_never_downgrades_or_drops_a_link():
    old = {"slug": "a", "title": "A", "status": "published", "url": "https://youtu.be/AAAAAAAAAAA", "video_id": "AAAAAAAAAAA",
           "published_at": "2026-12-23"}
    stale = {"slug": "a", "title": "A (new title)", "status": "scripted", "url": ""}
    m, warn = est.merge_episode(old, stale)
    assert m["status"] == "published" and m["url"] == old["url"] and m["video_id"] == "AAAAAAAAAAA"
    assert m["published_at"] == "2026-12-23" and m["title"] == "A (new title)"       # other fields still update
    assert any("move it back" in w for w in warn) and any("clear it" in w for w in warn)
    m, warn = est.merge_episode(old, {**old, "url": "https://youtu.be/BBBBBBBBBBB"})
    assert m["url"] == old["url"] and any("replace" in w for w in warn)              # a published link is never replaced
    m, _ = est.merge_episode(old, {**stale, "status": "scripted"}, force=True)       # deliberate fix
    assert m["status"] == "scripted" and m["url"] == ""
    m, warn = est.merge_episode({"slug": "b", "status": "scripted", "url": ""}, {"slug": "b", "status": "recorded", "url": ""})
    assert m["status"] == "recorded" and warn == []                                  # forward is fine


def test_merge_playlist_keeps_forgotten_episodes_and_playlist_id():
    old = {"slug": "s", "youtube_playlist_id": "PL1", "episodes": [
        {"slug": "a", "status": "published", "url": "u"}, {"slug": "b", "status": "scripted", "url": ""},
        {"slug": "c", "status": "planned", "url": ""}]}
    new = {"slug": "s", "youtube_playlist_id": "", "episodes": [{"slug": "b", "status": "recorded", "url": ""},
                                                                {"slug": "d", "status": "scripted", "url": ""}]}
    m, warn = est.merge_playlist(old, new)
    assert [e["slug"] for e in m["episodes"]] == ["a", "b", "c", "d"] and m["youtube_playlist_id"] == "PL1"
    assert m["episodes"][0]["status"] == "published" and m["episodes"][1]["status"] == "recorded"
    m, _ = est.merge_playlist(old, new, removed=("c",))
    assert [e["slug"] for e in m["episodes"]] == ["a", "b", "d"]
    m, _ = est.merge_playlist(old, new, only_valuable=True)                           # an update may drop a planned one
    assert [e["slug"] for e in m["episodes"]] == ["a", "b", "d"]
    assert est.problems(old, new) == ["a: dropped from the list (it was 'published', u)", "youtube_playlist_id removed (was PL1)"]


# ------------------------------------------------------------------ the writer: one episode changes, nothing else
def test_set_status_touches_only_that_episode_byte_for_byte(studio):
    before = _file(studio).split("\n")
    pls.set_status("test-series", "ep1-en", "published", "https://youtu.be/AAAAAAAAAAA", studio, video_id="AAAAAAAAAAA")
    after = _file(studio).split("\n")
    assert after[:2] == before[:2]                                                   # the hand-written header is kept
    import difflib
    diff = [d for d in difflib.unified_diff(before, after, lineterm="", n=0) if d[:1] in "+-" and d[:3] not in ("+++", "---")]
    assert diff == ["-  status: scripted", "-  url: ''", "+  status: published", "+  url: https://youtu.be/AAAAAAAAAAA",
                    "+  video_id: AAAAAAAAAAA", f"+  published_at: '{est.today()}'"]
    i = before.index("- slug: ep1-en")
    assert after[:i + 2] == before[:i + 2] and after[i + 6:] == before[i + 4:]       # everything else byte for byte
    # the description keeps its own line breaks (a full dump would have reflowed it)
    assert "exactly what turned a one-line status change into a whole-file change.'" in _file(studio)


def test_downgrade_and_link_replacement_are_refused(studio):
    pls.set_status("test-series", "ep1-en", "published", "https://youtu.be/AAAAAAAAAAA", studio)
    with pytest.raises(pls.DowngradeRefused):
        pls.set_status("test-series", "ep1-en", "scripted", root=studio)
    with pytest.raises(pls.DowngradeRefused):
        pls.set_status("test-series", "ep1-en", "published", "https://youtu.be/BBBBBBBBBBB", studio)
    with pytest.raises(pls.DowngradeRefused):
        pls.remove("test-series", "ep1-en", studio)
    assert _ep(studio, "ep1-en")["url"] == "https://youtu.be/AAAAAAAAAAA"
    pls.set_status("test-series", "ep1-en", "published", "https://youtu.be/BBBBBBBBBBB", studio, force=True)
    assert _ep(studio, "ep1-en")["url"] == "https://youtu.be/BBBBBBBBBBB"
    pls.set_status("test-series", "ep1-en", "recorded", root=studio, force=True)       # deliberate fix
    assert _ep(studio, "ep1-en")["status"] == "recorded"


def test_auto_status_forward_only_and_exported(studio):
    ep = studio / "videos" / "ep2-en"
    ep.mkdir()
    assert pls.auto_status(ep, "exported") == ["test-series"]
    assert pls.auto_status(ep, "recorded") == []
    assert _ep(studio, "ep2-en")["status"] == "exported"
    other = studio / "elsewhere" / "ep3-en"                                          # same name, not this studio's folder
    other.mkdir(parents=True)
    assert pls.auto_status(other, "published", "https://youtu.be/x", studio) == []


# ------------------------------------------------------------------ THE regression: publish ep 1, then add ep 7
def test_publish_ep1_then_add_ep7_from_an_older_copy_keeps_ep1_published(studio):
    stale = pls.load("test-series", studio)                                          # an AI's copy, read BEFORE the publish
    pls.set_status("test-series", "ep1-en", "published", "https://youtu.be/AAAAAAAAAAA", studio, video_id="AAAAAAAAAAA",
                   publish_at="Mon 2026-12-28 11:30 PM (UTC+03:30)")
    # the AI writes "new episodes" from its stale copy: every episode as it remembers it (ep 1 still scripted, no link)
    for e in stale["episodes"]:
        if e["slug"] == "ep7-en":
            e["status"] = "scripted"
    stale["episodes"].append({"slug": "ep8-en", "title": "Episode 8", "status": "planned", "url": ""})
    pls.save(stale, studio)
    pl = pls.load("test-series", studio, receipts=False)
    e1 = pl["episodes"][0]
    assert e1["status"] == "published" and e1["url"] == "https://youtu.be/AAAAAAAAAAA" and e1["video_id"] == "AAAAAAAAAAA"
    assert e1["publish_at"] == "Mon 2026-12-28 11:30 PM (UTC+03:30)"
    assert _ep(studio, "ep7-en")["status"] == "scripted" and _ep(studio, "ep8-en")["status"] == "planned"
    assert any("ep1-en" in w for w in pls.LAST_WARNINGS)
    # the same through the CLI: adding ep 7 as the instructions say leaves ep 1 alone
    assert main(["playlist", "--root", str(studio), "status", "test-series", "ep7-en", "recorded"]) == 0
    assert _ep(studio, "ep1-en")["url"] == "https://youtu.be/AAAAAAAAAAA"
    assert main(["playlist", "--root", str(studio), "status", "test-series", "ep1-en", "scripted"]) == 1   # refused


def test_receipt_heals_a_yaml_overwritten_from_git(studio):
    """The YAML was replaced by an older copy (e.g. an update): the upload receipt still shows ep 1 as published, and
    `playlist sync` writes it back."""
    d = studio / "videos" / "ep1-en"
    d.mkdir()
    (d / "youtube-upload.json").write_text(json.dumps({"video_id": "AAAAAAAAAAA", "url": "https://youtu.be/AAAAAAAAAAA",
                                                       "publish_at": "Mon 2026-12-28 11:30 PM (UTC+03:30)",
                                                       "uploaded_at": "2026-12-25T10:00:00Z", "complete": True}))
    assert _ep(studio, "ep1-en")["status"] == "scripted"                             # the raw file is stale
    e1 = pls.load("test-series", studio)["episodes"][0]                              # every reader sees the truth
    assert e1["status"] == "published" and e1["url"] == "https://youtu.be/AAAAAAAAAAA" and e1["published_at"] == "2026-12-25"
    assert main(["playlist", "--root", str(studio), "sync"]) == 0
    assert _ep(studio, "ep1-en")["status"] == "published" and "https://youtu.be/AAAAAAAAAAA" in _file(studio)
    # the generated table in the series plan follows, the hand-written notes stay
    md = (studio / "playlists" / "test-series.md").read_text(encoding="utf-8")
    assert "| 1 | Episode 1 | `ep1-en` | **published 2026-12-25** |" in md and "https://youtu.be/AAAAAAAAAAA" in md
    assert "Hand-written notes stay as they are." in md and md.count("episode-status:begin") == 1


def test_snapshot_restore_after_an_update(studio):
    pls.set_status("test-series", "ep1-en", "published", "https://youtu.be/AAAAAAAAAAA", studio)
    snap = pls.snapshot(studio)
    # an update brings an older copy of the playlist (ep 1 scripted again) with one new planned episode
    (studio / "playlists" / "test-series.yaml").write_text(YAML + "- slug: ep9-en\n  title: Episode 9\n  status: planned\n  url: ''\n",
                                                           encoding="utf-8")
    back = pls.restore(snap, studio)
    assert back == ["test-series/ep1-en"]
    assert _ep(studio, "ep1-en")["status"] == "published" and _ep(studio, "ep1-en")["url"] == "https://youtu.be/AAAAAAAAAAA"
    assert _ep(studio, "ep9-en")["status"] == "planned"                             # the update's new work stays


# ------------------------------------------------------------------ the guard before a commit
def _git(cwd, *a):
    r = subprocess.run(["git", *a], cwd=str(cwd), capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout


def test_check_against_head_finds_downgrades(studio, monkeypatch):
    for k, v in {"GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@x", "GIT_COMMITTER_NAME": "T", "GIT_COMMITTER_EMAIL": "t@x"}.items():
        monkeypatch.setenv(k, v)
    _git(studio, "init", "-q", "-b", "master")
    pls.set_status("test-series", "ep1-en", "published", "https://youtu.be/AAAAAAAAAAA", studio)
    _git(studio, "add", "-A")
    _git(studio, "commit", "-qm", "ep1 published")
    assert pls.check(studio) == []
    (studio / "playlists" / "test-series.yaml").write_text(YAML, encoding="utf-8")   # a hand rewrite from an old copy
    bad = pls.check(studio)
    assert "test-series: ep1-en: status moved back published → scripted" in bad
    assert any("url removed" in b for b in bad)
    assert main(["playlist", "--root", str(studio), "check"]) == 1


# ------------------------------------------------------------------ a Studio update with a clashing stash
def test_self_update_never_loses_a_published_link(tmp_path, monkeypatch):
    from khordegir import selfupdate as su
    for k, v in {"GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@x", "GIT_COMMITTER_NAME": "T", "GIT_COMMITTER_EMAIL": "t@x"}.items():
        monkeypatch.setenv(k, v)
    monkeypatch.delenv("KHORDEGIR_REPO", raising=False)
    origin = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "master", str(origin)], check=True)
    dev = tmp_path / "dev"
    subprocess.run(["git", "clone", "-q", str(origin), str(dev)], check=True, capture_output=True)
    _git(dev, "checkout", "-qb", "master")
    pl_rel = Path("khordegir-studio") / "playlists" / "test-series.yaml"
    (dev / pl_rel).parent.mkdir(parents=True)
    (dev / pl_rel).write_text(YAML, encoding="utf-8")
    (dev / "khordegir-studio" / "videos").mkdir()
    (dev / "khordegir-studio" / "videos" / ".keep").write_text("")
    _git(dev, "add", "-A")
    _git(dev, "commit", "-qm", "series")
    _git(dev, "push", "-q", "origin", "master")
    user = tmp_path / "user"
    subprocess.run(["git", "clone", "-q", str(origin), str(user)], check=True, capture_output=True)
    ustudio = user / "khordegir-studio"
    monkeypatch.setenv("KHORDEGIR_ROOT", str(ustudio))
    # the owner publishes ep 1 at home (old Studio: the whole file rewritten, header and description reflowed)
    txt = YAML.replace("  status: scripted\n  url: ''\n", "  status: published\n  url: https://youtu.be/AAAAAAAAAAA\n", 1)
    (user / pl_rel).write_text("# Playlist · Test Series — rewritten header\n" + txt.split("\n", 2)[2], encoding="utf-8")
    # meanwhile the AI adds ep 7 from its own copy and rewrites the header too → the owner's stash will clash
    up = YAML.replace("- slug: ep7-en\n  title: Episode 7\n  status: planned", "- slug: ep7-en\n  title: Episode 7\n  status: scripted")
    (dev / pl_rel).write_text("# Playlist · Test Series — AI header\n" + up.split("\n", 2)[2], encoding="utf-8")
    _git(dev, "commit", "-qam", "Ep 7 scripted")
    _git(dev, "push", "-q", "origin", "master")
    logs = []
    res = su.update(root=user, log=logs.append, runner=lambda *a, **k: None)
    assert res["updated"]
    pl = pls.load("test-series", ustudio, receipts=False)
    e = {x["slug"]: x for x in pl["episodes"]}
    assert e["ep1-en"]["status"] == "published" and e["ep1-en"]["url"] == "https://youtu.be/AAAAAAAAAAA"
    assert e["ep7-en"]["status"] == "scripted"                                      # the update's work is there too
