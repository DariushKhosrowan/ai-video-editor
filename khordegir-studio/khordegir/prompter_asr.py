"""Offline speech recognition for the camera-close prompter's voice follow (live_ui/camera-close.js).

The page sends the microphone as 16 kHz mono 16-bit PCM in small chunks (POST /live/asr/feed); this module turns them
into the words heard so far, which the page aligns with the script (live_ui/prompter-align.js). Nothing leaves the
computer: no cloud API, the model is a folder on disk.

Engines, in order:

* **Vosk** (``pip install vosk``, Apache-2.0) with a *small* model — streaming, ~5–10 % of one CPU core, partial results
  every chunk. The model is downloaded once by ``python3 -m khordegir prompter-model --install`` (English
  ``vosk-model-small-en-us-0.15``: 41 MB download, 68 MB on disk; Persian ``vosk-model-small-fa-0.42``: 53 MB) into
  ``~/.khordegir/models/vosk/``; ``KHORDEGIR_VOSK_MODEL`` points at any other model folder. Small models accept a
  grammar: the recogniser is limited to the script's own words (+ ``[unk]`` for ad-libs), which makes it far more
  accurate on the script and turns ad-libs into ``[unk]`` the matcher ignores.
* **faster-whisper** (already an optional dependency of best_take.py / youtube_timing.py) when Vosk is missing but a
  Whisper model is in the local cache: the last ~4 s are transcribed every ~1.2 s (``tiny.en`` / ``base.en`` int8,
  ``KHORDEGIR_PROMPTER_WHISPER``). Heavier (~40–80 % of one core) — a fallback, not the default.
* neither → ``status()["engine"] is None`` and the page uses the voice-activity pacer (layer 1) instead.

Sessions live in memory (one per take / rehearsal), are thread-safe and expire after two idle minutes.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
import threading
import time
import unicodedata
import urllib.request
import uuid
import zipfile
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

RATE = 16000
IDLE_SEC = 120
MAX_CHUNK = RATE * 2 * 5          # 5 s of audio per request at most
MODELS = {
    # lang: (folder name, download url, md5, zip bytes)
    "en": ("vosk-model-small-en-us-0.15", "https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip",
           "09ab50ccd62b674cbaa231b825f9c1cb", 41205931),
    "fa": ("vosk-model-small-fa-0.42", "https://alphacephei.com/vosk/models/vosk-model-small-fa-0.42.zip",
           "cc2b18af256ffab2c44055f6a02ecb3d", 53431220),
}
_LOCK = threading.RLock()
_MODELS: Dict[str, Any] = {}       # model path → loaded vosk.Model (loading takes ~1 s, done once)
_SESSIONS: Dict[str, "Session"] = {}


def models_dir() -> Path:
    from .prefs_store import config_dir
    return config_dir() / "models" / "vosk"


def lang_of(text: str) -> str:
    fa = len(re.findall(r"[\u0600-\u06FF]", text or ""))
    en = len(re.findall(r"[A-Za-z]", text or ""))
    return "fa" if fa > en else "en"


def _have(mod: str) -> bool:
    try:
        __import__(mod)
        return True
    except Exception:  # noqa: BLE001 — a broken install counts as missing
        return False


def find_model(lang: str = "en") -> Optional[Path]:
    """The Vosk model folder for ``lang``: $KHORDEGIR_VOSK_MODEL, else ~/.khordegir/models/vosk/<small model>, else any
    installed vosk-model-* folder for that language. None when nothing is installed."""
    env = os.environ.get("KHORDEGIR_VOSK_MODEL")
    if env and Path(env).expanduser().is_dir():
        return Path(env).expanduser()
    d = models_dir()
    name = MODELS.get(lang, MODELS["en"])[0]
    if (d / name).is_dir():
        return d / name
    if d.is_dir():
        tag = "-fa-" if lang == "fa" else "-en-"
        for p in sorted(d.iterdir()):
            if p.is_dir() and p.name.startswith("vosk-model") and tag in p.name:
                return p
    return None


def _whisper_model_name() -> str:
    return os.environ.get("KHORDEGIR_PROMPTER_WHISPER", "tiny.en")


def _whisper_cached(name: str) -> bool:
    """faster-whisper model already downloaded (never downloads here: the prompter must start offline)."""
    if Path(name).expanduser().is_dir():
        return True
    hub = Path(os.environ.get("HF_HOME", Path.home() / ".cache" / "huggingface")) / "hub"
    return any(hub.glob(f"models--Systran--faster-whisper-{name}*")) if hub.is_dir() else False


def status(lang: str = "en") -> Dict[str, Any]:
    """{engine: "vosk" | "whisper" | None, model, lang, reason, install} — what voice follow would use right now."""
    out: Dict[str, Any] = {"lang": lang, "engine": None, "model": "", "reason": "",
                           "install": "python3 -m khordegir prompter-model --install" + (" --lang fa" if lang == "fa" else "")}
    if os.environ.get("KHORDEGIR_ASR_OFF") == "1":
        out["reason"] = "voice follow is switched off (KHORDEGIR_ASR_OFF)"
        return out
    model = find_model(lang)
    if _have("vosk") and model:
        out.update(engine="vosk", model=str(model))
        return out
    if _have("faster_whisper") and lang == "en" and _whisper_cached(_whisper_model_name()):
        out.update(engine="whisper", model=_whisper_model_name())
        return out
    if not _have("vosk"):
        out["reason"] = "the offline recogniser is not installed (pip install vosk)"
    else:
        out["reason"] = f"no offline speech model for {'Persian' if lang == 'fa' else 'English'} yet"
    return out


# ------------------------------------------------------------------ script vocabulary (Vosk grammar)
_ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def _num_words(n: int) -> List[str]:
    """Same spelling as prompter-align.js numberWords (years, hundreds, thousands) — only the vocabulary matters here."""
    def u100(x: int) -> List[str]:
        return [_ONES[x]] if x < 20 else [_TENS[x // 10]] + ([_ONES[x % 10]] if x % 10 else [])

    def u1000(x: int) -> List[str]:
        out: List[str] = []
        if x >= 100:
            out += [_ONES[x // 100], "hundred"]
            x %= 100
            if not x:
                return out
        return out + u100(x)
    if n >= 10 ** 6:
        return []
    if 1100 <= n < 2000 or 2010 <= n < 2100:
        lo = n % 100
        return u100(n // 100) + (["hundred"] if lo == 0 else ["oh", _ONES[lo]] if lo < 10 else u100(lo))
    if n < 1000:
        return u1000(n)
    return u1000(n // 1000) + ["thousand"] + (u1000(n % 1000) if n % 1000 else [])


def norm_word(w: str) -> str:
    s = unicodedata.normalize("NFC", str(w or "")).lower()
    s = re.sub(r"[\u064B-\u065F\u0670\u0640]", "", s)
    s = s.replace("ي", "ی").replace("ى", "ی").replace("ك", "ک").replace("\u200c", "").replace("\u200d", "")
    s = s.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")).replace("’", "'").replace("‘", "'")
    s = re.sub(r"[^\w']+", "", s).replace("_", "").strip("'")
    return s


def vocabulary(texts: Iterable[str], lang: str = "en") -> List[str]:
    """The script's spoken words, normalised and de-duplicated (numbers spelled out for English)."""
    seen: Dict[str, None] = {}
    for t in texts:
        t = re.sub(r"\[[^\]]*\]|\{[^}]*\}|\(pause\)", " ", str(t or ""), flags=re.I)
        for tok in re.split(r"[\s\-\u2010-\u2015/]+", t):  # "thirty-four" is two spoken words
            w = norm_word(tok)
            if not w:
                continue
            m = re.fullmatch(r"(\d+)(st|nd|rd|th|s)?", w)
            for x in (_num_words(int(m.group(1))) if (m and lang != "fa") else [w]):
                if x:
                    seen.setdefault(x, None)
    return list(seen)


# ------------------------------------------------------------------ sessions
class Session:
    """One recognition stream. feed(pcm16) → {"final": [...words of finished utterances so far, this call],
    "partial": [...the current utterance, revised every call]}."""

    def __init__(self, engine: str, model: str, lang: str, words: Optional[List[str]] = None, grammar: bool = True):
        self.id = uuid.uuid4().hex[:12]
        self.engine, self.model, self.lang = engine, model, lang
        self.lock = threading.Lock()
        self.last = time.time()
        self.cpu = 0.0          # seconds of CPU spent recognising (process time while feeding)
        self.audio = 0.0        # seconds of audio received
        self.grammar_used = False
        self._rec: Any = None
        self._pcm = bytearray()  # whisper: rolling buffer
        self._since = 0.0
        if engine == "vosk":
            self._rec = self._vosk(model, words if grammar else None)
        elif engine == "whisper":
            self._rec = self._whisper(model)
        elif engine != "fake":
            raise ValueError(f"unknown engine {engine}")

    def _vosk(self, path: str, words: Optional[List[str]]):
        import vosk  # type: ignore
        try:
            vosk.SetLogLevel(-2)  # errors only: no warning per script word the model does not know
        except Exception:  # noqa: BLE001
            pass
        with _LOCK:
            m = _MODELS.get(path)
            if m is None:
                m = _MODELS[path] = vosk.Model(path)
        if words:
            try:
                rec = vosk.KaldiRecognizer(m, RATE, json.dumps(list(words)[:4000] + ["[unk]"], ensure_ascii=False))
                self.grammar_used = True
                return rec
            except Exception:  # noqa: BLE001 — a big model (no dynamic graph) refuses a grammar: recognise freely
                pass
        return vosk.KaldiRecognizer(m, RATE)

    def _whisper(self, name: str):
        from faster_whisper import WhisperModel  # type: ignore
        with _LOCK:
            key = "whisper:" + name
            m = _MODELS.get(key)
            if m is None:
                m = _MODELS[key] = WhisperModel(name, device="cpu", compute_type="int8", cpu_threads=2, local_files_only=True)
        return m

    def feed(self, pcm: bytes) -> Dict[str, Any]:
        pcm = bytes(pcm[:MAX_CHUNK])
        if len(pcm) % 2:
            pcm = pcm[:-1]
        with self.lock:
            self.last = time.time()
            self.audio += len(pcm) / (2 * RATE)
            t0 = time.process_time()
            try:
                if self.engine == "vosk":
                    return self._feed_vosk(pcm)
                if self.engine == "whisper":
                    return self._feed_whisper(pcm)
                return {"final": [], "partial": []}
            finally:
                self.cpu += time.process_time() - t0

    def _feed_vosk(self, pcm: bytes) -> Dict[str, Any]:
        final: List[str] = []
        if self._rec.AcceptWaveform(pcm):
            final = _words(json.loads(self._rec.Result() or "{}").get("text", ""))
            partial: List[str] = []
        else:
            partial = _words(json.loads(self._rec.PartialResult() or "{}").get("partial", ""))
        return {"final": final, "partial": partial}

    def _feed_whisper(self, pcm: bytes) -> Dict[str, Any]:
        self._pcm += pcm
        keep = RATE * 2 * 4                     # the last 4 s
        if len(self._pcm) > keep:
            del self._pcm[: len(self._pcm) - keep]
        self._since += len(pcm) / (2 * RATE)
        if self._since < 1.2:
            return {"final": [], "partial": [], "window": True}
        self._since = 0.0
        import numpy as np  # faster-whisper depends on numpy
        audio = np.frombuffer(bytes(self._pcm), dtype=np.int16).astype("float32") / 32768.0
        segs, _ = self._rec.transcribe(audio, language="en", beam_size=1, vad_filter=False, without_timestamps=True,
                                       condition_on_previous_text=False)
        text = " ".join(s.text for s in segs)
        # a sliding window, not a stream: the page gets the window's words as the "partial" and aligns their tail
        return {"final": [], "partial": _words(text), "window": True}

    def info(self) -> Dict[str, Any]:
        return {"id": self.id, "engine": self.engine, "model": Path(self.model).name if self.model else "", "lang": self.lang,
                "grammar": self.grammar_used, "audioSec": round(self.audio, 2), "cpuSec": round(self.cpu, 3),
                "cpuPct": round(100 * self.cpu / self.audio, 1) if self.audio > 0.5 else None}


def _words(text: str) -> List[str]:
    return [w for w in (norm_word(x) for x in str(text or "").split()) if w and w != "unk"]


def _expire() -> None:
    now = time.time()
    for sid in [k for k, s in _SESSIONS.items() if now - s.last > IDLE_SEC]:
        _SESSIONS.pop(sid, None)


def start(texts: Iterable[str] = (), lang: Optional[str] = None, grammar: bool = True) -> Dict[str, Any]:
    """Open a session for a take. texts: the script's beats (the grammar). → {ok, id, engine, ...} or {ok: False, reason}."""
    texts = [str(t or "") for t in texts]
    lang = lang if lang in ("en", "fa") else lang_of(" ".join(texts))
    st = status(lang)
    if not st["engine"]:
        return {"ok": False, **st}
    try:
        s = Session(st["engine"], st["model"], lang, vocabulary(texts, lang), grammar=grammar)
    except Exception as e:  # noqa: BLE001 — a broken model / install: the page falls back to the pacer
        return {"ok": False, **st, "engine": None, "reason": f"the offline recogniser failed to start: {e}"}
    with _LOCK:
        _expire()
        _SESSIONS[s.id] = s
    return {"ok": True, **st, **s.info()}


def feed(sid: str, pcm: bytes) -> Dict[str, Any]:
    with _LOCK:
        s = _SESSIONS.get(sid)
    if not s:
        raise KeyError(f"no recognition session {sid!r}")
    return {"ok": True, **s.feed(pcm)}


def stop(sid: str) -> Dict[str, Any]:
    with _LOCK:
        s = _SESSIONS.pop(sid, None)
    return {"ok": True, **(s.info() if s else {"id": sid})}


def _register(s: Session) -> Session:  # tests: a session with a fake recogniser
    with _LOCK:
        _SESSIONS[s.id] = s
    return s


# ------------------------------------------------------------------ model download (once; offline afterwards)
def install(lang: str = "en", dest: Optional[Path] = None, log=print, progress=None) -> Path:
    """Download + unpack the small Vosk model for ``lang`` into ~/.khordegir/models/vosk (md5 checked).
    ``progress(done_bytes, total_bytes)`` is called while downloading (the Studio's "Model downloading n%" chip)."""
    name, url, md5, size = MODELS[lang]
    d = Path(dest) if dest else models_dir()
    d.mkdir(parents=True, exist_ok=True)
    if (d / name).is_dir():
        log(f"{name}: already installed in {d}")
        return d / name
    log(f"Downloading {name} ({size / 1e6:.0f} MB) — once; voice follow runs offline afterwards…")
    fd, tmp = tempfile.mkstemp(suffix=".zip", dir=str(d))
    os.close(fd)
    try:
        h = hashlib.md5()
        got = 0
        with _urlopen(url) as r, open(tmp, "wb") as f:
            total = int(r.headers.get("Content-Length") or 0) or size
            while True:
                b = r.read(1 << 16)
                if not b:
                    break
                h.update(b)
                f.write(b)
                got += len(b)
                if progress:
                    progress(got, total)
        if h.hexdigest() != md5:
            raise RuntimeError(f"{name}: the download is damaged (md5 {h.hexdigest()} ≠ {md5}) — run it again")
        with zipfile.ZipFile(tmp) as z:
            z.extractall(str(d))
    finally:
        try:
            os.unlink(tmp)
        except OSError:
            pass
    if not (d / name).is_dir():
        raise RuntimeError(f"{name}: unexpected archive layout")
    log(f"Installed {name} in {d} ({_du(d / name) / 1e6:.0f} MB)")
    return d / name


def _urlopen(url: str):  # tests replace it with a local fake
    return urllib.request.urlopen(url, timeout=60)


# ------------------------------------------------------------------ auto-install on first use (background, with progress)
_INSTALLS: Dict[str, Dict[str, Any]] = {}


def auto_install_allowed() -> bool:
    """The Studio installs the recogniser + model by itself on first use unless KHORDEGIR_ASR_NO_AUTOINSTALL=1.
    Under pytest it never downloads unless a test opts in (KHORDEGIR_ASR_AUTOINSTALL_TESTS=1 with a fake _urlopen)."""
    if os.environ.get("KHORDEGIR_ASR_NO_AUTOINSTALL") == "1" or os.environ.get("KHORDEGIR_ASR_OFF") == "1":
        return False
    if os.environ.get("PYTEST_CURRENT_TEST") and os.environ.get("KHORDEGIR_ASR_AUTOINSTALL_TESTS") != "1":
        return False
    return True


def langs_of(text: str) -> List[str]:
    """The script's languages: the main one first, the other too when it is ≥ 20 % of the letters (mixed scripts)."""
    fa = len(re.findall(r"[\u0600-\u06FF]", text or ""))
    en = len(re.findall(r"[A-Za-z]", text or ""))
    main = "fa" if fa > en else "en"
    other, n = ("en", en) if main == "fa" else ("fa", fa)
    return [main, other] if (fa + en) and n / (fa + en) >= 0.2 else [main]


def _pip_vosk() -> None:
    import subprocess
    import sys
    for extra in ([], ["--user"]):
        r = subprocess.run([sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "-q", *extra, "vosk"],
                           capture_output=True, text=True, timeout=600)
        if r.returncode == 0:
            import importlib
            importlib.invalidate_caches()
            return
    raise RuntimeError("could not install the offline recogniser (pip install vosk): " + (r.stderr or r.stdout).strip()[-300:])


def install_status(lang: str = "en") -> Dict[str, Any]:
    """{lang, state: idle | installing | downloading | unpacking | done | error, progress 0–100, error, installed}"""
    with _LOCK:
        st = dict(_INSTALLS.get(lang) or {"state": "idle", "progress": 0, "error": ""})
    st["lang"] = lang
    st["installed"] = bool(find_model(lang)) and _have("vosk")
    st["auto"] = auto_install_allowed()
    return st


def install_async(lang: str = "en") -> Dict[str, Any]:
    """Start installing (in a thread) what voice follow needs for ``lang``: the vosk package if missing, then the small
    model with progress. Idempotent: a running or finished install is reported, not restarted. Offline afterwards."""
    if lang not in MODELS:
        return {"lang": lang, "state": "error", "progress": 0, "error": f"no model for {lang}", "installed": False}
    if not auto_install_allowed():
        st = install_status(lang)
        if st["state"] == "idle":
            st.update(state="off", error="automatic install is switched off")
        return st
    with _LOCK:
        cur = _INSTALLS.get(lang)
        if cur and cur["state"] in ("installing", "downloading", "unpacking"):
            return install_status(lang)
        if _have("vosk") and find_model(lang):
            _INSTALLS[lang] = {"state": "done", "progress": 100, "error": ""}
            return install_status(lang)
        _INSTALLS[lang] = {"state": "installing", "progress": 0, "error": "", "started": time.time()}

    def set_(**kw):
        with _LOCK:
            _INSTALLS[lang].update(kw)

    def run():
        try:
            if not _have("vosk"):
                _pip_vosk()
            set_(state="downloading")

            def prog(got, total):
                set_(progress=min(99, int(got * 100 / max(1, total))), bytes=got, total=total)
                if got >= total:
                    set_(state="unpacking")
            install(lang, log=lambda *_: None, progress=prog)
            _MODELS.clear()
            set_(state="done", progress=100)
        except Exception as e:  # noqa: BLE001 — reported on the chip; the page keeps following the voice level
            set_(state="error", error=str(e)[:400])

    threading.Thread(target=run, name=f"vosk-install-{lang}", daemon=True).start()
    return install_status(lang)


def remove(lang: str = "en") -> bool:
    p = models_dir() / MODELS[lang][0]
    if p.is_dir():
        shutil.rmtree(p)
        return True
    return False


def _du(p: Path) -> int:
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file())
