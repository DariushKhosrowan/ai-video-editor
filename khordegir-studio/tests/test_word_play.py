"""Word Play: the game that teaches the saved words (★ My words).

Python: the progress store (word_progress.py) and its endpoints. node: the game logic in live_ui/wordplay.js (Leitner
scheduler, session picking, distractors, modes, gap masking, spelling) on fixtures. A real browser (dictionary mocked)
plays a whole session with the keyboard and the mouse when Playwright + Chromium are installed."""
import json
import os
import shutil
import subprocess
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from khordegir import dictionary as dic
from khordegir.dictionary import WordList
from khordegir.live import LiveApp
from khordegir.project import PKG_DIR
from khordegir.word_progress import WordProgress

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
LIVE_UI = PKG_DIR / "live_ui"
_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _req(url, body=None):
    data = None if body is None else (body if isinstance(body, bytes) else json.dumps(body).encode())
    r = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"} if data is not None else {})
    try:
        x = _NOPROXY.open(r, timeout=20)
        return x.status, json.loads(x.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


# ------------------------------------------------------------------ progress store
def test_progress_store_streak_xp_due(tmp_path):
    wl = WordList(tmp_path)
    for w in ("apple", "brave", "river"):
        wl.add({"word": w, "definition": f"def of {w}"})
    wp = WordProgress(tmp_path)
    s = wp.snapshot("2026-12-23")
    assert s["total"] == 3 and s["due"] == 3 and s["new"] == 3 and s["stats"]["streak"] == 0 and s["stats"]["xp"] == 0
    r = wp.update({"day": "2026-12-23", "xp": 30, "rounds": 3, "reviews": [
        {"word": "Apple", "box": 2, "due": "2026-12-25", "reps": 1, "right": 1, "last": "2026-12-23"},
        {"word": "brave", "box": 1, "due": "2026-12-23", "wrong": 1},
        {"word": "ghost", "box": 3, "due": "2027-01-01"},            # not saved: ignored
        {"word": "river", "box": 9, "due": "not a day"},             # bad due: ignored
    ]})
    assert r["updated"] == 2 and r["progress"]["apple"]["box"] == 2 and "ghost" not in r["progress"]
    assert r["due"] == 2 and r["new"] == 1 and r["stats"]["xp"] == 30 and r["stats"]["streak"] == 1 and r["stats"]["played_today"]
    # same day again: streak stays; next day: +1; box clamped to 1..5
    wp.update({"day": "2026-12-23", "xp": 5, "rounds": 1, "reviews": []})
    r = wp.update({"day": "2026-12-24", "xp": 10, "rounds": 1, "reviews": [{"word": "river", "box": 99, "due": "2026-12-28"}]})
    assert r["stats"]["streak"] == 2 and r["stats"]["xp"] == 45 and r["stats"]["days"] == 2 and r["progress"]["river"]["box"] == 5
    assert wp.snapshot("2026-12-25")["stats"]["streak"] == 2       # still alive the day after
    assert wp.snapshot("2026-12-26")["stats"]["streak"] == 0       # a missed day breaks it
    r = wp.update({"day": "2026-12-27", "xp": 10, "rounds": 1, "reviews": []})
    assert r["stats"]["streak"] == 1 and r["stats"]["best"] == 2
    r = wp.update({"day": "2026-12-20", "xp": 1, "rounds": 1, "reviews": []})  # a skewed clock never breaks the streak
    assert r["stats"]["streak"] == 1 and r["stats"]["day"] == "2026-12-27"
    # a removed word drops out (and does not come back)
    wl.remove("apple")
    r = wp.update({"day": "2026-12-27", "reviews": [{"word": "apple", "box": 3, "due": "2027-01-01"}]})
    assert "apple" not in r["progress"] and "apple" not in json.loads((tmp_path / "words-progress.json").read_text())["words"]
    assert (tmp_path / "words.json").is_file()  # beside words.json
    with pytest.raises(ValueError):
        wp.update({"reviews": "nope"})


def test_progress_store_survives_a_broken_file(tmp_path):
    WordList(tmp_path).add({"word": "apple"})
    (tmp_path / "words-progress.json").write_text("{not json", encoding="utf-8")
    s = WordProgress(tmp_path).snapshot("2026-12-23")
    assert s["ok"] and s["due"] == 1 and s["progress"] == {}


# ------------------------------------------------------------------ endpoints
@pytest.fixture
def server(tmp_path, monkeypatch):
    if not (DECK / "video.yaml").is_file():
        pytest.skip("deck not present")
    monkeypatch.setenv("KHORDEGIR_CONFIG_DIR", str(tmp_path / "config"))
    proj = tmp_path / DECK.name
    shutil.copytree(DECK, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings", "img"))
    app = LiveApp(proj)
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    srv.app_folder = Path(app.store.folder)
    yield f"http://127.0.0.1:{srv.server_address[1]}", srv.app_folder
    srv.shutdown()


def test_progress_endpoints(server):
    url, folder = server
    for w in ("apple", "brave"):
        assert _req(url + "/live/words", {"word": w, "definition": "x"})[0] == 200
    code, j = _req(url + "/live/words/progress?today=2026-12-23")
    assert code == 200 and j["ok"] and j["due"] == 2 and j["total"] == 2 and j["today"] == "2026-12-23"
    code, j = _req(url + "/live/words/progress", {"day": "2026-12-23", "xp": 22, "rounds": 2,
                                                   "reviews": [{"word": "apple", "box": 2, "due": "2026-12-25", "reps": 1, "right": 1}]})
    assert code == 200 and j["updated"] == 1 and j["due"] == 1 and j["stats"]["xp"] == 22 and j["stats"]["streak"] == 1
    assert json.loads((folder / "words-progress.json").read_text())["words"]["apple"]["due"] == "2026-12-25"
    code, j = _req(url + "/live/words/progress", b"[1, 2]")
    assert code == 400 and j["ok"] is False
    code, j = _req(url + "/live/words/progress", b"{broken")
    assert code == 400
    # the saved words endpoints are unchanged
    code, j = _req(url + "/live/words")
    assert code == 200 and [w["word"] for w in j["words"]] == ["brave", "apple"]


# ------------------------------------------------------------------ JS logic (node)
CARDS_JS = r"""
const mk = (word, meaning, o) => Object.assign({ word, lemma: word, pos: "noun", ipa: "", meaning, simple: meaning, examples: [], synonyms: [], antonyms: [], picture: null, filler: false }, o || {});
const P = [
  mk("apple", "An apple is a sweet round fruit.", { picture: { thumb: "https://x/apple.jpg", emoji: "/live/dict/emoji/1F34E.svg", credit: "c" }, examples: ["I ate an apple today."] }),
  mk("brave", "Not afraid of danger or pain.", { pos: "adj", synonyms: ["bold", "courageous"], antonyms: ["cowardly"], examples: ["She was brave."] }),
  mk("river", "A large natural stream of water."),
  mk("journey", "A trip from one place to another.", { examples: ["The journey took two days."] }),
  mk("whisper", "To speak very quietly.", { pos: "verb" }),
  mk("bold", "Brave and confident.", { pos: "adj", filler: true }),
];
"""


def _node(body):
    if not shutil.which("node"):
        pytest.skip("node not installed")
    js = (LIVE_UI / "wordplay.js").read_text(encoding="utf-8")
    harness = "const window = {};\n" + js.replace("(typeof window !== \"undefined\" ? window : globalThis)", "(window)") + "\nconst W = window.KhordegirWordPlay;\n" + CARDS_JS + body
    r = subprocess.run(["node", "-e", harness], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_js_scheduler_leitner():
    a = _node(r"""
const d0 = "2026-12-23"; let s = null; const out = [];
s = W.review(s, true, d0); out.push(s);                              // new + right → box 2, due in 2 days
s = W.review(s, true, "2026-12-24"); out.push(s);                    // not due yet: practising early keeps the box
s = W.review(s, true, "2026-12-25"); out.push(s);                    // due → box 3, +4 days
s = W.review(s, false, "2026-12-29"); out.push(s);                   // wrong → box 1, due today, a lapse
let t = { box: 5, due: "2026-12-01", reps: 9, lapses: 0, right: 9, wrong: 0 }; t = W.review(t, true, d0); out.push(t); // stays at 5, +16 days
const fresh = W.review(null, false, d0); out.push(fresh);
out.push(W.isDue(null, d0), W.isDue({ due: "2026-12-24" }, d0), W.isDue({ due: "2026-12-23" }, d0));
out.push(W.dueCount(["a", "b", "c"], { a: { due: "2027-01-01" }, b: { due: "2026-12-01" } }, d0));
out.push(W.addDays("2026-12-31", 1), W.addDays("2027-03-01", -1), W.nextStreak({ day: "2026-12-22", streak: 4 }, d0), W.nextStreak({ day: "2026-12-23", streak: 4 }, d0), W.nextStreak({ day: "2026-12-01", streak: 9 }, d0), W.nextStreak({}, d0));
out.push(W.pickSession(["a", "b", "c", "d", "e"], { a: { box: 3, due: "2026-12-20" }, b: { box: 1, due: "2026-12-30" }, c: { box: 1, due: "2026-12-22" } }, d0, 4, W.rng(1)));
console.log(JSON.stringify(out));
""")
    assert a[0]["box"] == 2 and a[0]["due"] == "2026-12-25" and a[0]["reps"] == 1
    assert a[1]["box"] == 2 and a[1]["due"] == "2026-12-25" and a[1]["right"] == 2
    assert a[2]["box"] == 3 and a[2]["due"] == "2026-12-29"
    assert a[3]["box"] == 1 and a[3]["due"] == "2026-12-29" and a[3]["lapses"] == 1 and a[3]["wrong"] == 1
    assert a[4]["box"] == 5 and a[4]["due"] == "2027-01-08"
    assert a[5]["box"] == 1 and a[5]["due"] == "2026-12-23" and a[5]["lapses"] == 0
    assert a[6:9] == [True, False, True] and a[9] == 2
    assert a[10:16] == ["2027-01-01", "2027-02-28", 5, 4, 1, 1]
    sess = a[16]
    assert sess[:2] == ["c", "a"] and set(sess[2:]) == {"d", "e"}  # due (lowest box first), then new; b (not due) left out


def test_js_distractors_and_modes():
    a = _node(r"""
const rnd = W.rng(3), out = {};
const br = P[1];
out.dw = W.pickDistractors(br, P, 3, rnd, "word").map((c) => c.word);           // never "bold" (a synonym of brave)
out.dm = W.pickDistractors(P[0], P, 3, rnd, "meaning").map((c) => c.word);
out.few = W.pickDistractors(P[0], [P[0], P[2]], 3, rnd).map((c) => c.word);      // only what there is
out.saved_first = W.pickDistractors(P[3], P, 4, W.rng(9)).map((c) => c.word);
out.modes_apple = W.modesFor(P[0], { pool: P });
out.modes_apple_offline = W.modesFor(P[0], { pool: P, online: false });
out.modes_apple_nopics = W.modesFor(P[0], { pool: P, pics: false });
out.modes_brave = W.modesFor(br, { pool: P });
out.modes_alone = W.modesFor(P[2], { pool: [P[2]] });
out.mask = [W.maskWord("He was running and runs daily; a run.", { word: "running", lemma: "run" }), W.maskWord("Bravery made her brave.", br), W.maskWord("no hit", br)];
out.spell = [W.checkSpelling(" Apple ", P[0]), W.checkSpelling("aple", P[0]), W.checkSpelling("pear", P[0]), W.checkSpelling("", P[0])];
const rs = W.buildRounds(P.filter((c) => !c.filler), P, { n: 10, rnd: W.rng(5) });
out.rounds = rs.map((r) => ({ mode: r.mode, word: r.word, options: r.options, answer: r.answer, clue: r.clue, left: r.left, right: r.right, kind: r.kind }));
out.one = W.buildRounds([P[2]], [P[2]], { n: 10, rnd: W.rng(5) }).map((r) => r.mode);
out.xp = [W.xpFor("def2word", true, 1), W.xpFor("listen", true, 1), W.xpFor("gap", true, 4), W.xpFor("gap", true, 30), W.xpFor("gap", false, 3)];
const card = W.cardFrom({ word: "apple", pinned: { id: "oewn-2", pos: "noun", definition: "native Eurasian tree" }, context: "An apple fell." },
  { ok: true, word: "apple", lemma: "apple", ipa: "/ˈæpəl/", simple: [{ pos: "noun", senses: [{ id: "s0", pos: "noun", definition: "An apple is a sweet fruit.", examples: ["I ate an apple."] }] }],
    groups: [{ pos: "noun", senses: [{ id: "oewn-1", definition: "fruit", examples: [], synonyms: ["Malus pumila"], antonyms: [] }], synonyms: ["orchard apple tree", "pome"], antonyms: [], examples: ["an apple a day"] }],
    pictures: [{ id: "oewn-1", definition: "fruit", picture: { thumb: "https://t", credit: "A · CC BY" }, emoji: { url: "/e.svg", credit: "OpenMoji" } }] });
out.card = card;
out.nodict = W.cardFrom({ word: "Serendipity", definition: "luck" }, { ok: false, error: "not installed" });
console.log(JSON.stringify(out));
""")
    assert "bold" not in a["dw"] and "brave" not in a["dw"] and len(a["dw"]) == 3
    assert "apple" not in a["dm"] and len(a["dm"]) == 3
    assert a["few"] == ["river"]
    assert "bold" not in a["saved_first"][:3]  # saved words before dictionary fillers
    assert set(a["modes_apple"]) >= {"picture", "def2word", "word2def", "listen", "gap", "pairs"}
    assert "picture" in a["modes_apple_offline"]          # the offline icon
    assert "picture" not in a["modes_apple_nopics"]       # Preferences → Show pictures off
    assert "synant" in a["modes_brave"] and "gap" in a["modes_brave"]
    assert a["modes_alone"] == ["listen"]
    assert a["mask"][0] == {"text": "He was _____ and _____ daily; a _____.", "hit": True}
    assert a["mask"][1]["text"] == "_____ made her _____." and a["mask"][2]["hit"] is False
    assert a["spell"] == ["right", "close", "wrong", "wrong"]
    rs = a["rounds"]
    assert len(rs) == 10 and all(rs[i]["mode"] != rs[i + 1]["mode"] for i in range(9))
    assert sum(r["mode"] == "pairs" for r in rs) <= 1 and len({r["mode"] for r in rs}) >= 5
    for r in rs:
        if r.get("options"):
            assert len(r["options"]) == 4 and len(set(r["options"])) == 4 and 0 <= r["answer"] < 4, r
            if r["mode"] in ("def2word", "gap", "picture"):
                assert r["options"][r["answer"]] == r["word"]
            if r["mode"] == "synant":
                assert r["options"][r["answer"]] in (["bold", "courageous"] if r["kind"] == "synonym" else ["cowardly"])
        if r["mode"] in ("def2word", "gap"):
            assert r["word"] not in r["clue"].lower(), r
        if r["mode"] == "gap":
            assert "_____" in r["clue"], r
        if r["mode"] == "pairs":
            assert len(r["left"]) == 4 and sorted(r["left"]) == sorted(x["word"] for x in r["right"]) and r["word"] in r["left"]
    assert a["one"] == ["listen"] * 10                   # one saved word and nothing else: it can still be practised
    assert a["xp"] == [10, 12, 16, 20, 0]
    c = a["card"]
    assert c["meaning"] == "native Eurasian tree" and c["simple"] == "An apple is a sweet fruit." and c["ipa"] == "/ˈæpəl/"
    assert "pome" in c["synonyms"] and "malus pumila" not in c["synonyms"]  # one-word synonyms only
    assert c["examples"][0] == "I ate an apple." and "An apple fell." in c["examples"]
    assert c["picture"]["thumb"] == "https://t" and c["picture"]["emoji"] == "/e.svg"
    assert a["nodict"]["word"] == "serendipity" and a["nodict"]["meaning"] == "luck"


def test_wiring():
    html = (LIVE_UI / "studio.html").read_text(encoding="utf-8")
    dj = (LIVE_UI / "dictionary.js").read_text(encoding="utf-8")
    wj = (LIVE_UI / "wordplay.js").read_text(encoding="utf-8")
    css = (LIVE_UI / "wordplay.css").read_text(encoding="utf-8")
    assert 'id="mWordPlay"' in html and 'data-feature="view.word_play"' in html
    assert "/live_ui/wordplay.js" in html and "/live_ui/wordplay.css" in html
    assert 'id="wordsPlay"' in dj
    assert "if (recording()) { status(" in wj and "!!prefs().dictSpeak && !recording()" in wj and "sendBeacon" in wj
    assert "getContext(" not in wj and "<canvas" not in wj and "localStorage" not in wj  # no full-screen canvas, no storage writes per tick
    assert "body.recording dialog.wp" in css and "prefers-reduced-motion" in css
    feats = json.loads((LIVE_UI / "studio-features.json").read_text(encoding="utf-8"))
    assert any(f["id"] == "word_play" for f in feats["features"])


# ------------------------------------------------------------------ the game in a real browser (dictionary mocked)
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False

SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 72 72"><circle cx="36" cy="36" r="30" fill="#d22f27"/></svg>'
ENTRIES = {
    "apple": ("An apple is a sweet round fruit that grows on a tree.", "noun", ["I ate an apple after lunch."], [], [], True),
    "brave": ("Someone who is brave is not afraid of danger or pain.", "adj", ["The brave firefighter ran inside."], ["bold", "courageous"], ["cowardly"], False),
    "gather": ("If you gather things, you bring them together in one place.", "verb", ["We gather wood for the fire."], ["collect"], ["scatter"], False),
    "journey": ("A journey is a trip from one place to another.", "noun", ["The journey took two days."], ["trip"], [], False),
    "whisper": ("If you whisper, you speak very quietly.", "verb", ["She whispered a secret."], ["murmur"], ["shout"], False),
    "ancient": ("Something ancient is very old.", "adj", ["They visited an ancient temple."], ["old"], ["modern"], False),
}


def _entry(w):
    w = dic.normalize(w)
    d, pos, ex, syn, ant, pic = ENTRIES.get(w, (f"The meaning of {w}.", "noun", [], [], [], False))
    sense = {"id": f"oewn-{w}", "pos": pos, "definition": d.lower(), "examples": ex, "synonyms": syn, "antonyms": ant}
    pics = [{"id": sense["id"], "pos": pos, "lemma": w, "definition": d, "picture": None,
             "emoji": {"hex": "1F34E", "name": "red apple", "url": "/live/dict/emoji/1F34E.svg", "credit": "OpenMoji"}}] if pic else []
    return {"ok": True, "word": w, "lemma": w, "lemmas": [], "ipa": "/x/", "pos": [pos], "fa": [], "sources": [],
            "groups": [{"pos": pos, "lemma": w, "senses": [sense], "examples": ex, "synonyms": syn, "antonyms": ant}], "senses": [sense],
            "simple": [{"pos": pos, "word": w, "lemma": w, "source": "simple", "source_name": "x",
                        "senses": [{"id": f"simple:{w}", "pos": pos, "definition": d, "examples": ex, "labels": []}]}],
            "level": {"zipf": 4, "band": "common"}, "pictures": pics}


@pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
def test_word_play_in_browser(server, monkeypatch, tmp_path):
    url, folder = server
    monkeypatch.setattr(dic, "lookup", _entry)
    monkeypatch.setattr(dic, "suggest", lambda q, limit=8: [x for x in ("bold", "boring", "riverbank") if x.startswith(q.lower())][:limit])
    monkeypatch.setattr(dic, "emoji_svg", lambda hexcode: SVG.encode())
    shots = Path(os.environ.get("KHORDEGIR_SHOTS") or tmp_path)
    shots.mkdir(parents=True, exist_ok=True)
    errs, spoken, posts = [], [], []
    with sync_playwright() as pw:
        try:
            b = pw.chromium.launch(args=["--no-proxy-server"])
        except Exception as e:  # pragma: no cover - missing system libraries
            pytest.skip(f"chromium does not start: {e}")
        ctx = b.new_context(viewport={"width": 1280, "height": 860}, offline=False)
        ctx.route("https://**/*", lambda r: r.abort())  # no network: pictures fall back to the offline icon
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("request", lambda r: posts.append(r.url) if r.method == "POST" and "/live/words/progress" in r.url else None)
        pg.goto(url + "/studio")
        pg.wait_for_function("window.studio && studio.ready && window.KhordegirWordPlay && KhordegirWordPlay.open", timeout=30000)
        pg.evaluate("window.__spoken = []; addEventListener('khordegir:dict-speak', (e) => __spoken.push(e.detail.text))")
        # 0 words: suggestions to add
        pg.evaluate("document.querySelector('#mWordPlay').click()")
        pg.wait_for_selector("#dlgWordPlay[open] .wp-sugg input", timeout=10000)
        assert "No saved words yet" in pg.inner_text("#wpStage")
        pg.screenshot(path=str(shots / "word-play-start.png"))
        pg.keyboard.press("Escape")
        assert not pg.evaluate("document.querySelector('#dlgWordPlay').open")
        # 2 saved words: play with them (distractors from similar / common dictionary words), or add suggested words
        for w in ("apple", "brave"):
            pg.evaluate("(w) => fetch('/live/words', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({word: w, definition: 'x'})})", w)
        pg.evaluate("document.querySelector('#mWordPlay').click()")
        pg.wait_for_selector("#dlgWordPlay[open] [data-wp=start]", timeout=10000)
        assert "You have 2 saved words" in pg.inner_text("#wpStage")
        pg.click("[data-wp=start]")
        pg.wait_for_selector("#dlgWordPlay .wp-card", timeout=15000)
        rs = pg.evaluate("KhordegirWordPlay._state.rounds.map((r) => ({word: r.word, options: r.options || r.left || []}))")
        assert len(rs) == 10 and {r["word"] for r in rs} <= {"apple", "brave"}
        assert any(set(r["options"]) - {"apple", "brave"} for r in rs)  # dictionary words fill the options
        pg.keyboard.press("Escape")
        # ★ My words → ▶ Play → Add and play (the suggested words the test dictionary knows)
        pg.evaluate("document.querySelector('[data-act=myWords]').click()")
        pg.wait_for_selector("#dlgWords[open] #wordsPlay", timeout=5000)
        pg.click("#wordsPlay")
        pg.wait_for_selector("#dlgWordPlay[open] [data-wp=addplay]", timeout=10000)
        assert not pg.evaluate("document.querySelector('#dlgWords').open")
        pg.evaluate("document.querySelectorAll('.wp-sugg input').forEach((x) => { x.checked = ['journey', 'whisper', 'ancient', 'gather'].includes(x.value); })")
        pg.click("[data-wp=addplay]")
        pg.wait_for_selector("#dlgWordPlay[open] .wp-card", timeout=15000)
        saved = pg.evaluate("fetch('/live/words').then((r) => r.json()).then((j) => j.words.map((w) => w.word))")
        assert sorted(saved) == sorted(ENTRIES) and len(saved) == 6
        assert pg.inner_text("#wpDue") == "6"
        n = pg.evaluate("KhordegirWordPlay._state.rounds.length")
        assert n == 10
        modes, shot_mid = [], False
        for i in range(n):
            assert errs == [], errs
            st = pg.evaluate("(() => { const G = KhordegirWordPlay._state, r = G.rounds[G.i]; return {mode: r.mode, word: r.word, answer: r.answer, left: r.left, options: r.options}; })()")
            modes.append(st["mode"])
            wrong = i == 1  # one wrong answer on purpose
            if st["mode"] == "listen":
                pg.fill("#wpType", "zzz" if wrong else st["word"])
                pg.keyboard.press("Enter")
            elif st["mode"] == "pairs":
                for k, w in enumerate(st["left"]):
                    pg.keyboard.press(str(k + 1))
                    j = pg.evaluate("(w) => [...document.querySelectorAll('.wp-tile[data-wp=pr]')].findIndex((x) => x.dataset.w === w)", w)
                    pg.keyboard.press(str(j + 5))
                if not shot_mid:
                    pg.screenshot(path=str(shots / "word-play-pairs.png")); shot_mid = True
            else:
                k = (st["answer"] + 1) % len(st["options"]) if wrong else st["answer"]
                if i % 2:
                    pg.click(f".wp-opt[data-i='{k}']")  # mouse / touch
                else:
                    pg.keyboard.press(str(k + 1))        # keyboard 1–4
            pg.wait_for_selector(".wp-next:not([hidden])", timeout=5000)
            fb = pg.inner_text("#wpFb")
            assert (fb.startswith("✗") or "So close" in fb) if wrong else fb.startswith("✓"), (i, st, fb)
            if i == 2 and st["mode"] != "pairs" and not shot_mid:
                pg.screenshot(path=str(shots / "word-play-round.png")); shot_mid = True
            pg.keyboard.press("Enter")
        pg.wait_for_selector(".wp-end", timeout=5000)
        end = pg.inner_text(".wp-end")
        assert "9 / 10 right" in end and "1-day streak" in end
        assert not pg.query_selector("canvas") or not pg.query_selector("#dlgWordPlay canvas")
        pg.screenshot(path=str(shots / "word-play-summary.png"))
        assert len(set(modes)) >= 4, modes
        pg.wait_for_function("document.querySelector('#wpXp').textContent !== '0'", timeout=5000)
        time.sleep(0.6)
        assert pg.evaluate("__spoken.length") == 0  # read-aloud pref is off by default: nothing spoken by itself
        assert 1 <= len(posts) <= 4, posts  # batched writes, not one per answer
        doc = json.loads((folder / "words-progress.json").read_text())
        assert len(doc["words"]) == 6 and doc["stats"]["streak"] == 1 and doc["stats"]["xp"] > 0 and doc["stats"]["rounds"] == 10
        boxes = sorted(v["box"] for v in doc["words"].values())
        assert boxes.count(1) >= 1 and boxes.count(2) >= 4  # one wrong → box 1; the right ones → box 2
        # Play again → the due count is lower now
        pg.keyboard.press("Enter")
        pg.wait_for_selector(".wp-card", timeout=10000)
        assert int(pg.inner_text("#wpDue")) <= 2
        # read-aloud on: a word is read when the answer is shown
        pg.evaluate("studio.prefs().dictSpeak = true")
        st = pg.evaluate("(() => { const G = KhordegirWordPlay._state, r = G.rounds[G.i]; return {mode: r.mode, word: r.word, answer: r.answer, left: r.left}; })()")
        if st["mode"] == "listen":
            pg.fill("#wpType", st["word"]); pg.keyboard.press("Enter")
        elif st["mode"] == "pairs":
            for k, w in enumerate(st["left"]):
                pg.keyboard.press(str(k + 1))
                j = pg.evaluate("(w) => [...document.querySelectorAll('.wp-tile[data-wp=pr]')].findIndex((x) => x.dataset.w === w)", w)
                pg.keyboard.press(str(j + 5))
        else:
            pg.keyboard.press(str(st["answer"] + 1))
        pg.wait_for_function("__spoken.length > 0", timeout=5000)
        # Record starts: the game closes at once; it does not open while recording, nothing is spoken
        pg.evaluate("document.body.classList.add('recording')")
        pg.wait_for_function("!document.querySelector('#dlgWordPlay').open", timeout=5000)
        k = pg.evaluate("__spoken.length")
        pg.evaluate("KhordegirWordPlay.open()")
        time.sleep(0.4)
        assert not pg.evaluate("document.querySelector('#dlgWordPlay').open") and pg.evaluate("__spoken.length") == k
        pg.evaluate("document.body.classList.remove('recording')")
        time.sleep(0.4)
        b.close()
    assert errs == [], errs
