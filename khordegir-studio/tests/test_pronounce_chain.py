"""🌐 online pronunciation (khordegir/pronounce.py): the chain of free sources, case + base-form fallbacks from the
offline data, every variant with its part of speech / accent, rate limits = "busy" (never "offline"), the TTL cache.
The network is mocked everywhere (urllib.request.urlopen, the function net.py calls)."""
from __future__ import annotations

import io
import json
import sqlite3
import urllib.error
import urllib.parse

import pytest

from khordegir import dictionary as dic
from khordegir import pronounce as pr

OGG = b"OggS" + b"\0" * 200
MP3 = b"ID3" + b"\0" * 200

RECORD_WIKITEXT = """==English==
{{wp}}

===Etymology 1===
From Old French.

====Pronunciation====
* {{a|en|RP}} {{IPA|en|/ˈɹɛk.ɔːd/}}
** {{audio|en|en-us-record-noun.ogg|a=US}}

====Noun====
{{en-noun}}
# An item of information.

===Etymology 2===
From Latin.

====Pronunciation====
* {{IPA|en|/ɹɪˈkɔːd/}}
** {{audio|en|en-us-record-verb.ogg|a=US}}
** {{audio|en|En-uk-to record.ogg|Audio (UK)}}

====Verb====
{{en-verb}}
# To make a record of.

==French==
** {{audio|fr|Fr-record.ogg}}
"""

WARSAW_WIKITEXT = """==English==
===Pronunciation===
* {{audio|en|En-us-Warsaw.ogg|a=US}}
===Proper noun===
{{en-proper noun}}
# The capital city of Poland.
"""

TOMATO_WIKITEXT = """==English==
===Pronunciation===
* {{a|en|US}} {{IPA|en|/təˈmeɪtoʊ/}}
* {{audio|en|En-us-tomato.ogg|a=US}}
* {{audio|en|En-uk-tomato.ogg|a=UK}}
===Noun===
# A fruit.
"""


class _Resp(io.BytesIO):
    def __init__(self, data, url, status=200, headers=None):
        super().__init__(data)
        self._url, self.status, self.headers = url, status, headers or {}

    def geturl(self):
        return self._url

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _err(url, code, retry_after=None):
    hdrs = {"Retry-After": str(retry_after)} if retry_after is not None else {}
    import email.message
    m = email.message.Message()
    for k, v in hdrs.items():
        m[k] = v
    return urllib.error.HTTPError(url, code, "Too Many Requests" if code == 429 else "err", m, io.BytesIO(b"slow down"))


class FakeNet:
    """A tiny fake of the three sources. pages: Wiktionary title → wikitext; ll: word → [LL file names];
    freedict: word → [audio urls]; rate: host → how many 429s to answer first (None = always)."""

    def __init__(self, pages=None, ll=None, freedict=None, rate=None, retry_after=None):
        self.pages, self.ll, self.freedict = pages or {}, ll or {}, freedict or {}
        self.rate, self.retry_after = dict(rate or {}), retry_after
        self.calls = []

    def __call__(self, req, timeout=0):
        u = req.full_url
        self.calls.append(u)
        host = urllib.parse.urlsplit(u).netloc
        if host in self.rate:
            left = self.rate[host]
            if left is None or left > 0:
                if left is not None:
                    self.rate[host] = left - 1
                raise _err(u, 429, self.retry_after)
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(u).query))
        if u.startswith(pr.WIKT_API):
            pages = []
            for t in q.get("titles", "").split("|"):
                if t in self.pages:
                    pages.append({"title": t, "revisions": [{"slots": {"main": {"content": self.pages[t]}}}], "images": []})
                else:
                    pages.append({"title": t, "missing": True})
            return _Resp(json.dumps({"query": {"pages": pages}}).encode(), u)
        if u.startswith(pr.COMMONS_API) and q.get("generator") == "search":
            word = q["gsrsearch"].rsplit('intitle:"', 1)[-1].rstrip('"')
            files = self.ll.get(word.lower(), [])
            return _Resp(json.dumps({"query": {"pages": [{"title": "File:" + f, "imageinfo": [
                {"url": "https://upload.wikimedia.org/wikipedia/commons/x/" + urllib.parse.quote(f.replace(" ", "_"))}]} for f in files]}}).encode(), u)
        if u.startswith(pr.COMMONS_API):
            pages = [{"title": t, "imageinfo": [{"url": "https://upload.wikimedia.org/wikipedia/commons/a/" + urllib.parse.quote(t.split(":", 1)[1].replace(" ", "_"))}]}
                     for t in q.get("titles", "").split("|")]
            return _Resp(json.dumps({"query": {"pages": pages}}).encode(), u)
        if u.startswith(pr.FREEDICT_API):
            w = urllib.parse.unquote(u[len(pr.FREEDICT_API):])
            if w not in self.freedict:
                raise _err(u, 404)
            return _Resp(json.dumps([{"word": w, "phonetics": [{"audio": a} for a in self.freedict[w]]}]).encode(), u)
        if "upload.wikimedia.org" in u:
            return _Resp(OGG, u)
        if "api.dictionaryapi.dev/media" in u:
            return _Resp(MP3, u)
        raise urllib.error.URLError("unexpected url " + u)


@pytest.fixture(autouse=True)
def iso(tmp_path, monkeypatch):
    monkeypatch.setenv("KHORDEGIR_DICT_DIR", str(tmp_path / "dict"))
    dic.reset()
    pr.reset_cooldowns()
    slept = []
    monkeypatch.setattr(pr, "_sleep", lambda s: slept.append(s))
    monkeypatch.setattr(pr, "CACHE_ENABLED", True)
    yield slept
    pr.reset_cooldowns()
    dic.reset()


def _install(monkeypatch, fake):
    import urllib.request
    monkeypatch.setattr(urllib.request, "urlopen", fake)
    return fake


def _pack(tmp_path, forms=None, words=()):
    """A tiny offline simple pack (the same tables as en-simple.sqlite): inflection table + headwords."""
    d = tmp_path / "dict"
    d.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(d / "en-simple.sqlite")
    c.executescript("CREATE TABLE meta (k TEXT PRIMARY KEY, v TEXT); CREATE TABLE entry (word TEXT PRIMARY KEY, simple TEXT, wikt TEXT, zipf REAL);"
                    "CREATE TABLE form (form TEXT PRIMARY KEY, word TEXT); CREATE TABLE headword (word TEXT PRIMARY KEY, zipf REAL);")
    for f, w in (forms or {}).items():
        c.execute("INSERT INTO form VALUES (?, ?)", (f, w))
    for w in words:
        c.execute("INSERT INTO entry VALUES (?, '', '', 4.0)", (w,))
        c.execute("INSERT INTO headword VALUES (?, 4.0)", (w,))
    c.commit(); c.close()
    (d / "en-simple.ok").write_text("x")
    dic.reset()


# ---------------------------------------------------------------- parsing
def test_wikitext_gives_every_english_variant_with_pos_and_accent():
    got = pr.parse_wikitext(RECORD_WIKITEXT, "record")
    files = [(a["file"], a["accent"], a["pos"]) for a in got]
    assert ("en-us-record-noun.ogg", "us", "noun") in files
    assert ("en-us-record-verb.ogg", "us", "verb") in files
    assert ("En-uk-to record.ogg", "uk", "verb") in files  # its section's part of speech; accent from the file / caption
    assert all(not f.startswith("Fr-") for f, _a, _p in files)  # never another language's recording


def test_file_name_rules():
    assert pr._file_pos("En-us-record (verb).ogg", "record") == "verb"
    assert pr._file_pos("en-us-record-noun.ogg", "record") == "noun"
    assert pr._file_is_word("LL-Q1860 (eng)-Vealhurl-tomato.wav", "tomato")
    assert not pr._file_is_word("LL-Q150 (fra)-X-tomato.wav", "tomato")
    assert pr.accent_of("GA") == "us" and pr.accent_of("RP") == "uk" and pr.accent_of("Australia") == "au"


# ---------------------------------------------------------------- the chain
def test_variants_for_a_word_with_two_pronunciations(monkeypatch):
    fake = _install(monkeypatch, FakeNet(pages={"record": RECORD_WIKITEXT}))
    r = pr.find_variants("record", accent="us")
    assert r["status"] == "found"
    labels = [v["label"] for v in r["variants"]]
    assert labels[:2] == ["noun · US", "verb · US"] and "verb · UK" in labels
    assert len({v["id"] for v in r["variants"]}) == 3
    # Wiktionary had the preferred accent: Lingua Libre and dictionaryapi.dev were not asked
    assert not any(c.startswith(pr.FREEDICT_API) or "generator=search" in c for c in fake.calls)


def test_accent_preference_orders_the_variants(monkeypatch):
    _install(monkeypatch, FakeNet(pages={"tomato": TOMATO_WIKITEXT}))
    assert pr.find_variants("tomato", accent="uk")["variants"][0]["accent"] == "uk"
    assert pr.find_variants("tomato", accent="us")["variants"][0]["accent"] == "us"


def test_case_variant_found_in_one_request(monkeypatch):
    fake = _install(monkeypatch, FakeNet(pages={"Warsaw": WARSAW_WIKITEXT}))
    r = pr.find_variants("warsaw")
    assert r["status"] == "found" and r["variants"][0]["form"] == "Warsaw" and r["variants"][0]["via"] == "case"
    wikt = [c for c in fake.calls if c.startswith(pr.WIKT_API)]
    assert len(wikt) == 1 and "|Warsaw" in urllib.parse.unquote(wikt[0])  # every case form in one request
    _install(monkeypatch, FakeNet(pages={"NASA": WARSAW_WIKITEXT.replace("Warsaw", "NASA")}))
    assert pr.find_variants("nasa")["variants"][0]["form"] == "NASA"


def test_chain_falls_through_to_lingua_libre_then_dictionaryapi(monkeypatch):
    fake = _install(monkeypatch, FakeNet(ll={"thorough": ["LL-Q1860 (eng)-Alice-thorough.wav", "LL-Q1860 (eng)-Bob-thoroughly.wav"]}))
    r = pr.find_variants("thorough", accent="any")
    assert r["status"] == "found" and [v["source"] for v in r["variants"]] == ["lingualibre"]
    assert "Alice" in r["variants"][0]["label"] and not any(c.startswith(pr.FREEDICT_API) for c in fake.calls)
    fake = _install(monkeypatch, FakeNet(freedict={"thorough": ["https://api.dictionaryapi.dev/media/pronunciations/en/thorough-uk.mp3",
                                                              "https://api.dictionaryapi.dev/media/pronunciations/en/thorough-us.mp3",
                                                              "https://evil.example/x.mp3"]}))
    r = pr.find_variants("thorough", accent="us")
    assert [(v["source"], v["accent"]) for v in r["variants"]] == [("dictionaryapi", "us"), ("dictionaryapi", "uk")]  # other hosts refused
    order = [0 if c.startswith(pr.WIKT_API) else 1 if "generator=search" in c else 2 for c in fake.calls if "api" in c]
    assert order == sorted(order)  # Wiktionary, then Lingua Libre, then dictionaryapi.dev


def test_only_other_accent_keeps_asking_the_next_sources(monkeypatch):
    uk_only = TOMATO_WIKITEXT.replace("* {{audio|en|En-us-tomato.ogg|a=US}}\n", "")
    _install(monkeypatch, FakeNet(pages={"tomato": uk_only}, freedict={"tomato": ["https://api.dictionaryapi.dev/media/pronunciations/en/tomato-us.mp3"]}))
    r = pr.find_variants("tomato", accent="us")
    assert [(v["source"], v["accent"]) for v in r["variants"]] == [("dictionaryapi", "us"), ("wiktionary", "uk")]


def test_plural_falls_back_to_the_singular_from_the_offline_pack(monkeypatch, tmp_path):
    _pack(tmp_path, forms={"tomatoes": "tomato", "children": "child"}, words=("tomato", "child", "record"))
    assert pr.lemma_forms("tomatoes") == ["tomato"]
    _install(monkeypatch, FakeNet(pages={"tomato": TOMATO_WIKITEXT}))
    r = pr.find_variants("tomatoes")
    v = r["variants"][0]
    assert r["status"] == "found" and v["form"] == "tomato" and v["via"] == "lemma" and "base form “tomato”" in v["label"]


def test_ed_and_ing_fall_back_to_the_base_form(monkeypatch, tmp_path):
    _pack(tmp_path, words=("record", "recorded"))
    assert "record" in pr.lemma_forms("recorded") and "record" in pr.lemma_forms("recording")
    _install(monkeypatch, FakeNet(pages={"record": RECORD_WIKITEXT}))
    r = pr.find_variants("recorded")
    assert r["status"] == "found" and {v["form"] for v in r["variants"]} == {"record"}
    # a word that has its own recording is never replaced by its base form
    _install(monkeypatch, FakeNet(pages={"recorded": WARSAW_WIKITEXT.replace("Warsaw", "recorded"), "record": RECORD_WIKITEXT}))
    assert pr.find_variants("recorded")["variants"][0]["form"] == "recorded"


def test_no_recording_anywhere_is_none_and_remembered_with_ttl(monkeypatch):
    fake = _install(monkeypatch, FakeNet())
    assert pr.variants("zzqxw")["status"] == "none"
    n = len(fake.calls)
    assert pr.variants("zzqxw")["status"] == "none" and len(fake.calls) == n  # remembered
    t0 = pr._now()
    monkeypatch.setattr(pr, "_now", lambda: t0 + pr.MISS_TTL_DAYS * 86400 + 5)
    pr.variants("zzqxw")
    assert len(fake.calls) > n  # the miss expired: asked again


def test_found_urls_are_cached_with_ttl(monkeypatch):
    fake = _install(monkeypatch, FakeNet(pages={"record": RECORD_WIKITEXT}))
    assert pr.variants("record")["status"] == "found"
    n = len(fake.calls)
    again = pr.variants("record")
    assert again["status"] == "found" and again.get("cached") and len(fake.calls) == n
    t0 = pr._now()
    monkeypatch.setattr(pr, "_now", lambda: t0 + pr.FOUND_TTL_DAYS * 86400 + 5)
    pr.variants("record")
    assert len(fake.calls) > n


# ---------------------------------------------------------------- rate limits
def test_429_is_retried_with_backoff_honouring_retry_after(monkeypatch, iso):
    _install(monkeypatch, FakeNet(pages={"record": RECORD_WIKITEXT}, rate={"en.wiktionary.org": 2}, retry_after=1))
    r = pr.find_variants("record")
    assert r["status"] == "found" and iso == [1.0, 1.0]  # waited Retry-After twice, then got it


def test_persistent_429_is_busy_not_offline_and_not_cached(monkeypatch, iso):
    fake = _install(monkeypatch, FakeNet(pages={"record": RECORD_WIKITEXT},
                                         rate={"en.wiktionary.org": None, "commons.wikimedia.org": None, "api.dictionaryapi.dev": None}))
    r = pr.variants("record")
    assert r["status"] == "busy" and r["retry_after"] >= 1 and "busy" in r["error"] and sum(iso) <= pr.MAX_WAIT * 3
    got = dic.pronunciation_sample("record")
    assert got["status"] == "busy"
    # the cool-down: no hammering while the source is busy
    n = len(fake.calls)
    assert pr.variants("record")["status"] == "busy" and len(fake.calls) == n
    # never remembered as a miss: once the sources answer again, it is found
    pr.reset_cooldowns()
    _install(monkeypatch, FakeNet(pages={"record": RECORD_WIKITEXT}))
    assert pr.variants("record")["status"] == "found"


def test_network_down_is_offline(monkeypatch):
    def down(req, timeout=0):
        raise urllib.error.URLError("network is unreachable")
    _install(monkeypatch, down)
    assert pr.variants("record")["status"] == "offline"
    assert dic.pronunciation_sample("record")["status"] == "offline"


# ---------------------------------------------------------------- audio
def test_sample_plays_the_chosen_variant_and_keeps_it_offline(monkeypatch):
    fake = _install(monkeypatch, FakeNet(pages={"record": RECORD_WIKITEXT}))
    first = dic.pronunciation_sample("record")
    assert first["status"] == "miss" and first["data"] == OGG and first["variant"]["label"] == "noun · US"
    verb = [v for v in first["variants"] if v["label"] == "verb · US"][0]
    got = dic.pronunciation_sample("record", variant=verb["id"])
    assert got["variant"]["id"] == verb["id"] and got["data"] == OGG
    assert "record-verb" in fake.calls[-1]

    def down(req, timeout=0):
        raise urllib.error.URLError("network is unreachable")
    _install(monkeypatch, down)
    assert dic.pronunciation_sample("record", variant=verb["id"])["status"] == "hit"
    assert dic.pronunciation_sample("record", cached_only=True)["status"] == "hit"
    v = dic.pronunciation_variants("record", cached_only=True)
    assert v["status"] == "found" and {"id", "label", "accent", "pos", "source"} <= set(v["variants"][0])


def test_only_audio_hosts_are_downloaded():
    assert pr.audio_allowed("https://upload.wikimedia.org/a.ogg")
    assert pr.audio_allowed("https://api.dictionaryapi.dev/media/pronunciations/en/x-us.mp3")
    assert not pr.audio_allowed("http://upload.wikimedia.org/a.ogg") and not pr.audio_allowed("https://example.com/a.mp3")


# ---------------------------------------------------------------- the server endpoints
def test_say_endpoints_busy_variants_and_variant_audio(tmp_path, monkeypatch):
    import shutil
    import threading
    import urllib.request
    from pathlib import Path
    deck = Path(__file__).resolve().parent.parent / "videos" / "english-convey-video1"
    if not (deck / "video.yaml").is_file():
        pytest.skip("deck not present")
    from khordegir.live import LiveApp
    monkeypatch.setenv("KHORDEGIR_CONFIG_DIR", str(tmp_path / "config"))
    proj = tmp_path / deck.name
    shutil.copytree(deck, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings", "img"))
    srv = LiveApp(proj).make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    real_open = op.open  # the test's own HTTP to the Studio must not go through the fake

    def get(u):
        try:
            r = real_open(base + u, timeout=30)
            return r.status, r.read(), r.headers
        except urllib.error.HTTPError as e:
            return e.code, e.read(), e.headers
    try:
        _install(monkeypatch, FakeNet(pages={"record": RECORD_WIKITEXT}, rate={"en.wiktionary.org": None, "commons.wikimedia.org": None, "api.dictionaryapi.dev": None}))
        code, body, h = get("/live/dict/say?word=record&timeout=2")
        j = json.loads(body)
        assert code == 503 and j["reason"] == "busy" and "try again" in j["error"] and int(h["Retry-After"]) >= 1
        pr.reset_cooldowns()
        _install(monkeypatch, FakeNet(pages={"record": RECORD_WIKITEXT}))
        code, body, h = get("/live/dict/say/variants?word=record&accent=us")
        j = json.loads(body)
        assert code == 200 and j["ok"] and [v["label"] for v in j["variants"]][:2] == ["noun · US", "verb · US"]
        vid = j["variants"][1]["id"]
        code, body, h = get(f"/live/dict/say?word=record&variant={vid}")
        assert code == 200 and body == OGG and h["X-Khordegir-Variant"] == vid and h["X-Khordegir-Variants"] == "3"
        assert urllib.parse.unquote(h["X-Khordegir-Label"]) == "verb · US"
    finally:
        srv.shutdown()
