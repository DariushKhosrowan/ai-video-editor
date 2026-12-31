"""Export… never fails silently: whatever stops an export — the server refusing to start it (a 4xx with the reason), an
unexpected server exception (5xx), an HTTP reply that is not JSON, a job the Studio does not know, or a chain that
fails before any command printed a line — the reason (exception type + message + the fix hint, and the traceback for
an unexpected error) is in the job log / on the dialog's step line, and the Studio prints one line on its terminal.

Regression for "I set Normalize only but it does not export; the log is empty but I see it's red": the dialog put the
server's refusal into #exStep, which is `hidden` since the job panel replaced it, so the red box showed an empty log.
"""
import json
import os
import shutil
import sys
import threading
import time
import urllib.request
from pathlib import Path

import pytest

from khordegir import steps as stp
from khordegir.live import Jobs, LiveApp
from khordegir.project import PKG_DIR

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
needs_deck = pytest.mark.skipif(not (DECK / "video.yaml").is_file(), reason="deck not present")
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
needs_browser = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")


def _wait(jobs, jid, timeout=60):
    end = time.time() + timeout
    while jobs.get(jid)["status"] == "running":
        assert time.time() < end
        time.sleep(0.05)
    return jobs.get(jid)


def _req(url, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST" if data else "GET")
    try:
        r = _NOPROXY.open(req, timeout=30)
        return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


# ------------------------------------------------------------------ the chain job log
def test_unexpected_error_before_any_step_is_logged_with_type_and_traceback(monkeypatch, capfd):
    def boom(self, **kw):
        raise RuntimeError("manifest is broken")
    monkeypatch.setattr(stp.Job, "run", boom)
    j = Jobs()
    jid = j.start_chain([{"label": "Finish → MP4", "args": ["jobs"], "required": True}], PKG_DIR.parent)
    job = _wait(j, jid)
    assert job["status"] == "failed"
    out = job["output"]
    assert "RuntimeError: manifest is broken" in out and "fix:" in out and "Traceback (most recent call last)" in out
    assert "failed" in capfd.readouterr().err  # one line on the Studio's terminal


def test_error_with_an_empty_message_still_names_its_type(monkeypatch):
    def boom(self, **kw):
        raise AssertionError()
    monkeypatch.setattr(stp.Job, "run", boom)
    j = Jobs()
    job = _wait(j, j.start_chain([{"label": "x", "args": ["jobs"], "required": True}], PKG_DIR.parent))
    assert job["status"] == "failed" and "AssertionError" in job["output"]


def test_step_failed_before_a_step_ran_is_logged(monkeypatch):
    def refuse(self, **kw):
        raise stp.StepFailed("c1", "cannot retry only this step: the output of c0 is gone", "press Resume instead")
    monkeypatch.setattr(stp.Job, "run", refuse)
    j = Jobs()
    job = _wait(j, j.start_chain([{"label": "x", "args": ["jobs"], "required": True}], PKG_DIR.parent))
    assert job["status"] == "failed"
    assert "the output of c0 is gone" in job["output"] and "press Resume instead" in job["output"]


def test_a_command_that_reports_its_failure_only_as_a_progress_event_gets_it_in_the_log(monkeypatch, tmp_path):
    """A command printing nothing but @@kh lines (its failed step as an event) and exiting 4: the reason is in the log."""
    import subprocess as sp
    real = sp.Popen
    ev = {"ev": "step", "step": "voice", "status": "failed", "label": "Podcast voice clean-up",
          "error": "ValueError: no audio stream", "hint": "record the take with a microphone"}
    script = tmp_path / "fake.py"
    script.write_text(f"import sys\nprint({stp.PROGRESS_PREFIX!r} + {json.dumps(json.dumps(ev))})\nsys.exit(4)\n")

    def fake_popen(cmd, *a, **k):
        # keep the priority prefix (perf.py: `nice -n N ionice …` since the export-priority work) and swap only the
        # `python -m khordegir …` part for the fake script: cmd[0] is `nice` whenever the export runs below the
        # Studio's priority, and `nice fake.py` failed with "Permission denied" (126) instead of running the script
        i = cmd.index(sys.executable)
        return real([*cmd[:i], sys.executable, str(script)], *a, **k)
    monkeypatch.setattr("khordegir.live.subprocess.Popen", fake_popen)
    j = Jobs()
    job = _wait(j, j.start_chain([{"label": "Finish → MP4", "args": ["finish", "x.webm"], "required": True}], PKG_DIR.parent))
    assert job["status"] == "failed"
    assert "Podcast voice clean-up: ValueError: no audio stream" in job["output"]
    assert "record the take with a microphone" in job["output"]


# ------------------------------------------------------------------ the HTTP side
def _app(tmp_path):
    proj = tmp_path / DECK.name
    shutil.copytree(DECK, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings"))
    app = LiveApp(proj)
    app.recorder.folder.mkdir(parents=True, exist_ok=True)
    return app


def _serve(app):
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


@needs_deck
def test_export_refusals_and_crashes_reply_with_the_reason_and_print_it(tmp_path, monkeypatch, capfd):
    app = _app(tmp_path)
    srv, base = _serve(app)
    try:
        code, r = _req(base + "/live/export", {"recording": "nope.webm", "prefs": {"voice": True, "voicePreset": "normalize", "voiceLufs": -16}})
        assert code == 400 and r["ok"] is False and "recording not found" in r["error"]
        assert r["type"] == "ValueError" and r["endpoint"] == "/live/export" and r["status"] == 400
        err = capfd.readouterr().err
        assert "[studio error] /live/export → HTTP 400: recording not found" in err
        assert '[studio error]   request: recording="nope.webm"' in err and "voice=normalize @ -16 LUFS" in err

        def crash(body):
            raise ZeroDivisionError("division by zero")
        monkeypatch.setattr(app, "export", crash)
        code, r = _req(base + "/live/export", {"recording": "t.webm"})
        assert code == 500 and r["ok"] is False and r["error"] == "ZeroDivisionError: division by zero"
        assert r["type"] == "ZeroDivisionError" and "Traceback" in r["traceback"] and "crash" in r["traceback"]
        err = capfd.readouterr().err
        assert "[studio error] /live/export → HTTP 500: ZeroDivisionError" in err and "[studio error] Traceback" in err

        # a page / dialog error report (error-report.js) is printed on the Studio's terminal
        code, r = _req(base + "/live/client-error", {"where": "Export dialog", "text": "✗ TypeError: x is null\nJS stack:\n  at exGo"})
        assert code == 200 and r["ok"]
        err = capfd.readouterr().err
        assert "[studio error] page (Export dialog):" in err and "[studio error] ✗ TypeError: x is null" in err

        code, r = _req(base + "/live/run/studio-doesnotexist")
        assert code == 404 and r["status"] == "missing" and "not known to this Studio" in r["error"]
    finally:
        srv.shutdown()


@needs_deck
def test_export_normalize_only_starts_a_job(tmp_path):
    """The Studio path of Normalize only: the export starts and passes the mode (no stage flags)."""
    app = _app(tmp_path)
    chains = []
    app.jobs.start_chain = lambda steps, cwd, extra=None: chains.append(steps) or "job1"
    (app.recorder.folder / "t.webm").write_bytes(b"x")
    prefs = {"voice": True, "voicePreset": "normalize", "voiceStrength": "auto", "voiceLufs": -16, "voiceTruePeak": -1,
             "voiceDenoise": "auto", "voiceWarmth": 0, "music": False, "logo": True}
    r = app.export({"prefs": prefs, "recording": "t.webm", "crisp": False, "quality": "high", "name": "", "extras": [],
                    "voiceFile": False, "voiceFileLufs": -16, "publish": None})
    fin = chains[-1][0]["args"]
    assert r["job"] == "job1" and fin[fin.index("--voice") + 1] == "normalize"
    assert not any(a in fin for a in ("--voice-strength", "--voice-denoise", "--voice-warmth"))


# ------------------------------------------------------------------ the dialog
@needs_deck
@needs_browser
def test_dialog_shows_the_reason_never_a_silent_red_box(tmp_path, monkeypatch):
    app = _app(tmp_path)
    (app.recorder.folder / "take-a.webm").write_bytes(b"x")
    app.save_prefs({"voice": True, "voicePreset": "normalize"})
    replies = {"mode": "refuse"}

    def export(body):
        if replies["mode"] == "refuse":
            raise ValueError("Upload after export needs your YouTube channel — connect it once")
        if replies["mode"] == "crash":
            raise RuntimeError("boom in export")
        if replies["mode"] == "silent":  # a job that fails with an empty log
            jid = "studio-silent"
            app.jobs.jobs[jid] = {"id": jid, "status": "failed", "output": "", "code": 1, "started": time.time(), "finished": time.time(),
                                  "step": 1, "steps": 1, "label": "Finish → MP4", "results": [{"label": "Finish → MP4", "code": 4}],
                                  "chain": [{"label": "Finish → MP4", "status": "failed"}], "title": "Finish → MP4",
                                  "inner": {"steps": [{"name": "voice", "label": "Podcast voice clean-up", "status": "failed",
                                                       "error": "ValueError: no audio stream", "hint": "record with a mic"}]}}
            return {"job": jid, "out": "x.mp4", "outName": "x.mp4", "music": False}
        return {"job": "studio-gone", "out": "x.mp4", "outName": "x.mp4", "music": False}  # unknown to the Studio
    monkeypatch.setattr(app, "export", export)
    srv, base = _serve(app)
    errs = []
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=["--no-proxy-server"])
            pg = b.new_page(viewport={"width": 1400, "height": 1000})
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && window.studio.ready", timeout=30000)
            pg.keyboard.press("Control+Shift+E")
            pg.wait_for_selector("#dlgExport[open]")
            assert pg.input_value("#exVoicePreset") == "normalize"

            def go():
                pg.click("#exGo")
                pg.wait_for_function("document.querySelector('#exProgress').className.includes('bad')", timeout=20000)
                pg.wait_for_function("document.querySelector('#exLog').textContent.trim().length > 0", timeout=20000)
                return pg.is_visible("#exStep"), pg.inner_text("#exStep"), pg.text_content("#exLog")

            def box():
                assert pg.is_visible("#exError") and pg.is_visible("#exError .kh-err-copy")
                return pg.text_content("#exError .kh-err-text")

            vis, step, log = go()
            assert vis and "needs your YouTube channel" in step and "needs your YouTube channel" in log
            t = box()
            assert "where: /live/export → HTTP 400" in t and "voice=normalize" in t and "recording=take-a.webm" in t and "when: 20" in t
            pg.screenshot(path=str(tmp_path / "export-refused.png"))
            replies["mode"] = "crash"
            vis, step, log = go()
            assert vis and "RuntimeError: boom in export" in step
            t = box()
            assert "server traceback:" in t and "Traceback (most recent call last)" in t and "HTTP 500" in t
            replies["mode"] = "silent"
            vis, step, log = go()
            assert vis and "no audio stream" in step and "Podcast voice clean-up: ValueError: no audio stream" in log
            assert "fix: record with a mic" in box()
            replies["mode"] = "gone"
            vis, step, log = go()
            assert vis and "not known to this Studio" in step and "HTTP 404" in box()
            # a JS exception inside the dialog: shown with its stack, never a silent red box
            pg.evaluate("document.getElementById('exQuality').remove()")
            vis, step, log = go()
            t = box()
            assert vis and "TypeError" in step and "JS stack:" in t and "where: Export dialog" in t
            # Copy details puts the whole report on the clipboard
            pg.context.grant_permissions(["clipboard-read", "clipboard-write"])
            pg.click("#exError .kh-err-copy")
            pg.wait_for_function("document.querySelector('#exError .kh-err-copied').textContent.length > 0")
            assert "TypeError" in pg.evaluate("navigator.clipboard.readText()")
            pg.locator("#dlgExport").screenshot(path=str(tmp_path / "export-error.png"))
            b.close()
    finally:
        srv.shutdown()
    assert not errs, errs
    # every report reached the Studio's terminal too (POST /live/client-error)


@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_error_report_js_never_empty_and_summarizes_the_request(tmp_path):
    import subprocess
    cjs = tmp_path / "error-report.cjs"  # the repo's package.json says "type": "module"; this is a classic script
    shutil.copy(PKG_DIR / "live_ui" / "error-report.js", cjs)
    js = r"""
    const K = require(process.argv[1]);
    const r = K.make({ where: "/live/export", status: 400 });
    if (!/Unknown error — no message from \/live\/export \(HTTP 400\)/.test(r.message)) throw new Error("fallback: " + r.message);
    const s = K.summarize({ recording: "t.webm", crisp: true, prefs: { voice: true, voicePreset: "normalize", voiceLufs: -16,
      voiceTruePeak: -1, music: true, musicTracks: "dark-secret", musicLevel: -14, logo: false }, publish: null, extras: ["stills"] });
    for (const w of ["recording=t.webm", "crisp=true", "voice=normalize @ -16 LUFS · TP -1", "music=dark-secret @ -14 dB", "logo=off", "publish=off", "extras=stills"])
      if (!s.includes(w)) throw new Error("summary misses " + w + ": " + s);
    const e = K.fromException(new TypeError("x is null"), "Export dialog", { recording: "t.webm" });
    const t = K.text(e);
    if (!t.startsWith("✗ TypeError: x is null") || !t.includes("JS stack:") || !t.includes("request: recording=t.webm")) throw new Error(t);
    const rj = K.fromException({ reason: undefined }, "x");
    if (!rj.message) throw new Error("empty");
    console.log("ok");
    """
    out = subprocess.run(["node", "-e", js, str(cjs)], capture_output=True, text=True)
    assert out.returncode == 0 and out.stdout.strip() == "ok", out.stderr


def test_desktop_forwards_page_errors_to_its_terminal():
    desk = ROOT.parent / "desktop"
    pre = (desk / "preload.js").read_text(encoding="utf-8")
    main = (desk / "main.js").read_text(encoding="utf-8")
    srv = (desk / "lib" / "servers.js").read_text(encoding="utf-8")
    assert 'reportError:' in pre and '"kd:renderer-error"' in pre
    # The terminal is written through lib/safeio.js (safeio.err → process.stderr), never with a raw
    # `process.stderr.write`: that crashed the app with "write EIO" once its terminal was gone (#78; AGENTS.md §3,
    # desktop/test/no-raw-stdio.test.js). This test asked for the raw call before that fix and was left behind.
    safeio = (desk / "lib" / "safeio.js").read_text(encoding="utf-8")
    assert "process.stderr" in safeio and "const err = (text) => write(\"stderr\", text)" in safeio
    handler = main[main.index('ipcMain.on("kd:renderer-error"'):]
    handler = handler[:handler.index("});")]
    assert "logError(" in handler  # a page error is printed on the terminal (and kept in the log file)
    log_error = main[main.index("function logError("):]
    log_error = log_error[:log_error.index("\n}\n")]
    assert "[studio error]" in log_error and "safeio.err(" in log_error
    assert "[studio error]" in srv and 'require("./safeio").err(' in srv  # the servers' error lines, also when packaged
    import re
    raw = re.compile(r"process\.(stdout|stderr)\.write\s*\(")
    for name, src in (("main.js", main), ("lib/servers.js", srv)):
        assert not [l for l in src.split("\n") if raw.search(l.split("//")[0])], f"{name}: raw terminal write"
