"""Pause / Resume of background exports and uploads (bg_worker.BgQueue.pause/resume, pausectl.py, live.Jobs.pause).

* the queue: a queued job pauses at once, a paused job is neither active nor ended, survives re-enqueue, cancel, prune;
* a steps.Job stops at the next safe point with code 75, keeps its finished steps, and a later run continues there;
* a REAL `khordegir finish` in the background exporter is paused mid-export, the worker is killed, and a later Resume
  finishes with streams identical to an uninterrupted run;
* a REAL `khordegir publish` against the fake resumable YouTube server is paused after a chunk (session URI + offset
  kept), the Studio "restarts" (a new Jobs re-attaches it as paused), Resume finishes byte-identical in the SAME
  session; a session older than a week is started again cleanly.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import pytest

from khordegir import bg_worker as bg
from khordegir import export_worker as ew
from khordegir import upload_worker as uw
from khordegir import live as live_mod
from khordegir import pausectl

from fake_youtube import FakeYouTube

ROOT = Path(__file__).resolve().parents[1]
posix = pytest.mark.skipif(os.name != "posix", reason="process groups / SIGKILL are tested on POSIX")
needs_ff = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg not installed")


def _until(fn, secs=60.0, step=0.1):
    end = time.time() + secs
    while time.time() < end:
        if fn():
            return True
        time.sleep(step)
    return bool(fn())


def _kill_group(pid):
    try:
        os.killpg(int(pid), signal.SIGKILL)
    except (OSError, TypeError, ValueError):
        pass


@pytest.fixture(autouse=True)
def _workers(monkeypatch):
    monkeypatch.setenv("KHORDEGIR_EXPORT_WORKER_IDLE", "3")
    monkeypatch.setenv("KHORDEGIR_UPLOAD_WORKER_IDLE", "3")
    monkeypatch.setenv("KHORDEGIR_PAUSE_GRACE", "3")
    monkeypatch.setenv("NO_PROXY", "127.0.0.1,localhost")
    monkeypatch.setenv("no_proxy", "127.0.0.1,localhost")
    yield
    for q in (ew.Q, uw.Q):
        for j in q.list_jobs():
            if j.get("pid"):
                _kill_group(j["pid"])
        w = q.worker_info()
        if w.get("alive") and w.get("pid"):
            _kill_group(w["pid"])


# ------------------------------------------------------------------ the queue (unit)
def test_pause_a_queued_job_resume_cancel_and_it_is_neither_active_nor_ended(monkeypatch):
    for q in (ew.Q, uw.Q):
        monkeypatch.setattr(q, "ensure_worker", lambda *a, **k: {"alive": False})
    j = ew.enqueue("p-unit:c1", ["lint", "x"], title="T")
    p = ew.pause(j["id"])
    assert p["state"] == "paused" and p["paused"] and ew.pause_flag(j["id"]).exists()
    assert "paused" not in bg.ACTIVE and "paused" not in bg.ENDED
    # the Studio re-attaching (enqueue with the same key) never restarts a paused job
    assert ew.enqueue("p-unit:c1", ["lint", "x"])["state"] == "paused"
    assert ew.Q.dismiss(j["id"]) is True  # a paused job may be dismissed (it is not active)
    j = ew.enqueue("p-unit:c2", ["lint", "x"])
    ew.pause(j["id"])
    r = ew.resume(j["id"])
    assert r["state"] == "queued" and not ew.pause_flag(j["id"]).exists()
    ew.pause(j["id"])
    assert ew.cancel(j["id"])["state"] == "cancelled" and not ew.pause_flag(j["id"]).exists()
    # pause all / resume all
    a = uw.enqueue("p-all:c1", ["publish", "a"])
    b = uw.enqueue("p-all:c2", ["publish", "b"])
    assert set(uw.pause_all()) >= {a["id"], b["id"]}
    assert uw.get(a["id"])["state"] == uw.get(b["id"])["state"] == "paused"
    assert set(uw.resume_all()) >= {a["id"], b["id"]}
    assert uw.get(a["id"])["state"] == "queued"


def test_a_paused_job_keeps_its_code_snapshot(monkeypatch):
    monkeypatch.setattr(ew.Q, "ensure_worker", lambda *a, **k: {"alive": False})
    j = ew.enqueue("p-snap:c1", ["lint", "x"])
    ew.pause(j["id"])
    snap = Path(j["code_dir"])
    old = time.time() - 30 * 86400
    os.utime(snap, (old, old))
    ew.Q.prune_snapshots(keep_days=0)
    assert snap.is_dir()  # Resume a month later still has the code it was queued with


def test_finish_of_a_run_that_was_pausing_is_paused_with_its_progress():
    j = ew.enqueue("p-fin:c1", ["lint", "x"])
    ew.update(j["id"], lambda x: x.update(state="running", progress={"overall": 42.0, "pct": 42.0}) and None)
    ew.pause_flag(j["id"]).write_text("1")

    class R:
        id, code, tail, cancelled, url, t0, pausing = j["id"], pausectl.PAUSED_CODE, "", False, "", time.time(), time.time()
    out = ew.Q._finish(R)
    assert out["state"] == "paused" and out["progress"]["overall"] == 42.0 and out["pause_point"] == "safe point"
    assert out["history"][-1]["outcome"] == "paused"
    # a run that finished before it reached the safe point is simply done
    j2 = ew.enqueue("p-fin:c2", ["lint", "x"])
    ew.pause_flag(j2["id"]).write_text("1")
    R.id, R.code = j2["id"], 0
    assert ew.Q._finish(R)["state"] == "done" and not ew.pause_flag(j2["id"]).exists()


def test_studio_pause_counts_paused_rows_apart_and_they_do_not_block():
    jobs = live_mod.Jobs()
    job = {"id": "studio-p", "status": "paused", "title": "Export", "spec": {"steps": [{"label": "F", "args": ["finish", "a"]}]},
           "steps": 1, "step": 1, "export": {"projectName": "p"}, "chain": [{"label": "F", "status": "paused"}], "finished": time.time()}
    jobs.jobs[job["id"]] = job
    v = jobs.window_view()
    row = next(r for r in v["jobs"] if r["id"] == "studio-p")
    assert row["state"] == "paused" and v["counts"]["paused"] == 1 and v["active"] == 0
    assert jobs.blocking() == [] and jobs.running() == []


# ------------------------------------------------------------------ steps.Job: the safe point between two steps
JOB = textwrap.dedent("""
    import os, sys
    from pathlib import Path
    from khordegir.steps import Job, Step
    root, flag = Path(sys.argv[1]), os.environ["KHORDEGIR_PAUSE_FILE"]
    seen = root / "ran.txt"
    def mk(name, text, pause=False):
        def fn(ctx):
            with open(seen, "a") as f:
                f.write(name + "\\n")
            ctx.out("o").write_text(text)
            if pause:  # the user presses Pause while this step runs
                Path(flag).write_text("1")
        return fn
    job = Job("pause-test", root, kind="t", log=lambda m: None)
    job.add(Step("a", mk("a", "A"), outputs={"o": "a.txt"}, final=("o",)))
    job.add(Step("b", mk("b", "B", pause=len(sys.argv) > 2), deps=["a"], outputs={"o": "b.txt"}, final=("o",)))
    job.add(Step("c", mk("c", "C"), deps=["b"], outputs={"o": "c.txt"}, final=("o",)))
    job.run()
    print("DONE")
""")


def test_a_job_stops_at_the_next_safe_point_with_code_75_and_continues_there(tmp_path):
    script = tmp_path / "job.py"
    script.write_text(JOB)
    flag = tmp_path / "pause-flag"
    env = dict(os.environ, KHORDEGIR_PAUSE_FILE=str(flag), PYTHONPATH=str(ROOT), KHORDEGIR_NO_VENV="1")
    main = ["-c", "import runpy,sys; from khordegir.pausectl import Paused, PAUSED_CODE\n"
                  "sys.argv = sys.argv[1:]\ntry:\n runpy.run_path(sys.argv[0], run_name='__main__')\nexcept Paused:\n sys.exit(PAUSED_CODE)"]
    r = subprocess.run([sys.executable, *main, str(script), str(tmp_path), "pause"], env=env, capture_output=True, text=True)
    assert r.returncode == pausectl.PAUSED_CODE, r.stdout + r.stderr
    assert (tmp_path / "ran.txt").read_text().split() == ["a", "b"]  # step b finished, c did not start
    man = json.loads(next((tmp_path / ".khordegir-jobs").glob("pause-test.json")).read_text())
    assert man["status"] == "paused" and man["steps"]["b"]["status"] == "done"
    assert (man["steps"].get("c") or {}).get("status") in (None, "pending")
    flag.unlink()  # Resume
    r = subprocess.run([sys.executable, *main, str(script), str(tmp_path)], env=env, capture_output=True, text=True)
    assert r.returncode == 0 and "DONE" in r.stdout, r.stdout + r.stderr
    assert (tmp_path / "ran.txt").read_text().split() == ["a", "b", "c"]  # nothing finished was redone
    assert [p.read_text() for p in tmp_path.rglob("c.txt")] == ["C"]


# ------------------------------------------------------------------ integration: a real finish in the exporter
def _take(tmp_path, secs=40):
    proj = tmp_path / "proj"
    (proj / "recordings").mkdir(parents=True)
    (proj / "video.yaml").write_text("title: T\nslides: []\n")
    take = proj / "recordings" / "take-20261224-120000.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=s=960x540:r=30:d={secs}", "-f", "lavfi",
                    "-i", f"sine=f=220:d={secs}", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", "-shortest", str(take)],
                   check=True)
    take.with_name(take.stem + ".beats.json").write_text(json.dumps(
        {"version": 2, "duration": secs, "events": [{"t": 0, "beat": 1}], "project": str(proj), "stageProject": str(proj),
         "source": "tab", "width": 960, "height": 540}))
    return proj, take


def _finish_args(proj, take, out):
    return ["finish", str(take), "--crf", "30", "--project", str(proj), "--profile", "none", "--voice", "off",
            "--music", "off", "-o", str(out)]


def _streams_md5(p):
    """The encoded packets of every stream (container metadata such as the muxing time left out)."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-map", "0", "-c", "copy", "-f", "md5", "-"],
                       capture_output=True, text=True, check=True)
    return r.stdout.strip()


@posix
@needs_ff
def test_pause_mid_export_kill_the_worker_resume_later_gives_the_same_output(tmp_path):
    proj, take = _take(tmp_path)
    # the reference: the same export, uninterrupted
    ref = tmp_path / "ref" / "out.mp4"
    ref.parent.mkdir()
    env = dict(os.environ, KHORDEGIR_NO_VENV="1", PYTHONPATH=str(ROOT))
    env.pop("KHORDEGIR_PAUSE_FILE", None)
    r = subprocess.run([sys.executable, "-m", "khordegir", *_finish_args(proj, take, ref), "--restart"], cwd=str(ROOT), env=env,
                       capture_output=True, text=True, timeout=600)
    assert r.returncode == 0 and ref.is_file(), r.stdout[-3000:] + r.stderr[-3000:]
    # the paused one, in the background exporter
    out = tmp_path / "out.mp4"
    spec = {"steps": [{"label": "Finish → MP4", "required": True, "args": _finish_args(proj, take, out)}], "cwd": str(ROOT),
            "title": "Export", "extra": {"export": {}}}
    j = ew.queue_step("studio-pause-export", 1, spec)
    wid = j["id"]
    assert _until(lambda: (ew.get(wid) or {}).get("state") == "running" and (ew.get(wid) or {}).get("progress"), 120), ew.read_log(wid)[0]
    run_pid = ew.get(wid)["pid"]
    ew.pause(wid)
    assert _until(lambda: (ew.get(wid) or {}).get("state") == "paused", 60), ew.read_log(wid)[0]
    assert not out.exists()  # paused mid-export: no half file at the real name
    assert _until(lambda: not bg.alive(run_pid), 10)  # the command (and its ffmpeg) is gone: CPU / GPU released
    w = ew.worker_info()
    if w.get("alive"):
        os.kill(int(w["pid"]), signal.SIGKILL)  # the worker is killed while the job is paused (or a reboot)
    assert _until(lambda: not ew.worker_info().get("alive"), 15)
    assert ew.get(wid)["state"] == "paused"  # it stays paused on disk
    time.sleep(1.0)  # … any time later
    ew.resume(wid)
    ew.ensure_worker(wait=10)
    assert _until(lambda: (ew.get(wid) or {}).get("state") in ew.ENDED, 600), ew.read_log(wid)[0]
    assert ew.get(wid)["state"] == "done", ew.read_log(wid)[0]
    assert [h["outcome"] for h in ew.get(wid)["history"]][-2:] == ["paused", "done"]
    assert _streams_md5(out) == _streams_md5(ref)  # identical to the uninterrupted run


# ------------------------------------------------------------------ integration: a real publish, fake YouTube
def _studio(tmp_path, monkeypatch, fake, mb=12):
    import yaml
    st = tmp_path / "studio"
    (st / "playlists").mkdir(parents=True)
    (st / "videos").mkdir()
    shutil.copy(ROOT / "channel.yaml", st / "channel.yaml")
    monkeypatch.setenv("KHORDEGIR_ROOT", str(st))
    monkeypatch.setenv("KHORDEGIR_ASR", "off")
    monkeypatch.setenv("KHORDEGIR_GOOGLEAPIS_BASE", fake.base)
    ep = st / "videos" / "ep1"
    ep.mkdir()
    doc = {"title": "Ep", "slides": [{"template": "t", "say": "Hello there, friends.", "duration": 10}],
           "youtube": {"title": "Pause test", "description": "Hi", "tags": ["x"]}}
    (ep / "video.yaml").write_text(yaml.safe_dump(doc), encoding="utf-8")
    video = ep / "final.mp4"
    video.write_bytes(os.urandom(mb * 1024 * 1024))
    from khordegir import youtube as yt
    yt._write_private(yt.token_file(), {"access_token": "tok", "refresh_token": "r", "expires_at": 9e12,
                                        "scope": " ".join(yt.SCOPES), "obtained_at": time.time()})
    return st, ep, video


def _publish_steps(ep, video):
    return [{"label": "Upload + schedule on YouTube", "required": True,
             "args": ["publish", str(ep), "--video", str(video), "--no-preflight", "--no-retime", "--no-captions", "--no-wait"]}]


def _starts(fake):
    return [int(c[2].split()[1].split("-")[0]) for c in fake.calls if c[0] == "PUT" and c[2].startswith("bytes ") and "*" not in c[2]]


@posix
def test_pause_an_upload_restart_the_studio_resume_same_session_byte_identical(tmp_path, monkeypatch):
    fake = FakeYouTube(rate=2.0 * 1024 * 1024)
    try:
        st, ep, video = _studio(tmp_path, monkeypatch, fake, mb=16)
        jobs = live_mod.Jobs()
        jobs.detach_uploads = True
        cid = jobs.start_chain(_publish_steps(ep, video), ROOT, {"export": {"outName": "final.mp4", "out": str(video),
                                                                            "projectName": "ep1", "publish": {"when": "now"}}},
                               title="Export ep1")
        wid = uw.job_id(f"{cid}:c1")
        assert _until(lambda: fake.received() >= 4 * 1024 * 1024, 60), uw.read_log(wid)[0][-3000:] if uw.get(wid) else ""
        # Pause from the Jobs window / tray / job panel (the same server action)
        jobs.queue_action({"action": "pause", "id": cid})
        assert _until(lambda: (jobs.get(cid) or {}).get("status") == "paused", 60), (jobs.get(cid) or {}).get("output", "")[-3000:]
        wj = uw.get(wid)
        assert wj["state"] == "paused", uw.read_log(wid)[0][-2000:]
        sess = wj["session"]
        assert sess["uri"].endswith("/upload/session/1") and 0 < sess["offset"] < video.stat().st_size
        kept = fake.received()
        assert kept % (4 * 1024 * 1024) == 0 and kept < video.stat().st_size  # it stopped after a whole chunk
        assert "upload paused at" in uw.read_log(wid)[0]
        v = jobs.window_view()
        row = next(r for r in v["jobs"] if r["id"] == cid)
        assert row["state"] == "paused" and v["active"] == 0 and jobs.blocking() == []  # no close warning, no inhibitor
        assert _until(lambda: not uw.worker_info().get("alive"), 20)  # the worker exits: nothing runs
        time.sleep(1.0)
        assert fake.received() == kept  # nothing is sent while paused
        # the Studio (and the app) restart: the paused job is picked up again, still paused
        jobs2 = live_mod.Jobs()
        jobs2.detach_uploads = True
        assert cid in jobs2.reattach_uploads()
        assert _until(lambda: (jobs2.get(cid) or {}).get("status") == "paused", 30), (jobs2.get(cid) or {}).get("output", "")[-2000:]
        assert uw.get(wid)["state"] == "paused" and fake.received() == kept
        # Resume, later
        jobs2.queue_action({"action": "resume", "id": cid})
        assert _until(lambda: (jobs2.get(cid) or {}).get("status") == "done", 120), (jobs2.get(cid) or {}).get("output", "")[-3000:]
        assert uw.get(wid)["state"] == "done"
        assert len(fake.sessions) == 1  # the SAME upload session
        assert fake.digest("1") == hashlib.sha256(video.read_bytes()).hexdigest()  # byte-identical
        starts = _starts(fake)
        assert starts.count(0) == 1 and kept in starts  # it went on from the kept byte, never from 0 again
        assert "resuming the interrupted upload" in uw.read_log(wid)[0]
    finally:
        fake.close()


@posix
def test_a_paused_upload_whose_session_expired_starts_again_cleanly(tmp_path, monkeypatch):
    fake = FakeYouTube(rate=2.0 * 1024 * 1024)
    try:
        st, ep, video = _studio(tmp_path, monkeypatch, fake, mb=12)
        args = _publish_steps(ep, video)[0]["args"]
        j = uw.enqueue("expire:c1", args, title="ep1", env=uw.job_env(args))
        uw.ensure_worker(wait=10)
        assert _until(lambda: fake.received() >= 4 * 1024 * 1024, 60), uw.read_log(j["id"])[0][-3000:]
        uw.pause(j["id"])
        assert _until(lambda: uw.get(j["id"])["state"] == "paused", 60), uw.read_log(j["id"])[0][-3000:]
        # a week passes: Google forgot the session (and ours is older than SESSION_MAX_AGE)
        from khordegir import youtube as yt
        os.environ["KHORDEGIR_ROOT"] = str(st)
        sf = yt.session_file(video)
        s = json.loads(sf.read_text())
        s["created"] = time.time() - 7 * 86400
        sf.write_text(json.dumps(s))
        uw.resume(j["id"])
        uw.ensure_worker(wait=10)
        assert _until(lambda: uw.get(j["id"])["state"] == "done", 120), uw.read_log(j["id"])[0][-3000:]
        assert len(fake.sessions) == 2  # a fresh session …
        assert fake.digest("2") == hashlib.sha256(video.read_bytes()).hexdigest()  # … with the whole file, byte-identical
        assert "older than YouTube keeps one" in uw.read_log(j["id"])[0]
    finally:
        fake.close()
