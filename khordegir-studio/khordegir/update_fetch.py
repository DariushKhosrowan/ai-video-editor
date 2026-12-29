"""Getting one commit onto this computer over a weak, filtered line — the "Downloading" phase of the self-update
(selfupdate.py), built on the shared resilient-network module (net.py). docs/weak-internet.md explains the design.

``obtain(root, sha, branch)`` makes sure commit ``sha`` (what GitHub announced) is usable locally and returns the
commit to move to. Nothing it does is visible in the working tree or on a branch: objects are content-addressed and
only ``refs/khordegir/*`` helper refs are written, so "Nothing was changed on this computer" stays true until the
Installing phase. Strategies, in order, each retried with backoff + jitter (net.retry) before the next one starts:

0. **already here** — ``git cat-file -e <sha>^{commit}``: no network at all (the remote-tracking ref is moved locally).
1. **git-pack** — ``git fetch --no-tags origin +refs/heads/<branch>:refs/remotes/origin/<branch>`` (only that branch,
   never all branches / tags), protocol v2, ``http.lowSpeedLimit=1`` with ``lowSpeedTime=<stall>`` (curl gives up only
   on real silence), then the same over HTTP/1.1, then by commit id. git keeps nothing of a pack that was cut off, so:
2. **git-steps** — the new commits are fetched one small step at a time (oldest first, the step size adapts): each
   finished step is kept (``refs/khordegir/update/step``), so a drop costs one step, not everything.
3. **file-by-file** (GitHub only) — the compare API lists the changed files; each changed file is downloaded on its own
   from raw.githubusercontent.com (Range-resumable, ``.part`` files in ``.git/khordegir-update/``), checked against its
   git blob id and stored as a git object. The new tree is assembled in a private index and must equal the tree of
   the announced commit (``git write-tree`` == the commit's tree id) — a complete, cryptographic check. The commit is
   then recreated locally (same tree, same message; parent = this copy's HEAD) and remembered as a stand-in for the
   real commit: the next time the real commit arrives by git, the branch is switched to it (same files).
4. **archive** (optional, ``archive_fallback``) — the whole tree as one resumable tarball, checked the same way.

Resume: git objects (from any finished fetch or step) and verified files stay; ``.part`` files continue with Range —
across Retry and across app restarts.
"""
from __future__ import annotations

import os
import re
import shutil
import tarfile
import time
import urllib.parse
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from . import net

Log = Callable[[str], None]
STEP_REF = "refs/khordegir/update/step"
STANDIN_PREFIX = "refs/khordegir/standin/"


class FetchFailed(net.NetError):
    pass


def _git(root: Path, *args: str, check: bool = True, env: Optional[Dict[str, str]] = None, inp: Optional[str] = None,
         timeout: float = 120) -> Any:
    import subprocess
    r = subprocess.run(["git", *args], cwd=str(root), capture_output=True, text=True, input=inp, timeout=timeout,
                       env=net.git_env(env))
    if check and r.returncode != 0:
        raise net.NetError(f"git {' '.join(args[:2])}: {(r.stderr or r.stdout).strip()[:300]}", "fatal")
    return r


def has_commit(root: Path, sha: str) -> bool:
    return bool(sha) and _git(root, "cat-file", "-e", f"{sha}^{{commit}}", check=False).returncode == 0


def has_object(root: Path, sha: str) -> bool:
    return bool(sha) and _git(root, "cat-file", "-e", sha, check=False).returncode == 0


def staging_dir(root: Path) -> Path:
    gd = _git(root, "rev-parse", "--git-dir").stdout.strip()
    p = Path(gd)
    return (p if p.is_absolute() else root / p) / "khordegir-update"


class Ctx:
    """What a run shares: logging, the UI status, pause/cancel, settings."""

    def __init__(self, root: Path, log: Log, status: Callable[[Dict[str, Any]], None], gate: net.PauseGate,
                 settings: Dict[str, Any], repo: str, sleep: Optional[Callable[[float], None]] = None) -> None:
        self.root, self.log, self.status, self.gate, self.s, self.repo = root, log, status, gate, settings, repo
        self.backoff = net.Backoff(settings["backoff_base"], settings["backoff_cap"])
        self.sleep = sleep or gate.sleep
        self.clock = net.StallClock(float(settings["stall_secs"]), float(settings["stall_max"]))  # learns across tries
        self.bytes = 0

    def retrying(self, strategy: str) -> Callable[[int, int, float, BaseException], None]:
        def on(a: int, of: int, w: float, e: BaseException) -> None:
            why = "the connection stalled" if getattr(e, "code", "") == "stalled" else "weak connection"
            self.log(f"⟳ {why} ({net._short(e)}) — retrying (attempt {a + 1}/{of}) in {w:.0f} s…")
            self.status({"strategy": strategy, "attempt": a + 1, "attempts": of, "wait": w,
                         "note": f"Weak connection, retrying (attempt {a + 1}/{of}) in {w:.0f} s…"})
        return on


# ------------------------------------------------------------------ 1. git fetch (only what is needed)
_RX_RECV = re.compile(r"Receiving objects:\s+(\d+)% \((\d+)/(\d+)\)(?:,\s*([\d.]+) (bytes|KiB|MiB|GiB))?")
_UNIT = {"bytes": 1, "KiB": 1024, "MiB": 1024 ** 2, "GiB": 1024 ** 3}


def remote_url(ctx: Ctx) -> str:
    return ctx.s.get("mirror") or "origin"


def git_fetch(ctx: Ctx, refspecs: List[str], variant: int, on_line: Callable[[str], None], strategy: str,
              extra: Optional[List[str]] = None) -> None:
    """One ``git fetch`` watched by the stall clock (any byte on stderr = alive). Raises a retryable NetError on a drop
    / early EOF / stall, a fatal one otherwise."""
    cfg = ["-c", "protocol.version=2", "-c", "http.lowSpeedLimit=1", "-c", f"http.lowSpeedTime={int(ctx.clock.limit)}",
           "-c", "fetch.writeCommitGraph=false", "-c", "gc.auto=0"]
    if variant >= 1:
        cfg += ["-c", "http.version=HTTP/1.1"]
    if variant >= 2:
        cfg += ["-c", "http.postBuffer=1048576"]
    cmd = ["git", *cfg, "fetch", "--no-tags", "--progress", "--no-recurse-submodules", *(extra or []),
           remote_url(ctx), *refspecs]
    ctx.clock.last = time.monotonic()
    rc, tail = net.run_watched(cmd, ctx.root, on_line=on_line, gate=ctx.gate, gentle=bool(ctx.s.get("gentle")),
                               clock=ctx.clock)
    if rc != 0:
        text = "\n".join(tail[-8:])
        if net.is_transient_text(text) or "fatal: early eof" in text.lower() or "index-pack failed" in text.lower():
            raise net.NetError(f"git fetch: {tail[-1] if tail else 'failed'}", "offline")
        if "not our ref" in text.lower() or "couldn't find remote ref" in text.lower() or "no such remote ref" in text.lower():
            raise net.NetError(f"git fetch: {tail[-1] if tail else 'unknown ref'}", "noref")
        raise net.NetError(f"git fetch failed: {text[-300:]}", "fatal")


def _line_reader(ctx: Ctx, strategy: str, on_progress: Callable[[Dict[str, Any]], None]) -> Callable[[str], None]:
    from .selfupdate import parse_git_progress
    st: Dict[str, Any] = {}
    t0 = time.monotonic()

    def on_line(line: str) -> None:
        d = parse_git_progress(line, st)
        if d is None:
            if not line.startswith(("remote: Counting", "remote: Compressing", "remote: Enumerating", "remote: Total")):
                ctx.log(line)
            return
        st.clear()
        st.update(d)
        el = time.monotonic() - t0
        if st.get("bytes") and el > 0.5:
            st["rate"] = int(st["bytes"] / el)
        st["strategy"] = strategy
        on_progress(dict(st))
    return on_line


def strategy_pack(ctx: Ctx, sha: str, branch: str, on_progress: Callable[[Dict[str, Any]], None]) -> bool:
    att = int(ctx.s["attempts"])
    ctx.status({"strategy": "git-pack", "attempt": 1, "attempts": att, "note": "Downloading the new commits (git)…"})
    ctx.log(f"downloading only {branch} @ {sha[:7]} (git fetch, protocol v2, no other branches or tags)…")
    breaks = {"n": 0}

    def once(n: int) -> bool:
        variant = 0 if n <= 2 else 1 if n <= 4 else 2
        specs = [f"+refs/heads/{branch}:refs/remotes/origin/{branch}"] if variant < 2 or n % 2 else [sha]
        if ctx.s.get("mirror"):
            specs = [f"+refs/heads/{branch}:refs/khordegir/mirror/{branch}"]
        if n > 1:
            ctx.status({"strategy": "git-pack", "attempt": n, "attempts": att,
                        "note": f"Downloading (attempt {n}/{att}{', HTTP/1.1' if variant else ''})…"})
        try:
            git_fetch(ctx, specs, variant, _line_reader(ctx, "git-pack", on_progress), "git-pack")
        except net.NetError as e:
            if e.code == "noref" and specs != [sha]:
                git_fetch(ctx, [sha], variant, _line_reader(ctx, "git-pack", on_progress), "git-pack")
            else:
                if e.code == "offline":
                    breaks["n"] += 1
                raise
        if not has_commit(ctx.root, sha):            # the branch moved on GitHub meanwhile: get the announced commit
            git_fetch(ctx, [sha], variant, _line_reader(ctx, "git-pack", on_progress), "git-pack")
        return has_commit(ctx.root, sha)
    try:
        return bool(net.retry(once, attempts=att, backoff=ctx.backoff, gate=ctx.gate, sleep=ctx.sleep,
                              on_retry=ctx.retrying("git-pack"),
                              retryable=lambda e: isinstance(e, net.NetError) and e.code in ("offline", "stalled")
                              and breaks["n"] < max(3, att)))
    except net.Cancelled:
        raise
    except net.NetError as e:
        ctx.log(f"✗ git download did not complete ({net._short(e)})")
        return False


# ------------------------------------------------------------------ 2. small steps
def strategy_steps(ctx: Ctx, sha: str, chain: List[str], on_progress: Callable[[Dict[str, Any]], None]) -> bool:
    """Fetch the commits of ``chain`` (oldest → newest, ending with ``sha``) a few at a time; each finished step is
    kept. Step size: starts at 1 commit, doubles after quick successes, back to 1 after a failure."""
    todo = [c for c in chain if c] or [sha]
    if todo[-1] != sha:
        todo.append(sha)
    att = int(ctx.s["attempts"])
    ctx.log("⇢ Switching to small steps: the new commits are downloaded a few at a time, each step is kept")
    ctx.status({"strategy": "git-steps", "note": "Switching to small steps…"})
    i, step = 0, 1
    # resume: skip what is already here
    while i < len(todo) and has_commit(ctx.root, todo[i]):
        i += 1
    while i < len(todo):
        j = min(len(todo) - 1, i + step - 1)
        target = todo[j]
        if has_commit(ctx.root, target):
            i = j + 1
            continue
        ctx.status({"strategy": "git-steps", "done": i, "total": len(todo),
                    "note": f"Small steps: commit {j + 1} of {len(todo)}"})
        t0 = time.monotonic()

        def once(n: int, target: str = target) -> None:
            git_fetch(ctx, [target], 1 if n > 2 else 0, _line_reader(ctx, "git-steps", on_progress), "git-steps")
        try:
            net.retry(once, attempts=att, backoff=ctx.backoff, gate=ctx.gate, sleep=ctx.sleep,
                      on_retry=ctx.retrying("git-steps"),
                      retryable=lambda e: isinstance(e, net.NetError) and e.code in ("offline", "stalled"))
        except net.Cancelled:
            raise
        except net.NetError as e:
            if step > 1:
                step = 1
                continue
            ctx.log(f"✗ small steps did not complete ({net._short(e)})")
            return False
        _git(ctx.root, "update-ref", STEP_REF, target, check=False)
        step = min(16, step * 2) if time.monotonic() - t0 < 60 else max(1, step // 2)
        i = j + 1
    return has_commit(ctx.root, sha)


# ------------------------------------------------------------------ 3. file by file (GitHub HTTPS)
def _api(ctx: Ctx, path: str) -> Any:
    hdr = {"Accept": "application/vnd.github+json", "User-Agent": "khordegir-studio-update"}
    tok = os.environ.get("KHORDEGIR_GITHUB_TOKEN")
    if tok:
        hdr["Authorization"] = f"Bearer {tok}"
    url = ctx.s["api_base"].rstrip("/") + "/" + path.lstrip("/")
    return net.get_json(url, hdr, log=ctx.log, gate=ctx.gate, what="GitHub API")


def _ls_tree(root: Path, rev: str) -> Dict[str, Tuple[str, str]]:
    r = _git(root, "ls-tree", "-r", "-z", "--full-tree", rev)
    out: Dict[str, Tuple[str, str]] = {}
    for rec in r.stdout.split("\0"):
        if not rec:
            continue
        meta, _, path = rec.partition("\t")
        mode, _typ, sha = meta.split()
        out[path] = (mode, sha)
    return out


def _remote_tree(ctx: Ctx, tree_sha: str) -> Dict[str, Tuple[str, str]]:
    """The whole tree from the trees API (recursive; walks sub-trees itself when GitHub truncates)."""
    out: Dict[str, Tuple[str, str]] = {}

    def walk(t: str, prefix: str, recursive: bool) -> None:
        d = _api(ctx, f"repos/{ctx.repo}/git/trees/{t}" + ("?recursive=1" if recursive else ""))
        if recursive and d.get("truncated"):
            return walk(t, prefix, False)
        for e in d.get("tree") or []:
            p = prefix + e["path"]
            if e["type"] == "tree":
                if not recursive:
                    walk(e["sha"], p + "/", False)
            else:
                out[p] = (e["mode"], e["sha"])
    walk(tree_sha, "", True)
    return out


def _write_tree(ctx: Ctx, base: Optional[str], entries: Dict[str, Tuple[str, str]], removed: List[str]) -> str:
    st = staging_dir(ctx.root)
    st.mkdir(parents=True, exist_ok=True)
    idx = st / "index"
    idx.unlink(missing_ok=True)
    env = {"GIT_INDEX_FILE": str(idx)}
    if base:
        _git(ctx.root, "read-tree", base, env=env)
    else:
        _git(ctx.root, "read-tree", "--empty", env=env)
    lines = [f"0 {'0' * 40}\t{p}" for p in removed]
    lines += [f"{mode} {sha}\t{p}" for p, (mode, sha) in entries.items()]
    if lines:
        _git(ctx.root, "update-index", "--index-info", env=env, inp="\n".join(lines) + "\n")
    tree = _git(ctx.root, "write-tree", env=env).stdout.strip()
    idx.unlink(missing_ok=True)
    return tree


def _fetch_blobs(ctx: Ctx, sha: str, need: Dict[str, Tuple[str, str]], on_progress: Callable[[Dict[str, Any]], None]) -> None:
    """Download each missing blob (path → (mode, blob sha)) from raw.githubusercontent.com into the staging folder,
    verify its git blob id, store it as a git object. Low, adaptive concurrency (1–2); per-file retries + Range resume."""
    import concurrent.futures as cf
    blobs_dir = staging_dir(ctx.root) / "blobs"
    blobs_dir.mkdir(parents=True, exist_ok=True)
    todo = [(p, m, b) for p, (m, b) in need.items() if m != "160000" and not has_object(ctx.root, b)]
    seen: set = set()
    todo = [t for t in todo if not (t[2] in seen or seen.add(t[2]))]  # one download per distinct blob
    total = len(todo)
    done = {"n": 0, "bytes": 0}
    conc = net.AdaptiveConcurrency(int(ctx.s["max_conns"]), bool(ctx.s.get("gentle")))
    throttle = net.Throttle(ctx.s.get("gentle_rate") or 0) if ctx.s.get("gentle") else None
    ctx.status({"strategy": "file-by-file", "files_done": 0, "files_total": total,
                "note": f"File-by-file: 0 of {total} files"})
    owner_repo = ctx.repo

    def one(item: Tuple[str, str, str]) -> None:
        path, _mode, blob = item
        dest = blobs_dir / blob
        url = f"{ctx.s['raw_base'].rstrip('/')}/{owner_repo}/{sha}/{urllib.parse.quote(path)}"
        t0 = time.monotonic()
        last = {"b": 0}

        def prog(d: int, tot: Optional[int], rate: Optional[float]) -> None:
            done["bytes"] += d - last["b"]
            last["b"] = d
            on_progress({"stage": "files", "strategy": "file-by-file", "bytes": done["bytes"], "files_done": done["n"],
                         "files_total": total, "rate": int(rate or 0), "file": path})
        try:
            net.download(url, dest, git_sha=blob, progress=prog, log=ctx.log, gate=ctx.gate, throttle=throttle,
                         backoff=ctx.backoff, label=path)
        except net.NetError:
            conc.failed()
            raise
        el = time.monotonic() - t0
        conc.ok(dest.stat().st_size / el if el > 0 else 0)
        w = _git(ctx.root, "hash-object", "-w", "--no-filters", str(dest)).stdout.strip()
        if w != blob:
            raise net.NetError(f"{path}: stored object {w[:7]} ≠ {blob[:7]}", "verify")
        dest.unlink(missing_ok=True)
        done["n"] += 1
        ctx.status({"strategy": "file-by-file", "files_done": done["n"], "files_total": total,
                    "note": f"File-by-file: {done['n']} of {total} files"})
    with cf.ThreadPoolExecutor(max_workers=max(1, conc.max)) as ex:
        pending: List[Any] = []
        it = iter(todo)
        while True:
            while len(pending) < conc.now:
                nxt = next(it, None)
                if nxt is None:
                    break
                pending.append(ex.submit(one, nxt))
            if not pending:
                break
            fin, rest = cf.wait(pending, return_when=cf.FIRST_COMPLETED)
            pending = list(rest)
            for f in fin:
                f.result()                       # raises the file's final error (after its own retries)


def strategy_files(ctx: Ctx, base: str, base_remote: str, sha: str, on_progress: Callable[[Dict[str, Any]], None]) -> Optional[str]:
    """Rebuild commit ``sha`` from individually downloaded files. ``base`` = the local commit to start from (HEAD),
    ``base_remote`` = the same content as GitHub knows it (HEAD itself, or the real commit a stand-in replaces).
    Returns the local stand-in commit (tree verified equal to ``sha``'s tree) or None."""
    if not ctx.repo:
        return None
    ctx.log("⇢ Switching to file-by-file download (each changed file on its own, resumable, verified)…")
    ctx.status({"strategy": "file-by-file", "note": "Switching to file-by-file download…"})
    try:
        cm = _api(ctx, f"repos/{ctx.repo}/git/commits/{sha}")
        want_tree = cm["tree"]["sha"]
        entries: Dict[str, Tuple[str, str]] = {}
        removed: List[str] = []
        use_tree_api = False
        try:
            cmp_ = _api(ctx, f"repos/{ctx.repo}/compare/{base_remote}...{sha}")
            files = cmp_.get("files")
            if files is None or len(files) >= 300 or int(cmp_.get("behind_by") or 0):
                use_tree_api = True               # too large (GitHub lists at most 300 files) or not a fast-forward
            else:
                base_tree = _ls_tree(ctx.root, base)
                for f in files:
                    stt, p = f.get("status"), f["filename"]
                    if stt == "removed":
                        removed.append(p)
                        continue
                    if stt == "renamed" and f.get("previous_filename"):
                        removed.append(f["previous_filename"])
                    if not f.get("sha"):
                        use_tree_api = True
                        break
                    mode = base_tree.get(p, (None,))[0] or (base_tree.get(f.get("previous_filename") or "", (None,))[0]) or "100644"
                    entries[p] = (mode, f["sha"])
        except net.NetError as e:
            if e.status not in (404, 422, 0):
                raise
            use_tree_api = True
        tree = ""
        if not use_tree_api:
            _fetch_blobs(ctx, sha, entries, on_progress)
            tree = _write_tree(ctx, base, entries, [p for p in removed if p not in entries])
            if tree != want_tree:
                ctx.log("  the assembled files differ from GitHub's tree (file modes?) — checking against the full tree")
        if tree != want_tree:
            full = _remote_tree(ctx, want_tree)
            _fetch_blobs(ctx, sha, full, on_progress)
            tree = _write_tree(ctx, None, {p: v for p, v in full.items()}, [])
        if tree != want_tree:
            raise net.NetError(f"the files downloaded one by one do not add up to commit {sha[:7]} "
                               f"(tree {tree[:7]} ≠ {want_tree[:7]})", "verify")
        a, c = cm.get("author") or {}, cm.get("committer") or {}
        env = {"GIT_AUTHOR_NAME": a.get("name") or "GitHub", "GIT_AUTHOR_EMAIL": a.get("email") or "noreply@github.com",
               "GIT_AUTHOR_DATE": a.get("date") or "", "GIT_COMMITTER_NAME": c.get("name") or "GitHub",
               "GIT_COMMITTER_EMAIL": c.get("email") or "noreply@github.com", "GIT_COMMITTER_DATE": c.get("date") or ""}
        env = {k: v for k, v in env.items() if v}
        msg = (cm.get("message") or f"update to {sha[:7]}").rstrip() + f"\n\nKhordegir-Update-Standin: {sha}\n"
        local = _git(ctx.root, "commit-tree", tree, "-p", base, env=env, inp=msg).stdout.strip()
        _git(ctx.root, "update-ref", STANDIN_PREFIX + sha, local)
        ctx.log(f"✓ all files verified: tree {tree[:7]} is exactly the tree of {sha[:7]} on GitHub")
        return local
    except net.Cancelled:
        raise
    except net.NetError as e:
        ctx.log(f"✗ file-by-file download did not complete ({net._short(e)})")
        if e.code == "verify":
            raise
        return None


# ------------------------------------------------------------------ 4. archive (optional)
def strategy_archive(ctx: Ctx, base: str, sha: str, on_progress: Callable[[Dict[str, Any]], None]) -> Optional[str]:
    if not ctx.repo or not ctx.s.get("archive_fallback"):
        return None
    ctx.log("⇢ Switching to the archive download (one resumable file)…")
    ctx.status({"strategy": "archive", "note": "Downloading the whole version as one resumable archive…"})
    try:
        cm = _api(ctx, f"repos/{ctx.repo}/git/commits/{sha}")
        st = staging_dir(ctx.root)
        tgz = st / f"{sha}.tar.gz"
        url = f"{ctx.s['archive_base'].rstrip('/')}/{ctx.repo}/tar.gz/{sha}"
        net.download(url, tgz, log=ctx.log, gate=ctx.gate, backoff=ctx.backoff,
                     progress=lambda d, t, r: on_progress({"stage": "receiving", "strategy": "archive", "bytes": d,
                                                           "total": t, "rate": int(r or 0)}))
        entries: Dict[str, Tuple[str, str]] = {}
        with tarfile.open(tgz) as tf:
            for m in tf.getmembers():
                parts = m.name.split("/", 1)
                if len(parts) < 2 or not parts[1] or m.isdir():
                    continue
                p = parts[1]
                if m.issym():
                    data, mode = m.linkname.encode(), "120000"
                elif m.isfile():
                    data, mode = tf.extractfile(m).read(), "100755" if m.mode & 0o111 else "100644"  # type: ignore[union-attr]
                else:
                    continue
                import subprocess
                r = subprocess.run(["git", "hash-object", "-w", "--no-filters", "--stdin"], cwd=str(ctx.root),
                                   input=data, capture_output=True)
                entries[p] = (mode, r.stdout.decode().strip())
        tree = _write_tree(ctx, None, entries, [])
        if tree != cm["tree"]["sha"]:
            raise net.NetError(f"the archive does not match commit {sha[:7]}", "verify")
        msg = (cm.get("message") or "").rstrip() + f"\n\nKhordegir-Update-Standin: {sha}\n"
        local = _git(ctx.root, "commit-tree", tree, "-p", base, inp=msg).stdout.strip()
        _git(ctx.root, "update-ref", STANDIN_PREFIX + sha, local)
        tgz.unlink(missing_ok=True)
        return local
    except net.Cancelled:
        raise
    except net.NetError as e:
        ctx.log(f"✗ archive download did not complete ({net._short(e)})")
        return None


# ------------------------------------------------------------------ stand-ins: replaced by the real commit later
def standin_of(root: Path, commit: str) -> str:
    """The real GitHub commit a local stand-in commit replaces ("" when ``commit`` is not a stand-in)."""
    r = _git(root, "log", "-1", "--format=%B", commit, check=False)
    m = re.search(r"^Khordegir-Update-Standin: ([0-9a-f]{40})\s*$", r.stdout or "", re.M)
    return m.group(1) if m else ""


def remote_base(root: Path, head: str) -> str:
    """HEAD as GitHub knows it: the real commit when HEAD is a stand-in."""
    return standin_of(root, head) or head


def reconcile(root: Path, branch: str, log: Log = lambda m: None) -> bool:
    """When HEAD is a stand-in and the real commit is here now (with the same tree), point the branch at the real
    commit — the files do not change. Returns True when it did."""
    head = _git(root, "rev-parse", "HEAD").stdout.strip()
    real = standin_of(root, head)
    if not real or not has_commit(root, real):
        return False
    t1 = _git(root, "rev-parse", f"{head}^{{tree}}").stdout.strip()
    t2 = _git(root, "rev-parse", f"{real}^{{tree}}").stdout.strip()
    if t1 != t2:
        return False
    _git(root, "update-ref", "-m", "khordegir-update: real commit replaces stand-in", f"refs/heads/{branch}", real, head)
    _git(root, "update-ref", "-d", STANDIN_PREFIX + real, check=False)
    log(f"✓ {real[:7]} (the real commit) replaces the stand-in {head[:7]} — same files")
    return True


# ------------------------------------------------------------------ the whole download phase
def obtain(root: Path, sha: str, branch: str, *, repo: str = "", log: Log = lambda m: None,
           on_progress: Callable[[Dict[str, Any]], None] = lambda d: None,
           status: Callable[[Dict[str, Any]], None] = lambda d: None, gate: Optional[net.PauseGate] = None,
           chain: Optional[List[str]] = None, settings: Optional[Dict[str, Any]] = None,
           sleep: Optional[Callable[[float], None]] = None, strategies: Optional[List[str]] = None) -> Dict[str, Any]:
    """Make commit ``sha`` available locally. Returns {commit (to move to), real, strategy, standin}. Raises
    FetchFailed (code "network") only after every strategy failed."""
    s = settings or net.settings()
    ctx = Ctx(root, log, status, gate or net.PauseGate(), s, repo, sleep)
    order = strategies or ["pack", "steps", "files", "archive"]
    if has_commit(root, sha):
        log("✓ the new version is already on this computer — no download needed (only the local pointers move)")
        return {"commit": sha, "real": sha, "strategy": "local", "standin": False}
    existing = _git(root, "rev-parse", "-q", "--verify", STANDIN_PREFIX + sha, check=False).stdout.strip()
    if existing and has_commit(root, existing):
        log("✓ the new version was already downloaded file by file and verified — no download needed")
        return {"commit": existing, "real": sha, "strategy": "local-standin", "standin": True}
    head = _git(root, "rev-parse", "HEAD").stdout.strip()
    for name in order:
        ctx.gate.check()
        if name == "pack" and strategy_pack(ctx, sha, branch, on_progress):
            return {"commit": sha, "real": sha, "strategy": "git-pack", "standin": False}
        if name == "steps" and chain and len(chain) > 1 and strategy_steps(ctx, sha, chain, on_progress):
            return {"commit": sha, "real": sha, "strategy": "git-steps", "standin": False}
        if name == "files":
            local = strategy_files(ctx, head, remote_base(root, head), sha, on_progress)
            if local:
                return {"commit": local, "real": sha, "strategy": "file-by-file", "standin": True}
        if name == "archive":
            local = strategy_archive(ctx, head, sha, on_progress)
            if local:
                return {"commit": local, "real": sha, "strategy": "archive", "standin": True}
    raise FetchFailed("every download method failed (git, small steps, file-by-file"
                      + (", archive" if s.get("archive_fallback") else "") + ") — the connection is too unstable right "
                      "now. What already arrived is kept: Retry continues from there.", "network")


def clean_staging(root: Path) -> None:
    shutil.rmtree(staging_dir(root), ignore_errors=True)
    _git(root, "update-ref", "-d", STEP_REF, check=False)

