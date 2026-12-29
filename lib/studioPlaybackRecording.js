/**
 * Studio Playback & Recording Engine Utilities
 * Broadcast-grade pure helpers for shuttle speeds, loop bounds, VU meter calibration,
 * teleprompter metrics, and scrub windows.
 */

export const BROADCAST_SHUTTLE_SPEEDS = [0.5, 0.75, 1.0, 1.25, 1.5, 2.0];

/**
 * Calculates the next shuttle speed based on J-K-L broadcast editing conventions.
 * J = step down / reverse
 * K = pause (0x)
 * L = step up (fast forward)
 *
 * @param {number} currentSpeed
 * @param {"step_up"|"step_down"|"pause"|"toggle"|"cycle"} action
 * @param {boolean} isPlaying
 * @returns {{ speed: number, isPlaying: boolean }}
 */
export function calculateShuttleSpeed(currentSpeed = 1.0, action = "step_up", isPlaying = true) {
  const speeds = BROADCAST_SHUTTLE_SPEEDS;
  const cur = Number(currentSpeed) || 1.0;

  if (action === "pause") {
    return { speed: cur, isPlaying: false };
  }

  if (action === "toggle") {
    return { speed: cur, isPlaying: !isPlaying };
  }

  if (action === "step_up" || action === "shuttle_l") {
    if (!isPlaying) {
      return { speed: 1.0, isPlaying: true };
    }
    const idx = speeds.findIndex((s) => Math.abs(s - cur) < 0.05);
    const nextIdx = idx < 0 ? 2 : Math.min(speeds.length - 1, idx + 1);
    return { speed: speeds[nextIdx], isPlaying: true };
  }

  if (action === "step_down" || action === "shuttle_j") {
    if (!isPlaying) {
      return { speed: 0.75, isPlaying: true };
    }
    const idx = speeds.findIndex((s) => Math.abs(s - cur) < 0.05);
    const nextIdx = idx < 0 ? 2 : Math.max(0, idx - 1);
    return { speed: speeds[nextIdx], isPlaying: true };
  }

  if (action === "cycle") {
    const idx = speeds.findIndex((s) => Math.abs(s - cur) < 0.05);
    const nextIdx = (idx + 1) % speeds.length;
    return { speed: speeds[nextIdx], isPlaying: true };
  }

  return { speed: 1.0, isPlaying: true };
}

/**
 * Calibrates raw audio RMS level into standard broadcast VU meter dBFS and percentage,
 * with peak hold memory and clip detection.
 *
 * @param {number} rms
 * @param {number} previousPeakDbfs
 * @param {number} decayRateDbPerFrame
 * @returns {{ dbfs: number, pct: number, peakDbfs: number, isClipping: boolean, colorClass: "green"|"yellow"|"red" }}
 */
export function computeVuPeakLevel(rms = 0, previousPeakDbfs = -48, decayRateDbPerFrame = 0.8) {
  const safeRms = Math.max(1e-5, Math.min(1.0, Number(rms) || 0));
  // dBFS relative to full scale 1.0
  const rawDb = 20 * Math.log10(safeRms);
  const clampedDb = Math.max(-48, Math.min(3, +rawDb.toFixed(1)));

  // Peak hold decay
  let peak = Number.isFinite(previousPeakDbfs) ? previousPeakDbfs : -48;
  if (clampedDb > peak) {
    peak = clampedDb;
  } else {
    peak = Math.max(-48, +(peak - decayRateDbPerFrame).toFixed(1));
  }

  // Convert -48dB..0dB to 0%..100% (with headroom up to +3dB = 106%)
  // -48dB -> 0%
  // -18dB -> 62.5%
  //  -6dB -> 87.5%
  //   0dB -> 100%
  const normalized = Math.max(0, Math.min(1.08, (clampedDb + 48) / 48));
  const pct = Math.round(normalized * 100);

  const isClipping = clampedDb >= -0.3;
  let colorClass = "green";
  if (clampedDb >= -0.5) {
    colorClass = "red";
  } else if (clampedDb >= -6.0) {
    colorClass = "yellow";
  }

  return {
    dbfs: clampedDb,
    pct,
    peakDbfs: peak,
    isClipping,
    colorClass,
  };
}

/**
 * Resolves the playhead looping boundary for In..Out range previews.
 *
 * @param {number} currentPlayheadSec
 * @param {number|null} inSec
 * @param {number|null} outSec
 * @param {number} totalDurationSec
 * @param {boolean} loopEnabled
 * @returns {{ nextPlayheadSec: number, didWrap: boolean, activeRange: { start: number, end: number } }}
 */
export function resolveLoopRange(
  currentPlayheadSec = 0,
  inSec = null,
  outSec = null,
  totalDurationSec = 10,
  loopEnabled = false,
) {
  const total = Math.max(0.1, Number(totalDurationSec) || 0.1);
  const hasIn = inSec != null && Number.isFinite(Number(inSec)) && Number(inSec) >= 0;
  const hasOut = outSec != null && Number.isFinite(Number(outSec)) && Number(outSec) > (Number(inSec) || 0);

  const start = hasIn ? Math.min(total, Number(inSec)) : 0;
  const end = hasOut ? Math.min(total, Number(outSec)) : total;

  let head = Math.max(0, Number(currentPlayheadSec) || 0);
  let didWrap = false;

  if (loopEnabled) {
    if (head >= end - 0.04 || head < start - 0.05) {
      head = start;
      didWrap = true;
    }
  } else {
    if (head >= total) {
      head = total;
      didWrap = true;
    }
  }

  return {
    nextPlayheadSec: +head.toFixed(2),
    didWrap,
    activeRange: {
      start: +start.toFixed(2),
      end: +end.toFixed(2),
    },
  };
}

/**
 * Calculates live teleprompter metrics, pacing velocity, and reading stats.
 *
 * @param {string} text
 * @param {number} currentWpm
 * @param {number} currentScrollTop
 * @param {number} maxScrollTop
 * @returns {{ wordCount: number, estDurationSec: number, progressPct: number, paceLabel: string }}
 */
export function computeLivePrompterStats(
  text = "",
  currentWpm = 135,
  currentScrollTop = 0,
  maxScrollTop = 1000,
) {
  const clean = String(text || "")
    .replace(/[#*~_`=]/g, " ")
    .replace(/\s+/g, " ")
    .trim();

  const words = clean ? clean.split(/\s+/).filter(Boolean) : [];
  const wordCount = words.length;

  const wpm = Math.max(50, Math.min(300, Number(currentWpm) || 135));
  const estDurationSec = +(Math.max(1, (wordCount / wpm) * 60)).toFixed(1);

  const maxScroll = Math.max(1, Number(maxScrollTop) || 1);
  const curScroll = Math.max(0, Number(currentScrollTop) || 0);
  const progressPct = Math.min(100, Math.max(0, Math.round((curScroll / maxScroll) * 100)));

  let paceLabel = "متعادل";
  if (wpm < 110) paceLabel = "شمرده و آرام";
  else if (wpm > 165) paceLabel = "تند و پرانرژی";

  return {
    wordCount,
    estDurationSec,
    progressPct,
    paceLabel,
  };
}

/**
 * Returns a tight audio scrub window around the current cursor time for auditory timeline navigation.
 *
 * @param {number} cursorSec
 * @param {number} totalDurationSec
 * @param {number} windowMs
 * @returns {{ startSec: number, endSec: number, durationSec: number }}
 */
export function resolveAudioScrubWindow(cursorSec = 0, totalDurationSec = 10, windowMs = 50) {
  const dur = Math.max(0.1, Number(totalDurationSec) || 10);
  const winSec = Math.max(0.02, Math.min(0.2, (Number(windowMs) || 50) / 1000));
  const cur = Math.max(0, Math.min(dur, Number(cursorSec) || 0));

  const startSec = Math.max(0, +(cur).toFixed(3));
  const endSec = Math.min(dur, +(cur + winSec).toFixed(3));

  return {
    startSec,
    endSec,
    durationSec: +(endSec - startSec).toFixed(3),
  };
}
