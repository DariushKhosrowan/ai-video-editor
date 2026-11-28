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
      volume: +clampNum(s.volume, 0, 1.5, 0.8).toFixed(2),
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
      volume: +clampNum(s.volume, 0, 1.5, 0.8).toFixed(2),
      muted: false,
    }));
  }

  voiceClips.sort((a, b) => a.timelineStartSec - b.timelineStartSec);
  bgmClips.sort((a, b) => a.timelineStartSec - b.timelineStartSec);
  sfxClips.sort((a, b) => a.timelineStartSec - b.timelineStartSec);

  return {
    version: 1,
    voiceClips,
    bgmClips,
    sfxClips,
  };
}

export function getClipDurationSec(clip, trackType = "voice") {
  if (!clip) return 0;
  if (trackType === "voice") {
    const srcSpan = Math.max(0.05, (Number(clip.sourceEndSec) || 0) - (Number(clip.sourceStartSec) || 0));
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
    volume: +clampNum(trackMeta.volume, 0.05, 1.0, 0.24).toFixed(2),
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
        const splitSource = roundSec(clip.sourceStartSec + leftOffset);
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
 * Pure FFmpeg CLI argument builder for non-destructive Kdenlive-style multi-track mixdown:
 * - Track V1/A1: Cut/moved voice/video segments
 * - Track A2: Looped BGM segments with Fade-In, Fade-Out, and Voice Sidechain Ducking
 * - Track A3: Timestamped Viral YouTuber SFX hits
 */
export function buildNleMixFfmpegArgs({
  baseFile,
  timeline,
  bgmSources = {},
  sfxSources = {},
  outputFile,
  includeVideo = false,
  hasBaseAudio = true,
  width = 1280,
  height = 720,
  normalizeAudio = true,
  voicePolishFilter = "",
}) {
  const normTl = normalizeTimelineForTake({ durationSec: 1, timeline }, null);
  const activeVoice = normTl.voiceClips.filter((c) => !c.muted && getClipDurationSec(c, "voice") >= 0.05);
  const activeBgm = normTl.bgmClips.filter((b) => {
    const key = b.assetId ? `asset:${b.assetId}` : `track:${b.trackId}`;
    return !b.muted && Boolean(bgmSources[key] || bgmSources[b.trackId] || bgmSources[b.assetId]);
  });
  const activeSfx = normTl.sfxClips.filter((s) => {
    const key = s.assetId ? `asset:${s.assetId}` : `sfx:${s.sfxId}`;
    return !s.muted && Boolean(sfxSources[key] || sfxSources[s.sfxId] || sfxSources[s.assetId]);
  });

  const totalDur = Math.max(0.2, computeTimelineTotalDuration({
    voiceClips: activeVoice.length ? activeVoice : normTl.voiceClips,
    bgmClips: activeBgm,
    sfxClips: activeSfx,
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

  const filterParts = [];

  // 1) Video Track V1
  if (includeVideo) {
    filterParts.push(`color=c=#0B0E14:s=${width}x${height}:r=30:d=${totalDur.toFixed(3)},format=yuv420p,setsar=1[vcanvas]`);
    if (activeVoice.length) {
      let curV = "[vcanvas]";
      activeVoice.forEach((c, i) => {
        const dur = getClipDurationSec(c, "voice");
        const spd = clampNum(c.speed, 0.5, 2.0, 1);
        const tlStart = Math.max(0, Number(c.timelineStartSec) || 0);
        const tlEnd = tlStart + dur;
        const vClipLabel = `[vc${i}]`;
        const nextOverlay = i === activeVoice.length - 1 ? "[outv]" : `[vov${i}]`;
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
    } else {
      filterParts.push("[vcanvas]copy[outv]");
    }
  }

  // 2) Base finite silence bus (anchors amix duration=first to exact totalDur)
  filterParts.push(`anullsrc=r=48000:cl=stereo:d=${totalDur.toFixed(3)},asetpts=PTS-STARTPTS[vsil]`);

  // 3) Voice Bus (Track A1)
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
      if (Math.abs((Number(c.gain) || 1) - 1) > 0.01) {
        chain += `,volume=${Number(c.gain).toFixed(2)}`;
      }
      const fIn = Math.min(dur * 0.4, Number(c.fadeInSec) || 0);
      const fOut = Math.min(dur * 0.4, Number(c.fadeOutSec) || 0);
      if (fIn > 0.005) chain += `,afade=t=in:st=0:d=${fIn.toFixed(3)}`;
      if (fOut > 0.005) chain += `,afade=t=out:st=${Math.max(0, dur - fOut).toFixed(3)}:d=${fOut.toFixed(3)}`;
      if (delayMs > 0) chain += `,adelay=${delayMs}|${delayMs}`;
      chain += `,apad=whole_dur=${totalDur.toFixed(3)},atrim=0:${totalDur.toFixed(3)}[va${i}]`;
      filterParts.push(chain);
      voiceLabels.push(`[va${i}]`);
    });
  }

  const hasVoiceAudio = voiceLabels.length > 0;
  if (hasVoiceAudio) {
    const cleanPolish = String(voicePolishFilter || "").trim().replace(/^,+|,+$/g, "");
    const rawVoiceLabel = cleanPolish ? "[voice_raw]" : "[voice_bus]";
    if (voiceLabels.length === 1) {
      filterParts.push(`${voiceLabels[0]}acopy${rawVoiceLabel}`);
    } else {
      filterParts.push(`${voiceLabels.join("")}amix=inputs=${voiceLabels.length}:duration=first:dropout_transition=0:normalize=0${rawVoiceLabel}`);
    }
    if (cleanPolish) {
      filterParts.push(`[voice_raw]${cleanPolish},aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[voice_bus]`);
    }
  }

  // 4) BGM Bus (Track A2) with Smooth Fade-In / Fade-Out + Voice Ducking
  const bgmLabels = [];
  let maxDucking = 0;
  bgmInputs.forEach(({ clip, inputIdx }, i) => {
    const dur = getClipDurationSec(clip, "bgm");
    const offset = Math.max(0, Number(clip.sourceOffsetSec) || 0);
    const delayMs = Math.max(0, Math.round((Number(clip.timelineStartSec) || 0) * 1000));
    const fIn = Math.min(dur * 0.85, Math.max(0, Number(clip.fadeInSec) || 0));
    const fOut = Math.min(dur * 0.85, Math.max(0, Number(clip.fadeOutSec) || 0));
    const vol = Math.max(0, Math.min(1.5, Number(clip.volume) ?? 0.25));
    if ((Number(clip.ducking) || 0) > maxDucking) maxDucking = Number(clip.ducking) || 0;

    let chain = `[${inputIdx}:a]atrim=start=${offset.toFixed(3)}:end=${(offset + dur).toFixed(3)},asetpts=PTS-STARTPTS,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,volume=${vol.toFixed(3)}`;
    if (fIn > 0.01) chain += `,afade=t=in:st=0:d=${fIn.toFixed(3)}:curve=qsin`;
    if (fOut > 0.01) chain += `,afade=t=out:st=${Math.max(0, dur - fOut).toFixed(3)}:d=${fOut.toFixed(3)}:curve=qsin`;
    if (delayMs > 0) chain += `,adelay=${delayMs}|${delayMs}`;
    chain += `,apad=whole_dur=${totalDur.toFixed(3)},atrim=0:${totalDur.toFixed(3)}[bgm${i}]`;
    filterParts.push(chain);
    bgmLabels.push(`[bgm${i}]`);
  });

  let bgmFinalLabel = null;
  if (bgmLabels.length > 0) {
    if (bgmLabels.length === 1) {
      filterParts.push(`${bgmLabels[0]}acopy[bgm_raw]`);
    } else {
      filterParts.push(`${bgmLabels.join("")}amix=inputs=${bgmLabels.length}:duration=first:dropout_transition=0:normalize=0[bgm_raw]`);
    }
    if (hasVoiceAudio && maxDucking >= 0.08) {
      const ratio = +(1.5 + maxDucking * 6.5).toFixed(2);
      const thresh = +(0.045 - maxDucking * 0.025).toFixed(4);
      filterParts.push("[voice_bus]asplit=2[voice_mix][voice_sc]");
      filterParts.push(`[bgm_raw][voice_sc]sidechaincompress=threshold=${thresh}:ratio=${ratio}:attack=120:release=480:makeup=1[bgm_ducked]`);
      bgmFinalLabel = "[bgm_ducked]";
    } else {
      if (hasVoiceAudio) filterParts.push("[voice_bus]acopy[voice_mix]");
      bgmFinalLabel = "[bgm_raw]";
    }
  } else if (hasVoiceAudio) {
    filterParts.push("[voice_bus]acopy[voice_mix]");
  }

  // 5) SFX Bus (Track A3)
  const sfxLabels = [];
  sfxInputs.forEach(({ clip, inputIdx }, i) => {
    const delayMs = Math.max(0, Math.round((Number(clip.timelineStartSec) || 0) * 1000));
    const vol = Math.max(0, Math.min(1.5, Number(clip.volume) ?? 0.8));
    let chain = `[${inputIdx}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,volume=${vol.toFixed(3)}`;
    if (delayMs > 0) chain += `,adelay=${delayMs}|${delayMs}`;
    chain += `,apad=whole_dur=${totalDur.toFixed(3)},atrim=0:${totalDur.toFixed(3)}[sfx${i}]`;
    filterParts.push(chain);
    sfxLabels.push(`[sfx${i}]`);
  });

  // 6) Master Mixdown
  const masterInputs = ["[vsil]"];
  if (hasVoiceAudio) masterInputs.push("[voice_mix]");
  if (bgmFinalLabel) masterInputs.push(bgmFinalLabel);
  masterInputs.push(...sfxLabels);

  filterParts.push(`${masterInputs.join("")}amix=inputs=${masterInputs.length}:duration=first:dropout_transition=0:normalize=0[amix_raw]`);
  if (normalizeAudio) {
    filterParts.push("[amix_raw]alimiter=limit=0.95,loudnorm=I=-16:TP=-1.5:LRA=11[outa]");
  } else {
    filterParts.push("[amix_raw]alimiter=limit=0.95[outa]");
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
  };
}
