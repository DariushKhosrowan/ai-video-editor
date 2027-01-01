"""The Jobs panel and the Export dialog while a job runs — layout that never gets in the way.

Owner's complaint: clicking "Jobs & queue" showed a huge job panel (steps + open log) that crushed the Export form into a
strip; fields could not be seen or edited, the floating pill sat on the log, the video behind could not be watched.

Now: the Export shows its job as a one-line strip (Details opens steps + log in their own capped scroll area), the form
keeps its room and stays editable; Jobs & queue is a compact non-modal panel of job cards (J opens / closes it, Esc closes
only the panel, never the job); floating panels are above the docks and the docks step out of their way; a panel can be
docked to a side and the stage makes room for it. Checked at 1366×768 and 1280×720.
"""
import json
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path

import pytest

from khordegir.live import LiveApp
from khordegir.project import PKG_DIR

ROOT = Path(__file__).resolve().parents[1]
LIVE_UI = PKG_DIR / "live_ui"
EXAMPLE = ROOT / "examples" / "science-kit"
SHOTS = os.environ.get("KHORDEGIR_JOBS_SHOTS", "")  # optional: a folder for screenshots
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
needs_browser = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")

STEPS = ["Finish → MP4", "Time chapters", "Pre-flight", "Duplicate check", "Upload", "Captions", "Thumbnail", "Playlist", "Schedule", "YouTube processing"]


@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_layout_helpers(tmp_path):
    for f in ("float-window.js", "job-windows.js"):
        subprocess.run(["node", "--check", str(LIVE_UI / f)], check=True)
    fw, jw = tmp_path / "fw.cjs", tmp_path / "jw.cjs"
    shutil.copy(LIVE_UI / "float-window.js", fw)
    shutil.copy(LIVE_UI / "job-windows.js", jw)
    script = r"""
    const F = require(process.argv[1]), J = require(process.argv[2]);
    const panel = { x: 500, y: 52, w: 820, h: 700 };
    const out = {
      hit: F.overlaps({ x: 16, y: 700, w: 260, h: 40 }, { x: 200, y: 52, w: 820, h: 700 }),
      miss: F.overlaps({ x: 16, y: 700, w: 260, h: 40 }, panel),
      touch: F.overlaps({ x: 0, y: 0, w: 10, h: 10 }, { x: 10, y: 0, w: 10, h: 10 }),
      // the dock's own corner (bottom right) is covered by the panel: the bottom-left corner is free
      spot: F.freeSpot(null, 340, 44, [{ x: 900, y: 52, w: 466, h: 716 }], 1366, 768, []),
      // the whole width is covered at the bottom: the top-left corner under the menu bar
      spot2: F.freeSpot(null, 340, 44, [{ x: 0, y: 300, w: 1366, h: 468 }, { x: 800, y: 40, w: 566, h: 300 }], 1366, 768, []),
      none: F.freeSpot(null, 340, 44, [{ x: 0, y: 0, w: 1366, h: 768 }], 1366, 768, []),
      counts: J.counts([{ state: "running" }, { state: "queued" }, { state: "done" }, { state: "failed" }, { state: "stopped" }, { state: "paused" }]),
    };
    console.log(JSON.stringify(out));
    """
    r = subprocess.run(["node", "-e", script, str(fw), str(jw)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout)
    assert o["hit"] is True and o["miss"] is False and o["touch"] is False
    assert o["spot"] == {"x": 16, "y": 768 - 44 - 16, "w": 340, "h": 44}
    assert o["spot2"] == {"x": 16, "y": 48, "w": 340, "h": 44}
    assert o["none"] is None
    assert o["counts"] == {"all": 6, "active": 3, "done": 1, "failed": 2}


def _app(tmp_path):
    proj = tmp_path / "science-kit"
    shutil.copytree(EXAMPLE, proj, ignore=shutil.ignore_patterns("out", "recordings"))
    app = LiveApp(proj)
    app.recorder.folder.mkdir(parents=True, exist_ok=True)
    jid = "studio-layout1"
    log = "\n".join(f"[{i:04d}] ffmpeg frame={i * 30} fps=58 size={i * 512}kB speed=1.9x" for i in range(300))
    job = {"id": jid, "status": "running", "output": log, "code": None, "started": time.time() - 95, "step": 1, "steps": 2,
           "label": "Finish → MP4", "results": [], "title": "Finish → MP4",
           "chain": [{"label": "Finish → MP4", "status": "running"}, {"label": "Upload + schedule", "status": "pending"}],
           "inner": {"chain": 1, "overall": 59, "eta": 71, "steps": [{"name": f"s{i}", "label": x, "status": "running" if i == 0 else "pending",
                                                                      "pct": 59 if i == 0 else None} for i, x in enumerate(STEPS)]},
           "progress": {"step": "s0", "pct": 59, "eta": 71}, "spec": {"steps": [{"args": ["finish"]}], "cwd": str(tmp_path)},
           "export": {"job": jid, "out": str(app.recorder.folder / "long-name-take.mp4"), "outName": "long-name-take.mp4",
                      "recording": "take-1.webm", "music": True, "publish": {"when": "slot"}}}
    app.jobs.jobs[jid] = job
    return app, jid, job


def _box(pg, sel):
    return pg.evaluate("(s) => { const e = document.querySelector(s); if (!e || !e.getClientRects().length) return null;"
                       " const b = e.getBoundingClientRect(); return { x: b.left, y: b.top, w: b.width, h: b.height }; }", sel)


def _overlap(a, b):
    return bool(a and b and a["x"] < b["x"] + b["w"] - 2 and b["x"] < a["x"] + a["w"] - 2 and a["y"] < b["y"] + b["h"] - 2 and b["y"] < a["y"] + a["h"] - 2)


def _shot(pg, name):
    if SHOTS:
        Path(SHOTS).mkdir(parents=True, exist_ok=True)
        pg.screenshot(path=str(Path(SHOTS) / name))


def _later(pg):
    try:
        pg.locator("button:text-is('Later')").first.click(timeout=2500)
    except Exception:  # noqa: BLE001 — the welcome card is not always there
        pass


@needs_browser
@pytest.mark.parametrize("vw,vh", [(1366, 768), (1280, 720)])
def test_export_form_stays_usable_while_its_job_runs_and_the_jobs_panel_stays_out_of_the_way(tmp_path, vw, vh):
    app, jid, job = _app(tmp_path)
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    errs = []
    beat = lambda: app.state.snapshot()["beat"]  # noqa: E731
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(args=["--no-proxy-server"])
            pg = br.new_page(viewport={"width": vw, "height": vh})
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && window.studio.ready && window.KhJobs && window.KhFloat", timeout=30000)
            _later(pg)
            pg.mouse.move(5, 300)
            pg.keyboard.press("Control+Shift+E")  # Export… follows the running export
            pg.wait_for_selector("#dlgExport[open] #exProgress:not([hidden])", timeout=10000)
            pg.wait_for_function("document.querySelector('#exSLine').textContent.includes('Finish')", timeout=10000)
            dlg = _box(pg, "#dlgExport")

            def form_ok():
                grid, menu, prog = _box(pg, "#dlgExport .ex-grid"), _box(pg, "#dlgExport .ex-menu"), _box(pg, "#exProgress")
                assert grid["h"] >= 200, grid                       # the form keeps its room
                assert menu["y"] + menu["h"] <= dlg["y"] + dlg["h"] + 1, (menu, dlg)  # Export / Reset stay on screen
                assert prog["y"] >= grid["y"] + grid["h"] - 1      # the job sits under the form, not over it
                assert pg.is_visible("#exGo")

            # 1. collapsed strip: one line with %, step, ETA, Pause, Details, Jobs — no step list, no log
            assert pg.is_visible("#exSPause") and pg.is_visible("#exSDetails") and pg.is_visible("#exSJobs")
            assert "29%" in pg.inner_text("#exSPct") and "ETA" in pg.inner_text("#exSEta")
            assert not pg.is_visible("#exPBody") and _box(pg, "#exProgress")["h"] < 140
            form_ok()
            _shot(pg, f"after-export-{vw}x{vh}.png")
            # a field is editable while the job runs (it applies to the next export)
            assert pg.is_visible("#exNextNote") and "next" in pg.inner_text("#exNextNote")
            pg.locator("#exName").scroll_into_view_if_needed()
            pg.fill("#exName", "next-one")
            assert pg.input_value("#exName") == "next-one"
            nb, gb = _box(pg, "#exName"), _box(pg, "#dlgExport .ex-grid")
            assert gb["y"] - 1 <= nb["y"] and nb["y"] + nb["h"] <= gb["y"] + gb["h"] + 1  # really on screen, inside the form

            # 2. Details: steps + log in their own scroll area, capped; the form still has its room
            pg.click("#exSDetails")
            pg.wait_for_selector("#exPBody", state="visible")
            assert "Upload" in pg.inner_text("#exJob") and "YouTube processing" in pg.inner_text("#exJob")
            form_ok()
            pb = pg.evaluate("() => { const e = document.querySelector('#exPBody'); return { sh: e.scrollHeight, ch: e.clientHeight, ov: getComputedStyle(e).overflowY }; }")
            assert pb["ov"] == "auto"
            _shot(pg, f"after-export-details-{vw}x{vh}.png")
            assert pg.evaluate("localStorage.getItem('kh.export.details')") == "1"  # remembered
            pg.click("#exSDetails")

            # 3. nothing floats on top of the panel: the docks step aside (or go under it)
            time.sleep(0.5)
            for dock in ("#floatDock", "#jobDock"):
                b = _box(pg, dock)
                if b and _overlap(b, dlg):
                    z = pg.evaluate("(s) => [+getComputedStyle(document.querySelector(s)).zIndex, +getComputedStyle(document.querySelector('#dlgExport')).zIndex]", dock)
                    assert z[0] < z[1], (dock, b, dlg, z)

            # 4. the Jobs panel: J opens it — not modal, job cards, no duplicates (Jobs dock + pill step aside)
            pg.mouse.click(5, vh // 2)  # focus back on the Studio
            pg.keyboard.press("j")
            pg.wait_for_selector(f'#dlgQueue[open] .q-row[data-id="{jid}"]', timeout=10000)
            assert pg.evaluate("!document.querySelector('#dlgQueue').matches(':modal')")
            row = f'#qBody .q-row[data-id="{jid}"]'
            assert "long-name-take.mp4" in pg.inner_text(row) and "29%" in pg.inner_text(row) and "ETA" in pg.inner_text(row)
            assert pg.is_visible(row + ' [data-a="pause"]') and pg.is_visible(row + ' [data-a="cancel"]')
            assert not pg.is_visible(row + " .q-log")                       # the log is folded
            assert not pg.is_visible("#jobDock") and not pg.is_visible("#floatDock .fl-queue")
            qb = _box(pg, "#dlgQueue")
            assert qb["w"] <= 480 and qb["y"] >= 40                           # compact, under the menu bar
            pg.click(row + ' [data-a="log"]')
            pg.wait_for_function(f"document.querySelector('{row} .q-log pre').textContent.includes('ffmpeg')", timeout=10000)
            lg = pg.evaluate(f"() => {{ const e = document.querySelector('{row} .q-log pre'); return {{ ch: e.clientHeight, sh: e.scrollHeight }}; }}")
            assert lg["ch"] <= 190 and lg["sh"] > lg["ch"]                      # its own scroll area
            # the panel you click comes to the front
            pg.click("#exSTitle")
            assert pg.evaluate("+getComputedStyle(document.querySelector('#dlgExport')).zIndex > +getComputedStyle(document.querySelector('#dlgQueue')).zIndex")
            # J again while Export covers it: brought forward (not closed)
            pg.keyboard.press("j")
            assert pg.evaluate("document.querySelector('#dlgQueue').open")
            assert pg.evaluate("+getComputedStyle(document.querySelector('#dlgQueue')).zIndex > +getComputedStyle(document.querySelector('#dlgExport')).zIndex")
            _shot(pg, f"after-jobs-{vw}x{vh}.png")
            # Esc closes the panel, never the job; the Studio keeps its keys
            pg.click("#qTitle")
            pg.keyboard.press("Escape")
            pg.wait_for_selector("#dlgQueue", state="hidden", timeout=5000)
            assert app.jobs.get(jid)["status"] == "running" and pg.evaluate("document.querySelector('#dlgExport').open")
            pg.mouse.click(5, vh // 2)
            b0 = beat()
            pg.keyboard.press("ArrowRight")
            end = time.time() + 5
            while beat() != b0 + 1 and time.time() < end:
                time.sleep(0.05)
            assert beat() == b0 + 1

            # 5. dock Export to the right: the stage makes room — the video is not covered
            pg.click("#dlgExport .fl-dockbtn")
            pg.wait_for_selector("#dlgExport.docked-right", timeout=3000)
            time.sleep(0.4)
            ex = _box(pg, "#dlgExport")
            st = _box(pg, "#stageArea")
            assert abs(ex["x"] + ex["w"] - vw) <= 1 and ex["h"] >= vh - 42
            assert st["x"] + st["w"] <= ex["x"] + 1, (st, ex)                # side by side, nothing under the panel
            form_ok_d = _box(pg, "#dlgExport .ex-grid")
            assert form_ok_d["h"] >= 200
            assert pg.evaluate("window.studio.prefs().floatWin.export.dock") == "right"  # remembered
            _shot(pg, f"after-docked-{vw}x{vh}.png")
            # pulled by its title bar it floats again
            hb = _box(pg, "#exHead")
            pg.mouse.move(hb["x"] + 60, hb["y"] + 15)
            pg.mouse.down()
            pg.mouse.move(hb["x"] - 300, hb["y"] + 80, steps=8)
            pg.mouse.up()
            assert not pg.evaluate("document.querySelector('#dlgExport').classList.contains('docked')")
            assert not pg.evaluate("document.body.classList.contains('kh-dock-r')")
            br.close()
    finally:
        srv.shutdown()
    assert not errs, errs


@needs_browser
def test_dock_pill_clicks_land_while_jobs_tick(tmp_path):
    """The pill is not rebuilt on every job tick (a rebuilt node under the pointer swallowed the click)."""
    app, jid, job = _app(tmp_path)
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
            pg.wait_for_function("window.studio && window.studio.ready && window.KhFloat", timeout=30000)
            _later(pg)
            pg.wait_for_selector("#floatDock .fl-queue", timeout=15000)
            pg.evaluate("() => { window.__pill = document.querySelector('#floatDock .fl-queue'); }")
            time.sleep(3.5)  # several ticks of the running job
            assert pg.evaluate("window.__pill === document.querySelector('#floatDock .fl-queue') && window.__pill.isConnected")
            pg.click("#floatDock .fl-queue", timeout=5000)  # Playwright's "stable element" check passes
            pg.wait_for_selector(f'#dlgQueue[open] .q-row[data-id="{jid}"]', timeout=10000)
            br.close()
    finally:
        srv.shutdown()
    assert not errs, errs
