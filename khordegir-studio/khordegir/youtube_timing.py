"""Chapters and captions timed to the FINAL video's narration (not to estimates written before the voice-over).

The script is video.yaml (``slides[].say``, chapters from ``chapter_title``). The time of every beat in the finished
MP4 comes from the best source available, in this order:

1. **ASR** — when ``faster-whisper`` is installed (optional; ``pip install faster-whisper``), the narration is
   transcribed with word timestamps and the script's words are matched to it (difflib); every beat starts at its first
   matched word. ``KHORDEGIR_ASR=off`` disables it.
2. **Beat sidecar** — the take the video was finished from has ``<take>.beats.json`` (written by the recorder when each
   beat came on screen); its beat times are exact on the take's clock, which is the final video's clock.
3. **Acoustic alignment** — speech / pause regions from the audio (ffmpeg ``silencedetect``): the script's words are
   spread over the *voiced* time in proportion to their length and every beat start snaps to the speech onset nearest to it.
4. **Beat durations** in video.yaml (``duration:``, the render plan), scaled to the video's length.

Word times inside a beat (for captions) are spread over that beat's voiced time the same way (or taken from ASR).

YouTube's chapter rules are enforced: the first chapter at 0:00, at least 3 chapters, each at least 10 s
(https://support.google.com/youtube/answer/9884579). Outputs (``out/youtube/``): ``chapters.json``, ``captions.srt``,
``captions.vtt``.
"""
from __future__ import annotations

import difflib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

MIN_CHAPTER = 10.0
CUE_CHARS = 42          # per line
CUE_MAX_S = 6.5
PAUSE_RX = re.compile(r"\[[^\]]*\]|\((?:pause|long pause|beat|breath|breathe|silence)[^)]*\)", re.I)


# ------------------------------------------------------------------ the script
def clean_say(s: Any) -> str:
    t = PAUSE_RX.sub(" ", str(s or ""))
    t = re.sub(r"[*_`#]", "", t)
    return re.sub(r"\s+", " ", t).strip()


def _norm(w: str) -> str:
    return re.sub(r"[^a-z0-9']", "", w.lower().replace("’", "'"))


def script_beats(folder: Path) -> Dict[str, Any]:
    """Beats with narration and the chapter each belongs to, plus chapter labels."""
    from .project import load_yaml
    y = Path(folder) / "video.yaml"
    doc = load_yaml(y.read_text(encoding="utf-8")) if y.is_file() else {}
    slides = doc.get("slides") or []
    yt = doc.get("youtube") if isinstance(doc.get("youtube"), dict) else {}
    chap_meta = {str(c.get("title") or "").strip(): c for c in (doc.get("chapters") or []) if isinstance(c, dict)}
    beats = []
    for i, s in enumerate(slides, 1):
        if not isinstance(s, dict):
            continue
        beats.append({"beat": i, "say": clean_say(s.get("say")), "chapter": str(s.get("chapter_title") or "").strip(),
                      "duration": float(s.get("duration") or 0) or None, "template": s.get("template", "")})
    # chapter groups in order
    groups: List[Dict[str, Any]] = []
    for b in beats:
        key = b["chapter"] or (groups[-1]["key"] if groups else "")
        b["chapter"] = key
        if not groups or groups[-1]["key"] != key:
            groups.append({"key": key, "first_beat": b["beat"]})
    # labels: the AI-written youtube.chapters names when the count matches, else chapters[].short, else a tidy title
    written = [re.sub(r"^\s*\d{1,2}:\d\d(?::\d\d)?\s*[-–—]?\s*", "", str(c)).strip() for c in (yt.get("chapters") or [])]
    for gi, g in enumerate(groups):
        if len(written) == len(groups) and written[gi]:
            g["label"] = written[gi]
        else:
            m = chap_meta.get(g["key"]) or {}
            lab = str(m.get("short") or g["key"] or ("Welcome" if gi == 0 else f"Part {gi + 1}"))
            lab = re.sub(r"^(PART\s+\d+\s*[·:.-]\s*)", "", lab, flags=re.I).strip()
            g["label"] = lab.title() if lab.isupper() else lab
    return {"beats": beats, "groups": groups, "title": doc.get("title", "")}


# ------------------------------------------------------------------ media helpers
def probe_duration(video: Path) -> Optional[float]:
    if not shutil.which("ffprobe"):
        return None
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(video)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return None


def voiced_regions(video: Path, noise_db: float = -35.0, min_silence: float = 0.35) -> List[Tuple[float, float]]:
    """Speech regions [(start, end)] from ffmpeg silencedetect; [] when there is no audio or no ffmpeg."""
    dur = probe_duration(video)
    if not dur or not shutil.which("ffmpeg"):
        return []
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-vn", "-af",
                        f"silencedetect=noise={noise_db}dB:d={min_silence}", "-f", "null", "-"], capture_output=True, text=True)
    if "Audio:" not in r.stderr:
        return []
    return regions_from_silencedetect(r.stderr, dur)


def regions_from_silencedetect(log: str, duration: float) -> List[Tuple[float, float]]:
    sil: List[Tuple[float, float]] = []
    start = None
    for line in log.splitlines():
        m = re.search(r"silence_start:\s*(-?[\d.]+)", line)
        if m:
            start = max(0.0, float(m.group(1)))
        m = re.search(r"silence_end:\s*([\d.]+)", line)
        if m and start is not None:
            sil.append((start, float(m.group(1))))
            start = None
    if start is not None:
        sil.append((start, duration))
    out, t = [], 0.0
    for a, b in sil:
        if a - t > 0.05:
            out.append((round(t, 3), round(a, 3)))
        t = max(t, b)
    if duration - t > 0.05:
        out.append((round(t, 3), round(duration, 3)))
    return out


def _weight(word: str) -> float:
    """Rough spoken length of a word (syllable-ish), so long words get more time."""
    w = _norm(word)
    syl = max(1, len(re.findall(r"[aeiouy]+", w)))
    return syl + 0.15 * len(w) + (0.6 if re.search(r"[.,;:!?—–-]$", word) else 0)


def _spread(weights: Sequence[float], regions: List[Tuple[float, float]], t0: float, t1: float) -> List[Tuple[float, float]]:
    """Place items with these weights one after another over the voiced time inside [t0, t1]."""
    reg = [(max(a, t0), min(b, t1)) for a, b in regions if b > t0 and a < t1]
    reg = [(a, b) for a, b in reg if b - a > 0.02] or [(t0, t1)]
    total_v = sum(b - a for a, b in reg)
    total_w = sum(weights) or 1.0

    def at(x: float) -> float:  # x = voiced seconds from the start → clock time
        for a, b in reg:
            if x <= b - a + 1e-9:
                return a + x
            x -= b - a
        return reg[-1][1]
    out, acc = [], 0.0
    for w in weights:
        s = at(acc / total_w * total_v)
        acc += w
        e = at(acc / total_w * total_v)
        out.append((round(s, 3), round(max(e, s + 0.05), 3)))
    return out


# ------------------------------------------------------------------ sources of beat times
def find_sidecar(video: Path) -> Optional[Path]:
    """The take's beat sidecar for a finished MP4 (take-final.mp4, take-crisp-final.mp4, take-final-music.mp4 …)."""
    stem = video.stem
    cands = [stem]
    s = stem
    for _ in range(4):
        s2 = re.sub(r"(-crisp)?-final(-\d+)?$|-music$|-voice$|-logo$", "", s)
        if s2 == s:
            break
        s = s2
        cands.append(s)
    for c in cands:
        for d in (video.parent, video.parent / "recordings", video.parent.parent / "recordings"):
            p = d / f"{c}.beats.json"
            if p.is_file():
                return p
    return None


def beats_from_sidecar(video: Path) -> Optional[Dict[int, float]]:
    side = find_sidecar(video)
    if not side:
        return None
    from .finish import beat_segments
    try:
        segs = beat_segments(json.loads(side.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return None
    out: Dict[int, float] = {}
    for b, start, _d in segs:
        out.setdefault(int(b), float(start))
    return out or None


def asr_words(video: Path) -> Optional[List[Dict[str, Any]]]:
    """[{w, start, end}] from faster-whisper when installed; None otherwise."""
    if os.environ.get("KHORDEGIR_ASR", "").lower() in ("off", "0", "no"):
        return None
    try:
        from faster_whisper import WhisperModel  # type: ignore
    except ImportError:
        return None
    try:
        model = WhisperModel(os.environ.get("KHORDEGIR_ASR_MODEL", "base.en"), device="auto", compute_type="int8")
        segs, _ = model.transcribe(str(video), word_timestamps=True, language="en", vad_filter=True)
        return [{"w": w.word.strip(), "start": float(w.start), "end": float(w.end)} for s in segs for w in (s.words or [])]
    except Exception:  # noqa: BLE001 — a broken model install falls back to the next source
        return None


def align_words(script_words: List[str], heard: List[Dict[str, Any]]) -> List[Optional[Tuple[float, float]]]:
    """Time for every script word from the ASR words (difflib match on normalised words); None where unmatched."""
    a = [_norm(w) for w in script_words]
    b = [_norm(h["w"]) for h in heard]
    out: List[Optional[Tuple[float, float]]] = [None] * len(a)
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            h = heard[blk.b + k]
            out[blk.a + k] = (h["start"], h["end"])
    return out


def _interpolate(starts: List[Optional[float]], dur: float) -> List[float]:
    known = [(i, s) for i, s in enumerate(starts) if s is not None]
    if not known:
        n = len(starts)
        return [dur * i / max(1, n) for i in range(n)]
    res: List[float] = []
    for i, s in enumerate(starts):
        if s is not None:
            res.append(s)
            continue
        prev = next(((j, v) for j, v in reversed(known) if j < i), (-1, 0.0))
        nxt = next(((j, v) for j, v in known if j > i), (len(starts), dur))
        res.append(prev[1] + (nxt[1] - prev[1]) * (i - prev[0]) / max(1, nxt[0] - prev[0]))
    for i in range(1, len(res)):  # monotonic
        res[i] = max(res[i], res[i - 1])
    return res


def time_beats(folder: Path, video: Path, regions: Optional[List[Tuple[float, float]]] = None,
               asr: Optional[List[Dict[str, Any]]] = None, use_asr: bool = True) -> Dict[str, Any]:
    """Start time of every beat in the final video + per-word times; ``method`` says which source was used."""
    sb = script_beats(folder)
    beats = sb["beats"]
    dur = probe_duration(video) or sum(b["duration"] or 0 for b in beats) or 0.0
    if regions is None:
        regions = voiced_regions(video) if video.is_file() else []
    words: List[Tuple[int, str]] = [(b["beat"], w) for b in beats for w in b["say"].split()]
    method = ""
    word_t: List[Optional[Tuple[float, float]]] = [None] * len(words)
    starts: List[Optional[float]] = [None] * len(beats)
    heard = asr if asr is not None else (asr_words(video) if use_asr and video.is_file() else None)
    if heard and words:
        word_t = align_words([w for _, w in words], heard)
        matched = sum(1 for x in word_t if x)
        if matched >= max(3, 0.4 * len(words)):
            method = f"asr ({matched}/{len(words)} words matched)"
            for bi, b in enumerate(beats):
                ts = [word_t[k][0] for k, (bb, _) in enumerate(words) if bb == b["beat"] and word_t[k]]
                starts[bi] = min(ts) if ts else None
        else:
            word_t = [None] * len(words)
    if not method:
        side = beats_from_sidecar(video) if video.is_file() else None
        if side and sum(1 for b in beats if b["beat"] in side) >= max(2, len(beats) // 2):
            method = "beat sidecar (recorded beat changes)"
            starts = [side.get(b["beat"]) for b in beats]
    if not method and regions and dur:
        method = "acoustic (speech/pause detection)"
        weights = [sum(_weight(w) for w in b["say"].split()) or 0.5 for b in beats]
        spans = _spread(weights, regions, 0.0, dur)
        onsets = [a for a, _ in regions]
        for bi, (s, _e) in enumerate(spans):
            near = min(onsets, key=lambda o: abs(o - s)) if onsets else s
            starts[bi] = near if abs(near - s) <= 2.0 else s
    if not method:
        method = "beat durations in video.yaml"
        plan = [b["duration"] or 4.0 for b in beats]
        tot = sum(plan) or 1.0
        k = (dur / tot) if dur else 1.0
        acc = 0.0
        for bi, d in enumerate(plan):
            starts[bi] = acc * k
            acc += d
        dur = dur or tot
    st = _interpolate(starts, dur)
    if st:
        st[0] = 0.0 if st[0] < 1.0 else st[0]
    # word times for words still untimed: spread over each beat's voiced time
    for bi, b in enumerate(beats):
        t0 = st[bi]
        t1 = st[bi + 1] if bi + 1 < len(beats) else dur
        idx = [k for k, (bb, _) in enumerate(words) if bb == b["beat"]]
        if idx and any(word_t[k] is None for k in idx):
            spans = _spread([_weight(words[k][1]) for k in idx], regions, t0, max(t1, t0 + 0.1))
            for k, sp in zip(idx, spans):
                if word_t[k] is None:
                    word_t[k] = sp
    return {"method": method, "duration": round(dur, 3), "beats": [dict(b, start=round(st[i], 3)) for i, b in enumerate(beats)],
            "words": [{"beat": bb, "w": w, "start": word_t[k][0], "end": word_t[k][1]} for k, (bb, w) in enumerate(words) if word_t[k]],
            "groups": sb["groups"]}


# ------------------------------------------------------------------ chapters
def fmt_ts(sec: float, hours: bool = False) -> str:
    s = int(max(0.0, sec))
    h, m, ss = s // 3600, (s % 3600) // 60, s % 60
    return f"{h}:{m:02d}:{ss:02d}" if hours or h else f"{m}:{ss:02d}"


def chapters_from_timing(t: Dict[str, Any]) -> Dict[str, Any]:
    """YouTube chapters from the beat times: first at 0:00, ≥10 s each (short ones merge into their neighbour), ≥3."""
    start_of = {b["beat"]: b["start"] for b in t["beats"]}
    ch = [{"label": g["label"], "start": float(start_of.get(g["first_beat"], 0.0))} for g in t["groups"]]
    notes: List[str] = []
    if not ch:
        return {"chapters": [], "lines": [], "ok": False, "notes": ["the script has no chapters (chapter_title on the beats)"]}
    ch[0]["start"] = 0.0
    dur = float(t["duration"] or 0)
    changed = True
    while changed and len(ch) > 1:
        changed = False
        for i, c in enumerate(ch):
            end = ch[i + 1]["start"] if i + 1 < len(ch) else dur
            if end - c["start"] < MIN_CHAPTER:
                if i == 0:
                    notes.append(f"“{ch[1]['label']}” merged into “{c['label']}” (under 10 s)")
                    del ch[1]
                else:
                    notes.append(f"“{c['label']}” merged into “{ch[i - 1]['label']}” (under 10 s)")
                    del ch[i]
                changed = True
                break
    hours = dur >= 3600
    lines = [f"{fmt_ts(c['start'], hours)} {c['label']}" for c in ch]
    ok = len(ch) >= 3
    if not ok:
        notes.append(f"only {len(ch)} chapter(s) of 10 s or more — YouTube shows chapters from 3")
    return {"chapters": ch, "lines": lines, "ok": ok, "notes": notes}


def check_chapter_lines(lines: Sequence[str], duration: Optional[float] = None) -> List[str]:
    """Problems with a chapter list as YouTube sees it (first 0:00, ≥3, ≥10 s apart, increasing)."""
    probs: List[str] = []
    ts = []
    for ln in lines:
        m = re.match(r"\s*(?:(\d+):)?(\d{1,2}):(\d\d)\b", str(ln))
        if m:
            ts.append(int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + int(m.group(3)))
    if not ts:
        return probs
    if ts[0] != 0:
        probs.append("the first chapter must be at 0:00")
    if duration and ts[-1] >= duration:
        probs.append(f"a chapter at {fmt_ts(ts[-1])} is after the end of the video ({fmt_ts(duration)}) — press Re-time chapters")
        return probs
    if len(ts) < 3:
        probs.append("YouTube needs at least 3 chapters")
    ends = ts[1:] + ([duration] if duration else [])
    for a, b in zip(ts, ends):
        if b is not None and b - a < MIN_CHAPTER:
            probs.append(f"a chapter at {fmt_ts(a)} is shorter than 10 s")
            break
    if any(b <= a for a, b in zip(ts, ts[1:])):
        probs.append("chapter times must increase")
    return probs


def replace_chapters_in_description(desc: str, lines: Sequence[str]) -> str:
    """Swap the description's chapter lines (a run of ``m:ss Title`` lines) for ``lines``; add a Chapters block if none."""
    rows = desc.splitlines()
    idx = [i for i, r in enumerate(rows) if re.match(r"^\s*(?:\d+:)?\d{1,2}:\d\d\s+\S", r)]
    if not idx:
        return desc.rstrip() + "\n\nChapters\n" + "\n".join(lines) + "\n"
    # the longest consecutive run (blank lines inside allowed)
    runs, cur = [], [idx[0]]
    for i in idx[1:]:
        if all(not rows[k].strip() for k in range(cur[-1] + 1, i)):
            cur.append(i)
        else:
            runs.append(cur)
            cur = [i]
    runs.append(cur)
    run = max(runs, key=len)
    a, b = run[0], run[-1]
    new = rows[:a] + list(lines) + rows[b + 1:]
    out = "\n".join(new)
    out = re.sub(r"\n?\(Chapter times are estimated[^)]*\)", "", out)
    return out.rstrip() + "\n"


# ------------------------------------------------------------------ captions
def _sec_srt(t: float) -> str:
    ms = int(round(max(0.0, t) * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def caption_cues(t: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Cues of ≤ 2 lines × 42 characters and ≤ 6.5 s, broken at sentence / clause ends, never across beats."""
    cues: List[Dict[str, Any]] = []
    by_beat: Dict[int, List[Dict[str, Any]]] = {}
    for w in t["words"]:
        by_beat.setdefault(w["beat"], []).append(w)
    for beat in sorted(by_beat):
        ws = by_beat[beat]
        cur: List[Dict[str, Any]] = []

        def flush() -> None:
            if cur:
                cues.append({"start": cur[0]["start"], "end": cur[-1]["end"], "text": " ".join(x["w"] for x in cur)})
                cur.clear()
        for w in ws:
            text = " ".join(x["w"] for x in cur + [w])
            if cur and (len(text) > 2 * CUE_CHARS or w["end"] - cur[0]["start"] > CUE_MAX_S):
                flush()
            cur.append(w)
            if re.search(r"[.!?…]$|[.!?…][\"”’]$", w["w"]) and len(" ".join(x["w"] for x in cur)) > 18:
                flush()
        flush()
    for i, c in enumerate(cues):  # no overlaps, a readable minimum
        nxt = cues[i + 1]["start"] if i + 1 < len(cues) else None
        c["end"] = max(c["end"], c["start"] + 0.8)
        if nxt is not None:
            c["end"] = min(c["end"], max(c["start"] + 0.3, nxt - 0.02))
        c["text"] = _wrap(c["text"])
    return cues


def _wrap(text: str) -> str:
    if len(text) <= CUE_CHARS:
        return text
    words = text.split()
    best, cut = None, 1
    for k in range(1, len(words)):
        a, b = " ".join(words[:k]), " ".join(words[k:])
        score = abs(len(a) - len(b)) + (0 if re.search(r"[,;:—–]$", words[k - 1]) else 6)
        if best is None or score < best:
            best, cut = score, k
    return " ".join(words[:cut]) + "\n" + " ".join(words[cut:])


def to_srt(cues: Sequence[Dict[str, Any]]) -> str:
    return "".join(f"{i}\n{_sec_srt(c['start'])} --> {_sec_srt(c['end'])}\n{c['text']}\n\n" for i, c in enumerate(cues, 1))


def to_vtt(cues: Sequence[Dict[str, Any]]) -> str:
    return "WEBVTT\n\n" + "".join(f"{_sec_srt(c['start']).replace(',', '.')} --> {_sec_srt(c['end']).replace(',', '.')}\n{c['text']}\n\n"
                                  for c in cues)


# ------------------------------------------------------------------ one call
def build(folder: str | Path, video: str | Path, out_dir: Optional[str | Path] = None, use_asr: bool = True,
          regions: Optional[List[Tuple[float, float]]] = None) -> Dict[str, Any]:
    """Time the script to ``video``; write chapters.json, captions.srt and captions.vtt; return them."""
    folder, video = Path(folder), Path(video)
    out = Path(out_dir) if out_dir else folder / "out" / "youtube"
    out.mkdir(parents=True, exist_ok=True)
    t = time_beats(folder, video, regions=regions, use_asr=use_asr)
    ch = chapters_from_timing(t)
    cues = caption_cues(t)
    from .steps import atomic_write_text, file_sig
    sig = file_sig(video) if video.is_file() else {}
    rec = {"video": str(video), "video_sig": sig, "method": t["method"], "duration": t["duration"],
           "chapters": ch["lines"], "chapters_ok": ch["ok"], "notes": ch["notes"], "cues": len(cues),
           "beats": [{"beat": b["beat"], "start": b["start"]} for b in t["beats"]]}
    atomic_write_text(out / "chapters.json", json.dumps(rec, ensure_ascii=False, indent=1))
    atomic_write_text(out / "captions.srt", to_srt(cues))
    atomic_write_text(out / "captions.vtt", to_vtt(cues))
    rec.update(srt=str(out / "captions.srt"), vtt=str(out / "captions.vtt"), json=str(out / "chapters.json"))
    return rec


def load_for(folder: Path, video: Optional[Path]) -> Optional[Dict[str, Any]]:
    """The saved timing for exactly this video file (same size + content hash), else None."""
    f = Path(folder) / "out" / "youtube" / "chapters.json"
    if not f.is_file() or not video or not Path(video).is_file():
        return None
    try:
        rec = json.loads(f.read_text(encoding="utf-8"))
    except ValueError:
        return None
    from .steps import file_sig
    sig = file_sig(Path(video))
    if (rec.get("video_sig") or {}).get("hash") != sig.get("hash") or (rec.get("video_sig") or {}).get("size") != sig.get("size"):
        return None
    rec["srt"] = str(f.with_name("captions.srt"))
    return rec
