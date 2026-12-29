"""Job windows close by themselves when their job ends well (job-autoclose.js): "Done ✓ — closing in 3s", then the window
closes and a toast keeps the result one click away (Show · Exports…). A failed job's window stays open with its report;
moving the mouse over the window (or Keep open) cancels the countdown; Preferences → Recording → "Close job windows when
done" (prefs.jobAutoClose, default on) turns it off.
"""
import json
import os
import shutil
import subprocess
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
SHOT = os.environ.get("KHORDEGIR_AUTOCLOSE_SHOT", "")  # optional: save a screenshot of the countdown here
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


@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_autoclose_helpers(tmp_path):
    subprocess.run(["node", "--check", str(LIVE_UI / "job-autoclose.js")], check=True)
    cjs = tmp_path / "job-autoclose.cjs"
    shutil.copy(LIVE_UI / "job-autoclose.js", cjs)
    script = r"""
    const A = require(process.argv[1]);
    const ok = (j) => A.isSuccess(j);
    console.log(JSON.stringify({ t3: A.countdownText(3), t0: A.countdownText(0), secs: A.SECONDS,
      done: ok({ status: "done", results: [{ code: 0 }], chain: [{ status: "done" }] }),
      failed: ok({ status: "failed" }), running: ok({ status: "running" }), stopped: ok({ status: "done", stopped: true }),
      cancelled: ok({ status: "done", cancelled: true }), optFailed: ok({ status: "done", results: [{ code: 0 }, { code: 2 }] }),
      warn: ok({ status: "done", warning: "the upload stopped" }), none: ok(null), on: A.enabled() }));
    """
    r = subprocess.run(["node", "-e", script, str(cjs)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout)
    assert o["t3"] == "Done ✓ — closing in 3s" and o["t0"] == "Done ✓ — closing…" and 3 <= o["secs"] <= 4
    assert o["done"] is True and o["on"] is True
    assert not any(o[k] for k in ("failed", "running", "stopped", "cancelled", "optFailed", "warn", "none"))


def _fake(tmp_path, monkeypatch):
    """`python -m khordegir …` stand-in: sleeps `sleep-N` seconds, exits 1 when given `fail`."""
    sh = tmp_path / "fake-python.sh"
    sh.write_text("#!/bin/sh\ns=0; f=0\nfor a; do case $a in sleep-*) s=${a#sleep-};; fail) f=1;; esac; done\n"
                  "echo working\nsleep $s\nif [ $f = 1 ]; then echo '✗ the encoder gave up'; exit 1; fi\necho '✓ done'\n")
    sh.chmod(0o755)
    monkeypatch.setattr(live_mod.sys, "executable", str(sh))


def _chain(jobs, tmp_path, name, secs=2, fail=False):
    args = ["finish", f"name-{name}", f"sleep-{secs}"] + (["fail"] if fail else [])
    steps = [{"label": f"finish {name}", "args": args, "required": True}]
    extra = {"export": {"out": str(tmp_path / f"{name}.mp4"), "outName": f"{name}.mp4", "projectName": "proj"}}
    return jobs.start_chain(steps, tmp_path, extra, title=f"Finish {name}")


@posix
@needs_browser
def test_job_windows_close_when_done_stay_when_failed_and_hover_keeps_them(tmp_path, monkeypatch):
    _fake(tmp_path, monkeypatch)
    proj = tmp_path / "proj"
    shutil.copytree(EXAMPLE, proj, ignore=shutil.ignore_patterns("out", "recordings"))
    app = LiveApp(proj)
    app.recorder.folder.mkdir(parents=True, exist_ok=True)
    app.jobs.lanes.configure("export", parallel=True)  # every job runs at once: no queue in the way
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    errs = []
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(args=["--no-proxy-server"])
            pg = br.new_page(viewport={"width": 1400, "height": 900})
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && window.studio.ready && window.KhJobs && window.KhAutoClose", timeout=30000)
            pg.mouse.move(5, 300)  # out of every job window

            def opened(jid):
                pg.evaluate("(id) => window.KhJobs.open(id)", jid)
                win = f'dialog.jobwin[data-job="{jid}"]'
                pg.wait_for_selector(win + "[open]", timeout=10000)
                return win

            # 1. success: countdown, then it closes; the toast keeps it reachable (Show reopens it)
            ok = _chain(app.jobs, tmp_path, "good", secs=3)
            win = opened(ok)
            assert app.jobs.get(ok)["status"] == "running"
            pg.wait_for_selector(win + " .jac-bar", timeout=15000)
            assert "closing in" in pg.inner_text(win + " .jac-bar") and pg.is_visible(win + " .jac-keep")
            if SHOT:
                pg.screenshot(path=SHOT)
            t0 = time.time()
            pg.wait_for_selector(win, state="hidden", timeout=8000)
            assert 1.5 < time.time() - t0 < 6
            assert pg.evaluate(f"!document.querySelector('{win}').open")
            pg.wait_for_selector(".jac-toast", timeout=3000)
            assert "good.mp4" in pg.inner_text(".jac-toast")
            pg.click(".jac-toast .jac-t-act:has-text('Show')")
            pg.wait_for_selector(win + "[open]", timeout=10000)
            time.sleep(4.5)  # reopened on a finished job: no new countdown, it stays
            assert pg.evaluate(f"document.querySelector('{win}').open") and pg.locator(win + " .jac-bar").count() == 0
            pg.click(win + " .jw-close")

            # 2. failure: no countdown, it stays open with its report
            bad = _chain(app.jobs, tmp_path, "bad", secs=2, fail=True)
            win = opened(bad)
            assert _until(lambda: app.jobs.get(bad)["status"] == "failed", 15)
            pg.wait_for_selector(win + " .jw-error:not([hidden])", timeout=10000)
            time.sleep(5)
            assert pg.evaluate(f"document.querySelector('{win}').open")
            assert pg.locator(win + " .jac-bar").count() == 0
            pg.click(win + " .jw-close")

            # 3. hover cancels: the mouse moves over the window during the countdown → "kept open"
            hov = _chain(app.jobs, tmp_path, "hover", secs=2)
            win = opened(hov)
            pg.wait_for_selector(win + " .jac-bar", timeout=15000)
            pg.hover(win + " .jw-sub")
            pg.mouse.move(*_center(pg, win), steps=3)
            pg.wait_for_selector(win + " .jac-bar.kept", timeout=3000)
            assert "kept open" in pg.inner_text(win + " .jac-bar")
            pg.mouse.move(5, 300)
            time.sleep(5)
            assert pg.evaluate(f"document.querySelector('{win}').open")
            pg.click(win + " .jw-close")

            # 4. Preferences → Recording → Close job windows when done: off = it stays
            pg.evaluate("() => document.querySelector('[data-act=prefs][data-tab=recording]').click()")
            pg.wait_for_selector("#dlgPrefs[open] #pJobAutoClose", state="visible", timeout=5000)
            assert pg.is_checked("#pJobAutoClose")  # default on
            pg.uncheck("#pJobAutoClose")
            pg.click("#prefsSave")
            assert pg.evaluate("window.studio.prefs().jobAutoClose") is False and not pg.evaluate("window.KhAutoClose.enabled()")
            pg.mouse.move(5, 300)
            off = _chain(app.jobs, tmp_path, "off", secs=2)
            win = opened(off)
            assert _until(lambda: app.jobs.get(off)["status"] == "done", 15)
            time.sleep(5)
            assert pg.evaluate(f"document.querySelector('{win}').open") and pg.locator(win + " .jac-bar").count() == 0
            br.close()
    finally:
        app.jobs.stop_all()
        srv.shutdown()
    assert not errs, errs


def _center(pg, sel):
    b = pg.locator(sel).bounding_box()
    return b["x"] + b["width"] / 2, b["y"] + b["height"] / 2


@needs_browser
def test_export_panel_closes_when_its_export_is_done_and_the_toast_keeps_the_file(tmp_path):
    proj = tmp_path / "science-kit"
    shutil.copytree(EXAMPLE, proj, ignore=shutil.ignore_patterns("out", "recordings"))
    app = LiveApp(proj)
    app.recorder.folder.mkdir(parents=True, exist_ok=True)
    jid = "studio-autoclose1"
    job = {"id": jid, "status": "running", "output": "", "code": None, "started": time.time() - 5, "step": 1, "steps": 1,
           "label": "Finish → MP4", "results": [], "title": "Finish → MP4", "chain": [{"label": "Finish → MP4", "status": "running"}],
           "inner": {"chain": 1, "overall": 60, "eta": 9, "steps": [{"name": "encode", "label": "Encode", "status": "running", "pct": 60}]},
           "progress": {"step": "encode", "pct": 60, "eta": 9}, "spec": {"steps": [{"args": ["finish"]}], "cwd": str(tmp_path)},
           "export": {"job": jid, "out": str(app.recorder.folder / "take-z.mp4"), "outName": "take-z.mp4", "recording": "take-z.webm",
                      "music": False, "publish": None}}
    app.jobs.jobs[jid] = job
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    errs = []
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(args=["--no-proxy-server"])
            pg = br.new_page(viewport={"width": 1400, "height": 900})
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && window.studio.ready", timeout=30000)
            pg.mouse.move(5, 300)
            pg.keyboard.press("Control+Shift+E")  # Export… follows the running export
            pg.wait_for_selector("#dlgExport[open] #exProgress:not([hidden])", timeout=10000)
            pg.wait_for_function("document.querySelector('#exJob').textContent.includes('Encode')", timeout=10000)
            job.update(status="done", finished=time.time(), code=0, output="✓ take-z.mp4\n")
            job["chain"][0]["status"] = "done"
            job["results"].append({"label": "Finish → MP4", "code": 0})
            pg.wait_for_selector("#dlgExport .jac-bar", timeout=10000)
            assert "closing in" in pg.inner_text("#dlgExport .jac-bar")
            assert "take-z.mp4" in pg.inner_text("#exResult")
            pg.wait_for_selector("#dlgExport", state="hidden", timeout=8000)
            pg.wait_for_selector(".jac-toast", timeout=3000)
            t = pg.inner_text(".jac-toast")
            assert "Exported take-z.mp4" in t and "Play" in t and "Show" in t and "Exports" in t
            assert "/recordings/take-z.mp4" in pg.get_attribute(".jac-toast a.jac-t-act", "href")
            # Show: the job's own window, with the file
            pg.click(".jac-toast .jac-t-act:has-text('Show')")
            pg.wait_for_selector(f'dialog.jobwin[data-job="{jid}"][open]', timeout=10000)
            pg.wait_for_function(f"document.querySelector('dialog.jobwin[data-job=\"{jid}\"] .jw-result').textContent.includes('take-z.mp4')", timeout=10000)
            br.close()
    finally:
        srv.shutdown()
    assert not errs, errs
