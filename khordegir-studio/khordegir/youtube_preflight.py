"""Pre-flight checks on the ACTUAL file about to be uploaded, as a clear pass / warn / fail list.

Measured on the MP4 (ffprobe + ffmpeg loudnorm analysis): duration (shown only, never limited: verified channel), resolution / codecs /
frame rate, audio present, integrated loudness and true peak. Checked on the metadata: the channel title pattern,
description ≤ 5,000 bytes, tags ≤ 500 characters, a thumbnail under 2 MB, chapters by YouTube's rules, and the channel
red line that narration never mentions sleep (the narration captions / script are scanned).

Measurements are cached per file content in ~/.khordegir/preflight-cache.json (a 15-minute loudness scan takes a few
seconds; re-opening the dialog is instant).
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import channel as chn

SLEEP_RX = re.compile(r"\b(sleep\w*|asleep|fall(?:ing)? asleep|drowsy|doze|dozing|insomnia|bedtime stor(?:y|ies) to sleep)\b", re.I)
GOOD_VCODECS = {"h264", "hevc", "vp9", "av1", "prores", "mpeg4"}
GOOD_ACODECS = {"aac", "opus", "mp3", "ac3", "eac3", "flac", "pcm_s16le", "vorbis"}
LUFS_RANGE = (-20.0, -12.0)   # YouTube normalises playback to about -14 LUFS; calm narration masters around -16
TP_MAX = -1.0


def _cache_file() -> Path:
    from .prefs_store import config_dir
    return config_dir() / "preflight-cache.json"


def probe(video: Path) -> Dict[str, Any]:
    """Duration, video + audio stream facts. {} when ffprobe is missing or the file is not media."""
    if not shutil.which("ffprobe"):
        return {}
    r = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(video)],
                       capture_output=True, text=True)
    try:
        j = json.loads(r.stdout or "{}")
    except ValueError:
        return {}
    fmt = j.get("format") or {}
    v = next((s for s in j.get("streams") or [] if s.get("codec_type") == "video" and not (s.get("disposition") or {}).get("attached_pic")), None)
    a = next((s for s in j.get("streams") or [] if s.get("codec_type") == "audio"), None)
    if not fmt:
        return {}
    out: Dict[str, Any] = {"duration": float(fmt.get("duration") or 0), "size": int(fmt.get("size") or video.stat().st_size),
                           "container": fmt.get("format_name", "")}
    if v:
        fr = str(v.get("avg_frame_rate") or v.get("r_frame_rate") or "0/1")
        try:
            n, d = fr.split("/")
            fps = float(n) / float(d) if float(d) else 0.0
        except ValueError:
            fps = 0.0
        out.update(width=int(v.get("width") or 0), height=int(v.get("height") or 0), vcodec=v.get("codec_name", ""),
                   fps=round(fps, 3), pix_fmt=v.get("pix_fmt", ""))
    if a:
        out.update(acodec=a.get("codec_name", ""), sample_rate=int(a.get("sample_rate") or 0), channels=int(a.get("channels") or 0))
    return out


def loudness(video: Path) -> Dict[str, Any]:
    """Integrated loudness (LUFS), true peak (dBTP) and loudness range from ffmpeg's loudnorm analysis."""
    if not shutil.which("ffmpeg"):
        return {}
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-vn", "-af",
                        "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"\{\s*\"input_i\"[^}]*\}", r.stderr, re.S)
    if not m:
        return {}
    try:
        j = json.loads(m.group(0))
        return {"lufs": float(j["input_i"]), "true_peak": float(j["input_tp"]), "lra": float(j["input_lra"])}
    except (ValueError, KeyError):
        return {}


def measure(video: Path, use_cache: bool = True) -> Dict[str, Any]:
    from .steps import file_sig
    video = Path(video)
    sig = file_sig(video)
    key = f"{sig['size']}-{sig['hash']}"
    cf = _cache_file()
    cache: Dict[str, Any] = {}
    if use_cache and cf.is_file():
        try:
            cache = json.loads(cf.read_text(encoding="utf-8"))
        except ValueError:
            cache = {}
        if key in cache:
            return cache[key]
    m = probe(video)
    if m and m.get("acodec"):
        m.update(loudness(video))
    if m:
        cache[key] = m
        cache = dict(list(cache.items())[-200:])
        from .steps import atomic_write_json
        try:
            atomic_write_json(cf, cache)
        except OSError:
            pass
    return m


def _mmss(s: float) -> str:
    s = int(round(s))
    return f"{s // 60}:{s % 60:02d}"


def narration_text(folder: Path, captions: Optional[Path] = None) -> str:
    parts: List[str] = []
    if captions and Path(captions).is_file():
        parts.append(Path(captions).read_text(encoding="utf-8"))
    y = Path(folder) / "video.yaml"
    if y.is_file():
        from .project import load_yaml
        try:
            doc = load_yaml(y.read_text(encoding="utf-8"))
            parts += [str(s.get("say") or "") for s in doc.get("slides") or [] if isinstance(s, dict)]
        except Exception:  # noqa: BLE001
            pass
    return "\n".join(parts)


def sleep_words_allowed(folder: Path) -> bool:
    """A per-video opt-out of the no-sleep red line, for stories whose subject IS staying awake (e.g. Yalda night):
    `allow_sleep_words: true` at the top of video.yaml or inside its `youtube:` block. The check then warns, not fails."""
    y = Path(folder) / "video.yaml"
    if not y.is_file():
        return False
    from .project import load_yaml
    try:
        doc = load_yaml(y.read_text(encoding="utf-8")) or {}
    except Exception:  # noqa: BLE001
        return False
    yt = doc.get("youtube") if isinstance(doc.get("youtube"), dict) else {}
    return bool(doc.get("allow_sleep_words") or yt.get("allow_sleep_words"))


def run(meta: Dict[str, Any], ch: Optional[Dict[str, Any]] = None, captions: Optional[Path] = None,
        measured: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Every check on the file + metadata. Returns {ok, checks:[{id,label,status,detail}], probe, counts}."""
    from . import youtube as yt
    from . import youtube_timing as tim
    ch = ch or chn.DEFAULTS
    if meta.get("folder"):
        ch = chn.for_episode(ch, meta["folder"])   # a series type (channel.yaml series_types) replaces the calm defaults
    checks: List[Dict[str, str]] = []

    def add(cid: str, label: str, status: str, detail: str = "") -> None:
        checks.append({"id": cid, "label": label, "status": status, "detail": detail})
    v = Path(meta.get("video") or "")
    m: Dict[str, Any] = {}
    if not meta.get("video"):
        add("file", "Video file", "fail", "no rendered video found — finish / export the episode first")
    elif not v.is_file():
        add("file", "Video file", "fail", f"not found: {v}")
    else:
        m = measured if measured is not None else measure(v)
        if not m:
            add("file", "Video file", "fail", f"{v.name} could not be read as a video (is it finished? ffprobe installed?)")
    if m:
        add("file", "Video file", "pass", f"{v.name} · {m['size'] / 1048576:.0f} MB")
        d = m.get("duration", 0.0)
        # No length limit: the channel is verified, so pre-flight never fails or warns on a long video.
        add("duration", "Length", "warn" if d < 60 else "pass",
            _mmss(d) + (" — very short for a calm episode" if d < 60 else ""))
        w, h = m.get("width", 0), m.get("height", 0)
        if not w:
            add("video", "Picture", "fail", "no video stream")
        else:
            st = "pass" if h >= 720 and abs(w / h - 16 / 9) < 0.02 else "warn"
            add("resolution", "Resolution", st, f"{w}×{h}" + ("" if h >= 720 else " — below 720p, YouTube will look soft")
                + ("" if abs(w / h - 16 / 9) < 0.02 else " — not 16:9 (black bars on YouTube)"))
            vc = m.get("vcodec", "")
            fps = m.get("fps", 0)
            add("codec", "Video codec / frame rate", "pass" if vc in GOOD_VCODECS and 23 <= fps <= 61 else "warn",
                f"{vc or '?'} · {fps:g} fps · {m.get('pix_fmt', '')}")
        if not m.get("acodec"):
            add("audio", "Audio", "fail", "the file has no sound")
        else:
            add("audio", "Audio", "pass" if m["acodec"] in GOOD_ACODECS else "warn",
                f"{m['acodec']} · {m.get('sample_rate', 0) // 1000} kHz · {m.get('channels', 0)} ch")
            if "lufs" in m:
                lo, hi = LUFS_RANGE
                i, tp = m["lufs"], m["true_peak"]
                st = "pass" if lo <= i <= hi and tp <= TP_MAX else "warn"
                det = f"{i:.1f} LUFS integrated · true peak {tp:.1f} dBTP"
                if i < lo:
                    det += " — quiet: viewers will turn it up (aim -16 LUFS; Export → Podcast voice normalises it)"
                elif i > hi:
                    det += " — loud for a calm episode (YouTube turns it down; aim -16 LUFS)"
                if tp > TP_MAX:
                    det += " — peaks may clip after YouTube's encode (keep ≤ -1 dBTP)"
                add("loudness", "Loudness", st, det)
            else:
                add("loudness", "Loudness", "warn", "could not be measured")
    # narration red line
    folder = Path(meta.get("folder") or ".")
    text = narration_text(folder, captions)
    hits = sorted({x.group(0).lower() for x in SLEEP_RX.finditer(text)})
    allowed = sleep_words_allowed(folder)
    if ch.get("_series_type") and not (ch.get("checks") or {}).get("no_sleep_words", False):
        # the bedtime red line belongs to the calm format; a series type (e.g. documentary) opts out of it
        add("no_sleep", "Narration never mentions sleep", "pass",
            f"not a bedtime episode (series type: {ch['_series_type']})" + (f" — found: {', '.join(hits)}" if hits else ""))
    elif hits and allowed:
        add("no_sleep", "Narration never mentions sleep", "warn",
            "found: " + ", ".join(hits) + " — allowed for this video (allow_sleep_words: true in video.yaml)")
    else:
        add("no_sleep", "Narration never mentions sleep", "fail" if hits else "pass",
            ("found: " + ", ".join(hits) + " — reword those lines, or set allow_sleep_words: true in video.yaml when sleep is"
             " the story's subject (channel rule)") if hits else "checked the script and captions")
    # metadata
    t = meta.get("title") or ""
    suf = str(ch.get("title_suffix") or "").strip()
    st = "fail" if not t.strip() or len(t) > yt.TITLE_MAX or re.search(r"[<>]", t) else ("warn" if suf and not t.rstrip().endswith(suf) else "pass")
    add("title", "Title format", st, f"{len(t)}/{yt.TITLE_MAX} chars" + (f" — should end “{suf}”" if suf and not t.rstrip().endswith(suf) else ""))
    nb = len((meta.get("description") or "").encode("utf-8"))
    add("description", "Description ≤ 5,000", "fail" if nb > yt.DESC_MAX or re.search(r"[<>]", meta.get("description") or "") else "pass",
        f"{nb}/{yt.DESC_MAX} bytes")
    tl = yt.tags_length(meta.get("tags") or [])
    add("tags", "Tags ≤ 500 characters", "fail" if tl > yt.TAGS_MAX else ("warn" if not meta.get("tags") else "pass"), f"{tl}/{yt.TAGS_MAX}")
    th = Path(meta.get("thumbnail") or "")
    if not meta.get("thumbnail"):
        add("thumbnail", "Thumbnail < 2 MB", "warn", "no thumbnail — YouTube will pick a frame")
    elif not th.is_file():
        add("thumbnail", "Thumbnail < 2 MB", "fail", f"not found: {th}")
    else:
        sz = th.stat().st_size
        add("thumbnail", "Thumbnail < 2 MB", "pass" if sz < yt.THUMB_MAX else "warn",
            f"{th.name} · {sz / 1048576:.2f} MB" + ("" if sz < yt.THUMB_MAX else " — will be recompressed to 1280×720 under 2 MB"))
    lines = meta.get("chapters") or []
    probs = tim.check_chapter_lines(lines, m.get("duration") if m else None)
    add("chapters", "Chapters (0:00 first, ≥3, ≥10 s)", "warn" if probs or not lines else "pass",
        ("; ".join(probs) if probs else f"{len(lines)} chapters" + (f" · timed by {meta.get('chapters_method')}" if meta.get("chapters_method") else ""))
        if lines else "no chapters in the description")
    counts = {k: sum(1 for c in checks if c["status"] == k) for k in ("pass", "warn", "fail")}
    return {"ok": counts["fail"] == 0, "checks": checks, "probe": m, "counts": counts}


def format_text(res: Dict[str, Any]) -> str:
    icon = {"pass": "✓", "warn": "⚠", "fail": "✗"}
    L = [f"Pre-flight: {res['counts']['pass']} pass · {res['counts']['warn']} warn · {res['counts']['fail']} fail"]
    for c in res["checks"]:
        L.append(f"  {icon[c['status']]} {c['label']}: {c['detail']}")
    return "\n".join(L)
