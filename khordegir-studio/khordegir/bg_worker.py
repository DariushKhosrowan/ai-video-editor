"""Detached background workers with a persistent queue on disk — the engine of the background uploader
(``upload_worker.py``) and the background exporter (``export_worker.py``).

A :class:`BgQueue` is one queue folder in ``~/.khordegir/<name>/`` (``KHORDEGIR_CONFIG_DIR``) and one worker process
per user that runs its jobs. Each job is a normal ``python -m khordegir …`` command; the Studio only *hands it over*
(``enqueue``) and watches it, so closing / restarting / updating the Studio never ends it.

* **Queue on disk**: ``jobs/<id>.json`` (state queued / running / done / failed / cancelled, attempts, next retry,
  last progress, result, error; mode 0600), ``logs/<id>.log``, ``cancel/<id>`` flags, ``settings.json`` (how many at
  once, CPU priority), ``worker.json``, ``worker.log``. Every write is atomic (tmp + ``os.replace``) under
  ``queue.lock``.
* **One worker per queue and user**: ``worker.lock`` is an OS lock held for the worker's life (``flock`` /
  ``msvcrt.locking``) — it dies with its process, so a crash never leaves a stale lock.
* **Detached**: the worker runs in its own session (``setsid``; Windows ``DETACHED_PROCESS |
  CREATE_NEW_PROCESS_GROUP``), each job's command in its own process group.
* **Pinned code**: a job (and the worker) runs from a snapshot of the khordegir package taken when it was queued
  (``code/<content hash>/khordegir``), so a self-update that rewrites the checkout cannot hand a running job
  half-updated modules. Big read-only data folders are linked, not copied (see ``link_dirs``).
* **Crash / reboot**: a worker that died leaves ``running`` jobs behind; the next worker stops a run its predecessor
  left (so two runs never write the same thing) and re-queues them — the commands are resumable, so they continue.
* **Pause / Resume** (``pause/<id>`` flag): a queued job becomes ``paused`` at once; a running one is told through
  ``KHORDEGIR_PAUSE_FILE`` (pausectl.py) and stops at its next safe point (a step / beat / upload chunk), or is stopped
  after ``PAUSE_GRACE`` seconds (the step it was in is redone on Resume). A paused job is neither active nor ended: the
  worker exits when only paused jobs are left (CPU / GPU / network released), it survives a Studio close, an app
  restart, an update and a reboot, and :meth:`BgQueue.resume` queues it again to continue from its checkpoint.
* **Waiting for power** (Export when plugged in, ``plugged.py``): ``enqueue(wait_power=True)`` on battery puts the job
  in the state ``waiting_power`` — on disk like any job, so it survives a Studio close, an app restart and a reboot.
  It is neither active nor ended (it holds no shutdown / sleep inhibitor and no "when all jobs finish" batch); the
  worker stays alive while one waits, looks at the power source every ``plugged.poll_s()`` seconds and queues every
  waiting job once the charger is connected (:meth:`BgQueue.release_waiting`). :meth:`BgQueue.start_now` starts one
  at once (Start now anyway). A job that has started is never stopped when the charger is pulled out — its log notes it.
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
from typing import Any, Callable, Dict, Iterable, Iterator, List, Optional

PKG = Path(__file__).resolve().parent
ACTIVE = ("queued", "running")
ENDED = ("done", "failed", "cancelled")
PAUSED = "paused"  # neither active nor ended: kept on disk with its progress until Resume (any time later)
WAITING = "waiting_power"  # Export when plugged in, on battery: neither active nor ended; starts when the charger is in
PAUSE_GRACE = {"export": 90.0, "upload": 180.0}  # seconds a command gets to reach its next safe point
_POPENS: List[Any] = []  # workers this process started (reaped in a thread: no zombies)


# ------------------------------------------------------------------ helpers shared by every queue
def atomic_json(path: Path, data: Any) -> None:
    tmp = path.with_name(f".{path.name}.{os.getpid()}.{uuid.uuid4().hex[:6]}.tmp")
    fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)  # private: an upload's session URI is in it
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1, default=str)
        f.flush()
        try:
            os.fsync(f.fileno())
        except OSError:
            pass
    os.replace(tmp, path)


def read_json(path: Path) -> Optional[Dict[str, Any]]:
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


def alive(pid: Any) -> bool:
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


def kill_orphan(pid: int, wait: float = 10.0) -> None:
    """Stop a run whose worker died (only a ``khordegir`` process: a pid reused after a reboot is left alone)."""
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
    while alive(pid) and time.time() < end:
        time.sleep(0.1)
    if alive(pid) and os.name == "posix":
        try:
            os.killpg(pid, signal.SIGKILL)
        except OSError:
            pass


def renice_group(pid: int, nice: int) -> bool:
    if not hasattr(os, "setpriority"):
        return False
    try:
        os.setpriority(os.PRIO_PGRP, pid, nice)
        return True
    except (OSError, PermissionError):
        return False


def code_files(src: Path, skip: Iterable[str]) -> Iterator[Path]:
    skip = set(skip)
    for root, dirs, files in os.walk(src):
        dirs[:] = sorted(d for d in dirs if d not in skip and not d.startswith("."))
        for f in sorted(files):
            if f.endswith((".pyc", ".pyo")) or f.startswith("."):
                continue
            yield Path(root) / f


def code_hash(src: Path, skip: Iterable[str]) -> str:
    h = hashlib.sha1()
    for f in code_files(src, skip):
        rel = f.relative_to(src).as_posix()
        h.update(rel.encode() + b"\0")
        try:
            h.update(f.read_bytes())
        except OSError:
            pass
    return h.hexdigest()[:16]


def _tree_stamp(d: Path) -> str:
    """A cheap identity of a big data folder: every file's path, size and mtime (no content read)."""
    h = hashlib.sha1()
    for f in code_files(d, ()):
        try:
            st = f.stat()
        except OSError:
            continue
        h.update(f"{f.relative_to(d).as_posix()}\0{st.st_size}\0{int(st.st_mtime)}\n".encode())
    return h.hexdigest()[:16]


def _ephemeral(src: Path) -> bool:
    """The package lives somewhere that goes away when the app closes (an AppImage mount): copy, do not link."""
    s = str(src)
    return bool(os.environ.get("APPIMAGE")) or "/.mount_" in s or s.startswith("/tmp/.mount")


def _link_dir(target: Path, link: Path, store: Path) -> None:
    """``link`` → ``target`` (a big read-only data folder such as ``assets/``): a symlink, a Windows junction, or —
    when the source goes away with the app (AppImage) or no link can be made — a copy kept once per content stamp in
    ``store``."""
    if not target.is_dir():
        return
    if not _ephemeral(target):
        try:
            os.symlink(str(target), str(link), target_is_directory=True)
            return
        except OSError:
            if os.name == "nt":
                r = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True)
                if r.returncode == 0:
                    return
    keep = store / f"{target.name}-{_tree_stamp(target)}"
    if not keep.is_dir():
        tmp = keep.with_name(f".{keep.name}.{os.getpid()}")
        shutil.copytree(target, tmp, ignore=shutil.ignore_patterns("__pycache__"))
        try:
            os.replace(tmp, keep)
        except OSError:
            shutil.rmtree(tmp, ignore_errors=True)
    try:
        os.symlink(str(keep), str(link), target_is_directory=True)
    except OSError:
        shutil.copytree(keep, link)


def _default_classify(code: Optional[int], tail: str) -> str:
    if code == 0:
        return "done"
    if code is not None and code < 0:
        return "crash"
    return "fatal"


# ------------------------------------------------------------------ one queue
class BgQueue:
    """One persistent queue + its detached worker. ``name``: the folder (``upload-queue``); ``prefix``: job ids;
    ``command``: the CLI word the worker runs as (``python -m khordegir <command> run``)."""

    def __init__(self, name: str, prefix: str, command: str, noun: str, *,
                 classify: Callable[[Optional[int], str], str] = _default_classify,
                 max_attempts: int = 6, backoff: tuple = (30, 120, 300, 900, 1800), crash_delay: float = 3,
                 max_crashes: int = 0, idle_env: str = "", idle_default: float = 90,
                 snapshot_skip: Iterable[str] = ("__pycache__",), link_dirs: Iterable[str] = (),
                 reuse_acked_done: bool = True, limit_max: int = 4, default_nice: int = 0,
                 after_end: Optional[Callable[["BgQueue", Dict[str, Any]], None]] = None,
                 tune: Optional[Callable[[Dict[str, Any]], Dict[str, Any]]] = None,
                 power: Optional[Callable[[], bool]] = None) -> None:
        self.name, self.prefix, self.command, self.noun = name, prefix, command, noun
        self.classify = classify
        self.max_attempts, self.backoff_s, self.crash_delay, self.max_crashes = max_attempts, tuple(backoff), crash_delay, max_crashes
        self.idle_env, self.idle_default = idle_env, idle_default
        self.snapshot_skip = set(snapshot_skip) | set(link_dirs)
        self.link_dirs = tuple(link_dirs)
        self.reuse_acked_done = reuse_acked_done
        self.limit_max = limit_max
        self.default_nice = default_nice
        self.after_end = after_end
        # tune(settings) → settings: the worker's priority / parallelism adjusted each round (perf.tune_queue for
        # exports: never above the Performance decision's priority, fewer jobs at once when the computer is busy)
        self.tune = tune
        # power() → True while the computer runs on battery (plugged.on_battery): a job queued with wait_power waits
        # for the charger. None: this queue never waits (uploads).
        self.power = power

    # ---------------------------------------------------------- files
    def idle_exit(self) -> float:
        return float(os.environ.get(self.idle_env) or self.idle_default) if self.idle_env else self.idle_default

    def queue_dir(self) -> Path:
        from .prefs_store import config_dir
        d = config_dir() / self.name
        for sub in ("jobs", "logs", "cancel", "pause", "code"):
            (d / sub).mkdir(parents=True, exist_ok=True)
        return d

    def job_path(self, jid: str) -> Path:
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", jid or ""):
            raise ValueError(f"not a {self.noun} job id: {jid!r}")
        return self.queue_dir() / "jobs" / f"{jid}.json"

    def log_path(self, jid: str) -> Path:
        self.job_path(jid)
        return self.queue_dir() / "logs" / f"{jid}.log"

    def qlock(self) -> FileLock:
        return FileLock(self.queue_dir() / "queue.lock")

    def update(self, jid: str, fn: Callable[[Dict[str, Any]], Optional[Dict[str, Any]]]) -> Optional[Dict[str, Any]]:
        """Read-modify-write one job under the queue lock (the Studio and the worker both write)."""
        with self.qlock():
            p = self.job_path(jid)
            j = read_json(p)
            if j is None:
                return None
            out = fn(j)
            j = out if out is not None else j
            j["updated"] = time.time()
            atomic_json(p, j)
            return j

    # ---------------------------------------------------------- code snapshot
    def code_hash(self, src: Path = PKG) -> str:
        return code_hash(src, self.snapshot_skip)

    def snapshot_code(self, src: Path = PKG) -> Path:
        """A private copy of the khordegir package (by content): ``code/<hash>/`` holding ``khordegir/``. Returns the
        folder to run ``python -m khordegir`` in. Already there → reused; a half-made copy is never used (made in a
        tmp folder, renamed into place). Running from a snapshot already (a worker queueing the next step) → that
        one, when it is this queue's; another queue's snapshot is copied by content (same hash: the same code)."""
        src = Path(src).resolve()
        if (src / "bg_worker.py").is_file() and src.parent.parent == self.queue_dir() / "code":
            return src.parent
        origin = src
        if (src / "bg_worker.py").is_file() and src.parent.parent.name == "code":
            # another queue's snapshot: its linked data folders point at the real checkout — follow them back
            for d in self.link_dirs:
                if (src / d).is_symlink():
                    origin = Path(os.path.realpath(src / d)).parent
                    break
        dst = self.queue_dir() / "code" / self.code_hash(src)
        if (dst / "khordegir" / "__main__.py").is_file():
            try:
                os.utime(dst)
            except OSError:
                pass
            return dst
        tmp = dst.with_name(f".{dst.name}.{os.getpid()}.{uuid.uuid4().hex[:6]}")
        for f in code_files(src, self.snapshot_skip):
            t = tmp / "khordegir" / f.relative_to(src)
            t.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, t)
        for d in self.link_dirs:
            real = Path(os.path.realpath(src / d)) if (src / d).exists() else origin / d
            _link_dir(real, tmp / "khordegir" / d, self.queue_dir() / "data")
        try:
            os.replace(tmp, dst)
        except OSError:  # another process made the same snapshot meanwhile
            shutil.rmtree(tmp, ignore_errors=True)
        return dst

    def prune_snapshots(self, keep_days: float = 2) -> int:
        """Remove code snapshots no queued / running job (nor the running worker) needs, unused for ``keep_days``."""
        need = {str(Path(j.get("code_dir") or "").resolve()) for j in self.list_jobs() if j.get("state") in ACTIVE + (PAUSED, WAITING)}
        w = self.worker_info()
        if w.get("alive") and w.get("code_dir"):
            need.add(str(Path(w["code_dir"]).resolve()))
        n = 0
        for d in (self.queue_dir() / "code").iterdir():
            if str(d.resolve()) in need:
                continue
            try:
                if time.time() - d.stat().st_mtime > keep_days * 86400:
                    shutil.rmtree(d, ignore_errors=True)
                    n += 1
            except OSError:
                pass
        return n

    # ---------------------------------------------------------- the queue (Studio side)
    def job_id(self, key: str) -> str:
        return self.prefix + hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]

    def enqueue(self, key: str, args: List[str], *, title: str = "", meta: Optional[Dict[str, Any]] = None,
                env: Optional[Dict[str, str]] = None, python: Optional[str] = None, retry_ended: bool = True,
                fresh: bool = False, code_src: Path = PKG, wait_power: bool = False) -> Dict[str, Any]:
        """Hand a command (``khordegir …`` args) to the worker. Idempotent per ``key``: a queued / running job is
        returned as it is (re-attach); a failed or cancelled one is queued again when ``retry_ended``; a finished one
        is returned (its result) — unless a Studio already took that result (``acked``) and this queue reruns acked
        jobs (``reuse_acked_done=False``: exports, whose commands resume cheaply) — or started again with ``fresh``.
        ``wait_power`` (Export when plugged in): on battery a new job starts as ``waiting_power`` and the worker queues
        it once the charger is connected; on AC power it is queued at once, as normal.
        The worker is NOT started here: call :meth:`ensure_worker`."""
        jid = self.job_id(key)
        code_dir = self.snapshot_code(code_src)
        with self.qlock():
            p = self.job_path(jid)
            j = read_json(p)
            now = time.time()
            if j and j.get("state") in ACTIVE:
                return j
            if j and j.get("state") == PAUSED and not fresh:
                return j  # paused by the user: only Resume (or Start over) runs it again
            if j and j.get("state") == WAITING and not fresh:
                return j  # waits for the charger (or Start now anyway)
            if j and j.get("state") == "done" and not fresh and (self.reuse_acked_done or not j.get("acked")):
                return j
            if j and j.get("state") in ("failed", "cancelled") and not retry_ended and not fresh:
                return j
            new = {"id": jid, "key": key, "kind": self.noun, "title": title or (j or {}).get("title") or self.noun,
                   "args": list(args), "python": python or sys.executable, "code_dir": str(code_dir), "env": dict(env or {}),
                   "state": "queued", "attempts": 0, "max_attempts": self.max_attempts, "next_try": 0, "created": now,
                   "queued": now, "updated": now, "started": None, "finished": None, "error": "", "code": None,
                   "result": None, "progress": None, "snapshot": None, "session": (j or {}).get("session"),
                   "meta": dict(meta or {}), "acked": False, "runs": (j or {}).get("runs", 0), "pid": None,
                   "history": ((j or {}).get("history") or [])[-20:], "crashes": 0}
            if wait_power:
                new["when_plugged"] = True
                if self.on_battery():
                    new.update(state=WAITING, waiting_since=now)
            atomic_json(p, new)
            (self.queue_dir() / "cancel" / jid).unlink(missing_ok=True)
            self.pause_flag(jid).unlink(missing_ok=True)
        with open(self.log_path(jid), "a", encoding="utf-8") as f:
            f.write(f"\n— queued {time.strftime('%Y-%m-%d %H:%M:%S')} for the background {self.noun}er —\n")
            if new["state"] == WAITING:
                f.write("🔌 on battery — waiting for the charger: it starts by itself once the computer is plugged in "
                        "(Jobs window: Start now anyway)\n")
        return new

    def get(self, jid: str) -> Optional[Dict[str, Any]]:
        return read_json(self.job_path(jid))

    def find(self, key: str) -> Optional[Dict[str, Any]]:
        return self.get(self.job_id(key))

    def list_jobs(self) -> List[Dict[str, Any]]:
        out = []
        for f in sorted((self.queue_dir() / "jobs").glob("*.json")):
            j = read_json(f)
            if j:
                out.append(j)
        out.sort(key=lambda j: (j.get("queued") or 0))
        return out

    def position(self, jid: str) -> int:
        """1-based place among the jobs waiting to start (0: not waiting)."""
        wait = [j["id"] for j in self.list_jobs() if j.get("state") == "queued"]
        return wait.index(jid) + 1 if jid in wait else 0

    def public(self, j: Dict[str, Any]) -> Dict[str, Any]:
        """A job for the Studio page: the env, the interpreter and an upload's session URI (it lets anyone holding it
        upload to that video) are left out."""
        s = j.get("session") or {}
        out = {k: v for k, v in j.items() if k not in ("env", "session", "python")}
        out["session"] = {"offset": s.get("offset"), "size": s.get("size"), "has_uri": bool(s.get("uri"))} if s else None
        out["position"] = self.position(j["id"]) if j.get("state") == "queued" else 0
        return out

    # ---------------------------------------------------------- pause / resume
    def pause_flag(self, jid: str) -> Path:
        self.job_path(jid)
        return self.queue_dir() / "pause" / jid

    def pause_grace(self) -> float:
        try:
            return float(os.environ.get("KHORDEGIR_PAUSE_GRACE") or PAUSE_GRACE.get(self.noun, 90.0))
        except ValueError:
            return PAUSE_GRACE.get(self.noun, 90.0)

    def pause(self, jid: str) -> Optional[Dict[str, Any]]:
        """Pause: a queued job is ``paused`` now; a running one stops at its next safe point (the worker sees the flag
        and so does the command, through ``KHORDEGIR_PAUSE_FILE``). Its state, progress and checkpoints stay on disk."""
        j = self.get(jid)
        if not j or j.get("state") not in ACTIVE + (WAITING,):
            return j
        self.pause_flag(jid).write_text(str(time.time()))

        def fn(x: Dict[str, Any]) -> None:
            if x.get("state") in ("queued", WAITING):
                x.update(state=PAUSED, paused=time.time(), next_try=0, error="")
            elif x.get("state") == "running":
                x["pausing"] = time.time()
        return self.update(jid, fn)

    def resume(self, jid: str) -> Optional[Dict[str, Any]]:
        """Resume a paused job (or one still pausing): queued again, it continues from its checkpoint — the finished
        steps, the rendered beats, the bytes YouTube has. The worker must be running: :meth:`ensure_worker`."""
        self.pause_flag(jid).unlink(missing_ok=True)

        def fn(x: Dict[str, Any]) -> None:
            x.pop("pausing", None)
            if x.get("state") == PAUSED:
                x.update(state="queued", next_try=0, error="", queued=time.time(), acked=False, resumed=time.time())
        return self.update(jid, fn)

    def pause_all(self) -> List[str]:
        return [j["id"] for j in self.list_jobs() if j.get("state") in ACTIVE and self.pause(j["id"])]

    def resume_all(self) -> List[str]:
        out = [j["id"] for j in self.list_jobs() if j.get("state") == PAUSED and self.resume(j["id"])]
        if out:
            self.ensure_worker()
        return out

    # ---------------------------------------------------------- waiting for power (Export when plugged in)
    def on_battery(self) -> bool:
        if self.power is None:
            return False
        try:
            return bool(self.power())
        except Exception:  # noqa: BLE001 — a sensor that fails never holds an export back
            return False

    def waiting(self) -> List[Dict[str, Any]]:
        return [j for j in self.list_jobs() if j.get("state") == WAITING]

    def start_now(self, jid: str, why: str = "started now anyway (on battery)") -> Optional[Dict[str, Any]]:
        """A job waiting for power is queued now (Start now anyway; or the charger was connected). Others: unchanged.
        The worker must be running: :meth:`ensure_worker`."""
        def fn(x: Dict[str, Any]) -> None:
            if x.get("state") == WAITING:
                x.update(state="queued", next_try=0, error="", queued=time.time(), power_released=time.time(), power_why=why)
        j = self.update(jid, fn)
        if j and j.get("power_why") == why and j.get("state") == "queued":
            with open(self.log_path(jid), "a", encoding="utf-8") as f:
                f.write(f"🔌 {why} — {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        return j

    def release_waiting(self) -> List[str]:
        """The charger is connected: every job waiting for power is queued (in the order they were added)."""
        return [j["id"] for j in self.waiting()
                if (self.start_now(j["id"], why="plugged in — starting") or {}).get("state") == "queued"]

    def cancel(self, jid: str) -> Optional[Dict[str, Any]]:
        """Cancel: a queued job ends now; a running one is stopped by the worker (its process group gets SIGTERM). Its
        resumable state stays on disk, so a later Retry continues where it stopped."""
        (self.queue_dir() / "cancel" / jid).write_text(str(time.time()))

        self.pause_flag(jid).unlink(missing_ok=True)

        def fn(j: Dict[str, Any]) -> None:
            if j.get("state") in ("queued", PAUSED, WAITING):
                j.update(state="cancelled", finished=time.time(), error="cancelled by you")
        return self.update(jid, fn)

    def retry(self, jid: str) -> Optional[Dict[str, Any]]:
        """Queue a failed / cancelled job again (attempts start over). The worker must be running: :meth:`ensure_worker`."""
        (self.queue_dir() / "cancel" / jid).unlink(missing_ok=True)

        self.pause_flag(jid).unlink(missing_ok=True)

        def fn(j: Dict[str, Any]) -> None:
            if j.get("state") in ("failed", "cancelled", PAUSED):
                j.pop("pausing", None)
                j.update(state="queued", attempts=0, crashes=0, next_try=0, error="", queued=time.time(), acked=False)
        return self.update(jid, fn)

    def ack(self, jid: str) -> None:
        """A Studio has shown this job's end (its chain took the result)."""
        self.update(jid, lambda j: j.update(acked=True) and None)

    def dismiss(self, jid: str) -> bool:
        j = self.get(jid)
        if not j or j.get("state") in ACTIVE:
            return False
        with self.qlock():
            self.job_path(jid).unlink(missing_ok=True)
            self.log_path(jid).unlink(missing_ok=True)
            (self.queue_dir() / "cancel" / jid).unlink(missing_ok=True)
            self.pause_flag(jid).unlink(missing_ok=True)
        return True

    def read_log(self, jid: str, offset: int = 0) -> tuple:
        """(text after ``offset``, new offset) of a job's log."""
        try:
            with open(self.log_path(jid), "rb") as f:
                f.seek(offset)
                b = f.read()
            return b.decode("utf-8", "replace"), offset + len(b)
        except OSError:
            return "", offset

    def settings(self) -> Dict[str, Any]:
        s = read_json(self.queue_dir() / "settings.json") or {}
        return {"limit": max(1, min(self.limit_max, int(s.get("limit") or 1))), "nice": int(s.get("nice", self.default_nice) or 0)}

    def _set(self, **kw: Any) -> None:
        with self.qlock():
            s = read_json(self.queue_dir() / "settings.json") or {}
            s.update(kw)
            atomic_json(self.queue_dir() / "settings.json", s)

    def set_limit(self, limit: int) -> None:
        """How many jobs the worker runs at once (the Studio's "… simultaneously" / limit)."""
        self._set(limit=max(1, min(self.limit_max, int(limit or 1))))

    def set_nice(self, nice: int) -> None:
        """The CPU priority of the running commands (a take is recording: 10; else the default)."""
        self._set(nice=int(nice))

    # ---------------------------------------------------------- the worker process
    def worker_info(self) -> Dict[str, Any]:
        """The running worker (from ``worker.json`` + the lock): pid, since, code_dir, alive."""
        w = read_json(self.queue_dir() / "worker.json") or {}
        lk = FileLock(self.queue_dir() / "worker.lock")
        held = not lk.acquire(blocking=False)
        if not held:
            lk.release()
        w["alive"] = bool(held and alive(w.get("pid")))
        return w

    def ensure_worker(self, python: Optional[str] = None, code_src: Path = PKG, wait: float = 0.0) -> Dict[str, Any]:
        """Start the worker when jobs wait and none runs. It runs detached: its own session (POSIX ``setsid``) or a
        detached process group (Windows), stdin/out not tied to the Studio, so closing / restarting the Studio, the
        desktop app or the terminal does not end it. Returns :meth:`worker_info`."""
        w = self.worker_info()
        if w.get("alive"):
            return w
        if not any(j.get("state") in ACTIVE + (WAITING,) for j in self.list_jobs()):
            return w
        code_dir = self.snapshot_code(code_src)
        py = python or sys.executable
        env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8", KHORDEGIR_NO_VENV="1")
        env.pop("KHORDEGIR_PROGRESS", None)
        env["PYTHONPATH"] = str(code_dir)
        logf = open(self.queue_dir() / "worker.log", "a", encoding="utf-8")
        kw: Dict[str, Any] = dict(cwd=str(code_dir), env=env, stdin=subprocess.DEVNULL, stdout=logf, stderr=subprocess.STDOUT,
                                  close_fds=True)
        cmd = [py, "-m", "khordegir", self.command, "run"]
        if os.name == "nt":
            flags = 0x00000008 | 0x00000200 | 0x08000000  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW
            try:
                p = subprocess.Popen(cmd, creationflags=flags | 0x01000000, **kw)
            except OSError:  # the parent's job object forbids breakaway: detached anyway, minus CREATE_BREAKAWAY_FROM_JOB
                p = subprocess.Popen(cmd, creationflags=flags, **kw)
        else:
            p = subprocess.Popen(cmd, start_new_session=True, **kw)
        logf.close()
        _POPENS.append(p)
        threading.Thread(target=p.wait, name=f"khordegir-{self.command}-reap", daemon=True).start()
        end = time.time() + wait
        while time.time() < end:
            w = self.worker_info()
            if w.get("alive") or p.poll() is not None:
                break
            time.sleep(0.05)
        return self.worker_info() if wait else {"alive": None, "pid": p.pid, "starting": True}

    def backoff(self, attempt: int) -> int:
        b = self.backoff_s
        return b[min(max(attempt, 1), len(b)) - 1]

    def _finish(self, run: "_Run") -> Optional[Dict[str, Any]]:
        code, tail = run.code, run.tail
        now = time.time()
        from .pausectl import PAUSED_CODE
        paused = code != 0 and not run.cancelled and (getattr(run, "pausing", 0) or self.pause_flag(run.id).exists())
        kind = "cancelled" if run.cancelled else "paused" if paused else self.classify(code, tail)
        reason = next((x.strip() for x in reversed(tail.strip().splitlines()) if x.strip()), "") if code else ""
        reason = re.sub(r"^(publish|finish): ", "", reason)[:600]

        def fn(j: Dict[str, Any]) -> None:
            j.update(code=code, pid=None, runs=int(j.get("runs") or 0) + 1)
            hist = list(j.get("history") or [])
            hist.append({"run": j["runs"], "started": run.t0, "ended": now, "code": code, "outcome": kind, "reason": reason[:200]})
            j["history"] = hist[-20:]
            j.pop("pausing", None)
            if kind == "cancelled":
                j.update(state="cancelled", finished=now, error="cancelled by you")
            elif kind == "paused":
                # stopped at a safe point (code 75), or after the grace time: the progress stays for the Jobs window
                j.update(state=PAUSED, paused=now, error="", next_try=0,
                         progress=dict(j.get("progress") or {}, state="paused", note="paused") if j.get("progress") else None,
                         pause_point="safe point" if code == PAUSED_CODE else "stopped (the step it was in is redone)")
            elif kind == "done":
                j.update(state="done", finished=now, error="", result={"url": run.url} if run.url else {"url": ""})
            elif kind == "crash":
                crashes = int(j.get("crashes") or 0) + 1
                j["crashes"] = crashes
                if self.max_crashes and crashes > self.max_crashes:
                    j.update(state="failed", finished=now,
                             error=f"the process was killed {crashes}× (code {code}) — out of memory? Press Retry to continue")
                else:
                    j.update(state="queued", next_try=now + self.crash_delay, error=f"the process was killed (code {code}) — resuming")
            else:
                att = int(j.get("attempts") or 0) + 1
                j["attempts"] = att
                if kind == "transient" and att < int(j.get("max_attempts") or self.max_attempts):
                    wait = self.backoff(att)
                    j.update(state="queued", next_try=now + wait,
                             error=f"{reason or 'network problem'} — retry {att} in {wait} s (it resumes from the last byte YouTube has)")
                else:
                    j.update(state="failed", finished=now, error=reason or f"the {self.noun} ended with code {code}")
        j = self.update(run.id, fn)
        (self.queue_dir() / "cancel" / run.id).unlink(missing_ok=True)
        if j and j.get("state") != PAUSED:
            self.pause_flag(run.id).unlink(missing_ok=True)
        with open(self.log_path(run.id), "a", encoding="utf-8") as f:
            f.write(f"— {kind}: {(j or {}).get('state')} {('· ' + (j or {}).get('error', '')) if (j or {}).get('error') else ''}\n")
        if j and j.get("state") in ENDED and self.after_end:
            try:
                self.after_end(self, j)
            except Exception as e:  # noqa: BLE001 — the next step is a convenience; the Studio picks it up anyway
                with open(self.log_path(run.id), "a", encoding="utf-8") as f:
                    f.write(f"⚠ could not queue the next step: {e}\n")
        return j

    def run_worker(self, idle_exit: Optional[float] = None, poll: float = 0.5, log: Callable[[str], None] = print) -> int:
        """The worker loop. Exits 0 at once when another worker holds the lock; otherwise runs queued jobs (up to
        ``settings()['limit']`` at once) until the queue has been idle for ``idle_exit`` seconds."""
        idle_exit = self.idle_exit() if idle_exit is None else idle_exit
        lock = FileLock(self.queue_dir() / "worker.lock")
        # a short wait: worker_info() of a Studio may hold the lock for a moment to see whether a worker runs
        if not lock.acquire(blocking=True, timeout=2.0):
            log(f"another {self.noun} worker is running — nothing to do")
            return 0
        me = {"pid": os.getpid(), "started": time.time(), "code_dir": str(PKG.parent), "python": sys.executable}
        atomic_json(self.queue_dir() / "worker.json", me)
        log(f"{self.noun} worker {os.getpid()} started ({PKG.parent})")
        runs: Dict[str, _Run] = {}
        stopping = {"sig": False}
        nice_now = {"v": None}

        def on_sig(*_a: Any) -> None:  # a logout / shutdown: stop the runs (they resume next time)
            stopping["sig"] = True
        for s in (getattr(signal, "SIGTERM", None), getattr(signal, "SIGHUP", None)):
            if s is not None:
                try:
                    signal.signal(s, on_sig if s == getattr(signal, "SIGTERM", None) else signal.SIG_IGN)
                except (ValueError, OSError):
                    pass
        idle_since = time.time()
        pw = {"checked": 0.0, "battery": None}  # waiting for power: when the power source was read last, and what it said
        try:
            # a worker that died left "running" jobs behind: they resume now. Its run may still be alive (it has its
            # own process group): stopped first, so two runs never write the same thing
            for j in self.list_jobs():
                if j.get("state") == "running":
                    if alive(j.get("pid")):
                        kill_orphan(int(j["pid"]))
                        log(f"{j['id']}: stopped the run the previous worker left behind (pid {j['pid']})")
                    if self.pause_flag(j["id"]).exists():
                        self.update(j["id"], lambda x: x.update(state=PAUSED, paused=time.time(), pid=None, error="") and None)
                        log(f"{j['id']}: paused (its run stopped with the previous worker)")
                        continue
                    self.update(j["id"], lambda x: x.update(
                        state="queued", next_try=0, pid=None, runs=int(x.get("runs") or 0) + 1,
                        history=(list(x.get("history") or []) + [{"run": int(x.get("runs") or 0) + 1, "started": x.get("started"),
                                                                  "ended": time.time(), "code": None, "outcome": "worker-stopped",
                                                                  "reason": "the worker running it stopped"}])[-20:],
                        error=f"the previous {self.noun} worker stopped — resuming") and None)
                    log(f"{j['id']}: resumed after the previous worker stopped")
            while True:
                now = time.time()
                for jid, r in list(runs.items()):
                    if r.done():
                        self._finish(r)
                        runs.pop(jid)
                        log(f"{jid}: run ended (code {r.code})")
                    elif (self.queue_dir() / "cancel" / jid).exists() and not r.cancelled:
                        log(f"{jid}: cancel")
                        r.stop()
                    elif self.pause_flag(jid).exists():
                        if not r.pausing:
                            r.pausing = now
                            log(f"{jid}: pause — stops at its next safe point")
                        elif not r.pause_killed and now - r.pausing > self.pause_grace():
                            log(f"{jid}: pause — no safe point within {self.pause_grace():g} s: stopping it (that step is redone on Resume)")
                            r.pause_killed = True
                            r.stop(cancel=False)
                    elif r.pausing:  # Resume pressed before it reached the safe point: carry on
                        r.pausing = 0.0
                if stopping["sig"]:
                    for r in runs.values():
                        r.stop()
                        r.cancelled = False  # not the user's cancel: it resumes next time
                    deadline = time.time() + 10
                    while any(not r.done() for r in runs.values()) and time.time() < deadline:
                        time.sleep(0.1)
                    for jid, r in runs.items():
                        if self.pause_flag(jid).exists():  # it was pausing: it stays paused
                            self.update(jid, lambda x: x.update(state=PAUSED, paused=time.time(), next_try=0, pid=None, error="") and None)
                            continue
                        self.update(jid, lambda x: x.update(state="queued", next_try=0, pid=None,
                                                             error=f"the {self.noun} worker was stopped — it resumes when it starts again") and None)
                    return 0
                jobs = self.list_jobs()
                for j in jobs:  # a cancel of a job that waits (backoff) or a queued one
                    if j.get("state") == "queued" and (self.queue_dir() / "cancel" / j["id"]).exists() and j["id"] not in runs:
                        self.update(j["id"], lambda x: x.update(state="cancelled", finished=time.time(), error="cancelled by you") and None)
                    elif j.get("state") == "queued" and self.pause_flag(j["id"]).exists() and j["id"] not in runs:
                        self.update(j["id"], lambda x: x.update(state=PAUSED, paused=time.time(), error="") and None)
                st = self.settings()
                if self.tune is not None:
                    try:
                        st = self.tune(st)
                    except Exception:  # noqa: BLE001 — tuning must never stop the queue
                        pass
                if st["nice"] != nice_now["v"]:  # a take started / stopped recording in the Studio
                    nice_now["v"] = st["nice"]
                    for r in runs.values():
                        r.renice(st["nice"])
                plugged_runs = [jid for jid, r in runs.items() if r.job.get("when_plugged")]
                if self.power is not None and (any(j.get("state") == WAITING for j in jobs) or plugged_runs):
                    from .plugged import poll_s
                    if now - pw["checked"] >= poll_s():
                        pw["checked"] = now
                        bat = self.on_battery()
                        if not bat and any(j.get("state") == WAITING for j in jobs):
                            ids = self.release_waiting()
                            if ids:
                                log(f"plugged in — starting {', '.join(ids)}")
                                jobs = self.list_jobs()
                        if bat and pw["battery"] is False:  # unplugged mid-export: it keeps going (no work thrown away)
                            for jid in plugged_runs:
                                with open(self.log_path(jid), "a", encoding="utf-8") as f:
                                    f.write("🔋 on battery now — the export keeps going (it was started on AC power)\n")
                        pw["battery"] = bat
                ready = [j for j in jobs if j.get("state") == "queued" and j["id"] not in runs and float(j.get("next_try") or 0) <= now
                         and not (self.queue_dir() / "cancel" / j["id"]).exists() and not self.pause_flag(j["id"]).exists()]
                for j in ready[:max(0, st["limit"] - len(runs))]:
                    j = self.update(j["id"], lambda x: x.update(state="running", started=x.get("started") or time.time(),
                                                                 worker=os.getpid()) and None)
                    if not j or j.get("state") != "running":
                        continue
                    r = _Run(self, j, log, nice=st["nice"], ionice=st.get("ionice"))
                    runs[j["id"]] = r
                    r.start()
                    log(f"{j['id']}: started {' '.join(j['args'][:2])}")
                if runs or any(j.get("state") in ACTIVE + (WAITING,) for j in self.list_jobs()):
                    idle_since = now  # (a job waiting for power keeps the worker: it starts it when the charger is in)
                elif now - idle_since > idle_exit:
                    log(f"queue idle — {self.noun} worker exits")
                    return 0
                time.sleep(poll)
        finally:
            try:
                (self.queue_dir() / "worker.json").unlink(missing_ok=True)
            except OSError:
                pass
            lock.release()
            try:
                self.prune_snapshots()
            except Exception:  # noqa: BLE001
                pass

    # ---------------------------------------------------------- CLI: khordegir <command> …
    def fmt_job(self, j: Dict[str, Any]) -> str:
        pr = j.get("progress") or {}
        pct = pr.get("pct") if pr.get("pct") is not None else pr.get("overall")
        bits = [j["id"], j.get("state", "?"), j.get("title", "")]
        if j.get("state") == WAITING:
            bits.append("waiting for the charger")
        if pct is not None and j.get("state") in ACTIVE + (PAUSED,):
            bits.append(f"{float(pct):.1f}%")
        if pr.get("note") and j.get("state") == "running":
            bits.append(str(pr["note"]))
        if j.get("error"):
            bits.append(j["error"])
        if (j.get("result") or {}).get("url"):
            bits.append(j["result"]["url"])
        return "  " + " · ".join(str(b) for b in bits if b)

    def cli(self, args: Any) -> int:
        a = getattr(args, "action", "status") or "status"
        if a == "run":
            return self.run_worker(idle_exit=float(getattr(args, "idle", None) or self.idle_exit()))
        if a == "ensure":
            w = self.ensure_worker(wait=5)
            print(f"{self.noun} worker: {'running (pid ' + str(w.get('pid')) + ')' if w.get('alive') else 'not running (nothing queued)'}")
            return 0
        jid = getattr(args, "id", None)
        if a in ("pause-all", "resume-all"):
            ids = self.pause_all() if a == "pause-all" else self.resume_all()
            print(f"✓ {a}: {len(ids)} job(s)" + (f" ({', '.join(ids)})" if ids else ""))
            return 0
        if a in ("cancel", "retry", "dismiss", "pause", "resume", "start-now"):
            if not jid:
                print(f"{self.command} {a} needs a job id (see: khordegir {self.command} status)")
                return 2
            if a == "cancel":
                ok = self.cancel(jid) is not None
            elif a == "retry":
                ok = self.retry(jid) is not None
                self.ensure_worker()
            elif a == "pause":
                ok = (self.pause(jid) or {}).get("state") in (PAUSED, "running")
            elif a == "resume":
                ok = (self.resume(jid) or {}).get("state") in ACTIVE
                self.ensure_worker()
            elif a == "start-now":
                ok = (self.start_now(jid) or {}).get("state") in ACTIVE
                self.ensure_worker()
            else:
                ok = self.dismiss(jid)
            print(("✓ " if ok else "✗ not possible: ") + f"{a} {jid}")
            return 0 if ok else 1
        w = self.worker_info()
        js = self.list_jobs()
        if getattr(args, "json", False):
            print(json.dumps({"worker": w, "jobs": [self.public(j) for j in js]}, ensure_ascii=False, indent=1, default=str))
            return 0
        print(f"{self.noun} worker: {'running (pid ' + str(w.get('pid')) + ')' if w.get('alive') else 'not running'} · queue {self.queue_dir()}")
        for j in js:
            print(self.fmt_job(j))
        if not js:
            print(f"  (no {self.noun}s)")
        return 0


class _Run:
    """One job's command inside the worker: its own process group, output → the job's log, ``@@kh`` progress → the
    job file (at most every 0.5 s)."""

    def __init__(self, q: BgQueue, job: Dict[str, Any], log: Callable[[str], None], nice: int = 0,
                 ionice: Optional[int] = None) -> None:
        self.q, self.job, self.wlog = q, job, log
        self.id = job["id"]
        self.proc: Any = None
        self.cancelled = False
        self.pausing = 0.0       # when the worker saw this job's pause flag (0: not pausing)
        self.pause_killed = False
        self.tail = ""
        self.url = ""
        self.nice = nice
        self.ionice = ionice
        self.t0 = time.time()
        self.pending: Dict[str, Any] = {}
        self._last_write = 0.0
        self.thread = threading.Thread(target=self._run, name=f"{q.noun}-{self.id}", daemon=True)
        self.code: Optional[int] = None

    def start(self) -> None:
        self.thread.start()

    def renice(self, nice: int) -> None:
        self.nice = nice
        p = self.proc
        if p is not None and p.poll() is None and os.name == "posix":
            renice_group(p.pid, nice)

    def _flush(self, force: bool = False) -> None:
        if not self.pending or (not force and time.time() - self._last_write < 0.5):
            return
        upd, self.pending = self.pending, {}
        self._last_write = time.time()
        self.q.update(self.id, lambda j: j.update(upd) and None)

    def _run(self) -> None:
        j = self.job
        env = dict(os.environ, KHORDEGIR_PROGRESS="1", PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8", KHORDEGIR_NO_VENV="1",
                   PYTHONPATH=j.get("code_dir") or "", **(j.get("env") or {}))
        env[f"KHORDEGIR_{self.q.noun.upper()}_JOB"] = self.id
        env["KHORDEGIR_PAUSE_FILE"] = str(self.q.pause_flag(self.id))  # pausectl.py: the command's safe points look at it
        cmd = [j.get("python") or sys.executable, "-u", "-m", "khordegir", *j["args"]]
        try:  # started below the app's priority (CPU and, on Linux, disk): the window stays smooth during an export
            from .perf import priority_prefix, popen_priority_kwargs, runnable_prefix
            prefix = runnable_prefix(priority_prefix(self.nice, self.ionice)) if os.name == "posix" else []
            prio_kw = popen_priority_kwargs(self.nice) if os.name != "posix" else {}
        except Exception:  # noqa: BLE001
            prefix, prio_kw = [], {}
        cmd = prefix + cmd
        with open(self.q.log_path(self.id), "a", encoding="utf-8") as logf:
            logf.write(f"— run {j.get('runs', 0) + 1} · attempt {j.get('attempts', 0) + 1} · {time.strftime('%Y-%m-%d %H:%M:%S')} · "
                       f"worker {os.getpid()} —\n")
            logf.flush()
            try:
                kw: Dict[str, Any] = {"start_new_session": True} if os.name == "posix" else {
                    "creationflags": 0x00000200 | int(prio_kw.get("creationflags") or 0)}
                self.proc = subprocess.Popen(cmd, cwd=j.get("code_dir") or None, env=env, stdin=subprocess.DEVNULL,
                                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                             errors="replace", **kw)
            except OSError as e:
                logf.write(f"✗ could not start the {self.q.noun}: {e}\n")
                self.tail = str(e)
                self.code = 127
                return
            if self.nice and os.name == "posix" and not prefix:  # with the `nice` prefix it starts low already
                renice_group(self.proc.pid, self.nice)
            self.q.update(self.id, lambda x: x.update(pid=self.proc.pid) and None)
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
        elif ev.get("ev") == "step" and ev.get("status") in ("done", "failed"):
            self.pending["progress"] = None
        self._flush()

    def stop(self, cancel: bool = True) -> None:
        if cancel:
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
