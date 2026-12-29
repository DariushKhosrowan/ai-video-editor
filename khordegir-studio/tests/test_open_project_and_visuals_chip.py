"""Open project (the Projects dialog): siblings newest first by their last change with a readable date ("Dec 18, 2026 · 3 days ago"),
templates (_new-video) pinned at the bottom; Recent newest first with the date too. Visuals off: a small chip in the
menu bar that never covers the prompter (full text ~3 s, then short; × hides it for the session); the phone prompter
has no such notice. Browser parts run in headless Chromium."""
from __future__ import annotations

import json
import os
import re
import shutil
import threading
import time
import urllib.request
from pathlib import Path
from types import SimpleNamespace

import pytest

from khordegir import live
from khordegir.prefs_store import PrefsStore as Store
from khordegir.project import PKG_DIR

ROOT = Path(__file__).resolve().parents[1]
LIVE_UI = PKG_DIR / "live_ui"
DECK = ROOT / "videos" / "who-really-invented-christmas"
DAY = 86400
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
needs_browser = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
needs_deck = pytest.mark.skipif(not (DECK / "video.yaml").is_file(), reason="deck not present")


def _proj(videos: Path, name: str, age_days: float, now: float) -> Path:
    d = videos / name
    (d / "img").mkdir(parents=True)
    (d / "video.yaml").write_text("title: x\n")
    (d / "img" / "a.jpg").write_bytes(b"x")
    t_old = now - 400 * DAY
    for f in (d / "video.yaml", d / "img" / "a.jpg"):
        os.utime(f, (t_old, t_old))
    t = now - age_days * DAY
    os.utime(d / "img" / "a.jpg", (t, t))        # the newest file, deep inside, decides
    return d


def test_project_mtime_newest_file_then_folder(tmp_path):
    now = time.time()
    d = _proj(tmp_path, "p", 3, now)
    (d / "__pycache__").mkdir()
    (d / "__pycache__" / "x.pyc").write_bytes(b"x")                      # caches don't count
    assert abs(live.project_mtime(d) - (now - 3 * DAY)) < 2
    empty = tmp_path / "empty"
    empty.mkdir()
    os.utime(empty, (now - 9 * DAY, now - 9 * DAY))
    assert abs(live.project_mtime(empty) - (now - 9 * DAY)) < 2                     # fallback: the folder itself


def test_projects_newest_first_templates_last(tmp_path):
    now = time.time()
    v = tmp_path / "videos"
    cur = _proj(v, "can-congress-stop-the-war", 10, now)
    _proj(v, "who-really-invented-christmas", 3, now)
    _proj(v, "ensaf-mehrabani", 0.1, now)
    _proj(v, "_new-video", 0.01, now)                                   # newest of all, still pinned at the bottom
    (v / "not-a-project").mkdir()
    out = live.LiveApp.projects(SimpleNamespace(pdir=cur.resolve()))
    assert [p["name"] for p in out] == ["ensaf-mehrabani", "who-really-invented-christmas", "can-congress-stop-the-war", "_new-video"]
    assert out[-1]["template"] and not out[0]["template"] and out[2]["current"]
    assert out[0]["mtime"] > out[1]["mtime"] > out[2]["mtime"]


def test_recent_is_newest_first(tmp_path):
    st = Store()
    a, b = tmp_path / "a", tmp_path / "b"
    for d in (a, b):
        d.mkdir()
        (d / "video.yaml").write_text("title: x\n")
    st.touch_recent("project", a)
    st.touch_recent("project", b)
    raw = json.loads(st.state_file.read_text())
    for r in raw["recent"]:                                             # an older file in the wrong order
        r["at"] = time.time() - (5 * DAY if r["path"] == str(b) else DAY)
    st.state_file.write_text(json.dumps(raw))
    assert [Path(r["path"]).name for r in Store().recent()] == ["a", "b"]


def test_phone_prompter_has_no_blocking_notice():
    html = (LIVE_UI / "prompter.html").read_text(encoding="utf-8")
    assert "visuals off" not in html.lower() and "vo-note" not in html
    studio = (LIVE_UI / "studio.html").read_text(encoding="utf-8")
    nav = studio[studio.index("<nav"):studio.index("</nav>")]
    assert 'id="visualsOffNote"' in nav and 'id="voClose"' in nav           # in the menu bar, not over the prompter
    main = studio[studio.index('<main id="main">'):studio.index("</main>")]
    assert "visualsOffNote" not in main


@needs_browser
@needs_deck
def test_open_project_dialog_and_visuals_chip_in_the_browser(tmp_path):
    now = time.time()
    v = tmp_path / "videos"
    proj = v / DECK.name
    shutil.copytree(DECK, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings", "*.mp4", "img", "preview"))
    for f in proj.rglob("*"):
        os.utime(f, (now - 3 * DAY, now - 3 * DAY))
    _proj(v, "ensaf-mehrabani", 0.2, now)
    _proj(v, "can-congress-stop-the-war", 30, now)
    _proj(v, "_new-video", 0.01, now)
    other = _proj(tmp_path / "elsewhere", "older-recent", 40, now)
    st = Store()
    st.touch_recent("project", other)
    app = live.LiveApp(proj)
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    errs = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=["--no-proxy-server"])
            pg = b.new_page(viewport={"width": 1280, "height": 800})
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(base + "/studio")
            pg.wait_for_function("document.getElementById('now') && document.getElementById('now').textContent !== 'Loading…'", timeout=20000)
            pg.evaluate('document.querySelector("[data-act=openProject]").click()')
            pg.wait_for_selector("#pjList .pj-row .pj-when", timeout=10000)
            order = pg.eval_on_selector_all("#dlgProjects .pj-row[data-name]", "els => els.map(e => e.dataset.name)")
            assert order == ["ensaf-mehrabani", DECK.name, "can-congress-stop-the-war", "_new-video"], order   # template last
            dates = pg.eval_on_selector_all("#dlgProjects .pj-row[data-name] .pj-when", "els => els.map(e => e.title)")
            assert all(re.search(r"[A-Z][a-z]{2} \d{1,2}, \d{4} · (.+ago|just now)$", d) for d in dates), dates
            assert dates[1].endswith("3 days ago") and dates[2].endswith("30 days ago")
            texts = pg.eval_on_selector_all("#dlgProjects .pj-row[data-name] .pj-when", "els => els.map(e => e.textContent)")
            assert texts[1] == "edited 3 days ago" and texts[2] == "edited 30 days ago", texts
            rec = pg.eval_on_selector_all("#pjElse .rec-when", "els => els.map(e => e.textContent)")   # recent, in other folders
            assert rec and re.search(r"(ago|just now)$", rec[0]) and re.match(r"[A-Z][a-z]{2} \d{1,2}, \d{4} · ", rec[0])
            pg.screenshot(path=str(tmp_path / "open-project.png"))
            pg.evaluate("document.getElementById('dlgProjects').close()")
            # Visuals off: a chip in the menu bar, never over the prompter text, short after ~3 s, × for the session
            pg.evaluate("window.studio.setVisualsOff(true)")
            pg.wait_for_selector("#visualsOffNote:not([hidden])")
            chip = pg.eval_on_selector("#visualsOffNote", "e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }")
            for sel in ("#prompterArea", "#now"):
                box = pg.eval_on_selector(sel, "e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }")
                overlap = not (chip[2] <= box[0] or box[2] <= chip[0] or chip[3] <= box[1] or box[3] <= chip[1])
                assert not overlap, (sel, chip, box)
            # nothing sits on top of the script: the element at the script's centre is the script
            hit = pg.evaluate("(() => { const r = document.getElementById('now').getBoundingClientRect(); const e = document.elementFromPoint(r.left + r.width / 2, r.top + Math.min(40, r.height / 2)); return !!e && !!e.closest('#prompterArea'); })()")
            assert hit
            assert "recorded" in pg.text_content("#voTxt")
            pg.screenshot(path=str(tmp_path / "visuals-off-chip.png"))
            time.sleep(3.4)
            assert pg.text_content("#voTxt") == "Visuals off" and "short" in pg.get_attribute("#visualsOffNote", "class")
            pg.click("#voClose")
            assert pg.is_hidden("#visualsOffNote") and pg.evaluate("sessionStorage.getItem('voDismissed')") == "1"
            pg.reload()
            pg.wait_for_function("document.body.classList.contains('visuals-off')", timeout=20000)
            assert pg.is_hidden("#visualsOffNote")                          # remembered for the session
            b.close()
    finally:
        srv.shutdown()
    assert not errs, errs
