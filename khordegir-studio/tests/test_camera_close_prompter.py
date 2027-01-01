"""Camera-close prompter — the offline recogniser backend (prompter_asr.py) and its /live/asr/* routes.

* status(): Vosk + a model → "vosk"; no Vosk / no model / switched off → engine None with a reason (the page then falls
  back to the voice-activity pacer); faster-whisper only when its model is already cached (never downloads);
* the script vocabulary (the Vosk grammar): cues dropped, numbers spelled like prompter-align.js, hyphens split,
  Persian normalised;
* sessions with a fake Vosk: the grammar is the script's words + [unk], finals and partials come back as words, CPU
  and audio seconds are counted, a recogniser that refuses the grammar recognises freely, a broken one → fallback;
* the routes: status picks the language from the beats, start / feed / stop, an unknown session → 404;
* with the real Vosk + the small English model installed (KHORDEGIR_VOSK_MODEL), a spoken sample is recognised.
"""
import json
import sys
import threading
import types
import urllib.error
import urllib.request

import pytest

from khordegir import prompter_asr as pa

_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class _FakeRec:
    made = []

    def __init__(self, model, rate, grammar=None):
        if grammar is not None and getattr(model, "refuse_grammar", False):
            raise RuntimeError("grammar not supported by this model")
        self.model, self.rate, self.grammar = model, rate, grammar
        self.script = list(model.script)
        _FakeRec.made.append(self)
        self._last = ""

    def AcceptWaveform(self, data):
        step = self.script.pop(0) if self.script else ("partial", "")
        self._kind, self._last = step
        return self._kind == "final"

    def Result(self):
        return json.dumps({"text": self._last})

    def PartialResult(self):
        return json.dumps({"partial": self._last})


class _FakeModel:
    script = []
    refuse_grammar = False

    def __init__(self, path):
        self.path = path


@pytest.fixture
def fake_vosk(monkeypatch, tmp_path):
    mod = types.SimpleNamespace(Model=_FakeModel, KaldiRecognizer=_FakeRec, SetLogLevel=lambda n: None)
    monkeypatch.setitem(sys.modules, "vosk", mod)
    model = tmp_path / "vosk-model-small-en-us-0.15"
    model.mkdir()
    monkeypatch.setenv("KHORDEGIR_VOSK_MODEL", str(model))
    monkeypatch.delenv("KHORDEGIR_ASR_OFF", raising=False)
    monkeypatch.setattr(pa, "_MODELS", {})
    _FakeRec.made = []
    _FakeModel.script = []
    _FakeModel.refuse_grammar = False
    return model


@pytest.fixture
def no_engine(monkeypatch, tmp_path):
    monkeypatch.delenv("KHORDEGIR_VOSK_MODEL", raising=False)
    monkeypatch.setenv("KHORDEGIR_CONFIG_DIR", str(tmp_path / "cfg"))
    monkeypatch.setattr(pa, "_have", lambda m: False)


def test_status_without_a_recogniser_falls_back(no_engine):
    st = pa.status("en")
    assert st["engine"] is None
    assert "pip install vosk" in st["reason"]
    assert st["install"] == "python3 -m khordegir prompter-model --install"
    assert pa.status("fa")["install"].endswith("--lang fa")
    r = pa.start(["Hello there."], "en")
    assert r["ok"] is False and r["engine"] is None and r["reason"]


def test_status_vosk_but_no_model(monkeypatch, tmp_path):
    monkeypatch.delenv("KHORDEGIR_VOSK_MODEL", raising=False)
    monkeypatch.setenv("KHORDEGIR_CONFIG_DIR", str(tmp_path / "cfg"))
    monkeypatch.setattr(pa, "_have", lambda m: m == "vosk")
    st = pa.status("en")
    assert st["engine"] is None and "no offline speech model for English" in st["reason"]
    # installed into the config folder → found
    (tmp_path / "cfg" / "models" / "vosk" / "vosk-model-small-en-us-0.15").mkdir(parents=True)
    st = pa.status("en")
    assert st["engine"] == "vosk" and st["model"].endswith("vosk-model-small-en-us-0.15")
    assert pa.status("fa")["engine"] is None                         # no Persian model
    (tmp_path / "cfg" / "models" / "vosk" / "vosk-model-small-fa-0.42").mkdir(parents=True)
    assert pa.status("fa")["model"].endswith("vosk-model-small-fa-0.42")


def test_switched_off(fake_vosk, monkeypatch):
    monkeypatch.setenv("KHORDEGIR_ASR_OFF", "1")
    assert pa.status("en")["engine"] is None


def test_whisper_only_when_cached(monkeypatch, tmp_path):
    monkeypatch.delenv("KHORDEGIR_VOSK_MODEL", raising=False)
    monkeypatch.setenv("KHORDEGIR_CONFIG_DIR", str(tmp_path / "cfg"))
    monkeypatch.setenv("HF_HOME", str(tmp_path / "hf"))
    monkeypatch.setattr(pa, "_have", lambda m: m == "faster_whisper")
    assert pa.status("en")["engine"] is None                         # not downloaded: never fetched here
    (tmp_path / "hf" / "hub" / "models--Systran--faster-whisper-tiny.en").mkdir(parents=True)
    assert pa.status("en")["engine"] == "whisper"
    assert pa.status("fa")["engine"] is None                         # tiny.en is English only


def test_vocabulary():
    v = pa.vocabulary(["In 1941 the city of Edo [pause 1s] had thirty-four gates.", "The city's gates (pause) {ssml}"], "en")
    assert v[:5] == ["in", "nineteen", "forty", "one", "the"]
    assert "thirty" in v and "four" in v and "thirtyfour" not in v
    assert "pause" not in v and "ssml" not in v and "1s" not in v
    assert "city's" in v and v.count("the") == 1
    fa = pa.vocabulary(["مي‌روم به كتابخانه در ۱۳۲۰"], "fa")
    assert fa == ["میروم", "به", "کتابخانه", "در", "1320"]
    assert pa.lang_of("چرا روم سقوط کرد؟") == "fa" and pa.lang_of("Why did Rome fall?") == "en"


def test_session_with_grammar_partials_and_finals(fake_vosk):
    _FakeModel.script = [("partial", "the city"), ("partial", "the city of [unk]"), ("final", "the city of edo"), ("partial", "")]
    r = pa.start(["The city of Edo.", "Had a million people."], "en")
    assert r["ok"] and r["engine"] == "vosk" and r["grammar"] is True
    g = json.loads(_FakeRec.made[-1].grammar)
    assert g[-1] == "[unk]" and "edo" in g and "million" in g
    sid = r["id"]
    chunk = b"\x00\x00" * 4000   # 0.25 s
    assert pa.feed(sid, chunk) == {"ok": True, "final": [], "partial": ["the", "city"]}
    assert pa.feed(sid, chunk)["partial"] == ["the", "city", "of"]      # [unk] is dropped
    out = pa.feed(sid, chunk)
    assert out["final"] == ["the", "city", "of", "edo"] and out["partial"] == []
    info = pa.stop(sid)
    assert info["audioSec"] == pytest.approx(0.75, abs=0.01) and info["cpuSec"] >= 0
    with pytest.raises(KeyError):
        pa.feed(sid, chunk)


def test_grammar_refused_recognises_freely(fake_vosk):
    _FakeModel.refuse_grammar = True
    r = pa.start(["Big model, no grammar."], "en")
    assert r["ok"] and r["grammar"] is False and _FakeRec.made[-1].grammar is None
    pa.stop(r["id"])
    r = pa.start(["x"], "en", grammar=False)
    assert r["ok"] and r["grammar"] is False
    pa.stop(r["id"])


def test_broken_recogniser_falls_back(fake_vosk, monkeypatch):
    def boom(path):
        raise OSError("model folder damaged")
    monkeypatch.setattr(sys.modules["vosk"], "Model", boom)
    r = pa.start(["Hello."], "en")
    assert r["ok"] is False and r["engine"] is None and "damaged" in r["reason"]


def test_odd_and_oversized_chunks(fake_vosk):
    r = pa.start(["Hello."], "en")
    s = pa._SESSIONS[r["id"]]
    pa.feed(r["id"], b"\x01\x02\x03")                                  # odd byte count: trimmed
    pa.feed(r["id"], b"\x00" * (pa.MAX_CHUNK * 3))                     # capped at 5 s
    assert s.audio == pytest.approx(1 / pa.RATE + 5, abs=0.01)
    pa.stop(r["id"])


def test_idle_sessions_expire(fake_vosk, monkeypatch):
    r = pa.start(["Hello."], "en")
    pa._SESSIONS[r["id"]].last -= pa.IDLE_SEC + 5
    r2 = pa.start(["Hello."], "en")
    assert r["id"] not in pa._SESSIONS and r2["id"] in pa._SESSIONS
    pa.stop(r2["id"])


def _serve(tmp_path, say):
    from khordegir.live import LiveApp
    proj = tmp_path / "p"
    proj.mkdir()
    (proj / "video.yaml").write_text("title: t\nslides:\n" + "".join(f"  - say: {s}\n" for s in say), encoding="utf-8")
    srv = LiveApp(proj).make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def _post(url, data=b"", ctype="application/octet-stream"):
    req = urllib.request.Request(url, data=data, headers={"Content-Type": ctype})
    try:
        with _NOPROXY.open(req, timeout=20) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def _get(url):
    with _NOPROXY.open(url, timeout=20) as r:
        return json.loads(r.read())


def test_routes_fall_back_without_a_model(tmp_path, no_engine):
    srv, base = _serve(tmp_path, ["چرا روم سقوط کرد؟", "مردم به بازار رفتند."])
    try:
        st = _get(base + "/live/asr/status")
        assert st["lang"] == "fa" and st["engine"] is None and st["reason"]
        assert _get(base + "/live/asr/status?lang=en")["lang"] == "en"
        code, r = _post(base + "/live/asr/start", b"{}", "application/json")
        assert code == 200 and r["ok"] is False
        code, r = _post(base + "/live/asr/feed?id=nope", b"\x00\x00" * 100)
        assert code == 404 and r["gone"] is True
    finally:
        srv.shutdown()


def test_routes_start_feed_stop(tmp_path, fake_vosk):
    _FakeModel.script = [("partial", "rome had"), ("final", "rome had a million people")]
    srv, base = _serve(tmp_path, ["Rome had a million people.", "The roads were paved."])
    try:
        assert _get(base + "/live/asr/status")["engine"] == "vosk"
        code, r = _post(base + "/live/asr/start", json.dumps({"lang": "en"}).encode(), "application/json")
        assert code == 200 and r["ok"] and r["grammar"]
        g = json.loads(_FakeRec.made[-1].grammar)
        assert "paved" in g and "rome" in g                                  # the whole script is the grammar
        sid = r["id"]
        code, out = _post(base + f"/live/asr/feed?id={sid}", b"\x00\x00" * 4000)
        assert code == 200 and out["partial"] == ["rome", "had"]
        code, out = _post(base + f"/live/asr/feed?id={sid}", b"\x00\x00" * 4000)
        assert out["final"] == ["rome", "had", "a", "million", "people"]
        code, info = _post(base + "/live/asr/stop", json.dumps({"id": sid}).encode(), "application/json")
        assert code == 200 and info["audioSec"] == pytest.approx(0.5, abs=0.01)
        code, out = _post(base + f"/live/asr/feed?id={sid}", b"\x00\x00")
        assert code == 404
    finally:
        srv.shutdown()


def _real_model():
    import os
    from pathlib import Path
    try:
        import vosk  # noqa: F401
    except Exception:
        return None
    p = os.environ.get("KHORDEGIR_VOSK_MODEL")
    return Path(p) if p and Path(p).is_dir() else None


@pytest.mark.skipif(_real_model() is None, reason="real Vosk + KHORDEGIR_VOSK_MODEL not available")
def test_real_vosk_recognises_digits(tmp_path):
    """The Vosk sample (a voice saying digits) through the real recogniser, with the script as grammar."""
    import os
    from pathlib import Path
    wav = Path(os.environ.get("KHORDEGIR_VOSK_TEST_WAV", "/tmp/vtest.wav"))
    if not wav.is_file():
        pytest.skip("no test wav")
    import wave
    w = wave.open(str(wav))
    data = w.readframes(w.getnframes())
    pa._MODELS.clear()
    r = pa.start(["one zero zero zero one", "nine oh two one oh zero one eight zero three"], "en")
    assert r["ok"] and r["grammar"]
    heard, last = [], []
    for i in range(0, len(data), 8000):
        o = pa.feed(r["id"], data[i:i + 8000])
        heard += o["final"]
        last = o["partial"]
    info = pa.stop(r["id"])
    words = heard + last
    assert words[:5] == ["one", "zero", "zero", "zero", "one"] and words[-3:] == ["eight", "zero", "three"]
    assert info["cpuPct"] is not None and info["cpuPct"] < 50
