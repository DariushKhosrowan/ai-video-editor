"""Lossless raw voice beside a Studio take (khordegir/raw_voice.py): WAV header / crash finalize, the Auto channel
choice (one-sided stereo interface, duplicated mono, real stereo), the alignment against the take's lossy audio (lead,
pauses, drift check) and the merge into the take as FLAC (picture copied, sample-accurate)."""
import json
import math
import shutil
import struct
import subprocess
from pathlib import Path

import pytest

from khordegir import raw_voice as rv

np = pytest.importorskip("numpy")
needs_ffmpeg = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg not installed")
SR = 48000


def _voice(n, rate=SR, seed=3):
    t = np.arange(n) / rate
    f0 = 120 + 15 * np.sin(2 * math.pi * 0.3 * t)
    ph = 2 * math.pi * np.cumsum(f0) / rate
    v = sum(a * np.sin(k * ph) for k, a in ((1, 1.0), (2, .6), (3, .4), (5, .2), (9, .1)))
    env = np.where((t % 0.47) < 0.3, np.sin(math.pi * (t % 0.47) / 0.3) ** 2, 0.0)
    rng = np.random.default_rng(seed)
    return 0.2 * v * env + 0.0005 * rng.standard_normal(n)


def _raw_wav(path, chans, rate=SR):
    """chans: list of float arrays → a 24-bit WAV exactly as the Studio page writes it (header first, then PCM)."""
    x = np.stack(chans, 1) if len(chans) > 1 else chans[0][:, None]
    i = np.clip(np.round(x * 8388607), -8388608, 8388607).astype("<i4")
    b = i.view(np.uint8).reshape(-1, 4)[:, :3].tobytes()
    path.write_bytes(rv.wav_header(rate, len(chans)) + b)
    return path


def _take(path, x, rate=SR, video=False):
    """A take as Chromium writes it: Opus in MP4 (stereo copy of the mic), optional picture."""
    raw = path.with_suffix(".f32")
    np.stack([x, x], 1).astype("<f4").tofile(raw)
    args = ["ffmpeg", "-v", "error", "-y"]
    if video:
        args += ["-f", "lavfi", "-i", f"testsrc2=s=320x180:r=30:d={len(x) / rate:.3f}"]
    args += ["-f", "f32le", "-ar", str(rate), "-ac", "2", "-i", str(raw)]
    if video:
        args += ["-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "ultrafast"]
    args += ["-c:a", "libopus", "-b:a", "192k", "-shortest", str(path)]
    subprocess.run(args, check=True)
    raw.unlink()
    return path


def _best_shift(got, src, at, reach=3):
    """(shift in samples where ``got`` matches ``src[at+shift:]`` best, lossless there: residual < -60 dB)."""
    m = min(len(got), len(src) - at - reach) - 2 * SR
    g = got[SR:SR + m]
    errs = {s: float(np.sqrt(np.mean((g - src[at + SR + s: at + SR + s + m]) ** 2))) for s in range(-reach, reach + 1)}
    s = min(errs, key=errs.get)
    return s, 20 * math.log10(errs[s] / float(np.sqrt(np.mean(g ** 2)))) < -60


def test_header_and_finalize_after_a_crash(tmp_path):
    p = tmp_path / "t.voice.wav"
    frames = np.zeros(4801)
    _raw_wav(p, [frames])
    with open(p, "ab") as f:
        f.write(b"\x01\x02")  # a half frame: the crash cut mid-sample
    h = rv.read_header(p)
    assert (h["channels"], h["rate"], h["bits"], h["data"]) == (1, SR, 24, 0), "written with 0 sizes while recording"
    info = rv.finalize(p)
    assert info["frames"] == 4801 and p.stat().st_size == 44 + 4801 * 3
    h = rv.read_header(p)
    assert h["data"] == 4801 * 3
    assert rv.finalize(p)["frames"] == 4801, "idempotent"
    if shutil.which("ffprobe"):
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,sample_rate,channels", "-of", "csv=p=0", str(p)],
                           capture_output=True, text=True)
        assert r.stdout.strip() == "pcm_s24le,48000,1"


def test_choose_channel_rules():
    assert rv.choose_channel([-20.0], 1.0) == "mono"
    assert rv.choose_channel([-20.0, -75.0], 0.0) == "left", "mic on input 1 of a stereo interface"
    assert rv.choose_channel([-70.0, -22.0], 0.0) == "right"
    assert rv.choose_channel([-20.0, -20.1], 0.999) == "left", "the same mono mic on both sides: one side, untouched"
    assert rv.choose_channel([-20.0, -24.0], 0.3) == "mix", "a real stereo pair"
    assert rv.choose_channel([-20.0, -75.0], 0.0, "right") == "right", "an explicit pick always wins"


def test_segments_from_pause_marks():
    assert rv.segments_of(48000 * 10, SR, []) == [(0.0, 10.0)]
    assert rv.segments_of(48000 * 10, SR, [48000 * 4, 0, 48000 * 99]) == [(0.0, 4.0), (4.0, 6.0)]


@needs_ffmpeg
def test_channel_choice_on_a_one_sided_stereo_wav(tmp_path):
    v = _voice(SR * 6)
    hiss = 0.0003 * np.random.default_rng(9).standard_normal(len(v))
    left = rv.channel_choice(_raw_wav(tmp_path / "l.voice.wav", [v, hiss]))
    assert left["channel"] == "left" and left["one_side"] == "left" and left["side_db"][0] - left["side_db"][1] > 30
    dup = rv.channel_choice(_raw_wav(tmp_path / "d.voice.wav", [v, v]))
    assert dup["channel"] == "left" and dup["corr"] > 0.99 and dup["one_side"] == ""
    mono = rv.channel_choice(_raw_wav(tmp_path / "m.voice.wav", [v]))
    assert mono["channel"] == "mono"


@needs_ffmpeg
@pytest.mark.parametrize("video", [False, True])
def test_process_merges_the_lossless_voice_sample_accurately(tmp_path, video):
    n = SR * 24
    v = _voice(n + SR)
    lead = 0.137  # the worklet started 137 ms before the recorder's first sample
    take = _take(tmp_path / "take.mp4", v[int(lead * SR): int(lead * SR) + n], video=video)
    hiss = 0.0003 * np.random.default_rng(2).standard_normal(len(v))
    _raw_wav(rv.wav_path(take), [v, hiss])  # one-sided stereo interface, untouched
    before = rv._take_audio_info(take)
    rep = rv.process(take, {"channel": "auto", "pauses": [], "lead": 0.1})  # the page guessed 100 ms
    assert rep["merged"], rep
    assert rep["channel"] == "left" and rep["one_side"] == "left"
    assert rep["offset_ms"] == pytest.approx(-lead * 1000, abs=0.2), "segment 0 starts 137 ms before the take"
    assert abs(rep["drift_ms"]) <= 0.2
    after = rv._take_audio_info(take)
    assert after["codec"] == "flac" and after["video"] == video
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels,bits_per_raw_sample",
                        "-of", "csv=p=0", str(take)], capture_output=True, text=True)
    assert r.stdout.strip().split(",")[:2] == ["1", "24"], "lossless 24-bit mono"
    assert abs(after["duration"] - before["duration"]) < 0.05
    # lossless and on the take's clock within two samples (42 µs; a video frame is 33 000 µs)
    got = rv._decode(take, 0, None, SR, "c0")
    assert _best_shift(got, v, int(lead * SR)) == (pytest.approx(0, abs=2), True)
    assert rv.wav_path(take).is_file(), "the untouched WAV stays beside the take"


@needs_ffmpeg
def test_process_with_a_pause_aligns_each_segment(tmp_path):
    v = _voice(SR * 30, seed=5)
    # the take: 0-12 s, (pause), 15-30 s of the voice; the raw WAV dropped the paused part too but resumed 9 ms late
    a, b = v[: SR * 12], v[SR * 15:]
    take = _take(tmp_path / "take.mp4", np.concatenate([a, b]))
    late = int(0.009 * SR)
    wav = _raw_wav(rv.wav_path(take), [np.concatenate([a, b[late:]])])
    rep = rv.process(take, {"channel": "auto", "pauses": [SR * 12]})
    assert rep["merged"] and rep["segments"] == 2, rep
    got = rv._decode(take, 0, None, SR, "c0")
    ref = np.concatenate([a, b])
    for t in (5.0, 20.0):  # both sides of the pause sit on the recorded clock (within two samples), losslessly
        i = int(t * SR)
        assert _best_shift(got[i:i + 3 * SR], ref, i) == (pytest.approx(0, abs=2), True), t
    assert wav.is_file()


@needs_ffmpeg
def test_process_refuses_an_unrelated_wav_and_leaves_the_take(tmp_path):
    take = _take(tmp_path / "take.mp4", _voice(SR * 10, seed=1))
    _raw_wav(rv.wav_path(take), [np.roll(_voice(SR * 10, seed=8), 12345) * np.random.default_rng(1).standard_normal(SR * 10)])
    size = take.stat().st_size
    rep = rv.process(take, {"channel": "auto"})
    assert not rep["merged"] and "no match" in rep["reason"]
    assert take.stat().st_size == size and rv._take_audio_info(take)["codec"] == "opus"


@needs_ffmpeg
def test_process_webm_and_missing(tmp_path):
    take = tmp_path / "take.webm"
    take.write_bytes(b"")
    assert rv.process(take, {})["reason"] == "no raw voice file"
    _raw_wav(rv.wav_path(take), [_voice(SR * 2)])
    rep = rv.process(take, {})
    assert not rep["merged"] and "webm" in rep["reason"] and rep["rate"] == SR


@needs_ffmpeg
def test_merge_takes_off_only_the_dc_offset(tmp_path):
    n = SR * 12
    v = _voice(n)
    take = _take(tmp_path / "take.mp4", v)  # Opus removes a DC offset by itself
    _raw_wav(rv.wav_path(take), [v + 0.01])  # the mic's ADC adds +0.01 (-40 dBFS) DC
    rep = rv.process(take, {"channel": "auto"})
    assert rep["merged"], rep
    got = rv._decode(take, 0, None, SR, "c0")
    assert abs(float(np.mean(got))) < 2e-4, "DC taken off in the take"
    assert _best_shift(got + 0.01, v + 0.01, 0) == (pytest.approx(0, abs=2), True), "nothing else changed"
    assert abs(rv.dc_offset(rv.wav_path(take), "c0") - 0.01) < 1e-4, "the WAV beside it is untouched"


@needs_ffmpeg
def test_export_reads_a_one_sided_stereo_take_from_its_voiced_channel(tmp_path):
    """A compressed take (or one from before the lossless voice) with the mic on one input: Normalize only and the
    Podcast voice chain read the voiced side, mono — not a stereo file with the voice in one ear."""
    from khordegir import voice_enhance as ve
    v = _voice(SR * 8)
    hiss = 0.0003 * np.random.default_rng(4).standard_normal(len(v))
    raw = tmp_path / "s.f32"
    np.stack([hiss, v], 1).astype("<f4").tofile(raw)
    take = tmp_path / "take.m4a"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(raw), "-c:a", "aac", "-b:a", "192k", str(take)], check=True)
    assert ve.voice_side(take) == "c1"
    mono = tmp_path / "m.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(raw), "-ac", "1", str(mono)], check=True)
    assert ve.voice_side(mono) == ""
    rep = ve.normalize_only(take, tmp_path / "out.wav", target_lufs=-16)
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=channels", "-of", "csv=p=0", rep["out"]], capture_output=True, text=True)
    assert r.stdout.strip() == "1" and rep["after"]["lufs"] == pytest.approx(-16, abs=0.3)
