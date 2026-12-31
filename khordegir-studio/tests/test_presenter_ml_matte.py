"""Camera cutout upgrade (2026-12-30, docs/camera-cutout.md): the person-model matte, the real-room looks (Blur
background, Dim & blur), the background scan, Presenter polish and framing.

* config (no browser): vendored models pinned by sha256, the new looks / backgrounds / aliases (Python and JS agree),
  the podcast (calm) default, framing (eye line on the upper third, the room covers the frame);
* live engine in headless Chromium (WebGL2 via SwiftShader) on synthetic footage with exact truth: the person-model
  matte keeps him and drops the wall with an imperfect low-res mask; a background scan removes a wall patch the model
  took for him; a FAST hand never ghosts (the stability filter is off where the picture moves); full-resolution edges
  are not stair-stepped; the Blur background look is opaque, blurred and has no halo of his colour.
"""
import base64
import hashlib
import io
import json
import os
import re
import subprocess
from pathlib import Path

import numpy as np
import pytest

from khordegir import presenter_studio as ps
from khordegir.project import PKG_DIR
from khordegir.presenter_synth import Synth

PRES = PKG_DIR / "live_ui" / "presenter"
VENDOR = PKG_DIR / "vendor" / "mediapipe"


# ------------------------------------------------------------------------------------------------ config
def test_vendored_person_models_are_pinned():
    table = (VENDOR / "MODELS.md").read_text(encoding="utf-8")
    rows = re.findall(r"\| `([\w.]+\.tflite)` \|.*?\| `([0-9a-f]{64})` \|", table)
    assert {r[0] for r in rows} == {"selfie_segmenter_landscape.tflite", "selfie_segmenter.tflite", "selfie_multiclass_256x256.tflite",
                                     "blaze_face_short_range.tflite"}
    for name, sha in rows:
        assert hashlib.sha256((VENDOR / name).read_bytes()).hexdigest() == sha, name
    assert "Apache License" in (VENDOR / "LICENSE").read_text(encoding="utf-8")[:400]


def test_room_backgrounds_parse_and_round_trip():
    for v in ("room-blur", "room", "blur-background", "room:blur", "Background blur"):
        assert ps.parse_bg(v) == {"kind": "room", "ref": "blur"}, v
    for v in ("room-dim", "dim-blur", "room:dim", "Dim and blur", "background-dimmer"):
        assert ps.parse_bg(v) == {"kind": "room", "ref": "dim"}, v
    assert ps.parse_bg("blur") == {"kind": "stage-blur"}            # the old meaning stays: the slide, blurred
    assert ps.parse_bg(ps.bg_string({"kind": "room", "ref": "dim"})) == {"kind": "room", "ref": "dim"}


def test_new_looks_and_defaults():
    assert ps.find_preset("Blur background")["id"] == "blur-room"
    assert ps.find_preset("meet")["id"] == "blur-room"
    assert ps.find_preset("dim & blur")["id"] == "dim-room"
    assert ps.find_preset("dim-and-blur")["id"] == "dim-room"
    # the podcast (calm edit style, Mazda Podcast) opens on his real room, softly blurred
    assert ps.default_look({"edit_style": "calm"}) == "blur-room"
    st = ps.initial_state({"edit_style": "calm"})
    assert st["layout"] == "full" and ps.parse_bg(st["bg"])["kind"] == "room"
    # going full screen from the corner bubble: his room, blurred (not a virtual set) unless a background is named
    st = ps.apply_spec(ps.initial_state({}), {"layout": "full"})
    assert ps.parse_bg(st["bg"]) == {"kind": "room", "ref": "blur"}
    st = ps.apply_spec(ps.initial_state({}), {"layout": "full", "bg": "set:dark-studio"})
    assert ps.parse_bg(st["bg"]) == {"kind": "set", "ref": "dark-studio"}
    # the cut-out looks stay cut-outs (they get the person-model matte)
    assert ps.find_preset("corner-bubble")["bg"] == "none"
    assert ps.find_preset("slide")["bg"] == "stage-blur"
    d = ps.resolve_look("blur-room")
    assert d["matte"]["mode"] == "ml" and d["matte"]["model"] == "auto" and d["polish"]["on"] is True   # P9: Best on a GPU, else Balanced


def test_framing_eye_line_and_room_cover():
    bbox = (0.32, 0.12, 0.68, 1.0)                  # a seated talking head, cut at the bottom
    st = {"look": "blur-room", "layout": "full", "pos": "center", "bg": "room-blur"}
    r = ps.frame_target(bbox, 1280, 720, st)
    # the picture covers the frame (his room: no empty edge)
    assert r["x"] <= 0.5 and r["y"] <= 0.5 and r["x"] + r["w"] >= ps.W - 0.5 and r["y"] + r["h"] >= ps.H - 0.5
    eye = bbox[1] + 0.5 * 0.45 * (bbox[2] - bbox[0]) * 1280 / 720
    assert abs((r["y"] + eye * r["h"]) / ps.H - 0.33) < 0.06          # eyes near the upper third
    head = (r["y"] + bbox[1] * r["h"]) / ps.H
    assert 0.0 <= head <= 0.15                                          # a little headroom, never a cut-off head
    # a cut-out look on the right third: rule of thirds kept, headroom between 4 % and 14 %
    st2 = {"look": "slide", "layout": "full", "pos": "right", "bg": "stage-blur"}
    r2 = ps.frame_target(bbox, 1280, 720, st2)
    cx = r2["x"] + (bbox[0] + bbox[2]) / 2 * r2["w"]
    assert abs(cx - ps.W * 2 / 3) < 2
    assert 0.04 - 1e-6 <= (r2["y"] + bbox[1] * r2["h"]) / ps.H <= 0.14 + 1e-6


def test_js_core_agrees_with_python():
    """presenter-core.js (the live layer) and presenter_studio.py (export) give the same backgrounds and framing."""
    js = f"""
    // the repo is "type": "module", so require() of a .js file fails: load the UMD file in a vm context like
    // tests/test_presenter_studio.py does
    const vm = require("vm"), fs = require("fs"); const m = {{ exports: {{}} }};
    vm.runInNewContext(fs.readFileSync({json.dumps(str(PRES / 'presenter-core.js'))}, "utf8"), {{ module: m, globalThis: {{}} }});
    const PC = m.exports;
    PC.setPresets(JSON.parse(fs.readFileSync({json.dumps(str(PKG_DIR / 'assets' / 'presenter' / 'presets.json'))}, "utf8")));
    const out = {{
      bg: ["room-blur", "room:dim", "dim-and-blur", "blur"].map((v) => PC.parseBg(v)),
      look: ["meet", "dim & blur"].map((v) => (PC.findPreset(v) || {{}}).id),
      calm: PC.initialState({{ edit_style: "calm" }}),
      full: PC.applySpec(PC.initialState({{}}), {{ layout: "full" }}),
      r1: PC.frameTarget([0.32, 0.12, 0.68, 1.0], 1280, 720, {{ look: "blur-room", layout: "full", pos: "center", bg: "room-blur" }}),
      r2: PC.frameTarget([0.32, 0.12, 0.68, 1.0], 1280, 720, {{ look: "slide", layout: "full", pos: "right", bg: "stage-blur" }}),
      r3: PC.frameTarget([0.25, 0.2, 0.7, 1.0], 1280, 720, {{ look: "blur-room", layout: "side", pos: "right", bg: "room-dim" }}),
    }};
    process.stdout.write(JSON.stringify(out));"""
    p = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=30, cwd="/")
    assert p.returncode == 0, p.stderr
    r = json.loads(p.stdout)
    assert r["bg"] == [{"kind": "room", "ref": "blur"}, {"kind": "room", "ref": "dim"}, {"kind": "room", "ref": "dim"}, {"kind": "stage-blur"}]
    assert r["look"] == ["blur-room", "dim-room"]
    assert r["calm"]["look"] == ps.initial_state({"edit_style": "calm"})["look"] == "blur-room"
    assert r["full"]["bg"] == ps.apply_spec(ps.initial_state({}), {"layout": "full"})["bg"]
    for key, bbox, st in (("r1", (0.32, 0.12, 0.68, 1.0), {"look": "blur-room", "layout": "full", "pos": "center", "bg": "room-blur"}),
                          ("r2", (0.32, 0.12, 0.68, 1.0), {"look": "slide", "layout": "full", "pos": "right", "bg": "stage-blur"}),
                          ("r3", (0.25, 0.2, 0.7, 1.0), {"look": "blur-room", "layout": "side", "pos": "right", "bg": "room-dim"})):
        py = ps.frame_target(bbox, 1280, 720, st)
        for k in ("x", "y", "w", "h"):
            assert abs(py[k] - r[key][k]) < 1e-6 * 1920 + 1e-3, (key, k, py, r[key])


# ------------------------------------------------------------------------------------------------ browser
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
browser_only = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
ARGS = ["--no-proxy-server", "--enable-unsafe-swiftshader", "--use-angle=swiftshader", "--ignore-gpu-blocklist"]


def _png(arr):
    from PIL import Image
    b = io.BytesIO()
    a = np.clip(arr * 255 + 0.5, 0, 255).astype(np.uint8)
    Image.fromarray(a).save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def _b64(m):
    return [base64.b64encode((np.clip(m, 0, 1) * 255).astype(np.uint8).tobytes()).decode(), m.shape[1], m.shape[0]]


@pytest.fixture(scope="module")
def browser():
    if not _HAVE_PW:
        pytest.skip("playwright not installed")
    with sync_playwright() as p:
        b = p.chromium.launch(args=ARGS)
        yield b
        b.close()


# frames → [alpha at the processing size, the matte view at output size (full-resolution edges), the composite]
_RUN = """async ([frames, plate, masks, w, h, params, shots]) => {
  const load = (u) => new Promise((r, j) => { const i = new Image(); i.onload = () => r(i); i.onerror = j; i.src = u; });
  const c = document.createElement("canvas"); c.width = 1280; c.height = 720; document.body.appendChild(c);
  const e = new KhCutout(c, { procW: w, procH: h, preserve: true });
  if (plate) e.setPlate(await load(plate));
  e.setParams(params); e.setOpacity(1); e.setRect({ x: 0, y: 0, w: 1920, h: 1080 });
  const out = [], views = [];
  const grab = (v) => { e.setView(v); e.composite(); const px = new Uint8Array(1280 * 720 * 4); const g = e.gl; g.readPixels(0, 0, 1280, 720, g.RGBA, g.UNSIGNED_BYTE, px); return Array.from(px.filter((_, i) => i % 4 === 0 || v === "cutout")); };
  for (let i = 0; i < frames.length; i++) {
    e.setSource(await load(frames[i]));
    const m = masks[i]; if (m) e.setMask(Uint8Array.from(atob(m[0]), (ch) => ch.charCodeAt(0)), m[1], m[2]);
    e.process();
    out.push(Array.from(e.readAlpha()));
    if (shots.includes(i)) views.push({ matte: grab("matte"), cutout: grab("cutout") });
  }
  return { alphas: out, views, hf: !!(e.M && e.M.hf) };
}"""


def _run(browser, frames, masks, w, h, params, plate=None, shots=()):
    page = browser.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.set_content("<html><body style='margin:0;background:#000'></body></html>")
    page.add_script_tag(path=str(PRES / "cutout-gl.js"))
    r = page.evaluate(_RUN, [[_png(f) for f in frames], _png(plate) if plate is not None else None,
                             [_b64(m) if m is not None else None for m in masks], w, h, params, list(shots)])
    page.close()
    assert not errs, errs
    al = [np.asarray(a, np.float32).reshape(h, w) / 255 for a in r["alphas"]]
    views = []
    for v in r["views"]:
        # readPixels is bottom-up
        matte = np.asarray(v["matte"], np.float32).reshape(720, 1280)[::-1] / 255
        cut = np.asarray(v["cutout"], np.float32).reshape(720, 1280, 4)[::-1] / 255
        views.append({"matte": matte, "cutout": cut})
    return al, views, r["hf"]


def _iou(a, gt):
    pa, pg = a > 0.5, gt > 0.5
    return (pa & pg).sum() / max(1, (pa | pg).sum())


@browser_only
def test_person_model_matte_keeps_him_and_drops_the_wall(browser):
    w, h = 640, 360
    s = Synth(w=w, h=h, seed=7)
    fr = [s.frame(1.0 + i / 30) for i in range(6)]
    al, _, hf = _run(browser, [f["image"] for f in fr], [f["seg"] for f in fr], w, h, {"matte": "ml"})
    a, gt = al[-1], fr[-1]["alpha"]
    assert hf, "float render targets (guided filter) available in SwiftShader"
    assert _iou(a, gt) >= 0.93, _iou(a, gt)
    shirt = fr[-1]["shirt"] > 0.5
    assert ((a > 0.5) & shirt).sum() / max(1, shirt.sum()) >= 0.9       # a white shirt on a white wall stays
    wall = gt < 0.02
    assert (a[wall] > 0.5).mean() < 0.01                                  # no wall band round him


@browser_only
def test_background_scan_removes_a_wall_patch_the_model_kept(browser):
    """The owner's screenshot: big patches of wall kept beside him. Here the mask wrongly covers a wall patch; the
    scan of the empty room (the plate) proves it is the room, so it goes — while he stays whole."""
    w, h = 640, 360
    s = Synth(w=w, h=h, seed=11, motion=0.2)
    fr = [s.frame(1.0 + i / 30) for i in range(6)]
    masks = []
    for f in fr:
        m = f["seg"].copy()
        mh, mw = m.shape
        m[int(mh * 0.35):int(mh * 0.75), int(mw * 0.05):int(mw * 0.22)] = 0.85   # the model's mistake: a wall patch
        masks.append(m)
    plate = s.plate()
    al_no, _, _ = _run(browser, [f["image"] for f in fr], masks, w, h, {"matte": "ml"})
    al_scan, _, _ = _run(browser, [f["image"] for f in fr], masks, w, h, {"matte": "ml"}, plate=plate)
    gt = fr[-1]["alpha"]
    patch = np.zeros_like(gt, bool); patch[int(h * 0.38):int(h * 0.72), int(w * 0.07):int(w * 0.2)] = True
    patch &= gt < 0.02
    assert al_no[-1][patch].mean() > 0.5                 # without the scan the model's mistake shows (sanity)
    assert al_scan[-1][patch].mean() < 0.1, al_scan[-1][patch].mean()
    assert _iou(al_scan[-1], gt) >= 0.94


@browser_only
def test_fast_hand_never_ghosts(browser):
    """A hand (a disc) crossing the frame fast in front of the wall, Stability at its maximum: where the hand WAS a
    frame ago must be wall again now (the old EMA kept ~90 % of it → the smeared, torn hand)."""
    w, h = 640, 360
    s = Synth(w=w, h=h, seed=5, motion=0.0)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    frames, masks, gts = [], [], []
    for i in range(10):
        f = s.frame(1.0)
        cx, cy = w * (0.12 + 0.07 * i), h * 0.3
        d = np.clip(1.0 - (np.hypot(xx - cx, yy - cy) - 38) / 1.5, 0, 1)           # a 38 px "hand", 45 px / frame
        img = f["image"] * (1 - d[..., None]) + np.array([0.78, 0.58, 0.46], np.float32) * d[..., None]
        a = np.maximum(f["alpha"], d)
        from PIL import Image
        seg = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((256, 144), Image.BILINEAR), np.float32) / 255
        frames.append(img); masks.append(seg); gts.append(a)
    al, _, _ = _run(browser, frames, masks, w, h, {"matte": "ml", "mlTemporal": 0.8})
    ghosts = []
    from khordegir import matting as mt
    for i in range(3, 10):
        # where the hand was and is no longer, away from his outline (the guided-filter edge band is ~2 px): when the
        # hand crosses in front of him that area is a few pixels next to his edge and says nothing about ghosting
        left = (gts[i - 1] > 0.5) & (mt.grey_dilate(gts[i], 3) < 0.02)
        if left.sum() >= 200:
            ghosts.append(al[i][left].mean())
        hand_now = gts[i] > 0.98
        assert al[i][hand_now].mean() > 0.9                 # the hand is all there where it is now
    assert len(ghosts) >= 5 and max(ghosts) < 0.08, ghosts


@browser_only
def test_edges_are_full_resolution_not_stair_stepped(browser):
    """The matte view is drawn at the output size from the camera's own pixels (fast guided filter), not a 256×144
    mask scaled up: along a diagonal edge the alpha must change smoothly from pixel to pixel."""
    w, h = 640, 360
    H2, W2 = 720, 1280
    yy, xx = np.mgrid[0:H2, 0:W2].astype(np.float32)
    edge = np.clip((xx - (W2 * 0.3 + yy * 0.45)) / 1.2 + 0.5, 0, 1)                  # a 24° diagonal edge
    img = (0.9 * (1 - edge[..., None]) + np.array([0.2, 0.22, 0.3], np.float32) * edge[..., None]).astype(np.float32)
    from PIL import Image
    seg = np.asarray(Image.fromarray((edge * 255).astype(np.uint8)).resize((256, 144), Image.BOX), np.float32) / 255
    _, views, _ = _run(browser, [img] * 3, [seg] * 3, w, h, {"matte": "ml", "polishOn": False}, shots=(2,))
    m = views[0]["matte"]
    # along each row the 0.5 crossing should follow the true line within ~1.5 output px (a block-upsampled 256×144
    # mask is off by up to 2.5 px with steps every 5 rows)
    errs = []
    for y in range(100, 620, 3):
        row = m[y]
        xs = np.where((row[:-1] < 0.5) & (row[1:] >= 0.5))[0]
        if len(xs):
            errs.append(abs(xs[0] + 0.5 - (W2 * 0.3 + y * 0.45)))
    assert len(errs) > 100 and np.percentile(errs, 95) < 1.6, np.percentile(errs, 95)


@browser_only
def test_blur_background_is_opaque_blurred_and_has_no_halo(browser):
    w, h = 640, 360
    s = Synth(w=w, h=h, seed=9, motion=0.0)
    fr = [s.frame(1.0) for _ in range(6)]
    # a busy room: stripes on the wall (to see the blur)
    yy, xx = np.mgrid[0:h, 0:w]
    stripes = (((xx // 6) % 2) * 0.25).astype(np.float32)[..., None]
    imgs = [np.clip(f["image"] - stripes * (1 - f["alpha"][..., None]), 0, 1) for f in fr]
    _, views, _ = _run(browser, imgs, [f["seg"] for f in fr], w, h, {"matte": "ml", "bgMode": "blur", "bgBlur": 0.6, "polishOn": False}, shots=(5,))
    cut = views[0]["cutout"]
    assert cut[..., 3].min() > 0.99                                       # an opaque picture: his own room
    from PIL import Image
    gt = np.asarray(Image.fromarray((fr[-1]["alpha"] * 255).astype(np.uint8)).resize((1280, 720), Image.BILINEAR), np.float32) / 255
    room = gt < 0.01
    from khordegir import matting as mt
    far = room & (mt.grey_dilate(gt, 40) < 0.01)
    # the stripes (6 px at 640) are blurred away in the room
    rgb = cut[..., :3]
    lum = rgb.mean(-1)
    hp = np.abs(lum - mt.box(lum, 6))
    assert hp[far].mean() < 0.01, hp[far].mean()
    # no halo: the room just outside him is not pulled toward his (dark jacket) colour
    ring = room & (mt.grey_dilate(gt, 12) > 0.5)
    ref = room & (mt.grey_dilate(gt, 40) > 0.5) & ~(mt.grey_dilate(gt, 24) > 0.5)
    assert lum[ring].mean() > lum[ref].mean() - 0.06, (lum[ring].mean(), lum[ref].mean())


# ------------------------------------------------------------------------------------------------ P8: hand gap, sync
@browser_only
def test_live_colour_choke_and_stale_scan_keep_no_wall_in_the_hand_gap(browser):
    """The owner's frame: an open hand raised beside his head in front of a bright wall. The model's blob between
    hand and head goes (colour choke), and a stale scan (another room) adds no wall there."""
    from test_presenter_export_ml import hand_gap_scene
    img, gt, seg, gap, stale = hand_gap_scene()
    w, h = 640, 360
    a0, _, _ = _run(browser, [img] * 3, [seg] * 3, w, h, {"matte": "ml", "colorChoke": 0, "colorKey": 0})
    a1, _, _ = _run(browser, [img] * 3, [seg] * 3, w, h, {"matte": "ml"})
    assert a0[-1][gap].mean() > 0.5 and a1[-1][gap].mean() < 0.3, (a0[-1][gap].mean(), a1[-1][gap].mean())
    assert a1[-1][gt > 0.98].mean() > 0.97
    from khordegir import matting as mt
    full = mt.resize(seg, w, h)
    full[70:200, 300:352] = np.minimum(full[70:200, 300:352], 0.45)
    weak = mt.resize(full, 256, 144)
    a2, _, _ = _run(browser, [img] * 4, [weak] * 4, w, h, {"matte": "ml", "colorChoke": 0}, plate=stale)
    assert a2[-1][gap].mean() < 0.15, a2[-1][gap].mean()
    assert _iou(a2[-1], gt) >= 0.97


_SYNC = """async () => {
  // a stand-in for the person-model worker: answers each frame ~30 ms later with a 1×1 "mask" = the frame's red value,
  // while the camera moves on every 8 ms (a fast hand: the newest video frame is always newer than the mask)
  class FakeWorker {
    constructor() { this.onmessage = null; }
    postMessage(d) {
      if (d.init) { setTimeout(() => this.onmessage({ data: { ready: true } }), 0); return; }
      if (d.frame) {   // P9 protocol: the full frame comes in and is handed back with its mask
        const c = new OffscreenCanvas(1, 1), g = c.getContext("2d"); g.drawImage(d.frame, 0, 0, 1, 1);
        const r = g.getImageData(0, 0, 1, 1).data[0];
        setTimeout(() => this.onmessage({ data: { mask: new Uint8Array([r]), w: 1, h: 1, ms: 30, frame: d.frame } }), 30);
      }
    }
    terminate() {}
  }
  window.Worker = FakeWorker;
  const seg = await KhSegmenter.create({ base: "/x", workerUrl: "/x.js", lowlightUrl: "data:text/javascript," });
  const cam = document.createElement("canvas"); cam.width = 64; cam.height = 36; const g = cam.getContext("2d");
  const red = (src) => { const c = new OffscreenCanvas(1, 1), x = c.getContext("2d"); x.drawImage(src, 0, 0, 1, 1); return x.getImageData(0, 0, 1, 1).data[0]; };
  const out = [];
  for (let i = 0; i < 60; i++) {
    const v = (i * 4) % 256; g.fillStyle = `rgb(${v},0,0)`; g.fillRect(0, 0, 64, 36);
    const m = seg.run(cam, i * 8);
    if (m) out.push({ mask: m.data[0], frame: m.frame ? red(m.frame) : -1, now: v });
    await new Promise((r) => setTimeout(r, 8));
  }
  return { worker: !!seg.worker, out };
}"""


@browser_only
def test_mask_comes_back_with_the_frame_it_was_made_from(browser):
    """The wall halo round a moving head and hand (P8): the worker's mask is a frame or two old, and it was applied to
    the NEWEST video frame. The segmenter now hands back the frame it sent with the mask, and the layer composites
    that one — never an older mask on a newer picture."""
    page = browser.new_page()
    page.set_content("<html><body></body></html>")
    page.add_script_tag(path=str(PRES / "segmenter.js"))
    r = page.evaluate(_SYNC)
    page.close()
    assert r["worker"], r
    out = r["out"]
    assert len(out) >= 8, out
    assert all(abs(o["frame"] - o["mask"]) <= 2 for o in out), out          # the mask and its frame are one moment
    assert sum(abs(o["now"] - o["mask"]) > 2 for o in out) >= len(out) // 2  # (the camera had moved on: the old bug)
    src = (PRES / "presenter-layer.js").read_text()
    assert "e.setSource(m.frame)" in src and "if (fresh)" in src             # the stage composites the model's frame
