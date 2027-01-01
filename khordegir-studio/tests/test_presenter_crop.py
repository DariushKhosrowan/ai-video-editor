"""Camera crop — natural camera (Background removal off, the default) and the cutout alike.

* presenter-core.js (live) and presenter_studio.py (export) compute the same crop rectangle and placement;
* the export crops the take's FULL-RESOLUTION raw camera (natural mode: no matte, no model), and what lands in the frame is
  exactly the crop's source rectangle — the export matches the preview;
* existing takes: ``apply_crop`` / ``khordegir presenter crop`` / POST /live/presenter/crop-takes give an earlier take's
  raw ``.camera.webm`` a crop (original sidecar kept);
* in a real browser: natural-cam.js draws the crop into the layout's window (rounded corner bubble, nothing outside it),
  WebGL2 and the Canvas 2D fallback agree, and the stage page's layer runs the natural camera with no model at all.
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
from khordegir.project import PKG_DIR

PRES = PKG_DIR / "live_ui" / "presenter"
CORE = PRES / "presenter-core.js"
PRESETS = PKG_DIR / "assets" / "presenter" / "presets.json"

try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
needs_pw = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
ARGS = ["--no-proxy-server", "--enable-unsafe-swiftshader", "--use-angle=swiftshader", "--ignore-gpu-blocklist",
        "--autoplay-policy=no-user-gesture-required"]

CASES = [
    ({"preset": "tight"}, 1920, 1080, {"layout": "full"}),
    ("medium", 1280, 720, {"layout": "full"}),
    ("wide", 1280, 720, {"layout": "corner", "pos": "br", "size": 0.24}),
    ({"preset": "custom", "zoom": 2.5, "cx": 0.1, "cy": 0.95}, 1280, 720, {"layout": "side", "pos": "left"}),
    ({"zoom": 9, "cx": -3}, 640, 480, {"layout": "corner", "pos": "tl", "size": 0.3}),
    (None, 1920, 1080, {"layout": "full"}),
]


def test_normalize_crop_presets_and_limits():
    assert ps.normalize_crop(None) == {"preset": "wide", "zoom": 1.0, "cx": 0.5, "cy": 0.5}
    t = ps.normalize_crop("tight")
    assert t["preset"] == "tight" and t["zoom"] > ps.normalize_crop("medium")["zoom"] > 1.0
    c = ps.normalize_crop({"zoom": 9, "cx": 2, "cy": -1})
    assert c == {"preset": "custom", "zoom": 4.0, "cx": 1.0, "cy": 0.0}
    # the source rectangle always has the window's aspect and stays inside the camera picture
    for crop, cw, ch, st in CASES:
        win = ps.camera_window(st)
        s = ps.crop_source(crop, cw, ch, win[2] / win[3])
        assert abs(s["w"] / s["h"] - win[2] / win[3]) < 1e-6
        assert s["x"] >= -1e-6 and s["y"] >= -1e-6 and s["x"] + s["w"] <= cw + 1e-6 and s["y"] + s["h"] <= ch + 1e-6
        r = ps.crop_placement(crop, cw, ch, win)   # the source rectangle lands exactly on the window
        k = r["w"] / cw
        assert abs(r["x"] + s["x"] * k - win[0]) < 1e-6 and abs(r["y"] + s["y"] * k - win[1]) < 1e-6
        assert abs(s["w"] * k - win[2]) < 1e-6


def test_crop_maths_match_the_live_engine():
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    js = ("const vm=require('vm'),fs=require('fs');const m={exports:{}};vm.runInNewContext(fs.readFileSync(%s,'utf8'),{module:m,globalThis:{}});"
          "const PC=m.exports;PC.setPresets(JSON.parse(fs.readFileSync(%s,'utf8')));"
          "console.log(JSON.stringify(%s.map(([c,w,h,s])=>{const win=PC.cameraWindow(s);return {n:PC.normalizeCrop(c),win,"
          "src:PC.cropSource(c,w,h,win[2]/win[3]),pl:PC.cropPlacement(c,w,h,win),r:PC.windowRadius(s)};})))") % (
        json.dumps(str(CORE)), json.dumps(str(PRESETS)), json.dumps([list(c) for c in CASES]))
    out = subprocess.run([node, "-e", js], capture_output=True, text=True, timeout=30, cwd="/")
    assert out.returncode == 0, out.stderr
    for got, (crop, cw, ch, st) in zip(json.loads(out.stdout), CASES):
        win = ps.camera_window(st)
        assert got["n"] == ps.normalize_crop(crop)
        assert all(abs(a - b) < 1e-6 for a, b in zip(got["win"], win))
        assert got["r"] == ps.window_radius(st)
        for k in "xywh":
            assert abs(got["src"][k] - ps.crop_source(crop, cw, ch, win[2] / win[3])[k]) < 1e-6
            assert abs(got["pl"][k] - ps.crop_placement(crop, cw, ch, win)[k]) < 1e-6


# ---------------------------------------------------------------------------------------------------- export
CW, CH = 1920, 1080


def _coord_frame():
    """A camera frame whose colour says where it came from: R = x, G = y (0…1), B = a fine 2-px checker (detail)."""
    yy, xx = np.mgrid[0:CH, 0:CW]
    img = np.zeros((CH, CW, 3), np.uint8)
    img[..., 0] = (xx * 255 / (CW - 1)).astype(np.uint8)
    img[..., 1] = (yy * 255 / (CH - 1)).astype(np.uint8)
    img[..., 2] = (((xx // 2 + yy // 2) % 2) * 255).astype(np.uint8)
    return img


def _make_take(tmp: Path, params, enabled=True, layout="full", secs=1.0):
    rec = tmp / "recordings"
    rec.mkdir(parents=True, exist_ok=True)
    take = rec / "take-001.webm"
    take.write_bytes(b"\x1aE\xdf\xa3")   # the take itself is not read by the presenter pass
    cam = rec / "take-001.camera.webm"
    frame = _coord_frame()
    n = int(secs * 30)
    p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{CW}x{CH}", "-r", "30", "-i", "-",
                        "-c:v", "libvpx-vp9", "-lossless", "1", "-deadline", "realtime", "-cpu-used", "8", str(cam)],
                       input=frame.tobytes() * n, capture_output=True)
    assert p.returncode == 0, p.stderr.decode()
    side = {"version": 1, "camera": cam.name, "offset": 0.0, "duration": secs, "enabled": enabled, "params": params,
            "events": [{"t": 0, "layout": layout, "pos": "br", "size": 0.24}]}
    (rec / "take-001.presenter.json").write_text(json.dumps(side), encoding="utf-8")
    return take


def _first_frame(path: Path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(1080, 1920, 3).astype(np.float32) / 255


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg")
def test_export_natural_camera_crops_the_full_resolution_frame(tmp_path):
    # Smart look (PR #91) is on by default: its stabilization tightens the picture 3 %, its exposure / white balance
    # change the colours and its vignette darkens the corners. This test measures the crop's geometry by colour, so it
    # switches Smart look and the vignette off explicitly
    take = _make_take(tmp_path, {"cutout": False, "crop": {"preset": "tight"}, "look": {"on": False, "stabilize": False, "vignette": 0}})
    out = tmp_path / "pres.mp4"
    r = pc.render_take(take, out, data={}, project=tmp_path, quality="hq")
    assert r["engine"] == "natural" and r["crop"]["preset"] == "tight"
    img = _first_frame(out)
    src = ps.crop_source("tight", CW, CH, 16 / 9)
    # the frame shows exactly the crop's source rectangle: R / G at the frame's corners and centre = its coordinates
    for fx, fy in ((0.02, 0.02), (0.98, 0.02), (0.5, 0.5), (0.02, 0.98), (0.98, 0.98)):
        yy, xx = int(fy * 1079), int(fx * 1919)
        px = img[max(0, yy - 4):yy + 5, max(0, xx - 4):xx + 5].reshape(-1, 3).mean(0)   # (the mp4 is 4:2:0: a patch mean)
        want_x = (src["x"] + fx * src["w"]) / (CW - 1)
        want_y = (src["y"] + fy * src["h"]) / (CH - 1)
        assert abs(px[0] - want_x) < 0.045 and abs(px[1] - want_y) < 0.045, (fx, fy, px[:2], want_x, want_y)
    # sharp: the 2-px checker of the full-resolution camera survives the 1.9× crop as a strong pattern (a crop of a
    # 1280×720 preview would have blurred it away)
    band = img[400:440, 800:1100, 2]
    assert band.std() > 0.2


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg")
def test_export_natural_corner_window_is_rounded_and_clipped(tmp_path):
    take = _make_take(tmp_path, {"cutout": False, "crop": "wide"}, layout="corner")
    out = tmp_path / "pres.mp4"
    pc.render_take(take, out, data={}, project=tmp_path, quality="hq")
    img = _first_frame(out)
    x, y, w, h = ps.camera_window({"layout": "corner", "pos": "br", "size": 0.24})
    cx, cy = int(x + w / 2), int(y + h / 2)
    assert img[cy, cx, 0] > 0.3                                   # the camera inside its window
    bg = img[200, 200]                                            # the stage (dark frame) outside it
    assert bg.max() < 0.12
    assert img[int(y) + 2, int(x) + 2].max() < 0.15               # the rounded corner is not filled
    assert img[int(y + h) + 10, cx].max() < 0.12                  # nothing below the window (it floats off the edge)


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg")
def test_existing_take_gets_a_crop_and_keeps_its_original_sidecar(tmp_path, capsys):
    # an old cutout take: its sidecar has no "cutout" key and no crop
    take = _make_take(tmp_path, {"segModel": "auto"})
    assert not pc.is_natural(pc.load_sidecar(take)) and pc.take_crop(pc.load_sidecar(take)) is None
    assert pc.takes_with_camera([take.parent]) == [take]
    # the CLI: khordegir presenter crop <folder> --preset medium --natural
    assert pc.main(["crop", str(take.parent), "--preset", "medium", "--natural"]) == 0
    side = pc.load_sidecar(take)
    assert side["params"]["crop"]["preset"] == "medium" and side["params"]["cutout"] is False
    assert side["params"]["segModel"] == "auto"                    # the rest of the sidecar is untouched
    orig = take.with_name("take-001.presenter.orig.json")
    assert "crop" not in json.loads(orig.read_text())["params"]
    # a second change never overwrites the original copy
    pc.apply_crop(take, {"zoom": 2, "cx": 0.3, "cy": 0.4})
    assert "crop" not in json.loads(orig.read_text())["params"]
    assert pc.load_sidecar(take)["params"]["crop"] == {"preset": "custom", "zoom": 2.0, "cx": 0.3, "cy": 0.4}
    # (the crop's geometry is measured by colour: Smart look, on by default, would grade the picture — switched off)
    sp = take.with_name("take-001.presenter.json")
    sd = json.loads(sp.read_text()); sd["params"]["look"] = {"on": False, "vignette": 0}; sp.write_text(json.dumps(sd), encoding="utf-8")
    out = tmp_path / "pres.mp4"
    r = pc.render_take(take, out, data={}, project=tmp_path)
    assert r["engine"] == "natural"
    img = _first_frame(out)
    src = ps.crop_source({"zoom": 2, "cx": 0.3, "cy": 0.4}, CW, CH, 16 / 9)
    assert abs(img[540, 960, 0] - (src["x"] + src["w"] / 2) / (CW - 1)) < 0.03
    # cutout takes keep the crop too (framing = the crop placement, not the person box)
    pc.apply_crop(take, "tight", cutout=True)
    rend = pc.Renderer({}, pc.load_sidecar(take), None, None, tmp_path, (CW, CH), 30.0)
    assert not rend.natural and rend.crop["preset"] == "tight"
    # --clear removes it
    assert pc.main(["crop", str(take), "--clear"]) == 0
    assert "crop" not in pc.load_sidecar(take)["params"]


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg")
def test_server_applies_the_crop_to_earlier_takes(tmp_path, monkeypatch):
    from khordegir.live import LiveApp
    deck = Path(__file__).resolve().parents[1] / "videos" / "english-convey-video1"
    if not (deck / "video.yaml").is_file():
        pytest.skip("deck not present")
    proj = tmp_path / deck.name
    shutil.copytree(deck, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings", "img"))
    app = LiveApp(proj)
    take = _make_take(tmp_path / "t", {"segModel": "auto"}, secs=0.2)
    app.recorder.folder.mkdir(parents=True, exist_ok=True)
    for f in take.parent.iterdir():
        dst = app.recorder.folder / f.name
        shutil.copy2(f, dst)
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        req = urllib.request.Request(f"http://127.0.0.1:{srv.server_address[1]}/live/presenter/crop-takes", method="POST",
                                     data=json.dumps({"crop": {"preset": "tight"}, "cutout": False}).encode(), headers={"Content-Type": "application/json"})
        r = json.loads(op.open(req, timeout=20).read())
    finally:
        srv.shutdown()
    assert r["ok"] and len(r["takes"]) == 1 and r["takes"][0]["crop"]["preset"] == "tight" and r["takes"][0]["cutout"] is False
    side = json.loads((app.recorder.folder / "take-001.presenter.json").read_text())
    assert side["params"]["crop"]["preset"] == "tight"


# ---------------------------------------------------------------------------------------------------- browser
_DRAW = """async ([force2d, crop, state]) => {
  const im = document.createElement("canvas"); im.width = 1280; im.height = 720;
  const g = im.getContext("2d"), d = g.createImageData(1280, 720);
  for (let y = 0; y < 720; y++) for (let x = 0; x < 1280; x++) { const k = (y * 1280 + x) * 4; d.data[k] = x * 255 / 1279; d.data[k + 1] = y * 255 / 719; d.data[k + 2] = 60; d.data[k + 3] = 255; }
  g.putImageData(d, 0, 0);
  const c = document.createElement("canvas"); c.width = 1920; c.height = 1080; document.body.appendChild(c);
  const n = new KhNaturalCam(c, { force2d });
  n.setSource(im); n.setOpacity(1);
  const win = PresenterCore.cameraWindow(state);
  n.setPlacement(PresenterCore.cropPlacement(crop, 1280, 720, win), win, PresenterCore.windowRadius(state));
  n.render();
  const px = n.readPixels(), at = (x, y) => { const yy = px.flipY ? px.h - 1 - y : y, k = (yy * px.w + x) * 4; return [px.data[k], px.data[k + 1], px.data[k + 2], px.data[k + 3]]; };
  return { kind: n.kind, win, src: PresenterCore.cropSource(crop, 1280, 720, win[2] / win[3]),
    centre: at(Math.round(win[0] + win[2] / 2), Math.round(win[1] + win[3] / 2)), inTL: at(Math.round(win[0] + win[2] * 0.25), Math.round(win[1] + win[3] * 0.25)),
    corner: at(Math.round(win[0]) + 1, Math.round(win[1]) + 1), outside: at(Math.max(0, Math.round(win[0]) - 30), Math.max(0, Math.round(win[1]) - 30)) };
}"""


@needs_pw
@pytest.mark.parametrize("force2d", [False, True])
@pytest.mark.parametrize("crop,state", [({"preset": "tight"}, {"layout": "full"}),
                                        ({"preset": "medium"}, {"layout": "corner", "pos": "br", "size": 0.3}),
                                        ({"zoom": 1.5, "cx": 0.3, "cy": 0.6}, {"layout": "side", "pos": "right"})])
def test_natural_cam_draws_the_crop_into_the_window(force2d, crop, state):
    with sync_playwright() as p:
        b = p.chromium.launch(args=ARGS)
        pg = b.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.set_content("<html><body style='margin:0'></body></html>")
        pg.add_script_tag(path=str(CORE))
        pg.add_script_tag(path=str(PRES / "natural-cam.js"))
        r = pg.evaluate(_DRAW, [force2d, crop, state])
        b.close()
    assert not errs, errs
    if not force2d:
        assert r["kind"] == "webgl2"
    src, win = r["src"], r["win"]
    for key, f in (("centre", 0.5), ("inTL", 0.25)):
        want = ((src["x"] + f * src["w"]) / 1279 * 255, (src["y"] + f * src["h"]) / 719 * 255)
        got = r[key]
        assert got[3] > 250 and abs(got[0] - want[0]) < 6 and abs(got[1] - want[1]) < 6, (key, got, want)
    assert r["outside"][3] == 0 or win[0] < 31                      # nothing outside the window
    if state["layout"] == "corner":
        assert r["corner"][3] < 40                                   # the bubble's rounded corner is empty


@needs_pw
def test_stage_layer_runs_the_natural_camera_with_no_model(tmp_path):
    from khordegir.live import LiveApp
    deck = Path(__file__).resolve().parents[1] / "videos" / "english-convey-video1"
    if not (deck / "video.yaml").is_file():
        pytest.skip("deck not present")
    proj = tmp_path / deck.name
    shutil.copytree(deck, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings", "img"))
    srv = LiveApp(proj).make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=ARGS)
            ctx = b.new_context(viewport={"width": 1280, "height": 720})
            ctx.route("https://**/*", lambda r: r.abort())
            # a mock camera: a moving 1280×720 test pattern as a MediaStream
            ctx.add_init_script("""(() => { const c = document.createElement('canvas'); c.width = 1280; c.height = 720; const g = c.getContext('2d');
              let f = 0; setInterval(() => { g.fillStyle = '#d08040'; g.fillRect(0, 0, 1280, 720); g.fillStyle = '#204080'; g.fillRect((f++ * 7) % 1200, 300, 80, 120); }, 33);
              window.khPresenterTestStream = c.captureStream(30); })();""")
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(url + "/stage")
            pg.wait_for_function("window.KhPresenterLayer && window.PresenterCore && PresenterCore.presets().length", timeout=30000)
            pg.evaluate("() => { const L = KhPresenterLayer; if (!L.status().state) L.init({}); L.setParams({ cutout: false, crop: { preset: 'tight' }, look: { stabilize: false } }); L.setSpec({ layout: 'full' }); return L.setEnabled(true); }")
            # (a headless page on a software GPU gets few animation frames: wait for the glide to settle, not a fixed time)
            want = ps.crop_placement("tight", 1280, 720, (0, 0, 1920, 1080))
            pg.wait_for_function("([w]) => { const s = KhPresenterLayer.status(); return s.natRunning && s.opacity > 0.99 && s.natRect && Math.abs(s.natRect.w - w) < 2; }",
                                 arg=[want["w"]], timeout=60000)
            st = pg.evaluate("KhPresenterLayer.status()")
            assert st["natural"] and st["model"] == "not loaded" and st["camSize"] == [1280, 720]
            for k in "xywh":
                assert abs(st["natRect"][k] - want[k]) < 2, (st["natRect"], want)
            # Wide → the picture glides to the whole frame
            pg.evaluate("KhPresenterLayer.setParams({ cutout: false, crop: 'wide', look: { stabilize: false } })")
            pg.wait_for_function("() => { const r = KhPresenterLayer.status().natRect; return Math.abs(r.w - 1920) < 4 && Math.abs(r.x) < 4; }", timeout=60000)
            # Smart look's light stabilization (on by default since PR #91): the picture 3 % larger about the centre, and
            # whatever shake correction it applies it still covers the whole window (no camera edge shows)
            pg.evaluate("KhPresenterLayer.setParams({ cutout: false, crop: 'wide', look: {} })")   # the defaults
            pg.wait_for_function("() => { const r = KhPresenterLayer.status().natRect; return Math.abs(r.w - 1920 * 1.03) < 4; }", timeout=60000)
            st = pg.evaluate("KhPresenterLayer.status()")
            r = st["natRect"]
            assert st["look"]["stabilize"] is True
            assert r["x"] <= 0.5 and r["y"] <= 0.5 and r["x"] + r["w"] >= 1919.5 and r["y"] + r["h"] >= 1079.5, r
            # Background removal on → the cutout engine takes over, the natural loop stops
            pg.evaluate("KhPresenterLayer.setParams({ cutout: true })")
            pg.wait_for_function("!KhPresenterLayer.status().natural && !KhPresenterLayer.status().natRunning", timeout=20000)
            assert not errs, errs
            b.close()
    finally:
        srv.shutdown()
