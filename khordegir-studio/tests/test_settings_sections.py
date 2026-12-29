"""Settings: "Reset to defaults" per section (Preferences tabs, Export sections, the language → profile map),
per-project View + prompter settings (they win for that project only; the global ones stay your defaults), and the
language → profile map in Preferences."""
import json
import os
import shutil
import threading
import urllib.request
from pathlib import Path

import pytest

from khordegir import profiles as pf
from khordegir.prefs_store import PROJECT_KEYS, PrefsStore

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False


def test_reset_only_one_section_keeps_the_rest(tmp_path):
    st = PrefsStore(tmp_path)
    st.save({"fs": 90, "font": "Georgia", "voicePreset": "max", "voiceLufs": -14, "musicLevel": -20,
             "keys": {"next": "n", "record": "q"}})
    st.reset(["voicePreset", "voiceLufs"])
    p = st.get()
    assert p["fs"] == 90 and p["font"] == "Georgia" and p["musicLevel"] == -20
    assert p["voicePreset"] == "podcast" and p["voiceLufs"] == -16.0  # server defaults filled back in
    st.reset(["keys.record"])
    assert st.load()["prefs"]["keys"] == {"next": "n"}
    st.reset()
    assert "fs" not in st.load()["prefs"]
    assert (tmp_path / "prefs.json.bak").is_file()


def test_project_view_prefs_are_per_project_and_travel_with_export(tmp_path):
    st = PrefsStore(tmp_path)
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir(); b.mkdir()
    st.save({"fs": 52, "readRate": 0.9})
    saved = st.save_project_prefs(a, {"fs": 80, "readRate": 1.2, "mirror": True, "voicePreset": "max"})
    assert saved == {"fs": 80, "readRate": 1.2, "mirror": True}  # only View / prompter keys
    assert st.project_prefs(a)["fs"] == 80 and st.project_prefs(b) == {}
    assert st.get()["fs"] == 52  # the global default is untouched
    doc = st.export_doc()
    assert doc["projectPrefs"][str(a.resolve())]["readRate"] == 1.2
    st2 = PrefsStore(tmp_path / "other-computer")
    st2.import_doc(json.loads(json.dumps(doc)))
    assert st2.project_prefs(a)["mirror"] is True
    st.save_project_prefs(a, {})  # "use my defaults" again
    assert st.project_prefs(a) == {}
    assert set(PROJECT_KEYS) >= {"fs", "font", "readRate", "layout", "mirror", "thumb", "nextLine"}


def test_language_map_reset_and_unmap():
    pf.set_language("de", "khordegir")
    pf.set_language("en", "khordegir")
    assert pf.load()["map"]["de"] == "khordegir"
    pf.unmap("de")
    assert "de" not in pf.load()["map"]
    pf.reset_map()
    assert pf.load()["map"] == pf.DEFAULT_MAP


@pytest.fixture
def studio(tmp_path):
    if not (DECK / "video.yaml").is_file():
        pytest.skip("needs the deck")
    from khordegir.live import LiveApp
    p = tmp_path / "proj"
    shutil.copytree(DECK, p, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings", ".khordegir-*"))
    app = LiveApp(p)
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield app, f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def _post(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}, method="POST")
    return json.loads(_NOPROXY.open(req, timeout=30).read())


def _get(url):
    return json.loads(_NOPROXY.open(url, timeout=30).read())


def _until(cond, timeout=8.0):
    import time
    end = time.time() + timeout
    while not cond():
        assert time.time() < end, "timed out"
        time.sleep(0.1)


def test_live_endpoints_section_reset_and_project_view(studio):
    app, base = studio
    _post(base + "/live/prefs", {"fs": 70, "musicLevel": -22, "musicDuck": 4})
    r = _post(base + "/live/prefs/reset", {"keys": ["musicLevel", "musicDuck"]})
    assert r["prefs"]["fs"] == 70 and r["prefs"]["musicLevel"] == -14 and r["prefs"]["musicDuck"] == 9
    assert _get(base + "/live/prefs/project")["view"] == {}
    r = _post(base + "/live/prefs/project", {"view": {"fs": 96, "font": "Georgia, serif", "logo": False}})
    assert r["view"] == {"fs": 96, "font": "Georgia, serif"}
    assert _get(base + "/live/prefs/project")["view"]["fs"] == 96
    assert _get(base + "/live/prefs")["fs"] == 70  # global unchanged
    r = _post(base + "/live/profiles", {"action": "map", "lang": "de", "id": "mazda-media"})
    assert r["ok"] and r["map"]["de"] == "mazda-media"
    r = _post(base + "/live/profiles", {"action": "map_reset"})
    assert "de" not in r["map"] and r["map"]["fa"] == "khordegir"


@pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
def test_studio_page_project_view_section_reset_and_profiles_tab(studio):
    app, base = studio
    _post(base + "/live/prefs", {"fs": 60, "font": "Verdana, Tahoma, sans-serif", "lh": 1.5, "voicePreset": "max"})
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--no-proxy-server", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
        try:
            pg = b.new_page(viewport={"width": 1500, "height": 900})
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && studio.ready", timeout=30000)
            # this project only: View → Remember …, then make the text bigger
            pg.evaluate("() => { const c = document.getElementById('mProjView'); c.checked = true; c.dispatchEvent(new Event('change')); }")
            pg.keyboard.press("+")
            pg.wait_for_function("studio.prefs().fs === 66", timeout=5000)
            _until(lambda: _get(base + "/live/prefs/project")["view"].get("fs") == 66)
            assert _get(base + "/live/prefs")["fs"] == 60  # your default for every other project stays
            # reload: the project's own size comes back
            pg.reload(); pg.wait_for_function("window.studio && studio.ready", timeout=30000)
            assert pg.evaluate("studio.prefs().fs") == 66 and pg.evaluate("document.getElementById('mProjView').checked")
            # Preferences → Fonts & colours → Reset this section: only that tab
            pg.keyboard.press("Control+,")
            pg.click("#dlgPrefs .tabs button[data-tab=look]")
            pg.click("#dlgPrefs section[data-pane=look] [data-reset=look]")
            pg.wait_for_function("studio.prefs().lh === 1.32", timeout=5000)
            p = pg.evaluate("studio.prefs()")
            assert p["font"].startswith("Inter") and p["lh"] == 1.32 and p["voicePreset"] == "max"
            # turning the switch off: back to your defaults, the project override is gone
            pg.click("#dlgPrefs .tabs button[data-tab=prompter]")
            pg.evaluate("() => { const c = document.getElementById('pProjView'); c.checked = false; c.dispatchEvent(new Event('change')); }")
            pg.wait_for_function("studio.prefs().fs === 60", timeout=5000)
            _until(lambda: _get(base + "/live/prefs/project")["view"] == {})
            # Preferences → Profiles: the language → profile map, editable, with its own reset
            pg.click("#dlgPrefs .tabs button[data-tab=profiles]")
            pg.wait_for_selector("#pProfMap select[data-lang=fa]")
            pg.select_option("#pProfMap select[data-lang=en]", "khordegir")
            _until(lambda: _get(base + "/live/profiles")["map"]["en"] == "khordegir")
            pg.click("[data-reset=profiles]")
            _until(lambda: _get(base + "/live/profiles")["map"]["en"] == "mazda-media")
            # every Preferences tab has its reset button
            for tab in ("prompter", "look", "keys", "recording", "retakes", "logo", "voice", "music", "profiles"):
                assert pg.locator(f"#dlgPrefs section[data-pane={tab}] [data-reset={tab}]").count() == 1, tab
            assert pg.locator("#dlgExport .ex-sec-reset").count() >= 5
        finally:
            b.close()
