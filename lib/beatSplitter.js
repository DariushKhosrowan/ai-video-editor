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
 * Collect a deck-wide fallback photo pool so every photo_beat has a valid photo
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

/**
 * Pick the photo for beat `beatIdx` within a slide while avoiding immediate repeats.
 */
function pickBeatSlot(slideSlots, deckPool, beatIdx, globalIdx, prevPhoto) {
  if (slideSlots.length > 0) {
    const direct = slideSlots[beatIdx % slideSlots.length];
    if (direct && direct.photo !== prevPhoto) {
      return direct;
    }
    // Try another photo inside the same slide first
    const altInSlide = slideSlots.find((item) => item.photo !== prevPhoto);
    if (altInSlide) return altInSlide;
  }

  // Fallback to deck pool (skipping prevPhoto if pool has >1 photo)
  const poolLen = deckPool.length;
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
 * Convert a Khordegir project deck into a 1-photo-per-slide `photo_beat` deck
 * averaging ~5 seconds per beat, with zero presentation-slide clutter.
 */
export function convertDeckToPhotoBeats(deckInput, options = {}) {
  const targetSec = Math.max(2.5, Math.min(12, Number(options.targetSec) || 5));
  const wpm = Math.max(80, Math.min(260, Number(options.wpm) || 145));
  const fontStyle = String(options.fontStyle || "viral-sans").trim() || "viral-sans";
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
  videoMeta.hide_captions = true;
  if (videoMeta.bg_blur === undefined) videoMeta.bg_blur = 0;

  const sourceSlides = Array.isArray(input.slides) ? input.slides : [];
  const deckPool = buildDeckPhotoPool(sourceSlides);

  const outSlides = [];
  let prevPhoto = "";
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
    const rawStatLbl = String(slide.stat_label || slide.statLabel || slide.unit || "").trim();
    const fallbackTitlePunch = trimToPunchPhrase(slide.text || slide.title || "");

    for (let bIdx = 0; bIdx < effectiveBeats.length; bIdx++) {
      const sayChunk = effectiveBeats[bIdx];
      const slot = pickBeatSlot(slideSlots, deckPool, bIdx, globalBeatIdx, prevPhoto);
      prevPhoto = slot.photo;

      // Decide selective viral punch text: keep ~60-70% of beats pure clean photography!
      let beatText = "";
      if (slot.text) {
        beatText = trimToPunchPhrase(slot.text);
      } else if (bIdx === 0 && fallbackTitlePunch) {
        // Only apply title punch on the first beat of a slide if it's a natural key beat
        beatText = fallbackTitlePunch;
      }

      // Enforce clean breathing rhythm: if previous beat already had text and this isn't beat 0 with a stat, keep clean
      const hasStat = bIdx === 0 && Boolean(rawStatVal);
      if (bIdx > 0 && !slot.text && !hasStat) {
        beatText = "";
      }

      const dur = estimateBeatDurationSec(sayChunk, wpm);
      const motion = BEAT_MOTIONS[globalBeatIdx % BEAT_MOTIONS.length];

      const beatSlide = {
        template: "photo_beat",
        layout: slide.layout || "SCAM",
        duration: dur,
        photo: slot.photo,
        motion,
        font_style: String(slide.font_style || fontStyle),
        text_position: String(slide.text_position || "lower"),
        text: beatText,
        bg_blur: 0,
        hide_captions: true,
        say: sayChunk,
      };

      if (slide.act !== undefined) beatSlide.act = slide.act;
      if (slide.dir) beatSlide.dir = slide.dir;
      if (hasStat) {
        beatSlide.stat_value = rawStatVal;
        if (rawStatLbl) beatSlide.stat_label = rawStatLbl;
      }
      if (slot.prompt) beatSlide.prompt = slot.prompt;
      if (slot.search) beatSlide.search = slot.search;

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
