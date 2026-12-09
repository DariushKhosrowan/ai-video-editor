"""Creator Quest motivation layer: XP/levels, weekly streak with grace, quests, loot, achievements from real stats,
YouTube OAuth/Data/Analytics client (mocked HTTP), CSV import, and the /creator HTTP routes (standalone + live.py)."""
import json
import os
import random
import stat
import threading
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path

import pytest

from khordegir import creator_quest as cq
from khordegir.creator_api import CreatorHub, handle_creator, make_server, set_hub
from khordegir.youtube_stats import (ANALYTICS_API, DATA_API, REVOKE_URL, SCOPES, TOKEN_URL, YouTubeStats,
                                     load_client_config, parse_studio_csv)

_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
ROOT = Path(__file__).resolve().parents[1]
TODAY = date(2026, 12, 9)  # a Wednesday; Persian week (Sat start) began 2026-12-05


def ctx(today=TODAY, now=None, seed=1, snap=None):
    now = now if now is not None else 1_800_000_000.0
    return cq.Ctx(today=today, now=now, rng=random.Random(seed), snapshot=snap)


# ------------------------------------------------------------------ XP / levels
def test_level_curve():
    assert cq.level_info(0)["level"] == 1 and cq.level_info(99)["level"] == 1
    l2 = cq.level_info(100)
    assert l2["level"] == 2 and l2["into"] == 0 and l2["need"] == 135
    assert cq.level_info(234)["level"] == 2 and cq.level_info(235)["level"] == 3
    assert cq.level_info(10 ** 7)["name_en"] == "Legend"
    assert cq.level_info(-5)["xp"] == 0


def test_task_xp_once_per_key_and_clamped():
    st, c = cq.default_state(), ctx()
    e1 = cq.apply_action(st, {"type": "task", "video": "v", "key": "topic:0", "xp": 999}, c)
    assert any(e["type"] == "xp" and e["reason"] == "task" and e["amount"] == 60 for e in e1)
    xp = st["xp"]
    e2 = cq.apply_action(st, {"type": "task", "video": "v", "key": "topic:0", "xp": 10}, c)
    assert st["xp"] == xp and not any(e["type"] == "xp" for e in e2)   # un-tick / re-tick never farms XP


def test_levelup_effect():
    st, c = cq.default_state(), ctx()
    st["xp"] = 95
    eff = cq.apply_action(st, {"type": "task", "video": "v", "key": "a:1", "xp": 10}, c)
    assert any(e["type"] == "levelup" and e["level"] == 2 for e in eff)


# ------------------------------------------------------------------ streak with grace
def wk(n):  # a Wednesday n weeks before TODAY
    return (TODAY - timedelta(days=7 * n)).isoformat()


def test_streak_counts_weeks_and_current_week_is_pending():
    s = cq.compute_streak([wk(3), wk(2), wk(1)], TODAY)
    assert s["current"] == 3 and not s["this_week_done"]              # this week still open: not broken
    assert s["weeks"][-1]["status"] == "pending" and s["days_left"] == 2
    s = cq.compute_streak([wk(3), wk(2), wk(1), wk(0)], TODAY)
    assert s["current"] == 4 and s["this_week_done"]


def test_streak_freeze_covers_one_missed_week_then_resets():
    s = cq.compute_streak([wk(4), wk(3), wk(1)], TODAY)                 # week 2 missed → freeze used
    assert s["current"] == 3 and s["freezes"] == 0 and len(s["frozen"]) == 1
    assert [w["status"] for w in s["weeks"][-5:]] == ["done", "done", "frozen", "done", "pending"]
    s = cq.compute_streak([wk(5), wk(3), wk(2)], TODAY, initial_freezes=1)
    assert s["current"] == 0 and s["best"] == 3                           # freeze used for wk4; wk1 missed too → reset
    assert s["broke_at"] == cq.week_id(wk(1))
    assert cq.compute_streak([wk(6), wk(5), wk(1)], TODAY)["current"] == 1   # two missed weeks: reset, no shame, best kept
    assert cq.compute_streak([wk(6), wk(5), wk(1)], TODAY)["best"] == 2


def test_streak_earns_freezes_capped():
    s = cq.compute_streak([wk(i) for i in range(12, 0, -1)], TODAY, initial_freezes=0)
    assert s["current"] == 12 and s["freezes"] == 2                       # 3 earned (every 4) but capped at 2
    s = cq.compute_streak([wk(i) for i in range(12, 4, -1)] + [wk(3), wk(1)], TODAY, initial_freezes=0)
    assert s["current"] == 10 and len(s["frozen"]) == 2 and s["freezes"] == 0   # weeks 4 and 2 covered by earned freezes


def test_streak_goal_and_week_start():
    assert cq.compute_streak([wk(1), wk(1)], TODAY, goal=2)["current"] == 1
    assert cq.compute_streak([wk(1)], TODAY, goal=2)["current"] == 0
    assert cq.week_id("2026-12-05") == "2026-12-05" and cq.week_id("2026-12-11") == "2026-12-05"   # Sat → Fri
    assert cq.week_id("2026-12-09", start=0) == "2026-12-07"                                        # ISO Monday
    assert cq.compute_streak([], TODAY)["current"] == 0


# ------------------------------------------------------------------ quests + loot + momentum
def test_daily_quests_deterministic_and_only_self_claimable():
    a, b = cq.daily_quests(TODAY), cq.daily_quests(TODAY)
    assert a == b and len(a) == 3 and len({q[0] for q in a}) == 3
    assert any(cq.daily_quests(TODAY + timedelta(days=i)) != a for i in range(1, 5))
    st, c = cq.default_state(), ctx()
    q = next(q for q in a if q[4] == "self")
    eff = cq.apply_action(st, {"type": "quest", "scope": "daily", "id": q[0]}, c)
    assert any(e["type"] == "quest" and e["id"] == q[0] for e in eff) and st["daily_total"] == 1
    with pytest.raises(ValueError):
        cq.apply_action(st, {"type": "quest", "scope": "daily", "id": q[0]}, c)        # no double claim
    with pytest.raises(ValueError):
        cq.apply_action(st, {"type": "quest", "scope": "weekly", "id": "publish"}, c)  # auto quests are verified, not claimed


def test_all_daily_done_says_rest():
    st, c = cq.default_state(), ctx()
    eff = []
    for q in cq.daily_quests(TODAY):
        if q[4] == "self":
            eff += cq.apply_action(st, {"type": "quest", "scope": "daily", "id": q[0]}, c)
    if all(q[4] == "self" for q in cq.daily_quests(TODAY)):
        assert any(e["type"] == "rest" for e in eff)


class _HighRng(random.Random):
    def random(self):  # never under LOOT_CHANCE → only the pity counter drops loot
        return 0.99


def test_loot_pity_and_switch_off():
    st, c = cq.default_state(), cq.Ctx(today=TODAY, now=1.8e9, rng=_HighRng())
    drops = [cq.roll_loot(st, c, []) for _ in range(cq.LOOT_PITY)]
    assert drops[:-1] == [None] * (cq.LOOT_PITY - 1) and drops[-1] is not None
    st["settings"]["surprises"] = False
    assert all(cq.roll_loot(st, c, []) is None for _ in range(10))
    assert cq.roll_loot(st, c, [], guaranteed=True) is not None          # publish chest still opens (cosmetic only)
    for d in [cq.roll_loot(cq.default_state(), ctx(seed=s), [], guaranteed=True) for s in range(40)]:
        assert d["kind"] in ("tip", "theme", "xp") and "price" not in d


def test_publish_momentum_bonus_window():
    st, c = cq.default_state(), ctx()
    eff = cq.apply_action(st, {"type": "publish", "title": "قسمت ۱"}, c)
    kinds = [e["type"] for e in eff]
    assert "publish" in kinds and "momentum" in kinds and "loot" in kinds
    assert any(e["type"] == "achievement" and e["id"] == "first_video" for e in eff)
    assert any(e["type"] == "quest" and e["id"] == "publish" for e in eff)      # weekly publish quest auto-verified
    assert cq.view(st, c)["streak"]["current"] == 1
    later = ctx(now=c.now + 3600)
    eff = cq.apply_action(st, {"type": "start_next"}, later)
    assert any(e["type"] == "momentum_bonus" for e in eff) and st["momentum"] is None
    assert "momentum" in st["achievements"]
    st2 = cq.default_state()
    cq.apply_action(st2, {"type": "publish"}, c)
    eff = cq.apply_action(st2, {"type": "start_next"}, ctx(now=c.now + 49 * 3600))
    assert not any(e["type"] == "momentum_bonus" for e in eff)


def test_settings_validated():
    st, c = cq.default_state(), ctx()
    cq.apply_action(st, {"type": "settings", "settings": {"theme": "royal", "weekly_goal": 99, "sound": 0}}, c)
    assert st["settings"]["theme"] == "gold"            # locked theme can't be selected
    assert st["settings"]["weekly_goal"] == 7 and st["settings"]["sound"] is False
    with pytest.raises(ValueError):
        cq.apply_action(st, {"type": "hack"}, c)


# ------------------------------------------------------------------ real stats → game
def snap(videos, channel=None, period=None):
    return {"source": "youtube", "fetched_at": 1, "channel": channel or {}, "videos": videos, "period": period or {}}


def test_achievements_and_milestones_from_stats():
    s = snap([{"id": "a", "title": "A", "published": wk(3), "views": 900, "avg_view_pct": 55.2, "likes": 40}],
             channel={"subs": 120, "views": 1500, "videos": 3})
    st, c = cq.default_state(), ctx()
    eff = cq.ingest_stats(st, s, c)
    got = {e["id"] for e in eff if e["type"] == "achievement"}
    assert {"views_1k", "subs_100", "retention_50", "connected", "first_video"} <= got
    assert "views_10k" not in got and "subs_1k" not in got
    v = cq.view(st, c)
    ms = {m["metric"]: m for m in v["milestones"]}
    assert ms["subs"]["next"] == 250 and ms["subs"]["prev"] == 100 and ms["views"]["next"] == 2500
    assert ms["videos"]["value"] == 3 and ms["videos"]["next"] == 5
    a10k = next(a for a in v["achievements"] if a["id"] == "views_10k")
    assert a10k["pct"] == 15.0 and not a10k["got"]
    assert not any(e["type"] == "publish" for e in eff)          # back catalog: streak history, no publish rewards
    assert st["uploads"][0]["date"] == wk(3)


def test_beat_48h_average_insight_quest_and_achievement():
    vids = [{"id": f"v{i}", "title": f"V{i}", "published": wk(5 - i), "views": 500, "views_48h": 100 + i} for i in range(4)]
    vids.append({"id": "new", "title": "تازه", "published": wk(0), "views": 400, "views_48h": 260})
    s = snap(vids, channel={"subs": 10, "views": 2400, "videos": 5})
    i = cq.insight_48h(s)
    assert i["beat"] and i["video"] == "new" and i["avg"] == 101.5
    st, c = cq.default_state(), ctx(snap=s)
    eff = cq.ingest_stats(st, s, c)
    assert "beat48" in st["achievements"]
    assert any("۴۸" in x["fa"] and x["tone"] == "win" for x in cq.insights(s))
    if any(q[0] == "beat48" for q in cq.weekly_quests(st["weekly"]["week"], has_stats=True)):
        assert "beat48" in st["weekly"]["done"]
    vids[-1]["views_48h"] = 50
    assert not cq.insight_48h(s)["beat"] and cq.insights(s)[0]["tone"] == "tip"


def test_new_upload_detected_after_first_sync_and_manual_not_double_counted():
    st, c = cq.default_state(), ctx()
    cq.ingest_stats(st, snap([{"id": "old", "published": wk(2), "views": 10}]), c)
    eff = cq.ingest_stats(st, snap([{"id": "old", "published": wk(2), "views": 10},
                                    {"id": "fresh", "title": "F", "published": TODAY.isoformat(), "views": 3}]), c)
    assert any(e["type"] == "publish" for e in eff) and st["momentum"]["title"] == "F"
    # manual "I published" pressed first, then the same video shows up from YouTube → linked, no second reward
    st2 = cq.default_state()
    cq.ingest_stats(st2, snap([{"id": "old", "published": wk(2), "views": 10}]), c)
    cq.apply_action(st2, {"type": "publish", "title": "M"}, c)
    xp = st2["xp"]
    eff = cq.ingest_stats(st2, snap([{"id": "old", "published": wk(2)}, {"id": "yt1", "title": "M", "published": TODAY.isoformat()}]), c)
    assert not any(e["type"] == "publish" for e in eff) and len(st2["uploads"]) == 2
    assert any(u.get("matched") == "yt1" for u in st2["uploads"]) and st2["xp"] >= xp


def test_personal_best_only_when_record_holder_changes():
    st, c = cq.default_state(), ctx()
    cq.ingest_stats(st, snap([{"id": "a", "published": wk(3), "views": 100, "likes": 5}]), c)      # baseline, silent
    assert st["pbs"] == 0
    eff = cq.ingest_stats(st, snap([{"id": "a", "published": wk(3), "views": 300, "likes": 9}]), c)
    assert not any(e["type"] == "pb" for e in eff)                                            # same video growing
    eff = cq.ingest_stats(st, snap([{"id": "a", "published": wk(3), "views": 300}, {"id": "b", "title": "B", "published": wk(1), "views": 500}]), c)
    pb = [e for e in eff if e["type"] == "pb"]
    assert pb and pb[0]["metric"] == "views" and pb[0]["prev"] == 300 and "personal_best" in st["achievements"]


def test_weekly_recap():
    st, c = cq.default_state(), ctx(today=TODAY - timedelta(days=7))
    cq.apply_action(st, {"type": "publish", "title": "W"}, c)
    r = cq.weekly_recap(st, ctx(snap={"period": {"d7": {"views": 321, "subs_gained": 4, "minutes": 600}}}), "last")
    assert r["uploads"] == 1 and r["xp"] > 0 and r["views_7d"] == 321 and r["watch_hours_7d"] == 10.0
    assert r["week"] == "2026-11-28" and r["titles"] == ["W"]


def test_state_roundtrip_and_corrupt_file(tmp_path):
    p = tmp_path / "s.json"
    st = cq.default_state(); st["xp"] = 42
    cq.save_state(st, p)
    assert cq.load_state(p)["xp"] == 42
    p.write_text("{nope")
    assert cq.load_state(p)["xp"] == 0
    assert cq.normalize_state({"xp": 5, "settings": {"sound": False}})["settings"]["theme"] == "gold"


# ------------------------------------------------------------------ YouTube client (mocked HTTP)
class FakeGoogle:
    def __init__(self, analytics_fail=False, refresh_fail=False):
        self.calls, self.analytics_fail, self.refresh_fail = [], analytics_fail, refresh_fail

    def __call__(self, method, url, headers, body):
        self.calls.append((method, url, headers, body))
        u = urllib.parse.urlparse(url)
        q = {k: v[-1] for k, v in urllib.parse.parse_qs(u.query).items()}
        j = lambda o, s=200: (s, json.dumps(o).encode())  # noqa: E731
        if url == TOKEN_URL:
            f = dict(urllib.parse.parse_qsl(body.decode()))
            if f["grant_type"] == "authorization_code":
                assert f["code"] == "CODE" and f["code_verifier"] and f["redirect_uri"].startswith("http://127.0.0.1:")
                return j({"access_token": "AT1", "expires_in": 3600, "refresh_token": "RT", "scope": " ".join(SCOPES)})
            if self.refresh_fail:
                return j({"error": "invalid_grant", "error_description": "Token has been expired or revoked."}, 400)
            assert f["refresh_token"] == "RT"
            return j({"access_token": "AT2", "expires_in": 3600})
        if url.startswith(REVOKE_URL):
            return 200, b""
        assert headers["Authorization"].startswith("Bearer AT")
        if url.startswith(DATA_API + "/channels"):
            return j({"items": [{"id": "UC1", "snippet": {"title": "خوردگیر"}, "statistics": {"subscriberCount": "1200", "viewCount": "45000", "videoCount": "14"},
                                 "contentDetails": {"relatedPlaylists": {"uploads": "UU1"}}}]})
        if url.startswith(DATA_API + "/playlistItems"):
            assert q["playlistId"] == "UU1"
            return j({"items": [{"contentDetails": {"videoId": "v1"}}, {"contentDetails": {"videoId": "v2"}}]})
        if url.startswith(DATA_API + "/videos"):
            return j({"items": [
                {"id": "v1", "snippet": {"title": "One", "publishedAt": "2026-11-20T10:00:00Z"}, "contentDetails": {"duration": "PT12M3S"},
                 "statistics": {"viewCount": "3000", "likeCount": "200", "commentCount": "31"}},
                {"id": "v2", "snippet": {"title": "Two", "publishedAt": "2026-12-08T10:00:00Z"}, "contentDetails": {"duration": "PT9M"},
                 "statistics": {"viewCount": "800", "likeCount": "90", "commentCount": "12"}}]})
        if url.startswith(ANALYTICS_API):
            if self.analytics_fail:
                return j({"error": {"code": 403, "message": "Insufficient Permission", "errors": [{"reason": "insufficientPermissions"}]}}, 403)
            assert q["ids"] == "channel==MINE"
            if q.get("dimensions") == "day":
                return j({"columnHeaders": [{"name": "day"}, {"name": "views"}, {"name": "subscribersGained"}],
                          "rows": [["2026-12-08", 120, 2], ["2026-12-09", 140, 3]]})
            if q.get("dimensions") == "video":
                return j({"columnHeaders": [{"name": n} for n in ("video", "views", "estimatedMinutesWatched", "averageViewDuration", "averageViewPercentage", "subscribersGained")],
                          "rows": [["v1", 3000, 9000, 361, 51.5, 40], ["v2", 800, 1700, 300, 44.0, 9]]})
            if q.get("filters", "").startswith("video=="):
                return j({"columnHeaders": [{"name": "views"}], "rows": [[777]]})
            return j({"columnHeaders": [{"name": n} for n in ("views", "estimatedMinutesWatched", "averageViewDuration", "averageViewPercentage", "subscribersGained", "subscribersLost")],
                      "rows": [[900 if q["startDate"] > "2026-12-01" else 3000, 2400, 200, 41.2, 12, 1]]})
        raise AssertionError("unexpected " + url)


def _client(tmp_path):
    (tmp_path / "youtube-client.json").write_text(json.dumps({"installed": {"client_id": "CID.apps.googleusercontent.com", "client_secret": "SEC"}}))


@pytest.fixture(autouse=True)
def _no_env(monkeypatch):
    for k in ("KHORDEGIR_YT_CLIENT_ID", "KHORDEGIR_YT_CLIENT_SECRET", "KHORDEGIR_YT_CLIENT_FILE"):
        monkeypatch.delenv(k, raising=False)


def test_not_configured_fails_gracefully(tmp_path):
    yt = YouTubeStats(tmp_path, transport=FakeGoogle())
    st = yt.status()
    assert st["configured"] is False and st["connected"] is False
    assert yt.get_stats()["source"] == "none"
    with pytest.raises(Exception) as e:
        yt.auth_url("http://127.0.0.1:1/creator/yt/callback")
    assert getattr(e.value, "code", "") == "not_configured"


def test_client_config_from_env_and_file(tmp_path, monkeypatch):
    _client(tmp_path)
    assert load_client_config(tmp_path)["client_id"].startswith("CID")
    monkeypatch.setenv("KHORDEGIR_YT_CLIENT_ID", "ENVID")
    assert load_client_config(tmp_path)["client_id"] == "ENVID"


def test_oauth_fetch_cache_and_reconnect(tmp_path):
    _client(tmp_path)
    g = FakeGoogle()
    now = [1_800_000_000.0]
    yt = YouTubeStats(tmp_path, transport=g, clock=lambda: now[0], today=lambda: TODAY)
    url = yt.auth_url("http://127.0.0.1:8765/creator/yt/callback")
    q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query))
    assert q["code_challenge_method"] == "S256" and q["access_type"] == "offline" and q["scope"] == " ".join(SCOPES)
    assert q["redirect_uri"] == "http://127.0.0.1:8765/creator/yt/callback"
    with pytest.raises(Exception):
        yt.finish_auth("CODE", "forged-state")
    yt.finish_auth("CODE", q["state"])
    tok = tmp_path / "youtube-token.json"
    assert json.loads(tok.read_text())["refresh_token"] == "RT"
    if os.name == "posix":
        assert stat.S_IMODE(tok.stat().st_mode) == 0o600
    s = yt.get_stats()
    assert s["source"] == "youtube" and s["channel"] == {"id": "UC1", "title": "خوردگیر", "thumb": None, "subs": 1200, "views": 45000, "videos": 14}
    v1 = next(v for v in s["videos"] if v["id"] == "v1")
    assert v1["views"] == 3000 and v1["likes"] == 200 and v1["comments"] == 31 and v1["duration_s"] == 723
    assert v1["avg_view_pct"] == 51.5 and v1["views_48h"] == 777 and v1["watch_minutes"] == 9000
    assert "views_48h" not in next(v for v in s["videos"] if v["id"] == "v2")   # 48 h window not over yet
    assert s["period"]["d7"]["views"] == 900 and s["period"]["d28"]["views"] == 3000 and len(s["daily"]) == 2
    n = len(g.calls)
    assert yt.get_stats(max_age=900)["cached"] is True and len(g.calls) == n         # cache hit
    now[0] += 1000
    yt.get_stats(max_age=900)
    assert len(g.calls) > n                                                            # stale → refetch (token refreshed)
    assert yt.status()["channel"] == "خوردگیر"
    # revoked refresh token → token removed, last good stats kept with an error, nothing raised
    yt2 = YouTubeStats(tmp_path, transport=FakeGoogle(refresh_fail=True), clock=lambda: now[0] + 99999, today=lambda: TODAY)
    s2 = yt2.get_stats(force=True)
    assert s2["source"] == "youtube" and s2["error"]["code"] == "not_connected" and not tok.exists()
    yt.disconnect()
    assert yt.status()["connected"] is False


def test_analytics_failure_keeps_data_api_stats(tmp_path):
    _client(tmp_path)
    (tmp_path / "youtube-token.json").write_text(json.dumps({"refresh_token": "RT"}))
    yt = YouTubeStats(tmp_path, transport=FakeGoogle(analytics_fail=True), today=lambda: TODAY)
    s = yt.get_stats()
    assert s["channel"]["subs"] == 1200 and s["warnings"] and "Insufficient" in s["warnings"][0]
    assert "error" not in s


CSV = """\ufeffContent,Video title,Video publish time,Duration,Views,Watch time (hours),Subscribers,Average view duration,Average percentage viewed (%)
Total,,,,"4,210",310.5,57,0:04:25,
abc123,چرا می‌گوییم بله,"Nov 20, 2026",722,"3,000",220.1,40,0:04:31,52.3
def456,Second,"Dec 8, 2026",540,800,60.2,9,0:03:10,41
"""


def test_studio_csv_import(tmp_path):
    vids, total = parse_studio_csv(CSV)
    assert total["views"] == 4210 and total["subs_gained"] == 57
    assert vids[0] == {"id": "abc123", "title": "چرا می‌گوییم بله", "published": "2026-11-20", "views": 3000,
                       "subs_gained": 40, "avg_view_pct": 52.3, "avg_view_duration": 271, "watch_minutes": 13206.0}
    with pytest.raises(ValueError):
        parse_studio_csv("a,b\n1,2\n")
    yt = YouTubeStats(tmp_path, transport=FakeGoogle())
    assert yt.import_csv(CSV)["videos"] == 2
    yt.save_manual({"channel": {"subs": "1,500", "views": "۲۰۰۰"}})
    s = yt.get_stats()
    assert s["source"] == "manual" or s["source"] == "csv"
    assert s["channel"]["subs"] == 1500 and len(s["videos"]) == 2
    with pytest.raises(ValueError):
        yt.save_manual({"channel": {"subs": "lots"}})


# ------------------------------------------------------------------ HTTP routes
def _req(base, path, body=None, raw=None):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(base + path, data=data, method="POST" if data is not None else "GET",
                                 headers={"Content-Type": "application/json"})
    with _NOPROXY.open(req, timeout=10) as r:
        return json.loads(r.read())


@pytest.fixture
def creator_server(tmp_path):
    set_hub(CreatorHub(tmp_path, yt=YouTubeStats(tmp_path, transport=FakeGoogle()), rng=random.Random(3)))
    srv = make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", tmp_path
    srv.shutdown(); srv.server_close(); set_hub(None)


def test_standalone_server_routes(creator_server):
    base, d = creator_server
    j = _req(base, "/creator/state")
    assert j["ok"] and j["view"]["level"]["level"] == 1 and j["yt"]["configured"] is False
    j = _req(base, "/creator/action", {"type": "publish", "title": "اولی"})
    assert any(e["type"] == "publish" for e in j["effects"]) and j["view"]["streak"]["current"] == 1
    assert json.loads((d / "quest-state.json").read_text())["xp"] == j["view"]["xp"]
    j = _req(base, "/creator/stats/manual", {"channel": {"subs": 150, "views": 1200, "videos": 2}})
    assert any(e["type"] == "achievement" and e["id"] == "subs_100" for e in j["effects"])
    j = _req(base, "/creator/stats/csv", raw=CSV.encode())
    assert j["videos"] == 2 and j["stats"]["videos"]
    with pytest.raises(urllib.error.HTTPError) as e:
        _req(base, "/creator/action", {"type": "nope"})
    assert e.value.code == 400
    with pytest.raises(urllib.error.HTTPError) as e:
        _NOPROXY.open(base + "/creator/yt/connect", timeout=5)
    assert e.value.code == 400                                     # not configured → explanatory page, no crash
    with _NOPROXY.open(base + "/quest", timeout=5) as r:
        assert b"creator/state" in r.read()


def test_connect_redirects_to_google_when_configured(creator_server):
    base, d = creator_server
    _client(d)

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k):
            return None
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect)
    with pytest.raises(urllib.error.HTTPError) as e:
        op.open(base + "/creator/yt/connect", timeout=5)
    loc = e.value.headers["Location"]
    assert e.value.code == 302 and loc.startswith("https://accounts.google.com/o/oauth2/v2/auth?")
    assert urllib.parse.quote(base + "/creator/yt/callback", safe="") in loc


def test_non_loopback_client_is_refused():
    class Fake:
        client_address = ("192.168.1.20", 5555)
        path = "/creator/state"
        headers = {}
        def __init__(self):
            self.code, self.out = None, b""
            import io; self.wfile = io.BytesIO()
        def send_response(self, c): self.code = c
        def send_header(self, *a): pass
        def end_headers(self): pass
    h = Fake()
    handle_creator(h, "GET")
    assert h.code == 403


DECK = ROOT / "videos" / "english-convey-video1"


@pytest.mark.skipif(not (DECK / "video.yaml").is_file(), reason="deck not present")
def test_live_server_mounts_creator_routes(tmp_path):
    from khordegir.live import LiveApp
    set_hub(CreatorHub(tmp_path, yt=YouTubeStats(tmp_path, transport=FakeGoogle())))
    srv = LiveApp(DECK).make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        assert _req(base, "/creator/state")["ok"]
        assert _req(base, "/creator/action", {"type": "settings", "settings": {"sound": False}})["view"]["settings"]["sound"] is False
    finally:
        srv.shutdown(); srv.server_close(); set_hub(None)


# ------------------------------------------------------------------ the page in headless Chromium
def _chromium():
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            pw.chromium.launch(headless=True).close()
        return True
    except Exception:
        return False


needs_browser = pytest.mark.skipif(not _chromium(), reason="headless Chromium not available")


@needs_browser
def test_quest_page_served_no_js_errors_and_plays_effects(tmp_path):
    from playwright.sync_api import sync_playwright
    import quest_demo  # tests/quest_demo.py (pytest puts tests/ on sys.path)
    srv, base = quest_demo.serve_demo(tmp_path)
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch()
            pg = b.new_page(viewport={"width": 1280, "height": 900})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            pg.goto(base + "/quest")
            pg.wait_for_selector("#yt .stats3")
            assert pg.evaluate("document.documentElement.dir") == "rtl"
            assert "خوردگیر" in pg.inner_text("#yt") and pg.locator(".badge.got").count() >= 5
            assert pg.locator("#sweeks .wk").count() == 8 and pg.locator("#banners .banner").count() == 2
            assert pg.evaluate("document.fonts.check('16px Vazirmatn')")
            btn = pg.locator("#daily .quest button").first
            btn.click()
            pg.wait_for_function("window.creatorQuest.creator().view.daily.filter(q => q.done).length >= 2")
            # a loot chest / level-up overlay may open; close every overlay
            for _ in range(6):
                if pg.locator(".ov").count() == 0:
                    break
                pg.locator(".ov button").first.click()
                pg.wait_for_timeout(150)
            pg.locator(".task").first.click()   # per-video task → server XP
            pg.wait_for_timeout(400)
            b.close()
        assert errs == [], errs
        st = json.loads((tmp_path / "quest-state.json").read_text())
        assert any(k.endswith("|topic:0") for k in st["task_keys"])
    finally:
        srv.shutdown(); srv.server_close(); set_hub(None)


@needs_browser
def test_quest_page_offline_file_mode_no_js_errors():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto((ROOT / "khordegir" / "live_ui" / "quest.html").as_uri())
        pg.wait_for_selector("#stages .stage")
        assert pg.is_visible("#offline") and not pg.is_visible("#game")
        pg.locator(".task").first.click()
        assert pg.evaluate("window.creatorQuest.state().xp") > 0
        b.close()
    assert errs == [], errs
