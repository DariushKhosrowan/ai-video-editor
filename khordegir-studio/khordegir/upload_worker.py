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
The queue / worker machinery is shared with the background exporter: ``bg_worker.BgQueue``.

* **Pinned code**: a job runs from a *snapshot* of the khordegir package taken when it was queued
  (``code/<hash>/khordegir``, by content), never from the git checkout — a self-update that rewrites the checkout
  mid-upload cannot hand the running upload half-updated modules. The worker itself runs from a snapshot too.
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import bg_worker as bg
from .bg_worker import ACTIVE, ENDED, PAUSED, FileLock, PKG  # noqa: F401 — the public names of this module

MAX_ATTEMPTS = 6
BACKOFF = (30, 120, 300, 900, 1800)  # seconds before retry 1, 2, 3 … (the last repeats)
CRASH_DELAY = 3                       # a run that was killed (not by us): resume after this
IDLE_EXIT = float(os.environ.get("KHORDEGIR_UPLOAD_WORKER_IDLE") or 90)  # the worker exits after this long with nothing to do
SNAPSHOT_SKIP = {"__pycache__", "assets", "gallery", "templates"}  # big data the uploader never reads
SNAPSHOT_KEEP_DAYS = 2

TRANSIENT = re.compile(r"network|timed? ?out|temporar|connection|unreachable|reset by peer|no route|ssl|"
                       r"name or service|getaddrinfo|http (5\d\d|429)|error 5\d\d|busy \(429\)|no connection|stalled|"
                       r"broken pipe|remote end closed", re.I)
FATAL = re.compile(r"pre-flight failed|already on youtube|already on the channel|fix these first|reconnect|"
                   r"connect youtube|permission|refused the upload: http 4|quota|invalid_grant|no such file|not a project", re.I)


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


Q = bg.BgQueue("upload-queue", "up-", "upload-worker", "upload", classify=lambda c, t: classify(c, t),
               max_attempts=MAX_ATTEMPTS, backoff=BACKOFF, crash_delay=CRASH_DELAY,
               idle_env="KHORDEGIR_UPLOAD_WORKER_IDLE", idle_default=90, snapshot_skip=SNAPSHOT_SKIP,
               reuse_acked_done=True)  # a finished upload is never sent twice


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


# the module's functions (the Studio, the CLI and the tests use these names)
queue_dir = Q.queue_dir
_job_path = Q.job_path
log_path = Q.log_path
_qlock = Q.qlock
_update = Q.update
_atomic_json = bg.atomic_json
_read = bg.read_json
_alive = bg.alive
_kill_orphan = bg.kill_orphan
code_hash = Q.code_hash
snapshot_code = Q.snapshot_code
job_id = Q.job_id
enqueue = Q.enqueue
get = Q.get
find = Q.find
list_jobs = Q.list_jobs
position = Q.position
public = Q.public
cancel = Q.cancel
pause = Q.pause
resume = Q.resume
pause_all = Q.pause_all
resume_all = Q.resume_all
pause_flag = Q.pause_flag
retry = Q.retry
ack = Q.ack
dismiss = Q.dismiss
read_log = Q.read_log
settings = Q.settings
set_limit = Q.set_limit
worker_info = Q.worker_info
ensure_worker = Q.ensure_worker
_backoff = Q.backoff
fmt_job = Q.fmt_job


def prune_snapshots(keep_days: float = SNAPSHOT_KEEP_DAYS) -> int:
    return Q.prune_snapshots(keep_days)


def run_worker(idle_exit: float = IDLE_EXIT, poll: float = 0.5, log: Any = print) -> int:
    return Q.run_worker(idle_exit=idle_exit, poll=poll, log=log)


def cli(args: Any) -> int:
    return Q.cli(args)
