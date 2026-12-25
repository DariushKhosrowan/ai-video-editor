"""Vibe music self-detection (vibe-echo.js): the music the microphone hears must never count as the user's voice.

Simulated in node, 50 ms ticks, with a music reference whose spectrum and loudness change every tick, leaking into the
mic through a per-band room coupling (-18 dB … -6 dB) with a 150 ms delay:
* music alone, loud in the mic: never "speaking", and the meter level drops ≥ 15 dB below the raw mic level
* the ducked music (reference 10 dB lower) is still recognised: no duck → unduck pumping
* a voice over the music is detected within 3 ticks and passes through the meter almost unchanged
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
  const g = E.createGuard(); const delay = 3; const q = []; const out = [];
  for (let t = 0; t < ticks; t += 1) {
    const playing = opts.music(t);
    const ref = playing ? musicFrame(opts.duck && opts.duck(t) ? -10 : 0) : null;
    q.push(ref); const heard = q.length > delay ? q.shift() : null;
    const spk = opts.spk ? opts.spk(t) : 1;
    const mic = new Float64Array(B);
    for (let b = 0; b < B; b += 1) {
      mic[b] = db2p(-80);                                  // room noise
      if (heard) mic[b] += heard[b] * coup[b] * spk;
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
        assert any(x["sp"] for x in v[start:start + 3]), f"voice at tick {start} not detected within 150 ms"
    speech = [x for x in v if x["v"] and x["t"] >= 100]
    hit = sum(1 for x in speech if x["sp"]) / len(speech)
    assert hit > 0.9
    assert sum(x["level"] - x["clean"] for x in speech) / len(speech) < 3  # your voice still moves the bar
    gaps = [x for x in v if not x["v"] and x["t"] >= 110 and (x["t"] - 100) % 30 > 6]
    assert sum(1 for x in gaps if x["sp"]) / len(gaps) < 0.05  # the music between the bursts stays "not you"


@needs_node
def test_louder_speaker_is_relearned():
    res = _run()
    after = [x for x in res["louder"] if x["t"] >= 200 + 50]  # a sudden +6 dB is re-learned within 2.5 s
    assert not any(x["sp"] for x in after)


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
