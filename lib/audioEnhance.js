/**
 * Khordegir Studio — Zero-Editor Audio Polish & Auto Silence Jump-Cut Engine
 * Uses local open-source FFmpeg filters (silencedetect, highpass, afftdn, acompressor, loudnorm).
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
    id: "raw",
    label: "خام (بدون فیلتر اضافه)",
    af: "",
  },
];

const PRESET_MAP = new Map(VOICE_POLISH_PRESETS.map((p) => [p.id, p]));

export function getVoicePolishPreset(presetId = "raw") {
  return PRESET_MAP.get(String(presetId || "raw")) || PRESET_MAP.get("raw");
}

export function buildVoicePolishFilter(presetId = "raw") {
  return getVoicePolishPreset(presetId).af || "";
}

/**
 * Parses FFmpeg `silencedetect` stderr into non-destructive kept speech intervals.
 * Pure deterministic function for unit testing and timeline jump-cut generation.
 */
export function parseSilenceDetectOutput(stderrText, totalDurationSec, opts = {}) {
  const dur = Math.max(0.1, Number(totalDurationSec) || 0.1);
  const padBeforeSec = Math.max(0, Math.min(0.4, Number(opts.padBeforeSec ?? 0.10)));
  const padAfterSec = Math.max(0, Math.min(0.4, Number(opts.padAfterSec ?? 0.14)));
  const minSpeechSec = Math.max(0.12, Number(opts.minSpeechSec ?? 0.22));
  const minGapSec = Math.max(0.15, Number(opts.minGapSec ?? 0.28));

  const silences = [];
  let pendingStart = null;
  const lines = String(stderrText || "").split(/\r?\n/);

  for (const line of lines) {
    const mStart = line.match(/silence_start:\s*([0-9.]+)/);
    if (mStart) {
      pendingStart = Math.max(0, Math.min(dur, Number(mStart[1]) || 0));
      continue;
    }
    const mEnd = line.match(/silence_end:\s*([0-9.]+)/);
    if (mEnd) {
      const end = Math.max(0, Math.min(dur, Number(mEnd[1]) || 0));
      const start = pendingStart != null ? pendingStart : 0;
      pendingStart = null;
      if (end > start + 0.05) {
        silences.push({ start, end });
      }
    }
  }
  if (pendingStart != null && dur > pendingStart + 0.05) {
    silences.push({ start: pendingStart, end: dur });
  }

  if (!silences.length) {
    return {
      speechSegments: [{ srcStart: 0, srcEnd: +dur.toFixed(3) }],
      silences: [],
      keptSec: +dur.toFixed(3),
      removedSec: 0,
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
      silences,
      keptSec: +dur.toFixed(3),
      removedSec: 0,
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

  return {
    speechSegments: merged,
    silences,
    keptSec,
    removedSec,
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
      fadeInSec: 0.015,
      fadeOutSec: 0.015,
      muted: false,
    };
    timelineCursor += dur;
    return clip;
  });
}

/**
 * Runs FFmpeg silencedetect on a real media file and returns speech segments + kept/removed metrics.
 */
export async function detectSpeechSegments(filePath, totalDurationSec, opts = {}) {
  const noiseDb = Number(opts.noiseDb ?? -36);
  const minSilenceDur = Math.max(0.25, Math.min(3.0, Number(opts.minSilenceDur ?? 0.52)));
  const args = [
    "-i", filePath,
    "-vn",
    "-af", `silencedetect=noise=${noiseDb}dB:d=${minSilenceDur.toFixed(2)}`,
    "-f", "null",
    "-",
  ];
  const { stderr } = await execFileAsync("ffmpeg", args, {
    timeout: 45000,
    maxBuffer: 8 * 1024 * 1024,
  });
  return parseSilenceDetectOutput(stderr, totalDurationSec, opts);
}
