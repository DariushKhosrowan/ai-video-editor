"""The background exporter (khordegir/export_worker.py): Export… chains that survive closing, restarting or updating
the Studio.

The integration tests run a REAL `khordegir finish` (ffmpeg encode of a generated take) in the detached worker: the
Studio-like parent is SIGKILLed mid-export and the export still completes (valid MP4) and the chain's next step is
queued by the worker itself; a new Studio re-attaches and its chain ends done without encoding again; the worker
itself is SIGKILLed mid-export and the next worker resumes the step."""
from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import sys
import textwrap
import threading
import time
from pathlib import Path

import pytest

from khordegir import bg_worker as bg
from khordegir import export_worker as ew
from khordegir import upload_worker as uw
from khordegir import live as live_mod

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
    yield
    for q in (ew.Q, uw.Q):  # never leave a detached worker (or its run) behind
        for j in q.list_jobs():
            if j.get("pid"):
                _kill_group(j["pid"])
        w = q.worker_info()
        if w.get("alive") and w.get("pid"):
            _kill_group(w["pid"])


# ------------------------------------------------------------------ unit
def test_same_resumable_commands_as_the_studio():
    assert ew.RESUMABLE == live_mod.RESUMABLE


def test_classify_and_step_args():
    assert ew.classify(0, "") == "done"
    assert ew.classify(-9, "") == "crash"
    assert ew.classify(1, "connection reset") == "fatal"  # an export error is deterministic: no blind retries
    assert ew.step_args({"args": ["finish", "t.mp4"]}) == ["finish", "t.mp4", "--resume"]
    assert ew.step_args({"args": ["finish", "t.mp4"]}, "restart") == ["finish", "t.mp4", "--restart"]
    assert ew.step_args({"args": ["lint", "p"]}) == ["lint", "p"]


def test_snapshot_copies_code_and_templates_and_links_assets(tmp_path):
    src = tmp_path / "khordegir"
    (src / "assets").mkdir(parents=True)
    (src / "templates").mkdir()
    (src / "__main__.py").write_text("print('hi')\n")
    (src / "bg_worker.py").write_text("# engine\n")
    (src / "templates" / "t.html").write_text("<p>t</p>")
    (src / "assets" / "big.jpg").write_bytes(b"x" * 1000)
    snap = ew.snapshot_code(src)
    assert (snap / "khordegir" / "templates" / "t.html").is_file()  # an export renders templates: copied
    assets = snap / "khordegir" / "assets"
    assert assets.is_symlink() and (assets / "big.jpg").read_bytes() == b"x" * 1000  # 300 MB of assets: linked
    assert ew.snapshot_code(src) == snap  # by content: reused
    (src / "assets" / "other.jpg").write_bytes(b"y")
    assert ew.snapshot_code(src) == snap  # a data change is not a code change
    (src / "__main__.py").write_text("print('v2')\n")
    assert ew.snapshot_code(src) != snap
    # the uploader's snapshot of the same tree leaves the data out entirely
    assert not (uw.snapshot_code(src) / "khordegir" / "assets").exists()


def test_snapshot_copies_the_assets_under_an_appimage(tmp_path, monkeypatch):
    src = tmp_path / "khordegir"
    (src / "assets").mkdir(parents=True)
    (src / "__main__.py").write_text("")
    (src / "assets" / "a.png").write_bytes(b"png")
    monkeypatch.setenv("APPIMAGE", "/opt/Khordegir.AppImage")  # its mount goes away when the app closes
    snap = ew.snapshot_code(src)
    real = Path(os.path.realpath(snap / "khordegir" / "assets"))
    assert real.parent == ew.queue_dir() / "data" and (real / "a.png").read_bytes() == b"png"


def _spec(*steps):
    return {"steps": [dict(s) for s in steps], "cwd": str(ROOT), "title": "Export ep", "extra": {"export": {"projectName": "ep"}}}


def _no_worker(monkeypatch):
    """Only the queueing is tested: no worker may pick a job up meanwhile (it would run it and change its state — a race)."""
    for q in (ew.Q, uw.Q):
        monkeypatch.setattr(q, "ensure_worker", lambda *a, **k: {"alive": False})


def test_the_worker_queues_the_next_chain_step_itself(monkeypatch):
    _no_worker(monkeypatch)  # it would run "lint p" and end it
    spec = _spec({"label": "Finish → MP4", "args": ["finish", "t.mp4"], "required": True},
                 {"label": "Lint", "args": ["lint", "p"]},
                 {"label": "Upload + schedule on YouTube", "args": ["publish", "ep", "--video", "o.mp4"]})
    j1 = ew.queue_step("studio-abc", 1, spec)
    assert j1["id"] == ew.job_id("studio-abc:c1") and j1["args"] == ["finish", "t.mp4", "--resume"]
    assert j1["meta"]["chain"] == "studio-abc" and j1["meta"]["step"] == 1
    # done → step 2 (an export-queue step); the Studio would use the same key, so it is the same job
    done = ew.update(j1["id"], lambda j: j.update(state="done") and None)
    ew._after_end(ew.Q, done)
    j2 = ew.find("studio-abc:c2")
    assert j2 and j2["state"] == "queued" and j2["args"] == ["lint", "p"]
    assert ew.queue_step("studio-abc", 2, spec)["created"] == j2["created"]  # idempotent per key
    # a failed non-required step still goes on: the upload goes to the background uploader
    ew._after_end(ew.Q, ew.update(j2["id"], lambda j: j.update(state="failed") and None))
    up = uw.find("studio-abc:c3")
    assert up and up["state"] == "queued" and up["args"][0] == "publish" and up["meta"]["chain"] == "studio-abc"


def test_a_failed_required_step_a_cancel_or_retry_this_step_only_end_the_chain_there(monkeypatch):
    _no_worker(monkeypatch)
    spec = _spec({"label": "Finish", "args": ["finish", "a"], "required": True}, {"label": "Lint", "args": ["lint", "p"]})
    j = ew.queue_step("c-req", 1, spec)
    ew._after_end(ew.Q, ew.update(j["id"], lambda x: x.update(state="failed") and None))
    assert ew.find("c-req:c2") is None
    j = ew.queue_step("c-can", 1, spec)
    ew._after_end(ew.Q, ew.update(j["id"], lambda x: x.update(state="cancelled") and None))
    assert ew.find("c-can:c2") is None
    j = ew.queue_step("c-only", 1, spec, only=True)
    ew._after_end(ew.Q, ew.update(j["id"], lambda x: x.update(state="done") and None))
    assert ew.find("c-only:c2") is None


def test_a_finished_export_whose_result_was_taken_runs_again_but_an_upload_never(monkeypatch):
    _no_worker(monkeypatch)  # a real worker started the queued "finish a" and set it running over the test's "done"
    spec = _spec({"label": "Finish", "args": ["finish", "a"]})
    j = ew.queue_step("c-re", 1, spec)
    ew.update(j["id"], lambda x: x.update(state="done") and None)
    assert ew.queue_step("c-re", 1, spec)["state"] == "done"  # not taken yet: a Studio re-attaching gets the result
    ew.ack(j["id"])
    assert ew.queue_step("c-re", 1, spec)["state"] == "queued"  # taken: a new run (finish --resume keeps what is valid)
    u = uw.enqueue("c-re:c2", ["publish", "x"])
    uw._update(u["id"], lambda x: x.update(state="done", acked=True) and None)
    assert uw.enqueue("c-re:c2", ["publish", "x"])["state"] == "done"


def test_crash_resumes_a_few_times_then_fails_and_history_is_kept():
    j = ew.queue_step("c-crash", 1, _spec({"label": "Finish", "args": ["finish", "a"]}))

    class R:
        id, code, tail, cancelled, url, t0 = j["id"], -9, "", False, "", time.time()
    for n in range(ew.MAX_CRASHES):
        out = ew.Q._finish(R)
        assert out["state"] == "queued" and "resuming" in out["error"]
    out = ew.Q._finish(R)
    assert out["state"] == "failed" and "killed" in out["error"]
    assert len(out["history"]) == ew.MAX_CRASHES + 1 and out["history"][-1]["outcome"] == "crash"


def test_low_priority_and_limits_reach_the_worker_settings():
    jobs = live_mod.Jobs()
    jobs.detach_exports = True
    jobs.set_low_priority(True)
    assert ew.settings()["nice"] == live_mod.LOW_NICE
    jobs.set_low_priority(False)
    assert ew.settings()["nice"] == 0
    jobs.lanes.configure("export", limit=3)
    jobs.sync_upload_limit()
    assert ew.settings()["limit"] == 3


def test_a_detached_export_does_not_block_quit_and_is_labelled(monkeypatch):
    jobs = live_mod.Jobs()
    job = {"id": "studio-x", "status": "running", "title": "Export", "spec": {"steps": [{"label": "F", "args": ["finish", "a"]}]},
           "steps": 1, "step": 1, "export": {"projectName": "p"}, "detached": {"worker": "ex-1", "kind": "export"},
           "worker": {"id": "ex-1", "state": "queued", "position": 1}}
    jobs.jobs[job["id"]] = job
    b = jobs.brief(job)
    assert b["background"] and b["blocksQuit"] is False and b["workerKind"] == "export"
    assert b["step"] == "Queued — #1 in the background exporter"
    assert jobs.blocking() == []


# ------------------------------------------------------------------ integration: a real finish, killed parents
def _take(tmp_path, secs=14):
    proj = tmp_path / "proj"
    (proj / "recordings").mkdir(parents=True)
    (proj / "video.yaml").write_text("title: T\nslides: []\n")
    take = proj / "recordings" / "take-20261223-120000.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=s=960x540:r=30:d={secs}", "-f", "lavfi",
                    "-i", f"sine=f=220:d={secs}", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", "-shortest", str(take)],
                   check=True)
    take.with_name(take.stem + ".beats.json").write_text(json.dumps(
        {"version": 2, "duration": secs, "events": [{"t": 0, "beat": 1}], "project": str(proj), "stageProject": str(proj),
         "source": "tab", "width": 960, "height": 540}))
    lint = tmp_path / "kit"
    shutil.copytree(ROOT / "examples" / "science-kit", lint)
    return proj, take, lint


def _steps(proj, take, out, lint):
    return [{"label": "Finish → MP4", "required": True,
             "args": ["finish", str(take), "--crf", "30", "--project", str(proj), "--profile", "none", "--voice", "off",
                      "--music", "off", "-o", str(out)]},
            {"label": "Lint deck", "args": ["lint", str(lint)]}]


PARENT = textwrap.dedent("""
    import sys, time, json
    from pathlib import Path
    from khordegir.live import Jobs
    steps = json.loads(sys.argv[1])
    jobs = Jobs()
    assert jobs.detach_exports
    jid = jobs.start_chain(steps, Path.cwd(), {"export": {"outName": "out.mp4", "out": sys.argv[2], "projectName": "proj"}},
                           title="Export proj")
    print("JOB", jid, flush=True)
    while True:  # a Studio that just watches: mirror the worker's numbers
        j = jobs.get(jid)
        print("STATE", json.dumps({"status": j["status"], "worker": j.get("worker"), "pct": (j.get("progress") or {}).get("pct")}), flush=True)
        time.sleep(0.3)
""")


def _parent(tmp_path, steps, out):
    script = tmp_path / "parent.py"
    script.write_text(PARENT)
    env = dict(os.environ, KHORDEGIR_EXPORT_WORKER="1", KHORDEGIR_NO_VENV="1", PYTHONPATH=str(ROOT))
    p = subprocess.Popen([sys.executable, str(script), json.dumps(steps), str(out)], cwd=str(ROOT), env=env,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True)
    first = p.stdout.readline()
    assert first.startswith("JOB "), first + (p.stdout.read(4000) if p.poll() is not None else "")
    lines = []
    threading.Thread(target=lambda: [lines.append(x) for x in p.stdout], daemon=True).start()
    return p, first.split()[1].strip(), lines


def _probe_ok(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(p)],
                       capture_output=True, text=True)
    return r.returncode == 0 and float(r.stdout.strip() or 0) > 5


@posix
@needs_ff
def test_killing_the_studio_mid_export_does_not_stop_it_and_a_new_studio_reattaches(tmp_path, monkeypatch):
    proj, take, lint = _take(tmp_path)
    out = tmp_path / "out.mp4"
    steps = _steps(proj, take, out, lint)
    p, cid, lines = _parent(tmp_path, steps, out)
    wid = ew.job_id(f"{cid}:c1")
    try:
        # the encode is running in the worker (real progress), not in the parent
        assert _until(lambda: (ew.get(wid) or {}).get("state") == "running" and (ew.get(wid) or {}).get("progress"), 90), \
            "".join(lines[-20:]) + (ew.read_log(wid)[0] if ew.get(wid) else "")
        run_pid = ew.get(wid)["pid"]
        assert run_pid and bg.alive(run_pid)
        assert os.getsid(run_pid) != os.getsid(p.pid)  # its own session: the Studio's death cannot take it along
    finally:
        os.killpg(p.pid, signal.SIGKILL)  # the Studio dies (crash / closed / killed by an update)
        p.wait(10)
    assert _until(lambda: (ew.get(wid) or {}).get("state") in ew.ENDED, 240), ew.read_log(wid)[0]
    j = ew.get(wid)
    assert j["state"] == "done", ew.read_log(wid)[0]
    assert _probe_ok(out) and not list(out.parent.glob(".*part*"))
    assert not j.get("acked")  # nobody took the result yet
    # the chain went on without any Studio: the worker queued (and ran) step 2 itself
    w2 = ew.job_id(f"{cid}:c2")
    assert _until(lambda: (ew.get(w2) or {}).get("state") in ew.ENDED, 60), ew.read_log(w2)[0]
    assert ew.get(w2)["state"] == "done", ew.read_log(w2)[0]
    mtime = out.stat().st_mtime
    # a new Studio re-attaches: its chain ends done, nothing is encoded again
    monkeypatch.setenv("KHORDEGIR_EXPORT_WORKER", "1")
    jobs = live_mod.Jobs()
    assert cid in jobs.reattach_workers()
    assert _until(lambda: (jobs.get(cid) or {}).get("status") in ("done", "failed"), 60)
    cj = jobs.get(cid)
    assert cj["status"] == "done", cj["output"][-3000:]
    assert [c["status"] for c in cj["chain"]] == ["done", "done"]
    assert ew.get(wid)["acked"] and ew.get(w2)["acked"]
    assert out.stat().st_mtime == mtime
    assert "Encode the MP4" in cj["output"]  # the worker's log was mirrored into the job panel


@posix
@needs_ff
def test_killing_the_worker_mid_export_resumes_the_step(tmp_path):
    proj, take, lint = _take(tmp_path, secs=40)
    out = tmp_path / "out.mp4"
    spec = {"steps": _steps(proj, take, out, lint)[:1], "cwd": str(ROOT), "title": "Export", "extra": {"export": {}}}
    j = ew.queue_step("studio-kill-worker", 1, spec)
    wid = j["id"]
    assert _until(lambda: (ew.get(wid) or {}).get("state") == "running" and (ew.get(wid) or {}).get("pid"), 60)
    w = ew.worker_info()
    assert w.get("alive")
    os.kill(int(w["pid"]), signal.SIGKILL)  # the worker dies (OOM, reboot …); its run has its own process group
    assert _until(lambda: not ew.worker_info().get("alive"), 10)
    ew.ensure_worker(wait=5)  # the next Studio start / `export-worker ensure`
    assert _until(lambda: (ew.get(wid) or {}).get("state") in ew.ENDED, 240), ew.read_log(wid)[0]
    assert ew.get(wid)["state"] == "done", ew.read_log(wid)[0]
    log, wlog = ew.read_log(wid)[0], (ew.queue_dir() / "worker.log").read_text()
    # the next worker stopped the orphaned run (its own process group) and ran the step again: finish --resume
    assert "resumed after the previous worker stopped" in wlog, wlog + log
    assert "— run 2 ·" in log, log
    assert _probe_ok(out)


@posix
def test_cancel_stops_a_running_export_and_retry_queues_it_again(tmp_path):
    spec = {"steps": [{"label": "Sleep", "args": ["lint", str(tmp_path / "none")]}], "cwd": str(ROOT), "title": "x", "extra": {"export": {}}}
    j = ew.queue_step("studio-cancel", 1, spec)
    ew.cancel(j["id"])
    assert ew.get(j["id"])["state"] == "cancelled"
    assert ew.retry(j["id"])["state"] == "queued"
    ew.ensure_worker()
    assert _until(lambda: (ew.get(j["id"]) or {}).get("state") in ew.ENDED, 60)
    assert ew.get(j["id"])["state"] == "failed"  # lint of a missing project: a real error, no retry loop
    assert ew.get(j["id"])["history"][-1]["outcome"] == "fatal"
