"""When all jobs finish: Do nothing · Sleep · Shut down · Hibernate.

The Jobs window (and the desktop app's tray) sets a choice for the CURRENT batch of exports / uploads (or, with
``permanent``, for every batch). The Studio server watches the queues; once every queued / running export and upload
has ended — done or failed — it starts a 60-second countdown that the Jobs window and a desktop notification show
with a Cancel button, then asks the OS to sleep / shut down / hibernate. The outcome (what ran, which jobs failed, the
command's result) is kept in ``~/.khordegir/after-jobs.json`` so the next Studio start shows what happened.

The OS commands need no sudo: Linux ``systemctl poweroff|suspend|hibernate`` (logind, allowed for the active
session's user), Windows ``shutdown /s /t 0`` · ``rundll32 powrprof.dll,SetSuspendState`` · ``shutdown /h``, macOS
``osascript -e 'tell app "System Events" to shut down'`` · ``pmset sleepnow``. (Windows ``shutdown /s`` is a full power-off:
no ``/hybrid``, so Fast Startup does not turn it into a hibernate; the 60-second countdown here is the cancel window.)

Before the command runs, every shutdown / sleep lock the app holds is let go (``release_inhibitors``): the desktop app
drops its own once no job is active, and on Linux any ``systemd-inhibit --who="Khordegir Studio"`` of this user still
alive (a crashed earlier run, an old app version's ``--mode=block`` lock) is killed — otherwise ``systemctl poweroff``
fails with "Operation inhibited by Khordegir Studio"."""
from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

ACTIONS = ("none", "sleep", "shutdown", "hibernate")
LABELS = {"none": "Do nothing", "sleep": "Sleep", "shutdown": "Shut down", "hibernate": "Hibernate"}
COUNTDOWN = 60.0


def _store() -> Path:
    from .prefs_store import config_dir
    d = config_dir()
    d.mkdir(parents=True, exist_ok=True)
    return d / "after-jobs.json"


def _read() -> Dict[str, Any]:
    try:
        return json.loads(_store().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _write(d: Dict[str, Any]) -> None:
    p = _store()
    tmp = p.with_name(f".{p.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    os.replace(tmp, p)


def command(action: str, platform: str = sys.platform, which: Callable[[str], Optional[str]] = shutil.which) -> Optional[List[str]]:
    """The OS command for ``action`` on ``platform`` (None: not available here)."""
    if action not in ("sleep", "shutdown", "hibernate"):
        return None
    if platform.startswith("linux"):
        if not which("systemctl"):
            return None
        return ["systemctl", {"sleep": "suspend", "shutdown": "poweroff", "hibernate": "hibernate"}[action]]
    if platform == "win32":
        return {"shutdown": ["shutdown", "/s", "/t", "0"], "sleep": ["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"],
                "hibernate": ["shutdown", "/h"]}[action]
    if platform == "darwin":
        return {"shutdown": ["osascript", "-e", 'tell app "System Events" to shut down'], "sleep": ["pmset", "sleepnow"],
                "hibernate": None}[action]
    return None


INHIBIT_WHO = "Khordegir Studio"


def _our_inhibitors(proc_root: str = "/proc", uid: Optional[int] = None) -> List[int]:
    """PIDs of this user's ``systemd-inhibit --who="Khordegir Studio"`` processes (+ their ``sleep`` / watchdog child)."""
    if uid is None:
        uid = os.getuid() if hasattr(os, "getuid") else -1
    procs = []
    try:
        names = os.listdir(proc_root)
    except OSError:
        return []
    for n in names:
        if not n.isdigit():
            continue
        try:
            with open(os.path.join(proc_root, n, "cmdline"), "rb") as f:
                argv = [a.decode("utf-8", "replace") for a in f.read().split(b"\0")]
            if argv and argv[-1] == "":
                argv.pop()
            with open(os.path.join(proc_root, n, "status"), encoding="utf-8", errors="replace") as f:
                st = f.read()
        except OSError:
            continue
        u = pp = -1
        for line in st.splitlines():
            if line.startswith("Uid:"):
                u = int(line.split()[1])
            elif line.startswith("PPid:"):
                pp = int(line.split()[1])
        procs.append((int(n), argv, u, pp))
    locks = {pid for pid, argv, u, _ in procs
             if u == uid and argv and os.path.basename(argv[0]) == "systemd-inhibit" and f"--who={INHIBIT_WHO}" in argv}
    helpers = {pid for pid, argv, u, pp in procs if u == uid and pp in locks}
    return sorted(locks | helpers)


def release_inhibitors(platform: str = sys.platform, proc_root: str = "/proc", kill: Callable[[int, int], None] = os.kill,
                       sleep: Callable[[float], None] = time.sleep, uid: Optional[int] = None) -> List[int]:
    """Let go of every shutdown / sleep lock of the app before powering off. Linux: SIGTERM, then SIGKILL after 1 s,
    this user's Khordegir ``systemd-inhibit`` processes. Windows / macOS: the app releases its own (nothing held
    with no job active), so nothing to do here. Returns the PIDs signalled."""
    if not platform.startswith("linux"):
        return []
    pids = _our_inhibitors(proc_root, uid)
    for pid in pids:
        try:
            kill(pid, signal.SIGTERM)
        except OSError:
            pass
    if pids:
        sleep(1.0)
        for pid in _our_inhibitors(proc_root, uid):
            try:
                kill(pid, getattr(signal, "SIGKILL", signal.SIGTERM))
            except OSError:
                pass
    return pids


def available(platform: str = sys.platform, which: Callable[[str], Optional[str]] = shutil.which,
              run: Callable[..., Any] = subprocess.run) -> List[str]:
    """The choices this computer offers (Hibernate only where the OS can: logind CanHibernate, Windows always tried)."""
    out = ["none"]
    for a in ("sleep", "shutdown", "hibernate"):
        if not command(a, platform, which):
            continue
        if a == "hibernate" and platform.startswith("linux"):
            try:
                r = run(["busctl", "call", "org.freedesktop.login1", "/org/freedesktop/login1", "org.freedesktop.login1.Manager",
                         "CanHibernate"], capture_output=True, text=True, timeout=3)
                if r.returncode != 0 or '"yes"' not in (r.stdout or ""):
                    continue
            except Exception:  # noqa: BLE001
                continue
        out.append(a)
    return out


class AfterJobs:
    """The choice + countdown. ``active()`` returns the jobs still queued / running ([] = the batch is over),
    ``ended()`` the jobs of the batch that ended (to note failures)."""

    def __init__(self, active: Callable[[], List[Dict[str, Any]]], ended: Callable[[], List[Dict[str, Any]]] = lambda: [],
                 run: Callable[..., Any] = subprocess.run, clock: Callable[[], float] = time.time,
                 platform: str = sys.platform, which: Callable[[str], Optional[str]] = shutil.which,
                 countdown: float = COUNTDOWN, log: Callable[[str], None] = lambda s: None,
                 release: Optional[Callable[[], Any]] = None) -> None:
        self.active, self.ended, self.run, self.clock = active, ended, run, clock
        self.release = release if release is not None else (lambda: release_inhibitors(platform))
        self.platform, self.which, self.countdown_s, self.log = platform, which, countdown, log
        self.lock = threading.RLock()
        saved = _read()
        perm = saved.get("permanent") if saved.get("permanent") in ACTIONS else None
        self.state: Dict[str, Any] = {"action": perm or "none", "permanent": bool(perm and perm != "none"), "since": None,
                                      "batch": [], "countdown": None, "last": saved.get("last")}
        self._timer: Optional[threading.Thread] = None
        self._stop = threading.Event()

    # ---- the choice
    def set(self, action: str, permanent: bool = False) -> Dict[str, Any]:
        if action not in ACTIONS:
            raise ValueError(f"unknown choice {action!r} ({' | '.join(ACTIONS)})")
        if action != "none" and action not in available(self.platform, self.which, self.run):
            raise ValueError(f"{LABELS[action]} is not available on this computer")
        with self.lock:
            self.state.update(action=action, permanent=bool(permanent) and action != "none", countdown=None,
                              since=self.clock(), batch=[j.get("id") for j in self.active()])
            d = _read()
            if permanent or d.get("permanent"):
                d["permanent"] = action if permanent else None
            _write(d)
            self.log(f"after jobs: {action}{' (always)' if permanent else ' (this batch)'}")
        return self.info()

    def cancel(self) -> Dict[str, Any]:
        """Cancel the countdown: nothing happens, and the choice goes back to Do nothing for this batch."""
        with self.lock:
            if self.state.get("countdown"):
                self._record("cancelled", "you cancelled the countdown")
            self.state.update(countdown=None, action="none" if not self.state.get("permanent") else self.state["action"],
                              since=None, seen=False, batch=[])
        return self.info()

    def info(self) -> Dict[str, Any]:
        with self.lock:
            cd = self.state.get("countdown")
            left = max(0.0, cd["at"] - self.clock()) if cd else None
            return {"action": self.state["action"], "label": LABELS[self.state["action"]], "permanent": self.state["permanent"],
                    "available": available(self.platform, self.which, self.run), "labels": LABELS,
                    "countdown": dict(cd, left=round(left, 1)) if cd else None, "last": self.state.get("last")}

    def acknowledge_last(self) -> None:
        with self.lock:
            self.state["last"] = None
            d = _read()
            d.pop("last", None)
            _write(d)

    # ---- the loop (one tick every ~1 s from the Studio server)
    def tick(self) -> Optional[str]:
        """Returns what happened: None · "countdown" (just started) · the action run · "cancelled"."""
        with self.lock:
            a = self.state["action"]
            if a == "none":
                return None
            act = self.active()
            cd = self.state.get("countdown")
            if act:
                if cd:  # a new job started during the countdown: the batch goes on
                    self.state["countdown"] = None
                    self.log("after jobs: countdown stopped — another job started")
                self.state["seen"] = True
                return None
            if not self.state.get("seen") and not self.state.get("batch"):
                return None  # chosen while nothing ran: waits for a batch to run and end
            if not cd:
                ended = self.ended()
                failed = [j for j in ended if j.get("status") in ("failed", "cancelled") or j.get("state") in ("failed", "cancelled")]
                self.state["countdown"] = {"action": a, "label": LABELS[a], "started": self.clock(), "at": self.clock() + self.countdown_s,
                                           "jobs": len(ended), "failed": [j.get("title") or j.get("id") for j in failed]}
                self.log(f"after jobs: every job ended — {LABELS[a]} in {int(self.countdown_s)} s")
                return "countdown"
            if self.clock() < cd["at"]:
                return None
            self.state["countdown"] = None
            self.state["seen"] = False
            self.state["batch"] = []
            if not self.state.get("permanent"):
                self.state["action"] = "none"
            return self._do(a, cd)

    def _do(self, a: str, cd: Dict[str, Any]) -> str:
        cmd = command(a, self.platform, self.which)
        note = f"{len(cd.get('failed') or [])} of {cd.get('jobs', 0)} job(s) failed: {', '.join(cd['failed'])}" if cd.get("failed") else ""
        if not cmd:
            self._record("unavailable", f"{LABELS[a]} is not available on this computer", a, note)
            return "unavailable"
        # every shutdown / sleep lock goes first: our own lock must never block our own power-off
        try:
            freed = self.release()
            if freed:
                self.log(f"after jobs: released {len(freed)} leftover shutdown lock process(es) before {LABELS[a]}")
        except Exception as e:  # noqa: BLE001
            self.log(f"after jobs: releasing the shutdown lock: {e}")
        try:
            r = self.run(cmd, capture_output=True, text=True, timeout=30)
            ok = getattr(r, "returncode", 1) == 0
            detail = ((getattr(r, "stderr", "") or getattr(r, "stdout", "") or "").strip())[:400]
        except Exception as e:  # noqa: BLE001
            ok, detail = False, str(e)[:400]
        self._record("done" if ok else "failed", detail or ("ok" if ok else "the command failed"), a, note, cmd)
        return a if ok else "failed"

    def _record(self, outcome: str, detail: str, action: str = "", note: str = "", cmd: Optional[List[str]] = None) -> None:
        last = {"at": self.clock(), "action": action or self.state.get("action"), "label": LABELS.get(action or self.state.get("action") or "none"),
                "outcome": outcome, "detail": detail, "note": note, "command": " ".join(cmd or [])}
        self.state["last"] = last
        d = _read()
        d["last"] = last
        hist = list(d.get("history") or [])
        hist.append(last)
        d["history"] = hist[-20:]
        _write(d)
        self.log(f"after jobs: {last['label']} → {outcome} {detail} {note}".strip())

    def start(self, every: float = 1.0) -> None:
        if self._timer:
            return

        def loop() -> None:
            while not self._stop.wait(every):
                try:
                    self.tick()
                except Exception as e:  # noqa: BLE001
                    self.log(f"after jobs: {e}")
        self._timer = threading.Thread(target=loop, name="khordegir-after-jobs", daemon=True)
        self._timer.start()

    def stop(self) -> None:
        self._stop.set()
