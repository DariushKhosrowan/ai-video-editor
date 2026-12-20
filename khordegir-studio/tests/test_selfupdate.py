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
