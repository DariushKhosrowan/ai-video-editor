export function clampNum(val, min, max, fallback = min) {
  const n = Number(val);
  if (!Number.isFinite(n)) return fallback;
  return Math.max(min, Math.min(max, n));
}

export function roundSec(val) {
  return +Math.max(0, Number(val) || 0).toFixed(3);
}

/**
 * Normalizes or initializes a non-destructive Kdenlive-style NLE timeline for a take.
 * Automatically converts live-recorded BGM spans and SFX cue hits into editable clips.
 */
export function normalizeTimelineForTake(take, liveCues = null) {
  const dur = Math.max(0.1, roundSec(take?.durationSec || 1));
  const raw = take?.timeline && typeof take.timeline === "object" ? take.timeline : null;

  let voiceClips = Array.isArray(raw?.voiceClips) && raw.voiceClips.length
    ? raw.voiceClips.map((c, idx) => {
        const s0 = clampNum(c.sourceStartSec, 0, Math.max(0, dur - 0.05), 0);
        const s1 = clampNum(c.sourceEndSec, s0 + 0.05, dur, dur);
        return {
          id: String(c.id || `vc_${idx + 1}`),
          sourceStartSec: roundSec(s0),
          sourceEndSec: roundSec(s1),
          timelineStartSec: roundSec(clampNum(c.timelineStartSec, 0, 3600, 0)),
          fadeInSec: roundSec(clampNum(c.fadeInSec, 0, 5, 0.02)),
          fadeOutSec: roundSec(clampNum(c.fadeOutSec, 0, 5, 0.03)),
          gain: +clampNum(c.gain, 0, 2.5, 1).toFixed(2),
          speed: +clampNum(c.speed, 0.5, 2.0, 1).toFixed(2),
          muted: Boolean(c.muted),
          label: String(c.label || `گفتار ${idx + 1}`).slice(0, 60),
        };
      })
    : [
        {
          id: "vc_1",
          sourceStartSec: roundSec(clampNum(take?.trimIn, 0, Math.max(0, dur - 0.05), 0)),
          sourceEndSec: roundSec(clampNum(take?.trimOut != null ? take.trimOut : dur, 0.05, dur, dur)),
          timelineStartSec: 0,
          fadeInSec: 0.02,
          fadeOutSec: 0.03,
          gain: 1,
          speed: 1,
          muted: false,
          label: "صدای اصلی",
        },
      ];

  let bgmClips = [];
  if (Array.isArray(raw?.bgmClips)) {
    bgmClips = raw.bgmClips.map((b, idx) => ({
      id: String(b.id || `bgm_${idx + 1}`),
      trackId: String(b.trackId || "bgm-podcast-warm"),
      assetId: b.assetId ? String(b.assetId) : null,
      label: String(b.label || "موزیک پس‌زمینه").slice(0, 64),
      timelineStartSec: roundSec(clampNum(b.timelineStartSec, 0, 3600, 0)),
      durationSec: roundSec(clampNum(b.durationSec, 0.2, 3600, dur)),
      sourceOffsetSec: roundSec(clampNum(b.sourceOffsetSec, 0, 3600, 0)),
      fadeInSec: roundSec(clampNum(b.fadeInSec, 0, 8, 1.2)),
      fadeOutSec: roundSec(clampNum(b.fadeOutSec, 0, 8, 1.4)),
      volume: +clampNum(b.volume, 0, 1.5, 0.25).toFixed(2),
      ducking: +clampNum(b.ducking, 0, 0.9, 0.55).toFixed(2),
      muted: Boolean(b.muted),
    }));
  } else if (liveCues && Array.isArray(liveCues.bgmSpans)) {
    bgmClips = liveCues.bgmSpans
      .filter((sp) => (Number(sp.endSec) || dur) - (Number(sp.startSec) || 0) >= 0.15)
      .map((sp, idx) => {
        const start = roundSec(clampNum(sp.startSec, 0, dur, 0));
        const end = roundSec(clampNum(sp.endSec != null ? sp.endSec : dur, start + 0.15, dur + 0.5, dur));
        return {
          id: String(sp.id || `bgm_live_${idx + 1}`),
          trackId: String(sp.trackId || "bgm-podcast-warm"),
          assetId: sp.assetId ? String(sp.assetId) : null,
          label: String(sp.label || "موزیک زنده").slice(0, 64),
          timelineStartSec: start,
          durationSec: roundSec(Math.max(0.2, end - start)),
          sourceOffsetSec: roundSec(clampNum(sp.sourceOffsetSec, 0, 3600, 0)),
          fadeInSec: roundSec(clampNum(sp.fadeInSec, 0, 6, 1.1)),
          fadeOutSec: roundSec(clampNum(sp.fadeOutSec, 0, 6, 1.3)),
          volume: +clampNum(sp.volume, 0, 1.5, 0.25).toFixed(2),
          ducking: +clampNum(sp.ducking, 0, 0.9, 0.55).toFixed(2),
          muted: false,
        };
      });
  }

  let sfxClips = [];
  if (Array.isArray(raw?.sfxClips)) {
    sfxClips = raw.sfxClips.map((s, idx) => ({
      id: String(s.id || `sfx_${idx + 1}`),
      sfxId: String(s.sfxId || "pop"),
      assetId: s.assetId ? String(s.assetId) : null,
      label: String(s.label || s.sfxId || "افکت").slice(0, 64),
      icon: String(s.icon || "✨").slice(0, 8),
      timelineStartSec: roundSec(clampNum(s.timelineStartSec, 0, 3600, 0)),
      durationSec: roundSec(clampNum(s.durationSec, 0.08, 30, 0.7)),
      volume: +clampNum(s.volume, 0, 1.5, 0.65).toFixed(2),
      muted: Boolean(s.muted),
    }));
  } else if (liveCues && Array.isArray(liveCues.sfxCues)) {
    sfxClips = liveCues.sfxCues.map((s, idx) => ({
      id: String(s.id || `sfx_live_${idx + 1}`),
      sfxId: String(s.sfxId || "pop"),
      assetId: s.assetId ? String(s.assetId) : null,
      label: String(s.label || s.sfxId || "افکت").slice(0, 64),
      icon: String(s.icon || "✨").slice(0, 8),
      timelineStartSec: roundSec(clampNum(s.t ?? s.timelineStartSec, 0, dur + 2, 0)),
      durationSec: roundSec(clampNum(s.durationSec, 0.08, 30, 0.7)),
      volume: +clampNum(s.volume, 0, 1.5, 0.65).toFixed(2),
      muted: false,
    }));
  }

  let imageClips = [];
  if (Array.isArray(raw?.imageClips)) {
    imageClips = raw.imageClips.map((img, idx) => ({
      id: String(img.id || `img_${idx + 1}`),
      assetId: img.assetId ? String(img.assetId) : null,
      filename: String(img.filename || img.imageFile || ""),
      url: String(img.url || ""),
      label: String(img.label || img.filename || img.imageFile || "تصویر").slice(0, 64),
      timelineStartSec: roundSec(clampNum(img.timelineStartSec, 0, 3600, 0)),
      durationSec: roundSec(clampNum(img.durationSec, 0.2, 600, 2.5)),
      position: String(img.position || "bottom_right"),
      scale: +clampNum(img.scale ?? (img.scalePct != null ? img.scalePct / 100 : 0.45), 0.15, 1.0, 0.45).toFixed(2),
      fadeInSec: roundSec(clampNum(img.fadeInSec, 0, 4, 0.3)),
      fadeOutSec: roundSec(clampNum(img.fadeOutSec, 0, 4, 0.4)),
      muted: Boolean(img.muted),
    }));
  }

  voiceClips.sort((a, b) => a.timelineStartSec - b.timelineStartSec);
  bgmClips.sort((a, b) => a.timelineStartSec - b.timelineStartSec);
  sfxClips.sort((a, b) => a.timelineStartSec - b.timelineStartSec);
  imageClips.sort((a, b) => a.timelineStartSec - b.timelineStartSec);

  const mixConfig = normalizeMixConfig(raw?.mixConfig);

  return {
    version: 1,
    voiceClips,
    bgmClips,
    sfxClips,
    imageClips,
    mixConfig,
  };
}

export const DEFAULT_MIX_CONFIG = {
  voiceBusGain: 1.05,
  voicePresenceBoost: true,
  bgmVocalCarveDb: -4.5,
  bgmMasterGain: 1.0,
  duckProfile: "smooth_podcast", // "smooth_podcast" | "fast_youtube" | "cinematic_slow"
  sfxMasterGain: 0.65,
  sfxDuckUnderVoice: 0.50,
  sfxSoftFilter: true,
};

export const NLE_DUCKING_PROFILES = {
  smooth_podcast: { attack: 24, release: 820, knee: 4 },
  fast_youtube: { attack: 14, release: 520, knee: 3.5 },
  cinematic_slow: { attack: 45, release: 1150, knee: 5 },
};

export function normalizeMixConfig(raw = null) {
  const src = raw && typeof raw === "object" ? raw : {};
  const prof = String(src.duckProfile || DEFAULT_MIX_CONFIG.duckProfile);
  return {
    voiceBusGain: +clampNum(src.voiceBusGain, 0.4, 1.8, DEFAULT_MIX_CONFIG.voiceBusGain).toFixed(2),
    voicePresenceBoost: src.voicePresenceBoost !== undefined ? Boolean(src.voicePresenceBoost) : DEFAULT_MIX_CONFIG.voicePresenceBoost,
    bgmVocalCarveDb: +clampNum(src.bgmVocalCarveDb, -9, 0, DEFAULT_MIX_CONFIG.bgmVocalCarveDb).toFixed(1),
    bgmMasterGain: +clampNum(src.bgmMasterGain, 0.1, 1.5, DEFAULT_MIX_CONFIG.bgmMasterGain).toFixed(2),
    duckProfile: NLE_DUCKING_PROFILES[prof] ? prof : "smooth_podcast",
    sfxMasterGain: +clampNum(src.sfxMasterGain, 0.1, 1.5, DEFAULT_MIX_CONFIG.sfxMasterGain).toFixed(2),
    sfxDuckUnderVoice: +clampNum(src.sfxDuckUnderVoice, 0, 0.9, DEFAULT_MIX_CONFIG.sfxDuckUnderVoice).toFixed(2),
    sfxSoftFilter: src.sfxSoftFilter !== undefined ? Boolean(src.sfxSoftFilter) : DEFAULT_MIX_CONFIG.sfxSoftFilter,
  };
}

export function getClipDurationSec(clip, trackType = "voice") {
  if (!clip) return 0;
  if (trackType === "voice") {
    const hasSource = clip.sourceEndSec != null;
    const srcSpan = hasSource
      ? Math.max(0.05, (Number(clip.sourceEndSec) || 0) - (Number(clip.sourceStartSec) || 0))
      : Math.max(0.05, Number(clip.durationSec) || 0.2);
    const spd = clampNum(clip.speed, 0.5, 2.0, 1);
    return Math.max(0.05, roundSec(srcSpan / spd));
  }
  return Math.max(0.08, roundSec(Number(clip.durationSec) || 0.2));
}

/**
 * Generates an optimal full-span BGM clip covering all active voice clips with smooth
 * entry/exit ramps and calibrated sidechain ducking.
 */
export function buildSmartBgmClipForTimeline(timeline, trackMeta = {}) {
  const voiceClips = (timeline?.voiceClips || []).filter((c) => !c.muted);
  let maxVoiceEnd = 2;
  voiceClips.forEach((c) => {
    const end = (Number(c.timelineStartSec) || 0) + getClipDurationSec(c, "voice");
    if (end > maxVoiceEnd) maxVoiceEnd = end;
  });
  const totalDur = roundSec(maxVoiceEnd + 0.35);
  return {
    id: `bgm_smart_${Date.now().toString(36)}`,
    trackId: String(trackMeta.trackId || "bgm-podcast-warm"),
    assetId: trackMeta.assetId ? String(trackMeta.assetId) : null,
    label: String(trackMeta.label || "موزیک هوشمند پس‌زمینه").slice(0, 64),
    timelineStartSec: 0,
    durationSec: Math.max(1.0, totalDur),
    sourceOffsetSec: 0,
    fadeInSec: roundSec(Math.min(1.4, totalDur * 0.25)),
    fadeOutSec: roundSec(Math.min(1.8, totalDur * 0.28)),
    volume: +clampNum(trackMeta.volume, 0.05, 1.0, 0.22).toFixed(2),
    ducking: +clampNum(trackMeta.ducking, 0.1, 0.9, 0.65).toFixed(2),
    muted: false,
  };
}

export function computeTimelineTotalDuration(timeline, fallbackSec = 0.5) {
  let maxEnd = Math.max(0.1, Number(fallbackSec) || 0.1);
  (timeline?.voiceClips || []).forEach((c) => {
    const end = (Number(c.timelineStartSec) || 0) + getClipDurationSec(c, "voice");
    if (end > maxEnd) maxEnd = end;
  });
  (timeline?.imageClips || []).forEach((img) => {
    const end = (Number(img.timelineStartSec) || 0) + getClipDurationSec(img, "image");
    if (end > maxEnd) maxEnd = end;
  });
  (timeline?.bgmClips || []).forEach((b) => {
    const end = (Number(b.timelineStartSec) || 0) + getClipDurationSec(b, "bgm");
    if (end > maxEnd) maxEnd = end;
  });
  (timeline?.sfxClips || []).forEach((s) => {
    const end = (Number(s.timelineStartSec) || 0) + getClipDurationSec(s, "sfx");
    if (end > maxEnd) maxEnd = end;
  });
  return roundSec(maxEnd);
}

/**
 * Collects all magnetic snap candidate points across all tracks (clip starts, clip ends,
 * playhead, In/Out range points, markers, 0, and total duration).
 */
export function collectTimelineSnapPoints(timeline, currentPlayhead = 0, { inSec = null, outSec = null, markers = [] } = {}) {
  const pts = new Set();
  pts.add(0);
  if (Number.isFinite(currentPlayhead) && currentPlayhead >= 0) pts.add(roundSec(currentPlayhead));
  if (inSec != null && Number.isFinite(Number(inSec))) pts.add(roundSec(inSec));
  if (outSec != null && Number.isFinite(Number(outSec))) pts.add(roundSec(outSec));
  (markers || []).forEach((m) => {
    const t = Number(m?.t ?? m);
    if (Number.isFinite(t) && t >= 0) pts.add(roundSec(t));
  });

  const trackDefs = [
    { key: "voiceClips", type: "voice" },
    { key: "imageClips", type: "image" },
    { key: "bgmClips", type: "bgm" },
    { key: "sfxClips", type: "sfx" },
  ];

  for (const { key, type } of trackDefs) {
    for (const c of (timeline?.[key] || [])) {
      const s = roundSec(c.timelineStartSec || 0);
      const d = getClipDurationSec(c, type);
      pts.add(s);
      pts.add(roundSec(s + d));
    }
  }

  return Array.from(pts).filter((n) => Number.isFinite(n)).sort((a, b) => a - b);
}

/**
 * Snaps timeSec to the closest snap point if within thresholdSec (default ~0.14s).
 */
export function findMagneticSnapTime(timeSec, snapPoints = [], thresholdSec = 0.14) {
  const t = roundSec(timeSec);
  let closestDist = Infinity;
  let bestPoint = null;
  for (const pt of snapPoints) {
    const d = Math.abs(t - pt);
    if (d <= thresholdSec && d < closestDist) {
      closestDist = d;
      bestPoint = pt;
    }
  }
  if (bestPoint != null) {
    return { timeSec: roundSec(bestPoint), didSnap: true, snapPoint: roundSec(bestPoint) };
  }
  return { timeSec: t, didSnap: false, snapPoint: null };
}

/**
 * Premiere-style Collision Prevention & Magnetic Snap for clip movement:
 * Prevents clips on the same track from overlapping, intersecting, or collapsing into each other.
 * Clamps proposedStartSec strictly between the predecessor clip's end and the successor clip's start,
 * while automatically snapping to nearby magnetic points.
 */
export function resolveNonOverlappingMove(
  clips = [],
  clipId,
  proposedStartSec,
  durationSec = null,
  trackType = "voice",
  options = {},
) {
  if (typeof durationSec === "object" && durationSec !== null) {
    options = durationSec;
    durationSec = null;
  }
  if (typeof trackType === "object" && trackType !== null) {
    options = trackType;
    trackType = "voice";
  }
  const { snapPoints = [], snapThreshold = 0.14, minGap = 0 } = options || {};

  const currClip = (clips || []).find((c) => c.id === clipId);
  const dur = Math.max(0.1, Number(durationSec) || (currClip ? getClipDurationSec(currClip, trackType) : 0.1));
  const others = (clips || []).filter((c) => c.id !== clipId).sort((a, b) => a.timelineStartSec - b.timelineStartSec);

  let minAllowed = 0;
  let maxAllowed = 3600;

  if (currClip) {
    const origStart = Number(currClip.timelineStartSec) || 0;
    const origEnd = roundSec(origStart + dur);
    for (const c of others) {
      const cStart = Number(c.timelineStartSec) || 0;
      const cDur = getClipDurationSec(c, trackType);
      const cEnd = roundSec(cStart + cDur);
      if (cEnd <= origStart + 0.01) {
        if (cEnd > minAllowed) minAllowed = roundSec(cEnd + minGap);
      }
      if (cStart >= origEnd - 0.01) {
        if (cStart < maxAllowed) maxAllowed = roundSec(cStart - minGap);
      }
    }
  } else {
    for (const c of others) {
      const cStart = Number(c.timelineStartSec) || 0;
      const cDur = getClipDurationSec(c, trackType);
      const cEnd = roundSec(cStart + cDur);
      if (cEnd <= proposedStartSec + 0.01) {
        if (cEnd > minAllowed) minAllowed = roundSec(cEnd + minGap);
      } else if (cStart >= proposedStartSec + dur - 0.01) {
        if (cStart < maxAllowed) maxAllowed = roundSec(cStart - minGap);
      }
    }
  }

  let targetStart = roundSec(Math.max(minAllowed, Math.min(Math.max(minAllowed, maxAllowed - dur), proposedStartSec)));
  let snappedGuide = null;

  if (snapPoints && snapPoints.length) {
    // Check left edge magnetic snap
    const snapL = findMagneticSnapTime(targetStart, snapPoints, snapThreshold);
    if (snapL.didSnap && snapL.timeSec >= minAllowed && snapL.timeSec + dur <= maxAllowed) {
      targetStart = snapL.timeSec;
      snappedGuide = snapL.timeSec;
    } else {
      // Check right edge magnetic snap
      const targetEnd = roundSec(targetStart + dur);
      const snapR = findMagneticSnapTime(targetEnd, snapPoints, snapThreshold);
      if (snapR.didSnap && (snapR.timeSec - dur) >= minAllowed && snapR.timeSec <= maxAllowed) {
        targetStart = roundSec(snapR.timeSec - dur);
        snappedGuide = snapR.timeSec;
      }
    }
  }

  return {
    timelineStartSec: roundSec(Math.max(0, targetStart)),
    snappedGuide,
    minAllowed,
    maxAllowed,
  };
}

/**
 * Collision Prevention & Magnetic Snap for clip trimming (start handle or end handle).
 */
export function resolveNonOverlappingTrim(
  clips = [],
  clipId,
  edge = "start",
  proposedSec,
  trackType = "voice",
  options = {},
) {
  if (typeof trackType === "object" && trackType !== null) {
    options = trackType;
    trackType = "voice";
  }
  const { snapPoints = [], snapThreshold = 0.14 } = options || {};

  const current = (clips || []).find((c) => c.id === clipId);
  if (!current) {
    return {
      resolvedSec: roundSec(proposedSec),
      timelineStartSec: roundSec(proposedSec),
      durationSec: 1.0,
      snappedGuide: null,
    };
  }

  const isStart = edge === "start" || edge === "left";
  const others = (clips || []).filter((c) => c.id !== clipId).sort((a, b) => a.timelineStartSec - b.timelineStartSec);
  let minAllowed = 0;
  let maxAllowed = 3600;
  const curStart = Number(current.timelineStartSec) || 0;
  const curDur = getClipDurationSec(current, trackType);
  const curEnd = roundSec(curStart + curDur);

  for (const c of others) {
    const cStart = Number(c.timelineStartSec) || 0;
    const cDur = getClipDurationSec(c, trackType);
    const cEnd = roundSec(cStart + cDur);
    if (cEnd <= curStart + 0.001 && cEnd > minAllowed) minAllowed = cEnd;
    if (cStart >= curEnd - 0.001 && cStart < maxAllowed) maxAllowed = cStart;
  }

  let val = roundSec(proposedSec);
  let snappedGuide = null;
  if (snapPoints && snapPoints.length) {
    const snap = findMagneticSnapTime(val, snapPoints, snapThreshold);
    if (snap.didSnap) {
      val = snap.timeSec;
      snappedGuide = snap.timeSec;
    }
  }

  let timelineStartSec = curStart;
  let durationSec = curDur;

  if (isStart) {
    val = roundSec(Math.max(minAllowed, Math.min(curEnd - 0.18, val)));
    timelineStartSec = val;
    durationSec = roundSec(curEnd - val);
  } else {
    val = roundSec(Math.max(curStart + 0.18, Math.min(maxAllowed, val)));
    timelineStartSec = curStart;
    durationSec = roundSec(val - curStart);
  }

  return {
    resolvedSec: val,
    timelineStartSec,
    durationSec,
    snappedGuide,
    minAllowed,
    maxAllowed,
  };
}

/**
 * Razor-Blade split (Kdenlive [C] tool): splits any clip spanning `timeSec` into two independent clips.
 */
export function splitClipAtTime(clips = [], timeSec, trackType = "voice", makeId = null) {
  const t = roundSec(timeSec);
  const newId = makeId || ((base, suffix) => `${base}_${suffix}_${Math.round(t * 100)}`);
  let didSplit = false;
  const out = [];

  for (const clip of clips) {
    const start = roundSec(clip.timelineStartSec);
    const dur = getClipDurationSec(clip, trackType);
    const end = roundSec(start + dur);

    if (!didSplit && trackType !== "sfx" && t > start + 0.08 && t < end - 0.08) {
      didSplit = true;
      const leftOffset = roundSec(t - start);
      if (trackType === "voice") {
        const spd = clampNum(clip.speed, 0.5, 2.0, 1);
        const splitSource = roundSec(clip.sourceStartSec + leftOffset * spd);
        out.push({
          ...clip,
          id: newId(clip.id, "a"),
          sourceEndSec: splitSource,
          fadeOutSec: Math.min(clip.fadeOutSec || 0.02, 0.02),
        });
        out.push({
          ...clip,
          id: newId(clip.id, "b"),
          sourceStartSec: splitSource,
          timelineStartSec: t,
          fadeInSec: Math.min(clip.fadeInSec || 0.02, 0.02),
        });
      } else {
        // BGM clip split
        const leftFadeOut = Math.min(Number(clip.fadeOutSec) || 0.08, roundSec(leftOffset * 0.45), 0.12);
        const rightDur = roundSec(dur - leftOffset);
        const rightFadeIn = Math.min(Number(clip.fadeInSec) || 0.08, roundSec(rightDur * 0.45), 0.12);
        out.push({
          ...clip,
          id: newId(clip.id, "a"),
          durationSec: leftOffset,
          fadeOutSec: leftFadeOut,
        });
        out.push({
          ...clip,
          id: newId(clip.id, "b"),
          timelineStartSec: t,
          durationSec: rightDur,
          sourceOffsetSec: roundSec((Number(clip.sourceOffsetSec) || 0) + leftOffset),
          fadeInSec: rightFadeIn,
        });
      }
    } else {
      out.push({ ...clip });
    }
  }

  out.sort((a, b) => a.timelineStartSec - b.timelineStartSec);
  return { clips: out, didSplit };
}

/**
 * Cuts/excises an arbitrary [rangeStartSec .. rangeEndSec] span from a track's clips in one step.
 * When `ripple` is true, pulls all clips after `rangeEndSec` earlier by the excised span.
 */
export function cutRangeFromTimeline(clips = [], rangeStartSec, rangeEndSec, trackType = "voice", { ripple = true } = {}) {
  const r0 = roundSec(Math.max(0, Number(rangeStartSec) || 0));
  const r1 = roundSec(Math.max(r0 + 0.05, Number(rangeEndSec) || r0 + 0.05));
  const span = roundSec(r1 - r0);
  if (!Array.isArray(clips) || !clips.length || span < 0.05) {
    return { clips: (clips || []).map((c) => ({ ...c })), didCut: false, removedSec: 0 };
  }

  // Step 1: Split at r0 and r1 if they fall inside any clip
  const split1 = splitClipAtTime(clips, r0, trackType, (b, s) => `${b}_cutL_${s}`);
  const split2 = splitClipAtTime(split1.clips, r1, trackType, (b, s) => `${b}_cutR_${s}`);

  let didCut = false;
  const kept = [];

  for (const clip of split2.clips) {
    const cStart = roundSec(clip.timelineStartSec);
    const cDur = getClipDurationSec(clip, trackType);
    const cEnd = roundSec(cStart + cDur);

    // Completely inside [r0, r1] (with 25ms tolerance) -> drop
    if (cStart >= r0 - 0.025 && cEnd <= r1 + 0.025) {
      didCut = true;
      continue;
    }

    // Overlaps left side of range
    if (trackType !== "sfx" && cStart < r0 && cEnd > r0 + 0.04 && cEnd <= r1 + 0.025) {
      const keepDur = roundSec(r0 - cStart);
      if (keepDur >= 0.08) {
        didCut = true;
        if (trackType === "voice") {
          const spd = clampNum(clip.speed, 0.5, 2.0, 1);
          kept.push({ ...clip, sourceEndSec: roundSec(clip.sourceStartSec + keepDur * spd) });
        } else {
          kept.push({ ...clip, durationSec: keepDur });
        }
      }
      continue;
    }

    // Overlaps right side of range
    if (trackType !== "sfx" && cStart >= r0 - 0.025 && cStart < r1 - 0.04 && cEnd > r1) {
      const trimLeft = roundSec(r1 - cStart);
      const keepDur = roundSec(cEnd - r1);
      if (keepDur >= 0.08) {
        didCut = true;
        if (trackType === "voice") {
          const spd = clampNum(clip.speed, 0.5, 2.0, 1);
          kept.push({
            ...clip,
            timelineStartSec: ripple ? r0 : r1,
            sourceStartSec: roundSec(clip.sourceStartSec + trimLeft * spd),
          });
        } else {
          kept.push({
            ...clip,
            timelineStartSec: ripple ? r0 : r1,
            durationSec: keepDur,
            sourceOffsetSec: roundSec((Number(clip.sourceOffsetSec) || 0) + trimLeft),
          });
        }
      }
      continue;
    }

    // Completely after r1
    if (ripple && cStart >= r1 - 0.025) {
      kept.push({
        ...clip,
        timelineStartSec: roundSec(Math.max(0, cStart - span)),
      });
    } else {
      kept.push({ ...clip });
    }
  }

  kept.sort((a, b) => a.timelineStartSec - b.timelineStartSec);
  return {
    clips: kept,
    didCut,
    removedSec: didCut ? span : 0,
  };
}

/**
 * Deletes a clip by ID; when ripple=true, pulls subsequent clips earlier cleanly to close gaps.
 */
export function deleteClipFromList(clips = [], clipId, trackType = "voice", { ripple = false } = {}) {
  const idx = clips.findIndex((c) => c.id === clipId);
  if (idx === -1) return clips.map((c) => ({ ...c }));
  const removed = clips[idx];
  const removedDur = getClipDurationSec(removed, trackType);
  const removedStart = Number(removed.timelineStartSec) || 0;

  return clips
    .filter((c) => c.id !== clipId)
    .map((c) => {
      if (!ripple || (Number(c.timelineStartSec) || 0) <= removedStart) return { ...c };
      return {
        ...c,
        timelineStartSec: roundSec(Math.max(0, (Number(c.timelineStartSec) || 0) - removedDur)),
      };
    });
}

/**
 * Computes normalized fade envelope gain [0..1] for any clip at timeline time `timeSec`.
 */
export function computeClipEnvelopeGain(clip, timeSec, trackType = "bgm") {
  if (!clip || clip.muted) return 0;
  const start = Number(clip.timelineStartSec) || 0;
  const dur = getClipDurationSec(clip, trackType);
  const local = Number(timeSec) - start;
  if (local < 0 || local > dur) return 0;

  let env = 1;
  const fIn = Math.max(0, Math.min(dur * 0.85, Number(clip.fadeInSec) || 0));
  const fOut = Math.max(0, Math.min(dur * 0.85, Number(clip.fadeOutSec) || 0));

  if (fIn > 0.005 && local < fIn) {
    // Smooth cosine S-curve fade-in
    env *= Math.sin((local / fIn) * (Math.PI / 2));
  }
  if (fOut > 0.005 && local > dur - fOut) {
    const rem = Math.max(0, dur - local);
    env *= Math.sin((rem / fOut) * (Math.PI / 2));
  }
  const baseVol = trackType === "voice" ? (Number(clip.gain) ?? 1) : (Number(clip.volume) ?? 0.25);
  return +Math.max(0, Math.min(2.5, env * baseVol)).toFixed(4);
}

/**
 * Pure FFmpeg CLI argument builder for non-destructive Kdenlive-style multi-track mixdown
 * with Broadcast 3-Bus Smart Audio Mixing:
 * - Track V1/A1 (Speaker Lead Bus): Cut/moved voice segments with Voice-First Presence EQ & EBU R128 mastering
 * - Track A2 (BGM Bed Bus): Looped BGM segments with Vocal-Pocket EQ Carve (1850Hz), Fade-In/Out, and Fast-Attack/Smooth-Release Sidechain Ducking
 * - Track A3 (SFX Accent Bus): Timestamped SFX hits with Harshness Tamer (2.2kHz dip + soft compressor) and Sidechain Voice-Priority Ducking
 */
export function buildNleMixFfmpegArgs({
  baseFile,
  timeline,
  bgmSources = {},
  sfxSources = {},
  imageSources = {},
  outputFile,
  includeVideo = false,
  hasBaseAudio = true,
  width = 1280,
  height = 720,
  normalizeAudio = true,
  voicePolishFilter = "",
  mixConfig = null,
  takeDurationSec = null,
}) {
  const estBaseDur = Math.max(1, roundSec(Number(takeDurationSec) || computeTimelineTotalDuration(timeline, 1)));
  const normTl = normalizeTimelineForTake({ durationSec: estBaseDur, timeline }, null);
  const mCfg = normalizeMixConfig(mixConfig || normTl.mixConfig);
  const duckProf = NLE_DUCKING_PROFILES[mCfg.duckProfile] || NLE_DUCKING_PROFILES.smooth_podcast;

  const activeVoice = normTl.voiceClips.filter((c) => !c.muted && getClipDurationSec(c, "voice") >= 0.05);
  const activeBgm = normTl.bgmClips.filter((b) => {
    const key = b.assetId ? `asset:${b.assetId}` : `track:${b.trackId}`;
    return !b.muted && Boolean(bgmSources[key] || bgmSources[b.trackId] || bgmSources[b.assetId]);
  });
  const activeSfx = normTl.sfxClips.filter((s) => {
    const key = s.assetId ? `asset:${s.assetId}` : `sfx:${s.sfxId}`;
    return !s.muted && Boolean(sfxSources[key] || sfxSources[s.sfxId] || sfxSources[s.assetId]);
  });
  const activeImages = (normTl.imageClips || []).filter((img) => {
    const fn = img.filename || img.url;
    const key = img.assetId ? `asset:${img.assetId}` : fn;
    return !img.muted && Boolean(imageSources[key] || imageSources[fn] || imageSources[img.filename] || imageSources[img.url]);
  });

  const totalDur = Math.max(0.2, computeTimelineTotalDuration({
    voiceClips: activeVoice.length ? activeVoice : normTl.voiceClips,
    bgmClips: activeBgm,
    sfxClips: activeSfx,
    imageClips: activeImages,
  }, 0.5));

  const args = ["-y", "-i", baseFile];
  let nextInputIdx = 1;

  const bgmInputs = activeBgm.map((b) => {
    const filePath = bgmSources[b.assetId ? `asset:${b.assetId}` : `track:${b.trackId}`]
      || bgmSources[b.trackId]
      || bgmSources[b.assetId];
    args.push("-stream_loop", "-1", "-i", filePath);
    const idx = nextInputIdx;
    nextInputIdx += 1;
    return { clip: b, inputIdx: idx };
  });

  const sfxInputs = activeSfx.map((s) => {
    const filePath = sfxSources[s.assetId ? `asset:${s.assetId}` : `sfx:${s.sfxId}`]
      || sfxSources[s.sfxId]
      || sfxSources[s.assetId];
    args.push("-i", filePath);
    const idx = nextInputIdx;
    nextInputIdx += 1;
    return { clip: s, inputIdx: idx };
  });

  const imageInputs = activeImages.map((img) => {
    const filePath = imageSources[img.assetId ? `asset:${img.assetId}` : (img.filename || img.url)]
      || imageSources[img.filename]
      || imageSources[img.url];
    args.push("-loop", "1", "-t", totalDur.toFixed(3), "-i", filePath);
    const idx = nextInputIdx;
    nextInputIdx += 1;
    return { clip: img, inputIdx: idx };
  });

  const filterParts = [];

  // 1) Video Track V1 (Speaker video) + V2 (Image overlays with position & fade)
  if (includeVideo) {
    filterParts.push(`color=c=#0B0E14:s=${width}x${height}:r=30:d=${totalDur.toFixed(3)},format=yuv420p,setsar=1[vcanvas]`);
    let curV = "[vcanvas]";
    if (activeVoice.length) {
      activeVoice.forEach((c, i) => {
        const dur = getClipDurationSec(c, "voice");
        const spd = clampNum(c.speed, 0.5, 2.0, 1);
        const tlStart = Math.max(0, Number(c.timelineStartSec) || 0);
        const tlEnd = tlStart + dur;
        const vClipLabel = `[vc${i}]`;
        const nextOverlay = `[vov${i}]`;
        const ptsExpr = Math.abs(spd - 1) > 0.01
          ? `(PTS-STARTPTS)/${spd.toFixed(3)}+${tlStart.toFixed(3)}/TB`
          : `PTS-STARTPTS+${tlStart.toFixed(3)}/TB`;
        filterParts.push(
          `[0:v]trim=start=${c.sourceStartSec.toFixed(3)}:end=${c.sourceEndSec.toFixed(3)},setpts=${ptsExpr},scale=${width}:${height}:force_original_aspect_ratio=decrease,pad=${width}:${height}:(ow-iw)/2:(oh-ih)/2:color=#0B0E14,fps=30,format=yuv420p,setsar=1${vClipLabel}`,
        );
        filterParts.push(
          `${curV}${vClipLabel}overlay=0:0:enable='between(t,${tlStart.toFixed(3)},${tlEnd.toFixed(3)})':eof_action=pass${nextOverlay}`,
        );
        curV = nextOverlay;
      });
    }

    if (imageInputs.length > 0) {
      imageInputs.forEach(({ clip: img, inputIdx }, idx) => {
        const tlStart = Math.max(0, Number(img.timelineStartSec) || 0);
        const dur = Math.max(0.2, Number(img.durationSec) || 2.5);
        const tlEnd = tlStart + dur;
        const fIn = Math.min(dur * 0.45, Math.max(0, Number(img.fadeInSec) || 0.3));
        const fOut = Math.min(dur * 0.45, Math.max(0, Number(img.fadeOutSec) || 0.4));
        const scale = Math.max(0.15, Math.min(1.0, Number(img.scale) || 0.45));
        const targetW = Math.round(width * scale);
        const imgLabel = `[img_ov_${idx}]`;
        const nextV = idx === imageInputs.length - 1 ? "[outv]" : `[v_img_ov_${idx}]`;

        let overlayPos = "x=W-w-36:y=H-h-36";
        if (img.position === "center") overlayPos = "x=(W-w)/2:y=(H-h)/2";
        else if (img.position === "bottom_left") overlayPos = "x=36:y=H-h-36";
        else if (img.position === "top_right") overlayPos = "x=W-w-36:y=36";
        else if (img.position === "top_left") overlayPos = "x=36:y=36";
        else if (img.position === "fullscreen") overlayPos = "x=(W-w)/2:y=(H-h)/2";

        let imgChain = `[${inputIdx}:v]trim=0:${dur.toFixed(3)},setpts=PTS-STARTPTS+${tlStart.toFixed(3)}/TB,scale=${targetW}:-1,format=yuva420p`;
        if (fIn > 0.01) imgChain += `,fade=t=in:st=${tlStart.toFixed(3)}:d=${fIn.toFixed(3)}:alpha=1`;
        if (fOut > 0.01) imgChain += `,fade=t=out:st=${Math.max(tlStart, tlEnd - fOut).toFixed(3)}:d=${fOut.toFixed(3)}:alpha=1`;
        imgChain += imgLabel;
        filterParts.push(imgChain);

        filterParts.push(
          `${curV}${imgLabel}overlay=${overlayPos}:enable='between(t,${tlStart.toFixed(3)},${tlEnd.toFixed(3)})':eof_action=pass${nextV}`,
        );
        curV = nextV;
      });
    } else {
      if (curV === "[vcanvas]") {
        filterParts.push("[vcanvas]copy[outv]");
      } else {
        filterParts.push(`${curV}copy[outv]`);
      }
    }
  }

  // 2) Base finite silence bus (anchors amix duration=first to exact totalDur)
  filterParts.push(`anullsrc=r=48000:cl=stereo:d=${totalDur.toFixed(3)},asetpts=PTS-STARTPTS[vsil]`);

  // 3) Voice Bus (Track A1 — Lead Anchor of the Mix)
  const voiceLabels = [];
  if (hasBaseAudio && activeVoice.length) {
    activeVoice.forEach((c, i) => {
      const dur = getClipDurationSec(c, "voice");
      const spd = clampNum(c.speed, 0.5, 2.0, 1);
      const delayMs = Math.max(0, Math.round((Number(c.timelineStartSec) || 0) * 1000));
      let chain = `[0:a]atrim=start=${c.sourceStartSec.toFixed(3)}:end=${c.sourceEndSec.toFixed(3)},asetpts=PTS-STARTPTS`;
      if (Math.abs(spd - 1) > 0.01) {
        chain += `,atempo=${spd.toFixed(3)}`;
      }
      chain += `,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo`;
      const clipGain = (Number(c.gain) || 1) * mCfg.voiceBusGain;
      if (Math.abs(clipGain - 1) > 0.01) {
        chain += `,volume=${clipGain.toFixed(3)}`;
      }
      const fIn = Math.min(dur * 0.4, Number(c.fadeInSec) || 0);
      const fOut = Math.min(dur * 0.4, Number(c.fadeOutSec) || 0);
      if (fIn > 0.005) chain += `,afade=t=in:st=0:d=${fIn.toFixed(3)}:curve=qsin`;
      if (fOut > 0.005) chain += `,afade=t=out:st=${Math.max(0, dur - fOut).toFixed(3)}:d=${fOut.toFixed(3)}:curve=qsin`;
      if (delayMs > 0) chain += `,adelay=${delayMs}|${delayMs}`;
      chain += `,apad=whole_dur=${totalDur.toFixed(3)},atrim=0:${totalDur.toFixed(3)}[va${i}]`;
      filterParts.push(chain);
      voiceLabels.push(`[va${i}]`);
    });
  }

  const hasVoiceAudio = voiceLabels.length > 0;
  let voiceAlreadyNormalized = false;
  if (hasVoiceAudio) {
    const cleanPolish = String(voicePolishFilter || "").trim().replace(/^,+|,+$/g, "");
    let voiceDspChain = cleanPolish;
    if (!voiceDspChain && mCfg.voicePresenceBoost && (bgmInputs.length > 0 || sfxInputs.length > 0)) {
      // Gentle broadcast presence clarity when mixing raw voice over BGM/SFX so voice always leads
      voiceDspChain = "highpass=f=80,equalizer=f=2200:t=q:w=1.25:g=1.8,acompressor=threshold=-19dB:ratio=2.6:attack=8:release=120:makeup=1.4";
    }
    if (normalizeAudio && (bgmInputs.length > 0 || sfxInputs.length > 0)) {
      // Voice-First Normalization: normalize speaker voice BEFORE adding BGM/SFX so SFX/BGM peaks never pull down voice loudness!
      if (!voiceDspChain.includes("loudnorm")) {
        voiceDspChain = [voiceDspChain, "alimiter=limit=0.95,loudnorm=I=-16:TP=-1.5:LRA=11"].filter(Boolean).join(",");
      }
    }
    voiceAlreadyNormalized = voiceDspChain.includes("loudnorm");

    const rawVoiceLabel = "[voice_raw]";
    if (voiceLabels.length === 1) {
      filterParts.push(`${voiceLabels[0]}acopy${rawVoiceLabel}`);
    } else {
      filterParts.push(`${voiceLabels.join("")}amix=inputs=${voiceLabels.length}:duration=first:dropout_transition=0:normalize=0${rawVoiceLabel}`);
    }
    if (voiceDspChain) {
      filterParts.push(`[voice_raw]${voiceDspChain},aresample=48000,aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo[voice_bus]`);
    } else {
      filterParts.push(`[voice_raw]aresample=48000,aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo[voice_bus]`);
    }
  }

  // 4) BGM Bus (Track A2) with Vocal-Pocket EQ Carve (1850Hz), Smooth Fade-In / Fade-Out & Broadcast Sidechain Ducking
  const bgmLabels = [];
  let maxDucking = 0;
  bgmInputs.forEach(({ clip, inputIdx }, i) => {
    const dur = getClipDurationSec(clip, "bgm");
    const offset = Math.max(0, Number(clip.sourceOffsetSec) || 0);
    const delayMs = Math.max(0, Math.round((Number(clip.timelineStartSec) || 0) * 1000));
    const fIn = Math.min(dur * 0.85, Math.max(0, Number(clip.fadeInSec) || 0));
    const fOut = Math.min(dur * 0.85, Math.max(0, Number(clip.fadeOutSec) || 0));
    const vol = Math.max(0, Math.min(1.5, (Number(clip.volume) ?? 0.25) * mCfg.bgmMasterGain));
    if ((Number(clip.ducking) || 0) > maxDucking) maxDucking = Number(clip.ducking) || 0;

    let chain = `[${inputIdx}:a]atrim=start=${offset.toFixed(3)}:end=${(offset + dur).toFixed(3)},asetpts=PTS-STARTPTS,aresample=48000,aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,volume=${vol.toFixed(3)}`;
    if (fIn > 0.01) chain += `,afade=t=in:st=0:d=${fIn.toFixed(3)}:curve=qsin`;
    if (fOut > 0.01) chain += `,afade=t=out:st=${Math.max(0, dur - fOut).toFixed(3)}:d=${fOut.toFixed(3)}:curve=qsin`;
    if (delayMs > 0) chain += `,adelay=${delayMs}|${delayMs}`;
    chain += `,apad=whole_dur=${totalDur.toFixed(3)},atrim=0:${totalDur.toFixed(3)},aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo[bgm${i}]`;
    filterParts.push(chain);
    bgmLabels.push(`[bgm${i}]`);
  });

  // 5) SFX Bus (Track A3) with Harshness Tamer & Sidechain Voice-Priority Ducking
  const sfxLabels = [];
  sfxInputs.forEach(({ clip, inputIdx }, i) => {
    const delayMs = Math.max(0, Math.round((Number(clip.timelineStartSec) || 0) * 1000));
    const vol = Math.max(0, Math.min(1.5, (Number(clip.volume) ?? 0.65) * mCfg.sfxMasterGain));
    let chain = `[${inputIdx}:a]aresample=48000,aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,volume=${vol.toFixed(3)}`;
    if (delayMs > 0) chain += `,adelay=${delayMs}|${delayMs}`;
    chain += `,apad=whole_dur=${totalDur.toFixed(3)},atrim=0:${totalDur.toFixed(3)},aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo[sfx${i}]`;
    filterParts.push(chain);
    sfxLabels.push(`[sfx${i}]`);
  });

  const wantBgmDuck = hasVoiceAudio && bgmLabels.length > 0 && maxDucking >= 0.08;
  const wantSfxDuck = hasVoiceAudio && sfxLabels.length > 0 && mCfg.sfxDuckUnderVoice >= 0.08;

  if (hasVoiceAudio) {
    if (wantBgmDuck && wantSfxDuck) {
      filterParts.push("[voice_bus]asplit=3[voice_mix][voice_sc_bgm][voice_sc_sfx]");
    } else if (wantBgmDuck) {
      filterParts.push("[voice_bus]asplit=2[voice_mix][voice_sc_bgm]");
    } else if (wantSfxDuck) {
      filterParts.push("[voice_bus]asplit=2[voice_mix][voice_sc_sfx]");
    } else {
      filterParts.push("[voice_bus]acopy[voice_mix]");
    }
  }

  let bgmFinalLabel = null;
  if (bgmLabels.length > 0) {
    if (bgmLabels.length === 1) {
      filterParts.push(`${bgmLabels[0]}acopy[bgm_sum]`);
    } else {
      filterParts.push(`${bgmLabels.join("")}amix=inputs=${bgmLabels.length}:duration=first:dropout_transition=0:normalize=0[bgm_sum]`);
    }
    // Apply BGM Vocal-Pocket EQ Carving (dipping 1850Hz speech intelligibility band + cleaning sub rumble)
    let bgmEqChain = "highpass=f=65,lowpass=f=12500";
    if (hasVoiceAudio && mCfg.bgmVocalCarveDb <= -0.5) {
      bgmEqChain += `,equalizer=f=1850:t=q:w=1.15:g=${mCfg.bgmVocalCarveDb.toFixed(1)}`;
    }
    filterParts.push(`[bgm_sum]${bgmEqChain},aresample=48000,aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo[bgm_raw]`);

    if (wantBgmDuck) {
      const ratio = +(1.8 + maxDucking * 7.2).toFixed(2);
      const thresh = +(0.038 - maxDucking * 0.024).toFixed(4);
      filterParts.push(
        `[bgm_raw][voice_sc_bgm]sidechaincompress=threshold=${thresh}:ratio=${ratio}:attack=${duckProf.attack}:release=${duckProf.release}:knee=${duckProf.knee}:makeup=1[bgm_ducked]`,
      );
      bgmFinalLabel = "[bgm_ducked]";
    } else {
      bgmFinalLabel = "[bgm_raw]";
    }
  }

  let sfxFinalLabel = null;
  if (sfxLabels.length > 0) {
    if (sfxLabels.length === 1) {
      filterParts.push(`${sfxLabels[0]}acopy[sfx_sum]`);
    } else {
      filterParts.push(`${sfxLabels.join("")}amix=inputs=${sfxLabels.length}:duration=first:dropout_transition=0:normalize=0[sfx_sum]`);
    }
    if (mCfg.sfxSoftFilter) {
      filterParts.push(
        `[sfx_sum]highpass=f=45,lowpass=f=11500,equalizer=f=2200:t=q:w=1.35:g=-2.8,acompressor=threshold=-14dB:ratio=2.6:attack=4:release=90,aresample=48000,aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo[sfx_shaped]`,
      );
    } else {
      filterParts.push(`[sfx_sum]aresample=48000,aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo[sfx_shaped]`);
    }
    if (wantSfxDuck) {
      const sfxDuck = mCfg.sfxDuckUnderVoice;
      const sfxRatio = +(1.6 + sfxDuck * 5.4).toFixed(2);
      const sfxThresh = +(0.042 - sfxDuck * 0.024).toFixed(4);
      filterParts.push(
        `[sfx_shaped][voice_sc_sfx]sidechaincompress=threshold=${sfxThresh}:ratio=${sfxRatio}:attack=10:release=260:knee=3:makeup=1[sfx_final]`,
      );
      sfxFinalLabel = "[sfx_final]";
    } else {
      sfxFinalLabel = "[sfx_shaped]";
    }
  }

  // 6) Master Mixdown
  const masterInputs = ["[vsil]"];
  if (hasVoiceAudio) masterInputs.push("[voice_mix]");
  if (bgmFinalLabel) masterInputs.push(bgmFinalLabel);
  if (sfxFinalLabel) masterInputs.push(sfxFinalLabel);

  filterParts.push(`${masterInputs.join("")}amix=inputs=${masterInputs.length}:duration=first:dropout_transition=0:normalize=0[amix_raw]`);
  if (normalizeAudio && !voiceAlreadyNormalized) {
    filterParts.push("[amix_raw]alimiter=limit=0.95,loudnorm=I=-16:TP=-1.5:LRA=11[outa]");
  } else {
    filterParts.push("[amix_raw]alimiter=limit=0.96:attack=5:release=60[outa]");
  }

  args.push("-filter_complex", filterParts.join(";"));
  if (includeVideo) args.push("-map", "[outv]");
  args.push("-map", "[outa]");

  const outStr = String(outputFile || "");
  const dotIdx = outStr.lastIndexOf(".");
  const ext = dotIdx >= 0 ? outStr.slice(dotIdx).toLowerCase() : "";
  if (ext === ".wav") {
    args.push("-c:a", "pcm_s16le", outputFile);
  } else if (ext === ".mp4") {
    if (includeVideo) {
      args.push("-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", outputFile);
    } else {
      args.push("-c:a", "aac", "-b:a", "192k", outputFile);
    }
  } else {
    if (includeVideo) {
      args.push("-c:v", "libvpx", "-b:v", "2600k", "-deadline", "realtime", "-cpu-used", "4", "-c:a", "libopus", "-b:a", "128k", outputFile);
    } else {
      args.push("-c:a", "libopus", "-b:a", "128k", outputFile);
    }
  }

  return {
    args,
    totalDurationSec: totalDur,
    mixConfig: mCfg,
  };
}
