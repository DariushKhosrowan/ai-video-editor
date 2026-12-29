"""Vibe music self-detection (vibe-echo.js): the music the microphone hears must never count as the user's voice.

Simulated in node, 50 ms ticks, with a music reference whose spectrum and loudness change every tick, leaking into the
mic through a per-band room coupling (-18 dB … -6 dB) with a 150 ms delay:
* music alone, loud in the mic: never "speaking", and the meter level drops ≥ 15 dB below the raw mic level
* the ducked music (reference 10 dB lower) is still recognised: no duck → unduck pumping
* a voice over the music is detected within 4 ticks (200 ms)
* a hard room (fan noise, ±3 dB distortion, a long echo, 250 ms delay): still no false ducks, voice still found and passes through the meter almost unchanged
* the speaker volume suddenly going up 6 dB mid-way is re-learned within 2.5 s
* without music the guard changes nothing (fraction 1)
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from khordegir.project import PKG_DIR

LIVE_UI = PKG_DIR / "live_ui"
needs_node = pytest.mark.skipif(not shutil.which("node"), reason="node not installed")

HARNESS = r"""
const fs = require("fs");
const mod = { exports: {} };
new Function("module", fs.readFileSync(process.argv[process.argv.length - 1], "utf8"))(mod); // plain script, any package "type"
const E = mod.exports;
const B = E.BANDS;
let seed = 7; const rnd = () => ((seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648);
const db2p = (d) => Math.pow(10, d / 10), p2db = (p) => 10 * Math.log10(p + 1e-12);
const coup = Array.from({ length: B }, (_, b) => db2p(-18 + 12 * b / (B - 1)));
const voiceShape = Array.from({ length: B }, (_, b) => db2p(b < 4 ? -6 : b < 10 ? 0 : -12)); // a voice: strong mids
function musicFrame(gainDb) { return Float64Array.from({ length: B }, (_, b) => db2p(-30 + gainDb + (rnd() - 0.5) * 20 - b)); }
function run(ticks, opts) {
  const g = E.createGuard(); const delay = opts.delay || 3; const q = []; const out = []; let echo = null;
  for (let t = 0; t < ticks; t += 1) {
    const playing = opts.music(t);
    const ref = playing ? musicFrame(opts.duck && opts.duck(t) ? -10 : 0) : null;
    q.push(ref); const heard = q.length > delay ? q.shift() : null;
    const spk = opts.spk ? opts.spk(t) : 1;
    const mic = new Float64Array(B);
    // the room's echo: what was heard keeps ringing (opts.reverb = fraction kept per 50 ms)
    if (heard) { echo = echo ? Float64Array.from(heard, (h, b) => h + echo[b] * (opts.reverb || 0)) : Float64Array.from(heard); }
    else if (echo) echo = echo.map((e) => e * (opts.reverb || 0));
    for (let b = 0; b < B; b += 1) {
      mic[b] = db2p(opts.noiseDb || -80) * (opts.noiseDb ? 0.5 + rnd() : 1);   // room noise (a fan: fluctuating)
      const jit = opts.jitter ? db2p((rnd() - 0.5) * 2 * opts.jitter) : 1;      // speaker distortion / window mismatch
      if (echo) mic[b] += echo[b] * coup[b] * spk * jit;
      if (opts.voice && opts.voice(t)) mic[b] += voiceShape[b] * db2p(opts.voiceDb || -30) * (0.6 + 0.8 * rnd());
    }
    let tot = 0; for (let b = 0; b < B; b += 1) tot += mic[b];
    const level = p2db(tot);
    const r = g.update(mic, ref, level, 0.05);
    out.push({ t, level, clean: r.cleanDb, sp: r.speaking, fr: r.fraction, v: !!(opts.voice && opts.voice(t)) });
  }
  return out;
}
const res = {};
// 1. music alone for 20 s
res.alone = run(400, { music: () => true });
// 2. music alone, ducked half the time (2 s on / 2 s off)
res.ducked = run(400, { music: () => true, duck: (t) => Math.floor(t / 40) % 2 === 1 });
// 3. voice over music: music from t=0; voice bursts 1.5 s on, 1.5 s off from t=100
res.voice = run(400, { music: () => true, voice: (t) => t >= 100 && Math.floor((t - 100) / 30) % 2 === 0, voiceDb: -32 });
// 4. speaker volume +6 dB at t=200
res.louder = run(400, { music: () => true, spk: (t) => (t >= 200 ? 4 : 1) });
// 6. a hard room: fan noise at -50 dB, ±3 dB jitter per band and tick, a long echo (0.6 per 50 ms), 250 ms delay
const hard = { music: () => true, noiseDb: -50, jitter: 3, reverb: 0.6, delay: 5 };
res.hard = run(400, hard);
res.hardVoice = run(400, Object.assign({}, hard, { voice: (t) => t >= 100 && Math.floor((t - 100) / 30) % 2 === 0, voiceDb: -28 }));
// 5. no music, voice only
res.nomusic = run(100, { music: () => false, voice: (t) => t % 20 < 10 });
process.stdout.write(JSON.stringify(res));
"""


def _run():
    r = subprocess.run(["node", "-e", HARNESS, str(LIVE_UI / "vibe-echo.js")], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@needs_node
def test_music_alone_never_counts_as_speaking():
    res = _run()
    assert not any(x["sp"] for x in res["alone"])
    steady = [x for x in res["alone"] if x["t"] >= 30]  # after the 1.5 s the countdown gives it to learn
    assert all(x["level"] > -42 for x in steady[:50]), "the leak must be loud enough to have fooled the old level check"
    assert max(x["clean"] - x["level"] for x in steady) <= -15  # the meter no longer shows the music


@needs_node
def test_ducked_music_is_still_recognised_no_pumping():
    res = _run()
    assert not any(x["sp"] for x in res["ducked"])


@needs_node
def test_voice_over_music_is_detected_fast_and_kept_on_the_meter():
    res = _run()
    v = res["voice"]
    for start in range(100, 400, 60):
        assert any(x["sp"] for x in v[start:start + 4]), f"voice at tick {start} not detected within 200 ms"
    speech = [x for x in v if x["v"] and x["t"] >= 100]
    hit = sum(1 for x in speech if x["sp"]) / len(speech)
    assert hit > 0.75  # (the player also holds the duck 450 ms after each detection)
    assert sum(x["level"] - x["clean"] for x in speech) / len(speech) < 3  # your voice still moves the bar
    gaps = [x for x in v if not x["v"] and x["t"] >= 110 and (x["t"] - 100) % 30 > 6]
    assert sum(1 for x in gaps if x["sp"]) / len(gaps) < 0.05  # the music between the bursts stays "not you"


@needs_node
def test_louder_speaker_is_relearned():
    res = _run()
    after = [x for x in res["louder"] if x["t"] >= 200 + 50]  # a sudden +6 dB is re-learned within 2.5 s
    assert not any(x["sp"] for x in after)


@needs_node
def test_hard_room_noise_echo_and_distortion():
    res = _run()
    assert not any(x["sp"] for x in res["hard"]), [x["t"] for x in res["hard"] if x["sp"]][:10]
    steady = [x for x in res["hard"] if x["t"] >= 60]
    assert sum(x["clean"] - x["level"] for x in steady) / len(steady) <= -8  # the music mostly gone from the meter
    v = res["hardVoice"]
    speech = [x for x in v if x["v"] and x["t"] >= 100]
    assert sum(1 for x in speech if x["sp"]) / len(speech) > 0.8
    for start in range(100, 400, 60):
        assert any(x["sp"] for x in v[start:start + 5]), f"voice at tick {start} not detected within 250 ms"
    gaps = [x for x in v if not x["v"] and x["t"] >= 110 and (x["t"] - 100) % 30 > 10]
    assert sum(1 for x in gaps if x["sp"]) / len(gaps) < 0.05


@needs_node
def test_without_music_nothing_changes():
    res = _run()
    assert all(abs(x["fr"] - 1) < 1e-9 and abs(x["clean"] - x["level"]) < 1e-6 for x in res["nomusic"])


def test_studio_uses_the_guard_for_ducking_and_the_meter():
    js = (LIVE_UI / "studio.js").read_text(encoding="utf-8")
    html = (LIVE_UI / "studio.html").read_text(encoding="utf-8")
    assert html.index("/live_ui/vibe-echo.js") < html.index("/live_ui/vibe-music.js") < html.index("/live_ui/studio.js")
    assert "vibe.voice(vdb, speaking)" in js and "vibe.voice(db)" not in js
    assert 'r = meterPos(vdb)' in js and "meter.peakDb = Math.max(vpdb" in js
    assert "if (peak >= 0.985) { meter.clipAt" in js  # clip detection stays on the raw signal
    vibe = (LIVE_UI / "vibe-music.js").read_text(encoding="utf-8")
    assert "volG.connect(refAn); refAn.connect(ctx.destination)" in vibe  # the tap passes through to the speakers only
    assert "createMediaStreamDestination" not in vibe.split("*/", 1)[1]


needs_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")
MUSIC = PKG_DIR / "assets" / "music" / "audionautix-atlantis.mp3"
VOICE = PKG_DIR.parent / "examples" / "red-eagle-tutorial" / "narration.wav"


@needs_node
@needs_ffmpeg
@pytest.mark.skipif(not (MUSIC.is_file() and VOICE.is_file()), reason="bundled audio not present")
def test_real_audio_closed_loop_room(tmp_path):
    """tools/vibe_echo_sim.cjs: the bundled Atlantis track through a simulated speaker + room (echo, delay, fan noise)
    into the mic with a real narration on top, the guard's verdict ducking the music in a closed loop (pumping would
    show). Music alone must (almost) never duck; your voice — no louder than the music at the mic — must duck it."""
    m, v = tmp_path / "m.f32", tmp_path / "v.f32"
    for src, dst in ((MUSIC, m), (VOICE, v)):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-t", "40", "-ac", "1", "-ar", "16000", "-f", "f32le", str(dst)], check=True, timeout=60)
    sim = PKG_DIR.parent / "tools" / "vibe_echo_sim.cjs"
    for extra, fd_max, duck_min in ((["--snr", "0"], 0.01, 0.75), (["--snr", "0", "--noise", "-45"], 0.01, 0.75),
                                    (["--snr", "0", "--rt60", "0.9", "--delay", "250"], 0.02, 0.75)):
        r = subprocess.run(["node", str(sim), str(m), str(v), *extra], capture_output=True, text=True, timeout=120)
        assert r.returncode == 0, r.stderr
        out = json.loads(r.stdout.strip().splitlines()[-1])
        assert out["falseDuckRate"] <= fd_max, out
        assert out["duckedDuringVoice"] >= duck_min, out
        assert out["meterDropMedianDb"] <= -12, out  # the music mostly gone from the meter
