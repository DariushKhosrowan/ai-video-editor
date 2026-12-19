"""Recording crash recovery: chunks are appended idempotently (offset), the take's journal survives a Studio / browser
crash, and an interrupted take is offered as Continue take · Keep as it is · Discard."""
import json
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path

import pytest

from khordegir.live import Recorder
from khordegir.project import PKG_DIR

needs_ff = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg not installed")


def _proj(tmp_path):
    p = tmp_path / "proj"
    (p / "recordings").mkdir(parents=True)
    (p / "video.yaml").write_text("title: Recovery test\nslides: []\n")
    return p


def _webm(path: Path, seconds=3.0):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=f=300:d={seconds}", "-c:a", "libopus", str(path)], check=True)
    return path.read_bytes()


def test_append_is_idempotent_and_detects_gaps(tmp_path):
    p = _proj(tmp_path)
    r = Recorder(p / "recordings", p)
    t = r.start("webm", "take-a", project=str(p))
    assert r.append(t["id"], b"abc", 0) == 3
    assert r.append(t["id"], b"abc", 0) == 3        # a retry of the same chunk: skipped
    assert r.append(t["id"], b"cdef", 2) == 6       # overlapping: only the new tail
    with pytest.raises(ValueError):
        r.append(t["id"], b"zz", 10)                # a gap: refused
    assert (p / "recordings" / "take-a.webm").read_bytes() == b"abcdef"


@needs_ff
def test_studio_crash_mid_take_then_continue_keep_discard(tmp_path):
    p = _proj(tmp_path)
    folder = p / "recordings"
    data = _webm(tmp_path / "src.webm", 3.0)
    r = Recorder(folder, p)
    t = r.start("webm", "take-20261219-193546", project=str(p))
    half = len(data) * 2 // 3
    r.append(t["id"], data[:half], 0)
    r.journal(t["id"], {"version": 2, "partial": True, "duration": 2.0, "events": [{"t": 0, "beat": 1}, {"t": 1.0, "beat": 2}]})
    # the Studio crashes: a new server process (new Recorder) still accepts the page's next chunks …
    r2 = Recorder(folder, p)
    r2.append(t["id"], data[half:], half)
    # … and then the browser tab is closed too: the take is listed as interrupted
    r3 = Recorder(folder, p)
    orph = r3.orphans()
    assert [o["name"] for o in orph] == ["take-20261219-193546.webm"] and orph[0]["lastBeat"] == 2 and orph[0]["beats"] == 2
    res = r3.recover("take-20261219-193546.webm", "continue")
    side = json.loads((folder / "take-20261219-193546.beats.json").read_text())
    assert side["recovered"] and side["events"][-1]["beat"] == 2 and side["project"] == str(p.resolve())
    assert 1.5 < side["duration"] <= 3.1
    sess = res["session"]
    assert sess["segments"][0]["name"] == "take-20261219-193546.webm" and sess["flags"][-1]["beat"] == 2
    assert sess["pickedFlag"] == sess["flags"][-1]["id"]
    assert (folder / f"{sess['name']}.session.json").is_file()
    assert not r3.orphans()  # recovered: no longer listed
    # Finish can read the recovered take
    from khordegir.finish import has_video, beat_segments
    assert beat_segments(side) and has_video(folder / "take-20261219-193546.webm") is False

    t2 = r3.start("webm", "take-b", project=str(p))
    r3.append(t2["id"], data, 0)
    r3.journal(t2["id"], {"events": [{"t": 0, "beat": 1}], "duration": 3})
    assert Recorder(folder, p).recover("take-b.webm", "keep")["lastBeat"] == 1
    assert (folder / "take-b.beats.json").is_file() and not (folder / "take-b.recording.json").exists()
    t3 = r3.start("webm", "take-c", project=str(p))
    r3.append(t3["id"], b"junk", 0)
    Recorder(folder, p).recover("take-c.webm", "discard")
    assert not (folder / "take-c.webm").exists() and not (folder / "take-c.recording.json").exists()


def test_stop_removes_the_journal(tmp_path):
    p = _proj(tmp_path)
    r = Recorder(p / "recordings", p)
    t = r.start("webm", "take-s", project=str(p))
    assert (p / "recordings" / "take-s.recording.json").is_file()
    r.append(t["id"], b"x", 0)
    r.stop(t["id"], {"events": [{"t": 0, "beat": 1}], "duration": 1})
    assert not (p / "recordings" / "take-s.recording.json").exists() and not r.orphans()


try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False


@needs_ff
@pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
def test_continue_take_banner_and_browser_kept_chunks(tmp_path):
    from khordegir.live import LiveApp
    deck = PKG_DIR.parent / "videos" / "english-convey-video1"
    if not (deck / "video.yaml").is_file():
        pytest.skip("deck not present")
    proj = tmp_path / deck.name
    shutil.copytree(deck, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings"))
    app = LiveApp(proj)
    app.recorder.folder.mkdir(parents=True, exist_ok=True)
    data = _webm(tmp_path / "src.webm", 2.0)
    t = app.recorder.start("webm", "take-x", project=str(proj))
    app.recorder.append(t["id"], data, 0)
    app.recorder.journal(t["id"], {"events": [{"t": 0, "beat": 1}, {"t": 0.5, "beat": 3}], "duration": 2})
    app.recorder.open.clear()  # as after a Studio crash
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    errs = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--no-proxy-server"])
        pg = b.new_page(viewport={"width": 1400, "height": 900})
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(base + "/studio")
        pg.wait_for_function("window.studio && window.studio.ready", timeout=30000)
        pg.wait_for_selector("#recRecover button[data-rr=continue]")
        assert "take-x.webm" in pg.inner_text("#recRecover") and "beat 3" in pg.inner_text("#recRecover")
        pg.click("#recRecover button[data-rr=continue]")
        pg.wait_for_function("window.studio.session && window.studio.session.flags.length === 1")
        assert pg.evaluate("window.studio.session.segments[0].name") == "take-x.webm"
        assert (app.recorder.folder / "take-x.beats.json").is_file()
        # chunks the server never got, kept in IndexedDB by a tab that then closed → Save it to the recordings folder
        pg.evaluate("""async (b64) => {
            const bytes = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
            window.studio.recIdb.put("take-y.webm@1", 0, new Blob([bytes.slice(0, 4000)], { type: "audio/webm" }), { events: [{ t: 0, beat: 2 }], duration: 2 });
            window.studio.recIdb.put("take-y.webm@1", 1, new Blob([bytes.slice(4000)], { type: "audio/webm" }), { events: [{ t: 0, beat: 2 }], duration: 2 });
            await new Promise((r) => setTimeout(r, 300));
            await window.studio.checkInterruptedTakes();
        }""", __import__("base64").b64encode(data).decode())
        pg.wait_for_selector("#recRecover button[data-rr=upload]")
        pg.click("#recRecover button[data-rr=upload]")
        pg.wait_for_function("document.querySelector('#recRecover').hidden")
        b.close()
    srv.shutdown()
    rec = app.recorder.folder / "take-y-recovered.webm"
    assert rec.is_file() and (app.recorder.folder / "take-y-recovered.beats.json").is_file()
    assert not errs, errs
