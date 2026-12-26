"""Khordegir Studio sets itself up: the Python environment, the optional packages and the offline data.

    python3 -m khordegir setup            # idempotent: venv, packages, Chromium for Playwright, dictionary, voice
    python3 -m khordegir setup --check    # only report (✓/✗ checklist with a fix per item)

Three layers, so nobody has to type install commands:

* **venv** (``maybe_reexec``, called from ``__main__``): Debian/Ubuntu's system Python is "externally managed"
  (PEP 668), so ``pip install`` fails there. When ``python3 -m khordegir …`` runs on the system Python it re-executes
  itself in ``<repo>/.venv/bin/python`` (created with ``--system-site-packages`` the first time a package is missing).
  ``KHORDEGIR_NO_VENV=1`` opts out; ``KHORDEGIR_VENV`` picks another venv folder.
* **setup** (``Setup``): checks every item, installs what is missing (pip with retries, then Chromium / dictionary /
  voice downloads in parallel), verifies each and keeps a progress snapshot the Studio shows as a banner.
* **runtime**: ``khordegir live`` starts ``Setup`` in a background thread (``start_background``); features start
  working when their item is ready, no restart (the dictionary and TTS caches are reset after an install).

Everything that downloads has retries + timeouts and a manual drop-in path (Iran: some hosts are slow or blocked).
"""

from __future__ import annotations

import importlib
import importlib.util
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

PKG_DIR = Path(__file__).resolve().parent
STUDIO_DIR = PKG_DIR.parent          # khordegir-studio/
REPO_ROOT = STUDIO_DIR.parent        # the git checkout (where .venv lives)
GUARD = "KHORDEGIR_VENV_ACTIVE"
# commands that may create the venv when a package is missing (the others only use a venv that already exists)
CREATE_FOR = ("setup", "live", "studio", "dictionary", "voices", "finish", "reel", "stills", "build", "render", "generate", "shorts")

# import name → pip requirement. All optional: the Studio runs without them, each feature says what it lacks.
PACKAGES: Dict[str, Dict[str, str]] = {
    "yaml": {"pip": "PyYAML>=6.0", "label": "PyYAML (project files)"},
    "playwright": {"pip": "playwright>=1.45.0", "label": "Playwright (Finish → MP4, stills)"},
    "wn": {"pip": "wn>=0.9", "label": "wn (offline dictionary)"},
    "piper": {"pip": "piper-tts>=1.2", "label": "Piper (offline read-aloud voice)"},
    "kokoro_onnx": {"pip": "kokoro-onnx>=0.4", "label": "Kokoro (natural, human-sounding read-aloud voice)"},
}
# pip on a weak line: more retries, a longer per-read timeout (pip's --timeout is a socket timeout, not a total limit);
# pip honours HTTPS_PROXY / HTTP_PROXY itself
PIP_ARGS = ["--disable-pip-version-check", "--retries", "10", "--timeout", "120", "--progress-bar", "off"]
PW_BROWSERS = ["chromium", "chromium-headless-shell"]


# ======================================================================== venv
def venv_dir() -> Path:
    return Path(os.environ.get("KHORDEGIR_VENV") or REPO_ROOT / ".venv").expanduser()


def venv_python(vdir: Optional[Path] = None) -> Path:
    v = vdir or venv_dir()
    return v / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def in_venv() -> bool:
    return sys.prefix != getattr(sys, "base_prefix", sys.prefix) or bool(os.environ.get("CONDA_PREFIX") and sys.prefix == os.environ["CONDA_PREFIX"])


def _has_module(name: str) -> bool:
    if name == "piper":
        return any(importlib.util.find_spec(m) is not None for m in ("piper_tts", "piper"))
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


def missing_packages() -> List[str]:
    return [k for k in PACKAGES if not _has_module(k)]


def reexec_target(argv: List[str], env: Optional[Dict[str, str]] = None, *, inside_venv: Optional[bool] = None,
                  venv_exists: Optional[bool] = None, missing: Optional[List[str]] = None) -> Optional[str]:
    """Decide what to do before the CLI runs: ``None`` (run here), ``"exec"`` (re-run in the venv) or ``"create"``
    (make the venv first, then re-run in it). Pure, so it is unit-tested with every input injected."""
    env = os.environ if env is None else env
    if env.get("KHORDEGIR_NO_VENV") == "1" or env.get(GUARD) == "1":
        return None
    if inside_venv if inside_venv is not None else in_venv():
        return None
    if venv_exists if venv_exists is not None else venv_python().is_file():
        return "exec"
    cmd = next((a for a in argv if not a.startswith("-")), "")
    if cmd not in CREATE_FOR or ("--check" in argv and cmd == "setup"):
        return None
    miss = missing_packages() if missing is None else missing
    return "create" if (miss or cmd == "setup") else None


def create_venv(log: Callable[[str], None] = print, python: Optional[str] = None) -> bool:
    v = venv_dir()
    log(f"Creating the Python environment {v} (--system-site-packages) …")
    try:
        r = subprocess.run([python or sys.executable, "-m", "venv", "--system-site-packages", str(v)],
                           capture_output=True, text=True, timeout=300)
    except (OSError, subprocess.TimeoutExpired) as e:
        log(f"✗ could not create it: {e}")
        return False
    if r.returncode != 0 or not venv_python(v).is_file():
        tail = (r.stderr or r.stdout or "").strip().splitlines()
        log("✗ could not create it" + (": " + tail[-1] if tail else ""))
        log("  fix: sudo apt install python3-venv   (then run the same command again)")
        return False
    return True


def maybe_reexec(argv: Optional[List[str]] = None) -> None:
    """Called first thing by ``python3 -m khordegir``: move into <repo>/.venv when that is where the packages live."""
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        what = reexec_target(argv)
    except Exception:  # never block the CLI over this
        return
    if what is None:
        return
    if what == "create" and not create_venv(lambda m: print(m, file=sys.stderr)):
        return  # run on the system Python; setup reports what is missing and how to fix it
    py = venv_python()
    env = dict(os.environ, **{GUARD: "1"})
    cmd = [str(py), "-m", "khordegir", *argv]
    sys.stdout.flush(); sys.stderr.flush()
    try:
        if os.name == "nt":
            sys.exit(subprocess.call(cmd, env=env))
        os.execve(str(py), cmd, env)
    except OSError as e:
        print(f"(could not switch to {py}: {e} — continuing with {sys.executable})", file=sys.stderr)


# ======================================================================== checks + installs
def _retry(fn: Callable[[], Any], tries: int = 3, wait: float = 3.0, log: Callable[[str], None] = print, what: str = "") -> Any:
    last: Optional[BaseException] = None
    for i in range(1, tries + 1):
        try:
            return fn()
        except Exception as e:  # network: slow / reset / blocked
            last = e
            if i < tries:
                log(f"  {what or 'step'} failed ({e}) — retry {i}/{tries - 1} in {wait:.0f} s")
                time.sleep(wait)
                wait *= 2
    assert last is not None
    raise last


def _stream(cmd: List[str], log: Callable[[str], None], timeout: float, on_line: Optional[Callable[[str], None]] = None) -> int:
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    timer = threading.Timer(timeout, p.kill)
    timer.start()
    try:
        assert p.stdout is not None
        for line in p.stdout:
            line = line.rstrip()
            if line:
                log("    " + line[-300:])
                if on_line:
                    on_line(line)
        return p.wait()
    finally:
        timer.cancel()


def _pw_launch_ok(python: Optional[str] = None, timeout: float = 60) -> bool:
    """Can this Python's Playwright start headless Chromium? (Checked in a child process: launching is the only
    reliable test — the build a Playwright version wants changes with every release.)"""
    code = ("from playwright.sync_api import sync_playwright\n"
            "with sync_playwright() as pw:\n b = pw.chromium.launch(headless=True); b.close()\n")
    try:
        r = subprocess.run([python or sys.executable, "-c", code], capture_output=True, timeout=timeout)
        return r.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def install_playwright_browsers(log: Callable[[str], None] = print, python: Optional[str] = None, tries: int = 2,
                                on_line: Optional[Callable[[str], None]] = None, timeout: float = 1800) -> bool:
    cmd = [python or sys.executable, "-m", "playwright", "install", *PW_BROWSERS]
    for i in range(1, tries + 1):
        log(f"  $ {' '.join(cmd)}" + (f"   (retry {i - 1})" if i > 1 else ""))
        try:
            if _stream(cmd, log, timeout, on_line) == 0:
                return True
        except OSError as e:
            log(f"  {e}")
        if i < tries:
            time.sleep(5)
    return False


class Item:
    def __init__(self, key: str, label: str, hint: str) -> None:
        self.key, self.label, self.hint = key, label, hint
        self.ok: Optional[bool] = None
        self.state = "pending"   # pending | checking | installing | ok | failed | skipped
        self.progress = 0.0
        self.detail = ""

    def doc(self) -> Dict[str, Any]:
        return {"key": self.key, "label": self.label, "ok": self.ok, "state": self.state,
                "progress": round(self.progress, 2), "detail": self.detail[-200:], "hint": "" if self.ok else self.hint}


class Setup:
    """The whole setup as data: ``check()`` fills each item's ok, ``run()`` installs what is missing (idempotent)."""

    def __init__(self, log: Callable[[str], None] = print, voice: bool = True, browsers: bool = True) -> None:
        self.log_fn = log
        self.lock = threading.RLock()
        self.running = False
        self.finished = False
        self.started_at: Optional[float] = None
        self.lines: List[str] = []
        self.did_install = False
        self.job_id = ""
        self.voice, self.browsers = voice, browsers
        stu = f"cd {STUDIO_DIR} && "
        py = str(venv_python()) if venv_python().is_file() else "python3"
        self.items: Dict[str, Item] = {
            "venv": Item("venv", "Python environment (.venv)", "sudo apt install python3-venv, then: python3 -m khordegir setup"),
            "packages": Item("packages", "Python packages (wn, piper-tts, kokoro-onnx, playwright, PyYAML)",
                             f"{stu}{py} -m pip install " + " ".join(p["pip"] for p in PACKAGES.values())
                             + "   (slow PyPI: set PIP_INDEX_URL to a mirror)"),
            "browser": Item("browser", "Chromium for Finish → MP4 (Playwright)",
                            f"{py} -m playwright install chromium chromium-headless-shell   (blocked: set PLAYWRIGHT_DOWNLOAD_HOST"
                            " to a mirror, or copy ~/.cache/ms-playwright from another PC)"),
            "dictionary": Item("dictionary", "Offline English dictionary (WordNet + CMUdict + simple definitions + pictures index, ~34 MB)",
                               f"{stu}python3 -m khordegir dictionary --install"),
            "voice": Item("voice", "Offline read-aloud voices (natural Kokoro reader 120 MB + Piper 63 MB)",
                          f"{stu}python3 -m khordegir voices --install   (Hugging Face blocked: download the 2 files elsewhere,"
                          " then: python3 -m khordegir voices --from <folder>)"),
        }
        if not voice:
            self.items.pop("voice")
        if not browsers:
            self.items.pop("browser")

    # ------------------------------------------------------------------ log / snapshot
    def log(self, msg: str) -> None:
        with self.lock:
            self.lines = (self.lines + [msg])[-200:]
        try:
            self.log_fn(msg)
        except Exception:
            pass

    def snapshot(self) -> Dict[str, Any]:
        with self.lock:
            items = [i.doc() for i in self.items.values()]
            active = [i for i in self.items.values() if i.state == "installing"]
            todo = [i for i in self.items.values() if i.ok is not True]
            pct = sum((1.0 if i.ok else i.progress) for i in self.items.values()) / max(1, len(self.items))
            msg = ""
            if active:
                a = active[0]
                msg = f"Setting up {a.label.split(' (')[0][0].lower() + a.label.split(' (')[0][1:]}… {int(a.progress * 100)}%"
            elif self.finished and not todo:
                msg = "Ready" if self.did_install else ""
            elif self.finished:
                msg = "Setup incomplete: " + ", ".join(i.label.split(" (")[0] for i in todo)
            return {"running": self.running, "finished": self.finished, "ready": self.finished and not todo,
                    "installed": self.did_install,
                    "percent": round(pct * 100), "message": msg, "items": items, "log": self.lines[-12:]}

    def busy(self, key: str) -> bool:
        """Is ``key`` still being set up (so a feature should say "Installing…" instead of an error)?"""
        with self.lock:
            it = self.items.get(key)
            if not it or it.ok:
                return False
            return self.running and it.state != "failed"

    def _set(self, key: str, **kw: Any) -> None:
        with self.lock:
            it = self.items.get(key)
            if it:
                if kw.get("state") == "installing":
                    self.did_install = True
                for k, v in kw.items():
                    setattr(it, k, v)

    # ------------------------------------------------------------------ checks
    def check_venv(self) -> bool:
        return in_venv() or not _externally_managed()

    def check_packages(self) -> List[str]:
        importlib.invalidate_caches()
        return [k for k in missing_packages() if self.voice or k not in ("piper", "kokoro_onnx")]

    def check_dictionary(self) -> bool:
        from . import dictionary as dic
        return bool(dic.status().get("complete"))

    def check_voice(self) -> bool:
        from . import offline_tts as tts
        piper_ok = tts.piper_installed() and tts.model_ready()
        if tts.kokoro_installed():
            return tts.kokoro_ready() and (piper_ok or not tts.piper_installed())
        return piper_ok

    def check_browser(self) -> bool:
        return _has_module("playwright") and _pw_launch_ok()

    def check(self) -> Dict[str, Any]:
        self._set("venv", ok=self.check_venv())
        miss = self.check_packages()
        self._set("packages", ok=not miss, detail=("missing: " + ", ".join(PACKAGES[m]["pip"] for m in miss)) if miss else "")
        for key, fn in (("dictionary", self.check_dictionary), ("voice", self.check_voice), ("browser", self.check_browser)):
            if key in self.items:
                try:
                    ok = bool(fn())
                except Exception as e:
                    ok = False
                    self._set(key, detail=str(e))
                self._set(key, ok=ok)
        with self.lock:
            for it in self.items.values():
                if it.ok:
                    it.state, it.progress = "ok", 1.0
        return self.snapshot()

    # ------------------------------------------------------------------ installs
    def install_packages(self) -> None:
        miss = self.check_packages()
        if not miss:
            self._set("packages", ok=True, state="ok", progress=1.0); return
        self._set("packages", state="installing", progress=0.05)
        if not in_venv() and _externally_managed():
            self._set("packages", ok=False, state="failed", detail="the system Python is externally managed and there is no .venv")
            return
        reqs = [PACKAGES[m]["pip"] for m in miss]
        self.log(f"Installing {', '.join(reqs)} into {sys.prefix}")
        seen = [0]

        def on_line(line: str) -> None:
            if line.startswith(("Collecting", "Downloading", "Installing collected")):
                seen[0] += 1
                self._set("packages", progress=min(0.9, 0.05 + seen[0] * 0.04))
        base = [sys.executable, "-m", "pip", "install", *PIP_ARGS]
        code = _stream(base + reqs, self.log, 1800, on_line)
        if code != 0 and len(reqs) > 1:  # one blocked package must not sink the others
            for r in reqs:
                _stream(base + [r], self.log, 1200, on_line)
        importlib.invalidate_caches()
        left = self.check_packages()
        self._set("packages", ok=not left, state="ok" if not left else "failed", progress=1.0 if not left else 0.0,
                  detail=("still missing: " + ", ".join(PACKAGES[m]["pip"] for m in left)) if left else "")

    def install_dictionary(self) -> None:
        from . import dictionary as dic
        if self.check_dictionary():
            self._set("dictionary", ok=True, state="ok", progress=1.0); return
        if not _has_module("wn"):
            self._set("dictionary", ok=False, state="failed", detail="needs the wn package"); return
        self._set("dictionary", state="installing", progress=0.02)

        def prog(frac: float, what: str = "") -> None:
            self._set("dictionary", progress=max(0.02, min(0.98, frac)), detail=what)
        try:
            _retry(lambda: dic.install(log=self.log, progress=prog), log=self.log, what="dictionary download")
            dic.reset()
            ok = self.check_dictionary()
        except Exception as e:
            ok = False
            self._set("dictionary", detail=str(e))
            self.log(f"✗ dictionary: {e}")
        self._set("dictionary", ok=ok, state="ok" if ok else "failed", progress=1.0 if ok else 0.0)

    def install_voice(self) -> None:
        from . import offline_tts as tts
        importlib.invalidate_caches()
        if self.check_voice():
            self._set("voice", ok=True, state="ok", progress=1.0); return
        if not tts.piper_installed() and not tts.kokoro_installed():
            self._set("voice", ok=False, state="failed", detail="needs the kokoro-onnx or piper-tts package"); return
        self._set("voice", state="installing", progress=0.02)
        errs = []
        # the natural Kokoro reader first (0–70 %), then Piper as the fallback voice (70–100 %)
        if tts.kokoro_installed() and not tts.kokoro_ready():
            try:
                _retry(lambda: tts.install_kokoro(log=self.log, progress=lambda f: self._set("voice", progress=max(0.02, min(0.7, 0.7 * f)))),
                       log=self.log, what="natural voice download")
            except Exception as e:
                errs.append(f"Kokoro: {e}")
                self.log(f"✗ natural voice: {e}")
        if tts.piper_installed() and not tts.model_ready():
            try:
                _retry(lambda: tts.install(log=self.log, progress=lambda f: self._set("voice", progress=max(0.7, min(0.98, 0.7 + 0.3 * f)))),
                       log=self.log, what="voice download")
            except Exception as e:
                errs.append(f"Piper: {e}")
                self.log(f"✗ voice: {e}")
        tts.reset()
        ok = self.check_voice()
        if errs:
            self._set("voice", detail="; ".join(errs))
        self._set("voice", ok=ok, state="ok" if ok else "failed", progress=1.0 if ok else 0.0)

    def install_browser(self) -> None:
        if not _has_module("playwright"):
            self._set("browser", ok=False, state="failed", detail="needs the playwright package"); return
        if _pw_launch_ok():
            self._set("browser", ok=True, state="ok", progress=1.0); return
        self._set("browser", state="installing", progress=0.02)
        n = [0]

        def on_line(line: str) -> None:
            if "%" in line or "downloaded to" in line.lower():
                n[0] += 1
                self._set("browser", progress=min(0.95, 0.02 + n[0] * 0.01))
        ok = install_playwright_browsers(self.log, on_line=on_line) and _pw_launch_ok()
        self._set("browser", ok=ok, state="ok" if ok else "failed", progress=1.0 if ok else 0.0)

    def job(self, progress: Optional[Callable[[Dict[str, Any]], None]] = None, argv: Optional[List[str]] = None):
        """The setup as a steps.Job (manifest + registry entry, shown in the Studio's job panel, `khordegir jobs`):
        one step per item. Every item is checked first and only installed when missing (idempotent), so the steps
        always run (``force``) and a finished one costs a check; a failed item keeps its reason + fix and the others
        still run. Downloads inside use the resumable ``steps.download``."""
        from . import steps as stp

        def item_step(key: str, fn: Callable[[], None]) -> Callable[[Any], Dict[str, Any]]:
            def run(ctx) -> Dict[str, Any]:
                it = self.items[key]
                if not it.ok:
                    fn()
                if not self.items[key].ok:
                    e = stp.StepFailed(key, f"{it.label}: {it.detail or 'not installed'}", it.hint)
                    raise e
                return {"ok": True}
            return run

        def venv(ctx) -> Dict[str, Any]:
            if not self.items["venv"].ok:
                raise stp.StepFailed("venv", "no virtual environment: pip cannot install into the system Python (PEP 668)",
                                     self.items["venv"].hint)
            return {"ok": True}
        job = stp.Job("setup", stp.config_dir() / "setup", kind="setup", title="Setup (packages, Chromium, dictionary, voice)",
                      log=self.log, progress=progress, argv=argv, parallel=3)
        job.add(stp.Step("venv", venv, label=self.items["venv"].label, required=False, retries=0, weight=0.1))
        job.add(stp.Step("packages", item_step("packages", self.install_packages), label=self.items["packages"].label,
                         deps=["venv"], required=False, retries=0, weight=3.0))
        for key, fn in (("dictionary", self.install_dictionary), ("voice", self.install_voice), ("browser", self.install_browser)):
            if key in self.items:
                job.add(stp.Step(key, item_step(key, fn), label=self.items[key].label, deps=["packages"], required=False,
                                 retries=0, weight={"dictionary": 2.0, "voice": 4.0, "browser": 8.0}[key]))
        return job

    def run(self, check_first: bool = True, progress: Optional[Callable[[Dict[str, Any]], None]] = None,
            argv: Optional[List[str]] = None) -> Dict[str, Any]:
        from . import steps as stp
        with self.lock:
            if self.running:
                return self.snapshot()
            self.running, self.finished, self.started_at = True, False, time.time()
        try:
            if check_first:
                with self.lock:
                    for it in self.items.values():
                        it.state = "checking"
                self.check()
                with self.lock:
                    for it in self.items.values():
                        if it.state == "checking":
                            it.state = "pending"
            if not self.items["venv"].ok:
                self.log("✗ no virtual environment: pip cannot install into the system Python (PEP 668)")
            job = self.job(progress=progress, argv=argv)
            self.job_id = job.id
            try:
                job.run(force=list(job.steps))
            except stp.JobLocked as e:
                self.log(f"✗ {e}")
            except stp.StepFailed:
                pass  # the failed items keep their reason + fix in the checklist and in the job's manifest
            except Exception as e:  # noqa: BLE001
                self.log(f"✗ {e}")
        finally:
            with self.lock:
                self.running, self.finished = False, True
                for it in self.items.values():
                    if it.state in ("pending", "checking", "installing"):
                        it.state = "ok" if it.ok else "failed"
        return self.snapshot()

    def start_background(self) -> threading.Thread:
        t = threading.Thread(target=self.run, name="khordegir-setup", daemon=True)
        t.start()
        return t


def _externally_managed() -> bool:
    import sysconfig
    try:
        return (Path(sysconfig.get_paths()["stdlib"]) / "EXTERNALLY-MANAGED").is_file()
    except Exception:
        return False


def format_checklist(snap: Dict[str, Any]) -> str:
    out = []
    for it in snap["items"]:
        mark = "✓" if it["ok"] else "✗"
        out.append(f"  {mark} {it['label']}" + (f" — {it['detail']}" if it["detail"] and not it["ok"] else ""))
        if not it["ok"] and it["hint"]:
            out.append(f"      fix: {it['hint']}")
    return "\n".join(out)


def setup_cmd(check_only: bool = False, voice: bool = True, browsers: bool = True, progress: Any = None,
              argv: Optional[List[str]] = None) -> int:
    print(f"Khordegir Studio setup · Python {sys.version.split()[0]} · {sys.executable}")
    s = Setup(log=lambda m: print(m, flush=True), voice=voice, browsers=browsers)
    snap = s.check() if check_only else s.run(progress=progress, argv=argv)
    if check_only:
        s.finished = True
        snap = s.snapshot()
    print("\n" + format_checklist(snap))
    bad = [i for i in snap["items"] if not i["ok"]]
    if bad:
        print("\nSome items are missing" + (" — run: python3 -m khordegir setup" if check_only else
              " — the fix per item is above; the Studio also retries on every start."))
        return 1
    print("\nAll set. Start the Studio: python3 -m khordegir live")
    return 0
