"""Analytics dashboard fixes from the first live run: one window for every number (best posting slot used lifetime
views next to 28-day totals), the ranking only once its own threshold is met, an empty countries section explained,
playlist counts from the playlist's real items on YouTube ("0 published" for a playlist that has videos), and the date
range on every section. Google is mocked (``youtube.http``)."""
from __future__ import annotations

import datetime as dt
import json
import shutil
import time
import urllib.parse
from pathlib import Path

import pytest
import yaml

from khordegir import youtube as yt
from khordegir import youtube_analytics as ya

ROOT = Path(__file__).resolve().parents[1]
END = dt.date(2026, 12, 20)
CLIENT = {"installed": {"client_id": "1-a.apps.googleusercontent.com", "client_secret": "s", "project_id": "p",
                        "token_uri": "https://oauth2.googleapis.com/token"}}
PL_TITLE = "Calm Medieval Life | History for Bedtime"


def _rows(cols, rows):
    return {"columnHeaders": [{"name": c} for c in cols], "rows": rows}


def _vid(id_, title, published, lifetime):
    return {"id": id_, "snippet": {"title": title, "publishedAt": published},
            "status": {"privacyStatus": "public", "publishAt": "", "uploadStatus": "processed"},
            "contentDetails": {"duration": "PT12M"}, "statistics": {"viewCount": str(lifetime)}}


class Google:
    def __init__(self, videos, video_rows, countries=None, playlists=None, items=None):
        self.videos, self.video_rows = videos, video_rows
        self.countries = countries if countries is not None else [["US", 10, 1]]
        self.playlists = playlists or []
        self.items = items or {}
        self.calls = []

    def __call__(self, method, url, headers=None, data=None, timeout=300):
        self.calls.append(url)
        q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        if "channels?" in url:
            return 200, {}, json.dumps({"items": [{"id": "UC1", "snippet": {"title": "Mazda Podcast"}, "statistics": {"subscriberCount": "12"},
                                                   "contentDetails": {"relatedPlaylists": {"uploads": "UU1"}}}]}).encode()
        if "/playlistItems?" in url:
            pid = q["playlistId"][0]
            if pid == "UU1":
                return 200, {}, json.dumps({"items": [{"contentDetails": {"videoId": v["id"]}} for v in self.videos]}).encode()
            return 200, {}, json.dumps({"items": [{"contentDetails": {"videoId": v}, "status": {"privacyStatus": p}}
                                                  for v, p in self.items.get(pid, [])]}).encode()
        if "/playlists?" in url:
            return 200, {}, json.dumps({"items": [{"id": i, "snippet": {"title": t}, "contentDetails": {"itemCount": n}}
                                                  for i, t, n in self.playlists]}).encode()
        if "/videos?" in url:
            return 200, {}, json.dumps({"items": self.videos}).encode()
        if url.startswith(yt.ANALYTICS):
            dim = (q.get("dimensions") or [""])[0]
            if dim == "day":
                return 200, {}, json.dumps(_rows(["day", "views", "estimatedMinutesWatched", "averageViewDuration", "subscribersGained", "subscribersLost"],
                                                 [[(END - dt.timedelta(days=i)).isoformat(), 1 if i < 16 else 0, 3, 180, 0, 0] for i in range(56)])).encode()
            if dim == "video":
                return 200, {}, json.dumps(_rows(["video", "views", "estimatedMinutesWatched", "averageViewDuration", "averageViewPercentage", "subscribersGained"],
                                                 [[v, n, n * 3, 180, 30.0, 0] for v, n in self.video_rows])).encode()
            if dim == "country":
                return 200, {}, json.dumps(_rows(["country", "views", "estimatedMinutesWatched"], self.countries)
                                           if self.countries else {"columnHeaders": [{"name": "country"}]}).encode()
            if dim == "insightTrafficSourceType":
                return 200, {}, json.dumps(_rows(["insightTrafficSourceType", "views", "estimatedMinutesWatched"], [["YT_SEARCH", 16, 1]])).encode()
            return 200, {}, json.dumps({"columnHeaders": [], "rows": []}).encode()
        return 404, {}, b"{}"


@pytest.fixture
def studio(tmp_path, monkeypatch):
    shutil.copy(ROOT / "channel.yaml", tmp_path / "channel.yaml")
    (tmp_path / "playlists").mkdir()
    shutil.copy(ROOT / "playlists" / "calm-medieval-life.yaml", tmp_path / "playlists")
    # freeze: nothing published yet, whatever the real playlist says by now (a deliberate reset needs force)
    from khordegir import playlists as pls
    pl = pls.load("calm-medieval-life", tmp_path)
    for e in pl["episodes"]:
        if e["status"] == "published":
            e.update(status="scripted", url="")
            for k in ("video_id", "published_at", "youtube_title"):
                e.pop(k, None)
    pls.save(pl, tmp_path, force=True)
    (tmp_path / "videos").mkdir()
    monkeypatch.setenv("KHORDEGIR_ROOT", str(tmp_path))
    yt._write_private(yt.secret_file(), CLIENT)
    yt._write_private(yt.token_file(), {"access_token": "t", "refresh_token": "r", "expires_at": 9e12,
                                        "scope": " ".join(yt.SCOPES), "obtained_at": time.time()})
    return tmp_path


# the live run: 16 views in 28 days, older videos with 175 / 79 / 51 lifetime views, 1–2 videos per slot
LIVE = [_vid("A", "Old one", "2026-10-05T20:00:00Z", 175), _vid("B", "Two", "2026-10-07T20:00:00Z", 79),
        _vid("C", "Three", "2026-10-12T20:00:00Z", 51), _vid("D", "Four", "2026-11-30T20:00:00Z", 30)]


def test_best_slot_uses_the_same_window_and_waits_for_enough_data(studio, monkeypatch):
    monkeypatch.setattr(yt, "http", Google(LIVE, [("A", 9), ("D", 7)]))
    rep = ya.report(28, root=studio, today=END)
    assert rep["totals"]["current"]["views"] == 16
    bs = rep["best_slot"]
    # Mon 20:00 UTC has A, C, D (3 videos), Wed 20:00 UTC has B only → one qualifying slot, the ranking needs two
    assert bs["enough_data"] is False and bs["slots"] == [] and bs["weekdays"] == []
    assert "last 28 days" in bs["metric"] and bs["range"]["label"] == "Nov 23 – Dec 20, 2026"
    ins = " ".join(rep["insights"])
    assert "Not enough published videos" in ins and "2+ videos" in ins and "Best posting slot so far" not in ins
    assert "need more data" in ya.format_text(rep)
    # no lifetime numbers anywhere in the slot maths
    all_views = {v for v in (175, 79, 51, 30)}
    assert not any(x["avg_views"] in all_views for x in bs["slots"] + bs["weekdays"])


def test_best_slot_ranks_window_views_once_two_slots_have_two_videos(studio):
    videos = [{"id": i, "privacy": "public", "published_at": p, "views": life} for i, p, life in
              [("A", "2026-12-07T20:00:00Z", 175), ("B", "2026-12-14T20:00:00Z", 79),     # Mon 20:00 ×2
               ("C", "2026-12-09T20:00:00Z", 51), ("D", "2026-12-16T20:00:00Z", 30),      # Wed 20:00 ×2
               ("E", "2026-12-11T20:00:00Z", 999)]]                                        # Fri 20:00 ×1 → not ranked
    per = {"A": {"views": 4.0}, "B": {"views": 2.0}, "C": {"views": 8.0}, "E": {"views": 50.0}}   # D: 0 in the window
    w = {"days": 28, "start": "2026-11-23", "end": "2026-12-20", "label": "Nov 23 – Dec 20, 2026"}
    bs = ya.best_slot(videos, per, w)
    assert bs["enough_data"] and [s["slot"] for s in bs["slots"]] == ["Wed 20:00 UTC", "Mon 20:00 UTC"]
    assert bs["slots"][0]["avg_views"] == 4.0 and bs["slots"][1]["avg_views"] == 3.0      # window views, D counted as 0
    assert all(s["videos"] >= ya.MIN_PER_SLOT for s in bs["slots"]) and "Fri" not in json.dumps(bs["slots"])
    assert [d["weekday"] for d in bs["weekdays"]] == ["Wednesday", "Monday"]


def test_countries_empty_is_explained(studio, monkeypatch):
    monkeypatch.setattr(yt, "http", Google(LIVE, [("A", 9), ("D", 7)], countries=[]))
    rep = ya.report(28, root=studio, today=END)
    assert rep["countries"] == [] and rep["countries_note"] == "Not enough views yet to show countries"
    assert "Not enough views yet to show countries" in ya.format_text(rep)
    assert not any("Top country" in x for x in rep["insights"])


def test_playlist_counts_come_from_its_real_items(studio, monkeypatch):
    """The yaml has no youtube_playlist_id yet: the channel's playlist with the same title is used, and its items count."""
    g = Google(LIVE, [("A", 9), ("D", 7)], playlists=[("PLreal", PL_TITLE.upper(), 3), ("PLother", "Other", 0)],
               items={"PLreal": [("A", "public"), ("B", "public"), ("Z", "private")]})
    monkeypatch.setattr(yt, "http", g)
    rep = ya.report(28, root=studio, today=END)
    p = next(x for x in rep["playlists"] if x["slug"] == "calm-medieval-life")
    assert p["youtube_playlist_id"] == "PLreal" and p["matched_by"] == "title" and p["checked_on_youtube"]
    assert p["videos"] == 3 and p["episodes_published"] == 2 and not p["empty"] and p["views"] == 9
    assert "2 published" in ya.format_text(rep)
    # an empty playlist (on YouTube and locally) says "no videos yet"
    monkeypatch.setattr(yt, "http", Google(LIVE, [("A", 9)], playlists=[("PLreal", PL_TITLE, 0)]))
    rep = ya.report(28, refresh=True, root=studio, today=END)
    p = rep["playlists"][0]
    assert p["empty"] and p["videos"] == 0 and "no videos yet" in ya.format_text(rep)
    # an explicit youtube_playlist_id wins over the title match
    f = studio / "playlists" / "calm-medieval-life.yaml"
    d = yaml.safe_load(f.read_text())
    d["youtube_playlist_id"] = "PLexplicit"
    f.write_text(yaml.safe_dump(d, allow_unicode=True))
    monkeypatch.setattr(yt, "http", Google(LIVE, [("A", 9)], playlists=[("PLreal", PL_TITLE, 0)], items={"PLexplicit": [("D", "public")]}))
    p = ya.report(28, refresh=True, root=studio, today=END)["playlists"][0]
    assert p["youtube_playlist_id"] == "PLexplicit" and p["matched_by"] == "id" and p["episodes_published"] == 1


def test_every_section_has_its_date_range(studio, monkeypatch):
    assert ya.range_label("2026-11-23", "2026-12-20") == "Nov 23 – Dec 20, 2026"
    assert ya.range_label("2025-12-21", "2026-01-03") == "Dec 21, 2025 – Jan 3, 2026"
    monkeypatch.setattr(yt, "http", Google(LIVE, [("A", 9), ("D", 7)]))
    rep = ya.report(7, root=studio, today=END)
    assert rep["range"] == {"days": 7, "start": "2026-12-14", "end": "2026-12-20", "label": "Dec 14 – Dec 20, 2026"}
    txt = ya.format_text(rep)
    for sec in ("Videos", "Traffic sources", "Top countries", "Playlists", "Best posting slot", "Insights"):
        assert f"{sec} · Dec 14 – Dec 20, 2026" in txt, sec
    r = ya.retention("A", refresh=True, duration=720, title="Old one", today=END)
    assert r["range"]["label"] == "Dec 20, 2025 – Dec 20, 2026" and "Dec 20, 2025" in ya.format_retention(r)
    js = (ROOT / "khordegir" / "live_ui" / "studio.js").read_text(encoding="utf-8")
    for sec in ("Totals", "Insights", "Videos", "Traffic sources", "Top countries", "Playlists", "Best posting slot"):
        assert f'H("{sec}")' in js, sec                                 # the dialog draws every header with the range
    assert "no videos yet" in js and "Need more data" in js and "countries_note" in js
