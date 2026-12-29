import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { execFile } from "node:child_process";
import { promisify } from "node:util";
import {
  BUILTIN_BGM_TRACKS,
  ensureBuiltinAudioFile,
  synthesizeBgmTrackWav,
  synthesizeSfxWav,
} from "./audioSynth.js";
import {
  buildNleMixFfmpegArgs,
  collectTimelineSnapPoints,
  computeClipEnvelopeGain,
  computeTimelineTotalDuration,
  deleteClipFromList,
  findMagneticSnapTime,
  normalizeTimelineForTake,
  resolveNonOverlappingMove,
  resolveNonOverlappingTrim,
  splitClipAtTime,
} from "./nleTimeline.js";
import { extractWaveformPeaks, probeMediaFile, runFfmpeg } from "./recordingStudio.js";

const execFileAsync = promisify(execFile);

test("AudioSynth: generates valid deterministic stereo WAV buffers for all built-in BGM beds and viral SFX", () => {
  assert.equal(BUILTIN_BGM_TRACKS.length, 4);
  for (const track of BUILTIN_BGM_TRACKS) {
    const wav = synthesizeBgmTrackWav(track.id);
    assert.ok(Buffer.isBuffer(wav) && wav.length > 44);
    assert.equal(wav.subarray(0, 4).toString("ascii"), "RIFF");
    assert.equal(wav.subarray(8, 12).toString("ascii"), "WAVE");
    assert.equal(wav.readUInt16LE(22), 2, `${track.id} must be stereo`);
  }

  for (const sfxId of ["vine-boom", "dun-dun-dun", "crickets", "airhorn-lite", "sparkle-magic", "rimshot", "vinyl-stop"]) {
    const wav = synthesizeSfxWav(sfxId);
    assert.ok(Buffer.isBuffer(wav) && wav.length > 2000, `${sfxId} should synthesize audio samples`);
    assert.equal(wav.subarray(0, 4).toString("ascii"), "RIFF");
  }
});

test("NLETimeline: converts live recording cues into editable clips, splits with Razor, and deletes cleanly", () => {
  const tl = normalizeTimelineForTake(
    { durationSec: 12.0, trimIn: 0, trimOut: 12.0 },
    {
      bgmSpans: [{ trackId: "bgm-doc-pulse", label: "مستند", startSec: 1.0, endSec: 9.0, fadeInSec: 1.2, fadeOutSec: 1.5, volume: 0.3 }],
      sfxCues: [{ sfxId: "vine-boom", label: "بوم", icon: "💣", t: 4.5, volume: 0.9 }],
    },
  );
  assert.equal(tl.voiceClips.length, 1);
  assert.equal(tl.bgmClips.length, 1);
  assert.equal(tl.bgmClips[0].durationSec, 8);
  assert.equal(tl.sfxClips.length, 1);
  assert.equal(tl.sfxClips[0].timelineStartSec, 4.5);

  // Razor-cut voice clip at 5.0s
  const splitV = splitClipAtTime(tl.voiceClips, 5.0, "voice");
  assert.equal(splitV.didSplit, true);
  assert.equal(splitV.clips.length, 2);
  assert.equal(splitV.clips[0].sourceEndSec, 5.0);
  assert.equal(splitV.clips[1].sourceStartSec, 5.0);
  assert.equal(splitV.clips[1].timelineStartSec, 5.0);

  // Razor-cut BGM clip at 4.0s and ripple-delete first segment
  const splitB = splitClipAtTime(tl.bgmClips, 4.0, "bgm");
  assert.equal(splitB.didSplit, true);
  assert.equal(splitB.clips.length, 2);
  const deletedB = deleteClipFromList(splitB.clips, splitB.clips[0].id, "bgm", { ripple: true });
  assert.equal(deletedB.length, 1);
  assert.equal(deletedB[0].timelineStartSec, 1.0);

  // Fade envelope verifies smooth Fade-In & Fade-Out ramps
  const fadeClip = { timelineStartSec: 0, durationSec: 10, fadeInSec: 2, fadeOutSec: 2, volume: 0.4, muted: false };
  assert.equal(computeClipEnvelopeGain(fadeClip, 0, "bgm"), 0);
  assert.ok(computeClipEnvelopeGain(fadeClip, 1, "bgm") > 0.15 && computeClipEnvelopeGain(fadeClip, 1, "bgm") < 0.39);
  assert.equal(computeClipEnvelopeGain(fadeClip, 5, "bgm"), 0.4);
  assert.equal(computeClipEnvelopeGain(fadeClip, 10, "bgm"), 0);
});

test("NLETimeline: real FFmpeg multi-track mixdown (cut voice + faded/ducked BGM + Vine Boom SFX -> MP4)", async () => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "nle-ffmpeg-"));
  try {
    const cacheDir = path.join(tmpDir, "synth");
    const rawClip = path.join(tmpDir, "raw_voice.webm");
    const mixedOut = path.join(tmpDir, "mixed_out.mp4");

    await execFileAsync("ffmpeg", [
      "-y",
      "-f", "lavfi", "-i", "color=c=#111827:s=640x360:r=30:d=4.0",
      "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=4.0",
      "-c:v", "libvpx", "-b:v", "350k", "-c:a", "libopus",
      rawClip,
    ]);

    const bgmWav = ensureBuiltinAudioFile("bgm", "bgm-podcast-warm", cacheDir);
    const sfxWav = ensureBuiltinAudioFile("sfx", "vine-boom", cacheDir);

    let tl = normalizeTimelineForTake(
      { durationSec: 4.0, trimIn: 0, trimOut: 4.0 },
      {
        bgmSpans: [{ trackId: "bgm-podcast-warm", label: "پادکست", startSec: 0, endSec: 4.0, fadeInSec: 0.8, fadeOutSec: 1.0, volume: 0.3, ducking: 0.6 }],
        sfxCues: [{ sfxId: "vine-boom", label: "بوم", icon: "💣", t: 2.1, volume: 0.85, durationSec: 0.85 }],
      },
    );

    // Split voice at 1.5s and 2.5s and remove middle segment (1.5..2.5) without ripple
    const s1 = splitClipAtTime(tl.voiceClips, 1.5, "voice");
    const s2 = splitClipAtTime(s1.clips, 2.5, "voice");
    const remainingVoice = s2.clips.filter((c) => !(c.timelineStartSec >= 1.49 && c.timelineStartSec < 2.49));
    tl = { ...tl, voiceClips: remainingVoice };

    const estDur = computeTimelineTotalDuration(tl, 4.0);
    assert.ok(estDur >= 3.9);

    const { args } = buildNleMixFfmpegArgs({
      baseFile: rawClip,
      timeline: tl,
      bgmSources: { "track:bgm-podcast-warm": bgmWav },
      sfxSources: { "sfx:vine-boom": sfxWav },
      outputFile: mixedOut,
      includeVideo: true,
      hasBaseAudio: true,
      width: 640,
      height: 360,
      normalizeAudio: true,
    });

    await runFfmpeg(args, 120000);
    const probe = await probeMediaFile(mixedOut);
    assert.equal(probe.hasVideo, true);
    assert.equal(probe.hasAudio, true);
    assert.ok(probe.durationSec >= 3.5, `Expected >=3.5s mixed MP4, got ${probe.durationSec}`);

    const peaks = await extractWaveformPeaks(mixedOut, 32);
    assert.equal(peaks.length, 32);
    assert.ok(peaks.some((p) => p > 0.1), "Expected audible mixed waveform peaks");
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});

test("Premiere Snapping & Collision: magnetic attraction and adjacent boundary clamping", () => {
  const timeline = {
    voiceClips: [
      { id: "v1", timelineStartSec: 0, durationSec: 3.0 },
      { id: "v2", timelineStartSec: 5.0, durationSec: 4.0 },
    ],
    imageClips: [
      { id: "img1", timelineStartSec: 2.0, durationSec: 2.5, imageFile: "diagram.png" },
    ],
    bgmClips: [
      { id: "bgm1", timelineStartSec: 0, durationSec: 10.0 },
    ],
    sfxClips: [
      { id: "sfx1", timelineStartSec: 4.5, durationSec: 1.0 },
    ],
  };

  // 1) Test collectTimelineSnapPoints collects edges across all 4 tracks + playhead + in/out
  const snapPoints = collectTimelineSnapPoints(timeline, 4.0, { inSec: 1.0, outSec: 9.0 });
  assert.ok(snapPoints.length >= 7, "Must gather snap points from all tracks and playhead");
  assert.ok(snapPoints.some((p) => Math.abs(p - 0) < 0.001), "Should include timeline 0");
  assert.ok(snapPoints.some((p) => Math.abs(p - 3.0) < 0.001), "Should include v1 end (3.0)");
  assert.ok(snapPoints.some((p) => Math.abs(p - 5.0) < 0.001), "Should include v2 start (5.0)");
  assert.ok(snapPoints.some((p) => Math.abs(p - 2.0) < 0.001), "Should include img1 start (2.0)");
  assert.ok(snapPoints.some((p) => Math.abs(p - 4.5) < 0.001), "Should include img1 end and sfx1 start (4.5)");
  assert.ok(snapPoints.some((p) => Math.abs(p - 4.0) < 0.001), "Should include playhead (4.0)");
  assert.ok(snapPoints.some((p) => Math.abs(p - 1.0) < 0.001), "Should include In range (1.0)");
  assert.ok(snapPoints.some((p) => Math.abs(p - 9.0) < 0.001), "Should include Out range (9.0)");

  // 2) Test findMagneticSnapTime
  const nearPoint = findMagneticSnapTime(3.08, snapPoints, 0.14);
  assert.ok(nearPoint && nearPoint.didSnap, "3.08s is within 0.14s of 3.0s point");
  assert.equal(nearPoint.timeSec, 3.0);

  const farPoint = findMagneticSnapTime(3.3, snapPoints, 0.14);
  assert.equal(farPoint.didSnap, false, "3.3s is not within 0.14s of any snap point");

  // 3) Collision prevention on same track (resolveNonOverlappingMove)
  const clips = [
    { id: "c1", timelineStartSec: 1.0, durationSec: 2.0 }, // [1.0 .. 3.0]
    { id: "c2", timelineStartSec: 4.0, durationSec: 2.0 }, // [4.0 .. 6.0]
    { id: "c3", timelineStartSec: 8.0, durationSec: 3.0 }, // [8.0 .. 11.0]
  ];

  // Move c2 left past c1 -> should clamp so start >= 3.0
  const moveLeft = resolveNonOverlappingMove(clips, "c2", 2.2, 2.0, "voice", { snapPoints: [] });
  assert.equal(moveLeft.timelineStartSec, 3.0, "c2 cannot overlap c1 on left; must clamp to 3.0");

  // Move c2 right past c3 -> should clamp so start + 2.0 <= 8.0, i.e. start <= 6.0
  const moveRight = resolveNonOverlappingMove(clips, "c2", 7.5, 2.0, "voice", { snapPoints: [] });
  assert.equal(moveRight.timelineStartSec, 6.0, "c2 cannot overlap c3 on right; must clamp to 6.0");

  // Move c2 with snapping enabled near snap point 3.0
  const moveSnap = resolveNonOverlappingMove(clips, "c2", 3.06, 2.0, "voice", { snapPoints });
  assert.equal(moveSnap.timelineStartSec, 3.0);
  assert.ok(moveSnap.snappedGuide != null, "Snap guide should be set when magnetically attracted");

  // 4) Collision prevention on trim (resolveNonOverlappingTrim)
  // Trim right edge of c2 towards c3
  const trimRightOvershoot = resolveNonOverlappingTrim(clips, "c2", "right", 9.0, "voice", { snapPoints: [] });
  assert.equal(trimRightOvershoot.durationSec, 4.0, "c2 right edge clamped to 8.0 (8.0 - 4.0 = 4.0)");

  // Trim left edge of c2 towards c1
  const trimLeftOvershoot = resolveNonOverlappingTrim(clips, "c2", "left", 1.5, "voice", { snapPoints: [] });
  assert.equal(trimLeftOvershoot.timelineStartSec, 3.0, "c2 left edge clamped to c1 end 3.0");
  assert.equal(trimLeftOvershoot.durationSec, 3.0, "c2 duration adjusted cleanly (6.0 - 3.0 = 3.0)");
});

test("NLETimeline: V2 image overlay mixing with real FFmpeg video stream", async () => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "nle-img-"));
  try {
    const rawVideo = path.join(tmpDir, "base_video.mp4");
    const testImg = path.join(tmpDir, "overlay_logo.png");
    const mixedOut = path.join(tmpDir, "mixed_with_v2.mp4");

    // 1) Generate base video (3 seconds, 640x360)
    await execFileAsync("ffmpeg", [
      "-y",
      "-f", "lavfi", "-i", "color=c=#1e293b:s=640x360:r=30:d=3.0",
      "-f", "lavfi", "-i", "sine=frequency=520:sample_rate=48000:duration=3.0",
      "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
      rawVideo,
    ]);

    // 2) Generate a small test PNG image (160x90, solid cyan with semi-transparent corner)
    await execFileAsync("ffmpeg", [
      "-y",
      "-f", "lavfi", "-i", "color=c=cyan:s=160x90:d=0.1",
      "-vframes", "1",
      testImg,
    ]);

    const timeline = {
      voiceClips: [
        { id: "v1", timelineStartSec: 0, durationSec: 3.0, sourceStartSec: 0, sourceEndSec: 3.0, speed: 1.0 },
      ],
      imageClips: [
        {
          id: "img_v2",
          timelineStartSec: 0.5,
          durationSec: 2.0,
          imageFile: "overlay_logo.png",
          position: "bottom_right",
          scalePct: 30,
          fadeInSec: 0.3,
          fadeOutSec: 0.3,
        },
      ],
      bgmClips: [],
      sfxClips: [],
    };

    const { args, totalDurationSec } = buildNleMixFfmpegArgs({
      baseFile: rawVideo,
      timeline,
      imageSources: { "overlay_logo.png": testImg },
      outputFile: mixedOut,
      includeVideo: true,
      hasBaseAudio: true,
      width: 640,
      height: 360,
    });

    assert.ok(totalDurationSec >= 2.9);
    // Ensure args contains loop and overlay filter for image
    const filterArg = args[args.indexOf("-filter_complex") + 1];
    assert.ok(filterArg.includes("overlay="), "filter_complex should include overlay filter");
    assert.ok(filterArg.includes("between(t,"), "filter_complex overlay should have between(t,..) enable condition");

    await runFfmpeg(args, 120000);
    const probe = await probeMediaFile(mixedOut);
    assert.equal(probe.hasVideo, true);
    assert.equal(probe.hasAudio, true);
    assert.ok(probe.durationSec >= 2.8, `Expected ~3s video, got ${probe.durationSec}`);
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});

