"""Finish → MP4 is resumable: a crash at any step resumes from that step, the crisp render is never redone, and the
take-20261219-193546 case (crisp rerender done, music mix crashed, no manifest yet) only runs music + what follows.
Needs ffmpeg; the reel renderer is stubbed (deterministic colour clip)."""
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from khordegir import steps as st

pytestmark = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg not installed")


def _ff(*a):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)


class Reel:
    def __init__(self):
        self.calls = 0

    def __call__(self, project_dir, *, start=1, end=None, out=None, durations=None, crf=21, **kw):
        self.calls += 1
        total = round(sum(durations.values()), 3)
        _ff("-f", "lavfi", "-i", f"color=c=navy:s=320x180:r=30:d={total}", "-c:v", "libx264", "-preset", "ultrafast",
            "-pix_fmt", "yuv420p", "-bitexact", str(out))
        return {"out": out}


@pytest.fixture
def setup(tmp_path, monkeypatch):
    import khordegir.reel as reel
    r = Reel()
    monkeypatch.setattr(reel, "render_reel", r)
    proj = tmp_path / "proj"
    proj.mkdir()
    (proj / "video.yaml").write_text("title: Resume test\nslides: []\n")
    recs = proj / "recordings"
    recs.mkdir()
    rec = recs / "take-20261219-193546.webm"
    _ff("-f", "lavfi", "-i", "sine=f=220:d=4", "-c:a", "libopus", str(rec))
    rec.with_name(rec.stem + ".beats.json").write_text(json.dumps(
        {"version": 2, "duration": 4, "events": [{"t": 0, "beat": 1}, {"t": 2, "beat": 2}], "project": str(proj),
         "source": "voice", "width": 0, "height": 0}))
    return proj, rec, r


def _md5(p):
    return hashlib.md5(Path(p).read_bytes()).hexdigest()


from khordegir import music as _mu
REAL_MIX = _mu.mix


def _finish(rec, **kw):
    from khordegir.finish import finish
    from khordegir import music as mu
    return finish(str(rec), rerender_slides=True, music=mu.make("strain"), **kw)


def _streams_md5(p):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-map", "0", "-f", "streamhash", "-hash", "md5", "-"],
                       capture_output=True, text=True, check=True)
    return r.stdout


def test_uninterrupted_vs_crash_at_music_then_resume(setup, monkeypatch, tmp_path):
    proj, rec, reel = setup
    from khordegir import music as mu
    ref = _finish(rec, out=str(tmp_path / "ref.mp4"))
    assert reel.calls == 1 and Path(ref["out"]).is_file()
    real_mix = mu.mix
    n = {"mix": 0}

    def broken(*a, **k):
        n["mix"] += 1
        raise RuntimeError("ffmpeg music mix failed: simulated")
    monkeypatch.setattr(mu, "mix", broken)
    out = tmp_path / "take-crisp-final.mp4"
    with pytest.raises(st.StepFailed) as ei:
        _finish(rec, out=str(out))
    assert ei.value.step == "music" and "fix" not in ei.value.reason
    assert not out.exists()  # no half/unfinished file at the final name
    j = [j for j in st.list_jobs() if j["status"] == "failed"][0]
    assert "Background music" in j["summary"]
    # fix the code (git pull) → resume: visuals + mux are NOT redone, music + provenance run
    monkeypatch.setattr(mu, "mix", lambda *a, **k: (n.__setitem__("mix", n["mix"] + 1), real_mix(*a, **k))[1])
    calls_before = reel.calls
    res = _finish(rec, out=str(out))
    assert reel.calls == calls_before == 1  # the crisp render came from the project cache / the job
    m = json.loads(Path(res["manifest"]).read_text())
    assert m["steps"]["visuals"]["status"] == "done" and m["steps"]["mux"]["status"] == "done"
    assert m["steps"]["mux"].get("skipped") is True and m["steps"]["music"]["status"] == "done"
    assert _streams_md5(out) == _streams_md5(ref["out"])  # identical to an uninterrupted run
    assert Path(res["provenance"]).is_file() and out.with_name(out.stem + ".music-credits.txt").is_file()


@pytest.mark.parametrize("crash", ["voice", "visuals", "mux"])
def test_crash_at_each_finish_step_resumes_there(setup, monkeypatch, tmp_path, crash):
    proj, rec, reel = setup
    import khordegir.finish as fin
    from khordegir import voice_file as vfm
    enhanced = tmp_path / "enh.wav"
    _ff("-f", "lavfi", "-i", "sine=f=220:d=4", "-ar", "48000", str(enhanced))
    counts = {"voice": 0, "mux": 0}
    real_prep, real_mux, real_render = vfm.prepare, fin.mux_visuals, fin.render_visuals

    def wrap(name, real):
        def f(*a, **k):
            counts[name] += 1
            if crash == name and counts[name] == 1:
                raise RuntimeError(f"simulated crash in {name}")
            return real(*a, **k)
        return f
    monkeypatch.setattr(vfm, "prepare", wrap("voice", real_prep))
    monkeypatch.setattr(fin, "mux_visuals", wrap("mux", real_mux))
    if crash == "visuals":
        orig = reel.__call__
        state = {"n": 0}

        def crashing(*a, **k):
            state["n"] += 1
            if state["n"] == 1:
                raise RuntimeError("chromium crashed")
            return orig(*a, **k)
        monkeypatch.setattr(type(reel), "__call__", lambda self, *a, **k: crashing(*a, **k))
    out = tmp_path / "o.mp4"
    with pytest.raises(st.StepFailed):
        _finish(rec, out=str(out), voice_file=str(enhanced))
    before = dict(counts)
    _finish(rec, out=str(out), voice_file=str(enhanced))
    order = ["voice", "visuals", "mux"]
    for s in order[: order.index(crash)]:
        if s in counts:
            assert counts[s] == before[s], f"{s} was redone"
    assert out.is_file()


def test_changed_option_reruns_only_affected_steps(setup, tmp_path):
    proj, rec, reel = setup
    from khordegir import music as mu
    out = tmp_path / "x.mp4"
    _finish(rec, out=str(out))
    from khordegir.finish import finish
    res = finish(str(rec), out=str(out), rerender_slides=True, music=mu.make("strain", level=-30))
    m = json.loads(Path(res["manifest"]).read_text())
    assert m["steps"]["mux"].get("skipped") and not m["steps"]["music"].get("skipped")
    assert reel.calls == 1


def test_legacy_crash_without_manifest_reuses_the_crisp_mp4(setup, tmp_path):
    """take-20261219-193546: the old Finish wrote <take>.mp4 (crisp, voice) and crashed in the music mix. There is no
    manifest. Resume keeps that MP4 and runs only music + the report."""
    proj, rec, reel = setup
    from khordegir.finish import rerender
    dst = rec.with_suffix(".mp4")
    rerender(rec, dst, None, 18)  # what the old code left behind
    assert reel.calls == 1
    legacy_md5 = _md5(dst)
    shutil.rmtree(proj / ".khordegir-cache")  # even without the visuals cache
    res = _finish(rec)
    assert reel.calls == 1, "the crisp render must not be redone"
    m = json.loads(Path(res["manifest"]).read_text())
    assert m["steps"]["mux"].get("adopted") and m["steps"]["music"]["status"] == "done"
    body = Path(rec.parent / ".khordegir-jobs" / m["id"] / "body.mp4")
    assert _md5(body) == legacy_md5  # the earlier MP4 is the input of the music step
    assert Path(res["out"]) == dst and Path(res["provenance"]).is_file()


def test_cli_jobs_and_resume(setup, tmp_path, capsys, monkeypatch):
    proj, rec, reel = setup
    from khordegir import cli, music as mu
    monkeypatch.setattr(mu, "mix", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("ffmpeg music mix failed: x")))
    code = cli.main(["finish", str(rec), "--rerender", "--music", "strain", "-o", str(tmp_path / "c.mp4")])
    assert code == 4
    o = capsys.readouterr().out
    assert "stopped at step 'music'" in o and "fix:" in o
    assert cli.main(["jobs"]) == 0
    o = capsys.readouterr().out
    assert "Background music" in o and "resume:" in o
    jid = st.list_jobs()[0]["id"]
    monkeypatch.setattr(mu, "mix", REAL_MIX)
    assert cli.main(["resume", jid]) == 0
    assert reel.calls == 1 and (tmp_path / "c.mp4").is_file()
