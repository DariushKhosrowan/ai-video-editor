"""Start headless Chromium for Playwright, healing a missing browser build on the way.

Every Playwright release wants its own Chromium build (``~/.cache/ms-playwright/chromium_headless_shell-<n>``), so
after ``pip install -U playwright`` Finish → MP4 used to fail with "Executable doesn't exist". ``launch_chromium``:

1. launches normally;
2. if the browser build is missing: runs ``<this python> -m playwright install chromium chromium-headless-shell``
   once per process (its output goes to the job log), then launches again;
3. still nothing (offline / blocked download): tries an already-installed Chromium via ``executable_path`` — another
   ms-playwright build, Google Chrome (``channel="chrome"``) or the system chromium — before giving a clear error.
"""

from __future__ import annotations

import glob
import os
import shutil
import sys
import threading
from pathlib import Path
from typing import Any, Callable, List

_install_lock = threading.Lock()
_install_tried = {"done": False, "ok": False}

FIX = ("python3 -m khordegir setup   (or: .venv/bin/python -m playwright install chromium chromium-headless-shell; "
       "blocked download: set PLAYWRIGHT_DOWNLOAD_HOST to a mirror or copy ~/.cache/ms-playwright from another PC)")


def _log_default(msg: str) -> None:
    print(msg, flush=True)


def is_missing_browser(err: BaseException) -> bool:
    m = str(err)
    return ("Executable doesn't exist" in m or "playwright install" in m or "browserType.launch: Executable" in m
            or "Failed to launch" in m and "No such file" in m)


def browsers_root() -> Path:
    env = os.environ.get("PLAYWRIGHT_BROWSERS_PATH")
    if env and env != "0":
        return Path(env).expanduser()
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Caches" / "ms-playwright"
    if os.name == "nt":
        return Path(os.environ.get("LOCALAPPDATA", Path.home())) / "ms-playwright"
    return Path.home() / ".cache" / "ms-playwright"


def _build_no(p: str) -> int:
    try:
        return int(Path(p).parts[len(browsers_root().parts)].rsplit("-", 1)[-1])
    except (ValueError, IndexError):
        return 0


def fallback_executables() -> List[str]:
    """Chromium binaries already on this machine, best first (newest ms-playwright builds, then the system ones)."""
    root = str(browsers_root())
    pats = ["chromium_headless_shell-*/chrome-*/headless_shell", "chromium_headless_shell-*/chrome-*/chrome-headless-shell",
            "chromium-*/chrome-linux*/chrome", "chromium-*/chrome-win*/chrome.exe",
            "chromium-*/chrome-mac*/Chromium.app/Contents/MacOS/Chromium"]
    found: List[str] = []
    for pat in pats:
        found += sorted(glob.glob(os.path.join(root, pat)), key=_build_no, reverse=True)
    for name in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable"):
        w = shutil.which(name)
        if w:
            found.append(w)
    for p in ("/snap/bin/chromium", "/usr/bin/chromium", "/usr/bin/chromium-browser"):
        if os.path.isfile(p):
            found.append(p)
    out: List[str] = []
    for f in found:
        if os.path.isfile(f) and os.access(f, os.X_OK) and f not in out:
            out.append(f)
    return out


def auto_install(log: Callable[[str], None] = _log_default) -> bool:
    """Install the Chromium builds this Playwright wants — once per process (a failure is not retried in a loop)."""
    with _install_lock:
        if _install_tried["done"]:
            return _install_tried["ok"]
        _install_tried["done"] = True
        from .autosetup import install_playwright_browsers
        log("Chromium for Playwright is missing — installing it once (this can take a few minutes) …")
        ok = install_playwright_browsers(log)
        log("✓ Chromium installed" if ok else "✗ Chromium download failed")
        _install_tried["ok"] = ok
        return ok


# Frame export (render.py): Chromium switches that take the machine and its load out of a frame's pixels. A frame must be
# a pure function of the DOM at its seek time; these remove the compositor paths whose result can depend on timing,
# on tiles kept from earlier frames, or on the host:
#   --run-all-compositor-stages-before-draw  every frame finishes main frame → commit → raster of ALL tiles → activate
#                                            before it is drawn (no pipelining: what a frame shows cannot depend on
#                                            how far raster got when the screenshot was taken);
#   --disable-partial-raster                 an invalidated tile is rasterised from a cleared buffer, never on top of the
#                                            pixels an earlier frame left in a recycled tile (which tile buffer is free
#                                            depends on timing and memory);
#   --num-raster-threads=1                   the same raster scheduling on 2 or 64 cores (the 2-CPU default);
#   --disable-skia-runtime-opts              Skia's baseline code paths, not ones picked from the host CPU's features;
#   --force-color-profile=srgb               no output colour profile taken from the host.
# On the 2-CPU arm64 sandbox they change no pixel (every history reference hash is unchanged); see
# docs/historical-visual-system/HANDOFF.md "trade-network render determinism".
DETERMINISTIC_RENDER_ARGS = (
    "--run-all-compositor-stages-before-draw",
    "--disable-partial-raster",
    "--num-raster-threads=1",
    "--disable-skia-runtime-opts",
    "--force-color-profile=srgb",
)


def deterministic_args(extra: Any = None) -> List[str]:
    """``DETERMINISTIC_RENDER_ARGS`` followed by ``extra`` (duplicates dropped, order kept)."""
    out: List[str] = []
    for a in list(DETERMINISTIC_RENDER_ARGS) + list(extra or []):
        if a not in out:
            out.append(a)
    return out


def launch_chromium(pw: Any, log: Callable[[str], None] = _log_default, deterministic: bool = False, **kw: Any) -> Any:
    """``pw.chromium.launch(**kw)`` that installs or finds a browser when its build is missing.
    ``deterministic=True`` (frame export) adds ``DETERMINISTIC_RENDER_ARGS`` to ``args``."""
    kw.setdefault("headless", True)
    if deterministic:
        kw["args"] = deterministic_args(kw.get("args"))
    try:
        return pw.chromium.launch(**kw)
    except Exception as e:
        if not is_missing_browser(e):
            raise
        first = e
    if auto_install(log):
        try:
            return pw.chromium.launch(**kw)
        except Exception as e:
            if not is_missing_browser(e):
                raise
    for exe in fallback_executables():
        try:
            b = pw.chromium.launch(executable_path=exe, **kw)
            log(f"Using the Chromium already on this PC: {exe}")
            return b
        except Exception:
            continue
    try:
        b = pw.chromium.launch(channel="chrome", **kw)
        log("Using Google Chrome")
        return b
    except Exception:
        pass
    raise RuntimeError(f"No Chromium for Playwright ({str(first).splitlines()[0]}). Fix: {FIX}") from first
