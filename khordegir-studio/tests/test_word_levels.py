"""Word Levels: learn the dictionary's words world by world, the most useful first (word_levels.py, live_ui/wordlevels.js).

Python: building the worlds and levels from a small fake dictionary (a simple-definition pack + a fake WordNet category),
the cached index, stars / unlocking / "most valuable next", the progress store (feeding Word Play's spaced review) and
the endpoints. node: the pure JS logic. A real browser (dictionary mocked) opens the map, plays a level and unlocks the
next when Playwright + Chromium are installed."""
import json
import os
import re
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
from khordegir import word_levels as wlv
from khordegir.dictionary import WordList
from khordegir.live import LiveApp
from khordegir.project import PKG_DIR
from khordegir.word_progress import WordProgress

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
LIVE_UI = PKG_DIR / "live_ui"
_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))

# ------------------------------------------------------------------ a small fake dictionary
# word → (zipf, lexicographer file of its first sense, part of speech, has a Simple English Wiktionary entry)
FOOD = ["water", "food", "coffee", "bread", "apple", "milk", "cheese", "rice", "soup", "egg", "sugar", "salt",
        "butter", "cake", "honey", "pepper", "onion", "garlic", "lemon", "grape", "melon", "peach", "plum"]
FAKE = {w: (6.0 - i * 0.1, "noun.food", "n", True) for i, w in enumerate(FOOD)}  # 23 words: 10 + 13 (the last 3 join level 2)
FAKE.update({
    "mother": (5.3, "noun.person", "n", True), "teacher": (4.9, "noun.person", "n", True), "farmer": (4.2, "noun.person", "n", False),
    "run": (5.5, "verb.motion", "v", True), "walk": (5.2, "verb.motion", "v", True),
    "happy": (5.4, "adj.all", "a", True), "quickly": (4.8, "adv.all", "r", True),
    "dog": (5.3, "noun.animal", "n", True),
    "obscurity": (2.2, "noun.state", "n", True),      # below MIN_ZIPF: too obscure
    "badword": (5.0, "noun.person", "n", True),       # its main meaning is labelled vulgar
    "head": (5.0, "noun.body", "n", True),            # one vulgar slang sense among many: stays
    "london": (5.5, "noun.location", "n", False),     # a name (only capitalised)
    "the": (7.7, None, "", True),                     # no WordNet sense: a function word
    "ran": (5.0, "verb.motion", "v", False),          # an inflection of run without its own entry
    "fuck": (5.0, "verb.contact", "v", True),         # the block list
    "fancy": (4.0, "noun.tops", "n", True),           # a lexfile outside every world
})


def make_pack(path: Path, words=FAKE):
    c = sqlite3.connect(str(path))
    c.executescript("""CREATE TABLE meta (k TEXT PRIMARY KEY, v TEXT);
      CREATE TABLE entry (word TEXT PRIMARY KEY, simple TEXT, wikt TEXT, zipf REAL) WITHOUT ROWID;
      CREATE TABLE form (form TEXT PRIMARY KEY, word TEXT) WITHOUT ROWID;
      CREATE TABLE headword (word TEXT PRIMARY KEY, zipf REAL) WITHOUT ROWID;""")
    pos_name = {"n": "noun", "v": "verb", "a": "adj", "r": "adv", "": "det"}
    for w, (z, lex, pos, simple) in words.items():
        senses = [{"d": f"The meaning of {w}.", "x": [], "t": []}]
        if w == "badword":
            senses = [{"d": "A rude word.", "x": [], "t": ["vulgar", "slang"]}]
        if w == "head":
            senses = [{"d": "The top part of the body.", "x": [], "t": []}, {"d": "Slang.", "x": [], "t": ["vulgar"]}]
        g = [{"pos": pos_name[pos], "word": "London" if w == "london" else w, "senses": senses}]
        c.execute("INSERT INTO entry VALUES (?,?,?,?)", (w, json.dumps(g) if simple else None, None if simple else json.dumps(g), z))
        c.execute("INSERT INTO headword VALUES (?,?)", (w, z))
    c.execute("DELETE FROM entry WHERE word = 'ran'")
    c.execute("INSERT INTO form VALUES ('ran', 'run')")
    c.commit(); c.close()


def fake_category(word, prefer):
    z, lex, pos, _ = FAKE.get(word, (0, None, "", False))
    if not lex or word == "london":
        return None
    return pos, lex


@pytest.fixture
def fakedict(tmp_path, monkeypatch):
    d = tmp_path / "dict"; (d / "wn").mkdir(parents=True)
    monkeypatch.setenv("KHORDEGIR_DICT_DIR", str(d))
    make_pack(d / "en-simple.sqlite"); (d / "en-simple.ok").write_text("test")
    (d / "wn" / "wn.db").write_text("fake"); (d / "wn" / "ok").write_text("test")  # WordNet "installed" (category faked)
    monkeypatch.setattr(wlv, "_wn_category", fake_category)
    monkeypatch.setattr(dic, "_wordnet", lambda: None)
    dic.reset(); wlv.reset()
    yield d
    dic.reset(); wlv.reset()


# ------------------------------------------------------------------ building the levels
def test_build_levels_from_fake_dictionary(fakedict):
    idx = wlv.build(wlv.candidates(fake_category))
    worlds = {w["id"]: w for w in idx["worlds"]}
    allw = {x for w in idx["worlds"] for lv in w["levels"] for x in lv["words"]}
    # excluded: too obscure, offensive (labelled / block list), a name, a function word, an inflection, no world
    for bad in ("obscurity", "badword", "london", "the", "ran", "fuck", "fancy"):
        assert bad not in allw, bad
    assert "head" in allw and "farmer" in allw  # one vulgar slang sense does not drop a word; Wiktionary-only words count
    food = worlds["food"]
    assert food["name"] == "Food & Drink" and food["words"] == 23
    assert [len(lv["words"]) for lv in food["levels"]] == [10, 13]  # a last chunk of 3 joins the level before it
    assert food["levels"][0]["words"][:3] == ["water", "food", "coffee"]  # the most valuable first
    assert food["levels"][0]["band"] == "very common" and food["levels"][1]["band"] in ("common", "very common")
    assert worlds["people"]["levels"][0]["words"] == ["mother", "teacher", "farmer"]
    assert worlds["motion"]["levels"][0]["words"] == ["run", "walk"]
    assert worlds["describing"]["levels"][0]["words"] == ["happy", "quickly"]  # adjectives + adverbs
    assert worlds["body"]["levels"][0]["words"] == ["head"]
    # value: a Simple English Wiktionary entry (+0.25) outranks a slightly more frequent Wiktionary-only word
    idx2 = wlv.build([{"word": "aa", "zipf": 4.1, "world": "food", "simple": False}, {"word": "bb", "zipf": 4.0, "world": "food", "simple": True}])
    assert idx2["worlds"][0]["levels"][0]["words"] == ["bb", "aa"]
    # 10–16 friendly worlds cover the WordNet categories; every lexfile maps to one world
    assert 10 <= len(wlv.WORLDS) <= 16 and len(wlv.LEX2WORLD) == sum(len(w[4]) for w in wlv.WORLDS)


def test_max_levels_cap(monkeypatch):
    monkeypatch.setattr(wlv, "MAX_LEVELS", 2)
    idx = wlv.build({"word": f"w{i:03d}", "zipf": 6 - i / 100, "world": "food", "simple": True} for i in range(55))
    assert [len(l["words"]) for l in idx["worlds"][0]["levels"]] == [10, 10] and idx["words"] == 20


def test_cached_index_and_background_build(fakedict):
    got = wlv.get_index()  # no cache yet: built in the background
    assert got["building"] or got["ready"]
    for _ in range(100):
        got = wlv.get_index()
        if got["ready"]:
            break
        time.sleep(0.05)
    assert got["ready"] and got["index"]["words"] > 30
    doc = json.loads((fakedict / "word-levels.json").read_text())
    assert doc["fingerprint"] == wlv.fingerprint() and doc["version"] == wlv.VERSION
    wlv.reset()
    assert wlv.load_cached()["words"] == got["index"]["words"]  # from the disk cache
    # a changed pack → a new fingerprint → rebuilt
    p = fakedict / "en-simple.sqlite"; os.utime(p, (time.time() + 100, time.time() + 100)); wlv.reset()
    assert wlv.load_cached() is None


def test_not_installed(tmp_path, monkeypatch):
    monkeypatch.setenv("KHORDEGIR_DICT_DIR", str(tmp_path / "none")); dic.reset(); wlv.reset()
    got = wlv.get_index()
    assert not got["ready"] and not got["building"] and "dictionary" in got["error"] and "--install" in got["hint"]
    with pytest.raises(dic.NotInstalled):
        list(wlv.candidates(fake_category))


# ------------------------------------------------------------------ stars, unlocking, the most valuable next level
IDX = {"words": 60, "worlds": [
    {"id": "food", "name": "Food & Drink", "icon": "🍎", "levels": [
        {"n": 1, "words": ["f" + c for c in "abcdefghij"], "zipf": 5.5, "band": "very common"},
        {"n": 2, "words": ["g" + c for c in "abcdefghij"], "zipf": 4.6, "band": "common"},
        {"n": 3, "words": ["h" + c for c in "abcdefghij"], "zipf": 3.9, "band": "less common"}]},
    {"id": "people", "name": "People", "icon": "🧑", "levels": [
        {"n": 1, "words": ["p" + c for c in "abcdefghij"], "zipf": 5.2, "band": "very common"},
        {"n": 2, "words": ["q" + c for c in "abcdefghij"], "zipf": 4.8, "band": "common"},
        {"n": 3, "words": ["r" + c for c in "abcdefghij"], "zipf": 4.0, "band": "common"}]}]}


def test_stars_unlock_and_next():
    assert [wlv.stars_for(r, 10) for r in (7, 8, 9, 10)] == [0, 1, 2, 3] and wlv.stars_for(0, 0) == 0
    lv = {}
    assert wlv.unlocked(lv, "food", 1) and not wlv.unlocked(lv, "food", 2)
    assert wlv.next_level(IDX, lv)["world"] == "food" and wlv.next_level(IDX, lv)["level"] == 1  # 5.5 > 5.2
    lv["food:1"] = {"stars": 1}
    assert wlv.unlocked(lv, "food", 2) and not wlv.unlocked(lv, "food", 3)
    n = wlv.next_level(IDX, lv)
    assert (n["world"], n["level"]) == ("people", 1)            # people 1 (5.2) beats food 2 (4.6)
    lv["people:1"] = {"stars": 2}
    assert (wlv.next_level(IDX, lv)["world"], wlv.next_level(IDX, lv)["level"]) == ("people", 2)  # 4.8 > 4.6
    lv["food:2"] = {"stars": 0}                                  # played, not passed: still the next one in its world
    assert wlv.next_level(IDX, lv)["level"] == 2
    for k in ("food:2", "food:3", "people:2", "people:3"):
        lv[k] = {"stars": 3}
    assert wlv.next_level(IDX, lv) is None
    s = wlv.summary(IDX, lv)
    assert s["levels_passed"] == 6 and s["stars"] == 1 + 2 + 12 and s["max_stars"] == 18 and s["words_done"] == 60


def _results(words, right):
    return [{"word": w, "correct": i < right} for i, w in enumerate(words)]


def _reviews(words, right, day="2026-12-24"):
    return [{"word": w, "box": 2 if i < right else 1, "due": "2026-12-26" if i < right else day, "reps": 1 if i < right else 0,
             "right": 1 if i < right else 0, "wrong": 0 if i < right else 1, "last": day} for i, w in enumerate(words)]


def test_progress_store_unlock_and_spaced_review(tmp_path):
    lp = wlv.LevelProgress(tmp_path)
    f1 = IDX["worlds"][0]["levels"][0]["words"]
    with pytest.raises(ValueError):  # level 2 is still locked
        lp.update(IDX, {"day": "2026-12-24", "world": "food", "level": 2, "results": _results(f1, 10)})
    with pytest.raises(ValueError):
        lp.update(IDX, {"world": "food", "level": 9, "results": []})
    # 7 / 10: not passed — no star, the words do not join My words, XP + streak still count
    r = lp.update(IDX, {"day": "2026-12-24", "world": "food", "level": 1, "results": _results(f1, 7),
                        "reviews": _reviews(f1, 7), "xp": 70, "rounds": 10})
    assert r["level"]["stars"] == 0 and not r["level"]["passed"] and r["stats"]["xp"] == 70 and r["stats"]["streak"] == 1
    assert WordList(tmp_path).all() == [] and not wlv.unlocked(r["progress"]["levels"], "food", 2)
    # 9 / 10: passed (2 stars) → level 2 opens, the 10 words join My words with their Leitner state
    r = lp.update(IDX, {"day": "2026-12-24", "world": "food", "level": 1, "results": _results(f1, 9) + [{"word": "zzz", "correct": True}],
                        "reviews": _reviews(f1, 9) + [{"word": "intruder", "box": 5, "due": "2027-01-01"}],
                        "meanings": {"fa": "the first word"}, "xp": 90, "rounds": 10})
    L = r["level"]
    assert L["stars"] == 2 and L["passed"] and L["unlocked_next"] and L["right"] == 9 and L["plays"] == 2
    assert wlv.unlocked(r["progress"]["levels"], "food", 2) and r["next"]["level"] in (1, 2)
    saved = {w["word"]: w for w in WordList(tmp_path).all()}
    assert sorted(saved) == sorted(f1) and saved["fa"]["definition"] == "the first word" and "intruder" not in saved
    wp = WordProgress(tmp_path).snapshot("2026-12-24")
    assert wp["progress"]["fa"]["box"] == 2 and wp["progress"]["fj"]["box"] == 1 and wp["due"] == 1  # the missed word is due today
    assert r["review_due"] == 1 and r["stats"]["xp"] == 160
    # a worse replay keeps the best stars
    r = lp.update(IDX, {"day": "2026-12-25", "world": "food", "level": 1, "results": _results(f1, 2), "xp": 0, "rounds": 10})
    assert r["progress"]["levels"]["food:1"]["stars"] == 2 and r["progress"]["levels"]["food:1"]["best"] == 0.9
    # feed off: a passed level adds nothing new to My words; words already saved are still reviewed
    lp.update(IDX, {"day": "2026-12-25", "settings": {"feed": False}})
    assert lp.load()["settings"]["feed"] is False
    g1 = IDX["worlds"][0]["levels"][1]["words"]
    WordList(tmp_path).add({"word": "ga", "definition": "x"})
    r = lp.update(IDX, {"day": "2026-12-25", "world": "food", "level": 2, "results": _results(g1, 10), "reviews": _reviews(g1, 10, "2026-12-25")})
    assert r["level"]["stars"] == 3 and "gb" not in {w["word"] for w in WordList(tmp_path).all()}
    assert WordProgress(tmp_path).snapshot("2026-12-25")["progress"]["ga"]["box"] == 2
    # close mid-level: only XP / rounds (no level, no new words)
    r = lp.update(IDX, {"day": "2026-12-25", "xp": 12, "rounds": 1})
    assert r["level"] == {} and r["stats"]["xp"] == 172
    assert (tmp_path / "levels-progress.json").is_file() and (tmp_path / "words-progress.json").is_file()
    with pytest.raises(ValueError):
        lp.update(IDX, {"results": "nope"})
    (tmp_path / "levels-progress.json").write_text("{broken")
    assert lp.load()["levels"] == {} and lp.load()["settings"]["feed"] is True


def test_level_words_pool():
    r = wlv.level_words(IDX, "food", 2)
    assert r["words"] == IDX["worlds"][0]["levels"][1]["words"] and r["n"] == 2 and r["levels"] == 3
    assert len(r["pool"]) == 12 and not set(r["pool"]) & set(r["words"])
    with pytest.raises(ValueError):
        wlv.level_words(IDX, "food", 7)
    pw = wlv.public_worlds(IDX)
    assert pw[0]["levels"][0] == {"n": 1, "band": "very common", "zipf": 5.5, "count": 10} and "words" not in pw[0]["levels"][0]


# ------------------------------------------------------------------ endpoints
def _req(url, body=None):
    data = None if body is None else (body if isinstance(body, bytes) else json.dumps(body).encode())
    r = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"} if data is not None else {})
    try:
        x = _NOPROXY.open(r, timeout=20)
        return x.status, json.loads(x.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


@pytest.fixture
def server(tmp_path, monkeypatch, fakedict):
    if not (DECK / "video.yaml").is_file():
        pytest.skip("deck not present")
    monkeypatch.setenv("KHORDEGIR_CONFIG_DIR", str(tmp_path / "config"))
    proj = tmp_path / DECK.name
    shutil.copytree(DECK, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings", "img"))
    app = LiveApp(proj)
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", Path(app.store.folder)
    srv.shutdown()


def test_endpoints(server):
    url, folder = server
    code, j = _req(url + "/live/levels?today=2026-12-24")
    assert code == 200 and j["ok"]
    for _ in range(100):
        if j.get("ready"):
            break
        assert j["building"]
        time.sleep(0.05)
        code, j = _req(url + "/live/levels?today=2026-12-24")
    assert j["ready"] and j["next"]["world"] == "food" and j["summary"]["stars"] == 0 and j["stats"]["xp"] == 0
    food = next(w for w in j["worlds"] if w["id"] == "food")
    assert [l["count"] for l in food["levels"]] == [10, 13] and "words" not in food["levels"][0]
    code, lv = _req(url + "/live/levels/level?world=food&n=1")
    assert code == 200 and lv["words"][0] == "water" and len(lv["words"]) == 10 and lv["pool"]
    assert _req(url + "/live/levels/level?world=food&n=9")[0] == 404
    code, r = _req(url + "/live/levels/progress", {"day": "2026-12-24", "world": "food", "level": 2, "results": []})
    assert code == 400 and "locked" in r["error"]
    code, r = _req(url + "/live/levels/progress", {"day": "2026-12-24", "world": "food", "level": 1, "results": _results(lv["words"], 10),
                                                    "reviews": _reviews(lv["words"], 10), "xp": 100, "rounds": 10})
    assert code == 200 and r["level"]["stars"] == 3 and r["level"]["unlocked_next"] and r["summary"]["stars"] == 3
    assert len(_req(url + "/live/words")[1]["words"]) == 10
    assert _req(url + "/live/words/progress?today=2026-12-24")[1]["progress"]["water"]["box"] == 2
    assert _req(url + "/live/levels/progress", b"[1]")[0] == 400 and _req(url + "/live/levels/progress", b"{x")[0] == 400


# ------------------------------------------------------------------ JS logic (node)
def _node(body):
    if not shutil.which("node"):
        pytest.skip("node not installed")
    js = (LIVE_UI / "wordlevels.js").read_text(encoding="utf-8")
    harness = "const window = {};\n" + js.replace("(typeof window !== \"undefined\" ? window : globalThis)", "(window)") + "\nconst L = window.KhordegirWordLevels;\n" + body
    r = subprocess.run(["node", "-e", harness], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_js_logic_matches_python():
    worlds = wlv.public_worlds(IDX)
    cases = [{}, {"food:1": {"stars": 1}}, {"food:1": {"stars": 1}, "people:1": {"stars": 2}}, {"food:1": {"stars": 3}, "food:2": {"stars": 0}}]
    a = _node(f"const W = {json.dumps(worlds)}, C = {json.dumps(cases)};\n"
              "console.log(JSON.stringify({next: C.map((c) => L.nextLevel(W, c)), stars: [7, 8, 9, 10].map((r) => L.starsFor(r, 10)),"
              " unl: [L.unlocked({}, 'food', 1), L.unlocked({}, 'food', 2), L.unlocked(C[1], 'food', 2)], info: L.worldInfo(W[0], C[3]),"
              " tot: L.totals(W, C[2]), st: L.starText(2)}));")
    for c, got in zip(cases, a["next"]):
        exp = wlv.next_level(IDX, c)
        assert (got["world"], got["level"]) == (exp["world"], exp["level"]), c
    assert a["stars"] == [0, 1, 2, 3] and a["unl"] == [True, False, True]
    assert a["info"] == {"passed": 1, "stars": 3, "current": 2, "total": 3, "done": False}
    assert a["tot"] == {"stars": 3, "max": 18, "words": 60, "done": 20, "passed": 2} and a["st"] == "★★☆"


def test_wiring():
    html = (LIVE_UI / "studio.html").read_text(encoding="utf-8")
    js = (LIVE_UI / "wordlevels.js").read_text(encoding="utf-8")
    css = (LIVE_UI / "wordlevels.css").read_text(encoding="utf-8")
    assert 'id="mWordLevels"' in html and 'data-feature="view.word_levels"' in html
    assert "/live_ui/wordlevels.js" in html and "/live_ui/wordlevels.css" in html
    assert html.index("/live_ui/wordplay.js") < html.index("/live_ui/wordlevels.js")  # it reuses Word Play's logic
    assert 'id="wordsLevels"' in (LIVE_UI / "dictionary.js").read_text(encoding="utf-8")
    assert 'data-wp="levels"' in (LIVE_UI / "wordplay.js").read_text(encoding="utf-8")
    assert "if (recording()) { status(" in js and "!!prefs().dictSpeak && !recording()" in js and "sendBeacon" in js and "/live/dict/img?u=" in js
    assert "getContext(" not in js and "<canvas" not in js and "localStorage" not in js
    assert "body.recording dialog.wl" in css and "prefers-reduced-motion" in css
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b|rgba?\(", css)  # theme tokens only
    theme = (LIVE_UI / "theme.css").read_text(encoding="utf-8")
    dark = re.search(r":root \{(.*?)\n\}", theme, re.S).group(1)
    light = re.search(r':root\[data-color-scheme="light"\] \{(.*?)\n\}', theme, re.S).group(1)
    for t in set(re.findall(r"var\((--k-[\w-]+)", css)):
        assert t + ":" in dark and t + ":" in light, t
    feats = json.loads((LIVE_UI / "studio-features.json").read_text(encoding="utf-8"))
    assert any(f["id"] == "word_levels" for f in feats["features"])
    assert "Word Levels" in (ROOT / "STUDIO-FEATURES.md").read_text(encoding="utf-8")
    assert "Word Levels" in (ROOT / "docs" / "word-game.md").read_text(encoding="utf-8")


# ------------------------------------------------------------------ the game in a real browser (dictionary mocked)
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False


def _entry(w):
    w = dic.normalize(w)
    d = f"The meaning of {w} is something we learn."
    ex = [f"I like the {w} here."]
    sense = {"id": f"oewn-{w}", "pos": "noun", "definition": d.lower(), "examples": ex, "synonyms": [], "antonyms": []}
    return {"ok": True, "word": w, "lemma": w, "lemmas": [], "ipa": "/x/", "pos": ["noun"], "fa": [], "sources": [],
            "groups": [{"pos": "noun", "lemma": w, "senses": [sense], "examples": ex, "synonyms": [], "antonyms": []}], "senses": [sense],
            "simple": [{"pos": "noun", "word": w, "lemma": w, "source": "simple", "source_name": "x",
                        "senses": [{"id": f"simple:{w}", "pos": "noun", "definition": d, "examples": ex, "labels": []}]}],
            "level": {"zipf": 5, "band": "very common"}, "pictures": []}


def _answer(pg, wrong=False):
    st = pg.evaluate("(() => { const G = KhordegirWordLevels._state, r = G.rounds[G.i]; return {mode: r.mode, word: r.word, answer: r.answer, left: r.left, options: r.options}; })()")
    if st["mode"] == "listen":
        pg.fill("#wlType", "zzz" if wrong else st["word"]); pg.keyboard.press("Enter")
    elif st["mode"] == "pairs":
        tiles = "(w) => [...document.querySelectorAll('.wp-tile[data-wl=pr]')].findIndex((x) => x.dataset.w === w)"
        if wrong:  # the asked word with another word's meaning: a miss on it grades it wrong
            other = [x for x in st["left"] if x != st["word"]][0]
            pg.keyboard.press(str(st["left"].index(st["word"]) + 1))
            pg.keyboard.press(str(pg.evaluate(tiles, other) + 5))
        for k, w in enumerate(st["left"]):
            pg.keyboard.press(str(k + 1))
            pg.keyboard.press(str(pg.evaluate(tiles, w) + 5))
    else:
        k = (st["answer"] + 1) % len(st["options"]) if wrong else st["answer"]
        pg.click(f".wp-opt[data-i='{k}']")
    pg.wait_for_selector(".wp-next:not([hidden])", timeout=5000)
    return st


@pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
def test_word_levels_in_browser(server, monkeypatch, tmp_path):
    url, folder = server
    monkeypatch.setattr(dic, "lookup", _entry)
    wlv.rebuild(fake_category)  # the cached index, as after `dictionary --levels`
    shots = Path(os.environ.get("KHORDEGIR_SHOTS") or tmp_path)
    shots.mkdir(parents=True, exist_ok=True)
    errs, posts, imgs = [], [], []
    with sync_playwright() as pw:
        try:
            b = pw.chromium.launch(args=["--no-proxy-server"])
        except Exception as e:  # pragma: no cover - missing system libraries
            pytest.skip(f"chromium does not start: {e}")
        ctx = b.new_context(viewport={"width": 1280, "height": 860})
        ctx.route("https://**/*", lambda r: r.abort())
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("request", lambda r: (posts.append(r.url) if r.method == "POST" and "/live/levels/progress" in r.url else None,
                                    imgs.append(r.url) if "/live/dict/img" in r.url else None))
        pg.goto(url + "/studio")
        pg.wait_for_function("window.studio && studio.ready && window.KhordegirWordLevels && KhordegirWordLevels.open", timeout=30000)
        pg.evaluate("window.__spoken = []; addEventListener('khordegir:dict-speak', (e) => __spoken.push(e.detail.text))")
        # View → 🗺 Word Levels…: the map
        pg.evaluate("document.querySelector('#mWordLevels').click()")
        pg.wait_for_selector("#dlgWordLevels[open] .wl-world", timeout=15000)
        assert pg.locator(".wl-world").count() >= 5 and "Food & Drink" in pg.inner_text(".wl-nextbtn")
        assert "Level 1" in pg.inner_text(".wl-nextbtn")
        pg.screenshot(path=str(shots / "word-levels-map.png"))
        # a world: level 1 open, level 2 locked
        pg.click(".wl-world[data-id=food]")
        pg.wait_for_selector(".wl-worldview .wl-tile", timeout=5000)
        assert pg.locator(".wl-tile[data-n='1']").is_enabled() and pg.locator(".wl-tile[data-n='2']").is_disabled()
        pg.screenshot(path=str(shots / "word-levels-world.png"))
        # ★ Most valuable next (Enter on the map) → meet the words → the quiz
        pg.click(".wl-back")
        pg.wait_for_selector(".wl-nextbtn", timeout=5000)
        pg.keyboard.press("Enter")
        pg.wait_for_selector(".wl-study .wl-card", timeout=15000)
        assert pg.locator(".wl-card").count() == 10 and "water" in pg.inner_text(".wl-cards")
        pg.screenshot(path=str(shots / "word-levels-study.png"))
        pg.click("[data-wl=say][data-text=water]")
        pg.wait_for_function("__spoken.includes('water')", timeout=5000)
        # first try: 3 wrong → not passed, level 2 stays locked
        pg.click("[data-wl=quiz]")
        pg.wait_for_selector("#dlgWordLevels .wp-card", timeout=10000)
        n = pg.evaluate("KhordegirWordLevels._state.rounds.length")
        assert n == 10
        graded = set()
        for i in range(n):
            st = _answer(pg, wrong=i < 3)
            graded.add(st["word"])
            if i == 4:
                pg.screenshot(path=str(shots / "word-levels-round.png"))
            pg.keyboard.press("Enter")
        assert len(graded) == 10  # one round per level word
        pg.wait_for_selector(".wl-end", timeout=10000)
        end = pg.inner_text(".wl-end")
        assert "7 / 10 right" in end and "try again" in end, end
        assert pg.locator(".wl-bigstars .on").count() == 0
        assert len(posts) == 1, posts
        assert len(_req(url + "/live/words")[1]["words"]) == 0  # a failed level adds nothing to My words
        # try again: all right → 3 stars, level 2 opens
        pg.keyboard.press("Enter")  # ↻ Try again
        pg.wait_for_selector(".wl-study .wl-card", timeout=10000)
        pg.click("[data-wl=quiz]")
        pg.wait_for_selector("#dlgWordLevels .wp-card", timeout=10000)
        for i in range(10):
            assert errs == [], errs
            _answer(pg)
            pg.keyboard.press("Enter")
        pg.wait_for_selector(".wl-end", timeout=10000)
        end = pg.inner_text(".wl-end")
        assert "10 / 10 right" in end and "Level 2 is open" in end, end
        assert pg.locator(".wl-bigstars .on").count() == 3
        pg.screenshot(path=str(shots / "word-levels-end.png"))
        assert len(posts) == 2, posts  # one write per finished level, not one per answer
        doc = json.loads((folder / "levels-progress.json").read_text())
        assert doc["levels"]["food:1"]["stars"] == 3 and doc["levels"]["food:1"]["plays"] == 2
        words = {w["word"] for w in _req(url + "/live/words")[1]["words"]}
        assert len(words) == 10 and "water" in words  # learned words feed Word Play's spaced review
        wp = json.loads((folder / "words-progress.json").read_text())
        assert wp["words"]["water"]["box"] == 2 and wp["stats"]["streak"] == 1 and wp["stats"]["xp"] > 0
        # ▶ Level 2 (Enter): it opens
        pg.keyboard.press("Enter")
        pg.wait_for_selector(".wl-study .wl-card", timeout=10000)
        assert pg.locator(".wl-card").count() == 13 and "Level 2" in pg.inner_text(".wl-study")
        pg.click(".wl-back")
        pg.wait_for_selector(".wl-worldview", timeout=5000)
        assert pg.locator(".wl-tile[data-n='2']").is_enabled() and "★★★" in pg.inner_text(".wl-tile[data-n='1']")
        assert imgs == []  # no pictures in this dictionary: nothing fetched
        # 🗺 Levels in ★ My words and in Word Play open it too
        pg.keyboard.press("Escape")
        pg.evaluate("document.querySelector('[data-act=myWords]').click()")
        pg.wait_for_selector("#dlgWords[open] #wordsLevels", timeout=5000)
        pg.click("#wordsLevels")
        pg.wait_for_selector("#dlgWordLevels[open] .wl-world", timeout=10000)
        assert not pg.evaluate("document.querySelector('#dlgWords').open")
        assert "Level 2" in pg.inner_text(".wl-world[data-id=food]")
        pg.keyboard.press("Escape")
        pg.evaluate("KhordegirWordPlay.open()")
        pg.wait_for_selector("#dlgWordPlay[open] [data-wp=levels]", timeout=10000)
        pg.click("#dlgWordPlay [data-wp=levels]")
        pg.wait_for_selector("#dlgWordLevels[open] .wl-world", timeout=10000)
        assert not pg.evaluate("document.querySelector('#dlgWordPlay').open")
        # Record starts: it closes at once; it does not open while recording
        pg.evaluate("document.body.classList.add('recording')")
        pg.wait_for_function("!document.querySelector('#dlgWordLevels').open", timeout=5000)
        pg.evaluate("KhordegirWordLevels.open()")
        time.sleep(0.4)
        assert not pg.evaluate("document.querySelector('#dlgWordLevels').open")
        pg.evaluate("document.body.classList.remove('recording')")
        # light theme renders too
        pg.evaluate("document.documentElement.setAttribute('data-color-scheme', 'light')")
        pg.evaluate("KhordegirWordLevels.open()")
        pg.wait_for_selector("#dlgWordLevels[open] .wl-world", timeout=10000)
        pg.screenshot(path=str(shots / "word-levels-map-light.png"))
        b.close()
    assert errs == [], errs
