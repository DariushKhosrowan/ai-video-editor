"""Harder synthetic BOYA-mini lav take from the clean 20 s voice: room noise, 50 Hz hum, plosive thumps, extra sibilance,
clothing rustle, mouth clicks, level swings, short room, clipped loud syllables. Deterministic (seed 7)."""
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
rng = np.random.default_rng(7)
x, sr = sf.read("/workspace/work/podcast-voice-v2/src/clean20.wav", dtype="float64", always_2d=True); x = x.mean(1)
if sr != 48000: x = resample_poly(x, 48000, sr); sr = 48000
n = len(x); t = np.arange(n) / sr
x = x / np.max(np.abs(x)) * 0.5
bp = lambda lo, hi, o=4: butter(o, [lo, hi], "bandpass", fs=sr, output="sos")
# lav tone: sibilance +8 dB (5-9 kHz), chest boom +4 dB (150-400)
y = x + 1.5 * sosfilt(bp(5000, 9000), x) + 0.6 * sosfilt(bp(150, 400), x)
# short room (RT60 ~0.3 s)
ir_n = int(0.35 * sr); ir = rng.standard_normal(ir_n) * np.exp(-6.9 * np.arange(ir_n) / (0.3 * sr)) * 0.035; ir[0] = 1
y = fftconvolve(y, ir)[:n]
# level swings: head turns / lav distance (slow ±5 dB + a quiet stretch -9 dB from 11-14 s)
g_db = 5 * np.sin(2 * np.pi * 0.11 * t) - 9 * np.clip(1 - np.abs(t - 12.5) / 1.8, 0, 1) ** 0.5
y *= 10 ** (g_db / 20)
# plosives: low thumps (20-150 Hz) at speech onsets
env = np.convolve(np.abs(x), np.ones(480) / 480, "same")
on = np.where((env[1:] > 0.04) & (env[:-1] <= 0.04))[0]
pl = on[::max(1, len(on) // 9)][:9]
lp = butter(2, 150, "lowpass", fs=sr, output="sos")
for i in pl:
    L = int(0.06 * sr); b = sosfilt(lp, rng.standard_normal(L)) * np.exp(-np.arange(L) / (0.015 * sr))
    b = b / np.max(np.abs(b)) * 0.55; y[i:i + L] += b[:n - i]
# clothing rustle: 6 bursts of band-limited noise 150-350 ms
for _ in range(6):
    i = rng.integers(0, n - sr // 2); L = int(rng.uniform(0.15, 0.35) * sr)
    r = sosfilt(bp(300, 5000, 2), rng.standard_normal(L)) * np.hanning(L) * (1 + 0.8 * (rng.random(L) > 0.97)) * 0.06; y[i:i + L] += r
# mouth clicks
for _ in range(10):
    i = rng.integers(0, n - 100); y[i:i + 24] += rng.choice([-1, 1]) * 0.25 * np.exp(-np.arange(24) / 5)
# room noise (pink-ish) + 50 Hz hum with harmonics
w = rng.standard_normal(n); pink = sosfilt(butter(1, 400, "lowpass", fs=sr, output="sos"), w) * 0.35 + w * 0.15
y += pink / np.sqrt(np.mean(pink ** 2)) * 10 ** (-44 / 20)
y += sum(10 ** ((-42 - 4 * k) / 20) * np.sin(2 * np.pi * 50 * (k + 1) * t + k) for k in range(6))
# clipping: drive the loudest syllables into a hard ceiling
y *= 1.6; y = np.clip(y, -0.98, 0.98)
sf.write("hard20.wav", y.astype(np.float32), sr, subtype="FLOAT")
sf.write("clean20_48k.wav", x.astype(np.float32), sr, subtype="FLOAT")
print("clipped samples", int(np.sum(np.abs(y) >= 0.98)), "plosives", len(pl))
