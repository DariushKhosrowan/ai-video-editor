"""render.py reads ffmpeg's stderr while it streams frames (a full stderr pipe would block ffmpeg, then the render)."""
from __future__ import annotations

import inspect
import subprocess
import sys
import threading

from khordegir import render as R

# A child that, like a chatty ffmpeg, writes far more than a pipe buffer (64 KiB) to stderr before it reads its stdin.
CHILD = (
    "import sys\n"
    "for i in range(4000): sys.stderr.write('frame=%05d fps=30 q=23.0 size=1kB time=00:00:00 bitrate=1kbits/s\\n' % i)\n"
    "sys.stderr.flush()\n"
    "n = len(sys.stdin.buffer.read())\n"
    "sys.stderr.write('read %d bytes\\n' % n)\n"
)


def _stream(drain: bool) -> bool:
    p = subprocess.Popen([sys.executable, "-c", CHILD], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    d = R.StderrDrain(p.stderr) if drain else None
    done = threading.Event()

    def feed() -> None:
        try:
            for _ in range(64):
                p.stdin.write(b"\0" * 65536)
            p.stdin.close()
            done.set()
        except (BrokenPipeError, ValueError):
            pass

    t = threading.Thread(target=feed, daemon=True)
    t.start()
    ok = done.wait(20 if drain else 3)
    if not ok:
        p.kill()
    p.wait()
    if d is not None:
        txt = d.text()
        assert txt.endswith("read %d bytes\n" % (64 * 65536))
        assert len(txt.encode()) <= 65536   # only the tail is kept
    return ok


def test_streaming_does_not_hang_when_the_encoder_fills_stderr():
    assert _stream(drain=True)


def test_without_the_drain_the_same_child_blocks():
    # the failure mode the drain removes (guards the test itself: CHILD really fills the pipe)
    assert not _stream(drain=False)


def test_render_one_uses_the_drain_for_the_streaming_encode():
    src = inspect.getsource(R.render_project)
    assert "StderrDrain(ff.stderr)" in src
    assert "ff.stderr.read()" not in src
