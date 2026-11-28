import fs from "node:fs";
import path from "node:path";

export const SAMPLE_RATE = 44100;

export const BUILTIN_BGM_TRACKS = [
  {
    id: "bgm-podcast-warm",
    title: "گرمای پادکست استودیو",
    en: "Warm Studio Podcast Lo-Fi",
    mood: "آرام و صمیمی",
    durationSec: 16,
    bpm: 90,
  },
  {
    id: "bgm-doc-pulse",
    title: "مستند و تحلیلی (Vox Style)",
    en: "Investigative Documentary Pulse",
    mood: "جدی و رازآلود",
    durationSec: 16,
    bpm: 100,
  },
  {
    id: "bgm-tech-minimal",
    title: "مدرن و تکنولوژی",
    en: "Clean Tech Minimalist",
    mood: "شفاف و سریع",
    durationSec: 12,
    bpm: 112,
  },
  {
    id: "bgm-cinema-rise",
    title: "سینمایی و الهام‌بخش",
    en: "Cinematic Wide Pad",
    mood: "حماسی و عمیق",
    durationSec: 16,
    bpm: 84,
  },
];

function createSeededRng(seedInit = 0x9E3779B9) {
  let state = (seedInit >>> 0) || 1;
  return () => {
    state ^= state << 13;
    state ^= state >>> 17;
    state ^= state << 5;
    return ((state >>> 0) / 4294967296) * 2 - 1;
  };
}

export function encodeWavStereo(left, right, sampleRate = SAMPLE_RATE) {
  const len = Math.min(left.length, right.length);
  const dataBytes = len * 4; // 2 channels * 16-bit
  const buf = Buffer.allocUnsafe(44 + dataBytes);

  buf.write("RIFF", 0, "ascii");
  buf.writeUInt32LE(36 + dataBytes, 4);
  buf.write("WAVEfmt ", 8, "ascii");
  buf.writeUInt32LE(16, 16); // PCM chunk size
  buf.writeUInt16LE(1, 20);  // PCM format
  buf.writeUInt16LE(2, 22);  // Stereo
  buf.writeUInt32LE(sampleRate, 24);
  buf.writeUInt32LE(sampleRate * 4, 28);
  buf.writeUInt16LE(4, 32);
  buf.writeUInt16LE(16, 34);
  buf.write("data", 36, "ascii");
  buf.writeUInt32LE(dataBytes, 40);

  let off = 44;
  for (let i = 0; i < len; i += 1) {
    const l = Math.max(-0.99, Math.min(0.99, left[i]));
    const r = Math.max(-0.99, Math.min(0.99, right[i]));
    buf.writeInt16LE(Math.round(l * 32767), off);
    buf.writeInt16LE(Math.round(r * 32767), off + 2);
    off += 4;
  }
  return buf;
}

function addSoftVoice(left, right, startSec, durSec, freq, amp, pan = 0, { attack = 0.04, harmonics = true, detuneHz = 0.7 } = {}) {
  const s0 = Math.max(0, Math.floor(startSec * SAMPLE_RATE));
  const s1 = Math.min(left.length, Math.floor((startSec + durSec) * SAMPLE_RATE));
  const attSamp = Math.max(1, Math.floor(attack * SAMPLE_RATE));
  const total = Math.max(1, s1 - s0);
  const panL = Math.cos(((pan + 1) * Math.PI) / 4);
  const panR = Math.sin(((pan + 1) * Math.PI) / 4);

  for (let idx = s0; idx < s1; idx += 1) {
    const k = idx - s0;
    const t = k / SAMPLE_RATE;
    const u = k / total;
    const envIn = k < attSamp ? k / attSamp : 1;
    const envOut = Math.pow(Math.max(0, 1 - u), 1.35);
    const env = envIn * envOut;

    let v = Math.sin(2 * Math.PI * freq * t);
    if (harmonics) {
      v += 0.34 * Math.sin(2 * Math.PI * (freq * 2 + detuneHz) * t);
      v += 0.14 * Math.sin(2 * Math.PI * (freq * 3 - detuneHz * 0.5) * t);
    }
    const sample = v * amp * env;
    left[idx] += sample * panL;
    right[idx] += sample * panR;
  }
}

export function synthesizeBgmTrackWav(trackId) {
  const meta = BUILTIN_BGM_TRACKS.find((t) => t.id === trackId) || BUILTIN_BGM_TRACKS[0];
  const dur = meta.durationSec;
  const n = Math.floor(dur * SAMPLE_RATE);
  const left = new Float32Array(n);
  const right = new Float32Array(n);
  const rng = createSeededRng(0x51A7BEEF ^ meta.id.length);

  if (meta.id === "bgm-podcast-warm") {
    // Lush Rhodes Cmaj7 - Am7 - Fmaj7 - G6 chord loop + soft lo-fi sub + warm kick/rim pulse
    const chords = [
      [130.81, 261.63, 329.63, 392.00, 493.88],
      [110.00, 220.00, 261.63, 329.63, 392.00],
      [87.31,  174.61, 220.00, 261.63, 329.63],
      [98.00,  196.00, 246.94, 293.66, 329.63],
    ];
    chords.forEach((freqs, ci) => {
      const start = ci * 4.0;
      freqs.forEach((f, fi) => {
        const pan = fi === 0 ? 0 : (fi % 2 === 0 ? -0.35 : 0.35);
        addSoftVoice(left, right, start + fi * 0.03, 3.9, f, fi === 0 ? 0.14 : 0.075, pan, { attack: 0.06 });
      });
      // Soft mid-bar Rhodes pluck
      addSoftVoice(left, right, start + 2.0, 1.7, freqs[3], 0.055, 0.25, { attack: 0.02 });
      addSoftVoice(left, right, start + 2.66, 1.2, freqs[4], 0.05, -0.25, { attack: 0.02 });
    });
    // Gentle heartbeat sub-kick every 0.667s (90 BPM)
    const step = 60 / meta.bpm;
    for (let t = 0; t < dur - 0.1; t += step * 2) {
      const s0 = Math.floor(t * SAMPLE_RATE);
      const sLen = Math.floor(0.18 * SAMPLE_RATE);
      for (let i = 0; i < sLen && s0 + i < n; i += 1) {
        const u = i / sLen;
        const f = 92 * Math.pow(0.42, u);
        const env = Math.sin(Math.min(1, u * 18) * (Math.PI / 2)) * Math.pow(1 - u, 2.4);
        const val = Math.sin(2 * Math.PI * f * (i / SAMPLE_RATE)) * 0.14 * env;
        left[s0 + i] += val;
        right[s0 + i] += val;
      }
    }
  } else if (meta.id === "bgm-doc-pulse") {
    // Investigative Documentary: Dm9 - Bbmaj7 - Gm7 - Asus4 with pulsing muted marimba/cello bass
    const chords = [
      [73.42, 146.83, 220.00, 261.63, 329.63],
      [58.27, 116.54, 174.61, 220.00, 293.66],
      [98.00, 196.00, 233.08, 293.66, 349.23],
      [110.00, 164.81, 220.00, 293.66, 329.63],
    ];
    chords.forEach((freqs, ci) => {
      const start = ci * 4.0;
      addSoftVoice(left, right, start, 3.95, freqs[0], 0.16, 0, { attack: 0.25, harmonics: false });
      addSoftVoice(left, right, start, 3.95, freqs[2], 0.06, -0.35, { attack: 0.45 });
      addSoftVoice(left, right, start, 3.95, freqs[3], 0.055, 0.35, { attack: 0.55 });
      // Subtle 8th-note documentary pluck
      for (let b = 0; b < 8; b += 1) {
        const noteF = freqs[1 + (b % 3)];
        addSoftVoice(left, right, start + b * 0.5, 0.42, noteF, 0.065, b % 2 === 0 ? -0.22 : 0.22, { attack: 0.012, harmonics: false });
      }
    });
  } else if (meta.id === "bgm-tech-minimal") {
    // Tech Minimalist 12s: Em9 -> Cmaj9 crisp glassy bell plucks + warm sub
    const chords = [
      [82.41, 164.81, 246.94, 293.66, 369.99, 493.88],
      [65.41, 130.81, 196.00, 246.94, 293.66, 392.00],
    ];
    chords.forEach((freqs, ci) => {
      const start = ci * 6.0;
      addSoftVoice(left, right, start, 5.9, freqs[0], 0.15, 0, { attack: 0.15, harmonics: false });
      for (let step = 0; step < 16; step += 1) {
        const t = start + step * (6.0 / 16);
        const f = freqs[2 + (step % 4)];
        addSoftVoice(left, right, t, 0.35, f, 0.075, (step % 4 - 1.5) * 0.28, { attack: 0.008 });
      }
    });
  } else {
    // Cinematic Rise 16s: Am - F - C - G lush wide orchestral pad
    const chords = [
      [110.00, 220.00, 261.63, 329.63, 440.00],
      [87.31,  174.61, 220.00, 261.63, 349.23],
      [65.41,  196.00, 261.63, 329.63, 392.00],
      [98.00,  196.00, 246.94, 293.66, 392.00],
    ];
    chords.forEach((freqs, ci) => {
      const start = ci * 4.0;
      freqs.forEach((f, fi) => {
        const pan = fi === 0 ? 0 : ((fi - 2) * 0.32);
        addSoftVoice(left, right, start, 4.1, f, fi === 0 ? 0.16 : 0.068, pan, { attack: 0.75, detuneHz: 1.4 });
      });
    });
  }

  // Subtle air/vinyl warmth & seamless loop edge crossfade (60ms)
  const fadeSamples = Math.floor(0.06 * SAMPLE_RATE);
  for (let i = 0; i < n; i += 1) {
    const air = rng() * 0.0018;
    let l = Math.tanh((left[i] + air) * 0.92);
    let r = Math.tanh((right[i] + air) * 0.92);
    if (i < fadeSamples) {
      const g = i / fadeSamples;
      l *= g;
      r *= g;
    } else if (i > n - fadeSamples) {
      const g = (n - i) / fadeSamples;
      l *= g;
      r *= g;
    }
    left[i] = l;
    right[i] = r;
  }

  return encodeWavStereo(left, right, SAMPLE_RATE);
}

function synthSfxSweep(dur, f0, f1, f2, gain, sub = false, delay = 0, rng = createSeededRng()) {
  const totalSec = dur + delay + 0.04;
  const n = Math.max(128, Math.floor(totalSec * SAMPLE_RATE));
  const out = new Float32Array(n);
  const startS = Math.floor(delay * SAMPLE_RATE);
  const lenS = Math.floor(dur * SAMPLE_RATE);
  let lp = 0;
  let lp2 = 0;

  for (let i = 0; i < lenS && startS + i < n; i += 1) {
    const u = i / Math.max(1, lenS - 1);
    const freq = u < 0.35
      ? f0 + (f1 - f0) * (u / 0.35)
      : f1 + ((f2 ?? f0) - f1) * ((u - 0.35) / 0.65);
    const alpha = Math.min(0.95, Math.max(0.02, (2 * Math.PI * freq) / SAMPLE_RATE));
    const noise = rng();
    lp += alpha * (noise - lp);
    lp2 += alpha * 0.5 * (lp - lp2);
    const bp = lp - lp2;
    const env = Math.sin(Math.min(1, u * 3) * (Math.PI / 2)) * Math.pow(1 - u, 1.45);
    let sample = bp * gain * env * 2.2;
    if (sub) {
      const subF = 110 * Math.pow(0.32, u);
      sample += Math.sin(2 * Math.PI * subF * (i / SAMPLE_RATE)) * gain * 0.55 * Math.pow(1 - u, 1.8);
    }
    out[startS + i] = sample;
  }
  return out;
}

function synthToneBlock(dur, freq0, freq1, amp, wave = "sine", delay = 0, attack = 0.008) {
  const totalSec = dur + delay + 0.04;
  const n = Math.max(128, Math.floor(totalSec * SAMPLE_RATE));
  const out = new Float32Array(n);
  const startS = Math.floor(delay * SAMPLE_RATE);
  const lenS = Math.floor(dur * SAMPLE_RATE);
  let phase = 0;

  for (let i = 0; i < lenS && startS + i < n; i += 1) {
    const u = i / Math.max(1, lenS - 1);
    const freq = freq0 * Math.pow(Math.max(0.05, freq1 / Math.max(1, freq0)), u);
    phase += (2 * Math.PI * freq) / SAMPLE_RATE;
    let raw = Math.sin(phase);
    if (wave === "triangle") raw = (2 / Math.PI) * Math.asin(Math.sin(phase));
    else if (wave === "sawtooth") raw = 2 * ((phase / (2 * Math.PI)) % 1) - 1;
    else if (wave === "square") raw = Math.sin(phase) >= 0 ? 0.7 : -0.7;

    const attS = Math.max(1, Math.floor(attack * SAMPLE_RATE));
    const envIn = i < attS ? i / attS : 1;
    const envOut = Math.pow(1 - u, 1.65);
    out[startS + i] = raw * amp * envIn * envOut;
  }
  return out;
}

function mixMonoIntoStereo(left, right, mono, pan = 0) {
  const panL = Math.cos(((pan + 1) * Math.PI) / 4);
  const panR = Math.sin(((pan + 1) * Math.PI) / 4);
  for (let i = 0; i < mono.length && i < left.length; i += 1) {
    left[i] += mono[i] * panL;
    right[i] += mono[i] * panR;
  }
}

export function synthesizeSfxWav(sfxId) {
  const kind = String(sfxId || "pop").toLowerCase();
  const rng = createSeededRng(0xA53C91E3 ^ kind.length);
  const layers = [];

  if (kind === "whoosh" || kind === "logo") {
    layers.push([synthSfxSweep(0.32, 220, 2100, 180, 0.72, true, 0, rng), 0]);
  } else if (kind === "whoosh-whip") {
    layers.push([synthSfxSweep(0.20, 320, 3900, 260, 0.78, true, 0, rng), 0]);
  } else if (kind === "whoosh-silk") {
    layers.push([synthSfxSweep(0.28, 360, 1650, 280, 0.56, false, 0, rng), 0]);
  } else if (kind === "swoosh-reverse") {
    layers.push([synthSfxSweep(0.38, 180, 3800, 4400, 0.74, false, 0, rng), 0]);
    layers.push([synthToneBlock(0.34, 150, 560, 0.36, "sine", 0, 0.24), 0]);
  } else if (kind === "riser-cinematic") {
    layers.push([synthSfxSweep(0.60, 160, 3600, 4200, 0.72, false, 0, rng), 0]);
    layers.push([synthToneBlock(0.56, 65, 220, 0.42, "sawtooth", 0, 0.38), -0.2]);
    layers.push([synthToneBlock(0.56, 330, 660, 0.26, "sine", 0, 0.35), 0.2]);
  } else if (kind === "boom" || kind === "vine-boom") {
    layers.push([synthToneBlock(0.85, 132, 26, 0.92, "sine", 0, 0.004), 0]);
    layers.push([synthToneBlock(0.22, 260, 52, 0.46, "triangle", 0, 0.003), 0]);
    layers.push([synthSfxSweep(0.42, 120, 680, 90, 0.58, false, 0, rng), 0]);
  } else if (kind === "stamp-thud") {
    layers.push([synthToneBlock(0.20, 195, 40, 0.78, "triangle", 0, 0.003), 0]);
    layers.push([synthSfxSweep(0.11, 900, 2200, 320, 0.58, false, 0, rng), 0]);
  } else if (kind === "paper-slide" || kind === "swish") {
    layers.push([synthSfxSweep(0.26, 1200, 3500, 900, 0.62, false, 0, rng), 0]);
  } else if (kind === "paper-tear") {
    layers.push([synthSfxSweep(0.15, 2000, 4600, 1300, 0.68, false, 0, rng), -0.15]);
    layers.push([synthSfxSweep(0.18, 1600, 4100, 900, 0.62, false, 0.07, rng), 0.15]);
  } else if (kind === "shutter") {
    layers.push([synthToneBlock(0.035, 1850, 760, 0.46, "triangle", 0, 0.002), 0]);
    layers.push([synthSfxSweep(0.07, 1800, 4800, 1200, 0.52, false, 0, rng), 0]);
    layers.push([synthToneBlock(0.04, 1450, 680, 0.42, "triangle", 0.055, 0.002), 0]);
  } else if (kind === "pop" || kind === "bubble" || kind === "card") {
    layers.push([synthToneBlock(0.09, 410, 820, 0.68, "sine", 0, 0.004), 0]);
    layers.push([synthToneBlock(0.05, 960, 520, 0.25, "triangle", 0, 0.003), 0]);
  } else if (kind === "click-mech" || kind === "typewriter-key") {
    layers.push([synthToneBlock(0.032, 1650, 560, 0.55, "square", 0, 0.002), 0]);
    layers.push([synthSfxSweep(0.025, 2400, 4600, 1600, 0.42, false, 0, rng), 0]);
  } else if (kind === "bell-notify") {
    layers.push([synthToneBlock(0.42, 1318.5, 1318.5, 0.55, "sine", 0, 0.008), -0.15]);
    layers.push([synthToneBlock(0.52, 1760.0, 1760.0, 0.58, "sine", 0.085, 0.008), 0.15]);
  } else if (kind === "ding" || kind === "cash-ding") {
    layers.push([synthToneBlock(0.32, 1568, 1568, 0.55, "sine", 0, 0.006), -0.15]);
    layers.push([synthToneBlock(0.50, 2093, 2093, 0.62, "sine", 0.07, 0.006), 0.15]);
  } else if (kind === "countdown-beep") {
    layers.push([synthToneBlock(0.14, 880, 880, 0.58, "sine", 0, 0.005), 0]);
  } else if (kind === "success-chord") {
    [523.25, 659.25, 783.99, 1046.5].forEach((f, idx) => {
      layers.push([synthToneBlock(0.44, f, f, 0.42, "sine", idx * 0.055, 0.008), (idx - 1.5) * 0.25]);
    });
  } else if (kind === "sparkle-magic") {
    [1046.5, 1318.5, 1567.98, 2093.0, 2637.0].forEach((f, idx) => {
      layers.push([synthToneBlock(0.28, f, f * 1.03, 0.34, "sine", idx * 0.045, 0.006), (idx - 2) * 0.25]);
    });
  } else if (kind === "glitch-zap" || kind === "alert") {
    layers.push([synthToneBlock(0.06, 940, 160, 0.58, "sawtooth", 0, 0.002), -0.25]);
    layers.push([synthSfxSweep(0.10, 1800, 5600, 900, 0.55, false, 0.025, rng), 0]);
    layers.push([synthToneBlock(0.07, 1580, 340, 0.48, "square", 0.07, 0.002), 0.25]);
  } else if (kind === "vinyl-stop") {
    layers.push([synthToneBlock(0.38, 520, 44, 0.68, "sawtooth", 0, 0.005), 0]);
    layers.push([synthSfxSweep(0.30, 2400, 420, 180, 0.48, false, 0, rng), 0]);
  } else if (kind === "rimshot") {
    layers.push([synthToneBlock(0.08, 220, 110, 0.62, "triangle", 0, 0.004), -0.1]);
    layers.push([synthToneBlock(0.08, 280, 130, 0.62, "triangle", 0.14, 0.004), 0.1]);
    layers.push([synthSfxSweep(0.28, 2200, 6200, 1600, 0.62, false, 0.24, rng), 0]);
  } else if (kind === "dun-dun-dun") {
    layers.push([synthToneBlock(0.18, 196.0, 192.0, 0.62, "sawtooth", 0, 0.008), -0.2]);
    layers.push([synthToneBlock(0.18, 185.0, 181.0, 0.62, "sawtooth", 0.22, 0.008), 0.2]);
    layers.push([synthToneBlock(0.58, 146.83, 140.0, 0.72, "sawtooth", 0.44, 0.01), 0]);
    layers.push([synthToneBlock(0.58, 73.42, 70.0, 0.65, "sine", 0.44, 0.01), 0]);
  } else if (kind === "crickets") {
    for (let c = 0; c < 3; c += 1) {
      const baseT = c * 0.36;
      for (let p = 0; p < 3; p += 1) {
        layers.push([synthToneBlock(0.045, 4200, 4350, 0.32, "sine", baseT + p * 0.06, 0.003), c % 2 === 0 ? -0.35 : 0.35]);
      }
    }
  } else if (kind === "airhorn-lite") {
    layers.push([synthToneBlock(0.22, 523.25, 515.0, 0.56, "sawtooth", 0, 0.006), -0.25]);
    layers.push([synthToneBlock(0.22, 659.25, 650.0, 0.44, "sawtooth", 0, 0.006), 0.25]);
  } else {
    layers.push([synthSfxSweep(0.34, 220, 2200, 240, 0.65, false, 0, rng), 0]);
  }

  let maxLen = 0;
  layers.forEach(([arr]) => {
    if (arr.length > maxLen) maxLen = arr.length;
  });
  const left = new Float32Array(maxLen);
  const right = new Float32Array(maxLen);
  layers.forEach(([arr, pan]) => mixMonoIntoStereo(left, right, arr, pan));

  for (let i = 0; i < maxLen; i += 1) {
    left[i] = Math.tanh(left[i]);
    right[i] = Math.tanh(right[i]);
  }
  return encodeWavStereo(left, right, SAMPLE_RATE);
}

export function ensureBuiltinAudioFile(kind, assetId, cacheDir) {
  const safeId = String(assetId || "").replace(/[^A-Za-z0-9_-]/g, "");
  if (!safeId) throw new Error("Invalid built-in audio ID");
  fs.mkdirSync(cacheDir, { recursive: true });
  const prefix = kind === "bgm" ? "bgm" : "sfx";
  const outPath = path.join(cacheDir, `${prefix}_${safeId}.wav`);
  if (!fs.existsSync(outPath) || fs.statSync(outPath).size < 128) {
    const wav = kind === "bgm" ? synthesizeBgmTrackWav(safeId) : synthesizeSfxWav(safeId);
    fs.writeFileSync(outPath, wav);
  }
  return outPath;
}
