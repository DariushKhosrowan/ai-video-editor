"""External voice round-trip (e.g. Adobe Podcast Enhance): export a take's voice as WAV, bring the enhanced file back.

    python3 -m khordegir extract-voice recordings/take-….webm              # -> take-…-voice-for-enhance.wav (48 kHz, 24-bit)
    python3 -m khordegir extract-voice recordings/s1.session.json --bits 16 --mono
    python3 -m khordegir extract-voice recordings/take-….webm --format flac --mono  # -> …-voice-for-enhance.flac (lossless, small)
    python3 -m khordegir finish recordings/take-….webm --voice-file take-…-voice-enhanced.wav   # picture kept, voice swapped

* ``extract``: the take's (or a flagged session's stitched) audio as a 48 kHz PCM WAV, 24-bit (or 16-bit), as recorded
  or mono. Adobe Podcast Enhance takes WAV or MP3, about 1 hour / 1 GB per file on the free tier.
* ``prepare``: the returned file -> a WAV that lines up with the take: the lengths are compared (a difference over
  0.5 s is reported as a warning), the start offset is found by cross-correlating the loudness envelopes of the take
  and the file (10 ms steps, ±2 s, stdlib only) and corrected, the result is trimmed/padded to the take's length and
  — optionally — normalised to -16 LUFS (true peak -1 dBTP). Finish then uses it instead of the built-in AI clean-up;
  the logo and the music (ducked under this voice) are applied as usual, the picture is never re-encoded for it.
"""
from __future__ import annotations

import json
import math
import shutil
import subprocess
import tempfile
from array import array
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

AUDIO_EXTS = (".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".opus")
ENV_RATE = 8000
HOP = 80                      # 10 ms envelope steps at 8 kHz
MAX_LAG = 2.0                 # seconds searched either way
ALIGN_MIN = 0.02              # offsets smaller than this are left alone
LEN_WARN = 0.5                # seconds: a bigger length difference is reported
ADOBE_URL = "https://podcast.adobe.com/enhance"
ADOBE_HINT = "Adobe Podcast Enhance takes FLAC, WAV, MP3, M4A or AAC and returns the same format — free plan: up to 30 min and 500 MB per file, 1 hour a day"


def _ffmpeg() -> str:
    ff = shutil.which("ffmpeg")
    if not ff:
        raise RuntimeError("ffmpeg not found — install it (Windows: winget install Gyan.FFmpeg) and try again")
    return ff


def duration(path: str | Path) -> float:
    """Length of the first audio stream (falls back to the container)."""
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        raise RuntimeError("ffprobe not found (comes with ffmpeg)")
    for args in (["-select_streams", "a:0", "-show_entries", "stream=duration"], ["-show_entries", "format=duration"]):
        r = subprocess.run([ffprobe, "-v", "error", *args, "-of", "default=nw=1:nk=1", str(path)], capture_output=True, text=True)
        try:
            v = float(r.stdout.strip().splitlines()[0])
            if v > 0:
                return v
        except (ValueError, IndexError):
            continue
    # MediaRecorder WebM has no duration header: decode to count
    r = subprocess.run([_ffmpeg(), "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", "1000", "-f", "s16le", "pipe:1"], capture_output=True)
    if r.stdout:
        return len(r.stdout) / 2 / 1000
    raise ValueError(f"cannot read the length of {path}")


def stem_of(rec: Path) -> str:
    """``take-1.webm`` -> ``take-1``; ``s1.session.json`` -> ``s1``."""
    return rec.name[: -len(".session.json")] if rec.name.endswith(".session.json") else rec.stem


EXPORT_FORMATS = ("flac", "mp3", "wav")
FREE_MAX_SECONDS = 30 * 60
FREE_MAX_BYTES = 500 * 1000 * 1000


def _fmt(fmt: Any) -> str:
    f = str(fmt or "wav").lower().lstrip(".")
    return f if f in EXPORT_FORMATS else "wav"


def export_name(rec: Path, fmt: str = "wav") -> Path:
    ext = _fmt(fmt)
    return rec.with_name(stem_of(rec) + "-voice-for-enhance." + ext)


def find_export(rec: Path) -> Optional[Path]:
    """The newest voice-for-enhance file written for this take (MP3 or WAV)."""
    hits = [export_name(rec, f) for f in EXPORT_FORMATS]
    hits = [h for h in hits if h.is_file()]
    return max(hits, key=lambda h: h.stat().st_mtime) if hits else None


def enhanced_name(rec: Path, ext: str) -> Path:
    ext = ext.lower() if ext.lower() in AUDIO_EXTS else ".wav"
    return rec.with_name(stem_of(rec) + "-voice-enhanced" + ext)


def find_enhanced(rec: Path) -> Optional[Path]:
    """The enhanced voice file saved for this take (newest if there are several formats)."""
    hits = [rec.with_name(stem_of(rec) + "-voice-enhanced" + e) for e in AUDIO_EXTS]
    hits = [h for h in hits if h.is_file()]
    return max(hits, key=lambda h: h.stat().st_mtime) if hits else None


def _session_audio(session_file: Path, tmp: Path) -> Path:
    from .finish import stitch_session
    return Path(stitch_session(session_file, tmp / "session-audio.m4a", audio_only=True)["out"])


def source_audio(rec: Path, tmp: Path) -> Path:
    """The file whose audio is "the take's voice": the take itself, or a session's parts stitched at their flags."""
    return _session_audio(rec, tmp) if rec.name.endswith(".session.json") else rec


def extract(rec: str | Path, out: Optional[str | Path] = None, bits: int = 24, mono: bool = False,
            log: Optional[Callable[[str], None]] = None, fmt: Optional[str] = None, bitrate: int = 192) -> Dict[str, Any]:
    """The take's voice for an external enhancer, 48 kHz:
    * ``fmt="flac"`` — lossless and about half the size of WAV (bit-identical audio after decoding); with ``mono`` a
      quarter or less of a stereo WAV. Adobe returns FLAC too, and Finish reads it. The recommended choice.
    * ``fmt="wav"`` — PCM, 24- or 16-bit.
    * ``fmt="mp3"`` — smallest (``bitrate`` kbps CBR), lossy."""
    rec = Path(rec).resolve()
    if not rec.is_file():
        raise FileNotFoundError(rec)
    if fmt is None:
        fmt = Path(out).suffix if out and Path(out).suffix.lower() in (".mp3", ".flac") else "wav"
    fmt = _fmt(fmt)
    bitrate = max(64, min(320, int(bitrate or 192)))
    dst = Path(out) if out else export_name(rec, fmt)
    if fmt == "mp3":
        codec = ["libmp3lame", "-b:a", f"{bitrate}k"]
    elif fmt == "flac":
        codec = ["flac", "-compression_level", "8"] + (["-sample_fmt", "s16"] if int(bits) == 16 else
                                                       ["-sample_fmt", "s32", "-bits_per_raw_sample", "24"])
    else:
        codec = ["pcm_s16le" if int(bits) == 16 else "pcm_s24le"]
    with tempfile.TemporaryDirectory(prefix="kh-voice-") as td:
        src = source_audio(rec, Path(td))
        args = [_ffmpeg(), "-v", "error", "-y", "-i", str(src), "-vn", "-map", "0:a:0", "-ar", "48000", "-c:a", *codec]
        if mono:
            args += ["-ac", "1"]
        r = subprocess.run([*args, str(dst)], capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError("ffmpeg could not extract the voice:\n" + (r.stderr or "")[-1200:])
    d = duration(dst)
    size = dst.stat().st_size
    warn = ""
    if size > FREE_MAX_BYTES:
        warn = f"{size / 1e6:.0f} MB — over Adobe Podcast's free-plan 500 MB per file: tick mono, use FLAC 16-bit, or split it"
    elif d > FREE_MAX_SECONDS:
        warn = f"{d / 60:.0f} min — over Adobe Podcast's free-plan 30 min per file: split it (Premium takes 2 h)"
    q = f"MP3 {bitrate} kbps" if fmt == "mp3" else f"{bits}-bit {fmt.upper()}"
    if log:
        log(f"voice for enhance: {dst.name} · {d:.1f} s · {'mono' if mono else 'as recorded'} · {q} · {size / 1e6:.1f} MB")
        if warn:
            log("  ⚠ " + warn)
    return {"out": str(dst), "duration": round(d, 3), "bytes": size, "bits": int(bits), "mono": bool(mono), "format": fmt,
            "bitrate": bitrate if fmt == "mp3" else None, "warning": warn,
            "hint": ADOBE_HINT, "url": ADOBE_URL}


# ---------------------------------------------------------------- alignment
def envelope(path: str | Path, seconds: float = 60.0) -> List[float]:
    """RMS loudness every 10 ms over the first ``seconds`` of the audio (mono, 8 kHz)."""
    r = subprocess.run([_ffmpeg(), "-v", "error", "-i", str(path), "-vn", "-t", f"{seconds:.3f}", "-ac", "1", "-ar", str(ENV_RATE),
                        "-f", "s16le", "pipe:1"], capture_output=True)
    a = array("h")
    a.frombytes(r.stdout[: len(r.stdout) // 2 * 2])
    out = []
    for i in range(0, len(a) - HOP + 1, HOP):
        s = 0
        for v in a[i:i + HOP]:
            s += v * v
        out.append(math.sqrt(s / HOP))
    return out


def find_offset(ref: List[float], other: List[float], max_lag: float = MAX_LAG) -> Tuple[float, float]:
    """(lag seconds, score 0-1). lag > 0: ``other`` starts that much LATER than ``ref`` (it has extra lead-in);
    lag < 0: it starts earlier (its beginning is missing). Normalised cross-correlation of the envelopes."""
    n = min(len(ref), len(other))
    if n < 50:
        return 0.0, 0.0

    def norm(x: List[float]) -> List[float]:
        m = sum(x) / len(x)
        d = [v - m for v in x]
        sd = math.sqrt(sum(v * v for v in d) / len(d)) or 1.0
        return [v / sd for v in d]
    r, o = norm(ref[:n]), norm(other[: n + int(max_lag * 100)])
    best, best_lag = -2.0, 0
    steps = int(max_lag * 100)
    for lag in range(-steps, steps + 1):
        s, c = 0.0, 0
        if lag >= 0:
            m = min(n, len(o) - lag)
            for i in range(0, m):
                s += r[i] * o[i + lag]
            c = m
        else:
            m = min(n + lag, len(o))
            for i in range(0, m):
                s += r[i - lag] * o[i]
            c = m
        if c > 25:
            v = s / c
            if v > best:
                best, best_lag = v, lag
    return round(best_lag / 100.0, 3), round(max(0.0, best), 3)


def check(take_audio: str | Path, file: str | Path) -> Dict[str, Any]:
    """Lengths + start offset of a returned voice file against the take — shown in the Export page before exporting."""
    d_take, d_file = duration(take_audio), duration(file)
    lag, score = find_offset(envelope(take_audio), envelope(file))
    use = abs(lag) >= ALIGN_MIN and score >= 0.3
    diff = d_file - (lag if use else 0.0) - d_take
    warn = ""
    if abs(diff) > LEN_WARN:
        warn = (f"the enhanced file is {abs(diff):.1f} s {'longer' if diff > 0 else 'shorter'} than the take"
                + (" — it will be trimmed to the take" if diff > 0 else " — the end will be silent"))
    return {"take": round(d_take, 3), "file": round(d_file, 3), "diff": round(diff, 3), "offset": lag if use else 0.0,
            "score": score, "aligned": use, "warning": warn}


def prepare(take_audio: str | Path, file: str | Path, out: str | Path, lufs: Optional[float] = -16.0, true_peak: float = -1.0,
            log: Optional[Callable[[str], None]] = None) -> Dict[str, Any]:
    """The returned voice file as a 48 kHz WAV lined up with ``take_audio`` (offset corrected, trimmed / padded to the
    take's length) and, unless ``lufs`` is None, normalised to that loudness."""
    file, out = Path(file), Path(out)
    if not file.is_file():
        raise FileNotFoundError(f"enhanced voice file not found: {file}")
    rep = check(take_audio, file)
    chain = []
    if rep["offset"] > 0:
        chain.append(f"atrim=start={rep['offset']:.3f},asetpts=PTS-STARTPTS")
    elif rep["offset"] < 0:
        chain.append(f"adelay={int(round(-rep['offset'] * 1000))}:all=1")
    chain += ["aresample=48000", "apad"]
    r = subprocess.run([_ffmpeg(), "-v", "error", "-y", "-i", str(file), "-vn", "-map", "0:a:0", "-af", ",".join(chain),
                        "-t", f"{rep['take']:.3f}", "-c:a", "pcm_f32le", str(out)], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError("ffmpeg could not read the enhanced voice file:\n" + (r.stderr or "")[-1200:])
    if lufs is not None:
        from .voice_enhance import lock_loudness
        with tempfile.TemporaryDirectory(prefix="kh-vf-") as td:
            rep["loudness"] = lock_loudness(out, float(lufs), float(true_peak), Path(td))
    rep.update({"out": str(out), "source": str(file), "lufs": lufs})
    if log:
        log(f"voice file: {file.name} · {rep['file']:.1f} s for a {rep['take']:.1f} s take"
            + (f" · aligned by {rep['offset'] * 1000:+.0f} ms" if rep["aligned"] else "")
            + (f" · {lufs:g} LUFS" if lufs is not None else " · loudness as delivered"))
        if rep["warning"]:
            log("  ⚠ " + rep["warning"])
    return rep


def parse_lufs(v: Any) -> Optional[float]:
    """``--voice-file-lufs``: a number, or off/none → keep the file's loudness."""
    if v is None:
        return -16.0
    s = str(v).strip().lower()
    if s in ("off", "none", "keep", ""):
        return None
    f = float(s)
    if not -40 <= f <= -5:
        raise ValueError("loudness must be between -40 and -5 LUFS")
    return f


def main_extract(args: Any) -> int:
    res = extract(args.recording, args.out, bits=args.bits, mono=args.mono, log=lambda m: print(m, flush=True),
                  fmt=getattr(args, "format", None), bitrate=getattr(args, "bitrate", 192))
    print(f"✓ {res['out']}")
    print(f"  {ADOBE_HINT}: {ADOBE_URL}")
    print(json.dumps({k: res[k] for k in ("duration", "bytes")}))
    return 0
