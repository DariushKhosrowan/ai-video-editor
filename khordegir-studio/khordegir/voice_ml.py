"""ML stage of Podcast voice (``voice_enhance.py``): runs in its own process, often in the voice venv.

    python -m khordegir.voice_ml --probe                       # JSON: which backends import, CUDA/GPU
    python -m khordegir.voice_ml --download [--backend B]      # fetch the model weights into the cache
    python -m khordegir.voice_ml in.wav out.wav --backend auto --device auto [--restore] [--mix 0.9]
                                 [--dereverb 0.6 --taps 20] [--breath-db 4]     # --backend none: numpy tools only

Kept apart from the Studio process on purpose: the heavy packages (torch …) only have to be installed in the voice
environment (``install-voice.sh`` → ``<repo>/.venv``), a crash or an out-of-memory never takes the Studio down, and
the GPU memory is handed back the moment the take is done.

Backends (all commercially usable licences — code *and* weights):

    mossformer2  ClearerVoice-Studio MossFormer2_SE_48K               Apache-2.0  48 kHz  (default: best quality for
                 pip install clearvoice                                 its cost; ~0.5x real time on a laptop CPU, fast
                 weights: huggingface.co/alibabasglab/MossFormer2_SE_48K   on any CUDA GPU)
    isolator     Inworld Voice Isolator v1, offline checkpoint        Apache-2.0  48 kHz  (newest, Nov 2026; keeps
                 pip install "inworld-voice-isolation[fast]"            breaths and laughs. Picked by auto only on a
                 weights: huggingface.co/inworld/voice-isolator         CUDA GPU ≥ 10 GB with its Mamba kernels:
                                                                        without them it needs ~5-6 GB RAM per 12 s
                                                                        window and runs ~7x slower than real time)
    (DeepFilterNet3 was removed in v2: no wheels for Python 3.12 (deepfilterlib needs a Rust build) and its audio I/O
     breaks on torchaudio >= 2.6 — it could not be installed or verified.)

    restore      ClearerVoice-Studio MossFormer2_SR_48K speech super-resolution (Apache-2.0) — optional, "Studio max":
                 rebuilds the top octave that a lav capsule / an AAC encode / the denoiser took away.

numpy tools (no torch needed, run before / after the AI):

    dereverb     WPE — weighted prediction error dereverberation (nara-wpe, MIT): a statistical linear-prediction
                 filter per frequency that removes the late room reverb and keeps the direct voice; no AI artefacts.
                 2048/512 STFT, 12 taps (dry rooms) or 20 taps (RT60 >= 0.35 s), 30 s pieces. Blended by --dereverb.
    breaths      breath ducking: unvoiced, noise-like, quiet frames (120-900 ms) between words are lowered by
                 --breath-db (never removed), with 20 ms ramps.

The input and output are mono float WAVs at 48 kHz, sample-aligned (same length, no delay), so the caller can blend
them with the original. Output on stdout: one JSON line {"ok": true, "backend": …, "device": …, "seconds": …}.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

SR = 48000
BACKENDS = ("mossformer2", "isolator")
LICENSES = {
    "isolator": "Inworld Voice Isolator v1 (Apache-2.0)",
    "mossformer2": "ClearerVoice MossFormer2_SE_48K (Apache-2.0)",
    "dereverb": "WPE dereverberation, nara-wpe (MIT)",
    "restore": "ClearerVoice MossFormer2_SR_48K (Apache-2.0)",
}


def cache_dir() -> Path:
    """Model cache: $KHORDEGIR_VOICE_MODELS or ~/.cache/khordegir/voice-models (Hugging Face downloads go there too)."""
    d = Path(os.environ.get("KHORDEGIR_VOICE_MODELS") or Path.home() / ".cache" / "khordegir" / "voice-models").expanduser()
    d.mkdir(parents=True, exist_ok=True)
    return d


def _hf_cache() -> None:
    if not os.environ.get("HF_HOME") and not os.environ.get("HF_HUB_CACHE"):
        os.environ["HF_HUB_CACHE"] = str(cache_dir() / "hf")


def _importable(mod: str) -> bool:
    import importlib.util
    try:
        return importlib.util.find_spec(mod) is not None
    except (ImportError, ValueError):
        return False


def probe() -> Dict[str, Any]:
    info: Dict[str, Any] = {"python": sys.executable, "torch": None, "cuda": False, "gpu": None, "gpu_mem_gb": None, "backends": [], "restore": False}
    numpy_ok = _importable("numpy") and _importable("soundfile")
    info["breath"] = numpy_ok
    info["dereverb"] = numpy_ok and _importable("nara_wpe")
    if not _importable("torch"):
        return info
    try:
        import torch
        info["torch"] = torch.__version__
        info["cuda"] = bool(torch.cuda.is_available())
        if info["cuda"]:
            info["gpu"] = torch.cuda.get_device_name(0)
            info["gpu_mem_gb"] = round(torch.cuda.get_device_properties(0).total_memory / 2 ** 30, 1)
    except Exception as e:  # a broken torch install is "no ML backend", not a crash
        info["error"] = f"torch: {e}"
        return info
    for name, mod in (("mossformer2", "clearvoice"), ("isolator", "inworld.voice_isolation")):
        if _importable(mod):
            info["backends"].append(name)
    info["isolator_fast"] = bool(info["cuda"] and _importable("mamba_ssm") and (info["gpu_mem_gb"] or 0) >= 10)
    info["restore"] = "mossformer2" in info["backends"]
    return info


def pick_device(device: str) -> str:
    import torch
    if device and device != "auto":
        return device
    return "cuda" if torch.cuda.is_available() else "cpu"


# ------------------------------------------------------------------------------------------------ audio io
def read(path: str):
    import numpy as np
    import soundfile as sf
    x, sr = sf.read(path, dtype="float32", always_2d=True)
    x = x.mean(1)
    if sr != SR:
        raise ValueError(f"{path}: expected {SR} Hz, got {sr} (the caller resamples with ffmpeg)")
    return np.ascontiguousarray(x)


def write(path: str, x) -> None:
    import numpy as np
    import soundfile as sf
    sf.write(path, np.asarray(x, dtype="float32").reshape(-1), SR, subtype="FLOAT")


def fit_length(y, n: int):
    """Exactly ``n`` samples (models may pad to their hop size)."""
    import numpy as np
    y = np.asarray(y, dtype="float32").reshape(-1)
    return y[:n] if len(y) >= n else np.pad(y, (0, n - len(y)))


# ------------------------------------------------------------------------------------------------ backends
def run_isolator(x, device: str, strength: float):
    import torch
    from inworld import voice_isolation
    iso = voice_isolation.VoiceIsolator("inworld/voice-isolator", device=device)

    def one(piece):
        with torch.inference_mode():
            y = iso.isolate(torch.from_numpy(piece), SR)
        return y.detach().float().cpu().numpy() if hasattr(y, "detach") else y
    y = segmented(one, x, segment_seconds(device))
    del iso
    return y


def segment_seconds(device: str) -> float:
    """Piece length for the isolator: $KHORDEGIR_VOICE_SEGMENT, else by device memory (GPU) or 30 s (CPU)."""
    env = os.environ.get("KHORDEGIR_VOICE_SEGMENT")
    if env:
        return max(10.0, float(env))
    if device.startswith("cuda"):
        import torch
        gb = torch.cuda.get_device_properties(torch.device(device)).total_memory / 2 ** 30
        return 45.0 if gb < 7 else 90.0 if gb < 13 else 180.0
    return 12.0  # one isolator window: without the CUDA kernels it needs ~5-6 GB RAM per 6-12 s


_CV: Dict[str, Any] = {}  # loaded ClearVoice models, reused across pieces


def _clearvoice(task: str, model: str, x, device: str):
    """ClearVoice loads ./checkpoints/<model> relative to the working directory: run it inside the cache."""
    import tempfile

    import numpy as np
    import soundfile as sf
    home = cache_dir() / "clearvoice"
    home.mkdir(parents=True, exist_ok=True)
    cwd = os.getcwd()
    if device == "cpu":
        os.environ["CUDA_VISIBLE_DEVICES"] = ""
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "in.wav"
        sf.write(str(src), x, SR, subtype="FLOAT")
        os.chdir(home)
        try:
            cv = _CV.get(model)
            if cv is None:
                from clearvoice import ClearVoice
                cv = _CV[model] = ClearVoice(task=task, model_names=[model])
            y = cv(input_path=str(src), online_write=False)
        finally:
            os.chdir(cwd)
    if isinstance(y, dict):
        y = next(iter(y.values()))
    return np.asarray(y, dtype="float32").reshape(-1)


def run_mossformer2(x, device: str, strength: float):
    return segmented(lambda piece: _clearvoice("speech_enhancement", "MossFormer2_SE_48K", piece, device), x,
                     60.0 if device.startswith("cuda") else 30.0)


def run_restore(x, device: str):
    return segmented(lambda piece: _clearvoice("speech_super_resolution", "MossFormer2_SR_48K", piece, device), x, 60.0)


def segmented(fn: Callable, x, seconds: float, overlap: float = 1.0):
    """Run ``fn`` over ``x`` in pieces of ``seconds`` with ``overlap`` s linear crossfades.

    The isolator batches all of its internal 12 s windows at once, so memory grows with the take: a 20-minute take in
    one call needs tens of GB. Pieces keep the memory flat, whatever the length of the take."""
    import numpy as np
    n, seg, ov = len(x), int(seconds * SR), int(overlap * SR)
    if n <= seg + ov:
        return fit_length(fn(x), n)
    out = np.zeros(n, dtype="float32")
    start = 0
    while start < n:
        a, b = max(0, start - ov), min(n, start + seg)
        y = fit_length(fn(np.ascontiguousarray(x[a:b])), b - a)
        if a > 0:  # crossfade the overlap with what the previous piece wrote
            k = start - a
            ramp = np.linspace(0.0, 1.0, k, dtype="float32")
            out[a:start] = out[a:start] * (1 - ramp) + y[:k] * ramp
            out[start:b] = y[k:]
        else:
            out[a:b] = y
        start = b
    return out


RUNNERS: Dict[str, Callable] = {"isolator": run_isolator, "mossformer2": run_mossformer2}


# ------------------------------------------------------------------------------------------------ numpy tools
def dereverb_wpe(x, amount: float, taps: int = 12):
    """WPE dereverberation (nara-wpe, MIT), blended with the input by ``amount`` (0-1). 30 s pieces keep memory flat."""
    import numpy as np
    from nara_wpe.utils import istft, stft
    from nara_wpe.wpe import wpe_v8
    size, shift = 2048, 512

    def one(piece):
        Y = stft(piece.astype("float64"), size=size, shift=shift).T[:, None, :]  # (F, 1 channel, T)
        Z = wpe_v8(Y, taps=int(taps), delay=2, iterations=3)
        return istft(Z[:, 0, :].T, size=size, shift=shift).astype("float32")
    z = segmented(one, np.asarray(x, dtype="float32"), 30.0)
    a = float(min(1.0, max(0.0, amount)))
    return (1 - a) * x + a * z


def breath_mask(x, sr: int = SR):
    """Per-sample breath flags (bool array) + the number of breaths: frames (10 ms hop, 43 ms window) that are quiet
    (14-45 dB under the speech level, above the noise), unvoiced (normalised autocorrelation < 0.35 for 70-400 Hz)
    and noise-like (spectral flatness > 0.18 over 0.4-8 kHz), in runs of 120-900 ms."""
    import numpy as np
    hop, win = sr // 100, 2048
    n = len(x)
    nf = max(1, 1 + (n - win) // hop)
    if n < win:
        return np.zeros(n, dtype=bool), 0
    idx = np.arange(win)[None, :] + hop * np.arange(nf)[:, None]
    fr = x[idx] * np.hanning(win)[None, :]
    rms = 10 * np.log10(np.mean(fr ** 2, axis=1) + 1e-12)
    P = np.abs(np.fft.rfft(fr, n=2 * win, axis=1)) ** 2
    ac = np.fft.irfft(P, axis=1)[:, :win]
    ac = ac / (ac[:, :1] + 1e-12)
    lo, hi = int(sr / 400), int(sr / 70)
    voicing = ac[:, lo:hi].max(axis=1)
    f = np.fft.rfftfreq(2 * win, 1 / sr)
    band = (f >= 400) & (f <= 8000)
    pb = P[:, band] + 1e-12
    flat = np.exp(np.mean(np.log(pb), axis=1)) / np.mean(pb, axis=1)
    live = rms[rms > -100]
    if live.size < 10:
        return np.zeros(n, dtype=bool), 0
    speech, noise = np.percentile(live, 95), np.percentile(live, 10)
    cand = (rms < speech - 14) & (rms > max(speech - 45, noise + 6)) & (voicing < 0.35) & (flat > 0.18)
    mask = np.zeros(n, dtype=bool)
    count, i = 0, 0
    while i < nf:
        if cand[i]:
            j = i
            while j < nf and cand[j]:
                j += 1
            if 12 <= j - i <= 90:
                mask[i * hop + win // 4: min(n, (j - 1) * hop + 3 * win // 4)] = True
                count += 1
            i = j
        else:
            i += 1
    return mask, count


def reduce_breaths(x, db: float, sr: int = SR):
    """Lower the breaths by ``db`` (20 ms ramps). Returns (y, count)."""
    import numpy as np
    mask, count = breath_mask(x, sr)
    if not count or db <= 0:
        return x, 0
    g = np.where(mask, 10 ** (-db / 20), 1.0).astype("float32")
    k = int(0.02 * sr)
    g = np.convolve(np.pad(g, (k, k), mode="edge"), np.ones(k, dtype="float32") / k, mode="same")[k:-k]  # edge-padded: no fade at the ends
    return (x * g).astype("float32"), count


def choose(backend: str, available: List[str], isolator_fast: bool = False) -> str:
    """auto: the Voice Isolator when it runs at full speed (CUDA + Mamba kernels + ≥ 10 GB), else MossFormer2, else
    whatever is installed."""
    if backend and backend != "auto":
        if backend not in available:
            raise RuntimeError(f"voice backend {backend!r} is not installed here ({sys.executable}); installed: {', '.join(available) or 'none'}")
        return backend
    if isolator_fast and "isolator" in available:
        return "isolator"
    for b in BACKENDS:
        if b in available:
            return b
    raise RuntimeError("no ML voice backend installed — run install-voice.sh (pip install -r requirements-voice.txt)")


def process(src: str, dst: str, backend: str = "auto", device: str = "auto", strength: float = 1.0, restore: bool = False,
            mix: Optional[float] = None, dereverb: float = 0.0, taps: int = 12, breath_db: float = 0.0) -> Dict[str, Any]:
    """[WPE dereverb] → [AI (backend 'none' skips it), blended with the dereverbed input by ``mix``] → [breaths]."""
    _hf_cache()
    info = probe()
    x = read(src)
    t0 = time.time()
    res: Dict[str, Any] = {"ok": True, "backend": "none", "license": None, "device": "cpu", "gpu": None, "restored": False,
                           "dereverb": None, "breaths": 0, "audio_seconds": round(len(x) / SR, 2)}
    if dereverb > 0:
        if not info.get("dereverb"):
            raise RuntimeError("WPE dereverb needs nara-wpe (pip install nara-wpe)")
        x = fit_length(dereverb_wpe(x, dereverb, taps), len(x))
        res["dereverb"] = LICENSES["dereverb"]
    y = x
    if backend != "none":
        y = _ai(x, backend, device, restore, info, res)
        if mix is not None:
            m = float(min(1.0, max(0.0, mix)))
            y = m * y + (1 - m) * x
    if breath_db > 0:
        y, res["breaths"] = reduce_breaths(fit_length(y, len(x)), breath_db)
    write(dst, fit_length(y, len(x)))
    res["seconds"] = round(time.time() - t0, 2)
    return res


def _ai(x, backend: str, device: str, restore: bool, info: Dict[str, Any], res: Dict[str, Any]):
    name = choose(backend, info["backends"], info.get("isolator_fast", False))
    dev = pick_device(device)
    strength = 1.0
    try:
        y = RUNNERS[name](x, dev, strength)
    except RuntimeError as e:  # CUDA out of memory (long take on a small card): finish on the CPU instead
        if dev != "cpu" and "out of memory" in str(e).lower():
            import torch
            torch.cuda.empty_cache()
            dev = "cpu"
            y = RUNNERS[name](x, dev, strength)
        else:
            raise
    y = fit_length(y, len(x))
    if restore and info["restore"]:
        y = fit_length(run_restore(y, dev), len(x))
        res["restored"] = True
    res.update({"backend": name, "license": LICENSES[name], "device": dev, "gpu": info.get("gpu") if dev.startswith("cuda") else None})
    return y


def download(backend: str = "auto") -> Dict[str, Any]:
    """Fetch the weights now (installer), so the first Enhance does not wait for a download."""
    _hf_cache()
    info = probe()
    names = info["backends"] if backend in ("", "auto", "all") else [choose(backend, info["backends"])]
    got = []
    for name in names:
        if name == "isolator":
            from inworld.voice_isolation import registry
            registry.resolve("inworld/voice-isolator", "offline")
        else:
            import numpy as np
            RUNNERS[name](np.zeros(SR, dtype="float32"), "cpu", 1.0)
            if name == "mossformer2":
                run_restore(np.zeros(SR, dtype="float32"), "cpu")
        got.append(name)
    return {"ok": True, "downloaded": got, "cache": str(cache_dir())}


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m khordegir.voice_ml", description=__doc__.split("\n")[0])
    ap.add_argument("src", nargs="?")
    ap.add_argument("dst", nargs="?")
    ap.add_argument("--probe", action="store_true")
    ap.add_argument("--download", action="store_true")
    ap.add_argument("--backend", default="auto", choices=("auto", "all", "none") + BACKENDS)
    ap.add_argument("--device", default="auto", help="auto | cuda | cuda:1 | cpu")
    ap.add_argument("--strength", type=float, default=1.0)
    ap.add_argument("--restore", action="store_true")
    ap.add_argument("--mix", type=float, default=None, help="AI output blended with the (dereverbed) input: 0-1")
    ap.add_argument("--dereverb", type=float, default=0.0, help="WPE dereverb amount 0-1 (0 = off)")
    ap.add_argument("--taps", type=int, default=12, help="WPE prediction taps (12 dry room, 20 echoey)")
    ap.add_argument("--breath-db", type=float, default=0.0, help="lower breaths by this many dB (0 = off)")
    a = ap.parse_args(argv)
    try:
        if a.probe:
            res = probe()
        elif a.download:
            res = download(a.backend)
        else:
            if not (a.src and a.dst):
                ap.error("src and dst are required")
            res = process(a.src, a.dst, a.backend, a.device, a.strength, a.restore, a.mix, a.dereverb, a.taps, a.breath_db)
    except Exception as e:  # reported as JSON so the caller can fall back to the DSP chain with a clear message
        print(json.dumps({"ok": False, "error": f"{type(e).__name__}: {e}"}))
        return 1
    print(json.dumps(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
