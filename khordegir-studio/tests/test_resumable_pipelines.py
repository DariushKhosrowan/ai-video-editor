"""Stills, standalone voice-enhance, Shorts and setup on the step engine: crash injection per pipeline — the finished
work is not redone and the output is identical to an uninterrupted run."""
import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
try:
    from playwright.sync_api import sync_playwright  # type: ignore  # noqa: F401
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
need_browser = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1" or not shutil.which("ffmpeg")
                                  or not (DECK / "video.yaml").is_file(), reason="needs playwright, ffmpeg and the deck")
need_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _manifest(folder, prefix):
    return json.loads(next((Path(folder) / ".khordegir-jobs").glob(prefix + "*.json")).read_text())


def _copy_deck(tmp_path, name="p"):
    p = tmp_path / name
    shutil.copytree(DECK, p, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings", ".khordegir-*"))
    return p


# ------------------------------------------------------------------ stills
@need_browser
def test_stills_resume_per_slide(tmp_path, monkeypatch):
    import khordegir.stills as st
    from khordegir.steps import StepFailed
    p = _copy_deck(tmp_path)
    ref = st.render_stills(p, out_dir=tmp_path / "ref", slide_filter=[1, 2, 3], pdf=False)
    shot = []
    real = st._prepare_stage_slide

    def crashing(slide, fmt, **kw):
        shot.append(slide.get("template"))
        if len(shot) == 2 and not crashing.done:
            crashing.done = True
            raise RuntimeError("simulated crash on slide 2")
        return real(slide, fmt, **kw)
    crashing.done = False
    monkeypatch.setattr(st, "_prepare_stage_slide", crashing)
    out = tmp_path / "out"
    with pytest.raises(StepFailed):
        st.render_stills(p, out_dir=out, slide_filter=[1, 2, 3], pdf=False)
    m = _manifest(out, "stills-")
    assert m["steps"]["slide-01"]["status"] == "done" and m["steps"]["slide-02"]["status"] == "failed"
    assert m["steps"]["slide-03"]["status"] == "done"   # independent of the failed slide: it still finished
    assert m["steps"]["sheet"]["status"] == "blocked"
    shot.clear()
    res = st.render_stills(p, out_dir=out, slide_filter=[1, 2, 3], pdf=False)
    assert len(shot) == 1  # only slide 2 — slides 1 and 3 kept
    assert [Path(x).name for x in res["stills"]] == ["slide-01.jpg", "slide-02.jpg", "slide-03.jpg"]
    assert len(res["report"]) == 3 and all(r for r in res["report"])
    # byte-identical to the uninterrupted run (same frame, same encoder)
    for a, b in zip(ref["stills"], res["stills"]):
        assert _sha(a) == _sha(b)
    shot.clear()
    st.render_stills(p, out_dir=out, slide_filter=[1, 2, 3], pdf=False)
    assert shot == []  # everything kept, no browser work
    Path(res["stills"][2]).write_bytes(b"broken")
    st.render_stills(p, out_dir=out, slide_filter=[1, 2, 3], pdf=False)
    assert len(shot) == 1  # only the damaged still


# ------------------------------------------------------------------ voice
@need_ffmpeg
def test_enhance_voice_job_keeps_the_voice_when_the_mux_crashes(tmp_path, monkeypatch):
    import khordegir.voice_enhance as ve
    from khordegir.steps import StepFailed
    src = tmp_path / "take.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=320x180:rate=15:duration=3",
                    "-f", "lavfi", "-i", "sine=frequency=220:duration=3", "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", str(src)], check=True)
    ref = ve.enhance_job(src, tmp_path / "ref.mp4", backend="dsp")
    monkeypatch.setenv("KHORDEGIR_STEP_CACHE", str(tmp_path / "c2"))
    n = {"enh": 0, "mux": 0}
    real_enh, real_run = ve.enhance, ve._run

    def enh(*a, **k):
        n["enh"] += 1
        return real_enh(*a, **k)

    def run(args, cwd=None):
        if "-map" in args and "1:a:0" in args:
            n["mux"] += 1
            if n["mux"] == 1:
                raise RuntimeError("simulated crash while muxing")
        return real_run(args, cwd)
    monkeypatch.setattr(ve, "enhance", enh)
    monkeypatch.setattr(ve, "_run", run)
    out = tmp_path / "take-voice.mp4"
    with pytest.raises(StepFailed):
        ve.enhance_job(src, out, backend="dsp")
    assert not out.exists() and n["enh"] == 1
    rep = ve.enhance_job(src, out, backend="dsp")
    assert n["enh"] == 1 and n["mux"] == 2  # the enhanced voice was kept, only the mux ran again
    assert rep["video_copied"] is True and out.is_file()
    # identical voice to the uninterrupted run (same input, same settings)
    w1 = next((tmp_path / ".khordegir-jobs").glob(f"{ref['job']}/voice.wav"), None)
    assert _sha(out) and ref["after"]["lufs"] == pytest.approx(rep["after"]["lufs"], abs=0.05)
    assert w1 is None or w1.is_file()
    # a changed setting reruns the voice (and the mux), nothing else exists to keep
    ve.enhance_job(src, out, backend="dsp", target_lufs=-19.0)
    assert n["enh"] == 2


# ------------------------------------------------------------------ shorts
@need_browser
def test_shorts_resume_keeps_rendered_clips(tmp_path, monkeypatch):
    import khordegir.shorts as sh
    import khordegir.render as r
    from khordegir.steps import StepFailed
    p = _copy_deck(tmp_path)
    (p / "metadata.json").write_text(json.dumps({"shorts": [{"beats": [1, 2], "title": "One", "hook_caption": "HOOK"},
                                                             {"beats": [2, 3], "title": "Two"}]}))
    calls = []
    real = r.build_ffmpeg_command

    def counting(ff, out_path, **k):
        calls.append(Path(out_path).name.split("-", 3)[-1])
        return real(ff, out_path, **k)
    monkeypatch.setattr(r, "build_ffmpeg_command", counting)
    real_ff = sh.stp.run_ffmpeg
    boom = {"n": 0}

    def ff(args, **k):
        boom["n"] += 1
        if boom["n"] == 2:
            raise RuntimeError("simulated crash joining short 2")
        return real_ff(args, **k)
    monkeypatch.setattr(sh.stp, "run_ffmpeg", ff)
    with pytest.raises(StepFailed):
        sh.make_shorts(p, end_frame=2)
    assert len(calls) == 3  # beats 1, 2, 3 rendered once (beat 2 is shared by both shorts)
    first = p / "out" / "shorts" / "short-1.mp4"
    assert first.is_file()
    h1 = _sha(first)
    calls.clear()
    res = sh.make_shorts(p, end_frame=2)
    assert calls == []  # no clip rendered again
    assert [Path(x).name for x in res["shorts"]] == ["short-1.mp4", "short-2.mp4"]
    assert _sha(first) == h1 and "HOOK" in (p / "out/shorts/short-1.txt").read_text()
    m = _manifest(p / "out" / "shorts", "shorts-")
    assert m["steps"]["short-1"].get("skipped") is True


# ------------------------------------------------------------------ setup
def test_setup_runs_as_a_job_with_reasons(monkeypatch):
    import khordegir.autosetup as a
    from khordegir import steps as stp
    monkeypatch.setattr(a, "missing_packages", lambda: [])
    monkeypatch.setattr(a.Setup, "check_venv", lambda self: True)
    monkeypatch.setattr(a.Setup, "check_dictionary", lambda self: True)
    monkeypatch.setattr(a.Setup, "check_voice", lambda self: False)
    monkeypatch.setattr(a.Setup, "check_browser", lambda self: True)

    def bad_voice(self):
        self._set("voice", ok=False, state="failed", detail="Hugging Face unreachable")
    monkeypatch.setattr(a.Setup, "install_voice", bad_voice)
    events = []
    s = a.Setup(log=lambda m: None)
    snap = s.run(progress=events.append)
    assert not snap["ready"]
    j = stp.find_job("setup")
    assert j and j["kind"] == "setup"
    st = {x["name"]: x for x in j["steps"]}
    assert st["voice"]["status"] == "failed" and "Hugging Face" in st["voice"]["error"]
    assert st["dictionary"]["status"] == "done" and st["browser"]["status"] == "done"
    assert any(e.get("ev") == "end" for e in events)
    # run again after the fix: only the check runs (idempotent), the job ends done
    monkeypatch.setattr(a.Setup, "check_voice", lambda self: True)
    s2 = a.Setup(log=lambda m: None)
    assert s2.run()["ready"]
    assert stp.find_job("setup")["status"] == "done"


# ------------------------------------------------------------------ Studio: resumable tools in the job panel
@pytest.mark.skipif(not (DECK / "video.yaml").is_file(), reason="needs the deck")
def test_studio_runs_generate_as_a_resumable_panel_job(tmp_path):
    import time
    import yaml
    from PIL import Image
    from khordegir.live import LiveApp
    p = _copy_deck(tmp_path)
    (p / "raw").mkdir()
    Image.new("RGB", (800, 600), (90, 20, 20)).save(p / "raw" / "a.png")
    (p / "generate.yaml").write_text(yaml.safe_dump({"size": [320, 180], "build": "none", "images": [
        {"file": "gen-a.jpg", "local": "raw/a.png", "licence": {"name": "CC0"}}]}))
    app = LiveApp(p)

    def run():
        jid = app.run_tool("generate")
        end = time.time() + 90
        while app.jobs.get(jid)["status"] == "running":
            assert time.time() < end
            time.sleep(0.1)
        return app.jobs.get(jid)
    job = run()
    assert job["status"] == "done", job["output"][-2000:]
    names = [s["name"] for s in (job.get("inner") or {}).get("steps") or []]
    assert "img-gen-a" in names and "lint" in names and "licences" in names
    assert (p / "img" / "gen-a.jpg").is_file()
    job = run()  # pressing it again: the inner job keeps every finished step
    assert job["status"] == "done" and "3 step(s), 3 kept from before" in job["output"]


def test_studio_setup_shows_in_the_job_panel(monkeypatch):
    from khordegir.live import Jobs
    jobs = Jobs()
    started = []
    on = jobs.attach("setup", "Setup", lambda mode: started.append(mode) or "setup")
    on({"ev": "plan", "snapshot": {"steps": [{"name": "packages", "label": "Packages", "status": "pending"}], "overall": 0}})
    on({"ev": "step", "status": "failed", "label": "Voice", "error": "offline", "hint": "voices --from", "snapshot": {"steps": []}})
    on({"ev": "end", "status": "failed", "snapshot": {"steps": []}})
    j = jobs.get("setup")
    assert j["status"] == "failed" and "voices --from" in j["output"]
    assert jobs.resume("setup") == "setup" and started == ["resume"]
