"""An in-memory Google Drive (REST v3, appDataFolder only) for the cloud-sync tests: list / metadata / download /
multipart create / media update with ``If-Match`` (412 on a stale ETag) / delete / about — through the same
``http(method, url, headers, data, timeout)`` function youtube.py uses, so the real ``cloud_sync.DriveBackend`` runs.

    drive = FakeDrive()
    cloud_sync.http = drive.http
    drive.offline = True            # every call raises OSError (no network)
    drive.before_write = fn         # runs once before the next upload is applied (another computer writes first)
"""
from __future__ import annotations

import json
import re
import threading
import urllib.parse
from typing import Any, Callable, Dict, List, Optional, Tuple


class FakeDrive:
    def __init__(self, email: str = "dariush@example.com", user_id: str = "perm-1") -> None:
        self.files: Dict[str, Dict[str, Any]] = {}
        self.n = 0
        self.offline = False
        self.disabled_api = False
        self.honor_if_match = True
        self.before_write: Optional[Callable[[], None]] = None
        self.calls: List[Tuple[str, str]] = []
        self.user = {"emailAddress": email, "displayName": "Dariush", "permissionId": user_id, "photoLink": ""}
        self.lock = threading.RLock()
        self.tokens_seen: List[str] = []

    # -------------------------------------------------- helpers for the tests
    def only(self) -> Dict[str, Any]:
        assert len(self.files) == 1, list(self.files)
        f = next(iter(self.files.values()))
        return json.loads(f["content"].decode("utf-8"))

    def write_direct(self, fid: str, doc: Dict[str, Any]) -> None:
        """Another computer's upload, bypassing the client (bumps version and ETag)."""
        with self.lock:
            f = self.files[fid]
            f["content"] = json.dumps(doc).encode()
            f["version"] += 1

    @staticmethod
    def _etag(f: Dict[str, Any]) -> str:
        return f'"{f["id"]}-v{f["version"]}"'

    def _json(self, code: int, obj: Any, extra: Optional[Dict[str, str]] = None):
        h = {"content-type": "application/json"}
        h.update(extra or {})
        return code, h, json.dumps(obj).encode()

    def _new(self, name: str, content: bytes) -> Dict[str, Any]:
        self.n += 1
        fid = f"file{self.n}"
        self.files[fid] = {"id": fid, "name": name, "content": content, "version": 1, "created": self.n, "parents": ["appDataFolder"]}
        return self.files[fid]

    # -------------------------------------------------- the HTTP surface
    def http(self, method: str, url: str, headers: Optional[Dict[str, str]] = None, data: Optional[bytes] = None,
             timeout: float = 60):
        if self.offline:
            raise OSError("network is unreachable")
        headers = {k.lower(): v for k, v in (headers or {}).items()}
        self.tokens_seen.append(headers.get("authorization", ""))
        u = urllib.parse.urlparse(url)
        q = dict(urllib.parse.parse_qsl(u.query))
        path = u.path
        self.calls.append((method, path))
        if self.disabled_api:
            return self._json(403, {"error": {"code": 403, "message": "Google Drive API has not been used in project 4242 before or it is disabled. Enable it by visiting https://console.developers.google.com/apis/api/drive.googleapis.com/overview?project=4242 then retry.",
                                              "errors": [{"reason": "accessNotConfigured"}],
                                              "details": [{"reason": "SERVICE_DISABLED", "metadata": {"service": "drive.googleapis.com", "consumer": "projects/4242"}}]}})
        with self.lock:
            if path == "/drive/v3/about":
                return self._json(200, {"user": self.user})
            if path == "/drive/v3/files" and method == "GET":
                assert q.get("spaces") == "appDataFolder", "only the hidden app folder is ever listed"
                m = re.search(r"name='([^']+)'", q.get("q", ""))
                items = [f for f in sorted(self.files.values(), key=lambda f: f["created"]) if not m or f["name"] == m.group(1)]
                return self._json(200, {"files": [{"id": f["id"], "name": f["name"], "version": str(f["version"])} for f in items]})
            m = re.fullmatch(r"/drive/v3/files/([\w-]+)", path)
            if m:
                f = self.files.get(m.group(1))
                if method == "DELETE":
                    if not f:
                        return self._json(404, {"error": {"code": 404, "message": "File not found"}})
                    del self.files[f["id"]]
                    return 204, {}, b""
                if not f:
                    return self._json(404, {"error": {"code": 404, "message": "File not found"}})
                if q.get("alt") == "media":
                    return 200, {"content-type": "application/json", "etag": self._etag(f)}, f["content"]
                return self._json(200, {"id": f["id"], "version": str(f["version"])}, {"etag": self._etag(f)})
            if path == "/upload/drive/v3/files" and method == "POST":
                assert q.get("uploadType") == "multipart"
                ctype = headers.get("content-type", "")
                boundary = ctype.split("boundary=", 1)[1]
                parts = [p for p in data.split(f"--{boundary}".encode()) if p.strip() and p.strip() != b"--"]
                meta = json.loads(parts[0].split(b"\r\n\r\n", 1)[1].strip())
                body = parts[1].split(b"\r\n\r\n", 1)[1].rstrip(b"\r\n")
                assert meta["parents"] == ["appDataFolder"]
                if self.before_write:
                    fn, self.before_write = self.before_write, None
                    fn()
                f = self._new(meta["name"], body)
                return self._json(200, {"id": f["id"], "version": str(f["version"])})
            m = re.fullmatch(r"/upload/drive/v3/files/([\w-]+)", path)
            if m and method == "PATCH":
                if self.before_write:
                    fn, self.before_write = self.before_write, None
                    fn()
                f = self.files.get(m.group(1))
                if not f:
                    return self._json(404, {"error": {"code": 404, "message": "File not found"}})
                im = headers.get("if-match")
                if self.honor_if_match and im and im != self._etag(f):
                    return self._json(412, {"error": {"code": 412, "message": "Precondition Failed", "errors": [{"reason": "conditionNotMet"}]}})
                f["content"] = data
                f["version"] += 1
                return self._json(200, {"id": f["id"], "version": str(f["version"])})
        return self._json(404, {"error": {"code": 404, "message": f"fake drive: no route {method} {path}"}})
