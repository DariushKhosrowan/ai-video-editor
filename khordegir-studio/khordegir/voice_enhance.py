"""Podcast voice: smart voice enhancement for already-recorded takes and videos (``khordegir enhance-voice``,
``khordegir finish --voice podcast``, Studio → Export → Enhance voice / Preferences → Voice).

Made for a clip-on wireless lav (BOYA BY-M1 / BOYA mini style, 48 kHz): room noise and hiss, room echo, uneven level,
harsh "s", the odd clipped shout, thin low end, AAC/Opus artifacts.

Pipeline (each stage is chosen from an analysis of the take — nothing is applied blindly)::

    analyse ─ loudness, true peak, loudness range, noise floor, SNR, reverb (RT60 estimate), clipping, tone per band
    extract ─ the audio at 48 kHz mono float  (+ adeclip when peaks are flattened)
    ML      ─ voice isolation / denoise on the GPU (CPU fallback), in a separate process (``voice_ml.py``):
              ClearerVoice MossFormer2_SE_48K (Apache-2.0) › Inworld Voice Isolator (Apache-2.0; auto-picked on a big
              CUDA GPU with its Mamba kernels) › DeepFilterNet3 (MIT/Apache-2.0)
              "Studio max" adds MossFormer2_SR_48K speech super-resolution (Apache-2.0) when it is installed.
              Blended with the original by ``strength`` so it never sounds robotic.  No ML installed → ffmpeg afftdn.
    DSP     ─ high-pass · de-mud · low-end body · presence · de-esser · leveller · compressor · (expander for room echo)
    loudness─ two-pass EBU R128 loudnorm to -16 LUFS (podcast / YouTube; -14 optional) + true-peak limiter at -1 dBTP
    remux   ─ the original video stream is copied (no re-encode), the audio start offset is kept → A/V stays in sync

Only Python's standard library and ffmpeg are needed here; the ML packages live in the voice environment
(``install-voice.sh``) and are found on their own (this Python, ``$KHORDEGIR_VOICE_PYTHON``, ``<repo>/.venv``).

Studio prefs (``<project>/studio-prefs.json``, Preferences → Voice)::

    voice          on/off for Finish → MP4                (default on)
    voicePreset    podcast | light | max                  (default podcast)
    voiceStrength  "auto" or 0 … 1 (ML blend)             (default auto)
    voiceLufs      target loudness, LUFS                  (default -16)
"""
from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from .project import PKG_DIR

SR = 48000
FRAME = 960  # 20 ms analysis frames
PRESETS: Dict[str, Dict[str, Any]] = {
    "podcast": {"label": "Podcast (smart, recommended)", "ml_max": 1.0, "eq": 1.0, "deess": 1.0, "ratio": 3.0, "level": True,
                "expander": True, "restore": False, "residual_nr": 0},
    "light": {"label": "Light clean", "ml_max": 0.7, "eq": 0.5, "deess": 0.6, "ratio": 2.0, "level": False,
              "expander": False, "restore": False, "residual_nr": 0},
    "max": {"label": "Studio max", "ml_max": 1.0, "eq": 1.25, "deess": 1.2, "ratio": 3.5, "level": True,
            "expander": True, "restore": True, "residual_nr": 6},
}
DEFAULT_PRESET = "podcast"
DEFAULT_LUFS = -16.0
LUFS_RANGE = (-30.0, -9.0)
# Podcast voice is OFF for Finish until the user switches it on (Preferences → Voice / Export menu), so existing
# workflows are not surprised; preset/strength/loudness defaults apply to Enhance voice and once it is switched on.
PREFS_DEFAULTS: Dict[str, Any] = {"voice": False, "voicePreset": DEFAULT_PRESET, "voiceStrength": "auto", "voiceLufs": DEFAULT_LUFS}
# long-term speech spectrum of a well recorded voice, band power relative to the 600-2000 Hz band (dB), measured on
# clean read speech; the analysis reports how far a take is from it and the EQ leans it back (bounded, never > ±4 dB)
BANDS: Dict[str, Tuple[int, int]] = {"low": (80, 250), "mud": (250, 600), "mid": (600, 2000), "presence": (2000, 5000),
                                     "sib": (5000, 10000), "air": (10000, 20000)}
REFERENCE = {"low": 0.0, "mud": 3.0, "presence": -12.0, "sib": -24.0, "air": -33.0}
VIDEO_EXTS = (".mp4", ".mov", ".m4v", ".mkv", ".webm")
OUT_SUFFIX = "-voice"
Log = Callable[[str], None]


# ================================================================================================ ffmpeg helpers
def _ffmpeg() -> str:
    ff = shutil.which("ffmpeg")
    if not ff:
        raise RuntimeError("ffmpeg not found — install it (Linux: sudo apt install ffmpeg) and try again")
    return ff


def _ffprobe() -> str:
    fp = shutil.which("ffprobe")
    if not fp:
        raise RuntimeError("ffprobe not found — it comes with ffmpeg")
    return fp


def _run(args: Sequence[str], cwd: Optional[str] = None) -> subprocess.CompletedProcess:
    r = subprocess.run(list(args), capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=cwd)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg failed ({r.returncode}): {r.stderr.strip()[-1500:]}")
    return r


def probe_streams(path: str | Path) -> Dict[str, Any]:
    """{'video': codec|None, 'audio': codec|None, 'duration': s, 'a_start': s, 'start': s}."""
    r = subprocess.run([_ffprobe(), "-v", "error", "-show_entries", "stream=codec_type,codec_name,start_time:format=duration,start_time",
                        "-of", "json", str(path)], capture_output=True, text=True)
    try:
        j = json.loads(r.stdout or "{}")
    except ValueError:
        j = {}
    out: Dict[str, Any] = {"video": None, "audio": None, "duration": 0.0, "a_start": 0.0, "start": 0.0}
    for s in j.get("streams") or []:
        t = s.get("codec_type")
        if t == "video" and out["video"] is None and s.get("codec_name") not in ("mjpeg", "png"):  # cover art is not video
            out["video"] = s.get("codec_name")
        if t == "audio" and out["audio"] is None:
            out["audio"] = s.get("codec_name")
            out["a_start"] = _f(s.get("start_time"), 0.0)
    fmt = j.get("format") or {}
    out["duration"] = _f(fmt.get("duration"), 0.0)
    out["start"] = _f(fmt.get("start_time"), 0.0)
    return out


def audio_offset(path: str | Path) -> float:
    """Where the first audio stream starts relative to the file's start (what ``-itsoffset`` must restore when an
    extracted/enhanced track is muxed back with the original picture)."""
    i = probe_streams(path)
    return i["a_start"] - i["start"] if i["audio"] else 0.0


def _f(v: Any, default: float) -> float:
    try:
        x = float(v)
    except (TypeError, ValueError):
        return default
    return default if math.isnan(x) or math.isinf(x) else x


def _db(p: float) -> float:
    return 10 * math.log10(p) if p > 1e-20 else -200.0


def _pct(xs: Sequence[float], q: float) -> float:
    if not xs:
        return -120.0
    s = sorted(xs)
    i = min(len(s) - 1, max(0, int(round(q / 100 * (len(s) - 1)))))
    return s[i]


def parse_ebur128(log: str) -> Dict[str, float]:
    """Integrated loudness / loudness range / true peak from the ebur128 summary in an ffmpeg log."""
    tail = log[log.rfind("Summary:"):] if "Summary:" in log else log
    def grab(label: str, default: float) -> float:
        m = re.search(label + r":\s*(-?[\d.]+|-inf)", tail)
        return default if not m or m.group(1) == "-inf" else float(m.group(1))
    return {"lufs": grab(r"\bI", -70.0), "lra": grab(r"LRA", 0.0), "true_peak": grab(r"Peak", -70.0)}


def parse_frame_levels(text: str, key: str = "lavfi.astats.Overall.RMS_level") -> List[float]:
    """Per-frame values printed by ``ametadata=print`` (``-inf`` → -120 dB)."""
    out: List[float] = []
    for line in text.splitlines():
        if line.startswith(key + "="):
            v = line.split("=", 1)[1].strip()
            out.append(-120.0 if v in ("-inf", "nan", "") else max(-120.0, float(v)))
    return out


# ================================================================================================ analysis
def _analysis_graph() -> str:
    """One decode, split into: ebur128 (loudness/true peak) + per-20 ms RMS/peak of the full band and of six bands,
    printed to <band>.txt (run with cwd = a temp dir). All branches are merged into one output so ffmpeg pulls them all."""
    names = ["full"] + list(BANDS)
    parts = [f"[0:a:0]aresample={SR},aformat=sample_fmts=flt:channel_layouts=mono,asplit={len(names) + 1}[eb]" + "".join(f"[{n}]" for n in names)]
    parts.append("[eb]ebur128=peak=true:framelog=quiet[o_eb]")
    stats = f"asetnsamples=n={FRAME}:p=0,astats=metadata=1:reset=1:measure_perchannel=none:measure_overall=Peak_level+RMS_level+Peak_count"
    for n in names:
        filt = ""
        if n != "full":
            lo, hi = BANDS[n]
            filt = f"highpass=f={lo}:poles=2,highpass=f={lo}:poles=2," + (f"lowpass=f={hi}:poles=2,lowpass=f={hi}:poles=2," if hi < 20000 else "")
        parts.append(f"[{n}]{filt}{stats},ametadata=mode=print:file={n}.txt[o_{n}]")
    parts.append("[o_eb]" + "".join(f"[o_{n}]" for n in names) + f"amerge=inputs={len(names) + 1}[out]")
    return ";".join(parts)


def analyze(path: str | Path, log: Optional[Log] = None) -> Dict[str, Any]:
    """Measure the voice in ``path`` (any file ffmpeg reads) with ffmpeg alone. Returns numbers + plain-words notes."""
    src = Path(path).resolve()
    info = probe_streams(src)
    if not info["audio"]:
        raise ValueError(f"{src.name} has no audio stream")
    with tempfile.TemporaryDirectory(prefix="kh-voice-an-") as tmp:
        r = _run([_ffmpeg(), "-hide_banner", "-nostats", "-i", str(src), "-filter_complex", _analysis_graph(), "-map", "[out]", "-f", "null", "-"], cwd=tmp)
        frames = {n: (Path(tmp) / f"{n}.txt").read_text(encoding="utf-8", errors="replace") for n in ["full"] + list(BANDS)}
    loud = parse_ebur128(r.stderr)
    levels = parse_frame_levels(frames["full"])
    peaks = parse_frame_levels(frames["full"], "lavfi.astats.Overall.Peak_level")
    counts = parse_frame_levels(frames["full"], "lavfi.astats.Overall.Peak_count")
    bands = {n: parse_frame_levels(frames[n]) for n in BANDS}
    a = summarize(levels, peaks, bands, loud, counts)
    a.update({"file": str(src), "duration": round(len(levels) * FRAME / SR, 2), "video": info["video"], "codec": info["audio"]})
    return a


def summarize(levels: List[float], peaks: List[float], bands: Dict[str, List[float]], loud: Dict[str, float],
              peak_counts: Optional[List[float]] = None) -> Dict[str, Any]:
    """Turn per-frame (20 ms) RMS / peak levels into the numbers the presets decide on (pure: unit-tested).

    Clipping: a frame whose peak sits at the file's ceiling (≥ -6 dBFS) with ≥ 3 samples flat on it — a clip in the
    receiver or the ADC flattens the wave top at whatever level it happened, not only at exactly 0 dBFS — or, after a
    lossy encode, four or more speech frames within 0.3 dB of a ceiling above -0.5 dBFS (a limiter's ceiling, -1 dBFS
    and below, is not clipping)."""
    live = [x for x in levels if x > -110]  # digital silence (padding, muted mic) says nothing about the room
    noise = _pct(live, 10) if live else -120.0
    speech = _pct(live, 95) if live else -120.0
    snr = max(0.0, speech - noise)
    gate = max(noise + 10, speech - 20)
    sp = [i for i, x in enumerate(levels) if x >= gate]
    nz = [i for i, x in enumerate(levels) if -110 < x <= noise + 3]
    ceiling = max(peaks) if peaks else -120.0
    pc = peak_counts or []
    flat = [i for i in sp if i < len(peaks) and ceiling >= -6 and peaks[i] >= ceiling - 0.05
            and (peaks[i] >= -0.1 or (i < len(pc) and pc[i] >= 3))]
    # after a lossy encode (AAC/Opus) the flat tops ring, but many separate frames still pile up at one ceiling
    near = [i for i in sp if i < len(peaks) and ceiling >= -0.5 and peaks[i] >= ceiling - 0.3]
    clipped = max(len(flat), len(near) if len(near) >= 4 else 0)
    clip_pct = 100.0 * clipped / max(1, len(sp))
    # tone: speech-frame power in each band minus the noise in that band, relative to the 600-2000 Hz band
    def band_power(n: str) -> float:
        xs = bands.get(n) or []
        s = sum(10 ** (xs[i] / 10) for i in sp if i < len(xs)) / max(1, len(sp))
        z = sum(10 ** (xs[i] / 10) for i in nz if i < len(xs)) / max(1, len(nz)) if nz else 0.0
        return _db(max(s - z, s * 0.02))
    tone: Dict[str, float] = {}
    if sp and bands.get("mid"):
        mid = band_power("mid")
        tone = {n: round(band_power(n) - mid - REFERENCE[n], 1) for n in REFERENCE}
    # hum/rumble: share of the noise that sits below 250 Hz
    low = bands.get("low") or []
    rumble = round(_db(sum(10 ** (low[i] / 10) for i in nz if i < len(low)) / max(1, len(nz))) - noise, 1) if nz and low else -60.0
    rt60 = estimate_rt60(levels, noise)
    a = {"lufs": round(loud.get("lufs", -70.0), 1), "lra": round(loud.get("lra", 0.0), 1), "true_peak": round(loud.get("true_peak", -70.0), 1),
         "noise_floor": round(noise, 1), "speech_level": round(speech, 1), "snr": round(snr, 1), "rt60": rt60,
         "clip_pct": round(clip_pct, 3), "speech_frames": len(sp), "tone": tone, "rumble": rumble}
    a["notes"] = describe(a)
    return a


def estimate_rt60(levels: List[float], noise: float) -> float:
    """Room echo from how fast the level falls after words stop (20 ms frames).

    For every word ending (a local maximum ≥ 25 dB over the noise followed by a fall) the time to drop 15 dB is
    measured; speech itself can only make that slower, so the faster quartile is the room: RT60 ≈ 4 × T15.
    A dry lav gives ~0.1-0.2 s, a small untreated room 0.4-0.8 s."""
    dt = FRAME / SR
    t15: List[float] = []
    i, n = 1, len(levels)
    while i < n - 2:
        x = levels[i]
        if x >= noise + 25 and x >= levels[i - 1] and x > levels[i + 1]:
            floor = max(noise + 6, x - 15)
            j = i + 1
            while j < n and levels[j] > floor and levels[j] <= levels[j - 1] + 1.0 and j - i < 60:
                j += 1
            if j < n and levels[j] <= floor and j - i < 60:
                # sub-frame interpolation of the crossing
                prev = levels[j - 1]
                frac = (prev - floor) / max(1e-6, prev - levels[j])
                t15.append(((j - 1 - i) + frac) * dt * 15 / max(1e-6, x - floor))
            i = j
        else:
            i += 1
    if len(t15) < 5:
        return 0.0
    return round(min(2.5, max(0.05, 4 * _pct(t15, 25))), 2)


def describe(a: Dict[str, Any]) -> List[str]:
    snr = a["snr"]
    q = "very clean" if snr >= 50 else "clean" if snr >= 38 else "fair" if snr >= 26 else "noisy" if snr >= 15 else "very noisy"
    notes = [f"noise: {q} (SNR ≈ {snr:.0f} dB, floor {a['noise_floor']:.0f} dBFS)"]
    rt = a["rt60"]
    notes.append("room echo: " + ("not measurable (too little speech)" if not rt else f"{'dry' if rt < 0.28 else 'noticeable' if rt < 0.55 else 'strong'} (RT60 ≈ {rt:.2f} s)"))
    if a["clip_pct"] >= 0.05:
        notes.append(f"clipping: {a['clip_pct']:.2f} % of speech frames flattened at the ceiling → declip")
    t = a.get("tone") or {}
    if t:
        bits = []
        if t.get("low", 0) <= -4:
            bits.append(f"thin low end ({t['low']:+.0f} dB)")
        if t.get("mud", 0) >= 3:
            bits.append(f"muddy ({t['mud']:+.0f} dB)")
        if t.get("presence", 0) <= -4:
            bits.append(f"dull presence ({t['presence']:+.0f} dB)")
        if t.get("sib", 0) >= 3:
            bits.append(f"harsh sibilance ({t['sib']:+.0f} dB at 5-10 kHz)")
        if t.get("air", 0) <= -15:
            bits.append(f"top end missing ({t['air']:+.0f} dB above 10 kHz: low-bitrate or band-limited)")
        notes.append("tone: " + (", ".join(bits) if bits else "balanced"))
    if a["rumble"] >= -3:
        notes.append("low rumble/hum in the background → high-pass at 100 Hz")
    notes.append(f"level: {a['lufs']:.1f} LUFS, true peak {a['true_peak']:.1f} dBTP, range {a['lra']:.1f} LU" + (" (uneven)" if a["lra"] > 10 else ""))
    return notes


# ================================================================================================ decisions
def _clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def parse_strength(v: Any) -> Optional[float]:
    """'auto' / None / '' → None (decided from the analysis); a number → clamped to 0…1."""
    if v is None or (isinstance(v, str) and v.strip().lower() in ("", "auto")):
        return None
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(x) else _clamp(x, 0.0, 1.0)


def plan(a: Dict[str, Any], preset: str = DEFAULT_PRESET, strength: Any = None, target_lufs: float = DEFAULT_LUFS,
         ml: bool = True) -> Dict[str, Any]:
    """Pick every setting from the analysis + preset (pure function, unit-tested)."""
    if preset not in PRESETS:
        raise ValueError(f"unknown preset {preset!r} (podcast, light, max)")
    P = PRESETS[preset]
    snr, rt, tone = a.get("snr", 40.0), a.get("rt60", 0.0) or 0.0, a.get("tone") or {}
    s = parse_strength(strength)
    auto = s is None
    if auto:  # cleaner takes get less ML so nothing of the voice is lost; noisy/echoey ones get it all
        s = 1.0 if snr < 26 or rt >= 0.4 else 0.9 if snr < 38 else 0.75 if snr < 50 else 0.6
        s = min(s, P["ml_max"])
    p: Dict[str, Any] = {"preset": preset, "label": P["label"], "strength": round(s, 2), "strength_auto": auto,
                         "target_lufs": round(_clamp(float(target_lufs), *LUFS_RANGE), 1), "ml": ml,
                         "restore": bool(P["restore"] and ml), "declip": a.get("clip_pct", 0.0) >= 0.05}
    # denoise without ML (ffmpeg afftdn): reduction from the SNR, noise floor from the analysis
    # (afftdn's nf is a per-band floor: a few dB above the broadband RMS floor of the pauses works best on room noise)
    p["afftdn_nr"] = 0 if ml else round(_clamp((45 - snr) * 1.2, 8, 30) * (0.6 + 0.4 * s), 1)
    p["afftdn_nf"] = round(_clamp(a.get("noise_floor", -60.0) + 8, -80, -20), 1)
    p["residual_nr"] = P["residual_nr"] if ml and snr < 38 else 0
    e = P["eq"]
    p["highpass"] = 100 if a.get("rumble", -60) >= -3 else 80 if preset != "light" else 70
    p["low_shelf"] = round(_clamp(-tone.get("low", 0) * 0.5, 0, 4) * e, 1) if tone.get("low", 0) <= -3 else 0.0
    p["mud_cut"] = round(-_clamp(1.5 + max(0.0, tone.get("mud", 0)) * 0.5, 1.5, 4) * e, 1)
    sib = tone.get("sib", 0)
    p["presence"] = round(_clamp(1.5 - tone.get("presence", 0) * 0.4 - max(0.0, sib) * 0.3, 0.5, 4) * e, 1)
    p["deess"] = round(_clamp(0.35 + 0.08 * sib, 0.2, 0.8) * P["deess"], 2)
    p["harsh_cut"] = round(-_clamp((sib - 1) * 0.8, 0, 5) * e, 1)  # bright lav capsules: a static dip at 7 kHz too
    lra = a.get("lra", 8.0)
    p["leveler"] = bool(P["level"] and lra > 8)
    p["ratio"] = round(_clamp(P["ratio"] + (0.5 if lra > 12 else 0) - (0.5 if lra < 5 else 0), 1.5, 4.5), 1)
    p["pregain"] = round(_clamp(-20 - a.get("lufs", -20.0), -24, 30), 1)  # bring speech near -20 LUFS for the dynamics
    # what is left of the noise after the clean-up (at the pregain level): the expander and the leveller stay below it,
    # so pauses are pulled down rather than pumped up
    residual = a.get("noise_floor", -60.0) + p["pregain"] - (0.8 * p["afftdn_nr"] if not ml else 30 * s)
    p["gate_db"] = round(_clamp(residual + 8, -55, -30), 1)
    p["expander"] = bool(P["expander"] and (rt >= 0.28 or (not ml and snr < 35)))
    # clipped peaks leave faint broadband streaks (distortion the declipper/AI cannot fully undo): an adaptive denoiser on
    # the band above 8 kHz only pulls them down to the floor around them; voice below 8 kHz is not touched
    p["declip_hf_nr"] = 12 if p["declip"] else 0
    return p


def describe_plan(p: Dict[str, Any], backend: str = "") -> List[str]:
    out = [f"preset: {p['label']} · target {p['target_lufs']:g} LUFS · true peak ≤ -1 dBTP"]
    if p["declip"]:
        out.append("declip the flattened peaks (adeclip)" + (" + smooth their streaks above 8 kHz" if p.get("declip_hf_nr") else ""))
    if p["ml"]:
        out.append(f"AI voice isolation: {backend or 'ML'} · strength {round(p['strength'] * 100)}%" + (" (auto)" if p["strength_auto"] else "")
                   + (" + speech super-resolution" if p["restore"] else ""))
    else:
        out.append(f"denoise (ffmpeg afftdn): -{p['afftdn_nr']:g} dB, noise floor {p['afftdn_nf']:g} dBFS")
    eq = [f"high-pass {p['highpass']} Hz", f"de-mud {p['mud_cut']:g} dB @ 300 Hz", f"presence +{p['presence']:g} dB @ 4 kHz"]
    if p.get("harsh_cut"):
        eq.append(f"de-harsh {p['harsh_cut']:g} dB @ 7.5 kHz")
    if p["low_shelf"]:
        eq.insert(1, f"body +{p['low_shelf']:g} dB @ 150 Hz")
    out.append("EQ: " + ", ".join(eq))
    out.append(f"de-esser {round(p['deess'] * 100)}% · compressor {p['ratio']:g}:1" + (" · leveller" if p["leveler"] else "")
               + (" · room-echo expander" if p["expander"] else ""))
    return out


# ================================================================================================ ffmpeg graphs
def extract_filter(p: Dict[str, Any]) -> str:
    """Decode → 48 kHz mono float (+ declip) for the ML stage / the DSP chain."""
    f = [f"aresample={SR}", "aformat=sample_fmts=flt:channel_layouts=mono"]
    if p.get("declip"):
        f.append("adeclip=window=55:overlap=75:arorder=8:threshold=10:hsize=1000")
    return ",".join(f)


def dsp_filter(p: Dict[str, Any], loudnorm: Optional[Dict[str, Any]] = None) -> str:
    """The podcast chain after the (ML) cleanup. ``loudnorm``: measured values of the first pass → linear second pass;
    None → first (measuring) pass, ``print_format=json``."""
    f: List[str] = []
    if p.get("declip_hf_nr"):  # band split (Linkwitz-Riley, sums flat) → adaptive afftdn on > 8 kHz → sum
        f.append(f"acrossover=split=8000:order=4th[vlo][vhi];[vhi]afftdn=nr={p['declip_hf_nr']:g}:nf=-60:tn=1[vh2];"
                 "[vlo][vh2]amix=inputs=2:normalize=0")
    if p.get("afftdn_nr"):
        f.append(f"afftdn=nr={p['afftdn_nr']:g}:nf={p['afftdn_nf']:g}")  # fixed floor from the analysis (tn=1 tracking smears speech into the estimate)
    if p.get("residual_nr"):
        f.append(f"afftdn=nr={p['residual_nr']:g}:nf=-70")
    f.append(f"highpass=f={p['highpass']}:poles=2")
    if p.get("pregain"):
        f.append(f"volume={p['pregain']:g}dB")
    if p.get("low_shelf"):
        f.append(f"bass=g={p['low_shelf']:g}:f=150:w=0.7")
    f.append(f"equalizer=f=300:t=q:w=1.2:g={p['mud_cut']:g}")
    f.append(f"equalizer=f=4000:t=q:w=1.0:g={p['presence']:g}")
    if p.get("harsh_cut"):
        f.append(f"equalizer=f=7500:t=q:w=1.0:g={p['harsh_cut']:g}")
    if p.get("expander"):  # room-echo tails between words pulled down by up to ~9 dB
        f.append(f"agate=mode=downward:range=0.35:threshold={10 ** (p.get('gate_db', -38) / 20):.5f}:ratio=2:attack=5:release=150:knee=4")
    f.append(f"deesser=i={p['deess']:g}:m=0.5:f=0.5:s=o")
    if p.get("leveler"):  # slow rides of the level (head turns, distance to the lav) before the compressor
        f.append(f"dynaudnorm=f=500:g=31:p=0.5:m=4:r=0.25:s=12:t={10 ** (p.get('gate_db', -38) / 20):.5f}")
    f.append(f"acompressor=threshold=-24dB:ratio={p['ratio']:g}:attack=8:release=140:knee=4:makeup=2")
    ln = f"loudnorm=I={p['target_lufs']:g}:TP=-1.5:LRA=11"
    if loudnorm:
        ln += (f":measured_I={loudnorm['input_i']}:measured_TP={loudnorm['input_tp']}:measured_LRA={loudnorm['input_lra']}"
               f":measured_thresh={loudnorm['input_thresh']}:offset={loudnorm['target_offset']}:linear=true")
        f.append(ln + ":print_format=summary")
        f.append(f"aresample={SR}")
        f.append("alimiter=limit=-1.2dB:attack=3:release=60:level=disabled")  # safety: true peak ≤ -1 dBTP
    else:
        f.append(ln + ":print_format=json")
    return ",".join(f)


def parse_loudnorm_json(log: str) -> Dict[str, Any]:
    m = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", log, re.S)
    if not m:
        raise RuntimeError("loudnorm did not report its measurement")
    return json.loads(m[-1])


def blend_filter(strength: float) -> str:
    """[0] original (extracted), [1] ML output → ML·s + original·(1-s); both are sample-aligned 48 kHz mono."""
    s = round(_clamp(strength, 0.0, 1.0), 3)
    return f"[0:a][1:a]amix=inputs=2:weights={1 - s:g} {s:g}:normalize=0:duration=first[a]"


# ================================================================================================ ML stage
_ML_CACHE: Dict[str, Any] = {}


def ml_python_candidates() -> List[str]:
    root = PKG_DIR.parent  # khordegir-studio/
    c = [os.environ.get("KHORDEGIR_VOICE_PYTHON", ""), sys.executable]
    for d in (root.parent, root):
        c += [str(d / ".venv" / "bin" / "python3"), str(d / ".venv" / "Scripts" / "python.exe")]
    seen, out = set(), []
    for x in c:
        if x and x not in seen and (x == sys.executable or Path(x).is_file()):
            seen.add(x)
            out.append(x)
    return out


def find_ml(refresh: bool = False) -> Dict[str, Any]:
    """The first Python that has an ML voice backend: {'python', 'backends', 'cuda', 'gpu', …} or {'python': None}."""
    if _ML_CACHE and not refresh:
        return _ML_CACHE
    if os.environ.get("KHORDEGIR_VOICE_ML") == "off":
        _ML_CACHE.clear(); _ML_CACHE.update({"python": None, "backends": [], "reason": "KHORDEGIR_VOICE_ML=off"})
        return _ML_CACHE
    found: Dict[str, Any] = {"python": None, "backends": []}
    for py in ml_python_candidates():
        try:
            r = subprocess.run([py, "-m", "khordegir.voice_ml", "--probe"], capture_output=True, text=True, cwd=str(PKG_DIR.parent), timeout=120)
            j = json.loads((r.stdout or "").strip().splitlines()[-1])
        except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
            continue
        if j.get("backends"):
            found = dict(j, python=py)
            break
    _ML_CACHE.clear(); _ML_CACHE.update(found)
    return _ML_CACHE


def run_ml(src: Path, dst: Path, backend: str = "auto", device: str = "auto", strength: float = 1.0, restore: bool = False,
           ml: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    ml = ml or find_ml()
    if not ml.get("python"):
        raise RuntimeError("no ML voice backend installed")
    args = [ml["python"], "-m", "khordegir.voice_ml", str(src), str(dst), "--backend", backend, "--device", device, "--strength", f"{strength:g}"]
    if restore:
        args.append("--restore")
    r = subprocess.run(args, capture_output=True, text=True, cwd=str(PKG_DIR.parent))
    try:
        j = json.loads((r.stdout or "").strip().splitlines()[-1])
    except (ValueError, IndexError):
        j = {"ok": False, "error": (r.stderr or r.stdout or "no output").strip()[-800:]}
    if not j.get("ok"):
        raise RuntimeError(j.get("error") or "ML stage failed")
    return j


# ================================================================================================ the whole thing
def default_out(src: Path, has_video: bool) -> Path:
    ext = src.suffix.lower()
    if has_video:
        return src.with_name(src.stem + OUT_SUFFIX + (ext if ext in (".mp4", ".mov", ".mkv", ".webm") else ".mp4"))
    return src.with_name(src.stem + OUT_SUFFIX + ".wav")


def audio_codec_args(out: Path) -> List[str]:
    ext = out.suffix.lower()
    if ext == ".wav":
        return ["-c:a", "pcm_s24le"]
    if ext == ".flac":
        return ["-c:a", "flac"]
    if ext == ".mp3":
        return ["-c:a", "libmp3lame", "-b:a", "256k"]
    if ext in (".webm", ".ogg", ".opus"):
        return ["-c:a", "libopus", "-b:a", "192k"]
    return ["-c:a", "aac", "-b:a", "256k"]


def measure(path: str | Path) -> Dict[str, Any]:
    """Loudness, true peak, noise floor and SNR of a finished file (for the report and the tests)."""
    a = analyze(path)
    return {k: a[k] for k in ("lufs", "true_peak", "lra", "noise_floor", "speech_level", "snr", "rt60", "clip_pct")}


def speechiest_window(path: str | Path, seconds: float = 15.0) -> float:
    """Start time of the ``seconds`` window with the most speech (for the A/B preview)."""
    with tempfile.TemporaryDirectory(prefix="kh-voice-win-") as tmp:
        _run([_ffmpeg(), "-hide_banner", "-nostats", "-i", str(Path(path).resolve()), "-filter_complex",
              f"[0:a:0]aresample={SR},aformat=channel_layouts=mono,asetnsamples=n={FRAME}:p=0,astats=metadata=1:reset=1:measure_perchannel=none:measure_overall=RMS_level,"
              "ametadata=mode=print:file=f.txt[out]", "-map", "[out]", "-f", "null", "-"], cwd=tmp)
        lv = parse_frame_levels((Path(tmp) / "f.txt").read_text(encoding="utf-8", errors="replace"))
    return best_window(lv, seconds)


def best_window(levels: List[float], seconds: float) -> float:
    w = max(1, int(seconds * SR / FRAME))
    if len(levels) <= w:
        return 0.0
    live = [x for x in levels if x > -110]
    gate = max(_pct(live, 10) + 10, _pct(live, 95) - 20) if live else 0
    flags = [1 if x >= gate else 0 for x in levels]
    cur = sum(flags[:w]); best, at = cur, 0
    for i in range(w, len(flags)):
        cur += flags[i] - flags[i - w]
        if cur > best:
            best, at = cur, i - w + 1
    return round(at * FRAME / SR, 2)


def enhance(src: str | Path, out: Optional[str | Path] = None, *, preset: str = DEFAULT_PRESET, strength: Any = None,
            target_lufs: float = DEFAULT_LUFS, backend: str = "auto", device: str = "auto", start: float = 0.0,
            duration: Optional[float] = None, log: Optional[Log] = None, keep_temp: bool = False) -> Dict[str, Any]:
    """Enhance the voice of ``src`` (video or audio). Video is stream-copied; returns the report dict.

    ``backend``: auto | isolator | mossformer2 | deepfilter | dsp (ffmpeg only). ``start``/``duration`` cut a piece
    (the A/B preview)."""
    say = log or (lambda m: None)
    s = Path(src).resolve()
    if not s.is_file():
        raise FileNotFoundError(s)
    info = probe_streams(s)
    if not info["audio"]:
        raise ValueError(f"{s.name} has no audio stream")
    piece = start > 0 or duration is not None
    dst = Path(out).resolve() if out else default_out(s, bool(info["video"]) and not piece)
    has_video = bool(info["video"]) and not piece and dst.suffix.lower() in VIDEO_EXTS
    if dst == s:
        raise ValueError("the output would overwrite the input — pick another -o")
    t0 = time.time()
    cut = (["-ss", f"{start:.3f}"] if start > 0 else []) + (["-t", f"{duration:.3f}"] if duration else [])
    with tempfile.TemporaryDirectory(prefix="kh-voice-") as tmpd:
        tmp = Path(tmpd)
        source = s
        if piece:  # analyse exactly what is processed
            source = tmp / "piece.wav"
            _run([_ffmpeg(), "-y", *cut, "-i", str(s), "-map", "0:a:0", "-vn", "-c:a", "pcm_f32le", str(source)])
        say("[1/5] analysing the recording …")
        a = analyze(source)
        for n in a["notes"]:
            say("      " + n)
        ml_info: Dict[str, Any] = {"python": None, "backends": []}
        reason = ""
        if backend != "dsp":
            ml_info = find_ml()
            if not ml_info.get("python"):
                reason = ml_info.get("reason") or "no ML voice backend installed (run: bash khordegir-studio/install-voice.sh)"
        use_ml = bool(ml_info.get("python"))
        p = plan(a, preset, strength, target_lufs, ml=use_ml)
        clean = tmp / "clean.wav"
        say("[2/5] extracting the voice at 48 kHz" + (" + declipping" if p["declip"] else "") + " …")
        _run([_ffmpeg(), "-y", "-i", str(source), "-map", "0:a:0", "-vn", "-af", extract_filter(p), "-c:a", "pcm_f32le", str(clean)])
        ml_res: Dict[str, Any] = {}
        stage_in = clean
        if use_ml:
            gpu = f"GPU {ml_info.get('gpu')}" if ml_info.get("cuda") and device != "cpu" else "CPU"
            name = backend if backend != "auto" else ("isolator" if ml_info.get("isolator_fast") and "isolator" in ml_info["backends"] else ml_info["backends"][0])
            say(f"[3/5] AI voice isolation on the {gpu} ({name}) …")
            iso = tmp / "isolated.wav"
            try:
                ml_res = run_ml(clean, iso, backend, device, p["strength"], p["restore"], ml_info)
                say(f"      {ml_res.get('license')} · {ml_res.get('device')} · {ml_res.get('seconds')} s for {ml_res.get('audio_seconds')} s of audio"
                    + (" · super-resolution ✓" if ml_res.get("restored") else ""))
                mixed = tmp / "mixed.wav"
                _run([_ffmpeg(), "-y", "-i", str(clean), "-i", str(iso), "-filter_complex", blend_filter(p["strength"]), "-map", "[a]",
                      "-c:a", "pcm_f32le", str(mixed)])
                stage_in = mixed
            except RuntimeError as e:
                reason = f"ML stage failed ({str(e)[:300]}) — used the ffmpeg denoiser instead"
                use_ml = False
                p = plan(a, preset, strength, target_lufs, ml=False)
        if not use_ml:
            say("[3/5] " + ("DSP only (ffmpeg afftdn)" + (f": {reason}" if reason else "")))
        for line in describe_plan(p, ml_res.get("license", "")):
            say("      " + line)
        say(f"[4/5] podcast chain + loudness (pass 1: measure) …")
        r1 = _run([_ffmpeg(), "-hide_banner", "-nostats", "-i", str(stage_in), "-af", dsp_filter(p), "-f", "null", "-"])
        meas = parse_loudnorm_json(r1.stderr)
        say("      pass 2: normalise to %g LUFS …" % p["target_lufs"])
        final_wav = tmp / "final.wav"
        _run([_ffmpeg(), "-y", "-i", str(stage_in), "-af", dsp_filter(p, meas), "-c:a", "pcm_f32le", str(final_wav)])
        say("[5/5] writing " + dst.name + (" (video copied, not re-encoded)" if has_video else "") + " …")
        dst.parent.mkdir(parents=True, exist_ok=True)
        part = dst.with_name(dst.stem + ".partial" + dst.suffix)
        if has_video:
            off = audio_offset(s)
            itso = ["-itsoffset", f"{off:.6f}"] if abs(off) > 0.0005 else []
            _run([_ffmpeg(), "-y", "-i", str(s), *itso, "-i", str(final_wav), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                  *audio_codec_args(dst), "-ac", "2", "-ar", str(SR), "-map_metadata", "0", "-movflags", "+faststart", str(part)])
        else:
            _run([_ffmpeg(), "-y", "-i", str(final_wav), *audio_codec_args(dst), "-ar", str(SR), str(part)])
        os.replace(part, dst)
        if keep_temp:
            shutil.copy2(stage_in, dst.with_name(dst.stem + ".cleaned.wav"))
    after = measure(dst)
    rep = {"ok": True, "in": str(s), "out": str(dst), "video_copied": has_video, "analysis": a, "plan": p,
           "ml": {k: ml_res.get(k) for k in ("backend", "license", "device", "gpu", "restored", "seconds")} if ml_res else None,
           "fallback": reason or None, "after": after, "seconds": round(time.time() - t0, 1)}
    say(f"✓ {dst.name}: {after['lufs']:.1f} LUFS · true peak {after['true_peak']:.1f} dBTP · noise floor {after['noise_floor']:.0f} dBFS "
        f"(was {a['noise_floor']:.0f}) · SNR ≈ {after['snr']:.0f} dB (was {a['snr']:.0f}) · {rep['seconds']} s")
    return rep


def preview(src: str | Path, out_dir: Optional[str | Path] = None, seconds: float = 15.0, log: Optional[Log] = None, **kw: Any) -> Dict[str, Any]:
    """A/B preview of the ``seconds`` with the most speech: <stem>.voice-before.wav / -after.wav (same loudness, so
    the comparison is honest), <stem>.voice-ab.mp3 (before, beep-free gap, after) and <stem>.voice-ab.png
    (spectrograms, before on top)."""
    say = log or (lambda m: None)
    s = Path(src).resolve()
    d = Path(out_dir).resolve() if out_dir else s.parent
    d.mkdir(parents=True, exist_ok=True)
    t = speechiest_window(s, seconds)
    say(f"A/B preview: {seconds:g} s from {t:.1f} s")
    after = d / f"{s.stem}.voice-after.wav"
    rep = enhance(s, after, start=t, duration=seconds, log=say, **kw)
    lufs = rep["plan"]["target_lufs"]
    before = d / f"{s.stem}.voice-before.wav"
    gain = _clamp(lufs - rep["analysis"]["lufs"], -30, 40)
    _run([_ffmpeg(), "-y", "-ss", f"{t:.3f}", "-t", f"{seconds:.3f}", "-i", str(s), "-map", "0:a:0", "-vn",
          "-af", f"aresample={SR},aformat=channel_layouts=mono,volume={gain:.2f}dB,alimiter=limit=-1.2dB:level=disabled", "-c:a", "pcm_s24le", str(before)])
    ab = d / f"{s.stem}.voice-ab.mp3"
    _run([_ffmpeg(), "-y", "-i", str(before), "-f", "lavfi", "-t", "0.8", "-i", f"anullsrc=r={SR}:cl=mono", "-i", str(after), "-filter_complex",
          "[0:a]aformat=channel_layouts=mono[b];[1:a]aformat=channel_layouts=mono[g];[2:a]aformat=sample_fmts=fltp:channel_layouts=mono[x];[b][g][x]concat=n=3:v=0:a=1[a]",
          "-map", "[a]", "-c:a", "libmp3lame", "-b:a", "192k", str(ab)])
    png = d / f"{s.stem}.voice-ab.png"
    spectrogram_pair(before, after, png)
    rep.update({"preview": {"start": t, "seconds": seconds, "before": str(before), "after": str(after), "ab": str(ab), "png": str(png)},
                "before": measure(before)})
    say(f"✓ before/after: {before.name} · {after.name} · {ab.name} · {png.name}")
    return rep


def spectrogram_pair(before: Path, after: Path, png: Path, width: int = 1400, height: int = 360) -> Path:
    """Before (top) and after (bottom) spectrograms, 0-24 kHz, same colour scale."""
    sp = f"showspectrumpic=s={width}x{height}:mode=combined:color=intensity:scale=log:fscale=lin:legend=1:drange=100"
    _run([_ffmpeg(), "-y", "-i", str(before), "-i", str(after), "-filter_complex",
          f"[0:a]aformat=channel_layouts=mono,{sp},drawtext=text='BEFORE (raw take)':x=120:y=8:fontsize=26:fontcolor=white:box=1:boxcolor=black@0.6[t];"
          f"[1:a]aformat=channel_layouts=mono,{sp},drawtext=text='AFTER (Podcast voice)':x=120:y=8:fontsize=26:fontcolor=white:box=1:boxcolor=black@0.6[b];"
          "[t][b]vstack=inputs=2[v]", "-map", "[v]", "-frames:v", "1", str(png)])
    return png


# ================================================================================================ prefs / CLI glue
def make(preset: Optional[str] = DEFAULT_PRESET, strength: Any = None, lufs: Any = DEFAULT_LUFS, backend: str = "auto") -> Dict[str, Any]:
    """A normalised voice spec for ``finish`` (None-safe)."""
    pr = preset if preset in PRESETS else DEFAULT_PRESET
    st = parse_strength(strength)
    lu = _f(lufs, DEFAULT_LUFS)
    return {"preset": pr, "strength": st, "lufs": round(_clamp(lu, *LUFS_RANGE), 1), "backend": backend or "auto"}


def settings_from_prefs(prefs: Dict[str, Any]) -> Dict[str, Any]:
    """The Voice settings of the studio prefs (missing keys = defaults), on or off."""
    p = dict(PREFS_DEFAULTS, **(prefs or {}))
    return make(p.get("voicePreset"), p.get("voiceStrength"), p.get("voiceLufs"))


def from_prefs(prefs: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Voice spec for Finish → MP4, or None when Podcast voice is switched off (the default)."""
    p = dict(PREFS_DEFAULTS, **(prefs or {}))
    return settings_from_prefs(p) if p.get("voice") else None


def cli_args(v: Optional[Dict[str, Any]], flag: str = "--voice") -> List[str]:
    """Options for ``khordegir finish`` (flag ``--voice``) or ``enhance-voice`` (flag ``--preset``) reproducing ``v``."""
    if not v:
        return []
    pre = "--voice-" if flag == "--voice" else "--"
    a = [flag, v["preset"], pre + "lufs" if flag == "--voice" else "--target-lufs", f"{v['lufs']:g}"]
    if v.get("strength") is not None:
        a += [pre + "strength", f"{v['strength']:g}"]
    if v.get("backend") and v["backend"] != "auto":
        a += [pre + "backend", v["backend"]]
    return a


def status() -> Dict[str, Any]:
    """What would run here: ML backends, GPU, ffmpeg filters (``khordegir enhance-voice --check``)."""
    ml = find_ml(refresh=True)
    r = subprocess.run([_ffmpeg(), "-hide_banner", "-filters"], capture_output=True, text=True)
    need = ("afftdn", "adeclip", "deesser", "acompressor", "loudnorm", "alimiter", "dynaudnorm", "agate", "ebur128", "astats")
    missing = [f for f in need if not re.search(rf"\s{f}\s", r.stdout)]
    return {"ml_python": ml.get("python"), "backends": ml.get("backends", []), "cuda": ml.get("cuda", False), "gpu": ml.get("gpu"),
            "gpu_mem_gb": ml.get("gpu_mem_gb"), "torch": ml.get("torch"), "restore": ml.get("restore", False),
            "ffmpeg_missing_filters": missing, "model_cache": os.environ.get("KHORDEGIR_VOICE_MODELS") or str(Path.home() / ".cache" / "khordegir" / "voice-models")}
