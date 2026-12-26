"""Scheduled / automatic builds that resume instead of starting over.

A scheduled build (the twice-weekly Mazda Podcast video) works on a claim branch ``video/<slug>``. While it builds, the
branch carries two small files next to the project:

* ``videos/<slug>/BUILD-STATE.json`` — the claim: who claimed it, when, its status (building / done) and where the
  build stopped ("stopped at step 41/88: AI picture b031-vault.jpg");
* ``videos/<slug>/.khordegir-jobs/generate-<slug>.json`` — the step engine's manifest (force-added; it holds no
  absolute paths, only roles, fingerprints and content signatures).

The finished pictures themselves are committed with the project (``videos/**/img`` is tracked). So when a run is cut
off (daily limit, crash, a new sandbox), the next run finds the claim, checks the branch out — on any checkout — and
``khordegir generate`` keeps every beat whose output is there and unchanged: it continues at the beat it stopped at.

    python3 -m khordegir autobuild status [--json]     # interrupted builds: local jobs + claim branches on origin
    python3 -m khordegir autobuild claim SLUG [--push]  # new claim branch from origin/master, or continue the existing one
    python3 -m khordegir autobuild resume [SLUG]        # check out the interrupted build and continue it
    python3 -m khordegir autobuild checkpoint SLUG [--push]   # commit the progress (state + manifest + project files)
    python3 -m khordegir autobuild release SLUG         # build finished: drop the claim files before the merge

What a scheduled build writes follows the same rules as a hand-made episode: the master prompt + channel context
(``khordegir prompt --context`` / ``khordegir new``) carry the channel format AND the authentic-host rules (PRINCIPLES.md
#26–#30, channel.yaml ``authenticity:``): a strong hook in the first sentence told calmly, "I'm Dariush, and this is Mazda
Media." right after it, sparing host reflections, its own angle, a hook type / title pattern / thumbnail composition that
differ from the previous episode, and the owner's own voice (a build never publishes a TTS cut). Record
``authenticity.opening`` / ``angle`` and ``youtube.thumbnail.composition``; the episode ships with 0 lint errors and no
unexplained ``authenticity:`` warnings (docs/authenticity.md). Fewer, better episodes: skip a slot rather than ship a
generic one.
"""
from __future__ import annotations

import json
import socket
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

STATE = "BUILD-STATE.json"
PREFIX = "video/"
VIDEOS = Path("khordegir-studio") / "videos"


def git(repo: Path, *args: str, check: bool = True) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, timeout=600)
    if check and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {(r.stderr or r.stdout).strip()[-400:]}")
    return r.stdout.strip()


def _push(repo: Path, *args: str) -> str:
    """git push through the shared resilient layer (net.git_push): retried with backoff + jitter, then over HTTP/1.1
    with a small http.postBuffer — a weak VPN line does not lose a build's checkpoint."""
    from . import net
    try:
        return net.git_push(repo, list(args))
    except net.NetError as e:
        raise RuntimeError(f"git push {' '.join(args)}: {e}") from e


def repo_root(repo: Optional[str] = None) -> Path:
    start = Path(repo) if repo else Path(__file__).resolve().parent
    return Path(git(start, "rev-parse", "--show-toplevel"))


def project_dir(repo: Path, slug: str) -> Path:
    return repo / VIDEOS / slug


def manifest_rel(slug: str) -> Path:
    return VIDEOS / slug / ".khordegir-jobs" / f"generate-{slug}.json"


def summarize(repo: Path, slug: str) -> Dict[str, Any]:
    mp = repo / manifest_rel(slug)
    try:
        m = json.loads(mp.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"steps": 0, "done": 0, "summary": "not started"}
    order = m.get("order") or list(m.get("steps") or {})
    labels = m.get("labels") or {}
    done = sum(1 for n in order if (m["steps"].get(n) or {}).get("status") == "done")
    stop = next((i for i, n in enumerate(order, 1) if (m["steps"].get(n) or {}).get("status") in ("failed", "running", "blocked")), None)
    summary = (f"stopped at step {stop}/{len(order)}: {labels.get(order[stop - 1], order[stop - 1])}" if stop
               else ("finished" if m.get("status") == "done" else f"{done}/{len(order)} steps done"))
    return {"steps": len(order), "done": done, "status": m.get("status"), "summary": summary}


def write_state(repo: Path, slug: str, **kw: Any) -> Dict[str, Any]:
    f = project_dir(repo, slug) / STATE
    try:
        st = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        st = {"slug": slug, "branch": PREFIX + slug, "claimed_by": socket.gethostname(), "claimed_at": time.time()}
    st.update(kw, updated=time.time(), progress=summarize(repo, slug))
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(st, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return st


def remote_claims(repo: Path) -> List[Dict[str, Any]]:
    """Claim branches on origin whose BUILD-STATE.json says building (an interrupted scheduled build)."""
    out = []
    git(repo, "fetch", "-q", "origin", check=False)
    for ref in git(repo, "for-each-ref", "--format=%(refname:short)", f"refs/remotes/origin/{PREFIX}*", check=False).splitlines():
        slug = ref.split(PREFIX, 1)[-1]
        raw = git(repo, "show", f"{ref}:{(VIDEOS / slug / STATE).as_posix()}", check=False)
        try:
            st = json.loads(raw) if raw else None
        except ValueError:
            st = None
        if st and st.get("status") == "building":
            out.append(dict(st, ref=ref, where="origin"))
    return out


def local_claims(repo: Path) -> List[Dict[str, Any]]:
    out = []
    vdir = repo / VIDEOS
    for f in sorted(vdir.glob(f"*/{STATE}")) if vdir.is_dir() else []:
        try:
            st = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if st.get("status") == "building":
            st["progress"] = summarize(repo, f.parent.name)
            out.append(dict(st, where="local"))
    return out


def status(repo: Path) -> List[Dict[str, Any]]:
    seen, out = set(), []
    for st in local_claims(repo) + remote_claims(repo):
        if st["slug"] in seen:
            continue
        seen.add(st["slug"])
        out.append(st)
    return out


def claim(repo: Path, slug: str, push: bool = False) -> Dict[str, Any]:
    """Check out ``video/<slug>``: the existing claim branch (local or origin) to continue it, else a new one from
    origin/master. Writes BUILD-STATE.json (status building) and commits it."""
    br = PREFIX + slug
    git(repo, "fetch", "-q", "origin", check=False)
    cur = git(repo, "rev-parse", "--abbrev-ref", "HEAD", check=False)
    if cur != br:
        if git(repo, "rev-parse", "--verify", "-q", br, check=False):
            git(repo, "checkout", "-q", br)
        elif git(repo, "rev-parse", "--verify", "-q", f"origin/{br}", check=False):
            git(repo, "checkout", "-q", "-b", br, "--track", f"origin/{br}")
        else:
            base = "origin/master" if git(repo, "rev-parse", "--verify", "-q", "origin/master", check=False) else "HEAD"
            git(repo, "checkout", "-q", "-b", br, base)
    if git(repo, "rev-parse", "--verify", "-q", f"origin/{br}", check=False):
        git(repo, "merge", "-q", "--ff-only", f"origin/{br}", check=False)  # another checkout went further: take it
    st = write_state(repo, slug, status="building")
    _commit(repo, slug, f"build: claim {slug}")
    if push:
        _push(repo, "-q", "-u", "origin", br)
    return st


def _commit(repo: Path, slug: str, msg: str) -> bool:
    pdir = VIDEOS / slug
    git(repo, "add", "-A", "--", pdir.as_posix())
    if (repo / manifest_rel(slug)).is_file():
        git(repo, "add", "-f", "--", manifest_rel(slug).as_posix())  # .khordegir-jobs/ is ignored; the claim branch carries it
    if not git(repo, "diff", "--cached", "--name-only", check=False):
        return False
    git(repo, "commit", "-q", "-m", msg)
    return True


def checkpoint(repo: Path, slug: str, push: bool = False) -> Dict[str, Any]:
    st = write_state(repo, slug, status="building")
    _commit(repo, slug, f"build: checkpoint {slug} ({st['progress']['summary']})")
    if push:
        _push(repo, "-q", "-u", "origin", PREFIX + slug)
    return st


def release(repo: Path, slug: str, push: bool = False) -> None:
    """The build is finished: remove the claim + manifest from the branch (they never reach master)."""
    f = project_dir(repo, slug) / STATE
    if f.is_file():
        git(repo, "rm", "-q", "--", (VIDEOS / slug / STATE).as_posix())
    if git(repo, "ls-files", "--", manifest_rel(slug).as_posix(), check=False):
        git(repo, "rm", "-q", "--cached", "--", manifest_rel(slug).as_posix())
    if git(repo, "diff", "--cached", "--name-only", check=False):
        git(repo, "commit", "-q", "-m", f"build: {slug} finished — release the claim")
    if push:
        _push(repo, "-q", "origin", PREFIX + slug)


def resume(repo: Path, slug: Optional[str] = None, *, build: Optional[str] = None, push: bool = False,
           log: Any = print, progress: Any = None) -> Dict[str, Any]:
    """Continue the interrupted build (``slug``, else the first one ``status`` finds) from its manifest."""
    from . import generate as gen
    from . import steps as stp
    if not slug:
        found = status(repo)
        if not found:
            return {"resumed": None, "message": "no interrupted build — start a new one with: autobuild claim SLUG"}
        slug = found[0]["slug"]
    claim(repo, slug, push=False)
    pdir = project_dir(repo, slug)
    before = summarize(repo, slug)
    log(f"resuming {slug}: {before['summary']}")
    ok, err = True, ""
    try:
        res = gen.generate(pdir, build=build, log=log, progress=progress)
        log(f"✓ {slug}: {res['steps']} step(s), {res['kept']} kept from the interrupted build")
    except stp.StepFailed as e:
        ok, err = False, f"stopped at step '{e.step}': {e.reason} — fix: {e.hint}"
        log("✗ " + err)
    st = checkpoint(repo, slug, push=push)
    return {"resumed": slug, "ok": ok, "error": err, "before": before, "after": st["progress"]}


def main(args: Any) -> int:
    repo = repo_root(getattr(args, "repo", None))
    act = args.action
    if act == "status":
        found = status(repo)
        if args.json:
            print(json.dumps(found, ensure_ascii=False, indent=1, default=str))
        elif not found:
            print("no interrupted build")
        for st in found if not args.json else []:
            print(f"⏸ {st['slug']} ({st['where']}, branch {st.get('branch')}) — {(st.get('progress') or {}).get('summary', '')}")
            print(f"     continue: python3 -m khordegir autobuild resume {st['slug']}")
        return 0
    if act == "resume":
        r = resume(repo, args.slug, build=args.build, push=args.push)
        if r["resumed"] is None:
            print(r["message"])
            return 0
        return 0 if r["ok"] else 4
    if not args.slug:
        print(f"autobuild {act}: give the video slug")
        return 2
    if act == "claim":
        st = claim(repo, args.slug, push=args.push)
        print(f"claimed {st['branch']} — {st['progress']['summary']}")
    elif act == "checkpoint":
        st = checkpoint(repo, args.slug, push=args.push)
        print(f"checkpoint {args.slug}: {st['progress']['summary']}")
    elif act == "release":
        release(repo, args.slug, push=args.push)
        print(f"released {args.slug}: BUILD-STATE.json and the manifest are off the branch — merge it")
    return 0
