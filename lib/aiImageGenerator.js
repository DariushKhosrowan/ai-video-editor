/**
 * AI Image Generator — Real Editorial Documentary Photo Mapper & Gemini Cloud Engine
 *
 * Provides:
 * 1. Semantic keyword & concept extraction from slide text.
 * 2. Smart assignment of authentic, high-resolution editorial documentary photographs (100% real photography, zero procedural shapes).
 * 3. Optional Google Gemini Cloud Image Generator (via @google/genai and process.env.GEMINI_API_KEY).
 * 4. Automatic slide & deck B-Roll enrichment so narrations always display real, engaging documentary photos.
 */

import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { execFileSync } from "node:child_process";
import yaml from "js-yaml";
import { countSpokenWords, estimateSpeechDurationSec } from "./aliveStudioTools.js";

// Deterministic 32-bit FNV-1a hash
export function deterministicHash(str) {
  let h = 2166136261 >>> 0;
  const s = String(str || "");
  for (let i = 0; i < s.length; i += 1) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619) >>> 0;
  }
  return h >>> 0;
}

/**
 * Curated thematic lexicons mapped strictly to authentic editorial documentary photographs.
 */
export const DOCUMENTARY_THEMES = [
  {
    id: "cafe_table",
    keywords: ["کافه", "قهوه", "چای", "میز", "اسپرسو", "دوست", "کافه‌نشینی", "cafe", "coffee", "tea", "espresso", "friends", "table", "barista"],
    labelFa: "میز کافه و فنجان قهوه در نور گرم عصرگاهی",
    labelEn: "Evening Café Table with Warm Light & Espresso",
    photos: ["cafe-friends.jpg", "calm-coffee.jpg", "tea-ritual.jpg", "rainy-window-cafe.jpg", "evening-sidewalk-cafe.jpg", "warm-boundary-cafe.jpg"],
    icon: "cafe",
  },
  {
    id: "office_boundary",
    keywords: ["همکار", "دفتر", "کار", "شرکت", "مدیر", "درخواست", "اضافه کار", "پروژه", "جلسه", "office", "coworker", "boss", "colleague", "work", "desk", "laptop", "meeting"],
    labelFa: "دفتر کار مدرن با پارتیشن شیشه‌ای و مکث آرام در گفتگو",
    labelEn: "Modern Architectural Office with Quiet Pause",
    photos: ["coworker-office-pause.jpg", "office-desk-boundary.jpg", "conference-glass-table.jpg", "economic-lab.jpg"],
    icon: "office",
  },
  {
    id: "dinner_gathering",
    keywords: ["شام", "غذا", "رستوران", "دعوت", "مهمانی", "جمع", "خانواده", "dinner", "restaurant", "meal", "food", "wine", "couple", "invite", "gathering"],
    labelFa: "میز شام صمیمی با نور شمع و لیوان‌های بلورین",
    labelEn: "Candlelit Evening Dinner Table & Linen",
    photos: ["couple-dinner.jpg", "couple-dinner-invitation.jpg", "dinner-party-wine.jpg", "restaurant-bill-table.jpg"],
    icon: "dinner",
  },
  {
    id: "psychology_lab",
    keywords: ["آزمایش", "روانشناسی", "تحقیق", "پژوهش", "داده", "دانشگاه", "کلمبیا", "اش", "مونین", "psychology", "experiment", "research", "study", "data", "university", "asch", "lab"],
    labelFa: "میز پژوهش روان‌شناسی تجربی با اسناد و یادداشت‌های مستند",
    labelEn: "Behavioral Psychology Research Archive & Dossier",
    photos: ["psychology-lab.jpg", "columbia-campus.jpg", "asch-line-cards.jpg", "asch-conformity.jpg"],
    icon: "lab",
  },
  {
    id: "podcast_studio",
    keywords: ["پادکست", "استودیو", "میکروفون", "صدا", "میزبان", "ضبط", "اپیزود", "podcast", "studio", "mic", "microphone", "audio", "voice", "host", "record"],
    labelFa: "استودیوی حرفه‌ای پادکست با میکروفون کاندنسر و پنل‌های آکوستیک",
    labelEn: "Broadcast Podcast Studio with Shure SM7B & Bokeh",
    photos: ["podcast-duo-table.jpg", "podcast-studio-mic.jpg", "broadcast-studio-mic.jpg", "documentary-film-desk.jpg"],
    icon: "studio",
  },
  {
    id: "quiet_boundary",
    keywords: ["مرز", "مرزبندی", "نه", "آرامش", "مکث", "تصمیم", "مستقل", "ارزش", "تنهایی", "boundary", "refusal", "calm", "pause", "choice", "independent", "limit", "values"],
    labelFa: "مرزبندی آرام با کتاب، نور پنجره و فنجان چای در سکوت",
    labelEn: "Quiet Personal Boundary by Window Light & Journal",
    photos: ["calm-evening-walk.jpg", "solitary-park-bench.jpg", "warm-boundary-cafe.jpg", "journal-writing-desk.jpg"],
    icon: "boundary",
  },
  {
    id: "evening_street",
    keywords: ["خیابان", "پیاده‌رو", "شهر", "شب", "باران", "قدم", "تنها", "street", "sidewalk", "evening", "walk", "city", "rain", "pavement", "night"],
    labelFa: "قدم‌زدن عصرگاهی در پیاده‌روی سنگفرش باران‌خوردهٔ شهر",
    labelEn: "Rainy Evening Sidewalk Reflection with Warm Shoplights",
    photos: ["subway-evening-window.jpg", "evening-sidewalk-cafe.jpg", "aspromonte-hills.jpg", "calm-evening-walk.jpg"],
    icon: "street",
  },
  {
    id: "archive_history",
    keywords: ["سند", "تاریخ", "مقاله", "روزنامه", "بایگانی", "مدرک", "پرونده", "دروغ", "archive", "newspaper", "history", "document", "article", "paper", "dossier", "quote"],
    labelFa: "میز اسناد آرشیوی با ذره‌بین برنجی، پرونده و کاغذهای دست‌نویس",
    labelEn: "Archival Investigation Desk with Magnifying Glass",
    photos: ["archive-newspaper.jpg", "library-research-archive.jpg", "vintage-manuscript-desk.jpg", "suspect-lineup-dossier.jpg"],
    icon: "archive",
  },
  {
    id: "library_reading",
    keywords: ["کتاب", "کتابخانه", "مطالعه", "فلسفه", "دانش", "نویسنده", "قفسه", "library", "books", "reading", "bookshelf", "study", "notes", "archive"],
    labelFa: "کتابخانهٔ کلاسیک با قفسه‌های چوبی بلوط و چراغ مطالعهٔ سبز",
    labelEn: "Classic Wood-Paneled Library with Banker's Desk Lamp",
    photos: ["library-research-archive.jpg", "world-map-dark.jpg", "europe-map-topo.jpg", "vintage-globe.jpg"],
    icon: "library",
  },
  {
    id: "social_conformity",
    keywords: ["جمع", "اکثریت", "همرنگی", "فشار", "اتفاق نظر", "تنها", "اعتراض", "conformity", "majority", "pressure", "crowd", "unanimous", "rebel", "standing"],
    labelFa: "آزمایش همرنگی اجتماعی با کارت‌های مقایسه خطوط اش ۱۹۵۵",
    labelEn: "Social Conformity & Independent Truth Contrast",
    photos: ["moral-rebel-speech.jpg", "truthful-ally.jpg", "solo-voice-crowd.jpg", "phone-group-chat.jpg"],
    icon: "conformity",
  },
];

/**
 * Extract thematic concepts and assign real editorial documentary photographs.
 */
export function extractVisualConcepts(slide, count = 3) {
  const hay = [
    slide?.say,
    slide?.title,
    slide?.eyebrow,
    slide?.subtitle,
    slide?.quote,
    slide?.finding,
  ]
    .filter(Boolean)
    .join(" ")
    .toLowerCase();

  const scoredThemes = DOCUMENTARY_THEMES.map((th) => {
    let score = 0;
    for (const kw of th.keywords) {
      if (hay.includes(kw.toLowerCase())) score += 3;
    }
    return { theme: th, score };
  });

  scoredThemes.sort((a, b) => b.score - a.score);
  const primaryTheme = (scoredThemes[0] && scoredThemes[0].score > 0)
    ? scoredThemes[0].theme
    : DOCUMENTARY_THEMES[0];
  const secondaryTheme = (scoredThemes[1] && scoredThemes[1].score > 0)
    ? scoredThemes[1].theme
    : DOCUMENTARY_THEMES[1];

  const want = Math.max(1, Math.min(6, Number(count) || 3));
  const concepts = [];
  const pool = [...primaryTheme.photos, ...secondaryTheme.photos, "cafe-friends.jpg", "coworker-office-pause.jpg", "calm-coffee.jpg", "podcast-duo-table.jpg"];

  for (let i = 0; i < want; i += 1) {
    const photoFile = pool[i % pool.length];
    const cleanTitle = String(slide?.title || slide?.eyebrow || primaryTheme.labelEn).replace(/[*~=_]/g, "").trim();
    const prompt = `Cinematic editorial documentary photograph of ${cleanTitle}, 35mm lens, award-winning photojournalism style, natural moody lighting, zero text.`;

    concepts.push({
      shotIndex: i + 1,
      shotType: i === 0 ? "wide_establishing" : (i === 1 ? "medium_interaction" : "close_artifact"),
      shotLabel: `شات مستند ${i + 1}`,
      themeId: primaryTheme.id,
      themeLabelFa: primaryTheme.labelFa,
      themeLabelEn: primaryTheme.labelEn,
      photoFile,
      prompt,
    });
  }

  return { primaryTheme, secondaryTheme, concepts };
}

/**
 * Call Google Gemini Imagen when GEMINI_API_KEY is configured.
 */
export async function generateGeminiAiImageBuffer(prompt, apiKey) {
  const key = apiKey || process.env.GEMINI_API_KEY;
  if (!key) {
    throw new Error("GEMINI_API_KEY is not configured in process.env");
  }

  const { GoogleGenAI } = await import("@google/genai");
  const { withRetry } = await import("./resilientNet.js");
  const ai = new GoogleGenAI({ apiKey: key });

  // a weak / filtered line: drops, 429 and 5xx are retried with backoff + jitter (generating has no side effect)
  const response = await withRetry(() => ai.models.generateImages({
    model: "imagen-3.0-generate-002",
    prompt,
    config: {
      numberOfImages: 1,
      outputMimeType: "image/jpeg",
      aspectRatio: "16:9",
    },
  }), { attempts: 4, onRetry: ({ attempt, attempts, wait, error }) => console.warn(`[gemini] weak connection (${error && error.message}) — retrying (attempt ${attempt}/${attempts}) in ${wait} s`) });

  const generated = response.generatedImages && response.generatedImages[0];
  if (!generated || !generated.image || !generated.image.imageBytes) {
    throw new Error("Gemini Imagen did not return an image payload");
  }

  return Buffer.from(generated.image.imageBytes, "base64");
}

/**
 * Generate AI images for a specific slide using real professional editorial documentary photographs.
 */
export async function generateSlideAiImages(opts = {}) {
  const {
    projectDir,
    slideIndex = 0,
    count = 3,
    modelChoice = "local", // "local" | "gemini" | "auto"
    customPrompt = "",
  } = opts;

  if (!projectDir || !fs.existsSync(projectDir)) {
    throw new Error(`Project directory not found: ${projectDir}`);
  }

  const yamlFiles = ["video.yaml", "video.json", "video.yml"];
  let targetYaml = null;
  for (const f of yamlFiles) {
    const p = path.join(projectDir, f);
    if (fs.existsSync(p)) { targetYaml = p; break; }
  }
  if (!targetYaml) targetYaml = path.join(projectDir, "video.yaml");

  const rawYaml = fs.readFileSync(targetYaml, "utf-8");
  const data = (targetYaml.endsWith(".json") ? JSON.parse(rawYaml) : yaml.load(rawYaml)) || {};
  if (!Array.isArray(data.slides) || !data.slides[slideIndex]) {
    throw new Error(`Slide index ${slideIndex} does not exist in project`);
  }

  const slide = data.slides[slideIndex];
  const sayWords = countSpokenWords(slide.say);
  const resolvedCount = count === "auto"
    ? Math.max(2, Math.min(6, Math.ceil(sayWords / 11) || 3))
    : Math.max(1, Math.min(6, Number(count) || 3));

  const { concepts } = extractVisualConcepts(slide, resolvedCount);
  const imgDir = path.join(projectDir, "img");
  fs.mkdirSync(imgDir, { recursive: true });

  const generatedList = [];
  const projSlug = path.basename(projectDir);

  for (let i = 0; i < concepts.length; i += 1) {
    const c = concepts[i];
    const shotNum = i + 1;
    const filename = c.photoFile;
    const destPath = path.join(imgDir, filename);

    let usedModel = "editorial_curated";
    const promptText = customPrompt && i === 0 ? `${customPrompt}. ${c.prompt}` : c.prompt;

    // If user explicitly requested cloud gemini and key exists, try gemini cloud generation
    if (modelChoice === "gemini" || (modelChoice === "auto" && process.env.GEMINI_API_KEY)) {
      try {
        const imgBuffer = await generateGeminiAiImageBuffer(promptText);
        const cloudFilename = `ai_gemini_s${slideIndex + 1}_shot${shotNum}.jpg`;
        fs.writeFileSync(path.join(imgDir, cloudFilename), imgBuffer);
        generatedList.push({
          filename: cloudFilename,
          url: `/projects/${encodeURIComponent(projSlug)}/img/${encodeURIComponent(cloudFilename)}`,
          shotNumber: shotNum,
          themeId: c.themeId,
          themeLabelFa: c.themeLabelFa,
          modelUsed: "gemini_cloud",
          prompt: promptText,
          sizeBytes: imgBuffer.length,
        });
        continue;
      } catch (geminiErr) {
        console.warn(`Gemini cloud generation fallback notice: ${geminiErr.message}`);
      }
    }

    // Ensure the curated professional editorial photograph exists in project img dir
    if (!fs.existsSync(destPath)) {
      const candidatePaths = [
        path.join(path.dirname(projectDir), "english-convey-video1", "img", filename),
        path.join(process.cwd(), "khordegir-studio", "videos", "english-convey-video1", "img", filename),
        path.join(process.cwd(), "khordegir-studio", "khordegir", "assets", filename),
        path.join(process.cwd(), "public", "assets", filename),
      ];
      const matchedSrc = candidatePaths.find((p) => fs.existsSync(p));
      if (matchedSrc) {
        fs.copyFileSync(matchedSrc, destPath);
      } else {
        const fallbackCandidates = [
          path.join(imgDir, "cafe-friends.jpg"),
          path.join(process.cwd(), "khordegir-studio", "khordegir", "assets", "cafe-friends.jpg"),
        ];
        const fallbackSrc = fallbackCandidates.find((p) => fs.existsSync(p));
        if (fallbackSrc) fs.copyFileSync(fallbackSrc, destPath);
      }
    }

    generatedList.push({
      filename,
      url: `/projects/${encodeURIComponent(projSlug)}/img/${encodeURIComponent(filename)}`,
      shotNumber: shotNum,
      themeId: c.themeId,
      themeLabelFa: c.themeLabelFa,
      modelUsed: usedModel,
      prompt: promptText,
      sizeBytes: fs.existsSync(destPath) ? fs.statSync(destPath).size : 0,
    });
  }

  // Attach images to slide structure
  const imageUrls = generatedList.map((g) => g.filename);
  const tpl = String(slide.template || "").trim().toLowerCase();

  if (tpl === "podcast_reel") {
    imageUrls.forEach((fname, idx) => {
      slide[`photo${idx + 1}`] = fname;
    });
  } else if (tpl === "podcast_video") {
    if (imageUrls[0]) slide.image = imageUrls[0];
    if (imageUrls[1]) slide.secondary_photo = imageUrls[1];
    if (imageUrls[2]) slide.photo3 = imageUrls[2];
    if (imageUrls[3]) slide.photo4 = imageUrls[3];
    if (imageUrls[4]) slide.photo5 = imageUrls[4];
    if (imageUrls[5]) slide.photo6 = imageUrls[5];
    slide.broll_images = imageUrls;
    slide.hide_captions = true;
    slide.bg_blur = 0;
  } else {
    if (imageUrls[0] && !slide.image) slide.image = imageUrls[0];
    if (imageUrls[1] && !slide.secondary_photo) slide.secondary_photo = imageUrls[1];
    slide.broll_images = imageUrls;
    slide.bg_blur = 0;
  }

  if (slide.say && (!slide.duration || Number(slide.duration) < 10)) {
    slide.duration = estimateSpeechDurationSec(slide.say);
  }

  data.slides[slideIndex] = slide;
  const newYaml = yaml.dump(data, { lineWidth: 120, noRefs: true });
  fs.writeFileSync(targetYaml, newYaml, "utf-8");

  return {
    ok: true,
    slideIndex,
    generatedImages: generatedList,
    slide,
    count: generatedList.length,
    yaml: newYaml,
  };
}

/**
 * Expand all slides in the deck with real professional editorial documentary photographs.
 */
export async function expandDeckWithAiImages(opts = {}) {
  const {
    projectDir,
    modelChoice = "local",
    minSpeechWords = 15,
    photosPerSlide = 3,
  } = opts;

  if (!projectDir || !fs.existsSync(projectDir)) {
    throw new Error(`Project directory not found: ${projectDir}`);
  }

  const yamlFiles = ["video.yaml", "video.json", "video.yml"];
  let targetYaml = null;
  for (const f of yamlFiles) {
    const p = path.join(projectDir, f);
    if (fs.existsSync(p)) { targetYaml = p; break; }
  }
  if (!targetYaml) targetYaml = path.join(projectDir, "video.yaml");

  const rawYaml = fs.readFileSync(targetYaml, "utf-8");
  const data = (targetYaml.endsWith(".json") ? JSON.parse(rawYaml) : yaml.load(rawYaml)) || {};
  const slides = Array.isArray(data.slides) ? data.slides : [];

  let affectedSlides = 0;
  let totalImagesGenerated = 0;
  const reports = [];

  for (let idx = 0; idx < slides.length; idx += 1) {
    const s = slides[idx];
    const words = countSpokenWords(s.say);
    if (words >= minSpeechWords || slides.length <= 4) {
      const res = await generateSlideAiImages({
        projectDir,
        slideIndex: idx,
        count: photosPerSlide,
        modelChoice,
      });
      affectedSlides += 1;
      totalImagesGenerated += res.count;
      reports.push({ slideIndex: idx, generated: res.generatedImages });
    }
  }

  return {
    ok: true,
    affectedSlides,
    totalImagesGenerated,
    reports,
  };
}
