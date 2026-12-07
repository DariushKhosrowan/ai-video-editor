import test from "node:test";
import assert from "node:assert/strict";
import yaml from "js-yaml";

import {
  VISUAL_STYLE_PRESETS,
  buildMasterPrompt,
  buildTemplateCodeSpec,
  extractYamlFromAiResponse,
  normalizeAiDeckData,
  extractDeckPhotoItems,
  groupPhotoPrompts,
  buildFullPhotoGuideMarkdown,
} from "./aiMasterPrompt.js";

test("buildMasterPrompt produces complete English and Persian master prompts with selective text and photo prompt rules", () => {
  const enPrompt = buildMasterPrompt({
    language: "en",
    visualStyle: "cartoonic",
    slideCount: 15,
    photosPerSlide: 5,
    topicOrScript: "Why social pressure bends judgment",
    hostName: "Dariush",
    showName: "English Convey",
  });

  assert.match(enPrompt, /15 slides total/i);
  assert.match(enPrompt, /5 distinct shots/i);
  assert.match(enPrompt, /shot_text_mode: selective/);
  assert.match(enPrompt, /cartoon illustration/i);
  assert.match(enPrompt, /Why social pressure bends judgment/);
  assert.match(enPrompt, /Leave `text: ""` EMPTY/);

  const faPrompt = buildMasterPrompt({
    language: "fa",
    visualStyle: "documentary",
    slideCount: 10,
    photosPerSlide: 4,
  });

  assert.match(faPrompt, /Persian \(RTL\)/);
  assert.match(faPrompt, /dir: rtl/);
  assert.match(faPrompt, /35mm editorial documentary photography/);
  assert.ok(Object.keys(VISUAL_STYLE_PRESETS).length >= 4);

  const beatPrompt = buildMasterPrompt({
    deckMode: "photo_beat",
    fontStyle: "cinema-impact",
    language: "en",
    visualStyle: "documentary",
    slideCount: 40,
    beatSeconds: 5,
    topicOrScript: "Why quiet boundaries make rooms pause",
  });
  assert.match(beatPrompt, /template: photo_beat/);
  assert.match(beatPrompt, /ZERO PRESENTATION CLUTTER/);
  assert.match(beatPrompt, /font_style: cinema-impact/);
  assert.match(beatPrompt, /~40 `photo_beat` slides/i);

  const viralPromptsOnly = buildMasterPrompt({
    deckMode: "viral_podcast",
    imageOutputMode: "prompts_only",
    fontStyle: "viral-sans",
    language: "en",
    visualStyle: "cartoonic",
    slideCount: 45,
    beatSeconds: 5,
  });
  assert.match(viralPromptsOnly, /template: viral_podcast/);
  assert.match(viralPromptsOnly, /AI IMAGE PROMPTS FROM TELEPROMPTER/);
  assert.match(viralPromptsOnly, /~45 `viral_podcast` slides/i);
  assert.doesNotMatch(viralPromptsOnly, /\n\s+search:/);

  const viralSearchOnly = buildMasterPrompt({
    deckMode: "viral_podcast",
    imageOutputMode: "search_only",
    language: "en",
    slideCount: 40,
  });
  assert.match(viralSearchOnly, /STOCK PHOTO SEARCH QUERIES FROM TELEPROMPTER/);
  assert.doesNotMatch(viralSearchOnly, /\n\s+prompt:/);

  const tplCode = buildTemplateCodeSpec({ deckMode: "viral_podcast", language: "en", fontStyle: "viral-sans" });
  assert.match(tplCode, /template: viral_podcast/);
  assert.match(tplCode, /reading_bar: false/);
});

test("extractYamlFromAiResponse strips surrounding chat prose and markdown code fences cleanly", () => {
  const messyChatGpt = `Sure! Here is your complete slide deck YAML for Khordegir Studio:

\`\`\`yaml
title: "The Quiet No"
theme: english-convey
slides:
  - template: podcast_reel
    title: '"I''m Good, Thanks."'
    shot_text_mode: selective
    say: "Four friends sit at a café table."
    shots:
      - photo: s01-cafe.jpg
        text: '"I''m good, *thanks.*"'
        prompt: "Four friends at a café table, warm documentary light"
        search: "friends cafe table coffee"
      - photo: s01-pause.jpg
        text: ""
        prompt: "Quiet ceramic coffee cup on wooden table"
        search: "coffee cup wooden table"
\`\`\`

Let me know if you want me to adjust any slide!`;

  const extracted = extractYamlFromAiResponse(messyChatGpt);
  const parsed = yaml.load(extracted);
  assert.equal(parsed.title, "The Quiet No");
  assert.equal(parsed.slides.length, 1);
  assert.equal(parsed.slides[0].shots.length, 2);

  const normalized = normalizeAiDeckData(parsed);
  const s0 = normalized.slides[0];
  assert.equal(s0.photo1, "s01-cafe.jpg");
  assert.equal(s0.photo2, "s01-pause.jpg");
  assert.equal(s0.shot_text1, '"I\'m good, *thanks.*"');
  assert.equal(s0.shot_text2, "");
  assert.equal(s0.prompt1, "Four friends at a café table, warm documentary light");
  assert.equal(s0.search2, "coffee cup wooden table");
});

test("extractDeckPhotoItems and groupPhotoPrompts group cleanly by batch and by slide and track existing files", () => {
  const deck = {
    title: "Quiet No Episode",
    slides: [
      {
        template: "podcast_reel",
        title: "Café Scene",
        say: "Picture four friends at a café table.",
        shots: [
          { photo: "cafe-friends.jpg", text: '"I\'m good, thanks."', prompt: "Four friends café", search: "friends cafe" },
          { photo: "s01-phone.jpg", text: "", prompt: "Phone on café table", search: "phone cafe table" },
          { photo: "s01-window.jpg", text: "Five seconds of silence", prompt: "Rainy café window", search: "rainy cafe window" },
        ],
      },
      {
        template: "podcast_video",
        title: "Asch 36.8%",
        say: "Solomon Asch tested line matching in 1955.",
        shots: [
          { photo: "asch-line-cards.jpg", text: "36.8% went along", prompt: "1950s psychology line cards", search: "vintage psychology experiment" },
          { photo: "s02-group.jpg", text: "", prompt: "Small group around table", search: "group discussion table" },
        ],
      },
    ],
  };

  const items = extractDeckPhotoItems(deck, ["cafe-friends.jpg", "asch-line-cards.jpg"]);
  assert.equal(items.length, 5);
  assert.equal(items[0].hasFile, true);
  assert.equal(items[1].hasFile, false);
  assert.equal(items[3].hasFile, true);
  assert.equal(items[1].text, "");

  const byBatch = groupPhotoPrompts(items, { mode: "batch", batchSize: 2 });
  assert.equal(byBatch.length, 3);
  assert.equal(byBatch[0].items.length, 2);
  assert.equal(byBatch[0].readyCount, 1);
  assert.equal(byBatch[2].items.length, 1);
  assert.match(byBatch[0].aiBatchPrompt, /Four friends café/);
  assert.match(byBatch[0].searchBatchText, /friends cafe/);

  const bySlide = groupPhotoPrompts(items, { mode: "slide" });
  assert.equal(bySlide.length, 2);
  assert.equal(bySlide[0].totalCount, 3);
  assert.equal(bySlide[1].totalCount, 2);

  const guide = buildFullPhotoGuideMarkdown(deck.title, bySlide);
  assert.match(guide, /# Step-by-Step Photo Production Guide/);
  assert.match(guide, /Slide 1: Café Scene/);
  assert.match(guide, /clean breathing photo — no text/);
});
