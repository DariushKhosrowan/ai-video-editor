"""The Timeline's editing tools in the real Studio page: W cuts off the end, S + Delete, I/O + X, dragging a clip's
edge, crop with a preset, Ctrl+Z / Ctrl+Shift+Z — the edits land in the session file, the preview follows them, and
Finish exports exactly what the timeline shows.

Needs Playwright + Chromium and ffmpeg (skipped otherwise, and with KHORDEGIR_SKIP_BROWSER=1).
"""
import json
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path

import pytest

from khordegir import finish
from khordegir.live import LiveApp

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
needs_deck = pytest.mark.skipif(not (DECK / "video.yaml").is_file(), reason="deck not present")
needs_ff = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg not installed")
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
needs_browser = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")


def _project(tmp_path):
    d = tmp_path / "proj"
    shutil.copytree(DECK, d, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings", "studio-prefs.json"))
    rec = d / "recordings"; rec.mkdir()
    take = rec / "take-001.webm"
    # 6 s: a counter you can see (the second shown big) and a tone, so the preview's position can be read back
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=320x180:r=30:d=6", "-f", "lavfi", "-i", "sine=f=330:d=6",
                    "-c:v", "libvpx", "-b:v", "400k", "-c:a", "libopus", "-shortest", str(take)], check=True)
    take.with_name("take-001.beats.json").write_text(json.dumps(
        {"project": str(d.resolve()), "duration": 6, "events": [{"t": 0, "beat": 1}, {"t": 3, "beat": 2}]}))
    sf = rec / "s1.session.json"
    sf.write_text(json.dumps({"name": "s1", "project": str(d.resolve()), "segments": [{"name": "take-001.webm", "duration": 6, "keep": None}],
                              "flags": []}))
    return d, sf


def _serve(app):
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def _disk(sf: Path):
    return json.loads(sf.read_text(encoding="utf-8"))


def _wait_disk(sf: Path, pred, timeout=10.0):
    end = time.time() + timeout
    while time.time() < end:
        try:
            s = _disk(sf)
            if pred(s):
                return s
        except (OSError, ValueError):
            pass
        time.sleep(0.1)
    raise AssertionError(f"session file never matched: {sf.read_text(encoding='utf-8')}")


@needs_deck
@needs_ff
@needs_browser
def test_edit_on_the_timeline_then_export(tmp_path):
    proj, sf = _project(tmp_path)
    app = LiveApp(proj)
    srv, base = _serve(app)
    errs = []
    T = "studio.timeline"
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(args=["--no-proxy-server", "--autoplay-policy=no-user-gesture-required"])
            pg = br.new_context(viewport={"width": 1500, "height": 950}).new_page()
            pg.on("pageerror", lambda e: errs.append(str(e)))
            # script errors only (a resource the sandbox's network refuses, a font or an update check, is not ours)
            pg.on("console", lambda m: m.type == "error" and "Failed to load resource" not in m.text and errs.append(m.text))
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && studio.ready && studio.session && studio.session.segments.length", timeout=30000)
            pg.keyboard.press("t")
            pg.wait_for_function(f"{T}.open && {T}.parts.length === 1 && {T}.parts[0].peaks.length > 50", timeout=30000)
            total0 = pg.evaluate(f"{T}.total")
            assert total0 == pytest.approx(6.0, abs=0.1)

            # 1. W at 4.5 s: cut off the last part of the video
            pg.evaluate("KhordegirTimeline.setHead(4.5)"); pg.keyboard.press("w")
            assert pg.evaluate(f"{T}.total") == pytest.approx(4.5, abs=1e-3)
            s = _wait_disk(sf, lambda s: s.get("edits"))
            assert s["edits"]["v"] == 1 and s["edits"]["clips"] == [{"part": "take-001.webm", "in": 0, "out": 4.5}]
            assert "4.5" in pg.inner_text("#tlEditSum") or "00:04.50" in pg.inner_text("#tlEditSum")

            # 2. undo / redo
            pg.keyboard.press("Control+z"); assert pg.evaluate(f"{T}.total") == pytest.approx(total0, abs=1e-3)
            _wait_disk(sf, lambda s: "edits" not in s)  # back to no edits: the file is as it was
            pg.keyboard.press("Control+Shift+z"); assert pg.evaluate(f"{T}.total") == pytest.approx(4.5, abs=1e-3)

            # 3. S at 1.0 s → the piece after the playhead is selected → Delete removes it (ripple) → undo
            pg.evaluate("KhordegirTimeline.setHead(1.0)"); pg.keyboard.press("s")
            assert pg.evaluate(f"{T}.prog.length") == 2 and pg.evaluate(f"{T}.sel") == 1
            pg.keyboard.press("Delete"); assert pg.evaluate(f"{T}.total") == pytest.approx(1.0, abs=1e-3)
            pg.keyboard.press("Control+z"); assert pg.evaluate(f"{T}.total") == pytest.approx(4.5, abs=1e-3)

            # 4. I at 1.0, O at 2.0, X: cut the range (the clips are split at 1.0 already — still one range cut)
            pg.evaluate("KhordegirTimeline.setHead(1.0)"); pg.keyboard.press("i")
            pg.evaluate("KhordegirTimeline.setHead(2.0)"); pg.keyboard.press("o")
            pg.keyboard.press("x")
            assert pg.evaluate(f"{T}.total") == pytest.approx(3.5, abs=1e-3)
            assert pg.evaluate(f"{T}.markIn") is None
            # the preview follows the edit: 1.5 s on the timeline is 2.5 s of the take
            pg.evaluate("KhordegirTimeline.setHead(1.5)")
            pg.wait_for_function("(() => { const v = document.getElementById('tlVideo'); return v.readyState >= 1 && !v.seeking && Math.abs(v.currentTime - 2.5) < 0.05; })()", timeout=10000)

            # 5. drag the end of the last clip 0.5 s to the left in the Clips lane (trim)
            st = pg.evaluate(f"({{pps: {T}.pps, scroll: {T}.scroll, total: {T}.total}})")
            box = pg.locator("#tlCanvas").bounding_box()
            y = box["y"] + 18 + 22 + 11
            x_end = box["x"] + st["total"] * st["pps"] - st["scroll"] - 1
            pg.mouse.move(x_end, y); pg.mouse.down()
            pg.mouse.move(x_end - 0.25 * st["pps"], y, steps=3); pg.mouse.move(x_end - 0.5 * st["pps"], y, steps=3); pg.mouse.up()
            assert pg.evaluate(f"{T}.total") == pytest.approx(st["total"] - 0.5, abs=0.06)
            total_ui = pg.evaluate(f"{T}.total")

            # 6. crop: C, preset 9:16, Done → the preview shows the cropped picture
            pg.keyboard.press("c"); assert pg.is_visible("#tlCropPanel")
            pg.select_option("#tlCropAspect", "9:16")
            assert pg.evaluate(f"{T}.edits.crop") == {"x": 656, "y": 0, "w": 606, "h": 1080, "aspect": "9:16"}
            pg.click("#tlCropDone"); assert not pg.is_visible("#tlCropPanel")
            ratio = pg.evaluate("(() => { const b = document.getElementById('tlVidBox').getBoundingClientRect(); return b.width / b.height; })()")
            assert ratio == pytest.approx(606 / 1080, abs=0.02)
            # numeric edges
            pg.keyboard.press("c"); pg.select_option("#tlCropAspect", "free")
            for k, v in (("L", 100), ("T", 50), ("R", 820), ("B", 530)):
                pg.fill(f"#tlCrop{k}", str(v)); pg.dispatch_event(f"#tlCrop{k}", "change")
            assert pg.evaluate(f"{T}.edits.crop") == {"x": 100, "y": 50, "w": 1000, "h": 500}
            pg.keyboard.press("Escape"); assert pg.evaluate(f"{T}.open")  # Esc closes the crop tools first
            s = _wait_disk(sf, lambda s: (s.get("edits") or {}).get("crop") == {"x": 100, "y": 50, "w": 1000, "h": 500})
            pg.keyboard.press("Escape"); assert not pg.evaluate(f"{T}.open")
            # the export source: the session (it is edited), not the raw last take
            assert pg.evaluate("window.KhTimelineEdits.sessionEdits(studio.session) !== null")
            br.close()
    finally:
        srv.shutdown()
    assert errs == [], errs
    # Finish exports exactly what the timeline showed
    res = finish.finish(str(sf), check_picture=False)
    out = Path(res["out"])
    meta = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height", "-of", "json",
                                      str(out)], capture_output=True, text=True, check=True).stdout)
    v = next(x for x in meta["streams"] if x["codec_type"] == "video")
    assert (v["width"], v["height"]) == (1000, 500)
    assert float(meta["format"]["duration"]) == pytest.approx(total_ui, abs=0.08)
