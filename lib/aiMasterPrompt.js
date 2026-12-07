"use strict";

/**
 * Pure deterministic engine for:
 * 1. Generating a comprehensive Master Prompt that instructs external AI models
 *    (ChatGPT / Gemini / Claude) to output a complete, ready-to-import Khordegir Studio
 *    YAML deck (teleprompter `say`, selective per-photo short texts, image generation prompts,
 *    and stock photo search queries).
 * 2. Extracting and cleaning YAML from raw AI responses (stripping markdown fences/chatter)
 *    and normalizing structured `shots` arrays into full slide specs while preserving
 *    selective per-photo text (`shot_textN`) and photo prompts/searches.
 * 3. Grouping all required photo prompts and stock search queries step-by-step (by slide
 *    or by fixed batch size) so creators can generate or source images systematically.
 */

export const VISUAL_STYLE_PRESETS = {
  documentary: {
    id: "documentary",
    label: "Editorial Documentary Photography",
    labelFa: "عکاسی مستند ادیتوریال (واقع‌گرایانه)",
    promptDirective:
      "35mm editorial documentary photography, natural ambient lighting, authentic candid human expressions, shallow depth of field, subtle film grain, 16:9 widescreen composition, zero text or watermarks inside the image.",
  },
  cartoonic: {
    id: "cartoonic",
    label: "Warm Cartoonic Podcast Illustration",
    labelFa: "تصویرسازی کارتونی گرم پادکستی",
    promptDirective:
      "Warm modern editorial cartoon illustration for a YouTube video essay, expressive stylized characters, clean ink outlines, soft painterly lighting, cohesive muted amber and charcoal palette, 16:9 widescreen composition, zero text or speech bubbles inside the image.",
  },
  cinematic: {
    id: "cinematic",
    label: "Cinematic Film Stills",
    labelFa: "فریم‌های سینمایی (نورپردازی دراماتیک)",
    promptDirective:
      "Cinematic 35mm anamorphic film still, atmospheric moody lighting, shallow depth of field, rich shadow detail, natural skin tones, 16:9 widescreen frame, zero text or subtitles inside the image.",
  },
  minimal_editorial: {
    id: "minimal_editorial",
    label: "Minimalist Journalism & Objects",
    labelFa: "ژورنالیسم مینیمال و اشیای نمادین",
    promptDirective:
      "Clean minimalist editorial still-life and environmental photography, calm negative space, soft window light, magazine cover quality, 16:9 widescreen frame, zero text inside the image.",
  },
};

function clampInt(value, min, max, fallback) {
  const n = Math.round(Number(value));
  if (!Number.isFinite(n)) return fallback;
  return Math.max(min, Math.min(max, n));
}

function slugifyFilename(raw, fallbackName) {
  const base = String(raw || "")
    .trim()
    .replace(/^.*\//, "")
    .replace(/\.[a-z0-9]+$/i, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 48);
  const safe = base || fallbackName || "shot";
  return `${safe}.jpg`;
}

/**
 * Returns the clean standalone YAML template code spec that users can paste or hand to an AI.
 */
export function buildTemplateCodeSpec(options = {}) {
  const language = String(options.language || "en").toLowerCase() === "fa" ? "fa" : "en";
  const rawMode = String(options.deckMode || "viral_podcast").trim().toLowerCase();
  const tplName = rawMode === "photo_beat" ? "photo_beat" : "viral_podcast";
  const fontStyle = String(options.fontStyle || "viral-sans").trim().toLowerCase() || "viral-sans";
  const hostName = String(options.hostName || "Host").trim() || "Host";
  const showName = String(options.showName || "Podcast Show").trim() || "Podcast Show";
  const isFa = language === "fa";

  return [
    `# Khordegir Studio Viral YouTube Template (${tplName})`,
    `# Each slide = 1 full-bleed photo (~5s teleprompter beat) with smooth motion & optional 2-5 word punch text`,
    `title: "${isFa ? "عنوان اپیزود شما" : "Your Episode Title"}"`,
    `theme: ${isFa ? "editorial_gold" : "english-convey"}`,
    `dir: ${isFa ? "rtl" : "ltr"}`,
    `preset: kinetic-hero`,
    `transition: soft-fade`,
    `bg_blur: 0`,
    `hide_captions: true`,
    `reading_bar: false`,
    `chapter_bar: false`,
    `film_grain: false`,
    `luxury_sheen: false`,
    `podcast:`,
    `  show: "${showName}"`,
    `  host: "${hostName}"`,
    `slides:`,
    `  - template: ${tplName}`,
    `    layout: SCAM`,
    `    duration: 5`,
    `    motion: zoom-in`,
    `    font_style: ${fontStyle}`,
    `    text: "${isFa ? "نقل‌قول *کوتاه*" : 'The *Quiet* Pause'}"`,
    `    photo: b01-scene.jpg`,
    `    prompt: "Vivid 35mm documentary scene illustrating this exact 5-second spoken teleprompter line, zero text"`,
    `    search: "candid friends cafe conversation"`,
    `    say: "${isFa ? "اینجا دقیقاً ۵ ثانیه از متن تله‌پرامپتر این تصویر قرار می‌گیرد." : "Place one crisp 5-second teleprompter sentence matching this photo right here."}"`,
    `  - template: ${tplName}`,
    `    layout: SCAM`,
    `    duration: 5`,
    `    motion: pan-right`,
    `    font_style: ${fontStyle}`,
    `    text: ""`,
    `    photo: b02-reaction.jpg`,
    `    prompt: "Close-up reaction matching the next teleprompter line, natural window light, zero text"`,
    `    search: "quiet person looking away coffee cup"`,
    `    say: "${isFa ? "و بلافاصله با تصویر بعدی و جمله بعدی ادامه بدهید." : "Then the host advances to the next photo beat while reading the teleprompter."}"`,
  ].join("\n");
}

/**
 * Generates the Master Prompt the user copies from the studio and pastes into ChatGPT / Gemini / Claude.
 */
export function buildMasterPrompt(options = {}) {
  const language = String(options.language || "en").toLowerCase() === "fa" ? "fa" : "en";
  const rawMode = String(options.deckMode || "multi_shot").trim().toLowerCase();
  const isSingleBeat = rawMode === "photo_beat" || rawMode === "viral_podcast";
  const beatTemplateName = rawMode === "viral_podcast" ? "viral_podcast" : "photo_beat";
  const imageOutputMode = ["both", "prompts_only", "search_only"].includes(String(options.imageOutputMode || "").toLowerCase())
    ? String(options.imageOutputMode).toLowerCase()
    : "both";
  const styleKey = VISUAL_STYLE_PRESETS[options.visualStyle] ? options.visualStyle : "documentary";
  const style = VISUAL_STYLE_PRESETS[styleKey];
  const fontStyle = ["viral-sans", "cinema-impact", "editorial-essay", "documentary-clean"].includes(String(options.fontStyle || "").toLowerCase())
    ? String(options.fontStyle).toLowerCase()
    : "viral-sans";
  const beatSeconds = clampInt(options.beatSeconds, 3, 10, 5);
  const slideCount = isSingleBeat
    ? clampInt(options.slideCount, 8, 180, 40)
    : clampInt(options.slideCount, 5, 35, 12);
  const photosPerSlide = clampInt(options.photosPerSlide, 3, 6, 4);
  const topicOrScript = String(options.topicOrScript || "").trim();
  const hostName = String(options.hostName || "Host").trim() || "Host";
  const showName = String(options.showName || "Podcast Show").trim() || "Podcast Show";

  const isFa = language === "fa";
  const dir = isFa ? "rtl" : "ltr";
  const theme = isFa ? "editorial_gold" : "english-convey";

  const topicSection = topicOrScript
    ? `EPISODE TOPIC / RAW SCRIPT PROVIDED BY CREATOR:\n"""\n${topicOrScript}\n"""`
    : `EPISODE TOPIC / RAW SCRIPT:\n[PASTE YOUR VIDEO TOPIC, OUTLINE, OR FULL SCRIPT HERE]`;

  if (isSingleBeat) {
    const includePrompt = imageOutputMode !== "search_only";
    const includeSearch = imageOutputMode !== "prompts_only";
    const imageModeRule = imageOutputMode === "prompts_only"
      ? `7. AI IMAGE PROMPTS FROM TELEPROMPTER (MANDATORY ON EVERY SLIDE):
   - Every single \`${beatTemplateName}\` slide MUST include a unique lowercase filename \`photo: b01-...\`.
   - Every slide MUST include a detailed standalone AI image generation \`prompt:\` directly depicting THAT slide's \`say:\` teleprompter sentence, written in this visual style: "${style.promptDirective}".
   - Output ALL ${slideCount} image prompts inside the slides cleanly so the user can generate every photo step-by-step in AI Studio.`
      : imageOutputMode === "search_only"
        ? `7. STOCK PHOTO SEARCH QUERIES FROM TELEPROMPTER (MANDATORY ON EVERY SLIDE):
   - Every single \`${beatTemplateName}\` slide MUST include a unique lowercase filename \`photo: b01-...\`.
   - Every slide MUST include 3–5 concrete stock photo \`search:\` keywords directly matching THAT slide's \`say:\` teleprompter sentence so the creator can quickly find real photos on Pexels / Unsplash.`
        : `7. TELEPROMPTER-DRIVEN PHOTO PROMPTS & STOCK SEARCHES:
   - Every single \`${beatTemplateName}\` slide MUST include a unique lowercase filename \`photo: b01-...\`, a complete standalone AI image \`prompt:\` tailored to THAT exact \`say:\` line in this style: "${style.promptDirective}", AND 3–5 concrete stock \`search:\` keywords so the user can either generate with AI or find real photos.`;

    const beatFieldLines = (promptText, searchText) => [
      includePrompt ? `    prompt: "${promptText}, ${style.promptDirective}"` : null,
      includeSearch ? `    search: "${searchText}"` : null,
    ].filter(Boolean).join("\n");

    const beatExamples = isFa
      ? `  - template: ${beatTemplateName}
    layout: SCAM
    duration: 5
    motion: zoom-in
    font_style: ${fontStyle}
    text: "«مرسی، *من راحتم.*»"
    photo: b01-cafe-friends.jpg
${beatFieldLines("Four friends around a warm sunlit café table laughing over coffee, one holding a phone to film", "friends coffee shop table laughing phone")}
    say: "چهار دوست دور یک میز کافه نشسته‌اند و یکی گوشی را برای فیلم گرفتن بالا می‌آورد."
  - template: ${beatTemplateName}
    layout: SCAM
    duration: 5
    motion: pan-right
    font_style: ${fontStyle}
    text: ""
    photo: b02-phone-pause.jpg
${beatFieldLines("Close-up of a smartphone resting over a wooden café table next to coffee cups, quiet atmospheric pause", "smartphone coffee cup wooden table")}
    say: "سه نفر لبخند می‌زنند، اما نفر چهارم با آرامش می‌گوید: مرسی، من راحتم."
  - template: ${beatTemplateName}
    layout: SCAM
    duration: 5
    motion: zoom-out
    font_style: ${fontStyle}
    text: ""
    photo: b03-quiet-silence.jpg
${beatFieldLines("Person glancing quietly out a rainy café window holding a ceramic mug, moody ambient light", "person looking out rainy cafe window")}
    say: "برای چند ثانیه سکوت عجیبی بین همه حاکم می‌شود و گفتگو متوقف می‌شود."
  - template: ${beatTemplateName}
    layout: SCAM
    duration: 5
    motion: pan-left
    font_style: ${fontStyle}
    stat_value: "77%"
    stat_label: "Accepted unwanted invites"
    text: "ترس از *نه گفتن*"
    photo: b04-social-pressure.jpg
${beatFieldLines("Thoughtful young adult hesitating near a bright campus walkway with soft natural bokeh", "thoughtful person campus walkway portrait")}
    say: "پژوهش‌ها نشان می‌دهد ۷۷ درصد آدم‌ها فقط برای فرار از این سکوت، دعوت ناخواسته را قبول می‌کنند."`
      : `  - template: ${beatTemplateName}
    layout: SCAM
    duration: 5
    motion: zoom-in
    font_style: ${fontStyle}
    text: '"I''m Good, *Thanks.*"'
    photo: b01-cafe-friends.jpg
${beatFieldLines("Four friends gathered around a warm sunlit café table laughing over coffee and pastries, one lifting a smartphone to film", "friends cafe table laughing smartphone")}
    say: "Picture four friends at a café table as someone lifts a phone to film."
  - template: ${beatTemplateName}
    layout: SCAM
    duration: 5
    motion: pan-right
    font_style: ${fontStyle}
    text: ""
    photo: b02-phone-pause.jpg
${beatFieldLines("Close-up of a smartphone resting on a wooden café table beside coffee cups, candid silence", "smartphone coffee table closeup")}
    say: "Three lean into the shot, while the fourth smiles and quietly says, I'm good, thanks."
  - template: ${beatTemplateName}
    layout: SCAM
    duration: 5
    motion: zoom-out
    font_style: ${fontStyle}
    text: ""
    photo: b03-quiet-window.jpg
${beatFieldLines("Person glancing quietly out a rainy café window holding a mug while conversation pauses behind", "quiet person rainy cafe window coffee")}
    say: "No explanation, no anger — yet for two seconds the entire table freezes."
  - template: ${beatTemplateName}
    layout: SCAM
    duration: 5
    motion: pan-left
    font_style: ${fontStyle}
    stat_value: "77%"
    stat_label: "Accepted unwanted invites"
    text: "The *Quiet* Friction"
    photo: b04-campus-walkway.jpg
${beatFieldLines("Thoughtful person pausing alone on a sunlit city sidewalk in soft natural light", "thoughtful person city sidewalk portrait")}
    say: "In one survey, seventy-seven percent accepted an unwanted invite just to avoid this moment."`;

    return `You are an elite YouTube documentary video-essay director and storyboard producer creating a fast-paced **1-Photo-Per-Slide Viral YouTube Beat Deck** (\`${beatTemplateName}\`) for Khordegir Studio.

${topicSection}

YOUR JOB:
Divide the entire episode teleprompter script into ~${beatSeconds}-second speaking beats (~10 to 15 spoken words per slide) and output ONE complete, valid YAML deck (~${slideCount} \`${beatTemplateName}\` slides total, plus 1 final \`podcast_end\` slide) so every photo corresponds directly to its own teleprompter beat and advances seamlessly every ~${beatSeconds} seconds.

CRITICAL OUTPUT RULES:
1. Output ONLY ONE fenced \`\`\`yaml code block — no intro text, no commentary, no explanations before or after the YAML block.
2. Language for teleprompter narration (\`say\`) and selective on-screen punch text (\`text\`): ${isFa ? "Natural, conversational Persian (RTL)" : "Natural, conversational English (LTR)"}.
3. Language for ALL image generation \`prompt\` and stock \`search\` fields: ALWAYS concise, vivid English.
4. ZERO PRESENTATION CLUTTER (MANDATORY):
   - Use ONLY \`template: ${beatTemplateName}\` for every story beat (and \`podcast_end\` for the very last slide).
   - NEVER include presentation slide chrome: NO \`eyebrow\`, NO \`subtitle\`, NO bullet lists, NO reading bars, NO chapter bars, NO dashed progress indicators.
   - Exactly ONE unique \`photo:\` per slide — never repeat the same photo on adjacent slides.
5. VIRAL YOUTUBER TEXT DISCIPLINE (60–70% PURE CLEAN PHOTOS):
   - Leave \`text: ""\` EMPTY on 60–70% of slides so pure full-bleed animated photography breathes cleanly with zero scrim or text.
   - On ONLY 30–40% of key hook/turning-point/stat slides, put an ultra-short, punchy viral YouTuber phrase in \`text\` (2 to 5 words MAX; wrap 1 focal word in \`*word*\` for gold emphasis). Never copy full teleprompter sentences into \`text\`.
   - Use \`font_style: ${fontStyle}\` (viral YouTuber display typography).
   - On data beats only, optionally include \`stat_value\` (e.g. \`"77%"\`) + short \`stat_label\`.
6. SMOOTH CINEMA MOTION & ~${beatSeconds}s TELEPROMPTER PACING:
   - Alternate \`motion:\` smoothly across slides (\`zoom-in\`, \`pan-right\`, \`zoom-out\`, \`pan-left\`, \`drift-up\`) so every beat has gentle continuous movement without jarring jumps.
   - Divide the spoken script naturally across \`say:\` fields (~10–15 words each, \`duration: ${beatSeconds}\`, 3.5–7s range).
${imageModeRule}
8. YAML SAFETY:
   - Always wrap strings containing \`:\`, \`"\`, \`'\`, or \`*\` in proper YAML quotes so the parser never fails.

EXACT YAML TEMPLATE CODE TO FOLLOW:
\`\`\`yaml
title: "${isFa ? "عنوان اپیزود شما" : "Your Episode Title"}"
theme: ${theme}
dir: ${dir}
preset: kinetic-hero
transition: soft-fade
bg_blur: 0
hide_captions: true
reading_bar: false
chapter_bar: false
film_grain: false
luxury_sheen: false
podcast:
  show: "${showName}"
  host: "${hostName}"
slides:
${beatExamples}
\`\`\`

Now generate the complete ~${slideCount}-slide \`${beatTemplateName}\` YAML deck for the episode topic/script above.`;
  }

  const exampleSlide = isFa
    ? `  - template: podcast_reel
    eyebrow: "۰۱ · پنج ثانیه سکوت"
    title: "نه گفتن آرام"
    shot_text_mode: selective
    layout: SCAM
    duration: 18
    bg_blur: 0
    hide_captions: true
    say: >-
      چهار دوست دور یک میز کافه نشسته‌اند. یکی گوشی را بالا می‌آورد تا فیلم بگیرد. نفر چهارم آرام لبخند می‌زند و می‌گوید: مرسی، من راحتم. برای چند ثانیه فضا کاملاً متوقف می‌شود.
    shots:
      - photo: s01-cafe-friends.jpg
        text: "«مرسی، من راحتم.»"
        subtext: "یک نه آرام، بدون عذرخواهی"
        prompt: "Four friends around a warm café table laughing over coffee, one lifting a phone to film, ${style.promptDirective}"
        search: "friends coffee shop table laughing phone"
      - photo: s01-phone-table.jpg
        text: ""
        prompt: "Close-up of a smartphone resting on a wooden café table next to espresso cups, quiet atmospheric pause, ${style.promptDirective}"
        search: "smartphone coffee cup wooden table"
      - photo: s01-calm-refusal.jpg
        text: "بدون عذرخواهی. بدون خشم."
        prompt: "Calm person smiling gently at a café table while maintaining a relaxed personal boundary, ${style.promptDirective}"
        search: "calm smiling person cafe portrait"
      - photo: s01-rainy-window.jpg
        text: ""
        prompt: "Quiet reflection by a rainy café window holding a warm ceramic mug, moody ambient light, ${style.promptDirective}"
        search: "person looking out rainy cafe window coffee"`
    : `  - template: podcast_reel
    eyebrow: "01 · FIVE SECONDS OF TENSION"
    title: '"I''m Good, *Thanks.*"'
    shot_text_mode: selective
    layout: SCAM
    duration: 18
    bg_blur: 0
    hide_captions: true
    say: >-
      Picture four friends at a café table. Someone lifts a phone to film the table for social media. Three friends lean into the shot. The fourth smiles and quietly says, "I'm good, thanks." No explanation. No apology. Just that calm refusal.
    shots:
      - photo: s01-cafe-friends.jpg
        text: '"I''m good, *thanks.*"'
        subtext: "3 friends filming · 1 quiet refusal"
        prompt: "Four friends gathered around a warm sunlit café table laughing over coffee and pastries, one lifting a smartphone to film, ${style.promptDirective}"
        search: "friends cafe table laughing smartphone"
      - photo: s01-phone-table.jpg
        text: ""
        prompt: "Close-up of a smartphone held over a wooden café table beside coffee cups, candid pause, ${style.promptDirective}"
        search: "smartphone coffee table closeup"
      - photo: s01-calm-boundary.jpg
        text: "No apology. No anger."
        prompt: "One calm friend smiling softly across a warm café table, composed and unbothered expression, ${style.promptDirective}"
        search: "calm person smiling coffee shop"
      - photo: s01-window-pause.jpg
        text: ""
        prompt: "Person glancing quietly out a rainy café window holding a mug while conversation pauses in the background, ${style.promptDirective}"
        search: "quiet person rainy cafe window coffee"`;

  return `You are an elite YouTube video-essay director, scriptwriter, and visual storyboard producer building a complete production deck for Khordegir Studio.

${topicSection}

YOUR JOB:
Generate ONE complete, valid YAML deck covering the entire episode (${slideCount} slides total, including a closing \`podcast_end\` slide).

CRITICAL OUTPUT RULES:
1. Output ONLY ONE fenced \`\`\`yaml code block — no intro text, no commentary, no explanations before or after the YAML block.
2. Language for all teleprompter narration (\`say\`) and on-screen texts (\`title\`, \`eyebrow\`, \`text\`, \`subtext\`): ${isFa ? "Natural, conversational Persian (RTL)" : "Natural, conversational English (LTR)"}.
3. Language for ALL image generation \`prompt\` and stock \`search\` fields: ALWAYS concise, vivid English (best results for AI image models and stock photo sites).
4. SELECTIVE PER-PHOTO TEXT RULE (VERY IMPORTANT — DO NOT PUT CONSTANT TEXT ON EVERY PHOTO):
   - Set \`shot_text_mode: selective\` on every photo slide.
   - Each slide MUST contain ${photosPerSlide} distinct shots inside \`shots:\` (so visuals stay fresh and never repeat).
   - Put a SHORT, punchy on-screen \`text\` (2 to 6 words max — use \`*word*\` to highlight 1 key word in gold) on ONLY 2 shots out of ${photosPerSlide} (about 40–55% of shots).
   - Leave \`text: ""\` EMPTY on the remaining shots so those photos breathe cleanly with ZERO text covering the scene!
   - Never copy full teleprompter sentences into \`text\`. Keep \`text\` ultra-short like a documentary title beat.
5. TELEPROMPTER RULE:
   - Every slide MUST have a rich, spoken \`say:\` field that flows seamlessly from slide to slide when read aloud on a teleprompter.
   - Match \`duration\` to roughly \`words_in_say / 2.2\` seconds (minimum 12s).
6. PHOTO PROMPTS & SEARCH QUERIES RULE:
   - Every single shot in \`shots:\` MUST include:
     - \`photo\`: unique lowercase filename like \`s01-cafe-friends.jpg\` (prefixed by slide number \`s01-\`, \`s02-\`, etc. so every filename is globally unique).
     - \`prompt\`: a complete, standalone image-generation prompt in this unified visual style:
       "${style.promptDirective}"
     - \`search\`: 3 to 5 clean stock-photo search keywords (e.g. for Pexels / Unsplash / Pixabay) in case the creator prefers real stock photos.
7. TEMPLATES TO USE:
   - Use \`podcast_reel\` for opening hook, key story transitions, and emotional turning points (about 1 in 4 slides).
   - Use \`podcast_video\` for main essay beats, comparisons, and research statistics (include optional \`stat_value\` like \`"36.8%"\` and \`stat_label\` on data slides — the stat displays on Shot 1 and clears on breathing shots).
   - Use \`podcast_end\` for the final slide (with \`eyebrow\`, \`title\`, \`subtitle\`, \`next_title\`, \`next_sub\`, \`cta\`, \`say\`, and optional background \`shots\`).
8. YAML SAFETY:
   - Always wrap strings containing \`:\`, \`"\`, \`'\`, or \`*\` in proper YAML quotes so the parser never fails.

EXACT YAML STRUCTURE TO FOLLOW:
\`\`\`yaml
title: "${isFa ? "عنوان اپیزود شما" : "Your Episode Title"}"
theme: ${theme}
dir: ${dir}
preset: kinetic-hero
motionPersonality: cinema-podcast
motionPace: slow-step
transition: soft-fade
bg_blur: 0
hide_captions: true
shot_text_mode: selective
podcast:
  show: "${showName}"
  host: "${hostName}"
slides:
${exampleSlide}
\`\`\`

Now generate the complete ${slideCount}-slide YAML deck for the episode topic/script above.`;
}

/**
 * Extracts raw YAML text from an AI model response (strips ```yaml fences or surrounding prose).
 */
export function extractYamlFromAiResponse(rawInput) {
  const raw = String(rawInput || "").trim();
  if (!raw) return "";

  // Prefer explicit ```yaml or ```yml fenced block
  const yamlFence = raw.match(/```(?:ya?ml)\s*\n([\s\S]*?)```/i);
  if (yamlFence && yamlFence[1] && yamlFence[1].trim()) {
    return yamlFence[1].trim();
  }

  // Fallback to any generic ``` fenced block that contains `slides:`
  const anyFence = raw.match(/```\s*\n([\s\S]*?)```/);
  if (anyFence && anyFence[1] && /\bslides\s*:/i.test(anyFence[1])) {
    return anyFence[1].trim();
  }

  // If no fences, trim leading prose before `title:` or `slides:`
  const lines = raw.split(/\r?\n/);
  const startIdx = lines.findIndex((line) => /^(title|theme|slides|podcast|shot_text_mode)\s*:/i.test(line.trim()));
  if (startIdx > 0) {
    return lines.slice(startIdx).join("\n").trim();
  }

  return raw;
}

/**
 * Normalizes a single slide object so structured `shots:` arrays populate BOTH:
 * - structured `shots` (preserving `photo`, `text`, `subtext`, `prompt`, `search`)
 * - flat studio fields (`photo1..photo6`, `image`, `secondary_photo`, `shot_text1..shot_text6`, `caption1..caption6`)
 * so every template (`podcast_video`, `podcast_reel`, sidebar thumbnails, inspector) works seamlessly.
 */
export function normalizeSlideShots(slide, slideIndex = 0) {
  if (!slide || typeof slide !== "object") return slide;
  const out = { ...slide };
  const sPrefix = `s${String(slideIndex + 1).padStart(2, "0")}`;

  if (Array.isArray(out.shots) && out.shots.length > 0) {
    const normalizedShots = out.shots.slice(0, 6).map((sh, idx) => {
      const obj = typeof sh === "string" ? { photo: sh } : (sh && typeof sh === "object" ? sh : {});
      const photoRaw = String(obj.photo || obj.image || obj.src || "").trim();
      const photo = photoRaw
        ? (photoRaw.startsWith("/") || photoRaw.startsWith("http") ? photoRaw : slugifyFilename(photoRaw, `${sPrefix}-shot-${idx + 1}`))
        : `${sPrefix}-shot-${idx + 1}.jpg`;
      const text = String(obj.text ?? obj.overlay ?? obj.headline ?? "").trim();
      const subtext = String(obj.subtext ?? obj.subtitle ?? obj.detail ?? "").trim();
      const prompt = String(obj.prompt ?? obj.image_prompt ?? obj.ai_prompt ?? "").trim();
      const search = String(obj.search ?? obj.search_query ?? obj.keywords ?? "").trim();
      const caption = String(obj.caption ?? "").trim();
      return {
        photo,
        text,
        ...(subtext ? { subtext } : {}),
        ...(prompt ? { prompt } : {}),
        ...(search ? { search } : {}),
        ...(caption ? { caption } : {}),
      };
    });

    out.shots = normalizedShots;
    if (!out.shot_text_mode) out.shot_text_mode = "selective";
    out.bg_blur = out.bg_blur ?? 0;
    if (out.hide_captions === undefined) out.hide_captions = true;

    const tpl = String(out.template || "podcast_video").toLowerCase();
    normalizedShots.forEach((sh, i) => {
      const slot = i + 1;
      if (tpl === "podcast_reel") {
        out[`photo${slot}`] = sh.photo;
      } else {
        if (slot === 1) out.image = sh.photo;
        else if (slot === 2) out.secondary_photo = sh.photo;
        else out[`photo${slot}`] = sh.photo;
      }
      out[`shot_text${slot}`] = sh.text;
      if (sh.subtext) out[`shot_subtext${slot}`] = sh.subtext;
      if (sh.caption) out[`caption${slot}`] = sh.caption;
      if (sh.prompt) out[`prompt${slot}`] = sh.prompt;
      if (sh.search) out[`search${slot}`] = sh.search;
    });

    if (tpl !== "podcast_reel" && tpl !== "photo_beat" && tpl !== "viral_podcast") {
      out.broll_images = normalizedShots.map((sh) => sh.photo);
    }
  } else if (["photo_beat", "viral_podcast"].includes(String(out.template || "").toLowerCase())) {
    const rawPhoto = String(out.photo || out.image || out.photo1 || "").trim();
    const photo = rawPhoto
      ? (rawPhoto.startsWith("/") || rawPhoto.startsWith("http") ? rawPhoto : slugifyFilename(rawPhoto, `${sPrefix}-beat`))
      : `${sPrefix}-beat.jpg`;
    out.photo = photo;
    if (out.text == null) out.text = "";
    else out.text = String(out.text).trim();
    if (!out.motion) out.motion = "zoom-in";
    if (!out.font_style) out.font_style = "viral-sans";
    out.bg_blur = 0;
    out.hide_captions = true;
    delete out.eyebrow;
    delete out.subtitle;
    delete out.reading_bar;
    delete out.chapter_bar;
  }

  return out;
}

/**
 * Normalizes a full parsed deck object (mutating a cloned copy safely).
 */
export function normalizeAiDeckData(deck) {
  if (!deck || typeof deck !== "object") return deck;
  const out = { ...deck };
  if (Array.isArray(out.slides)) {
    out.slides = out.slides.map((s, idx) => normalizeSlideShots(s, idx));
  }
  return out;
}

/**
 * Extracts a flat list of all photo items (with prompt, search query, selective text, and existing-file status)
 * across all slides of a project deck.
 */
export function extractDeckPhotoItems(deck, existingFiles = []) {
  const slides = Array.isArray(deck && deck.slides) ? deck.slides : [];
  const existingSet = new Set(
    (existingFiles || []).map((f) => String(f || "").trim().toLowerCase())
  );
  const styleFallback = VISUAL_STYLE_PRESETS.documentary.promptDirective;
  const items = [];
  let globalIdx = 0;

  slides.forEach((slide, sIdx) => {
    if (!slide || typeof slide !== "object") return;
    const slideTitle = String(slide.title || slide.eyebrow || `Slide ${sIdx + 1}`)
      .replace(/[*~=]/g, "")
      .trim();
    const slideSay = String(slide.say || "").trim();

    let rawShots = [];
    if (Array.isArray(slide.shots) && slide.shots.length > 0) {
      rawShots = slide.shots.map((sh, i) => ({
        slot: i + 1,
        photo: String(sh.photo || sh.image || sh.src || "").trim(),
        text: String(sh.text ?? slide[`shot_text${i + 1}`] ?? "").trim(),
        subtext: String(sh.subtext ?? slide[`shot_subtext${i + 1}`] ?? "").trim(),
        prompt: String(sh.prompt ?? sh.image_prompt ?? slide[`prompt${i + 1}`] ?? "").trim(),
        search: String(sh.search ?? sh.search_query ?? slide[`search${i + 1}`] ?? "").trim(),
        caption: String(sh.caption ?? slide[`caption${i + 1}`] ?? "").trim(),
      }));
    } else if (["photo_beat", "viral_podcast"].includes(String(slide.template || "").toLowerCase()) || slide.photo) {
      const photo = String(slide.photo || slide.image || slide.photo1 || "").trim();
      const prompt = String(slide.prompt || slide.prompt1 || "").trim();
      const search = String(slide.search || slide.search1 || "").trim();
      const text = String(slide.text ?? slide.shot_text1 ?? "").trim();
      const subtext = String(slide.subtext ?? "").trim();
      const caption = String(slide.caption || "").trim();
      if (photo || prompt || search) {
        rawShots.push({ slot: 1, photo, text, subtext, prompt, search, caption });
      }
    } else {
      for (let slot = 1; slot <= 6; slot += 1) {
        const photo = slot === 1
          ? String(slide.photo1 || slide.image || "").trim()
          : slot === 2
            ? String(slide.photo2 || slide.secondary_photo || "").trim()
            : String(slide[`photo${slot}`] || "").trim();
        const prompt = String(slide[`prompt${slot}`] || "").trim();
        const search = String(slide[`search${slot}`] || "").trim();
        const text = String(slide[`shot_text${slot}`] || "").trim();
        const subtext = String(slide[`shot_subtext${slot}`] || "").trim();
        const caption = String(
          slot === 1 ? (slide.caption1 || slide.image_caption || "") : (slide[`caption${slot}`] || "")
        ).trim();
        if (photo || prompt || search) {
          rawShots.push({ slot, photo, text, subtext, prompt, search, caption });
        }
      }
    }

    rawShots.forEach((sh) => {
      globalIdx += 1;
      const cleanFile = sh.photo.replace(/^.*\//, "");
      const hasFile = Boolean(
        cleanFile && (existingSet.has(cleanFile.toLowerCase()) || sh.photo.startsWith("/assets/"))
      );
      const concept = sh.caption || sh.text.replace(/[*~=]/g, "") || slideSay || slideTitle;
      const derivedPrompt = sh.prompt || (
        `${concept} — visual scene illustrating: "${slideSay || slideTitle}". ${styleFallback}`
      );
      const derivedSearch = sh.search || deriveSearchKeywords(concept, slideTitle, cleanFile);

      items.push({
        globalIndex: globalIdx,
        slideIndex: sIdx,
        slideNumber: sIdx + 1,
        slideTitle,
        slideSaySnippet: slideSay.slice(0, 140),
        slot: sh.slot,
        photo: sh.photo || `s${String(sIdx + 1).padStart(2, "0")}-shot-${sh.slot}.jpg`,
        filename: cleanFile || `s${String(sIdx + 1).padStart(2, "0")}-shot-${sh.slot}.jpg`,
        text: sh.text,
        subtext: sh.subtext,
        prompt: derivedPrompt,
        search: derivedSearch,
        hasFile,
        hasExplicitPrompt: Boolean(sh.prompt),
      });
    });
  });

  return items;
}

function deriveSearchKeywords(concept, slideTitle, filename) {
  const stop = new Set([
    "the", "and", "for", "with", "that", "this", "from", "into", "over", "your", "when",
    "just", "only", "what", "about", "they", "them", "their", "have", "been", "more",
    "than", "very", "also", "still", "quiet", "quietly", "saying", "slide", "shot", "jpg", "png",
  ]);
  const raw = `${concept || ""} ${String(filename || "").replace(/[-_.]/g, " ")} ${slideTitle || ""}`
    .toLowerCase()
    .replace(/[^a-z0-9\s]/g, " ");
  const words = [];
  const seen = new Set();
  for (const w of raw.split(/\s+/)) {
    if (w.length < 3 || stop.has(w) || /^\d+$/.test(w) || seen.has(w)) continue;
    seen.add(w);
    words.push(w);
    if (words.length >= 5) break;
  }
  return words.join(" ") || "editorial lifestyle documentary";
}

/**
 * Groups extracted photo items either by slide (`mode: "slide"`) or by fixed batch size (`mode: "batch"`).
 */
export function groupPhotoPrompts(items, options = {}) {
  const mode = options.mode === "slide" ? "slide" : "batch";
  const batchSize = clampInt(options.batchSize, 2, 12, 4);
  const list = Array.isArray(items) ? items : [];
  const groups = [];

  if (mode === "slide") {
    const bySlide = new Map();
    for (const item of list) {
      const key = item.slideNumber;
      if (!bySlide.has(key)) bySlide.set(key, []);
      bySlide.get(key).push(item);
    }
    let gNum = 0;
    for (const [slideNumber, slideItems] of bySlide.entries()) {
      gNum += 1;
      const first = slideItems[0];
      const readyCount = slideItems.filter((x) => x.hasFile).length;
      groups.push({
        id: `slide-${slideNumber}`,
        groupNumber: gNum,
        title: `Slide ${slideNumber}: ${first.slideTitle}`,
        slideRange: `Slide ${slideNumber}`,
        items: slideItems,
        readyCount,
        totalCount: slideItems.length,
        aiBatchPrompt: formatGroupAiPrompt(gNum, `Slide ${slideNumber} — ${first.slideTitle}`, slideItems),
        searchBatchText: formatGroupSearchText(gNum, `Slide ${slideNumber} — ${first.slideTitle}`, slideItems),
      });
    }
    return groups;
  }

  for (let i = 0; i < list.length; i += batchSize) {
    const chunk = list.slice(i, i + batchSize);
    const gNum = groups.length + 1;
    const minSlide = Math.min(...chunk.map((x) => x.slideNumber));
    const maxSlide = Math.max(...chunk.map((x) => x.slideNumber));
    const slideRange = minSlide === maxSlide ? `Slide ${minSlide}` : `Slides ${minSlide}–${maxSlide}`;
    const readyCount = chunk.filter((x) => x.hasFile).length;
    const title = `Group ${gNum} (${slideRange} · Photos ${i + 1}–${i + chunk.length})`;
    groups.push({
      id: `batch-${gNum}`,
      groupNumber: gNum,
      title,
      slideRange,
      items: chunk,
      readyCount,
      totalCount: chunk.length,
      aiBatchPrompt: formatGroupAiPrompt(gNum, title, chunk),
      searchBatchText: formatGroupSearchText(gNum, title, chunk),
    });
  }

  return groups;
}

function formatGroupAiPrompt(groupNumber, title, items) {
  const lines = [
    `Generate these ${items.length} widescreen 16:9 images one by one for ${title}.`,
    `Keep a consistent visual style and lighting across all images. Do NOT render any text, captions, or watermarks inside the images.`,
    ``,
  ];
  items.forEach((it, idx) => {
    lines.push(`${idx + 1}. File: ${it.filename} (Slide ${it.slideNumber}, Shot ${it.slot})`);
    lines.push(`   Prompt: ${it.prompt}`);
    if (it.text) {
      lines.push(`   (Note: Studio overlays short text "${it.text.replace(/[*~=]/g, "")}" on top — leave clean negative space in lower third)`);
    }
  });
  return lines.join("\n");
}

function formatGroupSearchText(groupNumber, title, items) {
  const lines = [`Stock Photo Search List — ${title}`, ``];
  items.forEach((it, idx) => {
    lines.push(`${idx + 1}. ${it.filename} (Slide ${it.slideNumber}, Shot ${it.slot}) -> Search: "${it.search}"`);
  });
  return lines.join("\n");
}

/**
 * Formats the complete step-by-step Markdown production guide for all groups.
 */
export function buildFullPhotoGuideMarkdown(deckTitle, groups) {
  const lines = [
    `# Step-by-Step Photo Production Guide — ${deckTitle || "Podcast Episode"}`,
    ``,
    `Total Groups: ${groups.length}`,
    ``,
  ];
  groups.forEach((g) => {
    lines.push(`## ${g.title}`);
    lines.push(``);
    lines.push(`### AI Generation Prompts`);
    lines.push("```text");
    lines.push(g.aiBatchPrompt);
    lines.push("```");
    lines.push(``);
    lines.push(`### Stock Photo Search Queries`);
    g.items.forEach((it, idx) => {
      lines.push(`${idx + 1}. **${it.filename}** — \`${it.search}\`${it.text ? ` *(on-screen text: "${it.text.replace(/[*~=]/g, "")}")*` : " *(clean breathing photo — no text)*"}`);
    });
    lines.push(``);
  });
  return lines.join("\n");
}
