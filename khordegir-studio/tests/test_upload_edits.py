"""Upload fields you edit (title, description, tags, playlist, AI content) are SAVED per episode and used by every
upload: Export → Upload + schedule shows and edits them; the Publish dialog's edits are kept too."""
from __future__ import annotations

import json
import os
import shutil
import threading
import urllib.request
from pathlib import Path

import pytest

from khordegir import youtube as yt
from khordegir import provenance as prov
from khordegir.live import LiveApp

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
needs_deck = pytest.mark.skipif(not (DECK / "video.yaml").is_file(), reason="deck not present")
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
needs_browser = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")


def _proj(tmp_path: Path) -> Path:
    p = tmp_path / DECK.name
    shutil.copytree(DECK, p, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings"))
    return p


@needs_deck
def test_saved_edits_are_used_and_do_not_touch_the_stage(tmp_path):
    p = _proj(tmp_path)
    h0 = prov.content_hash(p)
    gen = yt.gather(p)
    assert gen["edited"] == []
    yt.save_edits(p, {"title": "  My own title ", "tags": "one, two words", "contains_synthetic_media": True})
    m = yt.gather(p)
    assert m["title"] == "My own title" and m["tags"] == ["one", "two words"] and m["contains_synthetic_media"] is True
    assert m["sources"]["title"] == "your edit (saved)" and m["edited"] == ["contains_synthetic_media", "tags", "title"]
    assert (p / yt.EDITS_FILE).is_file() and "My own title" not in (p / "video.yaml").read_text(encoding="utf-8")
    assert prov.content_hash(p) == h0  # the take still matches the project
    # an explicit override (one Publish click) still wins over the saved edit
    assert yt.gather(p, overrides={"title": "Once"})["title"] == "Once"
    # a past saved publish time is dropped; an explicit --when wins
    yt.save_edits(p, {"publish_at": "2020-01-01T10:00:00Z"})
    assert "2020" not in yt.gather(p)["publish_at"]
    with pytest.raises(ValueError):
        yt.save_edits(p, {"title": "   "})
    with pytest.raises(ValueError):
        yt.save_edits(p, {"views": 3})
    yt.save_edits(p, {"title": None})
    assert yt.gather(p)["title"] == gen["title"]
    yt.save_edits(p, {}, reset=True)
    assert not (p / yt.EDITS_FILE).exists() and yt.gather(p)["edited"] == []


def _serve(app):
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def _post(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}, method="POST")
    return json.loads(_NOPROXY.open(req, timeout=60).read())


@needs_deck
def test_edits_endpoint(tmp_path):
    p = _proj(tmp_path)
    srv, base = _serve(LiveApp(p))
    try:
        j = _post(base + "/live/publish/edits", {"fields": {"title": "Edited here", "playlist": "Calm"}})
        assert j["ok"] and j["meta"]["title"] == "Edited here" and j["edits"]["playlist"] == "Calm"
        prev = json.loads(_NOPROXY.open(base + "/live/publish/preview").read())
        assert prev["meta"]["title"] == "Edited here"
        assert json.loads(_NOPROXY.open(base + "/live/publish/edits").read())["edits"]["title"] == "Edited here"
        assert _post(base + "/live/publish/edits", {"fields": {"title": ""}})["ok"] is False
        assert _post(base + "/live/publish/edits", {"reset": True})["meta"]["edited"] == []
    finally:
        srv.shutdown()


@needs_browser
@needs_deck
def test_export_page_shows_and_saves_the_upload_fields(tmp_path):
    p = _proj(tmp_path)
    srv, base = _serve(LiveApp(p))
    errs = []
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=["--no-proxy-server"])
            pg = b.new_page(viewport={"width": 1500, "height": 950})
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && window.studio.ready", timeout=30000)
            pg.evaluate("() => window.studio.act('exportDlg')")
            pg.wait_for_selector("#dlgExport[open]")
            assert pg.is_hidden("#exUpFields")
            pg.check("#exPublish")
            pg.wait_for_selector("#exUpFields .uf-title", state="visible")
            pg.wait_for_function("window.studio.exUp.state().loaded", timeout=15000)
            gen = pg.input_value("#exUpFields .uf-title")
            assert gen and "/100" in pg.inner_text("#exUpFields [data-n=title]")
            pg.fill("#exUpFields .uf-title", "A title I wrote")
            pg.fill("#exUpFields .uf-tags", "calm, history")
            pg.wait_for_function("document.querySelector('#exUpFields .uf-saved').textContent.includes('Saved')", timeout=10000)
            pg.evaluate("() => window.studio.exUp.flush()")  # the tags' save (leaving the title saved it right away)
            saved = json.loads((p / yt.EDITS_FILE).read_text(encoding="utf-8"))
            assert saved["title"] == "A title I wrote" and saved["tags"] == ["calm", "history"]
            assert pg.is_visible("#exUpFields .uf-reset")
            # too long: counted red and the export refuses before it starts
            pg.fill("#exUpFields .uf-title", "x" * 120)
            pg.wait_for_function("document.querySelector('#exUpFields [data-n=title]').classList.contains('bad')")
            pg.evaluate("() => window.studio.exUp.flush()")
            assert any("title" in e.lower() for e in pg.evaluate("window.studio.exUp.errors()"))
            pg.fill("#exUpFields .uf-title", "A title I wrote")
            pg.evaluate("() => window.studio.exUp.flush()")
            # the Publish dialog shows the same saved title, and saves its own edits
            pg.evaluate("() => window.studio.act('publishDlg')")
            pg.wait_for_function("document.getElementById('pubTitleIn').value === 'A title I wrote'", timeout=15000)
            assert pg.is_visible("#pubUseGen")
            pg.fill("#pubTitleIn", "Changed in Publish")
            pg.wait_for_function("document.getElementById('pubSaved').textContent.includes('Saved')", timeout=10000)
            assert json.loads((p / yt.EDITS_FILE).read_text(encoding="utf-8"))["title"] == "Changed in Publish"
            pg.once("dialog", lambda d: d.accept())
            pg.click("#pubUseGen")
            pg.wait_for_function(f"document.getElementById('pubTitleIn').value === {json.dumps(gen)}", timeout=10000)
            assert not (p / yt.EDITS_FILE).exists()
            b.close()
    finally:
        srv.shutdown()
    assert not errs, errs
