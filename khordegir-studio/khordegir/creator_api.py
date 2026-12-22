"""HTTP side of Creator Quest: ``/creator/*`` routes (mounted by ``live.py`` with two lines) + a standalone server.

    python3 -m khordegir.creator_api            # http://127.0.0.1:8766/quest — no project needed
    python3 -m khordegir.creator_api --port 9000

Routes (all **loopback-only**: the live server listens on the LAN for the phone prompter, but quest state and
YouTube data stay on this computer):

* ``GET  /creator/state[?force=1]``  → ``{view, stats, yt, effects}`` (stats from cache; refetched when older than the
  refresh interval or with ``force``; new stats are merged into the game and their effects returned once)
* ``POST /creator/action``           ``{type: task|quest|publish|start_next|dismiss|settings|refresh, …}`` → ``{effects, view}``
* ``GET  /creator/yt/connect``       → 302 to Google's consent screen (loopback redirect + PKCE)
* ``GET  /creator/yt/callback``      ← Google; stores the refresh token, then 302 → ``/quest?yt=connected``
* ``POST /creator/yt/disconnect``    revoke + delete the token
* ``POST /creator/stats/manual``     ``{channel: {subs, views, videos}, videos: [...]}``
* ``POST /creator/stats/csv``        raw YouTube Studio "Table data.csv"
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable, Dict, Optional
from urllib.parse import parse_qs, unquote, urlparse

from . import creator_quest as cq
from .youtube_stats import CALLBACK_PATH, YouTubeStats, YTError

LOOPBACK = {"127.0.0.1", "::1", "::ffff:127.0.0.1"}
MAX_BODY = 5 << 20


class CreatorHub:
    def __init__(self, cdir: Optional[Path] = None, yt: Optional[YouTubeStats] = None, rng=None,
                 clock: Callable[[], float] = time.time, today=None):
        self.dir = Path(cdir or cq.creator_dir())
        self.yt = yt or YouTubeStats(self.dir, clock=clock)
        self.rng, self.clock, self._today = rng, clock, today
        self.lock = threading.Lock()

    @property
    def state_path(self) -> Path:
        return self.dir / "quest-state.json"

    def ctx(self, snap: Optional[Dict[str, Any]] = None) -> cq.Ctx:
        return cq.Ctx(today=self._today() if self._today else None, now=self.clock(), rng=self.rng, snapshot=snap)

    def _stats(self, st: Dict[str, Any], force: bool = False) -> Dict[str, Any]:
        return self.yt.get_stats(max_age=60 * float(st["settings"].get("refresh_minutes", 15)), force=force)

    def _sync(self, st: Dict[str, Any], snap: Dict[str, Any], c: cq.Ctx) -> list:
        mark = f"{snap.get('source')}:{snap.get('fetched_at')}"
        if snap.get("source") in (None, "none") or not snap.get("fetched_at") or st.get("last_ingest") == mark:
            return []
        st["last_ingest"] = mark
        return cq.ingest_stats(st, snap, c)

    @staticmethod
    def _public_stats(snap: Dict[str, Any]) -> Dict[str, Any]:
        return {k: snap.get(k) for k in ("source", "fetched_at", "channel", "videos", "period", "daily", "error", "warnings", "cached")}

    def state(self, force: bool = False) -> Dict[str, Any]:
        with self.lock:
            st = cq.load_state(self.state_path)
            snap = self._stats(st, force)
            c = self.ctx(snap)
            effects = self._sync(st, snap, c)
            v = cq.view(st, c)
            cq.save_state(st, self.state_path)
        return {"ok": True, "view": v, "stats": self._public_stats(snap), "yt": self.yt.status(), "effects": effects}

    def action(self, body: Dict[str, Any]) -> Dict[str, Any]:
        with self.lock:
            st = cq.load_state(self.state_path)
            snap = self._stats(st, force=body.get("type") == "refresh")
            c = self.ctx(snap)
            effects = self._sync(st, snap, c) + cq.apply_action(st, body, c)
            v = cq.view(st, c)
            cq.save_state(st, self.state_path)
        return {"ok": True, "effects": effects, "view": v, "stats": self._public_stats(snap), "yt": self.yt.status()}


_HUB: Optional[CreatorHub] = None
_HUB_LOCK = threading.Lock()


def hub() -> CreatorHub:
    global _HUB
    with _HUB_LOCK:
        if _HUB is None:
            _HUB = CreatorHub()
        return _HUB


def set_hub(h: Optional[CreatorHub]) -> None:
    global _HUB
    _HUB = h


def _reply(h: BaseHTTPRequestHandler, code: int, body: bytes, ctype: str, extra: Optional[Dict[str, str]] = None) -> None:
    h.send_response(code)
    h.send_header("Content-Type", ctype)
    h.send_header("Content-Length", str(len(body)))
    h.send_header("Cache-Control", "no-store")
    for k, v in (extra or {}).items():
        h.send_header(k, v)
    h.end_headers()
    h.wfile.write(body)


def _json(h: BaseHTTPRequestHandler, obj: Any, code: int = 200) -> None:
    _reply(h, code, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")


def _page(h: BaseHTTPRequestHandler, title: str, msg: str, code: int = 200) -> None:
    html = (f"<!doctype html><meta charset=utf-8><title>{title}</title><body dir=rtl style='font:16px Vazirmatn,system-ui;"
            f"background:#05070b;color:#f8fafc;padding:40px'><h2>{title}</h2><p>{msg}</p><p><a style='color:#f5b700' "
            f"href='/quest'>بازگشت به کوئست · Back to Quest</a></p></body>")
    _reply(h, code, html.encode("utf-8"), "text/html; charset=utf-8")


def handle_creator(h: BaseHTTPRequestHandler, method: str, url=None) -> None:
    """Serve one ``/creator/*`` request on any BaseHTTPRequestHandler (live.py or the standalone server)."""
    url = url or urlparse(h.path)
    p = unquote(url.path)
    qs = {k: v[-1] for k, v in parse_qs(url.query).items()}
    if (h.client_address[0] if h.client_address else "") not in LOOPBACK:
        return _json(h, {"ok": False, "error": "Creator Quest is only available on this computer (http://127.0.0.1)"}, 403)
    H = hub()
    try:
        if method == "GET":
            if p == "/creator/state":
                return _json(h, H.state(force=qs.get("force") == "1"))
            if p == "/creator/yt/connect":
                port = h.server.server_address[1]
                try:
                    return _reply(h, 302, b"", "text/plain", {"Location": H.yt.auth_url(f"http://127.0.0.1:{port}{CALLBACK_PATH}")})
                except YTError as e:
                    return _page(h, "یوتیوب هنوز تنظیم نشده · YouTube not configured",
                                 "فایل <code>.creator/youtube-client.json</code> را بساز (راهنما در README-fa.md). "
                                 f"<br><small>{e}</small>", 400)
            if p == CALLBACK_PATH:
                if qs.get("error"):
                    return _page(h, "اتصال لغو شد · Connection cancelled", qs["error"], 400)
                try:
                    H.yt.finish_auth(qs.get("code", ""), qs.get("state", ""))
                except YTError as e:
                    return _page(h, "اتصال ناموفق · Connection failed", str(e), 400)
                return _reply(h, 302, b"", "text/plain", {"Location": "/quest?yt=connected"})
            return _json(h, {"ok": False, "error": "not found"}, 404)
        n = int(h.headers.get("Content-Length") or 0)
        if n > MAX_BODY:
            return _json(h, {"ok": False, "error": "body too large"}, 413)
        raw = h.rfile.read(n) if n else b""
        if p == "/creator/stats/csv":
            res = H.yt.import_csv(raw.decode("utf-8-sig", errors="replace"))
            return _json(h, {**res, **H.state()})
        body = json.loads(raw or b"{}")
        if not isinstance(body, dict):
            raise ValueError("expected a JSON object")
        if p == "/creator/action":
            return _json(h, H.action(body))
        if p == "/creator/yt/disconnect":
            H.yt.disconnect()
            return _json(h, H.state())
        if p == "/creator/stats/manual":
            H.yt.save_manual(body)
            return _json(h, H.state())
        return _json(h, {"ok": False, "error": "not found"}, 404)
    except (ValueError, TypeError, KeyError) as e:
        return _json(h, {"ok": False, "error": str(e)}, 400)


# ------------------------------------------------------------------ standalone server (no project needed)
def make_server(host: str = "127.0.0.1", port: int = 8766) -> ThreadingHTTPServer:
    from .project import PKG_DIR

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):
            pass

        def _static(self, rel: str):
            root = PKG_DIR.resolve()
            f = (root / rel).resolve()
            try:
                f.relative_to(root)
            except ValueError:
                return _reply(self, 403, b"forbidden", "text/plain")
            if not f.is_file():
                return _reply(self, 404, b"not found", "text/plain")
            ct = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
            return _reply(self, 200, f.read_bytes(), ct + ("; charset=utf-8" if ct.startswith("text/") else ""))

        def do_GET(self):
            url = urlparse(self.path)
            p = unquote(url.path)
            if p.startswith("/creator/"):
                return handle_creator(self, "GET", url)
            if p in ("/", "/quest", "/quest/"):
                return self._static("live_ui/quest.html")
            if p == "/quest/prompt":
                mp = PKG_DIR.parent / "MASTER-PROMPT.md"
                return _reply(self, 200, mp.read_bytes(), "text/markdown; charset=utf-8")
            if p == "/quest/state":  # no project open: the page keeps per-video progress in the browser only
                return _json(self, {})
            if p.startswith("/quest/"):  # per-video endpoints need `khordegir live <project>`
                return _json(self, {"ok": False, "error": "open a project with khordegir live"}, 404)
            return self._static(p.lstrip("/"))

        def do_POST(self):
            url = urlparse(self.path)
            if url.path.startswith("/creator/"):
                return handle_creator(self, "POST", url)
            return _json(self, {"ok": False, "error": "not found"}, 404)

    srv = ThreadingHTTPServer((host, port), Handler)
    srv.daemon_threads = True
    return srv


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Creator Quest (streaks, quests, YouTube stats) without a project")
    ap.add_argument("--port", type=int, default=8766)
    a = ap.parse_args(argv)
    srv = make_server("127.0.0.1", a.port)
    print(f"Creator Quest: http://127.0.0.1:{srv.server_address[1]}/quest   (Ctrl+C to stop)")
    print(f"  private files: {cq.creator_dir()}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
