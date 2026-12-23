"""One-click self-update (khordegir/selfupdate.py) against real throw-away git repositories: a bare "GitHub", a user
clone, and a second clone that pushes new commits. Never loses work: stash + restore, conflicts keep the stash,
fast-forward only, dependencies only when they changed, rollback on failure, offline is a plain message."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from khordegir import selfupdate as su
from khordegir.cli import main


def sh(cwd, *args):
    r = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def commit(repo: Path, files: dict, msg: str) -> str:
    for name, text in files.items():
        p = repo / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    sh(repo, "add", "-A")
    sh(repo, "commit", "-qm", msg)
    return sh(repo, "rev-parse", "HEAD")


@pytest.fixture
def repos(tmp_path, monkeypatch):
    for k, v in {"GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@x", "GIT_COMMITTER_NAME": "T", "GIT_COMMITTER_EMAIL": "t@x"}.items():
        monkeypatch.setenv(k, v)
    origin = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "master", str(origin)], check=True)
    dev = tmp_path / "dev"
    subprocess.run(["git", "clone", "-q", str(origin), str(dev)], check=True)
    sh(dev, "checkout", "-qb", "master")
    commit(dev, {"README.md": "v1\n", "package.json": '{"v": 1}\n', "khordegir-studio/app.py": "A = 1\n"}, "first")
    sh(dev, "push", "-q", "origin", "master")
    user = tmp_path / "user"
    subprocess.run(["git", "clone", "-q", str(origin), str(user)], check=True)
    monkeypatch.delenv("KHORDEGIR_REPO", raising=False)
    return {"origin": origin, "dev": dev, "user": user}


def push(r, files, msg):
    sha = commit(r["dev"], files, msg)
    sh(r["dev"], "push", "-q", "origin", "master")
    return sha


def test_status_badge_and_fast_forward_with_commit_list(repos):
    u = repos["user"]
    assert su.status(fetch=True, root=u)["available"] is False
    push(repos, {"README.md": "v2\n"}, "Calm chapters")
    push(repos, {"khordegir-studio/app.py": "A = 2\n"}, "Faster upload")
    st = su.status(fetch=True, root=u)
    assert st["available"] and st["behind"] == 2 and [c["subject"] for c in st["commits"]] == ["Faster upload", "Calm chapters"]
    assert "Update available: 2" in su.format_status(st)
    ran = []
    res = su.update(root=u, log=lambda m: None, runner=lambda cmd, cwd, log, timeout=0: ran.append(cmd))
    assert res["updated"] and len(res["commits"]) == 2 and ran == []                 # no dependency file changed → nothing reinstalled
    assert (u / "khordegir-studio" / "app.py").read_text() == "A = 2\n"
    state = json.loads(su.state_file().read_text())
    assert state["previous"] == res["from"] and state["last_update"]["to"] == res["to"] and state["seen"] is False
    assert su.status(root=u)["just_updated"]["to"] == res["to"]
    su.mark_seen()
    assert "just_updated" not in su.status(root=u)
    assert su.update(root=u, log=lambda m: None)["updated"] is False                  # already up to date


def test_uncommitted_work_is_stashed_and_put_back(repos):
    u = repos["user"]
    push(repos, {"README.md": "v2\n"}, "docs")
    (u / "khordegir-studio" / "app.py").write_text("A = 1  # my local tweak\n")
    (u / "notes.txt").write_text("mine, untracked\n")
    with pytest.raises(su.UpdateError) as e:
        su.update(stash=False, root=u, log=lambda m: None)
    assert e.value.code == "dirty" and "app.py" in str(e.value)
    res = su.update(root=u, log=lambda m: None, runner=lambda *a, **k: None)
    assert res["updated"] and not res["stash_note"]
    assert (u / "README.md").read_text() == "v2\n"
    assert "my local tweak" in (u / "khordegir-studio" / "app.py").read_text() and (u / "notes.txt").is_file()
    assert sh(u, "stash", "list") == ""


def test_conflicting_local_change_is_kept_in_the_stash(repos):
    u = repos["user"]
    push(repos, {"README.md": "upstream wording\n"}, "reword")
    (u / "README.md").write_text("my wording\n")
    res = su.update(root=u, log=lambda m: None, runner=lambda *a, **k: None)
    assert res["updated"] and "kept aside in the git stash" in res["stash_note"]
    assert (u / "README.md").read_text() == "upstream wording\n"                     # updated, clean tree
    assert "khordegir-update" in sh(u, "stash", "list")                              # the user's change is safe
    assert sh(u, "status", "--porcelain") == ""


def test_own_commits_cannot_fast_forward_nothing_changes(repos):
    u = repos["user"]
    push(repos, {"README.md": "v2\n"}, "upstream")
    mine = commit(u, {"local.txt": "x\n"}, "my own commit")
    (u / "wip.txt").write_text("wip\n")
    with pytest.raises(su.UpdateError) as e:
        su.update(root=u, log=lambda m: None)
    assert e.value.code == "no_ff" and "1 commit(s) of its own" in str(e.value)
    assert sh(u, "rev-parse", "HEAD") == mine and (u / "wip.txt").read_text() == "wip\n" and sh(u, "stash", "list") == ""
    assert su.status(root=u)["diverged"]


def test_offline_is_a_plain_message(repos):
    u = repos["user"]
    sh(u, "remote", "set-url", "origin", "https://127.0.0.1:9/nowhere.git")
    (u / "x.txt").write_text("dirty\n")
    with pytest.raises(su.UpdateError) as e:
        su.update(root=u, log=lambda m: None)
    assert e.value.code in ("offline", "fetch")
    assert (u / "x.txt").read_text() == "dirty\n" and sh(u, "stash", "list") == ""


def test_dependencies_only_when_changed_and_rollback_on_failure(repos):
    u = repos["user"]
    before = sh(u, "rev-parse", "HEAD")
    push(repos, {"package.json": '{"v": 2}\n', "khordegir-studio/requirements.txt": "pyyaml\n"}, "deps")
    calls = []

    def failing(cmd, cwd, log, timeout=0):
        calls.append(cmd)
        if cmd[0] == "npm" and len([c for c in calls if c[0] == "npm"]) == 1:
            raise su.UpdateError("npm install failed: E404", "deps")
    (u / "mine.txt").write_text("keep me\n")
    with pytest.raises(su.UpdateError) as e:
        su.update(root=u, log=lambda m: None, runner=failing)
    assert e.value.code == "rolled_back" and before[:7] in str(e.value)
    assert sh(u, "rev-parse", "HEAD") == before and (u / "mine.txt").read_text() == "keep me\n"
    assert calls[0][:2] == ["npm", "install"]
    ok = []
    res = su.update(root=u, log=lambda m: None, runner=lambda cmd, cwd, log, timeout=0: ok.append((cmd, Path(cwd).name)))
    assert res["updated"] and res["installed"] == ["npm (studio editor)", "Python packages", ]
    assert ok[0][0][:3] == ["npm", "install", "--no-audit"] and ok[1][0][-1] == "setup" and ok[1][1] == "khordegir-studio"
    # roll back the last update
    su.rollback(root=u, log=lambda m: None, runner=lambda *a, **k: None)
    assert sh(u, "rev-parse", "HEAD") == before


def test_plan_actions_and_detached_and_cli(repos, monkeypatch, capsys):
    a = su.plan_actions(["desktop/main.js", "desktop/package-lock.json", "lib/x.js", "khordegir-studio/pyproject.toml"])
    assert a == {"npm_root": False, "npm_desktop": True, "python": True, "build": True, "app_restart": True}
    u = repos["user"]
    push(repos, {"README.md": "v3\n"}, "Third")
    monkeypatch.setenv("KHORDEGIR_REPO", str(u))
    assert main(["update", "--check"]) == 0 and "Third" in capsys.readouterr().out
    assert main(["update"]) == 0 and "updated" in capsys.readouterr().out
    sh(u, "checkout", "-q", "--detach")
    with pytest.raises(su.UpdateError) as e:
        su.update(root=u, log=lambda m: None)
    assert e.value.code == "detached"
    assert su.status(root=u)["updatable"] is False


def test_not_a_checkout(tmp_path):
    st = su.status(root=tmp_path)
    assert st["updatable"] is False and "installed package" in st["reason"]
    with pytest.raises(su.UpdateError):
        su.update(root=tmp_path, log=lambda m: None)


# ------------------------------------------------------------------ progress, stall watchdog, one run at a time, report
def test_parse_git_progress_lines():
    d = su.parse_git_progress("Receiving objects:  25% (250/1000), 12.00 MiB | 2.00 MiB/s")
    assert d["stage"] == "receiving" and d["pct"] == 25 and d["objects"] == 250 and d["objects_total"] == 1000
    assert d["bytes"] == 12 * 1048576 and d["git_rate"] == 2 * 1048576 and d["total"] == 48 * 1048576
    assert su.parse_git_progress("remote: Counting objects:  40% (4/10)", d)["stage"] == "preparing"
    r = su.parse_git_progress("Resolving deltas: 100% (5/5), done.", d)
    assert r["stage"] == "resolving" and r["total"] == r["bytes"]
    assert su.parse_git_progress("From https://github.com/o/r") is None
    line = su.transfer_line(dict(d, rate=2 * 1048576, eta=18))
    assert line == "12.0 MB of ≈48.0 MB · 25% · 2.00 MB/s · 0:18 left"


FAKE_GIT = r"""
import sys, time
for p in (10, 50, 100):
    sys.stderr.write(f"Receiving objects:  {p}% ({p}/100), {p/10:.2f} MiB | 1.00 MiB/s\r"); sys.stderr.flush(); time.sleep(0.05)
sys.stderr.write("\nResolving deltas: 100% (3/3), done.\n"); sys.stderr.flush()
if len(sys.argv) > 1: time.sleep(30)   # "stall": the network stops sending
"""


def test_fetch_progress_streams_and_stall_is_a_plain_error(tmp_path):
    import sys
    import time
    seen = []
    last = su.fetch_progress(tmp_path, seen.append, cmd=[sys.executable, "-c", FAKE_GIT])
    assert [d["pct"] for d in seen if d.get("stage") == "receiving"] == [10, 50, 100]
    assert last["stage"] == "done" and last["bytes"] == last["total"] == 10 * 1048576
    t = time.time()
    with pytest.raises(su.UpdateError) as e:
        su.fetch_progress(tmp_path, lambda d: None, stall=1, cmd=[sys.executable, "-c", FAKE_GIT, "stall"])
    assert e.value.code == "stalled" and "no data arrived" in str(e.value) and "10.0 MB" in str(e.value)
    assert time.time() - t < 10                                            # killed by the watchdog, not after 30 s


def test_background_run_phases_events_report_and_single_run(repos):
    u = repos["user"]
    push(repos, {"README.md": "v2\n"}, "New chapters (#7)")
    (u / "mine.txt").write_text("local edit\n")
    r1 = su.start(root=u, runner=lambda *a, **k: None)
    r2 = su.start(root=u)                                                  # “Check again” / a second click: no 2nd run
    assert r1["started"] and r2.get("already") and r2["job"] == r1["job"]
    p = su.wait()
    assert not p["running"] and not p["error"], p["error"]
    ph = p["phases"]
    assert [ph[k]["state"] for k in su.PHASES] == ["done", "done", "done", "done", "pending"]   # restart: the app's part
    assert all(ph[k]["secs"] >= 0 and ph[k]["end"] >= ph[k]["start"] > 0 for k in su.PHASES[:-1])
    kinds = [e["type"] for e in su.progress()["events"]]
    assert kinds[0] == "start" and kinds[-1] == "end" and "log" in kinds
    running = [e["phase"] for e in su.progress()["events"] if e["type"] == "phase" and e["state"] == "running"]
    assert running == ["check", "download", "verify", "install"]
    seqs = [e["seq"] for e in su.progress()["events"]]
    assert seqs == sorted(seqs) and su.progress(since=seqs[-1])["events"] == []
    res = p["result"]
    assert res["updated"] and res["from_commit"]["sha"] == res["from"] and res["to_commit"]["subject"] == "New chapters (#7)"
    assert res["commits"][0]["pr"] == 7 and res["duration"] >= 0 and "downloaded_bytes" in res
    assert (u / "mine.txt").read_text() == "local edit\n"


def test_failed_run_names_the_step_and_retry_resumes(repos):
    u = repos["user"]
    push(repos, {"README.md": "v2\n"}, "docs")
    good = sh(u, "remote", "get-url", "origin")
    sh(u, "remote", "set-url", "origin", "https://127.0.0.1:9/nowhere.git")
    su.start(root=u)
    p = su.wait()
    assert p["failed_step"] == "check" and p["failed_name"] == "Checking GitHub" and p["phases"]["check"]["state"] == "failed"
    assert p["hint"] and p["code"] in ("offline", "fetch") and not p["changed"]
    sh(u, "remote", "set-url", "origin", good)
    assert su.start(root=u, resume=True, runner=lambda *a, **k: None)["started"]
    p = su.wait()
    assert p["resumed_from"] == "check" and not p["error"] and p["result"]["updated"]


def test_status_shows_installed_latest_checked_dirty_and_rollback(repos):
    u = repos["user"]
    first = sh(u, "rev-parse", "HEAD")
    st = su.status(fetch=True, root=u)
    assert not st["available"] and st["installed"]["sha"] == first and st["latest"]["sha"] == first
    assert st["installed"]["subject"] == "first" and st["installed"]["date"] and st["checked_at"] > 0
    push(repos, {"README.md": "v2\n"}, "second")
    su.update(root=u, log=lambda m: None, runner=lambda *a, **k: None)
    (u / "README.md").write_text("my edit\n")
    (u / "new.txt").write_text("x\n")
    st = su.status(root=u)
    assert {(d["path"], d["what"]) for d in st["dirty_detail"]} == {("README.md", "edited"), ("new.txt", "new file")}
    rb = st["rollback"]
    assert rb["to"]["sha"] == first and rb["from"]["subject"] == "second" and rb["at"] and rb["commits"] == 1


def test_github_check_lists_changes_without_downloading(repos, monkeypatch):
    u = repos["user"]
    head = sh(u, "rev-parse", "HEAD")
    sh(u, "remote", "set-url", "origin", "https://github.com/o/r.git")
    new = "f" * 40
    monkeypatch.setattr(su, "remote_head", lambda root, branch, timeout=0: {"master": new})
    calls = []

    def gh(path, timeout=10):
        calls.append(path)
        return {"ahead_by": 2, "behind_by": 0, "html_url": "https://github.com/o/r/compare/x...y", "commits": [
            {"sha": "a" * 40, "commit": {"message": "Merge pull request #5 from o/fix\n\nFaster upload", "author": {"name": "D"}, "committer": {"date": "2026-12-21T10:00:00Z"}}},
            {"sha": new, "commit": {"message": "Calm chapters (#6)", "author": {"name": "D"}, "committer": {"date": "2026-12-22T10:00:00Z"}}}]}
    monkeypatch.setattr(su, "_gh_json", gh)
    monkeypatch.setattr(su, "fetch_progress", lambda *a, **k: pytest.fail("the check must not download"))
    st = su.status(fetch=True, root=u)
    assert calls == [f"repos/o/r/compare/{head}...{new}"]
    assert st["available"] and st["behind"] == 2 and not st["downloaded"]
    assert st["latest"]["subject"] == "Calm chapters (#6)" and st["latest"]["date"].startswith("2026-12-22")
    assert [c.get("pr") for c in st["commits"]] == [6, 5] and st["commits"][1]["pr_title"] == "Faster upload"
    assert st["commits"][0]["pr_url"] == "https://github.com/o/r/pull/6"
    # GitHub's API is rate-limited / unreachable: still “new version available”, the list comes with the download
    monkeypatch.setattr(su, "_gh_json", lambda *a, **k: (_ for _ in ()).throw(OSError("403")))
    st = su.status(fetch=True, root=u)
    assert st["available"] and st["behind"] == -1 and st["commits"] == []


# ------------------------------------------------------------------ automatic updates, restart always manual (2026-12-23)
def test_auto_update_waits_for_recording_and_jobs_and_never_restarts_by_itself():
    from khordegir import live_publish as lp

    class Rec:
        open = {}

    class Jobs:
        def __init__(self, run):
            self.run = run

        def running(self):
            return self.run

    class App:
        def __init__(self, recording=False, jobs=()):
            self.recorder = Rec()
            self.recorder.open = {"r1": "take.webm"} if recording else {}
            self.jobs = Jobs(list(jobs))

    assert lp.auto_update_busy(App()) == ""
    assert "recorded" in lp.auto_update_busy(App(recording=True))
    assert "export" in lp.auto_update_busy(App(jobs=[{"id": "j"}]))
    js = (Path(su.__file__).parent / "live_ui" / "studio.js").read_text(encoding="utf-8")
    # no countdown, no timer that restarts: Restart now is the only way, after Update now, Roll back or an automatic update
    assert "Restarting in" not in js and "setTimeout(restartAfterUpdate" not in js and "restartT" not in js and "Restarting…" not in js
    assert js.count("restartAfterUpdate()") - js.count("function restartAfterUpdate()") == 1 and '$("updRestart").onclick = () => restartAfterUpdate();' in js
    assert "postJ(\"/live/update\", { stash: true, auto: true })" in js and "autoUpdate: true" in js
    html = (Path(su.__file__).parent / "live_ui" / "studio.html").read_text(encoding="utf-8")
    assert 'id="mAutoUpdate"' in html and 'data-feature="help.auto_update"' in html
