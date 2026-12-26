"""Offline English reader for 🔊 Read: the /live/tts endpoint (engine mocked; plus a real Piper synth when the model is
installed), `khordegir voices`, and the Studio's fallback to it (node harness over the read-aloud engine)."""
import io
import json
import shutil
import subprocess
import threading
import urllib.error
import urllib.parse
import urllib.request
import wave
from pathlib import Path

import pytest

from khordegir import offline_tts
from khordegir.live import LiveApp
from khordegir.project import PKG_DIR

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
LIVE_UI = PKG_DIR / "live_ui"
_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
needs_deck = pytest.mark.skipif(not (DECK / "video.yaml").is_file(), reason="deck not present")


def _wav(seconds=0.5, rate=16000):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(b"\0\0" * int(seconds * rate))
    return buf.getvalue()


@pytest.fixture(autouse=True)
def _no_natural_reader(monkeypatch, request):
    """The older tests are about Piper / espeak-ng: keep an installed kokoro-onnx out of them."""
    if "kokoro" not in request.node.name:
        monkeypatch.setenv("KHORDEGIR_NO_KOKORO", "1")


@pytest.fixture
def cache(tmp_path, monkeypatch):
    monkeypatch.setenv("KHORDEGIR_CACHE", str(tmp_path / "cache"))
    monkeypatch.delenv("KHORDEGIR_PIPER_MODEL", raising=False)
    monkeypatch.delenv("KHORDEGIR_PIPER_DIR", raising=False)
    return tmp_path / "cache"


@pytest.fixture
def server(tmp_path):
    if not (DECK / "video.yaml").is_file():
        pytest.skip("deck not present")
    proj = tmp_path / DECK.name
    shutil.copytree(DECK, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings"))
    srv = LiveApp(proj).make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def test_synth_caches_per_text_voice_and_rate(cache, monkeypatch):
    calls = []
    monkeypatch.setattr(offline_tts, "pick_engine", lambda download=True: "piper")
    monkeypatch.setattr(offline_tts, "_synth_piper", lambda text, rate: calls.append((text, rate)) or _wav())
    a, eng = offline_tts.synth("Hello  there.", 0.9)
    b, _ = offline_tts.synth("Hello there.", 0.9)  # same text after whitespace folding: cached
    offline_tts.synth("Hello there.", 1.1)        # other rate: synthesized again
    assert eng == "piper" and a == b and calls == [("Hello there.", 0.9), ("Hello there.", 1.1)]
    assert len(list((cache / "tts").glob("*.wav"))) == 2
    with pytest.raises(ValueError):
        offline_tts.synth("   ")


def test_no_engine_is_a_clear_error(cache, monkeypatch):
    monkeypatch.setattr(offline_tts, "piper_installed", lambda: False)
    monkeypatch.setattr(offline_tts, "espeak_bin", lambda: None)
    with pytest.raises(offline_tts.TTSUnavailable, match="pip install piper-tts"):
        offline_tts.synth("Hi.")
    st = offline_tts.status()
    assert st["engine"] is None and "voices --install" in st["hint"]


def test_espeak_fallback_when_piper_model_missing(cache, monkeypatch):
    monkeypatch.setattr(offline_tts, "piper_installed", lambda: True)
    monkeypatch.setattr(offline_tts, "install", lambda *a, **k: (_ for _ in ()).throw(OSError("blocked")))  # HF blocked
    monkeypatch.setattr(offline_tts, "espeak_bin", lambda: "/usr/bin/espeak-ng")
    monkeypatch.setattr(offline_tts, "_synth_espeak", lambda text, rate: _wav())
    assert offline_tts.synth("Hi.", 1.0)[1] == "espeak-ng"


def test_manual_drop_in_install(cache, tmp_path):
    src = tmp_path / "dl"; src.mkdir()
    (src / f"{offline_tts.VOICE}.onnx").write_bytes(b"x" * (2 << 20)); (src / f"{offline_tts.VOICE}.onnx.json").write_text("{}")
    dst = offline_tts.install(str(src), log=lambda *_: None)
    assert dst == cache / "piper" / f"{offline_tts.VOICE}.onnx" and offline_tts.model_ready()


def test_tts_endpoint_get_post_and_errors(server, cache, monkeypatch):
    monkeypatch.setattr(offline_tts, "pick_engine", lambda download=True: "piper")
    monkeypatch.setattr(offline_tts, "_synth_piper", lambda text, rate: _wav())
    r = _NOPROXY.open(server + "/live/tts?text=This%20is%20a%20test.&rate=0.9", timeout=10)
    assert r.headers["Content-Type"] == "audio/wav" and r.headers["X-TTS-Engine"] == "piper" and r.read()[:4] == b"RIFF"
    req = urllib.request.Request(server + "/tts", data=json.dumps({"text": "Hi.", "rate": 1}).encode(), headers={"Content-Type": "application/json"}, method="POST")
    assert _NOPROXY.open(req, timeout=10).read()[:4] == b"RIFF"
    with pytest.raises(urllib.error.HTTPError) as e:
        _NOPROXY.open(server + "/live/tts?text=", timeout=10)
    assert e.value.code == 400
    monkeypatch.setattr(offline_tts, "pick_engine", lambda download=True: (_ for _ in ()).throw(offline_tts.TTSUnavailable("pip install piper-tts")))
    with pytest.raises(urllib.error.HTTPError) as e:
        _NOPROXY.open(server + "/live/tts?text=Hi", timeout=10)
    body = json.loads(e.value.read())
    assert e.value.code == 503 and body["ok"] is False and "piper-tts" in body["hint"]
    st = json.loads(_NOPROXY.open(server + "/live/tts/status", timeout=10).read())
    assert {"engine", "model_ready", "piper", "hint"} <= set(st)


@pytest.mark.skipif(not (offline_tts.piper_installed() and offline_tts.model_ready()), reason="piper-tts or the voice model missing")
def test_real_piper_synthesis(tmp_path, monkeypatch):
    monkeypatch.setenv("KHORDEGIR_PIPER_MODEL", str(offline_tts.model_path()))
    monkeypatch.setenv("KHORDEGIR_CACHE", str(tmp_path))
    wav, eng = offline_tts.synth("This is how your slides will sound.", 1.0)
    with wave.open(io.BytesIO(wav)) as w:
        dur = w.getnframes() / w.getframerate()
    assert eng == "piper" and 1.0 < dur < 5.0


# ------------------------------------------------------------------ Studio: falls back to the offline voice
HARNESS = r"""
const els = {};
let spanObjs = [];
function spansOf(h) { const out = []; h.replace(/data-c="(\d+)" data-i="(\d+)"/g, (_, c, i) => { out.push({ c: +c, i: +i, classList: { toggle() {}, add() {}, remove() {} }, scrollIntoView() {} }); }); spanObjs = out; return out; }
function findSpan(q) { const m = /data-c="(\d+)"\]\[data-i="(\d+)"/.exec(q); return m ? spanObjs.find((s) => s.c === +m[1] && s.i === +m[2]) : null; }
const $ = (id) => els[id] || (els[id] = { id, innerHTML: "", textContent: "", value: "", scrollTop: 0, classList: { add() {}, remove() {}, toggle() {} },
  querySelectorAll: () => (id === "now" ? spansOf(els.now.innerHTML) : []), querySelector: (q) => findSpan(q) });
const document = { body: { classList: { add() {}, remove() {} } } };
const MODE = process.argv[1];
const spoken = [], fetched = [], played = [];
const voices = MODE === "novoices" ? [] : [{ name: "Google US English", lang: "en-US" }, { name: "Microsoft Aria Online (Natural)", lang: "en-US" }];
const window = { studio: {}, speechSynthesis: { getVoices: () => voices, cancel() {},
  speak(u) { spoken.push(u.voice && u.voice.name); setTimeout(() => u.onerror({ error: "synthesis-failed" }), 1); } } };
function SpeechSynthesisUtterance(t) { this.text = t; }
const fetch = async (url) => { fetched.push(decodeURIComponent(url)); if (MODE === "noengine" && url.includes("/live/tts?")) return { ok: false, status: 503, json: async () => ({ error: "no offline voice installed", hint: "pip install piper-tts" }) };
  return { ok: true, json: async () => ({ engine: "piper", model_ready: true }), blob: async () => ({ url }) }; };
URL.createObjectURL = (b) => "blob:" + b.url;
function Audio() { this.currentTime = 0; this.duration = 0; this.play = () => { played.push(this.src); setTimeout(() => { this.duration = 1; this.currentTime = 1; this.onended && this.onended(); }, 5); return Promise.resolve(); }; this.pause = () => {}; }
const esc = (t) => String(t), fmtSay = (t) => String(t);
let rec = null; const status = []; const setStatus = (m) => status.push(m);
let prefs = { readVoice: "", readRate: 0.85, readGap: 0, readStop: false };
const meta = { dir: "ltr" };
const beats = [{ say: "Three friends. One phone." }, { say: "Watch the room. (pause) Silence." }];
let state = { beat: 1, total: 2 }, reader = null;
const live = { go() { setTimeout(() => { state = { beat: state.beat + 1, total: 2 }; if (reader && state.beat !== reader.beat) { reader.beat = state.beat; reader.timer = setTimeout(readBeat, 1); } }, 1); } };
ENGINE
readStart(false);
setTimeout(() => console.log(JSON.stringify({ spoken, played, fetched, status, reading: !!reader, beat: state.beat,
  w: [ttsWordAt(["a", "bb", "cccccccc"], 0.1), ttsWordAt(["a", "bb", "cccccccc"], 0.9)] })), 1500);
"""


def _run(mode):
    if not shutil.which("node"):
        pytest.skip("node not installed")
    js = (LIVE_UI / "studio.js").read_text(encoding="utf-8")
    engine = js[js.index("  // ---------------------------------------------------------------- Read aloud"):js.index("  function toggleRecord() {")]
    a = js.index("  const CUE = ")  # the (pause) / [cue] parser the reader uses
    cues = js[a:js.index("\n", js.index("  const cueHtml", a)) + 1]
    engine = cues + "function save() {}\n" + engine
    r = subprocess.run(["node", "-e", HARNESS.replace("ENGINE", engine), mode], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_studio_falls_back_to_offline_voice_on_synthesis_failed():
    out = _run("fail")
    assert len(out["spoken"]) == 1  # one failure, then offline for the rest of the session
    texts = [urllib.parse.unquote(u.split("text=", 1)[1]) for u in out["played"]]
    assert texts == ["Three friends.", "One phone.", "Watch the room.", "Silence."]
    assert all("rate=0.85" in u for u in out["played"])
    assert any("offline Studio voice" in s for s in out["status"]) and not any("pick another voice" in s for s in out["status"])
    assert out["beat"] == 2 and out["reading"] is False and "Read to the end" in out["status"][-1]
    assert out["w"] == [0, 2]  # word highlight by timing, weighted by word length


def test_studio_reads_offline_when_browser_has_no_voices():
    out = _run("novoices")
    assert out["spoken"] == [] and len(out["played"]) == 4 and "Read to the end" in out["status"][-1]


def test_studio_explains_when_no_offline_engine():
    out = _run("noengine")
    assert out["reading"] is False and "pip install piper-tts" in out["status"][-1]


def test_offline_option_in_prefs_and_studio_js():
    js = (LIVE_UI / "studio.js").read_text(encoding="utf-8")
    assert 'Offline — Studio voice (English)' in js and '"/live/tts/status"' in js and "ttsFetch(nx.text" in js
    assert "if (reader) readStop(); // the computer's voice must never reach the take" in js
    assert subprocess.run(["node", "--check", str(LIVE_UI / "studio.js")]).returncode == 0 if shutil.which("node") else True


def test_voices_cli_reports_missing_engine(cache, monkeypatch, capsys):
    from khordegir.cli import main
    monkeypatch.setattr(offline_tts, "piper_installed", lambda: False)
    monkeypatch.setattr(offline_tts, "espeak_bin", lambda: None)
    assert main(["voices", "--install"]) == 1
    assert "pip install piper-tts" in capsys.readouterr().out


def test_kokoro_voice_and_speed_are_part_of_the_cache(cache, monkeypatch):
    calls = []
    monkeypatch.setattr(offline_tts, "pick_engine", lambda download=True: "kokoro")
    monkeypatch.setattr(offline_tts, "_synth_kokoro", lambda text, rate, voice: calls.append((rate, voice)) or _wav())
    offline_tts.synth("A quiet morning in Rome.", 1.0, voice="bm_george")
    offline_tts.synth("A quiet morning in Rome.", 1.0, voice="bm_george")    # cached
    offline_tts.synth("A quiet morning in Rome.", 1.0, voice="af_heart")     # other voice
    offline_tts.synth("A quiet morning in Rome.", 3.0, voice="nobody")       # clamped to 2×, unknown voice → default
    assert calls == [(1.0, "bm_george"), (1.0, "af_heart"), (2.0, "af_heart")]


def test_status_prefers_the_natural_reader_kokoro(cache, monkeypatch):
    monkeypatch.setattr(offline_tts, "kokoro_installed", lambda: True)
    monkeypatch.setattr(offline_tts, "kokoro_ready", lambda: True)
    st = offline_tts.status()
    assert st["engine"] == "kokoro" and st["rate_max"] == 2.0 and any(v["id"] == "af_heart" for v in st["voices"])
    monkeypatch.setattr(offline_tts, "kokoro_ready", lambda: False)
    monkeypatch.setattr(offline_tts, "piper_installed", lambda: True)
    monkeypatch.setattr(offline_tts, "model_ready", lambda: True)
    st = offline_tts.status()
    assert st["engine"] == "piper" and "natural" in st["hint"]


@pytest.mark.skipif(not offline_tts.kokoro_installed(), reason="kokoro-onnx not installed")
def test_real_kokoro_synth_when_the_model_is_there(tmp_path, monkeypatch):
    import os
    src = os.environ.get("KHORDEGIR_KOKORO_TEST_DIR")
    if not src or not all((Path(src) / f).is_file() for f in offline_tts.KOKORO_FILES):
        pytest.skip("no Kokoro model (set KHORDEGIR_KOKORO_TEST_DIR)")
    monkeypatch.setenv("KHORDEGIR_KOKORO_DIR", src)
    monkeypatch.setenv("KHORDEGIR_CACHE", str(tmp_path))
    offline_tts.reset()
    slow, eng = offline_tts.synth("The house was still dark, and outside a cart rolled over the stones.", 0.8, use_cache=False)
    fast, _ = offline_tts.synth("The house was still dark, and outside a cart rolled over the stones.", 1.6, use_cache=False)
    dur = lambda b: (lambda w: w.getnframes() / w.getframerate())(wave.open(io.BytesIO(b)))
    assert eng == "kokoro" and dur(slow) > 1.6 * dur(fast) * 0.9 and dur(fast) > 1.0
