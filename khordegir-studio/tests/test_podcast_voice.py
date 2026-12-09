"""Podcast voice (`khordegir enhance-voice`, `khordegir finish --voice`, Studio → Preferences → Voice).

Unit tests for the analysis maths, the decisions, the ffmpeg graphs and the CLI; ffmpeg tests run the whole chain
on a synthetic noisy "voice" with the DSP fallback (no ML models needed) and measure the result: loudness, true peak,
noise floor, the video stream copied bit-exact and A/V sync kept."""
import json
import math
import random
import shutil
import struct
import subprocess
import wave
from pathlib import Path

import pytest

from khordegir import cli
from khordegir import voice_enhance as ve
from khordegir import voice_ml

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
needs_ffmpeg = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg not installed")
needs_deck = pytest.mark.skipif(not (DECK / "video.yaml").is_file(), reason="deck not present")


# ------------------------------------------------------------------ synthetic material
def _voice_wav(path: Path, seconds: float = 6.0, noise_db: float = -42.0, sr: int = 48000, level: float = 0.25,
               clip_at: float = 0.0) -> Path:
    """Speech-like signal: 'syllables' of a 130 Hz voice (harmonics to ~8 kHz, a little 'sss' noise) with pauses,
    plus steady broadband noise at ``noise_db`` dBFS RMS. ``clip_at`` > 0 hard-clips the loud parts at that level."""
    rnd = random.Random(3)
    n = int(seconds * sr)
    noise_amp = 10 ** (noise_db / 20) * math.sqrt(3)  # uniform noise RMS = amp/sqrt(3)
    frames = bytearray()
    syll, gap = 0.28, 0.16
    for i in range(n):
        t = i / sr
        k = t % (syll + gap)
        env = math.sin(math.pi * k / syll) ** 2 if k < syll and t > 0.3 else 0.0
        v = 0.0
        if env:
            f0 = 130 * (1 + 0.05 * math.sin(2 * math.pi * 3 * t))
            v = sum(math.sin(2 * math.pi * f0 * h * t) / h for h in range(1, 40, 1) if f0 * h < 8000)
            v = level * env * (v / 3 + 0.15 * (rnd.random() * 2 - 1))
        x = v + noise_amp * (rnd.random() * 2 - 1)
        if clip_at:
            x = max(-clip_at, min(clip_at, x * 5))
        frames += struct.pack("<h", int(max(-1, min(1, x)) * 32767))
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(bytes(frames))
    return path


def _take_mp4(tmp: Path, audio: Path, offset: float = 0.0) -> Path:
    """A 'recorded take': H.264 picture + AAC voice (audio starting ``offset`` s after the picture)."""
    out = tmp / "take.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=30", "-itsoffset", str(offset), "-i", str(audio),
                    "-map", "0:v", "-map", "1:a", "-t", "6", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "160k", str(out)], check=True)
    return out


def _video_md5(path: Path) -> str:
    return subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:v:0", "-c", "copy", "-f", "md5", "-"],
                          capture_output=True, text=True, check=True).stdout.strip()


def _start(path: Path, kind: str) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", kind, "-show_entries", "stream=start_time", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True)
    return float(r.stdout.strip().splitlines()[0])


@pytest.fixture
def no_ml(monkeypatch):
    """Pretend no ML backend is installed anywhere (the fallback path)."""
    monkeypatch.setattr(ve, "find_ml", lambda refresh=False: {"python": None, "backends": []})


# ------------------------------------------------------------------ parsing + analysis maths
def test_parse_ebur128_summary_and_frame_levels():
    log = ("[Parsed_ebur128_0 @ 0x1] t: 1 TARGET:-23 LUFS M: -20.0 S:-120.7 I: -19.0 LUFS\n[Parsed_ebur128_0 @ 0x1] Summary:\n\n"
           "  Integrated loudness:\n    I:         -22.6 LUFS\n    Threshold: -33.0 LUFS\n\n  Loudness range:\n    LRA:        16.9 LU\n"
           "    Threshold: -43.2 LUFS\n    LRA low:   -33.4 LUFS\n    LRA high:  -16.5 LUFS\n\n  True peak:\n    Peak:        0.1 dBFS\n")
    assert ve.parse_ebur128(log) == {"lufs": -22.6, "lra": 16.9, "true_peak": 0.1}
    text = "frame:0 pts:0 pts_time:0\nlavfi.astats.Overall.RMS_level=-inf\nframe:1 pts:960 pts_time:0.02\nlavfi.astats.Overall.RMS_level=-31.5\n"
    assert ve.parse_frame_levels(text) == [-120.0, -31.5]


def _levels(pattern, noise=-60.0, speech=-20.0):
    return [speech if c == "s" else noise for c in pattern]


def test_summarize_noise_floor_snr_and_clipping():
    lv = _levels("n" * 40 + "s" * 60) * 5
    peaks = [x + 12 for x in lv]
    a = ve.summarize(lv, peaks, {}, {"lufs": -23.0, "lra": 6.0, "true_peak": -8.0})
    assert a["noise_floor"] == -60.0 and a["speech_level"] == -20.0 and a["snr"] == 40.0
    assert a["clip_pct"] == 0 and "noise: clean" in a["notes"][0]
    # flat tops at the ceiling (≥ 3 samples on the peak) in 10 of the 300 speech frames = clipped, even below 0 dBFS
    peaks2 = list(peaks); counts = [1.0] * len(peaks)
    sp = [i for i, x in enumerate(lv) if x > -30][:10]
    for i in sp:
        peaks2[i], counts[i] = -1.2, 9.0
    a2 = ve.summarize(lv, peaks2, {}, {"lufs": -23.0}, counts)
    assert a2["clip_pct"] == pytest.approx(100 * 10 / 300, abs=0.01) and any("clipping" in n for n in a2["notes"])
    # a limiter's ceiling (-1.2 dBFS, single peak samples) is not clipping
    assert ve.summarize(lv, peaks2, {}, {"lufs": -23.0}, [1.0] * len(peaks))["clip_pct"] == 0


def test_rt60_estimate_separates_dry_and_echoey_rooms():
    def env(decay_db_per_s):
        lv = []
        for _ in range(30):  # 30 words: 300 ms at -20 dB, then the room's decay down to the noise, then silence
            lv += [-20.0] * 15
            x = -20.0
            while x > -70:
                x -= decay_db_per_s * 0.02
                lv.append(max(-70.0, x))
            lv += [-70.0] * 10
        return lv
    dry = ve.estimate_rt60(env(600), -70)   # RT60 0.1 s
    wet = ve.estimate_rt60(env(100), -70)   # RT60 0.6 s
    assert 0.05 <= dry <= 0.2 and 0.45 <= wet <= 0.8 and wet > 3 * dry
    assert ve.estimate_rt60([-20.0] * 50, -70) == 0.0  # no word endings: not measurable


def test_tone_bands_relative_to_reference():
    lv = _levels("n" * 20 + "s" * 80) * 3
    bands = {n: [x - 6 for x in lv] for n in ve.BANDS}  # every band equal to the 600-2000 Hz band
    a = ve.summarize(lv, lv, bands, {"lufs": -20.0})
    assert a["tone"]["sib"] == pytest.approx(-ve.REFERENCE["sib"], abs=0.2)  # far brighter than a normal voice
    assert "harsh sibilance" in " ".join(a["notes"])


def test_best_window_picks_the_most_speech():
    lv = [-70.0] * 1000 + [-20.0] * 750 + [-70.0] * 500
    assert ve.best_window(lv, 15) == pytest.approx(1000 * ve.FRAME / ve.SR, abs=0.05)
    assert ve.best_window(lv[:100], 15) == 0.0


# ------------------------------------------------------------------ decisions
NOISY = {"snr": 20.0, "rt60": 0.5, "clip_pct": 1.0, "lufs": -26.0, "lra": 14.0, "noise_floor": -45.0, "rumble": 0.0,
         "tone": {"low": -6.0, "mud": 2.0, "presence": -5.0, "sib": 4.0, "air": -20.0}}
CLEAN = {"snr": 55.0, "rt60": 0.15, "clip_pct": 0.0, "lufs": -18.0, "lra": 4.0, "noise_floor": -75.0, "rumble": -30.0,
         "tone": {"low": 0.0, "mud": 0.0, "presence": 0.0, "sib": 0.0, "air": 0.0}}


def test_plan_is_smart_about_the_take():
    p = ve.plan(NOISY)
    assert p["strength"] == 1.0 and p["strength_auto"] and p["declip"] and p["expander"] and p["leveler"]
    assert p["highpass"] == 100 and p["low_shelf"] > 0 and p["harsh_cut"] < 0 and p["deess"] > 0.5 and p["pregain"] == 6.0
    c = ve.plan(CLEAN)
    assert c["strength"] == 0.6 and not c["declip"] and not c["expander"] and not c["leveler"] and c["highpass"] == 80
    assert c["low_shelf"] == 0 and c["harsh_cut"] == 0 and c["deess"] < p["deess"] and c["ratio"] < p["ratio"]
    assert c["afftdn_nr"] == 0  # ML on: no FFT denoiser


def test_plan_presets_strength_and_loudness():
    light, mx = ve.plan(NOISY, "light"), ve.plan(NOISY, "max")
    assert light["strength"] == 0.7 and not light["expander"] and not light["leveler"] and light["ratio"] < mx["ratio"]
    assert mx["restore"] and not ve.plan(NOISY, "max", ml=False)["restore"] and abs(mx["mud_cut"]) > abs(light["mud_cut"])
    assert ve.plan(NOISY, strength="0.4")["strength"] == 0.4 and not ve.plan(NOISY, strength=0.4)["strength_auto"]
    assert ve.plan(NOISY, strength=7)["strength"] == 1.0 and ve.plan(NOISY, strength="auto")["strength_auto"]
    assert ve.plan(NOISY, target_lufs=-14)["target_lufs"] == -14 and ve.plan(NOISY, target_lufs=-3)["target_lufs"] == -9
    dsp = ve.plan(NOISY, ml=False)
    assert 6 <= dsp["afftdn_nr"] <= 30 and dsp["afftdn_nf"] == -37.0 and not dsp["ml"]
    with pytest.raises(ValueError):
        ve.plan(NOISY, "loud")


# ------------------------------------------------------------------ ffmpeg graphs
def test_dsp_filter_two_pass_chain():
    p = ve.plan(NOISY)
    one = ve.dsp_filter(p)
    order = ["highpass=f=100", "volume=6dB", "bass=g=", "equalizer=f=300", "equalizer=f=4000", "equalizer=f=7500", "agate=",
             "deesser=", "dynaudnorm=", "acompressor=", "loudnorm=I=-16:TP=-1.5"]
    pos = [one.index(x) for x in order]
    assert pos == sorted(pos) and one.endswith("print_format=json") and "afftdn=nr=" not in one.split("amix")[-1]
    # NOISY clips → its streaks above 8 kHz are smoothed first (band split, adaptive afftdn on the top band only)
    assert p["declip"] and one.startswith("acrossover=split=8000:order=4th[vlo][vhi];[vhi]afftdn=nr=12:nf=-60:tn=1[vh2];")
    assert "acrossover" not in ve.dsp_filter(ve.plan(CLEAN))
    meas = {"input_i": "-21.3", "input_tp": "-2.0", "input_lra": "7.1", "input_thresh": "-31.5", "target_offset": "0.2"}
    two = ve.dsp_filter(p, meas)
    assert "measured_I=-21.3:measured_TP=-2.0:measured_LRA=7.1:measured_thresh=-31.5:offset=0.2:linear=true" in two
    assert two.endswith("aresample=48000,alimiter=limit=-1.2dB:attack=3:release=60:level=disabled")
    assert "afftdn=nr=" in ve.dsp_filter(ve.plan(NOISY, ml=False))
    assert ve.extract_filter(p).endswith("adeclip=window=55:overlap=75:arorder=8:threshold=10:hsize=1000")
    assert "adeclip" not in ve.extract_filter(ve.plan(CLEAN))
    assert ve.blend_filter(0.8) == "[0:a][1:a]amix=inputs=2:weights=0.2 0.8:normalize=0:duration=first[a]"
    log = 'blah\n[Parsed_loudnorm_9 @ 0x1]\n{\n\t"input_i" : "-21.30",\n\t"input_tp" : "-2.0",\n\t"target_offset" : "0.1"\n}\n'
    assert ve.parse_loudnorm_json(log)["input_i"] == "-21.30"


def test_output_names_and_codecs():
    assert ve.default_out(Path("/r/take.webm"), True) == Path("/r/take-voice.webm")
    assert ve.default_out(Path("/r/take.mov"), True) == Path("/r/take-voice.mov")
    assert ve.default_out(Path("/r/take.m4a"), False) == Path("/r/take-voice.wav")
    assert ve.audio_codec_args(Path("a.webm"))[1] == "libopus" and ve.audio_codec_args(Path("a.mp4"))[1] == "aac"
    assert ve.audio_codec_args(Path("a.wav")) == ["-c:a", "pcm_s24le"]


def test_prefs_and_cli_args():
    assert ve.from_prefs({"voice": False}) is None
    assert ve.from_prefs({}) is None  # studio-prefs.json without voice keys -> Podcast voice off for Finish (opt-in)
    d = ve.from_prefs({"voice": True})  # switched on -> smart podcast preset, auto strength, -16
    assert d == {"preset": "podcast", "strength": None, "lufs": -16.0, "backend": "auto"}
    assert ve.cli_args(d, "--voice") == ["--voice", "podcast", "--voice-lufs", "-16"]
    m = ve.settings_from_prefs({"voice": False, "voicePreset": "max", "voiceStrength": 0.55, "voiceLufs": -14})
    assert ve.cli_args(m, "--preset") == ["--preset", "max", "--target-lufs", "-14", "--strength", "0.55"]
    assert ve.make("nope", "x", "y")["preset"] == "podcast" and ve.make(lufs=-60)["lufs"] == -30
    assert ve.cli_args(None) == []


def test_cli_parser():
    a = cli.build_parser().parse_args(["enhance-voice", "take.mp4", "--preset", "light", "--strength", "0.5", "--target-lufs", "-14", "--preview"])
    assert (a.input, a.preset, a.strength, a.target_lufs, a.preview, a.backend) == ("take.mp4", "light", "0.5", -14.0, 15.0, "auto")
    assert cli.build_parser().parse_args(["enhance-voice", "x.wav", "--preview", "8"]).preview == 8.0
    f = cli.build_parser().parse_args(["finish", "t.webm", "--voice", "podcast", "--voice-lufs", "-14", "--logo", "default"])
    assert (f.voice, f.voice_lufs, f.voice_strength, f.voice_backend) == ("podcast", -14.0, "auto", "auto")
    assert cli.build_parser().parse_args(["finish", "t.webm"]).voice is None
    with pytest.raises(SystemExit):
        cli.build_parser().parse_args(["enhance-voice", "x.wav", "--preset", "loud"])


# ------------------------------------------------------------------ ML worker (pure parts)
def test_ml_backend_choice_and_licences():
    assert voice_ml.choose("auto", ["isolator", "mossformer2"]) == "mossformer2"
    assert voice_ml.choose("auto", ["isolator", "mossformer2"], isolator_fast=True) == "isolator"
    assert voice_ml.choose("auto", ["deepfilter"]) == "deepfilter"
    assert voice_ml.choose("isolator", ["isolator"]) == "isolator"
    with pytest.raises(RuntimeError):
        voice_ml.choose("auto", [])
    with pytest.raises(RuntimeError):
        voice_ml.choose("deepfilter", ["mossformer2"])
    assert all(("Apache" in v or "MIT" in v) for v in voice_ml.LICENSES.values())  # nothing non-commercial


def test_segmented_crossfade_is_seamless():
    np = pytest.importorskip("numpy")
    x = np.sin(np.arange(int(48000 * 7.3)) / 50.0).astype("float32")
    calls = []
    y = voice_ml.segmented(lambda p: calls.append(len(p)) or p * 0.5, x, 2.0, 0.5)
    assert len(calls) == 4 and np.allclose(y, x * 0.5, atol=1e-6)


def test_probe_without_torch_reports_no_backend(monkeypatch):
    monkeypatch.setattr(voice_ml, "_importable", lambda mod: False)
    p = voice_ml.probe()
    assert p["backends"] == [] and p["torch"] is None and not p["cuda"]


# ------------------------------------------------------------------ ffmpeg: the whole chain (DSP fallback)
@needs_ffmpeg
def test_analyze_real_audio(tmp_path):
    noisy = ve.analyze(_voice_wav(tmp_path / "n.wav", noise_db=-40))
    clean = ve.analyze(_voice_wav(tmp_path / "c.wav", noise_db=-75))
    assert noisy["snr"] < clean["snr"] - 20 and noisy["noise_floor"] == pytest.approx(-40, abs=4)
    assert noisy["duration"] == pytest.approx(6.0, abs=0.05) and noisy["lufs"] < -10
    clipped = ve.analyze(_voice_wav(tmp_path / "k.wav", noise_db=-60, clip_at=0.7))
    assert clipped["clip_pct"] > 1 and clean["clip_pct"] == 0


@needs_ffmpeg
def test_enhance_video_dsp_fallback_measures_and_keeps_picture_and_sync(tmp_path, no_ml):
    take = _take_mp4(tmp_path, _voice_wav(tmp_path / "v.wav", noise_db=-40), offset=0.25)
    log = []
    rep = ve.enhance(take, log=log.append)
    out = Path(rep["out"])
    assert out == tmp_path / "take-voice.mp4" and out.is_file() and rep["video_copied"]
    assert rep["fallback"] and "install-voice.sh" in rep["fallback"] and any("DSP only" in m for m in log)
    assert rep["plan"]["afftdn_nr"] > 0 and not rep["plan"]["ml"]
    after = rep["after"]
    assert after["lufs"] == pytest.approx(-16, abs=1.0) and after["true_peak"] <= -0.9
    # 12 dB louder overall, yet the pauses are no louder than before: the speech-to-noise ratio went up by > 10 dB
    assert after["noise_floor"] <= rep["analysis"]["noise_floor"] and after["snr"] >= rep["analysis"]["snr"] + 10
    assert _video_md5(out) == _video_md5(take)  # picture copied bit-exact, not re-encoded
    assert _start(out, "a") - _start(out, "v") == pytest.approx(_start(take, "a") - _start(take, "v"), abs=0.03)
    dur = lambda f: float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)],
                                         capture_output=True, text=True).stdout)
    assert dur(out) == pytest.approx(dur(take), abs=0.1)
    with pytest.raises(ValueError):
        ve.enhance(take, take)


@needs_ffmpeg
def test_enhance_audio_target_minus_14_and_ml_failure_falls_back(tmp_path, monkeypatch):
    monkeypatch.setattr(ve, "find_ml", lambda refresh=False: {"python": "/nope/python", "backends": ["mossformer2"]})
    def boom(*a, **k):
        raise RuntimeError("CUDA out of memory")
    monkeypatch.setattr(ve, "run_ml", boom)
    rep = ve.enhance(_voice_wav(tmp_path / "v.wav", noise_db=-50), tmp_path / "v.m4a", preset="light", target_lufs=-14)
    assert rep["fallback"].startswith("ML stage failed") and rep["after"]["lufs"] == pytest.approx(-14, abs=1.0)
    assert subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name", "-of", "csv=p=0", rep["out"]],
                          capture_output=True, text=True).stdout.strip() == "aac"


@needs_ffmpeg
def test_enhance_uses_the_ml_output_blended_by_strength(tmp_path, monkeypatch):
    """A fake ML stage that returns silence: at strength 0.5 the result is the original at -6 dB (blend works,
    alignment kept); the ML report is carried into the result."""
    monkeypatch.setattr(ve, "find_ml", lambda refresh=False: {"python": "py", "backends": ["mossformer2"], "cuda": False})
    seen = {}
    def fake(src, dst, backend, device, strength, restore, ml=None):
        seen["strength"] = strength
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-af", "volume=0", "-c:a", "pcm_f32le", str(dst)], check=True)
        return {"ok": True, "backend": "mossformer2", "license": "ClearerVoice MossFormer2_SE_48K (Apache-2.0)", "device": "cpu", "seconds": 0.1, "audio_seconds": 6}
    monkeypatch.setattr(ve, "run_ml", fake)
    rep = ve.enhance(_voice_wav(tmp_path / "v.wav", noise_db=-50), tmp_path / "o.wav", strength=0.5)
    assert seen["strength"] == 0.5 and rep["ml"]["backend"] == "mossformer2" and rep["fallback"] is None
    assert rep["after"]["lufs"] == pytest.approx(-16, abs=1.0)


@needs_ffmpeg
def test_preview_writes_ab_files(tmp_path, no_ml):
    take = _take_mp4(tmp_path, _voice_wav(tmp_path / "v.wav", noise_db=-40))
    rep = ve.preview(take, tmp_path / "ab", seconds=3)
    pv = rep["preview"]
    for k in ("before", "after", "ab", "png"):
        assert Path(pv[k]).is_file() and Path(pv[k]).stat().st_size > 1000, k
    assert Path(pv["png"]).read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert rep["after"]["lufs"] == pytest.approx(-16, abs=1.5) and not rep["video_copied"]


@needs_ffmpeg
def test_finish_with_voice_replaces_the_sound(tmp_path, no_ml):
    from khordegir.finish import finish
    take = _take_mp4(tmp_path, _voice_wav(tmp_path / "v.wav", noise_db=-40))
    res = finish(str(take), out=str(tmp_path / "final.mp4"), voice=ve.make("podcast", None, -16))
    assert res["voice"]["after"]["lufs"] == pytest.approx(-16, abs=1.0)
    final = ve.measure(res["out"])
    assert final["lufs"] == pytest.approx(-16, abs=1.0) and final["snr"] >= res["voice"]["analysis"]["snr"] + 10
    plain = ve.measure(finish(str(take), out=str(tmp_path / "plain.mp4"))["out"])
    assert plain["lufs"] < -18  # without --voice the take keeps its own level


@needs_ffmpeg
def test_cli_enhance_voice_end_to_end(tmp_path, no_ml, capsys):
    wav = _voice_wav(tmp_path / "v.wav", noise_db=-45)
    assert cli.main(["enhance-voice", str(wav), "--analyze"]) == 0
    out = capsys.readouterr().out
    assert "Voice analysis" in out and "noise:" in out and "Plan:" in out
    assert cli.main(["enhance-voice", str(wav), "-o", str(tmp_path / "o.flac"), "--backend", "dsp", "--json"]) == 0
    rep = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert rep["out"].endswith("o.flac") and Path(rep["out"]).is_file()


# ------------------------------------------------------------------ studio server
@needs_deck
def test_studio_passes_voice_prefs_and_lists_takes(tmp_path):
    from khordegir.live import LiveApp
    proj = tmp_path / DECK.name
    shutil.copytree(DECK, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings"))
    app = LiveApp(proj)
    started = []
    app.jobs.start = lambda args, cwd: started.append(args) or "job"
    app.recorder.folder.mkdir(parents=True, exist_ok=True)
    (app.recorder.folder / "t.webm").write_bytes(b"x")
    app.run_tool("finish", "t.webm")
    assert "--voice" not in started[-1]  # off by default: Finish keeps the voice as recorded
    app.save_prefs({"voice": True})
    app.run_tool("finish", "t.webm")
    a = started[-1]
    assert a[a.index("--voice") + 1] == "podcast" and a[a.index("--voice-lufs") + 1] == "-16"  # switched on: defaults
    app.save_prefs({"voice": False, "voicePreset": "light", "voiceStrength": 0.4, "voiceLufs": -14})
    app.run_tool("finish", "t.webm")
    assert "--voice" not in started[-1]
    app.run_tool("voice", "t.webm")  # Enhance voice uses the settings even when Finish does not
    a = started[-1]
    assert a[:2] == ["enhance-voice", str(app.recorder.folder / "t.webm")] and a[a.index("--preset") + 1] == "light"
    assert a[a.index("--strength") + 1] == "0.4" and a[a.index("--target-lufs") + 1] == "-14"
    app.run_tool("voice_preview", "t.webm")
    assert started[-1][2:4] == ["--preview", "15"]
    (app.recorder.folder / "t-voice.webm").write_bytes(b"x")
    names = {r["name"]: r for r in app.recordings()}
    assert "t-voice.webm" not in names and names["t.webm"]["voice"] and not names["t.webm"]["ab"]
