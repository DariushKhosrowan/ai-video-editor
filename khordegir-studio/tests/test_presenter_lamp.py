"""Dark room + lamp capture (docs/CAMERA-SETTINGS-PLAN.md phase 4b): a desk lamp on him, the rest of the room dark, no
white wall and no calibration (presenter_synth.LampRoomSynth: a dark sweater and dark hair at the room's own level, a lit
lampshade in the background, ISO noise, drifting auto exposure).

* export (presenter_ml.MlMatter, ``capture``): Dark room + lamp keeps him and removes the room; Auto-detect switches
  itself on in the lamp scene and stays off on a white wall. The Auto-detect bug this file pins: his AVERAGE brightness
  (a dark sweater fills most of him) sat at the room's level, so Auto never switched on — it now compares his lit face
  (his brightest cells) with the room;
* live (cutout-gl.js in headless Chromium, the person-model matte): the same switch and the same cut, and
  KhCutout.lampLevels / lampAuto = presenter_ml.lamp_levels / lamp_auto on the same grid;
* the Studio: Camera panel → Camera → Capture buttons reach the live params (Dark room + lamp turns Background removal
  on), and video.yaml ``presenter_capture`` is the project's default.
"""
import base64
import os
import threading
import time

import numpy as np
import pytest

from khordegir import matting as mt
from khordegir import presenter_ml as pml
from khordegir.presenter_synth import LampRoomSynth, Synth

N = 12


@pytest.fixture(scope="module")
def lamp():
    s = LampRoomSynth()
    return s, [s.frame(i / 30.0) for i in range(N)]


def _export(fr, cap):
    m = pml.MlMatter(params={"capture": cap})
    for f in fr:
        a = m.alpha(f["image"], f["seg"])
    return m, a


def _fp(a, gt):
    return float((a[gt < 0.01] > 0.5).mean())


# ------------------------------------------------------------------ levels: the bug
def test_his_average_is_at_the_room_level_but_his_lit_face_is_not(lamp):
    s, fr = lamp
    f = fr[0]
    y = mt.luma(f["image"])
    gt = f["alpha"]
    room = float(y[gt < 0.01].mean())
    assert room < 0.08
    assert float(y[gt > 0.5].mean()) < 2.2 * room + 0.03         # the old "person average" test could never fire
    ry, lit, cov = pml.lamp_levels(*pml.grid_stats(y, gt))
    assert ry < 0.08 and cov > 0.1
    assert lit > max(0.15, 3 * ry), (ry, lit)                     # the lit face clearly above the room


def test_lamp_auto_hysteresis():
    on = False
    on = pml.lamp_auto(0.05, 0.40, 0.2, on)
    assert on
    assert pml.lamp_auto(0.15, 0.40, 0.2, on)                      # between the thresholds: stays on
    assert not pml.lamp_auto(0.20, 0.60, 0.2, on)                  # the room lit up: off
    assert not pml.lamp_auto(0.05, 0.08, 0.2, on)                  # he is no longer lit: off
    assert not pml.lamp_auto(0.15, 0.60, 0.2, False)               # not dim enough to switch on
    assert not pml.lamp_auto(0.05, 0.40, 0.01, False)              # nobody there


# ------------------------------------------------------------------ export
def test_export_dark_room_and_auto_cut_the_lamp_scene(lamp):
    s, fr = lamp
    gt = fr[-1]["alpha"]
    _, a0 = _export(fr, "")
    m1, a1 = _export(fr, "dark-room")
    m2, a2 = _export(fr, "auto")
    assert mt.iou(a0, gt) < 0.85                                   # the white-wall path loses his dark sweater
    assert mt.iou(a1, gt) >= 0.91 and _fp(a1, gt) < 0.015
    assert m2.lamp_on, (m2.room_y, m2.lit_y)                       # Auto-detect switched itself on
    assert mt.iou(a2, gt) >= 0.91 and _fp(a2, gt) < 0.015
    assert abs(mt.iou(a2, gt) - mt.iou(a1, gt)) < 0.01


def test_export_auto_stays_off_on_a_white_wall():
    w = Synth()
    fr = [w.frame(i / 30.0) for i in range(8)]
    _, a0 = _export(fr, "")
    m, a = _export(fr, "auto")
    assert not m.lamp_on and m.room_y > 0.5
    assert np.abs(a - a0).max() < 1e-5


def test_export_renderer_takes_the_project_capture():
    from khordegir import presenter_composite as pc
    r = pc.Renderer({"slides": [{"say": "x"}], "presenter_capture": "lamp"}, {"params": {"cutout": True}, "events": []},
                    None, None, None, (320, 180), 30.0, "fast", None)
    assert r.capture == "dark-room"
    r2 = pc.Renderer({"slides": [{"say": "x"}], "presenter_capture": "lamp"}, {"params": {"cutout": True, "capture": "auto"}, "events": []},
                     None, None, None, (320, 180), 30.0, "fast", None)
    assert r2.capture == "auto"                                    # the take's choice wins


# ------------------------------------------------------------------ browser
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
browser_only = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")

if _HAVE_PW:
    from test_presenter_browser import ARGS, PRES, _png  # noqa: E402

_RUN = """async ([frames, masks, w, h, params]) => {
  const load = (u) => new Promise((r, j) => { const i = new Image(); i.onload = () => r(i); i.onerror = j; i.src = u; });
  const c = document.createElement("canvas"); c.width = w; c.height = h; document.body.appendChild(c);
  const e = new KhCutout(c, { procW: w, procH: h });
  e.setParams(params); e.setOpacity(1);
  for (let i = 0; i < frames.length; i++) {
    e.setSource(await load(frames[i]));
    const m = masks[i]; e.setMask(Uint8Array.from(atob(m[0]), (ch) => ch.charCodeAt(0)), m[1], m[2]);
    e.render();
  }
  const st = e.stats() || {};
  return { alpha: Array.from(e.readAlpha()), lamp: e.lampOn(), roomY: e.roomY, litY: e.litY, st: { lamp: st.lamp, roomY: st.roomY, personY: st.personY } };
}"""


@pytest.fixture(scope="module")
def browser():
    if not _HAVE_PW:
        pytest.skip("playwright not installed")
    with sync_playwright() as p:
        b = p.chromium.launch(args=ARGS)
        yield b
        b.close()


def _masks(fr):
    return [[base64.b64encode((np.clip(f["seg"], 0, 1) * 255).astype(np.uint8).tobytes()).decode(), f["seg"].shape[1], f["seg"].shape[0]] for f in fr]


def _live(browser, fr, params):
    page = browser.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    page.set_content("<html><body style='margin:0;background:#000'></body></html>")
    page.add_script_tag(path=str(PRES / "cutout-gl.js"))
    h, w = fr[0]["alpha"].shape
    r = page.evaluate(_RUN, [[_png(f["image"]) for f in fr], _masks(fr), w, h, params])
    page.close()
    assert not errs, errs
    return np.array(r["alpha"], np.float32).reshape(h, w) / 255.0, r


@browser_only
def test_live_gpu_auto_detect_and_dark_room_cut_the_lamp_scene(browser, lamp):
    s, fr = lamp
    gt = fr[-1]["alpha"]
    a0, r0 = _live(browser, fr, {})
    a1, r1 = _live(browser, fr, {"capture": "dark-room"})
    a2, r2 = _live(browser, fr, {"capture": "auto"})
    assert r0["lamp"] == 0 and r1["lamp"] == 1
    assert r2["lamp"] == 1 and r2["st"]["lamp"] == 1, r2            # Auto-detect switched on
    assert r2["st"]["roomY"] < 0.08 and r2["litY"] > 3 * r2["st"]["roomY"]
    i0, i1, i2 = mt.iou(a0, gt), mt.iou(a1, gt), mt.iou(a2, gt)
    assert i1 >= 0.9 and i2 >= 0.9 and i1 > i0 + 0.05, (i0, i1, i2)
    assert _fp(a2, gt) < 0.02
    _, a_exp = _export(fr, "auto")
    assert abs(i2 - mt.iou(a_exp, gt)) < 0.03                       # live = export


@browser_only
def test_live_auto_stays_off_on_a_white_wall(browser):
    w = Synth()
    fr = [w.frame(i / 30.0) for i in range(N)]
    _, r = _live(browser, fr, {"capture": "auto"})
    assert r["lamp"] == 0 and r["roomY"] > 0.5


@browser_only
def test_live_lamp_levels_equal_export(browser):
    rng = np.random.default_rng(3)
    px = rng.integers(0, 256, (18, 32, 4)).astype(np.uint8)
    px[..., 3] = np.where(rng.random((18, 32)) < 0.3, 255, rng.integers(0, 120, (18, 32)))
    page = browser.new_page()
    page.set_content("<html><body></body></html>")
    page.add_script_tag(path=str(PRES / "cutout-gl.js"))
    got = page.evaluate("(px) => { const l = KhCutout.lampLevels(Uint8Array.from(px)); return [l.room, l.lit, l.coverage, KhCutout.lampAuto(0.05, 0.4, 0.2, false), KhCutout.lampAuto(0.05, 0.08, 0.2, true)]; }",
                        px.ravel().tolist())
    page.close()
    y = (0.299 * px[..., 0] + 0.587 * px[..., 1] + 0.114 * px[..., 2]) / 255.0
    want = pml.lamp_levels(y, px[..., 3] / 255.0)
    assert np.allclose(got[:3], want, atol=1e-4), (got, want)
    assert got[3] is True and got[4] is False


@pytest.fixture()
def server(tmp_path):
    from khordegir.live import LiveApp
    proj = tmp_path / "proj"
    proj.mkdir()
    (proj / "video.yaml").write_text("title: t\npresenter_capture: dark room\nslides:\n  - say: hello there\n    title: One\n", encoding="utf-8")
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


@browser_only
def test_studio_capture_buttons_and_project_default(browser, server):
    base, app = server
    ctx = browser.new_context(viewport={"width": 1500, "height": 950}, permissions=["camera", "microphone"])
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    try:
        page.goto(base + "/studio")
        page.wait_for_function("() => !!window.KhPresenterPanel", timeout=30000)
        page.evaluate("() => KhPresenterPanel.open()")
        # video.yaml presenter_capture: dark room → the project's default is shown selected
        _until(lambda: page.evaluate("() => { const b = document.querySelector('[data-capture=\"dark-room\"]'); return !!b && b.classList.contains('on'); }"), "project default selected")
        assert "Only you are kept" in page.evaluate("() => document.getElementById('cpCaptureStat').textContent")
        # Auto-detect
        page.click("[data-capture='auto']")
        _until(lambda: (app.state.presenter.get("params") or {}).get("capture") == "auto", "auto in the live params")
        assert app.state.presenter["params"]["room"] == "auto"
        assert page.evaluate("() => document.querySelector('[data-capture=\"auto\"]').getAttribute('aria-checked')") == "true"
        # White wall
        page.click("[data-capture='white-wall']")
        _until(lambda: (app.state.presenter.get("params") or {}).get("capture") == "white-wall", "white wall")
        assert app.state.presenter["params"]["room"] == "wall"
        # Dark room + lamp: also turns Background removal on
        page.evaluate("() => KhPresenterPanel.setParams && KhPresenterPanel.setParams({ cutout: false })")
        page.click("[data-capture='dark-room']")
        _until(lambda: (app.state.presenter.get("params") or {}).get("capture") == "dark-room", "dark room")
        pr = app.state.presenter["params"]
        assert pr["room"] == "dark" and pr.get("cutout") is True
        # the stage's engine gets it
        _until(lambda: page.evaluate("() => { const w = document.getElementById('stageFrame').contentWindow, L = w && w.KhPresenterLayer && w.KhPresenterLayer._L; return !!(L && L.params && L.params.capture === 'dark-room'); }"), "stage got the capture", 20)
        assert not errs, errs
    finally:
        ctx.close()
