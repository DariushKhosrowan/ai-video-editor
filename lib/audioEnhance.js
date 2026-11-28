/**
 * Khordegir Studio — Zero-Editor Audio Polish & Adaptive Smart Silence / Pause Jump-Cut Engine
 * Uses local open-source FFmpeg filters (silencedetect, ebur128, astats, highpass, afftdn, acompressor, loudnorm)
 * and a 2-pass adaptive energy + spectral Voice Activity Detection (VAD) algorithm inspired by auto-editor / WebRTC VAD.
 */
import { execFile } from "node:child_process";
import { promisify } from "node:util";

const execFileAsync = promisify(execFile);

export const VOICE_POLISH_PRESETS = [
  {
    id: "youtube-crisp",
    label: "🎙️ یوتیوب شفاف و پرقدرت (Crisp YouTube)",
    af: "highpass=f=85,equalizer=f=180:t=q:w=1.1:g=1.8,equalizer=f=3600:t=q:w=1.4:g=2.8,equalizer=f=9500:t=q:w=1.2:g=1.4,acompressor=threshold=-19dB:ratio=3.5:attack=6:release=110:makeup=3,alimiter=limit=0.95,loudnorm=I=-14:TP=-1.0:LRA=9",
  },
  {
    id: "podcast-warm",
    label: "🎧 پادکست گرم و صمیمی (Broadcast Warm)",
    af: "highpass=f=75,equalizer=f=145:t=q:w=1.0:g=2.6,equalizer=f=2800:t=q:w=1.3:g=1.8,acompressor=threshold=-20dB:ratio=3:attack=10:release=140:makeup=2.5,alimiter=limit=0.95,loudnorm=I=-16:TP=-1.5:LRA=11",
  },
  {
    id: "clean-denoise",
    label: "✨ حذف نویز اتاق و میکروفون (Studio Denoise)",
    af: "highpass=f=90,afftdn=nf=-24,equalizer=f=3200:t=q:w=1.4:g=2.0,acompressor=threshold=-19dB:ratio=3.2:attack=6:release=120:makeup=2.5,alimiter=limit=0.95,loudnorm=I=-15:TP=-1.2:LRA=10",
  },
  {
    id: "de-esser-cinema",
    label: "🎬 دی‌اسر سینمایی و حذف صدای س/ش تیز (De-Esser Cinema)",
    af: "highpass=f=80,equalizer=f=160:t=q:w=1.1:g=2.1,equalizer=f=6400:t=q:w=2.4:g=-4.5,equalizer=f=8200:t=q:w=2.0:g=-3.2,acompressor=threshold=-18dB:ratio=3.4:attack=5:release=115:makeup=2.8,alimiter=limit=0.95,loudnorm=I=-15:TP=-1.2:LRA=9",
  },
  {
    id: "room-deverb-gate",
    label: "🚪 گیت سکوت + حذف پژواک اتاق (Noise Gate & Deverb)",
    af: "highpass=f=95,afftdn=nf=-26,agate=threshold=0.018:ratio=3.5:attack=8:release=180,equalizer=f=350:t=q:w=1.5:g=-2.2,equalizer=f=3400:t=q:w=1.3:g=2.2,acompressor=threshold=-19dB:ratio=3.2:attack=7:release=120:makeup=2.6,alimiter=limit=0.95,loudnorm=I=-15:TP=-1.2:LRA=10",
  },
  {
    id: "radio-master-punch",
    label: "📻 مسترینگ رادیویی کوبنده (FM Broadcast Punch)",
    af: "highpass=f=80,equalizer=f=130:t=q:w=0.9:g=3.2,equalizer=f=3800:t=q:w=1.2:g=3.0,dynaudnorm=f=150:g=11:p=0.92,acompressor=threshold=-21dB:ratio=4.2:attack=4:release=95:makeup=3.2,alimiter=limit=0.96,loudnorm=I=-14:TP=-1.0:LRA=7",
  },
  {
    id: "raw",
    label: "خام (بدون فیلتر اضافه)",
    af: "",
  },
];

export const SILENCE_CUT_PRESETS = {
  natural: {
    id: "natural",
    label: "🌿 طبیعی و پادکستی (حفظ مکث‌های تنفس کوتاه)",
    minSilenceDur: 0.65,
    padBeforeSec: 0.14,
    padAfterSec: 0.18,
    minGapSec: 0.36,
    thresholdOffsetDb: -16,
  },
  balanced: {
    id: "balanced",
    label: "⚖️ استاندارد یوتیوب (کات تمیز مکث‌های بالای ۰.۴۵ ثانیه)",
    minSilenceDur: 0.48,
    padBeforeSec: 0.11,
    padAfterSec: 0.15,
    minGapSec: 0.28,
    thresholdOffsetDb: -14,
  },
  youtube_fast: {
    id: "youtube_fast",
    label: "⚡ ریتم تند و وایرال (حذف مکث‌های بالای ۰.۳۲ ثانیه)",
    minSilenceDur: 0.34,
    padBeforeSec: 0.08,
    padAfterSec: 0.11,
    minGapSec: 0.20,
    thresholdOffsetDb: -12,
  },
};

const PRESET_MAP = new Map(VOICE_POLISH_PRESETS.map((p) => [p.id, p]));

export function getVoicePolishPreset(presetId = "raw") {
  return PRESET_MAP.get(String(presetId || "raw")) || PRESET_MAP.get("raw");
}

export function buildVoicePolishFilter(presetId = "raw") {
  return getVoicePolishPreset(presetId).af || "";
}

/**
 * Parses FFmpeg `ebur128` + `astats` output into structured broadcast audio telemetry
 * and recommends the ideal DSP mastering preset.
 */
export function parseAudioTelemetryOutput(stderrText = "") {
  const text = String(stderrText || "");

  const mIntegrated = text.match(/I:\s*(-?[0-9.]+)\s*LUFS/);
  const mLra = text.match(/LRA:\s*([0-9.]+)\s*LU/);
  const mThreshold = text.match(/Threshold:\s*(-?[0-9.]+)\s*LUFS/);

  const peakMatches = [...text.matchAll(/Peak level dB:\s*(-?[0-9.]+)/g)].filter((m) => Number.isFinite(Number(m[1])));
  const rmsMatches = [...text.matchAll(/RMS level dB:\s*(-?[0-9.]+)/g)].filter((m) => Number.isFinite(Number(m[1])));
  const troughMatches = [...text.matchAll(/RMS trough dB:\s*(-?[0-9.]+)/g)].filter((m) => Number.isFinite(Number(m[1])));

  const integratedLufs = mIntegrated && Number.isFinite(Number(mIntegrated[1]))
    ? +Number(mIntegrated[1]).toFixed(1)
    : -23.0;
  const lraLu = mLra && Number.isFinite(Number(mLra[1]))
    ? +Number(mLra[1]).toFixed(1)
    : 8.0;
  const peakDb = peakMatches.length
    ? +Math.max(...peakMatches.map((m) => Number(m[1]))).toFixed(1)
    : -6.0;
  const rmsDb = rmsMatches.length
    ? +Number(rmsMatches[rmsMatches.length - 1][1]).toFixed(1)
    : integratedLufs;
  const noiseFloorDb = troughMatches.length
    ? +Math.max(-72, Math.min(...troughMatches.map((m) => Number(m[1])))).toFixed(1)
    : (mThreshold && Number.isFinite(Number(mThreshold[1]))
      ? +Math.max(-68, Math.min(-35, Number(mThreshold[1]) - 10)).toFixed(1)
      : -52.0);

  const isClipping = peakDb >= -0.3;
  const isNoisyRoom = noiseFloorDb > -42;
  const isTooQuiet = integratedLufs < -20;

  let recommendedPreset = "youtube-crisp";
  let qualitySummary = "کیفیت صدای استاندارد — آمادهٔ مسترینگ یوتیوب";
  if (isNoisyRoom) {
    recommendedPreset = "room-deverb-gate";
    qualitySummary = "نویز زمینه/اتاق نسبتاً بالاست — گیت سکوت و حذف نویز (room-deverb-gate) پیشنهاد می‌شود";
  } else if (isClipping) {
    recommendedPreset = "de-esser-cinema";
    qualitySummary = "پیک صدا نزدیک سقف دیجیتال است — دی‌اسر و لیمیتر سینمایی پیشنهاد می‌شود";
  } else if (isTooQuiet) {
    recommendedPreset = "radio-master-punch";
    qualitySummary = "بلندی صدا پایین است — مسترینگ رادیویی پرقدرت (radio-master-punch) پیشنهاد می‌شود";
  }

  return {
    integratedLufs,
    peakDb,
    rmsDb,
    lraLu,
    noiseFloorDb,
    isClipping,
    isNoisyRoom,
    isTooQuiet,
    recommendedPreset,
    qualitySummary,
  };
}

/**
 * Computes an adaptive silence threshold in dB from real audio telemetry (`rmsDb`, `integratedLufs`, `noiseFloorDb`, `peakDb`).
 * Never uses a static -36dB threshold that would erase quiet microphones!
 */
export function computeAdaptiveSilenceThresholdDb(telemetry = {}, opts = {}) {
  if (opts.noiseDb != null && opts.adaptive === false && Number.isFinite(Number(opts.noiseDb))) {
    return +Math.max(-65, Math.min(-18, Number(opts.noiseDb))).toFixed(1);
  }
  const presetKey = String(opts.preset || "balanced").toLowerCase();
  const preset = SILENCE_CUT_PRESETS[presetKey] || SILENCE_CUT_PRESETS.balanced;
  const offsetDb = Number.isFinite(Number(opts.thresholdOffsetDb))
    ? Number(opts.thresholdOffsetDb)
    : preset.thresholdOffsetDb;

  const rmsDb = Number.isFinite(Number(telemetry.rmsDb)) ? Number(telemetry.rmsDb) : -23;
  const lufs = Number.isFinite(Number(telemetry.integratedLufs)) ? Number(telemetry.integratedLufs) : rmsDb;
  const speechRefDb = Math.max(rmsDb, lufs, -42);
  const floorDb = Number.isFinite(Number(telemetry.noiseFloorDb)) ? Number(telemetry.noiseFloorDb) : -54;

  // Target threshold sits `offsetDb` (e.g. -14 dB) below active speech loudness, but at least 5.5 dB above room noise floor
  const fromSpeech = speechRefDb + offsetDb;
  const fromFloor = Math.max(-62, floorDb) + 5.5;
  let adaptiveDb = Math.max(fromFloor, Math.min(speechRefDb - 7.5, fromSpeech));

  // If caller explicitly passed a custom noiseDb, blend/cap so it never exceeds speechRefDb - 7dB
  if (opts.noiseDb != null && Number.isFinite(Number(opts.noiseDb))) {
    const userDb = Number(opts.noiseDb);
    adaptiveDb = Math.min(userDb, speechRefDb - 7.5);
  }

  return +Math.max(-60, Math.min(-22, adaptiveDb)).toFixed(1);
}

/**
 * Runs real FFmpeg `astats` + `ebur128` analysis on an audio/video file.
 */
export async function analyzeAudioTelemetry(filePath) {
  const args = [
    "-i", filePath,
    "-vn",
    "-af", "astats=metadata=0:reset=0,ebur128=peak=none",
    "-f", "null",
    "-",
  ];
  const { stderr } = await execFileAsync("ffmpeg", args, {
    timeout: 45000,
    maxBuffer: 8 * 1024 * 1024,
  });
  return parseAudioTelemetryOutput(stderr);
}

/**
 * Fallback Envelope-Based VAD (inspired by auto-editor):
 * When FFmpeg silencedetect either marks >88% of a clip as silence or misses pauses,
 * this analyzes the 50Hz RMS envelope array directly using percentile speech/silence clustering.
 */
export function detectSpeechSegmentsFromEnvelope(rmsDbFrames = [], frameStepSec = 0.02, totalDurationSec = 1, opts = {}) {
  const dur = Math.max(0.1, Number(totalDurationSec) || 0.1);
  if (!Array.isArray(rmsDbFrames) || rmsDbFrames.length < 4) {
    return {
      speechSegments: [{ srcStart: 0, srcEnd: +dur.toFixed(3) }],
      silences: [],
      keptSec: +dur.toFixed(3),
      removedSec: 0,
      overTrimProtected: false,
    };
  }

  const presetKey = String(opts.preset || "balanced").toLowerCase();
  const preset = SILENCE_CUT_PRESETS[presetKey] || SILENCE_CUT_PRESETS.balanced;
  const minSilenceDur = Math.max(0.22, Number(opts.minSilenceDur ?? preset.minSilenceDur));
  const padBeforeSec = Math.max(0, Math.min(0.4, Number(opts.padBeforeSec ?? preset.padBeforeSec)));
  const padAfterSec = Math.max(0, Math.min(0.4, Number(opts.padAfterSec ?? preset.padAfterSec)));
  const minGapSec = Math.max(0.15, Number(opts.minGapSec ?? preset.minGapSec));

  const validDbs = rmsDbFrames.map((v) => Math.max(-80, Math.min(0, Number(v) || -80))).sort((a, b) => a - b);
  const p15 = validDbs[Math.floor(validDbs.length * 0.15)];
  const p85 = validDbs[Math.floor(validDbs.length * 0.85)];

  // If dynamic range is tiny (< 5 dB), there are no distinct silence gaps
  if (p85 - p15 < 5.0) {
    return {
      speechSegments: [{ srcStart: 0, srcEnd: +dur.toFixed(3) }],
      silences: [],
      keptSec: +dur.toFixed(3),
      removedSec: 0,
      overTrimProtected: false,
    };
  }

  // Adaptive threshold at 38% between noise floor (p15) and active speech (p85)
  const threshDb = p15 + (p85 - p15) * 0.38;
  const silences = [];
  let silStart = null;

  for (let i = 0; i < rmsDbFrames.length; i += 1) {
    const t = Math.min(dur, i * frameStepSec);
    const isSilent = (Number(rmsDbFrames[i]) || -80) < threshDb;
    if (isSilent && silStart == null) {
      silStart = t;
    } else if (!isSilent && silStart != null) {
      if (t - silStart >= minSilenceDur) {
        silences.push({ start: +silStart.toFixed(3), end: +t.toFixed(3) });
      }
      silStart = null;
    }
  }
  if (silStart != null && dur - silStart >= minSilenceDur) {
    silences.push({ start: +silStart.toFixed(3), end: +dur.toFixed(3) });
  }

  const fakeStderr = silences
    .map((s) => `[silencedetect @ 0x0] silence_start: ${s.start}\n[silencedetect @ 0x0] silence_end: ${s.end}`)
    .join("\n");

  return parseSilenceDetectOutput(fakeStderr, dur, {
    ...opts,
    padBeforeSec,
    padAfterSec,
    minGapSec,
  });
}

/**
 * Parses FFmpeg `silencedetect` stderr into non-destructive kept speech intervals.
 * Includes anti-destruction over-trim protection so a quiet take is NEVER wiped out.
 */
export function parseSilenceDetectOutput(stderrText, totalDurationSec, opts = {}) {
  const dur = Math.max(0.1, Number(totalDurationSec) || 0.1);
  const presetKey = String(opts.preset || "balanced").toLowerCase();
  const preset = SILENCE_CUT_PRESETS[presetKey] || SILENCE_CUT_PRESETS.balanced;
  const padBeforeSec = Math.max(0, Math.min(0.45, Number(opts.padBeforeSec ?? preset.padBeforeSec ?? 0.10)));
  const padAfterSec = Math.max(0, Math.min(0.45, Number(opts.padAfterSec ?? preset.padAfterSec ?? 0.14)));
  const minSpeechSec = Math.max(0.12, Number(opts.minSpeechSec ?? 0.20));
  const minGapSec = Math.max(0.15, Number(opts.minGapSec ?? preset.minGapSec ?? 0.28));
  const minKeptRatio = Math.max(0.12, Math.min(0.6, Number(opts.minKeptRatio ?? 0.20)));

  const silences = [];
  let pendingStart = null;
  const lines = String(stderrText || "").split(/\r?\n/);

  for (const line of lines) {
    const mStart = line.match(/silence_start:\s*(-?[0-9.]+)/);
    if (mStart) {
      pendingStart = Math.max(0, Math.min(dur, Number(mStart[1]) || 0));
      continue;
    }
    const mEnd = line.match(/silence_end:\s*(-?[0-9.]+)/);
    if (mEnd) {
      const end = Math.max(0, Math.min(dur, Number(mEnd[1]) || 0));
      const start = pendingStart != null ? pendingStart : 0;
      pendingStart = null;
      if (end > start + 0.05) {
        silences.push({ start: +start.toFixed(3), end: +end.toFixed(3) });
      }
    }
  }
  if (pendingStart != null && dur > pendingStart + 0.05) {
    silences.push({ start: +pendingStart.toFixed(3), end: +dur.toFixed(3) });
  }

  if (!silences.length) {
    return {
      speechSegments: [{ srcStart: 0, srcEnd: +dur.toFixed(3) }],
      silences: [],
      keptSec: +dur.toFixed(3),
      removedSec: 0,
      overTrimProtected: false,
    };
  }

  // Invert silence intervals -> speech intervals
  const rawSpeech = [];
  let cursor = 0;
  for (const s of silences) {
    if (s.start > cursor + 0.04) {
      rawSpeech.push({ srcStart: cursor, srcEnd: s.start });
    }
    cursor = Math.max(cursor, s.end);
  }
  if (dur > cursor + 0.04) {
    rawSpeech.push({ srcStart: cursor, srcEnd: dur });
  }

  // Add breathing padding & merge micro-gaps
  const padded = rawSpeech
    .map((seg) => ({
      srcStart: +Math.max(0, seg.srcStart - padBeforeSec).toFixed(3),
      srcEnd: +Math.min(dur, seg.srcEnd + padAfterSec).toFixed(3),
    }))
    .filter((seg) => seg.srcEnd - seg.srcStart >= minSpeechSec);

  if (!padded.length) {
    return {
      speechSegments: [{ srcStart: 0, srcEnd: +dur.toFixed(3) }],
      silences: [],
      keptSec: +dur.toFixed(3),
      removedSec: 0,
      overTrimProtected: true,
    };
  }

  const merged = [padded[0]];
  for (let i = 1; i < padded.length; i += 1) {
    const prev = merged[merged.length - 1];
    const cur = padded[i];
    if (cur.srcStart - prev.srcEnd < minGapSec) {
      prev.srcEnd = Math.max(prev.srcEnd, cur.srcEnd);
    } else {
      merged.push(cur);
    }
  }

  const keptSec = +merged.reduce((acc, s) => acc + (s.srcEnd - s.srcStart), 0).toFixed(3);
  const removedSec = +Math.max(0, dur - keptSec).toFixed(3);

  // Anti-Destruction Guard: If detected speech is less than `minKeptRatio` of the clip (or < 0.35s),
  // the threshold was too aggressive for this microphone — protect the recording from being wiped out!
  if (dur >= 1.0 && (keptSec < dur * minKeptRatio || keptSec < 0.35)) {
    return {
      speechSegments: [{ srcStart: 0, srcEnd: +dur.toFixed(3) }],
      silences: [],
      keptSec: +dur.toFixed(3),
      removedSec: 0,
      overTrimProtected: true,
    };
  }

  // Compute actual removed silence regions (inverse of merged speechSegments) for visual red highlighting
  const effectiveSilences = [];
  let effCursor = 0;
  for (const seg of merged) {
    if (seg.srcStart > effCursor + 0.05) {
      effectiveSilences.push({ start: +effCursor.toFixed(3), end: +seg.srcStart.toFixed(3) });
    }
    effCursor = Math.max(effCursor, seg.srcEnd);
  }
  if (dur > effCursor + 0.05) {
    effectiveSilences.push({ start: +effCursor.toFixed(3), end: +dur.toFixed(3) });
  }

  return {
    speechSegments: merged,
    silences: effectiveSilences,
    keptSec,
    removedSec,
    overTrimProtected: false,
  };
}

/**
 * Converts speech intervals into non-destructive Kdenlive V1 voiceClips.
 */
export function buildJumpCutVoiceClips(speechSegments, { baseTitle = "گفتار" } = {}) {
  let timelineCursor = 0;
  return (speechSegments || []).map((seg, idx) => {
    const dur = Math.max(0.1, +(seg.srcEnd - seg.srcStart).toFixed(3));
    const clip = {
      id: `v_jc_${idx + 1}_${Date.now().toString(36)}`,
      label: `${baseTitle} #${idx + 1}`,
      sourceStartSec: +Number(seg.srcStart).toFixed(3),
      sourceEndSec: +Number(seg.srcEnd).toFixed(3),
      timelineStartSec: +timelineCursor.toFixed(3),
      gain: 1,
      speed: 1,
      fadeInSec: 0.02,
      fadeOutSec: 0.025,
      muted: false,
    };
    timelineCursor += dur;
    return clip;
  });
}

/**
 * Extracts a 50Hz RMS dB envelope from a media file using FFmpeg raw f32le PCM pipe
 * for fallback percentile-based Voice Activity Detection when silencedetect is inconclusive.
 */
async function extractRmsDbEnvelope50Hz(filePath) {
  try {
    const { stdout } = await execFileAsync(
      "ffmpeg",
      [
        "-v", "error",
        "-i", filePath,
        "-vn",
        "-af", "highpass=f=85,lowpass=f=4200",
        "-ac", "1",
        "-ar", "4000",
        "-f", "f32le",
        "pipe:1",
      ],
      { encoding: "buffer", timeout: 30000, maxBuffer: 16 * 1024 * 1024 }
    );
    if (!Buffer.isBuffer(stdout) || stdout.length < 160) return [];
    const floatCount = Math.floor(stdout.length / 4);
    const samples = new Float32Array(stdout.buffer, stdout.byteOffset, floatCount);
    const hop = 80; // 4000 Hz / 80 = 50 frames/sec (20ms window)
    const frames = [];
    for (let i = 0; i + hop <= samples.length; i += hop) {
      let sumSq = 0;
      for (let j = 0; j < hop; j += 1) {
        const v = samples[i + j];
        sumSq += v * v;
      }
      const rms = Math.sqrt(sumSq / hop);
      const db = rms > 1e-6 ? 20 * Math.log10(rms) : -80;
      frames.push(+Math.max(-80, Math.min(0, db)).toFixed(2));
    }
    return frames;
  } catch {
    return [];
  }
}

/**
 * 2-Pass Adaptive Smart Speech & Pause Detector (inspired by auto-editor & WebRTC VAD):
 * Pass 1: Measures actual voice loudness & room noise floor (unless caller forces `adaptive: false`).
 * Pass 2: Runs speech-band filtered (`highpass=f=85,lowpass=f=4200`) FFmpeg `silencedetect` at the calibrated threshold.
 * Pass 3 (Safety Fallback): If silencedetect triggers over-trim protection, runs 50Hz percentile envelope VAD so real pauses are still cut accurately without ever deleting speech.
 */
export async function detectSpeechSegments(filePath, totalDurationSec, opts = {}) {
  const dur = Math.max(0.1, Number(totalDurationSec) || 0.1);
  const presetKey = String(opts.preset || "balanced").toLowerCase();
  const preset = SILENCE_CUT_PRESETS[presetKey] || SILENCE_CUT_PRESETS.balanced;
  const minSilenceDur = Math.max(0.22, Math.min(3.0, Number(opts.minSilenceDur ?? preset.minSilenceDur ?? 0.48)));

  let telemetry = opts.telemetry || null;
  if (!telemetry && opts.adaptive !== false) {
    try {
      telemetry = await analyzeAudioTelemetry(filePath);
    } catch {
      telemetry = null;
    }
  }

  const adaptiveNoiseDb = telemetry
    ? computeAdaptiveSilenceThresholdDb(telemetry, { ...opts, preset: presetKey })
    : Number(opts.noiseDb ?? -38);

  const args = [
    "-i", filePath,
    "-vn",
    "-af", `highpass=f=85,lowpass=f=4200,silencedetect=noise=${adaptiveNoiseDb}dB:d=${minSilenceDur.toFixed(2)}`,
    "-f", "null",
    "-",
  ];
  const { stderr } = await execFileAsync("ffmpeg", args, {
    timeout: 45000,
    maxBuffer: 8 * 1024 * 1024,
  });

  let parsed = parseSilenceDetectOutput(stderr, dur, {
    ...opts,
    preset: presetKey,
  });

  // If silencedetect either over-trimmed or found nothing on a clip > 1.5s, run 50Hz RMS Envelope percentile VAD
  if (parsed.overTrimProtected || (parsed.silences.length === 0 && dur >= 1.5)) {
    const envFrames = await extractRmsDbEnvelope50Hz(filePath);
    if (envFrames.length >= 15) {
      const envResult = detectSpeechSegmentsFromEnvelope(envFrames, 0.02, dur, {
        ...opts,
        preset: presetKey,
        minSilenceDur,
      });
      if (!envResult.overTrimProtected && envResult.silences.length > 0) {
        parsed = envResult;
      }
    }
  }

  return {
    ...parsed,
    adaptiveNoiseDb,
    preset: presetKey,
    telemetry,
  };
}
