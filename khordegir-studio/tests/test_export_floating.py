"""Export… floats: a non-modal panel (drag, resize, minimise to a chip, remembered across reopen and Studio restart) that
never blocks recording or the Studio's keys, plus what keeps a running export / upload alive: Stop (resumable), lower
CPU priority while a take records, a Ctrl+C / SIGTERM guard on the Studio server, a beforeunload prompt in the browser
(the desktop app's own quit guard is tested in desktop/test/quitguard.test.js).

The browser tests need Playwright + Chromium (`python3 -m playwright install chromium`); they are skipped otherwise.
"""
import json
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

import pytest

from khordegir import live as live_mod
from khordegir.live import Jobs, LiveApp, job_brief, serve_guarded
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
needs_node = pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
posix = pytest.mark.skipif(os.name != "posix", reason="process groups / nice are POSIX")


def _until(fn, timeout=10.0):
    end = time.time() + timeout
    while True:
        try:
            if fn():
                return True
        except (KeyError, TypeError, AttributeError):
            pass
        if time.time() > end:
            return False
        time.sleep(0.05)


def _req(url, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST" if data else "GET")
    try:
        r = _NOPROXY.open(req, timeout=30)
        return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


# ------------------------------------------------------------------ static
def test_markup_and_wiring():
    html = (LIVE_UI / "studio.html").read_text(encoding="utf-8")
    for el in ("exHead", "exMin", "exClose"):
        assert f'id="{el}"' in html, el
    assert html.index("float-window.js") < html.index("job-panel.js") < html.index("/live_ui/studio.js")
    js = (LIVE_UI / "studio.js").read_text(encoding="utf-8")
    # never a modal any more; the keys check the floating panel first; other (modal) dialogs still block the keys
    assert '$("dlgExport").showModal();' not in js.replace("else $(\"dlgExport\").showModal();", "")
    assert "KhFloat.keyOwner(ev)" in js and 'document.querySelector("dialog[open]:not(.floating)")' in js
    assert 'window.addEventListener("beforeunload"' in js and "exAdopt()" in js
    assert "KhFloat.keyOwner(ev)" in (LIVE_UI / "live-sync.js").read_text(encoding="utf-8")
    jp = (LIVE_UI / "job-panel.js").read_text(encoding="utf-8")
    assert 'new CustomEvent("kh-job"' in jp and "desk.notify(" in jp and "KhFloat.wantsNotice(job)" in jp
    # the recorder never waits for an export: nothing in the recording path looks at the export job
    rec = js[js.index("async function startRecording"):js.index("function stopRecording")]
    assert "ex.job" not in rec and "exFloat" not in rec
    feats = json.loads((LIVE_UI / "studio-features.json").read_text(encoding="utf-8"))["features"]
    assert any(f["id"] == "export_floating" for f in feats)


@needs_node
def test_float_window_js_pure_helpers(tmp_path):
    subprocess.run(["node", "--check", str(LIVE_UI / "float-window.js")], check=True)
    cjs = tmp_path / "float-window.cjs"  # the repo's package.json says "type": "module"; this is a classic script
    shutil.copy(LIVE_UI / "float-window.js", cjs)
    jp = tmp_path / "job-panel.cjs"
    shutil.copy(LIVE_UI / "job-panel.js", jp)
    script = r"""
    const F = require(process.argv[1]), JP = require(process.argv[2]);
    const out = {};
    out.first = F.clampRect({}, 1400, 900);
    out.saved = F.clampRect({ x: 100, y: 200, w: 600, h: 500 }, 1400, 900);
    out.off = F.clampRect({ x: 5000, y: -50, w: 3000, h: 3000 }, 1400, 900);
    out.small = F.clampRect({ x: 10, y: 60, w: 100, h: 50 }, 1400, 900);
    const job = { id: "j1", status: "running", title: "Finish → MP4", step: 2, steps: 3, started: Date.now() / 1000 - 30,
      export: { outName: "take-a.mp4", publish: { publish_at: "2026-12-24T10:00:00Z" } },
      chain: [{ label: "Finish → MP4", status: "done" }, { label: "Upload to YouTube", status: "running" }, { label: "x", status: "pending" }],
      progress: { step: "c2", pct: 40, eta: 190 } };
    out.chip = F.chipModel(job, JP.model(job));
    const failed = Object.assign({}, job, { status: "failed", stopped: true, chain: [{ label: "Finish → MP4", status: "done" }, { label: "Upload to YouTube", status: "failed" }, { label: "x", status: "pending" }] });
    out.failed = F.chipModel(failed, JP.model(failed));
    out.sum = F.progressSummary([{ status: "running", pct: 40, text: "a" }, { status: "running", pct: 60, text: "b" }, { status: "done", pct: 100 }]);
    out.none = F.progressSummary([{ status: "done", pct: 100 }]);
    // keyOwner: who gets a key while focus is inside the floating panel
    const dlg = { classList: { contains: () => false } };
    const el = (tag, type) => ({ tagName: tag, type, closest: (s) => (s.startsWith("dialog.floating") ? dlg : null) });
    const k = (key, t, mods) => F.keyOwner(Object.assign({ key, target: t }, mods || {}));
    F._setPointer(true);
    out.keys = { clickedBox: k(" ", el("INPUT", "checkbox")), clickedBtnR: k("r", el("BUTTON")), text: k(" ", el("INPUT", "text")),
      select: k("ArrowDown", el("SELECT")), tab: k("Tab", el("BUTTON")), esc: k("Escape", el("BUTTON")), panel: k(" ", el("DIALOG")) };
    F._setPointer(false);
    out.keys.tabbedBox = k(" ", el("INPUT", "checkbox"));
    out.keys.tabbedBtnR = k("r", el("BUTTON"));
    out.keys.outside = F.keyOwner({ key: " ", target: { tagName: "BODY", closest: () => null } });
    console.log(JSON.stringify(out));
    """
    r = subprocess.run(["node", "-e", script, str(cjs), str(jp)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout)
    # first time: at the right, under the menu bar, leaving the stage in view
    assert o["first"] == {"w": 820, "x": 1400 - 820 - 20, "y": 52}
    assert o["saved"] == {"w": 600, "h": 500, "x": 100, "y": 200}
    # never bigger than the window, the title bar always reachable
    assert o["off"]["w"] == 1400 and o["off"]["h"] == 860 and o["off"]["x"] == 1240 and o["off"]["y"] == 40
    assert o["small"]["w"] == 380 and o["small"]["h"] == 220
    c = o["chip"]
    assert c["status"] == "running" and c["kind"] == "Export + upload" and c["name"] == "take-a.mp4"
    assert c["step"] == "Upload to YouTube" and c["pct"] == 33 and c["eta"] == "3:10"
    assert c["text"] == "Export + upload take-a.mp4 · Upload to YouTube · 33% · ETA 3:10"
    assert o["failed"]["status"] == "failed" and o["failed"]["step"] == "Stopped: Upload to YouTube" and o["failed"]["eta"] == ""
    assert o["sum"] == {"value": 0.5, "text": "2 jobs · 50%"} and o["none"] == {"value": -1, "text": ""}
    assert o["keys"] == {"clickedBox": "app", "clickedBtnR": "app", "text": "dialog", "select": "dialog", "tab": "dialog",
                         "esc": "dialog", "panel": "app", "tabbedBox": "dialog", "tabbedBtnR": "app", "outside": None}


# ------------------------------------------------------------------ server: Stop, priority, running summary
def _fake_command(tmp_path, monkeypatch, seconds=30):
    """`python -m khordegir …` stand-in: a shell script that starts a grandchild (like ffmpeg) and waits."""
    sh = tmp_path / "fake-python.sh"
    sh.write_text(f"#!/bin/sh\necho started\nsleep {seconds} &\necho $! > '{tmp_path}/grandchild.pid'\nwait\n")
    sh.chmod(0o755)
    monkeypatch.setattr(live_mod.sys, "executable", str(sh))
    return tmp_path / "grandchild.pid"


def _alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    try:  # a zombie is gone too
        return Path(f"/proc/{pid}/stat").read_text().split()[2] != "Z"
    except OSError:
        return True


@posix
def test_stop_ends_the_command_and_its_children_and_stays_resumable(tmp_path, monkeypatch):
    gpid = _fake_command(tmp_path, monkeypatch)
    jobs = Jobs()
    steps = [{"label": "Finish → MP4", "args": ["finish", "x"], "required": True}, {"label": "Contact sheet", "args": ["stills", "x"]}]
    jid = jobs.start_chain(steps, tmp_path, {"export": {"outName": "x.mp4", "recording": "x.webm"}}, title="Finish → MP4")
    assert _until(lambda: gpid.is_file() and gpid.read_text().strip())
    child = int(gpid.read_text())
    brief = [j for j in jobs.running() if j["id"] == jid][0]
    assert brief["kind"] == "export" and brief["stoppable"] and brief["stepNo"] == 1 and brief["stepsTotal"] == 2
    assert brief["step"] == "Finish → MP4" and brief["pct"] == 0
    json.dumps(jobs.get(jid))  # the job dict stays JSON (the Popen is kept aside)
    assert jobs.stop(jid, wait=8) is True
    job = jobs.get(jid)
    assert job["status"] == "failed" and job.get("stopped") is True
    assert "stopped by you at: Finish → MP4" in job["output"]
    assert _until(lambda: not _alive(child), 6), "the grandchild (ffmpeg) must end with the job"
    assert job["chain"][1]["status"] in ("pending", "blocked")  # the extras wait for Resume
    assert jobs.stop(jid) is False  # not running any more
    assert any(u["id"] == jid for u in jobs.unfinished())  # listed under Resume


@posix
def test_stop_between_two_commands_and_resume_runs_again(tmp_path, monkeypatch):
    _fake_command(tmp_path, monkeypatch, seconds=0)
    jobs = Jobs()
    jid = jobs.start_chain([{"label": "a", "args": ["finish", "y"], "required": True}], tmp_path, title="t")
    jobs.jobs[jid]["stopping"] = True  # Stop pressed just before the command started
    assert _until(lambda: jobs.get(jid)["status"] != "running")
    assert jobs.get(jid)["status"] == "failed" and jobs.get(jid)["stopped"]
    jobs.resume(jid)  # Resume starts it again (and the stop flag is gone)
    assert _until(lambda: jobs.get(jid)["status"] != "running")
    assert jobs.get(jid)["status"] == "done"


def test_inproc_jobs_are_not_stoppable():
    jobs = Jobs()
    jobs.attach("setup", "Setup", lambda mode: "setup")
    with pytest.raises(ValueError, match="cannot be stopped"):
        jobs.stop("setup")
    assert [j["stoppable"] for j in jobs.running()] == [False]


def test_job_brief_upload_step_and_eta():
    j = {"status": "running", "step": 2, "steps": 2, "label": "Upload + schedule on YouTube",
         "export": {"publish": {"publish_at": None}}, "spec": {"steps": [{"args": ["finish"]}, {"args": ["publish"]}]},
         "inner": {"overall": 50, "eta": 75, "steps": [{"name": "upload", "label": "Upload", "status": "running"}]}}
    b = job_brief(j)
    assert b["kind"] == "upload" and b["pct"] == 75.0 and b["eta"] == 75 and b["step"] == "Upload + schedule on YouTube · Upload"


@posix
def test_recording_lowers_the_running_export_priority(tmp_path, monkeypatch):
    gpid = _fake_command(tmp_path, monkeypatch)
    jobs = Jobs()
    jid = jobs.start_chain([{"label": "a", "args": ["finish", "z"], "required": True}], tmp_path, title="t")
    assert _until(lambda: gpid.is_file() and gpid.read_text().strip())
    child = int(gpid.read_text())
    # every export starts below the Studio's priority now (perf.py: nice 10 + ionice), so the window stays smooth
    assert os.getpriority(os.PRIO_PROCESS, child) >= min(19, os.getpriority(os.PRIO_PROCESS, 0) + live_mod.LOW_NICE)
    jobs.set_low_priority(True)
    assert os.getpriority(os.PRIO_PROCESS, child) == live_mod.LOW_NICE and jobs.get(jid)["nice"] == live_mod.LOW_NICE
    jobs.set_low_priority(False)  # raising it back needs privileges: tried, never an error
    jobs.stop(jid, wait=8)
    # a job started while a take records starts low already
    jobs.set_low_priority(True)
    gpid.unlink()
    jid2 = jobs.start_chain([{"label": "b", "args": ["finish", "w"], "required": True}], tmp_path, title="t2")
    assert _until(lambda: gpid.is_file() and gpid.read_text().strip())
    assert os.getpriority(os.PRIO_PROCESS, int(gpid.read_text())) == live_mod.LOW_NICE
    jobs.stop(jid2, wait=8)


def _project(tmp_path):
    proj = tmp_path / "science-kit"
    shutil.copytree(EXAMPLE, proj, ignore=shutil.ignore_patterns("out", "recordings"))
    app = LiveApp(proj)
    app.recorder.folder.mkdir(parents=True, exist_ok=True)
    return app


# what the browser asks on closing the tab: a beforeunload that is cancelled (headless Chromium shows no prompt itself)
UNLOAD_ASKS = "(() => { const e = new Event('beforeunload', { cancelable: true }); window.dispatchEvent(e); return e.defaultPrevented; })()"


def _serve(app):
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


@posix
def test_http_stop_jobs_list_and_rec_priority(tmp_path, monkeypatch):
    app = _project(tmp_path)
    gpid = _fake_command(tmp_path, monkeypatch)
    jid = app.jobs.start_chain([{"label": "Finish → MP4", "args": ["finish", "q"], "required": True}], tmp_path,
                               {"export": {"outName": "q.mp4"}}, title="Finish → MP4")
    srv, base = _serve(app)
    try:
        assert _until(lambda: gpid.is_file() and gpid.read_text().strip())
        code, r = _req(base + "/live/jobs")
        run = [j for j in r["running"] if j["id"] == jid][0]
        assert code == 200 and run["kind"] == "export" and run["stoppable"] and "pct" in run and "eta" in run
        code, r = _req(base + "/live/rec/start", {"ext": "webm", "name": "t1"})
        assert code == 200 and app.jobs.low_priority is True
        assert os.getpriority(os.PRIO_PROCESS, int(gpid.read_text())) == live_mod.LOW_NICE
        code, r = _req(base + f"/live/run/{jid}/stop", {"wait": 6})
        assert code == 200 and r["ok"] and r["stopped"] and r["status"] == "failed"
        code, r = _req(base + f"/live/run/{jid}/stop", {})
        assert r["ok"] and r["stopped"] is False
        code, r = _req(base + "/live/run/nope/stop", {})
        assert r["ok"] and r["stopped"] is False and r["status"] == "missing"
    finally:
        srv.shutdown()


class _FakeSrv:
    def __init__(self, interrupts):
        self.interrupts, self.calls, self.closed = interrupts, 0, False

    def serve_forever(self):
        self.calls += 1
        if self.calls <= self.interrupts:
            raise KeyboardInterrupt

    def server_close(self):
        self.closed = True


class _FakeJobs:
    def __init__(self, busy):
        self.busy, self.stopped = busy, False

    def running(self):
        return [{"id": "j", "title": "Finish → MP4", "stoppable": True, "stepNo": 1, "stepsTotal": 2, "step": "Upload", "pct": 42.0, "eta": 190}] if self.busy else []

    def stop_all(self, wait=2.0):
        self.stopped = True
        return ["j"] if self.busy else []


def test_ctrl_c_asks_first_while_an_export_runs(capsys):
    import io
    out = io.StringIO()
    srv, jobs = _FakeSrv(interrupts=1), _FakeJobs(busy=True)
    serve_guarded(srv, jobs, out=out)  # one Ctrl+C: warned, the Studio keeps serving (serve_forever again)
    assert srv.calls == 2 and "An export/upload is running" in out.getvalue() and "Upload · 42% · ETA 3:10" in out.getvalue()
    out = io.StringIO()
    srv, jobs = _FakeSrv(interrupts=2), _FakeJobs(busy=True)
    serve_guarded(srv, jobs, out=out)  # twice within the window: stops the job (resumable) and the Studio
    assert srv.calls == 2 and jobs.stopped and srv.closed and "Resume continues them" in out.getvalue()
    srv, jobs = _FakeSrv(interrupts=1), _FakeJobs(busy=False)
    serve_guarded(srv, jobs, out=io.StringIO())  # nothing running: Ctrl+C quits at once
    assert srv.calls == 1 and srv.closed


@posix
def test_sigterm_stops_running_jobs_cleanly(tmp_path):
    """The desktop app stops the Studio server with SIGTERM: a running job is stopped (resumable), not orphaned."""
    code = f"""
import sys, time, os, threading
sys.path.insert(0, {str(ROOT)!r})
from khordegir.live import serve_guarded, Jobs
class S:
    def serve_forever(self):
        print("ready", flush=True); time.sleep(60)
    def server_close(self): print("closed", flush=True)
class J:
    def running(self): return []
    def stop_all(self, wait=2.0): print("stop_all", flush=True); return ["j"]
serve_guarded(S(), J())
"""
    p = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, text=True)
    assert p.stdout.readline().strip() == "ready"
    p.send_signal(signal.SIGTERM)
    out = p.communicate(timeout=10)[0]
    assert "stop_all" in out and "closed" in out and p.returncode == 0


# ------------------------------------------------------------------ the browser
@needs_browser
def test_floating_export_panel_in_the_browser(tmp_path, monkeypatch):
    app = _project(tmp_path)
    (app.recorder.folder / "take-a.webm").write_bytes(b"x")
    srv, base = _serve(app)
    errs = []
    beat = lambda: app.state.snapshot()["beat"]  # noqa: E731
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=["--no-proxy-server"])
            pg = b.new_page(viewport={"width": 1400, "height": 900})
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && window.studio.ready", timeout=30000)
            pg.keyboard.press("Control+Shift+E")
            pg.wait_for_selector("#dlgExport[open]")
            # not modal: no backdrop, the page behind takes clicks and keys
            assert pg.evaluate("document.getElementById('dlgExport').matches(':modal')") is False
            assert pg.evaluate("getComputedStyle(document.getElementById('dlgExport')).position") == "fixed"
            box = pg.locator("#dlgExport").bounding_box()
            assert box["x"] > 400 and box["width"] <= 820  # at the right: the stage stays in view
            # Space right after opening: next slide (the panel took the focus, not its Minimise button)
            b0 = beat()
            pg.keyboard.press("Space")
            assert _until(lambda: beat() == b0 + 1), "Space must reach the Studio"
            # a checkbox clicked in the panel must not swallow Space: next slide, the box stays as it was
            pg.click("#exVoice")
            was = pg.is_checked("#exVoice")
            pg.keyboard.press("Space")
            assert _until(lambda: beat() == b0 + 2)
            assert pg.is_checked("#exVoice") == was
            # a text field in the panel keeps its keys
            pg.click("#exName")
            pg.keyboard.press("Control+A")
            pg.keyboard.type("my take")
            assert pg.input_value("#exName") == "my take" and beat() == b0 + 2
            # a Studio shortcut while a button in the panel has the (mouse) focus: M = mirror
            pg.click("#exReset")
            m0 = pg.evaluate("window.studio.prefs().mirror")
            pg.keyboard.press("m")
            assert pg.evaluate("window.studio.prefs().mirror") is (not m0)
            pg.keyboard.press("m")
            # R reaches the recorder while the panel is open (headless has no devices: it says so — but it tried)
            pg.keyboard.press("r")
            pg.wait_for_function("/Requested device|Recording|countdown|Could not start|microphone|camera/i.test(document.getElementById('status').textContent)", timeout=10000)
            if pg.evaluate("window.studio.countingDown"):
                pg.keyboard.press("r")
            # drag by the title bar → moved and remembered
            box = pg.locator("#dlgExport").bounding_box()
            pg.mouse.move(box["x"] + 120, box["y"] + 20)
            pg.mouse.down()
            pg.mouse.move(box["x"] - 180, box["y"] + 90, steps=6)
            pg.mouse.up()
            moved = pg.locator("#dlgExport").bounding_box()
            assert abs(moved["x"] - (box["x"] - 300)) <= 2 and abs(moved["y"] - (box["y"] + 70)) <= 2
            assert _until(lambda: (app.prefs().get("floatWin") or {}).get("export", {}).get("x") == round(moved["x"]))
            # resize from the corner → size remembered
            pg.mouse.move(moved["x"] + moved["width"] - 5, moved["y"] + moved["height"] - 5)
            pg.mouse.down()
            pg.mouse.move(moved["x"] + moved["width"] - 105, moved["y"] + moved["height"] - 205, steps=6)
            pg.mouse.up()
            assert _until(lambda: (app.prefs().get("floatWin") or {}).get("export", {}).get("w") == round(moved["width"]) - 100)
            # minimise → a chip; restart the Studio page → still minimised, same place; the chip brings it back
            pg.click("#exMin")
            assert not pg.is_visible("#dlgExport") and pg.is_visible("#floatDock .fl-chip.panel")
            assert _until(lambda: app.prefs()["floatWin"]["export"].get("min") is True)
            time.sleep(0.5)  # the snapshot (dialog: export) is written a moment later
            pg.reload()
            pg.wait_for_function("window.studio && window.studio.ready", timeout=30000)
            pg.wait_for_selector("#floatDock .fl-chip.panel", timeout=10000)
            assert pg.evaluate("document.getElementById('dlgExport').open") and not pg.is_visible("#dlgExport")
            pg.click("#floatDock .fl-chip.panel")
            assert pg.is_visible("#dlgExport") and not pg.is_visible("#floatDock .fl-chip.panel")
            again = pg.locator("#dlgExport").bounding_box()
            assert abs(again["x"] - moved["x"]) <= 2 and abs(again["width"] - (moved["width"] - 100)) <= 2
            pg.screenshot(path=str(tmp_path / "floating.png"))
            b.close()
    finally:
        srv.shutdown()
    assert not errs, errs


@needs_browser
def test_chips_follow_jobs_flash_and_tab_close_asks(tmp_path, monkeypatch):
    app = _project(tmp_path)
    (app.recorder.folder / "take-a.webm").write_bytes(b"x")
    jid = "studio-fake1"
    job = {"id": jid, "status": "running", "output": "", "code": None, "started": time.time() - 20, "step": 2, "steps": 2,
           "label": "Upload + schedule on YouTube", "results": [], "title": "Finish → MP4",
           "chain": [{"label": "Finish → MP4", "status": "done"}, {"label": "Upload + schedule on YouTube", "status": "running"}],
           "inner": {"chain": 2, "overall": 42, "eta": 190, "steps": [{"name": "upload", "label": "Upload", "status": "running", "pct": 42}]},
           "progress": {"step": "upload", "pct": 42, "eta": 190}, "spec": {"steps": [{"args": ["publish"]}], "cwd": str(tmp_path)},
           "export": {"job": jid, "out": "x.mp4", "outName": "take-a.mp4", "recording": "take-a.webm", "music": False, "publish": {"publish_at": None}}}
    app.jobs.jobs[jid] = job
    srv, base = _serve(app)
    errs = []
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=["--no-proxy-server"])
            pg = b.new_page(viewport={"width": 1400, "height": 900})
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.add_init_script("window.__notes = []; window.khordegirDesktopShim = true;")
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && window.studio.ready", timeout=30000)
            # the reloaded page follows the running export again. The Jobs dock (bottom right) shows it, so the
            # bottom-left dock does NOT repeat it as a chip (it covered the Studio's buttons)
            pg.wait_for_selector("#jobDock:not([hidden])", timeout=10000)
            pg.wait_for_function(f"window.KhFloat.jobs.has('{jid}')", timeout=10000)
            assert pg.locator(f'#floatDock [data-job="{jid}"]').count() == 0
            # both docks move: dragged by the Jobs title bar (also collapsed) and by the bottom-left grip, remembered
            pg.click("#jobDock .jp-toggle")  # collapsed to its mini bar
            hb = pg.locator("#jobDock .jp-dock-head b").bounding_box()
            pg.mouse.move(hb["x"] + 5, hb["y"] + 5); pg.mouse.down(); pg.mouse.move(400, 300, steps=5); pg.mouse.up()
            box = pg.locator("#jobDock").bounding_box()
            assert abs(box["x"] - 400) < 40 and abs(box["y"] - 300) < 40, box
            assert pg.evaluate("JSON.parse(localStorage.getItem('kh.dock.jobDock')).x") > 300
            pg.dblclick("#jobDock .jp-dock-head b")  # back to its corner
            assert pg.locator("#jobDock").bounding_box()["x"] > 800
            pg.click("#jobDock .jp-toggle")
            # closed: now its chip shows bottom left
            pg.click("#jobDock .jp-close")
            pg.wait_for_selector(f'#floatDock .fl-chip.job[data-job="{jid}"]', timeout=10000)
            g = pg.locator("#floatDock .fl-grip").bounding_box()
            pg.mouse.move(g["x"] + 4, g["y"] + 4); pg.mouse.down(); pg.mouse.move(700, 300, steps=5); pg.mouse.up()
            g2 = pg.locator("#floatDock .fl-grip").bounding_box()  # the grip went where the mouse took it
            assert abs(g2["x"] + 4 - 700) < 6 and abs(g2["y"] + 4 - 300) < 6, g2
            pg.click("#floatDock .fl-fold")  # folded to one button, still movable
            assert not pg.is_visible(f'#floatDock [data-job="{jid}"]') and pg.is_visible("#floatDock .fl-grip")
            pg.click("#floatDock .fl-fold")
            pg.dblclick("#floatDock .fl-grip")
            chip = pg.inner_text(f'#floatDock [data-job="{jid}"]')
            assert "Export + upload take-a.mp4" in chip and "Upload" in chip and "ETA 3:10" in chip
            # the page took the running export over (Export… follows the job it started last)
            pg.wait_for_function("document.getElementById('exStep').textContent.startsWith('Step 2 of 2')", timeout=10000)
            pg.click(f'#floatDock [data-job="{jid}"] .fl-open')  # → the dialog with the running job
            pg.wait_for_selector("#dlgExport[open]")
            assert pg.is_visible("#exProgress") and "Upload" in pg.inner_text("#exJob")
            assert not pg.is_visible(f'#floatDock [data-job="{jid}"]')  # its panel shows it now
            pg.click("#exMin")
            assert pg.is_visible(f'#floatDock [data-job="{jid}"]')
            # closing the tab while it runs: the browser asks first
            assert pg.evaluate(UNLOAD_ASKS) is True
            time.sleep(0.6)  # the snapshot (dialog: export, minimised) reaches the server: the next page restores it
            pg.close()
            pg = b.new_page(viewport={"width": 1400, "height": 900})
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && window.studio.ready", timeout=30000)
            pg.wait_for_selector("#jobDock:not([hidden])", timeout=10000)
            pg.click("#jobDock .jp-close")
            pg.wait_for_selector(f'#floatDock .fl-chip.job[data-job="{jid}"]', timeout=10000)
            # (the page has taken the running export over: its dialog follows it)
            pg.wait_for_function("document.getElementById('exStep').textContent.startsWith('Step 2 of 2')", timeout=10000)
            # it fails while the panel is not open: the chip turns red and flashes; the full report stays in the dialog
            job.update(status="failed", finished=time.time(), stopped=True, output="✗ Upload: network gone\n  fix: press Resume\n")
            job["chain"][1]["status"] = "failed"
            job["inner"]["steps"][0].update(status="failed", error="network gone", hint="press Resume")
            pg.wait_for_selector(f'#floatDock .fl-chip.job.failed.flash[data-job="{jid}"]', timeout=10000)
            pg.click(f'#floatDock [data-job="{jid}"] .fl-open')
            pg.wait_for_selector("#exError:not([hidden]) .kh-err-copy", timeout=10000)
            assert "network gone" in pg.text_content("#exError .kh-err-text")
            assert pg.is_visible("#exJob .jp-resume")
            pg.context.grant_permissions(["clipboard-read", "clipboard-write"])
            pg.click("#exError .kh-err-copy")
            pg.wait_for_function("document.querySelector('#exError .kh-err-copied').textContent.length > 0")
            assert "network gone" in pg.evaluate("navigator.clipboard.readText()")
            # nothing runs now: closing the tab does not ask
            assert pg.evaluate(UNLOAD_ASKS) is False
            b.close()
    finally:
        srv.shutdown()
    assert not errs, errs


@needs_browser
def test_desktop_bridge_gets_taskbar_progress_and_a_notification(tmp_path):
    """In the desktop app (window.khordegirDesktop): the running export's % goes to the taskbar, and its end raises a
    system notification when its panel is minimised (no web Notification, no beforeunload prompt: the app asks)."""
    app = _project(tmp_path)
    jid = "studio-fake2"
    job = {"id": jid, "status": "running", "output": "", "started": time.time(), "step": 1, "steps": 1, "label": "Finish → MP4",
           "results": [], "title": "Finish → MP4", "chain": [{"label": "Finish → MP4", "status": "running"}],
           "inner": {"chain": 1, "overall": 25, "eta": 60, "steps": [{"name": "encode", "label": "Encode", "status": "running"}]},
           "progress": {"step": "encode", "pct": 25, "eta": 60, "overall": 25}, "spec": {"steps": [{"args": ["finish"]}], "cwd": str(tmp_path)},
           "export": {"outName": "take-b.mp4", "out": "take-b.mp4", "recording": "take-b.webm", "music": False, "publish": None}}
    app.jobs.jobs[jid] = job
    srv, base = _serve(app)
    shim = """
      window.__calls = [];
      window.khordegirDesktop = { platform: "linux", caps: async () => ({ ok: false, error: "test" }), projectOpened: async () => ({}),
        jobProgress: (p, t) => window.__calls.push(["progress", p, t]), notify: (t, b) => window.__calls.push(["notify", t, b]),
        reportError: () => {}, onWindowState: () => {}, recorder: {} };
    """
    errs = []
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=["--no-proxy-server"])
            pg = b.new_page(viewport={"width": 1400, "height": 900})
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.add_init_script(shim)
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && window.studio.ready", timeout=30000)
            pg.wait_for_function("window.__calls.some((c) => c[0] === 'progress' && c[1] === 0.25)", timeout=10000)
            prog = [c for c in pg.evaluate("window.__calls") if c[0] == "progress"][-1]
            assert "take-b.mp4" in prog[2] and "25%" in prog[2]
            job.update(status="done", finished=time.time())
            job["chain"][0]["status"] = "done"
            pg.wait_for_function("window.__calls.some((c) => c[0] === 'notify')", timeout=10000)
            note = [c for c in pg.evaluate("window.__calls") if c[0] == "notify"][0]
            assert note[1] == "✓ Export take-b.mp4" and note[2] == "Finished"
            pg.wait_for_function("window.__calls.some((c) => c[0] === 'progress' && c[1] === -1)", timeout=10000)
            pg.click("#jobDock .jp-close")  # the Jobs dock showed it; closed, the done chip stays bottom left
            pg.wait_for_selector(f'#floatDock .fl-chip.job.done[data-job="{jid}"]', timeout=5000)
            # the desktop app asks before quitting itself: the page adds no beforeunload prompt
            assert pg.evaluate(UNLOAD_ASKS) is False
            b.close()
    finally:
        srv.shutdown()
    assert not errs, errs
