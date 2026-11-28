/**
 * Khordegir Studio — Interactive Kdenlive-Style Multi-Track NLE Timeline UI
 * Renders 3 interactive tracks (V1/A1 Voice/Video, A2 BGM with Fade envelopes, A3 Viral SFX)
 * on high-DPI HTML5 Canvas with Select/Move [V], Razor Blade Cut [C], Edge Trim, Zoom,
 * Clip Inspector, Non-Destructive FFmpeg Render, and Revert-to-Raw.
 */

import {
  buildSmartBgmClipForTimeline,
  computeClipEnvelopeGain,
  computeTimelineTotalDuration,
  deleteClipFromList,
  getClipDurationSec,
  normalizeTimelineForTake,
  splitClipAtTime,
} from "/shared/nleTimeline.js";
import { formatClockTime, toFa } from "../editor/recording-studio-ui.js";

const LABEL_COL_W = 92;
const RULER_H = 24;
const TRACK_H = 48;
const TRACK_GAP = 6;

export function createKdenliveTimelinePanel(opts = {}) {
  const getTake = opts.getTake || (() => null);
  const getBuiltinBgm = opts.getBuiltinBgm || (() => []);
  const getAudioAssets = opts.getAudioAssets || (() => []);
  const getSelectedBgmTrack = opts.getSelectedBgmTrack || (() => ({
    trackId: "bgm-podcast-warm",
    assetId: null,
    label: "گرمای پادکست استودیو",
    fadeInSec: 1.2,
    fadeOutSec: 1.4,
    volume: 0.25,
    ducking: 0.55,
  }));
  const getSfxCatalog = opts.getSfxCatalog || (() => []);
  const onTimelineMutated = opts.onTimelineMutated || (() => {});
  const onRenderTimeline = opts.onRenderTimeline || (async () => {});
  const onAutoJumpCut = opts.onAutoJumpCut || (async () => {});
  const onAnalyzeTelemetry = opts.onAnalyzeTelemetry || (async () => {});
  const onRevertToRaw = opts.onRevertToRaw || (async () => {});
  const onPlayheadChange = opts.onPlayheadChange || (() => {});
  const onToggleMultiTrackPlay = opts.onToggleMultiTrackPlay || (() => {});

  const els = {
    panel: document.getElementById("nleTimelinePanel"),
    canvas: document.getElementById("nleCanvas"),
    btnSelectTool: document.getElementById("nleBtnSelectTool"),
    btnRazorTool: document.getElementById("nleBtnRazorTool"),
    btnSplitAtCursor: document.getElementById("nleBtnSplitAtCursor"),
    btnDeleteClip: document.getElementById("nleBtnDeleteClip"),
    chkRippleDelete: document.getElementById("nleChkRippleDelete"),
    btnPlayMix: document.getElementById("nleBtnPlayMix"),
    btnZoomOut: document.getElementById("nleBtnZoomOut"),
    btnZoomIn: document.getElementById("nleBtnZoomIn"),
    zoomLabel: document.getElementById("nleZoomLabel"),
    btnAddBgm: document.getElementById("nleBtnAddBgm"),
    btnSmartBgm: document.getElementById("nleBtnSmartBgm"),
    btnAddSfx: document.getElementById("nleBtnAddSfx"),
    addSfxSel: document.getElementById("nleAddSfxSel"),
    btnAutoJumpCut: document.getElementById("nleBtnAutoJumpCut"),
    btnTelemetry: document.getElementById("nleBtnTelemetry"),
    voicePresetSel: document.getElementById("nleVoicePresetSel"),
    btnRenderMix: document.getElementById("nleBtnRenderMix"),
    btnRevertRaw: document.getElementById("nleBtnRevertRaw"),
    mixBadge: document.getElementById("nleMixStatusBadge"),
    inspector: document.getElementById("nleInspector"),
    inspEmpty: document.getElementById("nleInspEmpty"),
    inspFields: document.getElementById("nleInspFields"),
    inspTitle: document.getElementById("nleInspTitle"),
    inspStart: document.getElementById("nleInspStart"),
    inspDur: document.getElementById("nleInspDur"),
    inspSpeedWrap: document.getElementById("nleInspSpeedWrap"),
    inspSpeed: document.getElementById("nleInspSpeed"),
    inspVol: document.getElementById("nleInspVol"),
    inspFadeIn: document.getElementById("nleInspFadeIn"),
    inspFadeOut: document.getElementById("nleInspFadeOut"),
    inspDuckWrap: document.getElementById("nleInspDuckWrap"),
    inspDuck: document.getElementById("nleInspDuck"),
    inspMute: document.getElementById("nleInspMute"),
  };

  const st = {
    tool: "select", // "select" | "razor"
    zoom: 1,
    playheadSec: 0,
    isPlayingMix: false,
    isRendering: false,
    selected: null, // { track: "voice"|"bgm"|"sfx", id: string }
    drag: null,
    hoverTimeSec: null,
  };

  function getTimelineSnapshot() {
    const take = getTake();
    if (!take) return null;
    if (!take.timeline) {
      take.timeline = normalizeTimelineForTake(take, null);
    }
    return take.timeline;
  }

  function totalDurSec() {
    const take = getTake();
    const tl = getTimelineSnapshot();
    const rawDur = Math.max(0.5, Number(take?.durationSec) || 1);
    return tl ? Math.max(rawDur, computeTimelineTotalDuration(tl, rawDur)) : rawDur;
  }

  function trackRows() {
    const y0 = RULER_H + 6;
    return [
      { key: "voice", label: "🎙️ V1 گفتار/ویدیو", y: y0, h: TRACK_H },
      { key: "bgm", label: "🎵 A2 موزیک (BGM)", y: y0 + TRACK_H + TRACK_GAP, h: TRACK_H },
      { key: "sfx", label: "💥 A3 افکت یوتیوبی", y: y0 + (TRACK_H + TRACK_GAP) * 2, h: TRACK_H },
    ];
  }

  function getTimelineViewport(width) {
    const trackLeft = 10;
    const trackRight = width - LABEL_COL_W - 8;
    const trackW = Math.max(120, trackRight - trackLeft);
    const total = Math.max(0.5, totalDurSec() / Math.max(1, st.zoom));
    const windowStart = Math.max(0, Math.min(totalDurSec() - total, st.playheadSec - total * 0.35));
    const visibleDur = st.zoom <= 1.01 ? totalDurSec() : total;
    const startSec = st.zoom <= 1.01 ? 0 : windowStart;
    return {
      trackLeft,
      trackRight,
      trackW,
      startSec,
      visibleDur: Math.max(0.2, visibleDur),
      secToX: (t) => trackLeft + ((t - startSec) / Math.max(0.2, visibleDur)) * trackW,
      xToSec: (x) => Math.max(0, startSec + ((x - trackLeft) / trackW) * Math.max(0.2, visibleDur)),
    };
  }

  function getClipsByTrack(tl, track) {
    if (!tl) return [];
    if (track === "voice") return tl.voiceClips || [];
    if (track === "bgm") return tl.bgmClips || [];
    return tl.sfxClips || [];
  }

  function setClipsByTrack(tl, track, clips) {
    if (!tl) return;
    if (track === "voice") tl.voiceClips = clips;
    else if (track === "bgm") tl.bgmClips = clips;
    else tl.sfxClips = clips;
  }

  function findSelectedClip() {
    const tl = getTimelineSnapshot();
    if (!tl || !st.selected) return null;
    const list = getClipsByTrack(tl, st.selected.track);
    const clip = list.find((c) => c.id === st.selected.id);
    return clip ? { track: st.selected.track, clip } : null;
  }

  function draw() {
    const canvas = els.canvas;
    if (!canvas) return;
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const cssW = Math.max(480, canvas.clientWidth || 860);
    const cssH = RULER_H + (TRACK_H + TRACK_GAP) * 3 + 10;
    if (canvas.width !== Math.round(cssW * dpr) || canvas.height !== Math.round(cssH * dpr)) {
      canvas.width = Math.round(cssW * dpr);
      canvas.height = Math.round(cssH * dpr);
      canvas.style.height = `${cssH}px`;
    }
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.save();
    ctx.scale(dpr, dpr);

    // Background
    ctx.fillStyle = "#070a11";
    ctx.fillRect(0, 0, cssW, cssH);

    const take = getTake();
    const tl = getTimelineSnapshot();
    const vp = getTimelineViewport(cssW);
    const rows = trackRows();

    // Header label column on right (RTL friendly)
    ctx.fillStyle = "#0e131e";
    ctx.fillRect(vp.trackRight + 4, 0, LABEL_COL_W + 4, cssH);
    ctx.strokeStyle = "rgba(255,255,255,0.09)";
    ctx.beginPath();
    ctx.moveTo(vp.trackRight + 4, 0);
    ctx.lineTo(vp.trackRight + 4, cssH);
    ctx.stroke();

    // Ruler
    ctx.fillStyle = "#0c1018";
    ctx.fillRect(0, 0, vp.trackRight + 4, RULER_H);
    ctx.strokeStyle = "rgba(255,255,255,0.08)";
    ctx.beginPath();
    ctx.moveTo(0, RULER_H);
    ctx.lineTo(cssW, RULER_H);
    ctx.stroke();

    const stepSec = vp.visibleDur <= 4 ? 0.5 : vp.visibleDur <= 15 ? 1 : vp.visibleDur <= 45 ? 5 : 10;
    const firstTick = Math.ceil(vp.startSec / stepSec) * stepSec;
    ctx.font = "10.5px monospace";
    ctx.textAlign = "center";
    for (let t = firstTick; t <= vp.startSec + vp.visibleDur + 0.01; t += stepSec) {
      const x = vp.secToX(t);
      if (x < vp.trackLeft - 4 || x > vp.trackRight + 4) continue;
      ctx.strokeStyle = "rgba(148, 163, 184, 0.35)";
      ctx.beginPath();
      ctx.moveTo(x, RULER_H - 7);
      ctx.lineTo(x, RULER_H);
      ctx.stroke();
      ctx.fillStyle = "#94a3b8";
      ctx.fillText(`${t.toFixed(stepSec < 1 ? 1 : 0)}s`, x, 13);
    }

    if (!take || !tl) {
      ctx.fillStyle = "#64748b";
      ctx.font = "13px Vazirmatn, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText("ابتدا یک برداشت ضبط یا انتخاب کنید تا تایم‌لاین چندلایه فعال شود", vp.trackLeft + vp.trackW / 2, cssH / 2 + 8);
      ctx.restore();
      return;
    }

    // Track lanes + RTL track labels
    rows.forEach((row) => {
      ctx.fillStyle = row.key === "voice" ? "rgba(16, 185, 129, 0.04)"
        : row.key === "bgm" ? "rgba(56, 189, 248, 0.04)"
          : "rgba(245, 158, 11, 0.04)";
      ctx.fillRect(vp.trackLeft, row.y, vp.trackW, row.h);
      ctx.strokeStyle = "rgba(255,255,255,0.06)";
      ctx.strokeRect(vp.trackLeft, row.y, vp.trackW, row.h);

      ctx.fillStyle = "#cbd5e1";
      ctx.font = "700 10.5px Vazirmatn, sans-serif";
      ctx.textAlign = "right";
      ctx.fillText(row.label, cssW - 8, row.y + row.h / 2 + 4);
    });

    // Draw Clips
    const peaks = Array.isArray(take.peaks) && take.peaks.length ? take.peaks : [];
    const baseDur = Math.max(0.1, Number(take.durationSec) || 1);

    // Track V1/A1 Voice clips
    const voiceRow = rows[0];
    (tl.voiceClips || []).forEach((clip) => {
      const dur = getClipDurationSec(clip, "voice");
      const x0 = Math.max(vp.trackLeft, vp.secToX(clip.timelineStartSec));
      const x1 = Math.min(vp.trackRight, vp.secToX(clip.timelineStartSec + dur));
      const w = Math.max(8, x1 - x0);
      if (x1 < vp.trackLeft || x0 > vp.trackRight) return;

      const isSel = st.selected?.track === "voice" && st.selected?.id === clip.id;
      ctx.fillStyle = clip.muted ? "rgba(71, 85, 105, 0.4)" : "rgba(16, 185, 129, 0.25)";
      ctx.fillRect(x0, voiceRow.y + 3, w, voiceRow.h - 6);

      // Draw waveform slice inside clip
      if (peaks.length && !clip.muted) {
        ctx.fillStyle = "#34d399";
        const bars = Math.max(6, Math.floor(w / 4));
        for (let b = 0; b < bars; b += 1) {
          const u = b / bars;
          const srcT = clip.sourceStartSec + u * dur;
          const pIdx = Math.min(peaks.length - 1, Math.max(0, Math.floor((srcT / baseDur) * peaks.length)));
          const amp = Math.max(0.08, Number(peaks[pIdx]) || 0.15);
          const bh = amp * (voiceRow.h - 14);
          ctx.fillRect(x0 + b * (w / bars) + 1, voiceRow.y + (voiceRow.h - bh) / 2, Math.max(1.5, w / bars - 1.5), bh);
        }
      }

      ctx.strokeStyle = isSel ? "#fbbf24" : "#10b981";
      ctx.lineWidth = isSel ? 2.2 : 1.1;
      ctx.strokeRect(x0, voiceRow.y + 3, w, voiceRow.h - 6);

      ctx.fillStyle = "#ecfdf5";
      ctx.font = "600 10.5px Vazirmatn, sans-serif";
      ctx.textAlign = "left";
      const spdTag = clip.speed && Math.abs(Number(clip.speed) - 1) > 0.01 ? ` (${Number(clip.speed)}x)` : "";
      ctx.fillText((clip.muted ? `🔇 ${clip.label}` : clip.label) + spdTag, x0 + 6, voiceRow.y + 15);
    });

    // Track A2 BGM clips with trapezoid Fade-In / Fade-Out curves!
    const bgmRow = rows[1];
    (tl.bgmClips || []).forEach((clip) => {
      const dur = getClipDurationSec(clip, "bgm");
      const rawX0 = vp.secToX(clip.timelineStartSec);
      const rawX1 = vp.secToX(clip.timelineStartSec + dur);
      const x0 = Math.max(vp.trackLeft, rawX0);
      const x1 = Math.min(vp.trackRight, rawX1);
      const w = Math.max(10, x1 - x0);
      if (x1 < vp.trackLeft || x0 > vp.trackRight) return;

      const isSel = st.selected?.track === "bgm" && st.selected?.id === clip.id;
      ctx.fillStyle = clip.muted ? "rgba(71, 85, 105, 0.35)" : "rgba(14, 165, 233, 0.22)";
      ctx.fillRect(x0, bgmRow.y + 3, w, bgmRow.h - 6);

      // Draw smooth envelope polygon showing Fade-In & Fade-Out ramps
      if (!clip.muted) {
        const steps = Math.max(18, Math.min(80, Math.round(w / 4)));
        ctx.beginPath();
        ctx.moveTo(x0, bgmRow.y + bgmRow.h - 4);
        for (let i = 0; i <= steps; i += 1) {
          const px = x0 + (i / steps) * w;
          const pt = vp.xToSec(px);
          const g = computeClipEnvelopeGain(clip, pt, "bgm");
          const normH = Math.min(1, g / Math.max(0.15, Number(clip.volume) || 0.25));
          const py = bgmRow.y + bgmRow.h - 4 - normH * (bgmRow.h - 12);
          ctx.lineTo(px, py);
        }
        ctx.lineTo(x1, bgmRow.y + bgmRow.h - 4);
        ctx.closePath();
        ctx.fillStyle = "rgba(56, 189, 248, 0.34)";
        ctx.fill();
        ctx.strokeStyle = "#7dd3fc";
        ctx.lineWidth = 1.5;
        ctx.stroke();
      }

      ctx.strokeStyle = isSel ? "#fbbf24" : "#38bdf8";
      ctx.lineWidth = isSel ? 2.2 : 1.1;
      ctx.strokeRect(x0, bgmRow.y + 3, w, bgmRow.h - 6);

      ctx.fillStyle = "#e0f2fe";
      ctx.font = "600 10.5px Vazirmatn, sans-serif";
      ctx.textAlign = "left";
      const fadeInfo = `(${Number(clip.fadeInSec || 0).toFixed(1)}s↗ · ${Number(clip.fadeOutSec || 0).toFixed(1)}s↘)`;
      ctx.fillText(`🎵 ${clip.label} ${w > 130 ? fadeInfo : ""}`, x0 + 6, bgmRow.y + 16);
    });

    // Track A3 SFX clips
    const sfxRow = rows[2];
    (tl.sfxClips || []).forEach((clip) => {
      const dur = getClipDurationSec(clip, "sfx");
      const x0 = Math.max(vp.trackLeft, vp.secToX(clip.timelineStartSec));
      const x1 = Math.max(x0 + 28, Math.min(vp.trackRight, vp.secToX(clip.timelineStartSec + dur)));
      const w = x1 - x0;
      if (x1 < vp.trackLeft || x0 > vp.trackRight) return;

      const isSel = st.selected?.track === "sfx" && st.selected?.id === clip.id;
      ctx.fillStyle = clip.muted ? "rgba(71, 85, 105, 0.4)" : "rgba(245, 158, 11, 0.28)";
      ctx.fillRect(x0, sfxRow.y + 5, w, sfxRow.h - 10);
      ctx.strokeStyle = isSel ? "#ffffff" : "#f59e0b";
      ctx.lineWidth = isSel ? 2.2 : 1.2;
      ctx.strokeRect(x0, sfxRow.y + 5, w, sfxRow.h - 10);

      ctx.fillStyle = "#fef3c7";
      ctx.font = "700 11px Vazirmatn, sans-serif";
      ctx.textAlign = "left";
      ctx.fillText(`${clip.icon || "💥"} ${clip.label}`, x0 + 5, sfxRow.y + 27);
    });

    // Razor Hover Guide
    if (st.tool === "razor" && st.hoverTimeSec != null) {
      const rx = vp.secToX(st.hoverTimeSec);
      if (rx >= vp.trackLeft && rx <= vp.trackRight) {
        ctx.strokeStyle = "rgba(239, 68, 68, 0.85)";
        ctx.setLineDash([4, 3]);
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        ctx.moveTo(rx, RULER_H);
        ctx.lineTo(rx, cssH);
        ctx.stroke();
        ctx.setLineDash([]);
      }
    }

    // Playhead Needle
    const px = vp.secToX(st.playheadSec);
    if (px >= vp.trackLeft - 2 && px <= vp.trackRight + 2) {
      ctx.strokeStyle = "#fbbf24";
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      ctx.moveTo(px, 0);
      ctx.lineTo(px, cssH);
      ctx.stroke();

      ctx.fillStyle = "#fbbf24";
      ctx.beginPath();
      ctx.moveTo(px - 6, 0);
      ctx.lineTo(px + 6, 0);
      ctx.lineTo(px, 10);
      ctx.closePath();
      ctx.fill();
    }

    ctx.restore();
  }

  function renderInspector() {
    const take = getTake();
    const sel = findSelectedClip();
    if (els.btnSelectTool) els.btnSelectTool.classList.toggle("btn-active", st.tool === "select");
    if (els.btnRazorTool) els.btnRazorTool.classList.toggle("btn-active", st.tool === "razor");
    if (els.canvas) els.canvas.style.cursor = st.tool === "razor" ? "crosshair" : "pointer";
    if (els.zoomLabel) els.zoomLabel.textContent = `${toFa(st.zoom)}x`;
    if (els.btnPlayMix) {
      els.btnPlayMix.disabled = !take;
      els.btnPlayMix.textContent = st.isPlayingMix ? "⏹ توقف پخش تدوین" : "▶ پخش تدوین زنده";
      els.btnPlayMix.classList.toggle("btn-active", st.isPlayingMix);
    }
    if (els.btnSplitAtCursor) els.btnSplitAtCursor.disabled = !take;
    if (els.btnDeleteClip) els.btnDeleteClip.disabled = !sel;
    if (els.btnAddBgm) els.btnAddBgm.disabled = !take;
    if (els.btnSmartBgm) els.btnSmartBgm.disabled = !take || st.isRendering;
    if (els.btnAddSfx) els.btnAddSfx.disabled = !take;
    if (els.btnAutoJumpCut) {
      els.btnAutoJumpCut.disabled = !take || st.isRendering;
    }
    if (els.btnTelemetry) {
      els.btnTelemetry.disabled = !take || st.isRendering;
    }
    if (els.voicePresetSel) {
      els.voicePresetSel.disabled = !take || st.isRendering;
      if (take?.voicePreset && [...els.voicePresetSel.options].some((o) => o.value === take.voicePreset)) {
        els.voicePresetSel.value = take.voicePreset;
      }
    }
    if (els.btnRenderMix) {
      els.btnRenderMix.disabled = !take || st.isRendering;
      els.btnRenderMix.textContent = st.isRendering ? "⏳ در حال میکس FFmpeg..." : "🎬 اعمال تدوین نهایی (FFmpeg)";
    }
    if (els.btnRevertRaw) {
      const canRevert = Boolean(take && take.hasMix && take.rawFilename);
      els.btnRevertRaw.disabled = !canRevert || st.isRendering;
      els.btnRevertRaw.classList.toggle("hidden", !canRevert);
    }
    if (els.mixBadge) {
      if (take && take.hasMix) {
        els.mixBadge.textContent = "تدوین اعمال‌شده ✓ (قابل بازگشت به خام)";
        els.mixBadge.className = "perf-tag-active";
      } else if (take && take.telemetry) {
        els.mixBadge.textContent = `📊 ${take.telemetry.integratedLufs} LUFS · Peak ${take.telemetry.peakDb} dB`;
        els.mixBadge.className = "perf-muted-label mono-num";
      } else {
        els.mixBadge.textContent = take ? "پیش‌نمایش غیرمخرب (نسخه خام محفوظ)" : "";
        els.mixBadge.className = "perf-muted-label";
      }
    }

    if (!els.inspector) return;
    if (!sel) {
      els.inspEmpty?.classList.remove("hidden");
      els.inspFields?.classList.add("hidden");
      return;
    }
    els.inspEmpty?.classList.add("hidden");
    els.inspFields?.classList.remove("hidden");

    const { track, clip } = sel;
    if (els.inspTitle) {
      els.inspTitle.textContent = track === "voice"
        ? `🎙️ ${clip.label}`
        : track === "bgm"
          ? `🎵 ${clip.label}`
          : `${clip.icon || "💥"} ${clip.label}`;
    }
    if (els.inspStart) els.inspStart.value = String(Number(clip.timelineStartSec || 0).toFixed(2));
    if (els.inspDur) {
      els.inspDur.value = String(getClipDurationSec(clip, track).toFixed(2));
      els.inspDur.disabled = track === "voice";
    }
    if (els.inspSpeedWrap) els.inspSpeedWrap.classList.toggle("hidden", track !== "voice");
    if (els.inspSpeed && track === "voice") {
      const spdStr = String(Number(clip.speed || 1));
      if ([...els.inspSpeed.options].some((o) => Number(o.value) === Number(spdStr))) {
        els.inspSpeed.value = [...els.inspSpeed.options].find((o) => Number(o.value) === Number(spdStr)).value;
      } else {
        els.inspSpeed.value = "1";
      }
    }
    if (els.inspVol) {
      const v = track === "voice" ? (Number(clip.gain) ?? 1) : (Number(clip.volume) ?? 0.25);
      els.inspVol.value = String(Math.round(v * 100));
    }
    if (els.inspFadeIn) {
      els.inspFadeIn.value = String(Number(clip.fadeInSec || 0).toFixed(1));
      els.inspFadeIn.disabled = track === "sfx";
    }
    if (els.inspFadeOut) {
      els.inspFadeOut.value = String(Number(clip.fadeOutSec || 0).toFixed(1));
      els.inspFadeOut.disabled = track === "sfx";
    }
    if (els.inspDuckWrap) els.inspDuckWrap.classList.toggle("hidden", track !== "bgm");
    if (els.inspDuck && track === "bgm") {
      els.inspDuck.value = String(Math.round((Number(clip.ducking) || 0) * 100));
    }
    if (els.inspMute) {
      els.inspMute.checked = Boolean(clip.muted);
    }
  }

  function populateSfxPicker() {
    if (!els.addSfxSel) return;
    const cat = getSfxCatalog();
    const assets = (getAudioAssets() || []).filter((a) => a.kind === "sfx");
    const prev = els.addSfxSel.value;
    els.addSfxSel.innerHTML = "";
    const priority = ["vine-boom", "rimshot", "vinyl-stop", "bell-notify", "cash-ding", "whoosh-whip", "dun-dun-dun", "sparkle-magic", "riser-cinematic", "crickets", "airhorn-lite", "glitch-zap", "stamp-thud", "pop", "boom"];
    const ordered = [
      ...priority.map((id) => cat.find((c) => c.id === id)).filter(Boolean),
      ...cat.filter((c) => !priority.includes(c.id)),
    ];
    ordered.forEach((item) => {
      const opt = document.createElement("option");
      opt.value = `sfx:${item.id}`;
      opt.textContent = `${item.icon} ${item.label}`;
      els.addSfxSel.appendChild(opt);
    });
    assets.forEach((a) => {
      const opt = document.createElement("option");
      opt.value = `asset:${a.id}`;
      opt.textContent = `📁 ${a.label}`;
      els.addSfxSel.appendChild(opt);
    });
    if (prev && [...els.addSfxSel.options].some((o) => o.value === prev)) {
      els.addSfxSel.value = prev;
    }
  }

  function commitTimeline(reason = "edit") {
    const take = getTake();
    if (!take || !take.timeline) return;
    take.timeline = normalizeTimelineForTake(take, null);
    draw();
    renderInspector();
    onTimelineMutated(take, reason);
  }

  function hitTest(cssX, cssY) {
    const tl = getTimelineSnapshot();
    const canvas = els.canvas;
    if (!tl || !canvas) return null;
    const vp = getTimelineViewport(canvas.clientWidth || 860);
    const rows = trackRows();
    const row = rows.find((r) => cssY >= r.y && cssY <= r.y + r.h);
    if (!row) return { zone: "ruler", sec: vp.xToSec(cssX) };

    const clips = getClipsByTrack(tl, row.key);
    for (let i = clips.length - 1; i >= 0; i -= 1) {
      const clip = clips[i];
      const dur = getClipDurationSec(clip, row.key);
      const x0 = vp.secToX(clip.timelineStartSec);
      const x1 = row.key === "sfx" ? Math.max(x0 + 28, vp.secToX(clip.timelineStartSec + dur)) : vp.secToX(clip.timelineStartSec + dur);
      if (cssX >= x0 - 4 && cssX <= x1 + 4) {
        let mode = "move";
        if (row.key !== "sfx" && Math.abs(cssX - x0) <= 7) mode = "trim-left";
        else if (row.key !== "sfx" && Math.abs(cssX - x1) <= 7) mode = "trim-right";
        return { zone: "clip", track: row.key, clip, mode, sec: vp.xToSec(cssX), vp };
      }
    }
    return { zone: "lane", track: row.key, sec: vp.xToSec(cssX), vp };
  }

  function splitAt(timeSec, preferredTrack = null) {
    const tl = getTimelineSnapshot();
    if (!tl) return false;
    const trackOrder = preferredTrack && preferredTrack !== "sfx"
      ? [preferredTrack]
      : st.selected && st.selected.track !== "sfx"
        ? [st.selected.track, st.selected.track === "voice" ? "bgm" : "voice"]
        : ["voice", "bgm"];

    let didAny = false;
    for (const tr of trackOrder) {
      const res = splitClipAtTime(getClipsByTrack(tl, tr), timeSec, tr);
      if (res.didSplit) {
        setClipsByTrack(tl, tr, res.clips);
        didAny = true;
        break;
      }
    }
    if (didAny) commitTimeline("split");
    return didAny;
  }

  function deleteSelectedClip() {
    const tl = getTimelineSnapshot();
    if (!tl || !st.selected) return false;
    const tr = st.selected.track;
    const ripple = Boolean(els.chkRippleDelete && els.chkRippleDelete.checked);
    const nextList = deleteClipFromList(getClipsByTrack(tl, tr), st.selected.id, tr, { ripple });
    if (tr === "voice" && nextList.length === 0) {
      // Keep at least one clip or mute instead? Actually allow muting/warning or deleting if >1!
      // Better UX: if user deletes the only voice clip, keep it muted instead of bricking playback, or allow deletion cleanly:
      const only = getClipsByTrack(tl, tr)[0];
      if (only) only.muted = true;
      commitTimeline("mute-last");
      return true;
    }
    setClipsByTrack(tl, tr, nextList);
    st.selected = null;
    commitTimeline("delete");
    return true;
  }

  function addBgmClipAtPlayhead() {
    const take = getTake();
    const tl = getTimelineSnapshot();
    if (!take || !tl) return;
    const selBgm = getSelectedBgmTrack();
    const start = +Math.max(0, st.playheadSec).toFixed(2);
    const remDur = Math.max(1.5, +Math.max(2, (take.durationSec || 6) - start).toFixed(2));
    const clip = {
      id: `bgm_${Date.now().toString(36)}`,
      trackId: selBgm.trackId || "bgm-podcast-warm",
      assetId: selBgm.assetId || null,
      label: selBgm.label || "موزیک پس‌زمینه",
      timelineStartSec: start,
      durationSec: remDur,
      sourceOffsetSec: 0,
      fadeInSec: Number(selBgm.fadeInSec) ?? 1.2,
      fadeOutSec: Number(selBgm.fadeOutSec) ?? 1.4,
      volume: Number(selBgm.volume) ?? 0.25,
      ducking: Number(selBgm.ducking) ?? 0.55,
      muted: false,
    };
    tl.bgmClips.push(clip);
    st.selected = { track: "bgm", id: clip.id };
    commitTimeline("add-bgm");
  }

  function applySmartBgmSync() {
    const take = getTake();
    const tl = getTimelineSnapshot();
    if (!take || !tl) return;
    const selBgm = getSelectedBgmTrack();
    const smartClip = buildSmartBgmClipForTimeline(tl, selBgm);
    tl.bgmClips = [smartClip];
    st.selected = { track: "bgm", id: smartClip.id };
    commitTimeline("smart-bgm");
  }

  function addSfxClipAtPlayhead() {
    const take = getTake();
    const tl = getTimelineSnapshot();
    if (!take || !tl || !els.addSfxSel) return;
    const val = String(els.addSfxSel.value || "sfx:vine-boom");
    const cat = getSfxCatalog();
    const assets = getAudioAssets() || [];
    let sfxId = "vine-boom";
    let assetId = null;
    let label = "افکت صوتی";
    let icon = "💣";
    let durationSec = 0.85;

    if (val.startsWith("asset:")) {
      const aId = val.slice(6);
      const asset = assets.find((a) => a.id === aId);
      if (asset) {
        assetId = asset.id;
        label = asset.label;
        icon = "📁";
        durationSec = Math.max(0.25, Number(asset.durationSec) || 1);
      }
    } else {
      sfxId = val.replace(/^sfx:/, "") || "pop";
      const item = cat.find((c) => c.id === sfxId);
      if (item) {
        label = item.label;
        icon = item.icon;
      }
    }

    const clip = {
      id: `sfx_${Date.now().toString(36)}`,
      sfxId,
      assetId,
      label,
      icon,
      timelineStartSec: +Math.max(0, st.playheadSec).toFixed(2),
      durationSec,
      volume: 0.85,
      muted: false,
    };
    tl.sfxClips.push(clip);
    st.selected = { track: "sfx", id: clip.id };
    commitTimeline("add-sfx");
  }

  function wireDom() {
    if (!els.panel) return;
    populateSfxPicker();

    els.btnSelectTool?.addEventListener("click", () => {
      st.tool = "select";
      renderInspector();
      draw();
    });
    els.btnRazorTool?.addEventListener("click", () => {
      st.tool = "razor";
      renderInspector();
      draw();
    });
    els.btnSplitAtCursor?.addEventListener("click", () => {
      splitAt(st.playheadSec);
    });
    els.btnDeleteClip?.addEventListener("click", () => {
      deleteSelectedClip();
    });
    els.btnPlayMix?.addEventListener("click", () => {
      onToggleMultiTrackPlay(st.playheadSec);
    });
    els.btnZoomIn?.addEventListener("click", () => {
      st.zoom = Math.min(8, st.zoom * 2);
      renderInspector();
      draw();
    });
    els.btnZoomOut?.addEventListener("click", () => {
      st.zoom = Math.max(1, st.zoom / 2);
      renderInspector();
      draw();
    });
    els.btnAddBgm?.addEventListener("click", addBgmClipAtPlayhead);
    els.btnSmartBgm?.addEventListener("click", applySmartBgmSync);
    els.btnAddSfx?.addEventListener("click", addSfxClipAtPlayhead);
    els.btnAutoJumpCut?.addEventListener("click", async () => {
      const take = getTake();
      if (!take || st.isRendering) return;
      st.isRendering = true;
      renderInspector();
      try {
        await onAutoJumpCut(take);
      } finally {
        st.isRendering = false;
        renderInspector();
        draw();
      }
    });
    els.btnTelemetry?.addEventListener("click", async () => {
      const take = getTake();
      if (!take || st.isRendering) return;
      st.isRendering = true;
      renderInspector();
      try {
        await onAnalyzeTelemetry(take, (recommendedPreset) => {
          if (els.voicePresetSel && recommendedPreset && [...els.voicePresetSel.options].some((o) => o.value === recommendedPreset)) {
            els.voicePresetSel.value = recommendedPreset;
          }
        });
      } finally {
        st.isRendering = false;
        renderInspector();
        draw();
      }
    });
    els.btnRenderMix?.addEventListener("click", async () => {
      const take = getTake();
      if (!take || st.isRendering) return;
      const voicePreset = els.voicePresetSel ? els.voicePresetSel.value : "youtube-crisp";
      st.isRendering = true;
      renderInspector();
      try {
        await onRenderTimeline(take, voicePreset);
      } finally {
        st.isRendering = false;
        renderInspector();
        draw();
      }
    });
    els.btnRevertRaw?.addEventListener("click", async () => {
      const take = getTake();
      if (!take || st.isRendering) return;
      st.isRendering = true;
      renderInspector();
      try {
        await onRevertToRaw(take);
      } finally {
        st.isRendering = false;
        renderInspector();
        draw();
      }
    });

    // Inspector live bindings
    const updateSelClip = (fn) => {
      const sel = findSelectedClip();
      if (!sel) return;
      fn(sel.clip, sel.track);
      commitTimeline("inspector");
    };
    els.inspStart?.addEventListener("change", () => updateSelClip((c) => {
      c.timelineStartSec = Math.max(0, Number(els.inspStart.value) || 0);
    }));
    els.inspDur?.addEventListener("change", () => updateSelClip((c, tr) => {
      if (tr !== "voice") c.durationSec = Math.max(0.2, Number(els.inspDur.value) || 1);
    }));
    els.inspSpeed?.addEventListener("change", () => updateSelClip((c, tr) => {
      if (tr === "voice") c.speed = Math.max(0.5, Math.min(2.0, Number(els.inspSpeed.value) || 1));
    }));
    els.inspVol?.addEventListener("input", () => updateSelClip((c, tr) => {
      const v = Math.max(0, Math.min(1.5, (Number(els.inspVol.value) || 0) / 100));
      if (tr === "voice") c.gain = v;
      else c.volume = v;
    }));
    els.inspFadeIn?.addEventListener("change", () => updateSelClip((c) => {
      c.fadeInSec = Math.max(0, Math.min(8, Number(els.inspFadeIn.value) || 0));
    }));
    els.inspFadeOut?.addEventListener("change", () => updateSelClip((c) => {
      c.fadeOutSec = Math.max(0, Math.min(8, Number(els.inspFadeOut.value) || 0));
    }));
    els.inspDuck?.addEventListener("input", () => updateSelClip((c) => {
      c.ducking = Math.max(0, Math.min(0.9, (Number(els.inspDuck.value) || 0) / 100));
    }));
    els.inspMute?.addEventListener("change", () => updateSelClip((c) => {
      c.muted = Boolean(els.inspMute.checked);
    }));

    // Canvas pointer interactions (Select, Drag-Move, Edge Trim, Razor Split, Scrub)
    if (els.canvas) {
      els.canvas.addEventListener("pointerdown", (ev) => {
        const take = getTake();
        if (!take) return;
        const rect = els.canvas.getBoundingClientRect();
        const x = ev.clientX - rect.left;
        const y = ev.clientY - rect.top;
        const hit = hitTest(x, y);
        if (!hit) return;

        if (hit.zone === "ruler") {
          st.playheadSec = Math.max(0, Math.min(totalDurSec(), hit.sec));
          onPlayheadChange(st.playheadSec);
          st.drag = { type: "scrub" };
          draw();
          return;
        }

        if (st.tool === "razor") {
          st.playheadSec = Math.max(0, Math.min(totalDurSec(), hit.sec));
          onPlayheadChange(st.playheadSec);
          if (hit.zone === "clip" && hit.track !== "sfx") {
            splitAt(hit.sec, hit.track);
          } else {
            splitAt(hit.sec);
          }
          return;
        }

        if (hit.zone === "clip") {
          st.selected = { track: hit.track, id: hit.clip.id };
          const dur = getClipDurationSec(hit.clip, hit.track);
          st.drag = {
            type: hit.mode,
            track: hit.track,
            clipId: hit.clip.id,
            anchorSec: hit.sec,
            origStart: Number(hit.clip.timelineStartSec) || 0,
            origDur: dur,
            origSrcStart: Number(hit.clip.sourceStartSec) || 0,
            origSrcEnd: Number(hit.clip.sourceEndSec) || dur,
          };
          renderInspector();
          draw();
        } else {
          st.selected = null;
          st.playheadSec = Math.max(0, Math.min(totalDurSec(), hit.sec));
          onPlayheadChange(st.playheadSec);
          renderInspector();
          draw();
        }
      });

      window.addEventListener("pointermove", (ev) => {
        if (!els.canvas) return;
        const rect = els.canvas.getBoundingClientRect();
        const x = ev.clientX - rect.left;
        const vp = getTimelineViewport(els.canvas.clientWidth || 860);
        const sec = vp.xToSec(x);

        if (!st.drag) {
          if (st.tool === "razor" && ev.target === els.canvas) {
            st.hoverTimeSec = sec;
            draw();
          }
          return;
        }

        if (st.drag.type === "scrub") {
          st.playheadSec = Math.max(0, Math.min(totalDurSec(), sec));
          onPlayheadChange(st.playheadSec);
          draw();
          return;
        }

        const tl = getTimelineSnapshot();
        if (!tl) return;
        const clip = getClipsByTrack(tl, st.drag.track).find((c) => c.id === st.drag.clipId);
        if (!clip) return;
        const dx = sec - st.drag.anchorSec;

        if (st.drag.type === "move") {
          clip.timelineStartSec = +Math.max(0, st.drag.origStart + dx).toFixed(2);
        } else if (st.drag.type === "trim-right") {
          if (st.drag.track === "bgm") {
            clip.durationSec = +Math.max(0.25, st.drag.origDur + dx).toFixed(2);
          } else if (st.drag.track === "voice") {
            const take = getTake();
            const maxEnd = Number(take?.durationSec) || 600;
            clip.sourceEndSec = +Math.max(clip.sourceStartSec + 0.1, Math.min(maxEnd, st.drag.origSrcEnd + dx)).toFixed(2);
          }
        } else if (st.drag.type === "trim-left") {
          const shift = Math.max(-st.drag.origStart, Math.min(st.drag.origDur - 0.2, dx));
          if (st.drag.track === "bgm") {
            clip.timelineStartSec = +Math.max(0, st.drag.origStart + shift).toFixed(2);
            clip.durationSec = +Math.max(0.25, st.drag.origDur - shift).toFixed(2);
          } else if (st.drag.track === "voice") {
            const clampedShift = Math.max(-st.drag.origSrcStart, Math.min(st.drag.origDur - 0.1, shift));
            clip.timelineStartSec = +Math.max(0, st.drag.origStart + clampedShift).toFixed(2);
            clip.sourceStartSec = +Math.max(0, st.drag.origSrcStart + clampedShift).toFixed(2);
          }
        }
        renderInspector();
        draw();
      });

      window.addEventListener("pointerup", () => {
        if (!st.drag) return;
        const wasEdit = st.drag.type !== "scrub";
        st.drag = null;
        if (wasEdit) commitTimeline("drag");
      });

      els.canvas.addEventListener("pointerleave", () => {
        if (st.hoverTimeSec != null) {
          st.hoverTimeSec = null;
          draw();
        }
      });
    }
  }

  wireDom();

  return {
    refresh() {
      populateSfxPicker();
      renderInspector();
      draw();
    },
    setPlayhead(sec, playingFlag = null) {
      st.playheadSec = Math.max(0, Number(sec) || 0);
      if (typeof playingFlag === "boolean") st.isPlayingMix = playingFlag;
      renderInspector();
      draw();
    },
    setTool(tool) {
      st.tool = tool === "razor" ? "razor" : "select";
      renderInspector();
      draw();
    },
    splitAtPlayhead() {
      return splitAt(st.playheadSec);
    },
    deleteSelected: deleteSelectedClip,
    addBgmClipAtPlayhead,
    addSfxClipAtPlayhead,
    getTool: () => st.tool,
  };
}
