"""✕ Remove in the job lists: any job leaves the list; a queued / running one is cancelled first; no Start over in the Jobs list."""
from __future__ import annotations

from pathlib import Path

from tests.test_export_queue import Jobs, _chain, _fake, _started, _until, posix

UI = Path(__file__).resolve().parents[1] / "khordegir" / "live_ui"


@posix
def test_remove_a_running_a_queued_and_a_finished_job(tmp_path, monkeypatch):
    log = _fake(tmp_path, monkeypatch)
    jobs = Jobs()
    a = _chain(jobs, tmp_path, "a", project="A")
    assert _until(lambda: _started(log) == ["a"])
    b = _chain(jobs, tmp_path, "b", project="B")  # waits in the export queue behind a
    assert _until(lambda: jobs.brief(jobs.get(b))["queued"])
    ids = lambda: [j["id"] for j in jobs.queue()["jobs"]]  # noqa: E731
    jobs.queue_action({"action": "remove", "id": b, "wait": 5})  # queued: cancelled, never starts, gone
    assert b not in ids() and jobs.get(b)["cancelled"]
    jobs.queue_action({"action": "remove", "id": a, "wait": 8})  # running: stopped, gone
    assert a not in ids() and jobs.get(a)["cancelled"]
    assert _until(lambda: jobs.get(a)["status"] != "running", 10)
    assert "b" not in _started(log)
    c = _chain(jobs, tmp_path, "c", secs=0, project="C")  # finished: just leaves the list
    assert _until(lambda: jobs.get(c)["status"] == "done", 15)
    jobs.queue_action({"action": "remove", "id": c})
    assert c not in ids()


def test_the_jobs_list_offers_remove_and_no_start_over():
    js = (UI / "jobs.js").read_text(encoding="utf-8")
    assert '"Start over"' not in js and '"✕ Remove"' in js and 'action: "remove"' in js
    w = (UI / "job-windows.js").read_text(encoding="utf-8")
    assert 'actions.push("remove")' in w
    p = (UI / "job-panel.js").read_text(encoding="utf-8")
    assert 'mode === "restart" && !confirm(' in p  # Start over in the job panel asks first


@posix
def test_remove_an_unfinished_job_of_an_earlier_session(tmp_path, monkeypatch):
    """A job stopped in an earlier Studio session is listed under "Unfinished jobs"; ✕ Remove forgets it for good."""
    log = _fake(tmp_path, monkeypatch)
    jobs = Jobs()
    a = _chain(jobs, tmp_path, "a", project="A")
    assert _until(lambda: _started(log) == ["a"])
    jobs.stop(a, 8)
    assert _until(lambda: jobs.get(a)["status"] != "running", 10)
    later = Jobs()  # the Studio restarted: the job is only on disk now
    assert a in [j["id"] for j in later.unfinished()]
    later.queue_action({"action": "remove", "id": a})
    assert a not in [j["id"] for j in later.unfinished()]
    assert a not in [j["id"] for j in Jobs().unfinished()]  # and stays gone after another restart


def test_the_job_panel_offers_remove_for_unfinished_failed_and_paused_jobs():
    p = (UI / "job-panel.js").read_text(encoding="utf-8")
    assert p.count('data-mode="remove"') >= 3 and 'mode === "remove"' in p and 'action: "remove"' in p
