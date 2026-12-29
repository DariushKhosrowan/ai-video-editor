import test from "node:test";
import assert from "node:assert/strict";
import {
  BROADCAST_SHUTTLE_SPEEDS,
  calculateShuttleSpeed,
  computeLivePrompterStats,
  computeVuPeakLevel,
  resolveAudioScrubWindow,
  resolveLoopRange,
} from "./studioPlaybackRecording.js";

test("calculateShuttleSpeed: J-K-L broadcast shuttle conventions and cycling", () => {
  assert.deepEqual(BROADCAST_SHUTTLE_SPEEDS, [0.5, 0.75, 1.0, 1.25, 1.5, 2.0]);

  // Shuttle L (step up speed)
  const l1 = calculateShuttleSpeed(1.0, "step_up", true);
  assert.equal(l1.speed, 1.25);
  assert.equal(l1.isPlaying, true);

  const l2 = calculateShuttleSpeed(1.5, "step_up", true);
  assert.equal(l2.speed, 2.0);

  const l3 = calculateShuttleSpeed(2.0, "step_up", true);
  assert.equal(l3.speed, 2.0, "Should clamp to max speed 2.0");

  // Shuttle J (step down speed)
  const j1 = calculateShuttleSpeed(1.0, "step_down", true);
  assert.equal(j1.speed, 0.75);

  const j2 = calculateShuttleSpeed(0.5, "step_down", true);
  assert.equal(j2.speed, 0.5, "Should clamp to min speed 0.5");

  // Shuttle K (pause)
  const k1 = calculateShuttleSpeed(1.25, "pause", true);
  assert.equal(k1.speed, 1.25);
  assert.equal(k1.isPlaying, false);

  // Cycle speed
  const c1 = calculateShuttleSpeed(2.0, "cycle", true);
  assert.equal(c1.speed, 0.5, "Cycling past 2.0 should wrap to 0.5");
});

test("computeVuPeakLevel: dBFS conversion, peak hold decay, and clip detection", () => {
  // Silent audio
  const silent = computeVuPeakLevel(0, -48);
  assert.equal(silent.dbfs, -48);
  assert.equal(silent.pct, 0);
  assert.equal(silent.isClipping, false);
  assert.equal(silent.colorClass, "green");

  // Mid level audio (~ -14 dBFS)
  const mid = computeVuPeakLevel(0.2, -48);
  assert.ok(mid.dbfs >= -15 && mid.dbfs <= -13);
  assert.ok(mid.pct >= 65 && mid.pct <= 75);
  assert.equal(mid.colorClass, "green");

  // High level audio (~ -4 dBFS) -> yellow warning
  const high = computeVuPeakLevel(0.65, -48);
  assert.ok(high.dbfs >= -4.5 && high.dbfs <= -3.0);
  assert.equal(high.colorClass, "yellow");

  // Clipping audio (~ 1.0 full scale) -> red clip
  const clip = computeVuPeakLevel(1.0, -10);
  assert.ok(clip.dbfs >= -0.1);
  assert.equal(clip.isClipping, true);
  assert.equal(clip.colorClass, "red");
  assert.equal(clip.peakDbfs, 0);

  // Peak decay
  const decayed = computeVuPeakLevel(0.1, 0, 1.0);
  assert.equal(decayed.peakDbfs, -1.0, "Peak should decay smoothly by 1dB per step");
});

test("resolveLoopRange: wraps cleanly between In and Out points when loop is active", () => {
  // Without loop, reaches total and clamps
  const noLoop = resolveLoopRange(5.0, 1.0, 4.0, 10.0, false);
  assert.equal(noLoop.nextPlayheadSec, 5.0);
  assert.equal(noLoop.didWrap, false);

  // With loop, playhead at 3.98s with Out at 4.0s -> wraps back to In point (1.0s)
  const loopWrap = resolveLoopRange(3.98, 1.0, 4.0, 10.0, true);
  assert.equal(loopWrap.nextPlayheadSec, 1.0);
  assert.equal(loopWrap.didWrap, true);

  // Playhead inside range remains unchanged
  const loopInside = resolveLoopRange(2.5, 1.0, 4.0, 10.0, true);
  assert.equal(loopInside.nextPlayheadSec, 2.5);
  assert.equal(loopInside.didWrap, false);
});

test("computeLivePrompterStats: extracts words, estimated duration, and scroll progress", () => {
  const sample = "سلام و درود به همه مخاطبان خرده‌گیر استودیو امروز قصد داریم یک موضوع جذاب را بررسی کنیم";
  const stats = computeLivePrompterStats(sample, 140, 250, 1000);
  assert.equal(stats.wordCount, 17);
  assert.ok(stats.estDurationSec >= 6.0 && stats.estDurationSec <= 8.5);
  assert.equal(stats.progressPct, 25);
  assert.equal(stats.paceLabel, "متعادل");
});

test("resolveAudioScrubWindow: creates bounded, tight audible slice", () => {
  const scrub1 = resolveAudioScrubWindow(3.5, 10.0, 50);
  assert.equal(scrub1.startSec, 3.5);
  assert.equal(scrub1.endSec, 3.55);
  assert.equal(scrub1.durationSec, 0.05);

  // Near end of timeline clamps to total
  const scrub2 = resolveAudioScrubWindow(9.98, 10.0, 50);
  assert.equal(scrub2.startSec, 9.98);
  assert.equal(scrub2.endSec, 10.0);
  assert.equal(scrub2.durationSec, 0.02);
});
