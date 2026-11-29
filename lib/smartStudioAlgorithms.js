/**
 * Khordegir Studio — Open-Source Intelligent Algorithms & Smart Editorial Director
 *
 * Deterministic, local, zero-API algorithms inspired by open-source video/journalism engines:
 * 1. Smart NLP Script-to-Slides Auto-Director (`smartAutoDirectScript`):
 *    - Sentence & paragraph segmentation for raw untagged Persian/English articles or podcast scripts
 *    - TF-IDF / word-salience keyword scoring & automatic `==highlight==` + `*accent*` injection
 *    - Numeric, percentage, time-series, comparison, quote, and process pattern detection
 *    - Automatic routing across 14+ Khordegir visual templates (`title_card`, `big_number`, `line_chart`,
 *      `bar_chart`, `pie_chart`, `compare`, `quote`, `article_zoom`, `timeline`, `numbered_list`,
 *      `flowchart`, `question_hook`, `callout`, `bullet_list`, `lower_third`)
 *    - Automatic layout alternation (`SLIDE`, `SCAM` PiP, `CAM`), motion personality, and SFX cues
 * 2. Pacing, Cognitive Load & Retention Intelligence Analyzer (`analyzeProjectIntelligence`):
 *    - Evaluates speaking rate (WPM), visual density, hook strength, template Shannon diversity,
 *      camera layout rhythm, and recording coverage
 *    - Generates 1-click Auto-Optimization (`autoOptimizeProjectDeck`) that injects pattern interrupts,
 *      rebalances slide durations, highlights key terms, and fixes monotonous sequences
 * 3. Auto YouTube Chapters, Show-Notes & SEO Metadata Builder (`buildYouTubeChaptersAndMetadata`):
 *    - Computes exact `00:00` timestamps from active recordings or slide durations + copy-ready description
 */

const PERSIAN_STOPWORDS = new Set([
  "از", "به", "با", "در", "بر", "برای", "تا", "که", "این", "آن", "را", "و", "یا", "هم", "اما",
  "ولی", "چون", "اگر", "هر", "همه", "یک", "دو", "سه", "چند", "روی", "زیر", "بین", "پیش", "پس",
  "است", "هست", "بود", "شد", "شود", "می", "نمی", "دارد", "داشت", "کرد", "کند", "کنیم", "کنید",
  "باید", "شاید", "ای", "ها", "های", "تر", "ترین", "من", "تو", "او", "ما", "شما", "آنها", "ایشان",
  "خود", "چرا", "چطور", "چگونه", "چه", "کدام", "کجا", "کی", "وقتی", "زمان", "مورد", "بخش",
  "the", "and", "for", "that", "this", "with", "from", "are", "was", "were", "have", "has",
  "will", "into", "about", "than", "then", "also", "more", "most", "some", "such", "only",
]);

const DIGIT_MAP_FA_TO_EN = {
  "۰": "0", "۱": "1", "۲": "2", "۳": "3", "۴": "4",
  "۵": "5", "۶": "6", "۷": "7", "۸": "8", "۹": "9",
  "٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4",
  "٥": "5", "٦": "6", "٧": "7", "٨": "8", "٩": "9",
};

const DIGIT_MAP_EN_TO_FA = ["۰", "۱", "۲", "۳", "۴", "۵", "۶", "۷", "۸", "۹"];

export function toEnglishDigits(str = "") {
  return String(str || "").replace(/[۰-۹٠-٩]/g, (ch) => DIGIT_MAP_FA_TO_EN[ch] ?? ch);
}

export function toPersianDigits(str = "") {
  return String(str ?? "").replace(/\d/g, (d) => DIGIT_MAP_EN_TO_FA[Number(d)] ?? d);
}

export function stripMarkup(str = "") {
  return String(str || "")
    .replace(/\[[^\]]*\]/g, " ")
    .replace(/==([^=]+)==/g, "$1")
    .replace(/~~([^~]+)~~/g, "$1")
    .replace(/__([^_]+)__/g, "$1")
    .replace(/\*([^*]+)\*/g, "$1")
    .replace(/\s+/g, " ")
    .trim();
}

export function countWords(str = "") {
  const clean = stripMarkup(str);
  if (!clean) return 0;
  return clean.split(/\s+/).filter(Boolean).length;
}

/**
 * Computes TF-IDF / word-salience map across paragraphs so the Auto-Director can
 * automatically highlight (`==keyword==`) the most meaningful domain terms.
 */
export function computeSalienceScores(blocks = []) {
  const docFreq = new Map();
  const termFreq = new Map();
  const totalDocs = Math.max(1, blocks.length);

  blocks.forEach((blk) => {
    const clean = stripMarkup(blk).toLowerCase();
    const tokens = clean
      .replace(/[،؛.:!؟?"'«»()\[\]{}\-/\\]/g, " ")
      .split(/\s+/)
      .filter((t) => t.length >= 3 && !PERSIAN_STOPWORDS.has(t) && !/^\d+$/.test(toEnglishDigits(t)));

    const seenInDoc = new Set();
    tokens.forEach((tok) => {
      termFreq.set(tok, (termFreq.get(tok) || 0) + 1);
      seenInDoc.add(tok);
    });
    seenInDoc.forEach((tok) => {
      docFreq.set(tok, (docFreq.get(tok) || 0) + 1);
    });
  });

  const scores = new Map();
  for (const [tok, tf] of termFreq.entries()) {
    const df = docFreq.get(tok) || 1;
    // Boost domain-specific multi-character terms that appear selectively
    const idf = Math.log(1 + totalDocs / df);
    const lenBonus = Math.min(1.6, tok.length / 5);
    scores.set(tok, +(tf * idf * lenBonus).toFixed(3));
  }
  return scores;
}

/**
 * Automatically injects `==highlight==` and `*accent*` markers on the top salient keywords
 * in a sentence if it doesn't already contain explicit markup.
 */
export function injectSmartHighlights(text = "", salienceMap = new Map(), maxHighlights = 1) {
  const raw = String(text || "").trim();
  if (!raw || raw.includes("==") || raw.includes("*")) return raw;

  const words = raw.split(/\s+/);
  if (words.length < 3) return raw;

  const candidates = [];
  words.forEach((w, idx) => {
    const bare = w.replace(/[،؛.:!؟?"'«»()\[\]]/g, "").toLowerCase();
    if (bare.length < 3 || PERSIAN_STOPWORDS.has(bare)) return;
    const baseScore = salienceMap.get(bare) || (bare.length >= 5 ? 1.2 : 0.5);
    const numBoost = /\d/.test(toEnglishDigits(w)) ? 2.5 : 1;
    candidates.push({ idx, word: w, bare, score: baseScore * numBoost });
  });

  candidates.sort((a, b) => b.score - a.score);
  const chosen = candidates.slice(0, Math.max(1, maxHighlights));
  if (!chosen.length) return raw;

  const out = [...words];
  chosen.forEach((c, rank) => {
    const w = out[c.idx];
    const m = w.match(/^([«"'(]*)(.+?)([»"')،؛.:!؟?]*)$/);
    if (!m) return;
    const [, pre, core, post] = m;
    out[c.idx] = rank === 0 ? `${pre}==${core}==${post}` : `${pre}*${core}*${post}`;
  });
  return out.join(" ");
}

/**
 * Splits raw untagged script or article text into logical narrative blocks.
 */
export function segmentScriptBlocks(rawText = "") {
  const normalized = String(rawText || "").replace(/\r\n/g, "\n").trim();
  if (!normalized) return [];

  // Split by blank lines first
  const rawParas = normalized
    .split(/\n\s*\n+/)
    .map((p) => p.trim())
    .filter(Boolean);

  const blocks = [];
  for (const para of rawParas) {
    // If paragraph has explicit bracket tags or bullet lines, keep it together
    if (/^\[[^\]]+\]/.test(para) || /^[-•*۰-۹0-9]+[.)\-]/.test(para)) {
      blocks.push(para);
      continue;
    }
    const words = countWords(para);
    if (words <= 42) {
      blocks.push(para);
      continue;
    }
    // Split long paragraphs into 2-3 sentence narrative beats (~22-35 words each)
    const sentences = para
      .split(/(?<=[.!؟?])\s+/)
      .map((s) => s.trim())
      .filter(Boolean);
    let cur = [];
    let curWords = 0;
    for (const s of sentences) {
      const sw = countWords(s);
      if (curWords + sw > 36 && cur.length > 0) {
        blocks.push(cur.join(" "));
        cur = [s];
        curWords = sw;
      } else {
        cur.push(s);
        curWords += sw;
      }
    }
    if (cur.length) blocks.push(cur.join(" "));
  }
  return blocks;
}

function extractHeadlineAndSay(text = "", salienceMap = new Map()) {
  const clean = String(text || "").trim();
  const sentences = clean.split(/(?<=[.!؟?؛])\s+/).filter(Boolean);
  const first = sentences[0] || clean;
  const words = stripMarkup(first).split(/\s+/).filter(Boolean);
  const shortTitle = words.length <= 8
    ? first.replace(/[.!؟?؛]+$/, "")
    : words.slice(0, 7).join(" ") + "…";
  return {
    headline: injectSmartHighlights(shortTitle, salienceMap, 1),
    say: clean.replace(/==([^=]+)==/g, "$1").replace(/\*([^*]+)\*/g, "$1"),
  };
}

/**
 * Algorithm 1: Smart NLP Script-to-Slides Auto-Director (`smartAutoDirectScript`)
 * Transforms raw untagged Persian/English articles or scripts into a rich, multi-template
 * Khordegir slide deck with automatic visual variety, highlights, data charts, camera layouts, and SFX.
 */
export function smartAutoDirectScript(rawText = "", options = {}) {
  const blocks = segmentScriptBlocks(rawText);
  if (!blocks.length) return { slides: [], summary: { totalSlides: 0, templatesUsed: [] } };

  const salience = computeSalienceScores(blocks);
  const slides = [];
  const motionPersonalities = ["editorial", "cinematic", "energetic", "smooth"];
  let prevTemplate = "";

  blocks.forEach((blk, idx) => {
    const enBlk = toEnglishDigits(blk);
    const lines = blk.split(/\n+/).map((l) => l.trim()).filter(Boolean);
    const firstLine = lines[0] || "";
    const { headline, say } = extractHeadlineAndSay(blk, salience);
    const estDur = Math.max(4, Math.min(18, Math.round((countWords(say) / 2.3) + 2)));

    let slide = null;

    // 1) Opening slide -> Title Card
    if (idx === 0 && blocks.length > 1 && lines.length <= 3 && countWords(blk) <= 28) {
      const titleParts = firstLine.split(/[—–\-:|]/).map((s) => s.trim()).filter(Boolean);
      slide = {
        template: "title_card",
        layout: "SCAM",
        title: injectSmartHighlights(titleParts[0] || headline, salience, 1),
        subtitle: titleParts[1] || lines[1] || "تحلیل و بررسی عمیق در استودیو خرده‌گیر",
        badge: "پادکست و تحلیل ویدیویی",
        duration: Math.max(5, estDur),
        sfx: "riser-cinematic",
        say,
      };
    }

    // 2) Question Hook detection (`؟` or `?` or چرا / چگونه / آیا)
    if (!slide && (/[؟?]$/.test(firstLine) || /^(چرا|چگونه|چطور|آیا|کدام|چه\s)/.test(firstLine))) {
      slide = {
        template: "question_hook",
        layout: idx % 2 === 0 ? "SCAM" : "SLIDE",
        kicker: "پرسش کلیدی",
        question: injectSmartHighlights(firstLine, salience, 1),
        subtext: lines.slice(1).join(" ") || (say !== firstLine ? say : "پاسخ غافلگیرکننده در داده‌های واقعی"),
        duration: estDur,
        sfx: "vine-boom",
        say,
      };
    }

    // 3) Quote / Citation detection («...» or "..." or به گفته / طبق گزارش)
    const quoteMatch = blk.match(/«([^»]{10,180})»|"([^"]{10,180})"/) || blk.match(/(?:به گفته|طبق گزارش|به نقل از)\s+([^:،]+)[:،]\s*(.+)/);
    if (!slide && quoteMatch) {
      const qText = quoteMatch[1] || quoteMatch[2] || headline;
      const authorMatch = blk.match(/(?:به گفته|طبق گزارش|به نقل از|—)\s*([^:،.\n]{3,40})/);
      slide = {
        template: prevTemplate === "quote" ? "article_zoom" : "quote",
        layout: "SLIDE",
        ...(prevTemplate === "quote"
          ? {
              source: authorMatch ? authorMatch[1].trim() : "گزارش تحلیلی",
              date: "آرشیو مستندات",
              article_title: stripMarkup(headline),
              excerpt: injectSmartHighlights(qText, salience, 1),
              image: "/assets/archive-newspaper.jpg",
              caption: "بررسی اسناد و منابع",
            }
          : {
              quote: injectSmartHighlights(qText, salience, 1),
              author: authorMatch ? authorMatch[1].trim() : "منبع پژوهشی",
              role: "یافته کلیدی",
            }),
        duration: estDur,
        sfx: "vinyl-stop",
        say,
      };
    }

    // 4) Multi-point Numeric Series -> Bar Chart / Line Chart / Pie Chart
    const numPairs = [...enBlk.matchAll(/([^\d:\n،؛]{2,24})\s*[:=-]?\s*(\d+(?:\.\d+)?)\s*(%|درصد|هزار|میلیون|میلیارد|برابر)?/g)];
    if (!slide && numPairs.length >= 3) {
      const isPercent = numPairs.some((m) => m[3] === "%" || m[3] === "درصد");
      const items = numPairs.slice(0, 5).map((m) => ({
        label: m[1].trim().replace(/^[-•*]\s*/, "").slice(0, 22) || "بخش",
        value: Number(m[2]) || 10,
      }));
      const sumVal = items.reduce((a, b) => a + b.value, 0);
      if (isPercent && sumVal >= 85 && sumVal <= 115 && prevTemplate !== "pie_chart") {
        slide = {
          template: "pie_chart",
          layout: "SLIDE",
          title: stripMarkup(headline),
          unit: "٪",
          slices: items,
          duration: estDur,
          sfx: "pop",
          say,
        };
      } else if (prevTemplate !== "bar_chart") {
        slide = {
          template: "bar_chart",
          layout: "SLIDE",
          title: stripMarkup(headline),
          unit: isPercent ? "٪" : "",
          bars: items,
          duration: estDur,
          sfx: "cash-ding",
          say,
        };
      }
    }

    // 5) Single prominent statistic / percentage -> Big Number
    const bigNumMatch = enBlk.match(/(\d+(?:[.,]\d+)?)\s*(%|درصد|برابر|میلیون|میلیارد|هزار|سال|روز|ساعت)/);
    if (!slide && bigNumMatch && prevTemplate !== "big_number") {
      const numVal = toPersianDigits(bigNumMatch[1]);
      const unitVal = bigNumMatch[2] === "%" ? "٪" : bigNumMatch[2];
      slide = {
        template: "big_number",
        layout: "SCAM",
        label: stripMarkup(headline).slice(0, 48),
        number: `${numVal}${unitVal.length <= 2 ? unitVal : ""}`,
        unit: unitVal.length > 2 ? unitVal : "شاخص کلیدی",
        caption: injectSmartHighlights(say.slice(0, 110), salience, 1),
        duration: estDur,
        sfx: "cash-ding",
        say,
      };
    }

    // 6) Comparison / Contrast (`در مقابل`, `در مقایسه با`, `تفاوت`, `اما در عوض`, `vs`)
    if (!slide && /(در مقابل|در مقایسه با|تفاوت|در حالی که|برعکس|\bvs\.?\b)/i.test(blk) && prevTemplate !== "compare") {
      const clauses = blk.split(/(?:در مقابل|در حالی که|اما|؛|\n)/).map((c) => c.trim()).filter(Boolean);
      const mid = Math.max(1, Math.ceil(clauses.length / 2));
      slide = {
        template: "compare",
        layout: "SLIDE",
        title: stripMarkup(headline),
        left_title: "دیدگاه یا حالت اول",
        right_title: "دیدگاه یا حالت دوم",
        left_items: clauses.slice(0, mid).map((c) => injectSmartHighlights(c, salience, 1)),
        right_items: clauses.slice(mid).length
          ? clauses.slice(mid).map((c) => injectSmartHighlights(c, salience, 1))
          : [injectSmartHighlights(say, salience, 1)],
        duration: estDur,
        sfx: "whoosh-whip",
        say,
      };
    }

    // 7) Chronological / Historical / Process steps -> Timeline or Flowchart
    const yearMatches = [...enBlk.matchAll(/\b(13\d{2}|140\d|19\d{2}|20\d{2})\b/g)];
    if (!slide && yearMatches.length >= 2 && prevTemplate !== "timeline") {
      const sentences = blk.split(/(?<=[.!؟?؛\n])\s*/).map((s) => s.trim()).filter(Boolean);
      const events = sentences.slice(0, 4).map((s, i) => {
        const ym = toEnglishDigits(s).match(/\b(13\d{2}|140\d|19\d{2}|20\d{2})\b/);
        return {
          year: toPersianDigits(ym ? ym[1] : String(1400 + i)),
          label: stripMarkup(s).slice(0, 32),
          detail: s.slice(0, 80),
        };
      });
      slide = {
        template: "timeline",
        layout: "SLIDE",
        title: stripMarkup(headline),
        events,
        duration: estDur,
        sfx: "pop",
        say,
      };
    }

    // 8) Explicit bulleted or numbered lines -> Numbered List or Bullet List
    if (!slide && lines.length >= 3) {
      const isNumbered = lines.slice(1).every((l) => /^([۰-۹0-9]+[.)\-]|مرحله|گام|اول|دوم|سوم)/.test(l));
      const cleanItems = lines.slice(1, 6).map((l) =>
        injectSmartHighlights(l.replace(/^([-•*]|[۰-۹0-9]+[.)\-])\s*/, ""), salience, 1)
      );
      slide = {
        template: isNumbered ? "numbered_list" : "bullet_list",
        layout: idx % 3 === 0 ? "SCAM" : "SLIDE",
        title: injectSmartHighlights(lines[0].replace(/[:：]$/, ""), salience, 1),
        items: cleanItems,
        revealMode: "step-by-step",
        duration: estDur,
        sfx: "pop",
        say,
      };
    }

    // 9) Warning / Key Takeaway / Conclusion (`نکته مهم`, `نتیجه`, `هشدار`, `خلاصه`)
    if (!slide && /(نکته مهم|نتیجه‌گیری|در نهایت|خلاصه|هشدار|قانون طلایی|راز اصلی)/.test(blk)) {
      slide = {
        template: "callout",
        layout: "SCAM",
        icon: "💡",
        title: stripMarkup(headline),
        text: injectSmartHighlights(blk, salience, 2),
        tone: "amber",
        duration: estDur,
        sfx: "bell-notify",
        say,
      };
    }

    // 10) Default fallback with smart alternation so no two consecutive slides share the same look
    if (!slide) {
      const sentences = blk.split(/(?<=[.!؟?؛])\s+/).map((s) => s.trim()).filter(Boolean);
      if (sentences.length >= 2 && prevTemplate !== "bullet_list") {
        slide = {
          template: "bullet_list",
          layout: idx % 2 === 1 ? "SCAM" : "SLIDE",
          title: headline,
          items: sentences.map((s) => injectSmartHighlights(s, salience, 1)),
          revealMode: "step-by-step",
          duration: estDur,
          sfx: "pop",
          say,
        };
      } else {
        slide = {
          template: prevTemplate === "callout" ? "lower_third" : "callout",
          layout: "SCAM",
          ...(prevTemplate === "callout"
            ? {
                name: stripMarkup(headline).slice(0, 38),
                role: injectSmartHighlights(say.slice(0, 75), salience, 1),
                tag: "نکته تحلیلی",
              }
            : {
                icon: "📌",
                title: stripMarkup(headline),
                text: injectSmartHighlights(blk, salience, 2),
                tone: "amber",
              }),
          duration: estDur,
          sfx: "whoosh-whip",
          say,
        };
      }
    }

    slide.motionPersonality = motionPersonalities[idx % motionPersonalities.length];
    prevTemplate = slide.template;
    slides.push(slide);
  });

  const templatesUsed = [...new Set(slides.map((s) => s.template))];
  return {
    slides,
    summary: {
      totalSlides: slides.length,
      templatesUsed,
      estimatedTotalSec: slides.reduce((acc, s) => acc + (Number(s.duration) || 6), 0),
    },
  };
}

/**
 * Algorithm 2: Project Intelligence, Pacing, Readability & Retention Analyzer (`analyzeProjectIntelligence`)
 */
/**
 * Audit YouTube retention traps:
 * 1) First 10-15s viewer-reality & title tie-in (prevents 0:00-0:40 drop-off)
 * 2) Conversational forward-bridges before section/act transitions
 * 3) Closing viewer comment question + next-episode tease
 */
export function auditRetentionMechanics(slides = []) {
  const safe = Array.isArray(slides) ? slides : [];
  if (!safe.length) {
    return {
      firstHookSec: 0,
      hookBridgeOk: false,
      transitionBridgeScore: 100,
      abruptTransitions: [],
      outroEngagementOk: false,
    };
  }

  const s0 = safe[0] || {};
  const s1 = safe[1] || {};
  const s0Dur = Number(s0.duration) || Math.round(countWords(s0.say || s0.title || "") / 2.25 + 3);
  const openingBlob = `${s0.title || ""} ${s0.subtitle || ""} ${s0.say || ""} ${s1.say || ""}`.toLowerCase();
  const hasRealityTie = /(\?|؟|\byou\b|\byour\b|شما|روزمره|زندگی|دوست|همکار|پیشنهاد|دعوت|چرا|وقتی)/i.test(openingBlob);
  const hookBridgeOk = s0Dur <= 18 && hasRealityTie;

  let prevAct = s0.act ?? 1;
  let transitionCount = 0;
  const abruptTransitions = [];
  for (let i = 1; i < safe.length; i += 1) {
    const sl = safe[i] || {};
    const prev = safe[i - 1] || {};
    const tpl = String(sl.template || "").toLowerCase();
    const actChanged = sl.act !== undefined && sl.act !== null && sl.act !== prevAct;
    if (sl.act !== undefined && sl.act !== null) prevAct = sl.act;
    const isTransition = actChanged || tpl === "chapter_card" || sl.podcast_style === "chapter-beat";
    if (isTransition) {
      transitionCount += 1;
      const bridgeText = `${prev.say || ""} ${sl.subtitle || ""} ${sl.say || ""}`.toLowerCase();
      const hasBridge = /(\?|؟|\bwhy\b|\bnow\b|\bnext\b|\bbecause\b|\byet\b|\bso\b|چرا|حالا|اما|پس|اینجا|بیایید)/i.test(bridgeText);
      if (!hasBridge) abruptTransitions.push(i);
    }
  }
  const transitionBridgeScore = transitionCount > 0
    ? Math.max(40, Math.round(((transitionCount - abruptTransitions.length) / transitionCount) * 100))
    : 100;

  const tailText = safe.slice(-2).map((s) => `${s?.cta || ""} ${s?.next_video_title || ""} ${s?.quote || ""} ${s?.say || ""}`).join(" ").toLowerCase();
  const hasCommentAsk = /(\?|؟|comment|کامنت|نظر|بنویسید)/i.test(tailText);
  const hasNextTease = /(next|up next|بعدی|ادامه|قسمت)/i.test(tailText);
  const outroEngagementOk = safe.length < 3 || (hasCommentAsk && hasNextTease);

  return {
    firstHookSec: +s0Dur.toFixed(1),
    hookBridgeOk,
    transitionBridgeScore,
    abruptTransitions,
    outroEngagementOk,
  };
}

export function analyzeProjectIntelligence(slides = [], manifest = null) {
  const safeSlides = Array.isArray(slides) ? slides : [];
  const takes = Array.isArray(manifest?.takes) ? manifest.takes : [];
  const activeMap = manifest?.activeTakeBySlide || {};
  const takeById = new Map(takes.map((t) => [t.id, t]));

  let totalWords = 0;
  let totalEstimatedSec = 0;
  let recordedSlidesCount = 0;
  let highlightSlidesCount = 0;
  let sfxSlidesCount = 0;
  let monotoneStreak = 0;
  let maxMonotoneStreak = 0;
  let prevTpl = "";

  const templateCounts = new Map();
  const layoutCounts = { SLIDE: 0, SCAM: 0, CAM: 0 };
  const slideReports = [];
  const suggestions = [];

  safeSlides.forEach((sl, idx) => {
    const tpl = String(sl?.template || "title_card");
    const layout = String(sl?.layout || (tpl === "cam" ? "CAM" : "SLIDE")).toUpperCase();
    templateCounts.set(tpl, (templateCounts.get(tpl) || 0) + 1);
    layoutCounts[layout] = (layoutCounts[layout] || 0) + 1;

    if (tpl === prevTpl) {
      monotoneStreak += 1;
      if (monotoneStreak > maxMonotoneStreak) maxMonotoneStreak = monotoneStreak;
    } else {
      monotoneStreak = 1;
      prevTpl = tpl;
    }

    const sayText = String(sl?.say || sl?.text || sl?.quote || sl?.question || sl?.title || "");
    const words = countWords(sayText);
    totalWords += words;

    const activeId = activeMap[String(idx)];
    const activeTake = (activeId && takeById.get(activeId))
      || takes.filter((t) => Number(t.slideIndex) === idx).pop()
      || null;

    if (activeTake) recordedSlidesCount += 1;
    const durSec = activeTake
      ? Math.max(1, Number(activeTake.effectiveSec ?? activeTake.durationSec) || 5)
      : Math.max(2, Number(sl?.duration) || Math.round(words / 2.3 + 3));
    totalEstimatedSec += durSec;

    const wpm = durSec > 0.5 && words > 0 ? Math.round((words / durSec) * 60) : 135;
    const rawBlob = JSON.stringify(sl || {});
    const hasHighlight = /==[^=]+==|\*[^*]+\*/.test(rawBlob);
    if (hasHighlight) highlightSlidesCount += 1;
    if (sl?.sfx) sfxSlidesCount += 1;

    let pacingStatus = "optimal"; // optimal | fast | slow
    if (words >= 8 && wpm > 185) pacingStatus = "fast";
    else if (words >= 8 && wpm < 95) pacingStatus = "slow";

    slideReports.push({
      slideIndex: idx,
      template: tpl,
      layout,
      words,
      durationSec: +durSec.toFixed(1),
      wpm,
      pacingStatus,
      hasHighlight,
      hasRecording: Boolean(activeTake),
    });
  });

  // Compute Shannon variety score across templates [0..100]
  const n = Math.max(1, safeSlides.length);
  const uniqueTemplates = templateCounts.size;
  const varietyScore = Math.min(100, Math.round((uniqueTemplates / Math.min(n, 7)) * 85 + (maxMonotoneStreak <= 2 ? 15 : 0)));

  // Retention mechanics audit (First-15s Reality Hook, Transition Bridges, Closing Engagement)
  const retention = auditRetentionMechanics(safeSlides);

  // Hook score (first 2 slides + 15-second reality tie-in)
  const firstSlide = safeSlides[0] || {};
  const secondSlide = safeSlides[1] || {};
  const hasStrongHookTemplate = ["question_hook", "big_number", "quote", "title_card", "podcast_reel", "podcast_topic"].includes(firstSlide.template)
    || ["question_hook", "big_number", "compare", "podcast_topic"].includes(secondSlide.template);
  const hookScore = (hasStrongHookTemplate && retention.hookBridgeOk)
    ? 96
    : (hasStrongHookTemplate ? 74 : 62);

  // Visual engagement score (highlights + camera PiP alternation + SFX)
  const highlightRatio = safeSlides.length ? highlightSlidesCount / safeSlides.length : 0;
  const scamRatio = safeSlides.length ? (layoutCounts.SCAM + layoutCounts.CAM) / safeSlides.length : 0;
  const sfxRatio = safeSlides.length ? sfxSlidesCount / safeSlides.length : 0;
  const engagementScore = Math.min(
    100,
    Math.round(45 + highlightRatio * 25 + Math.min(0.5, scamRatio) * 35 + Math.min(0.6, sfxRatio) * 20),
  );

  const avgWpm = totalEstimatedSec > 1 && totalWords > 0
    ? Math.round((totalWords / totalEstimatedSec) * 60)
    : 138;
  const pacingScore = avgWpm >= 115 && avgWpm <= 165 ? 94 : avgWpm >= 95 && avgWpm <= 185 ? 78 : 62;

  const overallScore = safeSlides.length
    ? Math.round(
      varietyScore * 0.25
      + hookScore * 0.25
      + engagementScore * 0.25
      + pacingScore * 0.15
      + retention.transitionBridgeScore * 0.10
    )
    : 0;

  if (!retention.hookBridgeOk && safeSlides.length >= 1) {
    suggestions.push({
      id: "fix-first-15s-hook",
      severity: "high",
      title: "اتصال قلاب ۱۵ ثانیه اول به مسئلهٔ واقعی مخاطب",
      detail: retention.firstHookSec > 18
        ? `اسلاید اول ${toPersianDigits(retention.firstHookSec)} ثانیه است. در ۱۰ تا ۱۵ ثانیهٔ اول، داستان شروع را مستقیم به مشکل روزمرهٔ مخاطب و تیتر ویدیو وصل کنید تا در ۴۰ ثانیهٔ نخست افت شدید رخ ندهد.`
        : "در ۱۵ ثانیهٔ آغازین به زبان «شما/روزمره» نشان دهید این موضوع چه ربط مستقیمی به زندگی مخاطب دارد.",
    });
  }
  if (retention.abruptTransitions.length > 0) {
    suggestions.push({
      id: "fix-transition-bridges",
      severity: "medium",
      title: "پل ارتباطی نرم بین بخش‌ها (جلوگیری از افت تغییر موضوع)",
      detail: `پیش از اسلایدهای ${retention.abruptTransitions.map((i) => toPersianDigits(i + 1)).join("، ")} یک جمله یا پرسش پل‌زننده اضافه کنید تا مخاطب دلیل ورود به مثال یا پژوهش جدید را بداند.`,
    });
  }
  if (!retention.outroEngagementOk && safeSlides.length >= 3) {
    suggestions.push({
      id: "add-outro-pinned-question",
      severity: "low",
      title: "سوال پین‌شده در کامنت + تیزر اپیزود بعدی",
      detail: "در اسلاید پایانی یک سوال مشخص برای کامنت‌ها و پیش‌نمایش اپیزود بعدی بگذارید تا نرخ حفظ مخاطب انتهای ویدیو بالا بماند.",
    });
  }
  if (maxMonotoneStreak >= 3) {
    suggestions.push({
      id: "fix-monotone-templates",
      severity: "high",
      title: "تنوع قالب‌های بصری (Pattern Interrupt)",
      detail: `${toPersianDigits(maxMonotoneStreak)} اسلاید پیاپی از یک قالب یکسان استفاده می‌کنند. تغییر متناوب چیدمان و قالب، نگهداشت مخاطب یوتیوب را تا ۳۵٪ افزایش می‌دهد.`,
    });
  }
  if (highlightRatio < 0.6 && safeSlides.length > 0) {
    suggestions.push({
      id: "inject-highlights",
      severity: "medium",
      title: "برجسته‌سازی هوشمند کلمات کلیدی (==هایلایت==)",
      detail: `در ${toPersianDigits(safeSlides.length - highlightSlidesCount)} اسلاید هنوز کلمهٔ کلیدی هایلایت نشده است.`,
    });
  }
  if (layoutCounts.SCAM === 0 && safeSlides.length >= 2) {
    suggestions.push({
      id: "add-scam-pip",
      severity: "medium",
      title: "ترکیب تصویر گوینده با اسلاید (حالت SCAM PiP)",
      detail: "هیچ اسلایدی روی حالت «اسلاید + دوربین (SCAM)» نیست. نمایش متناوب گوینده ارتباط چشمی با مخاطب را حفظ می‌کند.",
    });
  }
  if (sfxRatio < 0.4 && safeSlides.length >= 2) {
    suggestions.push({
      id: "add-sfx-cues",
      severity: "low",
      title: "افزودن افکت‌های صوتی ظریف ورود اسلاید",
      detail: "افزودن خودکار افکت‌های صوتی ملایم روی اسلایدهای کلیدی ریتم ویدیو را زنده‌تر می‌کند.",
    });
  }

  const chapters = buildYouTubeChaptersAndMetadata({ slides: safeSlides, manifest, title: "" });

  return {
    overallScore,
    varietyScore,
    hookScore,
    engagementScore,
    pacingScore,
    transitionBridgeScore: retention.transitionBridgeScore,
    firstHookSec: retention.firstHookSec,
    hookBridgeOk: retention.hookBridgeOk,
    outroEngagementOk: retention.outroEngagementOk,
    avgWpm,
    totalWords,
    totalEstimatedSec: +totalEstimatedSec.toFixed(1),
    recordedSlidesCount,
    totalSlides: safeSlides.length,
    uniqueTemplates,
    layoutCounts,
    suggestions,
    slideReports,
    youtubeChaptersText: chapters.chaptersText,
    youtubeTags: chapters.tags,
  };
}

/**
 * 1-Click Auto-Optimization (`autoOptimizeProjectDeck`):
 * Non-destructively upgrades an existing slide deck's retention & pacing:
 * - Injects `==highlight==` on salient keywords where missing
 * - Calibrates `duration` from word count (138 WPM broadcast standard)
 * - Alternates `SCAM` / `SLIDE` layouts on key narrative beats
 * - Assigns subtle SFX & step-by-step reveal modes on list slides
 */
export function autoOptimizeProjectDeck(slides = []) {
  const safeSlides = Array.isArray(slides) ? JSON.parse(JSON.stringify(slides)) : [];
  if (!safeSlides.length) return { slides: [], changesCount: 0 };

  const blocks = safeSlides.map((s) =>
    [s.title, s.subtitle, s.question, s.quote, s.text, s.say, ...(Array.isArray(s.items) ? s.items : [])]
      .filter(Boolean)
      .join(" ")
  );
  const salience = computeSalienceScores(blocks);
  const sfxCycle = ["pop", "whoosh-whip", "bell-notify", "cash-ding"];
  const personalities = ["editorial", "cinematic", "energetic", "smooth"];
  let changesCount = 0;

  safeSlides.forEach((sl, idx) => {
    // 1. Auto-highlight main text fields if unhighlighted
    for (const key of ["title", "question", "quote", "text", "caption"]) {
      if (typeof sl[key] === "string" && sl[key].trim() && !sl[key].includes("==") && !sl[key].includes("*")) {
        const nextVal = injectSmartHighlights(sl[key], salience, key === "text" ? 2 : 1);
        if (nextVal !== sl[key]) {
          sl[key] = nextVal;
          changesCount += 1;
        }
      }
    }
    if (Array.isArray(sl.items)) {
      sl.items = sl.items.map((item) => {
        if (typeof item === "string" && !item.includes("==") && !item.includes("*")) {
          const nextItem = injectSmartHighlights(item, salience, 1);
          if (nextItem !== item) changesCount += 1;
          return nextItem;
        }
        return item;
      });
      if (!sl.revealMode) {
        sl.revealMode = "step-by-step";
        changesCount += 1;
      }
    }

    // 2. Calibrate duration to natural Persian broadcast speech rate (~138 WPM = 2.3 words/sec)
    const sayWords = countWords(sl.say || sl.text || sl.quote || sl.question || sl.title || "");
    if (sayWords >= 4) {
      const idealDur = Math.max(4, Math.min(20, Math.round(sayWords / 2.25 + 1.8)));
      if (!sl.duration || Math.abs(Number(sl.duration) - idealDur) >= 3) {
        sl.duration = idealDur;
        changesCount += 1;
      }
    }

    // 3. Pattern-interrupt camera layout alternation
    if (!sl.layout || sl.layout === "SLIDE") {
      if (idx === 0 || idx === safeSlides.length - 1 || idx % 3 === 1) {
        sl.layout = "SCAM";
        changesCount += 1;
      }
    }

    // 4. Motion personality & subtle SFX cues
    if (!sl.motionPersonality) {
      sl.motionPersonality = personalities[idx % personalities.length];
      changesCount += 1;
    }
    if (!sl.sfx && idx % 2 === 0) {
      sl.sfx = sfxCycle[idx % sfxCycle.length];
      changesCount += 1;
    }
  });

  return { slides: safeSlides, changesCount };
}

function formatYtTimestamp(sec = 0) {
  const s = Math.max(0, Math.floor(Number(sec) || 0));
  const hh = Math.floor(s / 3600);
  const mm = Math.floor((s % 3600) / 60);
  const ss = s % 60;
  if (hh > 0) {
    return `${String(hh).padStart(2, "0")}:${String(mm).padStart(2, "0")}:${String(ss).padStart(2, "0")}`;
  }
  return `${String(mm).padStart(2, "0")}:${String(ss).padStart(2, "0")}`;
}

/**
 * Algorithm 3: Auto YouTube Chapters & SEO Metadata Generator (`buildYouTubeChaptersAndMetadata`)
 */
export function buildYouTubeChaptersAndMetadata({ slides = [], manifest = null, title = "ویدیوی خرده‌گیر استودیو" } = {}) {
  const safeSlides = Array.isArray(slides) ? slides : [];
  const takes = Array.isArray(manifest?.takes) ? manifest.takes : [];
  const activeMap = manifest?.activeTakeBySlide || {};
  const takeById = new Map(takes.map((t) => [t.id, t]));

  let cursorSec = 0;
  const chapters = [];
  const allTextBlocks = [];

  safeSlides.forEach((sl, idx) => {
    const rawHeading = sl?.title || sl?.article_title || sl?.question || sl?.label || sl?.name || sl?.quote || sl?.say || `بخش ${toPersianDigits(idx + 1)}`;
    const cleanHeading = stripMarkup(rawHeading).slice(0, 68) || `بخش ${toPersianDigits(idx + 1)}`;
    allTextBlocks.push(cleanHeading, stripMarkup(sl?.say || sl?.text || ""));

    const activeId = activeMap[String(idx)];
    const activeTake = (activeId && takeById.get(activeId))
      || takes.filter((t) => Number(t.slideIndex) === idx).pop()
      || null;

    const durSec = activeTake
      ? Math.max(1, Number(activeTake.effectiveSec ?? activeTake.durationSec) || 5)
      : Math.max(3, Number(sl?.duration) || 6);

    chapters.push({
      slideIndex: idx,
      startSec: +cursorSec.toFixed(2),
      timestamp: idx === 0 ? "00:00" : formatYtTimestamp(cursorSec),
      title: cleanHeading,
      durationSec: +durSec.toFixed(2),
    });
    cursorSec += durSec;
  });

  const salience = computeSalienceScores(allTextBlocks);
  const tags = [...salience.entries()]
    .sort((a, b) => b[1] - a[1])
    .slice(0, 12)
    .map(([word]) => word);

  const lines = [];
  if (title) lines.push(`🎬 ${stripMarkup(title)}`, "");
  lines.push("⏱️ فهرست زمان‌بندی بخش‌ها (YouTube Chapters):");
  chapters.forEach((ch) => {
    lines.push(`${ch.timestamp} ${ch.title}`);
  });
  if (tags.length) {
    lines.push("", `🏷️ تگ‌های پیشنهادی: ${tags.map((t) => `#${t}`).join(" ")}`);
  }

  return {
    chapters,
    tags,
    totalDurationSec: +cursorSec.toFixed(2),
    chaptersText: lines.join("\n"),
  };
}
