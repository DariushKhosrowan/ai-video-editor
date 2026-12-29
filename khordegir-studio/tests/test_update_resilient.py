"""The self-update on a weak, filtered line (khordegir/update_fetch.py + selfupdate.py + net.py), against a real git
smart-HTTP server and a fake GitHub (API + raw files), both behind a flaky / throttled proxy (tests/flaky_net.py):

* the fast path: the announced commit is already here → no network at all (the bug: "everything is already
  downloaded" followed by a fetch that died with "early EOF");
* git-pack through random drops / stalls / truncation completes and verifies;
* git packs that never get through → small steps → file-by-file over HTTPS (each file checked by its blob id, the
  tree by its tree id; renames, deletions, binary files, an executable bit), nothing changed until verified, and the
  stand-in commit is replaced by the real one later;
* download in the background (gentle), pause / resume, install later;
* the throttled, high-latency profile (2–5 KB/s, 2–5 s latency, 60–75 s stalls, drops) — run time-scaled (×0.1) in
  the suite; ``KHORDEGIR_SLOW_NET_TESTS=1`` runs it in real time."""
from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

import pytest

from khordegir import net
from khordegir import selfupdate as su
from khordegir import update_fetch as uf

from flaky_net import FlakyProxy, git_http_server, github_server

SLOW = os.environ.get("KHORDEGIR_SLOW_NET_TESTS") == "1"
SCALE = 1.0 if SLOW else 0.1


def sh(cwd, *args, check=True):
    r = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True)
    if check:
        assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def commit(repo: Path, files: dict, msg: str, delete=(), rename=None, chmod=()) -> str:
    for name, data in files.items():
        p = repo / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data if isinstance(data, bytes) else data.encode())
    for name in delete:
        sh(repo, "rm", "-q", name)
    if rename:
        (repo / rename[1]).parent.mkdir(parents=True, exist_ok=True)
        sh(repo, "mv", *rename)
    for name in chmod:
        os.chmod(repo / name, 0o755)
    sh(repo, "add", "-A")
    sh(repo, "commit", "-qm", msg)
    return sh(repo, "rev-parse", "HEAD")


@pytest.fixture
def world(tmp_path, monkeypatch):
    for k, v in {"GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@x", "GIT_COMMITTER_NAME": "T",
                 "GIT_COMMITTER_EMAIL": "t@x"}.items():
        monkeypatch.setenv(k, v)
    for k in ("http_proxy", "HTTP_PROXY", "https_proxy", "HTTPS_PROXY", "all_proxy", "ALL_PROXY"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.delenv("KHORDEGIR_REPO", raising=False)
    srv_root = tmp_path / "srv"
    srv_root.mkdir()
    origin = srv_root / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "master", str(origin)], check=True)
    sh(origin, "config", "uploadpack.allowAnySHA1InWant", "true")
    dev = tmp_path / "dev"
    subprocess.run(["git", "clone", "-q", str(origin), str(dev)], check=True)
    sh(dev, "checkout", "-qb", "master")
    first = commit(dev, {"README.md": "v1\n", "khordegir-studio/app.py": "A = 1\n", "old/name.txt": "rename me\n",
                         "gone.txt": "delete me\n", "tool.sh": "#!/bin/sh\necho hi\n"}, "first")
    sh(dev, "push", "-q", "origin", "master")
    user = tmp_path / "user"
    subprocess.run(["git", "clone", "-q", str(origin), str(user)], check=True)
    gsrv = git_http_server(srv_root)
    ghsrv = github_server(origin)
    servers = [gsrv, ghsrv]
    proxies = []

    def push(files, msg, **kw):
        sha = commit(dev, files, msg, **kw)
        sh(dev, "push", "-q", "origin", "master")
        return sha

    def route(git_profile="clean", gh_profile="clean", seed=5, scale=SCALE, **kw):
        gp = FlakyProxy(gsrv.server_address[1], git_profile, seed=seed, scale=scale, **kw)
        hp = FlakyProxy(ghsrv.server_address[1], gh_profile, seed=seed + 1, scale=scale)
        proxies.extend([gp, hp])
        sh(user, "remote", "set-url", "origin", f"http://127.0.0.1:{gp.port}/origin.git")
        monkeypatch.setenv("KHORDEGIR_GITHUB_REPO", "o/r")
        monkeypatch.setenv("KHORDEGIR_GITHUB_API", f"http://127.0.0.1:{hp.port}")
        monkeypatch.setenv("KHORDEGIR_GITHUB_RAW", f"http://127.0.0.1:{hp.port}")
        return gp, hp

    monkeypatch.setenv("KHORDEGIR_NET_STALL", str(max(1.5, 120 * SCALE)))
    yield {"origin": origin, "dev": dev, "user": user, "first": first, "push": push, "route": route, "gh": ghsrv}
    for p in proxies:
        p.close()
    for s in servers:
        s.shutdown()


def tree(repo, rev="HEAD"):
    return sh(repo, "rev-parse", f"{rev}^{{tree}}")


# ------------------------------------------------------------------ 0. the fast path (the reported bug)
def test_commit_already_here_updates_with_no_network(world, monkeypatch):
    u = world["user"]
    new = world["push"]({"README.md": "v2\n"}, "docs")
    sh(u, "fetch", "-q", str(world["origin"]), f"{new}:refs/khordegir/test")   # the commit is here (an earlier run)
    sh(u, "update-ref", "-d", "refs/khordegir/test")
    sh(u, "remote", "set-url", "origin", "http://127.0.0.1:9/dead.git")      # any network use would fail
    monkeypatch.setattr(su, "remote_head", lambda root, branch, timeout=0: {"master": new})
    monkeypatch.setattr(uf, "git_fetch", lambda *a, **k: pytest.fail("must not touch the network"))
    log = []
    res = su.update(root=u, log=log.append, runner=lambda *a, **k: None)
    assert res["updated"] and sh(u, "rev-parse", "HEAD") == new and (u / "README.md").read_text() == "v2\n"
    assert sh(u, "rev-parse", "origin/master") == new                         # pointer moved locally
    text = "\n".join(log)
    assert "already on this computer" in text and "only refreshing the branch pointers" not in text


# ------------------------------------------------------------------ 1. git-pack through a flaky line
def test_git_pack_through_drops_stalls_and_truncation(world):
    u = world["user"]
    new = world["push"]({"README.md": "v2\n", "big.bin": os.urandom(120_000)}, "big")
    gp, _ = world["route"]("flaky", "flaky", seed=21, first_clean=2, drop_first=3)
    log = []
    res = su.update(root=u, log=log.append, runner=lambda *a, **k: None, strategies=["pack"])
    assert res["updated"] and res["strategy"] == "git-pack" and sh(u, "rev-parse", "HEAD") == new
    assert gp.stats["drops"] >= 1 and any("retrying (attempt" in x for x in log)
    assert sh(u, "fsck", "--no-progress", "--connectivity-only") == ""


# ------------------------------------------------------------------ 2. small steps
def test_small_steps_keep_each_finished_step(world):
    u = world["user"]
    shas = [world["push"]({f"f{i}.txt": f"{i}\n" * 50}, f"c{i}") for i in range(5)]
    world["route"]("flaky", "clean", seed=3)
    s = net.settings()
    ctx = uf.Ctx(u, lambda m: None, lambda d: None, net.PauseGate(), s, "o/r")
    assert uf.strategy_steps(ctx, shas[-1], shas, lambda d: None)
    assert all(uf.has_commit(u, x) for x in shas)
    assert sh(u, "rev-parse", uf.STEP_REF) == shas[-1]
    assert sh(u, "rev-parse", "HEAD") == world["first"]                     # nothing changed in the checkout


# ------------------------------------------------------------------ 3. file by file over HTTPS
def test_file_by_file_when_git_never_gets_through(world):
    u = world["user"]
    blob = os.urandom(50_000)
    world["push"]({"README.md": "v2\n", "media/pic.bin": blob, "khordegir-studio/app.py": "A = 2\n"}, "media",
                  delete=["gone.txt"], rename=["old/name.txt", "new/name.txt"], chmod=["khordegir-studio/app.py"])
    new = world["push"]({"notes.md": "n\n"}, "notes")
    (u / "mine.txt").write_text("my own work\n")                             # the user's uncommitted work
    gp, hp = world["route"]("kill_big", "flaky", seed=9)
    log, notes = [], []
    res = su.update(root=u, log=log.append, runner=lambda *a, **k: None, on_status=lambda d: notes.append(d.get("note")))
    assert res["updated"] and res["strategy"] == "file-by-file" and res["to_real"] == new
    assert tree(u) == sh(world["origin"], "rev-parse", f"{new}^{{tree}}")     # exactly GitHub's files
    assert (u / "media/pic.bin").read_bytes() == blob and not (u / "gone.txt").exists()
    assert (u / "new/name.txt").read_text() == "rename me\n" and not (u / "old/name.txt").exists()
    assert os.access(u / "khordegir-studio/app.py", os.X_OK)
    assert (u / "mine.txt").read_text() == "my own work\n"
    text = "\n".join(log)
    assert "Switching to file-by-file" in text and any(n and "File-by-file" in n for n in notes)
    assert su.status(root=u)["available"] is False                           # the stand-in counts as that commit
    # later the line is fine again: the next update brings the real commit and swaps it in (same files)
    world["route"]("clean", "clean")
    newer = world["push"]({"README.md": "v3\n"}, "v3")
    res2 = su.update(root=u, log=log.append, runner=lambda *a, **k: None)
    assert res2["updated"] and sh(u, "rev-parse", "HEAD") == newer
    assert sh(u, "merge-base", "--is-ancestor", new, "HEAD", check=False) == ""


def test_file_by_file_resumes_and_never_keeps_a_wrong_file(world, monkeypatch):
    u = world["user"]
    new = world["push"]({"data.bin": os.urandom(40_000)}, "data")
    world["route"]("kill_big", "clean")
    # a tampered file (a proxy rewriting content) fails its blob check: nothing is changed
    real = github_server.__globals__["_gb"]
    monkeypatch.setitem(github_server.__globals__, "_gb", lambda repo, *a: b"tampered" if a[0] == "show" else real(repo, *a))
    with pytest.raises(su.UpdateError) as e:
        su.update(root=u, log=lambda m: None, strategies=["files"])
    assert e.value.code in ("verify", "network") and sh(u, "rev-parse", "HEAD") == world["first"]
    assert not (u / "data.bin").exists()
    monkeypatch.setitem(github_server.__globals__, "_gb", real)
    # a .part left by an interrupted run is continued (Range), not started over
    st = uf.staging_dir(u) / "blobs"
    st.mkdir(parents=True, exist_ok=True)
    data = subprocess.run(["git", "show", f"{new}:data.bin"], cwd=world["origin"], capture_output=True).stdout
    bsha = net.git_blob_sha(data)
    (st / f"{bsha}.part").write_bytes(data[:15000])
    world["gh"].RequestHandlerClass.calls.clear()
    res = su.update(root=u, log=lambda m: None, runner=lambda *a, **k: None, strategies=["files"])
    assert res["updated"] and (u / "data.bin").read_bytes() == data
    assert not uf.staging_dir(u).exists()                                    # cleaned after a successful install


# ------------------------------------------------------------------ 4. background / gentle, pause, install later
def test_background_download_pause_resume_then_install_when_chosen(world):
    u = world["user"]
    new = world["push"]({"README.md": "v2\n", "x.bin": os.urandom(30_000)}, "bg")
    world["route"]("kill_big", "clean")
    su.start(root=u, download_only=True, gentle=True)
    time.sleep(0.05)
    su.pause()
    time.sleep(0.6)
    assert su.progress()["paused"] is True and su.progress()["running"]
    su.resume_download()
    p = su.wait(timeout=90)
    assert not p["error"] and p["result"]["ready"] and p["result"]["downloaded"]
    assert sh(u, "rev-parse", "HEAD") == world["first"]                     # nothing installed yet
    st = su.status(root=u)
    assert st["available"] and st["ready"] and st["downloaded"]
    res = su.update(root=u, log=lambda m: None, runner=lambda *a, **k: None)
    assert res["updated"] and tree(u) == sh(world["origin"], "rev-parse", f"{new}^{{tree}}")


def test_every_strategy_failing_is_one_honest_error_and_changes_nothing(world):
    u = world["user"]
    world["push"]({"README.md": "v2\n"}, "x")
    sh(u, "remote", "set-url", "origin", "http://127.0.0.1:9/dead.git")
    world["route"]  # unused
    os.environ["KHORDEGIR_GITHUB_REPO"] = "o/r"
    os.environ["KHORDEGIR_GITHUB_API"] = "http://127.0.0.1:9"
    os.environ["KHORDEGIR_GITHUB_RAW"] = "http://127.0.0.1:9"
    try:
        s = net.settings()
        with pytest.raises(uf.FetchFailed) as e:
            uf.obtain(u, sh(world["origin"], "rev-parse", "master"), "master", repo="o/r", settings=s)
        assert e.value.code == "network" and "Retry continues" in str(e.value)
        assert sh(u, "rev-parse", "HEAD") == world["first"] and sh(u, "status", "--porcelain") == ""
    finally:
        for k in ("KHORDEGIR_GITHUB_REPO", "KHORDEGIR_GITHUB_API", "KHORDEGIR_GITHUB_RAW"):
            os.environ.pop(k, None)


# ------------------------------------------------------------------ 5. the saturated-uplink profile
@pytest.mark.parametrize("path", ["git", "files"])
def test_throttled_high_latency_line_still_completes(world, path):
    """2–5 KB/s, 2–5 s latency, pauses of 60–75 s, dropped connections (×0.1 in the suite; real time with
    KHORDEGIR_SLOW_NET_TESTS=1). Slow is never treated as dead: the update completes and verifies."""
    u = world["user"]
    new = world["push"]({"README.md": "v2\n", "asset.bin": os.urandom(24_000 if SLOW else 60_000)}, "assets")
    if path == "git":
        gp, hp = world["route"]("throttled", "throttled", seed=4, stall_first=2, drop_first=0)
        strategies = ["pack", "steps"]
    else:
        gp, hp = world["route"]("kill_big", "throttled", seed=8)
        hp.stall_first, hp.drop_first = 2, 1
        strategies = ["files"]
    t0 = time.time()
    res = su.update(root=u, log=lambda m: None, runner=lambda *a, **k: None, strategies=strategies)
    assert res["updated"] and tree(u) == sh(world["origin"], "rev-parse", f"{new}^{{tree}}")
    px = gp if path == "git" else hp
    assert px.stats["bytes"] > 0 and px.stats["stalls"] >= 1
    print(f"throttled[{path}] scale={SCALE}: {time.time() - t0:.1f} s, proxy {px.stats}")
