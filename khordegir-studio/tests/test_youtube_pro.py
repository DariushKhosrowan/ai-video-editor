"""YouTube Pro: effortless login (loopback + PKCE, silent refresh, Testing-mode expiry, scope upgrades), the guided
setup, resumable uploads that survive a crash, the duplicate guard, channel slot collisions, pre-flight on the real file,
chapters + captions timed from the narration, the processing check, analytics parsing, the exports registry and the
Studio routes. Google is mocked (``youtube.http``); media checks use tiny real ffmpeg clips."""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import stat
import subprocess
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

from khordegir import exports as ex
from khordegir import live_publish as lp
from khordegir import youtube as yt
from khordegir import youtube_analytics as ya
from khordegir import youtube_preflight as pf
from khordegir import youtube_setup as ys
from khordegir import youtube_timing as tim
from khordegir.cli import main

ROOT = Path(__file__).resolve().parents[1]
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # the loopback redirect never goes through a proxy
UTC = dt.timezone.utc
HAS_FF = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))
ff = pytest.mark.skipif(not HAS_FF, reason="ffmpeg not installed")
CLIENT = {"installed": {"client_id": "123-abc.apps.googleusercontent.com", "client_secret": "s3", "project_id": "mm",
                        "auth_uri": "https://accounts.google.com/o/oauth2/auth", "token_uri": "https://oauth2.googleapis.com/token",
                        "redirect_uris": ["http://localhost"]}}
CHANNEL = {"items": [{"id": "UC1", "snippet": {"title": "Mazda Podcast", "customUrl": "@mazdapodcast",
                                                "thumbnails": {"default": {"url": "https://yt3.example/a.jpg"}}},
                      "statistics": {"subscriberCount": "1234"}, "contentDetails": {"relatedPlaylists": {"uploads": "UU1"}}}]}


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
    monkeypatch.setenv("KHORDEGIR_ASR", "off")
    monkeypatch.setattr(yt, "POLL_INTERVAL", 0)
    return tmp_path


def _client_saved():
    yt._write_private(yt.secret_file(), CLIENT)


def _token(**kw):
    tok = {"access_token": "tok", "refresh_token": "r1", "expires_at": 9e12, "scope": " ".join(yt.SCOPES), "obtained_at": time.time()}
    tok.update(kw)
    yt._write_private(yt.token_file(), tok)


def _clip(path: Path, seconds: float = 3, size: str = "1280x720", audio: str = "sine=frequency=330") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c=black:s={size}:r=30:d={seconds}",
                    "-f", "lavfi", "-i", f"{audio}:duration={seconds}", "-shortest", "-c:v", "libx264", "-preset", "ultrafast",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", str(path)], check=True)
    return path


class Google:
    """A configurable fake of Google's OAuth + Data API + Analytics API."""

    def __init__(self, videos=None, refresh_status=200, refresh_body=None):
        self.calls = []
        self.videos = videos or []
        self.refresh_status, self.refresh_body = refresh_status, refresh_body
        self.received = 0
        self.put_401_once = False
        self.reports = {}
        self.pls = []          # the channel's playlists: {"id", "title", "items"}

    def __call__(self, method, url, headers=None, data=None, timeout=300):
        h = dict(headers or {})
        self.calls.append((method, url, h, data))
        if url.startswith("https://oauth2.googleapis.com/token"):
            body = urllib.parse.parse_qs((data or b"").decode())
            if body.get("grant_type") == ["authorization_code"]:
                if body.get("code") == ["khordegir-probe"]:
                    return 400, {}, b'{"error": "invalid_grant"}'
                assert body.get("code_verifier") and body.get("code") == ["CODE1"]
                return 200, {}, json.dumps({"access_token": "acc1", "refresh_token": "ref1", "expires_in": 3599,
                                            "scope": " ".join(yt.SCOPES)}).encode()
            return self.refresh_status, {}, json.dumps(self.refresh_body or {"access_token": "new", "expires_in": 3600}).encode()
        if "channels?" in url:
            return 200, {}, json.dumps(CHANNEL).encode()
        if "upload/youtube/v3/videos" in url and method == "POST":
            return 200, {"location": "https://upload.example/s1"}, b""
        if url == "https://upload.example/s1":
            if self.put_401_once and h.get("Authorization") == "Bearer tok":
                self.put_401_once = False
                return 401, {}, b'{"error": {"message": "expired"}}'
            total = int(h["Content-Range"].split("/")[1])
            if h["Content-Range"].startswith("bytes */"):
                return (308, {"range": f"bytes=0-{self.received - 1}"} if self.received else {}, b"") if self.received < total else \
                    (200, {}, b'{"id": "VIDNEW", "status": {"privacyStatus": "private"}}')
            start = int(h["Content-Range"].split()[1].split("-")[0])
            assert start == self.received, (start, self.received)
            self.received += len(data or b"")
            if self.received < total:
                return 308, {"range": f"bytes=0-{self.received - 1}"}, b""
            return 200, {}, b'{"id": "VIDNEW", "status": {"privacyStatus": "private"}}'
        if "upload/youtube/v3/captions" in url:
            return 200, {}, b'{"id": "CAP1"}'
        if "thumbnails/set" in url:
            return 200, {}, b"{}"
        if "/playlists?" in url and method == "POST":
            pid = "PL1" if not self.pls else f"PL{len(self.pls) + 1}"
            self.pls.append({"id": pid, "title": json.loads(data)["snippet"]["title"], "items": 0})
            return 200, {}, json.dumps({"id": pid}).encode()
        if "/playlists?" in url:
            return 200, {}, json.dumps({"items": [{"id": x["id"], "snippet": {"title": x["title"]},
                                                   "contentDetails": {"itemCount": x["items"]}} for x in self.pls]}).encode()
        if "/playlistItems?" in url and method == "POST":
            return 200, {}, b'{"id": "PI1"}'
        if "/playlistItems?" in url:
            return 200, {}, json.dumps({"items": [{"contentDetails": {"videoId": v["id"]}} for v in self.videos]}).encode()
        if "/videos?" in url and "processingDetails" in url:
            st = getattr(self, "proc", {"uploadStatus": "processed"})
            return 200, {}, json.dumps({"items": [{"id": "VIDNEW", "status": st, "processingDetails": {}}]}).encode()
        if "/videos?" in url:
            return 200, {}, json.dumps({"items": self.videos}).encode()
        if url.startswith(yt.ANALYTICS):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
            key = (q.get("dimensions") or [""])[0]
            r = self.reports.get(key)
            if isinstance(r, Exception) or r == "quota":
                return 403, {}, b'{"error": {"message": "quota", "errors": [{"reason": "quotaExceeded"}]}}'
            return 200, {}, json.dumps(r or {"columnHeaders": [], "rows": []}).encode()
        return 404, {}, b'{"error": {"message": "unexpected ' + url.encode() + b'"}}'


def _vid(id_, title, publish_at="", privacy="public", published="2026-12-01T20:00:00Z", views=10):
    return {"id": id_, "snippet": {"title": title, "publishedAt": published}, "status": {"privacyStatus": privacy, "publishAt": publish_at,
                                                                                       "uploadStatus": "processed"},
            "contentDetails": {"duration": "PT12M30S"}, "statistics": {"viewCount": str(views)}}


# ------------------------------------------------------------------ login + refresh
def test_login_loopback_pkce_stores_token_privately_and_channel(monkeypatch):
    _client_saved()
    g = Google()
    monkeypatch.setattr(yt, "http", g)
    urls = []
    out = {}

    def run():
        out["me"] = yt.login(open_browser=False, log=lambda m: None, on_url=urls.append, timeout=20)
    t = threading.Thread(target=run)
    t.start()
    for _ in range(100):
        if urls:
            break
        time.sleep(0.05)
    q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(urls[0]).query))
    assert q["code_challenge_method"] == "S256" and q["access_type"] == "offline" and q["include_granted_scopes"] == "true"
    assert set(q["scope"].split()) == set(yt.SCOPES) and q["redirect_uri"].startswith("http://127.0.0.1:")
    page = DIRECT.open(f"{q['redirect_uri']}/?state={q['state']}&code=CODE1", timeout=5).read().decode()
    t.join(10)
    assert "Connected" in page and out["me"]["title"] == "Mazda Podcast" and out["me"]["avatar"].endswith("a.jpg")
    tok = json.loads(yt.token_file().read_text())
    assert tok["refresh_token"] == "ref1" and tok["obtained_at"] > 0
    if os.name == "posix":
        assert stat.S_IMODE(yt.token_file().stat().st_mode) == 0o600
    st = yt.connection_status()
    assert st["state"] == "connected" and st["title"] == "Mazda Podcast" and "upgrade" not in st


def test_login_reports_consent_errors_in_plain_words(monkeypatch):
    _client_saved()
    monkeypatch.setattr(yt, "http", Google())
    urls, err = [], {}

    def run():
        try:
            yt.login(open_browser=False, log=lambda m: None, on_url=urls.append, timeout=20)
        except yt.YouTubeError as e:
            err["e"] = str(e)
    t = threading.Thread(target=run)
    t.start()
    while not urls:
        time.sleep(0.05)
    q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(urls[0]).query))
    DIRECT.open(f"{q['redirect_uri']}/?state={q['state']}&error=access_denied", timeout=5).read()
    t.join(10)
    assert "test user" in err["e"]


def test_silent_refresh_and_testing_mode_expiry(monkeypatch):
    _client_saved()
    _token(expires_at=0)
    g = Google()
    monkeypatch.setattr(yt, "http", g)
    assert yt.access_token() == "new"                                       # silent refresh
    assert json.loads(yt.token_file().read_text())["refresh_token"] == "r1"
    # Testing mode: Google refuses the refresh token 7 days after consent
    _token(expires_at=0, obtained_at=time.time() - 7 * 86400 - 60)
    monkeypatch.setattr(yt, "http", Google(refresh_status=400, refresh_body={"error": "invalid_grant", "error_description": "Token has been expired or revoked."}))
    with pytest.raises(yt.ReconnectNeeded) as e:
        yt.access_token()
    assert e.value.reason == "testing_expired" and "In production" in str(e.value) and "Publish app" in str(e.value)
    st = yt.connection_status()
    assert st["state"] == "needs_reconnect" and st["reason"] == "testing_expired"
    # revoked by the user (2 days old): a plain reconnect message, not the Testing story
    _token(expires_at=0, obtained_at=time.time() - 2 * 86400)
    with pytest.raises(yt.ReconnectNeeded) as e:
        yt.access_token()
    assert e.value.reason == "revoked" and "Connect YouTube" in str(e.value)
    # a transient error is NOT a reconnect
    _token(expires_at=0)
    monkeypatch.setattr(yt, "http", Google(refresh_status=503, refresh_body={"error": "backendError"}))
    with pytest.raises(yt.YouTubeError) as e:
        yt.access_token()
    assert not isinstance(e.value, yt.ReconnectNeeded) and yt.connection_status()["state"] != "needs_reconnect"


def test_status_states_and_scope_upgrade(monkeypatch):
    assert yt.connection_status()["state"] == "not_set_up"
    _client_saved()
    assert yt.connection_status()["state"] == "not_connected"
    monkeypatch.setattr(yt, "http", Google())
    old = {"access_token": "tok", "refresh_token": "r", "expires_at": 9e12}        # a token from before Analytics / captions
    yt._write_private(yt.token_file(), old)
    st = yt.connection_status()
    assert st["state"] == "connected" and set(st["upgrade"]) == {yt.SCOPES[2], yt.SCOPES[3]} and "Analytics" in st["message"]
    with pytest.raises(yt.ScopeMissing):
        ya.report(28)
    with pytest.raises(yt.ScopeMissing):
        yt.upload_captions("V1", Path(__file__))


# ------------------------------------------------------------------ setup
def test_setup_checks_finds_and_saves_client_file(tmp_path, monkeypatch):
    dl = tmp_path / "Downloads"
    dl.mkdir()
    monkeypatch.setenv("KHORDEGIR_DOWNLOADS", str(dl))
    (dl / "client_secret_web.json").write_text(json.dumps({"web": CLIENT["installed"]}))
    time.sleep(0.01)
    (dl / "client_secret_desktop.json").write_text(json.dumps(CLIENT))
    found = ys.find_client_files([dl])
    assert [f["name"] for f in found] == ["client_secret_desktop.json", "client_secret_web.json"]
    assert found[0]["ok"] and not found[1]["ok"] and "Desktop app" in found[1]["problem"]
    assert not ys.check_client("{not json")["ok"]
    assert "service-account" in " ".join(ys.check_client(json.dumps({"type": "service_account"}))["errors"])
    monkeypatch.setattr(yt, "http", Google())
    r = ys.save_client(json.dumps(CLIENT), probe=True)
    assert r["verified"] is True and yt.secret_file().is_file()
    _token()
    other = json.loads(json.dumps(CLIENT))
    other["installed"]["client_id"] = "999-x.apps.googleusercontent.com"
    assert ys.save_client(json.dumps(other))["token_cleared"] and not yt.token_file().exists()
    with pytest.raises(yt.YouTubeError, match="Desktop app"):
        ys.save_client(json.dumps({"web": CLIENT["installed"]}))
    doc = ys.setup_doc()
    urls = " ".join(s["url"] for s in doc["steps"])
    assert "projectcreate" in urls and "auth/branding" in urls and "auth/audience" in urls and "youtube.googleapis.com" in urls and "youtubeanalytics.googleapis.com" in urls
    assert "auth/overview/personal" in json.dumps(doc["alternative"]) and "client_user_mismatch" in json.dumps(doc["alternative"])


# ------------------------------------------------------------------ resumable upload, silent refresh mid-upload
def _meta(tmp_path, size=600 * 1024):
    v = tmp_path / "final.mp4"
    v.write_bytes(os.urandom(size))
    return {"video": str(v), "title": "T", "description": "", "tags": [], "category_id": "27", "default_language": "en",
            "default_audio_language": "en", "privacy": "private", "made_for_kids": False, "contains_synthetic_media": False,
            "publish_at": "", "notify_subscribers": True}


def test_upload_resumes_after_crash_and_refreshes_mid_upload(tmp_path, monkeypatch):
    _client_saved()
    _token()
    monkeypatch.setattr(yt, "CHUNK", 256 * 1024)
    g = Google()
    monkeypatch.setattr(yt, "http", g)
    meta = _meta(tmp_path)
    real = g.__call__
    n = {"put": 0}

    def crashing(method, url, headers=None, data=None, timeout=300):
        if url == "https://upload.example/s1" and data:
            n["put"] += 1
            if n["put"] == 2:
                raise KeyboardInterrupt("power cut")       # the app dies mid-upload
        return real(method, url, headers, data, timeout)
    monkeypatch.setattr(yt, "http", crashing)
    with pytest.raises(KeyboardInterrupt):
        yt.upload_video(meta)
    sf = yt.session_file(Path(meta["video"]))
    assert sf.is_file() and json.loads(sf.read_text())["location"] == "https://upload.example/s1"
    assert g.received == 256 * 1024
    # restart: the session URL is reused, the upload continues at byte 262144; a 401 on the way refreshes silently
    monkeypatch.setattr(yt, "http", g)
    g.put_401_once = True
    yt._write_private(yt.token_file(), dict(json.loads(yt.token_file().read_text()), access_token="tok"))
    logs = []
    v = yt.upload_video(meta, log=logs.append)
    assert v["id"] == "VIDNEW" and g.received == 600 * 1024 and not sf.exists()
    assert any("resuming" in m for m in logs)
    assert sum(1 for c in g.calls if "upload/youtube/v3/videos" in c[1]) == 1          # one session, never a second upload
    assert any(c[1].startswith("https://oauth2") for c in g.calls)                    # the 401 refreshed the token


# ------------------------------------------------------------------ the one-click publish
def _episode(studio, title="Medieval Christmas | Calm History for Bedtime", say_extra=""):
    from PIL import Image
    import yaml
    ep = studio / "videos" / "medieval-christmas-en"
    ep.mkdir(parents=True, exist_ok=True)
    slides = [{"template": "t", "say": "Welcome. Settle in by the warm fire tonight." + say_extra, "chapter_title": "WELCOME", "duration": 12},
              {"template": "t", "say": "The hall was full of smoke and song, and the bread was dark and good.", "chapter_title": "THE HALL", "duration": 14},
              {"template": "t", "say": "Outside, snow fell on the quiet fields until morning came.", "chapter_title": "THE FIELDS", "duration": 14}]
    doc = {"title": "Medieval Christmas", "slides": slides,
           "youtube": {"title": title, "description": "Welcome.\n\nChapters\n00:00 Welcome\n01:00 The Hall\n02:00 The Fields\n\nSources\nhttps://x",
                       "tags": ["calm history"], "chapters": ["00:00 Welcome", "01:00 The Hall", "02:00 The Fields"]}}
    (ep / "video.yaml").write_text(yaml.safe_dump(doc, allow_unicode=True), encoding="utf-8")
    Image.new("RGB", (1280, 720), (40, 30, 20)).save(ep / "thumbnail.jpg")
    return ep


def test_duplicate_guard_local_and_on_channel(studio, monkeypatch):
    ep = _episode(studio)
    (ep / "final.mp4").write_bytes(b"\0" * 1000)
    _client_saved()
    _token()
    (ep / "youtube-upload.json").write_text(json.dumps({"video_id": "OLD", "url": "https://youtu.be/OLD", "complete": True}))
    monkeypatch.setattr(yt, "http", Google())
    with pytest.raises(yt.DuplicateUpload, match="already on YouTube"):
        yt.publish(ep, root=studio, log=lambda m: None, preflight=False, timing=False)
    (ep / "youtube-upload.json").unlink()
    g = Google(videos=[_vid("ONCH", "Medieval Christmas | Calm History for Bedtime", privacy="private")])
    monkeypatch.setattr(yt, "http", g)
    with pytest.raises(yt.DuplicateUpload, match="youtu.be/ONCH"):
        yt.publish(ep, when="2031-01-05T20:00:00Z", root=studio, log=lambda m: None, preflight=False, timing=False)
    res = yt.publish(ep, when="2031-01-05T20:00:00Z", root=studio, log=lambda m: None, preflight=False, timing=False, force=True)
    assert res["video_id"] == "VIDNEW"
    assert json.loads((ep / "youtube-upload.json").read_text())["complete"] is True
    # Studio: the same guard, with an "Upload again" path
    class App:
        pdir = ep
    r = lp.publish(App, {"mode": "upload"})
    assert r["ok"] is False and r["duplicate"] and "Upload again" in r["error"]


def _stub(id_, title):
    v = _vid(id_, title, privacy="private")
    v["status"]["uploadStatus"] = "uploaded"
    v["contentDetails"]["duration"] = "P0D"
    return v


def test_interrupted_upload_on_channel_is_continued_not_called_a_duplicate(studio, monkeypatch):
    """A resumable upload shows on the channel as soon as it starts; after a dropped line, Publish/Resume continues it
    instead of refusing it as "a video with this title is already on the channel"."""
    ep = _episode(studio)
    (ep / "final.mp4").write_bytes(b"\0" * (600 * 1024))
    _client_saved()
    _token()
    title = "Medieval Christmas | Calm History for Bedtime"
    g = Google(videos=[_stub("HALF", title)])
    monkeypatch.setattr(yt, "CHUNK", 256 * 1024)
    monkeypatch.setattr(yt, "http", g)
    sf = yt.session_file(ep / "final.mp4")
    yt._write_private(sf, {"location": "https://upload.example/s1", "video": str(ep / "final.mp4"), "size": 600 * 1024,
                           "created": __import__("time").time(), "title": title})
    g.received = 256 * 1024           # YouTube already holds the first chunk
    logs = []
    res = yt.publish(ep, when="2031-01-05T20:00:00Z", root=studio, log=logs.append, preflight=False, timing=False)
    assert res["video_id"] == "VIDNEW" and g.received == 600 * 1024
    assert any("own interrupted upload" in m for m in logs) and any("resuming" in m for m in logs)
    assert sum(1 for c in g.calls if "upload/youtube/v3/videos" in c[1] and c[0] == "POST") == 0   # never a second upload
    assert not any(c[0] == "DELETE" for c in g.calls)


def test_unfinished_upload_of_an_older_render_is_replaced(studio, monkeypatch):
    ep = _episode(studio)
    (ep / "final.mp4").write_bytes(b"\0" * 1000)
    _client_saved()
    _token()
    title = "Medieval Christmas | Calm History for Bedtime"
    g = Google(videos=[_stub("HALF", title)])
    monkeypatch.setattr(yt, "http", g)
    # a session from an earlier render of the file (other key) — it can't continue with the new bytes
    yt._write_private(yt.config_dir() / "uploads" / "final-old.json",
                      {"location": "https://upload.example/old", "video": str(ep / "final.mp4"), "size": 999, "created": 0, "title": title})
    logs = []
    res = yt.publish(ep, when="2031-01-05T20:00:00Z", root=studio, log=logs.append, preflight=False, timing=False)
    assert res["video_id"] == "VIDNEW"
    assert any(c[0] == "DELETE" and "id=HALF" in c[1] for c in g.calls)
    assert any("removed the unfinished earlier upload" in m for m in logs)


def test_finished_or_foreign_same_title_video_still_blocks(studio, monkeypatch):
    ep = _episode(studio)
    (ep / "final.mp4").write_bytes(b"\0" * 1000)
    _client_saved()
    _token()
    title = "Medieval Christmas | Calm History for Bedtime"
    monkeypatch.setattr(yt, "http", Google(videos=[_stub("HALF", title)]))   # unfinished, but no Studio session for it
    with pytest.raises(yt.DuplicateUpload, match="youtu.be/HALF"):
        yt.publish(ep, when="2031-01-05T20:00:00Z", root=studio, log=lambda m: None, preflight=False, timing=False)


def test_incomplete_read_is_a_network_error(monkeypatch):
    import http.client
    from khordegir import net

    def boom(*a, **k):
        raise http.client.IncompleteRead(b"")
    monkeypatch.setattr(net, "request", boom)
    with pytest.raises(OSError):
        yt.http("GET", "https://www.googleapis.com/youtube/v3/videos?id=x")


def test_playlist_is_reused_not_created_again(studio, monkeypatch):
    """The id in playlists/<slug>.yaml gets reset by a git pull / self-update; the Studio must find the channel's
    playlist by title instead of creating one more on every upload."""
    from khordegir import playlists as P
    ep = _episode(studio)
    (ep / "final.mp4").write_bytes(b"\0" * 1000)
    _client_saved()
    _token()
    P.save({"slug": "calm-medieval", "title": "Calm Medieval Life | History for Bedtime", "description": "d", "tags": [],
            "episodes": [{"slug": "medieval-christmas-en", "title": "Medieval Christmas"}]}, studio)
    g = Google()
    g.pls = [{"id": "PLsmall", "title": "Calm Medieval Life | History for Bedtime", "items": 1},
             {"id": "PLbig", "title": "Calm Medieval Life | History for Bedtime", "items": 5}]
    monkeypatch.setattr(yt, "http", g)
    logs = []
    pid = yt.ensure_playlist("calm-medieval", None, studio, logs.append)
    assert pid == "PLbig" and not any(c[0] == "POST" and "/playlists?" in c[1] for c in g.calls)
    assert any("delete the other copies" in m and "PLsmall" in m for m in logs)
    # the repo file is reset (git pull): the id outside the repo still finds it, still no new playlist
    pl = P.load("calm-medieval", studio)
    pl["youtube_playlist_id"] = ""
    (P.path_of("calm-medieval", studio)).write_text((P.path_of("calm-medieval", studio)).read_text().replace("PLbig", ""))
    assert yt.ensure_playlist("calm-medieval", None, studio, lambda m: None) == "PLbig"
    assert not any(c[0] == "POST" and "/playlists?" in c[1] for c in g.calls)
    # a playlist that really does not exist is created once, then reused
    g.pls = []
    a = yt.ensure_playlist("calm-medieval", None, studio, lambda m: None)
    b = yt.ensure_playlist("calm-medieval", None, studio, lambda m: None)
    assert a == b and sum(1 for c in g.calls if c[0] == "POST" and "/playlists?" in c[1]) == 1


def test_slot_taken_on_channel_moves_to_next_free_slot(studio, monkeypatch):
    ep = _episode(studio)
    (ep / "final.mp4").write_bytes(b"\0" * 1000)
    _client_saved()
    _token()
    # Mon 2031-01-06 20:00 UTC is already scheduled on the channel (a video uploaded elsewhere)
    g = Google(videos=[_vid("SCHED", "Another story | Calm History for Bedtime", publish_at="2031-01-06T20:00:00Z", privacy="private")])
    monkeypatch.setattr(yt, "http", g)
    logs = []
    res = yt.publish(ep, when="2031-01-06T20:00:00Z", root=studio, log=logs.append, preflight=False, timing=False,
                     now=dt.datetime(2031, 1, 1, tzinfo=UTC))
    assert res["publish_at"] == "2031-01-08T20:00:00Z"                       # Wednesday, the next channel slot
    body = json.loads(next(c for c in g.calls if "upload/youtube/v3/videos" in c[1])[3])
    assert body["status"]["publishAt"] == "2031-01-08T20:00:00Z"
    assert any("already taken" in m for m in logs) and any("slot" in w for w in res["warnings"])
    assert res["processing"]["state"] == "ready"


def test_processing_problems_reported_in_plain_words(studio, monkeypatch):
    _client_saved()
    _token()
    g = Google()
    g.proc = {"uploadStatus": "rejected", "rejectionReason": "duplicate"}
    monkeypatch.setattr(yt, "http", g)
    s = yt.processing_status("VIDNEW")
    assert s["state"] == "rejected" and "duplicate" in s["problem"]
    g.proc = {"uploadStatus": "failed", "failureReason": "codec"}
    assert "H.264" in yt.processing_status("VIDNEW")["problem"]
    g.proc = {"uploadStatus": "uploaded"}
    s = yt.wait_processed("VIDNEW", timeout=0, log=lambda m: None)
    assert s["state"] == "processing" and "still processing" in s["note"]


def test_publish_resumes_after_a_failed_step_without_reuploading(studio, monkeypatch):
    ep = _episode(studio)
    (ep / "final.mp4").write_bytes(b"\0" * 1000)
    _client_saved()
    _token()
    g = Google()
    real = g.__call__
    broken = {"on": True}

    def flaky(method, url, headers=None, data=None, timeout=300):
        if broken["on"] and "/playlists?" in url:
            return 500, {}, b'{"error": {"message": "backend"}}'
        return real(method, url, headers, data, timeout)
    monkeypatch.setattr(yt, "http", flaky)
    r1 = yt.publish(ep, when="2031-01-05T20:00:00Z", root=studio, log=lambda m: None, preflight=False, timing=False)
    assert any(w.startswith("playlist") for w in r1["warnings"])
    rec = json.loads((ep / "youtube-upload.json").read_text())
    assert rec["steps"]["playlist"] == "failed"
    broken["on"] = False
    (ep / "youtube-upload.json").write_text(json.dumps(dict(rec, complete=False)))   # "press Publish again"
    n_before = sum(1 for c in g.calls if "upload/youtube/v3/videos" in c[1])
    r2 = yt.publish(ep, when="2031-01-05T20:00:00Z", root=studio, log=lambda m: None, preflight=False, timing=False)
    assert r2["video_id"] == "VIDNEW" and r2.get("playlist_id") == "PL1"
    assert sum(1 for c in g.calls if "upload/youtube/v3/videos" in c[1]) == n_before   # not uploaded again


# ------------------------------------------------------------------ chapters + captions from the narration
def test_chapter_rules_and_description_swap():
    t = {"duration": 100.0, "beats": [{"beat": 1, "start": 0.0}, {"beat": 2, "start": 5.0}, {"beat": 3, "start": 40.0}, {"beat": 4, "start": 70.0}],
         "groups": [{"label": "Welcome", "first_beat": 1}, {"label": "Tiny", "first_beat": 2}, {"label": "Hall", "first_beat": 3},
                    {"label": "Fields", "first_beat": 4}]}
    ch = tim.chapters_from_timing(t)
    assert ch["lines"] == ["0:00 Welcome", "0:40 Hall", "1:10 Fields"] and ch["ok"] and "Tiny" in ch["notes"][0]
    assert tim.check_chapter_lines(["0:05 a", "0:10 b"]) == ["the first chapter must be at 0:00", "YouTube needs at least 3 chapters",
                                                            "a chapter at 0:05 is shorter than 10 s"]
    d = "Hi.\n\nChapters\n00:00 Welcome\n01:18 Old\n05:12 Older\n\nSources\nx\n(Chapter times are estimated at 150 words per minute; adjust after the voice-over is cut.)"
    out = tim.replace_chapters_in_description(d, ch["lines"])
    assert "0:40 Hall" in out and "01:18" not in out and "estimated" not in out and out.index("Sources") > out.index("1:10 Fields")
    assert tim.replace_chapters_in_description("No chapters.", ["0:00 A"]).endswith("Chapters\n0:00 A\n")


def test_align_words_from_asr_and_captions(tmp_path):
    ep = tmp_path / "ep"
    ep.mkdir()
    import yaml
    say = ["Welcome. Settle in [pause] by the fire.", "The hall was full of song.", "Snow fell on the fields."]
    (ep / "video.yaml").write_text(yaml.safe_dump({"slides": [{"say": s, "chapter_title": c} for s, c in zip(say, ["A", "B", "C"])]}))
    heard, t = [], 0.0
    for i, s in enumerate(say):
        t = [0.0, 30.0, 61.0][i]
        for w in tim.clean_say(s).split():
            heard.append({"w": w.lower().strip(".,"), "start": t, "end": t + 0.4})
            t += 0.5
    timing = tim.time_beats(ep, ep / "none.mp4", regions=[], asr=heard)
    assert timing["method"].startswith("asr") and [b["start"] for b in timing["beats"]] == [0.0, 30.0, 61.0]
    cues = tim.caption_cues(timing)
    assert cues[0]["text"].startswith("Welcome.") and "[pause]" not in " ".join(c["text"] for c in cues)
    assert all(len(line) <= tim.CUE_CHARS + 12 for c in cues for line in c["text"].split("\n"))
    srt = tim.to_srt(cues)
    assert srt.startswith("1\n00:00:00,000 --> ") and "\n\n2\n" in srt
    assert tim.to_vtt(cues).startswith("WEBVTT")


@ff
def test_retime_from_the_audio_and_from_the_beat_sidecar(tmp_path):
    ep = tmp_path / "ep"
    import yaml
    (ep / "recordings").mkdir(parents=True)
    words = "one two three four five six seven eight nine ten eleven twelve"
    (ep / "video.yaml").write_text(yaml.safe_dump({"slides": [{"say": words, "chapter_title": c, "duration": 5} for c in ("A", "B", "C")]}))
    # speech 0-12 s, pause, 14-26 s, pause, 28-40 s (tones stand in for the voice)
    v = ep / "recordings" / "take-final.mp4"
    expr = "sin(2*PI*300*t)*0.5*(lt(t,12)+between(t,14,26)+between(t,28,40))"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=black:s=320x180:r=10:d=40", "-f", "lavfi",
                    "-i", f"aevalsrc='{expr}':s=16000:d=40", "-shortest", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", str(v)], check=True)
    r = tim.build(ep, v, use_asr=False)
    assert r["method"].startswith("acoustic")
    starts = [b["start"] for b in r["beats"]]
    assert starts[0] == 0.0 and abs(starts[1] - 14.0) < 1.0 and abs(starts[2] - 28.0) < 1.0
    assert r["chapters"][0] == "0:00 A" and r["chapters"][1][:3] == "0:1" and r["chapters"][2][:3] == "0:2"
    assert Path(r["srt"]).read_text().count("-->") >= 3
    # the recorder's beat sidecar beats the guess
    (ep / "recordings" / "take.beats.json").write_text(json.dumps({"duration": 40, "events": [{"t": 0, "beat": 1}, {"t": 13.2, "beat": 2}, {"t": 27.5, "beat": 3}]}))
    shutil.rmtree(ep / "out")
    r2 = tim.build(ep, v, use_asr=False)
    assert r2["method"].startswith("beat sidecar") and r2["chapters"] == ["0:00 A", "0:13 B", "0:27 C"]
    assert tim.load_for(ep, v)["method"] == r2["method"]
    v.write_bytes(v.read_bytes() + b"\0")                                     # another file → the saved timing no longer applies
    assert tim.load_for(ep, v) is None


# ------------------------------------------------------------------ pre-flight on the real file
@ff
def test_preflight_pass_warn_fail(studio):
    ep = _episode(studio)
    _clip(ep / "final.mp4", 3)
    meta = yt.gather(ep, root=studio)
    res = pf.run(meta, None)
    by = {c["id"]: c for c in res["checks"]}
    assert by["file"]["status"] == "pass" and by["resolution"]["status"] == "pass" and by["codec"]["status"] == "pass"
    assert by["audio"]["status"] == "pass" and "LUFS" in by["loudness"]["detail"] and by["no_sleep"]["status"] == "pass"
    assert by["duration"]["status"] == "warn"                                  # 3 s is very short (but allowed)
    assert by["title"]["status"] == "pass" and by["tags"]["status"] == "pass" and by["thumbnail"]["status"] == "pass"
    assert res["ok"]
    # too long, sleep words in the narration, wrong title pattern, no audio
    meta2 = dict(meta, title="Medieval Christmas")
    bad = pf.run(meta2, None, measured={"duration": 16 * 60, "size": 1, "width": 640, "height": 480, "vcodec": "h264", "fps": 30})
    by = {c["id"]: c for c in bad["checks"]}
    assert by["duration"]["status"] == "pass"  # 16 min: format.max_minutes is a script target, not an upload limit
    over = pf.run(meta2, None, measured={"duration": 721 * 60, "size": 1, "width": 640, "height": 480, "vcodec": "h264", "fps": 30})
    assert {c["id"]: c for c in over["checks"]}["duration"]["status"] == "pass"  # no length limit (verified channel)
    assert by["resolution"]["status"] == "warn" and by["audio"]["status"] == "fail" and by["title"]["status"] == "warn"
    _episode(studio, say_extra=" Soon you will fall asleep.")
    sl = pf.run(yt.gather(ep, root=studio), None)
    assert not sl["ok"] and "asleep" in {c["id"]: c for c in sl["checks"]}["no_sleep"]["detail"]
    assert main(["youtube", "preflight", str(ep)]) == 1


# ------------------------------------------------------------------ exports registry
@ff
def test_exports_registry_scan_record_drop_and_publish_choice(studio):
    ep = _episode(studio)
    _clip(ep / "exports" / "a.mp4", 2)
    time.sleep(0.02)
    _clip(ep / "recordings" / "take1.mp4", 2)
    (ep / "recordings" / "take1.beats.json").write_text("{}")                 # a raw take: not an export
    _clip(ep / "out" / "upload-kit" / "x.mp4", 1)                              # the upload kit: not an export
    time.sleep(0.02)
    v = _clip(ep / "recordings" / "take1-final.mp4", 3)
    ex.record(v, {"source": "take1.mp4", "slides": "as recorded", "crf": 18, "quality": "High (CRF 18)", "music": "sleep", "logo": True})
    time.sleep(0.02)
    _clip(ep / "out" / "shorts" / "short-1.mp4", 2, size="360x640")
    items = ex.list_exports(ep)
    files = [e["file"] for e in items]
    assert files[0] == "out/shorts/short-1.mp4" and set(files) == {"exports/a.mp4", "recordings/take1-final.mp4", "out/shorts/short-1.mp4"}
    newest = next(e for e in items if e["newest"])
    assert newest["file"] == "recordings/take1-final.mp4" and newest["kind"] == "full"
    assert newest["width"] == 1280 and newest["height"] == 720 and abs(newest["duration"] - 3) < 0.3
    assert "High (CRF 18)" in ex.settings_text(newest["settings"]) and "from take1.mp4" in ex.settings_text(newest["settings"])
    assert next(e for e in items if e["file"].endswith("short-1.mp4"))["kind"] == "short"
    # Publish pre-selects the newest full export and can take any listed one
    assert yt.gather(ep, root=studio)["video"].endswith("take1-final.mp4")
    assert ex.resolve_choice(ep, "exports/a.mp4").name == "a.mp4"
    with pytest.raises(ValueError):
        ex.resolve_choice(ep, "/etc/passwd")
    # deleted on disk → gone from the list; the registry survives a restart
    v.unlink()
    assert "recordings/take1-final.mp4" not in [e["file"] for e in ex.list_exports(ep)]
    assert json.loads((ep / ex.REG).read_text())["exports"].keys() == {"exports/a.mp4", "out/shorts/short-1.mp4"}

    class App:
        pdir = ep
    doc = lp.get_route(App, "/live/exports", {})
    assert doc["exports"][0]["settings_text"] and doc["episode"] == "medieval-christmas-en"
    pre = lp.get_route(App, "/live/publish/preflight", {"video": "exports/a.mp4"})
    assert pre["video"].endswith("a.mp4") and {c["id"] for c in pre["preflight"]["checks"]} >= {"duration", "loudness", "no_sleep"}
    with pytest.raises(ValueError):
        lp.get_route(App, "/live/publish/preview", {"video": "../../channel.yaml"})


# ------------------------------------------------------------------ analytics
def _rows(cols, rows):
    return {"columnHeaders": [{"name": c} for c in cols], "rows": rows}


def test_analytics_parsing_trend_retention_slots_and_cache(studio, monkeypatch):
    _client_saved()
    _token()
    end = dt.date(2026, 12, 20)
    days = [(end - dt.timedelta(days=i)).isoformat() for i in range(14)]
    g = Google(videos=[_vid("V1", "Christmas | Calm History for Bedtime", published="2026-12-07T20:00:00Z", views=900),
                       _vid("V2", "Winter | Calm History for Bedtime", published="2026-12-09T20:00:00Z", views=100),
                       _vid("V3", "Market | Calm History for Bedtime", published="2026-12-14T20:00:00Z", views=700),
                       _vid("V4", "Harvest | Calm History for Bedtime", published="2026-12-16T20:00:00Z", views=200)])
    g.reports = {
        "day": _rows(["day", "views", "estimatedMinutesWatched", "averageViewDuration", "subscribersGained", "subscribersLost"],
                     [[d, 100 if i < 7 else 50, 600 if i < 7 else 300, 360, 3, 1] for i, d in enumerate(days)]),
        "video": _rows(["video", "views", "estimatedMinutesWatched", "averageViewDuration", "averageViewPercentage", "subscribersGained"],
                       [["V1", 400, 3000, 450, 60.0, 9], ["V3", 200, 1000, 300, 40.0, 2], ["V2", 50, 100, 120, 16.0, 0], ["V4", 30, 50, 100, 13.0, 0]]),
        "insightTrafficSourceType": _rows(["insightTrafficSourceType", "views", "estimatedMinutesWatched"], [["YT_SEARCH", 300, 1], ["SUGGESTED", 100, 1]]),
        "country": _rows(["country", "views", "estimatedMinutesWatched"], [["US", 300, 1], ["GB", 100, 1]]),
        "elapsedVideoTimeRatio": _rows(["elapsedVideoTimeRatio", "audienceWatchRatio", "relativeRetentionPerformance"],
                                       [[i / 100, 1.0 - (0.4 if i >= 17 else 0) - i * 0.002, 0.5] for i in range(1, 101)]),
    }
    monkeypatch.setattr(yt, "http", g)
    import yaml
    pl = yaml.safe_load((studio / "playlists" / "calm-medieval-life.yaml").read_text())
    pl["episodes"][0]["video_id"] = "V1"
    (studio / "playlists" / "calm-medieval-life.yaml").write_text(yaml.safe_dump(pl, allow_unicode=True))
    rep = ya.report(7, root=studio, today=end)
    c, t = rep["totals"]["current"], rep["totals"]["trend"]
    assert c["views"] == 700 and c["watch_hours"] == 70.0 and t["views"] == 100.0 and c["subs_net"] == 14
    assert c["avg_view_duration"] == pytest.approx(360.0)
    assert rep["subscribers"] == "1234" and rep["videos"][0]["title"].startswith("Christmas") and rep["videos"][0]["avg_view_pct"] == 60.0
    assert rep["traffic"][0]["name"] == "YouTube search" and rep["traffic"][0]["share"] == 75.0
    assert rep["countries"][0] == {"country": "US", "views": 300.0, "share": 75.0}
    assert rep["playlists"][0]["views"] == 400 and rep["playlists"][0]["episodes_published"] == 1
    drop = rep["retention_drops"][0]
    assert drop["title"].startswith("Christmas") and abs(drop["at_sec"] - 0.13 * 750) < 0.05 * 750
    ins = " ".join(rep["insights"])
    assert "Views are up 100%" in ins and "Viewers drop at" in ins and "YouTube search" in ins and "Subscribers: +21" in ins
    assert rep["best_slot"]["weekdays"][0]["weekday"] in ("Monday", "Sunday") and "impressions" in rep["not_available"][0]
    # cached: no new calls; quota error with a cache → the saved report with the reason
    n = len(g.calls)
    assert ya.report(7, root=studio, today=end)["cached"] and len(g.calls) == n
    g.reports["day"] = "quota"
    stale = ya.report(7, refresh=True, root=studio, today=end)
    assert stale["stale"] and "quota" in stale["error"] and stale["totals"]["current"]["views"] == 700
    txt = ya.format_text(stale)
    assert "Insights" in txt and "not available through the API" in txt
    assert main(["youtube", "stats", "--days", "7"]) == 0                       # the CLI (served from the cache)


def test_analytics_helpers():
    assert ya.parse_report({"columnHeaders": [{"name": "day"}, {"name": "views"}], "rows": [["2026-12-01", 5]]}) == [{"day": "2026-12-01", "views": 5}]
    assert ya.biggest_drop([{"elapsedVideoTimeRatio": i / 10, "audienceWatchRatio": 1.0} for i in range(10)], 600) is None
    assert ya._iso_dur("PT1H2M3S") == 3723
    assert "Analytics API" in ya._explain(yt.YouTubeError("HTTP 403: accessNotConfigured"))


# ------------------------------------------------------------------ Studio routes
def test_studio_routes_and_local_only(studio, monkeypatch):
    ep = _episode(studio)

    class App:
        pdir = ep
    st = lp.get_route(App, "/live/youtube", {})
    assert st["state"] == "not_set_up" and st["signed_in"] is False
    setup = lp.get_route(App, "/live/youtube/setup", {})
    assert len(setup["steps"]) == 7 and setup["client_saved"] is False
    monkeypatch.setattr(yt, "http", Google())
    r = lp.post_route(App, "/live/youtube/client", {"text": json.dumps(CLIENT)})
    assert r["ok"] and r["status"]["state"] == "not_connected"
    an = lp.get_route(App, "/live/analytics", {"days": "28"})
    assert an["ok"] is False and an["need"] == "connect"
    assert lp.is_local("127.0.0.1") and lp.is_local("::1") and not lp.is_local("192.168.1.20")
    assert lp.origin_ok(None) and lp.origin_ok("http://127.0.0.1:8765") and not lp.origin_ok("https://evil.example")
    assert lp.get_route(App, "/live/nope", {}) is None


def test_upload_survives_network_drops_and_reports_exact_progress(tmp_path, monkeypatch):
    """Like YouTube Studio on a bad line: a dropped connection never ends the upload — it waits, asks YouTube what it
    has, and carries on from that byte; the detail callback gives exact %, bytes, state and the reconnect note."""
    _client_saved()
    _token()
    monkeypatch.setattr(yt, "CHUNK", 256 * 1024)
    monkeypatch.setattr(yt.time, "sleep", lambda s: None)
    g = Google()
    real = g.__call__
    n = {"put": 0}

    def flaky(method, url, headers=None, data=None, timeout=300):
        if url == "https://upload.example/s1" and data:
            n["put"] += 1
            if n["put"] in (2, 3):
                if hasattr(data, "read"):
                    data.read(8192)                       # a few bytes left before the line died
                raise OSError("network is unreachable")
        if hasattr(data, "read"):
            data = data.read()
        return real(method, url, headers, data, timeout)
    monkeypatch.setattr(yt, "http", flaky)
    meta = _meta(tmp_path)
    details, logs = [], []
    v = yt.upload_video(meta, log=logs.append, progress=lambda f: None, detail=details.append)
    assert v["id"] == "VIDNEW" and g.received == 600 * 1024
    assert any(d["state"] == "retrying" and "network dropped" in d["note"] for d in details)
    assert details[-1]["pct"] == 100.0 and details[-1]["sent"] == details[-1]["size"] == 600 * 1024
    assert any("connection back" in m for m in logs)
    assert sum(1 for c in g.calls if "upload/youtube/v3/videos" in c[1]) == 1          # one session, resumed — never restarted
