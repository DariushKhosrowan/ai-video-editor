"""Studio side of resumable jobs: the Export chain is a persisted steps.Job (listed after a Studio restart and resumed
from the failed step), the shared job panel (job-panel.js) model, and the Resume / Retry step / Start over buttons."""
import json
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path

import pytest

from khordegir import steps as st
from khordegir.live import Jobs
from khordegir.project import PKG_DIR

LIVE_UI = PKG_DIR / "live_ui"


def _wait(jobs, jid, timeout=60):
    end = time.time() + timeout
    while jobs.get(jid)["status"] == "running":
        assert time.time() < end
        time.sleep(0.05)
    return jobs.get(jid)


def test_chain_job_survives_a_studio_restart_and_resumes_at_the_failed_step(tmp_path):
    cwd = PKG_DIR.parent
    steps = [{"label": "List jobs", "args": ["jobs"], "required": True},
             {"label": "Resume a missing job", "args": ["resume", "no-such-job"], "required": True},
             {"label": "List again", "args": ["jobs", "--all"]}]
    j1 = Jobs()
    jid = j1.start_chain(steps, cwd, {"export": {"recording": "take-x.webm"}}, title="Finish → MP4")
    job = _wait(j1, jid)
    assert job["status"] == "failed" and [c["status"] for c in job["chain"]] == ["done", "failed", "blocked"]
    assert "Resume to continue" in job["output"]
    # Studio restarts: a new Jobs() finds the job on disk
    j2 = Jobs()
    un = j2.unfinished()
    assert un and un[0]["id"] == jid and "stopped at step 2/3" in un[0]["summary"]
    assert un[0]["label"].startswith("Resume Finish → MP4 for take-x.webm")
    jid2 = j2.resume(jid)  # Resume from failed step: step 1 is kept, step 2 runs again
    assert jid2 == jid
    job = _wait(j2, jid2)
    m = json.loads((st.config_dir() / "studio-jobs" / ".khordegir-jobs" / f"{jid}.json").read_text())
    assert m["steps"]["c1"]["skipped"] is True and m["steps"]["c2"]["status"] == "failed"
    assert job["chain"][0]["status"] == "done" and job["results"][0].get("kept")
    jid3 = j2.resume(jid, "restart")  # Start over: everything runs again
    job = _wait(j2, jid3)
    m = json.loads((st.config_dir() / "studio-jobs" / ".khordegir-jobs" / f"{jid}.json").read_text())
    assert not m["steps"]["c1"].get("skipped")


@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_job_panel_js_parses_and_models_progress(tmp_path):
    for f in ("job-panel.js", "studio.js"):
        subprocess.run(["node", "--check", str(LIVE_UI / f)], check=True)
    script = r"""
    const jp = require(process.argv[1]);
    const job = { id: "j", title: "Finish → MP4", status: "running", step: 1, steps: 2, started: Date.now()/1000 - 65,
      chain: [{label: "Finish → MP4", status: "running"}, {label: "Contact sheet", status: "pending"}],
      inner: { chain: 1, overall: 40, eta: 90, steps: [
        {name: "voice", label: "Podcast voice clean-up", status: "done", seconds: 12},
        {name: "visuals", label: "Re-render the slides crisp", status: "running", pct: 54},
        {name: "music", label: "Background music", status: "pending"}]},
      progress: { step: "visuals", pct: 54, done: 41, total: 76, unit: "beat", note: "beat 41/76", rate: 12.4, rate_unit: "fps", eta: 80 } };
    const m = jp.model(job);
    const out = { line: m.line, overall: Math.round(m.overall), eta: m.eta, rate: m.rate, n: m.steps.length,
      failed: jp.model(Object.assign({}, job, { status: "failed", inner: Object.assign({}, job.inner, { steps: job.inner.steps.map((s) => s.name === "visuals" ? Object.assign({}, s, { status: "failed", error: "boom" }) : s) }) })).line,
      time: jp.fmtTime(3725), mbs: jp.fmtRate(5 * 1048576, "B/s"), kbs: jp.fmtRate(48 * 1024, "B/s"), bs: jp.fmtRate(700, "B/s") };
    console.log(JSON.stringify(out));
    """
    cjs = tmp_path / "job-panel.cjs"  # the repo's package.json says "type": "module"; the panel is a classic script
    shutil.copy(LIVE_UI / "job-panel.js", cjs)
    r = subprocess.run(["node", "-e", script, str(cjs)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    assert out["line"] == "Step 2/4 · Re-render the slides crisp · beat 41/76 · 54%"
    assert out["overall"] == 20 and out["eta"] == 80 and out["rate"] == "12 fps" and out["n"] == 4
    assert out["failed"] == "✗ Stopped at step 2/4: Re-render the slides crisp"
    assert out["time"] == "1:02:05" and out["mbs"] == "5.00 MB/s" and out["kbs"] == "48.0 KB/s" and out["bs"] == "700 B/s"


try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False


@pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
def test_resume_buttons_in_the_browser(tmp_path):
    from khordegir.live import LiveApp
    deck = PKG_DIR.parent / "videos" / "english-convey-video1"
    if not (deck / "video.yaml").is_file():
        pytest.skip("deck not present")
    proj = tmp_path / deck.name
    shutil.copytree(deck, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings"))
    app = LiveApp(proj)
    steps = [{"label": "Finish → MP4 (test)", "args": ["resume", "no-such-job"], "required": True}]
    jid = app.jobs.start_chain(steps, PKG_DIR.parent, {"export": {"recording": "t.webm"}}, title="Finish → MP4")
    _wait(app.jobs, jid)
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    errs = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--no-proxy-server"])
        pg = b.new_page(viewport={"width": 1400, "height": 900})
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(base + "/studio")
        pg.wait_for_function("window.JobPanel", timeout=30000)
        pg.evaluate(f"window.JobPanel.track({json.dumps(jid)})")
        pg.wait_for_selector("#jobDock .jp-resume")
        assert pg.is_visible("#jobDock .jp-restart")
        assert "Stopped at step 1/1" in pg.inner_text("#jobDock .jp-line")
        before = app.jobs.get(jid)["started"]
        pg.click("#jobDock .jp-resume")
        assert _until(lambda: app.jobs.get(jid)["started"] > before)
        _wait(app.jobs, jid)
        pg.click("#jobDock .jp-toggle")  # collapsed: the mini bar
        assert pg.is_visible("#jobDock .jp-mini")
        b.close()
    srv.shutdown()
    assert not errs, errs


def _until(fn, timeout=10.0):
    end = time.time() + timeout
    while not fn():
        if time.time() > end:
            return False
        time.sleep(0.05)
    return True
