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
  buildLogoWatermarkFilter,
  buildStitchExportFfmpegArgs,
  buildStitchPlan,
  computeEffectiveDuration,
  downsampleWaveformPeaks,
  extractWaveformPeaks,
  normalizeLogoWatermark,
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

const LOGO_PNG = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..", "khordegir-studio", "khordegir", "assets", "logos", "english-convey-transparent.png");

test("RecordingStudio: logo watermark settings merge studio prefs with request overrides and clamp", () => {
  assert.deepEqual(normalizeLogoWatermark({}, {}), { enabled: true, opacity: 0.35, sizePct: 12, marginPct: 2.5, logoFile: "" });
  const fromPrefs = normalizeLogoWatermark({ logo: false, logoOpacity: 0.6, logoSize: 18, logoMargin: 3, logoFile: "logo.png" });
  assert.deepEqual(fromPrefs, { enabled: false, opacity: 0.6, sizePct: 18, marginPct: 3, logoFile: "logo.png" });
  const overridden = normalizeLogoWatermark({ logo: false, logoOpacity: 0.6 }, { enabled: true, opacity: 7, sizePct: "x" });
  assert.equal(overridden.enabled, true);
  assert.equal(overridden.opacity, 1);
  assert.equal(overridden.sizePct, 12);
});

test("RecordingStudio: logo watermark filter sits bottom-right with the chosen opacity", () => {
  const f = buildLogoWatermarkFilter({ inputLabel: "[vpost]", logoInputIdx: 4, outputLabel: "[vlogo]", width: 1920, opacity: 0.4, sizePct: 12, marginPct: 2.5 });
  assert.equal(f, "[4:v]format=rgba,scale=230:-1:flags=lanczos,colorchannelmixer=aa=0.400[wmlogo];[vpost][wmlogo]overlay=W-w-48:H-h-48:format=auto,format=yuv420p[vlogo]");
  const seg = { filePath: "/tmp/a.mp4", hasVideo: true, hasAudio: true, trimIn: 0, trimOut: 2, effectiveSec: 2 };
  const plain = buildStitchExportFfmpegArgs({ segmentFiles: [seg], outputFile: "/tmp/o.mp4", resolution: "1280x720" });
  assert.ok(!plain.join(" ").includes("wmlogo"));
  const a = buildStitchExportFfmpegArgs({
    segmentFiles: [seg], outputFile: "/tmp/o.mp4", resolution: "1280x720", colorGrade: "crisp-doc",
    globalBgm: { filePath: "/tmp/bgm.mp3" }, logoWatermark: { filePath: "/tmp/logo.png", opacity: 0.35, sizePct: 10, marginPct: 2.5 },
  });
  assert.equal(a[a.indexOf("/tmp/logo.png") - 1], "-i");
  const inputs = a.filter((x, i) => a[i - 1] === "-i");
  assert.deepEqual(inputs, ["/tmp/a.mp4", "/tmp/bgm.mp3", "/tmp/logo.png"]); // logo is input #2, after the looped BGM
  const fc = a[a.indexOf("-filter_complex") + 1];
  assert.match(fc, /\[2:v\]format=rgba,scale=128:-1:flags=lanczos,colorchannelmixer=aa=0\.350\[wmlogo\];\[vpost\]\[wmlogo\]overlay=W-w-32:H-h-32/);
  assert.equal(a[a.indexOf("-map") + 1], "[vlogo]");
  const wav = buildStitchExportFfmpegArgs({ segmentFiles: [seg], outputFile: "/tmp/o.wav", format: "wav", logoWatermark: { filePath: "/tmp/logo.png" } });
  assert.ok(!wav.includes("/tmp/logo.png"), "audio-only export takes no logo input");
});

test("RecordingStudio: real FFmpeg export burns the logo into the bottom-right corner", async (t) => {
  try {
    await execFileAsync("ffmpeg", ["-version"]);
  } catch {
    t.skip("ffmpeg not installed");
    return;
  }
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "khordegir-logo-test-"));
  try {
    const clip = path.join(tmpDir, "grey.mp4");
    await execFileAsync("ffmpeg", ["-y", "-f", "lavfi", "-i", "color=c=0x808080:s=640x360:r=30:d=2", "-f", "lavfi", "-i", "sine=d=2",
      "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", clip]);
    const out = path.join(tmpDir, "out.mp4");
    const args = buildStitchExportFfmpegArgs({
      segmentFiles: [{ filePath: clip, hasVideo: true, hasAudio: true, trimIn: 0, trimOut: 2, effectiveSec: 2 }],
      outputFile: out, resolution: "640x360", normalizeAudio: false,
      logoWatermark: { filePath: LOGO_PNG, opacity: 1, sizePct: 20, marginPct: 2.5 },
    });
    await runFfmpeg(args);
    const { stdout } = await execFileAsync("ffmpeg", ["-v", "error", "-ss", "1", "-i", out, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
      { encoding: "buffer", maxBuffer: 16 << 20 });
    const px = (x, y) => [stdout[(y * 640 + x) * 3], stdout[(y * 640 + x) * 3 + 1], stdout[(y * 640 + x) * 3 + 2]];
    let x0 = 640, y0 = 360, x1 = -1, y1 = -1;
    for (let y = 0; y < 360; y += 1) {
      for (let x = 0; x < 640; x += 1) {
        const [r, g] = px(x, y);
        if (r - g > 60) { x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); }
      }
    }
    assert.ok(x1 > 0, "red logo pixels found");
    assert.ok(x0 > 640 * 0.7 && y0 > 360 * 0.5, `logo should be bottom-right, got ${[x0, y0, x1, y1]}`);
    assert.ok(x1 < 640 - 16 && y1 < 360 - 16, `logo should keep its margin, got ${[x1, y1]}`);
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});
