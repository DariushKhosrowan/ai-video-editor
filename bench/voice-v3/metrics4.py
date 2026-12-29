"""v3 metrics: v2's STOI/ESTOI/DNSMOS + lav-specific ones against the clean reference (all after lag alignment and
loudness matching): LSD (log-spectral distance, dB, lower = closer to the clean voice), hum (50 Hz+harmonics level in
the pauses, dBFS after matching), plosive (peak 20-ms energy < 120 Hz relative to clean, dB), sib (95th pct 5-9 kHz
frame energy relative to clean, dB; 0 = same as clean)."""
import sys, json, numpy as np, soundfile as sf
from scipy.signal import resample_poly, correlate, stft, butter, sosfilt
from pystoi import stoi
from speechmos import dnsmos
def load(p, sr):
    x, s = sf.read(p, dtype="float64", always_2d=True); x = x.mean(1)
    return resample_poly(x, sr, s) if s != sr else x
ref48 = load(sys.argv[1], 48000); ref = resample_poly(ref48, 1, 3)
def bandE(x, lo, hi, sr=48000):
    y = sosfilt(butter(4, [lo, hi] if lo else hi, "bandpass" if lo else "lowpass", fs=sr, output="sos"), x)
    f = len(y) // 960 * 960; return 10 * np.log10(np.mean(y[:f].reshape(-1, 960) ** 2, 1) + 1e-12)
for f in sys.argv[2:]:
    y48 = load(f, 48000); y = resample_poly(y48, 1, 3)
    n = min(len(ref), len(y), 16000 * 20)
    c = correlate(y[:n], ref[:n], mode="full", method="fft"); lag = int(np.argmax(np.abs(c[n-1-8000:n-1+8000]))) - 8000
    yy = y[lag:] if lag > 0 else np.concatenate([np.zeros(-lag), y]); m = min(len(ref), len(yy)); r, yy = ref[:m], yy[:m]
    y48 = y48[lag * 3:] if lag > 0 else np.concatenate([np.zeros(-lag * 3), y48]); M = min(len(ref48), len(y48)); r48, y48 = ref48[:M], y48[:M]
    g = np.sqrt(np.mean(r48 ** 2) / (np.mean(y48 ** 2) + 1e-12)); y48 = y48 * g
    d = dnsmos.run((yy / (np.max(np.abs(yy)) + 1e-9)).astype(np.float32), sr=16000)
    _, _, R = stft(r48, 48000, nperseg=2048); _, _, Y = stft(y48, 48000, nperseg=2048)
    act = 10 * np.log10(np.sum(np.abs(R) ** 2, 0) + 1e-12); act = act > np.max(act) - 40
    lsd = np.mean(np.sqrt(np.mean((10 * np.log10(np.abs(R[:, act]) ** 2 + 1e-10) - 10 * np.log10(np.abs(Y[:, act]) ** 2 + 1e-10)) ** 2, 0)))
    er = bandE(r48, 0, 2000)  # speech activity per 20 ms
    pause = er < np.max(er) - 45
    hum = 10 * np.log10(np.mean([10 ** (v / 10) for v in bandE(y48, 45, 55)[pause[:len(bandE(y48, 45, 55))]]]) + 1e-12) if pause.any() else -120
    pl = float(np.max(bandE(y48, 0, 120)) - np.max(bandE(r48, 0, 120)))
    sib = float(np.percentile(bandE(y48, 5000, 9000), 95) - np.percentile(bandE(r48, 5000, 9000), 95))
    # best-lag STOI/ESTOI (-10..120 samples @16 kHz, the same window for every file): the xcorr peak flips between near-equal lags (-3 / 12) from run
    # to run, which moves ESTOI by ±0.006; scoring every file at its own best alignment compares the audio, not the lag
    def at(L, ext):
        z = y[L:] if L > 0 else np.concatenate([np.zeros(-L), y]); k = min(len(ref), len(z))
        return float(stoi(ref[:k], z[:k], 16000, extended=ext))
    lags = range(-10, 121, 2)  # same window for every file
    es = {L: at(L, True) for L in lags}; Lb = max(es, key=es.get)
    print(json.dumps({"file": f.split("/")[-1], "lag": lag, "best_lag": Lb, "estoi_best": round(es[Lb], 3), "stoi_best": round(at(Lb, False), 3), "stoi": round(float(stoi(r, yy, 16000)), 3), "estoi": round(float(stoi(r, yy, 16000, extended=True)), 3),
        "sig": round(float(d["sig_mos"]), 2), "bak": round(float(d["bak_mos"]), 2), "ovrl": round(float(d["ovrl_mos"]), 2),
        "lsd": round(float(lsd), 2), "hum50": round(float(hum), 1), "plosive_db": round(pl, 1), "sib_db": round(sib, 1)}), flush=True)
