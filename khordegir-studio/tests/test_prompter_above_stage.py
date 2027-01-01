"""View → Prompter above stage (camera above screen).

For a webcam on top of the screen: the script fills the top 38 % of the window right under the camera (the line being
read at the top edge), the stage is below it; the height is Preferences → Prompter → Prompter height; F still switches to
Stage only and back.
"""
import json
import os
import re
import shutil
import threading
from pathlib import Path

import pytest

from khordegir.live import LiveApp
from khordegir.prefs_store import PROJECT_KEYS
from khordegir.project import PKG_DIR

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
LIVE_UI = PKG_DIR / "live_ui"

try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False


def test_layout_is_in_the_view_menu_preferences_and_inventory():
    html = (LIVE_UI / "studio.html").read_text(encoding="utf-8")
    assert re.search(r'data-feature="view.layout.top".*value="top".*Prompter above stage \(camera above screen\)', html)
    assert '<option value="top">Prompter above stage (camera above screen)</option>' in html
    assert 'id="pTopH" min="20" max="60"' in html
    js = (LIVE_UI / "studio.js").read_text(encoding="utf-8")
    assert '"prompter", "top"].forEach((l) => document.body.classList.toggle("layout-" + l' in js
    assert "topH: 38" in js
    css = (LIVE_UI / "studio.css").read_text(encoding="utf-8")
    assert "body.layout-top #prompterArea { order: -1;" in css and "height: var(--toph, 38%)" in css
    feats = {f["id"]: f for f in json.loads((LIVE_UI / "studio-features.json").read_text(encoding="utf-8"))["features"]}
    assert "view.layout.top" in feats["prompter_above_stage"]["selector"]
    assert "topH" in PROJECT_KEYS   # a project that remembers its view keeps this height too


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
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


_GEOM = """() => { const r = (id) => document.getElementById(id).getBoundingClientRect();
  const m = r('main'), p = r('prompterArea'), s = r('stageArea'), now = r('now');
  return { mainTop: m.top, mainH: m.height, pTop: p.top, pH: p.height, pVis: getComputedStyle(document.getElementById('prompterArea')).display !== 'none',
           sTop: s.top, sH: s.height, nowTop: now.top, layout: [...document.body.classList].filter((c) => c.startsWith('layout-')) }; }"""


def _prefs_top_height(pg, v):
    # File → Preferences… (the dialog fills itself from the current settings), Prompter height, Save
    pg.evaluate("() => document.querySelector('[data-act=prefs][data-feature=\"file.prefs\"]').click()")
    pg.wait_for_function("document.getElementById('dlgPrefs').open")
    assert pg.evaluate("document.getElementById('pLayout').value") == "top"
    pg.evaluate(f"() => {{ document.getElementById('pTopH').value = {v}; document.getElementById('prefsSave').click(); }}")


@pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
def test_prompter_above_stage_in_browser(server):
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--no-proxy-server"])
        ctx = b.new_context(viewport={"width": 1366, "height": 820})
        ctx.route("https://**/*", lambda r: r.abort())
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(server + "/studio")
        pg.wait_for_function("window.studio && studio.ready", timeout=30000)
        # View → Prompter above stage
        pg.evaluate("() => { const i = document.querySelector('input[name=mlayout][value=top]'); i.checked = true; i.dispatchEvent(new Event('change')); }")
        pg.wait_for_function("document.body.classList.contains('layout-top')")
        g = pg.evaluate(_GEOM)
        assert g["layout"] == ["layout-top"]
        assert g["pVis"] and g["pTop"] <= g["sTop"] - g["pH"] + 2, g           # the script is ABOVE the stage
        assert abs(g["pH"] / g["mainH"] - 0.38) < 0.03, g                     # 38 % of the height by default
        assert g["nowTop"] - g["pTop"] < 40, g                                # the reading line at the top edge
        # Preferences → Prompter → Prompter height
        _prefs_top_height(pg, 50)
        pg.wait_for_timeout(300)
        g = pg.evaluate(_GEOM)
        assert abs(g["pH"] / g["mainH"] - 0.50) < 0.03, g
        # out-of-range heights are clamped (20–60 %)
        _prefs_top_height(pg, 95)
        pg.wait_for_timeout(300)
        assert abs(pg.evaluate(_GEOM)["pH"] / g["mainH"] - 0.60) < 0.03
        # F: stage only, and F again: back to the prompter above the stage
        pg.locator("body").press("f")
        pg.wait_for_function("document.body.classList.contains('layout-stage')")
        assert not pg.evaluate(_GEOM)["pVis"]
        pg.locator("body").press("f")
        pg.wait_for_function("document.body.classList.contains('layout-top')")
        assert pg.evaluate(_GEOM)["pVis"]
        assert not errs, errs
        b.close()
