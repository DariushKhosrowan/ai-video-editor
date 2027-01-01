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
