"""HTTP side of the voice-only recording studio: ``/voice-studio/*`` routes (mounted by ``live.py`` with two hooks, like
``creator_api``) + a standalone server that needs no project at all::

    python3 -m khordegir.voice_studio_api            # http://127.0.0.1:8767/voice
    python3 -m khordegir.voice_studio_api --port 9000 --dir ~/podcast-takes

All routes are **loopback-only**: the live server also listens on the LAN for the phone prompter, but microphone
recordings stay on this computer.

* ``GET  /voice-studio/state``                          status (ffmpeg, transcript engine) + the session list
* ``GET  /voice-studio/session?id=``                    one session (takes, markers, levels, clean-up, transcript)
* ``GET  /voice-studio/audio?session=&take=&kind=``     a take's audio (kind: audio | wav | clean | raw)
* ``GET  /voice-studio/download?session=&name=``        an export (or its markers file) as an attachment
* ``POST /voice-studio/session``                        ``{name}`` → a new session
* ``POST /voice-studio/session/rename``                 ``{session, name}``
* ``POST /voice-studio/take?session=&ext=&device=``     raw audio body (the browser's recording) → the new take;
  the markers come as the ``X-Markers`` header (JSON list of ``{t, label}``)
* ``POST /voice-studio/take/update``                    ``{session, take, name?, keep?, markers?, addMarker?}``
* ``POST /voice-studio/take/delete``                    ``{session, take}``
* ``POST /voice-studio/take/process``                   ``{session, take, denoise: off|light|podcast, normalize, lufs}``
* ``POST /voice-studio/take/unprocess``                 ``{session, take}``
* ``POST /voice-studio/export``                         ``{session, takes?, format: wav|mp3, processed, gap, name}``
* ``POST /voice-studio/transcript``                     ``{session, take, lang}`` (503 + install hint without an engine)
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Optional
from urllib.parse import parse_qs, quote, unquote, urlparse

from .voice_studio import NotInstalled, VoiceStudio, VoiceStudioError

LOOPBACK = {"127.0.0.1", "::1", "::ffff:127.0.0.1"}
MAX_TAKE = 1 << 30   # 1 GiB: hours of Opus
MAX_BODY = 1 << 20
PAGE = "voice-studio.html"

_STUDIO: Optional[VoiceStudio] = None
_LOCK = threading.Lock()


def studio() -> VoiceStudio:
    global _STUDIO
    with _LOCK:
        if _STUDIO is None:
            _STUDIO = VoiceStudio()
        return _STUDIO


def set_studio(s: Optional[VoiceStudio]) -> None:
    global _STUDIO
    with _LOCK:
        _STUDIO = s


def use_project(pdir: Optional[Path]) -> None:
    """The Studio opened a project: its voice sessions live in ``<project>/voice-studio`` (kept when already set)."""
    if pdir is None:
        return
    root = Path(pdir) / "voice-studio"
    with _LOCK:
        global _STUDIO
        if _STUDIO is None or _STUDIO.root != root:
            _STUDIO = VoiceStudio(root)


def _reply(h: BaseHTTPRequestHandler, code: int, body: bytes, ctype: str, extra: Optional[Dict[str, str]] = None) -> None:
    h.send_response(code)
    h.send_header("Content-Type", ctype)
    h.send_header("Content-Length", str(len(body)))
    h.send_header("Cache-Control", "no-store")
    for k, v in (extra or {}).items():
        h.send_header(k, v)
    h.end_headers()
    if h.command != "HEAD":
        h.wfile.write(body)


def _json(h: BaseHTTPRequestHandler, obj: Any, code: int = 200) -> None:
    _reply(h, code, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")


def _send_file(h: BaseHTTPRequestHandler, f: Path, download: bool = False) -> None:
    ct = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
    if f.suffix == ".txt" or f.suffix == ".csv":
        ct += "; charset=utf-8"
    extra = {"Accept-Ranges": "none"}
    if download:
        extra["Content-Disposition"] = f"attachment; filename*=UTF-8''{quote(f.name)}"
    _reply(h, 200, f.read_bytes(), ct, extra)


def handle_voice(h: BaseHTTPRequestHandler, method: str, url=None) -> None:
    """Serve one ``/voice-studio/*`` request on any BaseHTTPRequestHandler (live.py or the standalone server)."""
    url = url or urlparse(h.path)
    p = unquote(url.path)
    q = {k: v[-1] for k, v in parse_qs(url.query).items()}
    if (h.client_address[0] if h.client_address else "") not in LOOPBACK:
        return _json(h, {"ok": False, "error": "the voice studio is only available on this computer (http://127.0.0.1)"}, 403)
    S = studio()
    try:
        if method == "GET":
            if p == "/voice-studio/state":
                return _json(h, S.status())
            if p == "/voice-studio/session":
                return _json(h, {"ok": True, "session": S.session(q.get("id", ""))})
            if p == "/voice-studio/audio":
                f = S.path_of(q.get("session", ""), q.get("take", ""), q.get("kind", "audio"))
                if q.get("kind") not in (None, "", "audio", "wav", "clean", "raw"):
                    raise VoiceStudioError("bad kind")
                if not f.is_file():
                    return _json(h, {"ok": False, "error": "the file is missing"}, 404)
                return _send_file(h, f, download=q.get("download") == "1")
            if p == "/voice-studio/download":
                return _send_file(h, S.export_path(q.get("session", ""), q.get("name", "")), download=True)
            return _json(h, {"ok": False, "error": "not found"}, 404)
        n = int(h.headers.get("Content-Length") or 0)
        if p == "/voice-studio/take":
            if n > MAX_TAKE:
                return _json(h, {"ok": False, "error": "the take is too large"}, 413)
            data = h.rfile.read(n) if n else b""
            try:
                markers = json.loads(unquote(h.headers.get("X-Markers") or "[]"))
            except ValueError:
                markers = []
            take = S.add_take(q.get("session", ""), data, q.get("ext", "webm"), markers, q.get("device", ""), q.get("name", ""))
            return _json(h, {"ok": True, "take": take, "session": S.session(q.get("session", ""))})
        if n > MAX_BODY:
            return _json(h, {"ok": False, "error": "body too large"}, 413)
        body = json.loads((h.rfile.read(n) if n else b"") or b"{}")
        if not isinstance(body, dict):
            raise VoiceStudioError("expected a JSON object")
        sid = str(body.get("session") or "")
        if p == "/voice-studio/session":
            return _json(h, {"ok": True, "session": S.create_session(str(body.get("name") or ""))})
        if p == "/voice-studio/session/rename":
            return _json(h, {"ok": True, "session": S.rename_session(sid, str(body.get("name") or ""))})
        if p == "/voice-studio/take/update":
            ch = {k: body[k] for k in ("name", "keep", "markers", "addMarker") if k in body}
            S.update_take(sid, body.get("take"), ch)
            return _json(h, {"ok": True, "session": S.session(sid)})
        if p == "/voice-studio/take/delete":
            return _json(h, {"ok": True, "session": S.delete_take(sid, body.get("take"))})
        if p == "/voice-studio/take/process":
            S.process_take(sid, body.get("take"), str(body.get("denoise") or "light"), bool(body.get("normalize", True)),
                           body.get("lufs", -16.0))
            return _json(h, {"ok": True, "session": S.session(sid)})
        if p == "/voice-studio/take/unprocess":
            S.undo_process(sid, body.get("take"))
            return _json(h, {"ok": True, "session": S.session(sid)})
        if p == "/voice-studio/export":
            takes = body.get("takes")
            takes = [str(t) for t in takes] if isinstance(takes, list) else None
            res = S.export(sid, takes, str(body.get("format") or "wav"), bool(body.get("processed", True)),
                           body.get("gap", 0.5), str(body.get("name") or ""))
            res.pop("path", None)
            return _json(h, res)
        if p == "/voice-studio/transcript":
            S.transcript(sid, body.get("take"), str(body.get("lang") or "auto"))
            return _json(h, {"ok": True, "session": S.session(sid)})
        return _json(h, {"ok": False, "error": "not found"}, 404)
    except NotInstalled as e:
        return _json(h, {"ok": False, "error": str(e), "install": "pip install faster-whisper"}, 503)
    except (VoiceStudioError, ValueError, TypeError, KeyError) as e:
        return _json(h, {"ok": False, "error": str(e)}, 400)
    except FileNotFoundError as e:
        return _json(h, {"ok": False, "error": f"missing file: {Path(str(e)).name}"}, 404)


# ------------------------------------------------------------------ standalone server (no project needed)
def make_server(host: str = "127.0.0.1", port: int = 8767) -> ThreadingHTTPServer:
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
            return _reply(self, 200, f.read_bytes(), ct + ("; charset=utf-8" if ct.startswith("text/") or ct.endswith("javascript") else ""))

        def do_GET(self):
            url = urlparse(self.path)
            p = unquote(url.path)
            if p.startswith("/voice-studio/"):
                return handle_voice(self, "GET", url)
            if p in ("/", "/voice", "/voice/"):
                return self._static("live_ui/" + PAGE)
            return self._static(p.lstrip("/"))

        def do_POST(self):
            url = urlparse(self.path)
            if url.path.startswith("/voice-studio/"):
                return handle_voice(self, "POST", url)
            return _json(self, {"ok": False, "error": "not found"}, 404)

    srv = ThreadingHTTPServer((host, port), Handler)
    srv.daemon_threads = True
    return srv


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Voice-only recording studio (no script, no slides, no project needed)")
    ap.add_argument("--port", type=int, default=8767)
    ap.add_argument("--dir", help="where the voice sessions are kept (default ~/.khordegir/voice-studio)")
    a = ap.parse_args(argv)
    if a.dir:
        set_studio(VoiceStudio(Path(a.dir).expanduser()))
    srv = make_server("127.0.0.1", a.port)
    print(f"Voice studio: http://127.0.0.1:{srv.server_address[1]}/voice   (Ctrl+C to stop)")
    print(f"  recordings: {studio().root}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
