"""Offline English reader for the Studio's 🔊 Read (read-aloud practice).

Browsers often ship only *online* speechSynthesis voices (Google, Microsoft "Online (Natural)"); where their servers
are unreachable every utterance fails with ``synthesis-failed``. This module speaks on the machine itself:

* **Piper** (``pip install piper-tts``, MIT) with the ``en_US-lessac-medium`` voice (~63 MB, CC-BY 4.0 / MIT), the
  default. The model is downloaded once into ``~/.cache/khordegir/piper/`` (``khordegir voices --install``), or dropped
  in by hand there, or pointed at with ``KHORDEGIR_PIPER_MODEL=/path/en_US-lessac-medium.onnx``.
* **espeak-ng** (robotic but tiny), when it is installed and Piper is not usable.

Synthesized audio is cached per engine+voice+rate+text in ``~/.cache/khordegir/tts/``. The live server exposes it as
``GET/POST /live/tts`` (WAV) and ``GET /live/tts/status``.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
import subprocess
import threading
import time
import urllib.request
import wave
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

VOICE = "en_US-lessac-medium"
HF_BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium"
MAX_CHARS = 1200
_lock = threading.RLock()
_voice: Dict[str, Any] = {}


class TTSUnavailable(RuntimeError):
    """No offline engine can speak (no Piper model and no espeak-ng)."""


def cache_root() -> Path:
    return Path(os.environ.get("KHORDEGIR_CACHE") or Path.home() / ".cache" / "khordegir")


def model_dir() -> Path:
    return Path(os.environ.get("KHORDEGIR_PIPER_DIR") or cache_root() / "piper")


def model_path() -> Path:
    env = os.environ.get("KHORDEGIR_PIPER_MODEL")
    return Path(env).expanduser() if env else model_dir() / f"{VOICE}.onnx"


def model_ready() -> bool:
    m = model_path()
    return m.is_file() and m.stat().st_size > 1 << 20 and Path(str(m) + ".json").is_file()


def piper_installed() -> bool:
    try:
        _piper()
        return True
    except ImportError:
        return False


def _piper():
    try:  # piper-tts >= 1.9 renamed the module; 1.2–1.8 ship it as `piper`
        import piper_tts as mod  # type: ignore
    except ImportError:
        import piper as mod  # type: ignore
    return mod


def espeak_bin() -> Optional[str]:
    return shutil.which("espeak-ng") or shutil.which("espeak")


def status() -> Dict[str, Any]:
    pi, mr, es = piper_installed(), model_ready(), espeak_bin()
    engine = "piper" if pi and mr else ("espeak-ng" if es else None)
    hint = ""
    if not engine:
        hint = ("python3 -m khordegir setup  (or by hand: .venv/bin/pip install piper-tts, then python3 -m khordegir voices --install)" if not pi
                else "python3 -m khordegir voices --install (downloads the 63 MB English voice once)")
    elif engine != "piper":
        hint = "espeak-ng is robotic — for the natural voice: python3 -m khordegir setup"
    return {"ok": bool(engine) or pi, "engine": engine or ("piper" if pi else None), "voice": VOICE if engine != "espeak-ng" else "espeak-ng en-us",
            "piper": pi, "model": str(model_path()), "model_ready": mr, "espeak": es, "can_download": pi and not mr, "hint": hint}


# ------------------------------------------------------------------ model install
def reset() -> None:
    """Forget the loaded voice (after an install, so the next Read uses the new model without a restart)."""
    import importlib
    importlib.invalidate_caches()
    with _lock:
        _voice.clear()


def install(source: Optional[str] = None, base_url: Optional[str] = None, log=print, progress=None) -> Path:
    """Put ``en_US-lessac-medium.onnx`` (+ ``.onnx.json``) in the model folder: copied from ``source`` (a folder or the
    .onnx file, for when Hugging Face is blocked) or downloaded from ``base_url`` / ``KHORDEGIR_PIPER_URL`` / HF."""
    dst = model_path()
    dst.parent.mkdir(parents=True, exist_ok=True)
    names = [f"{VOICE}.onnx.json", f"{VOICE}.onnx"]
    if source:
        src = Path(source).expanduser()
        onnx = src if src.suffix == ".onnx" else src / f"{VOICE}.onnx"
        for s, d in ((Path(str(onnx) + ".json"), Path(str(dst) + ".json")), (onnx, dst)):
            if not s.is_file():
                raise FileNotFoundError(f"missing {s}")
            shutil.copyfile(s, d)
            log(f"copied {s} -> {d}")
        return dst
    base = (base_url or os.environ.get("KHORDEGIR_PIPER_URL") or HF_BASE).rstrip("/")
    for name, d in zip(names, (Path(str(dst) + ".json"), dst)):
        tmp = d.with_suffix(d.suffix + ".part")
        log(f"downloading {base}/{name} …")
        with urllib.request.urlopen(f"{base}/{name}?download=true", timeout=60) as r, tmp.open("wb") as fh:
            total, got = int(r.headers.get("Content-Length") or 0), 0
            while True:
                b = r.read(1 << 20)
                if not b:
                    break
                fh.write(b); got += len(b)
                if progress and total and name.endswith(".onnx"):
                    try:
                        progress(got / total)
                    except Exception:
                        pass
        tmp.replace(d)
    return dst


def verify(text: str = "This is how your slides will sound.") -> Dict[str, Any]:
    t = time.time()
    wav, engine = synth(text, 1.0, use_cache=False)
    el = time.time() - t
    with wave.open(io.BytesIO(wav)) as w:
        dur = w.getnframes() / float(w.getframerate())
    return {"engine": engine, "seconds": round(el, 2), "audio_seconds": round(dur, 2), "bytes": len(wav)}


# ------------------------------------------------------------------ synthesis
def _load_voice():
    m = model_path()
    with _lock:
        if _voice.get("path") != str(m):
            _voice.clear()
            _voice.update(path=str(m), voice=_piper().PiperVoice.load(str(m)))
        return _voice["voice"]


def _synth_piper(text: str, rate: float) -> bytes:
    mod = _piper()
    v = _load_voice()
    buf = io.BytesIO()
    with _lock, wave.open(buf, "wb") as w:
        cfg_cls = getattr(mod, "SynthesisConfig", None)
        if cfg_cls is not None:  # piper-tts >= 1.3
            v.synthesize_wav(text, w, syn_config=cfg_cls(length_scale=1.0 / rate))
        else:  # pragma: no cover - piper-tts 1.2
            v.synthesize(text, w, length_scale=1.0 / rate)
    return buf.getvalue()


def _synth_espeak(text: str, rate: float) -> bytes:
    r = subprocess.run([espeak_bin() or "espeak-ng", "-v", "en-us", "-s", str(int(175 * rate)), "--stdout", text],
                       capture_output=True, timeout=60)
    if r.returncode != 0 or not r.stdout:
        raise RuntimeError((r.stderr or b"espeak-ng failed").decode("utf-8", "replace").strip())
    return r.stdout


def pick_engine(download: bool = True) -> str:
    if piper_installed():
        if not model_ready() and download:
            try:
                with _lock:
                    if not model_ready():
                        install(log=lambda *_: None)
            except Exception:  # HF blocked / offline: fall through to espeak-ng, or report how to drop the model in
                pass
        if model_ready():
            return "piper"
    if espeak_bin():
        return "espeak-ng"
    st = status()
    raise TTSUnavailable(st["hint"] or "no offline voice engine")


def synth(text: str, rate: float = 1.0, use_cache: bool = True, engine: Optional[str] = None) -> Tuple[bytes, str]:
    """WAV bytes of ``text`` at ``rate`` (0.5–1.5×) and the engine that made them."""
    text = " ".join(str(text or "").split())[:MAX_CHARS]
    if not text:
        raise ValueError("no text")
    rate = max(0.5, min(1.5, float(rate or 1.0)))
    eng = engine or pick_engine()
    voice = VOICE if eng == "piper" else "en-us"
    key = hashlib.sha1(json.dumps([eng, voice, round(rate, 3), text]).encode("utf-8")).hexdigest()
    cdir = cache_root() / "tts"
    cf = cdir / f"{key}.wav"
    if use_cache and cf.is_file():
        return cf.read_bytes(), eng
    wav = _synth_piper(text, rate) if eng == "piper" else _synth_espeak(text, rate)
    if use_cache:
        try:
            cdir.mkdir(parents=True, exist_ok=True)
            tmp = cf.with_suffix(f".{os.getpid()}.{threading.get_ident()}.part")
            tmp.write_bytes(wav); tmp.replace(cf)
        except OSError:
            pass
    return wav, eng
