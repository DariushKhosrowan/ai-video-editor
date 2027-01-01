"""Timeline edits reach the finished MP4 exactly: cut ranges and a cut-off end are gone, audio stays in sync, the crop is
applied — on the as-recorded path (the session stitch) and the crisp path (the slides muxed with the voice).

Each test take has a white flash on screen together with a 1 kHz beep; after the edits both must land at the same,
predicted program time, and the video and audio streams must be as long as the edited program.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from khordegir import finish, timeline_edits as te

needs_ff = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg not installed")


def _take(path: Path, dur: float, flash: float):
    """A 320×180 take: black with one white 0.2 s flash at ``flash`` s and a 1 kHz beep at the same moment."""
    subprocess.run(["ffmpeg", "-v", "error", "-y",
                    "-f", "lavfi", "-i", f"color=c=black:s=320x180:r=30:d={dur},"
                                         f"drawbox=x=0:y=0:w=iw:h=ih:color=white:t=fill:enable='between(t,{flash},{flash + 0.2})'",
                    "-f", "lavfi", "-i", f"aevalsrc='if(between(t,{flash},{flash + 0.2}),0.8*sin(2*PI*1000*t),0)':s=48000:d={dur}",
                    "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(path)],
                   check=True)


def _probe(f: Path):
    out = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height,duration",
                                     "-of", "json", str(f)], capture_output=True, text=True, check=True).stdout)
    st = {s["codec_type"]: s for s in out["streams"]}
    return float(out["format"]["duration"]), st


def _flashes(f: Path):
    """Times where the picture turns white (start of each flash)."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-vf", "scale=64:36,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-",
                        "-an", "-f", "null", "-"], capture_output=True, text=True, check=True).stdout
    times, bright, t = [], False, None
    for line in r.splitlines():
        m = re.search(r"pts_time:([\d.]+)", line)
        if m:
            t = float(m.group(1))
        m = re.search(r"YAVG=([\d.]+)", line)
        if m and t is not None:
            on = float(m.group(1)) > 128
            if on and not bright:
                times.append(t)
            bright = on
    return times


def _beeps(f: Path):
    """Times where a beep starts (the end of each silence)."""
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", str(f), "-vn", "-af", "silencedetect=n=-30dB:d=0.05", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    end = _probe(f)[0]
    return [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r) if float(x) < end - 0.1]  # not the silence up to the end


@pytest.fixture()
def session(tmp_path):
    rec = tmp_path / "recordings"; rec.mkdir()
    _take(rec / "s-p1.mp4", 4.0, 1.0)   # flash + beep at 1.0 s of part 1
    _take(rec / "s-p2.mp4", 4.0, 0.5)   # flash + beep at 0.5 s of part 2 (4.5 s into the program)
    sess = {"name": "s", "segments": [{"name": "s-p1.mp4", "duration": 4.0, "keep": None},
                                      {"name": "s-p2.mp4", "duration": 4.0, "keep": None}], "flags": []}
    sf = rec / "s.session.json"
    sf.write_text(json.dumps(sess), encoding="utf-8")
    return sf, sess


def _save(sf: Path, sess, edits):
    sess = dict(sess, edits=edits)
    sf.write_text(json.dumps(sess), encoding="utf-8")
    return sess


@needs_ff
def test_cut_range_and_cut_off_end_export_the_right_length_in_sync(session):
    sf, sess = session
    e = te.empty(te.parts_of(sess))
    e = te.cut_range(e, 2.0, 3.0)            # remove 1 s in part 1 (no flash there)
    e = te.trim_to(e, te.total(e) - 2.5, "end")  # cut off the last 2.5 s of the video
    assert te.total(e) == 4.5
    _save(sf, sess, e)
    res = finish.finish(str(sf), check_picture=False)
    out = Path(res["out"])
    assert out.name == "s-final.mp4" and out.is_file()
    dur, st = _probe(out)
    assert dur == pytest.approx(4.5, abs=0.08)
    assert float(st["video"]["duration"]) == pytest.approx(4.5, abs=0.08)
    assert float(st["audio"]["duration"]) == pytest.approx(float(st["video"]["duration"]), abs=0.06)  # A/V same length
    fl, bp = _flashes(out), _beeps(out)
    # part 1's flash stays at 1.0 s; part 2's moves from 4.5 s to 3.5 s (1 s cut before it)
    assert fl == pytest.approx([1.0, 3.5], abs=0.05)
    assert bp == pytest.approx([1.0, 3.5], abs=0.05)
    assert all(abs(a - b) <= 1 / 30 + 0.01 for a, b in zip(fl, bp))  # picture and sound still together
    side = json.loads(out.with_name("s-final.beats.json").read_text(encoding="utf-8"))
    assert side["timelineEdits"] is True and side["duration"] == pytest.approx(4.5, abs=1e-3)


@needs_ff
def test_split_and_delete_the_end_then_crop_9_16(session):
    sf, sess = session
    e = te.empty(te.parts_of(sess))
    e = te.split(e, 6.0)                     # S at 6 s …
    e = te.delete_clip(e, 2)                 # … Delete the last piece (the last 2 s)
    e = te.set_crop(e, te.crop_preset("9:16"))
    _save(sf, sess, e)
    res = finish.finish(str(sf), check_picture=False)
    dur, st = _probe(Path(res["out"]))
    assert dur == pytest.approx(6.0, abs=0.08)
    assert (st["video"]["width"], st["video"]["height"]) == (606, 1080)
    assert float(st["audio"]["duration"]) == pytest.approx(float(st["video"]["duration"]), abs=0.06)
    assert _flashes(Path(res["out"])) == pytest.approx([1.0, 4.5], abs=0.05)


@needs_ff
def test_crop_only_keeps_the_length_and_sets_the_size(session, tmp_path):
    sf, sess = session
    _save(sf, sess, te.set_crop(te.empty(te.parts_of(sess)), {"x": 100, "y": 50, "w": 1000, "h": 500}))
    assert finish.session_plan(json.loads(sf.read_text())) == finish.session_plan(sess)  # the parts are joined as before
    r = finish.stitch_session(sf, tmp_path / "c.mp4")
    dur, st = _probe(tmp_path / "c.mp4")
    assert (st["video"]["width"], st["video"]["height"]) == (1000, 500)
    assert dur == pytest.approx(8.0, abs=0.08) and r["crop"] == {"x": 100, "y": 50, "w": 1000, "h": 500}


@needs_ff
def test_old_session_without_edits_exports_as_before(session, tmp_path):
    sf, sess = session
    r = finish.stitch_session(sf, tmp_path / "old.mp4")
    dur, st = _probe(tmp_path / "old.mp4")
    assert (st["video"]["width"], st["video"]["height"]) == (1920, 1080)
    assert dur == pytest.approx(8.0, abs=0.08) and "crop" not in r and "timeline_clips" not in r


@needs_ff
def test_crisp_mux_applies_the_crop(tmp_path):
    """The crisp path (slides re-rendered at 1920×1080, then muxed with the voice) crops at the mux."""
    vis, voice = tmp_path / "visuals.mp4", tmp_path / "take.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=1920x1080:r=30:d=2", "-c:v", "libx264",
                    "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(vis)], check=True)
    _take(voice, 2.0, 0.5)
    out = finish.mux_visuals(vis, voice, tmp_path / "out.mp4", crop=te.crop_preset("1:1"))
    dur, st = _probe(out)
    assert (st["video"]["width"], st["video"]["height"]) == (1080, 1080)
    assert "audio" in st and dur == pytest.approx(2.0, abs=0.08)


def test_finish_job_options_carry_the_crop_so_a_changed_crop_reruns(session):
    """The step cache key (options) changes with the crop, so a re-export after a new crop never reuses the old MP4."""
    sf, sess = session
    _save(sf, sess, te.set_crop(te.empty(te.parts_of(sess)), te.crop_preset("1:1")))
    fj = finish.finish_job(sf, out=None, rerender_slides=False, pdir=None, crf=18, watermark=None, voice=None, log=None,
                           music=None, vf=None, vf_lufs=None, auto_crisp=False, check_picture=False, has_pic=True)
    fj.build(False, {})
    assert fj.job.steps["stitch"].options["crop"] == {"x": 420, "y": 0, "w": 1080, "h": 1080, "aspect": "1:1"}


@needs_ff
def test_merged_beats_follow_the_edits(session, tmp_path):
    """The merged beat sidecar (what the crisp re-render times the slides by) is on the edited clock: a clip that starts
    mid-beat opens on that beat, cut beats are gone."""
    sf, sess = session
    rec = sf.parent
    (rec / "s-p1.beats.json").write_text(json.dumps({"duration": 4, "events": [{"t": 0, "beat": 1}, {"t": 2.5, "beat": 2}]}))
    (rec / "s-p2.beats.json").write_text(json.dumps({"duration": 4, "events": [{"t": 0, "beat": 3}, {"t": 1, "beat": 4}]}))
    e = te.cut_range(te.empty(te.parts_of(sess)), 1.0, 3.0)   # p1 0–1 (beat 1), p1 3–4 (beat 2 from its middle), p2 whole
    _save(sf, sess, e)
    finish.stitch_session(sf, tmp_path / "b.mp4", audio_only=True)
    side = json.loads((tmp_path / "b.beats.json").read_text())
    assert [(ev["t"], ev["beat"]) for ev in side["events"]] == [(0.0, 1), (1.0, 2), (2.0, 3), (3.0, 4)]
    assert side["duration"] == pytest.approx(6.0) and side["timelineEdits"] is True
