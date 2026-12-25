"""Pronunciation source: ▶ is the OFFLINE voice by default (never the network); the online recorded sample (Wiktionary /
Commons via /live/dict/say) plays only on request — the 🌐 Online sample button or Preferences → Prompter → Dictionary →
Pronunciation source = "Online sample when available" — and a slow / failed network falls back to the offline voice."""
from __future__ import annotations

import io
import json
import shutil
import subprocess
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from khordegir import dictionary as dic
from khordegir.project import PKG_DIR

HERE = Path(__file__).resolve().parent
LIVE_UI = PKG_DIR / "live_ui"
DECK = HERE.parent / "videos" / "english-convey-video1"
OGG = b"OggS" + b"\0" * 300
_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class _Resp(io.BytesIO):
    def __init__(self, data, url):
        super().__init__(data)
        self._url = url

    def geturl(self):
        return self._url

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _fake_wikimedia(calls):
    def fake_open(req, timeout=0):
        u = req.full_url; calls.append(u)
        if u.startswith(dic.WIKT_API):
            imgs = [{"title": "File:En-us-thorough.ogg"}] if "thorough" in u else []
            return _Resp(json.dumps({"query": {"pages": [{"title": "x", "images": imgs}]}}).encode(), u)
        if u.startswith(dic.COMMONS_API):
            return _Resp(json.dumps({"query": {"pages": [{"title": "File:En-us-thorough.ogg", "imageinfo": [
                {"url": "https://upload.wikimedia.org/wikipedia/commons/b/b0/En-us-thorough.ogg"}]}]}}).encode(), u)
        return _Resp(OGG, u)
    return fake_open


def _no_network(calls):
    def fake_open(req, timeout=0):
        calls.append(req.full_url)
        raise urllib.error.URLError("network is unreachable")
    return fake_open


# ---------------------------------------------------------------- server side: dictionary.pronunciation_sample
def test_cached_only_never_touches_the_network(tmp_path, monkeypatch):
    monkeypatch.setenv("KHORDEGIR_DICT_DIR", str(tmp_path))
    calls = []
    monkeypatch.setattr(dic.urllib.request, "urlopen", _no_network(calls))
    assert dic.pronunciation_sample("thorough", cached_only=True) == {"status": "not_cached"}
    assert dic.pronunciation("thorough", cached_only=True) is None
    assert calls == []


def test_network_failure_is_offline_not_remembered_then_cached(tmp_path, monkeypatch):
    monkeypatch.setenv("KHORDEGIR_DICT_DIR", str(tmp_path))
    calls = []
    monkeypatch.setattr(dic.urllib.request, "urlopen", _no_network(calls))
    assert dic.pronunciation_sample("thorough", timeout=1)["status"] == "offline"
    assert not list((tmp_path / "say-cache").glob("*.none")) if (tmp_path / "say-cache").exists() else True  # asked again later
    calls2 = []
    monkeypatch.setattr(dic.urllib.request, "urlopen", _fake_wikimedia(calls2))
    got = dic.pronunciation_sample("thorough")
    assert got["status"] == "miss" and got["data"] == OGG and got["type"] == "audio/ogg"
    # once fetched it is kept: plays with no network at all, also for cached_only
    monkeypatch.setattr(dic.urllib.request, "urlopen", _no_network(calls))
    n = len(calls)
    assert dic.pronunciation_sample("thorough", cached_only=True)["status"] == "hit"
    assert dic.pronunciation_sample("thorough")["status"] == "hit" and len(calls) == n
    assert dic.pronunciation_sample("zzqxw" * 9)["status"] == "invalid"


def test_no_recording_is_none(tmp_path, monkeypatch):
    monkeypatch.setenv("KHORDEGIR_DICT_DIR", str(tmp_path))
    calls = []
    monkeypatch.setattr(dic.urllib.request, "urlopen", _fake_wikimedia(calls))
    assert dic.pronunciation_sample("zzqxw")["status"] == "none"
    n = len(calls)
    assert dic.pronunciation_sample("zzqxw")["status"] == "none" and len(calls) == n  # remembered


@pytest.fixture
def server(tmp_path, monkeypatch):
    if not (DECK / "video.yaml").is_file():
        pytest.skip("deck not present")
    from khordegir.live import LiveApp
    monkeypatch.setenv("KHORDEGIR_CONFIG_DIR", str(tmp_path / "config"))
    monkeypatch.setenv("KHORDEGIR_DICT_DIR", str(tmp_path / "dict"))
    proj = tmp_path / DECK.name
    shutil.copytree(DECK, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings", "img"))
    srv = LiveApp(proj).make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def _get(url):
    try:
        r = _NOPROXY.open(url, timeout=30)
        return r.status, r.read(), r.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers


def test_say_endpoint_reasons(server, monkeypatch):
    calls = []
    monkeypatch.setattr(dic.urllib.request, "urlopen", _no_network(calls))
    code, body, _ = _get(server + "/live/dict/say?word=thorough&cached=1")
    assert code == 404 and json.loads(body)["reason"] == "not_cached" and calls == []
    code, body, _ = _get(server + "/live/dict/say?word=thorough&timeout=1")
    j = json.loads(body)
    assert code == 503 and j["reason"] == "offline" and "offline" in j["error"]
    monkeypatch.setattr(dic.urllib.request, "urlopen", _fake_wikimedia(calls))
    code, body, h = _get(server + "/live/dict/say?word=thorough")
    assert code == 200 and body == OGG and h["X-Khordegir-Cache"] == "miss"
    code, body, h = _get(server + "/live/dict/say?word=thorough&cached=1")
    assert code == 200 and h["X-Khordegir-Cache"] == "hit"
    code, body, _ = _get(server + "/live/dict/say?word=zzqxw")
    assert code == 404 and json.loads(body)["reason"] == "none"


# ---------------------------------------------------------------- browser side: dictionary.js in node with a fake browser
@pytest.fixture(scope="module")
def js():
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    r = subprocess.run([node, str(HERE / "pron_source.cjs"), str(LIVE_UI / "dictionary.js")], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_default_source_is_offline(js):
    d = js["default"]
    assert d["pron"] == "offline" and d["say"] == 0 and d["tts"] == 1 and d["played"] == 1
    assert d["ev"] == [{"text": "apple", "source": "offline", "explicit": False}]
    # no Studio voice: an ON-DEVICE browser voice, never Google's online one
    assert js["default_browser"]["say"] == 0 and js["default_browser"]["spoken"] == [{"text": "apple", "voice": "eSpeak en"}]
    # only online browser voices: nothing is spoken through them; the user is told to install the offline voice
    assert js["no_local_voice"]["spoken"] == 0 and "voices --install" in js["no_local_voice"]["status"][0]


def test_online_only_on_explicit_request_and_cached(js):
    e = js["explicit"]
    assert e["say"] == 1 and e["played"] == 2 and e["tts"] == 0  # second tap: from the cache, no new download
    assert all(x["source"] == "online" and x["explicit"] for x in e["ev"])
    p = js["pref_online"]
    assert p["pron"] == "online" and p["say"] == 1 and p["played"] == 1 and p["tts"] == 0


def test_offline_fallback_on_network_failure(js):
    f = js["explicit_fail"]
    assert f["played"] == 0 and f["tts"] == 0 and not f["bad"]  # said quietly, not as an error
    assert "offline or slow network" in f["status"][-1] and "▶" in f["status"][-1]
    assert f["tts_after_play"] == 1 and f["played_after"] == 1  # the offline ▶ still works
    o = js["pref_online_offline"]
    assert o["say"] == 1 and o["tts"] == 1 and o["played"] == 1 and not o["bad"] and "offline voice instead" in o["status"][0]
    assert js["pref_online_none"] == {"say": 1, "tts": 2}  # "no recording" asked once per session
    s = js["pref_online_slow"]
    assert s["tts"] == 1 and s["played"] == 1 and s["ms"] < 10000  # a hanging network is given up on


def test_phrases_recording_and_button(js):
    assert js["phrase"] == {"say": 0, "tts": 1}
    assert js["recording"] == {"calls": 0, "played": 0}
    assert 'data-do="speak-online"' in js["button"]["word"] and "🌐" in js["button"]["word"] and 'aria-label="Online sample"' in js["button"]["word"]
    assert js["button"]["phrase"] == ""


# ---------------------------------------------------------------- wiring: prefs, buttons, docs
def test_wiring():
    sj = (LIVE_UI / "studio.js").read_text(encoding="utf-8")
    html = (LIVE_UI / "studio.html").read_text(encoding="utf-8")
    dj = (LIVE_UI / "dictionary.js").read_text(encoding="utf-8")
    assert 'dictPronSource: "offline"' in sj  # default
    assert '"dictPics", "dictPronSource",' in sj  # Preferences → Prompter → ↺ Reset this section
    assert '$("pDictPron").onchange' in sj  # autosaved the moment it is picked
    assert 'id="pDictPron"' in html and '<option value="offline">Offline (default)</option>' in html
    assert 'data-do="speak-online"' in dj and 'act === "speak-online"' in dj
    # the offline path never asks /live/dict/say
    off = dj[dj.index("async function speakOffline"):dj.index("async function speak(")]
    assert "/live/dict/say" not in off and "localService" in off
    assert "dictHumanVoice" not in dj
    for f in ("wordplay.js", "wordlevels.js"):
        t = (LIVE_UI / f).read_text(encoding="utf-8")
        assert '"say-online"' in t and 'speak(b.dataset.text || (r && r.card.word) || "", "online")' in t and "🔊</button>" not in t
    feats = (LIVE_UI / "studio-features.json").read_text(encoding="utf-8")
    assert "#pDictPron" in feats
    docs = PKG_DIR.parent / "docs" / "dictionary.md"
    assert "Pronunciation source" in docs.read_text(encoding="utf-8")
