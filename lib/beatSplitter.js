/**
 * Teleprompter 5-Second Beat Splitter (1-Photo-Per-Slide `photo_beat` Engine)
 *
 * Divides a podcast/video-essay teleprompter deck into ~5-second speaking beats
 * with exactly ONE full-bleed animated photograph per slide, alternating smooth
 * cinema camera motions and keeping 60-70% of shots pure clean photography.
 */

export const BEAT_MOTIONS = [
  "zoom-in",
  "pan-right",
  "zoom-out",
  "pan-left",
  "drift-up",
  "push-drift",
];

const DEFAULT_FALLBACK_PHOTOS = [
  "/assets/cafe-friends.jpg",
  "/assets/coffee-counter-pour.jpg",
  "/assets/campus-walkway.jpg",
  "/assets/warm-boundary-cafe.jpg",
  "/assets/calm-evening-walk.jpg",
  "/assets/solitary-park-bench.jpg",
  "/assets/tea-ritual.jpg",
  "/assets/office-desk-boundary.jpg",
];

const SEMANTIC_PHOTO_HINTS = [
  { keywords: ["phone", "film", "camera", "social media", "group chat", "chat", "message", "text"], photo: "phone-group-chat.jpg" },
  { keywords: ["four friends", "café table", "cafe table", "pastries", "coffee shop"], photo: "cafe-friends.jpg" },
  { keywords: ["i'm good, thanks", "calm refusal", "boundary", "sitting this one out", "break from posting", "no explanation"], photo: "warm-boundary-cafe.jpg" },
  { keywords: ["conversation stops", "looks away", "pause", "freeze", "quiet seconds", "rainy"], photo: "rainy-window-cafe.jpg" },
  { keywords: ["gym", "walk them", "stranger", "campus"], photo: "gym-campus-stranger.jpg" },
  { keywords: ["columbia", "7.2", "students asked", "walkway"], photo: "columbia-campus.jpg" },
  { keywords: ["2.3", "expected", "three times", "pilot", "51 people", "77 percent"], photo: "economic-lab.jpg" },
  { keywords: ["couples", "partner", "wrote a real invitation", "turn down an invitation", "declining"], photo: "couple-dinner-invitation.jpg" },
  { keywords: ["inviting", "future invitations", "dinner", "overestimated how upset", "thoughts behind"], photo: "couple-dinner.jpg" },
  { keywords: ["scenario studies", "everyday, low-stakes", "long-term relationship", "big life events"], photo: "dinner-party-wine.jpg" },
  { keywords: ["different cultures", "boss differs", "across cultures"], photo: "world-map-dark.jpg" },
  { keywords: ["vanilla", "chocolate", "taste", "favor"], photo: "ice-cream-parlor.jpg" },
  { keywords: ["skipping coffee", "sleep tonight", "pour", "barista"], photo: "coffee-counter-pour.jpg" },
  { keywords: ["mock a colleague", "coworkers", "just a joke", "office", "desk", "work"], photo: "coworker-office-pause.jpg" },
  { keywords: ["goffman", "theater", "front stage", "audience", "1959"], photo: "theater-stage.jpg" },
  { keywords: ["back stage", "behind the curtain", "relax parts", "dressing room"], photo: "backstage-dressing-room.jpg" },
  { keywords: ["definition of the situation", "steps off-script", "cooperate"], photo: "conference-glass-table.jpg" },
  { keywords: ["moral rebel", "monin", "speech against their own view", "undergraduates"], photo: "moral-rebel-speech.jpg" },
  { keywords: ["burglary", "suspect", "racially biased", "black suspect", "lineup"], photo: "suspect-lineup-dossier.jpg" },
  { keywords: ["personal value", "writing first", "writing task"], photo: "journal-writing-desk.jpg" },
  { keywords: ["online replication", "disputed", "original author", "study"], photo: "archive-newspaper.jpg" },
  { keywords: ["solomon asch", "line lengths", "cards", "1950s", "1955", "wrong answer"], photo: "asch-line-cards.jpg" },
  { keywords: ["36.8 percent", "31.8 percent", "13.6 percent", "3.6 percent", "actors", "majority"], photo: "asch-conformity.jpg" },
  { keywords: ["truthful partner", "one fourth", "breaking a unanimous"], photo: "truthful-ally.jpg" },
  { keywords: ["standing alone", "three loud voices", "matching the group"], photo: "solo-voice-crowd.jpg" },
  { keywords: ["check ourselves honestly", "stay quiet out of fear", "feel small"], photo: "solitary-park-bench.jpg" },
  { keywords: ["warm line", "teacups", "tea too", "calmly", "friendly"], photo: "tea-ritual.jpg" },
  { keywords: ["ai confidence", "isn't human", "smooth confidence", "ai doesn't"], photo: "ai-glass-reflection.jpg" },
  { keywords: ["comments below", "podcast", "next time", "host"], photo: "broadcast-studio-mic.jpg" },
];

/**
 * Derive a standalone AI image generation prompt and stock search query from a beat's teleprompter line.
 */
export function deriveBeatMediaFromSay(sayChunk, fallbackConcept = "") {
  const cleanSay = String(sayChunk || "")
    .replace(/\([^)]*\)/g, " ")
    .replace(/\[[^\]]*\]/g, " ")
    .replace(/\s+/g, " ")
    .trim();
  const concept = cleanSay || String(fallbackConcept || "thoughtful human conversation").trim();
  const prompt = `Visual editorial scene depicting: "${concept}". 35mm documentary photography style, natural candid emotion, atmospheric depth of field, 16:9 widescreen composition, zero text or watermarks inside the image.`;

  const stop = new Set([
    "the", "and", "for", "with", "that", "this", "from", "into", "over", "your", "when",
    "just", "only", "what", "about", "they", "them", "their", "have", "been", "more",
    "than", "very", "also", "still", "were", "said", "says", "would", "could", "there",
    "here", "then", "these", "those", "does", "didn", "even", "make", "makes",
  ]);
  const words = [];
  const seen = new Set();
  const ascii = concept
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9\s]/g, " ");
  for (const w of ascii.split(/\s+/)) {
    if (w.length < 3 || stop.has(w) || seen.has(w)) continue;
    seen.add(w);
    words.push(w);
    if (words.length >= 5) break;
  }
  const search = words.join(" ") || "candid editorial lifestyle conversation";
  return { prompt, search };
}

/**
 * Count spoken words across English, Persian, and mixed scripts.
 */
export function countWords(text) {
  const cleaned = String(text || "")
    .replace(/\[[^\]]*\]/g, " ")
    .replace(/[*_`~#]+/g, " ")
    .trim();
  if (!cleaned) return 0;
  return cleaned.split(/\s+/).filter(Boolean).length;
}

/**
 * Estimate speaking duration in seconds for a beat chunk.
 */
export function estimateBeatDurationSec(text, wpm = 145) {
  const safeWpm = Math.max(80, Math.min(260, Number(wpm) || 145));
  const words = countWords(text);
  if (words === 0) return 5;
  const raw = (words / safeWpm) * 60;
  return Math.round(Math.max(3.5, Math.min(8.5, raw)) * 10) / 10;
}

/**
 * Split a teleprompter narration string into natural ~5-second speaking beats.
 */
export function splitTeleprompterIntoBeats(text, options = {}) {
  const targetSec = Math.max(2.5, Math.min(12, Number(options.targetSec) || 5));
  const wpm = Math.max(80, Math.min(260, Number(options.wpm) || 145));
  const targetWords = Math.max(6, Math.round((targetSec / 60) * wpm));
  const maxWords = Math.max(targetWords + 5, Math.round(targetWords * 1.38));
  const minWords = Math.max(4, Math.round(targetWords * 0.52));

  const normalized = String(text || "")
    .replace(/\r\n/g, "\n")
    .replace(/\s+/g, " ")
    .trim();

  if (!normalized) return [];

  // Split into sentence-level clauses first (English + Persian punctuation)
  const rawSentences = normalized
    .split(/(?<=[.!?؟۔…])\s+/)
    .map((s) => s.trim())
    .filter(Boolean);

  // Break overly long sentences along commas, semicolons, dashes, or word boundaries
  const units = [];
  for (const sentence of rawSentences) {
    if (countWords(sentence) <= maxWords) {
      units.push(sentence);
      continue;
    }
    const clauses = sentence
      .split(/(?<=[,;،؛:—–-])\s+/)
      .map((c) => c.trim())
      .filter(Boolean);

    for (const clause of clauses) {
      const words = clause.split(/\s+/).filter(Boolean);
      if (words.length <= maxWords) {
        units.push(clause);
      } else {
        // Chunk very long unbroken clauses into balanced segments near targetWords
        const numParts = Math.max(2, Math.round(words.length / targetWords));
        const chunkLen = Math.ceil(words.length / numParts);
        for (let i = 0; i < words.length; i += chunkLen) {
          const piece = words.slice(i, i + chunkLen).join(" ").trim();
          if (piece) units.push(piece);
        }
      }
    }
  }

  // Merge tiny units so beats average ~targetSec (~10-15 words)
  const beats = [];
  let current = "";

  for (const unit of units) {
    if (!current) {
      current = unit;
      continue;
    }
    const curWords = countWords(current);
    const nextWords = countWords(unit);
    if (curWords < minWords || curWords + nextWords <= targetWords + 2) {
      current = `${current} ${unit}`.trim();
    } else {
      beats.push(current);
      current = unit;
    }
  }
  if (current) {
    if (beats.length > 0 && countWords(current) < Math.max(3, Math.floor(minWords * 0.7))) {
      beats[beats.length - 1] = `${beats[beats.length - 1]} ${current}`.trim();
    } else {
      beats.push(current);
    }
  }

  return beats;
}

/**
 * Extract ordered unique photos and matching metadata (prompt, search, selective text)
 * from any Khordegir slide format.
 */
export function collectSlideMediaSlots(slide) {
  const s = slide && typeof slide === "object" ? slide : {};
  const slots = [];
  const seenPhotos = new Set();

  const pushSlot = (photo, meta = {}) => {
    const cleanPhoto = String(photo || "").trim();
    if (!cleanPhoto || seenPhotos.has(cleanPhoto)) return;
    seenPhotos.add(cleanPhoto);
    slots.push({
      photo: cleanPhoto,
      text: String(meta.text || "").trim(),
      prompt: String(meta.prompt || "").trim(),
      search: String(meta.search || "").trim(),
    });
  };

  // Explicit single-photo fields
  if (s.photo) {
    pushSlot(s.photo, { text: s.text, prompt: s.prompt, search: s.search });
  }
  if (s.image) {
    pushSlot(s.image, {
      text: s.shot_text1 || s.text || "",
      prompt: s.prompt1 || s.prompt || "",
      search: s.search1 || s.search || "",
    });
  }
  if (s.secondary_photo) {
    pushSlot(s.secondary_photo, {
      text: s.shot_text2 || "",
      prompt: s.prompt2 || "",
      search: s.search2 || "",
    });
  }

  // Indexed multi-shot fields (photo1..photo12)
  for (let i = 1; i <= 12; i++) {
    const p = s[`photo${i}`];
    if (p) {
      pushSlot(p, {
        text: s[`shot_text${i}`] || "",
        prompt: s[`prompt${i}`] || "",
        search: s[`search${i}`] || "",
      });
    }
  }

  // broll_images array
  if (Array.isArray(s.broll_images)) {
    s.broll_images.forEach((p, idx) => {
      const slotIdx = idx + 1;
      pushSlot(p, {
        text: s[`shot_text${slotIdx}`] || "",
        prompt: s[`prompt${slotIdx}`] || "",
        search: s[`search${slotIdx}`] || "",
      });
    });
  }

  return slots;
}

/**
 * Shorten a heading into an ultra-punchy 2-5 word viral YouTuber overlay string.
 */
function trimToPunchPhrase(raw) {
  const clean = String(raw || "").trim();
  if (!clean) return "";
  const words = clean.split(/\s+/).filter(Boolean);
  if (words.length <= 6 && clean.length <= 42) return clean;
  return words.slice(0, 5).join(" ");
}

/**
 * Collect a deck-wide fallback photo pool so every beat has a valid photo
 * and adjacent slides never repeat the same image when alternatives exist.
 */
function buildDeckPhotoPool(slides) {
  const pool = [];
  const seen = new Set();
  for (const slide of slides) {
    const slots = collectSlideMediaSlots(slide);
    for (const slot of slots) {
      if (slot.photo && !seen.has(slot.photo)) {
        seen.add(slot.photo);
        pool.push(slot.photo);
      }
    }
  }
  if (pool.length === 0) {
    return [...DEFAULT_FALLBACK_PHOTOS];
  }
  return pool;
}

function matchSemanticPhotoForBeat(sayChunk, deckPool, recentPhotos) {
  const hay = String(sayChunk || "").toLowerCase();
  const poolSet = new Set(deckPool.map((p) => p.replace(/^.*\//, "")));
  const recentSet = new Set(recentPhotos.map((p) => p.replace(/^.*\//, "")));
  for (const hint of SEMANTIC_PHOTO_HINTS) {
    if (recentSet.has(hint.photo)) continue;
    if (!poolSet.has(hint.photo)) continue;
    if (hint.keywords.some((kw) => hay.includes(kw))) {
      const exact = deckPool.find((p) => p.replace(/^.*\//, "") === hint.photo);
      if (exact) return exact;
    }
  }
  return null;
}

/**
 * Pick the photo for beat `beatIdx` within a slide while avoiding recent repeats.
 */
function pickBeatSlot(slideSlots, deckPool, sayChunk, beatIdx, globalIdx, recentPhotos) {
  const prevPhoto = recentPhotos[recentPhotos.length - 1] || "";
  const recentSet = new Set(recentPhotos);

  const semanticPhoto = matchSemanticPhotoForBeat(sayChunk, deckPool, recentPhotos);
  if (semanticPhoto) {
    const matchingSlot = slideSlots.find((item) => item.photo === semanticPhoto);
    return matchingSlot || { photo: semanticPhoto, text: "", prompt: "", search: "" };
  }

  if (slideSlots.length > 0) {
    const direct = slideSlots[beatIdx % slideSlots.length];
    if (direct && !recentSet.has(direct.photo)) {
      return direct;
    }
    const freshInSlide = slideSlots.find((item) => !recentSet.has(item.photo));
    if (freshInSlide) return freshInSlide;
    const notPrevInSlide = slideSlots.find((item) => item.photo !== prevPhoto);
    if (notPrevInSlide) return notPrevInSlide;
  }

  const poolLen = deckPool.length;
  for (let offset = 0; offset < poolLen; offset++) {
    const candidate = deckPool[(globalIdx + offset) % poolLen];
    if (!recentSet.has(candidate)) {
      return { photo: candidate, text: "", prompt: "", search: "" };
    }
  }
  for (let offset = 0; offset < poolLen; offset++) {
    const candidate = deckPool[(globalIdx + offset) % poolLen];
    if (candidate !== prevPhoto || poolLen === 1) {
      return { photo: candidate, text: "", prompt: "", search: "" };
    }
  }

  return {
    photo: DEFAULT_FALLBACK_PHOTOS[globalIdx % DEFAULT_FALLBACK_PHOTOS.length],
    text: "",
    prompt: "",
    search: "",
  };
}

/**
 * Convert a Khordegir project deck into a 1-photo-per-slide `viral_podcast` (or `photo_beat`) deck
 * averaging ~5 seconds per beat, with zero presentation-slide clutter and per-beat AI prompts.
 */
export function convertDeckToPhotoBeats(deckInput, options = {}) {
  const targetSec = Math.max(2.5, Math.min(12, Number(options.targetSec) || 5));
  const wpm = Math.max(80, Math.min(260, Number(options.wpm) || 145));
  const fontStyle = String(options.fontStyle || "viral-sans").trim() || "viral-sans";
  const templateName = String(options.template || "viral_podcast").trim() === "photo_beat" ? "photo_beat" : "viral_podcast";
  const keepEndSlide = options.keepEndSlide !== false;

  const input = deckInput && typeof deckInput === "object" ? deckInput : {};
  const videoMeta = {
    ...(input.video && typeof input.video === "object"
      ? input.video
      : Object.fromEntries(Object.entries(input).filter(([k]) => k !== "slides"))),
  };

  // Strip presentation-slide chrome from deck-level metadata
  videoMeta.reading_bar = false;
  videoMeta.chapter_bar = false;
  videoMeta.film_grain = false;
  videoMeta.luxury_sheen = false;
  videoMeta.hide_captions = true;
  if (videoMeta.bg_blur === undefined) videoMeta.bg_blur = 0;

  const sourceSlides = Array.isArray(input.slides) ? input.slides : [];
  const deckPool = buildDeckPhotoPool(sourceSlides);

  const outSlides = [];
  const recentPhotos = [];
  const usedTexts = new Set();
  let lastWasTextBeat = false;
  let globalBeatIdx = 0;
  let totalBeatDuration = 0;
  let cleanPhotoCount = 0;
  let textBeatCount = 0;

  for (let sIdx = 0; sIdx < sourceSlides.length; sIdx++) {
    const slide = sourceSlides[sIdx] || {};
    const tpl = String(slide.template || "").trim().toLowerCase();

    // Preserve closing podcast_end card cleanly when requested
    if (keepEndSlide && tpl === "podcast_end" && sIdx === sourceSlides.length - 1) {
      outSlides.push({ ...slide });
      continue;
    }

    const slideSlots = collectSlideMediaSlots(slide);
    const sayRaw = String(slide.say || "").trim();
    const beats = sayRaw
      ? splitTeleprompterIntoBeats(sayRaw, { targetSec, wpm })
      : [String(slide.title || slide.text || "").trim()].filter(Boolean);

    const effectiveBeats = beats.length > 0 ? beats : [""];

    // Identify optional short stat from source slide (show only on beat 0)
    const rawStatVal = String(slide.stat_value || slide.statValue || slide.number || "").trim();
    const isChapterNumOnly = /^0?[1-9]$/.test(rawStatVal) && /FORCE|PART|ACT|فصل|بخش/i.test(String(slide.prefix || slide.eyebrow || ""));
    const effectiveStatVal = isChapterNumOnly ? "" : rawStatVal;
    const rawStatLbl = effectiveStatVal ? String(slide.stat_label || slide.statLabel || slide.unit || "").trim() : "";
    const fallbackTitlePunch = trimToPunchPhrase(slide.text || slide.title || "");

    for (let bIdx = 0; bIdx < effectiveBeats.length; bIdx++) {
      const sayChunk = effectiveBeats[bIdx];
      const slot = pickBeatSlot(slideSlots, deckPool, sayChunk, bIdx, globalBeatIdx, recentPhotos);
      recentPhotos.push(slot.photo);
      if (recentPhotos.length > 3) recentPhotos.shift();

      // Selective viral punch text: keep 60-70% of beats pure clean breathing photos!
      const hasStat = bIdx === 0 && Boolean(effectiveStatVal);
      let beatText = "";
      if (slot.text) {
        const candidate = trimToPunchPhrase(slot.text);
        if (candidate && !usedTexts.has(candidate.toLowerCase()) && (!lastWasTextBeat || hasStat)) {
          beatText = candidate;
        }
      } else if (bIdx === 0 && fallbackTitlePunch) {
        if (!usedTexts.has(fallbackTitlePunch.toLowerCase()) && (!lastWasTextBeat || hasStat)) {
          beatText = fallbackTitlePunch;
        }
      }

      if (beatText) usedTexts.add(beatText.toLowerCase());
      lastWasTextBeat = Boolean(beatText || hasStat);

      const dur = estimateBeatDurationSec(sayChunk, wpm);
      const motion = BEAT_MOTIONS[globalBeatIdx % BEAT_MOTIONS.length];
      const derivedMedia = deriveBeatMediaFromSay(sayChunk, beatText || slide.title || "");

      const beatSlide = {
        template: templateName,
        layout: slide.layout || "SCAM",
        duration: dur,
        photo: slot.photo,
        motion,
        font_style: String(slide.font_style || fontStyle),
        text_position: String(slide.text_position || "lower"),
        text: beatText,
        bg_blur: 0,
        hide_captions: true,
        prompt: slot.prompt || derivedMedia.prompt,
        search: slot.search || derivedMedia.search,
        say: sayChunk,
      };

      if (slide.act !== undefined) beatSlide.act = slide.act;
      if (slide.dir) beatSlide.dir = slide.dir;
      if (hasStat) {
        beatSlide.stat_value = effectiveStatVal;
        if (rawStatLbl) beatSlide.stat_label = rawStatLbl;
      }

      outSlides.push(beatSlide);
      totalBeatDuration += dur;
      if (beatText || hasStat) {
        textBeatCount++;
      } else {
        cleanPhotoCount++;
      }
      globalBeatIdx++;
    }
  }

  const photoBeatCount = globalBeatIdx;
  const avgDurationSec = photoBeatCount > 0
    ? Math.round((totalBeatDuration / photoBeatCount) * 10) / 10
    : targetSec;

  return {
    deck: {
      video: videoMeta,
      slides: outSlides,
    },
    stats: {
      originalSlideCount: sourceSlides.length,
      photoBeatCount,
      totalSlides: outSlides.length,
      avgDurationSec,
      cleanPhotoCount,
      textBeatCount,
    },
  };
}
