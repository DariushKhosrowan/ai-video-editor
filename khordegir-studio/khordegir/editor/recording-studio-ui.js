/**
 * Khordegir Studio — Unified Multi-Track NLE Editor, Live On-Timeline Voice Insert (Punch-In),
 * Rich Keyboard Shortcuts, Active Big Teleprompter, Smart Adaptive Silence Removal,
 * Broadcast 3-Bus Smart Audio Mixer (Voice + BGM Vocal-Pocket + SFX Auto-Duck),
 * and Master Timeline Global BGM Studio UI.
 * Plain ES module (zero external dependencies), used by both /editor/ and /obs/.
 * Backed by /api/projects/:name/recordings/* (real FFmpeg splice, 3-bus NLE mix, adaptive VAD & stitch-export).
 */

import {
  buildSmartBgmClipForTimeline,
  collectTimelineSnapPoints,
  computeClipEnvelopeGain,
  computeTimelineTotalDuration,
  cutRangeFromTimeline,
  deleteClipFromList,
  findMagneticSnapTime,
  getClipDurationSec,
  normalizeMixConfig,
  normalizeTimelineForTake,
  resolveNonOverlappingMove,
  resolveNonOverlappingTrim,
  splitClipAtTime,
} from "../../../lib/nleTimeline.js";
import {
  BROADCAST_SHUTTLE_SPEEDS,
  calculateShuttleSpeed,
  computeLivePrompterStats,
  computeVuPeakLevel,
  resolveAudioScrubWindow,
  resolveLoopRange,
} from "../../../lib/studioPlaybackRecording.js";

const FA_DIGITS = "۰۱۲۳۴۵۶۷۸۹";
export const toFa = (v) => String(v ?? "").replace(/\d/g, (d) => FA_DIGITS[Number(d)] ?? d);

export function formatClockTime(sec) {
  const safe = Math.max(0, Number(sec) || 0);
  const mm = Math.floor(safe / 60);
  const rem = safe - mm * 60;
  const ss = Math.floor(rem);
  const tenths = Math.floor((rem - ss) * 10);
  return `${String(mm).padStart(2, "0")}:${String(ss).padStart(2, "0")}.${tenths}`;
}

export function pickSupportedRecorderMime(withVideo = false) {
  if (typeof MediaRecorder === "undefined" || typeof MediaRecorder.isTypeSupported !== "function") {
    return "";
  }
  const candidates = withVideo
    ? [
        "video/webm;codecs=vp9,opus",
        "video/webm;codecs=vp8,opus",
        "video/webm",
        "video/mp4",
      ]
    : [
        "audio/webm;codecs=opus",
        "audio/webm",
        "audio/ogg;codecs=opus",
        "audio/mp4",
      ];
  for (const mime of candidates) {
    try {
      if (MediaRecorder.isTypeSupported(mime)) return mime;
    } catch {
      // ignore unsupported check
    }
  }
  return "";
}

export function computeSlideCoverage(manifest, slides = []) {
  const takes = Array.isArray(manifest?.takes) ? manifest.takes : [];
  const activeMap = manifest?.activeTakeBySlide && typeof manifest.activeTakeBySlide === "object"
    ? manifest.activeTakeBySlide
    : {};
  const byId = new Map(takes.map((t) => [t.id, t]));
  const totalSlides = Math.max(
    Array.isArray(slides) ? slides.length : 0,
    ...takes.map((t) => (Number(t.slideIndex) || 0) + 1).concat([0]),
  );

  const activeBySlide = {};
  const orderedSegments = [];
  let coveredSlides = 0;
  let totalEffectiveSec = 0;

  for (let i = 0; i < totalSlides; i += 1) {
    const activeId = activeMap[String(i)];
    let chosen = activeId ? byId.get(activeId) : null;
    if (!chosen) {
      const candidates = takes.filter((t) => Number(t.slideIndex) === i);
      chosen = candidates.find((t) => t.approved) || candidates[candidates.length - 1] || null;
    }
    if (chosen) {
      activeBySlide[i] = chosen;
      coveredSlides += 1;
      const eff = Math.max(0.1, Number(chosen.effectiveSec ?? chosen.durationSec) || 0.1);
      const startSec = +totalEffectiveSec.toFixed(2);
      totalEffectiveSec += eff;
      const endSec = +totalEffectiveSec.toFixed(2);
      orderedSegments.push({
        slideIndex: i,
        take: chosen,
        startSec,
        endSec,
        durationSec: +eff.toFixed(2),
      });
    }
  }

  return {
    totalSlides,
    coveredSlides,
    activeBySlide,
    orderedSegments,
    totalEffectiveSec: +totalEffectiveSec.toFixed(2),
  };
}

export function clampPunchRange(durationSec, startSec, endSec, mode = "insert_at_playhead") {
  const dur = Math.max(0.1, Number(durationSec) || 0.1);
  const start = +Math.max(0, Math.min(dur - 0.05, Number(startSec) || 0)).toFixed(2);
  const cleanMode = mode === "replace_range"
    ? "replace_range"
    : (mode === "from_cursor" ? "from_cursor" : "insert_at_playhead");
  let end = dur;
  if (cleanMode === "replace_range") {
    const rawEnd = endSec != null && Number.isFinite(Number(endSec)) ? Number(endSec) : Math.min(dur, start + 2.0);
    end = +Math.max(start + 0.15, Math.min(dur, rawEnd)).toFixed(2);
  } else if (cleanMode === "insert_at_playhead") {
    end = start;
  }
  return { mode: cleanMode, startSec: start, endSec: +end.toFixed(2), durationSec: dur };
}

function slideLabel(slide, index) {
  if (!slide) return `اسلاید ${toFa(index + 1)}`;
  const raw = String(
    slide.title || slide.article_title || slide.headline || slide.text || slide.quote || slide.label || slide.number || slide.say || "",
  ).replace(/\[[^\]]+\]/g, " ").replace(/[*~=_\n]/g, " ").trim();
  const short = raw ? (raw.length > 34 ? `${raw.slice(0, 34)}…` : raw) : (slide.template || "اسلاید");
  return `${toFa(index + 1)}. ${short}`;
}

function extractFullSlidePrompterScript(slide) {
  if (!slide) return "";
  const blocks = [];
  if (slide.say && String(slide.say).trim()) {
    blocks.push(String(slide.say).trim());
  }
  if (Array.isArray(slide.steps)) {
    slide.steps.forEach((step, idx) => {
      const sSay = typeof step === "string" ? step : step?.say;
      if (sSay && String(sSay).trim()) {
        blocks.push(`• گام ${toFa(idx + 1)}: ${String(sSay).trim()}`);
      }
    });
  }
  if (!blocks.length) {
    const fallback = [slide.title || slide.headline || slide.article_title, slide.sub, slide.text || slide.quote]
      .filter(Boolean)
      .join(" — ");
    if (fallback) blocks.push(fallback);
  }
  return blocks.join("\n\n");
}

function encodeTimelineBase64(timeline) {
  try {
    const json = JSON.stringify(timeline || {});
    return btoa(unescape(encodeURIComponent(json)));
  } catch {
    return "";
  }
}

function ensureStudioStyles() {
  if (typeof document === "undefined" || document.getElementById("recStudioInjectedCss")) return;
  const st = document.createElement("style");
  st.id = "recStudioInjectedCss";
  st.textContent = `
    .rec-modal-backdrop { position: fixed; inset: 0; z-index: 1200; background: rgba(4, 7, 14, 0.85); backdrop-filter: blur(8px); display: flex; align-items: center; justify-content: center; padding: 12px; }
    .rec-modal-backdrop.hidden { display: none !important; }
    .rec-modal-card { width: min(1380px, 98vw); max-height: 95vh; background: #0f1522; color: #f8fafc; border: 1px solid rgba(255,255,255,0.14); border-radius: 16px; display: flex; flex-direction: column; overflow: hidden; box-shadow: 0 32px 80px rgba(0,0,0,0.75); direction: rtl; font-family: "Vazirmatn", system-ui, sans-serif; }
    .rec-modal-head { padding: 10px 16px; background: #141c2d; border-bottom: 1px solid rgba(255,255,255,0.09); display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
    .rec-modal-head h3 { margin: 0; font-size: 15px; font-weight: 800; display: flex; align-items: center; gap: 8px; }
    .rec-head-meta { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
    .rec-pill { background: rgba(245, 183, 0, 0.14); color: #fcd34d; border: 1px solid rgba(245, 183, 0, 0.35); border-radius: 999px; padding: 3px 10px; font-size: 11.5px; font-weight: 700; }
    .rec-pill.ok { background: rgba(16, 185, 129, 0.15); color: #6ee7b7; border-color: rgba(16, 185, 129, 0.4); }
    .rec-pill.cyan { background: rgba(56, 189, 248, 0.15); color: #7dd3fc; border-color: rgba(56, 189, 248, 0.4); }

    /* NLE Keyboard Shortcuts Bar */
    .rec-shortcut-bar { padding: 6px 16px; background: #0b101c; border-bottom: 1px solid rgba(255,255,255,0.08); display: flex; align-items: center; gap: 10px; flex-wrap: wrap; font-size: 11px; color: #94a3b8; }
    .rec-kbd-chip { display: inline-flex; align-items: center; gap: 4px; background: rgba(255,255,255,0.04); border: 1px solid rgba(255,255,255,0.1); border-radius: 6px; padding: 2px 7px; color: #cbd5e1; }
    .rec-kbd-chip kbd { background: #1e293b; color: #fcd34d; border: 1px solid rgba(245,183,0,0.35); border-radius: 4px; padding: 0 5px; font-family: monospace; font-size: 10.5px; font-weight: 700; }

    .rec-modal-body { display: grid; grid-template-columns: 255px minmax(0, 1fr); flex: 1; min-height: 0; overflow: hidden; }
    .rec-slides-rail { border-left: 1px solid rgba(255,255,255,0.09); background: #0b101b; overflow-y: auto; padding: 10px; display: flex; flex-direction: column; gap: 6px; }
    .rec-slide-btn { width: 100%; text-align: right; background: #131b2b; color: #e2e8f0; border: 1px solid rgba(255,255,255,0.08); border-radius: 10px; padding: 8px 10px; cursor: pointer; font-family: inherit; transition: border-color 0.15s, background 0.15s; display: flex; flex-direction: column; gap: 4px; }
    .rec-slide-btn:hover { background: #1a2438; }
    .rec-slide-btn.active { border-color: #f5b700; background: rgba(245, 183, 0, 0.12); }
    .rec-slide-btn-top { display: flex; justify-content: space-between; align-items: center; gap: 6px; font-size: 12px; font-weight: 700; }
    .rec-slide-btn-sub { display: flex; justify-content: space-between; font-size: 11px; color: #94a3b8; }
    .rec-dot { width: 8px; height: 8px; border-radius: 50%; background: #475569; flex-shrink: 0; }
    .rec-dot.has { background: #10b981; box-shadow: 0 0 8px rgba(16,185,129,0.7); }
    .rec-workspace { overflow-y: auto; padding: 12px 16px; display: flex; flex-direction: column; gap: 12px; }
    .rec-box { background: #131b2b; border: 1px solid rgba(255,255,255,0.09); border-radius: 12px; padding: 12px 14px; display: flex; flex-direction: column; gap: 10px; }
    .rec-box-head { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; }
    .rec-box-head h4 { margin: 0; font-size: 13.5px; font-weight: 800; color: #f8fafc; }
    .rec-toolbar { display: flex; align-items: center; gap: 7px; flex-wrap: wrap; }
    .rec-btn { display: inline-flex; align-items: center; justify-content: center; gap: 5px; border-radius: 8px; border: 1px solid rgba(255,255,255,0.14); background: #1c263b; color: #f8fafc; padding: 5px 11px; font-family: inherit; font-size: 11.5px; font-weight: 700; cursor: pointer; text-decoration: none; transition: background 0.15s, border-color 0.15s; }
    .rec-btn:hover:not(:disabled) { background: #26334e; }
    .rec-btn:disabled { opacity: 0.45; cursor: not-allowed; }
    .rec-btn.active { border-color: #f5b700; background: rgba(245, 183, 0, 0.22); color: #fde68a; }
    .rec-btn-amber { background: #f5b700; color: #090d14; border-color: #f5b700; }
    .rec-btn-amber:hover:not(:disabled) { background: #fbbf24; }
    .rec-btn-danger { background: #b91c1c; color: #fff; border-color: #ef4444; }
    .rec-btn-danger.pulsing { animation: recPulse 1.1s infinite; }
    .rec-btn-good { background: rgba(16, 185, 129, 0.18); color: #6ee7b7; border-color: rgba(16, 185, 129, 0.45); }
    .rec-btn-cyan { background: rgba(56, 189, 248, 0.16); color: #7dd3fc; border-color: rgba(56, 189, 248, 0.45); }
    .rec-btn-cyan.active { background: #0284c7; color: #fff; border-color: #38bdf8; }
    @keyframes recPulse { 0%,100%{ box-shadow: 0 0 0 0 rgba(239,68,68,0.55);} 50%{ box-shadow: 0 0 0 8px rgba(239,68,68,0);} }
    .rec-vu-track { height: 10px; border-radius: 999px; background: #090d16; border: 1px solid rgba(255,255,255,0.08); overflow: hidden; flex: 1; min-width: 120px; }
    .rec-vu-fill { height: 100%; width: 0%; background: linear-gradient(90deg, #10b981, #f5b700, #ef4444); transition: width 0.06s linear; }
    .rec-script-cue { background: #0c121e; border: 1px solid rgba(255,255,255,0.08); border-radius: 9px; padding: 8px 12px; font-size: 13px; line-height: 1.65; color: #cbd5e1; max-height: 78px; overflow-y: auto; }

    /* Big Active Studio Teleprompter Mode */
    .rec-prompter-panel { background: linear-gradient(180deg, #070b13 0%, #0d1424 100%); border: 2px solid rgba(56, 189, 248, 0.45); border-radius: 14px; padding: 14px; display: flex; flex-direction: column; gap: 12px; box-shadow: 0 18px 46px rgba(0,0,0,0.55); }
    .rec-prompter-panel.hidden { display: none !important; }
    .rec-prompter-viewport { position: relative; background: #04070e; border: 1px solid rgba(255,255,255,0.14); border-radius: 12px; height: 270px; overflow-y: auto; padding: 80px 28px 120px; scroll-behavior: smooth; }
    .rec-prompter-viewport.mirrored { transform: scaleX(-1); }
    .rec-prompter-focus-band { position: sticky; top: 36%; left: 0; right: 0; height: 54px; margin-top: -27px; pointer-events: none; border-top: 2px solid rgba(245, 183, 0, 0.75); border-bottom: 2px solid rgba(245, 183, 0, 0.35); background: linear-gradient(90deg, rgba(245,183,0,0.12), rgba(245,183,0,0.04)); border-radius: 6px; z-index: 2; }
    .rec-prompter-text { position: relative; z-index: 1; color: #f8fafc; font-weight: 800; line-height: 1.85; white-space: pre-wrap; word-break: break-word; text-align: right; transition: font-size 0.12s ease; }
    .rec-prompter-text[dir="ltr"] { text-align: left; font-family: "Inter", "Plus Jakarta Sans", system-ui, sans-serif; line-height: 1.68; }
    .rec-script-cue[dir="ltr"] { text-align: left; font-family: "Inter", system-ui, sans-serif; }
    .rec-prompter-edit { width: 100%; background: #070b14; color: #f8fafc; border: 1px solid rgba(56, 189, 248, 0.45); border-radius: 10px; padding: 12px; font-family: inherit; font-size: 15px; line-height: 1.75; resize: vertical; min-height: 130px; }

    /* Smart Silence Removal Bar */
    .rec-smart-audio-bar { background: linear-gradient(90deg, rgba(16, 185, 129, 0.10), rgba(56, 189, 248, 0.08)); border: 1px solid rgba(16, 185, 129, 0.32); border-radius: 10px; padding: 8px 11px; display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; }

    /* Unified 3-Track NLE Timeline Canvas */
    .rec-wave-wrap { position: relative; background: #070b13; border: 1px solid rgba(56, 189, 248, 0.28); border-radius: 10px; padding: 6px; display: flex; flex-direction: column; gap: 6px; }
    .rec-wave-canvas { width: 100%; height: 210px; display: block; cursor: crosshair; border-radius: 7px; touch-action: none; }
    .rec-nle-toolbar { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; padding: 4px 6px; background: #0c1322; border-radius: 8px; border: 1px solid rgba(255,255,255,0.07); }

    /* Broadcast 3-Bus Smart Audio Mixer & Clip Inspector */
    .rec-mixer-box { background: linear-gradient(180deg, rgba(15, 23, 42, 0.95), rgba(9, 13, 22, 0.95)); border: 1px solid rgba(56, 189, 248, 0.30); border-radius: 10px; padding: 10px 12px; display: flex; flex-direction: column; gap: 9px; }
    .rec-mixer-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(155px, 1fr)); gap: 8px; align-items: end; }
    .rec-clip-inspector { background: rgba(245, 183, 0, 0.07); border: 1px solid rgba(245, 183, 0, 0.28); border-radius: 8px; padding: 7px 10px; display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; font-size: 11.5px; }

    /* Master Multi-Slide Global BGM Timeline */
    .rec-master-bgm-box { background: #0b111e; border: 1px solid rgba(245, 183, 0, 0.30); border-radius: 12px; padding: 12px; display: flex; flex-direction: column; gap: 10px; }
    .rec-master-tl-canvas { width: 100%; height: 118px; display: block; background: #070b13; border: 1px solid rgba(255,255,255,0.12); border-radius: 9px; cursor: ew-resize; touch-action: none; }
    .rec-bgm-controls-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(135px, 1fr)); gap: 8px; align-items: end; }

    .rec-markers-row { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
    .rec-marker-chip { background: rgba(239, 68, 68, 0.16); border: 1px solid rgba(239, 68, 68, 0.45); color: #fca5a5; border-radius: 999px; padding: 3px 9px; font-size: 11px; cursor: pointer; font-family: inherit; }
    .rec-marker-chip:hover { background: rgba(239, 68, 68, 0.3); }
    .rec-punch-box { background: linear-gradient(90deg, rgba(245, 183, 0, 0.09), rgba(239, 68, 68, 0.07)); border: 1px solid rgba(245, 183, 0, 0.38); border-radius: 10px; padding: 10px 12px; display: flex; flex-direction: column; gap: 8px; }
    .rec-takes-list { display: flex; flex-direction: column; gap: 8px; }
    .rec-take-row { background: #0e1422; border: 1px solid rgba(255,255,255,0.08); border-radius: 10px; padding: 8px 11px; display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
    .rec-take-row.active { border-color: #10b981; background: rgba(16, 185, 129, 0.08); }
    .rec-input { background: #090d16; color: #f8fafc; border: 1px solid rgba(255,255,255,0.14); border-radius: 7px; padding: 4px 8px; font-family: inherit; font-size: 12px; }
    .rec-stitch-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 8px; }
    .rec-recipes-row { display: flex; flex-wrap: wrap; gap: 7px; align-items: center; padding: 8px 10px; background: rgba(245, 183, 0, 0.06); border: 1px solid rgba(245, 183, 0, 0.22); border-radius: 10px; }
    .rec-recipe-btn { border: 1px solid rgba(255,255,255,0.16); background: #182235; color: #e2e8f0; border-radius: 8px; padding: 6px 11px; font-family: inherit; font-size: 12px; font-weight: 700; cursor: pointer; transition: border-color 0.15s, background 0.15s; }
    .rec-recipe-btn:hover { background: #22304b; border-color: #f5b700; }
    .rec-recipe-btn.active { background: rgba(245, 183, 0, 0.18); border-color: #f5b700; color: #fde68a; }
    .rec-preview-card { background: #090d16; border: 1px solid rgba(16, 185, 129, 0.32); border-radius: 10px; padding: 10px; display: flex; flex-direction: column; gap: 8px; }
    .rec-preview-card video { width: 100%; max-height: 280px; border-radius: 8px; background: #000; }
    .rec-thumb-wrap { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; background: #0b101b; border: 1px solid rgba(255,255,255,0.1); border-radius: 10px; padding: 9px 11px; }
    .rec-thumb-wrap img { width: 200px; aspect-ratio: 16 / 9; object-fit: cover; border-radius: 7px; border: 1px solid rgba(255,255,255,0.15); }
    .rec-cam-preview { width: 220px; max-height: 124px; border-radius: 8px; background: #000; border: 1px solid rgba(255,255,255,0.12); object-fit: cover; }
    .rec-status-msg { font-size: 12px; color: #cbd5e1; padding: 6px 10px; border-radius: 8px; background: rgba(255,255,255,0.04); }
    .rec-status-msg.err { color: #fca5a5; background: rgba(239, 68, 68, 0.14); border: 1px solid rgba(239, 68, 68, 0.3); }
    .rec-status-msg.ok { color: #6ee7b7; background: rgba(16, 185, 129, 0.14); border: 1px solid rgba(16, 185, 129, 0.3); }

    /* Broadcast Countdown Overlay */
    .rec-countdown-overlay { position: absolute; inset: 0; z-index: 1400; background: rgba(5, 8, 16, 0.88); backdrop-filter: blur(10px); display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 18px; pointer-events: auto; }
    .rec-countdown-overlay.hidden { display: none !important; }
    .rec-countdown-circle { width: 140px; height: 140px; border-radius: 50%; border: 4px solid #ef4444; box-shadow: 0 0 50px rgba(239, 68, 68, 0.55); display: flex; align-items: center; justify-content: center; font-size: 64px; font-weight: 900; color: #fff; background: radial-gradient(circle, rgba(239, 68, 68, 0.25) 0%, rgba(15, 23, 42, 0.95) 70%); animation: recCountPulse 0.9s infinite ease-in-out; }
    .rec-countdown-circle.ready { border-color: #10b981; box-shadow: 0 0 50px rgba(16, 185, 129, 0.65); color: #6ee7b7; font-size: 38px; }
    @keyframes recCountPulse { 0% { transform: scale(0.93); opacity: 0.85; } 50% { transform: scale(1.06); opacity: 1; } 100% { transform: scale(0.93); opacity: 0.85; } }

    /* Broadcast ON AIR & Live Stats */
    .rec-on-air-badge { display: inline-flex; align-items: center; gap: 6px; background: #dc2626; color: #ffffff; padding: 2px 9px; border-radius: 6px; font-size: 11px; font-weight: 900; letter-spacing: 0.5px; animation: recPulse 1s infinite; }
    .rec-on-air-badge.hidden { display: none !important; }

    /* Camera Framing Guides & Mirroring */
    .rec-cam-wrap { position: relative; display: inline-flex; border-radius: 8px; overflow: hidden; background: #000; border: 1px solid rgba(255,255,255,0.14); }
    .rec-cam-preview.mirrored { transform: scaleX(-1); }
    .rec-cam-guides { position: absolute; inset: 0; pointer-events: none; border: 1px dashed rgba(245, 183, 0, 0.45); }
    .rec-cam-guides.hidden { display: none !important; }
    .rec-cam-guide-line-h1 { position: absolute; top: 33.3%; left: 0; right: 0; height: 1px; border-top: 1px dashed rgba(56, 189, 248, 0.45); }
    .rec-cam-guide-line-h2 { position: absolute; top: 66.6%; left: 0; right: 0; height: 1px; border-top: 1px dashed rgba(56, 189, 248, 0.45); }
    .rec-cam-guide-line-v1 { position: absolute; left: 33.3%; top: 0; bottom: 0; width: 1px; border-left: 1px dashed rgba(56, 189, 248, 0.45); }
    .rec-cam-guide-line-v2 { position: absolute; left: 66.6%; top: 0; bottom: 0; width: 1px; border-left: 1px dashed rgba(56, 189, 248, 0.45); }
    .rec-cam-safe-box { position: absolute; inset: 10%; border: 1px solid rgba(245, 183, 0, 0.55); border-radius: 4px; }

    /* Shuttle Speed Bar & Loop Range */
    .rec-speed-group { display: inline-flex; align-items: center; background: rgba(0,0,0,0.4); border: 1px solid rgba(255,255,255,0.12); border-radius: 7px; overflow: hidden; }
    .rec-speed-btn { border: none; background: transparent; color: #94a3b8; padding: 3px 8px; font-size: 11px; font-weight: 700; cursor: pointer; font-family: inherit; }
    .rec-speed-btn:hover { background: rgba(255,255,255,0.08); color: #fff; }
    .rec-speed-btn.active { background: #0284c7; color: #fff; }
    .rec-btn-loop.active { background: rgba(16, 185, 129, 0.28); border-color: #10b981; color: #6ee7b7; }

    /* Keyboard Shortcuts Cheat Sheet Modal */
    .rec-cheatsheet-backdrop { position: fixed; inset: 0; z-index: 1500; background: rgba(2, 6, 14, 0.82); backdrop-filter: blur(8px); display: flex; align-items: center; justify-content: center; padding: 16px; }
    .rec-cheatsheet-backdrop.hidden { display: none !important; }
    .rec-cheatsheet-card { width: min(780px, 95vw); max-height: 85vh; overflow-y: auto; background: #0f172a; border: 1px solid rgba(255,255,255,0.16); border-radius: 14px; padding: 18px 22px; color: #f8fafc; box-shadow: 0 24px 60px rgba(0,0,0,0.8); }
    .rec-cheatsheet-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; margin-top: 14px; }
    .rec-cheat-group { background: #1e293b; border-radius: 10px; padding: 12px; border: 1px solid rgba(255,255,255,0.08); }
    .rec-cheat-group h5 { margin: 0 0 8px 0; font-size: 12.5px; font-weight: 800; color: #fcd34d; display: flex; align-items: center; gap: 6px; }
    .rec-cheat-row { display: flex; align-items: center; justify-content: space-between; font-size: 11.5px; padding: 3px 0; border-bottom: 1px solid rgba(255,255,255,0.05); }

    @media (max-width: 860px) { .rec-modal-body { grid-template-columns: 1fr; } .rec-slides-rail { max-height: 160px; border-left: none; border-bottom: 1px solid rgba(255,255,255,0.09); } }
  `;
  document.head.appendChild(st);
}

export function createRecordingStudioModal(opts = {}) {
  const getProjectName = opts.getProjectName || (() => "");
  const getSlides = opts.getSlides || (() => []);
  const getActiveSlideIndex = opts.getActiveSlideIndex || (() => 0);
  const getActiveStepIndex = opts.getActiveStepIndex || (() => 0);
  const onSelectSlide = opts.onSelectSlide || (() => {});
  const onManifestUpdated = opts.onManifestUpdated || (() => {});
  const onUpdateSlideScript = opts.onUpdateSlideScript || null;

  const st = {
    open: false,
    manifest: { version: 1, activeTakeBySlide: {}, stitchConfig: {}, takes: [], exports: [] },
    selectedSlideIdx: 0,
    selectedTakeId: null,
    cursorSec: 0,
    rangeEndSec: 2,
    punchMode: "insert_at_playhead",
    punchMatchVoice: true,
    recordVideo: false,
    countdownSec: 2,
    isRecording: false,
    isCountingDown: false,
    punchTargetTakeId: null,
    recStartedAt: 0,
    recMarkers: [],
    mediaRecorder: null,
    mediaStream: null,
    audioCtx: null,
    analyser: null,
    vuRaf: 0,
    recTimer: 0,
    chunks: [],
    statusText: "",
    statusKind: "info",
    busyExport: false,
    busyThumb: false,
    busySilenceCut: false,
    busyTelemetry: false,
    busyBakeMix: false,
    playheadSec: 0,
    builtinBgm: [],
    builtinSfx: [],
    audioAssets: [],
    lastThumb: null,
    // Big Active Teleprompter State
    bigPrompterActive: false,
    prompterFontSize: 34,
    prompterSpeed: 1.0,
    prompterVoiceSync: true,
    prompterMirror: false,
    prompterAutoScrolling: false,
    prompterEditingScript: false,
    prompterRaf: 0,
    currentRmsLevel: 0,
    // Per-Take Multi-Track NLE Timeline State
    nleTool: "select", // "select" | "razor"
    nleTimeline: null,
    nleSelectedTrack: "voice",
    nleSelectedClipId: null,
    nleUndoStack: [],
    nleDirty: false,
    nleSaveTimer: 0,
    nleDrag: null,
    nlePreviewPlaying: false,
    nlePreviewRaf: 0,
    nlePreviewNodes: [],
    // Premiere-Style Multi-Track Magnetic Snapping & Image Overlays
    magneticSnap: true,
    activeSnapGuide: null,
    projectImages: [],
    // Master Global BGM Timeline State
    bgmStartSec: 0,
    bgmEndSec: 0,
    bgmOffsetSec: 0,
    bgmFadeInSec: 1.5,
    bgmFadeOutSec: 1.8,
    bgmVolumePct: 20,
    bgmDuckingPct: 65,
    bgmVocalCarveDb: -4.5,
    bgmDuckProfile: "smooth_podcast",
    bgmPreviewPlaying: false,
    bgmPreviewAudio: null,
    bgmPreviewRaf: 0,
    bgmPreviewHeadSec: 0,
    masterDragKind: null,
    // Broadcast Recording & Playback Experience State
    playbackSpeed: 1.0,
    loopRangeActive: false,
    vuPeakDbfs: -48,
    selectedAudioDeviceId: "",
    micTesting: false,
    micTestStream: null,
    camMirror: false,
    camSafeGuides: false,
    discardTakeOnStop: false,
    cheatSheetOpen: false,
  };

  let backdrop = null;
  let dom = {};
  let keydownBound = false;
  let scrubAudioEl = null;
  let scrubTimeout = 0;

  // Broadcast Audio Tone Generator (Cinematic Pre-Roll 440Hz / 880Hz)
  function playCountdownTone(freq = 440, durMs = 90) {
    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (!AudioCtx) return;
      const ctx = new AudioCtx();
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = "sine";
      osc.frequency.setValueAtTime(freq, ctx.currentTime);
      gain.gain.setValueAtTime(0.2, ctx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + durMs / 1000);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start();
      osc.stop(ctx.currentTime + durMs / 1000);
      setTimeout(() => {
        try { void ctx.close(); } catch {}
      }, durMs + 60);
    } catch {}
  }

  function cancelCountdown() {
    st.isCountingDown = false;
    if (dom.countdownOverlay) dom.countdownOverlay.classList.add("hidden");
    cleanupCaptureHandles();
    setStatus("شمارش معکوس ضبط لغو شد.", "info");
  }

  function retakeRecording() {
    if (st.isRecording) {
      st.discardTakeOnStop = true;
      stopLiveRecording();
      setTimeout(() => {
        void startLiveRecording(st.punchTargetTakeId);
      }, 320);
    } else {
      void startLiveRecording(null);
    }
  }

  async function populateAudioInputDevices() {
    if (typeof navigator === "undefined" || !navigator.mediaDevices || !navigator.mediaDevices.enumerateDevices) {
      return;
    }
    try {
      const devices = await navigator.mediaDevices.enumerateDevices();
      const audioInputs = devices.filter((d) => d.kind === "audioinput");
      if (!dom.audioDeviceSel) return;
      const current = dom.audioDeviceSel.value;
      dom.audioDeviceSel.innerHTML = `<option value="">🎙️ میکروفون پیش‌فرض سیستم</option>`;
      audioInputs.forEach((dev, idx) => {
        const opt = document.createElement("option");
        opt.value = dev.deviceId;
        opt.textContent = dev.label ? `🎙️ ${dev.label}` : `🎙️ میکروفون ${toFa(idx + 1)}`;
        dom.audioDeviceSel.appendChild(opt);
      });
      if (current && [...dom.audioDeviceSel.options].some((o) => o.value === current)) {
        dom.audioDeviceSel.value = current;
      }
    } catch {}
  }

  async function toggleMicTest() {
    if (st.micTesting) {
      stopMicTest();
      return;
    }
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setStatus("دسترسی به میکروفون در این مرورگر امکان‌پذیر نیست.", "err");
      return;
    }
    try {
      const audioConstraints = {
        echoCancellation: true,
        noiseSuppression: true,
        autoGainControl: true,
        ...(st.selectedAudioDeviceId ? { deviceId: { exact: st.selectedAudioDeviceId } } : {}),
      };
      const stream = await navigator.mediaDevices.getUserMedia({ audio: audioConstraints, video: false });
      st.micTestStream = stream;
      st.micTesting = true;
      if (dom.btnTestMic) {
        dom.btnTestMic.textContent = "⏹ توقف تست میکروفون";
        dom.btnTestMic.classList.add("active");
      }
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (AudioCtx) {
        st.audioCtx = new AudioCtx();
        const src = st.audioCtx.createMediaStreamSource(stream);
        st.analyser = st.audioCtx.createAnalyser();
        st.analyser.fftSize = 256;
        src.connect(st.analyser);
        const buf = new Uint8Array(st.analyser.frequencyBinCount);
        const tickTest = () => {
          if (!st.micTesting || !st.analyser) return;
          st.analyser.getByteTimeDomainData(buf);
          let sum = 0;
          for (let i = 0; i < buf.length; i += 1) {
            const v = (buf[i] - 128) / 128;
            sum += v * v;
          }
          const rms = Math.sqrt(sum / buf.length);
          const peak = computeVuPeakLevel(rms, st.vuPeakDbfs);
          st.vuPeakDbfs = peak.dbfs;
          const pct = Math.min(100, Math.round(rms * 320));
          if (dom.vuFill) dom.vuFill.style.width = `${pct}%`;
          if (dom.vuDbText) dom.vuDbText.textContent = `${peak.dbfs.toFixed(0)} dB`;
          st.vuRaf = requestAnimationFrame(tickTest);
        };
        st.vuRaf = requestAnimationFrame(tickTest);
      }
      setStatus("🎤 تست زنده میکروفون فعال است؛ صحبت کنید تا سطح سیگنال بررسی شود.", "ok");
    } catch (err) {
      stopMicTest();
      setStatus(`خطا در تست میکروفون: ${err.message}`, "err");
    }
  }

  function stopMicTest() {
    st.micTesting = false;
    if (st.micTestStream) {
      try { st.micTestStream.getTracks().forEach((t) => t.stop()); } catch {}
      st.micTestStream = null;
    }
    if (dom.btnTestMic) {
      dom.btnTestMic.textContent = "🎤 تست میکروفون";
      dom.btnTestMic.classList.remove("active");
    }
    if (dom.vuFill) dom.vuFill.style.width = "0%";
    if (dom.vuDbText) dom.vuDbText.textContent = "-∞ dB";
  }

  function updateSpeedButtonsUi() {
    if (!dom.speedGroup) return;
    dom.speedGroup.querySelectorAll(".rec-speed-btn").forEach((btn) => {
      const sp = Number(btn.getAttribute("data-speed")) || 1.0;
      if (Math.abs(sp - st.playbackSpeed) < 0.05) {
        btn.classList.add("active");
      } else {
        btn.classList.remove("active");
      }
    });
  }

  function updateLoopButtonUi() {
    if (!dom.btnLoopRange) return;
    dom.btnLoopRange.classList.toggle("active", Boolean(st.loopRangeActive));
    dom.btnLoopRange.textContent = st.loopRangeActive ? "🔁 لوپ فعال [In..Out] [/]" : "🔁 لوپ بازه [In..Out] [/]";
  }

  function updateBusMuteButtonsUi() {
    const take = getSelectedTake();
    const tl = ensureTakeNleTimeline(take);
    if (!tl) return;
    const mc = tl.mixConfig || {};
    if (dom.busMuteVoice) {
      dom.busMuteVoice.classList.toggle("active", Boolean(mc.muteVoice));
      dom.busMuteVoice.style.color = mc.muteVoice ? "#ef4444" : "";
    }
    if (dom.busMuteBgm) {
      dom.busMuteBgm.classList.toggle("active", Boolean(mc.muteBgm));
      dom.busMuteBgm.style.color = mc.muteBgm ? "#ef4444" : "";
    }
    if (dom.busMuteSfx) {
      dom.busMuteSfx.classList.toggle("active", Boolean(mc.muteSfx));
      dom.busMuteSfx.style.color = mc.muteSfx ? "#ef4444" : "";
    }
  }

  function toggleCheatSheetModal(show = null) {
    st.cheatSheetOpen = show != null ? Boolean(show) : !st.cheatSheetOpen;
    if (dom.cheatSheetModal) {
      dom.cheatSheetModal.classList.toggle("hidden", !st.cheatSheetOpen);
    }
  }

  function broadcastScrubToStage(slideIndex, timeSec) {
    try {
      const frame = document.getElementById("stageFrame");
      if (frame && frame.contentWindow) {
        frame.contentWindow.postMessage({ cmd: "seek", t: timeSec, fireSfx: false }, "*");
      }
      if (typeof opts.onScrubStage === "function") {
        opts.onScrubStage(timeSec, slideIndex);
      }
    } catch {}
  }

  function performAudioScrub(cursorSec, totalDur, take) {
    if (!take || !take.mediaUrl) return;
    const win = resolveAudioScrubWindow(cursorSec, totalDur, 85);
    if (!scrubAudioEl) {
      scrubAudioEl = new Audio();
      scrubAudioEl.preload = "auto";
    }
    if (scrubAudioEl.src !== take.mediaUrl) {
      scrubAudioEl.src = take.mediaUrl;
    }
    clearTimeout(scrubTimeout);
    try {
      scrubAudioEl.currentTime = win.startSec;
      scrubAudioEl.playbackRate = 1.0;
      scrubAudioEl.volume = 0.65;
      const p = scrubAudioEl.play();
      if (p !== undefined) {
        p.then(() => {
          scrubTimeout = setTimeout(() => {
            if (!st.nlePreviewPlaying) {
              try { scrubAudioEl.pause(); } catch {}
            }
          }, Math.min(120, Math.round(win.durationSec * 1000)));
        }).catch(() => {});
      }
    } catch {}
  }

  function buildDom() {
    if (backdrop) return;
    ensureStudioStyles();
    backdrop = document.createElement("div");
    backdrop.id = "recordingStudioBackdrop";
    backdrop.className = "rec-modal-backdrop hidden";
    backdrop.setAttribute("role", "dialog");
    backdrop.setAttribute("aria-modal", "true");
    backdrop.setAttribute("aria-labelledby", "recStudioTitle");

    backdrop.innerHTML = `
      <div class="rec-modal-card">
        <div class="rec-modal-head">
          <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
            <h3 id="recStudioTitle">🎬 استودیو یکپارچه ضبط، تدوین چهارلایه (NLE)، تایم‌لاین پریمیر و میکسر هوشمند</h3>
            <span id="recOnAirBadge" class="rec-on-air-badge hidden">🔴 ON AIR · ضبط زنده</span>
          </div>
          <div class="rec-head-meta">
            <button id="recBtnCheatSheet" type="button" class="rec-btn" title="راهنمای کامل میانبرهای کیبورد استودیو (میانبر: ?)">⌨ راهنما [?]</button>
            <button id="recBtnOpenCodeSpec" type="button" class="rec-btn" title="باز کردن ویرایشگر جامع کد اسلایدها و پرامپت هوش مصنوعی">💻 کد اسلایدها (AI Spec)</button>
            <button id="recBtnToggleBigPrompter" type="button" class="rec-btn rec-btn-cyan" title="باز کردن تله‌پرامپتر بزرگ استودیویی (میانبر: P)">📜 حالت پرامپت فعال [P]</button>
            <span id="recCoveragePill" class="rec-pill">۰ از ۰ اسلاید</span>
            <span id="recDurationPill" class="rec-pill ok mono-num" dir="ltr">00:00.0</span>
            <button id="recBtnClose" type="button" class="rec-btn">بستن ✕</button>
          </div>
        </div>

        <!-- Rich NLE Keyboard Shortcuts Guide Bar -->
        <div id="recShortcutBar" class="rec-shortcut-bar" aria-label="میانبرهای کیبورد تدوینگر">
          <strong style="color:#fcd34d;">⌨ میانبرهای سریع ادیت:</strong>
          <span class="rec-kbd-chip"><kbd>Space</kbd> پخش/مکث میکس</span>
          <span class="rec-kbd-chip"><kbd>J</kbd>/<kbd>K</kbd>/<kbd>L</kbd> شاتل سرعت</span>
          <span class="rec-kbd-chip"><kbd>/</kbd> لوپ بازه</span>
          <span class="rec-kbd-chip"><kbd>I</kbd> درج فوری صدا</span>
          <span class="rec-kbd-chip"><kbd>R</kbd> شروع/توقف ضبط</span>
          <span class="rec-kbd-chip"><kbd>C</kbd>/<kbd>S</kbd> برش</span>
          <span class="rec-kbd-chip"><kbd>N</kbd> جذب مغناطیسی</span>
          <span class="rec-kbd-chip"><kbd>[</kbd> <kbd>]</kbd> بازه In/Out</span>
          <span class="rec-kbd-chip"><kbd>X</kbd> حذف بازه</span>
          <span class="rec-kbd-chip"><kbd>Del</kbd> حذف کلیپ</span>
          <span class="rec-kbd-chip"><kbd>←</kbd> <kbd>→</kbd> حرکت</span>
          <span class="rec-kbd-chip"><kbd>M</kbd> علامت خطا</span>
          <span class="rec-kbd-chip"><kbd>A</kbd> حذف هوشمند مکث</span>
          <span class="rec-kbd-chip"><kbd>P</kbd> پرامپتر</span>
          <span class="rec-kbd-chip"><kbd>?</kbd> راهنمای کامل</span>
        </div>

        <div class="rec-modal-body">
          <aside id="recSlidesRail" class="rec-slides-rail" aria-label="اسلایدها"></aside>
          <section class="rec-workspace">
            <div id="recStatusBanner" class="rec-status-msg hidden"></div>

            <!-- 0. Active Big Studio Teleprompter Mode -->
            <div id="recBigPrompterPanel" class="rec-prompter-panel hidden">
              <div class="rec-box-head">
                <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
                  <h4 style="color:#7dd3fc;font-size:14.5px;">📜 تله‌پرامپتر بزرگ استودیو — خوانش راحت اسلاید به اسلاید</h4>
                  <span id="recPrompterSlideBadge" class="rec-pill cyan">اسلاید ۱</span>
                  <span id="recPrompterWordStats" class="rec-pill">۰ کلمه · ~۰ ثانیه</span>
                </div>
                <div class="rec-toolbar">
                  <label style="font-size:11.5px;display:inline-flex;align-items:center;gap:4px;">
                    قلم:
                    <input id="recPrompterFontRange" type="range" min="22" max="62" step="2" value="34" style="width:78px;">
                    <span id="recPrompterFontVal" class="mono-num">34px</span>
                  </label>
                  <label style="font-size:11.5px;display:inline-flex;align-items:center;gap:4px;">
                    سرعت:
                    <select id="recPrompterSpeedSel" class="rec-input">
                      <option value="0.6">0.6× (آرام)</option>
                      <option value="0.85">0.85×</option>
                      <option value="1" selected>1.0× (استاندارد)</option>
                      <option value="1.25">1.25× (تند)</option>
                      <option value="1.6">1.6× (سریع)</option>
                    </select>
                  </label>
                  <label style="font-size:11.5px;display:inline-flex;align-items:center;gap:4px;cursor:pointer;">
                    <input id="recPrompterVoiceSync" type="checkbox" checked>
                    <span>🎙️ اسکرول هوشمند با صدا</span>
                  </label>
                  <label style="font-size:11.5px;display:inline-flex;align-items:center;gap:4px;cursor:pointer;">
                    <input id="recPrompterMirror" type="checkbox">
                    <span>🪞 آینه</span>
                  </label>
                  <button id="recBtnPrompterEditScript" type="button" class="rec-btn">✎ ویرایش متن اسلاید</button>
                </div>
              </div>

              <div id="recPrompterViewport" class="rec-prompter-viewport">
                <div class="rec-prompter-focus-band" aria-hidden="true"></div>
                <div id="recPrompterText" class="rec-prompter-text" style="font-size:34px;"></div>
              </div>

              <div id="recPrompterEditWrap" class="hidden" style="display:flex;flex-direction:column;gap:8px;">
                <textarea id="recPrompterTextarea" class="rec-prompter-edit" placeholder="متن گفتار (تله‌پرامپتر) این اسلاید را اینجا بنویسید یا ویرایش کنید..."></textarea>
                <div class="rec-toolbar" style="justify-content:flex-end;">
                  <button id="recBtnPrompterCancelEdit" type="button" class="rec-btn">انصراف</button>
                  <button id="recBtnPrompterSaveEdit" type="button" class="rec-btn rec-btn-amber">💾 ذخیره متن در اسلاید</button>
                </div>
              </div>

              <div class="rec-toolbar" style="justify-content:space-between;">
                <div class="rec-toolbar">
                  <button id="recBtnPrompterPrevSlide" type="button" class="rec-btn">⏮ اسلاید قبلی</button>
                  <button id="recBtnPrompterRecord" type="button" class="rec-btn rec-btn-danger">● شروع ضبط با پرامپت [R]</button>
                  <button id="recBtnPrompterNextSlide" type="button" class="rec-btn rec-btn-good">⏭ اسلاید بعدی</button>
                </div>
                <div class="rec-toolbar">
                  <button id="recBtnPrompterScrollToggle" type="button" class="rec-btn">▶ اسکرول تمرین</button>
                  <button id="recBtnPrompterResetTop" type="button" class="rec-btn">⤒ ابتدای متن</button>
                </div>
              </div>
            </div>

            <!-- 1. Live Per-Slide Recorder -->
            <div class="rec-box">
              <div class="rec-box-head">
                <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
                  <h4 id="recSlideHeading">ضبط برای اسلاید ۱</h4>
                  <span id="recRecStatsBadge" class="rec-pill hidden">۰ کلمه · ۰ کلمه/دقیقه</span>
                </div>
                <div class="rec-toolbar">
                  <select id="recAudioDeviceSel" class="rec-input" title="انتخاب ورودی میکروفون" style="max-width:185px;">
                    <option value="">🎙️ میکروفون پیش‌فرض سیستم</option>
                  </select>
                  <button id="recBtnTestMic" type="button" class="rec-btn" title="تست زنده صدای میکروفون قبل از شروع ضبط">🎤 تست میکروفون</button>
                  <select id="recCaptureMode" class="rec-input" title="نوع ضبط">
                    <option value="audio">🎙️ فقط صدا (میکروفون)</option>
                    <option value="video">📹 تصویر دوربین + صدا</option>
                  </select>
                  <select id="recCountdownSel" class="rec-input" title="شمارش معکوس">
                    <option value="0">بدون مکث</option>
                    <option value="2">۲ ثانیه شمارش</option>
                    <option value="3" selected>۳ ثانیه شمارش سینمایی</option>
                  </select>
                  <label class="rec-btn" style="cursor:pointer;">
                    📁 آپلود فایل برداشت
                    <input id="recUploadFile" type="file" accept="audio/*,video/*" style="display:none;">
                  </label>
                </div>
              </div>
              <div id="recSlideScriptCue" class="rec-script-cue" title="برای باز کردن تله‌پرامپتر بزرگ کلیک کنید" style="cursor:pointer;"></div>
              <div class="rec-toolbar" style="justify-content:space-between;">
                <div class="rec-toolbar">
                  <button id="recBtnStartStop" type="button" class="rec-btn rec-btn-danger">● شروع ضبط این اسلاید [R]</button>
                  <button id="recBtnRetake" type="button" class="rec-btn" disabled title="لغو فوری برداشت در حال ضبط و راه‌اندازی دوباره شمارش معکوس (Shift+R)">🔄 برداشت مجدد فوری [R]</button>
                  <button id="recBtnFlagMistake" type="button" class="rec-btn" disabled title="در هنگام تپق یا خطا کلید M یا این دکمه را بزنید">🚩 علامت خطا [M]</button>
                  <span id="recLiveTimer" class="rec-pill mono-num" dir="ltr">00:00.0</span>
                  <div class="rec-vu-track" title="سطح زنده صدای میکروفون"><div id="recVuFill" class="rec-vu-fill"></div></div>
                  <span id="recVuDbText" class="mono-num" style="font-size:11px;color:#94a3b8;min-width:50px;">-∞ dB</span>
                </div>
                <div id="recCamControls" class="rec-toolbar hidden">
                  <label style="font-size:11.5px;display:inline-flex;align-items:center;gap:4px;cursor:pointer;">
                    <input id="recCamMirror" type="checkbox">
                    <span>🪞 آینه وب‌کم</span>
                  </label>
                  <label style="font-size:11.5px;display:inline-flex;align-items:center;gap:4px;cursor:pointer;">
                    <input id="recCamSafeGuides" type="checkbox">
                    <span>📐 کادر امن و یک‌سوم</span>
                  </label>
                </div>
              </div>
              <div id="recCamWrap" class="rec-cam-wrap hidden">
                <video id="recCamLivePreview" class="rec-cam-preview" muted playsinline autoplay></video>
                <div id="recCamGuides" class="rec-cam-guides hidden">
                  <div class="rec-cam-guide-line-h1"></div>
                  <div class="rec-cam-guide-line-h2"></div>
                  <div class="rec-cam-guide-line-v1"></div>
                  <div class="rec-cam-guide-line-v2"></div>
                  <div class="rec-cam-safe-box" title="کادر امن تصویر (Safe Area)"></div>
                </div>
              </div>
            </div>

            <!-- 2. Unified Multi-Track NLE Timeline Editor + Live On-Timeline Voice Insert + 3-Bus Smart Mixer -->
            <div class="rec-box">
              <div class="rec-box-head">
                <h4>🎞️ میز تدوین یکپارچه سه‌لایه (NLE)، کات و حذف، درج زنده صدا در مکان‌نما و میکسر هوشمند</h4>
                <div class="rec-toolbar">
                  <button id="recBtnPlayNleMix" type="button" class="rec-btn rec-btn-cyan" disabled title="پخش هم‌زمان گفتار تدوین‌شده + موزیک + افکت با داکینگ زنده (Space)">▶ پخش میکس زنده سه‌لایه [Space]</button>
                  <div class="rec-speed-group" id="recSpeedGroup" title="سرعت پخش میکس زنده (میانبر J / K / L)">
                    <button type="button" class="rec-speed-btn" data-speed="0.5">0.5×</button>
                    <button type="button" class="rec-speed-btn" data-speed="0.75">0.75×</button>
                    <button type="button" class="rec-speed-btn active" data-speed="1">1.0×</button>
                    <button type="button" class="rec-speed-btn" data-speed="1.25">1.25×</button>
                    <button type="button" class="rec-speed-btn" data-speed="1.5">1.5×</button>
                    <button type="button" class="rec-speed-btn" data-speed="2">2.0×</button>
                  </div>
                  <button id="recBtnLoopRange" type="button" class="rec-btn rec-btn-loop" title="پخش مکرر بازه انتخاب‌شده In..Out (میانبر: /)">🔁 لوپ بازه [In..Out] [/]</button>
                  <button id="recBtnPlayTake" type="button" class="rec-btn" disabled title="پخش فایل مدیای فعلی">▶ پخش فایل</button>
                  <span id="recCursorReadout" class="rec-pill mono-num" dir="ltr">مکان‌نما: 00:00.0</span>
                  <span id="recPlaybackVuBadge" class="rec-pill mono-num hidden" dir="ltr" title="سطح خروجی میکس زنده">-48.0 dBFS</span>
                </div>
              </div>

              <!-- Smart Adaptive Silence Removal & Audio Intelligence Bar -->
              <div class="rec-smart-audio-bar">
                <div class="rec-toolbar">
                  <strong style="font-size:12px;color:#6ee7b7;">✂ حذف هوشمند مکث‌ها [A]:</strong>
                  <select id="recSilencePreset" class="rec-input" title="حساسیت و سبک حذف مکث‌ها">
                    <option value="balanced" selected>⚖️ استاندارد یوتیوب (مکث‌های > ۰.۴۵ث · پدینگ نرم)</option>
                    <option value="natural">🌿 طبیعی پادکستی (حفظ تنفس‌ها · مکث‌های > ۰.۶۵ث)</option>
                    <option value="youtube_fast">⚡ ریتم تند وایرال (مکث‌های > ۰.۳۴ث · پرانرژی)</option>
                  </select>
                  <button id="recBtnAutoTrimSilence" type="button" class="rec-btn rec-btn-good" disabled>✂ حذف هوشمند مکث‌ها [A]</button>
                </div>
                <div class="rec-toolbar">
                  <button id="recBtnAnalyzeTelemetry" type="button" class="rec-btn" disabled title="اندازه‌گیری بلندی LUFS، نویز کف و پیشنهاد پریست صدا">📊 آنالیز کیفیت صدا (LUFS)</button>
                  <button id="recBtnRevertRaw" type="button" class="rec-btn hidden" title="بازگردانی فوری برداشت به فایل خام اولیه">↩ بازگردانی به ضبط خام اولیه</button>
                </div>
              </div>

              <!-- Unified 4-Track NLE Timeline Canvas & Editing Tools -->
              <div class="rec-wave-wrap">
                <div class="rec-nle-toolbar">
                  <div class="rec-toolbar">
                    <button id="recBtnToolSelect" type="button" class="rec-btn active" title="ابزار انتخاب، حرکت و تغییر طول کلیپ (V)">🖱 انتخاب / حرکت [V]</button>
                    <button id="recBtnToolRazor" type="button" class="rec-btn" title="ابزار تیغ برش روی هر کلیپ با کلیک (C)">🪒 تیغ برش [C]</button>
                    <button id="recBtnSplitPlayhead" type="button" class="rec-btn" disabled title="برش کلیپ در محل مکان‌نما (S)">✂ برش در مکان‌نما [S]</button>
                    <button id="recBtnToggleSnap" type="button" class="rec-btn active" title="روشن/خاموش کردن جذب مغناطیسی به لبه کلیپ‌ها، مکان‌نما و نشانه‌ها (N / Shift+S)">🧲 جذب مغناطیسی [N]</button>
                    <button id="recBtnSetIn" type="button" class="rec-btn" disabled title="تنظیم شروع بازه انتخابی در مکان‌نما ([)">[ شروع بازه</button>
                    <button id="recBtnSetOut" type="button" class="rec-btn" disabled title="تنظیم پایان بازه انتخابی در مکان‌نما (])">] پایان بازه</button>
                    <button id="recBtnCutRange" type="button" class="rec-btn rec-btn-danger" disabled title="کات و حذف کامل بازه انتخابی [In..Out] و چسباندن خودکار ادامه صدا (X)">✂ حذف بازه [In..Out] [X]</button>
                    <button id="recBtnDeleteClip" type="button" class="rec-btn" disabled title="حذف کلیپ انتخاب‌شده با بستن خودکار فاصله (Delete)">🗑 حذف کلیپ [Del]</button>
                    <button id="recBtnUndoNle" type="button" class="rec-btn" disabled title="واگرد آخرین تغییر تایم‌لاین (Ctrl+Z)">↶ واگرد [Ctrl+Z]</button>
                  </div>
                  <div class="rec-toolbar">
                    <span style="font-size:11px;color:#94a3b8;">سکوت لایه‌ها:</span>
                    <button id="recBusMuteVoice" type="button" class="rec-btn" style="padding:2px 7px;font-size:11px;" title="قطع/وصل موقت صدای کلام گوینده (V1)">🎙️ کلام [V1]</button>
                    <button id="recBusMuteBgm" type="button" class="rec-btn" style="padding:2px 7px;font-size:11px;" title="قطع/وصل موقت صدای موزیک پس‌زمینه (A2)">🎵 موزیک [A2]</button>
                    <button id="recBusMuteSfx" type="button" class="rec-btn" style="padding:2px 7px;font-size:11px;" title="قطع/وصل موقت صدای افکت‌ها (A3)">⚡ افکت [A3]</button>
                    <span id="recNleStatusBadge" class="rec-pill cyan">۴ لایه: V2 تصویر · V1 گفتار · A2 موزیک · A3 افکت</span>
                  </div>
                </div>

                <canvas id="recWaveCanvas" class="rec-wave-canvas" width="960" height="236" title="تایم‌لاین چهارلایه: V2 تصویر/B-Roll · V1 گفتار/ویدیو · A2 موزیک پس‌زمینه · A3 افکت صوتی (جذب مغناطیسی پریمیر + جلوگیری از تداخل)"></canvas>
              </div>

              <!-- Live On-Timeline Voice Recording & Instant Splice Bar -->
              <div id="recPunchBox" class="rec-punch-box">
                <div class="rec-toolbar" style="justify-content:space-between;">
                  <strong style="font-size:12.5px;color:#fcd34d;">🎙️ حین ادیت می‌خواهید همین لحظه در مکان‌نما صدای جدیدی ضبط و اضافه کنید؟ (درج طبیعی با تطبیق خودکار صدا + کراس‌فید نرم):</strong>
                  <label style="font-size:11.5px;display:inline-flex;align-items:center;gap:5px;cursor:pointer;" title="هم‌ترازی خودکار بلندی و رنگ صدای جدید با صدای قبلی و کراس‌فید سینوسی بدون تقه">
                    <input id="recPunchMatchVoice" type="checkbox" checked>
                    <span style="color:#6ee7b7;font-weight:700;">🎚 تطبیق خودکار تراز و رنگ صدا + کراس‌فید نرم</span>
                  </label>
                </div>
                <div class="rec-toolbar">
                  <label style="font-size:11.5px;display:flex;align-items:center;gap:5px;">
                    حالت درج در تایم‌لاین:
                    <select id="recPunchModeSel" class="rec-input">
                      <option value="insert_at_playhead" selected>➕ درج صدای جدید در مکان‌نما (Split & Ripple Insert — بدون حذف ادامه صحبت)</option>
                      <option value="replace_range">🔁 جایگزینی فقط بازه انتخابی [In..Out] با صدای جدید (Replace Range)</option>
                      <option value="from_cursor">⏭ جایگزینی از مکان‌نما تا انتهای اسلاید (Overwrite From Cursor)</option>
                    </select>
                  </label>
                  <label style="font-size:11.5px;display:flex;align-items:center;gap:4px;">
                    نقطه درج / شروع [In]:
                    <input id="recPunchStartInp" type="number" dir="ltr" step="0.1" min="0" value="0" class="rec-input" style="width:72px;">
                  </label>
                  <label id="recPunchEndWrap" class="hidden" style="font-size:11.5px;display:flex;align-items:center;gap:4px;">
                    پایان بازه [Out]:
                    <input id="recPunchEndInp" type="number" dir="ltr" step="0.1" min="0.2" value="2" class="rec-input" style="width:72px;">
                  </label>
                  <button id="recBtnPunchIn" type="button" class="rec-btn rec-btn-amber" disabled>● ضبط و درج فوری صدا در مکان‌نما [I]</button>
                </div>
              </div>

              <!-- Broadcast 3-Bus Smart Audio Mixer & Multi-Track Layer Controls -->
              <div class="rec-mixer-box">
                <div class="rec-box-head">
                  <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
                    <strong style="font-size:12.5px;color:#7dd3fc;">🎛️ میکسر و لایه‌های چندگانه (V2 تصاویر + V1 گفتار + A2 موزیک + A3 افکت):</strong>
                    <span class="rec-pill ok">Premiere Snapping + Voice-First LUFS + Vocal-Pocket EQ</span>
                  </div>
                  <div class="rec-toolbar">
                    <select id="recNleImageSelect" class="rec-input" title="انتخاب تصویر پروژه برای درج در لایه V2">
                      <option value="">🖼️ انتخاب تصویر پروژه (V2)...</option>
                    </select>
                    <button id="recBtnAddNleImage" type="button" class="rec-btn" disabled>+ درج تصویر (V2)</button>
                    <label class="rec-btn" style="cursor:pointer;" title="آپلود تصویر جدید به پروژه">
                      📁 آپلود تصویر
                      <input id="recUploadImageInput" type="file" accept="image/*" style="display:none;">
                    </label>
                    <select id="recNleBgmSelect" class="rec-input" title="انتخاب موزیک برای لایه A2 این اسلاید">
                      <option value="">🎵 انتخاب موزیک اسلاید...</option>
                    </select>
                    <button id="recBtnAddNleBgm" type="button" class="rec-btn" disabled>+ افزودن موزیک (A2)</button>
                    <select id="recNleSfxSelect" class="rec-input" title="انتخاب افکت صوتی برای درج در مکان‌نما (A3)">
                      <option value="">⚡ انتخاب افکت صوتی...</option>
                    </select>
                    <button id="recBtnAddNleSfx" type="button" class="rec-btn" disabled>+ درج افکت در مکان‌نما (A3)</button>
                    <label class="rec-btn" style="cursor:pointer;" title="آپلود افکت صوتی یا موزیک دلخواه">
                      📁 آپلود افکت/صدا
                      <input id="recUploadSfxInput" type="file" accept="audio/*" style="display:none;">
                    </label>
                  </div>
                </div>

                <!-- Selected Clip Inspector -->
                <div id="recClipInspector" class="rec-clip-inspector">
                  <span id="recClipInspectorTitle" style="color:#fcd34d;font-weight:700;">کلیپ انتخابی: گفتار اصلی (V1)</span>
                  <div class="rec-toolbar">
                    <label id="recClipVolWrap" style="display:inline-flex;align-items:center;gap:4px;">
                      بلندی کلیپ:
                      <input id="recClipVolRange" type="range" min="5" max="150" step="5" value="100" style="width:74px;">
                      <span id="recClipVolVal" class="mono-num">100%</span>
                    </label>
                    <label id="recClipImgPosWrap" class="hidden" style="display:inline-flex;align-items:center;gap:4px;">
                      جایگاه تصویر:
                      <select id="recClipImgPosSel" class="rec-input" style="padding:2px 6px;">
                        <option value="bottom_right" selected>پایین راست</option>
                        <option value="bottom_left">پایین چپ</option>
                        <option value="top_right">بالا راست</option>
                        <option value="top_left">بالا چپ</option>
                        <option value="center">مرکز تصویر</option>
                        <option value="fullscreen">تمام صفحه</option>
                      </select>
                    </label>
                    <label id="recClipImgScaleWrap" class="hidden" style="display:inline-flex;align-items:center;gap:4px;">
                      اندازه تصویر:
                      <input id="recClipScaleRange" type="range" min="15" max="100" step="5" value="45" style="width:68px;">
                      <span id="recClipScaleVal" class="mono-num">45%</span>
                    </label>
                    <label style="display:inline-flex;align-items:center;gap:4px;">
                      Fade-In:
                      <input id="recClipFadeInInp" type="number" dir="ltr" min="0" max="10" step="0.05" value="0.02" class="rec-input" style="width:58px;">
                    </label>
                    <label style="display:inline-flex;align-items:center;gap:4px;">
                      Fade-Out:
                      <input id="recClipFadeOutInp" type="number" dir="ltr" min="0" max="10" step="0.05" value="0.04" class="rec-input" style="width:58px;">
                    </label>
                    <label id="recClipDuckWrap" class="hidden" style="display:inline-flex;align-items:center;gap:4px;">
                      داکینگ زیر کلام:
                      <input id="recClipDuckRange" type="range" min="0" max="90" step="5" value="68" style="width:68px;">
                      <span id="recClipDuckVal" class="mono-num">68%</span>
                    </label>
                  </div>
                </div>

                <!-- 3-Bus Smart Mixing Parameters -->
                <div class="rec-mixer-grid">
                  <label style="font-size:11.5px;display:flex;flex-direction:column;gap:4px;">
                    <span>🎙️ قدرت صدای اصلی گوینده: <strong id="recMixVoiceGainVal" class="mono-num">105%</strong></span>
                    <input id="recMixVoiceGain" type="range" min="75" max="155" step="5" value="105">
                  </label>
                  <label style="font-size:11.5px;display:flex;flex-direction:column;gap:4px;" title="ایجاد حفره هوشمند در فرکانس ۱.۸۵ کیلوهرتز موزیک تا صدای گوینده کاملاً شفاف و جلو بماند">
                    <span>🎵 حفره فرکانسی کلام در موزیک (1.85kHz): <strong id="recMixVocalCarveVal" class="mono-num">-4.5 dB</strong></span>
                    <input id="recMixVocalCarve" type="range" min="-9" max="0" step="0.5" value="-4.5">
                  </label>
                  <label style="font-size:11.5px;display:flex;flex-direction:column;gap:4px;">
                    <span>📉 پروفایل داکینگ هوشمند زیر کلام</span>
                    <select id="recMixDuckProfile" class="rec-input">
                      <option value="smooth_podcast" selected>📻 پادکستی نرم (حمله ۲۴ms · رهاسازی ۸۲۰ms)</option>
                      <option value="fast_youtube">⚡ یوتیوبی سریع (حمله ۱۴ms · رهاسازی ۵۲۰ms)</option>
                      <option value="cinematic_slow">🎬 سینمایی آرام (حمله ۴۵ms · رهاسازی ۱۱۵۰ms)</option>
                    </select>
                  </label>
                  <label style="font-size:11.5px;display:flex;flex-direction:column;gap:4px;">
                    <span>⚡ تراز کل افکت‌های صوتی (SFX Bus): <strong id="recMixSfxGainVal" class="mono-num">65%</strong></span>
                    <input id="recMixSfxGain" type="range" min="20" max="120" step="5" value="65">
                  </label>
                </div>

                <div class="rec-toolbar" style="justify-content:space-between;">
                  <label style="font-size:11.5px;display:inline-flex;align-items:center;gap:6px;cursor:pointer;">
                    <input id="recMixSfxSmartDuck" type="checkbox" checked>
                    <span>🛡️ نرم‌کننده تیزی افکت (2.2kHz Tamer) + کاهش خودکار افکت هنگام صحبت گوینده (SFX Auto-Duck)</span>
                  </label>
                  <button id="recBtnBakeSlideMix" type="button" class="rec-btn rec-btn-amber" disabled>🎬 اعمال و پخت میکس سه‌لایه این اسلاید (FFmpeg)</button>
                </div>
              </div>

              <div id="recMediaPlayerWrap" class="hidden">
                <audio id="recAudioPlayer" controls style="width:100%;height:34px;"></audio>
                <video id="recVideoPlayer" controls class="hidden" style="width:100%;max-height:220px;border-radius:8px;background:#000;"></video>
              </div>
              <div id="recMarkersRow" class="rec-markers-row"></div>
              <div id="recTakesList" class="rec-takes-list"></div>
            </div>

            <!-- 3. Multi-Slide FFmpeg + Master Post-Recording Global BGM Timeline Suite -->
            <div class="rec-box">
              <div class="rec-box-head">
                <h4>🎬 تایم‌لاین سراسری پس از ضبط، موزیک پس‌زمینه یکپارچه و خروجی نهایی استودیو</h4>
                <span id="recStitchSummary" class="rec-pill">۰ بخش فعال آمادهٔ اتصال</span>
              </div>

              <!-- Master Post-Recording Multi-Slide & Global BGM Timeline Editor -->
              <div class="rec-master-bgm-box">
                <div class="rec-box-head">
                  <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
                    <strong style="font-size:13px;color:#fcd34d;">🎵 تایم‌لاین حرفه‌ای موزیک پس‌زمینه سراسری (با حفره فرکانسی کلام + داکینگ سه‌باس):</strong>
                    <span id="recBgmTimelineBadge" class="rec-pill">کل تایم‌لاین: 00:00.0</span>
                  </div>
                  <div class="rec-toolbar">
                    <label class="rec-btn" style="cursor:pointer;" title="آپلود فایل موزیک دلخواه (MP3/WAV/OGG/M4A)">
                      📁 آپلود موزیک دلخواه
                      <input id="recUploadBgmInput" type="file" accept="audio/*" style="display:none;">
                    </label>
                    <button id="recBtnPreviewMasterBgm" type="button" class="rec-btn rec-btn-good">▶ پیش‌نمایش زنده موزیک و اسلایدها</button>
                    <button id="recBtnBgmSpanAll" type="button" class="rec-btn" title="تنظیم موزیک روی کل بازه شروع تا پایان ویدیو">↔ پوشش کل ویدیو</button>
                  </div>
                </div>

                <canvas id="recMasterTimelineCanvas" class="rec-master-tl-canvas" width="900" height="118" title="تایم‌لاین سراسری: دستگیره‌های چپ و راست نوار موزیک را بکشید تا جای دقیق شروع، پایان، ورود و خروج موزیک تنظیم شود"></canvas>

                <div class="rec-bgm-controls-grid">
                  <label style="font-size:11.5px;display:flex;flex-direction:column;gap:4px;grid-column: span 2;">
                    <span>انتخاب موزیک پس‌زمینه سراسری</span>
                    <select id="recGlobalBgm" class="rec-input">
                      <option value="">بدون موزیک سراسری (فقط صدای اسلایدها)</option>
                    </select>
                  </label>
                  <label style="font-size:11.5px;display:flex;flex-direction:column;gap:4px;">
                    <span>از کجا (شروع در ویدیو · ثانیه)</span>
                    <input id="recBgmStartSec" type="number" dir="ltr" min="0" step="0.5" value="0" class="rec-input">
                  </label>
                  <label style="font-size:11.5px;display:flex;flex-direction:column;gap:4px;">
                    <span>تا کجا (پایان در ویدیو · ۰=تا آخر)</span>
                    <input id="recBgmEndSec" type="number" dir="ltr" min="0" step="0.5" value="0" class="rec-input">
                  </label>
                  <label style="font-size:11.5px;display:flex;flex-direction:column;gap:4px;">
                    <span>ورود نرم (Fade-In ثانیه)</span>
                    <input id="recBgmFadeInSec" type="number" dir="ltr" min="0" max="15" step="0.2" value="1.5" class="rec-input">
                  </label>
                  <label style="font-size:11.5px;display:flex;flex-direction:column;gap:4px;">
                    <span>خروج نرم (Fade-Out ثانیه)</span>
                    <input id="recBgmFadeOutSec" type="number" dir="ltr" min="0" max="15" step="0.2" value="1.8" class="rec-input">
                  </label>
                  <label style="font-size:11.5px;display:flex;flex-direction:column;gap:4px;">
                    <span>آفست شروع از فایل موزیک (ثانیه)</span>
                    <input id="recBgmOffsetSec" type="number" dir="ltr" min="0" step="0.5" value="0" class="rec-input">
                  </label>
                  <label style="font-size:11.5px;display:flex;flex-direction:column;gap:4px;">
                    <span>بلندی موزیک: <strong id="recBgmVolVal" class="mono-num">20%</strong></span>
                    <input id="recBgmVolume" type="range" min="4" max="80" step="2" value="20">
                  </label>
                  <label style="font-size:11.5px;display:flex;flex-direction:column;gap:4px;">
                    <span>کاهش زیر صدای گوینده (Ducking): <strong id="recBgmDuckVal" class="mono-num">65%</strong></span>
                    <input id="recBgmDucking" type="range" min="0" max="90" step="5" value="65">
                  </label>
                </div>
              </div>

              <div class="rec-recipes-row" aria-label="پریست‌های سریع یک‌کلیک">
                <span style="font-size:12px;color:#fcd34d;font-weight:700;">⚡ دستور پخت فوری:</span>
                <button id="recRecipeYoutube" type="button" class="rec-recipe-btn active">🎬 ویدیوی کامل یوتیوب (16:9)</button>
                <button id="recRecipeShorts" type="button" class="rec-recipe-btn">📱 شورتس / ریلز عمودی (9:16)</button>
                <button id="recRecipePodcast" type="button" class="rec-recipe-btn">🎙️ پادکست کامل (صدا + مستر)</button>
              </div>

              <div class="rec-stitch-grid">
                <label style="font-size:12px;display:flex;flex-direction:column;gap:4px;">
                  <span>گرافیک اسلایدها</span>
                  <select id="recRenderMode" class="rec-input">
                    <option value="animated" selected>🎨 اسلایدهای متحرک خرده‌گیر (کیفیت کامل)</option>
                    <option value="fast">⚡ اسلاید گرافیکی سریع (تک‌فریم + حرکت)</option>
                    <option value="solid">⬛ بدون گرافیک اسلاید (فقط وب‌کم/زمینه)</option>
                  </select>
                </label>
                <label style="font-size:12px;display:flex;flex-direction:column;gap:4px;">
                  <span>چیدمان دوربین (PiP)</span>
                  <select id="recCameraMode" class="rec-input">
                    <option value="auto" selected>🤖 هوشمند طبق چیدمان اسلاید (SCAM پی‌آی‌پی)</option>
                    <option value="pip">🖼️ همیشه اسلاید + وب‌کم گوشه تصویر</option>
                    <option value="slide_only">🖥 فقط گرافیک اسلایدها</option>
                    <option value="cam_only">📹 فقط تصویر دوربین (اگر ضبط شده)</option>
                  </select>
                </label>
                <label style="font-size:12px;display:flex;flex-direction:column;gap:4px;">
                  <span>صداسازی استودیو (EQ + کمپرسور + DSP)</span>
                  <select id="recVoicePreset" class="rec-input">
                    <option value="youtube-crisp" selected>🎙️ صدای شفاف یوتیوبی</option>
                    <option value="podcast-warm">📻 صدای گرم پادکستی</option>
                    <option value="clean-denoise">🧹 حذف نویز محیط</option>
                    <option value="de-esser-cinema">🎬 ضد سوت «س/ش» (De-Esser سینمایی)</option>
                    <option value="room-deverb-gate">🚪 حذف اکو و گیت سکوت اتاق</option>
                    <option value="radio-master-punch">⚡ مسترینگ رادیویی پرقدرت (Punch)</option>
                    <option value="raw">صدا خام (بدون تغییر)</option>
                  </select>
                </label>
                <label style="font-size:12px;display:flex;flex-direction:column;gap:4px;">
                  <span>زیرنویس خودکار (SRT + چسبیده)</span>
                  <select id="recCaptionStyle" class="rec-input">
                    <option value="youtube-clean" selected>💬 زیرنویس خوانای یوتیوب</option>
                    <option value="shorts-bold">🔥 زیرنویس درشت وایرال شورتس</option>
                    <option value="minimal">✨ زیرنویس مینیمال</option>
                    <option value="none">بدون زیرنویس چسبیده</option>
                  </select>
                </label>
                <label style="font-size:12px;display:flex;flex-direction:column;gap:4px;">
                  <span>فرمت و انیمیشن گذار (Xfade)</span>
                  <div style="display:flex;gap:6px;">
                    <select id="recExportFormat" class="rec-input" style="flex:1;">
                      <option value="mp4">MP4 (H.264)</option>
                      <option value="webm">WebM (VP8)</option>
                      <option value="wav">WAV (صدا)</option>
                    </select>
                    <select id="recVideoTransition" class="rec-input" style="flex:1;" title="افکت گذار تصویری بین اسلایدها">
                      <option value="fade" selected>✨ فید نرم (Fade)</option>
                      <option value="dissolve">🌫️ دیزالو (Dissolve)</option>
                      <option value="wipeleft">⬅️ وایپ چپ (Wipe Left)</option>
                      <option value="wiperight">➡️ وایپ راست (Wipe Right)</option>
                      <option value="slideup">⬆️ اسلاید بالا (Slide Up)</option>
                      <option value="circleopen">⭕ دایره بازشونده (Circle)</option>
                      <option value="cut">✂ کات مستقیم (Cut)</option>
                    </select>
                  </div>
                </label>
                <label style="font-size:12px;display:flex;flex-direction:column;gap:4px;">
                  <span>رنگ‌پردازی سینمایی (Color Grade LUT)</span>
                  <select id="recColorGrade" class="rec-input">
                    <option value="none" selected>🎨 رنگ طبیعی استاندارد</option>
                    <option value="cinema-teal-orange">🎬 سینمایی تیل و نارنجی (Teal & Orange)</option>
                    <option value="warm-studio">☀️ استودیو گرم و طلایی (Warm Studio)</option>
                    <option value="crisp-doc">💎 مستند شفاف و کنتراست بالا (Crisp Doc)</option>
                    <option value="vintage-film">🎞️ فیلم کلاسیک آنالوگ (Vintage Film)</option>
                  </select>
                </label>
                <label style="font-size:12px;display:flex;flex-direction:column;gap:4px;">
                  <span>شتاب ریتم کلی ویدیو (Smart Pacing)</span>
                  <select id="recPacingSpeed" class="rec-input">
                    <option value="0.95">0.95× (آرام‌تر و شمرده)</option>
                    <option value="1" selected>1.00× (سرعت طبیعی ضبط)</option>
                    <option value="1.05">1.05× (ریتم تندتر یوتیوب · +۵٪)</option>
                    <option value="1.1">1.10× (ریتم پرانرژی · +۱۰٪)</option>
                    <option value="1.15">1.15× (ریتم شورتس/ریلز · +۱۵٪)</option>
                  </select>
                </label>
                <div id="recLogoBox" style="font-size:12px;display:flex;flex-direction:column;gap:4px;min-width:0;" title="لوگو در گوشهٔ پایین-راست ویدیوی نهایی، نیمه‌شفاف. پیش‌فرض‌ها از Preferences → Logo استودیو">
                  <label style="display:flex;align-items:center;gap:6px;cursor:pointer;">
                    <input id="recLogoOn" type="checkbox" checked>
                    <span>واترمارک لوگو (پایین-راست)</span>
                    <img id="recLogoThumb" alt="" style="height:22px;width:auto;margin-inline-start:auto;border-radius:3px;background:#222;">
                  </label>
                  <div dir="ltr" style="display:flex;align-items:center;gap:6px;">
                    <span style="flex:none;width:48px;">Opacity</span>
                    <input id="recLogoOpacity" type="range" min="0" max="1" step="0.05" value="0.35" style="flex:1;min-width:0;width:40px;">
                    <b id="recLogoOpacityVal" style="flex:none;width:34px;text-align:end;">35%</b>
                  </div>
                  <div dir="ltr" style="display:flex;align-items:center;gap:6px;">
                    <span style="flex:none;width:48px;">Size</span>
                    <input id="recLogoSize" type="range" min="4" max="30" step="1" value="12" style="flex:1;min-width:0;width:40px;">
                    <b id="recLogoSizeVal" style="flex:none;width:34px;text-align:end;">12%</b>
                  </div>
                </div>
                <label style="font-size:12px;display:flex;flex-direction:column;gap:4px;">
                  <span>ابعاد تصویر</span>
                  <select id="recExportRes" class="rec-input">
                    <option value="1920x1080">Full HD 16:9 (1920×1080)</option>
                    <option value="1280x720">HD 16:9 (1280×720)</option>
                    <option value="1080x1920">Shorts / Reels 9:16 (1080×1920)</option>
                    <option value="1080x1080">Square 1:1 (1080×1080)</option>
                  </select>
                </label>
                <label style="font-size:12px;display:flex;flex-direction:column;gap:4px;">
                  <span>کراس‌فید صدا (ثانیه)</span>
                  <input id="recExportCrossfade" type="number" dir="ltr" min="0" max="0.45" step="0.02" value="0.12" class="rec-input">
                </label>
              </div>
              <div class="rec-toolbar" style="justify-content:space-between;">
                <label style="font-size:12px;display:inline-flex;align-items:center;gap:6px;cursor:pointer;">
                  <input id="recExportNorm" type="checkbox" checked>
                  <span>هم‌ترازی استاندارد بلندی صدا (Voice-First EBU R128 · -16 LUFS)</span>
                </label>
                <div class="rec-toolbar">
                  <button id="recBtnShowChapters" type="button" class="rec-btn" title="تولید خودکار فصل‌بندی زمانی یوتیوب و امتیاز نگهداشت مخاطب">📑 فصل‌بندی و سئوی یوتیوب</button>
                  <button id="recBtnGenThumb" type="button" class="rec-btn" title="ساخت تصویر تامبنیل یوتیوب 1280×720 از اسلاید انتخاب‌شده">🖼️ ساخت تامبنیل یوتیوب</button>
                  <a id="recBtnDownloadSrt" class="rec-btn" href="#" target="_blank" rel="noopener">💬 دانلود زیرنویس (.SRT)</a>
                  <button id="recBtnStitchExport" type="button" class="rec-btn rec-btn-amber">🎬 مونتاژ و ساخت فایل نهایی</button>
                </div>
              </div>
              <div id="recChaptersWrap" class="rec-punch-box hidden">
                <div class="rec-toolbar" style="justify-content:space-between;">
                  <strong id="recChaptersTitle" style="font-size:12px;color:#fcd34d;">📑 فصل‌بندی هوشمند یوتیوب (Chapters) + هشتگ‌های سئو:</strong>
                  <button id="recBtnCopyChapters" type="button" class="rec-btn">📋 کپی توضیحات یوتیوب</button>
                </div>
                <textarea id="recChaptersText" class="rec-input" rows="5" readonly style="width:100%;font-size:11.5px;line-height:1.6;resize:vertical;"></textarea>
              </div>
              <div id="recThumbPreviewWrap" class="rec-thumb-wrap hidden"></div>
              <div id="recExportsList" class="rec-takes-list"></div>
            </div>
          </section>
        </div>

        <!-- Cinematic Broadcast Countdown Overlay -->
        <div id="recCountdownOverlay" class="rec-countdown-overlay hidden">
          <div id="recCountdownCircle" class="rec-countdown-circle">۳</div>
          <div style="text-align:center;">
            <h3 id="recCountdownTitle" style="margin:0;font-size:20px;color:#fff;font-weight:800;">آماده برای ضبط...</h3>
            <p id="recCountdownSub" style="margin:6px 0 0;font-size:13px;color:#94a3b8;">در حال آماده‌سازی برداشت استودیو و تنظیم سطح صدا</p>
          </div>
          <button id="recBtnCancelCountdown" type="button" class="rec-btn" style="background:#1e293b;border-color:rgba(255,255,255,0.2);padding:7px 18px;font-size:13px;">انصراف از ضبط [Esc]</button>
        </div>

        <!-- Full Keyboard Shortcuts Cheat Sheet Modal -->
        <div id="recCheatSheetModal" class="rec-cheatsheet-backdrop hidden">
          <div class="rec-cheatsheet-card">
            <div class="rec-box-head">
              <h4 style="color:#fcd34d;font-size:15px;display:flex;align-items:center;gap:8px;">⌨ راهنمای کامل کلیدهای میانبر استودیو پخش و ضبط حرفه‌ای</h4>
              <button id="recBtnCloseCheatSheet" type="button" class="rec-btn">بستن [Esc] ✕</button>
            </div>
            <div class="rec-cheatsheet-grid">
              <div class="rec-cheat-group">
                <h5>🎙️ ضبط و تله‌پرامپتر</h5>
                <div class="rec-cheat-row"><span>شروع / پایان ضبط</span><span class="rec-kbd-chip"><kbd>R</kbd></span></div>
                <div class="rec-cheat-row"><span>برداشت مجدد فوری</span><span class="rec-kbd-chip"><kbd>Shift+R</kbd></span></div>
                <div class="rec-cheat-row"><span>درج فوری صدا در مکان‌نما</span><span class="rec-kbd-chip"><kbd>I</kbd></span></div>
                <div class="rec-cheat-row"><span>علامت‌گذاری تپق و خطا</span><span class="rec-kbd-chip"><kbd>M</kbd></span></div>
                <div class="rec-cheat-row"><span>تله‌پرامپتر بزرگ</span><span class="rec-kbd-chip"><kbd>P</kbd></span></div>
                <div class="rec-cheat-row"><span>انصراف از شمارش معکوس</span><span class="rec-kbd-chip"><kbd>Esc</kbd></span></div>
              </div>
              <div class="rec-cheat-group">
                <h5>⏯ پخش و شاتل صوتی (J-K-L)</h5>
                <div class="rec-cheat-row"><span>پخش / مکث میکس زنده</span><span class="rec-kbd-chip"><kbd>Space</kbd></span></div>
                <div class="rec-cheat-row"><span>کاهش سرعت / شاتل عقب</span><span class="rec-kbd-chip"><kbd>J</kbd></span></div>
                <div class="rec-cheat-row"><span>توقف کامل پخش</span><span class="rec-kbd-chip"><kbd>K</kbd></span></div>
                <div class="rec-cheat-row"><span>افزایش سرعت / شاتل جلو</span><span class="rec-kbd-chip"><kbd>L</kbd></span></div>
                <div class="rec-cheat-row"><span>پخش مکرر بازه (لوپ)</span><span class="rec-kbd-chip"><kbd>/</kbd></span></div>
                <div class="rec-cheat-row"><span>پرش مکانی در تایم‌لاین</span><span class="rec-kbd-chip"><kbd>←</kbd> <kbd>→</kbd></span></div>
              </div>
              <div class="rec-cheat-group">
                <h5>✂ تدوین تایم‌لاین (NLE)</h5>
                <div class="rec-cheat-row"><span>ابزار انتخاب و حرکت</span><span class="rec-kbd-chip"><kbd>V</kbd></span></div>
                <div class="rec-cheat-row"><span>تیغ برش مستقیم</span><span class="rec-kbd-chip"><kbd>C</kbd></span></div>
                <div class="rec-cheat-row"><span>برش در محل مکان‌نما</span><span class="rec-kbd-chip"><kbd>S</kbd></span></div>
                <div class="rec-cheat-row"><span>جذب مغناطیسی پریمیر</span><span class="rec-kbd-chip"><kbd>N</kbd></span></div>
                <div class="rec-cheat-row"><span>شروع بازه انتخابی [In]</span><span class="rec-kbd-chip"><kbd>[</kbd></span></div>
                <div class="rec-cheat-row"><span>پایان بازه انتخابی [Out]</span><span class="rec-kbd-chip"><kbd>]</kbd></span></div>
                <div class="rec-cheat-row"><span>حذف کامل بازه انتخابی</span><span class="rec-kbd-chip"><kbd>X</kbd></span></div>
                <div class="rec-cheat-row"><span>حذف کلیپ انتخاب‌شده</span><span class="rec-kbd-chip"><kbd>Del</kbd></span></div>
                <div class="rec-cheat-row"><span>واگرد (Undo)</span><span class="rec-kbd-chip"><kbd>Ctrl+Z</kbd></span></div>
              </div>
            </div>
          </div>
        </div>
      </div>
    `;
    document.body.appendChild(backdrop);

    dom = {
      btnClose: backdrop.querySelector("#recBtnClose"),
      onAirBadge: backdrop.querySelector("#recOnAirBadge"),
      btnCheatSheet: backdrop.querySelector("#recBtnCheatSheet"),
      cheatSheetModal: backdrop.querySelector("#recCheatSheetModal"),
      btnCloseCheatSheet: backdrop.querySelector("#recBtnCloseCheatSheet"),
      btnToggleBigPrompter: backdrop.querySelector("#recBtnToggleBigPrompter"),
      bigPrompterPanel: backdrop.querySelector("#recBigPrompterPanel"),
      prompterSlideBadge: backdrop.querySelector("#recPrompterSlideBadge"),
      prompterWordStats: backdrop.querySelector("#recPrompterWordStats"),
      prompterFontRange: backdrop.querySelector("#recPrompterFontRange"),
      prompterFontVal: backdrop.querySelector("#recPrompterFontVal"),
      prompterSpeedSel: backdrop.querySelector("#recPrompterSpeedSel"),
      prompterVoiceSync: backdrop.querySelector("#recPrompterVoiceSync"),
      prompterMirror: backdrop.querySelector("#recPrompterMirror"),
      btnPrompterEditScript: backdrop.querySelector("#recBtnPrompterEditScript"),
      prompterViewport: backdrop.querySelector("#recPrompterViewport"),
      prompterText: backdrop.querySelector("#recPrompterText"),
      prompterEditWrap: backdrop.querySelector("#recPrompterEditWrap"),
      prompterTextarea: backdrop.querySelector("#recPrompterTextarea"),
      btnPrompterCancelEdit: backdrop.querySelector("#recBtnPrompterCancelEdit"),
      btnPrompterSaveEdit: backdrop.querySelector("#recBtnPrompterSaveEdit"),
      btnPrompterPrevSlide: backdrop.querySelector("#recBtnPrompterPrevSlide"),
      btnPrompterRecord: backdrop.querySelector("#recBtnPrompterRecord"),
      btnPrompterNextSlide: backdrop.querySelector("#recBtnPrompterNextSlide"),
      btnPrompterScrollToggle: backdrop.querySelector("#recBtnPrompterScrollToggle"),
      btnPrompterResetTop: backdrop.querySelector("#recBtnPrompterResetTop"),
      btnOpenCodeSpec: backdrop.querySelector("#recBtnOpenCodeSpec"),

      coveragePill: backdrop.querySelector("#recCoveragePill"),
      durationPill: backdrop.querySelector("#recDurationPill"),
      slidesRail: backdrop.querySelector("#recSlidesRail"),
      statusBanner: backdrop.querySelector("#recStatusBanner"),
      slideHeading: backdrop.querySelector("#recSlideHeading"),
      recStatsBadge: backdrop.querySelector("#recRecStatsBadge"),
      audioDeviceSel: backdrop.querySelector("#recAudioDeviceSel"),
      btnTestMic: backdrop.querySelector("#recBtnTestMic"),
      captureMode: backdrop.querySelector("#recCaptureMode"),
      countdownSel: backdrop.querySelector("#recCountdownSel"),
      uploadFile: backdrop.querySelector("#recUploadFile"),
      slideScriptCue: backdrop.querySelector("#recSlideScriptCue"),
      btnStartStop: backdrop.querySelector("#recBtnStartStop"),
      btnRetake: backdrop.querySelector("#recBtnRetake"),
      btnFlagMistake: backdrop.querySelector("#recBtnFlagMistake"),
      liveTimer: backdrop.querySelector("#recLiveTimer"),
      vuFill: backdrop.querySelector("#recVuFill"),
      vuDbText: backdrop.querySelector("#recVuDbText"),
      camControls: backdrop.querySelector("#recCamControls"),
      camWrap: backdrop.querySelector("#recCamWrap"),
      camGuides: backdrop.querySelector("#recCamGuides"),
      camMirror: backdrop.querySelector("#recCamMirror"),
      camSafeGuides: backdrop.querySelector("#recCamSafeGuides"),
      camLivePreview: backdrop.querySelector("#recCamLivePreview"),
      btnPlayNleMix: backdrop.querySelector("#recBtnPlayNleMix"),
      speedGroup: backdrop.querySelector("#recSpeedGroup"),
      btnLoopRange: backdrop.querySelector("#recBtnLoopRange"),
      playbackVuBadge: backdrop.querySelector("#recPlaybackVuBadge"),
      btnPlayTake: backdrop.querySelector("#recBtnPlayTake"),
      cursorReadout: backdrop.querySelector("#recCursorReadout"),
      silencePreset: backdrop.querySelector("#recSilencePreset"),
      btnAutoTrimSilence: backdrop.querySelector("#recBtnAutoTrimSilence"),
      btnAnalyzeTelemetry: backdrop.querySelector("#recBtnAnalyzeTelemetry"),
      btnRevertRaw: backdrop.querySelector("#recBtnRevertRaw"),

      // NLE Toolbar & Canvas
      btnToolSelect: backdrop.querySelector("#recBtnToolSelect"),
      btnToolRazor: backdrop.querySelector("#recBtnToolRazor"),
      btnSplitPlayhead: backdrop.querySelector("#recBtnSplitPlayhead"),
      btnToggleSnap: backdrop.querySelector("#recBtnToggleSnap"),
      btnSetIn: backdrop.querySelector("#recBtnSetIn"),
      btnSetOut: backdrop.querySelector("#recBtnSetOut"),
      btnCutRange: backdrop.querySelector("#recBtnCutRange"),
      btnDeleteClip: backdrop.querySelector("#recBtnDeleteClip"),
      btnUndoNle: backdrop.querySelector("#recBtnUndoNle"),
      busMuteVoice: backdrop.querySelector("#recBusMuteVoice"),
      busMuteBgm: backdrop.querySelector("#recBusMuteBgm"),
      busMuteSfx: backdrop.querySelector("#recBusMuteSfx"),
      countdownOverlay: backdrop.querySelector("#recCountdownOverlay"),
      countdownCircle: backdrop.querySelector("#recCountdownCircle"),
      countdownTitle: backdrop.querySelector("#recCountdownTitle"),
      countdownSub: backdrop.querySelector("#recCountdownSub"),
      btnCancelCountdown: backdrop.querySelector("#recBtnCancelCountdown"),
      nleStatusBadge: backdrop.querySelector("#recNleStatusBadge"),
      waveCanvas: backdrop.querySelector("#recWaveCanvas"),

      // Live Voice Insert / Punch-In
      punchMatchVoice: backdrop.querySelector("#recPunchMatchVoice"),
      punchModeSel: backdrop.querySelector("#recPunchModeSel"),
      punchStartInp: backdrop.querySelector("#recPunchStartInp"),
      punchEndWrap: backdrop.querySelector("#recPunchEndWrap"),
      punchEndInp: backdrop.querySelector("#recPunchEndInp"),
      btnPunchIn: backdrop.querySelector("#recBtnPunchIn"),

      // Multi-Track Layers, 3-Bus Smart Audio Mixer & Clip Inspector
      nleImageSelect: backdrop.querySelector("#recNleImageSelect"),
      btnAddNleImage: backdrop.querySelector("#recBtnAddNleImage"),
      uploadImageInput: backdrop.querySelector("#recUploadImageInput"),
      nleBgmSelect: backdrop.querySelector("#recNleBgmSelect"),
      btnAddNleBgm: backdrop.querySelector("#recBtnAddNleBgm"),
      nleSfxSelect: backdrop.querySelector("#recNleSfxSelect"),
      btnAddNleSfx: backdrop.querySelector("#recBtnAddNleSfx"),
      uploadSfxInput: backdrop.querySelector("#recUploadSfxInput"),
      clipInspector: backdrop.querySelector("#recClipInspector"),
      clipInspectorTitle: backdrop.querySelector("#recClipInspectorTitle"),
      clipVolWrap: backdrop.querySelector("#recClipVolWrap"),
      clipVolRange: backdrop.querySelector("#recClipVolRange"),
      clipVolVal: backdrop.querySelector("#recClipVolVal"),
      clipImgPosWrap: backdrop.querySelector("#recClipImgPosWrap"),
      clipImgPosSel: backdrop.querySelector("#recClipImgPosSel"),
      clipImgScaleWrap: backdrop.querySelector("#recClipImgScaleWrap"),
      clipScaleRange: backdrop.querySelector("#recClipScaleRange"),
      clipScaleVal: backdrop.querySelector("#recClipScaleVal"),
      clipFadeInInp: backdrop.querySelector("#recClipFadeInInp"),
      clipFadeOutInp: backdrop.querySelector("#recClipFadeOutInp"),
      clipDuckWrap: backdrop.querySelector("#recClipDuckWrap"),
      clipDuckRange: backdrop.querySelector("#recClipDuckRange"),
      clipDuckVal: backdrop.querySelector("#recClipDuckVal"),
      mixVoiceGain: backdrop.querySelector("#recMixVoiceGain"),
      mixVoiceGainVal: backdrop.querySelector("#recMixVoiceGainVal"),
      mixVocalCarve: backdrop.querySelector("#recMixVocalCarve"),
      mixVocalCarveVal: backdrop.querySelector("#recMixVocalCarveVal"),
      mixDuckProfile: backdrop.querySelector("#recMixDuckProfile"),
      mixSfxGain: backdrop.querySelector("#recMixSfxGain"),
      mixSfxGainVal: backdrop.querySelector("#recMixSfxGainVal"),
      mixSfxSmartDuck: backdrop.querySelector("#recMixSfxSmartDuck"),
      btnBakeSlideMix: backdrop.querySelector("#recBtnBakeSlideMix"),

      mediaPlayerWrap: backdrop.querySelector("#recMediaPlayerWrap"),
      audioPlayer: backdrop.querySelector("#recAudioPlayer"),
      videoPlayer: backdrop.querySelector("#recVideoPlayer"),
      markersRow: backdrop.querySelector("#recMarkersRow"),
      takesList: backdrop.querySelector("#recTakesList"),

      stitchSummary: backdrop.querySelector("#recStitchSummary"),
      bgmTimelineBadge: backdrop.querySelector("#recBgmTimelineBadge"),
      uploadBgmInput: backdrop.querySelector("#recUploadBgmInput"),
      btnPreviewMasterBgm: backdrop.querySelector("#recBtnPreviewMasterBgm"),
      btnBgmSpanAll: backdrop.querySelector("#recBtnBgmSpanAll"),
      masterTimelineCanvas: backdrop.querySelector("#recMasterTimelineCanvas"),
      globalBgm: backdrop.querySelector("#recGlobalBgm"),
      bgmStartSec: backdrop.querySelector("#recBgmStartSec"),
      bgmEndSec: backdrop.querySelector("#recBgmEndSec"),
      bgmFadeInSec: backdrop.querySelector("#recBgmFadeInSec"),
      bgmFadeOutSec: backdrop.querySelector("#recBgmFadeOutSec"),
      bgmOffsetSec: backdrop.querySelector("#recBgmOffsetSec"),
      bgmVolume: backdrop.querySelector("#recBgmVolume"),
      bgmVolVal: backdrop.querySelector("#recBgmVolVal"),
      bgmDucking: backdrop.querySelector("#recBgmDucking"),
      bgmDuckVal: backdrop.querySelector("#recBgmDuckVal"),

      recipeYoutube: backdrop.querySelector("#recRecipeYoutube"),
      recipeShorts: backdrop.querySelector("#recRecipeShorts"),
      recipePodcast: backdrop.querySelector("#recRecipePodcast"),
      renderMode: backdrop.querySelector("#recRenderMode"),
      cameraMode: backdrop.querySelector("#recCameraMode"),
      voicePreset: backdrop.querySelector("#recVoicePreset"),
      captionStyle: backdrop.querySelector("#recCaptionStyle"),
      exportFormat: backdrop.querySelector("#recExportFormat"),
      videoTransition: backdrop.querySelector("#recVideoTransition"),
      colorGrade: backdrop.querySelector("#recColorGrade"),
      pacingSpeed: backdrop.querySelector("#recPacingSpeed"),
      logoOn: backdrop.querySelector("#recLogoOn"),
      logoThumb: backdrop.querySelector("#recLogoThumb"),
      logoOpacity: backdrop.querySelector("#recLogoOpacity"),
      logoOpacityVal: backdrop.querySelector("#recLogoOpacityVal"),
      logoSize: backdrop.querySelector("#recLogoSize"),
      logoSizeVal: backdrop.querySelector("#recLogoSizeVal"),
      exportRes: backdrop.querySelector("#recExportRes"),
      exportCrossfade: backdrop.querySelector("#recExportCrossfade"),
      exportNorm: backdrop.querySelector("#recExportNorm"),
      btnShowChapters: backdrop.querySelector("#recBtnShowChapters"),
      chaptersWrap: backdrop.querySelector("#recChaptersWrap"),
      chaptersTitle: backdrop.querySelector("#recChaptersTitle"),
      chaptersText: backdrop.querySelector("#recChaptersText"),
      btnCopyChapters: backdrop.querySelector("#recBtnCopyChapters"),
      btnGenThumb: backdrop.querySelector("#recBtnGenThumb"),
      btnDownloadSrt: backdrop.querySelector("#recBtnDownloadSrt"),
      thumbPreviewWrap: backdrop.querySelector("#recThumbPreviewWrap"),
      btnStitchExport: backdrop.querySelector("#recBtnStitchExport"),
      exportsList: backdrop.querySelector("#recExportsList"),
    };

    dom.btnClose.addEventListener("click", close);
    backdrop.addEventListener("click", (ev) => {
      if (ev.target === backdrop && !st.isRecording) close();
    });

    // Cheat Sheet Modal wiring
    dom.btnCheatSheet?.addEventListener("click", () => toggleCheatSheetModal());
    dom.btnCloseCheatSheet?.addEventListener("click", () => toggleCheatSheetModal(false));
    dom.cheatSheetModal?.addEventListener("click", (ev) => {
      if (ev.target === dom.cheatSheetModal) toggleCheatSheetModal(false);
    });

    // Countdown Cancel & Retake wiring
    dom.btnCancelCountdown?.addEventListener("click", cancelCountdown);
    dom.btnRetake?.addEventListener("click", retakeRecording);

    // Shuttle Speed & Loop Range wiring
    dom.speedGroup?.addEventListener("click", (ev) => {
      const btn = ev.target?.closest(".rec-speed-btn");
      if (!btn) return;
      const sp = Number(btn.getAttribute("data-speed")) || 1.0;
      st.playbackSpeed = sp;
      updateSpeedButtonsUi();
      st.nlePreviewNodes.forEach((node) => {
        try { node.el.playbackRate = st.playbackSpeed; } catch {}
      });
      setStatus(`سرعت پخش میکس زنده: ${st.playbackSpeed}×`, "info");
    });
    dom.btnLoopRange?.addEventListener("click", () => {
      st.loopRangeActive = !st.loopRangeActive;
      updateLoopButtonUi();
      setStatus(st.loopRangeActive ? "🔁 لوپ بازه [In..Out] فعال شد ✓" : "لوپ غیرفعال شد", "info");
    });

    // Bus Solo/Mute wiring
    const toggleBusMute = (track) => {
      const take = getSelectedTake();
      const tl = ensureTakeNleTimeline(take);
      if (!tl) return;
      tl.mixConfig = tl.mixConfig || {};
      if (track === "voice") tl.mixConfig.muteVoice = !tl.mixConfig.muteVoice;
      else if (track === "bgm") tl.mixConfig.muteBgm = !tl.mixConfig.muteBgm;
      else if (track === "sfx") tl.mixConfig.muteSfx = !tl.mixConfig.muteSfx;
      updateBusMuteButtonsUi();
      scheduleSaveNleTimeline();
      drawWaveform();
    };
    dom.busMuteVoice?.addEventListener("click", () => toggleBusMute("voice"));
    dom.busMuteBgm?.addEventListener("click", () => toggleBusMute("bgm"));
    dom.busMuteSfx?.addEventListener("click", () => toggleBusMute("sfx"));

    // Audio Input Device & Mic Test wiring
    dom.audioDeviceSel?.addEventListener("change", () => {
      st.selectedAudioDeviceId = dom.audioDeviceSel.value;
      if (st.micTesting) {
        stopMicTest();
        void toggleMicTest();
      }
    });
    dom.btnTestMic?.addEventListener("click", () => void toggleMicTest());

    // Camera Framing Guides & Mirroring wiring
    dom.camMirror?.addEventListener("change", () => {
      st.camMirror = dom.camMirror.checked;
      dom.camLivePreview?.classList.toggle("mirrored", st.camMirror);
    });
    dom.camSafeGuides?.addEventListener("change", () => {
      st.camSafeGuides = dom.camSafeGuides.checked;
      dom.camGuides?.classList.toggle("hidden", !st.camSafeGuides);
    });
    dom.captureMode?.addEventListener("change", () => {
      // Presenter hidden ("hide me"): record voice only, never the camera.
    const presenterHidden = typeof document !== "undefined" && document.body && document.body.classList.contains("presenter-hidden");
    const withVideo = dom.captureMode.value === "video" && !presenterHidden;
      dom.camControls?.classList.toggle("hidden", !withVideo);
      dom.camWrap?.classList.toggle("hidden", !withVideo);
    });

    // Big Active Teleprompter Wiring
    const toggleBigPrompter = (forceState = null) => {
      st.bigPrompterActive = forceState != null ? Boolean(forceState) : !st.bigPrompterActive;
      dom.bigPrompterPanel.classList.toggle("hidden", !st.bigPrompterActive);
      dom.btnToggleBigPrompter.classList.toggle("active", st.bigPrompterActive);
      renderPrompterPanel();
    };
    dom.btnToggleBigPrompter.addEventListener("click", () => toggleBigPrompter());
    dom.slideScriptCue.addEventListener("click", () => toggleBigPrompter(true));

    dom.prompterFontRange.addEventListener("input", () => {
      st.prompterFontSize = Math.max(20, Math.min(64, Number(dom.prompterFontRange.value) || 34));
      dom.prompterFontVal.textContent = `${st.prompterFontSize}px`;
      dom.prompterText.style.fontSize = `${st.prompterFontSize}px`;
    });
    dom.prompterSpeedSel.addEventListener("change", () => {
      st.prompterSpeed = Math.max(0.4, Math.min(2.5, Number(dom.prompterSpeedSel.value) || 1.0));
    });
    dom.prompterVoiceSync.addEventListener("change", () => {
      st.prompterVoiceSync = dom.prompterVoiceSync.checked;
    });
    dom.prompterMirror.addEventListener("change", () => {
      st.prompterMirror = dom.prompterMirror.checked;
      dom.prompterViewport.classList.toggle("mirrored", st.prompterMirror);
    });

    dom.btnPrompterEditScript.addEventListener("click", () => {
      const slides = getSlides();
      const slide = slides[st.selectedSlideIdx];
      if (!slide) return;
      st.prompterEditingScript = !st.prompterEditingScript;
      dom.prompterEditWrap.classList.toggle("hidden", !st.prompterEditingScript);
      if (st.prompterEditingScript) {
        dom.prompterTextarea.value = String(slide.say || extractFullSlidePrompterScript(slide) || "");
        dom.prompterTextarea.focus();
      }
    });
    dom.btnPrompterCancelEdit.addEventListener("click", () => {
      st.prompterEditingScript = false;
      dom.prompterEditWrap.classList.add("hidden");
    });
    dom.btnPrompterSaveEdit.addEventListener("click", () => {
      const slides = getSlides();
      const slide = slides[st.selectedSlideIdx];
      if (!slide) return;
      const nextSay = dom.prompterTextarea.value.trim();
      slide.say = nextSay;
      if (typeof onUpdateSlideScript === "function") {
        onUpdateSlideScript(st.selectedSlideIdx, nextSay);
      }
      st.prompterEditingScript = false;
      dom.prompterEditWrap.classList.add("hidden");
      setStatus("📜 متن تله‌پرامپتر این اسلاید ذخیره و به‌روزرسانی شد ✓", "ok");
      renderWorkspace();
    });

    dom.btnPrompterPrevSlide.addEventListener("click", () => {
      const slides = getSlides();
      if (!slides.length) return;
      jumpToStudioSlide(Math.max(0, st.selectedSlideIdx - 1));
    });
    dom.btnPrompterNextSlide.addEventListener("click", () => {
      const slides = getSlides();
      if (!slides.length) return;
      jumpToStudioSlide(Math.min(slides.length - 1, st.selectedSlideIdx + 1));
    });
    dom.btnPrompterRecord.addEventListener("click", () => {
      if (st.isRecording || st.isCountingDown) stopLiveRecording();
      else void startLiveRecording(null);
    });
    dom.btnPrompterScrollToggle.addEventListener("click", () => {
      if (st.prompterAutoScrolling) stopPrompterScroll();
      else startPrompterScroll();
    });
    dom.btnPrompterResetTop.addEventListener("click", () => {
      if (dom.prompterViewport) dom.prompterViewport.scrollTop = 0;
    });

    dom.btnStartStop.addEventListener("click", () => {
      if (st.isRecording || st.isCountingDown) stopLiveRecording();
      else void startLiveRecording(null);
    });
    dom.btnFlagMistake.addEventListener("click", () => dropLiveMarker("نیاز به اصلاح"));
    dom.uploadFile.addEventListener("change", () => void handleExternalUpload());

    // Smart Silence Removal & Telemetry Wiring
    dom.btnAutoTrimSilence.addEventListener("click", () => void runSmartAutoTrimSilence());
    dom.btnAnalyzeTelemetry.addEventListener("click", () => void runTakeTelemetry());
    dom.btnRevertRaw.addEventListener("click", () => void revertTakeToRaw());

    // NLE Toolbar Wiring
    const setNleTool = (tool) => {
      st.nleTool = tool === "razor" ? "razor" : "select";
      dom.btnToolSelect?.classList.toggle("active", st.nleTool === "select");
      dom.btnToolRazor?.classList.toggle("active", st.nleTool === "razor");
      if (dom.waveCanvas) {
        dom.waveCanvas.style.cursor = st.nleTool === "razor" ? "col-resize" : "crosshair";
      }
      drawWaveform();
    };
    dom.btnToolSelect?.addEventListener("click", () => setNleTool("select"));
    dom.btnToolRazor?.addEventListener("click", () => setNleTool("razor"));
    dom.btnSplitPlayhead?.addEventListener("click", () => splitAtCurrentPlayhead());
    dom.btnToggleSnap?.addEventListener("click", () => {
      st.magneticSnap = !st.magneticSnap;
      dom.btnToggleSnap.classList.toggle("active", Boolean(st.magneticSnap));
      setStatus(st.magneticSnap ? "🧲 جذب مغناطیسی به لبه‌ها فعال شد (پریمیر) ✓" : "جذب مغناطیسی غیرفعال شد", "info");
      drawWaveform();
    });
    dom.btnOpenCodeSpec?.addEventListener("click", () => {
      const btn = document.getElementById("btnOpenCodeSpec");
      if (btn) btn.click();
      else if (typeof window.openCodeSpecModal === "function") window.openCodeSpecModal();
    });
    dom.btnSetIn?.addEventListener("click", () => setInPointAtPlayhead());
    dom.btnSetOut?.addEventListener("click", () => setOutPointAtPlayhead());
    dom.btnCutRange?.addEventListener("click", () => cutSelectedRangeOnTimeline());
    dom.btnDeleteClip?.addEventListener("click", () => deleteSelectedClipOnTimeline());
    dom.btnUndoNle?.addEventListener("click", () => undoTimelineEdit());
    dom.btnPlayNleMix?.addEventListener("click", () => toggleLiveNleMixPlayback());

    // Multi-Track Layers (V2 Images + A2 Music + A3 SFX) & Inspector Wiring
    dom.nleImageSelect?.addEventListener("change", () => {
      if (dom.btnAddNleImage) dom.btnAddNleImage.disabled = !dom.nleImageSelect.value;
    });
    dom.btnAddNleImage?.addEventListener("click", () => addImageClipToSlideTimeline());
    dom.uploadImageInput?.addEventListener("change", () => void handleCustomImageUpload());
    dom.btnAddNleBgm?.addEventListener("click", () => addBgmClipToSlideTimeline());
    dom.btnAddNleSfx?.addEventListener("click", () => addSfxClipAtPlayhead());
    dom.uploadSfxInput?.addEventListener("change", () => void handleCustomSfxUpload());
    dom.btnBakeSlideMix?.addEventListener("click", () => void bakeSlideThreeBusMix());

    const onInspectorChange = () => {
      const sel = getSelectedNleClip();
      if (!sel) return;
      const { clip, track } = sel;
      if (track === "image") {
        if (dom.clipImgPosSel) clip.position = dom.clipImgPosSel.value;
        if (dom.clipScaleRange) {
          const sc = Math.max(0.15, Math.min(1.0, (Number(dom.clipScaleRange.value) || 45) / 100));
          clip.scale = sc;
          if (dom.clipScaleVal) dom.clipScaleVal.textContent = `${Math.round(sc * 100)}%`;
        }
      } else {
        const val = Math.max(0.05, Math.min(1.5, (Number(dom.clipVolRange?.value) || 100) / 100));
        if (track === "voice") {
          clip.gain = val;
        } else {
          clip.volume = val;
        }
        if (dom.clipVolVal) dom.clipVolVal.textContent = `${Math.round(val * 100)}%`;
      }
      clip.fadeInSec = Math.max(0, Math.min(10, Number(dom.clipFadeInInp?.value) || 0));
      clip.fadeOutSec = Math.max(0, Math.min(10, Number(dom.clipFadeOutInp?.value) || 0));
      if (track === "bgm" && dom.clipDuckRange) {
        clip.ducking = Math.max(0, Math.min(0.9, (Number(dom.clipDuckRange.value) || 68) / 100));
        if (dom.clipDuckVal) dom.clipDuckVal.textContent = `${Math.round(clip.ducking * 100)}%`;
      }
      scheduleSaveNleTimeline();
      drawWaveform();
    };
    dom.clipVolRange?.addEventListener("input", onInspectorChange);
    dom.clipImgPosSel?.addEventListener("change", onInspectorChange);
    dom.clipScaleRange?.addEventListener("input", onInspectorChange);
    dom.clipFadeInInp?.addEventListener("change", onInspectorChange);
    dom.clipFadeOutInp?.addEventListener("change", onInspectorChange);
    dom.clipDuckRange?.addEventListener("input", onInspectorChange);

    const onMixConfigChange = () => {
      if (!st.nleTimeline) return;
      const voiceGain = Math.max(0.7, Math.min(1.6, (Number(dom.mixVoiceGain?.value) || 105) / 100));
      const vocalCarve = Math.max(-9, Math.min(0, Number(dom.mixVocalCarve?.value ?? -4.5)));
      const duckProfile = dom.mixDuckProfile?.value || "smooth_podcast";
      const sfxGain = Math.max(0.2, Math.min(1.2, (Number(dom.mixSfxGain?.value) || 65) / 100));
      const sfxSmart = dom.mixSfxSmartDuck ? dom.mixSfxSmartDuck.checked : true;

      if (dom.mixVoiceGainVal) dom.mixVoiceGainVal.textContent = `${Math.round(voiceGain * 100)}%`;
      if (dom.mixVocalCarveVal) dom.mixVocalCarveVal.textContent = `${vocalCarve} dB`;
      if (dom.mixSfxGainVal) dom.mixSfxGainVal.textContent = `${Math.round(sfxGain * 100)}%`;

      st.bgmVocalCarveDb = vocalCarve;
      st.bgmDuckProfile = duckProfile;

      st.nleTimeline.mixConfig = normalizeMixConfig({
        ...(st.nleTimeline.mixConfig || {}),
        voiceBusGain: voiceGain,
        bgmVocalCarveDb: vocalCarve,
        duckProfile,
        sfxMasterGain: sfxGain,
        sfxDuckUnderVoice: sfxSmart,
        sfxSoftFilter: sfxSmart,
      });
      scheduleSaveNleTimeline();
    };
    [dom.mixVoiceGain, dom.mixVocalCarve, dom.mixSfxGain].forEach((el) => {
      el?.addEventListener("input", onMixConfigChange);
    });
    dom.mixDuckProfile?.addEventListener("change", onMixConfigChange);
    dom.mixSfxSmartDuck?.addEventListener("change", onMixConfigChange);

    // Master Global BGM Timeline Wiring
    dom.uploadBgmInput.addEventListener("change", () => void handleCustomBgmUpload());
    dom.globalBgm.addEventListener("change", () => {
      stopMasterBgmPreview();
      drawMasterTimeline();
    });
    const syncBgmNumericInputs = () => {
      st.bgmStartSec = Math.max(0, Number(dom.bgmStartSec.value) || 0);
      st.bgmEndSec = Math.max(0, Number(dom.bgmEndSec.value) || 0);
      st.bgmFadeInSec = Math.max(0, Math.min(15, Number(dom.bgmFadeInSec.value) || 0));
      st.bgmFadeOutSec = Math.max(0, Math.min(15, Number(dom.bgmFadeOutSec.value) || 0));
      st.bgmOffsetSec = Math.max(0, Number(dom.bgmOffsetSec.value) || 0);
      st.bgmVolumePct = Math.max(4, Math.min(80, Number(dom.bgmVolume.value) || 20));
      st.bgmDuckingPct = Math.max(0, Math.min(90, Number(dom.bgmDucking.value) || 65));
      dom.bgmVolVal.textContent = `${st.bgmVolumePct}%`;
      dom.bgmDuckVal.textContent = `${st.bgmDuckingPct}%`;
      drawMasterTimeline();
    };
    [dom.bgmStartSec, dom.bgmEndSec, dom.bgmFadeInSec, dom.bgmFadeOutSec, dom.bgmOffsetSec].forEach((inp) => {
      inp.addEventListener("change", syncBgmNumericInputs);
      inp.addEventListener("input", syncBgmNumericInputs);
    });
    dom.bgmVolume.addEventListener("input", syncBgmNumericInputs);
    dom.logoOpacity.addEventListener("input", syncLogoLabels);
    dom.logoSize.addEventListener("input", syncLogoLabels);
    dom.logoOn.addEventListener("change", syncLogoLabels);
    dom.bgmDucking.addEventListener("input", syncBgmNumericInputs);
    dom.btnBgmSpanAll.addEventListener("click", () => {
      const cov = computeSlideCoverage(st.manifest, getSlides());
      st.bgmStartSec = 0;
      st.bgmEndSec = cov.totalEffectiveSec || 0;
      dom.bgmStartSec.value = "0";
      dom.bgmEndSec.value = String(st.bgmEndSec);
      drawMasterTimeline();
    });
    dom.btnPreviewMasterBgm.addEventListener("click", () => {
      if (st.bgmPreviewPlaying) stopMasterBgmPreview();
      else void startMasterBgmPreview();
    });
    wireMasterTimelineInteraction();

    const applyRecipe = (kind) => {
      [dom.recipeYoutube, dom.recipeShorts, dom.recipePodcast].forEach((b) => b?.classList.remove("active"));
      if (kind === "youtube") {
        dom.recipeYoutube?.classList.add("active");
        dom.exportFormat.value = "mp4";
        dom.exportRes.value = "1920x1080";
        dom.renderMode.value = "animated";
        dom.cameraMode.value = "auto";
        dom.voicePreset.value = "youtube-crisp";
        dom.captionStyle.value = "youtube-clean";
        dom.videoTransition.value = "fade";
        if (dom.colorGrade) dom.colorGrade.value = "none";
        if (dom.pacingSpeed) dom.pacingSpeed.value = "1";
        dom.exportNorm.checked = true;
      } else if (kind === "shorts") {
        dom.recipeShorts?.classList.add("active");
        dom.exportFormat.value = "mp4";
        dom.exportRes.value = "1080x1920";
        dom.renderMode.value = "animated";
        dom.cameraMode.value = "pip";
        dom.voicePreset.value = "radio-master-punch";
        dom.captionStyle.value = "shorts-bold";
        dom.videoTransition.value = "slideup";
        if (dom.colorGrade) dom.colorGrade.value = "crisp-doc";
        if (dom.pacingSpeed) dom.pacingSpeed.value = "1.05";
        dom.exportNorm.checked = true;
      } else if (kind === "podcast") {
        dom.recipePodcast?.classList.add("active");
        dom.exportFormat.value = "wav";
        dom.voicePreset.value = "podcast-warm";
        dom.captionStyle.value = "none";
        if (dom.pacingSpeed) dom.pacingSpeed.value = "1";
        dom.exportNorm.checked = true;
      }
    };
    dom.recipeYoutube?.addEventListener("click", () => applyRecipe("youtube"));
    dom.recipeShorts?.addEventListener("click", () => applyRecipe("shorts"));
    dom.recipePodcast?.addEventListener("click", () => applyRecipe("podcast"));
    dom.btnGenThumb?.addEventListener("click", () => void generateThumbnail());
    dom.btnShowChapters?.addEventListener("click", () => void loadChaptersAndIntel());
    dom.btnCopyChapters?.addEventListener("click", async () => {
      if (!dom.chaptersText?.value) return;
      try {
        await navigator.clipboard.writeText(dom.chaptersText.value);
        setStatus("📋 فصل‌بندی و تگ‌های سئوی یوتیوب در کلیپ‌بورد کپی شد ✓", "ok");
      } catch {
        dom.chaptersText.select();
      }
    });

    dom.punchMatchVoice?.addEventListener("change", () => {
      st.punchMatchVoice = Boolean(dom.punchMatchVoice.checked);
    });
    dom.punchModeSel.addEventListener("change", () => {
      const val = dom.punchModeSel.value;
      st.punchMode = val === "replace_range"
        ? "replace_range"
        : (val === "from_cursor" ? "from_cursor" : "insert_at_playhead");
      dom.punchEndWrap.classList.toggle("hidden", st.punchMode !== "replace_range");
      drawWaveform();
    });
    dom.punchStartInp.addEventListener("change", () => {
      const take = getSelectedTake();
      const bounded = clampPunchRange(getNleTotalDuration(take), dom.punchStartInp.value, dom.punchEndInp.value, st.punchMode);
      st.cursorSec = bounded.startSec;
      dom.punchStartInp.value = String(bounded.startSec);
      drawWaveform();
      updateCursorUi();
    });
    dom.punchEndInp.addEventListener("change", () => {
      const take = getSelectedTake();
      const bounded = clampPunchRange(getNleTotalDuration(take), dom.punchStartInp.value, dom.punchEndInp.value, st.punchMode);
      st.rangeEndSec = bounded.endSec;
      dom.punchEndInp.value = String(bounded.endSec);
      drawWaveform();
    });

    dom.btnPunchIn.addEventListener("click", () => {
      const take = getSelectedTake();
      if (!take) return;
      if (st.isRecording || st.isCountingDown) {
        stopLiveRecording();
        return;
      }
      void startLiveRecording(take.id);
    });

    wireNleCanvasInteraction();

    dom.btnPlayTake.addEventListener("click", () => {
      stopLiveNleMixPlayback();
      const take = getSelectedTake();
      const player = getActivePlayer(take);
      if (!player) return;
      if (player.paused) {
        try {
          if (Math.abs(player.currentTime - st.cursorSec) > 0.25 && st.cursorSec < (take.durationSec || 0) - 0.1) {
            player.currentTime = st.cursorSec;
          }
          void player.play();
        } catch {}
      } else {
        player.pause();
      }
    });

    const syncPlayerTime = (player) => {
      if (st.nlePreviewPlaying) return;
      st.playheadSec = Number(player.currentTime) || 0;
      dom.btnPlayTake.textContent = player.paused ? "▶ پخش فایل" : "⏸ مکث فایل";
      drawWaveform();
    };
    [dom.audioPlayer, dom.videoPlayer].forEach((p) => {
      p.addEventListener("timeupdate", () => syncPlayerTime(p));
      p.addEventListener("play", () => syncPlayerTime(p));
      p.addEventListener("pause", () => syncPlayerTime(p));
      p.addEventListener("ended", () => syncPlayerTime(p));
    });

    dom.btnStitchExport.addEventListener("click", () => void runStitchExport());

    if (!keydownBound) {
      keydownBound = true;
      window.addEventListener("keydown", handleStudioKeyDown);
    }
  }

  /* ---------------------------------------------------------------- NLE Keyboard Shortcuts Handler */
  function handleStudioKeyDown(ev) {
    if (!st.open) return;
    const tag = String(ev.target?.tagName || "").toUpperCase();
    const isEditable = tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || ev.target?.isContentEditable;
    if (isEditable) return;

    const key = ev.key;
    const lower = key.toLowerCase();

    // Ctrl+Z / Cmd+Z: Undo timeline edit
    if ((ev.ctrlKey || ev.metaKey) && lower === "z") {
      ev.preventDefault();
      undoTimelineEdit();
      return;
    }
    if (ev.ctrlKey || ev.metaKey || ev.altKey) return;

    const take = getSelectedTake();
    const totalDur = getNleTotalDuration(take);

    if (key === " ") {
      ev.preventDefault();
      if (take) toggleLiveNleMixPlayback();
    } else if (lower === "i") {
      ev.preventDefault();
      if (st.isRecording || st.isCountingDown) {
        stopLiveRecording();
      } else if (take) {
        void startLiveRecording(take.id);
      } else {
        void startLiveRecording(null);
      }
    } else if (lower === "r") {
      ev.preventDefault();
      if (ev.shiftKey) {
        retakeRecording();
      } else if (st.isRecording || st.isCountingDown) {
        stopLiveRecording();
      } else {
        void startLiveRecording(null);
      }
    } else if (lower === "c") {
      ev.preventDefault();
      if (st.nleTool !== "razor") {
        dom.btnToolRazor?.click();
      }
      splitAtCurrentPlayhead();
    } else if (lower === "v") {
      ev.preventDefault();
      dom.btnToolSelect?.click();
    } else if (lower === "n" || (ev.shiftKey && lower === "s")) {
      ev.preventDefault();
      dom.btnToggleSnap?.click();
    } else if (lower === "s") {
      ev.preventDefault();
      splitAtCurrentPlayhead();
    } else if (key === "[") {
      ev.preventDefault();
      setInPointAtPlayhead();
    } else if (key === "]") {
      ev.preventDefault();
      setOutPointAtPlayhead();
    } else if (lower === "x") {
      ev.preventDefault();
      cutSelectedRangeOnTimeline();
    } else if (key === "Delete" || key === "Backspace") {
      ev.preventDefault();
      deleteSelectedClipOnTimeline();
    } else if (key === "ArrowLeft") {
      ev.preventDefault();
      const step = ev.shiftKey ? 2.0 : 0.5;
      setCursor(Math.max(0, st.cursorSec - step), true);
    } else if (key === "ArrowRight") {
      ev.preventDefault();
      const step = ev.shiftKey ? 2.0 : 0.5;
      setCursor(Math.min(totalDur, st.cursorSec + step), true);
    } else if (lower === "j") {
      ev.preventDefault();
      if (st.nlePreviewPlaying) {
        st.playbackSpeed = calculateShuttleSpeed(st.playbackSpeed, "j");
        updateSpeedButtonsUi();
        st.nlePreviewNodes.forEach((node) => {
          try { node.el.playbackRate = st.playbackSpeed; } catch {}
        });
        setStatus(`سرعت شاتل: ${st.playbackSpeed}× [J]`, "info");
      } else {
        const step = ev.shiftKey ? 2.0 : 0.5;
        setCursor(Math.max(0, st.cursorSec - step), true);
      }
    } else if (lower === "k") {
      ev.preventDefault();
      stopLiveNleMixPlayback();
      setStatus("توقف پخش میکس [K]", "info");
    } else if (lower === "l") {
      ev.preventDefault();
      if (st.nlePreviewPlaying) {
        st.playbackSpeed = calculateShuttleSpeed(st.playbackSpeed, "l");
        updateSpeedButtonsUi();
        st.nlePreviewNodes.forEach((node) => {
          try { node.el.playbackRate = st.playbackSpeed; } catch {}
        });
        setStatus(`سرعت شاتل: ${st.playbackSpeed}× [L]`, "info");
      } else if (take) {
        toggleLiveNleMixPlayback();
      }
    } else if (key === "/" || key === "\\") {
      ev.preventDefault();
      st.loopRangeActive = !st.loopRangeActive;
      updateLoopButtonUi();
      setStatus(st.loopRangeActive ? "🔁 لوپ بازه [In..Out] فعال شد" : "لوپ بازه غیرفعال شد", "info");
    } else if (key === "?" || (ev.shiftKey && key === "/")) {
      ev.preventDefault();
      toggleCheatSheetModal();
    } else if (key === "Escape") {
      if (st.cheatSheetOpen) {
        toggleCheatSheetModal(false);
      } else if (st.isCountingDown) {
        cancelCountdown();
      }
    } else if (lower === "m") {
      ev.preventDefault();
      if (st.isRecording) dropLiveMarker("نیاز به اصلاح");
      else dropTimelineMarkerAtPlayhead();
    } else if (lower === "p") {
      ev.preventDefault();
      dom.btnToggleBigPrompter?.click();
    } else if (lower === "a") {
      ev.preventDefault();
      if (take && !st.busySilenceCut) void runSmartAutoTrimSilence();
    }
  }

  /* ---------------------------------------------------------------- Per-Take 3-Track NLE Timeline Logic */
  function ensureTakeNleTimeline(take) {
    if (!take) {
      st.nleTimeline = null;
      st.nleSelectedClipId = null;
      return null;
    }
    if (!st.nleTimeline || st.nleTimeline._takeId !== take.id) {
      const norm = normalizeTimelineForTake(take, take.timeline);
      norm._takeId = take.id;
      st.nleTimeline = norm;
      st.nleUndoStack = [];
      st.nleSelectedTrack = "voice";
      st.nleSelectedClipId = norm.voiceClips[0]?.id || null;
      syncMixerUiFromTimeline();
    }
    return st.nleTimeline;
  }

  function getNleTotalDuration(take = getSelectedTake()) {
    if (!take) return 10;
    const tl = ensureTakeNleTimeline(take);
    return Math.max(0.2, computeTimelineTotalDuration(tl, take.durationSec || 10));
  }

  function pushNleUndoSnapshot() {
    if (!st.nleTimeline) return;
    const clone = JSON.parse(JSON.stringify(st.nleTimeline));
    st.nleUndoStack.push(clone);
    if (st.nleUndoStack.length > 25) st.nleUndoStack.shift();
    if (dom.btnUndoNle) dom.btnUndoNle.disabled = st.nleUndoStack.length === 0;
  }

  function undoTimelineEdit() {
    if (!st.nleUndoStack.length || !st.nleTimeline) return;
    const prev = st.nleUndoStack.pop();
    const takeId = st.nleTimeline._takeId;
    st.nleTimeline = prev;
    st.nleTimeline._takeId = takeId;
    if (dom.btnUndoNle) dom.btnUndoNle.disabled = st.nleUndoStack.length === 0;
    syncMixerUiFromTimeline();
    scheduleSaveNleTimeline();
    drawWaveform();
    setStatus("↶ آخرین تغییر تایم‌لاین واگرد شد ✓", "info");
  }

  function getTrackArray(tl, track) {
    if (!tl) return [];
    if (track === "image" || track === "V2") return tl.imageClips || (tl.imageClips = []);
    if (track === "bgm" || track === "A2") return tl.bgmClips;
    if (track === "sfx" || track === "A3") return tl.sfxClips;
    return tl.voiceClips;
  }

  function setTrackArray(tl, track, arr) {
    if (!tl) return;
    if (track === "image" || track === "V2") tl.imageClips = arr;
    else if (track === "bgm" || track === "A2") tl.bgmClips = arr;
    else if (track === "sfx" || track === "A3") tl.sfxClips = arr;
    else tl.voiceClips = arr;
  }

  function getSelectedNleClip() {
    const tl = st.nleTimeline;
    if (!tl || !st.nleSelectedClipId) return null;
    for (const track of ["image", "voice", "bgm", "sfx"]) {
      const found = getTrackArray(tl, track).find((c) => c.id === st.nleSelectedClipId);
      if (found) return { clip: found, track };
    }
    return tl.voiceClips[0] ? { clip: tl.voiceClips[0], track: "voice" } : null;
  }

  function syncMixerUiFromTimeline() {
    const tl = st.nleTimeline;
    if (!tl) return;
    const mc = normalizeMixConfig(tl.mixConfig);
    tl.mixConfig = mc;

    if (dom.mixVoiceGain) {
      dom.mixVoiceGain.value = String(Math.round(mc.voiceBusGain * 100));
      if (dom.mixVoiceGainVal) dom.mixVoiceGainVal.textContent = `${Math.round(mc.voiceBusGain * 100)}%`;
    }
    if (dom.mixVocalCarve) {
      dom.mixVocalCarve.value = String(mc.bgmVocalCarveDb);
      if (dom.mixVocalCarveVal) dom.mixVocalCarveVal.textContent = `${mc.bgmVocalCarveDb} dB`;
    }
    if (dom.mixDuckProfile) {
      dom.mixDuckProfile.value = mc.duckProfile;
    }
    if (dom.mixSfxGain) {
      dom.mixSfxGain.value = String(Math.round(mc.sfxMasterGain * 100));
      if (dom.mixSfxGainVal) dom.mixSfxGainVal.textContent = `${Math.round(mc.sfxMasterGain * 100)}%`;
    }
    if (dom.mixSfxSmartDuck) {
      dom.mixSfxSmartDuck.checked = Boolean(mc.sfxDuckUnderVoice);
    }

    syncClipInspectorUi();
  }

  function syncClipInspectorUi() {
    if (dom.nleStatusBadge && st.nleTimeline) {
      const iCount = (st.nleTimeline.imageClips || []).length;
      const vCount = (st.nleTimeline.voiceClips || []).length;
      const bCount = (st.nleTimeline.bgmClips || []).length;
      const sCount = (st.nleTimeline.sfxClips || []).length;
      dom.nleStatusBadge.textContent = `V2: ${toFa(iCount)} تصویر · V1: ${toFa(vCount)} گفتار · A2: ${toFa(bCount)} موزیک · A3: ${toFa(sCount)} افکت`;
    }
    if (dom.btnUndoNle) {
      dom.btnUndoNle.disabled = !st.nleTimeline || st.nleUndoStack.length === 0 || st.isRecording || st.isCountingDown;
    }
    if (dom.btnToggleSnap) {
      dom.btnToggleSnap.classList.toggle("active", Boolean(st.magneticSnap));
    }
    const sel = getSelectedNleClip();
    if (!dom.clipInspector) return;
    if (!sel) {
      dom.clipInspectorTitle.textContent = "کلیپی انتخاب نشده است";
      return;
    }
    const { clip, track } = sel;
    const isImage = track === "image";
    const isBgm = track === "bgm";
    const isVoice = track === "voice";
    const trackBadge = isImage ? "V2 تصویر" : isBgm ? "A2 موزیک" : track === "sfx" ? "A3 افکت" : "V1 گفتار";
    const dur = getClipDurationSec(clip, track);
    dom.clipInspectorTitle.textContent = `کلیپ انتخابی: [${trackBadge}] ${clip.label || clip.filename || clip.id} (${dur.toFixed(2)}s)`;

    if (dom.clipVolWrap) dom.clipVolWrap.classList.toggle("hidden", isImage);
    if (dom.clipImgPosWrap) {
      dom.clipImgPosWrap.classList.toggle("hidden", !isImage);
      if (isImage && dom.clipImgPosSel) dom.clipImgPosSel.value = clip.position || "bottom_right";
    }
    if (dom.clipImgScaleWrap) {
      dom.clipImgScaleWrap.classList.toggle("hidden", !isImage);
      if (isImage && dom.clipScaleRange) {
        const scPct = Math.round((Number(clip.scale) || 0.45) * 100);
        dom.clipScaleRange.value = String(scPct);
        if (dom.clipScaleVal) dom.clipScaleVal.textContent = `${scPct}%`;
      }
    }

    if (!isImage) {
      const rawLevel = isVoice ? (clip.gain ?? 1) : (clip.volume ?? 1);
      const volPct = Math.round((Number(rawLevel) || 1) * 100);
      if (dom.clipVolRange) dom.clipVolRange.value = String(volPct);
      if (dom.clipVolVal) dom.clipVolVal.textContent = `${volPct}%`;
    }

    if (dom.clipFadeInInp) dom.clipFadeInInp.value = String(Number(clip.fadeInSec || 0).toFixed(2));
    if (dom.clipFadeOutInp) dom.clipFadeOutInp.value = String(Number(clip.fadeOutSec || 0).toFixed(2));
    if (dom.clipDuckWrap) {
      dom.clipDuckWrap.classList.toggle("hidden", !isBgm);
      if (isBgm && dom.clipDuckRange) {
        const duckPct = Math.round((Number(clip.ducking ?? 0.68)) * 100);
        dom.clipDuckRange.value = String(duckPct);
        if (dom.clipDuckVal) dom.clipDuckVal.textContent = `${duckPct}%`;
      }
    }
  }

  function scheduleSaveNleTimeline() {
    const take = getSelectedTake();
    if (!take || !st.nleTimeline) return;
    take.timeline = JSON.parse(JSON.stringify(st.nleTimeline));
    delete take.timeline._takeId;
    st.nleDirty = true;
    if (st.nleSaveTimer) clearTimeout(st.nleSaveTimer);
    st.nleSaveTimer = setTimeout(async () => {
      st.nleSaveTimer = 0;
      const proj = getProjectName();
      if (!proj || !take || !st.nleTimeline) return;
      try {
        const cleanTl = JSON.parse(JSON.stringify(st.nleTimeline));
        delete cleanTl._takeId;
        const resp = await fetch(`/api/projects/${encodeURIComponent(proj)}/recordings/${encodeURIComponent(take.id)}`, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ timeline: cleanTl }),
        });
        const json = await resp.json();
        if (resp.ok && json.ok && json.manifest) {
          st.manifest = json.manifest;
          st.nleDirty = false;
          onManifestUpdated(st.manifest);
        }
      } catch {
        // silent background sync
      }
    }, 350);
  }

  function splitAtCurrentPlayhead() {
    const take = getSelectedTake();
    const tl = ensureTakeNleTimeline(take);
    if (!take || !tl) return;
    const track = st.nleSelectedTrack || "voice";
    const list = getTrackArray(tl, track);
    const t = st.cursorSec;
    const target = list.find((c) => t > c.timelineStartSec + 0.08 && t < c.timelineStartSec + getClipDurationSec(c, track) - 0.08);
    if (!target) {
      setStatus("مکان‌نما را وسط یک کلیپ قرار دهید تا برش (Split) انجام شود.", "err");
      return;
    }
    pushNleUndoSnapshot();
    const res = splitClipAtTime(list, t, track);
    if (res.didSplit) {
      setTrackArray(tl, track, res.clips);
      const afterClip = res.clips.find((c) => Math.abs(c.timelineStartSec - t) < 0.05) || res.clips[res.clips.length - 1];
      st.nleSelectedClipId = afterClip?.id || st.nleSelectedClipId;
      syncClipInspectorUi();
      scheduleSaveNleTimeline();
      drawWaveform();
      setStatus(`✂ کلیپ در ثانیه ${formatClockTime(t)} به دو بخش برش خورد ✓ (می‌توانید بخش دلخواه را با Del حذف کنید یا با I صدای جدید درج کنید)`, "ok");
    } else {
      st.nleUndoStack.pop();
    }
  }

  function setInPointAtPlayhead() {
    const take = getSelectedTake();
    if (!take) return;
    const totalDur = getNleTotalDuration(take);
    st.cursorSec = +Math.max(0, Math.min(totalDur - 0.1, st.cursorSec)).toFixed(2);
    if (st.rangeEndSec <= st.cursorSec + 0.15) {
      st.rangeEndSec = +Math.min(totalDur, st.cursorSec + 1.5).toFixed(2);
    }
    if (dom.punchStartInp) dom.punchStartInp.value = String(st.cursorSec);
    if (dom.punchEndInp) dom.punchEndInp.value = String(st.rangeEndSec);
    drawWaveform();
    setStatus(`[ نقطه شروع بازه (In) روی ${formatClockTime(st.cursorSec)} تنظیم شد ✓`, "info");
  }

  function setOutPointAtPlayhead() {
    const take = getSelectedTake();
    if (!take) return;
    const totalDur = getNleTotalDuration(take);
    if (st.cursorSec <= 0.15) {
      st.rangeEndSec = +Math.min(totalDur, 1.5).toFixed(2);
    } else {
      const prevIn = Number(dom.punchStartInp?.value) || 0;
      if (st.cursorSec > prevIn + 0.12) {
        st.rangeEndSec = +Math.min(totalDur, st.cursorSec).toFixed(2);
        st.cursorSec = prevIn;
      } else {
        st.rangeEndSec = +Math.min(totalDur, st.cursorSec + 1.5).toFixed(2);
      }
    }
    st.punchMode = "replace_range";
    if (dom.punchModeSel) dom.punchModeSel.value = "replace_range";
    if (dom.punchEndWrap) dom.punchEndWrap.classList.remove("hidden");
    if (dom.punchStartInp) dom.punchStartInp.value = String(st.cursorSec);
    if (dom.punchEndInp) dom.punchEndInp.value = String(st.rangeEndSec);
    drawWaveform();
    setStatus(`] بازه انتخابی [${formatClockTime(st.cursorSec)} تا ${formatClockTime(st.rangeEndSec)}] مشخص شد — با کلید X حذف کنید یا با کلید I جایگزین نمایید ✓`, "ok");
  }

  function cutSelectedRangeOnTimeline() {
    const take = getSelectedTake();
    const tl = ensureTakeNleTimeline(take);
    if (!take || !tl) return;
    const rStart = Math.min(st.cursorSec, st.rangeEndSec);
    const rEnd = Math.max(st.cursorSec + 0.2, st.rangeEndSec);
    pushNleUndoSnapshot();
    const res = cutRangeFromTimeline(tl.voiceClips, rStart, rEnd, "voice", { ripple: true });
    if (!res.didCut || !res.clips.length) {
      st.nleUndoStack.pop();
      setStatus("بازه انتخابی قابل حذف نیست (حداقل یک بخش از گفتار باید باقی بماند).", "err");
      return;
    }
    tl.voiceClips = res.clips;
    st.nleSelectedTrack = "voice";
    st.nleSelectedClipId = tl.voiceClips[0]?.id || null;
    st.rangeEndSec = +(rStart + 1.0).toFixed(2);
    syncClipInspectorUi();
    scheduleSaveNleTimeline();
    drawWaveform();
    setStatus(`✂ بازه [${formatClockTime(rStart)} تا ${formatClockTime(rEnd)}] کات و حذف شد و ادامه صدا به‌صورت یکپارچه (Ripple) به هم چسبید ✓`, "ok");
  }

  function deleteSelectedClipOnTimeline() {
    const take = getSelectedTake();
    const tl = ensureTakeNleTimeline(take);
    if (!take || !tl || !st.nleSelectedClipId) return;
    const track = st.nleSelectedTrack || "voice";
    const list = getTrackArray(tl, track);
    if (track === "voice" && list.length <= 1) {
      setStatus("نمی‌توان تنها کلیپ گفتار را کامل حذف کرد؛ ابتدا با کلید S یا C بخش مورد نظر را برش دهید یا با کلید X بازه را کات کنید.", "err");
      return;
    }
    pushNleUndoSnapshot();
    const nextClips = deleteClipFromList(list, st.nleSelectedClipId, track, { ripple: track === "voice" });
    if (nextClips.length === list.length) {
      st.nleUndoStack.pop();
      return;
    }
    setTrackArray(tl, track, nextClips);
    st.nleSelectedClipId = nextClips[0]?.id || tl.voiceClips[0]?.id || null;
    if (!nextClips.length) st.nleSelectedTrack = "voice";
    syncClipInspectorUi();
    scheduleSaveNleTimeline();
    drawWaveform();
    setStatus("🗑 کلیپ انتخابی حذف شد و فاصله زمانی به‌طور خودکار بسته شد ✓", "ok");
  }

  function dropTimelineMarkerAtPlayhead() {
    const take = getSelectedTake();
    if (!take) return;
    const t = +Number(st.cursorSec || 0).toFixed(2);
    const nextMarkers = Array.isArray(take.markers) ? [...take.markers] : [];
    nextMarkers.push({ t, label: "نشانگر تدوین" });
    take.markers = nextMarkers;
    void patchTake(take.id, { markers: nextMarkers });
    setStatus(`🚩 نشانگر تدوین در ثانیه ${formatClockTime(t)} ثبت شد ✓`, "ok");
  }

  function addImageClipToSlideTimeline() {
    const take = getSelectedTake();
    const tl = ensureTakeNleTimeline(take);
    const chosen = dom.nleImageSelect?.value;
    if (!take || !tl || !chosen) return;
    const proj = getProjectName();
    const newClip = {
      id: `img_${Date.now().toString(36)}_${Math.floor(Math.random() * 1000)}`,
      filename: chosen,
      url: `/projects/${encodeURIComponent(proj)}/img/${encodeURIComponent(chosen)}`,
      label: chosen,
      timelineStartSec: +Math.max(0, st.cursorSec).toFixed(2),
      durationSec: 3.0,
      position: "bottom_right",
      scale: 0.45,
      fadeInSec: 0.3,
      fadeOutSec: 0.4,
      muted: false,
    };
    pushNleUndoSnapshot();
    if (!Array.isArray(tl.imageClips)) tl.imageClips = [];
    tl.imageClips.push(newClip);
    st.nleSelectedTrack = "image";
    st.nleSelectedClipId = newClip.id;
    scheduleSaveNleTimeline();
    syncClipInspectorUi();
    drawWaveform();
    setStatus(`🖼️ تصویر «${chosen}» در مکان‌نما به لایه V2 اضافه شد ✓`, "ok");
  }

  async function handleCustomImageUpload() {
    const file = dom.uploadImageInput?.files?.[0];
    if (!file) return;
    const proj = getProjectName();
    if (!proj) return;
    const form = new FormData();
    form.append("file", file);
    setStatus("در حال بارگذاری تصویر جدید...", "info");
    try {
      const resp = await fetch(`/api/projects/${encodeURIComponent(proj)}/images?filename=${encodeURIComponent(file.name)}`, {
        method: "POST",
        body: form,
      });
      const json = await resp.json();
      if (!resp.ok || !json.ok) {
        setStatus("خطا در آپلود تصویر: " + (json.error || resp.status), "err");
        return;
      }
      await populateProjectImages();
      const safeName = json.filename || file.name;
      if (dom.nleImageSelect) dom.nleImageSelect.value = safeName;
      if (dom.btnAddNleImage) dom.btnAddNleImage.disabled = false;
      addImageClipToSlideTimeline();
      setStatus(`تصویر «${safeName}» ذخیره و به تایم‌لاین V2 افزوده شد ✓`, "ok");
    } catch {
      setStatus("خطا در برقراری ارتباط با سرور برای آپلود تصویر", "err");
    } finally {
      if (dom.uploadImageInput) dom.uploadImageInput.value = "";
    }
  }

  async function populateProjectImages() {
    const proj = getProjectName();
    if (!proj || !dom.nleImageSelect) return;
    try {
      const resp = await fetch(`/api/projects/${encodeURIComponent(proj)}`);
      const json = await resp.json();
      if (resp.ok && Array.isArray(json.images)) {
        st.projectImages = json.images;
        const cur = dom.nleImageSelect.value;
        dom.nleImageSelect.innerHTML = `<option value="">🖼️ انتخاب تصویر پروژه (V2)...</option>` +
          json.images.map((img) => `<option value="${img}">🖼️ ${img}</option>`).join("");
        if (cur && json.images.includes(cur)) dom.nleImageSelect.value = cur;
        if (dom.btnAddNleImage) dom.btnAddNleImage.disabled = !dom.nleImageSelect.value;
      }
    } catch {}
  }

  function addBgmClipToSlideTimeline() {
    const take = getSelectedTake();
    const tl = ensureTakeNleTimeline(take);
    if (!take || !tl) return;
    const val = dom.nleBgmSelect?.value || "";
    if (!val) {
      setStatus("ابتدا یک موزیک از لیست انتخاب کنید.", "err");
      return;
    }
    pushNleUndoSnapshot();
    const isAsset = val.startsWith("asset:");
    const id = val.slice(6);
    const optLabel = dom.nleBgmSelect.options[dom.nleBgmSelect.selectedIndex]?.textContent || "موزیک";
    const clip = buildSmartBgmClipForTimeline(tl, {
      trackId: isAsset ? "bgm-podcast-warm" : id,
      assetId: isAsset ? id : null,
      label: optLabel.replace(/^🎵\s*|^📁\s*/, ""),
      volume: 0.22,
      ducking: 0.68,
    });
    clip.id = `b_clip_${Date.now().toString(36)}`;
    tl.bgmClips.push(clip);
    st.nleSelectedTrack = "bgm";
    st.nleSelectedClipId = clip.id;
    syncClipInspectorUi();
    scheduleSaveNleTimeline();
    drawWaveform();
    setStatus(`🎵 موزیک «${clip.label}» با ورود/خروج نرم و داکینگ هوشمند به لایه A2 اضافه شد ✓`, "ok");
  }

  function addSfxClipAtPlayhead() {
    const take = getSelectedTake();
    const tl = ensureTakeNleTimeline(take);
    if (!take || !tl) return;
    const val = dom.nleSfxSelect?.value || "";
    if (!val) {
      setStatus("ابتدا یک افکت صوتی از لیست انتخاب کنید.", "err");
      return;
    }
    pushNleUndoSnapshot();
    const isAsset = val.startsWith("asset:");
    const id = val.slice(isAsset ? 6 : 4);
    const foundBuiltin = !isAsset ? (st.builtinSfx || []).find((s) => s.id === id) : null;
    const foundAsset = isAsset ? (st.audioAssets || []).find((a) => a.id === id) : null;
    const dur = Math.max(0.35, Number(foundBuiltin?.durationSec || foundAsset?.durationSec || 1.2));
    const optLabel = dom.nleSfxSelect.options[dom.nleSfxSelect.selectedIndex]?.textContent || "افکت";
    const clip = {
      id: `s_clip_${Date.now().toString(36)}`,
      sfxId: isAsset ? "sfx-soft-whoosh" : id,
      assetId: isAsset ? id : null,
      label: optLabel.replace(/^⚡\s*|^📁\s*/, ""),
      icon: "⚡",
      timelineStartSec: +Math.max(0, st.cursorSec).toFixed(2),
      durationSec: +dur.toFixed(2),
      volume: 0.65,
      muted: false,
    };
    tl.sfxClips.push(clip);
    st.nleSelectedTrack = "sfx";
    st.nleSelectedClipId = clip.id;
    syncClipInspectorUi();
    scheduleSaveNleTimeline();
    drawWaveform();
    setStatus(`⚡ افکت «${clip.label}» در مکان‌نما (${formatClockTime(clip.timelineStartSec)}) با نرم‌کننده تیزی و داکینگ خودکار زیر کلام درج شد ✓`, "ok");
  }

  async function handleCustomSfxUpload() {
    const file = dom.uploadSfxInput?.files?.[0];
    if (dom.uploadSfxInput) dom.uploadSfxInput.value = "";
    const proj = getProjectName();
    if (!file || !proj) return;
    const dot = file.name.lastIndexOf(".");
    const ext = dot >= 0 ? file.name.slice(dot).toLowerCase() : ".mp3";
    const stem = (dot >= 0 ? file.name.slice(0, dot) : file.name).slice(0, 48) || "افکت سفارشی";
    const params = new URLSearchParams({ ext, kind: "sfx", label: stem });
    setStatus(`در حال آپلود صدای «${stem}»...`, "info");
    try {
      const resp = await fetch(`/api/projects/${encodeURIComponent(proj)}/audio-lib/upload?${params.toString()}`, {
        method: "POST",
        body: file,
      });
      const json = await resp.json();
      if (!resp.ok || !json.ok) throw new Error(json.error || "خطا در آپلود افکت");
      st.audioAssets = json.audioLibrary || [];
      populateGlobalBgmSelect();
      populateNleAudioSelects();
      if (json.asset && dom.nleSfxSelect) {
        dom.nleSfxSelect.value = `asset:${json.asset.id}`;
        addSfxClipAtPlayhead();
      }
    } catch (err) {
      setStatus(err.message, "err");
    }
  }

  async function bakeSlideThreeBusMix() {
    const proj = getProjectName();
    const take = getSelectedTake();
    const tl = ensureTakeNleTimeline(take);
    if (!proj || !take || !tl || st.busyBakeMix) return;
    stopLiveNleMixPlayback();
    st.busyBakeMix = true;
    renderWorkspace();
    setStatus("🎬 در حال پخت میکس سه‌لایه (Voice-First LUFS + حفره فرکانسی کلام در موزیک + داکینگ و نرم‌کننده افکت) با FFmpeg...", "info");
    try {
      const cleanTl = JSON.parse(JSON.stringify(tl));
      delete cleanTl._takeId;
      const resp = await fetch(
        `/api/projects/${encodeURIComponent(proj)}/recordings/${encodeURIComponent(take.id)}/render-timeline`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            timeline: cleanTl,
            mixConfig: cleanTl.mixConfig,
            voicePreset: dom.voicePreset ? dom.voicePreset.value : "youtube-crisp",
          }),
        },
      );
      const json = await resp.json();
      if (!resp.ok || !json.ok) throw new Error(json.error || "خطا در پخت میکس اسلاید");
      st.manifest = json.manifest;
      st.selectedTakeId = json.take.id;
      st.nleTimeline = null;
      if (dom.audioPlayer) delete dom.audioPlayer.dataset.takeId;
      if (dom.videoPlayer) delete dom.videoPlayer.dataset.takeId;
      onManifestUpdated(st.manifest);
      setStatus("✅ میکس سه‌لایه این اسلاید با کیفیت استودیویی پخته و روی برداشت اعمال شد ✓", "ok");
    } catch (err) {
      setStatus(err.message, "err");
    } finally {
      st.busyBakeMix = false;
      renderAll();
    }
  }

  /* ---------------------------------------------------------------- Live 3-Bus Multi-Track Web Audio Preview */
  function resolveClipMediaUrl(clip, take) {
    if (!clip) return null;
    if (clip.track === "voice") {
      return take?.rawMediaUrl || take?.mediaUrl || null;
    }
    if (clip.assetId) {
      const found = (st.audioAssets || []).find((a) => a.id === clip.assetId);
      return found?.mediaUrl || null;
    }
    if (clip.track === "bgm" && clip.trackId) {
      const found = (st.builtinBgm || []).find((t) => t.id === clip.trackId);
      return found?.mediaUrl || `/api/audio-lib/builtin/bgm/${encodeURIComponent(clip.trackId)}.wav`;
    }
    if (clip.track === "sfx" && clip.sfxId) {
      const found = (st.builtinSfx || []).find((s) => s.id === clip.sfxId);
      return found?.mediaUrl || `/api/audio-lib/builtin/sfx/${encodeURIComponent(clip.sfxId)}.wav`;
    }
    return null;
  }

  function stopLiveNleMixPlayback() {
    st.nlePreviewPlaying = false;
    if (st.nlePreviewRaf) {
      cancelAnimationFrame(st.nlePreviewRaf);
      st.nlePreviewRaf = 0;
    }
    (st.nlePreviewNodes || []).forEach((node) => {
      try { node.el.pause(); } catch {}
    });
    st.nlePreviewNodes = [];
    if (dom.btnPlayNleMix) {
      dom.btnPlayNleMix.textContent = "▶ پخش میکس زنده سه‌لایه [Space]";
    }
    if (dom.playbackVuBadge) {
      dom.playbackVuBadge.classList.add("hidden");
    }
    drawWaveform();
  }

  function toggleLiveNleMixPlayback() {
    if (st.nlePreviewPlaying) {
      stopLiveNleMixPlayback();
      return;
    }
    const take = getSelectedTake();
    const tl = ensureTakeNleTimeline(take);
    if (!take || !tl) return;
    stopMasterBgmPreview();
    if (dom.audioPlayer) try { dom.audioPlayer.pause(); } catch {}
    if (dom.videoPlayer) try { dom.videoPlayer.pause(); } catch {}

    const totalDur = getNleTotalDuration(take);
    let headSec = st.cursorSec >= totalDur - 0.15 ? 0 : st.cursorSec;
    st.playheadSec = headSec;
    st.nlePreviewPlaying = true;
    if (dom.btnPlayNleMix) {
      dom.btnPlayNleMix.textContent = "⏸ توقف میکس زنده [Space]";
    }

    const mc = normalizeMixConfig(tl.mixConfig);
    const allClips = [
      ...(tl.voiceClips || []).map((c) => ({ ...c, track: "voice" })),
      ...(tl.bgmClips || []).map((c) => ({ ...c, track: "bgm" })),
      ...(tl.sfxClips || []).map((c) => ({ ...c, track: "sfx" })),
    ].filter((c) => !c.muted);

    const speed = Math.max(0.25, Math.min(3.0, Number(st.playbackSpeed) || 1.0));
    const nodes = allClips.map((clip) => {
      const url = resolveClipMediaUrl(clip, take);
      if (!url) return null;
      const el = new Audio(url);
      el.loop = Boolean(clip.track === "bgm" && clip.loop !== false);
      el.preload = "auto";
      el.playbackRate = speed;
      return { clip, el, active: false };
    }).filter(Boolean);
    st.nlePreviewNodes = nodes;

    let lastTs = performance.now();
    const tick = (now) => {
      if (!st.nlePreviewPlaying) return;
      const rawDt = Math.min(0.1, Math.max(0.001, (now - lastTs) / 1000));
      lastTs = now;
      const currentSpeed = Math.max(0.25, Math.min(3.0, Number(st.playbackSpeed) || 1.0));
      headSec += rawDt * currentSpeed;

      // In..Out Range Looping
      if (st.loopRangeActive) {
        const inPt = Math.min(st.cursorSec, st.rangeEndSec);
        const outPt = Math.max(st.cursorSec, st.rangeEndSec);
        if (outPt - inPt >= 0.25) {
          const loopRes = resolveLoopRange(headSec, inPt, outPt, true);
          if (loopRes.hasLooped) {
            headSec = loopRes.nextSec;
            nodes.forEach((node) => {
              node.active = false;
              try { node.el.pause(); } catch {}
            });
          }
        }
      }

      if (headSec >= totalDur) {
        if (st.loopRangeActive) {
          headSec = 0;
          nodes.forEach((node) => {
            node.active = false;
            try { node.el.pause(); } catch {}
          });
        } else {
          stopLiveNleMixPlayback();
          return;
        }
      }

      st.playheadSec = headSec;
      st.cursorSec = +headSec.toFixed(2);
      updateCursorUi();

      // Synchronize Live Stage preview with playhead
      broadcastScrubToStage(st.selectedSlideIdx, headSec);

      // Check if voice is active at current playhead (for live sidechain ducking of BGM & SFX)
      let voiceActive = false;
      for (const vc of (tl.voiceClips || [])) {
        if (vc.muted || mc.muteVoice) continue;
        const vd = getClipDurationSec(vc, "voice");
        if (headSec >= vc.timelineStartSec && headSec <= vc.timelineStartSec + vd) {
          voiceActive = true;
          break;
        }
      }

      let activeTotalRms = 0;
      nodes.forEach((node) => {
        const { clip, el } = node;
        el.playbackRate = currentSpeed;
        const isTrackMuted = (clip.track === "voice" && mc.muteVoice)
          || (clip.track === "bgm" && mc.muteBgm)
          || (clip.track === "sfx" && mc.muteSfx);

        const cStart = Number(clip.timelineStartSec) || 0;
        const cDur = getClipDurationSec(clip, clip.track);
        const cEnd = cStart + cDur;
        if (!isTrackMuted && headSec >= cStart && headSec < cEnd) {
          const offsetInClip = headSec - cStart;
          const targetMediaTime = (Number(clip.sourceStartSec || clip.sourceOffsetSec || 0)) + offsetInClip;
          let busGain = 1.0;
          if (clip.track === "voice") {
            busGain = mc.voiceBusGain;
          } else if (clip.track === "bgm") {
            const vocalPocketFactor = Math.pow(10, (mc.bgmVocalCarveDb * 0.35) / 20);
            const duckMult = voiceActive ? (1 - (Number(clip.ducking ?? 0.68) * 0.72)) : 1.0;
            busGain = mc.bgmMasterGain * vocalPocketFactor * duckMult;
          } else if (clip.track === "sfx") {
            const sfxDuckFactor = (mc.sfxDuckUnderVoice && voiceActive) ? 0.62 : 1.0;
            busGain = mc.sfxMasterGain * sfxDuckFactor;
          }
          const envGain = computeClipEnvelopeGain(clip, headSec, clip.track);
          const computedVol = Math.max(0.01, Math.min(1, envGain * busGain));
          el.volume = computedVol;
          activeTotalRms += computedVol * 0.45;
          if (!node.active) {
            node.active = true;
            try {
              el.currentTime = targetMediaTime;
              void el.play().catch(() => {});
            } catch {}
          }
        } else if (node.active) {
          node.active = false;
          try { el.pause(); } catch {}
        }
      });

      // Update VU Peak Level Meter
      const peak = computeVuPeakLevel(activeTotalRms, st.vuPeakDbfs);
      st.vuPeakDbfs = peak.dbfs;
      if (dom.playbackVuBadge) {
        dom.playbackVuBadge.classList.remove("hidden");
        dom.playbackVuBadge.textContent = `${peak.dbfs.toFixed(1)} dBFS (${currentSpeed}×)`;
        dom.playbackVuBadge.style.color = peak.isClipping ? "#ef4444" : "#7dd3fc";
        dom.playbackVuBadge.style.borderColor = peak.isClipping ? "#ef4444" : "rgba(56, 189, 248, 0.4)";
      }

      drawWaveform();
      st.nlePreviewRaf = requestAnimationFrame(tick);
    };
    st.nlePreviewRaf = requestAnimationFrame(tick);
  }

  function jumpToStudioSlide(slideIdx) {
    stopLiveNleMixPlayback();
    const slides = getSlides();
    const cov = computeSlideCoverage(st.manifest, slides);
    const bounded = Math.max(0, Math.min(Math.max(0, slides.length - 1), Number(slideIdx) || 0));
    st.selectedSlideIdx = bounded;
    const activeTake = cov.activeBySlide[bounded];
    st.selectedTakeId = activeTake ? activeTake.id : null;
    st.nleTimeline = null;
    st.cursorSec = 0;
    st.playheadSec = 0;
    if (dom.prompterViewport) dom.prompterViewport.scrollTop = 0;
    onSelectSlide(bounded);
    renderAll();
  }

  function startPrompterScroll() {
    if (st.prompterAutoScrolling) return;
    st.prompterAutoScrolling = true;
    if (dom.btnPrompterScrollToggle) dom.btnPrompterScrollToggle.textContent = "⏸ توقف اسکرول";
    let lastTs = performance.now();
    const tick = (now) => {
      if (!st.prompterAutoScrolling) return;
      const dt = Math.min(0.1, Math.max(0.001, (now - lastTs) / 1000));
      lastTs = now;
      if (dom.prompterViewport) {
        const voiceGatePassed = !st.isRecording || !st.prompterVoiceSync || st.currentRmsLevel >= 0.014;
        if (voiceGatePassed) {
          const pxPerSec = 28 * st.prompterSpeed * (st.prompterFontSize / 34);
          dom.prompterViewport.scrollTop += pxPerSec * dt;
        }
      }
      st.prompterRaf = requestAnimationFrame(tick);
    };
    st.prompterRaf = requestAnimationFrame(tick);
  }

  function stopPrompterScroll() {
    st.prompterAutoScrolling = false;
    if (st.prompterRaf) {
      cancelAnimationFrame(st.prompterRaf);
      st.prompterRaf = 0;
    }
    if (dom.btnPrompterScrollToggle) dom.btnPrompterScrollToggle.textContent = "▶ اسکرول تمرین";
  }

  function renderPrompterPanel() {
    if (!dom.bigPrompterPanel) return;
    const slides = getSlides();
    const slide = slides[st.selectedSlideIdx] || null;
    const rawScript = extractFullSlidePrompterScript(slide);
    const words = rawScript.trim() ? rawScript.trim().split(/\s+/).length : 0;
    const estSec = Math.max(2, Math.round((words / 130) * 60));

    if (dom.prompterSlideBadge) {
      dom.prompterSlideBadge.textContent = `${slideLabel(slide, st.selectedSlideIdx)} (از ${toFa(slides.length || 1)})`;
    }
    if (dom.prompterWordStats) {
      dom.prompterWordStats.textContent = `${toFa(words)} کلمه · ~${toFa(estSec)} ثانیه خوانش`;
    }
    if (dom.prompterText) {
      const displayScript = rawScript || "متن گفتار (say) برای این اسلاید ثبت نشده است — روی «✎ ویرایش متن اسلاید» کلیک کنید و متن پرامپت را بنویسید.";
      const isLtrScript = Boolean(rawScript) && /[A-Za-z]/.test(rawScript) && !/[\u0600-\u06FF]/.test(rawScript);
      dom.prompterText.dir = isLtrScript ? "ltr" : "rtl";
      dom.prompterText.textContent = displayScript;
      dom.prompterText.style.fontSize = `${st.prompterFontSize}px`;
      if (dom.prompterTextarea) dom.prompterTextarea.dir = isLtrScript ? "ltr" : "rtl";
    }
    if (dom.btnPrompterPrevSlide) dom.btnPrompterPrevSlide.disabled = st.selectedSlideIdx <= 0;
    if (dom.btnPrompterNextSlide) dom.btnPrompterNextSlide.disabled = st.selectedSlideIdx >= Math.max(0, slides.length - 1);
    if (dom.btnPrompterRecord) {
      dom.btnPrompterRecord.textContent = st.isRecording
        ? "■ توقف و ذخیره ضبط اسلاید"
        : `● شروع ضبط اسلاید ${toFa(st.selectedSlideIdx + 1)} با پرامپت [R]`;
      dom.btnPrompterRecord.classList.toggle("pulsing", st.isRecording);
    }
  }

  function setStatus(msg, kind = "info") {
    st.statusText = msg || "";
    st.statusKind = kind;
    if (!dom.statusBanner) return;
    dom.statusBanner.textContent = st.statusText;
    dom.statusBanner.className = `rec-status-msg ${kind === "err" ? "err" : kind === "ok" ? "ok" : ""}`;
    dom.statusBanner.classList.toggle("hidden", !st.statusText);
  }

  function getTakesForSlide(slideIdx) {
    return (st.manifest.takes || []).filter((t) => Number(t.slideIndex) === Number(slideIdx));
  }

  function getSelectedTake() {
    const takes = getTakesForSlide(st.selectedSlideIdx);
    if (!takes.length) return null;
    const found = st.selectedTakeId ? takes.find((t) => t.id === st.selectedTakeId) : null;
    if (found) return found;
    const activeId = st.manifest.activeTakeBySlide?.[String(st.selectedSlideIdx)];
    return takes.find((t) => t.id === activeId) || takes[takes.length - 1];
  }

  function getActivePlayer(take) {
    if (!take) return null;
    return take.hasVideo ? dom.videoPlayer : dom.audioPlayer;
  }

  function setCursor(sec, isScrub = false) {
    const take = getSelectedTake();
    const totalDur = getNleTotalDuration(take);
    const bounded = clampPunchRange(totalDur, sec, st.rangeEndSec, st.punchMode);
    st.cursorSec = bounded.startSec;
    st.playheadSec = bounded.startSec;
    if (st.punchMode === "replace_range" && st.rangeEndSec <= st.cursorSec + 0.15) {
      st.rangeEndSec = bounded.endSec;
    }
    if (dom.punchStartInp) dom.punchStartInp.value = String(st.cursorSec);
    if (dom.punchEndInp) dom.punchEndInp.value = String(st.rangeEndSec);
    updateCursorUi();
    drawWaveform();

    broadcastScrubToStage(st.selectedSlideIdx, st.cursorSec);
    if (isScrub && !st.nlePreviewPlaying) {
      performAudioScrub(st.cursorSec, totalDur, take);
    }
  }

  function updateCursorUi() {
    if (dom.cursorReadout) {
      dom.cursorReadout.textContent = `مکان‌نما: ${formatClockTime(st.cursorSec)}`;
    }
  }

  function populateNleAudioSelects() {
    if (dom.nleBgmSelect) {
      const prev = dom.nleBgmSelect.value;
      dom.nleBgmSelect.innerHTML = `<option value="">🎵 انتخاب موزیک اسلاید...</option>`;
      (st.builtinBgm || []).forEach((trk) => {
        const opt = document.createElement("option");
        opt.value = `track:${trk.id}`;
        opt.textContent = `🎵 ${trk.label || trk.title || trk.id}`;
        dom.nleBgmSelect.appendChild(opt);
      });
      (st.audioAssets || []).filter((a) => a.kind !== "sfx").forEach((asset) => {
        const opt = document.createElement("option");
        opt.value = `asset:${asset.id}`;
        opt.textContent = `📁 ${asset.label || asset.title || asset.filename || asset.id}`;
        dom.nleBgmSelect.appendChild(opt);
      });
      if (prev && [...dom.nleBgmSelect.options].some((o) => o.value === prev)) {
        dom.nleBgmSelect.value = prev;
      } else if (dom.nleBgmSelect.options.length > 1) {
        dom.nleBgmSelect.selectedIndex = 1;
      }
    }

    if (dom.nleSfxSelect) {
      const prev = dom.nleSfxSelect.value;
      dom.nleSfxSelect.innerHTML = `<option value="">⚡ انتخاب افکت صوتی...</option>`;
      (st.builtinSfx || []).forEach((sfx) => {
        const opt = document.createElement("option");
        opt.value = `sfx:${sfx.id}`;
        opt.textContent = `⚡ ${sfx.label || sfx.title || sfx.id}`;
        dom.nleSfxSelect.appendChild(opt);
      });
      (st.audioAssets || []).filter((a) => a.kind === "sfx").forEach((asset) => {
        const opt = document.createElement("option");
        opt.value = `asset:${asset.id}`;
        opt.textContent = `📁 ${asset.label || asset.title || asset.filename || asset.id}`;
        dom.nleSfxSelect.appendChild(opt);
      });
      if (prev && [...dom.nleSfxSelect.options].some((o) => o.value === prev)) {
        dom.nleSfxSelect.value = prev;
      } else if (dom.nleSfxSelect.options.length > 1) {
        dom.nleSfxSelect.selectedIndex = 1;
      }
    }
  }

  function populateGlobalBgmSelect() {
    if (!dom.globalBgm) return;
    const prev = dom.globalBgm.value || st.manifest.stitchConfig?.globalBgmTrack || "";
    dom.globalBgm.innerHTML = "";
    const noneOpt = document.createElement("option");
    noneOpt.value = "";
    noneOpt.textContent = "بدون موزیک سراسری (فقط صدای اسلایدها)";
    dom.globalBgm.appendChild(noneOpt);

    (st.builtinBgm || []).forEach((trk) => {
      const opt = document.createElement("option");
      opt.value = `track:${trk.id}`;
      opt.textContent = `🎵 ${trk.label || trk.title || trk.id}`;
      dom.globalBgm.appendChild(opt);
    });

    (st.audioAssets || []).filter((a) => a.kind !== "sfx").forEach((asset) => {
      const opt = document.createElement("option");
      opt.value = `asset:${asset.id}`;
      opt.textContent = `📁 ${asset.label}`;
      dom.globalBgm.appendChild(opt);
    });

    if (prev && [...dom.globalBgm.options].some((o) => o.value === prev)) {
      dom.globalBgm.value = prev;
    }
  }

  function applyManifestStitchConfigToDom() {
    const cfg = st.manifest?.stitchConfig;
    if (!cfg || typeof cfg !== "object") return;
    if (cfg.globalBgmTrack && dom.globalBgm) {
      if ([...dom.globalBgm.options].some((o) => o.value === cfg.globalBgmTrack)) {
        dom.globalBgm.value = cfg.globalBgmTrack;
      }
    }
    if (cfg.globalBgmVolume != null && dom.bgmVolume) {
      st.bgmVolumePct = Math.round(Number(cfg.globalBgmVolume) * 100);
      dom.bgmVolume.value = String(st.bgmVolumePct);
      dom.bgmVolVal.textContent = `${st.bgmVolumePct}%`;
    }
    if (cfg.globalBgmDucking != null && dom.bgmDucking) {
      st.bgmDuckingPct = Math.round(Number(cfg.globalBgmDucking) * 100);
      dom.bgmDucking.value = String(st.bgmDuckingPct);
      dom.bgmDuckVal.textContent = `${st.bgmDuckingPct}%`;
    }
    if (cfg.globalBgmStartSec != null && dom.bgmStartSec) {
      st.bgmStartSec = Math.max(0, Number(cfg.globalBgmStartSec) || 0);
      dom.bgmStartSec.value = String(st.bgmStartSec);
    }
    if (cfg.globalBgmEndSec != null && dom.bgmEndSec) {
      st.bgmEndSec = Math.max(0, Number(cfg.globalBgmEndSec) || 0);
      dom.bgmEndSec.value = String(st.bgmEndSec);
    }
    if (cfg.globalBgmOffsetSec != null && dom.bgmOffsetSec) {
      st.bgmOffsetSec = Math.max(0, Number(cfg.globalBgmOffsetSec) || 0);
      dom.bgmOffsetSec.value = String(st.bgmOffsetSec);
    }
    if (cfg.globalBgmFadeInSec != null && dom.bgmFadeInSec) {
      st.bgmFadeInSec = Math.max(0, Number(cfg.globalBgmFadeInSec) || 1.5);
      dom.bgmFadeInSec.value = String(st.bgmFadeInSec);
    }
    if (cfg.globalBgmFadeOutSec != null && dom.bgmFadeOutSec) {
      st.bgmFadeOutSec = Math.max(0, Number(cfg.globalBgmFadeOutSec) || 1.8);
      dom.bgmFadeOutSec.value = String(st.bgmFadeOutSec);
    }
  }

  async function refreshManifest() {
    const proj = getProjectName();
    if (!proj) return;
    try {
      const [recResp, libResp] = await Promise.all([
        fetch(`/api/projects/${encodeURIComponent(proj)}/recordings`),
        fetch(`/api/projects/${encodeURIComponent(proj)}/audio-lib`).catch(() => null),
      ]);
      const json = await recResp.json();
      if (libResp && libResp.ok) {
        const libJson = await libResp.json().catch(() => null);
        if (libJson && libJson.ok) {
          st.builtinBgm = libJson.builtinBgm || [];
          st.builtinSfx = libJson.builtinSfx || [];
          st.audioAssets = libJson.assets || [];
          populateGlobalBgmSelect();
          populateNleAudioSelects();
        }
      }
      if (recResp.ok && json.ok && json.manifest) {
        st.manifest = json.manifest;
        populateGlobalBgmSelect();
        populateNleAudioSelects();
        applyManifestStitchConfigToDom();
        onManifestUpdated(st.manifest);
        renderAll();
      }
    } catch {
      // keep existing state cleanly
    }
  }

  /* ---------------------------------------------------------------- Unified 3-Track NLE Timeline + Waveform Canvas */
  function drawWaveform() {
    const canvas = dom.waveCanvas;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const w = canvas.width;
    const h = canvas.height;
    ctx.clearRect(0, 0, w, h);

    ctx.fillStyle = "#070b13";
    ctx.fillRect(0, 0, w, h);

    const take = getSelectedTake();
    if (!take) {
      ctx.fillStyle = "#64748b";
      ctx.font = "13px Vazirmatn, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText("هنوز برداشتی برای این اسلاید ثبت نشده است — دکمه ضبط [R] را بزنید یا فایل آپلود کنید", w / 2, h / 2 + 5);
      return;
    }

    const tl = ensureTakeNleTimeline(take);
    const dur = getNleTotalDuration(take);
    const rawDur = Math.max(0.1, Number(take.durationSec) || dur);
    const peaks = Array.isArray(take.peaks) && take.peaks.length ? take.peaks : new Array(120).fill(0.22);
    const headerW = 74;
    const trackAreaW = Math.max(100, w - headerW);
    const secToX = (s) => headerW + (Math.max(0, Math.min(dur, s)) / dur) * trackAreaW;

    // Top Ruler (y: 0..22)
    ctx.fillStyle = "#0e1627";
    ctx.fillRect(0, 0, w, 22);
    ctx.fillStyle = "#94a3b8";
    ctx.font = "bold 10px Vazirmatn, sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("تایم‌لاین NLE", headerW / 2, 14);

    const stepSec = dur <= 8 ? 1 : dur <= 20 ? 2 : dur <= 60 ? 5 : 10;
    ctx.font = "10px monospace";
    ctx.strokeStyle = "rgba(255,255,255,0.14)";
    for (let s = 0; s <= dur; s += stepSec) {
      const x = secToX(s);
      ctx.beginPath();
      ctx.moveTo(x, 14);
      ctx.lineTo(x, 22);
      ctx.stroke();
      if (x > headerW + 18 && x < w - 18) {
        ctx.fillText(formatClockTime(s), x, 11);
      }
    }

    // Track Lane Geometry (Premiere-Style 4 Tracks: V2 Images + V1 Speech + A2 Music + A3 SFX)
    const lanes = [
      { key: "image", label: "V2 تصویر", y: 24, h: 46, bg: "#130f1e", accent: "#ec4899" },
      { key: "voice", label: "V1 گفتار", y: 72, h: 70, bg: "#0b1322", accent: "#10b981" },
      { key: "bgm", label: "A2 موزیک", y: 144, h: 44, bg: "#0d1526", accent: "#f5b700" },
      { key: "sfx", label: "A3 افکت", y: 190, h: 44, bg: "#0b1220", accent: "#38bdf8" },
    ];

    lanes.forEach((ln) => {
      ctx.fillStyle = ln.bg;
      ctx.fillRect(headerW, ln.y, trackAreaW, ln.h);
      ctx.fillStyle = "#111a2e";
      ctx.fillRect(0, ln.y, headerW - 2, ln.h);
      ctx.fillStyle = st.nleSelectedTrack === ln.key ? ln.accent : "#94a3b8";
      ctx.font = "bold 11px Vazirmatn, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText(ln.label, headerW / 2, ln.y + ln.h / 2 + 4);
    });

    // Draw V2 Image Clips (Overlay / B-Roll / Graphics)
    (tl.imageClips || []).forEach((ic) => {
      const cDur = getClipDurationSec(ic, "image");
      const x1 = secToX(ic.timelineStartSec);
      const x2 = secToX(ic.timelineStartSec + cDur);
      const cw = Math.max(12, x2 - x1);
      const isSel = st.nleSelectedClipId === ic.id;
      const ly = 26;
      const lh = 42;

      ctx.fillStyle = isSel ? "rgba(236, 72, 153, 0.32)" : "rgba(236, 72, 153, 0.18)";
      ctx.strokeStyle = isSel ? "#f472b6" : "rgba(236, 72, 153, 0.55)";
      ctx.lineWidth = isSel ? 2 : 1.2;
      ctx.fillRect(x1, ly, cw, lh);
      ctx.strokeRect(x1, ly, cw, lh);

      // Trim handles
      ctx.fillStyle = isSel ? "#f472b6" : "rgba(244, 114, 182, 0.6)";
      ctx.fillRect(x1, ly, 5, lh);
      ctx.fillRect(Math.max(x1 + 5, x2 - 5), ly, 5, lh);

      // Fade ramps
      const fiPx = Math.min(cw * 0.45, ((ic.fadeInSec || 0.3) / dur) * trackAreaW);
      const foPx = Math.min(cw * 0.45, ((ic.fadeOutSec || 0.4) / dur) * trackAreaW);
      ctx.strokeStyle = "#fbcfe8";
      ctx.lineWidth = 1.4;
      ctx.beginPath();
      ctx.moveTo(x1, ly + lh);
      ctx.lineTo(x1 + fiPx, ly + 4);
      ctx.lineTo(x2 - foPx, ly + 4);
      ctx.lineTo(x2, ly + lh);
      ctx.stroke();

      ctx.fillStyle = "#fdf2f8";
      ctx.font = "bold 10px Vazirmatn, sans-serif";
      ctx.textAlign = "right";
      const posMap = { center: "مرکز", bottom_right: "پایین‌راست", bottom_left: "پایین‌چپ", top_right: "بالاراست", top_left: "بالاچپ", fullscreen: "تمام‌صفحه" };
      const posLabel = posMap[ic.position] || "تصویر";
      const lbl = ic.label || ic.filename || "تصویر";
      if (cw > 50) {
        ctx.fillText(`🖼️ ${lbl} [${posLabel}]`, x2 - 7, ly + 22);
      } else {
        ctx.fillText("🖼️", x2 - 5, ly + 22);
      }
    });

    // Draw V1 Voice Clips with real Waveform inside each clip
    (tl.voiceClips || []).forEach((vc) => {
      const cDur = getClipDurationSec(vc, "voice");
      const x1 = secToX(vc.timelineStartSec);
      const x2 = secToX(vc.timelineStartSec + cDur);
      const cw = Math.max(8, x2 - x1);
      const isSel = st.nleSelectedClipId === vc.id;
      const ly = 74;
      const lh = 66;

      ctx.fillStyle = isSel ? "rgba(16, 185, 129, 0.22)" : "rgba(16, 185, 129, 0.12)";
      ctx.strokeStyle = isSel ? "#34d399" : "rgba(16, 185, 129, 0.45)";
      ctx.lineWidth = isSel ? 2 : 1.2;
      ctx.fillRect(x1, ly, cw, lh);
      ctx.strokeRect(x1, ly, cw, lh);

      // Trim handles
      ctx.fillStyle = isSel ? "#34d399" : "rgba(52, 211, 153, 0.55)";
      ctx.fillRect(x1, ly, 5, lh);
      ctx.fillRect(Math.max(x1 + 5, x2 - 5), ly, 5, lh);

      // Waveform bars mapped from sourceStartSec..sourceEndSec
      const srcInRatio = Math.max(0, Math.min(1, (vc.sourceStartSec || 0) / rawDur));
      const srcOutRatio = Math.max(srcInRatio + 0.01, Math.min(1, (vc.sourceEndSec || rawDur) / rawDur));
      const numBars = Math.max(6, Math.min(120, Math.floor(cw / 4)));
      const barW = (cw - 8) / numBars;
      const volScale = Math.max(0.2, Math.min(1.4, Number(vc.gain) || 1));

      for (let i = 0; i < numBars; i += 1) {
        const pRatio = srcInRatio + (i / numBars) * (srcOutRatio - srcInRatio);
        const pIdx = Math.min(peaks.length - 1, Math.floor(pRatio * peaks.length));
        const amp = Math.max(0.07, Math.min(1, (Number(peaks[pIdx]) || 0.18) * volScale));
        const bh = amp * (lh * 0.72);
        const bx = x1 + 4 + i * barW;
        ctx.fillStyle = isSel ? "#6ee7b7" : "#34d399";
        ctx.fillRect(bx, ly + (lh - bh) / 2, Math.max(1.4, barW - 1.2), bh);
      }

      // Clip title
      if (cw > 52) {
        ctx.fillStyle = "#ecfdf5";
        ctx.font = "bold 10.5px Vazirmatn, sans-serif";
        ctx.textAlign = "right";
        ctx.fillText(vc.label || "گفتار", x2 - 8, ly + 14);
      }
    });

    // Draw A2 BGM Clips with envelope
    (tl.bgmClips || []).forEach((bc) => {
      const cDur = getClipDurationSec(bc, "bgm");
      const x1 = secToX(bc.timelineStartSec);
      const x2 = secToX(bc.timelineStartSec + cDur);
      const cw = Math.max(8, x2 - x1);
      const isSel = st.nleSelectedClipId === bc.id;
      const ly = 146;
      const lh = 40;

      ctx.fillStyle = isSel ? "rgba(245, 183, 0, 0.25)" : "rgba(245, 183, 0, 0.14)";
      ctx.strokeStyle = isSel ? "#fbbf24" : "rgba(245, 183, 0, 0.45)";
      ctx.lineWidth = isSel ? 2 : 1.2;
      ctx.fillRect(x1, ly, cw, lh);
      ctx.strokeRect(x1, ly, cw, lh);

      const fiPx = Math.min(cw * 0.45, ((bc.fadeInSec || 0.8) / dur) * trackAreaW);
      const foPx = Math.min(cw * 0.45, ((bc.fadeOutSec || 1.2) / dur) * trackAreaW);
      const topY = ly + 8;
      const botY = ly + lh - 3;
      ctx.strokeStyle = "#fde68a";
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.moveTo(x1, botY);
      ctx.lineTo(x1 + fiPx, topY);
      ctx.lineTo(x2 - foPx, topY);
      ctx.lineTo(x2, botY);
      ctx.stroke();

      if (cw > 45) {
        ctx.fillStyle = "#fef3c7";
        ctx.font = "bold 10px Vazirmatn, sans-serif";
        ctx.textAlign = "right";
        ctx.fillText(`🎵 ${bc.label || "موزیک"} (Duck ${Math.round((bc.ducking ?? 0.68) * 100)}%)`, x2 - 7, ly + 22);
      }
    });

    // Draw A3 SFX Clips
    (tl.sfxClips || []).forEach((sc) => {
      const cDur = getClipDurationSec(sc, "sfx");
      const x1 = secToX(sc.timelineStartSec);
      const x2 = secToX(sc.timelineStartSec + cDur);
      const cw = Math.max(14, x2 - x1);
      const isSel = st.nleSelectedClipId === sc.id;
      const ly = 192;
      const lh = 40;

      ctx.fillStyle = isSel ? "rgba(56, 189, 248, 0.30)" : "rgba(56, 189, 248, 0.17)";
      ctx.strokeStyle = isSel ? "#38bdf8" : "rgba(56, 189, 248, 0.55)";
      ctx.lineWidth = isSel ? 2 : 1.2;
      ctx.fillRect(x1, ly, cw, lh);
      ctx.strokeRect(x1, ly, cw, lh);

      ctx.fillStyle = "#e0f2fe";
      ctx.font = "bold 10px Vazirmatn, sans-serif";
      ctx.textAlign = "center";
      const lbl = sc.label || "افکت";
      ctx.fillText(cw > 55 ? `⚡ ${lbl}` : "⚡", x1 + cw / 2, ly + 22);
    });

    // Punch-in / Selection Range overlay
    const curX = secToX(st.cursorSec);
    if (st.punchMode === "replace_range") {
      const endX = secToX(Math.max(st.cursorSec + 0.15, st.rangeEndSec));
      ctx.fillStyle = "rgba(239, 68, 68, 0.18)";
      ctx.fillRect(curX, 24, Math.max(4, endX - curX), h - 24);
      ctx.strokeStyle = "#ef4444";
      ctx.lineWidth = 1.5;
      ctx.strokeRect(curX, 24, Math.max(4, endX - curX), h - 24);
    } else if (st.punchMode === "insert_at_playhead") {
      // Glowing green/amber insert indicator at playhead
      ctx.fillStyle = "rgba(245, 183, 0, 0.18)";
      ctx.fillRect(curX - 3, 24, 6, h - 24);
    } else if (curX > headerW && curX < w) {
      ctx.fillStyle = "rgba(245, 183, 0, 0.09)";
      ctx.fillRect(curX, 24, w - curX, h - 24);
    }

    // Mistake markers
    (take.markers || []).forEach((m) => {
      const mx = secToX(Number(m.t) || 0);
      ctx.strokeStyle = "#ef4444";
      ctx.lineWidth = 1.8;
      ctx.beginPath();
      ctx.moveTo(mx, 0);
      ctx.lineTo(mx, h);
      ctx.stroke();
      ctx.fillStyle = "#ef4444";
      ctx.beginPath();
      ctx.arc(mx, 10, 4, 0, Math.PI * 2);
      ctx.fill();
    });

    // Cursor / Playhead line
    ctx.strokeStyle = "#fbbf24";
    ctx.lineWidth = 2.2;
    ctx.beginPath();
    ctx.moveTo(curX, 0);
    ctx.lineTo(curX, h);
    ctx.stroke();

    // Playhead top cap
    ctx.fillStyle = "#fbbf24";
    ctx.beginPath();
    ctx.moveTo(curX - 6, 0);
    ctx.lineTo(curX + 6, 0);
    ctx.lineTo(curX, 9);
    ctx.closePath();
    ctx.fill();

    const phX = secToX(st.playheadSec);
    if (Math.abs(phX - curX) > 2) {
      ctx.strokeStyle = "#38bdf8";
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.moveTo(phX, 0);
      ctx.lineTo(phX, h);
      ctx.stroke();
    }

    // Premiere-style magnetic snap guide line
    if (st.magneticSnap && typeof st.activeSnapGuide === "number") {
      const sx = secToX(st.activeSnapGuide);
      ctx.save();
      ctx.setLineDash([4, 3]);
      ctx.strokeStyle = "#facc15";
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      ctx.moveTo(sx, 0);
      ctx.lineTo(sx, h);
      ctx.stroke();
      ctx.fillStyle = "#facc15";
      ctx.font = "bold 9px monospace";
      ctx.textAlign = "center";
      ctx.fillText("🧲 SNAP", sx, 11);
      ctx.restore();
    }
  }

  function wireNleCanvasInteraction() {
    const canvas = dom.waveCanvas;
    if (!canvas) return;
    const headerW = 74;

    const eventToCoords = (ev) => {
      const rect = canvas.getBoundingClientRect();
      const x = ((ev.clientX - rect.left) / Math.max(1, rect.width)) * canvas.width;
      const y = ((ev.clientY - rect.top) / Math.max(1, rect.height)) * canvas.height;
      const dur = getNleTotalDuration();
      const trackAreaW = Math.max(100, canvas.width - headerW);
      const sec = +Math.max(0, Math.min(dur, ((x - headerW) / trackAreaW) * dur)).toFixed(2);
      const track = y < 24 ? "ruler" : y < 72 ? "image" : y < 144 ? "voice" : y < 190 ? "bgm" : "sfx";
      return { x, y, sec, dur, track, trackAreaW };
    };

    canvas.addEventListener("pointerdown", (ev) => {
      const take = getSelectedTake();
      const tl = ensureTakeNleTimeline(take);
      if (!take || !tl) return;
      const { x, sec, dur, track, trackAreaW } = eventToCoords(ev);
      if (x < headerW) {
        if (track !== "ruler") {
          st.nleSelectedTrack = track;
          drawWaveform();
        }
        return;
      }

      setCursor(sec, true);
      const player = getActivePlayer(take);
      if (player && !st.nlePreviewPlaying) {
        try { player.currentTime = Math.min(take.durationSec || sec, sec); } catch {}
      }

      if (track === "ruler") {
        st.nleDrag = { kind: "scrub" };
        try { canvas.setPointerCapture(ev.pointerId); } catch {}
        return;
      }

      st.nleSelectedTrack = track;
      const list = getTrackArray(tl, track);
      const hit = list.find((c) => {
        const cDur = getClipDurationSec(c, track);
        return sec >= c.timelineStartSec - 0.04 && sec <= c.timelineStartSec + cDur + 0.04;
      });

      if (hit) {
        st.nleSelectedClipId = hit.id;
        syncClipInspectorUi();

        if (st.nleTool === "razor") {
          splitAtCurrentPlayhead();
          return;
        }

        const cDur = getClipDurationSec(hit, track);
        const x1 = headerW + (hit.timelineStartSec / dur) * trackAreaW;
        const x2 = headerW + ((hit.timelineStartSec + cDur) / dur) * trackAreaW;
        if (Math.abs(x - x1) <= 10) {
          pushNleUndoSnapshot();
          st.nleDrag = { kind: "trim-start", track, clipId: hit.id };
        } else if (Math.abs(x - x2) <= 10) {
          pushNleUndoSnapshot();
          st.nleDrag = { kind: "trim-end", track, clipId: hit.id };
        } else {
          pushNleUndoSnapshot();
          st.nleDrag = {
            kind: "move",
            track,
            clipId: hit.id,
            offsetSec: sec - hit.timelineStartSec,
          };
        }
        try { canvas.setPointerCapture(ev.pointerId); } catch {}
      }
      drawWaveform();
    });

    canvas.addEventListener("pointermove", (ev) => {
      if (!st.nleDrag) return;
      const take = getSelectedTake();
      const tl = ensureTakeNleTimeline(take);
      if (!take || !tl) return;
      const { sec } = eventToCoords(ev);

      if (st.nleDrag.kind === "scrub") {
        setCursor(sec, true);
        return;
      }

      const track = st.nleDrag.track;
      const list = getTrackArray(tl, track);
      const clip = list.find((c) => c.id === st.nleDrag.clipId);
      if (!clip) return;

      const snapPoints = st.magneticSnap
        ? collectTimelineSnapPoints(tl, st.cursorSec, { inSec: st.punchInStartSec, outSec: st.punchInEndSec, markers: take.markers })
        : [];

      if (st.nleDrag.kind === "move") {
        const proposed = sec - (st.nleDrag.offsetSec || 0);
        const cDur = getClipDurationSec(clip, track);
        const res = resolveNonOverlappingMove(list, clip.id, proposed, cDur, track, {
          snapPoints,
          snapThreshold: 0.14,
        });
        clip.timelineStartSec = res.timelineStartSec;
        st.activeSnapGuide = res.snappedGuide;
      } else if (st.nleDrag.kind === "trim-start") {
        const res = resolveNonOverlappingTrim(list, clip.id, "start", sec, track, {
          snapPoints,
          snapThreshold: 0.14,
        });
        st.activeSnapGuide = res.snappedGuide;
        const nextStart = res.resolvedSec;
        if (track === "voice") {
          const delta = nextStart - clip.timelineStartSec;
          clip.timelineStartSec = nextStart;
          clip.sourceStartSec = +Math.max(0, (clip.sourceStartSec || 0) + delta).toFixed(2);
        } else {
          const oldEnd = clip.timelineStartSec + getClipDurationSec(clip, track);
          clip.durationSec = +Math.max(0.18, oldEnd - nextStart).toFixed(2);
          clip.timelineStartSec = nextStart;
        }
      } else if (st.nleDrag.kind === "trim-end") {
        const res = resolveNonOverlappingTrim(list, clip.id, "end", sec, track, {
          snapPoints,
          snapThreshold: 0.14,
        });
        st.activeSnapGuide = res.snappedGuide;
        const nextEnd = res.resolvedSec;
        const nextDur = +Math.max(0.18, nextEnd - clip.timelineStartSec).toFixed(2);
        if (track === "voice") {
          clip.sourceEndSec = +Math.min(take.durationSec || 999, (clip.sourceStartSec || 0) + nextDur).toFixed(2);
        } else {
          clip.durationSec = nextDur;
        }
      }
      syncClipInspectorUi();
      drawWaveform();
    });

    const finishDrag = () => {
      st.activeSnapGuide = null;
      if (st.nleDrag && st.nleDrag.kind !== "scrub") {
        scheduleSaveNleTimeline();
      }
      st.nleDrag = null;
      drawWaveform();
    };
    canvas.addEventListener("pointerup", finishDrag);
    canvas.addEventListener("pointercancel", finishDrag);
  }

  /* ---------------------------------------------------------------- Master Multi-Slide Global BGM Timeline */
  function getMasterEffectiveRange() {
    const slides = getSlides();
    const cov = computeSlideCoverage(st.manifest, slides);
    const totalDur = Math.max(4, cov.totalEffectiveSec || 12);
    const startSec = Math.max(0, Math.min(totalDur - 0.3, Number(st.bgmStartSec) || 0));
    const rawEnd = Number(st.bgmEndSec);
    const endSec = rawEnd > startSec + 0.2 ? Math.min(totalDur, rawEnd) : totalDur;
    const clipDur = Math.max(0.2, +(endSec - startSec).toFixed(2));
    const fadeInSec = Math.min(clipDur * 0.48, Math.max(0, Number(st.bgmFadeInSec) || 0));
    const fadeOutSec = Math.min(clipDur * 0.48, Math.max(0, Number(st.bgmFadeOutSec) || 0));
    return { cov, slides, totalDur, startSec, endSec, clipDur, fadeInSec, fadeOutSec };
  }

  function drawMasterTimeline() {
    const canvas = dom.masterTimelineCanvas;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const w = canvas.width;
    const h = canvas.height;
    ctx.clearRect(0, 0, w, h);

    ctx.fillStyle = "#060a12";
    ctx.fillRect(0, 0, w, h);

    const { cov, slides, totalDur, startSec, endSec, fadeInSec, fadeOutSec } = getMasterEffectiveRange();
    if (dom.bgmTimelineBadge) {
      const hasTrack = Boolean(dom.globalBgm && dom.globalBgm.value);
      dom.bgmTimelineBadge.textContent = hasTrack
        ? `موزیک از ${formatClockTime(startSec)} تا ${formatClockTime(endSec)} (کل: ${formatClockTime(totalDur)})`
        : `کل زمان اسلایدها: ${formatClockTime(totalDur)}`;
    }

    // Top Ruler (0 .. 18px)
    ctx.fillStyle = "#0e1626";
    ctx.fillRect(0, 0, w, 20);
    ctx.strokeStyle = "rgba(255,255,255,0.12)";
    ctx.lineWidth = 1;
    const stepSec = totalDur <= 15 ? 2 : totalDur <= 45 ? 5 : totalDur <= 120 ? 10 : 20;
    ctx.font = "10px monospace";
    ctx.fillStyle = "#94a3b8";
    ctx.textAlign = "center";
    for (let s = 0; s <= totalDur; s += stepSec) {
      const x = (s / totalDur) * w;
      ctx.beginPath();
      ctx.moveTo(x, 13);
      ctx.lineTo(x, 20);
      ctx.stroke();
      if (x > 22 && x < w - 22) {
        ctx.fillText(formatClockTime(s), x, 11);
      }
    }

    // Track 1: Recorded Slides Sequence (y: 24..64)
    const trk1Y = 24;
    const trk1H = 38;
    if (!cov.orderedSegments.length) {
      ctx.fillStyle = "rgba(255,255,255,0.04)";
      ctx.fillRect(4, trk1Y, w - 8, trk1H);
      ctx.fillStyle = "#64748b";
      ctx.font = "12px Vazirmatn, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText("توالی اسلایدهای ضبط‌شده پس از ضبط هر اسلاید اینجا در تایم‌لاین سراسری نمایش داده می‌شود", w / 2, trk1Y + 23);
    } else {
      cov.orderedSegments.forEach((seg, idx) => {
        const x1 = (seg.startSec / totalDur) * w;
        const x2 = (seg.endSec / totalDur) * w;
        const sw = Math.max(4, x2 - x1 - 2);
        const isCurrent = seg.slideIndex === st.selectedSlideIdx;
        ctx.fillStyle = isCurrent ? "rgba(56, 189, 248, 0.28)" : (idx % 2 === 0 ? "rgba(30, 41, 59, 0.85)" : "rgba(51, 65, 85, 0.75)");
        ctx.strokeStyle = isCurrent ? "#38bdf8" : "rgba(255,255,255,0.18)";
        ctx.lineWidth = isCurrent ? 1.8 : 1;
        ctx.fillRect(x1 + 1, trk1Y, sw, trk1H);
        ctx.strokeRect(x1 + 1, trk1Y, sw, trk1H);

        if (sw > 44) {
          ctx.fillStyle = "#f8fafc";
          ctx.font = "bold 11px Vazirmatn, sans-serif";
          ctx.textAlign = "right";
          const lbl = slideLabel(slides[seg.slideIndex], seg.slideIndex);
          const clipped = lbl.length > 18 ? `${lbl.slice(0, 18)}…` : lbl;
          ctx.fillText(clipped, x1 + sw - 5, trk1Y + 15);
          ctx.fillStyle = "#94a3b8";
          ctx.font = "10px monospace";
          ctx.textAlign = "left";
          ctx.fillText(`${seg.durationSec.toFixed(1)}s`, x1 + 6, trk1Y + 31);
        }
      });
    }

    // Track 2: Global BGM Clip with Fade-In / Fade-Out Envelope & Drag Handles (y: 68..112)
    const trk2Y = 68;
    const trk2H = 42;
    ctx.fillStyle = "rgba(15, 23, 42, 0.9)";
    ctx.fillRect(0, trk2Y, w, trk2H);

    const hasBgm = Boolean(dom.globalBgm && dom.globalBgm.value);
    const bx1 = (startSec / totalDur) * w;
    const bx2 = (endSec / totalDur) * w;
    const bw = Math.max(8, bx2 - bx1);
    const fadeInPx = Math.min(bw * 0.48, (fadeInSec / totalDur) * w);
    const fadeOutPx = Math.min(bw * 0.48, (fadeOutSec / totalDur) * w);
    const volRatio = Math.max(0.1, Math.min(1, st.bgmVolumePct / 80));

    ctx.fillStyle = hasBgm ? "rgba(245, 183, 0, 0.18)" : "rgba(148, 163, 184, 0.10)";
    ctx.strokeStyle = hasBgm ? "#f5b700" : "rgba(148, 163, 184, 0.35)";
    ctx.lineWidth = 1.6;
    ctx.fillRect(bx1, trk2Y + 2, bw, trk2H - 4);
    ctx.strokeRect(bx1, trk2Y + 2, bw, trk2H - 4);

    const baseLineY = trk2Y + trk2H - 3;
    const topLineY = baseLineY - (trk2H - 10) * volRatio;
    ctx.fillStyle = hasBgm ? "rgba(16, 185, 129, 0.26)" : "rgba(148, 163, 184, 0.12)";
    ctx.beginPath();
    ctx.moveTo(bx1, baseLineY);
    ctx.lineTo(bx1 + fadeInPx, topLineY);
    ctx.lineTo(bx2 - fadeOutPx, topLineY);
    ctx.lineTo(bx2, baseLineY);
    ctx.closePath();
    ctx.fill();

    ctx.strokeStyle = hasBgm ? "#10b981" : "#64748b";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(bx1, baseLineY);
    ctx.lineTo(bx1 + fadeInPx, topLineY);
    ctx.lineTo(bx2 - fadeOutPx, topLineY);
    ctx.lineTo(bx2, baseLineY);
    ctx.stroke();

    ctx.fillStyle = "#f5b700";
    ctx.fillRect(bx1, trk2Y + 2, 6, trk2H - 4);
    ctx.fillRect(Math.max(bx1 + 6, bx2 - 6), trk2Y + 2, 6, trk2H - 4);

    ctx.fillStyle = "#34d399";
    ctx.beginPath();
    ctx.arc(bx1 + fadeInPx, topLineY, 4.5, 0, Math.PI * 2);
    ctx.arc(bx2 - fadeOutPx, topLineY, 4.5, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = hasBgm ? "#fde68a" : "#94a3b8";
    ctx.font = "bold 11px Vazirmatn, sans-serif";
    ctx.textAlign = "center";
    const bgmName = hasBgm
      ? (dom.globalBgm.options[dom.globalBgm.selectedIndex]?.textContent || "موزیک پس‌زمینه")
      : "🎵 موزیک پس‌زمینه را انتخاب یا آپلود کنید (دستگیره‌های چپ/راست = تنظیم بازه از کجا تا کجا)";
    ctx.fillText(bgmName, bx1 + bw / 2, trk2Y + 25);

    if (st.bgmPreviewPlaying) {
      const px = (Math.max(0, Math.min(totalDur, st.bgmPreviewHeadSec)) / totalDur) * w;
      ctx.strokeStyle = "#38bdf8";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(px, 0);
      ctx.lineTo(px, h);
      ctx.stroke();
    }
  }

  function wireMasterTimelineInteraction() {
    const canvas = dom.masterTimelineCanvas;
    if (!canvas) return;

    const clientXToSec = (clientX) => {
      const rect = canvas.getBoundingClientRect();
      const ratio = Math.max(0, Math.min(1, (clientX - rect.left) / Math.max(1, rect.width)));
      const { totalDur } = getMasterEffectiveRange();
      return +(ratio * totalDur).toFixed(2);
    };

    canvas.addEventListener("pointerdown", (ev) => {
      const rect = canvas.getBoundingClientRect();
      const x = ((ev.clientX - rect.left) / Math.max(1, rect.width)) * canvas.width;
      const y = ((ev.clientY - rect.top) / Math.max(1, rect.height)) * canvas.height;
      const { cov, totalDur, startSec, endSec } = getMasterEffectiveRange();

      if (y >= 22 && y <= 64 && cov.orderedSegments.length) {
        const clickedSec = (x / canvas.width) * totalDur;
        const seg = cov.orderedSegments.find((s) => clickedSec >= s.startSec && clickedSec <= s.endSec + 0.05);
        if (seg) {
          if (ev.shiftKey) {
            st.bgmStartSec = seg.startSec;
            dom.bgmStartSec.value = String(st.bgmStartSec);
            drawMasterTimeline();
            setStatus(`🎵 شروع موزیک پس‌زمینه روی ابتدای اسلاید ${toFa(seg.slideIndex + 1)} (${formatClockTime(seg.startSec)}) تنظیم شد ✓`, "ok");
          } else {
            jumpToStudioSlide(seg.slideIndex);
          }
        }
        return;
      }

      const bx1 = (startSec / totalDur) * canvas.width;
      const bx2 = (endSec / totalDur) * canvas.width;
      if (Math.abs(x - bx1) <= 14) {
        st.masterDragKind = "start";
      } else if (Math.abs(x - bx2) <= 14) {
        st.masterDragKind = "end";
      } else if (x > bx1 + 14 && x < bx2 - 14) {
        st.masterDragKind = "move";
        st.masterDragOffsetSec = clientXToSec(ev.clientX) - startSec;
        st.masterDragSpanSec = endSec - startSec;
      } else {
        st.bgmStartSec = Math.min(endSec - 0.5, clientXToSec(ev.clientX));
        dom.bgmStartSec.value = String(st.bgmStartSec);
        drawMasterTimeline();
      }
      try { canvas.setPointerCapture(ev.pointerId); } catch {}
    });

    canvas.addEventListener("pointermove", (ev) => {
      if (!st.masterDragKind) return;
      const { totalDur, startSec, endSec } = getMasterEffectiveRange();
      const sec = clientXToSec(ev.clientX);
      if (st.masterDragKind === "start") {
        st.bgmStartSec = +Math.max(0, Math.min(endSec - 0.4, sec)).toFixed(1);
        dom.bgmStartSec.value = String(st.bgmStartSec);
      } else if (st.masterDragKind === "end") {
        st.bgmEndSec = +Math.max(startSec + 0.4, Math.min(totalDur, sec)).toFixed(1);
        dom.bgmEndSec.value = String(st.bgmEndSec);
      } else if (st.masterDragKind === "move") {
        const span = Math.max(0.5, st.masterDragSpanSec || (endSec - startSec));
        const nextStart = +Math.max(0, Math.min(totalDur - span, sec - (st.masterDragOffsetSec || 0))).toFixed(1);
        st.bgmStartSec = nextStart;
        st.bgmEndSec = +(nextStart + span).toFixed(1);
        dom.bgmStartSec.value = String(st.bgmStartSec);
        dom.bgmEndSec.value = String(st.bgmEndSec);
      }
      drawMasterTimeline();
    });

    const endDrag = () => { st.masterDragKind = null; };
    canvas.addEventListener("pointerup", endDrag);
    canvas.addEventListener("pointercancel", endDrag);
  }

  function resolveSelectedBgmMediaUrl() {
    const val = dom.globalBgm ? dom.globalBgm.value : "";
    if (!val) return null;
    if (val.startsWith("track:")) {
      const id = val.slice(6);
      const found = (st.builtinBgm || []).find((t) => t.id === id);
      return found?.mediaUrl || `/api/audio-lib/builtin/bgm/${encodeURIComponent(id)}.wav`;
    }
    if (val.startsWith("asset:")) {
      const id = val.slice(6);
      const found = (st.audioAssets || []).find((a) => a.id === id);
      return found?.mediaUrl || null;
    }
    return null;
  }

  function stopMasterBgmPreview() {
    st.bgmPreviewPlaying = false;
    if (st.bgmPreviewRaf) {
      cancelAnimationFrame(st.bgmPreviewRaf);
      st.bgmPreviewRaf = 0;
    }
    if (st.bgmPreviewAudio) {
      try { st.bgmPreviewAudio.pause(); } catch {}
      st.bgmPreviewAudio = null;
    }
    if (dom.btnPreviewMasterBgm) {
      dom.btnPreviewMasterBgm.textContent = "▶ پیش‌نمایش زنده موزیک و اسلایدها";
    }
    drawMasterTimeline();
  }

  async function startMasterBgmPreview() {
    stopMasterBgmPreview();
    stopLiveNleMixPlayback();
    const bgmUrl = resolveSelectedBgmMediaUrl();
    if (!bgmUrl) {
      setStatus("ابتدا یک موزیک پس‌زمینه از لیست انتخاب یا آپلود کنید.", "err");
      return;
    }
    const { totalDur, startSec, endSec, clipDur, fadeInSec, fadeOutSec } = getMasterEffectiveRange();
    const audio = new Audio(bgmUrl);
    audio.loop = true;
    st.bgmPreviewAudio = audio;
    st.bgmPreviewPlaying = true;
    st.bgmPreviewHeadSec = startSec;
    if (dom.btnPreviewMasterBgm) {
      dom.btnPreviewMasterBgm.textContent = "■ توقف پیش‌نمایش موزیک";
    }

    try {
      audio.currentTime = st.bgmOffsetSec || 0;
      audio.volume = 0.01;
      await audio.play();
    } catch (err) {
      stopMasterBgmPreview();
      setStatus(`خطا در پخش پیش‌نمایش موزیک: ${err.message}`, "err");
      return;
    }

    const startedAt = performance.now();
    const baseVol = Math.max(0.02, Math.min(1, st.bgmVolumePct / 100));
    const tick = (now) => {
      if (!st.bgmPreviewPlaying || !st.bgmPreviewAudio) return;
      const elapsed = (now - startedAt) / 1000;
      const curTimelineSec = startSec + elapsed;
      st.bgmPreviewHeadSec = curTimelineSec;
      if (curTimelineSec >= endSec || curTimelineSec >= totalDur) {
        stopMasterBgmPreview();
        return;
      }
      let env = 1.0;
      if (fadeInSec > 0.05 && elapsed < fadeInSec) {
        env = Math.max(0.02, elapsed / fadeInSec);
      }
      const rem = clipDur - elapsed;
      if (fadeOutSec > 0.05 && rem < fadeOutSec) {
        env = Math.min(env, Math.max(0.01, rem / fadeOutSec));
      }
      st.bgmPreviewAudio.volume = Math.max(0.01, Math.min(1, baseVol * env));
      drawMasterTimeline();
      st.bgmPreviewRaf = requestAnimationFrame(tick);
    };
    st.bgmPreviewRaf = requestAnimationFrame(tick);
    setStatus(`🎵 در حال پیش‌نمایش موزیک پس‌زمینه از ثانیه ${toFa(startSec)} تا ${toFa(endSec)} با ورود و خروج نرم...`, "ok");
  }

  async function handleCustomBgmUpload() {
    const file = dom.uploadBgmInput?.files?.[0];
    if (dom.uploadBgmInput) dom.uploadBgmInput.value = "";
    const proj = getProjectName();
    if (!file || !proj) return;
    const dot = file.name.lastIndexOf(".");
    const ext = dot >= 0 ? file.name.slice(dot).toLowerCase() : ".mp3";
    const stem = (dot >= 0 ? file.name.slice(0, dot) : file.name).slice(0, 48) || "موزیک سفارشی";
    const params = new URLSearchParams({
      ext,
      kind: "bgm",
      label: stem,
    });
    setStatus(`در حال آپلود موزیک پس‌زمینه «${stem}»...`, "info");
    try {
      const resp = await fetch(`/api/projects/${encodeURIComponent(proj)}/audio-lib/upload?${params.toString()}`, {
        method: "POST",
        body: file,
      });
      const json = await resp.json();
      if (!resp.ok || !json.ok) throw new Error(json.error || "خطا در آپلود موزیک");
      st.audioAssets = json.audioLibrary || [];
      populateGlobalBgmSelect();
      populateNleAudioSelects();
      if (json.asset && dom.globalBgm) {
        dom.globalBgm.value = `asset:${json.asset.id}`;
      }
      drawMasterTimeline();
      setStatus(`🎵 موزیک «${stem}» آپلود و روی تایم‌لاین سراسری پروژه قرار گرفت ✓`, "ok");
    } catch (err) {
      setStatus(err.message, "err");
    }
  }

  /* ---------------------------------------------------------------- Smart Silence Removal & Telemetry Actions */
  async function runSmartAutoTrimSilence() {
    const proj = getProjectName();
    const take = getSelectedTake();
    if (!proj || !take || st.busySilenceCut) return;
    stopLiveNleMixPlayback();
    st.busySilenceCut = true;
    const preset = dom.silencePreset ? dom.silencePreset.value : "balanced";
    renderWorkspace();
    setStatus("⚡ در حال تحلیل ۲ مرحله‌ای صدا (LUFS تطبیقی + پاکت انرژی گفتار) و حذف هوشمند مکث‌ها بدون آسیب به کلمات...", "info");
    try {
      const resp = await fetch(
        `/api/projects/${encodeURIComponent(proj)}/recordings/${encodeURIComponent(take.id)}/auto-trim-silence`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            preset,
            adaptive: true,
            applyNow: true,
          }),
        },
      );
      const json = await resp.json();
      if (!resp.ok || !json.ok) throw new Error(json.error || "خطا در حذف هوشمند مکث‌ها");
      st.manifest = json.manifest;
      st.selectedTakeId = json.take.id;
      st.nleTimeline = null;
      st.cursorSec = 0;
      st.playheadSec = 0;
      if (dom.audioPlayer) delete dom.audioPlayer.dataset.takeId;
      if (dom.videoPlayer) delete dom.videoPlayer.dataset.takeId;
      onManifestUpdated(st.manifest);

      const cuts = Number(json.cutsCount || 0);
      const rem = Number(json.removedSec || 0).toFixed(1);
      const kept = Number(json.keptSec || 0).toFixed(1);
      const thresh = json.adaptiveNoiseDb != null ? `${json.adaptiveNoiseDb}dB` : "تطبیقی";

      if (json.overTrimProtected) {
        setStatus(
          `🛡️ محافظ هوشمند ضدحذف فعال شد: کل برداشت گفتار پیوسته تشخیص داده شد و هیچ بخشی از صدای شما حذف نشد (آستانه ${thresh}) ✓`,
          "ok",
        );
      } else if (cuts > 0) {
        setStatus(
          `✂ ${toFa(cuts)} مکث (${toFa(rem)} ثانیه سکوت) با آستانه تطبیقی ${thresh} به‌صورت هوشمند حذف شد و صدای پیوسته (${toFa(kept)} ثانیه) آمادهٔ پخش است ✓`,
          "ok",
        );
      } else {
        setStatus(`مکث طولانی در این برداشت پیدا نشد (آستانه تطبیقی ${thresh}) ✓`, "ok");
      }
    } catch (err) {
      setStatus(err.message, "err");
    } finally {
      st.busySilenceCut = false;
      renderAll();
    }
  }

  async function runTakeTelemetry() {
    const proj = getProjectName();
    const take = getSelectedTake();
    if (!proj || !take || st.busyTelemetry) return;
    st.busyTelemetry = true;
    renderWorkspace();
    setStatus("📊 در حال اندازه‌گیری استاندارد بلندی صدا (LUFS)، پیک دیجیتال و نویز محیط با FFmpeg...", "info");
    try {
      const resp = await fetch(
        `/api/projects/${encodeURIComponent(proj)}/recordings/${encodeURIComponent(take.id)}/telemetry`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({}),
        },
      );
      const json = await resp.json();
      if (!resp.ok || !json.ok) throw new Error(json.error || "خطا در آنالیز صدا");
      const tm = json.telemetry || {};
      if (tm.recommendedPreset && dom.voicePreset) {
        dom.voicePreset.value = tm.recommendedPreset;
      }
      setStatus(
        `📊 بلندی: ${tm.integratedLufs} LUFS · پیک: ${tm.peakDb} dB · نویز کف: ${tm.noiseFloorDb} dB — ${tm.qualitySummary || "آنالیز کامل شد"} ✓`,
        "ok",
      );
    } catch (err) {
      setStatus(err.message, "err");
    } finally {
      st.busyTelemetry = false;
      renderWorkspace();
    }
  }

  async function revertTakeToRaw() {
    const take = getSelectedTake();
    if (!take) return;
    stopLiveNleMixPlayback();
    st.nleTimeline = null;
    if (dom.audioPlayer) delete dom.audioPlayer.dataset.takeId;
    if (dom.videoPlayer) delete dom.videoPlayer.dataset.takeId;
    await patchTake(take.id, { revertRaw: true });
    setStatus("↩ برداشت به فایل ضبط خام اولیه بازگردانده شد ✓", "ok");
  }

  function renderSlidesRail() {
    const slides = getSlides();
    const cov = computeSlideCoverage(st.manifest, slides);
    dom.coveragePill.textContent = `${toFa(cov.coveredSlides)} از ${toFa(cov.totalSlides)} اسلاید ضبط شده`;
    dom.durationPill.textContent = formatClockTime(cov.totalEffectiveSec);
    dom.slidesRail.innerHTML = "";

    const total = Math.max(slides.length, cov.totalSlides);
    for (let i = 0; i < total; i += 1) {
      const sl = slides[i];
      const slideTakes = getTakesForSlide(i);
      const activeTake = cov.activeBySlide[i];
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "rec-slide-btn" + (i === st.selectedSlideIdx ? " active" : "");
      btn.innerHTML = `
        <div class="rec-slide-btn-top">
          <span>${slideLabel(sl, i)}</span>
          <span class="rec-dot ${activeTake ? "has" : ""}"></span>
        </div>
        <div class="rec-slide-btn-sub">
          <span>${slideTakes.length ? `${toFa(slideTakes.length)} برداشت` : "بدون ضبط"}</span>
          <span class="mono-num" dir="ltr">${activeTake ? formatClockTime(activeTake.effectiveSec ?? activeTake.durationSec) : "—"}</span>
        </div>
      `;
      btn.addEventListener("click", () => jumpToStudioSlide(i));
      dom.slidesRail.appendChild(btn);
    }
  }

  function renderWorkspace() {
    const slides = getSlides();
    const slide = slides[st.selectedSlideIdx] || null;
    dom.slideHeading.textContent = `ضبط و تدوین اسلاید ${toFa(st.selectedSlideIdx + 1)}`;
    const sayText = extractFullSlidePrompterScript(slide);
    const isLtrCue = Boolean(sayText) && /[A-Za-z]/.test(sayText) && !/[\u0600-\u06FF]/.test(sayText);
    dom.slideScriptCue.dir = isLtrCue ? "ltr" : "rtl";
    dom.slideScriptCue.textContent = sayText
      ? (isLtrCue ? `📜 ${sayText} (Click or press P for Full Teleprompter)` : `📜 ${sayText} (کلیک یا کلید P = باز کردن تله‌پرامپتر بزرگ)`)
      : "（متن گفتار (say) برای این اسلاید نوشته نشده — کلیک کنید تا تله‌پرامپتر بزرگ و ویرایشگر متن باز شود）";

    renderPrompterPanel();

    const take = getSelectedTake();
    ensureTakeNleTimeline(take);
    const slideTakes = getTakesForSlide(st.selectedSlideIdx);
    const activeId = st.manifest.activeTakeBySlide?.[String(st.selectedSlideIdx)];
    const busyRec = st.isRecording || st.isCountingDown;

    dom.btnPlayTake.disabled = !take;
    if (dom.btnPlayNleMix) dom.btnPlayNleMix.disabled = !take || busyRec;
    if (dom.btnSplitPlayhead) dom.btnSplitPlayhead.disabled = !take || busyRec;
    if (dom.btnSetIn) dom.btnSetIn.disabled = !take || busyRec;
    if (dom.btnSetOut) dom.btnSetOut.disabled = !take || busyRec;
    if (dom.btnCutRange) dom.btnCutRange.disabled = !take || busyRec;
    if (dom.btnDeleteClip) dom.btnDeleteClip.disabled = !take || busyRec;
    if (dom.btnUndoNle) dom.btnUndoNle.disabled = !take || st.nleUndoStack.length === 0 || busyRec;
    if (dom.btnAddNleBgm) dom.btnAddNleBgm.disabled = !take || busyRec;
    if (dom.btnAddNleSfx) dom.btnAddNleSfx.disabled = !take || busyRec;
    if (dom.btnBakeSlideMix) {
      dom.btnBakeSlideMix.disabled = !take || busyRec || st.busyBakeMix;
      dom.btnBakeSlideMix.textContent = st.busyBakeMix
        ? "⏳ در حال پخت میکس سه‌لایه با FFmpeg..."
        : "🎬 اعمال و پخت میکس سه‌لایه این اسلاید (FFmpeg)";
    }

    dom.btnPunchIn.disabled = !take || busyRec;
    if (dom.btnAutoTrimSilence) {
      dom.btnAutoTrimSilence.disabled = !take || busyRec || st.busySilenceCut;
      dom.btnAutoTrimSilence.textContent = st.busySilenceCut
        ? "⏳ در حال حذف هوشمند مکث‌ها..."
        : "✂ حذف هوشمند مکث‌ها [A]";
    }
    if (dom.btnAnalyzeTelemetry) {
      dom.btnAnalyzeTelemetry.disabled = !take || busyRec || st.busyTelemetry;
      dom.btnAnalyzeTelemetry.textContent = st.busyTelemetry
        ? "⏳ در حال آنالیز..."
        : "📊 آنالیز کیفیت صدا (LUFS)";
    }
    if (dom.btnRevertRaw) {
      const canRevert = Boolean(take && take.hasMix && take.rawFilename && take.filename !== take.rawFilename);
      dom.btnRevertRaw.classList.toggle("hidden", !canRevert);
      dom.btnRevertRaw.disabled = busyRec;
    }

    if (take) {
      const totalDur = getNleTotalDuration(take);
      dom.mediaPlayerWrap.classList.remove("hidden");
      if (take.hasVideo) {
        dom.videoPlayer.classList.remove("hidden");
        dom.audioPlayer.classList.add("hidden");
        if (dom.videoPlayer.dataset.takeId !== take.id || dom.videoPlayer.dataset.mediaUrl !== take.mediaUrl) {
          dom.videoPlayer.dataset.takeId = take.id;
          dom.videoPlayer.dataset.mediaUrl = take.mediaUrl;
          dom.videoPlayer.src = take.mediaUrl;
        }
      } else {
        dom.audioPlayer.classList.remove("hidden");
        dom.videoPlayer.classList.add("hidden");
        if (dom.audioPlayer.dataset.takeId !== take.id || dom.audioPlayer.dataset.mediaUrl !== take.mediaUrl) {
          dom.audioPlayer.dataset.takeId = take.id;
          dom.audioPlayer.dataset.mediaUrl = take.mediaUrl;
          dom.audioPlayer.src = take.mediaUrl;
        }
      }
      dom.punchStartInp.max = String(Math.max(0.1, totalDur - 0.05).toFixed(2));
      dom.punchEndInp.max = String(totalDur.toFixed(2));
      dom.punchStartInp.value = String(st.cursorSec);
      dom.punchEndInp.value = String(Math.min(totalDur, Math.max(st.cursorSec + 0.2, st.rangeEndSec)));
      if (dom.nleStatusBadge && st.nleTimeline) {
        const vCount = (st.nleTimeline.voiceClips || []).length;
        const bCount = (st.nleTimeline.bgmClips || []).length;
        const sCount = (st.nleTimeline.sfxClips || []).length;
        dom.nleStatusBadge.textContent = `V1: ${toFa(vCount)} قطعه · A2: ${toFa(bCount)} موزیک · A3: ${toFa(sCount)} افکت`;
      }
      syncClipInspectorUi();
    } else {
      dom.mediaPlayerWrap.classList.add("hidden");
    }

    updateSpeedButtonsUi();
    updateLoopButtonUi();
    updateBusMuteButtonsUi();
    if (dom.btnRetake) dom.btnRetake.disabled = !st.isRecording;
    const withVideo = dom.captureMode?.value === "video";
    if (dom.camControls) dom.camControls.classList.toggle("hidden", !withVideo);
    if (dom.camWrap) dom.camWrap.classList.toggle("hidden", !withVideo && !st.isRecording);

    // Markers chips
    dom.markersRow.innerHTML = "";
    const markers = take && Array.isArray(take.markers) ? take.markers : [];
    if (markers.length) {
      const lbl = document.createElement("span");
      lbl.style.cssText = "font-size:11.5px;color:#94a3b8;";
      lbl.textContent = "نقاط علامت‌گذاری‌شده (کلیک = پرش مکان‌نما به نقطه اصلاح/درج):";
      dom.markersRow.appendChild(lbl);
      markers.forEach((mk) => {
        const chip = document.createElement("button");
        chip.type = "button";
        chip.className = "rec-marker-chip mono-num";
        chip.textContent = `🚩 ${formatClockTime(mk.t)} · ${mk.label || "خطا"}`;
        chip.addEventListener("click", () => {
          setCursor(Math.max(0, Number(mk.t) - 0.1));
          const p = getActivePlayer(take);
          if (p) try { p.currentTime = st.cursorSec; } catch {}
        });
        dom.markersRow.appendChild(chip);
      });
    }

    // Takes list
    dom.takesList.innerHTML = "";
    if (!slideTakes.length) {
      dom.takesList.innerHTML = `<div style="font-size:12px;color:#64748b;padding:4px 0;">هنوز برداشتی برای این اسلاید ذخیره نشده است.</div>`;
    } else {
      slideTakes.slice().reverse().forEach((t) => {
        const isActive = t.id === activeId;
        const isSelected = take && t.id === take.id;
        const row = document.createElement("div");
        row.className = "rec-take-row" + (isActive ? " active" : "");

        const info = document.createElement("div");
        info.style.cssText = "display:flex;align-items:center;gap:8px;flex-wrap:wrap;font-size:12px;";
        const patchLabel = t.patchInfo?.punchMode === "insert_at_playhead"
          ? "درج صدای جدید در مکان‌نما ✓"
          : "اصلاح‌شده Punch-In ✓";
        info.innerHTML = `
          <strong>برداشت ${toFa(t.takeNumber || 1)}</strong>
          <span class="mono-num" dir="ltr">${formatClockTime(t.effectiveSec ?? t.durationSec)}</span>
          <span style="color:#94a3b8;">${t.hasVideo ? "📹 ویدیو" : "🎙️ صدا"}</span>
          ${t.hasMix ? '<span class="rec-pill cyan">میکس سه‌لایه / کات مکث ✓</span>' : ""}
          ${t.patchedFromTakeId ? `<span class="rec-pill">${patchLabel}</span>` : ""}
          ${isActive ? '<span class="rec-pill ok">فعال در مونتاژ</span>' : ""}
        `;

        const actions = document.createElement("div");
        actions.className = "rec-toolbar";

        const selBtn = document.createElement("button");
        selBtn.type = "button";
        selBtn.className = "rec-btn";
        selBtn.textContent = isSelected ? "در حال ویرایش" : "انتخاب";
        selBtn.disabled = Boolean(isSelected);
        selBtn.addEventListener("click", () => {
          stopLiveNleMixPlayback();
          st.selectedTakeId = t.id;
          st.nleTimeline = null;
          st.cursorSec = 0;
          st.playheadSec = 0;
          renderWorkspace();
        });

        const actBtn = document.createElement("button");
        actBtn.type = "button";
        actBtn.className = "rec-btn " + (isActive ? "rec-btn-good" : "");
        actBtn.textContent = isActive ? "✓ فعال" : "انتخاب برای مونتاژ";
        actBtn.disabled = isActive;
        actBtn.addEventListener("click", () => void patchTake(t.id, { setActive: true }));

        const tIn = document.createElement("input");
        tIn.type = "number";
        tIn.dir = "ltr";
        tIn.step = "0.1";
        tIn.min = "0";
        tIn.max = String(t.durationSec || 1);
        tIn.value = String(t.trimIn ?? 0);
        tIn.className = "rec-input";
        tIn.style.width = "62px";
        tIn.title = "برش شروع (In)";

        const tOut = document.createElement("input");
        tOut.type = "number";
        tOut.dir = "ltr";
        tOut.step = "0.1";
        tOut.min = "0.1";
        tOut.max = String(t.durationSec || 1);
        tOut.value = String(t.trimOut ?? t.durationSec ?? 0);
        tOut.className = "rec-input";
        tOut.style.width = "62px";
        tOut.title = "برش پایان (Out)";

        const trimBtn = document.createElement("button");
        trimBtn.type = "button";
        trimBtn.className = "rec-btn";
        trimBtn.textContent = "✂ برش";
        trimBtn.addEventListener("click", () => void patchTake(t.id, {
          trimIn: Number(tIn.value) || 0,
          trimOut: Number(tOut.value) || t.durationSec,
        }));

        const delBtn = document.createElement("button");
        delBtn.type = "button";
        delBtn.className = "rec-btn";
        delBtn.textContent = "🗑";
        delBtn.title = "حذف برداشت";
        delBtn.addEventListener("click", () => void deleteTake(t.id));

        actions.append(selBtn, actBtn, tIn, tOut, trimBtn, delBtn);
        row.append(info, actions);
        dom.takesList.appendChild(row);
      });
    }

    // Stitch summary, SRT link, Thumbnail preview & Exports list
    const proj = getProjectName();
    if (dom.btnDownloadSrt) {
      dom.btnDownloadSrt.href = proj
        ? `/api/projects/${encodeURIComponent(proj)}/captions.srt?download=1`
        : "#";
    }
    if (dom.btnGenThumb) {
      dom.btnGenThumb.disabled = slides.length === 0 || st.busyThumb;
      dom.btnGenThumb.textContent = st.busyThumb ? "⏳ در حال ساخت تامبنیل..." : "🖼️ ساخت تامبنیل یوتیوب";
    }
    if (dom.thumbPreviewWrap) {
      dom.thumbPreviewWrap.innerHTML = "";
      if (st.lastThumb && st.lastThumb.url) {
        dom.thumbPreviewWrap.classList.remove("hidden");
        const img = document.createElement("img");
        img.src = st.lastThumb.url;
        img.alt = "تامبنیل ساخته‌شده اسلاید";
        const meta = document.createElement("div");
        meta.style.cssText = "display:flex;flex-direction:column;gap:6px;font-size:12px;";
        const titleEl = document.createElement("strong");
        titleEl.textContent = `🖼️ تامبنیل آماده یوتیوب (1280×720) — اسلاید ${toFa((st.lastThumb.slideIndex || 0) + 1)}`;
        const dl = document.createElement("a");
        dl.className = "rec-btn rec-btn-amber";
        dl.href = `${st.lastThumb.url}?download=1`;
        dl.download = st.lastThumb.filename || "thumbnail.png";
        dl.textContent = "⬇ دانلود تصویر تامبنیل (PNG)";
        meta.append(titleEl, dl);
        dom.thumbPreviewWrap.append(img, meta);
      } else {
        dom.thumbPreviewWrap.classList.add("hidden");
      }
    }

    const cov = computeSlideCoverage(st.manifest, slides);
    dom.stitchSummary.textContent = `${toFa(cov.coveredSlides)} بخش فعال · مجموع ${formatClockTime(cov.totalEffectiveSec)}`;
    dom.btnStitchExport.disabled = cov.coveredSlides === 0 || st.busyExport;
    dom.btnStitchExport.textContent = st.busyExport ? "⏳ در حال رندر اسلایدها و مونتاژ..." : "🎬 مونتاژ و ساخت فایل نهایی";

    drawMasterTimeline();

    dom.exportsList.innerHTML = "";
    const exList = Array.isArray(st.manifest.exports) ? st.manifest.exports : [];
    const latestExport = exList[0];
    if (latestExport && latestExport.url) {
      const card = document.createElement("div");
      card.className = "rec-preview-card";
      const head = document.createElement("div");
      head.style.cssText = "display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;font-size:12px;";
      const hTitle = document.createElement("strong");
      hTitle.style.color = "#6ee7b7";
      hTitle.textContent = `✅ آخرین خروجی آماده (${String(latestExport.format || "mp4").toUpperCase()} · ${latestExport.resolution || ""})`;
      head.appendChild(hTitle);
      card.appendChild(head);

      if (latestExport.format === "wav") {
        const audio = document.createElement("audio");
        audio.controls = true;
        audio.src = latestExport.url;
        audio.style.width = "100%";
        card.appendChild(audio);
      } else {
        const video = document.createElement("video");
        video.controls = true;
        video.playsInline = true;
        video.src = latestExport.url;
        card.appendChild(video);
      }
      dom.exportsList.appendChild(card);
    }

    exList.slice(0, 6).forEach((ex) => {
      const row = document.createElement("div");
      row.className = "rec-take-row";
      const sizeMb = ex.sizeBytes ? `${(ex.sizeBytes / (1024 * 1024)).toFixed(2)} MB` : "";

      const info = document.createElement("div");
      info.style.cssText = "display:flex;align-items:center;gap:8px;font-size:12px;flex-wrap:wrap;";
      const fmtStrong = document.createElement("strong");
      fmtStrong.textContent = String(ex.format || "mp4").toUpperCase();
      const resSpan = document.createElement("span");
      resSpan.className = "mono-num";
      resSpan.dir = "ltr";
      resSpan.textContent = ex.resolution || "";
      const durSpan = document.createElement("span");
      durSpan.className = "mono-num";
      durSpan.dir = "ltr";
      durSpan.textContent = formatClockTime(ex.durationSec || 0);
      const szSpan = document.createElement("span");
      szSpan.className = "mono-num";
      szSpan.dir = "ltr";
      szSpan.style.color = "#94a3b8";
      szSpan.textContent = sizeMb;
      const segSpan = document.createElement("span");
      segSpan.style.color = "#94a3b8";
      segSpan.textContent = `(${toFa(ex.segmentCount || 1)} اسلاید${ex.renderMode === "animated" ? " · گرافیک متحرک" : ""}${ex.captionStyle && ex.captionStyle !== "none" ? " · زیرنویس" : ""})`;
      info.append(fmtStrong, resSpan, durSpan, szSpan, segSpan);

      const tools = document.createElement("div");
      tools.className = "rec-toolbar";
      const prevA = document.createElement("a");
      prevA.className = "rec-btn rec-btn-good";
      prevA.href = ex.url;
      prevA.target = "_blank";
      prevA.rel = "noopener";
      prevA.textContent = "▶ پخش کامل";
      tools.appendChild(prevA);

      if (ex.srtUrl) {
        const srtA = document.createElement("a");
        srtA.className = "rec-btn";
        srtA.href = `${ex.srtUrl}?download=1`;
        srtA.download = `${ex.id || "captions"}.srt`;
        srtA.textContent = "💬 .SRT";
        tools.appendChild(srtA);
      }

      const dlA = document.createElement("a");
      dlA.className = "rec-btn rec-btn-amber";
      dlA.href = `${ex.url}?download=1`;
      dlA.download = ex.filename || "export.mp4";
      dlA.textContent = "⬇ دانلود";
      tools.appendChild(dlA);

      row.append(info, tools);
      dom.exportsList.appendChild(row);
    });

    updateCursorUi();
    drawWaveform();
  }

  function renderAll() {
    if (!dom.slidesRail) return;
    renderSlidesRail();
    renderWorkspace();
  }

  async function patchTake(takeId, body) {
    const proj = getProjectName();
    if (!proj) return;
    try {
      const resp = await fetch(`/api/projects/${encodeURIComponent(proj)}/recordings/${encodeURIComponent(takeId)}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const json = await resp.json();
      if (!resp.ok || !json.ok) throw new Error(json.error || "خطا در ویرایش برداشت");
      st.manifest = json.manifest;
      onManifestUpdated(st.manifest);
      setStatus("تغییرات برداشت ذخیره شد ✓", "ok");
      renderAll();
    } catch (err) {
      setStatus(err.message, "err");
    }
  }

  async function deleteTake(takeId) {
    const proj = getProjectName();
    if (!proj) return;
    stopLiveNleMixPlayback();
    try {
      const resp = await fetch(`/api/projects/${encodeURIComponent(proj)}/recordings/${encodeURIComponent(takeId)}`, {
        method: "DELETE",
      });
      const json = await resp.json();
      if (!resp.ok || !json.ok) throw new Error(json.error || "خطا در حذف برداشت");
      st.manifest = json.manifest;
      if (st.selectedTakeId === takeId) {
        st.selectedTakeId = null;
        st.nleTimeline = null;
      }
      onManifestUpdated(st.manifest);
      setStatus("برداشت حذف شد", "info");
      renderAll();
    } catch (err) {
      setStatus(err.message, "err");
    }
  }

  async function handleExternalUpload() {
    const file = dom.uploadFile.files && dom.uploadFile.files[0];
    dom.uploadFile.value = "";
    const proj = getProjectName();
    if (!file || !proj) return;
    stopLiveNleMixPlayback();
    const dot = file.name.lastIndexOf(".");
    const ext = dot >= 0 ? file.name.slice(dot).toLowerCase() : ".webm";
    const slide = getSlides()[st.selectedSlideIdx];
    const params = new URLSearchParams({
      slideIndex: String(st.selectedSlideIdx),
      stepIndex: String(getActiveStepIndex() || 0),
      ext,
      source: "upload",
      slideTitle: slideLabel(slide, st.selectedSlideIdx),
    });
    setStatus("در حال آپلود و تحلیل موج صدا با FFmpeg...", "info");
    try {
      const resp = await fetch(`/api/projects/${encodeURIComponent(proj)}/recordings/upload?${params.toString()}`, {
        method: "POST",
        body: file,
      });
      const json = await resp.json();
      if (!resp.ok || !json.ok) throw new Error(json.error || "خطا در آپلود فایل");
      st.manifest = json.manifest;
      st.selectedTakeId = json.take.id;
      st.nleTimeline = null;
      onManifestUpdated(st.manifest);
      setStatus("فایل برداشت با موفقیت بارگذاری و آمادهٔ ویرایش در تایم‌لاین سه‌لایه شد ✓", "ok");
      renderAll();
    } catch (err) {
      setStatus(err.message, "err");
    }
  }

  function dropLiveMarker(label = "خطا") {
    if (!st.isRecording) return null;
    const t = +Math.max(0, (Date.now() - st.recStartedAt) / 1000).toFixed(2);
    const mk = { t, label };
    st.recMarkers.push(mk);
    setStatus(`🚩 علامت خطا در ثانیه ${formatClockTime(t)} ثبت شد`, "info");
    return mk;
  }

  function cleanupCaptureHandles() {
    stopPrompterScroll();
    st.currentRmsLevel = 0;
    if (st.vuRaf) { cancelAnimationFrame(st.vuRaf); st.vuRaf = 0; }
    if (st.recTimer) { clearInterval(st.recTimer); st.recTimer = 0; }
    if (st.mediaStream) {
      st.mediaStream.getTracks().forEach((tr) => { try { tr.stop(); } catch {} });
      st.mediaStream = null;
    }
    if (st.audioCtx) {
      try { void st.audioCtx.close(); } catch {}
      st.audioCtx = null;
    }
    if (dom.camLivePreview) {
      dom.camLivePreview.srcObject = null;
      dom.camLivePreview.classList.add("hidden");
    }
    if (dom.vuFill) dom.vuFill.style.width = "0%";
  }

  async function startLiveRecording(punchTargetTakeId = null) {
    if (st.isRecording || st.isCountingDown) return;
    stopMasterBgmPreview();
    stopLiveNleMixPlayback();
    if (typeof navigator === "undefined" || !navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setStatus("مرورگر این محیط دسترسی به میکروفون/دوربین ندارد؛ از «آپلود فایل» استفاده کنید.", "err");
      return;
    }
    if (typeof MediaRecorder === "undefined") {
      setStatus("MediaRecorder در این مرورگر پشتیبانی نمی‌شود.", "err");
      return;
    }

    const withVideo = dom.captureMode.value === "video";
    const countdown = Math.max(0, Number(dom.countdownSel.value) || 0);
    st.punchTargetTakeId = punchTargetTakeId;
    st.recMarkers = [];
    st.chunks = [];

    try {
      const audioConstraints = {
        echoCancellation: true,
        noiseSuppression: true,
        autoGainControl: true,
        ...(st.selectedAudioDeviceId ? { deviceId: { exact: st.selectedAudioDeviceId } } : {}),
      };
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: audioConstraints,
        video: withVideo ? { width: { ideal: 1280 }, height: { ideal: 720 } } : false,
      });
      st.mediaStream = stream;

      if (withVideo && dom.camLivePreview) {
        dom.camLivePreview.srcObject = stream;
        dom.camLivePreview.classList.remove("hidden");
        if (dom.camWrap) dom.camWrap.classList.remove("hidden");
        if (dom.camControls) dom.camControls.classList.remove("hidden");
        dom.camLivePreview.classList.toggle("mirrored", Boolean(st.camMirror));
      }

      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (AudioCtx) {
        st.audioCtx = new AudioCtx();
        const src = st.audioCtx.createMediaStreamSource(stream);
        st.analyser = st.audioCtx.createAnalyser();
        st.analyser.fftSize = 256;
        src.connect(st.analyser);
        const buf = new Uint8Array(st.analyser.frequencyBinCount);
        const tickVu = () => {
          if (!st.analyser) return;
          st.analyser.getByteTimeDomainData(buf);
          let sum = 0;
          for (let i = 0; i < buf.length; i += 1) {
            const v = (buf[i] - 128) / 128;
            sum += v * v;
          }
          const rms = Math.sqrt(sum / buf.length);
          st.currentRmsLevel = rms;
          const peak = computeVuPeakLevel(rms, st.vuPeakDbfs);
          st.vuPeakDbfs = peak.dbfs;
          const pct = Math.min(100, Math.round(rms * 320));
          if (dom.vuFill) dom.vuFill.style.width = `${pct}%`;
          if (dom.vuDbText) dom.vuDbText.textContent = `${peak.dbfs.toFixed(0)} dB`;
          st.vuRaf = requestAnimationFrame(tickVu);
        };
        st.vuRaf = requestAnimationFrame(tickVu);
      }

      if (countdown > 0) {
        st.isCountingDown = true;
        if (dom.countdownOverlay) {
          dom.countdownOverlay.classList.remove("hidden");
          if (dom.countdownCircle) {
            dom.countdownCircle.classList.remove("ready");
            dom.countdownCircle.textContent = toFa(countdown);
          }
          if (dom.countdownTitle) {
            dom.countdownTitle.textContent = punchTargetTakeId
              ? "آماده‌سازی برای درج صدا در مکان‌نما..."
              : "آماده‌سازی برای ضبط استودیو...";
          }
        }
        for (let c = countdown; c >= 1; c -= 1) {
          if (!st.isCountingDown) {
            if (dom.countdownOverlay) dom.countdownOverlay.classList.add("hidden");
            cleanupCaptureHandles();
            return;
          }
          if (dom.countdownCircle) {
            dom.countdownCircle.textContent = toFa(c);
          }
          playCountdownTone(c > 1 ? 440 : 880, c > 1 ? 95 : 180);
          setStatus(punchTargetTakeId
            ? `شروع ضبط و درج صدای جدید در مکان‌نما (${formatClockTime(st.cursorSec)}) تا ${toFa(c)} ثانیه دیگر...`
            : `شروع ضبط اسلاید تا ${toFa(c)} ثانیه دیگر...`, "info");
          await new Promise((r) => setTimeout(r, 1000));
        }
        if (!st.isCountingDown) {
          if (dom.countdownOverlay) dom.countdownOverlay.classList.add("hidden");
          cleanupCaptureHandles();
          return;
        }
        if (dom.countdownCircle) {
          dom.countdownCircle.classList.add("ready");
          dom.countdownCircle.textContent = "حرکت!";
        }
        playCountdownTone(880, 220);
        await new Promise((r) => setTimeout(r, 260));
        if (dom.countdownOverlay) dom.countdownOverlay.classList.add("hidden");
        st.isCountingDown = false;
      }

      const mime = pickSupportedRecorderMime(withVideo);
      const mr = mime ? new MediaRecorder(stream, { mimeType: mime }) : new MediaRecorder(stream);
      st.mediaRecorder = mr;
      mr.ondataavailable = (ev) => {
        if (ev.data && ev.data.size > 0) st.chunks.push(ev.data);
      };
      mr.onstop = () => {
        if (dom.onAirBadge) dom.onAirBadge.classList.add("hidden");
        if (dom.recStatsBadge) dom.recStatsBadge.classList.add("hidden");
        if (dom.btnRetake) dom.btnRetake.disabled = true;
        if (st.discardTakeOnStop) {
          st.discardTakeOnStop = false;
          cleanupCaptureHandles();
          setStatus("برداشت لغو شد و کنار گذاشته شد.", "info");
          return;
        }
        const elapsed = Math.max(0.2, (Date.now() - st.recStartedAt) / 1000);
        const blob = new Blob(st.chunks, { type: mime || (withVideo ? "video/webm" : "audio/webm") });
        cleanupCaptureHandles();
        void uploadRecordedBlob(blob, elapsed, withVideo);
      };

      st.recStartedAt = Date.now();
      st.isRecording = true;
      if (dom.onAirBadge) dom.onAirBadge.classList.remove("hidden");
      if (dom.btnRetake) dom.btnRetake.disabled = false;
      dom.btnStartStop.textContent = "■ توقف و ذخیره ضبط [R]";
      dom.btnStartStop.classList.add("pulsing");
      dom.btnFlagMistake.disabled = false;
      if (dom.btnPunchIn) {
        dom.btnPunchIn.disabled = false;
        dom.btnPunchIn.textContent = punchTargetTakeId
          ? "■ پایان ضبط و درج فوری در تایم‌لاین [I]"
          : "● ضبط و درج فوری صدا در مکان‌نما [I]";
      }
      if (st.bigPrompterActive) {
        if (dom.prompterViewport && !punchTargetTakeId) dom.prompterViewport.scrollTop = 0;
        startPrompterScroll();
      }
      renderPrompterPanel();

      const modeLabel = st.punchMode === "insert_at_playhead"
        ? `در حال ضبط صدای جدید برای درج در مکان‌نما (${formatClockTime(st.cursorSec)}) بدون حذف ادامه صحبت`
        : st.punchMode === "replace_range"
          ? `در حال ضبط برای جایگزینی بازه [${formatClockTime(st.cursorSec)}..${formatClockTime(st.rangeEndSec)}]`
          : `در حال ضبط اصلاحی از ثانیه ${formatClockTime(st.cursorSec)} تا انتها`;

      setStatus(punchTargetTakeId
        ? `🎙️ ${modeLabel}... پس از پایان صحبت کلید I یا دکمه توقف را بزنید`
        : "● در حال ضبط زنده... تله‌پرامپتر را بخوانید؛ اگر اشتباه گفتید کلید M یا «🚩 علامت خطا» را بزنید", "ok");

      st.recTimer = setInterval(() => {
        const s = (Date.now() - st.recStartedAt) / 1000;
        dom.liveTimer.textContent = formatClockTime(s);
        const currentSlide = getSlides()[st.selectedSlideIdx];
        const scriptText = extractFullSlidePrompterScript(currentSlide);
        const stats = computeLivePrompterStats(scriptText, s);
        if (dom.recStatsBadge) {
          dom.recStatsBadge.classList.remove("hidden");
          dom.recStatsBadge.textContent = `${toFa(stats.words)} کلمه · ${toFa(stats.pacingWpm)} کلمه/دقیقه (${stats.pacingLabel})`;
        }
      }, 150);

      mr.start(250);
    } catch (err) {
      st.isCountingDown = false;
      st.isRecording = false;
      if (dom.countdownOverlay) dom.countdownOverlay.classList.add("hidden");
      if (dom.onAirBadge) dom.onAirBadge.classList.add("hidden");
      if (dom.recStatsBadge) dom.recStatsBadge.classList.add("hidden");
      if (dom.btnRetake) dom.btnRetake.disabled = true;
      cleanupCaptureHandles();
      renderPrompterPanel();
      setStatus(`خطا در دسترسی به میکروفن/دوربین: ${err.message}`, "err");
    }
  }

  function stopLiveRecording() {
    st.isCountingDown = false;
    stopPrompterScroll();
    if (dom.countdownOverlay) dom.countdownOverlay.classList.add("hidden");
    if (dom.onAirBadge) dom.onAirBadge.classList.add("hidden");
    if (dom.recStatsBadge) dom.recStatsBadge.classList.add("hidden");
    if (dom.btnRetake) dom.btnRetake.disabled = true;
    if (!st.isRecording || !st.mediaRecorder) return;
    st.isRecording = false;
    dom.btnStartStop.textContent = "● شروع ضبط این اسلاید [R]";
    dom.btnStartStop.classList.remove("pulsing");
    dom.btnFlagMistake.disabled = true;
    if (dom.btnPunchIn) {
      dom.btnPunchIn.textContent = "● ضبط و درج فوری صدا در مکان‌نما [I]";
    }
    renderPrompterPanel();
    try {
      if (st.mediaRecorder.state !== "inactive") st.mediaRecorder.stop();
    } catch {
      cleanupCaptureHandles();
    }
  }

  async function uploadRecordedBlob(blob, durationHintSec, withVideo) {
    const proj = getProjectName();
    if (!proj || !blob || blob.size === 0) return;
    const isPatch = Boolean(st.punchTargetTakeId);
    const slide = getSlides()[st.selectedSlideIdx];
    const params = new URLSearchParams({
      slideIndex: String(st.selectedSlideIdx),
      stepIndex: String(getActiveStepIndex() || 0),
      ext: ".webm",
      source: withVideo ? "cam+mic" : "mic",
      slideTitle: slideLabel(slide, st.selectedSlideIdx),
      durationHintSec: String(durationHintSec.toFixed(2)),
      kind: isPatch ? "patch" : "take",
      markers: JSON.stringify(st.recMarkers || []),
    });
    const headers = {};
    if (isPatch) {
      params.set("targetTakeId", st.punchTargetTakeId);
      params.set("punchStartSec", String(st.cursorSec));
      params.set("punchMode", st.punchMode);
      params.set("matchVoiceLevel", String(st.punchMatchVoice !== false));
      if (st.punchMode === "replace_range") {
        params.set("punchEndSec", String(st.rangeEndSec));
      }
      if (st.nleTimeline) {
        const cleanTl = JSON.parse(JSON.stringify(st.nleTimeline));
        delete cleanTl._takeId;
        const b64 = encodeTimelineBase64(cleanTl);
        if (b64) headers["x-timeline-json"] = b64;
      }
    }

    setStatus(isPatch
      ? "🎚 در حال تطبیق خودکار تراز صدا، کراس‌فید نرم و درج صدای جدید در تایم‌لاین با FFmpeg..."
      : "در حال ذخیره ضبط و ساخت تایم‌لاین سه‌لایه با FFmpeg...", "info");

    try {
      const resp = await fetch(`/api/projects/${encodeURIComponent(proj)}/recordings/upload?${params.toString()}`, {
        method: "POST",
        headers,
        body: blob,
      });
      const json = await resp.json();
      if (!resp.ok || !json.ok) throw new Error(json.error || "خطا در ذخیره ضبط");
      st.manifest = json.manifest;
      st.selectedTakeId = json.take.id;
      st.nleTimeline = null;
      st.punchTargetTakeId = null;
      st.recMarkers = [];
      onManifestUpdated(st.manifest);
      setStatus(isPatch
        ? "✅ صدای جدید با تطبیق خودکار سطح صدا و کراس‌فید نرم دقیقاً در مکان‌نما درج و یکپارچه شد ✓"
        : "ضبط با موفقیت ذخیره و وارد تایم‌لاین سه‌لایه شد ✓ (با کلید A مکث‌ها را حذف کنید یا با کلید I بخش جدیدی درج نمایید)", "ok");
      renderAll();
    } catch (err) {
      setStatus(err.message, "err");
    }
  }

  async function loadChaptersAndIntel() {
    const proj = getProjectName();
    if (!proj) return;
    try {
      setStatus("📑 در حال محاسبه امتیاز نگهداشت مخاطب و فصل‌بندی زمانی یوتیوب...", "info");
      const resp = await fetch(`/api/projects/${encodeURIComponent(proj)}/intelligence`);
      const json = await resp.json();
      if (!resp.ok || !json.ok) throw new Error(json.error || "خطا در تحلیل هوشمند پروژه");
      const intel = json.report || json.intelligence || {};
      const ch = json.youtube || json.chapters || {};
      if (dom.chaptersWrap) dom.chaptersWrap.classList.remove("hidden");
      if (dom.chaptersTitle) {
        dom.chaptersTitle.textContent = `📑 فصل‌بندی هوشمند یوتیوب · امتیاز نگهداشت: ${toFa(intel.overallScore || 0)}/۱۰۰ · سرعت گفتار: ${toFa(intel.avgWpm || 135)} کلمه/دقیقه`;
      }
      if (dom.chaptersText) {
        dom.chaptersText.value = ch.chaptersText || ch.descriptionBlock || "";
      }
      setStatus(`📊 امتیاز نگهداشت پروژه: ${toFa(intel.overallScore || 0)} از ۱۰۰ · فصل‌بندی یوتیوب آماده کپی است ✓`, "ok");
    } catch (err) {
      setStatus(err.message, "err");
    }
  }

  async function generateThumbnail() {
    const proj = getProjectName();
    if (!proj || st.busyThumb) return;
    st.busyThumb = true;
    renderWorkspace();
    setStatus(`🖼️ در حال رندر تصویر تامبنیل 1280×720 برای اسلاید ${toFa(st.selectedSlideIdx + 1)}...`, "info");
    try {
      const resp = await fetch(`/api/projects/${encodeURIComponent(proj)}/thumbnail`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ slideIndex: st.selectedSlideIdx }),
      });
      const json = await resp.json();
      if (!resp.ok || !json.ok) throw new Error(json.error || "خطا در ساخت تامبنیل");
      st.lastThumb = json;
      setStatus("🖼️ تامبنیل یوتیوب (1280×720) با موفقیت ساخته شد ✓", "ok");
    } catch (err) {
      setStatus(err.message, "err");
    } finally {
      st.busyThumb = false;
      renderWorkspace();
    }
  }

  // Logo watermark: defaults come from the Studio's Preferences → Logo (<project>/studio-prefs.json) via the server
  function syncLogoLabels() {
    if (!dom.logoOpacity) return;
    dom.logoOpacityVal.textContent = `${Math.round(Number(dom.logoOpacity.value) * 100)}%`;
    dom.logoSizeVal.textContent = `${Number(dom.logoSize.value)}%`;
    const on = dom.logoOn.checked;
    dom.logoOpacity.disabled = !on;
    dom.logoSize.disabled = !on;
    if (dom.logoThumb) dom.logoThumb.style.opacity = on ? String(Math.max(0.15, Number(dom.logoOpacity.value))) : "0.15";
  }

  async function loadLogoWatermark() {
    const proj = getProjectName();
    if (!proj || !dom.logoOn) return;
    try {
      const r = await fetch(`/api/projects/${encodeURIComponent(proj)}/logo-watermark`);
      const j = await r.json();
      if (!r.ok || !j.ok) return;
      dom.logoOn.checked = !!j.enabled;
      dom.logoOpacity.value = String(j.opacity);
      dom.logoSize.value = String(Math.max(4, Math.min(30, Math.round(j.sizePct))));
      if (dom.logoThumb) { dom.logoThumb.src = `${j.imageUrl}?v=${Date.now()}`; dom.logoThumb.title = j.logoName || ""; }
    } catch {}
    syncLogoLabels();
  }

  async function runStitchExport() {
    const proj = getProjectName();
    if (!proj || st.busyExport) return;
    stopMasterBgmPreview();
    stopLiveNleMixPlayback();
    st.busyExport = true;
    dom.btnStitchExport.disabled = true;
    setStatus("⏳ در حال رندر اسلایدهای متحرک، مسترینگ Voice-First، میکس موزیک پس‌زمینه با حفره فرکانسی کلام و داکینگ هوشمند، زیرنویس و مونتاژ نهایی با FFmpeg...", "info");
    try {
      const resp = await fetch(`/api/projects/${encodeURIComponent(proj)}/recordings/stitch-export`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          format: dom.exportFormat.value,
          resolution: dom.exportRes.value,
          crossfadeSec: Number(dom.exportCrossfade.value) || 0.12,
          normalizeAudio: dom.exportNorm.checked,
          renderMode: dom.renderMode ? dom.renderMode.value : "animated",
          cameraMode: dom.cameraMode ? dom.cameraMode.value : "auto",
          voicePreset: dom.voicePreset ? dom.voicePreset.value : "youtube-crisp",
          captionStyle: dom.captionStyle ? dom.captionStyle.value : "youtube-clean",
          globalBgmTrack: dom.globalBgm ? dom.globalBgm.value : "",
          globalBgmVolume: +(Math.max(4, Math.min(80, st.bgmVolumePct)) / 100).toFixed(2),
          globalBgmDucking: +(Math.max(0, Math.min(90, st.bgmDuckingPct)) / 100).toFixed(2),
          globalBgmVocalCarveDb: st.bgmVocalCarveDb ?? -4.5,
          globalBgmDuckProfile: st.bgmDuckProfile || "smooth_podcast",
          globalBgmStartSec: st.bgmStartSec,
          globalBgmEndSec: st.bgmEndSec,
          globalBgmOffsetSec: st.bgmOffsetSec,
          globalBgmFadeInSec: st.bgmFadeInSec,
          globalBgmFadeOutSec: st.bgmFadeOutSec,
          videoTransition: dom.videoTransition ? dom.videoTransition.value : "fade",
          colorGrade: dom.colorGrade ? dom.colorGrade.value : "none",
          pacingMultiplier: dom.pacingSpeed ? Number(dom.pacingSpeed.value) || 1 : 1,
          logoWatermark: dom.logoOn ? {
            enabled: dom.logoOn.checked,
            opacity: Number(dom.logoOpacity.value),
            sizePct: Number(dom.logoSize.value),
          } : undefined,
        }),
      });
      const json = await resp.json();
      if (!resp.ok || !json.ok) throw new Error(json.error || "خطا در مونتاژ نهایی");
      st.manifest = json.manifest;
      onManifestUpdated(st.manifest);
      setStatus("🎉 ویدیوی نهایی با اسلایدهای متحرک، میکس حرفه‌ای سه‌لایه، موزیک پس‌زمینه سراسری، زیرنویس و صدای مسترشده آمادهٔ پخش و دانلود است ✓", "ok");
      renderAll();
    } catch (err) {
      setStatus(err.message, "err");
    } finally {
      st.busyExport = false;
      renderAll();
    }
  }

  async function open(slideIndexOverride = null, openOpts = {}) {
    buildDom();
    st.open = true;
    const slides = getSlides();
    const candidate = slideIndexOverride != null ? Number(slideIndexOverride) : Number(getActiveSlideIndex());
    st.selectedSlideIdx = Math.max(0, Math.min(Math.max(0, slides.length - 1), candidate || 0));
    st.selectedTakeId = null;
    st.nleTimeline = null;
    st.cursorSec = 0;
    st.playheadSec = 0;
    if (openOpts && openOpts.prompterMode != null) {
      st.bigPrompterActive = Boolean(openOpts.prompterMode);
      dom.bigPrompterPanel.classList.toggle("hidden", !st.bigPrompterActive);
      dom.btnToggleBigPrompter.classList.toggle("active", st.bigPrompterActive);
    }
    setStatus("", "info");
    backdrop.classList.remove("hidden");
    renderAll();
    await refreshManifest();
    await populateProjectImages();
    void populateAudioInputDevices();
    void loadLogoWatermark();
  }

  function close() {
    if (st.isRecording || st.isCountingDown) stopLiveRecording();
    stopMasterBgmPreview();
    stopLiveNleMixPlayback();
    cleanupCaptureHandles();
    if (dom.audioPlayer) try { dom.audioPlayer.pause(); } catch {}
    if (dom.videoPlayer) try { dom.videoPlayer.pause(); } catch {}
    st.open = false;
    if (backdrop) backdrop.classList.add("hidden");
  }

  return {
    open,
    close,
    refreshManifest,
    getManifest: () => st.manifest,
    dropLiveMarker,
  };
}
