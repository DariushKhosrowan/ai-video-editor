"""Presenter Studio — "the stage preview is off": the Camera panel says the REAL reason and fixes it in one click.

Report (2026-12-30): Test camera worked (Iriun Webcam 1280×720, 26 fps), "Show me — live cutout" was ticked, and the
panel said "Visuals are off (Preferences → Visuals off)". There was no such Preferences control: the switch is
View → Visuals off (save battery …), which the battery offer also ticks, and a project can remember it. Now:

* the red box names the cause and the menu path that exists (View → Visuals off, also Preferences → Prompter), and a
  "Turn visuals on" button turns them on, loads the stage and the cutout appears there (pixels checked);
* Upload-only mode → "Resume app"; an unloaded stage → "Start stage preview"; Prompter only → "Show the stage";
* a slow stage page says so after 8 s (not before, and not because of an earlier, unloaded page) with "Reload stage
  preview";
* Preferences → Prompter has the same Visuals off switch;
* Test camera → Cutout / Matte shows the cutout inside the panel with visuals off (no stage needed);
* the live engine learns an uncalibrated dim grey wall with a lamp (the reported room) instead of keeping half of it.

Headless Chromium, fake camera (a saturated green test pattern), WebGL2 via SwiftShader. Skipped without Playwright.
"""
import base64
import io
import json
import os
import threading
import time
import urllib.request

import numpy as np
import pytest

from khordegir.live import LiveApp
from khordegir.project import PKG_DIR

try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
pytestmark = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")

_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
GL = ["--autoplay-policy=no-user-gesture-required", "--no-proxy-server", "--enable-unsafe-swiftshader", "--use-angle=swiftshader",
      "--ignore-gpu-blocklist", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"]
PRES = PKG_DIR / "live_ui" / "presenter"


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(args=GL)
        yield b
        b.close()


@pytest.fixture()
def server(tmp_path):
    proj = tmp_path / "proj"
    proj.mkdir()
    (proj / "video.yaml").write_text("title: t\nslides:\n  - say: hello there\n    title: One\n  - say: two\n    title: Two\n", encoding="utf-8")
    app = LiveApp(proj)
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def _until(fn, what, timeout=25.0):
    end = time.time() + timeout
    last = None
    while time.time() < end:
        last = fn()
        if last:
            return last
        time.sleep(0.2)
    raise AssertionError(f"timed out waiting for {what} (last: {last!r})")


def _shot(page, clip):
    from PIL import Image
    return np.asarray(Image.open(io.BytesIO(page.screenshot(clip=clip))).convert("RGB")).astype(np.int16)


def _green(img):
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    return float(((g > 90) & (g > r + 45) & (g > b + 45)).mean())


_LAYER = "() => { const w = document.getElementById('stageFrame').contentWindow; return w && w.KhPresenterLayer ? w.KhPresenterLayer.status() : null }"


def _studio(browser, base, route=None):
    ctx = browser.new_context(viewport={"width": 1400, "height": 900}, permissions=["camera", "microphone"])
    held = []
    if route:
        ctx.route(route, lambda r: held.append(r))
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(base + "/studio", wait_until="domcontentloaded")
    page.wait_for_function("() => window.studio && window.studio.ready && !!window.KhPresenterPanel", timeout=40000)
    page.locator("body").click(position={"x": 5, "y": 5})
    return ctx, page, errs, held


def _box(page):
    return {"t": page.locator("#cpErrT").inner_text() if page.locator("#cpErr").is_visible() else "",
            "m": page.locator("#cpErrM").inner_text() if page.locator("#cpErr").is_visible() else "",
            "fix": page.locator("#cpFix").inner_text() if page.locator("#cpFix").is_visible() else ""}


def _cutout_on(page, layout="full"):
    page.evaluate("() => KhPresenterPanel.open()")
    page.evaluate(f"() => {{ KhPresenterPanel.setEnabled(true); KhPresenterPanel.switchTo({{ layout: '{layout}' }}); }}")


def _stage_green(page):
    st = page.evaluate(_LAYER)
    box = page.locator("#stageBox").bounding_box()
    s = box["width"] / 1920
    r = st["rect"]
    x0, y0 = max(0, r["x"]) * s, max(0, r["y"]) * s
    x1, y1 = min(1920, r["x"] + r["w"]) * s, min(1080, r["y"] + r["h"]) * s
    return _green(_shot(page, {"x": box["x"] + x0, "y": box["y"] + y0, "width": x1 - x0, "height": y1 - y0}))


def _drawn(page, layout="full"):
    return _until(lambda: (lambda s: s if s and (s.get("state") or {}).get("layout") == layout and s["opacity"] >= 0.99 and s["fps"] > 0 else None)(page.evaluate(_LAYER)),
                  f"the stage draws the presenter ({layout})", timeout=45)


# ------------------------------------------------------------------ true off → the real menu path + one click
def test_visuals_off_names_the_real_switch_and_one_click_turns_them_on(browser, server):
    ctx, page, errs, _ = _studio(browser, server)
    try:
        page.evaluate("() => studio.setVisualsOff(true)")
        assert page.get_attribute("#stageFrame", "src") == "about:blank"
        _cutout_on(page)
        _until(lambda: _box(page)["t"] == "Visuals are off", "red box: Visuals are off")
        b = _box(page)
        assert "View → Visuals off" in b["m"] and "Preferences → Prompter" in b["m"], b
        assert "Preferences → Visuals off" not in b["m"], b   # the path that never existed
        assert b["fix"] == "Turn visuals on"
        assert page.evaluate("() => KhPresenterPanel.stageCause()") == "visuals-off"
        # the reported state stays put however long it waits (no "did not start" mix-up later)
        time.sleep(9)
        assert _box(page)["t"] == "Visuals are off"
        page.locator("#cpFix").click()
        # straight after the click: loading — never the 8-second "did not start" from the old wait
        seen = set()
        end = time.time() + 3
        while time.time() < end:
            seen.add(_box(page)["t"]); time.sleep(0.2)
        assert "The stage preview did not start" not in seen, seen
        assert page.evaluate("() => studio.prefs().visualsOff") is False
        assert not page.locator("#mVisualsOff").is_checked() and not page.locator("#pVisualsOff").is_checked()
        _drawn(page)
        time.sleep(1.2)
        g = _stage_green(page)
        assert g > 0.25, f"after Turn visuals on only {g:.3f} of the presenter's box shows the camera"
        _until(lambda: page.locator("#cpErr").is_hidden(), "red box gone")
        assert page.evaluate("() => KhPresenterPanel.stageCause()") == "ok"
        assert not errs, errs
    finally:
        ctx.close()


def test_visuals_on_shows_no_box(browser, server):
    ctx, page, errs, _ = _studio(browser, server)
    try:
        _cutout_on(page, "corner")
        _drawn(page, "corner")
        for _ in range(10):  # well past the 8-second mark measured from the page load
            assert page.locator("#cpErr").is_hidden(), _box(page)
            time.sleep(1)
        assert page.evaluate("() => KhPresenterPanel.stageCause()") == "ok"
        assert not errs, errs
    finally:
        ctx.close()


def test_visuals_off_turn_on_refused_while_recording(browser, server):
    ctx, page, errs, _ = _studio(browser, server)
    try:
        page.evaluate("() => studio.setVisualsOff(true)")
        _cutout_on(page)
        page.evaluate("() => { window.studio.countingDown = true; }")
        _until(lambda: _box(page)["t"] == "Visuals are off" and page.locator("#cpFix").is_disabled(), "button disabled while a take runs")
        assert "Stop the recording first" in _box(page)["m"]
        page.evaluate("() => { window.studio.countingDown = false; }")
        _until(lambda: page.locator("#cpFix").is_enabled(), "enabled again")
        assert not errs, errs
    finally:
        ctx.close()


def test_preferences_has_the_visuals_off_switch(browser, server):
    ctx, page, errs, _ = _studio(browser, server)
    try:
        page.evaluate("() => studio.act('prefs')")
        page.wait_for_selector("#dlgPrefs[open]")
        pane = page.locator("section[data-pane='prompter']")
        assert pane.locator("#pVisualsOff").count() == 1
        assert "Visuals off" in pane.locator("[data-feature='prefs.visuals_off']").inner_text()
        page.locator("#pVisualsOff").check()
        _until(lambda: page.evaluate("() => studio.prefs().visualsOff") is True, "Preferences switch turns visuals off")
        assert page.locator("#mVisualsOff").is_checked()
        assert page.get_attribute("#stageFrame", "src") == "about:blank"
        page.locator("#pVisualsOff").uncheck()
        _until(lambda: page.evaluate("() => studio.prefs().visualsOff") is False, "and on again")
        assert page.get_attribute("#stageFrame", "src").startswith("/stage")
        assert not errs, errs
    finally:
        ctx.close()


# ------------------------------------------------------------------ Upload-only, Prompter only
def test_upload_only_mode_says_so_and_resume_brings_the_cutout(browser, server):
    ctx, page, errs, _ = _studio(browser, server)
    try:
        page.evaluate("() => KhPower.enter('')")
        _cutout_on(page)
        _until(lambda: "Upload-only" in _box(page)["t"], "red box: Upload-only")
        assert _box(page)["fix"] == "Resume app"
        page.locator("#cpFix").click()
        _until(lambda: not page.evaluate("() => KhPower.on"), "resumed")
        _drawn(page)
        _until(lambda: page.locator("#cpErr").is_hidden(), "red box gone")
        assert not errs, errs
    finally:
        ctx.close()


def test_prompter_only_layout_offers_show_the_stage(browser, server):
    ctx, page, errs, _ = _studio(browser, server)
    try:
        _cutout_on(page)
        _drawn(page)
        page.evaluate("() => studio.setLayout('prompter')")
        _until(lambda: _box(page)["t"] == "The stage is hidden", "red box: stage hidden")
        assert _box(page)["fix"] == "Show the stage"
        page.locator("#cpFix").click()
        _until(lambda: page.evaluate("() => studio.prefs().layout") == "side", "layout back to side by side")
        _until(lambda: page.locator("#cpErr").is_hidden(), "red box gone")
        assert not errs, errs
    finally:
        ctx.close()


# ------------------------------------------------------------------ slow stage page
def test_slow_stage_page_reported_after_8_seconds_and_reload_fixes_it(browser, server):
    ctx, page, errs, held = _studio(browser, server, route="**/stage?studio=1*")
    try:
        _cutout_on(page)
        time.sleep(3)
        assert page.locator("#cpErr").is_hidden(), _box(page)     # still within the 8 s grace
        assert page.evaluate("() => KhPresenterPanel.stageCause()") == "loading"
        _until(lambda: _box(page)["t"] == "The stage preview did not start", "slow stage reported", timeout=15)
        assert _box(page)["fix"] == "Reload stage preview"
        assert held, "the stage request was held"
        page.context.unroute("**/stage?studio=1*")
        for r in held:
            try:
                r.abort()
            except Exception:
                pass
        page.locator("#cpFix").click()
        _drawn(page)
        _until(lambda: page.locator("#cpErr").is_hidden(), "red box gone after reload")
        assert page.evaluate("() => studio.stageLoads") >= 1
    finally:
        ctx.close()


# ------------------------------------------------------------------ cutout preview in the panel, visuals off
def test_test_camera_cutout_preview_without_the_stage(browser, server):
    ctx, page, errs, _ = _studio(browser, server)
    try:
        page.evaluate("() => studio.setVisualsOff(true)")
        page.keyboard.press("Alt+9")
        page.wait_for_selector("#cpTest:not([hidden])")
        _until(lambda: page.evaluate("() => document.getElementById('cpTestVideo').videoWidth") > 0, "raw feed plays")
        # with the test open and the cutout off, the box still says why the stage is missing
        _until(lambda: _box(page)["t"] == "Visuals are off", "box while testing")
        assert page.locator("#cpErrTest").is_hidden()               # Test camera is already open
        page.locator("[data-tv='cutout']").click()
        page.wait_for_selector("#cpTestCut:not([hidden])")
        _until(lambda: page.evaluate("() => KhPresenterPanel._PV().frames") > 5, "the panel's cutout runs")
        time.sleep(0.5)
        bb = page.locator("#cpTestCut").bounding_box()
        g = _green(_shot(page, bb))
        assert g > 0.3, f"cutout preview shows only {g:.3f} of the camera"
        assert "Cutout preview" in page.locator("#cpTestCutInfo").inner_text()
        page.locator("[data-tv='matte']").click()
        time.sleep(0.8)
        img = _shot(page, bb)
        white = float(((img[..., 0] > 200) & (img[..., 1] > 200) & (img[..., 2] > 200)).mean())
        assert white > 0.3, f"matte view mostly kept (white) on the fake camera: {white:.3f}"
        page.locator("[data-tv='raw']").click()
        assert page.locator("#cpTestCut").is_hidden()
        _until(lambda: page.evaluate("() => KhPresenterPanel._PV().raf") == 0, "preview loop stopped")
        assert not errs, errs
    finally:
        ctx.close()


# ------------------------------------------------------------------ matte quality in the reported room (no calibration)
def _png(a):
    from PIL import Image
    b = io.BytesIO()
    Image.fromarray(np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8)).save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def _room(t, wall_level, seed=11):
    """A dim, cool grey wall (brighter at the top), a blown-out lamp low on the left with a warm glow, a dark speaker in
    the top-right corner, one person (dark hair and jacket, white shirt) — like the report's camera picture."""
    from khordegir.presenter_synth import Synth
    w, h = 640, 360
    s = Synth(w=w, h=h, seed=seed, shadow=0.12)
    L = s.layers(t)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    xn, yn = xx / w, yy / h
    lvl = wall_level * (1.08 - 0.30 * yn - 0.12 * xn)
    wall = np.stack([lvl * 0.97, lvl * 0.99, lvl * 1.02], -1)
    d = np.sqrt(((xn - 0.18) * w / h) ** 2 + (yn - 0.80) ** 2)
    core = np.clip(1 - d / 0.05, 0, 1) ** 0.5
    wall = np.clip(wall + (np.exp(-(d / 0.16) ** 2) * 0.35)[..., None] * np.array([1.0, 0.95, 0.85], np.float32), 0, 1)
    wall = wall * (1 - core[..., None]) + np.array([1, 0.99, 0.96], np.float32) * core[..., None]
    box = (xn > 0.86) & (yn < 0.38)
    wall[box] = [0.08, 0.08, 0.09]
    a = L["alpha"][..., None]
    img = np.clip(L["fg"] * a * 0.85 + wall * (1 - a) + np.random.default_rng(seed).normal(0, 0.012, wall.shape).astype(np.float32), 0, 1)
    return img.astype(np.float32), L["alpha"], s.fake_segmentation(L["alpha"], t), box, core > 0.05


_ENGINE = """async ([frames, masks, presets, look, auto, matte]) => {
  const load = (u) => new Promise((r, j) => { const i = new Image(); i.onload = () => r(i); i.onerror = j; i.src = u; });
  PresenterCore.setPresets(presets);
  const c = document.createElement("canvas"); c.width = 640; c.height = 360; document.body.appendChild(c);
  const e = new KhCutout(c, { procW: 640, procH: 360, autoPlate: auto }); e.setOpacity(1);
  const p = KhCutout.paramsFromLook(PresenterCore.resolveLook(look), null); p.drawBg = false; if (matte) p.matte = matte; e.setParams(p);
  for (let i = 0; i < frames.length; i++) {
    e.setSource(await load(frames[i]));
    const m = masks[i]; if (m) e.setMask(Uint8Array.from(atob(m[0]), (ch) => ch.charCodeAt(0)), m[1], m[2]);
    e.render();
  }
  return Array.from(e.readAlpha());
}"""


def _matte(browser, look, wall_level, seg=True, auto=True, blank_mask=False, n=24, matte=None):
    fr = [_room(1 + i / 30, wall_level) for i in range(n)]
    presets = json.loads((PKG_DIR / "assets" / "presenter" / "presets.json").read_text(encoding="utf-8"))
    page = browser.new_page()
    try:
        page.set_content("<html><body></body></html>")
        page.add_script_tag(path=str(PRES / "presenter-core.js"))
        page.add_script_tag(path=str(PRES / "cutout-gl.js"))
        def mk(m):
            m = np.zeros_like(m) if blank_mask else m
            return [base64.b64encode((np.clip(m, 0, 1) * 255).astype(np.uint8).tobytes()).decode(), m.shape[1], m.shape[0]]
        r = page.evaluate(_ENGINE, [[_png(f[0]) for f in fr], [mk(f[2]) if seg else None for f in fr], presets, look, auto, matte])
    finally:
        page.close()
    a = np.asarray(r, np.float32).reshape(360, 640) / 255
    _, gt, _, box, lamp = fr[-1]
    pa, pg = a > 0.5, gt > 0.5
    return {"iou": (pa & pg).sum() / max(1, (pa | pg).sum()), "wall": float((a[(gt < 0.02) & ~box] > 0.5).mean()),
            "lamp": float((a[lamp & (gt < 0.02)] > 0.5).mean()), "recall": (pa & pg).sum() / max(1, pg.sum())}


@pytest.mark.parametrize("look,level", [("dark-studio", 0.66), ("dark-studio", 0.5), ("neutral", 0.5)])
def test_uncalibrated_dim_wall_with_lamp_is_cut_cleanly(browser, look, level):
    q = _matte(browser, look, level)
    assert q["iou"] >= 0.95, q
    assert q["wall"] < 0.01, q        # the dim grey wall is removed, not kept as a grey veil
    assert q["lamp"] < 0.02, q        # the lamp too
    assert q["recall"] >= 0.97, q     # the person (white shirt included) stays whole


def test_old_fixed_plate_kept_the_dim_wall(browser):
    """The reason for the learned wall: with the fixed off-white plate the same room keeps a large part of the wall."""
    q = _matte(browser, "dark-studio", 0.5, auto=False, n=6, matte="key")   # the old room key (Matte → Room key)
    assert q["wall"] > 0.3, q


def test_key_alone_learns_the_wall_too(browser):
    q = _matte(browser, "dark-studio", 0.66, seg=False, matte="key")
    assert q["wall"] < 0.02, q


def test_person_the_model_misses_is_not_learned_into_the_wall(browser):
    # the person model returns nothing (turned away, a cartoon): the dark jacket / hair never fade into the plate
    q = _matte(browser, "dark-studio", 0.66, blank_mask=True, n=36, matte="key")
    assert q["recall"] >= 0.6, q
