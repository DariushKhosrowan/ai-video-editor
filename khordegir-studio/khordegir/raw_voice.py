"""Lossless raw voice beside a Studio take: ``<take>.voice.wav`` (24-bit PCM at the microphone's own rate, every
channel the mic delivers, untouched — no gain, no filter), written by the Studio page's AudioWorklet while the
MediaRecorder writes the take.

At Stop the server

1. finishes the WAV header (a crash leaves a valid file too: ``finalize`` is also run by take recovery);
2. decides which channel is the voice (``channel_choice``): the channel picked in Preferences, else **Auto** — a stereo
   input with the voice on one side only (a one-input audio interface) is read on that side (no -6 dB mono mix, no hiss
   from the empty input), identical channels count as one, a real stereo pair is mixed;
3. lines the WAV up with the take's own (lossy) audio by cross-correlation, segment by segment (a pause in the take
   starts a new segment), sample-accurate, and checks the end for drift (``align``);
4. replaces the take's audio with that voice as **lossless FLAC (24-bit, mono; only its constant DC offset taken off)** — the same format the desktop app's
   native recorder records — so every later step (Finish, sessions, best takes, Podcast voice, Normalize only, the
   Timeline) works on the untouched voice, not on an Opus / AAC copy (``merge``). The picture is copied, never
   re-encoded; the WAV stays next to the take as the untouched original.

When the alignment cannot be proven (numpy missing, a silent or garbled WAV, a webm take), the take is left exactly as
recorded and the sidecar says why (``raw_voice.merged`` false + ``reason``). Only the standard library, ffmpeg and
(for the alignment) numpy are used.
"""
from __future__ import annotations

import json
import os
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

HEADER = 44
BITS = 24
SUFFIX = ".voice.wav"
ARATE = 16000          # alignment analysis rate
WIN_S = 8.0            # seconds of each segment used to find it in the take
SEARCH_S = 1.5         # ± seconds searched around the expected position
MIN_CORR = 0.6         # normalised cross-correlation a match must reach (lossy copy of the same audio: ≥ 0.9)
SILENT_DB = -60.0      # a window quieter than this cannot be (and need not be) aligned: the expected position is used
ONE_SIDE_DB = 20.0     # a channel this much quieter than the other while speaking = an empty input
DUP_CORR = 0.98        # channels this alike are the same mono mic on both sides
MAX_SYNC_MERGE_BYTES = 400 * 1024 * 1024  # larger takes are merged in a background thread


def wav_path(take: Path) -> Path:
    return take.with_name(take.stem + SUFFIX)


def wav_header(rate: int, channels: int, data_bytes: int = 0, bits: int = BITS) -> bytes:
    """A canonical 44-byte PCM WAV header. ``data_bytes`` 0 while recording (``finalize`` writes the real sizes)."""
    rate, channels = int(rate), int(channels)
    block = channels * bits // 8
    return (b"RIFF" + struct.pack("<I", (36 + data_bytes) & 0xFFFFFFFF) + b"WAVE"
            + b"fmt " + struct.pack("<IHHIIHH", 16, 1, channels, rate, rate * block, block, bits)
            + b"data" + struct.pack("<I", data_bytes & 0xFFFFFFFF))


def read_header(path: Path) -> Dict[str, int]:
    with open(path, "rb") as f:
        h = f.read(HEADER)
    if len(h) < HEADER or h[:4] != b"RIFF" or h[8:12] != b"WAVE":
        raise ValueError(f"{Path(path).name} is not a WAV file")
    _, fmt, ch, rate, _, block, bits = struct.unpack("<IHHIIHH", h[16:36])
    return {"format": fmt, "channels": ch, "rate": rate, "block": block, "bits": bits, "data": struct.unpack("<I", h[40:44])[0]}


def finalize(path: Path) -> Dict[str, Any]:
    """Write the real RIFF / data sizes (from the file size; a half frame at the end is cut). Idempotent."""
    p = Path(path)
    info = read_header(p)
    size = p.stat().st_size
    data = max(0, size - HEADER)
    data -= data % max(1, info["block"])
    if HEADER + data != size:
        with open(p, "r+b") as f:
            f.truncate(HEADER + data)
    with open(p, "r+b") as f:
        f.seek(4); f.write(struct.pack("<I", (36 + data) & 0xFFFFFFFF))
        f.seek(40); f.write(struct.pack("<I", data & 0xFFFFFFFF))
    frames = data // max(1, info["block"])
    return {"rate": info["rate"], "channels": info["channels"], "bits": info["bits"], "frames": frames,
            "seconds": round(frames / max(1, info["rate"]), 3)}


# ------------------------------------------------------------------------------------------------ decoding helpers
def _ffmpeg() -> str:
    ff = shutil.which("ffmpeg")
    if not ff:
        raise RuntimeError("ffmpeg not found")
    return ff


def _decode(path: Path, start: float = 0.0, dur: Optional[float] = None, rate: int = ARATE, pan: str = "") -> "Any":
    """Mono float32 at ``rate`` (numpy array). ``pan``: an ffmpeg pan expression for c0 (default: mean of all channels)."""
    import numpy as np
    args = [_ffmpeg(), "-v", "error"]
    if start > 0:
        args += ["-ss", f"{start:.4f}"]
    if dur is not None:
        args += ["-t", f"{dur:.4f}"]
    args += ["-i", str(path), "-map", "0:a:0", "-vn"]
    af = [f"pan=mono|c0={pan}"] if pan else []
    af.append(f"aresample={rate}")
    args += ["-af", ",".join(af), "-ac", "1", "-f", "f32le", "-"]
    r = subprocess.run(args, capture_output=True)
    if r.returncode:
        raise RuntimeError(r.stderr.decode(errors="replace").strip().splitlines()[-1:] or "ffmpeg decode failed")
    return np.frombuffer(r.stdout, "<f4").astype(np.float64)


class Track:
    """A file's audio decoded ONCE, start to end, to mono float32 at ``ARATE`` (a memory-mapped temp file: an hour is
    230 MB on disk, nothing in RAM). Windows are sliced from it — never ``-ss`` seeks: seeking an Opus / AAC take lands
    on a codec frame (20 ms for Opus), which would misplace the voice by whole frames."""

    def __init__(self, path: Path, tmp: Path, pan: str = "") -> None:
        import numpy as np
        f = Path(tmp) / (Path(path).name + ".f32")
        af = ([f"pan=mono|c0={pan}"] if pan else []) + [f"aresample={ARATE}"]
        subprocess.run([_ffmpeg(), "-v", "error", "-y", "-i", str(path), "-map", "0:a:0", "-vn", "-af", ",".join(af), "-ac", "1",
                        "-f", "f32le", str(f)], check=True, capture_output=True)
        n = f.stat().st_size // 4
        self.x = np.memmap(f, dtype="<f4", mode="r", shape=(n,)) if n else np.zeros(0, dtype="<f4")
        self.seconds = n / ARATE

    def win(self, start: float, dur: float) -> "Any":
        import numpy as np
        a = max(0, int(round(start * ARATE)))
        return np.asarray(self.x[a: a + int(round(dur * ARATE))], dtype=np.float64)


def _channels(path: Path) -> int:
    ff = shutil.which("ffprobe")
    if not ff:
        return 1
    r = subprocess.run([ff, "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True)
    try:
        return int((r.stdout or "1").strip().splitlines()[0])
    except (ValueError, IndexError):
        return 1


def pan_for(channel: str, channels: int) -> str:
    """ffmpeg pan expression (for c0) that reads the voice from a WAV with ``channels`` channels."""
    if channels <= 1:
        return "c0"
    if channel == "left":
        return "c0"
    if channel == "right":
        return "c1"
    return "+".join(f"{1 / channels:.6f}*c{i}" for i in range(channels))


# ------------------------------------------------------------------------------------------------ channel choice
def choose_channel(side_db: Sequence[float], corr: float, requested: str = "auto") -> str:
    """Pure decision: ``side_db`` = speech level of each channel (dBFS), ``corr`` = correlation between the first two.
    Returns left | right | mix | mono."""
    if len(side_db) < 2:
        return "mono"
    if requested in ("left", "right"):
        return requested
    a, b = float(side_db[0]), float(side_db[1])
    if a - b >= ONE_SIDE_DB:
        return "left"
    if b - a >= ONE_SIDE_DB:
        return "right"
    if corr >= DUP_CORR:
        return "left"  # the same mono mic on both sides: one of them is the untouched signal (a mix would only average)
    return "mix"


def channel_choice(wav: Path, requested: str = "auto", seconds: float = 60.0) -> Dict[str, Any]:
    """Measure the channels of the raw WAV (up to ``seconds`` from the start) and pick the voice channel."""
    import numpy as np
    n = _channels(wav)
    if n < 2:
        return {"channel": "mono", "side_db": [], "corr": 1.0, "requested": requested}
    chans = [_decode(wav, 0, seconds, ARATE, f"c{i}") for i in range(min(n, 2))]
    m = min(len(c) for c in chans)
    chans = [c[:m] for c in chans]
    fr = 320  # 20 ms
    k = m // fr
    side = []
    for c in chans:
        if k == 0:
            side.append(-120.0); continue
        r = np.sqrt((c[: k * fr].reshape(k, fr) ** 2).mean(1))
        side.append(round(float(20 * np.log10(np.percentile(r, 95) + 1e-9)), 1))  # speech level: loud frames
    a, b = chans[0] - chans[0].mean(), chans[1] - chans[1].mean()
    den = float(np.sqrt((a * a).sum() * (b * b).sum()))
    corr = float((a * b).sum() / den) if den > 0 else 0.0
    ch = choose_channel(side, corr, requested)
    return {"channel": ch, "side_db": side, "corr": round(corr, 4), "requested": requested,
            "one_side": ch if ch in ("left", "right") and requested not in ("left", "right") and abs(side[0] - side[1]) >= ONE_SIDE_DB else ""}


# ------------------------------------------------------------------------------------------------ alignment
def _rms_db(x: "Any") -> float:
    import numpy as np
    return float(20 * np.log10(np.sqrt(np.mean(x * x)) + 1e-12)) if len(x) else -200.0


def xcorr_lag(ref: "Any", seg: "Any") -> Tuple[int, float]:
    """Where ``seg`` sits inside ``ref``: (lag in samples, normalised correlation of the match). The lag comes from a
    PHAT-weighted (whitened) cross-correlation over 250 Hz – 7 kHz — every frequency counts the same, so a pitched
    voice cannot make a neighbouring period look like the match, and mains hum (which repeats every 20 ms) is left out;
    the plain normalised correlation at that lag is the confidence. Both signals at ``ARATE``."""
    import numpy as np
    if len(ref) < len(seg) or not len(seg):
        return 0, 0.0
    n = len(ref) + len(seg)
    size = 1 << (n - 1).bit_length()
    R = np.fft.rfft(ref, size)
    S = np.fft.rfft(seg, size)
    X = R * np.conj(S)
    f = np.fft.rfftfreq(size, 1.0 / ARATE)
    band = (f >= 250) & (f <= 7000)  # no mains hum (a 50/60 Hz tone repeats every 20/16.7 ms) and no rumble
    W = np.where(band, X / (np.abs(X) + 1e-12), 0)
    c = np.fft.irfft(W, size)[: len(ref) - len(seg) + 1]
    i = int(np.argmax(c))
    w = ref[i:i + len(seg)]
    e = float(np.sqrt(np.sum(w ** 2) * np.sum(seg ** 2)))
    return i, (float(np.dot(w, seg)) / e if e > 0 else 0.0)


def _best_window(x: "Any", rate: int, win: float) -> float:
    """Start (s) of the loudest ``win``-second stretch of ``x`` (the voice is the easiest part to match)."""
    import numpy as np
    n = int(win * rate)
    if len(x) <= n:
        return 0.0
    hop = rate // 2
    e = [float(np.mean(x[i:i + n] ** 2)) for i in range(0, len(x) - n, hop)]
    return float(np.argmax(e) * hop / rate)


def align(take: "Track", wav: Path, pan: str, segments: Sequence[Tuple[float, float]], take_duration: float,
          expected0: float = 0.0, rate: int = 48000) -> Dict[str, Any]:
    """Find every WAV segment ``(start_s, length_s)`` in the take's audio. Returns {ok, positions: [take seconds of each
    segment start], corr: [...], drift_ms, reason}. ``expected0``: the page's estimate of where segment 0 starts."""
    pos: List[float] = []
    cors: List[float] = []
    expected = expected0
    for k, (s0, ln) in enumerate(segments):
        if k:
            expected = pos[-1] + (s0 - segments[k - 1][0])
        span = min(ln, take_duration - expected)  # the part of this segment the take can hold
        if span < 1.0:
            pos.append(expected); cors.append(1.0); continue
        seg_all = _decode(wav, s0, min(ln, 60.0), ARATE, pan)
        found, cor = None, 0.0
        for reach in (SEARCH_S, 6.0):  # the page's guess is usually within a few ms; a slow audio start can be seconds
            # a window that fits in the take for any true position within ± reach: not at the very start or end
            w = min(WIN_S, max(0.5, span - 2 * reach), max(0.5, span / 2))
            a0 = min(reach, max(0.0, (span - w) / 2))
            a1 = max(a0, min(len(seg_all) / ARATE, span) - w - min(reach, max(0.0, (span - w) / 2)))
            off = a0 + _best_window(seg_all[int(a0 * ARATE): int((a1 + w) * ARATE)], ARATE, w)
            seg = seg_all[int(off * ARATE): int((off + w) * ARATE)]
            if _rms_db(seg) < SILENT_DB:  # silence: nothing to match and nothing to hear — trust the expected position
                break
            lo = max(0.0, expected + off - reach)
            ref = take.win(lo, w + 2 * reach)
            if len(ref) < len(seg):
                continue
            lag, cor = xcorr_lag(ref, seg)
            if cor >= MIN_CORR:
                found = (lo, lag, cor, off)
                break
        if found is None and _rms_db(seg) < SILENT_DB:
            pos.append(expected); cors.append(1.0); continue
        if found is None:
            return {"ok": False, "reason": f"segment {k + 1}: no match in the take (correlation {cor:.2f})", "positions": pos, "corr": cors}
        lo, lag, cor, off = found
        coarse = lo + lag / ARATE - off
        pos.append(round(coarse, 7)); cors.append(round(cor, 4))  # 1/16000 s grid: within ±1.5 samples at 48 kHz (±31 µs)
    # drift check: the last 8 s of the last segment must sit where the alignment says
    drift_ms = 0.0
    if segments and take_duration > 20:
        s0, ln = segments[-1]
        ln = min(ln, take_duration - pos[-1] - 0.3)  # the raw voice may run on past the take's last sample
        if ln > 20:
            w = min(WIN_S, ln / 4)
            tail_start = s0 + ln - w - 1.0
            seg = _decode(wav, tail_start, w, ARATE, pan)
            if _rms_db(seg) >= SILENT_DB:
                exp = pos[-1] + (tail_start - s0)
                lo = max(0.0, exp - 0.25)
                ref = take.win(lo, w + 0.5)
                if len(ref) >= len(seg):
                    lag, cor = xcorr_lag(ref, seg)
                    if cor >= MIN_CORR:
                        drift_ms = round((lo + lag / ARATE - exp) * 1000, 2)
    return {"ok": True, "positions": pos, "corr": cors, "drift_ms": drift_ms, "reason": ""}


def segments_of(frames: int, rate: int, pauses: Sequence[Any]) -> List[Tuple[float, float]]:
    """WAV segments (start_s, length_s) from the pause marks (frame index in the WAV where the take resumed)."""
    cuts = sorted({int(p) for p in pauses if isinstance(p, (int, float)) and 0 < int(p) < frames})
    edges = [0] + cuts + [frames]
    return [(a / rate, (b - a) / rate) for a, b in zip(edges, edges[1:]) if b > a]


# ------------------------------------------------------------------------------------------------ merge
def concat_graph(segments: Sequence[Tuple[float, float]], positions: Sequence[float], rate: int, total_s: float, pan: str,
                 dc: float = 0.0) -> str:
    """The ffmpeg filter graph that lays the WAV segments at their take positions (silence in the gaps, an overlap cut
    from the end of the earlier segment) and ends at the take's audio length. Input 0 = the WAV. Output [v]."""
    parts: List[str] = []
    labels: List[str] = []
    cur = 0  # output samples so far
    total = int(round(total_s * rate))
    n = len(segments)
    # the mic's DC offset taken off (one constant — every other sample value untouched): it would eat headroom and
    # click at every cut between parts; Opus / AAC remove it too. The WAV beside the take stays untouched, DC and all.
    head = f"[0:a]pan=mono|c0={pan}" + (f",dcshift=shift={-dc:.7f}" if abs(dc) >= 1e-4 else "")
    src = head + f",asplit={n}" + "".join(f"[s{i}]" for i in range(n)) if n > 1 else head + "[s0]"
    parts.append(src)
    for i, ((s0, ln), p) in enumerate(zip(segments, positions)):
        a = int(round(s0 * rate)); b = a + int(round(ln * rate))
        start = int(round(p * rate))
        if start > cur:  # gap before the segment: silence
            gl = start - cur
            parts.append(f"anullsrc=r={rate}:cl=mono,atrim=end_sample={gl}[g{i}]"); labels.append(f"[g{i}]"); cur = start
        elif start < cur:  # the segment starts before the output has got there: drop its head
            a += cur - start
        nxt = int(round(positions[i + 1] * rate)) if i + 1 < n else total
        end = min(b, a + max(0, min(nxt, total) - cur))
        if end <= a:
            parts.append(f"[s{i}]anullsink"); continue
        parts.append(f"[s{i}]atrim=start_sample={a}:end_sample={end},asetpts=N/SR/TB[t{i}]"); labels.append(f"[t{i}]"); cur += end - a
    if cur < total:
        parts.append(f"anullsrc=r={rate}:cl=mono,atrim=end_sample={total - cur}[gend]"); labels.append("[gend]")
    parts.append("".join(labels) + f"concat=n={len(labels)}:v=0:a=1[v]")
    return ";".join(parts)


def dc_offset(wav: Path, pan: str) -> float:
    """Mean sample value of the voice channel over the whole WAV (its DC offset)."""
    import re
    r = subprocess.run([_ffmpeg(), "-hide_banner", "-nostats", "-i", str(wav), "-af", f"pan=mono|c0={pan},astats=measure_perchannel=DC_offset:measure_overall=none",
                        "-f", "null", "-"], capture_output=True, text=True)
    m = re.findall(r"DC offset:\s*(-?[\d.]+(?:e-?\d+)?)", r.stderr)
    try:
        return float(m[-1]) if m else 0.0
    except ValueError:
        return 0.0


def _take_audio_info(take: Path) -> Dict[str, Any]:
    ff = shutil.which("ffprobe")
    r = subprocess.run([ff or "ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,start_time,duration,sample_rate",
                        "-show_entries", "format=duration", "-of", "json", str(take)], capture_output=True, text=True)
    j = json.loads(r.stdout or "{}")
    a = next((s for s in j.get("streams", []) if s.get("codec_type") == "audio"), None)
    v = next((s for s in j.get("streams", []) if s.get("codec_type") == "video"), None)
    if not a:
        return {}
    dur = a.get("duration") or j.get("format", {}).get("duration") or 0
    return {"codec": a.get("codec_name"), "start": float(a.get("start_time") or 0), "duration": float(dur or 0),
            "rate": int(a.get("sample_rate") or 0), "video": bool(v)}


def _audio_seconds(take: Path) -> float:
    """Exact decoded length of the take's audio (container durations round)."""
    r = subprocess.run([_ffmpeg(), "-v", "error", "-i", str(take), "-map", "0:a:0", "-vn", "-f", "null", "-", "-progress", "pipe:1"],
                       capture_output=True, text=True)
    t = 0.0
    for line in (r.stdout or "").splitlines():
        if line.startswith("out_time_us="):
            try:
                t = max(t, int(line.split("=", 1)[1]) / 1e6)
            except ValueError:
                pass
    return t


def process(take: Path, raw: Dict[str, Any], merge_audio: bool = True) -> Dict[str, Any]:
    """Stop-time work on a take with a raw voice WAV: finalize, choose the channel, align, merge. Returns the
    ``raw_voice`` sidecar entry. Never raises: a failure leaves the take untouched and says why."""
    take = Path(take)
    wav = wav_path(take)
    out: Dict[str, Any] = {"file": wav.name, "merged": False}
    try:
        if not wav.is_file():
            return dict(out, reason="no raw voice file")
        info = finalize(wav)
        out.update(rate=info["rate"], channels=info["channels"], bits=info["bits"], seconds=info["seconds"])
        if info["frames"] < info["rate"] * 0.5:
            return dict(out, reason="the raw voice is shorter than half a second")
        requested = str(raw.get("channel") or "auto")
        try:
            ch = channel_choice(wav, requested)
        except ImportError:
            ch = {"channel": requested if requested in ("left", "right") else ("mono" if info["channels"] < 2 else "mix"), "side_db": [], "corr": None}
        out.update(channel=ch["channel"], side_db=ch.get("side_db"), one_side=ch.get("one_side", ""))
        if not merge_audio:
            return dict(out, reason="not merged (compressed take kept as recorded)")
        if take.suffix.lower() != ".mp4":
            return dict(out, reason="webm take: kept as recorded (the lossless voice is beside it)")
        try:
            import numpy  # noqa: F401
        except ImportError:
            return dict(out, reason="numpy not installed: the lossless voice is beside the take, not merged into it")
        ta = _take_audio_info(take)
        if not ta:
            return dict(out, reason="the take has no audio stream")
        pan = pan_for(ch["channel"], info["channels"])
        segs = segments_of(info["frames"], info["rate"], raw.get("pauses") or [])
        total = _audio_seconds(take) or ta["duration"]
        with tempfile.TemporaryDirectory(prefix="kh-rawvoice-a-") as td:
            tt = Track(take, Path(td))
            al = align(tt, wav, pan, segs, total, -float(raw.get("lead") or 0.0), info["rate"])  # lead: s the WAV began before the take
            if al["ok"] and abs(al.get("drift_ms") or 0) <= 5:
                merge(take, wav, segs, al["positions"], info["rate"], total, pan, ta, tt)
        out.update(offset_ms=round(al["positions"][0] * 1000, 2) if al.get("positions") else None, corr=al.get("corr"),
                   drift_ms=al.get("drift_ms"), segments=len(segs))
        if not al["ok"]:
            return dict(out, reason=al["reason"])
        if abs(al.get("drift_ms") or 0) > 5:
            return dict(out, reason=f"the raw voice drifts {al['drift_ms']} ms against the take: kept as recorded")
        out.update(merged=True, reason="", codec="flac")
        return out
    except Exception as e:  # never lose a take over the extra
        return dict(out, merged=False, reason=f"{type(e).__name__}: {e}")


def merge(take: Path, wav: Path, segments: Sequence[Tuple[float, float]], positions: Sequence[float], rate: int,
          total_s: float, pan: str, ta: Dict[str, Any], tt: Optional["Track"] = None) -> None:
    """Replace the take's audio with the aligned lossless voice (FLAC 24-bit mono), picture copied, atomically."""
    graph = concat_graph(segments, positions, rate, total_s, pan, dc_offset(wav, pan))
    tmp = take.with_name(take.stem + ".merging" + take.suffix)
    off = float(ta.get("start") or 0.0)
    itso = ["-itsoffset", f"{off:.6f}"] if abs(off) > 0.0005 else []
    with tempfile.TemporaryDirectory(prefix="kh-rawvoice-") as d:
        voice = Path(d) / "voice.wav"
        subprocess.run([_ffmpeg(), "-v", "error", "-y", "-i", str(wav), "-filter_complex", graph, "-map", "[v]",
                        "-c:a", "pcm_s24le", str(voice)], check=True, capture_output=True)
        args = [_ffmpeg(), "-v", "error", "-y", "-i", str(take), *itso, "-i", str(voice)]
        args += (["-map", "0:v:0", "-c:v", "copy"] if ta.get("video") else []) + ["-map", "1:a:0", "-c:a", "flac",
                 "-compression_level", "5", "-sample_fmt", "s32", "-bits_per_raw_sample", "24", "-strict", "experimental",
                 "-map_metadata", "0", "-movflags", "+faststart", "-f", "mp4", str(tmp)]
        subprocess.run(args, check=True, capture_output=True)
    try:
        with tempfile.TemporaryDirectory(prefix="kh-rawvoice-v-") as td:
            verify(tt or Track(take, Path(td)), Track(tmp, Path(td)), total_s)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise
    os.replace(tmp, take)


def verify(take: "Track", merged: "Track", total_s: float) -> None:
    """The merged take's voice must sit exactly where the recorded one was (checked on two loud windows)."""
    t = take.win(0, min(total_s, 600.0))
    w = min(WIN_S, max(1.0, total_s / 3))
    checks = [_best_window(t, ARATE, w)]
    if total_s > 3 * w:
        checks.append(_best_window(take.win(total_s / 2, total_s / 2), ARATE, w) + total_s / 2)
    for st in checks:
        seg = merged.win(st, w)
        if _rms_db(seg) < SILENT_DB:
            continue
        lo = max(0.0, st - 0.2)
        lag, cor = xcorr_lag(take.win(lo, w + 0.4), seg)
        shift_ms = (lo + lag / ARATE - st) * 1000
        if cor < MIN_CORR or abs(shift_ms) > 0.2:
            raise RuntimeError(f"merge check failed at {st:.1f} s (shift {shift_ms:.2f} ms, correlation {cor:.2f})")
