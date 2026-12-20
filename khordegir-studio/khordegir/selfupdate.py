"""One-click self-update of a git checkout (Help → Update…, the desktop app's App → Update…, ``khordegir update``).

    python3 -m khordegir update --check     # is there anything new? (fetches; prints the commits)
    python3 -m khordegir update             # stash your changes, fast-forward, reinstall what changed, done
    python3 -m khordegir update --rollback  # back to the commit before the last update

What it does, in order, and how each failure is handled (never loses work):

1. **Your own changes.** ``git status``: uncommitted changes are stashed (``git stash push -u``, message
   ``khordegir-update …``) and put back after the update. With ``stash=False`` the update stops and lists the files.
2. **Fetch.** ``git fetch origin`` (60 s). Offline → "could not reach GitHub", nothing changed.
3. **Fast-forward only.** The current branch moves to its upstream (``origin/<branch>``, else ``origin/master``) with
   ``git merge --ff-only``. A branch with its own commits that are not on GitHub cannot be fast-forwarded → a plain
   message; nothing changed. A detached checkout is refused.
4. **Dependencies only when they changed.** ``package.json`` / ``package-lock.json`` → ``npm install`` (repo root);
   ``desktop/package*.json`` → ``npm install`` in ``desktop/``; ``khordegir-studio/requirements*.txt`` /
   ``pyproject.toml`` → ``python -m khordegir setup`` (the venv). Rebuild: the stage bundle check
   (``npm run build`` = node --check of the JS) when JS changed.
5. **Rollback** on any failure after the move (dependency install, build, conflict): ``git reset --keep <previous>``,
   the previous dependency state reinstalled when it had changed, your stash put back.
6. **Your changes back.** ``git stash apply``; a clash with the update leaves the tree as updated and keeps your
   changes in the stash (named in the message) — nothing is lost.
7. **Restart + what changed.** The result (commits, files) is saved to ``~/.khordegir/update-state.json``; the Studio
   restarts (desktop: the whole app via ``khordegirDesktop.restartApp``; browser: the server re-executes itself) and
   shows the commit list once.

Tests run every step against real throw-away git repositories (tests/test_selfupdate.py).
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

PKG_DIR = Path(__file__).resolve().parent
NPM_ROOT_FILES = ("package.json", "package-lock.json")
NPM_DESKTOP_FILES = ("desktop/package.json", "desktop/package-lock.json")
PY_FILES = ("khordegir-studio/requirements.txt", "khordegir-studio/requirements-voice.txt", "khordegir-studio/pyproject.toml")
APP_CODE = ("desktop/main.js", "desktop/preload.js", "desktop/lib/")
CHECK_EVERY = 30 * 60

_PROG: Dict[str, Any] = {"running": False, "step": "", "log": [], "result": None, "error": ""}
_LOCK = threading.Lock()


class UpdateError(RuntimeError):
    def __init__(self, msg: str, code: str = "error") -> None:
        super().__init__(msg)
        self.code = code


# ------------------------------------------------------------------ helpers
def state_file() -> Path:
    from .prefs_store import config_dir
    return config_dir() / "update-state.json"


def _state() -> Dict[str, Any]:
    f = state_file()
    try:
        return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    except ValueError:
        return {}


def _save_state(d: Dict[str, Any]) -> None:
    from .steps import atomic_write_json
    try:
        atomic_write_json(state_file(), d)
    except OSError:
        pass


def repo_root(start: Optional[Path] = None) -> Optional[Path]:
    env = os.environ.get("KHORDEGIR_REPO")
    if env:
        return Path(env).expanduser().resolve()
    try:
        r = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=str(start or PKG_DIR), capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return Path(r.stdout.strip()) if r.returncode == 0 and r.stdout.strip() else None


def git(root: Path, *args: str, timeout: float = 60, check: bool = True) -> subprocess.CompletedProcess:
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", LC_ALL="C")
    try:
        r = subprocess.run(["git", *args], cwd=str(root), capture_output=True, text=True, timeout=timeout, env=env)
    except subprocess.TimeoutExpired:
        raise UpdateError(f"git {args[0]} took too long (no answer from GitHub?) — check the internet connection and try again", "offline")
    if check and r.returncode != 0:
        raise UpdateError(f"git {' '.join(args[:2])} failed: {(r.stderr or r.stdout).strip()[:400]}")
    return r


def _head(root: Path) -> str:
    return git(root, "rev-parse", "HEAD").stdout.strip()


def _branch(root: Path) -> str:
    r = git(root, "symbolic-ref", "--short", "-q", "HEAD", check=False)
    return r.stdout.strip()


def _target(root: Path, branch: str, want: Optional[str] = None) -> str:
    """origin/<want or current branch> if it exists, else origin/master (else origin/main)."""
    for cand in ([f"origin/{want}"] if want else []) + ([f"origin/{branch}"] if branch else []) + ["origin/master", "origin/main"]:
        if git(root, "rev-parse", "--verify", "-q", cand, check=False).returncode == 0:
            return cand
    raise UpdateError("this copy has no origin/master to update from (is it a clone of the GitHub repository?)", "no_remote")


def dirty_files(root: Path) -> List[str]:
    out = git(root, "status", "--porcelain").stdout.splitlines()
    return [ln[3:] for ln in out if ln.strip() and not ln[3:].startswith((".khordegir-jobs", ".venv"))]


def commits_between(root: Path, a: str, b: str, limit: int = 50) -> List[Dict[str, str]]:
    r = git(root, "log", "--format=%H%x1f%h%x1f%s%x1f%an%x1f%cI", f"-{limit}", f"{a}..{b}", check=False)
    out = []
    for ln in r.stdout.splitlines():
        p = ln.split("\x1f")
        if len(p) == 5:
            out.append({"sha": p[0], "short": p[1], "subject": p[2], "author": p[3], "date": p[4]})
    return out


def changed_files(root: Path, a: str, b: str) -> List[str]:
    return [x for x in git(root, "diff", "--name-only", a, b, check=False).stdout.splitlines() if x]


def _fetch(root: Path) -> None:
    r = git(root, "fetch", "--quiet", "origin", timeout=90, check=False)
    if r.returncode != 0:
        msg = (r.stderr or "").lower()
        if any(w in msg for w in ("could not resolve", "unable to access", "network", "timed out", "connection", "could not read")):
            raise UpdateError("could not reach GitHub — check the internet connection (or VPN) and try again; nothing was changed", "offline")
        raise UpdateError(f"could not fetch updates: {(r.stderr or r.stdout).strip()[:300]}", "fetch")


# ------------------------------------------------------------------ status (the "Update available" badge)
def status(fetch: bool = False, root: Optional[Path] = None) -> Dict[str, Any]:
    """{available, behind, commits, branch, target, dirty, fetched_at, ...}. ``fetch`` contacts GitHub first (the Studio
    asks with fetch at most every 30 min for the badge, and always when the Update dialog opens)."""
    root = root or repo_root()
    st = _state()
    base: Dict[str, Any] = {"ok": True, "available": False, "behind": 0}
    if st.get("last_update") and not st.get("seen"):
        base["just_updated"] = st["last_update"]
    if root is None or not (root / ".git").exists():
        return dict(base, updatable=False, reason="this is an installed package, not a git checkout — update it by installing the new release")
    try:
        if fetch:
            _fetch(root)
            st["fetched_at"] = time.time()
            _save_state(st)
        branch = _branch(root)
        if not branch:
            return dict(base, updatable=False, reason="this copy is on a fixed commit (detached), not a branch")
        target = _target(root, branch)
        head = _head(root)
        behind = int(git(root, "rev-list", "--count", f"HEAD..{target}").stdout.strip() or 0)
        ahead = int(git(root, "rev-list", "--count", f"{target}..HEAD").stdout.strip() or 0)
        master_ahead = 0
        if target != "origin/master" and git(root, "rev-parse", "--verify", "-q", "origin/master", check=False).returncode == 0:
            master_ahead = int(git(root, "rev-list", "--count", "HEAD..origin/master").stdout.strip() or 0)
        return dict(base, updatable=True, branch=branch, target=target, head=head[:7], behind=behind, ahead=ahead,
                    available=behind > 0 and ahead == 0, diverged=behind > 0 and ahead > 0, master_ahead=master_ahead,
                    commits=commits_between(root, "HEAD", target, 30), dirty=dirty_files(root),
                    fetched_at=st.get("fetched_at", 0), previous=st.get("previous", ""))
    except UpdateError as e:
        return dict(base, updatable=True, error=str(e), code=e.code)


def mark_seen() -> Dict[str, Any]:
    st = _state()
    st["seen"] = True
    _save_state(st)
    return {"ok": True}


# ------------------------------------------------------------------ dependencies + build
def _run(cmd: List[str], cwd: Path, log: Callable[[str], None], timeout: float = 1800) -> None:
    log("$ " + " ".join(cmd))
    try:
        r = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        raise UpdateError(f"{cmd[0]} is not installed — needed to install the updated dependencies", "deps")
    except subprocess.TimeoutExpired:
        raise UpdateError(f"{' '.join(cmd[:3])} took too long", "deps")
    if r.returncode != 0:
        raise UpdateError(f"{' '.join(cmd[:3])} failed: {(r.stderr or r.stdout).strip()[-400:]}", "deps")


def plan_actions(files: List[str]) -> Dict[str, bool]:
    fs = set(files)
    return {"npm_root": any(f in fs for f in NPM_ROOT_FILES),
            "npm_desktop": any(f in fs for f in NPM_DESKTOP_FILES),
            "python": any(f in fs for f in PY_FILES),
            "build": any(f.endswith(".js") and not f.startswith("desktop/") for f in fs),
            "app_restart": any(f.startswith(APP_CODE) for f in fs)}


def install_deps(root: Path, acts: Dict[str, bool], log: Callable[[str], None], runner: Optional[Callable[..., None]] = None) -> List[str]:
    run = runner or _run
    done = []
    if acts.get("npm_root") and (root / "package.json").is_file():
        run(["npm", "install", "--no-audit", "--no-fund"], root, log)
        done.append("npm (studio editor)")
    if acts.get("npm_desktop") and (root / "desktop" / "package.json").is_file():
        run(["npm", "install", "--no-audit", "--no-fund"], root / "desktop", log)
        done.append("npm (desktop app)")
    if acts.get("python"):
        run([sys.executable, "-m", "khordegir", "setup"], root / "khordegir-studio", log)
        done.append("Python packages")
    if acts.get("build") and (root / "package.json").is_file() and shutil.which("npm"):
        run(["npm", "run", "--silent", "build"], root, log, timeout=600)
        done.append("build check")
    return done


# ------------------------------------------------------------------ the update
def update(stash: bool = True, branch: Optional[str] = None, root: Optional[Path] = None,
           log: Callable[[str], None] = print, runner: Optional[Callable[..., None]] = None,
           step: Callable[[str], None] = lambda s: None) -> Dict[str, Any]:
    root = root or repo_root()
    if root is None or not (root / ".git").exists():
        raise UpdateError("this is an installed package, not a git checkout — install the new release instead", "not_git")
    cur = _branch(root)
    if not cur:
        raise UpdateError("this copy is on a fixed commit (detached HEAD) — switch to a branch first (git switch master)", "detached")
    if git(root, "rev-parse", "-q", "--verify", "MERGE_HEAD", check=False).returncode == 0 or (root / ".git" / "rebase-merge").exists():
        raise UpdateError("a merge or rebase is in progress in this copy — finish or abort it first", "busy")
    step("changes")
    dirty = dirty_files(root)
    stash_ref = ""
    if dirty:
        if not stash:
            raise UpdateError("you have changes that are not committed: " + ", ".join(dirty[:8]) + (" …" if len(dirty) > 8 else "")
                              + " — commit them, or let the update put them aside and back (stash)", "dirty")
        msg = f"khordegir-update {time.strftime('%Y-%m-%d %H:%M:%S')}"
        git(root, "stash", "push", "-u", "-m", msg)
        stash_ref = git(root, "rev-parse", "stash@{0}").stdout.strip()
        log(f"your {len(dirty)} changed file(s) put aside safely (git stash “{msg}”)")

    def restore_stash() -> str:
        if not stash_ref:
            return ""
        r = git(root, "stash", "apply", "--index", stash_ref, check=False)
        if r.returncode != 0:
            r = git(root, "stash", "apply", stash_ref, check=False)
        if r.returncode == 0:
            idx = _stash_index(root, stash_ref)
            if idx is not None:
                git(root, "stash", "drop", f"stash@{{{idx}}}", check=False)
            log("✓ your own changes are back")
            return ""
        git(root, "reset", "--hard", "-q", "HEAD", check=False)  # undo the half-applied stash; the stash itself is kept
        git(root, "clean", "-fdq", "-e", ".venv", "-e", "node_modules", check=False)
        return ("your own changes clash with the update, so they were kept aside in the git stash "
                f"(“{git(root, 'log', '-1', '--format=%s', stash_ref, check=False).stdout.strip()}”) — nothing is lost; "
                "get them back with `git stash list` / `git stash apply`")
    try:
        step("fetch")
        _fetch(root)
        target = _target(root, cur, branch)
        prev = _head(root)
        behind = int(git(root, "rev-list", "--count", f"HEAD..{target}").stdout.strip() or 0)
        if behind == 0:
            note = restore_stash()
            st = _state()
            st["fetched_at"] = time.time()
            _save_state(st)
            return {"ok": True, "updated": False, "message": "already up to date", "branch": cur, "target": target,
                    "stash_note": note}
        step("pull")
        r = git(root, "merge", "--ff-only", "-q", target, check=False)
        if r.returncode != 0:
            ahead = int(git(root, "rev-list", "--count", f"{target}..HEAD").stdout.strip() or 0)
            raise UpdateError(
                f"this copy has {ahead} commit(s) of its own on “{cur}” that are not on GitHub, so it cannot simply move "
                f"forward to {target} — nothing was changed. Push or merge those commits first (or switch to master)."
                if ahead else f"could not move forward to {target}: {(r.stderr or r.stdout).strip()[:300]}", "no_ff")
        new = _head(root)
        files = changed_files(root, prev, new)
        commits = commits_between(root, prev, new)
        log(f"✓ moved {cur} {prev[:7]} → {new[:7]} ({len(commits)} commit(s), {len(files)} file(s))")
        acts = plan_actions(files)
        try:
            step("deps")
            installed = install_deps(root, acts, log, runner)
        except UpdateError as e:
            step("rollback")
            log(f"✗ {e} — rolling back to {prev[:7]}")
            git(root, "reset", "--keep", "-q", prev, check=False)
            try:
                install_deps(root, acts, log, runner)  # the previous dependency state
            except UpdateError:
                pass
            note = restore_stash()
            raise UpdateError(f"the update was rolled back to {prev[:7]} because installing what it needs failed: {e}"
                              + (f" ({note})" if note else ""), "rolled_back")
        step("restore")
        note = restore_stash()
        res = {"ok": True, "updated": True, "branch": cur, "target": target, "from": prev, "to": new, "commits": commits,
               "files": files[:200], "installed": installed, "restart_app": acts["app_restart"], "stash_note": note,
               "at": time.strftime("%Y-%m-%dT%H:%M:%S")}
        st = _state()
        st.update(previous=prev, last_update=res, seen=False, fetched_at=time.time())
        _save_state(st)
        return res
    except UpdateError:
        if stash_ref and _stash_index(root, stash_ref) is not None and not dirty_files(root):
            restore_stash()
        raise


def _stash_index(root: Path, ref: str) -> Optional[int]:
    r = git(root, "stash", "list", "--format=%H", check=False)
    for i, h in enumerate(r.stdout.split()):
        if h == ref:
            return i
    return None


def rollback(root: Optional[Path] = None, log: Callable[[str], None] = print, runner: Optional[Callable[..., None]] = None) -> Dict[str, Any]:
    """Back to the commit before the last update (keeps local changes; refuses when they would be overwritten)."""
    root = root or repo_root()
    st = _state()
    prev = st.get("previous")
    if not root or not prev:
        raise UpdateError("there is no earlier update to roll back", "nothing")
    head = _head(root)
    files = changed_files(root, prev, head)
    r = git(root, "reset", "--keep", "-q", prev, check=False)
    if r.returncode != 0:
        raise UpdateError("could not roll back without overwriting your uncommitted changes — commit or stash them first", "dirty")
    install_deps(root, plan_actions(files), log, runner)
    st.update(previous="", last_update={"ok": True, "rolled_back": True, "from": head, "to": prev, "commits": [], "at": time.strftime("%Y-%m-%dT%H:%M:%S")},
              seen=False)
    _save_state(st)
    log(f"✓ rolled back {head[:7]} → {prev[:7]}")
    return {"ok": True, "from": head, "to": prev}


# ------------------------------------------------------------------ Studio: background run + restart
def start(app: Any = None, stash: bool = True, branch: Optional[str] = None) -> Dict[str, Any]:
    with _LOCK:
        if _PROG["running"]:
            return {"ok": True, "running": True}
        _PROG.update(running=True, step="changes", log=[], result=None, error="", code="")

    def run() -> None:
        try:
            _PROG["result"] = update(stash=bool(stash), branch=branch, log=_PROG["log"].append, step=lambda s: _PROG.update(step=s))
        except UpdateError as e:
            _PROG.update(error=str(e), code=e.code)
        except Exception as e:  # noqa: BLE001
            _PROG.update(error=f"unexpected: {e}", code="error")
        finally:
            _PROG["running"] = False
    threading.Thread(target=run, name="khordegir-update", daemon=True).start()
    return {"ok": True, "started": True}


def progress() -> Dict[str, Any]:
    return {"ok": True, **{k: (list(v) if isinstance(v, list) else v) for k, v in _PROG.items()}}


def restart_server(delay: float = 0.6) -> Dict[str, Any]:
    """Re-execute this Python process (same arguments) so the server runs the updated code. The page polls /live/ping
    and reloads. (The desktop app restarts itself instead: khordegirDesktop.restartApp.)"""
    def go() -> None:
        time.sleep(delay)
        try:
            sys.stdout.flush()
            sys.stderr.flush()
        except Exception:  # noqa: BLE001
            pass
        os.execv(sys.executable, [sys.executable, *sys.argv])
    threading.Thread(target=go, name="khordegir-restart", daemon=True).start()
    return {"ok": True, "restarting": True}


def format_status(s: Dict[str, Any]) -> str:
    if not s.get("updatable", True) and s.get("reason"):
        return "Update: " + s["reason"]
    if s.get("error"):
        return "Update check: " + s["error"]
    if s.get("diverged"):
        return (f"{s['branch']} has {s['ahead']} commit(s) of its own and is {s['behind']} behind {s['target']}: "
                "it cannot be fast-forwarded (push or merge first)")
    if not s.get("available"):
        extra = f" (origin/master is {s['master_ahead']} commit(s) ahead of this branch)" if s.get("master_ahead") else ""
        return f"Up to date ({s.get('branch')} @ {s.get('head')}){extra}"
    L = [f"Update available: {s['behind']} new commit(s) on {s['target']}"]
    L += [f"  {c['short']} {c['subject']}" for c in s.get("commits") or []]
    if s.get("dirty"):
        L.append(f"  your {len(s['dirty'])} uncommitted change(s) will be put aside and back (git stash)")
    return "\n".join(L)
