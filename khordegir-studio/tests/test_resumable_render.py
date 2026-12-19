"""render_project is resumable per clip: a render that died at clip N keeps clips < N, a damaged clip is redone, and an
edited slide only re-renders its own clip. Needs Playwright + Chromium + ffmpeg (3 frames per clip)."""
import json
import os
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
try:
    from playwright.sync_api import sync_playwright  # type: ignore  # noqa: F401
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
pytestmark = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1" or not shutil.which("ffmpeg")
                                or not (DECK / "video.yaml").is_file(), reason="needs playwright, ffmpeg and the deck")


def _manifest(out):
    return json.loads(next((out / ".khordegir-jobs").glob("render-*.json")).read_text())


def test_render_resumes_per_clip(tmp_path, monkeypatch):
    import khordegir.render as r
    from khordegir.steps import StepFailed
    proj = tmp_path / "p"
    shutil.copytree(DECK, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings", ".khordegir-cache"))
    out = tmp_path / "out"
    kw = dict(formats=["16:9"], slide_filter=[1, 2, 3], end_frame=3, out_dir=out)
    real = r.build_ffmpeg_command
    calls, crashed = [], []

    def crashing(ff, out_path, **k):
        calls.append(Path(out_path).name.split("-", 3)[-1] if Path(out_path).name.startswith(".part-") else Path(out_path).name)
        if len(calls) == 2 and not crashed:
            crashed.append(1)
            raise RuntimeError("simulated crash in clip 2")
        return real(ff, out_path, **k)
    monkeypatch.setattr(r, "build_ffmpeg_command", crashing)
    with pytest.raises(StepFailed):
        r.render_project(proj, **kw)
    m = _manifest(out)
    st = {k: v["status"] for k, v in m["steps"].items()}
    assert list(st.values())[0] == "done" and "failed" in st.values()
    assert not list(out.glob(".part-*"))
    calls.clear()
    res = r.render_project(proj, **kw)
    assert calls == ["slide-02.mp4"]  # clips 1 and 3 (independent of the failed one) were kept
    assert len(res["rendered"]) == 3 and all(Path(x).is_file() for x in res["rendered"])
    calls.clear()
    clip3 = Path(res["rendered"][2])
    clip3.write_bytes(clip3.read_bytes()[:100])  # damaged
    r.render_project(proj, **kw)
    assert calls == [clip3.name]
    calls.clear()
    r.render_project(proj, **kw, resume=False)  # start over
    assert len(calls) == 3
