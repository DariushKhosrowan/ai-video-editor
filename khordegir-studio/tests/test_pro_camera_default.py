"""Pro camera ON by default for every recording (pro_camera.pro_default = smart-look.js proDefault): new takes and
projects that never set it get the whole look; an explicit off sticks; background removal is never switched on."""
from __future__ import annotations

import json
import shutil
import subprocess

import numpy as np
import pytest

from khordegir import pro_camera as pro
from khordegir import smart_look as sl
from khordegir.project import PKG_DIR

PRES = PKG_DIR / "live_ui" / "presenter"
CASES = [
    {},
    {"cutout": False},
    {"cutout": True},
    {"look": {"vignette": 0.6}},
    {"look": {"wash": "teal", "grain": 0.01}},
    {"look": dict(pro.PRO_OFF)},
    {"look": {"pro": 1.0, "grade": "moody"}, "smartCam": {"on": True, "intensity": "viral"}},
    {"smartCam": {"on": False}},
    {"smartCam": {"intensity": "dynamic"}},
]


def test_fresh_take_gets_every_pro_camera_part():
    p = pro.pro_default({})
    lk = p["look"]
    want = dict(pro.pro_look(pro.PRO_STRENGTH)["look"], grade="natural")
    assert lk == want and lk["pro"] == 0.7 and pro.pro_on(lk)
    assert lk["vignette"] == 0.425 and lk["follow"] is True and lk["zoomCap"] is True
    assert min(lk["tdn"], lk["sharpen"], lk["deband"], lk["subject"], lk["edge"], lk["roll"], lk["split"]) > 0
    assert lk["wash"] == "off" and lk["grain"] == 0                         # the optional extras stay off
    assert p["smartCam"] == {"on": True, "intensity": "calm"}
    assert p["cutout"] is False                                              # never background removal


def test_explicit_off_and_user_choices_are_respected():
    off = pro.pro_default({"look": dict(pro.PRO_OFF), "smartCam": {"on": False}})
    assert off["look"] == pro.PRO_OFF and not pro.pro_on(off["look"]) and off["smartCam"] == {"on": False}
    assert pro.pro_default({"look": {"vignette": 0.6}})["look"]["vignette"] == 0.6
    mine = {"look": {"pro": 1.0, "grade": "moody"}, "smartCam": {"on": True, "intensity": "viral"}, "cutout": False}
    assert pro.pro_default(mine) == mine
    assert pro.pro_default({"cutout": True})["cutout"] is True              # an explicit cutout is kept, never added
    assert pro.pro_default({"smartCam": {"intensity": "dynamic"}})["smartCam"] == {"intensity": "dynamic", "on": True}
    p = pro.pro_default({})
    assert pro.pro_default(p) == p                                           # idempotent


def test_live_default_matches_export_default():
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    js = ("const vm=require('vm'),fs=require('fs');const m={exports:{}};vm.runInNewContext(fs.readFileSync(%s,'utf8'),{module:m,globalThis:{}});"
          "const S=m.exports;console.log(JSON.stringify(%s.map((c)=>S.proDefault(c))));") % (json.dumps(str(PRES / "smart-look.js")), json.dumps(CASES))
    out = subprocess.run([node, "-e", js], capture_output=True, text=True, timeout=60, cwd="/")
    assert out.returncode == 0, out.stderr
    got = json.loads(out.stdout)
    for c, g in zip(CASES, got):
        want = pro.pro_default(c)
        assert sl.look_params(g) == sl.look_params(want), c
        assert g.get("smartCam") == want.get("smartCam") and g.get("cutout") == want.get("cutout"), c


def test_default_look_is_really_applied_in_export():
    rng = np.random.default_rng(3)
    img = rng.uniform(0.2, 0.8, (36, 64, 3)).astype(np.float32)
    unit = {"gain": [1.0, 1.0, 1.0], "denoise": 0.0}
    on = sl.apply_look(img, unit, sl.look_params(pro.pro_default({})))
    off = sl.apply_look(img, unit, sl.look_params(pro.pro_default({"look": dict(pro.PRO_OFF)})))
    assert np.abs(on - off).mean() > 0.002


def test_camera_panel_boots_with_the_default_and_shows_the_badge():
    js = (PRES / "camera-panel.js").read_text(encoding="utf-8")
    assert "P.state.params = withProDefault(P.state.params)" in js                 # boot
    assert "P.state.params = withProDefault({ cutout: false })" in js              # Reset
    assert "🎬 Pro camera: On" in js and 'id = "khProBadge"' in js and "setPro(!proIsOn())" in js
