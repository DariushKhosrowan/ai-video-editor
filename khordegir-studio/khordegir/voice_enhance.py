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
    dereverb─ WPE (weighted prediction error, nara-wpe, MIT) in the voice worker, blended by the dereverb amount
    DSP     ─ high-pass · mouth clicks · de-mud/chest · low-end body · presence · air · de-esser · expander · leveller · compressor
    loudness─ two-pass EBU R128 loudnorm to -16 LUFS (podcast / YouTube; -14 optional) + 4× oversampled true-peak limiter (-1 dBTP)
    remux   ─ the original video stream is copied (no re-encode), the audio start offset is kept → A/V stays in sync

Only Python's standard library and ffmpeg are needed here; the ML packages live in the voice environment
(``install-voice.sh``) and are found on their own (this Python, ``$KHORDEGIR_VOICE_PYTHON``, ``<repo>/.venv``).

Every stage is adjustable (v2). **Auto** is the default and the recommended setting: each take is analysed and every
stage gets its own value from what was measured (tuned for a BOYA mini lav: HF hiss, chest/low-mid boom, sibilance,
room tone). A slider set by the user overrides that stage only; the tone sliders are offsets (dB) on top of Auto.
"Reset to best" = everything back to Auto, Podcast preset, -16 LUFS, -1 dBTP.

    control    range           Auto picks it from                          what it drives
    denoise    0-100 %         SNR vs the preset's target SNR               AI wet amount (ML) / afftdn depth (no ML)
    aiMix      0-100 %         from denoise (≤ 97 %: a trace of the dry     AI output blended with the original
                               voice keeps the timbre, no watery/metallic artefacts)
    dereverb   0-100 %         RT60 estimate                                WPE dereverberation (nara-wpe, MIT) + expander
    highpass   40-200 Hz       rumble / boom                                high-pass corner
    warmth     -6…+6 dB        tone (low, 250-600 Hz) + chest resonance    body shelf 150 Hz, de-mud 300 Hz, chest 800 Hz
    presence   -6…+6 dB        presence band, spectral tilt, sibilance      bell at 4 kHz
    air        -6…+6 dB        top octave, hiss                             shelf at 10 kHz
    deess      0-100 %         sibilance 5-10 kHz                           de-esser + static 7.5 kHz dip
    compress   0-100 %         loudness range (LRA)                         leveller + compressor (slow, soft knee: no pumping)
    breath     0-100 %         gentle by default (breaths stay natural)     breath ducking (numpy) + mouth-click repair (adeclick)
    lufs       -24…-12 LUFS    -16 (podcast); -14 YouTube, -19 mono/Apple, -23 EBU broadcast
    truePeak   -3…-0.5 dBTP    -1                                           4× oversampled limiter ceiling

**Normalize only** (``--voice normalize`` / ``enhance-voice --preset normalize``, Studio: Preset → *Normalize only*):
the sound is NOT changed — no EQ, denoise, de-ess, compression, AI or resampling to mono. Two passes: the whole take is
measured (EBU R128 integrated loudness + 4× oversampled true peak, ``ebur128``), then ONE linear gain moves it to the
target (default -16 LUFS). Only when that gain would push the true peak over the ceiling (≤ -1.5 dBTP) does a
transparent look-ahead true-peak limiter (4× oversampled, no make-up) catch the few peaks above it. The excerpt A/B in
the Studio (``normalize_preview``) applies the whole take's gain to 25 s of it, so what you hear is what the export does.

Studio prefs (``<project>/studio-prefs.json``, Preferences → Voice)::

    voice          on/off for Finish → MP4                (default off)
    voicePreset    podcast | light | max | normalize      (starting point for Auto; default podcast; normalize = gain only)
    voiceLufs      target loudness, LUFS                  (default -16)
    voiceTruePeak  true-peak ceiling, dBTP                (default -1)
    voiceDenoise, voiceAiMix, voiceDereverb, voiceHighpass, voiceDeess, voiceCompress, voiceBreath   "auto" or a number
    voiceWarmth, voicePresence, voiceAir                  dB offset on Auto (default 0)
    voiceStrength  legacy (v1): "auto" or 0 … 1 — read as voiceAiMix when that is not set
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
# Presets are starting points for Auto: they scale what the analysis asks for (snr_target: the SNR the noise reduction
# aims at; the rest multiply the auto amount of their stage). The user's sliders override single stages on top.
PRESETS: Dict[str, Dict[str, Any]] = {
    "podcast": {"label": "Podcast (smart, recommended)", "snr_target": 58, "eq": 1.0, "deess": 1.0, "comp": 1.0, "dereverb": 1.0,
                "breath": 1.0, "level": True, "expander": True, "restore": False,
                "plosive": 1.0, "repair": 1.0, "tube": 0.0, "depth": 1.0},
    "light": {"label": "Light clean (most natural)", "snr_target": 46, "eq": 0.5, "deess": 0.6, "comp": 0.6, "dereverb": 0.6,
              "breath": 0.5, "level": False, "expander": False, "restore": False,
              "plosive": 0.7, "repair": 0.6, "tube": 0.0, "depth": 0.5},
    "max": {"label": "Studio max", "snr_target": 66, "eq": 1.25, "deess": 1.2, "comp": 1.2, "dereverb": 1.3,
            "breath": 1.4, "level": True, "expander": True, "restore": True,
            "plosive": 1.3, "repair": 1.3, "tube": 0.15, "depth": 1.25},
}
DEFAULT_PRESET = "podcast"
# "Normalize only": not a DSP preset (plan() never sees it) — a separate, gain-only path (normalize_only)
NORMALIZE = "normalize"
NORMALIZE_LABEL = "Normalize only (loudness, sound unchanged)"
NORM_TP = -1.5        # Normalize only: the true-peak ceiling is never above this (dBTP)
NORM_GAIN_MAX = 40.0  # dB: a take quieter than target-40 LUFS is silence/a muted mic, not something to blow up
PREVIEW_SECONDS = 25.0
MODES = tuple(PRESETS) + (NORMALIZE,)
DEFAULT_LUFS = -16.0
LUFS_RANGE = (-30.0, -9.0)
LUFS_CHOICES = (-14.0, -16.0, -19.0, -23.0)  # YouTube/Spotify · podcast (Apple/most apps) · mono/speech AES · EBU R128 broadcast
DEFAULT_TP = -1.0
TP_RANGE = (-3.0, -0.5)
MIX_MAX = 0.99  # Auto never goes fully wet: a trace of the dry voice (≥ 40 dB down) under the AI output keeps the timbre
NR_FULL = 42.0  # dB of noise reduction at denoise = 100 %
# Every adjustable stage. kind: amount (0-100 %, "auto" or a number that replaces Auto), value (a number replaces
# Auto), offset (dB added to what Auto picks; 0 = Auto). ``flag``: CLI option (``--<flag>``; ``finish``: ``--voice-<flag>``),
# ``pref``: studio-prefs.json key.
CONTROLS: Dict[str, Dict[str, Any]] = {
    "denoise": {"kind": "amount", "min": 0, "max": 100, "step": 5, "unit": "%", "label": "Noise reduction", "flag": "denoise", "pref": "voiceDenoise"},
    "aiMix": {"kind": "amount", "min": 0, "max": 100, "step": 5, "unit": "%", "label": "AI clean-up mix (wet/dry)", "flag": "ai-mix", "pref": "voiceAiMix"},
    "dereverb": {"kind": "amount", "min": 0, "max": 100, "step": 5, "unit": "%", "label": "Echo / room reduction", "flag": "dereverb", "pref": "voiceDereverb"},
    "highpass": {"kind": "value", "min": 40, "max": 200, "step": 5, "unit": "Hz", "label": "High-pass (rumble)", "flag": "highpass", "pref": "voiceHighpass"},
    "warmth": {"kind": "offset", "min": -6, "max": 6, "step": 0.5, "unit": "dB", "label": "Warmth (low-mids)", "flag": "warmth", "pref": "voiceWarmth"},
    "presence": {"kind": "offset", "min": -6, "max": 6, "step": 0.5, "unit": "dB", "label": "Presence / clarity", "flag": "presence", "pref": "voicePresence"},
    "air": {"kind": "offset", "min": -6, "max": 6, "step": 0.5, "unit": "dB", "label": "Air (top end)", "flag": "air", "pref": "voiceAir"},
    "deess": {"kind": "amount", "min": 0, "max": 100, "step": 5, "unit": "%", "label": "De-esser", "flag": "deess", "pref": "voiceDeess"},
    "compress": {"kind": "amount", "min": 0, "max": 100, "step": 5, "unit": "%", "label": "Compression / levelling", "flag": "compress", "pref": "voiceCompress"},
    "breath": {"kind": "amount", "min": 0, "max": 100, "step": 5, "unit": "%", "label": "Breaths & mouth clicks", "flag": "breath", "pref": "voiceBreath"},
    # v3
    "plosive": {"kind": "amount", "min": 0, "max": 100, "step": 5, "unit": "%", "label": "De-plosive (p/b pops)", "flag": "plosive", "pref": "voicePlosive"},
    "hum": {"kind": "amount", "min": 0, "max": 100, "step": 5, "unit": "%", "label": "Hum removal (50/60 Hz)", "flag": "hum", "pref": "voiceHum"},
    "repair": {"kind": "amount", "min": 0, "max": 100, "step": 5, "unit": "%", "label": "Clicks & crackle repair", "flag": "repair", "pref": "voiceRepair"},
    "level": {"kind": "amount", "min": 0, "max": 100, "step": 5, "unit": "%", "label": "Level riding (auto leveller)", "flag": "level", "pref": "voiceLevel"},
    "tube": {"kind": "amount", "min": 0, "max": 100, "step": 5, "unit": "%", "label": "Tube warmth (saturation)", "flag": "tube", "pref": "voiceTube"},
    # v4
    "depth": {"kind": "amount", "min": 0, "max": 100, "step": 5, "unit": "%", "label": "Depth (deep, full voice)", "flag": "depth", "pref": "voiceDepth"},
}
# hum probes: narrow band-passes (Q 20, twice) in the pauses; the mains hum shows as a peak at 50 or 60 Hz over the
# 40 / 70 Hz references (room noise and rumble are smooth there)
HUM_PROBES: Dict[str, float] = {"h40": 40.0, "h50": 50.0, "h60": 60.0, "h70": 70.0}
# Podcast voice is OFF for Finish until the user switches it on (Preferences → Voice / Export menu), so existing
# workflows are not surprised; preset/strength/loudness defaults apply to Enhance voice and once it is switched on.
PREFS_DEFAULTS: Dict[str, Any] = {"voice": False, "voicePreset": DEFAULT_PRESET, "voiceStrength": "auto", "voiceLufs": DEFAULT_LUFS,
                                  "voiceTruePeak": DEFAULT_TP,
                                  **{c["pref"]: (0 if c["kind"] == "offset" else "auto") for c in CONTROLS.values()}}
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
    names = ["full"] + list(BANDS) + list(HUM_PROBES)
    parts = [f"[0:a:0]aresample={SR},aformat=sample_fmts=flt:channel_layouts=mono,asplit={len(names) + 1}[eb]" + "".join(f"[{n}]" for n in names)]
    parts.append("[eb]ebur128=peak=true:framelog=quiet[o_eb]")
    stats = f"asetnsamples=n={FRAME}:p=0,astats=metadata=1:reset=1:measure_perchannel=none:measure_overall=Peak_level+RMS_level+Peak_count"
    for n in names:
        filt = ""
        if n in HUM_PROBES:
            filt = f"bandpass=f={HUM_PROBES[n]:g}:width_type=q:w=20," * 2
        elif n != "full":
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
        frames = {n: (Path(tmp) / f"{n}.txt").read_text(encoding="utf-8", errors="replace") for n in ["full"] + list(BANDS) + list(HUM_PROBES)}
    loud = parse_ebur128(r.stderr)
    levels = parse_frame_levels(frames["full"])
    peaks = parse_frame_levels(frames["full"], "lavfi.astats.Overall.Peak_level")
    counts = parse_frame_levels(frames["full"], "lavfi.astats.Overall.Peak_count")
    bands = {n: parse_frame_levels(frames[n]) for n in list(BANDS) + list(HUM_PROBES)}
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
    # mains hum: 50/60 Hz peak over the 40/70 Hz references in the pauses (dB; ≥ 8 → hum)
    def pause_db(n: str) -> float:
        xs = bands.get(n) or []
        return _db(sum(10 ** (xs[i] / 10) for i in nz if i < len(xs)) / max(1, len(nz))) if nz and xs else -120.0
    hum_hz, hum_db = 0, 0.0
    if all(bands.get(k) for k in HUM_PROBES):
        ref = (pause_db("h40") + pause_db("h70")) / 2
        h50, h60 = pause_db("h50") - ref, pause_db("h60") - ref
        hum_hz, hum_db = (50, h50) if h50 >= h60 else (60, h60)
        hum_db = round(max(0.0, hum_db), 1)
    # v3: excess sibilance = the loud end (95th pct) of the 5-10 kHz band over the 600-2000 Hz band in speech frames
    # (a well recorded voice sits near -8 dB, a bright lav with harsh s/sh at 0 dB and above); p/b pops = how far the
    # loudest 40 Hz bursts in speech (99th pct) stand over that band's median (clean voice ~16 dB, pops ≥ 19 dB)
    sib_peak, pop_db = -20.0, 0.0
    sb, md = bands.get("sib") or [], bands.get("mid") or []
    d = [sb[i] - md[i] for i in sp if i < len(sb) and i < len(md)]
    if len(d) >= 20:
        sib_peak = round(_pct(d, 95), 1)
    h40 = [bands["h40"][i] for i in sp if i < len(bands.get("h40") or [])]
    if len(h40) >= 20:
        pop_db = round(_pct(h40, 99) - _pct(h40, 50), 1)
    a = {"lufs": round(loud.get("lufs", -70.0), 1), "lra": round(loud.get("lra", 0.0), 1), "true_peak": round(loud.get("true_peak", -70.0), 1),
         "noise_floor": round(noise, 1), "speech_level": round(speech, 1), "snr": round(snr, 1), "rt60": rt60,
         "hum_hz": hum_hz if hum_db >= 8 else 0, "hum_db": hum_db, "sib_peak": sib_peak, "pop_db": pop_db,
         "clip_pct": round(clip_pct, 3), "speech_frames": len(sp), "tone": tone, "rumble": rumble,
         # spectral tilt against a well recorded voice: + = brighter/thinner (lav under the chin, hiss), - = darker/boomy
         "tilt": round((tone.get("presence", 0) + tone.get("sib", 0)) / 2 - (tone.get("low", 0) + tone.get("mud", 0)) / 2, 1) if tone else 0.0}
    a["notes"] = describe(a)
    return a


def estimate_rt60(levels: List[float], noise: float) -> float:
    """Room echo from how fast the level falls after words stop (20 ms frames).

    For every word ending (a local maximum ≥ 25 dB over the noise followed by a fall) the time to drop 15 dB is
    measured; speech itself can only make that slower, so the faster quartile is the room: RT60 ≈ 4 × T15.
    A dry lav gives ~0.1-0.2 s, a small untreated room 0.4-0.8 s."""
    dt = FRAME / SR
    t15: List[float] = []
    # word peaks must stand well above the noise; on a noisy take (SNR ~20 dB) 25 dB is never reached, so the bar is
    # lowered to what the take allows (≥ 14 dB; the decay is then measured over fewer dB and scaled to 15)
    live = [x for x in levels if x > -110]
    top = _pct(live, 98) if live else noise
    need = max(14.0, min(25.0, top - noise - 3))
    i, n = 1, len(levels)
    while i < n - 2:
        x = levels[i]
        if x >= noise + need and x >= levels[i - 1] and x > levels[i + 1]:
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
        tilt = a.get("tilt", 0.0)
        if abs(tilt) >= 4:
            bits.append(f"{'bright' if tilt > 0 else 'dark'} overall (tilt {tilt:+.0f} dB)")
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


def parse_control(key: str, v: Any) -> Optional[float]:
    """One control's setting: None = Auto (offsets: 0), else the number clamped to its range."""
    c = CONTROLS[key]
    if v is None or (isinstance(v, str) and v.strip().lower() in ("", "auto")):
        return 0.0 if c["kind"] == "offset" else None
    try:
        x = float(v)
    except (TypeError, ValueError):
        return 0.0 if c["kind"] == "offset" else None
    if math.isnan(x) or math.isinf(x):
        return 0.0 if c["kind"] == "offset" else None
    return round(_clamp(x, c["min"], c["max"]), 2)


def normalize_controls(controls: Optional[Dict[str, Any]]) -> Dict[str, Optional[float]]:
    """{key: None (Auto) | number} for every control (unknown keys dropped)."""
    c = controls or {}
    return {k: parse_control(k, c.get(k)) for k in CONTROLS}


def parse_true_peak(v: Any) -> float:
    return round(_clamp(_f(v, DEFAULT_TP), *TP_RANGE), 1)


def plan(a: Dict[str, Any], preset: str = DEFAULT_PRESET, strength: Any = None, target_lufs: float = DEFAULT_LUFS,
         ml: bool = True, controls: Optional[Dict[str, Any]] = None, true_peak: Any = DEFAULT_TP,
         tools: Optional[Dict[str, bool]] = None) -> Dict[str, Any]:
    """Pick every setting from the analysis + preset (Auto), then apply the user's controls (pure, unit-tested).

    ``controls``: {key: "auto"|number} (see CONTROLS) · ``strength``: legacy AI blend 0-1 (= aiMix/100) ·
    ``tools``: what the voice worker can do besides ML: {"dereverb": WPE installed, "breath": numpy installed}."""
    if preset not in PRESETS:
        raise ValueError(f"unknown preset {preset!r} (podcast, light, max)")
    P = PRESETS[preset]
    c = normalize_controls(controls)
    legacy = parse_strength(strength)
    if c["aiMix"] is None and legacy is not None:
        c["aiMix"] = round(legacy * 100, 2)
    tools = tools or {}
    snr, rt, tone = a.get("snr", 40.0), a.get("rt60", 0.0) or 0.0, a.get("tone") or {}
    sib, lra, tilt = tone.get("sib", 0.0), a.get("lra", 8.0), a.get("tilt", 0.0)
    e = P["eq"]
    auto: Dict[str, float] = {}

    # ---- noise: how many dB the preset wants it down (SNR → its target + 6 dB margin), as 0-100 % of NR_FULL
    auto["denoise"] = round(_clamp((P["snr_target"] - snr + 6) / NR_FULL, 0.1, 1.0) * 100)
    den = (c["denoise"] if c["denoise"] is not None else auto["denoise"]) / 100
    nr_db = den * NR_FULL
    # AI wet/dry: the dry voice under the AI output sits nr_db down (residual noise -nr_db); never 100 % wet on Auto
    # (a very noisy take needs ≥ 40 dB: then the dry trace would carry audible noise/echo/crackle back in → 100 % wet)
    auto["aiMix"] = 100 if nr_db >= 40 else round(_clamp(1 - 10 ** (-nr_db / 20), 0.3, MIX_MAX) * 100)
    s = (c["aiMix"] if c["aiMix"] is not None else auto["aiMix"]) / 100
    p: Dict[str, Any] = {"preset": preset, "label": P["label"], "strength": round(s, 2), "strength_auto": c["aiMix"] is None,
                         "target_lufs": round(_clamp(float(target_lufs), *LUFS_RANGE), 1), "true_peak": parse_true_peak(true_peak),
                         "ml": ml, "restore": bool(P["restore"] and ml), "declip": a.get("clip_pct", 0.0) >= 0.05}
    # denoise without ML (ffmpeg afftdn): depth from the noise amount; afftdn's nf is a per-band floor, a few dB above
    # the broadband RMS floor of the pauses works best on room noise
    p["afftdn_nr"] = 0 if ml else round(_clamp(nr_db * 0.75, 0 if c["denoise"] is not None else 6, 30), 1)
    p["afftdn_nf"] = round(_clamp(a.get("noise_floor", -60.0) + 8, -80, -20), 1)
    # after the AI: a light FFT denoise on what is left — only when the user pushes noise reduction past 85 % on a
    # noisy take (Auto never adds it: FFT denoise on top of the AI is where watery artefacts come from)
    p["residual_nr"] = round(_clamp((den - 0.85) * 40, 0, 6), 1) if ml and snr < 38 and c["denoise"] is not None else 0

    # ---- echo / room: WPE dereverb in the worker (blend = amount) + an expander on the tails between words
    # not measurable (noisy or short take): a lav in a normal room still picks up some room → moderate default
    auto["dereverb"] = round((_clamp((rt - 0.15) / 0.45, 0.1, 0.9) if rt > 0 else 0.35) * P["dereverb"] * 100)
    auto["dereverb"] = min(100, auto["dereverb"])
    d = (c["dereverb"] if c["dereverb"] is not None else auto["dereverb"]) / 100
    p["dereverb"] = round(d, 2)
    p["wpe"] = bool(tools.get("dereverb") and d >= 0.05)
    p["wpe_taps"] = 20 if rt >= 0.35 else 12
    want_exp = rt >= 0.28 or (not ml and snr < 35)
    p["expander"] = bool(d >= 0.15 and ((P["expander"] and want_exp) or c["dereverb"] is not None and d >= 0.3))
    p["expander_db"] = round((2 + 6 * d) if p["wpe"] else (3 + 9 * d), 1)  # WPE does most of it: a gentler expander

    # ---- EQ (BOYA mini lav: chest boom / low-mid build-up, bright capsule + hiss, sibilance)
    auto["highpass"] = 100 if a.get("rumble", -60) >= -3 else 90 if tone.get("low", 0) >= 3 else 80 if preset != "light" else 70
    p["highpass"] = int(round(c["highpass"] if c["highpass"] is not None else auto["highpass"]))
    w = c["warmth"] or 0.0
    body = _clamp(-tone.get("low", 0) * 0.5, 0, 4) * e if tone.get("low", 0) <= -3 else 0.0
    p["low_shelf"] = round(_clamp(body + max(0.0, w) * 0.6 + min(0.0, w) * 0.3, 0, 6), 1)
    mud = -_clamp(1.5 + max(0.0, tone.get("mud", 0)) * 0.5, 1.5, 4) * e
    p["mud_cut"] = round(_clamp(mud + max(0.0, w) * 0.4 + min(0.0, w) * 0.6, -8, 0), 1)
    # chest resonance of a clip-on lav (~800 Hz "boxy"): a gentle dip when the low-mids are built up
    p["chest_cut"] = round(_clamp(-(1.0 + 0.3 * max(0.0, tone.get("mud", 0) - 1.5)) * e + min(0.0, w) * 0.3, -4, 0), 1) if tone.get("mud", 0) >= 1.5 or w < 0 else 0.0
    pres = _clamp(1.5 - tone.get("presence", 0) * 0.4 - max(0.0, sib) * 0.3 - max(0.0, tilt) * 0.1, 0.5, 4) * e
    auto["presence_db"] = round(pres, 1)
    p["presence"] = round(_clamp(pres + (c["presence"] or 0.0), -6, 8), 1)
    # air: the AI takes the hiss away, so a small lift above 10 kHz brings back openness; nothing to lift when the take
    # is band-limited, and no lift on a hissy take without AI
    air = (1.0 * e if ml and tone.get("air", 0) > -15 and sib < 4 else 0.0) if tone else 0.0
    auto["air_db"] = round(air, 1)
    p["air"] = round(_clamp(air + (c["air"] or 0.0), -6, 6), 1)

    # ---- de-esser (+ a static dip at 7.5 kHz for bright capsules)
    auto["deess"] = round(_clamp(0.35 + 0.08 * sib, 0.2, 0.8) * P["deess"] * 100)
    de = (c["deess"] if c["deess"] is not None else auto["deess"]) / 100
    p["deess"] = round(_clamp(de, 0, 1), 2)
    p["harsh_cut"] = round(-_clamp((sib - 1) * 0.8, 0, 5) * e * _clamp(de / max(0.01, auto["deess"] / 100), 0, 1.5), 1)

    # ---- dynamics: leveller (slow) + compressor (soft knee, slow release → no pumping)
    k0 = 0.45 + (0.15 if lra > 12 else 0.08 if lra > 8 else -0.1 if lra < 5 else 0.0)
    auto["compress"] = round(_clamp(k0 * P["comp"], 0.2, 0.85) * 100)
    k = (c["compress"] if c["compress"] is not None else auto["compress"]) / 100
    p["compress"] = round(k, 2)
    p["leveler"] = bool(P["level"] and lra > 8 and k >= 0.3) or (c["compress"] is not None and k >= 0.7 and lra > 8)
    p["ratio"] = round(1.5 + 3.0 * k, 1) if k > 0 else 1.0
    p["pregain"] = round(_clamp(-20 - a.get("lufs", -20.0), -24, 30), 1)  # bring speech near -20 LUFS for the dynamics
    # what is left of the noise after the clean-up (at the pregain level): the expander and the leveller stay below it,
    # so pauses are pulled down rather than pumped up
    residual = a.get("noise_floor", -60.0) + p["pregain"] - (0.8 * p["afftdn_nr"] if not ml else min(30.0, -20 * math.log10(max(1e-3, 1 - s))))
    if a.get("residual_floor") is not None and not ml:  # measured after the profile denoise (enhance) instead of estimated
        residual = a["residual_floor"] + p["pregain"]
    p["gate_db"] = round(_clamp(residual + 8, -55, -30), 1)
    # pauses: when the noise left after the clean-up still sits above the preset's target, an expander pulls the
    # pauses down by the shortfall (≤ 10 dB, soft knee, 150 ms release → no chatter, words untouched)
    speech_after = a.get("speech_level", -20.0) + p["pregain"]
    short = P["snr_target"] - (speech_after - residual)
    p["pause_db"] = round(_clamp(short - 4, 0, 10), 1) if P["expander"] or c["denoise"] is not None else 0.0
    if p["pause_db"] >= 2:
        p["expander"] = True
        p["expander_db"] = max(p["expander_db"] if p["expander_db"] and (d >= 0.15 and want_exp) else 0.0, p["pause_db"])
    if p["expander"] and ml:  # v3: 2 dB deeper in the pauses after the AI (floor -1.7 dB on both bench takes, words and DNSMOS unchanged)
        p["expander_db"] = round(min(12.0, p["expander_db"] + 2), 1)

    # ---- breaths & mouth clicks: breaths only ducked (never removed) — gentle on Auto so speech stays human
    auto["breath"] = round(_clamp(0.3 * P["breath"], 0, 1) * 100) if tools.get("breath") else 0
    b = (c["breath"] if c["breath"] is not None else auto["breath"]) / 100
    p["breath"] = round(b, 2)
    p["breath_db"] = round(12 * b, 1) if tools.get("breath") else 0.0
    p["declick"] = bool(b >= 0.3)
    # v3: heavier clipping leaves more streaks → deeper HF smoothing (12-20 dB) on > 8 kHz only
    p["declip_hf_nr"] = round(12 + 8 * _clamp(a.get("clip_pct", 0.0) / 3, 0, 1), 1) if p["declip"] else 0

    # ---- v3: de-plosive (dynamic low shelf that only acts on p/b pops, adaptive threshold)
    # Auto 10 % and only when the take has pops (pop_db ramps 17 → 20 dB): on a clean take the shelf only costs openness
    # (bench: 20 % → DNSMOS SIG -0.04; 10 % keeps pops 0.6 dB under v2 with SIG/BAK/OVRL above v2)
    auto["plosive"] = round(_clamp(0.1 * P.get("plosive", 1.0), 0, 1) * _clamp((a.get("pop_db", 0.0) - 17) / 3, 0, 1) * 100)
    pl = (c["plosive"] if c["plosive"] is not None else auto["plosive"]) / 100
    p["plosive"] = round(pl, 2)
    # ---- v3: mains hum (50/60 Hz + harmonics) notched after the AI (it takes most of it; the notches the rest); Auto only when it is measured
    auto["hum"] = 100 if a.get("hum_hz") else 0
    hm = (c["hum"] if c["hum"] is not None else auto["hum"]) / 100
    p["hum_hz"] = int(a.get("hum_hz") or (50 if c["hum"] is not None and hm > 0 else 0)) if hm > 0 else 0
    p["hum_db"] = round(_clamp(4 + 16 * hm, 0, 20), 1) if p["hum_hz"] else 0.0
    # ---- v3: clicks / crackle / rustle: adeclick (mouth clicks, crackle) + transient smoothing of clothing rustle
    auto["repair"] = round(_clamp(0.4 * P.get("repair", 1.0), 0, 1) * 100)
    rp = (c["repair"] if c["repair"] is not None else auto["repair"]) / 100
    p["repair"] = round(rp, 2)
    p["declick"] = bool(b >= 0.3 or rp >= 0.2)
    p["declick_th"] = round(_clamp(min(9 - 5 * b, 9 - 6 * rp), 3, 8), 1)
    # ---- v3: level riding (slow leveller before the compressor), on its own control; Auto by the loudness range
    auto["level"] = round(_clamp((lra - 5) / 10, 0, 0.8) * (100 if P["level"] else 0))
    lv = (c["level"] if c["level"] is not None else auto["level"]) / 100
    p["level"] = round(lv, 2)
    if c["level"] is not None or c["compress"] is None:
        p["leveler"] = lv >= 0.15
    # max gain the leveller may add (×): Auto keeps v2's (more lifts the pauses → higher floor); manual goes further
    p["level_max"] = round(2 + 8 * lv, 1) if c["level"] is not None else round(2 + 4 * k, 1)
    # ---- v3: tube warmth: gentle asymmetric saturation (2nd harmonic) + a touch of low-mid body; Auto = off on
    # podcast/light (clean), a little on Studio max
    auto["tube"] = round(100 * P.get("tube", 0.0))
    tb = (c["tube"] if c["tube"] is not None else auto["tube"]) / 100
    p["tube"] = round(tb, 2)
    # ---- v3: de-esser as a split-band dynamic EQ on the sibilant band (follows the voice) + the classic deesser
    # engages only when the s/sh really stick out (sib_peak ramps -3 → 0 dB); otherwise the classic deesser alone (as v2)
    p["deess_dyn"] = round(_clamp(de * 0.5 * _clamp((a.get("sib_peak", -20.0) + 3) / 3, 0, 1), 0, 1), 2)

    # ---- v4: depth — a deep, full voice without boom or mud. A lav sits on the chest, below the mouth, and misses the
    # proximity bass a studio mic in front of the mouth gets; the voice sounds thin and small. Depth puts that low end
    # back as EQ only (no pitch change, no saturation — nothing that can corrupt the sound):
    #   * a broad low shelf at 120 Hz (the fundamental of a male voice sits at 85-180 Hz) — up to +5 dB
    #   * a gentle bell at 200 Hz (chest resonance, the "full" of a radio voice) — up to +2 dB
    #   (measured: a dynamic "boom limiter" on 90-220 Hz with ffmpeg's adaptive threshold cut the band ~5 dB on every
    #   word and took the depth away again; the boom guard is Auto itself — no depth on a take that is already boomy —
    #   plus the compressor and the de-plosive after it)
    #   * the low-mid "mud" dip is made narrower and gentler while depth is on, so depth is not cut away again
    # Auto: by how thin the take is (the 80-250 Hz band vs a well recorded voice) — none on a take that is already
    # boomy, more on a thin one; Podcast 35 % on a normal take.
    low = tone.get("low", 0.0) if tone else 0.0
    auto["depth"] = round(_clamp(0.35 - 0.06 * low, 0, 0.7) * P.get("depth", 1.0) * (0 if low >= 4 or a.get("rumble", -60) >= -3 else 1) * 100)
    dp = (c["depth"] if c["depth"] is not None else auto["depth"]) / 100
    p["depth"] = round(_clamp(dp, 0, 1), 2)
    if p["depth"] > 0:
        p["depth_shelf"] = round(6.0 * p["depth"], 1)
        p["depth_bell"] = round(3.0 * p["depth"], 1)
        # the shelf + the existing body shelf together never above +7 dB
        p["low_shelf"] = round(min(p["low_shelf"], max(0.0, 7.0 - p["depth_shelf"])), 1)
        # mud: only what is really there is cut (a gentler, narrower dip), so the depth is not taken away again
        p["mud_cut"] = round(max(p["mud_cut"], -(1.0 + 0.5 * max(0.0, tone.get("mud", 0) if tone else 0.0))) if c["warmth"] is None or c["warmth"] >= 0 else p["mud_cut"], 1)
        p["mud_q"] = 1.8
        if p.get("expander"):  # the lift raises the room's low hum in the pauses a little: the expander takes it back
            p["expander_db"] = round(min(12.0, p["expander_db"] + 1.5 * p["depth"]), 1)
    else:
        p["depth_shelf"] = p["depth_bell"] = 0.0

    p["auto"] = auto
    p["controls"] = {key: c[key] for key in CONTROLS}  # None = Auto
    return p


def describe_plan(p: Dict[str, Any], backend: str = "") -> List[str]:
    m = lambda key: "" if (p.get("controls") or {}).get(key) in (None, 0.0) else " (manual)"  # noqa: E731
    out = [f"preset: {p['label']} · target {p['target_lufs']:g} LUFS · true peak ≤ {p.get('true_peak', DEFAULT_TP):g} dBTP"]
    if p["declip"]:
        out.append("declip the flattened peaks (adeclip)" + (" + smooth their streaks above 8 kHz" if p.get("declip_hf_nr") else ""))
    if p.get("wpe"):
        out.append(f"echo/room: WPE dereverb {round(p['dereverb'] * 100)}%{m('dereverb')}" + (f" + expander -{p['expander_db']:g} dB" if p["expander"] else ""))
    elif p["expander"]:
        out.append(f"pauses/room: expander -{p['expander_db']:g} dB{m('dereverb')}")
    if p["ml"]:
        out.append(f"AI voice isolation: {backend or 'ML'} · mix {round(p['strength'] * 100)}%" + (" (auto)" if p["strength_auto"] else " (manual)")
                   + (" + speech super-resolution" if p["restore"] else "") + (f" + residual denoise -{p['residual_nr']:g} dB" if p.get("residual_nr") else ""))
    else:
        out.append(f"denoise (ffmpeg afftdn): -{p['afftdn_nr']:g} dB{m('denoise')}, "
                   + (f"noise profile from {p['noise_profile']}" if p.get("noise_profile") else f"noise floor {p['afftdn_nf']:g} dBFS"))
    eq = [f"high-pass {p['highpass']} Hz{m('highpass')}", f"de-mud {p['mud_cut']:g} dB @ 300 Hz"]
    if p.get("chest_cut"):
        eq.append(f"chest {p['chest_cut']:g} dB @ 800 Hz")
    eq.append(f"presence {p['presence']:+g} dB @ 4 kHz{m('presence')}")
    if p.get("air"):
        eq.append(f"air {p['air']:+g} dB @ 10 kHz{m('air')}")
    if p.get("harsh_cut"):
        eq.append(f"de-harsh {p['harsh_cut']:g} dB @ 7.5 kHz")
    if p["low_shelf"]:
        eq.insert(1, f"body +{p['low_shelf']:g} dB @ 150 Hz{m('warmth')}")
    if p.get("depth_shelf"):
        eq.insert(1, f"depth {round(p['depth'] * 100)}%{m('depth')}: +{p['depth_shelf']:g} dB @ 120 Hz, +{p['depth_bell']:g} dB @ 200 Hz")
    out.append("EQ: " + ", ".join(eq))
    out.append(f"de-esser {round(p['deess'] * 100)}%{m('deess')} · " + (f"compressor {p['ratio']:g}:1" if p["ratio"] > 1 else "no compressor") + m("compress")
               + (" · leveller" if p["leveler"] else ""))
    v3 = []
    if p.get("hum_hz"):
        v3.append(f"hum {p['hum_hz']} Hz + harmonics -{p['hum_db']:g} dB{m('hum')}")
    if p.get("plosive"):
        v3.append(f"de-plosive {round(p['plosive'] * 100)}%{m('plosive')}")
    if p.get("repair"):
        v3.append(f"click/crackle repair {round(p['repair'] * 100)}%{m('repair')}")
    if p.get("leveler"):
        v3.append(f"level riding ≤ +{20 * math.log10(max(1.0, p.get('level_max', 2))):.0f} dB{m('level')}")
    if p.get("tube"):
        v3.append(f"tube warmth {round(p['tube'] * 100)}%{m('tube')}")
    if v3:
        out.append(" · ".join(v3))
    if p.get("breath_db") or p.get("declick"):
        out.append("breaths " + (f"-{p['breath_db']:g} dB" if p.get("breath_db") else "untouched") + (" · mouth-click repair" if p.get("declick") else "") + m("breath"))
    return out


# ================================================================================================ ffmpeg graphs
AFFTDN_DELAY = 1200  # afftdn delays its output by 25 ms (1200 samples at 48 kHz): padded and trimmed back into place


def _afftdn(opts: str) -> str:
    """afftdn, sample-aligned with its input (keeps A/V sync and the band split phase-true)."""
    return f"apad=pad_len={AFFTDN_DELAY},afftdn={opts},atrim=start_sample={AFFTDN_DELAY},asetpts=N/SR/TB"


def extract_filter(p: Dict[str, Any]) -> str:
    """Decode → 48 kHz mono float (+ declip) for the ML stage / the DSP chain."""
    f = [f"aresample={SR}", "aformat=sample_fmts=flt:channel_layouts=mono"]
    if p.get("declip"):
        f.append("adeclip=window=55:overlap=75:arorder=8:threshold=10:hsize=1000")
    if p.get("hum_stage") == "pre":
        f += hum_filters(p)  # optional: before the AI (measured: raises the AI's residual floor ~3 dB on a lav take)
    return ",".join(f)


def hum_filters(p: Dict[str, Any]) -> List[str]:
    """Mains hum: narrow notches on the fundamental and its harmonics up to ~1 kHz (depth from the Hum control)."""
    hz, db = p.get("hum_hz") or 0, p.get("hum_db") or 0
    if not hz or db <= 0:
        return []
    # up to 300 Hz only (6/5 harmonics): above that the notches would carve the voice's own harmonics; the AI / FFT
    # denoiser takes the rest. Narrower with each harmonic (the voice sits between them)
    kmax = p.get("hum_kmax") or 2  # fundamental + 2nd: measured best (more notches cost intelligibility, ESTOI)
    return [f"equalizer=f={hz * k}:t=q:w={p.get('hum_q', 30) + 6 * k}:g={-db * (1.0 if k <= 3 else 0.6):.1f}" for k in range(1, kmax + 1)]


def dsp_filter(p: Dict[str, Any], loudnorm: Optional[Dict[str, Any]] = None) -> str:
    """The podcast chain after the (ML) cleanup. ``loudnorm``: measured values of the first pass → linear second pass;
    None → first (measuring) pass, ``print_format=json``."""
    f: List[str] = []
    if p.get("declip_hf_nr"):  # band split (Linkwitz-Riley, sums flat) → adaptive afftdn on > 8 kHz → sum
        f.append(f"acrossover=split=8000:order=4th[vlo][vhi];[vhi]{_afftdn('nr=%g:nf=-60:tn=1' % p['declip_hf_nr'])}[vh2];"
                 "[vlo][vh2]amix=inputs=2:normalize=0")
    if p.get("afftdn_nr") and not p.get("noise_profile"):  # with a noise profile the FFT denoise ran before (profile_denoise)
        f.append(_afftdn(f"nr={p['afftdn_nr']:g}:nf={p['afftdn_nf']:g}"))  # fixed floor from the analysis (tn=1 tracking smears speech into the estimate)
    if p.get("residual_nr"):
        f.append(_afftdn(f"nr={p['residual_nr']:g}:nf=-70"))
    if p.get("hum_stage", "post") == "post":  # after the AI: the AI takes most hum, the notches take what is left
        f += hum_filters(p)
    f.append(f"highpass=f={p['highpass']}:poles=2")
    if p.get("pregain"):
        f.append(f"volume={p['pregain']:g}dB")
    if p.get("plosive", 0) > 0:  # p/b pops: a low shelf that dips only while the < 120 Hz band bursts (adaptive threshold)
        pl = p["plosive"]
        f.append(f"adynamicequalizer=dfrequency=60:dqfactor=0.7:dftype=lowpass:tfrequency=120:tqfactor=0.7:tftype=lowshelf"
                 f":attack=1:release=80:ratio={1 + 5 * pl:g}:range={1 + 8 * pl:g}:mode=cutabove:auto=adaptive")
    if p.get("declick"):  # mouth clicks / lip smacks / crackle: short impulsive bursts, repaired by AR interpolation
        f.append(f"adeclick=window=40:overlap=75:arorder=4:threshold={p.get('declick_th', _clamp(9 - 5 * p.get('breath', 0.3), 3, 8)):g}:burst=2")
    if p.get("low_shelf"):
        f.append(f"bass=g={p['low_shelf']:g}:f=150:w=0.7")
    if p.get("depth_shelf"):  # v4 depth: low shelf at 120 Hz + chest bell at 200 Hz …
        f.append(f"bass=g={p['depth_shelf']:g}:f=120:w=0.6")
        f.append(f"equalizer=f=200:t=q:w=1.0:g={p['depth_bell']:g}")
    f.append(f"equalizer=f=300:t=q:w={p.get('mud_q', 1.2):g}:g={p['mud_cut']:g}")
    if p.get("chest_cut"):
        f.append(f"equalizer=f=800:t=q:w=1.4:g={p['chest_cut']:g}")
    f.append(f"equalizer=f=4000:t=q:w=1.0:g={p['presence']:g}")
    if p.get("harsh_cut"):
        f.append(f"equalizer=f=7500:t=q:w=1.0:g={p['harsh_cut']:g}")
    if p.get("air"):
        f.append(f"treble=g={p['air']:g}:f=10000:w=0.5")
    if p.get("expander"):  # room-echo tails between words pulled down (range from the dereverb amount)
        f.append(f"agate=mode=downward:range={10 ** (-p.get('expander_db', 9) / 20):.3f}:threshold={10 ** (p.get('gate_db', -38) / 20):.5f}"
                 ":ratio=2:attack=5:release=150:knee=4")
    if p.get("deess_dyn", 0) > 0:  # split-band de-ess: dynamic cut on 5-9 kHz only while an s/sh sticks out
        dd = p["deess_dyn"]
        f.append(f"adynamicequalizer=dfrequency=6500:dqfactor=1.2:tfrequency=6500:tqfactor=0.9:attack=1:release=40"
                 f":ratio={1 + 3 * dd:g}:range={1 + 5 * dd:g}:mode=cutabove:auto=adaptive")
    if p.get("deess", 0) > 0:
        f.append(f"deesser=i={p['deess'] * (0.6 if p.get('deess_dyn') else 1):g}:m=0.5:f=0.5:s=o")
    if p.get("leveler"):  # slow rides of the level (head turns, distance to the lav) before the compressor
        f.append(f"dynaudnorm=f=500:g=31:p=0.5:m={p.get('level_max', 2 + 4 * p.get('compress', 0.5)):g}:r=0.25:s=12:t={10 ** (p.get('gate_db', -38) / 20):.5f}")
    if p.get("ratio", 1) > 1:  # soft knee, 15 ms attack keeps the consonants, 200 ms release → no pumping
        f.append(f"acompressor=threshold=-22dB:ratio={p['ratio']:g}:attack=15:release=200:knee=6:makeup=2")
    f += tube_filters(p)
    tp = p.get("true_peak", DEFAULT_TP)
    ln = f"loudnorm=I={p['target_lufs']:g}:TP={tp - 0.5:g}:LRA=11"
    if loudnorm:
        ln += (f":measured_I={loudnorm['input_i']}:measured_TP={loudnorm['input_tp']}:measured_LRA={loudnorm['input_lra']}"
               f":measured_thresh={loudnorm['input_thresh']}:offset={loudnorm['target_offset']}:linear=true")
        f.append(ln + ":print_format=summary")
        # true-peak safety: limit at 4× the sample rate (inter-sample peaks), then back to 48 kHz
        f.append(f"aresample={SR * 4}")
        f.append(f"alimiter=limit={tp - 0.3:g}dB:attack=3:release=60:level=disabled:latency=1")  # latency=1: no 3 ms shift
        f.append(f"aresample={SR}")
    else:
        f.append(ln + ":print_format=json")
    return ",".join(f)


def tube_filters(p: Dict[str, Any]) -> List[str]:
    """Gentle tube-style warmth: asymmetric tanh (mostly 2nd harmonic, unity slope at 0) + DC blocker + a little body."""
    t = p.get("tube", 0) or 0
    if t <= 0:
        return []
    d, b = 1 + 4 * t, 0.15
    th = math.tanh(d * b)
    expr = f"(tanh({d:g}*(val(0)+{b:g}))-{th:.6f})/({d:g}*{1 - th * th:.6f})"
    return [f"aeval='{expr}':c=same", "highpass=f=20:poles=2", f"equalizer=f=220:t=q:w=0.8:g={1.5 * t:.2f}"]


def limit_filter(tp: float, gain_db: float = 0.0) -> str:
    """Gain, then the true-peak limiter at 4× the sample rate (inter-sample peaks), sample-aligned (latency=1)."""
    return ",".join(([f"volume={gain_db:.3f}dB"] if abs(gain_db) > 1e-4 else []) + [
        f"aresample={SR * 4}", f"alimiter=limit={tp - 0.3:g}dB:attack=3:release=60:level=disabled:latency=1", f"aresample={SR}"])


def lock_loudness(wav: Path, target: float, tp: float, tmp: Path, tol: float = 0.1, max_passes: int = 3) -> Dict[str, Any]:
    """v3: loudnorm's linear pass can land 0.3-1 LU off (it falls back to dynamic mode when the gain would break the
    true-peak ceiling, and the limiter after it takes a little off). Measure the result and trim it with a plain gain +
    the oversampled limiter until it sits within ``tol`` LU of the target (in place). Gain only: timing never moves."""
    m = measure(wav)
    res: Dict[str, Any] = {"before": round(m["lufs"] - target, 2), "passes": 0, "lufs": m["lufs"], "true_peak": m["true_peak"]}
    gain = 0.0
    src = Path(wav).with_name(Path(wav).stem + ".prelock.wav")
    for i in range(max_passes):
        off = target - m["lufs"]
        if abs(off) <= tol and m["true_peak"] <= tp + 0.05:
            break
        if i == 0:
            shutil.copy2(wav, src)
        gain += off
        _run([_ffmpeg(), "-y", "-i", str(src), "-af", limit_filter(tp, gain), "-c:a", "pcm_f32le", str(wav)])
        m = measure(wav)
        res.update({"passes": i + 1, "lufs": m["lufs"], "true_peak": m["true_peak"]})
    return res


def parse_loudnorm_json(log: str) -> Dict[str, Any]:
    m = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", log, re.S)
    if not m:
        raise RuntimeError("loudnorm did not report its measurement")
    return json.loads(m[-1])


def blend_filter(strength: float) -> str:
    """[0] original (extracted), [1] ML output → ML·s + original·(1-s); both are sample-aligned 48 kHz mono."""
    s = round(_clamp(strength, 0.0, 1.0), 3)
    return f"[0:a][1:a]amix=inputs=2:weights={1 - s:g} {s:g}:normalize=0:duration=first[a]"


# ================================================================================================ Normalize only
# Gain to the target loudness and a true-peak safety net — nothing else touches the sound (no EQ, denoise, de-ess,
# compression, AI, no downmix, the sample rate kept). Two passes: measure the whole take, then one linear gain.
def norm_ceiling(true_peak: Any = NORM_TP) -> float:
    """The true-peak ceiling of Normalize only: the user's ceiling, but never above NORM_TP (-1.5 dBTP)."""
    return round(min(parse_true_peak(true_peak), NORM_TP), 1)


def measure_loudness(path: str | Path, start: float = 0.0, duration: Optional[float] = None) -> Dict[str, float]:
    """Integrated loudness (LUFS), loudness range and 4× oversampled true peak (dBTP) of the first audio stream, as it
    is (no resampling / downmix): EBU R128 ``ebur128``. Silence reads -70 LUFS."""
    cut = (["-ss", f"{start:.3f}"] if start > 0 else []) + (["-t", f"{duration:.3f}"] if duration else [])
    r = _run([_ffmpeg(), "-hide_banner", "-nostats", *cut, "-i", str(path), "-map", "0:a:0", "-vn",
              "-af", "ebur128=peak=true:framelog=quiet", "-f", "null", "-"])
    m = parse_ebur128(r.stderr)
    return {"lufs": round(m["lufs"], 2), "true_peak": round(m["true_peak"], 2), "lra": round(m["lra"], 1)}


ONE_SIDE_DB = 20.0  # a stereo channel this much quieter than the other = the empty input of a one-mic interface


def voice_side(path: str | Path, seconds: float = 120.0) -> str:
    """A stereo take with the voice on ONE side only (a mic on input 1 of a two-input interface, recorded as the
    system gave it): "c0" / "c1" = read the voice from that channel — a mono mix would lose 3-6 dB and add the empty
    input's hiss, and a stereo file would play the podcast in one ear. "" = mono, or both sides carry the voice.
    (Takes recorded with the lossless voice are already mono: the Studio picks the side at Stop — raw_voice.py.)"""
    r = subprocess.run([_ffprobe(), "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True)
    try:
        if int((r.stdout or "1").strip().splitlines()[0]) != 2:
            return ""
    except (ValueError, IndexError):
        return ""
    r = _run([_ffmpeg(), "-hide_banner", "-nostats", "-t", f"{seconds:g}", "-i", str(path), "-map", "0:a:0", "-vn",
              "-af", "astats=measure_perchannel=RMS_level:measure_overall=none", "-f", "null", "-"])
    import re
    lv = [float(x) if x not in ("-inf", "inf", "nan") else -200.0 for x in re.findall(r"RMS level dB:\s*(-?inf|-?[\d.]+)", r.stderr)]
    if len(lv) < 2:
        return ""
    if lv[0] - lv[1] >= ONE_SIDE_DB:
        return "c0"
    if lv[1] - lv[0] >= ONE_SIDE_DB:
        return "c1"
    return ""


def audio_rate(path: str | Path) -> int:
    """Sample rate of the first audio stream (48000 when ffprobe cannot tell)."""
    r = subprocess.run([_ffprobe(), "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=sample_rate", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True)
    try:
        return int(float((r.stdout or "").strip().splitlines()[0]))
    except (ValueError, IndexError):
        return SR


def normalize_plan(measured: Dict[str, Any], target_lufs: Any = DEFAULT_LUFS, true_peak: Any = NORM_TP) -> Dict[str, Any]:
    """The whole decision of Normalize only (pure, unit-tested): one gain = target - measured loudness; the limiter
    only when that gain would lift the measured true peak over the ceiling. Silence (≤ -70 LUFS) is left alone."""
    target = round(_clamp(_f(target_lufs, DEFAULT_LUFS), *LUFS_RANGE), 1)
    ceil = norm_ceiling(true_peak)
    lufs, tp = _f(measured.get("lufs"), -70.0), _f(measured.get("true_peak"), -70.0)
    silent = lufs <= -69.9
    gain = 0.0 if silent else _clamp(target - lufs, -NORM_GAIN_MAX, NORM_GAIN_MAX)
    predicted = tp + gain
    limiter = (not silent) and predicted > ceil
    return {"preset": NORMALIZE, "label": NORMALIZE_LABEL, "target_lufs": target, "true_peak": ceil,
            "input_lufs": round(lufs, 2), "input_true_peak": round(tp, 2), "gain_db": round(gain, 2),
            "predicted_true_peak": round(min(predicted, ceil) if limiter else predicted, 2),
            "limiter": limiter, "limited_db": round(max(0.0, predicted - ceil), 2), "silent": silent,
            "gain_capped": (not silent) and abs(target - lufs) > NORM_GAIN_MAX, "ml": False}


def normalize_filter(np_: Dict[str, Any], sample_rate: int = SR, gain_db: Optional[float] = None) -> str:
    """The ffmpeg chain of Normalize only: ``volume`` (one linear gain) and — only when the plan says so — a
    look-ahead true-peak limiter at 4× the sample rate (inter-sample peaks), back to the take's own rate,
    sample-aligned (``latency=1``), no make-up gain. Nothing else."""
    g = np_["gain_db"] if gain_db is None else gain_db
    f = [f"volume={g:.3f}dB:precision=double"]
    if np_.get("limiter"):
        sr = int(sample_rate) or SR
        f += [f"aresample={sr * 4}",
              f"alimiter=limit={np_['true_peak'] - 0.3:g}dB:attack=5:release=50:level=disabled:latency=1",
              f"aresample={sr}"]
    return ",".join(f)


def describe_normalize(np_: Dict[str, Any]) -> List[str]:
    if np_.get("silent"):
        return ["normalize only: the take is silent (≤ -70 LUFS) — left as it is"]
    out = [f"normalize only: {np_['input_lufs']:g} LUFS → {np_['target_lufs']:g} LUFS = gain {np_['gain_db']:+.2f} dB "
           f"(no EQ, denoise, de-ess or compression)"]
    if np_.get("gain_capped"):
        out.append(f"gain capped at ±{NORM_GAIN_MAX:g} dB (the take is nearly silent — is the mic muted?)")
    out.append(f"true peak {np_['input_true_peak']:g} → " + (
        f"{np_['input_true_peak'] + np_['gain_db']:.1f} dBTP would pass the {np_['true_peak']:g} dBTP ceiling: "
        f"a transparent true-peak limiter catches the top {np_['limited_db']:.1f} dB of the loudest peaks only"
        if np_.get("limiter") else f"{np_['predicted_true_peak']:.1f} dBTP (under the {np_['true_peak']:g} dBTP ceiling: gain only, no limiter)"))
    return out


def _render_norm(src: Path, wav: Path, np_: Dict[str, Any], sr: int, cut: List[str], gain_db: Optional[float] = None) -> None:
    _run([_ffmpeg(), "-y", *cut, "-i", str(src), "-map", "0:a:0", "-vn", "-af", normalize_filter(np_, sr, gain_db),
          "-c:a", "pcm_f32le", str(wav)])


def normalize_only(src: str | Path, out: Optional[str | Path] = None, *, target_lufs: Any = DEFAULT_LUFS, true_peak: Any = NORM_TP,
                   start: float = 0.0, duration: Optional[float] = None, log: Optional[Log] = None,
                   measured: Optional[Dict[str, Any]] = None, audio_bitrate: Optional[str] = None,
                   **_ignored: Any) -> Dict[str, Any]:
    """Normalize only: the take's loudness moved to ``target_lufs`` with one gain (+ the true-peak limiter only when
    needed); a video stream is copied. ``measured``: the take's loudness when already known (a cached scan).
    Returns a report shaped like ``enhance``'s."""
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
    side = voice_side(s)
    src_in = s
    if side:  # a one-sided stereo take: its voiced channel, mono (else the podcast plays in one ear, 3 LU too quiet)
        say(f"      the voice is on the {'left' if side == 'c0' else 'right'} channel only (empty second input): using that channel, mono")
    say("[1/3] measuring the loudness (EBU R128, true peak) …")
    tmp_side = None
    if side:
        tmp_side = Path(tempfile.mkdtemp(prefix="kh-voice-side-"))
        src_in = tmp_side / "voice.wav"
        _run([_ffmpeg(), "-y", "-i", str(s), "-map", "0:a:0", "-vn", "-af", f"pan=mono|c0={side}", "-c:a", "pcm_f32le", str(src_in)])
        measured = None
    m = dict(measured) if measured else measure_loudness(src_in, start, duration)
    np_ = normalize_plan(m, target_lufs, true_peak)
    for line in describe_normalize(np_):
        say("      " + line)
    sr = audio_rate(s)
    a = {"lufs": m["lufs"], "true_peak": m["true_peak"], "lra": m.get("lra", 0.0), "notes": describe_normalize(np_)}
    with tempfile.TemporaryDirectory(prefix="kh-voice-norm-") as tmpd:
        wav = Path(tmpd) / "normalized.wav"
        say("[2/3] applying the gain" + (" + true-peak limiter" if np_["limiter"] else "") + " …")
        _render_norm(src_in, wav, np_, sr, cut)
        after = measure_loudness(wav)
        gain = np_["gain_db"]
        # the limiter takes a hair off the loudness: one or two plain trims put it back on target (gain only, at most
        # 1 dB over the plan; when the loud part IS the peaks the limiter holds, more gain cannot help → stop)
        for _ in range(2):
            if np_["silent"] or np_["gain_capped"] or abs(after["lufs"] - np_["target_lufs"]) <= 0.1:
                break
            trial = _clamp(gain + np_["target_lufs"] - after["lufs"], np_["gain_db"] - 1.0, np_["gain_db"] + 1.0)
            if abs(trial - gain) < 0.05:
                break
            before_lufs, gain = after["lufs"], trial
            _render_norm(src_in, wav, np_, sr, cut, gain)
            after = measure_loudness(wav)
            if abs(after["lufs"] - before_lufs) < 0.05:
                break
        np_["applied_gain_db"] = round(gain, 2)
        say("[3/3] writing " + dst.name + (" (video copied, not re-encoded)" if has_video else "") + " …")
        dst.parent.mkdir(parents=True, exist_ok=True)
        part = dst.with_name(dst.stem + ".partial" + dst.suffix)
        if has_video:
            off = audio_offset(s)
            itso = ["-itsoffset", f"{off:.6f}"] if abs(off) > 0.0005 else []
            _run([_ffmpeg(), "-y", "-i", str(s), *itso, "-i", str(wav), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                  *audio_codec_args(dst, audio_bitrate), "-ar", str(sr), "-map_metadata", "0", "-movflags", "+faststart", str(part)])
        else:
            _run([_ffmpeg(), "-y", "-i", str(wav), *audio_codec_args(dst, audio_bitrate), "-ar", str(sr), str(part)])
        os.replace(part, dst)
    if tmp_side:
        shutil.rmtree(tmp_side, ignore_errors=True)
    if dst.suffix.lower() not in (".wav", ".flac"):  # a lossy encode can move the true peak a little: report the file
        after = measure_loudness(dst)
    rep = {"ok": True, "in": str(s), "out": str(dst), "video_copied": has_video, "analysis": a, "plan": np_, "ml": None,
           "worker": None, "fallback": None, "after": after, "seconds": round(time.time() - t0, 1)}
    say(f"✓ {dst.name}: {after['lufs']:.1f} LUFS · true peak {after['true_peak']:.1f} dBTP (was {m['lufs']:.1f} LUFS · "
        f"{m['true_peak']:.1f} dBTP) · {rep['seconds']} s")
    return rep


def scan_take(path: str | Path, seconds: float = PREVIEW_SECONDS) -> Dict[str, Any]:
    """ONE decode of the whole take: its loudness + true peak (what Normalize only measures) and the start of the
    ``seconds`` with the most speech (where the preview plays from)."""
    src = Path(path).resolve()
    with tempfile.TemporaryDirectory(prefix="kh-voice-scan-") as tmp:
        r = _run([_ffmpeg(), "-hide_banner", "-nostats", "-i", str(src), "-filter_complex",
                  "[0:a:0]asplit=2[e][s];[e]ebur128=peak=true:framelog=quiet[eo];"
                  "[s]aresample=16000,aformat=sample_fmts=flt:channel_layouts=mono,asetnsamples=n=320:p=0,"
                  "astats=metadata=1:reset=1:measure_perchannel=none:measure_overall=RMS_level,ametadata=mode=print:file=f.txt[so]",
                  "-map", "[eo]", "-f", "null", "-", "-map", "[so]", "-f", "null", "-"], cwd=tmp)
        lv = parse_frame_levels((Path(tmp) / "f.txt").read_text(encoding="utf-8", errors="replace"))
    m = parse_ebur128(r.stderr)
    dur = round(len(lv) * 0.02, 2)  # 320 samples at 16 kHz = 20 ms, the same frame as best_window counts in
    return {"lufs": round(m["lufs"], 2), "true_peak": round(m["true_peak"], 2), "lra": round(m["lra"], 1),
            "duration": dur, "speech_start": best_window(lv, seconds), "seconds": seconds}


def normalize_preview(src: str | Path, out_dir: str | Path, *, start: Optional[float] = None, seconds: float = PREVIEW_SECONDS,
                      target_lufs: Any = DEFAULT_LUFS, true_peak: Any = NORM_TP, scan: Optional[Dict[str, Any]] = None,
                      stem: str = "", log: Optional[Log] = None) -> Dict[str, Any]:
    """Instant A/B of Normalize only: ``seconds`` of the take from ``start`` (None = the part with the most speech),
    as <stem>.orig.wav (untouched) and <stem>.norm.wav (the WHOLE take's gain + limiter applied — exactly what the
    export does to that stretch), both measured. Only the excerpt is decoded and written; ``scan`` (the whole take's
    loudness, see ``scan_take``) is measured once when not given."""
    say = log or (lambda m: None)
    s = Path(src).resolve()
    d = Path(out_dir).resolve()
    d.mkdir(parents=True, exist_ok=True)
    seconds = round(_clamp(_f(seconds, PREVIEW_SECONDS), 3.0, 60.0), 2)
    sc = scan or scan_take(s, seconds)
    dur = _f(sc.get("duration"), 0.0)
    if start is None:  # the part with the most speech (it always fits)
        t = _clamp(_f(sc.get("speech_start"), 0.0), 0.0, max(0.0, dur - seconds)) if dur else 0.0
    else:  # the second the user chose is kept; near the end the excerpt gets shorter (≥ 3 s)
        t = _clamp(_f(start, 0.0), 0.0, max(0.0, dur - 3.0)) if dur else max(0.0, _f(start, 0.0))
    t = round(t, 2)
    seconds = round(min(seconds, dur - t), 2) if dur and dur - t > 0.5 else seconds
    np_ = normalize_plan(sc, target_lufs, true_peak)
    sr = audio_rate(s)
    stem = stem or s.stem
    orig, norm = d / f"{stem}.orig.wav", d / f"{stem}.norm.wav"
    say(f"normalize preview: {seconds:g} s from {t:.1f} s · gain {np_['gain_db']:+.2f} dB" + (" + limiter" if np_["limiter"] else ""))
    _run([_ffmpeg(), "-y", "-ss", f"{t:.3f}", "-t", f"{seconds:.3f}", "-i", str(s), "-filter_complex",
          f"[0:a:0]asplit=2[o][n];[n]{normalize_filter(np_, sr)}[nn]",
          "-map", "[o]", "-c:a", "pcm_s24le", str(orig), "-map", "[nn]", "-c:a", "pcm_s24le", str(norm)])
    return {"start": t, "seconds": seconds, "original": str(orig), "normalized": str(norm), "plan": np_,
            "take": {k: sc.get(k) for k in ("lufs", "true_peak", "lra", "duration")},
            "before": measure_loudness(orig), "after": measure_loudness(norm), "notes": describe_normalize(np_)}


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
        if j.get("backends") or j.get("dereverb"):  # AI models, or at least the numpy tools (WPE dereverb, breaths)
            found = dict(j, python=py)
            break
    _ML_CACHE.clear(); _ML_CACHE.update(found)
    return _ML_CACHE


def run_ml(src: Path, dst: Path, backend: str = "auto", device: str = "auto", strength: float = 1.0, restore: bool = False,
           ml: Optional[Dict[str, Any]] = None, *, mix: Optional[float] = None, dereverb: float = 0.0, taps: int = 12,
           breath_db: float = 0.0) -> Dict[str, Any]:
    """The voice worker: [WPE dereverb] → [AI isolation (backend 'none' = skip) → blended with the dereverbed input by
    ``mix``] → [breath ducking]. Output sample-aligned with the input."""
    ml = ml or find_ml()
    if not ml.get("python"):
        raise RuntimeError("no ML voice backend installed")
    args = [ml["python"], "-m", "khordegir.voice_ml", str(src), str(dst), "--backend", backend, "--device", device, "--strength", f"{strength:g}"]
    if restore:
        args.append("--restore")
    if mix is not None:
        args += ["--mix", f"{mix:g}"]
    if dereverb > 0:
        args += ["--dereverb", f"{dereverb:g}", "--taps", str(int(taps))]
    if breath_db > 0:
        args += ["--breath-db", f"{breath_db:g}"]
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


def audio_codec_args(out: Path, bitrate: Optional[str] = None) -> List[str]:
    """``bitrate``: the AAC rate of a video / .m4a out (None = 256k; Smallest upload passes 128k)."""
    ext = out.suffix.lower()
    if ext == ".wav":
        return ["-c:a", "pcm_s24le"]
    if ext == ".flac":
        return ["-c:a", "flac"]
    if ext == ".mp3":
        return ["-c:a", "libmp3lame", "-b:a", "256k"]
    if ext in (".webm", ".ogg", ".opus"):
        return ["-c:a", "libopus", "-b:a", "192k"]
    return ["-c:a", "aac", "-b:a", bitrate or "256k"]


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


# ================================================================================================ room tone / noise profile
# Without AI the FFT denoiser (afftdn) works far better from a *sampled* noise profile than from a flat noise-floor
# guess: on a 17 s synthetic lav take (fan noise + 2.8 kHz whine, SNR ≈ 29 dB) the pauses drop to -54.9 dBFS instead of
# -46.2 dBFS and the speech segmental SNR rises 23.8 → 26.9 dB at the same -26 dB setting (tests/test_podcast_voice.py).
# The profile comes from the room tone recorded by Studio → Record → Sound check (``room-tone*.wav`` next to the takes),
# else from the take's own longest pause. afftdn adapts the profile's level, so a gain change after the sound check is
# harmless (±20 dB measured: same result).
ROOM_TONE_GLOB = "room-tone*.wav"
ROOM_TONE_WINDOW = (-3600.0, 12 * 3600.0)  # a sound check up to 12 h before the take (or 1 h after it) counts
PROFILE_MIN_S, PROFILE_MAX_S = 0.4, 4.0


def find_room_tone(src: str | Path) -> Optional[Path]:
    """The room tone recorded for this take: the sidecar's ``room_tone`` (Studio writes the last sound check's file),
    else the newest ``room-tone*.wav`` in the take's folder recorded within ROOM_TONE_WINDOW of the take."""
    s = Path(src).resolve()
    d = s.parent
    side = s.with_name(s.stem + ".beats.json")
    try:
        name = json.loads(side.read_text(encoding="utf-8")).get("room_tone") if side.is_file() else None
    except (OSError, ValueError):
        name = None
    if name and (d / Path(str(name)).name).is_file():
        return d / Path(str(name)).name
    try:
        t = s.stat().st_mtime
    except OSError:
        return None
    best: Optional[Tuple[float, Path]] = None
    for f in d.glob(ROOM_TONE_GLOB):
        age = t - f.stat().st_mtime  # > 0: the room tone is older than the take
        if ROOM_TONE_WINDOW[0] <= age <= ROOM_TONE_WINDOW[1] and (best is None or abs(age) < best[0]):
            best = (abs(age), f)
    return best[1] if best else None


def frame_levels(path: str | Path) -> List[float]:
    """RMS level (dBFS) of every 20 ms frame of the first audio stream, mono at 48 kHz."""
    with tempfile.TemporaryDirectory(prefix="kh-voice-lv-") as tmp:
        _run([_ffmpeg(), "-hide_banner", "-nostats", "-i", str(Path(path).resolve()), "-filter_complex",
              f"[0:a:0]aresample={SR},aformat=channel_layouts=mono,asetnsamples=n={FRAME}:p=0,astats=metadata=1:reset=1:measure_perchannel=none:measure_overall=RMS_level,"
              "ametadata=mode=print:file=f.txt[out]", "-map", "[out]", "-f", "null", "-"], cwd=tmp)
        return parse_frame_levels((Path(tmp) / "f.txt").read_text(encoding="utf-8", errors="replace"))


def quiet_stretch(levels: List[float], min_s: float = PROFILE_MIN_S, max_s: float = PROFILE_MAX_S) -> Optional[Tuple[float, float]]:
    """(start, duration) in seconds of the longest pause in a take: frames within 4 dB of its noise floor (5th
    percentile) and ≥ 12 dB under the speech (95th), 60 ms kept clear of the words on both sides (pure: unit-tested).
    A real room's noise (a fan, hiss, a whine) swings a few dB from one 20 ms frame to the next, so a blip of ≤ 60 ms
    (3 frames) above that line but still ≥ 12 dB under the speech, with pause on both sides, stays part of the pause —
    no word is that short. Without this, a perfectly good 2 s pause broken by single noisy frames gave no profile.
    None when no pause is long enough."""
    live = [x for x in levels if x > -110]
    if len(live) < 20:
        return None
    noise, speech = _pct(live, 5), _pct(live, 95)
    top = min(noise + 4, speech - 12)
    edge = 3  # 60 ms
    quiet = [-110 < x <= top for x in levels]
    i, n_lv = 0, len(levels)
    while i < n_lv:
        if quiet[i]:
            i += 1
            continue
        j = i
        while j < n_lv and not quiet[j]:
            j += 1
        if 0 < i and j < n_lv and j - i <= edge and all(-110 < levels[k] <= speech - 12 for k in range(i, j)):
            for k in range(i, j):
                quiet[k] = True
        i = j
    best, run, start = (0, 0), 0, 0
    for i, q in enumerate(quiet + [False]):
        if q:
            if not run:
                start = i
            run += 1
        else:
            if run > best[1]:
                best = (start, run)
            run = 0
    n = best[1] - 2 * edge
    if n * FRAME / SR < min_s:
        return None
    return round((best[0] + edge) * FRAME / SR, 3), round(min(n * FRAME / SR, max_s), 3)


def profile_filter(n: int, nr: float, nf: float) -> str:
    """[0] = noise profile (``n`` samples, 48 kHz mono), [1] = the voice: afftdn learns the profile while it plays,
    then denoises the voice; the profile is cut off again sample-exactly (A/V sync kept)."""
    secs = n / SR
    stop = max(0.05, secs - 0.05)
    return (f"[0][1]concat=n=2:v=0:a=1,asendcmd=c='0.0 afftdn sn start\\;{stop:.3f} afftdn sn stop',"
            f"{_afftdn(f'nr={nr:g}:nf={nf:g}')},atrim=start_sample={n},asetpts=N/SR/TB")


def noise_profile(src: Path, stage_in: Path, tmp: Path, room_tone: Any, a: Dict[str, Any]) -> Optional[Tuple[Path, int, str]]:
    """Write the noise profile for ``stage_in`` (48 kHz mono float) → (wav, samples, where it came from) or None.
    ``room_tone``: None = find it next to ``src``, False = only the take's own pause, a path = that file."""
    prof = tmp / "profile.wav"
    rt = None if room_tone is False else (Path(room_tone) if room_tone not in (None, True, "", "auto") else find_room_tone(src))
    if rt is not None and Path(rt).is_file():
        try:
            lv = frame_levels(rt)
            live = [x for x in lv if x > -110]
            # a room tone that is louder than the take's pauses + 15 dB holds speech or a bump, not the room
            if len(live) * FRAME / SR >= PROFILE_MIN_S + 0.2 and _pct(live, 90) <= a.get("noise_floor", -60.0) + 15:
                _run([_ffmpeg(), "-y", "-i", str(rt), "-map", "0:a:0", "-af",
                      f"aresample={SR},aformat=sample_fmts=flt:channel_layouts=mono,atrim=start=0.1:duration={PROFILE_MAX_S:g},asetpts=N/SR/TB",
                      "-c:a", "pcm_f32le", str(prof)])
                n = int(round(probe_streams(prof)["duration"] * SR))
                if n >= PROFILE_MIN_S * SR:
                    return prof, n, f"the room tone ({Path(rt).name})"
        except (RuntimeError, OSError):
            pass
    q = quiet_stretch(frame_levels(stage_in))
    if not q:
        return None
    t0, dur = q
    n = int(round(dur * SR))
    _run([_ffmpeg(), "-y", "-i", str(stage_in), "-af", f"atrim=start_sample={int(round(t0 * SR))}:end_sample={int(round(t0 * SR)) + n},asetpts=N/SR/TB",
          "-c:a", "pcm_f32le", str(prof)])
    return prof, n, f"the take's own pause at {t0:.1f} s ({dur:.1f} s)"


def enhance(src: str | Path, out: Optional[str | Path] = None, *, preset: str = DEFAULT_PRESET, strength: Any = None,
            target_lufs: float = DEFAULT_LUFS, backend: str = "auto", device: str = "auto", start: float = 0.0,
            duration: Optional[float] = None, log: Optional[Log] = None, keep_temp: bool = False,
            controls: Optional[Dict[str, Any]] = None, true_peak: Any = DEFAULT_TP, room_tone: Any = None,
            audio_bitrate: Optional[str] = None) -> Dict[str, Any]:
    """Enhance the voice of ``src`` (video or audio). Video is stream-copied; returns the report dict.

    ``controls``: per-stage settings (see CONTROLS; missing/"auto" = Auto from the analysis); ``true_peak``: ceiling.
    ``room_tone``: noise profile for the FFT denoiser when no AI runs — None = the sound check's room tone next to the
    take (``find_room_tone``) or else the take's own longest pause, a path = that file, False = no profile (v3 behaviour).

    ``backend``: auto | isolator | mossformer2 | dsp (no AI; WPE dereverb / breaths still run when installed). ``start``/``duration`` cut a piece
    (the A/B preview). ``preset`` "normalize": Normalize only (``normalize_only``: gain + true-peak safety, nothing else)."""
    if preset == NORMALIZE:
        return normalize_only(src, out, target_lufs=target_lufs, true_peak=true_peak, start=start, duration=duration, log=log,
                              audio_bitrate=audio_bitrate)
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
        side = voice_side(s)
        if piece or side:  # analyse exactly what is processed (a one-sided stereo take: its voiced channel only)
            source = tmp / "piece.wav"
            _run([_ffmpeg(), "-y", *cut, "-i", str(s), "-map", "0:a:0", "-vn", *(["-af", f"pan=mono|c0={side}"] if side else []),
                  "-c:a", "pcm_f32le", str(source)])
            if side:
                say(f"      the voice is on the {'left' if side == 'c0' else 'right'} channel only (empty second input): using that channel")
        say("[1/5] analysing the recording …")
        a = analyze(source)
        for n in a["notes"]:
            say("      " + n)
        ml_info: Dict[str, Any] = find_ml()
        reason = ""
        use_ml = bool(ml_info.get("python") and ml_info.get("backends")) and backend != "dsp"
        if backend != "dsp" and not use_ml:
            reason = ml_info.get("reason") or "no ML voice backend installed (run: bash khordegir-studio/install-voice.sh)"
        tools = {"dereverb": bool(ml_info.get("python") and ml_info.get("dereverb")), "breath": bool(ml_info.get("python") and ml_info.get("breath"))}
        mk = lambda ml_on: plan(a, preset, strength, target_lufs, ml=ml_on, controls=controls, true_peak=true_peak, tools=tools)  # noqa: E731
        p = mk(use_ml)
        clean = tmp / "clean.wav"
        say("[2/5] extracting the voice at 48 kHz" + (" + declipping" if p["declip"] else "") + " …")
        _run([_ffmpeg(), "-y", "-i", str(source), "-map", "0:a:0", "-vn", "-af", extract_filter(p), "-c:a", "pcm_f32le", str(clean)])
        ml_res: Dict[str, Any] = {}
        stage_in = clean
        worker = use_ml or p["wpe"] or p["breath_db"] > 0
        if worker:
            gpu = f"GPU {ml_info.get('gpu')}" if ml_info.get("cuda") and device != "cpu" else "CPU"
            name = "none"
            if use_ml:
                name = backend if backend not in ("auto", "dsp") else ("isolator" if ml_info.get("isolator_fast") and "isolator" in ml_info["backends"] else ml_info["backends"][0])
            what = ([f"WPE dereverb {round(p['dereverb'] * 100)}%"] if p["wpe"] else []) + ([f"AI voice isolation ({name})"] if use_ml else []) \
                + ([f"breaths -{p['breath_db']:g} dB"] if p["breath_db"] else [])
            say(f"[3/5] voice worker on the {gpu}: " + " → ".join(what) + " …")
            iso = tmp / "isolated.wav"
            try:
                ml_res = run_ml(clean, iso, name if use_ml else "none", device, p["strength"], p["restore"], ml_info,
                                mix=p["strength"] if use_ml else None, dereverb=p["dereverb"] if p["wpe"] else 0.0,
                                taps=p["wpe_taps"], breath_db=p["breath_db"])
                say(f"      {ml_res.get('license') or 'numpy tools'} · {ml_res.get('device')} · {ml_res.get('seconds')} s for {ml_res.get('audio_seconds')} s of audio"
                    + (" · super-resolution ✓" if ml_res.get("restored") else "") + (f" · {ml_res['breaths']} breaths ducked" if ml_res.get("breaths") else ""))
                stage_in = iso
            except RuntimeError as e:
                reason = f"ML stage failed ({str(e)[:300]}) — used the ffmpeg denoiser instead"
                use_ml = False
                tools = {"dereverb": False, "breath": False}
                p = mk(False)
                ml_res = {}
        if not use_ml:
            say("[3/5] " + ("DSP only (ffmpeg afftdn)" + (f": {reason}" if reason else "")))
            if p.get("afftdn_nr") and room_tone is not False:
                try:
                    prof = noise_profile(s, stage_in, tmp, room_tone, a)
                except RuntimeError:
                    prof = None
                if prof:
                    dn = tmp / "denoised.wav"
                    _run([_ffmpeg(), "-y", "-i", str(prof[0]), "-i", str(stage_in), "-filter_complex",
                          profile_filter(prof[1], p["afftdn_nr"], p["afftdn_nf"]), "-c:a", "pcm_f32le", str(dn)])
                    stage_in = dn
                    # what the profile denoise really left in the pauses → the expander / leveller thresholds follow it
                    lv = [x for x in frame_levels(dn) if x > -110]
                    if lv:
                        p = plan(dict(a, residual_floor=_pct(lv, 10)), preset, strength, target_lufs, ml=False, controls=controls,
                                 true_peak=true_peak, tools=tools)
                        p["residual_measured"] = round(_pct(lv, 10), 1)
                    p["noise_profile"] = prof[2]
        for line in describe_plan(p, ml_res.get("license", "")):
            say("      " + line)
        say(f"[4/5] podcast chain + loudness (pass 1: measure) …")
        r1 = _run([_ffmpeg(), "-hide_banner", "-nostats", "-i", str(stage_in), "-af", dsp_filter(p), "-f", "null", "-"])
        meas = parse_loudnorm_json(r1.stderr)
        say("      pass 2: normalise to %g LUFS …" % p["target_lufs"])
        final_wav = tmp / "final.wav"
        _run([_ffmpeg(), "-y", "-i", str(stage_in), "-af", dsp_filter(p, meas), "-c:a", "pcm_f32le", str(final_wav)])
        trim = lock_loudness(final_wav, p["target_lufs"], p.get("true_peak", DEFAULT_TP), tmp)
        if trim.get("passes"):
            say(f"      loudness lock: {trim['before']:+.2f} LU off → {trim['lufs']:.2f} LUFS · {trim['true_peak']:.2f} dBTP ({trim['passes']} trim pass{'es' if trim['passes'] > 1 else ''})")
        say("[5/5] writing " + dst.name + (" (video copied, not re-encoded)" if has_video else "") + " …")
        dst.parent.mkdir(parents=True, exist_ok=True)
        part = dst.with_name(dst.stem + ".partial" + dst.suffix)
        if has_video:
            off = audio_offset(s)
            itso = ["-itsoffset", f"{off:.6f}"] if abs(off) > 0.0005 else []
            _run([_ffmpeg(), "-y", "-i", str(s), *itso, "-i", str(final_wav), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                  *audio_codec_args(dst, audio_bitrate), "-ac", "2", "-ar", str(SR), "-map_metadata", "0", "-movflags", "+faststart", str(part)])
        else:
            _run([_ffmpeg(), "-y", "-i", str(final_wav), *audio_codec_args(dst, audio_bitrate), "-ar", str(SR), str(part)])
        os.replace(part, dst)
        if keep_temp:
            shutil.copy2(stage_in, dst.with_name(dst.stem + ".cleaned.wav"))
    after = measure(dst)
    rep = {"ok": True, "in": str(s), "out": str(dst), "video_copied": has_video, "analysis": a, "plan": p,
           "ml": {k: ml_res.get(k) for k in ("backend", "license", "device", "gpu", "restored", "seconds", "dereverb", "breaths")} if ml_res.get("backend") not in (None, "none") else None,
           "worker": {k: ml_res.get(k) for k in ("dereverb", "breaths", "seconds")} if ml_res else None,
           "fallback": reason or None, "noise_profile": p.get("noise_profile"), "after": after, "seconds": round(time.time() - t0, 1)}
    say(f"✓ {dst.name}: {after['lufs']:.1f} LUFS · true peak {after['true_peak']:.1f} dBTP · noise floor {after['noise_floor']:.0f} dBFS "
        f"(was {a['noise_floor']:.0f}) · SNR ≈ {after['snr']:.0f} dB (was {a['snr']:.0f}) · {rep['seconds']} s")
    return rep


def enhance_job(src: str | Path, out: Optional[str | Path] = None, *, resume: bool = True, only: Optional[str] = None,
                log: Optional[Log] = None, progress: Optional[Callable[[Dict[str, Any]], None]] = None,
                argv: Optional[List[str]] = None, **kw: Any) -> Dict[str, Any]:
    """``enhance`` as a RESUMABLE job (steps.py): ``voice`` (analyse + clean-up + loudness → the finished voice as WAV,
    content-cached: the same take with the same settings is never enhanced twice) then ``mux`` (the video stream-copied
    with the new voice, or the audio file encoded). A crash in the mux keeps the enhanced voice; a changed setting
    reruns the voice and the mux only."""
    from . import steps as _steps
    s = Path(src).resolve()
    if not s.is_file():
        raise FileNotFoundError(s)
    info = probe_streams(s)
    if not info["audio"]:
        raise ValueError(f"{s.name} has no audio stream")
    dst = Path(out).resolve() if out else default_out(s, bool(info["video"]))
    if dst == s:
        raise ValueError("the output would overwrite the input — pick another -o")
    has_video = bool(info["video"]) and dst.suffix.lower() in VIDEO_EXTS
    say = log or (lambda m: None)
    opts = {k: v for k, v in kw.items() if k in ("preset", "strength", "target_lufs", "backend", "controls", "true_peak")}
    job = _steps.Job("voice-" + _steps.stable_hash({"in": str(s), "out": str(dst)})[:12], dst.parent, kind="voice",
                     title=f"Podcast voice · {s.name}", log=say, progress=progress, argv=argv, parallel=1)

    def voice(ctx) -> Dict[str, Any]:
        rep = enhance(s, ctx.out("wav"), log=say, **{k: v for k, v in kw.items() if k != "keep_temp"})
        rep.pop("out", None)
        return rep

    def mux(ctx) -> Dict[str, Any]:
        wav = ctx.output("voice", "wav")
        o = ctx.out("out")
        say("writing " + dst.name + (" (video copied, not re-encoded)" if has_video else "") + " …")
        if has_video:
            off = audio_offset(s)
            itso = ["-itsoffset", f"{off:.6f}"] if abs(off) > 0.0005 else []
            _run([_ffmpeg(), "-y", "-i", str(s), *itso, "-i", str(wav), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                  *audio_codec_args(dst), "-ac", "2", "-ar", str(SR), "-map_metadata", "0", "-movflags", "+faststart", str(o)])
        else:
            _run([_ffmpeg(), "-y", "-i", str(wav), *audio_codec_args(dst), "-ar", str(SR), str(o)])
        return {"video_copied": has_video}

    job.add(_steps.Step("voice", voice, label="Analyse + enhance the voice", outputs={"wav": "voice.wav"}, inputs=[s],
                        options=opts, cache=True, retries=1, weight=8.0))
    job.add(_steps.Step("mux", mux, label="Write " + dst.name, deps=["voice"], outputs={"out": dst}, final=("out",),
                        options={"video": has_video}, retries=1, weight=1.0))
    job.run(resume=resume, only=only)
    rep = dict(job.result("voice") or {})
    after = measure(dst)
    rep.update({"ok": True, "in": str(s), "out": str(dst), "video_copied": has_video, "after": after, "job": job.id})
    say(f"✓ {dst.name}: {after['lufs']:.1f} LUFS · true peak {after['true_peak']:.1f} dBTP")
    return rep


def preview(src: str | Path, out_dir: Optional[str | Path] = None, seconds: float = 15.0, log: Optional[Log] = None, **kw: Any) -> Dict[str, Any]:
    """A/B preview of the ``seconds`` with the most speech: <stem>.voice-before.wav / -after.wav (same loudness, so
    the comparison is honest), <stem>.voice-ab.mp3 (before, beep-free gap, after) and <stem>.voice-ab.png
    (spectrograms, before on top)."""
    say = log or (lambda m: None)
    s = Path(src).resolve()
    d = Path(out_dir).resolve() if out_dir else s.parent
    d.mkdir(parents=True, exist_ok=True)
    if kw.get("preset") == NORMALIZE:  # gain only: the untouched excerpt vs the whole take's gain applied to it
        r = normalize_preview(s, d, seconds=seconds, target_lufs=kw.get("target_lufs", DEFAULT_LUFS),
                              true_peak=kw.get("true_peak", NORM_TP), stem=f"{s.stem}.voice-norm", log=say)
        before, after = d / f"{s.stem}.voice-before.wav", d / f"{s.stem}.voice-after.wav"
        os.replace(r["original"], before)
        os.replace(r["normalized"], after)
        ab, png = d / f"{s.stem}.voice-ab.mp3", d / f"{s.stem}.voice-ab.png"
        _run([_ffmpeg(), "-y", "-i", str(before), "-i", str(after), "-filter_complex",
              "[0:a]aresample=48000[b];[1:a]aresample=48000[x];[b]apad=pad_dur=0.8[bp];[bp][x]concat=n=2:v=0:a=1[a]",
              "-map", "[a]", "-c:a", "libmp3lame", "-b:a", "192k", str(ab)])
        spectrogram_pair(before, after, png, after_label="AFTER (Normalize only)")
        rep = {"ok": True, "in": str(s), "plan": r["plan"], "analysis": dict(r["take"], notes=r["notes"]), "after": r["after"], "before": r["before"],
               "preview": {"start": r["start"], "seconds": r["seconds"], "before": str(before), "after": str(after), "ab": str(ab), "png": str(png)}}
        say(f"✓ before {r['before']['lufs']:.1f} LUFS · {r['before']['true_peak']:.1f} dBTP → after {r['after']['lufs']:.1f} LUFS · "
            f"{r['after']['true_peak']:.1f} dBTP · {before.name} · {after.name} · {ab.name}")
        return rep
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


def spectrogram_pair(before: Path, after: Path, png: Path, width: int = 1400, height: int = 360,
                     after_label: str = "AFTER (Podcast voice)") -> Path:
    """Before (top) and after (bottom) spectrograms, 0-24 kHz, same colour scale."""
    sp = f"showspectrumpic=s={width}x{height}:mode=combined:color=intensity:scale=log:fscale=lin:legend=1:drange=100"
    _run([_ffmpeg(), "-y", "-i", str(before), "-i", str(after), "-filter_complex",
          f"[0:a]aformat=channel_layouts=mono,{sp},drawtext=text='BEFORE (raw take)':x=120:y=8:fontsize=26:fontcolor=white:box=1:boxcolor=black@0.6[t];"
          f"[1:a]aformat=channel_layouts=mono,{sp},drawtext=text='{after_label}':x=120:y=8:fontsize=26:fontcolor=white:box=1:boxcolor=black@0.6[b];"
          "[t][b]vstack=inputs=2[v]", "-map", "[v]", "-frames:v", "1", str(png)])
    return png


# ================================================================================================ prefs / CLI glue
def make(preset: Optional[str] = DEFAULT_PRESET, strength: Any = None, lufs: Any = DEFAULT_LUFS, backend: str = "auto",
         controls: Optional[Dict[str, Any]] = None, true_peak: Any = DEFAULT_TP) -> Dict[str, Any]:
    """A normalised voice spec for ``finish`` / ``enhance`` (None-safe). ``controls`` keeps only the non-Auto stages."""
    pr = preset if preset in MODES else DEFAULT_PRESET
    st = parse_strength(strength)
    lu = _f(lufs, DEFAULT_LUFS)
    c = {k: v for k, v in normalize_controls(controls).items() if v is not None and not (CONTROLS[k]["kind"] == "offset" and v == 0)}
    if pr == NORMALIZE:  # gain only: no stage, no AI blend, no backend — nothing that could change the sound
        st, c, backend = None, {}, "auto"
    return {"preset": pr, "strength": st, "lufs": round(_clamp(lu, *LUFS_RANGE), 1), "backend": backend or "auto",
            "true_peak": parse_true_peak(true_peak), "controls": c}


def enhance_kwargs(v: Dict[str, Any]) -> Dict[str, Any]:
    """``enhance()`` keyword arguments for a spec from ``make``."""
    kw = {"preset": v["preset"], "strength": v.get("strength"), "target_lufs": v["lufs"], "backend": v.get("backend") or "auto",
          "controls": v.get("controls") or {}, "true_peak": v.get("true_peak", DEFAULT_TP)}
    if v.get("room_tone") is not None:
        kw["room_tone"] = v["room_tone"]
    return kw


def settings_from_prefs(prefs: Dict[str, Any]) -> Dict[str, Any]:
    """The Voice settings of the studio prefs (missing keys = defaults = Auto), on or off."""
    p = dict(PREFS_DEFAULTS, **(prefs or {}))
    controls = {k: p.get(c["pref"]) for k, c in CONTROLS.items()}
    return make(p.get("voicePreset"), p.get("voiceStrength"), p.get("voiceLufs"), controls=controls, true_peak=p.get("voiceTruePeak"))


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
    if v.get("true_peak") is not None and v["true_peak"] != DEFAULT_TP:
        a += [pre + "true-peak", f"{v['true_peak']:g}"]
    for k, val in (v.get("controls") or {}).items():
        if k in CONTROLS and val is not None:
            a += [pre + CONTROLS[k]["flag"], f"{val:g}"]
    return a


def add_cli_args(parser: Any, prefix: str = "") -> None:
    """The per-stage flags on an argparse parser (``prefix`` "voice-" for ``finish``)."""
    for k, c in CONTROLS.items():
        rng = f"{c['min']:g}…{c['max']:g} {c['unit']}".replace("%", "%%")  # argparse help is %-formatted
        what = {"amount": f"auto or {rng}", "value": f"auto or {rng}", "offset": f"{rng} on top of Auto (0 = Auto)"}[c["kind"]]
        parser.add_argument(f"--{prefix}{c['flag']}", dest=f"{prefix.replace('-', '_')}{c['flag'].replace('-', '_')}",
                            default=None, metavar="V", help=f"{c['label']}: {what}")
    parser.add_argument(f"--{prefix}true-peak", dest=f"{prefix.replace('-', '_')}true_peak", type=float, default=DEFAULT_TP,
                        metavar="DBTP", help=f"True-peak ceiling in dBTP ({TP_RANGE[0]:g}…{TP_RANGE[1]:g}, default {DEFAULT_TP:g})")


def controls_from_args(args: Any, prefix: str = "") -> Dict[str, Any]:
    pre = prefix.replace("-", "_")
    return {k: getattr(args, pre + c["flag"].replace("-", "_"), None) for k, c in CONTROLS.items()}


def status() -> Dict[str, Any]:
    """What would run here: ML backends, GPU, ffmpeg filters (``khordegir enhance-voice --check``)."""
    ml = find_ml(refresh=True)
    r = subprocess.run([_ffmpeg(), "-hide_banner", "-filters"], capture_output=True, text=True)
    need = ("afftdn", "adeclip", "adeclick", "deesser", "acompressor", "loudnorm", "alimiter", "dynaudnorm", "agate", "ebur128", "astats")
    missing = [f for f in need if not re.search(rf"\s{f}\s", r.stdout)]
    return {"ml_python": ml.get("python"), "backends": ml.get("backends", []), "cuda": ml.get("cuda", False), "gpu": ml.get("gpu"),
            "dereverb": bool(ml.get("dereverb")), "breath": bool(ml.get("breath")),
            "gpu_mem_gb": ml.get("gpu_mem_gb"), "torch": ml.get("torch"), "restore": ml.get("restore", False),
            "ffmpeg_missing_filters": missing, "model_cache": os.environ.get("KHORDEGIR_VOICE_MODELS") or str(Path.home() / ".cache" / "khordegir" / "voice-models")}
