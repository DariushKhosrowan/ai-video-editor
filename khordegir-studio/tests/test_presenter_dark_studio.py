"""Dark studio: photographic CC0 plates (presenter_plates.py) and the "into the room" integration
(presenter_integrate.py) used by the export compositor and mirrored in cutout-gl.js. docs/DARK-STUDIO-SET-PLAN.md."""
from __future__ import annotations

import json
import math

import numpy as np
import pytest

pytest.importorskip("PIL")
from khordegir import matting as mt  # noqa: E402
from khordegir import presenter_composite as pc  # noqa: E402
from khordegir import presenter_integrate as pi  # noqa: E402
from khordegir import presenter_plates as pp  # noqa: E402
from khordegir import presenter_sets as sets  # noqa: E402
from khordegir import presenter_studio as ps  # noqa: E402
from khordegir.project import PKG_DIR  # noqa: E402

DARK = ("dark-studio", "dark-studio-warm", "dark-studio-cool")
F32 = np.float32


# ------------------------------------------------------------------------------------------- the plates (assets)
@pytest.mark.parametrize("sid", DARK)
def test_plate_set_loads_and_is_a_licence_clean_dim_photo(sid):
    meta = json.loads((sets.OUT_DIR / sid / "set.json").read_text(encoding="utf-8"))
    assert meta["id"] == sid and meta["kind"] == "plate" and meta["size"] == [1920, 1080]
    assert "CC0" in meta["licence"] and meta["source"]["url"].startswith("https://polyhaven.com/a/")
    assert len(meta["source"]["sha256"]) == 64 and meta["layers"] == {"bg": "bg.jpg"}
    L = sets.load_set(sid)
    bg = L["bg"]
    assert bg.shape == (1080, 1920, 3) and "mid" not in L and "fg" not in L
    y = mt.luma(bg)
    assert 0.03 < y.mean() < 0.2, "a dim room, not a black void and not a bright one"
    assert bg.min() >= 0.0 and np.percentile(y, 1) > 0.002, "lifted blacks like a real camera (never crushed #000)"
    # out of focus: little fine detail (the lens blur), but not a flat gradient either (a real room is there)
    assert np.abs(np.diff(y, axis=1)).mean() < 0.012
    assert y[::8, ::8].std() > 0.015
    assert (sets.OUT_DIR / sid / "thumb.jpg").is_file()


def test_warm_plate_has_bright_practical_bokeh():
    y = mt.luma(sets.load_set("dark-studio-warm")["bg"])
    assert np.percentile(y, 99.9) > 0.6 and np.median(y) < 0.12  # glowing bulbs in a dark room


def test_every_plate_asset_is_in_the_licence_logs():
    log = (sets.OUT_DIR / "LICENSES.md").read_text(encoding="utf-8")
    top = (PKG_DIR.parent / "LICENSES").read_text(encoding="utf-8")
    for sid in DARK:
        assert f"| {sid} |" in log
    for src in pp.HDRIS.values():
        assert src["page"] in log and src["page"] in top and src["sha256"] in log and "CC0" in src["licence"]


def test_plates_and_looks_agree():
    for sid in DARK:
        meta = json.loads((sets.OUT_DIR / sid / "set.json").read_text(encoding="utf-8"))
        look = ps.resolve_look(sid)
        assert look["bg"] == "set:" + sid and look["layout"] == "full" and look.get("integrate")
        assert np.sign(look["light"]["dir"][0]) == np.sign(meta["light"]["dir"][0]) == np.sign(pp.PLATES[sid]["light"]["dir"][0])
        assert look["shadow"]["contact"] == 0 and look["grain"] == 0  # occlusion + one frame grain instead


# ------------------------------------------------------------------------------------------- selecting it
def test_dark_studio_is_selectable_and_blur_background_is_the_full_default():
    # since the camera-cutout upgrade (2026-12-30) full screen from the corner bubble shows his own room, blurred;
    # the Dark studio is one word away
    st = ps.apply_spec({"layout": "corner", "bg": "none", "look": "corner-bubble"}, {"layout": "full"})
    assert st["bg"] == "room-blur"
    assert ps.apply_spec(st, {"bg": "dark-studio"})["bg"] == "dark-studio"
    assert ps.parse_bg(ps.apply_spec(st, {"bg": "dark-studio"})["bg"]) == {"kind": "set", "ref": "dark-studio"}
    for v, ref in (("dark-studio", "dark-studio"), ("Dark studio", "dark-studio"), ("set:dark-studio-warm", "dark-studio-warm"),
                   ("warm lamp", "dark-studio-warm"), ("dark-studio-cool", "dark-studio-cool"), ("cool studio", "dark-studio-cool")):
        assert ps.parse_bg(v) == {"kind": "set", "ref": ref}, v
    assert ps.find_preset("Dark studio – warm lamp")["id"] == "dark-studio-warm"
    assert ps.find_preset("dark studio cool")["id"] == "dark-studio-cool"
    assert ps.beat_spec({"presenter": "full", "presenter_bg": "dark-studio"}) == {"layout": "full", "bg": "set:dark-studio"}
    assert ps.beat_spec({"presenter_look": "dark-studio-warm"})["look"] == "dark-studio-warm"
    js = (PKG_DIR / "live_ui" / "presenter" / "presenter-core.js").read_text(encoding="utf-8")
    panel = (PKG_DIR / "live_ui" / "presenter" / "camera-panel.js").read_text(encoding="utf-8")
    for sid in DARK:
        assert f'"{sid}"' in js and sid in panel


# ------------------------------------------------------------------------------------------- the optics
def test_disc_kernel_and_lens_blur_make_bokeh_discs():
    k = pp.disc_kernel(6.0)
    assert abs(float(k.sum()) - 1) < 1e-5 and k.shape[0] == k.shape[1]
    img = np.zeros((64, 64, 3), F32)
    img[32, 32] = 400.0  # one bright practical (HDR, unclipped)
    out = pp.lens_blur(img, 6.0)
    disc = out[..., 0]
    assert abs(float(disc.sum()) - 400) < 1.0               # energy kept
    assert disc[32, 32] > 0 and disc[32, 37] > 0.5 * disc[32, 32]  # flat-topped disc (a Gaussian would fall off)
    assert disc[32, 41] < 1e-3 * disc[32, 32]                # with a defined rim


def test_rectilinear_view_and_filmic():
    H, W = 64, 128
    pano = np.zeros((H, W, 3), F32)
    pano[:, W // 2] = 1.0  # a vertical line at yaw 180°
    v = pp.rectilinear(pano, 180.0, 0.0, 60.0, 64, 36)
    col = v.mean((0, 2))
    assert abs(int(np.argmax(col)) - 32) <= 1
    x = np.linspace(0, 20, 50, dtype=F32)
    y = pp.filmic(x)
    assert np.all(np.diff(y) >= 0) and y[0] == 0 and y[-1] <= 1


def test_radiance_decoder_reads_flat_and_rle_scanlines(tmp_path):
    w, h = 16, 3
    head = b"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n" + f"-Y {h} +X {w}\n".encode()
    flat = np.zeros((h, w, 4), np.uint8)
    flat[..., :3] = 128; flat[..., 3] = 129  # 128 * 2^(129-136) = 1.0
    p = tmp_path / "flat.hdr"
    p.write_bytes(head + flat.tobytes())
    im = pp._read_rgbe(p)
    assert im.shape == (h, w, 3) and np.allclose(im, 1.0)
    # new-style RLE: each channel a run of w equal bytes
    rows = b""
    for _ in range(h):
        rows += bytes([2, 2, w >> 8, w & 255])
        for val in (64, 128, 255, 130):
            rows += bytes([128 + w, val])
    p2 = tmp_path / "rle.hdr"
    p2.write_bytes(head + rows)
    im2 = pp._read_rgbe(p2)
    assert np.allclose(im2[0, 0], np.array([64, 128, 255]) * 2.0 ** (130 - 136))


# ------------------------------------------------------------------------------------------- integration functions
def _person(h=180, w=320):
    a = np.zeros((h, w), F32)
    yy, xx = np.mgrid[0:h, 0:w]
    a[((xx - 160) / 70) ** 2 + ((yy - 120) / 90) ** 2 < 1] = 1
    return a


def test_relight_lamp_side_brighter_far_side_falls_off_and_takes_the_lamp_colour():
    a = _person()
    c = np.full(a.shape + (3,), 0.5, F32)
    box = ps.bbox_from_alpha(mt.resize(a, 64, 36))
    base = pi.relight(c, a, box, (-1.0, 0.0), (1.0, 0.8, 0.6), 0.15, 0.0)
    fall = pi.relight(c, a, box, (-1.0, 0.0), (1.0, 0.8, 0.6), 0.15, 0.3)
    left, right = (slice(100, 140), slice(100, 120)), (slice(100, 140), slice(200, 220))
    assert base[left].mean() > base[right].mean()             # the lamp is on the left
    assert fall[right].mean() < base[right].mean() - 0.03     # falloff darkens the side away from it
    assert abs(fall[left].mean() - base[left].mean()) < 1e-4  # and leaves the lamp side alone
    r, g, b = base[left].reshape(-1, 3).mean(0)
    assert r > g > b                                          # warm lamp tint
    rim = pi.rim_light(c, a, (-1.0, 0.0), (1.0, 0.9, 0.8), 0.3)
    xs = np.nonzero(a[120] > 0.5)[0]
    assert rim[120, xs[0]].mean() > rim[120, xs[-1]].mean() + 0.05  # the rim is on the edge facing the light


def test_frame_grain_is_one_zero_mean_noise_over_the_whole_frame():
    img = np.full((200, 300, 3), 0.25, F32)
    g1 = pi.frame_grain(img, 0.012, np.random.default_rng(1))
    g2 = pi.frame_grain(img, 0.012, np.random.default_rng(1))
    assert np.array_equal(g1, g2)
    d = (g1 - img)[..., 0]
    assert abs(float(d.mean())) < 1e-3 and 0.004 < float(d.std()) < 0.02
    assert np.allclose(g1[..., 0] - img[..., 0], g1[..., 2] - img[..., 2], atol=1e-6)  # luminance grain
    assert np.array_equal(pi.frame_grain(img, 0.0, np.random.default_rng(1)), img)


def test_occlusion_low_on_the_body_never_a_head_aura():
    h, w = 1080, 1920
    a = np.zeros((h, w), F32)
    yy, xx = np.mgrid[0:h, 0:w]
    a[((xx - 960) / 150) ** 2 + ((yy - 300) / 180) ** 2 < 1] = 1      # head
    a[(yy > 560) & (np.abs(xx - 960) < 420)] = 1                        # shoulders + torso
    loss = pi.occlusion(a, 0.3, 0.05, 0.05, (-0.6, -0.4))
    assert loss[a > 0.5].max() == 0                                     # never on him
    assert loss[300, 960 + 200] < 0.01                                  # beside the head: nothing
    assert loss[900, 960 + 460] > 0.03                                  # beside the torso: a soft darkening
    assert loss[900, 60] < loss[900, 960 + 460] * 0.3                   # fading with distance


def test_breathe_is_tiny_and_slow():
    bg = np.random.default_rng(0).random((90, 160, 3)).astype(F32)
    assert np.array_equal(pi.breathe(bg, 3.0, 0.0), bg)
    a, b = pi.breathe(bg, 0.0, 0.004, 26), pi.breathe(bg, 13.0, 0.004, 26)
    assert a.shape == bg.shape and 0 < np.abs(a - b).mean() < 0.1


# ------------------------------------------------------------------------------------------- edges on a dark set
def _white_wall_scene(h=180, w=320):
    """A navy-sweater / dark-hair person on a white wall with a matte whose soft tail spills 3 px onto the wall."""
    gt = _person(h, w)
    wall = np.full((h, w, 3), 0.9, F32)
    person = np.zeros((h, w, 3), F32) + np.array([0.08, 0.1, 0.22], F32)
    a_true = mt.gauss(gt, 0.6)
    frame = person * a_true[..., None] + wall * (1 - a_true[..., None])
    a_est = np.clip(mt.gauss(mt.grey_dilate(gt, 3), 1.5), 0, 1)        # too wide: the tail is on plain wall
    return frame, wall, person, a_est


def test_white_wall_residue_on_dark_set_is_below_one_percent():
    frame, wall, person, a = _white_wall_scene()
    bg = np.full(frame.shape, 0.05, F32)
    # without the integration: the soft tail carries the white wall onto the dark set
    naive = frame * a[..., None] + bg * (1 - a[..., None])
    r0 = pi.rim_residue(naive, a, pi.inner_colour(naive, a), bg)
    assert r0 > 0.01
    lk = pc.Look("dark-studio")
    lk.grain = 0
    lk.strength = lk.rim = lk.falloff = 0.0  # the metric is about wall light: the intended relight / rim are not residue
    fg = mt.unmix_edges(frame, a, wall, 1.0)
    p, pa = pc.grade_person(fg, a, wall, lk, pc.Grader(), np.random.default_rng(0), raw=frame)
    out = p + bg * (1 - pa[..., None])
    r1 = pi.rim_residue(out, a, pi.inner_colour(out, a), bg)  # vs the graded person's own colour
    assert r1 < 0.01, (r0, r1)


def test_wall_choke_keeps_hair_over_the_wall():
    h, w = 60, 80
    wall = np.full((h, w, 3), 0.9, F32)
    frame = wall.copy()
    a = np.zeros((h, w), F32)
    a[:, 40:] = 1
    a[:, 34:40] = 0.3                      # soft tail
    frame[:, 36:38] = 0.35                 # …two columns of it are real hair strands over the wall
    out = pi.wall_choke(a, frame, None)
    assert out[:, 34:36].max() < 0.05      # tail on plain wall → gone
    assert out[:, 36:38].min() > 0.25      # hair strands keep their alpha
    assert np.array_equal(out[:, 42:], a[:, 42:])


def test_edge_extend_fixes_dark_hair_clip_and_keeps_a_white_shirt_white():
    h, w = 60, 80
    a = np.zeros((h, w), F32); a[:, 40:] = 1; a[:, 37:40] = 0.45
    hair = np.array([0.10, 0.08, 0.07], F32)
    c = np.zeros((h, w, 3), F32) + hair
    c[:, 37:40] = 0.0                      # the un-mix clipped to black: a dark line on dark hair
    out = pi.edge_extend(c, a, 1.0)
    assert out[:, 37:40].min() > 0.05 and np.abs(out[:, 37:40] - hair).max() < 0.03
    shirt = np.full((h, w, 3), 0.95, F32)
    assert mt.luma(pi.edge_extend(shirt, a, 1.0)[:, 37:40]).min() > 0.9


def test_export_frame_dark_studio_end_to_end():
    h, w = 180, 320
    frame, wall, person, a = _white_wall_scene(h, w)
    rend = pc.Renderer({}, {"autoFrame": True}, wall, None, None, (w, h), 30.0, "hq")
    st = ps.apply_spec(ps.initial_state({}), {"look": "dark-studio"})
    img = None
    for i in range(4):
        img = rend.frame(frame, st, None, i / 30)
    assert img.shape == (1080, 1920, 3) and np.isfinite(img).all()
    plate = rend.bgs.set_layers("dark-studio")["bg"]
    corner = (slice(0, 120), slice(0, 200))
    assert abs(float(img[corner].mean()) - float(plate[corner].mean() * 0.9)) < 0.05  # the room is the plate (vignetted)
    d = (img - plate)[900:1000, 1700:1900, 0]
    assert d.std() > 0.002  # one grain over the whole frame (the plate's own grain is static)
