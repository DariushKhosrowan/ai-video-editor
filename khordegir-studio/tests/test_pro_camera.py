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
