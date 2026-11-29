/**
 * AI Image Generator — Local & Gemini Documentary Visual Engine
 *
 * Provides:
 * 1. Semantic visual keyword & concept extraction from Persian/English teleprompter text.
 * 2. High-fidelity Local Documentary AI Model (offline procedural 16:9 1920x1080 photographic renderer with FFmpeg rasterization).
 * 3. Optional Google Gemini Cloud Image Generator (via @google/genai and process.env.GEMINI_API_KEY).
 * 4. Automatic slide & deck B-Roll enrichment so long narrations always have continuous, non-repetitive visual shots.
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
 * Visual topic lexicons mapping Persian and English narrative cues to cinematic documentary themes.
 */
export const DOCUMENTARY_THEMES = [
  {
    id: "cafe_table",
    keywords: ["کافه", "قهوه", "چای", "میز", "اسپرسو", "دوست", "کافه‌نشینی", "cafe", "coffee", "tea", "espresso", "friends", "table", "barista"],
    labelFa: "میز کافه و فنجان قهوه در نور گرم عصرگاهی",
    labelEn: "Evening Café Table with Warm Light & Espresso",
    mood: "warm_intimate",
    palette: { bg1: "#1a120b", bg2: "#3c2a21", accent: "#d5cea3", light: "#e5ba73", shadow: "#0f0905" },
    icon: "cafe",
  },
  {
    id: "office_boundary",
    keywords: ["همکار", "دفتر", "کار", "شرکت", "مدیر", "درخواست", "اضافه کار", "پروژه", "جلسه", "office", "coworker", "boss", "colleague", "work", "desk", "laptop", "meeting"],
    labelFa: "دفتر کار مدرن با پارتیشن شیشه‌ای و مکث آرام در گفتگو",
    labelEn: "Modern Architectural Office with Quiet Pause",
    mood: "editorial_cool",
    palette: { bg1: "#0b1320", bg2: "#1c2541", accent: "#5bc0be", light: "#6fffe9", shadow: "#070b12" },
    icon: "office",
  },
  {
    id: "dinner_gathering",
    keywords: ["شام", "غذا", "رستوران", "دعوت", "مهمانی", "جمع", "خانواده", "dinner", "restaurant", "meal", "food", "wine", "couple", "invite", "gathering"],
    labelFa: "میز شام صمیمی با نور شمع و لیوان‌های بلورین",
    labelEn: "Candlelit Evening Dinner Table & Linen",
    mood: "amber_noir",
    palette: { bg1: "#1e0f0b", bg2: "#4a1912", accent: "#f39c12", light: "#f1c40f", shadow: "#0d0503" },
    icon: "dinner",
  },
  {
    id: "psychology_lab",
    keywords: ["آزمایش", "روانشناسی", "تحقیق", "پژوهش", "داده", "دانشگاه", "کلمبیا", "اش", "مونین", "psychology", "experiment", "research", "study", "data", "university", "asch", "lab"],
    labelFa: "میز پژوهش روان‌شناسی تجربی با اسناد و یادداشت‌های مستند",
    labelEn: "Behavioral Psychology Research Archive & Dossier",
    mood: "academic_documentary",
    palette: { bg1: "#121b18", bg2: "#203a31", accent: "#7ca982", light: "#c2e0c6", shadow: "#080e0c" },
    icon: "lab",
  },
  {
    id: "podcast_studio",
    keywords: ["پادکست", "استودیو", "میکروفون", "صدا", "میزبان", "ضبط", "اپیزود", "podcast", "studio", "mic", "microphone", "audio", "voice", "host", "record"],
    labelFa: "استودیوی حرفه‌ای پادکست با میکروفون کاندنسر و پنل‌های آکوستیک",
    labelEn: "Broadcast Podcast Studio with Shure SM7B & Bokeh",
    mood: "broadcast_noir",
    palette: { bg1: "#0e1117", bg2: "#1e2430", accent: "#f59e0b", light: "#fbbf24", shadow: "#06080b" },
    icon: "studio",
  },
  {
    id: "quiet_boundary",
    keywords: ["مرز", "مرزبندی", "نه", "آرامش", "مکث", "تصمیم", "مستقل", "ارزش", "تنهایی", "boundary", "refusal", "calm", "pause", "choice", "independent", "limit", "values"],
    labelFa: "مرزبندی آرام با کتاب، نور پنجره و فنجان چای در سکوت",
    labelEn: "Quiet Personal Boundary by Window Light & Journal",
    mood: "minimal_serene",
    palette: { bg1: "#141619", bg2: "#262b32", accent: "#8fa3b5", light: "#d0dce5", shadow: "#090a0c" },
    icon: "boundary",
  },
  {
    id: "evening_street",
    keywords: ["خیابان", "پیاده‌رو", "شهر", "شب", "باران", "قدم", "تنها", "street", "sidewalk", "evening", "walk", "city", "rain", "pavement", "night"],
    labelFa: "قدم‌زدن عصرگاهی در پیاده‌روی سنگفرش باران‌خوردهٔ شهر",
    labelEn: "Rainy Evening Sidewalk Reflection with Warm Shoplights",
    mood: "cinematic_dusk",
    palette: { bg1: "#0d131a", bg2: "#192837", accent: "#d4a373", light: "#faedcd", shadow: "#05080c" },
    icon: "street",
  },
  {
    id: "archive_history",
    keywords: ["سند", "تاریخ", "مقاله", "روزنامه", "بایگانی", "مدرک", "پرونده", "دروغ", "archive", "newspaper", "history", "document", "article", "paper", "dossier", "quote"],
    labelFa: "میز اسناد آرشیوی با ذره‌بین برنجی، پرونده و کاغذهای دست‌نویس",
    labelEn: "Archival Investigation Desk with Magnifying Glass",
    mood: "vintage_investigative",
    palette: { bg1: "#18130f", bg2: "#3a2a1d", accent: "#cbb994", light: "#e7d8b8", shadow: "#0c0907" },
    icon: "archive",
  },
  {
    id: "library_reading",
    keywords: ["کتاب", "کتابخانه", "مطالعه", "فلسفه", "دانش", "نویسنده", "قفسه", "library", "books", "reading", "bookshelf", "study", "notes", "archive"],
    labelFa: "کتابخانهٔ کلاسیک با قفسه‌های چوبی بلوط و چراغ مطالعهٔ سبز",
    labelEn: "Classic Wood-Paneled Library with Banker's Desk Lamp",
    mood: "scholarly_warm",
    palette: { bg1: "#141713", bg2: "#273123", accent: "#a3b18a", light: "#dad7cd", shadow: "#090c08" },
    icon: "library",
  },
  {
    id: "social_conformity",
    keywords: ["جمع", "اکثریت", "همرنگی", "فشار", "اتفاق نظر", "تنها", "اعتراض", "conformity", "majority", "pressure", "crowd", "unanimous", "rebel", "standing"],
    labelFa: "آزمایش همرنگی اجتماعی با کارت‌های مقایسه خطوط اش ۱۹۵۵",
    labelEn: "Social Conformity & Independent Truth Contrast",
    mood: "stark_analytical",
    palette: { bg1: "#101214", bg2: "#23272d", accent: "#e63946", light: "#f1faee", shadow: "#08090a" },
    icon: "conformity",
  },
];

/**
 * Extract thematic concepts and multi-shot progressions from teleprompter narrative text.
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

  const shotPerspectives = [
    { type: "wide_establishing", label: "شات ۱: نمای معرف و جو کلی صحنه (Wide Establishing)", promptSuffix: "wide documentary establishing shot, atmospheric depth, cinematic framing" },
    { type: "medium_interaction", label: "شات ۲: تعامل انسانی و اشیای صحنه (Medium Context)", promptSuffix: "medium eye-level shot, realistic subject interaction, subtle focal separation" },
    { type: "close_artifact", label: "شات ۳: جزئیات مستند و سند کلیدی (Close Artifact Detail)", promptSuffix: "intimate close-up macro detail shot, beautiful shallow depth of field, tactile texture" },
    { type: "atmospheric_resolution", label: "شات ۴: بازتاب نور و فرجام آرام (Contemplative Resolution)", promptSuffix: "contemplative cinematic shot, golden hour window reflections, peaceful mood" },
    { type: "studio_synthesis", label: "شات ۵: سنتز تحلیلی استودیو (Studio Synthesis)", promptSuffix: "clean broadcast studio aesthetic, dark acoustic slats, soft amber rim light" },
    { type: "conceptual_metaphor", label: "شات ۶: نماد و زاویهٔ مفهومی (Conceptual Metaphor)", promptSuffix: "high-contrast conceptual documentary photo, elegant geometric shadows, minimal" },
  ];

  const want = Math.max(1, Math.min(6, Number(count) || 3));
  const concepts = [];

  for (let i = 0; i < want; i += 1) {
    const shot = shotPerspectives[i % shotPerspectives.length];
    const th = (i % 2 === 0) ? primaryTheme : secondaryTheme;
    const cleanTitle = String(slide?.title || slide?.eyebrow || th.labelEn).replace(/[*~=_]/g, "").trim();
    const prompt = `Cinematic documentary 35mm photograph of ${th.labelEn}, ${shot.promptSuffix}, natural lighting, subtle film grain, color graded like an award-winning HBO or Vox documentary, zero text, zero logos, photorealistic, 16:9 aspect ratio. Topic: ${cleanTitle}`;

    concepts.push({
      shotIndex: i + 1,
      shotType: shot.type,
      shotLabel: shot.label,
      themeId: th.id,
      themeLabelFa: th.labelFa,
      themeLabelEn: th.labelEn,
      palette: th.palette,
      prompt,
      icon: th.icon,
    });
  }

  return { primaryTheme, secondaryTheme, concepts };
}

/**
 * Render procedural SVG vector artwork representing the photographic subject.
 */
function renderSubjectSvgVectors(icon, palette, seed) {
  const p = palette;
  switch (icon) {
    case "cafe":
      return `
        <!-- Table surface -->
        <path d="M 200,1080 L 1720,1080 L 1550,680 L 370,680 Z" fill="${p.bg2}" opacity="0.95" />
        <ellipse cx="960" cy="800" rx="420" ry="85" fill="${p.shadow}" opacity="0.6" />
        <!-- Porcelain saucer & cup -->
        <ellipse cx="960" cy="790" rx="140" ry="38" fill="#e8e6e1" />
        <ellipse cx="960" cy="786" rx="120" ry="30" fill="#d2cec4" />
        <path d="M 890,750 C 890,710 1030,710 1030,750 C 1030,780 890,780 890,750 Z" fill="#fdfbf7" />
        <ellipse cx="960" cy="735" rx="65" ry="22" fill="#2b1810" />
        <ellipse cx="952" cy="733" rx="52" ry="16" fill="#4a2c1d" />
        <!-- Steam curls -->
        <path d="M 945,710 Q 930,650 955,600 T 945,520" stroke="${p.light}" stroke-width="4" fill="none" opacity="0.25" stroke-linecap="round" />
        <path d="M 975,705 Q 990,645 970,595 T 980,515" stroke="${p.light}" stroke-width="3" fill="none" opacity="0.20" stroke-linecap="round" />
        <!-- Open book / notebook on table -->
        <path d="M 520,740 L 760,700 L 790,830 L 550,880 Z" fill="#e9e5d9" opacity="0.9" />
        <path d="M 550,880 L 790,830 L 820,835 L 580,890 Z" fill="#c3bcac" />
        <line x1="560" y1="760" x2="740" y2="725" stroke="#716b5e" stroke-width="2" opacity="0.5" />
        <line x1="570" y1="785" x2="750" y2="750" stroke="#716b5e" stroke-width="2" opacity="0.5" />
        <line x1="580" y1="810" x2="760" y2="775" stroke="#716b5e" stroke-width="2" opacity="0.5" />
      `;
    case "studio":
      return `
        <!-- Sound acoustic wood slats in backdrop -->
        <g opacity="0.35">
          ${Array.from({ length: 18 }, (_, k) => `<rect x="${140 + k * 95}" y="80" width="45" height="920" rx="6" fill="${p.bg2}" />`).join("")}
        </g>
        <!-- Studio boom arm -->
        <path d="M 1600,1080 L 1200,420 L 1000,530" stroke="#1f232b" stroke-width="32" stroke-linecap="round" fill="none" />
        <circle cx="1200" cy="420" r="28" fill="#3b4252" />
        <!-- Broadcast Condenser Microphone Body -->
        <g transform="translate(960, 560) rotate(-22)">
          <!-- Shockmount ring -->
          <circle cx="0" cy="0" r="110" stroke="#4c566a" stroke-width="12" fill="none" />
          <circle cx="0" cy="0" r="85" stroke="#3b4252" stroke-width="6" fill="none" />
          <!-- Mic body -->
          <rect x="-35" y="-140" width="70" height="220" rx="14" fill="#2e3440" />
          <!-- Metal acoustic mesh grille -->
          <rect x="-34" y="-138" width="68" height="95" rx="12" fill="#434c5e" />
          <line x1="-34" y1="-80" x2="34" y2="-80" stroke="#d8dee9" stroke-width="3" opacity="0.7" />
          <!-- Gold branding band -->
          <rect x="-35" y="-40" width="70" height="10" fill="${p.light}" opacity="0.85" />
          <rect x="-30" y="80" width="60" height="40" rx="6" fill="#1b1e25" />
        </g>
      `;
    case "office":
      return `
        <!-- City window view at dusk -->
        <rect x="250" y="120" width="1420" height="520" rx="12" fill="${p.bg2}" opacity="0.6" />
        <g opacity="0.4">
          <rect x="340" y="320" width="80" height="320" fill="#0d1929" />
          <rect x="440" y="240" width="120" height="400" fill="#0f1f33" />
          <rect x="580" y="360" width="90" height="280" fill="#0c1726" />
          <rect x="1200" y="280" width="130" height="360" fill="#0d1b2e" />
          <rect x="1350" y="220" width="110" height="420" fill="#0f223a" />
          <rect x="1480" y="340" width="90" height="300" fill="#0a1524" />
        </g>
        <!-- Boardroom table -->
        <path d="M 100,1080 L 1820,1080 L 1600,640 L 320,640 Z" fill="${p.bg1}" opacity="0.9" />
        <line x1="320" y1="640" x2="1600" y2="640" stroke="${p.accent}" stroke-width="4" opacity="0.4" />
        <!-- Open laptop silhouette -->
        <path d="M 840,680 L 1080,680 L 1050,530 L 870,530 Z" fill="#d8dee9" opacity="0.8" />
        <polygon points="810,695 1110,695 1080,680 840,680" fill="#8892b0" />
        <rect x="880" y="540" width="160" height="130" fill="${p.light}" opacity="0.25" />
      `;
    case "lab":
    case "archive":
      return `
        <!-- Archival research desk & dossiers -->
        <path d="M 150,1080 L 1770,1080 L 1520,600 L 400,600 Z" fill="${p.bg2}" opacity="0.88" />
        <!-- Stacked paper dossiers -->
        <g transform="translate(680, 640) rotate(-6)">
          <rect x="0" y="0" width="340" height="230" rx="8" fill="#d9cdb8" />
          <rect x="15" y="15" width="310" height="200" fill="#eee5d3" />
          <line x1="35" y1="45" x2="280" y2="45" stroke="#796a56" stroke-width="4" opacity="0.7" />
          <line x1="35" y1="75" x2="250" y2="75" stroke="#9c8b74" stroke-width="2" opacity="0.6" />
          <line x1="35" y1="100" x2="270" y2="100" stroke="#9c8b74" stroke-width="2" opacity="0.6" />
          <line x1="35" y1="125" x2="230" y2="125" stroke="#9c8b74" stroke-width="2" opacity="0.6" />
          <!-- Red research seal / stamp -->
          <circle cx="260" cy="165" r="30" stroke="#b9382b" stroke-width="3" fill="none" opacity="0.8" />
          <circle cx="260" cy="165" r="22" stroke="#b9382b" stroke-width="1.5" stroke-dasharray="4,3" fill="none" opacity="0.8" />
        </g>
        <!-- Brass magnifying glass -->
        <g transform="translate(1080, 720) rotate(32)">
          <path d="M 0,0 L 0,160" stroke="#cbb994" stroke-width="18" stroke-linecap="round" />
          <circle cx="0" cy="-60" r="75" stroke="#d5cea3" stroke-width="14" fill="${p.light}" fill-opacity="0.18" />
          <ellipse cx="-20" cy="-80" rx="35" ry="18" fill="#ffffff" opacity="0.4" />
        </g>
      `;
    default:
      return `
        <!-- Universal Minimalist Editorial Architecture -->
        <path d="M 220,1080 L 1700,1080 L 1500,620 L 420,620 Z" fill="${p.bg2}" opacity="0.9" />
        <ellipse cx="960" cy="780" rx="360" ry="60" fill="${p.shadow}" opacity="0.5" />
        <circle cx="960" cy="620" r="160" stroke="${p.accent}" stroke-width="4" fill="${p.light}" fill-opacity="0.12" />
        <line x1="420" y1="620" x2="1500" y2="620" stroke="${p.light}" stroke-width="3" opacity="0.4" />
      `;
  }
}

/**
 * Generate a complete 16:9 high-resolution SVG documentary artwork.
 */
export function buildDocumentarySvgString(concept, seed = 42) {
  const p = concept.palette;
  const hash = (seed * 9301 + 49297) % 233280;
  const flareX = 350 + (hash % 600);
  const flareY = 220 + (Math.floor(hash / 3) % 300);

  return `<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1920 1080" width="1920" height="1080">
  <defs>
    <!-- Background Radial Lighting Gradient -->
    <radialGradient id="vignetteGrad" cx="50%" cy="46%" r="68%">
      <stop offset="0%" stop-color="${p.bg2}" stop-opacity="1" />
      <stop offset="55%" stop-color="${p.bg1}" stop-opacity="1" />
      <stop offset="100%" stop-color="${p.shadow}" stop-opacity="1" />
    </radialGradient>

    <!-- Warm Cinematic Lens Flare Diffusion -->
    <radialGradient id="lensWarmth" cx="${(flareX / 1920) * 100}%" cy="${(flareY / 1080) * 100}%" r="45%">
      <stop offset="0%" stop-color="${p.light}" stop-opacity="0.32" />
      <stop offset="35%" stop-color="${p.accent}" stop-opacity="0.14" />
      <stop offset="100%" stop-color="${p.bg1}" stop-opacity="0" />
    </radialGradient>

    <!-- Soft Edge Blur Filter for Photographic Depth -->
    <filter id="softGlow" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur stdDeviation="35" result="blur" />
      <feComposite in="SourceGraphic" in2="blur" operator="over" />
    </filter>

    <filter id="bokehBlur">
      <feGaussianBlur stdDeviation="22" />
    </filter>
  </defs>

  <!-- Base 16:9 Backdrop -->
  <rect width="1920" height="1080" fill="url(#vignetteGrad)" />

  <!-- Out-of-focus background bokeh circles (simulating Leica 35mm f/1.4 aperture) -->
  <g filter="url(#bokehBlur)" opacity="0.38">
    <circle cx="480" cy="320" r="110" fill="${p.light}" />
    <circle cx="720" cy="240" r="75" fill="${p.accent}" />
    <circle cx="1320" cy="290" r="130" fill="${p.light}" />
    <circle cx="1540" cy="410" r="95" fill="${p.accent}" />
    <circle cx="1180" cy="190" r="80" fill="${p.light}" />
    <circle cx="310" cy="490" r="65" fill="${p.accent}" />
  </g>

  <!-- Lens flare bloom -->
  <rect width="1920" height="1080" fill="url(#lensWarmth)" />

  <!-- Thematic Foreground Subject Vectors -->
  <g id="sceneSubjects">
    ${renderSubjectSvgVectors(concept.icon, p, seed)}
  </g>

  <!-- Atmospheric Fine 35mm Film Grain Simulation Texture -->
  <g opacity="0.08" stroke="#ffffff" stroke-width="1">
    ${Array.from({ length: 42 }, (_, i) => {
      const x = (i * 137.5) % 1920;
      const y = (i * 269.3) % 1080;
      return `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="1.5" fill="#ffffff" />`;
    }).join("")}
  </g>

  <!-- Subtle Cinematic Vignette Corners -->
  <rect width="1920" height="1080" fill="none" stroke="${p.shadow}" stroke-width="80" opacity="0.65" />
</svg>`;
}

/**
 * Generate a local high-resolution JPEG buffer using FFmpeg to rasterize the SVG.
 */
export function generateLocalAiImageBuffer(concept, seed = 42) {
  const svg = buildDocumentarySvgString(concept, seed);
  const tmpDir = os.tmpdir();
  const tmpSvg = path.join(tmpDir, `khordegir_ai_${Date.now()}_${seed}.svg`);
  const tmpJpg = path.join(tmpDir, `khordegir_ai_${Date.now()}_${seed}.jpg`);

  try {
    fs.writeFileSync(tmpSvg, svg, "utf-8");
    // Rasterize crisp 1920x1080 JPEG via ffmpeg with high quality (q:v 2)
    execFileSync(
      "ffmpeg",
      [
        "-y",
        "-f", "lavfi",
        "-i", "color=c=black:s=1920x1080",
        "-i", tmpSvg,
        "-filter_complex", "[0:v][1:v]overlay=0:0:shortest=1",
        "-frames:v", "1",
        "-q:v", "2",
        tmpJpg,
      ],
      { stdio: "pipe" }
    );
    return fs.readFileSync(tmpJpg);
  } finally {
    try { if (fs.existsSync(tmpSvg)) fs.unlinkSync(tmpSvg); } catch {}
    try { if (fs.existsSync(tmpJpg)) fs.unlinkSync(tmpJpg); } catch {}
  }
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
  const ai = new GoogleGenAI({ apiKey: key });

  const response = await ai.models.generateImages({
    model: "imagen-3.0-generate-002",
    prompt,
    config: {
      numberOfImages: 1,
      outputMimeType: "image/jpeg",
      aspectRatio: "16:9",
    },
  });

  const generated = response.generatedImages && response.generatedImages[0];
  if (!generated || !generated.image || !generated.image.imageBytes) {
    throw new Error("Gemini Imagen did not return an image payload");
  }

  return Buffer.from(generated.image.imageBytes, "base64");
}

/**
 * Generate AI images for a specific slide and automatically attach them to the slide sequence in video.yaml.
 */
export async function generateSlideAiImages(opts = {}) {
  const {
    projectDir,
    slideIndex = 0,
    count = 3,
    modelChoice = "local", // "local" | "gemini" | "auto"
    customPrompt = "",
    targetField = "sequence", // "sequence" | "broll" | "both"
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
  // Dynamic count: if user requested auto or count not set, scale by speech length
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
    const baseSlug = `ai_broll_s${slideIndex + 1}_shot${shotNum}_${c.themeId}`;
    const filename = `${baseSlug}.jpg`;
    const destPath = path.join(imgDir, filename);

    let imgBuffer = null;
    let usedModel = "local";

    const promptText = customPrompt && i === 0 ? `${customPrompt}. ${c.prompt}` : c.prompt;

    if (modelChoice === "gemini" || (modelChoice === "auto" && process.env.GEMINI_API_KEY)) {
      try {
        imgBuffer = await generateGeminiAiImageBuffer(promptText);
        usedModel = "gemini";
      } catch (geminiErr) {
        // Graceful fallback to local model if network or quota issue occurs
        console.warn(`Gemini generation notice (falling back to local AI model): ${geminiErr.message}`);
        const seed = deterministicHash(`${projSlug}:${slideIndex}:${shotNum}:${c.themeId}`);
        imgBuffer = generateLocalAiImageBuffer(c, seed);
        usedModel = "local_fallback";
      }
    } else {
      const seed = deterministicHash(`${projSlug}:${slideIndex}:${shotNum}:${c.themeId}`);
      imgBuffer = generateLocalAiImageBuffer(c, seed);
      usedModel = "local";
    }

    fs.writeFileSync(destPath, imgBuffer);

    generatedList.push({
      filename,
      url: `/projects/${encodeURIComponent(projSlug)}/img/${encodeURIComponent(filename)}`,
      shotNumber: shotNum,
      themeId: c.themeId,
      themeLabelFa: c.themeLabelFa,
      modelUsed: usedModel,
      prompt: promptText,
      sizeBytes: imgBuffer.length,
    });
  }

  // Attach images to the slide structure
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
    // Other templates
    if (imageUrls[0] && !slide.image) slide.image = imageUrls[0];
    if (imageUrls[1] && !slide.secondary_photo) slide.secondary_photo = imageUrls[1];
    slide.broll_images = imageUrls;
    slide.bg_blur = 0;
  }

  // Ensure duration matches teleprompter pacing
  if (slide.say && (!slide.duration || Number(slide.duration) < 10)) {
    slide.duration = estimateSpeechDurationSec(slide.say);
  }

  // Save back to YAML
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
 * Expand all slides in the deck with AI-generated images so continuous visuals run throughout the entire project.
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
