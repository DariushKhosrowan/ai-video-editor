"""`khordegir finish <recording.webm>` — turn a studio recording (``khordegir live`` → /studio → Record) into an MP4.

    python3 -m khordegir finish videos/<name>/recordings/take-20261208-181500.webm
    python3 -m khordegir finish videos/<name>/recordings/take-20261208-181500.webm --rerender

Default: transcode the recording as it is (1920×1080, 30 fps CFR, H.264 CRF 18 + AAC 192k, faststart).
``--rerender``: re-render the slides crisp with the reel renderer, each beat exactly as long as it was on screen in
the take (read from the beat sidecar ``<take>.beats.json`` written next to the recording), then lay the recorded
audio (your voice) under it. That gives pixel-perfect 1920×1080 visuals whatever the capture resolution was, and it
is the way to finish a voice-only take (Record mode "voice + beat timings").
Narration text is never touched; the sidecar only stores beat numbers and times.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


def _ffmpeg() -> str:
    ff = shutil.which("ffmpeg")
    if not ff:
        raise RuntimeError("ffmpeg not found — install it (Windows: winget install Gyan.FFmpeg) and try again")
    return ff


def sidecar_path(rec: Path) -> Path:
    return rec.with_name(rec.stem + ".beats.json")


def load_sidecar(rec: Path) -> Dict[str, Any]:
    p = sidecar_path(rec)
    if not p.is_file():
        raise FileNotFoundError(f"beat sidecar not found: {p}")
    return json.loads(p.read_text(encoding="utf-8"))


def beat_segments(side: Dict[str, Any]) -> List[Tuple[int, float, float]]:
    """[(beat, start, duration)] on the recording clock (pauses already removed by the recorder)."""
    ev = [e for e in side.get("events") or [] if isinstance(e, dict) and e.get("beat")]
    ev.sort(key=lambda e: float(e.get("t") or 0))
    total = float(side.get("duration") or (ev[-1]["t"] + 3 if ev else 0))
    out: List[Tuple[int, float, float]] = []
    for i, e in enumerate(ev):
        t = max(0.0, float(e.get("t") or 0))
        end = float(ev[i + 1]["t"]) if i + 1 < len(ev) else total
        if end - t <= 0.02:
            continue
        if out and out[-1][0] == int(e["beat"]):
            b, s0, d = out[-1]; out[-1] = (b, s0, round(end - s0, 3)); continue
        out.append((int(e["beat"]), round(t, 3), round(end - t, 3)))
    return out


def has_video(rec: Path) -> bool:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return True
    r = subprocess.run([ffprobe, "-v", "error", "-select_streams", "v", "-show_entries", "stream=index", "-of", "csv=p=0", str(rec)],
                       capture_output=True, text=True)
    return bool(r.stdout.strip())


def transcode(rec: Path, out: Path, crf: int = 18) -> Path:
    vf = "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=30"
    subprocess.run([_ffmpeg(), "-y", "-i", str(rec), "-vf", vf, "-c:v", "libx264", "-preset", "medium", "-crf", str(crf),
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return out


def rerender(rec: Path, out: Path, project: Optional[str] = None, crf: int = 18) -> Dict[str, Any]:
    from .reel import render_reel
    side = load_sidecar(rec)
    pdir = Path(project or side.get("project") or rec.parent.parent)
    segs = beat_segments(side)
    if not segs:
        raise ValueError("the sidecar has no beat changes")
    beats = [b for b, _, _ in segs]
    contiguous = all(b2 == b1 + 1 for b1, b2 in zip(beats, beats[1:]))
    note = ""
    if not contiguous:
        note = ("take went back/jumped: each beat is rendered once for its total screen time, so the picture can drift "
                "from the voice around the jumps — re-record that stretch or use the plain transcode")
    durations: Dict[int, float] = {}
    for b, _, d in segs:
        durations[b] = durations.get(b, 0.0) + d
    lead = segs[0][1]  # time before the first beat change (usually 0)
    start, end = min(beats), max(beats)
    for b in range(start, end + 1):
        durations.setdefault(b, 0.04)  # skipped beats: one frame
    durations[start] += lead
    video = out.with_name(out.stem + ".visuals.mp4")
    render_reel(str(pdir), start=start, end=end, out=str(video), durations=durations, crf=crf)
    subprocess.run([_ffmpeg(), "-y", "-i", str(video), "-i", str(rec), "-map", "0:v:0", "-map", "1:a:0?", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return {"out": str(out), "visuals": str(video), "beats": f"{start}-{end}", "note": note}


def finish(recording: str, *, out: Optional[str] = None, rerender_slides: bool = False, project: Optional[str] = None,
           crf: int = 18) -> Dict[str, Any]:
    rec = Path(recording).resolve()
    if not rec.is_file():
        raise FileNotFoundError(rec)
    dst = Path(out) if out else (rec.with_name(rec.stem + "-final.mp4") if rec.suffix.lower() == ".mp4" else rec.with_suffix(".mp4"))
    if rerender_slides or not has_video(rec):
        return rerender(rec, dst, project, crf)
    transcode(rec, dst, crf)
    return {"out": str(dst)}
