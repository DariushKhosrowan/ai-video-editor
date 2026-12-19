"""Logo watermark (Preferences → Logo / `khordegir finish --logo`): bottom-right, adjustable opacity / size / margin,
burned into the finished MP4 only. The ffmpeg tests measure real pixels of a rendered frame."""
import json
import shutil
import subprocess
import threading
import urllib.request
from pathlib import Path

import pytest

from khordegir import watermark as wm
from khordegir.live import LiveApp

_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
needs_ffmpeg = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg not installed")
needs_deck = pytest.mark.skipif(not (DECK / "video.yaml").is_file(), reason="deck not present")
GREY = 128


def test_bundled_logo_and_defaults():
    assert wm.DEFAULT_LOGO.is_file() and (wm.LOGO_DIR / "english-convey.png").is_file()
    assert wm.DEFAULT_LOGO.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    d = wm.make()
    assert d["file"] == str(wm.DEFAULT_LOGO.resolve())
    assert (d["opacity"], d["size"], d["margin"]) == (0.35, 12.0, 2.5)
    assert wm.make("default", 7, -3, "x") == dict(d, opacity=1.0, size=1.0)  # clamped; junk -> default
    with pytest.raises(FileNotFoundError):
        wm.make("/nope/logo.png")


def test_prefs_toggle_custom_file_and_cli_args(tmp_path):
    assert wm.from_prefs({"logo": False}, tmp_path) is None
    on = wm.from_prefs({}, tmp_path)  # old studio-prefs.json without logo keys -> defaults (on, bundled logo)
    assert on == wm.make()
    (tmp_path / "logo.png").write_bytes(wm.DEFAULT_LOGO.read_bytes())
    own = wm.from_prefs({"logoFile": "logo.png", "logoOpacity": 0.6, "logoSize": 20}, tmp_path)
    assert own["file"] == str((tmp_path / "logo.png").resolve()) and own["opacity"] == 0.6 and own["size"] == 20
    # a path outside the project (or a missing file) falls back to the bundled logo
    assert wm.from_prefs({"logoFile": "../../etc/passwd"}, tmp_path)["file"] == str(wm.DEFAULT_LOGO.resolve())
    assert wm.cli_args(None) == []
    a = wm.cli_args(own)
    assert a[a.index("--logo") + 1] == own["file"] and a[a.index("--logo-opacity") + 1] == "0.6"


def test_overlay_filter_bottom_right():
    f = wm.overlay_filter("[v]", 3, "[vw]", wm.make(opacity=0.4), 1920)
    assert f.startswith("[3:v]format=rgba,scale=230:-1") and "colorchannelmixer=aa=0.400" in f
    assert "[v][wmlogo]overlay=W-w-48:H-h-48" in f and f.endswith("format=yuv420p[vw]")
    assert wm.geometry(wm.make(size=10, margin=5), 1080) == {"w": 108, "m": 54}


# ------------------------------------------------------------------ ffmpeg: real pixels
def _grey_clip(path: Path, dur: float = 2, size: str = "1920x1080") -> Path:
    subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", f"color=c=0x808080:s={size}:r=30:d={dur}", "-f", "lavfi", "-i", f"sine=d={dur}",
                    "-c:v", "libx264", "-qp", "0", "-pix_fmt", "yuv444p", "-c:a", "aac", "-shortest", str(path)], check=True, capture_output=True)
    return path


def _frame(video: Path, at: float = 1.0):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(at), "-i", str(video), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         check=True, capture_output=True).stdout
    w, h = (int(x) for x in subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                                            "-of", "csv=p=0", str(video)], capture_output=True, text=True).stdout.strip().split(","))
    return w, h, lambda x, y: tuple(raw[(y * w + x) * 3:(y * w + x) * 3 + 3])


def _logo_box(px, w, h):
    """Bounding box of the pixels that differ from the grey background."""
    xs, ys = [], []
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            if max(abs(c - GREY) for c in px(x, y)) > 12:
                xs.append(x); ys.append(y)
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def _reddest(px, box):
    x0, y0, x1, y1 = box
    return max((px(x, y)[0] - px(x, y)[1], (x, y)) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1))[1]


@needs_ffmpeg
def test_finish_burns_logo_bottom_right_at_the_chosen_opacity(tmp_path):
    from khordegir.finish import finish
    take = _grey_clip(tmp_path / "take.mp4")
    solid = finish(str(take), out=str(tmp_path / "solid.mp4"), watermark=wm.make(opacity=1.0))
    soft = finish(str(take), out=str(tmp_path / "soft.mp4"), watermark=wm.make(opacity=0.35))
    plain = finish(str(take), out=str(tmp_path / "plain.mp4"))
    w, h, px1 = _frame(Path(solid["out"]))
    assert (w, h) == (1920, 1080)
    box = _logo_box(px1, w, h)
    assert box, "no logo found"
    x0, y0, x1, y1 = box
    assert x0 > w * 0.8 and y0 > h * 0.6, f"logo not in the bottom-right corner: {box}"
    assert w - 48 - 12 <= x1 < w - 48 and h - 48 - 12 <= y1 < h - 48, f"margin wrong: {box}"
    assert 180 <= x1 - x0 <= 232  # ~12 % of 1920 (the PNG keeps a few px of transparent padding)
    x, y = _reddest(px1, box)
    r_full = px1(x, y)[0]
    _, _, px2 = _frame(Path(soft["out"]))
    expect = GREY + 0.35 * (r_full - GREY)
    assert abs(px2(x, y)[0] - expect) < 10, (px1(x, y), px2(x, y), expect)
    _, _, px3 = _frame(Path(plain["out"]))
    assert _logo_box(px3, w, h) is None  # no logo unless asked for


@needs_ffmpeg
def test_finish_session_and_rerender_get_the_logo_once(tmp_path, monkeypatch):
    from khordegir import reel
    from khordegir.finish import finish
    for name, dur in (("s-p1.mp4", 3), ("s-p2.mp4", 2)):
        _grey_clip(tmp_path / name, dur, "640x360")
        (tmp_path / name.replace(".mp4", ".beats.json")).write_text(json.dumps({"duration": dur, "events": [{"t": 0, "beat": 1}, {"t": 1, "beat": 2}]}))
    (tmp_path / "s.session.json").write_text(json.dumps({"name": "s", "segments": [{"name": "s-p1.mp4", "duration": 3, "keep": 2},
                                                                                {"name": "s-p2.mp4", "duration": 2, "keep": None}]}))
    res = finish(str(tmp_path / "s.session.json"), watermark=wm.make(opacity=1.0))
    w, h, px = _frame(Path(res["out"]), 3.0)
    box = _logo_box(px, w, h)
    assert box and box[0] > w * 0.8 and box[1] > h * 0.6

    # crisp re-render: the slides come from the reel renderer (stubbed here with a grey 1280x720 clip)
    def fake_reel(project, start, end, out, durations, crf):
        _grey_clip(Path(out), sum(durations.values()), "1280x720")
    monkeypatch.setattr(reel, "render_reel", fake_reel)
    (tmp_path / "video.yaml").write_text("title: Logo test\nslides: []\n")  # slides are rendered only from a real project
    res = finish(str(tmp_path / "s.session.json"), rerender_slides=True, project=str(tmp_path), watermark=wm.make(opacity=1.0, size=10))
    w, h, px = _frame(Path(res["out"]), 2.0)
    x0, y0, x1, y1 = _logo_box(px, w, h)
    assert (w, h) == (1280, 720) and x0 > w * 0.8 and y1 < h - 32 and 100 <= x1 - x0 <= 130  # 10 % of 1280, margin 2.5 %
    # the intermediate stitched file stays clean (logo burned in exactly once)
    _, _, pxs = _frame(tmp_path / "s.stitched.mp4", 1.0)
    assert _logo_box(pxs, 1920, 1080) is None


# ------------------------------------------------------------------ studio server
@needs_deck
def test_studio_passes_logo_prefs_to_finish_and_serves_uploads(tmp_path):
    proj = tmp_path / DECK.name
    shutil.copytree(DECK, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings"))
    app = LiveApp(proj)
    started = []
    app.jobs.start = lambda args, cwd: started.append(args) or "job"
    # resumable tools run as a job-panel chain (Resume / Retry step / Start over): same command line
    app.jobs.start_chain = lambda steps, cwd, *a, **k: started.append(steps[0]["args"]) or "job"
    (app.recorder.folder).mkdir(parents=True, exist_ok=True)
    (app.recorder.folder / "t.webm").write_bytes(b"x")
    app.run_tool("finish", "t.webm")
    a = started[-1]
    assert a[a.index("--logo") + 1] == str(wm.DEFAULT_LOGO.resolve()) and a[a.index("--logo-opacity") + 1] == "0.35"
    app.run_tool("lint")
    assert "--logo" not in started[-1]

    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        assert _NOPROXY.open(base + "/live/logo", timeout=10).read() == wm.DEFAULT_LOGO.read_bytes()
        png = (wm.LOGO_DIR / "english-convey.png").read_bytes()
        req = urllib.request.Request(base + "/live/logo?name=my%20logo.png", data=png, headers={"Content-Type": "application/octet-stream"}, method="POST")
        r = json.loads(_NOPROXY.open(req, timeout=10).read())
        assert r["ok"] and r["file"] == "logo.png" and (proj / "logo.png").read_bytes() == png
        assert _NOPROXY.open(base + "/live/logo?file=logo.png", timeout=10).read() == png
        bad = urllib.request.Request(base + "/live/logo?name=x.exe", data=b"MZ", method="POST")
        with pytest.raises(urllib.error.HTTPError):
            _NOPROXY.open(bad, timeout=10)
        app.save_prefs({"logo": True, "logoFile": "logo.png", "logoOpacity": 0.5, "logoSize": 15})
        assert _NOPROXY.open(base + "/live/logo", timeout=10).read() == png
        app.run_tool("finish_rerender", "t.webm")
        a = started[-1]
        assert a[a.index("--logo") + 1] == str((proj / "logo.png").resolve()) and a[a.index("--logo-size") + 1] == "15.0"
        app.save_prefs({"logo": False})
        app.run_tool("finish", "t.webm")
        assert "--logo" not in started[-1]
    finally:
        srv.shutdown()
