"""Ready to record? — the pre-check (framing, focus, light, mic) and the live health light while recording.

* the analysis (ready-check.js, run in Node on synthetic camera frames): a centred, lit, sharp face is green; a face off
  to the side / cut off at the top / missing, a soft picture, a dark room, a strong light behind you each get the right
  amber or red line; the mic: silence, clipping, a quiet voice, a noisy room, a good level;
* a frozen camera is noticed after 3 s;
* in the Studio (headless Chromium, fake camera + mic): Record → Ready to record? (Alt+R) opens the card with the four
  rows, "Record now" starts the take; while recording the footer's health light shows and names a problem.
"""
import json
import os
import shutil
import subprocess
import threading
import time

import numpy as np
import pytest

from khordegir.project import PKG_DIR

RC = PKG_DIR / "live_ui" / "ready-check.js"
W, H = 320, 180
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
needs_pw = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")


def _node(body, payload):
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    js = ("const vm=require('vm'),fs=require('fs');const m={exports:{}};vm.runInNewContext(fs.readFileSync(%s,'utf8'),{module:m,globalThis:{}});"
          "const RC=m.exports;const IN=JSON.parse(fs.readFileSync(0,'utf8'));%s") % (json.dumps(str(RC)), body)
    out = subprocess.run([node, "-e", js], input=json.dumps(payload), capture_output=True, text=True, timeout=60, cwd="/")
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def _scene(cx=0.5, top=0.12, fh=0.42, light=1.0, bg=0.55, blur=0, face=True):
    """A wall, a shirt, and a skin-coloured face (an ellipse with fine detail: eyes, brows, skin texture)."""
    rng = np.random.default_rng(3)
    img = np.full((H, W, 3), bg, np.float32) * np.array([1.0, 0.98, 0.95], np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    if face:
        fy0, fy1 = top * H, (top + fh) * H
        cy, ry, rx = (fy0 + fy1) / 2, (fy1 - fy0) / 2, (fy1 - fy0) / 2 * 0.75
        e = ((xx - cx * W) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1
        skin = np.array([0.80, 0.60, 0.48], np.float32)
        tex = rng.normal(0, 0.05, (H, W)).astype(np.float32)
        img[e] = skin + tex[e][:, None]
        for dx in (-0.35, 0.35):                              # eyes + brows: hard detail
            ex, ey = cx * W + dx * rx, cy - 0.15 * ry
            img[(np.abs(xx - ex) < rx * 0.15) & (np.abs(yy - ey) < ry * 0.06)] = 0.12
            img[(np.abs(xx - ex) < rx * 0.2) & (np.abs(yy - (ey - ry * 0.18)) < ry * 0.03)] = 0.2
        img[(yy > fy1 + 4) & (np.abs(xx - cx * W) < rx * 2.2)] = np.array([0.15, 0.2, 0.3], np.float32)   # the shirt
    if blur:
        from PIL import Image, ImageFilter
        u8 = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur))
        img = np.asarray(u8).astype(np.float32) / 255
    img = np.clip(img * light, 0, 1)
    rgba = np.dstack([(img * 255 + 0.5).astype(np.uint8), np.full((H, W), 255, np.uint8)])
    return rgba.ravel().tolist()


def _analyze(scenes):
    return _node("console.log(JSON.stringify(IN.map((d)=>RC.analyzeFrame(d,%d,%d))));" % (W, H), scenes)


def test_frames_are_judged_like_a_camera_operator_would():
    cases = {
        "good": _scene(),
        "left": _scene(cx=0.18),
        "right": _scene(cx=0.84),
        "cut": _scene(top=-0.08, fh=0.5),
        "headroom": _scene(top=0.4, fh=0.3),
        "small": _scene(top=0.15, fh=0.11),
        "nobody": _scene(face=False),
        "soft": _scene(blur=3.5),
        "dark": _scene(light=0.2),
        "dim": _scene(light=0.42),
        "backlit": _scene(light=0.6, bg=1.6),
    }
    names = list(cases)
    out = dict(zip(names, _analyze([cases[k] for k in names])))
    g = out["good"]
    assert g["framing"]["state"] == "ok" and g["focus"]["state"] == "ok" and g["light"]["state"] == "ok", g
    assert 0.4 < g["face"]["cx"] < 0.6
    assert out["left"]["framing"]["state"] == "warn" and "move right" in out["left"]["framing"]["msg"]
    assert out["right"]["framing"]["state"] == "warn" and "move left" in out["right"]["framing"]["msg"]
    assert out["cut"]["framing"]["state"] == "bad" and "cut off" in out["cut"]["framing"]["msg"]
    assert out["headroom"]["framing"]["state"] == "warn" and "above your head" in out["headroom"]["framing"]["msg"]
    assert out["small"]["framing"]["state"] == "warn" and "closer" in out["small"]["framing"]["msg"]
    assert out["nobody"]["framing"]["state"] == "warn" and out["nobody"]["face"] is None
    assert out["soft"]["focus"]["state"] == "warn" and out["soft"]["focus"]["sharp"] < g["focus"]["sharp"] / 2
    assert out["dark"]["light"]["state"] == "bad"
    assert out["dim"]["light"]["state"] == "warn" and "dark" in out["dim"]["light"]["msg"]
    assert out["backlit"]["light"]["state"] == "warn" and "behind you" in out["backlit"]["light"]["msg"]


def _series(db_fn, secs=8.0, peak_add=8.0):
    return [{"t": i / 10, "db": db_fn(i / 10), "peak": db_fn(i / 10) + peak_add} for i in range(int(secs * 10))]


def test_mic_check():
    talk = lambda lo, hi: (lambda t: hi if (t % 3) < 2.2 else lo)   # noqa: E731  speech with pauses
    cases = [
        [[], 0],                                                   # nothing yet
        [_series(lambda t: -95), 0],                               # muted / unplugged
        [_series(talk(-62, -18)), 2],                              # clipping counted by the meter
        [_series(talk(-62, -38), peak_add=6), 0],                  # quiet voice
        [_series(talk(-40, -16)), 0],                              # noisy room
        [_series(talk(-62, -18)), 0],                              # good
        [_series(lambda t: -62, secs=3), 0],                       # silence so far, early → still listening
    ]
    out = _node("console.log(JSON.stringify(IN.map(([s,c])=>RC.analyzeMic(s,c))));", cases)
    assert [o["state"] for o in out] == ["info", "bad", "bad", "warn", "warn", "ok", "info"], out
    assert "No sound" in out[1]["msg"] and "clipping" in out[2]["msg"] and "quiet" in out[3]["msg"] and "noisy" in out[4]["msg"]
    lights = _node("console.log(JSON.stringify([RC.combine({a:{state:'ok'},b:{state:'info'}}),RC.combine({a:{state:'ok'},b:{state:'warn'}}),"
                   "RC.combine({a:{state:'warn'},b:{state:'bad'}})].map((x)=>x.light)));", None)
    assert lights == ["green", "amber", "red"]


def test_frozen_camera_is_noticed_after_three_seconds():
    out = _node("""const f=new RC.FreezeWatch(),a=new Uint8Array(400).fill(90),b=a.map((v,i)=>(i*7)%255);const r=[];
      r.push(f.update(a,0),f.update(a,1000),f.update(a,2900),f.update(a,3100),f.update(b,3200),f.update(b,4000));console.log(JSON.stringify(r));""", None)
    assert out == [False, False, False, True, False, False]


# ------------------------------------------------------------------------------------------------ browser
GL = ["--autoplay-policy=no-user-gesture-required", "--no-proxy-server", "--enable-unsafe-swiftshader", "--use-angle=swiftshader",
      "--ignore-gpu-blocklist", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"]


@needs_pw
def test_studio_ready_check_card_and_health_light(tmp_path):
    from khordegir.live import LiveApp
    proj = tmp_path / "p"
    proj.mkdir()
    (proj / "video.yaml").write_text("title: t\nslides:\n  - say: hello there\n    title: One\n", encoding="utf-8")
    srv = LiveApp(proj).make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=GL)
            ctx = b.new_context(viewport={"width": 1400, "height": 900}, permissions=["camera", "microphone"])
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(base + "/studio", wait_until="domcontentloaded")
            pg.wait_for_function("() => window.studio && window.studio.ready && !!window.KhReadyCheck", timeout=40000)
            assert pg.locator("[data-feature='record.ready_check'][data-act='readyCheck']").count() == 1
            # the webcam on → the check opens its own camera (the fake device); Alt+R opens the card
            pg.evaluate("() => { studio.prefs().cam = true; }")
            pg.keyboard.press("Alt+KeyR")
            pg.wait_for_selector("#readyCheck:not([hidden])", timeout=10000)
            pg.wait_for_function("() => ['framing','focus','light','mic'].every((k) => document.querySelector(`#readyCheck [data-row=${k}]`).dataset.state)", timeout=20000)
            pg.wait_for_function("() => { const r = KhReadyCheck.rows(); return r && r.light && r.light.face !== undefined; }", timeout=20000)
            assert pg.evaluate("studio.meterRunning()") is True             # the check listens through the Studio's meter
            assert pg.inner_text("#rcSum")
            # Record now → closes the card and starts the take (stubbed: the headless recorder is not the subject here)
            pg.evaluate("() => { window.__rec = 0; studio.record = () => { window.__rec++; }; }")
            pg.click("#rcGo")
            assert pg.evaluate("window.__rec") == 1 and pg.is_hidden("#readyCheck")
            assert pg.evaluate("studio.meterRunning()") is False            # the check's own mic is released
            # the health light: hidden until recording; while recording it names a problem (clipping now)
            pg.evaluate("() => KhReadyCheck.healthTick()")
            assert pg.is_hidden("#recHealth")
            pg.evaluate("() => { studio.prefs().cam = false; studio.isRecording = () => true; Object.assign(studio.meter, { voiceDb: -20, last: performance.now(), clipAt: performance.now() }); KhReadyCheck.healthTick(); }")
            assert pg.is_visible("#recHealth")
            h = pg.evaluate("KhReadyCheck.health()")
            assert h["light"] == "red" and any("clipping" in i for i in h["issues"]), h
            assert "clipping" in pg.get_attribute("#recHealth", "title")
            pg.evaluate("() => { Object.assign(studio.meter, { voiceDb: -20, last: performance.now(), clipAt: 0 }); KhReadyCheck.healthTick(); }")
            assert pg.evaluate("KhReadyCheck.health().light") == "green"
            pg.evaluate("() => { studio.isRecording = () => false; KhReadyCheck.healthTick(); }")
            assert pg.is_hidden("#recHealth")
            assert not errs, errs
            b.close()
    finally:
        srv.shutdown()
