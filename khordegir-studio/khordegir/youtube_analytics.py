"""Channel analytics for Studio → Channel → Analytics and ``khordegir youtube stats``.

YouTube Analytics API v2 (``reports.query``, scope yt-analytics.readonly) + Data API v3 (channel / video lists):

* channel totals for 7 / 28 / 90 days with the trend against the period before: views, watch time, average view
  duration, subscribers gained / lost (+ the current subscriber count from channels.list);
* per video: views, watch hours, average view duration and %, subscribers gained;
* audience retention per video (``elapsedVideoTimeRatio`` × ``audienceWatchRatio`` / ``relativeRetentionPerformance``);
* traffic sources (``insightTrafficSourceType``), top countries;
* per playlist: the playlist's episodes summed (playlists/*.yaml video ids);
* best posting slot / weekday: average views per video **in the same window as the totals** (never lifetime views) by
  the weekday + UTC hour it went public — ranked only once a slot has ≥ 2 videos and ≥ 2 slots qualify, otherwise
  "need more data";
* every section carries its date range (``range.label``; retention: its own 365-day range).

Not available: **impressions and impressions click-through rate** are not exposed by the Analytics API (its metrics
list has only card/annotation impressions — https://developers.google.com/youtube/analytics/metrics , checked
2026-12-21); YouTube Studio shows them. They are left out rather than estimated.

Responses are cached in ~/.khordegir/youtube-analytics.json (3 h; "Refresh" ignores it). On quota / network errors the
last cached report is shown with its "last updated" time and the reason.
"""
from __future__ import annotations

import datetime as dt
import json
import time
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import youtube as yt

TTL = 3 * 3600
TRAFFIC_NAMES = {
    "YT_SEARCH": "YouTube search", "SUGGESTED": "Suggested videos", "BROWSE": "Browse features (home, subscriptions)",
    "EXT_URL": "External websites and apps", "PLAYLIST": "Playlists", "YT_CHANNEL": "Channel pages", "NOTIFICATION": "Notifications",
    "SUBSCRIBER": "Subscriptions feed", "NO_LINK_OTHER": "Direct or unknown", "YT_OTHER_PAGE": "Other YouTube pages",
    "SHORTS": "Shorts feed", "END_SCREEN": "End screens", "ANNOTATION": "Cards / annotations", "HASHTAGS": "Hashtag pages",
    "RELATED_VIDEO": "Related videos", "SOUND_PAGE": "Sound pages", "LIVE_REDIRECT": "Live redirects", "CAMPAIGN_CARD": "Campaign cards",
    "VIDEO_REMIXES": "Remixes", "YT_PLAYLIST_PAGE": "Playlist pages", "PRODUCT_PAGE": "Product pages", "ADVERTISING": "YouTube ads",
}
MIN_PER_SLOT = 2       # a posting slot is ranked only with at least this many videos …
MIN_SLOTS = 2          # … and the ranking is shown only when at least this many slots qualify
COUNTRIES_EMPTY = "Not enough views yet to show countries"
TRAFFIC_EMPTY = "Not enough views yet to show where they come from"
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


class AnalyticsError(yt.YouTubeError):
    pass


def cache_file() -> Path:
    return yt.config_dir() / "youtube-analytics.json"


def _cache_get(key: str) -> Optional[Dict[str, Any]]:
    f = cache_file()
    if not f.is_file():
        return None
    try:
        return (json.loads(f.read_text(encoding="utf-8")) or {}).get(key)
    except ValueError:
        return None


def _cache_put(key: str, data: Dict[str, Any]) -> None:
    f = cache_file()
    try:
        allc = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    except ValueError:
        allc = {}
    allc[key] = {"fetched_at": time.time(), "data": data}
    if len(allc) > 60:
        allc = dict(sorted(allc.items(), key=lambda kv: kv[1].get("fetched_at", 0))[-60:])
    yt._write_private(f, allc)


def _explain(e: Exception) -> str:
    s = str(e)
    if "quotaExceeded" in s or "rateLimitExceeded" in s or "HTTP 429" in s:
        return "the daily API quota is used up — it resets at midnight Pacific Time; showing the last saved numbers"
    if "accessNotConfigured" in s or "SERVICE_DISABLED" in s or "has not been used in project" in s:
        return ("the YouTube Analytics API is not turned on for your Google Cloud project — enable it at "
                "https://console.cloud.google.com/apis/library/youtubeanalytics.googleapis.com and press Refresh")
    if "insufficient" in s.lower() or "SCOPE_INSUFFICIENT" in s:
        return "Analytics needs one more permission — press Connect YouTube once to grant it"
    return s


def query(metrics: str, start: str, end: str, dimensions: str = "", sort: str = "", max_results: int = 0,
          filters: str = "") -> List[Dict[str, Any]]:
    """reports.query → list of row dicts keyed by column name."""
    q = {"ids": "channel==MINE", "startDate": start, "endDate": end, "metrics": metrics}
    if dimensions:
        q["dimensions"] = dimensions
    if sort:
        q["sort"] = sort
    if max_results:
        q["maxResults"] = str(max_results)
    if filters:
        q["filters"] = filters
    j = yt.api("GET", yt.ANALYTICS + "?" + urllib.parse.urlencode(q))
    return parse_report(j)


def parse_report(j: Dict[str, Any]) -> List[Dict[str, Any]]:
    cols = [c.get("name") for c in j.get("columnHeaders") or []]
    return [dict(zip(cols, row)) for row in j.get("rows") or []]


def _pct(cur: float, prev: float) -> Optional[float]:
    if not prev:
        return None
    return round((cur - prev) / prev * 100, 1)


def _mmss(sec: float) -> str:
    s = int(round(sec or 0))
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


def _iso_dur(s: str) -> float:
    import re
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", s or "")
    if not m:
        return 0.0
    d, h, mi, se = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + se


def totals_with_trend(daily: List[Dict[str, Any]], days: int, end: dt.date) -> Dict[str, Any]:
    """Split day rows into this period and the one before; sum, average, trend %."""
    cut = end - dt.timedelta(days=days - 1)
    cur = [r for r in daily if dt.date.fromisoformat(r["day"]) >= cut]
    prev = [r for r in daily if dt.date.fromisoformat(r["day"]) < cut]

    def agg(rows: List[Dict[str, Any]]) -> Dict[str, float]:
        v = sum(float(r.get("views") or 0) for r in rows)
        m = sum(float(r.get("estimatedMinutesWatched") or 0) for r in rows)
        return {"views": v, "watch_hours": round(m / 60, 1), "avg_view_duration": round(m * 60 / v, 1) if v else 0.0,
                "subs_gained": sum(float(r.get("subscribersGained") or 0) for r in rows),
                "subs_lost": sum(float(r.get("subscribersLost") or 0) for r in rows)}
    a, b = agg(cur), agg(prev)
    a["subs_net"] = a["subs_gained"] - a["subs_lost"]
    b["subs_net"] = b["subs_gained"] - b["subs_lost"]
    trend = {k: _pct(a[k], b[k]) for k in ("views", "watch_hours", "avg_view_duration", "subs_net")}
    series = [{"day": r["day"], "views": float(r.get("views") or 0), "watch_hours": round(float(r.get("estimatedMinutesWatched") or 0) / 60, 2)}
              for r in sorted(cur, key=lambda r: r["day"])]
    return {"current": a, "previous": b, "trend": trend, "series": series}


def biggest_drop(curve: List[Dict[str, Any]], duration: float) -> Optional[Dict[str, Any]]:
    """The steepest fall in audienceWatchRatio over ~5 % of the video, ignoring the first 3 % (the usual intro dip)."""
    pts = sorted(((float(p["elapsedVideoTimeRatio"]), float(p["audienceWatchRatio"])) for p in curve), key=lambda x: x[0])
    if len(pts) < 8:
        return None
    best = None
    for i in range(len(pts)):
        x0, y0 = pts[i]
        if x0 < 0.03 or x0 > 0.95:
            continue
        j = i
        while j + 1 < len(pts) and pts[j + 1][0] - x0 <= 0.05:
            j += 1
        if j == i:
            continue
        drop = y0 - pts[j][1]
        if best is None or drop > best["drop"]:
            best = {"ratio": x0, "drop": drop, "at_sec": round(x0 * duration, 1) if duration else None, "from": y0, "to": pts[j][1]}
    return best if best and best["drop"] > 0.02 else None


def range_label(start: str, end: str) -> str:
    """'Nov 23 – Dec 20, 2026' (years shown on both ends when they differ)."""
    a, b = dt.date.fromisoformat(start), dt.date.fromisoformat(end)
    if a.year == b.year:
        return f"{a:%b} {a.day} – {b:%b} {b.day}, {b.year}"
    return f"{a:%b} {a.day}, {a.year} – {b:%b} {b.day}, {b.year}"


def best_slot(videos: List[Dict[str, Any]], per_video: Dict[str, Dict[str, Any]],
              window: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Average views per video **in the report's window** by the weekday and UTC hour each video went public.

    Views come only from ``per_video`` (the Analytics rows of the same window as the totals); a public video without a
    row there had 0 views in the window — its lifetime count is never used. Slots / weekdays with fewer than
    MIN_PER_SLOT videos are not ranked, and nothing is ranked until MIN_SLOTS of them qualify (``enough_data``)."""
    from . import channel as chn
    groups: Dict[str, List[float]] = {}
    wd: Dict[str, List[float]] = {}
    for v in videos:
        if v.get("privacy") != "public":
            continue
        when = v.get("publish_at") or v.get("published_at")
        try:
            t = chn.parse_when(when)
        except (ValueError, TypeError):
            continue
        views = float((per_video.get(v["id"]) or {}).get("views") or 0)
        groups.setdefault(f"{DAYS[t.weekday()][:3]} {t.hour:02d}:00 UTC", []).append(views)
        wd.setdefault(DAYS[t.weekday()], []).append(views)
    rows = sorted(({"slot": k, "videos": len(x), "avg_views": round(sum(x) / len(x), 1)} for k, x in groups.items()
                   if len(x) >= MIN_PER_SLOT), key=lambda r: -r["avg_views"])
    days = sorted(({"weekday": k, "videos": len(x), "avg_views": round(sum(x) / len(x), 1)} for k, x in wd.items()
                   if len(x) >= MIN_PER_SLOT), key=lambda r: -r["avg_views"])
    enough = len(rows) >= MIN_SLOTS
    w = window or {}
    return {"slots": rows if enough else [], "weekdays": days if len(days) >= MIN_SLOTS else [], "enough_data": enough,
            "qualifying_slots": len(rows), "published_videos": sum(len(x) for x in groups.values()),
            "rule": f"a slot needs {MIN_PER_SLOT}+ videos, and {MIN_SLOTS}+ such slots",
            "metric": (f"average views per video in the last {w['days']} days" if w.get("days") else "average views per video"),
            "range": w}


def playlist_perf(root: Optional[Path], per_video: Dict[str, Dict[str, Any]],
                  channel_videos: Optional[List[Dict[str, Any]]] = None) -> List[Dict[str, Any]]:
    """Each local playlist with what is REALLY in it on YouTube: its ``youtube_playlist_id`` (or, when the file has
    none yet, the channel's playlist with the same title) → playlistItems; plus episodes recorded locally with a
    video id. ``videos`` = items, ``episodes_published`` = the public ones, ``empty`` when there are none (the Studio
    says "no videos yet"); views / watch hours are the report window's."""
    from . import playlists as pls
    if root is None:
        return []
    privacy = {v["id"]: v.get("privacy", "") for v in channel_videos or []}
    try:
        remote = yt.channel_playlists()
    except yt.YouTubeError:
        remote = None
    out = []
    for pl in pls.list_all(root):
        pid, matched = pl.get("youtube_playlist_id") or "", "id" if pl.get("youtube_playlist_id") else ""
        if not pid and remote:
            hit = next((r for r in remote if yt._same_title(r["title"], pl["title"])), None)
            if hit:
                pid, matched = hit["id"], "title"
        items: Dict[str, str] = {}
        checked = False
        if pid:
            try:
                for it in yt.playlist_items(pid):
                    items[it["video_id"]] = it["privacy"] or privacy.get(it["video_id"], "")
                checked = True
            except yt.YouTubeError:
                pass
        for e in pl.get("episodes") or []:
            if e.get("video_id") and e["video_id"] not in items:
                items[e["video_id"]] = privacy.get(e["video_id"]) or ("public" if e.get("status") == "published" else "")
        rows = [per_video[i] for i in items if i in per_video]
        out.append({"slug": pl["slug"], "title": pl["title"], "videos": len(items),
                    "episodes_published": sum(1 for p in items.values() if p == "public"),
                    "empty": not items, "views": sum(r["views"] for r in rows),
                    "watch_hours": round(sum(r["watch_hours"] for r in rows), 1), "youtube_playlist_id": pid,
                    "matched_by": matched, "checked_on_youtube": checked})
    return sorted(out, key=lambda r: (-r["views"], -r["videos"]))


def insights(rep: Dict[str, Any]) -> List[str]:
    """Short plain-language notes, most useful first."""
    out: List[str] = []
    t = rep.get("totals") or {}
    cur, tr = t.get("current") or {}, t.get("trend") or {}
    d = rep["days"]
    if tr.get("views") is not None:
        word = "up" if tr["views"] >= 0 else "down"
        out.append(f"Views are {word} {abs(tr['views']):.0f}% on the {d} days before ({cur.get('views', 0):,.0f} views).")
    for r in rep.get("retention_drops") or []:
        out.append(f"Viewers drop at {_mmss(r['at_sec'])} in “{r['title']}” — about {r['drop'] * 100:.0f}% of the audience leaves "
                   "there; look at that moment (a long hold, a jump in tone, a quiet stretch?).")
    if rep.get("videos"):
        top = max(rep["videos"], key=lambda v: v.get("avg_view_pct", 0))
        if top.get("avg_view_pct"):
            out.append(f"“{top['title']}” keeps viewers longest: {top['avg_view_pct']:.0f}% watched on average.")
    if rep.get("traffic"):
        s = rep["traffic"][0]
        out.append(f"Most views come from {s['name']} ({s['share']:.0f}%).")
    if rep.get("countries"):
        c = rep["countries"][0]
        out.append(f"Top country: {c['country']} ({c['share']:.0f}% of views).")
    net = cur.get("subs_net")
    if net is not None:
        out.append(f"Subscribers: +{cur.get('subs_gained', 0):.0f} / −{cur.get('subs_lost', 0):.0f} (net {net:+.0f}) in {d} days.")
    bs = rep.get("best_slot") or {}
    if bs.get("enough_data") and bs.get("slots"):
        b = bs["slots"][0]
        out.append(f"Best posting slot so far: {b['slot']} ({b['avg_views']:.0f} views per video in the last {d} days, "
                   f"{b['videos']} videos).")
    elif bs.get("published_videos"):
        out.append(f"Not enough published videos yet to tell which posting slot works best ({bs.get('rule')}).")
    return out


def report(days: int = 28, refresh: bool = False, root: Optional[Path] = None, today: Optional[dt.date] = None,
           retention_for: int = 3) -> Dict[str, Any]:
    """The whole dashboard (cached 3 h). Raises only when there is nothing cached to fall back on."""
    me = yt.connection_status()
    if me["state"] != "connected":
        raise yt.YouTubeError(me.get("message") or "connect YouTube first")
    if "https://www.googleapis.com/auth/yt-analytics.readonly" in (me.get("upgrade") or []):
        raise yt.ScopeMissing("Analytics needs one more permission — press Connect YouTube once to grant it (uploads keep working)")
    key = f"report-{me.get('channel_id', '')}-{days}"
    hit = _cache_get(key)
    if hit and not refresh and time.time() - hit["fetched_at"] < TTL:
        return dict(hit["data"], cached=True, updated_at=hit["fetched_at"])
    try:
        rep = _fetch(days, root, today, retention_for)
    except yt.YouTubeError as e:
        if hit:
            return dict(hit["data"], cached=True, stale=True, updated_at=hit["fetched_at"], error=_explain(e))
        raise AnalyticsError(_explain(e)) from e
    _cache_put(key, rep)
    return dict(rep, cached=False, updated_at=time.time())


def _fetch(days: int, root: Optional[Path], today: Optional[dt.date], retention_for: int) -> Dict[str, Any]:
    end = today or dt.datetime.now(dt.timezone.utc).date()
    start2 = end - dt.timedelta(days=2 * days - 1)
    start = end - dt.timedelta(days=days - 1)
    s, s2, e = start.isoformat(), start2.isoformat(), end.isoformat()
    daily = query("views,estimatedMinutesWatched,averageViewDuration,subscribersGained,subscribersLost", s2, e, "day", "day")
    totals = totals_with_trend(daily, days, end)
    vrows = query("views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained", s, e,
                  "video", "-views", 50)
    traffic = query("views,estimatedMinutesWatched", s, e, "insightTrafficSourceType", "-views")
    countries = query("views,estimatedMinutesWatched", s, e, "country", "-views", 10)
    try:
        chv = yt.channel_videos()
    except yt.YouTubeError:
        chv = []
    info = {v["id"]: v for v in chv}
    per_video: Dict[str, Dict[str, Any]] = {}
    for r in vrows:
        vid = r["video"]
        per_video[vid] = {"id": vid, "title": (info.get(vid) or {}).get("title", vid), "views": float(r.get("views") or 0),
                          "watch_hours": round(float(r.get("estimatedMinutesWatched") or 0) / 60, 2),
                          "avg_view_duration": float(r.get("averageViewDuration") or 0),
                          "avg_view_pct": float(r.get("averageViewPercentage") or 0),
                          "subs_gained": float(r.get("subscribersGained") or 0),
                          "duration": _iso_dur((info.get(vid) or {}).get("duration", "")),
                          "published_at": (info.get(vid) or {}).get("publish_at") or (info.get(vid) or {}).get("published_at", "")}
    window = {"days": days, "start": s, "end": e, "label": range_label(s, e)}
    tv = sum(float(r.get("views") or 0) for r in traffic) or 1.0
    cv = sum(float(r.get("views") or 0) for r in countries) or 1.0
    rep: Dict[str, Any] = {
        "days": days, "start": s, "end": e, "range": window,
        "subscribers": (yt.whoami(refresh=True) or {}).get("subscribers", ""),
        "totals": totals,
        "videos": list(per_video.values()),
        "traffic": [{"source": r["insightTrafficSourceType"], "name": TRAFFIC_NAMES.get(r["insightTrafficSourceType"], r["insightTrafficSourceType"].title()),
                     "views": float(r.get("views") or 0), "share": round(float(r.get("views") or 0) / tv * 100, 1)} for r in traffic],
        "countries": [{"country": r["country"], "views": float(r.get("views") or 0), "share": round(float(r.get("views") or 0) / cv * 100, 1)}
                      for r in countries],
        "playlists": playlist_perf(root, per_video, chv),
        "best_slot": best_slot(chv, per_video, window),
        "not_available": ["impressions", "impressions click-through rate"],
        # the API leaves rows out below YouTube's privacy thresholds — say so instead of drawing an empty chart
        "countries_note": "" if countries else COUNTRIES_EMPTY,
        "traffic_note": "" if traffic else TRAFFIC_EMPTY,
        "scheduled": [{"id": v["id"], "title": v["title"], "publish_at": v["publish_at"]} for v in chv
                      if v.get("privacy") == "private" and v.get("publish_at")],
    }
    drops = []
    for v in sorted(per_video.values(), key=lambda x: -x["views"])[:retention_for]:
        try:
            r = retention(v["id"], refresh=True, duration=v["duration"], title=v["title"], today=end)
        except yt.YouTubeError:
            continue
        v["retention"] = r["curve"]
        v["retention_range"] = r.get("range")
        if r.get("drop") and r["drop"].get("at_sec") is not None:
            drops.append({"id": v["id"], "title": v["title"], **r["drop"]})
    rep["retention_drops"] = sorted(drops, key=lambda d: -d["drop"])[:2]
    rep["insights"] = insights(rep)
    return rep


def retention(video_id: str, refresh: bool = False, duration: float = 0.0, title: str = "",
              today: Optional[dt.date] = None) -> Dict[str, Any]:
    """Audience retention curve of one video + its biggest drop."""
    key = f"retention-{video_id}"
    hit = _cache_get(key)
    if hit and not refresh and time.time() - hit["fetched_at"] < TTL:
        return dict(hit["data"], cached=True, updated_at=hit["fetched_at"])
    end = today or dt.datetime.now(dt.timezone.utc).date()
    if not duration or not title:
        j = yt.api("GET", f"{yt.API}/videos?" + urllib.parse.urlencode({"part": "snippet,contentDetails", "id": video_id}))
        it = (j.get("items") or [{}])[0]
        duration = duration or _iso_dur((it.get("contentDetails") or {}).get("duration", ""))
        title = title or (it.get("snippet") or {}).get("title", video_id)
    rows = query("audienceWatchRatio,relativeRetentionPerformance", (end - dt.timedelta(days=365)).isoformat(), end.isoformat(),
                 "elapsedVideoTimeRatio", filters=f"video=={video_id}")
    curve = [{"elapsedVideoTimeRatio": float(r["elapsedVideoTimeRatio"]), "audienceWatchRatio": float(r["audienceWatchRatio"]),
              "relativeRetentionPerformance": float(r.get("relativeRetentionPerformance") or 0)} for r in rows]
    rs, re_ = (end - dt.timedelta(days=365)).isoformat(), end.isoformat()
    out = {"video_id": video_id, "title": title, "duration": duration, "curve": curve, "drop": biggest_drop(curve, duration),
           "range": {"days": 365, "start": rs, "end": re_, "label": range_label(rs, re_)}}
    _cache_put(key, out)
    return dict(out, cached=False, updated_at=time.time())


def format_retention(r: Dict[str, Any]) -> str:
    L = [f"Audience retention — {r['title']}" + (f" · {r['range']['label']}" if r.get("range") else "")]
    for p in r["curve"][::10]:
        L.append(f"  {_mmss(p['elapsedVideoTimeRatio'] * r['duration']):>6}  {'█' * int(p['audienceWatchRatio'] * 40):<40} {p['audienceWatchRatio'] * 100:5.1f}%")
    if r.get("drop"):
        L.append(f"Biggest drop at {_mmss(r['drop']['at_sec'] or 0)} (−{r['drop']['drop'] * 100:.0f}%)")
    return "\n".join(L)


def _rl(rep: Dict[str, Any]) -> str:
    r = rep.get("range") or {}
    return r.get("label") or (range_label(rep["start"], rep["end"]) if rep.get("start") else f"last {rep.get('days')} days")


def format_text(rep: Dict[str, Any]) -> str:
    t = rep["totals"]["current"]
    tr = rep["totals"]["trend"]

    def arrow(x: Optional[float]) -> str:
        return "" if x is None else f" ({'↑' if x >= 0 else '↓'}{abs(x):.0f}%)"
    upd = dt.datetime.fromtimestamp(rep.get("updated_at", time.time()), dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    L = [f"Channel analytics · last {rep['days']} days ({rep['start']} → {rep['end']}) · updated {upd}"
         + (" (cached)" if rep.get("cached") else "") + (f"\n⚠ {rep['error']}" if rep.get("error") else ""),
         f"  subscribers {rep.get('subscribers') or '?'} · views {t['views']:,.0f}{arrow(tr['views'])} · watch time {t['watch_hours']:,.1f} h"
         f"{arrow(tr['watch_hours'])} · avg view {_mmss(t['avg_view_duration'])}{arrow(tr['avg_view_duration'])} · subs +{t['subs_gained']:.0f}/−{t['subs_lost']:.0f}",
         "", f"Videos · {_rl(rep)} (views · watch h · avg view · avg %):"]
    for v in rep["videos"][:15]:
        L.append(f"  {v['views']:>7,.0f} · {v['watch_hours']:>6.1f} · {_mmss(v['avg_view_duration']):>6} · {v['avg_view_pct']:4.0f}%  {v['title'][:60]}")
    L += ["", f"Traffic sources · {_rl(rep)}: " + (" · ".join(f"{s['name']} {s['share']:.0f}%" for s in rep["traffic"][:6])
                                                   or rep.get("traffic_note") or TRAFFIC_EMPTY)]
    L.append(f"Top countries · {_rl(rep)}: " + (" · ".join(f"{c['country']} {c['share']:.0f}%" for c in rep["countries"][:6])
                                               or rep.get("countries_note") or COUNTRIES_EMPTY))
    if rep.get("playlists"):
        L.append(f"Playlists · {_rl(rep)}: " + " · ".join(
            f"{p['title'][:40]} " + ("no videos yet" if p.get("empty") else f"{p['views']:,.0f} views, {p['episodes_published']} published")
            for p in rep["playlists"]))
    bs = rep.get("best_slot") or {}
    L.append(f"Best posting slot · {_rl(rep)} ({bs.get('metric', 'average views per video')}): "
             + (" · ".join(f"{x['slot']} {x['avg_views']:,.0f} ({x['videos']})" for x in bs.get("slots", [])[:4])
                if bs.get("enough_data") else f"need more data — {bs.get('rule', '')}"))
    L += ["", f"Insights · {_rl(rep)}:"] + [f"  • {x}" for x in rep.get("insights") or []]
    L.append("(Impressions and click-through rate are not available through the API — see YouTube Studio.)")
    return "\n".join(L)
