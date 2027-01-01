"""Natural look — the server side of live_ui/natural-look.js.

* **Gentle room & echo reduction on export audio** (Export → Gentle room & echo reduction on finished videos, or
  ``khordegir finish <take> --room-clean gentle|more``; off by default). A light, transparent chain on the finished
  file's audio, the picture copied untouched: a soft high-pass under the voice (rumble), FFT noise reduction that
  tracks the room tone (``afftdn`` with noise tracking, 6 dB gentle / 10 dB more) and a slow downward expander that
  pulls the room's echo tails down between words (4 dB gentle / 7 dB more) without gating the voice. It runs as the
  Finish step "Room & echo" after the picture and before music and channel branding, so the music bed is never
  processed. It complements Podcast voice (which has its own dereverb) and is meant for takes finished without it.
* **Anti-flicker** (Record → Anti-flicker 50 Hz / 60 Hz): on Linux the webcam's own power-line filter is set with
  ``v4l2-ctl -c power_line_frequency=1|2`` for every camera that has the control (the page also locks the exposure
  time to whole mains half-cycles when exposure is locked).
"""
from __future__ import annotations

import glob
import shutil
import subprocess
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

DEFAULTS: Dict[str, Any] = {"framingGuide": False, "camLock": False, "antiFlicker": "off", "roomClean": False, "roomCleanAmount": "gentle"}
AMOUNTS: Dict[str, Dict[str, float]] = {
    "gentle": {"nr": 6.0, "expander_db": 4.0, "highpass": 70.0},
    "more": {"nr": 10.0, "expander_db": 7.0, "highpass": 80.0},
}
SR = 48000
AFFTDN_DELAY = 1200  # afftdn delays its output by 25 ms at 48 kHz: padded and trimmed back (keeps A/V sync)


def make(amount: Any = "gentle") -> Optional[Dict[str, Any]]:
    """A room-clean spec, or None for off."""
    a = str(amount or "").strip().lower()
    if a in ("", "off", "none", "false", "0"):
        return None
    if a in ("on", "true", "1"):
        a = "gentle"
    if a not in AMOUNTS:
        raise ValueError(f"room clean: gentle | more | off (not {amount!r})")
    return dict(AMOUNTS[a], amount=a)


def from_prefs(prefs: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    p = dict(DEFAULTS, **(prefs or {}))
    if not p.get("roomClean"):
        return None
    return make(p.get("roomCleanAmount") if p.get("roomCleanAmount") in AMOUNTS else "gentle")


def cli_args(spec: Optional[Dict[str, Any]]) -> List[str]:
    return ["--room-clean", spec["amount"]] if spec else []


def audio_filter(spec: Dict[str, Any]) -> str:
    """The ffmpeg audio chain: high-pass → tracked FFT noise reduction → slow downward expander (echo tails)."""
    rng = 10 ** (-float(spec["expander_db"]) / 20)
    return ",".join([
        f"aresample={SR}",
        f"highpass=f={spec['highpass']:g}:poles=2",
        f"apad=pad_len={AFFTDN_DELAY},afftdn=nr={spec['nr']:g}:nf=-50:tn=1,atrim=start_sample={AFFTDN_DELAY},asetpts=N/SR/TB",
        f"agate=mode=downward:range={rng:.3f}:threshold=0.012:ratio=1.6:attack=8:release=220:knee=6",
    ])


def apply(src: str | Path, dst: str | Path, spec: Dict[str, Any], upload: Any = False,
          log: Optional[Callable[[str], None]] = None, progress: Optional[Callable[..., None]] = None) -> Dict[str, Any]:
    """``src`` → ``dst`` with the room-clean chain on the audio; the picture is copied as it is."""
    from . import perf
    ff = shutil.which("ffmpeg")
    if not ff:
        raise RuntimeError("ffmpeg not found")
    src, dst = Path(src), Path(dst)
    args = [ff, "-y", "-v", "error", "-i", str(src), "-map", "0:v?", "-map", "0:a:0", "-c:v", "copy", "-af", audio_filter(spec),
            *perf.audio_args(upload), "-movflags", "+faststart", str(dst)]
    if progress is not None:
        from .steps import run_ffmpeg
        run_ffmpeg(args, duration=_duration(src), progress=progress)
    else:
        r = subprocess.run(args, capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError("room & echo reduction: ffmpeg failed: " + (r.stderr or "")[-600:])
    if log:
        log(f"room & echo: {spec['amount']} (noise -{spec['nr']:g} dB, echo tails -{spec['expander_db']:g} dB)")
    return {"out": str(dst), "amount": spec["amount"]}


def _duration(p: Path) -> Optional[float]:
    fp = shutil.which("ffprobe")
    if not fp:
        return None
    r = subprocess.run([fp, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return None


# ------------------------------------------------------------------ anti-flicker (Linux webcams)
PLF = {"off": None, "50": 1, "60": 2}


def set_power_line(hz: Any, run: Callable[..., Any] = subprocess.run, devices: Optional[List[str]] = None) -> Dict[str, Any]:
    """Set every webcam's power_line_frequency control (v4l2-ctl): 50 Hz → 1, 60 Hz → 2. "off" leaves them alone."""
    key = str(hz).strip().lower().replace("hz", "").strip()
    if key not in PLF:
        raise ValueError("anti-flicker: off | 50 | 60")
    if PLF[key] is None:
        return {"ok": True, "devices": [], "note": "left as the camera sets it"}
    tool = shutil.which("v4l2-ctl") if run is subprocess.run else "v4l2-ctl"
    if not tool:
        return {"ok": True, "devices": [], "note": "the exposure lock keeps lamps from flickering; for the webcam's own filter install v4l-utils"}
    done: List[str] = []
    for dev in devices if devices is not None else sorted(glob.glob("/dev/video*")):
        try:
            q = run([tool, "-d", dev, "-C", "power_line_frequency"], capture_output=True, text=True, timeout=5)
            if getattr(q, "returncode", 1) != 0:
                continue  # no such control (a metadata node, a capture card …)
            s = run([tool, "-d", dev, "-c", f"power_line_frequency={PLF[key]}"], capture_output=True, text=True, timeout=5)
            if getattr(s, "returncode", 1) == 0:
                done.append(Path(dev).name)
        except (OSError, subprocess.SubprocessError):
            continue
    return {"ok": True, "devices": done, "note": "" if done else "no webcam with a power-line control found"}
