"""Pro camera look (khordegir/pro_camera.py + the Smart look shader): the natural camera polished like a real camera
operator and colourist were behind it — no segmentation, full-frame, deterministic, each step its own switch.

* 1 grade: presets, S-curve / lift / warmth / saturation with skin protected; JS params and the shader match the export
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess

import numpy as np
import pytest

from khordegir import pro_camera as pro
from khordegir import smart_look as sl
from khordegir.project import PKG_DIR

PRES = PKG_DIR / "live_ui" / "presenter"
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
needs_pw = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
ARGS = ["--no-proxy-server", "--enable-unsafe-swiftshader", "--use-angle=swiftshader", "--ignore-gpu-blocklist"]
F32 = np.float32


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


def _h(a):
    return hashlib.sha256(np.round(np.asarray(a, np.float64), 5).tobytes()).hexdigest()


def _ramp(h=64, w=256):
    """A grey ramp (top half) over a skin-tone ramp (bottom half)."""
    x = np.linspace(0.02, 0.98, w, dtype=F32)
    grey = np.repeat(x[None, :, None], 3, -1).repeat(h // 2, 0)
    skin = np.stack([x, x * 0.78, x * 0.62], -1)[None].repeat(h // 2, 0)
    return np.concatenate([grey, skin], 0).astype(F32)


# the shader on a picture (full screen window) — returns RGBA at output points
_SHADER = """async ([scene, look, stats, state, extra]) => {
  const mk = (rgba) => { const im = document.createElement("canvas"); im.width = scene.w; im.height = scene.h;
    const g = im.getContext("2d"), d = g.createImageData(scene.w, scene.h); d.data.set(rgba); g.putImageData(d, 0, 0); return im; };
  const c = document.createElement("canvas"); c.width = 1920; c.height = 1080; document.body.appendChild(c);
  const n = new KhSmartLookCam(c); n.setOpacity(1); n.setLook(look); n.setStats(stats);
  if (extra && extra.frame != null) n.frame = extra.frame;
  const win = PresenterCore.cameraWindow(state);
  n.setPlacement(PresenterCore.cropPlacement("wide", scene.w, scene.h, win), win, PresenterCore.windowRadius(state));
  if (extra && extra.prev) { n.setSource(mk(extra.prev)); if (!n.render()) return { err: "no render" }; if (extra && extra.frame != null) n.frame = extra.frame; }
  n.setSource(mk(scene.rgba));
  if (!n.render()) return { err: "no render", kind: n.kind };
  const px = n.readPixels(), at = (x, y) => { const k = ((px.h - 1 - y) * px.w + x) * 4; return [px.data[k], px.data[k + 1], px.data[k + 2], px.data[k + 3]]; };
  const pts = {}; for (const [k, x, y] of scene.pts) pts[k] = at(x, y);
  return { kind: n.kind, pts };
}"""


def shader_points(img01, look, pts, stats=None, state=None, extra=None):
    u8 = (np.clip(img01, 0, 1) * 255 + 0.5).astype(np.uint8)
    h, w = u8.shape[:2]
    rgba = lambda a: np.dstack([a, np.full(a.shape[:2], 255, np.uint8)]).ravel().tolist()
    ex = dict(extra or {})
    if "prev" in ex:
        ex["prev"] = rgba((np.clip(ex["prev"], 0, 1) * 255 + 0.5).astype(np.uint8))
    with sync_playwright() as p:
        b = p.chromium.launch(args=ARGS)
        pg = b.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.set_content("<html><body style='margin:0'></body></html>")
        for f in ("presenter-core.js", "natural-cam.js", "smart-look.js"):
            pg.add_script_tag(path=str(PRES / f))
        r = pg.evaluate(_SHADER, [{"w": w, "h": h, "rgba": rgba(u8), "pts": pts}, look, stats or {"gain": [1, 1, 1], "denoise": 0},
                                  state or {"layout": "full"}, ex])
        b.close()
    assert not errs, errs
    assert r.get("kind") == "webgl2", r
    return r["pts"]


BASE = dict(sl.LOOK_DEFAULTS, even=0.0, skin=0.0, denoise=0.0, vignette=0.0, shadow=0.0, stabilize=False)
UNIT = {"gain": [1, 1, 1], "denoise": 0}


# ---------------------------------------------------------------------------------------------------- 1. grade
def test_grade_presets_and_off_is_identity():
    assert pro.grade_params("off") == (0.0, 0.0, 0.0, 1.0) == pro.grade_params("nope") == pro.grade_params("moody", 0)
    img = _ramp()
    sk = pro.skin_mask(img)
    assert pro.grade(img, pro.grade_params("off"), sk) is img
    for name in ("natural", "cinematic-warm", "moody"):
        assert name in pro.GRADES and name in pro.GRADE_NAMES
        g = pro.grade(img, pro.grade_params(name), sk)
        assert _h(g) == _h(pro.grade(img, pro.grade_params(name), sk))      # deterministic
        assert np.isfinite(g).all() and g.min() >= 0 and g.max() <= 1


def test_grade_s_curve_lift_warmth_and_skin_protection():
    img = _ramp()
    sk = pro.skin_mask(img)
    assert sk[40:, 100:200].mean() > 0.5 and sk[:32].max() == 0               # the skin ramp is skin, grey is not
    g = pro.grade(img, pro.grade_params("cinematic-warm"), sk)
    grey_in, grey = img[5, :, 1], g[5, :, 1]
    assert grey[0] > grey_in[0]                                                # lifted blacks
    mid = slice(96, 160)
    # S-curve: steeper through the mid-tones than the input
    assert np.diff(g[5, mid] @ sl.LW).mean() > np.diff(img[5, mid] @ sl.LW).mean()
    assert g[5, 128, 0] > g[5, 128, 2]                                         # grey turns warm
    # skin: the red / green ratio (its hue) moves much less than the warmth put on grey
    hue = lambda c: c[..., 0] / np.maximum(c[..., 1], 1e-3)
    d_skin = np.abs(hue(g[48, 80:200]) - hue(img[48, 80:200])).mean()
    d_grey = np.abs(hue(g[5, 80:200]) - hue(img[5, 80:200])).mean()
    assert d_skin < d_grey * 0.8, (d_skin, d_grey)
    # moody: less saturated, more contrast than natural
    sat = lambda c: (c.max(-1) - c.min(-1)).mean()
    gm, gn = pro.grade(img, pro.grade_params("moody"), sk), pro.grade(img, pro.grade_params("natural"), sk)
    assert sat(gm[32:, :, :]) < sat(gn[32:, :, :])


def test_grade_is_applied_by_smart_look_only_when_switched_on():
    img = _ramp()
    off = sl.apply_look(img, UNIT, BASE)
    on = sl.apply_look(img, UNIT, dict(BASE, grade="moody"))
    assert np.abs(off - img).max() < 0.21 and np.abs(on - off).max() > 0.03
    assert sl.look_params({"look": {"grade": "moody", "gradeAmt": 0.5}})["grade"] == "moody"


def test_grade_params_match_live():
    r = _node(_load("smart-look.js") + """const S=m.exports;console.log(JSON.stringify(
      ["off","natural","cinematic-warm","moody"].map(n=>[S.gradeParams(n,1),S.gradeParams(n,0.5)]).concat([[S.LOOK_DEFAULTS.grade,S.LOOK_DEFAULTS.gradeAmt]])))""")
    for i, n in enumerate(["off", "natural", "cinematic-warm", "moody"]):
        assert np.allclose(r[i][0], pro.grade_params(n, 1)) and np.allclose(r[i][1], pro.grade_params(n, 0.5))
    assert r[-1] == [sl.LOOK_DEFAULTS["grade"], sl.LOOK_DEFAULTS["gradeAmt"]]


@needs_pw
def test_grade_shader_matches_export():
    img = _ramp(36, 64)
    look = dict(BASE, grade="cinematic-warm")
    ref = sl.apply_look(img, UNIT, look)
    # 64×36 camera on the full-screen window: ×30; sample pixel centres
    pts = [(f"p{i}", int((x + 0.5) * 30), int((y + 0.5) * 30)) for i, (x, y) in enumerate([(3, 5), (20, 5), (40, 9), (60, 12), (10, 25), (32, 28), (55, 30)])]
    got = shader_points(img, look, pts)
    for k, x, y in pts:
        want = ref[y // 30, x // 30] * 255
        assert np.abs(np.array(got[k][:3]) - want).max() <= 3, (k, got[k], want)


# ---------------------------------------------------------------------------------------------------- 2. cleanup
def _noisy(seed, h=48, w=64, base=0.5):
    rng = np.random.default_rng(seed)
    return np.clip(np.full((h, w, 3), base, F32) + rng.normal(0, 0.02, (h, w, 1)).astype(F32), 0, 1)


def test_temporal_denoise_cuts_noise_on_still_areas_and_never_ghosts_motion():
    a, b = _noisy(1), _noisy(2)
    t = pro.temporal(b, a, 1.0)
    assert t.std() < b.std() * 0.85                                   # still area: less noise
    assert pro.temporal(b, a, 0.0) is b and pro.temporal(b, None, 1.0) is b
    # motion: a bright bar moved — the new frame wins (no ghost of the old bar)
    prev = np.full((20, 40, 3), 0.1, F32); prev[:, 5:10] = 0.9
    cur = np.full((20, 40, 3), 0.1, F32); cur[:, 25:30] = 0.9
    t = pro.temporal(cur, prev, 1.0)
    assert t[:, 5:10].max() < 0.11 and t[:, 25:30].min() > 0.89
    assert _h(t) == _h(pro.temporal(cur, prev, 1.0))


def test_sharpen_is_luma_only_and_deband_softens_flat_steps():
    img = np.full((32, 64, 3), 0.3, F32); img[:, 32:] = 0.6; img[..., 0] += 0.1      # an edge, slightly red
    s = pro.sharpen_deband(img, img, 1.0, 0.0)
    assert s[10, 32, 1] > img[10, 32, 1] + 0.02 and s[10, 31, 1] < img[10, 31, 1] - 0.02   # the edge gets crisper
    assert np.allclose(s[10, 32] - img[10, 32], (s[10, 32] - img[10, 32])[1], atol=1e-6)  # the same on R, G, B: luma only
    assert np.allclose(s[:, :20], img[:, :20])                                             # flat areas untouched
    # banding: 1/255 steps every 8 px become a smoother ramp
    band = np.repeat(np.repeat((np.arange(64) // 8)[None, :] / 255.0 + 0.4, 16, 0)[..., None], 3, -1).astype(F32)
    d = pro.sharpen_deband(band, band, 0.0, 1.0)
    assert np.abs(np.diff(d[8, :, 1])).max() < np.abs(np.diff(band[8, :, 1])).max() * 0.85
    assert pro.sharpen_deband(img, img, 0, 0) is img


def test_cleanup_in_the_export_uses_the_last_frame():
    from khordegir import presenter_composite as pc
    frames = [_noisy(i, 180, 320, 0.45) for i in range(4)]
    side = {"params": {"cutout": False, "crop": "wide", "look": dict(BASE, tdn=1.0, sharpen=0.3, deband=0.5)}, "events": [{"t": 0, "layout": "full"}]}
    r = pc.Renderer({}, side, None, None, None, (320, 180), 30.0)
    outs = [r.frame(f, {"layout": "full"}, None, i / 30) for i, f in enumerate(frames)]
    side0 = {"params": {"cutout": False, "crop": "wide", "look": dict(BASE)}, "events": [{"t": 0, "layout": "full"}]}
    r0 = pc.Renderer({}, side0, None, None, None, (320, 180), 30.0)
    outs0 = [r0.frame(f, {"layout": "full"}, None, i / 30) for i, f in enumerate(frames)]
    sl_ = (slice(300, 800), slice(400, 1500))
    assert outs[3][sl_].std() < outs0[3][sl_].std()                  # with the (cored) sharpen: still never noisier
    side1 = {"params": {"cutout": False, "crop": "wide", "look": dict(BASE, tdn=1.0, deband=0.5)}, "events": [{"t": 0, "layout": "full"}]}
    r1 = pc.Renderer({}, side1, None, None, None, (320, 180), 30.0)
    outs1 = [r1.frame(f, {"layout": "full"}, None, i / 30) for i, f in enumerate(frames)]
    assert outs1[3][sl_].std() < outs0[3][sl_].std() * 0.85          # the denoise itself: clearly cleaner
    r2 = pc.Renderer({}, side, None, None, None, (320, 180), 30.0)
    assert _h([r2.frame(f, {"layout": "full"}, None, i / 30) for i, f in enumerate(frames)][3]) == _h(outs[3])   # deterministic


@needs_pw
def test_cleanup_shader_matches_export():
    prev = _noisy(5, 36, 64, 0.45)
    img = _noisy(6, 36, 64, 0.45); img[:, 32:] += 0.25
    img = np.clip(img, 0, 1)
    img = (np.round(img * 255) / 255).astype(F32); prev = (np.round(prev * 255) / 255).astype(F32)
    look = dict(BASE, tdn=1.0, sharpen=0.6, deband=0.6)
    ref = sl.apply_look(img, UNIT, look, prev)
    pts = [(f"p{i}", int((x + 0.5) * 30), int((y + 0.5) * 30)) for i, (x, y) in enumerate([(5, 5), (20, 20), (31, 10), (32, 10), (50, 30)])]
    got = shader_points(img, look, pts, extra={"prev": prev})
    for k, x, y in pts:
        want = ref[y // 30, x // 30] * 255
        assert np.abs(np.array(got[k][:3]) - want).max() <= 4, (k, got[k], want)


# ---------------------------------------------------------------------------------------------------- 3. operator
SKIN = (205, 150, 120)
SOFA = (200, 185, 160)


def _head_scene(w=96, h=54, cx=0.3, cy=0.4, r=0.09, sofa=True):
    img = np.zeros((h, w, 3), np.uint8); img[:] = (225, 225, 228)
    if sofa:
        img[int(h * 0.55):, :] = SOFA
    yy, xx = np.mgrid[0:h, 0:w]
    m = (((xx + 0.5) / w - cx) / r) ** 2 + (((yy + 0.5) / h - cy) / (r * w / h * 1.25)) ** 2 < 1
    img[m] = SKIN
    return img


def test_face_box_finds_the_face_and_ignores_a_beige_sofa():
    fb = pro.face_box(_head_scene(cx=0.3, cy=0.4))
    assert fb is not None and abs(fb[0] - 0.3) < 0.03 and abs(fb[1] - 0.4) < 0.08, fb
    assert 0.08 <= fb[2] <= 0.45
    assert pro.face_box(_head_scene(r=0.0)) is None                  # the sofa alone is not a face
    fb2 = pro.face_box(_head_scene(cx=0.7, cy=0.35))
    assert fb2[0] > 0.6


def test_face_box_matches_live():
    img = _head_scene(cx=0.62, cy=0.37)
    rgba = np.dstack([img, np.full(img.shape[:2], 255, np.uint8)]).ravel().tolist()
    r = _node(_load("smart-look.js") + "const S=m.exports;console.log(JSON.stringify([S.faceBox(%s,96,54),S.faceBox(new Array(96*54*4).fill(0),96,54)]))" % json.dumps(rgba))
    assert np.allclose(r[0], pro.face_box(img), atol=1e-9) and r[1] is None


def _follow_run(F, faces, dt=1 / 30):
    win = (0, 0, 1920, 1080)
    rz = {"x": -192, "y": -108, "w": 2304, "h": 1296}                  # ×1.2 about the centre
    return [F.update(f, rz, win, dt) for f in faces]


def test_face_follow_is_critically_damped_with_a_dead_zone_and_never_jitters():
    seq = [[0.5, 0.38, 0.2, 0.36]] * 5 + [[0.56, 0.38, 0.2, 0.36]] * 150
    out = _follow_run(pro.FaceFollow(), seq)
    xs = [o[0] for o in out]
    assert xs[0] == xs[4] == 0.0
    # the jump of 6 % (> the 3 % dead-zone): the camera follows to the goal, monotonic, no overshoot (critically damped)
    goal = 960 - (-192 + 0.56 * 2304)
    assert abs(xs[-1] - goal) < 2, (xs[-1], goal)
    d = np.diff(xs[5:])
    assert (d <= 1e-9).all() and min(xs) >= goal - 1e-6
    # small wobble inside the dead-zone: the camera holds still
    wob = [[0.5 + 0.01 * ((-1) ** i), 0.38 + 0.01 * ((-1) ** (i // 2)), 0.2, 0.36] for i in range(120)]
    out2 = _follow_run(pro.FaceFollow(), wob)
    assert max(abs(o[0] - out2[0][0]) for o in out2) < 1e-9 and max(abs(o[1] - out2[0][1]) for o in out2) < 1e-9
    # clamped: the picture always covers the window
    out3 = _follow_run(pro.FaceFollow(), [[0.98, 0.9, 0.2, 0.36]] * 90)
    assert min(o[0] for o in out3) >= (1920 - 2304 + 192) - 1e-6 and min(o[1] for o in out3) >= (1080 - 1296 + 108) - 1e-6


def test_face_follow_matches_live():
    seq = [[0.5, 0.38, 0.2, 0.36]] * 3 + [[0.6, 0.3, 0.2, 0.36]] * 40 + [[0.42, 0.45, 0.2, 0.36]] * 40
    py = _follow_run(pro.FaceFollow(), seq)
    js = _node(_load("smart-look.js") + """const S=m.exports, F=new S.FaceFollow(), rz={x:-192,y:-108,w:2304,h:1296};
      console.log(JSON.stringify(%s.map(f=>F.update(f,rz,[0,0,1920,1080],1/30))))""" % json.dumps(seq))
    assert np.allclose(py, js, atol=1e-6)


def test_zoom_budget_and_low_res_warning():
    assert pro.zoom_budget(1280, 1920) == 1.12                       # 720p full screen: only the Calm punch-in
    assert abs(pro.zoom_budget(1920, 1920) - 1.15) < 1e-9
    assert pro.zoom_budget(3840, 1920) > 2.2
    assert pro.zoom_budget(1920, 456) > 4                             # a small corner bubble has plenty of pixels
    assert pro.low_res_warning(720) and pro.low_res_warning(1080) and not pro.low_res_warning(2160) and not pro.low_res_warning(0)
    r = _node(_load("smart-look.js") + "const S=m.exports;console.log(JSON.stringify([S.zoomBudget(1280,1920),S.zoomBudget(3840,1920),S.lowResWarning(1080),S.lowResWarning(1440)]))")
    assert np.allclose(r[:2], [1.12, pro.zoom_budget(3840, 1920)]) and r[2:] == [True, False]


def test_export_operator_follows_the_face_to_the_headroom_line():
    from khordegir import presenter_composite as pc
    from PIL import Image
    small = _head_scene(cx=0.36, cy=0.45, sofa=True)
    cam = np.asarray(Image.fromarray(small).resize((640, 360), Image.NEAREST), np.float32) / 255
    look = dict(BASE, follow=True, followZoom=1.2, zoomCap=True)
    side = {"params": {"cutout": False, "crop": "wide", "look": look}, "events": [{"t": 0, "layout": "full"}]}
    r = pc.Renderer({}, side, None, None, None, (640, 360), 30.0)
    outs = [r.frame(cam, {"layout": "full"}, None, i / 30) for i in range(75)]
    def face_x(f):
        m = (f[..., 0] - f[..., 2] > 0.2) & (f[..., 0] > 0.45)
        return np.nonzero(m)[1].mean() / f.shape[1], np.nonzero(m)[0].mean() / f.shape[0]
    x0, _ = face_x(outs[0]); x1, y1 = face_x(outs[-1])
    assert x1 > x0 + 0.03 and abs(x1 - 0.5) < abs(x0 - 0.5)          # panned toward the centre
    # the zoom budget: a 640-wide source on a 1920 window gets no more than ×1.12 (not the asked ×1.2)
    assert abs(r.follow.o[0]) <= (1920 * 1.12 - 1920) / 2 + 1
    r2 = pc.Renderer({}, side, None, None, None, (640, 360), 30.0)
    outs2 = [r2.frame(cam, {"layout": "full"}, None, i / 30) for i in range(75)]
    assert _h(outs2[-1]) == _h(outs[-1])


# ---------------------------------------------------------------------------------------------------- 4. room polish
def _win_grid(h=54, w=96):
    wx = ((np.arange(w, dtype=F32) + 0.5) / w)[None, :]
    wy = ((np.arange(h, dtype=F32) + 0.5) / h)[:, None]
    return wx, wy


FACE_W = [0.5, 0.38, 0.2, 0.36]


def test_subject_light_and_edge_falloff_need_no_mask():
    wx, wy = _win_grid()
    img = np.full((54, 96, 3), 0.4, F32); img[..., 2] = 0.55                       # a bluish wall, not skin
    sk = pro.skin_mask(img)
    s = pro.polish(img, sk, wx, wy, FACE_W, {"subject": 1.0})
    assert s[20, 48].mean() > img[20, 48].mean() * 1.12                             # lifted around the face
    assert np.allclose(s[2, 2], img[2, 2], atol=1e-4)                               # nothing far from it
    e = pro.polish(img, sk, wx, wy, FACE_W, {"edge": 1.0})
    assert np.allclose(e[27, 48], img[27, 48], atol=1e-4)                           # the centre untouched
    sat = lambda c: c.max() - c.min()
    assert e[1, 1].mean() < img[1, 1].mean() * 0.8 and sat(e[1, 1]) < sat(img[1, 1]) * 0.8   # darker, less saturated
    assert pro.polish(img, sk, wx, wy, FACE_W, {}) is not None and np.allclose(pro.polish(img, sk, wx, wy, FACE_W, {}), img)


def test_highlight_roll_off_keeps_the_white_wall_textured():
    x = np.linspace(0, 1, 101, dtype=F32)
    img = np.repeat(x[None, :, None], 3, -1)
    r = pro.roll_off(img, 1.0, np.zeros(img.shape[:2], F32))
    assert np.allclose(r[0, :60], img[0, :60], atol=1e-6)                           # below the knee: untouched
    assert r[0, 100, 0] < 0.86 and (np.diff(r[0, :, 0]) > 0).all()                  # compressed, still monotonic
    assert abs(np.diff(r[0, 61:64, 0]).mean() - 0.01) < 0.002                       # slope ~1 at the knee (no kink)


def test_wall_wash_is_off_to_one_side_low_and_off_skin():
    wx, wy = _win_grid()
    img = np.full((54, 96, 3), 0.7, F32)
    sk = pro.skin_mask(img)
    for side, col in (("right", "amber"), ("left", "teal"), ("right", "purple")):
        w = pro.polish(img, sk, wx, wy, FACE_W, {"wash": col, "washAmt": 0.35, "washSide": side})
        near, far = (16, 83) if side == "right" else (16, 13), (16, 13) if side == "right" else (16, 83)
        assert np.abs(w[near] - img[near]).max() > 0.03 and np.abs(w[far] - img[far]).max() < 0.005
        assert np.abs(w - img).max() < 0.2                                          # low: a practical lamp, not a spotlight
    amber = pro.polish(img, sk, wx, wy, FACE_W, {"wash": "amber", "washAmt": 0.35})
    assert amber[16, 83, 0] > amber[16, 83, 2]
    skin = np.zeros((54, 96, 3), F32); skin[:] = (0.75, 0.56, 0.45)
    sks = pro.skin_mask(skin)
    ws = pro.polish(skin, sks, wx, wy, FACE_W, {"wash": "teal", "washAmt": 0.35})
    assert np.abs(ws[16, 83] - skin[16, 83]).max() < np.abs(pro.polish(img, sk, wx, wy, FACE_W, {"wash": "teal", "washAmt": 0.35})[16, 83] - img[16, 83]).max() * 0.5
    assert pro.polish(img, sk, wx, wy, FACE_W, {"wash": "off", "washAmt": 1}) is not None


def test_split_tone_and_grain():
    img = _ramp()
    sk = pro.skin_mask(img)
    s = pro.split_tone(img, 1.0, sk)
    assert s[5, 10, 2] > s[5, 10, 0] and s[5, 245, 0] > s[5, 245, 2]               # cool shadows, warm highlights
    assert np.abs(s - img).max() < 0.03                                              # subtle
    n = pro.grain_noise(0, 0, 200, 100, 7)
    assert abs(float(n.mean())) < 0.01 and 0.25 < float(n.std()) < 0.32 and n.min() >= -0.5 and n.max() <= 0.5
    assert _h(n) == _h(pro.grain_noise(0, 0, 200, 100, 7)) and _h(n) != _h(pro.grain_noise(0, 0, 200, 100, 8))
    assert np.array_equal(pro.grain_noise(50, 20, 80, 40, 7), n[20:40, 50:80])      # position-keyed, not order-keyed


def test_room_polish_in_the_export_and_the_grain_over_the_window():
    from khordegir import presenter_composite as pc
    cam = np.full((180, 320, 3), 0.55, F32); cam[..., 2] = 0.6
    look = dict(BASE, subject=0.8, edge=0.6, roll=0.5, split=0.3, wash="amber", washAmt=0.4, grain=0.02)
    side = {"params": {"cutout": False, "crop": "wide", "look": look}, "events": [{"t": 0, "layout": "corner", "pos": "br", "size": 0.3}]}
    r = pc.Renderer({}, side, None, None, None, (320, 180), 30.0)
    f1 = r.frame(cam, {"layout": "corner", "pos": "br", "size": 0.3}, None, 0)
    f2 = r.frame(cam, {"layout": "corner", "pos": "br", "size": 0.3}, None, 1 / 30)
    from khordegir import presenter_studio as ps
    x, y, w, h = ps.camera_window({"layout": "corner", "pos": "br", "size": 0.3})
    inside = f1[int(y + h * 0.4):int(y + h * 0.6), int(x + w * 0.4):int(x + w * 0.6)]
    assert inside.std() > 0.005                                                     # grain inside the window
    assert not np.array_equal(f1, f2)                                               # it moves frame to frame
    assert np.array_equal(f1[:200, :200], f2[:200, :200])                           # and stays in the window
    r2 = pc.Renderer({}, side, None, None, None, (320, 180), 30.0)
    assert _h(r2.frame(cam, {"layout": "corner", "pos": "br", "size": 0.3}, None, 0)) == _h(f1)


@needs_pw
def test_room_polish_and_grain_shader_match_export():
    img = _ramp(36, 64)
    look = dict(BASE, subject=0.8, edge=0.7, roll=0.6, split=0.5, wash="purple", washAmt=0.5, washSide="left", grade="natural")
    geom = {"ox": 0.0, "oy": 0.0, "k": 30.0, "win": (0, 0, 1920, 1080), "face": pro.face_in_window(pro.FACE_DEFAULT, {"x": 0, "y": 0, "w": 1920, "h": 1080}, (0, 0, 1920, 1080))}
    ref = sl.apply_look(img, UNIT, look, None, geom)
    pts = [(f"p{i}", int((x + 0.5) * 30), int((y + 0.5) * 30)) for i, (x, y) in enumerate([(3, 3), (8, 10), (32, 12), (60, 2), (10, 30), (32, 20), (58, 33)])]
    got = shader_points(img, look, pts)
    for k, x, y in pts:
        want = ref[y // 30, x // 30] * 255
        assert np.abs(np.array(got[k][:3]) - want).max() <= 3, (k, got[k], want)
    # grain: bit-identical hash (flat grey, nothing else on)
    flat = np.full((36, 64, 3), 0.5, F32)
    gpts = [(f"g{i}", x, y) for i, (x, y) in enumerate([(100, 100), (101, 100), (960, 540), (1500, 900), (7, 1000)])]
    got = shader_points(flat, dict(BASE, grain=0.03), gpts, extra={"frame": 42})
    for k, x, y in gpts:
        want = (0.5 + 0.03 * 2 * pro.grain_noise(x, y, x + 1, y + 1, 42)[0, 0]) * 255
        assert abs(got[k][0] - want) <= 1.01, (k, got[k], want)


# ---------------------------------------------------------------------------------------------------- 5. the preset
def test_pro_camera_preset_combines_every_part_with_one_strength():
    pr = pro.pro_look()
    lk = pr["look"]
    assert pr["smartCam"] == {"on": True, "intensity": "calm"}
    assert lk["on"] and lk["grade"] == "cinematic-warm" and lk["follow"] and lk["zoomCap"]
    assert lk["vignette"] > 0 and lk["tdn"] > 0 and lk["sharpen"] > 0 and lk["subject"] > 0 and lk["edge"] > 0 and lk["roll"] > 0
    assert lk["wash"] == "off" and lk["grain"] == 0                  # the optional parts stay off unless asked
    assert set(lk) <= set(sl.LOOK_DEFAULTS)                           # every key is a real Smart look setting
    lo, hi = pro.pro_look(0.2)["look"], pro.pro_look(1.0)["look"]
    for k in ("vignette", "gradeAmt", "tdn", "sharpen", "subject", "edge", "roll", "split", "followZoom"):
        assert lo[k] < hi[k], k
    z = pro.pro_look(0)["look"]
    assert z["gradeAmt"] == z["tdn"] == z["subject"] == 0 and z["followZoom"] == 1
    w = pro.pro_look(0.7, wash="teal", grain=True, wash_side="left")["look"]
    assert w["wash"] == "teal" and w["washSide"] == "left" and w["grain"] > 0
    assert pro.pro_look(0.7, wash="disco")["look"]["wash"] == "off"
    # no segmentation anywhere: the preset never turns background removal on
    assert "cutout" not in pr and "cutout" not in lk


def test_pro_camera_preset_matches_live():
    cases = [(0.7, "off", False, "right"), (0.0, "amber", True, "left"), (0.35, "purple", True, "right"), (1.0, "teal", False, "left"), (0.55, "off", True, "right")]
    js = _node(_load("smart-look.js") + "const S=m.exports;console.log(JSON.stringify(%s.map(c=>S.proLook(...c))))" % json.dumps(cases))
    for c, j in zip(cases, js):
        py = pro.pro_look(*c)
        assert j["smartCam"] == py["smartCam"]
        for k, v in py["look"].items():
            assert (abs(j["look"][k] - v) < 1e-9) if isinstance(v, float) and not isinstance(v, bool) else j["look"][k] == v, (c, k, j["look"][k], v)


def test_pro_camera_preset_renders_deterministically_and_reports_its_cost():
    import time
    from khordegir import presenter_composite as pc
    from PIL import Image
    small = _head_scene(cx=0.45, cy=0.4, sofa=True)
    cam = np.asarray(Image.fromarray(small).resize((640, 360), Image.BILINEAR), np.float32) / 255
    def run(look, n=6):
        side = {"params": {"cutout": False, "crop": "wide", "look": look}, "events": [{"t": 0, "layout": "full"}]}
        r = pc.Renderer({}, side, None, None, None, (640, 360), 30.0)
        t0 = time.perf_counter()
        fr = [r.frame(cam, {"layout": "full"}, None, i / 30) for i in range(n)]
        return fr[-1], (time.perf_counter() - t0) / n
    base, t_base = run(dict(sl.LOOK_DEFAULTS, stabilize=False))
    full, t_pro = run(dict(pro.pro_look(0.7, grain=True)["look"], stabilize=False))
    assert _h(full) == _h(run(dict(pro.pro_look(0.7, grain=True)["look"], stabilize=False))[0])
    assert np.abs(full - base).mean() > 0.01
    assert t_pro < t_base * 3 + 0.25, (t_base, t_pro)                  # cheap: well under 3× the plain natural camera


@needs_pw
def test_camera_panel_pro_camera_one_click(tmp_path):
    import threading
    import time
    import urllib.request
    from khordegir.live import LiveApp
    proj = tmp_path / "p"
    proj.mkdir()
    (proj / "video.yaml").write_text("title: t\nslides:\n  - say: hello there\n    title: One\n", encoding="utf-8")
    srv = LiveApp(proj).make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    live = lambda: json.loads(opener.open(base + "/live/presenter", timeout=10).read())["state"]   # noqa: E731
    look = lambda: (live().get("params") or {}).get("look") or {}                                  # noqa: E731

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
            b = p.chromium.launch(args=ARGS + ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
            ctx = b.new_context(viewport={"width": 1400, "height": 900}, permissions=["camera", "microphone"])
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(base + "/studio", wait_until="domcontentloaded")
            pg.wait_for_function("() => window.studio && window.studio.ready && !!window.KhPresenterPanel && !!window.KhSmartLook", timeout=40000)
            pg.evaluate("() => { KhPresenterPanel.open(); KhPresenterPanel.setEnabled(true); KhPresenterPanel.switchTo({ layout: 'full', look: 'dark-studio' }); }")
            # Pro camera is ON by default (Natural grade), with the visible badge; one click turns it off, and it stays off
            until(lambda: look().get("pro") == 0.7 and look().get("grade") == "natural", "Pro camera on by default")
            assert pg.input_value("#cpProS") == "0.7" and pg.is_checked("[data-pro-t=polish]")
            pg.wait_for_function("() => { const b = document.getElementById('khProBadge'); return b && !b.hidden && b.textContent.includes('Pro camera: On'); }", timeout=10000)
            pg.click("#khProBadge")
            until(lambda: look().get("pro") == 0 and look().get("subject") == 0 and look().get("grade") == "off", "one-click off")
            assert "Pro camera: Off" in pg.text_content("#khProBadge") and not pg.is_checked("[data-pro-t=polish]")
            pg.reload(wait_until="domcontentloaded")
            pg.wait_for_function("() => window.studio && window.studio.ready && !!window.KhPresenterPanel && !!window.KhSmartLook", timeout=40000)
            pg.evaluate("() => { KhPresenterPanel.open(); KhPresenterPanel.setEnabled(true); }")
            pg.wait_for_function("() => { const b = document.getElementById('khProBadge'); return b && !b.hidden; }", timeout=10000)
            time.sleep(1.0)
            assert look().get("pro") == 0 and "Pro camera: Off" in pg.text_content("#khProBadge")   # explicit off persists
            pg.click("#cpPro")
            want = dict(pro.pro_look(0.7)["look"], grade="natural")
            until(lambda: look().get("pro") == 0.7 and look().get("grade") == "natural", "the preset on the server")
            lk = look()
            for k, v in want.items():
                assert lk.get(k) == v, (k, lk.get(k), v)
            assert (live().get("params") or {}).get("smartCam") == {"on": True, "intensity": "calm"}
            assert (live().get("params") or {}).get("cutout") is not True          # never background removal
            for part in ("clean", "polish", "follow"):
                assert pg.is_checked(f"[data-pro-t={part}]"), part
            assert not pg.is_checked("[data-pro-t=grain]")
            # one strength slider
            pg.evaluate("() => { const r = document.getElementById('cpProS'); r.value = 1; r.dispatchEvent(new Event('input')); }")
            until(lambda: look().get("pro") == 1 and look().get("subject") == 0.7, "strength 1 on the server")
            # each part its own switch; the wall-wash and grade pickers
            pg.uncheck("[data-pro-t=polish]")
            until(lambda: look().get("subject") == 0 and look().get("edge") == 0, "room polish off")
            pg.check("[data-pro-t=grain]")
            until(lambda: look().get("grain", 0) > 0, "grain on")
            pg.select_option("[data-look-sel=wash]", "purple")
            until(lambda: look().get("wash") == "purple", "wall wash purple")
            pg.select_option("[data-look-sel=grade]", "moody")
            until(lambda: look().get("grade") == "moody", "grade moody")
            assert not errs, errs
            b.close()
    finally:
        srv.shutdown()


def test_pro_camera_doc_has_the_capture_and_room_tips():
    doc = (PKG_DIR.parent / "docs" / "pro-camera-look.md").read_text(encoding="utf-8")
    for s in ("rear main camera", "USB", "1080p", "Lock exposure, focus and white balance", "eye level", "no window behind",
              "Make the real room look better", "corner", "1–2 m", "radiator", "solid dark", "lamp, a plant or a shelf", "45°", "LED strip"):
        assert s in doc, s
    assert "no background removal" in doc.lower() or "No background removal" in doc
