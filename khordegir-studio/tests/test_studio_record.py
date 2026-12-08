"""Studio record mode (/studio), chapter_map robustness, zero-console-error sweep of the whole deck, the studio
feature inventory, `khordegir finish` timing, and the retention-storytelling lint.

The browser tests need Playwright + Chromium (`python3 -m playwright install chromium`); they are skipped otherwise.
The full deck sweep (83 beats × forward + backward + jumps × file:// and served) takes a few minutes.
"""
import json
import os
import re
import shutil
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

import pytest

from khordegir.catalog import lint_retention, load_style, master_prompt
from khordegir.finish import beat_segments
from khordegir.live import LiveApp
from khordegir.project import PKG_DIR, load_project
from khordegir.render import _prepare_stage_slide

_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
LIVE_UI = PKG_DIR / "live_ui"
FEATURES = json.loads((LIVE_UI / "studio-features.json").read_text(encoding="utf-8"))["features"]

try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
needs_browser = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
needs_deck = pytest.mark.skipif(not (DECK / "video.yaml").is_file(), reason="deck not present")
FAKE_MEDIA = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--auto-accept-this-tab-capture",
              "--autoplay-policy=no-user-gesture-required", "--allow-file-access-from-files", "--no-proxy-server"]
# the sandbox / offline CI cannot reach Google Fonts; that is a network condition, not a deck error
_NET = re.compile(r"Failed to load resource|net::ERR_|fonts\.googleapis|407")


def _serve(app):
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def _post(url, body, ctype="application/json"):
    data = body if isinstance(body, bytes) else json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": ctype}, method="POST")
    return json.loads(_NOPROXY.open(req, timeout=30).read())


def _collect(page, errs, tag, where):
    page.on("pageerror", lambda e: errs.append(f"{tag} pageerror beat {where['n']}: {e}"))
    page.on("console", lambda m: m.type in ("error", "warning") and not _NET.search(m.text)
            and errs.append(f"{tag} console.{m.type} beat {where['n']}: {m.text[:300]}"))


SCRUB = "() => { const d = Stage._dur || 4; for (let t = 0; t <= d + 0.3; t += 0.5) Stage.seek(t); return d; }"


# ------------------------------------------------------------------ static / unit
def test_feature_inventory_complete_in_studio_html():
    html = (LIVE_UI / "studio.html").read_text(encoding="utf-8")
    ids = set(re.findall(r'id="([^"]+)"', html)) | {f"[data-feature='{f}']" for f in re.findall(r'data-feature="([^"]+)"', html)}
    missing = []
    for f in FEATURES:
        for sel in f["selector"].split(","):
            sel = sel.strip()
            if not ((sel.startswith("#") and sel[1:] in ids) or sel in ids):
                missing.append(f"{f['id']}: {sel}")
    assert not missing, missing
    # every old prompter control is in the inventory
    old = (LIVE_UI / "prompter.html").read_text(encoding="utf-8")
    covered = {i for f in FEATURES for i in f.get("prompter_ids", [])}
    for el in re.findall(r'<(?:button|span|section)[^>]*id="(\w+)"', old):
        assert el in covered, f"prompter control {el} has no row in studio-features.json"
    assert (ROOT / "STUDIO-FEATURES.md").is_file()


def test_chapter_map_never_indexes_past_its_chapter_list():
    js = (PKG_DIR / "templates" / "chapter_map" / "template.js").read_text(encoding="utf-8")
    assert "S._deckChapters" in js and "(chapters[i] || {})" in js and "if (!card) return;" in js


def test_beat_segments_from_sidecar():
    side = {"duration": 10.0, "events": [{"t": 0, "beat": 1}, {"t": 2.5, "beat": 2}, {"t": 2.51, "beat": 3}, {"t": 6, "beat": 3, "blank": True}, {"t": 8, "beat": 4}]}
    assert beat_segments(side) == [(1, 0.0, 2.5), (3, 2.51, 5.49), (4, 8.0, 2.0)]


def test_retention_lint_rules():
    st = load_style("viral-v1")["storytelling"]
    assert len(st["rules"]) == 12
    say = lambda n: " ".join(["word"] * n)  # noqa: E731  (n words ≈ n/2.5 s)
    hook = [{"template": "viral_podcast", "chapter_title": "HOOK", "say": say(30)} for _ in range(4)]  # ~49 s
    ch1 = [{"template": "viral_podcast", "chapter_title": "ONE", "say": say(25)} for _ in range(12)]  # ~10.5 s each, no re-hook
    ch2 = [{"template": "viral_podcast", "chapter_title": "TWO", "say": say(10)}]
    w = [m for _, _, m in lint_retention(hook + ch1 + ch2, st)]
    assert any("the hook" in m for m in w)
    assert any("no payoff promise" in m for m in w)
    assert any("chapter 'ONE' ends without an open loop" in m for m in w)
    assert any("without a re-hook" in m for m in w)
    good = [{"template": "viral_podcast", "chapter_title": "HOOK", "say": "You freeze. By the end you'll see why a famous experiment explains it?"}]
    good += [{"template": "viral_podcast", "chapter_title": "ONE", "say": say(20) + "?"} for _ in range(3)]
    good += [{"template": "viral_podcast", "chapter_title": "TWO", "say": "So why does it hurt?"}]
    assert lint_retention(good, st) == []


def test_master_prompt_has_retention_section_and_map():
    mp = master_prompt("viral-v1")
    assert "Retention storytelling" in mp and "RETENTION MAP" in mp and "```retention" in mp
    assert (ROOT / "MASTER-PROMPT.md").read_text(encoding="utf-8").count("Retention storytelling") >= 1
    assert "Retention storytelling" in (LIVE_UI / "quest.html").read_text(encoding="utf-8")


# ------------------------------------------------------------------ server endpoints
@needs_deck
def test_studio_server_record_prefs_and_tools(tmp_path):
    proj = tmp_path / DECK.name
    shutil.copytree(DECK, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings"))
    app = LiveApp(proj)
    srv, base = _serve(app)
    try:
        assert b"bRecord" in _NOPROXY.open(base + "/studio", timeout=10).read()
        assert _post(base + "/live/prefs", {"fs": 60, "countdown": 2})["ok"]
        assert json.loads(_NOPROXY.open(base + "/live/prefs").read())["fs"] == 60
        t = _post(base + "/live/rec/start", {"ext": "webm", "name": "unit"})
        assert t["ok"] and t["name"] == "unit.webm"
        assert _post(base + f"/live/rec/append?id={t['id']}", b"\x1a\x45\xdf\xa3abc", "application/octet-stream")["bytes"] == 7
        r = _post(base + f"/live/rec/stop?id={t['id']}", {"sidecar": {"events": [{"t": 0, "beat": 1}], "duration": 1}})
        assert Path(r["file"]).stat().st_size == 7 and json.loads(Path(r["sidecar"]).read_text())["project"] == str(proj.resolve())
        recs = json.loads(_NOPROXY.open(base + "/live/recordings").read())["recordings"]
        assert recs[0]["name"] == "unit.webm" and recs[0]["sidecar"]
        j = _post(base + "/live/run", {"tool": "lint"})["job"]
        for _ in range(120):
            s = json.loads(_NOPROXY.open(base + f"/live/run/{j}").read())
            if s["status"] != "running":
                break
            time.sleep(0.5)
        assert s["status"] == "done" and "0 error" in s["output"]
        with pytest.raises(urllib.error.HTTPError):
            _post(base + "/live/run", {"tool": "rm -rf"})
    finally:
        srv.shutdown()


# ------------------------------------------------------------------ browser: zero console errors, every beat
def _order(n):
    return list(range(1, n + 1)) + list(range(n, 0, -1)) + [n // 2, 11, n - 3, 64 if n >= 64 else 2, 10, n, 1]


@needs_browser
@needs_deck
@pytest.mark.parametrize("variant", ["full", "no_injected_chapters", "yaml_without_chapters"])
def test_every_beat_file_url_zero_console_errors(variant, tmp_path):
    pdir = DECK
    if variant == "yaml_without_chapters":
        pdir = tmp_path / DECK.name
        shutil.copytree(DECK, pdir, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings"))
        y = (pdir / "video.yaml").read_text(encoding="utf-8")
        (pdir / "video.yaml").write_text(re.sub(r"^chapters:\n(?:[ -].*\n)+", "", y, flags=re.M), encoding="utf-8")
    proj = load_project(pdir, auto_lipsync=False)
    pl = []
    for s in proj["slides"]:
        d = _prepare_stage_slide(s, "16:9", fps=30)
        if variant == "no_injected_chapters":  # = a host that renders straight from YAML (the old studio preview / OBS stage)
            d.pop("_chapters", None); d.pop("_chapter_index", None)
        pl.append(d)
    errs, where = [], {"n": 0}
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=FAKE_MEDIA)
        page = b.new_page(viewport={"width": 1920, "height": 1080})
        _collect(page, errs, variant, where)
        page.goto((PKG_DIR / "stage" / "stage.html").as_uri() + "?theme=" + str(proj["theme"]))
        page.wait_for_function("document.title === 'ready'", timeout=30000)
        for n in _order(len(pl)):
            where["n"] = n
            page.evaluate("async ([s, th]) => { Stage.stop && Stage.stop(); await Stage.load(s, { theme: th }); }", [pl[n - 1], proj["theme"]])
            page.evaluate(SCRUB)
        b.close()
    assert errs == [], "\n".join(errs[:20])


@needs_browser
@needs_deck
def test_every_beat_served_stage_prompter_studio_zero_console_errors():
    app = LiveApp(DECK)
    srv, base = _serve(app)
    errs, where = [], {"n": 0}
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=FAKE_MEDIA)
            ctx = b.new_context(permissions=["microphone", "camera"])
            stage = ctx.new_page(); stage.set_viewport_size({"width": 1920, "height": 1080})
            prom = ctx.new_page(); prom.set_viewport_size({"width": 1600, "height": 900})
            studio = ctx.new_page(); studio.set_viewport_size({"width": 1600, "height": 900})
            for p, tag in ((stage, "stage"), (prom, "prompter"), (studio, "studio")):
                _collect(p, errs, tag, where)
            stage.goto(base + "/stage"); prom.goto(base + "/prompter"); studio.goto(base + "/studio")
            stage.wait_for_function("window.liveStage && liveStage.ready", timeout=30000)
            studio.wait_for_function("window.studio && studio.ready", timeout=30000)
            total = app.state.total

            def at(n):
                where["n"] = n
                stage.wait_for_function(f"liveStage.beat === {n}", timeout=20000)
                stage.evaluate(SCRUB)
            for n in range(2, total + 1):
                (stage if n % 2 else studio).keyboard.press("ArrowRight"); at(n)
            for n in range(total - 1, 0, -1):
                (prom if n % 2 else studio).keyboard.press("ArrowLeft"); at(n)
            studio.keyboard.press("End"); at(total)
            studio.keyboard.press("Home"); at(1)
            for k in "64":
                studio.keyboard.press(k)
            studio.keyboard.press("Enter"); at(64)
            for n in (50, 11, 77, 33, 83, 10, 81, 1):
                app.state.apply("goto", n); at(n)
            app.state.apply("goto", 64)  # open a fresh stage mid-deck
            mid = ctx.new_page(); mid.set_viewport_size({"width": 1920, "height": 1080}); _collect(mid, errs, "stage-mid", where)
            mid.goto(base + "/stage"); mid.wait_for_function("liveStage.beat === 64", timeout=30000); mid.evaluate(SCRUB)
            b.close()
    finally:
        srv.shutdown()
    assert errs == [], "\n".join(errs[:20])


# ------------------------------------------------------------------ browser: the studio itself
@needs_browser
@needs_deck
@pytest.mark.parametrize("source", ["tab", "voice"])
def test_studio_records_webm_and_beat_sidecar(source, tmp_path):
    proj = tmp_path / DECK.name
    shutil.copytree(DECK, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings"))
    app = LiveApp(proj)
    srv, base = _serve(app)
    errs, where = [], {"n": 0}
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=FAKE_MEDIA + ["--auto-select-tab-capture-source-by-title=studio"])
            ctx = b.new_context(viewport={"width": 1600, "height": 900}, permissions=["microphone", "camera"])
            pg = ctx.new_page(); _collect(pg, errs, "studio", where)
            pg.add_init_script("localStorage.setItem('khordegir_studio_prefs', JSON.stringify({source: '%s', countdown: 1, cam: %s}))"
                               % (source, "true" if source == "tab" else "false"))
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && studio.ready && studio.beat === 1", timeout=30000)
            # every inventoried feature is reachable: its element exists and is reachable from a menu / the main view
            for f in FEATURES:
                for sel in f["selector"].split(","):
                    assert pg.locator(sel.strip()).count() >= 1, f"{f['id']}: {sel}"
            pg.click(".menu[data-menu=view] .mtop"); assert pg.locator("[data-feature='view.mirror']").is_visible()
            pg.keyboard.press("Escape")
            pg.keyboard.press("?"); assert pg.locator("#dlgHelp").is_visible(); pg.keyboard.press("Escape")
            pg.keyboard.press("Control+,"); assert pg.locator("#dlgPrefs").is_visible(); pg.keyboard.press("Escape")
            pg.keyboard.press("m"); assert pg.evaluate("document.body.classList.contains('mirror')"); pg.keyboard.press("m")
            pg.keyboard.press("r")
            pg.wait_for_function("window.studio.rec || studio.errors.length", timeout=20000)
            assert pg.evaluate("!!studio.rec"), pg.evaluate("studio.errors")
            for n in (2, 3, 4):
                time.sleep(0.9); pg.keyboard.press("ArrowRight")
                pg.wait_for_function(f"studio.beat === {n}", timeout=10000)
            pg.keyboard.press("k"); time.sleep(0.5); pg.keyboard.press("k")
            time.sleep(0.8); pg.keyboard.press("r")
            pg.wait_for_function("window.studio.saved >= 1", timeout=30000)
            take = pg.evaluate("studio.lastTake")
            b.close()
    finally:
        srv.shutdown()
    assert errs == [], errs
    f = Path(take["file"])
    assert f.parent == proj.resolve() / "recordings" and f.stat().st_size > 1000
    assert f.read_bytes()[:4] == b"\x1a\x45\xdf\xa3"  # EBML / WebM
    side = json.loads(Path(take["sidecar"]).read_text())
    assert [e["beat"] for e in side["events"]] == [1, 2, 3, 4]
    assert side["duration"] > 2 and len(side["pauses"]) == 1 and side["source"] == source
    assert all(b2["t"] > a["t"] for a, b2 in zip(side["events"], side["events"][1:]))
