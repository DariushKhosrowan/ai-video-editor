"""Normalize only (``khordegir finish --voice normalize``, ``enhance-voice --preset normalize``, Studio → Voice preset
*Normalize only* + the instant A/B ``POST /live/voice/normalize-preview``).

The promise is "the sound is not changed, only its level": one measured gain to the target loudness, and a true-peak
limiter only when that gain would put a peak over the ceiling (≤ -1.5 dBTP). The pure maths is tested on numbers; the
ffmpeg tests render synthetic takes and check the loudness, the true peak, that the output is a scaled copy of the
input sample for sample, that a video stream is copied bit-exact, and the preview endpoint (excerpt, cache, URLs)."""
import array
import json
import math
import random
import shutil
import struct
import subprocess
import threading
import time
import urllib.request
import wave
from pathlib import Path

import os

import pytest

from khordegir import cli
from khordegir import music as mu
from khordegir import voice_enhance as ve

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
needs_ffmpeg = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg not installed")
needs_deck = pytest.mark.skipif(not (DECK / "video.yaml").is_file(), reason="deck not present")
_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
needs_browser = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")


# ------------------------------------------------------------------ synthetic material
def _speech_wav(path: Path, seconds: float = 12.0, level: float = 0.1, sr: int = 48000, channels: int = 1,
                spikes: bool = False, quiet_head: float = 0.0) -> Path:
    """A quiet, speech-like take (a 130 Hz voice in syllables with pauses + a little room noise). ``spikes``: a few
    short shouts far above the speech (high crest factor → the gain alone would break the true-peak ceiling).
    ``quiet_head``: seconds of near-silence first (the preview must pick the speech after it)."""
    rnd = random.Random(7)
    n = int(seconds * sr)
    frames = bytearray()
    for i in range(n):
        t = i / sr
        k = t % 0.44
        env = math.sin(math.pi * k / 0.28) ** 2 if k < 0.28 and t >= quiet_head else 0.0
        v = 0.0
        if env:
            v = sum(math.sin(2 * math.pi * 130 * h * t) / h for h in range(1, 12)) / 3
        x = level * env * v + 0.0004 * (rnd.random() * 2 - 1)
        if spikes and t >= quiet_head and int(t * 1000) % 1500 == 0:  # a 1 ms click / plosive peak every 1.5 s
            x += 0.7 * math.sin(2 * math.pi * 900 * t)
        s = struct.pack("<h", int(max(-1.0, min(1.0, x)) * 32767))
        frames += s * channels
    with wave.open(str(path), "wb") as w:
        w.setnchannels(channels); w.setsampwidth(2); w.setframerate(sr); w.writeframes(bytes(frames))
    return path


def _samples(path: Path) -> array.array:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a:0", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    a = array.array("f")
    a.frombytes(raw)
    return a


def _filters(chain: str):
    return [f.split("=", 1)[0] for f in chain.split(",")]


# ------------------------------------------------------------------ the maths (pure)
def test_gain_is_target_minus_measured_and_no_limiter_when_peaks_fit():
    # the user's pre-flight: -38.5 LUFS, true peak -19.4 dBTP → +22.5 dB, peak -19.4 + 22.5 = 3.1 dBTP > -1.5 → limiter
    p = ve.normalize_plan({"lufs": -38.5, "true_peak": -19.4}, -16)
    assert p["gain_db"] == pytest.approx(22.5) and p["target_lufs"] == -16 and p["true_peak"] == -1.5
    assert p["limiter"] and p["limited_db"] == pytest.approx(4.6) and p["predicted_true_peak"] == -1.5
    # a well behaved take: peaks fit under the ceiling → gain only, nothing else
    q = ve.normalize_plan({"lufs": -30.0, "true_peak": -20.0}, -16)
    assert q["gain_db"] == pytest.approx(14.0) and not q["limiter"] and q["predicted_true_peak"] == pytest.approx(-6.0)
    # turning a too-loud take down never needs the limiter
    d = ve.normalize_plan({"lufs": -10.0, "true_peak": -0.2}, -16)
    assert d["gain_db"] == pytest.approx(-6.0) and not d["limiter"]
    # other targets (the -14 / -19 / -23 choices), clamped to the allowed range
    assert ve.normalize_plan({"lufs": -30, "true_peak": -25}, -14)["gain_db"] == pytest.approx(16.0)
    assert ve.normalize_plan({"lufs": -30, "true_peak": -25}, -99)["target_lufs"] == ve.LUFS_RANGE[0]


def test_true_peak_ceiling_is_never_above_minus_1_5():
    assert ve.norm_ceiling(-1.0) == -1.5 and ve.norm_ceiling(-0.5) == -1.5  # the Podcast default (-1) is tightened
    assert ve.norm_ceiling(-2.0) == -2.0 and ve.norm_ceiling(-3.0) == -3.0  # a stricter user ceiling wins
    assert ve.norm_ceiling("junk") == -1.5
    p = ve.normalize_plan({"lufs": -20, "true_peak": -3.0}, -16, true_peak=-1.0)  # -3 + 4 = +1 > -1.5
    assert p["true_peak"] == -1.5 and p["limiter"]
    edge = ve.normalize_plan({"lufs": -20, "true_peak": -5.5}, -16)  # lands exactly on the ceiling: no limiter
    assert edge["predicted_true_peak"] == pytest.approx(-1.5) and not edge["limiter"]


def test_silence_and_absurd_gains_are_left_alone():
    s = ve.normalize_plan({"lufs": -70.0, "true_peak": -70.0}, -16)
    assert s["silent"] and s["gain_db"] == 0 and not s["limiter"]
    c = ve.normalize_plan({"lufs": -65.0, "true_peak": -60.0}, -16)
    assert c["gain_db"] == ve.NORM_GAIN_MAX and c["gain_capped"]


def test_ffmpeg_chain_is_only_gain_and_true_peak_limiter():
    gain_only = ve.normalize_filter(ve.normalize_plan({"lufs": -30, "true_peak": -20}, -16), 48000)
    assert _filters(gain_only) == ["volume"] and "14.000dB" in gain_only
    limited = ve.normalize_filter(ve.normalize_plan({"lufs": -38.5, "true_peak": -19.4}, -16), 44100)
    assert _filters(limited) == ["volume", "aresample", "alimiter", "aresample"]
    # 4× oversampled true-peak limiting, back to the take's own rate, no make-up gain, sample-aligned, under the ceiling
    assert "aresample=176400" in limited and limited.endswith("aresample=44100")
    assert "level=disabled" in limited and "latency=1" in limited and "limit=-1.8dB" in limited
    for banned in ("equalizer", "highpass", "lowpass", "afftdn", "deesser", "acompressor", "loudnorm", "dynaudnorm",
                   "agate", "bass", "treble", "aformat", "pan", "adeclip", "adeclick"):
        assert banned not in limited and banned not in gain_only
    # an explicit trim gain (the loudness lock after the limiter) only changes the volume value
    assert _filters(ve.normalize_filter(ve.normalize_plan({"lufs": -38.5, "true_peak": -19.4}), 48000, 22.6))[0] == "volume"


def test_mode_reaches_prefs_cli_and_finish_without_any_stage():
    prefs = {"voice": True, "voicePreset": "normalize", "voiceLufs": -14, "voiceDenoise": 80, "voiceWarmth": 3, "voiceStrength": 0.5}
    v = ve.from_prefs(prefs)
    assert v["preset"] == "normalize" and v["lufs"] == -14 and v["controls"] == {} and v["strength"] is None
    args = ve.cli_args(v, "--voice")
    assert args == ["--voice", "normalize", "--voice-lufs", "-14"]
    assert ve.cli_args(ve.settings_from_prefs(prefs), "--preset")[:2] == ["--preset", "normalize"]
    assert ve.enhance_kwargs(v)["preset"] == "normalize"
    assert "normalize" in ve.MODES and ve.from_prefs(dict(prefs, voice=False)) is None
    p = cli.build_parser() if hasattr(cli, "build_parser") else None
    if p is not None:
        a = p.parse_args(["finish", "take.webm", "--voice", "normalize", "--voice-lufs", "-16"])
        assert a.voice == "normalize"
        assert p.parse_args(["enhance-voice", "x.wav", "--preset", "normalize"]).preset == "normalize"


def test_music_bed_follows_the_normalised_voice():
    spec = mu.make("dark-secret", level=-14, duck=9)
    base = mu.filter_graph(1, 60, spec, [120])
    assert "volume=-14.0dB" in base and "sidechaincompress=threshold=0.02:" in base  # -16 LUFS: unchanged graph
    louder = mu.filter_graph(1, 60, dict(spec, voice_lufs=-14), [120])
    assert "volume=-12.0dB" in louder and f"threshold={0.02 * 10 ** (2 / 20):.6g}:" in louder
    quieter = mu.filter_graph(1, 60, dict(spec, voice_lufs=-23), [120])
    assert "volume=-21.0dB" in quieter


# ------------------------------------------------------------------ ffmpeg: the real thing
@needs_ffmpeg
def test_normalize_only_is_a_scaled_copy_at_the_target(tmp_path, monkeypatch):
    monkeypatch.setattr(ve, "find_ml", lambda refresh=False: pytest.fail("Normalize only must not touch the AI stage"))
    src = _speech_wav(tmp_path / "quiet.wav", channels=2, sr=44100)
    rep = ve.enhance(src, tmp_path / "out.wav", preset="normalize", target_lufs=-16)  # the same entry point finish uses
    p = rep["plan"]
    assert p["preset"] == "normalize" and not p["limiter"] and p["gain_db"] > 15
    assert rep["after"]["lufs"] == pytest.approx(-16, abs=0.15) and rep["after"]["true_peak"] <= -1.5
    # nothing but gain: channels and sample rate kept, every sample = input × gain (24-bit output → tiny residual)
    info = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=channels,sample_rate", "-of", "csv=p=0", str(tmp_path / "out.wav")],
                          capture_output=True, text=True).stdout.strip()
    assert info == "44100,2"
    x, y = _samples(src), _samples(tmp_path / "out.wav")
    assert len(x) == len(y)
    g = 10 ** (p["applied_gain_db"] / 20)
    err = sum((b - a * g) ** 2 for a, b in zip(x, y))
    sig = sum(b * b for b in y)
    assert 10 * math.log10(err / sig) < -60  # residual ≥ 60 dB down: the sound is unchanged


@needs_ffmpeg
def test_peaky_take_gets_the_limiter_and_respects_the_ceiling(tmp_path):
    src = _speech_wav(tmp_path / "peaky.wav", spikes=True, level=0.3)
    m = ve.measure_loudness(src)
    rep = ve.normalize_only(src, tmp_path / "out.wav", target_lufs=-16, true_peak=-1.0)
    assert rep["plan"]["limiter"] and m["true_peak"] + rep["plan"]["gain_db"] > -1.5
    assert rep["after"]["true_peak"] <= -1.5 + 0.05
    assert rep["after"]["lufs"] == pytest.approx(-16, abs=0.15)
    # the limiter only touches the peaks: away from them (> 150 ms) the voice is the input × gain, sample-aligned
    xs, ys = _samples(src), _samples(tmp_path / "out.wav")
    assert len(xs) == len(ys)
    g = 10 ** (rep["plan"]["applied_gain_db"] / 20)
    sr, err, sig = 48000, 0.0, 0.0
    for i in range(0, len(xs), 7):
        if abs((i / sr + 0.75) % 1.5 - 0.75) > 0.15:  # spikes at every 1.5 s
            err += (ys[i] - xs[i] * g) ** 2
            sig += ys[i] ** 2
    assert 10 * math.log10(err / sig) < -50


@needs_ffmpeg
def test_video_stream_is_copied(tmp_path):
    wav = _speech_wav(tmp_path / "v.wav", seconds=4)
    take = tmp_path / "take.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=30", "-i", str(wav), "-map", "0:v",
                    "-map", "1:a", "-t", "4", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", str(take)], check=True)
    md5 = lambda f: subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-map", "0:v:0", "-c", "copy", "-f", "md5", "-"],  # noqa: E731
                                   capture_output=True, text=True, check=True).stdout.strip()
    rep = ve.normalize_only(take, tmp_path / "out.mp4")
    assert rep["video_copied"] and md5(take) == md5(tmp_path / "out.mp4")
    assert rep["after"]["lufs"] == pytest.approx(-16, abs=0.3) and rep["after"]["true_peak"] <= -1.3  # after AAC


@needs_ffmpeg
def test_preview_excerpt_uses_the_whole_take_gain(tmp_path):
    src = _speech_wav(tmp_path / "take.wav", seconds=40, quiet_head=14)
    scan = ve.scan_take(src, 10)
    assert scan["duration"] == pytest.approx(40, abs=0.1) and scan["speech_start"] >= 13
    r = ve.normalize_preview(src, tmp_path / "pv", seconds=10, scan=scan)
    assert r["start"] == scan["speech_start"] and r["seconds"] == 10
    assert r["plan"]["gain_db"] == pytest.approx(-16 - scan["lufs"], abs=0.01)  # the take's gain, not the excerpt's
    assert Path(r["original"]).is_file() and Path(r["normalized"]).is_file()
    assert r["after"]["lufs"] - r["before"]["lufs"] == pytest.approx(r["plan"]["gain_db"], abs=0.1)
    assert r["before"]["lufs"] == pytest.approx(ve.measure_loudness(src, r["start"], 10)["lufs"], abs=0.05)  # untouched original
    r2 = ve.normalize_preview(src, tmp_path / "pv", start=2.0, seconds=10, scan=scan)
    assert r2["start"] == 2.0
    late = ve.normalize_preview(src, tmp_path / "pv", start=35, seconds=10, scan=scan)  # kept; the excerpt gets shorter
    assert late["start"] == 35 and late["seconds"] == pytest.approx(5, abs=0.05)
    assert ve.normalize_preview(src, tmp_path / "pv", start=999, seconds=10, scan=scan)["start"] == pytest.approx(37, abs=0.1)


@needs_ffmpeg
def test_finish_normalize_with_music_and_cli(tmp_path, capsys, monkeypatch):
    """finish --voice normalize: the take's sound at the target, then the music laid under it with the bed and the
    ducking moved to the voice's loudness (voice_lufs reaches the mix only when it is not -16)."""
    from khordegir.finish import finish
    wav = _speech_wav(tmp_path / "v.wav", seconds=6)
    take = tmp_path / "take.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=30", "-i", str(wav), "-map", "0:v",
                    "-map", "1:a", "-t", "6", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", str(take)], check=True)
    seen = []
    real = mu.filter_graph
    monkeypatch.setattr(mu, "filter_graph", lambda n, dur, spec, durs: seen.append(dict(spec)) or real(n, dur, spec, durs))
    res = finish(str(take), out=str(tmp_path / "final.mp4"), voice=ve.make("normalize", None, -14),
                 music=mu.make("dark-secret", level=-14, duck=9))
    # (-14 makes this synthetic voice — every syllable as loud as the next — lean on the limiter on each syllable; real
    # speech has its peaks in a few plosives. The ±0.1 LU readout of ebur128 and that limiter → ±0.25 here)
    assert res["voice"]["plan"]["preset"] == "normalize" and res["voice"]["after"]["lufs"] == pytest.approx(-14, abs=0.25)
    assert seen and seen[-1]["voice_lufs"] == -14
    assert cli.main(["enhance-voice", str(wav), "--preset", "normalize", "--analyze"]) == 0
    out = capsys.readouterr().out
    assert "normalize only:" in out and "gain +" in out
    assert cli.main(["enhance-voice", str(wav), "--preset", "normalize", "-o", str(tmp_path / "n.wav"), "--json"]) == 0
    rep = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert rep["after"]["lufs"] == pytest.approx(-16, abs=0.15) and rep["after"]["true_peak"] <= -1.5
    # the CLI A/B (Recordings → A/B, Export → A/B preview) with Normalize only: untouched before vs normalized after
    assert cli.main(["enhance-voice", str(wav), "--preset", "normalize", "--preview", "4"]) == 0
    for suf in (".voice-before.wav", ".voice-after.wav", ".voice-ab.mp3", ".voice-ab.png"):
        assert (tmp_path / ("v" + suf)).is_file(), suf


# ------------------------------------------------------------------ the Studio endpoint
def _app(tmp_path):
    from khordegir.live import LiveApp
    proj = tmp_path / DECK.name
    shutil.copytree(DECK, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings"))
    app = LiveApp(proj)
    app.recorder.folder.mkdir(parents=True, exist_ok=True)
    return app


def _post(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}, method="POST")
    try:
        return json.loads(_NOPROXY.open(req, timeout=60).read())
    except urllib.error.HTTPError as e:
        return json.loads(e.read())


@needs_deck
@needs_ffmpeg
def test_preview_endpoint_renders_caches_and_serves(tmp_path):
    app = _app(tmp_path)
    folder = app.recorder.folder
    wav = _speech_wav(tmp_path / "s.wav", seconds=35, quiet_head=6)
    take = folder / "take-1.webm"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(wav), "-c:a", "libopus", "-b:a", "128k", str(take)], check=True)
    app.save_prefs({"voiceLufs": -16, "voiceTruePeak": -1})
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        w = _post(base + "/live/voice/normalize-preview", {"recording": "take-1.webm", "warm": True})  # the panel opened
        assert w["ok"] and w["warm"] and w["take"]["lufs"] < -30 and "normalized" not in w
        t0 = time.time()
        r = _post(base + "/live/voice/normalize-preview", {"recording": "take-1.webm", "start": "auto"})
        first = time.time() - t0
        assert r["ok"], r
        assert not r["cached"] and r["seconds"] == 25 and r["start"] >= 5
        assert r["plan"]["preset"] == "normalize" and r["plan"]["true_peak"] == -1.5 and r["plan"]["target_lufs"] == -16
        assert r["before"]["lufs"] < -30 and r["after"]["true_peak"] <= -1.45
        assert r["original"].startswith("/recordings/.voice-preview/") and r["normalized"].endswith(".norm.wav")
        for u in (r["original"], r["normalized"]):
            resp = _NOPROXY.open(base + u, timeout=10)
            data = resp.read()
            assert resp.headers["Content-Type"] in ("audio/wav", "audio/x-wav") and data[:4] == b"RIFF"
        assert first < 10  # the take was measured by the warm-up: only the 25 s excerpt is rendered (≈ 1 s)
        # the same settings again: straight from the cache
        r2 = _post(base + "/live/voice/normalize-preview", {"recording": "take-1.webm", "start": "auto"})
        assert r2["ok"] and r2["cached"] and r2["normalized"] == r["normalized"]
        # another target or start → a new excerpt (the take's loudness scan is reused)
        r3 = _post(base + "/live/voice/normalize-preview", {"recording": "take-1.webm", "start": 3, "seconds": 8, "lufs": -14})
        assert r3["ok"] and not r3["cached"] and r3["start"] == 3 and r3["seconds"] == 8
        assert r3["plan"]["gain_db"] == pytest.approx(r["plan"]["gain_db"] + 2, abs=0.01)
        assert len(list((folder / ".voice-preview").glob("scan-*.json"))) == 2  # one per excerpt length
        # the preview cache never shows up as a recording
        assert all(not x["name"].startswith(".") for x in app.recordings())
        # errors
        assert _post(base + "/live/voice/normalize-preview", {"recording": ""})["ok"] is False
        bad = _post(base + "/live/voice/normalize-preview", {"recording": "../../etc/passwd"})
        assert bad["ok"] is False and "not found" in bad["error"]
        (folder / "s1.session.json").write_text("{}")
        assert "session" in _post(base + "/live/voice/normalize-preview", {"recording": "s1.session.json"})["error"]
    finally:
        srv.shutdown()


@needs_deck
def test_export_with_normalize_only_passes_the_mode(tmp_path):
    app = _app(tmp_path)
    chains = []
    app.jobs.start_chain = lambda steps, cwd, extra=None: chains.append((steps, extra)) or "job1"
    (app.recorder.folder / "t.webm").write_bytes(b"x")
    app.export({"prefs": {"voice": True, "voicePreset": "normalize", "voiceLufs": -16, "music": False, "logo": False}, "recording": "t.webm"})
    fin = chains[-1][0][0]["args"]
    assert fin[fin.index("--voice") + 1] == "normalize" and fin[fin.index("--voice-lufs") + 1] == "-16"
    assert not any(a.startswith("--voice-") and a not in ("--voice-lufs",) for a in fin)


def test_ui_offers_normalize_only_and_the_instant_ab():
    ui = ROOT / "khordegir" / "live_ui"
    html = (ui / "studio.html").read_text(encoding="utf-8")
    js = (ui / "studio.js").read_text(encoding="utf-8")
    for sel in ("pVoicePreset", "exVoicePreset"):
        block = html[html.index(f'id="{sel}"'):]
        block = block[:block.index("</select>")]
        assert 'value="normalize"' in block, sel
    assert 'id="pVoiceNorm"' in html and 'id="exVoiceNorm"' in html and 'id="pVoiceNormHint"' in html
    assert "/live/voice/normalize-preview" in js and "Original" in js and "Normalized" in js


@needs_deck
@needs_ffmpeg
@needs_browser
def test_studio_normalize_preview_in_prefs_and_export(tmp_path):
    """Preferences → Voice → Normalize only: the stages hide, the preview plays Original / Normalized on one playhead
    and shows before/after LUFS + true peak; Export… → Podcast voice offers the same for the chosen take."""
    app = _app(tmp_path)
    wav = _speech_wav(tmp_path / "s.wav", seconds=30, quiet_head=4)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=320x180:r=30", "-i", str(wav), "-map", "0:v", "-map", "1:a",
                    "-t", "30", "-c:v", "libvpx", "-b:v", "50k", "-deadline", "realtime", "-c:a", "libopus", str(app.recorder.folder / "take-a.webm")], check=True)
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    errs = []
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=["--no-proxy-server", "--autoplay-policy=no-user-gesture-required"])
            pg = b.new_page(viewport={"width": 1400, "height": 1000})
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && window.studio.ready", timeout=30000)
            pg.evaluate("window.studio.act('prefs', { dataset: { tab: 'voice' } })")
            pg.wait_for_selector("#pVoicePreset")
            assert pg.is_hidden("#pVoiceNorm") and pg.is_visible("#pVoiceControls")
            pg.select_option("#pVoicePreset", "normalize")
            assert pg.is_visible("#pVoiceNorm") and pg.is_visible("#pVoiceNormHint") and pg.is_hidden("#pVoiceControls")
            pg.click("#pVoiceNorm .vn-run")
            pg.wait_for_selector("#pVoiceNorm .vn-res:not([hidden])", timeout=30000)
            meter = pg.inner_text("#pVoiceNorm .vn-meter")
            assert "LUFS" in meter and "dBTP" in meter and "Original" in meter and "Normalized" in meter and "gain +" in meter
            assert pg.get_attribute("#pVoiceNorm .vn-norm", "aria-pressed") == "true"
            # one playhead: both players run, only the chosen one is heard
            pg.click("#pVoiceNorm .vn-play")
            pg.wait_for_function("!document.querySelector('#pVoiceNorm .vn-a-norm').paused && document.querySelector('#pVoiceNorm .vn-a-norm').currentTime > 0.3", timeout=10000)
            pg.click("#pVoiceNorm .vn-orig")
            st = pg.evaluate("(() => { const o = document.querySelector('#pVoiceNorm .vn-a-orig'), n = document.querySelector('#pVoiceNorm .vn-a-norm'); return { om: o.muted, nm: n.muted, op: o.paused, d: Math.abs(o.currentTime - n.currentTime) }; })()")
            assert st["om"] is False and st["nm"] is True and st["op"] is False and st["d"] < 0.25
            pg.check("#pVoiceNorm .vn-match")
            vols = pg.evaluate("[document.querySelector('#pVoiceNorm .vn-a-orig').volume, document.querySelector('#pVoiceNorm .vn-a-norm').volume]")
            assert vols[0] == 1 and vols[1] < 0.2  # the louder (normalized) one turned down by the gain
            pg.screenshot(path=str(tmp_path / "prefs-normalize.png"))
            pg.click("#prefsSave")
            assert _until_prefs(app, "voicePreset", "normalize")
            # Export… → Podcast voice: the preset is shared, the preview is there for the chosen take
            pg.keyboard.press("Control+Shift+E")
            pg.wait_for_selector("#dlgExport[open]")
            assert pg.input_value("#exVoicePreset") == "normalize"
            pg.check("#exVoice")  # Podcast voice switched on: its section (with the preview) unfolds
            pg.wait_for_selector("#exVoiceNorm", state="visible")
            pg.fill("#exVoiceNorm .vn-start", "10")
            pg.click("#exVoiceNorm .vn-run")
            pg.wait_for_selector("#exVoiceNorm .vn-res:not([hidden])", timeout=30000)
            assert "0:10–0:30" in pg.inner_text("#exVoiceNorm .vn-meter")  # the chosen second, to the end of the take
            pg.locator("#exSecVoice").screenshot(path=str(tmp_path / "export-normalize.png"))
            pg.select_option("#exVoicePreset", "podcast")
            assert pg.is_hidden("#exVoiceNorm")
            b.close()
    finally:
        srv.shutdown()
    assert not errs, errs


def _until_prefs(app, key, val, timeout=10.0):
    end = time.time() + timeout
    while time.time() < end:
        if app.prefs().get(key) == val:
            return True
        time.sleep(0.1)
    return False
