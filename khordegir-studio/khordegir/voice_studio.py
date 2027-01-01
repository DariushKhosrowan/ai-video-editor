"""Voice-only recording studio (roadmap phase 10): free voice recording with no script, no teleprompter and no slides.

The page (``live_ui/voice-studio.html``, route ``/voice``) picks a microphone, shows a live level meter, records any
number of takes with markers, and hands each take to this module, which keeps everything on disk:

    <root>/<session>/session.json          name, created, takes [{id, name, keep, markers, duration, level, clean, …}]
    <root>/<session>/takes/take-001.webm   the take as the browser recorded it (kept untouched)
    <root>/<session>/takes/take-001.wav    the same take as 48 kHz PCM (what everything else reads)
    <root>/<session>/takes/take-001.clean.wav   after "Clean up" (noise reduction and/or loudness normalization)
    <root>/<session>/takes/take-001.transcript.json / .txt   optional offline transcript (faster-whisper)
    <root>/<session>/exports/<name>.wav|.mp3 + <name>.markers.txt (Audacity labels) + <name>.markers.csv

``root`` is ``<project>/voice-studio`` when the Studio has a project open, otherwise ``$KHORDEGIR_VOICE_DIR`` or
``~/.khordegir/voice-studio``. No ``video.yaml`` and no script are needed or read.

Processing (ffmpeg only; the ML voice pipeline of ``voice_enhance.py`` is used for the "podcast" clean-up level):

* ``denoise``: ``light`` = high-pass 80 Hz + FFT denoiser (afftdn) whose floor is measured from the take's quietest
  stretch; ``podcast`` = the full ``voice_enhance.enhance`` chain (ML when installed); ``off``.
* ``normalize``: two-pass EBU R128 to ``lufs`` (default -16 LUFS) with a true-peak ceiling (``voice_enhance.normalize_only``).
* export: the chosen takes (default: the ones marked *keep*, else all) in order, the cleaned file when there is one,
  joined with a short gap, as WAV (24-bit) or MP3 (256k); the markers are shifted onto the joined timeline.

Nothing here talks to the network. The transcript is optional: without faster-whisper the call says how to install it.
"""
from __future__ import annotations

import csv
import io
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
TAKE_RE = re.compile(r"^take-\d{3,4}$")
RAW_EXTS = {"webm", "ogg", "opus", "wav", "mp4", "m4a", "mp3", "flac"}
DENOISE_LEVELS = ("off", "light", "podcast")
FORMATS = ("wav", "mp3")
DEFAULT_LUFS = -16.0
SR = 48000
MAX_MARKERS = 500
INSTALL_TRANSCRIPT = "pip install faster-whisper"


class VoiceStudioError(ValueError):
    """A request the studio cannot do (bad id, missing take, unknown format …) — shown to the user as is."""


class NotInstalled(RuntimeError):
    pass


def default_root() -> Path:
    env = os.environ.get("KHORDEGIR_VOICE_DIR")
    return Path(env).expanduser() if env else Path.home() / ".khordegir" / "voice-studio"


def slugify(name: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-")[:40].strip("-")
    return s or "voice"


def _ffmpeg() -> str:
    f = shutil.which("ffmpeg")
    if not f:
        raise VoiceStudioError("ffmpeg is not installed — the voice studio needs it to save takes")
    return f


def _run(args: List[str]) -> subprocess.CompletedProcess:
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode != 0:
        last = (r.stderr or "").strip().splitlines()[-1:] or ["(no message)"]
        raise VoiceStudioError("ffmpeg failed: " + last[0][:300])
    return r


def duration_of(path: Path) -> float:
    fp = shutil.which("ffprobe")
    if not fp:
        return 0.0
    r = subprocess.run([fp, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True)
    try:
        return round(float(r.stdout.strip()), 3)
    except ValueError:
        return 0.0


def levels(path: Path) -> Dict[str, float]:
    """Peak (dBFS), integrated loudness (LUFS) and the noise floor (the quietest 0.5 s window, dBFS) of a take."""
    r = subprocess.run([_ffmpeg(), "-hide_banner", "-nostats", "-i", str(path), "-af",
                        "astats=metadata=1:reset=24,ametadata=print:key=lavfi.astats.Overall.RMS_level,"
                        "ebur128=framelog=quiet", "-f", "null", "-"], capture_output=True, text=True)
    txt = r.stderr + r.stdout
    rms = [float(m) for m in re.findall(r"RMS_level=(-?\d+(?:\.\d+)?)", txt)]
    peak = re.findall(r"Peak level dB:\s*(-?\d+(?:\.\d+)?|-inf)", txt)
    lufs = re.findall(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", txt)
    pk = max((float(p) for p in peak if p != "-inf"), default=-90.0) if peak else None
    if pk is None:  # older ffmpeg prints the peak only per channel in astats
        pks = re.findall(r"Max level dB:\s*(-?\d+(?:\.\d+)?)", txt)
        pk = max((float(p) for p in pks), default=-90.0)
    floor = min(rms) if rms else -90.0
    return {"peak_db": round(pk, 1), "lufs": round(float(lufs[-1]), 1) if lufs else -70.0,
            "noise_floor_db": round(max(-90.0, floor), 1), "clipped": pk >= -0.1}


def denoise_filter(noise_floor_db: float) -> str:
    """The light clean-up: rumble off, then an FFT denoiser that follows the take's own noise floor."""
    nf = max(-80.0, min(-20.0, float(noise_floor_db)))
    nr = 12 if nf < -60 else 18 if nf < -45 else 24
    return f"highpass=f=80,afftdn=nr={nr}:nf={nf:.0f}:tn=1"


def audacity_labels(markers: List[Dict[str, Any]]) -> str:
    return "".join(f"{float(m['t']):.3f}\t{float(m['t']):.3f}\t{str(m.get('label') or '').replace(chr(9), ' ').replace(chr(10), ' ')}\n"
                   for m in markers)


def clean_markers(raw: Any, duration: Optional[float] = None) -> List[Dict[str, Any]]:
    out = []
    for m in (raw or [])[:MAX_MARKERS] if isinstance(raw, list) else []:
        if isinstance(m, (int, float)):
            m = {"t": m}
        if not isinstance(m, dict):
            continue
        try:
            t = float(m.get("t"))
        except (TypeError, ValueError):
            continue
        if t != t or t < 0:
            continue
        if duration:
            t = min(t, duration)
        out.append({"t": round(t, 3), "label": str(m.get("label") or "")[:120]})
    return sorted(out, key=lambda m: m["t"])


def whisper_engine() -> Optional[Callable[[Path, str], List[Dict[str, Any]]]]:
    """faster-whisper (offline, model from the local cache / downloaded once) → [{start, end, text}]; None if missing."""
    if os.environ.get("KHORDEGIR_ASR", "").lower() in ("off", "0", "no"):
        return None
    try:
        from faster_whisper import WhisperModel  # type: ignore  # noqa: F401
    except ImportError:
        return None

    def run(wav: Path, lang: str) -> List[Dict[str, Any]]:
        from faster_whisper import WhisperModel  # type: ignore
        model = WhisperModel(os.environ.get("KHORDEGIR_VOICE_ASR_MODEL", "small"), device="auto", compute_type="int8")
        segs, _ = model.transcribe(str(wav), language=None if lang in ("", "auto") else lang, vad_filter=True)
        return [{"start": round(float(s.start), 2), "end": round(float(s.end), 2), "text": s.text.strip()} for s in segs]
    return run


class VoiceStudio:
    def __init__(self, root: Optional[Path] = None, transcriber: Optional[Callable[[Path, str], List[Dict[str, Any]]]] = None,
                 clock: Callable[[], float] = time.time):
        self.root = Path(root) if root else default_root()
        self._transcriber = transcriber
        self.clock = clock
        self.lock = threading.RLock()

    # ---------------------------------------------------------------- paths and ids
    def _sdir(self, sid: str) -> Path:
        if not isinstance(sid, str) or not ID_RE.match(sid):
            raise VoiceStudioError("bad session id")
        d = self.root / sid
        if not (d / "session.json").is_file():
            raise VoiceStudioError(f"no voice session {sid}")
        return d

    @staticmethod
    def _tid(tid: Any) -> str:
        if not isinstance(tid, str) or not TAKE_RE.match(tid):
            raise VoiceStudioError("bad take id")
        return tid

    def _load(self, sid: str) -> Dict[str, Any]:
        return json.loads((self._sdir(sid) / "session.json").read_text(encoding="utf-8"))

    def _save(self, sid: str, doc: Dict[str, Any]) -> None:
        p = self.root / sid / "session.json"
        tmp = p.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, p)

    def _take(self, doc: Dict[str, Any], tid: str) -> Dict[str, Any]:
        tid = self._tid(tid)
        for t in doc["takes"]:
            if t["id"] == tid:
                return t
        raise VoiceStudioError(f"no take {tid}")

    def path_of(self, sid: str, tid: str, kind: str = "audio") -> Path:
        """The file behind a take: raw (as recorded), wav, clean, or audio (clean when there is one, else wav)."""
        with self.lock:
            doc = self._load(sid)
            t = self._take(doc, tid)
        d = self.root / sid / "takes"
        name = {"raw": t.get("raw"), "wav": t.get("wav"), "clean": t.get("clean"),
                "audio": t.get("clean") or t.get("wav")}.get(kind)
        if not name:
            raise VoiceStudioError(f"take {tid} has no {kind} file")
        return d / name

    def export_path(self, sid: str, name: str) -> Path:
        d = (self._sdir(sid) / "exports").resolve()
        f = (d / name).resolve()
        if f.parent != d or not f.is_file():
            raise VoiceStudioError("no such export")
        return f

    # ---------------------------------------------------------------- sessions
    def status(self) -> Dict[str, Any]:
        return {"ok": True, "root": str(self.root), "ffmpeg": bool(shutil.which("ffmpeg")),
                "transcript": {"available": self.transcriber() is not None, "install": INSTALL_TRANSCRIPT},
                "denoise": list(DENOISE_LEVELS), "formats": list(FORMATS), "lufs": DEFAULT_LUFS,
                "sessions": self.sessions()}

    def transcriber(self):
        return self._transcriber if self._transcriber is not None else whisper_engine()

    def sessions(self) -> List[Dict[str, Any]]:
        out = []
        if self.root.is_dir():
            for d in self.root.iterdir():
                f = d / "session.json"
                if d.is_dir() and ID_RE.match(d.name) and f.is_file():
                    try:
                        doc = json.loads(f.read_text(encoding="utf-8"))
                    except (OSError, ValueError):
                        continue
                    out.append({"id": d.name, "name": doc.get("name") or d.name, "created": doc.get("created"),
                                "updated": doc.get("updated"), "takes": len(doc.get("takes") or []),
                                "seconds": round(sum(float(t.get("duration") or 0) for t in doc.get("takes") or []), 1)})
        return sorted(out, key=lambda s: -(s.get("updated") or s.get("created") or 0))

    def create_session(self, name: str = "") -> Dict[str, Any]:
        name = (name or "").strip()[:80] or time.strftime("Voice %Y-%m-%d %H:%M", time.localtime(self.clock()))
        with self.lock:
            self.root.mkdir(parents=True, exist_ok=True)
            base = slugify(name)
            sid, n = base, 2
            while (self.root / sid).exists():
                sid, n = f"{base}-{n}", n + 1
            (self.root / sid / "takes").mkdir(parents=True)
            now = self.clock()
            doc = {"version": 1, "name": name, "created": now, "updated": now, "takes": [], "next": 1}
            self._save(sid, doc)
        return dict(doc, id=sid)

    def session(self, sid: str) -> Dict[str, Any]:
        with self.lock:
            return dict(self._load(sid), id=sid)

    def rename_session(self, sid: str, name: str) -> Dict[str, Any]:
        with self.lock:
            doc = self._load(sid)
            doc["name"] = (name or "").strip()[:80] or doc["name"]
            doc["updated"] = self.clock()
            self._save(sid, doc)
            return dict(doc, id=sid)

    # ---------------------------------------------------------------- takes
    def add_take(self, sid: str, data: bytes, ext: str = "webm", markers: Any = None, device: str = "",
                 name: str = "") -> Dict[str, Any]:
        ext = (ext or "webm").lower().lstrip(".")
        if ext not in RAW_EXTS:
            raise VoiceStudioError(f"unsupported audio type .{ext}")
        if not data:
            raise VoiceStudioError("the take is empty (no audio was recorded)")
        with self.lock:
            doc = self._load(sid)
            num = int(doc.get("next") or len(doc["takes"]) + 1)
            doc["next"] = num + 1
            self._save(sid, doc)
        tid = f"take-{num:03d}"
        d = self.root / sid / "takes"
        raw = d / f"{tid}.{ext}" if ext != "wav" else d / f"{tid}.source.wav"
        raw.write_bytes(data)
        wav = d / f"{tid}.wav"
        part = d / f"{tid}.partial.wav"
        try:  # -fflags +genpts: a MediaRecorder WebM has no duration in its header
            _run([_ffmpeg(), "-y", "-hide_banner", "-fflags", "+genpts", "-i", str(raw), "-vn", "-ac", "1", "-ar", str(SR),
                  "-c:a", "pcm_s24le", str(part)])
            os.replace(part, wav)
        except VoiceStudioError:
            part.unlink(missing_ok=True)
            raw.unlink(missing_ok=True)
            raise VoiceStudioError("the recording could not be read (the file is damaged or not audio)")
        dur = duration_of(wav)
        take = {"id": tid, "name": (name or "").strip()[:80] or f"Take {num}", "raw": raw.name, "wav": wav.name,
                "clean": None, "processing": None, "keep": False, "device": str(device or "")[:120],
                "created": self.clock(), "duration": dur, "markers": clean_markers(markers, dur), "level": levels(wav),
                "transcript": None}
        with self.lock:
            doc = self._load(sid)
            doc["takes"].append(take)
            doc["updated"] = self.clock()
            self._save(sid, doc)
        return take

    def update_take(self, sid: str, tid: str, changes: Dict[str, Any]) -> Dict[str, Any]:
        with self.lock:
            doc = self._load(sid)
            t = self._take(doc, tid)
            if "name" in changes:
                t["name"] = str(changes["name"] or "").strip()[:80] or t["name"]
            if "keep" in changes:
                t["keep"] = bool(changes["keep"])
            if "markers" in changes:
                t["markers"] = clean_markers(changes["markers"], t.get("duration"))
            if "addMarker" in changes:
                t["markers"] = clean_markers(t["markers"] + [changes["addMarker"]], t.get("duration"))
            doc["updated"] = self.clock()
            self._save(sid, doc)
            return t

    def delete_take(self, sid: str, tid: str) -> Dict[str, Any]:
        with self.lock:
            doc = self._load(sid)
            t = self._take(doc, tid)
            doc["takes"] = [x for x in doc["takes"] if x["id"] != t["id"]]
            doc["updated"] = self.clock()
            self._save(sid, doc)
        for f in (self.root / sid / "takes").glob(t["id"] + ".*"):
            f.unlink(missing_ok=True)
        return dict(doc, id=sid)

    def process_take(self, sid: str, tid: str, denoise: str = "light", normalize: bool = True,
                     lufs: Any = DEFAULT_LUFS, log: Optional[Callable[[str], None]] = None) -> Dict[str, Any]:
        """Clean up a take into ``take-NNN.clean.wav``. The original wav and the raw recording are never touched."""
        denoise = denoise if denoise in DENOISE_LEVELS else "light"
        try:
            target = max(-30.0, min(-9.0, float(lufs)))
        except (TypeError, ValueError):
            target = DEFAULT_LUFS
        if denoise == "off" and not normalize:
            raise VoiceStudioError("choose noise cleanup, loudness normalization or both")
        wav = self.path_of(sid, tid, "wav")
        with self.lock:
            doc = self._load(sid)
            t = self._take(doc, tid)
            lvl = t.get("level") or {}
        out = wav.with_name(wav.stem + ".clean.wav")
        with tempfile.TemporaryDirectory(prefix="kh-voice-studio-") as tmpd:
            stage = wav
            if denoise == "light":
                stage = Path(tmpd) / "denoised.wav"
                _run([_ffmpeg(), "-y", "-hide_banner", "-i", str(wav), "-af", denoise_filter(lvl.get("noise_floor_db", -60.0)),
                      "-c:a", "pcm_s24le", str(stage)])
            elif denoise == "podcast":
                from . import voice_enhance as ve
                stage = Path(tmpd) / "enhanced.wav"
                ve.enhance(wav, stage, target_lufs=target, log=log)
            if normalize and denoise != "podcast":  # the podcast chain already ends on the loudness target
                from . import voice_enhance as ve
                ve.normalize_only(stage, out, target_lufs=target, log=log)
            else:
                shutil.copyfile(stage, out)
        after = levels(out)
        with self.lock:
            doc = self._load(sid)
            t = self._take(doc, tid)
            t["clean"] = out.name
            t["processing"] = {"denoise": denoise, "normalize": bool(normalize), "lufs": target, "after": after}
            doc["updated"] = self.clock()
            self._save(sid, doc)
            return t

    def undo_process(self, sid: str, tid: str) -> Dict[str, Any]:
        with self.lock:
            doc = self._load(sid)
            t = self._take(doc, tid)
            if t.get("clean"):
                (self.root / sid / "takes" / t["clean"]).unlink(missing_ok=True)
            t["clean"], t["processing"] = None, None
            self._save(sid, doc)
            return t

    # ---------------------------------------------------------------- export
    def export(self, sid: str, takes: Optional[List[str]] = None, fmt: str = "wav", processed: bool = True,
               gap: float = 0.5, name: str = "") -> Dict[str, Any]:
        fmt = (fmt or "wav").lower()
        if fmt not in FORMATS:
            raise VoiceStudioError(f"unknown format {fmt} (wav or mp3)")
        gap = max(0.0, min(5.0, float(gap or 0)))
        with self.lock:
            doc = self._load(sid)
            if takes:
                chosen = [self._take(doc, t) for t in takes]
            else:
                chosen = [t for t in doc["takes"] if t.get("keep")] or list(doc["takes"])
        if not chosen:
            raise VoiceStudioError("there are no takes to export yet")
        d = self.root / sid / "takes"
        files = [d / ((t.get("clean") if processed else None) or t["wav"]) for t in chosen]
        for f in files:
            if not f.is_file():
                raise VoiceStudioError(f"{f.name} is missing")
        out_dir = self.root / sid / "exports"
        out_dir.mkdir(exist_ok=True)
        base = slugify(name or doc.get("name") or sid)
        out = out_dir / f"{base}.{fmt}"
        n = 2
        while out.exists():
            out, n = out_dir / f"{base}-{n}.{fmt}", n + 1
        ins: List[str] = []
        graph = []
        for i, f in enumerate(files):
            ins += ["-i", str(f)]
            graph.append(f"[{i}:a]aresample={SR},aformat=channel_layouts=mono[a{i}]")
        labels = []
        k = 0
        for i in range(len(files)):
            labels.append(f"[a{i}]")
            if gap and i < len(files) - 1:
                graph.append(f"anullsrc=r={SR}:cl=mono,atrim=duration={gap:.3f}[g{k}]")
                labels.append(f"[g{k}]")
                k += 1
        graph.append("".join(labels) + f"concat=n={len(labels)}:v=0:a=1[out]")
        codec = ["-c:a", "pcm_s24le"] if fmt == "wav" else ["-c:a", "libmp3lame", "-b:a", "256k"]
        part = out.with_name(out.stem + ".partial." + fmt)
        _run([_ffmpeg(), "-y", "-hide_banner", *ins, "-filter_complex", ";".join(graph), "-map", "[out]", *codec,
              "-ar", str(SR), str(part)])
        os.replace(part, out)
        markers, at = [], 0.0
        for t in chosen:
            markers.append({"t": round(at, 3), "label": f"▶ {t['name']}"})
            markers += [{"t": round(at + m["t"], 3), "label": m.get("label") or ""} for m in t.get("markers") or []]
            at += float(t.get("duration") or 0) + gap
        (out_dir / f"{out.stem}.markers.txt").write_text(audacity_labels(markers), encoding="utf-8")
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["seconds", "label"])
        for m in markers:
            w.writerow([f"{m['t']:.3f}", m["label"]])
        (out_dir / f"{out.stem}.markers.csv").write_text(buf.getvalue(), encoding="utf-8")
        return {"ok": True, "file": out.name, "path": str(out), "format": fmt, "takes": [t["id"] for t in chosen],
                "duration": duration_of(out), "markers": markers, "labels": f"{out.stem}.markers.txt",
                "csv": f"{out.stem}.markers.csv"}

    # ---------------------------------------------------------------- transcript
    def transcript(self, sid: str, tid: str, lang: str = "auto") -> Dict[str, Any]:
        eng = self.transcriber()
        if eng is None:
            raise NotInstalled(f"offline transcript needs faster-whisper: {INSTALL_TRANSCRIPT}")
        wav = self.path_of(sid, tid, "audio")
        segs = eng(wav, lang if re.match(r"^[a-z]{2,3}$|^auto$", lang or "") else "auto")
        text = "\n".join(s["text"] for s in segs if s.get("text"))
        base = wav.parent / self._tid(tid)
        Path(str(base) + ".transcript.json").write_text(json.dumps(segs, ensure_ascii=False, indent=1), encoding="utf-8")
        Path(str(base) + ".transcript.txt").write_text(text + "\n", encoding="utf-8")
        with self.lock:
            doc = self._load(sid)
            t = self._take(doc, tid)
            t["transcript"] = {"file": f"{tid}.transcript.txt", "segments": len(segs), "text": text[:4000]}
            self._save(sid, doc)
            return t
