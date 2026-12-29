"""GPU & power: use the NVIDIA card when it helps.

* ``encoder_args(crf)`` — ffmpeg video-encoder arguments for an H.264 MP4: NVIDIA NVENC (``h264_nvenc``) when it is
  available and allowed, else ``libx264``. NVENC frees the CPU and is several times faster; quality is matched with
  constant-quality VBR (``-cq``) at a level that tracks the libx264 CRF.
* ``power()`` — "ac" (plugged in), "battery", or "unknown", on Windows, Linux and macOS, with no extra packages.
* ``nvidia()`` — the NVIDIA GPU's name (from ``nvidia-smi``) or ``None``.
* ``prefer_high_performance(exe)`` — Windows only: the per-app "High performance" GPU preference that
  Settings → System → Display → Graphics writes, so Chrome / Edge draw and encode on the NVIDIA card.
* ``browser_command(url)`` — a Chrome/Edge command for the Studio in its own profile with
  ``--force_high_performance_gpu`` (only honoured by a new browser process, hence the separate profile).

Exports no longer call ``encoder_args`` (kept for older callers and tests): they write ``perf.cpu_args`` and
``perf.run`` / ``perf.prepare`` pick NVENC / VAAPI / Quick Sync / CPU from Preferences → Performance (docs/performance.md).

Policy: environment variable ``KHORDEGIR_GPU`` = ``auto`` (default: NVENC when it works and the laptop is plugged
in or has no battery), ``nvidia`` (always NVENC when it works) or ``cpu`` (never).
"""
from __future__ import annotations

import functools
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0  # CREATE_NO_WINDOW: no console flashes on Windows


def _run(cmd: List[str], timeout: float = 8) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, creationflags=_NO_WINDOW)


def policy() -> str:
    v = (os.environ.get("KHORDEGIR_GPU") or "auto").strip().lower()
    return v if v in ("auto", "nvidia", "cpu") else "auto"


@functools.lru_cache(maxsize=1)
def nvidia() -> Optional[str]:
    exe = shutil.which("nvidia-smi")
    if not exe and sys.platform == "win32":
        cand = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "nvidia-smi.exe"
        exe = str(cand) if cand.is_file() else None
    if not exe:
        return None
    try:
        r = _run([exe, "--query-gpu=name", "--format=csv,noheader"])
        name = r.stdout.strip().splitlines()[0].strip() if r.returncode == 0 and r.stdout.strip() else ""
        return name or None
    except Exception:
        return None


@functools.lru_cache(maxsize=4)
def nvenc(ffmpeg: Optional[str] = None) -> bool:
    """True when this ffmpeg has h264_nvenc AND a real 1-frame encode succeeds (driver present, GPU not busy-locked)."""
    ffmpeg = ffmpeg or shutil.which("ffmpeg")
    if not ffmpeg:
        return False
    try:
        if "h264_nvenc" not in _run([ffmpeg, "-hide_banner", "-encoders"]).stdout:
            return False
        r = _run([ffmpeg, "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "color=black:s=256x144:d=0.1",
                  "-c:v", "h264_nvenc", "-f", "null", "-"], timeout=20)
        return r.returncode == 0
    except Exception:
        return False


def power() -> str:
    try:
        if sys.platform == "win32":
            import ctypes

            class SPS(ctypes.Structure):
                _fields_ = [("ACLineStatus", ctypes.c_byte), ("BatteryFlag", ctypes.c_byte), ("BatteryLifePercent", ctypes.c_byte),
                            ("SystemStatusFlag", ctypes.c_byte), ("BatteryLifeTime", ctypes.c_ulong), ("BatteryFullLifeTime", ctypes.c_ulong)]
            s = SPS()
            if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(s)):
                return "unknown"
            if s.BatteryFlag & 128:  # no system battery: a desktop
                return "ac"
            return {1: "ac", 0: "battery"}.get(s.ACLineStatus, "unknown")
        if sys.platform == "darwin":
            out = _run(["pmset", "-g", "batt"]).stdout
            return "ac" if "AC Power" in out else "battery" if "Battery Power" in out else "unknown"
        base = Path("/sys/class/power_supply")
        if base.is_dir():
            supplies = list(base.iterdir())
            if not any((p / "type").is_file() and (p / "type").read_text().strip() == "Battery" for p in supplies):
                return "ac"
            for p in supplies:
                if (p / "type").is_file() and (p / "type").read_text().strip() == "Mains" and (p / "online").is_file():
                    return "ac" if (p / "online").read_text().strip() == "1" else "battery"
        return "unknown"
    except Exception:
        return "unknown"


def use_nvenc(ffmpeg: Optional[str] = None) -> bool:
    pol = policy()
    if pol == "cpu":
        return False
    if not nvenc(ffmpeg):
        return False
    return pol == "nvidia" or power() in ("ac", "unknown")


def encoder_args(crf: int = 18, preset: str = "medium", ffmpeg: Optional[str] = None) -> List[str]:
    """Video-encoder arguments (no input/output/pix_fmt changes beyond yuv420p)."""
    if use_nvenc(ffmpeg):
        nv_preset = {"ultrafast": "p1", "superfast": "p2", "veryfast": "p3", "faster": "p3", "fast": "p4",
                     "medium": "p5", "slow": "p6", "slower": "p7", "veryslow": "p7"}.get(preset, "p5")
        return ["-c:v", "h264_nvenc", "-preset", nv_preset, "-tune", "hq", "-rc", "vbr", "-cq", str(min(51, crf + 1)), "-b:v", "0",
                "-spatial-aq", "1", "-temporal-aq", "1", "-bf", "3", "-profile:v", "high"]
    return ["-c:v", "libx264", "-preset", preset, "-crf", str(crf)]


def status(ffmpeg: Optional[str] = None) -> Dict[str, Any]:
    nv = nvidia()
    return {"platform": platform.system(), "nvidia": nv, "nvenc": nvenc(ffmpeg) if nv or policy() == "nvidia" else False,
            "power": power(), "policy": policy(), "encoder": "h264_nvenc" if use_nvenc(ffmpeg) else "libx264"}


# ------------------------------------------------------------------------------------------------ browser on the NVIDIA GPU
def _browser_candidates() -> List[str]:
    out: List[str] = []
    if sys.platform == "win32":
        for root in filter(None, [os.environ.get("PROGRAMFILES"), os.environ.get("PROGRAMFILES(X86)"), os.environ.get("LOCALAPPDATA")]):
            out += [str(Path(root) / "Google/Chrome/Application/chrome.exe"), str(Path(root) / "Microsoft/Edge/Application/msedge.exe")]
    elif sys.platform == "darwin":
        out += ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"]
    else:
        out += [shutil.which(n) or "" for n in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge")]
    return [p for p in out if p and Path(p).is_file()]


def prime_env(base: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    """Linux hybrid laptops (Intel/AMD + NVIDIA, PRIME render offload): environment that makes a new process render on
    the NVIDIA GPU. A no-op elsewhere, or when there is no NVIDIA driver, or when KHORDEGIR_GPU=cpu."""
    env = dict(os.environ if base is None else base)
    if sys.platform.startswith("linux") and nvidia() and policy() != "cpu":
        env.update({"__NV_PRIME_RENDER_OFFLOAD": "1", "__GLX_VENDOR_LIBRARY_NAME": "nvidia",
                    "__VK_LAYER_NV_optimus": "NVIDIA_only", "__EGL_VENDOR_LIBRARY_FILENAMES": env.get("__EGL_VENDOR_LIBRARY_FILENAMES", "")})
        if not env["__EGL_VENDOR_LIBRARY_FILENAMES"]:
            nv = "/usr/share/glvnd/egl_vendor.d/10_nvidia.json"
            if Path(nv).is_file():
                env["__EGL_VENDOR_LIBRARY_FILENAMES"] = nv
            else:
                env.pop("__EGL_VENDOR_LIBRARY_FILENAMES")
    return env


def find_browser() -> Optional[str]:
    c = _browser_candidates()
    return c[0] if c else None


def browser_command(url: str, exe: Optional[str] = None, profile: Optional[Path] = None) -> List[str]:
    exe = exe or find_browser()
    if not exe:
        raise FileNotFoundError("Chrome or Edge not found")
    profile = profile or Path.home() / ".khordegir" / "studio-browser"
    profile.mkdir(parents=True, exist_ok=True)
    return [exe, f"--user-data-dir={profile}", "--force_high_performance_gpu", "--ignore-gpu-blocklist",
            "--enable-gpu-rasterization", "--enable-zero-copy", "--disable-background-timer-throttling",
            "--disable-renderer-backgrounding", "--no-first-run", "--no-default-browser-check", *_linux_switches(), f"--app={url}"]


def _linux_switches() -> List[str]:
    if not sys.platform.startswith("linux"):
        return []
    # VA-API video encode/decode (Intel/AMD); NVIDIA renders via PRIME offload (prime_env), encoding is NVENC in ffmpeg
    sw = ["--enable-features=VaapiVideoEncoder,VaapiVideoDecodeLinuxGL,AcceleratedVideoEncoder,WebRTCPipeWireCapturer"]
    if os.environ.get("WAYLAND_DISPLAY") and not os.environ.get("KHORDEGIR_WAYLAND"):
        sw.append("--ozone-platform=x11")  # XWayland: GPU offload, region capture and window placement behave reliably
    return sw


def prefer_high_performance(exe: str) -> bool:
    """Windows: set the per-app GPU preference to High performance (GpuPreference=2) for this executable."""
    if sys.platform != "win32":
        return False
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\DirectX\UserGpuPreferences") as k:
        winreg.SetValueEx(k, exe, 0, winreg.REG_SZ, "GpuPreference=2;")
    return True
