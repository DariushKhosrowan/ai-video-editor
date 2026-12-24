"""A local stand-in for www.googleapis.com, enough for `khordegir publish` (YouTube's resumable upload protocol:
https://developers.google.com/youtube/v3/guides/using_resumable_upload_protocol). Used by test_upload_worker.py, whose
uploads run in OTHER processes (the background uploader), so ``youtube.http`` cannot be monkeypatched there: they reach
this server through ``KHORDEGIR_GOOGLEAPIS_BASE``.

* ``POST /upload/youtube/v3/videos?uploadType=resumable`` → ``200`` + ``Location: <base>/upload/session/<n>``
* ``PUT  /upload/session/<n>`` with ``Content-Range: bytes a-b/size`` → ``308`` + ``Range: bytes=0-b`` (or ``201`` with
  the video resource when the last byte arrived); ``bytes */size`` asks how much it has. Bytes are read slowly
  (``rate`` bytes/s) so a test can kill a process mid-chunk; a chunk cut off counts only what arrived in full chunks
  (like Google: only persisted bytes are confirmed).
* ``GET /youtube/v3/channels`` · ``playlistItems`` · ``videos`` · ``POST thumbnails/set`` · anything else → small JSON.
"""
from __future__ import annotations

import hashlib
import json
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List

CHANNEL = {"items": [{"id": "UC1", "snippet": {"title": "Test Channel", "customUrl": "@test",
                                                "thumbnails": {"default": {"url": "https://yt3.example/a.jpg"}}},
                      "statistics": {"subscriberCount": "1"}, "contentDetails": {"relatedPlaylists": {"uploads": "UU1"}}}]}


class FakeYouTube:
    def __init__(self, rate: float = 4 * 1024 * 1024) -> None:
        self.rate = rate
        self.sessions: Dict[str, Dict[str, Any]] = {}
        self.calls: List[tuple] = []
        self.lock = threading.Lock()
        fake = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a: Any) -> None:  # quiet
                pass

            def _send(self, code: int, body: Any = None, headers: Dict[str, str] = None) -> None:
                b = json.dumps(body).encode() if body is not None else b""
                self.send_response(code)
                for k, v in (headers or {}).items():
                    self.send_header(k, v)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                if b:
                    self.wfile.write(b)

            def do_GET(self) -> None:
                fake.calls.append(("GET", self.path))
                if "/youtube/v3/channels" in self.path:
                    return self._send(200, CHANNEL)
                return self._send(200, {"items": []})

            def do_POST(self) -> None:
                n = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(n) if n else b""
                fake.calls.append(("POST", self.path))
                if self.path.startswith("/upload/youtube/v3/videos") and "uploadType=resumable" in self.path:
                    with fake.lock:
                        sid = str(len(fake.sessions) + 1)
                        fake.sessions[sid] = {"size": int(self.headers.get("X-Upload-Content-Length") or 0), "data": bytearray(),
                                              "meta": json.loads(body or b"{}"), "puts": []}
                    host = self.headers.get("Host")
                    return self._send(200, {}, {"Location": f"http://{host}/upload/session/{sid}"})
                if "/thumbnails/set" in self.path:
                    return self._send(200, {"items": []})
                return self._send(200, {"id": "x", "items": []})

            def do_PUT(self) -> None:
                m = re.match(r"/upload/session/(\d+)", self.path)
                s = fake.sessions.get(m.group(1)) if m else None
                if not s:
                    return self._send(404, {"error": {"message": "no such session"}})
                n = int(self.headers.get("Content-Length") or 0)
                rng = self.headers.get("Content-Range", "")
                fake.calls.append(("PUT", self.path, rng))
                mm = re.match(r"bytes (\d+)-(\d+)/(\d+)", rng)
                if mm:
                    a = int(mm.group(1))
                    got = bytearray()
                    t0 = time.time()
                    while len(got) < n:  # slowly: a test can kill the uploader mid-chunk
                        part = self.rfile.read(min(65536, n - len(got)))
                        if not part:
                            break
                        got += part
                        want = len(got) / fake.rate
                        if time.time() - t0 < want:
                            time.sleep(want - (time.time() - t0))
                    s["puts"].append((a, a + len(got)))
                    if len(got) == n and a == len(s["data"]):  # a whole chunk that continues the stored bytes
                        s["data"] += got
                elif n:
                    self.rfile.read(n)
                have = len(s["data"])
                if have >= s["size"] and s["size"]:
                    s["done"] = True
                    return self._send(201, {"id": "vid" + self.path.rsplit("/", 1)[1], "status": {"privacyStatus": "private"}})
                return self._send(308, None, {"Range": f"bytes=0-{have - 1}"} if have else {})

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.srv.daemon_threads = True
        self.base = f"http://127.0.0.1:{self.srv.server_address[1]}"
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def received(self) -> int:
        return max((len(s["data"]) for s in self.sessions.values()), default=0)

    def digest(self, sid: str = "1") -> str:
        return hashlib.sha256(bytes(self.sessions[sid]["data"])).hexdigest()

    def close(self) -> None:
        self.srv.shutdown()
        self.srv.server_close()
