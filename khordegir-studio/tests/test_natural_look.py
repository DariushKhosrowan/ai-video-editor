"""Natural look (natural_look.py + live_ui/natural-look.js): framing guide on the camera previews (never in the video),
exposure / white-balance lock with 50 / 60 Hz anti-flicker, and gentle room & echo reduction on export audio.

* the pure page helpers (where the picture sits, flicker-free exposure times, the lock constraints) under Node;
* room & echo reduction: off by default, prefs → CLI, the ffmpeg chain on a real clip (room noise down, voice kept,
  picture copied bit for bit), the Finish step before music and branding;
* anti-flicker on Linux webcams with a fake v4l2-ctl; the Studio passing its prefs and the endpoint;
* in headless Chromium: Alt+G shows the guide over a live camera preview (beside it, outside the stage), it hides
  while recording; Record → Lock exposure applies manual exposure to the camera track.
"""
import json
import os
import shutil
import subprocess
import threading
import urllib.request
from pathlib import Path

import pytest

from khordegir import natural_look as nl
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
NLJS = LIVE_UI / "natural-look.js"


def _node(body, payload=None):
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    js = ("const vm=require('vm'),fs=require('fs');const m={exports:{}};vm.runInNewContext(fs.readFileSync(%s,'utf8'),{module:m,globalThis:{}});"
          "const N=m.exports;const IN=JSON.parse(fs.readFileSync(0,'utf8'));%s") % (json.dumps(str(NLJS)), body)
    out = subprocess.run([node, "-e", js], input=json.dumps(payload), capture_output=True, text=True, timeout=60, cwd="/")
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


# ------------------------------------------------------------------ page helpers
def test_page_helpers():
    r = _node("console.log(JSON.stringify([N.DEFAULTS, N.contentRect(400,300,1920,1080,'contain'), N.contentRect(400,300,1920,1080,'cover'),"
              "N.guide(), N.flickerExposure(333,50), N.flickerExposure(333,60), N.flickerExposure(333,'off'), N.flickerExposure(40,50,1,5000),"
              "N.flickerExposure(400,50,1,250), N.TARGETS]))")
    d, contain, cover, g, f50, f60, foff, fmin, fmax, targets = r
    assert d == {"framingGuide": False, "camLock": False, "antiFlicker": "off", "roomClean": False, "roomCleanAmount": "gentle"}
    assert contain["w"] == 400 and contain["h"] == pytest.approx(225) and contain["y"] == pytest.approx(37.5)
    assert cover["h"] == 300 and cover["w"] == pytest.approx(533.333, abs=0.01) and cover["x"] < 0
    assert g["thirdsY"][0] == pytest.approx(1 / 3) and g["thirdsY"][0] < g["eye"] < 0.5 and g["headTop"] == [0.05, 0.12]
    assert f50 == 300 and f60 == pytest.approx(333.33, abs=0.01) and foff == 333
    assert fmin == 100 and fmax == 200  # never shorter than one half-cycle, never over the camera's maximum
    assert "#camPreview" in targets and "#rcVideo" in targets and "#cpTestVideo" in targets
    caps = {"exposureMode": ["continuous", "manual"], "whiteBalanceMode": ["continuous", "manual"], "exposureTime": {"min": 1, "max": 10000},
            "colorTemperature": {"min": 2800, "max": 6500}}
    lock, unlock, none = _node("console.log(JSON.stringify([N.lockConstraints(IN.c,IN.s,true,'50'),N.lockConstraints(IN.c,IN.s,false,'50'),N.lockConstraints({},IN.s,true,'50')]))",
                               {"c": caps, "s": {"exposureTime": 156, "colorTemperature": 4300}})
    assert lock == {"exposureMode": "manual", "exposureTime": 200, "whiteBalanceMode": "manual", "colorTemperature": 4300}
    assert unlock == {"exposureMode": "continuous", "whiteBalanceMode": "continuous"} and none == {}


# ------------------------------------------------------------------ room & echo reduction
def test_room_clean_spec_prefs_and_cli():
    from khordegir.cli import build_parser
    from khordegir.prefs_store import server_defaults
    d = server_defaults()
    assert d["roomClean"] is False and d["framingGuide"] is False and d["camLock"] is False and d["antiFlicker"] == "off"
    assert nl.from_prefs({}) is None and nl.make("off") is None and nl.cli_args(None) == []
    s = nl.from_prefs({"roomClean": True})
    assert s["amount"] == "gentle" and nl.cli_args(s) == ["--room-clean", "gentle"]
    assert nl.from_prefs({"roomClean": True, "roomCleanAmount": "more"})["nr"] > s["nr"]
    assert nl.from_prefs({"roomClean": True, "roomCleanAmount": "bogus"})["amount"] == "gentle"
    with pytest.raises(ValueError):
        nl.make("loud")
    f = nl.audio_filter(s)
    assert "afftdn=nr=6" in f and "tn=1" in f and "agate=mode=downward" in f and "highpass=f=70" in f
    assert build_parser().parse_args(["finish", "t.webm", "--room-clean", "more"]).room_clean == "more"
    assert build_parser().parse_args(["finish", "t.webm"]).room_clean is None


def _rms_db(path: Path, start: float, dur: float) -> float:
    r = subprocess.run(["ffmpeg", "-v", "info", "-ss", str(start), "-t", str(dur), "-i", str(path), "-af", "astats=metadata=0:reset=0",
                        "-f", "null", "-"], capture_output=True, text=True)
    vals = [float(l.split(":")[-1]) for l in r.stderr.splitlines() if "RMS level dB" in l and "inf" not in l]
    return vals[-1]


def _clip(path: Path) -> Path:
    # 2 s room noise only, then 3 s of a voice-like tone over the same noise (a picture with fine detail)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=320x180:r=25:d=5",
                    "-f", "lavfi", "-i", "anoisesrc=c=pink:a=0.02:d=5:r=48000",
                    "-f", "lavfi", "-i", "aevalsrc='if(gt(t,2),0.25*sin(2*PI*190*t)*(0.6+0.4*sin(2*PI*3*t)),0)':s=48000:d=5",
                    "-filter_complex", "[1:a][2:a]amix=inputs=2:normalize=0[a]", "-map", "0:v", "-map", "[a]",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", str(path)], check=True, capture_output=True)
    return path


def _vhash(p: Path) -> str:
    return subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-map", "0:v", "-c", "copy", "-f", "md5", "-"], capture_output=True, text=True, check=True).stdout


@needs_ffmpeg
def test_room_clean_lowers_the_room_and_keeps_the_voice_and_picture(tmp_path):
    src = _clip(tmp_path / "take.mp4")
    logs = []
    r = nl.apply(src, tmp_path / "clean.mp4", nl.make("gentle"), log=logs.append)
    out = Path(r["out"])
    assert r["amount"] == "gentle" and "room & echo: gentle" in logs[0]
    noise_before, noise_after = _rms_db(src, 0.3, 1.5), _rms_db(out, 0.3, 1.5)
    voice_before, voice_after = _rms_db(src, 2.5, 2.3), _rms_db(out, 2.5, 2.3)
    assert noise_after < noise_before - 4, (noise_before, noise_after)        # room tone clearly lower
    assert abs(voice_after - voice_before) < 2.0, (voice_before, voice_after)  # the voice keeps its level
    more = nl.apply(src, tmp_path / "more.mp4", nl.make("more"))
    assert _rms_db(Path(more["out"]), 0.3, 1.5) < noise_after - 1
    assert _vhash(src) == _vhash(out)  # the picture is copied, not re-encoded


@needs_ffmpeg
def test_finish_runs_room_before_music_and_branding(tmp_path):
    from khordegir import branding, finish as fm
    take = _clip(tmp_path / "take.mp4")
    res = fm.finish(str(take), out=str(tmp_path / "fin.mp4"), room=nl.make("gentle"))
    assert res["room"] == "gentle" and (tmp_path / "fin.mp4").is_file()
    assert _rms_db(tmp_path / "fin.mp4", 0.3, 1.5) < _rms_db(take, 0.3, 1.5) - 4
    plain = fm.finish(str(take), out=str(tmp_path / "plain.mp4"))
    assert "room" not in plain
    job = fm.finish_job(take, out=str(tmp_path / "x.mp4"), rerender_slides=False, pdir=None, crf=18, watermark=None, voice=None, log=None,
                        music={"tracks": []}, vf=None, vf_lufs=None, auto_crisp=False, check_picture=False, has_pic=True,
                        branding=branding.make("end", None), room=nl.make("more"))
    job.build(False, {})
    names = list(job.job.steps)
    assert names.index("encode") < names.index("room") < names.index("music") < names.index("branding")
    assert job.job.steps["room"].final == () and job.job.steps["room"].deps == ["encode"]
    assert job.job.steps["music"].deps == ["room"]


# ------------------------------------------------------------------ anti-flicker
def test_power_line_frequency_on_linux_webcams():
    calls = []

    class R:
        def __init__(self, code):
            self.returncode = code

    def fake(args, **kw):
        calls.append(args)
        dev = args[2]
        if "-C" in args:
            return R(0 if dev in ("/dev/video0", "/dev/video2") else 1)
        return R(0)
    r = nl.set_power_line("50", run=fake, devices=["/dev/video0", "/dev/video1", "/dev/video2"])
    assert r["devices"] == ["video0", "video2"]
    assert ["v4l2-ctl", "-d", "/dev/video0", "-c", "power_line_frequency=1"] in calls
    assert not any(c[2] == "/dev/video1" and "-c" in c for c in calls)
    calls.clear()
    assert nl.set_power_line("60Hz", run=fake, devices=["/dev/video0"])["devices"] == ["video0"]
    assert calls[-1][-1] == "power_line_frequency=2"
    calls.clear()
    assert nl.set_power_line("off", run=fake, devices=["/dev/video0"])["devices"] == [] and not calls
    with pytest.raises(ValueError):
        nl.set_power_line("55", run=fake, devices=[])


# ------------------------------------------------------------------ Studio
def _deck(tmp_path):
    deck = ROOT / "videos" / "english-convey-video1"
    if not (deck / "video.yaml").is_file():
        pytest.skip("deck not present")
    proj = tmp_path / deck.name
    shutil.copytree(deck, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings", "*.mp4", "*.mp3"))
    return proj


def test_studio_passes_room_clean_and_serves_antiflicker(tmp_path):
    from khordegir.live import LiveApp
    app = LiveApp(_deck(tmp_path))
    started = []
    app.jobs.start_chain = lambda steps, cwd, *a, **k: started.append(steps[0]["args"]) or "job"
    app.recorder.folder.mkdir(parents=True, exist_ok=True)
    (app.recorder.folder / "t.webm").write_bytes(b"x")
    app.run_tool("finish", "t.webm")
    assert "--room-clean" not in started[-1]
    app.save_prefs({"roomClean": True, "roomCleanAmount": "more"})
    app.run_tool("finish", "t.webm")
    a = started[-1]
    assert a[a.index("--room-clean") + 1] == "more"
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        req = urllib.request.Request(base + "/live/camera/antiflicker", data=json.dumps({"hz": "off"}).encode(), headers={"Content-Type": "application/json"})
        assert json.loads(_NOPROXY.open(req, timeout=10).read())["ok"] is True
        bad = urllib.request.Request(base + "/live/camera/antiflicker", data=json.dumps({"hz": "77"}).encode(), headers={"Content-Type": "application/json"})
        with pytest.raises(urllib.error.HTTPError):
            _NOPROXY.open(bad, timeout=10)
    finally:
        srv.shutdown()


def test_ui_wiring_and_features():
    html = (LIVE_UI / "studio.html").read_text(encoding="utf-8")
    for el in ('id="mFramingGuide"', 'id="mCamLock"', 'id="mAntiFlicker"', 'id="mRoomClean"', 'id="exRoomClean"', 'id="exRoomCleanAmount"',
               "/live_ui/natural-look.js"):
        assert el in html, el
    assert html.index("/live_ui/natural-look.js") < html.index("/live_ui/studio.js")
    feats = {f["id"] for f in json.loads((LIVE_UI / "studio-features.json").read_text(encoding="utf-8"))["features"]}
    assert {"framing_guide", "camera_lock", "room_clean"} <= feats
    md = (ROOT / "STUDIO-FEATURES.md").read_text(encoding="utf-8")
    assert "Framing guide" in md and "Anti-flicker" in md and "room & echo reduction" in md
    pkg = json.loads((ROOT.parent / "package.json").read_text(encoding="utf-8"))
    for s in ("lint", "build"):
        assert "khordegir-studio/khordegir/live_ui/natural-look.js" in pkg["scripts"][s], s
    js = (LIVE_UI / "studio.js").read_text(encoding="utf-8")
    assert 'framingGuide: false, camLock: false, antiFlicker: "off", roomClean: false' in js


@needs_pw
def test_studio_framing_guide_and_camera_lock(tmp_path):
    from khordegir.live import LiveApp
    app = LiveApp(_deck(tmp_path))
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=["--no-proxy-server", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
            pg = b.new_page(viewport={"width": 1400, "height": 900})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(base + "/studio", wait_until="domcontentloaded")
            pg.wait_for_function("() => window.studio && window.studio.ready && !!window.KhNaturalLook", timeout=40000)
            # a live camera preview (the picture-in-picture element) fed by the fake camera
            pg.evaluate("""async () => { const s = await navigator.mediaDevices.getUserMedia({video: {width: 640, height: 360}});
                const v = document.getElementById('camPreview'); v.srcObject = s; v.hidden = false;
                Object.assign(v.style, {left: '20px', top: '20px', width: '320px', height: '180px'}); await v.play(); }""")
            pg.wait_for_function("() => document.getElementById('camPreview').videoWidth > 0", timeout=10000)
            assert pg.evaluate("document.querySelectorAll('.fg-overlay:not([hidden])').length") == 0  # off by default
            pg.keyboard.press("Alt+G")
            pg.wait_for_selector(".fg-overlay[data-for='camPreview']:not([hidden])", timeout=5000)
            assert pg.evaluate("studio.prefs().framingGuide") is True and pg.is_checked("#mFramingGuide")
            box = pg.evaluate("(() => { const o = document.querySelector('.fg-overlay[data-for=camPreview]').getBoundingClientRect(), v = document.getElementById('camPreview').getBoundingClientRect();"
                              " return [o.left - v.left, o.top - v.top, o.width - v.width, o.height - v.height]; })()")
            assert box[:2] == [2, 2] and box[2:] == [-4, -4], box  # on the picture, inside the 2 px border (16:9 in a 16:9 box)
            assert pg.locator(".fg-overlay .fg-eye").count() == 1 and pg.locator(".fg-overlay .fg-head").count() == 1
            # never in the video: not inside the captured stage box, not in the stage frame
            assert pg.evaluate("!document.getElementById('stageBox').querySelector('.fg-overlay')")
            assert pg.evaluate("(() => { const d = document.getElementById('stageFrame').contentDocument; return !d || !d.querySelector('.fg-overlay'); })()")
            # hidden while recording
            pg.evaluate("document.body.classList.add('recording')")
            pg.wait_for_selector(".fg-overlay[data-for='camPreview'][hidden]", state="attached", timeout=3000)
            pg.evaluate("document.body.classList.remove('recording')")
            pg.wait_for_selector(".fg-overlay[data-for='camPreview']:not([hidden])", timeout=3000)
            pg.keyboard.press("Alt+G")
            pg.wait_for_selector(".fg-overlay[data-for='camPreview'][hidden]", state="attached", timeout=3000)
            # Record → Lock exposure: every camera track gets manual exposure when the camera allows it (a fake camera
            # reports no controls: the page says so instead of failing)
            assert pg.evaluate("KhNaturalLook.tracks().length") >= 1
            pg.evaluate("() => { const c = document.getElementById('mCamLock'); c.checked = true; c.dispatchEvent(new Event('change')); }")
            assert pg.evaluate("studio.prefs().camLock") is True
            pg.evaluate("() => { const s = document.getElementById('mAntiFlicker'); s.value = '50'; s.dispatchEvent(new Event('change')); }")  # inside the closed menu
            pg.wait_for_function("() => studio.prefs().antiFlicker === '50'", timeout=3000)
            # with a camera that has the controls the constraints are applied (a stub track stands in for one)
            got = pg.evaluate("""async () => { let applied = null;
                const t = {readyState: 'live', getCapabilities: () => ({exposureMode: ['continuous','manual'], whiteBalanceMode: ['continuous','manual'],
                    exposureTime: {min: 1, max: 5000}, colorTemperature: {min: 2500, max: 7000}}),
                  getSettings: () => ({exposureTime: 166, colorTemperature: 5100}), applyConstraints: async (c) => { applied = c; },
                  addEventListener: () => {}};
                KhNaturalLook.watch({getVideoTracks: () => [t]}); await KhNaturalLook.applyAll(); return applied; }""")
            assert got == {"advanced": [{"exposureMode": "manual", "exposureTime": 200, "whiteBalanceMode": "manual", "colorTemperature": 5100}]}
            # Export → Gentle room & echo reduction, and its Export… twin
            pg.evaluate("() => { const c = document.getElementById('mRoomClean'); c.checked = true; c.dispatchEvent(new Event('change')); }")
            assert pg.evaluate("studio.prefs().roomClean") is True and pg.evaluate("document.getElementById('exRoomClean').checked")
            assert not errs, errs
            b.close()
    finally:
        srv.shutdown()
