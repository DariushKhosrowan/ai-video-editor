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


def launch_chromium(pw: Any, log: Callable[[str], None] = _log_default, **kw: Any) -> Any:
    """``pw.chromium.launch(**kw)`` that installs or finds a browser when its build is missing."""
    kw.setdefault("headless", True)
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
