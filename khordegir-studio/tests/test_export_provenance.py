"""Cross-project visual leak in Export: a Christmas take must never come out with "Why a Calm 'No' Makes a Room
Freeze" (english-convey-video1) slides — whichever path makes the picture.

Root cause reproduced here: a take recorded while the recording stage still showed project A (the desktop app's stale
off-screen stage, fixed for new takes in 1cc7d08 — but an app left running across that update kept the old stage) has
A's slides baked into its raw video while its sidecar names project B. "Slides as recorded" transcoded that picture
without looking, so B's export showed A's slides. Now:

* finish / Export resolve the project ONLY from the take's own sidecar / session (never ``--project``, the open project,
  the folder the take sits in when the sidecar names a project, prefs or cwd) and refuse a conflict;
* new takes carry the project the recording stage really showed (``stageProject``) — the server stamps the project the
  take was started for, refuses a page of another project, refuses a project switch while recording;
* as recorded, the picture is checked before the MP4 is written: by ``stageProject``, or — legacy takes — by comparing
  raw frames with B's and the sibling projects' slides; another project's picture is refused (or, ``auto_crisp``,
  re-rendered from B), and the exported frames are B's slides;
* crisp visuals are cached INSIDE the take's project, keyed by project id + content hash (two projects with identical
  take names never share a cache).

Needs ffmpeg; the frame / render tests need Playwright + Chromium.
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

ROOT = Path(__file__).resolve().parents[1]
A_SRC = ROOT / "videos" / "english-convey-video1"           # "Why a Calm 'No' Makes a Room Freeze"
B_SRC = ROOT / "videos" / "who-really-invented-christmas"   # the Christmas video
needs_decks = pytest.mark.skipif(not (A_SRC / "video.yaml").is_file() or not (B_SRC / "video.yaml").is_file(), reason="decks not present")
needs_ff = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg not installed")
try:
    from playwright.sync_api import sync_playwright  # type: ignore  # noqa: F401
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
needs_browser = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
IGNORE = shutil.ignore_patterns("out", "exports", "golden", "recordings", ".khordegir-cache", "studio-prefs.json")

pytestmark = [needs_decks, needs_ff]


def _projects(root: Path):
    a, b = root / A_SRC.name, root / B_SRC.name
    for src, dst in ((A_SRC, a), (B_SRC, b)):
        if not dst.exists():
            shutil.copytree(src, dst, ignore=IGNORE)
    return a.resolve(), b.resolve()


def _tone_video(path: Path, seconds: float, colour: str = "gray"):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={colour}:s=320x180:r=30:d={seconds}",
                    "-f", "lavfi", "-i", f"sine=f=330:d={seconds}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                    "-shortest", str(path)], check=True)


def _take(folder: Path, name: str, side: dict, seconds: float = 3.0, colour: str = "gray") -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    rec = folder / name
    _tone_video(rec, seconds, colour)
    side = dict({"version": 2, "duration": seconds, "events": [{"t": 0, "beat": 1}, {"t": seconds / 2, "beat": 2}],
                 "source": "tab", "width": 1920, "height": 1080}, **side)
    rec.with_name(rec.stem + ".beats.json").write_text(json.dumps(side))
    return rec


class FakeReel:
    """render_reel stand-in: records which project it rendered and writes a short colour clip."""

    def __init__(self):
        self.calls = []

    def __call__(self, project_dir, *, start=1, end=None, out=None, durations=None, crf=21, **kw):
        self.calls.append(Path(project_dir).resolve())
        total = sum(durations.values()) if durations else 3
        _tone_video(Path(out), round(total, 3), "blue")
        return {"out": out}


@pytest.fixture
def fake_reel(monkeypatch):
    import khordegir.reel as reel
    f = FakeReel()
    monkeypatch.setattr(reel, "render_reel", f)
    return f


# ------------------------------------------------------------------ the take's project: from its sidecar only
def test_project_id_and_identity(tmp_path):
    from khordegir import provenance as prov
    a, b = _projects(tmp_path)
    assert prov.project_id(a) != prov.project_id(b)
    assert prov.identity(b)["projectTitle"].startswith("Who Really Invented Christmas")
    assert prov.identity(a)["projectTitle"] == "Why a Calm \"No\" Makes a Room Freeze"
    h = prov.content_hash(b)
    (b / "video.yaml").write_text((b / "video.yaml").read_text(encoding="utf-8") + "\n# edit\n", encoding="utf-8")
    assert prov.content_hash(b) != h  # an edited project is a new cache key


def test_rerender_uses_the_takes_project_never_the_given_one(tmp_path, fake_reel):
    """finish(--rerender, project=A) on a Christmas take used to render A's slides under the Christmas voice."""
    from khordegir import provenance as prov
    from khordegir.finish import finish
    a, b = _projects(tmp_path)
    rec = _take(b / "recordings", "take-001.mp4", {"project": str(b)})
    with pytest.raises(prov.ProjectConflict, match="who-really-invented-christmas"):
        finish(str(rec), rerender_slides=True, project=str(a))
    assert fake_reel.calls == []  # refused before anything was rendered or written
    assert not (b / "recordings" / "take-001-final.mp4").exists()
    res = finish(str(rec), rerender_slides=True)
    assert fake_reel.calls == [b] and res["project"] == str(b)
    pr = json.loads(Path(res["provenance"]).read_text())
    assert pr["project"] == str(b) and pr["projectId"] == prov.project_id(b) and pr["slides"] == "re-rendered"


def test_take_in_a_shared_folder_inside_another_project_keeps_its_own_project(tmp_path, fake_reel):
    """Preferences → Recording folder is global: a Christmas take can sit in english-convey-video1/recordings/. Its
    sidecar decides — not the folder it sits in, not the project the server has open."""
    from khordegir.finish import finish
    a, b = _projects(tmp_path)
    rec = _take(a / "recordings", "take-001.mp4", {"project": str(b)})
    finish(str(rec), rerender_slides=True)
    assert fake_reel.calls == [b]


def test_session_mixing_two_projects_is_refused(tmp_path, fake_reel):
    from khordegir import provenance as prov
    from khordegir.finish import finish
    a, b = _projects(tmp_path)
    shared = tmp_path / "shared-recordings"
    _take(shared, "s-p1.mp4", {"project": str(b)})
    _take(shared, "s-p2.mp4", {"project": str(a)})
    sf = shared / "s.session.json"
    sf.write_text(json.dumps({"name": "s", "project": str(b), "segments": [{"name": "s-p1.mp4", "keep": 1.0}, {"name": "s-p2.mp4"}], "flags": []}))
    for crisp in (False, True):
        with pytest.raises(prov.ProjectConflict, match="several projects"):
            finish(str(sf), rerender_slides=crisp, check_picture=False)
    assert not list(shared.glob("*final*"))


def test_crisp_cache_is_per_project_with_identical_take_names(tmp_path, fake_reel):
    """Two projects, each with recordings/take-001.mp4 and the same beat timings: each renders ITS slides into ITS own
    cache (project id + content hash); a repeat export reuses the right one; an edit re-renders."""
    from khordegir import provenance as prov
    from khordegir.finish import finish
    a, b = _projects(tmp_path)
    ra = _take(a / "recordings", "take-001.mp4", {"project": str(a)})
    rb = _take(b / "recordings", "take-001.mp4", {"project": str(b)})
    res_a = finish(str(ra), rerender_slides=True)
    res_b = finish(str(rb), rerender_slides=True)
    assert fake_reel.calls == [a, b]
    va, vb = Path(res_a["visuals"]), Path(res_b["visuals"])
    assert va != vb
    assert va.parent == a / ".khordegir-cache" / "visuals" / prov.project_id(a) and va.name.startswith(prov.project_id(a))
    assert vb.parent == b / ".khordegir-cache" / "visuals" / prov.project_id(b) and vb.name.startswith(prov.project_id(b))
    assert not list((b / "recordings").glob("*.visuals.mp4"))  # nothing shared next to the takes any more
    finish(str(rb), rerender_slides=True)
    assert fake_reel.calls == [a, b]  # cache hit: B's own visuals
    # a comment is not an edit: the crisp-slides key parses video.yaml (provenance.visuals_hash, comments and
    # sound / publish keys ignored), so it must still hit the cache …
    (b / "video.yaml").write_text((b / "video.yaml").read_text(encoding="utf-8") + "\n# edit\n", encoding="utf-8")
    finish(str(rb), rerender_slides=True)
    assert fake_reel.calls == [a, b]
    # … while a change to what the slides show (the title) re-renders
    y = (b / "video.yaml").read_text(encoding="utf-8")
    assert "\ntitle: " in y
    (b / "video.yaml").write_text(y.replace("\ntitle: ", "\ntitle: Edited — ", 1), encoding="utf-8")
    finish(str(rb), rerender_slides=True)
    assert fake_reel.calls == [a, b, b]


def test_take_without_project_info_needs_an_explicit_project_for_slides(tmp_path, fake_reel):
    from khordegir import provenance as prov
    from khordegir.finish import finish
    loose = _take(tmp_path / "loose", "clip.mp4", {})
    with pytest.raises(prov.NoProject):
        finish(str(loose), rerender_slides=True)
    a, b = _projects(tmp_path)
    finish(str(loose), rerender_slides=True, project=str(b))
    assert fake_reel.calls == [b]
    assert Path(finish(str(loose), check_picture=False)["out"]).is_file()  # a plain video file: plain transcode only


# ------------------------------------------------------------------ as recorded: what the stage showed
def test_as_recorded_refuses_a_take_whose_stage_showed_another_project(tmp_path, monkeypatch):
    from khordegir import provenance as prov
    from khordegir.finish import finish
    a, b = _projects(tmp_path)
    monkeypatch.setattr(prov, "frame_check", lambda *a, **k: pytest.fail("the stage report decides; no frame check"))
    bad = _take(b / "recordings", "take-001.mp4", {"project": str(b), "stageProject": str(a), "stageVerified": True})
    with pytest.raises(prov.PictureMismatch, match="english-convey-video1"):
        finish(str(bad))
    assert not (b / "recordings" / "take-001-final.mp4").exists()
    late = _take(b / "recordings", "take-002.mp4", {"project": str(b), "stageProject": str(b), "stageProjectEnd": str(a)})
    with pytest.raises(prov.PictureMismatch):
        finish(str(late))
    aborted = _take(b / "recordings", "take-003.mp4", {"project": str(b), "aborted": "the recording stage shows a, not b"})
    with pytest.raises(prov.PictureMismatch, match="refused"):
        finish(str(aborted))
    good = _take(b / "recordings", "take-004.mp4", {"project": str(b), "stageProject": str(b), "stageProjectEnd": str(b)})
    res = finish(str(good))
    assert Path(res["out"]).is_file() and res["picture"]["verdict"] == "ok"


def test_auto_crisp_rerenders_from_the_takes_project(tmp_path, fake_reel):
    from khordegir.finish import finish
    a, b = _projects(tmp_path)
    bad = _take(b / "recordings", "take-001.mp4", {"project": str(b), "stageProject": str(a)})
    res = finish(str(bad), auto_crisp=True)
    assert fake_reel.calls == [b] and res["picture"]["verdict"] == "rendered"


# ------------------------------------------------------------------ legacy take with A's slides baked in (real frames)
SHOTS = [(2, 0.6), (3, 0.6)]   # beats 2 and 3, 1.2 s each: frame_check samples each beat at 0.6 s


def _stills_gray(pdir: Path):
    from khordegir import provenance as prov
    ff = shutil.which("ffmpeg")
    return {k: prov._gray(v, ff, "image") for k, v in prov.render_stills(pdir, SHOTS).items()}


@pytest.fixture(scope="module")
def baked(tmp_path_factory):
    """Project B's take whose raw picture is project A's slides (what the stale stage recorded): A's beats 2 and 3 for
    1.2 s each, with B's sidecar — exactly the legacy take of the report (no stageProject)."""
    from khordegir import provenance as prov
    root = tmp_path_factory.mktemp("leak")
    a, b = _projects(root)
    stills = prov.render_stills(a, SHOTS)
    rec_dir = b / "recordings"; rec_dir.mkdir(parents=True, exist_ok=True)
    lst = root / "list.txt"
    lines = []
    for (beat, t), png in stills.items():
        f = root / f"a-{beat}.png"; f.write_bytes(png)
        lines += [f"file '{f}'", "duration 1.2"]
    lines.append(lines[-2])
    lst.write_text("\n".join(lines) + "\n")
    rec = rec_dir / "take-20261216-180000.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-f", "lavfi", "-i", "sine=f=220:d=2.4",
                    "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-c:a", "aac", "-t", "2.4", str(rec)], check=True)
    rec.with_name(rec.stem + ".beats.json").write_text(json.dumps({
        "version": 1, "project": str(b), "title": "Who Really Invented Christmas? (Not Coca-Cola)", "source": "tab",
        "width": 1920, "height": 1080, "duration": 2.4, "events": [{"t": 0, "beat": 2}, {"t": 1.2, "beat": 3}]}))
    return {"a": a, "b": b, "rec": rec, "root": root}


@needs_browser
def test_legacy_take_with_another_projects_slides_is_detected_and_blocked(baked):
    from khordegir import provenance as prov
    from khordegir.finish import finish
    a, b, rec = baked["a"], baked["b"], baked["rec"]
    v = prov.check_picture(rec, b, deep=True, others=[a])
    assert v["verdict"] == "mismatch" and v["otherName"] == a.name, v
    side = json.loads(rec.with_name(rec.stem + ".beats.json").read_text())
    assert side["pictureCheck"]["verdict"] == "mismatch" and side["pictureCheck"]["projectId"] == prov.project_id(b)  # cached
    with pytest.raises(prov.PictureMismatch) as e:
        finish(str(rec))  # as recorded (the Export default)
    assert "english-convey-video1" in str(e.value) and "Re-render" in str(e.value)
    assert not rec.with_name(rec.stem + "-final.mp4").exists() and not rec.with_suffix(".mp4.final").exists()
    # the take's own picture would pass: B's slides baked in → ok
    assert prov.check_picture(rec, a, deep=True, others=[b])["verdict"] == "ok"


@needs_browser
def test_auto_crisp_export_of_the_leaked_take_shows_the_christmas_slides(baked):
    """The exported MP4's frames are the Christmas project's slides, not english-convey's."""
    from khordegir import provenance as prov
    from khordegir.finish import finish
    a, b, rec = baked["a"], baked["b"], baked["rec"]
    out = baked["root"] / "christmas-export.mp4"
    res = finish(str(rec), out=str(out), auto_crisp=True)
    assert res["project"] == str(b) and Path(res["visuals"]).is_relative_to(b)
    ga, gb = _stills_gray(a), _stills_gray(b)
    ff = shutil.which("ffmpeg")
    for i, key in enumerate(SHOTS):
        frame = prov._gray(b"", ff, "video", out, 1.2 * i + 0.6)
        d_b, d_a = prov._dist(frame, gb[key]), prov._dist(frame, ga[key])
        assert d_b < d_a * 0.6, (key, d_b, d_a)


# ------------------------------------------------------------------ the Studio server
def _serve(app):
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def _post(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}, method="POST")
    try:
        return json.loads(_NOPROXY.open(req, timeout=30).read())
    except urllib.error.HTTPError as e:
        return json.loads(e.read())


def test_server_stamps_the_take_and_refuses_mixing_projects(tmp_path, monkeypatch):
    from khordegir import provenance as prov
    from khordegir.live import LiveApp
    a, b = _projects(tmp_path)
    app = LiveApp(b)
    srv, base = _serve(app)
    try:
        assert app.meta["projectId"] == prov.project_id(b)
        # a Studio page left on A must not record into B
        r = _post(base + "/live/rec/start", {"ext": "mp4", "name": "take-x", "project": str(a)})
        assert not r["ok"] and "reload the Studio" in r["error"] and not list((b / "recordings").glob("take-x*"))
        r = _post(base + "/live/rec/start", {"ext": "mp4", "name": "take-x", "project": str(b)})
        assert r["ok"] and r["projectId"] == prov.project_id(b)
        # no project switch while the take is open
        assert not _post(base + "/live/open", {"name": a.name})["ok"] and app.pdir == b
        with pytest.raises(ValueError, match="being recorded"):
            app.open_project(a.name)
        _tone_video(Path(r["file"]), 2.0)
        st = _post(base + f"/live/rec/stop?id={r['id']}", {"sidecar": {"project": str(b), "source": "tab", "width": 1920, "height": 1080,
                                                                         "stageProject": str(a), "duration": 2, "events": [{"t": 0, "beat": 1}]}})
        assert st["ok"] and st["picture"]["verdict"] == "mismatch"
        side = json.loads(Path(st["sidecar"]).read_text())
        assert side["project"] == str(b) and side["projectId"] == prov.project_id(b) and side["projectTitle"].startswith("Who Really")
        # Export dialog: the take's project + the warning
        pv = json.loads(_NOPROXY.open(base + "/live/provenance?recording=take-x.mp4").read())
        assert pv["projectName"] == b.name and pv["mine"] and pv["picture"]["verdict"] == "mismatch" and "Re-render" in pv["message"]
        # as recorded: refused with the plain explanation; crisp: runs for B with B as the expected project
        r = _post(base + "/live/export", {"recording": "take-x.mp4", "crisp": False})
        assert not r["ok"] and "english-convey-video1" in r["error"] and "Re-render" in r["error"]
        started = []
        monkeypatch.setattr(app.jobs, "start_chain", lambda steps, cwd, extra=None: started.append((steps, extra)) or "job1")
        r = _post(base + "/live/export", {"recording": "take-x.mp4", "crisp": True, "extras": ["stills"]})
        assert r["ok"] and r["projectName"] == b.name
        args = started[0][0][0]["args"]
        assert "--rerender" in args and args[args.index("--project") + 1] == str(b)
        assert started[0][0][1]["args"] == ["stills", str(b)]
        # a take stamped for A (shared folder) is refused, with the project named
        _take(app.recorder.folder, "take-a.mp4", {"project": str(a)})
        r = _post(base + "/live/export", {"recording": "take-a.mp4", "crisp": True})
        assert not r["ok"] and a.name in r["error"]
        # a verified take of B exports as recorded
        _take(app.recorder.folder, "take-ok.mp4", {"project": str(b), "stageProject": str(b)})
        r = _post(base + "/live/export", {"recording": "take-ok.mp4", "crisp": False})
        assert r["ok"]
        args = started[-1][0][0]["args"]
        assert args[args.index("--project") + 1] == str(b) and "--rerender" not in args
    finally:
        srv.shutdown()


def test_shared_folder_never_overwrites_or_shares_between_projects(tmp_path):
    from khordegir import provenance as prov
    from khordegir.live import LiveApp, _url_for_file
    a, b = _projects(tmp_path)
    shared = tmp_path / "shared"
    shared.mkdir()
    app_a = LiveApp(a)
    app_a.recorder.folder = shared
    app_a.recorder.save_session({"name": "s1", "segments": [], "flags": []})
    app_b = LiveApp(b)
    app_b.recorder.folder = shared
    with pytest.raises(ValueError, match="belongs to the project"):
        app_b.recorder.save_session({"name": "s1", "segments": [], "flags": []})
    assert json.loads((shared / "s1.session.json").read_text())["project"] == str(a)
    # per-project caches in a shared folder
    assert app_a.recorder._cache_dir() != app_b.recorder._cache_dir()
    # /file/ keys carry the project: a stale page of A never gets B's file under A's running number
    outside = tmp_path / "pic.jpg"; outside.write_bytes(b"x")
    ka, kb = _url_for_file(outside.as_uri(), a, {}), _url_for_file(outside.as_uri(), b, {})
    assert ka != kb and prov.project_id(a) in ka and prov.project_id(b) in kb


def test_cli_finish_reports_a_refusal_plainly(tmp_path, capsys):
    from khordegir.cli import main
    a, b = _projects(tmp_path)
    rec = _take(b / "recordings", "take-001.mp4", {"project": str(b), "stageProject": str(a)})
    assert main(["finish", str(rec)]) == 3
    out = capsys.readouterr().out
    assert "english-convey-video1" in out and "--rerender" in out


# ------------------------------------------------------------------ the Studio page records only a verified stage
def test_studio_page_records_the_stage_project_and_refuses_an_old_recorder():
    js = (ROOT / "khordegir" / "live_ui" / "studio.js").read_text(encoding="utf-8")
    assert "stageProject: rec.stageProject" in js and "stageProjectEnd" in js and "stageVerified" in js
    assert "project: meta.project || \"\" }) });" in js            # rec/start names the page's project
    assert "take.refused" in js                                    # a refused start records nothing (no download fallback)
    assert "older than its Studio page" in js and "deskCaps.api >= 2" in js
    assert "waitStageProject" in js                                # tab capture: the stage frame must name this project
    html = (ROOT / "khordegir" / "live_ui" / "studio.html").read_text(encoding="utf-8")
    assert 'id="exProvBadge"' in html and 'id="exProvFix"' in html
    rec = (ROOT.parent / "desktop" / "lib" / "recorder.js").read_text(encoding="utf-8")
    assert "RECORDER_API = 2" in rec and "stageProjectEnd" in rec


@needs_browser
def test_studio_take_after_open_project_carries_the_new_projects_stage(tmp_path):
    """End to end in the browser: the Studio opens A, File → Open project B, the page reloads, R records (tab capture of
    the stage frame): the take's sidecar names B as project AND as the stage's project, and Export shows B, verified."""
    from playwright.sync_api import sync_playwright
    from khordegir.live import LiveApp
    a, b = _projects(tmp_path)
    app = LiveApp(a)
    srv, base = _serve(app)
    fake = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--auto-accept-this-tab-capture",
            "--auto-select-tab-capture-source-by-title=studio", "--autoplay-policy=no-user-gesture-required"]
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(args=fake)
            ctx = br.new_context(viewport={"width": 1600, "height": 900}, permissions=["microphone", "camera"])
            pg = ctx.new_page()
            pg.add_init_script("localStorage.setItem('khordegir_studio_prefs', JSON.stringify({source: 'tab', countdown: 0, cam: false, flags: false}))")
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && studio.ready", timeout=30000)
            assert _post(base + "/live/open", {"name": b.name})["ok"]
            pg.reload()
            pg.wait_for_function("window.studio && studio.ready", timeout=30000)
            pg.keyboard.press("r")
            pg.wait_for_function("!!window.studio.rec", timeout=20000)
            time.sleep(1.0); pg.keyboard.press("ArrowRight"); time.sleep(1.0)
            pg.keyboard.press("r")
            pg.wait_for_function("window.studio.saved >= 1", timeout=30000)
            take = pg.evaluate("studio.lastTake")
            br.close()
        side = json.loads(Path(take["sidecar"]).read_text())
        assert side["project"] == str(b) and side["stageProject"] == str(b) and side["stageVerified"] is True
        assert side["picture"]["verdict"] == "ok"
        pv = json.loads(_NOPROXY.open(base + "/live/provenance?recording=" + Path(take["file"]).name).read())
        assert pv["projectName"] == b.name and pv["picture"]["verdict"] == "ok" and pv["picture"]["by"] == "stage"
    finally:
        srv.shutdown()


FAKE_DESKTOP = """
window.khordegirDesktop = (() => {
  const mode = %s, other = %s;
  const calls = window.__deskCalls = [];
  return {
    platform: "linux",
    caps: async () => Object.assign({ ok: true, encoder: "libx264", gpu: false }, mode === "old" ? {} : { api: 2 }),
    mics: async () => [],
    projectOpened: async () => ({ ok: true }),
    recorder: {
      start: async (o) => { calls.push(["start", o.project]);
        if (mode === "old") return { ok: true, encoder: "libx264" };                    // pre-fix main process: confirms nothing
        return { ok: true, api: 2, encoder: "libx264", stageProject: mode === "stale" ? other : o.project }; },
      stop: async () => { calls.push(["stop"]); return { ok: true, duration: 2, stageProjectEnd: mode === "stale" ? other : (window.__proj || "") }; },
      pause: async () => ({ ok: true }), resume: async () => ({ ok: true }),
    },
  };
})();
"""


@needs_browser
def test_desktop_recorder_handshake_refuses_a_stale_or_old_stage(tmp_path):
    """The desktop app's native recorder must confirm that its off-screen stage shows THIS project. An app left running
    across the 1cc7d08 update (old main process: no confirmation, stale english-convey stage) or a stage that reports
    another project → the Studio refuses and the take is marked aborted (never exportable as recorded)."""
    from playwright.sync_api import sync_playwright
    from khordegir.live import LiveApp
    a, b = _projects(tmp_path)
    app = LiveApp(b)
    srv, base = _serve(app)
    fake = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required"]
    results = {}
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(args=fake)
            for mode in ("old", "stale", "good"):
                ctx = br.new_context(viewport={"width": 1600, "height": 900}, permissions=["microphone", "camera"])
                pg = ctx.new_page()
                pg.add_init_script(FAKE_DESKTOP % (json.dumps(mode), json.dumps(str(a))))
                pg.add_init_script("window.__proj = %s;" % json.dumps(str(b)))
                pg.add_init_script("localStorage.setItem('khordegir_studio_prefs', JSON.stringify({source: 'tab', countdown: 0, cam: false, flags: false}))")
                pg.goto(base + "/studio")
                pg.wait_for_function("window.studio && studio.ready && studio.desktop", timeout=30000)
                status0 = pg.inner_text("#status")
                pg.keyboard.press("r")
                if mode == "good":
                    pg.wait_for_function("!!window.studio.rec", timeout=20000)
                    time.sleep(1.0); pg.keyboard.press("r")
                pg.wait_for_function("window.studio.saved >= 1 || /Native recorder/.test(document.getElementById('status').textContent)", timeout=30000)
                time.sleep(1.0)
                results[mode] = {"status0": status0, "status": pg.inner_text("#status"), "take": pg.evaluate("studio.lastTake || null"),
                                 "calls": pg.evaluate("window.__deskCalls")}
                ctx.close()
            br.close()
    finally:
        srv.shutdown()
    assert "older than its Studio page" in results["old"]["status0"]           # warned at start-up already
    assert "older than its Studio page" in results["old"]["status"] or results["old"]["take"] is None
    assert "not \"" + b.name + "\"" in results["stale"]["status"] or a.name in results["stale"]["status"]
    for mode in ("old", "stale"):
        assert ["stop"] in results[mode]["calls"]                               # the native recorder was stopped at once
    sides = [json.loads(p.read_text()) for p in (b / "recordings").glob("*.beats.json")]
    aborted = [s for s in sides if s.get("aborted")]
    assert len(aborted) == 2 and all(s["picture"]["verdict"] == "mismatch" and not s["stageProject"] for s in aborted)
    good = next(s for s in sides if s.get("stageProject") == str(b))
    assert good["stageVerified"] is True and good["stageProjectEnd"] == str(b) and good["picture"]["verdict"] == "ok"
    assert results["good"]["calls"][0] == ["start", str(b)]
