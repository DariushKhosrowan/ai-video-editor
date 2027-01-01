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


# ------------------------------------------------------------------ in the Studio (headless Chromium, fake mic)
import os  # noqa: E402
import re  # noqa: E402
import time  # noqa: E402

try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
needs_pw = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
FAKE_MEDIA = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required", "--no-proxy-server"]
_NET = re.compile(r"Failed to load resource|net::ERR_|fonts\.googleapis|407")
SAY = ["In 1941 the city of Edo had a million people. The roads were paved with stone and the markets never slept. "
       "Nobody knew the real reason the empire fell. And then the letters arrived from the coast.",
       "But the letters tell a different story."]


def _studio(pw, base, init=None):
    b = pw.chromium.launch(args=FAKE_MEDIA)
    ctx = b.new_context(viewport={"width": 1400, "height": 860}, permissions=["microphone"])
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
    pg.on("console", lambda m: m.type == "error" and not _NET.search(m.text) and errs.append(f"console: {m.text[:300]}"))
    if init:
        pg.add_init_script("localStorage.setItem('khordegir_studio_prefs', JSON.stringify(%s))" % json.dumps(init))
    pg.goto(base + "/studio", wait_until="domcontentloaded")
    pg.wait_for_function("() => window.studio && studio.ready && studio.beat === 1 && !!window.KhCamClose", timeout=40000)
    return b, pg, errs


def _st(pg):
    return pg.evaluate("KhCamClose.state()")


def _until(pg, js, timeout=10000):
    pg.wait_for_function(js, timeout=timeout)


@needs_pw
def test_strip_docks_at_the_top_and_hides_the_chrome(tmp_path, no_engine):
    srv, base = _serve(tmp_path, SAY)
    try:
        with sync_playwright() as pw:
            b, pg, errs = _studio(pw, base)
            assert pg.is_visible("#menubar") and not _st(pg)["on"]
            pg.keyboard.press("c")
            _until(pg, "KhCamClose.state().on && KhCamClose.state().mode !== 'starting'")
            geo = pg.evaluate("""(() => { const r = (id) => document.getElementById(id).getBoundingClientRect();
              return { strip: r('ccStrip'), stage: r('stageBox'), ctl: r('controls'), menu: getComputedStyle(document.getElementById('menubar')).display,
                       prompter: getComputedStyle(document.getElementById('prompterArea')).display, vw: innerWidth, vh: innerHeight }; })()""")
            assert geo["menu"] == "none" and geo["prompter"] == "none"           # no top chrome, the old prompter is gone
            assert geo["strip"]["top"] == 0 and abs(geo["strip"]["width"] - geo["vw"] / 2) < 2  # top edge, v2 default 50 % wide
            assert abs(geo["strip"]["left"] + geo["strip"]["width"] / 2 - geo["vw"] / 2) <= 2      # always centred
            assert 100 < geo["strip"]["height"] < 200                             # 3 lines of 40 px
            assert geo["stage"]["top"] >= geo["strip"]["bottom"] - 1              # the stage is never under the strip
            assert geo["ctl"]["right"] > geo["vw"] - 30 and geo["ctl"]["bottom"] > geo["vh"] - 30 and geo["ctl"]["width"] < 600  # a pill, bottom-right
            st = _st(pg)
            assert st["mode"] == "pace" and "pip install vosk" in st["reason"]    # no recogniser → voice pace (layer 1)
            assert st["status"] == "Fallback: voice level" and pg.is_visible("#ccStatus")   # v2: never a silent fallback
            assert st["lines"] >= 3 and st["words"] > 20
            # the first line of the beat is at the top of the strip
            assert pg.evaluate("document.querySelector('#ccText .ccw').getBoundingClientRect().top") < 20
            # keys: ↓ one line on, the beat stays; Space pauses; + faster; D / U pedal
            pg.keyboard.press("ArrowDown")
            _until(pg, "KhCamClose.state().line === 1")
            assert pg.evaluate("studio.beat") == 1
            _until(pg, "KhCamClose.state().scroll > 30")                            # line 2 is now pinned at the top
            pg.keyboard.press("ArrowUp"); _until(pg, "KhCamClose.state().line === 0")
            pg.keyboard.press("d"); _until(pg, "KhCamClose.state().line === 1")
            pg.keyboard.press("u"); _until(pg, "KhCamClose.state().line === 0")
            pg.keyboard.press("Space")
            assert _st(pg)["paused"] and pg.evaluate("studio.beat") == 1
            assert "paused" in pg.inner_text("#ccModeChip")
            pg.keyboard.press("Space"); assert not _st(pg)["paused"]
            w0 = _st(pg)["wpm"]
            pg.keyboard.press("+"); assert _st(pg)["wpm"] == w0 + 10 and pg.evaluate("studio.prefs().ccWpm") == w0 + 10
            pg.keyboard.press("-"); pg.keyboard.press("-"); assert _st(pg)["wpm"] == w0 - 10
            # the mouse wheel over the strip jumps lines
            pg.mouse.move(700, 60); pg.mouse.wheel(0, 120); _until(pg, "KhCamClose.state().line === 1")
            # → still changes the beat; the strip follows it, back to its first line
            pg.keyboard.press("ArrowRight"); _until(pg, "studio.beat === 2 && KhCamClose.state().beat === 2")
            assert _st(pg)["pos"] < 1 and "letters tell" in pg.text_content("#ccText")
            # V: voice follow (none here) → pace → manual → …
            pg.keyboard.press("v"); _until(pg, "KhCamClose.state().mode === 'manual'")
            pg.keyboard.press("v"); _until(pg, "KhCamClose.state().mode !== 'manual' && KhCamClose.state().mode !== 'starting'")
            # settings: width, size, lines — applied and kept in the prefs
            pg.click("#ccMore"); assert pg.is_visible("#ccPanel")
            pg.evaluate("""(() => { const set = (id, v) => { const e = document.getElementById(id); e.value = v; e.dispatchEvent(new Event('input')); };
              set('ccW', 60); set('ccF', 30); set('ccL', 2); })()""")
            time.sleep(0.3)
            geo = pg.evaluate("document.getElementById('ccStrip').getBoundingClientRect().toJSON()")
            assert abs(geo["width"] - 0.6 * 1400) < 3 and abs(geo["left"] - 0.2 * 1400) < 3 and geo["top"] == 0   # centred
            assert 70 < geo["height"] < 85                                            # 2 lines of 30 px
            p = pg.evaluate("studio.prefs()")
            assert (p["ccWidth"], p["ccFs"], p["ccLines"]) == (60, 30, 2)
            _until(pg, "(async () => { const r = await (await fetch('/live/prefs')).json(); return (r.prefs || r).ccWidth === 60; })()", 8000)
            pg.keyboard.press("Escape"); assert pg.is_hidden("#ccPanel") and _st(pg)["on"]   # Esc closes the panel first
            # mouse to the top edge: the menu bar comes back for a moment
            pg.mouse.move(700, 1); time.sleep(0.6)
            assert pg.evaluate("document.body.classList.contains('cc-reveal')") and pg.is_visible("#menubar")
            pg.mouse.move(700, 500)
            # Esc leaves: everything back
            pg.keyboard.press("Escape")
            assert not _st(pg)["on"] and pg.is_visible("#menubar") and pg.is_visible("#prompterArea")
            assert pg.evaluate("getComputedStyle(document.getElementById('controls')).position") != "fixed"
            # keys are the Studio's again: ↓ = next beat
            pg.keyboard.press("ArrowLeft"); _until(pg, "studio.beat === 1")
            assert not errs, errs
            b.close()
    finally:
        srv.shutdown()


@needs_pw
def test_voice_follow_through_the_offline_recogniser(tmp_path, fake_vosk):
    # the fake recogniser "hears" the first sentence over the first posts, then a skip ahead to "never slept"
    words = "in nineteen forty one the city of edo had a million people".split()
    _FakeModel.script = [("partial", " ".join(words[:k])) for k in range(2, len(words) + 1)] + [("final", " ".join(words))] \
        + [("partial", "and the markets never slept")] * 400
    srv, base = _serve(tmp_path, SAY)
    try:
        with sync_playwright() as pw:
            b, pg, errs = _studio(pw, base)
            pg.keyboard.press("c")
            _until(pg, "KhCamClose.state().mode === 'follow' && KhCamClose.state().asr === 'vosk'", 15000)
            g = json.loads(_FakeRec.made[-1].grammar)
            assert "edo" in g and "letters" in g and g[-1] == "[unk]"
            # real path: mic → worklet (16 kHz PCM) → POST /live/asr/feed → words → matcher → the strip
            _until(pg, "KhCamClose.state().stats.posts >= 3", 15000)
            _until(pg, "KhCamClose.state().asrPos >= 14", 20000)
            st = _st(pg)
            assert st["pos"] >= 14 and st["line"] >= 1
            slept = pg.evaluate("(() => { const c = document.querySelector('#ccText .ccw.cur'); return c ? c.textContent : ''; })()")
            assert slept.startswith("Nobody")                                      # the next word to say is highlighted
            assert pg.evaluate("[...document.querySelectorAll('#ccText .ccw.done')].map(e => e.textContent).join(' ')").endswith("never slept.")
            # leaving stops the session on the server (CPU counted there)
            pg.keyboard.press("Escape")
            _until(pg, "!!KhCamClose.state().lastAsr", 8000)
            la = _st(pg)["lastAsr"]
            assert la["audioSec"] > 0.5 and la["engine"] == "vosk"
            assert not pa._SESSIONS
            assert not errs, errs
            b.close()
    finally:
        srv.shutdown()


@needs_pw
def test_matcher_in_the_page_and_recogniser_failure_falls_back(tmp_path, fake_vosk, monkeypatch):
    _FakeModel.script = []
    srv, base = _serve(tmp_path, SAY)
    try:
        with sync_playwright() as pw:
            b, pg, errs = _studio(pw, base)
            pg.keyboard.press("c")
            _until(pg, "KhCamClose.state().mode === 'follow'", 15000)
            pg.evaluate("KhCamClose._hear([], 'the roads were paved with stone'.split(' '))")   # he starts mid-way
            assert _st(pg)["pos"] == 18
            pg.evaluate("KhCamClose._hear([], 'the roads were paved with stone um and the markets'.split(' '))")  # ad-lib
            assert _st(pg)["pos"] == 21
            pg.evaluate("KhCamClose._hear(['the','roads','were','paved','with','stone','um','and','the','markets'], [])")
            pg.evaluate("KhCamClose._hear([], 'sorry the roads were paved'.split(' '))")          # re-reads the line
            assert _st(pg)["pos"] == 16
            # the recogniser breaks mid-take → voice pace, said in the strip
            def boom(self, pcm):
                raise RuntimeError("decoder crashed")
            monkeypatch.setattr(pa.Session, "_feed_vosk", boom)
            _until(pg, "KhCamClose.state().mode === 'pace'", 20000)
            assert "decoder crashed" in _st(pg)["reason"]
            assert not errs, errs
            b.close()
    finally:
        srv.shutdown()


@needs_pw
def test_on_by_itself_for_a_take_and_off_after(tmp_path, no_engine):
    srv, base = _serve(tmp_path, SAY)
    try:
        with sync_playwright() as pw:
            b, pg, errs = _studio(pw, base, {"source": "voice", "countdown": 1, "cam": False, "ccAutoInTests": True})
            pg.keyboard.press("r")
            _until(pg, "KhCamClose.state().on && studio.countingDown", 15000)
            st = _st(pg)
            assert st["auto"] and not st["running"] and st["pos"] == 0             # docked during the countdown, still
            assert pg.evaluate("getComputedStyle(document.getElementById('menubar')).display") == "none"
            _until(pg, "!!studio.rec && KhCamClose.state().running", 20000)
            # the record controls are still there (a pill): K pauses the take and the scroll
            pg.keyboard.press("k"); _until(pg, "KhCamClose.state().paused")
            pg.keyboard.press("k"); _until(pg, "!KhCamClose.state().paused")
            time.sleep(0.5)
            pg.click("#bRecord")                                                  # stop from the pill
            _until(pg, "window.studio.saved >= 1", 30000)
            _until(pg, "!KhCamClose.state().on")
            assert pg.is_visible("#menubar")
            # switched off in the strip's settings → a take keeps the classic layout
            pg.evaluate("studio.prefs().ccAuto = false")
            pg.keyboard.press("r"); _until(pg, "!!studio.rec", 20000)
            assert not _st(pg)["on"]
            pg.keyboard.press("r"); _until(pg, "window.studio.saved >= 2", 30000)
            assert not errs, errs
            b.close()
    finally:
        srv.shutdown()


@needs_pw
def test_v2_reverse_flow_current_line_on_top_past_lines_below(tmp_path, no_engine):
    """v2 default layout: the current line is the top block (nearest the lens), spoken lines stack below it newest first,
    dimmed by age down to 40 %, never removed instantly; a re-read brings a line back to the top; Classic still works."""
    srv, base = _serve(tmp_path, SAY)
    try:
        with sync_playwright() as pw:
            b, pg, errs = _studio(pw, base, init={"ccLines": 5, "ccFs": 24, "ccWidth": 30, "ccV2": 1})
            pg.keyboard.press("c")
            _until(pg, "KhCamClose.state().on && KhCamClose.state().mode !== 'starting'")
            st = _st(pg)
            assert st["layout"] == "reverse" and st["lines"] >= 6
            assert pg.evaluate("document.body.classList.contains('cc-rev')")
            assert [r["i"] for r in st["flow"]] == [0] and not st["flow"][0]["past"]
            for _ in range(5):
                pg.keyboard.press("ArrowDown")
            _until(pg, "KhCamClose.state().line === 5")
            fl = _st(pg)["flow"]
            assert [r["i"] for r in fl] == [5, 4, 3, 2, 1]                      # current on top, then newest past first
            ops = [r["opacity"] for r in fl]
            assert ops[0] == 1 and ops == sorted(ops, reverse=True) and min(ops) >= 0.4
            # on screen: the current block is the top one, the past ones below it
            time.sleep(0.6)                                                        # let the .45 s fade / height transition settle
            tops = pg.evaluate("""(() => { const bs = [...document.querySelectorAll('#ccFlow .ccl.show')];
              return bs.map(b => ({ top: b.getBoundingClientRect().top, past: b.classList.contains('past') })); })()""")
            cur_top = [t["top"] for t in tops if not t["past"]][0]
            assert all(t["top"] > cur_top for t in tops if t["past"])
            # line 0 was pushed past the 4-line limit: it fades out (opacity transition), it is not yanked from the DOM
            assert pg.evaluate("document.querySelectorAll('#ccFlow .ccl')[0].isConnected")
            # re-read: one line back → line 4 is current (top) again
            pg.keyboard.press("ArrowUp"); _until(pg, "KhCamClose.state().line === 4")
            assert [r["i"] for r in _st(pg)["flow"]] == [4, 3, 2, 1, 0]
            # Classic scroll option
            pg.evaluate("(() => { const e = document.getElementById('ccY'); e.value = 'classic'; e.dispatchEvent(new Event('change')); })()")
            assert _st(pg)["layout"] == "classic" and not pg.evaluate("document.body.classList.contains('cc-rev')")
            assert pg.evaluate("studio.prefs().ccLayout") == "classic"
            assert not errs, errs
            b.close()
    finally:
        srv.shutdown()


@needs_pw
def test_v2_voice_follow_toggle_and_auto_next_slide(tmp_path, fake_vosk):
    """v2: Voice follow is on by default with a visible 🎙 toggle; once the beat's final words are matched the Studio goes
    to the next beat after a short grace, never mid-beat on a pause; toggling Voice follow off falls back to voice pace."""
    _FakeModel.script = []
    srv, base = _serve(tmp_path, SAY)
    try:
        with sync_playwright() as pw:
            b, pg, errs = _studio(pw, base)
            pg.keyboard.press("c")
            _until(pg, "KhCamClose.state().mode === 'follow'", 15000)
            st = _st(pg)
            assert st["voice"] and st["autoNext"] and st["running"] and st["status"] == "Listening ●"
            assert pg.get_attribute("#ccVoiceBtn", "aria-pressed") == "true" and "Voice follow" in pg.inner_text("#ccVoiceBtn")
            # mid-beat, then silence: no advance
            pg.evaluate("KhCamClose._hear(['nobody','knew','the','real','reason','the','empire','fell'], [])")
            time.sleep(1.2)
            assert pg.evaluate("studio.beat") == 1 and _st(pg)["pos"] < _st(pg)["words"]
            # the last sentence spoken → next beat after the grace
            pg.evaluate("KhCamClose._hear(['and','then','the','letters','arrived','from','the','coast'], [])")
            assert _st(pg)["asrPos"] == _st(pg)["words"] and pg.evaluate("studio.beat") == 1   # not instantly
            _until(pg, "studio.beat === 2 && KhCamClose.state().beat === 2", 4000)
            assert _st(pg)["stats"]["autoNext"] == 1
            # the toggle off → voice pace, saved
            pg.click("#ccVoiceBtn")
            _until(pg, "KhCamClose.state().mode === 'pace'", 10000)
            assert not _st(pg)["voice"] and pg.evaluate("studio.prefs().ccVoice") is False and _st(pg)["status"] == "Voice level"
            assert pg.get_attribute("#ccVoiceBtn", "aria-pressed") == "false"
            pg.click("#ccVoiceBtn")
            _until(pg, "KhCamClose.state().mode === 'follow'", 15000)
            assert not errs, errs
            b.close()
    finally:
        srv.shutdown()


@needs_pw
def test_v2_slide_preview_is_a_corner_thumbnail_while_recording(tmp_path, no_engine):
    """v2: during a take the slide/screen preview shrinks to a ~160 px bottom-left thumbnail (click: bigger for a moment),
    and comes back when the take stops; never when the take crops this tab to the stage."""
    srv, base = _serve(tmp_path, SAY)
    try:
        with sync_playwright() as pw:
            b, pg, errs = _studio(pw, base, {"source": "voice", "countdown": 1, "cam": False, "ccAutoInTests": True})
            big = pg.evaluate("document.getElementById('stageBox').getBoundingClientRect().width")
            assert big > 400
            pg.keyboard.press("r")
            _until(pg, "!!studio.rec && KhCamClose.state().running", 20000)
            _until(pg, "KhCamClose.state().thumb")
            time.sleep(0.4)
            r = pg.evaluate("document.getElementById('stageBox').getBoundingClientRect().toJSON()")
            vh = pg.evaluate("innerHeight")
            assert abs(r["width"] - 160) < 4 and r["left"] < 20 and r["bottom"] > vh - 20   # small, bottom-left
            pg.click("#stageBox"); time.sleep(0.4)
            assert pg.evaluate("document.body.classList.contains('cc-big')")
            assert pg.evaluate("document.getElementById('stageBox').getBoundingClientRect().width") > 400
            pg.click("#bRecord")
            _until(pg, "window.studio.saved >= 1", 30000)
            _until(pg, "!document.body.classList.contains('cc-rec')")
            assert abs(pg.evaluate("document.getElementById('stageBox').getBoundingClientRect().width") - big) < 4
            assert pg.evaluate("studio.stageCaptured()") is False                 # voice-only source: nothing crops the tab
            assert not errs, errs
            b.close()
    finally:
        srv.shutdown()


@needs_pw
def test_v2_mic_meter_word_glow_and_stall_resync_chip(tmp_path, fake_vosk):
    """v2 P6/P9: a live mic level meter on the strip; words the recogniser matches glow briefly; when he speaks and the
    recogniser matches nothing for 2 s the chip says "Recogniser stalled — resyncing", and 3 consecutive script words
    anywhere in the beat (even beyond the matcher's window) re-place the prompter and clear the chip."""
    _FakeModel.script = []                     # the recogniser hears nothing at all
    srv, base = _serve(tmp_path, SAY)
    try:
        with sync_playwright() as pw:
            b, pg, errs = _studio(pw, base)
            pg.keyboard.press("c")
            _until(pg, "KhCamClose.state().mode === 'follow'", 15000)
            assert pg.is_visible("#ccMeter")
            time.sleep(1.6)                    # the pacer's noise floor calibrates on the quiet room first
            # he talks (loud frames 50×/s) and nothing is recognised → stalled chip within ~2 s
            pg.evaluate("window._talk = setInterval(() => KhCamClose._frame(-8, 0.02), 20)")
            _until(pg, "KhCamClose.state().meter > 60", 3000)
            _until(pg, "KhCamClose.state().stalled && KhCamClose.state().status.startsWith('Recogniser stalled')", 6000)
            assert pg.get_attribute("#ccStatus", "class") == "warn"
            # a run of consecutive script words far ahead → re-placed (window or resyncStep — the beyond-window case is in
            # test_prompter_flow_v2.py), glow, chip back to Listening
            pg.evaluate("KhCamClose._hear(['nobody','knew','the','real','reason'], [])")
            st = _st(pg)
            assert st["asrPos"] >= 24 and st["stats"]["moves"] + st["stats"].get("resyncs", 0) >= 1 and not st["stalled"]
            assert st["status"] == "Listening ●" and st["heard"] >= 3
            time.sleep(1.0)
            assert _st(pg)["heard"] == 0            # the glow is brief
            pg.evaluate("clearInterval(window._talk)")
            assert not errs, errs
            b.close()
    finally:
        srv.shutdown()


@needs_pw
def test_v2_mic_picker_defaults_to_the_recording_input(tmp_path, no_engine):
    """v2 P7: the prompter listens on the same input as the recording by default; ⚙ → Mic lists the inputs and a pick
    is saved and used (the engine restarts on it)."""
    srv, base = _serve(tmp_path, SAY)
    try:
        with sync_playwright() as pw:
            b, pg, errs = _studio(pw, base)
            pg.keyboard.press("c")
            _until(pg, "KhCamClose.state().on && KhCamClose.state().mode === 'pace'", 15000)
            st = _st(pg)
            assert st["micPick"] == "" and st["micUsed"] in ("recording", "recording-device", "default")
            pg.click("#ccMore")
            _until(pg, "document.querySelectorAll('#ccMic option').length >= 2", 5000)
            opts = pg.evaluate("[...document.querySelectorAll('#ccMic option')].map(o => o.value)")
            assert opts[0] == "" and pg.input_value("#ccMic") == ""
            pg.select_option("#ccMic", opts[1])
            _until(pg, "KhCamClose.state().micUsed === 'picked' && KhCamClose.state().mode === 'pace'", 10000)
            assert pg.evaluate("studio.prefs().ccMic") == opts[1]
            assert _st(pg)["micTrack"] in (opts[1], "")        # fake device: the track reports the picked id when it can
            pg.select_option("#ccMic", "")
            _until(pg, "KhCamClose.state().micUsed !== 'picked' && KhCamClose.state().mode === 'pace'", 10000)
            assert not errs, errs
            b.close()
    finally:
        srv.shutdown()


# ------------------------------------------------------------------ v2 P8: model auto-install on first use
def _fake_model_zip(name):
    import hashlib
    import io
    import zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(f"{name}/conf/model.conf", "x" * 2000)
        z.writestr(f"{name}/README", "fake small model")
    data = buf.getvalue()
    return data, hashlib.md5(data).hexdigest()


class _FakeResp:
    def __init__(self, data, delay=0.0):
        self.data, self.off, self.delay = data, 0, delay
        self.headers = {"Content-Length": str(len(data))}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self, n):
        if self.delay:
            time.sleep(self.delay)
        b = self.data[self.off:self.off + min(n, max(1, len(self.data) // 10))]
        self.off += len(b)
        return b


@pytest.fixture
def installable(monkeypatch, tmp_path, fake_vosk):
    """vosk importable (fake), no model installed, downloads served from memory in ~10 slow chunks."""
    monkeypatch.delenv("KHORDEGIR_VOSK_MODEL", raising=False)
    monkeypatch.setenv("KHORDEGIR_CONFIG_DIR", str(tmp_path / "cfg"))
    monkeypatch.setenv("KHORDEGIR_ASR_AUTOINSTALL_TESTS", "1")
    monkeypatch.delenv("KHORDEGIR_ASR_NO_AUTOINSTALL", raising=False)
    monkeypatch.setattr(pa, "_INSTALLS", {})
    name = pa.MODELS["en"][0]
    data, md5 = _fake_model_zip(name)
    monkeypatch.setitem(pa.MODELS, "en", (name, "https://example.invalid/m.zip", md5, len(data)))
    calls = []
    state = {"delay": 0.0}

    def fake_open(url):
        calls.append(url)
        return _FakeResp(data, state["delay"])
    monkeypatch.setattr(pa, "_urlopen", fake_open)
    return types.SimpleNamespace(calls=calls, state=state, name=name)


def test_model_auto_install_with_progress(installable):
    assert pa.status("en")["engine"] is None
    installable.state["delay"] = 0.05
    st = pa.install_async("en")
    assert st["state"] in ("installing", "downloading") and not st["installed"]
    assert pa.install_async("en")["state"] in ("installing", "downloading", "unpacking", "done")   # idempotent
    seen = set()
    for _ in range(200):
        st = pa.install_status("en")
        seen.add(st["state"])
        if st["state"] in ("done", "error"):
            break
        time.sleep(0.02)
    assert st["state"] == "done" and st["progress"] == 100 and st["installed"], st
    assert "downloading" in seen and len(installable.calls) == 1
    assert pa.status("en")["engine"] == "vosk"                  # offline from now on
    assert pa.install_async("en")["state"] == "done" and len(installable.calls) == 1


def test_model_auto_install_refuses_damaged_download_and_respects_switch(installable, monkeypatch):
    monkeypatch.setitem(pa.MODELS, "en", (installable.name, "https://example.invalid/m.zip", "0" * 32, 10))
    pa.install_async("en")
    for _ in range(200):
        if pa.install_status("en")["state"] in ("done", "error"):
            break
        time.sleep(0.02)
    st = pa.install_status("en")
    assert st["state"] == "error" and "damaged" in st["error"] and not st["installed"]
    monkeypatch.setattr(pa, "_INSTALLS", {})
    monkeypatch.setenv("KHORDEGIR_ASR_NO_AUTOINSTALL", "1")
    assert pa.install_async("en")["state"] == "off"
    assert pa.langs_of("hello world and more words") == ["en"]
    assert pa.langs_of("سلام دنیا hello") == ["fa", "en"]


@needs_pw
def test_v2_first_use_installs_the_model_then_voice_follow(tmp_path, installable):
    """v2 P8: no model → voice level with the chip 'Model downloading n%' while the Studio installs it by itself, then
    voice follow starts on its own; the routes report the progress."""
    installable.state["delay"] = 0.25                       # ~2.5 s download
    srv, base = _serve(tmp_path, SAY)
    try:
        assert _get(base + "/live/asr/model/status")["state"] == "idle"
        with sync_playwright() as pw:
            b, pg, errs = _studio(pw, base)
            pg.keyboard.press("c")
            _until(pg, "KhCamClose.state().status.startsWith('Model downloading')", 15000)
            assert _st(pg)["mode"] == "pace" and re.match(r"Model downloading \d+%", _st(pg)["status"])
            _until(pg, "KhCamClose.state().mode === 'follow'", 20000)
            st = _st(pg)
            assert st["status"] == "Listening ●" and st["install"] is None and st["stats"].get("installed") == 1
            assert _get(base + "/live/asr/model/status")["state"] == "done"
            assert len(installable.calls) == 1
            assert not errs, errs
            b.close()
    finally:
        srv.shutdown()


@needs_pw
def test_v2_phone_prompter_uses_the_shared_voice_follow_module(tmp_path, fake_vosk):
    """v2 P10: the phone /prompter page mounts the same voice-follow prompter (prompter-mount.js): centred, reverse flow,
    status chip, recognised words move it, and the beat's last words go to the next beat for every screen."""
    _FakeModel.script = []
    srv, base = _serve(tmp_path, SAY)
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=FAKE_MEDIA)
            ctx = b.new_context(viewport={"width": 1400, "height": 860}, permissions=["microphone"])
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
            pg.on("console", lambda m: m.type == "error" and not _NET.search(m.text) and errs.append(f"console: {m.text[:300]}"))
            pg.goto(base + "/prompter", wait_until="domcontentloaded")
            pg.wait_for_function("window.livePrompter && livePrompter.beat === 1 && !!livePrompter.follow", timeout=30000)
            F = "livePrompter.follow.state()"
            pg.wait_for_function(f"{F}.mode === 'follow'", timeout=15000)
            st = pg.evaluate(F)
            assert st["status"] == "Listening ●" and st["layout"] == "reverse" and st["voice"]
            assert pg.is_visible(".khpm") and not pg.is_visible("#now") and pg.evaluate("document.body.classList.contains('follow')")
            geo = pg.evaluate("(() => { const r = document.querySelector('.khpm').getBoundingClientRect(), p = document.getElementById('read').getBoundingClientRect(); return { c: r.left + r.width / 2, pc: p.left + p.width / 2 }; })()")
            assert abs(geo["c"] - geo["pc"]) <= 2                                   # centred in its column
            pg.evaluate("livePrompter.follow.hear(['in','nineteen','forty','one','the','city','of','edo','had','a','million','people'], [])")
            st = pg.evaluate(F)
            assert st["asrPos"] == 12 and st["flow"][0]["i"] >= 1                  # current line on top, spoken below
            pg.evaluate("livePrompter.follow.hear(['and','then','the','letters','arrived','from','the','coast'], [])")
            pg.wait_for_function("livePrompter.beat === 2", timeout=5000)           # auto next → the whole room moves on
            assert pg.evaluate(F)["stats"]["autoNext"] == 1 and pg.evaluate(F)["asrPos"] == 0
            pg.keyboard.press("f")
            pg.wait_for_function("!livePrompter.follow && !document.querySelector('.khpm')", timeout=5000)
            assert pg.is_visible("#now")
            assert not errs, errs
            b.close()
    finally:
        srv.shutdown()
