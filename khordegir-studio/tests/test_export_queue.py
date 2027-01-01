"""Several exports / uploads at once, from any project: the export and YouTube-upload queues (order, reorder, Start now,
parallel switches kept in the prefs), per-project isolation (own job ids, one writer per output file, opening another
project never stops a job), the YouTube sign-in refreshed once when several uploads need it, the quit guard counting
queued jobs, and the Studio staying usable (job windows, Jobs & queue) while they run.
"""
import json
import os
import shutil
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

import pytest

from khordegir import live as live_mod
from khordegir.live import Jobs, Lanes, LiveApp, lane_of
from khordegir.project import PKG_DIR

ROOT = Path(__file__).resolve().parents[1]
LIVE_UI = PKG_DIR / "live_ui"
EXAMPLE = ROOT / "examples" / "science-kit"
_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
needs_browser = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
posix = pytest.mark.skipif(os.name != "posix", reason="POSIX shell stand-in for khordegir commands")


def _until(fn, timeout=10.0):
    end = time.time() + timeout
    while True:
        try:
            if fn():
                return True
        except (KeyError, TypeError, AttributeError, IndexError):
            pass
        if time.time() > end:
            return False
        time.sleep(0.03)


def _req(url, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST" if data else "GET")
    try:
        r = _NOPROXY.open(req, timeout=30)
        return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


# ------------------------------------------------------------------ the lanes
def test_lane_of():
    assert lane_of(["finish", "x"]) == "export" and lane_of(["render", "p"]) == "export"
    assert lane_of(["publish", "x"]) == "upload"
    assert lane_of(["lint", "p"]) == "" and lane_of([]) == ""


def _acquire_in_thread(lanes, lane, jid, order, hold, cancelled=lambda: False):
    def run():
        if lanes.acquire(lane, jid, cancelled):
            order.append(jid)
            hold.wait(10)
            lanes.release(lane, jid)
        else:
            order.append("x-" + jid)
    t = threading.Thread(target=run, daemon=True)
    t.start()
    return t


def test_queue_order_reorder_start_now_parallel_cancel():
    lanes = Lanes()
    order, gates = [], {k: threading.Event() for k in "abcde"}
    _acquire_in_thread(lanes, "export", "a", order, gates["a"])
    assert _until(lambda: order == ["a"])
    for k in "bcd":  # queued in this order
        _acquire_in_thread(lanes, "export", k, order, gates[k])
        assert _until(lambda k=k: lanes.position("export", k) > 0)
    assert [lanes.position("export", k) for k in "bcd"] == [1, 2, 3]
    assert lanes.move("d", 1)  # reorder: d next
    assert [lanes.position("export", k) for k in "dbc"] == [1, 2, 3]
    gates["a"].set()
    assert _until(lambda: order == ["a", "d"])  # one at a time: d took the slot, b and c still wait
    time.sleep(0.3)
    assert order == ["a", "d"]
    lanes.start_now("c")  # Start now: past the limit, in parallel with d
    assert _until(lambda: order == ["a", "d", "c"])
    # an upload never waits for an export
    up = []
    _acquire_in_thread(lanes, "upload", "u1", up, threading.Event())
    assert _until(lambda: up == ["u1"])
    # Cancel while queued
    stop = {"e": False}
    _acquire_in_thread(lanes, "export", "e", order, gates["e"], cancelled=lambda: stop["e"])
    assert _until(lambda: lanes.position("export", "e") == 2)
    stop["e"] = True
    assert _until(lambda: "x-e" in order)
    assert lanes.position("export", "e") == 0
    # Exports in parallel: everything waiting starts at once
    lanes.configure("export", parallel=True)
    assert _until(lambda: "b" in order)
    with pytest.raises(ValueError):
        lanes.configure("nope", parallel=True)
    for g in gates.values():
        g.set()


# ------------------------------------------------------------------ chain jobs in the queues
def _fake(tmp_path, monkeypatch):
    """`python -m khordegir …` stand-in: logs start/end, sleeps the seconds given as a `sleep-N` argument."""
    log = tmp_path / "runs.log"
    sh = tmp_path / "fake-python.sh"
    sh.write_text("#!/bin/sh\ns=0; name=\nfor a; do case $a in sleep-*) s=${a#sleep-};; name-*) name=${a#name-};; esac; done\n"
                  f"echo start $name >> '{log}'\nsleep $s\necho end $name >> '{log}'\n")
    sh.chmod(0o755)
    monkeypatch.setattr(live_mod.sys, "executable", str(sh))
    return log


def _chain(jobs, tmp_path, name, cmd="finish", secs=30, out=None, project="A"):
    steps = [{"label": f"{cmd} {name}", "args": [cmd, f"name-{name}", f"sleep-{secs}"], "required": True}]
    extra = {"export": {"out": str(out or tmp_path / f"{name}.mp4"), "outName": f"{name}.mp4", "projectName": project}}
    return jobs.start_chain(steps, tmp_path, extra, title=f"Finish {name}")


def _started(log):
    return [ln.split()[1] for ln in log.read_text().splitlines() if ln.startswith("start")] if log.is_file() else []


@posix
def test_exports_queue_one_at_a_time_and_start_now_runs_in_parallel(tmp_path, monkeypatch):
    log = _fake(tmp_path, monkeypatch)
    jobs = Jobs()
    a = _chain(jobs, tmp_path, "a", project="A")
    assert _until(lambda: _started(log) == ["a"])
    b = _chain(jobs, tmp_path, "b", project="B")
    c = _chain(jobs, tmp_path, "c", project="B")
    assert len({a, b, c}) == 3  # own ids
    assert _until(lambda: jobs.brief(jobs.get(c))["position"] == 2)
    bb = jobs.brief(jobs.get(b))
    assert bb["queued"] and bb["lane"] == "export" and bb["position"] == 1 and bb["step"] == "Queued — #1 for the export queue"
    assert bb["project"] == "B" and bb["stoppable"]
    # the quit guard counts queued jobs too
    assert {j["id"] for j in jobs.running()} == {a, b, c}
    # reorder: c before b
    jobs.queue_action({"action": "move", "id": c, "to": 1})
    assert jobs.brief(jobs.get(c))["position"] == 1
    jobs.queue_action({"action": "now", "id": b})  # Start now: b runs beside a
    assert _until(lambda: _started(log) == ["a", "b"])
    q = jobs.queue()
    assert [j["id"] for j in q["jobs"][:3]][-1] == c and q["lanes"]["export"]["waiting"] == [c]
    # cancel the queued one: it never starts, stays resumable
    jobs.queue_action({"action": "cancel", "id": c, "wait": 5})
    assert jobs.get(c)["status"] == "failed" and jobs.get(c)["cancelled"]
    assert "c" not in _started(log)
    for j in (a, b):
        jobs.stop(j, wait=8)
    row = [j for j in jobs.queue()["jobs"] if j["id"] == c][0]
    assert row["cancelled"] and row["status"] == "failed"
    jobs.queue_action({"action": "dismiss", "id": c})
    assert c not in [j["id"] for j in jobs.queue()["jobs"]]


@posix
def test_the_next_export_starts_by_itself_and_uploads_have_their_own_queue(tmp_path, monkeypatch):
    log = _fake(tmp_path, monkeypatch)
    jobs = Jobs()
    a = _chain(jobs, tmp_path, "a", secs=1)
    b = _chain(jobs, tmp_path, "b", secs=0)
    u1 = _chain(jobs, tmp_path, "u1", cmd="publish", secs=30)
    u2 = _chain(jobs, tmp_path, "u2", cmd="publish", secs=0)
    assert _until(lambda: "u1" in _started(log) and "a" in _started(log))  # an upload runs beside an export
    assert jobs.brief(jobs.get(u2))["queued"] and jobs.brief(jobs.get(u2))["lane"] == "upload"
    assert jobs.get(u1).get("nice") == live_mod.LOW_NICE  # uploads run at a low CPU priority
    assert _until(lambda: jobs.get(b)["status"] == "done", 10)  # b started by itself after a
    assert _started(log).index("b") > _started(log).index("a")
    jobs.queue_action({"action": "parallel", "lane": "upload", "on": True})  # Upload simultaneously
    assert _until(lambda: jobs.get(u2)["status"] == "done", 10)
    assert jobs.get(u1)["status"] == "running"
    jobs.stop(u1, wait=8)


@posix
def test_one_writer_per_output_file(tmp_path, monkeypatch):
    _fake(tmp_path, monkeypatch)
    jobs = Jobs()
    out = tmp_path / "same.mp4"
    a = _chain(jobs, tmp_path, "a", out=out)
    with pytest.raises(ValueError, match="being written by another running job"):
        _chain(jobs, tmp_path, "b", out=out)
    assert _chain(jobs, tmp_path, "a", out=out) == a  # the same job again: the same id, never twice
    jobs.stop(a, wait=8)


def _project(tmp_path, name):
    proj = tmp_path / name
    shutil.copytree(EXAMPLE, proj, ignore=shutil.ignore_patterns("out", "recordings"))
    return proj


@posix
def test_open_another_project_while_a_job_runs_and_queue_settings_persist(tmp_path, monkeypatch):
    _fake(tmp_path, monkeypatch)
    pa, pb = _project(tmp_path, "proj-a"), _project(tmp_path, "proj-b")
    app = LiveApp(pa)
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        a = _chain(app.jobs, tmp_path, "a", project="proj-a")
        code, r = _req(base + "/live/open-dir", {"path": str(pb)})  # the desktop app's File → Open project
        assert code == 200 and r["ok"] and app.pdir == pb.resolve()
        assert app.jobs.get(a)["status"] == "running"  # project A's export goes on
        b = _chain(app.jobs, tmp_path, "b", project="proj-b")
        code, q = _req(base + "/live/queue")
        rows = {j["id"]: j for j in q["jobs"]}
        assert rows[a]["project"] == "proj-a" and rows[b]["project"] == "proj-b" and rows[b]["queued"]
        code, r = _req(base + "/live/run/" + b)
        assert r["queue"]["position"] == 1 and r["queue"]["lane"] == "export" and r["queue"]["queued"]
        code, r = _req(base + "/live/open-dir", {"path": str(tmp_path)})
        assert code == 400 and "not a project" in r["error"]
        code, r = _req(base + "/live/queue", {"action": "parallel", "lane": "upload", "on": True})
        assert code == 200 and r["lanes"]["upload"]["parallel"] is True
        assert app.prefs()["queue"]["upload"]["parallel"] is True
        assert LiveApp(pb).jobs.lanes.parallel["upload"] is True  # the next Studio start keeps it
        code, r = _req(base + "/live/queue", {"action": "move", "id": "nope", "to": 1})
        assert code == 400
        code, r = _req(base + "/live/queue", {"action": "now", "id": "nope"})
        assert code == 404
        for j in (a, b):
            app.jobs.stop(j, wait=8)
    finally:
        srv.shutdown()


def test_youtube_sign_in_refreshes_once_for_several_uploads(tmp_path, monkeypatch):
    from khordegir import youtube as yt
    tok = tmp_path / "token.json"
    tok.write_text(json.dumps({"access_token": "old", "refresh_token": "r", "expires_at": 0, "client_id": "c"}))
    monkeypatch.setattr(yt, "token_file", lambda: tok)
    monkeypatch.setattr(yt, "_client", lambda: {"client_id": "c", "client_secret": "s"})
    calls = []

    def http(method, url, headers=None, data=None, timeout=30):
        calls.append(url)
        time.sleep(0.2)  # slow Google: the others wait for this one
        return 200, {}, json.dumps({"access_token": f"new{len(calls)}", "expires_in": 3600}).encode()
    monkeypatch.setattr(yt, "http", http)
    got = []
    ts = [threading.Thread(target=lambda: got.append(yt.access_token())) for _ in range(5)]
    for t in ts:
        t.start()
    for t in ts:
        t.join(10)
    assert got == ["new1"] * 5 and len(calls) == 1
    assert json.loads(tok.read_text())["access_token"] == "new1"
    assert not list(tmp_path.glob("*.tmp"))  # every writer used its own temp file and replaced atomically


@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_job_windows_js_models_rows(tmp_path):
    subprocess.run(["node", "--check", str(LIVE_UI / "job-windows.js")], check=True)
    cjs = tmp_path / "job-windows.cjs"
    shutil.copy(LIVE_UI / "job-windows.js", cjs)
    script = r"""
    const J = require(process.argv[1]);
    const rows = [
      { id: "a", status: "running", queued: false, step: "Finish · Encode", pct: 41.7, eta: 75, project: "proj-a", out: "a.mp4" },
      { id: "b", status: "running", queued: true, lane: "upload", position: 2, project: "proj-b", projectTitle: "Project B", out: "b.mp4" },
      { id: "c", status: "failed", stopped: true, out: "c.mp4" }, { id: "d", status: "done", pct: 100, out: "d.mp4" },
      { id: "e", status: "failed", cancelled: true, out: "e.mp4" }, { id: "f", status: "paused", pct: 37, out: "f.mp4" } ].map(J.rowModel);
    console.log(JSON.stringify({ rows, ql: J.queueLine({ queued: true, lane: "export", position: 1 }), none: J.queueLine({ queued: false }) }));
    """
    r = subprocess.run(["node", "-e", script, str(cjs)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout)
    a, b, c, d, e, f = o["rows"]
    assert a["state"] == "running" and a["pct"] == 41 and a["eta"] == "1:15" and a["actions"] == ["pause", "cancel", "remove", "open"]
    assert b["state"] == "queued" and b["where"] == "#2 YouTube upload" and b["project"] == "Project B"
    assert b["step"] == "Queued — #2 for the YouTube upload queue" and b["actions"] == ["up", "down", "now", "cancel", "remove", "open"]
    assert c["state"] == "stopped" and "resume" in c["actions"] and d["state"] == "done" and d["pct"] == 100
    assert f["state"] == "paused" and f["actions"][:2] == ["resume", "cancel"] and f["pct"] == 37
    assert e["state"] == "cancelled" and "resume" in e["actions"]
    assert o["ql"] == "Queued — #1 for the export queue" and o["none"] == ""


# ------------------------------------------------------------------ the browser: nothing blocks
@posix
@needs_browser
def test_queue_panel_job_windows_and_the_studio_stays_usable(tmp_path, monkeypatch):
    log = _fake(tmp_path, monkeypatch)
    app = LiveApp(_project(tmp_path, "proj-a"))
    app.recorder.folder.mkdir(parents=True, exist_ok=True)
    a = _chain(app.jobs, tmp_path, "a", project="proj-a")
    b = _chain(app.jobs, tmp_path, "b", project="proj-b")
    assert _until(lambda: app.jobs.brief(app.jobs.get(b))["queued"])
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    errs = []
    beat = lambda: app.state.snapshot()["beat"]  # noqa: E731
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(args=["--no-proxy-server"])
            pg = br.new_page(viewport={"width": 1400, "height": 900})
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && window.studio.ready", timeout=30000)
            # the Jobs dock shows both; closed, a chip per job (running + queued) and the Jobs & queue chip show bottom left
            pg.wait_for_function(f"window.KhFloat.jobs.has('{a}') && window.KhFloat.jobs.has('{b}')", timeout=10000)
            assert pg.locator(f'#floatDock [data-job="{b}"]').count() == 0
            pg.click("#jobDock .jp-close")
            pg.wait_for_selector(f'#floatDock [data-job="{b}"]', timeout=10000)
            assert "Queued #1" in pg.inner_text(f'#floatDock [data-job="{b}"]')
            assert "1 queued" in pg.inner_text("#floatDock .fl-queue")
            pg.click("#floatDock .fl-queue")
            pg.wait_for_selector(f'#qBody .q-row[data-id="{b}"]', timeout=10000)
            row = pg.inner_text(f'#qBody .q-row[data-id="{b}"]')
            assert "proj-b" in row and "Queued — #1 for the export queue" in row and "#1 export" in row
            assert "proj-a" in pg.inner_text(f'#qBody .q-row[data-id="{a}"]')
            # the Studio keeps its keys while the queue panel is open (a button in it was clicked last)
            pg.click("#qUpPar"); pg.click("#qUpPar")
            b0 = beat()
            pg.keyboard.press("ArrowRight")
            assert _until(lambda: beat() == b0 + 1)
            # Start now from the queue panel: b runs beside a
            pg.click(f'#qBody .q-row[data-id="{b}"] [data-a="now"]')
            assert _until(lambda: _started(log) == ["a", "b"])
            pg.wait_for_function(f"!document.querySelector('#qBody .q-row[data-id=\"{b}\"]').classList.contains('q-queued')", timeout=10000)
            # its own window: open from the panel, minimise to its chip, back again
            pg.click(f'#qBody .q-row[data-id="{b}"] [data-a="open"]')
            pg.wait_for_selector(f'dialog.jobwin[data-job="{b}"][open]')
            win = f'dialog.jobwin[data-job="{b}"]'
            pg.wait_for_function(f"document.querySelector('{win} .jw-title').textContent.includes('b.mp4')", timeout=10000)
            assert "b.mp4" in pg.inner_text(win + " .jw-title") and "proj-b" in pg.inner_text(win + " .jw-sub")
            pg.click(win + " .jw-min")
            assert not pg.is_visible(win) and pg.is_visible(f'#floatDock [data-job="{b}"]')
            # pause it from the queue panel: resumable, shown as paused with Resume
            pg.click(f'#qBody .q-row[data-id="{b}"] [data-a="pause"]')
            assert _until(lambda: app.jobs.get(b)["status"] == "paused", 10)
            pg.wait_for_selector(f'#qBody .q-row.q-paused[data-id="{b}"] [data-a="resume"]', timeout=10000)
            # its window shows Paused with a Resume button (a pause is not an error: no red report)
            pg.click(f'#floatDock [data-job="{b}"] .fl-open')
            pg.wait_for_selector(win + ' .jw-acts [data-a="resume"]', timeout=10000)
            assert "Paused" in pg.text_content(win + " .jw-card")
            assert pg.is_hidden(win + " .jw-error")
            # the Export panel still starts more exports while the others run (never "an export is running")
            pg.keyboard.press("Control+Shift+E")
            pg.wait_for_selector("#dlgExport[open]")
            assert "An export is running" not in (pg.get_attribute("#exGo", "title") or "")
            br.close()
    finally:
        app.jobs.stop_all()
        srv.shutdown()
    assert not errs, errs
