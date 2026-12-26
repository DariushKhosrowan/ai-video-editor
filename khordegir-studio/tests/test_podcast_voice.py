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
    assert c["strength"] == 0.64 and not c["declip"] and not c["expander"] and not c["leveler"] and c["highpass"] == 80
    assert c["low_shelf"] == 0 and c["harsh_cut"] == 0 and c["deess"] < p["deess"] and c["ratio"] < p["ratio"]
    assert c["afftdn_nr"] == 0  # ML on: no FFT denoiser


def test_plan_presets_strength_and_loudness():
    light, mx = ve.plan(NOISY, "light"), ve.plan(NOISY, "max")
    assert light["strength"] == 0.97 and not light["expander"] and not light["leveler"] and light["ratio"] < mx["ratio"]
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
    assert p["declip"] and one.startswith(("acrossover=split=8000:order=4th[vlo][vhi];[vhi]apad=pad_len=1200,afftdn=nr=%g:nf=-60:tn=1,"
                                          "atrim=start_sample=1200,asetpts=N/SR/TB[vh2];") % p["declip_hf_nr"])
    assert "acrossover" not in ve.dsp_filter(ve.plan(CLEAN))
    meas = {"input_i": "-21.3", "input_tp": "-2.0", "input_lra": "7.1", "input_thresh": "-31.5", "target_offset": "0.2"}
    two = ve.dsp_filter(p, meas)
    assert "measured_I=-21.3:measured_TP=-2.0:measured_LRA=7.1:measured_thresh=-31.5:offset=0.2:linear=true" in two
    assert two.endswith("aresample=192000,alimiter=limit=-1.3dB:attack=3:release=60:level=disabled:latency=1,aresample=48000")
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
    assert d == {"preset": "podcast", "strength": None, "lufs": -16.0, "backend": "auto", "true_peak": -1.0, "controls": {}}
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
    assert voice_ml.choose("auto", ["isolator"]) == "isolator" and "deepfilter" not in voice_ml.BACKENDS  # DFN3 removed in v2
    assert voice_ml.choose("isolator", ["isolator"]) == "isolator"
    with pytest.raises(RuntimeError):
        voice_ml.choose("auto", [])
    with pytest.raises(RuntimeError):
        voice_ml.choose("isolator", ["mossformer2"])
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
    def fake(src, dst, backend, device, strength, restore, ml=None, **kw):
        seen["strength"], seen["mix"] = strength, kw.get("mix")  # the worker blends: AI output (silence) · mix + input · (1-mix)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-af", f"volume={1 - kw['mix']:g}", "-c:a", "pcm_f32le", str(dst)], check=True)
        return {"ok": True, "backend": "mossformer2", "license": "ClearerVoice MossFormer2_SE_48K (Apache-2.0)", "device": "cpu", "seconds": 0.1, "audio_seconds": 6}
    monkeypatch.setattr(ve, "run_ml", fake)
    rep = ve.enhance(_voice_wav(tmp_path / "v.wav", noise_db=-50), tmp_path / "o.wav", strength=0.5)
    assert seen["strength"] == 0.5 and seen["mix"] == 0.5 and rep["ml"]["backend"] == "mossformer2" and rep["fallback"] is None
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
    # resumable tools run as a job-panel chain (Resume / Retry step / Start over): same command line
    app.jobs.start_chain = lambda steps, cwd, *a, **k: started.append(steps[0]["args"]) or "job"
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
    app.save_prefs({"voicePreset": "podcast", "voiceDenoise": 70, "voiceWarmth": -2, "voiceTruePeak": -2, "voiceDeess": "auto"})
    app.run_tool("voice", "t.webm")  # v2: every stage the user moved off Auto reaches the CLI, Auto stages stay out
    a = started[-1]
    assert a[a.index("--denoise") + 1] == "70" and a[a.index("--warmth") + 1] == "-2" and a[a.index("--true-peak") + 1] == "-2"
    assert "--deess" not in a and "--strength" not in a
    app.run_tool("voice_preview", "t.webm")
    assert started[-1][2:4] == ["--preview", "15"]
    (app.recorder.folder / "t-voice.webm").write_bytes(b"x")
    names = {r["name"]: r for r in app.recordings()}
    assert "t-voice.webm" not in names and names["t.webm"]["voice"] and not names["t.webm"]["ab"]


# ------------------------------------------------------------------ v2: adjustable stages + Auto mode
def test_controls_override_auto_and_offsets_add_to_it():
    auto = ve.plan(NOISY, ml=False)
    m = ve.plan(NOISY, ml=False, controls={"denoise": 0, "warmth": 4, "presence": 3, "air": -2, "deess": 0, "compress": 0,
                                           "highpass": 150, "dereverb": 500, "breath": "auto", "aiMix": "x"})
    assert m["afftdn_nr"] == 0 and auto["afftdn_nr"] == 30  # denoise 0 → no FFT denoise at all
    assert m["low_shelf"] > auto["low_shelf"] and m["mud_cut"] > auto["mud_cut"]  # warmer: more body, shallower de-mud
    assert m["presence"] == pytest.approx(auto["presence"] + 3) and m["air"] == -2.0
    assert m["deess"] == 0 and m["harsh_cut"] == 0 and m["ratio"] == 1.0 and not m["leveler"]
    assert m["highpass"] == 150 and m["dereverb"] == 1.0 and m["controls"]["aiMix"] is None  # clamped / junk = Auto
    f = ve.dsp_filter(m)
    assert "highpass=f=150" in f and "deesser" not in f and "acompressor" not in f and "treble=g=-2:f=10000" in f
    assert ve.plan(NOISY, controls={"aiMix": 40})["strength"] == 0.4 and not ve.plan(NOISY, controls={"aiMix": 40})["strength_auto"]
    assert ve.plan(NOISY, strength=0.3, controls={"aiMix": 80})["strength"] == 0.8  # the v2 control wins over legacy strength
    assert ve.parse_control("warmth", "auto") == 0.0 and ve.parse_control("denoise", "auto") is None and ve.parse_control("presence", 99) == 6


def test_auto_mode_follows_the_analysis():
    base = dict(CLEAN, snr=40.0)
    noisier = ve.plan(dict(base, snr=25.0), ml=True)["auto"]["denoise"]
    assert noisier > ve.plan(base)["auto"]["denoise"]
    assert ve.plan(dict(base, rt60=0.6))["auto"]["dereverb"] > ve.plan(dict(base, rt60=0.2))["auto"]["dereverb"]
    assert ve.plan(dict(base, rt60=0.0))["auto"]["dereverb"] == 35  # echo not measurable → moderate default for a lav
    assert ve.plan(dict(base, lra=15.0))["auto"]["compress"] > ve.plan(dict(base, lra=4.0))["auto"]["compress"]
    bright = dict(base, tone=dict(CLEAN["tone"], sib=5.0, presence=3.0), tilt=4.0)
    assert ve.plan(bright)["auto"]["deess"] > ve.plan(base)["auto"]["deess"] and ve.plan(bright)["presence"] < ve.plan(base)["presence"]
    boomy = dict(base, tone=dict(CLEAN["tone"], low=4.0, mud=3.0))
    assert ve.plan(boomy)["highpass"] == 90 and ve.plan(boomy)["chest_cut"] < 0 and ve.plan(base)["chest_cut"] == 0
    # a very noisy take goes fully wet (the dry trace would bring the noise back); a cleaner one keeps a dry trace
    assert ve.plan(dict(base, snr=15.0))["strength"] == 1.0 and 0.3 <= ve.plan(dict(base, snr=50.0))["strength"] < 0.99
    # worker tools: WPE dereverb (more taps for echoey rooms) and gentle breath ducking only when installed
    w = ve.plan(dict(base, rt60=0.5), tools={"dereverb": True, "breath": True})
    assert w["wpe"] and w["wpe_taps"] == 20 and 0 < w["breath_db"] <= 4 and w["declick"] and "adeclick=" in ve.dsp_filter(w)
    n = ve.plan(dict(base, rt60=0.5))
    assert not n["wpe"] and n["breath_db"] == 0 and n["expander"] and n["expander_db"] > w["expander_db"]
    assert set(ve.plan(base)["auto"]) >= {"denoise", "aiMix", "dereverb", "highpass", "deess", "compress", "breath"}
    assert any("WPE dereverb" in x for x in ve.describe_plan(w))


def test_true_peak_and_loudness_targets():
    p = ve.plan(NOISY, true_peak=-2, target_lufs=-19)
    two = ve.dsp_filter(p, {"input_i": "-21", "input_tp": "-2", "input_lra": "7", "input_thresh": "-31", "target_offset": "0"})
    assert "loudnorm=I=-19:TP=-2.5" in two and "alimiter=limit=-2.3dB" in two
    assert ve.plan(NOISY, true_peak=-9)["true_peak"] == -3.0 and ve.plan(NOISY, true_peak="x")["true_peak"] == -1.0
    assert ve.LUFS_CHOICES == (-14.0, -16.0, -19.0, -23.0)


def test_prefs_controls_reach_the_cli():
    prefs = {"voice": True, "voicePreset": "light", "voiceDenoise": 70, "voiceWarmth": 2, "voiceAir": 0, "voiceAiMix": "auto",
             "voiceTruePeak": -2, "voiceLufs": -19}
    v = ve.from_prefs(prefs)
    assert v["controls"] == {"denoise": 70.0, "warmth": 2.0} and v["true_peak"] == -2.0 and v["lufs"] == -19.0
    a = ve.cli_args(v, "--voice")
    assert a == ["--voice", "light", "--voice-lufs", "-19", "--voice-true-peak", "-2", "--voice-denoise", "70", "--voice-warmth", "2"]
    f = cli.build_parser().parse_args(["finish", "t.webm"] + a)
    assert ve.controls_from_args(f, "voice-")["denoise"] == "70" and f.voice_true_peak == -2.0
    e = cli.build_parser().parse_args(["enhance-voice", "t.webm"] + ve.cli_args(v, "--preset"))
    assert ve.make(e.preset, e.strength, e.target_lufs, controls=ve.controls_from_args(e), true_peak=e.true_peak) == dict(v, strength=None)
    assert set(ve.PREFS_DEFAULTS) >= {c["pref"] for c in ve.CONTROLS.values()} and ve.PREFS_DEFAULTS["voiceWarmth"] == 0


def _np():
    return pytest.importorskip("numpy")


def test_breaths_are_ducked_and_vowels_untouched():
    np = _np()
    sr = 48000
    rng = np.random.default_rng(1)
    t = np.arange(int(sr * 0.3)) / sr
    vowel = 0.3 * np.sin(np.pi * t / 0.3) ** 2 * sum(np.sin(2 * np.pi * 140 * h * t) / h for h in range(1, 30))
    br = np.convolve(rng.standard_normal(int(sr * 0.4)), np.ones(4) / 4, "same")  # noisy, unvoiced
    br = br / np.std(br) * 0.3 * 10 ** (-24 / 20) * np.sin(np.pi * np.arange(len(br)) / len(br))
    gap = np.zeros(int(sr * 0.15))
    x = np.concatenate([vowel, gap, vowel, gap, br, gap, vowel, gap, vowel, gap, br, gap, vowel])
    x = (x + 3e-4 * rng.standard_normal(len(x))).astype("float32")
    y, n = voice_ml.reduce_breaths(x, 8.0)
    i0 = 2 * len(vowel) + 2 * len(gap)
    seg = slice(i0 + 2000, i0 + len(br) - 2000)
    assert n == 2
    assert 10 * np.log10(np.mean(y[seg] ** 2) / np.mean(x[seg] ** 2)) == pytest.approx(-8, abs=1.0)
    assert np.allclose(y[: len(vowel)], x[: len(vowel)], atol=1e-6)


def test_wpe_dereverb_reduces_the_room_tail():
    np = _np()
    pytest.importorskip("nara_wpe")
    sr = 48000
    rng = np.random.default_rng(2)
    t = np.arange(int(sr * 0.25)) / sr
    burst = np.sin(np.pi * t / 0.25) ** 2 * rng.standard_normal(len(t))
    gap = np.zeros(int(sr * 0.35))
    dry = np.concatenate([np.concatenate([burst * (0.8 + 0.4 * rng.random()), gap]) for _ in range(16)])
    ti = np.arange(int(sr * 0.6)) / sr
    ir = rng.standard_normal(len(ti)) * np.exp(-6.9 * ti / 0.5)
    ir[0] = 6.0
    wet = np.convolve(dry, ir)[: len(dry)]
    wet = (wet / np.max(np.abs(wet)) * 0.5).astype("float32")
    y = voice_ml.dereverb_wpe(wet, 1.0, taps=20)
    tails = np.concatenate([np.arange(k * (len(burst) + len(gap)) + len(burst) + 2400, (k + 1) * (len(burst) + len(gap))) for k in range(2, 16)])
    drop = 10 * np.log10(np.mean(y[tails] ** 2) / np.mean(wet[tails] ** 2))
    assert len(y) == len(wet) and drop < -2  # the late reverb between the bursts is pulled down
    half = voice_ml.dereverb_wpe(wet, 0.5, taps=20)
    assert np.allclose(half, 0.5 * wet + 0.5 * y, atol=1e-4)


@needs_ffmpeg
def test_afftdn_and_limiter_keep_the_audio_in_place(tmp_path):
    """v1 shifted the audio: afftdn by 25 ms, alimiter by 3 ms. v2's chain is sample-aligned with its input."""
    np = _np()
    src = _voice_wav(tmp_path / "v.wav", noise_db=-40)
    out = tmp_path / "o.wav"
    p = ve.plan(NOISY, ml=False, controls={"compress": 0})
    meas = {"input_i": "-21", "input_tp": "-2", "input_lra": "7", "input_thresh": "-31", "target_offset": "0"}
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-af", ve.dsp_filter(p, meas), "-c:a", "pcm_f32le", str(out)], check=True)
    def read(pth):
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(pth), "-f", "f32le", "-ac", "1", "-ar", "48000", "-"], capture_output=True, check=True)
        return np.frombuffer(r.stdout, dtype="float32")
    a, b = read(src), read(out)
    assert abs(len(a) - len(b)) <= 2
    n = 48000 * 2
    c = np.correlate(b[48000:48000 + n], a[48000 - 3000:48000 + n + 3000], "valid")
    assert abs(3000 - int(np.argmax(c))) <= 2


@needs_ffmpeg
def test_enhance_with_controls_and_true_peak(tmp_path, no_ml):
    rep = ve.enhance(_voice_wav(tmp_path / "v.wav", noise_db=-40), tmp_path / "o.wav", target_lufs=-19, true_peak=-2,
                     controls={"denoise": 60, "deess": 30, "warmth": 1.5})
    assert rep["plan"]["controls"]["denoise"] == 60 and rep["plan"]["true_peak"] == -2
    assert rep["after"]["lufs"] == pytest.approx(-19, abs=1.0) and rep["after"]["true_peak"] <= -1.9


# ------------------------------------------------------------------ v3: hum, sibilance/pop detectors, new stages
def _v3_bands(lv, hum=0.0, sib=-16.0, pop=0.0):
    """Per-frame band levels: the hum probes 'hum' dB over 40/70 Hz in the pauses; 5-10 kHz 'sib' dB over the mid band in
    speech (every 10th speech frame a burst +12 dB: the s/sh); 40 Hz 'pop' dB bursts on every 50th speech frame."""
    b = {n: [x - 6 for x in lv] for n in ve.BANDS}
    sp = [i for i, x in enumerate(lv) if x > -40]
    b["sib"] = [x - 6 + sib + (12 if i in sp[::10] else 0) for i, x in enumerate(lv)]
    b["h40"] = [x - 30 + (pop if i in sp[::50] else 0) for i, x in enumerate(lv)]
    b["h70"] = [x - 30 for x in lv]
    b["h50"] = [x - 30 + (hum if x < -40 else 0) for x in lv]
    b["h60"] = [x - 30 for x in lv]
    return b


def test_v3_hum_sibilance_and_pop_detectors():
    lv = _levels("n" * 20 + "s" * 80) * 4
    quiet = ve.summarize(lv, lv, _v3_bands(lv), {"lufs": -20.0})
    assert quiet["hum_hz"] == 0 and quiet["sib_peak"] < -3 and quiet["pop_db"] < 17
    loud = ve.summarize(lv, lv, _v3_bands(lv, hum=15.0, sib=-10.0, pop=25.0), {"lufs": -20.0})
    assert loud["hum_hz"] == 50 and loud["hum_db"] == pytest.approx(15, abs=0.5)
    assert loud["sib_peak"] >= 0 and loud["pop_db"] >= 20
    # Auto: split-band de-ess and de-plosive only on a take that needs them (v2 behaviour otherwise)
    calm, harsh = ve.plan(dict(CLEAN, **{k: quiet[k] for k in ("sib_peak", "pop_db")})), ve.plan(dict(CLEAN, **{k: loud[k] for k in ("sib_peak", "pop_db")}))
    assert calm["deess_dyn"] == 0 and calm["plosive"] == 0 and calm["auto"]["plosive"] == 0
    assert harsh["deess_dyn"] > 0 and harsh["plosive"] == pytest.approx(0.1)
    f = ve.dsp_filter(harsh)
    assert "dfrequency=6500" in f and "dfrequency=60" in f and "dfrequency=6500" not in ve.dsp_filter(calm)
    assert ve.plan(CLEAN, controls={"plosive": 50})["plosive"] == 0.5  # the slider still works on any take


def test_v3_hum_notches_after_the_ai():
    p = ve.plan(dict(CLEAN, hum_hz=60))
    assert p["hum_hz"] == 60 and p["hum_db"] == 20
    notches = ve.hum_filters(p)
    assert [n.split(":")[0] for n in notches] == ["equalizer=f=60", "equalizer=f=120"]
    assert "equalizer=f=60:" not in ve.extract_filter(p) and "equalizer=f=60:" in ve.dsp_filter(p)  # post-AI by default
    assert "equalizer=f=60:" in ve.extract_filter(dict(p, hum_stage="pre")) and "equalizer=f=60:" not in ve.dsp_filter(dict(p, hum_stage="pre"))
    assert ve.hum_filters(ve.plan(CLEAN)) == [] and ve.plan(CLEAN, controls={"hum": 50})["hum_hz"] == 50  # manual: 50 Hz
    assert ve.plan(dict(CLEAN, hum_hz=60), controls={"hum": 0})["hum_hz"] == 0


def test_v3_tube_and_expander_and_new_controls_everywhere():
    assert ve.tube_filters(ve.plan(CLEAN)) == []  # Auto: off on Podcast
    t = ve.tube_filters(ve.plan(CLEAN, controls={"tube": 40}))
    assert t[0].startswith("aeval=") and "highpass=f=20" in t[1]
    assert ve.plan(CLEAN, preset="max")["tube"] > 0
    n = dict(CLEAN, snr=20.0, noise_floor=-45.0, speech_level=-15.0, rt60=0.5)
    ml, dsp = ve.plan(n, ml=True), ve.plan(n, ml=False)
    assert ml["expander"] and ml["expander_db"] >= 2 + 2  # 2 dB deeper pauses after the AI
    for k in ("plosive", "hum", "repair", "level", "tube"):
        assert ve.CONTROLS[k]["pref"] in ve.PREFS_DEFAULTS and ve.PREFS_DEFAULTS[ve.CONTROLS[k]["pref"]] == "auto"
        a = cli.build_parser().parse_args(["enhance-voice", "x.wav", f"--{ve.CONTROLS[k]['flag']}", "30"])
        assert ve.controls_from_args(a)[k] in ("30", 30, 30.0)
    assert dsp["expander_db"] > 0


@needs_ffmpeg
def test_v3_lock_loudness_and_all_v3_stages_keep_sync(tmp_path):
    np = _np()
    src = _voice_wav(tmp_path / "v.wav", noise_db=-40)
    out = tmp_path / "o.wav"
    p = ve.plan(dict(NOISY, hum_hz=50, sib_peak=2.0, pop_db=22.0), ml=False, controls={"compress": 0, "tube": 30, "repair": 60})
    assert p["hum_hz"] and p["deess_dyn"] > 0 and p["plosive"] > 0 and p["tube"] > 0
    meas = {"input_i": "-21", "input_tp": "-2", "input_lra": "7", "input_thresh": "-31", "target_offset": "0"}
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-af", ve.dsp_filter(p, meas), "-c:a", "pcm_f32le", str(out)], check=True)
    res = ve.lock_loudness(out, -16.0, -1.0, tmp_path)
    m = ve.measure(out)
    assert m["lufs"] == pytest.approx(-16.0, abs=0.15) and m["true_peak"] <= -0.9 and res["lufs"] == m["lufs"]
    def read(pth):
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(pth), "-f", "f32le", "-ac", "1", "-ar", "48000", "-"], capture_output=True, check=True)
        return np.frombuffer(r.stdout, dtype="float32")
    a, b = read(src), read(out)
    assert abs(len(a) - len(b)) <= 2
    n = 48000 * 2
    c = np.correlate(b[48000:48000 + n], a[48000 - 3000:48000 + n + 3000], "valid")
    assert abs(3000 - int(np.argmax(c))) <= 2  # 0 ms: no v3 stage moves the audio


def test_depth_puts_the_low_end_back_without_boom():
    """v4 Depth: EQ only (low shelf 120 Hz + bell 200 Hz), Auto by how thin the take is, none on a boomy take."""
    thin = dict(CLEAN, tone=dict(CLEAN.get("tone") or {}, low=-4.0))
    boomy = dict(CLEAN, tone=dict(CLEAN.get("tone") or {}, low=5.0))
    p = ve.plan(thin, "podcast")
    assert p["depth"] > 0.4 and 2 <= p["depth_shelf"] <= 6 and p["depth_bell"] > 0
    assert p["low_shelf"] + p["depth_shelf"] <= 7.0 and p["mud_cut"] >= -3
    f = ve.dsp_filter(p)
    assert "bass=g=%g:f=120" % p["depth_shelf"] in f and "equalizer=f=200:t=q" in f
    assert "aeval" not in f and "rubberband" not in f and "asetrate" not in f  # no saturation, no pitch change
    assert ve.plan(boomy, "podcast")["depth"] == 0 and "f=120:w=0.6" not in ve.dsp_filter(ve.plan(boomy, "podcast"))
    assert ve.plan(thin, "light")["depth"] < p["depth"] < ve.plan(thin, "max")["depth"]
    assert ve.plan(thin, "podcast", controls={"depth": 0})["depth_shelf"] == 0
    assert ve.plan(thin, "podcast", controls={"depth": 100})["depth_shelf"] == 6.0
