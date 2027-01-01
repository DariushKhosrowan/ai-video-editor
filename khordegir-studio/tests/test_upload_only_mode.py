"""Upload-only mode (View → Upload-only mode, or offered while only uploads run): the Studio pauses everything but the
jobs — stage + next-beat thumbnail unloaded, devices released, keys ignored, job progress read every 3 s — under a small
"Uploading… N jobs" screen; Resume app restores everything exactly. The desktop side (window throttling, the parked
recording stage, the suspension blocker) is tested in desktop/test/powermode.test.js.
The browser tests need Playwright + Chromium; they are skipped otherwise.
"""
import json
import os
import shutil
import threading
import time
from pathlib import Path

import pytest

from khordegir import live as live_mod
from khordegir.live import LiveApp
from khordegir.project import PKG_DIR

ROOT = Path(__file__).resolve().parents[1]
LIVE_UI = PKG_DIR / "live_ui"
EXAMPLE = ROOT / "examples" / "science-kit"
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
needs_browser = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")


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
        time.sleep(0.05)


def _project(tmp_path):
    proj = tmp_path / "science-kit"
    shutil.copytree(EXAMPLE, proj, ignore=shutil.ignore_patterns("out", "recordings"))
    app = LiveApp(proj)
    app.recorder.folder.mkdir(parents=True, exist_ok=True)
    return app


def _serve(app):
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def _upload_job(jid, title="ep1.mp4", lane_cmd="publish"):
    """A running job as the Studio server keeps it (no process): an export's last step, the YouTube upload."""
    return {"id": jid, "status": "running", "output": "", "started": time.time(), "step": 1, "steps": 1, "label": "Upload",
            "title": "Upload " + title, "chain": [{"label": "Upload to YouTube", "status": "running"}],
            "inner": {"chain": 1, "overall": 40, "eta": 120, "steps": [{"name": "upload", "label": "Upload to YouTube", "status": "running"}]},
            "progress": {"step": "upload", "pct": 40, "eta": 120, "overall": 40},
            "spec": {"steps": [{"args": [lane_cmd, "x"]}], "cwd": "."},
            "export": {"outName": title, "out": title, "publish": {"when": "now"} if lane_cmd == "publish" else None}}


# ------------------------------------------------------------------ static
def test_markup_wiring_and_feature_row():
    html = (LIVE_UI / "studio.html").read_text(encoding="utf-8")
    for el in ("powerOffer", "bPowerOn", "bPowerNo", "powerScreen", "pwJobs", "pwResume", "pwQueue"):
        assert f'id="{el}"' in html, el
    assert 'data-act="uploadOnly"' in html and 'data-feature="view.upload_only"' in html
    js = (LIVE_UI / "studio.js").read_text(encoding="utf-8")
    assert "window.KhPower" in js and "desk.powerMode(true)" in js and "desk.powerMode(false)" in js
    assert "KhPower.pollMs(" in (LIVE_UI / "job-panel.js").read_text(encoding="utf-8")
    assert "KhPower.on" in (LIVE_UI / "live-sync.js").read_text(encoding="utf-8")
    feats = json.loads((LIVE_UI / "studio-features.json").read_text(encoding="utf-8"))["features"]
    assert any(f["id"] == "upload_only_mode" for f in feats)
    pre = (ROOT.parent / "desktop" / "preload.js").read_text(encoding="utf-8")
    main = (ROOT.parent / "desktop" / "main.js").read_text(encoding="utf-8")
    assert "powerMode:" in pre and '"kd:power-mode"' in pre and '"kd:power-mode"' in main and "powerSaveBlocker" in main


# uploads run at a low CPU priority whatever the mode (the queue renices every upload-lane process)
def test_uploads_run_at_low_cpu_priority():
    src = (PKG_DIR / "live.py").read_text(encoding="utf-8")
    assert 'lane_of(args) == "upload"' in src and "_renice(p.pid, LOW_NICE)" in src
    assert live_mod.lane_of(["publish", "x"]) == "upload"


# ------------------------------------------------------------------ the browser
SHIM = """
  window.__power = []; window.__polls = [];
  const f0 = window.fetch.bind(window);
  window.fetch = (u, o) => { try { const s = String(u && u.url || u); if (s.includes('/live/run/')) window.__polls.push([Date.now(), /job-panel[.]js/.test(new Error().stack) ? 'dock' : 'other']); } catch (_) {} return f0(u, o); };
  window.khordegirDesktop = { platform: "linux", caps: async () => ({ ok: false, error: "test" }), projectOpened: async () => ({}),
    jobProgress: () => {}, notify: () => {}, reportError: () => {}, onWindowState: () => {}, recorder: {},
    powerMode: async (on) => { window.__power.push(on); return { ok: true, on }; } };
"""


def _polls_in(pg, secs):
    """How many times the job dock (job-panel.js) read the running job in ``secs``, and the shortest gap between two
    reads of any one reader (ms; the Export panel watching the same job reads it on its own)."""
    t0 = pg.evaluate("Date.now()")
    pg.wait_for_timeout(int(secs * 1000))
    rows = pg.evaluate(f"window.__polls.filter((p) => p[0] >= {t0})")
    gaps = []
    for src in {r[1] for r in rows}:
        ts = [r[0] for r in rows if r[1] == src]
        gaps += [b - a for a, b in zip(ts, ts[1:])]
    return len([r for r in rows if r[1] == "dock"]), min(gaps or [0])


@needs_browser
def test_upload_only_mode_pauses_everything_but_the_jobs_and_resume_restores_it(tmp_path):
    app = _project(tmp_path)
    jid = "studio-up1"
    app.jobs.jobs[jid] = _upload_job(jid)
    srv, base = _serve(app)
    beat = lambda: app.state.snapshot()["beat"]  # noqa: E731
    errs = []
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(args=["--no-proxy-server"])
            pg = br.new_page(viewport={"width": 1400, "height": 900})
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.add_init_script(SHIM)
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && window.studio.ready", timeout=30000)
            pg.wait_for_function(f"window.KhFloat.jobs.has('{jid}')", timeout=10000)
            fast, gap = _polls_in(pg, 3)  # (before the thumbnail page loads: headless software GL slows the page down)
            assert fast >= 4 and gap < 1500, f"normal mode reads a running job every ~0.5 s ({fast} in 3 s, gap {gap})"
            # View → Next-beat thumbnail on
            pg.evaluate("(() => { const c = document.getElementById('mThumb'); c.checked = true; c.dispatchEvent(new Event('change')); })()")
            pg.wait_for_function("(document.getElementById('thNext').getAttribute('src') || '').includes('/stage?thumb=1')", timeout=10000)
            stage0 = pg.get_attribute("#stageFrame", "src")
            thumb0 = pg.get_attribute("#thNext", "src")
            assert "/stage?studio=1" in stage0

            # View → Upload-only mode
            pg.click(".menu[data-menu=view] .mtop")
            pg.click("[data-feature='view.upload_only']")
            pg.wait_for_selector("#powerScreen:not([hidden])", timeout=5000)
            assert pg.evaluate("window.KhPower.on") is True
            assert pg.get_attribute("#stageFrame", "src") == "about:blank"  # stage unloaded
            assert not pg.get_attribute("#thNext", "src")  # thumbnail unloaded
            assert pg.evaluate("document.body.classList.contains('power-save')")
            assert pg.evaluate("window.__power") == [True]  # the desktop app was told
            pg.wait_for_function("document.getElementById('pwJobs').textContent.includes('Uploading… 1 job')", timeout=10000)
            assert "ep1.mp4" in pg.inner_text("#pwJobs")
            assert pg.is_visible("#jobDock") or pg.is_visible(f'#floatDock [data-job="{jid}"]')  # the job stays above the screen
            # job progress every 3 s instead of twice a second
            pg.wait_for_timeout(600)
            slow, gap = _polls_in(pg, 7)
            assert 2 <= slow <= 3 and gap >= 2900, f"upload-only mode reads the job every 3 s ({slow} in 7 s, shortest gap {gap} ms)"
            # recording and slide keys are ignored; the clock stops
            b0 = beat()
            pg.keyboard.press("ArrowRight"); pg.keyboard.press("r"); pg.keyboard.press("2")
            pg.wait_for_timeout(500)
            assert beat() == b0 and pg.evaluate("!window.studio.rec")
            t1 = pg.inner_text("#timer"); pg.wait_for_timeout(1300)
            assert pg.inner_text("#timer") == t1
            # Jobs & queue… opens over the screen
            pg.click("#pwQueue")
            pg.wait_for_selector(f'#qBody .q-row[data-id="{jid}"]', timeout=10000)
            pg.keyboard.press("Escape")
            pg.evaluate("document.querySelectorAll('dialog[open]').forEach((d) => d.close())")

            # Resume app: everything exactly as before
            pg.click("#pwResume")
            pg.wait_for_selector("#powerScreen", state="hidden", timeout=5000)
            assert pg.evaluate("window.KhPower.on") is False and pg.evaluate("window.__power") == [True, False]
            assert pg.get_attribute("#stageFrame", "src") == stage0
            pg.wait_for_function(f"document.getElementById('thNext').getAttribute('src') === {json.dumps(thumb0)}", timeout=5000)
            assert not pg.evaluate("document.body.classList.contains('power-save')")
            pg.keyboard.press("ArrowRight")
            assert _until(lambda: beat() == b0 + 1)
            assert pg.evaluate("window.KhPower.pollMs(500)") == 500  # fast progress again
            br.close()
    finally:
        srv.shutdown()
    assert not errs, errs


@needs_browser
def test_offered_when_only_uploads_run_and_idle_not_now_snoozes(tmp_path):
    app = _project(tmp_path)
    jid = "studio-up2"
    app.jobs.jobs[jid] = _upload_job(jid, "ep2.mp4")
    srv, base = _serve(app)
    errs = []
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(args=["--no-proxy-server"])
            pg = br.new_page(viewport={"width": 1400, "height": 900})
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.add_init_script(SHIM)
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && window.studio.ready", timeout=30000)
            pg.wait_for_function(f"window.KhFloat.jobs.has('{jid}')", timeout=10000)
            # not idle yet (3 min): no offer
            assert pg.evaluate("window.studio.powerSuggest()") is False and pg.is_hidden("#powerOffer")
            pg.evaluate("window.studio.powerIdleMs = 0")
            assert pg.evaluate("window.studio.powerSuggest()") is True and pg.is_visible("#powerOffer")
            # Not now: snoozed for 30 min
            pg.click("#bPowerNo")
            assert pg.is_hidden("#powerOffer") and pg.evaluate("window.studio.powerSuggest()") is False
            # a reload (snooze gone, still only the upload): accept the offer → the mode
            pg.reload(); pg.wait_for_function("window.studio && window.studio.ready", timeout=30000)
            pg.wait_for_function(f"window.KhFloat.jobs.has('{jid}')", timeout=10000)
            pg.evaluate("window.studio.powerIdleMs = 0")
            assert pg.evaluate("window.studio.powerSuggest()") is True
            pg.click("#bPowerOn")
            pg.wait_for_selector("#powerScreen:not([hidden])", timeout=5000)
            assert pg.get_attribute("#stageFrame", "src") == "about:blank"
            assert pg.evaluate("window.__power") == [True]
            br.close()
    finally:
        srv.shutdown()
    assert not errs, errs


@needs_browser
def test_export_running_beside_upload_is_not_offered(tmp_path):
    app = _project(tmp_path)
    app.jobs.jobs["studio-up3"] = _upload_job("studio-up3", "a.mp4")
    app.jobs.jobs["studio-ex3"] = _upload_job("studio-ex3", "b.mp4", lane_cmd="finish")
    srv, base = _serve(app)
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(args=["--no-proxy-server"])
            pg = br.new_page(viewport={"width": 1400, "height": 900})
            pg.add_init_script(SHIM)
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && window.studio.ready", timeout=30000)
            pg.wait_for_function("window.KhFloat.jobs.has('studio-ex3')", timeout=10000)
            pg.evaluate("window.studio.powerIdleMs = 0")
            assert pg.evaluate("window.studio.powerSuggest()") is False and pg.is_hidden("#powerOffer")
            # …but the menu item still works, and the screen says what runs
            pg.evaluate("window.KhPower.enter('')")
            pg.wait_for_function("document.getElementById('pwJobs').textContent.includes('2 jobs running (1 upload)')", timeout=10000)
            br.close()
    finally:
        srv.shutdown()
