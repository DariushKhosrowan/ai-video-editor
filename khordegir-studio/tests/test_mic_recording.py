"""Microphone recording in the Studio, end to end with a synthetic fake mic (Chromium --use-file-for-fake-audio-capture):
the lossless raw voice (<take>.voice.wav → FLAC in the take), a pause, Auto one-sided input detection and memory, the
Compressed format, a saved mic that is gone, and Preferences → Recording → 🎙 Microphone (Alt+M: live meter, coach,
5 s test, per-mic memory). Signals: tools/mic_audit.py (room noise, 50 Hz hum, DC, calm voice peaks ≈ -10 dBFS, loud
words ≈ -2 dBFS, 2 kHz clicks)."""
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
sys.path.insert(0, str(ROOT / "tools"))
np = pytest.importorskip("numpy")
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
needs_browser = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
needs_deck = pytest.mark.skipif(not (DECK / "video.yaml").is_file(), reason="deck not present")
needs_ffmpeg = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg not installed")
FAKE = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required", "--no-proxy-server"]


def _fake_wav(tmp, stereo=""):
    import mic_audit
    p = Path(tmp) / f"fake-{stereo or 'mono'}.wav"
    mic_audit.write_wav16(p, mic_audit.make_signal(stereo))
    return p


class Studio:
    def __init__(self, tmp, prefs, stereo=""):
        from khordegir.live import LiveApp
        self.proj = Path(tmp) / DECK.name
        shutil.copytree(DECK, self.proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings", "*.mp4", "*.webm"))
        self.app = LiveApp(self.proj)
        self.srv = self.app.make_server("127.0.0.1", 0)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.srv.server_address[1]}"
        self.wav = _fake_wav(tmp, stereo)
        self.prefs = dict({"countdown": 0, "cam": False, "source": "voice"}, **prefs)

    def __enter__(self):
        self.pw = sync_playwright().start()
        self.b = self.pw.chromium.launch(args=FAKE + [f"--use-file-for-fake-audio-capture={self.wav}"])
        ctx = self.b.new_context(viewport={"width": 1500, "height": 900}, permissions=["microphone", "camera"])
        self.pg = ctx.new_page()
        self.errors = []
        self.pg.on("pageerror", lambda e: self.errors.append(str(e)))
        self.pg.add_init_script("localStorage.setItem('khordegir_studio_prefs', JSON.stringify(%s))" % json.dumps(self.prefs))
        self.pg.goto(self.base + "/studio")
        self.pg.wait_for_function("window.studio && studio.ready && studio.beat === 1", timeout=30000)
        return self

    def record(self, seconds, pause_at=None):
        pg = self.pg
        saved = pg.evaluate("studio.saved || 0")
        pg.evaluate("studio.record()")
        pg.wait_for_function("window.studio.rec || studio.errors.length", timeout=20000)
        assert pg.evaluate("!!studio.rec"), pg.evaluate("studio.errors")
        if pause_at:
            time.sleep(pause_at); pg.evaluate("studio.rec.togglePause()"); time.sleep(1.0); pg.evaluate("studio.rec.togglePause()")
            time.sleep(max(0.5, seconds - pause_at))
        else:
            time.sleep(seconds)
        pg.evaluate("studio.record()")
        pg.wait_for_function(f"(window.studio.saved || 0) > {saved}", timeout=60000)
        take = pg.evaluate("studio.lastTake")
        side = json.loads(Path(take["sidecar"]).read_text())
        return Path(take["file"]), side, take

    def __exit__(self, *a):
        try:
            self.b.close(); self.pw.stop()
        finally:
            self.srv.shutdown()


def _audio(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=codec_name,channels,sample_rate,bits_per_raw_sample",
                        "-of", "json", str(path)], capture_output=True, text=True)
    return (json.loads(r.stdout or "{}").get("streams") or [{}])[0]


def _peak_db(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-map", "0:a:0", "-af", "astats=measure_overall=Peak_level:measure_perchannel=none", "-f", "null", "-"],
                       capture_output=True, text=True)
    import re
    return float(re.findall(r"Peak level dB:\s*(-?[\d.]+)", r.stderr)[-1])


@needs_browser
@needs_deck
@needs_ffmpeg
def test_voice_take_gets_the_lossless_raw_voice(tmp_path):
    with Studio(tmp_path, {}) as s:
        f, side, take = s.record(7)
        assert s.errors == [], s.errors
    rv = side["raw_voice"]
    assert rv["merged"] and rv["codec"] == "flac" and rv["bits"] == 24, json.dumps([rv, side["mic"], side["duration"]])
    assert side["mic"]["format"] == "lossless" and side["mic"]["raw"] is True and side["mic"]["processing"] == {"ec": False, "ns": False, "agc": False}
    a = _audio(f)
    assert a["codec_name"] == "flac" and a["channels"] == 1 and a["bits_per_raw_sample"] == "24"
    wav = f.with_name(f.stem + ".voice.wav")
    assert wav.is_file() and _audio(wav)["codec_name"] == "pcm_s24le"
    assert _peak_db(f) == pytest.approx(_peak_db(wav), abs=0.3), "the take's voice is the untouched mic level"
    assert take["rawVoice"]["merged"] is True


@needs_browser
@needs_deck
@needs_ffmpeg
def test_paused_take_aligns_both_segments(tmp_path):
    with Studio(tmp_path, {}) as s:
        f, side, _ = s.record(7, pause_at=3)
    rv = side["raw_voice"]
    assert len(side["pauses"]) == 1 and len(rv["pauses"]) == 1 and rv.get("segments") == 2, json.dumps(rv)
    assert rv["merged"], json.dumps(rv)


@needs_browser
@needs_deck
@needs_ffmpeg
def test_one_sided_input_is_detected_remembered_and_recorded_mono(tmp_path):
    with Studio(tmp_path, {}, stereo="left") as s:
        pg = s.pg
        pg.keyboard.press("Alt+m")
        pg.wait_for_selector("#micSetup", state="visible", timeout=5000)
        pg.click("#micListen")
        pg.wait_for_function("(JSON.parse(localStorage.getItem('khordegir_studio_prefs')).micSides || {})['Fake Default Audio Input'] === 'left'", timeout=20000)
        assert "LEFT input only" in pg.inner_text("#status")
        pg.keyboard.press("Escape")
        f, side, _ = s.record(6)
        assert s.errors == [], s.errors
    assert side["mic"]["side"] == "left" and side["raw_voice"]["channel"] == "left"
    assert side["raw_voice"]["merged"] and _audio(f)["channels"] == 1, json.dumps(side["raw_voice"])
    assert _peak_db(f) > -4, "full level — no -6 dB mono mix of a one-sided input"


@needs_browser
@needs_deck
@needs_ffmpeg
def test_compressed_format_records_no_raw_voice(tmp_path):
    with Studio(tmp_path, {"micFormat": "compressed"}) as s:
        f, side, _ = s.record(4)
    assert "raw_voice" not in side and side["mic"]["format"] == "compressed"
    assert _audio(f)["codec_name"] in ("opus", "aac") and not f.with_name(f.stem + ".voice.wav").exists()


@needs_browser
@needs_deck
def test_saved_mic_that_is_gone_falls_back_to_the_default(tmp_path):
    with Studio(tmp_path, {"mic": "gone-device-id", "micLabel": "Ghost USB Mic", "micFormat": "compressed"}) as s:
        s.pg.evaluate("studio.record()")
        s.pg.wait_for_function("window.studio.rec || studio.errors.length", timeout=20000)
        assert s.pg.evaluate("!!studio.rec"), s.pg.evaluate("studio.errors")
        assert s.pg.evaluate("studio.errors") == []
        s.pg.evaluate("studio.record()")
        s.pg.wait_for_function("window.studio.saved >= 1", timeout=30000)


@needs_browser
@needs_deck
def test_mic_settings_panel_meter_coach_test_and_memory(tmp_path):
    with Studio(tmp_path, {}) as s:
        pg = s.pg
        # pure helpers
        assert pg.evaluate("studio.micCoach(-8, -70, false).level") == "good"
        assert pg.evaluate("studio.micCoach(-30, -70, false).level") == "quiet"
        assert pg.evaluate("studio.micCoach(-0.5, -70, false).level") == "clip"
        assert pg.evaluate("studio.micCoach(-4, -70, false).level") == "hot"
        assert "noisy" in pg.evaluate("studio.micCoach(-9, -40, false).text")
        assert pg.evaluate("Array.from(KhRawVoice.toS24([new Float32Array([1, -1, 0.5])], 3))") == [255, 255, 127, 1, 0, 128, 0, 0, 64]
        assert pg.evaluate("KhRawVoice.detectSide(Array.from({length: 50}, () => ({l: 0.1, r: 0.0005})))") == "left"
        assert pg.evaluate("KhRawVoice.detectSide(Array.from({length: 50}, () => ({l: 0.1, r: 0.09})))") == ""
        # Record menu → Microphone settings…
        pg.click(".menu[data-menu=record] .mtop")
        pg.click("[data-feature='record.mic_settings']")
        pg.wait_for_selector("#micSetup", state="visible", timeout=5000)
        for sel in ("#pMicNs", "#pMicEc", "#pMicAgc"):
            assert not pg.is_checked(sel), f"{sel}: browser processing is off by default"
        assert pg.input_value("#pMicFormat") == "lossless"
        pg.click("#micListen")
        pg.wait_for_function("/peak -?\\d+ · RMS/.test(document.getElementById('mmVal').textContent)", timeout=10000)
        pg.wait_for_function("/Perfect|Good|Hot|low|quiet|Clipping/i.test(document.getElementById('micCoach').textContent)", timeout=10000)
        pg.screenshot(path=str(tmp_path / "mic-settings.png"))
        pg.evaluate("studio.micTestSeconds = 6")  # a fresh fake capture starts at 0 s of the file: room tone until 4 s, then the voice
        pg.click("#micTest5")
        pg.wait_for_function("window.studio.micTestResult", timeout=20000)
        r = pg.evaluate("studio.micTestResult")
        assert r["channels"] in (1, 2) and -12 < r["peak"] <= 0 and r["noise"] < -40
        # per-mic memory: the processing switches saved for this mic
        pg.check("#pMicNs")
        pg.click("#prefsSave")
        p = pg.evaluate("JSON.parse(localStorage.getItem('khordegir_studio_prefs'))")
        assert p["micNs"] is True and p["clean"] is True
        shots = os.environ.get("MIC_SHOTS")
        if shots:
            shutil.copy(tmp_path / "mic-settings.png", Path(shots) / "mic-settings.png")
        assert s.errors == [], s.errors
