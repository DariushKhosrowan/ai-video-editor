"""Presenter Studio on Export: a take with <take>.camera.* + <take>.presenter.json gets a resumable "presenter" step
after the crisp slides (high-quality cutout composited on them); mux takes its picture. Without the matting model, or
when it fails, the live-quality matte is used and the reason is reported. Needs ffmpeg; the reel renderer is stubbed."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg not installed")

DUR = 2


def _ff(*a):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)


class Reel:
    def __init__(self):
        self.calls = 0

    def __call__(self, project_dir, *, start=1, end=None, out=None, durations=None, crf=21, **kw):
        self.calls += 1
        total = round(sum(durations.values()), 3)
        _ff("-f", "lavfi", "-i", f"color=c=navy:s=320x180:r=30:d={total}", "-c:v", "libx264", "-preset", "ultrafast",
            "-pix_fmt", "yuv420p", str(out))
        return {"out": out}


@pytest.fixture
def take(tmp_path, monkeypatch):
    import khordegir.reel as reel
    from khordegir import presenter_composite as pc
    monkeypatch.setattr(reel, "render_reel", Reel())
    monkeypatch.setattr(pc, "load_model", lambda use, log: None)  # never download the model in tests
    from khordegir import presenter_ml as pml

    def _no_mp(*a, **k):
        raise RuntimeError("mediapipe not installed (test)")
    monkeypatch.setattr(pml, "MediaPipeModel", _no_mp)            # these tests are about the step: the key matte
    proj = tmp_path / "proj"
    proj.mkdir()
    (proj / "video.yaml").write_text("title: Presenter export\nslides: []\n")
    recs = proj / "recordings"
    recs.mkdir()
    rec = recs / "take-p.webm"
    _ff("-f", "lavfi", "-i", f"sine=f=220:d={DUR}", "-c:a", "libopus", str(rec))
    rec.with_name("take-p.beats.json").write_text(json.dumps(
        {"version": 2, "duration": DUR, "events": [{"t": 0, "beat": 1}], "project": str(proj), "source": "voice", "width": 0, "height": 0}))
    # a dark "person" box on an off-white wall
    _ff("-f", "lavfi", "-i", f"color=c=0xeeeae4:s=320x180:r=30:d={DUR}", "-vf", "drawbox=x=120:y=40:w=80:h=140:color=0x553322:t=fill",
        "-c:v", "libvpx", "-b:v", "1M", str(rec.with_name("take-p.camera.webm")))
    rec.with_name("take-p.presenter.json").write_text(json.dumps(
        {"version": 1, "camera": "take-p.camera.webm", "offset": 0, "enabled": True,
         "events": [{"t": 0, "enabled": True, "layout": "full", "look": "neutral"}]}))
    return proj, rec


def _finish(rec, **kw):
    from khordegir.finish import finish
    return finish(str(rec), rerender_slides=True, **kw)


def _frame_mean(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "1", "-i", str(p), "-frames:v", "1", "-s", "32x18", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return sum(raw) / len(raw)


def test_presenter_inputs(take):
    from khordegir.finish import presenter_inputs
    proj, rec = take
    assert presenter_inputs(rec) == (rec.with_name("take-p.presenter.json"), rec.with_name("take-p.camera.webm"))
    side = rec.with_name("take-p.presenter.json")
    side.write_text(json.dumps({"enabled": False, "camera": "take-p.camera.webm"}))
    assert presenter_inputs(rec) is None  # cutout switched off for the take
    side.unlink()
    assert presenter_inputs(rec) is None  # no camera recorded


def test_export_runs_presenter_step_after_crisp_slides(take, monkeypatch):
    from khordegir import finish as fin
    proj, rec = take
    seen = {}
    real = fin.mux_visuals
    monkeypatch.setattr(fin, "mux_visuals", lambda video, *a, **k: (seen.setdefault("video", Path(video)), real(video, *a, **k))[1])
    logs = []
    r = _finish(rec, log=logs.append)
    assert r["presenter"]["matte"].startswith("key") and r["presenter"]["camera"] == "take-p.camera.webm"
    assert seen["video"].name == "presenter.mp4"  # mux took the composited picture, not the bare slides
    assert Path(r["out"]).is_file()
    assert _frame_mean(r["out"]) > _frame_mean(r["visuals"]) + 20  # the Neutral backdrop + presenter, not the navy slide
    man = json.loads(Path(r["manifest"]).read_text())
    assert man["steps"]["presenter"]["status"] == "done"
    assert any("presenter: matte" in m for m in logs)


def test_model_failure_falls_back_to_live_matte(take, monkeypatch):
    from khordegir import presenter_composite as pc

    class Broken:
        provider = "cpu"

        def __call__(self, frame):
            raise RuntimeError("onnx session exploded")
    monkeypatch.setattr(pc, "load_model", lambda use, log: Broken() if use else None)
    proj, rec = take
    logs = []
    r = _finish(rec, log=logs.append)
    assert "exploded" in r["presenter"]["fallback"] and r["presenter"]["matte"].startswith("key")
    assert any("falling back to the live-quality matte" in m for m in logs)


def test_crash_in_mux_resumes_without_redoing_the_cutout(take, monkeypatch):
    from khordegir import finish as fin
    from khordegir import presenter_composite as pc
    proj, rec = take
    n = {"render": 0}
    real_render = pc.render_take
    monkeypatch.setattr(pc, "render_take", lambda *a, **k: (n.__setitem__("render", n["render"] + 1), real_render(*a, **k))[1])
    real_mux = fin.mux_visuals
    monkeypatch.setattr(fin, "mux_visuals", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("ffmpeg mux failed: x")))
    with pytest.raises(Exception):
        _finish(rec)
    assert n["render"] == 1
    monkeypatch.setattr(fin, "mux_visuals", real_mux)
    r = _finish(rec)
    assert n["render"] == 1 and Path(r["out"]).is_file()  # the presenter step was reused, not re-rendered


def test_export_uses_the_live_person_model_and_the_room_look(take, monkeypatch):
    """Export parity: with the person model available the export takes the live engine's path (presenter_ml) and his
    real room, blurred, is behind him (Blur background) — not the virtual set, not the key."""
    import numpy as np
    from khordegir import matting as mt
    from khordegir import presenter_ml as pml
    proj, rec = take

    class FakeMP:
        model, kind, provider = "landscape", "test", "test"

        def __init__(self, *a, **k):
            pass

        def __call__(self, frame):   # the drawn box is the person (120..200 × 40..180 of 320×180)
            h, w = frame.shape[:2]
            m = np.zeros((h, w), np.float32)
            m[int(h * 40 / 180):, int(w * 120 / 320):int(w * 200 / 320)] = 1
            return mt.resize(m, 256, 144)
    monkeypatch.setattr(pml, "MediaPipeModel", FakeMP)
    rec.with_name("take-p.presenter.json").write_text(json.dumps(
        {"version": 1, "camera": "take-p.camera.webm", "offset": 0, "enabled": True,
         "events": [{"t": 0, "enabled": True, "layout": "full", "look": "blur-room", "bg": "room-blur"}]}))
    logs = []
    r = _finish(rec, log=logs.append)
    assert r["presenter"]["engine"] == "mediapipe" and r["presenter"]["matte"].startswith("person model")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "1", "-i", str(r["out"]), "-frames:v", "1", "-s", "64x36", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    img = np.frombuffer(raw, np.uint8).reshape(36, 64, 3).astype(np.float32)
    # the off-white wall of his room fills the frame edges (blurred room), the brown box (him) is in the middle
    assert img[:, :4].mean() > 180 and img[:, -4:].mean() > 180
    mid = img[12:36, 26:38]
    assert mid.mean() < 140, mid.mean()
