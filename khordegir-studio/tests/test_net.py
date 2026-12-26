"""khordegir/net.py — the shared resilient-network layer: backoff + jitter, retry reset by progress, the adaptive stall
clock, adaptive chunk / concurrency, pause, proxies, idempotent API retries and resumable verified downloads — all
against local servers (some behind the flaky proxy)."""
from __future__ import annotations

import hashlib
import http.server
import os
import random
import sys
import threading
import time

import pytest

from khordegir import net

from flaky_net import FlakyProxy, serve


@pytest.fixture(autouse=True)
def _no_proxy_env(monkeypatch):
    for k in ("http_proxy", "HTTP_PROXY", "https_proxy", "HTTPS_PROXY", "all_proxy", "ALL_PROXY"):
        monkeypatch.delenv(k, raising=False)


# ------------------------------------------------------------------ pure logic
def test_backoff_grows_exponentially_with_jitter_and_cap():
    bo = net.Backoff(2, 60, random.Random(1))
    ds = [bo.delay(n) for n in range(1, 9)]
    for n, d in enumerate(ds, 1):
        full = min(60, 2 * 2 ** (n - 1))
        assert full * 0.5 <= d <= full
    assert ds[-1] <= 60 and len(set(ds)) > 4
    assert net.Backoff(0, 60).delay(5) == 0


def test_retry_counts_attempts_resets_on_progress_and_reports():
    calls, waits = [], []

    def fn(n):
        calls.append(n)
        raise net.NetError("drop", "offline")
    with pytest.raises(net.NetError):
        net.retry(fn, attempts=6, backoff=net.Backoff(1, 8, random.Random(2)), sleep=waits.append,
                  on_retry=lambda a, of, w, e: None)
    assert len(calls) == 6 and len(waits) == 5 and waits == sorted(waits, key=lambda x: 0) and all(w <= 8 for w in waits)

    # progress resets the count: 10 failures that each moved forward, then success
    state = {"n": 0}

    def moving(n):
        state["n"] += 1
        if state["n"] < 10:
            raise net.NetError("drop", "offline")
        return "ok"
    assert net.retry(moving, attempts=3, backoff=net.Backoff(0), progressed=lambda: True) == "ok"
    # a non-retryable error is raised at once
    with pytest.raises(ValueError):
        net.retry(lambda n: (_ for _ in ()).throw(ValueError("bad")), attempts=6, backoff=net.Backoff(0))
    seen = []
    with pytest.raises(net.NetError):
        net.retry(fn, attempts=3, backoff=net.Backoff(0), on_retry=lambda a, of, w, e: seen.append((a, of)))
    assert seen == [(1, 3), (2, 3)]


def test_stall_clock_is_adaptive_and_ignores_user_pauses():
    c = net.StallClock(base=2, cap=30, factor=4)
    assert c.limit == 2
    c.last -= 5            # a 5 s pause that was followed by data → the link's rhythm: 4 × 5 s
    c.alive(10)
    assert c.limit == pytest.approx(20, abs=0.1) and c.bytes == 10
    c.last -= 100
    c.alive()
    assert c.limit == 30   # capped
    c2 = net.StallClock(base=1)
    c2.last -= 0.5
    c2.shift(10)           # paused by the user: not silence
    assert not c2.stalled()


def test_adaptive_chunk_and_concurrency():
    ch = net.AdaptiveChunk(start=4 << 20, lo=256 << 10, hi=8 << 20, target=30)
    assert ch.size == 4 << 20
    size = ch.ok(4 << 20, 1200)            # 3.5 KB/s → aims at ~100 KB per 30 s → halves (at most ×½ per chunk)
    assert size == 2 << 20 and size % (256 << 10) == 0
    for _ in range(6):
        size = ch.ok(size, size / 3500)
    assert size == 256 << 10                # the floor (YouTube's 256 KiB)
    assert ch.failed() == 256 << 10
    for _ in range(8):
        size = ch.ok(size, size / (10 << 20))   # 10 MB/s
    assert size == 8 << 20
    c = net.AdaptiveConcurrency(2)
    assert c.now == 1
    c.ok(10)
    assert c.now == 1
    c.ok(1 << 20)
    assert c.now == 2
    c.failed()
    assert c.now == 1
    assert net.AdaptiveConcurrency(4, gentle=True).max == 1


def test_pause_gate_blocks_and_cancel():
    g = net.PauseGate()
    g.pause()
    t0 = time.monotonic()
    threading.Timer(0.4, g.resume).start()
    spent = g.wait()
    assert 0.3 < spent < 2 and time.monotonic() - t0 >= 0.3
    g.cancel()
    with pytest.raises(net.Cancelled):
        g.check()


def test_proxies_from_env_and_git_config(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "gitconfig"))
    assert net.proxies() == {}
    monkeypatch.setenv("ALL_PROXY", "http://10.0.0.1:8080")
    assert net.proxies() == {"http": "http://10.0.0.1:8080", "https": "http://10.0.0.1:8080"}
    monkeypatch.setenv("ALL_PROXY", "socks5://10.0.0.1:1080")   # SOCKS: left to git/curl
    assert net.proxies() == {}
    monkeypatch.delenv("ALL_PROXY")
    (tmp_path / "gitconfig").write_text("[http]\n\tproxy = 10.0.0.2:3128\n")
    assert net.proxies()["https"] == "http://10.0.0.2:3128"
    monkeypatch.setenv("HTTPS_PROXY", "http://10.0.0.3:1")
    assert net.proxies()["https"] == "http://10.0.0.3:1"


def test_settings_file_env_and_save(monkeypatch):
    assert net.settings()["attempts"] == 6 and net.settings()["gentle"] is False
    net.save_settings(gentle=True, mirror="https://mirror.example/repo.git", bogus=1)
    s = net.settings()
    assert s["gentle"] is True and s["mirror"].startswith("https://mirror") and "bogus" not in s
    monkeypatch.setenv("KHORDEGIR_NET_GENTLE", "0")
    assert net.settings()["gentle"] is False
    assert net.settings(stall_secs=5)["stall_secs"] == 5


# ------------------------------------------------------------------ HTTP: idempotent API retries, resumable downloads
DATA = os.urandom(300 * 1024 + 17)


class _H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"
    hits = {"api": 0, "post": 0}
    fail_api = 0

    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path.startswith("/api"):
            _H.hits["api"] += 1
            if _H.fail_api > 0:
                _H.fail_api -= 1
                self.send_response(503)
                self.send_header("Retry-After", "0")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            b = b'{"ok": true}'
            self.send_response(200)
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
            return
        rng = self.headers.get("Range")
        start = int(rng.split("=")[1].split("-")[0]) if rng else 0
        body = DATA[start:]
        self.send_response(206 if rng else 200)
        if rng:
            self.send_header("Content-Range", f"bytes {start}-{len(DATA) - 1}/{len(DATA)}")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        _H.hits["post"] += 1
        self.send_response(500)
        self.send_header("Content-Length", "0")
        self.end_headers()


@pytest.fixture
def origin():
    srv = serve(_H)
    _H.hits = {"api": 0, "post": 0}
    yield srv.server_address[1]
    srv.shutdown()


def test_api_get_is_retried_on_503_but_post_is_not(origin):
    _H.fail_api = 3
    lines = []
    r = net.request("GET", f"http://127.0.0.1:{origin}/api/x", log=lines.append)
    assert r.status == 200 and r.json() == {"ok": True} and _H.hits["api"] == 4
    assert any("attempt 2/6" in ln for ln in lines)
    r = net.request("POST", f"http://127.0.0.1:{origin}/upload", data=b"x")
    assert r.status == 500 and _H.hits["post"] == 1          # not idempotent → never sent twice


def test_api_call_survives_the_flaky_proxy(origin):
    px = FlakyProxy(origin, "flaky", seed=3, scale=0.2)
    try:
        for i in range(8):
            r = net.request("GET", f"http://127.0.0.1:{px.port}/api/{i}", stall=2)
            assert r.status == 200 and r.json() == {"ok": True}
    finally:
        px.close()


def test_download_resumes_through_flaky_proxy_and_verifies(origin, tmp_path):
    px = FlakyProxy(origin, "flaky", seed=11, scale=0.2, drop_first=2)
    sha = hashlib.sha256(DATA).hexdigest()
    seen = []
    try:
        dest = net.download(f"http://127.0.0.1:{px.port}/f.bin", tmp_path / "f.bin", sha256=sha, size=len(DATA),
                            git_sha=net.git_blob_sha(DATA), stall=2, attempts=8,
                            progress=lambda d, t, r: seen.append(d))
    finally:
        px.close()
    assert dest.read_bytes() == DATA and not (tmp_path / "f.bin.part").exists()
    assert px.stats["drops"] >= 1 and seen[-1] == len(DATA)


def test_download_wrong_hash_is_never_kept(origin, tmp_path):
    with pytest.raises(net.NetError) as e:
        net.download(f"http://127.0.0.1:{origin}/f.bin", tmp_path / "f.bin", sha256="0" * 64)
    assert e.value.code == "verify" and not (tmp_path / "f.bin").exists() and not (tmp_path / "f.bin.part").exists()


def test_download_continues_a_part_file_from_an_earlier_run(origin, tmp_path):
    part = tmp_path / "f.bin.part"
    part.write_bytes(DATA[:100000])                         # what an earlier run (or app start) left behind
    lines = []
    net.download(f"http://127.0.0.1:{origin}/f.bin", tmp_path / "f.bin", size=len(DATA), log=lines.append)
    assert (tmp_path / "f.bin").read_bytes() == DATA and any("resuming" in x for x in lines)


# ------------------------------------------------------------------ watched child processes
def test_run_watched_slow_output_is_alive_silence_is_a_stall(tmp_path):
    slow = "import sys,time\nfor i in range(6):\n    sys.stderr.write('.'); sys.stderr.flush(); time.sleep(0.4)\n"
    rc, tail = net.run_watched([sys.executable, "-c", slow], tmp_path, stall=1)
    assert rc == 0                                           # 2.4 s total but never 1 s silent → not a stall
    with pytest.raises(net.Stalled):
        net.run_watched([sys.executable, "-c", "import time; time.sleep(5)"], tmp_path, stall=0.5)


def test_run_watched_pause_suspends_and_does_not_count_as_stall(tmp_path):
    g = net.PauseGate()
    prog = "import sys,time\nfor i in range(4):\n    print(i, flush=True); time.sleep(0.2)\n"
    threading.Timer(0.1, g.pause).start()
    threading.Timer(1.6, g.resume).start()
    t0 = time.monotonic()
    rc, tail = net.run_watched([sys.executable, "-c", prog], tmp_path, stall=1, gate=g)
    assert rc == 0 and tail[-1] == "3" and time.monotonic() - t0 >= 1.5


def test_git_push_retries_then_falls_back_to_http11(tmp_path, monkeypatch):
    seen = []

    def fake(cmd, cwd=None, **kw):
        seen.append(cmd)
        if len(seen) < 3:
            return 1, ["fatal: the remote end hung up unexpectedly", "error: RPC failed; HTTP 502"]
        return 0, ["To origin", "   a..b  master -> master"]
    monkeypatch.setattr(net, "run_watched", fake)
    out = net.git_push(tmp_path, ["origin", "master"], backoff=net.Backoff(0))
    assert "master -> master" in out and len(seen) == 3
    assert "http.version=HTTP/1.1" not in seen[0] and "http.version=HTTP/1.1" in seen[1]
    assert "http.postBuffer=1048576" in seen[2]
    monkeypatch.setattr(net, "run_watched", lambda cmd, cwd=None, **kw: (1, ["! [rejected] master (non-fast-forward)"]))
    with pytest.raises(net.NetError) as e:
        net.git_push(tmp_path, ["origin", "master"], backoff=net.Backoff(0))
    assert e.value.code == "fatal"


def test_fmt_rate_picks_the_unit_that_fits():
    from khordegir.net import fmt_rate
    assert fmt_rate(700) == "700 B/s"
    assert fmt_rate(48 * 1024) == "48.0 KB/s"
    assert fmt_rate(5.5 * 1024) == "5.50 KB/s"
    assert fmt_rate(1.24 * 1048576) == "1.24 MB/s"
    assert fmt_rate(150 * 1048576) == "150 MB/s"
