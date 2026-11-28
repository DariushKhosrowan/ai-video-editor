import test from "node:test";
import assert from "node:assert/strict";
import { execFile } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { promisify } from "node:util";

import {
  VOICE_POLISH_PRESETS,
  analyzeAudioTelemetry,
  buildJumpCutVoiceClips,
  buildVoicePolishFilter,
  detectSpeechSegments,
  parseAudioTelemetryOutput,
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
import {
  buildNleMixFfmpegArgs,
  buildSmartBgmClipForTimeline,
  getClipDurationSec,
  normalizeTimelineForTake,
} from "./nleTimeline.js";
import {
  COLOR_GRADE_PRESETS,
  VIDEO_TRANSITION_TYPES,
  buildColorGradeFilter,
  buildStitchExportFfmpegArgs,
  buildStitchPlan,
  probeMediaFile,
} from "./recordingStudio.js";
import {
  analyzeProjectIntelligence,
  autoOptimizeProjectDeck,
  buildYouTubeChaptersAndMetadata,
  computeSalienceScores,
  injectSmartHighlights,
  smartAutoDirectScript,
} from "./smartStudioAlgorithms.js";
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

test("buildVoicePolishFilter covers all 7 studio mastering presets and parseAudioTelemetryOutput extracts EBU R128 LUFS", () => {
  assert.equal(VOICE_POLISH_PRESETS.length, 7);
  assert.ok(buildVoicePolishFilter("youtube-crisp").includes("acompressor"));
  assert.ok(buildVoicePolishFilter("podcast-warm").includes("loudnorm"));
  assert.ok(buildVoicePolishFilter("clean-denoise").includes("afftdn"));
  assert.ok(buildVoicePolishFilter("de-esser-cinema").includes("f=6400"));
  assert.ok(buildVoicePolishFilter("room-deverb-gate").includes("agate="));
  assert.ok(buildVoicePolishFilter("radio-master-punch").includes("dynaudnorm="));
  assert.equal(buildVoicePolishFilter("raw"), "");

  const fakeStderr = [
    "[Parsed_astats_0 @ 0x1] Peak level dB: -2.40",
    "[Parsed_astats_0 @ 0x1] RMS level dB: -19.80",
    "[Parsed_astats_0 @ 0x1] RMS trough dB: -37.20",
    "[Parsed_astats_0 @ 0x1] Dynamic range: 34.80",
    "  Integrated loudness:",
    "    I:         -24.5 LUFS",
    "  Loudness range:",
    "    LRA:         8.2 LU",
    "  True peak:",
    "    Peak:       -2.1 dBFS",
  ].join("\n");
  const telemetry = parseAudioTelemetryOutput(fakeStderr);
  assert.equal(telemetry.integratedLufs, -24.5);
  assert.equal(telemetry.peakDb, -2.4);
  assert.equal(telemetry.noiseFloorDb, -37.2);
  assert.equal(telemetry.isNoisyRoom, true);
  assert.equal(telemetry.recommendedPreset, "room-deverb-gate");
});

test("smartStudioAlgorithms: smartAutoDirectScript, analyzeProjectIntelligence, autoOptimizeProjectDeck, and YouTube Chapters", () => {
  const rawScript = [
    "راز موفقیت استودیوهای تولید محتوا — تحلیل جامع",
    "آیا می‌دانستید چرا بیشتر پروژه‌های ویدیویی در ماه اول متوقف می‌شوند؟",
    "طبق گزارش دانشگاه استنفورد: «کیفیت داده‌ها مهم‌تر از اندازه مدل است و بدون داده تمیز هیچ الگوریتمی معجزه نمی‌کند.»",
    "مقایسه روش سنتی در مقابل استودیو هوشمند خرده‌گیر نشان می‌دهد سرعت تولید محتوا ۴ برابر بیشتر می‌شود.",
    "در سال ۲۰۲۲ اولین نسخه منتشر شد، در سال ۲۰۲۴ موتور گرافیکی اضافه شد و در سال ۲۰۲۶ تدوین خودکار کامل گردید.",
    "مقایسه امتیاز سه روش مختلف: روش اول ۳۰ درصد، روش دوم ۵۵ درصد، روش سوم ۹۲ درصد بازدهی دارند.",
    "نکته مهم: همیشه قبل از ضبط، اسلایدها را با کارگردان هوشمند بهینه‌سازی کنید.",
  ].join("\n\n");

  const directed = smartAutoDirectScript(rawScript);
  assert.ok(directed.slides.length >= 6, `expected >=6 slides, got ${directed.slides.length}`);
  const templates = directed.slides.map((s) => s.template);
  assert.ok(templates.includes("title_card"), "should detect opening title_card");
  assert.ok(templates.includes("question_hook"), "should detect question_hook");
  assert.ok(
    templates.includes("quote") || templates.includes("article_zoom"),
    "should detect quote or article_zoom citation",
  );
  assert.ok(
    templates.includes("timeline") || templates.includes("compare") || templates.includes("bar_chart") || templates.includes("big_number"),
    "should detect structured data templates",
  );

  // Verify TF-IDF salience highlight injection
  const salience = computeSalienceScores(["الگوریتم هوشمند خرده‌گیر سرعت تدوین ویدیو را چهار برابر می‌کند"]);
  const highlighted = injectSmartHighlights("الگوریتم هوشمند خرده‌گیر سرعت تدوین ویدیو را چهار برابر می‌کند", salience);
  assert.ok(highlighted.includes("=="), "injectSmartHighlights should inject ==highlight== markers");

  // Analyze intelligence & auto-optimize
  const plainSlides = [
    { template: "bullet_list", title: "مقدمه", items: ["نکته اول بدون هایلایت", "نکته دوم برای تست"], say: "این یک متن ساده بدون علامت تاکید است که باید بهینه شود" },
    { template: "bullet_list", title: "بخش دوم", items: ["مورد الف", "مورد ب"], say: "در این بخش هم درباره الگوریتم صحبت می‌کنیم" },
    { template: "bullet_list", title: "بخش سوم", items: ["مورد ج", "مورد د"], say: "بخش سوم هم برای بررسی چیدمان دوربین است" },
  ];
  const beforeIntel = analyzeProjectIntelligence(plainSlides, {});
  const optimized = autoOptimizeProjectDeck(plainSlides);
  assert.ok(optimized.changesCount > 0, "autoOptimizeProjectDeck should apply enhancements");
  const afterIntel = analyzeProjectIntelligence(optimized.slides, {});
  assert.ok(afterIntel.overallScore >= beforeIntel.overallScore, "optimized deck should improve or maintain retention score");

  const chapters = buildYouTubeChaptersAndMetadata({
    slides: directed.slides,
    manifest: {},
    title: "تست فصل‌بندی هوشمند",
  });
  assert.ok(chapters.chaptersText.includes("00:00 "), "YouTube chapters must include 00:00 timestamp");
  assert.ok(chapters.tags.length >= 2, "Should generate salient SEO hashtags");
});

test("nleTimeline supports per-clip playback speed and 1-click Smart BGM Auto-Fit", () => {
  const tl = normalizeTimelineForTake({
    durationSec: 6.0,
    timeline: {
      voiceClips: [
        { id: "v1", sourceStartSec: 0, sourceEndSec: 3.0, timelineStartSec: 0, gain: 1, speed: 1.25 },
        { id: "v2", sourceStartSec: 3.0, sourceEndSec: 6.0, timelineStartSec: 2.5, gain: 1, speed: 1.0 },
      ],
      bgmClips: [],
      sfxClips: [],
    },
  });
  // 3.0s at 1.25x speed = 2.4s effective timeline duration
  assert.equal(getClipDurationSec(tl.voiceClips[0]), 2.4);

  const smartBgm = buildSmartBgmClipForTimeline(tl, { trackId: "chill-lofi", label: "Chill Lo-Fi" });
  assert.equal(smartBgm.timelineStartSec, 0);
  assert.ok(smartBgm.durationSec >= 5.5, "Smart BGM should span entire voice track");
  assert.equal(smartBgm.ducking, 0.65);

  const mixBuilt = buildNleMixFfmpegArgs({
    baseFile: "/tmp/take.webm",
    includeVideo: true,
    hasBaseAudio: true,
    timeline: { ...tl, bgmClips: [smartBgm] },
    bgmSources: { "track:chill-lofi": "/tmp/bgm.wav" },
    outputFile: "/tmp/mixed.webm",
    voicePolishFilter: buildVoicePolishFilter("de-esser-cinema"),
  });
  const fc = mixBuilt.args[mixBuilt.args.indexOf("-filter_complex") + 1];
  assert.ok(fc.includes("atempo=1.250"), "expected atempo speed filter on voice clip");
  assert.ok(fc.includes("(PTS-STARTPTS)/1.250"), "expected video setpts speed adjustment");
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

test("buildStitchPlan and buildStitchExportFfmpegArgs wire slides, PiP, voice polish, color grade LUT, xfade transitions, pacingMultiplier, global BGM, and ASS subtitles", () => {
  assert.ok(COLOR_GRADE_PRESETS.length >= 5);
  assert.ok(VIDEO_TRANSITION_TYPES.has("slideup"));
  assert.ok(buildColorGradeFilter("cinema-teal-orange").includes("colorbalance="));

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
    voicePolishFilter: buildVoicePolishFilter("radio-master-punch"),
    globalBgm: { filePath: "/tmp/bgm.wav", volume: 0.2, ducking: 0.65, fadeInSec: 1.0, fadeOutSec: 1.0 },
    subtitleFilter: buildAssSubtitleFilter("/tmp/caps.ass"),
    videoTransition: "slideup",
    colorGrade: "cinema-teal-orange",
    pacingMultiplier: 1.1,
  });
  const fc = args[args.indexOf("-filter_complex") + 1];
  assert.ok(fc.includes("overlay="), "SCAM layout with webcam + slide should produce PiP overlay filter");
  assert.ok(fc.includes("xfade=transition=slideup"), "expected slideup xfade transition");
  assert.ok(fc.includes("colorbalance="), "expected cinema-teal-orange color grade filter");
  assert.ok(fc.includes("atempo=1.100"), "expected pacingMultiplier audio tempo adjustment");
  assert.ok(fc.includes("sidechaincompress="), "expected global BGM ducking");
  assert.ok(fc.includes("ass="), "expected burned-in ASS subtitle filter");
});

test("real FFmpeg execution: detectSpeechSegments + analyzeAudioTelemetry + stitch audio/video + colorGrade + Noto Sans Arabic ASS burn-in", async () => {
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

    const telemetry = await analyzeAudioTelemetry(wavWithGaps);
    assert.ok(Number.isFinite(telemetry.integratedLufs), "analyzeAudioTelemetry should measure real LUFS via FFmpeg");
    assert.ok(typeof telemetry.recommendedPreset === "string" && telemetry.recommendedPreset.length > 0);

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
      voicePolishFilter: buildVoicePolishFilter("de-esser-cinema"),
      globalBgm: { filePath: bgmWav, volume: 0.18, ducking: 0.65, fadeInSec: 0.4, fadeOutSec: 0.4 },
      subtitleFilter: buildAssSubtitleFilter(assFile),
      videoTransition: "cut",
      colorGrade: "warm-studio",
      pacingMultiplier: 1.05,
    });

    await execFileAsync("ffmpeg", stitchArgs, { timeout: 60000 });
    assert.ok(fs.existsSync(outMp4), "Final stitched MP4 must exist");
    const probe = await probeMediaFile(outMp4);
    assert.equal(probe.hasVideo, true);
    assert.equal(probe.hasAudio, true);
    assert.equal(probe.width, 1280);
    assert.equal(probe.height, 720);
    assert.ok(probe.durationSec > 2.0, `Expected ~2.76s MP4, got ${probe.durationSec}`);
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
