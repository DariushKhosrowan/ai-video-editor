"""Best-take auto-pick: score every take of every beat across a flagged session's parts and stitch the best ones.

A flagged session (``recordings/<name>.session.json``) is several parts: you flag a spot (A), continue from it (R), and
the new part re-records from that beat. Each part's beat sidecar (``<part>.beats.json``) says when every beat came on
screen, so the same beat usually exists more than once — in the part you flagged (also after the flag, when you kept
going) and in the part that re-recorded it. Finish session normally keeps the newest attempt (each part cut at its
flag). Best takes looks at all of them instead and picks, per beat, the take that sounds and looks best:

* **Sound level** — the voice's level (RMS of the voiced frames) in a good range, not too quiet, not too hot;
* **Clipping** — samples at full scale;
* **Silence** — how much of the take is silence, and long pauses inside it;
* **Script** — when a transcript of the part exists (``<part>.words.json``: ``[{w, start, end}]``, written by
  ``--asr`` with faster-whisper, or by any tool), the words heard are matched to the beat's ``say:`` (how much of the
  line was said, restarts like "the the" / "in the — in the", fillers); without one, how complete the take is (voiced
  time against the line's length) and short false starts;
* **Flagged** — a take you flagged (A) during, or that was cut by its flag, is marked down;
* **Face in frame** — the face found in a few frames (BlazeFace, when the presenter's model runner is installed);
* **Sharpness** — the variance of the Laplacian of a few frames, relative to the other takes of the beat.

The picks are saved next to the session as ``<name>.picks.json`` (each take's score, its measurements and the reasons in
plain words). You can override any beat in Studio (Export → Best takes…); a new analysis keeps your overrides. While the
picks are switched on ("Use the best takes when finishing this session", on after an analysis) Export → Finish session
stitches the picks, beat by beat, instead of cutting the parts at their flags; switch it off to go back. Picks made
before the session got new parts are out of date and not used (the Finish log says so).

CLI: ``khordegir best-take recordings/<name>.session.json [--asr] [--pick BEAT=TAKE] [--auto BEAT] [--off | --on]``;
``khordegir finish <session> --no-picks`` stitches at the flags whatever the picks say.
"""
from __future__ import annotations

import difflib
import json
import math
import os
import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

PICKS_SUFFIX = ".picks.json"
SESSION_SUFFIX = ".session.json"
VERSION = 1
SR = 16000          # analysis sample rate (mono)
FRAME = 0.05        # 50 ms analysis frames
WEIGHTS: Dict[str, float] = {"level": 0.15, "clipping": 0.15, "silence": 0.15, "script": 0.30, "face": 0.15, "sharpness": 0.10}
FLAG_FACTOR = 0.55  # a take you flagged keeps 55 % of its score
FILLERS = {"um", "uh", "er", "erm", "ah", "hmm", "mm", "uhm"}
WORDS_PER_SEC = 2.3  # a calm read; the take's voiced time is compared with the line's words at this pace


# ------------------------------------------------------------------ files
def picks_path(session_file: str | Path) -> Path:
    sf = Path(session_file)
    base = sf.name[: -len(SESSION_SUFFIX)] if sf.name.endswith(SESSION_SUFFIX) else sf.stem
    return sf.with_name(base + PICKS_SUFFIX)


def _sidecar(part: Path) -> Dict[str, Any]:
    p = part.with_name(part.stem + ".beats.json")
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}
    except (OSError, ValueError):
        return {}


def _parts(session: Dict[str, Any]) -> List[Dict[str, Any]]:
    return [s for s in session.get("segments") or [] if isinstance(s, dict) and s.get("name")]


def _sig(f: Path) -> str:
    try:
        st = f.stat()
        return f"{st.st_size}:{int(st.st_mtime)}"
    except OSError:
        return "missing"


def parts_sig(session_file: Path, session: Optional[Dict[str, Any]] = None) -> List[List[str]]:
    """[[part name, size:mtime]] — picks made for other parts (a new retake since) are out of date."""
    sf = Path(session_file)
    session = session if session is not None else json.loads(sf.read_text(encoding="utf-8"))
    return [[Path(str(s["name"])).name, _sig(sf.parent / Path(str(s["name"])).name)] for s in _parts(session)]


def load(session_file: str | Path) -> Optional[Dict[str, Any]]:
    p = picks_path(session_file)
    try:
        d = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None
    except (OSError, ValueError):
        return None
    return d if isinstance(d, dict) and d.get("beats") is not None else None


def save(session_file: str | Path, picks: Dict[str, Any]) -> Path:
    p = picks_path(session_file)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(picks, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, p)
    return p


def is_stale(session_file: str | Path, picks: Optional[Dict[str, Any]] = None) -> bool:
    picks = picks if picks is not None else load(session_file)
    if not picks:
        return False
    try:
        return picks.get("parts") != parts_sig(Path(session_file))
    except (OSError, ValueError):
        return True


# ------------------------------------------------------------------ takes
def takes_of(session_file: str | Path) -> Dict[int, List[Dict[str, Any]]]:
    """{beat: [take]} — every stretch of every part where that beat was on screen (also after a part's flag)."""
    from .finish import beat_segments
    sf = Path(session_file)
    session = json.loads(sf.read_text(encoding="utf-8"))
    flags = [f for f in session.get("flags") or [] if isinstance(f, dict)]
    out: Dict[int, List[Dict[str, Any]]] = {}
    for i, seg in enumerate(_parts(session)):
        part = sf.parent / Path(str(seg["name"])).name
        side = _sidecar(part)
        if not part.is_file() or not side:
            continue
        keep = seg.get("keep")
        for beat, start, dur in beat_segments(side):
            if dur < 0.3:
                continue
            end = start + dur
            # a flag (A) during this take: the flag names its beat; a flag at the very start of the next beat is not this one's
            flagged = any(int(f.get("seg", -1)) == i and (int(f["beat"]) == int(beat) and start - 0.5 <= float(f.get("t") or 0) <= end + 0.5
                                                          if f.get("beat") else start + 0.2 < float(f.get("t") or 0) < end - 0.2)
                          for f in flags)
            cut = keep is not None and start < float(keep) < end - 0.2
            out.setdefault(int(beat), []).append({"id": f"{part.name}@{start:.3f}", "part": part.name, "seg": i,
                                                  "start": round(start, 3), "dur": round(dur, 3),
                                                  "flagged": bool(flagged or cut), "after_flag": keep is not None and start >= float(keep) - 1e-3})
    return dict(sorted(out.items()))


# ------------------------------------------------------------------ measurements
def _ffmpeg() -> str:
    f = shutil.which("ffmpeg")
    if not f:
        raise RuntimeError("ffmpeg not found")
    return f


def decode_audio(part: Path) -> Any:
    """The part's audio as mono 16 kHz floats in -1..1 (numpy array, or a list without numpy)."""
    raw = subprocess.run([_ffmpeg(), "-v", "error", "-i", str(part), "-vn", "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, check=False).stdout
    try:
        import numpy as np  # type: ignore
        return np.frombuffer(raw, dtype="<i2").astype("float32") / 32768.0
    except ImportError:  # pragma: no cover — numpy is in requirements.txt
        import array
        a = array.array("h")
        a.frombytes(raw[: len(raw) // 2 * 2])
        return [x / 32768.0 for x in a]


def _frames_db(samples: Any) -> List[float]:
    n = int(SR * FRAME)
    try:
        import numpy as np  # type: ignore
        s = np.asarray(samples, dtype="float32")
        k = len(s) // n
        if k == 0:
            return []
        rms = np.sqrt(np.mean(s[: k * n].reshape(k, n) ** 2, axis=1) + 1e-12)
        return list(20 * np.log10(rms + 1e-9))
    except ImportError:  # pragma: no cover
        out = []
        for i in range(0, len(samples) - n + 1, n):
            ch = samples[i:i + n]
            out.append(20 * math.log10(math.sqrt(sum(x * x for x in ch) / n + 1e-12) + 1e-9))
        return out


def _clipped(samples: Any) -> float:
    try:
        import numpy as np  # type: ignore
        s = np.abs(np.asarray(samples, dtype="float32"))
        return float(np.mean(s >= 0.985)) if len(s) else 0.0
    except ImportError:  # pragma: no cover
        return sum(1 for x in samples if abs(x) >= 0.985) / max(1, len(samples))


def _runs(mask: Sequence[bool]) -> List[Tuple[int, int, bool]]:
    out: List[Tuple[int, int, bool]] = []
    for i, m in enumerate(mask):
        if out and out[-1][2] == m:
            out[-1] = (out[-1][0], i + 1, m)
        else:
            out.append((i, i + 1, m))
    return out


def audio_metrics(samples: Any, noise_db: float) -> Dict[str, Any]:
    """Level, clipping, silence, long pauses and short false starts of one take's samples."""
    db = _frames_db(samples)
    if not db:
        return {"speech_db": None, "clip": 0.0, "silence": 1.0, "voiced_sec": 0.0, "long_pauses": 0, "false_starts": 0}
    thr = max(-50.0, min(noise_db + 10.0, -35.0))  # 10 dB over the room, never above -35 dB (a part with no silence)
    voiced = [d > thr for d in db]
    vs = [d for d, v in zip(db, voiced) if v]
    speech = 10 * math.log10(sum(10 ** (d / 10) for d in vs) / len(vs)) if vs else None
    runs = _runs(voiced)
    # inside the take (leading / trailing silence is normal: you breathe before the line, the beat waits after it)
    inner = runs[1:-1] if len(runs) > 2 else []
    long_pauses = sum(1 for a, b, v in inner if not v and (b - a) * FRAME >= 2.0)
    first = next((a for a, b, v in runs if v), None)
    false_starts = 0
    if first is not None:  # a short burst, a pause, then the line again — in the first seconds of the take
        for j, (a, b, v) in enumerate(runs):
            if a * FRAME > 4.0:
                break
            if v and (b - a) * FRAME < 0.6 and j + 1 < len(runs) and not runs[j + 1][2] and (runs[j + 1][1] - runs[j + 1][0]) * FRAME >= 0.6 \
                    and j + 2 < len(runs):
                false_starts += 1
    return {"speech_db": None if speech is None else round(speech, 1), "clip": round(_clipped(samples), 5),
            "silence": round(1 - len(vs) / len(db), 3), "voiced_sec": round(len(vs) * FRAME, 2),
            "long_pauses": long_pauses, "false_starts": false_starts}


def _norm_word(w: str) -> str:
    return re.sub(r"[^\w']+", "", str(w).lower().replace("’", "'"))


def script_words(say: str) -> List[str]:
    try:
        from .youtube_timing import clean_say
        say = clean_say(say)
    except Exception:  # noqa: BLE001
        pass
    return [w for w in (_norm_word(x) for x in str(say or "").split()) if w]


def transcript_metrics(script: List[str], heard: List[str]) -> Dict[str, Any]:
    """How the heard words match the line: coverage (share of the script said), similarity, restarts, fillers."""
    fillers = sum(1 for w in heard if w in FILLERS)
    hw = [w for w in heard if w not in FILLERS]
    restarts = 0
    i = 0
    while i < len(hw):  # an immediate repeat of 1-3 words that the script does not repeat ("the the", "in the in the")
        hit = 0
        for n in (3, 2, 1):
            if i + 2 * n <= len(hw) and hw[i:i + n] == hw[i + n:i + 2 * n] and not _in_seq(script, hw[i:i + n] * 2):
                hit = n
                break
        if hit:
            restarts += 1
            i += hit
        else:
            i += 1
    if not script:
        return {"coverage": None, "similarity": None, "restarts": restarts, "fillers": fillers, "heard": len(hw)}
    sm = difflib.SequenceMatcher(None, script, hw, autojunk=False)
    matched = sum(b.size for b in sm.get_matching_blocks())
    return {"coverage": round(matched / len(script), 3), "similarity": round(sm.ratio(), 3), "restarts": restarts,
            "fillers": fillers, "heard": len(hw)}


def _in_seq(seq: List[str], sub: List[str]) -> bool:
    n = len(sub)
    return any(seq[k:k + n] == sub for k in range(len(seq) - n + 1))


def load_words(part: Path) -> Optional[List[Dict[str, Any]]]:
    """A transcript of the part: ``<part>.words.json`` ([{w, start, end}] or {"words": [...]}) — None when there is none."""
    for f in (part.with_name(part.stem + ".words.json"), part.with_name(part.stem + ".transcript.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else None
        except (OSError, ValueError):
            d = None
        if isinstance(d, dict):
            d = d.get("words")
        if isinstance(d, list):
            return [w for w in d if isinstance(w, dict) and "w" in w and "start" in w]
    return None


def transcribe(part: Path, log: Callable[[str], None]) -> Optional[List[Dict[str, Any]]]:
    """faster-whisper word timestamps for the part (``--asr``), cached as ``<part>.words.json``; None when unavailable."""
    from .youtube_timing import asr_words
    words = asr_words(part)
    if words is None:
        log(f"  {part.name}: no speech recogniser (pip install faster-whisper) — the script check uses the take's length")
        return None
    part.with_name(part.stem + ".words.json").write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
    return words


class _Faces:
    """BlazeFace on a few frames (presenter_ml.FaceFinder); unavailable → None (the face is not scored)."""

    def __init__(self) -> None:
        self.fn: Any = None
        try:
            from .presenter_ml import FaceFinder
            self.fn = FaceFinder()
        except Exception:  # noqa: BLE001 — no LiteRT / tflite runtime or model here
            self.fn = None

    def __call__(self, rgb: Any) -> Optional[Dict[str, Any]]:
        return self.fn(rgb) if self.fn is not None else None


def grab_frames(part: Path, start: float, dur: float, n: int = 3, width: int = 256) -> List[Any]:
    """``n`` frames spread over the take as RGB arrays (h, w, 3) uint8; [] for an audio-only part or without numpy."""
    try:
        import numpy as np  # type: ignore
    except ImportError:  # pragma: no cover
        return []
    ffprobe = shutil.which("ffprobe")
    if ffprobe:
        r = subprocess.run([ffprobe, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(part)],
                           capture_output=True, text=True)
        try:
            w0, h0 = (int(x) for x in r.stdout.strip().split(",")[:2])
        except ValueError:
            return []
    else:  # pragma: no cover
        return []
    h = max(2, int(round(width * h0 / max(1, w0) / 2)) * 2)
    frames = []
    for k in range(n):
        t = start + dur * (k + 1) / (n + 1)
        raw = subprocess.run([_ffmpeg(), "-v", "error", "-ss", f"{t:.3f}", "-i", str(part), "-frames:v", "1", "-vf", f"scale={width}:{h}",
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        if len(raw) == width * h * 3:
            frames.append(np.frombuffer(raw, dtype=np.uint8).reshape(h, width, 3))
    return frames


def sharpness(rgb: Any) -> float:
    """Variance of the Laplacian of the grey picture (higher = sharper)."""
    import numpy as np  # type: ignore
    g = rgb.astype("float32") @ np.array([0.299, 0.587, 0.114], dtype="float32")
    lap = -4 * g[1:-1, 1:-1] + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]
    return float(lap.var())


def face_metric(dets: List[Optional[Dict[str, Any]]]) -> Optional[float]:
    """Share of frames with a clear face inside the frame (not cut by an edge), None when faces were not looked for."""
    if not dets or all(d is None for d in dets):
        return None if all(d is None for d in dets) else 0.0
    good = 0
    for d in dets:
        if not d or d.get("score", 0) < 0.6:
            continue
        x, y, w, h = d["box"]
        if x >= -0.02 and y >= -0.02 and x + w <= 1.02 and y + h <= 1.02 and w >= 0.06:
            good += 1
    return good / len(dets)


# ------------------------------------------------------------------ scoring
def _lin(x: float, lo: float, hi: float) -> float:
    return max(0.0, min(1.0, (x - lo) / (hi - lo))) if hi != lo else 1.0


def score_take(m: Dict[str, Any], expected_sec: Optional[float], has_script: bool) -> Tuple[float, Dict[str, float], List[str]]:
    """(score 0-100, sub-scores 0-1, reasons) from one take's measurements ``m``."""
    sub: Dict[str, Optional[float]] = {}
    why: List[str] = []
    sd = m.get("speech_db")
    if sd is None:
        sub["level"] = 0.0
        why.append("no voice heard")
    else:
        sub["level"] = min(_lin(sd, -42, -26), 1 - _lin(sd, -9, -3))
        if sd < -30:
            why.append(f"quiet ({sd:.0f} dB)")
        elif sd > -9:
            why.append(f"very loud ({sd:.0f} dB)")
    clip = m.get("clip") or 0.0
    sub["clipping"] = 1 - _lin(clip, 0.0, 0.003)
    if clip >= 0.0003:
        why.append(f"clipping {clip * 100:.2f} %")
    sil = m.get("silence", 0.0)
    sub["silence"] = (1 - _lin(sil, 0.4, 0.85)) * (0.75 ** min(4, m.get("long_pauses", 0)))
    if m.get("long_pauses"):
        why.append(f"{m['long_pauses']} long pause{'s' if m['long_pauses'] > 1 else ''}")
    if sil > 0.6:
        why.append(f"{round(sil * 100)} % silence")
    tm = m.get("transcript")
    if tm and tm.get("coverage") is not None:
        s = 0.6 * tm["coverage"] + 0.4 * tm["similarity"] - 0.12 * tm["restarts"] - 0.05 * tm["fillers"]
        sub["script"] = max(0.0, min(1.0, s))
        why.append(f"says {round(tm['coverage'] * 100)} % of the line")
        if tm["restarts"]:
            why.append(f"{tm['restarts']} restart{'s' if tm['restarts'] > 1 else ''}")
        if tm["fillers"]:
            why.append(f"{tm['fillers']} filler{'s' if tm['fillers'] > 1 else ''} (um / uh)")
    elif has_script and expected_sec:
        r = (m.get("voiced_sec") or 0.0) / expected_sec
        sub["script"] = min(_lin(r, 0.25, 0.7), 1 - _lin(r, 1.8, 3.0)) * (0.7 ** min(3, m.get("false_starts", 0)))
        if r < 0.7:
            why.append(f"cut short ({round(r * 100)} % of the line's length)")
        if m.get("false_starts"):
            why.append(f"{m['false_starts']} false start{'s' if m['false_starts'] > 1 else ''}")
    else:
        sub["script"] = None
    sub["face"] = m.get("face")
    if sub["face"] is not None and sub["face"] < 0.67:
        why.append("face not in frame" if sub["face"] < 0.34 else "face out of frame at times")
    sub["sharpness"] = m.get("sharp_rel")
    if sub["sharpness"] is not None and sub["sharpness"] < 0.6:
        why.append("softer picture")
    tot = sum(WEIGHTS[k] for k, v in sub.items() if v is not None)
    score = sum(WEIGHTS[k] * v for k, v in sub.items() if v is not None) / tot if tot else 0.0
    if m.get("flagged"):
        score *= FLAG_FACTOR
        why.insert(0, "you flagged this take")
    return round(score * 100, 1), {k: round(v, 3) for k, v in sub.items() if v is not None}, why


def analyze(session_file: str | Path, *, asr: bool = False, log: Optional[Callable[[str], None]] = None,
            faces: Any = None, keep_overrides: bool = True) -> Dict[str, Any]:
    """Score every take of every beat and save the picks next to the session (overrides made in Studio are kept)."""
    say = log or (lambda m: None)
    sf = Path(session_file).resolve()
    session = json.loads(sf.read_text(encoding="utf-8"))
    takes = takes_of(sf)
    if not takes:
        raise ValueError("no beats found in the session's parts (each part needs its .beats.json)")
    scripts = _scripts(sf, session)
    faces = faces if faces is not None else _Faces()
    audio: Dict[str, Tuple[Any, float]] = {}
    words: Dict[str, Optional[List[Dict[str, Any]]]] = {}
    for part in sorted({t["part"] for ts in takes.values() for t in ts}):
        f = sf.parent / part
        s = decode_audio(f)
        db = sorted(_frames_db(s))
        noise = db[int(len(db) * 0.1)] if db else -60.0
        audio[part] = (s, noise)
        words[part] = load_words(f)
        if words[part] is None and asr:
            words[part] = transcribe(f, say)
    old = load(sf) if keep_overrides else None
    overrides = {int(b["beat"]): b["pick"] for b in (old or {}).get("beats") or [] if b.get("override")}
    beats_out = []
    for beat, ts in takes.items():
        script = script_words(scripts.get(beat, ""))
        expected = len(script) / WORDS_PER_SEC if script else None
        sharp: List[Optional[float]] = []
        for t in ts:
            s, noise = audio[t["part"]]
            a, b = int(t["start"] * SR), int((t["start"] + t["dur"]) * SR)
            m = audio_metrics(s[a:b], noise)
            if words[t["part"]] is not None:
                heard = [_norm_word(w["w"]) for w in words[t["part"]]
                         if t["start"] - 0.1 <= float(w["start"]) < t["start"] + t["dur"]]
                m["transcript"] = transcript_metrics(script, [w for w in heard if w])
            frames = grab_frames(sf.parent / t["part"], t["start"], t["dur"])
            if frames:
                m["sharpness"] = round(sum(sharpness(fr) for fr in frames) / len(frames), 2)
                m["face"] = face_metric([faces(fr) for fr in frames])
            sharp.append(m.get("sharpness"))
            m["flagged"] = t["flagged"]
            t["metrics"] = m
        best_sharp = max([x for x in sharp if x is not None] or [0.0])
        for t in ts:
            m = t["metrics"]
            if m.get("sharpness") is not None and best_sharp > 0:
                m["sharp_rel"] = round(m["sharpness"] / best_sharp, 3)
            t["score"], t["sub"], t["reasons"] = score_take(m, expected, bool(script))
        # best score; a tie goes to the later take (you re-recorded it for a reason)
        auto = max(ts, key=lambda t: (t["score"], t["seg"], t["start"]))["id"]
        pick = overrides.get(beat) if overrides.get(beat) in {t["id"] for t in ts} else auto
        beats_out.append({"beat": beat, "say": scripts.get(beat, "")[:160], "auto": auto, "pick": pick, "override": pick != auto,
                          "takes": ts})
        say(f"  beat {beat}: {len(ts)} take{'s' if len(ts) > 1 else ''} → {pick}"
            + (" (your pick)" if pick != auto else "") + f" · {max(t['score'] for t in ts):.0f}/100")
    picks = {"version": VERSION, "session": sf.name, "use": True if old is None else bool(old.get("use", True)),
             "created": time.strftime("%Y-%m-%dT%H:%M:%S"), "parts": parts_sig(sf, session), "weights": WEIGHTS,
             "transcript": any(w is not None for w in words.values()), "faces": getattr(faces, "fn", True) is not None,
             "beats": beats_out}
    save(sf, picks)
    multi = sum(1 for b in beats_out if len(b["takes"]) > 1)
    say(f"best takes: {len(beats_out)} beats, {multi} with more than one take → {picks_path(sf).name}")
    return picks


def _scripts(sf: Path, session: Dict[str, Any]) -> Dict[int, str]:
    """{beat: say} from the session's project (empty when it cannot be read)."""
    pdir = None
    try:
        if session.get("project"):
            pdir = Path(str(session["project"]))
        else:
            from . import provenance as prov
            pdir, _ = prov.recorded_project(sf)
    except Exception:  # noqa: BLE001
        pdir = None
    if not pdir or not (Path(pdir) / "video.yaml").is_file():
        return {}
    try:
        import yaml  # type: ignore
        y = yaml.safe_load((Path(pdir) / "video.yaml").read_text(encoding="utf-8")) or {}
        return {i: str((s or {}).get("say") or "") for i, s in enumerate(y.get("slides") or [], start=1) if isinstance(s, dict)}
    except Exception:  # noqa: BLE001
        return {}


# ------------------------------------------------------------------ overrides
def set_pick(session_file: str | Path, beat: int, take: Optional[str]) -> Dict[str, Any]:
    """Your pick for one beat (``take`` = a take id), or back to the automatic pick (``take`` None / "auto")."""
    picks = load(session_file)
    if not picks:
        raise ValueError("no best-take analysis for this session yet — run Best takes first")
    for b in picks["beats"]:
        if int(b["beat"]) == int(beat):
            if take in (None, "", "auto"):
                b["pick"], b["override"] = b["auto"], False
            else:
                if take not in {t["id"] for t in b["takes"]}:
                    raise ValueError(f"beat {beat} has no take {take!r}")
                b["pick"], b["override"] = take, take != b["auto"]
            save(session_file, picks)
            return picks
    raise ValueError(f"beat {beat} is not in the session")


def set_use(session_file: str | Path, use: bool) -> Dict[str, Any]:
    picks = load(session_file)
    if not picks:
        raise ValueError("no best-take analysis for this session yet — run Best takes first")
    picks["use"] = bool(use)
    save(session_file, picks)
    return picks


# ------------------------------------------------------------------ the stitch plan
def plan(session_file: str | Path, log: Optional[Callable[[str], None]] = None) -> Optional[List[Dict[str, Any]]]:
    """The picked takes in beat order, [{name, start, dur, beat}] — None when there are no picks, they are switched off
    or out of date (the session got new parts since): then the session is stitched at its flags as before."""
    picks = load(session_file)
    if not picks or not picks.get("use"):
        return None
    if is_stale(session_file, picks):
        if log:
            log("best takes: out of date (the session has new or changed parts) — stitched at the flags; run Best takes again")
        return None
    out = []
    for b in sorted(picks["beats"], key=lambda x: int(x["beat"])):
        t = next((t for t in b["takes"] if t["id"] == b["pick"]), None)
        if t:
            out.append({"name": t["part"], "start": float(t["start"]), "dur": float(t["dur"]), "beat": int(b["beat"])})
    return out or None


def summary(picks: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    if not picks:
        return {"beats": 0}
    bs = picks.get("beats") or []
    return {"beats": len(bs), "multi": sum(1 for b in bs if len(b.get("takes") or []) > 1),
            "overrides": sum(1 for b in bs if b.get("override")), "use": bool(picks.get("use"))}
