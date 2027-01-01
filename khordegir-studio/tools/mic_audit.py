"""Microphone path audit: record real Studio takes from a synthetic fake mic in headless Chromium and measure them.

    PLAYWRIGHT_BROWSERS_PATH=... python3 tools/mic_audit.py [--out DIR] [--seconds 20] [--case NAME ...]

The fake mic file (48 kHz, 16-bit) is a known signal: 3 s room noise (pink, about -62 dBFS) + 50 Hz hum + a small DC
offset, then a speech-like voice (peaks about -10 dBFS) with two loud words near -1 dBFS, and short 2 kHz sync
clicks at known times. Each case sets Studio prefs, presses Record (voice only), waits, stops, then decodes the saved
take (and the raw voice WAV, when the Studio writes one) and reports codec, rate, channels, peak, LUFS, noise floor,
SNR, DC, the high-frequency edge of the spectrum and the sync offset / drift of the clicks against the sidecar clock.
Chromium loops the file, so the first click after the take starts is found by cross-correlation.
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
SR = 48000
DUR = 26.0
CLICKS = (3.0, 8.5, 14.0, 19.5, 24.5)  # seconds in the file
FAKE = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required",
        "--no-proxy-server"]


def voice(t: np.ndarray, start: float, end: float, level: float) -> np.ndarray:
    f0 = 118 + 14 * np.sin(2 * math.pi * 0.31 * t)  # calm male narration, slow pitch movement
    ph = 2 * math.pi * np.cumsum(f0) / SR
    v = sum(a * np.sin(k * ph) for k, a in ((1, 1.0), (2, .6), (3, .45), (4, .3), (6, .2), (10, .15), (20, .08), (40, .03)))
    env = np.where((t % 0.44) < 0.28, np.sin(math.pi * (t % 0.44) / 0.28) ** 2, 0.0)
    rng = np.random.default_rng(7)
    fric = np.convolve(rng.standard_normal(len(t)), [1, -1], "same") * 0.05 * ((t % 1.76) < 0.09)  # "s" every 1.76 s
    return level * (v * env + fric) * ((t >= start) & (t < end))


def make_signal(stereo: str = "") -> np.ndarray:
    t = np.arange(int(DUR * SR)) / SR
    rng = np.random.default_rng(1)
    white = rng.standard_normal(len(t))
    pink = np.fft.irfft(np.fft.rfft(white) / np.sqrt(np.maximum(np.fft.rfftfreq(len(t), 1 / SR), 20)), len(t))
    pink *= 10 ** (-62 / 20) / np.sqrt(np.mean(pink ** 2))
    hum = 10 ** (-58 / 20) * math.sqrt(2) * np.sin(2 * math.pi * 50 * t)
    x = pink + hum + 0.003 + voice(t, 4.0, 24.0, 0.11)
    for loud in (10.0, 18.0):  # two loud words near -1 dBFS
        m = (t >= loud) & (t < loud + 0.28)
        x[m] *= 2.6
    for c in CLICKS:  # 5 ms 2 kHz burst at -3 dBFS
        i = int(c * SR)
        n = int(0.005 * SR)
        x[i:i + n] += 0.7 * np.sin(2 * math.pi * 2000 * np.arange(n) / SR) * np.hanning(n)
    x = np.clip(x, -1, 1)
    if stereo:
        z = pink * 0.3  # the empty input of a stereo interface: hiss only
        x = np.stack([x, z] if stereo == "left" else [z, x], axis=1)
    return x


def write_wav16(path: Path, x: np.ndarray) -> None:
    import wave
    a = np.clip(np.round(x * 32767), -32768, 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1 if a.ndim == 1 else a.shape[1]); w.setsampwidth(2); w.setframerate(SR); w.writeframes(a.tobytes())


def probe(path: Path) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)], capture_output=True, text=True)
    j = json.loads(r.stdout or "{}")
    a = next((s for s in j.get("streams", []) if s.get("codec_type") == "audio"), {})
    return {"codec": a.get("codec_name"), "rate": int(a.get("sample_rate") or 0), "channels": a.get("channels"),
            "bits": a.get("bits_per_raw_sample") or a.get("bits_per_sample"), "bit_rate": a.get("bit_rate") or j.get("format", {}).get("bit_rate"),
            "start": float(a.get("start_time") or 0), "container": j.get("format", {}).get("format_name")}


def decode(path: Path, channels: int = 0) -> np.ndarray:
    args = ["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a:0", "-f", "f32le", "-ar", str(SR)]
    if channels == 1:  # equal-weight mean of all channels (ffmpeg's -ac 1 adds +3 dB for identical L/R)
        n = int(probe(path).get("channels") or 1)
        if n > 1:
            args += ["-af", "pan=mono|c0=" + "+".join(f"{1 / n:.6f}*c{i}" for i in range(n))]
    elif channels:
        args += ["-ac", str(channels)]
    r = subprocess.run(args + ["-"], capture_output=True, check=True)
    a = np.frombuffer(r.stdout, "<f4")
    return a.reshape(-1, channels) if channels > 1 else a


def lufs(path: Path) -> float:
    r = subprocess.run(["ffmpeg", "-nostats", "-i", str(path), "-map", "0:a:0", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    import re
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    return float(m[-1]) if m else float("nan")


def click_times(x: np.ndarray) -> list:
    """Times (s) of the 2 kHz sync bursts: matched filter, peaks above half the max, 0.5 s apart."""
    n = int(0.005 * SR)
    k = np.sin(2 * math.pi * 2000 * np.arange(n) / SR) * np.hanning(n)
    # band-pass around 2 kHz first so the voice harmonics do not fake a click
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X[(f < 1700) | (f > 2300)] = 0
    y = np.fft.irfft(X, len(x))
    c = np.abs(np.convolve(y, k[::-1], "same"))
    thr = 0.5 * c.max()
    out, i = [], 0
    while i < len(c):
        if c[i] > thr:
            j = i + int(0.02 * SR)
            p = i + int(np.argmax(c[i:j]))
            out.append(p / SR)
            i = p + int(0.5 * SR)
        else:
            i += 1
    return out


def metrics(path: Path) -> dict:
    info = probe(path)
    x = decode(path, 1).astype(np.float64)
    fr = x[: len(x) // 960 * 960].reshape(-1, 960)
    rms = 20 * np.log10(fr.std(1) + 1e-9)  # AC only: a DC offset is reported on its own
    noise = float(np.percentile(rms, 5)); speech = float(np.percentile(rms, 95))
    X = np.abs(np.fft.rfft(x[: min(len(x), 10 * SR)] * np.hanning(min(len(x), 10 * SR))))
    f = np.fft.rfftfreq(min(len(x), 10 * SR), 1 / SR)
    band = lambda lo, hi: 20 * np.log10(X[(f >= lo) & (f < hi)].mean() + 1e-12)
    hf = next((int(hz) for hz in range(20000, 3000, -500) if band(hz - 500, hz) > band(900, 1100) - 60), 0)
    ct = click_times(x)
    per = []
    if (info.get("channels") or 1) > 1:
        xx = decode(path, int(info["channels"]))
        per = [round(20 * math.log10(float(np.sqrt(np.mean(xx[:, c].astype(np.float64) ** 2))) + 1e-9), 1) for c in range(xx.shape[1])]
    return dict(info, seconds=round(len(x) / SR, 2), peak=round(20 * math.log10(np.abs(x).max() + 1e-9), 2), lufs=lufs(path),
                noise_floor=round(noise, 1), speech=round(speech, 1), snr=round(speech - noise, 1), dc=round(float(x.mean()), 5),
                hum_50=round(band(48, 52) - band(60, 70), 1), channel_rms=per, hf_edge_hz=hf, clicks=[round(c, 3) for c in ct],
                click_gaps=[round(b - a, 4) for a, b in zip(ct, ct[1:])])


CASES = {
    "default": ({"source": "voice"}, ""),
    "browser-clean-on": ({"source": "voice", "clean": True}, ""),
    "stereo-left-auto": ({"source": "voice"}, "left"),
    "stereo-left-picked": ({"source": "voice", "micChannel": "left"}, "left"),
}


def run_case(name: str, prefs: dict, stereo: str, out: Path, seconds: float, extra_js: str = "") -> dict:
    from playwright.sync_api import sync_playwright
    from khordegir.live import LiveApp
    deck = ROOT / "videos" / "english-convey-video1"
    proj = out / name / deck.name
    if proj.exists():
        shutil.rmtree(proj)
    shutil.copytree(deck, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings", "*.mp4", "*.webm"))
    wav = out / f"fake-{stereo or 'mono'}.wav"
    if not wav.exists():
        write_wav16(wav, make_signal(stereo))
    app = LiveApp(proj)
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    res = {"case": name, "prefs": prefs, "stereo": stereo}
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=FAKE + [f"--use-file-for-fake-audio-capture={wav}"])
            ctx = b.new_context(viewport={"width": 1400, "height": 860}, permissions=["microphone", "camera"])
            pg = ctx.new_page()
            logs = []
            pg.on("console", lambda m: logs.append(f"{m.type}: {m.text[:200]}"))
            p = dict({"countdown": 0, "cam": False}, **prefs)
            pg.add_init_script("localStorage.setItem('khordegir_studio_prefs', JSON.stringify(%s))" % json.dumps(p))
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && studio.ready && studio.beat === 1", timeout=30000)
            if extra_js:
                pg.evaluate(extra_js)
            pg.keyboard.press("r")
            pg.wait_for_function("window.studio.rec || studio.errors.length", timeout=20000)
            res["settings"] = pg.evaluate("""() => { const s = studio.micStream && studio.micStream(); const t = s && s.getAudioTracks()[0];
                return t ? Object.assign({label: t.label}, t.getSettings()) : null; }""")
            res["mime"] = pg.evaluate("studio.rec && studio.rec.mime")
            time.sleep(seconds)
            pg.evaluate("studio.record()")
            try:
                pg.wait_for_function("window.studio.saved >= 1", timeout=60000)
            except Exception:
                res["debug"] = pg.evaluate("({status: (document.getElementById('status')||{}).textContent, errors: studio.errors, rec: !!studio.rec, phase: studio.phase})")
                res["logs"] = logs[-20:]
                raise RuntimeError(json.dumps(res))
            take = pg.evaluate("studio.lastTake")
            res["status"] = pg.evaluate("document.getElementById('status') && document.getElementById('status').textContent")
            pg.screenshot(path=str(out / f"{name}.png"))
            b.close()
        f = Path(take["file"])
        side = json.loads(Path(take["sidecar"]).read_text())
        res["take"] = metrics(f)
        res["sidecar_duration"] = side.get("duration")
        res["sidecar_mic"] = side.get("mic")
        res["raw_voice"] = side.get("raw_voice")
        rv = side.get("raw_voice")
        if rv and rv.get("file"):
            res["raw"] = metrics(f.parent / rv["file"])
        res["logs"] = [l for l in logs if l.startswith(("error", "warning"))][:10]
    finally:
        srv.shutdown()
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/tmp/mic-audit")
    ap.add_argument("--seconds", type=float, default=20.0)
    ap.add_argument("--case", nargs="*", default=list(CASES))
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    ref = out / "fake-mono.wav"
    write_wav16(ref, make_signal())
    report = {"reference": metrics(ref), "cases": []}
    for name in a.case:
        prefs, stereo = CASES[name]
        try:
            report["cases"].append(run_case(name, prefs, stereo, out, a.seconds))
        except Exception as e:  # keep going: one broken case must not hide the others
            report["cases"].append({"case": name, "error": repr(e)})
        (out / "report.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
