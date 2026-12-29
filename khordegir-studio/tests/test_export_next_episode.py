"""Export… while another export / upload is still running (the previous episode of the playlist, or this one):
the panel opens a FRESH Export page for the open project's takes; the running job goes on in Jobs & queue."""
from __future__ import annotations

import threading

from tests.test_export_queue import _chain, _fake, _project, _until, needs_browser, posix  # noqa: F401

try:
    from playwright.sync_api import sync_playwright  # type: ignore
except ImportError:  # the browser tests are skipped then
    sync_playwright = None
from khordegir.live import LiveApp


def _open(app):
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


@posix
@needs_browser
def test_export_opens_fresh_while_the_previous_episode_exports(tmp_path, monkeypatch):
    _fake(tmp_path, monkeypatch)
    pa, pb = _project(tmp_path, "episode-1"), _project(tmp_path, "episode-2")
    app = LiveApp(pb)  # the new episode is open
    app.recorder.folder.mkdir(parents=True, exist_ok=True)
    old = _chain(app.jobs, tmp_path, "ep1", project="episode-1")
    app.jobs.get(old)["export"]["project"] = str(pa)
    srv, base = _open(app)
    errs = []
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(args=["--no-proxy-server"])
            pg = br.new_page(viewport={"width": 1400, "height": 900})
            pg.on("pageerror", lambda e: errs.append(str(e)))
            # the Studio was closed with Export… open (session restore): it must not adopt episode 1's export
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && window.studio.ready", timeout=30000)
            pg.wait_for_function(f"window.KhFloat.jobs.has('{old}')", timeout=10000)
            pg.evaluate("() => window.studio.openExport()")
            pg.wait_for_selector("#dlgExport[open]")
            assert pg.is_hidden("#exProgress"), "episode 1's progress must not fill episode 2's Export page"
            assert "Another export is running" not in (pg.get_attribute("#exGo", "title") or "")
            assert pg.is_visible("#exGo")
            assert app.jobs.get(old)["status"] == "running"
            br.close()
    finally:
        srv.shutdown()
        app.jobs.stop(old) if hasattr(app.jobs, "stop") else None
    assert not errs, errs


@posix
@needs_browser
def test_export_again_while_this_projects_export_runs_gives_a_new_page(tmp_path, monkeypatch):
    _fake(tmp_path, monkeypatch)
    p = _project(tmp_path, "episode-1")
    app = LiveApp(p)
    app.recorder.folder.mkdir(parents=True, exist_ok=True)
    job = _chain(app.jobs, tmp_path, "ep1", project="episode-1")
    app.jobs.get(job)["export"]["project"] = str(p)
    srv, base = _open(app)
    errs = []
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(args=["--no-proxy-server"])
            pg = br.new_page(viewport={"width": 1400, "height": 900})
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && window.studio.ready", timeout=30000)
            pg.wait_for_function(f"window.KhFloat.jobs.has('{job}')", timeout=10000)
            pg.wait_for_timeout(2500)  # boot adopts the running export after ready
            pg.evaluate("() => window.studio.openExport()")
            pg.wait_for_selector("#dlgExport[open]")
            # a reload adopted this project's running export: the panel follows it
            pg.wait_for_selector("#exProgress", state="visible", timeout=10000)
            # Export… again (the new take): a fresh page; the running one stays in Jobs & queue
            pg.evaluate("() => window.studio.openExport()")
            pg.wait_for_selector("#exProgress", state="hidden", timeout=10000)
            assert pg.evaluate(f"window.KhFloat.jobs.has('{job}')")
            assert app.jobs.get(job)["status"] == "running"
            br.close()
    finally:
        srv.shutdown()
    assert not errs, errs
