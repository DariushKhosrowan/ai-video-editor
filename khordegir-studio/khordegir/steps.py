"""Resumable jobs: one small step/checkpoint engine for every multi-step job in Khordegir Studio.

PRINCIPLE: every multi-step job is resumable; never redo finished work. (docs/resumable-jobs.md)

A job is a DAG of steps. Each job keeps a manifest ``<root>/.khordegir-jobs/<job-id>.json`` (written atomically: tmp +
fsync + os.replace) with, per step: status (pending/running/done/failed/blocked), the step ``version``, an input
fingerprint, the outputs it wrote (size + quick content hash), its result, timings and the error (one-line reason, fix
hint, full traceback). A registry entry under ``~/.khordegir/jobs/`` lets ``khordegir jobs`` / the Studio list the job
after a restart and resume it.

A finished step is skipped on resume only when ALL hold:
  * it is ``done`` and was written by the same step ``version`` (bump ``Step.version`` only when its output format changes —
    ordinary code changes / git pull never invalidate finished work),
  * its fingerprint still matches: the step's own options, its input files (size + quick content hash) and the output
    signatures of the steps it depends on,
  * its *final* outputs exist and are valid (non-empty, same size/hash as recorded, ffprobe-readable for media).
Otherwise it reruns, and so does everything downstream of it (and only that: independent branches are kept).
Intermediate outputs (``final=False``) may be cleaned up; a missing intermediate is only rebuilt when a step that needs
it has to run again.

Every declared output is written to a temp name next to it (``ctx.out(role)``) and moved into place with os.replace once
the step returns and the file validates, so a killed process never leaves a half-written file that looks done.

Extras: content-addressed cache of step outputs (``cache=True``: key = step + version + options + input content), retries
with exponential backoff for transient errors only (network, timeouts, busy files) while deterministic errors fail fast,
parallel execution of independent steps, a progress ETA from past timings, a job lock against two runs of the same job,
and cleanup of stale temp files and old job folders.

Progress for the Studio: ``progress=`` callback, or ``emit_lines()`` which prints ``@@kh {json}`` lines on stdout.
"""
from __future__ import annotations

import errno
import hashlib
import json
import os
import shutil
import socket
import subprocess
import threading
import time
import traceback
import uuid
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional

SCHEMA = 1
JOBS_DIR = ".khordegir-jobs"
PROGRESS_PREFIX = "@@kh "
MEDIA_EXT = {".mp4", ".mov", ".mkv", ".webm", ".m4a", ".wav", ".mp3", ".flac", ".ogg", ".opus", ".aac"}

Log = Callable[[str], None]


# ------------------------------------------------------------------ small helpers
def config_dir() -> Path:
    d = os.environ.get("KHORDEGIR_CONFIG_DIR")
    return Path(d).expanduser() if d else Path.home() / ".khordegir"


def registry_dir() -> Path:
    return config_dir() / "jobs"


def cache_root() -> Path:
    d = os.environ.get("KHORDEGIR_STEP_CACHE")
    return Path(d).expanduser() if d else config_dir() / "cache" / "steps"


def _fsync_dir(d: Path) -> None:
    try:
        fd = os.open(str(d), os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


def atomic_write_text(path: Path, text: str) -> None:
    """Crash-safe write: a reader sees the old file or the new one, never half of it."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp-{os.getpid()}-{threading.get_ident()}")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)
    _fsync_dir(path.parent)


def atomic_write_json(path: Path, data: Any) -> None:
    atomic_write_text(path, json.dumps(data, ensure_ascii=False, indent=1, default=str))


def part_path(final: Path) -> Path:
    """The temp name an output is written under (same folder, same extension so ffmpeg picks the right muxer)."""
    final = Path(final)
    return final.with_name(f".part-{os.getpid()}-{uuid.uuid4().hex[:6]}-{final.name}")


def move_into_place(src: Path, dst: Path) -> None:
    """os.replace, also across filesystems (copy next to ``dst`` first, then replace)."""
    src, dst = Path(src), Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.replace(src, dst)
    except OSError as e:
        if e.errno != errno.EXDEV:
            raise
        part = dst.with_name(".moving-" + dst.name)
        shutil.copy2(src, part)
        os.replace(part, dst)
        src.unlink(missing_ok=True)
    _fsync_dir(dst.parent)


def link_or_copy(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = part_path(dst)
    try:
        os.link(src, tmp)
    except OSError:
        shutil.copy2(src, tmp)
    os.replace(tmp, dst)


def quick_hash(path: Path, chunk: int = 4 << 20) -> str:
    """Content hash that stays fast on multi-GB videos: size + first/middle/last 4 MB (whole file when small).
    No path and no mtime in it, so a moved/touched file keeps its hash and identical work is found across jobs."""
    p = Path(path)
    size = p.stat().st_size
    h = hashlib.sha1(str(size).encode())
    with open(p, "rb") as f:
        if size <= 3 * chunk:
            for b in iter(lambda: f.read(1 << 20), b""):
                h.update(b)
        else:
            for off in (0, size // 2, size - chunk):
                f.seek(off)
                h.update(f.read(chunk))
    return h.hexdigest()[:20]


_HASH_MEMO: Dict[tuple, str] = {}


def file_sig(path: Path) -> Dict[str, Any]:
    p = Path(path)
    st = p.stat()
    key = (str(p.resolve()), st.st_size, st.st_mtime_ns)
    if key not in _HASH_MEMO:
        _HASH_MEMO[key] = quick_hash(p)
    return {"size": st.st_size, "hash": _HASH_MEMO[key]}


def stable_hash(obj: Any) -> str:
    return hashlib.sha1(json.dumps(obj, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()[:20]


def media_ok(path: Path) -> bool:
    """A media file is valid when ffprobe reads a positive duration (or ffprobe is missing)."""
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return True
    try:
        r = subprocess.run([ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
                           capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return False
    try:
        return r.returncode == 0 and float((r.stdout.strip().splitlines() or ["0"])[0].strip(" ,")) > 0
    except ValueError:
        return False


def output_ok(path: Path, recorded: Optional[Dict[str, Any]] = None) -> bool:
    p = Path(path)
    if not p.is_file() or p.stat().st_size <= 0:
        return False
    if recorded:
        if recorded.get("size") is not None and p.stat().st_size != recorded["size"]:
            return False
        if recorded.get("hash") and file_sig(p)["hash"] != recorded["hash"]:
            return False
    if p.suffix.lower() in MEDIA_EXT and not media_ok(p):
        return False
    return True


# ------------------------------------------------------------------ errors
TRANSIENT_WORDS = ("timed out", "timeout", "temporarily unavailable", "connection reset", "connection refused",
                   "connection aborted", "network is unreachable", "name resolution", "remote end closed",
                   "http error 429", "http error 500", "http error 502", "http error 503", "http error 504",
                   "too many requests", "service unavailable", "bad gateway", "resource busy", "try again",
                   "target closed", "browser has been closed", "econnreset")


class TransientError(RuntimeError):
    """Raise for a failure that may well succeed if simply tried again (the engine retries it with backoff)."""


class StepFailed(RuntimeError):
    def __init__(self, step: str, reason: str, hint: str = "") -> None:
        super().__init__(f"step {step!r} failed: {reason}" + (f" — {hint}" if hint else ""))
        self.step, self.reason, self.hint = step, reason, hint


def is_transient(e: BaseException) -> bool:
    if isinstance(e, TransientError):
        return True
    if isinstance(e, (TimeoutError, ConnectionError, subprocess.TimeoutExpired)):
        return True
    if isinstance(e, OSError) and e.errno in (errno.EAGAIN, errno.EBUSY, errno.ETIMEDOUT, errno.ECONNRESET,
                                               errno.ECONNREFUSED, errno.ENETUNREACH, errno.EHOSTUNREACH):
        return True
    try:
        import urllib.error
        if isinstance(e, urllib.error.HTTPError):
            return e.code in (408, 425, 429, 500, 502, 503, 504)
        if isinstance(e, urllib.error.URLError):
            return True
    except Exception:  # pragma: no cover
        pass
    msg = str(e).lower()
    if isinstance(e, (ValueError, KeyError, TypeError, FileNotFoundError, PermissionError, AssertionError)):
        return False
    return any(w in msg for w in TRANSIENT_WORDS)


def explain(e: BaseException) -> Dict[str, str]:
    """A clear one-line reason + a fix hint for the log and the Studio (the full traceback is kept as well)."""
    msg = str(e).strip().splitlines()[0] if str(e).strip() else type(e).__name__
    reason = f"{type(e).__name__}: {msg}"[:300]
    low = str(e).lower()
    hint = getattr(e, "hint", "") or ""
    if not hint:
        if isinstance(e, FileNotFoundError) or "not found" in low or "no such file" in low:
            hint = "a file this step needs is missing — check the path (was it moved or deleted?) then press Resume"
        elif "ffmpeg" in low or "ffprobe" in low or isinstance(e, subprocess.CalledProcessError):
            hint = "ffmpeg failed — see the ffmpeg lines in the log above; after a fix (git pull), restart Studio and press Resume"
        elif isinstance(e, PermissionError):
            hint = "no permission to write there — close the file in other apps or choose another folder"
        elif isinstance(e, OSError) and e.errno == errno.ENOSPC:
            hint = "the disk is full — free some space, then press Resume (finished steps are kept)"
        elif is_transient(e):
            hint = "a network/busy error — check the connection and press Resume"
        elif isinstance(e, MemoryError):
            hint = "out of memory — close other apps and press Resume"
        else:
            hint = "fix the cause (or git pull the fix and restart Studio), then press Resume — finished steps are kept"
    return {"reason": reason, "hint": hint}


# ------------------------------------------------------------------ steps
@dataclass
class Step:
    name: str
    fn: Callable[["Ctx"], Any]
    label: str = ""
    deps: List[str] = field(default_factory=list)
    outputs: Dict[str, Any] = field(default_factory=dict)   # role -> path (or callable(job) -> path)
    final: Iterable[str] = ()                               # roles that are user-facing (always validated)
    inputs: List[Any] = field(default_factory=list)          # files whose content invalidates the step
    options: Any = None                                      # anything JSON-able the step's output depends on
    version: int = 1                                         # bump ONLY when this step's output format changes
    cache: bool = False                                      # content-addressed reuse across jobs
    retries: int = 2                                         # transient errors only
    required: bool = True                                    # False: a failure does not block the steps after it
    weight: float = 1.0                                      # default share of the job's time (before history exists)

    def __post_init__(self) -> None:
        self.label = self.label or self.name
        self.final = tuple(self.final)


class Ctx:
    """What a step function gets: its temp output paths, its deps' results, a log and a progress reporter."""

    def __init__(self, job: "Job", step: Step, outs: Dict[str, Path]) -> None:
        self.job, self.step, self._outs = job, step, outs
        self.work = job.work
        self.log: Log = job.log
        self.meta: Dict[str, Any] = {}

    def out(self, role: str) -> Path:
        return self._outs[role]

    def final_path(self, role: str) -> Path:
        return self.job.output_path(self.step, role)

    def result(self, step: str) -> Any:
        return (self.job.manifest["steps"].get(step) or {}).get("result")

    def output(self, step: str, role: str) -> Path:
        st = self.job.steps[step]
        return self.job.output_path(st, role)

    def progress(self, done: float, total: Optional[float] = None, unit: str = "", rate: Optional[float] = None,
                 rate_unit: str = "", note: str = "") -> None:
        self.job.step_progress(self.step.name, done, total, unit, rate, rate_unit, note)

    def checkpoint_dir(self, name: str = "") -> Path:
        """A folder that survives a crash, for steps that checkpoint inside themselves (per beat / per chunk)."""
        d = self.work / "ckpt" / (name or self.step.name)
        d.mkdir(parents=True, exist_ok=True)
        return d


class JobLocked(RuntimeError):
    pass


class Job:
    def __init__(self, job_id: str, root: Path, *, kind: str = "job", title: str = "", log: Optional[Log] = None,
                 progress: Optional[Callable[[Dict[str, Any]], None]] = None, argv: Optional[List[str]] = None,
                 parallel: int = 2, backoff: float = 1.0, meta: Optional[Dict[str, Any]] = None) -> None:
        self.id = job_id
        self.root = Path(root)
        self.dir = self.root / JOBS_DIR
        self.path = self.dir / f"{job_id}.json"
        self.work = self.dir / job_id
        self.kind, self.title = kind, title or job_id
        self.log: Log = log or (lambda m: None)
        self.on_progress = progress
        self.argv = argv
        self.parallel = max(1, int(parallel))
        self.backoff = backoff
        self.steps: Dict[str, Step] = {}
        self._must: set = set()
        self._mlock = threading.RLock()
        self._last_emit = 0.0
        self._prog: Dict[str, Dict[str, Any]] = {}
        self.started = time.time()
        self.manifest: Dict[str, Any] = self._load()
        self.manifest.update({"id": job_id, "kind": kind, "title": self.title})
        if argv is not None:
            self.manifest["argv"] = argv
        if meta:
            self.manifest.setdefault("meta", {}).update(meta)

    # ---- manifest
    def _load(self) -> Dict[str, Any]:
        if self.path.is_file():
            try:
                m = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(m, dict) and m.get("schema") == SCHEMA:
                    m.setdefault("steps", {})
                    return m
            except (OSError, ValueError):
                pass  # a manifest we cannot read is treated as absent (everything is re-validated)
        return {"schema": SCHEMA, "steps": {}, "created": time.time(), "status": "new"}

    def save(self) -> None:
        with self._mlock:
            self.manifest["updated"] = time.time()
            self.manifest["order"] = list(self.steps)
            self.manifest["labels"] = {n: s.label for n, s in self.steps.items()}
            atomic_write_json(self.path, self.manifest)
            self._register()

    def _register(self) -> None:
        try:
            ent = {"id": self.id, "kind": self.kind, "title": self.title, "manifest": str(self.path.resolve()),
                   "status": self.manifest.get("status"), "updated": self.manifest.get("updated"),
                   "argv": self.manifest.get("argv"), "summary": self.summary_line()}
            atomic_write_json(registry_dir() / f"{self.id}.json", ent)
        except OSError:
            pass

    def exists(self) -> bool:
        return self.path.is_file()

    def reset(self) -> None:
        """Start over: forget every step and remove the job's work folder."""
        with self._mlock:
            shutil.rmtree(self.work, ignore_errors=True)
            self.manifest = {"schema": SCHEMA, "steps": {}, "created": time.time(), "status": "new",
                             "id": self.id, "kind": self.kind, "title": self.title}
            if self.argv is not None:
                self.manifest["argv"] = self.argv

    # ---- graph
    def add(self, step: Step) -> Step:
        for d in step.deps:
            if d not in self.steps:
                raise ValueError(f"step {step.name!r} depends on unknown step {d!r}")
        self.steps[step.name] = step
        return step

    def output_path(self, step: Step, role: str) -> Path:
        v = step.outputs[role]
        p = v(self) if callable(v) else v
        p = Path(p)
        return p if p.is_absolute() else self.work / p

    def descendants(self, names: Iterable[str]) -> set:
        out = set(names)
        changed = True
        while changed:
            changed = False
            for s in self.steps.values():
                if s.name not in out and any(d in out for d in s.deps):
                    out.add(s.name)
                    changed = True
        return out

    def fingerprint(self, step: Step) -> str:
        ins = []
        for p in step.inputs:
            p = Path(p)
            ins.append(file_sig(p) if p.is_file() else {"missing": p.name})
        deps = {}
        for d in step.deps:
            rec = self.manifest["steps"].get(d) or {}
            deps[d] = rec.get("sig") or rec.get("fingerprint")
        return stable_hash({"v": step.version, "o": step.options, "in": ins, "deps": deps})

    def _rec(self, name: str) -> Dict[str, Any]:
        return self.manifest["steps"].setdefault(name, {"status": "pending"})

    def _outputs_valid(self, step: Step, roles: Optional[Iterable[str]] = None) -> bool:
        rec = self.manifest["steps"].get(step.name) or {}
        recorded = rec.get("outputs") or {}
        for role in (step.outputs if roles is None else roles):
            if role not in step.outputs:
                continue
            if not output_ok(self.output_path(step, role), recorded.get(role)):
                return False
        return True

    def why_stale(self, step: Step) -> str:
        """'' when the finished step can be kept, else why it must run."""
        rec = self.manifest["steps"].get(step.name) or {}
        if rec.get("status") != "done":
            return rec.get("status") or "pending"
        if rec.get("version") != step.version:
            return f"step version {rec.get('version')} → {step.version}"
        if rec.get("fingerprint") != self.fingerprint(step):
            return "its inputs or options changed"
        if not self._outputs_valid(step, step.final):
            return "its output is missing or damaged"
        return ""

    def plan(self, only: Optional[str] = None, force: Iterable[str] = ()) -> List[str]:
        """Which steps will run, in order."""
        order = self._topo()
        if only:
            self._must = {only}
            return [only]
        stale = {n for n in order if n in set(force) or self.why_stale(self.steps[n])}
        must = set(stale)
        run = self.descendants(stale)
        changed = True
        while changed:  # a step that runs needs its deps' outputs: rebuild deps whose (intermediate) outputs are gone
            changed = False
            for n in list(run):
                for d in self.steps[n].deps:
                    if d not in run and not self._outputs_valid(self.steps[d]):
                        must.add(d)
                        run |= self.descendants([d])
                        changed = True
        self._must = must
        return [n for n in order if n in run]

    def _topo(self) -> List[str]:
        seen, out = set(), []

        def visit(n: str) -> None:
            if n in seen:
                return
            seen.add(n)
            for d in self.steps[n].deps:
                visit(d)
            out.append(n)
        for n in self.steps:
            visit(n)
        return out

    # ---- lock
    def _lock_path(self) -> Path:
        return self.dir / f"{self.id}.lock"

    def acquire(self) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        lp = self._lock_path()
        me = {"pid": os.getpid(), "host": socket.gethostname(), "since": time.time()}
        for _ in range(2):
            try:
                fd = os.open(str(lp), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                with os.fdopen(fd, "w") as f:
                    json.dump(me, f)
                return
            except FileExistsError:
                try:
                    other = json.loads(lp.read_text() or "{}")
                except (OSError, ValueError):
                    other = {}
                if other.get("host") == me["host"] and other.get("pid") and _alive(int(other["pid"])) and other["pid"] != me["pid"]:
                    raise JobLocked(f"this job is already running (pid {other['pid']}) — wait for it or stop it first")
                lp.unlink(missing_ok=True)  # stale lock from a crashed run
        raise JobLocked("could not take the job lock")

    def release(self) -> None:
        try:
            other = json.loads(self._lock_path().read_text() or "{}")
            if other.get("pid") == os.getpid():
                self._lock_path().unlink(missing_ok=True)
        except (OSError, ValueError):
            pass

    # ---- progress
    def _emit(self, ev: Dict[str, Any], force: bool = True) -> None:
        if not self.on_progress:
            return
        now = time.time()
        if not force and now - self._last_emit < 0.25:
            return
        self._last_emit = now
        ev = dict(ev, job=self.id, t=round(now, 3))
        try:
            self.on_progress(ev)
        except Exception:  # never let a progress consumer break the job
            pass

    def snapshot(self) -> Dict[str, Any]:
        steps = []
        for n in self._topo():
            rec = self.manifest["steps"].get(n) or {}
            p = self._prog.get(n) or {}
            steps.append({"name": n, "label": self.steps[n].label, "status": rec.get("status", "pending"),
                          "seconds": rec.get("seconds"), "error": rec.get("error"), "hint": rec.get("hint"),
                          "skipped": rec.get("skipped", False), "pct": p.get("pct"), "note": p.get("note", "")})
        return {"id": self.id, "title": self.title, "kind": self.kind, "status": self.manifest.get("status"),
                "steps": steps, "elapsed": round(time.time() - self.started, 1), "eta": self.eta(), "overall": self.overall()}

    def step_progress(self, name: str, done: float, total: Optional[float], unit: str, rate: Optional[float],
                      rate_unit: str, note: str) -> None:
        p = self._prog.setdefault(name, {"t0": time.time()})
        pct = (100.0 * done / total) if total else None
        if rate is None and total and done:
            el = time.time() - p["t0"]
            rate = done / el if el > 0 else None
            rate_unit = rate_unit or (f"{unit}/s" if unit else "/s")
        p.update(done=done, total=total, unit=unit, pct=None if pct is None else max(0.0, min(100.0, pct)),
                 rate=rate, rate_unit=rate_unit, note=note)
        names = self._topo()
        self._emit({"ev": "progress", "step": name, "i": names.index(name) + 1 if name in names else 0, "n": len(names),
                    "label": self.steps[name].label if name in self.steps else name, "done": done, "total": total,
                    "unit": unit, "pct": p["pct"], "rate": rate, "rate_unit": rate_unit, "note": note,
                    "overall": self.overall(), "eta": self.eta(), "elapsed": round(time.time() - self.started, 1)},
                   force=bool(total and done >= total) or not p.get("emitted"))
        p["emitted"] = True

    def _history(self) -> Dict[str, Any]:
        try:
            return json.loads((registry_dir() / "timings.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def _remember_timing(self, name: str, seconds: float) -> None:
        try:
            h = self._history()
            key = f"{self.kind}/{name}"
            old = h.get(key)
            h[key] = round(seconds if old is None else 0.6 * old + 0.4 * seconds, 2)  # EMA of past runs
            atomic_write_json(registry_dir() / "timings.json", h)
        except OSError:
            pass

    def _expected(self, name: str) -> float:
        h = getattr(self, "_hist_cache", None)
        if h is None:
            h = self._hist_cache = self._history()
        return float(h.get(f"{self.kind}/{name}") or self.steps[name].weight * 10.0)

    def overall(self) -> float:
        tot = done = 0.0
        for n in self.steps:
            w = self._expected(n)
            tot += w
            st = (self.manifest["steps"].get(n) or {}).get("status")
            if st in ("done", "failed", "blocked"):
                done += w
            elif st == "running":
                pct = (self._prog.get(n) or {}).get("pct")
                done += w * (pct or 0) / 100.0
        return round(100.0 * done / tot, 1) if tot else 0.0

    def eta(self) -> Optional[float]:
        rem = 0.0
        for n in self.steps:
            st = (self.manifest["steps"].get(n) or {}).get("status")
            if st in ("done", "failed", "blocked"):
                continue
            exp = self._expected(n)
            p = self._prog.get(n) or {}
            if st == "running" and p.get("pct"):
                el = time.time() - p.get("t0", time.time())
                rem += max(0.0, el * (100.0 / p["pct"] - 1.0)) if p["pct"] > 2 else max(0.0, exp - el)
            elif st == "running":
                rem += max(0.0, exp - (time.time() - p.get("t0", time.time())))
            else:
                rem += exp
        return round(rem, 1)

    def summary_line(self) -> str:
        names = self._topo() if self.steps else list(self.manifest.get("order") or [])
        labels = self.manifest.get("labels") or {}
        for i, n in enumerate(names, 1):
            st = (self.manifest["steps"].get(n) or {}).get("status")
            if st in ("failed", "running", "blocked"):
                word = "stopped" if st != "running" else "interrupted"
                return f"{word} at step {i}/{len(names)}: {labels.get(n, n)}"
        return self.manifest.get("status") or ""

    # ---- cache
    def _cache_key(self, step: Step) -> Optional[str]:
        if not step.cache:
            return None
        ins = []
        for p in step.inputs:
            p = Path(p)
            ins.append(file_sig(p)["hash"] if p.is_file() else None)
        deps = []
        for d in step.deps:
            rec = self.manifest["steps"].get(d) or {}
            deps.append({r: o.get("hash") for r, o in (rec.get("outputs") or {}).items()} or rec.get("sig"))
        return stable_hash({"kind": self.kind, "step": step.name, "v": step.version, "o": step.options, "in": ins, "deps": deps})

    def _cache_get(self, step: Step, key: str) -> Optional[Dict[str, Any]]:
        d = cache_root() / key[:2] / key
        meta = d / "meta.json"
        if not meta.is_file():
            return None
        try:
            m = json.loads(meta.read_text(encoding="utf-8"))
            for role in step.outputs:
                src = d / m["files"][role]
                if not output_ok(src, m["outputs"].get(role)):
                    return None
            for role in step.outputs:
                link_or_copy(d / m["files"][role], self.output_path(step, role))
            os.utime(meta)
            return m
        except (OSError, ValueError, KeyError):
            return None

    def _cache_put(self, step: Step, key: str, rec: Dict[str, Any]) -> None:
        d = cache_root() / key[:2] / key
        try:
            tmpd = d.with_name(d.name + f".tmp-{os.getpid()}")
            shutil.rmtree(tmpd, ignore_errors=True)
            tmpd.mkdir(parents=True)
            files = {}
            for role in step.outputs:
                src = self.output_path(step, role)
                files[role] = f"{role}{src.suffix}"
                link_or_copy(src, tmpd / files[role])
            atomic_write_json(tmpd / "meta.json", {"files": files, "outputs": rec.get("outputs"), "result": rec.get("result"),
                                                   "step": step.name, "kind": self.kind, "created": time.time()})
            if d.exists():
                shutil.rmtree(tmpd, ignore_errors=True)
            else:
                os.replace(tmpd, d)
        except OSError:
            pass

    # ---- running
    def _run_one(self, step: Step) -> None:
        rec = self._rec(step.name)
        fp = self.fingerprint(step)
        outs_final = {r: self.output_path(step, r) for r in step.outputs}
        with self._mlock:
            rec.update(status="running", started=time.time(), error=None, hint=None, traceback=None, attempts=0, skipped=False)
            self.save()
        self._prog[step.name] = {"t0": time.time()}
        names = self._topo()
        self._emit({"ev": "step", "step": step.name, "status": "running", "label": step.label,
                    "i": names.index(step.name) + 1, "n": len(names), "snapshot": self.snapshot()})
        key = self._cache_key(step)
        if key:
            hit = self._cache_get(step, key)
            if hit is not None:
                self.log(f"  ↺ {step.label}: identical work found in the cache — reused")
                self._finish_ok(step, rec, fp, hit.get("result"), cached=True)
                return
        attempt = 0
        while True:
            attempt += 1
            tmp = {r: part_path(p) for r, p in outs_final.items()}
            for p in tmp.values():
                p.parent.mkdir(parents=True, exist_ok=True)
            ctx = Ctx(self, step, tmp)
            try:
                result = step.fn(ctx)
                for role, t in tmp.items():
                    if not t.is_file() and outs_final[role].is_file() and ctx.meta.get("kept", {}).get(role):
                        continue  # the step kept an already valid final output (e.g. a cache hit inside the step)
                    if not output_ok(t):
                        raise StepFailed(step.name, f"output {role} ({outs_final[role].name}) was not written or is not valid",
                                         "the tool exited without writing a valid file — see the log above")
                    move_into_place(t, outs_final[role])
                self._finish_ok(step, rec, fp, result)
                if key:
                    self._cache_put(step, key, rec)
                return
            except BaseException as e:  # noqa: BLE001 — every failure is recorded, then re-raised
                for t in tmp.values():
                    try:
                        t.unlink(missing_ok=True)
                    except OSError:
                        pass
                from . import pausectl
                if isinstance(e, pausectl.Paused) or (pausectl.requested() and not isinstance(e, (KeyboardInterrupt, SystemExit))):
                    # paused by the user (at a safe point inside the step, or the step's tool stopped for it): the step
                    # is redone on Resume from its own checkpoints; nothing finished is lost
                    with self._mlock:
                        rec.update(status="paused", error=None, hint="press Resume to continue", seconds=round(time.time() - rec["started"], 2))
                        self.save()
                    self._emit({"ev": "step", "step": step.name, "status": "paused", "label": step.label, "snapshot": self.snapshot()})
                    raise e if isinstance(e, pausectl.Paused) else pausectl.Paused(step.label) from e
                if isinstance(e, (KeyboardInterrupt, SystemExit)):
                    with self._mlock:
                        rec.update(status="failed", error="interrupted", hint="press Resume to continue", seconds=round(time.time() - rec["started"], 2))
                        self.save()
                    raise
                if attempt <= step.retries and is_transient(e):
                    wait_s = self.backoff * (2 ** (attempt - 1))
                    self.log(f"  ⟳ {step.label}: {explain(e)['reason']} — transient, retrying in {wait_s:g}s ({attempt}/{step.retries})")
                    rec["attempts"] = attempt
                    time.sleep(wait_s)
                    continue
                ex = explain(e)
                tb = traceback.format_exc()
                with self._mlock:
                    rec.update(status="failed", error=ex["reason"], hint=ex["hint"], traceback=tb[-8000:],
                               seconds=round(time.time() - rec["started"], 2), attempts=attempt)
                    self.save()
                self.log(tb.rstrip())
                self.log(f"✗ {step.label} failed: {ex['reason']}")
                self.log(f"  fix: {ex['hint']}")
                self._emit({"ev": "step", "step": step.name, "status": "failed", "label": step.label, "error": ex["reason"],
                            "hint": ex["hint"], "snapshot": self.snapshot()})
                raise StepFailed(step.name, ex["reason"], ex["hint"]) from e

    def _finish_ok(self, step: Step, rec: Dict[str, Any], fp: str, result: Any, cached: bool = False) -> None:
        outs = {r: file_sig(self.output_path(step, r)) for r in step.outputs}
        sec = round(time.time() - rec.get("started", time.time()), 2)
        with self._mlock:
            rec.update(status="done", version=step.version, fingerprint=fp, outputs=outs, result=_jsonable(result),
                       finished=time.time(), seconds=sec, cached=cached,
                       sig=stable_hash({"fp": fp, "o": {r: o["hash"] for r, o in outs.items()}, "r": _jsonable(result) if not outs else None}))
            self.save()
        if not cached:
            self._remember_timing(step.name, sec)
        self._prog.pop(step.name, None)
        self._emit({"ev": "step", "step": step.name, "status": "done", "label": step.label, "seconds": sec, "snapshot": self.snapshot()})

    def run(self, *, resume: bool = True, only: Optional[str] = None, force: Iterable[str] = (),
            names: Optional[Iterable[str]] = None) -> Dict[str, Any]:
        """Run the job. ``resume=False`` starts over; ``only`` reruns that single step (its deps' outputs must exist);
        ``names`` limits the run to those steps (used to run an early step before the rest of the graph is known)."""
        self.acquire()
        try:
            if not resume:
                self.reset()
            self.cleanup_temp()
            todo = self.plan(only=only, force=force)
            if names is not None:
                keep = set(names)
                todo = [n for n in todo if n in keep]
            if only:
                missing = [d for d in self.steps[only].deps if not self._outputs_valid(self.steps[d])]
                if missing:
                    raise StepFailed(only, f"cannot retry only this step: the output of {', '.join(missing)} is gone",
                                     "press Resume instead (it rebuilds what is missing)")
            for n in self._topo():
                if n not in todo and (names is None or n in set(names)):
                    rec = self._rec(n)
                    if rec.get("status") == "done":
                        rec["skipped"] = True
            self.manifest["status"] = "running"
            self.save()
            n_all = len(self._topo())
            kept = [n for n in self._topo() if n not in todo and (names is None or n in set(names))]
            if kept and todo:
                self.log(f"resume: keeping {len(kept)} finished step(s) ({', '.join(self.steps[n].label for n in kept)}); "
                         f"running {', '.join(self.steps[n].label for n in todo)}")
            self._emit({"ev": "plan", "title": self.title, "todo": todo, "snapshot": self.snapshot()})
            failed: List[StepFailed] = []
            blocked: set = set()
            pending = list(todo)
            running: Dict[Any, str] = {}
            done_now: set = set()
            with (ThreadPoolExecutor(max_workers=self.parallel) if self.parallel > 1 else _Inline()) as pool:
                while pending or running:
                    moved = False
                    hold = bool(pending) and _pause_requested()
                    if hold and not running:
                        from .pausectl import Paused
                        raise Paused(f"before {self.steps[pending[0]].label}")
                    for n in ([] if hold else list(pending)):
                        st = self.steps[n]
                        if any(d in blocked for d in st.deps):
                            pending.remove(n)
                            blocked.add(n)
                            with self._mlock:
                                self._rec(n).update(status="blocked")
                            moved = True
                            continue
                        waits = [d for d in st.deps if d in todo and d not in done_now and d not in blocked]
                        if waits or len(running) >= self.parallel:
                            continue
                        pending.remove(n)
                        if n not in self._must and not self.why_stale(st):
                            # planned only because something upstream reran — and it produced the same output: keep it
                            done_now.add(n)
                            self._rec(n)["skipped"] = True
                            self.log(f"  = {st.label}: upstream output unchanged — kept")
                            moved = True
                            continue
                        i = self._topo().index(n) + 1
                        self.log(f"── step {i}/{n_all} · {st.label} ──")
                        running[pool.submit(self._run_one, st)] = n
                    if not running:
                        if moved:
                            continue
                        break
                    fin = [f for f in running if isinstance(f, _Done)] or wait(list(running), return_when=FIRST_COMPLETED)[0]
                    for f in fin:
                        n = running.pop(f)
                        exc = f.exception()
                        if exc is None:
                            done_now.add(n)
                        elif isinstance(exc, StepFailed):
                            failed.append(exc)
                            if self.steps[n].required:
                                blocked.add(n)
                            else:
                                done_now.add(n)
                        else:
                            raise exc
            status = "failed" if failed else "done"
            self.manifest["status"] = status
            self.manifest["finished"] = time.time()
            self.save()
            self._emit({"ev": "end", "status": status, "snapshot": self.snapshot()})
            if failed:
                first = failed[0]
                if any(self.steps[f.step].required for f in failed):
                    raise first
            return {n: (self.manifest["steps"].get(n) or {}).get("result") for n in self.steps}
        except BaseException as e:
            if self.manifest.get("status") == "running":
                from .pausectl import Paused
                self.manifest["status"] = "paused" if isinstance(e, Paused) else "failed"
                try:
                    self.save()
                except OSError:
                    pass
            raise
        finally:
            self.release()

    def result(self, name: str) -> Any:
        return (self.manifest["steps"].get(name) or {}).get("result")

    def mark_adopted(self, name: str, result: Any = None, note: str = "") -> None:
        """Record a step as done from files an older (pre-manifest) run left behind. Its outputs are kept as they are."""
        st = self.steps[name]
        rec = self._rec(name)
        outs = {}
        for r in st.outputs:
            p = self.output_path(st, r)
            if p.is_file():
                outs[r] = file_sig(p)
        fp = self.fingerprint(st)
        rec.update(status="done", version=st.version, fingerprint=fp, outputs=outs, result=_jsonable(result),
                   adopted=note or True, seconds=0, sig=stable_hash({"fp": fp, "o": {r: o["hash"] for r, o in outs.items()}}))

    # ---- cleanup
    def cleanup_temp(self, max_age: float = 0) -> int:
        """Remove half-written temp files (``.part-*``, ``*.tmp-*``) a crashed run left in the job's folders."""
        n = 0
        roots = {self.work, self.dir}
        for st in self.steps.values():
            for r in st.outputs:
                roots.add(self.output_path(st, r).parent)
        now = time.time()
        for d in roots:
            if not d.is_dir():
                continue
            it = d.rglob("*") if d == self.work else d.iterdir()
            for p in it:
                nm = p.name
                if (nm.startswith(".part-") or ".tmp-" in nm or nm.startswith(".moving-")) and p.is_file():
                    # the jobs folder is shared by every job: another job's temp file may be being written right now
                    # (several exports / uploads at once) — only this job's own, or one an hour old (a crash), goes
                    try:
                        age = now - p.stat().st_mtime
                        if d == self.dir and self.id not in nm and age < max(max_age, 3600):
                            continue
                        if age >= max_age:
                            p.unlink()
                            n += 1
                    except OSError:
                        pass
        return n


def _pause_requested() -> bool:
    from .pausectl import requested
    return requested()


class _Done:
    def __init__(self, exc: Optional[BaseException]) -> None:
        self._exc = exc

    def exception(self) -> Optional[BaseException]:
        return self._exc


class _Inline:
    """parallel=1: steps run in the calling thread (libraries such as sync Playwright are bound to one thread)."""

    def __enter__(self) -> "_Inline":
        return self

    def __exit__(self, *a: Any) -> None:
        return None

    def submit(self, fn: Callable[..., Any], *a: Any) -> _Done:
        try:
            fn(*a)
            return _Done(None)
        except StepFailed as e:
            return _Done(e)


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def _jsonable(x: Any) -> Any:
    try:
        return json.loads(json.dumps(x, default=str))
    except (TypeError, ValueError):
        return str(x)


# ------------------------------------------------------------------ progress lines (CLI → Studio)
def emit_lines(stream=None) -> Callable[[Dict[str, Any]], None]:
    import sys
    out = stream or sys.stdout
    lock = threading.Lock()

    def emit(ev: Dict[str, Any]) -> None:
        if ev.get("ev") in ("step", "plan", "end") or "snapshot" not in ev:
            pass
        line = PROGRESS_PREFIX + json.dumps(ev, ensure_ascii=False, default=str)
        with lock:
            out.write(line + "\n")
            out.flush()
    return emit


def parse_line(line: str) -> Optional[Dict[str, Any]]:
    if not line.startswith(PROGRESS_PREFIX):
        return None
    try:
        return json.loads(line[len(PROGRESS_PREFIX):])
    except ValueError:
        return None


# ------------------------------------------------------------------ ffmpeg with real progress
def run_ffmpeg(args: List[str], *, duration: Optional[float] = None, progress: Optional[Callable[..., None]] = None,
               timeout: Optional[float] = None) -> subprocess.CompletedProcess:
    """Run an ffmpeg command line with ``-progress pipe:1`` and report real progress (seconds done / total, fps,
    speed). Raises CalledProcessError with the stderr tail on failure."""
    cmd = list(args)
    out_file = cmd[-1]
    cmd = cmd[:-1] + ["-progress", "pipe:1", "-nostats", out_file]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, errors="replace")
    err_tail: List[str] = []

    def drain() -> None:
        assert p.stderr is not None
        for line in p.stderr:
            err_tail.append(line)
            del err_tail[:-60]
    th = threading.Thread(target=drain, daemon=True)
    th.start()
    cur: Dict[str, str] = {}
    assert p.stdout is not None
    for line in p.stdout:
        k, _, v = line.strip().partition("=")
        cur[k] = v
        if k == "progress" and progress:
            try:
                t = int(cur.get("out_time_us") or cur.get("out_time_ms") or 0) / 1e6
            except ValueError:
                t = 0.0
            fps = cur.get("fps")
            try:
                fpsv = float(fps) if fps else None
            except ValueError:
                fpsv = None
            note = f"{cur.get('speed', '').strip()}" if cur.get("speed", "").strip() not in ("", "N/A") else ""
            progress(max(0.0, t), duration, "s", fpsv, "fps" if fpsv else "", note)
    code = p.wait(timeout=timeout)
    th.join(timeout=5)
    if code != 0:
        raise subprocess.CalledProcessError(code, cmd, stderr="".join(err_tail)[-3000:])
    return subprocess.CompletedProcess(cmd, code)


# ------------------------------------------------------------------ registry / CLI helpers
def list_jobs(include_done: bool = False) -> List[Dict[str, Any]]:
    out = []
    d = registry_dir()
    if not d.is_dir():
        return out
    for f in sorted(d.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
        if f.name == "timings.json":
            continue
        try:
            ent = json.loads(f.read_text(encoding="utf-8"))
            m = json.loads(Path(ent["manifest"]).read_text(encoding="utf-8"))
        except (OSError, ValueError, KeyError):
            continue
        status = m.get("status")
        lock = Path(ent["manifest"]).with_suffix(".lock")
        if status == "running":
            try:
                other = json.loads(lock.read_text() or "{}")
                alive = other.get("host") == socket.gethostname() and _alive(int(other.get("pid") or 0))
            except (OSError, ValueError):
                alive = False
            if not alive:
                status = "interrupted"
        if status == "done" and not include_done:
            continue
        order = m.get("order") or list(m.get("steps") or {})
        labels = m.get("labels") or {}
        steps = [{"name": n, "label": labels.get(n, n), **{k: (m["steps"].get(n) or {}).get(k) for k in ("status", "seconds", "error", "hint")}}
                 for n in order]
        stop = next((i for i, s in enumerate(steps, 1) if s["status"] in ("failed", "running", "blocked")), None)
        ent.update(status=status, steps=steps, title=m.get("title") or ent.get("title"), meta=m.get("meta") or {},
                   stopped_at=stop, n=len(steps), argv=m.get("argv") or ent.get("argv"), updated=m.get("updated"),
                   summary=(f"stopped at step {stop}/{len(steps)}: {steps[stop - 1]['label']}" if stop else status))
        out.append(ent)
    return out


def find_job(job_id: str) -> Optional[Dict[str, Any]]:
    for j in list_jobs(include_done=True):
        if j["id"] == job_id or j["id"].startswith(job_id):
            return j
    return None


def forget(job_id: str) -> None:
    (registry_dir() / f"{job_id}.json").unlink(missing_ok=True)


def cleanup_stale(root: Optional[Path] = None, *, days_done: float = 3, days_cache: float = 30) -> Dict[str, int]:
    """Housekeeping (Studio start): temp files of crashed runs, work folders of jobs finished > ``days_done`` days
    ago (the manifest stays), cache entries unused for ``days_cache`` days, registry entries whose manifest is gone."""
    now = time.time()
    n = {"temp": 0, "work": 0, "cache": 0, "registry": 0}
    rd = registry_dir()
    if rd.is_dir():
        for f in rd.glob("*.json"):
            if f.name == "timings.json":
                continue
            try:
                ent = json.loads(f.read_text(encoding="utf-8"))
                mp = Path(ent["manifest"])
                if not mp.is_file():
                    f.unlink(); n["registry"] += 1; continue
                m = json.loads(mp.read_text(encoding="utf-8"))
                wd = mp.with_suffix("")
                if m.get("status") == "done" and now - float(m.get("updated") or now) > days_done * 86400 and wd.is_dir():
                    shutil.rmtree(wd, ignore_errors=True); n["work"] += 1
                for p in (wd.rglob("*") if wd.is_dir() else []):
                    if p.is_file() and (p.name.startswith(".part-") or ".tmp-" in p.name) and now - p.stat().st_mtime > 86400:
                        p.unlink(missing_ok=True); n["temp"] += 1
            except (OSError, ValueError, KeyError):
                continue
    cr = cache_root()
    if cr.is_dir():
        for meta in cr.glob("*/*/meta.json"):
            try:
                if now - meta.stat().st_mtime > days_cache * 86400:
                    shutil.rmtree(meta.parent, ignore_errors=True); n["cache"] += 1
            except OSError:
                pass
    return n


# ------------------------------------------------------------------ resumable downloads
def download(url: str, dest: Path, *, sha256: Optional[str] = None, size: Optional[int] = None,
             progress: Optional[Callable[..., None]] = None, log: Optional[Log] = None, retries: int = 4,
             backoff: float = 1.0, timeout: float = 60, headers: Optional[Dict[str, str]] = None) -> Path:
    """Download ``url`` to ``dest`` so that an interrupted download continues where it stopped: the bytes so far stay in
    ``<dest>.part`` and the next attempt (now, after a transient error, or on the next run) asks for the rest with an
    HTTP Range request. The file is checked (``size``, ``sha256``) before it is moved into place atomically; a
    mismatch is never kept. ``progress(done, total, "B", rate, "B/s", note)``."""
    import urllib.request
    import urllib.error
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    say = log or (lambda m: None)
    if dest.is_file() and (size is None or dest.stat().st_size == size) and (not sha256 or _sha256(dest) == sha256):
        return dest
    part = dest.with_name(dest.name + ".part")
    attempt = 0
    while True:
        attempt += 1
        have = part.stat().st_size if part.is_file() else 0
        if size is not None and have > size:
            part.unlink(); have = 0
        hdr = {"User-Agent": "khordegir-studio", **(headers or {})}
        if have:
            hdr["Range"] = f"bytes={have}-"
        try:
            if size is not None and have == size:
                break
            req = urllib.request.Request(url, headers=hdr)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                code = getattr(r, "status", None) or 200
                rh = getattr(r, "headers", None) or {}
                if have and code != 206:  # the server ignored Range: start again
                    have = 0
                    mode = "wb"
                else:
                    mode = "ab"
                total = size
                cl = rh.get("Content-Length")
                if total is None and cl:
                    total = int(cl) + (have if mode == "ab" else 0)
                if have and attempt == 1:
                    say(f"  ↻ resuming {dest.name} at {have / 1e6:.1f} MB")
                t0, got0 = time.time(), have
                with open(part, mode) as fh:
                    done = have
                    while True:
                        b = r.read(1 << 20)
                        if not b:
                            break
                        fh.write(b)
                        done += len(b)
                        if progress:
                            el = time.time() - t0
                            progress(done, total, "B", (done - got0) / el if el > 0 else None, "B/s", dest.name)
                    fh.flush()
                    os.fsync(fh.fileno())
                if cl and done - (have if mode == "ab" else 0) < int(cl):
                    raise TransientError(f"connection closed early ({done} bytes so far)")
            break
        except BaseException as e:  # noqa: BLE001
            if isinstance(e, urllib.error.HTTPError) and e.code == 416 and have:
                break  # nothing left to fetch
            if attempt <= retries and is_transient(e):
                w = backoff * (2 ** (attempt - 1))
                say(f"  ⟳ {dest.name}: {explain(e)['reason']} — retrying in {w:g}s (kept {part.stat().st_size / 1e6 if part.is_file() else 0:.1f} MB)")
                time.sleep(w)
                continue
            raise
    if sha256:
        got = _sha256(part)
        if got != sha256:
            part.unlink(missing_ok=True)
            raise RuntimeError(f"{dest.name}: checksum mismatch (got {got[:12]}…, want {sha256[:12]}…) — the upstream file changed")
    if size is not None and part.stat().st_size != size:
        n = part.stat().st_size
        part.unlink(missing_ok=True)
        raise RuntimeError(f"{dest.name}: size {n} ≠ {size} — the upstream file changed")
    os.replace(part, dest)
    _fsync_dir(dest.parent)
    return dest


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()
