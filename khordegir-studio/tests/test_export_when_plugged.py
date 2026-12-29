"""Export when plugged in (plugged.py, bg_worker WAITING, live.Jobs): on battery an export waits for the charger.

* the power source: the override, Linux sysfs (trusted first), the desktop app's hint (fresh only), a browser hint
  never overwriting the app's, unknown → never wait;
* the queue: on battery a ``wait_power`` job is ``waiting_power`` (neither active nor ended), on AC it is queued at
  once; idempotent re-enqueue, Start now anyway, Cancel, Pause, release when plugged in;
* a REAL detached worker: the waiting job survives a "restart" (a new queue object reads it from disk, the worker is
  started for it and stays alive while it waits), and it starts by itself when the (fake) charger is connected;
* the Studio: the Jobs window row is ``waiting`` (not active: no inhibitor, no close warning, no "when all jobs
  finish" batch), Start now anyway / Cancel through /live/queue, an in-Studio export waits too, only the first chain
  step waits.
"""
from __future__ import annotations

import os
import signal
import time
from pathlib import Path

import pytest

from khordegir import bg_worker as bg
from khordegir import export_worker as ew
from khordegir import live as live_mod
from khordegir import plugged

posix = pytest.mark.skipif(os.name != "posix", reason="the detached worker is tested on POSIX")


def _until(fn, secs=30.0, step=0.1):
    end = time.time() + secs
    while time.time() < end:
        if fn():
            return True
        time.sleep(step)
    return bool(fn())


def _supply(root: Path, *, battery: str = "Discharging", mains: str | None = "0") -> Path:
    """A fake /sys/class/power_supply: a laptop battery (+ a Mains adapter when ``mains`` is not None)."""
    b = root / "BAT0"
    b.mkdir(parents=True, exist_ok=True)
    (b / "type").write_text("Battery\n")
    (b / "status").write_text(battery + "\n")
    (b / "capacity").write_text("57\n")
    if mains is not None:
        a = root / "AC"
        a.mkdir(exist_ok=True)
        (a / "type").write_text("Mains\n")
        (a / "online").write_text(mains + "\n")
    return root


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    monkeypatch.delenv("KHORDEGIR_POWER", raising=False)
    monkeypatch.setenv("KHORDEGIR_EXPORT_WORKER_IDLE", "1")
    monkeypatch.setenv("KHORDEGIR_POWER_POLL", "0.2")
    yield
    for j in ew.list_jobs():
        if j.get("pid"):
            try:
                os.killpg(int(j["pid"]), signal.SIGKILL)
            except (OSError, TypeError, ValueError):
                pass
    w = ew.worker_info()
    if w.get("alive") and w.get("pid"):
        try:
            os.killpg(int(w["pid"]), signal.SIGKILL)
        except OSError:
            pass


def _no_worker(monkeypatch):
    monkeypatch.setattr(ew.Q, "ensure_worker", lambda *a, **k: {"alive": False})


# ------------------------------------------------------------------ the power source
def test_override_sysfs_and_hints(tmp_path, monkeypatch):
    monkeypatch.setenv("KHORDEGIR_POWER", "battery")
    assert plugged.state()["state"] == "battery" and plugged.on_battery()
    monkeypatch.setenv("KHORDEGIR_POWER", "ac")
    assert not plugged.on_battery()
    monkeypatch.delenv("KHORDEGIR_POWER")
    # Linux sysfs is trusted first, even over a fresh desktop hint that says otherwise
    root = _supply(tmp_path / "ps", mains="0")
    plugged.write_hint(False, "desktop")
    st = plugged.state(root, "linux")
    assert st == {"state": "battery", "source": "sysfs", "battery": 57}
    (root / "AC" / "online").write_text("1\n")
    (root / "BAT0" / "status").write_text("Charging\n")
    assert plugged.state(root, "linux")["state"] == "ac"
    # no battery / supply in sysfs (a VM, or sysfs not readable): the desktop app's hint decides
    empty = tmp_path / "none"
    empty.mkdir()
    plugged.write_hint(True, "desktop", battery=40)
    assert plugged.state(empty, "linux") == {"state": "battery", "source": "desktop", "battery": 40}
    # a browser reading never overwrites a fresh one of the desktop app
    plugged.write_hint(False, "browser")
    assert plugged.state(empty, "linux")["source"] == "desktop"


def test_a_stale_hint_is_ignored_and_unknown_never_waits(tmp_path, monkeypatch):
    empty = tmp_path / "none"
    empty.mkdir()
    plugged.write_hint(True, "desktop")
    h = bg.read_json(plugged.hint_path())
    h["at"] = time.time() - plugged.HINT_MAX_AGE - 5
    bg.atomic_json(plugged.hint_path(), h)
    # no hint, no battery in sysfs: a desktop PC (perf.power_state: no battery = on AC)
    assert plugged.state(empty, "linux")["state"] == "ac"
    monkeypatch.setattr(plugged, "_os_power", lambda ttl=10.0: "unknown")
    assert plugged.state(empty, "darwin")["state"] == "unknown"
    monkeypatch.setenv("KHORDEGIR_POWER", "unknown")
    assert plugged.on_battery() is False  # never hold an export back on a guess


# ------------------------------------------------------------------ the queue
def test_on_battery_it_waits_on_ac_it_is_queued(monkeypatch):
    _no_worker(monkeypatch)
    monkeypatch.setenv("KHORDEGIR_POWER", "battery")
    j = ew.enqueue("wp:c1", ["jobs"], title="T", wait_power=True)
    assert j["state"] == ew.WAITING == "waiting_power" and j["waiting_since"] and j["when_plugged"]
    assert ew.WAITING not in bg.ACTIVE and ew.WAITING not in bg.ENDED
    assert "waiting for the charger" in ew.read_log(j["id"])[0]
    assert ew.enqueue("wp:c1", ["jobs"], wait_power=True)["created"] == j["created"]  # re-attach: still waiting
    assert ew.position(j["id"]) == 0  # not in the queue's running order yet
    # a normal export on battery is not held back
    assert ew.enqueue("normal:c1", ["jobs"])["state"] == "queued"
    monkeypatch.setenv("KHORDEGIR_POWER", "ac")
    assert ew.enqueue("ac:c1", ["jobs"], wait_power=True)["state"] == "queued"


def test_start_now_cancel_pause_and_release(monkeypatch):
    _no_worker(monkeypatch)
    monkeypatch.setenv("KHORDEGIR_POWER", "battery")
    a = ew.enqueue("a:c1", ["jobs"], wait_power=True)
    b = ew.enqueue("b:c1", ["jobs"], wait_power=True)
    c = ew.enqueue("c:c1", ["jobs"], wait_power=True)
    d = ew.enqueue("d:c1", ["jobs"], wait_power=True)
    s = ew.start_now(a["id"])
    assert s["state"] == "queued" and "started now anyway" in ew.read_log(a["id"])[0]
    assert ew.cancel(b["id"])["state"] == "cancelled"
    p = ew.pause(c["id"])
    assert p["state"] == "paused"
    assert ew.resume(c["id"])["state"] == "queued"
    assert [j["id"] for j in ew.waiting()] == [d["id"]]
    assert ew.release_waiting() == [d["id"]]
    assert ew.get(d["id"])["state"] == "queued" and "plugged in" in ew.read_log(d["id"])[0]
    assert ew.release_waiting() == []
    assert ew.Q.prune_snapshots(keep_days=0) >= 0  # a waiting job's code snapshot is kept (see below)


def test_a_waiting_jobs_code_snapshot_is_never_pruned(monkeypatch):
    _no_worker(monkeypatch)
    monkeypatch.setenv("KHORDEGIR_POWER", "battery")
    j = ew.enqueue("snap:c1", ["jobs"], wait_power=True)
    old = time.time() - 10 * 86400
    os.utime(j["code_dir"], (old, old))
    ew.Q.prune_snapshots(keep_days=0)
    assert Path(j["code_dir"]).is_dir()


def test_the_cli_start_now_and_status(monkeypatch, capsys):
    _no_worker(monkeypatch)
    monkeypatch.setenv("KHORDEGIR_POWER", "battery")
    j = ew.enqueue("cli:c1", ["jobs"], title="CLI", wait_power=True)
    assert ew.cli(type("A", (), {"action": "status", "json": False})()) == 0
    assert "waiting for the charger" in capsys.readouterr().out
    assert ew.cli(type("A", (), {"action": "start-now", "id": j["id"]})()) == 0
    assert ew.get(j["id"])["state"] == "queued"


# ------------------------------------------------------------------ a real detached worker: restart + auto-start
@posix
def test_waiting_survives_a_restart_and_starts_by_itself_when_plugged_in(tmp_path, monkeypatch):
    root = _supply(tmp_path / "ps", mains="0")
    monkeypatch.setenv("KHORDEGIR_POWER_SUPPLY_DIR", str(root))
    # the Studio that queued it is gone before any worker started (enqueue never starts one by itself)
    j = ew.enqueue("restart:c1", ["jobs"], title="Export when plugged in", wait_power=True)
    assert j["state"] == ew.WAITING and not ew.worker_info().get("alive")
    # "the app restarts": a new queue object (another process would be the same) reads the job from disk
    q2 = bg.BgQueue("export-queue", "ex-", "export-worker", "export", power=plugged.on_battery)
    assert q2.get(j["id"])["state"] == ew.WAITING
    w = q2.ensure_worker(wait=10)
    assert w.get("alive"), w
    # on battery the worker keeps it waiting — and stays alive well past its idle exit (1 s) for it
    time.sleep(2.5)
    assert q2.get(j["id"])["state"] == ew.WAITING
    assert q2.worker_info().get("alive")
    # the charger is connected: it starts by itself and finishes
    (root / "AC" / "online").write_text("1\n")
    (root / "BAT0" / "status").write_text("Charging\n")
    assert _until(lambda: (q2.get(j["id"]) or {}).get("state") == "done", 60), q2.get(j["id"])
    log = q2.read_log(j["id"])[0]
    assert "plugged in — starting" in log
    # nothing waits any more: the worker exits by itself
    assert _until(lambda: not q2.worker_info().get("alive"), 20)


# ------------------------------------------------------------------ the Studio
def test_jobs_window_row_is_waiting_not_active_and_start_now_cancel(monkeypatch):
    _no_worker(monkeypatch)
    monkeypatch.setenv("KHORDEGIR_POWER", "battery")
    spec = {"steps": [{"label": "Finish → MP4", "args": ["finish", "a"], "required": True}], "cwd": ".", "extra": {}, "title": "Export"}
    wj = ew.queue_step("studio-wp", 1, spec, wait_power=True)
    assert wj["state"] == ew.WAITING
    jobs = live_mod.Jobs()
    job = {"id": "studio-wp", "status": "running", "title": "Export", "spec": spec, "steps": 1, "step": 1,
           "export": {"projectName": "p", "whenPlugged": True}, "detached": {"worker": wj["id"], "kind": "export"},
           "worker": {"id": wj["id"], "state": ew.WAITING, "position": 0}, "chain": [{"label": "Finish → MP4", "status": "pending"}]}
    jobs.jobs[job["id"]] = job
    b = jobs.brief(job)
    assert b["waitingPower"] and b["step"] == live_mod.WAITING_POWER_STEP and b["blocksQuit"] is False
    v = jobs.window_view()
    row = next(r for r in v["jobs"] if r["id"] == "studio-wp")
    assert row["state"] == "waiting" and row["waitingSince"]
    assert v["counts"]["waiting"] == 1 and v["active"] == 0  # no inhibitor, no close warning
    assert v["power"]["state"] == "battery"
    assert jobs.blocking() == []
    jobs.queue_action({"action": "start-now", "id": "studio-wp"})
    assert ew.get(wj["id"])["state"] == "queued"
    with pytest.raises(ValueError):
        jobs.queue_action({"action": "start-now", "id": "studio-wp"})  # not waiting any more
    # a worker job no chain follows: Start now anyway / Cancel through /live/bg
    o = ew.enqueue("orphan:c1", ["jobs"], wait_power=True)
    v = jobs.window_view()
    row = next(r for r in v["jobs"] if r["id"] == o["id"])
    assert row["state"] == "waiting" and row["step"] == live_mod.WAITING_POWER_STEP
    jobs.bg_action({"queue": "export", "action": "cancel", "id": o["id"]})
    assert ew.get(o["id"])["state"] == "cancelled"
    o2 = ew.enqueue("orphan2:c1", ["jobs"], wait_power=True)
    jobs.bg_action({"queue": "export", "action": "start-now", "id": o2["id"]})
    assert ew.get(o2["id"])["state"] == "queued"


def test_power_changed_starts_waiting_exports(monkeypatch):
    _no_worker(monkeypatch)
    monkeypatch.setenv("KHORDEGIR_POWER", "battery")
    j = ew.enqueue("pc:c1", ["jobs"], wait_power=True)
    jobs = live_mod.Jobs()
    assert jobs.power_changed(True) == []
    assert jobs.power_changed(False) == [j["id"]]
    assert ew.get(j["id"])["state"] == "queued"


def test_only_the_first_chain_step_waits():
    job = {"export": {"whenPlugged": True}}
    assert live_mod.Jobs._wants_power(job, 1) and not live_mod.Jobs._wants_power(job, 2)
    assert not live_mod.Jobs._wants_power({"export": {}}, 1)
    # the next step the worker queues itself never waits either (it was started on AC power)
    spec = {"steps": [{"label": "F", "args": ["jobs"], "required": True}, {"label": "L", "args": ["jobs"]}]}
    os.environ["KHORDEGIR_POWER"] = "battery"
    try:
        orig = ew.Q.ensure_worker
        ew.Q.ensure_worker = lambda *a, **k: {"alive": False}
        try:
            j1 = ew.queue_step("studio-two", 1, spec, wait_power=True)
            assert j1["state"] == ew.WAITING
            ew._after_end(ew.Q, ew.update(j1["id"], lambda j: j.update(state="done") and None))
            assert ew.find("studio-two:c2")["state"] == "queued"
        finally:
            ew.Q.ensure_worker = orig
    finally:
        os.environ.pop("KHORDEGIR_POWER", None)


def test_an_in_studio_export_waits_too_and_start_now_runs_it(monkeypatch):
    # KHORDEGIR_EXPORT_WORKER=0 (conftest): the export runs inside the Studio; it waits there for the charger
    monkeypatch.setenv("KHORDEGIR_POWER", "battery")
    jobs = live_mod.Jobs()
    assert not jobs.detach_exports
    root = Path(live_mod.PKG_DIR).parent
    jid = jobs.start_chain([{"label": "Finish → MP4", "args": ["jobs"], "required": True}], root,
                           {"export": {"outName": "o.mp4", "out": "", "projectName": "p", "whenPlugged": True}}, title="Export p")
    assert _until(lambda: jobs.brief(jobs.get(jid)).get("waitingPower"), 10)
    row = next(r for r in jobs.window_view()["jobs"] if r["id"] == jid)
    assert row["state"] == "waiting"
    time.sleep(0.6)
    assert jobs.get(jid)["status"] == "running" and jobs.get(jid)["chain"][0]["status"] == "pending"
    jobs.queue_action({"action": "start-now", "id": jid})
    assert _until(lambda: jobs.get(jid)["status"] == "done", 60), jobs.get(jid)["output"][-2000:]
    assert "started now anyway" in jobs.get(jid)["output"]


def test_an_in_studio_export_starts_when_plugged_in_and_cancel_while_waiting(monkeypatch):
    monkeypatch.setenv("KHORDEGIR_POWER", "battery")
    jobs = live_mod.Jobs()
    root = Path(live_mod.PKG_DIR).parent
    a = jobs.start_chain([{"label": "Finish A", "args": ["jobs"], "required": True}], root,
                         {"export": {"outName": "a.mp4", "out": "", "whenPlugged": True}}, title="A")
    b = jobs.start_chain([{"label": "Finish B", "args": ["jobs", "--all"], "required": True}], root,
                         {"export": {"outName": "b.mp4", "out": "", "whenPlugged": True}}, title="B")
    assert _until(lambda: jobs.get(a).get("waitingPower") and jobs.get(b).get("waitingPower"), 10)
    jobs.queue_action({"action": "cancel", "id": b})
    assert _until(lambda: jobs.get(b)["status"] == "failed", 10) and jobs.get(b).get("cancelled")
    monkeypatch.setenv("KHORDEGIR_POWER", "ac")
    assert _until(lambda: jobs.get(a)["status"] == "done", 60), jobs.get(a)["output"][-2000:]
    assert "plugged in — starting" in jobs.get(a)["output"]
