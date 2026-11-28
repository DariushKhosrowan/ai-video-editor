import test from "node:test";
import assert from "node:assert/strict";
import { execFile } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { promisify } from "node:util";

import {
  VOICE_POLISH_PRESETS,
  buildJumpCutVoiceClips,
  buildVoicePolishFilter,
  detectSpeechSegments,
  parseSilenceDetectOutput,
} from "./audioEnhance.js";
import {
  buildAssSubtitleFilter,
  buildProjectCaptions,
  extractSlideSpeechText,
  formatAss,
  formatSrt,
  splitCaptionChunks,
} from "./captionsBuilder.js";
import { normalizeTimelineForTake } from "./nleTimeline.js";
import { buildStitchExportFfmpegArgs, buildStitchPlan, probeMediaFile } from "./recordingStudio.js";
import { findChromiumBinary, resolveSlideAspectFormat } from "./stageRenderer.js";

const execFileAsync = promisify(execFile);

test("parseSilenceDetectOutput detects gaps and preserves padded speech intervals", () => {
  const stderr = [
    "[silencedetect @ 0x1] silence_start: 1.20",
    "[silencedetect @ 0x1] silence_end: 2.80 | silence_duration: 1.60",
    "[silencedetect @ 0x1] silence_start: 4.10",
    "[silencedetect @ 0x1] silence_end: 5.50 | silence_duration: 1.40",
  ].join("\n");

  const parsed = parseSilenceDetectOutput(stderr, 6.5);
  assert.equal(parsed.silences.length, 2);
  assert.equal(parsed.speechSegments.length, 3);
  assert.ok(parsed.removedSec > 1.5, `expected >1.5s removed, got ${parsed.removedSec}`);

  const clips = buildJumpCutVoiceClips(parsed.speechSegments);
  assert.equal(clips.length, 3);
  assert.equal(clips[0].timelineStartSec, 0);
  assert.ok(clips[1].timelineStartSec > 0.5);
  assert.ok(clips[1].sourceStartSec > clips[0].sourceEndSec);

  // Verify round-trip compatibility with nleTimeline normalization
  const norm = normalizeTimelineForTake({
    durationSec: 6.5,
    timeline: { voiceClips: clips, bgmClips: [], sfxClips: [] },
  }, null);
  assert.equal(norm.voiceClips.length, 3);
  assert.equal(norm.voiceClips[1].sourceStartSec, clips[1].sourceStartSec);
  assert.equal(norm.voiceClips[1].timelineStartSec, clips[1].timelineStartSec);
});

test("buildVoicePolishFilter covers all studio mastering presets", () => {
  assert.equal(VOICE_POLISH_PRESETS.length, 4);
  assert.ok(buildVoicePolishFilter("youtube-crisp").includes("acompressor"));
  assert.ok(buildVoicePolishFilter("podcast-warm").includes("loudnorm"));
  assert.ok(buildVoicePolishFilter("clean-denoise").includes("afftdn"));
  assert.equal(buildVoicePolishFilter("raw"), "");
});

test("captionsBuilder extracts RTL/LTR speech, chunks captions, and formats valid SRT and Noto Sans Arabic ASS", () => {
  const slide = {
    template: "bullet-list",
    say: "[emphasis] سلام بچه‌ها! امروز توی ==خرده‌گیر استودیو== یاد می‌گیریم چطور بدون نیاز به هیچ تدوینگری ویدیوی کامل یوتیوب بسازیم.",
  };
  const extracted = extractSlideSpeechText(slide);
  assert.ok(!extracted.includes("[emphasis]"));
  assert.ok(!extracted.includes("=="));

  const chunks = splitCaptionChunks(extracted, 6);
  assert.ok(chunks.length >= 2);

  const cues = buildProjectCaptions({
    slides: [slide],
    segments: [{ slideIndex: 0, effectiveSec: 4.5 }],
    maxWordsPerChunk: 6,
  });
  assert.ok(cues.length >= 2);
  assert.equal(cues[0].dir, "rtl");

  const srt = formatSrt(cues);
  assert.ok(srt.includes("00:00:00,000 -->"));

  const ass = formatAss(cues, { width: 1920, height: 1080, stylePreset: "youtube-clean" });
  assert.ok(ass.includes("Style: Default,Noto Sans Arabic,"));
  assert.ok(ass.includes("Dialogue: 0,"));

  const filter = buildAssSubtitleFilter("/tmp/my:sub's,test.ass");
  assert.ok(filter.includes("ass='"));
  assert.ok(filter.includes("\\:"));
});

test("buildStitchPlan and buildStitchExportFfmpegArgs wire slides, PiP, voice polish, global BGM, and ASS subtitles", () => {
  const manifest = {
    activeTakeBySlide: { "0": "t1", "1": "t2" },
    takes: [
      { id: "t1", slideIndex: 0, filename: "t1.webm", durationSec: 3.0, trimIn: 0, trimOut: 3.0, hasVideo: true, hasAudio: true },
      { id: "t2", slideIndex: 1, filename: "t2.webm", durationSec: 2.5, trimIn: 0, trimOut: 2.5, hasVideo: false, hasAudio: true },
    ],
  };
  const slides = [
    { template: "title", layout: "SCAM", say: "مقدمه" },
    { template: "bullet-list", layout: "SLIDE", say: "نکته اول" },
  ];
  const plan = buildStitchPlan(manifest, slides, {});
  assert.equal(plan.segments.length, 2);
  assert.equal(plan.segments[0].layout, "SCAM");
  assert.equal(plan.segments[1].layout, "SLIDE");

  const args = buildStitchExportFfmpegArgs({
    segmentFiles: [
      { ...plan.segments[0], filePath: "/tmp/t1.webm", renderedSlidePath: "/tmp/s0.mp4" },
      { ...plan.segments[1], filePath: "/tmp/t2.webm", renderedSlidePath: "/tmp/s1.mp4" },
    ],
    outputFile: "/tmp/out.mp4",
    format: "mp4",
    resolution: "1920x1080",
    cameraMode: "auto",
    voicePolishFilter: buildVoicePolishFilter("youtube-crisp"),
    globalBgm: { filePath: "/tmp/bgm.wav", volume: 0.2, ducking: 0.65, fadeInSec: 1.0, fadeOutSec: 1.0 },
    subtitleFilter: buildAssSubtitleFilter("/tmp/caps.ass"),
    videoTransition: "fade",
  });
  const fc = args[args.indexOf("-filter_complex") + 1];
  assert.ok(fc.includes("overlay="), "SCAM layout with webcam + slide should produce PiP overlay filter");
  assert.ok(fc.includes("xfade=transition=fade"), "expected fade xfade transition");
  assert.ok(fc.includes("sidechaincompress="), "expected global BGM ducking");
  assert.ok(fc.includes("ass="), "expected burned-in ASS subtitle filter");
});

test("real FFmpeg execution: detectSpeechSegments + stitch audio/video + Noto Sans Arabic ASS burn-in", async () => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "khordegir-zero-editor-test-"));
  try {
    const wavWithGaps = path.join(tmpDir, "speech_gaps.wav");
    // 0.0..0.9s tone, 0.9..2.0s silence, 2.0..2.9s tone
    await execFileAsync("ffmpeg", [
      "-y",
      "-f", "lavfi", "-i", "sine=frequency=440:duration=0.9",
      "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono:d=1.1",
      "-f", "lavfi", "-i", "sine=frequency=520:duration=0.9",
      "-filter_complex", "[0:a][1:a][2:a]concat=n=3:v=0:a=1[outa]",
      "-map", "[outa]",
      wavWithGaps,
    ]);

    const detected = await detectSpeechSegments(wavWithGaps, 2.9, { minSilenceDur: 0.45, noiseDb: -36 });
    assert.ok(detected.silences.length >= 1, "FFmpeg silencedetect should find the 1.1s silence gap");
    assert.ok(detected.speechSegments.length >= 2, "FFmpeg should isolate 2 speech segments");

    const bgmWav = path.join(tmpDir, "bgm.wav");
    await execFileAsync("ffmpeg", ["-y", "-f", "lavfi", "-i", "sine=frequency=220:duration=3.0", bgmWav]);

    const slideMp4 = path.join(tmpDir, "slide0.mp4");
    await execFileAsync("ffmpeg", [
      "-y",
      "-f", "lavfi", "-i", "color=c=#14213d:s=1280x720:r=30:d=2.9",
      "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", slideMp4,
    ]);

    const assFile = path.join(tmpDir, "test_fa.ass");
    const cues = buildProjectCaptions({
      slides: [{ say: "سلام این تست واقعی زیرنویس فارسی با خرده‌گیر استودیو است." }],
      segments: [{ slideIndex: 0, effectiveSec: 2.9 }],
    });
    fs.writeFileSync(assFile, formatAss(cues, { width: 1280, height: 720, stylePreset: "youtube-clean" }), "utf-8");

    const outMp4 = path.join(tmpDir, "final_out.mp4");
    const stitchArgs = buildStitchExportFfmpegArgs({
      segmentFiles: [
        {
          slideIndex: 0,
          filePath: wavWithGaps,
          renderedSlidePath: slideMp4,
          hasVideo: false,
          hasAudio: true,
          trimIn: 0,
          trimOut: 2.9,
          effectiveSec: 2.9,
          layout: "SLIDE",
        },
      ],
      outputFile: outMp4,
      format: "mp4",
      resolution: "1280x720",
      normalizeAudio: true,
      voicePolishFilter: buildVoicePolishFilter("youtube-crisp"),
      globalBgm: { filePath: bgmWav, volume: 0.18, ducking: 0.65, fadeInSec: 0.4, fadeOutSec: 0.4 },
      subtitleFilter: buildAssSubtitleFilter(assFile),
      videoTransition: "cut",
    });

    await execFileAsync("ffmpeg", stitchArgs, { timeout: 60000 });
    assert.ok(fs.existsSync(outMp4), "Final stitched MP4 must exist");
    const probe = await probeMediaFile(outMp4);
    assert.equal(probe.hasVideo, true);
    assert.equal(probe.hasAudio, true);
    assert.equal(probe.width, 1280);
    assert.equal(probe.height, 720);
    assert.ok(probe.durationSec > 2.2, `Expected ~2.9s MP4, got ${probe.durationSec}`);
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});

test("stageRenderer resolves Chromium binary and aspect formats accurately", () => {
  assert.equal(resolveSlideAspectFormat(1920, 1080), "16:9");
  assert.equal(resolveSlideAspectFormat(1080, 1920), "9:16");
  assert.equal(resolveSlideAspectFormat(1080, 1080), "1:1");
  const bin = findChromiumBinary();
  assert.ok(bin && fs.existsSync(bin), "Chromium headless shell binary should be available locally");
});
