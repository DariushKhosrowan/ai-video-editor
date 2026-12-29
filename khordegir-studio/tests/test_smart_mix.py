"""Smart mix (khordegir/smart_mix.py + music.smart_mix): speech activity, BS.1770 loudness, the gain curve's shape
(look-ahead, hold, no pumping on breaths), the spectral carve only while speech is active, the true-peak limiter, and
the final loudness / true peak of a synthetic voice + music mix (±0.5 LU of the target, ≤ -1 dBTP), deterministic."""
import json
import math
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

np = pytest.importorskip("numpy")

from khordegir import music as mu  # noqa: E402
from khordegir import smart_mix as sm  # noqa: E402
from khordegir import voice_enhance as ve  # noqa: E402

needs_ff = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg not installed")
FPS = sm.FPS


# ------------------------------------------------------------------ synthetic signals
def voice(sr, dur, talk=4.0, pause=1.5, breath=0.0, lead=0.0, amp=0.1, seed=1):
    """A voiced 'speaker': 130 Hz harmonics, syllable rhythm (4 Hz), talking ``talk`` s then silent ``pause`` s;
    ``breath`` > 0 cuts a breath of that length every 1.3 s inside the talk; ``lead`` s of silence first."""
    rng = np.random.default_rng(seed)
    t = np.arange(int(sr * dur)) / sr
    f = 130.0 * (1 + 0.05 * np.sin(2 * np.pi * 0.7 * t))
    ph = 2 * np.pi * np.cumsum(f) / sr
    x = sum((1.0 / k) * np.sin(k * ph) for k in range(1, 30) if k * 130 < sr * 0.45) + 0.05 * rng.standard_normal(len(t))
    syl = 0.55 + 0.45 * np.sin(2 * np.pi * 4 * t) ** 2
    tt = t - lead
    m = ((tt >= 0) & (np.mod(tt, talk + pause) < talk)).astype(float)
    if breath:
        m *= (np.mod(np.mod(tt, talk + pause), 1.3) > breath).astype(float)
    k = int(sr * 0.01)
    m = np.convolve(m, np.ones(k) / k, "same")
    return x * syl * m * amp


def music(sr, dur, busy=1.0, seed=2):
    """A bed: a chord, a 120 BPM noise hi-hat and (``busy``) a 2 kHz line right in the speech band."""
    rng = np.random.default_rng(seed)
    t = np.arange(int(sr * dur)) / sr
    x = sum(0.2 * np.sin(2 * np.pi * fr * t) for fr in (110, 165, 220, 330, 440))
    x = x + 0.3 * rng.standard_normal(len(t)) * np.exp(-np.mod(t, 0.5) * 20)
    x = x + busy * 0.15 * np.sin(2 * np.pi * 2000 * t) * (1 + 0.5 * np.sin(2 * np.pi * 0.3 * t))
    return x * 0.3


def stereo(x):
    return np.stack([x, x], axis=1)


def write_wav(path, x, sr=48000):
    x = np.clip(x, -1, 1)
    if x.ndim == 1:
        x = stereo(x)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((x * 32767).astype("<i2").tobytes())
    return path


def plan_for(v, m, **kw):
    return sm.plan(sm.analyze_array(stereo(v)), sm.analyze_array(stereo(m)), **kw)


# ------------------------------------------------------------------ analysis
def test_vad_finds_speech_and_its_pauses():
    v = voice(16000, 40)
    sp = sm.vad(sm.analyze_array(stereo(v)))
    t = np.arange(len(sp)) / FPS
    truth = np.mod(t, 5.5) < 4
    assert (sp == truth).mean() > 0.97
    # quiet room noise in the pauses (not digital silence) is not speech either
    noisy = v + 0.0005 * np.random.default_rng(3).standard_normal(len(v))
    sp2 = sm.vad(sm.analyze_array(stereo(noisy)))
    assert (sp2 == truth).mean() > 0.95
    assert not sm.vad(sm.analyze_array(stereo(np.zeros(16000 * 5)))).any()  # silence: no speech


def test_loudness_is_bs1770():
    sr = 16000
    t = np.arange(sr * 10) / sr
    sine = np.sin(2 * np.pi * 997 * t)  # BS.1770: a 0 dBFS 997 Hz sine in one channel reads -3.01 LUFS
    one = sm.analyze_array(sine.reshape(-1, 1), channels=1)
    assert abs(sm.integrated(one["pk"]) + 3.01) < 0.15
    two = sm.analyze_array(stereo(0.1 * sine))  # -20 dB in both channels: -3.01 - 20 + 3.01
    assert abs(sm.integrated(two["pk"]) + 20.0) < 0.15
    # gating: 10 s at -20 then 10 s of silence still reads -20 (silence is gated out); momentary / short-term windows
    gated = sm.analyze_array(stereo(np.concatenate([0.1 * sine, np.zeros_like(sine)])))
    assert abs(sm.integrated(gated["pk"]) + 20.0) < 0.2
    mom, st = sm.momentary(gated["pk"]), sm.short_term(gated["pk"])
    assert abs(mom[500] + 20) < 0.2 and abs(st[500] + 20) < 0.2 and mom[1500] < -60 and st[1500] < -60


@needs_ff
def test_loudness_matches_ffmpeg_ebur128(tmp_path):
    x = stereo(voice(48000, 20) + 0.3 * music(48000, 20, busy=0.5))
    f = write_wav(tmp_path / "x.wav", x)
    ff = ve.measure_loudness(f)["lufs"]
    an = sm.analyze_cmd(["ffmpeg", "-v", "error", "-i", str(f), "-af", "aresample=16000,aformat=sample_fmts=flt:channel_layouts=stereo",
                         "-f", "f32le", "-"])
    assert abs(sm.integrated(an["pk"]) - ff) < 0.3, (sm.integrated(an["pk"]), ff)


def test_music_busyness_tempo_and_voice_centroid():
    calm, busy = sm.analyze_array(stereo(music(16000, 30, busy=0.0))), sm.analyze_array(stereo(music(16000, 30, busy=1.5)))
    assert sm.busyness(busy) > sm.busyness(calm) + 0.2
    assert abs(sm.tempo(busy) - 120) < 3  # the 0.5 s hi-hat
    lv_c, lv_b = sm.levels(sm.busyness(calm), "balanced"), sm.levels(sm.busyness(busy), "balanced")
    assert 18 <= lv_c["under"] < lv_b["under"] <= 24  # busier music sits lower under speech
    assert 8 <= lv_c["pause"] <= 12 and lv_c["full"] < lv_c["pause"] < lv_c["under"]
    assert sm.levels(0.5, "subtle")["under"] == sm.levels(0.5, "balanced")["under"] + 3
    assert sm.levels(0.5, "forward")["under"] == sm.levels(0.5, "balanced")["under"] - 3
    info = sm.track_info(busy, 30.0)
    loop, xf = sm.loop_plan(dict(info, end=100.0), 100.0, 3.0)
    bar = 4 * 60 / info["bpm"]
    assert abs(((loop - xf) / bar) - round((loop - xf) / bar)) < 1e-6 and 1.0 <= xf <= 8.0  # whole bars + a bar crossfade


# ------------------------------------------------------------------ the gain curve
def test_gain_curve_look_ahead_hold_and_release():
    # 6 s intro, then 3 s talk / 3 s pause …
    v = voice(16000, 40, talk=3.0, pause=3.0, lead=6.0)
    pl = plan_for(v, music(16000, 40), target_lufs=-16)
    g, lv = pl["music_gain_db"], pl["report"]["levels"]
    sp = pl["speech"]
    on = int(np.flatnonzero(sp)[0])
    assert abs(on / FPS - 6.0) < 0.06
    plateau = g[on - 100]  # 1 s before the first word: the full intro bed
    under = np.median(g[on + 50:on + 250])
    assert plateau - under > lv["under"] - lv["full"] - 1.5  # intro full, then ducked by about full → under
    # the duck starts 150-300 ms before the first word and is (nearly) done when it is spoken
    start = int(np.flatnonzero(g[:on] > plateau - 0.5)[-1])
    assert 0.15 <= (on - start) / FPS <= 0.32, (on - start) / FPS
    assert g[on] - under < 1.5
    # after speech: held, then a smooth release (no step) toward the pause level
    end = on + int(np.flatnonzero(~sp[on:])[0])
    assert g[end + int(0.2 * FPS)] - under < 0.6  # hold
    assert g[end + int(2.5 * FPS)] - under > 5.0  # risen in the 3 s pause
    steps = np.abs(np.diff(g))
    assert steps.max() < 2.0  # dB per 10 ms: the fastest moment is the ~80 ms attack of an ~18 dB duck
    per_sample = sm._interp_frames(g, 0, 48000 * 10)  # rendered per sample: no zipper steps
    assert np.abs(np.diff(per_sample)).max() < 0.01


def test_breaths_and_commas_do_not_pump():
    v = voice(16000, 30, talk=8.0, pause=2.0, breath=0.4)  # a 0.4 s breath every 1.3 s while talking
    pl = plan_for(v, music(16000, 30))
    g = pl["music_gain_db"]
    span = g[int(0.6 * FPS):int(7.6 * FPS)]  # inside the first 8 s of talk
    assert span.max() - span.min() < 0.5, (span.max() - span.min())
    assert pl["report"]["duck_db"] >= 6


def test_carve_only_while_speech_is_active():
    v = voice(16000, 30, talk=3.0, pause=4.5, lead=5.0)
    pl = plan_for(v, music(16000, 30))
    c, sp = pl["carve_db"], pl["speech"]
    depth = pl["report"]["carve_db"]
    assert 2.0 <= depth <= 5.0 and 1000 <= pl["fc"] <= 4000
    assert np.all(c[:int(4.5 * FPS)] < 0.05)  # intro: no carve
    talk = np.flatnonzero(sp)
    assert np.median(c[talk]) > depth - 0.2
    gap = (~sp) & (np.convolve(sp, np.ones(301), "same") == 0)  # 1.5 s away from any speech
    assert gap.any() and c[gap].max() < 0.05


# ------------------------------------------------------------------ limiter
def test_true_peak_limiter_and_chunk_independence():
    rng = np.random.default_rng(5)
    x = stereo(np.concatenate([0.3 * rng.standard_normal(48000), np.zeros(4800)]))
    x[1000:1010] = 1.8  # +5 dB spikes
    x[30000] = -2.0
    lim = sm.Limiter(sm.CEILING)
    out = np.concatenate([lim.push(x[i:i + 7000]) for i in range(0, len(x), 7000)] + [lim.flush()])
    assert len(out) == len(x)
    assert sm.true_peak_db(out) <= 20 * math.log10(sm.CEILING) + 0.1
    lim2 = sm.Limiter(sm.CEILING)  # another chunking: the same samples
    out2 = np.concatenate([lim2.push(x[i:i + 13000]) for i in range(0, len(x), 13000)] + [lim2.flush()])
    assert np.array_equal(out, out2)
    quiet = stereo(0.05 * rng.standard_normal(20000))  # far under the ceiling: untouched
    lim3 = sm.Limiter()
    assert np.array_equal(np.concatenate([lim3.push(quiet), lim3.flush()]), quiet)


# ------------------------------------------------------------------ the whole mix (ffmpeg pipes)
def _media(tmp_path, dur=40.0, busy=1.0, voice_amp=0.1):
    vf = write_wav(tmp_path / "voice.wav", voice(48000, dur, lead=3.0, amp=voice_amp))
    mf = write_wav(tmp_path / "bed.wav", music(48000, 25, busy=busy))  # shorter than the video: it loops
    e = {"id": "synthetic", "title": "Synthetic bed", "path": str(mf), "dur": mu.duration(mf), "license": "", "source": "file"}
    return vf, e


@needs_ff
@pytest.mark.parametrize("target", [-14.0, -16.0])
def test_final_loudness_and_true_peak_on_target(tmp_path, target):
    vf, e = _media(tmp_path, voice_amp=0.3)
    spec = mu.make(e["path"], auto=True)
    spec["voice_lufs"] = target
    out = tmp_path / "mix.wav"
    post = ["-map", "0:a:0", "-af", "ebur128=peak=true:framelog=quiet", "-c:a", "pcm_s24le", "-ar", "48000", "-t", "40.000", str(out)]
    rep = mu.smart_mix(vf, spec, [dict(e)], 40.0, [], post)
    m = ve.measure_loudness(out)
    assert abs(m["lufs"] - target) <= 0.5, (m, rep)
    assert m["true_peak"] <= -1.0, m
    assert 17.5 <= rep["music_lu_under_voice"] <= 24.5 and rep["duck_db"] >= 6
    assert rep["line"].startswith("Smart mix: music ") and "LU under voice" in rep["line"] and "LUFS" in rep["line"]
    json.dumps(rep)  # the report is plain JSON


@needs_ff
def test_limiter_catches_peaky_speech(tmp_path):
    """Plosive-like spikes 14 dB over the speech: the limiter must work, the mix still lands on -14 LUFS ≤ -1 dBTP."""
    v = voice(48000, 30, lead=2.0, amp=0.12)
    t = np.arange(len(v)) / 48000
    for k in range(3, 29, 2):  # a 3 ms spike every 2 s
        i = int(k * 48000)
        v[i:i + 144] += 0.95 * np.hanning(144) * np.sign(np.sin(2 * np.pi * 400 * t[i:i + 144]))
    vf = write_wav(tmp_path / "voice.wav", v)
    mf = write_wav(tmp_path / "bed.wav", music(48000, 25))
    e = {"id": "synthetic", "title": "Synthetic bed", "path": str(mf), "dur": mu.duration(mf), "license": "", "source": "file"}
    spec = mu.make(e["path"], auto=True)
    spec["voice_lufs"] = -14.0
    out = tmp_path / "mix.wav"
    post = ["-map", "0:a:0", "-af", "ebur128=peak=true:framelog=quiet", "-c:a", "pcm_s24le", "-ar", "48000", "-t", "30.000", str(out)]
    rep = mu.smart_mix(vf, spec, [dict(e)], 30.0, [], post)
    m = ve.measure_loudness(out)
    assert rep["limiter_db"] < -1.0, rep  # it had to work
    assert abs(m["lufs"] + 14.0) <= 0.5 and m["true_peak"] <= -1.0, m


@needs_ff
def test_music_under_speech_vs_pauses_and_carve_in_the_render(tmp_path):
    """Render the processed music alone (music_only): quieter and with less 1-4 kHz under speech than in the pauses."""
    vf, e = _media(tmp_path, dur=40.0)
    out = tmp_path / "music.wav"
    spec = mu.make(e["path"], auto=True)
    post = ["-map", "0:a:0", "-c:a", "pcm_f32le", "-ar", "48000", "-t", "40.000", str(out)]
    rep = mu.smart_mix(vf, spec, [dict(e)], 40.0, [], post, music_only=True)
    fc = rep["carve_hz"]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(out), "-ac", "1", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).astype(np.float64)
    t = np.arange(len(x)) / 48000
    ph = np.mod(t - 3.0, 5.5)
    speech = (t > 8) & (t < 36) & (ph > 0.6) & (ph < 3.6)
    pause = (t > 8) & (t < 36) & (ph > 4.8) & (ph < 5.3)

    def band(sel):
        seg = x[sel]
        n = len(seg) // 4096 * 4096
        P = (np.abs(np.fft.rfft(seg[:n].reshape(-1, 4096) * np.hanning(4096), axis=1)) ** 2).mean(axis=0)
        f = np.fft.rfftfreq(4096, 1 / 48000)
        pres, low = P[(f > fc / 1.3) & (f < fc * 1.3)].sum(), P[(f > 80) & (f < 500)].sum()
        return 10 * math.log10(P.sum()), 10 * math.log10(pres / low)
    (ls, ts), (lp, tp) = band(speech), band(pause)
    assert lp - ls > 6, (ls, lp)          # ducked under the words
    assert tp - ts > 0.6 * rep["carve_db"], (ts, tp, rep["carve_db"])  # the carve's band dips only while speech is active


@needs_ff
def test_deterministic(tmp_path):
    vf, e = _media(tmp_path, dur=20.0)
    a, b = tmp_path / "a.wav", tmp_path / "b.wav"
    for out in (a, b):
        spec = mu.make(e["path"], auto=True)
        post = ["-map", "0:a:0", "-c:a", "pcm_s24le", "-ar", "48000", "-t", "20.000", "-fflags", "+bitexact", "-flags", "+bitexact", str(out)]
        mu.smart_mix(vf, spec, [dict(e)], 20.0, [], post + [])
    assert a.read_bytes() == b.read_bytes()


# ------------------------------------------------------------------ the spec: Auto by default, Manual kept
def test_auto_is_default_and_manual_settings_are_kept():
    assert mu.make("strain")["auto"] is True and mu.make("strain")["strength"] == "balanced"
    assert "auto" not in mu.make("strain", level=-20)  # an explicit level = Manual (as before)
    assert "auto" not in mu.make("sleep")              # the sleep bed stays constant
    assert mu.make("strain", level=-20, auto="auto")["auto"] is True
    assert mu.make("strain", auto="manual").get("auto") is None
    assert mu.make("strain", strength="music-forward")["strength"] == "forward"
    # prefs: new key wins; old prefs without it → Auto unless the level / duck were moved
    assert mu.from_prefs({"music": True})["auto"] is True
    assert "auto" not in mu.from_prefs({"music": True, "musicLevel": -20})
    assert "auto" not in mu.from_prefs({"music": True, "musicAuto": False})
    assert mu.from_prefs({"music": True, "musicLevel": -20, "musicAuto": True, "musicStrength": "subtle"})["strength"] == "subtle"
    a = mu.cli_args(mu.make("strain"), "--music")
    assert a[a.index("--music-mix") + 1] == "auto" and a[a.index("--music-strength") + 1] == "balanced"
    assert mu.cli_args(mu.make("strain", level=-20), "--music")[-2:] == ["--music-mix", "manual"]
    from khordegir import profiles as pf
    sleep = pf.prefs_from_profile(pf.load()["profiles"]["sleep-stories"])
    assert sleep["musicAuto"] is False and "auto" not in mu.from_prefs(sleep)


def test_cli_round_trip():
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--music")
    mu.add_cli_args(p, "music-")
    for spec in (mu.make("strain", strength="subtle"), mu.make("strain", level=-22, duck=6)):
        a = p.parse_args(mu.cli_args(spec, "--music"))
        back = mu.make(a.music, a.music_level, a.music_duck, a.music_fade_in, a.music_fade_out, auto=a.music_mix, strength=a.music_strength)
        assert back == spec
