"""Offline dictionary + English→Persian translator for the Studio prompter: /live/dict, /live/translate, /live/words
(data mocked), the install/convert path on tiny fixtures, the popup in a real browser (data mocked), and real lookups
and a real translation when `python3 -m khordegir dictionary --install` has been run (skipped otherwise)."""
import csv
import gzip
import io
import json
import os
import shutil
import struct
import subprocess
import threading
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

import pytest

from khordegir import dictionary as dic
from khordegir.live import LiveApp
from khordegir.project import PKG_DIR

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
LIVE_UI = PKG_DIR / "live_ui"
_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
REAL = Path.home() / ".cache" / "khordegir" / "dictionary"


def _get(url):
    try:
        r = _NOPROXY.open(url, timeout=20)
        return r.status, r.read(), r.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers


def _post(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}, method="POST")
    try:
        r = _NOPROXY.open(req, timeout=20)
        return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


@pytest.fixture
def empty(tmp_path, monkeypatch):
    monkeypatch.setenv("KHORDEGIR_DICT_DIR", str(tmp_path / "dict"))
    dic.reset()
    yield tmp_path / "dict"
    dic.reset()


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


FAKE_WORD = {"ok": True, "word": "remarkable", "lemma": "remarkable", "lemmas": [], "ipa": "/ɹɪˈmɑːkəbəl/", "pos": ["adj"],
             "senses": [{"pos": "adj", "lemma": "remarkable", "definition": "unusual or striking", "examples": ["a remarkable sight"], "synonyms": ["singular"]}],
             "examples": ["a remarkable sight"], "synonyms": ["singular"], "fa": [{"pos": "adj", "text": "قابل توجه، چشمگیر"}],
             "fa_source": "test", "sources": ["test"]}


def _fake(monkeypatch):
    calls = []
    monkeypatch.setattr(dic, "lookup", lambda w: calls.append(("dict", w)) or dict(FAKE_WORD, word=dic.normalize(w)))
    monkeypatch.setattr(dic, "translate", lambda t, to="fa", source="en": calls.append(("tr", t)) or {"ok": True, "text": t, "translation": "ترجمهٔ آزمایشی", "to": to})
    return calls


# ------------------------------------------------------------------ pure helpers
def test_normalize_and_sentences():
    assert dic.normalize("“Mathematicians,”") == "mathematicians"
    assert dic.normalize("it’s") == "it" and dic.normalize("Riemann's") == "riemann"
    assert dic.normalize("  167 ") == "" and dic.normalize("well-known.") == "well-known"
    assert dic.split_sentences("It beat them. (pause) Every one! Then 167 years passed.") == ["It beat them.", "Every one!", "Then 167 years passed."]


def test_parse_sources():
    assert dic._parse_mit("[v.] دویدن؛ اداره کردن | [n.] دو") == [{"pos": "verb", "text": "دویدن؛ اداره کردن"}, {"pos": "noun", "text": "دو"}]
    h = ('<div dir="rtl"><div style="color:#666666">/ɹʌn/</div><div><i>v.</i> <span style="color:#666666">1.</span> '
         '<b>دویدن, رفتن</b> <span style="color:#666666">&mdash; To move swiftly.</span></div></div>')
    ipa, senses = dic._parse_wikt(h)
    assert ipa == "/ɹʌn/" and senses == [{"pos": "verb", "text": "دویدن، رفتن", "gloss": "To move swiftly."}]


def test_wordat_in_studio_js():
    if not shutil.which("node"):
        pytest.skip("node not installed")
    js = (LIVE_UI / "dictionary.js").read_text(encoding="utf-8")
    harness = "const window = {}; const document = { readyState: 'loading', addEventListener() {} };\n" + js + r"""
const w = window.KhordegirDict.wordAt, t = "For 167 years it beat every mathematician.";
console.log(JSON.stringify([w(t, 9), w(t, 24), w(t, 42), w(t, 3), w(t, 5), w("don’t stop", 2)]));
"""
    r = subprocess.run(["node", "-e", harness], capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
    a = json.loads(r.stdout)
    assert a[0]["word"] == "years" and a[1]["word"] == "every" and a[2]["word"] == "mathematician"
    assert a[3]["word"] == "For"   # just after the word still counts
    assert a[4] is None            # digits only: not a word
    assert a[5]["word"] == "don’t"


# ------------------------------------------------------------------ not installed: clear JSON errors
def test_not_installed_errors(empty):
    st = dic.status()
    assert st["ok"] is False and dic.INSTALL_CMD in st["hint"]
    with pytest.raises(dic.NotInstalled) as e:
        dic.lookup("remarkable")
    assert dic.INSTALL_CMD in str(e.value)
    with pytest.raises(dic.NotInstalled):
        dic.translate("Hello there.")
    with pytest.raises(ValueError):
        dic.translate("Hallo", to="de")


def test_endpoints_not_installed(server, empty):
    code, body, _ = _get(server + "/dict?word=remarkable")
    j = json.loads(body)
    assert code == 503 and j["ok"] is False and j["install"] == dic.INSTALL_CMD and dic.INSTALL_CMD in j["hint"]
    code, body, _ = _get(server + "/live/translate?text=Hello.&to=fa")
    assert code == 503 and json.loads(body)["install"] == dic.INSTALL_CMD
    code, body, _ = _get(server + "/live/dict/status")
    assert code == 200 and json.loads(body)["complete"] is False


# ------------------------------------------------------------------ endpoints (data mocked)
def test_endpoints_mocked(server, monkeypatch):
    calls = _fake(monkeypatch)
    code, body, _ = _get(server + "/dict?word=Remarkable%2C")
    j = json.loads(body)
    assert code == 200 and j["word"] == "remarkable" and j["fa"][0]["text"].startswith("قابل")
    code, body, _ = _get(server + "/live/dict?word=remarkable")
    assert code == 200
    code, body, h = _get(server + "/translate?text=" + urllib.request.quote("For 167 years it beat every mathematician.") + "&to=fa")
    assert code == 200 and json.loads(body)["translation"] == "ترجمهٔ آزمایشی" and "charset=utf-8" in h["Content-Type"]
    code, j = _post(server + "/live/translate", {"text": "Hello.", "to": "fa"})
    assert code == 200 and j["translation"]
    assert ("tr", "For 167 years it beat every mathematician.") in calls and ("dict", "Remarkable,") in calls
    monkeypatch.setattr(dic, "lookup", lambda w: (_ for _ in ()).throw(ValueError("no English word given")))
    code, body, _ = _get(server + "/dict?word=")
    assert code == 400 and json.loads(body)["error"] == "no English word given"


def test_word_list_per_user(server, tmp_path):
    code, j = _post(server + "/live/words", {"word": "Remarkable", "fa": "قابل توجه", "definition": "unusual or striking", "context": "A remarkable proof."})
    assert code == 200 and j["saved"]["word"] == "remarkable" and len(j["words"]) == 1
    _post(server + "/live/words", {"word": "running", "lemma": "run", "fa": "دویدن"})
    code, j = _post(server + "/live/words", {"word": "remarkable", "fa": "چشمگیر"})  # saved again: updated, moved to the top
    assert [w["word"] for w in j["words"]] == ["remarkable", "running"] and j["words"][0]["fa"] == "چشمگیر"
    assert (tmp_path / "config" / "words.json").is_file()  # beside prefs.json, not in the project
    code, body, h = _get(server + "/live/words.csv")
    assert code == 200 and "attachment" in h["Content-Disposition"]
    rows = list(csv.reader(io.StringIO(body.decode("utf-8-sig"))))
    assert rows[0] == list(dic.WordList.FIELDS) and rows[1][0] == "remarkable" and rows[2][2] == "دویدن"
    code, j = _post(server + "/live/words/remove", {"word": "remarkable"})
    assert j["removed"] is True and [w["word"] for w in j["words"]] == ["running"]
    code, j = _post(server + "/live/words", {"word": "  "})
    assert code == 400 and j["ok"] is False


# ------------------------------------------------------------------ install path on tiny fixtures (no network)
def _tiny_sources(tmp: Path):
    tsv = tmp / "ep.tsv"
    tsv.write_text("headword\tdefinition\tsections\tstatus\talternate_forms\n"
                   "remarkable\t[adj.] قابل توجه، چشمگیر\tgeneral\tnew\t\n"
                   "run\t[v.] دویدن | [n.] دو\tgeneral\tnew\truns,ran\n", encoding="utf-8")
    entries = [("mathematician", '<div dir="rtl"><div style="color:#666666">/ˌmæθ.məˈtɪʃ.ən/</div><div><i>n.</i> <span>1.</span> <b>ریاضیدان</b> <span style="color:#666666">&mdash; An expert on mathematics.</span></div></div>'),
               ("run", '<div dir="rtl"><div style="color:#666666">/ɹʌn/</div></div>')]
    data, idx = b"", b""
    for w, h in sorted(entries):
        b = h.encode(); idx += w.encode() + b"\0" + struct.pack(">II", len(data), len(b)); data += b
    order = [w for w, _ in sorted(entries)]
    syn = b"mathematicians\0" + struct.pack(">I", order.index("mathematician")) + b"running\0" + struct.pack(">I", order.index("run"))
    wz = tmp / "en-fa.zip"
    with zipfile.ZipFile(wz, "w") as z:
        z.writestr("en-fa/en-fa.idx", idx); z.writestr("en-fa/en-fa.syn", syn); z.writestr("en-fa/en-fa.dict.dz", gzip.compress(data))
    return tsv, wz


def test_build_db_and_lookup_without_wordnet(empty, tmp_path, monkeypatch):
    tsv, wz = _tiny_sources(tmp_path)
    empty.mkdir(parents=True)
    dic._build_db(tsv, wz, log=lambda *_: None)
    (empty / "en-fa.ok").write_text("test")
    assert dic.fa_ready() and not dic.wordnet_ready() and not dic.argos_ready()
    r = dic.lookup("Remarkable!")
    assert r["ok"] and r["fa"][0] == {"pos": "adj", "text": "قابل توجه، چشمگیر"} and r["senses"] == []
    r = dic.lookup("running")                      # not a headword: the inflection index → run
    assert r["fa"][0]["text"] == "دویدن" and r["ipa"] == "/ɹʌn/"
    r = dic.lookup("mathematicians")
    assert r["fa"][0]["text"] == "ریاضیدان" and r["ipa"].startswith("/ˌmæθ")
    assert dic.lookup("mathematicians")["cached"] is True
    r = dic.lookup("zzzqx")
    assert r["ok"] is False and "not in the offline dictionary" in r["error"]


def test_install_checks_sha256(empty, monkeypatch):
    class R(io.BytesIO):
        def __enter__(self): return self
        def __exit__(self, *a): return False
    monkeypatch.setattr(dic.urllib.request, "urlopen", lambda req, timeout=60: R(b"not the real file"))
    with pytest.raises(RuntimeError, match="checksum mismatch"):
        dic._fetch("fa_wikt", log=lambda *_: None)
    assert not list((empty / "downloads").glob("*.zip"))


def test_cli_status_when_missing(empty, capsys):
    from khordegir.cli import main
    assert main(["dictionary"]) == 1
    out = capsys.readouterr().out
    assert "Persian dictionary: missing" in out and dic.INSTALL_CMD in out


# ------------------------------------------------------------------ studio wiring
def test_studio_wiring():
    js = (LIVE_UI / "studio.js").read_text(encoding="utf-8")
    html = (LIVE_UI / "studio.html").read_text(encoding="utf-8")
    dj = (LIVE_UI / "dictionary.js").read_text(encoding="utf-8")
    css = (LIVE_UI / "studio.css").read_text(encoding="utf-8")
    assert "dictTap: true, dictLine: false" in js and "myWords:" in js and "KhordegirDict.apply(prefs)" in js
    for sel in ('id="mDictTap"', 'id="mDictLine"', 'data-act="myWords"', 'data-feature="view.dictionary"', "/live_ui/dictionary.js"):
        assert sel in html, sel
    assert "body.recording .dict-pop" in css and "Vazirmatn" in css
    assert '"/live/tts/status"' in dj and "speechSynthesis" in dj        # 🔊: offline voice, else the browser's
    assert 'ev.key === "Escape"' in dj and "preventDefault" in dj        # Esc closes; buttons never take focus
    assert "}, true);" in dj  # capture phase: before the prompter's tap-to-step


try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False


@pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
def test_popup_in_browser(server, monkeypatch):
    """Click a word → popup with Persian (RTL) + definition; keys still drive the prompter; Esc closes; select a sentence →
    translation; blank space still steps; while recording nothing shows; ★ Save lands in My words."""
    _fake(monkeypatch)
    errs = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--no-proxy-server"])
        pg = b.new_page(viewport={"width": 1600, "height": 900})
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(server + "/studio")
        pg.wait_for_function("window.studio && studio.ready && document.querySelector('#now').textContent.length > 20", timeout=30000)
        box = pg.evaluate("""() => { const n = document.querySelector('#now'); const w = document.createTreeWalker(n, NodeFilter.SHOW_TEXT);
            let t; while ((t = w.nextNode())) { const m = /[A-Za-z]{4,}/.exec(t.data); if (m) { const r = document.createRange();
            r.setStart(t, m.index); r.setEnd(t, m.index + m[0].length); const b = r.getBoundingClientRect(); return { x: b.left + b.width / 2, y: b.top + b.height / 2, w: m[0] }; } } }""")
        beat0 = pg.evaluate("studio.beat")
        pg.mouse.click(box["x"], box["y"])
        pg.wait_for_selector("#dictPop .dp-fa", timeout=10000)
        assert pg.evaluate("studio.beat") == beat0  # a word click looks up, it does not step
        assert pg.get_attribute("#dictPop .dp-fa", "dir") == "rtl" and "unusual or striking" in pg.inner_text("#dictPop")
        assert pg.evaluate("document.activeElement === document.body")
        pg.keyboard.press("ArrowRight")  # the prompter keeps its keys while the popup is open
        pg.wait_for_function(f"studio.beat === {beat0 + 1}", timeout=10000)
        pg.wait_for_function("document.querySelector('#dictPop').hidden", timeout=5000)  # new beat: popup closed
        pg.keyboard.press("ArrowLeft"); pg.wait_for_function(f"studio.beat === {beat0}", timeout=10000)
        pg.mouse.click(box["x"], box["y"]); pg.wait_for_selector("#dictPop .dp-fa", timeout=10000)
        pg.click("#dictPop [data-do=save]")
        pg.wait_for_function("document.querySelector('#dictPop [data-do=save]').disabled", timeout=5000)
        pg.keyboard.press("Escape")
        assert pg.evaluate("document.querySelector('#dictPop').hidden")
        # select the whole beat text → translation popup
        pg.evaluate("() => { const r = document.createRange(); r.selectNodeContents(document.querySelector('#now')); const s = getSelection(); s.removeAllRanges(); s.addRange(r); }")
        pg.wait_for_selector("#dictPop .dp-sent", timeout=10000)
        assert pg.inner_text("#dictPop .dp-sent") == "ترجمهٔ آزمایشی"
        pg.keyboard.press("Escape"); pg.evaluate("getSelection().removeAllRanges()")
        # Persian line under the prompter (View menu), off by default
        assert pg.evaluate("!document.querySelector('#faLine') || document.querySelector('#faLine').hidden")
        pg.evaluate("document.querySelector('#mDictLine').click()")
        pg.wait_for_function("document.querySelector('#faLine') && document.querySelector('#faLine').textContent === 'ترجمهٔ آزمایشی'", timeout=10000)
        # while recording: nothing opens
        pg.evaluate("document.body.classList.add('recording')")
        pg.mouse.click(box["x"], box["y"]); time.sleep(0.6)
        assert pg.evaluate("document.querySelector('#dictPop').hidden") and not pg.is_visible("#faLine")
        pg.evaluate("document.body.classList.remove('recording')")
        # My words dialog
        pg.evaluate("document.querySelector('[data-act=myWords]').click()")
        pg.wait_for_selector("#dlgWords[open] table.words", timeout=5000)
        assert box["w"].lower() in pg.inner_text("#dlgWords").lower()
        b.close()
    assert errs == []


# ------------------------------------------------------------------ real data (after `khordegir dictionary --install`)
needs_real = pytest.mark.skipif(not ((REAL / "en-fa.ok").is_file() and (REAL / "wn" / "ok").is_file()
                                     and (REAL / "argos" / dic.ARGOS_DIR / "model" / "model.bin").is_file()),
                                reason="dictionary data not installed (python3 -m khordegir dictionary --install)")


@needs_real
def test_real_lookups_and_translation(monkeypatch):
    monkeypatch.setenv("KHORDEGIR_DICT_DIR", str(REAL))
    dic.reset()
    r = dic.lookup("remarkable")
    assert r["ok"] and "adj" in r["pos"] and r["senses"][0]["definition"] and "قابل توجه" in r["fa"][0]["text"]
    r = dic.lookup("running")
    assert r["lemma"] == "run" and r["senses"][0]["pos"] == "verb" and r["fa"] and r["ipa"]
    t = dic.translate("For 167 years it beat every mathematician.")
    assert t["ok"] and "ریاضی" in t["translation"] and "167" in t["translation"]
    t0 = time.perf_counter(); dic.translate("For 167 years it beat every mathematician."); assert time.perf_counter() - t0 < 0.05
    dic.reset()
