// Closed-loop room simulation for the vibe music echo guard (vibe-echo.js) with REAL audio.
//   node tools/vibe_echo_sim.cjs music.f32 voice.f32 [--snr dB] [--noise dB] [--clip] [--rt60 s] [--delay ms]
// Inputs: mono float32 PCM at 16 kHz (ffmpeg -ac 1 -ar 16000 -f f32le). The music plays through a "speaker" (optional
// soft clipping), a room (direct sound + a decaying cloud of reflections, RT60) into the mic with a delay, plus fan
// noise and your voice (the clip repeated every 8 s from 4 s on). Every 50 ms the guard sees the mic and the music
// reference the way the Studio does (windowed FFT → band powers) and its "speaking" verdict ducks the music by 10 dB
// with the player's ramps — so pumping would show. Prints JSON: false ducks while only music plays, voice hit rate.
"use strict";
const fs = require("fs");
const path = require("path");
const mod = { exports: {} };
new Function("module", fs.readFileSync(path.join(__dirname, "../khordegir/live_ui/vibe-echo.js"), "utf8"))(mod);
const E = mod.exports;

const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(k); return i >= 0 ? (args[i + 1] === undefined ? true : isNaN(+args[i + 1]) ? true : +args[i + 1]) : d; };
const read = (f) => { const b = fs.readFileSync(f); return new Float32Array(b.buffer, b.byteOffset, b.length / 4); };
const music = read(args[0]), voiceClip = read(args[1]);
const FS = 16000, TICK = 800, FFT = 1024, SECS = Math.min(36, music.length / FS);
const snrDb = opt("--snr", 0), noiseDb = opt("--noise", -55), clip = args.includes("--clip"), rt60 = opt("--rt60", 0.5), delayMs = opt("--delay", 120);
let seed = 12345; const rnd = () => ((seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648);
const gauss = () => { let u = 0; for (let i = 0; i < 6; i += 1) u += rnd(); return (u - 3) / 1.22; };

// room: direct path at the delay, then reflections decaying 60 dB over rt60
const taps = [{ d: Math.round(delayMs * FS / 1000), g: 0.25 }];
for (let k = 0; k < 120; k += 1) {
  const t = 0.003 + rnd() * rt60;
  taps.push({ d: taps[0].d + Math.round(t * FS), g: 0.25 * 0.5 * gauss() * Math.pow(10, -3 * t / rt60) });
}
const maxD = Math.max(...taps.map((t) => t.d)) + 1;

// voice: the clip at 4 s, 12 s, 20 s, 28 s; RMS set so voice : music-in-mic ≈ snrDb (measured on the open loop below)
const N = Math.floor(SECS * FS);
const voice = new Float32Array(N);
for (let s0 = 4 * FS; s0 < N; s0 += 8 * FS) for (let i = 0; i < voiceClip.length && s0 + i < N; i += 1) voice[s0 + i] = voiceClip[i];
const rms = (x) => Math.sqrt(x.reduce((a, v) => a + v * v, 0) / x.length);
const leakGuess = rms(music.subarray(0, N)) * Math.sqrt(taps.reduce((a, t) => a + t.g * t.g, 0));
const vr = rms(voiceClip.filter((v) => Math.abs(v) > 1e-3));
const vGain = leakGuess / vr * Math.pow(10, snrDb / 20);
const truth = []; // voice active per tick (clean voice RMS above -40 dB relative to its own level)
for (let t = 0; t + TICK <= N; t += TICK) truth.push(rms(voice.subarray(t, t + TICK)) > vr * 0.1);

// FFT (radix 2) + Blackman window like the browser analyser
const win = Float64Array.from({ length: FFT }, (_, i) => 0.42 - 0.5 * Math.cos(2 * Math.PI * i / (FFT - 1)) + 0.08 * Math.cos(4 * Math.PI * i / (FFT - 1)));
function specDb(x, end) {
  const re = new Float64Array(FFT), im = new Float64Array(FFT);
  for (let i = 0; i < FFT; i += 1) { const j = end - FFT + i; re[i] = (j >= 0 ? x[j] : 0) * win[i]; }
  for (let i = 1, j = 0; i < FFT; i += 1) { let bit = FFT >> 1; for (; j & bit; bit >>= 1) j ^= bit; j ^= bit; if (i < j) { [re[i], re[j]] = [re[j], re[i]]; [im[i], im[j]] = [im[j], im[i]]; } }
  for (let len = 2; len <= FFT; len <<= 1) {
    const ang = -2 * Math.PI / len;
    for (let i = 0; i < FFT; i += len) for (let k = 0; k < len / 2; k += 1) {
      const wr = Math.cos(ang * k), wi = Math.sin(ang * k), a = i + k, b = a + len / 2;
      const xr = re[b] * wr - im[b] * wi, xi = re[b] * wi + im[b] * wr;
      re[b] = re[a] - xr; im[b] = im[a] - xi; re[a] += xr; im[a] += xi;
    }
  }
  const out = new Float32Array(FFT / 2);
  for (let i = 0; i < FFT / 2; i += 1) out[i] = 20 * Math.log10(Math.hypot(re[i], im[i]) / FFT + 1e-12);
  return out;
}

const g = E.createGuard();
const ref = new Float32Array(N), mic = new Float32Array(N);
let duck = 1, duckTarget = 1, lastVoice = -1e9;
const res = { ticks: 0, musicOnly: 0, falseDucks: 0, voiceTicks: 0, hits: 0, lag: null, meterDropDb: [] };
for (let t = 0; t + TICK <= N; t += TICK) {
  for (let i = t; i < t + TICK; i += 1) {
    duck += (duckTarget - duck) * (duckTarget < duck ? 1 / (0.12 * FS) * 5 : 1 / (0.8 * FS) * 5); // player-like ramps
    let r = music[i] * 0.6 * duck;
    ref[i] = r;
    let sp = 0;
    for (const tp of taps) { const j = i - tp.d; if (j >= 0) sp += ref[j] * tp.g; }
    if (clip) sp = Math.tanh(sp * 3) / 3; // a small speaker pushed hard
    mic[i] = sp + voice[i] * vGain * 0.6 + Math.pow(10, noiseDb / 20) * gauss();
  }
  const end = t + TICK;
  const bandsM = E.bandPowers(specDb(mic, end), FS, FFT), bandsR = E.bandPowers(specDb(ref, end), FS, FFT);
  const level = 20 * Math.log10(rms(mic.subarray(Math.max(0, end - FFT), end)) + 1e-6);
  const o = g.update(bandsM, bandsR, level, 0.05);
  // the player: duck while speaking, come back 450 ms after
  const now = t / FS;
  if (o.speaking) { lastVoice = now; duckTarget = Math.pow(10, -10 / 20); } else if (now - lastVoice > 0.45) duckTarget = 1;
  const k = res.ticks++; const v = truth[k];
  if (now < 2.5) continue; // the Record countdown
  // only-music ticks: no voice in this tick or the 300 ms before/after (voice onsets/tails are neither)
  const near = truth.slice(Math.max(0, k - 6), k + 7).some(Boolean);
  if (!near) { res.musicOnly += 1; if (o.speaking) res.falseDucks += 1; res.meterDropDb.push(o.cleanDb - level); }
  if (v) { res.voiceTicks += 1; if (o.speaking) res.hits += 1; if (duckTarget < 1) res.duckedVoice = (res.duckedVoice || 0) + 1; else if (process.env.DBG2) console.error("MISS", now.toFixed(2), o.voicedBands, o.marginDb.toFixed(1), o.voiceLevelDb.toFixed(1), level.toFixed(1), (o.cleanDb-level).toFixed(1)); }
  res.lag = o.lagMs;
}
const drop = res.meterDropDb.sort((a, b) => a - b);
process.stdout.write(JSON.stringify({ snrDb, noiseDb, clip, rt60, delayMs, falseDuckRate: +(res.falseDucks / res.musicOnly).toFixed(3),
  voiceHitRate: +(res.hits / res.voiceTicks).toFixed(3), duckedDuringVoice: +((res.duckedVoice || 0) / res.voiceTicks).toFixed(3), lagMs: res.lag, meterDropMedianDb: +drop[drop.length >> 1].toFixed(1),
  meterDropWorstDb: +drop[drop.length - 1].toFixed(1) }) + "\n");
