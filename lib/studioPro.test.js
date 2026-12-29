import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

import {
  PROMPTER_THEMES,
  VALID_GUIDE_POSITIONS,
  estimateStepSpeechStats,
  stepTargetSlideIndex,
  buildVoiceScrollDelta,
  loadSavedPrefs,
} from "../khordegir-studio/khordegir/obs_console/prompter.js";
import {
  toFa,
  formatClockTime,
  computeSlideCoverage,
  clampPunchRange,
} from "../khordegir-studio/khordegir/editor/recording-studio-ui.js";
import {
  formatSlideShortTitle,
  getTakesForSlide,
  resolveSelectedTake,
  buildSlideDeckItems,
  computePreRollWindow,
  resolveNextTargetSlide,
} from "../khordegir-studio/khordegir/obs_console/studio-deck-logic.js";
import { hydrateManifest } from "./recordingStudio.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, "..");

test("OBS Teleprompter Pro: speech stats, slide index resolution, voice-sync scroll, and prefs clamping", () => {
  assert.equal(PROMPTER_THEMES.length, 5);
  assert.ok(PROMPTER_THEMES.includes("oled-dark"));
  assert.ok(PROMPTER_THEMES.includes("chroma-green"));
  assert.deepEqual(VALID_GUIDE_POSITIONS, ["upper", "top", "center"]);

  const stats = estimateStepSpeechStats("سلام به [smug] همه همراهان عزیز استودیو", 120);
  assert.equal(stats.words, 6);
  assert.equal(stats.estimatedSec, 3);
  assert.equal(stats.formattedEta, "۰۰:۰۳");
  assert.equal(estimateStepSpeechStats("", 140).words, 0);

  assert.equal(stepTargetSlideIndex({ slideIndex: 2, slide: 3 }), 2);
  assert.equal(stepTargetSlideIndex({ slide: 4 }), 3);
  assert.equal(stepTargetSlideIndex({ slide: 0 }), -1);

  assert.equal(buildVoiceScrollDelta(0.01, 0.05, 1.2, 0.04), 0);
  assert.ok(buildVoiceScrollDelta(0.25, 0.05, 1.2, 0.04) > 0);
  assert.equal(buildVoiceScrollDelta(0.3, 0, 1.2), 0);

  const prefs = loadSavedPrefs();
  assert.equal(prefs.prompterTheme, "oled-dark");
  assert.equal(prefs.lineHeight, 1.75);
  assert.equal(prefs.textWidthPct, 88);
  assert.equal(prefs.guidePos, "upper");
});

test("Recording Studio UI pure helpers: Persian clock formatting, coverage calculation, and punch-in clamping", () => {
  assert.equal(toFa("12:04"), "۱۲:۰۴");
  assert.equal(formatClockTime(65.4), "01:05.4");
  assert.equal(formatClockTime(-2), "00:00.0");

  const manifest = {
    activeTakeBySlide: { "0": "t2" },
    takes: [
      { id: "t1", slideIndex: 0, durationSec: 4.5, approved: false },
      { id: "t2", slideIndex: 0, durationSec: 6.2, trimIn: 0.2, trimOut: 5.2, approved: true, effectiveSec: 5.0 },
      { id: "t3", slideIndex: 2, durationSec: 3.4, approved: false },
    ],
  };
  const cov = computeSlideCoverage(manifest, [{}, {}, {}]);
  assert.equal(cov.totalSlides, 3);
  assert.equal(cov.coveredSlides, 2);
  assert.equal(cov.activeBySlide[0].id, "t2");
  assert.equal(cov.activeBySlide[2].id, "t3");
  assert.equal(cov.totalEffectiveSec, 8.4);

  const pCursor = clampPunchRange(10, 12, null, "from_cursor");
  assert.equal(pCursor.mode, "from_cursor");
  assert.equal(pCursor.startSec, 9.95);
  assert.equal(pCursor.endSec, 10);

  const pRange = clampPunchRange(10, 3.0, 2.5, "replace_range");
  assert.equal(pRange.mode, "replace_range");
  assert.equal(pRange.startSec, 3.0);
  assert.equal(pRange.endSec, 3.15);
});

test("Stage Motion Tokens & 18 Studio Themes load cleanly with Outro, Stagger Directions, Surface Styles & Stage Frames", () => {
  const stageObj = {
    themes: {},
    defineTheme(t) {
      this.themes[t.name] = t;
    },
  };
  const sandbox = {
    Stage: stageObj,
    window: {
      Stage: stageObj,
    },
    console,
  };
  sandbox.window.window = sandbox.window;
  vm.createContext(sandbox);

  const loadRel = (rel) => {
    const code = fs.readFileSync(path.join(ROOT, rel), "utf8");
    vm.runInContext(code, sandbox, { filename: rel });
  };

  loadRel("khordegir-studio/khordegir/stage/motion-tokens.js");
  loadRel("khordegir-studio/khordegir/themes/_list.js");
  for (const tf of sandbox.window.THEME_FILES) {
    loadRel(`khordegir-studio/khordegir/themes/${tf}`);
  }

  const MT = sandbox.window.StageMotionTokens;
  assert.equal(Object.keys(MT.OUTRO_PRESETS).length, 6);
  assert.equal(Object.keys(MT.STAGGER_DIRECTIONS).length, 5);
  assert.equal(Object.keys(MT.SURFACE_STYLES).length, 5);
  assert.equal(Object.keys(MT.STAGE_FRAMES).length, 5);
  assert.ok(MT.EDITOR_I18N.fa.recordingStudio);
  assert.ok(MT.EDITOR_I18N.en.recordingStudio);

  // 22 = the 21 Studio themes + the history visual system's `mazda-living-atlas` (added with the historical plan,
  // 946912b; the count here had not been updated). Every listed file must register exactly one theme.
  assert.equal(sandbox.window.THEME_FILES.length, 22);
  assert.equal(Object.keys(sandbox.window.Stage.themes).length, 22);
  for (const name of ["studio-obsidian", "warm-atelier", "broadcast-graphite", "sage-botanical", "english-convey", "mazda-living-atlas"]) {
    assert.ok(sandbox.window.Stage.themes[name], `Missing new theme ${name}`);
  }
  assert.equal(sandbox.window.Stage.themes["english-convey"].dir, "ltr");
  assert.equal(sandbox.window.Stage.themes["english-convey"].digits, "latin");
  assert.equal(sandbox.window.Stage.themes["mazda-media"].dir, "ltr");
  assert.notEqual(sandbox.window.Stage.themes["mazda-media-fa"].dir, "ltr"); // RTL is the engine default
});

test("OBS Performance Deck logic: slide titles, takes resolution, deck items, pre-roll punch-in, and next target slide", () => {
  const slides = [
    { template: "cover", title: "**مقدمهٔ [smug] مهم**\nبرای شروع" },
    { template: "bullets", headline: "نکات کلیدی پروژه و مقایسه بسیار طولانی که باید کوتاه شود" },
    { template: "quote" },
  ];
  assert.equal(formatSlideShortTitle(slides[0], 0), "مقدمهٔ مهم برای شروع");
  assert.ok(formatSlideShortTitle(slides[1], 1).endsWith("…"));
  assert.equal(formatSlideShortTitle(slides[2], 2), "quote");
  assert.equal(formatSlideShortTitle(null, 3), "اسلاید ۴");

  const manifest = {
    activeTakeBySlide: { "0": "t2" },
    takes: [
      { id: "t1", slideIndex: 0, durationSec: 4.5, approved: false, filename: "a.webm" },
      { id: "t2", slideIndex: 0, durationSec: 6.2, trimIn: 0.2, trimOut: 5.2, approved: true, hasVideo: true, markers: [{ t: 2.1 }], filename: "b.webm" },
      { id: "t3", slideIndex: 2, durationSec: 3.4, approved: false, filename: "c.webm" },
    ],
    exports: [{ filename: "final.mp4", format: "mp4" }],
  };

  assert.equal(getTakesForSlide(manifest, 0).length, 2);
  assert.equal(resolveSelectedTake(manifest, 0).id, "t2");
  assert.equal(resolveSelectedTake(manifest, 0, "t1").id, "t1");
  assert.equal(resolveSelectedTake(manifest, 1), null);

  const steps = [
    { slideIndex: 0 },
    { slideIndex: 1 },
    { slide: 3 },
  ];
  const items = buildSlideDeckItems(slides, manifest, steps);
  assert.equal(items.length, 3);
  assert.equal(items[0].takeCount, 2);
  assert.equal(items[0].hasRecording, true);
  assert.equal(items[0].hasVideo, true);
  assert.equal(items[0].markerCount, 1);
  assert.equal(items[1].hasRecording, false);
  assert.equal(items[1].durationLabel, "—");
  assert.equal(items[2].stepIndex, 2);
  assert.equal(items[2].hasRecording, true);

  const preStart = computePreRollWindow(0.1, 2.5, 10);
  assert.equal(preStart.hasPreRoll, false);
  const preMid = computePreRollWindow(5.0, 2.5, 10);
  assert.equal(preMid.hasPreRoll, true);
  assert.equal(preMid.audioStartSec, 2.5);
  assert.equal(preMid.punchStartSec, 5.0);
  assert.equal(preMid.preRollActualSec, 2.5);

  // Slide 1 is still unrecorded so auto-advance after Slide 0 jumps to Slide 1; disabled stays on 0
  assert.equal(resolveNextTargetSlide(slides, manifest, 0, false), 0);
  assert.equal(resolveNextTargetSlide(slides, manifest, 0, true), 1);
  assert.equal(resolveNextTargetSlide(slides, manifest, 1, true), 2);

  // Hydrate manifest adds effectiveSec, mediaUrl, and export url cleanly
  const hydrated = hydrateManifest(manifest, "demo proj", null);
  assert.equal(hydrated.takes[1].effectiveSec, 5);
  assert.equal(hydrated.takes[0].mediaUrl, "/api/projects/demo%20proj/recordings/media/a.webm");
  assert.equal(hydrated.exports[0].url, "/api/projects/demo%20proj/exports/final.mp4");
});

