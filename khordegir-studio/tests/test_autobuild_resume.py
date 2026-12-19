"""Scheduled builds resume instead of starting over: a build cut off on one checkout is continued from its claim
branch (BUILD-STATE.json + the engine manifest) on a fresh clone, and the beats finished before are not redone."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
pytestmark = pytest.mark.skipif(not shutil.which("git") or not (DECK / "video.yaml").is_file(), reason="needs git and the deck")
SLUG = "test-claim-video"


def g(cwd, *a):
    return subprocess.run(["git", "-C", str(cwd), *a], check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def origin(tmp_path, monkeypatch):
    for k, v in {"GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@example.org", "GIT_COMMITTER_NAME": "T",
                 "GIT_COMMITTER_EMAIL": "t@example.org"}.items():
        monkeypatch.setenv(k, v)
    bare = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "master", str(bare)], check=True)
    seed = tmp_path / "seed"
    subprocess.run(["git", "clone", "-q", str(bare), str(seed)], check=True, capture_output=True)
    shutil.copy2(ROOT.parent / ".gitignore", seed / ".gitignore")
    (seed / "khordegir-studio").mkdir()
    shutil.copy2(ROOT / ".gitignore", seed / "khordegir-studio" / ".gitignore")
    p = seed / "khordegir-studio" / "videos" / SLUG
    shutil.copytree(DECK, p, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings", ".khordegir-*"))
    from PIL import Image
    (p / "raw").mkdir()
    imgs = []
    for i in range(1, 6):
        Image.new("RGB", (900, 600), (40 * i, 20, 200 - 30 * i)).save(p / "raw" / f"s{i}.jpg")
        imgs.append({"file": f"gen-b{i:03d}.jpg", "beat": i, "local": f"raw/s{i}.jpg", "licence": {"name": "CC0"}})
    (p / "generate.yaml").write_text(yaml.safe_dump({"size": [320, 180], "build": "none", "images": imgs}))
    g(seed, "add", "-A")
    g(seed, "commit", "-q", "-m", "seed")
    g(seed, "push", "-q", "origin", "master")
    return bare


def _clone(tmp_path, origin, name):
    d = tmp_path / name
    subprocess.run(["git", "clone", "-q", str(origin), str(d)], check=True, capture_output=True)
    return d


def test_interrupted_scheduled_build_continues_on_a_fresh_clone(tmp_path, origin, monkeypatch):
    import khordegir.autobuild as ab
    import khordegir.generate as gen
    from khordegir.steps import StepFailed
    calls = []
    real = gen.process_image

    def proc(src, dst, *a, **k):
        calls.append(Path(dst).name.split("-", 3)[-1])
        if crash["on"] and len(calls) == 3:
            raise RuntimeError("daily limit reached (simulated)")
        return real(src, dst, *a, **k)
    crash = {"on": True}
    monkeypatch.setattr(gen, "process_image", proc)

    a = _clone(tmp_path, origin, "run-1")
    ab.claim(a, SLUG, push=True)
    assert g(a, "rev-parse", "--abbrev-ref", "HEAD") == "video/" + SLUG
    with pytest.raises(StepFailed):
        gen.generate(ab.project_dir(a, SLUG), parallel=1)
    st = ab.checkpoint(a, SLUG, push=True)
    assert st["status"] == "building" and "stopped at step" in st["progress"]["summary"]
    # the claim branch carries the state, the manifest and the finished pictures
    files = g(a, "ls-tree", "-r", "--name-only", "HEAD").splitlines()
    pre = f"khordegir-studio/videos/{SLUG}/"
    assert pre + "BUILD-STATE.json" in files and pre + f".khordegir-jobs/generate-{SLUG}.json" in files
    assert pre + "img/gen-b001.jpg" in files and pre + "img/gen-b002.jpg" in files
    assert pre + "img/gen-b003.jpg" not in files  # the beat it stopped at (4 and 5 are independent: they finished)

    # next scheduled run: a new sandbox, a fresh clone of master, another cache
    monkeypatch.setenv("KHORDEGIR_STEP_CACHE", str(tmp_path / "cache-run-2"))
    crash["on"] = False
    calls.clear()
    b = _clone(tmp_path, origin, "run-2")
    found = ab.status(b)
    assert [f["slug"] for f in found] == [SLUG] and found[0]["where"] == "origin"
    r = ab.resume(b, push=True, log=lambda m: None)
    assert r["resumed"] == SLUG and r["ok"], r
    assert calls == ["gen-b003.jpg"]  # only the beat it stopped at — beats 1, 2, 4, 5 were not redone
    assert ab.summarize(b, SLUG)["summary"] == "finished"
    # finished: release the claim, nothing of it reaches the merge
    ab.release(b, SLUG, push=True)
    files = g(b, "ls-tree", "-r", "--name-only", "HEAD").splitlines()
    assert pre + "BUILD-STATE.json" not in files and pre + f".khordegir-jobs/generate-{SLUG}.json" not in files
    assert pre + "img/gen-b005.jpg" in files
    assert ab.status(b) == []


def test_autobuild_cli_status(tmp_path, origin, capsys):
    from khordegir.cli import main
    a = _clone(tmp_path, origin, "c")
    assert main(["autobuild", "status", "--repo", str(a)]) == 0
    assert "no interrupted build" in capsys.readouterr().out
    assert main(["autobuild", "claim", SLUG, "--repo", str(a)]) == 0
    assert main(["autobuild", "status", "--repo", str(a), "--json"]) == 0
    out = json.loads(capsys.readouterr().out.split("\n", 1)[1])
    assert out[0]["slug"] == SLUG and out[0]["where"] == "local"
