"""Vibe music played by the Studio SERVER straight into a chosen PipeWire / PulseAudio sink — the fallback for the
Studio's 🎧 vibe music when the page itself can't reach the output the user picked:

* the browser has no ``setSinkId`` (Firefox), or
* the chosen output is a sink the browser does not list (e.g. "Laptop speakers" made by ``audio_out`` while the jack
  is in use and the browser's device list has not caught up), or ``setSinkId`` refused it.

Same controls as the page player (play / pause with fades, next track with a crossfade, volume, duck while speaking);
the page drives it through ``POST /live/vibe/server`` and pings it while it plays — with no ping for 30 s (page
closed, crashed) it fades out by itself.

Never in the take: this only WRITES to a playback sink (``pacat --playback`` / ``pw-cat --playback``). The recording
is the microphone source alone (the browser's getUserMedia track, or the desktop recorder's Pulse *source*), never a
sink monitor. The only way in is acoustic — loudspeakers near the mic — hence the Studio's headphones hint.

Pipeline: ``ffmpeg -stream_loop -1`` decodes the track to 48 kHz s16 stereo → Python applies fade × duck × volume
(numpy when present, else the array module) and mixes the two decoders during a crossfade → the player process.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import threading
import time
from array import array
from pathlib import Path
from typing import Any, Callable, Dict, IO, List, Optional

try:  # pragma: no cover - optional speed-up
    import numpy as _np  # type: ignore
except ImportError:  # pragma: no cover
    _np = None

RATE, CH = 48000, 2
CHUNK = 960                      # frames per step (20 ms)
DUCK_DB = -10.0                  # the same as vibe-music.js
WATCHDOG_S = 30.0


def _clamp(v: float, a: float, b: float) -> float:
    return max(a, min(b, v))


def lin_vol(volume: float) -> float:
    return (_clamp(float(volume or 0), 0, 100) / 100.0) ** 2  # the page's slider curve


def player_cmd(sink: str) -> Optional[List[str]]:
    """The playback process for ``sink`` ('' = the system default output)."""
    if shutil.which("pacat"):
        return ["pacat", "--playback", "--format=s16le", f"--rate={RATE}", f"--channels={CH}", "--latency-msec=60",
                "--client-name=Khordegir Studio", "--stream-name=Vibe music"] + ([f"--device={sink}"] if sink else [])
    if shutil.which("pw-cat"):
        return ["pw-cat", "--playback", "--format", "s16", "--rate", str(RATE), "--channels", str(CH)] + (["--target", sink] if sink else []) + ["-"]
    return None


def available() -> Dict[str, Any]:
    return {"ffmpeg": bool(shutil.which("ffmpeg")), "player": (player_cmd("") or [None])[0]}


class _Decoder:
    def __init__(self, path: str, spawn: Callable[..., Any], start: float = 0.0):
        self.path, self.spawn = path, spawn
        # start > 0: resume the track there (a recording continued from a flag); the loop after it starts at 0
        self.proc = spawn(path, start) if start > 0 else spawn(path)

    def read(self, nbytes: int) -> bytes:
        buf = b""
        for _ in range(3):
            got = self.proc.stdout.read(nbytes - len(buf)) if self.proc else b""
            buf += got or b""
            if len(buf) >= nbytes:
                return buf
            self.close()                  # ended / died: start the (looping) decode again
            self.proc = self.spawn(self.path)
        return buf + b"\0" * (nbytes - len(buf))

    def close(self) -> None:
        p, self.proc = self.proc, None
        if p is not None:
            try:
                p.kill()
            except Exception:
                pass


# Even volume (the page player does the same in Web Audio): a track's loud passages are brought down to one steady level
# (dynaudnorm: 0.5 s windows, at most +12 dB, peaks to -6 dBFS) and a limiter catches what is left. KHORDEGIR_VIBE_EVEN=0 off.
EVEN_VOLUME_AF = ([] if os.environ.get("KHORDEGIR_VIBE_EVEN") == "0"
                  else ["-af", "dynaudnorm=f=500:g=15:m=4:p=0.5,alimiter=limit=0.6:attack=5:release=200:level=false"])


def _spawn_ffmpeg(path: str, start: float = 0.0) -> Any:
    ss = ["-ss", f"{start:.3f}"] if start > 0 else []
    return subprocess.Popen([shutil.which("ffmpeg") or "ffmpeg", "-v", "error", "-nostdin", "-stream_loop", "-1", *ss, "-i", path,
                             *EVEN_VOLUME_AF, "-f", "s16le", "-ar", str(RATE), "-ac", str(CH), "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)


def _spawn_player(sink: str) -> Any:
    cmd = player_cmd(sink)
    if not cmd:
        raise RuntimeError("no player for the server fallback: install pulseaudio-utils (pacat) or pipewire (pw-cat)")
    return subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# ---------------------------------------------------------------- one-shot clips (Studio sound output, server path)
CLIP_MAX = 8 * 1024 * 1024


def _spawn_clip_decoder(path: str) -> Any:
    return subprocess.Popen([shutil.which("ffmpeg") or "ffmpeg", "-v", "error", "-nostdin", "-i", path,
                             "-f", "s16le", "-ar", str(RATE), "-ac", str(CH), "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)


def play_clip(data: bytes, sink: str = "", spawn_decoder: Callable[[str], Any] = _spawn_clip_decoder,
              spawn_player: Callable[[str], Any] = _spawn_player, wait: bool = False) -> Dict[str, Any]:
    """Play a short sound (a pronunciation, a Word Play sound, a preview) on ``sink`` from the server — for a page that
    can't send sound to that output itself (no setSinkId, e.g. Firefox; or a sink the browser does not list, like the
    "Laptop speakers" the jack hides). ffmpeg decodes it → pacat / pw-cat into that playback sink."""
    import os
    import tempfile
    if not data or len(data) > CLIP_MAX:
        return {"ok": False, "error": "no sound / too long"}
    from .audio_out import valid_sink  # a playback sink only (the check lives with the sink listing)
    if not valid_sink(sink):
        return {"ok": False, "error": "not a playback output"}
    if not (shutil.which("ffmpeg") or spawn_decoder is not _spawn_clip_decoder) or (player_cmd(sink) is None and spawn_player is _spawn_player):
        return {"ok": False, "error": "the Studio can't play sound itself here (needs ffmpeg and pacat / pw-cat)"}
    fd, path = tempfile.mkstemp(prefix="khordegir-clip-", suffix=".audio")
    with os.fdopen(fd, "wb") as f:
        f.write(data)

    def run() -> None:
        dec = pl = None
        try:
            dec = spawn_decoder(path)
            pl = spawn_player(sink)
            while True:
                b = dec.stdout.read(CHUNK * CH * 2 * 5)
                if not b:
                    break
                pl.stdin.write(b)
            pl.stdin.close()
            pl.wait(timeout=30)
        except Exception:  # noqa: BLE001 — a clip that can't play is just silent
            pass
        finally:
            for p in (dec, pl):
                try:
                    if p is not None and p.poll() is None:
                        p.kill()
                except Exception:  # noqa: BLE001
                    pass
            try:
                os.unlink(path)
            except OSError:
                pass
    if wait:
        run()
    else:
        threading.Thread(target=run, daemon=True, name="khordegir-clip").start()
    return {"ok": True, "sink": sink}


def _scale(data: bytes, g: float, other: Optional[bytes] = None, g2: float = 0.0) -> bytes:
    if _np is not None:  # pragma: no cover - exercised where numpy is installed
        a = _np.frombuffer(data, dtype=_np.int16).astype(_np.float32) * g
        if other is not None:
            a += _np.frombuffer(other, dtype=_np.int16).astype(_np.float32) * g2
        return _np.clip(a, -32768, 32767).astype(_np.int16).tobytes()
    a = array("h", data)
    if other is None:
        out = array("h", [int(_clamp(x * g, -32768, 32767)) for x in a])
    else:
        b = array("h", other)
        out = array("h", [int(_clamp(x * g + y * g2, -32768, 32767)) for x, y in zip(a, b)])
    return out.tobytes()


class ServerVibe:
    def __init__(self, spawn_decoder: Callable[[str], Any] = _spawn_ffmpeg, spawn_player: Callable[[str], Any] = _spawn_player,
                 clock: Callable[[], float] = time.monotonic, threaded: bool = True):
        self.spawn_decoder, self.spawn_player, self.clock = spawn_decoder, spawn_player, clock
        self.lock = threading.RLock()
        self.cv = threading.Condition(self.lock)
        self.track, self.path, self.sink = "", "", ""
        self.volume, self.fade_s, self.duck_on = 35.0, 3.0, True
        self.wanted = False
        self.g_fade, self.g_duck, self.g_vol = 0.0, 1.0, lin_vol(35)
        self.ducked = False
        self.cur: Optional[_Decoder] = None
        self.nxt: Optional[_Decoder] = None
        self.xf = 0.0
        self.xf_s = 2.0
        self.player: Any = None
        self.frames = 0
        self.pos0, self.pos_frames, self.dur = 0.0, 0, 0.0   # where in the current track: pos0 + frames since pos_frames
        self.last_ping = clock()
        self.error = ""
        self.alive = True
        self.thread: Optional[threading.Thread] = None
        self.threaded = threaded

    # ---- controls (all under the lock)
    def _ensure_player(self) -> None:
        if self.player is None:
            self.player = self.spawn_player(self.sink)

    def _close_player(self) -> None:
        p, self.player = self.player, None
        if p is not None:
            try:
                p.stdin.close()
            except Exception:
                pass
            try:
                p.kill()
            except Exception:
                pass

    def _track_dur(self, path: str) -> float:
        try:
            from .music import duration
            return float(duration(path))
        except Exception:  # noqa: BLE001 - unknown length: positions just don't wrap
            return 0.0

    def position(self) -> float:
        with self.lock:
            p = self.pos0 + (self.frames - self.pos_frames) / RATE
            return round(p % self.dur, 3) if self.dur > 0 else round(p, 3)

    def play(self, track: str, path: str, sink: str = "", at: Optional[float] = None) -> None:
        with self.lock:
            self.error = ""
            if sink != self.sink:
                self._close_player()
                self.sink = sink
            if at is not None and at >= 0:
                # resume exactly there (a recording continued from a flag): a short crossfade if it is already playing
                if self.cur is not None and self.g_fade > 0.01:
                    if self.nxt:
                        self.nxt.close()
                    self.nxt, self.xf, self.xf_s = _Decoder(path, self.spawn_decoder, float(at)), 0.0, 0.6
                else:
                    if self.cur:
                        self.cur.close()
                    self.cur = _Decoder(path, self.spawn_decoder, float(at))
                if path != self.path:
                    self.dur = self._track_dur(path)
                self.track, self.path = track, path
                self.pos0, self.pos_frames = float(at), self.frames
            elif self.cur is None or path != self.path:
                if self.cur is not None and self.g_fade > 0.01:
                    self._crossfade(track, path)
                else:
                    if self.cur:
                        self.cur.close()
                    self.cur, self.track, self.path = _Decoder(path, self.spawn_decoder), track, path
                self.dur = self._track_dur(path)
                self.pos0, self.pos_frames = 0.0, self.frames
            self.wanted = True
            self.last_ping = self.clock()
            self._ensure_player()
            self._start()
            self.cv.notify_all()

    def _crossfade(self, track: str, path: str) -> None:
        if self.nxt:
            self.nxt.close()
        self.nxt, self.xf = _Decoder(path, self.spawn_decoder), 0.0
        self.xf_s = _clamp(self.fade_s, 0.5, 4.0)
        self.track, self.path = track, path
        self.dur = self._track_dur(path)
        self.pos0, self.pos_frames = 0.0, self.frames

    def set_track(self, track: str, path: str) -> None:
        with self.lock:
            if path == self.path:
                return
            if self.cur is not None and self.wanted:
                self._crossfade(track, path)
            else:
                if self.cur:
                    self.cur.close()
                self.cur = None
                self.track, self.path = track, path

    def pause(self) -> None:
        with self.lock:
            self.wanted = False
            self.cv.notify_all()

    def set(self, volume: Optional[float] = None, fade: Optional[float] = None, duck: Optional[bool] = None) -> None:
        with self.lock:
            if volume is not None:
                self.volume = float(volume)
            if fade is not None:
                self.fade_s = float(fade)
            if duck is not None:
                self.duck_on = bool(duck)
                if not self.duck_on:
                    self.ducked = False

    def voice(self, speaking: bool) -> None:
        with self.lock:
            self.ducked = bool(speaking) and self.duck_on

    def ping(self) -> None:
        with self.lock:
            self.last_ping = self.clock()

    def stop(self) -> None:
        with self.lock:
            self.wanted = False
            self.g_fade = 0.0
            for d in (self.cur, self.nxt):
                if d:
                    d.close()
            self.cur = self.nxt = None
            self.path = ""
            self._close_player()
            self.cv.notify_all()

    def state(self) -> Dict[str, Any]:
        with self.lock:
            return {"mode": "server", "playing": self.wanted and self.cur is not None, "fading": not self.wanted and self.g_fade > 0,
                    "track": self.track, "sink": self.sink, "volume": self.volume, "ducked": self.ducked,
                    "time": round(self.frames / RATE, 2), "pos": self.position(), "dur": self.dur, "error": self.error}

    # ---- the audio loop
    def _start(self) -> None:
        if self.threaded and (self.thread is None or not self.thread.is_alive()):
            self.thread = threading.Thread(target=self._loop, name="vibe-server", daemon=True)
            self.thread.start()

    def _loop(self) -> None:  # pragma: no cover - timing loop; step() is what the tests drive
        while self.alive:
            with self.lock:
                idle = not self.wanted and self.g_fade <= 0.0
                if idle:
                    self.cv.wait(0.5)
                    continue
            try:
                self.step()
            except (BrokenPipeError, OSError, RuntimeError) as e:
                with self.lock:
                    self.error = f"vibe music (server): {e}"
                    self.wanted = False
                    self.g_fade = 0.0
                    self._close_player()

    def _ramp(self, cur: float, target: float, secs: float, dt: float) -> float:
        step = dt / max(secs, 0.02)
        return min(target, cur + step) if target > cur else max(target, cur - step)

    def step(self) -> bytes:
        """Decode, shape and write one 20 ms chunk; returns what was written (tests read it)."""
        with self.lock:
            dt = CHUNK / RATE
            if self.wanted and self.clock() - self.last_ping > WATCHDOG_S:
                self.wanted = False  # the page went away: fade out by itself
            self.g_fade = self._ramp(self.g_fade, 1.0 if self.wanted else 0.0, _clamp(self.fade_s, 0.05, 20), dt)
            self.g_duck = self._ramp(self.g_duck, 10 ** (DUCK_DB / 20) if self.ducked else 1.0, 0.12 if self.ducked else 0.8, dt)
            self.g_vol = self._ramp(self.g_vol, lin_vol(self.volume), 0.15, dt)
            if self.cur is None and self.path:
                self.cur = _Decoder(self.path, self.spawn_decoder)
            if self.cur is None:
                return b""
            g = self.g_fade * self.g_duck * self.g_vol
            n = CHUNK * CH * 2
            a = self.cur.read(n)
            if self.nxt is not None:
                self.xf = min(1.0, self.xf + dt / self.xf_s)
                b = self.nxt.read(n)
                out = _scale(a, g * (1 - self.xf), b, g * self.xf)
                if self.xf >= 1.0:
                    self.cur.close()
                    self.cur, self.nxt = self.nxt, None
            else:
                out = _scale(a, g)
            self._ensure_player()
            player = self.player
            self.frames += CHUNK
        player.stdin.write(out)  # blocks at the player's pace (outside the lock: controls stay responsive)
        return out


PLAYER: Optional[ServerVibe] = None


def player() -> ServerVibe:
    global PLAYER
    if PLAYER is None:
        PLAYER = ServerVibe()
    return PLAYER


def handle(body: Dict[str, Any], music_file: Callable[[str], Path], p: Optional[ServerVibe] = None) -> Dict[str, Any]:
    """POST /live/vibe/server {action: play|pause|set|next|voice|ping|stop|state, track, sink, volume, fade, duck, speaking}."""
    p = p or player()
    act = str(body.get("action") or "state")
    if any(k in body for k in ("volume", "fade", "duck")):
        p.set(body.get("volume"), body.get("fade"), body.get("duck"))
    if act == "play":
        track = str(body.get("track") or "")
        at = body.get("at")
        if isinstance(at, (int, float)) and not isinstance(at, bool):
            p.play(track, str(music_file(track)), str(body.get("sink") or ""), float(at))
        else:
            p.play(track, str(music_file(track)), str(body.get("sink") or ""))
    elif act == "next":
        track = str(body.get("track") or "")
        p.set_track(track, str(music_file(track)))
    elif act == "pause":
        p.pause()
    elif act == "voice":
        p.voice(bool(body.get("speaking")))
    elif act == "ping":
        p.ping()
    elif act == "stop":
        p.stop()
    return dict(p.state(), ok=True, **available())
