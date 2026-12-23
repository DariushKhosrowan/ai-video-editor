"""The background uploader: YouTube uploads run in their own detached process, not in the Studio.

    python3 -m khordegir upload-worker status        # the worker + every upload in its queue
    python3 -m khordegir upload-worker ensure        # start the worker when uploads wait and none runs
    python3 -m khordegir upload-worker cancel <id>   # · retry <id> · dismiss <id>
    python3 -m khordegir upload-worker run           # the worker itself (started detached by the Studio)

Why: an upload of a long video takes an hour on a slow line. As a child of the Studio it ended when the Studio was
closed, restarted or updated. Here the Studio only *hands the upload over* (``enqueue``) and watches it; the worker
runs in its own session / process group, so it outlives the Studio, the desktop app and a self-update, and a later
Studio re-attaches to it (``list_jobs`` → the Studio's job panel).

How it stays correct:

* **Persistent queue** in ``~/.khordegir/upload-queue/`` (``KHORDEGIR_CONFIG_DIR``): ``jobs/<id>.json`` (state,
  attempts, next retry, progress, the resumable session's byte offset, result, error), ``logs/<id>.log``, a
  ``cancel/<id>`` flag. Every write is atomic (tmp + ``os.replace``) and made under ``queue.lock``.
* **One worker per user**: ``worker.lock`` is held (``flock`` / ``msvcrt.locking``) for the worker's life; a second
  worker exits at once. A worker that died (crash, reboot) leaves ``running`` jobs behind; the next worker re-queues
  them and they resume.
* **Resumable uploads**: each job runs ``khordegir publish`` (pre-flight → upload → captions → thumbnail → playlist →
  schedule). Its upload uses YouTube's resumable protocol: the session URI is saved before the first byte
  (``youtube.session_file``) and a rerun asks YouTube which bytes it already has (``Content-Range: bytes */size``) and
  continues from there. The steps after the upload are a ``steps.Job``, so a rerun never uploads twice.
* **Retries**: a run that ended on a network-type error is retried with backoff (30 s, 2, 5, 15, 30 min — up to
  ``MAX_ATTEMPTS``); a killed run (worker crash, reboot) is resumed at once; a real error (pre-flight, duplicate,
  sign-in) fails the job with its reason.
* **Pinned code**: a job runs from a *snapshot* of the khordegir package taken when it was queued
  (``code/<hash>/khordegir``, by content), never from the git checkout — a self-update that rewrites the checkout
  mid-upload cannot hand the running upload half-updated modules. The worker itself runs from a snapshot too.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional

PKG = Path(__file__).resolve().parent
ACTIVE = ("queued", "running")
ENDED = ("done", "failed", "cancelled")
MAX_ATTEMPTS = 6
BACKOFF = (30, 120, 300, 900, 1800)  # seconds before retry 1, 2, 3 … (the last repeats)
CRASH_DELAY = 3                       # a run that was killed (not by us): resume after this
IDLE_EXIT = float(os.environ.get("KHORDEGIR_UPLOAD_WORKER_IDLE") or 90)  # the worker exits after this long with nothing to do
SNAPSHOT_SKIP = {"__pycache__", "assets", "gallery", "templates"}  # big data the uploader never reads
SNAPSHOT_KEEP_DAYS = 2
_POPENS: List[Any] = []               # workers this process started (reaped in a thread: no zombies)

TRANSIENT = re.compile(r"network|timed? ?out|temporar|connection|unreachable|reset by peer|no route|ssl|"
                       r"name or service|getaddrinfo|http (5\d\d|429)|error 5\d\d|busy \(429\)|no connection|stalled|"
                       r"broken pipe|remote end closed", re.I)
FATAL = re.compile(r"pre-flight failed|already on youtube|already on the channel|fix these first|reconnect|"
                   r"connect youtube|permission|refused the upload: http 4|quota|invalid_grant|no such file|not a project", re.I)


# ------------------------------------------------------------------ files
def queue_dir() -> Path:
    from .prefs_store import config_dir
    d = config_dir() / "upload-queue"
    for sub in ("jobs", "logs", "cancel", "code"):
        (d / sub).mkdir(parents=True, exist_ok=True)
    return d


def _job_path(jid: str) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", jid or ""):
        raise ValueError(f"not an upload job id: {jid!r}")
    return queue_dir() / "jobs" / f"{jid}.json"


def log_path(jid: str) -> Path:
    _job_path(jid)
    return queue_dir() / "logs" / f"{jid}.log"


def _atomic_json(path: Path, data: Any) -> None:
    tmp = path.with_name(f".{path.name}.{os.getpid()}.{uuid.uuid4().hex[:6]}.tmp")
    fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)  # private: the session URI is in it
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1, default=str)
        f.flush()
        try:
            os.fsync(f.fileno())
        except OSError:
            pass
    os.replace(tmp, path)


def _read(path: Path) -> Optional[Dict[str, Any]]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


class FileLock:
    """An exclusive OS lock on a file (released when the process dies, so a crashed worker never blocks the next)."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.fh: Any = None

    def acquire(self, blocking: bool = True, timeout: float = 10.0) -> bool:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.fh = open(self.path, "a+")
        end = time.time() + timeout
        while True:
            try:
                if os.name == "nt":
                    import msvcrt
                    self.fh.seek(0)
                    msvcrt.locking(self.fh.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(self.fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                return True
            except OSError:
                if not blocking or time.time() > end:
                    self.fh.close()
                    self.fh = None
                    return False
                time.sleep(0.02)

    def release(self) -> None:
        if not self.fh:
            return
        try:
            if os.name == "nt":
                import msvcrt
                self.fh.seek(0)
                msvcrt.locking(self.fh.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.fh.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass
        self.fh.close()
        self.fh = None

    def __enter__(self) -> "FileLock":
        if not self.acquire():
            raise TimeoutError(f"could not lock {self.path}")
        return self

    def __exit__(self, *a: Any) -> None:
        self.release()


def _qlock() -> FileLock:
    return FileLock(queue_dir() / "queue.lock")


def _update(jid: str, fn: Callable[[Dict[str, Any]], Optional[Dict[str, Any]]]) -> Optional[Dict[str, Any]]:
    """Read-modify-write one job under the queue lock (the Studio and the worker both write)."""
    with _qlock():
        p = _job_path(jid)
        j = _read(p)
        if j is None:
            return None
        out = fn(j)
        j = out if out is not None else j
        j["updated"] = time.time()
        _atomic_json(p, j)
        return j


# ------------------------------------------------------------------ code snapshot (a self-update never touches it)
def _code_files(src: Path) -> Iterator[Path]:
    for root, dirs, files in os.walk(src):
        dirs[:] = sorted(d for d in dirs if d not in SNAPSHOT_SKIP and not d.startswith("."))
        for f in sorted(files):
            if f.endswith((".pyc", ".pyo")) or f.startswith("."):
                continue
            yield Path(root) / f


def code_hash(src: Path = PKG) -> str:
    h = hashlib.sha1()
    for f in _code_files(src):
        rel = f.relative_to(src).as_posix()
        h.update(rel.encode() + b"\0")
        try:
            h.update(f.read_bytes())
        except OSError:
            pass
    return h.hexdigest()[:16]


def snapshot_code(src: Path = PKG) -> Path:
    """A private copy of the khordegir package (by content): ``code/<hash>/`` holding ``khordegir/``. Returns the
    folder to run ``python -m khordegir`` in. Already there → reused; a half-made copy is never used (made in a tmp
    folder, renamed into place)."""
    src = Path(src).resolve()
    if (src / "upload_worker.py").is_file() and src.parent.parent == queue_dir() / "code":
        return src.parent  # already running from a snapshot
    dst = queue_dir() / "code" / code_hash(src)
    if (dst / "khordegir" / "__main__.py").is_file():
        try:
            os.utime(dst)
        except OSError:
            pass
        return dst
    tmp = dst.with_name(f".{dst.name}.{os.getpid()}.{uuid.uuid4().hex[:6]}")
    for f in _code_files(src):
        t = tmp / "khordegir" / f.relative_to(src)
        t.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, t)
    try:
        os.replace(tmp, dst)
    except OSError:  # another process made the same snapshot meanwhile
        shutil.rmtree(tmp, ignore_errors=True)
    return dst


def prune_snapshots(keep_days: float = SNAPSHOT_KEEP_DAYS) -> int:
    """Remove code snapshots no queued / running job (nor the running worker) needs, unused for ``keep_days``."""
    need = {str(Path(j.get("code_dir") or "").resolve()) for j in list_jobs() if j.get("state") in ACTIVE}
    w = worker_info()
    if w.get("alive") and w.get("code_dir"):
        need.add(str(Path(w["code_dir"]).resolve()))
    n = 0
    for d in (queue_dir() / "code").iterdir():
        if str(d.resolve()) in need:
            continue
        try:
            if time.time() - d.stat().st_mtime > keep_days * 86400:
                shutil.rmtree(d, ignore_errors=True)
                n += 1
        except OSError:
            pass
    return n


# ------------------------------------------------------------------ the queue (Studio side)
def job_id(key: str) -> str:
    return "up-" + hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]


def job_env(args: List[str]) -> Dict[str, str]:
    """What the upload must see as the Studio saw it, though it runs from a snapshot: the studio root of the episode
    (channel.yaml, playlists), the settings folder, and the app-level Google sign-in setup folder."""
    env: Dict[str, str] = {}
    try:
        from . import channel as chn
        if len(args) > 1:
            env["KHORDEGIR_ROOT"] = str(chn.find_root(Path(args[1])))
    except Exception:  # noqa: BLE001
        pass
    from .prefs_store import config_dir
    env["KHORDEGIR_CONFIG_DIR"] = str(config_dir())
    if os.environ.get("KHORDEGIR_APP_CONFIG_DIR"):
        env["KHORDEGIR_APP_CONFIG_DIR"] = os.environ["KHORDEGIR_APP_CONFIG_DIR"]
    else:
        try:
            from . import youtube as yt
            dirs = yt.app_config_dirs()
            hit = next((d for d in dirs if (d / yt.APP_CLIENT_NAME).is_file()), dirs[0] if dirs else None)
            if hit:
                env["KHORDEGIR_APP_CONFIG_DIR"] = str(hit)
        except Exception:  # noqa: BLE001
            pass
    for k in ("KHORDEGIR_GOOGLE_CLIENT", "KHORDEGIR_GOOGLE_CLIENT_ID", "KHORDEGIR_GOOGLE_CLIENT_SECRET"):
        if os.environ.get(k):
            env[k] = os.environ[k]
    return env


def enqueue(key: str, args: List[str], *, title: str = "", meta: Optional[Dict[str, Any]] = None,
            env: Optional[Dict[str, str]] = None, python: Optional[str] = None, retry_ended: bool = True,
            fresh: bool = False, code_src: Path = PKG) -> Dict[str, Any]:
    """Hand an upload (``khordegir publish …`` args) to the background uploader. Idempotent per ``key``: a queued /
    running job is returned as it is (re-attach); a failed or cancelled one is queued again when ``retry_ended`` (its
    resumable session continues where it stopped); a finished one is returned (its result), or started again only
    with ``fresh``. The worker is NOT started here: call :func:`ensure_worker`."""
    jid = job_id(key)
    code_dir = snapshot_code(code_src)
    with _qlock():
        p = _job_path(jid)
        j = _read(p)
        now = time.time()
        if j and j.get("state") in ACTIVE:
            return j
        if j and j.get("state") == "done" and not fresh:
            return j
        if j and j.get("state") in ("failed", "cancelled") and not retry_ended and not fresh:
            return j
        new = {"id": jid, "key": key, "title": title or (j or {}).get("title") or "YouTube upload", "args": list(args),
               "python": python or sys.executable, "code_dir": str(code_dir), "env": dict(env or {}),
               "state": "queued", "attempts": 0, "max_attempts": MAX_ATTEMPTS, "next_try": 0, "created": now,
               "queued": now, "updated": now, "started": None, "finished": None, "error": "", "code": None,
               "result": None, "progress": None, "snapshot": None, "session": (j or {}).get("session"),
               "meta": dict(meta or {}), "acked": False, "runs": (j or {}).get("runs", 0), "pid": None}
        _atomic_json(p, new)
        (queue_dir() / "cancel" / jid).unlink(missing_ok=True)
    with open(log_path(jid), "a", encoding="utf-8") as f:
        f.write(f"\n— queued {time.strftime('%Y-%m-%d %H:%M:%S')} for the background uploader —\n")
    return new


def get(jid: str) -> Optional[Dict[str, Any]]:
    return _read(_job_path(jid))


def find(key: str) -> Optional[Dict[str, Any]]:
    return get(job_id(key))


def list_jobs() -> List[Dict[str, Any]]:
    out = []
    for f in sorted((queue_dir() / "jobs").glob("*.json")):
        j = _read(f)
        if j:
            out.append(j)
    out.sort(key=lambda j: (j.get("queued") or 0))
    return out


def position(jid: str) -> int:
    """1-based place among the jobs waiting to start (0: not waiting)."""
    wait = [j["id"] for j in list_jobs() if j.get("state") == "queued"]
    return wait.index(jid) + 1 if jid in wait else 0


def public(j: Dict[str, Any]) -> Dict[str, Any]:
    """A job for the Studio page: the session URI (it lets anyone holding it upload to that video) is left out."""
    s = j.get("session") or {}
    out = {k: v for k, v in j.items() if k not in ("env", "session", "python")}
    out["session"] = {"offset": s.get("offset"), "size": s.get("size"), "has_uri": bool(s.get("uri"))} if s else None
    out["position"] = position(j["id"]) if j.get("state") == "queued" else 0
    return out


def cancel(jid: str) -> Optional[Dict[str, Any]]:
    """Cancel: a queued job ends now; a running one is stopped by the worker (its process group gets SIGTERM). The
    upload session stays on disk, so a later Retry continues from the same byte."""
    (queue_dir() / "cancel" / jid).write_text(str(time.time()))

    def fn(j: Dict[str, Any]) -> None:
        if j.get("state") == "queued":
            j.update(state="cancelled", finished=time.time(), error="cancelled by you")
    return _update(jid, fn)


def retry(jid: str) -> Optional[Dict[str, Any]]:
    """Queue a failed / cancelled job again (attempts start over). The worker must be running: :func:`ensure_worker`."""
    (queue_dir() / "cancel" / jid).unlink(missing_ok=True)

    def fn(j: Dict[str, Any]) -> None:
        if j.get("state") in ("failed", "cancelled"):
            j.update(state="queued", attempts=0, next_try=0, error="", queued=time.time(), acked=False)
    return _update(jid, fn)


def ack(jid: str) -> None:
    """The Studio has shown this job's end (its export chain took the result)."""
    _update(jid, lambda j: j.update(acked=True) and None)


def dismiss(jid: str) -> bool:
    j = get(jid)
    if not j or j.get("state") in ACTIVE:
        return False
    with _qlock():
        _job_path(jid).unlink(missing_ok=True)
        log_path(jid).unlink(missing_ok=True)
        (queue_dir() / "cancel" / jid).unlink(missing_ok=True)
    return True


def read_log(jid: str, offset: int = 0) -> tuple:
    """(text after ``offset``, new offset) of a job's log."""
    try:
        with open(log_path(jid), "rb") as f:
            f.seek(offset)
            b = f.read()
        return b.decode("utf-8", "replace"), offset + len(b)
    except OSError:
        return "", offset


def settings() -> Dict[str, Any]:
    s = _read(queue_dir() / "settings.json") or {}
    return {"limit": max(1, min(4, int(s.get("limit") or 1)))}


def set_limit(limit: int) -> None:
    """How many uploads the worker runs at once (the Studio's "Upload simultaneously")."""
    _atomic_json(queue_dir() / "settings.json", {"limit": max(1, min(4, int(limit or 1)))})


# ------------------------------------------------------------------ the worker process
def _alive(pid: Any) -> bool:
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    if os.name == "nt":
        try:
            out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True, timeout=5).stdout
            return str(pid) in out
        except Exception:  # noqa: BLE001
            return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    try:  # a zombie (exited, not yet reaped by its parent) is not alive
        with open(f"/proc/{pid}/stat") as f:
            return f.read().split(")")[-1].split()[0] != "Z"
    except OSError:
        return True


def _kill_orphan(pid: int, wait: float = 10.0) -> None:
    """Stop a publish run whose worker died (only a ``khordegir`` process: a pid reused after a reboot is left alone)."""
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            if b"khordegir" not in f.read():
                return
    except OSError:
        pass
    try:
        if os.name == "posix":
            os.killpg(pid, signal.SIGTERM)
        else:
            os.kill(pid, signal.SIGTERM)
    except OSError:
        return
    end = time.time() + wait
    while _alive(pid) and time.time() < end:
        time.sleep(0.1)
    if _alive(pid) and os.name == "posix":
        try:
            os.killpg(pid, signal.SIGKILL)
        except OSError:
            pass


def worker_info() -> Dict[str, Any]:
    """The running worker (from ``worker.json`` + the lock): pid, since, code_dir, alive."""
    w = _read(queue_dir() / "worker.json") or {}
    lk = FileLock(queue_dir() / "worker.lock")
    held = not lk.acquire(blocking=False)
    if not held:
        lk.release()
    w["alive"] = bool(held and _alive(w.get("pid")))
    return w


def ensure_worker(python: Optional[str] = None, code_src: Path = PKG, wait: float = 0.0) -> Dict[str, Any]:
    """Start the worker when uploads wait and none runs. It runs detached: its own session (POSIX ``setsid``) or a
    detached process group (Windows), stdin/out not tied to the Studio, so closing / restarting the Studio, the
    desktop app or the terminal does not end it. Returns :func:`worker_info`."""
    w = worker_info()
    if w.get("alive"):
        return w
    if not any(j.get("state") in ACTIVE for j in list_jobs()):
        return w
    code_dir = snapshot_code(code_src)
    py = python or sys.executable
    env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8", KHORDEGIR_NO_VENV="1")
    env.pop("KHORDEGIR_PROGRESS", None)
    env["PYTHONPATH"] = str(code_dir)
    logf = open(queue_dir() / "worker.log", "a", encoding="utf-8")
    kw: Dict[str, Any] = dict(cwd=str(code_dir), env=env, stdin=subprocess.DEVNULL, stdout=logf, stderr=subprocess.STDOUT,
                              close_fds=True)
    if os.name == "nt":
        flags = 0x00000008 | 0x00000200 | 0x08000000  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW
        try:
            p = subprocess.Popen([py, "-m", "khordegir", "upload-worker", "run"], creationflags=flags | 0x01000000, **kw)
        except OSError:  # the parent's job object forbids breakaway: detached anyway, minus CREATE_BREAKAWAY_FROM_JOB
            p = subprocess.Popen([py, "-m", "khordegir", "upload-worker", "run"], creationflags=flags, **kw)
    else:
        p = subprocess.Popen([py, "-m", "khordegir", "upload-worker", "run"], start_new_session=True, **kw)
    logf.close()
    _POPENS.append(p)
    threading.Thread(target=p.wait, name="khordegir-upload-worker-reap", daemon=True).start()
    end = time.time() + wait
    while time.time() < end:
        w = worker_info()
        if w.get("alive") or p.poll() is not None:
            break
        time.sleep(0.05)
    return worker_info() if wait else {"alive": None, "pid": p.pid, "starting": True}


class _Run:
    """One job's ``khordegir publish`` run inside the worker: its own process group, output → the job's log, ``@@kh``
    progress → the job file (at most every 0.5 s)."""

    def __init__(self, job: Dict[str, Any], log: Callable[[str], None]) -> None:
        self.job, self.wlog = job, log
        self.id = job["id"]
        self.proc: Any = None
        self.cancelled = False
        self.tail = ""
        self.url = ""
        self.pending: Dict[str, Any] = {}
        self._last_write = 0.0
        self.thread = threading.Thread(target=self._run, name=f"upload-{self.id}", daemon=True)
        self.code: Optional[int] = None

    def start(self) -> None:
        self.thread.start()

    def _flush(self, force: bool = False) -> None:
        if not self.pending or (not force and time.time() - self._last_write < 0.5):
            return
        upd, self.pending = self.pending, {}
        self._last_write = time.time()
        _update(self.id, lambda j: j.update(upd) and None)

    def _run(self) -> None:
        j = self.job
        env = dict(os.environ, KHORDEGIR_PROGRESS="1", PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8", KHORDEGIR_NO_VENV="1",
                   KHORDEGIR_UPLOAD_JOB=self.id, PYTHONPATH=j.get("code_dir") or "", **(j.get("env") or {}))
        cmd = [j.get("python") or sys.executable, "-u", "-m", "khordegir", *j["args"]]
        with open(log_path(self.id), "a", encoding="utf-8") as logf:
            logf.write(f"— run {j.get('runs', 0) + 1} · attempt {j.get('attempts', 0) + 1} · {time.strftime('%Y-%m-%d %H:%M:%S')} · "
                       f"worker {os.getpid()} —\n")
            logf.flush()
            try:
                kw: Dict[str, Any] = {"start_new_session": True} if os.name == "posix" else {"creationflags": 0x00000200}
                self.proc = subprocess.Popen(cmd, cwd=j.get("code_dir") or None, env=env, stdin=subprocess.DEVNULL,
                                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                             errors="replace", **kw)
            except OSError as e:
                logf.write(f"✗ could not start the upload: {e}\n")
                self.tail = str(e)
                self.code = 127
                return
            _update(self.id, lambda x: x.update(pid=self.proc.pid) and None)
            assert self.proc.stdout is not None
            for line in self.proc.stdout:
                if line.startswith("@@kh "):
                    self._event(line)
                    continue
                logf.write(line)
                logf.flush()
                self.tail = (self.tail + line)[-6000:]
                m = re.match(r"\s*✓ (https://\S+)", line)
                if m:
                    self.url = m.group(1)
            self.code = self.proc.wait()
            self._flush(force=True)

    def _event(self, line: str) -> None:
        try:
            ev = json.loads(line[5:])
        except ValueError:
            return
        sess = ev.pop("session", None)
        if isinstance(sess, dict) and sess.get("uri"):
            self.pending["session"] = sess
        if ev.get("snapshot"):
            self.pending["snapshot"] = ev["snapshot"]
        if ev.get("ev") == "progress":
            self.pending["progress"] = ev
        self._flush()

    def stop(self) -> None:
        self.cancelled = True
        p = self.proc
        if p is None or p.poll() is not None:
            return
        try:
            if os.name == "posix":
                os.killpg(p.pid, signal.SIGTERM)
            else:
                p.terminate()
        except OSError:
            pass

        def later() -> None:
            try:
                p.wait(timeout=8)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(p.pid, signal.SIGKILL) if os.name == "posix" else p.kill()
                except OSError:
                    pass
        threading.Thread(target=later, daemon=True).start()

    def done(self) -> bool:
        return self.thread.ident is not None and not self.thread.is_alive()


def _backoff(attempt: int) -> int:
    return BACKOFF[min(max(attempt, 1), len(BACKOFF)) - 1]


def classify(code: Optional[int], tail: str) -> str:
    """How a run ended: ``done`` · ``crash`` (killed by a signal: resume now) · ``transient`` (retry with backoff) ·
    ``fatal``."""
    if code == 0:
        return "done"
    if code is not None and code < 0:
        return "crash"
    last = "\n".join(tail.strip().splitlines()[-12:])
    if FATAL.search(last):
        return "fatal"
    if TRANSIENT.search(last):
        return "transient"
    return "fatal"


def _finish(run: _Run) -> None:
    code, tail = run.code, run.tail
    now = time.time()
    kind = "cancelled" if run.cancelled else classify(code, tail)
    reason = next((x.strip() for x in reversed(tail.strip().splitlines()) if x.strip()), "") if code else ""
    reason = re.sub(r"^publish: ", "", reason)[:600]

    def fn(j: Dict[str, Any]) -> None:
        j.update(code=code, pid=None, runs=int(j.get("runs") or 0) + 1)
        if kind == "cancelled":
            j.update(state="cancelled", finished=now, error="cancelled by you")
        elif kind == "done":
            j.update(state="done", finished=now, error="", result={"url": run.url} if run.url else {"url": ""})
        elif kind == "crash":
            j.update(state="queued", next_try=now + CRASH_DELAY, error=f"the upload process was killed (code {code}) — resuming")
        else:
            att = int(j.get("attempts") or 0) + 1
            j["attempts"] = att
            if kind == "transient" and att < int(j.get("max_attempts") or MAX_ATTEMPTS):
                wait = _backoff(att)
                j.update(state="queued", next_try=now + wait,
                         error=f"{reason or 'network problem'} — retry {att} in {wait} s (it resumes from the last byte YouTube has)")
            else:
                j.update(state="failed", finished=now, error=reason or f"the upload ended with code {code}")
    j = _update(run.id, fn)
    (queue_dir() / "cancel" / run.id).unlink(missing_ok=True)
    with open(log_path(run.id), "a", encoding="utf-8") as f:
        f.write(f"— {kind}: {(j or {}).get('state')} {('· ' + (j or {}).get('error', '')) if (j or {}).get('error') else ''}\n")


def run_worker(idle_exit: float = IDLE_EXIT, poll: float = 0.5, log: Callable[[str], None] = print) -> int:
    """The worker loop. Exits 0 at once when another worker holds the lock; otherwise runs queued jobs (up to
    ``settings()['limit']`` at once) until the queue has been idle for ``idle_exit`` seconds."""
    lock = FileLock(queue_dir() / "worker.lock")
    # a short wait: worker_info() of a Studio may hold the lock for a moment to see whether a worker runs
    if not lock.acquire(blocking=True, timeout=2.0):
        log("another upload worker is running — nothing to do")
        return 0
    me = {"pid": os.getpid(), "started": time.time(), "code_dir": str(PKG.parent), "python": sys.executable}
    _atomic_json(queue_dir() / "worker.json", me)
    log(f"upload worker {os.getpid()} started ({PKG.parent})")
    runs: Dict[str, _Run] = {}
    stopping = {"sig": False}

    def on_sig(*_a: Any) -> None:  # a logout / shutdown: stop the runs (they resume next time from their byte)
        stopping["sig"] = True
    for s in (getattr(signal, "SIGTERM", None), getattr(signal, "SIGHUP", None)):
        if s is not None:
            try:
                signal.signal(s, on_sig if s == getattr(signal, "SIGTERM", None) else signal.SIG_IGN)
            except (ValueError, OSError):
                pass
    idle_since = time.time()
    try:
        # a worker that died left "running" jobs behind: they resume now. Its publish run may still be alive (it has
        # its own process group): stopped first, so two runs never send the same upload — the resumed run asks
        # YouTube which bytes arrived and goes on from there
        for j in list_jobs():
            if j.get("state") == "running":
                if _alive(j.get("pid")):
                    _kill_orphan(int(j["pid"]))
                    log(f"{j['id']}: stopped the run the previous worker left behind (pid {j['pid']})")
                _update(j["id"], lambda x: x.update(state="queued", next_try=0, pid=None,
                                                    error="the previous upload worker stopped — resuming") and None)
                log(f"{j['id']}: resumed after the previous worker stopped")
        while True:
            now = time.time()
            for jid, r in list(runs.items()):
                if r.done():
                    _finish(r)
                    runs.pop(jid)
                    log(f"{jid}: run ended (code {r.code})")
                elif (queue_dir() / "cancel" / jid).exists() and not r.cancelled:
                    log(f"{jid}: cancel")
                    r.stop()
            if stopping["sig"]:
                for r in runs.values():
                    r.stop()
                    r.cancelled = False  # not the user's cancel: it resumes next time
                deadline = time.time() + 10
                while any(not r.done() for r in runs.values()) and time.time() < deadline:
                    time.sleep(0.1)
                for jid, r in runs.items():
                    _update(jid, lambda x: x.update(state="queued", next_try=0, pid=None,
                                                    error="the upload worker was stopped — it resumes when it starts again") and None)
                return 0
            jobs = list_jobs()
            for j in jobs:  # a cancel of a job that waits (backoff) or a queued one
                if j.get("state") == "queued" and (queue_dir() / "cancel" / j["id"]).exists() and j["id"] not in runs:
                    _update(j["id"], lambda x: x.update(state="cancelled", finished=time.time(), error="cancelled by you") and None)
            limit = settings()["limit"]
            ready = [j for j in jobs if j.get("state") == "queued" and j["id"] not in runs and float(j.get("next_try") or 0) <= now
                     and not (queue_dir() / "cancel" / j["id"]).exists()]
            for j in ready[:max(0, limit - len(runs))]:
                j = _update(j["id"], lambda x: x.update(state="running", started=x.get("started") or time.time(), worker=os.getpid()) and None)
                if not j or j.get("state") != "running":
                    continue
                r = _Run(j, log)
                runs[j["id"]] = r
                r.start()
                log(f"{j['id']}: started {' '.join(j['args'][:2])}")
            if runs or any(j.get("state") in ACTIVE for j in jobs):
                idle_since = now
            elif now - idle_since > idle_exit:
                log("queue idle — upload worker exits")
                return 0
            time.sleep(poll)
    finally:
        try:
            (queue_dir() / "worker.json").unlink(missing_ok=True)
        except OSError:
            pass
        lock.release()
        try:
            prune_snapshots()
        except Exception:  # noqa: BLE001
            pass


# ------------------------------------------------------------------ CLI: khordegir upload-worker …
def fmt_job(j: Dict[str, Any]) -> str:
    pr = j.get("progress") or {}
    pct = pr.get("pct") if pr.get("pct") is not None else pr.get("overall")
    bits = [j["id"], j.get("state", "?"), j.get("title", "")]
    if pct is not None and j.get("state") in ACTIVE:
        bits.append(f"{float(pct):.1f}%")
    if pr.get("note") and j.get("state") == "running":
        bits.append(str(pr["note"]))
    if j.get("error"):
        bits.append(j["error"])
    if (j.get("result") or {}).get("url"):
        bits.append(j["result"]["url"])
    return "  " + " · ".join(str(b) for b in bits if b)


def cli(args: Any) -> int:
    a = getattr(args, "action", "status") or "status"
    if a == "run":
        return run_worker(idle_exit=float(getattr(args, "idle", None) or IDLE_EXIT))
    if a == "ensure":
        w = ensure_worker(wait=5)
        print(f"upload worker: {'running (pid ' + str(w.get('pid')) + ')' if w.get('alive') else 'not running (nothing queued)'}")
        return 0
    jid = getattr(args, "id", None)
    if a in ("cancel", "retry", "dismiss"):
        if not jid:
            print(f"upload-worker {a} needs a job id (see: khordegir upload-worker status)")
            return 2
        if a == "cancel":
            ok = cancel(jid) is not None
        elif a == "retry":
            ok = retry(jid) is not None
            ensure_worker()
        else:
            ok = dismiss(jid)
        print(("✓ " if ok else "✗ not possible: ") + f"{a} {jid}")
        return 0 if ok else 1
    w = worker_info()
    js = list_jobs()
    if getattr(args, "json", False):
        print(json.dumps({"worker": w, "jobs": [public(j) for j in js]}, ensure_ascii=False, indent=1, default=str))
        return 0
    print(f"upload worker: {'running (pid ' + str(w.get('pid')) + ')' if w.get('alive') else 'not running'} · queue {queue_dir()}")
    for j in js:
        print(fmt_job(j))
    if not js:
        print("  (no uploads)")
    return 0
