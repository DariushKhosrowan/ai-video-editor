"""Resilient networking for Khordegir Studio — ONE place for retry, backoff, stall detection, resume, proxies, pause and
"gentle" (low-priority) mode, used by every network operation of the Studio (docs/weak-internet.md).

Built for a weak, filtered line behind a VPN, often while the same line uploads a video: the uplink is saturated, so
latency is seconds, the download trickles at a few KB/s with pauses of a minute or more, and connections drop.

Principles
* **Slow is not dead.** Nothing fails because it is slow: as long as any byte (or a git progress line) arrives, the
  operation keeps going. A *stall* is "no byte at all for ``stall`` seconds", where ``stall`` starts generous
  (``KHORDEGIR_NET_STALL``, default 120 s) and grows with the longest pause that was later followed by data
  (``StallClock``): a link that pauses 70 s and then recovers is given ~4× that next time (capped at 15 min).
* **A stall or a drop is retried, not reported.** ``Backoff`` gives exponential waits with jitter (2, 4, 8 … s, capped
  at 60 s), ``attempts`` (default 6) per strategy, and the counter starts over whenever an attempt made progress.
* **Keep what arrived.** Downloads go to ``<dest>.part`` and continue with HTTP Range; verified by size, SHA-256 or the
  git blob id before they are moved into place atomically.
* **Small and few.** Low concurrency (``AdaptiveConcurrency``: 1–2), adaptive chunk sizes (``AdaptiveChunk``), and a
  ``gentle`` mode: low CPU/IO priority for child processes, one connection, an optional rate cap, so the updater does
  not fight an upload. Every transfer can be paused and resumed (``PauseGate``).
* **Proxies.** HTTPS_PROXY / HTTP_PROXY / ALL_PROXY (and NO_PROXY) and git's ``http.proxy`` are honoured; loopback is
  never proxied. A mirror URL can be set (``KHORDEGIR_UPDATE_MIRROR`` or ``net.json``).

Settings: environment variables or ``~/.khordegir/net.json`` (``settings()``): stall_secs, attempts, gentle,
gentle_rate (bytes/s), max_conns, mirror, api_base, raw_base, archive_fallback.
"""
from __future__ import annotations

import errno
import hashlib
import json
import os
import random
import re
import signal
import socket
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

Log = Callable[[str], None]

DEFAULTS: Dict[str, Any] = {
    "stall_secs": 120.0,      # no byte at all for this long → the attempt is a stall (then retried)
    "stall_max": 900.0,       # the adaptive stall timeout never grows beyond this
    "attempts": 6,            # tries per strategy (reset by progress)
    "backoff_base": 2.0,
    "backoff_cap": 60.0,
    "gentle": False,          # background / gentle mode (low priority, 1 connection, rate cap)
    "gentle_rate": 0,         # bytes/s cap in gentle mode (0 = no cap)
    "max_conns": 2,           # never more than this many parallel connections
    "mirror": "",             # a git URL to fetch updates from instead of origin
    "api_base": "https://api.github.com",
    "raw_base": "https://raw.githubusercontent.com",
    "archive_base": "https://codeload.github.com",
    "archive_fallback": False,  # last-resort whole-archive download (large; off by default)
}
ENV = {"stall_secs": "KHORDEGIR_NET_STALL", "attempts": "KHORDEGIR_NET_ATTEMPTS", "gentle": "KHORDEGIR_NET_GENTLE",
       "gentle_rate": "KHORDEGIR_NET_GENTLE_RATE", "max_conns": "KHORDEGIR_NET_MAX_CONNS",
       "mirror": "KHORDEGIR_UPDATE_MIRROR", "api_base": "KHORDEGIR_GITHUB_API", "raw_base": "KHORDEGIR_GITHUB_RAW",
       "archive_base": "KHORDEGIR_GITHUB_ARCHIVE", "archive_fallback": "KHORDEGIR_UPDATE_ARCHIVE",
       "backoff_base": "KHORDEGIR_NET_BACKOFF", "backoff_cap": "KHORDEGIR_NET_BACKOFF_CAP",
       "stall_max": "KHORDEGIR_NET_STALL_MAX"}


def settings_file() -> Path:
    d = os.environ.get("KHORDEGIR_CONFIG_DIR")
    return (Path(d).expanduser() if d else Path.home() / ".khordegir") / "net.json"


def settings(**over: Any) -> Dict[str, Any]:
    """DEFAULTS ← ~/.khordegir/net.json ← environment ← ``over`` (non-None values)."""
    s = dict(DEFAULTS)
    try:
        f = settings_file()
        if f.is_file():
            s.update({k: v for k, v in json.loads(f.read_text(encoding="utf-8")).items() if k in DEFAULTS})
    except (OSError, ValueError):
        pass
    for k, e in ENV.items():
        v = os.environ.get(e)
        if v is None or v == "":
            continue
        d = DEFAULTS[k]
        try:
            s[k] = (v.lower() in ("1", "true", "yes", "on")) if isinstance(d, bool) else type(d)(v)
        except ValueError:
            pass
    s.update({k: v for k, v in over.items() if v is not None})
    return s


def save_settings(**kw: Any) -> Dict[str, Any]:
    f = settings_file()
    cur: Dict[str, Any] = {}
    try:
        cur = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    except (OSError, ValueError):
        cur = {}
    cur.update({k: v for k, v in kw.items() if k in DEFAULTS})
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_name(f.name + ".tmp")
    tmp.write_text(json.dumps(cur, indent=1), encoding="utf-8")
    os.replace(tmp, f)
    return settings()


def fmt_rate(bps: float) -> str:
    """Bytes per second in the unit that fits: "820 B/s", "48.3 KB/s", "1.24 MB/s" (never "0.05 MB/s" on a slow line)."""
    r = float(bps or 0)
    if r >= 1048576:
        v, u = r / 1048576, "MB/s"
    elif r >= 1024:
        v, u = r / 1024, "KB/s"
    else:
        return f"{r:.0f} B/s"
    return f"{v:.0f} {u}" if v >= 100 else f"{v:.1f} {u}" if v >= 10 else f"{v:.2f} {u}"


# ------------------------------------------------------------------ errors + classification
class NetError(OSError):
    """A network operation that failed after every retry. ``code``: offline | stalled | http | verify | cancelled.
    An OSError, so callers that already treat network trouble as OSError (offline fallbacks) keep working."""

    def __init__(self, msg: str, code: str = "offline", status: int = 0) -> None:
        super().__init__(msg)
        self.code, self.status = code, status

    def __str__(self) -> str:
        return str(self.args[0]) if self.args else self.code


class Stalled(NetError):
    def __init__(self, msg: str) -> None:
        super().__init__(msg, "stalled")


class Cancelled(NetError):
    def __init__(self, msg: str = "cancelled") -> None:
        super().__init__(msg, "cancelled")


RETRY_STATUS = (408, 425, 429, 500, 502, 503, 504, 520, 521, 522, 523, 524)
TRANSIENT_WORDS = ("timed out", "timeout", "temporarily", "reset by peer", "connection reset", "connection refused",
                   "broken pipe", "network is unreachable", "no route", "early eof", "unexpected eof", "remote end hung up",
                   "rpc failed", "could not resolve", "unable to access", "connection closed", "incomplete read",
                   "ssl", "tls", "gnutls", "curl", "proxy", "eof occurred", "stalled", "name or service not known",
                   "temporary failure", "transfer closed", "operation too slow", "the remote end", "unexpected disconnect",
                   "recv failure", "send failure", "http2", "connection aborted", "502", "503", "504")


def is_transient(e: BaseException) -> bool:
    if isinstance(e, Cancelled):
        return False
    if isinstance(e, NetError):
        return e.code in ("offline", "stalled") or e.status in RETRY_STATUS
    if isinstance(e, urllib.error.HTTPError):
        return e.code in RETRY_STATUS
    if isinstance(e, (TimeoutError, socket.timeout, ConnectionError, urllib.error.URLError)):
        return True
    if isinstance(e, OSError) and e.errno in (errno.EAGAIN, errno.ETIMEDOUT, errno.ECONNRESET, errno.ECONNREFUSED,
                                               errno.ENETUNREACH, errno.EHOSTUNREACH, errno.EPIPE, errno.ECONNABORTED):
        return True
    try:
        import http.client
        if isinstance(e, (http.client.IncompleteRead, http.client.RemoteDisconnected, http.client.BadStatusLine)):
            return True
    except Exception:  # pragma: no cover
        pass
    msg = str(e).lower()
    return any(w in msg for w in TRANSIENT_WORDS)


def is_transient_text(text: str) -> bool:
    low = (text or "").lower()
    return any(w in low for w in TRANSIENT_WORDS)


# ------------------------------------------------------------------ backoff, retry, stall clock, pause, throttle
class Backoff:
    """Exponential backoff with "equal jitter": attempt n waits base·2^(n-1) (capped) × a random 0.5–1.0."""

    def __init__(self, base: float = 2.0, cap: float = 60.0, rng: Optional[random.Random] = None) -> None:
        self.base, self.cap, self.rng = float(base), float(cap), rng or random.Random()

    def delay(self, attempt: int) -> float:
        if self.base <= 0:
            return 0.0
        d = min(self.cap, self.base * (2 ** max(0, attempt - 1)))
        return round(d * (0.5 + 0.5 * self.rng.random()), 2)


class PauseGate:
    """Pause/resume for a running transfer. ``wait()`` blocks while paused (returns the seconds spent paused);
    ``cancel()`` makes the next ``wait()``/``check()`` raise Cancelled."""

    def __init__(self) -> None:
        self._run = threading.Event()
        self._run.set()
        self.cancelled = False

    @property
    def paused(self) -> bool:
        return not self._run.is_set()

    def pause(self) -> None:
        self._run.clear()

    def resume(self) -> None:
        self._run.set()

    def cancel(self) -> None:
        self.cancelled = True
        self._run.set()

    def check(self) -> None:
        if self.cancelled:
            raise Cancelled()

    def wait(self) -> float:
        t = time.monotonic()
        while not self._run.wait(0.25):
            pass
        self.check()
        return time.monotonic() - t

    def sleep(self, secs: float) -> None:
        """Sleep, but wake up for cancel; time spent paused does not count."""
        end = time.monotonic() + max(0.0, secs)
        while True:
            self.check()
            left = end - time.monotonic()
            if left <= 0:
                return
            if self.paused:
                end += self.wait()
                continue
            time.sleep(min(0.25, left))


NO_GATE = PauseGate()


class StallClock:
    """When is a silent connection "stalled"? ``base`` seconds without a byte at first; every pause that was later
    followed by data teaches it the link's rhythm: the limit becomes max(base, 4 × the longest such pause), up to
    ``cap``. Time spent paused by the user never counts."""

    def __init__(self, base: float = 120.0, cap: float = 900.0, factor: float = 4.0) -> None:
        self.base, self.cap, self.factor = float(base), float(cap), factor
        self.longest_gap = 0.0
        self.last = time.monotonic()
        self.bytes = 0

    @property
    def limit(self) -> float:
        return min(self.cap, max(self.base, self.factor * self.longest_gap))

    def alive(self, nbytes: int = 1) -> None:
        now = time.monotonic()
        self.longest_gap = max(self.longest_gap, now - self.last)
        self.last = now
        self.bytes += nbytes

    def shift(self, secs: float) -> None:
        self.last += secs                     # a user pause: not silence

    def silent_for(self) -> float:
        return time.monotonic() - self.last

    def stalled(self) -> bool:
        return self.silent_for() > self.limit


class Throttle:
    """A simple rate cap (bytes/s) for gentle mode; 0 = no cap."""

    def __init__(self, rate: float = 0) -> None:
        self.rate = float(rate or 0)
        self.t0 = time.monotonic()
        self.n = 0

    def take(self, n: int) -> None:
        if self.rate <= 0:
            return
        self.n += n
        ahead = self.n / self.rate - (time.monotonic() - self.t0)
        if ahead > 0:
            time.sleep(min(ahead, 5.0))


class AdaptiveChunk:
    """Chunk size that follows the line: aims at ``target`` seconds per chunk, halves after a failure, never below
    ``lo`` or above ``hi``, always a multiple of ``align`` (YouTube wants 256 KiB)."""

    def __init__(self, start: int = 1 << 20, lo: int = 256 << 10, hi: int = 8 << 20, target: float = 30.0,
                 align: int = 256 << 10) -> None:
        self.lo, self.hi, self.target, self.align = lo, hi, target, align
        self.size = self._fit(start)

    def _fit(self, n: float) -> int:
        n = int(max(self.lo, min(self.hi, n)))
        return max(self.align, (n // self.align) * self.align)

    def ok(self, nbytes: int, secs: float) -> int:
        if secs > 0 and nbytes > 0:
            rate = nbytes / secs
            want = rate * self.target
            # move at most ×2 per chunk so one lucky burst does not create a huge chunk
            self.size = self._fit(min(want, self.size * 2) if want > self.size else max(want, self.size / 2))
        return self.size

    def failed(self) -> int:
        self.size = self._fit(self.size / 2)
        return self.size


class AdaptiveConcurrency:
    """1 connection by default; a second one only while the line is healthy (no errors, decent rate); back to 1 on any
    error. Gentle mode always uses 1."""

    def __init__(self, max_conns: int = 2, gentle: bool = False, healthy_rate: float = 64 * 1024) -> None:
        self.max = 1 if gentle else max(1, min(int(max_conns or 1), 4))
        self.now = 1
        self.healthy_rate = healthy_rate
        self._lock = threading.Lock()

    def ok(self, rate: float) -> None:
        with self._lock:
            if rate >= self.healthy_rate and self.now < self.max:
                self.now += 1

    def failed(self) -> None:
        with self._lock:
            self.now = 1


def retry(fn: Callable[[int], Any], *, attempts: int = 6, backoff: Optional[Backoff] = None,
          retryable: Callable[[BaseException], bool] = is_transient, gate: PauseGate = NO_GATE,
          on_retry: Optional[Callable[[int, int, float, BaseException], None]] = None,
          progressed: Optional[Callable[[], bool]] = None, sleep: Optional[Callable[[float], None]] = None) -> Any:
    """Call ``fn(attempt)`` until it succeeds. A retryable failure waits (backoff + jitter) and tries again, up to
    ``attempts`` tries; an attempt that made progress (``progressed()`` true) starts the count again. The last error
    is raised. ``on_retry(attempt, attempts, wait, error)`` is told before each wait (the UI's "retrying in 8 s…")."""
    bo = backoff or Backoff()
    n = 0
    while True:
        n += 1
        gate.check()
        try:
            return fn(n)
        except BaseException as e:  # noqa: BLE001
            if isinstance(e, (KeyboardInterrupt, SystemExit, Cancelled)) or not retryable(e):
                raise
            if progressed is not None and progressed():
                n = 0                                  # it moved forward: this is not the same failure again
            if n >= attempts:
                raise
            w = bo.delay(max(1, n))
            if on_retry:
                on_retry(max(1, n), attempts, w, e)
            (sleep or gate.sleep)(w)


# ------------------------------------------------------------------ proxies + HTTP
def _git_proxy() -> str:
    try:
        r = subprocess.run(["git", "config", "--get", "http.proxy"], capture_output=True, text=True, timeout=5)
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def proxies() -> Dict[str, str]:
    """The proxy to use for http/https: the standard environment (HTTPS_PROXY, HTTP_PROXY, ALL_PROXY), else git's
    ``http.proxy`` (what a VPN client usually configures for git). SOCKS URLs are left to git/curl (urllib has no
    SOCKS): plain HTTP calls then go direct."""
    p = {k: v for k, v in urllib.request.getproxies().items() if k in ("http", "https")}
    allp = os.environ.get("ALL_PROXY") or os.environ.get("all_proxy") or ""
    gp = _git_proxy()
    for scheme in ("http", "https"):
        if scheme not in p:
            cand = allp or gp
            if cand and not cand.lower().startswith("socks"):
                p[scheme] = cand if "://" in cand else "http://" + cand
    return p


def _loopback(url: str) -> bool:
    h = (urllib.parse.urlsplit(url).hostname or "").lower()
    return h in ("localhost", "127.0.0.1", "::1") or h.startswith("127.")


def _open(req: urllib.request.Request, timeout: float, proxy: Optional[Dict[str, str]] = None) -> Any:
    url = req.full_url
    if proxy is not None:
        return urllib.request.build_opener(urllib.request.ProxyHandler(proxy)).open(req, timeout=timeout)
    if _loopback(url):
        return urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=timeout)
    env_p = {k: v for k, v in urllib.request.getproxies().items() if k in ("http", "https")}
    extra = proxies()
    if extra != env_p and not urllib.request.proxy_bypass(urllib.parse.urlsplit(url).hostname or ""):
        return urllib.request.build_opener(urllib.request.ProxyHandler(extra)).open(req, timeout=timeout)
    return urllib.request.urlopen(req, timeout=timeout)   # the module function: tests may replace it


class Response:
    def __init__(self, status: int, headers: Dict[str, str], body: bytes, url: str = "") -> None:
        self.status, self.headers, self.body, self.url = status, headers, body, url

    def json(self) -> Any:
        return json.loads(self.body.decode("utf-8") or "null")

    def __iter__(self):  # (status, headers, body)
        return iter((self.status, self.headers, self.body))


def _read_all(r: Any, clock: StallClock, gate: PauseGate, throttle: Optional[Throttle], block: int = 16384,
              sink: Optional[Callable[[bytes], None]] = None, on_bytes: Optional[Callable[[int], None]] = None,
              limit: int = 0) -> bytes:
    out = bytearray()
    while True:
        if limit and len(out) > limit:
            break
        if gate.paused:
            clock.shift(gate.wait())
        gate.check()
        b = r.read(block)
        if not b:
            break
        clock.alive(len(b))
        if throttle:
            throttle.take(len(b))
        if sink:
            sink(b)
        else:
            out += b
        if on_bytes:
            on_bytes(len(b))
    return bytes(out)


def request(method: str, url: str, headers: Optional[Dict[str, str]] = None, data: Optional[bytes] = None, *,
            idempotent: Optional[bool] = None, attempts: Optional[int] = None, stall: Optional[float] = None,
            log: Optional[Log] = None, gate: PauseGate = NO_GATE, proxy: Optional[Dict[str, str]] = None,
            what: str = "", raise_for_status: bool = False, backoff: Optional[Backoff] = None,
            retry_status: Iterable[int] = RETRY_STATUS, max_bytes: int = 0) -> Response:
    """One HTTP request with retries. Idempotent requests (GET/HEAD/PUT/DELETE/OPTIONS by default, or
    ``idempotent=True``) are retried on drops, stalls, timeouts and 408/429/5xx (Retry-After honoured); a non-idempotent
    one is retried only when it never reached the server (connection refused / DNS). The socket timeout is the stall
    limit (no byte for that long), never a limit on total time: a slow answer is waited for. Returns Response (also an
    HTTP error status, unless ``raise_for_status``)."""
    s = settings()
    idem = method.upper() in ("GET", "HEAD", "PUT", "DELETE", "OPTIONS") if idempotent is None else idempotent
    clock_base = float(stall or s["stall_secs"])
    n_att = int(attempts or s["attempts"])
    retry_status = tuple(retry_status)
    say = log or (lambda m: None)
    label = what or urllib.parse.urlsplit(url).netloc

    def once(n: int) -> Response:
        clock = StallClock(clock_base, float(s["stall_max"]))
        req = urllib.request.Request(url, data=data, method=method.upper(), headers=dict(headers or {}))
        req.add_header("User-Agent", (headers or {}).get("User-Agent") or "khordegir-studio")
        try:
            with _open(req, timeout=clock.limit, proxy=proxy) as r:
                body = _read_all(r, clock, gate, None, limit=max_bytes)
                hdrs = getattr(r, "headers", None) or {}
                return Response(getattr(r, "status", 200) or 200, {k.lower(): v for k, v in hdrs.items()}, body,
                                getattr(r, "geturl", lambda: url)())
        except urllib.error.HTTPError as e:
            try:
                body = e.read() or b""
            except Exception:  # noqa: BLE001
                body = b""
            resp = Response(e.code, {k.lower(): v for k, v in (e.headers or {}).items()}, body, url)
            if e.code in retry_status and idem:
                ra = resp.headers.get("retry-after", "")
                err = NetError(f"{label}: HTTP {e.code}", "http", e.code)
                err.resp = resp  # type: ignore[attr-defined]
                err.retry_after = float(ra) if ra.isdigit() else 0.0  # type: ignore[attr-defined]
                raise err
            return resp
        except (socket.timeout, TimeoutError) as e:
            raise Stalled(f"{label}: no data for {int(clock.limit)} s") from e
        except urllib.error.URLError as e:
            reason = getattr(e, "reason", e)
            if not idem and not isinstance(reason, (ConnectionRefusedError, socket.gaierror)):
                raise NetError(f"{label}: {reason} (not retried: the request may have reached the server)", "unsure")
            raise NetError(f"{label}: {reason}", "offline") from e
        except OSError as e:
            if not idem:
                raise NetError(f"{label}: {e} (not retried: the request may have reached the server)", "unsure")
            raise NetError(f"{label}: {e}", "offline") from e

    def on_retry(a: int, of: int, w: float, e: BaseException) -> None:
        say(f"⟳ weak connection ({_short(e)}) — retrying {label} (attempt {a + 1}/{of}) in {w:.0f} s…")

    bo = backoff or Backoff(s["backoff_base"], s["backoff_cap"])

    def _sleep_for(e_holder: List[BaseException]) -> Callable[[float], None]:
        return lambda w: gate.sleep(max(w, getattr(e_holder[0], "retry_after", 0.0) if e_holder else w))
    last: List[BaseException] = []

    def tracked(n: int) -> Response:
        try:
            return once(n)
        except BaseException as e:  # noqa: BLE001
            last[:] = [e]
            raise
    try:
        resp = retry(tracked, attempts=n_att, backoff=bo, gate=gate, on_retry=on_retry, sleep=_sleep_for(last),
                     retryable=lambda e: isinstance(e, NetError) and e.code != "unsure" and is_transient(e))
    except NetError as e:
        if e.status and not raise_for_status:
            return getattr(e, "resp", None) or Response(e.status, {}, b"", url)
        raise
    if raise_for_status and resp.status >= 400:
        raise NetError(f"{label}: HTTP {resp.status}", "http", resp.status)
    return resp


def get_json(url: str, headers: Optional[Dict[str, str]] = None, **kw: Any) -> Any:
    r = request("GET", url, headers, raise_for_status=True, **kw)
    return r.json()


def _short(e: BaseException) -> str:
    t = str(e).strip().splitlines()[0] if str(e).strip() else type(e).__name__
    return t[:120]


# ------------------------------------------------------------------ resumable, verified downloads
def git_blob_sha(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def file_hash(path: Path, kind: str = "sha256") -> str:
    size = path.stat().st_size
    h = hashlib.sha1(b"blob %d\0" % size) if kind == "git" else hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def download(url: str, dest: Path, *, size: Optional[int] = None, sha256: Optional[str] = None,
             git_sha: Optional[str] = None, headers: Optional[Dict[str, str]] = None,
             progress: Optional[Callable[[int, Optional[int], Optional[float]], None]] = None,
             log: Optional[Log] = None, attempts: Optional[int] = None, stall: Optional[float] = None,
             gate: PauseGate = NO_GATE, throttle: Optional[Throttle] = None, backoff: Optional[Backoff] = None,
             proxy: Optional[Dict[str, str]] = None, label: str = "") -> Path:
    """Download ``url`` to ``dest``, resumably: what arrived stays in ``<dest>.part``; the next attempt (now, after a
    drop or a stall; or on the next run) asks only for the rest (HTTP Range; a server that ignores Range starts over).
    Retried with backoff + jitter, the try count reset by every attempt that brought new bytes. Checked (``size``,
    ``sha256``, ``git_sha`` = the git blob id) before it is moved into place atomically; a wrong file is never kept.
    ``progress(done, total, rate)``."""
    s = settings()
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    name = label or dest.name
    say = log or (lambda m: None)

    def good(p: Path) -> bool:
        if size is not None and p.stat().st_size != size:
            return False
        if sha256 and file_hash(p) != sha256:
            return False
        if git_sha and file_hash(p, "git") != git_sha:
            return False
        return True
    if dest.is_file() and good(dest):
        return dest
    part = dest.with_name(dest.name + ".part")
    state = {"before": 0}
    t0 = time.monotonic()

    def once(n: int) -> None:
        have = part.stat().st_size if part.is_file() else 0
        state["before"] = have
        if size is not None and have > size:
            part.unlink()
            have = 0
        if size is not None and have == size:
            return
        hdr = {"User-Agent": "khordegir-studio", "Accept-Encoding": "identity", **(headers or {})}
        if have:
            hdr["Range"] = f"bytes={have}-"
        clock = StallClock(float(stall or s["stall_secs"]), float(s["stall_max"]))
        req = urllib.request.Request(url, headers=hdr)
        try:
            with _open(req, timeout=clock.limit, proxy=proxy) as r:
                code = getattr(r, "status", None) or 200
                cl = (getattr(r, "headers", None) or {}).get("Content-Length")
                mode = "ab"
                if have and code != 206:
                    have, mode = 0, "wb"            # the server ignored Range: start this file again
                    say(f"  {name}: the server cannot resume — starting this file again")
                elif have and n == 1:
                    say(f"  ↻ resuming {name} at {_mb(have)}")
                total = size if size is not None else (int(cl) + have if cl else None)
                done = [have]

                def on_bytes(k: int) -> None:
                    done[0] += k
                    if progress:
                        el = time.monotonic() - t0
                        progress(done[0], total, (done[0] - state["before"]) / el if el > 0 else None)
                with open(part, mode) as fh:
                    _read_all(r, clock, gate, throttle, block=16384, sink=fh.write, on_bytes=on_bytes)
                    fh.flush()
                    os.fsync(fh.fileno())
                if cl and done[0] - have < int(cl):
                    raise NetError(f"{name}: connection closed early ({_mb(done[0])} so far)", "offline")
        except urllib.error.HTTPError as e:
            if e.code == 416 and have:
                return                               # nothing left (verified below)
            if e.code in RETRY_STATUS:
                raise NetError(f"{name}: HTTP {e.code}", "http", e.code)
            raise NetError(f"{name}: HTTP {e.code}", "http_fatal", e.code)
        except (socket.timeout, TimeoutError) as e:
            raise Stalled(f"{name}: no data for {int(clock.limit)} s") from e
        except (urllib.error.URLError, OSError) as e:
            if isinstance(e, NetError):
                raise
            raise NetError(f"{name}: {getattr(e, 'reason', e)}", "offline") from e

    def progressed() -> bool:
        return (part.stat().st_size if part.is_file() else 0) > state["before"]

    def on_retry(a: int, of: int, w: float, e: BaseException) -> None:
        kept = part.stat().st_size if part.is_file() else 0
        say(f"  ⟳ {name}: {_short(e)} — retrying (attempt {a + 1}/{of}) in {w:.0f} s, kept {_mb(kept)}")
    retry(once, attempts=int(attempts or s["attempts"]), backoff=backoff or Backoff(s["backoff_base"], s["backoff_cap"]),
          gate=gate, on_retry=on_retry, progressed=progressed,
          retryable=lambda e: isinstance(e, NetError) and e.code in ("offline", "stalled", "http"))
    if not part.is_file():
        part.write_bytes(b"")
    if not good(part):
        got = part.stat().st_size
        part.unlink(missing_ok=True)
        raise NetError(f"{name}: the downloaded file did not verify ({got} bytes; size/hash mismatch) — it was not kept",
                       "verify")
    os.replace(part, dest)
    return dest


def _mb(n: float) -> str:
    return f"{(n or 0) / 1048576:.1f} MB" if n >= 1048576 else f"{(n or 0) / 1024:.0f} KB"


# ------------------------------------------------------------------ child processes (git) watched for progress
def low_priority() -> None:  # pragma: no cover - runs in the child
    try:
        os.nice(10)
    except OSError:
        pass
    try:
        import ctypes
        # ioprio_set(IOPRIO_WHO_PROCESS, 0, IOPRIO_CLASS_IDLE << 13): idle disk priority (Linux), best effort
        ctypes.CDLL(None, use_errno=True).syscall(251 if os.uname().machine == "x86_64" else 30, 1, 0, 3 << 13)
    except Exception:  # noqa: BLE001
        pass


def git_env(extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", LC_ALL="C", GIT_HTTP_LOW_SPEED_LIMIT="1")
    env.update(extra or {})
    return env


def run_watched(cmd: List[str], cwd: Optional[Path] = None, *, env: Optional[Dict[str, str]] = None,
                on_line: Callable[[str], None] = lambda s: None, stall: Optional[float] = None,
                gate: PauseGate = NO_GATE, gentle: bool = False, timeout: float = 6 * 3600,
                clock: Optional[StallClock] = None) -> Tuple[int, List[str]]:
    """Run a command (git fetch / push / ls-remote …) whose stderr/stdout are its sign of life: every byte resets the
    stall clock, so a slow transfer that keeps trickling is never cut off. No byte for the (adaptive) stall limit →
    killed and Stalled raised (the caller retries). Pause = SIGSTOP (the clock stops), resume = SIGCONT. Returns
    (exit code, the last 60 output lines)."""
    s = settings()
    clock = clock or StallClock(float(stall or s["stall_secs"]), float(s["stall_max"]))
    try:
        proc = subprocess.Popen(cmd, cwd=str(cwd) if cwd else None, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                stdin=subprocess.DEVNULL, env=env or git_env(), preexec_fn=low_priority if gentle else None)
    except OSError as e:
        raise NetError(f"could not start {cmd[0]}: {e}", "fatal")
    tail: List[str] = []
    lock = threading.Lock()

    def reader(stream: Any) -> None:
        buf = b""
        while True:
            ch = stream.read1(4096) if hasattr(stream, "read1") else stream.read(1)
            if not ch:
                break
            with lock:
                clock.alive(len(ch))
            buf += ch
            parts = re.split(rb"[\r\n]", buf)
            buf = parts.pop()
            for raw in parts:
                line = raw.decode("utf-8", "replace").strip()
                if line:
                    tail.append(line)
                    del tail[:-60]
                    on_line(line)
        if buf.strip():
            line = buf.decode("utf-8", "replace").strip()
            tail.append(line)
            on_line(line)
    ths = [threading.Thread(target=reader, args=(st,), daemon=True) for st in (proc.stderr, proc.stdout)]
    for t in ths:
        t.start()
    t0 = time.monotonic()
    why = ""
    stopped = False
    while proc.poll() is None:
        try:
            proc.wait(timeout=0.1)
        except subprocess.TimeoutExpired:
            pass
        if gate.cancelled:
            why = "cancelled"
        elif gate.paused and not stopped:
            try:
                proc.send_signal(signal.SIGSTOP)
            except OSError:
                pass
            stopped = True
            p0 = time.monotonic()
            gate._run.wait()  # noqa: SLF001
            clock.shift(time.monotonic() - p0)
            t0 += time.monotonic() - p0
            try:
                proc.send_signal(signal.SIGCONT)
            except OSError:
                pass
            stopped = False
            continue
        elif clock.stalled():
            why = "stalled"
        elif time.monotonic() - t0 > timeout:
            why = "timeout"
        if why:
            proc.kill()
            proc.wait()
            break
    for t in ths:
        t.join(timeout=5)
    if why == "cancelled":
        raise Cancelled()
    if why == "stalled":
        raise Stalled(f"no data for {int(clock.limit)} s")
    if why == "timeout":
        raise NetError(f"{cmd[0]} ran longer than {int(timeout // 60)} min", "stalled")
    return proc.returncode, tail


def git_push(repo: Path, args: List[str], log: Optional[Log] = None, attempts: Optional[int] = None,
             gate: PauseGate = NO_GATE, backoff: Optional[Backoff] = None) -> str:
    """``git push <args>`` that survives a weak line: retries with backoff + jitter; after a failure the next tries use
    HTTP/1.1 (some VPNs/proxies break HTTP/2 streams) and a small ``http.postBuffer`` (smaller requests, chunked).
    git push is idempotent (pushing the same refs again is a no-op), so retrying is always safe."""
    s = settings()
    say = log or (lambda m: None)
    variants = [[], ["-c", "http.version=HTTP/1.1"], ["-c", "http.version=HTTP/1.1", "-c", "http.postBuffer=1048576"]]
    out: Dict[str, str] = {}

    def once(n: int) -> str:
        v = variants[min(n - 1, len(variants) - 1)]
        cmd = ["git", "-c", "http.lowSpeedLimit=1", "-c", f"http.lowSpeedTime={int(s['stall_secs'])}", *v, "push", *args]
        rc, tail = run_watched(cmd, repo, gate=gate)
        text = "\n".join(tail)
        if rc != 0:
            if is_transient_text(text):
                raise NetError(f"git push: {text[-300:]}", "offline")
            raise NetError(f"git push failed: {text[-400:]}", "fatal")
        out["text"] = text
        return text

    def on_retry(a: int, of: int, w: float, e: BaseException) -> None:
        say(f"⟳ git push: weak connection ({_short(e)}) — retrying (attempt {a + 1}/{of}) in {w:.0f} s…")
    return retry(once, attempts=int(attempts or s["attempts"]), backoff=backoff or Backoff(s["backoff_base"], s["backoff_cap"]),
                 gate=gate, on_retry=on_retry, retryable=lambda e: isinstance(e, NetError) and e.code in ("offline", "stalled"))
