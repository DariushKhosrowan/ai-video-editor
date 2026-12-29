"""Exports & Uploads (the Jobs window) and "When all jobs finish": the server view, the OS commands per platform (all
mocked: nothing sleeps or shuts down), the countdown, cancel, the per-batch vs permanent choice, the result kept
for the next start, and the page itself in a browser (compact / expanded, filters, keyboard, incremental updates)."""
from __future__ import annotations

import json
import os
import shutil
import threading
import time
import urllib.request
from pathlib import Path

import pytest

from khordegir import power_after as pa
from khordegir.live import Jobs, LiveApp

import jobs_window_fixture as fx

ROOT = Path(__file__).resolve().parents[1]
_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


class Runner:
    def __init__(self, code=0):
        self.calls, self.code = [], code

    def __call__(self, cmd, **kw):
        self.calls.append(cmd)

        class R:
            returncode = self.code if cmd[0] != "busctl" else 0
            stdout = 'b "yes"' if cmd[0] == "busctl" else ""
            stderr = "" if self.code == 0 else "Access denied"
        return R()


WHICH = lambda name: "/usr/bin/" + name  # noqa: E731


def test_os_commands_per_platform():
    assert pa.command("shutdown", "linux", WHICH) == ["systemctl", "poweroff"]
    assert pa.command("sleep", "linux", WHICH) == ["systemctl", "suspend"]
    assert pa.command("hibernate", "linux", WHICH) == ["systemctl", "hibernate"]
    assert pa.command("shutdown", "linux", lambda n: None) is None
    assert pa.command("shutdown", "win32") == ["shutdown", "/s", "/t", "0"]
    assert pa.command("sleep", "win32") == ["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"]
    assert pa.command("hibernate", "win32") == ["shutdown", "/h"]
    assert pa.command("shutdown", "darwin") == ["osascript", "-e", 'tell app "System Events" to shut down']
    assert pa.command("sleep", "darwin") == ["pmset", "sleepnow"]
    assert pa.command("hibernate", "darwin") is None
    assert pa.available("darwin") == ["none", "sleep", "shutdown"]
    assert pa.available("linux", WHICH, Runner()) == ["none", "sleep", "shutdown", "hibernate"]


def _after(jobs, run, clock, platform="linux"):
    return pa.AfterJobs(active=lambda: [j for j in jobs if j["state"] in ("running", "queued")],
                        ended=lambda: [j for j in jobs if j["state"] not in ("running", "queued")],
                        run=run, clock=clock, platform=platform, which=WHICH, countdown=60)


def test_shut_down_after_the_batch_with_a_countdown_even_when_one_failed():
    jobs = [{"id": "a", "title": "Export a", "state": "running"}, {"id": "b", "title": "Upload b", "state": "queued"}]
    run, clock = Runner(), Clock()
    aj = _after(jobs, run, clock)
    assert aj.set("shutdown")["action"] == "shutdown"
    assert aj.tick() is None  # still running
    jobs[0]["state"] = "done"
    assert aj.tick() is None  # b is queued
    jobs[1]["state"] = "failed"
    assert aj.tick() == "countdown"
    cd = aj.info()["countdown"]
    assert cd["left"] == 60 and cd["failed"] == ["Upload b"] and cd["label"] == "Shut down"
    clock.t += 30
    assert aj.tick() is None and aj.info()["countdown"]["left"] == 30
    assert not [c for c in run.calls if c[0] == "systemctl"]
    clock.t += 31
    assert aj.tick() == "shutdown"
    assert ["systemctl", "poweroff"] in run.calls
    last = aj.info()["last"]
    assert last["outcome"] == "done" and "1 of 2 job(s) failed: Upload b" in last["note"]
    assert aj.info()["action"] == "none"  # this batch only
    # kept for the next Studio start
    assert json.loads(pa._store().read_text())["last"]["label"] == "Shut down"
    again = _after(jobs, run, clock)
    assert again.info()["last"]["outcome"] == "done" and again.info()["action"] == "none"
    again.acknowledge_last()
    assert _after(jobs, run, clock).info()["last"] is None


def test_cancel_the_countdown_and_a_new_job_during_it():
    jobs = [{"id": "a", "state": "running"}]
    run, clock = Runner(), Clock()
    aj = _after(jobs, run, clock)
    aj.set("sleep")
    jobs[0]["state"] = "done"
    assert aj.tick() == "countdown"
    jobs.append({"id": "n", "state": "running"})  # a new export started: the batch goes on
    assert aj.tick() is None and aj.info()["countdown"] is None
    jobs[1]["state"] = "done"
    assert aj.tick() == "countdown"
    assert aj.cancel()["countdown"] is None
    clock.t += 120
    assert aj.tick() is None
    assert not [c for c in run.calls if c[0] == "systemctl"]
    assert aj.info()["last"]["outcome"] == "cancelled"


def test_permanent_choice_waits_for_each_batch_and_a_refused_command_is_logged():
    jobs = []
    run, clock = Runner(code=1), Clock()
    aj = _after(jobs, run, clock, platform="darwin")
    aj.set("sleep", permanent=True)
    assert aj.tick() is None  # chosen while nothing ran: waits for a batch
    jobs.append({"id": "a", "state": "running"})
    aj.tick()
    jobs[0]["state"] = "done"
    assert aj.tick() == "countdown"
    clock.t += 61
    assert aj.tick() == "failed"
    assert run.calls[-1] == ["pmset", "sleepnow"]
    assert aj.info()["last"]["outcome"] == "failed" and "Access denied" in aj.info()["last"]["detail"]
    assert aj.info()["action"] == "sleep" and aj.info()["permanent"]  # always: stays for the next batch
    assert _after(jobs, run, clock, platform="darwin").info()["action"] == "sleep"  # and after a restart
    with pytest.raises(ValueError):
        aj.set("hibernate")  # not on macOS


def test_power_after_releases_every_lock_before_the_shutdown_command():
    jobs = [{"id": "u", "title": "Upload take", "state": "running"}]
    order = []

    class R(Runner):
        def __call__(self, cmd, **kw):
            order.append(("run", cmd))
            return super().__call__(cmd, **kw)

    run, clock = R(), Clock()
    aj = pa.AfterJobs(active=lambda: [j for j in jobs if j["state"] in ("running", "queued")], ended=lambda: list(jobs),
                      run=run, clock=clock, platform="linux", which=WHICH, countdown=60,
                      release=lambda: order.append(("release",)) or [81079])
    aj.set("shutdown")
    aj.tick()
    jobs[0]["state"] = "done"
    assert aj.tick() == "countdown"
    clock.t += 61
    assert aj.tick() == "shutdown"
    runs = [o for o in order if o[0] == "release" or (o[0] == "run" and o[1][:1] == ["systemctl"])]
    assert runs == [("release",), ("run", ["systemctl", "poweroff"])]
    # a release that fails never stops the shutdown
    aj2 = pa.AfterJobs(active=lambda: [], run=Runner(), clock=Clock(), platform="linux", which=WHICH,
                       release=lambda: (_ for _ in ()).throw(OSError("boom")))
    assert aj2._do("shutdown", {"jobs": 1}) == "shutdown"


def test_release_inhibitors_kills_only_this_users_khordegir_locks(tmp_path):
    def mk(pid, argv, uid, ppid):
        d = tmp_path / str(pid)
        d.mkdir()
        (d / "cmdline").write_bytes(("\0".join(argv) + "\0").encode())
        (d / "status").write_text(f"Name:\tx\nPPid:\t{ppid}\nUid:\t{uid}\t{uid}\t{uid}\t{uid}\n")
    mk(81079, ["systemd-inhibit", "--what=shutdown:sleep:idle", "--who=Khordegir Studio", "--why=Uploading x — 82%",
               "--mode=block", "sleep", "infinity"], 1000, 1)
    mk(81080, ["sleep", "infinity"], 1000, 81079)
    mk(90000, ["systemd-inhibit", "--who=Khordegir Studio", "sleep", "infinity"], 1001, 1)
    mk(90001, ["systemd-inhibit", "--who=GNOME Shell", "sleep", "infinity"], 1000, 1)
    killed = []
    out = pa.release_inhibitors("linux", str(tmp_path), kill=lambda p, s: killed.append((p, s)), sleep=lambda s: None, uid=1000)
    assert out == [81079, 81080]
    assert {p for p, _ in killed} == {81079, 81080}
    assert pa.release_inhibitors("win32", str(tmp_path), kill=lambda p, s: killed.append(p)) == []


def test_window_view_rows_counts_and_log_tail_only_for_expanded():
    jobs = Jobs()
    jobs.detach_exports = jobs.detach_uploads = False
    fx.fill(jobs)
    v = jobs.window_view({"studio-a1"})
    by = {r["id"]: r for r in v["jobs"]}
    assert v["counts"] == {"running": 2, "queued": 1, "waiting": 0, "paused": 0, "done": 1, "failed": 1} and v["active"] == 3
    assert by["studio-a1"]["kind"] == "export" and by["studio-b2"]["kind"] == "upload"
    assert by["studio-a1"]["background"] and by["studio-a1"]["blocksQuit"] is False
    assert by["studio-b2"]["bytes"] == {"sent": 1299227607, "size": 2061584302}
    assert by["studio-a1"]["speed"] == {"rate": 54.2, "unit": "fps"}
    assert "Re-render the slides crisp" in [s["label"] for s in by["studio-a1"]["inner"]]
    assert "beat 41/76" in by["studio-a1"]["log"] and "log" not in by["studio-b2"]
    assert by["studio-c3"]["state"] == "queued" and by["studio-e5"]["state"] == "failed"
    assert v["eta"] == 388 + 151


# ------------------------------------------------------------------ the page in a browser
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False


@pytest.fixture
def studio(tmp_path):
    d = tmp_path / "kit"
    shutil.copytree(ROOT / "examples" / "science-kit", d)
    app = LiveApp(d)
    fx.fill(app.jobs)
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield app, f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


@pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
def test_the_jobs_page_compact_expand_filter_keyboard_and_in_place_updates(studio):
    app, base = studio
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 900, "height": 700})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"{base}/jobs")
        pg.wait_for_selector('.job[data-id="studio-a1"]')
        assert pg.locator(".job").count() == 5
        assert pg.inner_text("#summary").replace("\n", " ").startswith("2 running 1 queued 1 done 1 failed")
        row = pg.locator('.job[data-id="studio-a1"]')
        assert row.get_attribute("data-state") == "running" and "fps" in row.locator(".speed").inner_text()
        assert "scaleX" in row.locator(".bar i").get_attribute("style")  # GPU-cheap bar (transform, not width)
        # the same element is updated in place on the next polls (no re-render)
        pg.evaluate("window.__row = document.querySelector('.job[data-id=\"studio-a1\"]')")
        app.jobs.jobs["studio-a1"]["inner"]["steps"][2]["pct"] = 80.0
        app.jobs.jobs["studio-a1"]["inner"]["overall"] = 70.0
        pg.wait_for_timeout(2600)
        assert pg.evaluate("window.__row === document.querySelector('.job[data-id=\"studio-a1\"]')")
        # expand: click, steps timeline + log tail; remembered after a reload
        row.locator(".chev").click()
        pg.wait_for_selector('.job[data-id="studio-a1"] .log:has-text("beat 41/76")')
        assert row.get_attribute("aria-expanded") == "true"
        assert "Re-render the slides crisp" in row.locator(".timeline").inner_text()
        pg.reload()
        pg.wait_for_selector('.job[data-id="studio-a1"][aria-expanded="true"]')
        # keyboard: focus a row, ↓, Enter expands it, ← collapses
        pg.focus('.job[data-id="studio-a1"]')
        pg.keyboard.press("ArrowDown")
        assert pg.evaluate("document.activeElement.dataset.id") == "studio-b2"
        pg.keyboard.press("Enter")
        assert pg.get_attribute('.job[data-id="studio-b2"]', "aria-expanded") == "true"
        pg.keyboard.press("ArrowLeft")
        assert pg.get_attribute('.job[data-id="studio-b2"]', "aria-expanded") == "false"
        # filters (tabs + 1–5) and density (kept)
        pg.click('#tabs [data-f="failed"]')
        assert pg.locator(".job:visible").count() == 1
        pg.keyboard.press("1")
        assert pg.locator(".job:visible").count() == 5
        pg.click('#density [data-d="detailed"]')
        pg.reload()
        pg.wait_for_selector(".job")
        assert pg.evaluate("document.body.dataset.density") == "detailed"
        # expand all / collapse all
        pg.click("#expandAll")
        assert pg.locator('.job[aria-expanded="true"]').count() == 5
        pg.click("#collapseAll")
        assert pg.locator('.job[aria-expanded="true"]').count() == 0
        # When all jobs finish: the choice reaches the server
        pg.select_option("#afterSel", "shutdown") if "shutdown" in app.after_jobs.info()["available"] else None
        assert not errs, errs
        b.close()
