"""Vibe music while recording (Studio footer 🎧): calm music only in the user's ears, never in the take.

* the local server serves the default track (Atlantis) with HTTP Range, so seeking / looping work offline
* the setting persists in the prefs store and "Reset to defaults" of its own section resets only it
* the player's audio graph ends at the speakers and never makes a MediaStream; the recorder's stream is the mic only
  (static checks on studio.js + a node unit test of vibe-music.js with a fake AudioContext)
* browser (Playwright, skipped without it): toggle, transport, arrow keys stay slide-only, and a real voice take whose
  recorded audio tracks are exactly the microphone's
"""
import json
import os
import re
import shutil
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

import pytest

from khordegir import music as mu
from khordegir import prefs_store as ps
from khordegir.live import LiveApp
from khordegir.project import PKG_DIR

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
LIVE_UI = PKG_DIR / "live_ui"
_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
needs_deck = pytest.mark.skipif(not (DECK / "video.yaml").is_file(), reason="deck not present")
needs_node = pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
needs_browser = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
FAKE_MEDIA = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required",
              "--no-proxy-server"]
_NET = re.compile(r"Failed to load resource|net::ERR_|fonts\.googleapis|407")


def _copy(tmp_path):
    dst = tmp_path / DECK.name
    shutil.copytree(DECK, dst, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings", "studio-prefs.json"))
    return dst


def _serve(app):
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def _post(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}, method="POST")
    return json.loads(_NOPROXY.open(req, timeout=20).read())


def _get(url):
    return json.loads(_NOPROXY.open(url, timeout=20).read())


# ------------------------------------------------------------------ the track + defaults
def test_default_vibe_track_is_bundled_atlantis():
    t = mu.resolve(mu.VIBE_TRACK, None)
    assert mu.VIBE_TRACK == "audionautix-atlantis" and Path(t["path"]).is_file() and t["license"] == "CC BY 4.0"
    js = (LIVE_UI / "studio.js").read_text(encoding="utf-8")
    assert 'vibeTrack: "audionautix-atlantis"' in js
    for k, v in mu.VIBE_DEFAULTS.items():  # the page and the server agree on every default
        assert re.search(r"\b%s: %s[,\s]" % (k, re.escape(json.dumps(v))), js), k
    sd = ps.server_defaults()
    assert sd["vibe"] is False and sd["vibeTrack"] == mu.VIBE_TRACK
    # not an export / profile key: Export… and profiles never touch it (EXPORT_KEYS = logo|voice|music|export)
    assert not any(re.match(r"^(logo(?!Bust)|voice|music|export)", k) for k in mu.VIBE_DEFAULTS)
    assert not set(mu.VIBE_DEFAULTS) & set(mu.PREFS_DEFAULTS)


# ------------------------------------------------------------------ server: Range + persistence
@needs_deck
def test_server_serves_the_vibe_track_with_range_and_persists_the_setting(tmp_path):
    proj = _copy(tmp_path)
    app = LiveApp(proj)
    srv, base = _serve(app)
    url = base + "/live/music/file?id=" + mu.VIBE_TRACK
    size = Path(mu.resolve(mu.VIBE_TRACK, None)["path"]).stat().st_size
    try:
        ids = [t["id"] for t in _get(base + "/live/music")["tracks"]]
        assert mu.VIBE_TRACK in ids
        r = _NOPROXY.open(urllib.request.Request(url, headers={"Range": "bytes=0-99"}), timeout=20)
        assert r.status == 206 and r.headers["Content-Range"] == f"bytes 0-99/{size}" and r.headers["Accept-Ranges"] == "bytes"
        assert r.headers["Content-Type"].startswith("audio/") and len(r.read()) == 100
        r = _NOPROXY.open(urllib.request.Request(url, headers={"Range": f"bytes={size - 10}-"}), timeout=20)
        assert r.status == 206 and len(r.read()) == 10  # the end of the file: what a loop / seek near the end asks for
        r = _NOPROXY.open(urllib.request.Request(url, headers={"Range": "bytes=-4"}), timeout=20)
        assert r.status == 206 and len(r.read()) == 4
        with pytest.raises(urllib.error.HTTPError) as e:
            _NOPROXY.open(urllib.request.Request(url, headers={"Range": f"bytes={size + 5}-"}), timeout=20)
        assert e.value.code == 416
        r = _NOPROXY.open(url, timeout=20)  # no Range: the whole file, still advertising ranges
        assert r.status == 200 and r.headers["Accept-Ranges"] == "bytes" and len(r.read()) == size
        # defaults come from the server store; a change persists across a restart
        got = _get(base + "/live/prefs")
        assert got["vibe"] is False and got["vibeTrack"] == mu.VIBE_TRACK and got["vibeVolume"] == 35
        assert _post(base + "/live/prefs", dict(got, vibe=True, vibeTrack="km-healing", vibeVolume=60, vibeDuck=False, savedAt=2000.0))["ok"]
    finally:
        srv.shutdown()
    p = LiveApp(proj).prefs()  # "next launch"
    assert p["vibe"] is True and p["vibeTrack"] == "km-healing" and p["vibeVolume"] == 60 and p["vibeDuck"] is False


def test_vibe_section_reset_and_ui_wiring():
    js = (LIVE_UI / "studio.js").read_text(encoding="utf-8")
    html = (LIVE_UI / "studio.html").read_text(encoding="utf-8")
    # its own "Reset to defaults" — only the vibe keys
    assert "vibe: Object.keys(DEFAULTS).filter((k) => /^vibe/.test(k))" in js
    assert '$("vibeReset").onclick = () => { resetKeys(SECTION_KEYS.vibe);' in js
    for el in ("vibeBar", "vibePlay", "vibeNext", "vibeMore", "vibePanel", "vibeOn", "vibeTrack", "vibeVol", "vibeFade", "vibeDuck", "vibeFollow", "vibeReset"):
        assert f'id="{el}"' in html, el
    assert "Use headphones so the mic doesn't pick it up" in html
    assert html.index("vibe-music.js") < html.index("/live_ui/studio.js")  # the player is loaded before the Studio
    # record / pause / resume / stop drive it
    for what in ("start", "pause", "resume", "stop"):
        assert f'vibeOnRecord("{what}")' in js, what
    # arrow keys on its controls go to the slides; its buttons never take the focus
    assert "Arrow(Left|Right|Up|Down)|PageUp|PageDown" in js and "live.go(a, undefined, ev.timeStamp)" in js
    assert 'addEventListener("mousedown", (ev) => ev.preventDefault())' in js


# ------------------------------------------------------------------ never in the take
def test_recorder_stream_is_the_microphone_only_static():
    js = (LIVE_UI / "studio.js").read_text(encoding="utf-8")
    vibe = (LIVE_UI / "vibe-music.js").read_text(encoding="utf-8")
    code = re.sub(r"//[^\n]*|/\*.*?\*/", "", vibe, flags=re.S)  # comments may name the forbidden calls
    # the player makes no MediaStream at all: nothing a recorder could take
    for bad in ("createMediaStreamDestination", "captureStream", "MediaStream", "MediaRecorder", "getUserMedia", "getDisplayMedia"):
        assert bad not in code, bad
    assert "ctx.destination" in code and code.count(".connect(") == 11  # deck src→gain→level meter→rider→limiter (or →fade without one)→fade→duck→mic guard→volume→ref tap→destination
    # the recorder: every audio track it records is the microphone's
    start = js.index("  async function startRecording(")  # (opts) since the Ready check (#98)
    end = js.index("  // MediaRecorder-shaped wrapper around the desktop app's native recorder")
    rec = js[start:end]
    # the recorder never touches the player's sound: it only tells it when the take starts / stops and logs its position
    assert not re.search(r"\bvibe\.(?!position)", re.sub(r"//[^\n]*", "", rec))
    assert "audio: false" in rec  # the tab capture brings no page sound (the vibe music would be in it)
    adds = re.findall(r"addTrack\(([^)]*)\)", rec)
    assert adds == ["t"] and "mic.getAudioTracks().forEach((t) => stream.addTrack(t))" in rec
    for m in re.finditer(r"new MediaStream\(([^;]*)\);", rec):
        assert "mic.getAudioTracks()" in m.group(1) and not re.search(r"\b(vibe|music|Audio)\b", m.group(1)), m.group(0)
    # the mic meter's AudioContext is separate from the player's (the player creates its own)
    assert "new AC(" in code and "meterCtx" not in code


@needs_node
def test_vibe_player_graph_ends_at_the_speakers_only():
    """vibe-music.js with a fake AudioContext: every node path ends at ctx.destination; fades, ducking, the loop
    crossfade and next track work; pausing fades out first."""
    harness = r"""
const fs = require("fs");
const mod = { exports: {} };
new Function("module", fs.readFileSync(process.argv[process.argv.length - 1], "utf8"))(mod); // plain script, any package "type"
const V = mod.exports;
const nodes = [], edges = [];
let clock = 0;
function Param(v) { return { value: v, events: [], cancelScheduledValues() {}, setValueAtTime(x) { this.value = x; },
  linearRampToValueAtTime(x, t) { this.events.push([x, +(t - clock).toFixed(2)]); this.value = x; } }; }
function node(kind, extra) { const n = Object.assign({ kind, id: nodes.length, connect(o) { edges.push([this.id, o.id]); return o; }, disconnect() {} }, extra || {}); nodes.push(n); return n; }
class FakeCtx {
  constructor() { this.state = "running"; this.destination = node("destination"); }
  get currentTime() { return clock; }
  createGain() { return node("gain", { gain: Param(1) }); }
  createAnalyser() { return node("analyser", { fftSize: 2048 }); }
  createMediaElementSource(el) { return node("element", { el }); }
  createMediaStreamDestination() { throw new Error("must never be used"); }
  resume() { return Promise.resolve(); }
  close() { return Promise.resolve(); }
}
const els = [];
function makeAudio() { const a = { src: "", currentTime: 0, duration: NaN, paused: true, volume: 1, listeners: {},
  play() { this.paused = false; return Promise.resolve(); }, pause() { this.paused = true; }, addEventListener(k, f) { this.listeners[k] = f; } }; els.push(a); return a; }
const timers = { _t: [], setInterval(f) { this._t.push(f); return this._t.length; }, clearInterval() {}, setTimeout(f) { f(); return 0; }, clearTimeout() {} };
const changes = [];
const p = V.create({ AudioContext: FakeCtx, makeAudio, timers, onChange: (e) => changes.push(e) });
p.set({ track: "audionautix-atlantis", volume: 50, fade: 3, duck: true });
p.play();
const g = p.graph();
const out = {};
out.src0 = els[0].src; out.playing = p.state().playing;
// every path from an element ends at the destination; no other sink exists
const next = (id) => edges.filter((e) => e[0] === id).map((e) => e[1]);
const sinks = new Set();
function walk(id, seen) { const n = next(id); if (!n.length) { sinks.add(nodes[id].kind); return; } n.forEach((x) => { if (!seen.has(x)) walk(x, new Set([...seen, x])); }); }
nodes.filter((n) => n.kind === "element").forEach((n) => walk(n.id, new Set([n.id])));
out.sinks = [...sinks]; out.elements = nodes.filter((n) => n.kind === "element").length;
out.kinds = [...new Set(nodes.map((n) => n.kind))].sort();
out.fadeIn = g.nodes.fade.gain.events.slice(-1)[0];
out.volume = +g.nodes.volume.gain.value.toFixed(3);
// a voice ducks it
p.voice(-20); out.duck = g.nodes.duck.gain.events.slice(-1)[0]; out.ducked = p.state().ducked;
// the loop: near the end the other deck restarts the same track and the two crossfade
els[0].duration = 113.7; els[0].currentTime = 111.5; timers._t[0]();
out.loopSrc = els[1].src; out.loopPlaying = !els[1].paused; out.firstStopped = els[0].paused;
out.xfade = [g.nodes.decks[1].gain.events.slice(-1)[0], g.nodes.decks[0].gain.events.slice(-1)[0]];
// next track crossfades to it
p.setTrack("km-healing"); out.nextSrc = els[0].src;
// pause fades out, then stops
p.pause(); out.fadeOut = g.nodes.fade.gain.events.slice(-1)[0]; out.afterPause = p.state().playing; out.allPaused = els.every((e) => e.paused);
console.log(JSON.stringify(out));
"""
    r = subprocess.run(["node", "-e", harness, str(LIVE_UI / "vibe-music.js")], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout.strip().splitlines()[-1])
    assert out["src0"] == "/live/music/file?id=audionautix-atlantis" and out["playing"] is True
    assert out["sinks"] == ["destination"] and out["elements"] == 2
    assert out["kinds"] == ["analyser", "destination", "element", "gain"]  # + the echo-guard tap; no stream destination, no recorder node
    assert out["fadeIn"] == [1, 3] and out["volume"] == 0.25  # 3 s fade in; 50 % on the slider = 0.25 gain
    assert out["ducked"] is True and out["duck"][0] == pytest.approx(10 ** (-10 / 20), abs=1e-6)
    assert out["loopSrc"].endswith("audionautix-atlantis") and out["loopPlaying"] and out["firstStopped"]
    assert out["xfade"][0][0] == 1 and out["xfade"][1][0] == 0
    assert out["nextSrc"].endswith("km-healing")
    assert out["fadeOut"] == [0, 3] and out["afterPause"] is False and out["allPaused"]


def test_node_check_the_studio_scripts():
    if not shutil.which("node"):
        pytest.skip("node not installed")
    for f in ("vibe-music.js", "studio.js"):
        r = subprocess.run(["node", "--check", str(LIVE_UI / f)], capture_output=True, text=True, timeout=30)
        assert r.returncode == 0, f + ": " + r.stderr


# ------------------------------------------------------------------ browser
@needs_browser
@needs_deck
def test_studio_vibe_toggle_transport_keys_and_a_mic_only_take(tmp_path):
    proj = _copy(tmp_path)
    app = LiveApp(proj)
    srv, base = _serve(app)
    errs = []
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=FAKE_MEDIA)
            ctx = b.new_context(viewport={"width": 1600, "height": 900}, permissions=["microphone"])
            pg = ctx.new_page()
            pg.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
            pg.on("console", lambda m: m.type == "error" and not _NET.search(m.text) and errs.append(f"console: {m.text[:300]}"))
            pg.add_init_script("localStorage.setItem('khordegir_studio_prefs', JSON.stringify({source: 'voice', countdown: 0}))")
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && studio.ready && studio.beat === 1", timeout=30000)
            assert pg.evaluate("!!studio.vibe") and pg.locator("#vibePlay").is_visible()
            # the options panel: default track Atlantis, the headphones hint
            pg.click("#vibeMore")
            pg.wait_for_function("document.querySelector('#vibeTrack').options.length > 3", timeout=10000)
            assert pg.input_value("#vibeTrack") == "audionautix-atlantis"
            assert "Use headphones so the mic doesn't pick it up" in pg.inner_text("#vibePanel")
            # switch it on → saved (the server store), and its own Reset to defaults puts it back
            pg.check("#vibeOn")
            pg.locator("#vibeVol").fill("70"); pg.dispatch_event("#vibeVol", "input")
            end = time.time() + 10
            while time.time() < end and not (_get(base + "/live/prefs").get("vibe") is True and _get(base + "/live/prefs").get("vibeVolume") == 70):
                time.sleep(0.2)
            got = _get(base + "/live/prefs")
            assert got["vibe"] is True and got["vibeVolume"] == 70
            # arrow keys on its slider move the slides, not the volume
            pg.focus("#vibeVol"); pg.keyboard.press("ArrowRight")
            pg.wait_for_function("studio.beat === 2", timeout=10000)
            assert pg.evaluate("studio.prefs().vibeVolume") == 70
            # clicks on its transport never change slides
            pg.click("#vibePlay")
            pg.wait_for_function("studio.vibe.state().playing", timeout=10000)
            pg.wait_for_function("studio.vibe.state().time > 0.2", timeout=15000)  # the mp3 really plays from the server
            pg.click("#vibeNext")
            pg.wait_for_function("studio.prefs().vibeTrack !== 'audionautix-atlantis'", timeout=10000)
            assert pg.evaluate("studio.beat") == 2
            pg.click("#vibePlay")  # pause (fades out)
            pg.wait_for_function("!studio.vibe.state().playing", timeout=10000)
            pg.click("#vibeReset")
            assert pg.evaluate("[studio.prefs().vibe, studio.prefs().vibeVolume, studio.prefs().vibeTrack]") == [False, 35, "audionautix-atlantis"]
            pg.check("#vibeOn")
            pg.keyboard.press("Escape")
            assert pg.locator("#vibePanel").is_hidden()
            # Record: the music starts with it, the take's audio is the microphone's tracks only
            pg.keyboard.press("r")
            pg.wait_for_function("window.studio.rec || studio.errors.length", timeout=20000)
            assert pg.evaluate("!!studio.rec"), pg.evaluate("studio.errors")
            pg.wait_for_function("studio.vibe.state().playing", timeout=10000)
            ra = pg.evaluate("studio.recAudio")
            assert ra["recorded"] and ra["recorded"] == ra["mic"], ra
            pg.keyboard.press("k")  # pause → the music pauses with it
            pg.wait_for_function("!studio.vibe.state().playing", timeout=10000)
            pg.keyboard.press("k")
            pg.wait_for_function("studio.vibe.state().playing", timeout=10000)
            time.sleep(0.8)
            pg.keyboard.press("r")
            pg.wait_for_function("window.studio.saved >= 1", timeout=30000)
            pg.wait_for_function("!studio.vibe.state().playing", timeout=10000)  # stopped with the recording
            take = pg.evaluate("studio.lastTake")
            b.close()
    finally:
        srv.shutdown()
    assert errs == [], errs
    assert Path(take["file"]).stat().st_size > 500


@needs_node
def test_vibe_even_volume_and_mic_guard():
    """Even volume: a loud passage of the track is brought down fast, a quiet one boosted at most +6 dB, a gap holds.
    Mic guard: music heard in the mic above the ceiling lowers the player until it is under it, then comes back slowly."""
    harness = r"""
const fs = require("fs");
const mod = { exports: {} };
new Function("module", fs.readFileSync(process.argv[process.argv.length - 1], "utf8"))(mod);
const V = mod.exports;
let clock = 0;
function Param(v) { return { value: v, cancelScheduledValues() {}, setValueAtTime(x) { this.value = x; }, linearRampToValueAtTime(x) { this.value = x; }, setTargetAtTime(x) { this.value = x; } }; }
function node(kind, extra) { return Object.assign({ kind, connect(o) { return o; }, disconnect() {} }, extra || {}); }
class FakeCtx { constructor() { this.state = "running"; this.destination = node("destination"); } get currentTime() { return clock; }
  createGain() { return node("gain", { gain: Param(1) }); } createAnalyser() { return node("analyser", { fftSize: 2048 }); }
  createDynamicsCompressor() { return node("comp", { threshold: Param(0), knee: Param(0), ratio: Param(1), attack: Param(0), release: Param(0) }); }
  createMediaElementSource(el) { return node("element", { el }); } resume() { return Promise.resolve(); } close() { return Promise.resolve(); } }
function makeAudio() { return { src: "", currentTime: 0, duration: NaN, paused: true, play() { this.paused = false; return Promise.resolve(); }, pause() { this.paused = true; }, addEventListener() {} }; }
const timers = { setInterval() { return 1; }, clearInterval() {}, setTimeout(f) { f(); return 0; }, clearTimeout() {} };
const p = V.create({ AudioContext: FakeCtx, makeAudio, timers });
p.set({ volume: 50, level: true }); p.play();
const g = p.graph(), out = {};
out.limiter = [g.nodes.limiter.threshold.value, g.nodes.limiter.ratio.value];
for (let i = 0; i < 40; i += 1) p.level(-20, 0.05);            // the track at the target: no change
out.steady = p.state().levelDb;
for (let i = 0; i < 6; i += 1) p.level(-8, 0.05);              // it swells 12 dB: down within 0.3 s
out.loud = p.state().levelDb; out.loudGain = +(20 * Math.log10(g.nodes.level.gain.value)).toFixed(1);
for (let i = 0; i < 200; i += 1) p.level(-40, 0.05);           // a long quiet part: boosted, at most +6 dB
out.quiet = p.state().levelDb;
for (let i = 0; i < 40; i += 1) p.level(-90, 0.05);            // a gap: held, no pumping
out.gap = p.state().levelDb;
p.set({ level: false }); out.off = [p.state().levelDb, g.nodes.limiter.ratio.value];
// mic guard: the mic hears the music at -38 dBFS, the ceiling is -50 → lowered until it isn't
let mic = -38, steps = 0;
while (steps < 100) { const gd = p.guard(mic, -50, 0.05); mic = -38 + gd; steps += 1; if (mic <= -50) break; }
out.guardDb = p.state().guardDb; out.guardSteps = steps; out.guardGain = +(20 * Math.log10(g.nodes.guard.gain.value)).toFixed(1);
for (let i = 0; i < 40; i += 1) p.guard(-60, -50, 0.05);       // quiet in the mic again: 2 s → back up 2 dB
out.back = p.state().guardDb;
console.log(JSON.stringify(out));
"""
    r = subprocess.run(["node", "-e", harness, str(LIVE_UI / "vibe-music.js")], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout.strip().splitlines()[-1])
    assert out["limiter"] == [-14, 20]
    assert out["steady"] == 0
    assert -12.5 <= out["loud"] <= -9 and out["loudGain"] == pytest.approx(out["loud"], abs=0.1)
    assert out["quiet"] == 6
    assert out["gap"] == out["quiet"] or abs(out["gap"] - out["quiet"]) < 1
    assert out["off"] == [0, 1]
    assert -12.5 <= out["guardDb"] <= -11.5 and out["guardSteps"] <= 25 and out["guardGain"] == pytest.approx(out["guardDb"], abs=0.2)
    assert out["back"] == pytest.approx(out["guardDb"] + 2, abs=0.2)


def test_studio_wires_even_volume_and_mic_guard():
    js = (LIVE_UI / "studio.js").read_text(encoding="utf-8")
    html = (LIVE_UI / "studio.html").read_text(encoding="utf-8")
    assert 'id="vibeLevel"' in html and 'id="vibeGuard"' in html and 'id="vibeAuto"' in html
    assert "vibe.guard(meter.musicDb" in js and "level: prefs.vibeLevel !== false" in js
    from khordegir import vibe_server as vs
    assert "dynaudnorm" in " ".join(vs.EVEN_VOLUME_AF) and "alimiter" in " ".join(vs.EVEN_VOLUME_AF)
