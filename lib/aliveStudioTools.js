/**
 * Alive Studio Tools — Pure Deterministic Podcast & Presentation Choreography Helpers
 *
 * Shared cleanly between Node tests/backend and browser ESM editor (`/shared/aliveStudioTools.js`).
 * Zero Math.random, zero network calls, 100% deterministic.
 */

export const DEFAULT_EDITORIAL_MEDIA_CATALOG = [
  {
    url: "/assets/cafe-friends.jpg",
    tags: ["cafe", "coffee", "friends", "table", "social", "phone", "group", "کافه", "دوست", "گفتگو"],
    label: "Café Friends Table",
  },
  {
    url: "/assets/columbia-campus.jpg",
    tags: ["campus", "columbia", "university", "stranger", "walk", "study", "ask", "دانشگاه", "پژوهش"],
    label: "Columbia Campus Walk",
  },
  {
    url: "/assets/couple-dinner.jpg",
    tags: ["dinner", "couple", "invitation", "decline", "invite", "partner", "everyday", "شام", "دعوت"],
    label: "Couple Dinner Invitation",
  },
  {
    url: "/assets/theater-stage.jpg",
    tags: ["theater", "stage", "goffman", "performance", "script", "audience", "backstage", "front", "تئاتر", "صحنه"],
    label: "Theater Front & Back Stage",
  },
  {
    url: "/assets/asch-conformity.jpg",
    tags: ["asch", "conformity", "majority", "experiment", "opponent", "line", "pressure", "rebel", "همنوایی", "آزمایش"],
    label: "Asch Conformity Lab",
  },
  {
    url: "/assets/calm-coffee.jpg",
    tags: ["calm", "boundary", "quiet", "peace", "limit", "independent", "habit", "pause", "مرز", "آرامش", "قهوه"],
    label: "Calm Coffee Boundary",
  },
  {
    url: "/assets/psychology-lab.jpg",
    tags: ["psychology", "research", "lab", "science", "mind", "mental", "brain", "روانشناسی", "آزمایشگاه"],
    label: "Psychology Research Lab",
  },
  {
    url: "/assets/podcast-studio-mic.jpg",
    tags: ["podcast", "mic", "studio", "voice", "host", "audio", "next", "video", "پادکست", "میکروفون"],
    label: "Podcast Studio Mic",
  },
  {
    url: "/assets/archive-newspaper.jpg",
    tags: ["journal", "paper", "article", "news", "history", "source", "quote", "مقاله", "سند"],
    label: "Archival Paper & Journal",
  },
  {
    url: "/assets/tea-ritual.jpg",
    tags: ["tea", "warm", "friendly", "vanilla", "chocolate", "taste", "conversation", "چای"],
    label: "Tea & Warm Conversation",
  },
  {
    url: "/assets/economic-lab.jpg",
    tags: ["economy", "data", "chart", "stat", "bar", "number", "percent", "اقتصاد", "آمار"],
    label: "Behavioral Data Lab",
  },
  {
    url: "/assets/phone-group-chat.jpg",
    tags: ["phone", "message", "chat", "group", "coworker", "text", "notification", "پیام", "موبایل", "گروه"],
    label: "Evening Phone Message",
  },
  {
    url: "/assets/ice-cream-parlor.jpg",
    tags: ["vanilla", "chocolate", "taste", "preference", "flavor", "argument", "سلیقه", "بستنی"],
    label: "Vanilla vs Chocolate Taste",
  },
  {
    url: "/assets/solo-voice-crowd.jpg",
    tags: ["alone", "standing", "crowd", "ally", "partner", "truthful", "unanimous", "majority", "تنها", "جمع"],
    label: "Standing Alone in Light",
  },
  {
    url: "/assets/journal-writing-desk.jpg",
    tags: ["write", "writing", "journal", "value", "idea", "habit", "try", "personal", "نوشتن", "ارزش"],
    label: "Personal Value Journal",
  },
  {
    url: "/assets/ai-glass-reflection.jpg",
    tags: ["ai", "confidence", "independent", "thinking", "future", "next", "technology", "هوش مصنوعی", "آینده"],
    label: "AI Glass Prism & Studio",
  },
  {
    url: "/assets/documentary-film-desk.jpg",
    tags: ["evidence", "archive", "study", "monin", "rebel", "suspect", "research", "documentary", "سند", "پژوهش"],
    label: "Documentary Evidence Desk",
  },
  {
    url: "/assets/podcast-duo-table.jpg",
    tags: ["podcast", "studio", "table", "host", "guest", "conversation", "interview", "episode", "پادکست", "میز", "گفتگو"],
    label: "Podcast Duo Studio Table",
  },
  {
    url: "/assets/coworker-office-pause.jpg",
    tags: ["coworker", "office", "work", "favor", "boss", "colleague", "desk", "request", "همکار", "دفتر", "کار"],
    label: "Coworker Office Favor Pause",
  },
  {
    url: "/assets/gym-campus-stranger.jpg",
    tags: ["gym", "walk", "stranger", "campus", "columbia", "flynn", "lake", "ask", "دانشگاه", "باشگاه"],
    label: "Columbia Campus Gym Walk",
  },
  {
    url: "/assets/suspect-lineup-dossier.jpg",
    tags: ["suspect", "burglary", "biased", "dossier", "case", "file", "monin", "choice", "پرونده", "مظنون"],
    label: "Three Suspects Case Dossier",
  },
  {
    url: "/assets/asch-line-cards.jpg",
    tags: ["asch", "line", "card", "length", "match", "1955", "opponent", "36.8", "خطوط", "کارت", "آزمایش"],
    label: "Asch Line Comparison Cards (1955)",
  },
  {
    url: "/assets/calm-evening-walk.jpg",
    tags: ["calm", "walk", "evening", "independent", "boundary", "peace", "reset", "quiet", "آرامش", "مرزبندی"],
    label: "Calm Evening Sidewalk Walk",
  },
];

function deterministicHash(str) {
  let h = 2166136261 >>> 0;
  const s = String(str || "");
  for (let i = 0; i < s.length; i += 1) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619) >>> 0;
  }
  return h >>> 0;
}

/**
 * Strip teleprompter cues like (pause), [smug], and extra whitespace before counting spoken words.
 */
export function countSpokenWords(sayText) {
  if (!sayText || typeof sayText !== "string") return 0;
  const cleaned = sayText
    .replace(/\[[^\]]+\]/g, " ")
    .replace(/\([^)]+\)/g, " ")
    .trim();
  if (!cleaned) return 0;
  return cleaned.split(/\s+/).filter(Boolean).length;
}

/**
 * Estimate comfortable podcast narration duration in seconds (default 135 WPM + breathing margin).
 */
export function estimateSpeechDurationSec(sayText, wpm = 135) {
  const words = countSpokenWords(sayText);
  if (words === 0) return 8;
  const safeWpm = Math.max(85, Math.min(210, Number(wpm) || 135));
  const raw = (words / safeWpm) * 60 + 2.2;
  return Math.round(Math.max(6, Math.min(54, raw)) * 10) / 10;
}

function slideHasExplicitPhotos(slide) {
  if (!slide || typeof slide !== "object") return false;
  if (slide.bg_image && String(slide.bg_image).trim()) return true;
  if (Array.isArray(slide.broll_images) && slide.broll_images.length > 0) return true;
  if (typeof slide.broll_images === "string" && slide.broll_images.trim()) return true;
  for (const k of [
    "image", "src", "bg_image", "cutaway_image", "evidence_photo", "secondary_photo",
    "a_image", "b_image",
    "photo1", "photo2", "photo3", "photo4", "photo5", "photo6", "before_image", "after_image",
  ]) {
    if (slide[k] && String(slide[k]).trim()) return true;
  }
  if (Array.isArray(slide.events) && slide.events.some((ev) => ev && typeof ev === "object" && String(ev.image || ev.photo || "").trim())) {
    return true;
  }
  if (Array.isArray(slide.cards) && slide.cards.some((c) => c && typeof c === "object" && String(c.image || "").trim())) {
    return true;
  }
  return false;
}

/**
 * Deterministically rank catalog photos against a slide's title, eyebrow, quote, and spoken script.
 */
export function matchEditorialPhotosForSlide(slide, catalog = DEFAULT_EDITORIAL_MEDIA_CATALOG, slideIdx = 0, count = 2) {
  const pool = Array.isArray(catalog) && catalog.length > 0 ? catalog : DEFAULT_EDITORIAL_MEDIA_CATALOG;
  const hay = [
    slide?.eyebrow,
    slide?.title,
    slide?.subtitle,
    slide?.text,
    slide?.quote,
    slide?.finding,
    slide?.authors,
    slide?.say,
  ]
    .filter(Boolean)
    .join(" ")
    .toLowerCase();

  const scored = pool.map((asset, idx) => {
    let score = 0;
    const tags = Array.isArray(asset.tags) ? asset.tags : [];
    for (const tag of tags) {
      if (tag && hay.includes(String(tag).toLowerCase())) {
        score += 3;
      }
    }
    const tieBreaker = (deterministicHash(`${slideIdx}:${asset.url || idx}`) % 1000) / 10000;
    return { url: asset.url, score: score + tieBreaker, idx };
  });

  scored.sort((a, b) => b.score - a.score);
  const want = Math.max(1, Math.min(pool.length, Number(count) || 1));
  const picked = [];
  for (const item of scored) {
    if (item.url && !picked.includes(item.url)) {
      picked.push(item.url);
    }
    if (picked.length >= want) break;
  }
  return picked;
}

/**
 * Apply Slow Cinema Podcast choreography across an entire project (non-destructive clone).
 */
export function applySlowCinemaUpgrade(projectData, opts = {}) {
  const next = JSON.parse(JSON.stringify(projectData || {}));
  next.motionPersonality = opts.motionPersonality || "cinema-podcast";
  next.motionPace = opts.motionPace || "cinema-slow";
  next.transition = opts.transition || "soft-fade";
  next.camera = opts.camera || "live-filming";
  next.particles = opts.particles || "studio-dust";
  next.reading_bar = opts.reading_bar ?? true;
  next.livingStage = Object.assign(
    { bgStyle: "dreamy-bokeh", background: "dreamy-bokeh", intensity: "podcast", microMotion: true, floatMode: "images-only", floatAmplitude: 2, floatSpeed: 0.35 },
    next.livingStage || {},
    { bgStyle: "dreamy-bokeh", background: "dreamy-bokeh", intensity: "podcast" }
  );

  if (Array.isArray(next.slides) && opts.syncSpeech !== false) {
    const wpm = Number(opts.wpm) || 135;
    next.slides = next.slides.map((s) => {
      if (!s || typeof s !== "object") return s;
      const copy = { ...s };
      if (copy.say && String(copy.say).trim()) {
        copy.duration = estimateSpeechDurationSec(copy.say, wpm);
      } else if (!copy.duration || Number(copy.duration) < 8) {
        copy.duration = 9;
      }
      return copy;
    });
  }
  return next;
}

/**
 * Sync every slide's duration strictly to its teleprompter script length so slow animations & sliding photos last for the full explanation.
 */
export function syncAllSlideDurationsToSpeech(projectData, wpm = 135) {
  const next = JSON.parse(JSON.stringify(projectData || {}));
  let updatedCount = 0;
  let totalSec = 0;
  if (Array.isArray(next.slides)) {
    next.slides = next.slides.map((s) => {
      if (!s || typeof s !== "object") return s;
      const copy = { ...s };
      const est = estimateSpeechDurationSec(copy.say, wpm);
      copy.duration = est;
      updatedCount += 1;
      totalSec += est;
      return copy;
    });
  }
  return { data: next, updatedCount, totalSec: Math.round(totalSec * 10) / 10 };
}

/**
 * Auto-illustrate slides with matching editorial single or multi-photo sliding B-Roll backdrops.
 */
export function autoIllustrateDeckWithBRoll(projectData, catalog = DEFAULT_EDITORIAL_MEDIA_CATALOG, opts = {}) {
  const next = JSON.parse(JSON.stringify(projectData || {}));
  const overwrite = Boolean(opts.overwrite);
  const multiPhotoSlides = opts.multiPhoto !== false;
  let illustratedCount = 0;

  if (Array.isArray(next.slides)) {
    next.slides = next.slides.map((s, idx) => {
      if (!s || typeof s !== "object") return s;
      const tpl = String(s.template || "").toLowerCase();
      if (tpl === "cam" || tpl === "podcast_reel" || tpl === "image_gallery" || tpl === "image_full") {
        return s;
      }
      if (!overwrite && slideHasExplicitPhotos(s)) {
        return s;
      }
      const copy = { ...s };
      const wordCount = countSpokenWords(copy.say);
      const wantPhotos = multiPhotoSlides && wordCount >= 32 ? 3 : (multiPhotoSlides && wordCount >= 18 ? 2 : 1);
      const matched = matchEditorialPhotosForSlide(copy, catalog, idx, wantPhotos);
      if (matched.length > 1) {
        copy.broll_images = matched;
        delete copy.bg_image;
        copy.bg_dim = copy.bg_dim ?? 0.66;
        copy.bg_blur = copy.bg_blur ?? 1.8;
      } else if (matched.length === 1) {
        copy.bg_image = matched[0];
        copy.bg_dim = copy.bg_dim ?? 0.64;
        copy.bg_blur = copy.bg_blur ?? 1.5;
      }
      illustratedCount += 1;
      return copy;
    });
  }
  return { data: next, illustratedCount };
}

/**
 * Create a ready-to-insert Podcast Sliding Image Reel (`podcast_reel`) slide preset.
 */
export function createPodcastReelSlidePreset(opts = {}) {
  const isEn = opts.lang === "en";
  const style = ["filmstrip-slide", "split-evidence", "card-deck", "crossfade-kenburns"].includes(opts.reelStyle)
    ? opts.reelStyle
    : "filmstrip-slide";
  const photos = Array.isArray(opts.photos) && opts.photos.length >= 2
    ? opts.photos.slice(0, 6)
    : [
        "/assets/cafe-friends.jpg",
        "/assets/couple-dinner.jpg",
        "/assets/theater-stage.jpg",
        "/assets/calm-coffee.jpg",
      ];

  const defaultCapsEn = [
    "Setting the scene: the quiet moment before anyone speaks",
    "What we expect versus what actually happens in the room",
    "Stepping off the unspoken script changes the energy",
    "Holding a calm boundary without over-explaining",
    "Evidence from everyday conversations",
    "A calm takeaway to try next time",
  ];
  const defaultCapsFa = [
    "صحنهٔ اول: لحظهٔ سکوت قبل از شروع گفتگو",
    "تفاوت تصور ذهنی ما با واکنش واقعی اطرافیان",
    "خارج شدن آرام از نقش و متن نانوشتهٔ جمع",
    "حفظ مرزبندی آرام بدون نیاز به عذرخواهی اضافه",
    "شواهد مستند از گفتگوهای روزمره",
    "نکتهٔ کلیدی برای تجربهٔ بعدی",
  ];
  const caps = Array.isArray(opts.captions) && opts.captions.length > 0
    ? opts.captions
    : (isEn ? defaultCapsEn : defaultCapsFa);

  const slide = {
    template: "podcast_reel",
    eyebrow: opts.eyebrow || (isEn ? "PODCAST VISUAL REEL" : "ریل تصویری پادکست"),
    title: opts.title || (isEn ? "Visualizing the *Story* Step by Step" : "روایت تصویری *قدم‌به‌قدم*"),
    reel_style: style,
    layout: opts.layout || "SCAM",
    duration: Number(opts.duration) || Math.max(16, photos.length * 4.8),
    reading_bar: true,
    say: opts.say || (
      isEn
        ? "As we walk through each frame, notice how the story shifts from initial tension to calm clarity—giving your audience a living visual anchor while you speak."
        : "در حالی که تصاویر یکی پس از دیگری با آرامش لغزش می‌کنند، مخاطب همزمان با روایت شما وارد فضای زنده و مستند داستان می‌شود."
    ),
  };

  photos.forEach((src, i) => {
    slide[`photo${i + 1}`] = src;
    slide[`caption${i + 1}`] = caps[i] || "";
  });

  return slide;
}

/**
 * Create a ready-to-insert Documentary Evidence (`docu_evidence`) slide preset.
 */
export function createDocuEvidenceSlidePreset(opts = {}) {
  const isEn = opts.lang === "en";
  return {
    template: "docu_evidence",
    eyebrow: opts.eyebrow || (isEn ? "DOCUMENTARY EVIDENCE · ARCHIVE" : "پرونده و سند مستند"),
    title: opts.title || (isEn ? "Inside the *Key* Evidence" : "نگاهی دقیق به *شواهد کلیدی*"),
    quote: opts.quote || (
      isEn
        ? "One quiet decision can shift the entire room — because people read a refusal as a ==mirror== of their own choice."
        : "یک تصمیم آرام می‌تواند فضای کل جمع را تغییر دهد — چون دیگران آن را ==آینهٔ انتخاب خودشان== می‌بینند."
    ),
    evidence_photo: opts.evidencePhoto || "/assets/documentary-film-desk.jpg",
    photo_caption: opts.photoCaption || (
      isEn
        ? "Archival research notes & documentary evidence desk"
        : "اسناد و یادداشت‌های پژوهشی مستند"
    ),
    secondary_photo: opts.secondaryPhoto || "/assets/journal-writing-desk.jpg",
    stat_value: opts.statValue || (isEn ? "3 Forces" : "۳ عامل"),
    stat_label: opts.statLabel || (isEn ? "Backed by peer-reviewed studies" : "بر پایه پژوهش‌های معتبر"),
    finding_points: opts.findingPoints || (
      isEn
        ? "Anticipated awkwardness is bigger in our own head\nExpected moral judgment creates defensive tension\nOne truthful ally cuts conformity pressure sharply"
        : "اضطراب ذهنی ما از واکنش واقعی جمع بزرگ‌تر است\nاحساس قضاوت ضمنی تنش پنهان ایجاد می‌کند\nوجود حتی یک هم‌صدا فشار جمع را می‌شکند"
    ),
    source: opts.source || (isEn ? "Editorial Documentary Synthesis" : "سنتز مستند و پژوهشی"),
    layout: opts.layout || "SCAM",
    duration: Number(opts.duration) || 22,
    reading_bar: true,
    film_grain: true,
    luxury_sheen: true,
    say: opts.say || (
      isEn
        ? "Put the archival evidence side by side, and a clear pattern emerges. Even when nobody raises their voice, three quiet psychological forces shape how a single no lands in the room."
        : "وقتی اسناد و یافته‌ها را کنار هم می‌گذاریم، الگوی روشنی آشکار می‌شود؛ حتی بدون بالا بردن صدا، سه نیروی روانی نامرئی فضا را شکل می‌دهند."
    ),
  };
}

/**
 * Create a ready-to-insert YouTube Podcast Topic (`podcast_topic`) slide preset.
 */
export function createPodcastTopicSlidePreset(opts = {}) {
  const isEn = opts.lang !== "fa";
  const style = ["split-frame", "backdrop-quote", "chapter-beat"].includes(opts.podcastStyle)
    ? opts.podcastStyle
    : "split-frame";
  const base = {
    template: "podcast_topic",
    podcast_style: style,
    eyebrow: opts.eyebrow || (isEn ? "EPISODE 01 · TOPIC BREAKDOWN" : "اپیزود ۱ · بحث اصلی"),
    episode: opts.episode || (isEn ? "EP 01" : "قسمت ۱"),
    title: opts.title || (isEn ? "Why a *Quiet* Boundary Changes the Room" : "چرا یک *مرزبندی آرام* فضای جمع را عوض می‌کند"),
    subtitle: opts.subtitle || (
      isEn
        ? "What behavioral research shows about everyday refusals — and why we brace for fallout that rarely arrives."
        : "یافته‌های پژوهش‌های رفتاری درباره نه گفتن روزمره و انتظار ذهنی ما از واکنش جمع."
    ),
    image: opts.image || "/assets/podcast-studio-mic.jpg",
    image_caption: opts.imageCaption || (
      isEn ? "Scene 01 · Studio breakdown — calm delivery without over-explaining" : "صحنه ۱ · تحلیل استودیویی — بیان آرام بدون توضیح اضافه"
    ),
    secondary_photo: opts.secondaryPhoto || "/assets/cafe-friends.jpg",
    caption2: opts.caption2 || (
      isEn ? "Scene 02 · Real-world table — expected awkwardness vs. actual reaction" : "صحنه ۲ · فضای واقعی گفتگو — تفاوت انتظار ذهنی با واکنش جمع"
    ),
    photo3: opts.photo3 || "/assets/calm-coffee.jpg",
    caption3: opts.caption3 || (
      isEn ? "Scene 03 · Holding a steady personal limit as the room resets" : "صحنه ۳ · حفظ مرزبندی آرام تا بازگشت تعادل به گفتگو"
    ),
    photo4: opts.photo4 || "/assets/podcast-duo-table.jpg",
    caption4: opts.caption4 || (
      isEn ? "Scene 04 · Two-host studio synthesis — clear boundary without friction" : "صحنه ۴ · جمع‌بندی استودیویی — مرزبندی شفاف بدون تنش"
    ),
    layout: opts.layout || "SCAM",
    duration: Number(opts.duration) || 18,
    reading_bar: true,
    say: opts.say || (
      isEn
        ? "When you step back and compare what we fear with what people actually feel, a quiet refusal is far calmer than the story inside our head."
        : "وقتی ترس ذهنی خودمان را با واکنش واقعی اطرافیان مقایسه می‌کنیم، می‌بینیم نه گفتن آرام بسیار کم‌تنش‌تر از تصور ماست."
    ),
  };
  if (style === "chapter-beat") {
    base.prefix = opts.prefix || (isEn ? "PART " : "بخش ");
    base.number = opts.number || "01";
  } else if (style === "backdrop-quote") {
    base.quote = opts.quote || (
      isEn
        ? "A personal boundary tells people what you won't do. A principled refusal can make people question what they're doing."
        : "مرزبندی شخصی مرز شما را نشان می‌دهد، اما نه اصولی می‌تواند رفتار جمع را به چالش بکشد."
    );
    base.stat_value = opts.statValue || "77%";
    base.stat_label = opts.statLabel || (
      isEn ? "Said yes to an unwanted invite out of fear of declining" : "به‌خاطر ترس از نه گفتن، دعوت ناخواسته را پذیرفته‌اند"
    );
  } else {
    base.points = opts.points || (
      isEn
        ? "Expectation gap: Decliners brace for anger that inviters rarely report\nPersonal limit vs. verdict: Framing matters as much as tone\nOne truthful ally breaks the illusion of a unanimous room"
        : "شکاف انتظار: ما واکنش تندتری نسبت به واقعیت پیش‌بینی می‌کنیم\nتفاوت سلیقه شخصی و موضع اصولی در لحن گفتگو\nیک همراه هم‌صدا فشار جمع را به‌شدت کاهش می‌دهد"
    );
  }
  return base;
}

function splitSlidePointsForCaptions(raw) {
  if (!raw) return [];
  const items = Array.isArray(raw) ? raw : String(raw).split(/\r?\n/);
  return items
    .map((line) => String(line || "").replace(/^\s*[-*•]\s*/, "").replace(/[*~=_]/g, "").trim())
    .filter(Boolean);
}

/**
 * Deterministically enrich podcast, study, documentary, question, and stat slides with 3–4 related story photos
 * (`image`/`evidence_photo`, `secondary_photo`, `photo3`, `photo4`) and beat-synchronized captions.
 */
export function autoEnrichSlidesWithMultiPhotoSequences(projectData, catalog = DEFAULT_EDITORIAL_MEDIA_CATALOG, opts = {}) {
  const next = JSON.parse(JSON.stringify(projectData || {}));
  const overwrite = Boolean(opts.overwrite);
  const targetTemplates = new Set(["podcast_topic", "study_card", "docu_evidence", "podcast_question", "stat_bars"]);
  let enrichedCount = 0;

  if (Array.isArray(next.slides)) {
    next.slides = next.slides.map((s, idx) => {
      if (!s || typeof s !== "object") return s;
      const tpl = String(s.template || "").toLowerCase();
      if (!targetTemplates.has(tpl)) return s;

      const copy = { ...s };
      const primaryKey = tpl === "docu_evidence" ? "evidence_photo" : "image";
      const primaryCapKey = tpl === "docu_evidence" ? "photo_caption" : "image_caption";
      const matched = matchEditorialPhotosForSlide(copy, catalog, idx, 4);

      const used = new Set();
      const pickNextPhoto = () => {
        for (const candidate of matched) {
          if (candidate && !used.has(candidate)) {
            used.add(candidate);
            return candidate;
          }
        }
        return matched[0] || "/assets/podcast-studio-mic.jpg";
      };

      if (copy[primaryKey] && !overwrite) {
        used.add(String(copy[primaryKey]).trim());
      } else {
        copy[primaryKey] = pickNextPhoto();
      }

      if (copy.secondary_photo && !overwrite) {
        used.add(String(copy.secondary_photo).trim());
      } else {
        copy.secondary_photo = pickNextPhoto();
      }

      if (copy.photo3 && !overwrite) {
        used.add(String(copy.photo3).trim());
      } else {
        copy.photo3 = pickNextPhoto();
      }

      if (copy.photo4 && !overwrite) {
        used.add(String(copy.photo4).trim());
      } else {
        copy.photo4 = pickNextPhoto();
      }

      const pointCaps = splitSlidePointsForCaptions(copy.points || copy.finding_points || copy.items);
      const cleanTitle = String(copy.title || copy.finding || copy.eyebrow || "")
        .replace(/[*~=_]/g, "")
        .replace(/\s+/g, " ")
        .trim();

      if (!copy[primaryCapKey]) {
        copy[primaryCapKey] = pointCaps[0] || cleanTitle.slice(0, 84) || "Scene 01 · Visual context";
      }
      if (!copy.caption2) {
        copy.caption2 = pointCaps[1] || String(copy.subtitle || copy.caveat || copy.quote || cleanTitle).replace(/[*~=_]/g, "").trim().slice(0, 84) || "Scene 02 · Behavioral evidence";
      }
      if (!copy.caption3) {
        copy.caption3 = pointCaps[2] || String(copy.source || copy.quote || cleanTitle).replace(/[*~=_]/g, "").trim().slice(0, 84) || "Scene 03 · Key takeaway";
      }
      if (!copy.caption4) {
        copy.caption4 = pointCaps[3] || String(copy.takeaway || copy.source || cleanTitle).replace(/[*~=_]/g, "").trim().slice(0, 84) || "Scene 04 · Studio synthesis";
      }

      enrichedCount += 1;
      return copy;
    });
  }

  return { data: next, enrichedCount };
}

/**
 * Apply the full Luxury YouTuber Broadcast Suite to a project (non-destructive clone):
 * Slow Cinema pacing + 35mm film grain + luxury gold sheen + top chapter breadcrumb rail +
 * bottom reading bar + multi-photo B-Roll + multi-photo story sequences + strategic SCAM-safe floating B-Roll cutaways + speech sync.
 */
export function applyLuxuryYouTuberPolish(projectData, catalog = DEFAULT_EDITORIAL_MEDIA_CATALOG, opts = {}) {
  let next = applySlowCinemaUpgrade(projectData, {
    motionPersonality: opts.motionPersonality || "cinema-podcast",
    motionPace: opts.motionPace || "slow-step",
    transition: opts.transition || "soft-fade",
    camera: opts.camera || "live-filming",
    particles: opts.particles || "studio-dust",
    reading_bar: true,
    syncSpeech: opts.syncSpeech !== false,
    wpm: opts.wpm || 135,
  });

  next.film_grain = true;
  next.luxury_sheen = true;
  next.chapter_bar = true;
  next.reading_bar = true;

  const illustrated = autoIllustrateDeckWithBRoll(next, catalog, {
    overwrite: Boolean(opts.overwriteImages),
    multiPhoto: true,
  });
  next = illustrated.data;

  const multiSeq = autoEnrichSlidesWithMultiPhotoSequences(next, catalog, {
    overwrite: Boolean(opts.overwriteImages),
  });
  next = multiSeq.data;

  let cutawayAdded = 0;
  if (Array.isArray(next.slides)) {
    next.slides = next.slides.map((s, idx) => {
      if (!s || typeof s !== "object") return s;
      const copy = { ...s };
      const tpl = String(copy.template || "").toLowerCase();
      const canHaveCutaway = ![
        "cam", "podcast_reel", "docu_evidence", "image_full", "image_gallery", "chapter_card", "title_card",
      ].includes(tpl);
      const words = countSpokenWords(copy.say);
      if (canHaveCutaway && !copy.cutaway_image && (words >= 24 || Number(copy.duration) >= 18)) {
        const picked = matchEditorialPhotosForSlide(copy, catalog, idx + 7, 2);
        const bgRef = String(copy.bg_image || (Array.isArray(copy.broll_images) ? copy.broll_images[0] : "") || "");
        const candidate = picked.find((u) => u !== bgRef) || picked[0];
        if (candidate) {
          copy.cutaway_image = candidate;
          if (!copy.cutaway_caption) {
            const cleanTitle = String(copy.eyebrow || copy.title || "")
              .replace(/[*~=_]/g, "")
              .replace(/\s+/g, " ")
              .trim();
            if (cleanTitle) copy.cutaway_caption = cleanTitle.slice(0, 64);
          }
          cutawayAdded += 1;
        }
      }
      return copy;
    });
  }

  return {
    data: next,
    illustratedCount: illustrated.illustratedCount,
    multiPhotoEnrichedCount: multiSeq.enrichedCount,
    cutawayAdded,
  };
}

function formatTimestampMMSS(totalSeconds) {
  const sec = Math.max(0, Math.floor(Number(totalSeconds) || 0));
  const hrs = Math.floor(sec / 3600);
  const mins = Math.floor((sec % 3600) / 60);
  const rem = sec % 60;
  const mm = String(mins).padStart(hrs > 0 ? 2 : 2, "0");
  const ss = String(rem).padStart(2, "0");
  return hrs > 0 ? `${hrs}:${mm}:${ss}` : `${mm}:${ss}`;
}

/**
 * Generate clean copy-pasteable YouTube Description Chapters (00:00 ...) deterministically from project slides.
 */
export function generateYouTubeChapters(projectData) {
  const slides = Array.isArray(projectData?.slides) ? projectData.slides : [];
  if (!slides.length) return { chapters: [], text: "" };

  const chapters = [];
  let cursorSec = 0;
  let lastAct = null;

  slides.forEach((s, idx) => {
    if (!s || typeof s !== "object") return;
    const dur = Math.max(4, Number(s.duration) || estimateSpeechDurationSec(s.say));
    const act = s.act ?? null;
    const tpl = String(s.template || "").toLowerCase();
    const isBoundary = idx === 0
      || tpl === "chapter_card"
      || tpl === "section_break"
      || (act !== null && act !== lastAct);

    if (isBoundary) {
      const rawLabel = s.chapter_title || s.title || s.eyebrow || `Part ${chapters.length + 1}`;
      const cleanLabel = String(rawLabel)
        .replace(/==|\*\*|\*|__|~~/g, "")
        .replace(/\s+/g, " ")
        .trim()
        .slice(0, 72);
      const ts = formatTimestampMMSS(idx === 0 ? 0 : cursorSec);
      const prev = chapters[chapters.length - 1];
      if (!prev || prev.startSec !== Math.floor(cursorSec) || idx === 0) {
        chapters.push({
          index: chapters.length + 1,
          slideIndex: idx,
          startSec: idx === 0 ? 0 : Math.floor(cursorSec),
          timestamp: ts,
          title: cleanLabel || `Chapter ${chapters.length + 1}`,
          act,
        });
      }
      lastAct = act;
    }
    cursorSec += dur;
  });

  const text = chapters.map((c) => `${c.timestamp} ${c.title}`).join("\n");
  return { chapters, text, totalSec: Math.round(cursorSec) };
}

export function collectSlideStoryPhotosList(slide) {
  if (!slide || typeof slide !== "object") return [];
  const seen = new Set();
  const out = [];
  const pushUrl = (raw) => {
    const val = String(raw || "").trim();
    if (val && !seen.has(val)) {
      seen.add(val);
      out.push(val);
    }
  };
  for (const k of ["photo", "image", "evidence_photo", "photo1", "secondary_photo", "photo2", "photo3", "photo4", "photo5", "photo6", "cutaway_image"]) {
    pushUrl(slide[k]);
  }
  if (Array.isArray(slide.broll_images)) {
    slide.broll_images.forEach(pushUrl);
  } else if (typeof slide.broll_images === "string" && slide.broll_images.trim()) {
    slide.broll_images.split(/\r?\n|,/).forEach(pushUrl);
  }
  pushUrl(slide.bg_image);
  return out;
}

function countSlideStoryPhotos(slide) {
  return collectSlideStoryPhotosList(slide).length;
}

/**
 * Compute real, transparent deck readiness & visual richness metrics for the Alive Studio panel.
 */
export function computeDeckAliveReport(projectData) {
  const slides = Array.isArray(projectData?.slides) ? projectData.slides : [];
  const totalSlides = slides.length;
  let withPhotos = 0;
  let multiPhotoReels = 0;
  let cutawayCount = 0;
  let withSay = 0;
  let totalWords = 0;
  let totalDurationSec = 0;

  let viralVideoScenes = 0;
  for (const s of slides) {
    if (!s || typeof s !== "object") continue;
    if (slideHasExplicitPhotos(s)) withPhotos += 1;
    if (s.cutaway_image && String(s.cutaway_image).trim()) cutawayCount += 1;
    const isMultiBroll = Array.isArray(s.broll_images)
      ? s.broll_images.length >= 2
      : (typeof s.broll_images === "string" && s.broll_images.split(/\r?\n|,/).filter((x) => x.trim()).length >= 2);
    const hasMultiStoryPhotos = countSlideStoryPhotos(s) >= 2;
    if (s.template === "podcast_video" || s.template === "podcast_reel") {
      viralVideoScenes += 1;
    }
    if (s.template === "podcast_video" || s.template === "podcast_reel" || s.template === "docu_evidence" || s.template === "image_gallery" || isMultiBroll || hasMultiStoryPhotos) {
      multiPhotoReels += 1;
    }
    const words = countSpokenWords(s.say);
    if (words > 0) {
      withSay += 1;
      totalWords += words;
    }
    totalDurationSec += Number(s.duration) || estimateSpeechDurationSec(s.say);
  }

  const photoPct = totalSlides > 0 ? Math.round((withPhotos / totalSlides) * 100) : 0;
  const sayPct = totalSlides > 0 ? Math.round((withSay / totalSlides) * 100) : 0;
  const slowActive = ["cinema-podcast", "podcast-story", "explainer-slow", "viral-documentary", "documentary-calm"].includes(
    String(projectData?.motionPersonality || "").toLowerCase()
  ) || ["cinema-slow", "ultra-slow", "slow-step"].includes(
    String(projectData?.motionPace || "").toLowerCase()
  );

  const firstSlide = slides[0] || {};
  const openingDurationSec = Math.round(Number(firstSlide.duration) || estimateSpeechDurationSec(firstSlide.say));
  const openText = `${firstSlide.title || ""} ${firstSlide.subtitle || ""} ${firstSlide.say || ""}`.toLowerCase();
  const hasEarlyRealityHook = totalSlides > 0
    && openingDurationSec <= 18
    && /(\?|؟|\byou\b|\byour\b|شما|روزمره|زندگی|دوست|همکار|پیشنهاد|دعوت|چرا)/i.test(openText);
  const tailText = slides.slice(-2).map((s) => `${s?.cta || ""} ${s?.next_video_title || ""} ${s?.say || ""}`).join(" ").toLowerCase();
  const hasClosingCommentTease = /(\?|؟|comment|کامنت|نظر|بنویسید)/i.test(tailText)
    && /(next|up next|بعدی|ادامه|قسمت)/i.test(tailText);

  return {
    totalSlides,
    withPhotos,
    photoPct,
    multiPhotoReels,
    viralVideoScenes,
    cutawayCount,
    withSay,
    sayPct,
    totalWords,
    totalDurationSec: Math.round(totalDurationSec),
    openingDurationSec,
    hasEarlyRealityHook,
    hasClosingCommentTease,
    slowActive,
    readingBarEnabled: Boolean(projectData?.reading_bar),
    filmGrainEnabled: Boolean(projectData?.film_grain),
    luxurySheenEnabled: Boolean(projectData?.luxury_sheen),
    chapterBarEnabled: Boolean(projectData?.chapter_bar),
    cameraMode: projectData?.camera || "none",
  };
}

export const YOUTUBE_CHANNEL_LOOKS = [
  {
    id: "vox-documentary",
    labelFa: "مستند سردبیری Vox / Harris",
    labelEn: "Vox / Harris Documentary",
    theme: "vox-documentary",
    motionPersonality: "cinema-podcast",
    motionPace: "slow-step",
    transition: "soft-fade",
    camera: "live-filming",
    particles: "studio-dust",
    surfaceStyle: "editorial",
    stageFrame: "vignette-soft",
    film_grain: true,
    luxury_sheen: true,
    chapter_bar: true,
    reading_bar: true,
    livingStage: {
      bgStyle: "dreamy-bokeh",
      background: "dreamy-bokeh",
      intensity: "podcast",
      microMotion: true,
      floatMode: "images-only",
      floatStyle: "silk-glide",
      floatAmplitude: 2,
      floatSpeed: 0.30,
    },
  },
  {
    id: "magnates-noir",
    labelFa: "سینمای تاریک MagnatesMedia",
    labelEn: "MagnatesMedia Cinema Noir",
    theme: "magnates-noir",
    motionPersonality: "viral-documentary",
    motionPace: "cinema-slow",
    transition: "curtain-rtl",
    camera: "live-filming",
    particles: "studio-dust",
    surfaceStyle: "elevated",
    stageFrame: "cinema-letterbox",
    film_grain: true,
    luxury_sheen: true,
    chapter_bar: true,
    reading_bar: true,
    livingStage: {
      bgStyle: "studio-mix",
      background: "studio-mix",
      intensity: "podcast",
      microMotion: true,
      floatMode: "images-only",
      floatStyle: "silk-glide",
      floatAmplitude: 2,
      floatSpeed: 0.28,
    },
  },
  {
    id: "ali-minimal",
    labelFa: "استودیوی گرم و مینیمال",
    labelEn: "Ali Abdaal Warm Minimal",
    theme: "ali-productivity",
    motionPersonality: "editorial",
    motionPace: "relaxed",
    transition: "soft-fade",
    camera: "gentle-push",
    particles: "none",
    surfaceStyle: "glass",
    stageFrame: "none",
    film_grain: false,
    luxury_sheen: true,
    chapter_bar: true,
    reading_bar: true,
    livingStage: {
      bgStyle: "editorial-blur",
      background: "editorial-blur",
      intensity: "subtle",
      microMotion: true,
      floatMode: "images-only",
      floatStyle: "silk-glide",
      floatAmplitude: 1.5,
      floatSpeed: 0.26,
    },
  },
  {
    id: "kurzgesagt-cosmos",
    labelFa: "توضیحی کیهانی Kurzgesagt",
    labelEn: "Kurzgesagt Explainer",
    theme: "kurzgesagt-cosmos",
    motionPersonality: "explainer-slow",
    motionPace: "slow-step",
    transition: "iris-rise",
    camera: "live-filming",
    particles: "studio-dust",
    surfaceStyle: "elevated",
    stageFrame: "none",
    film_grain: false,
    luxury_sheen: true,
    chapter_bar: true,
    reading_bar: true,
    livingStage: {
      bgStyle: "aurora",
      background: "aurora",
      intensity: "rich",
      microMotion: true,
      floatMode: "images-only",
      floatStyle: "silk-glide",
      floatAmplitude: 2,
      floatSpeed: 0.32,
    },
  },
];

/**
 * Apply a coordinated YouTube Channel Broadcast Look (theme, surface, frame, grain, sheen, pacing, living stage) non-destructively.
 */
export function applyYouTubeChannelLook(projectData, lookId, opts = {}) {
  const next = JSON.parse(JSON.stringify(projectData || {}));
  const look = YOUTUBE_CHANNEL_LOOKS.find((l) => l.id === lookId) || YOUTUBE_CHANNEL_LOOKS[0];

  if (!opts.preserveTheme) next.theme = look.theme;
  next.motionPersonality = look.motionPersonality;
  next.motionPace = look.motionPace;
  next.transition = look.transition;
  next.camera = look.camera;
  next.particles = look.particles;
  next.surfaceStyle = look.surfaceStyle;
  if (look.stageFrame && look.stageFrame !== "none") next.stageFrame = look.stageFrame;
  else delete next.stageFrame;
  next.film_grain = Boolean(look.film_grain);
  next.luxury_sheen = Boolean(look.luxury_sheen);
  next.chapter_bar = Boolean(look.chapter_bar);
  next.reading_bar = Boolean(look.reading_bar);
  next.livingStage = Object.assign({}, next.livingStage || {}, look.livingStage);

  if (opts.withLowerThirds !== false) {
    const ltRes = applyHostLowerThirdsToDeck(next, opts);
    return { data: ltRes.data, look, lowerThirdCount: ltRes.count };
  }
  return { data: next, look, lowerThirdCount: 0 };
}

/**
 * Toggle or stamp broadcast host lower-third overlays onto Slide 1 and Act/Chapter opener slides.
 */
export function applyHostLowerThirdsToDeck(projectData, opts = {}) {
  const next = JSON.parse(JSON.stringify(projectData || {}));
  const slides = Array.isArray(next.slides) ? next.slides : [];
  if (opts.enabled === false) {
    next.slides = slides.map((s) => {
      if (!s || typeof s !== "object") return s;
      const copy = { ...s };
      delete copy.lower_third;
      delete copy.lowerThird;
      return copy;
    });
    return { data: next, count: 0, enabled: false };
  }

  const prevPod = (next.podcast && typeof next.podcast === "object") ? next.podcast : {};
  const host = String(opts.host || prevPod.host || "").trim();
  const show = String(opts.show || opts.showTitle || prevPod.show || prevPod.showTitle || "").trim();
  if (host || show) {
    next.podcast = {
      ...prevPod,
      ...(host ? { host } : {}),
      ...(show ? { show, showTitle: show } : {}),
    };
  }

  let count = 0;
  let lastAct = null;
  next.slides = slides.map((s, idx) => {
    if (!s || typeof s !== "object") return s;
    const copy = { ...s };
    const tpl = String(copy.template || "").toLowerCase();
    const actChanged = copy.act !== undefined && copy.act !== null && copy.act !== lastAct;
    if (copy.act !== undefined && copy.act !== null) lastAct = copy.act;

    const isOpener = idx === 0 || tpl === "chapter_card" || (actChanged && idx > 0);
    if (isOpener && tpl !== "cam" && tpl !== "podcast_end") {
      copy.lower_third = opts.lowerThirdConfig ? { ...opts.lowerThirdConfig } : true;
      count += 1;
    }
    return copy;
  });

  return { data: next, count, enabled: true };
}

/**
 * Create a high-retention Viral Cold-Open Hook slide preset with lower-third & B-Roll motion.
 */
export function createViralHookSlidePreset(opts = {}) {
  const isEn = opts.lang === "en";
  return {
    template: "title_card",
    eyebrow: opts.eyebrow || (isEn ? "00:00 HOOK · YOUR EVERYDAY MOMENT" : "قلاب ۱۵ ثانیه اول · زندگی روزمره"),
    chapter_title: opts.chapterTitle || (isEn ? "Cold Open · Why This Matters Today" : "قلاب آغازین · ربط مستقیم به زندگی روزمره"),
    title: opts.title || (isEn
      ? "The *Five-Second* Moment You Feel Every Week"
      : "لحظهٔ *پنج ثانیه‌ای* که در گفتگوهای روزمره تجربه می‌کنید"),
    subtitle: opts.subtitle || (isEn
      ? "Connect the story straight to everyday work, friends, and boundaries in the first 12 seconds"
      : "پیوند مستقیم داستان شروع با چالش واقعی کار، دوستان و مرزبندی در ۱۵ ثانیهٔ نخست"),
    broll_images: Array.isArray(opts.brollImages) && opts.brollImages.length > 0
      ? opts.brollImages
      : ["/assets/cafe-friends.jpg", "/assets/solo-voice-crowd.jpg"],
    bg_dim: 0.64,
    bg_blur: 1.4,
    duration: Number(opts.duration) || 13,
    layout: opts.layout || "SCAM",
    lower_third: true,
    film_grain: true,
    luxury_sheen: true,
    reading_bar: true,
    say: opts.say || (isEn
      ? "If you've ever said yes to a pushy friend or coworker just to avoid five awkward seconds, this breaks down why it happens—and how one calm phrase stops it."
      : "اگر تا حالا فقط برای فرار از چند ثانیه سکوت معذب‌کننده به یک دوست یا همکار بله گفته‌اید، این اپیزود دقیقاً نشان می‌دهد چرا این اتفاق می‌افتد و چطور آرام متوقفش کنید."),
  };
}

/**
 * Create an editorial Broadcast End-Screen & Subscribe CTA slide (`podcast_end`).
 */
export function createEndScreenCtaSlidePreset(opts = {}) {
  const isEn = opts.lang === "en";
  const showName = String(opts.show || opts.showTitle || "").trim();
  const hostName = String(opts.host || "").trim();
  const creditSub = showName && hostName
    ? `${showName} · Hosted by ${hostName}`
    : (showName || (isEn ? "New deep-dive essays every week" : "اپیزودهای تحلیلی جدید هر هفته"));

  return {
    template: "podcast_end",
    eyebrow: opts.eyebrow || (isEn ? "CONTINUE THE CONVERSATION" : "ادامهٔ گفتگو و همراهی"),
    chapter_title: opts.chapterTitle || (isEn ? "Outro & Next Episode" : "جمع‌بندی و اپیزود بعدی"),
    title: opts.title || (isEn
      ? "What Will Your *Next* Quiet Boundary Be?"
      : "مرزبندی *بعدی* شما در کجا خواهد بود؟"),
    subtitle: opts.subtitle || creditSub,
    next_video_label: isEn ? "01 · UP NEXT" : "۰۱ · ویدیوی بعدی",
    next_video_title: opts.nextVideoTitle || (isEn
      ? "AI Confidence vs. Independent Thinking"
      : "اعتماد کاذب هوش مصنوعی و تفکر مستقل"),
    next_video_meta: isEn ? "Watch the follow-up essay" : "تماشای قسمت بعدی همین مجموعه",
    prev_video_label: isEn ? "02 · SERIES ARCHIVE" : "۰۲ · آرشیو مجموعه",
    prev_video_title: opts.prevVideoTitle || (isEn
      ? "Full Behavioral Psychology Playlist"
      : "فهرست کامل اپیزودهای روان‌شناسی اجتماعی"),
    prev_video_meta: isEn ? "Sources & reading notes" : "فهرست منابع و یادداشت‌ها",
    cta: opts.cta || (isEn
      ? "Subscribe & Drop Your Story in the Comments"
      : "عضویت در کانال و نوشتن تجربهٔ شما در کامنت‌ها"),
    broll_images: ["/assets/podcast-studio-mic.jpg", "/assets/ai-glass-reflection.jpg"],
    bg_dim: 0.72,
    bg_blur: 1.8,
    duration: Number(opts.duration) || 15,
    layout: opts.layout || "SCAM",
    film_grain: true,
    luxury_sheen: true,
    reading_bar: true,
    say: opts.say || (isEn
      ? "If this episode gave you a calmer way to think about boundaries, subscribe for the next essay and tell me in the comments when you held a quiet no."
      : "اگر این اپیزود نگاه تازه‌ای به مرزبندی آرام به شما داد، حتماً کانال را سابسکرایب کنید و در کامنت‌ها تجربهٔ خودتان را بنویسید."),
  };
}

/**
 * Create a ready-to-insert Full-Screen Viral YouTube Podcast Video (`podcast_video`) scene preset.
 */
export function createPodcastVideoSlidePreset(opts = {}) {
  const isEn = opts.lang === "en";
  const videoStyle = opts.videoStyle || "cinema-broll";
  return {
    template: "podcast_video",
    video_style: videoStyle,
    eyebrow: opts.eyebrow || (isEn ? "VIRAL PODCAST SCENE · 4 CAMERA SHOTS" : "سکانس ویدیویی پادکست · ۴ شات تمام‌صفحه"),
    episode: opts.episode || "EP 01",
    title: opts.title || (isEn
      ? "Why Quietly Saying *\"No\"* Freezes the Room"
      : "چرا یک *«نه»* آرام فضای جمع را متوقف می‌کند؟"),
    subtitle: opts.subtitle || (isEn
      ? "Turning down a friend, coworker, or dinner invite with one calm sentence — and why those five seconds feel so heavy."
      : "رد کردن محترمانه دعوت یک دوست یا درخواست همکار با یک جمله آرام — و راز سنگینی آن پنج ثانیه سکوت."),
    ...(videoStyle === "stat-super" ? {
      stat_value: opts.statValue || "77%",
      stat_label: opts.statLabel || (isEn
        ? "Accepted an unwanted invite just to avoid the awkward pause"
        : "پاسخ مثبت به دعوت ناخواسته فقط برای فرار از سکوت معذب‌کننده"),
    } : {}),
    image: opts.image || "/assets/cafe-friends.jpg",
    image_caption: isEn ? "SHOT 01 · Turning down a friend or group invite at the table" : "شات ۰۱ · لحظهٔ طرح دعوت در جمع دوستان",
    secondary_photo: opts.secondaryPhoto || "/assets/coworker-office-pause.jpg",
    caption2: isEn ? "SHOT 02 · A last-minute favor at work — holding a calm boundary" : "شات ۰۲ · درخواست لحظه آخری در محیط کار",
    photo3: opts.photo3 || "/assets/couple-dinner.jpg",
    caption3: isEn ? "SHOT 03 · Five quiet seconds where someone checks their phone" : "شات ۰۳ · مکث پنج ثانیه‌ای پشت میز",
    photo4: opts.photo4 || "/assets/podcast-duo-table.jpg",
    caption4: isEn ? "SHOT 04 · Three hidden behavioral forces explain the tension" : "شات ۰۴ · جمع‌بندی روان‌شناختی در استودیو",
    source: opts.source || (isEn ? "Journal of Personality and Social Psychology · 2023" : "پژوهش روان‌شناسی اجتماعی · ۲۰۲۳"),
    bg_blur: 0,
    hide_captions: true,
    duration: Number(opts.duration) || 16,
    layout: opts.layout || "SCAM",
    film_grain: true,
    reading_bar: true,
    say: opts.say || (isEn
      ? "Think about the last time you turned someone down. A friend invites you out, or a coworker asks for a last-minute favor, and you just calmly say, I'm good, thanks. Why do the next five seconds feel so weirdly tense?"
      : "به آخرین باری فکر کنید که دعوت کسی را رد کردید. دوستی شما را دعوت می‌کند یا همکاری درخواستی دارد و شما آرام می‌گویید ممنون، ترجیح می‌دهم نیایم. چرا پنج ثانیه بعدی این‌قدر سنگین می‌گذرد؟"),
  };
}

/**
 * Convert an entire presentation-style slide deck into a 100% Full-Screen Viral YouTube Podcast Video (`podcast_video`).
 * Replaces boxed presentation cards/tables/bullets with full-bleed 1920x1080 4-shot documentary footage,
 * minimal title anchor, zero captions, and zero-to-N count-up stat supers.
 */
export function convertDeckToViralPodcastVideo(projectData, catalog = DEFAULT_EDITORIAL_MEDIA_CATALOG, opts = {}) {
  const polished = applyLuxuryYouTuberPolish(projectData, catalog, {
    overwriteImages: Boolean(opts.overwriteImages),
  });
  const next = polished.data;
  const preserveReels = opts.preserveReels !== false;

  let convertedCount = 0;
  if (Array.isArray(next.slides)) {
    next.slides = next.slides.map((s, idx) => {
      if (!s || typeof s !== "object") return s;
      const copy = { ...s };
      const tpl = String(copy.template || "").trim().toLowerCase();

      // Always keep full-camera or end-screen CTA cards intact
      if (tpl === "cam" || tpl === "podcast_end") {
        copy.hide_captions = true;
        return copy;
      }
      if (preserveReels && tpl === "podcast_reel") {
        copy.bg_blur = 0;
        copy.hide_captions = true;
        return copy;
      }

      // Extract first bar stat if converting from stat_bars
      if (!copy.stat_value && Array.isArray(copy.bars) && copy.bars.length > 0) {
        const firstBar = copy.bars[0];
        if (firstBar && firstBar.value != null) {
          copy.stat_value = `${firstBar.value}${copy.unit || ""}`;
          copy.stat_label = copy.stat_label || firstBar.label || "";
          if (copy.bars[1] && copy.bars[1].value != null) {
            copy.stat_sub = `vs. ${copy.bars[1].value}${copy.unit || ""} (${copy.bars[1].label || "comparison"})`;
          }
        }
      }
      if (!copy.stat_value && copy.number && /\d/.test(String(copy.number)) && tpl !== "chapter_card") {
        copy.stat_value = String(copy.number);
      }

      // Pick the most appropriate viral video cut style
      if (!copy.video_style) {
        if (copy.stat_value && String(copy.stat_value).trim()) {
          copy.video_style = "stat-super";
        } else if (tpl === "split_compare" || tpl === "myth_fact") {
          copy.video_style = "split-cinema";
        } else if (tpl === "quote_card" || tpl === "podcast_question" || tpl === "chapter_card") {
          copy.video_style = "quote-hook";
        } else {
          copy.video_style = idx % 4 === 2 ? "split-cinema" : "cinema-broll";
        }
      }

      // Ensure punchy single-line lower-third subtitle from available slide fields (never join array items with commas)
      const rawPoints = copy.points || copy.finding_points || "";
      const beatLines = Array.isArray(rawPoints)
        ? rawPoints.map((l) => String(l || "").trim()).filter(Boolean)
        : String(rawPoints).split(/\r?\n/).map((l) => l.trim()).filter(Boolean);

      if (!copy.subtitle || ((String(copy.subtitle).match(/,/g) || []).length >= 2 && String(copy.subtitle).length > 72)) {
        const candidateSub = copy.takeaway
          || copy.fact
          || copy.quote
          || beatLines[0]
          || (Array.isArray(copy.right_items) && copy.right_items[0])
          || "";
        const firstClause = String(candidateSub).split(/(?<=[.!?؟])\s+|\s+—\s+/)[0].trim();
        copy.subtitle = firstClause.length > 72 ? firstClause.slice(0, 69).trim() + "..." : firstClause;
      }

      // Ensure 4 distinct full-screen camera shots exist on the converted scene
      const existingPhotos = collectSlideStoryPhotosList(copy);
      const matched = matchEditorialPhotosForSlide(copy, catalog, idx * 3, 6);
      const pool = [];
      [...existingPhotos, ...matched].forEach((u) => {
        if (u && !pool.includes(u)) pool.push(u);
      });
      if (!copy.image && pool[0]) copy.image = pool[0];
      if (!copy.secondary_photo && pool[1]) copy.secondary_photo = pool[1];
      if (!copy.photo3 && pool[2]) copy.photo3 = pool[2];
      if (!copy.photo4 && pool[3]) copy.photo4 = pool[3];

      copy.template = "podcast_video";
      copy.hide_captions = true;
      copy.bg_blur = 0;
      delete copy.bg_dim;
      convertedCount += 1;
      return copy;
    });
  }

  return {
    data: next,
    convertedCount,
  };
}


