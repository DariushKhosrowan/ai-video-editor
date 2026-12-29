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
def _in_other_ui(sel):
    """A control that lives in another Studio window (the Jobs window, the job panel …): its id / class / attribute is
    in that window's page or script."""
    import re as _re
    text = "".join(p.read_text(encoding="utf-8", errors="replace") for p in LIVE_UI.glob("*") if p.suffix in (".html", ".js"))
    if sel.startswith("#"):
        return f'id="{sel[1:]}"' in text or f"id='{sel[1:]}'" in text or f'"{sel[1:]}"' in text
    if sel.startswith("."):
        return _re.search(r"[\s\"'`]" + _re.escape(sel[1:]) + r"[\s\"'`]", text) is not None
    m = _re.fullmatch(r'\[([\w-]+)="([^"]+)"\]', sel)
    return bool(m) and (f'{m.group(1)}="{m.group(2)}"' in text or f'"{m.group(2)}"' in text)


def test_feature_inventory_complete_in_studio_html():
    html = (LIVE_UI / "studio.html").read_text(encoding="utf-8")
    ids = set(re.findall(r'id="([^"]+)"', html)) | {f"[data-feature='{f}']" for f in re.findall(r'data-feature="([^"]+)"', html)}
    missing = []
    for f in FEATURES:
        for sel in f["selector"].split(","):
            sel = sel.strip()
            if not ((sel.startswith("#") and sel[1:] in ids) or sel in ids or _in_other_ui(sel)):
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
                    if pg.locator(sel.strip()).count() == 0 and _in_other_ui(sel.strip()):
                        continue  # a control of another Studio window (Jobs window, job panel …), drawn when it opens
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
    head = f.read_bytes()[:12]
    assert head[:4] == b"\x1a\x45\xdf\xa3" or head[4:8] == b"ftyp"  # WebM (EBML) or MP4 (Chrome 126+ records MP4 first)
    side = json.loads(Path(take["sidecar"]).read_text())
    assert [e["beat"] for e in side["events"]] == [1, 2, 3, 4]
    assert side["duration"] > 2 and len(side["pauses"]) == 1 and side["source"] == source
    assert all(b2["t"] > a["t"] for a, b2 in zip(side["events"], side["events"][1:]))


# ------------------------------------------------------------------ browser: the desktop app's native recorder path
# A fake window.khordegirDesktop (what desktop/preload.js exposes) drives the native path of startRecording through the
# real page. Regression: the merge of native recording + flags left `stream` undefined (healthWatch threw, Record did
# nothing in the desktop app) and `enc` block-scoped (status line + sidecar threw, Stop never saved, in the browser too).
_FAKE_DESK = """window.khordegirDesktop = {
  caps: async () => ({ ok: true, encoder: 'h264_nvenc', gpu: true, gpuName: 'Fake GPU' }),
  recorder: {
    start: async (o) => { window.__deskStart = o; return { ok: true, encoder: 'h264_nvenc', mic: 'fake mic' }; },
    pause() {}, resume() {},
    stop: async () => { await fetch('/live/rec/append?id=' + studio.rec.take.id, { method: 'POST', body: new Blob([new Uint8Array(4000)]) });
                        return { ok: true, duration: 1.5 }; } } };"""


@needs_browser
@needs_deck
def test_studio_desktop_native_record_button(tmp_path):
    proj = tmp_path / DECK.name
    shutil.copytree(DECK, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings"))
    srv, base = _serve(LiveApp(proj))
    errs, where = [], {"n": 0}
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=FAKE_MEDIA)
            ctx = b.new_context(viewport={"width": 1600, "height": 900}, permissions=["microphone", "camera"])
            pg = ctx.new_page(); _collect(pg, errs, "studio", where)
            pg.add_init_script("localStorage.setItem('khordegir_studio_prefs', JSON.stringify({source: 'tab', countdown: 1}))")
            pg.add_init_script(_FAKE_DESK)
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && studio.ready && studio.desktop && studio.desktop.ok", timeout=30000)
            pg.click("#bRecord")
            pg.wait_for_function("window.__deskStart && studio.rec", timeout=20000)
            assert pg.inner_text("#recLabel") == "Stop"
            assert pg.evaluate("__deskStart.file") and pg.evaluate("__deskStart.stage") is True
            time.sleep(1.2)
            pg.click("#bRecord")
            pg.wait_for_function("window.studio.saved >= 1", timeout=20000)
            take = pg.evaluate("studio.lastTake")
            assert pg.evaluate("studio.rec") is None and pg.inner_text("#recLabel") == "Record"
            b.close()
    finally:
        srv.shutdown()
    assert errs == [], errs
    side = json.loads(Path(take["sidecar"]).read_text())
    # master's recorder times the sidecar from the page clock (it adopts the native file duration only when the two
    # agree within 5 s), and this fake recorder never reports progress, so only check the duration is a number here.
    assert side["encoder"].startswith("native h264_nvenc") and isinstance(side["duration"], (int, float)) and side["source"] == "tab"


# ------------------------------------------------------------------ flags: retake from a flag
def test_session_plan_and_merged_sidecar():
    from khordegir.finish import merge_sidecars, session_plan
    sess = {"segments": [{"name": "a-p1.mp4", "duration": 6, "keep": 4}, {"name": "a-p2.mp4", "duration": 5, "keep": 0},
                         {"name": "a-p3.mp4", "duration": 5, "keep": 2.5}, {"name": "a-p4.mp4", "duration": 4, "keep": None}]}
    plan = session_plan(sess)
    assert [p["name"] for p in plan] == ["a-p1.mp4", "a-p3.mp4", "a-p4.mp4"]  # a part retaken from its very start is dropped
    assert [p["offset"] for p in plan] == [0.0, 4.0, 6.5]
    side = lambda d: {"duration": d, "events": [{"t": 0, "beat": 1}, {"t": d / 2, "beat": 2}], "pauses": []}  # noqa: E731
    m = merge_sidecars([(side(6), 4, 0.0), (side(5), 2.5, 4.0), (side(4), None, 6.5)])
    assert [(e["t"], e["beat"]) for e in m["events"]] == [(0.0, 1), (3.0, 2), (4.0, 1), (6.5, 1), (8.5, 2)]
    assert m["duration"] == 10.5


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")
def test_finish_stitches_a_flagged_session(tmp_path):
    import subprocess
    from khordegir.finish import finish
    for name, dur, col in (("s-p1.mp4", 6, "red"), ("s-p2.mp4", 5, "green")):
        subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", f"color=c={col}:s=640x360:r=30:d={dur}", "-f", "lavfi", "-i", f"sine=d={dur}",
                        "-c:v", "libx264", "-c:a", "aac", "-shortest", str(tmp_path / name)], check=True, capture_output=True)
        (tmp_path / name.replace(".mp4", ".beats.json")).write_text(json.dumps({"duration": dur, "events": [{"t": 0, "beat": 1}]}))
    (tmp_path / "s.session.json").write_text(json.dumps({"name": "s", "segments": [{"name": "s-p1.mp4", "duration": 6, "keep": 3.5},
                                                                                {"name": "s-p2.mp4", "duration": 5, "keep": None}]}))
    res = finish(str(tmp_path / "s.session.json"))
    out = Path(res["out"])
    assert out.name == "s-final.mp4" and res["parts"] == 2
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out)],
                               capture_output=True, text=True).stdout)
    assert abs(dur - 8.5) < 0.2
    assert json.loads((tmp_path / "s-final.beats.json").read_text())["duration"] == 8.5


def test_session_endpoints(tmp_path):
    from khordegir.live import Recorder
    r = Recorder(tmp_path / "recordings")
    assert r.last_session() is None
    r.save_session({"name": "take-1", "segments": [{"name": "take-1-p1.mp4", "duration": 3}], "flags": [{"seg": 0, "t": 2.0, "beat": 4}]})
    assert r.last_session()["flags"][0]["beat"] == 4
    with pytest.raises(ValueError):
        r.save_session({"name": "../"})


@needs_browser
@needs_deck
def test_studio_retake_from_flag(tmp_path):
    """record → A (flag at beat 3) → more beats → R stop → R: continues from the flag (stage back on beat 3, the part
    after the flag is cut) → A on the new part → stop → the session file holds 2 parts, the first cut at the flag."""
    proj = tmp_path / DECK.name
    shutil.copytree(DECK, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings"))
    app = LiveApp(proj)
    srv, base = _serve(app)
    errs, where = [], {"n": 0}
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=FAKE_MEDIA)
            ctx = b.new_context(viewport={"width": 1600, "height": 900}, permissions=["microphone", "camera"])
            pg = ctx.new_page(); _collect(pg, errs, "studio", where)
            pg.add_init_script("localStorage.setItem('khordegir_studio_prefs', JSON.stringify({source: 'voice', countdown: 0, cam: false}))")
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && studio.ready && studio.beat === 1", timeout=30000)
            pg.keyboard.press("r"); pg.wait_for_function("!!window.studio.rec", timeout=20000)
            for n in (2, 3):
                time.sleep(0.7); pg.keyboard.press("ArrowRight"); pg.wait_for_function(f"studio.beat === {n}", timeout=10000)
            time.sleep(0.8); pg.keyboard.press("a")  # good up to here (beat 3)
            assert pg.evaluate("studio.session.flags.length") == 1
            for n in (4, 5):
                time.sleep(0.5); pg.keyboard.press("ArrowRight"); pg.wait_for_function(f"studio.beat === {n}", timeout=10000)
            time.sleep(0.5); pg.keyboard.press("r"); pg.wait_for_function("window.studio.saved >= 1", timeout=30000)
            assert "⚑1" in pg.inner_text("#recLabel")
            pg.keyboard.press("r"); pg.wait_for_function("!!window.studio.rec", timeout=20000)
            pg.wait_for_function("studio.beat === 3", timeout=10000)  # stage jumped back to the flag's beat
            time.sleep(0.6); pg.keyboard.press("ArrowRight"); pg.wait_for_function("studio.beat === 4", timeout=10000)
            time.sleep(0.6); pg.keyboard.press("a")
            time.sleep(0.4); pg.keyboard.press("r"); pg.wait_for_function("window.studio.saved >= 2", timeout=30000)
            sess = pg.evaluate("studio.session")
            assert pg.locator("#flagBar .flag-chip").count() == 2
            pg.locator("#flagBar .flag-chip").first.click()  # pick the first flag again
            assert "⚑1" in pg.inner_text("#recLabel")
            b.close()
    finally:
        srv.shutdown()
    assert errs == [], errs
    assert len(sess["segments"]) == 2 and len(sess["flags"]) == 2
    f1 = sess["flags"][0]
    assert sess["segments"][0]["keep"] == f1["t"] and f1["beat"] == 3 and sess["segments"][0]["duration"] > f1["t"]
    disk = json.loads((proj / "recordings" / f"{sess['name']}.session.json").read_text())
    assert len(disk["segments"]) == 2
    side2 = json.loads((proj / "recordings" / (disk["segments"][1]["name"].rsplit(".", 1)[0] + ".beats.json")).read_text())
    assert side2["events"][0]["beat"] == 3 and [e["beat"] for e in side2["events"]][-1] == 4


def test_live_state_recording_cues():
    from khordegir.live import LiveState
    st = LiveState(5)
    st.apply("next")
    s1 = st.apply("flag")
    assert s1["beat"] == 2 and s1["cue"] == {"n": 1, "kind": "flag"}
    s2 = st.apply("retake")
    assert s2["cue"] == {"n": 2, "kind": "retake"} and s2["seq"] > s1["seq"]


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")
def test_preroll_clip(tmp_path):
    import subprocess
    from khordegir.live import Recorder
    r = Recorder(tmp_path / "recordings"); r.folder.mkdir(parents=True)
    subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "sine=d=6", "-c:a", "aac", str(r.folder / "t-p1.mp4")], check=True, capture_output=True)
    data = r.preroll("t-p1.mp4", 5.0, 3)
    clip = tmp_path / "pre.mp4"; clip.write_bytes(data)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(clip)],
                               capture_output=True, text=True).stdout or 0)
    assert 2.7 < dur < 3.3
    with pytest.raises(FileNotFoundError):
        r.preroll("../etc/passwd", 2, 2)


@needs_browser
@needs_deck
def test_studio_retake_beat_keeps_share_and_cues_and_toggle(tmp_path):
    """tab capture: X retakes the current beat without a second share prompt (devices kept live); a ⚑ cue from the
    phone prompter sets a flag; with Flags switched off, R records plain separate takes and A does nothing."""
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
            pg.add_init_script("""localStorage.setItem('khordegir_studio_prefs', JSON.stringify({source: 'tab', countdown: 0, retakeCountdown: 0, cam: false}));
              window.__shares = 0; const gdm = navigator.mediaDevices.getDisplayMedia.bind(navigator.mediaDevices);
              navigator.mediaDevices.getDisplayMedia = (o) => { window.__shares += 1; return gdm(o); };""")
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && studio.ready && studio.beat === 1", timeout=30000)
            pg.keyboard.press("r"); pg.wait_for_function("!!window.studio.rec", timeout=20000)
            for n in (2, 3):
                time.sleep(0.7); pg.keyboard.press("ArrowRight"); pg.wait_for_function(f"studio.beat === {n}", timeout=10000)
            time.sleep(1.0)
            _post(base + "/live/go", {"action": "flag"})  # ⚑ from the phone prompter
            pg.wait_for_function("studio.session && studio.session.flags.length === 1", timeout=10000)
            time.sleep(0.6); pg.keyboard.press("x")  # retake beat 3
            pg.wait_for_function("window.studio.saved >= 1 && !!window.studio.rec && studio.session.segments.length === 2", timeout=30000)
            assert pg.evaluate("studio.beat") == 3
            time.sleep(0.8); pg.keyboard.press("r"); pg.wait_for_function("window.studio.saved >= 2", timeout=30000)
            sess = pg.evaluate("studio.session"); shares = pg.evaluate("window.__shares")
            # switch Flags off: no flag UI, A ignored, R = a fresh take
            pg.click(".menu[data-menu=record] .mtop"); pg.click("[data-feature='record.flags_toggle']")
            assert pg.evaluate("document.body.classList.contains('no-flags')") and not pg.locator("#bFlag").is_visible()
            assert pg.inner_text("#recLabel") == "Record"
            pg.keyboard.press("r"); pg.wait_for_function("!!window.studio.rec", timeout=20000)
            time.sleep(0.8); pg.keyboard.press("a"); time.sleep(0.3); pg.keyboard.press("r")
            pg.wait_for_function("window.studio.saved >= 3", timeout=30000)
            assert pg.evaluate("studio.session") is None and "-p1" in pg.evaluate("studio.lastTake.name")
            b.close()
    finally:
        srv.shutdown()
    assert errs == [], errs
    assert shares == 1, "the retake re-asked to share the tab"
    first, second = sess["segments"]
    beat_flag = [f for f in sess["flags"] if f["kind"] == "beat"][0]
    assert beat_flag["beat"] == 3 and first["keep"] == beat_flag["t"] and first["duration"] > beat_flag["t"]
    side2 = json.loads((proj / "recordings" / (second["name"].rsplit(".", 1)[0] + ".beats.json")).read_text())
    assert side2["events"][0]["beat"] == 3


@needs_browser
@needs_deck
@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")
def test_studio_auto_flags_preroll_and_finish_session(tmp_path):
    """auto flag on every beat → [ picks an earlier flag → R plays the pre-roll, then records on → Finish session
    stitches part 1 (cut at the flag) + part 2 into one MP4 whose length is keep + part 2."""
    import subprocess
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
            pg.add_init_script("localStorage.setItem('khordegir_studio_prefs', JSON.stringify({source: 'tab', countdown: 0, cam: false, autoFlag: true, preroll: 1}))")
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && studio.ready && studio.beat === 1", timeout=30000)
            pg.keyboard.press("r"); pg.wait_for_function("!!window.studio.rec", timeout=20000)
            for n in (2, 3, 4):
                time.sleep(0.9); pg.keyboard.press("ArrowRight"); pg.wait_for_function(f"studio.beat === {n}", timeout=10000)
            time.sleep(0.8); pg.keyboard.press("r"); pg.wait_for_function("window.studio.saved >= 1", timeout=30000)
            assert pg.evaluate("studio.session.flags.length") == 3 and pg.locator("#flagBar .flag-chip.k-auto").count() == 3
            pg.keyboard.press("["); assert "⚑2" in pg.inner_text("#recLabel")  # flag 2 = beat 3 came on screen
            pg.keyboard.press("r")
            pg.wait_for_function("document.getElementById('countdown').classList.contains('preroll')", timeout=15000)
            pg.wait_for_function("!!window.studio.rec", timeout=20000)
            assert pg.evaluate("studio.beat") == 3
            time.sleep(1.5); pg.keyboard.press("r"); pg.wait_for_function("window.studio.saved >= 2", timeout=30000)
            sess = pg.evaluate("studio.session")
            b.close()
        j = _post(base + "/live/run", {"tool": "finish", "recording": sess["name"] + ".session.json"})["job"]
        for _ in range(200):
            s = json.loads(_NOPROXY.open(base + f"/live/run/{j}").read())
            if s["status"] != "running":
                break
            time.sleep(0.5)
        assert s["status"] == "done", s["output"]
    finally:
        srv.shutdown()
    assert errs == [], errs
    first, second = sess["segments"]
    assert first["keep"] is not None and first["keep"] < first["duration"] and len(sess["flags"]) == 2
    out = proj / "recordings" / f"{sess['name']}-final.mp4"
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out)],
                               capture_output=True, text=True).stdout)
    assert abs(dur - (first["keep"] + second["duration"])) < 0.6, (dur, first, second)
    merged = json.loads((proj / "recordings" / f"{sess['name']}-final.beats.json").read_text())
    assert [e["beat"] for e in merged["events"]][:3] == [1, 2, 3] and len(merged["parts"]) == 2


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")
def test_timeline_part_peaks_and_seekable(tmp_path):
    import subprocess
    from khordegir.live import Recorder
    r = Recorder(tmp_path / "recordings"); r.folder.mkdir(parents=True)
    # 1 s tone, 1 s silence, 1 s tone
    subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "sine=f=440:d=1", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono:d=1",
                    "-f", "lavfi", "-i", "sine=f=440:d=1", "-filter_complex", "[0][1][2]concat=n=3:v=0:a=1", "-c:a", "aac",
                    str(r.folder / "s-p1.mp4")], check=True, capture_output=True)
    (r.folder / "s-p1.beats.json").write_text(json.dumps({"events": [{"t": 0, "beat": 1}, {"t": 1.5, "beat": 2}]}))
    info = r.timeline_part("s-p1.mp4")
    assert 2.9 < info["duration"] < 3.2 and info["pps"] == 100 and info["events"][1]["beat"] == 2
    pk = info["peaks"]
    assert max(pk[20:80]) > 20 and max(pk[120:180]) < 3 and max(pk[220:280]) > 20  # sine = 1/8 full scale
    assert r.timeline_part("s-p1.mp4")["peaks"] == pk  # cached
    seek = r.seekable("s-p1.mp4")
    assert seek.is_file() and seek.parent.parent.name == ".timeline"  # recordings/.timeline/<projectId>/
    with pytest.raises(FileNotFoundError):
        r.timeline_part("../../secret.mp4")


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")
def test_range_requests(tmp_path):
    import urllib.request
    proj = tmp_path / DECK.name
    shutil.copytree(DECK, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings"))
    app = LiveApp(proj)
    app.recorder.folder.mkdir(parents=True, exist_ok=True)
    (app.recorder.folder / "x.mp4").write_bytes(bytes(range(256)) * 40)
    srv, base = _serve(app)
    try:
        req = urllib.request.Request(base + "/recordings/x.mp4", headers={"Range": "bytes=10-19"})
        resp = _NOPROXY.open(req)
        assert resp.status == 206 and resp.headers["Content-Range"] == "bytes 10-19/10240" and resp.read() == bytes(range(10, 20))
        resp = _NOPROXY.open(urllib.request.Request(base + "/recordings/x.mp4", headers={"Range": "bytes=-4"}))
        assert resp.read() == bytes(range(252, 256))
        assert len(_NOPROXY.open(base + "/recordings/x.mp4").read()) == 10240
    finally:
        srv.shutdown()


@needs_browser
@needs_deck
@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")
def test_studio_timeline(tmp_path):
    """record two beats → T opens the timeline (waveform, beats, flags) → keys move the playhead and set / drag / delete
    flags → R in the timeline records on from the playhead."""
    proj = tmp_path / DECK.name
    shutil.copytree(DECK, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings"))
    app = LiveApp(proj)
    srv, base = _serve(app)
    errs, where = [], {"n": 0}
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=FAKE_MEDIA + ["--auto-select-tab-capture-source-by-title=studio"])
            ctx = b.new_context(viewport={"width": 1600, "height": 950}, permissions=["microphone", "camera"])
            pg = ctx.new_page(); _collect(pg, errs, "studio", where)
            pg.add_init_script("localStorage.setItem('khordegir_studio_prefs', JSON.stringify({source: 'tab', countdown: 0, retakeCountdown: 0, cam: false}))")
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && studio.ready && studio.beat === 1", timeout=30000)
            pg.keyboard.press("r"); pg.wait_for_function("!!window.studio.rec", timeout=20000)
            for n in (2, 3):
                time.sleep(1.2); pg.keyboard.press("ArrowRight"); pg.wait_for_function(f"studio.beat === {n}", timeout=10000)
            time.sleep(1.2); pg.keyboard.press("r"); pg.wait_for_function("window.studio.saved >= 1", timeout=30000)
            beat_before = pg.evaluate("studio.beat")
            pg.keyboard.press("t")
            pg.wait_for_function("studio.timeline.open && studio.timeline.parts.length === 1 && studio.timeline.parts[0].peaks.length > 100", timeout=30000)
            tl = pg.evaluate("({total: studio.timeline.total, head: studio.timeline.head, ev: studio.timeline.parts[0].events.length})")
            assert tl["total"] > 3 and abs(tl["head"] - tl["total"]) < 0.05 and tl["ev"] >= 3
            pg.keyboard.press("Home"); assert pg.evaluate("studio.timeline.head") == 0
            pg.keyboard.press("ArrowDown"); pg.keyboard.press("ArrowDown")  # → start of beat 3
            h3 = pg.evaluate("studio.timeline.head")
            ev3 = pg.evaluate("studio.timeline.parts[0].events.find(e => e.beat === 3).t")
            assert abs(h3 - ev3) < 0.01
            pg.keyboard.press("ArrowLeft"); pg.keyboard.press("ArrowLeft"); pg.keyboard.press("ArrowLeft")  # 3 frames back
            assert abs(pg.evaluate("studio.timeline.head") - (h3 - 0.1)) < 0.005
            pg.keyboard.press("m")
            f = pg.evaluate("studio.session.flags[0]")
            assert f["beat"] == 2 and abs(f["t"] - (h3 - 0.1)) < 0.01 and pg.evaluate("studio.beat") == beat_before  # stage untouched
            # drag the flag's head to the start of beat 2 (snaps to it)
            box = pg.locator("#tlCanvas").bounding_box()
            st = pg.evaluate("({pps: studio.timeline.pps, scroll: studio.timeline.scroll, e2: studio.timeline.parts[0].events.find(e => e.beat === 2).t})")
            fx = box["x"] + f["t"] * st["pps"] - st["scroll"] + 3
            tx = box["x"] + st["e2"] * st["pps"] - st["scroll"] + 4
            pg.mouse.move(fx, box["y"] + 7); pg.mouse.down(); pg.mouse.move((fx + tx) / 2, box["y"] + 7, steps=4); pg.mouse.move(tx, box["y"] + 7, steps=4); pg.mouse.up()
            f2 = pg.evaluate("studio.session.flags[0]")
            assert abs(f2["t"] - st["e2"]) < 0.01 and f2["beat"] == 2, (f2, st)
            # play a moment, then pause
            pg.keyboard.press("Home"); pg.keyboard.press("Space"); time.sleep(1.2); pg.keyboard.press("Space")
            assert pg.evaluate("studio.timeline.head") > 0.4
            # delete flag at playhead, then make one at the beat-3 start and record from it
            pg.keyboard.press("ArrowDown"); pg.keyboard.press("Delete")
            assert pg.evaluate("studio.session.flags.length") == 0
            pg.keyboard.press("ArrowDown"); pg.keyboard.press("r")
            pg.wait_for_function("!!window.studio.rec && !studio.timeline.open", timeout=20000)
            assert pg.evaluate("studio.beat") == 3
            time.sleep(1.0); pg.keyboard.press("r"); pg.wait_for_function("window.studio.saved >= 2", timeout=30000)
            sess = pg.evaluate("studio.session")
            pg.keyboard.press("t"); pg.wait_for_function("studio.timeline.open && studio.timeline.parts.length === 2", timeout=30000)
            total2 = pg.evaluate("studio.timeline.total")
            pg.screenshot(path=str(tmp_path / "timeline.png"))
            pg.keyboard.press("Escape"); assert not pg.evaluate("studio.timeline.open")
            b.close()
    finally:
        srv.shutdown()
    assert errs == [], errs
    first, second = sess["segments"]
    assert abs(first["keep"] - ev3) < 0.01
    assert abs(total2 - (first["keep"] + second["duration"])) < 0.3


@needs_browser
@needs_deck
@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")
@pytest.mark.parametrize("quality,cam", [("720p30", False), ("720p30", True)])
def test_studio_performance_paths(tmp_path, quality, cam):
    """No webcam → the capture track goes straight to the encoder (no canvas); webcam PiP → composed at the chosen
    quality. Encoder auto-picked, health recorded in the sidecar, Finish still gives 1920×1080."""
    import subprocess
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
            prefs = {"source": "tab", "countdown": 0, "cam": cam, "quality": quality, "mbps": 12}  # old saved default → auto
            pg.add_init_script(f"localStorage.setItem('khordegir_studio_prefs', JSON.stringify({json.dumps(prefs)}))")
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && studio.ready", timeout=30000)
            hint = pg.evaluate("studio.checkComputer()")
            assert "Will use:" in hint and "720p" in hint and "3.6 Mbps" in hint and "Drawing on:" in hint, hint
            pg.keyboard.press("r"); pg.wait_for_function("!!window.studio.rec", timeout=20000)
            time.sleep(2.5)
            assert pg.evaluate("studio.directCapture") is (not cam)
            assert pg.evaluate("studio.encoder.label")
            pg.keyboard.press("r"); pg.wait_for_function("window.studio.saved >= 1", timeout=30000)
            sc = pg.evaluate("studio.lastSidecar"); take = pg.evaluate("studio.lastTake")
            b.close()
    finally:
        srv.shutdown()
    assert errs == [], errs
    assert sc["fps"] == 30 and sc["width"] == 1280 and sc["direct"] is (not cam) and "health" in sc and sc["encoder"]
    assert set(sc["health"]) >= {"videoFrames", "videoDropped", "audioLostMs", "stalls"}
    f = Path(take["file"]); f = f if f.is_absolute() else proj / f
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height", "-of", "json", str(f)], capture_output=True, text=True)
    streams = json.loads(probe.stdout)["streams"]
    v = [s for s in streams if s["codec_type"] == "video"][0]
    assert v["width"] <= 1280 and v["height"] <= 720
    assert any(s["codec_type"] == "audio" for s in streams)


def test_gpu_policy_and_args(monkeypatch):
    from khordegir import gpu
    monkeypatch.setenv("KHORDEGIR_GPU", "cpu")
    assert gpu.encoder_args(18)[:2] == ["-c:v", "libx264"] and not gpu.use_nvenc()
    monkeypatch.setenv("KHORDEGIR_GPU", "nvidia")
    monkeypatch.setattr(gpu, "nvenc", lambda ffmpeg=None: True)
    a = gpu.encoder_args(18, "medium")
    assert a[:2] == ["-c:v", "h264_nvenc"] and a[a.index("-cq") + 1] == "19" and a[a.index("-preset") + 1] == "p5"
    monkeypatch.setenv("KHORDEGIR_GPU", "auto")
    monkeypatch.setattr(gpu, "power", lambda: "battery")
    assert not gpu.use_nvenc()
    monkeypatch.setattr(gpu, "power", lambda: "ac")
    assert gpu.use_nvenc()
    monkeypatch.setattr(gpu, "nvidia", lambda: "NVIDIA GeForce RTX 3060 Laptop GPU")
    monkeypatch.setattr(gpu.sys, "platform", "linux")
    env = gpu.prime_env({})
    assert env["__NV_PRIME_RENDER_OFFLOAD"] == "1" and env["__GLX_VENDOR_LIBRARY_NAME"] == "nvidia"
    assert gpu.power.__call__() == "ac"
    st = gpu.status()
    assert st["nvidia"].startswith("NVIDIA") and st["encoder"] == "h264_nvenc"


def test_visuals_off_mode_wiring():
    """Visuals off: the stage is unloaded, Record falls back to voice + beat timings, webcam is off, battery offers it."""
    js = (LIVE_UI / "studio.js").read_text(encoding="utf-8")
    html = (LIVE_UI / "studio.html").read_text(encoding="utf-8")
    css = (LIVE_UI / "studio.css").read_text(encoding="utf-8")
    assert "visualsOff: false" in js and "batteryOffer: true" in js
    assert 'const recSource = () => (prefs.visualsOff ? "voice" : prefs.source);' in js
    assert "const src = recSource();" in js and "const src = prefs.source;" not in js
    assert 'prefs.visualsOff || power.on ? "about:blank"' in js  # stage unloaded: no drawing at all (also Upload-only mode)
    assert "(nat && camOn())" in js and "if (camOn() && !nativeRec())" in js
    assert '"/live/system"' in js and 'p === "battery"' in js
    for el in ("mVisualsOff", "batteryOffer", "bBatteryOn", "bBatteryNo", "visualsOffNote"):
        assert f'id="{el}"' in html, el
    assert "body.visuals-off #stageArea" in css


def test_read_aloud_presents_the_deck_with_the_computers_voice():
    """🔊 Read (S): each beat's script is spoken (sentences and (pause) as separate utterances, the spoken word lit),
    then the reader steps to the next slide like a presenter; it stops at the end, on S/Esc, and never records."""
    import shutil
    import subprocess
    if not shutil.which("node"):
        pytest.skip("node not installed")
    js = (LIVE_UI / "studio.js").read_text(encoding="utf-8")
    html = (LIVE_UI / "studio.html").read_text(encoding="utf-8")
    assert 'id="bReadAloud"' in html and 'data-act="readAloud"' in html and 'id="pReadVoice"' in html
    assert "if (reader) readStop(); // the computer's voice must never reach the take" in js
    start = js.index("  // ---------------------------------------------------------------- Read aloud")
    end = js.index("  function toggleRecord() {")
    engine = js[start:end]
    engine = js[js.index("  const CUE = "):js.index("  const fmtSay = ")] + engine  # the stage-direction cues the reader skips
    harness = r"""
const els = {};
const el = (id) => els[id] || (els[id] = { id, innerHTML: "", textContent: "", scrollTop: 0, classList: { add() {}, remove() {}, toggle() {} },
  querySelectorAll: (q) => (id === "now" ? spansOf(els.now.innerHTML) : []), querySelector: (q) => findSpan(q) });
let spanObjs = [];
function spansOf(h) { const out = []; h.replace(/data-c="(\d+)" data-i="(\d+)"/g, (_, c, i) => { out.push({ c: +c, i: +i, classList: { toggle() {}, add() {}, remove() {} }, scrollIntoView() {} }); }); spanObjs = out; return out; }
function findSpan(q) { const m = /data-c="(\d+)"\]\[data-i="(\d+)"/.exec(q); return m ? spanObjs.find((s) => s.c === +m[1] && s.i === +m[2]) : null; }
const $ = el;
const document = { body: { classList: { add() {}, remove() {} } } };
const spoken = [];
const window = { studio: {}, speechSynthesis: {
  getVoices: () => [{ name: "Microsoft Aria Online (Natural) - English (United States)", lang: "en-US" }, { name: "Google UK English Male", lang: "en-GB" }, { name: "Microsoft Dilara Online (Natural)", lang: "fa-IR" }],
  cancel() {}, speak(u) { spoken.push({ text: u.text, voice: u.voice && u.voice.name, rate: u.rate }); setTimeout(() => { u.onstart && u.onstart(); u.onboundary && u.onboundary({ name: "word", charIndex: u.text.length - 1 }); u.onend && u.onend(); }, 1); } } };
function SpeechSynthesisUtterance(t) { this.text = t; }
const esc = (t) => String(t);
const fmtSay = (t) => String(t);
let rec = null, status = [];
const setStatus = (m) => status.push(m);
let prefs = { readVoice: "", readRate: 0.85, readGap: 0, readStop: false };
const meta = { dir: "ltr" };
const beats = [{ say: "Three friends. One phone, raised to film." }, { say: "" }, { say: "Watch what happens to the room. (pause) Silence." }];
let state = { beat: 1, total: 3 };
let reader = null;
const live = { go(a) { setTimeout(() => { state = { beat: state.beat + 1, total: 3 }; if (reader && state.beat !== reader.beat) { reader.beat = state.beat; reader.timer = setTimeout(readBeat, 1); } }, 1); } };
""" + engine + r"""
readStart(false);
setTimeout(() => {
  console.log(JSON.stringify({ spoken, status, reading: !!reader, beat: state.beat, chunks: readChunks(beats[2].say).map((c) => [c.text.trim(), c.gap]) }));
}, 3200);
"""
    r = subprocess.run(["node", "-e", harness], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout.strip().splitlines()[-1])
    assert [s["text"] for s in out["spoken"]] == ["Three friends.", "One phone, raised to film.", "Watch what happens to the room.", "Silence."]
    assert all(s["voice"].startswith("Microsoft Aria Online") and s["rate"] == 0.85 for s in out["spoken"])  # best English voice
    assert out["beat"] == 3 and out["reading"] is False and "Read to the end" in out["status"][-1]
    assert ["Silence.", 650] in out["chunks"]  # (pause) is a real silence
    # tap a word while reading: it reads again from that word and goes on with the rest
    h2 = harness.replace("readStart(false);", "beats[0].say = 'One two three four. Five six.'; readStart(true); setTimeout(() => { spoken.length = 0; readFromWord(0, 2); }, 40);")
    r = subprocess.run(["node", "-e", h2], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout.strip().splitlines()[-1])
    assert [s["text"] for s in out["spoken"]][:2] == ["three four.", "Five six."], out["spoken"]
    assert "Reading from the word you tapped" in " ".join(out["status"])
    # [pause 1s] and other cues are never spoken
    h3 = harness.replace("readStart(false);", "beats[0].say = 'Hello there. [pause 1s] Again [breath] now.'; readStart(true);")
    out = json.loads(subprocess.run(["node", "-e", h3], capture_output=True, text=True, timeout=30).stdout.strip().splitlines()[-1])
    assert [s["text"] for s in out["spoken"]] == ["Hello there.", "Again now."]
