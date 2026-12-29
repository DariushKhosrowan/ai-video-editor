"""Test helpers for weak-internet tests: a flaky / throttled TCP proxy, a git smart-HTTP server (git http-backend)
and a fake GitHub (REST API + raw.githubusercontent.com) built from a bare repository.

FlakyProxy sits in front of any local server (the client connects to the proxy as if it were the server) and, per
connection, from a seeded RNG: delays the first byte (latency), throttles to a byte rate, stalls mid-stream, drops the
connection after a random number of bytes, or truncates the answer. ``scale`` multiplies every time (latency, stalls,
1/rate) so the same profile runs fast in the suite (scale 0.1) and in real time when asked (scale 1)."""
from __future__ import annotations

import hashlib
import http.server
import json
import os
import random
import re
import socket
import subprocess
import threading
import time
import urllib.parse
from pathlib import Path
from typing import Any, Dict, Optional


# ------------------------------------------------------------------ the flaky proxy
PROFILES: Dict[str, Dict[str, Any]] = {
    # random drops, stalls and truncation on an otherwise fast line
    "flaky": {"drop_p": 0.45, "drop_after": (300, 6000), "stall_p": 0.25, "stall": (1.0, 3.0), "latency": (0.0, 0.2),
              "rate": 0},
    # a saturated uplink: 2–5 KB/s, 2–5 s latency, pauses of 60–75 s, dropped connections
    "throttled": {"drop_p": 0.3, "drop_after": (2000, 20000), "stall_p": 0.3, "stall": (60.0, 75.0),
                  "latency": (2.0, 5.0), "rate": (2048, 5120)},
    # git packs never get through (every answer is cut short); small requests do
    "kill_big": {"drop_p": 1.0, "drop_after": (1500, 1500), "stall_p": 0.0, "stall": (0, 0), "latency": (0, 0),
                 "rate": 0},
    "clean": {"drop_p": 0.0, "drop_after": (0, 0), "stall_p": 0.0, "stall": (0, 0), "latency": (0, 0), "rate": 0},
}


class FlakyProxy:
    def __init__(self, upstream_port: int, profile: str = "flaky", seed: int = 7, scale: float = 1.0,
                 first_clean: int = 0, drop_first: int = 0, stall_first: int = 0) -> None:
        self.up = upstream_port
        self.p = dict(PROFILES[profile])
        self.rng = random.Random(seed)
        self.scale = scale
        self.first_clean = first_clean          # the first N connections are not disturbed
        self.drop_first = drop_first            # … and the next N are always dropped part way
        self.stall_first = stall_first          # … and the first N disturbed ones always stall once
        self.sock = socket.socket()
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(64)
        self.port = self.sock.getsockname()[1]
        self.stats = {"conns": 0, "drops": 0, "stalls": 0, "bytes": 0}
        self._lock = threading.Lock()
        self.closed = False
        threading.Thread(target=self._accept, daemon=True).start()

    def close(self) -> None:
        self.closed = True
        try:
            self.sock.close()
        except OSError:
            pass

    def _plan(self) -> Dict[str, Any]:
        with self._lock:
            self.stats["conns"] += 1
            n = self.stats["conns"]
            r = self.rng
            p = self.p
            if n <= self.first_clean:
                return {"drop": None, "stall_at": None, "stall": 0, "latency": 0, "rate": 0}
            drop = r.randint(*p["drop_after"]) if r.random() < p["drop_p"] else None
            if n <= self.first_clean + self.drop_first:
                drop = max(1, r.randint(*p["drop_after"]))
            stall_at = r.randint(200, 4000) if r.random() < p["stall_p"] else None
            if n <= self.first_clean + self.stall_first and p["stall"][1] > 0:
                stall_at = r.randint(0, 600)
            return {"drop": drop, "stall_at": stall_at, "stall": r.uniform(*p["stall"]) * self.scale if stall_at else 0,
                    "latency": r.uniform(*p["latency"]) * self.scale,
                    "rate": (r.uniform(*p["rate"]) / self.scale) if p["rate"] else 0}

    def _accept(self) -> None:
        while not self.closed:
            try:
                c, _ = self.sock.accept()
            except OSError:
                return
            threading.Thread(target=self._serve, args=(c,), daemon=True).start()

    def _serve(self, c: socket.socket) -> None:
        plan = self._plan()
        try:
            u = socket.create_connection(("127.0.0.1", self.up))
        except OSError:
            c.close()
            return
        done = threading.Event()

        def up_pipe() -> None:                         # client → server: untouched (only latency)
            try:
                while True:
                    b = c.recv(65536)
                    if not b:
                        break
                    u.sendall(b)
            except OSError:
                pass
            try:
                u.shutdown(socket.SHUT_WR)
            except OSError:
                pass
        threading.Thread(target=up_pipe, daemon=True).start()
        sent = 0
        first = True
        stalled = False
        try:
            while True:
                b = u.recv(1024 if plan["rate"] else 65536)
                if not b:
                    break
                if first:
                    time.sleep(plan["latency"])
                    first = False
                if plan["drop"] is not None and sent + len(b) > plan["drop"]:
                    keep = max(0, plan["drop"] - sent)
                    c.sendall(b[:keep])
                    with self._lock:
                        self.stats["drops"] += 1
                    c.shutdown(socket.SHUT_RDWR)
                    break
                if plan["stall_at"] is not None and not stalled and sent + len(b) > plan["stall_at"]:
                    stalled = True                      # the line goes silent part way through this block
                    k = max(0, plan["stall_at"] - sent)
                    c.sendall(b[:k])
                    sent += k
                    b = b[k:]
                    with self._lock:
                        self.stats["stalls"] += 1
                    time.sleep(plan["stall"])
                if plan["rate"]:
                    time.sleep(len(b) / plan["rate"])
                c.sendall(b)
                sent += len(b)
                with self._lock:
                    self.stats["bytes"] += len(b)
        except OSError:
            pass
        finally:
            done.set()
            for s in (c, u):
                try:
                    s.close()
                except OSError:
                    pass


# ------------------------------------------------------------------ git smart HTTP (git http-backend as CGI)
class _GitHandler(http.server.BaseHTTPRequestHandler):
    project_root = ""
    protocol_version = "HTTP/1.0"

    def log_message(self, *a: Any) -> None:
        pass

    def _cgi(self) -> None:
        path, _, query = self.path.partition("?")
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n) if n else b""
        env = dict(os.environ, GIT_PROJECT_ROOT=self.project_root, GIT_HTTP_EXPORT_ALL="1", PATH_INFO=path,
                   QUERY_STRING=query, REQUEST_METHOD=self.command, CONTENT_TYPE=self.headers.get("Content-Type", ""),
                   CONTENT_LENGTH=str(len(body)), REMOTE_ADDR="127.0.0.1",
                   HTTP_CONTENT_ENCODING=self.headers.get("Content-Encoding", ""),
                   GIT_PROTOCOL=self.headers.get("Git-Protocol", ""))
        r = subprocess.run(["git", "http-backend"], input=body, capture_output=True, env=env)
        head, _, rest = r.stdout.partition(b"\r\n\r\n")
        if not _:
            head, _, rest = r.stdout.partition(b"\n\n")
        status = 200
        hdrs = []
        for ln in head.decode("latin-1").splitlines():
            k, _, v = ln.partition(":")
            if k.lower() == "status":
                status = int(v.strip().split()[0])
            elif k:
                hdrs.append((k, v.strip()))
        self.send_response(status)
        for k, v in hdrs:
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(rest)))
        self.end_headers()
        self.wfile.write(rest)

    do_GET = _cgi
    do_POST = _cgi


def serve(handler: Any) -> http.server.ThreadingHTTPServer:
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def git_http_server(project_root: Path) -> http.server.ThreadingHTTPServer:
    h = type("H", (_GitHandler,), {"project_root": str(project_root)})
    return serve(h)


# ------------------------------------------------------------------ fake GitHub: REST API + raw files, from a bare repo
def _g(repo: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=str(repo), capture_output=True, text=True, check=True).stdout


def _gb(repo: Path, *args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=str(repo), capture_output=True, check=True).stdout


class _GitHubHandler(http.server.BaseHTTPRequestHandler):
    bare = ""
    owner_repo = "o/r"
    calls: list = []
    protocol_version = "HTTP/1.0"

    def log_message(self, *a: Any) -> None:
        pass

    def _json(self, obj: Any, code: int = 200) -> None:
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self) -> None:  # noqa: C901
        repo = Path(self.bare)
        path = urllib.parse.unquote(self.path.split("?")[0])
        type(self).calls.append(self.path)
        pre = f"/repos/{self.owner_repo}"
        try:
            m = re.match(rf"^{pre}/git/commits/([0-9a-f]+)$", path)
            if m:
                sha = m.group(1)
                raw = _g(repo, "cat-file", "commit", sha)
                tree = re.search(r"^tree (\w+)", raw, re.M).group(1)
                parents = re.findall(r"^parent (\w+)", raw, re.M)
                msg = raw.split("\n\n", 1)[1]
                fmt = _g(repo, "log", "-1", "--format=%an%x1f%ae%x1f%aI%x1f%cn%x1f%ce%x1f%cI", sha).strip().split("\x1f")
                return self._json({"sha": sha, "tree": {"sha": tree}, "parents": [{"sha": p} for p in parents],
                                   "message": msg.rstrip("\n"),
                                   "author": {"name": fmt[0], "email": fmt[1], "date": fmt[2]},
                                   "committer": {"name": fmt[3], "email": fmt[4], "date": fmt[5]}})
            m = re.match(rf"^{pre}/compare/([0-9a-f]+)\.\.\.([0-9a-f]+)$", path)
            if m:
                a, b = m.groups()
                files = []
                out = _g(repo, "diff", "--raw", "-z", "-M", "--no-abbrev", a, b)
                parts = out.split("\0")
                i = 0
                while i < len(parts) - 1:
                    meta = parts[i]
                    if not meta.startswith(":"):
                        i += 1
                        continue
                    _m1, _m2, _s1, s2, st = meta[1:].split()
                    if st.startswith(("R", "C")):
                        old, new = parts[i + 1], parts[i + 2]
                        i += 3
                        files.append({"filename": new, "previous_filename": old, "status": "renamed", "sha": s2})
                    else:
                        p = parts[i + 1]
                        i += 2
                        stat = {"A": "added", "D": "removed", "M": "modified", "T": "changed"}.get(st[0], "modified")
                        files.append({"filename": p, "status": stat, "sha": None if stat == "removed" else s2})
                commits = [{"sha": c, "commit": {"message": _g(repo, "log", "-1", "--format=%B", c),
                                                 "author": {"name": "T"}, "committer": {"date": ""}}}
                           for c in _g(repo, "rev-list", "--reverse", f"{a}..{b}").split()]
                return self._json({"ahead_by": len(commits), "behind_by": 0, "commits": commits, "files": files,
                                   "html_url": ""})
            m = re.match(rf"^{pre}/git/trees/([0-9a-f]+)$", path)
            if m:
                rec = "recursive=1" in self.path
                out = _g(repo, "ls-tree", *(["-r"] if rec else []), "-z", m.group(1))
                tree = []
                for r in out.split("\0"):
                    if r:
                        meta, _, p = r.partition("\t")
                        mode, typ, sha = meta.split()
                        tree.append({"path": p, "mode": mode, "type": typ, "sha": sha})
                return self._json({"sha": m.group(1), "tree": tree, "truncated": False})
            m = re.match(rf"^/{self.owner_repo}/([0-9a-f]{{40}})/(.+)$", path)
            if m:                                             # raw.githubusercontent.com/<o>/<r>/<sha>/<path>
                data = _gb(repo, "show", f"{m.group(1)}:{m.group(2)}")
                rng = self.headers.get("Range")
                start = int(rng.split("=")[1].split("-")[0]) if rng else 0
                body = data[start:]
                self.send_response(206 if rng and start else 200)
                if rng and start:
                    self.send_header("Content-Range", f"bytes {start}-{len(data) - 1}/{len(data)}")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
        except subprocess.CalledProcessError:
            return self._json({"message": "Not Found"}, 404)
        return self._json({"message": "Not Found"}, 404)


def github_server(bare: Path, owner_repo: str = "o/r") -> http.server.ThreadingHTTPServer:
    h = type("GH", (_GitHubHandler,), {"bare": str(bare), "owner_repo": owner_repo, "calls": []})
    return serve(h)


def blob_sha(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def wait_port(port: int, timeout: float = 5) -> None:
    t = time.time() + timeout
    while time.time() < t:
        try:
            socket.create_connection(("127.0.0.1", port), timeout=0.5).close()
            return
        except OSError:
            time.sleep(0.05)


def maybe(x: Optional[Any]) -> Any:
    return x
