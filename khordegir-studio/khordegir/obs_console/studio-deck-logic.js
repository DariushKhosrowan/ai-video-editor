/**
 * Pure logic helpers for the OBS Live Performance & Retake Studio Deck.
 * Zero DOM dependencies — deterministic & unit-testable via node:test.
 */

import { toFa, formatClockTime, computeSlideCoverage } from "../editor/recording-studio-ui.js";

export function formatSlideShortTitle(slide, slideIdx = 0) {
  if (!slide || typeof slide !== "object") {
    return `اسلاید ${toFa(slideIdx + 1)}`;
  }
  const raw = String(
    slide.title
      || slide.article_title
      || slide.headline
      || slide.text
      || slide.quote
      || slide.label
      || slide.number
      || slide.say
      || "",
  )
    .replace(/\[[^\]]+\]/g, " ")
    .replace(/[*~=_\n]/g, " ")
    .replace(/\s+/g, " ")
    .trim();
  const short = raw ? (raw.length > 26 ? `${raw.slice(0, 26)}…` : raw) : (slide.template || "اسلاید");
  return short;
}

export function getTakesForSlide(manifest, slideIdx) {
  const takes = Array.isArray(manifest?.takes) ? manifest.takes : [];
  return takes.filter((t) => Number(t.slideIndex) === Number(slideIdx));
}

export function resolveSelectedTake(manifest, slideIdx, preferredTakeId = null) {
  const takes = getTakesForSlide(manifest, slideIdx);
  if (!takes.length) return null;
  if (preferredTakeId) {
    const exact = takes.find((t) => t.id === preferredTakeId);
    if (exact) return exact;
  }
  const activeId = manifest?.activeTakeBySlide?.[String(slideIdx)];
  if (activeId) {
    const active = takes.find((t) => t.id === activeId);
    if (active) return active;
  }
  return takes.find((t) => t.approved) || takes[takes.length - 1] || null;
}

export function buildSlideDeckItems(slides = [], manifest = null, steps = []) {
  const cov = computeSlideCoverage(manifest, slides);
  const items = [];
  const total = Math.max(Array.isArray(slides) ? slides.length : 0, cov.totalSlides);
  for (let i = 0; i < total; i += 1) {
    const slide = slides[i] || null;
    const takes = getTakesForSlide(manifest, i);
    const activeTake = cov.activeBySlide[i] || null;
    const stepIndex = Array.isArray(steps)
      ? steps.findIndex((s) => {
          if (Number.isFinite(Number(s?.slideIndex)) && Number(s.slideIndex) >= 0) {
            return Math.floor(Number(s.slideIndex)) === i;
          }
          if (Number.isFinite(Number(s?.slide)) && Number(s.slide) > 0) {
            return Math.floor(Number(s.slide)) - 1 === i;
          }
          return false;
        })
      : -1;
    const markerCount = activeTake && Array.isArray(activeTake.markers) ? activeTake.markers.length : 0;
    const effectiveSec = activeTake ? Number(activeTake.effectiveSec ?? activeTake.durationSec) || 0 : 0;
    items.push({
      slideIndex: i,
      slideNumber: i + 1,
      stepIndex,
      shortTitle: formatSlideShortTitle(slide, i),
      takeCount: takes.length,
      activeTake,
      hasRecording: Boolean(activeTake),
      approved: Boolean(activeTake?.approved),
      hasVideo: Boolean(activeTake?.hasVideo),
      markerCount,
      effectiveSec,
      durationLabel: activeTake ? formatClockTime(effectiveSec) : "—",
    });
  }
  return items;
}

/**
 * Computes exact Pre-Roll audition timing before dropping into live Punch-In recording.
 * When preRollSec > 0 and cursorSec > 0.25, plays [audioStartSec .. punchStartSec]
 * so the speaker matches vocal pitch, tempo, and breathing before recording starts seamlessly.
 */
export function computePreRollWindow(cursorSec, preRollSec = 2.5, takeDurationSec = 10) {
  const dur = Math.max(0.1, Number(takeDurationSec) || 0.1);
  const punchStartSec = +Math.max(0, Math.min(dur - 0.05, Number(cursorSec) || 0)).toFixed(2);
  const requestedRoll = Math.max(0, Math.min(6, Number(preRollSec) || 0));
  if (requestedRoll <= 0 || punchStartSec < 0.25) {
    return {
      hasPreRoll: false,
      audioStartSec: punchStartSec,
      punchStartSec,
      preRollActualSec: 0,
    };
  }
  const audioStartSec = +Math.max(0, punchStartSec - requestedRoll).toFixed(2);
  const preRollActualSec = +Math.max(0, punchStartSec - audioStartSec).toFixed(2);
  return {
    hasPreRoll: preRollActualSec >= 0.25,
    audioStartSec,
    punchStartSec,
    preRollActualSec,
  };
}

/**
 * Determines which slide to focus after saving a fresh take.
 */
export function resolveNextTargetSlide(slides = [], manifest = null, currentSlideIdx = 0, autoAdvance = false) {
  const total = Array.isArray(slides) ? slides.length : 0;
  if (total <= 0) return 0;
  const cur = Math.max(0, Math.min(total - 1, Number(currentSlideIdx) || 0));
  if (!autoAdvance) return cur;

  const cov = computeSlideCoverage(manifest, slides);
  for (let i = cur + 1; i < total; i += 1) {
    if (!cov.activeBySlide[i]) return i;
  }
  return Math.min(total - 1, cur + 1);
}
