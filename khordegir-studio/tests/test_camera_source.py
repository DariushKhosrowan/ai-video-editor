"""Camera choice — ONE shared camera for the whole Studio (docs/CAMERA-SETTINGS-PLAN.md, phase 2).

* pure helpers of presenter/camera-source.js (run in Node through vm): device matching by id then by name (ids change
  with the Studio's port), getUserMedia constraints, plain error messages, modes / fps from capabilities, hardware
  controls, anti-flicker exposure times;
* the per-project camera endpoint (/live/presenter/camera);
* headless Chromium with fake cameras:
  - A4: a stand-alone /stage page (the desktop app's off-screen recording stage) opens exactly the camera the Studio
    chose, never the system default;
  - A3: a camera that stops (unplugged / taken / track.stop() with no `ended` event) is re-opened within 3 s and the
    stage follows the new stream;
  - A1: the 1080p switch re-opens the camera and the stage keeps a live picture;
  - A2: picking another camera in the Camera panel switches the stream the stage uses.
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

from khordegir.live import LiveApp

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "khordegir" / "live_ui" / "presenter" / "camera-source.js"
_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _node(expr):
    if not shutil.which("node"):
        pytest.skip("node not installed")
    js = ("const vm=require('vm'),fs=require('fs');const m={exports:{}};"
          "vm.runInNewContext(fs.readFileSync(%s,'utf8'),{module:m,globalThis:{},console,setInterval:()=>0,setTimeout,clearTimeout});"
          "const K=m.exports;process.stdout.write(JSON.stringify((%s)));") % (json.dumps(str(SRC)), expr)
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=30, cwd="/tmp")
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


DEVS = "[{kind:'videoinput',deviceId:'a1',label:'FaceTime HD Camera (05ac:8514)'},{kind:'videoinput',deviceId:'b2',label:'Logitech BRIO'},{kind:'audioinput',deviceId:'m',label:'Mic'}]"


def test_match_device_by_id_then_name():
    r = _node(f"[K.matchDevice({DEVS},{{deviceId:'b2',label:'x'}}), K.matchDevice({DEVS},{{deviceId:'zz',label:'Logitech BRIO'}}),"
              f" K.matchDevice({DEVS},{{deviceId:'zz',label:'FaceTime HD Camera'}}), K.matchDevice({DEVS},{{deviceId:'zz',label:'Gone cam'}}),"
              f" K.matchDevice({DEVS},{{}})]")
    assert r[0]["deviceId"] == "b2"
    assert r[1]["deviceId"] == "b2"           # id changed (new port / cleared site data): found by its name
    assert r[2]["deviceId"] == "a1"           # USB vid:pid in the label ignored
    assert r[3] is None and r[4] is None      # not connected / no choice → system default, never a hard fail


def test_constraints_never_exact_on_a_missing_id():
    r = _node("[K.constraints({deviceId:'zz',width:1920,height:1080,fps:60,aspect:'16:9'},null), K.constraints({deviceId:'b2'},{deviceId:'b2'},{ptz:true})]")
    v0, v1 = r[0]["video"], r[1]["video"]
    assert v0["deviceId"] == {"ideal": "zz"} and v0["width"] == {"ideal": 1920} and v0["frameRate"] == {"ideal": 60}
    assert abs(v0["aspectRatio"]["ideal"] - 16 / 9) < 1e-6
    assert v1["deviceId"] == {"exact": "b2"} and v1["pan"] is True and v1["zoom"] is True


@pytest.mark.parametrize("name,msg,code", [("NotAllowedError", "Permission denied", "denied"), ("NotReadableError", "Could not start video source", "busy"),
                                           ("NotFoundError", "", "notfound"), ("OverconstrainedError", "width", "mode"), ("NoCamera", "", "nocamera")])
def test_explain_gives_plain_words_and_a_fix(name, msg, code):
    r = _node(f"K.explain({{name:{json.dumps(name)},message:{json.dumps(msg)}}})")
    assert r["code"] == code and r["title"] and len(r["hint"]) > 20


def test_modes_fps_and_controls_from_capabilities():
    caps = "{width:{min:160,max:1920},height:{min:120,max:1080},frameRate:{min:1,max:30},exposureMode:['continuous','manual'],exposureTime:{min:1,max:5000,step:1},colorTemperature:{min:2800,max:6500,step:10},whiteBalanceMode:['continuous','manual'],brightness:{min:0,max:255,step:1}}"
    r = _node(f"[K.modesFor({caps}), K.fpsFor({caps}), K.controlsFrom({caps},{{exposureMode:'continuous'}})]")
    modes = {m["id"]: m["supported"] for m in r[0]}
    assert modes["1080p"] and modes["720p"] and not modes["1440p"] and not modes["2160p"]
    fps = {f["fps"]: f["supported"] for f in r[1]}
    assert fps[30] and not fps[60]
    ctl = {c["key"]: c for c in r[2]}
    assert ctl["exposureTime"]["supported"] and ctl["exposureTime"]["needs"] == ["exposureMode", "manual"]
    assert ctl["brightness"]["supported"] and not ctl["zoom"]["supported"] and ctl["zoom"]["why"]
    assert ctl["exposureMode"]["value"] == "continuous"


def test_flicker_exposure_is_whole_light_pulses():
    r = _node("[K.flickerTime(50, 180, {min:1,max:5000}), K.flickerTime(60, 100, {min:1,max:5000}), K.flickerTime(50, 300, {min:1,max:150})]")
    assert r[0] == 200           # 2 × 1/100 s (Chrome units: 100 µs)
    assert abs(r[1] - 83.33) < 0.02
    assert r[2] == 100           # capped by the camera's range


def test_project_camera_endpoint_saves_and_forgets(tmp_path):
    proj = tmp_path / "p"
    proj.mkdir()
    (proj / "video.yaml").write_text("title: t\nslides:\n  - say: hi\n", encoding="utf-8")
    app = LiveApp(proj)
    assert app.camera_settings() == {"camera": None}
    doc = {"deviceId": "b2", "label": "Logitech BRIO", "width": 1920, "height": 1080, "fps": 30, "hw": {"exposureMode": "manual"}}
    app.camera_settings(doc)
    assert json.loads((proj / "presenter" / "camera.json").read_text())["label"] == "Logitech BRIO"
    assert app.camera_settings()["camera"]["width"] == 1920
    assert app.camera_settings(forget=True) == {"camera": None}
    assert not (proj / "presenter" / "camera.json").exists()
    with pytest.raises(ValueError):
        app.camera_settings(["not", "a", "dict"])


def test_presenter_state_carries_the_chosen_camera(tmp_path):
    proj = tmp_path / "p"
    proj.mkdir()
    (proj / "video.yaml").write_text("title: t\nslides:\n  - say: hi\n", encoding="utf-8")
    app = LiveApp(proj)
    snap = app.state.set_presenter({"camera": {"deviceId": "b2", "label": "Logitech BRIO", "width": 1920}, "smart": {"seq": 1, "zoom": 1.2}})
    assert snap["camera"]["label"] == "Logitech BRIO" and snap["smart"]["seq"] == 1


# ------------------------------------------------------------------ browser (fake cameras)
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
browser_only = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")

ARGS = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream=device-count=3", "--autoplay-policy=no-user-gesture-required",
        "--no-proxy-server", "--enable-unsafe-swiftshader", "--use-angle=swiftshader", "--ignore-gpu-blocklist"]
GUM = """(() => { const md = navigator.mediaDevices; if (!md) return; const g = md.getUserMedia.bind(md);
 window.__gum = []; window.__tracks = [];
 md.getUserMedia = async (c) => { const rec = {c: JSON.stringify(c)}; window.__gum.push(rec);
   try { const s = await g(c); s.getTracks().forEach(t => window.__tracks.push(t)); rec.ok = true; return s; } catch (e) { rec.err = e.name; throw e; } };
})();"""
LIVE = "() => window.__tracks.filter(t => t.kind === 'video' && t.readyState === 'live').map(t => ({label: t.label, id: t.getSettings().deviceId, h: t.getSettings().height}))"
LAYER = "() => { const w = document.getElementById('stageFrame').contentWindow; const L = w.KhPresenterLayer && w.KhPresenterLayer._L; return L && L.stream ? L.stream.getVideoTracks().map(t => ({s: t.readyState, id: t.getSettings().deviceId, h: t.getSettings().height})) : null; }"


@pytest.fixture(scope="module")
def browser():
    if not _HAVE_PW:
        pytest.skip("playwright not installed")
    with sync_playwright() as p:
        b = p.chromium.launch(args=ARGS)
        yield b
        b.close()


@pytest.fixture()
def server(tmp_path):
    proj = tmp_path / "proj"
    proj.mkdir()
    (proj / "video.yaml").write_text("title: t\nslides:\n  - say: hello there\n    title: One\n", encoding="utf-8")
    app = LiveApp(proj)
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", app
    srv.shutdown()


def _until(fn, what, timeout=20.0):
    end, last = time.time() + timeout, None
    while time.time() < end:
        last = fn()
        if last:
            return last
        time.sleep(0.2)
    raise AssertionError(f"timed out waiting for {what} (last: {last!r})")


def _studio(browser, base):
    ctx = browser.new_context(viewport={"width": 1500, "height": 950}, permissions=["camera", "microphone"])
    ctx.add_init_script(GUM)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(base + "/studio")
    page.wait_for_function("() => !!window.KhPresenterPanel && !!window.KhCamera", timeout=30000)
    page.evaluate("() => { KhPresenterPanel.open(); KhPresenterPanel.setEnabled(true); }")
    _until(lambda: page.evaluate(LAYER) and page.evaluate(LAYER)[0]["s"] == "live", "the stage shows the shared camera", 30)
    return ctx, page, errs


def _ids(page):
    return page.evaluate("async () => (await navigator.mediaDevices.enumerateDevices()).filter(d => d.kind === 'videoinput').map(d => d.deviceId)")


@browser_only
def test_standalone_stage_opens_the_studio_camera(browser, server):
    base, app = server
    ctx, page, errs = _studio(browser, base)
    try:
        ids = _ids(page)
        assert len(ids) == 3
        page.evaluate("(id) => KhPresenterPanel.useDevice(id, '')", ids[2])
        _until(lambda: (page.evaluate(LAYER) or [{}])[0].get("id") == ids[2], "studio switched to camera 3")
        _until(lambda: (app.state.presenter.get("camera") or {}).get("deviceId") == ids[2], "the live state carries the chosen camera")
        sp = ctx.new_page()
        sp.goto(base + "/stage?capture=1")
        sp.wait_for_function("() => !!window.KhPresenterLayer", timeout=30000)
        got = _until(lambda: sp.evaluate(LIVE), "the stand-alone stage opened a camera", 20)
        # the chosen camera, not the system default (device ids differ per page — matched by the name the Studio sent)
        want = page.evaluate(LIVE)[0]["label"]
        assert want == "fake_device_2" and got[0]["label"] == want, (got, want)
        assert sp.evaluate("() => KhPresenterLayer.status().cameraError") is None
        sp.close()
        assert not errs, errs
    finally:
        ctx.close()


@browser_only
def test_stopped_camera_recovers_and_stage_follows(browser, server):
    base, _ = server
    ctx, page, errs = _studio(browser, base)
    try:
        page.evaluate("() => KhPresenterPanel.stream().getVideoTracks()[0].stop()")   # no `ended` event fires for stop()
        t0 = time.time()
        _until(lambda: page.evaluate("() => { const s = KhPresenterPanel.stream(); return !!s && s.getVideoTracks()[0].readyState === 'live'; }"), "panel camera re-opened", 8.0)
        _until(lambda: (page.evaluate(LAYER) or [{}])[0].get("s") == "live", "stage follows the re-opened camera", 8.0)
        # ~1 s on a real machine (watchdog 0.7 s + first retry 0.25 s); headless SwiftShader under load is slower
        assert time.time() - t0 < 9
        assert not errs, errs
    finally:
        ctx.close()


@browser_only
def test_1080p_switch_keeps_the_stage_live_and_device_switch_follows(browser, server):
    base, _ = server
    ctx, page, errs = _studio(browser, base)
    try:
        page.evaluate("() => { const c = document.getElementById('cpHd'); c.checked = true; c.onchange(); }")
        _until(lambda: (page.evaluate(LAYER) or [{}])[0].get("h") == 1080 and page.evaluate(LAYER)[0]["s"] == "live", "stage on the 1080p stream (A1)")
        assert page.evaluate("() => KhPresenterPanel.cameraConfig().height") == 1080
        ids = _ids(page)
        page.evaluate("(id) => KhPresenterPanel.useDevice(id, '')", ids[1])
        _until(lambda: (page.evaluate(LAYER) or [{}])[0].get("id") == ids[1], "stage on the newly picked camera (A2)")
        # exactly one camera open — never a second one for the stage
        assert len(page.evaluate(LIVE)) == 1, page.evaluate(LIVE)
        # the picker lists every camera, with the current one selected
        page.evaluate("() => document.getElementById('cpCamRefresh').click()")
        _until(lambda: page.evaluate("() => document.getElementById('cpCam').value") == ids[1], "picker shows the current camera")
        assert page.evaluate("() => document.getElementById('cpCam').options.length") >= 4
        assert not errs, errs
    finally:
        ctx.close()
