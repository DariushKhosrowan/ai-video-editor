"""`khordegir live <project>` — presenter teleprompter + studio stage kept in sync by ONE keypress.

    python3 -m khordegir live videos/english-convey-video1            # http://<LAN-IP>:8765
    python3 -m khordegir live videos/english-convey-video1 --port 9000

A tiny stdlib HTTP server (no extra deps) serves two pages and one shared "current beat":

* ``/stage``     — the studio stage for OBS (Browser Source, 1920×1080). Visuals ONLY, no script text.
                    Same renderer as the reel / OBS stage (``Stage.load`` + cinematic cross-transitions).
* ``/prompter``  — the presenter's own teleprompter: current beat's narration big (LTR for English decks),
                    the next beat's first line dimmed, beat N/total, chapter, elapsed timer, now/next
                    thumbnails, mirror toggle, font size ±. Works on a 2nd monitor or a phone on the same Wi-Fi.

* ``/studio``    — record inside the studio (no OBS): the stage full-size + the prompter + one big Record button.
                    Captures the stage (this tab, cropped to the stage, 1920×1080) + your microphone (+ optional
                    webcam picture-in-picture) with MediaRecorder, 3-2-1 countdown, R = start/stop, pause, mic meter,
                    device pickers; streams the .webm into ``<project>/recordings/`` (fallback: browser download) and
                    writes ``<take>.beats.json`` (when each beat advanced). ``khordegir finish <take>.webm`` → MP4.
                    Every studio feature lives in its menu bar (File · Create · Edit · Record · Export · View · Help)
                    and the Preferences dialog (saved in the browser and in ``<project>/studio-prefs.json``).

Sync: every page subscribes to ``/live/events`` (Server-Sent Events) and posts keys to ``/live/go``.
Pages opened in the same browser also relay over ``BroadcastChannel`` so they stay in lock-step even if
the server hiccups. Right / Space / PageDown / ↓ = next · Left / PageUp / ↑ / Backspace = back ·
B / . = blank stage (toggle) · Home / End = first / last beat.  Narration text is read from the
project (``video.yaml`` → same ``say`` that ``steps.json`` exports) and never modified.
"""
from __future__ import annotations

import hashlib
import json
import mimetypes
import os
import queue
import re
import socket
import subprocess
import tempfile
import sys
import threading
import time
import uuid
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
from urllib.parse import parse_qs, quote, unquote, urlparse

from . import branding, finish as finish_mod, music as music_lib, natural_look, provenance as prov, timeline_edits, voice_enhance, voice_file, watermark
from .prefs_store import PROJECT_KEYS, PrefsStore, atomic_write_json
from .project import PKG_DIR, load_project

LIVE_DIR = PKG_DIR / "live_ui"
MASTER_PROMPT = Path(__file__).resolve().parent.parent / "MASTER-PROMPT.md"

ACTIONS = ("next", "prev", "first", "last", "goto", "blank", "unblank", "reset_timer", "flag", "retake")
# "flag" / "retake" are recording cues (from a phone prompter, a clicker on the stage window …): they do not move the
# beat; they bump ``cue`` so the /studio page that is recording sets a flag / retakes the current beat.


class LiveState:
    """Thread-safe current-beat state shared by every stage/prompter client."""

    def __init__(self, total: int, project: str = ""):
        if total < 1:
            raise ValueError("project has no beats")
        self.total = int(total)
        self.beat = 1          # 1-based
        self.blank = False
        self.seq = 0
        self.cue = {"n": 0, "kind": ""}
        self.started_at = time.time()
        # the open project: every page that renders slides (the stage window, the desktop app's off-screen recording
        # stage, the studio) compares it with the beats it loaded and reloads them when the project was switched
        self.project = str(project or "")
        # Presenter Studio: the live switch (Camera panel / Alt+1…5) — every stage page applies it (presenter-layer.js)
        # (its own feed, /live/presenter/wait: a switch must never re-render the prompter or count as a beat event)
        self.presenter: Dict[str, Any] = {"seq": 0}
        self._presenter_cv = threading.Condition()
        self._lock = threading.Lock()
        self._subs: List[queue.Queue] = []

    def snapshot(self) -> Dict[str, Any]:
        return {"beat": self.beat, "total": self.total, "blank": self.blank, "seq": self.seq,
                "startedAt": self.started_at, "now": time.time(), "cue": dict(self.cue), "project": self.project}

    def apply(self, action: str, beat: Optional[int] = None) -> Dict[str, Any]:
        action = str(action or "").lower()
        if action not in ACTIONS:
            raise ValueError(f"unknown action: {action!r}")
        with self._lock:
            old = (self.beat, self.blank)
            if action == "next":
                self.beat = min(self.total, self.beat + 1)
                self.blank = False
            elif action == "prev":
                self.beat = max(1, self.beat - 1)
                self.blank = False
            elif action == "first":
                self.beat, self.blank = 1, False
            elif action == "last":
                self.beat, self.blank = self.total, False
            elif action == "goto":
                self.beat = max(1, min(self.total, int(beat or 1)))
                self.blank = False
            elif action == "blank":
                self.blank = not self.blank
            elif action == "unblank":
                self.blank = False
            elif action == "reset_timer":
                self.started_at = time.time()
            elif action in ("flag", "retake"):
                self.cue = {"n": self.cue["n"] + 1, "kind": action}
            changed = (self.beat, self.blank) != old or action in ("reset_timer", "flag", "retake")
            if changed:
                self.seq += 1
            snap = self.snapshot()
            subs = list(self._subs) if changed else []
        for q in subs:
            try:
                q.put_nowait(snap)
            except queue.Full:
                pass
        return snap

    def set_presenter(self, change: Dict[str, Any]) -> Dict[str, Any]:
        """Presenter Studio live switch: ``{spec: {look|layout|bg|pos|size}, enabled, view, params, plate, smart}`` (only the
        keys given change; ``smart`` = the Smart camera's latest move ``{seq, zoom, ease, reason}``). Published to every live page at once."""
        allowed = ("spec", "enabled", "view", "params", "plate", "autoFrame", "reset", "smart")
        with self._lock:
            cur = dict(self.presenter)
            for k in allowed:
                if k in change:
                    cur[k] = change[k]
            if change.get("reset"):
                cur.pop("spec", None)
            cur["seq"] = int(cur.get("seq") or 0) + 1
            cur.pop("reset", None)
            self.presenter = cur
        with self._presenter_cv:
            self._presenter_cv.notify_all()
        return dict(self.presenter)

    def wait_presenter(self, since: int, timeout: float = 20.0) -> Dict[str, Any]:
        """Long poll: the presenter state as soon as its seq is past ``since`` (or after ``timeout``)."""
        end = time.time() + max(0.0, timeout)
        with self._presenter_cv:
            while int(self.presenter.get("seq") or 0) <= since:
                left = end - time.time()
                if left <= 0:
                    break
                self._presenter_cv.wait(left)
            return dict(self.presenter)

    def publish(self) -> Dict[str, Any]:
        """Push the current state to every live page (e.g. after a project switch: it names the new project)."""
        with self._lock:
            snap = self.snapshot()
            subs = list(self._subs)
        for q in subs:
            try:
                q.put_nowait(snap)
            except queue.Full:
                pass
        return snap

    def subscribe(self) -> queue.Queue:
        q: queue.Queue = queue.Queue(maxsize=64)
        with self._lock:
            self._subs.append(q)
        return q

    def unsubscribe(self, q: queue.Queue) -> None:
        with self._lock:
            if q in self._subs:
                self._subs.remove(q)


def _url_for_file(uri: str, pdir: Path, extra: Dict[str, Path]) -> str:
    """Map a file:// URI produced by render._prepare_stage_slide to an http path this server serves."""
    p = Path(unquote(urlparse(uri).path))
    for root, prefix in ((pdir, "/project/"), (PKG_DIR, "/")):
        try:
            return prefix + quote(p.resolve().relative_to(root.resolve()).as_posix())
        except ValueError:
            continue
    # namespaced by the project: a stage page left over from another project must never get this project's file (or the
    # other way round) under the same running number
    key = f"{prov.project_id(pdir)}-{len(extra):04d}-{p.name}"
    extra[key] = p
    return "/file/" + quote(key)


def _rewrite_uris(obj: Any, pdir: Path, extra: Dict[str, Path]) -> Any:
    if isinstance(obj, str):
        return _url_for_file(obj, pdir, extra) if obj.startswith("file://") else obj
    if isinstance(obj, list):
        return [_rewrite_uris(v, pdir, extra) for v in obj]
    if isinstance(obj, dict):
        return {k: _rewrite_uris(v, pdir, extra) for k, v in obj.items()}
    return obj


def build_beats(proj: Dict[str, Any], extra: Optional[Dict[str, Path]] = None) -> List[Dict[str, Any]]:
    """One entry per slide: the narration for the prompter + a visuals-only stage payload."""
    from .render import _prepare_stage_slide

    pdir = Path(proj["dir"])
    extra = {} if extra is None else extra
    fmt = str(proj.get("format") or "16:9")
    slides = proj.get("slides") or []
    total = len(slides)
    beats = []
    chapter = ""
    for i, s in enumerate(slides, start=1):
        chapter = str(s.get("chapter_title") or chapter or "")
        payload = _prepare_stage_slide(s, fmt, fps=30)
        for k in ("say", "notes", "writer_note", "teleprompter", "captions", "_audio_path", "_srt_path"):
            payload.pop(k, None)
        payload["_totalSlides"] = total
        payload = {k: v for k, v in payload.items() if not (k.startswith("_") and k.endswith("_path"))}
        beats.append({
            "num": i,
            "say": str(s.get("say") or "").strip(),
            "act": s.get("act"),
            **({"lens": s["lens"]} if isinstance(s.get("lens"), bool) else {}),   # force the prompter's lens cue on / off
            "chapter": chapter,
            "note": _writer_note(s),
            "template": s.get("template"),
            "slide": _rewrite_uris(payload, pdir, extra),
        })
    return beats


def _writer_note(s: dict) -> str:
    """The beat's private note for the prompter: `writer_note` plus any production words the stage hides
    from on-screen labels (hook, cold open, 00:00 …). Never sent to the stage."""
    from .lint import internal_label_parts
    parts = [str(s.get("writer_note") or "").strip()]
    for k in ("eyebrow", "kicker", "badge", "tag", "chapter_title"):
        v = s.get(k)
        if isinstance(v, str):
            parts += internal_label_parts(v)
    out: list = []
    for p in parts:
        if p and p not in out:
            out.append(p)
    return " · ".join(out)


def lan_ip() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))  # no packet is sent; picks the outbound interface
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


PREFS_FILE = "studio-prefs.json"
# Studio menu tools: id -> (label, khordegir CLI args; {p} = project dir, {r} = recording path)
TOOLS: Dict[str, List[str]] = {
    "lint": ["lint", "{p}"],
    "images": ["images", "{p}"],
    "stills": ["stills", "{p}"],
    "build": ["build", "{p}"],
    "cues": ["reel", "{p}", "--cues-only"],
    "golden": ["golden", "{p}", "--no-browser"],
    "finish": ["finish", "{r}"],
    "finish_rerender": ["finish", "{r}", "--rerender"],
    "voice": ["enhance-voice", "{r}"],  # Podcast voice on a take: <take>-voice.<ext>, video copied
    "voice_preview": ["enhance-voice", "{r}", "--preview", "15"],  # 15 s A/B: .voice-before/-after.wav, -ab.mp3, -ab.png
    "music": ["music", "{r}"],  # Background music on a finished take (or the raw take): <video>-music.mp4, picture copied
    "generate": ["generate", "{p}"],  # pictures (Commons / URL / AI), licences, voice guide, lint, stills — resumable per beat
    "shorts": ["shorts", "{p}"],  # 9:16 Shorts from metadata.json's beat ranges — resumable per clip
}
TOOL_LABELS = {"lint": "Lint deck", "images": "Images report", "stills": "Contact sheet + slides PDF", "build": "Build slide clips",
               "cues": "Sound-cue sheet", "golden": "Reproducibility check", "voice": "Podcast voice", "voice_preview": "Podcast voice A/B preview",
               "music": "Background music", "generate": "Generate pictures, licences, voice guide + check", "shorts": "Shorts (9:16)",
               "finish": "Finish → MP4", "finish_rerender": "Finish → MP4 (slides re-rendered crisp)"}
VOICE_OUT = re.compile(r"-(voice|music)\.(webm|mp4|mov|mkv)$")


def music_source(f: Path) -> Path:
    """What "Add music" works on for a recording: its finished MP4 when there is one, else the take itself."""
    if f.name.endswith(".session.json"):
        base = f.name[: -len(".session.json")]
        for n in (f"{base}-final.mp4", f"{base}-crisp-final.mp4"):
            if (f.parent / n).is_file():
                return f.parent / n
        raise ValueError("finish the session to MP4 first (Export → Finish session), then add music")
    done = f.with_name(f.stem + "-final.mp4") if f.suffix.lower() == ".mp4" else f.with_suffix(".mp4")
    return done if done.is_file() else f


RESUMABLE = {"finish", "build", "render", "stills", "enhance-voice", "shorts", "generate"}  # take --resume/--restart/--only (steps.py)


class StepFailedHint(RuntimeError):
    def __init__(self, msg: str, hint: str = "") -> None:
        super().__init__(msg)
        self.hint = hint or "see the log for the reason; after a fix press Resume — finished steps are kept"


PREFLIGHT_HINT = ("YouTube pre-flight refused the finished file (see the ✗ line in the log). Resume re-checks the SAME "
                  "file, so fix the cause first, then press Resume")


def _mmss(s: float) -> str:
    s = int(round(s))
    return f"{s // 60}:{s % 60:02d}"


def take_length(rec: Path) -> float:
    """Seconds the finished video will run: the take (or the kept parts of a flagged session). 0 when unknown."""
    try:
        if finish_mod.is_session(rec):
            sess = json.loads(Path(rec).read_text(encoding="utf-8"))
            durs = {str(s.get("name")): s.get("duration") for s in sess.get("segments") or [] if isinstance(s, dict)}
            total = 0.0
            for p in finish_mod.session_plan(sess):
                ln = p["keep"] if p["keep"] is not None else durs.get(p["name"])
                if ln is None:
                    f = Path(rec).with_name(p["name"])
                    ln = finish_mod._duration(f) if f.is_file() else None
                if ln is None:
                    return 0.0
                total += float(ln) - (float(p.get("start") or 0) if p["keep"] is None else 0.0)  # a timeline clip to the part's end
            return total
        side = finish_mod.load_sidecar(Path(rec))
        if side.get("duration"):
            return float(side["duration"])
        return float(finish_mod._duration(Path(rec)) or 0.0)
    except Exception:
        return 0.0


def channel_max_seconds(tproj: Path) -> float:
    try:
        from . import channel as chn
        ch = chn.load(chn.find_root(tproj))
        return chn.upload_max_seconds(ch)
    except Exception:
        return 0.0


def say_terminal(msg: str, prefix: str = "[studio error]") -> None:
    """Print to the Studio's own terminal (stderr): request logging is quiet, so every error a dialog or a job shows
    is printed here too, each line prefixed (the desktop app forwards these lines to its terminal)."""
    try:
        for line in str(msg).rstrip().splitlines() or [""]:
            print(f"{prefix} {line}", file=sys.stderr, flush=True)
    except Exception:  # noqa: BLE001 — a closed terminal never breaks a request
        pass


def request_summary(path: str, body: Any) -> str:
    """What a request asked for, for an error report (Export: take, crisp, voice preset, music, logo, publish …)."""
    if not isinstance(body, dict):
        return "" if body is None else str(body)[:300]
    p = body.get("prefs") if isinstance(body.get("prefs"), dict) else {}
    out = []
    for k in ("recording", "crisp", "quality", "name", "voiceFile", "extras", "publish", "profile", "mode", "step", "chain", "tool"):
        if k in body and body[k] not in (None, "", []):
            out.append(f"{k}={json.dumps(body[k], ensure_ascii=False, default=str)[:200]}")
    if "voice" in p:
        out.append("voice=" + (f"{p.get('voicePreset') or 'on'} @ {p.get('voiceLufs')} LUFS · TP {p.get('voiceTruePeak')}" if p.get("voice") else "off"))
    if "music" in p:
        out.append("music=" + ((f"{p.get('musicTracks') or 'on'} @ auto ({p.get('musicStrength') or 'balanced'})" if music_lib.auto_from_prefs(p)
                                else f"{p.get('musicTracks') or 'on'} @ {p.get('musicLevel')} dB") if p.get("music") else "off"))
    if "logo" in p:
        out.append("logo=" + (f"{p.get('logoFile') or 'built-in'} {p.get('logoPos') or ''}".strip() if p.get("logo") else "off"))
    return " · ".join(out)


def error_text(e: BaseException, tb: bool = False) -> str:
    """``Type: message`` (+ the fix hint, + the traceback for an unexpected error) for a job log / an error reply."""
    from . import steps as stp
    ex = stp.explain(e)
    out = f"✗ {ex['reason']}\n  fix: {ex['hint']}\n"
    if tb:
        import traceback
        out = "".join(traceback.format_exception(type(e), e, e.__traceback__)) + out
    return out


# Heavy commands share the "export" lane (one at a time by default: recording stays smooth), YouTube uploads the
# "upload" lane (one at a time by default: one channel, one quota); everything else runs at once.
EXPORT_LANE_CMDS = {"finish", "render", "build", "golden", "reel", "stills", "shorts", "enhance-voice", "music"}
LANE_LABEL = {"export": "export", "upload": "YouTube upload"}


def lane_of(args: List[str]) -> str:
    cmd = (args or [""])[0]
    return "upload" if cmd == "publish" else "export" if cmd in EXPORT_LANE_CMDS else ""


class Lanes:
    """The export / upload queues: a job's step waits here for its lane. Order = the queue order (move to reorder);
    ``start now`` lets one job past the limit; ``parallel`` turns a lane's limit off. Thread-safe; never one global lock
    for every job — each lane has its own slots, and a job holds a slot only while its command runs."""

    def __init__(self) -> None:
        self.cv = threading.Condition()
        self.limit = {"export": 1, "upload": 1}
        self.parallel = {"export": False, "upload": False}
        self.queue: Dict[str, List[str]] = {"export": [], "upload": []}
        self.active: Dict[str, List[str]] = {"export": [], "upload": []}
        self.now: set = set()

    def _may(self, lane: str, jid: str) -> bool:
        if jid in self.now or self.parallel[lane]:
            return True
        free = self.limit[lane] - len([j for j in self.active[lane] if j not in self.now])
        waiting = [j for j in self.queue[lane] if j not in self.now]
        return free > 0 and jid in waiting[:free]

    def acquire(self, lane: str, jid: str, cancelled: Any = lambda: False, timeout: Optional[float] = None) -> bool:
        """Block until ``jid`` may run in ``lane``; False when ``cancelled()`` turned true (Stop / Cancel) first."""
        end = None if timeout is None else time.time() + timeout
        with self.cv:
            for other, q in self.queue.items():  # a place kept in another queue (its first step was skipped: kept)
                if other != lane and jid in q:
                    q.remove(jid)
            if jid not in self.queue[lane]:
                self.queue[lane].append(jid)
            try:
                while True:
                    if cancelled() or (end is not None and time.time() > end):
                        return False
                    if self._may(lane, jid):
                        self.active[lane].append(jid)
                        return True
                    self.cv.wait(0.25)
            finally:
                if jid in self.queue[lane]:
                    self.queue[lane].remove(jid)
                self.cv.notify_all()

    def enqueue(self, lane: str, jid: str) -> None:
        """Take a place in the queue now (when the job is started), so the queue order is the order jobs were started."""
        with self.cv:
            if lane in self.queue and jid not in self.queue[lane] and jid not in self.active[lane]:
                self.queue[lane].append(jid)

    def forget(self, jid: str) -> None:
        """The job ended: out of every queue and slot."""
        with self.cv:
            for lane in self.queue:
                if jid in self.queue[lane]:
                    self.queue[lane].remove(jid)
                if jid in self.active[lane]:
                    self.active[lane].remove(jid)
            self.now.discard(jid)
            self.cv.notify_all()

    def release(self, lane: str, jid: str) -> None:
        with self.cv:
            if jid in self.active[lane]:
                self.active[lane].remove(jid)
            self.now.discard(jid)
            self.cv.notify_all()

    def position(self, lane: str, jid: str) -> int:
        """1 = next; 0 = not waiting."""
        with self.cv:
            q = self.queue.get(lane) or []
            return q.index(jid) + 1 if jid in q else 0

    def where(self, jid: str) -> tuple:
        """(lane, place) of a waiting job, ("", 0) when it waits nowhere."""
        with self.cv:
            for lane, q in self.queue.items():
                if jid in q:
                    return lane, q.index(jid) + 1
        return "", 0

    def move(self, jid: str, to: int) -> bool:
        """Put a waiting job at place ``to`` (1 = next) of its queue."""
        with self.cv:
            for q in self.queue.values():
                if jid in q:
                    q.remove(jid)
                    q.insert(max(0, min(len(q), int(to) - 1)), jid)
                    self.cv.notify_all()
                    return True
        return False

    def start_now(self, jid: str) -> None:
        with self.cv:
            self.now.add(jid)
            self.cv.notify_all()

    def configure(self, lane: str, parallel: Optional[bool] = None, limit: Optional[int] = None) -> None:
        if lane not in self.limit:
            raise ValueError(f"unknown queue {lane!r} (export | upload)")
        with self.cv:
            if parallel is not None:
                self.parallel[lane] = bool(parallel)
            if limit is not None:
                self.limit[lane] = max(1, min(8, int(limit)))
            self.cv.notify_all()

    def settings(self) -> Dict[str, Any]:
        return {lane: {"parallel": self.parallel[lane], "limit": self.limit[lane], "waiting": list(self.queue[lane]),
                       "active": list(self.active[lane])} for lane in self.limit}


class Jobs:
    """Background `python -m khordegir …` runs started from the studio menus (lint, stills/PDF, finish …)."""

    def __init__(self) -> None:
        self.jobs: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()
        self.inproc: Dict[str, Any] = {}  # job id -> callable(mode) that starts it again (setup runs in the Studio itself)
        # while a take is recording, export/upload commands run at a lower CPU priority (nice) so the recorder and the
        # Studio page stay smooth; an unprivileged process can not raise it back, so a job keeps it until it ends
        self.low_priority = False
        self._procs: Dict[str, Any] = {}  # job id -> the Popen of the command it runs now (Stop, renice)
        self.lanes = Lanes()  # the export / upload queues (several projects' jobs at once, each with its own id)
        # YouTube uploads are handed to the background uploader (upload_worker.py): a detached process with its own
        # queue on disk, so closing / restarting / updating the Studio never ends an upload. KHORDEGIR_UPLOAD_WORKER=0:
        # the old way (the upload runs as a child of the Studio, guarded by the quit guard like an export).
        self.detach_uploads = os.environ.get("KHORDEGIR_UPLOAD_WORKER", "1") != "0"
        # Export… chains: every step but the upload is handed to the background exporter (export_worker.py), the same
        # way, so closing / restarting / updating the Studio never ends an export either. KHORDEGIR_EXPORT_WORKER=0:
        # the export runs as a child of the Studio (guarded by the quit guard).
        self.detach_exports = os.environ.get("KHORDEGIR_EXPORT_WORKER", "1") != "0"

    def attach(self, jid: str, title: str, restart: Any) -> Any:
        """A steps.Job that runs inside the Studio process (setup): returns its ``progress`` callback, which keeps the
        job dict the job panel polls (/live/run/<id>) current — steps, %, ETA, the log, done/failed."""
        job: Dict[str, Any] = {"id": jid, "args": [], "status": "running", "output": "", "code": None, "started": time.time(),
                               "step": 1, "steps": 1, "label": title, "results": [], "chain": [{"label": title, "status": "running"}],
                               "inner": None, "progress": None, "title": title, "spec": {"inproc": True}}
        with self._lock:
            self.jobs[jid] = job
        self.inproc[jid] = restart

        def on(ev: Dict[str, Any]) -> None:
            if ev.get("snapshot"):
                job["inner"] = dict(ev["snapshot"], chain=1)
            if ev.get("ev") == "progress":
                job["progress"] = ev
            elif ev.get("ev") == "step" and ev.get("status") in ("done", "failed"):
                job["progress"] = None
                if ev.get("status") == "failed":
                    job["output"] = (job["output"] + f"✗ {ev.get('label')}: {ev.get('error')}\n  fix: {ev.get('hint')}\n")[-60000:]
            if ev.get("ev") == "end":
                job["status"] = "done" if ev.get("status") == "done" else "failed"
                job["code"] = 0 if job["status"] == "done" else 1
                job["chain"][0]["status"] = job["status"]
                job["finished"] = time.time()
        return on

    def start(self, args: List[str], cwd: Path) -> str:
        jid = uuid.uuid4().hex[:10]
        job: Dict[str, Any] = {"id": jid, "args": args, "status": "running", "output": "", "code": None, "started": time.time()}
        with self._lock:
            self.jobs[jid] = job

        def run() -> None:
            try:
                p = subprocess.Popen([sys.executable, "-m", "khordegir", *args], cwd=str(cwd), stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
                assert p.stdout is not None
                for line in p.stdout:
                    job["output"] = (job["output"] + line)[-20000:]
                job["code"] = p.wait()
                job["status"] = "done" if job["code"] == 0 else "failed"
            except Exception as e:  # noqa: BLE001 — the reason always reaches the log
                job["output"] += "\n" + error_text(e, tb=not isinstance(e, OSError))
                job["status"] = "failed"
                say_terminal(f"job {jid} ({' '.join(args[:1])}) failed:\n" + error_text(e, tb=True))

        threading.Thread(target=run, daemon=True).start()
        return jid

    @staticmethod
    def chain_id(steps: List[Dict[str, Any]]) -> str:
        import hashlib
        return "studio-" + hashlib.sha1(json.dumps([s["args"] for s in steps], sort_keys=True).encode()).hexdigest()[:12]

    def start_chain(self, steps: List[Dict[str, Any]], cwd: Path, extra: Optional[Dict[str, Any]] = None,
                    mode: str = "resume", only: Optional[Dict[str, Any]] = None, title: str = "",
                    keep_done: bool = False, reattach: bool = False) -> str:
        """One RESUMABLE job that runs several ``python -m khordegir …`` steps in order (Export…: finish, then the
        extras). It is a steps.Job (manifest + registry entry), so it survives a Studio restart and a press of Resume
        continues at the failed step: finished chain steps are kept, and each khordegir command keeps its own
        finished steps (``--resume``). A step with ``required`` stops the chain when it fails; the others are reported
        and the chain goes on. ``mode``: resume (default) | restart. ``only``: {"chain": i, "step": name} reruns that
        one inner step. Live progress (inner step list, %, ETA, speed) comes from the ``@@kh`` lines of each command."""
        from . import steps as stp
        jid = self.chain_id(steps)
        old = self.jobs.get(jid)
        if old and old.get("status") == "running":
            return jid  # the job lock: the same job never runs twice
        out = str(((extra or {}).get("export") or {}).get("out") or "")
        for other in list(self.jobs.values()):  # one writer per output file (another project / settings, same MP4)
            if other.get("status") == "running" and other["id"] != jid and out and str((other.get("export") or {}).get("out") or "") == out:
                raise ValueError(f"{Path(out).name} is being written by another running job ({other.get('title')}) — wait for it, "
                                 "stop it, or choose another file name")
        job: Dict[str, Any] = {"id": jid, "args": [s["args"] for s in steps], "status": "running", "output": "", "code": None,
                               "started": time.time(), "step": 0, "steps": len(steps), "label": "", "results": [],
                               "chain": [{"label": s["label"], "status": "pending"} for s in steps], "inner": None,
                               "progress": None, "title": title or (steps[0]["label"] if steps else "job"),
                               "spec": {"steps": steps, "cwd": str(cwd), "extra": extra or {}, "title": title}, **(extra or {})}
        if reattach:  # a Studio start picking up an upload the background uploader ran meanwhile (reattach_uploads)
            job["reattach"] = True
        with self._lock:
            self.jobs[jid] = job

        def add_out(text: str) -> None:
            job["output"] = (job["output"] + text)[-60000:]

        inner_failed: Dict[int, Dict[str, Any]] = {}  # chain step -> the last "step failed" event its command printed

        def run_cmd(i: int, st: Dict[str, Any], args: List[str]) -> int:
            env = dict(os.environ, KHORDEGIR_PROGRESS="1", PYTHONUNBUFFERED="1")
            if job.get("stopping"):  # Stop / Pause was pressed between two commands
                return STOPPED_CODE
            if self.detach_uploads and lane_of(args) == "upload":
                return self._run_in_worker(job, jid, i, args, add_out, fresh=mode == "restart")
            if self._exports_detached(job, args):
                return self._run_in_worker(job, jid, i, args, add_out, fresh=mode == "restart", export=True,
                                           only=bool(only and only.get("chain") == i))
            # its own process group: Stop (and the Studio quitting) ends the command AND its ffmpeg / Chromium children.
            # Every export / render command starts below the Studio's priority (perf.py: nice + ionice on Linux, a lower
            # priority class on Windows), so the window stays smooth however hard the export works
            prefix: List[str] = []
            prio_kw: Dict[str, Any] = {}
            want_nice = 0
            if lane_of(args) != "upload":
                try:
                    from . import perf as _perf
                    dec = _perf.current()
                    want_nice = int(dec.get("nice") or 0)
                    prefix = _perf.runnable_prefix(_perf.priority_prefix(want_nice, dec.get("ionice"))) if os.name == "posix" else []
                    prio_kw = _perf.popen_priority_kwargs(want_nice) if os.name != "posix" else {}
                    if os.name == "posix" and not prefix:  # no usable `nice` here: it runs at the Studio's priority
                        want_nice = 0
                    job["perf"] = _perf.brief(dec)
                except Exception:  # noqa: BLE001 — never stop an export over its priority
                    prefix, prio_kw = [], {}
            p = subprocess.Popen(prefix + [sys.executable, "-m", "khordegir", *args], cwd=str(cwd), stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", env=env,
                                 start_new_session=os.name == "posix", **prio_kw)
            if want_nice:
                job["nice"] = want_nice
            job["pid"] = p.pid
            self._procs[jid] = p  # not in the job dict: that one is sent as JSON
            if job.get("stopping"):  # Stop came while it was starting
                _terminate(p)
            # while a take records, and always for a YouTube upload (network-bound: it never needs the CPU first)
            if (self.low_priority or lane_of(args) == "upload") and not (prefix and want_nice >= LOW_NICE):
                # (a command started through `nice -n` is low already: renicing it now could race the relative
                # `nice` and push it to 19)
                _renice(p.pid, LOW_NICE)
                job["nice"] = LOW_NICE
            inner_failed.pop(i, None)
            assert p.stdout is not None
            for line in p.stdout:
                ev = stp.parse_line(line)
                if ev is None:
                    add_out(line)
                    continue
                if ev.get("snapshot"):
                    job["inner"] = dict(ev["snapshot"], chain=i)
                if ev.get("ev") == "progress":
                    job["progress"] = ev
                    inn = job.get("inner") or {}
                    for s2 in inn.get("steps") or []:
                        if s2["name"] == ev.get("step"):
                            s2["pct"], s2["note"] = ev.get("pct"), ev.get("note")
                elif ev.get("ev") == "step" and ev.get("status") in ("done", "failed"):
                    job["progress"] = None
                    if ev.get("status") == "failed":
                        inner_failed[i] = ev
            code = p.wait()
            self._procs.pop(jid, None)
            return STOPPED_CODE if job.get("stopping") else code

        chain_job = stp.Job(jid, stp.config_dir() / "studio-jobs", kind="studio", title=job["title"], log=add_out,
                            meta={"studio": True, "spec": {"steps": steps, "cwd": str(cwd), "extra": extra or {}, "title": title}})
        for i, st in enumerate(steps, start=1):
            def fn(ctx, i=i, st=st):
                if job.get("stopping"):  # stopped: the steps after it wait for Resume too
                    raise StepFailedHint(f"{st['label']}: not started — the job was stopped", STOPPED_HINT)
                job["step"], job["label"] = i, st["label"]
                job["inner"], job["progress"] = None, None
                self._wait_for_power(job, i, st, add_out)
                lane = lane_of(st["args"])
                if lane == "upload" and self.detach_uploads:
                    lane = ""  # the background uploader keeps its own queue (one at a time, or "Upload simultaneously")
                elif lane and self._exports_detached(job, st["args"]):
                    lane = ""  # the background exporter keeps its own queue (the export limit / "Export simultaneously")
                if lane:  # wait for its turn in the export / upload queue (Start now skips it)
                    job["chain"][i - 1]["status"] = "queued"
                    job["waiting"] = {"lane": lane, "since": time.time()}
                    try:
                        ok = self.lanes.acquire(lane, jid, lambda: bool(job.get("stopping")))
                    finally:
                        job.pop("waiting", None)
                    if not ok:
                        job["chain"][i - 1]["status"] = "pending"
                        add_out(f"\n■ {'cancelled' if job.get('cancelled') else 'stopped'} while queued: {st['label']} — press Resume to queue it again\n")
                        raise StepFailedHint(f"{st['label']}: stopped while queued", STOPPED_HINT)
                job["chain"][i - 1]["status"] = "running"
                try:
                    return run_step(ctx, i, st)
                finally:
                    if lane:
                        self.lanes.release(lane, jid)

            def run_step(ctx, i, st):
                args = list(st["args"])
                if st["args"] and st["args"][0] in RESUMABLE:
                    args += ["--restart"] if mode == "restart" else ["--resume"]
                    if only and only.get("chain") == i and only.get("step"):
                        args += ["--only", str(only["step"])]
                code = 1
                try:
                    code = run_cmd(i, st, args)
                except OSError as e:  # python itself could not be started
                    add_out("\n" + error_text(e))
                fev = inner_failed.pop(i, None)
                if code != 0 and fev and str(fev.get("error") or "") not in job["output"][-8000:]:
                    # the command reported its failed step only as a progress event: put the reason in the log too
                    add_out(f"\n✗ {fev.get('label') or fev.get('step')}: {fev.get('error')}\n  fix: {fev.get('hint')}\n")
                job["results"].append({"label": st["label"], "code": code})
                job["chain"][i - 1]["status"] = "done" if code == 0 else "failed"
                if code == DETACHED_CODE:
                    raise StepFailedHint(f"{st['label']}: continues in the background uploader", DETACHED_HINT)
                if code == PAUSED_CHAIN_CODE or (code == STOPPED_CODE and job.get("pause_req")):
                    job["chain"][i - 1]["status"] = "paused"
                    job["paused"] = True
                    add_out(f"\n⏸ paused at: {st['label']} — press Resume to continue from here (nothing finished is redone)\n")
                    raise StepFailedHint(f"{st['label']}: paused by you", PAUSED_HINT)
                if code == STOPPED_CODE:
                    add_out(f"\n■ stopped by you at: {st['label']} — press Resume to continue from this step (nothing finished is redone)\n")
                    raise StepFailedHint(f"{st['label']}: stopped by you", STOPPED_HINT)
                if code != 0:
                    if st.get("required"):
                        add_out("\n✗ stopped: this step is needed for the rest — press Resume to continue from the failed step\n")
                    hint = PREFLIGHT_HINT if st["args"][:1] == ["publish"] and "pre-flight failed" in job["output"][-4000:] else ""
                    raise StepFailedHint(f"{st['label']} exited with code {code}", hint)
                return {"code": code}
            chain_job.add(stp.Step(f"c{i}", fn, label=st["label"], deps=[f"c{i - 1}"] if i > 1 else [],
                                   options={"args": st["args"]}, required=bool(st.get("required")), retries=0))

        def run() -> None:
            failed = False
            try:
                if only:
                    chain_job.run(only=f"c{int(only.get('chain') or 1)}")
                else:
                    chain_job.run(resume=mode != "restart", force=[] if keep_done else [f"c{i}" for i, st in enumerate(steps, 1)
                                                                                          if st["args"] and st["args"][0] in RESUMABLE])
            except stp.StepFailed as e:
                failed = True
                if e.reason not in job["output"]:  # failed before a step ran (e.g. Retry step: an input is gone)
                    add_out(f"\n✗ {e.reason}\n" + (f"  fix: {e.hint}\n" if e.hint else ""))
            except stp.JobLocked as e:
                add_out(f"\n✗ {e}\n")
                failed = True
            except Exception as e:  # noqa: BLE001 — unexpected: type, message, hint AND the traceback
                add_out("\n" + error_text(e, tb=True))
                failed = True
            try:
                self._after_chain(job, chain_job, steps)
            except Exception as e:  # noqa: BLE001
                add_out("\n" + error_text(e, tb=True))
                failed = True
            if failed and not job["output"].strip():
                add_out("✗ the job stopped before any step started and gave no reason — press Resume, or Start over; "
                        "if it stops again, run the same export from a terminal: python3 -m khordegir " + " ".join(steps[0]["args"][:2]) + "\n")
            if failed:
                last = [x for x in job["output"].strip().splitlines() if x.strip().startswith("✗")]
                say_terminal(f"job {jid} ({job['title']}) failed: " + (last[-1].strip() if last else "see its log")
                             + "\n  command: python3 -m khordegir " + " ".join(steps[min(max(job.get('step') or 1, 1), len(steps)) - 1]["args"] if steps else [])
                             + "\n  log (last lines):\n" + "\n".join("    " + x for x in job["output"].rstrip().splitlines()[-30:]))
            self.lanes.forget(jid)
            job["code"] = 1 if failed else 0
            if job.get("stopping"):
                job["stopped"] = True
            job.pop("stopping", None)
            job.pop("detaching", None)
            job.pop("detached", None)
            self._procs.pop(jid, None)
            paused = failed and bool(job.get("paused") or job.get("pause_req"))
            job.pop("pause_req", None)
            job["status"] = "paused" if paused else "failed" if failed else "done"
            if paused:
                job["stopped"] = False
            job["finished"] = time.time()

        first = lane_of(steps[0]["args"]) if steps and not only else ""
        if first == "upload" and self.detach_uploads:
            first = ""
        elif first and self._exports_detached(job, steps[0]["args"]):
            first = ""
        if first:
            self.lanes.enqueue(first, jid)  # its queue place is the order it was started in
        threading.Thread(target=run, daemon=True).start()
        return jid

    # ---- Stop (the quit guard's "Stop the job and quit", the Studio quitting): the job stays resumable
    def stop(self, jid: str, wait: float = 0.0) -> bool:
        """Stop a running chain job cleanly: SIGTERM to its command's process group (ffmpeg, Chromium …), SIGKILL 5 s
        later if it is still there. The step it was in is marked failed, so Resume continues from it (each command
        keeps its own finished steps). ``wait``: seconds to wait for the job to end. False when it was not running."""
        job = self.jobs.get(jid)
        if not job or job.get("status") != "running":
            return False
        if not (job.get("spec") or {}).get("steps"):
            raise ValueError("this job cannot be stopped from the Studio (it is not an export / finish / upload job)")
        job["stopping"] = True
        p = self._procs.get(jid)
        if p is not None:
            _terminate(p)
        end = time.time() + max(0.0, wait)
        while job.get("status") == "running" and time.time() < end:
            time.sleep(0.05)
        return True

    # ---- Pause / Resume (Jobs window, tray, Studio job panel): stops at a safe point, continues any time later
    def pause(self, jid: str, wait: float = 0.0) -> bool:
        """Pause a running chain job. Its step in a background worker stops at the next safe point (a finished step,
        a rendered beat, an uploaded chunk — pausectl.py) and its job stays ``paused`` in the worker's queue on disk,
        so it survives closing the Studio, an app restart, an update and a reboot. A step that runs inside the Studio
        (no background worker) is stopped cleanly; Resume redoes only that step. A job still waiting for its queue
        turn is paused before it starts."""
        job = self.jobs.get(jid)
        if not job or job.get("status") != "running":
            return False
        if not (job.get("spec") or {}).get("steps"):
            raise ValueError("this job cannot be paused (it is not an export / finish / upload job)")
        job["pause_req"] = True
        det = job.get("detached") or {}
        wid = (job.get("worker") or {}).get("id") or det.get("worker")
        if wid:
            from . import upload_worker as uw
            from . import export_worker as ew
            (ew.Q if det.get("kind") == "export" else uw.Q).pause(wid)
        job["stopping"] = True
        if not wid:
            p = self._procs.get(jid)
            if p is not None:
                _terminate(p)
        end = time.time() + max(0.0, wait)
        while job.get("status") == "running" and time.time() < end:
            time.sleep(0.05)
        return True

    def _worker_jobs_of(self, jid: str) -> List[Any]:
        from . import upload_worker as uw
        from . import export_worker as ew
        out = []
        for q in (ew.Q, uw.Q):
            for wj in q.list_jobs():
                if (wj.get("meta") or {}).get("chain") == jid or wj["id"] == jid:
                    out.append((q, wj))
        return out

    def resume_paused(self, jid: str) -> str:
        """Resume a paused job: its background job(s) are queued again and the chain continues from its checkpoint."""
        for q, wj in self._worker_jobs_of(jid):
            if wj.get("state") == "paused":
                q.resume(wj["id"])
                q.ensure_worker()
        job = self.jobs.get(jid)
        if job and job.get("status") == "running":
            return jid
        spec = (job or {}).get("spec") or {}
        if not spec.get("steps"):
            wjs = self._worker_jobs_of(jid)
            spec = next((((wj.get("meta") or {}).get("spec") or {}) for _q, wj in wjs if (wj.get("meta") or {}).get("spec")), {})
        if not spec.get("steps"):
            return jid  # a worker job no chain follows: the worker alone continues it
        return self.start_chain(spec["steps"], Path(spec.get("cwd") or PKG_DIR.parent), spec.get("extra"), mode="resume",
                                title=spec.get("title", ""), keep_done=True)

    def pause_all(self) -> List[str]:
        """Pause every running / queued export and upload (chains and the background workers' own jobs)."""
        from . import upload_worker as uw
        from . import export_worker as ew
        ids = []
        for j in list(self.jobs.values()):
            if j.get("status") == "running" and (j.get("spec") or {}).get("steps") and self.pause(j["id"]):
                ids.append(j["id"])
        for q in (ew.Q, uw.Q):
            ids += q.pause_all()
        return ids

    def resume_all(self) -> List[str]:
        """Resume every paused job."""
        from . import upload_worker as uw
        from . import export_worker as ew
        ids = []
        chains = set()
        for q in (ew.Q, uw.Q):
            for wj in q.list_jobs():
                if wj.get("state") == "paused":
                    cid = (wj.get("meta") or {}).get("chain")
                    if cid and (wj.get("meta") or {}).get("spec"):
                        chains.add(cid)
                    else:
                        q.resume(wj["id"])
                        q.ensure_worker()
                        ids.append(wj["id"])
        for j in list(self.jobs.values()):
            if j.get("status") == "paused":
                chains.add(j["id"])
        for cid in chains:
            try:
                ids.append(self.resume_paused(cid))
            except Exception as e:  # noqa: BLE001 — one job that cannot resume never blocks the others
                say_terminal(f"could not resume {cid}: {e}")
        return ids

    def stop_all(self, wait: float = 6.0) -> List[str]:
        """Stop every running chain job (the Studio is quitting): each stays resumable."""
        ids = [j["id"] for j in list(self.jobs.values()) if j.get("status") == "running" and (j.get("spec") or {}).get("steps")]
        for jid in ids:
            if self.jobs[jid].get("detached"):
                # an upload in the background uploader goes on without the Studio; the next Studio re-attaches
                self.jobs[jid]["detaching"] = True
            self.stop(jid)
        end = time.time() + wait
        while any(self.jobs[j].get("status") == "running" for j in ids) and time.time() < end:
            time.sleep(0.05)
        return ids

    # ---- Export when plugged in (plugged.py): on battery the export waits for the charger
    @staticmethod
    def _wants_power(job: Dict[str, Any], i: int) -> bool:
        """Chain step ``i`` waits for the charger on battery: only the FIRST step of an export chain chosen with Export
        when plugged in (a chain that has started keeps going when the charger is pulled out)."""
        return i == 1 and bool((job.get("export") or {}).get("whenPlugged"))

    def _wait_for_power(self, job: Dict[str, Any], i: int, st: Dict[str, Any], add_out: Callable[[str], None]) -> None:
        """An export that runs INSIDE the Studio (``KHORDEGIR_EXPORT_WORKER=0``) waits here for the charger — the
        background exporter waits in its own queue instead (on disk: it survives a restart; this one does not)."""
        if not self._wants_power(job, i) or self._exports_detached(job, st["args"]) or job.get("powerOverride"):
            return
        from . import plugged
        if not plugged.on_battery():
            return
        job["waitingPower"] = {"since": time.time()}
        add_out("🔌 on battery — waiting for the charger: the export starts by itself once the computer is plugged in "
                "(Start now anyway starts it at once)\n")
        try:
            while not job.get("stopping") and not job.get("powerOverride") and plugged.on_battery():
                time.sleep(plugged.poll_s())
        finally:
            job.pop("waitingPower", None)
        if job.get("stopping"):
            raise StepFailedHint(f"{st['label']}: cancelled while waiting for power", STOPPED_HINT)
        add_out("🔌 " + ("started now anyway (on battery)" if job.get("powerOverride") else "plugged in — starting") + "\n")

    def start_now_power(self, jid: str) -> bool:
        """Start now anyway: an export waiting for the charger starts at once (on battery). False: it was not waiting."""
        from . import export_worker as ew
        hit = False
        job = self.jobs.get(jid)
        if job and job.get("waitingPower"):
            job["powerOverride"] = True
            hit = True
        for q, wj in self._worker_jobs_of(jid):
            if wj.get("state") == ew.WAITING:
                q.start_now(wj["id"])
                q.ensure_worker()
                hit = True
        return hit

    def power_changed(self, on_battery: Optional[bool]) -> List[str]:
        """The desktop app (or the page) says the charger was connected: start every export waiting for it now (the
        worker would see it within a few seconds anyway)."""
        if on_battery:
            return []
        from . import export_worker as ew
        ids = ew.release_waiting()
        if ids:
            ew.ensure_worker()
        return ids

    # ---- the background uploader (upload_worker.py)
    def _exports_detached(self, job: Dict[str, Any], args: List[str]) -> bool:
        """This step of an Export… chain runs in the background exporter (not an upload; not a Studio-only job)."""
        return bool(self.detach_exports and job.get("export") and args and lane_of(args) != "upload")

    def _run_in_worker(self, job: Dict[str, Any], jid: str, i: int, args: List[str], add_out: Callable[[str], None],
                       fresh: bool = False, export: bool = False, only: bool = False) -> int:
        """Run a chain step in a background worker — the uploader for ``publish``, the exporter (``export``) for the
        other steps of an Export… chain — and mirror it here (steps, %, ETA, log) until it ends. The Studio quitting
        leaves it running (DETACHED_CODE); Stop / Cancel in the Studio cancels it there."""
        from . import upload_worker as uw
        from . import export_worker as ew
        key = f"{jid}:c{i}"
        spec = job.get("spec") or {}
        if export:
            w = ew.Q
            wj = ew.queue_step(jid, i, spec, args=args, fresh=fresh, retry_ended=not job.get("reattach"), only=only,
                               wait_power=self._wants_power(job, i))
            where = "background exporter"
        else:
            w = uw.Q
            wj = uw.enqueue(key, args, title=job.get("title") or "YouTube upload", env=uw.job_env(args), fresh=fresh,
                            retry_ended=not job.get("reattach"),
                            meta={"chain": jid, "step": i, "spec": spec, "project": (job.get("export") or {}).get("projectName", ""),
                                  "label": (spec.get("steps") or [{}] * i)[i - 1].get("label", "")})
            where = "background uploader"
        wid = wj["id"]
        job["detached"] = {"worker": wid, "kind": w.noun}
        if wj.get("state") in uw.ACTIVE + (ew.WAITING,):
            w.ensure_worker()
            add_out(f"↗ handed to the {where} ({wid}): it keeps going when the Studio is closed, restarted or "
                    "updated — reopening the Studio shows it again\n")
        off, last_check = 0, time.time()
        try:
            while True:
                text, off = w.read_log(wid, off)
                if text:
                    add_out(text)
                wj = w.get(wid) or wj
                job["worker"] = {"id": wid, "state": wj.get("state"), "attempts": wj.get("attempts"),
                                 "error": wj.get("error") or "", "next_try": wj.get("next_try"),
                                 "position": w.position(wid) if wj.get("state") == "queued" else 0}
                if wj.get("snapshot"):
                    job["inner"] = dict(wj["snapshot"], chain=i)
                if wj.get("progress"):
                    job["progress"] = wj["progress"]
                st = wj.get("state")
                if st == "paused":
                    text, off = w.read_log(wid, off)
                    if text:
                        add_out(text)
                    job["paused"] = True
                    return PAUSED_CHAIN_CODE
                if st in uw.ENDED:
                    text, off = w.read_log(wid, off)
                    if text:
                        add_out(text)
                    w.ack(wid)
                    if st == "done":
                        return 0
                    if st == "cancelled":
                        return STOPPED_CODE
                    add_out(f"\n✗ {wj.get('error') or 'the ' + w.noun + ' failed'}\n")
                    return 1
                if job.get("stopping") and job.get("pause_req"):  # Pause: the worker stops it at a safe point
                    if not wj.get("pausing") and st in uw.ACTIVE + (ew.WAITING,) and not w.pause_flag(wid).exists():
                        w.pause(wid)
                elif job.get("stopping"):
                    if job.get("detaching"):
                        add_out(f"\n↗ the Studio is closing — the {w.noun} goes on in the {where}\n")
                        return DETACHED_CODE
                    w.cancel(wid)
                    end = time.time() + 15
                    while (w.get(wid) or {}).get("state") in uw.ACTIVE + (ew.WAITING,) and time.time() < end:
                        time.sleep(0.1)
                    return STOPPED_CODE
                if time.time() - last_check > 5:  # the worker died (killed, reboot): start another, it resumes
                    last_check = time.time()
                    if not w.worker_info().get("alive"):
                        w.ensure_worker()
                time.sleep(0.4)
        finally:
            if not job.get("detaching"):
                job.pop("detached", None)

    def reattach_uploads(self) -> List[str]:
        """Studio start: every export chain whose export step (background exporter) or upload (background uploader) a
        worker still runs (or finished while no Studio was open) is picked up again as a job of the job panel — finished chain steps are kept, so it only follows the
        upload. Returns the chain ids."""
        from . import upload_worker as uw
        from . import export_worker as ew
        out: List[str] = []
        jobs: List[Dict[str, Any]] = []
        for on, q in ((self.detach_exports, ew.Q), (self.detach_uploads, uw.Q)):
            if not on:
                continue
            qj = q.list_jobs()
            if any(j.get("state") in uw.ACTIVE + (ew.WAITING,) for j in qj):
                q.ensure_worker()  # a job waiting for power needs it too: the worker starts it when the charger is in
            jobs += qj
        for wj in jobs:
            meta = wj.get("meta") or {}
            cid, spec = meta.get("chain"), meta.get("spec") or {}
            if not cid or not spec.get("steps") or (wj.get("state") in uw.ENDED and wj.get("acked")):
                continue
            cur = self.jobs.get(cid)
            if (cur and cur.get("status") == "running") or cid in out:
                continue
            try:
                self.start_chain(spec["steps"], Path(spec.get("cwd") or PKG_DIR.parent), spec.get("extra"), mode="resume",
                                 title=spec.get("title", ""), keep_done=True, reattach=True)
                out.append(cid)
            except Exception as e:  # noqa: BLE001 — one bad record never blocks the Studio start
                say_terminal(f"could not re-attach upload {wj.get('id')}: {e}")
        return out

    def uploads(self) -> Dict[str, Any]:
        """The background uploader: is it running, and every upload in its queue (for the job panel / Jobs & queue)."""
        from . import upload_worker as uw
        return {"enabled": self.detach_uploads, "worker": uw.worker_info(), "jobs": [uw.public(j) for j in uw.list_jobs()]}

    def upload_action(self, body: Dict[str, Any]) -> Dict[str, Any]:
        """cancel · retry · dismiss one upload of the background uploader. Retry of an upload that belongs to an export
        chain resumes that chain (finished steps kept), so the job panel follows it again."""
        from . import upload_worker as uw
        a, wid = str(body.get("action") or ""), str(body.get("id") or "")
        wj = uw.get(wid)
        if not wj:
            raise KeyError(wid)
        cid = (wj.get("meta") or {}).get("chain")
        if a == "cancel":
            if cid and (self.jobs.get(cid) or {}).get("status") == "running":
                self.jobs[cid]["cancelled"] = True
                self.stop(cid)
            else:
                uw.cancel(wid)
        elif a == "retry":
            spec = (wj.get("meta") or {}).get("spec") or {}
            if cid and spec.get("steps") and (self.jobs.get(cid) or {}).get("status") != "running":
                uw.retry(wid)
                self.start_chain(spec["steps"], Path(spec.get("cwd") or PKG_DIR.parent), spec.get("extra"), mode="resume",
                                 title=spec.get("title", ""), keep_done=True)
            else:
                uw.retry(wid)
                uw.ensure_worker()
        elif a == "pause":
            if cid and (self.jobs.get(cid) or {}).get("status") == "running":
                self.pause(cid)
            else:
                uw.pause(wid)
        elif a == "resume":
            if cid:
                self.resume_paused(cid)
            else:
                uw.resume(wid)
                uw.ensure_worker()
        elif a == "dismiss":
            if not uw.dismiss(wid):
                raise ValueError("a queued or running upload cannot be dismissed — cancel it first")
        else:
            raise ValueError(f"unknown upload action {a!r} (pause | resume | cancel | retry | dismiss)")
        return {"ok": True, **self.uploads()}

    reattach_workers = reattach_uploads

    def sync_upload_limit(self) -> None:
        """The Studio's "Upload / Export simultaneously" + limits → the background workers' settings."""
        try:
            from . import upload_worker as uw
            from . import export_worker as ew
            lanes = self.lanes.settings()
            if self.detach_uploads:
                st = lanes["upload"]
                uw.set_limit(st["limit"] if st["parallel"] else 1)
            if self.detach_exports:
                st = lanes["export"]
                ew.set_limit(st["limit"] if not st["parallel"] else 8)
        except Exception:  # noqa: BLE001
            pass

    def blocking(self) -> List[Dict[str, Any]]:
        """The running jobs that closing / restarting / updating the Studio would end (uploads in the background
        uploader do not count: they go on by themselves)."""
        return [b for b in self.running() if b.get("stoppable") and b.get("blocksQuit", True)]

    def set_low_priority(self, on: bool) -> None:
        """A take started (True) / stopped (False) recording: renice the running export / upload commands."""
        self.low_priority = bool(on)
        if self.detach_exports:
            try:  # the background exporter renices its running commands itself
                from . import export_worker as ew
                ew.set_nice(LOW_NICE if on else 0)
            except Exception:  # noqa: BLE001
                pass
        for job in list(self.jobs.values()):
            p = self._procs.get(job["id"])
            if job.get("status") != "running" or p is None:
                continue
            want = LOW_NICE if on else 0
            if _renice(p.pid, want):
                job["nice"] = want

    def running(self) -> List[Dict[str, Any]]:
        """The jobs running (or queued) now, each with what the quit guard and the chips show: the step, %, ETA, queue."""
        return [self.brief(j) for j in list(self.jobs.values()) if j.get("status") == "running"]

    def brief(self, j: Dict[str, Any]) -> Dict[str, Any]:
        b = dict(id=j["id"], title=j.get("title"), status=j["status"], **job_brief(j))
        lane, pos = self.lanes.where(j["id"]) if j.get("status") == "running" else ("", 0)
        w = j.get("waiting") or ({"lane": lane} if pos else None)
        if w and j.get("status") == "running":
            pos = pos or self.lanes.position(w["lane"], j["id"])
            b.update(queued=True, lane=w["lane"], position=pos, eta=None,
                     step=f"Queued — #{pos} for the {LANE_LABEL[w['lane']]} queue" if pos else f"Waiting for the {LANE_LABEL[w['lane']]} queue")
        else:
            b.update(queued=False, lane=lane_of(((j.get("spec") or {}).get("steps") or [{}])[max(0, min(len((j.get("spec") or {}).get("steps") or [1]), int(j.get("step") or 1)) - 1)].get("args") or []) if (j.get("spec") or {}).get("steps") else "", position=0)
        ex = j.get("export") or {}
        wk = j.get("worker") or {}
        if j.get("detached") and j.get("status") == "running":
            # its upload runs in the background uploader: closing / restarting / updating the Studio does not end it
            b.update(background=True, blocksQuit=False, workerId=wk.get("id") or j["detached"].get("worker"),
                     workerKind=j["detached"].get("kind") or "upload",
                     workerState=wk.get("state") or "", workerError=wk.get("error") or "")
            if wk.get("state") == "waiting_power":
                b.update(waitingPower=True, eta=None, step=WAITING_POWER_STEP)
            if wk.get("state") == "queued":
                pos = wk.get("position") or 0
                retry_in = max(0, int((wk.get("next_try") or 0) - time.time()))
                wname = "background exporter" if j["detached"].get("kind") == "export" else "background uploader"
                b.update(queued=True, lane="export" if j["detached"].get("kind") == "export" else "upload", position=pos, eta=None,
                         step=(f"Retrying in {retry_in} s — {wk.get('error')}" if retry_in and wk.get("error")
                               else f"Queued — #{pos} in the {wname}" if pos else f"Waiting for the {wname}"))
        if j.get("waitingPower") and j.get("status") == "running":  # an in-Studio export waiting for the charger
            b.update(waitingPower=True, queued=False, eta=None, step=WAITING_POWER_STEP)
        b["whenPlugged"] = bool(ex.get("whenPlugged"))
        b.update(project=ex.get("projectName") or j.get("project") or "", projectTitle=ex.get("projectTitle") or "",
                 out=ex.get("outName") or "", started=j.get("started"), finished=j.get("finished"), stopped=bool(j.get("stopped")),
                 cancelled=bool(j.get("cancelled")), now=j["id"] in self.lanes.now)
        return b

    def queue(self) -> Dict[str, Any]:
        """Every job of this Studio (running and queued first, in queue order; then the ones that ended, newest first) +
        the queue settings — the Jobs & queue panel."""
        js = list(self.jobs.values())
        run = [self.brief(j) for j in js if j.get("status") == "running" and not j.get("dismissed")]
        run.sort(key=lambda b: (b["queued"], b.get("lane") or "", b.get("position") or 0, b.get("started") or 0))
        ended = [self.brief(j) for j in js if j.get("status") != "running" and (j.get("spec") or {}).get("steps") and not j.get("dismissed")]
        ended.sort(key=lambda b: -(b.get("finished") or b.get("started") or 0))
        return {"jobs": run + ended[:30], "lanes": self.lanes.settings()}

    def window_view(self, detail: Optional[set] = None, log_lines: int = 80) -> Dict[str, Any]:
        """The Jobs window ("Exports & Uploads"): every export / upload job with its steps, %, ETA, speed, bytes, files,
        retry history and — for the ``detail`` ids (expanded rows) — the last lines of its log; worker jobs no Studio
        chain follows (e.g. a ``khordegir publish`` queued from a terminal) as rows of their own; a summary."""
        from . import upload_worker as uw
        from . import export_worker as ew
        detail = detail or set()
        rows: List[Dict[str, Any]] = []
        followed: set = set()
        for b in self.queue()["jobs"]:
            j = self.jobs.get(b["id"]) or {}
            wk = j.get("worker") or {}
            det = j.get("detached") or {}
            q = ew.Q if det.get("kind") == "export" else uw.Q
            wj = (q.get(wk["id"]) if wk.get("id") else None) or {}
            st = "queued" if b.get("queued") else j.get("status", "running")
            if st == "running" and wj.get("state") == "paused":
                st = "paused"
            if st == "running" and b.get("waitingPower"):
                st = "waiting"  # Export when plugged in, on battery: not active (no inhibitor, no close warning)
            if st == "failed" and (j.get("stopped") or b.get("stopped")):
                st = "cancelled" if j.get("cancelled") else "stopped"
            pr = j.get("progress") or {}
            sess = wj.get("session") or {}
            ex = j.get("export") or {}
            row = dict(b, state=st, kind="upload" if b.get("kind") == "upload" else "export",
                       chain=[dict(c) for c in j.get("chain") or []],
                       inner=[{k: x.get(k) for k in ("name", "label", "status", "seconds", "pct", "note", "error", "hint", "skipped")}
                              for x in ((j.get("inner") or {}).get("steps") or [])],
                       speed={"rate": pr.get("rate"), "unit": pr.get("rate_unit") or ""} if pr.get("rate") else None,
                       done=pr.get("done"), total=pr.get("total"), unit=pr.get("unit") or "",
                       bytes=({"sent": sess.get("offset"), "size": sess.get("size")} if sess.get("size") else
                              {"sent": pr.get("done"), "size": pr.get("total")} if pr.get("unit") == "B" else None),
                       outPath=ex.get("out") or "", folder=ex.get("folder") or "", recording=ex.get("recording") or "",
                       url=((wj.get("result") or {}).get("url") or "") if wj else "",
                       history=[{k: h.get(k) for k in ("run", "started", "ended", "code", "outcome", "reason")} for h in (wj.get("history") or [])],
                       attempts=wj.get("attempts") or 0, error=wk.get("error") or "",
                       results=list(j.get("results") or []), elapsed=round(((j.get("finished") or time.time()) - (j.get("started") or time.time())), 1),
                       pausing=bool(st == "running" and (j.get("pause_req") or wj.get("pausing"))),
                       paused=wj.get("paused") if st == "paused" else None,
                       waitingSince=(wj.get("waiting_since") or (j.get("waitingPower") or {}).get("since")) if st == "waiting" else None)
            if st == "paused" and row.get("pct") is None and isinstance(pr.get("overall"), (int, float)):
                row["pct"] = pr["overall"]
            if b["id"] in detail:
                row["log"] = "\n".join((j.get("output") or "").rstrip().splitlines()[-log_lines:])
            rows.append(row)
            if wk.get("id"):
                followed.add(wk["id"])
        for q, kind in ((ew.Q, "export"), (uw.Q, "upload")):
            for wj in q.list_jobs():
                cid = (wj.get("meta") or {}).get("chain")
                if wj.get("removed"):  # removed while it was still stopping: gone from the list, dropped once it ended
                    q.dismiss(wj["id"])
                    continue
                if wj["id"] in followed or (cid and cid in self.jobs) or (wj.get("state") in ENDED_W and wj.get("acked")):
                    continue
                pr = wj.get("progress") or {}
                sess = wj.get("session") or {}
                wst = "waiting" if wj.get("state") == "waiting_power" else wj.get("state")
                row = {"id": wj["id"], "worker": True, "queueKind": kind, "kind": kind, "title": wj.get("title") or kind,
                       "state": wst, "status": wst, "step": (wj.get("meta") or {}).get("label") or " ".join(wj.get("args", [])[:1]),
                       "pct": pr.get("overall") if pr.get("overall") is not None else pr.get("pct"), "eta": pr.get("eta"),
                       "stepNo": 1, "stepsTotal": 1, "background": True, "blocksQuit": False,
                       "project": (wj.get("meta") or {}).get("project") or "", "started": wj.get("started"), "finished": wj.get("finished"),
                       "chain": [], "inner": [{k: x.get(k) for k in ("name", "label", "status", "seconds", "pct", "note")}
                                              for x in ((wj.get("snapshot") or {}).get("steps") or [])],
                       "speed": {"rate": pr.get("rate"), "unit": pr.get("rate_unit") or ""} if pr.get("rate") else None,
                       "bytes": {"sent": sess.get("offset"), "size": sess.get("size")} if sess.get("size") else None,
                       "history": wj.get("history") or [], "attempts": wj.get("attempts") or 0, "error": wj.get("error") or "",
                       "url": (wj.get("result") or {}).get("url") or "", "outPath": "", "folder": "",
                       "pausing": bool(wj.get("state") == "running" and wj.get("pausing")), "paused": wj.get("paused"),
                       "waitingSince": wj.get("waiting_since") if wst == "waiting" else None}
                if wst == "waiting":
                    row["step"] = WAITING_POWER_STEP
                if wj["id"] in detail:
                    row["log"] = "\n".join(q.read_log(wj["id"])[0].rstrip().splitlines()[-log_lines:])
                rows.append(row)
        counts = {k: 0 for k in ("running", "queued", "waiting", "paused", "done", "failed")}
        for r in rows:
            k = r["state"] if r["state"] in counts else "failed" if r["state"] in ("stopped", "cancelled") else "done"
            counts[k] += 1
        etas = [r.get("eta") for r in rows if r["state"] == "running" and isinstance(r.get("eta"), (int, float))]
        from . import plugged
        return {"jobs": rows, "counts": counts, "active": counts["running"] + counts["queued"],
                "eta": round(sum(etas), 1) if etas else None, "now": time.time(), "power": plugged.state()}

    def bg_action(self, body: Dict[str, Any]) -> Dict[str, Any]:
        """cancel · retry · dismiss a background worker job that no Studio chain follows."""
        from . import upload_worker as uw
        from . import export_worker as ew
        q = ew.Q if str(body.get("queue")) == "export" else uw.Q
        a, wid = str(body.get("action") or ""), str(body.get("id") or "")
        if not q.get(wid):
            raise KeyError(wid)
        if a == "cancel":
            q.cancel(wid)
        elif a == "pause":
            q.pause(wid)
        elif a == "start-now":  # Start now anyway: a job waiting for the charger starts on battery
            q.start_now(wid)
            q.ensure_worker()
        elif a in ("retry", "resume"):
            (q.resume if a == "resume" else q.retry)(wid)
            q.ensure_worker()
        elif a == "dismiss":
            if not q.dismiss(wid):
                raise ValueError("a queued or running job cannot be dismissed — cancel it first")
        elif a == "remove":  # whatever its state: cancelled first when it is queued / running / paused
            if (q.get(wid) or {}).get("state") in ("queued", "running", "paused", "waiting_power"):
                q.cancel(wid)
            q.update(wid, lambda w: w.update(removed=True) and None)
            q.dismiss(wid)
        else:
            raise ValueError(f"unknown action {a!r} (pause | resume | start-now | cancel | retry | dismiss | remove)")
        return {"ok": True}

    def remove_job(self, jid: str, wait: float = 3.0) -> Dict[str, Any]:
        """Remove a job from the job list, whatever its state: a queued, running or paused job is cancelled first (it
        stops cleanly; nothing it already finished is deleted), then the job and its background worker jobs leave the
        list. Its files (the export, the upload session) stay on disk."""
        from . import upload_worker as uw
        from . import export_worker as ew
        from . import steps as stp
        j = self.jobs.get(jid)
        if not j:
            # an unfinished job of an earlier Studio session (only on disk): forget its record, so it is no longer
            # listed under "Unfinished jobs" and never offered for Resume again; its files and caches stay
            if not any(k["id"] == jid for k in stp.list_jobs()):
                raise KeyError(jid)
            stp.forget(jid)
            for q, wj in self._worker_jobs_of(jid):
                if wj.get("state") in ("queued", "running", "paused", "waiting_power"):
                    q.cancel(wj["id"])
                q.update(wj["id"], lambda w: w.update(removed=True) and None)
                q.dismiss(wj["id"])
            return self.queue()
        stp.forget(jid)  # also off the "Unfinished jobs" list after a restart
        if j.get("status") in ("running", "paused"):
            j["cancelled"] = True
            for q, wj in self._worker_jobs_of(jid):
                if wj.get("state") in ("queued", "running", "paused", "waiting_power"):
                    q.cancel(wj["id"])
            if j.get("status") == "paused":
                j.update(status="failed", cancelled=True, stopped=True)
            else:
                self.stop(jid, wait)
        j["dismissed"] = True
        for q, wj in self._worker_jobs_of(jid):
            q.update(wj["id"], lambda w: w.update(removed=True) and None)
            q.dismiss(wj["id"])  # an ended one goes now; a still-stopping one when the Jobs window next looks
        return self.queue()

    def queue_action(self, body: Dict[str, Any]) -> Dict[str, Any]:
        """The Jobs & queue panel: move · now · pause (= Stop, resumable) · cancel · resume · dismiss · parallel · limit."""
        a = str(body.get("action") or "")
        jid = str(body.get("id") or "")
        if a == "parallel":
            self.lanes.configure(str(body.get("lane") or ""), parallel=bool(body.get("on")))
            self.sync_upload_limit()
        elif a == "limit":
            self.lanes.configure(str(body.get("lane") or ""), limit=int(body.get("limit") or 1))
            self.sync_upload_limit()
        elif a == "move":
            if not self.lanes.move(jid, int(body.get("to") or 1)):
                raise ValueError("that job is not waiting in a queue")
        elif a == "now":
            if jid not in self.jobs:
                raise KeyError(jid)
            if not self.start_now_power(jid):
                self.lanes.start_now(jid)
        elif a == "start-now":  # Start now anyway: an export waiting for the charger starts on battery
            if jid not in self.jobs and not self._worker_jobs_of(jid):
                raise KeyError(jid)
            if not self.start_now_power(jid):
                raise ValueError("this job is not waiting for power")
        elif a == "pause":
            j = self.jobs.get(jid)
            if not j:
                raise KeyError(jid)
            self.pause(jid, float(body.get("wait") or 0))
        elif a in ("stop", "cancel"):
            j = self.jobs.get(jid)
            if not j:
                raise KeyError(jid)
            if a == "cancel":
                j["cancelled"] = True
                if j.get("status") == "paused":  # a paused job: its background job ends too
                    for q, wj in self._worker_jobs_of(jid):
                        if wj.get("state") == "paused":
                            q.cancel(wj["id"])
                    j.update(status="failed", cancelled=True, stopped=True)
                    return {"ok": True, **self.queue()}
            self.stop(jid, float(body.get("wait") or 0))
        elif a == "pause-all":
            return {"ok": True, "paused": self.pause_all(), **self.queue()}
        elif a == "resume-all":
            return {"ok": True, "resumed": self.resume_all(), **self.queue()}
        elif a == "resume":
            j = self.jobs.get(jid)
            if body.get("mode") != "restart" and ((j or {}).get("status") == "paused"
                                                    or any(wj.get("state") == "paused" for _q, wj in self._worker_jobs_of(jid))):
                new = self.resume_paused(jid)
            else:
                new = self.resume(jid, "restart" if body.get("mode") == "restart" else "resume")
            return {"ok": True, "job": new, **self.queue()}
        elif a == "dismiss":
            j = self.jobs.get(jid)
            if j and j.get("status") != "running":
                j["dismissed"] = True
        elif a == "remove":
            return {"ok": True, **self.remove_job(jid, float(body.get("wait") if body.get("wait") is not None else 3))}
        else:
            raise ValueError(f"unknown queue action {a!r}")
        return {"ok": True, **self.queue()}

    @staticmethod
    def _after_chain(job: Dict[str, Any], chain_job: Any, steps: List[Dict[str, Any]]) -> None:
        for i, st in enumerate(steps, start=1):  # chain steps kept from an earlier run
            rec = chain_job.manifest["steps"].get(f"c{i}") or {}
            if rec.get("skipped") and job["chain"][i - 1]["status"] == "pending":
                job["chain"][i - 1]["status"] = "done"
                job["results"].insert(i - 1, {"label": st["label"], "code": 0, "kept": True})
            elif rec.get("status") == "blocked":
                job["chain"][i - 1]["status"] = "blocked"

    def resume(self, jid: str, mode: str = "resume", only: Optional[Dict[str, Any]] = None) -> str:
        """Resume / retry one step / start over — also for a job of an earlier Studio session (from its manifest)."""
        from . import steps as stp
        job = self.jobs.get(jid)
        spec = (job or {}).get("spec")
        if mode == "resume" and not only and ((job or {}).get("status") == "paused"
                                               or any(wj.get("state") == "paused" for _q, wj in self._worker_jobs_of(jid))):
            return self.resume_paused(jid)
        if mode != "resume" or only:  # Start over / Retry one step: a paused background job is ended first (re-queued fresh)
            for q, wj in self._worker_jobs_of(jid):
                if wj.get("state") == "paused":
                    q.cancel(wj["id"])
        if (spec or {}).get("inproc") or (not spec and jid == "setup"):
            starter = self.inproc.get(jid)
            if not starter:
                raise ValueError("this job is started by the Studio itself — restart the Studio to run it again")
            return starter(mode)
        if not spec:
            ent = stp.find_job(jid)
            spec = ((ent or {}).get("meta") or {}).get("spec")
        if not spec:
            raise ValueError("this job can no longer be resumed (its record is gone) — start it again from Export")
        return self.start_chain(spec["steps"], Path(spec["cwd"]), spec.get("extra"), mode=mode, only=only, title=spec.get("title", ""))

    def unfinished(self) -> List[Dict[str, Any]]:
        """Jobs of this or an earlier Studio session that failed or were interrupted, newest first."""
        from . import steps as stp
        out = []
        for j in stp.list_jobs():
            if j.get("kind") != "studio" or j["id"] in self.jobs and self.jobs[j["id"]].get("status") == "running":
                continue
            spec = (j.get("meta") or {}).get("spec") or {}
            inner = None
            # the inner job (finish …) says where it really stopped: "stopped at step 5/7: music"
            for k in stp.list_jobs():
                if k.get("kind") != "studio" and k.get("argv") and spec.get("steps") and k["argv"][:2] == spec["steps"][0]["args"][:2]:
                    inner = k
                    break
            ex = (spec.get("extra") or {}).get("export") or {}
            out.append({"id": j["id"], "title": j["title"], "status": j["status"], "summary": (inner or j)["summary"],
                        "steps": (inner or j)["steps"], "recording": ex.get("recording", ""), "updated": j.get("updated"),
                        "label": f"Resume {j['title']}" + (f" for {ex['recording']}" if ex.get("recording") else "")
                                 + f" ({(inner or j)['summary']})"})
        return out

    def get(self, jid: str) -> Optional[Dict[str, Any]]:
        return self.jobs.get(jid)


STOPPED_CODE = -15  # the code a stopped step reports (like SIGTERM)
PAUSED_CHAIN_CODE = -1002  # the step's background job was paused by you: the chain waits (status "paused") for Resume
PAUSED_HINT = ("you paused it — press Resume (any time later, also after closing the Studio or a reboot) to continue "
               "from where it stopped; nothing finished is done again")
ENDED_W = ("done", "failed", "cancelled")  # a background worker job that ended
WAITING_POWER_STEP = "Waiting for power — starts by itself when the charger is connected"
DETACHED_CODE = -1001  # the Studio closed while the background uploader runs the step: it goes on there
DETACHED_HINT = ("the upload continues in the background uploader — reopening the Studio shows it again; "
                 "`python3 -m khordegir upload-worker status` shows it in a terminal")
STOPPED_HINT = "you stopped it — press Resume to continue from this step; nothing finished is done again"
LOW_NICE = 10


def _renice(pid: int, nice: int) -> bool:
    """Set the CPU priority of a job's whole process group (POSIX). Raising it back needs privileges: False then."""
    if not hasattr(os, "setpriority"):
        return False
    try:
        os.setpriority(os.PRIO_PGRP, pid, nice)
        return True
    except (OSError, PermissionError):
        return False


def _terminate(p: Any) -> None:
    """SIGTERM to the process group of ``p`` (else to ``p``), SIGKILL 5 s later if it is still running."""
    import signal

    def send(sig: int) -> None:
        try:
            if os.name == "posix":
                os.killpg(p.pid, sig)
            elif sig == getattr(signal, "SIGKILL", None):
                p.kill()
            else:
                p.terminate()
        except (OSError, ProcessLookupError):
            pass

    send(signal.SIGTERM)

    def later() -> None:
        try:
            p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            send(getattr(signal, "SIGKILL", signal.SIGTERM))
        except Exception:  # noqa: BLE001
            pass
    threading.Thread(target=later, daemon=True).start()


def job_brief(job: Dict[str, Any]) -> Dict[str, Any]:
    """One running job in a line — what the quit guard and the export chips show: kind, step, %, ETA."""
    n = max(1, int(job.get("steps") or len(job.get("chain") or []) or 1))
    i = max(1, int(job.get("step") or 1))
    inner = job.get("inner") or {}
    pr = job.get("progress") or {}
    io = inner.get("overall")
    pct = 100.0 if job.get("status") == "done" else ((i - 1) + (float(io) / 100 if isinstance(io, (int, float)) else 0)) / n * 100
    if isinstance(pr.get("overall"), (int, float)) and n == 1:
        pct = float(pr["overall"])
    step = job.get("label") or ""
    cur = next((s for s in inner.get("steps") or [] if s.get("status") == "running"), None)
    if cur and cur.get("label"):
        step = f"{step} · {cur['label']}" if step and step != cur["label"] else cur["label"]
    eta = pr.get("eta") if pr.get("eta") is not None else inner.get("eta")
    spec = job.get("spec") or {}
    kind = "export" if job.get("export") else "chain" if spec.get("steps") else "other"
    ex = job.get("export") or {}
    steps = spec.get("steps") or []
    if steps and (steps[min(i, len(steps)) - 1].get("args") or [""])[0] == "publish":
        kind = "upload"
    return {"kind": kind, "stoppable": bool(spec.get("steps")), "blocksQuit": True, "step": step, "stepNo": i, "stepsTotal": n,
            "pct": round(max(0.0, min(100.0, pct)), 1), "eta": eta if isinstance(eta, (int, float)) else None}


_SAFE = re.compile(r"[^A-Za-z0-9._-]+")


def stamp_sidecar(side: Dict[str, Any], owner: Path) -> Dict[str, Any]:
    """The take's identity, written by the server when the take stops: the project it was STARTED for (authoritative —
    the server refuses a project switch while recording), its id and title, and what the recording stage reported.
    ``stageProject`` comes from the recorder (the desktop app's off-screen stage / the Studio page's stage frame):
    when it names another project the picture of this take is another project's slides — flagged here, refused by an
    as-recorded export (see provenance.py)."""
    owner = Path(owner).resolve()
    client = side.get("project")
    if client and not prov.same_project(client, owner):
        side["clientProject"] = str(client)  # the page thought it recorded another project: keep it, it explains a mismatch
    side.update(prov.identity(owner))
    sp = side.get("stageProject")
    if side.get("aborted"):
        side["picture"] = {"verdict": "mismatch", "by": "recorder", "detail": str(side["aborted"])}
    elif side.get("source") == "voice" or (side.get("width") == 0 and side.get("height") == 0):
        side["picture"] = {"verdict": "voice", "by": "recorder"}
    elif sp and (not prov.same_project(sp, owner) or (side.get("stageProjectEnd") and not prov.same_project(side["stageProjectEnd"], owner))):
        bad = side["stageProjectEnd"] if side.get("stageProjectEnd") and not prov.same_project(side["stageProjectEnd"], owner) else sp
        side["picture"] = {"verdict": "mismatch", "by": "stage", "other": str(bad), "otherName": Path(str(bad)).name}
    elif sp:
        side["picture"] = {"verdict": "ok", "by": "stage"}
    else:
        side["picture"] = {"verdict": "unverified", "by": "recorder", "detail": "the recorder did not report the stage's project"}
    return side


def _repair_media(take: Path) -> Optional[float]:
    """A take cut off mid-recording has no duration / cue index (WebM) or no moov (MP4 from the desktop recorder
    writes fragmented MP4): remux it (stream copy) so players and Finish read it. Returns the duration."""
    import shutil as _sh
    ff, fp = _sh.which("ffmpeg"), _sh.which("ffprobe")
    if not ff:
        return None
    tmp = take.with_name(".repair-" + take.name)
    r = subprocess.run([ff, "-v", "error", "-y", "-fflags", "+genpts+igndts", "-err_detect", "ignore_err", "-i", str(take),
                        "-c", "copy", str(tmp)], capture_output=True)
    if r.returncode == 0 and tmp.is_file() and tmp.stat().st_size > 0:
        os.replace(tmp, take)
    else:
        tmp.unlink(missing_ok=True)
    if not fp:
        return None
    q = subprocess.run([fp, "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(take)],
                       capture_output=True, text=True)
    try:
        return float(q.stdout.strip().split()[0].strip(","))
    except (ValueError, IndexError):
        return None


class Recorder:
    """Takes streamed from /studio: chunks are appended as they arrive, so a crash loses at most a few seconds."""

    def __init__(self, folder: Path, project: Optional[Path] = None) -> None:
        self.folder = folder
        self.base = folder.parent
        self.project = Path(project or folder.parent).resolve()
        self.open: Dict[str, Path] = {}
        self.open_project: Dict[str, Path] = {}  # rid -> the project the take was started for
        self.cameras: Dict[str, Path] = {}  # camera rid -> its take (Presenter Studio: raw camera beside the take)
        self._lock = threading.Lock()

    def start(self, ext: str = "webm", name: str = "", folder: str = "", project: str = "") -> Dict[str, Any]:
        """``project``: the project the recording page has open — refused when it is not the server's (a Studio page
        left over from before File → Open project would otherwise record one project's beats under another's)."""
        if project and not prov.same_project(project, self.project):
            raise ValueError(f"this Studio page has \"{Path(project).name}\" open but the Studio server has \"{self.project.name}\" — "
                             "reload the Studio (nothing was recorded)")
        if folder:  # Preferences → Recording folder (absolute, or relative to the project)
            f = Path(folder).expanduser()
            self.folder = f if f.is_absolute() else self.base / f
        self.folder.mkdir(parents=True, exist_ok=True)
        ext = "mp4" if str(ext).lower() == "mp4" else "webm"
        base = _SAFE.sub("-", name).strip("-.") or "take-" + datetime.now().strftime("%Y%m%d-%H%M%S")
        path = self.folder / f"{base}.{ext}"
        k = 2
        while path.exists():
            path = self.folder / f"{base}-{k}.{ext}"; k += 1
        path.write_bytes(b"")
        rid = uuid.uuid4().hex[:12]
        with self._lock:
            self.open[rid] = path
            self.open_project[rid] = self.project
        # the take's journal: survives a Studio / browser crash, so the take can be continued or kept afterwards
        self._write_journal(path, {"id": rid, "name": path.name, "project": str(self.project), "started": time.time(),
                                   "ext": ext, "sidecar": None})
        return {"id": rid, "file": str(path), "name": path.name, **prov.identity(self.project)}

    # ---- crash recovery: <take>.recording.json is the journal of a take that has not been stopped yet
    @staticmethod
    def journal_path(take: Path) -> Path:
        return take.with_name(take.stem + ".recording.json")

    def _write_journal(self, take: Path, data: Dict[str, Any]) -> None:
        from .steps import atomic_write_json
        data = dict(data, updated=time.time(), bytes=take.stat().st_size if take.is_file() else 0)
        atomic_write_json(self.journal_path(take), data)

    def _resolve(self, rid: str) -> Path:
        """The take of a recording id — also after a Studio restart (from its journal), so uploads continue."""
        path = self.open.get(rid)
        if path:
            return path
        for j in self.folder.glob("*.recording.json") if self.folder.is_dir() else []:
            try:
                d = json.loads(j.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if d.get("id") == rid:
                take = j.with_name(str(d.get("name") or ""))
                if take.is_file():
                    with self._lock:
                        self.open[rid] = take
                        self.open_project[rid] = Path(str(d.get("project") or self.project)).resolve()
                    return take
        raise KeyError("unknown recording id")

    def append(self, rid: str, data: bytes, offset: Optional[int] = None) -> int:
        """Append a chunk. With ``offset`` (bytes the page had sent before this chunk) the upload is idempotent: a chunk
        that was already written (a retry after a lost answer) is skipped, an overlapping one is trimmed; a gap raises
        ``ValueError`` (the page then keeps the rest locally)."""
        path = self._resolve(rid)
        with self._lock:
            size = path.stat().st_size
            if offset is not None:
                if offset > size:
                    raise ValueError(f"gap: the take has {size} bytes, chunk starts at {offset}")
                if offset + len(data) <= size:
                    return size  # already written
                data = data[size - offset:]
            with path.open("ab") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
        return path.stat().st_size

    def journal(self, rid: str, sidecar: Dict[str, Any]) -> Dict[str, Any]:
        """The page's sidecar so far (beats, pauses, clock): what a crashed take is recovered with."""
        path = self._resolve(rid)
        jp = self.journal_path(path)
        try:
            d = json.loads(jp.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            d = {"id": rid, "name": path.name, "project": str(self.open_project.get(rid, self.project))}
        d["sidecar"] = sidecar if isinstance(sidecar, dict) else None
        self._write_journal(path, d)
        return {"bytes": path.stat().st_size}

    def stop(self, rid: str, sidecar: Dict[str, Any]) -> Dict[str, Any]:
        try:
            path = self._resolve(rid)
        except KeyError:
            raise KeyError("unknown recording id") from None
        self.open.pop(rid, None)
        owner = self.open_project.pop(rid, self.project)
        sidecar = stamp_sidecar(dict(sidecar or {}), owner)
        side = path.with_name(path.stem + ".beats.json")
        from .steps import atomic_write_text
        atomic_write_text(side, json.dumps(sidecar, ensure_ascii=False, indent=1))
        self.journal_path(path).unlink(missing_ok=True)
        return {"file": str(path), "bytes": path.stat().st_size, "sidecar": str(side), "project": str(owner),
                "picture": sidecar.get("picture") or {}}

    # ---- Presenter Studio: the raw camera beside the take (<take>.camera.webm|mp4) + <take>.presenter.json (settings,
    # camera offset on the take clock, layout timeline). Chunks go through append() with the camera's own id.
    @staticmethod
    def camera_file(take: Path, ext: str = "webm") -> Path:
        return take.with_name(f"{take.stem}.camera.{'mp4' if str(ext).lower() == 'mp4' else 'webm'}")

    def camera_start(self, take_rid: str, ext: str = "webm") -> Dict[str, Any]:
        try:
            take = self._resolve(str(take_rid or ""))
        except KeyError:
            raise KeyError("unknown take id (start the take first)") from None
        cam = self.camera_file(take, ext)
        cam.write_bytes(b"")  # a restarted camera for the same take starts the file again
        rid = "cam" + uuid.uuid4().hex[:9]
        with self._lock:
            self.open[rid] = cam
            self.open_project[rid] = self.open_project.get(take_rid, self.project)
            self.cameras[rid] = take
        return {"id": rid, "file": str(cam), "name": cam.name, "take": take.name}

    def camera_stop(self, rid: str, presenter: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock:
            take = self.cameras.pop(rid, None)
            cam = self.open.pop(rid, None)
            self.open_project.pop(rid, None)
        if take is None or cam is None:
            raise KeyError("unknown camera id")
        doc = dict(presenter) if isinstance(presenter, dict) else {}
        events = doc.get("events")
        doc["events"] = sorted((e for e in events if isinstance(e, dict)), key=lambda e: float(e.get("t") or 0)) \
            if isinstance(events, list) else []
        doc.setdefault("version", 1)
        doc["camera"] = cam.name
        doc["take"] = take.name
        doc["bytes"] = cam.stat().st_size if cam.is_file() else 0
        doc["savedAt"] = time.time()
        if not doc["bytes"]:  # nothing arrived: no empty camera file to trip the export over
            cam.unlink(missing_ok=True)
            doc["camera"] = None
        from .steps import atomic_write_text
        side = take.with_name(take.stem + ".presenter.json")
        atomic_write_text(side, json.dumps(doc, ensure_ascii=False, indent=1))
        return {"file": str(cam) if doc["camera"] else None, "bytes": doc["bytes"], "sidecar": str(side), "events": len(doc["events"])}

    def orphans(self) -> List[Dict[str, Any]]:
        """Takes interrupted by a crash / closed tab / power loss (a journal, not open in this server): offered as
        Continue take · Keep as it is · Discard."""
        out = []
        if not self.folder.is_dir():
            return out
        open_now = {p.name for p in self.open.values()}
        for j in sorted(self.folder.glob("*.recording.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            try:
                d = json.loads(j.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            take = j.with_name(str(d.get("name") or ""))
            if take.name in open_now and time.time() - float(d.get("updated") or 0) < 30:
                continue  # still recording in this server
            if d.get("project") and not prov.same_project(d["project"], self.project):
                continue
            side = d.get("sidecar") or {}
            ev = [e for e in side.get("events") or [] if isinstance(e, dict)]
            out.append({"name": take.name, "exists": take.is_file(), "bytes": take.stat().st_size if take.is_file() else 0,
                        "duration": side.get("duration"), "beats": len(ev), "lastBeat": ev[-1].get("beat") if ev else None,
                        "updated": d.get("updated"), "started": d.get("started")})
        return out

    def recover(self, name: str, mode: str = "keep") -> Dict[str, Any]:
        """keep: the interrupted take becomes a normal take (container repaired, beat sidecar from the journal);
        continue: the same, plus a flagged session whose last flag is the take's end, so the next recording continues
        it and Finish joins both parts; discard: delete it."""
        take = self.folder / Path(str(name or "")).name
        jp = self.journal_path(take)
        if not jp.is_file():
            raise ValueError(f"no interrupted take {name!r}")
        d = json.loads(jp.read_text(encoding="utf-8"))
        for rid, p in list(self.open.items()):
            if p == take:
                self.open.pop(rid, None)
                self.open_project.pop(rid, None)
        if mode == "discard":
            take.unlink(missing_ok=True)
            jp.unlink(missing_ok=True)
            return {"discarded": take.name}
        if not take.is_file() or take.stat().st_size == 0:
            jp.unlink(missing_ok=True)
            raise ValueError(f"{take.name} has no recorded data — nothing to keep")
        dur = _repair_media(take)
        side = dict(d.get("sidecar") or {"version": 2, "events": [{"t": 0, "beat": 1}]})
        if dur:
            side["duration"] = round(min(dur, float(side.get("duration") or dur)) if side.get("duration") else dur, 3)
            side["events"] = [e for e in side.get("events") or [] if isinstance(e, dict) and float(e.get("t") or 0) < side["duration"]]
        side.pop("partial", None)
        side["recovered"] = {"at": datetime.now().isoformat(timespec="seconds"), "note": "interrupted take, recovered from its journal"}
        owner = Path(str(d.get("project") or self.project)).resolve()
        side = stamp_sidecar(side, owner)
        from .steps import atomic_write_text
        atomic_write_text(take.with_name(take.stem + ".beats.json"), json.dumps(side, ensure_ascii=False, indent=1))
        jp.unlink(missing_ok=True)
        ev = side.get("events") or []
        res: Dict[str, Any] = {"name": take.name, "duration": side.get("duration"), "lastBeat": ev[-1].get("beat") if ev else 1}
        if mode == "continue":
            res["session"] = self._continue_session(take, side)
        return res

    def _continue_session(self, take: Path, side: Dict[str, Any]) -> Dict[str, Any]:
        ev = side.get("events") or []
        last = ev[-1] if ev else {"beat": 1}
        dur = float(side.get("duration") or 0)
        sess = None
        for f in self.folder.glob("*.session.json"):  # the take was a part of a flagged session: continue that one
            try:
                sj = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if any(isinstance(sg, dict) and sg.get("name") == take.name for sg in sj.get("segments") or []):
                sess = sj
                break
        if sess is None:
            base = re.sub(r"-p\d+$", "", take.stem)
            sess = {"name": base + "-continued" if (self.folder / f"{base}.session.json").exists() else base,
                    "counter": 1, "segments": [{"name": take.name, "duration": dur, "keep": None}], "flags": [],
                    "started": datetime.now().isoformat(timespec="seconds")}
        segs = sess["segments"]
        i = next(k for k, sg in enumerate(segs) if sg.get("name") == take.name)
        segs[i].update(duration=dur, keep=None, lastBeat=last.get("beat"))
        del segs[i + 1:]
        flag = {"id": "rec" + uuid.uuid4().hex[:6], "seg": i, "t": round(max(0.0, dur - 0.05), 3), "beat": last.get("beat") or 1,
                "blank": bool(last.get("blank")), "kind": "flag", "at": datetime.now().isoformat(timespec="seconds"), "recovered": True}
        sess["flags"] = [f for f in sess.get("flags") or [] if f.get("seg", 0) <= i] + [flag]
        sess["counter"] = max(int(sess.get("counter") or 0), len(segs))
        sess.pop("closed", None)
        self.save_session(sess)
        return dict(sess, pickedFlag=flag["id"])

    @property
    def recording(self) -> bool:
        return bool(self.open)

    # ---- which project a take belongs to. A recording folder can be shared by several projects (an absolute folder in
    # Preferences → Recording), so every take / session carries its project: the sidecar's "project", the session's
    # "project" (or its first part's sidecar). The timeline, the restored session and the lists show only this project's.
    def owner(self, f: Path) -> Optional[Path]:
        try:
            if f.name.endswith(".session.json"):
                sess = json.loads(f.read_text(encoding="utf-8"))
                if sess.get("project"):
                    return Path(str(sess["project"])).resolve()
                segs = [x for x in sess.get("segments") or [] if isinstance(x, dict) and x.get("name")]
                return self.owner(f.parent / Path(str(segs[0]["name"])).name) if segs else None
            side = f.with_name(f.stem + ".beats.json")
            if side.is_file():
                pr = json.loads(side.read_text(encoding="utf-8")).get("project")
                return Path(str(pr)).resolve() if pr else None
        except (OSError, ValueError, TypeError):
            return None
        return None

    def belongs(self, f: Path) -> bool:
        """True unless the take is known to come from another project (takes without any project info count as ours)."""
        o = self.owner(f)
        return o is None or o == self.project

    # ---- flagged sessions (retake from a flag): recordings/<name>.session.json lists the parts + flags
    def save_session(self, session: Dict[str, Any]) -> Dict[str, Any]:
        if not isinstance(session, dict):
            raise ValueError("session must be an object")
        name = _SAFE.sub("-", str(session.get("name") or "")).strip("-.")
        if not name:
            raise ValueError("session needs a name")
        self.folder.mkdir(parents=True, exist_ok=True)
        f = self.folder / f"{name}.session.json"
        if f.is_file() and not self.belongs(f):  # a shared recording folder: never overwrite another project's session
            raise ValueError(f"{f.name} belongs to the project {self.owner(f).name} — start a new session (nothing was saved)")
        session = dict(session, name=name, saved=datetime.now().isoformat(timespec="seconds"), project=str(self.project),
                       projectId=prov.project_id(self.project))
        if session.get("edits") is not None:  # the Timeline's trim / split / cut / crop: stored checked against the parts
            session = timeline_edits.migrate(session)
        else:
            session.pop("edits", None)
        f.write_text(json.dumps(session, ensure_ascii=False, indent=1), encoding="utf-8")
        return {"file": str(f), "name": f.name}

    # ---- timeline (choose a flag precisely): waveform peaks + beat events per part, and a seekable copy of the part
    PEAKS_PER_SEC = 100

    def _part(self, part: str) -> Path:
        f = self.folder / Path(str(part or "")).name
        if not part or not f.is_file() or f.suffix.lower() not in (".mp4", ".webm", ".m4a", ".wav"):
            raise FileNotFoundError(f"no such part: {part!r}")
        if not self.belongs(f):
            raise FileNotFoundError(f"{f.name} was recorded for another project ({self.owner(f)}), not {self.project.name}")
        return f

    def _cache_dir(self) -> Path:
        """``recordings/.timeline/<projectId>/``: a recording folder shared by several projects never shares caches."""
        d = self.folder / ".timeline" / prov.project_id(self.project)
        d.mkdir(parents=True, exist_ok=True)
        return d

    @staticmethod
    def _stamp(f: Path) -> str:
        """Cache key of a part: its full path, size and mtime (ns) — a new take with an old name never reuses a cache."""
        st = f.stat()
        return f"{f.resolve()}:{st.st_size}:{st.st_mtime_ns}"

    def timeline_part(self, part: str) -> Dict[str, Any]:
        """``{name, duration, peaks: [0..255 every 10 ms], events}`` for one recorded part, cached next to it in
        ``recordings/.timeline/`` (rebuilt when the part changes)."""
        from array import array
        from .finish import _ffmpeg
        f = self._part(part)
        cache_dir = self._cache_dir()
        cache = cache_dir / (f.name + ".json")
        stamp = self._stamp(f)
        if cache.is_file():
            try:
                c = json.loads(cache.read_text(encoding="utf-8"))
                if c.get("stamp") == stamp:
                    c["events"] = self._events(f)
                    c["project"] = str(self.owner(f) or self.project)
                    return c
            except (ValueError, OSError):
                pass
        rate = 4000
        r = subprocess.run([_ffmpeg(), "-v", "error", "-i", str(f), "-vn", "-ac", "1", "-ar", str(rate), "-f", "s16le", "pipe:1"],
                           capture_output=True)
        a = array("h"); a.frombytes(r.stdout[: len(r.stdout) // 2 * 2])
        step = rate // self.PEAKS_PER_SEC
        peaks = []
        for i in range(0, len(a), step):
            ch = a[i:i + step]
            peaks.append(min(255, (max(max(ch), -min(ch)) * 255) // 32767) if ch else 0)
        out = {"name": f.name, "stamp": stamp, "duration": round(len(a) / rate, 3), "pps": self.PEAKS_PER_SEC, "peaks": peaks}
        cache.write_text(json.dumps(out), encoding="utf-8")
        out["events"] = self._events(f)
        out["project"] = str(self.owner(f) or self.project)
        return out

    @staticmethod
    def _events(f: Path) -> List[Dict[str, Any]]:
        side = f.with_name(f.stem + ".beats.json")
        try:
            return json.loads(side.read_text(encoding="utf-8")).get("events", [])
        except (OSError, ValueError):
            return []

    def seekable(self, part: str) -> Path:
        """A copy of the part with a seek index (MediaRecorder files have none), remuxed once without re-encoding.
        The copy is named after the part's stamp (full path + size + mtime), so two takes with the same file name — in
        two projects, or a re-recorded take — can never be served each other's copy."""
        from .finish import _ffmpeg
        f = self._part(part)
        stamp = self._stamp(f)
        key = hashlib.sha1(stamp.encode("utf-8")).hexdigest()[:12]
        cache_dir = self._cache_dir()
        out = cache_dir / f"{f.stem}.{key}{f.suffix.lower()}"
        if not out.is_file():
            tmp = cache_dir / f"tmp-{uuid.uuid4().hex[:8]}-{out.name}"
            # -strict experimental: the desktop recorder stores the voice as FLAC in MP4, which ffmpeg < 6 calls experimental
            args = ["-strict", "experimental", "-movflags", "+faststart"] if f.suffix.lower() in (".mp4", ".m4a") else []
            try:
                subprocess.run([_ffmpeg(), "-v", "error", "-y", "-i", str(f), "-c", "copy", *args, str(tmp)], check=True, capture_output=True)
                tmp.replace(out)
            finally:
                tmp.unlink(missing_ok=True)
            for old in cache_dir.glob(f"{f.stem}.*{f.suffix.lower()}"):  # older copies of this part (it was re-recorded)
                if old != out and re.fullmatch(re.escape(f.stem) + r"\.[0-9a-f]{12}" + re.escape(f.suffix.lower()), old.name):
                    old.unlink(missing_ok=True)
            for legacy in (cache_dir / f.name, cache_dir / (f.name + ".stamp")):  # the old name-keyed copy
                legacy.unlink(missing_ok=True)
        return out

    def preroll(self, part: str, t: float, n: float) -> bytes:
        """The last ``n`` seconds of a session part before ``t`` (voice only, AAC/MP4) — played before a retake so the
        new part picks up the same tone and pace."""
        f = self._part(part)
        t, n = max(0.0, float(t)), max(0.5, min(15.0, float(n)))
        start = max(0.0, t - n)
        if t - start < 0.2:
            raise ValueError("nothing before this point")
        from .finish import _ffmpeg
        r = subprocess.run([_ffmpeg(), "-v", "error", "-ss", f"{start:.3f}", "-i", str(f), "-t", f"{t - start:.3f}", "-vn",
                            "-c:a", "aac", "-b:a", "128k", "-f", "mp4", "-movflags", "frag_keyframe+empty_moov", "pipe:1"],
                           capture_output=True, check=True)
        return r.stdout

    def last_session(self) -> Optional[Dict[str, Any]]:
        if not self.folder.is_dir():
            return None
        files = sorted(self.folder.glob("*.session.json"), key=lambda f: f.stat().st_mtime, reverse=True)
        for f in files:
            if not self.belongs(f):  # the newest session of ANOTHER project in a shared folder is not ours to restore
                continue
            try:
                return json.loads(f.read_text(encoding="utf-8"))
            except ValueError:
                continue
        return None


PROJECT_MTIME_SKIP = {"__pycache__", "node_modules", ".git", ".khordegir-cache", ".parts"}


def project_mtime(folder: Path, limit: int = 20000) -> float:
    """When a project last changed: the newest file mtime inside it (hidden / cache folders skipped, at most ``limit``
    files looked at), falling back to the folder's own mtime."""
    import os
    best = 0.0
    n = 0
    try:
        for root, dirs, files in os.walk(folder):
            dirs[:] = [x for x in dirs if x not in PROJECT_MTIME_SKIP and not x.startswith(".")]
            for f in files:
                n += 1
                if n > limit:
                    break
                try:
                    best = max(best, os.stat(os.path.join(root, f)).st_mtime)
                except OSError:
                    pass
            if n > limit:
                break
    except OSError:
        pass
    if not best:
        try:
            best = folder.stat().st_mtime
        except OSError:
            best = 0.0
    return best


class LiveApp:
    def __init__(self, project_dir: str | Path, store: Optional[PrefsStore] = None):
        self.jobs = Jobs()
        try:  # housekeeping: temp files of crashed runs, old work folders, unused cache entries
            from .steps import cleanup_stale
            cleanup_stale()
        except Exception:  # noqa: BLE001 — never block the Studio on housekeeping
            pass
        self.setup: Any = None  # autosetup.Setup running in the background (serve); None in tests / --no-setup
        self.store = store or PrefsStore()
        try:  # the queue settings (Jobs & queue → Upload simultaneously / Exports in parallel) are yours, kept in prefs
            q = self.store.get().get("queue")
        except Exception:  # noqa: BLE001 — never block the Studio on a settings file
            q = None
        self._apply_queue(q)
        self.jobs.sync_upload_limit()
        if self.jobs.detach_uploads or self.jobs.detach_exports:
            # exports / uploads the background workers ran while no Studio was open: back in the job panel
            threading.Thread(target=self.jobs.reattach_workers, name="khordegir-reattach-workers", daemon=True).start()
        # When all jobs finish: Do nothing / Sleep / Shut down / Hibernate (power_after.py); ticks only in serve()
        from .power_after import AfterJobs
        self.after_jobs = AfterJobs(active=lambda: [r for r in self.jobs.window_view()["jobs"] if r["state"] in ("running", "queued")],
                                    ended=lambda: [r for r in self.jobs.window_view()["jobs"] if r["state"] not in ("running", "queued")],
                                    log=say_terminal)
        self.when_idle: Dict[str, Any] = {}  # "Restart / Update when finished": what waits for the running jobs
        self._beat_lock = threading.Lock()
        self._beat_timer: Optional[threading.Timer] = None
        self._load(project_dir)

    def _load(self, project_dir: str | Path) -> None:
        self.proj = load_project(project_dir, auto_lipsync=False)
        self.pdir = Path(self.proj["dir"]).resolve()
        from .script_md import write_script
        write_script(self.pdir)  # PRINCIPLES #24: script.md always matches video.yaml
        self.extra: Dict[str, Path] = {}
        self.beats = build_beats(self.proj, self.extra)
        old_state = getattr(self, "state", None)
        self.state = LiveState(len(self.beats), str(self.pdir))
        if old_state is not None:  # File → Open project keeps the Camera panel's live presenter state (and its seq)
            self.state.presenter = dict(old_state.presenter)
        ltr = "english" in str(self.proj.get("theme") or "").lower() or str(self.proj.get("lang") or "").lower().startswith("en")
        self.meta = {
            "title": self.proj.get("title") or self.pdir.name,
            "theme": self.proj.get("theme") or "khordegir-dark",
            "format": self.proj.get("format") or "16:9",
            "dir": "ltr" if ltr or not _looks_rtl(self.beats) else "rtl",
            "total": len(self.beats),
            "project": str(self.pdir),
            "projectId": prov.project_id(self.pdir),
            "name": self.pdir.name,
            "lan": lan_ip(),
        }
        try:  # Presenter Studio: the project's default look / layout, and calm timing (presenter_studio.py)
            from . import presenter_studio as _ps
            raw = self.proj.get("raw") or {}
            self.meta["presenter"] = {"initial": _ps.initial_state(raw), "calm": _ps.is_calm(raw),
                                      "hidden": self.proj.get("presenter") == "hidden",
                                      "plate": "/project/presenter/plate.png" if (self.pdir / "presenter" / "plate.png").is_file() else ""}
        except Exception as e:  # never block the Studio on it
            self.meta["presenter"] = {"error": str(e)}
        self.recorder = Recorder(self.pdir / "recordings", self.pdir)
        pf = str(self.prefs().get("folder") or "")
        if pf:
            f = Path(pf).expanduser()
            self.recorder.folder = f if f.is_absolute() else self.pdir / f
        self.meta["recordings"] = str(self.recorder.folder)
        # session restore: the beat the prompter + stage were on last time (never blank, never mid-recording state)
        snap = self.store.snapshot(self.pdir)
        try:
            b = int(snap.get("beat") or 1)
        except (TypeError, ValueError):
            b = 1
        if 1 < b <= self.state.total:
            self.state.beat = b
        try:
            self.store.touch_recent("project", self.pdir, str(self.meta["title"]))
        except OSError:
            pass  # a read-only home must not stop the studio

    # ---- studio helpers
    # Preferences live in ONE store in the user's config folder (prefs_store: ~/.khordegir/prefs.json, versioned,
    # atomic writes, migrated, merged with defaults). <project>/studio-prefs.json is only a mirror for the slide editor
    # (server.js reads its logo keys) and the one-time import of older setups.
    def prefs(self) -> Dict[str, Any]:
        return self.store.get(legacy=self.pdir / PREFS_FILE)

    def prefs_doc(self) -> Dict[str, Any]:
        doc = self.store.load(legacy=self.pdir / PREFS_FILE)
        return dict(self.prefs(), savedAt=doc.get("savedAt") or 0)

    def save_prefs(self, prefs: Dict[str, Any], saved_at: Any = None) -> None:
        p = {k: v for k, v in (prefs or {}).items() if k != "savedAt"}
        self.store.save(p, saved_at if isinstance(saved_at, (int, float)) and saved_at > 0 else None)
        try:
            atomic_write_json(self.pdir / PREFS_FILE, p)
        except OSError:
            pass

    # ---- last state (session restore) + recent
    def last_state(self) -> Dict[str, Any]:
        snap = self.store.snapshot(self.pdir)
        rec = str(snap.get("recording") or "")
        if rec and not (self.recorder.folder / Path(rec).name).is_file():
            snap["recording"] = ""  # the selected recording was deleted / moved: nothing to restore
        return {"project": str(self.pdir), "snapshot": snap, "recent": self._recent_unarchived()}

    def _recent_unarchived(self) -> List[Dict[str, Any]]:
        """The recent list without archived projects (File → Open project → Archive hides them here too)."""
        rec = self.store.recent()
        try:
            from . import projects_store as ps
            hidden = set()
            for parent in {str(Path(r["path"]).parent) for r in rec if r.get("kind") == "project"}:
                hidden |= ps.archived_paths(Path(parent))
        except Exception:  # noqa: BLE001 — the recent list is a nicety
            return rec
        return [r for r in rec if not (r.get("kind") == "project" and str(Path(r["path"]).resolve()) in hidden)]

    def remember_beat(self) -> None:
        """Save the current beat for the next launch, at most once a second (a burst of Next presses = one write)."""
        with self._beat_lock:
            if self._beat_timer is not None:
                return

            pdir = self.pdir

            def flush() -> None:
                with self._beat_lock:
                    self._beat_timer = None
                if self.pdir != pdir:  # the project changed meanwhile
                    return
                try:
                    self.store.save_snapshot(pdir, {"beat": self.state.beat})
                except OSError:
                    pass
            self._beat_timer = threading.Timer(1.0, flush)
            self._beat_timer.daemon = True
            self._beat_timer.start()

    def _apply_queue(self, q: Any) -> None:
        if not isinstance(q, dict):
            return
        for lane in ("export", "upload"):
            c = q.get(lane) if isinstance(q.get(lane), dict) else {}
            try:
                self.jobs.lanes.configure(lane, parallel=c.get("parallel"), limit=c.get("limit"))
            except (ValueError, TypeError):
                pass

    # ---- restart / update guard: never while an export (or an upload that runs in the Studio) would be cut off
    def busy_info(self) -> Dict[str, Any]:
        """What a restart / update of the Studio would end now: a take being recorded, and the blocking jobs (each with
        its step, % and ETA). Uploads in the background uploader are not in it: they go on by themselves."""
        rec = False
        try:
            rec = bool(getattr(self.recorder, "open", None))
        except Exception:  # noqa: BLE001
            pass
        from . import live_publish as _lp
        jobs = self.jobs.blocking() + _lp.publish_brief()  # + an upload of Channel → Publish (it runs in the Studio)
        lines = [f"{j.get('title') or 'Job'}: " + " · ".join(x for x in (
            f"step {j['stepNo']}/{j['stepsTotal']}" if (j.get("stepsTotal") or 1) > 1 else "", str(j.get("step") or ""),
            f"{float(j.get('pct') or 0):.0f}%", f"ETA {_mmss(j['eta'])}" if j.get("eta") is not None else "") if x) for j in jobs]
        why = "a take is being recorded" if rec else (
            f"an export is running ({lines[0]})" if len(jobs) == 1 else f"{len(jobs)} exports are running" if jobs else "")
        return {"busy": bool(rec or jobs), "recording": rec, "jobs": jobs, "lines": lines, "reason": why}

    def defer_until_idle(self, what: str, fn: Callable[[], Any], poll: float = 1.0) -> Dict[str, Any]:
        """"Restart / Update when finished": run ``fn`` once nothing records or exports (one pending action per
        ``what``; asking again replaces it). :meth:`cancel_when_idle` drops it."""
        token = uuid.uuid4().hex
        self.when_idle[what] = {"what": what, "since": time.time(), "token": token}

        def wait() -> None:
            while (self.when_idle.get(what) or {}).get("token") == token:
                if not self.busy_info()["busy"]:
                    self.when_idle.pop(what, None)
                    try:
                        fn()
                    except Exception as e:  # noqa: BLE001
                        say_terminal(f"{what} when finished failed: {error_text(e, tb=True)}")
                    return
                time.sleep(poll)
        threading.Thread(target=wait, name=f"khordegir-when-idle-{what}", daemon=True).start()
        return {"ok": True, "deferred": True, "what": what, **{k: v for k, v in self.busy_info().items() if k != "busy"}}

    def cancel_when_idle(self, what: str) -> bool:
        return self.when_idle.pop(what, None) is not None

    def when_idle_info(self) -> List[Dict[str, Any]]:
        return [{"what": w["what"], "since": w["since"]} for w in list(self.when_idle.values())]

    def remember_queue(self) -> None:
        """Keep the queue settings in the prefs (they apply to every project and the next Studio start)."""
        st = self.jobs.lanes.settings()
        prefs = dict(self.prefs())
        prefs["queue"] = {lane: {"parallel": st[lane]["parallel"], "limit": st[lane]["limit"]} for lane in st}
        self.save_prefs(prefs)

    def open_dir(self, path: str) -> None:
        """Open any project folder (the desktop app's File → Open project): the server — and every running or queued
        export / upload of other projects — keeps running."""
        target = Path(path).expanduser().resolve()
        if not ((target / "video.yaml").is_file() or (target / "video.yml").is_file()):
            raise ValueError(f"{target} is not a project (no video.yaml)")
        if target != self.pdir:
            self._switch(target)
        try:
            self.store.touch_recent("project", target)
        except Exception:  # noqa: BLE001 — the recent list is a nicety
            pass

    def open_recent(self, path: str) -> None:
        """Open a project (or the project of a recording) from the recent list — only paths the list holds."""
        p = str(Path(path).resolve())
        hit = next((r for r in self.store.recent() if r["path"] == p), None)
        if not hit:
            raise ValueError("not in the recent list (or it no longer exists)")
        target = Path(hit.get("project") or p) if hit["kind"] == "recording" else Path(p)
        if hit["kind"] == "recording":
            self.store.save_snapshot(target, {"recording": Path(p).name, "dialog": "export"})
        if target.resolve() != self.pdir:
            self._switch(target)
        elif hit["kind"] == "recording":
            self.store.touch_recent("recording", Path(p), project=target)

    def projects(self) -> List[Dict[str, Any]]:
        """The projects next to this one (videos/), newest first by their last change (``mtime``: the newest file in
        the folder, else the folder itself); pinned ones first, templates (``_new-video`` …, a leading ``_``) at the
        bottom. Each row carries what File → Open project shows: title, language, words / runtime estimate, playlist +
        episode number + status, thumbnail, pinned / archived (projects_store)."""
        from . import projects_store as ps
        videos = self.pdir.parent
        marks = ps.load_marks(videos)
        plidx = ps.playlist_index(videos.parent) if videos.name == "videos" else {}
        cur = Path(self.pdir).resolve()
        out = []
        for d in videos.iterdir():
            if ps.is_project(d):
                out.append(ps.describe(d, cur, marks, plidx, project_mtime(d)))
        out.sort(key=lambda p: (p["template"], not p["pinned"], -p["mtime"] if not p["template"] else 0, p["name"]))
        return out

    def projects_doc(self) -> Dict[str, Any]:
        from . import projects_store as ps
        return {"projects": self.projects(), "videos": str(self.pdir.parent), "store": ps.STORE_FILE,
                "statuses": ["planned", "scripted", "recorded", "exported", "published"]}

    def mark_project(self, name: str, action: str) -> Dict[str, Any]:
        """Archive / unarchive / pin / unpin a project next to this one (only a name list changes; no file moves)."""
        from . import projects_store as ps
        marks = ps.mark(self.pdir.parent, name, action)
        return {"ok": True, "archived": marks["archived"], "pinned": marks["pinned"],
                "current": name == self.pdir.name}

    def project_thumb(self, name: str) -> Optional[Path]:
        from . import projects_store as ps
        d = ps.check_name(self.pdir.parent, name)
        return ps.thumb_of(d)

    def reveal_project(self, name: str) -> Dict[str, Any]:
        """Open a project folder next to this one in the system file manager."""
        from . import projects_store as ps
        folder = ps.check_name(self.pdir.parent, name).resolve()
        cmd = ["explorer", str(folder)] if sys.platform == "win32" else ["open" if sys.platform == "darwin" else "xdg-open", str(folder)]
        try:
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)
        except OSError as e:
            return {"ok": False, "folder": str(folder), "error": f"could not open a file manager ({e.strerror or e})"}
        return {"ok": True, "folder": str(folder)}

    def open_project(self, name: str) -> None:
        target = (self.pdir.parent / name).resolve()
        if target.parent != self.pdir.parent.resolve() or not target.is_dir():
            raise ValueError(f"no project {name!r} next to {self.pdir.name}")
        self._switch(target)

    def _switch(self, target: Path) -> None:
        if self.recorder.recording:  # the take would end up with one project's beats and the other's slides
            raise ValueError("a take is being recorded — stop it before you open another project")
        self.extra = {}
        old = self.state
        self._load(target)
        # keep the SSE subscribers: move them onto the new state and tell them
        self.state._subs = old._subs
        self.state.seq = old.seq + 1
        self.state.apply("first")
        self.state.publish()  # always: "first" on a project already on beat 1 changed nothing and told no page

    def recordings(self) -> List[Dict[str, Any]]:
        d = self.recorder.folder
        if not d.is_dir():
            return []
        out = []
        for f in sorted(d.iterdir(), key=lambda f: f.stat().st_mtime, reverse=True):
            if f.suffix.lower() in (".webm", ".mp4", ".json") and not self.recorder.belongs(f):
                continue  # a shared recording folder: another project's take
            if f.name.endswith(".session.json"):
                base = f.name[: -len(".session.json")]
                try:
                    sess = json.loads(f.read_text(encoding="utf-8"))
                except ValueError:
                    continue
                out.append({"name": f.name, "bytes": sum((d / Path(str(x.get("name") or "")).name).stat().st_size
                                                         for x in sess.get("segments") or [] if (d / Path(str(x.get("name") or "")).name).is_file()),
                            "session": True, "parts": len(sess.get("segments") or []), "flags": len(sess.get("flags") or []),
                            "sidecar": True, "mp4": (d / f"{base}-final.mp4").is_file()})
            elif f.suffix in (".webm", ".mp4") and not f.name.endswith((".visuals.mp4", "-final.mp4", ".stitched.mp4", ".camera.webm", ".camera.mp4")) \
                    and not VOICE_OUT.search(f.name):
                out.append({"name": f.name, "bytes": f.stat().st_size, "sidecar": f.with_name(f.stem + ".beats.json").is_file(),
                            "mp4": f.with_suffix(".mp4").is_file(), "voice": f.with_name(f.stem + "-voice" + f.suffix).is_file(),
                            "ab": f.with_name(f.stem + ".voice-ab.mp3").is_file()})
        return out

    # ---- Best takes (best_take.py): Export → Best takes… scores every take of every beat of a flagged session
    def _session_file(self, name: str) -> Path:
        n = Path(str(name or "")).name
        f = self.recorder.folder / n
        if not n.endswith(".session.json") or not f.is_file():
            raise ValueError(f"no such session: {name!r}")
        if not self.recorder.belongs(f):
            raise ValueError(f"{f.name} was recorded for another project — open that project first")
        return f

    def best_take_info(self, name: str) -> Dict[str, Any]:
        from . import best_take as bt
        f = self._session_file(name)
        picks = bt.load(f)
        return {"session": f.name, "picks": picks, "stale": bt.is_stale(f, picks) if picks else False, "summary": bt.summary(picks)}

    def best_take_action(self, body: Dict[str, Any]) -> Dict[str, Any]:
        """{session, action: analyze | pick | use, beat, take, use, asr}"""
        from . import best_take as bt
        f = self._session_file(str(body.get("session") or ""))
        act = str(body.get("action") or "")
        if act == "analyze":
            args = ["best-take", str(f)] + (["--asr"] if body.get("asr") else [])
            return {"job": self.jobs.start(args, PKG_DIR.parent), "session": f.name}
        if act == "pick":
            take = body.get("take")
            picks = bt.set_pick(f, int(body.get("beat") or 0), None if take in (None, "", "auto") else str(take))
        elif act == "use":
            picks = bt.set_use(f, bool(body.get("use")))
        else:
            raise ValueError("action: analyze | pick | use")
        return {"session": f.name, "picks": picks, "stale": bt.is_stale(f, picks), "summary": bt.summary(picks)}

    def run_tool(self, tool: str, recording: str = "") -> str:
        if tool not in TOOLS:
            raise ValueError(f"unknown tool {tool!r}")
        rec = ""
        if "{r}" in TOOLS[tool]:
            f = (self.recorder.folder / Path(recording).name)
            if not f.is_file():
                raise ValueError(f"recording not found: {recording!r}")
            if not self.recorder.belongs(f):
                raise ValueError(f"{f.name} was recorded for another project — open that project first")
            rec = str(f)
        if rec:
            self._touch_recording(Path(rec))
        if tool == "music" and rec:
            rec = str(music_source(Path(rec)))
        args = [a.replace("{p}", str(self.pdir)).replace("{r}", rec) for a in TOOLS[tool]]
        if TOOLS[tool][0] == "finish":  # Preferences → Logo: watermark the finished MP4; → Voice: Podcast voice first
            args += ["--project", str(self.pdir)]  # the expectation: finish refuses a take of another project
            args += watermark.cli_args(watermark.from_prefs(self.prefs(), self.pdir))
            args += branding.cli_args(branding.from_prefs(self.prefs(), self.pdir))  # → Channel branding: intro / lower-third / end
            args += natural_look.cli_args(natural_look.from_prefs(self.prefs()))  # Export → Gentle room & echo reduction
            args += voice_enhance.cli_args(voice_enhance.from_prefs(self.prefs()), "--voice")
            args += music_lib.cli_args(music_lib.from_prefs(self.prefs(), self.pdir), "--music")  # → Music: under the voice, last
        if TOOLS[tool][0] == "music":  # the Music settings apply whether or not Finish uses them
            args += music_lib.cli_args(music_lib.settings_from_prefs(self.prefs(), self.pdir), "--track")
        if TOOLS[tool][0] == "enhance-voice":  # the Voice settings apply whether or not Finish uses them
            args += voice_enhance.cli_args(voice_enhance.settings_from_prefs(self.prefs()), "--preset")
        if args[0] in RESUMABLE and "--preview" not in args:
            # resumable tools run as ONE job of the job panel (steps, %, ETA, Resume / Retry step / Start over)
            title = TOOL_LABELS.get(tool, tool) + (f" · {Path(rec).name}" if rec else f" · {self.pdir.name}")
            return self.jobs.start_chain([{"label": title, "args": args, "required": True}], PKG_DIR.parent, title=title)
        return self.jobs.start(args, PKG_DIR.parent)

    # ---- Export… (one dialog: source, video, voice, music, logo, extras, output → one chained job)
    EXTRAS = ("stills", "cues", "build", "golden")
    CRF = {"best": 15, "high": 18, "upload": 21, "smallest": 21, "small": 23}  # = perf.QUALITY (smallest: AV1/HEVC)

    def provenance(self, name: str, deep: bool = False) -> Dict[str, Any]:
        """For the Export dialog: which project the take belongs to (from its own sidecar / session) and whether its
        recorded picture shows that project's slides. ``deep``: check the frames of a legacy take (cached in its sidecar)."""
        n = Path(str(name or "")).name
        rec = self.recorder.folder / n
        if not n or not rec.is_file():
            raise ValueError(f"recording not found: {name!r}")
        out: Dict[str, Any] = {"recording": n, "open": prov.identity(self.pdir)}
        try:
            own, where = prov.recorded_project(rec)
        except prov.ProvenanceError as e:
            return dict(out, ok=False, conflict=True, error=str(e))
        if own is None:
            return dict(out, ok=False, error=f"{n} does not say which project it was recorded for", where="")
        out.update(prov.identity(own), where=where, ok=True, mine=own == self.pdir)
        if own != self.pdir:
            return dict(out, conflict=True, error=f"{n} was recorded for \"{own.name}\", not \"{self.pdir.name}\" — open {own.name} to export it")
        has_pic = finish_mod.session_has_video(rec) if rec.name.endswith(".session.json") else finish_mod.has_video(rec)
        out["hasVideo"] = has_pic
        out["picture"] = prov.check_picture(rec, own, deep=deep) if has_pic else {"verdict": "voice", "by": ""}
        if out["picture"].get("verdict") == "mismatch":
            out["message"] = prov.mismatch_message(rec, own, out["picture"])
        return out

    # ---- Export… (one dialog: source, video, voice, music, logo, extras, output → one chained job)
    EXTRAS = ("stills", "cues", "build", "golden")
    CRF = {"best": 15, "high": 18, "upload": 21, "smallest": 21, "small": 23}  # = perf.QUALITY (smallest: AV1/HEVC)

    def export(self, body: Dict[str, Any]) -> Dict[str, Any]:
        """Run everything the Export dialog chose as ONE job: ``khordegir finish`` (voice → logo → music in that one
        run, from the prefs) then the chosen extras. ``body``: {prefs?, recording, crisp, quality, name, extras}.
        The prefs in the body are saved first, so the export and the Preferences dialog always share one truth.

        The project is the take's OWN (its sidecar / session file), and it must be the open one; the extras are made
        for that project. As recorded, a take whose picture is known to show another project's slides is refused here
        (the dialog offers "Re-render slides from <project>"); a legacy take is checked by ``finish`` before it writes."""
        if isinstance(body.get("prefs"), dict):
            self.save_prefs(body["prefs"])
        prefs = self.prefs()
        rec_name = Path(str(body.get("recording") or "")).name
        if not rec_name:
            raise ValueError("choose what to export: no recording yet — record a take first")
        rec = self.recorder.folder / rec_name
        if not rec.is_file():
            raise ValueError(f"recording not found: {rec_name!r}")
        try:
            tproj = prov.take_project(rec, self.pdir)
        except prov.ProvenanceError as e:
            raise ValueError(str(e)) from None
        crisp = bool(body.get("crisp"))
        if crisp and not rec_name.endswith(".session.json") and not rec.with_name(rec.stem + ".beats.json").is_file():
            raise ValueError(f"{rec_name} has no beat timings (.beats.json), so its slides cannot be re-rendered — export it as recorded")
        if not crisp:
            pic = prov.check_picture(rec, tproj, deep=False)
            if pic.get("verdict") == "mismatch":
                raise ValueError(prov.mismatch_message(rec, tproj, pic))
        self._touch_recording(rec)
        # export profile (brand preset): global prefs ⊕ the profile ⊕ this project's own settings
        from . import profiles as _profiles
        prefs, prof = _profiles.effective_prefs(prefs, tproj, str(body.get("profile") or "auto"))
        quality = str(body.get("quality") or prefs.get("exportQuality") or "smallest")
        if quality not in self.CRF:
            quality = "smallest"
        crf = self.CRF[quality]
        stem = re.sub(r"[^\w.\- ]+", "_", str(body.get("name") or "")).strip(" .")
        stem = re.sub(r"\.mp4$", "", stem, flags=re.I)
        out = self.recorder.folder / f"{stem}.mp4" if stem else None
        if out is not None and out.resolve() == rec.resolve():
            raise ValueError("the output name is the recording itself — choose another file name")
        if out is not None and out.is_file() and (out.with_name(out.stem + ".beats.json").is_file() or VOICE_OUT.search(out.name) is None
                                                  and any(x["name"] == out.name for x in self.recordings())):
            raise ValueError(f"{out.name} is one of your raw takes — choose another file name so it is not overwritten")
        args = ["finish", str(rec), "--quality", quality, "--crf", str(crf), "--project", str(tproj), "--profile", "none"]  # profile applied above
        if crisp:
            args.append("--rerender")
        if out is not None:
            args += ["-o", str(out)]
        args += watermark.cli_args(watermark.from_prefs(prefs, tproj))
        args += branding.cli_args(branding.from_prefs(prefs, tproj))  # crest intro / lower-third / end screen (branding.py)
        args += natural_look.cli_args(natural_look.from_prefs(prefs))  # gentle room & echo reduction (natural_look.py)
        vf = None
        if body.get("voiceFile"):  # your own enhanced voice (Adobe Podcast …) instead of the built-in clean-up
            vf = voice_file.find_enhanced(rec)
            if not vf:
                raise ValueError(f"no enhanced voice file for {rec_name} yet — add it in the External voice section first")
            lufs = body.get("voiceFileLufs", -16)
            args += ["--voice-file", str(vf), "--voice-file-lufs", "off" if lufs in (None, "off", False) else f"{float(lufs):g}"]
        else:
            args += voice_enhance.cli_args(voice_enhance.from_prefs(prefs), "--voice")
        args += music_lib.cli_args(music_lib.from_prefs(prefs, tproj), "--music")
        steps = [{"label": "Finish → MP4" + (" (slides re-rendered crisp from " + tproj.name + ")" if crisp else ""), "args": args, "required": True}]
        labels = {"stills": "Contact sheet + slides PDF", "cues": "Sound-cue sheet + edit list", "build": "Slide clips + steps.json + prompter",
                  "golden": "Reproducibility check (golden)"}
        for x in body.get("extras") or []:
            if x in self.EXTRAS:
                steps.append({"label": labels[x], "args": [a.replace("{p}", str(tproj)) for a in TOOLS[x]]})
        if out is None:
            if rec_name.endswith(".session.json"):
                out = rec.with_name(rec_name[: -len(".session.json")] + ("-crisp-final.mp4" if crisp else "-final.mp4"))
            else:
                out = rec.with_name(rec.stem + "-final.mp4") if rec.suffix.lower() == ".mp4" else rec.with_suffix(".mp4")
        pub = self._export_publish_step(body, tproj, out, rec)
        if pub:
            steps.append(pub)
        info = {"out": str(out), "outName": out.name, "folder": str(self.recorder.folder), "recording": rec_name,
                "profile": prof.get("badge", ""), "profileId": prof.get("id", ""),
                "voiceFile": vf.name if vf else "", **prov.identity(tproj),
                "music": bool(music_lib.from_prefs(prefs, tproj)), "branding": branding.describe(branding.from_prefs(prefs, tproj)), "extras": [s["label"] for s in steps[1:]],
                "publish": pub["publish"] if pub else None,
                # Export when plugged in (the button, or the setting exportWhenPlugged): on battery it waits for the charger
                "whenPlugged": bool(body.get("whenPlugged") if body.get("whenPlugged") is not None else prefs.get("exportWhenPlugged"))}
        jid = self.jobs.start_chain(steps, PKG_DIR.parent, {"export": info})
        from . import plugged
        return {"job": jid, **info, "power": plugged.state()}

    def _export_publish_step(self, body: Dict[str, Any], tproj: Path, out: Path,
                             rec: Optional[Path] = None) -> Optional[Dict[str, Any]]:
        """Export → Upload + schedule on YouTube as the LAST step of the same resumable chain: the finished MP4 goes
        straight to ``khordegir publish`` (pre-flight on the real file → resumable upload → captions → thumbnail →
        playlist → schedule → processing). Everything that would stop it later is checked NOW, before a long export:
        YouTube connected, the episode's youtube: block valid, not already on the channel, and the slot parseable."""
        want = body.get("publish")
        if not want:
            return None
        if not isinstance(want, dict):
            want = {}
        from . import youtube as yt
        if not yt.token_file().is_file():
            raise ValueError("Upload after export needs your YouTube channel — connect it once (Channel → Connect YouTube), then export again")
        prev = yt.upload_record(Path(tproj))
        force = bool(want.get("force"))
        if prev.get("video_id") and prev.get("complete", True) and not force:
            raise ValueError(f"this episode is already on YouTube ({prev.get('url')}) — untick “Upload + schedule” or tick “upload a second copy”")
        when = str(want.get("when") or "").strip()
        try:
            meta = yt.gather(Path(tproj), None, when or None, None, None)
        except (yt.YouTubeError, FileNotFoundError) as e:
            meta = None
            if "video" not in str(e).lower() and "mp4" not in str(e).lower():
                raise ValueError(f"Upload after export: {e}") from None
        except ValueError as e:
            raise ValueError(f"Upload after export: the publish time is not valid — {e}") from None
        args = ["publish", str(tproj), "--video", str(out)]
        if when:
            args += ["--when", when]
        if force:
            args.append("--force")
        slot = (meta or {}).get("publish_at") or ""
        return {"label": "Upload + schedule on YouTube" + (f" ({slot})" if slot else ""), "args": args, "required": True,
                "publish": {"when": when or "next free slot", "publish_at": slot, "privacy": (meta or {}).get("privacy", "")}}

    # ---- export profiles (brand presets) — see profiles.py
    def profiles_info(self) -> Dict[str, Any]:
        from . import profiles as _pf
        doc = _pf.load()
        r = _pf.resolve(self.pdir, "auto", doc)
        ov = _pf.overrides(self.pdir)
        eff = dict(_pf.prefs_from_profile(r["profile"]), **ov)
        return {"profiles": [{"id": k, **v} for k, v in doc["profiles"].items()], "map": doc["map"],
                "current": {"id": r["id"], "auto": r["auto"], "badge": r["badge"], "reason": r.get("reason", ""),
                            "chosen": doc["projects"].get(str(Path(self.pdir).resolve()), "auto")},
                "effective": eff, "overrides": ov, "keys": sorted(set(_pf.PREFS_KEYS.values()))}

    def profiles_action(self, body: Dict[str, Any]) -> Dict[str, Any]:
        """use | override | reset | create | duplicate | rename | update | delete | import | export | map."""
        from . import profiles as _pf
        a = str(body.get("action") or "")
        pid = str(body.get("id") or "")
        if a == "use":  # this project's profile (auto = detect from the language)
            _pf.set_project_override(self.pdir, pid or "auto")
            return {}
        if a == "override":
            _pf.set_override(self.pdir, str(body["key"]), body.get("value"))
            return {}
        if a == "reset":
            _pf.clear_overrides(self.pdir)
            return {}
        if a == "create":
            return {"id": _pf.create(str(body.get("name") or "New profile"))}
        if a == "duplicate":
            return {"id": _pf.duplicate(pid, body.get("name"))}
        if a == "rename":
            _pf.rename(pid, str(body.get("name") or pid))
            return {}
        if a == "update":
            _pf.update(pid, **(body.get("fields") or {}))
            return {}
        if a == "delete":
            _pf.delete(pid)
            return {}
        if a == "import":
            return {"id": _pf.import_json(body.get("data"))}
        if a == "export":
            return {"file": _pf.export_json(pid)}
        if a == "map":
            _pf.set_language(str(body.get("lang") or ""), pid)
            return {}
        if a == "unmap":
            _pf.unmap(str(body.get("lang") or ""))
            return {}
        if a == "map_reset":  # Preferences → Profiles → Reset to defaults
            _pf.reset_map()
            return {}
        raise ValueError(f"unknown profiles action {a!r}")

    # ---- external voice round-trip (Adobe Podcast Enhance …) — always a recording of THIS project
    def own_recording(self, name: str) -> Path:
        n = Path(str(name or "")).name
        f = self.recorder.folder / n
        if not n or not f.is_file() or not (n.endswith(".session.json") or f.suffix.lower() in (".webm", ".mp4", ".m4a", ".wav")):
            raise ValueError(f"recording not found: {name!r}")
        if not self.recorder.belongs(f):
            raise ValueError(f"{n} was recorded for another project — open that project first")
        return f

    def voice_extract(self, body: Dict[str, Any]) -> Dict[str, Any]:
        rec = self.own_recording(str(body.get("recording") or ""))
        q = str(body.get("quality") or "flac24")   # flac24 | flac16 | wav24 | wav16 | mp3320 | mp3192 (old clients: bits 24|16 = WAV)
        if body.get("bits") and not body.get("quality"):
            q = "wav" + ("16" if str(body.get("bits")) == "16" else "24")
        fmt = next((f for f in voice_file.EXPORT_FORMATS if q.startswith(f)), "flac")
        num = q[len(fmt):]
        out = voice_file.export_name(rec, fmt)
        args = ["extract-voice", str(rec), "--format", fmt, "-o", str(out)]
        if fmt == "mp3":
            args += ["--bitrate", str(max(64, min(320, int(num)))) if num.isdigit() else "320"]
        else:
            args += ["--bits", "16" if num == "16" else "24"]
        args += ["--mono"] if body.get("mono") else []
        self._touch_recording(rec)
        info = {"out": str(out), "outName": out.name, "folder": str(self.recorder.folder), "url": voice_file.ADOBE_URL, "hint": voice_file.ADOBE_HINT}
        return {"job": self.jobs.start_chain([{"label": "Voice for external enhance → " + out.name, "args": args, "required": True}],
                                             PKG_DIR.parent, {"extract": info}), **info}

    def voice_info(self, name: str, check: bool = False) -> Dict[str, Any]:
        rec = self.own_recording(name)
        vf = voice_file.find_enhanced(rec)
        exp = voice_file.find_export(rec)
        out: Dict[str, Any] = {"recording": rec.name, "enhanced": vf.name if vf else "", "exported": exp.name if exp else "",
                               "hint": voice_file.ADOBE_HINT, "url": voice_file.ADOBE_URL}
        if vf and check:
            import tempfile
            try:
                with tempfile.TemporaryDirectory(prefix="kh-vcheck-") as td:
                    out["check"] = voice_file.check(voice_file.source_audio(rec, Path(td)), vf)
            except (RuntimeError, ValueError, OSError, subprocess.CalledProcessError) as e:
                out["check"] = {"error": str(e)}
        return out

    def save_voice_file(self, name: str, filename: str, stream: Any, n: int) -> Dict[str, Any]:
        """The enhanced file from the user, streamed to ``<take>-voice-enhanced<ext>`` next to the take."""
        rec = self.own_recording(name)
        ext = Path(filename or "").suffix.lower()
        if ext not in voice_file.AUDIO_EXTS:
            raise ValueError("the enhanced voice must be an audio file: " + ", ".join(voice_file.AUDIO_EXTS))
        if n <= 0 or n > 2 << 30:
            raise ValueError("the file is empty or larger than 2 GB")
        dst = voice_file.enhanced_name(rec, ext)
        tmp = dst.with_name(".upload-" + dst.name)
        left = n
        with tmp.open("wb") as fh:
            while left > 0:
                chunk = stream.read(min(1 << 20, left))
                if not chunk:
                    break
                fh.write(chunk); left -= len(chunk)
        if left:
            tmp.unlink(missing_ok=True)
            raise ValueError("the upload was cut off")
        for e in voice_file.AUDIO_EXTS:  # one enhanced file per take: an older one in another format goes
            old = voice_file.enhanced_name(rec, e)
            if old != dst and old.is_file():
                old.unlink()
        os.replace(tmp, dst)
        return self.voice_info(rec.name, check=True)

    def _touch_recording(self, f: Path) -> None:
        try:
            self.store.touch_recent("recording", f, f.name.replace(".session.json", " (session)"), self.pdir)
            self.store.save_snapshot(self.pdir, {"recording": f.name})
        except OSError:
            pass

    def reveal(self, what: str = "") -> Dict[str, Any]:
        """Open the recordings folder (or the project folder) in the system file manager — the server runs on the
        user's own computer. Only these two folders can be opened."""
        folder = self.pdir if what == "project" else self.recorder.folder
        folder.mkdir(parents=True, exist_ok=True)
        if sys.platform == "win32":
            cmd = ["explorer", str(folder)]
        elif sys.platform == "darwin":
            cmd = ["open", str(folder)]
        else:
            cmd = ["xdg-open", str(folder)]
        try:
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)
        except OSError as e:
            return {"ok": False, "folder": str(folder), "error": f"could not open a file manager ({e.strerror or e})"}
        return {"ok": True, "folder": str(folder)}

    # ---- Podcast voice (Preferences → Voice)
    def voice_status(self) -> Dict[str, Any]:
        """What Enhance voice would use here (ML backends, GPU) — shown in Preferences → Voice."""
        try:
            st = voice_enhance.status()
        except RuntimeError as e:
            return {"ok": False, "error": str(e)}
        return {"ok": True, **st}

    # ---- Normalize only: instant A/B of an excerpt (Preferences → Voice, Export → Podcast voice)
    NORM_PREVIEW_DIR = ".voice-preview"  # <recordings>/.voice-preview: cached excerpts (served under /recordings/)
    NORM_PREVIEW_KEEP = 24               # newest previews kept; older ones are removed
    _norm_lock = threading.Lock()

    def voice_norm_preview(self, body: Dict[str, Any]) -> Dict[str, Any]:
        """``body``: {recording, start? (s, or "auto" = the part with the most speech), seconds? (5-30, default 25),
        lufs? / truePeak? (default: Preferences → Voice), warm? (only measure the take, render nothing)}. The take's loudness is measured ONCE (whole take, cached by
        its size + mtime), then only the excerpt is cut, gained and measured: Original (untouched) + Normalized (the
        whole take's gain, exactly what the export does), both under /recordings/.voice-preview/. Cached by settings."""
        name = Path(str(body.get("recording") or "")).name
        if not name:
            raise ValueError("choose a take first — no recording yet")
        if name.endswith(".session.json"):
            raise ValueError("the normalize preview plays one take — pick a take (not a flagged session)")
        f = self.recorder.folder / name
        if not f.is_file():
            raise ValueError(f"recording not found: {name!r}")
        if not self.recorder.belongs(f):
            raise ValueError(f"{name} was recorded for another project — open that project first")
        prefs = self.prefs()
        lufs = voice_enhance._f(body.get("lufs", prefs.get("voiceLufs")), voice_enhance.DEFAULT_LUFS)
        lufs = round(min(max(lufs, voice_enhance.LUFS_RANGE[0]), voice_enhance.LUFS_RANGE[1]), 1)
        ceil = voice_enhance.norm_ceiling(body.get("truePeak", prefs.get("voiceTruePeak", voice_enhance.NORM_TP)))
        seconds = round(min(30.0, max(5.0, voice_enhance._f(body.get("seconds"), voice_enhance.PREVIEW_SECONDS))), 1)
        st = body.get("start")
        start = None if st in (None, "", "auto") else max(0.0, round(voice_enhance._f(st, 0.0), 2))
        d = self.recorder.folder / self.NORM_PREVIEW_DIR
        d.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        stat = f.stat()
        take_key = hashlib.sha1(f"{name}|{stat.st_size}|{stat.st_mtime_ns}|{seconds}".encode()).hexdigest()[:16]
        with self._norm_lock:  # one at a time: a double click must not render the same excerpt twice
            scan_f = d / f"scan-{take_key}.json"
            scan = None
            if scan_f.is_file():
                try:
                    scan = json.loads(scan_f.read_text(encoding="utf-8"))
                except ValueError:
                    scan = None
            if not scan:
                scan = voice_enhance.scan_take(f, seconds)
                atomic_write_json(scan_f, scan)
            if body.get("warm"):  # the dialog showed the panel: measure the take now, so the first preview is instant
                return {"warm": True, "recording": name, "take": scan, "ms": round((time.time() - t0) * 1000)}
            key = hashlib.sha1(f"{take_key}|{start}|{lufs}|{ceil}".encode()).hexdigest()[:16]
            res_f = d / f"{key}.json"
            cached = False
            res = None
            if res_f.is_file() and (d / f"{key}.orig.wav").is_file() and (d / f"{key}.norm.wav").is_file():
                try:
                    res, cached = json.loads(res_f.read_text(encoding="utf-8")), True
                except ValueError:
                    res = None
            if res is None:
                res = voice_enhance.normalize_preview(f, d, start=start, seconds=seconds, target_lufs=lufs, true_peak=ceil,
                                                      scan=scan, stem=key)
                res = {k: v for k, v in res.items() if k not in ("original", "normalized")}
                atomic_write_json(res_f, res)
            for x in (res_f, d / f"{key}.orig.wav", d / f"{key}.norm.wav"):  # most recently used = kept longest
                try:
                    os.utime(x)
                except OSError:
                    pass
            self._prune_norm_previews(d)
        base = "/recordings/" + quote(self.NORM_PREVIEW_DIR) + "/"
        return {**res, "recording": name, "cached": cached, "ms": round((time.time() - t0) * 1000),
                "original": base + f"{key}.orig.wav", "normalized": base + f"{key}.norm.wav", "key": key}

    # ---- Export → 🎧 Listen to the mix: the excerpt as the finished MP4 will sound (voice preset + loudness + music)
    MIX_PREVIEW_DIR = ".mix-preview"  # <recordings>/.mix-preview (served under /recordings/)
    MIX_PREVIEW_KEEP = 16
    _mix_lock = threading.Lock()

    def mix_preview(self, body: Dict[str, Any]) -> Dict[str, Any]:
        """``body``: {recording, start? (s, or "auto"/None = the part with the most speech), seconds? (5-120, default 30),
        prefs? (the Export page's current settings — applied, NOT saved), profile?, voiceFile? (use the enhanced voice
        file), voiceFileLufs?}. Uses exactly the settings Export would use (prefs ⊕ export profile ⊕ project overrides);
        a session plays its parts stitched at their flags. Cached by take + window + every setting that changes the sound."""
        from . import mix_preview as mp
        from . import profiles as _profiles
        name = Path(str(body.get("recording") or "")).name
        if not name:
            raise ValueError("choose a take first — no recording yet")
        rec = self.recorder.folder / name
        if not rec.is_file():
            raise ValueError(f"recording not found: {name!r}")
        try:
            tproj = prov.take_project(rec, self.pdir)
        except prov.ProvenanceError as e:
            raise ValueError(str(e)) from None
        prefs = dict(self.prefs())
        if isinstance(body.get("prefs"), dict):
            prefs.update(body["prefs"])
        prefs, _prof = _profiles.effective_prefs(prefs, tproj, str(body.get("profile") or "auto"))
        voice = voice_enhance.from_prefs(prefs)
        vf, vf_lufs = None, None
        if body.get("voiceFile"):
            vf = voice_file.find_enhanced(rec)
            if not vf:
                raise ValueError(f"no enhanced voice file for {name} yet — add it in the External voice section first")
            lu = body.get("voiceFileLufs", -16)
            vf_lufs = None if lu in (None, "off", False) else float(lu)
            voice = None
        music = music_lib.from_prefs(prefs, tproj)
        seconds = round(min(mp.SECONDS_RANGE[1], max(mp.SECONDS_RANGE[0], voice_enhance._f(body.get("seconds"), mp.SECONDS))), 1)
        st = body.get("start")
        start = None if st in (None, "", "auto") else max(0.0, round(voice_enhance._f(st, 0.0), 2))
        d = self.recorder.folder / self.MIX_PREVIEW_DIR
        d.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        with self._mix_lock:  # one render at a time: a burst of slider moves renders the last settings only once each
            with tempfile.TemporaryDirectory(prefix="kh-mixsrc-") as td:
                src = voice_file.source_audio(rec, Path(td))  # a session: its parts stitched at the flags
                stat = rec.stat()
                take_key = hashlib.sha1(f"{name}|{stat.st_size}|{stat.st_mtime_ns}".encode()).hexdigest()[:16]
                scan_f = d / f"scan-{take_key}.json"
                scan = None
                if scan_f.is_file():
                    try:
                        scan = json.loads(scan_f.read_text(encoding="utf-8"))
                    except ValueError:
                        scan = None
                if not scan or abs(float(scan.get("seconds") or 0) - seconds) > 0.01:
                    scan = voice_enhance.scan_take(src, seconds)
                    atomic_write_json(scan_f, scan)
                key = hashlib.sha1(f"{take_key}|{start}|{seconds}|{mp.settings_key(voice, vf, vf_lufs, music)}".encode()).hexdigest()[:16]
                res_f = d / f"{key}.json"
                res, cached = None, False
                if res_f.is_file() and all((d / f"{key}.{k}.wav").is_file() for k in ("orig", "voice", "mix")):
                    try:
                        res, cached = json.loads(res_f.read_text(encoding="utf-8")), True
                    except ValueError:
                        res = None
                if res is None:
                    res = mp.render(src, d, start=start, seconds=seconds, voice=voice, voice_file=vf, voice_file_lufs=vf_lufs,
                                    music=music, scan=scan, stem=key)
                    res.pop("files", None)
                    atomic_write_json(res_f, res)
            for x in [res_f] + [d / f"{key}.{k}.wav" for k in ("orig", "voice", "mix")]:
                try:
                    os.utime(x)
                except OSError:
                    pass
            self._prune_mix_previews(d)
        base = "/recordings/" + quote(self.MIX_PREVIEW_DIR) + "/"
        return {**res, "recording": name, "cached": cached, "key": key, "ms": round((time.time() - t0) * 1000),
                "urls": {k: base + f"{key}.{k}.wav" for k in ("orig", "voice", "mix")},
                "settings": {"voice": voice, "voiceFile": vf.name if vf else "", "voiceFileLufs": vf_lufs,
                             "music": {k: v for k, v in music.items() if k != "project"} if music else None}}

    def _prune_mix_previews(self, d: Path) -> None:
        heads = sorted((x for x in d.glob("*.json") if not x.name.startswith("scan-")), key=lambda x: x.stat().st_mtime, reverse=True)
        for old in heads[self.MIX_PREVIEW_KEEP:]:
            for x in [old] + [d / f"{old.stem}.{k}.wav" for k in ("orig", "voice", "mix")]:
                try:
                    x.unlink()
                except OSError:
                    pass
        for old in sorted(d.glob("scan-*.json"), key=lambda x: x.stat().st_mtime, reverse=True)[self.MIX_PREVIEW_KEEP:]:
            try:
                old.unlink()
            except OSError:
                pass

    def _prune_norm_previews(self, d: Path) -> None:
        heads = sorted((x for x in d.glob("*.json") if not x.name.startswith("scan-")), key=lambda x: x.stat().st_mtime, reverse=True)
        for old in heads[self.NORM_PREVIEW_KEEP:]:
            for x in (old, d / f"{old.stem}.orig.wav", d / f"{old.stem}.norm.wav"):
                try:
                    x.unlink()
                except OSError:
                    pass
        scans = sorted(d.glob("scan-*.json"), key=lambda x: x.stat().st_mtime, reverse=True)
        for old in scans[self.NORM_PREVIEW_KEEP:]:
            try:
                old.unlink()
            except OSError:
                pass

    # ---- sound check (Studio → Record → Sound check)
    def sound_check(self, data: bytes, silence: float = 5.0, channel: str = "auto") -> Dict[str, Any]:
        """Analyse a sound check the Studio recorded (WAV: ``silence`` s of room tone, then speech), save its room tone
        next to the takes (``room-tone.wav`` + a stamped copy, the denoiser's noise profile) and the report."""
        from . import soundcheck
        if not data or len(data) > 64 << 20:
            raise ValueError("the sound check is empty or larger than 64 MB")
        d = self.recorder.folder / ".soundcheck"
        d.mkdir(parents=True, exist_ok=True)
        wav = d / "soundcheck.wav"
        wav.write_bytes(data)
        rep = soundcheck.analyze(wav, max(1.0, min(15.0, float(silence))), channel if channel in soundcheck.CHANNELS else "auto", d / "room-tone.wav")
        rep = soundcheck.save_room_tone(self.recorder.folder, rep)
        (d / "last.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
        return rep

    def last_sound_check(self) -> Dict[str, Any]:
        f = self.recorder.folder / ".soundcheck" / "last.json"
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    # ---- background music (Preferences → Music)
    def music_list(self) -> List[Dict[str, Any]]:
        out = []
        for t in music_lib.library(self.pdir):
            row = {k: t.get(k, "") for k in ("id", "title", "artist", "mood", "use", "license", "page", "source")}
            for k in ("neutral", "duration"):  # neutral = how quietly it sits under speech (0-100), for the Export picker
                if isinstance(t.get(k), (int, float)):
                    row[k] = t[k]
            out.append(row)
        return out

    def music_file(self, track: str) -> Path:
        return Path(music_lib.resolve(track, self.pdir)["path"])

    # ---- Presenter Studio (presenter_studio.py, live_ui/presenter/*)
    def save_plate(self, data: bytes) -> Dict[str, Any]:
        """Calibrate wall: the clean plate (PNG of the empty wall) for this project → <project>/presenter/plate.png."""
        if not data.startswith(b"\x89PNG") or len(data) > 20 << 20:
            raise ValueError("expected a PNG image of the empty wall")
        d = self.pdir / "presenter"
        d.mkdir(parents=True, exist_ok=True)
        from .steps import atomic_write_bytes
        atomic_write_bytes(d / "plate.png", data)
        url = "/project/presenter/plate.png?v=%d" % int(time.time())
        if isinstance(self.meta.get("presenter"), dict):
            self.meta["presenter"]["plate"] = url
        self.state.set_presenter({"plate": url})
        return {"plate": url, "file": str(d / "plate.png")}

    def save_plate_noise(self, data: bytes) -> Dict[str, Any]:
        """Calibrate room: the empty room's per-pixel sensor noise (grey PNG, value = σ × 4) → presenter/plate-noise.png.
        Posted just before the plate, so the stage that reloads the plate finds its noise map beside it (dark room key)."""
        if not data.startswith(b"\x89PNG") or len(data) > 20 << 20:
            raise ValueError("expected a PNG noise map")
        d = self.pdir / "presenter"
        d.mkdir(parents=True, exist_ok=True)
        from .steps import atomic_write_bytes
        atomic_write_bytes(d / "plate-noise.png", data)
        return {"noise": "/project/presenter/plate-noise.png?v=%d" % int(time.time()), "file": str(d / "plate-noise.png")}

    def save_plate_meta(self, data: bytes) -> Dict[str, Any]:
        """Scan background: which camera made the scan and at what size ({cam: {label, w, h}, luma, at}) →
        presenter/plate.json beside the plate. Every stage compares it with its own camera and ignores a scan made with
        another one ("Background scan out of date — re-scan"). Posted just before the plate."""
        if len(data) > 64 << 10:
            raise ValueError("plate meta too large")
        meta = json.loads(data or b"{}")
        if not isinstance(meta, dict):
            raise ValueError("expected a JSON object")
        cam = meta.get("cam") if isinstance(meta.get("cam"), dict) else {}
        clean = {"cam": {"label": str(cam.get("label", ""))[:200], "w": int(cam.get("w") or 0), "h": int(cam.get("h") or 0)},
                 "luma": float(meta.get("luma") or 0), "at": int(meta.get("at") or 0)}
        d = self.pdir / "presenter"
        d.mkdir(parents=True, exist_ok=True)
        from .steps import atomic_write_bytes
        atomic_write_bytes(d / "plate.json", json.dumps(clean).encode())
        return {"meta": clean}

    def clear_plate(self) -> Dict[str, Any]:
        """Camera panel → Reset / Forget the scan: remove the background scan (plate + noise map) of this project, so
        the cutout no longer compares against an empty room that may be stale."""
        d = self.pdir / "presenter"
        removed = []
        for name in ("plate.png", "plate-noise.png", "plate.json"):
            f = d / name
            if f.is_file():
                f.unlink()
                removed.append(name)
        if isinstance(self.meta.get("presenter"), dict):
            self.meta["presenter"]["plate"] = ""
        self.state.set_presenter({"plate": ""})
        return {"removed": removed}

    def presenter_info(self) -> Dict[str, Any]:
        from . import presenter_studio as _ps
        sets = []
        for sj in sorted(_ps.SETS_DIR.glob("*/set.json")):
            try:
                m = json.loads(sj.read_text(encoding="utf-8"))
                sets.append({"id": m.get("id") or sj.parent.name, "name": m.get("name") or sj.parent.name,
                             "thumb": f"/assets/presenter/sets/{sj.parent.name}/thumb.jpg"})
            except (OSError, ValueError):
                continue
        return {"looks": _ps.presets_for_ui(), "sets": sets, "state": dict(self.state.presenter),
                "meta": self.meta.get("presenter") or {}}

    def save_music(self, name: str, data: bytes) -> Dict[str, Any]:
        """Store an uploaded track in ``<project>/music/`` — it shows up in the picker as project:<file>."""
        fn = re.sub(r"[^\w.\- ]+", "_", Path(name or "").name).strip() or "track"
        if Path(fn).suffix.lower() not in music_lib.AUDIO_EXTS:
            raise ValueError("music must be an audio file: " + ", ".join(music_lib.AUDIO_EXTS))
        if not data or len(data) > 200 << 20:
            raise ValueError("music file is empty or larger than 200 MB")
        d = self.pdir / "music"
        d.mkdir(exist_ok=True)
        (d / fn).write_bytes(data)
        return {"id": "project:" + fn, "file": fn}

    # ---- logo watermark (Preferences → Logo)
    def logo_file(self, name: Optional[str] = None) -> Path:
        """The logo the next export uses: the project's own (``logoFile``, or ``name`` while the Preferences dialog is
        still open) or the bundled Asho History logo."""
        prefs = self.prefs() if name is None else {"logoFile": name}
        return watermark.custom_logo(prefs, self.pdir) or watermark.DEFAULT_LOGO

    def save_logo(self, name: str, data: bytes) -> Dict[str, Any]:
        """Store an uploaded logo as ``<project>/logo<ext>`` (replaced by the next upload of the same type)."""
        ext = Path(name or "").suffix.lower()
        if ext not in watermark.LOGO_EXTS:
            raise ValueError("logo must be a PNG, WebP or JPEG image")
        if not data or len(data) > 10 << 20:
            raise ValueError("logo file is empty or larger than 10 MB")
        dst = self.pdir / f"logo{ext}"
        dst.write_bytes(data)
        return {"file": dst.name, "bytes": len(data)}

    def handler(self):
        app = self

        class H(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *a):  # quiet
                pass

            def _send(self, code: int, body: bytes, ctype: str, extra_headers: Optional[Dict[str, str]] = None):
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("Access-Control-Allow-Origin", "*")
                for k, v in (extra_headers or {}).items():
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(body)

            def _json(self, obj: Any, code: int = 200):
                self._send(code, json.dumps(obj, ensure_ascii=False, default=str).encode("utf-8"), "application/json; charset=utf-8")

            def _fail(self, path: str, e: BaseException, code: int, req: Any = None):
                """An error reply the page can show completely: the message (``Type: message`` for an unexpected
                error), the exception type, the traceback, the endpoint — and the same report on the Studio's terminal
                (endpoint, status, request summary, traceback)."""
                import traceback
                unexpected = code >= 500
                msg = str(e).strip() or f"{type(e).__name__} (no message)"
                if isinstance(e, KeyError) or unexpected:
                    msg = f"{type(e).__name__}: {msg}"
                tb = "".join(traceback.format_exception(type(e), e, e.__traceback__))[-8000:]
                out: Dict[str, Any] = {"ok": False, "error": msg, "type": type(e).__name__, "endpoint": path, "status": code,
                                       "hint": getattr(e, "hint", "") or ""}
                if unexpected or not isinstance(e, (ValueError, KeyError, FileNotFoundError, FileExistsError)):
                    out["traceback"] = tb
                summ = request_summary(path, req)
                say_terminal(f"{path} → HTTP {code}: {msg}" + (f"\n  request: {summ}" if summ else "")
                             + (("\n" + tb.rstrip()) if unexpected or "traceback" in out else ""))
                return self._json(out, code)

            def _file(self, path: Path):
                if not path.is_file():
                    return self._send(404, b"not found", "text/plain")
                ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
                if ctype.startswith("text/") or ctype in ("application/javascript",):
                    ctype += "; charset=utf-8"
                size = path.stat().st_size
                m = re.match(r"bytes=(\d*)-(\d*)$", self.headers.get("Range", "") or "")
                if not m or (not m.group(1) and not m.group(2)):
                    if size <= 8 << 20:
                        return self._send(200, path.read_bytes(), ctype, {"Accept-Ranges": "bytes"})
                    a, b, code = 0, size - 1, 200
                else:  # byte ranges, so <video> can seek inside long recordings
                    if m.group(1):
                        a = int(m.group(1)); b = min(size - 1, int(m.group(2))) if m.group(2) else size - 1
                    else:
                        a = max(0, size - int(m.group(2))); b = size - 1
                    if a >= size or a > b:
                        return self._send(416, b"", "text/plain", {"Content-Range": f"bytes */{size}"})
                    code = 206
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(b - a + 1))
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Cache-Control", "no-store")
                if code == 206:
                    self.send_header("Content-Range", f"bytes {a}-{b}/{size}")
                self.end_headers()
                try:
                    with path.open("rb") as fh:
                        fh.seek(a); left = b - a + 1
                        while left > 0:
                            chunk = fh.read(min(1 << 20, left))
                            if not chunk:
                                break
                            self.wfile.write(chunk); left -= len(chunk)
                except (BrokenPipeError, ConnectionResetError):
                    pass

            def _tts(self, text: str, rate: Any, voice: str = ""):
                """Offline read-aloud voice (Kokoro / Piper / espeak-ng) as WAV; a JSON error when no engine can speak."""
                from . import offline_tts
                inst = app.setup_busy("voice")
                if inst and not offline_tts.model_ready() and not offline_tts.kokoro_ready():
                    return self._json({**offline_tts.status(), "ok": False, "installing": True, "error": "installing", "hint": inst}, 503)
                try:
                    wav, engine = offline_tts.synth(text, float(rate or 1.0), voice=voice or None)
                except offline_tts.TTSUnavailable as e:
                    return self._json({**offline_tts.status(), "ok": False, "error": "no offline voice installed", "hint": str(e)}, 503)
                except ValueError as e:
                    return self._json({"ok": False, "error": str(e)}, 400)
                except Exception as e:  # engine crash: the Studio falls back to the browser's voices
                    return self._json({"ok": False, "error": f"offline voice failed: {e}"}, 500)
                return self._send(200, wav, "audio/wav", {"X-TTS-Engine": engine})

            def _dict(self, kind: str, q: Dict[str, Any]):
                """Offline dictionary (/dict?word=) and translator (/translate?text=&to=fa) — JSON, errors say how to install."""
                from . import dictionary as dic
                try:
                    if kind == "dict":
                        r = dic.lookup(str(q.get("word") or ""))
                        saved = self._words().get(r.get("word", ""))
                        return self._json(dict(r, saved=bool(saved), pinned=saved.get("pinned")))
                    return self._json(dic.translate(str(q.get("text") or ""), str(q.get("to") or "fa"), str(q.get("from") or "en")))
                except dic.NotInstalled as e:
                    inst = app.setup_busy("dictionary")
                    if inst:
                        return self._json({"ok": False, "installing": True, "error": "installing", "hint": inst,
                                           "install": dic.INSTALL_CMD}, 503)
                    return self._json({"ok": False, "error": "not installed", "hint": str(e), "install": dic.INSTALL_CMD,
                                       "status": dic.status()}, 503)
                except ValueError as e:
                    return self._json({"ok": False, "error": str(e)}, 400)
                except Exception as e:  # a broken download: say so instead of hanging the popup
                    return self._json({"ok": False, "error": f"dictionary failed: {e}", "install": dic.INSTALL_CMD}, 500)

            def _words(self):
                from .dictionary import WordList
                return WordList(app.store.folder)

            def do_OPTIONS(self):
                self._send(204, b"", "text/plain", {"Access-Control-Allow-Methods": "GET, POST",
                                                    "Access-Control-Allow-Headers": "Content-Type"})

            def do_GET(self):
                url = urlparse(self.path)
                p = unquote(url.path)
                if p.startswith("/creator/"):  # Creator Quest: streaks, XP, YouTube stats (creator_api.py)
                    from .creator_api import handle_creator
                    return handle_creator(self, "GET", url)
                if p in ("/", "/index.html"):
                    return self._send(302, b"", "text/plain", {"Location": "/prompter"})
                if p == "/jobs":  # Exports & Uploads: a window of its own (desktop app, or the Studio's pop-out)
                    return self._file(LIVE_DIR / "jobs.html")
                if p == "/live/jobs-window":
                    q = parse_qs(url.query)
                    det = {x for x in ",".join(q.get("detail") or []).split(",") if x}
                    return self._json(dict(app.jobs.window_view(det), afterJobs=app.after_jobs.info()))
                if p == "/live/after-jobs":
                    return self._json(app.after_jobs.info())
                if p == "/live/power":  # Export when plugged in: {state: ac | battery | unknown, source, battery}
                    from . import plugged
                    return self._json(plugged.state())
                if p in ("/stage", "/prompter", "/quest", "/studio"):
                    return self._file(LIVE_DIR / f"{p[1:]}.html")
                if p == "/record":
                    return self._send(302, b"", "text/plain", {"Location": "/studio"})
                if p == "/live/prefs":
                    return self._json(app.prefs_doc())
                if p == "/live/prefs/project":
                    return self._json({"view": app.store.project_prefs(app.pdir), "keys": list(PROJECT_KEYS), "project": str(app.pdir)})
                if p == "/live/prefs/export":
                    body = json.dumps(app.store.export_doc(), ensure_ascii=False, indent=1).encode("utf-8")
                    return self._send(200, body, "application/json; charset=utf-8",
                                      {"Content-Disposition": 'attachment; filename="khordegir-studio-settings.json"'})
                if p in ("/live/tts", "/tts"):
                    q = parse_qs(url.query)
                    return self._tts((q.get("text") or [""])[0], (q.get("rate") or ["1"])[0], (q.get("voice") or [""])[0])
                if p in ("/dict", "/live/dict", "/translate", "/live/translate"):
                    q = {k: v[0] for k, v in parse_qs(url.query).items()}
                    return self._dict("dict" if p.endswith("/dict") else "translate", q)
                if p == "/live/asr/status":  # camera-close prompter: which offline recogniser voice follow would use
                    from . import prompter_asr
                    q = parse_qs(url.query)
                    lang = (q.get("lang") or [""])[0]
                    if lang not in ("en", "fa"):
                        lang = prompter_asr.lang_of(" ".join(str(b.get("say") or "") for b in app.beats))
                    return self._json(prompter_asr.status(lang))
                if p == "/live/ping":
                    return self._json({"ok": True, "app": "khordegir", "title": app.meta.get("title"), "pid": os.getpid()})
                if p == "/live/setup/status":
                    return self._json(app.setup.snapshot() if app.setup else {"running": False, "finished": True, "ready": True,
                                                                               "items": [], "message": "", "percent": 100})
                if p == "/live/dict/status":
                    from . import dictionary as dic
                    return self._json(dic.status())
                if p in ("/live/dict/suggest", "/dict/suggest"):  # offline autocomplete for the popup's 🔍 box
                    from . import dictionary as dic
                    q = {k: v[0] for k, v in parse_qs(url.query).items()}
                    try:
                        lim = int(q.get("limit") or 8)
                    except ValueError:
                        lim = 8
                    try:
                        return self._json({"ok": True, "q": q.get("q", ""), "words": dic.suggest(q.get("q", ""), lim)})
                    except Exception as e:  # never break typing: an empty list
                        return self._json({"ok": False, "words": [], "error": str(e)})
                if p in ("/live/dict/say", "/live/dict/say/variants"):  # 🌐 Online sample: real speakers' recordings
                    # (pronounce.py: Wiktionary / Commons → Lingua Libre → dictionaryapi.dev), cached on disk. Only on the
                    # user's request (the default ▶ is the offline voice, /live/tts). ?cached=1 never touches the
                    # network; ?timeout= the stall limit in seconds (1–15); ?accent=us|uk|any; ?variant=<id> one recording.
                    from . import dictionary as dic
                    q = {k: v[0] for k, v in parse_qs(url.query).items()}
                    try:
                        tmo = max(1.0, min(15.0, float(q.get("timeout") or 12)))
                    except ValueError:
                        tmo = 12.0
                    cached = q.get("cached") in ("1", "true")
                    acc = q.get("accent", "") if q.get("accent", "") in ("us", "uk", "any") else ""
                    if p == "/live/dict/say/variants":
                        got = dic.pronunciation_variants(q.get("word", ""), tmo, cached_only=cached, accent=acc)
                        code = 200 if got.get("status") == "found" else 503 if got.get("status") in ("offline", "busy") else 404
                        return self._json(dict(got, ok=got.get("status") == "found", word=q.get("word", "")), code)
                    got = dic.pronunciation_sample(q.get("word", ""), tmo, cached_only=cached, accent=acc, variant=q.get("variant") or None)
                    if got.get("data"):
                        v = got.get("variant") or {}
                        hdr = {"Cache-Control": "max-age=2592000", "X-Khordegir-Cache": got["status"],
                               "X-Khordegir-Variant": str(v.get("id", "")), "X-Khordegir-Variants": str(len(got.get("variants") or [])),
                               "X-Khordegir-Label": quote(str(v.get("label", ""))), "X-Khordegir-Source": str(v.get("source", ""))}
                        return self._send(200, got["data"], got["type"], hdr)
                    why = got.get("status", "none")
                    msg = {"offline": "the online sample could not be downloaded (offline or slow network)",
                           "busy": "the pronunciation servers are busy right now — try again in a moment",
                           "not_cached": "no online sample downloaded yet", "invalid": "not a single English word"}.get(why, "no online sample for this word")
                    body = {"ok": False, "reason": why, "error": msg}
                    hdr = {}
                    if why == "busy":
                        body["retry_after"] = got.get("retry_after", 5)
                        hdr["Retry-After"] = str(int(max(1, float(got.get("retry_after") or 5))))
                    return self._send(503 if why in ("offline", "busy") else 404, json.dumps(body).encode("utf-8"), "application/json; charset=utf-8", hdr)
                if p == "/live/dict/img":  # a dictionary / Word Play picture: downloaded once, then from the disk cache
                    from . import dictionary as dic
                    u = (parse_qs(url.query).get("u") or [""])[0]
                    if not dic.img_allowed(u):
                        return self._json({"ok": False, "error": "only Wikimedia pictures"}, 400)
                    got = dic.cached_image(u)
                    if got is None:
                        return self._json({"ok": False, "error": "picture not available (offline?)"}, 502)
                    return self._send(200, got[0], got[1], {"Cache-Control": "max-age=31536000, immutable", "X-Khordegir-Cache": got[2]})
                if p.startswith("/live/dict/emoji/") and p.endswith(".svg"):  # OpenMoji icons from the picture pack (offline)
                    from . import dictionary as dic
                    svg = dic.emoji_svg(p.rsplit("/", 1)[-1][:-4])
                    if svg is None:
                        return self._json({"ok": False, "error": "no such icon"}, 404)
                    return self._send(200, svg, "image/svg+xml", {"Cache-Control": "max-age=604800"})
                if p == "/live/words":
                    return self._json({"ok": True, "words": self._words().all()})
                if p.startswith("/live/sync/"):  # Preferences → Cloud sync (cloud_sync.py)
                    from . import cloud_sync
                    code, out = cloud_sync.handle_http(app.store.folder, "GET", p)
                    return self._json(out, code)
                if p == "/live/words/progress":  # Word Play: spaced-repetition state, XP, streak, due count (word_progress.py)
                    from .word_progress import WordProgress
                    q = {k: v[0] for k, v in parse_qs(url.query).items()}
                    return self._json(WordProgress(app.store.folder).snapshot(q.get("today")))
                if p == "/live/levels":  # Word Levels: the worlds map + progress (word_levels.py; first call builds the index)
                    from . import word_levels as wlv
                    q = {k: v[0] for k, v in parse_qs(url.query).items()}
                    got = wlv.get_index()
                    idx = got.pop("index", None)
                    out = dict(got)
                    out.update(wlv.LevelProgress(app.store.folder).snapshot(idx, q.get("today")))
                    if idx is not None:
                        out.update(worlds=wlv.public_worlds(idx), level_size=idx.get("level_size"), pass_ratio=idx.get("pass"))
                    return self._json(out)
                if p == "/live/levels/level":  # Word Levels: one level's words + neighbouring words for the distractors
                    from . import word_levels as wlv
                    q = {k: v[0] for k, v in parse_qs(url.query).items()}
                    got = wlv.get_index()
                    if not got.get("index"):
                        return self._json(dict(got, ok=False, error=got.get("error") or "the word levels are still being prepared"), 503)
                    try:
                        return self._json(wlv.level_words(got["index"], q.get("world", ""), int(q.get("n") or 0)))
                    except ValueError as e:
                        return self._json({"ok": False, "error": str(e)}, 404)
                if p == "/live/words.csv":
                    return self._send(200, self._words().csv(), "text/csv; charset=utf-8",
                                      {"Content-Disposition": 'attachment; filename="my-words.csv"'})
                if p == "/live/tts/status":
                    from . import offline_tts
                    return self._json(offline_tts.status())
                if p == "/live/state":
                    # the live beat state ({beat,total,blank,seq,…,project}: passive stage pages read it once — the
                    # desktop app's off-screen recording stage among them) + the last state for session restore
                    # ({snapshot, recent}). c1fd470 answered only the latter, so a passive stage showed nothing until
                    # the next key press
                    return self._json({**app.state.snapshot(), **app.last_state()})
                if p == "/live/voice/file":
                    qs = dict(x.split("=", 1) for x in url.query.split("&") if "=" in x)
                    try:
                        return self._json({"ok": True, **app.voice_info(unquote(qs.get("recording", "")), qs.get("check") == "1")})
                    except ValueError as e:
                        return self._json({"ok": False, "error": str(e)}, 404)
                if p == "/live/voice/status":
                    return self._json(app.voice_status())
                if p == "/live/soundcheck":
                    return self._json(app.last_sound_check())
                if p == "/live/besttake":  # Export → Best takes…: the saved picks of a session (None before an analysis)
                    try:
                        return self._json(app.best_take_info(unquote(parse_qs(url.query).get("session", [""])[0])))
                    except ValueError as e:
                        return self._json({"ok": False, "error": str(e)}, 404)
                if p == "/live/branding":  # Export → Channel branding…: what the cards will say (channel.yaml ⊕ video.yaml)
                    from . import branding as _brand
                    spec = _brand.make("intro,lower,end", app.pdir)
                    return self._json(dict(_brand.describe(spec), on=bool(_brand.from_prefs(app.prefs(), app.pdir))))
                if p == "/live/branding/preview":  # one card as PNG (headless Chromium draws it, Persian shaped)
                    from . import branding as _brand
                    card = (parse_qs(url.query).get("card") or ["end"])[0]
                    if card not in ("title", "lower", "end"):
                        return self._json({"error": "card: title | lower | end"}, 400)
                    spec = _brand.from_prefs(dict(app.prefs(), brandIntro=True, brandLower=True, brandEnd=True), app.pdir)
                    try:
                        return self._send(200, _brand.preview_png(spec, card), "image/png", {"Cache-Control": "no-store"})
                    except Exception as e:  # noqa: BLE001
                        return self._json({"error": str(e)}, 503)
                if p == "/live/logo":
                    qs = dict(x.split("=", 1) for x in url.query.split("&") if "=" in x)
                    return self._file(app.logo_file(unquote(qs["file"]) if "file" in qs else None))
                if p == "/live/music":
                    return self._json({"tracks": app.music_list()})
                # Vibe music output device (audio_out.py): every output incl. "Laptop speakers" hidden by the jack
                if p == "/live/audio/outputs":
                    from . import audio_out, vibe_server
                    return self._json(dict(audio_out.outputs(), server_player=vibe_server.available()))
                if p == "/live/audio/speakers":
                    from . import audio_out
                    return self._json(audio_out.status())
                if p == "/live/audio/diagnose":
                    from . import audio_out
                    return self._send(200, audio_out.diagnose().encode("utf-8"), "text/plain; charset=utf-8")
                if p == "/live/vibe/server":
                    from . import vibe_server
                    return self._json(vibe_server.handle({"action": "state"}, app.music_file))
                if p == "/live/music/file":
                    qs = dict(x.split("=", 1) for x in url.query.split("&") if "=" in x)
                    try:
                        return self._file(app.music_file(unquote(qs.get("id", ""))))
                    except ValueError as e:
                        return self._send(404, str(e).encode(), "text/plain")
                if p == "/live/projects":
                    return self._json(app.projects_doc())
                if p == "/live/projects/thumb":  # the small picture on a File → Open project row
                    try:
                        f = app.project_thumb((parse_qs(url.query).get("name") or [""])[0])
                    except ValueError as e:
                        return self._json({"ok": False, "error": str(e)}, 400)
                    if not f:
                        return self._send(404, b"no picture", "text/plain")
                    return self._send(200, f.read_bytes(), mimetypes.guess_type(f.name)[0] or "image/jpeg")
                if p == "/live/update/stream":  # Help → Update: the running update's progress, pushed as it happens
                    from . import live_publish as lp
                    if not lp.is_local(self.client_address[0]):
                        return self._json({"ok": False, "error": "only on the computer running the Studio"}, 403)
                    try:
                        since = int((parse_qs(url.query).get("since") or ["0"])[0] or 0)
                    except ValueError:
                        since = 0
                    return self._update_sse(since)
                if p.startswith(("/live/playlists", "/live/publish", "/live/youtube", "/live/exports", "/live/analytics", "/live/update")):
                    from . import live_publish as lp  # Channel → Playlists / Publish / Connect YouTube / Analytics, Help → Update
                    q = {k: v[0] for k, v in parse_qs(url.query).items()}
                    if p.startswith(lp.LOCAL_ONLY) and not lp.is_local(self.client_address[0]):
                        return self._json({"ok": False, "error": "only on the computer running the Studio"}, 403)
                    try:
                        res = lp.get_route(app, p, q)
                        if res is None:
                            return self._send(404, b"not found", "text/plain")
                        if isinstance(res, tuple) and res[0] == "text":
                            return self._send(200, res[1].encode("utf-8"), "text/plain; charset=utf-8")
                        if isinstance(res, tuple) and res[0] == "file":
                            return self._file(res[1])
                        return self._json(res)
                    except (ValueError, FileNotFoundError, OSError, RuntimeError) as e:
                        return self._json({"ok": False, "error": str(e)}, 400)
                if p == "/live/provenance":
                    qs = dict(x.split("=", 1) for x in url.query.split("&") if "=" in x)
                    try:
                        return self._json(app.provenance(unquote(qs.get("recording", "")), qs.get("deep") == "1"))
                    except ValueError as e:
                        return self._json({"ok": False, "error": str(e)}, 404)
                if p == "/live/session":
                    return self._json({"session": app.recorder.last_session(), "project": str(app.pdir)})
                if p in ("/live/timeline", "/live/seekable"):
                    qs = dict(x.split("=", 1) for x in url.query.split("&") if "=" in x)
                    # a timeline opened for another project (a page left over from before File → Open project) must
                    # never be answered from the project that is open now
                    want = unquote(qs.get("p", ""))
                    if want and Path(want).resolve() != app.pdir:
                        return self._json({"ok": False, "error": f"this timeline belongs to another project ({Path(want).name}); "
                                                                 f"{app.pdir.name} is open now — reload the Studio"}, 409)
                    try:
                        if p == "/live/timeline":
                            return self._json(app.recorder.timeline_part(unquote(qs.get("part", ""))))
                        return self._file(app.recorder.seekable(unquote(qs.get("part", ""))))
                    except (FileNotFoundError, RuntimeError, subprocess.CalledProcessError) as e:
                        return self._json({"ok": False, "error": str(e)}, 404)
                if p == "/live/preroll":
                    qs = dict(x.split("=", 1) for x in url.query.split("&") if "=" in x)
                    try:
                        data = app.recorder.preroll(unquote(qs.get("part", "")), float(qs.get("t", 0)), float(qs.get("n", 3)))
                    except (ValueError, FileNotFoundError, RuntimeError, subprocess.CalledProcessError) as e:
                        return self._json({"ok": False, "error": str(e)}, 404)
                    return self._send(200, data, "audio/mp4")
                if p == "/live/recordings":
                    return self._json({"folder": str(app.recorder.folder), "recordings": app.recordings()})
                if p == "/live/profiles":
                    return self._json(app.profiles_info())
                if p == "/live/rec/orphans":  # takes interrupted by a crash / closed tab: Continue take · Keep · Discard
                    return self._json({"takes": app.recorder.orphans()})
                if p == "/live/queue":  # Jobs & queue: every job (project, step, %, ETA, queue place) + the queue settings
                    return self._json(app.jobs.queue())
                if p == "/live/jobs":  # failed / interrupted jobs (also from before a Studio restart) that can be resumed
                    # running: also each one's step, % and ETA (the desktop app's quit guard asks before quitting)
                    from . import live_publish as _lp
                    from . import perf as _perf
                    return self._json({"jobs": app.jobs.unfinished(), "running": app.jobs.running() + _lp.publish_brief(),
                                       "blocking": app.jobs.blocking() + _lp.publish_brief(), "whenIdle": app.when_idle_info(),
                                       "perf": _perf.brief()})
                if p == "/live/uploads":  # the background uploader: worker + every upload in its queue
                    return self._json(app.jobs.uploads())
                if p.startswith("/live/run/"):
                    jid = p[len("/live/run/"):]
                    job = app.jobs.get(jid)
                    if job:  # + its queue place, project, step, %, ETA (job windows, chips)
                        out = dict(job, queue=app.jobs.brief(job))
                        tail = (parse_qs(url.query).get("tail") or [""])[0]
                        if tail.isdigit() and len(out.get("output") or "") > int(tail):
                            # the job panel polls twice a second: the last lines are enough (the full log is 60 kB)
                            out["output"] = out["output"][-int(tail):]
                            out["outputCut"] = True
                        if out.get("status") == "running":
                            from . import perf as _perf
                            out["perf"] = _perf.brief(job.get("perf"))
                        return self._json(out)
                    return self._json({"error": f"job {jid} is not known to this Studio (it was restarted, or the job "
                                                "was started by another Studio window) — look for it under Resume in the "
                                                "job panel, or press Export again", "status": "missing", "id": jid}, 404)
                if p.startswith("/recordings/"):
                    return self._safe(app.recorder.folder, p[len("/recordings/"):])
                if p == "/quest/prompt":  # with channel.yaml + playlists/ filled in (the open project's episode when it is one)
                    raw = MASTER_PROMPT.read_text(encoding="utf-8")
                    try:
                        from .catalog import prompt_with_context
                        from . import playlists as _pls
                        from .channel import find_root as _fr
                        _root = _fr(app.pdir)
                        hit = _pls.find_episode(app.pdir.name, _root)
                        ep = {"playlist": hit[0]["playlist"], "position": hit[0]["index"] + 1, **hit[0]["episode"]} if hit else None
                        raw = prompt_with_context(episode=ep, base=raw, root=_root)
                    except Exception:  # noqa: BLE001 — the plain prompt still works
                        pass
                    return self._send(200, raw.encode("utf-8"), "text/markdown; charset=utf-8")
                if p == "/quest/state":
                    q = app.pdir / "quest.json"
                    st = json.loads(q.read_text(encoding="utf-8")) if q.exists() else {}
                    st["video"] = app.pdir.name
                    return self._json(st)
                if p == "/quest/images":
                    from .images import place_images
                    return self._json(place_images(app.pdir))
                if p == "/live/system":  # GPU / NVENC / power, for Preferences → Check this computer
                    from .gpu import status
                    return self._json(status())
                if p == "/live/perf":  # Preferences → Performance: mode, detected GPUs / encoders, what an export uses now
                    from . import perf as _perf
                    return self._json(_perf.summary())
                if p == "/live/meta":
                    return self._json(app.meta)
                if p == "/live/presenter":
                    return self._json({"ok": True, **app.presenter_info()})
                if p == "/live/presenter/wait":
                    q = parse_qs(url.query)
                    try:
                        since = int((q.get("since") or ["-1"])[0])
                        tmo = min(25.0, float((q.get("timeout") or ["20"])[0]))
                    except ValueError:
                        since, tmo = -1, 20.0
                    return self._json({"ok": True, "presenter": app.state.wait_presenter(since, tmo)})
                if p == "/live/beats":
                    return self._json({"meta": app.meta, "beats": app.beats})
                if p == "/live/events":
                    return self._sse()
                if p.startswith("/project/"):
                    return self._safe(app.pdir, p[len("/project/"):])
                if p.startswith("/file/"):
                    f = app.extra.get(p[len("/file/"):])
                    return self._file(f) if f else self._send(404, b"not found", "text/plain")
                return self._safe(PKG_DIR, p.lstrip("/"))

            def _safe(self, root: Path, rel: str):
                target = (root / rel).resolve()
                try:
                    target.relative_to(root.resolve())
                except ValueError:
                    return self._send(403, b"forbidden", "text/plain")
                return self._file(target)

            def _update_sse(self, since: int = 0):
                """Server-Sent Events of the self-update (selfupdate.progress): each message is the job snapshot with the
                events after the last one sent; ends after the run's last event (the page reconnects for the next run)."""
                from . import selfupdate as su
                try:
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("Connection", "keep-alive")
                    self.end_headers()
                    self.wfile.write(b"retry: 3000\n\n")
                    last_ping, first = time.time(), True
                    while True:
                        snap = su.progress(since=since)
                        if snap["events"] or first:
                            first, since = False, snap["seq"]
                            self.wfile.write(f"data: {json.dumps(snap)}\n\n".encode())
                            self.wfile.flush()
                            last_ping = time.time()
                        if not snap.get("running"):
                            break
                        if time.time() - last_ping > 10:
                            self.wfile.write(b": ping\n\n")
                            self.wfile.flush()
                            last_ping = time.time()
                        time.sleep(0.25)
                except (BrokenPipeError, ConnectionResetError, OSError):
                    pass
                finally:
                    self.close_connection = True

            def _sse(self):
                q = app.state.subscribe()
                try:
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.send_header("Connection", "keep-alive")
                    self.end_headers()
                    self.wfile.write(f"retry: 1000\ndata: {json.dumps(app.state.snapshot())}\n\n".encode())
                    self.wfile.flush()
                    while True:
                        try:
                            snap = q.get(timeout=15)
                            self.wfile.write(f"data: {json.dumps(snap)}\n\n".encode())
                        except queue.Empty:
                            self.wfile.write(b": ping\n\n")
                        self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError, OSError):
                    pass
                finally:
                    app.state.unsubscribe(q)
                    self.close_connection = True

            def do_POST(self):
                url = urlparse(self.path)
                if url.path.startswith("/creator/"):
                    from .creator_api import handle_creator
                    return handle_creator(self, "POST", url)
                n = int(self.headers.get("Content-Length") or 0)
                qs = dict(x.split("=", 1) for x in url.query.split("&") if "=" in x)
                if url.path == "/live/client-error":  # a dialog / page error (error-report.js): print it on this terminal
                    try:
                        rep = json.loads(self.rfile.read(n) or b"{}")
                    except ValueError:
                        rep = {}
                    rep = rep if isinstance(rep, dict) else {"text": str(rep)}
                    say_terminal(f"page ({rep.get('where') or 'studio'}):\n" + str(rep.get("text") or "(no details sent)")[:20000])
                    return self._json({"ok": True})
                if url.path == "/live/audio/play":  # a Studio sound played by the server into ?sink= (sound-output.js fallback)
                    from . import audio_out, vibe_server
                    data = self.rfile.read(min(n, vibe_server.CLIP_MAX + 1)) if n else b""
                    sink = unquote(qs.get("sink", ""))
                    try:
                        known = [o.get("sink") for o in (audio_out.outputs().get("outputs") or []) if o.get("sink")]
                    except Exception:  # noqa: BLE001 — no pactl: only the system default
                        known = []
                    if sink and sink not in known:
                        return self._json({"ok": False, "error": f"{sink}: not a connected output"}, 400)
                    return self._json(vibe_server.play_clip(data, sink))
                if url.path == "/live/audio/speakers":  # {action: on | next | off | status} — laptop speakers for the vibe music
                    from . import audio_out
                    try:
                        body = json.loads(self.rfile.read(n) or b"{}") or {}
                    except ValueError:
                        body = {}
                    act = body.get("action") if isinstance(body, dict) else None
                    if act == "on":
                        return self._json(audio_out.speakers_on(start=body.get("method") if body.get("method") in audio_out.METHODS else None))
                    if act == "next":
                        return self._json(audio_out.speakers_on(next_way=True))
                    if act == "off":
                        return self._json(audio_out.speakers_off())
                    return self._json(audio_out.status())
                if url.path == "/live/vibe/server":  # the server-side vibe player (fallback output): play|pause|next|set|voice|ping|stop
                    from . import vibe_server
                    try:
                        body = json.loads(self.rfile.read(n) or b"{}") or {}
                        return self._json(vibe_server.handle(body if isinstance(body, dict) else {}, app.music_file))
                    except (ValueError, KeyError, RuntimeError, OSError) as e:
                        return self._json({"ok": False, "error": str(e)}, 400)
                if url.path == "/live/perf":  # {action: "probe"} detect the GPUs again · {action: "clear-failures"}
                    from . import perf as _perf
                    try:
                        body = json.loads(self.rfile.read(n) or b"{}") or {}
                    except ValueError:
                        body = {}
                    if body.get("action") == "clear-failures":
                        _perf.clear_failures()
                    return self._json(dict(_perf.summary(force=body.get("action") == "probe"), ok=True))
                if url.path == "/live/uploads":  # the background uploader: {action: cancel | retry | dismiss, id}
                    try:
                        body = json.loads(self.rfile.read(n) or b"{}")
                        return self._json(app.jobs.upload_action(body if isinstance(body, dict) else {}))
                    except KeyError as e:
                        return self._fail(url.path, ValueError(f"no such upload: {e}"), 404, locals().get("body"))
                    except (ValueError, TypeError, OSError) as e:
                        return self._fail(url.path, e, 400, locals().get("body"))
                if url.path == "/live/after-jobs":  # {action, permanent} · {cancel: true} · {ack: true}
                    try:
                        body = json.loads(self.rfile.read(n) or b"{}") or {}
                        if body.get("cancel"):
                            return self._json(app.after_jobs.cancel())
                        if body.get("ack"):
                            app.after_jobs.acknowledge_last()
                            return self._json(app.after_jobs.info())
                        return self._json(app.after_jobs.set(str(body.get("action") or "none"), bool(body.get("permanent"))))
                    except (ValueError, TypeError) as e:
                        return self._fail(url.path, e, 400, locals().get("body"))
                if url.path == "/live/power":  # {onBattery, source: desktop | browser, battery}: the app's / page's reading
                    try:
                        from . import plugged
                        body = json.loads(self.rfile.read(n) or b"{}") or {}
                        ob = body.get("onBattery")
                        plugged.write_hint(None if ob is None else bool(ob), str(body.get("source") or "desktop"), body.get("battery"))
                        st = plugged.state()
                        started = app.jobs.power_changed(st["state"] == "battery")
                        return self._json(dict(st, started=started))
                    except (ValueError, TypeError, OSError) as e:
                        return self._fail(url.path, e, 400, locals().get("body"))
                if url.path == "/live/bg":  # a background worker job no chain follows: {queue, action, id}
                    try:
                        body = json.loads(self.rfile.read(n) or b"{}") or {}
                        return self._json(app.jobs.bg_action(body))
                    except KeyError as e:
                        return self._fail(url.path, ValueError(f"no such job: {e}"), 404, locals().get("body"))
                    except (ValueError, TypeError) as e:
                        return self._fail(url.path, e, 400, locals().get("body"))
                if url.path == "/live/queue":  # reorder · start now · pause · cancel · resume · parallel uploads / exports
                    try:
                        body = json.loads(self.rfile.read(n) or b"{}")
                        r = app.jobs.queue_action(body if isinstance(body, dict) else {})
                        if (body or {}).get("action") in ("parallel", "limit"):
                            app.remember_queue()
                        return self._json(r)
                    except KeyError as e:
                        return self._fail(url.path, ValueError(f"no such job: {e}"), 404, locals().get("body"))
                    except (ValueError, TypeError, OSError) as e:
                        return self._fail(url.path, e, 400, locals().get("body"))
                if url.path == "/live/open-dir":  # the desktop app: File → Open project without restarting the server
                    try:
                        if self.client_address[0] not in ("127.0.0.1", "::1"):
                            raise ValueError("only from this computer")
                        body = json.loads(self.rfile.read(n) or b"{}")
                        app.open_dir(str((body or {}).get("path") or ""))
                        return self._json({"ok": True, "meta": app.meta})
                    except (ValueError, TypeError, OSError) as e:
                        return self._fail(url.path, e, 400, locals().get("body"))
                if url.path.startswith("/live/run/") and url.path.endswith("/stop"):
                    # Stop the job (the quit guard's "Stop the job and quit"): it stays resumable
                    jid = url.path[len("/live/run/"):-len("/stop")]
                    try:
                        body = json.loads(self.rfile.read(n) or b"{}")
                        stopped = app.jobs.stop(jid, float((body or {}).get("wait") or 0))
                    except (ValueError, TypeError) as e:
                        return self._fail(url.path, e, 400, locals().get("body"))
                    j = app.jobs.get(jid) or {}
                    return self._json({"ok": True, "stopped": stopped, "status": j.get("status", "missing")})
                if url.path.startswith("/live/run/") and url.path.endswith("/resume"):
                    # Resume from the failed step (default) | Retry this step only | Start over
                    try:
                        body = json.loads(self.rfile.read(n) or b"{}")
                        jid = url.path[len("/live/run/"):-len("/resume")]
                        mode = str(body.get("mode") or "resume")
                        only = {"chain": int(body.get("chain") or 1), "step": body.get("step")} if mode == "step" else None
                        new = app.jobs.resume(jid, "restart" if mode == "restart" else "resume", only)
                    except (ValueError, OSError) as e:
                        return self._fail(url.path, e, 400, locals().get("body"))
                    except Exception as e:  # noqa: BLE001
                        return self._fail(url.path, e, 500, locals().get("body"))
                    j = app.jobs.get(new) or {}
                    return self._json({"ok": True, "job": new, **{k: v for k, v in j.items() if k in ("export",)},
                                       **((j.get("export") or {}))})
                if url.path == "/live/setup/start":  # Retry from the Studio's setup banner
                    self.rfile.read(n)
                    app.start_setup()
                    return self._json({"ok": True, **app.setup.snapshot()})
                if url.path in ("/live/tts", "/tts"):
                    try:
                        body = json.loads(self.rfile.read(n) or b"{}")
                    except ValueError:
                        return self._json({"ok": False, "error": "bad JSON"}, 400)
                    return self._tts(str(body.get("text") or ""), body.get("rate") or 1, str(body.get("voice") or ""))
                if url.path in ("/dict", "/live/dict", "/translate", "/live/translate"):
                    try:
                        body = json.loads(self.rfile.read(n) or b"{}")
                    except ValueError:
                        body = {}
                    return self._dict("dict" if url.path.endswith("/dict") else "translate", body if isinstance(body, dict) else {})
                if url.path.startswith("/live/sync/"):  # Preferences → Cloud sync: now · connect · disconnect · delete-remote
                    try:
                        body = json.loads(self.rfile.read(n) or b"{}")
                    except ValueError:
                        body = {}
                    from . import cloud_sync
                    code, out = cloud_sync.handle_http(app.store.folder, "POST", url.path, body if isinstance(body, dict) else {})
                    return self._json(out, code)
                if url.path == "/live/words/progress":  # Word Play: a batch of reviews {day, reviews: [...], xp, rounds}
                    try:
                        body = json.loads(self.rfile.read(n) or b"{}")
                        if not isinstance(body, dict):
                            raise ValueError("expected a JSON object")
                        from .word_progress import WordProgress
                        return self._json(WordProgress(app.store.folder).update(body))
                    except ValueError as e:
                        return self._json({"ok": False, "error": str(e)}, 400)
                if url.path == "/live/levels/progress":  # Word Levels: a finished level (stars, unlock) + its words' reviews
                    try:
                        body = json.loads(self.rfile.read(n) or b"{}")
                        if not isinstance(body, dict):
                            raise ValueError("expected a JSON object")
                        from . import word_levels as wlv
                        got = wlv.get_index()
                        if not got.get("index"):
                            return self._json(dict(got, ok=False, error=got.get("error") or "the word levels are still being prepared"), 503)
                        return self._json(wlv.LevelProgress(app.store.folder).update(got["index"], body))
                    except ValueError as e:
                        return self._json({"ok": False, "error": str(e)}, 400)
                if url.path in ("/live/words", "/live/words/remove", "/live/words/pin"):
                    try:
                        body = json.loads(self.rfile.read(n) or b"{}")
                        if not isinstance(body, dict):
                            raise ValueError("expected a JSON object")
                        wl = self._words()
                        if url.path == "/live/words":
                            return self._json({"ok": True, "saved": wl.add(body), "words": wl.all()})
                        if url.path == "/live/words/pin":  # remember a favourite definition per word ({"word", "pinned": {id, pos, definition} | null})
                            return self._json({"ok": True, "saved": wl.pin(str(body.get("word") or ""), body.get("pinned")), "words": wl.all()})
                        return self._json({"ok": True, "removed": wl.remove(str(body.get("word") or "")), "words": wl.all()})
                    except ValueError as e:
                        return self._json({"ok": False, "error": str(e)}, 400)
                if url.path == "/live/logo":
                    try:
                        return self._json({"ok": True, **app.save_logo(unquote(qs.get("name", "")), self.rfile.read(n) if n else b"")})
                    except (ValueError, OSError) as e:
                        return self._json({"ok": False, "error": str(e)}, 400)
                if url.path == "/live/voice/upload":
                    try:
                        return self._json({"ok": True, **app.save_voice_file(unquote(qs.get("recording", "")), unquote(qs.get("name", "")), self.rfile, n)})
                    except (ValueError, OSError) as e:
                        self.close_connection = True  # the body may be unread
                        return self._json({"ok": False, "error": str(e)}, 400)
                if url.path == "/live/presenter/plate":
                    try:
                        return self._json({"ok": True, **app.save_plate(self.rfile.read(n) if n else b"")})
                    except (ValueError, OSError) as e:
                        return self._json({"ok": False, "error": str(e)}, 400)
                if url.path == "/live/presenter/plate/clear":
                    try:
                        return self._json({"ok": True, **app.clear_plate()})
                    except OSError as e:
                        return self._json({"ok": False, "error": str(e)}, 400)
                if url.path == "/live/presenter/plate-meta":
                    try:
                        return self._json({"ok": True, **app.save_plate_meta(self.rfile.read(n) if n else b"")})
                    except (ValueError, OSError) as e:
                        return self._json({"ok": False, "error": str(e)}, 400)
                if url.path == "/live/presenter/plate-noise":
                    try:
                        return self._json({"ok": True, **app.save_plate_noise(self.rfile.read(n) if n else b"")})
                    except (ValueError, OSError) as e:
                        return self._json({"ok": False, "error": str(e)}, 400)
                if url.path == "/live/presenter/crop-takes":
                    # Camera panel → "Apply this crop to earlier takes": every take of this video with a raw camera
                    # (<take>.camera.webm + <take>.presenter.json) gets the crop; the next Export crops it at full resolution
                    try:
                        body = json.loads(self.rfile.read(n) or b"{}")
                        if not isinstance(body, dict):
                            raise ValueError("expected a JSON object")
                        from . import presenter_composite as _pcmp
                        cut = body.get("cutout")
                        done = [_pcmp.apply_crop(t, body.get("crop"), None if cut is None else bool(cut))
                                for t in _pcmp.takes_with_camera([app.recorder.folder])]
                        return self._json({"ok": True, "takes": done})
                    except (ValueError, OSError) as e:
                        return self._json({"ok": False, "error": str(e)}, 400)
                if url.path == "/live/presenter/set":
                    try:
                        body = json.loads(self.rfile.read(n) or b"{}")
                        if not isinstance(body, dict):
                            raise ValueError("expected a JSON object")
                        return self._json({"ok": True, "presenter": app.state.set_presenter(body)})
                    except ValueError as e:
                        return self._json({"ok": False, "error": str(e)}, 400)
                if url.path == "/live/music/upload":
                    try:
                        return self._json({"ok": True, **app.save_music(unquote(qs.get("name", "")), self.rfile.read(n) if n else b"")})
                    except (ValueError, OSError) as e:
                        return self._json({"ok": False, "error": str(e)}, 400)
                if url.path == "/live/soundcheck":
                    try:
                        rep = app.sound_check(self.rfile.read(n) if n else b"", float(qs.get("silence", 5) or 5), unquote(qs.get("channel", "auto")))
                        return self._json({"ok": True, **rep})
                    except (ValueError, RuntimeError, OSError) as e:
                        return self._json({"ok": False, "error": str(e)}, 400)
                if url.path == "/live/asr/feed":  # camera-close prompter: 16 kHz mono PCM16 → the words heard (offline)
                    from . import prompter_asr
                    try:
                        return self._json(prompter_asr.feed(qs.get("id", ""), self.rfile.read(n) if n else b""))
                    except KeyError as e:
                        return self._json({"ok": False, "error": str(e), "gone": True}, 404)
                    except Exception as e:  # noqa: BLE001 — the recogniser broke: the page falls back to the pacer
                        return self._json({"ok": False, "error": str(e)}, 500)
                if url.path in ("/live/asr/start", "/live/asr/stop"):
                    from . import prompter_asr
                    try:
                        body = json.loads(self.rfile.read(n) or b"{}") if n else {}
                    except ValueError:
                        body = {}
                    body = body if isinstance(body, dict) else {}
                    if url.path.endswith("/stop"):
                        return self._json(prompter_asr.stop(str(body.get("id") or qs.get("id", ""))))
                    texts = [str(b.get("say") or "") for b in app.beats]
                    return self._json(prompter_asr.start(texts, body.get("lang"), body.get("grammar", True) is not False))
                if url.path == "/live/rec/append":
                    try:
                        off = qs.get("offset")
                        size = app.recorder.append(qs.get("id", ""), self.rfile.read(n) if n else b"", int(off) if off not in (None, "") else None)
                        return self._json({"ok": True, "bytes": size})
                    except KeyError as e:
                        return self._json({"ok": False, "error": str(e)}, 404)
                    except ValueError as e:
                        return self._json({"ok": False, "error": str(e), "gap": True}, 409)
                if url.path == "/live/profiles/logo":
                    try:
                        from . import profiles as _pf
                        _pf.set_logo(qs.get("id", ""), self.rfile.read(n) if n else b"", "." + unquote(qs.get("ext", "png")).lstrip("."))
                        return self._json({"ok": True, **app.profiles_info()})
                    except (ValueError, OSError) as e:
                        return self._json({"ok": False, "error": str(e)}, 400)
                if url.path == "/live/profiles":
                    try:
                        body = json.loads(self.rfile.read(n) or b"{}")
                        out = app.profiles_action(body if isinstance(body, dict) else {})
                        return self._json({"ok": True, **out, **app.profiles_info()})
                    except (ValueError, OSError, KeyError) as e:
                        return self._json({"ok": False, "error": str(e)}, 400)
                if url.path in ("/live/rec/camera/start", "/live/rec/camera/stop"):
                    try:
                        body = json.loads(self.rfile.read(n) or b"{}")
                        if not isinstance(body, dict):
                            raise ValueError("expected a JSON object")
                        if url.path.endswith("/start"):
                            return self._json({"ok": True, **app.recorder.camera_start(str(body.get("take") or ""), str(body.get("ext") or "webm"))})
                        return self._json({"ok": True, **app.recorder.camera_stop(qs.get("id", ""), body.get("presenter") or {})})
                    except KeyError as e:
                        return self._json({"ok": False, "error": str(e).strip("'\"")}, 404)
                    except (ValueError, OSError) as e:
                        return self._json({"ok": False, "error": str(e)}, 400)
                if url.path == "/live/rec/journal":
                    try:
                        body = json.loads(self.rfile.read(n) or b"{}")
                        return self._json({"ok": True, **app.recorder.journal(qs.get("id", ""), body.get("sidecar") or {})})
                    except KeyError as e:
                        return self._json({"ok": False, "error": str(e)}, 404)
                    except (ValueError, OSError) as e:
                        return self._json({"ok": False, "error": str(e)}, 400)
                if url.path.startswith(("/live/playlists", "/live/publish", "/live/youtube", "/live/update")):
                    from . import live_publish as lp
                    if url.path.startswith(lp.LOCAL_ONLY) and not (lp.is_local(self.client_address[0]) and lp.origin_ok(self.headers.get("Origin"))):
                        return self._json({"ok": False, "error": "only on the computer running the Studio"}, 403)
                    try:
                        body = json.loads(self.rfile.read(n) or b"{}")
                        if not isinstance(body, dict):
                            raise ValueError("expected a JSON object")
                        res = lp.post_route(app, url.path, body)
                        if res is None:
                            return self._json({"ok": False, "error": "not found"}, 404)
                        return self._json(res)
                    except (ValueError, FileNotFoundError, FileExistsError, OSError, RuntimeError) as e:
                        return self._json({"ok": False, "error": str(e)}, 400)
                if url.path == "/live/rec/recover":
                    try:
                        body = json.loads(self.rfile.read(n) or b"{}")
                        return self._json({"ok": True, **app.recorder.recover(str(body.get("name") or ""), str(body.get("mode") or "keep"))})
                    except (ValueError, OSError) as e:
                        return self._json({"ok": False, "error": str(e)}, 400)
                if url.path == "/live/camera/antiflicker":  # Record → Anti-flicker: the webcams' own power-line filter (Linux)
                    try:
                        body = json.loads(self.rfile.read(n) or b"{}")
                        return self._json(natural_look.set_power_line((body or {}).get("hz", "off")))
                    except (ValueError, TypeError) as e:
                        return self._json({"ok": False, "error": str(e)}, 400)
                if url.path == "/live/besttake":  # Export → Best takes…: analyze / your pick for a beat / use the picks
                    try:
                        body = json.loads(self.rfile.read(n) or b"{}")
                        return self._json({"ok": True, **app.best_take_action(body if isinstance(body, dict) else {})})
                    except (ValueError, TypeError, OSError) as e:
                        return self._json({"ok": False, "error": str(e)}, 400)
                if url.path in ("/live/rec/start", "/live/rec/stop", "/live/session", "/live/prefs", "/live/run", "/live/open",
                                "/live/export", "/live/reveal", "/live/state", "/live/recent/clear", "/live/recent/open",
                                "/live/projects/mark", "/live/projects/reveal",
                                "/live/prefs/import", "/live/prefs/reset", "/live/prefs/project", "/live/voice/extract",
                                "/live/voice/normalize-preview", "/live/export/mix-preview"):
                    body = None
                    try:
                        body = json.loads(self.rfile.read(n) or b"{}")
                        if url.path == "/live/rec/start":
                            app.jobs.set_low_priority(True)  # a running export must not make the take stutter
                            return self._json({"ok": True, **app.recorder.start(body.get("ext") or "webm", str(body.get("name") or ""),
                                                                                str(body.get("folder") or ""), str(body.get("project") or ""))})
                        if url.path == "/live/rec/stop":
                            app.jobs.set_low_priority(False)
                            side = body.get("sidecar") or {}  # the server stamps the take's project (stamp_sidecar)
                            return self._json({"ok": True, **app.recorder.stop(qs.get("id", ""), side)})
                        if url.path == "/live/session":
                            return self._json({"ok": True, **app.recorder.save_session(body.get("session"))})
                        if url.path == "/live/prefs":
                            if not isinstance(body, dict):
                                raise ValueError("prefs must be an object")
                            app.save_prefs(body, body.get("savedAt"))
                            return self._json({"ok": True})
                        if url.path == "/live/prefs/import":
                            app.store.import_doc(body)
                            return self._json({"ok": True, "prefs": app.prefs_doc()})
                        if url.path == "/live/prefs/reset":  # {} = everything · {"keys": [...]} = one section
                            keys = body.get("keys") if isinstance(body, dict) else None
                            app.store.reset([str(k) for k in keys] if isinstance(keys, list) else None)
                            return self._json({"ok": True, "prefs": app.prefs_doc()})
                        if url.path == "/live/prefs/project":  # this project's own View + prompter settings ({} = use mine)
                            view = body.get("view") if isinstance(body, dict) else None
                            return self._json({"ok": True, "view": app.store.save_project_prefs(app.pdir, view if isinstance(view, dict) else None),
                                               "keys": list(PROJECT_KEYS)})
                        if url.path == "/live/state":
                            snap = body if isinstance(body, dict) else {}
                            return self._json({"ok": True, "snapshot": app.store.save_snapshot(app.pdir, snap)})
                        if url.path == "/live/recent/clear":
                            app.store.clear_recent()
                            return self._json({"ok": True})
                        if url.path == "/live/recent/open":
                            app.open_recent(str(body.get("path") or ""))
                            return self._json({"ok": True, "meta": app.meta})
                        if url.path == "/live/run":
                            return self._json({"ok": True, "job": app.run_tool(str(body.get("tool")), str(body.get("recording") or ""))})
                        if url.path == "/live/export":
                            return self._json({"ok": True, **app.export(body if isinstance(body, dict) else {})})
                        if url.path == "/live/voice/extract":
                            return self._json({"ok": True, **app.voice_extract(body if isinstance(body, dict) else {})})
                        if url.path == "/live/voice/normalize-preview":  # Normalize only: instant A/B of an excerpt
                            try:
                                return self._json({"ok": True, **app.voice_norm_preview(body if isinstance(body, dict) else {})})
                            except RuntimeError as e:  # ffmpeg missing / failed on this file
                                return self._json({"ok": False, "error": str(e)}, 500)
                        if url.path == "/live/export/mix-preview":  # Export → Listen to the mix
                            try:
                                return self._json({"ok": True, **app.mix_preview(body if isinstance(body, dict) else {})})
                            except (RuntimeError, subprocess.CalledProcessError) as e:  # ffmpeg missing / failed on this file
                                msg = str(e) if isinstance(e, RuntimeError) else ("ffmpeg failed: " + str((e.stderr or "")[-600:] if isinstance(e.stderr, str) else e))
                                return self._json({"ok": False, "error": msg}, 500)
                        if url.path == "/live/reveal":
                            return self._json(app.reveal(str(body.get("what") or "")))
                        if url.path == "/live/projects/mark":  # File → Open project: archive / unarchive / pin / unpin
                            return self._json(app.mark_project(str(body.get("name") or ""), str(body.get("action") or "")))
                        if url.path == "/live/projects/reveal":
                            return self._json(app.reveal_project(str(body.get("name") or "")))
                        app.open_project(str(body.get("name") or ""))
                        return self._json({"ok": True, "meta": app.meta})
                    except KeyError as e:
                        return self._fail(url.path, e, 404, body)
                    except (ValueError, TypeError, OSError) as e:
                        return self._fail(url.path, e, 400, body)
                    except Exception as e:  # noqa: BLE001 — never a silent dropped request: type, message, traceback
                        return self._fail(url.path, e, 500, body)
                if url.path in ("/quest/state", "/quest/ingest"):
                    try:
                        body = json.loads(self.rfile.read(n) or b"{}")
                        if url.path == "/quest/state":
                            (app.pdir / "quest.json").write_text(json.dumps(body, ensure_ascii=False, indent=1), encoding="utf-8")
                            return self._json({"ok": True})
                        from .images import new_project
                        res = new_project(str(body.get("name") or "new-video"), str(body.get("text") or ""), app.pdir.parent,
                                          overwrite=bool(body.get("force")))
                        return self._json({"ok": True, **res})
                    except (ValueError, TypeError, FileExistsError, OSError) as e:
                        return self._json({"ok": False, "error": str(e)}, 400)
                if url.path != "/live/go":
                    return self._send(404, b"not found", "text/plain")
                try:
                    body = json.loads(self.rfile.read(n) or b"{}")
                    snap = app.state.apply(body.get("action"), body.get("beat"))
                except (ValueError, TypeError) as e:
                    return self._json({"ok": False, "error": str(e)}, 400)
                app.remember_beat()
                return self._json({"ok": True, **snap})

        return H

    def start_setup(self) -> Any:
        """Check what is missing and install it in a background thread (the Studio shows the progress banner)."""
        from .autosetup import Setup
        if self.setup is None or (not self.setup.running):
            self.setup = Setup(log=lambda m: print(f"  [setup] {m}", flush=True))
            # on the step engine: its steps show in the job panel, a failed item keeps its reason + fix, Resume reruns it
            on = self.jobs.attach("setup", "Setup (packages, Chromium, dictionary, voice)", lambda mode: (self.start_setup(), "setup")[1])
            s = self.setup

            def run() -> None:
                s.run(progress=on)
                if self.jobs.jobs.get("setup", {}).get("status") == "running":
                    on({"ev": "end", "status": "done" if s.snapshot().get("ready") else "failed"})
            threading.Thread(target=run, name="khordegir-setup", daemon=True).start()
        return self.setup

    def setup_busy(self, key: str) -> str:
        """"Installing … 40%" while the background setup still works on ``key``, else ""."""
        s = self.setup
        if not s or not s.busy(key):
            return ""
        it = s.items[key]
        pct = f" {int(it.progress * 100)}%" if it.state == "installing" else ""
        return f"Installing the {it.label.split(' (')[0][0].lower() + it.label.split(' (')[0][1:]}…{pct} — it works here as soon as it is ready"

    def make_server(self, host: str = "0.0.0.0", port: int = 8765) -> ThreadingHTTPServer:
        srv = ThreadingHTTPServer((host, port), self.handler())
        srv.daemon_threads = True
        return srv


def _looks_rtl(beats: List[Dict[str, Any]]) -> bool:
    text = " ".join(b["say"] for b in beats[:10])
    rtl = sum(1 for ch in text if "\u0590" <= ch <= "\u08ff")
    return rtl > len(text) * 0.2


def open_studio_window(url: str) -> Optional[str]:
    """Open the Studio in its own app window (no tabs, no extensions) on the high-performance (NVIDIA) GPU."""
    from .gpu import browser_command
    try:
        cmd = browser_command(url)
    except FileNotFoundError:
        import webbrowser
        webbrowser.open(url)
        return None
    from .gpu import prime_env
    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True, env=prime_env())
    return cmd[0]


def khordegir_answers(port: int, timeout: float = 1.5) -> bool:
    """Is a Khordegir live server answering on 127.0.0.1:port? (/live/ping; older servers: /live/tts/status.)"""
    import urllib.request
    direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # never via an http_proxy (VPN/proxy users)
    for path, key in (("/live/ping", "app"), ("/live/tts/status", "engine")):
        try:
            with direct.open(f"http://127.0.0.1:{port}{path}", timeout=timeout) as r:
                j = json.loads(r.read(65536) or b"{}")
            if key in j:
                return True
        except Exception:
            continue
    return False


def bind_server(make, host: str, port: int, strict: bool = False, tries: int = 20):
    """``(server, None)`` bound on ``port`` or the next free one; ``(None, port)`` when Khordegir already runs there."""
    import errno
    last: Optional[OSError] = None
    for p in range(port, port + (1 if strict else tries)):
        try:
            return make(host, p), None
        except OSError as e:
            if e.errno not in (errno.EADDRINUSE, getattr(errno, "WSAEADDRINUSE", -1), 10048):
                raise
            last = e
            if khordegir_answers(p):
                return None, p
            print(f"  port {p} is used by another program — trying {p + 1}")
    raise last if last else OSError("no free port")


def serve(project_dir: str | Path, host: str = "0.0.0.0", port: int = 8765, open_app: bool = False,
          auto_setup: bool = True, strict_port: bool = False) -> int:
    app = LiveApp(project_dir)
    srv, running = bind_server(app.make_server, host, port, strict_port)
    if srv is None:
        url = f"http://127.0.0.1:{running}/studio"
        print(f"Khordegir Studio is already running: {url}")
        if open_app:
            open_studio_window(url)
            print("  Opened it.")
        return 0
    port = srv.server_address[1]
    ip = lan_ip()
    print(f"khordegir live · {app.meta['title']} · {app.meta['total']} beats")
    print(f"  STUDIO (record here, no OBS):          http://127.0.0.1:{port}/studio")
    print(f"  Stage (OBS Browser Source, 1920x1080): http://127.0.0.1:{port}/stage")
    print(f"  Prompter (this PC / 2nd monitor):      http://127.0.0.1:{port}/prompter")
    print(f"  Prompter (phone/tablet, same Wi-Fi):   http://{ip}:{port}/prompter")
    print(f"  Creator Quest (game plan + master prompt): http://127.0.0.1:{port}/quest")
    print("  Keys (any window): Right/Space/PageDown = next · Left/PageUp = back · B = blank · Home/End · 12 Enter = beat 12")
    print("  Studio: R = record/stop · ? = all shortcuts · recordings go to", app.pdir / "recordings")
    from .gpu import status as gpu_status
    g = gpu_status()
    print(f"  GPU: {g['nvidia'] or 'no NVIDIA GPU found'} · power {g['power']} · Finish encodes with {g['encoder']}"
          + ("" if g["nvidia"] else ""))
    if open_app:
        exe = open_studio_window(f"http://127.0.0.1:{port}/studio")
        print(f"  Opened the Studio window{' on the high-performance GPU (' + Path(exe).name + ')' if exe else ' in your browser'}")
    if auto_setup and os.environ.get("KHORDEGIR_NO_AUTOSETUP") != "1":
        app.start_setup()  # background: venv packages, dictionary, voice, Chromium — the Studio shows a banner
    print(f"  Exports & Uploads (its own window):    http://127.0.0.1:{port}/jobs")
    app.after_jobs.start()
    from . import cloud_sync  # Preferences → Cloud sync: at start, after changes, every 10 min (only when turned on)
    cloud_sync.start(app.store.folder)
    print("  Ctrl+C to stop.")
    try:
        serve_guarded(srv, app.jobs)
    finally:
        cloud_sync.stop_all(flush=True)  # changes of the last seconds go up before the Studio closes (8 s at most)
    return 0


def serve_guarded(srv: Any, jobs: Jobs, confirm_window: float = 5.0, out: Any = None) -> None:
    """serve_forever, but Ctrl+C while an export / upload runs asks first: a second Ctrl+C within ``confirm_window``
    seconds stops the job (it stays resumable) and the Studio. SIGTERM (the desktop app quitting, a service manager)
    also stops running jobs cleanly before the Studio exits, so no ffmpeg is left running on its own."""
    import signal
    out = out or sys.stdout
    armed = 0.0

    def on_term(*_a):
        raise SystemExit(0)
    try:
        if threading.current_thread() is threading.main_thread():
            signal.signal(signal.SIGTERM, on_term)
    except (ValueError, OSError):  # not the main thread / not supported here
        pass
    try:
        while True:
            try:
                srv.serve_forever()
                break
            except KeyboardInterrupt:
                busy = [j for j in jobs.running() if j.get("stoppable") and j.get("blocksQuit", True)]
                if busy and time.time() - armed > confirm_window:
                    armed = time.time()
                    lines = "\n".join(f"    {j['title']}: step {j['stepNo']}/{j['stepsTotal']} · {j['step']} · {j['pct']:.0f}%"
                                      + (f" · ETA {_mmss(j['eta'])}" if j.get("eta") is not None else "") for j in busy)
                    print(f"\n  An export/upload is running — quitting now would stop it:\n{lines}\n"
                          f"  Press Ctrl+C again within {confirm_window:.0f} s to stop it and quit (it stays resumable: "
                          "press Resume next time). The Studio keeps running.", file=out, flush=True)
                    continue
                break
    finally:
        stopped = jobs.stop_all()
        if stopped:
            print(f"  Stopped {len(stopped)} running job(s) — Resume continues them next time.", file=out, flush=True)
        srv.server_close()
