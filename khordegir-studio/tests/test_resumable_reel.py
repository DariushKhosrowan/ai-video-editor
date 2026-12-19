"""The crisp render checkpoints per beat: a render that died after some beats continues at the next beat (the finished
beats are replayed without frames so transitions match) and the result is bit-identical to an uninterrupted render.
Needs Playwright + Chromium and ffmpeg (~30 s)."""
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
pytestmark = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1" or not shutil.which("ffmpeg")
                                or not (DECK / "video.yaml").is_file(), reason="needs playwright, ffmpeg and the deck")


def _vhash(p):
    return subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-map", "0:v", "-f", "streamhash", "-hash", "md5", "-"],
                          capture_output=True, text=True, check=True).stdout


def test_per_beat_checkpoints_resume_identically(tmp_path):
    from khordegir.reel import render_reel
    proj = tmp_path / "p"
    shutil.copytree(DECK, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings", ".khordegir-cache"))
    d = {1: 0.2, 2: 0.2, 3: 0.2}
    seg = tmp_path / "seg"
    full = []
    render_reel(str(proj), start=1, end=3, out=str(tmp_path / "a.mp4"), segments=str(seg), durations=d, crf=18,
                skip_done=True, progress=lambda *a: full.append(a))
    assert full and full[-1][0] == full[-1][1] == 18 and full[-1][4] == "fps"
    (seg / "seg-002.json").unlink()                       # as if the render died in beat 2 …
    (seg / "seg-003.json").unlink(); (seg / "seg-003.mp4").unlink()
    again = []
    render_reel(str(proj), start=1, end=3, out=str(tmp_path / "b.mp4"), segments=str(seg), durations=d, crf=18,
                skip_done=True, progress=lambda *a: again.append(a))
    assert {a[5] for a in again} == {"beat 2 (2/3)", "beat 3 (3/3)"}   # beat 1 was not rendered again
    assert again[0][0] > 6                                              # progress starts after the kept beat
    assert _vhash(tmp_path / "a.mp4") == _vhash(tmp_path / "b.mp4")
