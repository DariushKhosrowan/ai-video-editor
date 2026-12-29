"""Streaming encodes never hang on the encoder's pipes (khordegir/ffstream.py, used by render.py and reel.py).

The hang this guards: render.py opened ffmpeg with ``stderr=PIPE`` and read it only after ``wait()``. On a busy
machine ffmpeg's progress lines filled the 64 KiB pipe, ffmpeg blocked writing stderr, and both processes stalled
(ffmpeg in pipe_write, Python in stdin.write / wait) — typically after the clip was fully encoded. The fake encoders
below write far more than a pipe buffer to stderr before, while and after they read their frames."""
from __future__ import annotations

import inspect
import os
import shutil
import stat
import subprocess
import sys
import textwrap
import threading
import time
from pathlib import Path

import pytest

from khordegir import ffstream as F
from khordegir import render as R

ROOT = Path(__file__).resolve().parents[1]

# Like a chatty ffmpeg: ~300 KB of stderr before reading stdin, a line per 64 KiB read, ~300 KB of "stats" at EOF.
CHATTY = (
    "import sys\n"
    "for i in range(4000): sys.stderr.write('frame=%05d fps=30 q=23.0 size=1kB time=00:00:00 bitrate=1kbits/s\\n' % i)\n"
    "sys.stderr.flush()\n"
    "n = 0\n"
    "while True:\n"
    "    b = sys.stdin.buffer.read(65536)\n"
    "    if not b: break\n"
    "    n += len(b)\n"
    "    sys.stderr.write('frame progress %d\\n' % n)\n"
    "for i in range(4000): sys.stderr.write('[libx264] final stats line %05d ................................\\n' % i)\n"
    "sys.stderr.write('read %d bytes\\n' % n)\n"
)
TOTAL = 64 * 65536


def _child(code: str, stderr=subprocess.PIPE) -> subprocess.Popen:
    return subprocess.Popen([sys.executable, "-c", code], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=stderr)


def _alive(p: subprocess.Popen) -> bool:
    return p.poll() is None


# ------------------------------------------------------------------------------------------------ the bug itself
def _old_way(limit: float) -> bool:
    """What render.py did: write frames, close stdin, wait() — stderr read only afterwards. True = finished."""
    p = _child(CHATTY)
    done = threading.Event()

    def run() -> None:
        try:
            for _ in range(64):
                p.stdin.write(b"\0" * 65536)
            p.stdin.close()
            p.wait()
            done.set()
        except (BrokenPipeError, ValueError, OSError):
            pass
    threading.Thread(target=run, daemon=True).start()
    ok = done.wait(limit)
    p.kill()
    p.wait()
    return ok


def test_the_fake_encoder_really_hangs_the_old_way():
    # guards the test itself: CHATTY fills the pipe, so a reader that waits before draining blocks for ever
    assert not _old_way(3)


def test_stream_with_a_chatty_encoder_finishes_and_keeps_the_error_tail():
    p = _child(CHATTY)
    t0 = time.monotonic()
    with F.FfmpegStream(p, label="ffmpeg (x.mp4)", stall=20, finish_timeout=20) as fs:
        for _ in range(64):
            fs.write(b"\0" * 65536)
        assert fs.finish() == 0
    assert time.monotonic() - t0 < 20
    txt = fs.stderr()
    assert txt.endswith("read %d bytes\n" % TOTAL)
    assert len(txt.encode()) <= 65536   # only the tail is kept


def test_stderr_drain_alone_keeps_the_tail():
    p = _child(CHATTY)
    d = R.StderrDrain(p.stderr)         # still importable from render (re-exported)
    for _ in range(64):
        p.stdin.write(b"\0" * 65536)
    p.stdin.close()
    assert p.wait(timeout=20) == 0
    assert d.text().endswith("read %d bytes\n" % TOTAL)


# ------------------------------------------------------------------------------------------------ failures
def test_encoder_that_dies_mid_stream_raises_with_its_own_words():
    code = (
        "import sys\n"
        "sys.stdin.buffer.read(65536)\n"
        "sys.stderr.write('x' * 200000 + '\\n')\n"
        "sys.stderr.write('Error while encoding: fake encoder broke\\n')\n"
        "sys.exit(3)\n"
    )
    p = _child(code)
    with pytest.raises(F.FfmpegError) as ei:
        with F.FfmpegStream(p, label="ffmpeg (x.mp4)", stall=20, finish_timeout=20) as fs:
            for _ in range(200):          # far more than the pipe holds: a write fails once it exited
                fs.write(b"\0" * 65536)
            fs.finish()
    e = ei.value
    assert e.code == 3 and e.reason == "failed"
    assert "fake encoder broke" in str(e) and "ffmpeg (x.mp4)" in str(e) and "code 3" in str(e)
    assert not isinstance(e, BrokenPipeError)
    assert not _alive(p)


def test_nonzero_exit_after_the_last_frame_is_an_error():
    p = _child("import sys\nsys.stdin.buffer.read()\nsys.stderr.write('moov atom not written\\n')\nsys.exit(1)\n")
    with F.FfmpegStream(p, label="ffmpeg (y.mp4)") as fs:
        fs.write(b"\0" * 1000)
        with pytest.raises(F.FfmpegError) as ei:
            fs.finish()
    assert ei.value.code == 1 and "moov atom not written" in str(ei.value) and "after the last frame" in str(ei.value)


def test_an_encoder_that_stops_reading_is_killed_as_stalled():
    p = _child("import time\ntime.sleep(600)\n")
    t0 = time.monotonic()
    with pytest.raises(F.FfmpegError) as ei:
        with F.FfmpegStream(p, label="ffmpeg (z.mp4)", stall=1.0, finish_timeout=5) as fs:
            for _ in range(100):          # the pipe fills after ~64 KiB: the next write blocks until the watchdog
                fs.write(b"\0" * 65536)
            fs.finish()
    assert time.monotonic() - t0 < 30
    e = ei.value
    assert e.reason == "stalled" and "stopped taking frames" in str(e) and F.STALL_ENV in str(e)
    assert getattr(e, "hint", "")
    assert not _alive(p)


def test_an_encoder_that_never_exits_after_eof_times_out():
    p = _child("import sys, time\nsys.stdin.buffer.read()\ntime.sleep(600)\n")
    with F.FfmpegStream(p, label="ffmpeg (w.mp4)", finish_timeout=1.0) as fs:
        fs.write(b"\0" * 1000)
        t0 = time.monotonic()
        with pytest.raises(F.FfmpegError) as ei:
            fs.finish()
    assert time.monotonic() - t0 < 20
    assert ei.value.reason == "timeout" and F.FINISH_ENV in str(ei.value)
    assert not _alive(p)


def test_an_exception_while_streaming_kills_and_reaps_the_encoder():
    p = _child(CHATTY)
    with pytest.raises(KeyError):
        with F.FfmpegStream(p) as fs:
            fs.write(b"\0" * 65536)
            raise KeyError("page.evaluate failed")
    assert p.returncode is not None   # reaped, not left encoding into the output file


def test_env_secs_and_quiet():
    assert F.env_secs("KHORDEGIR_TEST_UNSET_XYZ", 7.0) == 7.0
    os.environ["KHORDEGIR_TEST_SECS_XYZ"] = "bad"
    try:
        assert F.env_secs("KHORDEGIR_TEST_SECS_XYZ", 5.0) == 5.0
        os.environ["KHORDEGIR_TEST_SECS_XYZ"] = "2.5"
        assert F.env_secs("KHORDEGIR_TEST_SECS_XYZ", 5.0) == 2.5
    finally:
        del os.environ["KHORDEGIR_TEST_SECS_XYZ"]
    assert F.quiet(["ffmpeg", "-y", "out.mp4"]) == ["ffmpeg", "-hide_banner", "-nostats", "-y", "out.mp4"]
    assert F.quiet(F.quiet(["ffmpeg", "x"])) == F.quiet(["ffmpeg", "x"])


# ------------------------------------------------------------------------------------------------ wiring
def test_render_and_reel_stream_through_ffstream():
    src = inspect.getsource(R.render_project)
    assert "FfmpegStream(ff," in src and "ff.stdin.write" not in src and "ff.stderr.read()" not in src
    from khordegir import reel
    rsrc = inspect.getsource(reel)
    assert "FfmpegStream(" in rsrc and "stderr=subprocess.DEVNULL" not in rsrc and ".stdin.write(" not in rsrc
    from khordegir import presenter_composite as pc
    wsrc = inspect.getsource(pc.Writer)
    assert "FfmpegStream(" in wsrc and "stderr=subprocess.DEVNULL" not in wsrc
    cmd = R.build_ffmpeg_command("ffmpeg", Path("/tmp/x.mp4"), fps=30)
    assert cmd[:4] == ["ffmpeg", "-y", "-hide_banner", "-nostats"]   # no progress lines on stderr at all


def test_run_ffmpeg_timeout_kills_a_wedged_ffmpeg(tmp_path):
    from khordegir import steps
    fake = tmp_path / "ffmpeg"
    fake.write_text(f"#!{sys.executable}\nimport time\ntime.sleep(600)\n")
    fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
    t0 = time.monotonic()
    with pytest.raises(subprocess.TimeoutExpired):
        steps.run_ffmpeg([str(fake), "-i", "x", str(tmp_path / "o.mp4")], timeout=1.0)
    assert time.monotonic() - t0 < 20


# ------------------------------------------------------------------------------------------------ end to end
try:
    from playwright.sync_api import sync_playwright  # type: ignore  # noqa: F401
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
_E2E = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1" or not shutil.which("ffmpeg"),
                          reason="needs playwright and ffmpeg")

# A fake ffmpeg on PATH: probes (no image2pipe input) go to the real one; a streaming encode writes ~1 MB of stderr
# before, during and after reading its frames, then encodes them with the real one (or fails on demand).
FAKE = textwrap.dedent('''\
    #!{py}
    import os, sys
    argv = sys.argv[1:]
    if "pipe:0" not in argv:
        os.execv({real!r}, [{real!r}] + argv)
    w = sys.stderr.write
    for i in range(5000): w("frame=%05d fps=1.0 q=23.0 size=1kB time=00:00:00 bitrate=1kbits/s speed=0.01x\\n" % i)
    data = bytearray()
    while True:
        b = sys.stdin.buffer.read(65536)
        if not b: break
        data += b
        w("frame progress %d\\n" % len(data))
        if os.environ.get("KH_FAKE_FFMPEG_FAIL"):
            w("Error while encoding: fake encoder broke\\n")
            sys.exit(5)
    for i in range(5000): w("[libx264 @ 0x1] final stats line %05d ................................\\n" % i)
    import subprocess
    sys.exit(subprocess.run([{real!r}] + argv, input=bytes(data), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode)
''')


def _fake_ffmpeg(tmp_path: Path, monkeypatch) -> None:
    real = shutil.which("ffmpeg")
    bindir = tmp_path / "bin"
    bindir.mkdir()
    f = bindir / "ffmpeg"
    f.write_text(FAKE.format(py=sys.executable, real=real))
    f.chmod(f.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("PATH", f"{bindir}{os.pathsep}{os.environ['PATH']}")


def _smoke(tmp_path: Path) -> Path:
    proj = tmp_path / "history-stage-smoke"
    shutil.copytree(ROOT / "examples" / "history-stage-smoke", proj)
    return proj


def _run_bounded(fn, limit: float):
    box: dict = {}

    def run() -> None:
        try:
            box["res"] = fn()
        except BaseException as e:  # noqa: BLE001
            box["err"] = e
    t = threading.Thread(target=run, daemon=True)
    t.start()
    t.join(limit)
    assert not t.is_alive(), f"render did not finish within {limit:.0f} s (stderr pipe hang?)"
    if "err" in box:
        raise box["err"]
    return box["res"]


@_E2E
def test_render_project_with_a_chatty_encoder_does_not_hang(tmp_path, monkeypatch):
    _fake_ffmpeg(tmp_path, monkeypatch)
    proj = _smoke(tmp_path)
    out = tmp_path / "out"
    res = _run_bounded(lambda: R.render_project(proj, formats=["16:9"], slide_filter=[1], end_frame=4, out_dir=out,
                                                fps=30), 240)
    clip = Path(res["rendered"][0])
    assert clip.is_file() and clip.stat().st_size > 0


@_E2E
def test_render_project_reports_the_encoder_error(tmp_path, monkeypatch):
    from khordegir.steps import StepFailed
    _fake_ffmpeg(tmp_path, monkeypatch)
    monkeypatch.setenv("KH_FAKE_FFMPEG_FAIL", "1")
    proj = _smoke(tmp_path)
    out = tmp_path / "out"
    with pytest.raises((StepFailed, F.FfmpegError)) as ei:
        _run_bounded(lambda: R.render_project(proj, formats=["16:9"], slide_filter=[1], end_frame=40, out_dir=out,
                                              fps=30), 240)
    assert "fake encoder broke" in str(ei.value) or "fake encoder broke" in repr(getattr(ei.value, "__cause__", ""))
