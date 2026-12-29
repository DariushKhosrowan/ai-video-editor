"""YouTube stats for Creator Quest — OAuth 2.0 (installed app, loopback redirect + PKCE), YouTube Data API v3,
YouTube Analytics API v2, a local cache, and offline fallbacks (manual entry, YouTube Studio CSV export). Stdlib only.

Setup (also in README-fa.md):
  1. console.cloud.google.com → new project → enable **YouTube Data API v3** and **YouTube Analytics API**.
  2. OAuth consent screen → External → add yourself under **Test users**.
  3. Credentials → Create OAuth client ID → **Desktop app** → download the JSON.
  4. Save it as ``khordegir-studio/.creator/youtube-client.json`` (gitignored), or set
     ``KHORDEGIR_YT_CLIENT_ID`` + ``KHORDEGIR_YT_CLIENT_SECRET`` (or ``KHORDEGIR_YT_CLIENT_FILE=/path.json``).
  5. Open ``/quest`` from http://127.0.0.1:<port> on the same computer → "Connect YouTube".

Files in the creator dir (``KHORDEGIR_CREATOR_DIR``, default ``khordegir-studio/.creator/``, gitignored):
``youtube-client.json`` (your OAuth client), ``youtube-token.json`` (refresh token, chmod 600), ``youtube-cache.json``.

Every network call goes through ``transport(method, url, headers, body) -> (status, bytes)`` so tests mock HTTP.
Nothing raises to the page: :meth:`YouTubeStats.status` / :meth:`get_stats` report ``configured`` / ``connected`` /
``error`` and the page falls back to manual entry or CSV import.
"""
from __future__ import annotations

import base64
import csv
import hashlib
import io
import json
import os
import re
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from .creator_quest import creator_dir, save_json_atomic

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
REVOKE_URL = "https://oauth2.googleapis.com/revoke"
DATA_API = "https://www.googleapis.com/youtube/v3"
ANALYTICS_API = "https://youtubeanalytics.googleapis.com/v2/reports"
SCOPES = ["https://www.googleapis.com/auth/youtube.readonly", "https://www.googleapis.com/auth/yt-analytics.readonly"]
CALLBACK_PATH = "/creator/yt/callback"
RECENT_VIDEOS = 12

Transport = Callable[[str, str, Dict[str, str], Optional[bytes]], Tuple[int, bytes]]


class YTError(Exception):
    def __init__(self, msg: str, code: str = "error", status: int = 0):
        super().__init__(msg)
        self.code, self.status = code, status


def urllib_transport(method: str, url: str, headers: Dict[str, str], body: Optional[bytes]) -> Tuple[int, bytes]:
    from . import net  # GETs (and the token refresh) retried on a weak line; slow answers are waited for
    idem = method.upper() == "GET" or url.startswith(TOKEN_URL)
    try:
        r = net.request(method, url, headers, body, idempotent=idem, attempts=None if idem else 1, stall=60,
                        what="YouTube")
    except OSError as e:
        raise YTError(f"network: {e}", "network") from e
    return r.status, r.body


# ------------------------------------------------------------------ config
def load_client_config(cdir: Optional[Path] = None) -> Optional[Dict[str, str]]:
    """OAuth client from env or a JSON file (Google's downloaded ``{"installed": {...}}`` or a flat dict)."""
    cid, sec = os.environ.get("KHORDEGIR_YT_CLIENT_ID"), os.environ.get("KHORDEGIR_YT_CLIENT_SECRET")
    if cid:
        return {"client_id": cid.strip(), "client_secret": (sec or "").strip()}
    f = Path(os.environ.get("KHORDEGIR_YT_CLIENT_FILE") or Path(cdir or creator_dir()) / "youtube-client.json")
    try:
        j = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    j = j.get("installed") or j.get("web") or j
    if not isinstance(j, dict) or not j.get("client_id"):
        return None
    return {"client_id": str(j["client_id"]).strip(), "client_secret": str(j.get("client_secret") or "").strip()}


def _num(x: Any) -> Optional[float]:
    try:
        f = float(x)
    except (TypeError, ValueError):
        return None
    return int(f) if f.is_integer() else f


def _iso_duration_s(d: str) -> Optional[int]:
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", d or "")
    if not m:
        return None
    dd, h, mi, s = (int(x or 0) for x in m.groups())
    return dd * 86400 + h * 3600 + mi * 60 + s


class YouTubeStats:
    def __init__(self, cdir: Optional[Path] = None, transport: Optional[Transport] = None,
                 clock: Callable[[], float] = time.time, today: Optional[Callable[[], date]] = None):
        self.dir = Path(cdir or creator_dir())
        self.http = transport or urllib_transport
        self.clock = clock
        self.today = today or (lambda: datetime.fromtimestamp(self.clock()).date())
        self._pending: Dict[str, Dict[str, str]] = {}  # OAuth state → {verifier, redirect_uri}
        self._lock = threading.Lock()
        self._access: Optional[Tuple[str, float]] = None

    # ---------------- files
    @property
    def token_file(self) -> Path:
        return self.dir / "youtube-token.json"

    @property
    def cache_file(self) -> Path:
        return self.dir / "youtube-cache.json"

    @property
    def manual_file(self) -> Path:
        return self.dir / "manual-stats.json"

    def client(self) -> Optional[Dict[str, str]]:
        return load_client_config(self.dir)

    def _token(self) -> Optional[Dict[str, Any]]:
        try:
            t = json.loads(self.token_file.read_text(encoding="utf-8"))
            return t if t.get("refresh_token") else None
        except (OSError, ValueError):
            return None

    def status(self) -> Dict[str, Any]:
        cache = self.read_cache()
        return {"configured": self.client() is not None, "connected": self._token() is not None,
                "channel": (cache or {}).get("channel", {}).get("title") if cache and cache.get("source") == "youtube" else None,
                "fetched_at": (cache or {}).get("fetched_at"), "error": (cache or {}).get("error"),
                "manual": self.manual_file.exists(), "scopes": SCOPES}

    # ---------------- OAuth (installed app, loopback + PKCE)
    def auth_url(self, redirect_uri: str) -> str:
        cfg = self.client()
        if not cfg:
            raise YTError("YouTube is not configured: add .creator/youtube-client.json or KHORDEGIR_YT_CLIENT_ID", "not_configured")
        verifier = secrets.token_urlsafe(64)[:96]
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
        state = secrets.token_urlsafe(24)
        with self._lock:
            self._pending = {k: v for k, v in self._pending.items() if self.clock() - float(v["t"]) < 900}
            self._pending[state] = {"verifier": verifier, "redirect_uri": redirect_uri, "t": str(self.clock())}
        q = {"client_id": cfg["client_id"], "redirect_uri": redirect_uri, "response_type": "code", "scope": " ".join(SCOPES),
             "access_type": "offline", "prompt": "consent", "state": state, "code_challenge": challenge,
             "code_challenge_method": "S256", "include_granted_scopes": "true"}
        return AUTH_URL + "?" + urllib.parse.urlencode(q)

    def _post_form(self, url: str, data: Dict[str, str]) -> Dict[str, Any]:
        st, body = self.http("POST", url, {"Content-Type": "application/x-www-form-urlencoded"},
                             urllib.parse.urlencode(data).encode())
        try:
            j = json.loads(body or b"{}")
        except ValueError:
            j = {}
        if st >= 400:
            raise YTError(f"{url.rsplit('/', 1)[-1]}: {j.get('error_description') or j.get('error') or st}",
                          "invalid_grant" if j.get("error") == "invalid_grant" else "auth", st)
        return j

    def finish_auth(self, code: str, state: str) -> Dict[str, Any]:
        with self._lock:
            p = self._pending.pop(state, None)
        if not p:
            raise YTError("unknown or expired OAuth state — start Connect again", "state")
        cfg = self.client() or {}
        j = self._post_form(TOKEN_URL, {"code": code, "client_id": cfg.get("client_id", ""), "client_secret": cfg.get("client_secret", ""),
                                        "redirect_uri": p["redirect_uri"], "grant_type": "authorization_code",
                                        "code_verifier": p["verifier"]})
        if not j.get("refresh_token"):
            raise YTError("Google returned no refresh token — remove the app at myaccount.google.com/permissions and connect again", "auth")
        save_json_atomic(self.token_file, {"refresh_token": j["refresh_token"], "scope": j.get("scope", ""),
                                           "created": int(self.clock())}, private=True)
        if j.get("access_token"):
            self._access = (j["access_token"], self.clock() + float(j.get("expires_in") or 3600) - 60)
        return {"ok": True}

    def access_token(self) -> str:
        if self._access and self._access[1] > self.clock():
            return self._access[0]
        tok, cfg = self._token(), self.client()
        if not tok:
            raise YTError("not connected", "not_connected")
        if not cfg:
            raise YTError("not configured", "not_configured")
        try:
            j = self._post_form(TOKEN_URL, {"refresh_token": tok["refresh_token"], "client_id": cfg["client_id"],
                                            "client_secret": cfg.get("client_secret", ""), "grant_type": "refresh_token"})
        except YTError as e:
            if e.code == "invalid_grant":  # revoked or expired (test-mode tokens expire after 7 days) → reconnect
                self.token_file.unlink(missing_ok=True)
                raise YTError("Google access expired or was revoked — connect again", "not_connected", e.status) from e
            raise
        self._access = (j["access_token"], self.clock() + float(j.get("expires_in") or 3600) - 60)
        return self._access[0]

    def disconnect(self) -> Dict[str, Any]:
        tok = self._token()
        if tok:
            try:
                self.http("POST", REVOKE_URL, {"Content-Type": "application/x-www-form-urlencoded"},
                          urllib.parse.urlencode({"token": tok["refresh_token"]}).encode())
            except YTError:
                pass
        self.token_file.unlink(missing_ok=True)
        self._access = None
        c = self.read_cache()
        if c and c.get("source") == "youtube":
            self.cache_file.unlink(missing_ok=True)
        return {"ok": True}

    # ---------------- API calls
    def _get(self, base: str, params: Dict[str, Any]) -> Dict[str, Any]:
        url = base + "?" + urllib.parse.urlencode(params)
        st, body = self.http("GET", url, {"Authorization": "Bearer " + self.access_token(), "Accept": "application/json"}, None)
        try:
            j = json.loads(body or b"{}")
        except ValueError:
            j = {}
        if st == 401:
            self._access = None
            raise YTError("unauthorised (token rejected)", "auth", st)
        if st >= 400:
            err = j.get("error") or {}
            reason = ((err.get("errors") or [{}])[0].get("reason")) if isinstance(err, dict) else None
            msg = err.get("message") if isinstance(err, dict) else str(err)
            raise YTError(f"{base.rsplit('/', 1)[-1]} {st}: {msg or reason or 'error'}", reason or "api", st)
        return j

    def _report(self, start: date, end: date, metrics: str, **kw: Any) -> Dict[str, Any]:
        p = {"ids": "channel==MINE", "startDate": start.isoformat(), "endDate": end.isoformat(), "metrics": metrics}
        p.update({k: v for k, v in kw.items() if v is not None})
        return self._get(ANALYTICS_API, p)

    @staticmethod
    def _rows(rep: Dict[str, Any]) -> List[Dict[str, Any]]:
        names = [h.get("name") for h in rep.get("columnHeaders") or []]
        return [dict(zip(names, r)) for r in rep.get("rows") or []]

    def fetch(self) -> Dict[str, Any]:
        """One full snapshot (Data API ≈ 3 quota units; Analytics: 3 + one per recent video for the 48-h views)."""
        today = self.today()
        ch = self._get(DATA_API + "/channels", {"part": "snippet,statistics,contentDetails", "mine": "true"})
        items = ch.get("items") or []
        if not items:
            raise YTError("this Google account has no YouTube channel", "no_channel")
        c0 = items[0]
        stt = c0.get("statistics") or {}
        channel = {"id": c0.get("id"), "title": (c0.get("snippet") or {}).get("title", ""),
                   "thumb": (((c0.get("snippet") or {}).get("thumbnails") or {}).get("default") or {}).get("url"),
                   "subs": None if stt.get("hiddenSubscriberCount") else _num(stt.get("subscriberCount")),
                   "views": _num(stt.get("viewCount")), "videos": _num(stt.get("videoCount"))}
        uploads = ((c0.get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads")
        videos: List[Dict[str, Any]] = []
        if uploads:
            pl = self._get(DATA_API + "/playlistItems", {"part": "contentDetails", "playlistId": uploads, "maxResults": RECENT_VIDEOS})
            ids = [(i.get("contentDetails") or {}).get("videoId") for i in pl.get("items") or []]
            ids = [i for i in ids if i]
            if ids:
                vs = self._get(DATA_API + "/videos", {"part": "snippet,statistics,contentDetails", "id": ",".join(ids)})
                for v in vs.get("items") or []:
                    sn, s2 = v.get("snippet") or {}, v.get("statistics") or {}
                    videos.append({"id": v.get("id"), "title": sn.get("title", ""), "published": (sn.get("publishedAt") or "")[:10],
                                   "thumb": ((sn.get("thumbnails") or {}).get("medium") or {}).get("url"),
                                   "duration_s": _iso_duration_s((v.get("contentDetails") or {}).get("duration", "")),
                                   "views": _num(s2.get("viewCount")) or 0, "likes": _num(s2.get("likeCount")),
                                   "comments": _num(s2.get("commentCount"))})
        videos.sort(key=lambda v: v["published"], reverse=True)
        snap: Dict[str, Any] = {"source": "youtube", "fetched_at": int(self.clock()), "channel": channel, "videos": videos,
                                "period": {}, "daily": [], "warnings": []}
        try:
            self._analytics(snap, today)
        except YTError as e:  # Analytics is optional: Data API stats still make the page useful
            snap["warnings"].append(f"analytics: {e}")
        return snap

    def _analytics(self, snap: Dict[str, Any], today: date) -> None:
        end = today
        m = "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained,subscribersLost"
        for key, days in (("d7", 7), ("d28", 28)):
            rows = self._rows(self._report(end - timedelta(days=days - 1), end, m))
            r = rows[0] if rows else {}
            snap["period"][key] = {"views": _num(r.get("views")), "minutes": _num(r.get("estimatedMinutesWatched")),
                                   "avg_view_duration": _num(r.get("averageViewDuration")),
                                   "avg_view_pct": _num(r.get("averageViewPercentage")),
                                   "subs_gained": _num(r.get("subscribersGained")), "subs_lost": _num(r.get("subscribersLost"))}
        daily = self._rows(self._report(end - timedelta(days=27), end, "views,subscribersGained", dimensions="day", sort="day"))
        snap["daily"] = [{"date": r.get("day"), "views": _num(r.get("views")), "subs": _num(r.get("subscribersGained"))} for r in daily]
        vids = snap["videos"]
        if not vids:
            return
        first = min((v["published"] for v in vids if v["published"]), default=end.isoformat())
        rep = self._rows(self._report(date.fromisoformat(first), end,
                                      "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained",
                                      dimensions="video", filters="video==" + ",".join(v["id"] for v in vids),
                                      sort="-views", maxResults=len(vids)))
        by = {r.get("video"): r for r in rep}
        for v in vids:
            r = by.get(v["id"])
            if r:
                v.update(watch_minutes=_num(r.get("estimatedMinutesWatched")), avg_view_duration=_num(r.get("averageViewDuration")),
                         avg_view_pct=_num(r.get("averageViewPercentage")), subs_gained=_num(r.get("subscribersGained")))
        for v in vids:  # first-48-hour views (publish day + next day); only once that window has ended
            try:
                p = date.fromisoformat(v["published"])
            except ValueError:
                continue
            if (end - p).days < 2:
                continue
            rows = self._rows(self._report(p, p + timedelta(days=1), "views", filters="video==" + v["id"]))
            if rows:
                v["views_48h"] = _num(rows[0].get("views")) or 0

    # ---------------- cache
    def read_cache(self) -> Optional[Dict[str, Any]]:
        try:
            return json.loads(self.cache_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def get_stats(self, max_age: float = 900, force: bool = False) -> Dict[str, Any]:
        """Cached snapshot; refetch when older than ``max_age`` s (or ``force``). Never raises: errors are reported in
        ``error`` next to the last good snapshot, or the manual/CSV snapshot when YouTube isn't connected."""
        cache = self.read_cache()
        if self._token() and self.client():
            if not force and cache and cache.get("source") == "youtube" and self.clock() - float(cache.get("fetched_at") or 0) < max_age:
                return {**cache, "cached": True}
            try:
                snap = self.fetch()
                save_json_atomic(self.cache_file, snap)
                return {**snap, "cached": False, "fresh": True}
            except YTError as e:
                err = {"code": e.code, "message": str(e), "at": int(self.clock())}
                if cache and cache.get("source") == "youtube":
                    cache["error"] = err
                    save_json_atomic(self.cache_file, cache)
                    return {**cache, "cached": True}
                base = self.manual() or {"source": "none", "channel": {}, "videos": []}
                return {**base, "error": err}
        return {**(self.manual() or {"source": "none", "channel": {}, "videos": []}), "cached": True}

    # ---------------- offline fallback
    def manual(self) -> Optional[Dict[str, Any]]:
        try:
            return json.loads(self.manual_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def save_manual(self, body: Dict[str, Any]) -> Dict[str, Any]:
        """Manual entry ``{channel: {subs, views, videos}, videos: [...]}`` merged with what was saved before."""
        cur = self.manual() or {"source": "manual", "channel": {}, "videos": [], "period": {}}
        ch = body.get("channel") or {}
        for k in ("subs", "views", "videos"):
            if ch.get(k) not in (None, ""):
                v = _num(str(ch[k]).replace(",", "").replace("٬", ""))
                if v is None or v < 0:
                    raise ValueError(f"{k}: not a number")
                cur["channel"][k] = v
        if ch.get("title"):
            cur["channel"]["title"] = str(ch["title"])[:120]
        if isinstance(body.get("videos"), list):
            cur["videos"] = merge_videos(cur.get("videos") or [], [clean_video(v) for v in body["videos"]])
        if isinstance(body.get("period"), dict):
            cur["period"] = body["period"]
        cur["source"] = body.get("source") or cur.get("source") or "manual"
        cur["fetched_at"] = int(self.clock())
        save_json_atomic(self.manual_file, cur)
        return cur

    def import_csv(self, text: str) -> Dict[str, Any]:
        vids, total = parse_studio_csv(text)
        body: Dict[str, Any] = {"videos": vids, "source": "csv"}
        if total.get("subs_gained") is not None or total.get("views") is not None:
            body["period"] = {"export": total}
        snap = self.save_manual(body)
        return {"ok": True, "videos": len(vids), "snapshot": snap}


def clean_video(v: Dict[str, Any]) -> Dict[str, Any]:
    out: Dict[str, Any] = {"id": str(v.get("id") or v.get("title") or "")[:80], "title": str(v.get("title") or "")[:200],
                           "published": str(v.get("published") or "")[:10]}
    for k in ("views", "likes", "comments", "views_48h", "avg_view_pct", "avg_view_duration", "watch_minutes", "subs_gained"):
        if v.get(k) not in (None, ""):
            out[k] = _num(v[k])
    if out["published"]:
        try:
            date.fromisoformat(out["published"])
        except ValueError:
            out["published"] = ""
    return out


def merge_videos(old: List[Dict[str, Any]], new: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    by = {v["id"]: dict(v) for v in old if v.get("id")}
    for v in new:
        if v.get("id"):
            by[v["id"]] = {**by.get(v["id"], {}), **{k: x for k, x in v.items() if x not in (None, "")}}
    return sorted(by.values(), key=lambda v: v.get("published") or "", reverse=True)


# YouTube Studio → Analytics → Advanced mode → Export → "Comma-separated values" → Table data.csv
_CSV_COLS = {
    "id": ["content", "video", "محتوا", "ویدیو"],
    "title": ["video title", "عنوان ویدیو", "عنوان"],
    "published": ["video publish time", "publish time", "زمان انتشار ویدیو", "زمان انتشار"],
    "views": ["views", "بازدیدها", "بازدید"],
    "watch_hours": ["watch time (hours)", "زمان تماشا (ساعت)"],
    "subs_gained": ["subscribers", "subscribers gained", "مشترکین", "مشترک‌ها", "مشترکان"],
    "avg_view_duration": ["average view duration", "میانگین مدت بازدید", "میانگین مدت تماشا"],
    "avg_view_pct": ["average percentage viewed (%)", "average percentage viewed", "میانگین درصد مشاهده‌شده (%)"],
    "likes": ["likes", "پسندها", "لایک‌ها"],
    "comments": ["comments added", "comments", "نظرات اضافه‌شده", "نظرها"],
}


def _clock_s(x: str) -> Optional[int]:
    parts = [p for p in str(x).strip().split(":") if p != ""]
    if not parts or not all(p.isdigit() for p in parts):
        n = _num(x)
        return int(n) if n is not None else None
    s = 0
    for p in parts:
        s = s * 60 + int(p)
    return s


def _csv_date(x: str) -> str:
    x = str(x or "").strip()
    for fmt in ("%b %d, %Y", "%B %d, %Y", "%Y-%m-%d", "%d %b %Y", "%m/%d/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(x, fmt).date().isoformat()
        except ValueError:
            continue
    m = re.match(r"(\d{4}-\d{2}-\d{2})", x)
    return m.group(1) if m else ""


def parse_studio_csv(text: str) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Parse a YouTube Studio "Table data.csv" (per-video rows + a "Total" row). Unknown columns are ignored."""
    text = text.lstrip("\ufeff")
    fa = str.maketrans("۰۱۲۳۴۵۶۷۸۹٫٬", "0123456789.,")
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        raise ValueError("empty CSV")
    head = [h.strip().lower() for h in rows[0]]
    col: Dict[str, int] = {}
    for key, names in _CSV_COLS.items():
        for n in names:
            if n in head:
                col[key] = head.index(n)
                break
    if "views" not in col or not ({"id", "title"} & set(col)):
        raise ValueError("not a YouTube Studio table export (needs Content/Video title and Views columns)")
    vids, total = [], {}
    for r in rows[1:]:
        if not any(c.strip() for c in r):
            continue
        g = lambda k: (r[col[k]].translate(fa).strip() if k in col and col[k] < len(r) else "")  # noqa: E731
        num = lambda k: _num(g(k).replace(",", "").replace("%", "")) if g(k) else None  # noqa: E731
        rec: Dict[str, Any] = {"id": g("id") or g("title"), "title": g("title") or g("id"), "published": _csv_date(g("published"))}
        rec["views"] = num("views")
        for k in ("likes", "comments", "subs_gained", "avg_view_pct"):
            if num(k) is not None:
                rec[k] = num(k)
        if g("avg_view_duration"):
            rec["avg_view_duration"] = _clock_s(g("avg_view_duration"))
        if num("watch_hours") is not None:
            rec["watch_minutes"] = round(num("watch_hours") * 60, 1)
        if rec["id"].lower() in ("total", "مجموع", "جمع کل", "کل"):
            total = {k: v for k, v in rec.items() if k not in ("id", "title", "published")}
            continue
        vids.append(clean_video(rec))
    return vids, total
