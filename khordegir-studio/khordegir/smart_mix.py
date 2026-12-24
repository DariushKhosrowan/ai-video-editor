"""Smart mix: background music laid under the voice automatically, the way a broadcast / podcast engineer rides it.

Nothing to set by hand — ``music.mix`` (Finish) and ``mix_preview`` (Export → Listen to the mix) use it whenever the
music spec says ``auto`` (the default, "Auto (smart)" in the Studio). Manual settings (a level + a side-chain duck)
still work exactly as before.

1. Analysis (16 kHz, 10 ms frames, numpy only, streamed — a 2 h video never sits in memory):
   * the voice: speech activity (energy over the noise floor + spectral flatness, smoothed, breaths and commas held),
     BS.1770 / EBU R128 loudness (K-weighting, gated integrated, momentary 400 ms, short-term 3 s), its spectral
     centroid and formant (300-3400 Hz) energy;
   * the music bed as it lies under the video: loudness, its energy in the 1-4 kHz speech-presence band (how much it
     fights the words), its section changes (novelty of the band energies), and each track's tempo (bar-length loops).
2. Levels: under speech the music sits ``LU_UNDER`` (18-24 LU) under the voice — busier music in the presence band goes
   lower; in pauses longer than 1.2 s it rises toward 8-12 LU under; in long gaps, the intro and the outro it plays at
   full bed level (4 LU under). Loud sections of the music are ridden down (half their excess, at most 4 dB).
   The strength (Subtle / Balanced / Music-forward) shifts all three by +3 / 0 / -3 LU.
3. Ducking that sounds human: the gain curve is computed from the analysis, not by a compressor — the duck starts 0.25 s
   before the first word (look-ahead), attack ~80 ms, hold 0.25 s, release ~500 ms; gaps under 1.2 s (breaths,
   commas) never move the music, so nothing pumps. The curve is smoothed and interpolated per sample (no zipper).
4. Spectral carve: while speech is active a dynamic EQ dip (2-5 dB, Q 1) on the music at the voice's measured centroid
   (clamped to 1-4 kHz) clears room for the words; a gentle mid/side tilt (-1.5 dB mid) widens the music away from
   the centred voice. Both fade with the speech activity.
5. Musical edits: fades in and out, a swell in the pause at a chapter change (when chapter times are known), and a bed
   longer than its track loops on whole bars with a bar-long crossfade (tempo estimated from the track).
6. Safety: the whole mix is gained to the profile's loudness (-16 LUFS podcast, -14 YouTube …) and goes through a
   look-ahead true-peak limiter (4× oversampled peaks, ceiling -1.5 dBFS so the AAC stays ≤ -1 dBTP). The result is
   deterministic (same input → bit-identical output). Rendering streams 5 s chunks through numpy between ffmpeg pipes.
7. Report: ``report()`` → "Smart mix: music 21 LU under voice, ducks 9 dB, final -14.0 LUFS / -1.6 dBTP" (+ JSON).
"""
from __future__ import annotations

import math
import subprocess
import tempfile
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

try:  # numpy is optional for the Studio's core; without it ``music.mix`` falls back to the classic side-chain mix
    import numpy as np
except ImportError:  # pragma: no cover - exercised only on installs without numpy
    np = None  # type: ignore

AN_SR = 16000            # analysis rate
HOP = 160                # 10 ms frames
FPS = AN_SR // HOP       # 100 frames per second
WIN = 512                # 32 ms analysis window (Hann)
SR = 48000               # render rate
CHUNK = SR * 5           # render chunk (5 s)

STRENGTHS = {"subtle": 3.0, "balanced": 0.0, "forward": -3.0}   # LU added to every "under the voice" target
STRENGTH_LABELS = {"subtle": "Subtle", "balanced": "Balanced", "forward": "Music-forward"}
DEFAULT_STRENGTH = "balanced"
PAUSE_MIN = 1.2          # s: a gap at least this long lets the music rise
LONG_GAP = 4.0           # s: a gap at least this long plays the full bed
LEAD = 0.25              # s: the duck starts this long before speech (look-ahead)
HOLD = 0.25              # s: after speech the music waits this long before it rises
ATTACK = 0.08            # s: time constant of the duck
RELEASE = 0.5            # s: time constant of the rise
MIN_SPEECH = 0.12        # s: shorter blips (a click, a cough) are not speech
CEILING = 10 ** (-1.5 / 20)   # limiter ceiling (linear, true peak): -1.5 dBFS leaves room for the AAC encode
CARVE_RELEASE = 0.25     # s: the carve lets go a little faster than the level rises
MID_DIP = 1.5            # dB taken off the music's mid (centre) while speech is active
BED_REF = -16.0          # LUFS every track is gained to before the bed is planned


def available() -> bool:
    return np is not None


def strength_of(v: Any) -> str:
    s = str(v or "").strip().lower()
    s = {"music-forward": "forward", "music_forward": "forward", "musicforward": "forward"}.get(s, s)
    return s if s in STRENGTHS else DEFAULT_STRENGTH


# ================================================================================================ filters / features
def _kweight_mag2(freqs: "np.ndarray", fs: float) -> "np.ndarray":
    """|H(f)|² of the BS.1770 K-weighting (pre-filter high shelf + RLB high-pass) designed for ``fs``."""
    def biquad(b, a):
        z = np.exp(-1j * 2 * np.pi * freqs / fs)
        return (b[0] + b[1] * z + b[2] * z * z) / (a[0] + a[1] * z + a[2] * z * z)
    G, f0, Q = 3.999843853973347, 1681.974450955533, 0.7071752369554196
    K = math.tan(math.pi * f0 / fs)
    Vh, Vb = 10 ** (G / 20), (10 ** (G / 20)) ** 0.4996667741545416
    a0 = 1 + K / Q + K * K
    h1 = biquad([(Vh + Vb * K / Q + K * K) / a0, 2 * (K * K - Vh) / a0, (Vh - Vb * K / Q + K * K) / a0],
                [1.0, 2 * (K * K - 1) / a0, (1 - K / Q + K * K) / a0])
    f0, Q = 38.13547087602444, 0.5003270373238773
    K = math.tan(math.pi * f0 / fs)
    a0 = 1 + K / Q + K * K
    h2 = biquad([1.0, -2.0, 1.0], [1.0, 2 * (K * K - 1) / a0, (1 - K / Q + K * K) / a0])
    return np.abs(h1 * h2) ** 2


N_BANDS = 16
_FEATS = ("pk", "e_db", "flat", "cent", "pres", "form")


class FrameAnalyzer:
    """Streams interleaved float samples in, one feature row per 10 ms frame out (deterministic, chunk-independent).

    Per frame: ``pk`` K-weighted mean square summed over channels (BS.1770 power), ``e_db`` power of the channel mean,
    ``flat`` spectral flatness 100-4000 Hz, ``cent`` spectral centroid 300-5000 Hz, ``pres`` 1-4 kHz power, ``form``
    300-3400 Hz power, ``bands`` 16 log-spaced band powers (novelty, tempo)."""

    def __init__(self, channels: int = 2, sr: int = AN_SR):
        self.ch, self.sr = channels, sr
        self.pad = (WIN - HOP) // 2
        self.buf = np.zeros((self.pad, channels))
        self.n_in = 0
        self.rows: Dict[str, List["np.ndarray"]] = {k: [] for k in _FEATS + ("bands",)}
        self.win = np.hanning(WIN + 2)[1:-1]
        sw2 = float((self.win ** 2).sum())
        f = np.fft.rfftfreq(WIN, 1.0 / sr)
        c = np.full(len(f), 2.0)
        c[0] = c[-1] = 1.0
        self.c = c / WIN / sw2
        self.kc = self.c * _kweight_mag2(f, sr)
        self.f = f
        self.b_flat = (f >= 100) & (f <= 4000)
        self.b_cent = (f >= 300) & (f <= 5000)
        self.b_pres = (f >= 1000) & (f <= 4000)
        self.b_form = (f >= 300) & (f <= 3400)
        edges = np.geomspace(60, min(7000, sr / 2 - 1), N_BANDS + 1)
        self.band_idx = np.clip(np.searchsorted(edges, f) - 1, -1, N_BANDS)

    def push(self, x: "np.ndarray") -> None:
        if x.ndim == 1:
            x = x.reshape(-1, self.ch)
        self.n_in += len(x)
        self.buf = np.concatenate([self.buf, x.astype(np.float64)])
        self._run(final=False)

    def _run(self, final: bool) -> None:
        if final:
            want = -(-self.n_in // HOP)
            have = sum(len(r) for r in self.rows["pk"])
            left = want - have
            if left <= 0:
                return
            need = (left - 1) * HOP + WIN
            if len(self.buf) < need:
                self.buf = np.concatenate([self.buf, np.zeros((need - len(self.buf), self.ch))])
            nf = left
        else:
            if len(self.buf) < WIN:
                return
            nf = (len(self.buf) - WIN) // HOP + 1
        for s in range(0, nf, 2000):
            n = min(2000, nf - s)
            seg = self.buf[s * HOP: (s + n - 1) * HOP + WIN]
            fr = np.lib.stride_tricks.sliding_window_view(seg, WIN, axis=0)[::HOP][:n]  # (n, ch, WIN)
            P = np.abs(np.fft.rfft(fr * self.win, axis=-1)) ** 2                      # (n, ch, F)
            Pm = np.abs(np.fft.rfft(fr.mean(axis=1) * self.win, axis=-1)) ** 2        # (n, F)
            self.rows["pk"].append((P * self.kc).sum(axis=(1, 2)))
            e = (Pm * self.c).sum(axis=1)
            self.rows["e_db"].append(10 * np.log10(e + 1e-12))
            pb = Pm[:, self.b_flat] + 1e-12
            self.rows["flat"].append(np.exp(np.log(pb).mean(axis=1)) / pb.mean(axis=1))
            pc = Pm[:, self.b_cent]
            self.rows["cent"].append((pc * self.f[self.b_cent]).sum(axis=1) / (pc.sum(axis=1) + 1e-12))
            self.rows["pres"].append((Pm[:, self.b_pres] * self.c[self.b_pres]).sum(axis=1))
            self.rows["form"].append((Pm[:, self.b_form] * self.c[self.b_form]).sum(axis=1))
            bands = np.zeros((n, N_BANDS))
            ok = (self.band_idx >= 0) & (self.band_idx < N_BANDS)
            for b in range(N_BANDS):
                sel = ok & (self.band_idx == b)
                if sel.any():
                    bands[:, b] = (Pm[:, sel] * self.c[sel]).sum(axis=1)
            self.rows["bands"].append(bands)
        self.buf = self.buf[nf * HOP:]

    def result(self) -> Dict[str, "np.ndarray"]:
        self._run(final=True)
        out = {k: (np.concatenate(v) if v else np.zeros(0)) for k, v in self.rows.items() if k != "bands"}
        out["bands"] = np.concatenate(self.rows["bands"]) if self.rows["bands"] else np.zeros((0, N_BANDS))
        n = -(-self.n_in // HOP)
        return {k: v[:n] for k, v in out.items()}


def analyze_array(x: "np.ndarray", channels: int = 2, sr: int = AN_SR) -> Dict[str, "np.ndarray"]:
    a = FrameAnalyzer(channels, sr)
    a.push(np.asarray(x, dtype=np.float64).reshape(-1, channels) if np.ndim(x) == 1 and channels > 1 else np.asarray(x, dtype=np.float64))
    return a.result()


def analyze_cmd(cmd: List[str], channels: int = 2) -> Dict[str, "np.ndarray"]:
    """Run an ffmpeg command that writes f32le at 16 kHz to stdout; analyse the stream as it arrives."""
    a = FrameAnalyzer(channels, AN_SR)
    with tempfile.TemporaryFile() as err:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=err)
        assert p.stdout is not None
        step = AN_SR * 10 * channels * 4
        while True:
            b = _read_exact(p.stdout, step)
            if b:
                a.push(np.frombuffer(b[: len(b) // (4 * channels) * 4 * channels], dtype=np.float32).reshape(-1, channels))
            if len(b) < step:
                break
        rc = p.wait()
        if rc != 0:
            err.seek(0)
            raise RuntimeError("ffmpeg (smart mix analysis) failed:\n" + err.read().decode("utf-8", "replace")[-1500:])
    return a.result()


def _read_exact(stream, n: int) -> bytes:
    chunks, got = [], 0
    while got < n:
        b = stream.read(n - got)
        if not b:
            break
        chunks.append(b)
        got += len(b)
    return b"".join(chunks)


# ================================================================================================ loudness (BS.1770)
def _lufs(p: float) -> float:
    return -0.691 + 10 * math.log10(p) if p > 0 else -70.0


def integrated(pk: "np.ndarray") -> float:
    """Gated integrated loudness (BS.1770-4: 400 ms blocks, 75 % overlap, -70 LUFS absolute, -10 LU relative gate)."""
    n = len(pk) // 10
    if n < 4:
        return _lufs(float(np.mean(pk))) if len(pk) else -70.0
    sb = pk[: n * 10].reshape(n, 10).mean(axis=1)
    blocks = np.convolve(sb, np.ones(4) / 4, mode="valid")
    lb = -0.691 + 10 * np.log10(blocks + 1e-20)
    keep = lb > -70
    if not keep.any():
        return -70.0
    rel = _lufs(float(blocks[keep].mean())) - 10
    keep &= lb > rel
    return round(_lufs(float(blocks[keep].mean())), 3) if keep.any() else -70.0


def _movavg(x: "np.ndarray", n: int) -> "np.ndarray":
    """Centred moving average with edge padding (length kept)."""
    if n <= 1 or len(x) == 0:
        return x.astype(np.float64)
    xp = np.pad(x.astype(np.float64), (n // 2, n - 1 - n // 2), mode="edge")
    c = np.cumsum(np.concatenate([[0.0], xp]))
    return (c[n:] - c[:-n]) / n


def momentary(pk: "np.ndarray") -> "np.ndarray":
    """Momentary loudness (400 ms) per frame, LUFS."""
    return -0.691 + 10 * np.log10(_movavg(pk, 40) + 1e-20)


def short_term(pk: "np.ndarray") -> "np.ndarray":
    """Short-term loudness (3 s) per frame, LUFS."""
    return -0.691 + 10 * np.log10(_movavg(pk, 300) + 1e-20)


# ================================================================================================ voice activity
def vad(feat: Dict[str, "np.ndarray"]) -> "np.ndarray":
    """Per-frame speech activity (bool): energy over an adaptive floor, not noise-flat, smoothed; blips dropped and
    20-150 ms holes inside words filled."""
    e = np.maximum(feat["e_db"], -100.0)
    n = len(e)
    if n == 0:
        return np.zeros(0, bool)
    top = float(np.percentile(e, 95))
    if top < -75:
        return np.zeros(n, bool)
    floor = float(np.percentile(e, 10))
    thr = min(max(floor + 9.0, top - 30.0), top - 12.0)
    raw = (e > thr) & ((feat["flat"] < 0.5) | (e > thr + 10.0))
    sm = _movavg(raw.astype(np.float64), 5) > 0.5
    segs = _segments(sm)
    segs = _merge(segs, int(0.15 * FPS))
    out = np.zeros(n, bool)
    for s, t in segs:
        if t - s >= int(MIN_SPEECH * FPS):
            out[s:t] = True
    return out


def _segments(m: "np.ndarray") -> List[Tuple[int, int]]:
    if len(m) == 0:
        return []
    d = np.diff(np.concatenate([[0], m.astype(np.int8), [0]]))
    return list(zip(np.flatnonzero(d == 1).tolist(), np.flatnonzero(d == -1).tolist()))


def _merge(segs: List[Tuple[int, int]], gap: int) -> List[Tuple[int, int]]:
    out: List[Tuple[int, int]] = []
    for s, t in segs:
        if out and s - out[-1][1] < gap:
            out[-1] = (out[-1][0], t)
        else:
            out.append((s, t))
    return out


# ================================================================================================ music analysis
def busyness(m: Dict[str, "np.ndarray"]) -> float:
    """0 (sparse in the speech band) … 1 (fills 1-4 kHz): from the bed's presence-band share of its energy."""
    e = 10 ** (m["e_db"] / 10)
    act = m["e_db"] > (np.percentile(m["e_db"], 90) - 25 if len(e) else 0)
    if not act.any():
        return 0.0
    frac = float(m["pres"][act].sum() / (e[act].sum() + 1e-20))
    return float(np.clip((10 * math.log10(frac + 1e-9) + 16.0) / 10.0, 0.0, 1.0))


def sections(m: Dict[str, "np.ndarray"], min_gap: float = 8.0) -> List[float]:
    """Times (s) where the music changes section: novelty between the 4 s before and after in log band energies."""
    b = np.log10(m["bands"] + 1e-10)
    n = len(b) // 50
    if n < 20:
        return []
    hb = b[: n * 50].reshape(n, 50, -1).mean(axis=1)   # 0.5 s blocks
    w = 8
    nov = np.zeros(n)
    for i in range(w, n - w):
        a, c = hb[i - w:i].mean(axis=0), hb[i:i + w].mean(axis=0)
        nov[i] = float(np.sqrt(((a - c) ** 2).mean()))
    if not nov.any():
        return []
    thr = max(0.25, float(np.percentile(nov[w:n - w], 90)))
    out: List[float] = []
    for i in np.argsort(-nov):
        if nov[i] < thr:
            break
        t = i * 0.5
        if all(abs(t - x) >= min_gap for x in out):
            out.append(t)
    return sorted(round(x, 2) for x in out)


def tempo(m: Dict[str, "np.ndarray"], seconds: float = 90.0) -> Optional[float]:
    """Beats per minute from the autocorrelation of the spectral flux (60-180 BPM); None when there is no clear beat."""
    b = np.log10(m["bands"][: int(seconds * FPS)] + 1e-10)
    if len(b) < 10 * FPS:
        return None
    flux = np.maximum(0.0, np.diff(b, axis=0)).sum(axis=1)
    flux = np.maximum(0.0, flux - _movavg(flux, FPS))
    if not flux.any():
        return None
    f = np.fft.rfft(flux - flux.mean(), 2 * len(flux))
    ac = np.fft.irfft(np.abs(f) ** 2)[: len(flux)]
    if ac[0] <= 0:
        return None
    lo, hi = int(60 * FPS / 180), int(60 * FPS / 60)
    k = lo + int(np.argmax(ac[lo:hi + 1]))
    if ac[k] / ac[0] < 0.1:
        return None
    if 0 < k < len(ac) - 1:  # parabolic refinement
        y0, y1, y2 = ac[k - 1], ac[k], ac[k + 1]
        den = y0 - 2 * y1 + y2
        k = k + (0.5 * (y0 - y2) / den if den else 0.0)
    return round(60.0 * FPS / k, 2)


def track_info(m: Dict[str, "np.ndarray"], dur: float) -> Dict[str, Any]:
    """One track's loudness, tempo and where its music really ends (before a dying tail), for the loop plan."""
    lufs = integrated(m["pk"])
    st = short_term(m["pk"])
    alive = np.flatnonzero(st > lufs - 10)
    end = float(alive[-1] / FPS) if len(alive) else dur
    return {"lufs": round(lufs, 2), "bpm": tempo(m), "end": round(min(dur, end + 1.0), 2), "busy": round(busyness(m), 3)}


def loop_plan(info: Dict[str, Any], dur: float, xfade: Optional[float]) -> Tuple[float, float]:
    """(length to use, crossfade into the next) for one repeat of a track: whole bars from its start + a bar-long
    crossfade when it has a clear tempo; otherwise the track up to its tail with the default crossfade."""
    want_x = float(xfade) if xfade else 3.0
    bpm = info.get("bpm")
    end = float(info.get("end") or dur)
    if bpm:
        bar = 4 * 60.0 / float(bpm)
        nb = max(1, round(want_x / bar))
        xf = min(8.0, max(1.0, nb * bar))
        k = math.floor((end - xf) / bar)
        if k * bar >= 30.0:
            return round(k * bar + xf, 3), round(xf, 3)
    xf = max(0.5, min(want_x, dur / 3))
    return round(min(dur, end + xf * 0.5), 3), round(xf, 3)


# ================================================================================================ the plan
def levels(busy: float, strength: str) -> Dict[str, float]:
    """LU under the voice for each state (pure)."""
    sh = STRENGTHS[strength_of(strength)]
    return {"under": round(float(np.clip(18.0 + 6.0 * busy + sh, 14.0, 28.0)), 2),
            "pause": round(float(np.clip(8.0 + 4.0 * busy + sh, 5.0, 16.0)), 2),
            "full": round(float(np.clip(4.0 + sh, 1.0, 9.0)), 2)}


def _smooth_asym(x: "np.ndarray", down_tau: float, up_tau: float) -> "np.ndarray":
    """One-pole smoothing with separate time constants for falling (attack) and rising (release) values."""
    ad, au = 1 - math.exp(-1.0 / (down_tau * FPS)), 1 - math.exp(-1.0 / (up_tau * FPS))
    y = np.empty(len(x))
    v = float(x[0]) if len(x) else 0.0
    xs = x.tolist()
    for i, t in enumerate(xs):
        v += (t - v) * (ad if t < v else au)
        y[i] = v
    return y


def plan(voice: Dict[str, "np.ndarray"], music: Dict[str, "np.ndarray"], *, target_lufs: float = -16.0,
         strength: str = DEFAULT_STRENGTH, offset: float = 0.0, total: Optional[float] = None,
         chapters: Sequence[float] = (), widen: bool = True) -> Dict[str, Any]:
    """Everything the render needs, per 10 ms frame: music gain (dB), carve depth (dB), mid dip (dB), plus the
    mix gain to the target loudness and the numbers for the report. Pure and deterministic."""
    n = len(voice["pk"])
    mus = {k: _fit(v, n, k) for k, v in music.items()}
    speech = vad(voice)
    V = integrated(voice["pk"]) if speech.any() else target_lufs
    Mref = integrated(mus["pk"])
    busy = busyness(mus) if n else 0.0
    lv = levels(busy, strength)
    dur = n / FPS
    total = float(total) if total else offset + dur
    at_start, at_end = offset <= 0.05, offset + dur >= total - 0.05
    # ---- where the music may rise: gaps between "talk spans" (speech with breaths and commas < 1.2 s held)
    spans = _merge(_segments(speech), int(PAUSE_MIN * FPS))
    lu = np.full(n, lv["under"])
    act = np.zeros(n)
    lead, hold = int(LEAD * FPS), int(HOLD * FPS)
    chap = [c - offset for c in chapters or () if offset - 1 <= c <= offset + dur + 1]

    def gap_level(a: int, b: int, edge: bool) -> float:
        g = (b - a) / FPS
        lvl = lv["full"] if (edge or g >= LONG_GAP) else lv["pause"]
        if lvl > lv["full"] and any(a / FPS - 0.5 <= c <= b / FPS + 0.5 for c in chap):
            lvl = (lv["pause"] + lv["full"]) / 2  # a gentle swell into the new chapter
        return lvl
    if not spans:
        lu[:] = lv["full"]
    else:
        s0 = spans[0][0]
        if s0 > 0 and (at_start or s0 / FPS >= PAUSE_MIN):                      # intro
            lu[:max(0, s0 - lead)] = gap_level(0, s0, at_start)
        for (_, t), (s, _) in zip(spans, spans[1:]):                             # pauses between talk spans
            a, b = t + hold, s - lead
            if b > a:
                lu[a:b] = gap_level(t, s, False)
        tl = spans[-1][1]
        if n > tl and (at_end or (n - tl) / FPS >= PAUSE_MIN):                  # outro
            lu[min(n, tl + hold):] = gap_level(tl, n, at_end)
        for s, t in spans:
            act[max(0, s - lead):min(n, t + hold)] = 1.0
    g_db = _movavg(_smooth_asym(-lu, ATTACK, RELEASE), 7)
    act = np.clip(_movavg(_smooth_asym(act, CARVE_RELEASE, ATTACK), 7), 0, 1)  # in with the duck, out soon after the words
    # ---- ride loud sections of the music (half their excess over the bed's level, at most 4 dB down / 2 dB up)
    st = short_term(mus["pk"])
    ride = np.where(st > Mref - 15, np.clip(-0.5 * (st - Mref), -4.0, 2.0), 0.0)
    ride = _movavg(ride, FPS)
    music_gain = (V - Mref) + g_db + ride            # dB on the bed so it sits at V - lu
    # ---- spectral carve centred on the voice's own centroid, deeper for busier music and a dull voice
    cents = voice["cent"][speech] if speech.any() else np.array([1800.0])
    fc = float(np.clip(np.median(cents), 1000.0, 4000.0))
    form_share = float(voice["form"][speech].sum() / (10 ** (voice["e_db"][speech] / 10)).sum()) if speech.any() else 1.0
    depth = float(np.clip(2.0 + 3.0 * busy + (1.0 if form_share < 0.5 else 0.0), 2.0, 5.0))
    carve = depth * act
    mid = (MID_DIP * act) if widen else np.zeros(n)
    # ---- predicted loudness of the mix → one gain to the target
    pres_share = np.clip(mus["pres"] / (10 ** (mus["e_db"] / 10) + 1e-20), 0, 1)
    m_eff = mus["pk"] * 10 ** (music_gain / 10) * (1 + 0.6 * pres_share * (10 ** (-carve / 10) - 1))
    mix_pred = integrated(voice["pk"] + m_eff)
    mix_gain = float(np.clip(target_lufs - mix_pred, -24.0, 24.0)) if mix_pred > -69 else 0.0
    # ---- report numbers (from the analysis: what lies under the words, what the pauses get)
    sp = speech & (mus["pk"] > 1e-9)
    under_meas = V - _lufs(float(m_eff[sp].mean())) if sp.any() else lv["under"]
    pz = (~speech) & (lu < lv["under"] - 1) & (mus["pk"] > 1e-9)
    pause_meas = V - _lufs(float(m_eff[pz].mean())) if pz.any() else None
    return {"frames": n, "speech": speech, "music_gain_db": music_gain, "carve_db": carve, "mid_db": mid,
            "fc": round(fc, 1), "mix_gain_db": round(mix_gain, 3), "target_lufs": float(target_lufs),
            "report": {"voice_lufs": round(V, 1), "music_lufs": round(Mref, 1), "busy": round(busy, 2),
                       "strength": strength_of(strength), "levels": lv,
                       "music_lu_under_voice": round(float(under_meas), 1),
                       "music_lu_under_voice_pauses": round(float(pause_meas), 1) if pause_meas is not None else None,
                       "duck_db": round(lv["under"] - lv["pause"], 1), "carve_db": round(depth, 1), "carve_hz": round(fc),
                       "speech_share": round(float(speech.mean()), 3) if n else 0.0, "pauses": _count_gaps(spans, n),
                       "music_sections": sections(mus), "predicted_lufs": round(mix_pred + mix_gain, 1),
                       "chapters": len(chap)}}


def _count_gaps(spans: List[Tuple[int, int]], n: int) -> int:
    return max(0, len(spans) - 1)


def _fit(v: "np.ndarray", n: int, name: str = "") -> "np.ndarray":
    if len(v) >= n:
        return v[:n]
    pad = np.full((n - len(v),) + v.shape[1:], -120.0 if name == "e_db" else 0.0)
    return np.concatenate([v, pad])


# ================================================================================================ render
def _kaiser(t: "np.ndarray", half: float, beta: float = 8.0) -> "np.ndarray":
    r = np.clip(1 - (t / half) ** 2, 0, None)
    return np.i0(beta * np.sqrt(r)) / np.i0(beta)


_TP_TAPS = None


def _tp_taps() -> List["np.ndarray"]:
    global _TP_TAPS
    if _TP_TAPS is None:
        k = np.arange(-7, 9, dtype=np.float64)
        taps = []
        for p in (1, 2, 3):
            t = k - p / 4.0
            h = np.sinc(t) * _kaiser(t, 8.5)
            taps.append(h / h.sum())
        _TP_TAPS = taps
    return _TP_TAPS


def sample_true_peak(x: "np.ndarray") -> "np.ndarray":
    """Per sample, the largest |value| of the 4× oversampled signal around it (x: (n, ch))."""
    a = np.abs(x).max(axis=1)
    xp = np.pad(x, ((7, 8), (0, 0)))
    for h in _tp_taps():
        y = np.lib.stride_tricks.sliding_window_view(xp, 16, axis=0)[: len(x)] @ h   # (n, ch): between n and n+1
        m = np.abs(y).max(axis=1)
        a = np.maximum(a, m)
        a[1:] = np.maximum(a[1:], m[:-1])
    return a


def true_peak_db(x: "np.ndarray") -> float:
    p = float(sample_true_peak(np.atleast_2d(x.T).T if x.ndim == 1 else x).max()) if len(x) else 0.0
    return 20 * math.log10(p) if p > 0 else -120.0


class Limiter:
    """Look-ahead true-peak limiter: gain = min of the needed gain over ±7 ms, averaged over ±4 ms (so it never
    exceeds what any peak nearby needs), per 1 ms block, interpolated per sample. Works on 5 s chunks with context
    from both neighbours, so the output does not depend on the chunking."""
    CTX = 4096
    B = 48

    def __init__(self, ceiling: float = CEILING, channels: int = 2):
        self.c, self.ch = ceiling, channels
        self.prev: Optional["np.ndarray"] = None
        self.before = np.zeros((0, channels))
        self.reduced = 0.0  # deepest gain reduction (dB), for the report
        self.pos = 0        # stream position of the chunk being processed (the 1 ms blocks sit on a fixed grid)

    def push(self, x: "np.ndarray") -> "np.ndarray":
        if self.prev is None:
            self.prev = x
            return np.zeros((0, self.ch))
        out = self._process(self.before, self.prev, x[: self.CTX])
        self.before = np.concatenate([self.before, self.prev])[-self.CTX:]
        self.pos += len(self.prev)
        self.prev = x
        return out

    def flush(self) -> "np.ndarray":
        if self.prev is None:
            return np.zeros((0, self.ch))
        out = self._process(self.before, self.prev, np.zeros((0, self.ch)))
        self.prev = None
        return out

    def _process(self, before, cur, after) -> "np.ndarray":
        full = np.concatenate([before, cur, after])
        s, n = len(before), len(cur)
        if not len(full) or float(np.abs(full).max()) * 1.42 < self.c:
            return cur
        tp = sample_true_peak(full)
        req = np.minimum(1.0, self.c / np.maximum(tp, 1e-12))
        if req.min() >= 1.0:
            return cur
        B = self.B
        off = (self.pos - s) % B  # align the blocks to the stream, not to this chunk
        req = np.concatenate([np.ones(off), req])
        nb = -(-len(req) // B)
        rb = np.pad(req, (0, nb * B - len(req)), constant_values=1.0).reshape(nb, B).min(axis=1)
        kh, ka = 7, 4
        h = np.lib.stride_tricks.sliding_window_view(np.pad(rb, kh, constant_values=1.0), 2 * kh + 1).min(axis=1)
        a = np.lib.stride_tricks.sliding_window_view(np.pad(h, ka, mode="edge"), 2 * ka + 1).mean(axis=1)
        centers = np.arange(nb) * B + (B - 1) / 2.0
        g = np.interp(np.arange(len(full)) + off, centers, a)
        g = np.minimum(g, 1.0)[s:s + n]
        self.reduced = min(self.reduced, 20 * math.log10(max(1e-9, float(g.min()))))
        return cur * g[:, None]


def _interp_frames(curve: "np.ndarray", pos: int, n: int) -> "np.ndarray":
    """Frame curve (centred at (f + 0.5) / FPS) → per-sample values for samples pos … pos+n (render rate)."""
    t = (pos + np.arange(n)) * (FPS / SR) - 0.5
    return np.interp(t, np.arange(len(curve)), curve) if len(curve) else np.zeros(n)


def process_chunk(voice: "np.ndarray", bed: "np.ndarray", pl: Dict[str, Any], pos: int, music_only: bool = False) -> "np.ndarray":
    """One chunk of the mix (before the limiter): bed (n, 4) = music L R + its band-pass at the carve centre L R."""
    n = len(bed)
    g = 10 ** (_interp_frames(pl["music_gain_db"], pos, n) / 20)
    d = 10 ** (-_interp_frames(pl["carve_db"], pos, n) / 20)
    m = bed[:, :2] + (d - 1.0)[:, None] * bed[:, 2:4]       # peaking dip = x + (A - 1)·BP(x)
    if pl["mid_db"].any():
        mg = 10 ** (-_interp_frames(pl["mid_db"], pos, n) / 20)
        mid, side = (m[:, 0] + m[:, 1]) * 0.5 * mg, (m[:, 0] - m[:, 1]) * 0.5
        m = np.stack([mid + side, mid - side], axis=1)
    m = m * g[:, None]
    if music_only:
        return m
    return (voice + m) * (10 ** (pl["mix_gain_db"] / 20))


def render(voice_cmd: List[str], bed_cmd: List[str], enc_cmd: List[str], pl: Dict[str, Any], seconds: float,
           music_only: bool = False, progress: Optional[Callable[[float], None]] = None) -> Dict[str, Any]:
    """Stream: voice (f32le 48 kHz stereo) + bed (f32le 48 kHz, 4 ch) → numpy → limiter → encoder stdin (f32le
    48 kHz stereo). Returns the encoder's loudness summary (its graph must contain ``ebur128=peak=true``)."""
    total = int(round(seconds * SR))
    lim = Limiter(CEILING)
    with tempfile.TemporaryFile() as e1, tempfile.TemporaryFile() as e2, tempfile.TemporaryFile() as e3:
        pv = subprocess.Popen(voice_cmd, stdout=subprocess.PIPE, stderr=e1) if not music_only else None
        pb = subprocess.Popen(bed_cmd, stdout=subprocess.PIPE, stderr=e2)
        pe = subprocess.Popen(enc_cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=e3)
        assert pe.stdin is not None and pb.stdout is not None
        pos = 0
        try:
            while pos < total:
                n = min(CHUNK, total - pos)
                bed = _frames_from(pb.stdout, n, 4)
                v = _frames_from(pv.stdout, n, 2) if pv is not None else None
                out = process_chunk(v, bed, pl, pos, music_only)
                if not music_only:
                    out = lim.push(out)
                if len(out):
                    pe.stdin.write(np.clip(out, -1.0, 1.0).astype(np.float32).tobytes())
                pos += n
                if progress:
                    progress(pos / total)
            if not music_only:
                out = lim.flush()
                if len(out):
                    pe.stdin.write(np.clip(out, -CEILING, CEILING).astype(np.float32).tobytes())
        except BrokenPipeError:
            pass
        finally:
            try:
                pe.stdin.close()
            except OSError:
                pass
        rc = pe.wait()
        for p in (pv, pb):
            if p is not None:
                if p.stdout:
                    p.stdout.close()
                p.wait()
        e3.seek(0)
        log = e3.read().decode("utf-8", "replace")
        if rc != 0:
            e2.seek(0)
            raise RuntimeError("ffmpeg (smart mix encode) failed:\n" + log[-1500:] + e2.read().decode("utf-8", "replace")[-500:])
    from .voice_enhance import parse_ebur128
    m = parse_ebur128(log)
    return {"lufs": round(m["lufs"], 2), "true_peak": round(m["true_peak"], 2), "limiter_db": round(lim.reduced, 2)}


def _frames_from(stream, n: int, ch: int) -> "np.ndarray":
    b = _read_exact(stream, n * ch * 4) if stream is not None else b""
    x = np.frombuffer(b[: len(b) // (4 * ch) * 4 * ch], dtype=np.float32).reshape(-1, ch).astype(np.float64)
    if len(x) < n:
        x = np.concatenate([x, np.zeros((n - len(x), ch))])
    return x


# ================================================================================================ report
def summary_line(rep: Dict[str, Any]) -> str:
    """"Smart mix: music 21 LU under voice, ducks 9 dB, final -14.0 LUFS" (+ true peak when known)."""
    s = f"Smart mix: music {rep.get('music_lu_under_voice', 0):.0f} LU under voice, ducks {rep.get('duck_db', 0):.0f} dB"
    if rep.get("final_lufs") is not None:
        s += f", final {rep['final_lufs']:.1f} LUFS"
    if rep.get("final_true_peak") is not None:
        s += f" / {rep['final_true_peak']:.1f} dBTP"
    return s


def jsonable(rep: Dict[str, Any]) -> Dict[str, Any]:
    out = {}
    for k, v in rep.items():
        if isinstance(v, float) and not math.isfinite(v):
            v = None
        out[k] = v
    return out


__all__: Iterable[str] = ("available", "analyze_cmd", "analyze_array", "plan", "render", "process_chunk", "Limiter",
                          "integrated", "momentary", "short_term", "vad", "levels", "loop_plan", "track_info", "tempo",
                          "sections", "busyness", "summary_line", "strength_of", "true_peak_db", "sample_true_peak")
