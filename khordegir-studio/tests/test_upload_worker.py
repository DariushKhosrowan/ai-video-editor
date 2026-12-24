"""The background uploader (khordegir/upload_worker.py): YouTube uploads that survive closing, restarting or updating
the Studio — and the restart / update guard for exports (live.py busy_info / defer_until_idle, live_publish._guarded).

The integration tests run a REAL `khordegir publish` in other processes against a local fake of YouTube's resumable
upload protocol (fake_youtube.py): the Studio-like parent is SIGKILLed mid-upload and the upload still completes
(byte-identical, one upload session); the worker itself is killed mid-upload and the next one resumes from the byte
YouTube confirmed; a new Studio re-attaches and its export chain ends done."""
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

from khordegir import upload_worker as uw
from khordegir import live as live_mod
from khordegir import live_publish as lp

from fake_youtube import FakeYouTube

ROOT = Path(__file__).resolve().parents[1]
posix = pytest.mark.skipif(os.name != "posix", reason="process groups / SIGKILL are tested on POSIX")


def _until(fn, secs=30.0, step=0.05):
    end = time.time() + secs
    while time.time() < end:
        if fn():
            return True
        time.sleep(step)
    return bool(fn())


@pytest.fixture(autouse=True)
def _no_proxy(monkeypatch):
    monkeypatch.setenv("NO_PROXY", "127.0.0.1,localhost")
    monkeypatch.setenv("no_proxy", "127.0.0.1,localhost")
    monkeypatch.setenv("KHORDEGIR_UPLOAD_WORKER_IDLE", "3")
    yield
    w = uw.worker_info()  # never leave a detached worker behind
    if w.get("alive") and w.get("pid"):
        try:
            os.killpg(int(w["pid"]), signal.SIGKILL) if os.name == "posix" else os.kill(int(w["pid"]), 9)
        except OSError:
            pass


# ------------------------------------------------------------------ the queue (unit)
def test_enqueue_is_idempotent_per_key_and_redacts_the_session(tmp_path):
    a = uw.enqueue("chain-1:c2", ["publish", str(tmp_path), "--video", "x.mp4"], title="Ep 1")
    assert a["state"] == "queued" and a["id"] == uw.job_id("chain-1:c2")
    assert uw.enqueue("chain-1:c2", ["publish", "other"])["created"] == a["created"]  # queued: re-attach, not a new job
    assert uw.position(a["id"]) == 1
    uw._update(a["id"], lambda j: j.update(session={"uri": "https://secret/upload?id=1", "offset": 42, "size": 100}) and None)
    pub = uw.public(uw.get(a["id"]))
    assert pub["session"] == {"offset": 42, "size": 100, "has_uri": True}
    assert "secret" not in json.dumps(pub) and "env" not in pub
    assert oct(uw._job_path(a["id"]).stat().st_mode & 0o777) == "0o600"  # the job file holds the session URI
    # done: returned as it is (the result), started again only with fresh
    uw._update(a["id"], lambda j: j.update(state="done", result={"url": "https://youtu.be/v"}) and None)
    assert uw.enqueue("chain-1:c2", ["publish"])["state"] == "done"
    assert uw.enqueue("chain-1:c2", ["publish"], fresh=True)["state"] == "queued"


def test_cancel_retry_dismiss(tmp_path):
    j = uw.enqueue("k", ["publish", str(tmp_path)])
    assert uw.cancel(j["id"])["state"] == "cancelled"
    assert not uw.dismiss(uw.enqueue("k2", ["publish"])["id"])  # a queued one cannot be dismissed
    # a cancelled / failed one: not re-queued on re-attach (retry_ended=False), re-queued by Retry
    assert uw.enqueue("k", ["publish"], retry_ended=False)["state"] == "cancelled"
    assert uw.retry(j["id"])["state"] == "queued"
    assert not (uw.queue_dir() / "cancel" / j["id"]).exists()
    uw.cancel(j["id"])
    assert uw.dismiss(j["id"]) and uw.get(j["id"]) is None


def test_classify_backoff():
    assert uw.classify(0, "") == "done"
    assert uw.classify(-9, "") == "crash"
    assert uw.classify(1, "publish: upload failed: HTTP 503 backend\n") == "transient"
    assert uw.classify(1, "publish: <urlopen error [Errno 101] Network is unreachable>") == "transient"
    assert uw.classify(1, "publish: pre-flight failed: Length: too long") == "fatal"
    assert uw.classify(1, "publish: this episode is already on YouTube: https://youtu.be/x") == "fatal"
    assert uw.classify(1, "something odd") == "fatal"
    assert [uw._backoff(i) for i in (1, 2, 5, 9)] == [30, 120, 1800, 1800]


def test_code_snapshot_is_by_content_and_skips_big_data(tmp_path):
    src = tmp_path / "khordegir"
    (src / "assets" / "music").mkdir(parents=True)
    (src / "assets" / "music" / "big.mp3").write_bytes(b"\0" * 1000)
    (src / "sub").mkdir()
    (src / "__main__.py").write_text("print('v1')\n")
    (src / "sub" / "x.py").write_text("X = 1\n")
    a = uw.snapshot_code(src)
    assert (a / "khordegir" / "sub" / "x.py").read_text() == "X = 1\n"
    assert not (a / "khordegir" / "assets").exists()
    assert uw.snapshot_code(src) == a  # same content: reused
    (src / "__main__.py").write_text("print('v2')\n")  # a self-update changed the checkout …
    b = uw.snapshot_code(src)
    assert b != a and (a / "khordegir" / "__main__.py").read_text() == "print('v1')\n"  # … the pinned copy is untouched


def test_one_worker_per_user(tmp_path):
    lk = uw.FileLock(uw.queue_dir() / "worker.lock")
    assert lk.acquire(blocking=False)  # "another worker" holds the lock
    try:
        t0 = time.time()
        assert uw.run_worker(idle_exit=0.1) == 0  # exits at once (after the short wait), runs nothing
        assert time.time() - t0 < 5
    finally:
        lk.release()


def test_the_worker_runs_a_job_and_exits_when_idle(tmp_path):
    j = uw.enqueue("k-status", ["upload-worker", "status"], title="harmless")  # a real `python -m khordegir …` run
    out = []
    t = threading.Thread(target=uw.run_worker, kwargs={"idle_exit": 0.5, "poll": 0.05, "log": out.append}, daemon=True)
    t.start()
    assert _until(lambda: (uw.get(j["id"]) or {}).get("state") == "done", 60)
    t.join(20)
    assert not t.is_alive()  # idle → exited, lock released
    assert "upload worker:" in uw.read_log(j["id"])[0]
    assert not uw.worker_info().get("alive")


# ------------------------------------------------------------------ the guard (Studio side)
def test_background_uploads_do_not_block_but_exports_do():
    jobs = live_mod.Jobs()
    up = {"id": "u", "status": "running", "title": "Up", "spec": {"steps": [{"args": ["publish", "x"]}]}, "step": 1, "steps": 1,
          "detached": {"worker": "up-1"}, "worker": {"id": "up-1", "state": "running"}}
    ex = {"id": "e", "status": "running", "title": "Ex", "spec": {"steps": [{"args": ["finish", "x"]}]}, "step": 1, "steps": 1}
    jobs.jobs.update(u=up, e=ex)
    b = jobs.brief(up)
    assert b["background"] and b["blocksQuit"] is False and b["stoppable"]
    assert [j["id"] for j in jobs.blocking()] == ["e"]
    up["worker"] = {"id": "up-1", "state": "queued", "position": 2}
    assert jobs.brief(up)["step"] == "Queued — #2 in the background uploader"


class _App:
    """The parts of LiveApp the restart / update guard uses (busy_info is what is faked)."""

    def __init__(self):
        self.when_idle = {}
        self.busy = True

    def busy_info(self):
        return {"busy": self.busy, "recording": False, "jobs": [{"id": "e"}] if self.busy else [],
                "lines": ["Export ep1: step 1/2 · Encode · 42% · ETA 3:10"] if self.busy else [],
                "reason": "an export is running (Export ep1: step 1/2 · Encode · 42% · ETA 3:10)" if self.busy else ""}

    defer_until_idle = live_mod.LiveApp.defer_until_idle
    cancel_when_idle = live_mod.LiveApp.cancel_when_idle
    when_idle_info = live_mod.LiveApp.when_idle_info


def test_restart_and_update_are_refused_mid_export_or_queued_until_it_ends():
    app, did = _App(), []
    r = lp._guarded(app, {}, "restart", lambda: did.append("restart") or {"ok": True}, "Restarting the Studio")
    assert r["ok"] is False and r["busy"] and r["canDefer"] and "42%" in r["error"] and not did
    r = lp._guarded(app, {"when_idle": True}, "restart", lambda: did.append("restart") or {"ok": True}, "Restarting")
    assert r["deferred"] and app.when_idle_info()[0]["what"] == "restart"
    time.sleep(1.3)
    assert not did  # still exporting
    app.busy = False
    assert _until(lambda: did == ["restart"], 5)
    assert app.when_idle_info() == []
    # cancel a queued one
    app.busy = True
    lp._guarded(app, {"when_idle": True}, "update", lambda: did.append("update"), "Updating")
    assert lp._guarded(app, {"cancel": True}, "update", None, "Updating")["cancelled"]
    app.busy = False
    time.sleep(1.5)
    assert did == ["restart"]
    # nothing runs: goes ahead at once
    assert lp._guarded(app, {}, "restart", lambda: {"ok": True, "restarting": True}, "Restarting")["restarting"]


def test_an_upload_of_channel_publish_blocks_like_an_export(monkeypatch):
    assert lp.publish_brief() == []
    monkeypatch.setitem(lp._STATE, "running", True)
    monkeypatch.setitem(lp._STATE, "stage", "upload")
    monkeypatch.setitem(lp._STATE, "upload", {"pct": 37.5, "eta": 120})
    b = lp.publish_brief()
    assert b and b[0]["blocksQuit"] and b[0]["pct"] == 37.5 and b[0]["eta"] == 120 and b[0]["kind"] == "upload"

    class A:
        jobs = live_mod.Jobs()
        recorder = None
    assert lp.auto_update_busy(A()) == "an export or upload is running"


# ------------------------------------------------------------------ integration: real publish, fake YouTube, kills
def _studio(tmp_path, monkeypatch, fake):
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
           "youtube": {"title": "Background upload test", "description": "Hi", "tags": ["x"]}}
    (ep / "video.yaml").write_text(yaml.safe_dump(doc), encoding="utf-8")
    video = ep / "final.mp4"
    video.write_bytes(os.urandom(12 * 1024 * 1024))  # 3 resumable chunks of 4 MiB
    from khordegir import youtube as yt
    yt._write_private(yt.token_file(), {"access_token": "tok", "refresh_token": "r", "expires_at": 9e12,
                                        "scope": " ".join(yt.SCOPES), "obtained_at": time.time()})
    return st, ep, video


PARENT = textwrap.dedent("""
    import sys, time, json
    from pathlib import Path
    from khordegir.live import Jobs
    ep, video = sys.argv[1], sys.argv[2]
    jobs = Jobs()
    assert jobs.detach_uploads
    steps = [{"label": "Upload + schedule on YouTube", "required": True,
              "args": ["publish", ep, "--video", video, "--no-preflight", "--no-retime", "--no-captions", "--no-wait"]}]
    jid = jobs.start_chain(steps, Path.cwd(), {"export": {"outName": "final.mp4", "out": video, "projectName": "ep1",
                                                          "publish": {"when": "now"}}}, title="Export ep1")
    print("JOB", jid, flush=True)
    while True:  # a Studio that just watches: mirror the worker's numbers
        j = jobs.get(jid)
        print("STATE", json.dumps({"status": j["status"], "worker": j.get("worker"), "pct": (j.get("progress") or {}).get("pct")}), flush=True)
        time.sleep(0.3)
""")


def _parent(tmp_path, ep, video):
    script = tmp_path / "parent.py"
    script.write_text(PARENT)
    env = dict(os.environ, KHORDEGIR_UPLOAD_WORKER="1", PYTHONPATH=str(ROOT))
    p = subprocess.Popen([sys.executable, str(script), str(ep), str(video)], cwd=str(ROOT), env=env,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True)
    first = p.stdout.readline()
    assert first.startswith("JOB "), first + p.stdout.read(4000) if p.poll() is not None else first
    lines = []
    threading.Thread(target=lambda: [lines.append(x) for x in p.stdout], daemon=True).start()
    return p, first.split()[1].strip(), lines


@posix
def test_killing_the_studio_mid_upload_does_not_stop_it_and_a_new_studio_reattaches(tmp_path, monkeypatch):
    fake = FakeYouTube(rate=2.5 * 1024 * 1024)
    try:
        st, ep, video = _studio(tmp_path, monkeypatch, fake)
        parent, chain, lines = _parent(tmp_path, ep, video)
        wid = uw.job_id(f"{chain}:c1")
        # the upload is under way in the worker, and the parent mirrors its numbers
        assert _until(lambda: fake.received() >= 4 * 1024 * 1024, 60), "".join(lines[-20:])
        assert _until(lambda: any('"state": "running"' in x for x in lines), 10)
        w = uw.worker_info()
        assert w["alive"] and w["pid"] != parent.pid
        assert os.getsid(int(w["pid"])) != os.getsid(parent.pid)  # its own session: not in the Studio's process group
        # the "Studio" dies hard (SIGKILL to its whole process group: like a crash, a closed terminal, an update restart)
        os.killpg(parent.pid, signal.SIGKILL)
        parent.wait(10)
        assert fake.received() < video.stat().st_size  # it really was mid-upload
        # … and the upload completes anyway
        assert _until(lambda: (uw.get(wid) or {}).get("state") == "done", 90), uw.read_log(wid)[0][-3000:]
        assert fake.received() == video.stat().st_size
        import hashlib
        assert fake.digest("1") == hashlib.sha256(video.read_bytes()).hexdigest()  # byte-identical
        assert len(fake.sessions) == 1  # one upload session: never uploaded twice
        rec = json.loads((ep / "youtube-upload.json").read_text())
        assert rec["video_id"] == "vid1" and rec["complete"]
        j = uw.get(wid)
        assert j["result"]["url"] == "https://youtu.be/vid1" and j["session"]["offset"] >= 4 * 1024 * 1024
        assert not j["acked"]
        # a new Studio starts: the export chain is picked up again and ends done, the worker job is acknowledged
        jobs = live_mod.Jobs()
        jobs.detach_uploads = True
        assert jobs.reattach_uploads() == [chain]
        assert _until(lambda: jobs.get(chain)["status"] == "done", 30), jobs.get(chain)["output"][-3000:]
        assert "youtu.be/vid1" in jobs.get(chain)["output"]
        assert uw.get(wid)["acked"]
        assert jobs.reattach_uploads() == []  # nothing left to pick up
    finally:
        fake.close()


@posix
def test_killing_the_worker_mid_upload_resumes_from_the_confirmed_byte(tmp_path, monkeypatch):
    fake = FakeYouTube(rate=2.5 * 1024 * 1024)
    try:
        st, ep, video = _studio(tmp_path, monkeypatch, fake)
        args = ["publish", str(ep), "--video", str(video), "--no-preflight", "--no-retime", "--no-captions", "--no-wait"]
        j = uw.enqueue("direct:c1", args, title="ep1", env=uw.job_env(args))
        uw.ensure_worker(wait=10)
        assert _until(lambda: fake.received() >= 4 * 1024 * 1024, 60), uw.read_log(j["id"])[0][-3000:]
        w = uw.worker_info()
        os.killpg(int(w["pid"]), signal.SIGKILL)  # the worker and its publish run die (a crash / a reboot)
        assert _until(lambda: not uw.worker_info().get("alive"), 10)
        got = fake.received()
        assert got < video.stat().st_size and uw.get(j["id"])["state"] == "running"  # left behind as running
        # the next start of anything that ensures the worker (the Studio, `khordegir upload-worker ensure`)
        uw.ensure_worker(wait=10)
        assert _until(lambda: (uw.get(j["id"]) or {}).get("state") == "done", 90), uw.read_log(j["id"])[0][-3000:]
        assert len(fake.sessions) == 1  # the same session, resumed
        starts = [int(c[2].split()[1].split("-")[0]) for c in fake.calls if c[0] == "PUT" and c[2].startswith("bytes ") and "*" not in c[2]]
        assert got in starts[1:] and starts.count(0) == 1  # it went on from the confirmed byte, never from 0 again
        assert any(c[0] == "PUT" and "*/" in c[2] for c in fake.calls)  # asked YouTube how much it has
        assert "resuming the interrupted upload" in uw.read_log(j["id"])[0]
        assert fake.received() == video.stat().st_size
    finally:
        fake.close()


@posix
def test_cancel_stops_a_running_upload_and_retry_continues_it(tmp_path, monkeypatch):
    fake = FakeYouTube(rate=1.5 * 1024 * 1024)
    try:
        st, ep, video = _studio(tmp_path, monkeypatch, fake)
        args = ["publish", str(ep), "--video", str(video), "--no-preflight", "--no-retime", "--no-captions", "--no-wait"]
        j = uw.enqueue("cancel:c1", args, title="ep1", env=uw.job_env(args))
        uw.ensure_worker(wait=10)
        assert _until(lambda: (uw.get(j["id"]) or {}).get("state") == "running" and fake.received() > 0, 60)
        uw.cancel(j["id"])
        assert _until(lambda: uw.get(j["id"])["state"] == "cancelled", 30)
        assert fake.received() < video.stat().st_size
        uw.retry(j["id"])
        uw.ensure_worker(wait=10)
        assert _until(lambda: uw.get(j["id"])["state"] == "done", 90), uw.read_log(j["id"])[0][-3000:]
        assert len(fake.sessions) == 1 and fake.received() == video.stat().st_size
    finally:
        fake.close()
