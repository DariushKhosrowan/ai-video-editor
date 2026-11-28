import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { execFile } from "node:child_process";
import { promisify } from "node:util";
import {
  buildPunchInFfmpegArgs,
  buildPunchInSplitPlan,
  buildStitchExportFfmpegArgs,
  buildStitchPlan,
  computeEffectiveDuration,
  downsampleWaveformPeaks,
  extractWaveformPeaks,
  probeMediaFile,
  readRecordingManifest,
  runFfmpeg,
  safeResolveInside,
  sanitizeMediaFilename,
  sanitizeSegmentId,
  writeRecordingManifest,
} from "./recordingStudio.js";

const execFileAsync = promisify(execFile);

test("RecordingStudio: sanitization & path confinement block traversal", () => {
  assert.equal(sanitizeMediaFilename("../../etc/passwd.webm"), null);
  assert.equal(sanitizeMediaFilename("take\\bad.webm"), null);
  assert.equal(sanitizeMediaFilename("take.exe"), null);
  assert.equal(sanitizeMediaFilename("slide 01 take!.webm"), "slide_01_take.webm");
  assert.equal(sanitizeSegmentId("take_abc-123"), "take_abc-123");
  assert.equal(sanitizeSegmentId("../evil"), "evil");

  const base = "/tmp/khordegir-test-base";
  assert.equal(safeResolveInside(base, ["..", "secret"]), null);
  assert.equal(safeResolveInside(base, ["recordings", "clip.webm"]), path.resolve(base, "recordings", "clip.webm"));
});

test("RecordingStudio: waveform peak downsampling is deterministic and normalized", () => {
  const samples = new Float32Array([0, 0.25, -0.5, 0.1, 1.0, -0.2, 0.4, 0.8]);
  const peaks = downsampleWaveformPeaks(samples, 8);
  assert.equal(peaks.length, 8);
  assert.equal(peaks[4], 1);
  assert.equal(peaks[2], 0.5);
  assert.deepEqual(downsampleWaveformPeaks(new Float32Array(0), 12), new Array(12).fill(0));
});

test("RecordingStudio: punch-in split plan computes from_cursor and replace_range accurately", () => {
  const planCursor = buildPunchInSplitPlan({
    origDurationSec: 12.5,
    punchStartSec: 4.2,
    replaceDurationSec: 5.0,
    mode: "from_cursor",
    crossfadeSec: 0.05,
  });
  assert.equal(planCursor.mode, "from_cursor");
  assert.equal(planCursor.segments.length, 2);
  assert.equal(planCursor.segments[0].source, "original");
  assert.equal(planCursor.segments[0].endSec, 4.2);
  assert.equal(planCursor.segments[1].source, "replacement");
  assert.equal(planCursor.segments[1].endSec, 5.0);
  assert.equal(planCursor.crossfadeSec, 0.05);

  const planRange = buildPunchInSplitPlan({
    origDurationSec: 15.0,
    punchStartSec: 4.0,
    punchEndSec: 7.5,
    replaceDurationSec: 3.2,
    mode: "replace_range",
    crossfadeSec: 0.04,
  });
  assert.equal(planRange.mode, "replace_range");
  assert.equal(planRange.segments.length, 3);
  assert.equal(planRange.segments[0].endSec, 4.0);
  assert.equal(planRange.segments[1].source, "replacement");
  assert.equal(planRange.segments[2].startSec, 7.5);
  assert.equal(planRange.segments[2].endSec, 15.0);
});

test("RecordingStudio: manifest & stitch plan honor active takes and trims", () => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "rec-manifest-"));
  try {
    const manifest = readRecordingManifest(tmpDir);
    manifest.takes.push(
      { id: "t1", slideIndex: 0, filename: "s0_t1.webm", durationSec: 5.0, trimIn: 0.5, trimOut: 4.5, approved: false, hasAudio: true, hasVideo: false },
      { id: "t2", slideIndex: 0, filename: "s0_t2.webm", durationSec: 6.0, trimIn: 0, trimOut: 5.2, approved: true, hasAudio: true, hasVideo: true },
      { id: "t3", slideIndex: 1, filename: "s1_t1.webm", durationSec: 4.0, trimIn: 0.2, trimOut: 3.8, approved: false, hasAudio: true, hasVideo: false },
    );
    manifest.activeTakeBySlide["0"] = "t2";
    writeRecordingManifest(tmpDir, manifest);

    const reloaded = readRecordingManifest(tmpDir);
    assert.equal(reloaded.takes.length, 3);
    assert.equal(computeEffectiveDuration(reloaded.takes[0]), 4.0);

    const plan = buildStitchPlan(reloaded, [{}, {}], { crossfadeSec: 0.1 });
    assert.equal(plan.segments.length, 2);
    assert.equal(plan.segments[0].takeId, "t2");
    assert.equal(plan.segments[0].effectiveSec, 5.2);
    assert.equal(plan.segments[1].takeId, "t3");
    assert.equal(plan.segments[1].effectiveSec, 3.6);
    assert.equal(plan.totalEstimatedSec, 8.8);
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});

test("RecordingStudio: real FFmpeg probe, waveform peaks, punch-in splice, and multi-slide MP4 stitch export", async () => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "rec-ffmpeg-"));
  try {
    const recDir = path.join(tmpDir, "recordings");
    const expDir = path.join(tmpDir, "exports");
    fs.mkdirSync(recDir, { recursive: true });
    fs.mkdirSync(expDir, { recursive: true });

    const slide0Clip = path.join(recDir, "slide0_orig.webm");
    const punchClip = path.join(recDir, "slide0_punch.webm");
    const slide1Voice = path.join(recDir, "slide1_voice.webm");

    // Create synthetic 2.5s audio+video WebM, 1.2s punch-in replacement, and 1.5s audio-only WebM
    await execFileAsync("ffmpeg", [
      "-y",
      "-f", "lavfi", "-i", "color=c=#1E293B:s=640x360:r=30:d=2.5",
      "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=2.5",
      "-c:v", "libvpx", "-b:v", "400k", "-c:a", "libopus",
      slide0Clip,
    ]);
    await execFileAsync("ffmpeg", [
      "-y",
      "-f", "lavfi", "-i", "color=c=#F5B700:s=640x360:r=30:d=1.2",
      "-f", "lavfi", "-i", "sine=frequency=660:sample_rate=48000:duration=1.2",
      "-c:v", "libvpx", "-b:v", "400k", "-c:a", "libopus",
      punchClip,
    ]);
    await execFileAsync("ffmpeg", [
      "-y",
      "-f", "lavfi", "-i", "sine=frequency=523:sample_rate=48000:duration=1.5",
      "-c:a", "libopus",
      slide1Voice,
    ]);

    const probe0 = await probeMediaFile(slide0Clip);
    assert.ok(probe0.durationSec >= 2.2, `Expected >=2.2s duration, got ${probe0.durationSec}`);
    assert.equal(probe0.hasVideo, true);
    assert.equal(probe0.hasAudio, true);

    const peaks = await extractWaveformPeaks(slide0Clip, 48);
    assert.equal(peaks.length, 48);
    assert.ok(peaks.some((p) => p > 0.2), "Expected non-zero waveform amplitude from sine source");

    // Execute real punch-in splice (replace 0.8s..1.4s with 1.2s replacement)
    const plan = buildPunchInSplitPlan({
      origDurationSec: probe0.durationSec,
      punchStartSec: 0.8,
      punchEndSec: 1.4,
      replaceDurationSec: 1.2,
      mode: "replace_range",
    });
    const patchedFile = path.join(recDir, "slide0_patched.mp4");
    const punchArgs = buildPunchInFfmpegArgs({
      origFile: slide0Clip,
      replaceFile: punchClip,
      outputFile: patchedFile,
      plan,
      includeVideo: true,
      hasAudio: true,
      width: 640,
      height: 360,
    });
    await runFfmpeg(punchArgs);
    const probePatched = await probeMediaFile(patchedFile);
    assert.ok(probePatched.durationSec >= 2.7, `Patched clip should be ~3.1s, got ${probePatched.durationSec}`);

    // Execute final studio stitch mixing video clip + audio-only clip into single 640x360 MP4
    const probe1 = await probeMediaFile(slide1Voice);
    const finalOut = path.join(expDir, "final_episode.mp4");
    const stitchArgs = buildStitchExportFfmpegArgs({
      segmentFiles: [
        { filePath: patchedFile, hasVideo: true, hasAudio: true, trimIn: 0, trimOut: probePatched.durationSec, effectiveSec: probePatched.durationSec },
        { filePath: slide1Voice, hasVideo: false, hasAudio: true, trimIn: 0, trimOut: probe1.durationSec, effectiveSec: probe1.durationSec },
      ],
      outputFile: finalOut,
      format: "mp4",
      resolution: "640x360",
      crossfadeSec: 0.08,
      normalizeAudio: true,
    });
    await runFfmpeg(stitchArgs);
    const probeFinal = await probeMediaFile(finalOut);
    assert.equal(probeFinal.hasVideo, true);
    assert.equal(probeFinal.hasAudio, true);
    assert.ok(probeFinal.durationSec >= 4.0, `Stitched final MP4 should be >=4.0s, got ${probeFinal.durationSec}`);
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});
