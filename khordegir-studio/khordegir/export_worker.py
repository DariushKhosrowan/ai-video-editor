"""The background exporter: Export… chains run in their own detached process, not in the Studio.

    python3 -m khordegir export-worker status        # the worker + every export step in its queue
    python3 -m khordegir export-worker ensure        # start the worker when exports wait and none runs
    python3 -m khordegir export-worker cancel <id>   # · retry <id> · dismiss <id>
    python3 -m khordegir export-worker run           # the worker itself (started detached by the Studio)

Same machinery as the background uploader (``bg_worker.BgQueue``): a queue on disk in ``~/.khordegir/export-queue/``,
one detached worker per user, a code snapshot per job. The Studio hands every non-upload step of an export chain
(``finish``, contact sheet, cues, build, golden …) to this queue (id ``ex-<hash of chain:step>``) and only mirrors it,
so **closing the Studio, a restart, a crash of the Studio and a self-update never stop an export**.

* **Resumable**: every step is a resumable ``khordegir`` command run with ``--resume`` (steps.py), so a worker that
  was killed (crash, reboot, out of memory) is re-queued and continues at the step it was in — up to ``MAX_CRASHES``
  times; a real failure ends the job with its reason (no blind retries: an export error is deterministic).
* **The chain goes on without the Studio**: when a step ends (done, or failed but not ``required``), the worker queues
  the chain's NEXT step itself — another export step here, or the ``publish`` step in the background uploader with the
  same key the Studio would use (``<chain>:c<i>``). A Studio that is open does the same; ``enqueue`` is idempotent
  per key, so the two never run a step twice. A Studio that opens later re-attaches (``Jobs.reattach_workers``).
* **Rerun of a finished export**: a done job whose result a Studio already took (``acked``) is queued again when the
  same chain runs again — ``finish --resume`` then checks the outputs and keeps everything that is still valid.
* **CPU priority**: every step starts below the app's priority (``nice -n 10 ionice -c2 -n4``, more in power-saving or
  "Keep my computer responsive"; perf.py decides, ``perf.tune_queue`` applies it each round and caps how many steps
  run at once when the computer is busy). While a take records the Studio sets ``settings.json`` ``nice`` = 10 too.
* **GPU**: each ffmpeg command of a step picks its encoder when it starts (perf.py); a GPU encode that fails mid-stream
  prints ``perf.MARK`` and the step is re-queued (``classify`` → ``crash``) to resume on the CPU.
* **Export when plugged in** (``plugged.py``): the chain's first step queued with ``wait_power`` on battery waits as
  ``waiting_power`` and the worker starts it when the charger is connected; the steps after it never wait.
* **Pinned code**: the snapshot copies the package (templates, gallery, live_ui included) and links the big
  ``assets/`` folder (symlink / Windows junction); under an AppImage, whose mount goes away when the app closes, the
  assets are copied once per content stamp into ``export-queue/data/``.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import bg_worker as bg
from .bg_worker import ACTIVE, ENDED, PAUSED, PKG, WAITING  # noqa: F401

MAX_CRASHES = 4
# the commands that take --resume / --restart / --only (live.RESUMABLE; a test keeps the two equal)
RESUMABLE = {"finish", "build", "render", "stills", "enhance-voice", "shorts", "generate"}
# KHORDEGIR_* settings the Studio runs its exports with (ffmpeg, encoder, GPU, ASR …): carried into each job
_ENV_PASS = ("KHORDEGIR_", "CUDA_", "__NV_", "__GLX_", "DISPLAY", "WAYLAND_DISPLAY", "XDG_RUNTIME_DIR", "PATH", "HOME",
             "LD_LIBRARY_PATH", "PULSE_SERVER")


def classify(code: Optional[int], tail: str) -> str:
    """``done`` · ``crash`` (killed by a signal: resume) · ``fatal`` (a real error: the job fails with its reason)."""
    if code == 0:
        return "done"
    if code is not None and code < 0:
        return "crash"
    from .perf import MARK
    if MARK in (tail or ""):  # a GPU encode failed mid-stream: the GPU is remembered as broken, the step resumes on the CPU
        return "crash"
    return "fatal"


def _lane(args: List[str]) -> str:
    return "upload" if (args or [""])[0] == "publish" else "export"


def step_args(st: Dict[str, Any], mode: str = "resume") -> List[str]:
    """The command line of a chain step as the Studio runs it (``--resume`` for resumable commands)."""
    args = list(st.get("args") or [])
    if args and args[0] in RESUMABLE:
        args += ["--restart"] if mode == "restart" else ["--resume"]
    return args


def job_env(args: List[str]) -> Dict[str, str]:
    """What an export step must see as the Studio saw it, though it runs from a snapshot in a detached process."""
    env: Dict[str, str] = {}
    for k, v in os.environ.items():
        if k.startswith(_ENV_PASS) and k not in ("KHORDEGIR_PROGRESS", "KHORDEGIR_NO_VENV"):
            env[k] = v
    from .prefs_store import config_dir
    env["KHORDEGIR_CONFIG_DIR"] = str(config_dir())
    try:
        from . import channel as chn
        env.setdefault("KHORDEGIR_ROOT", str(chn.find_root(Path(args[1]) if len(args) > 1 else None)))
    except Exception:  # noqa: BLE001
        pass
    return env


def queue_step(chain: str, i: int, spec: Dict[str, Any], *, fresh: bool = False, retry_ended: bool = True,
               mode: str = "resume", args: Optional[List[str]] = None, only: bool = False,
               wait_power: bool = False) -> Optional[Dict[str, Any]]:
    """Queue chain step ``i`` (1-based) of ``spec`` in the right worker and start that worker. Returns its job.
    ``wait_power`` (Export when plugged in): on battery the step waits for the charger (state ``waiting_power``)."""
    steps = spec.get("steps") or []
    if not (1 <= i <= len(steps)):
        return None
    st = steps[i - 1]
    args = list(args) if args is not None else step_args(st, mode)
    # only: "Retry this step only" — the worker does not go on with the chain after it
    meta = {"chain": chain, "step": i, "spec": spec, "project": ((spec.get("extra") or {}).get("export") or {}).get("projectName", ""),
            "label": st.get("label", ""), "only": bool(only)}
    title = spec.get("title") or st.get("label") or "Export"
    if _lane(args) == "upload":
        from . import upload_worker as uw
        j = uw.enqueue(f"{chain}:c{i}", args, title=title or "YouTube upload", env=uw.job_env(args), fresh=fresh,
                       retry_ended=retry_ended, meta=meta)
        if j.get("state") in ACTIVE:
            uw.ensure_worker()
        return j
    j = Q.enqueue(f"{chain}:c{i}", args, title=title, env=job_env(args), fresh=fresh, retry_ended=retry_ended, meta=meta,
                  wait_power=wait_power)
    if j.get("state") in ACTIVE + (WAITING,):  # a waiting job needs the worker too: it starts it when the charger is in
        Q.ensure_worker()
    return j


def _after_end(q: bg.BgQueue, j: Dict[str, Any]) -> None:
    """A chain step ended in the worker: queue the next one (unless it failed and the chain needs it)."""
    meta = j.get("meta") or {}
    chain, i, spec = meta.get("chain"), int(meta.get("step") or 0), meta.get("spec") or {}
    steps = spec.get("steps") or []
    if not chain or not i or i >= len(steps) or j.get("state") == "cancelled" or meta.get("only"):
        return
    if j.get("state") == "failed" and steps[i - 1].get("required"):
        return
    nxt = queue_step(chain, i + 1, spec, retry_ended=False)
    if nxt:
        with open(q.log_path(j["id"]), "a", encoding="utf-8") as f:
            f.write(f"→ next step queued: {steps[i]['label']} ({nxt['id']})\n")


Q = bg.BgQueue("export-queue", "ex-", "export-worker", "export", classify=classify, max_attempts=1, crash_delay=2,
               max_crashes=MAX_CRASHES, idle_env="KHORDEGIR_EXPORT_WORKER_IDLE", idle_default=90,
               snapshot_skip=("__pycache__",), link_dirs=("assets",), reuse_acked_done=False, limit_max=8,
               after_end=_after_end, default_nice=10, tune=lambda st: _tune(st), power=lambda: _on_battery())


def _on_battery() -> bool:
    from . import plugged
    return plugged.on_battery()


def _tune(st: Dict[str, Any]) -> Dict[str, Any]:
    from . import perf
    return perf.tune_queue(st)

queue_dir = Q.queue_dir
log_path = Q.log_path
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
start_now = Q.start_now
release_waiting = Q.release_waiting
waiting = Q.waiting
pause_flag = Q.pause_flag
retry = Q.retry
ack = Q.ack
dismiss = Q.dismiss
read_log = Q.read_log
settings = Q.settings
set_limit = Q.set_limit
set_nice = Q.set_nice
worker_info = Q.worker_info
ensure_worker = Q.ensure_worker
snapshot_code = Q.snapshot_code
job_id = Q.job_id
update = Q.update


def run_worker(idle_exit: Optional[float] = None, poll: float = 0.5, log: Any = print) -> int:
    return Q.run_worker(idle_exit=idle_exit, poll=poll, log=log)


def cli(args: Any) -> int:
    return Q.cli(args)
