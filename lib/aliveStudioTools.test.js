import test from "node:test";
import assert from "node:assert/strict";
import {
  DEFAULT_EDITORIAL_MEDIA_CATALOG,
  YOUTUBE_CHANNEL_LOOKS,
  applyHostLowerThirdsToDeck,
  applyLuxuryYouTuberPolish,
  applySlowCinemaUpgrade,
  applyYouTubeChannelLook,
  autoEnrichSlidesWithMultiPhotoSequences,
  autoIllustrateDeckWithBRoll,
  computeDeckAliveReport,
  convertDeckToViralPodcastVideo,
  countSpokenWords,
  createDocuEvidenceSlidePreset,
  createEndScreenCtaSlidePreset,
  createPodcastReelSlidePreset,
  createPodcastTopicSlidePreset,
  createPodcastVideoSlidePreset,
  createViralHookSlidePreset,
  estimateSpeechDurationSec,
  generateYouTubeChapters,
  matchEditorialPhotosForSlide,
  syncAllSlideDurationsToSpeech,
} from "./aliveStudioTools.js";

test("countSpokenWords & estimateSpeechDurationSec strip stage cues and clamp cleanly", () => {
  assert.equal(countSpokenWords("Picture four friends [smug] at a café table. (pause) Why?"), 8);
  assert.equal(countSpokenWords(""), 0);
  assert.equal(estimateSpeechDurationSec(""), 8);
  const dur = estimateSpeechDurationSec("word ".repeat(45), 135);
  assert.equal(dur, 22.2);
  assert.equal(estimateSpeechDurationSec("word ".repeat(400), 135), 54);
});

test("matchEditorialPhotosForSlide deterministically picks topic-relevant offline images", () => {
  const cafeSlide = { title: "Four friends at a café table", say: "Someone lifts a phone at the coffee table." };
  const first = matchEditorialPhotosForSlide(cafeSlide, DEFAULT_EDITORIAL_MEDIA_CATALOG, 0, 2);
  const second = matchEditorialPhotosForSlide(cafeSlide, DEFAULT_EDITORIAL_MEDIA_CATALOG, 0, 2);
  assert.deepEqual(first, second);
  assert.equal(first.length, 2);
  assert.equal(first[0], "/assets/cafe-friends.jpg");

  const goffmanSlide = { title: "Social life as theater", say: "Goffman front stage and back stage performance." };
  const gMatch = matchEditorialPhotosForSlide(goffmanSlide, DEFAULT_EDITORIAL_MEDIA_CATALOG, 4, 1);
  assert.equal(gMatch[0], "/assets/theater-stage.jpg");

  const vanillaSlide = { title: "Why vanilla doesn't start an argument", say: "You pick vanilla and your friend picks chocolate flavor." };
  const vMatch = matchEditorialPhotosForSlide(vanillaSlide, DEFAULT_EDITORIAL_MEDIA_CATALOG, 10, 1);
  assert.equal(vMatch[0], "/assets/ice-cream-parlor.jpg");

  assert.ok(DEFAULT_EDITORIAL_MEDIA_CATALOG.length >= 17);
});

test("applySlowCinemaUpgrade sets slow cinema personality, pace, live camera, dust, reading bar, and syncs speech timing", () => {
  const raw = {
    title: "Test Deck",
    slides: [
      { template: "title_card", title: "Hello", say: "word ".repeat(30) },
      { template: "quote_card", quote: "Silence speaks", say: "" },
    ],
  };
  const upgraded = applySlowCinemaUpgrade(raw);
  assert.equal(upgraded.motionPersonality, "cinema-podcast");
  assert.equal(upgraded.motionPace, "cinema-slow");
  assert.equal(upgraded.camera, "live-filming");
  assert.equal(upgraded.particles, "studio-dust");
  assert.equal(upgraded.reading_bar, true);
  assert.equal(upgraded.livingStage.bgStyle, "dreamy-bokeh");
  assert.ok(upgraded.slides[0].duration >= 14);
  assert.equal(upgraded.slides[1].duration, 9);
  // Original object stays untouched
  assert.equal(raw.motionPersonality, undefined);
});

test("autoIllustrateDeckWithBRoll adds multi-photo B-Roll to long narrated slides without overwriting explicit photos", () => {
  const deck = {
    title: "Podcast Deck",
    slides: [
      { template: "title_card", title: "Opening", bg_image: "/assets/calm-coffee.jpg", say: "Short intro." },
      {
        template: "study_card",
        title: "Asch Conformity Lab",
        say: "In Solomon Asch conformity experiment with three wrong opponents at the lab table, social pressure pushed 36.8 percent of answers toward the wrong majority even when the matching line on the card was completely obvious to every single participant.",
      },
      { template: "podcast_reel", title: "Already a reel", photo1: "/assets/cafe-friends.jpg", photo2: "/assets/calm-coffee.jpg" },
    ],
  };

  const { data, illustratedCount } = autoIllustrateDeckWithBRoll(deck);
  assert.equal(illustratedCount, 1);
  assert.equal(data.slides[0].bg_image, "/assets/calm-coffee.jpg");
  assert.ok(Array.isArray(data.slides[1].broll_images));
  assert.equal(data.slides[1].broll_images.length, 3);
  assert.equal(data.slides[1].broll_images[0], "/assets/asch-conformity.jpg");
});

test("syncAllSlideDurationsToSpeech & createPodcastReelSlidePreset & computeDeckAliveReport work end-to-end", () => {
  const reel = createPodcastReelSlidePreset({ lang: "en", reelStyle: "card-deck" });
  assert.equal(reel.template, "podcast_reel");
  assert.equal(reel.reel_style, "card-deck");
  assert.equal(reel.photo1, "/assets/cafe-friends.jpg");
  assert.equal(reel.photo4, "/assets/calm-coffee.jpg");

  const deck = applySlowCinemaUpgrade({
    title: "Alive Check",
    slides: [
      reel,
      { template: "quote_card", quote: "Boundary", bg_image: "/assets/calm-coffee.jpg", say: "Hold a calm boundary." },
    ],
  });
  const synced = syncAllSlideDurationsToSpeech(deck, 130);
  assert.equal(synced.updatedCount, 2);
  assert.ok(synced.totalSec >= 12);

  const report = computeDeckAliveReport(synced.data);
  assert.equal(report.totalSlides, 2);
  assert.equal(report.withPhotos, 2);
  assert.equal(report.photoPct, 100);
  assert.equal(report.multiPhotoReels, 1);
  assert.equal(report.sayPct, 100);
  assert.equal(report.slowActive, true);
  assert.equal(report.readingBarEnabled, true);
});

test("applyLuxuryYouTuberPolish, createDocuEvidenceSlidePreset, and generateYouTubeChapters produce deterministic broadcast output", () => {
  const docu = createDocuEvidenceSlidePreset({ lang: "en" });
  assert.equal(docu.template, "docu_evidence");
  assert.equal(docu.evidence_photo, "/assets/documentary-film-desk.jpg");
  assert.equal(docu.film_grain, true);

  const deck = {
    title: "Luxury Podcast Essay",
    slides: [
      { template: "title_card", title: "Cold *Open*", act: 1, duration: 20, say: "Opening hook at the café table." },
      { template: "chapter_card", title: "Force 1: Fear", act: 2, duration: 15, say: "Let us look at the first force." },
      {
        template: "study_card",
        title: "Columbia Campus Walk",
        act: 2,
        duration: 28,
        say: "In one Columbia study on campus, students asked strangers to walk them to the gym and expected far more refusals than actually happened in reality across every trial.",
      },
      docu,
    ],
  };

  const { data, cutawayAdded, multiPhotoEnrichedCount } = applyLuxuryYouTuberPolish(deck);
  assert.equal(data.film_grain, true);
  assert.equal(data.luxury_sheen, true);
  assert.equal(data.chapter_bar, true);
  assert.equal(data.reading_bar, true);
  assert.ok(cutawayAdded >= 1);
  assert.ok(multiPhotoEnrichedCount >= 2);
  assert.ok(data.slides[2].cutaway_image);
  assert.ok(data.slides[2].secondary_photo);
  assert.ok(data.slides[2].photo3);

  const report = computeDeckAliveReport(data);
  assert.equal(report.filmGrainEnabled, true);
  assert.equal(report.luxurySheenEnabled, true);
  assert.equal(report.chapterBarEnabled, true);
  assert.ok(report.cutawayCount >= 1);

  const yt = generateYouTubeChapters(deck);
  assert.equal(yt.chapters.length, 2);
  assert.equal(yt.chapters[0].timestamp, "00:00");
  assert.equal(yt.chapters[0].title, "Cold Open");
  assert.equal(yt.chapters[1].timestamp, "00:20");
  assert.equal(yt.chapters[1].title, "Force 1: Fear");
  assert.match(yt.text, /^00:00 Cold Open\n00:20 Force 1: Fear$/);
});

test("YOUTUBE_CHANNEL_LOOKS, applyYouTubeChannelLook, applyHostLowerThirdsToDeck, Viral Hook, and End-Screen CTA work cleanly", () => {
  assert.equal(YOUTUBE_CHANNEL_LOOKS.length, 4);

  const hook = createViralHookSlidePreset({ lang: "en" });
  assert.equal(hook.template, "title_card");
  assert.equal(hook.lower_third, true);
  assert.equal(hook.broll_images.length, 2);

  const endCard = createEndScreenCtaSlidePreset({ lang: "en", show: "English Convey", host: "Dariush Khosrowan" });
  assert.equal(endCard.template, "podcast_end");
  assert.match(endCard.subtitle, /English Convey/);
  assert.match(endCard.subtitle, /Dariush Khosrowan/);

  const base = {
    title: "Channel Look Test",
    podcast: { show: "English Convey", host: "Dariush Khosrowan" },
    slides: [
      { template: "title_card", title: "Opening", act: 1, duration: 12 },
      { template: "study_card", title: "Data", act: 1, duration: 20 },
      { template: "chapter_card", title: "Force 1", act: 2, duration: 14 },
      endCard,
    ],
  };

  const noir = applyYouTubeChannelLook(base, "magnates-noir");
  assert.equal(noir.data.theme, "magnates-noir");
  assert.equal(noir.data.stageFrame, "cinema-letterbox");
  assert.equal(noir.data.film_grain, true);
  assert.equal(noir.lowerThirdCount, 2);
  assert.equal(noir.data.slides[0].lower_third, true);
  assert.equal(noir.data.slides[2].lower_third, true);
  assert.equal(noir.data.slides[3].lower_third, undefined);

  const cleared = applyHostLowerThirdsToDeck(noir.data, { enabled: false });
  assert.equal(cleared.enabled, false);
  assert.equal(cleared.count, 0);
  assert.equal(cleared.data.slides[0].lower_third, undefined);
});

test("createPodcastTopicSlidePreset and autoEnrichSlidesWithMultiPhotoSequences build 3-scene cycling podcast slides", () => {
  const split = createPodcastTopicSlidePreset({ lang: "en", podcastStyle: "split-frame" });
  assert.equal(split.template, "podcast_topic");
  assert.equal(split.podcast_style, "split-frame");
  assert.ok(split.points && split.points.includes("\n"));
  assert.equal(split.secondary_photo, "/assets/cafe-friends.jpg");
  assert.equal(split.photo3, "/assets/calm-coffee.jpg");
  assert.ok(split.caption2 && split.caption3);

  const quoteSlide = createPodcastTopicSlidePreset({ lang: "en", podcastStyle: "backdrop-quote" });
  assert.equal(quoteSlide.podcast_style, "backdrop-quote");
  assert.equal(quoteSlide.stat_value, "77%");
  assert.ok(quoteSlide.quote.length > 20);
  assert.equal(quoteSlide.photo3, "/assets/calm-coffee.jpg");

  const chapterSlide = createPodcastTopicSlidePreset({ lang: "en", podcastStyle: "chapter-beat" });
  assert.equal(chapterSlide.podcast_style, "chapter-beat");
  assert.equal(chapterSlide.prefix, "PART ");
  assert.equal(chapterSlide.number, "01");

  const enriched = autoEnrichSlidesWithMultiPhotoSequences({
    slides: [
      {
        template: "podcast_topic",
        title: "Social Life as Theater",
        points: "Front stage performance\nBackstage relaxation\nStepping off script",
        say: "Goffman theater stage and backstage cafe table.",
      },
    ],
  });
  assert.equal(enriched.enrichedCount, 1);
  const s0 = enriched.data.slides[0];
  assert.ok(s0.image && s0.secondary_photo && s0.photo3);
  assert.notEqual(s0.image, s0.secondary_photo);
  assert.equal(s0.image_caption, "Front stage performance");
  assert.equal(s0.caption2, "Backstage relaxation");
  assert.equal(s0.caption3, "Stepping off script");
});

test("createPodcastVideoSlidePreset and convertDeckToViralPodcastVideo convert slide decks into full-screen viral podcast video scenes", () => {
  const pv = createPodcastVideoSlidePreset({ lang: "en", videoStyle: "stat-super" });
  assert.equal(pv.template, "podcast_video");
  assert.equal(pv.video_style, "stat-super");
  assert.equal(pv.stat_value, "77%");
  assert.equal(pv.bg_blur, 0);
  assert.ok(pv.image && pv.secondary_photo && pv.photo3 && pv.photo4);

  const converted = convertDeckToViralPodcastVideo({
    title: "Viral Video Conversion",
    slides: [
      { template: "podcast_reel", title: "Opening Reel", photo1: "/assets/cafe-friends.jpg", photo2: "/assets/calm-coffee.jpg", say: "Hook scene." },
      { template: "stat_bars", title: "Prediction Gap", unit: "%", bars: [{ label: "Decliners", value: 52.1 }, { label: "Inviters", value: 24.4 }], say: "Look at the numbers." },
      { template: "split_compare", title: "Expect vs Reality", left_items: ["Anger"], right_items: ["Relief"], say: "Two sides of the room." },
      { template: "podcast_end", title: "Outro", say: "Subscribe for next episode." },
    ],
  });
  assert.equal(converted.convertedCount, 2);
  assert.equal(converted.data.slides[0].template, "podcast_reel");
  assert.equal(converted.data.slides[1].template, "podcast_video");
  assert.equal(converted.data.slides[1].video_style, "stat-super");
  assert.equal(converted.data.slides[1].stat_value, "52.1%");
  assert.equal(converted.data.slides[2].template, "podcast_video");
  assert.equal(converted.data.slides[2].video_style, "split-cinema");
  assert.equal(converted.data.slides[2].hide_captions, true);
  assert.equal(converted.data.slides[3].template, "podcast_end");
  assert.equal(converted.data.slides[3].hide_captions, true);

  const arrayPointsConv = convertDeckToViralPodcastVideo({
    title: "Minimal Points Check",
    slides: [
      {
        template: "podcast_topic",
        title: "Social Life as Theater",
        points: [
          "Front Stage: polite agreement",
          "Back Stage: honest relief",
          "Third long line that should not be concatenated into a paragraph",
        ],
        say: "Goffman theater stage.",
      },
    ],
  });
  assert.equal(arrayPointsConv.data.slides[0].subtitle, "Front Stage: polite agreement");
  assert.equal(arrayPointsConv.data.slides[0].hide_captions, true);
});




