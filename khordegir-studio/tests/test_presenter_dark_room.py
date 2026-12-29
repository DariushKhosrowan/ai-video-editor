"""Dark-room cutout (the phone lamp off): the numpy engine in khordegir/matting.py on synthetic dark-room footage with
exact ground truth — a charcoal wall, a bookshelf of dark books, a sofa back, a faint lamp glow, a monitor-lit
presenter in a black hoodie with dark hair, ISO noise and auto exposure / white balance drifting."""
import math

import numpy as np
import pytest

from khordegir import matting as mt
from khordegir.presenter_synth import DarkRoomSynth, Synth

N = 14


@pytest.fixture(scope="module")
def room():
    s = DarkRoomSynth()
    plate, pf = s.plate_frames()
    return s, plate, pf


def _run(m, s, n=N, seg=True, t0=0.0):
    out = []
    for i in range(n):
        f = s.frame(t0 + i / 30.0)
        out.append((m.alpha(f["image"], f["seg"] if seg else None), f))
    return out


def _bg_fp(a, f):
    bg = f["alpha"] < 0.01
    return float((a[bg] > 0.5).mean())


def test_old_white_wall_key_fails_in_the_dark_and_the_room_key_fixes_it(room):
    s, plate, pf = room
    old = mt.Matter(plate=plate)
    old.params.room = "wall"
    a_old, f = _run(old, s)[-1]
    m = mt.Matter(plate=plate, noise=mt.plate_noise(pf, plate))
    a, f2 = _run(m, s)[-1]
    assert m.mode == "dark"
    assert mt.iou(a_old, f["alpha"]) < 0.85                 # the white-wall key keeps a noisy halo of room
    assert mt.iou(a, f2["alpha"]) >= 0.975
    assert _bg_fp(a, f2) < 0.003                            # no room speckle survives
    assert mt.edge_mae(a, f2["alpha"]) < 0.6 * mt.edge_mae(a_old, f["alpha"])


def test_uncalibrated_dark_room_learns_the_room(room):
    s, _, _ = room
    m = mt.Matter()
    a, f = _run(m, s, n=18)[-1]
    assert m.mode == "dark" and getattr(m, "auto_plate", False)
    assert mt.iou(a, f["alpha"]) >= 0.96
    assert _bg_fp(a, f) < 0.01


def test_auto_mode_picks_dark_for_a_dark_room_and_wall_for_a_white_wall(room):
    s, plate, _ = room
    m = mt.Matter(plate=plate)
    m.alpha(s.frame(0)["image"])
    assert m.mode == "dark"
    w = Synth()
    m2 = mt.Matter(plate=w.plate())
    m2.alpha(w.frame(0)["image"])
    assert m2.mode == "wall"
    m3 = mt.Matter(plate=plate)
    m3.params.room = "wall"                                  # the user's choice wins over auto
    m3.alpha(s.frame(0)["image"])
    assert m3.mode == "wall"


def test_exposure_and_white_balance_drift_is_tracked(room):
    s, plate, pf = room
    m = mt.Matter(plate=plate, noise=mt.plate_noise(pf, plate))
    res = _run(m, s, n=10)
    t = 9 / 30.0
    want = s._cam(t) / s._cam(-math.pi / 1.6)                # the camera's gains now vs when the room was calibrated
    got = m._gains
    assert np.allclose(got, want, rtol=0.06), (got, want)
    assert m.lit_plate() is not None and m.lit_plate().shape == plate.shape


def test_plate_noise_and_the_noise_model_measure_the_sensor_noise(room):
    s, plate, pf = room
    sig = mt.plate_noise(pf, plate)
    y = mt.luma(s.wall * s._cam(-math.pi / 1.6))
    true = s.noise * (0.35 + np.sqrt(y)) * np.sqrt(1 + 0.36 / 3)   # luma σ of the synthetic sensor (luma + chroma parts)
    r = float(np.median(sig / true))
    assert 0.75 < r < 1.3, r
    est = mt.noise_model(pf[0])
    r2 = float(np.median(est / true))
    assert 0.5 < r2 < 1.6, r2


def test_temporal_denoise_cleans_the_still_room_and_follows_motion(room):
    s, plate, pf = room
    sig = mt.plate_noise(pf, plate)
    d = mt.TemporalDenoiser(0.8)
    for f in pf[:12]:
        out = d(f, sig)
    raw_sd = float(np.std(mt.luma(pf[12]) - mt.luma(plate)))
    dn_sd = float(np.std(mt.luma(out) - mt.luma(plate)))
    assert dn_sd < raw_sd / 1.8, (raw_sd, dn_sd)
    moved = pf[13].copy()
    moved[100:200, 200:300] = 0.6                              # something bright appears: it must not be averaged away
    out = d(moved, sig)
    assert float(out[150, 250].mean()) > 0.5


def test_still_subject_does_not_flicker_in_the_dark():
    s = DarkRoomSynth(motion=0.0)
    plate, pf = s.plate_frames()
    m = mt.Matter(plate=plate, noise=mt.plate_noise(pf, plate))
    res = _run(m, s, n=12)
    alphas = [a for a, _ in res[4:]]
    band = mt.edge_band(res[-1][1]["alpha"], 4)
    assert mt.flicker(alphas, band) < 0.012
    assert mt.flicker(alphas) < 0.002


def test_black_hoodie_on_the_black_sofa_is_kept_by_the_person_mask(room):
    s, plate, pf = room
    m = mt.Matter(plate=plate, noise=mt.plate_noise(pf, plate))
    a, f = _run(m, s)[-1]
    h, w = a.shape
    yy, xx = np.mgrid[0:h, 0:w]
    camo = (f["alpha"] > 0.99) & (yy > 0.8 * h) & (xx > 0.56 * w)   # the hoodie in front of the sofa back
    assert camo.sum() > 500
    assert mt.recall(a, camo) >= 0.97
    m2 = mt.Matter(plate=plate, noise=mt.plate_noise(pf, plate))
    a2, _ = _run(m2, s, seg=False)[-1]
    assert mt.recall(a2, camo) < mt.recall(a, camo)          # the key alone cannot see it — the mask is what saves it


def test_a_lamp_switched_on_after_calibration_is_learned_into_the_plate(room):
    s, plate, pf = room
    m = mt.Matter(plate=plate, noise=mt.plate_noise(pf, plate))
    h, w = plate.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    lamp = np.exp(-(((xx / w - 0.12) ** 2) / 0.01 + ((yy / h - 0.2) ** 2) / 0.02))[..., None] * np.array([0.10, 0.07, 0.04], np.float32)
    fps = []
    for i in range(40):
        f = s.frame(i / 30.0)
        img = np.clip(f["image"] + lamp * s._cam(i / 30.0), 0, 1)
        a = m.alpha(img, f["seg"])
        fps.append(_bg_fp(a, f))
    assert fps[-1] < 0.003
    core = lamp[..., 0] > 0.08                                # the plate itself now carries the lamp's light
    before = float(mt.luma(plate)[core].mean())
    assert float(mt.luma(m.plate)[core].mean()) > before + 0.025


def test_white_wall_footage_is_unchanged_in_auto_mode():
    s = Synth()
    plate = s.plate()
    m = mt.Matter(plate=plate)
    for f in s.frames(6):
        a = m.alpha(f["image"], f["seg"])
    assert m.mode == "wall"
    assert mt.iou(a, f["alpha"]) >= 0.95


def test_key_params_from_look_accepts_the_room_mode():
    k = mt.KeyParams.from_look({"key": {"room": "dark", "sensitivity": 1.4, "kLo": 2.0, "segTrust": 0.9}})
    assert k.room == "dark" and k.sensitivity == 1.4 and k.k_lo == 2.0 and k.seg_trust == 0.9
    assert mt.KeyParams().room == "auto"


def test_log_guide_spreads_the_shadows():
    y = np.array([[0.01, 0.02, 0.04, 0.5, 0.9]], np.float32)
    g = mt.log_guide(y)
    assert np.all(np.diff(g[0]) > 0)
    assert g[0, 2] - g[0, 0] > 0.1                           # 0.01 → 0.04 is a real edge for the guided filter
