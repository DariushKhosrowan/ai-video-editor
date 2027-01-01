"""Channel branding (branding.py): a crest intro, a lower-third and an end screen on the finished MP4.

* off by default (Studio prefs, server defaults, Finish without ``branding``); raw takes are never touched;
* every name comes from config: channel.yaml ``name`` / ``handle`` (a renamed channel shows its new name), a video's
  ``branding:`` block in video.yaml overrides it; English cards left-to-right, Persian cards right-to-left in Vazirmatn;
* the cards (headless Chromium) and the ffmpeg graph: intro + body + end screen at the body's own size and frame rate;
  the lower-third sits bottom-left (bottom-right in Persian) on the body only;
* Finish → MP4: the "branding" step is the very last picture step, also after music, and its result is reported;
* ``khordegir finish --brand …`` flags, the Studio passing its prefs to Finish, /live/branding and
  /live/branding/preview, and one real Finish run through the Studio's job system;
* the Studio controls (Export → Channel branding…, the Export dialog section) in headless Chromium.
"""
import json
import os
import shutil
import subprocess
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from khordegir import branding
from khordegir.project import PKG_DIR

try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
needs_pw = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
needs_ffmpeg = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg not installed")
_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
LIVE_UI = PKG_DIR / "live_ui"
ROOT = PKG_DIR.parent


def _channel(root: Path, name="Test Channel", handle="@TestChannel", host="Sam"):
    (root / "channel.yaml").write_text(f"name: {name}\nhandle: '{handle}'\nauthenticity:\n  host:\n    name: {host}\n", encoding="utf-8")


def _project(root: Path, lang="en", extra="") -> Path:
    p = root / "videos" / f"p-{lang}"
    p.mkdir(parents=True, exist_ok=True)
    say = "سلام دوستان" if lang == "fa" else "Hello friends"
    (p / "video.yaml").write_text(f"title: t\nlanguage: {lang}\n{extra}slides:\n  - say: {say}\n", encoding="utf-8")
    return p


def _clip(path: Path, dur=3.0, size="1280x720", rate=30, audio=True, color="0x808080") -> Path:
    args = ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c={color}:s={size}:r={rate}:d={dur}"]
    if audio:
        args += ["-f", "lavfi", "-i", f"sine=f=440:d={dur}", "-c:a", "aac", "-shortest"]
    subprocess.run(args + ["-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)], check=True, capture_output=True)
    return path


def _probe(p: Path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height,r_frame_rate",
                        "-of", "json", str(p)], capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    return {"dur": float(d["format"]["duration"]), "w": v["width"], "h": v["height"], "fps": v["r_frame_rate"],
            "audio": any(s["codec_type"] == "audio" for s in d["streams"])}


def _frame(video: Path, at: float):
    info = _probe(video)
    w, h = info["w"], info["h"]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{at}", "-i", str(video), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         check=True, capture_output=True).stdout
    return w, h, lambda x, y: tuple(raw[(y * w + x) * 3:(y * w + x) * 3 + 3])


def _mean(px, box):
    x0, y0, x1, y1 = box
    pts = [px(x, y) for y in range(y0, y1, 4) for x in range(x0, x1, 4)]
    return tuple(sum(p[i] for p in pts) / len(pts) for i in range(3))


# ------------------------------------------------------------------ defaults and config
def test_off_by_default_everywhere():
    from khordegir.prefs_store import server_defaults
    assert all(branding.DEFAULTS[k] is False for k in ("brandIntro", "brandLower", "brandEnd"))
    d = server_defaults()
    assert d["brandIntro"] is False and d["brandLower"] is False and d["brandEnd"] is False
    assert branding.from_prefs({}, None) is None and branding.make("off") is None and branding.make("") is None
    assert branding.cli_args(None) == [] and branding.describe(None) == {"on": False}
    js = (LIVE_UI / "studio.js").read_text(encoding="utf-8")
    assert "brandIntro: false, brandLower: false, brandEnd: false" in js
    import inspect
    from khordegir.finish import finish
    assert inspect.signature(finish).parameters["branding"].default is None


def test_names_come_from_channel_yaml_and_video_yaml(tmp_path):
    _channel(tmp_path)
    p = _project(tmp_path)
    s = branding.make("intro,lower,end", p)
    assert (s["name"], s["handle"], s["lower_name"]) == ("Test Channel", "@TestChannel", "Sam")
    assert s["lower_title"] == "Host · Test Channel" and s["lang"] == "en" and not s["rtl"]
    # a rename is one line in channel.yaml
    _channel(tmp_path, name="Renamed Show", handle="@Renamed")
    s = branding.make("intro", p)
    assert (s["name"], s["handle"]) == ("Renamed Show", "@Renamed") and s["parts"] == ["intro"]
    # a video's own branding: block wins
    p2 = _project(tmp_path, "en", "branding:\n  handle: '@Other'\n  lower_third: {name: Guest, title: Historian}\n  next: Part two\n")
    s = branding.make("lower,end", p2)
    assert (s["name"], s["handle"], s["lower_name"], s["lower_title"], s["next"]) == ("Renamed Show", "@Other", "Guest", "Historian", "Part two")
    # Persian follows the video's language
    s = branding.make("end", _project(tmp_path, "fa"))
    assert s["lang"] == "fa" and s["rtl"] and s["lower_title"] == "میزبان · Renamed Show"
    # branding.py itself never hard-codes the channel's name in what it draws
    src = (PKG_DIR / "branding.py").read_text(encoding="utf-8")
    code = src[src.index('TEXT = {'):]
    assert "Mazda" not in code


def test_make_clamps_times_and_orders_parts(tmp_path):
    s = branding.make(["end", "intro", "bogus"], None, intro_sec=9, end_sec=1, lower_at=-4, lower_sec=99)
    assert s["parts"] == ["intro", "end"]
    assert (s["intro_sec"], s["end_sec"], s["lower_at"], s["lower_sec"]) == (4.0, 5.0, 0.0, 20.0)
    s = branding.make("intro+lower", None, intro_sec="x")
    assert s["parts"] == ["intro", "lower"] and s["intro_sec"] == 2.5
    assert Path(s["crest"]) == branding.CREST.resolve()
    s = branding.make("end", None, crest=str(tmp_path / "missing.png"))
    assert Path(s["crest"]) == branding.CREST.resolve()  # a missing crest file falls back to the bundled one


def test_prefs_cli_args_and_cli_flags(tmp_path):
    from khordegir.cli import build_parser
    s = branding.from_prefs({"brandIntro": True, "brandEnd": True, "brandEndSec": 12, "brandIntroSec": 3}, None)
    assert s["parts"] == ["intro", "end"]
    a = branding.cli_args(s)
    assert a[:2] == ["--brand", "intro,end"] and a[a.index("--brand-end-sec") + 1] == "12" and "--brand-crest" not in a
    ns = build_parser().parse_args(["finish", "take.webm", *a])
    assert ns.brand == "intro,end" and ns.brand_end_sec == 12 and ns.brand_intro_sec == 3
    ns = build_parser().parse_args(["finish", "take.webm"])
    assert ns.brand is None  # off unless asked for
    # a custom crest file (Preferences → Logo) is passed on
    (tmp_path / "logo.png").write_bytes(branding.CREST.read_bytes())
    s = branding.from_prefs({"brandIntro": True, "logoFile": "logo.png"}, tmp_path)
    assert branding.cli_args(s)[-2:] == ["--brand-crest", str((tmp_path / "logo.png").resolve())]
    # the step cache key follows the crest's content, not its path
    o = branding.options(s)
    assert "crest" in o and not str(o["crest"]).endswith(".png")


# ------------------------------------------------------------------ cards
def test_card_html_english_and_persian(tmp_path):
    _channel(tmp_path, name="A <b>&amp; B", handle="@ab")
    en = branding.make("intro,lower,end", _project(tmp_path, "en", "branding:\n  next: Next <i>one</i>\n"))
    for k in ("title", "lower", "end"):
        h = branding.card_html(k, en)
        assert "dir='ltr'" in h and "A &lt;b&gt;&amp;amp; B" in h and "<b>&" not in h  # names are escaped
    assert "Thanks for watching" in branding.card_html("end", en) and "Subscribe" in branding.card_html("end", en)
    assert "Next &lt;i&gt;one&lt;/i&gt;" in branding.card_html("end", en)
    assert "left:96px" in branding.card_html("lower", en)
    fa = branding.make("intro,lower,end", _project(tmp_path, "fa"))
    h = branding.card_html("end", fa)
    assert "dir='rtl'" in h and "lang='fa'" in h and "Vazirmatn" in h and "مشترک شوید" in h and "ممنون که تماشا کردید" in h
    assert "right:96px" in branding.card_html("lower", fa)
    assert branding.end_crest_box(fa)["x"] > branding.W / 2 > branding.end_crest_box(en)["x"]
    with pytest.raises(ValueError):
        branding.card_html("nope", en)


def test_graph_lengths_and_geometry():
    s = branding.make("intro,lower,end", None, intro_sec=2, end_sec=6)
    cards = {k: Path(f"/x/{k}.png") for k in ("title", "lower", "end")}
    g = branding.build_graph(s, cards, 30.0, True, {"w": 1280, "h": 720, "fps": 25})
    assert g["total"] == 38.0 and g["size"] == [1280, 720] and g["fps"] == 25
    assert "concat=n=3:v=1:a=1" in g["graph"] and "[0:a:0]" in g["graph"] and "scale=1280:720" in g["graph"]
    assert len(g["inputs"]) == 5  # lower card, intro crest, title card, end card, end crest
    g = branding.build_graph(branding.make("end", None), {}, 10.0, False)
    assert g["total"] == 20.0 and "concat=n=2" in g["graph"] and "[0:a:0]" not in g["graph"] and "anullsrc" in g["graph"]
    # the lower-third without its card is skipped (no browser) — the body stays as it is
    g = branding.build_graph(branding.make("lower", None), {}, 10.0, True)
    assert "[bodyl]" not in g["graph"] and g["total"] == 10.0


@needs_pw
@needs_ffmpeg
@pytest.mark.parametrize("lang", ["en", "fa"])
def test_apply_draws_intro_lower_third_and_end_screen(tmp_path, lang):
    _channel(tmp_path)
    s = branding.make("intro,lower,end", _project(tmp_path, lang), intro_sec=2, end_sec=5, lower_at=0.5, lower_sec=2.5)
    src = _clip(tmp_path / "body.mp4", 4.0)
    logs = []
    r = branding.apply(src, tmp_path / "out.mp4", s, log=logs.append)
    assert r["cards"] == ["end", "lower", "title"] and r["parts"] == ["intro", "lower", "end"] and r["lang"] == lang
    info = _probe(tmp_path / "out.mp4")
    assert (info["w"], info["h"]) == (1280, 720) and info["audio"]  # the body's own size, not rescaled
    assert abs(info["dur"] - 11.0) < 0.3, info
    assert any("branding:" in m for m in logs)
    w, h, px = _frame(tmp_path / "out.mp4", 1.0)  # intro: dark background, gold crest in the middle
    assert max(_mean(px, (0, 0, 200, 150))) < 30
    cr = _mean(px, (w // 2 - 60, h // 2 - 150, w // 2 + 60, h // 2 - 50))
    assert cr[0] > 60 and cr[0] > cr[2] + 15, cr  # gold: red over blue
    w, h, px = _frame(tmp_path / "out.mp4", 2.0 + 1.6)  # body with the lower-third on
    side = (40, int(h * 0.80), 300, int(h * 0.88)) if lang == "en" else (w - 300, int(h * 0.80), w - 40, int(h * 0.88))
    other = (w - 300, int(h * 0.80), w - 40, int(h * 0.88)) if lang == "en" else (40, int(h * 0.80), 300, int(h * 0.88))
    assert max(_mean(px, side)) < 90, _mean(px, side)        # the dark card on the grey body
    assert abs(_mean(px, other)[0] - 128) < 12                 # the other corner is the untouched body
    assert abs(_mean(px, (w // 2 - 50, 40, w // 2 + 50, 120))[1] - 128) < 12  # top of the body untouched
    w, h, px = _frame(tmp_path / "out.mp4", 2.0 + 4.0 + 3.0)  # end screen: Subscribe (red) under the crest
    sub = next(((x, y) for y in range(int(h * 0.55), int(h * 0.85), 3) for x in range(0, w, 3)
                if px(x, y)[0] > 150 and px(x, y)[1] < 80 and px(x, y)[2] < 80), None)
    assert sub, "no Subscribe button on the end screen"
    assert (sub[0] < w / 2) == (lang == "en")  # crest + Subscribe on the left in English, on the right in Persian


@needs_ffmpeg
def test_apply_without_audio_and_without_a_browser(tmp_path, monkeypatch):
    monkeypatch.setattr(branding, "render_cards", lambda spec, d, say=None: {})
    s = branding.make("intro,lower,end", None, intro_sec=1.5, end_sec=5)
    src = _clip(tmp_path / "silent.mp4", 2.0, "640x360", 25, audio=False)
    r = branding.apply(src, tmp_path / "o.mp4", s)
    info = _probe(tmp_path / "o.mp4")
    assert r["cards"] == [] and info["audio"] and (info["w"], info["h"]) == (640, 360) and info["fps"] == "25/1"
    assert abs(info["dur"] - 8.5) < 0.3


# ------------------------------------------------------------------ Finish
@needs_ffmpeg
def test_finish_adds_branding_as_the_last_step(tmp_path, monkeypatch):
    from khordegir import finish as fm
    from khordegir import watermark as wm
    monkeypatch.setattr(branding, "render_cards", lambda spec, d, say=None: {})  # crest only: no browser needed here
    take = _clip(tmp_path / "take.mp4", 2.0, "1920x1080")
    spec = branding.make("intro,end", None, intro_sec=1.5, end_sec=5)
    res = fm.finish(str(take), out=str(tmp_path / "fin.mp4"), branding=spec, watermark=wm.make(opacity=1.0))
    assert res["branding"]["parts"] == ["intro", "end"] and "out" not in res["branding"]
    info = _probe(tmp_path / "fin.mp4")
    assert abs(info["dur"] - 8.5) < 0.3 and info["audio"]
    plain = fm.finish(str(take), out=str(tmp_path / "plain.mp4"))
    assert "branding" not in plain and abs(_probe(tmp_path / "plain.mp4")["dur"] - 2.0) < 0.2
    # the step order: … encode → branding → provenance; the body goes to the job folder, the branded file is the MP4
    job = fm.finish_job(take, out=str(tmp_path / "fin2.mp4"), rerender_slides=False, pdir=None, crf=18, watermark=None,
                        voice=None, log=None, music={"tracks": []}, vf=None, vf_lufs=None, auto_crisp=False,
                        check_picture=False, has_pic=True, branding=spec)
    job.build(False, {})
    names = list(job.job.steps)
    assert names.index("branding") > names.index("encode") and names[-1] == "provenance"
    if "music" in names:
        assert names.index("branding") > names.index("music")
    assert job.job.steps["branding"].final == ("out",) and job.job.steps["encode"].final == ()


@needs_ffmpeg
def test_finish_music_then_branding(tmp_path, monkeypatch):
    """Music and branding together: the music step mixes into the job folder, branding writes the finished MP4 (the
    intro / end screen are silent, the music stays under the body only)."""
    from khordegir import finish as fm
    from khordegir import music
    monkeypatch.setattr(branding, "render_cards", lambda spec, d, say=None: {})
    take = _clip(tmp_path / "take.mp4", 3.0, "640x360")
    bed = tmp_path / "bed.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=f=220:d=10", str(bed)], check=True)
    mus = music.make(str(bed), level=-20, duck=0, auto=False)
    res = fm.finish(str(take), out=str(tmp_path / "fin.mp4"), music=mus, branding=branding.make("intro,end", None, intro_sec=2, end_sec=5))
    assert res["branding"]["parts"] == ["intro", "end"] and res.get("music")
    info = _probe(tmp_path / "fin.mp4")
    assert abs(info["dur"] - 10.0) < 0.3 and info["audio"], info
    assert not (tmp_path / "fin.mp4").with_name("music.mp4").exists()  # no stray intermediate next to the MP4
    # resume: a second run with the same options keeps every finished step
    res2 = fm.finish(str(take), out=str(tmp_path / "fin.mp4"), music=mus, branding=branding.make("intro,end", None, intro_sec=2, end_sec=5))
    assert res2["branding"]["parts"] == ["intro", "end"]


# ------------------------------------------------------------------ Studio server
def _deck_copy(tmp_path):
    deck = ROOT / "videos" / "english-convey-video1"
    if not (deck / "video.yaml").is_file():
        pytest.skip("deck not present")
    _channel(tmp_path, name="Config Name", handle="@ConfigHandle")
    proj = tmp_path / "videos" / deck.name
    shutil.copytree(deck, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings", "*.mp4", "*.mp3"))
    return proj


def test_studio_passes_branding_prefs_to_finish(tmp_path):
    from khordegir.live import LiveApp
    app = LiveApp(_deck_copy(tmp_path))
    started = []
    app.jobs.start = lambda args, cwd: started.append(args) or "job"
    app.jobs.start_chain = lambda steps, cwd, *a, **k: started.append(steps[0]["args"]) or "job"
    app.recorder.folder.mkdir(parents=True, exist_ok=True)
    (app.recorder.folder / "t.webm").write_bytes(b"x")
    app.run_tool("finish", "t.webm")
    assert "--brand" not in started[-1]  # off by default
    app.save_prefs({"brandIntro": True, "brandEnd": True, "brandEndSec": 8})
    app.run_tool("finish", "t.webm")
    a = started[-1]
    assert a[a.index("--brand") + 1] == "intro,end" and a[a.index("--brand-end-sec") + 1] == "8"
    app.run_tool("lint")
    assert "--brand" not in started[-1]
    app.save_prefs({"brandIntro": False, "brandEnd": False})
    app.run_tool("finish", "t.webm")
    assert "--brand" not in started[-1]


def test_live_branding_endpoints(tmp_path):
    from khordegir.live import LiveApp
    app = LiveApp(_deck_copy(tmp_path))
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        d = json.loads(_NOPROXY.open(base + "/live/branding", timeout=10).read())
        assert d["name"] == "Config Name" and d["handle"] == "@ConfigHandle" and d["on"] is False
        assert d["parts"] == ["intro", "lower", "end"] and d["rtl"] is False
        app.save_prefs({"brandLower": True})
        assert json.loads(_NOPROXY.open(base + "/live/branding", timeout=10).read())["on"] is True
        with pytest.raises(urllib.error.HTTPError) as e:
            _NOPROXY.open(base + "/live/branding/preview?card=bogus", timeout=10)
        assert e.value.code == 400
        if _HAVE_PW:
            png = _NOPROXY.open(base + "/live/branding/preview?card=end", timeout=60).read()
            assert png[:8] == b"\x89PNG\r\n\x1a\n" and len(png) > 10000
    finally:
        srv.shutdown()


@needs_ffmpeg
def test_finish_through_the_job_system(tmp_path, monkeypatch):
    """One real Finish → MP4 run as a Studio job chain (the same `python -m khordegir finish …` the Export menu starts)."""
    from khordegir.live import Jobs
    take = _clip(tmp_path / "tiny.mp4", 1.5, "640x360")
    out = tmp_path / "tiny-final.mp4"
    args = ["finish", str(take), "-o", str(out), *branding.cli_args(branding.make("intro,lower,end", None, intro_sec=1.5, end_sec=5, lower_at=0.2, lower_sec=2))]
    j = Jobs()
    jid = j.start_chain([{"label": "Finish → MP4", "args": args, "required": True}], PKG_DIR.parent,
                        {"export": {"out": str(out), "outName": out.name, "recording": take.name}}, title="Finish → MP4")
    end = time.time() + 240
    while j.get(jid)["status"] == "running":
        assert time.time() < end, j.get(jid)["output"][-2000:]
        time.sleep(0.2)
    job = j.get(jid)
    assert job["status"] == "done", job["output"][-3000:]
    info = _probe(out)
    assert abs(info["dur"] - 8.0) < 0.4 and info["audio"], info
    assert "branding:" in job["output"]


# ------------------------------------------------------------------ Studio page
def test_ui_wiring_features_and_build_lists():
    html = (LIVE_UI / "studio.html").read_text(encoding="utf-8")
    for el in ('id="mBrand"', 'data-act="brandingDlg"', 'id="exSecBrand"', 'id="exBrand"', 'id="ex_brandIntro"',
               'id="ex_brandLower"', 'id="ex_brandEnd"', 'id="exBrandEndSec"', "/live_ui/branding-ui.js"):
        assert el in html, el
    assert html.index("/live_ui/branding-ui.js") < html.index("/live_ui/studio.js")
    feats = {f["id"]: f for f in json.loads((LIVE_UI / "studio-features.json").read_text(encoding="utf-8"))["features"]}
    assert "channel_branding" in feats and "#mBrand" in feats["channel_branding"]["selector"]
    assert "Channel branding" in (ROOT / "STUDIO-FEATURES.md").read_text(encoding="utf-8")
    pkg = json.loads((ROOT.parent / "package.json").read_text(encoding="utf-8"))
    for s in ("lint", "build"):
        assert "khordegir-studio/khordegir/live_ui/branding-ui.js" in pkg["scripts"][s], s
    node = shutil.which("node")
    if node:
        js = ("const vm=require('vm'),fs=require('fs');const m={exports:{}};vm.runInNewContext(fs.readFileSync(%s,'utf8'),{module:m,globalThis:{}});const B=m.exports;const p={brandIntro:true,brandEnd:true,brandEndSec:12};"
              "console.log(JSON.stringify([B.anyOn({}),B.anyOn(p),B.onParts(p),B.summary({}),B.summary(p,{name:'N',handle:'@h',rtl:true})]))"
              % json.dumps(str(LIVE_UI / "branding-ui.js")))
        out = subprocess.run([node, "-e", js], capture_output=True, text=True, timeout=30, cwd="/")
        assert out.returncode == 0, out.stderr
        assert json.loads(out.stdout) == [False, True, ["intro", "end"], "Off", "crest intro + end screen (12 s) · N @h · فارسی"]


@needs_pw
def test_studio_branding_controls(tmp_path):
    from khordegir.live import LiveApp
    app = LiveApp(_deck_copy(tmp_path))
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
            pg.wait_for_function("() => window.studio && window.studio.ready && !!window.KhBranding", timeout=40000)
            assert pg.evaluate("[studio.prefs().brandIntro, studio.prefs().brandLower, studio.prefs().brandEnd]") == [False, False, False]
            assert pg.evaluate("document.getElementById('mBrand').checked") is False
            # Export → Channel branding on finished videos: all three on
            pg.evaluate("() => { const c = document.getElementById('mBrand'); c.checked = true; c.dispatchEvent(new Event('change')); }")
            assert pg.evaluate("[studio.prefs().brandIntro, studio.prefs().brandLower, studio.prefs().brandEnd]") == [True, True, True]
            # Export → Channel branding…: the card shows the name from channel.yaml; one part off; timing clamped
            pg.evaluate("KhBranding.open()")
            pg.wait_for_selector("#dlgBrand[open]", timeout=5000)
            pg.wait_for_function("() => document.getElementById('brWho').textContent.includes('Config Name')", timeout=10000)
            assert "@ConfigHandle" in pg.inner_text("#brWho")
            pg.evaluate("() => { const c = document.getElementById('br_brandLower'); c.checked = false; c.dispatchEvent(new Event('change')); }")
            pg.evaluate("() => { const e = document.getElementById('brEndSec'); e.value = '40'; e.dispatchEvent(new Event('change')); }")
            assert pg.evaluate("[studio.prefs().brandLower, studio.prefs().brandEndSec]") == [False, 20]
            assert pg.evaluate("document.getElementById('mBrand').checked") is True  # some parts still on
            pg.click("#brPreview")
            pg.wait_for_function("() => [...document.querySelectorAll('#brPrev img')].length === 3 && "
                                 "[...document.querySelectorAll('#brPrev img')].every((i) => i.complete && i.naturalWidth === 1920)", timeout=60000)
            # the server keeps the prefs (saved soon after the change)
            pg.wait_for_timeout(1500)
            pg.evaluate("() => document.getElementById('dlgBrand').close()")
            assert not errs, errs
            b.close()
        end = time.time() + 10
        while not (app.prefs().get("brandIntro") and app.prefs().get("brandEndSec") == 20):
            assert time.time() < end, {k: app.prefs().get(k) for k in branding.DEFAULTS}
            time.sleep(0.2)
        assert app.prefs().get("brandLower") is False
    finally:
        srv.shutdown()
