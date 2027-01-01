"""Streaming a child encoder (frames on its stdin) without the ways it can hang a render.

A streaming encode is two processes talking through three pipes. Each pipe the parent opens and does not service is a
place where both can block for ever:

* ``stderr=PIPE`` read only after ``wait()``: ffmpeg's progress lines fill the OS pipe buffer (64 KiB on Linux),
  ffmpeg blocks in ``write(2)`` on stderr, stops reading stdin, and the parent blocks in ``stdin.write`` — or, after
  the last frame, in ``wait()`` while ffmpeg is stuck writing its final statistics. ``StderrDrain`` reads it on a
  thread from the moment the child starts and keeps only the tail (the part an error message needs).
* an encoder that stops reading (wedged GPU driver, a filter that waits on an input that never comes): the parent's
  ``stdin.write`` blocks with no timeout. ``FfmpegStream`` runs a watchdog that kills the child when one write has
  been pending for ``stall`` seconds, so the write fails and the error says what happened.
* an encoder that never exits after stdin is closed: ``finish`` waits at most ``finish_timeout`` seconds.

Any exception between start and finish (a page error, Ctrl+C) kills and reaps the child (``with`` block / ``abort``),
so a retried step never races a stale encoder writing the same output file.

Only process plumbing lives here: what is encoded, and so the bytes of the result, is up to the command line."""
from __future__ import annotations

import os
import subprocess
import threading
import time
from typing import Any, Optional, Sequence

STALL_ENV = "KHORDEGIR_FFMPEG_STALL_SECS"     # one stdin write pending this long → the encoder is killed
FINISH_ENV = "KHORDEGIR_FFMPEG_FINISH_SECS"   # after the last frame, the encoder must exit within this long
DEFAULT_STALL = 600.0
DEFAULT_FINISH = 900.0

# ffmpeg's own progress line ("frame= … fps= … time= …"), repeated many times a second, is what fills stderr: off.
# The banner goes too. Logging options only — they never change the encoded bytes.
QUIET_ARGS = ("-hide_banner", "-nostats")


def env_secs(name: str, default: float) -> float:
    """A positive number of seconds from the environment; unset, empty, 0, or invalid → ``default``."""
    try:
        v = float(os.environ.get(name, "") or 0)
    except ValueError:
        return default
    return v if v > 0 else default


def quiet(cmd: Sequence[str]) -> list:
    """``cmd`` with ``QUIET_ARGS`` right after the binary (once)."""
    cmd = list(cmd)
    if not cmd or "-nostats" in cmd:
        return cmd
    return cmd[:1] + list(QUIET_ARGS) + cmd[1:]


class StderrDrain:
    """Reads a child's stderr pipe on a daemon thread while frames are streamed to its stdin.

    Nobody reading a ``stderr=PIPE`` means that once the OS pipe buffer (64 KiB on Linux) is full, the child blocks
    on its write, stops reading stdin, and the parent blocks on ``stdin.write`` (or ``wait``) for ever. Only the last
    ``limit`` bytes are kept (enough for the error message)."""

    def __init__(self, stream: Any, limit: int = 65536) -> None:
        self._stream = stream
        self._limit = int(limit)
        self._buf = bytearray()
        self._lock = threading.Lock()
        self._thread: Optional[threading.Thread] = None
        if stream is not None:
            self._thread = threading.Thread(target=self._run, name="ffmpeg-stderr", daemon=True)
            self._thread.start()

    def _run(self) -> None:
        try:
            while True:
                chunk = self._stream.read1(65536) if hasattr(self._stream, "read1") else self._stream.read(65536)
                if not chunk:
                    break
                if isinstance(chunk, str):
                    chunk = chunk.encode("utf-8", "replace")
                with self._lock:
                    self._buf += chunk
                    if len(self._buf) > self._limit:
                        del self._buf[: len(self._buf) - self._limit]
        except (OSError, ValueError):
            pass

    def text(self, timeout: float = 10.0) -> str:
        """What the child wrote (its last ``limit`` bytes), after it closed stderr (or ``timeout`` s)."""
        if self._thread is not None:
            self._thread.join(timeout)
        with self._lock:
            return bytes(self._buf).decode("utf-8", errors="replace")


def tail_lines(text: str, n: int = 12, width: int = 3000) -> str:
    """The last ``n`` non-empty lines of ``text`` (at most ``width`` characters): what an error message shows."""
    lines = [ln.rstrip() for ln in str(text or "").replace("\r", "\n").split("\n") if ln.strip()]
    return "\n".join(lines[-n:])[-width:]


class FfmpegError(RuntimeError):
    """A streaming encode failed: ``code`` (None when it was killed by us), ``stderr`` (the tail), ``reason``."""

    def __init__(self, message: str, *, code: Optional[int] = None, stderr: str = "", reason: str = "failed") -> None:
        super().__init__(message)
        if reason in ("stalled", "timeout"):  # steps.explain shows it as the fix
            self.hint = ("the encoder stopped responding (an overloaded or sleeping machine, or a stuck GPU driver) — "
                         "press Resume; finished clips are kept")
        self.code = code
        self.stderr = stderr
        self.reason = reason


class FfmpegStream:
    """Feed an already started encoder (``Popen`` with ``stdin=PIPE``; ``stderr=PIPE`` gives error text) safely.

    ::

        with FfmpegStream(proc, label="slide-01.mp4") as fs:
            for png in frames:
                fs.write(png)
            fs.finish()          # FfmpegError on a non-zero exit, a stall, or a timeout

    ``write`` raises ``FfmpegError`` (never a bare BrokenPipeError) when the encoder died or was killed as stalled;
    leaving the block by an exception kills and reaps the encoder."""

    def __init__(self, proc: subprocess.Popen, *, label: str = "ffmpeg", stall: Optional[float] = None,
                 finish_timeout: Optional[float] = None) -> None:
        if proc.stdin is None:
            raise ValueError("FfmpegStream needs a process started with stdin=PIPE")
        self.proc = proc
        self.label = label
        self.stall = float(stall) if stall else env_secs(STALL_ENV, DEFAULT_STALL)
        self.finish_timeout = float(finish_timeout) if finish_timeout else env_secs(FINISH_ENV, DEFAULT_FINISH)
        self.drain = StderrDrain(proc.stderr) if proc.stderr is not None else None
        self.code: Optional[int] = None
        self._why = ""                    # set when we killed it: "stalled" | "timeout" | "aborted"
        self._pending: Optional[float] = None
        self._done = threading.Event()
        self._dog = threading.Thread(target=self._watch, name="ffmpeg-watchdog", daemon=True)
        self._dog.start()

    # -------------------------------------------------------------------------------------------- watchdog
    def _watch(self) -> None:
        step = max(0.05, min(1.0, self.stall / 10.0))
        while not self._done.wait(step):
            t = self._pending
            if t is not None and time.monotonic() - t > self.stall and self.proc.poll() is None:
                self._why = "stalled"
                self._kill()
                return

    def _kill(self) -> None:
        try:
            self.proc.kill()
        except OSError:
            pass

    # -------------------------------------------------------------------------------------------- feeding
    def stderr(self, timeout: float = 10.0) -> str:
        return self.drain.text(timeout) if self.drain is not None else ""

    def write(self, data: bytes) -> None:
        self._pending = time.monotonic()
        try:
            self.proc.stdin.write(data)
        except (BrokenPipeError, ConnectionResetError, ValueError, OSError):
            self._pending = None
            self._fail_after_pipe_closed()
        self._pending = None

    def _fail_after_pipe_closed(self) -> None:
        """stdin broke: the encoder exited (or was killed as stalled). Wait for its code and raise with its words."""
        try:
            code = self.proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            self._why = self._why or "timeout"
            self._kill()
            code = self.proc.wait()
        self.code = code
        self._done.set()
        raise self._error(code, during="while frames were streamed")

    def finish(self) -> int:
        """Close stdin and wait (at most ``finish_timeout``) for a clean exit; ``FfmpegError`` otherwise."""
        self._pending = time.monotonic()  # a close that blocks counts as a stalled write too
        try:
            self.proc.stdin.close()
        except (BrokenPipeError, ConnectionResetError, OSError, ValueError):
            pass  # it exited already: its exit code says how
        self._pending = None
        try:
            code = self.proc.wait(timeout=self.finish_timeout)
        except subprocess.TimeoutExpired:
            self._why = self._why or "timeout"
            self._kill()
            code = self.proc.wait()
        self.code = code
        self._done.set()
        if code != 0 or self._why:
            raise self._error(code, during="after the last frame")
        return code

    def abort(self) -> None:
        """Kill and reap the encoder (an exception left the block); never raises."""
        self._done.set()
        if self.proc.poll() is None:
            self._why = self._why or "aborted"
            self._kill()
        for f in (self.proc.stdin,):
            try:
                if f is not None:
                    f.close()
            except (OSError, ValueError):
                pass
        try:
            self.code = self.proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            pass

    def _error(self, code: Optional[int], during: str) -> FfmpegError:
        err = self.stderr()
        tail = tail_lines(err)
        if self._why == "stalled":
            msg = (f"{self.label}: the encoder stopped taking frames for {self.stall:.0f} s {during} and was stopped "
                   f"(set {STALL_ENV} to wait longer)")
        elif self._why == "timeout":
            msg = (f"{self.label}: the encoder did not finish within {self.finish_timeout:.0f} s {during} and was "
                   f"stopped (set {FINISH_ENV} to wait longer)")
        else:
            msg = f"{self.label}: the encoder exited with code {code} {during}"
        if tail:
            msg += ":\n" + tail
        return FfmpegError(msg, code=None if self._why else code, stderr=err, reason=self._why or "failed")

    # -------------------------------------------------------------------------------------------- with
    def __enter__(self) -> "FfmpegStream":
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        if exc_type is not None or self.code is None:
            self.abort()
        self._done.set()
