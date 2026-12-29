"""Vibe music remembers the take: a fresh take starts the track from the top; while recording the music's position is
logged on the recording clock (saved with the part in the session and in the sidecar), and a recording continued from
a flag / a beat retake resumes the music exactly where it was at that moment (minus the pre-roll / countdown lead,
re-synced when the take starts rolling).

* posAt(): the logged position at any moment, run on between samples, wrapped when the track looped
* the web player: startAt() plays the track from a position (before the metadata has loaded too), position() reads it
* the server player: play(at=…) decodes from there (ffmpeg -ss) and its position runs on from it
* studio.js: logs while recording, keeps the log with the part + sidecar, resumes from vibeAt(flag) with the lead
"""
import json
import shutil
import subprocess

import pytest

from khordegir import vibe_server as vs
from khordegir.project import PKG_DIR

LIVE_UI = PKG_DIR / "live_ui"
needs_node = pytest.mark.skipif(not shutil.which("node"), reason="node not installed")

HARNESS = r"""
const fs = require("fs");
const mod = { exports: {} };
new Function("module", fs.readFileSync(process.argv[process.argv.length - 1], "utf8"))(mod);
const V = mod.exports;
const out = {};
const log = [{ t: 0, track: "a", pos: 0, dur: 100 }, { t: 0.5, track: "a", pos: 0.5, dur: 100 }, { t: 40, track: "a", pos: 40, dur: 100 },
             { t: 99.8, track: "a", pos: 99.8, dur: 100 }, { t: 100.1, track: "a", pos: 0.1, dur: 100 }, { t: 130, track: "b", pos: 12, dur: 60 }];
out.at0 = V.posAt(log, 0); out.at20 = V.posAt(log, 20.25); out.at99 = V.posAt(log, 99.95); out.at101 = V.posAt(log, 101);
out.at131 = V.posAt(log, 131.5); out.none = V.posAt([], 5); out.nolog = V.posAt(undefined, 5);
out.wrap = V.posAt([{ t: 0, track: "a", pos: 95, dur: 100 }], 7);  // looped between two samples
// the web player without Web Audio (element volumes): startAt sets the position — also before the metadata loaded
const els = [];
function makeAudio() {
  const el = { src: "", currentTime: 0, duration: 0, readyState: 0, paused: true, volume: 1, listeners: {},
    play() { this.paused = false; return Promise.resolve(); }, pause() { this.paused = true; },
    addEventListener(k, f) { (this.listeners[k] = this.listeners[k] || []).push(f); }, removeEventListener(k, f) { this.listeners[k] = (this.listeners[k] || []).filter((x) => x !== f); },
    removeAttribute() {} };
  els.push(el); return el;
}
const timers = { setInterval: () => 1, clearInterval() {}, setTimeout: (f) => { f(); return 1; }, clearTimeout() {} };
const p = V.create({ AudioContext: null, makeAudio, timers });
p.startAt("km-healing", 42.5, 0.5);
const d = els.find((e) => !e.paused);
out.started = { src: d.src, playing: !d.paused };
// the element resets to 0 while it loads; when the metadata arrives the position is applied again
d.currentTime = 0; d.readyState = 1; d.duration = 180; (d.listeners.loadedmetadata || []).forEach((f) => f());
out.afterMeta = d.currentTime;
out.position = p.position();
console.log(JSON.stringify(out));
"""


@needs_node
def test_pos_at_and_web_player_start_at():
    r = subprocess.run(["node", "-e", HARNESS, str(LIVE_UI / "vibe-music.js")], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout.strip().splitlines()[-1])
    assert o["at0"] == {"track": "a", "pos": 0, "dur": 100}
    assert o["at20"]["pos"] == 20.25                      # run on from the 0.5 s sample
    assert o["at99"]["pos"] == 99.95
    assert o["at101"]["pos"] == pytest.approx(1.0, abs=1e-6)  # after the loop sample
    assert o["at131"] == {"track": "b", "pos": 13.5, "dur": 60}  # another track
    assert o["none"] is None and o["nolog"] is None
    assert o["wrap"]["pos"] == pytest.approx(2.0, abs=1e-6)
    assert o["started"] == {"src": "/live/music/file?id=km-healing", "playing": True}
    assert o["afterMeta"] == 42.5
    assert o["position"]["track"] == "km-healing" and o["position"]["pos"] == 42.5


class _Proc:
    def __init__(self, start):
        self.start = start

        class _Out:
            def read(self, n):
                return b"\0" * n
        self.stdout = _Out()

    def kill(self):
        pass


class _Player:
    def __init__(self):
        class _In:
            def write(self, b):
                pass

            def close(self):
                pass
        self.stdin = _In()

    def kill(self):
        pass


def test_server_player_resumes_at_a_position():
    spawned = []

    def spawn(path, start=0.0):
        spawned.append((path, start))
        return _Proc(start)

    p = vs.ServerVibe(spawn_decoder=spawn, spawn_player=lambda sink: _Player(), threaded=False)
    p._track_dur = lambda path: 100.0
    p.play("a", "/m/a.mp3", "", at=97.0)
    assert spawned[-1] == ("/m/a.mp3", 97.0)
    for _ in range(int(5 * vs.RATE / vs.CHUNK)):  # 5 s of audio
        p.step()
    assert p.position() == pytest.approx(2.0, abs=0.05)  # 97 + 5, wrapped at 100
    st = vs.handle({"action": "state"}, lambda t: f"/m/{t}.mp3", p)
    assert st["pos"] == pytest.approx(2.0, abs=0.05) and st["dur"] == 100.0
    # a plain play (no `at`) of another track starts it from the top
    p.play("b", "/m/b.mp3", "")
    assert p.position() == 0.0
    # handle() passes `at` through
    vs.handle({"action": "play", "track": "a", "at": 12.5}, lambda t: f"/m/{t}.mp3", p)
    assert spawned[-1] == ("/m/a.mp3", 12.5)


def test_ffmpeg_decoder_seeks_only_when_asked(monkeypatch):
    cmds = []
    monkeypatch.setattr(vs.subprocess, "Popen", lambda cmd, **kw: cmds.append(cmd) or _Proc(0))
    vs._spawn_ffmpeg("/m/a.mp3")
    vs._spawn_ffmpeg("/m/a.mp3", 33.25)
    assert "-ss" not in cmds[0]
    i = cmds[1].index("-ss")
    assert cmds[1][i + 1] == "33.250" and cmds[1].index("-i") > i  # input seek: fast, before -i


def test_studio_logs_the_music_and_resumes_from_the_flag():
    js = (LIVE_UI / "studio.js").read_text(encoding="utf-8")
    # logging starts when the take rolls, samples every 0.5 s and on jumps, stops with the take
    assert 'vibeOnRecord("rolling", { from });' in js and "vibeLogStart();" in js
    assert "rec.vibeLog.push({ t, track: p.track, pos:" in js and "clearInterval(rec.vibeTimer); rec.stopAll();" in js
    # kept with the part (session) and in the sidecar
    assert "sg.vibe = rec.vibeLog" in js and "vibe: rec.vibeLog" in js
    # a continued take: the flag's moment of the earlier part, led in by the pre-roll / countdown, re-synced on rolling
    assert "KhordegirVibe.posAt(sg.vibe, f.t)" in js
    assert 'vibeOnRecord("start", { from, lead: vibeLead });' in js
    assert "at.fresh ? 0 : at.pos - (+o.lead || 0)" in js
    assert "Math.abs(p.pos - want) > 0.25) vibe.startAt(at.track, want, 0.4)" in js
    # desktop recorder trims its first frames: the log moves with the flags
    assert "rec.vibeLog.forEach((v) => { v.t = +Math.max(0, v.t - gap).toFixed(3); });" in js
