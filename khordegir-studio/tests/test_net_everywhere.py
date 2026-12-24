"""Every network path goes through the resilient layer (khordegir/net.py) — proven through the flaky / throttled proxy
(tests/flaky_net.py):

* a YouTube resumable upload killed mid-upload resumes from the byte YouTube confirmed (the session URI persisted to
  disk), while the line drops and stalls, and the result is byte-identical;
* a resumed file download (steps.download — models, dictionary packs, voices, pictures);
* API calls: the YouTube Data API (GET, retried on drops / 503), Wikimedia Commons (generate.commons_info), the
  YouTube stats transport — idempotent ones retried, a non-idempotent POST never sent twice."""
from __future__ import annotations

import hashlib
import http.server
import json
import os
import time
from pathlib import Path

import pytest

from khordegir import net
from khordegir import steps as stp
from khordegir import youtube as yt

from fake_youtube import FakeYouTube
from flaky_net import FlakyProxy, serve

CLIENT = {"installed": {"client_id": "123-abc.apps.googleusercontent.com", "client_secret": "s3", "project_id": "mm",
                        "auth_uri": "https://accounts.google.com/o/oauth2/auth", "token_uri": "https://oauth2.googleapis.com/token",
                        "redirect_uris": ["http://localhost"]}}


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    for k in ("http_proxy", "HTTP_PROXY", "https_proxy", "HTTPS_PROXY", "all_proxy", "ALL_PROXY"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("KHORDEGIR_NET_STALL", "2")
    monkeypatch.setattr(yt, "POLL_INTERVAL", 0)


def _auth():
    yt._write_private(yt.secret_file(), CLIENT)
    yt._write_private(yt.token_file(), {"access_token": "tok", "refresh_token": "r1", "expires_at": 9e12,
                                        "scope": " ".join(yt.SCOPES), "obtained_at": time.time()})


def _meta(tmp_path, size):
    v = tmp_path / "final.mp4"
    v.write_bytes(os.urandom(size))
    return {"video": str(v), "title": "T", "description": "", "tags": [], "category_id": "27", "default_language": "en",
            "default_audio_language": "en", "privacy": "private", "made_for_kids": False, "contains_synthetic_media": False,
            "publish_at": "", "notify_subscribers": True}


# ------------------------------------------------------------------ resumable upload: killed, resumed from the offset
def test_youtube_upload_killed_mid_upload_resumes_from_the_confirmed_offset(tmp_path, monkeypatch):
    _auth()
    fake = FakeYouTube(rate=8 * 1024 * 1024)
    px = FlakyProxy(fake.srv.server_address[1], "flaky", seed=13, scale=0.3, first_clean=1)
    monkeypatch.setattr(yt, "UPLOAD", f"http://127.0.0.1:{px.port}/upload/youtube/v3")
    monkeypatch.setattr(yt, "CHUNK", 256 * 1024)
    size = 6 * 256 * 1024 + 4321
    meta = _meta(tmp_path, size)
    try:
        def killer(frac):                       # the app / PC dies once YouTube has 2 chunks
            if fake.received() >= 2 * 256 * 1024:
                raise KeyboardInterrupt("power cut")
        with pytest.raises(KeyboardInterrupt):
            yt.upload_video(meta, progress=killer)
        sf = yt.session_file(Path(meta["video"]))
        assert sf.is_file() and json.loads(sf.read_text())["location"].startswith(f"http://127.0.0.1:{px.port}/")
        time.sleep(0.5)                          # the cut-off request's server side settles
        had = fake.received()
        assert 0 < had < size
        n_put_before = len([c for c in fake.calls if c[0] == "PUT"])
        logs = []
        v = yt.upload_video(meta, log=logs.append)          # "after the restart"
        assert v["id"].startswith("vid") and not sf.exists()
        assert fake.digest() == hashlib.sha256(Path(meta["video"]).read_bytes()).hexdigest()   # byte-identical
        later = [c for c in fake.calls[n_put_before:] if c[0] == "PUT"]
        q = next(i for i, c in enumerate(later) if c[2] == f"bytes */{size}")   # ask YouTube how much it has …
        first_data = next(c for c in later[q:] if not c[2].startswith("bytes */"))
        assert first_data[2].startswith(f"bytes {had}-")       # … then continue from exactly that byte
        assert any("resuming the interrupted upload" in m for m in logs)
        assert len([c for c in fake.calls if c[0] == "POST" and "uploadType=resumable" in c[1]]) == 1   # one session
    finally:
        px.close()
        fake.close()


def test_upload_chunks_shrink_on_a_slow_uplink():
    ch = net.AdaptiveChunk(start=4 << 20, lo=256 << 10, hi=4 << 20, target=30, align=256 << 10)
    for _ in range(6):
        ch.ok(ch.size, ch.size / 3000)          # 3 KB/s: a saturated uplink
    assert ch.size == 256 << 10


# ------------------------------------------------------------------ a resumed file download (steps.download)
DATA = os.urandom(200 * 1024 + 7)


class _File(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"
    ranges: list = []

    def log_message(self, *a):
        pass

    def do_GET(self):
        rng = self.headers.get("Range")
        _File.ranges.append(rng)
        start = int(rng.split("=")[1].split("-")[0]) if rng else 0
        body = DATA[start:]
        self.send_response(206 if rng else 200)
        if rng:
            self.send_header("Content-Range", f"bytes {start}-{len(DATA) - 1}/{len(DATA)}")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def test_steps_download_resumes_through_drops_and_stalls(tmp_path):
    srv = serve(_File)
    _File.ranges = []
    px = FlakyProxy(srv.server_address[1], "flaky", seed=2, scale=0.3, drop_first=2)
    try:
        dest = stp.download(f"http://127.0.0.1:{px.port}/model.onnx", tmp_path / "model.onnx",
                            sha256=hashlib.sha256(DATA).hexdigest(), size=len(DATA), backoff=0, retries=8)
    finally:
        px.close()
        srv.shutdown()
    assert dest.read_bytes() == DATA
    assert any(r and r != "bytes=0-" for r in _File.ranges)    # continued with Range, not started over


# ------------------------------------------------------------------ API calls
def test_youtube_api_get_survives_drops_and_503(tmp_path, monkeypatch):
    _auth()
    fake = FakeYouTube()
    px = FlakyProxy(fake.srv.server_address[1], "flaky", seed=5, scale=0.3, drop_first=2)
    monkeypatch.setattr(yt, "API", f"http://127.0.0.1:{px.port}/youtube/v3")
    try:
        for _ in range(4):
            j = yt.api("GET", f"{yt.API}/channels?part=snippet&mine=true")
            assert j["items"][0]["id"] == "UC1"
    finally:
        px.close()
        fake.close()


class _Api(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"
    fail = 0
    posts = 0

    def log_message(self, *a):
        pass

    def do_GET(self):
        if _Api.fail > 0:
            _Api.fail -= 1
            self.send_response(503)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        b = json.dumps({"query": {"pages": {"1": {"imageinfo": [{"url": "https://upload.wikimedia.org/x.jpg",
                                                                  "extmetadata": {"LicenseShortName": {"value": "CC BY 4.0"}}}]}}}}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_POST(self):
        _Api.posts += 1
        self.send_response(503)
        self.send_header("Content-Length", "0")
        self.end_headers()


def test_commons_api_is_retried_and_a_post_is_never_sent_twice(monkeypatch):
    from khordegir import generate as gen
    srv = serve(_Api)
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    _Api.fail, _Api.posts = 3, 0
    monkeypatch.setattr(gen, "COMMONS_API", base + "/w/api.php")
    try:
        info = gen.commons_info("Apple.jpg")
        assert info["url"].endswith("x.jpg") and info["licence"] == "CC BY 4.0"
        st, _ = __import__("khordegir.youtube_stats", fromlist=["x"]).urllib_transport("POST", base + "/v2/x", {}, b"{}")
        assert st == 503 and _Api.posts == 1
    finally:
        srv.shutdown()
