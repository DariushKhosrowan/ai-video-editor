"""Smart camera + Smart look + vignette / drop shadow — the natural camera (Background removal off).

* the script cues (hooks, key lines, dates), the voice's sentence breaks and the hands' motion drive the virtual camera
  as each intensity says (Calm / Dynamic / Viral), Alt+Z punches in, and the moves replay identically on Export
  (smart-camera.js zoomAt == smart_look.smart_zoom_at);
* Smart look's face stats are the same live and on Export (smart-look.js faceStats == smart_look.face_stats), a dark,
  blue-cast picture is brought to a natural exposure and white balance, a dark side is lifted, the warm grade warms;
* the vignette darkens the window's edges gently and leaves its centre alone; the drop shadow shows only under a corner
  bubble / side window, never over the full-screen camera;
* the stabilizer finds and takes out a camera shake (live and Export agree);
* in a real browser: the shader compiles and does the same as the export maths; the stage layer applies a Smart camera
  move posted by the Camera panel.
"""
import json
import os
import shutil
import subprocess
import threading
import urllib.request
from pathlib import Path

import numpy as np
import pytest

from khordegir import presenter_composite as pc
from khordegir import presenter_studio as ps
from khordegir import smart_look as sl
from khordegir.project import PKG_DIR

PRES = PKG_DIR / "live_ui" / "presenter"
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
needs_pw = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
ARGS = ["--no-proxy-server", "--enable-unsafe-swiftshader", "--use-angle=swiftshader", "--ignore-gpu-blocklist",
        "--autoplay-policy=no-user-gesture-required"]


def _node(js):
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    out = subprocess.run([node, "-e", js], capture_output=True, text=True, timeout=60, cwd="/")
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def _load(name):
    return ("const vm=require('vm'),fs=require('fs');const m={exports:{}};vm.runInNewContext(fs.readFileSync(%s,'utf8'),{module:m,globalThis:{}});"
            % json.dumps(str(PRES / name)))


# ---------------------------------------------------------------------------------------------------- smart camera
SCRIPT = [{"say": "What if everything you knew about Rome was wrong?"},      # 1 hook (also the first beat)
          {"say": "The city had a million people."},                        # 2 plain
          {"say": "In 79 AD, Vesuvius buried Pompeii."},                    # 3 date
          {"say": "People walked to the market."},                          # 4 plain
          {"say": "And that's why the empire never recovered."},             # 5 key
          {"say": "Bread was cheap."}]                                      # 6 plain


def _drive(intensity):
    """A scripted session: beats every 8 s, speech in sentences with pauses, a burst of hand motion at 30 s."""
    js = _load("smart-camera.js") + """
    const SC = m.exports; const sc = new SC({ intensity: %s }); sc.setBeats(%s);
    const ev = [];
    for (let i = 0; i <= 480; i++) {            // 48 s at 10 Hz
      const t = i / 10;
      if (i %% 80 === 0) { const mv = sc.onBeat(i / 80 + 1, t); if (mv) ev.push(mv); }
      const inSentence = (t %% 4) < 3.2;        // 3.2 s of speech, 0.8 s of pause
      const motion = t > 30 && t < 31.5 ? 0.9 : 0.05;
      const mv = sc.update(t, inSentence ? -22 : -70, motion); if (mv) ev.push(mv);
      if (Math.abs(t - 29) < 1e-6 || Math.abs(t - 40) < 1e-6) { const p = sc.punch(t); if (p) ev.push(p); }   // Alt+Z
    }
    console.log(JSON.stringify({ moves: sc.moves, cues: %s.map((b, i) => SC.analyzeLine(b.say, i)),
      at: [0, 0.3, 1.0, 5, 9, 17, 24.5, 30.5, 40.1, 47].map((t) => SC.zoomAt(sc.moves, t)), z40: SC.zoomAt(sc.moves, 40.6) }));
    """ % (json.dumps(intensity), json.dumps(SCRIPT), json.dumps(SCRIPT))
    return _node(js)


def test_script_cues_hooks_dates_and_key_lines():
    r = _drive("dynamic")
    kinds = [c["kind"] for c in r["cues"]]
    assert kinds == ["hook", "", "date", "", "key", ""]


@pytest.mark.parametrize("intensity", ["calm", "dynamic", "viral"])
def test_smart_camera_moves_by_intensity(intensity):
    r = _drive(intensity)
    moves = r["moves"]
    p = {"calm": (1.12, 1.18), "dynamic": (1.22, 1.30), "viral": (1.38, 1.45)}[intensity]
    reasons = [m["reason"] for m in moves]
    assert moves[0]["reason"] == "hook" and moves[0]["t"] == 0 and moves[0]["zoom"] == p[1]   # the hook: punch in at once
    assert "date" in reasons or intensity == "calm"           # a date line punches in (Calm may still be holding)
    assert "hands" in reasons                                 # the hands moved at 30 s → pulled back wide
    hands = next(m for m in moves if m["reason"] == "hands")
    assert hands["zoom"] == 1 and 30 <= hands["t"] < 30.3
    assert any(m["reason"] == "manual" and m["t"] == 29 for m in moves)        # Alt+Z at 29 s punched in
    assert abs(r["z40"] - p[1]) < 1e-9                                         # after Alt+Z at 40 s: close
    sentence = [m for m in moves if m["reason"] == "sentence"]
    if intensity == "calm":
        assert not sentence                                   # Calm never cuts on sentences
        assert all(m["ease"] >= 0.6 for m in moves if m["reason"] not in ("manual", "manual-out"))
    else:
        assert sentence and all(m["ease"] == 0 for m in sentence)   # Dynamic / Viral: hard cuts on sentence breaks
    if intensity == "viral":
        assert len(sentence) >= len(_drive("dynamic")["moves"]) // 3
        assert moves[0]["ease"] == 0                          # Viral punches are cuts
    # no move during the hands' hold (2 s after the motion)
    assert not [m for m in moves if hands["t"] < m["t"] < hands["t"] + 1.9 and m["reason"] not in ("hands",)]


def test_smart_moves_replay_identically_on_export():
    r = _drive("dynamic")
    moves = [{"t": m["t"], "zoom": m["zoom"], "ease": m["ease"]} for m in r["moves"]]
    side = {"events": [{"t": m["t"], "smartZoom": m["zoom"], "smartEase": m["ease"]} for m in moves]}
    got = sl.smart_moves(side)
    assert got == sorted(moves, key=lambda m: m["t"])
    for t, want in zip([0, 0.3, 1.0, 5, 9, 17, 24.5, 30.5, 40.1, 47], r["at"]):
        assert abs(sl.smart_zoom_at(got, t) - want) < 1e-9, t
    assert sl.smart_zoom_at([], 3) == 1.0
    # an eased move is half-way at half its ease
    assert abs(sl.smart_zoom_at([{"t": 1, "zoom": 1.4, "ease": 2}], 2) - 1.2) < 1e-9


# ---------------------------------------------------------------------------------------------------- smart look
def _face_scene(h=54, w=96, light=0.35, cast=(0.85, 1.0, 1.25), dark_side=False):
    """A dim, blue-cast room with a skin-toned face in the head area."""
    img = np.zeros((h, w, 3), np.float64)
    img[:] = np.array([0.45, 0.45, 0.45])
    yy, xx = np.mgrid[0:h, 0:w]
    face = ((xx - w / 2) / (w * 0.13)) ** 2 + ((yy - h * 0.33) / (h * 0.2)) ** 2 < 1
    img[face] = [0.78, 0.57, 0.45]
    img *= light * np.array(cast) / 0.45 * 0.9
    if dark_side:
        img[:, : w // 3] *= 0.45
    return np.clip(img, 0, 1)


def test_face_stats_match_live_and_export():
    img = (_face_scene() * 255 + 0.5).astype(np.uint8)
    rgba = np.dstack([img, np.full(img.shape[:2], 255, np.uint8)])
    js = _load("smart-look.js") + "const SL=m.exports;const d=Uint8Array.from(%s);console.log(JSON.stringify(SL.faceStats(d,96,54,[0.3,0.1,0.7,0.6])));" % json.dumps(rgba.ravel().tolist())
    live = _node(js)
    exp = sl.face_stats(img, (0.3, 0.1, 0.7, 0.6))
    for k in ("faceLuma", "meanLuma", "denoise", "skin", "exposure"):
        assert abs(live[k] - exp[k]) < 2e-3, (k, live[k], exp[k])
    for a, b in zip(live["gain"], exp["gain"]):
        assert abs(a - b) < 2e-3
    assert exp["skin"] > 0.2                                     # the face was found


def test_smart_look_fixes_exposure_white_balance_and_lifts_the_dark_side():
    raw = _face_scene(270, 480, light=0.3, dark_side=True).astype(np.float32)
    st = sl.face_stats((raw * 255).astype(np.uint8)[::5, ::5])
    assert st["exposure"] > 1.2                                  # a dark face is brightened
    out = sl.apply_look(raw, st, dict(sl.LOOK_DEFAULTS))
    yy, xx = np.mgrid[0:270, 0:480]
    face = ((xx - 240) / (480 * 0.13)) ** 2 + ((yy - 270 * 0.33) / (270 * 0.2)) ** 2 < 0.6
    fl = float((out[face] @ sl.LW).mean())
    assert 0.38 < fl < 0.62, fl                                  # the face lands near a natural exposure
    wall = out[200:260, 300:470].reshape(-1, 3).mean(0)
    assert abs(wall[2] / wall[0] - 1) < abs(raw[200:260, 300:470].reshape(-1, 3).mean(0)[2] / raw[200:260, 300:470].reshape(-1, 3).mean(0)[0] - 1)
    # even lighting lifts the dark side more than plain exposure would
    flat = sl.apply_look(raw, st, dict(sl.LOOK_DEFAULTS, even=0.0))
    assert out[:, :100].mean() > flat[:, :100].mean() * 1.08
    # highlights roll off: nothing clips hard
    hot = sl.apply_look(np.full((40, 40, 3), 0.95, np.float32), {"gain": [1.3, 1.3, 1.3], "denoise": 0}, dict(sl.LOOK_DEFAULTS, even=0))
    assert hot.max() < 0.99
    # warm grade: warmer (more red than blue) than without
    warm = sl.apply_look(raw, st, dict(sl.LOOK_DEFAULTS, warm=0.8))
    assert (warm[..., 0] - warm[..., 2]).mean() > (out[..., 0] - out[..., 2]).mean() + 0.02
    # Smart look off: the camera untouched
    assert np.array_equal(sl.apply_look(raw, st, dict(sl.LOOK_DEFAULTS, on=False)), raw)


def test_low_light_denoise_keeps_edges():
    rng = np.random.default_rng(3)
    base = np.zeros((60, 60, 3), np.float32)
    base[:, 30:] = 0.6
    noisy = np.clip(base + rng.normal(0, 0.04, base.shape).astype(np.float32), 0, 1)
    dn = sl.denoise(noisy, 1.0)
    assert dn[:, 5:25].std() < noisy[:, 5:25].std() * 0.75      # flat area: less noise
    assert dn[:, 32:].mean() - dn[:, :28].mean() > 0.55          # the edge stays sharp


def test_vignette_gentle_and_shadow_only_for_windows():
    W, H = 480, 270
    full = (0, 0, W, H)
    v = sl.vignette_in_window(full, 0.18, W, H)
    assert v[H // 2, W // 2] == 1.0 and 0.65 < v[0, 0] < 0.85    # gentle at 0.18: the corners darker, the centre untouched
    assert sl.vignette_in_window(full, 0.0, W, H).min() == 1.0
    corner = (W - 130, H - 130 - 10, 110, 110)
    sh = sl.shadow_alpha(corner, 15, 0.6, W, H)
    assert sh[int(corner[1] + corner[3] + 6), int(corner[0] + 55)] > 0.1    # under the bubble
    assert sh[int(corner[1] + 55), int(corner[0] + 55)] == 0                # never inside it
    assert sh[20, 20] == 0                                                  # far away: nothing


def test_stabilizer_takes_out_a_shake():
    rng = np.random.default_rng(1)
    tex = rng.random((90, 160)).astype(np.float64)
    from PIL import Image
    tex = np.asarray(Image.fromarray((tex * 255).astype(np.uint8)).resize((800, 450), Image.BILINEAR), np.float64) / 255
    st = sl.Stabilizer()
    shake = [0, 2, -1, 3, 0, -2, 1, 0]
    cors = []
    for i, s in enumerate(shake):
        fr = np.roll(tex, s * 10, axis=1)     # 10 camera px = 1 small px at 800 wide
        y = sl.luma_small(np.dstack([fr] * 3))
        cors.append(st.step(y, 1 / 30))
    # the correction moves against the shake (a jump to the right is pushed back to the left)
    assert cors[1][0] < 0 and cors[3][0] < 0 and cors[2][0] > cors[1][0]
    assert all(abs(c[0]) <= sl.SW * 0.02 + 1e-9 for c in cors)
    # live and Export find the same shift
    a = sl.luma_small(np.dstack([tex] * 3)); b = sl.luma_small(np.dstack([np.roll(tex, 20, axis=1)] * 3))
    js = _load("smart-look.js") + "const SL=m.exports;console.log(JSON.stringify(SL.bestShift(Float32Array.from(%s),Float32Array.from(%s))));" % (
        json.dumps(a.ravel().round(4).tolist()), json.dumps(b.ravel().round(4).tolist()))
    assert tuple(_node(js)) == sl.best_shift(a, b) == (2, 0)


# ---------------------------------------------------------------------------------------------------- export
def test_corner_vignette_default_is_visible_and_never_darkens_the_face():
    W, H = 640, 360
    win, rad = (0, 0, W, H), 18
    assert sl.LOOK_DEFAULTS["vignette"] == 0.4
    v = sl.vignette_in_window(win, sl.LOOK_DEFAULTS["vignette"], W, H, rad)
    # the centre and the whole face area (inside ~half the window) are untouched
    assert v[H // 2, W // 2] == 1.0
    assert v[int(H * 0.25):int(H * 0.75), int(W * 0.35):int(W * 0.65)].min() == 1.0
    # clearly visible corners, a smooth falloff: corner < edge middle < centre, and no step anywhere
    assert 0.4 < v[2, 2] < 0.6 and v[2, 2] < v[H // 2, 3] < 0.8 and v[2, 2] < v[3, W // 2] < 0.85
    assert np.abs(np.diff(v, axis=1)).max() < 0.08 and np.abs(np.diff(v, axis=0)).max() < 0.08
    # the soft inner shadow along the edges: the rim is darker than a point a little inside it
    assert v[H // 2, 2] < v[H // 2, 40] - 0.1
    # stronger with the slider, symmetric, deterministic (hashed)
    v2 = sl.vignette_in_window(win, 0.8, W, H, rad)
    assert v2[2, 2] < v[2, 2] and v2[H // 2, W // 2] == 1.0
    assert np.allclose(v, v[:, ::-1], atol=1e-5) and np.allclose(v, v[::-1], atol=1e-5)
    import hashlib
    h = lambda a: hashlib.sha256(np.round(a, 5).tobytes()).hexdigest()
    assert h(v) == h(sl.vignette_in_window(win, 0.4, W, H, rad))


def test_camera_panel_corner_shadow_slider_and_live_default():
    js = (PRES / "camera-panel.js").read_text()
    assert 'data-look-s="vignette" min="0" max="1"' in js and "Corner shadow" in js
    assert "vignette: 0.4" in (PRES / "smart-look.js").read_text() and "vignette: 0.4" in js


CW, CH = 1280, 720


def _take(tmp, params, events=(), layout="full", secs=1.0, light=0.3):
    rec = tmp / "recordings"
    rec.mkdir(parents=True, exist_ok=True)
    take = rec / "take-001.webm"
    take.write_bytes(b"\x1aE\xdf\xa3")
    frame = (_face_scene(CH, CW, light=light) * 255 + 0.5).astype(np.uint8)
    n = int(secs * 30)
    cam = rec / "take-001.camera.webm"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{CW}x{CH}", "-r", "30", "-i", "-",
                    "-c:v", "libvpx-vp9", "-crf", "20", "-b:v", "0", "-deadline", "realtime", "-cpu-used", "8", str(cam)],
                   input=frame.tobytes() * n, capture_output=True, check=True)
    side = {"camera": cam.name, "offset": 0, "duration": secs, "enabled": True, "params": params,
            "events": [{"t": 0, "layout": layout, "pos": "br", "size": 0.24}] + list(events)}
    (rec / "take-001.presenter.json").write_text(json.dumps(side))
    return take


def _frames(path, n=None):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, 1080, 1920, 3).astype(np.float32) / 255
    return a


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg")
def test_export_applies_smart_look_and_replays_the_smart_camera(tmp_path):
    ev = [{"t": 0.5, "smartZoom": 1.5, "smartEase": 0}]
    take = _take(tmp_path, {"cutout": False, "crop": "wide", "look": {"on": True, "stabilize": False, "vignette": 0.18}}, ev)
    out = tmp_path / "o.mp4"
    pc.render_take(take, out, data={}, project=tmp_path)
    fr = _frames(out)
    first, last = fr[2], fr[-2]
    # Smart look: the dim face (luma ≈ 0.2 raw) is brought up
    face = first[300:400, 900:1020].reshape(-1, 3).mean(0)
    assert float(face @ sl.LW) > 0.33, face
    # the vignette: corners darker than the edge centres
    assert first[5:40, 5:40].mean() < first[5:40, 940:980].mean()
    # the smart camera's punch-in at 0.5 s: the face is bigger in the last frame (wider dark-skin span across the middle row)
    span = lambda f: int(((f[360, :, 0] - f[360, :, 2]) > 0.12).sum())
    assert span(last) > span(first) * 1.3, (span(first), span(last))
    # Smart look off: the raw dim picture
    take2 = _take(tmp_path / "b", {"cutout": False, "crop": "wide", "look": {"on": False, "vignette": 0}})
    out2 = tmp_path / "o2.mp4"
    pc.render_take(take2, out2, data={}, project=tmp_path)
    face2 = _frames(out2)[2][300:400, 900:1020].reshape(-1, 3).mean(0)
    assert float(face2 @ sl.LW) < float(face @ sl.LW) - 0.08


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg")
def test_export_corner_bubble_gets_a_drop_shadow(tmp_path):
    take = _take(tmp_path, {"cutout": False, "crop": "medium", "look": {"on": False, "shadow": 1.0, "vignette": 0}}, layout="corner", light=0.6)
    out = tmp_path / "o.mp4"
    pc.render_take(take, out, data={}, project=tmp_path)
    f = _frames(out)[3]
    x, y, w, h = ps.camera_window({"layout": "corner", "pos": "br", "size": 0.24})
    below = f[int(y + h + 8):int(y + h + 14), int(x + w * 0.3):int(x + w * 0.7)].mean()
    far = f[200:260, 200:400].mean()
    assert below < far - 0.005 or far < 0.02, (below, far)      # the dark stage gets darker under the bubble


# ---------------------------------------------------------------------------------------------------- browser
_SHADER = """async ([scene, look, stats, state]) => {
  const im = document.createElement("canvas"); im.width = scene.w; im.height = scene.h;
  const g = im.getContext("2d"), d = g.createImageData(scene.w, scene.h); d.data.set(scene.rgba); g.putImageData(d, 0, 0);
  const c = document.createElement("canvas"); c.width = 1920; c.height = 1080; document.body.appendChild(c);
  const n = new KhSmartLookCam(c); n.setSource(im); n.setOpacity(1); n.setLook(look); n.setStats(stats);
  const win = PresenterCore.cameraWindow(state);
  n.setPlacement(PresenterCore.cropPlacement("wide", scene.w, scene.h, win), win, PresenterCore.windowRadius(state));
  if (!n.render()) return { err: "no render", kind: n.kind };
  const px = n.readPixels(), at = (x, y) => { const k = ((px.h - 1 - y) * px.w + x) * 4; return [px.data[k], px.data[k + 1], px.data[k + 2], px.data[k + 3]]; };
  const pts = {}; for (const [k, x, y] of scene.pts) pts[k] = at(x, y);
  return { kind: n.kind, pts };
}"""


@needs_pw
def test_smart_look_shader_matches_the_export_maths():
    sc = (_face_scene(180, 320, light=0.3, dark_side=True) * 255 + 0.5).astype(np.uint8)
    rgba = np.dstack([sc, np.full(sc.shape[:2], 255, np.uint8)])
    from PIL import Image
    st = sl.face_stats(np.asarray(Image.fromarray(sc).resize((96, 54), Image.BILINEAR)))
    look = dict(sl.LOOK_DEFAULTS, vignette=0.0, denoise=0.0)
    ref = sl.apply_look(sc.astype(np.float32) / 255, st, look)
    # sample points (output px for the full-screen window: 320×180 camera → ×6)
    pts = [("face", 960, 360), ("wall", 1600, 800), ("dark", 200, 800)]
    with sync_playwright() as p:
        b = p.chromium.launch(args=ARGS)
        pg = b.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.set_content("<html><body style='margin:0'></body></html>")
        for f in ("presenter-core.js", "natural-cam.js", "smart-look.js"):
            pg.add_script_tag(path=str(PRES / f))
        r = pg.evaluate(_SHADER, [{"w": 320, "h": 180, "rgba": rgba.ravel().tolist(), "pts": pts}, look, st, {"layout": "full"}])
        # the vignette + the drop shadow on a corner window
        r2 = pg.evaluate(_SHADER, [{"w": 320, "h": 180, "rgba": rgba.ravel().tolist(), "pts": [("centre", 1700, 870), ("below", 1700, 1050), ("far", 300, 300)]},
                                   dict(look, on=False, vignette=0.4, shadow=1.0), st, {"layout": "corner", "pos": "br", "size": 0.24}])
        b.close()
    assert not errs, errs
    assert r["kind"] == "webgl2", r
    for k, x, y in pts:
        want = ref[y // 6, x // 6] * 255
        got = np.array(r["pts"][k][:3], np.float64)
        assert np.abs(got - want).max() < 22, (k, got, want)   # same look (the shader's mip ≈ the export's box blur)
    assert r2["pts"]["below"][3] > 20                            # the drop shadow under the corner bubble
    assert r2["pts"]["far"][3] == 0                              # and nothing far from it


@needs_pw
def test_corner_vignette_shader_matches_the_export():
    sc = np.full((180, 320, 3), 200, np.uint8)
    rgba = np.dstack([sc, np.full(sc.shape[:2], 255, np.uint8)])
    look = dict(sl.LOOK_DEFAULTS, on=False, vignette=0.4, shadow=0.0)
    state = {"layout": "full"}
    win = ps.camera_window(state)
    rad = ps.window_radius(state)
    ref = sl.vignette_in_window(win, 0.4, 1920, 1080, rad) * 200
    pts = [("c", 960, 540), ("corner", 30, 30), ("edge", 6, 540), ("top", 960, 8), ("mid", 300, 250), ("br", 1880, 1050)]
    with sync_playwright() as p:
        b = p.chromium.launch(args=ARGS)
        pg = b.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.set_content("<html><body style='margin:0'></body></html>")
        for f in ("presenter-core.js", "natural-cam.js", "smart-look.js"):
            pg.add_script_tag(path=str(PRES / f))
        r = pg.evaluate(_SHADER, [{"w": 320, "h": 180, "rgba": rgba.ravel().tolist(), "pts": pts}, look, {"gain": [1, 1, 1], "denoise": 0}, state])
        b.close()
    assert not errs, errs
    assert r["kind"] == "webgl2", r
    for k, x, y in pts:
        got = r["pts"][k]
        if got[3] < 250:      # a rounded corner pixel outside the window: nothing to compare
            continue
        assert abs(got[0] - ref[y, x]) <= 3, (k, got, ref[y, x])


# ---------------------------------------------------------------------------------------------------- feeds + panel
def test_hand_motion_score_ignores_a_light_change_and_sees_the_hands():
    r = _node(_load("smart-camera.js") + """
    const S = m.exports, W = 64, H = 36, a = new Float32Array(W * H).fill(100);
    const light = a.map((v) => v + 40);                                   // auto exposure / a lamp switched on
    const face = a.slice(); for (let y = 2; y < 14; y++) for (let x = 26; x < 38; x++) face[y * W + x] = 190;   // the head moves (top)
    const hands = a.slice(); for (let y = 18; y < 34; y++) for (let x = 8; x < 30; x++) hands[y * W + x] = 200;  // a hand gesture (below)
    console.log(JSON.stringify({ still: S.motionScore(a, a, W, H), light: S.motionScore(a, light, W, H), face: S.motionScore(a, face, W, H),
      hands: S.motionScore(a, hands, W, H), none: S.motionScore(null, a, W, H) }));""")
    assert r["still"] == 0 and r["light"] == 0 and r["face"] == 0 and r["none"] == 0
    assert r["hands"] > 0.5                       # above every intensity's motionPull → the camera pulls back


def test_server_publishes_the_smart_camera_move(tmp_path):
    from khordegir.live import LiveApp
    proj = tmp_path / "p"
    proj.mkdir()
    (proj / "video.yaml").write_text("title: t\nslides:\n  - say: hello\n", encoding="utf-8")
    app = LiveApp(proj)
    seq0 = int(app.state.presenter.get("seq") or 0)
    out = app.state.set_presenter({"smart": {"seq": 7, "zoom": 1.3, "ease": 0.45, "reason": "hook"}, "bogus": 1})
    assert out["smart"] == {"seq": 7, "zoom": 1.3, "ease": 0.45, "reason": "hook"} and "bogus" not in out
    assert out["seq"] == seq0 + 1
    assert app.state.wait_presenter(seq0, 0.1)["smart"]["zoom"] == 1.3


GL = ARGS + ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"]
_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))


@needs_pw
def test_camera_panel_smart_controls_alt_z_and_the_take_log(tmp_path):
    from khordegir.live import LiveApp
    import time
    proj = tmp_path / "p"
    proj.mkdir()
    (proj / "video.yaml").write_text("title: t\nslides:\n  - say: hello there\n    title: One\n"
                                     "  - say: Imagine a city buried in ash in 79 AD.\n    title: Two\n", encoding="utf-8")
    srv = LiveApp(proj).make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    live = lambda: json.loads(_NOPROXY.open(base + "/live/presenter", timeout=10).read())["state"]   # noqa: E731

    def until(fn, what, timeout=30.0):
        end = time.time() + timeout
        while time.time() < end:
            v = fn()
            if v:
                return v
            time.sleep(0.2)
        raise AssertionError("timed out: " + what)
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=GL)
            ctx = b.new_context(viewport={"width": 1400, "height": 900}, permissions=["camera", "microphone"])
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(base + "/studio", wait_until="domcontentloaded")
            pg.wait_for_function("() => window.studio && window.studio.ready && !!window.KhPresenterPanel && !!window.KhSmartCamera", timeout=40000)
            assert pg.evaluate("studio.beatTexts()")[1].startswith("Imagine")
            pg.evaluate("() => { KhPresenterPanel.open(); KhPresenterPanel.setEnabled(true); KhPresenterPanel.switchTo({ layout: 'full', look: 'dark-studio' }); }")
            # the Smart section: Smart look on by default (its toggles), Smart camera on by default too (Pro camera, Calm)
            assert pg.is_checked("#cpLookOn") and pg.is_checked("#cpSmartCam")
            assert ((live().get("params") or {}).get("smartCam") or {}) == {"on": True, "intensity": "calm"}
            pg.uncheck("#cpSmartCam")                                  # an explicit off (the manual part below)
            until(lambda: ((live().get("params") or {}).get("smartCam") or {}).get("on") is False, "Smart camera off on the server")
            assert pg.is_checked("[data-look-t=stabilize]") and pg.is_checked("[data-look-t=even]") and not pg.is_checked("[data-look-t=warm]")
            pg.check("[data-look-t=warm]")
            until(lambda: ((live().get("params") or {}).get("look") or {}).get("warm") == 0.6, "warm grade on the server")
            pg.uncheck("[data-look-t=stabilize]")
            until(lambda: ((live().get("params") or {}).get("look") or {}).get("stabilize") is False, "stabilization off on the server")
            pg.evaluate("() => { const r = document.querySelector('[data-look-s=vignette]'); r.value = 0.3; r.dispatchEvent(new Event('input')); }")
            until(lambda: ((live().get("params") or {}).get("look") or {}).get("vignette") == 0.3, "vignette on the server")
            # Alt+Z punches in (Smart camera off too), again backs out; a recording take logs each move
            pg.evaluate("() => { KhPresenterPanel._P.raw = { log: [], clock: () => 2.5 }; }")
            pg.keyboard.press("Alt+KeyZ")
            until(lambda: (live().get("smart") or {}).get("zoom", 1) > 1.1, "punch-in on the server")
            pg.keyboard.press("Alt+KeyZ")
            until(lambda: (live().get("smart") or {}).get("zoom") == 1, "back out on the server")
            log = pg.evaluate("KhPresenterPanel._P.raw.log")
            assert [e["smartWhy"] for e in log] == ["manual", "manual-out"] and log[0]["t"] == 2.5 and log[0]["smartZoom"] > 1.1
            pg.evaluate("() => { KhPresenterPanel._P.raw = null; }")
            # Smart camera on, Viral: the hook beat (2: "Imagine…", a date too) punches in
            pg.click("[data-smart=viral]")
            pg.check("#cpSmartCam")
            until(lambda: pg.evaluate("!!KhPresenterPanel._SC.timer"), "the Smart camera running")
            pg.evaluate("() => { KhPresenterPanel._SC.motion = { update: () => 0 }; studio.beat = 2; }")   # (the fake camera's own motion aside)
            mv = until(lambda: (live().get("smart") or {}).get("reason") == "hook" and live()["smart"], "the hook punch-in")
            assert mv["zoom"] == 1.45 and mv["ease"] == 0
            assert ((live().get("params") or {}).get("smartCam") or {}) == {"on": True, "intensity": "viral"}
            assert "Viral" in pg.inner_text("#cpSmartStat")
            # Background removal on → the Smart camera stops and the picture goes back wide
            pg.check("#cpCutout")
            until(lambda: not pg.evaluate("!!KhPresenterPanel._SC.timer") and (live().get("smart") or {}).get("zoom") == 1, "back wide with the cutout")
            assert not [e for e in errs if "Smart" in e or "smart" in e], errs
            b.close()
    finally:
        srv.shutdown()
