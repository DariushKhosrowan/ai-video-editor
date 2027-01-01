import test from "node:test";
import assert from "node:assert/strict";
import { execFile } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { promisify } from "node:util";

import {
  SILENCE_CUT_PRESETS,
  VOICE_POLISH_PRESETS,
  analyzeAudioTelemetry,
  buildJumpCutVoiceClips,
  buildVoicePolishFilter,
  computeAdaptiveSilenceThresholdDb,
  detectSpeechSegments,
  detectSpeechSegmentsFromEnvelope,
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
  cutRangeFromTimeline,
  getClipDurationSec,
  normalizeMixConfig,
  normalizeTimelineForTake,
} from "./nleTimeline.js";
import {
  COLOR_GRADE_PRESETS,
  VIDEO_TRANSITION_TYPES,
  buildColorGradeFilter,
  buildPunchInFfmpegArgs,
  buildPunchInSplitPlan,
  buildStitchExportFfmpegArgs,
  buildStitchPlan,
  probeMediaFile,
} from "./recordingStudio.js";
import {
  analyzeProjectIntelligence,
  auditRetentionMechanics,
  autoOptimizeProjectDeck,
  buildYouTubeChaptersAndMetadata,
  computeSalienceScores,
  injectSmartHighlights,
  smartAutoDirectScript,
} from "./smartStudioAlgorithms.js";
import { findChromiumBinary, findPlaywrightChromium, resolveSlideAspectFormat } from "./stageRenderer.js";

const execFileAsync = promisify(execFile);

test("parseSilenceDetectOutput detects gaps, preserves padded speech intervals, and enforces overTrimProtected anti-destruction guard", () => {
  const stderr = [
    "[silencedetect @ 0x1] silence_start: 1.20",
    "[silencedetect @ 0x1] silence_end: 2.80 | silence_duration: 1.60",
    "[silencedetect @ 0x1] silence_start: 4.10",
    "[silencedetect @ 0x1] silence_end: 5.50 | silence_duration: 1.40",
  ].join("\n");

  const parsed = parseSilenceDetectOutput(stderr, 6.5);
  assert.equal(parsed.silences.length, 2);
  assert.equal(parsed.speechSegments.length, 3);
  assert.equal(parsed.overTrimProtected, false);
  assert.ok(parsed.removedSec > 1.5, `expected >1.5s removed, got ${parsed.removedSec}`);

  // Anti-destruction guard: when an overly aggressive threshold marks 98% of the audio as silence, it MUST NOT wipe the clip!
  const destructiveStderr = [
    "[silencedetect @ 0x1] silence_start: 0.00",
    "[silencedetect @ 0x1] silence_end: 9.85 | silence_duration: 9.85",
  ].join("\n");
  const guarded = parseSilenceDetectOutput(destructiveStderr, 10.0);
  assert.equal(guarded.overTrimProtected, true, "overTrimProtected must trigger when >80% of clip would be wiped");
  assert.equal(guarded.speechSegments.length, 1);
  assert.equal(guarded.speechSegments[0].srcStart, 0);
  assert.equal(guarded.speechSegments[0].srcEnd, 10);
  assert.equal(guarded.removedSec, 0);

  // Adaptive threshold calculation for quiet microphones (-31 dB RMS, -50 dB noise floor)
  assert.ok(SILENCE_CUT_PRESETS.balanced);
  const adaptiveDb = computeAdaptiveSilenceThresholdDb(
    { rmsDb: -31, integratedLufs: -30, noiseFloorDb: -52 },
    { preset: "balanced" },
  );
  assert.ok(adaptiveDb <= -40, `Quiet mic (-31dB RMS) must get threshold <= -40dB (got ${adaptiveDb}dB), never -36dB!`);

  // 50Hz RMS dB envelope VAD fallback
  const fakeEnv = [
    ...new Array(40).fill(-24), // 0.0..0.8s speech
    ...new Array(45).fill(-52), // 0.8..1.7s silence (0.9s)
    ...new Array(50).fill(-23), // 1.7..2.7s speech
  ];
  const envResult = detectSpeechSegmentsFromEnvelope(fakeEnv, 0.02, 2.7, { minSilenceDur: 0.45 });
  assert.equal(envResult.silences.length, 1);
  assert.equal(envResult.speechSegments.length, 2);
  assert.equal(envResult.overTrimProtected, false);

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

  // Retention guardrail tests: slow disconnected story hook should be flagged; tight reality-connected hook passes
  const slowBadIntro = [
    { template: "podcast_reel", title: "1970s Italy", duration: 28, act: 1, say: "In Rome 1974 a dramatic phone call rang in the dark." },
    { template: "chapter_card", title: "Random Shift", act: 2, duration: 14, say: "A freelancer sent an invoice." },
    { template: "podcast_end", title: "Goodbye", act: 2, duration: 10, say: "Thanks for watching." },
  ];
  const badAudit = auditRetentionMechanics(slowBadIntro);
  assert.equal(badAudit.hookBridgeOk, false);
  assert.ok(badAudit.abruptTransitions.length >= 1);
  assert.equal(badAudit.outroEngagementOk, false);

  const badIntel = analyzeProjectIntelligence(slowBadIntro, {});
  assert.ok(badIntel.suggestions.some((s) => s.id === "fix-first-15s-hook"));
  assert.ok(badIntel.suggestions.some((s) => s.id === "fix-transition-bridges"));

  const strongIntro = [
    { template: "podcast_reel", title: "Why Saying No Hurts", duration: 14, act: 1, say: "If you struggle to tell a friend or coworker no, watch why these five quiet seconds freeze the room?" },
    { template: "podcast_topic", title: "Part 1", act: 2, duration: 14, say: "Why does your brain react before anyone speaks?" },
    { template: "podcast_end", title: "Up Next", next_video_title: "Next Episode: AI Confidence", cta: "Comment below: when did you say yes?", act: 2, say: "Watch the next episode and tell me in the comments?" },
  ];
  const goodAudit = auditRetentionMechanics(strongIntro);
  assert.equal(goodAudit.hookBridgeOk, true);
  assert.equal(goodAudit.transitionBridgeScore, 100);
  assert.equal(goodAudit.outroEngagementOk, true);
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
    resolution: "1080x1920",
    cameraMode: "auto",
    voicePolishFilter: buildVoicePolishFilter("radio-master-punch"),
    globalBgm: {
      filePath: "/tmp/bgm.wav",
      volume: 0.2,
      ducking: 0.65,
      timelineStartSec: 0.8,
      timelineEndSec: 4.2,
      sourceOffsetSec: 2.5,
      fadeInSec: 0.6,
      fadeOutSec: 0.8,
    },
    subtitleFilter: buildAssSubtitleFilter("/tmp/caps.ass"),
    videoTransition: "slideup",
    colorGrade: "cinema-teal-orange",
    pacingMultiplier: 1.1,
  });
  const fc = args[args.indexOf("-filter_complex") + 1];
  assert.ok(fc.includes("overlay=(W-w)/2:H-h-"), "9:16 portrait SCAM layout should dock PiP camera at bottom-center");
  assert.ok(fc.includes("xfade=transition=slideup"), "expected slideup xfade transition");
  assert.ok(fc.includes("colorbalance="), "expected cinema-teal-orange color grade filter");
  assert.ok(fc.includes("atempo=1.100"), "expected pacingMultiplier audio tempo adjustment");
  assert.ok(fc.includes("atrim=start=2.500:end=5.900"), "expected global BGM sourceOffsetSec and custom duration");
  assert.ok(fc.includes("adelay=800|800"), "expected global BGM timelineStartSec adelay");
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

    // Quiet mic test (-32dB speech, where old hardcoded -36dB or -30dB would fail or wipe speech!)
    const quietWav = path.join(tmpDir, "quiet_speech_gaps.wav");
    await execFileAsync("ffmpeg", [
      "-y",
      "-f", "lavfi", "-i", "sine=frequency=340:duration=1.1",
      "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono:d=0.95",
      "-f", "lavfi", "-i", "sine=frequency=410:duration=1.2",
      "-filter_complex", "[0:a]volume=-32dB[a0];[2:a]volume=-32dB[a2];[a0][1:a][a2]concat=n=3:v=0:a=1[outa]",
      "-map", "[outa]",
      quietWav,
    ]);
    const quietDetected = await detectSpeechSegments(quietWav, 3.25, { preset: "balanced", adaptive: true });
    assert.equal(quietDetected.overTrimProtected, false, "Quiet mic speech with a 0.95s pause must not trigger over-trim");
    assert.equal(quietDetected.silences.length, 1, "Adaptive VAD must find the 0.95s pause in quiet -32dB speech");
    assert.equal(quietDetected.speechSegments.length, 2, "Adaptive VAD must preserve both quiet -32dB speech phrases");
    assert.ok(quietDetected.keptSec >= 2.1, `Expected >=2.1s of quiet speech kept, got ${quietDetected.keptSec}s`);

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

test("stageRenderer finds Playwright's Chromium in its browsers folder (any build, headless shell first)", () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "kh-pw-"));
  try {
    const mk = (rel) => {
      const p = path.join(root, rel);
      fs.mkdirSync(path.dirname(p), { recursive: true });
      fs.writeFileSync(p, "");
      return p;
    };
    assert.equal(findPlaywrightChromium(root), null);
    const full = mk("chromium-1300/chrome-linux/chrome");
    assert.equal(findPlaywrightChromium(root), full);
    mk("chromium_headless_shell-1200/chrome-headless-shell-linux64/chrome-headless-shell");
    const shell = mk("chromium_headless_shell-1260/chrome-headless-shell-linux-arm64/chrome-headless-shell");
    assert.equal(findPlaywrightChromium(root), shell);
    assert.equal(findChromiumBinary({ PLAYWRIGHT_BROWSERS_PATH: root }), shell);
    assert.equal(findChromiumBinary({ CHROMIUM_PATH: full, PLAYWRIGHT_BROWSERS_PATH: root }), full);
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
  }
});

test("Live On-Timeline Voice Insert (insert_at_playhead), Range Cut (cutRangeFromTimeline), and Broadcast 3-Bus Smart Audio Mixing with real FFmpeg", async () => {
  // 1. Verify insert_at_playhead split plan preserves both prefix [0..playhead] and suffix [playhead..end]
  const insertPlan = buildPunchInSplitPlan({
    origDurationSec: 5.0,
    punchStartSec: 2.0,
    replaceDurationSec: 1.2,
    mode: "insert_at_playhead",
  });
  assert.equal(insertPlan.mode, "insert_at_playhead");
  assert.equal(insertPlan.segments.length, 3);
  assert.equal(insertPlan.segments[0].source, "original");
  assert.equal(insertPlan.segments[0].endSec, 2.0);
  assert.equal(insertPlan.segments[1].source, "replacement");
  assert.equal(insertPlan.segments[1].durationSec, 1.2);
  assert.equal(insertPlan.segments[2].source, "original");
  assert.equal(insertPlan.segments[2].startSec, 2.0);
  assert.equal(insertPlan.segments[2].endSec, 5.0);

  // 2. Verify cutRangeFromTimeline excises [1.0..2.5s] and ripple-closes the gap
  const initialClips = [
    { id: "v_1", sourceStartSec: 0, sourceEndSec: 5.0, timelineStartSec: 0, gain: 1, speed: 1, muted: false },
  ];
  const cutRes = cutRangeFromTimeline(initialClips, 1.0, 2.5, "voice", { ripple: true });
  assert.equal(cutRes.didCut, true);
  assert.equal(cutRes.removedSec, 1.5);
  assert.equal(cutRes.clips.length, 2);
  assert.equal(cutRes.clips[0].sourceStartSec, 0);
  assert.equal(cutRes.clips[0].sourceEndSec, 1.0);
  assert.equal(cutRes.clips[0].timelineStartSec, 0);
  assert.equal(cutRes.clips[1].sourceStartSec, 2.5);
  assert.equal(cutRes.clips[1].sourceEndSec, 5.0);
  assert.equal(cutRes.clips[1].timelineStartSec, 1.0, "Second clip must ripple back to 1.0s without gap");

  // 3. Real FFmpeg execution of insert_at_playhead with matchVoiceLevel + 3-Bus Smart Audio Mixing
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "khordegir-live-insert-3bus-"));
  try {
    const origWav = path.join(tmpDir, "orig.wav");
    const patchWav = path.join(tmpDir, "patch.wav");
    const insertedWav = path.join(tmpDir, "inserted.wav");
    const bgmWav = path.join(tmpDir, "bgm.wav");
    const sfxWav = path.join(tmpDir, "sfx.wav");
    const mixedOutWav = path.join(tmpDir, "mixed_3bus.wav");

    await execFileAsync("ffmpeg", ["-y", "-f", "lavfi", "-i", "sine=frequency=380:duration=3.0", origWav]);
    await execFileAsync("ffmpeg", ["-y", "-f", "lavfi", "-i", "sine=frequency=520:duration=1.2", patchWav]);
    await execFileAsync("ffmpeg", ["-y", "-f", "lavfi", "-i", "sine=frequency=180:duration=4.5", bgmWav]);
    await execFileAsync("ffmpeg", ["-y", "-f", "lavfi", "-i", "sine=frequency=880:duration=0.6", sfxWav]);

    const punchArgs = buildPunchInFfmpegArgs({
      origFile: origWav,
      patchFile: patchWav,
      outputFile: insertedWav,
      plan: buildPunchInSplitPlan({
        origDurationSec: 3.0,
        punchStartSec: 1.5,
        replaceDurationSec: 1.2,
        mode: "insert_at_playhead",
      }),
      includeVideo: false,
      matchVoiceLevel: true,
    });
    const punchFc = punchArgs[punchArgs.indexOf("-filter_complex") + 1];
    assert.ok(punchFc.includes("dynaudnorm="), "insert_at_playhead should apply voice level matching");
    assert.ok(punchFc.includes("c1=qsin:c2=qsin"), "insert_at_playhead should use quarter-sine crossfades");

    await execFileAsync("ffmpeg", punchArgs, { timeout: 30000 });
    const insertedProbe = await probeMediaFile(insertedWav);
    assert.ok(insertedProbe.durationSec >= 3.9, `Expected ~4.1s after inserting 1.2s into 3.0s take, got ${insertedProbe.durationSec}s`);

    // 4. Test Broadcast 3-Bus Smart Audio Mixing (Voice Bus + BGM Vocal-Pocket Carve + SFX Softener & Sidechain Ducking)
    const mixConfig = normalizeMixConfig({
      voiceBusGain: 1.08,
      voicePresenceBoost: true,
      bgmVocalCarveDb: -5.0,
      bgmMasterGain: 1.0,
      duckProfile: "smooth_podcast",
      sfxMasterGain: 0.65,
      sfxDuckUnderVoice: 0.52,
      sfxSoftFilter: true,
    });
    const tl = normalizeTimelineForTake({
      durationSec: insertedProbe.durationSec,
      timeline: {
        mixConfig,
        voiceClips: [
          { id: "v_1", sourceStartSec: 0, sourceEndSec: insertedProbe.durationSec, timelineStartSec: 0, gain: 1.0 },
        ],
        bgmClips: [
          {
            id: "b_1",
            trackId: "bgm-podcast-warm",
            timelineStartSec: 0,
            durationSec: insertedProbe.durationSec,
            fadeInSec: 0.5,
            fadeOutSec: 0.8,
            volume: 0.22,
            ducking: 0.68,
            muted: false,
          },
        ],
        sfxClips: [
          {
            id: "s_1",
            sfxId: "sfx-soft-whoosh",
            timelineStartSec: 1.0,
            durationSec: 0.6,
            volume: 0.65,
            muted: false,
          },
        ],
      },
    });

    const nleMix = buildNleMixFfmpegArgs({
      baseFile: insertedWav,
      includeVideo: false,
      hasBaseAudio: true,
      timeline: tl,
      mixConfig,
      bgmSources: { "track:bgm-podcast-warm": bgmWav },
      sfxSources: { "sfx:sfx-soft-whoosh": sfxWav },
      outputFile: mixedOutWav,
      voicePolishFilter: buildVoicePolishFilter("youtube-crisp"),
    });
    const mixFc = nleMix.args[nleMix.args.indexOf("-filter_complex") + 1];
    assert.ok(mixFc.includes("equalizer=f=1850:t=q:w=1.15:g=-5.0"), "BGM bus must carve 1850Hz vocal pocket");
    assert.ok(mixFc.includes("[bgm_raw][voice_sc_bgm]sidechaincompress="), "BGM bus must sidechain-duck under voice");
    assert.ok(mixFc.includes("[sfx_shaped][voice_sc_sfx]sidechaincompress="), "SFX bus must sidechain-duck under voice");
    assert.ok(mixFc.includes("equalizer=f=2200:t=q:w=1.35:g=-2.8"), "SFX bus must tame harsh 2.2kHz transients");

    await execFileAsync("ffmpeg", nleMix.args, { timeout: 30000 });
    assert.ok(fs.existsSync(mixedOutWav), "3-bus mixed output file must exist");
    const mixProbe = await probeMediaFile(mixedOutWav);
    assert.equal(mixProbe.hasAudio, true);
    assert.ok(mixProbe.durationSec >= 3.8, `Expected ~4.1s 3-bus mix output, got ${mixProbe.durationSec}s`);
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});

