"""Presenter Studio (docs/PRESENTER-STUDIO-PLAN.md) — looks, video.yaml keys, the per-beat layout timeline and framing."""
from __future__ import annotations

import pytest

from khordegir import presenter_studio as ps
from khordegir.presenter import apply_presenter_to_slide, normalize_presenter


def test_presets_file_has_the_five_named_looks():
    names = {p["name"] for p in ps.presets()}
    assert {"Calm study", "Library by window", "Modern studio", "In front of the slide", "Corner bubble"} <= names
    for p in ps.presets():
        full = ps.resolve_look(p["id"])
        assert full["layout"] in ps.LAYOUTS and full["key"]["chroma"] > 0 and "framing" in full


@pytest.mark.parametrize("v,want", [("Calm study", "calm-study"), ("calm_study", "calm-study"), ("library", "library-window"),
                                    ("In front of the slide", "slide"), ("bubble", "corner-bubble"), ("Modern Studio", "modern-studio")])
def test_find_preset_by_name_or_alias(v, want):
    assert ps.find_preset(v)["id"] == want


def test_layout_words_and_old_visible_hidden_keep_working():
    assert ps.normalize_layout("corner") == "corner" and ps.normalize_layout("PiP") == "corner"
    assert ps.normalize_layout("in front") == "full" and ps.normalize_layout("side") == "side"
    assert ps.normalize_layout("hidden") == "off" and ps.normalize_layout(False) == "off"
    assert ps.normalize_layout("visible") is None  # visible = keep whatever layout is current
    # the old switch: corner / side / full are "visible", off is "hidden"
    assert normalize_presenter("corner") == "visible" and normalize_presenter("full") == "visible"
    assert normalize_presenter("off") == "hidden"


def test_layout_kept_on_the_slide_and_hidden_still_reflows():
    s = {"template": "quote", "presenter": "full", "layout": "SCAM", "say": "x"}
    apply_presenter_to_slide(s, "visible")
    assert s["presenter"] == "visible" and s["presenter_layout"] == "full" and s["layout"] == "SCAM"
    h = {"template": "quote", "presenter": "off", "layout": "SCAM", "say": "x"}
    apply_presenter_to_slide(h, "visible")
    assert h["presenter"] == "hidden" and h["layout"] == "SLIDE" and "presenter_layout" not in h


@pytest.mark.parametrize("v,kind,ref", [("stage-blur", "stage-blur", None), ("stage", "stage", None), ("set:calm-study", "set", "calm-study"),
                                        ("image:img/room.jpg", "image", "img/room.jpg"), ("video:loops/fire.mp4", "video", "loops/fire.mp4"),
                                        ("#203040", "color", "#203040"), ("calm-study", "set", "calm-study"), ("bg.png", "image", "bg.png")])
def test_parse_bg(v, kind, ref):
    bg = ps.parse_bg(v)
    assert bg["kind"] == kind and bg.get("ref") == ref


def _data(**kw):
    d = {"title": "t", "slides": [
        {"say": "one"},
        {"say": "two", "presenter": "full", "presenter_look": "Library by window"},
        {"say": "three"},
        {"say": "four", "presenter": "off"},
        {"say": "five", "presenter": "corner", "presenter_pos": "tl"},
    ]}
    d.update(kw)
    return d


def test_timeline_follows_the_beats_and_inherits():
    ev = [{"t": 0, "beat": 1}, {"t": 10, "beat": 2}, {"t": 20, "beat": 3}, {"t": 30, "beat": 4}, {"t": 40, "beat": 5}]
    segs = ps.timeline(_data(), ev, duration=50)
    lay = [(s["t0"], s["layout"], s.get("look")) for s in segs]
    assert lay[0] == (0.0, "corner", "corner-bubble")          # project default (not calm) = corner bubble
    assert lay[1] == (10.0, "full", "library-window")          # beat 2 brings its look
    assert all(s["t0"] != 20.0 for s in segs)                   # beat 3 inherits: no new segment
    assert lay[2][:2] == (30.0, "off")
    assert lay[3][:2] == (40.0, "corner") and segs[3]["pos"] == "tl"
    assert segs[-1]["t1"] == 50.0 and segs[0]["t1"] == 10.0
    assert ps.state_at(segs, 25)["look"] == "library-window"


def test_calm_episode_defaults_to_blur_background_with_slow_transitions():
    segs = ps.timeline(_data(edit_style="calm"), [{"t": 0, "beat": 1}])
    # since the camera-cutout upgrade (2026-12-30) the podcast opens on his own room, softly blurred (Blur background)
    assert segs[0]["look"] == "blur-room" and segs[0]["layout"] == "full"
    assert segs[0]["transition"] == ps.TRANSITION_S["calm"] > ps.TRANSITION_S["normal"]
    assert ps.transition_seconds({}) == 0.6


def test_hotkey_override_holds_until_a_beat_sets_its_own_keys():
    ev = [{"t": 0, "beat": 1}, {"t": 10, "beat": 2}, {"t": 20, "beat": 3}, {"t": 30, "beat": 4}]
    ov = [{"t": 12, "look": "slide"}, {"t": 21, "layout": "side"}]
    segs = ps.timeline(_data(), ev, ov)
    assert ps.state_at(segs, 15)["look"] == "slide" and ps.state_at(segs, 15)["bg"] == "stage-blur"
    assert ps.state_at(segs, 25)["layout"] == "side"           # beat 3 has no keys: the override holds
    assert ps.state_at(segs, 31)["layout"] == "off"            # beat 4 says off


def test_blank_beat_hides_the_presenter():
    segs = ps.timeline(_data(), [{"t": 0, "beat": 1}, {"t": 5, "beat": 1, "blank": True}, {"t": 7, "beat": 1, "blank": False}])
    assert ps.state_at(segs, 6)["layout"] == "off" and ps.state_at(segs, 8)["layout"] == "corner"


def test_beat_jump_applies_every_beat_in_between():
    segs = ps.timeline(_data(), [{"t": 0, "beat": 1}, {"t": 5, "beat": 3}])
    assert ps.state_at(segs, 6)["look"] == "library-window"


def test_framing_full_right_third_headroom():
    st = {"layout": "full", "pos": "right", "look": "calm-study"}
    r = ps.frame_target((0.35, 0.12, 0.65, 1.0), 1280, 720, st)
    look = ps.resolve_look("calm-study")
    head_y = r["y"] + 0.12 * r["h"]
    # eye-line framing (2026-12-30): the eyes aim at the upper third, the headroom stays between 4 % and 14 %
    assert look["framing"]["eyeLine"] == 0.33
    eye = 0.12 + 0.5 * 0.45 * 0.3 * 1280 / 720
    want = min(1080 * 0.14, max(1080 * 0.04, 1080 * 0.33 - (eye - 0.12) * r["h"]))
    assert abs(head_y - want) < 1.0 and 1080 * 0.04 - 1 <= head_y <= 1080 * 0.14 + 1
    cx = r["x"] + 0.5 * r["w"]
    assert abs(cx - 1920 * 2 / 3) < 1.0
    assert r["y"] + r["h"] >= 1080 - 1  # the camera's bottom edge never shows inside the frame
    left = ps.frame_target((0.35, 0.12, 0.65, 1.0), 1280, 720, dict(st, pos="left"))
    assert abs(left["x"] + 0.5 * left["w"] - 640) < 1.0


def test_framing_corner_fills_the_bubble():
    st = {"layout": "corner", "pos": "br", "size": 0.24, "look": "corner-bubble"}
    r = ps.frame_target((0.35, 0.1, 0.65, 1.0), 1280, 720, st)
    bx, by, bw, bh = ps.corner_box("br", 0.24)
    assert abs((r["x"] + 0.5 * r["w"]) - (bx + bw / 2)) < 1.0
    assert abs((r["y"] + 0.1 * r["h"]) - (by + bh * 0.06)) < 1.0


def test_reframer_is_slow_and_ignores_small_moves():
    rf = ps.Reframer(tau=3.0, deadzone=0.03)
    a = {"x": 0.0, "y": 0.0, "w": 1920.0, "h": 1080.0}
    rf.update(a, 1 / 30)
    small = dict(a, x=20.0)  # 1 % of the width: inside the dead-zone
    for _ in range(60):
        out = rf.update(small, 1 / 30)
    assert out["x"] == pytest.approx(0.0, abs=1e-6)
    big = dict(a, x=400.0)
    xs = [rf.update(big, 1 / 30)["x"] for _ in range(30)]  # one second
    assert 0 < xs[0] < 20 and xs[-1] < 400 * 0.6           # glides, no jump
    assert all(b >= a_ for a_, b in zip(xs, xs[1:]))        # monotonic, never overshoots
    for _ in range(600):
        out = rf.update(big, 1 / 30)
    assert out["x"] == pytest.approx(400.0, abs=0.5)


def test_side_layout_shrinks_the_stage():
    x, y, w, h = ps.stage_rect("side", "right")
    assert w < 1920 * 0.62 and abs(w / h - 16 / 9) < 1e-6 and x < 100
    assert ps.stage_rect("full", "right") == (0.0, 0.0, 1920.0, 1080.0)


def test_speck_of_matte_noise_is_not_framed_as_a_person():
    """A tiny matte box (a lamp, a corner of the room) was framed like a person — scaled ×2.4 around it — which pushed
    the real person off the frame. It now counts as nobody: the camera stays centred."""
    st = {"layout": "full", "pos": "right", "look": "dark-studio"}
    assert ps.plausible_person((0.35, 0.12, 0.65, 1.0))
    assert not ps.plausible_person((0.0, 0.0, 0.03, 0.06))
    assert not ps.plausible_person(None)
    assert ps.frame_target((0.0, 0.0, 0.03, 0.06), 1280, 720, st) == ps.frame_target((0.3, 0.15, 0.7, 1.0), 1280, 720, st)


def test_framing_matches_the_live_engine():
    """presenter_studio.frame_target (export) and presenter-core.js frameTarget (live) give the same rectangle."""
    import json as _json
    import shutil
    import subprocess
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    core = ps.PKG_DIR / "live_ui" / "presenter" / "presenter-core.js"
    presets = ps.PKG_DIR / "assets" / "presenter" / "presets.json"
    cases = [((0.35, 0.12, 0.65, 1.0), {"layout": "full", "pos": "right", "look": "calm-study"}),
             ((0.0, 0.0, 0.03, 0.06), {"layout": "full", "pos": "center", "look": "dark-studio"}),
             ((0.0, 0.0, 1.0, 1.0), {"layout": "side", "pos": "left", "look": "library-window"}),
             ((0.3, 0.1, 0.7, 0.9), {"layout": "corner", "pos": "br", "size": 0.24, "look": "corner-bubble"})]
    js = ("const vm=require('vm'),fs=require('fs');const m={exports:{}};vm.runInNewContext(fs.readFileSync(%s,'utf8'),{module:m,globalThis:{}});"
          "const PC=m.exports;PC.setPresets(JSON.parse(fs.readFileSync(%s,'utf8')));"
          "console.log(JSON.stringify(%s.map(([b,s])=>PC.frameTarget(b,1280,720,s))))") % (
        _json.dumps(str(core)), _json.dumps(str(presets)), _json.dumps([[list(b), s] for b, s in cases]))
    out = subprocess.run([node, "-e", js], capture_output=True, text=True, timeout=30, cwd="/")
    assert out.returncode == 0, out.stderr
    for got, (b, s) in zip(_json.loads(out.stdout), cases):
        want = ps.frame_target(b, 1280, 720, s)
        for k in "xywh":
            assert abs(got[k] - want[k]) < 1e-6, (b, s, got, want)
