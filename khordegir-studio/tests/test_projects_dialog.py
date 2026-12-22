"""File → Open project: the Projects dialog — GET /live/projects metadata (title, playlist + episode, status, language,
words / runtime, thumbnail), POST /live/projects/mark (pin / archive: a name list in videos/.studio-projects.json,
nothing moved or deleted), archived projects hidden from Open recent, POST /live/projects/reveal + thumb validation,
and the dialog itself in headless Chromium (search, chips, keyboard, archive / pin)."""
from __future__ import annotations

import json
import os
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from types import SimpleNamespace

import pytest

from khordegir import live, projects_store as ps
from khordegir.prefs_store import PrefsStore

try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
needs_browser = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
DAY = 86400
_URL = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # straight to 127.0.0.1, never through a proxy
JPEG = __import__("base64").b64decode("/9j/4AAQSkZJRgABAQEASABIAAD/2wBDAP//////////////////////////////////////////////////////////////////////////////////////wgALCAABAAEBAREA/8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQABPxA=")  # a 1×1 JPEG


def _video(videos: Path, name: str, title: str, says: list, age_days: float, extra: str = "") -> Path:
    d = videos / name
    d.mkdir(parents=True)
    slides = "".join(f"- template: title\n  say: {json.dumps(s)}\n" for s in says)
    (d / "video.yaml").write_text(f"title: {json.dumps(title)}\ntheme: mazda-media\n{extra}slides:\n{slides}", encoding="utf-8")
    t = time.time() - age_days * DAY
    os.utime(d / "video.yaml", (t, t))
    return d


@pytest.fixture()
def channel(tmp_path):
    root = tmp_path / "studio"
    v = root / "videos"
    cur = _video(v, "medieval-christmas-en", "Medieval Christmas | Calm", ["one two three four five"] * 30, 1)
    _video(v, "medieval-winter-nights-en", "Winter Nights | Calm", ["a b c"], 0.5)
    _video(v, "yalda-longest-night", "Yalda: Why Iranians Refuse to Sleep", ["x y"], 5)
    _video(v, "ensaf-mehrabani", "انصاف و مهربانی", ["یک دو سه"], 9, "lang: fa\n")
    _video(v, "_new-video", "ویدیوی جدید", [], 0.01)
    (v / "yalda-longest-night" / "exports").mkdir()
    (v / "yalda-longest-night" / "exports" / "final.mp4").write_bytes(b"x")
    (v / "yalda-longest-night" / "thumbnail.jpg").write_bytes(JPEG)
    for f in (v / "yalda-longest-night").rglob("*"):
        os.utime(f, (time.time() - 5 * DAY,) * 2)
    (v / "not-a-project").mkdir()
    (root / "playlists").mkdir()
    (root / "playlists" / "calm.yaml").write_text(
        "title: Calm Medieval Life | History for Bedtime\nepisodes:\n"
        "- slug: medieval-christmas-en\n  title: Medieval Christmas\n  status: scripted\n"
        "- slug: medieval-winter-nights-en\n  title: Winter Nights\n  status: published\n  url: https://youtu.be/x\n", encoding="utf-8")
    return SimpleNamespace(root=root, videos=v, cur=cur.resolve())


def _app(ch):
    return SimpleNamespace(pdir=ch.cur, projects=lambda: live.LiveApp.projects(SimpleNamespace(pdir=ch.cur)))


def test_projects_metadata(channel):
    out = {p["name"]: p for p in live.LiveApp.projects(SimpleNamespace(pdir=channel.cur))}
    assert set(out) == {"medieval-christmas-en", "medieval-winter-nights-en", "yalda-longest-night", "ensaf-mehrabani", "_new-video"}
    mc = out["medieval-christmas-en"]
    assert mc["current"] and mc["title"] == "Medieval Christmas | Calm" and mc["lang"] == "en"
    assert mc["words"] == 150 and mc["runtime"] == 60                                     # 150 words at 150 wpm
    assert (mc["playlist"], mc["episode"], mc["status"], mc["status_from"]) == ("calm", 1, "scripted", "playlist")
    assert out["medieval-winter-nights-en"]["status"] == "published" and out["medieval-winter-nights-en"]["episode"] == 2
    y = out["yalda-longest-night"]
    assert y["playlist"] == "" and y["status"] == "recorded" and y["status_from"] == "folder" and y["thumb"] == "thumbnail.jpg"
    assert out["ensaf-mehrabani"]["lang"] == "fa" and out["ensaf-mehrabani"]["status"] == "scripted"
    assert out["_new-video"]["template"] and out["_new-video"]["status"] == "planned"
    assert not any(p["archived"] or p["pinned"] for p in out.values())


def test_pin_first_and_templates_last(channel):
    ps.mark(channel.videos, "ensaf-mehrabani", "pin")
    order = [p["name"] for p in live.LiveApp.projects(SimpleNamespace(pdir=channel.cur))]
    assert order == ["ensaf-mehrabani", "medieval-winter-nights-en", "medieval-christmas-en", "yalda-longest-night", "_new-video"]


def test_store_archive_pin_roundtrip(channel):
    v = channel.videos
    assert ps.load_marks(v) == {"archived": [], "pinned": []}
    ps.mark(v, "yalda-longest-night", "pin")
    doc = ps.mark(v, "yalda-longest-night", "archive")
    assert doc == {"archived": ["yalda-longest-night"], "pinned": []}                # archiving unpins
    raw = json.loads((v / ps.STORE_FILE).read_text())
    assert raw["schema"] == 1 and raw["archived"] == ["yalda-longest-night"]
    assert (v / "yalda-longest-night" / "video.yaml").is_file()                       # nothing moved or deleted
    assert not (v / (ps.STORE_FILE + ".bak")).exists()
    assert ps.mark(v, "yalda-longest-night", "unarchive") == {"archived": [], "pinned": []}
    ps.mark(v, "yalda-longest-night", "unpin")                                        # idempotent
    (v / ps.STORE_FILE).write_text("{not json")
    assert ps.load_marks(v) == {"archived": [], "pinned": []}                           # a broken file is an empty one
    (v / ps.STORE_FILE).write_text(json.dumps({"archived": ["../etc", "ok", 3], "pinned": "x"}))
    assert ps.load_marks(v) == {"archived": ["ok"], "pinned": []}


@pytest.mark.parametrize("name", ["", "..", "../videos", "a/b", "not-a-project", "missing", "/etc", "medieval-christmas-en/img"])
def test_store_rejects_bad_names(channel, name):
    with pytest.raises(ValueError):
        ps.mark(channel.videos, name, "archive")
    assert not (channel.videos / ps.STORE_FILE).exists()


def test_store_rejects_bad_action(channel):
    with pytest.raises(ValueError):
        ps.mark(channel.videos, "yalda-longest-night", "delete")


def test_archived_hidden_from_recent(channel):
    st = PrefsStore()
    st.touch_recent("project", channel.videos / "yalda-longest-night")
    st.touch_recent("project", channel.videos / "ensaf-mehrabani")
    app = SimpleNamespace(store=st)
    names = lambda: [Path(r["path"]).name for r in live.LiveApp._recent_unarchived(app)]  # noqa: E731
    assert {"yalda-longest-night", "ensaf-mehrabani"} <= set(names())
    ps.mark(channel.videos, "yalda-longest-night", "archive")
    assert "yalda-longest-night" not in names() and "ensaf-mehrabani" in names()
    assert any(Path(r["path"]).name == "yalda-longest-night" for r in st.recent())   # still in the store, only hidden


def _post(base, path, body):
    req = urllib.request.Request(base + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    try:
        with _URL.open(req, timeout=10) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


@pytest.fixture()
def server(channel):
    app = live.LiveApp(channel.cur)
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield SimpleNamespace(base=f"http://127.0.0.1:{srv.server_address[1]}", app=app, ch=channel)
    srv.shutdown()


def test_http_endpoints(server, monkeypatch):
    b = server.base
    doc = json.loads(_URL.open(b + "/live/projects", timeout=10).read())
    assert {"projects", "videos", "store", "statuses"} <= set(doc)
    assert {p["name"] for p in doc["projects"]} >= {"medieval-christmas-en", "_new-video"}
    code, j = _post(b, "/live/projects/mark", {"name": "ensaf-mehrabani", "action": "archive"})
    assert code == 200 and j["ok"] and j["archived"] == ["ensaf-mehrabani"] and not j["current"]
    doc = json.loads(_URL.open(b + "/live/projects", timeout=10).read())
    assert next(p for p in doc["projects"] if p["name"] == "ensaf-mehrabani")["archived"]
    code, j = _post(b, "/live/projects/mark", {"name": "medieval-christmas-en", "action": "archive"})  # the open one: allowed
    assert code == 200 and j["current"]
    for bad in ({"name": "../x", "action": "archive"}, {"name": "not-a-project", "action": "pin"}, {"name": "yalda-longest-night", "action": "rm"}):
        code, j = _post(b, "/live/projects/mark", bad)
        assert code == 400 and j["ok"] is False
    code, j = _post(b, "/live/projects/reveal", {"name": "../.."})
    assert code == 400
    opened = []
    monkeypatch.setattr(live.subprocess, "Popen", lambda cmd, **k: opened.append(cmd))
    code, j = _post(b, "/live/projects/reveal", {"name": "yalda-longest-night"})
    assert code == 200 and j["ok"] and opened and opened[0][-1].endswith("yalda-longest-night")
    with _URL.open(b + "/live/projects/thumb?name=yalda-longest-night", timeout=10) as r:
        assert r.headers["Content-Type"] == "image/jpeg" and r.read() == JPEG
    for q, code in (("ensaf-mehrabani", 404), ("..%2F..", 400), ("", 400)):
        with pytest.raises(urllib.error.HTTPError) as e:
            _URL.open(b + "/live/projects/thumb?name=" + q, timeout=10)
        assert e.value.code == code


def test_open_still_switches(server):
    code, j = _post(server.base, "/live/open", {"name": "yalda-longest-night"})
    assert code == 200 and j["ok"] and server.app.pdir.name == "yalda-longest-night"
    code, j = _post(server.base, "/live/open", {"name": "../x"})
    assert code == 400


@needs_browser
def test_projects_dialog_in_the_browser(server):
    errs = []
    with sync_playwright() as p:
        br = p.chromium.launch(args=["--no-proxy-server"])
        pg = br.new_page(viewport={"width": 1280, "height": 860})
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(server.base + "/studio")
        pg.wait_for_function("document.getElementById('now') && document.getElementById('now').textContent !== 'Loading…'", timeout=20000)
        pg.keyboard.press("Control+Shift+O")                                        # the shortcut opens the new dialog
        pg.wait_for_selector("#dlgProjects[open] #pjList .pj-row", timeout=10000)
        assert pg.evaluate("document.activeElement.id") == "pjSearch"
        rows = lambda: pg.eval_on_selector_all("#pjList .pj-row", "els => els.map(e => e.dataset.name)")  # noqa: E731
        srv_order = [p["name"] for p in json.loads(_URL.open(server.base + "/live/projects", timeout=10).read())["projects"] if not p["template"]]
        assert rows() == srv_order and set(srv_order) == {"medieval-winter-nights-en", "medieval-christmas-en", "yalda-longest-night", "ensaf-mehrabani"}
        assert srv_order[-2:] == ["yalda-longest-night", "ensaf-mehrabani"]           # newest first
        assert pg.eval_on_selector_all("#pjTpl .pj-row", "els => els.map(e => e.dataset.name)") == ["_new-video"]
        cur = '#pjList .pj-row[data-name="medieval-christmas-en"]'
        assert pg.inner_text(cur + " .pj-here") == "● open" and not pg.query_selector(cur + " [data-pj=open]")
        assert "Ep 1" in pg.text_content(cur + " .pj-pl") and pg.text_content(cur + " .pj-st") == "scripted"
        assert pg.get_attribute('#pjList .pj-row[data-name="medieval-winter-nights-en"] .pj-st', "data-st") == "published"
        assert pg.query_selector('#pjList .pj-row[data-name="yalda-longest-night"] .pj-th img')
        # chips + search
        pg.click("#pjChips [data-f=playlist]")
        assert sorted(rows()) == ["medieval-christmas-en", "medieval-winter-nights-en"]
        pg.click("#pjChips [data-f=recorded]")
        assert rows() == ["yalda-longest-night"]
        pg.click("#pjChips [data-f=all]")
        pg.fill("#pjSearch", "medieval life")                                        # the playlist's title
        assert sorted(rows()) == ["medieval-christmas-en", "medieval-winter-nights-en"]
        pg.fill("#pjSearch", "yalda")
        assert rows() == ["yalda-longest-night"] and pg.query_selector("#pjList mark")
        pg.fill("#pjSearch", "")
        pg.select_option("#pjSort", "title")
        assert rows()[0] == "ensaf-mehrabani" or rows()[0] == "medieval-christmas-en"
        pg.select_option("#pjSort", "playlist")
        assert rows()[:2] == ["medieval-christmas-en", "medieval-winter-nights-en"]
        pg.select_option("#pjSort", "recent")
        # keyboard: ↓ from the search box goes into the list, ↓ again moves
        pg.focus("#pjSearch")
        pg.keyboard.press("ArrowDown")
        assert pg.evaluate("document.activeElement.dataset.name") == srv_order[0]
        pg.keyboard.press("ArrowDown")
        assert pg.evaluate("document.activeElement.dataset.name") == srv_order[1]
        # pin, archive (+ the Archived chip), unarchive
        pg.click('#pjList .pj-row[data-name="ensaf-mehrabani"] [data-pj=pin]')
        pg.wait_for_function("document.querySelector('#pjList .pj-row').dataset.name === 'ensaf-mehrabani'")
        pg.click('#pjList .pj-row[data-name="yalda-longest-night"] [data-pj=archive]')
        pg.wait_for_function("!document.querySelector('#pjList .pj-row[data-name=\"yalda-longest-night\"]')")
        assert ps.load_marks(server.ch.videos) == {"archived": ["yalda-longest-night"], "pinned": ["ensaf-mehrabani"]}
        pg.click("#pjChips [data-f=archived]")
        assert rows() == ["yalda-longest-night"] and pg.inner_text("#pjChips [data-f=archived] i") == "1"
        pg.click('#pjList .pj-row[data-name="yalda-longest-night"] [data-pj=archive]')  # Unarchive
        pg.wait_for_function("!document.querySelector('#pjList .pj-row[data-name=\"yalda-longest-night\"]')")
        assert ps.load_marks(server.ch.videos)["archived"] == []
        # archiving the open project asks first (dismissed → nothing changes)
        pg.click("#pjChips [data-f=all]")
        pg.once("dialog", lambda d: d.dismiss())
        pg.click(cur + " [data-pj=archive]")
        time.sleep(0.3)
        assert ps.load_marks(server.ch.videos)["archived"] == []
        # Enter on a focused row opens it (switches the Studio and reloads)
        pg.focus('#pjList .pj-row[data-name="yalda-longest-night"]')
        with pg.expect_navigation(timeout=15000):
            pg.keyboard.press("Enter")
        assert server.app.pdir.name == "yalda-longest-night"
        br.close()
    assert not errs, errs
