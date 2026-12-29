"""The timeline (and the stage) always show the CURRENT project's video after File → Open project.

Reproduces the report "in the timeline when I play the video it's still showing the first video, not the selected
project": two projects side by side, each with a take of the SAME name (take-001.webm) — A's is red, B's is blue. The
Studio opens A, the project is switched to B, and what the timeline plays must be blue, from a URL that names B.
Also: a stage page that outlives the switch (the desktop app's off-screen recording stage, a /stage window, an OBS
source) reloads B's slides instead of going on rendering A's at B's beat numbers — that stale stage is what put the
first project's visuals into the raw takes.

The browser test needs Playwright + Chromium; ffmpeg is needed for the test videos.
"""
import json
import os
import shutil
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

from khordegir.live import LiveApp, LiveState

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
OTHER = ROOT / "videos" / "who-really-invented-christmas"
_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
needs_deck = pytest.mark.skipif(not (DECK / "video.yaml").is_file() or not (OTHER / "video.yaml").is_file(), reason="decks not present")
needs_ff = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg not installed")
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
needs_browser = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")

RED, BLUE = (255, 0, 0), (0, 0, 255)


def _projects(tmp_path):
    """A and B next to each other (File → Open project lists siblings), each with recordings/take-001.webm + a session."""
    out = []
    for src, name, colour in ((DECK, "proj-a", "red"), (OTHER, "proj-b", "blue")):
        d = tmp_path / name
        shutil.copytree(src, d, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings", "studio-prefs.json"))
        rec = d / "recordings"; rec.mkdir()
        take = rec / "take-001.webm"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={colour}:s=320x180:r=30:d=3",
                        "-f", "lavfi", "-i", "sine=f=330:d=3", "-c:v", "libvpx", "-b:v", "300k", "-c:a", "libopus",
                        "-shortest", str(take)], check=True)
        take.with_name("take-001.beats.json").write_text(json.dumps(
            {"project": str(d.resolve()), "duration": 3, "events": [{"t": 0, "beat": 1}, {"t": 1.5, "beat": 2}]}))
        (rec / "s1.session.json").write_text(json.dumps(
            {"name": "s1", "project": str(d.resolve()), "segments": [{"name": "take-001.webm", "duration": 3, "keep": None}], "flags": []}))
        out.append(d)
    return out


def _serve(app):
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def _post(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}, method="POST")
    return json.loads(_NOPROXY.open(req, timeout=30).read())


def _colour_of(data: bytes, tmp: Path):
    """Average RGB of the middle frame of a video given as bytes."""
    f = tmp / f"probe-{time.time_ns()}.webm"; f.write_bytes(data)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "1", "-i", str(f), "-frames:v", "1", "-s", "8x8", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "pipe:1"], capture_output=True, check=True).stdout
    n = len(raw) // 3
    return tuple(sum(raw[i::3]) // n for i in range(3))


def _near(c, ref, tol=60):
    return all(abs(a - b) <= tol for a, b in zip(c, ref))


def _q(p: Path) -> str:
    return urllib.parse.quote(str(p.resolve()), safe="")


# ------------------------------------------------------------------ server level
def test_live_state_names_the_project():
    s = LiveState(3, "/v/a")
    assert s.snapshot()["project"] == "/v/a" and s.apply("next")["project"] == "/v/a"


@needs_deck
@needs_ff
def test_seekable_follows_the_open_project_and_refuses_a_stale_one(tmp_path):
    a, b = _projects(tmp_path)
    app = LiveApp(a)
    srv, base = _serve(app)
    try:
        st = json.loads(_NOPROXY.open(base + "/live/state").read())
        assert st["project"] == str(a.resolve()) and st["beat"] >= 1 and "snapshot" in st and "recent" in st  # live + restore
        r = _NOPROXY.open(f"{base}/live/seekable?part=take-001.webm&p={_q(a)}&v=1")
        assert r.headers["Cache-Control"] == "no-store"
        assert _near(_colour_of(r.read(), tmp_path), RED)
        tla = json.loads(_NOPROXY.open(f"{base}/live/timeline?part=take-001.webm&p={_q(a)}").read())
        assert _post(base + "/live/open", {"name": "proj-b"})["ok"]
        assert app.recorder.folder == (b / "recordings").resolve() or app.recorder.folder == b.resolve() / "recordings"
        assert app.state.snapshot()["project"] == str(b.resolve())
        # a page still holding A's timeline must NOT be answered with whatever is open now
        with pytest.raises(urllib.error.HTTPError) as e:
            _NOPROXY.open(f"{base}/live/seekable?part=take-001.webm&p={_q(a)}")
        assert e.value.code == 409
        with pytest.raises(urllib.error.HTTPError) as e:
            _NOPROXY.open(f"{base}/live/timeline?part=take-001.webm&p={_q(a)}")
        assert e.value.code == 409
        assert _near(_colour_of(_NOPROXY.open(f"{base}/live/seekable?part=take-001.webm&p={_q(b)}").read(), tmp_path), BLUE)
        tlb = json.loads(_NOPROXY.open(f"{base}/live/timeline?part=take-001.webm&p={_q(b)}").read())
        assert tlb["project"] == str(b.resolve()) and tlb["stamp"] != tla["stamp"]
        # the remuxed copy is keyed by the take's stamp, not its (repeating) name
        seek = app.recorder.seekable("take-001.webm")
        # ... inside recordings/.timeline/<projectId>/ (a shared recording folder never shares caches between projects)
        from khordegir.provenance import project_id
        assert seek.parent == b.resolve() / "recordings" / ".timeline" / project_id(b) and seek.name != "take-001.webm"
    finally:
        srv.shutdown()


@needs_ff
def test_seekable_copy_is_rebuilt_for_a_new_take_with_the_same_name(tmp_path):
    from khordegir.live import Recorder
    r = Recorder(tmp_path / "recordings"); r.folder.mkdir(parents=True)
    take = r.folder / "take-001.webm"
    for colour, ref in (("red", RED), ("blue", BLUE)):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={colour}:s=160x90:r=30:d=2", "-c:v", "libvpx", str(take)], check=True)
        time.sleep(0.02)
        out = r.seekable("take-001.webm")
        assert _near(_colour_of(out.read_bytes(), tmp_path), ref)
    assert len(list(r._cache_dir().glob("take-001.*.webm"))) == 1  # the old copy is gone (recordings/.timeline/<projectId>/)


# ------------------------------------------------------------------ browser: the user's steps
_PIXEL = """async () => {
  const v = document.getElementById('tlVideo');
  for (let k = 0; k < 100 && (v.readyState < 2 || v.seeking); k += 1) await new Promise(r => setTimeout(r, 50));
  const c = document.createElement('canvas'); c.width = 8; c.height = 8;
  const g = c.getContext('2d'); g.drawImage(v, 0, 0, 8, 8);
  const d = g.getImageData(0, 0, 8, 8).data; let r = 0, gr = 0, b = 0;
  for (let i = 0; i < d.length; i += 4) { r += d[i]; gr += d[i + 1]; b += d[i + 2]; }
  const n = d.length / 4; return { rgb: [r / n | 0, gr / n | 0, b / n | 0], src: v.currentSrc };
}"""


def _open_timeline_and_play(pg):
    pg.wait_for_function("window.studio && studio.ready && studio.session && studio.session.segments.length", timeout=30000)
    pg.keyboard.press("t")
    pg.wait_for_function("studio.timeline.open && studio.timeline.parts.length === 1 && studio.timeline.parts[0].peaks.length > 50", timeout=30000)
    pg.keyboard.press("Home"); pg.keyboard.press("Space"); time.sleep(1.0); pg.keyboard.press("Space")
    got = pg.evaluate(_PIXEL)
    pg.keyboard.press("Escape")
    return got


@needs_deck
@needs_ff
@needs_browser
def test_timeline_plays_the_current_projects_video_after_switching(tmp_path):
    a, b = _projects(tmp_path)
    app = LiveApp(a)
    srv, base = _serve(app)
    errs = []
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(args=["--no-proxy-server", "--autoplay-policy=no-user-gesture-required"])
            ctx = br.new_context(viewport={"width": 1500, "height": 900})
            pg = ctx.new_page()
            pg.on("pageerror", lambda e: errs.append(str(e)))
            # the desktop app's off-screen recording stage: a passive /stage page that is never reloaded by the Studio
            stage = ctx.new_page()
            stage.on("pageerror", lambda e: errs.append("stage: " + str(e)))
            stage.goto(base + "/stage?studio=1&mute=1&capture=1")
            stage.wait_for_function("window.liveStage && liveStage.ready", timeout=30000)  # passive page gets the state at once
            assert stage.evaluate("liveStage.project") == str(a.resolve())
            time.sleep(1.0); stage_a_text = stage.inner_text("#stage")

            pg.goto(base + "/studio")
            got = _open_timeline_and_play(pg)
            assert _near(got["rgb"], RED), got
            assert f"p={_q(a)}" in got["src"] and "&v=" in got["src"]

            # File → Open project → proj-b, done the way the menu does it
            pg.evaluate("""async () => { await fetch('/live/open', {method: 'POST', headers: {'Content-Type': 'application/json'},
                         body: JSON.stringify({name: 'proj-b'})}); location.reload(); }""")
            pg.wait_for_function(f"window.studio && studio.ready && studio.api.project() === {json.dumps(str(b.resolve()))}", timeout=30000)
            got = _open_timeline_and_play(pg)
            assert _near(got["rgb"], BLUE), got  # was red: the first project's video
            assert f"p={_q(b)}" in got["src"] and f"p={_q(a)}" not in got["src"]
            assert pg.evaluate("studio.timeline.parts[0].project") == str(b.resolve())

            # the never-reloaded recording stage now shows B's slides (it used to keep rendering A's)
            stage.wait_for_function(f"liveStage.project === {json.dumps(str(b.resolve()))} && liveStage.ready", timeout=20000)
            time.sleep(1.0); assert stage.inner_text("#stage") != stage_a_text  # B's slide, not A's

            # a Studio page left open on A while the server switched (another window / the desktop restart) reloads itself
            assert _post(base + "/live/open", {"name": "proj-a"})["ok"]
            pg.wait_for_function(f"window.studio && studio.ready && studio.api.project() === {json.dumps(str(a.resolve()))}", timeout=30000)
            got = _open_timeline_and_play(pg)
            assert _near(got["rgb"], RED), got
            stage.wait_for_function(f"liveStage.project === {json.dumps(str(a.resolve()))}", timeout=20000)
            br.close()
    finally:
        srv.shutdown()
    assert not errs, errs
