"""Best takes (best_take.py): every take of every beat across a flagged session's parts is scored, the best one per
beat is picked and saved next to the session, Export → Finish session stitches the picks, and the user can override a
beat in Studio (kept by a new analysis).

The session here is synthetic but real media: part 1 records beats 1-3 (beat 2 quiet with long pauses, flagged),
part 2 re-records beats 2-3 (beat 2 good; beat 3 clipped and soft); so the picks must be p1/b1, p2/b2, p1/b3.
"""
import json
import os
import shutil
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

import pytest

from khordegir import best_take as bt
from khordegir.project import PKG_DIR

needs_ffmpeg = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg not installed")
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
needs_pw = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
LIVE_UI = PKG_DIR / "live_ui"
ROOT = PKG_DIR.parent

VOICE = "0.22*sin(2*PI*190*t)*(0.55+0.45*sin(2*PI*3.1*t))"
AUDIO = {
    "good": VOICE,
    "pauses": f"if(lt(t,0.8),0.05*sin(2*PI*190*t),if(gt(t,3.4),0.05*sin(2*PI*190*t),0))",   # quiet, a long gap
    "clipped": "1.6*sin(2*PI*190*t)",
}
VIDEO = {"sharp": "", "soft": ",boxblur=12:2"}


def _take(path: Path, dur: float, audio: str, video: str = "sharp", color: str = "") -> Path:
    vf = f"testsrc2=s=640x360:r=30:d={dur}" + VIDEO[video] + (f",drawbox=x=0:y=0:w=60:h=60:color={color}:t=fill" if color else "")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", vf, "-f", "lavfi", "-i", f"aevalsrc='{AUDIO[audio]}':s=48000:d={dur}",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-g", "15", "-c:a", "aac", "-ar", "48000", "-shortest", str(path)],
                   check=True, capture_output=True)
    return path


def _part(folder: Path, name: str, takes) -> Path:
    """takes: [(beat, dur, audio, video, color)] → <name>.mp4 + <name>.beats.json"""
    lst, events, t = [], [], 0.0
    for i, (beat, dur, a, v, c) in enumerate(takes):
        f = _take(folder / f"_{name}_{i}.mp4", dur, a, v, c)
        lst.append(f"file '{f}'")
        events.append({"t": round(t, 3), "beat": beat})
        t += dur
    (folder / f"_{name}.txt").write_text("\n".join(lst))
    out = folder / f"{name}.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(folder / f"_{name}.txt"), "-c", "copy", str(out)],
                   check=True, capture_output=True)
    (folder / f"{name}.beats.json").write_text(json.dumps({"duration": t, "events": events}))
    for f in folder.glob(f"_{name}*"):
        f.unlink()
    return out


@pytest.fixture
def session(tmp_path):
    proj = tmp_path / "proj"
    proj.mkdir()
    (proj / "video.yaml").write_text("title: t\nslides:\n  - say: The city slept under the snow.\n"
                                     "  - say: Nobody knew what the morning would bring to the old harbour.\n"
                                     "  - say: Then the bells began to ring.\n", encoding="utf-8")
    rec = proj / "recordings"
    rec.mkdir()
    _part(rec, "s-p1", [(1, 4.0, "good", "sharp", "red"), (2, 5.0, "pauses", "sharp", "green"), (3, 4.0, "good", "sharp", "blue")])
    _part(rec, "s-p2", [(2, 5.0, "good", "sharp", "yellow"), (3, 4.0, "clipped", "soft", "white")])
    sf = rec / "s.session.json"
    sf.write_text(json.dumps({"name": "s", "segments": [{"name": "s-p1.mp4", "duration": 13.0, "keep": 4.0},
                                                        {"name": "s-p2.mp4", "duration": 9.0, "keep": None}],
                              "flags": [{"id": "f1", "seg": 0, "t": 8.6, "beat": 2, "kind": "flag"}]}))
    return sf


def _ids(picks):
    return {b["beat"]: b["pick"] for b in picks["beats"]}


# ------------------------------------------------------------------ pure scoring
def test_transcript_metrics_restarts_and_fillers():
    s = bt.script_words("Nobody knew what the morning would bring.")
    clean = bt.transcript_metrics(s, bt.script_words("nobody knew what the morning would bring"))
    flub = bt.transcript_metrics(s, bt.script_words("nobody nobody knew um what the the morning uh"))
    assert clean["coverage"] == 1.0 and clean["restarts"] == 0 and clean["fillers"] == 0
    assert flub["restarts"] == 2 and flub["fillers"] == 2 and flub["coverage"] < 0.8
    # a repeat the script itself has is not a restart
    assert bt.transcript_metrics(bt.script_words("far far away"), bt.script_words("far far away"))["restarts"] == 0
    good, _, _ = bt.score_take({"speech_db": -18, "clip": 0, "silence": 0.2, "transcript": clean}, 3.0, True)
    bad, _, why = bt.score_take({"speech_db": -18, "clip": 0, "silence": 0.2, "transcript": flub}, 3.0, True)
    assert good > bad and any("restart" in w for w in why)


def test_score_take_parts():
    base = {"speech_db": -18.0, "clip": 0.0, "silence": 0.25, "long_pauses": 0, "voiced_sec": 3.0, "false_starts": 0}
    s0, sub, why = bt.score_take(base, 3.0, True)
    assert s0 > 90 and not why
    assert bt.score_take(dict(base, clip=0.01), 3.0, True)[0] < s0 - 10
    s, _, why = bt.score_take(dict(base, speech_db=-36), 3.0, True)
    assert s < s0 and any("quiet" in w for w in why)
    s, _, why = bt.score_take(dict(base, voiced_sec=1.0), 3.0, True)
    assert s < s0 and any("cut short" in w for w in why)
    s, _, why = bt.score_take(dict(base, flagged=True), 3.0, True)
    assert s == pytest.approx(s0 * bt.FLAG_FACTOR, abs=0.2) and why[0] == "you flagged this take"
    s, _, why = bt.score_take(dict(base, face=0.0, sharp_rel=0.3), 3.0, True)
    assert s < s0 and "face not in frame" in why and "softer picture" in why
    # a visual beat (no line to say) is scored without the script part
    _, sub, _ = bt.score_take(base, None, False)
    assert "script" not in sub


def test_audio_metrics_on_samples():
    import numpy as np
    t = np.arange(int(bt.SR * 6)) / bt.SR
    voice = (0.2 * np.sin(2 * np.pi * 190 * t)).astype("float32")
    gap = voice.copy()
    gap[int(bt.SR * 1.5):int(bt.SR * 4.0)] = 0
    m1, m2 = bt.audio_metrics(voice, -90), bt.audio_metrics(gap, -90)
    assert m1["long_pauses"] == 0 and m2["long_pauses"] == 1 and m2["silence"] > m1["silence"]
    assert -18 < m1["speech_db"] < -15
    clip = np.clip(voice * 8, -1, 1)
    assert bt.audio_metrics(clip, -90)["clip"] > 0.1


# ------------------------------------------------------------------ a real session
@needs_ffmpeg
def test_analyze_picks_the_best_take_per_beat(session):
    picks = bt.analyze(session, faces=lambda rgb: None)
    assert bt.picks_path(session).is_file() and picks["use"] is True and picks["session"] == "s.session.json"
    beats = {b["beat"]: b for b in picks["beats"]}
    assert [len(beats[b]["takes"]) for b in (1, 2, 3)] == [1, 2, 2]
    assert _ids(picks) == {1: "s-p1.mp4@0.000", 2: "s-p2.mp4@0.000", 3: "s-p1.mp4@9.000"}
    t_flag = next(t for t in beats[2]["takes"] if t["part"] == "s-p1.mp4")
    assert t_flag["flagged"] and "you flagged this take" in t_flag["reasons"] and any("pause" in r for r in t_flag["reasons"])
    t_clip = next(t for t in beats[3]["takes"] if t["part"] == "s-p2.mp4")
    assert any("clipping" in r for r in t_clip["reasons"]) and "softer picture" in t_clip["reasons"]
    assert next(t for t in beats[3]["takes"] if t["part"] == "s-p1.mp4")["after_flag"] is True
    assert beats[2]["say"].startswith("Nobody knew")
    assert bt.plan(session) == [{"name": "s-p1.mp4", "start": 0.0, "dur": 4.0, "beat": 1},
                                {"name": "s-p2.mp4", "start": 0.0, "dur": 5.0, "beat": 2},
                                {"name": "s-p1.mp4", "start": 9.0, "dur": 4.0, "beat": 3}]


@needs_ffmpeg
def test_overrides_survive_a_new_analysis_and_stale_picks_are_ignored(session):
    bt.analyze(session, faces=lambda rgb: None)
    p = bt.set_pick(session, 3, "s-p2.mp4@5.000")
    b3 = next(b for b in p["beats"] if b["beat"] == 3)
    assert b3["pick"] == "s-p2.mp4@5.000" and b3["override"] is True
    with pytest.raises(ValueError):
        bt.set_pick(session, 3, "nope@1")
    p = bt.analyze(session, faces=lambda rgb: None)
    assert _ids(p)[3] == "s-p2.mp4@5.000" and next(b for b in p["beats"] if b["beat"] == 3)["override"]
    p = bt.set_pick(session, 3, None)
    assert _ids(p)[3] == "s-p1.mp4@9.000"
    bt.set_use(session, False)
    assert bt.plan(session) is None
    bt.set_use(session, True)
    assert bt.plan(session)
    # a new take in the session since: the picks are out of date and not used
    s = json.loads(session.read_text())
    s["segments"][1]["keep"] = 4.0
    s["segments"].append({"name": "s-p3.mp4", "duration": 4.0, "keep": None})
    session.write_text(json.dumps(s))
    logs = []
    assert bt.is_stale(session) and bt.plan(session, log=logs.append) is None and "out of date" in logs[0]


def _frame_rgb(video: Path, at: float):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(at), "-i", str(video), "-frames:v", "1", "-vf", "scale=640:360",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], check=True, capture_output=True).stdout
    return lambda x, y: tuple(raw[(y * 640 + x) * 3:(y * 640 + x) * 3 + 3])


def _probe_dur(p: Path) -> float:
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                capture_output=True, text=True, check=True).stdout)


@needs_ffmpeg
def test_finish_session_stitches_the_picks(session, tmp_path, monkeypatch):
    from khordegir import perf
    from khordegir.finish import finish
    monkeypatch.setattr(perf, "cpu_args", lambda *a, **k: ["-c:v", "libx264", "-preset", "ultrafast", "-crf", "20"])  # speed only
    flags = finish(str(session), out=str(tmp_path / "flags.mp4"))  # no picks yet: stitched at the flags as before
    assert "best_takes" not in flags and abs(_probe_dur(tmp_path / "flags.mp4") - 13.0) < 0.3
    bt.analyze(session, faces=lambda rgb: None)
    res = finish(str(session), out=str(tmp_path / "best.mp4"))
    assert res["best_takes"] == 3
    out = tmp_path / "best.mp4"
    assert abs(_probe_dur(out) - 13.0) < 0.3
    # the corner colour tells which take is on screen: p1 beat 1 (red), p2 beat 2 (yellow), p1 beat 3 (blue)
    for at, want in ((2.0, (255, 0, 0)), (6.5, (255, 255, 0)), (11.0, (0, 0, 255))):
        px = _frame_rgb(out, at)(20, 20)
        assert all(abs(a - b) < 70 for a, b in zip(px, want)), (at, px, want)
    side = json.loads(out.with_name(out.stem + ".beats.json").read_text())
    assert [(e["t"], e["beat"]) for e in side["events"]] == [(0.0, 1), (4.0, 2), (9.0, 3)]
    assert side["bestTakes"] is True and side["duration"] == pytest.approx(13.0, abs=0.01)
    # --no-picks: at the flags again
    nop = finish(str(session), out=str(tmp_path / "nop.mp4"), picks=None)
    assert "best_takes" not in nop
    px = _frame_rgb(tmp_path / "nop.mp4", 6.5)(20, 20)
    assert all(abs(a - b) < 70 for a, b in zip(px, (255, 255, 0)))  # the flag plan: p1 up to 4 s, then all of p2 (beat 2 yellow)
    px = _frame_rgb(tmp_path / "nop.mp4", 11.0)(20, 20)
    assert px[0] > 180 and px[1] > 180 and px[2] > 180  # … whose beat 3 is the clipped white take


@needs_ffmpeg
def test_cli_best_take(session, capsys):
    from khordegir.cli import main
    assert main(["best-take", str(session)]) == 0
    out = capsys.readouterr().out
    assert "beat   2 take 2" in out and "used by Finish session" in out
    assert main(["best-take", str(session), "--pick", "3=2", "--off"]) == 0
    p = bt.load(session)
    assert _ids(p)[3] == "s-p2.mp4@5.000" and p["use"] is False
    capsys.readouterr()
    assert main(["best-take", str(session), "--auto", "3", "--on", "--json"]) == 0
    d = json.loads(capsys.readouterr().out)
    assert _ids(d)[3] == "s-p1.mp4@9.000" and d["use"] is True
    from khordegir.cli import build_parser
    assert build_parser().parse_args(["finish", "x.session.json", "--no-picks"]).no_picks is True


# ------------------------------------------------------------------ Studio
def _app(session):
    from khordegir.live import LiveApp
    proj = session.parent.parent
    app = LiveApp(proj)
    app.recorder.folder = session.parent
    return app


@needs_ffmpeg
def test_studio_endpoints(session):
    app = _app(session)
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"

    def post(body):
        req = urllib.request.Request(base + "/live/besttake", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        try:
            return json.loads(_NOPROXY.open(req, timeout=60).read())
        except urllib.error.HTTPError as e:
            return json.loads(e.read())
    try:
        d = json.loads(_NOPROXY.open(base + "/live/besttake?session=s.session.json", timeout=10).read())
        assert d["picks"] is None and d["stale"] is False
        r = post({"session": "s.session.json", "action": "analyze"})
        assert r["ok"] and r["job"]
        end = time.time() + 90
        while app.jobs.get(r["job"])["status"] == "running":
            assert time.time() < end
            time.sleep(0.2)
        assert app.jobs.get(r["job"])["status"] == "done", app.jobs.get(r["job"])["output"]
        d = json.loads(_NOPROXY.open(base + "/live/besttake?session=s.session.json", timeout=10).read())
        assert _ids(d["picks"]) == {1: "s-p1.mp4@0.000", 2: "s-p2.mp4@0.000", 3: "s-p1.mp4@9.000"}
        r = post({"session": "s.session.json", "action": "pick", "beat": 3, "take": "s-p2.mp4@5.000"})
        assert r["ok"] and _ids(r["picks"])[3] == "s-p2.mp4@5.000"
        r = post({"session": "s.session.json", "action": "use", "use": False})
        assert r["ok"] and r["picks"]["use"] is False
        r = post({"session": "../../etc/passwd", "action": "use", "use": True})
        assert not r["ok"]
        r = post({"session": "s.session.json", "action": "pick", "beat": 9, "take": "x"})
        assert not r["ok"]
    finally:
        srv.shutdown()


def test_ui_wiring_and_features():
    html = (LIVE_UI / "studio.html").read_text(encoding="utf-8")
    assert 'data-act="bestTakes"' in html and "/live_ui/best-take-ui.js" in html
    assert html.index("/live_ui/best-take-ui.js") < html.index("/live_ui/studio.js")
    feats = {f["id"]: f for f in json.loads((LIVE_UI / "studio-features.json").read_text(encoding="utf-8"))["features"]}
    assert "best_takes" in feats
    assert "Best takes" in (ROOT / "STUDIO-FEATURES.md").read_text(encoding="utf-8")
    pkg = json.loads((ROOT.parent / "package.json").read_text(encoding="utf-8"))
    for s in ("lint", "build"):
        assert "khordegir-studio/khordegir/live_ui/best-take-ui.js" in pkg["scripts"][s], s
    node = shutil.which("node")
    if node:
        js = ("const vm=require('vm'),fs=require('fs');const m={exports:{}};vm.runInNewContext(fs.readFileSync(%s,'utf8'),{module:m,globalThis:{}});const B=m.exports;console.log(JSON.stringify([B.scoreClass(90),B.scoreClass(60),B.scoreClass(20),B.fmtTime(65.4)]))"
              % json.dumps(str(LIVE_UI / "best-take-ui.js")))
        out = subprocess.run([node, "-e", js], capture_output=True, text=True, timeout=30, cwd="/")
        assert out.returncode == 0, out.stderr
        assert json.loads(out.stdout) == ["good", "ok", "bad", "1:05.4"]


@needs_pw
@needs_ffmpeg
def test_studio_best_takes_dialog(session):
    bt.analyze(session, faces=lambda rgb: None)
    app = _app(session)
    app.recorder.last_session = lambda: json.loads(session.read_text())
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=["--no-proxy-server"])
            pg = b.new_page(viewport={"width": 1400, "height": 900})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(base + "/studio", wait_until="domcontentloaded")
            pg.wait_for_function("() => window.studio && window.studio.ready && !!window.KhBestTake", timeout=40000)
            pg.evaluate("KhBestTake.open('s.session.json')")
            pg.wait_for_selector("#dlgBestTake[open] .bt-beat", timeout=10000)
            assert pg.locator("#dlgBestTake .bt-beat").count() == 3
            assert pg.is_checked("#dlgBestTake input[name='bt-3'][value='s-p1.mp4@9.000']")
            assert "flagged" in pg.inner_text("#dlgBestTake .bt-beat[data-beat='2']")
            pg.check("#dlgBestTake input[name='bt-3'][value='s-p2.mp4@5.000']")
            pg.wait_for_function("() => document.querySelector(\"#dlgBestTake .bt-beat[data-beat='3']\").classList.contains('override')", timeout=10000)
            assert _ids(bt.load(session))[3] == "s-p2.mp4@5.000"
            pg.click("#dlgBestTake .bt-beat[data-beat='3'] .bt-auto")
            pg.wait_for_function("() => !document.querySelector(\"#dlgBestTake .bt-beat[data-beat='3']\").classList.contains('override')", timeout=10000)
            assert _ids(bt.load(session))[3] == "s-p1.mp4@9.000"
            pg.uncheck("#btUse")
            pg.wait_for_timeout(500)
            assert bt.load(session)["use"] is False
            assert not errs, errs
            b.close()
    finally:
        srv.shutdown()
