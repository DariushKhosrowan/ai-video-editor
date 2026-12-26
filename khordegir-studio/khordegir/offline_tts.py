"""Offline English reader for the Studio's 🔊 Read (read-aloud practice).

* **Kokoro** (``pip install kokoro-onnx``, Apache-2.0; model ``kokoro-v1.0.int8.onnx`` 92 MB + ``voices-v1.0.bin`` 28 MB)
  — the natural, human-sounding reader and the default when installed: real breathing room at commas and full stops,
  rising questions, 28 voices (US / UK, female / male). Downloaded once into ``~/.cache/khordegir/kokoro/``
  (``khordegir voices --install``) or dropped in by hand there.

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
RATE_MIN, RATE_MAX = 0.5, 2.0

KOKORO_BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"
KOKORO_FILES = ("kokoro-v1.0.int8.onnx", "voices-v1.0.bin")
KOKORO_DEFAULT = "af_heart"
# the voices offered in the Studio, best first (Kokoro's own quality grades), with what they sound like
KOKORO_VOICES = [
    ("af_heart", "Heart — warm US woman (most natural)"), ("af_bella", "Bella — bright US woman"),
    ("am_michael", "Michael — calm US man"), ("am_fenrir", "Fenrir — deep US man"), ("am_puck", "Puck — lively US man"),
    ("af_nicole", "Nicole — soft, close US woman"), ("af_aoede", "Aoede — gentle US woman"), ("af_kore", "Kore — clear US woman"),
    ("bf_emma", "Emma — British woman"), ("bf_isabella", "Isabella — British woman"),
    ("bm_george", "George — British man, storyteller"), ("bm_fable", "Fable — British man"), ("bm_lewis", "Lewis — deep British man"),
]
_kokoro: Dict[str, Any] = {}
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


def kokoro_dir() -> Path:
    return Path(os.environ.get("KHORDEGIR_KOKORO_DIR") or cache_root() / "kokoro")


def kokoro_installed() -> bool:
    import importlib.util
    if os.environ.get("KHORDEGIR_NO_KOKORO"):  # tests / a machine where the natural reader must not be used
        return False
    try:
        return importlib.util.find_spec("kokoro_onnx") is not None
    except (ImportError, ValueError):
        return False


def kokoro_ready() -> bool:
    d = kokoro_dir()
    return all((d / f).is_file() and (d / f).stat().st_size > 1 << 20 for f in KOKORO_FILES)


def kokoro_voice(name: Optional[str]) -> str:
    n = str(name or "").strip().lower()
    return n if n in {v for v, _ in KOKORO_VOICES} else KOKORO_DEFAULT


def install_kokoro(source: Optional[str] = None, base_url: Optional[str] = None, log=print, progress=None) -> Path:
    """Put Kokoro's model + voices in ``kokoro_dir()``: copied from ``source`` (a folder) or downloaded once (resumable)."""
    d = kokoro_dir()
    d.mkdir(parents=True, exist_ok=True)
    if source:
        for f in KOKORO_FILES:
            src = Path(source).expanduser() / f
            if not src.is_file():
                raise FileNotFoundError(f"missing {src}")
            shutil.copyfile(src, d / f)
            log(f"copied {src} -> {d / f}")
        return d
    base = (base_url or os.environ.get("KHORDEGIR_KOKORO_URL") or KOKORO_BASE).rstrip("/")
    from .steps import download
    sizes = {KOKORO_FILES[0]: 92.4, KOKORO_FILES[1]: 28.2}
    done_mb = 0.0
    for f in KOKORO_FILES:
        if (d / f).is_file() and (d / f).stat().st_size > 1 << 20:
            done_mb += sizes[f]
            continue
        log(f"downloading {base}/{f} …")

        def prog(done, total=None, *_a, base_mb=done_mb):
            if progress and total:
                try:
                    progress((base_mb + done / 1e6) / sum(sizes.values()))
                except Exception:
                    pass
        download(f"{base}/{f}", d / f, progress=prog, log=log)
        done_mb += sizes[f]
    return d


def espeak_bin() -> Optional[str]:
    return shutil.which("espeak-ng") or shutil.which("espeak")


def status() -> Dict[str, Any]:
    pi, mr, es = piper_installed(), model_ready(), espeak_bin()
    ki, kr = kokoro_installed(), kokoro_ready()
    engine = "kokoro" if ki and kr else ("piper" if pi and mr else ("espeak-ng" if es else None))
    hint = ""
    if not engine:
        hint = ("python3 -m khordegir setup  (or by hand: .venv/bin/pip install piper-tts, then python3 -m khordegir voices --install)" if not pi
                else "python3 -m khordegir voices --install (downloads the 63 MB English voice once)")
    elif engine != "piper":
        hint = "espeak-ng is robotic — for the natural voice: python3 -m khordegir setup"
    if engine in ("piper", "espeak-ng") and not (ki and kr):
        hint = ("for the natural, human-sounding reader (Kokoro, 120 MB once): python3 -m khordegir setup"
                if not ki else "python3 -m khordegir voices --install (downloads the natural Kokoro reader, 120 MB, once)")
    return {"ok": bool(engine) or pi or ki, "engine": engine or ("kokoro" if ki else "piper" if pi else None),
            "voice": KOKORO_DEFAULT if engine == "kokoro" else VOICE if engine != "espeak-ng" else "espeak-ng en-us",
            "piper": pi, "model": str(model_path()), "model_ready": mr, "espeak": es,
            "kokoro": ki, "kokoro_ready": kr, "kokoro_dir": str(kokoro_dir()),
            "voices": [{"id": v, "label": l} for v, l in KOKORO_VOICES] if engine == "kokoro" else [],
            "rate_min": RATE_MIN, "rate_max": RATE_MAX,
            "can_download": (pi and not mr) or (ki and not kr), "hint": hint}


# ------------------------------------------------------------------ model install
def reset() -> None:
    """Forget the loaded voice (after an install, so the next Read uses the new model without a restart)."""
    import importlib
    importlib.invalidate_caches()
    with _lock:
        _voice.clear()
        _kokoro.clear()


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
        log(f"downloading {base}/{name} …")
        from .steps import download  # resumable: an interrupted download continues (HTTP Range), retried when transient

        def prog(done, total=None, *_a, name=name):
            if progress and total and name.endswith(".onnx"):
                try:
                    progress(done / total)
                except Exception:
                    pass
        download(f"{base}/{name}?download=true", d, progress=prog, log=log)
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


def _synth_kokoro(text: str, rate: float, voice: str) -> bytes:
    import numpy as np  # kokoro-onnx depends on numpy
    d = kokoro_dir()
    with _lock:
        if "k" not in _kokoro:
            from kokoro_onnx import Kokoro  # type: ignore
            _kokoro["k"] = Kokoro(str(d / KOKORO_FILES[0]), str(d / KOKORO_FILES[1]))
        k = _kokoro["k"]
        # Kokoro's own speed control stays natural from 0.5× to 2×; full stops and commas get human-length pauses
        samples, sr = k.create(text, voice=kokoro_voice(voice), speed=rate, lang="en-gb" if voice.startswith("b") else "en-us",
                               sentence_pause=0.32 / max(rate, 0.5), clause_pause=0.12 / max(rate, 0.5))
    pcm = (np.clip(np.asarray(samples, dtype="float32"), -1.0, 1.0) * 32767).astype("<i2").tobytes()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(int(sr)); w.writeframes(pcm)
    return buf.getvalue()


def _synth_espeak(text: str, rate: float) -> bytes:
    r = subprocess.run([espeak_bin() or "espeak-ng", "-v", "en-us", "-s", str(int(175 * rate)), "--stdout", text],
                       capture_output=True, timeout=60)
    if r.returncode != 0 or not r.stdout:
        raise RuntimeError((r.stderr or b"espeak-ng failed").decode("utf-8", "replace").strip())
    return r.stdout


def pick_engine(download: bool = True) -> str:
    if kokoro_installed():
        if not kokoro_ready() and download:
            try:
                with _lock:
                    if not kokoro_ready():
                        install_kokoro(log=lambda *_: None)
            except Exception:  # GitHub blocked / offline: Piper, then espeak-ng
                pass
        if kokoro_ready():
            return "kokoro"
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


def synth(text: str, rate: float = 1.0, use_cache: bool = True, engine: Optional[str] = None,
          voice: Optional[str] = None) -> Tuple[bytes, str]:
    """WAV bytes of ``text`` at ``rate`` (0.5–2×) and the engine that made them. ``voice``: a Kokoro voice id
    (``af_heart``, ``bm_george`` …; ignored by Piper / espeak-ng); ``engine`` forces one."""
    text = " ".join(str(text or "").split())[:MAX_CHARS]
    if not text:
        raise ValueError("no text")
    rate = max(RATE_MIN, min(RATE_MAX, float(rate or 1.0)))
    eng = engine or pick_engine()
    voice = kokoro_voice(voice) if eng == "kokoro" else VOICE if eng == "piper" else "en-us"
    key = hashlib.sha1(json.dumps([eng, voice, round(rate, 3), text]).encode("utf-8")).hexdigest()
    cdir = cache_root() / "tts"
    cf = cdir / f"{key}.wav"
    if use_cache and cf.is_file():
        return cf.read_bytes(), eng
    if eng == "kokoro":
        wav = _synth_kokoro(text, rate, voice)
    elif eng == "piper":
        wav = _synth_piper(text, min(rate, 1.5))
    else:
        wav = _synth_espeak(text, rate)
    if use_cache:
        try:
            cdir.mkdir(parents=True, exist_ok=True)
            tmp = cf.with_suffix(f".{os.getpid()}.{threading.get_ident()}.part")
            tmp.write_bytes(wav); tmp.replace(cf)
        except OSError:
            pass
    return wav, eng
