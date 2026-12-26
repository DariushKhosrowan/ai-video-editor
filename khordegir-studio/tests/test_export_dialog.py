"""Export… — one page with every export option (studio.html #dlgExport) and its single server job (POST /live/export),
plus the "background music resets to its default" fix.

The browser tests need Playwright + Chromium (`python3 -m playwright install chromium`); they are skipped otherwise.
"""
import json
import os
import re
import shutil
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

import pytest

from khordegir import music as mu
from khordegir import watermark as wm
from khordegir.live import LiveApp
from khordegir.project import PKG_DIR

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
LIVE_UI = PKG_DIR / "live_ui"
_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
needs_deck = pytest.mark.skipif(not (DECK / "video.yaml").is_file(), reason="deck not present")
needs_ff = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg not installed")
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
needs_browser = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")


def _app(tmp_path):
    proj = tmp_path / DECK.name
    shutil.copytree(DECK, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings"))
    app = LiveApp(proj)
    app.recorder.folder.mkdir(parents=True, exist_ok=True)
    return app


def _until(fn, timeout=10.0):
    """Poll: the page saves a moment after a change, and the browser can queue the request behind the stage's assets."""
    end = time.time() + timeout
    while True:
        try:
            if fn():
                return True
        except (KeyError, TypeError):
            pass
        if time.time() > end:
            return False
        time.sleep(0.1)


def _post(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}, method="POST")
    try:
        return json.loads(_NOPROXY.open(req, timeout=30).read())
    except urllib.error.HTTPError as e:
        return json.loads(e.read())


# ------------------------------------------------------------------ static
def test_export_dialog_markup_and_registry():
    html = (LIVE_UI / "studio.html").read_text(encoding="utf-8")
    for el in ("dlgExport", "exSrcLast", "exSrcPick", "exSrcSession", "exVidCrisp", "exQuality", "exVoice", "exVoicePreset",
               "exVoiceLufs", "exVoicePreview", "exMusic", "exMusicPick", "exMusicPlay", "exMusicLevel", "exMusicDuck",
               "exMusicFadeIn", "exMusicFadeOut", "exMusicUpload", "exLogo", "exLogoPos", "exLogoOpacity", "exLogoSize",
               "exStills", "exCues", "exBuild", "exGolden", "exName", "exFolder", "exOpenAfter", "exSummary", "exGo",
               "exProgress", "exReset", "exSaveDefault"):
        assert f'id="{el}"' in html, el
    # the old quick items stay (other tests and muscle memory rely on them)
    for f in ("export.finish_last", "export.rerender_last", "export.finish_session", "export.voice_last", "export.music_last",
              "export.stills", "export.cues", "export.build", "export.golden", "export.dialog"):
        assert f'data-feature="{f}"' in html, f
    # Export… is the first item of the Export menu
    menu = html[html.index('data-menu="export"'):]
    assert menu.index('data-feature="export.dialog"') < menu.index('data-feature="export.recordings"')
    feats = json.loads((LIVE_UI / "studio-features.json").read_text(encoding="utf-8"))["features"]
    assert any(f["id"] == "export_dialog" for f in feats)


def test_music_choice_is_saved_and_never_falls_back_silently():
    js = (LIVE_UI / "studio.js").read_text(encoding="utf-8")
    # root cause: picking a track never reached the playlist, and Save wrote `musicDraft.join(",") || "dark-secret"`
    assert '|| "dark-secret", musicLevel' not in js
    assert re.search(r'\$\("pMusicPick"\)\.onchange = \(\) => \{[^\n]*commitMusic', js)
    assert re.search(r'\$\("exMusicPick"\)\.onchange = \(\) => \{', js) and "commitMusic([v], false)" in js
    # a saved id that is not in the list keeps its own option instead of silently becoming the first track
    assert "Saved choice (not found now)" in js


# ------------------------------------------------------------------ server
def test_music_list_carries_neutral_scores():
    rows = LiveApp.music_list.__get__(type("A", (), {"pdir": None})())()
    km = [r for r in rows if r["id"].startswith("km-")]
    assert len(km) >= 20 and all(isinstance(r["neutral"], (int, float)) for r in km)
    assert all("neutral" not in r for r in rows if not r["id"].startswith("km-"))


def test_logo_corner_reaches_ffmpeg_and_cli():
    f = wm.overlay_filter("[v]", 1, "[o]", wm.make(position="tl", margin=2.5), 1920)
    assert "overlay=48:48" in f
    assert "overlay=48:H-h-48" in wm.overlay_filter("[v]", 1, "[o]", wm.make(position="bl"), 1920)
    assert "overlay=W-w-48:48" in wm.overlay_filter("[v]", 1, "[o]", wm.make(position="tr"), 1920)
    assert wm.make(position="nonsense")["position"] == "br"
    a = wm.cli_args(wm.from_prefs({"logoPos": "tr"}, "."))
    assert a[a.index("--logo-position") + 1] == "tr"


@needs_deck
def test_export_runs_finish_with_every_option_then_extras(tmp_path):
    app = _app(tmp_path)
    chains = []
    app.jobs.start_chain = lambda steps, cwd, extra=None: chains.append((steps, extra)) or "job1"
    folder = app.recorder.folder
    (folder / "t.webm").write_bytes(b"x")
    (folder / "t.beats.json").write_text('{"events": [{"t": 0, "beat": 1}], "duration": 2}')
    prefs = {"music": True, "musicTracks": "km-angevin-b,strain", "musicLevel": -20, "voice": True, "voicePreset": "light",
             "logo": True, "logoPos": "tl", "logoOpacity": 0.5, "fs": 70}
    r = app.export({"prefs": prefs, "recording": "t.webm", "crisp": True, "quality": "best", "name": "My video",
                    "extras": ["stills", "golden", "rm -rf"]})
    assert r["job"] == "job1" and r["outName"] == "My video.mp4" and r["music"] is True
    steps, extra = chains[-1]
    fin = steps[0]["args"]
    assert fin[:2] == ["finish", str(folder / "t.webm")] and steps[0]["required"]
    assert fin[fin.index("--crf") + 1] == "15" and "--rerender" in fin and fin[fin.index("-o") + 1] == str(folder / "My video.mp4")
    assert fin[fin.index("--music") + 1] == "km-angevin-b,strain" and fin[fin.index("--music-level") + 1] == "-20"
    assert fin[fin.index("--voice") + 1] == "light"
    assert fin[fin.index("--logo-position") + 1] == "tl" and fin[fin.index("--logo-opacity") + 1] == "0.5"
    assert [s["args"][0] for s in steps[1:]] == ["stills", "golden"]  # unknown extras are ignored
    assert extra["export"]["out"].endswith("My video.mp4")
    assert app.prefs()["fs"] == 70 and app.prefs()["musicTracks"] == "km-angevin-b,strain"  # the dialog's prefs were saved first

    # defaults: Finish's own output name, Smallest upload (AV1 / HEVC; H.264 Upload when neither works), no music when it is off
    app.export({"prefs": {"music": False, "logo": False}, "recording": "t.webm"})
    fin = chains[-1][0][0]["args"]
    assert "-o" not in fin and fin[fin.index("--crf") + 1] == "21" and "--music" not in fin and "--logo" not in fin
    assert fin[fin.index("--quality") + 1] == "smallest"
    app.export({"prefs": {"music": False, "logo": False}, "recording": "t.webm", "quality": "upload"})
    fin = chains[-1][0][0]["args"]
    assert fin[fin.index("--quality") + 1] == "upload" and fin[fin.index("--crf") + 1] == "21"  # Upload stays available
    app.export({"prefs": {"music": False, "logo": False, "exportQuality": "high"}, "recording": "t.webm", "quality": "high"})
    fin = chains[-1][0][0]["args"]
    assert fin[fin.index("--quality") + 1] == "high" and fin[fin.index("--crf") + 1] == "18"  # High stays available
    assert app.export({"recording": "t.webm"})["outName"] == "t.mp4"

    with pytest.raises(ValueError, match="no recording"):
        app.export({"recording": ""})
    with pytest.raises(ValueError, match="not found"):
        app.export({"recording": "../../etc/passwd"})
    (folder / "v.webm").write_bytes(b"x")
    with pytest.raises(ValueError, match="beat timings"):
        app.export({"recording": "v.webm", "crisp": True})
    (folder / "raw.mp4").write_bytes(b"x")
    (folder / "raw.beats.json").write_text("{}")
    with pytest.raises(ValueError, match="raw takes"):
        app.export({"recording": "t.webm", "name": "raw"})


@needs_deck
@needs_ff
def test_export_end_to_end_one_job(tmp_path):
    """A real 3-second take → Export… with music + logo + crf, through the HTTP API, polled like the page does."""
    app = _app(tmp_path)
    take = app.recorder.folder / "e2e.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=640x360:r=30:d=3", "-f", "lavfi", "-i",
                    "sine=f=220:d=3", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", "-shortest", str(take)], check=True)
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        r = _post(base + "/live/export", {"prefs": {"music": True, "musicTracks": "km-angevin-b", "logo": True, "logoPos": "bl"},
                                          "recording": "e2e.mp4", "quality": "small", "name": "e2e-out"})
        assert r["ok"], r
        for _ in range(240):
            job = json.loads(_NOPROXY.open(base + "/live/run/" + r["job"], timeout=10).read())
            if job["status"] != "running":
                break
            time.sleep(0.5)
        assert job["status"] == "done", job["output"][-2000:]
        assert job["steps"] == 1 and job["results"][0]["code"] == 0
        out = app.recorder.folder / "e2e-out.mp4"
        assert out.is_file() and (app.recorder.folder / "e2e-out.music-credits.txt").is_file()
        if mu.smart_ready(mu.make("strain")):  # Auto (smart), the default: its report next to the MP4
            rep = json.loads((app.recorder.folder / "e2e-out.smart-mix.json").read_text(encoding="utf-8"))
            assert rep["line"].startswith("Smart mix: music ") and rep["final_true_peak"] <= -1.0
        codecs = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name", "-of", "csv=p=0", str(out)],
                                capture_output=True, text=True).stdout.split()
        assert "h264" in codecs and "aac" in codecs
        # the finished MP4 is served for the result link
        assert _NOPROXY.open(base + "/recordings/e2e-out.mp4", timeout=10).status == 200
        bad = _post(base + "/live/export", {"recording": "nope.webm"})
        assert not bad["ok"] and "not found" in bad["error"]
    finally:
        srv.shutdown()


# ------------------------------------------------------------------ browser
@needs_deck
@needs_browser
def test_export_dialog_and_music_choice_survive_reload(tmp_path):
    app = _app(tmp_path)
    (app.recorder.folder / "t.webm").write_bytes(b"x")
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    errs = []
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=["--no-proxy-server", "--autoplay-policy=no-user-gesture-required"])
            pg = b.new_page(viewport={"width": 1400, "height": 900})
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && window.studio.ready", timeout=30000)
            # Preferences → Music: pick a track in the list, then CANCEL — the choice is kept anyway
            pg.evaluate("window.studio.act('prefs', { dataset: { tab: 'music' } })")
            pg.wait_for_function("document.querySelectorAll('#pMusicPick option').length > 20")
            pg.select_option("#pMusicPick", "km-floating-cities")
            pg.click("#dlgPrefs menu button[value=cancel]")
            pg.wait_for_function("!document.querySelector('#dlgPrefs').open")
            assert pg.evaluate("window.studio.prefs().musicTracks") == "km-floating-cities"
            assert _until(lambda: app.prefs()["musicTracks"] == "km-floating-cities")
            pg.reload()
            pg.wait_for_function("window.studio && window.studio.ready", timeout=30000)
            assert pg.evaluate("window.studio.prefs().musicTracks") == "km-floating-cities"
            # reopening Preferences shows it (it used to show the first track, and Save then wrote that back)
            pg.evaluate("window.studio.act('prefs', { dataset: { tab: 'music' } })")
            pg.wait_for_function("document.querySelector('#pMusicPick').value === 'km-floating-cities'")
            pg.click("#prefsSave")
            pg.wait_for_timeout(300)
            assert _until(lambda: app.prefs()["musicTracks"] == "km-floating-cities")

            # Export… opens with Ctrl+Shift+E and shows the same music; neutral-sorted list
            pg.keyboard.press("Control+Shift+E")
            pg.wait_for_selector("#dlgExport[open]")
            assert pg.input_value("#exMusicPick") == "km-floating-cities"
            first = pg.evaluate("[...document.querySelectorAll('#exMusicPick optgroup')[0].querySelectorAll('option')].slice(0, 3).map(o => o.value)")
            assert first[0] == "km-angevin-b"
            assert pg.is_checked("#exSrcLast") and not pg.is_disabled("#exGo")
            assert pg.is_disabled("#exVidCrisp")  # t.webm has no .beats.json
            assert "t.mp4" in pg.inner_text("#exSummary")
            # a section shows its details while it is switched on (Export… folds the others): switch music on first;
            # Extras has no switch — open it by its header
            pg.check("#exMusic")
            pg.select_option("#exMusicPick", "km-desert-city")
            pg.select_option("#exLogoPos", "tr")
            pg.click("#exSecExtrasFold")
            pg.check("#exStills")
            assert _until(lambda: app.prefs()["exportExtras"] == "stills" and app.prefs()["musicTracks"] == "km-desert-city")
            p = app.prefs()
            assert p["music"] is True and p["logoPos"] == "tr"
            assert "Desert City" in pg.inner_text("#exSummary") and "top-right" in pg.inner_text("#exSummary")
            # Save as my default → Reset to recommended → Use my default
            pg.click("#exSaveDefault")
            pg.click("#exReset")
            assert pg.evaluate("window.studio.prefs().music") is False and pg.input_value("#exLogoPos") == "br"
            pg.click("#exLoadDefault")
            assert pg.evaluate("window.studio.prefs().musicTracks") == "km-desert-city" and pg.input_value("#exLogoPos") == "tr"
            # Preferences → Music shows what Export… chose (one shared state)
            pg.keyboard.press("Escape")
            pg.evaluate("window.studio.act('prefs', { dataset: { tab: 'music' } })")
            pg.wait_for_function("document.querySelector('#pMusicPick').value === 'km-desert-city'")
            assert pg.input_value("#pLogoPos") == "tr"
            b.close()
    finally:
        srv.shutdown()
    assert not errs, errs
