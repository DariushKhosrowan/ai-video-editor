"""Performance: which encoder an export step uses, how much CPU it may take, and why — decided per ffmpeg command.

Preferences → Performance → **Performance mode** (``prefs.json`` ``perfMode``, env ``KHORDEGIR_PERF_MODE`` overrides):

* ``auto`` (default) — **GPU on AC power, power-saving on battery.** Plugged in: the discrete GPU's encoder (NVIDIA
  NVENC, decode on CUDA) first, the onboard GPU (VAAPI / Quick Sync) next, the CPU last. On battery, below
  ``LOW_BATTERY`` %, or with the battery / GPU running hot: never the discrete GPU — the onboard GPU (or the CPU),
  fewer threads and a lower priority, which is kinder to the battery.
* ``prefer_gpu`` — the discrete GPU, else the onboard one, whatever the power source.
* ``cpu`` — never a GPU encoder (libx264).
* ``responsive`` — "Keep my computer responsive": a GPU encoder when there is one, the lowest CPU and disk priority,
  half the cores, one export at a time.

In every mode the export runs below the app's priority (``nice``; ``ionice`` for the background exporter) and ffmpeg
gets ``cores - 2`` threads (at least 1), so the window always has cores to draw with. When the whole computer is busy
(CPU above ``HIGH`` % for ``HIGH_SECS`` s, smoothed; back below ``LOW`` % for ``LOW_SECS`` s to let go) a step that
would have run on the CPU goes to a GPU encoder the mode allows, and the threads are halved.

**Safe switching.** The choice is made when an ffmpeg command starts — one per step, per rendered beat segment — and
never changes inside a file; segments are re-encoded by the final concat, so mixed segments are fine. A GPU command
that fails is run again on the CPU at once (``run``), and that backend is remembered as broken
(``~/.khordegir/gpu-failures.json``) until ffmpeg or the driver changes or a week passes.

**Detection** (``probe``): ``ffmpeg -encoders`` / ``-hwaccels`` plus a tiny real encode per backend (a listed encoder
is not a working one), cached in ``~/.khordegir/gpu-probe.json`` against the ffmpeg build, the driver and the render
nodes. ``python3 -m khordegir gpu --check`` prints what this computer has.

Everything that reads the machine is injectable, so tests/test_perf.py runs the policy without a GPU or a battery.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

MODES = ("auto", "prefer_gpu", "cpu", "responsive")
DEFAULT_MODE = "auto"
MODE_LABELS = {"auto": "Auto (GPU on AC power, power-saving on battery)", "prefer_gpu": "Prefer GPU",
               "cpu": "CPU only", "responsive": "Keep my computer responsive (lowest priority)"}
APP_GPU = ("auto", "nvidia", "onboard")  # the desktop app's own drawing GPU (desktop/lib/gpu.js reads the same key)

HIGH, HIGH_SECS = 85.0, 5.0      # CPU % (smoothed) and how long, to count as "busy"
LOW, LOW_SECS = 60.0, 10.0       # … and to stop counting as busy (hysteresis: no flapping between steps)
LOW_BATTERY = 30                 # % — below it Auto saves power, plugged in or not (a charging battery is warm already)
HOT_BATTERY_C = 45.0
HOT_GPU_C = 85.0
FAIL_TTL = 7 * 86400
PROBE_TTL = 7 * 86400
NICE_NORMAL, NICE_SAVING, NICE_LOWEST = 10, 15, 19

_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0


def _cfg() -> Path:
    from .prefs_store import config_dir
    return config_dir()


def _read_json(p: Path) -> Dict[str, Any]:
    try:
        d = json.loads(Path(p).read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_json(p: Path, d: Dict[str, Any]) -> None:
    try:
        from .steps import atomic_write_json
        atomic_write_json(p, d)
    except Exception:  # noqa: BLE001 — a cache that cannot be written is only slower next time
        pass


# ------------------------------------------------------------------------------------------------ settings
def mode(env: Optional[Dict[str, str]] = None, prefs: Optional[Dict[str, Any]] = None) -> str:
    """The Performance mode: env KHORDEGIR_PERF_MODE, else Preferences, else the legacy KHORDEGIR_GPU, else Auto."""
    env = os.environ if env is None else env
    v = (env.get("KHORDEGIR_PERF_MODE") or "").strip().lower().replace("-", "_")
    if v in MODES:
        return v
    if prefs is None:
        prefs = (_read_json(_cfg() / "prefs.json").get("prefs") or {})
    v = str(prefs.get("perfMode") or "").strip().lower()
    if v in MODES:
        return v
    legacy = (env.get("KHORDEGIR_GPU") or "").strip().lower()
    return {"cpu": "cpu", "off": "cpu", "nvidia": "prefer_gpu"}.get(legacy, DEFAULT_MODE)


# ------------------------------------------------------------------------------------------------ power & heat
def power_state(root: Path = Path("/sys/class/power_supply"), platform: Optional[str] = None) -> Dict[str, Any]:
    """{on_ac: bool|None, has_battery: bool, battery: % | None, charging: bool|None, battery_temp: °C | None}."""
    platform = platform or sys.platform
    st: Dict[str, Any] = {"on_ac": None, "has_battery": False, "battery": None, "charging": None, "battery_temp": None}
    if platform.startswith("linux"):
        try:
            sup = sorted(Path(root).iterdir()) if Path(root).is_dir() else []
        except OSError:
            sup = []

        def rd(p: Path, n: str) -> str:
            try:
                return (p / n).read_text().strip()
            except OSError:
                return ""
        mains = []
        for p in sup:
            typ = rd(p, "type")
            if typ == "Battery" and rd(p, "scope") != "Device":  # a mouse / headset battery is not the laptop's
                st["has_battery"] = True
                cap = rd(p, "capacity")
                if cap.isdigit():
                    st["battery"] = int(cap) if st["battery"] is None else min(st["battery"], int(cap))
                s = rd(p, "status")
                if s:
                    st["charging"] = s in ("Charging", "Full", "Not charging")
                    if s == "Discharging":
                        st["on_ac"] = False
                t = rd(p, "temp")
                if re.fullmatch(r"-?\d+", t):
                    st["battery_temp"] = int(t) / 10.0  # tenths of a degree
            elif typ in ("Mains", "USB", "USB_C", "USB_PD"):
                o = rd(p, "online")
                if o in ("0", "1"):
                    mains.append(o == "1")
        if mains:
            st["on_ac"] = any(mains) if st["on_ac"] is not False else False
        elif st["on_ac"] is None:
            st["on_ac"] = True if not st["has_battery"] else (st["charging"] if st["charging"] is not None else None)
        return st
    try:
        from .gpu import power
        p = power()
        st["on_ac"] = {"ac": True, "battery": False}.get(p)
    except Exception:  # noqa: BLE001
        pass
    return st


_gpu_temp_cache: Dict[str, Any] = {"t": 0.0, "v": None}


def gpu_temp(run: Optional[Callable[..., Any]] = None) -> Optional[float]:
    """The NVIDIA GPU temperature (°C) from nvidia-smi, at most every 30 s; None when it cannot be read."""
    if run is None and time.time() - _gpu_temp_cache["t"] < 30:
        return _gpu_temp_cache["v"]
    exe = shutil.which("nvidia-smi")
    v = None
    if exe:
        try:
            r = (run or _run)([exe, "--query-gpu=temperature.gpu", "--format=csv,noheader,nounits"], timeout=5)
            line = (r.stdout or "").strip().splitlines()[0] if (r.stdout or "").strip() else ""
            v = float(line) if re.fullmatch(r"\d+(\.\d+)?", line) else None
        except Exception:  # noqa: BLE001
            v = None
    _gpu_temp_cache.update(t=time.time(), v=v)
    return v


# ------------------------------------------------------------------------------------------------ CPU load
def read_proc_stat(path: str = "/proc/stat") -> Optional[tuple]:
    """(busy, total) jiffies of all CPUs, or None (not Linux)."""
    try:
        with open(path, encoding="ascii") as f:
            parts = f.readline().split()
        vals = [int(x) for x in parts[1:9]]
        idle = vals[3] + (vals[4] if len(vals) > 4 else 0)
        total = sum(vals)
        return total - idle, total
    except (OSError, ValueError, IndexError):
        return None


class CpuMonitor:
    """System-wide CPU % smoothed (EMA over ~3 s) with hysteresis: ``high`` turns on after HIGH % for HIGH_SECS s and
    off after LOW % for LOW_SECS s. Feed it with ``sample()`` (reads /proc/stat) or ``feed(pct, now)`` (tests)."""

    def __init__(self, high: float = HIGH, high_secs: float = HIGH_SECS, low: float = LOW, low_secs: float = LOW_SECS,
                 tau: float = 3.0, reader: Callable[[], Optional[tuple]] = read_proc_stat,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self.high_th, self.high_secs, self.low_th, self.low_secs, self.tau = high, high_secs, low, low_secs, tau
        self.reader, self.clock = reader, clock
        self.pct: Optional[float] = None
        self.high = False
        self._last: Optional[tuple] = None
        self._t: Optional[float] = None
        self._since: Optional[float] = None  # when the reading crossed the threshold that would flip ``high``

    def feed(self, pct: float, now: Optional[float] = None) -> bool:
        now = self.clock() if now is None else now
        if self.pct is None or self._t is None:
            self.pct = float(pct)
        else:
            dt = max(0.0, now - self._t)
            a = 1.0 - pow(2.718281828, -dt / self.tau) if self.tau > 0 else 1.0
            self.pct += a * (float(pct) - self.pct)
        self._t = now
        crossing = (self.pct >= self.high_th) if not self.high else (self.pct <= self.low_th)
        if crossing:
            if self._since is None:
                self._since = now
            if now - self._since >= (self.high_secs if not self.high else self.low_secs):
                self.high = not self.high
                self._since = None
        else:
            self._since = None
        return self.high

    def sample(self) -> Optional[float]:
        cur = self.reader()
        if cur is None:
            try:  # not Linux: the 1-minute load average per core is a fair stand-in
                la = os.getloadavg()[0] / max(1, os.cpu_count() or 1) * 100
                self.feed(min(100.0, la))
            except (OSError, AttributeError):
                return None
            return self.pct
        if self._last is not None:
            db, dtot = cur[0] - self._last[0], cur[1] - self._last[1]
            if dtot > 0:
                self.feed(100.0 * db / dtot)
        self._last = cur
        return self.pct

    def state(self) -> Dict[str, Any]:
        return {"cpu": None if self.pct is None else round(self.pct, 1), "busy": self.high}


# ------------------------------------------------------------------------------------------------ detection
def _run(cmd: List[str], timeout: float = 15) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, creationflags=_NO_WINDOW)


def render_nodes(drm: Path = Path("/sys/class/drm"), dev: Path = Path("/dev/dri")) -> List[Dict[str, Any]]:
    """Linux DRM render nodes: [{device: /dev/dri/renderD128, vendor: intel|amd|nvidia|…, kind: integrated|discrete}]."""
    out: List[Dict[str, Any]] = []
    try:
        names = sorted(p.name for p in Path(drm).iterdir() if p.name.startswith("renderD"))
    except OSError:
        return out
    for n in names:
        base = Path(drm) / n / "device"
        try:
            vid = (base / "vendor").read_text().strip().lower()
        except OSError:
            vid = ""
        vendor = {"0x8086": "intel", "0x1002": "amd", "0x10de": "nvidia"}.get(vid, vid or "unknown")
        try:
            boot_vga = (base / "boot_vga").read_text().strip() == "1"
        except OSError:
            boot_vga = False
        kind = "integrated" if vendor == "intel" or (vendor == "amd" and boot_vga) else "discrete"
        out.append({"device": str(Path(dev) / n), "vendor": vendor, "kind": kind})
    return out


def _ffmpeg_key(ffmpeg: str) -> str:
    try:
        st = os.stat(ffmpeg)
        k = f"{ffmpeg}:{st.st_size}:{int(st.st_mtime)}"
    except OSError:
        k = ffmpeg
    try:
        k += ":" + Path("/proc/driver/nvidia/version").read_text().split("\n")[0][-40:]
    except OSError:
        pass
    return k


def _test_cmd(ffmpeg: str, b: Dict[str, Any]) -> List[str]:
    a = [ffmpeg, "-hide_banner", "-loglevel", "error"]
    pre, tail = hw_setup(b)
    a += pre + ["-f", "lavfi", "-i", "color=c=black:s=256x144:r=30:d=0.2"]
    if tail:
        a += ["-vf", tail]
    a += video_args(b, 23, "medium") + ["-frames:v", "5", "-f", "null", "-"]
    return a


def candidates(encoders: str, nodes: List[Dict[str, Any]], platform: str, nvidia_name: Optional[str]) -> List[Dict[str, Any]]:
    """Every GPU backend this ffmpeg build lists, before the test encode."""
    c: List[Dict[str, Any]] = []
    if "h264_nvenc" in encoders:
        c.append({"id": "nvenc", "encoder": "h264_nvenc", "kind": "discrete", "gpu": nvidia_name or "NVIDIA GPU", "api": "NVENC"})
    if platform.startswith("linux") and "h264_vaapi" in encoders:
        for n in nodes:
            if n["vendor"] in ("intel", "amd"):
                c.append({"id": "vaapi", "encoder": "h264_vaapi", "kind": n["kind"], "device": n["device"],
                          "gpu": {"intel": "Intel (onboard)", "amd": "AMD"}[n["vendor"]] + ("" if n["vendor"] == "intel" else f" ({n['kind']})"),
                          "api": "VAAPI"})
    if "h264_qsv" in encoders and (any(n["vendor"] == "intel" for n in nodes) or platform == "win32"):
        c.append({"id": "qsv", "encoder": "h264_qsv", "kind": "integrated", "gpu": "Intel (onboard)", "api": "Quick Sync"})
    if platform == "darwin" and "h264_videotoolbox" in encoders:
        c.append({"id": "videotoolbox", "encoder": "h264_videotoolbox", "kind": "integrated", "gpu": "Apple", "api": "VideoToolbox"})
    if platform == "win32" and "h264_amf" in encoders:
        c.append({"id": "amf", "encoder": "h264_amf", "kind": "discrete", "gpu": "AMD", "api": "AMF"})
    return c


def probe(ffmpeg: Optional[str] = None, *, force: bool = False, run: Optional[Callable[..., Any]] = None,
          nodes: Optional[List[Dict[str, Any]]] = None, platform: Optional[str] = None,
          nvidia_name: Any = "?", cache: Optional[Path] = None) -> Dict[str, Any]:
    """{ffmpeg, backends: [{id, encoder, kind, gpu, api, device?, ok, error?}], hwaccels: [...], at}. Cached."""
    ffmpeg = ffmpeg or os.environ.get("KHORDEGIR_FFMPEG") or shutil.which("ffmpeg") or ""
    if not ffmpeg:
        return {"ffmpeg": "", "backends": [], "hwaccels": [], "at": time.time(), "error": "ffmpeg not found"}
    cache = cache or (_cfg() / "gpu-probe.json")
    key = _ffmpeg_key(ffmpeg)
    platform = platform or sys.platform
    nodes = render_nodes() if nodes is None else nodes
    key += "|" + ",".join(n["device"] for n in nodes)
    if not force and run is None:
        c = _read_json(cache)
        if c.get("key") == key and time.time() - float(c.get("at") or 0) < PROBE_TTL:
            return c
    run = run or _run
    if nvidia_name == "?":
        try:
            from .gpu import nvidia
            nvidia_name = nvidia()
        except Exception:  # noqa: BLE001
            nvidia_name = None
    try:
        enc = run([ffmpeg, "-hide_banner", "-encoders"], timeout=10).stdout or ""
        hw = run([ffmpeg, "-hide_banner", "-hwaccels"], timeout=10).stdout or ""
    except Exception as e:  # noqa: BLE001
        return {"ffmpeg": ffmpeg, "backends": [], "hwaccels": [], "at": time.time(), "error": str(e)}
    hwaccels = [x.strip() for x in hw.splitlines()[1:] if x.strip() and " " not in x.strip()]
    backends = candidates(enc, nodes, platform, nvidia_name)
    for b in backends:
        try:
            r = run(_test_cmd(ffmpeg, b), timeout=25)
            b["ok"] = r.returncode == 0
            if not b["ok"]:
                b["error"] = ((r.stderr or "").strip().splitlines() or ["test encode failed"])[-1][:200]
        except Exception as e:  # noqa: BLE001
            b["ok"], b["error"] = False, str(e)[:200]
    out = {"key": key, "ffmpeg": ffmpeg, "backends": backends, "hwaccels": hwaccels, "at": time.time()}
    _write_json(cache, out)
    return out


# ------------------------------------------------------------------------------------------------ remembered failures
def _fail_file() -> Path:
    return _cfg() / "gpu-failures.json"


def mark_failed(backend: str, why: str, ffmpeg: str = "") -> None:
    d = _read_json(_fail_file())
    d[backend] = {"at": time.time(), "why": str(why)[-300:], "key": _ffmpeg_key(ffmpeg) if ffmpeg else ""}
    _write_json(_fail_file(), d)


def failed_backends(ffmpeg: str = "", now: Optional[float] = None) -> Dict[str, Dict[str, Any]]:
    now = time.time() if now is None else now
    key = _ffmpeg_key(ffmpeg) if ffmpeg else ""
    return {k: v for k, v in _read_json(_fail_file()).items()
            if isinstance(v, dict) and now - float(v.get("at") or 0) < FAIL_TTL and (not key or not v.get("key") or v["key"] == key)}


def clear_failures() -> None:
    _write_json(_fail_file(), {})


# ------------------------------------------------------------------------------------------------ the policy (pure)
def saving_reason(power: Dict[str, Any], gpu_c: Optional[float]) -> str:
    """Why Auto saves power now ("" = it does not)."""
    if power.get("on_ac") is False:
        b = power.get("battery")
        return f"on battery{f' {b}%' if b is not None else ''}"
    if power.get("battery") is not None and power["battery"] < LOW_BATTERY:
        return f"battery low ({power['battery']}%)"
    if power.get("battery_temp") is not None and power["battery_temp"] >= HOT_BATTERY_C:
        return f"battery hot ({power['battery_temp']:.0f} °C)"
    if gpu_c is not None and gpu_c >= HOT_GPU_C:
        return f"GPU hot ({gpu_c:.0f} °C)"
    return ""


def decide(mode_: str, backends: Sequence[Dict[str, Any]], power: Dict[str, Any], *, cpu: Optional[float] = None,
           busy: bool = False, failed: Optional[Dict[str, Any]] = None, cores: Optional[int] = None,
           gpu_c: Optional[float] = None) -> Dict[str, Any]:
    """The choice for the next ffmpeg command: {backend, encoder, device, gpu, api, kind, nice, ionice, threads,
    limit, saving, reason, label}. Pure: everything it looks at is passed in."""
    mode_ = mode_ if mode_ in MODES else DEFAULT_MODE
    cores = max(1, int(cores or os.cpu_count() or 1))
    failed = failed or {}
    ok = [b for b in backends if b.get("ok") and b.get("id") not in failed]
    discrete = [b for b in ok if b.get("kind") == "discrete"]
    onboard = [b for b in ok if b.get("kind") != "discrete"]
    why_save = saving_reason(power, gpu_c) if mode_ == "auto" else ""
    on_ac = power.get("on_ac")
    threads = max(1, cores - 2)
    nice, ionice, limit = NICE_NORMAL, 4, 0  # limit 0: as the queue says
    order: List[Dict[str, Any]]
    reason = ""
    if mode_ == "cpu":
        order, reason = [], "CPU only (your choice)"
    elif mode_ == "responsive":
        order = (discrete + onboard) if on_ac is not False else (onboard + discrete)
        nice, ionice, limit, threads = NICE_LOWEST, 7, 1, max(1, cores // 2)
        reason = "lowest priority so the app stays smooth"
    elif mode_ == "prefer_gpu":
        order, reason = discrete + onboard, "Prefer GPU (your choice)"
    elif why_save:
        order = onboard  # never the power-hungry discrete GPU on battery / low battery / hot
        nice, ionice, limit, threads = NICE_SAVING, 7, 1, max(1, cores // 2)
        reason = f"power-saving: {why_save}"
    else:
        order = discrete + onboard
        reason = "on AC power" if on_ac else "Auto"
    if busy:
        threads = max(1, min(threads, cores // 2))
        if mode_ != "cpu":
            limit = 1
            nice = min(NICE_LOWEST, nice + 4)
    pick = order[0] if order else None
    d: Dict[str, Any] = {"mode": mode_, "backend": pick["id"] if pick else "cpu",
                         "encoder": pick["encoder"] if pick else "libx264", "device": (pick or {}).get("device"),
                         "gpu": (pick or {}).get("gpu", ""), "api": (pick or {}).get("api", "CPU"),
                         "kind": (pick or {}).get("kind", "cpu"), "nice": nice, "ionice": ionice, "threads": threads,
                         "limit": limit, "saving": bool(why_save) or mode_ == "responsive", "busy": bool(busy),
                         "cpu": None if cpu is None else round(cpu, 0)}
    if not pick and mode_ != "cpu":
        gone = [b.get("api") for b in backends if b.get("id") in failed]
        reason += (" · GPU encoder failed earlier (" + ", ".join(filter(None, gone)) + ") — CPU") if gone else (
            " · no working GPU encoder — CPU" if not ok else " · CPU")
    if busy:
        reason += " · computer busy: fewer threads"
    d["reason"] = reason
    cpu_s = f" — CPU {cpu:.0f}%" if cpu is not None else ""
    if pick:
        where = "onboard GPU" if pick.get("kind") != "discrete" else "GPU"
        d["label"] = f"Using {where} ({pick.get('api')}{' · ' + pick['gpu'] if pick.get('gpu') else ''}){cpu_s} · {reason}"
    else:
        d["label"] = f"Using CPU ({threads} thread{'' if threads == 1 else 's'}){cpu_s} · {reason}"
    if nice >= NICE_SAVING:
        d["label"] += " · lower priority so the app stays smooth"
    return d


# ------------------------------------------------------------------------------------------------ ffmpeg arguments
NV_PRESET = {"ultrafast": "p1", "superfast": "p2", "veryfast": "p3", "faster": "p3", "fast": "p4", "medium": "p5",
             "slow": "p6", "slower": "p7", "veryslow": "p7"}


# ---- export quality levels (Studio → Export → Quality, ``khordegir finish --quality``)
# "upload" = smaller file, same look: CRF UPLOAD_CRF + the x264 tuning below (adaptive quantisation mode 3, which spends
# bits where the eye sees them — dark gradients, skies, text — instead of on noise) + a peak-bitrate cap near YouTube's
# recommended upload rates. Benchmarked on a calm-documentary clip (Ken Burns photos, titles, crossfades, light grain):
# docs/export-quality.md. YouTube re-encodes every upload, so bits above what it keeps are only upload time.
# "smallest" = Smallest upload: a newer codec (AV1 / HEVC, see SMALLEST) for the smallest file that still looks the same —
# for slow upload lines. Its number below is the H.264 Upload CRF it falls back to when no such encoder works here.
QUALITY = {"best": 15, "high": 18, "upload": 21, "smallest": 21, "small": 23}
QUALITY_LABELS = {"best": "Best (CRF 15)", "high": "High (CRF 18)", "upload": "Upload (smaller, same look)",
                  "smallest": "Smallest upload (AV1/HEVC)", "small": "Smaller (CRF 23)"}
DEFAULT_QUALITY = "smallest"
UPLOAD_CRF = QUALITY["upload"]
UPLOAD_X264 = "aq-mode=3"
# peak caps (maxrate Mbit/s) by height at <= 30 fps; 1.5x for 48-60 fps. YouTube recommends 8 / 12 (1080p30 / 60), 16 / 24
# (1440p), 35-45 / 53-68 (4K) for SDR uploads: the cap sits a little above, so calm footage never reaches it and only
# a burst (a grainy crossfade) is held back. bufsize = 2 x maxrate (the cap is a ~2 s average, not a per-frame ceiling).
UPLOAD_CAP_MBPS = ((720, 6.0), (1080, 10.0), (1440, 18.0), (2160, 45.0))


def quality_crf(quality: Optional[str], default: int = 18) -> int:
    return QUALITY.get(str(quality or "").strip().lower(), default)


def quality_label(crf: int, upload: Any = False) -> str:
    """``upload``: False, True / "upload" (the H.264 Upload level) or "smallest"."""
    if upload == "smallest":
        return QUALITY_LABELS["smallest"]
    if upload:
        return QUALITY_LABELS["upload"]
    return {v: QUALITY_LABELS[k] for k, v in QUALITY.items() if k not in ("upload", "smallest")}.get(int(crf), f"CRF {int(crf)}")


def level_of(quality: Optional[str]) -> Any:
    """The ``upload`` argument of the encode functions for a quality name: "smallest", True (Upload) or False."""
    q = str(quality or "").strip().lower()
    return "smallest" if q == "smallest" else q == "upload"


# ---- Smallest upload: encoder, settings, runtime detection (docs/export-quality.md has the benchmark)
# software encoders first: per bit they beat the GPU ones clearly, and at a slow upload line the upload, not the
# encode, is the long part. GPU encoders only when no software one works; H.264 Upload when none does.
SMALLEST_ORDER = ("libsvtav1", "libx265", "av1_nvenc", "hevc_nvenc")
SMALLEST = {
    # SVT-AV1: preset 5, CRF 36, 10 s GOP, overlays on; film grain synthesis off (benchmarked: on grainy footage it failed
    # the quality gate at the same size and encoded 3x slower). CRF 36 passed the gate on clean and grainy clips; 38 is
    # below the H.264 Upload level's XPSNR (docs/export-quality.md)
    "libsvtav1": {"codec": "av1", "tag": "av01", "args": lambda crf, gop: ["-preset", "5", "-crf", str(crf), "-g", str(gop),
                                                                           "-svtav1-params", "enable-overlays=1"], "crf": 36},
    # x265: preset slow, CRF 24, aq-mode 3, 10 s GOP
    "libx265": {"codec": "hevc", "tag": "hvc1", "args": lambda crf, gop: ["-preset", "slow", "-crf", str(crf), "-x265-params",
                                                                          f"log-level=error:aq-mode=3:keyint={gop}:min-keyint={max(1, gop // 10)}"], "crf": 24},
    # NVENC (not benchmarked here: no NVIDIA GPU in the bench machine) — highest-quality preset, constant quality
    "av1_nvenc": {"codec": "av1", "tag": "av01", "args": lambda crf, gop: ["-preset", "p7", "-tune", "hq", "-rc", "vbr", "-cq", str(crf),
                                                                           "-b:v", "0", "-rc-lookahead", "32", "-spatial-aq", "1",
                                                                           "-temporal-aq", "1", "-g", str(gop)], "crf": 36},
    "hevc_nvenc": {"codec": "hevc", "tag": "hvc1", "args": lambda crf, gop: ["-preset", "p7", "-tune", "hq", "-rc", "vbr", "-cq", str(crf),
                                                                            "-b:v", "0", "-rc-lookahead", "32", "-spatial-aq", "1",
                                                                            "-temporal-aq", "1", "-bf", "3", "-g", str(gop)], "crf": 27},
}
SMALLEST_GOP_S = 10
SMALLEST_AUDIO = "128k"   # AAC stereo: voice-led narration + a quiet bed; the other levels keep 192k
_SMALLEST_CACHE: Dict[str, str] = {}


def smallest_encoder(ffmpeg: Optional[str] = None, run: Optional[Callable[..., Any]] = None) -> str:
    """The encoder Smallest upload uses on this computer: the first of SMALLEST_ORDER that this ffmpeg has AND that
    makes a real tiny encode, else "libx264" (the H.264 Upload level). ``KHORDEGIR_SMALLEST`` = av1 | hevc | h264 |
    an encoder name forces a choice (when it works). Cached per ffmpeg for the process."""
    ffmpeg = ffmpeg or shutil.which("ffmpeg") or "ffmpeg"
    force = (os.environ.get("KHORDEGIR_SMALLEST") or "").strip().lower()
    key = f"{ffmpeg}|{force}"
    if run is None and key in _SMALLEST_CACHE:
        return _SMALLEST_CACHE[key]
    run = run or (lambda c: _run(c, timeout=60))
    order = list(SMALLEST_ORDER)
    if force in ("h264", "x264", "libx264"):
        order = []
    elif force:
        want = [e for e in SMALLEST_ORDER if e == force or SMALLEST[e]["codec"] == force or force in ("hevc", "x265") and SMALLEST[e]["codec"] == "hevc"]
        order = want + [e for e in order if e not in want]
    pick = "libx264"
    try:
        listed = run([ffmpeg, "-hide_banner", "-encoders"]).stdout or ""
    except Exception:  # noqa: BLE001
        listed = ""
    for enc in order:
        if enc not in listed:
            continue
        try:
            r = run([ffmpeg, "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=s=320x180:r=30:d=0.2",
                     "-c:v", enc, *SMALLEST[enc]["args"](SMALLEST[enc]["crf"], 30), "-pix_fmt", "yuv420p", "-f", "null", "-"])
        except Exception:  # noqa: BLE001
            continue
        if getattr(r, "returncode", 1) == 0:
            pick = enc
            break
    _SMALLEST_CACHE[key] = pick
    return pick


def smallest_args(height: int = 1080, fps: float = 30, encoder: Optional[str] = None) -> List[str]:
    """Video arguments of the Smallest upload level (ends with ``-tag:v``); the H.264 Upload level when no AV1 / HEVC
    encoder works here."""
    enc = encoder or smallest_encoder()
    if enc not in SMALLEST:
        return video_args(None, QUALITY["smallest"], "medium", upload_cap(height, fps))
    sp = SMALLEST[enc]
    gop = max(1, int(round(float(fps) * SMALLEST_GOP_S)))
    return ["-c:v", enc, *sp["args"](sp["crf"], gop), "-tag:v", sp["tag"]]


def audio_args(upload: Any = False) -> List[str]:
    """AAC arguments of a final export: 128k for Smallest upload, 192k otherwise."""
    return ["-c:a", "aac", "-b:a", SMALLEST_AUDIO if upload == "smallest" else "192k"]


def smallest_span(cmd: Sequence[str]) -> Optional[tuple]:
    """(start, end) of the Smallest-upload encoder run (``-c:v <AV1/HEVC encoder> … -tag:v T``) in ``cmd``."""
    cmd = list(cmd)
    for i in range(len(cmd) - 1):
        if cmd[i] in ("-c:v", "-vcodec") and cmd[i + 1] in SMALLEST:
            for j in range(i + 2, len(cmd) - 1):
                if cmd[j] == "-tag:v":
                    return i, j + 2
    return None


def h264_fallback(cmd: Sequence[str], height: int = 1080, fps: float = 30) -> List[str]:
    """``cmd`` with its Smallest-upload encoder replaced by the H.264 Upload level (for a run that failed)."""
    cmd = list(cmd)
    sp = smallest_span(cmd)
    if not sp:
        return cmd
    return cmd[:sp[0]] + video_args(None, QUALITY["smallest"], "medium", upload_cap(height, fps)) + cmd[sp[1]:]


def upload_cap(height: int = 1080, fps: float = 30) -> tuple:
    """(maxrate, bufsize) ffmpeg strings for the Upload level at this frame height / rate."""
    mb = UPLOAD_CAP_MBPS[-1][1]
    for h, m in UPLOAD_CAP_MBPS:
        if int(height) <= h:
            mb = m
            break
    if float(fps) > 31:
        mb *= 1.5
    return f"{mb:g}M", f"{2 * mb:g}M"


def size_report(path: Any, probe_fn: Optional[Callable[[str], Dict[str, Any]]] = None) -> Dict[str, Any]:
    """{mb, seconds, mbps, height, fps, cap_mbps, big, note} of a finished MP4 — said before a YouTube upload, so a file
    far above what YouTube keeps is visible (it is never re-encoded behind your back). ``big``: the average bitrate is
    above the Upload level's peak cap for its size, i.e. re-exporting with Quality → Upload would make it clearly smaller."""
    p = Path(path)
    mb = p.stat().st_size / 1e6
    info: Dict[str, Any] = {}
    try:
        info = (probe_fn or _probe_video)(str(p))
    except Exception:  # noqa: BLE001 — a report only
        info = {}
    sec = float(info.get("seconds") or 0)
    h, fps = int(info.get("height") or 1080), float(info.get("fps") or 30)
    cap = float(upload_cap(h, fps)[0].rstrip("M"))
    mbps = mb * 8 / sec if sec > 0 else 0.0
    big = mbps > cap
    note = f"{mb:,.0f} MB" + (f" · {mbps:.1f} Mbit/s average" if mbps else "")
    if big:
        note += (f" — above the {cap:g} Mbit/s cap of the Upload quality for {h}p: re-exporting with Export → Quality → "
                 "Upload (smaller, same look) would make it clearly smaller and quicker to upload")
    return {"mb": round(mb, 1), "seconds": round(sec, 1), "mbps": round(mbps, 2), "height": h, "fps": fps,
            "cap_mbps": cap, "big": big, "note": note}


def _probe_video(path: str) -> Dict[str, Any]:
    ff = shutil.which("ffprobe")
    if not ff:
        return {}
    r = _run([ff, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=height,avg_frame_rate:format=duration",
              "-of", "json", path])
    d = json.loads(r.stdout or "{}")
    st = (d.get("streams") or [{}])[0]
    num, _, den = str(st.get("avg_frame_rate") or "30/1").partition("/")
    fps = float(num) / float(den or 1) if float(den or 1) else 30.0
    return {"seconds": float((d.get("format") or {}).get("duration") or 0), "height": st.get("height"), "fps": fps}


def video_args(b: Optional[Dict[str, Any]], crf: int, preset: str = "medium", upload: Optional[tuple] = None) -> List[str]:
    """Encoder arguments for H.264 at a quality equivalent to libx264 ``-crf crf`` (constant-quality modes).
    ``upload``: (maxrate, bufsize) — the Upload level: the same constant quality with its tuning and peak cap."""
    crf = int(crf)
    bid = (b or {}).get("id", "cpu")
    cap = ["-maxrate", upload[0], "-bufsize", upload[1]] if upload else []
    if bid == "nvenc":
        if upload:  # slower preset + lookahead + both AQs: NVENC's own "same look, fewer bits" settings
            return ["-c:v", "h264_nvenc", "-preset", "p6", "-tune", "hq", "-rc", "vbr", "-cq", str(min(51, crf + 1)),
                    "-b:v", "0", *cap, "-rc-lookahead", "32", "-spatial-aq", "1", "-temporal-aq", "1", "-bf", "3",
                    "-profile:v", "high"]
        return ["-c:v", "h264_nvenc", "-preset", NV_PRESET.get(preset, "p5"), "-tune", "hq", "-rc", "vbr",
                "-cq", str(min(51, crf + 1)), "-b:v", "0", "-spatial-aq", "1", "-temporal-aq", "1", "-bf", "3",
                "-profile:v", "high"]
    if bid == "vaapi":  # constant QP: a VAAPI QP a little above the CRF looks alike (no psy-rd / mbtree on VAAPI)
        return ["-c:v", "h264_vaapi", "-rc_mode", "CQP", "-qp", str(min(51, crf + 2)), "-profile:v", "high", "-bf", "2"]
    if bid == "qsv":  # ICQ: Quick Sync's constant-quality mode
        return ["-c:v", "h264_qsv", "-global_quality", str(min(51, crf + 2)), "-preset", "medium", "-profile:v", "high"]
    if bid == "videotoolbox":  # 0-100, higher is better: CRF 18 → 70, CRF 23 → 58
        return ["-c:v", "h264_videotoolbox", "-q:v", str(max(1, min(100, round(115 - 2.5 * crf)))), "-profile:v", "high"]
    if bid == "amf":
        return ["-c:v", "h264_amf", "-quality", "quality", "-rc", "cqp", "-qp_i", str(crf), "-qp_p", str(min(51, crf + 2)),
                "-qp_b", str(min(51, crf + 4))]
    if upload:
        return ["-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-x264-params", UPLOAD_X264, *cap]
    return ["-c:v", "libx264", "-preset", preset, "-crf", str(crf)]


def hw_setup(b: Optional[Dict[str, Any]]) -> tuple:
    """(global args before the inputs, filter tail that moves frames onto the GPU) for a backend."""
    bid = (b or {}).get("id", "cpu")
    if bid == "vaapi":
        return ["-vaapi_device", (b or {}).get("device") or "/dev/dri/renderD128"], "format=nv12,hwupload"
    if bid == "qsv":
        return ["-init_hw_device", "qsv=hw", "-filter_hw_device", "hw"], "format=nv12,hwupload=extra_hw_frames=64"
    return [], ""


def cpu_args(crf: int = 18, preset: str = "medium", upload: Any = False, height: int = 1080, fps: float = 30) -> List[str]:
    """What a call site writes: the CPU encoder. ``run`` / ``prepare`` turn it into the chosen backend.
    ``upload``: True / "upload" = the Upload quality level (its tuning + a peak cap for ``height`` / ``fps``);
    "smallest" = Smallest upload (AV1 / HEVC, ``smallest_args``; H.264 Upload when neither works) — final exports only."""
    if upload == "smallest":
        return smallest_args(height, fps)
    return video_args(None, crf, preset, upload_cap(height, fps) if upload else None)


_VIDEO_EXT = (".mp4", ".mkv", ".mov", ".webm", ".m4v", ".avi", ".ts")


def _x264_span(cmd: List[str]) -> Optional[tuple]:
    """(start, end, crf, preset) of the ``-c:v libx264 [-preset P] [-crf N] [-tune T]`` run in ``cmd`` — plus, for the
    Upload level (``cpu_args(upload=True)``), its ``-x264-params`` / ``-maxrate`` / ``-bufsize``: see ``upload_of``."""
    for i in range(len(cmd) - 1):
        if cmd[i] in ("-c:v", "-vcodec") and cmd[i + 1] == "libx264":
            j, crf, preset = i + 2, None, "medium"
            while j + 1 < len(cmd) and cmd[j] in ("-preset", "-crf", "-tune", "-x264-params", "-maxrate", "-bufsize"):
                if cmd[j] == "-crf":
                    crf = cmd[j + 1]
                elif cmd[j] == "-preset":
                    preset = cmd[j + 1]
                j += 2
            if crf is None or "-qp" in cmd:
                return None  # lossless / fixed-QP encodes stay on the CPU
            try:
                c = int(float(crf))
            except ValueError:
                return None
            return i, j, c, preset
    return None


def upload_of(cmd: Sequence[str], i: int, j: int) -> Optional[tuple]:
    """(maxrate, bufsize) when the encoder run ``cmd[i:j]`` is the Upload level, else None."""
    run = list(cmd[i:j])
    if "-x264-params" not in run or run[run.index("-x264-params") + 1] != UPLOAD_X264:
        return None
    get = lambda k, d: run[run.index(k) + 1] if k in run else d  # noqa: E731
    mr, bs = upload_cap()
    return get("-maxrate", mr), get("-bufsize", bs)


def prepare(cmd: Sequence[str], d: Dict[str, Any]) -> List[str]:
    """``cmd`` (an ffmpeg command line written with ``cpu_args``) for decision ``d``: the encoder swapped, frames moved
    to the GPU where the encoder needs it, hardware decoding of video-file inputs, and ``-threads`` capped."""
    cmd = list(cmd)
    span = _x264_span(cmd)
    if span is None or len(cmd) < 3:
        return cmd
    i, j, crf, preset = span
    threads = str(max(1, int(d.get("threads") or 1)))
    b = {"id": d.get("backend", "cpu"), "device": d.get("device")}
    if b["id"] == "cpu" or crf <= 0:
        return cmd[:i] + ["-threads", threads] + cmd[i:]
    up = upload_of(cmd, i, j)
    enc = video_args(b, crf, preset, up)
    cmd = cmd[:i] + enc + cmd[j:]
    pre, tail = hw_setup(b)
    if tail:
        # -pix_fmt yuv420p as an output option would add a software conversion after the upload: the GPU does it
        k = 0
        while k < len(cmd) - 1:
            if cmd[k] == "-pix_fmt" and cmd[k + 1] in ("yuv420p", "nv12"):
                del cmd[k:k + 2]
                continue
            k += 1
        if "-vf" in cmd:
            k = len(cmd) - 1 - cmd[::-1].index("-vf")
            cmd[k + 1] = f"{cmd[k + 1]},{tail}"
        elif "-filter_complex" in cmd:
            k = cmd.index("-filter_complex")
            maps = [m for m in range(len(cmd) - 1) if cmd[m] == "-map" and cmd[m + 1].startswith("[")]
            vm = next((m for m in maps if cmd[m + 1][1:2] == "v"), None)
            if vm is None:  # the video label cannot be told apart: this command stays on the CPU
                return prepare(cmd[:i] + video_args(None, crf, preset, up) + cmd[i + len(enc):], dict(d, backend="cpu"))
            lab = cmd[vm + 1]
            cmd[k + 1] = f"{cmd[k + 1]};{lab}{tail}[khhw]"
            cmd[vm + 1] = "[khhw]"
        else:
            out_at = len(cmd) - 1
            cmd = cmd[:out_at] + ["-vf", tail] + cmd[out_at:]
    dec: List[str] = []
    if b["id"] == "nvenc":
        dec = ["-hwaccel", "cuda"]
    elif b["id"] == "vaapi":
        dec = ["-hwaccel", "vaapi", "-hwaccel_device", b.get("device") or "/dev/dri/renderD128"]
    if dec:  # decode video files on the GPU (frames come back to memory, so every CPU filter still works)
        k = 1
        while k < len(cmd) - 1:
            if cmd[k] == "-i" and str(cmd[k + 1]).lower().endswith(_VIDEO_EXT) and "-f" not in cmd[max(0, k - 2):k]:
                cmd[k:k] = dec
                k += len(dec)
            k += 1
    return [cmd[0]] + pre + cmd[1:]


# ------------------------------------------------------------------------------------------------ live decision
_MON: Optional[CpuMonitor] = None
_CUR: Dict[str, Any] = {"t": 0.0, "d": None}


def monitor() -> CpuMonitor:
    global _MON
    if _MON is None:
        _MON = CpuMonitor()
    return _MON


def status_file() -> Path:
    return _cfg() / "perf-status.json"


def current(ffmpeg: Optional[str] = None, *, fresh: bool = False) -> Dict[str, Any]:
    """The decision for an ffmpeg command starting now (cached 3 s). The CPU reading comes from the background
    exporter's status file when it is fresh (it samples every half second), else from a short sample here."""
    if not fresh and _CUR["d"] is not None and time.time() - _CUR["t"] < 3:
        return _CUR["d"]
    m = mode()
    pr = probe(ffmpeg) if m != "cpu" else {"backends": []}
    mon = monitor()
    shared = _read_json(status_file())
    if shared and time.time() - float(shared.get("at") or 0) < 10 and shared.get("pid") != os.getpid():
        cpu, busy = shared.get("cpu"), bool(shared.get("busy"))
    else:
        if mon.pct is None:
            mon.sample()
            time.sleep(0.25)
        mon.sample()
        cpu, busy = mon.pct, mon.high
    pw = power_state()
    gt = gpu_temp() if any(b.get("id") == "nvenc" for b in pr.get("backends") or []) else None
    d = decide(m, pr.get("backends") or [], pw, cpu=cpu, busy=busy, failed=failed_backends(pr.get("ffmpeg") or ""), gpu_c=gt)
    d["power"] = pw
    _CUR.update(t=time.time(), d=d)
    return d


def publish_status(d: Dict[str, Any], **extra: Any) -> None:
    """The background exporter writes what it runs with, for the job panel's indicator (GET /live/perf)."""
    _write_json(status_file(), dict(d, at=time.time(), pid=os.getpid(), **extra))


def read_status(max_age: float = 15) -> Optional[Dict[str, Any]]:
    d = _read_json(status_file())
    return d if d and time.time() - float(d.get("at") or 0) < max_age else None


def tune_queue(st: Dict[str, Any]) -> Dict[str, Any]:
    """The background exporter's settings with the decision applied: never above the decided priority, never more
    jobs at once than it allows. Also feeds the CPU monitor (called every half second) and publishes the status."""
    mon = monitor()
    mon.sample()
    try:
        d = current()
    except Exception:  # noqa: BLE001 — a broken probe must never stop the queue
        return st
    d = dict(d, cpu=None if mon.pct is None else round(mon.pct), busy=mon.high)
    if time.time() - _CUR.get("pub", 0) > 2:
        _CUR["pub"] = time.time()
        publish_status(d)
    st = dict(st)
    st["nice"] = max(int(st.get("nice") or 0), int(d.get("nice") or 0))
    st["ionice"] = int(d.get("ionice") or 4)
    if d.get("limit"):
        st["limit"] = max(1, min(int(st.get("limit") or 1), int(d["limit"])))
    return st


def priority_prefix(nice: int, ionice: Optional[int] = None, *, which: Callable[[str], Optional[str]] = shutil.which,
                    platform: Optional[str] = None) -> List[str]:
    """Command prefix that starts a child at a lower CPU (and disk) priority: ``nice -n N ionice -c2 -nK`` on Linux,
    ``nice -n N`` on macOS / BSD, nothing on Windows (the caller uses BELOW_NORMAL_PRIORITY_CLASS there)."""
    platform = platform or sys.platform
    if platform == "win32" or nice <= 0:
        return []
    out: List[str] = []
    if which("nice"):
        out += ["nice", "-n", str(int(nice))]
    if platform.startswith("linux") and ionice is not None and which("ionice"):
        out += ["ionice", "-c2", f"-n{max(0, min(7, int(ionice)))}"]
    return out


_PREFIX_OK: Dict[tuple, List[str]] = {}


def runnable_prefix(prefix: Sequence[str], *, run: Optional[Callable[[List[str]], int]] = None) -> List[str]:
    """``prefix`` if it really starts a program here, else the longest leading part that does (``nice -n N`` without
    ``ionice``), else ``[]``: a priority wrapper the system refuses (a container / sandbox where ``ionice`` may not set
    the class, a ``nice`` that cannot exec) must never fail the export itself — it then runs at normal priority.
    Checked once per distinct prefix (one ``true``-like child) and cached."""
    prefix = list(prefix)
    if not prefix:
        return []
    key = tuple(prefix)
    if key in _PREFIX_OK:
        return list(_PREFIX_OK[key])

    def _run(cmd: List[str]) -> int:
        # os.posix_spawnp, not subprocess: the probe must not go through (a test's stand-in for) subprocess.Popen
        try:
            fa = [(os.POSIX_SPAWN_OPEN, fd, os.devnull, os.O_RDWR, 0) for fd in (0, 1, 2)]
            pid = os.posix_spawnp(cmd[0], cmd, os.environ, file_actions=fa)
            end = time.time() + 10
            while time.time() < end:
                done, status = os.waitpid(pid, os.WNOHANG)
                if done:
                    return os.waitstatus_to_exitcode(status)
                time.sleep(0.01)
            os.kill(pid, 9); os.waitpid(pid, 0)
            return -1
        except Exception:  # noqa: BLE001 — missing / not executable / no posix_spawn: not usable
            return -1
    run = run or _run
    # the probe is `true`, not the Python interpreter: it only asks whether the wrapper itself can exec a program, and
    # `sys.executable` may be anything at call time (a test's stand-in for `python -m khordegir` that starts children
    # and runs for seconds, an embedded / frozen build) — probing with it blocked the first export up to 10 s and
    # leaked the stand-in's grandchild
    tru = shutil.which("true")
    probe = [tru] if tru else [sys.executable, "-c", ""]
    cuts = [len(prefix)] + ([3] if len(prefix) > 3 and prefix[0] == "nice" else [])
    got: List[str] = []
    for n in cuts:
        if run(prefix[:n] + probe) == 0:
            got = prefix[:n]
            break
    _PREFIX_OK[key] = got
    return list(got)


def popen_priority_kwargs(nice: int, platform: Optional[str] = None) -> Dict[str, Any]:
    """Windows: the creation flag for a lower priority (POSIX callers use ``priority_prefix``)."""
    if (platform or sys.platform) == "win32" and nice > 0:
        return {"creationflags": 0x00004000 if nice < 19 else 0x00000040}  # BELOW_NORMAL / IDLE_PRIORITY_CLASS
    return {}


def lower_self(nice: int) -> int:
    """Lower this process's own priority to ``nice`` (never raises it). Returns the niceness now."""
    if not hasattr(os, "nice"):
        return 0
    try:
        cur = os.nice(0)
        if nice > cur:
            return os.nice(nice - cur)
        return cur
    except OSError:
        return 0


# ------------------------------------------------------------------------------------------------ running a command
class GpuEncodeFailed(RuntimeError):
    """A GPU encode failed and could not be retried on the CPU here (a streaming encode): the step is retried."""


MARK = "GPU encoder failed — retrying this step on the CPU"


def run(cmd: Sequence[str], runner: Callable[[List[str]], Any], *, decision: Optional[Dict[str, Any]] = None,
        log: Optional[Callable[[str], None]] = None) -> Any:
    """Run an ffmpeg command written with ``cpu_args`` through ``runner`` on the chosen backend; when the GPU run
    fails, remember the backend as broken and run the CPU command (same output, same quality)."""
    if smallest_span(cmd):  # Smallest upload: a software AV1 / HEVC encode (or the GPU one detected for it)
        try:
            return runner(list(cmd))
        except Exception as e:  # noqa: BLE001 — never lose the export: the H.264 Upload level instead, said out loud
            why = getattr(e, "stderr", None) or str(e)
            if log:
                log(f"⚠ Smallest upload encoder failed ({str(why).strip().splitlines()[-1][:160] if str(why).strip() else 'error'})"
                    " — encoding with H.264 (Upload quality) instead")
            cmd = h264_fallback(cmd)
    d = decision or current(cmd[0] if cmd else None)
    hw = prepare(cmd, d)
    if d.get("backend", "cpu") == "cpu" or hw == prepare(cmd, dict(d, backend="cpu")):
        return runner(hw)
    try:
        return runner(hw)
    except Exception as e:  # noqa: BLE001 — CalledProcessError, a runner's own error …
        why = getattr(e, "stderr", None) or str(e)
        mark_failed(d["backend"], why if isinstance(why, str) else str(why), cmd[0])
        _CUR.update(t=0.0, d=None)
        if log:
            log(f"⚠ {MARK} ({d.get('api')}: {str(why).strip().splitlines()[-1][:160] if str(why).strip() else 'failed'})")
        return runner(prepare(cmd, dict(d, backend="cpu", device=None)))


def popen_stream(cmd: Sequence[str], *, pin_threads: Optional[int] = None, **kw: Any) -> tuple:
    """Start a streaming encode (frames on stdin) on the chosen backend: (Popen, decision). It cannot be replayed, so
    a failure is reported with ``stream_failed`` and the step / beat is retried — on the CPU, as remembered.
    ``pin_threads`` (history renders, history/contract.x264_threads): libx264 on the CPU with exactly that many
    threads, whatever the machine or its load — the MP4 bytes then depend on the frames only."""
    d = current(cmd[0] if cmd else None)
    if pin_threads:
        d = dict(d, backend="cpu", device=None, threads=int(pin_threads))
    return subprocess.Popen(prepare(cmd, d), **kw), d


def stream_failed(d: Dict[str, Any], cmd: Sequence[str], err: str = "") -> None:
    """A streaming encode ended with an error: a GPU one is remembered as broken (the retry uses the CPU) and the
    marker line tells the background exporter to retry the step at once instead of failing the export."""
    if not d or d.get("backend", "cpu") == "cpu":
        return
    mark_failed(d["backend"], err or "streaming encode failed", cmd[0] if cmd else "")
    _CUR.update(t=0.0, d=None)
    print(f"⚠ {MARK} ({d.get('api')})", flush=True)
    raise GpuEncodeFailed(f"{MARK} ({d.get('api')})")


def headless_gpu(d: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Launch options for the headless Chromium that renders slides: on the GPU the decision uses (PRIME offload for
    NVIDIA), else Chromium's defaults. ``{"args": [...], "env": {...}}`` — empty when the CPU path is chosen."""
    d = d or current()
    if d.get("backend") == "cpu" or d.get("saving") or not sys.platform.startswith("linux"):
        return {}
    args = ["--ignore-gpu-blocklist", "--enable-gpu-rasterization", "--use-gl=angle", "--use-angle=gl-egl"]
    if d.get("backend") == "nvenc":
        from .gpu import prime_env
        return {"args": args, "env": prime_env()}
    return {"args": args}


def brief(d: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
    """What the job panel's indicator line shows: the background exporter's live status when it runs, else ``d`` (the
    decision an in-Studio job started with), else the last decision of this process. Never probes (cheap)."""
    live = read_status()
    src = live or d or _CUR.get("d")
    if not src:
        return None
    keys = ("mode", "backend", "api", "gpu", "kind", "cpu", "busy", "saving", "nice", "threads", "reason", "label")
    out = {k: src.get(k) for k in keys}
    out["live"] = bool(live)
    if live and live.get("cpu") is not None and out.get("label"):
        out["label"] = re.sub(r" — CPU \d+%", f" — CPU {live['cpu']:.0f}%", out["label"])
    return out


def summary(ffmpeg: Optional[str] = None, force: bool = False) -> Dict[str, Any]:
    """Everything Preferences → Performance and ``khordegir gpu --check`` show."""
    pr = probe(ffmpeg, force=force)
    d = current(ffmpeg, fresh=True)
    live = read_status()
    return {"mode": d["mode"], "modes": MODE_LABELS, "decision": d, "worker": live, "probe": pr,
            "failed": failed_backends(pr.get("ffmpeg") or ""), "power": d.get("power"), "cores": os.cpu_count()}
