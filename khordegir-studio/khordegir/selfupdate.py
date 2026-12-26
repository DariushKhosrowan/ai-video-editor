"""One-click self-update of a git checkout (Help → Update…, the desktop app's App → Update…, ``khordegir update``).

    python3 -m khordegir update --check     # is there anything new? (fetches; prints the commits)
    python3 -m khordegir update             # stash your changes, fast-forward, reinstall what changed, done
    python3 -m khordegir update --rollback  # back to the commit before the last update

The run is split into five phases the dialog shows as a step list (each with its time):
**Checking GitHub** (``git ls-remote``, tiny, never downloads; retried) → **Downloading** (update_fetch.py: only the
announced commit, never other branches; layered strategies git-pack → small steps → file-by-file → archive, each
retried with backoff + jitter; a slow line is never cut off, only real silence counts as a stall — net.py and
docs/weak-internet.md) → **Verifying**
(the downloaded commit is the one GitHub announced and moves forward cleanly; your changes put aside) →
**Installing** (fast-forward, reinstall what changed, your changes back) → **Restart** (done by the app/page).
Progress is a list of events (``progress(since=seq)``, streamed by ``/live/update/stream``); only one run at a time.

What it does, in order, and how each failure is handled (never loses work):

1. **Your own changes** (at Verifying, after the download): ``git status``: uncommitted changes are stashed (``git stash push -u``, message
   ``khordegir-update …``) and put back after the update. With ``stash=False`` the update stops and lists the files.
2. **Download.** When the announced commit is already here nothing is downloaded (the remote-tracking ref is moved
   locally). Otherwise ``update_fetch.obtain``: git fetch of that one branch/commit, then small steps, then
   file-by-file over HTTPS (each file verified by its git blob id, the whole tree by its tree id). Stalls and drops are
   retried automatically; the error appears only after every strategy failed. What arrived is kept for Retry.
   ``download_only`` (the "Download in background" button) stops here: gentle, pausable, installs later.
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
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from . import net
from . import update_fetch as uf

PKG_DIR = Path(__file__).resolve().parent
NPM_ROOT_FILES = ("package.json", "package-lock.json")
NPM_DESKTOP_FILES = ("desktop/package.json", "desktop/package-lock.json")
PY_FILES = ("khordegir-studio/requirements.txt", "khordegir-studio/requirements-voice.txt", "khordegir-studio/pyproject.toml")
APP_CODE = ("desktop/main.js", "desktop/preload.js", "desktop/lib/")
CHECK_EVERY = 30 * 60
STALL_SECS = 120           # default stall limit (no byte at all); net.StallClock makes it adaptive, settings override
CHECK_TIMEOUT = 60         # git ls-remote (asks GitHub for the newest commit id: a few hundred bytes)
PHASES = ("check", "download", "verify", "install", "restart")
PHASE_NAMES = {"check": "Checking GitHub", "download": "Downloading", "verify": "Verifying", "install": "Installing",
               "restart": "Restart"}
PHASE_OF = {"changes": "verify", "fetch": "download", "pull": "install", "deps": "install", "restore": "install",
            "rollback": "install"}   # the older fine-grained step names → the five phases
PLAIN_HINT = {
    "offline": "GitHub could not be reached. Check the internet connection (or VPN), then Retry.",
    "stalled": "The download stopped: no data arrived from GitHub for a long time, even after several automatic "
               "retries. Check the connection (or VPN), then Retry — what already arrived is kept.",
    "network": "The connection is too unstable right now: every download method (git, small steps, file by file) was "
               "tried several times. What already arrived is kept — Retry continues from there.",
    "cancelled": "The download was cancelled. What already arrived is kept — Update continues from there.",
    "timeout": "GitHub did not answer in time. Check the connection, then Retry.",
    "no_ff": "This copy has commits of its own, so it cannot simply move forward. Nothing was changed.",
    "rolled_back": "Installing what the new version needs failed, so the update was undone. Your copy works as before.",
    "deps": "Installing what the new version needs failed.",
    "dirty": "You have uncommitted changes and asked not to put them aside.",
    "verify": "The downloaded version did not match what GitHub announced. Nothing was changed — Retry.",
}

_PROG: Dict[str, Any] = {"running": False, "step": "", "log": [], "result": None, "error": ""}
_LOCK = threading.Lock()
_CHECK_LOCK = threading.Lock()
_LAST_CHECK: Dict[str, Any] = {"at": 0.0, "res": None}
MAX_EVENTS = 600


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


DIRTY_WHAT = {"M": "edited", "A": "added", "D": "deleted", "R": "renamed", "C": "copied", "?": "new file", "U": "conflict"}


def dirty_entries(root: Path) -> List[Dict[str, str]]:
    """Your own local edits (``git status``): [{path, code, what}] — e.g. {"path": "x.py", "code": "M", "what": "edited"}."""
    out = []
    for ln in git(root, "status", "--porcelain").stdout.splitlines():
        if not ln.strip() or ln[3:].startswith((".khordegir-jobs", ".venv")):
            continue
        code = (ln[:2].strip() or "M")[0]
        out.append({"path": ln[3:], "code": ln[:2].strip() or "M", "what": DIRTY_WHAT.get(code, "changed")})
    return out


def dirty_files(root: Path) -> List[str]:
    return [d["path"] for d in dirty_entries(root)]


_PR = re.compile(r"^Merge pull request #(\d+)|\(#(\d+)\)\s*$")


def _pr_of(subject: str, body: str = "") -> Dict[str, Any]:
    """A commit that is a GitHub pull request: "Merge pull request #12 from a/b" (title = body's first line) or a
    squash "Title (#12)"."""
    m = _PR.search(subject or "")
    if not m:
        return {}
    n = int(m.group(1) or m.group(2))
    title = (body or "").strip().splitlines()[0].strip() if m.group(1) and (body or "").strip() else re.sub(r"\s*\(#\d+\)\s*$", "", subject)
    return {"pr": n, "pr_title": title}


def commits_between(root: Path, a: str, b: str, limit: int = 50) -> List[Dict[str, Any]]:
    r = git(root, "log", "--format=%H%x1f%h%x1f%s%x1f%an%x1f%cI%x1f%b%x1e", f"-{limit}", f"{a}..{b}", check=False)
    out: List[Dict[str, Any]] = []
    for rec in r.stdout.split("\x1e"):
        p = rec.strip("\n").split("\x1f")
        if len(p) == 6:
            c: Dict[str, Any] = {"sha": p[0], "short": p[1], "subject": p[2], "author": p[3], "date": p[4]}
            c.update(_pr_of(p[2], p[5]))
            out.append(c)
    return out


def commit_info(root: Path, ref: str) -> Dict[str, str]:
    """{sha, short, subject, date} of one commit that is in this copy ({} when it is not (yet) downloaded)."""
    r = git(root, "log", "-1", "--format=%H%x1f%h%x1f%s%x1f%cI", ref, "--", check=False)
    p = r.stdout.strip().split("\x1f")
    return {"sha": p[0], "short": p[1], "subject": p[2], "date": p[3]} if r.returncode == 0 and len(p) == 4 else {}


def has_commit(root: Path, sha: str) -> bool:
    return bool(sha) and git(root, "cat-file", "-e", f"{sha}^{{commit}}", check=False).returncode == 0


# ------------------------------------------------------------------ GitHub (the newest commit + what changed, without downloading)
def github_repo(root: Path) -> str:
    """"owner/name" when origin is GitHub, else ""."""
    if os.environ.get("KHORDEGIR_GITHUB_REPO"):         # a GitHub mirror / the test suite's fake GitHub
        return os.environ["KHORDEGIR_GITHUB_REPO"]
    url = git(root, "remote", "get-url", "origin", check=False).stdout.strip()
    m = re.search(r"github\.com[:/]([^/]+)/([^/]+?)(?:\.git)?/?$", url)
    return f"{m.group(1)}/{m.group(2)}" if m else ""


def _gh_json(path: str, timeout: float = 10) -> Any:
    """GET <api_base>/<path> (anonymous; api.github.com unless a mirror API is set) through net.request: idempotent,
    retried a few times on a weak line. Raises OSError/ValueError on any failure."""
    s = net.settings()
    try:
        r = net.request("GET", s["api_base"].rstrip("/") + "/" + path.lstrip("/"),
                        {"Accept": "application/vnd.github+json", "User-Agent": "khordegir-studio-update"},
                        attempts=3, what="GitHub API")
    except net.NetError as e:
        raise OSError(str(e)) from e
    if r.status >= 400:
        raise OSError(f"GitHub API: HTTP {r.status}")
    return json.loads(r.body.decode("utf-8"))


def github_compare(repo: str, base: str, head: str) -> Dict[str, Any]:
    """What GitHub has that this copy does not: {behind, commits (newest first), latest {…}, url}. {} on any failure
    (rate limit, offline) — the list then appears once the commits are downloaded."""
    if not repo:
        return {}
    try:
        d = _gh_json(f"repos/{repo}/compare/{base}...{head}")
    except (OSError, ValueError):
        return {}
    commits = []
    for c in reversed(d.get("commits") or []):
        msg = ((c.get("commit") or {}).get("message") or "")
        subject, _, body = msg.partition("\n")
        item: Dict[str, Any] = {"sha": c.get("sha", ""), "short": c.get("sha", "")[:7], "subject": subject,
                                "author": ((c.get("commit") or {}).get("author") or {}).get("name", ""),
                                "date": ((c.get("commit") or {}).get("committer") or {}).get("date", "")}
        item.update(_pr_of(subject, body))
        commits.append(item)
    return {"behind": int(d.get("ahead_by") or len(commits)), "ahead": int(d.get("behind_by") or 0), "commits": commits[:50],
            "latest": {k: commits[0][k] for k in ("sha", "short", "subject", "date")} if commits else {},
            "url": d.get("html_url", "")}


def _with_links(commits: List[Dict[str, Any]], repo: str) -> List[Dict[str, Any]]:
    for c in commits:
        if repo and c.get("pr"):
            c["pr_url"] = f"https://github.com/{repo}/pull/{c['pr']}"
        if repo and c.get("sha"):
            c["url"] = f"https://github.com/{repo}/commit/{c['sha']}"
    return commits


def changed_files(root: Path, a: str, b: str) -> List[str]:
    return [x for x in git(root, "diff", "--name-only", a, b, check=False).stdout.splitlines() if x]


_UNIT = {"bytes": 1, "KiB": 1024, "MiB": 1024 ** 2, "GiB": 1024 ** 3}
_RX_RECV = re.compile(r"Receiving objects:\s+(\d+)% \((\d+)/(\d+)\)(?:,\s*([\d.]+) (bytes|KiB|MiB|GiB))?(?:\s*\|\s*([\d.]+) (bytes|KiB|MiB|GiB)/s)?")
_RX_STAGE = re.compile(r"(Enumerating|Counting|Compressing) objects:\s+(\d+)%|(Resolving deltas):\s+(\d+)%")


def parse_git_progress(line: str, cur: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
    """One ``git fetch --progress`` line → {stage, pct, bytes, rate, objects, objects_total} (None when it says nothing).
    ``bytes`` counts what arrived; ``total`` is an estimate (bytes ÷ the object %, once that is meaningful)."""
    d = dict(cur or {})
    m = _RX_RECV.search(line)
    if m:
        d.update(stage="receiving", pct=int(m.group(1)), objects=int(m.group(2)), objects_total=int(m.group(3)))
        if m.group(4):
            d["bytes"] = int(float(m.group(4)) * _UNIT[m.group(5)])
        if m.group(6):
            d["git_rate"] = int(float(m.group(6)) * _UNIT[m.group(7)])
        if d.get("bytes") and d["pct"] >= 3:
            d["total"] = max(d["bytes"], int(d["bytes"] * 100 / max(d["pct"], 1)))
        if d["pct"] >= 100 and d.get("bytes"):
            d["total"] = d["bytes"]
        return d
    m = _RX_STAGE.search(line)
    if m:
        name = (m.group(1) or m.group(3) or "").lower()
        stage = {"enumerating": "preparing", "counting": "preparing", "compressing": "preparing", "resolving deltas": "resolving"}[name]
        d.update(stage=stage, stage_pct=int(m.group(2) or m.group(4)))
        if stage == "resolving" and d.get("bytes"):
            d["total"] = d["bytes"]
        return d
    return None


def fetch_progress(root: Path, on_progress: Callable[[Dict[str, Any]], None] = lambda d: None,
                   log: Callable[[str], None] = lambda m: None, stall: float = 0, timeout: float = 6 * 3600,
                   cmd: Optional[List[str]] = None) -> Dict[str, Any]:
    """``git fetch --progress origin`` with live progress (parsed from git's own \\r-updated lines) and a watchdog:
    nothing from git for ``stall`` seconds → killed, UpdateError("stalled"). Returns the last progress dict."""
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", LC_ALL="C")
    stall = stall or float(net.settings()["stall_secs"])
    cmd = cmd or ["git", "fetch", "--no-tags", "--progress", "origin"]
    try:
        proc = subprocess.Popen(cmd, cwd=str(root), stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
    except OSError as e:
        raise UpdateError(f"could not start git: {e}", "fetch")
    state: Dict[str, Any] = {"bytes": 0}
    last = {"t": time.monotonic()}
    tail: List[str] = []
    t0 = time.monotonic()
    samples: List[tuple] = []

    def reader() -> None:
        buf = b""
        while True:
            ch = proc.stderr.read1(4096) if hasattr(proc.stderr, "read1") else proc.stderr.read(1)
            if not ch:
                break
            last["t"] = time.monotonic()
            buf += ch
            parts = re.split(rb"[\r\n]", buf)
            buf = parts.pop()
            for raw in parts:
                line = raw.decode("utf-8", "replace").strip()
                if not line:
                    continue
                tail.append(line)
                del tail[:-40]
                d = parse_git_progress(line, state)
                if d is None:
                    log(line)
                    continue
                state.clear()
                state.update(d)
                now = time.monotonic()
                samples.append((now, state.get("bytes", 0)))
                while len(samples) > 2 and now - samples[0][0] > 5:
                    samples.pop(0)
                dt = samples[-1][0] - samples[0][0]
                rate = (samples[-1][1] - samples[0][1]) / dt if dt > 0.5 else state.get("git_rate", 0)
                state["rate"] = int(rate or state.get("git_rate", 0) or 0)
                if state.get("total") and state["rate"] > 0:
                    state["eta"] = max(0, int((state["total"] - state.get("bytes", 0)) / state["rate"]))
                else:
                    state.pop("eta", None)
                state["elapsed"] = round(now - t0, 1)
                on_progress(dict(state))
    th = threading.Thread(target=reader, name="khordegir-fetch-progress", daemon=True)
    th.start()
    why = ""
    while proc.poll() is None:
        try:
            proc.wait(timeout=0.1)
        except subprocess.TimeoutExpired:
            pass
        now = time.monotonic()
        if now - last["t"] > stall:
            why = "stalled"
        elif now - t0 > timeout:
            why = "timeout"
        if why:
            proc.kill()
            proc.wait()
            break
    th.join(timeout=5)
    got = state.get("bytes", 0)
    if why == "stalled":
        raise UpdateError(f"the download stalled — no data arrived from GitHub for {int(stall)} s"
                          + (f" (after {got / 1048576:.1f} MB)" if got else "")
                          + "; check the internet connection (or VPN) and Retry — nothing was changed", "stalled")
    if why == "timeout":
        raise UpdateError(f"the download took longer than {int(timeout // 60)} min — Retry later; nothing was changed", "timeout")
    if proc.returncode != 0:
        err = "\n".join(tail[-6:])
        msg = err.lower()
        if any(w in msg for w in ("could not resolve", "unable to access", "network", "timed out", "connection", "could not read")):
            raise UpdateError("could not reach GitHub — check the internet connection (or VPN) and try again; nothing was changed", "offline")
        raise UpdateError(f"could not download the update: {err.strip()[:300]}", "fetch")
    if got:
        state["total"] = got
    state["stage"] = "done"
    state["elapsed"] = round(time.monotonic() - t0, 1)
    on_progress(dict(state))
    return state


def transfer_line(d: Dict[str, Any]) -> str:
    """"12.3 MB of ≈48.0 MB · 25% · 2.10 MB/s · 0:17 left" (the CLI; the Studio draws the same in update_view.js)."""
    mb = lambda n: f"{(n or 0) / 1048576:.1f} MB"  # noqa: E731
    if d.get("stage") == "preparing":
        return f"GitHub is preparing the download… {d.get('stage_pct', 0)}%"
    if d.get("stage") == "resolving":
        return f"Unpacking what arrived… {d.get('stage_pct', 0)}% ({mb(d.get('bytes'))})"
    t = mb(d.get("bytes"))
    if d.get("total"):
        t += f" of {'' if d.get('stage') == 'done' or (d.get('pct') or 0) >= 100 else '≈'}{mb(d['total'])}"
    if d.get("pct") is not None:
        t += f" · {d['pct']}%"
    if d.get("rate"):
        t += " · " + __import__("khordegir.net", fromlist=["fmt_rate"]).fmt_rate(d["rate"])
    if d.get("eta") is not None and d.get("stage") != "done":
        t += f" · {int(d['eta']) // 60}:{int(d['eta']) % 60:02d} left"
    return t


def _fetch(root: Path, on_progress: Callable[[Dict[str, Any]], None] = lambda d: None,
           log: Callable[[str], None] = lambda m: None, branch: str = "") -> Dict[str, Any]:
    """Fetch only ``branch`` (default: all of origin's heads would be far too much on a weak line)."""
    refspec = [f"+refs/heads/{branch}:refs/remotes/origin/{branch}"] if branch else []
    return fetch_progress(root, on_progress, log, cmd=["git", "fetch", "--no-tags", "--progress", "origin", *refspec])


def remote_head(root: Path, branch: str, timeout: float = CHECK_TIMEOUT) -> Dict[str, str]:
    """{branch: sha} for origin's ``branch``, master and main — via ``git ls-remote`` (a few hundred bytes, never the
    commits themselves), so “Checking GitHub” is quick even when the update is large."""
    refs = [f"refs/heads/{b}" for b in dict.fromkeys([branch, "master", "main"]) if b]
    s = net.settings()
    remote = s.get("mirror") or "origin"
    lines: List[str] = []

    def once(n: int) -> List[str]:
        out_lines: List[str] = []
        cmd = ["git", "-c", "protocol.version=2", "-c", "http.lowSpeedLimit=1",
               "-c", f"http.lowSpeedTime={int(max(timeout, float(s['stall_secs'])))}"]
        if n > 2:
            cmd += ["-c", "http.version=HTTP/1.1"]
        rc, tail = net.run_watched(cmd + ["ls-remote", remote, *refs], root, on_line=out_lines.append,
                                   stall=max(timeout, float(s["stall_secs"])))
        if rc != 0:
            text = "\n".join(tail)
            if net.is_transient_text(text) or "could not read" in text.lower():
                raise net.NetError(text[-300:], "offline")
            raise net.NetError(text[-300:], "fatal")
        return out_lines
    try:
        lines = net.retry(once, attempts=min(4, int(s["attempts"])), backoff=net.Backoff(s["backoff_base"], 20),
                          retryable=lambda e: isinstance(e, net.NetError) and e.code in ("offline", "stalled"))
    except net.Stalled:
        raise UpdateError("GitHub did not answer (no data for a long time, several tries) — check the internet "
                          "connection (or VPN) and Check again", "offline")
    except net.NetError as e:
        if e.code == "offline":
            raise UpdateError("could not reach GitHub after several tries — check the internet connection (or VPN) "
                              "and try again", "offline")
        raise UpdateError(f"could not ask GitHub: {str(e).strip()[:300]}", "fetch")
    out = {}
    for ln in lines:
        sha, _, ref = ln.partition("\t")
        if ref.startswith("refs/heads/"):
            out[ref[len("refs/heads/"):]] = sha.strip()
    return out


def _rollback_info(root: Path, st: Dict[str, Any]) -> Dict[str, Any]:
    """What “Roll back the last update” would undo: the last update's from → to, when, and the commit titles."""
    prev = st.get("previous")
    if not prev:
        return {}
    lu = st.get("last_update") or {}
    to = lu.get("to") if not lu.get("rolled_back") else ""
    info = {"to": commit_info(root, prev) or {"sha": prev, "short": prev[:7]}, "at": lu.get("at", ""),
            "from": (commit_info(root, to) if to else {}) or ({"sha": to, "short": to[:7]} if to else {})}
    info["commits"] = len(lu.get("commits") or [])
    return info


# ------------------------------------------------------------------ status (the "Update available" badge)
def status(fetch: bool = False, root: Optional[Path] = None) -> Dict[str, Any]:
    """{available, behind, commits, branch, target, installed, latest, checked_at, dirty, rollback, ...}.

    ``fetch`` asks GitHub — but only for the newest commit id (``git ls-remote``) and, for a GitHub origin, the list of
    new commits (the compare API); the commits themselves are downloaded by the update, with progress. A non-GitHub
    origin (a local mirror) is fetched directly. Concurrent checks share one run."""
    root = root or repo_root()
    st = _state()
    base: Dict[str, Any] = {"ok": True, "available": False, "behind": 0, "running": bool(_PROG.get("running"))}
    if st.get("last_update") and not st.get("seen"):
        base["just_updated"] = st["last_update"]
    if root is None or not (root / ".git").exists():
        return dict(base, updatable=False, reason="this is an installed package, not a git checkout — update it by installing the new release")
    if fetch:
        if not _CHECK_LOCK.acquire(blocking=False):      # another check is running: wait for it and share its answer
            with _CHECK_LOCK:
                pass
            if _LAST_CHECK["res"] is not None and time.time() - _LAST_CHECK["at"] < 10:
                return dict(_LAST_CHECK["res"], running=bool(_PROG.get("running")), shared=True)
            _CHECK_LOCK.acquire()
        try:
            res = _status(root, st, base, fetch=True)
            _LAST_CHECK.update(at=time.time(), res=res)
            return res
        finally:
            _CHECK_LOCK.release()
    return _status(root, st, base, fetch=False)


def _status(root: Path, st: Dict[str, Any], base: Dict[str, Any], fetch: bool) -> Dict[str, Any]:
    t0 = time.time()
    try:
        branch = _branch(root)
        if not branch:
            return dict(base, updatable=False, reason="this copy is on a fixed commit (detached), not a branch")
        repo = github_repo(root)
        remote: Dict[str, str] = {}
        gh: Dict[str, Any] = {}
        if fetch:
            remote = remote_head(root, branch)
            if not repo:                                       # a local / non-GitHub mirror: fetch only that branch
                try:
                    _fetch(root, branch=branch if branch in remote else ("master" if "master" in remote else "main"))
                except UpdateError:
                    pass
            st = _state()
            st["fetched_at"] = st["checked_at"] = time.time()
            st["remote"] = remote
            _save_state(st)
        else:
            remote = st.get("remote") or {}
        target = _target(root, branch) if any(git(root, "rev-parse", "--verify", "-q", c, check=False).returncode == 0
                                              for c in (f"origin/{branch}", "origin/master", "origin/main")) else ""
        tname = target[len("origin/"):] if target else (branch if branch in remote else "master" if "master" in remote else "main")
        if not target and tname not in remote:
            raise UpdateError("this copy has no origin/master to update from (is it a clone of the GitHub repository?)", "no_remote")
        target = target or f"origin/{tname}"
        head = uf.remote_base(root, _head(root))          # a file-by-file stand-in counts as the commit it stands for
        latest_sha = remote.get(tname) or git(root, "rev-parse", target, check=False).stdout.strip()
        installed = commit_info(root, "HEAD")
        downloaded = has_commit(root, latest_sha)
        standin = git(root, "rev-parse", "-q", "--verify", uf.STANDIN_PREFIX + latest_sha, check=False).stdout.strip()
        if not downloaded and standin:
            downloaded, latest_sha_local = True, standin
        else:
            latest_sha_local = latest_sha
        if latest_sha == head:
            downloaded, latest_sha_local = True, _head(root)
        if downloaded:
            ref = latest_sha_local
            behind = int(git(root, "rev-list", "--count", f"HEAD..{ref}").stdout.strip() or 0)
            ahead = int(git(root, "rev-list", "--count", f"{ref}..HEAD").stdout.strip() or 0)
            commits = commits_between(root, "HEAD", ref, 30)
            latest = commit_info(root, ref)
            if ref != latest_sha and latest:
                latest["sha"], latest["short"] = latest_sha, latest_sha[:7]
                for c in commits:
                    if c["sha"] == ref:
                        c["sha"], c["short"] = latest_sha, latest_sha[:7]
        else:                                                   # GitHub has commits this copy has not downloaded yet
            gh = github_compare(repo, head, latest_sha) if fetch else {}
            behind = gh.get("behind", 0) if gh else -1          # -1: “new commits, count unknown until downloaded”
            ahead = gh.get("ahead", 0)
            commits = gh.get("commits", [])[:30]
            latest = gh.get("latest") or {"sha": latest_sha, "short": latest_sha[:7]}
        master_ahead = 0
        if tname != "master" and remote.get("master") and has_commit(root, remote["master"]):
            master_ahead = int(git(root, "rev-list", "--count", f"HEAD..{remote['master']}").stdout.strip() or 0)
        is_new = latest_sha and latest_sha != head and not (downloaded and behind == 0)
        return dict(base, updatable=True, branch=branch, target=target, head=head[:7], behind=behind, ahead=ahead,
                    available=bool(is_new) and ahead == 0, diverged=bool(is_new) and ahead > 0, master_ahead=master_ahead,
                    commits=_with_links(commits, repo), dirty=dirty_files(root), dirty_detail=dirty_entries(root),
                    installed=installed, latest=latest, downloaded=downloaded, repo=repo,
                    ready=bool(downloaded and is_new and (st.get("ready") or {}).get("sha") == latest_sha),
                    net={k: v for k, v in net.settings().items() if k in ("gentle", "stall_secs", "attempts", "max_conns", "mirror")},
                    compare_url=gh.get("url") or (f"https://github.com/{repo}/compare/{head[:12]}...{latest_sha[:12]}" if repo and is_new else ""),
                    fetched_at=st.get("fetched_at", 0), checked_at=st.get("checked_at", st.get("fetched_at", 0)),
                    check_secs=round(time.time() - t0, 1), previous=st.get("previous", ""), rollback=_rollback_info(root, st))
    except UpdateError as e:
        return dict(base, updatable=True, error=str(e), code=e.code, hint=PLAIN_HINT.get(e.code, ""))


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
           step: Callable[[str], None] = lambda s: None,
           on_progress: Callable[[Dict[str, Any]], None] = lambda d: None,
           on_status: Callable[[Dict[str, Any]], None] = lambda d: None, gate: Optional[net.PauseGate] = None,
           download_only: bool = False, gentle: Optional[bool] = None,
           strategies: Optional[List[str]] = None) -> Dict[str, Any]:
    """check → download (live progress, resilient: update_fetch.obtain) → verify (+ your changes put aside) → install.
    ``step`` gets each phase name (PHASES), ``on_progress`` the download's {bytes, total, pct, rate, eta, strategy, …},
    ``on_status`` what the downloader is doing ({strategy, attempt, attempts, wait, note, files_done, files_total}).
    ``download_only``: stop after the verified download (background / gentle mode) — install later, when you choose.
    ``gate``: pause / resume / cancel of the download."""
    t0 = time.time()
    root = root or repo_root()
    step("check")
    if root is None or not (root / ".git").exists():
        raise UpdateError("this is an installed package, not a git checkout — install the new release instead", "not_git")
    cur = _branch(root)
    if not cur:
        raise UpdateError("this copy is on a fixed commit (detached HEAD) — switch to a branch first (git switch master)", "detached")
    if git(root, "rev-parse", "-q", "--verify", "MERGE_HEAD", check=False).returncode == 0 or (root / ".git" / "rebase-merge").exists():
        raise UpdateError("a merge or rebase is in progress in this copy — finish or abort it first", "busy")
    repo = github_repo(root)
    log("asking GitHub for the newest version (git ls-remote)…")
    remote = remote_head(root, cur)
    want = branch or (cur if cur in remote else "master" if "master" in remote else "main")
    announced = remote.get(want, "")
    st0 = _state()
    st0.update(remote=remote, checked_at=time.time())
    _save_state(st0)
    log(f"✓ GitHub: {want} is at {announced[:7] or '?'}; this copy is at {_head(root)[:7]}")

    step("download")
    gate = gate or net.PauseGate()
    if uf.reconcile(root, cur, log):                    # a stand-in from an earlier file-by-file update → the real one
        pass
    head_now = _head(root)
    head_remote = uf.remote_base(root, head_now)
    got_bytes = {"n": 0}

    def prog(d: Dict[str, Any]) -> None:
        got_bytes["n"] = max(got_bytes["n"], int(d.get("bytes") or 0))
        on_progress(d)
    chain: List[str] = []
    if announced and announced != head_remote and not has_commit(root, announced) and repo:
        try:
            cmp_ = github_compare(repo, head_remote, announced)
            chain = [c["sha"] for c in reversed(cmp_.get("commits") or [])]
        except Exception:  # noqa: BLE001
            chain = []
    if not announced or announced == head_remote:
        got = {"commit": head_now, "real": announced or head_now, "strategy": "local", "standin": head_now != head_remote}
    else:
        try:
            got = uf.obtain(root, announced, want, repo=repo, log=log, on_progress=prog, status=on_status, gate=gate,
                            chain=chain, settings=net.settings(gentle=gentle), strategies=strategies)
        except net.Cancelled:
            raise UpdateError("the download was cancelled — nothing was changed; what arrived is kept", "cancelled")
        except uf.FetchFailed as e:
            raise UpdateError(str(e) + " Nothing was changed.", "network")
        except net.NetError as e:
            if e.code == "verify":
                raise UpdateError(f"{e} — nothing was changed; Retry", "verify")
            raise UpdateError(f"could not download the update: {e} — nothing was changed", "network")
    nbytes = got_bytes["n"]
    if not got["standin"]:
        uf.reconcile(root, cur, log)                    # the real commit behind an earlier stand-in may be here now
    if not got["standin"] and announced and has_commit(root, announced):
        # the remote-tracking ref follows what GitHub announced (locally: no network)
        git(root, "update-ref", "-m", "khordegir-update", f"refs/remotes/origin/{want}", announced, check=False)
    if got["strategy"] not in ("local", "local-standin"):
        log((f"✓ downloaded {nbytes / 1048576:.1f} MB" if nbytes else "✓ downloaded") + f" ({got['strategy']})")
    target = got["commit"]
    label = f"origin/{want}"

    step("verify")
    if not has_commit(root, target):
        raise UpdateError(f"the downloaded version ({target[:7]}) is not complete on this computer — nothing was "
                          "changed; Retry", "verify")
    if not got["standin"] and announced and target != announced:
        raise UpdateError(f"the downloaded {label} ({target[:7]}) is not the version GitHub announced ({announced[:7]}) — "
                          "nothing was changed; Retry", "verify")
    tsha = target
    if got["standin"]:
        log(f"✓ verified file by file: the files are exactly those of {announced[:7]} on GitHub")
    if download_only:
        st = _state()
        st["ready"] = {"sha": announced, "commit": target, "branch": cur, "strategy": got["strategy"], "at": time.time()}
        _save_state(st)
        behind_n = int(git(root, "rev-list", "--count", f"HEAD..{target}").stdout.strip() or 0)
        log("✓ downloaded in the background and verified — install it when you choose (nothing was changed yet)")
        return {"ok": True, "updated": False, "downloaded": True, "ready": True, "branch": cur, "target": label,
                "behind": behind_n, "strategy": got["strategy"], "downloaded_bytes": nbytes, "stash_note": "",
                "installed_commit": commit_info(root, "HEAD"), "duration": round(time.time() - t0, 1),
                "message": "downloaded — ready to install"}
    prev = _head(root)
    behind = int(git(root, "rev-list", "--count", f"HEAD..{target}").stdout.strip() or 0)
    if behind == 0:
        st = _state()
        st["fetched_at"] = st["checked_at"] = time.time()
        st.pop("ready", None)
        _save_state(st)
        log("✓ already up to date")
        return {"ok": True, "updated": False, "message": "already up to date", "branch": cur, "target": label,
                "stash_note": "", "installed_commit": commit_info(root, "HEAD"), "duration": round(time.time() - t0, 1),
                "downloaded_bytes": nbytes}
    if git(root, "merge-base", "--is-ancestor", "HEAD", target, check=False).returncode != 0:
        ahead = int(git(root, "rev-list", "--count", f"{target}..HEAD").stdout.strip() or 0)
        raise UpdateError(
            f"this copy has {ahead} commit(s) of its own on “{cur}” that are not on GitHub, so it cannot simply move "
            f"forward to {label} — nothing was changed. Push or merge those commits first (or switch to master).", "no_ff")
    log(f"✓ {label} @ {(announced or tsha)[:7]} checked: {behind} new commit(s), moves forward cleanly")
    dirty = dirty_files(root)
    stash_ref = ""
    status_snap = _status_snapshot(root, log)  # episode status + YouTube links, put back forward-only after the update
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
        step("install")
        r = git(root, "merge", "--ff-only", "-q", target, check=False)
        if r.returncode != 0:
            raise UpdateError(f"could not move forward to {target}: {(r.stderr or r.stdout).strip()[:300]}", "no_ff")
        new = _head(root)
        files = changed_files(root, prev, new)
        commits = _with_links(commits_between(root, prev, new), repo)
        log(f"✓ moved {cur} {prev[:7]} → {new[:7]} ({len(commits)} commit(s), {len(files)} file(s))")
        acts = plan_actions(files)
        try:
            installed = install_deps(root, acts, log, runner)
        except UpdateError as e:
            log(f"✗ {e} — rolling back to {prev[:7]}")
            git(root, "reset", "--keep", "-q", prev, check=False)
            try:
                install_deps(root, acts, log, runner)  # the previous dependency state
            except UpdateError:
                pass
            note = restore_stash()
            _status_restore(root, status_snap, log)
            raise UpdateError(f"the update was rolled back to {prev[:7]} because installing what it needs failed: {e}"
                              + (f" ({note})" if note else ""), "rolled_back")
        note = restore_stash()
        kept = _status_restore(root, status_snap, log)
        res = {"ok": True, "updated": True, "branch": cur, "target": label, "from": prev, "to": new, "commits": commits,
               "to_real": announced or new, "strategy": got["strategy"],
               "files": files[:200], "files_count": len(files), "installed": installed, "restart_app": acts["app_restart"],
               "stash_note": note, "status_kept": kept, "at": time.strftime("%Y-%m-%dT%H:%M:%S"), "from_commit": commit_info(root, prev),
               "to_commit": commit_info(root, new), "downloaded_bytes": nbytes, "duration": round(time.time() - t0, 1),
               "repo": repo, "compare_url": f"https://github.com/{repo}/compare/{prev[:12]}...{new[:12]}" if repo else ""}
        st = _state()
        st.update(previous=prev, last_update=res, seen=False, fetched_at=time.time(), checked_at=time.time())
        st.pop("ready", None)
        _save_state(st)
        uf.clean_staging(root)
        return res
    except UpdateError:
        if stash_ref and _stash_index(root, stash_ref) is not None and not dirty_files(root):
            restore_stash()
        raise


def _studio_root(root: Path) -> Optional[Path]:
    for d in (root / "khordegir-studio", root):
        if (d / "playlists").is_dir():
            return d
    return None


def _status_snapshot(root: Path, log: Callable[[str], None]) -> Dict[str, Any]:
    """Every playlist's episode status and links before the update touches the tree (khordegir/episode_status.py).
    An update whose copy of a playlist is older (or whose stash clashes) can then never move an episode back."""
    try:
        sr = _studio_root(root)
        if sr is None:
            return {}
        from . import playlists as pls
        return {"root": str(sr), "playlists": pls.snapshot(sr)}
    except Exception as e:  # noqa: BLE001 — never block an update on bookkeeping
        log(f"⚠ could not read the playlists before the update ({e})")
        return {}


def _status_restore(root: Path, snap: Dict[str, Any], log: Callable[[str], None]) -> List[str]:
    if not snap or not snap.get("playlists"):
        return []
    try:
        from . import playlists as pls
        back = pls.restore(snap["playlists"], Path(snap["root"]))
        if back:
            log(f"✓ episode status kept: {len(back)} episode(s) put back as they were before the update (" + ", ".join(back[:6])
                + (" …" if len(back) > 6 else "") + ")")
        return back
    except Exception as e:  # noqa: BLE001
        log(f"⚠ could not check the playlists after the update ({e}) — run `python3 -m khordegir playlist sync`")
        return []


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


# ------------------------------------------------------------------ Studio: background run (one at a time) + events
def _now() -> float:
    return round(time.time(), 2)


def _emit(kind: str, **data: Any) -> None:
    """Append one progress event ({seq, t, type, …}); the dialog reads them with progress(since=seq) / the stream."""
    _PROG["seq"] = _PROG.get("seq", 0) + 1
    ev = {"seq": _PROG["seq"], "t": _now(), "type": kind, **data}
    ev_list = _PROG.setdefault("events", [])
    ev_list.append(ev)
    if len(ev_list) > MAX_EVENTS:
        # keep phase/end events forever, thin out the progress ticks
        del ev_list[: len(ev_list) - MAX_EVENTS]


def _phase(name: str) -> None:
    name = PHASE_OF.get(name, name)
    phases = _PROG["phases"]
    if name not in phases or phases[name]["state"] == "running":
        return
    now = _now()
    for k in PHASES:                       # everything before this phase is finished (or was skipped)
        if k == name:
            break
        p = phases[k]
        if p["state"] == "running":
            p.update(state="done", end=now, secs=round(now - p["start"], 1))
            _emit("phase", phase=k, state="done", secs=p["secs"])
        elif p["state"] == "pending":
            p["state"] = "skipped"
            _emit("phase", phase=k, state="skipped")
    phases[name].update(state="running", start=now)
    _PROG["step"] = name
    _emit("phase", phase=name, state="running")


def _log(line: str) -> None:
    _PROG["log"].append(line)
    del _PROG["log"][:-400]
    _emit("log", line=line)


def _transfer(d: Dict[str, Any]) -> None:
    keep = {k: v for k, v in (_PROG.get("transfer") or {}).items() if k in ("note", "attempt", "attempts", "files_done", "files_total")}
    d = {**keep, **d}
    _PROG["transfer"] = d
    _emit("transfer", **d)
    # thin out: only the newest transfer tick matters to a reader that joins late
    evs = _PROG["events"]
    if len(evs) > 2 and evs[-2].get("type") == "transfer":
        del evs[-2]


_GATE: Dict[str, net.PauseGate] = {"g": net.PauseGate()}


def pause() -> Dict[str, Any]:
    """Pause the running download (a git transfer is suspended, an HTTP download waits between blocks)."""
    if not _PROG.get("running"):
        return {"ok": False, "error": "no update is running"}
    _GATE["g"].pause()
    _PROG["paused"] = True
    _emit("paused", paused=True)
    _log("⏸ paused — Resume continues where it stopped")
    return {"ok": True, "paused": True}


def resume_download() -> Dict[str, Any]:
    _GATE["g"].resume()
    _PROG["paused"] = False
    if _PROG.get("running"):
        _emit("paused", paused=False)
        _log("▶ resumed")
    return {"ok": True, "paused": False}


def cancel() -> Dict[str, Any]:
    """Stop a running download (only while downloading: Installing is never interrupted). What arrived is kept."""
    if not _PROG.get("running") or _PROG.get("step") not in ("check", "download"):
        return {"ok": False, "error": "nothing to cancel" if not _PROG.get("running") else "installing — cannot stop now"}
    _GATE["g"].cancel()
    return {"ok": True, "cancelled": True}


def _net_status(d: Dict[str, Any]) -> None:
    _PROG["net"] = dict(d)
    t = dict(_PROG.get("transfer") or {})
    t.update({k: v for k, v in d.items() if k in ("strategy", "note", "attempt", "attempts", "files_done", "files_total")})
    _PROG["transfer"] = t
    _emit("net", **d)


def start(app: Any = None, stash: bool = True, branch: Optional[str] = None, resume: bool = False,
          runner: Optional[Callable[..., None]] = None, root: Optional[Path] = None, download_only: bool = False,
          gentle: Optional[bool] = None) -> Dict[str, Any]:
    """Start the update in the background — or, when one is already running, just say so (the dialog then follows the
    running one: “Check again” / a second click / the desktop menu never start a second run). ``resume``: Retry after a
    failure — steps that finished go quickly the second time (a download that completed is not repeated: git only
    fetches what is missing; a download that was cut off starts again)."""
    with _LOCK:
        if _PROG.get("running"):
            return {"ok": True, "running": True, "already": True, "job": _PROG.get("job")}
        prev_fail = _PROG.get("failed_step") if resume else ""
        job = f"u{int(time.time() * 1000)}"
        _PROG.clear()
        _GATE["g"] = net.PauseGate()
        _PROG.update(running=True, job=job, step="check", log=[], events=[], seq=0, result=None, error="", code="", hint="",
                     paused=False, net={}, download_only=bool(download_only), gentle=bool(gentle),
                     failed_step="", resumed_from=prev_fail or "", started=_now(), ended=0.0, transfer={},
                     phases={k: {"state": "pending", "start": 0.0, "end": 0.0, "secs": 0.0} for k in PHASES})
        _emit("start", job=job, resume=bool(resume), resumed_from=prev_fail or "")

    def run() -> None:
        try:
            res = update(stash=bool(stash), branch=branch, root=root, log=_log, runner=runner, step=_phase,
                         on_progress=_transfer, on_status=_net_status, gate=_GATE["g"], download_only=bool(download_only),
                         gentle=gentle)
            now = _now()
            for k in PHASES[:-1]:
                p = _PROG["phases"][k]
                if p["state"] == "running":
                    p.update(state="done", end=now, secs=round(now - p["start"], 1))
                    _emit("phase", phase=k, state="done", secs=p["secs"])
                elif p["state"] == "pending":
                    p["state"] = "skipped"
            if not res.get("updated"):
                _PROG["phases"]["restart"]["state"] = "skipped"
            res["phases"] = {k: dict(v) for k, v in _PROG["phases"].items()}
            res["duration"] = round(now - _PROG["started"], 1)
            _PROG["result"] = res
        except UpdateError as e:
            _fail(str(e), e.code)
        except Exception as e:  # noqa: BLE001
            _fail(f"unexpected: {e}", "error")
        finally:
            _PROG["ended"] = _now()
            _emit("end", ok=not _PROG.get("error"), error=_PROG.get("error", ""))
            _PROG["running"] = False
    threading.Thread(target=run, name="khordegir-update", daemon=True).start()
    return {"ok": True, "started": True, "job": job}


def _fail(msg: str, code: str) -> None:
    now = _now()
    cur = _PROG.get("step") or "check"
    p = _PROG["phases"].get(cur)
    if p is not None:
        p.update(state="failed", end=now, secs=round(now - (p["start"] or now), 1))
    _PROG.update(error=msg, code=code, hint=PLAIN_HINT.get(code, ""), failed_step=cur,
                 failed_name=PHASE_NAMES.get(cur, cur), changed=cur == "install" and code != "rolled_back")
    _emit("phase", phase=cur, state="failed", error=msg)


def progress(since: int = 0) -> Dict[str, Any]:
    """The whole job (phases with times, transfer, log, result/error) + the events after ``since``."""
    out: Dict[str, Any] = {"ok": True}
    for k, v in list(_PROG.items()):
        if k == "events":
            continue
        out[k] = [dict(x) if isinstance(x, dict) else x for x in v] if isinstance(v, list) else (
            {a: (dict(b) if isinstance(b, dict) else b) for a, b in v.items()} if isinstance(v, dict) else v)
    out["events"] = [dict(e) for e in list(_PROG.get("events") or []) if e["seq"] > since]
    out["seq"] = _PROG.get("seq", 0)
    out["now"] = _now()
    out["phase_names"] = PHASE_NAMES
    return out


def wait(timeout: float = 30) -> Dict[str, Any]:
    """Block until the background run ends (tests, CLI)."""
    t = time.time() + timeout
    while _PROG.get("running") and time.time() < t:
        time.sleep(0.05)
    return progress()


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
