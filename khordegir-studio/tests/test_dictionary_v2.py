"""Dictionary v2: simple definitions, sense pictures, word links + 🔍 search, read-aloud on tap.

Small fixture packs (no downloads) for the Python side; node for the pure JS helpers; a real browser (data mocked) for
the popup when Playwright + Chromium are installed; real lookups when `python3 -m khordegir dictionary --install` ran."""
import gzip
import hashlib
import importlib.util
import json
import os
import shutil
import sqlite3
import subprocess
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from khordegir import dictionary as dic
from khordegir.live import LiveApp
from khordegir.project import PKG_DIR

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
LIVE_UI = PKG_DIR / "live_ui"
REAL = Path.home() / ".cache" / "khordegir" / "dictionary"
_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
SVG = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 72 72"><circle cx="36" cy="36" r="30" fill="#d22f27"/></svg>'


def _get(url):
    try:
        r = _NOPROXY.open(url, timeout=20)
        return r.status, r.read(), r.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers


def make_simple(path: Path):
    c = sqlite3.connect(str(path))
    c.executescript("""CREATE TABLE meta (k TEXT PRIMARY KEY, v TEXT);
      CREATE TABLE entry (word TEXT PRIMARY KEY, simple TEXT, wikt TEXT, zipf REAL) WITHOUT ROWID;
      CREATE TABLE form (form TEXT PRIMARY KEY, word TEXT) WITHOUT ROWID;
      CREATE TABLE headword (word TEXT PRIMARY KEY, zipf REAL) WITHOUT ROWID;""")
    g = lambda pos, *defs: {"pos": pos, "word": "", "senses": [{"d": d, "x": ["I like it."] if i == 0 else [], "t": []} for i, d in enumerate(defs)]}  # noqa: E731
    rows = {
        "run": ([g("verb", "If you run, you go quickly.", "If a machine runs, it works.")], [], 5.49),
        "news": ([g("noun", "News is information about things that happened.")], [], 5.44),
        "new": ([g("adj", "If something is new, it is not old.")], [], 6.0),
        "the": ([g("det", "Used when your listener knows which one you mean.")], [g("prep", "For each; per.")], 7.73),
        "serendipity": ([], [g("noun", "Luck in finding good things by chance.")], 2.74),
    }
    for w, (s, k, z) in rows.items():
        for x in s + k:
            x["word"] = w
        c.execute("INSERT INTO entry VALUES (?,?,?,?)", (w, json.dumps(s) if s else None, json.dumps(k) if k else None, z))
    c.executemany("INSERT INTO form VALUES (?,?)", [("ran", "run"), ("running", "run")])
    c.executemany("INSERT INTO headword VALUES (?,?)", [("ban", 3.5), ("bank", 5.16), ("band", 4.92), ("bank run", 4.99), ("banana", 4.4),
                                                         ("run", 5.49), ("news", 5.44), ("new", 6.0), ("the", 7.73)])
    c.executemany("INSERT INTO meta VALUES (?,?)", [("words_with_simple", "3"), ("version", "2")])
    c.commit(); c.close()


def make_pictures(path: Path):
    c = sqlite3.connect(str(path))
    c.executescript("""CREATE TABLE meta (k TEXT PRIMARY KEY, v TEXT);
      CREATE TABLE pic (synset TEXT, n INTEGER, file TEXT, item TEXT, w INTEGER, h INTEGER, licence TEXT, licence_url TEXT,
                        artist TEXT, PRIMARY KEY (synset, n)) WITHOUT ROWID;
      CREATE TABLE emoji (synset TEXT PRIMARY KEY, hex TEXT, name TEXT, svg BLOB) WITHOUT ROWID;""")
    c.execute("INSERT INTO pic VALUES (?,?,?,?,?,?,?,?,?)", ("oewn-07755101-n", 0, "Honeycrisp apple (é).jpg", "Q89", 2176, 2176,
                                                             "CC BY-SA 3.0", "https://creativecommons.org/licenses/by-sa/3.0", "Jonathunder"))
    c.execute("INSERT INTO emoji VALUES (?,?,?,?)", ("oewn-07755101-n", "1F34E", "red apple", gzip.compress(SVG)))
    c.execute("INSERT INTO meta VALUES ('senses_with_pictures', '1')")
    c.commit(); c.close()


@pytest.fixture
def packs(tmp_path, monkeypatch):
    d = tmp_path / "dict"; d.mkdir()
    monkeypatch.setenv("KHORDEGIR_DICT_DIR", str(d))
    make_simple(d / "en-simple.sqlite"); (d / "en-simple.ok").write_text("test")
    make_pictures(d / "en-pictures.sqlite"); (d / "en-pictures.ok").write_text("test")
    dic.reset()
    yield d
    dic.reset()


# ------------------------------------------------------------------ simple definitions (offline, no WordNet needed)
def test_simple_lookup_without_wordnet(packs):
    st = dic.status()
    assert st["simple"] and st["pictures"] and not st["wordnet"] and not st["complete"]  # complete = English + learner packs
    assert st["simple_stats"]["words_with_simple"] == "3" and dic.INSTALL_CMD in st["hint"]
    r = dic.lookup("Ran!")  # an inflection: the base form's Simple entry
    assert r["ok"] and r["simple"][0]["lemma"] == "run" and r["simple"][0]["source"] == "simple"
    s = r["simple"][0]["senses"][0]
    assert s["definition"] == "If you run, you go quickly." and s["examples"] == ["I like it."] and s["id"] == "simple:run:verb:0"
    assert r["level"] == {"zipf": 5.49, "band": "very common"} and r["lemma"] == "run"
    assert "Simple English Wiktionary (CC BY-SA 4.0)" in r["sources"] and r["installed"]["simple"]
    r = dic.lookup("news")  # its own Simple entry: not "new" + s
    assert [g["lemma"] for g in r["simple"]] == ["news"]
    r = dic.lookup("the")  # English Wiktionary fills the parts of speech Simple Wiktionary lacks
    assert [(g["pos"], g["source"]) for g in r["simple"]] == [("det", "simple"), ("prep", "wikt")]
    r = dic.lookup("serendipity")
    assert r["simple"][0]["source"] == "wikt" and r["level"]["band"] == "rare"
    assert dic.lookup("zzzqx")["ok"] is False
    assert dic.level_of(4.2)["band"] == "common" and dic.level_of(3.1)["band"] == "less common" and dic.level_of(None) == {}


def test_suggest_prefix(packs):
    assert dic.suggest("ban") == ["ban", "bank", "band", "banana", "bank run"]  # exact first, single words by frequency, then phrases
    assert dic.suggest("BAN", limit=2) == ["ban", "bank"] and dic.suggest("") == [] and dic.suggest("zzz") == []


def test_suggest_falls_back_to_ipa_words(tmp_path, monkeypatch):
    d = tmp_path / "d"; d.mkdir()
    monkeypatch.setenv("KHORDEGIR_DICT_DIR", str(d)); dic.reset()
    src = tmp_path / "cmu.dict"; src.write_text("banana B AH0 N AE1 N AH0\nband B AE1 N D\nbanal B AH0 N AA1 L\n", encoding="utf-8")
    dic._build_ipa_db(src, log=lambda *_: None); (d / "en-ipa.ok").write_text("t")
    assert dic.suggest("ban") == ["band", "banal", "banana"]
    dic.reset()


# ------------------------------------------------------------------ pictures
def test_pictures_index(packs):
    p = dic.pictures_for(["oewn-07755101-n", "oewn-00000000-n"])
    assert list(p) == ["oewn-07755101-n"]
    pic = p["oewn-07755101-n"]["pictures"][0]
    assert pic["thumb"] == "https://commons.wikimedia.org/wiki/Special:FilePath/Honeycrisp_apple_%28%C3%A9%29.jpg?width=330"
    assert pic["full"].endswith("?width=1280") and pic["page"].startswith("https://commons.wikimedia.org/wiki/File:Honeycrisp_apple")
    assert pic["licence"] == "CC BY-SA 3.0" and pic["artist"] == "Jonathunder" and pic["wikidata"].endswith("/Q89")
    assert pic["credit"] == "Jonathunder · CC BY-SA 3.0 · Wikimedia Commons"
    assert p["oewn-07755101-n"]["emoji"] == {"hex": "1F34E", "name": "red apple", "url": "/live/dict/emoji/1F34E.svg", "credit": "OpenMoji (CC BY-SA 4.0)"}
    assert dic.emoji_svg("1f34e") == SVG and dic.emoji_svg("../etc") is None and dic.emoji_svg("FFFF") is None


def test_install_pack_checks_both_checksums(packs, monkeypatch, tmp_path):
    raw = (packs / "en-pictures.sqlite").read_bytes()
    (packs / "en-pictures.sqlite").unlink(); (packs / "en-pictures.ok").unlink()
    gz = tmp_path / "p.gz"; gz.write_bytes(gzip.compress(raw))
    src = dict(dic.SOURCES["pictures"], unpacked_sha256=hashlib.sha256(raw).hexdigest())
    monkeypatch.setitem(dic.SOURCES, "pictures", src)
    monkeypatch.setattr(dic, "_fetch", lambda key, log=print: shutil.copy(gz, tmp_path / "dl.gz") and tmp_path / "dl.gz")
    assert dic._install_pack("pictures", log=lambda *_: None) == len(raw)
    assert dic.pictures_ready() and (packs / "en-pictures.ok").read_text() == src["unpacked_sha256"]
    assert dic._install_pack("pictures", log=lambda *_: None) == len(raw)  # already installed: nothing downloaded
    (packs / "en-pictures.ok").unlink()
    monkeypatch.setitem(dic.SOURCES, "pictures", dict(src, unpacked_sha256="0" * 64))
    with pytest.raises(RuntimeError, match="checksum mismatch after unpacking"):
        dic._install_pack("pictures", log=lambda *_: None)
    assert not dic.pictures_ready()


def test_sources_pinned():
    for k in ("simple", "pictures"):
        s = dic.SOURCES[k]
        assert s["url"].startswith("https://github.com/DariushKhosrowan/ai-video-editor/releases/download/dictionary-data-v2/")
        assert len(s["sha256"]) == 64 and len(s["unpacked_sha256"]) == 64 and s["size"] > 1000
    assert dic.ENGLISH_PARTS == ("wordnet", "ipa", "simple", "pictures")


# ------------------------------------------------------------------ the build tool's pure parts (no network)
def _builder():
    spec = importlib.util.spec_from_file_location("build_dictionary_v2", ROOT / "tools" / "build_dictionary_v2.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def test_builder_rules():
    b = _builder()
    f = lambda t: (b.FORM_OF.match(t) or [None, None])[1]  # noqa: E731
    assert f("The simple past of run.") == "run" and f("The plural form of dog; more than one (kind of) dog.") == "dog"
    assert f("The third-person singular form of clown.") == "clown" and f("The present participle of look up.") == "look up"
    assert f("A dog is a domestic mammal.") is None and f("Whom is the object form of who.") is None
    for ok in ("Public domain", "CC0", "CC BY-SA 3.0", "CC BY 2.0", "CC BY-SA 3.0 de", "CC BY 4.0"):
        assert b.FREE.match(ok), ok
    for bad in ("GFDL 1.2", "FAL", "Copyrighted free use", "GPL", "Attribution", "OGL 2", "CC SA 1.0"):
        assert not b.FREE.match(bad), bad
    assert b._artist("Unknown authorUnknown author") == "Unknown author" and b._artist("Mdf") == "Mdf"
    forms = {}
    d = {"word": "ran", "senses": [{"glosses": ["The simple past of run."]}, {"glosses": ["Old sense"], "tags": ["obsolete"]}]}
    assert b._senses(d, True, forms) == [] and forms == {"ran": "run"}
    d = {"word": "apple", "senses": [{"glosses": ["An apple is a fruit."], "raw_tags": ["countable"], "examples": [{"text": "I ate an apple."}]}]}
    assert b._senses(d, True) == [{"d": "An apple is a fruit.", "x": ["I ate an apple."], "t": ["countable"]}]


# ------------------------------------------------------------------ JS: word links (node)
def test_linkify_js():
    if not shutil.which("node"):
        pytest.skip("node not installed")
    js = (LIVE_UI / "dictionary.js").read_text(encoding="utf-8")
    harness = "const window = {}; const document = { readyState: 'loading', addEventListener() {} };\n" + js + r"""
const L = window.KhordegirDict.linkify;
console.log(JSON.stringify([L("a man-made object, taken as a whole."), L("don’t <b>"), L("(of 2 or more)"), L("")]));
"""
    r = subprocess.run(["node", "-e", harness], capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
    a = json.loads(r.stdout)
    sp = lambda w: f'<span class="dp-t" data-do="look" data-word="{w}">{w}</span>'  # noqa: E731
    assert a[0] == f"{sp('a')} {sp('man-made')} {sp('object')}, {sp('taken')} {sp('as')} {sp('a')} {sp('whole')}."  # stop-words too
    assert a[1] == f"{sp('don’t')} &lt;{sp('b')}&gt;"  # escaped, never HTML
    assert a[2] == f"({sp('of')} 2 {sp('or')} {sp('more')})" and a[3] == ""


def test_v2_wiring():
    js = (LIVE_UI / "studio.js").read_text(encoding="utf-8")
    html = (LIVE_UI / "studio.html").read_text(encoding="utf-8")
    dj = (LIVE_UI / "dictionary.js").read_text(encoding="utf-8")
    css = (LIVE_UI / "studio.css").read_text(encoding="utf-8")
    assert 'dictSpeak: false, dictFirst: "simple", dictPics: true' in js  # read-on-tap is off by default
    assert '"dictSpeak", "dictFirst", "dictPics"' in js and 'dictSpeak: $("pDictSpeak").checked' in js
    assert '$("mDictSpeak").checked = !!prefs.dictSpeak' in js
    for sel in ('id="mDictSpeak"', 'id="pDictSpeak"', 'id="pDictFirst"', 'id="pDictPics"', 'data-feature="view.dict_speak"'):
        assert sel in html, sel
    assert "speakOnTap()" in dj and "if (opts.tap && speakOnTap()) speak(word)" in dj and "if (recording()) return;" in dj
    assert '"/live/dict/suggest?limit=8&q="' in dj and 'searchBox("wordsSearch")' in dj and "linkify(s.definition)" in dj
    assert 'referrerpolicy="no-referrer"' in dj and "fixImages" in dj  # offline: icon or nothing
    assert "body.dict-off > .dict-pop" in css and ".dict-pop .dp-t" in css
    feats = json.loads((LIVE_UI / "studio-features.json").read_text(encoding="utf-8"))
    sel = next(f["selector"] for f in feats["features"] if f["id"] == "dictionary")
    assert "#mDictSpeak" in sel and "#pDictFirst" in sel


# ------------------------------------------------------------------ server endpoints
@pytest.fixture
def server(tmp_path, monkeypatch):
    if not (DECK / "video.yaml").is_file():
        pytest.skip("deck not present")
    monkeypatch.setenv("KHORDEGIR_CONFIG_DIR", str(tmp_path / "config"))
    proj = tmp_path / DECK.name
    shutil.copytree(DECK, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings", "img"))
    srv = LiveApp(proj).make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def test_endpoints_suggest_emoji_status(server, packs):
    code, body, _ = _get(server + "/live/dict/suggest?q=Ban&limit=3")
    assert code == 200 and json.loads(body)["words"] == ["ban", "bank", "band"]
    code, body, h = _get(server + "/live/dict/emoji/1F34E.svg")
    assert code == 200 and body == SVG and h["Content-Type"].startswith("image/svg+xml")
    code, body, _ = _get(server + "/live/dict/emoji/NOPE.svg")
    assert code == 404
    code, body, _ = _get(server + "/live/dict/status")
    j = json.loads(body)
    assert j["simple"] and j["pictures"] and "learner" in j
    code, body, _ = _get(server + "/live/dict?word=ran")  # backward compatible JSON + the new fields
    j = json.loads(body)
    assert code == 200 and j["simple"][0]["lemma"] == "run" and j["pictures"] == [] and j["level"]["band"] == "very common"
    for k in ("word", "lemma", "groups", "senses", "synonyms", "antonyms", "fa", "sources", "saved", "pinned"):
        assert k in j, k


# ------------------------------------------------------------------ the popup in a real browser (data mocked)
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False

_S1 = {"id": "oewn-1", "pos": "noun", "lemma": "apple", "definition": "fruit with red or yellow or green skin", "examples": ["an apple a day"],
       "synonyms": [], "antonyms": [], "pictures": [{"thumb": "/live/dict/emoji/1F34E.svg", "full": "/live/dict/emoji/1F34E.svg",
                                                      "page": "https://commons.wikimedia.org/wiki/File:Honeycrisp.jpg", "file": "Honeycrisp.jpg",
                                                      "licence": "CC BY-SA 3.0", "licence_url": "https://creativecommons.org/licenses/by-sa/3.0",
                                                      "artist": "Jonathunder", "credit": "Jonathunder · CC BY-SA 3.0 · Wikimedia Commons"}]}
_S2 = {"id": "oewn-2", "pos": "noun", "lemma": "apple", "definition": "native Eurasian tree", "examples": [], "synonyms": ["orchard apple tree"],
       "antonyms": [], "pictures": []}
APPLE = {"ok": True, "word": "apple", "lemma": "apple", "lemmas": [], "ipa": "/ˈæpəl/", "pos": ["noun"],
         "groups": [{"pos": "noun", "lemma": "apple", "senses": [_S1, _S2], "examples": ["an apple a day"], "synonyms": ["orchard apple tree"], "antonyms": []}],
         "senses": [_S1, _S2], "examples": [], "synonyms": [], "antonyms": [], "fa": [], "sources": ["test"],
         "simple": [{"pos": "noun", "word": "apple", "lemma": "apple", "source": "simple", "source_name": "Simple English Wiktionary (CC BY-SA 4.0)",
                     "senses": [{"id": "simple:apple:noun:0", "pos": "noun", "definition": "An apple is a sweet fruit.", "examples": ["I ate an apple."], "labels": []}]}],
         "level": {"zipf": 4.76, "band": "common"},
         "pictures": [dict(_S1, picture=_S1["pictures"][0], emoji=None)]}


def _fake(monkeypatch):
    calls = []

    def look(w):
        w = dic.normalize(w); calls.append(w)
        if w == "apple":
            return dict(APPLE)
        return {"ok": True, "word": w, "lemma": w, "lemmas": [], "ipa": "", "groups": [], "senses": [], "fa": [], "sources": [],
                "simple": [{"pos": "noun", "word": w, "lemma": w, "source": "simple", "source_name": "x",
                            "senses": [{"id": f"simple:{w}:noun:0", "pos": "noun", "definition": f"The meaning of {w}.", "examples": [], "labels": []}]}],
                "level": {}, "pictures": []}
    monkeypatch.setattr(dic, "lookup", look)
    monkeypatch.setattr(dic, "suggest", lambda q, limit=8: [x for x in ("apple", "apricot", "apron") if x.startswith(q.lower())][:limit])
    return calls


@pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
def test_popup_v2_in_browser(server, monkeypatch, packs, tmp_path):
    calls = _fake(monkeypatch)
    errs = []
    shots = Path(os.environ.get("KHORDEGIR_SHOTS") or tmp_path)
    with sync_playwright() as pw:
        try:
            b = pw.chromium.launch(args=["--no-proxy-server"])
        except Exception as e:  # pragma: no cover - missing system libraries
            pytest.skip(f"chromium does not start: {e}")
        pg = b.new_page(viewport={"width": 1400, "height": 900})
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(server + "/studio")
        pg.wait_for_function("window.studio && studio.ready && document.querySelector('#now').textContent.length > 20", timeout=30000)
        pg.evaluate("window.__spoken = []; addEventListener('khordegir:dict-speak', (e) => __spoken.push(e.detail.text))")
        assert pg.evaluate("studio.prefs().dictSpeak") is False
        pg.evaluate("KhordegirDict.showWord('apple', {left: 300, top: 200, right: 340, bottom: 220, width: 40, height: 20}, '', {tap: true})")
        pg.wait_for_selector("#dictPop .dp-sgrp", timeout=10000)
        assert pg.evaluate("__spoken.length") == 0  # off by default: nothing read aloud
        txt = pg.inner_text("#dictPop")
        assert txt.index("An apple is a sweet fruit.") < txt.index("fruit with red or yellow")  # Simple first, WordNet as "More detail"
        assert "more detail · wordnet" in txt.lower() and "common" in txt
        # pictures: one gallery at the bottom, under more… — nothing loads until it is opened
        assert pg.query_selector("#dictPop .dp-gal img") is None and pg.query_selector("#dictPop .dp-sthumb") is None
        pg.click("#dictPop [data-do=more]")
        pg.wait_for_selector("#dictPop .dp-gal img", timeout=5000)
        assert pg.evaluate("[...document.querySelectorAll('#dictPop .dp-body > *')].findIndex((e) => e.matches('.dp-gal')) > [...document.querySelectorAll('#dictPop .dp-body > *')].findIndex((e) => e.matches('.dp-grp'))")
        pg.screenshot(path=str(shots / "dict-v2-popup.png"))
        # tap a picture → enlarged with its author + licence; Esc goes back to the entry
        pg.click("#dictPop .dp-gal button")
        pg.wait_for_selector("#dictPop .dp-zoom:not([hidden]) .dp-credit", timeout=5000)
        cr = pg.inner_text("#dictPop .dp-credit")
        assert "Jonathunder" in cr and "CC BY-SA 3.0" in cr and "Wikimedia Commons" in cr
        pg.screenshot(path=str(shots / "dict-v2-zoom.png"))
        pg.keyboard.press("Escape")
        assert pg.evaluate("document.querySelector('#dictPop .dp-zoom').hidden && !document.querySelector('#dictPop').hidden")
        # a word inside a definition is a link: looks it up, ← comes back
        pg.click("#dictPop .dp-sgrp .dp-t[data-word=sweet]")
        pg.wait_for_function("document.querySelector('#dictPop .dp-word').textContent === 'sweet'", timeout=5000)
        pg.wait_for_function("document.querySelector('#dictPop').innerText.includes('The meaning of sweet.')", timeout=5000)
        pg.click("#dictPop [data-do=back]")
        pg.wait_for_selector("#dictPop .dp-sgrp .dp-t[data-word=fruit]", timeout=5000)
        assert pg.evaluate("document.activeElement === document.body")  # taps never take the keyboard
        # 🔍 search with offline autocomplete
        pg.click("#dictPop .dp-q"); pg.keyboard.type("apr")
        pg.wait_for_selector("#dictPop .dp-sugg:not([hidden]) [data-word=apricot]", timeout=5000)
        pg.keyboard.press("ArrowDown"); pg.keyboard.press("Enter")
        pg.wait_for_function("document.querySelector('#dictPop .dp-word').textContent === 'apricot'", timeout=5000)
        assert pg.evaluate("document.activeElement === document.body")  # Enter hands the keyboard back to the prompter
        pg.click("#dictPop [data-do=back]")
        pg.wait_for_selector("#dictPop .dp-sgrp .dp-t[data-word=fruit]", timeout=5000)
        # read-on-click: View → Dictionary: read the word aloud when tapped
        pg.evaluate("document.querySelector('#mDictSpeak').click()")
        pg.wait_for_function("studio.prefs().dictSpeak === true", timeout=5000)
        pg.click("#dictPop .dp-sgrp .dp-t[data-word=fruit]")
        pg.wait_for_function("__spoken.includes('fruit')", timeout=5000)
        assert pg.evaluate("document.activeElement === document.body")
        # Preferences → Prompter has the same toggle, plus Show first: WordNet
        pg.keyboard.press("Escape")
        pg.evaluate("document.querySelector('[data-act=prefs][data-tab=prompter]').click()")
        pg.wait_for_selector("#dlgPrefs[open] #pDictSpeak", timeout=5000)
        assert pg.is_checked("#pDictSpeak") and pg.input_value("#pDictFirst") == "simple" and pg.is_checked("#pDictPics")
        pg.select_option("#pDictFirst", "wordnet"); pg.click("#prefsSave")
        pg.wait_for_function("studio.prefs().dictFirst === 'wordnet'", timeout=5000)
        pg.evaluate("KhordegirDict.showWord('apple', {left: 300, top: 200, right: 340, bottom: 220, width: 40, height: 20}, '', {tap: true})")
        pg.wait_for_selector("#dictPop .dp-sgrp", timeout=10000)
        txt = pg.inner_text("#dictPop")
        assert txt.index("fruit with red or yellow") < txt.index("An apple is a sweet fruit.") and "simple definitions" in txt.lower()
        # never while recording: no popup, nothing read aloud
        n = pg.evaluate("__spoken.length")
        pg.keyboard.press("Escape")
        pg.evaluate("document.body.classList.add('recording')")
        pg.evaluate("KhordegirDict.showWord('apple', {left: 300, top: 200, right: 340, bottom: 220, width: 40, height: 20}, '', {tap: true})")
        time.sleep(0.5)
        assert pg.evaluate("__spoken.length") == n and pg.evaluate("document.querySelector('#dictPop').hidden")
        pg.evaluate("document.body.classList.remove('recording')")
        # ★ My words has the same 🔍 box: the popup opens over the dialog
        pg.evaluate("document.querySelector('[data-act=myWords]').click()")
        pg.wait_for_selector("#dlgWords[open] #wordsSearch", timeout=5000)
        pg.click("#wordsSearch"); pg.keyboard.type("apple"); pg.keyboard.press("Enter")
        pg.wait_for_function("document.querySelector('#dlgWords #dictPop') && !document.querySelector('#dictPop').hidden && document.querySelector('#dictPop .dp-word').textContent === 'apple'", timeout=5000)
        assert pg.evaluate("document.querySelector('#dlgWords').open")  # Enter did not submit / close the dialog
        pg.screenshot(path=str(shots / "dict-v2-mywords.png"))
        b.close()
    assert errs == [], errs
    assert "sweet" in calls and "apricot" in calls


# ------------------------------------------------------------------ real data (after `khordegir dictionary --install`)
needs_v2 = pytest.mark.skipif(not all((REAL / n).is_file() for n in ("wn/ok", "en-ipa.ok", "en-simple.ok", "en-pictures.ok")),
                              reason="dictionary v2 data not installed (python3 -m khordegir dictionary --install)")


@needs_v2
def test_real_v2_lookups(monkeypatch):
    monkeypatch.setenv("KHORDEGIR_DICT_DIR", str(REAL)); dic.reset()
    st = dic.status()
    assert st["complete"] and st["learner"] and int(st["pictures_stats"]["senses_with_pictures"]) > 20000
    r = dic.lookup("apple")
    assert r["simple"][0]["senses"][0]["definition"].startswith("An apple is")
    first = r["pictures"][0]
    assert "fruit" in first["definition"] and first["picture"]["thumb"].startswith("https://commons.wikimedia.org/wiki/Special:FilePath/")
    assert first["picture"]["licence"] and first["emoji"]["hex"] == "1F34E"
    r = dic.lookup("bank")
    assert any("financial" in p["definition"] for p in r["pictures"]) and "money" in r["simple"][0]["senses"][0]["definition"]
    for w in ("dog", "bicycle", "run", "happy", "remarkable"):
        r = dic.lookup(w)
        assert r["ok"] and r["simple"] and r["level"].get("band"), w
    assert dic.lookup("running")["simple"][0]["lemma"] == "run" and dic.lookup("news")["simple"][0]["lemma"] == "news"
    assert dic.suggest("remar")[0] == "remarkable"
    dic.reset()
