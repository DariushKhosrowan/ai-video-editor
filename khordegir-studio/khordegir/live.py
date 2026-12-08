"""`khordegir live <project>` — presenter teleprompter + studio stage kept in sync by ONE keypress.

    python3 -m khordegir live videos/english-convey-video1            # http://<LAN-IP>:8765
    python3 -m khordegir live videos/english-convey-video1 --port 9000

A tiny stdlib HTTP server (no extra deps) serves two pages and one shared "current beat":

* ``/stage``     — the studio stage for OBS (Browser Source, 1920×1080). Visuals ONLY, no script text.
                    Same renderer as the reel / OBS stage (``Stage.load`` + cinematic cross-transitions).
* ``/prompter``  — the presenter's own teleprompter: current beat's narration big (LTR for English decks),
                    the next beat's first line dimmed, beat N/total, chapter, elapsed timer, now/next
                    thumbnails, mirror toggle, font size ±. Works on a 2nd monitor or a phone on the same Wi-Fi.

Sync: every page subscribes to ``/live/events`` (Server-Sent Events) and posts keys to ``/live/go``.
Pages opened in the same browser also relay over ``BroadcastChannel`` so they stay in lock-step even if
the server hiccups. Right / Space / PageDown / ↓ = next · Left / PageUp / ↑ / Backspace = back ·
B / . = blank stage (toggle) · Home / End = first / last beat.  Narration text is read from the
project (``video.yaml`` → same ``say`` that ``steps.json`` exports) and never modified.
"""
from __future__ import annotations

import json
import mimetypes
import queue
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import quote, unquote, urlparse

from .project import PKG_DIR, load_project

LIVE_DIR = PKG_DIR / "live_ui"
MASTER_PROMPT = Path(__file__).resolve().parent.parent / "MASTER-PROMPT.md"

ACTIONS = ("next", "prev", "first", "last", "goto", "blank", "unblank", "reset_timer")


class LiveState:
    """Thread-safe current-beat state shared by every stage/prompter client."""

    def __init__(self, total: int):
        if total < 1:
            raise ValueError("project has no beats")
        self.total = int(total)
        self.beat = 1          # 1-based
        self.blank = False
        self.seq = 0
        self.started_at = time.time()
        self._lock = threading.Lock()
        self._subs: List[queue.Queue] = []

    def snapshot(self) -> Dict[str, Any]:
        return {"beat": self.beat, "total": self.total, "blank": self.blank, "seq": self.seq,
                "startedAt": self.started_at, "now": time.time()}

    def apply(self, action: str, beat: Optional[int] = None) -> Dict[str, Any]:
        action = str(action or "").lower()
        if action not in ACTIONS:
            raise ValueError(f"unknown action: {action!r}")
        with self._lock:
            old = (self.beat, self.blank)
            if action == "next":
                self.beat = min(self.total, self.beat + 1)
                self.blank = False
            elif action == "prev":
                self.beat = max(1, self.beat - 1)
                self.blank = False
            elif action == "first":
                self.beat, self.blank = 1, False
            elif action == "last":
                self.beat, self.blank = self.total, False
            elif action == "goto":
                self.beat = max(1, min(self.total, int(beat or 1)))
                self.blank = False
            elif action == "blank":
                self.blank = not self.blank
            elif action == "unblank":
                self.blank = False
            elif action == "reset_timer":
                self.started_at = time.time()
            changed = (self.beat, self.blank) != old or action == "reset_timer"
            if changed:
                self.seq += 1
            snap = self.snapshot()
            subs = list(self._subs) if changed else []
        for q in subs:
            try:
                q.put_nowait(snap)
            except queue.Full:
                pass
        return snap

    def subscribe(self) -> queue.Queue:
        q: queue.Queue = queue.Queue(maxsize=64)
        with self._lock:
            self._subs.append(q)
        return q

    def unsubscribe(self, q: queue.Queue) -> None:
        with self._lock:
            if q in self._subs:
                self._subs.remove(q)


def _url_for_file(uri: str, pdir: Path, extra: Dict[str, Path]) -> str:
    """Map a file:// URI produced by render._prepare_stage_slide to an http path this server serves."""
    p = Path(unquote(urlparse(uri).path))
    for root, prefix in ((pdir, "/project/"), (PKG_DIR, "/")):
        try:
            return prefix + quote(p.resolve().relative_to(root.resolve()).as_posix())
        except ValueError:
            continue
    key = f"{len(extra):04d}-{p.name}"
    extra[key] = p
    return "/file/" + quote(key)


def _rewrite_uris(obj: Any, pdir: Path, extra: Dict[str, Path]) -> Any:
    if isinstance(obj, str):
        return _url_for_file(obj, pdir, extra) if obj.startswith("file://") else obj
    if isinstance(obj, list):
        return [_rewrite_uris(v, pdir, extra) for v in obj]
    if isinstance(obj, dict):
        return {k: _rewrite_uris(v, pdir, extra) for k, v in obj.items()}
    return obj


def build_beats(proj: Dict[str, Any], extra: Optional[Dict[str, Path]] = None) -> List[Dict[str, Any]]:
    """One entry per slide: the narration for the prompter + a visuals-only stage payload."""
    from .render import _prepare_stage_slide

    pdir = Path(proj["dir"])
    extra = {} if extra is None else extra
    fmt = str(proj.get("format") or "16:9")
    slides = proj.get("slides") or []
    total = len(slides)
    beats = []
    chapter = ""
    for i, s in enumerate(slides, start=1):
        chapter = str(s.get("chapter_title") or chapter or "")
        payload = _prepare_stage_slide(s, fmt, fps=30)
        for k in ("say", "notes", "teleprompter", "captions", "_audio_path", "_srt_path"):
            payload.pop(k, None)
        payload["_totalSlides"] = total
        payload = {k: v for k, v in payload.items() if not (k.startswith("_") and k.endswith("_path"))}
        beats.append({
            "num": i,
            "say": str(s.get("say") or "").strip(),
            "act": s.get("act"),
            "chapter": chapter,
            "template": s.get("template"),
            "slide": _rewrite_uris(payload, pdir, extra),
        })
    return beats


def lan_ip() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))  # no packet is sent; picks the outbound interface
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


class LiveApp:
    def __init__(self, project_dir: str | Path):
        self.proj = load_project(project_dir, auto_lipsync=False)
        self.pdir = Path(self.proj["dir"]).resolve()
        self.extra: Dict[str, Path] = {}
        self.beats = build_beats(self.proj, self.extra)
        self.state = LiveState(len(self.beats))
        ltr = "english" in str(self.proj.get("theme") or "").lower() or str(self.proj.get("lang") or "").lower().startswith("en")
        self.meta = {
            "title": self.proj.get("title") or self.pdir.name,
            "theme": self.proj.get("theme") or "khordegir-dark",
            "format": self.proj.get("format") or "16:9",
            "dir": "ltr" if ltr or not _looks_rtl(self.beats) else "rtl",
            "total": len(self.beats),
        }

    def handler(self):
        app = self

        class H(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *a):  # quiet
                pass

            def _send(self, code: int, body: bytes, ctype: str, extra_headers: Optional[Dict[str, str]] = None):
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("Access-Control-Allow-Origin", "*")
                for k, v in (extra_headers or {}).items():
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(body)

            def _json(self, obj: Any, code: int = 200):
                self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

            def _file(self, path: Path):
                if not path.is_file():
                    return self._send(404, b"not found", "text/plain")
                ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
                if ctype.startswith("text/") or ctype in ("application/javascript",):
                    ctype += "; charset=utf-8"
                self._send(200, path.read_bytes(), ctype)

            def do_OPTIONS(self):
                self._send(204, b"", "text/plain", {"Access-Control-Allow-Methods": "GET, POST",
                                                    "Access-Control-Allow-Headers": "Content-Type"})

            def do_GET(self):
                url = urlparse(self.path)
                p = unquote(url.path)
                if p in ("/", "/index.html"):
                    return self._send(302, b"", "text/plain", {"Location": "/prompter"})
                if p in ("/stage", "/prompter", "/quest"):
                    return self._file(LIVE_DIR / f"{p[1:]}.html")
                if p == "/quest/prompt":
                    return self._send(200, MASTER_PROMPT.read_bytes(), "text/markdown; charset=utf-8")
                if p == "/quest/state":
                    q = app.pdir / "quest.json"
                    st = json.loads(q.read_text(encoding="utf-8")) if q.exists() else {}
                    st["video"] = app.pdir.name
                    return self._json(st)
                if p == "/quest/images":
                    from .images import place_images
                    return self._json(place_images(app.pdir))
                if p == "/live/state":
                    return self._json(app.state.snapshot())
                if p == "/live/meta":
                    return self._json(app.meta)
                if p == "/live/beats":
                    return self._json({"meta": app.meta, "beats": app.beats})
                if p == "/live/events":
                    return self._sse()
                if p.startswith("/project/"):
                    return self._safe(app.pdir, p[len("/project/"):])
                if p.startswith("/file/"):
                    f = app.extra.get(p[len("/file/"):])
                    return self._file(f) if f else self._send(404, b"not found", "text/plain")
                return self._safe(PKG_DIR, p.lstrip("/"))

            def _safe(self, root: Path, rel: str):
                target = (root / rel).resolve()
                try:
                    target.relative_to(root.resolve())
                except ValueError:
                    return self._send(403, b"forbidden", "text/plain")
                return self._file(target)

            def _sse(self):
                q = app.state.subscribe()
                try:
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.send_header("Connection", "keep-alive")
                    self.end_headers()
                    self.wfile.write(f"retry: 1000\ndata: {json.dumps(app.state.snapshot())}\n\n".encode())
                    self.wfile.flush()
                    while True:
                        try:
                            snap = q.get(timeout=15)
                            self.wfile.write(f"data: {json.dumps(snap)}\n\n".encode())
                        except queue.Empty:
                            self.wfile.write(b": ping\n\n")
                        self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError, OSError):
                    pass
                finally:
                    app.state.unsubscribe(q)
                    self.close_connection = True

            def do_POST(self):
                url = urlparse(self.path)
                n = int(self.headers.get("Content-Length") or 0)
                if url.path in ("/quest/state", "/quest/ingest"):
                    try:
                        body = json.loads(self.rfile.read(n) or b"{}")
                        if url.path == "/quest/state":
                            (app.pdir / "quest.json").write_text(json.dumps(body, ensure_ascii=False, indent=1), encoding="utf-8")
                            return self._json({"ok": True})
                        from .images import new_project
                        res = new_project(str(body.get("name") or "new-video"), str(body.get("text") or ""), app.pdir.parent,
                                          overwrite=bool(body.get("force")))
                        return self._json({"ok": True, **res})
                    except (ValueError, TypeError, FileExistsError, OSError) as e:
                        return self._json({"ok": False, "error": str(e)}, 400)
                if url.path != "/live/go":
                    return self._send(404, b"not found", "text/plain")
                try:
                    body = json.loads(self.rfile.read(n) or b"{}")
                    snap = app.state.apply(body.get("action"), body.get("beat"))
                except (ValueError, TypeError) as e:
                    return self._json({"ok": False, "error": str(e)}, 400)
                return self._json({"ok": True, **snap})

        return H

    def make_server(self, host: str = "0.0.0.0", port: int = 8765) -> ThreadingHTTPServer:
        srv = ThreadingHTTPServer((host, port), self.handler())
        srv.daemon_threads = True
        return srv


def _looks_rtl(beats: List[Dict[str, Any]]) -> bool:
    text = " ".join(b["say"] for b in beats[:10])
    rtl = sum(1 for ch in text if "\u0590" <= ch <= "\u08ff")
    return rtl > len(text) * 0.2


def serve(project_dir: str | Path, host: str = "0.0.0.0", port: int = 8765) -> None:
    app = LiveApp(project_dir)
    srv = app.make_server(host, port)
    port = srv.server_address[1]
    ip = lan_ip()
    print(f"khordegir live · {app.meta['title']} · {app.meta['total']} beats")
    print(f"  Stage (OBS Browser Source, 1920x1080): http://127.0.0.1:{port}/stage")
    print(f"  Prompter (this PC / 2nd monitor):      http://127.0.0.1:{port}/prompter")
    print(f"  Prompter (phone/tablet, same Wi-Fi):   http://{ip}:{port}/prompter")
    print(f"  Creator Quest (game plan + master prompt): http://127.0.0.1:{port}/quest")
    print("  Keys (either window): Right/Space/PageDown = next · Left/PageUp = back · B = blank · Home/End")
    print("  Ctrl+C to stop.")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
