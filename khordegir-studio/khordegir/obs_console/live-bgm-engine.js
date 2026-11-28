/**
 * Khordegir Studio — Live BGM Audio Engine, Recording Cue Tracker & Multi-Track NLE Previewer
 * Zero external dependencies — pure Web Audio API + isomorphic /shared/nleTimeline.js math.
 */

import {
  computeClipEnvelopeGain,
  computeTimelineTotalDuration,
  getClipDurationSec,
} from "/shared/nleTimeline.js";

export function createLiveAudioDeck(opts = {}) {
  const onBgmStateChange = opts.onBgmStateChange || (() => {});
  const onCuesChanged = opts.onCuesChanged || (() => {});

  const bufferCache = new Map();
  let ctx = null;
  let bgmPlaying = false;
  let activeSource = null;
  let activeGain = null;
  let activeTrackInfo = {
    trackId: "bgm-podcast-warm",
    assetId: null,
    label: "گرمای پادکست استودیو",
    mediaUrl: "/api/audio-lib/builtin/bgm/bgm-podcast-warm.wav",
    volume: 0.28,
    fadeInSec: 1.2,
    fadeOutSec: 1.4,
    ducking: 0.55,
  };

  let recordingActive = false;
  let currentBgmSpan = null;
  let bgmSpans = [];
  let sfxCues = [];

  function ensureAudioCtx() {
    if (typeof window === "undefined") return null;
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return null;
    if (!ctx) ctx = new AC();
    if (ctx.state === "suspended") {
      ctx.resume().catch(() => {});
    }
    return ctx;
  }

  async function loadAudioBuffer(mediaUrl) {
    if (!mediaUrl) return null;
    if (bufferCache.has(mediaUrl)) return bufferCache.get(mediaUrl);
    const ac = ensureAudioCtx();
    if (!ac) return null;
    try {
      const resp = await fetch(mediaUrl);
      if (!resp.ok) return null;
      const ab = await resp.arrayBuffer();
      const decoded = await ac.decodeAudioData(ab);
      bufferCache.set(mediaUrl, decoded);
      return decoded;
    } catch {
      return null;
    }
  }

  async function startBgmMonitor(trackMeta = null) {
    if (trackMeta && typeof trackMeta === "object") {
      activeTrackInfo = { ...activeTrackInfo, ...trackMeta };
    }
    const ac = ensureAudioCtx();
    if (!ac) return false;

    const url = activeTrackInfo.mediaUrl
      || `/api/audio-lib/builtin/bgm/${encodeURIComponent(activeTrackInfo.trackId || "bgm-podcast-warm")}.wav`;
    const buffer = await loadAudioBuffer(url);
    if (!buffer) return false;

    stopBgmImmediate();
    const src = ac.createBufferSource();
    src.buffer = buffer;
    src.loop = true;

    const gain = ac.createGain();
    const fadeIn = Math.max(0.04, Math.min(6, Number(activeTrackInfo.fadeInSec) || 1.1));
    const targetVol = Math.max(0.01, Math.min(1.2, Number(activeTrackInfo.volume) ?? 0.28));
    const now = ac.currentTime;
    gain.gain.setValueAtTime(0.0005, now);
    gain.gain.linearRampToValueAtTime(targetVol, now + fadeIn);

    src.connect(gain);
    gain.connect(ac.destination);
    src.start(now);

    activeSource = src;
    activeGain = gain;
    bgmPlaying = true;
    onBgmStateChange({ playing: true, track: activeTrackInfo });
    return true;
  }

  function stopBgmImmediate() {
    if (activeSource) {
      try { activeSource.stop(); } catch {}
      try { activeSource.disconnect(); } catch {}
      activeSource = null;
    }
    if (activeGain) {
      try { activeGain.disconnect(); } catch {}
      activeGain = null;
    }
    bgmPlaying = false;
  }

  function fadeOutAndStopBgm(customFadeSec = null) {
    const ac = ctx;
    const src = activeSource;
    const gain = activeGain;
    bgmPlaying = false;
    activeSource = null;
    activeGain = null;
    onBgmStateChange({ playing: false, track: activeTrackInfo });

    if (!ac || !src || !gain) return;
    const fadeOut = Math.max(0.06, Math.min(6, Number(customFadeSec ?? activeTrackInfo.fadeOutSec) || 1.2));
    const now = ac.currentTime;
    try {
      gain.gain.cancelScheduledValues(now);
      gain.gain.setValueAtTime(Math.max(0.0008, gain.gain.value), now);
      gain.gain.linearRampToValueAtTime(0.0005, now + fadeOut);
      src.stop(now + fadeOut + 0.04);
    } catch {
      try { src.stop(); } catch {}
    }
  }

  function setLiveBgmParams(patch = {}) {
    activeTrackInfo = { ...activeTrackInfo, ...patch };
    if (bgmPlaying && activeGain && ctx && patch.volume != null) {
      const target = Math.max(0.001, Math.min(1.2, Number(activeTrackInfo.volume) ?? 0.28));
      const now = ctx.currentTime;
      try {
        activeGain.gain.cancelScheduledValues(now);
        activeGain.gain.setTargetAtTime(target, now, 0.06);
      } catch {}
    }
  }

  function beginRecordingSession() {
    recordingActive = true;
    bgmSpans = [];
    sfxCues = [];
    if (bgmPlaying) {
      currentBgmSpan = {
        id: `bgm_live_1`,
        trackId: activeTrackInfo.trackId,
        assetId: activeTrackInfo.assetId || null,
        label: activeTrackInfo.label || "موزیک زنده",
        startSec: 0,
        endSec: null,
        fadeInSec: Number(activeTrackInfo.fadeInSec) || 1.1,
        fadeOutSec: Number(activeTrackInfo.fadeOutSec) || 1.3,
        volume: Number(activeTrackInfo.volume) ?? 0.26,
        ducking: Number(activeTrackInfo.ducking) ?? 0.55,
      };
    } else {
      currentBgmSpan = null;
    }
    onCuesChanged(getRecordedCuesSnapshot());
  }

  async function toggleBgm({ recElapsedSec = 0, trackMeta = null } = {}) {
    if (trackMeta) setLiveBgmParams(trackMeta);
    const t = +Math.max(0, Number(recElapsedSec) || 0).toFixed(3);

    if (bgmPlaying) {
      fadeOutAndStopBgm();
      if (recordingActive && currentBgmSpan) {
        currentBgmSpan.endSec = Math.max(currentBgmSpan.startSec + 0.2, t);
        currentBgmSpan.fadeOutSec = Number(activeTrackInfo.fadeOutSec) || 1.3;
        bgmSpans.push(currentBgmSpan);
        currentBgmSpan = null;
        onCuesChanged(getRecordedCuesSnapshot());
      }
      return false;
    }

    const ok = await startBgmMonitor();
    if (ok && recordingActive) {
      currentBgmSpan = {
        id: `bgm_live_${bgmSpans.length + 1}`,
        trackId: activeTrackInfo.trackId,
        assetId: activeTrackInfo.assetId || null,
        label: activeTrackInfo.label || "موزیک زنده",
        startSec: t,
        endSec: null,
        fadeInSec: Number(activeTrackInfo.fadeInSec) || 1.1,
        fadeOutSec: Number(activeTrackInfo.fadeOutSec) || 1.3,
        volume: Number(activeTrackInfo.volume) ?? 0.26,
        ducking: Number(activeTrackInfo.ducking) ?? 0.55,
      };
      onCuesChanged(getRecordedCuesSnapshot());
    }
    return ok;
  }

  async function triggerSfx({
    sfxId = "pop",
    assetId = null,
    mediaUrl = null,
    label = "افکت صوتی",
    icon = "✨",
    volume = 0.8,
    durationSec = 0.75,
    recElapsedSec = 0,
  } = {}) {
    const vol = Math.max(0.05, Math.min(1.2, Number(volume) || 0.8));
    if (assetId && mediaUrl) {
      const ac = ensureAudioCtx();
      const buf = await loadAudioBuffer(mediaUrl);
      if (ac && buf) {
        const src = ac.createBufferSource();
        src.buffer = buf;
        const g = ac.createGain();
        g.gain.setValueAtTime(vol, ac.currentTime);
        src.connect(g);
        g.connect(ac.destination);
        src.start();
        durationSec = Math.max(0.15, buf.duration || durationSec);
      }
    } else if (typeof window !== "undefined" && window.StageSFX) {
      window.StageSFX.setMuted(false);
      window.StageSFX.play(sfxId, vol);
    }

    if (recordingActive) {
      sfxCues.push({
        id: `sfx_live_${sfxCues.length + 1}`,
        sfxId,
        assetId: assetId || null,
        label,
        icon,
        t: +Math.max(0, Number(recElapsedSec) || 0).toFixed(3),
        volume: +vol.toFixed(2),
        durationSec: +Math.max(0.1, Number(durationSec) || 0.7).toFixed(2),
      });
      onCuesChanged(getRecordedCuesSnapshot());
    }
  }

  function finishRecordingSession(totalElapsedSec = 0) {
    const total = +Math.max(0.1, Number(totalElapsedSec) || 0).toFixed(3);
    if (recordingActive && currentBgmSpan) {
      currentBgmSpan.endSec = Math.max(currentBgmSpan.startSec + 0.2, total);
      bgmSpans.push(currentBgmSpan);
      currentBgmSpan = null;
    }
    recordingActive = false;
    const snap = getRecordedCuesSnapshot();
    if (bgmPlaying) {
      fadeOutAndStopBgm(0.6);
    }
    onCuesChanged(snap);
    return snap;
  }

  function getRecordedCuesSnapshot() {
    const spans = bgmSpans.slice();
    if (currentBgmSpan) {
      spans.push({ ...currentBgmSpan });
    }
    return {
      bgmSpans: spans,
      sfxCues: sfxCues.slice(),
    };
  }

  return {
    ensureAudioCtx,
    loadAudioBuffer,
    startBgmMonitor,
    fadeOutAndStopBgm,
    stopBgmImmediate,
    setLiveBgmParams,
    toggleBgm,
    triggerSfx,
    beginRecordingSession,
    finishRecordingSession,
    getRecordedCuesSnapshot,
    isBgmPlaying: () => bgmPlaying,
    isRecordingSession: () => recordingActive,
    getActiveTrackInfo: () => ({ ...activeTrackInfo }),
  };
}

/**
 * Real-time browser preview engine for Kdenlive NLE multi-track edits
 * BEFORE running FFmpeg final mixdown: plays Voice segments (skipping deleted gaps)
 * + Smooth Fade-In/Out & Ducked BGM clips + Timed Viral SFX hits.
 */
export function createTimelineMultiTrackPlayer({ liveDeck, getMediaUrlByBgmClip, getMediaUrlBySfxClip, onTick, onEnd }) {
  let rafId = 0;
  let playing = false;
  let timeline = null;
  let totalDur = 1;
  let timelineCursor = 0;
  let lastPerfMs = 0;
  let activeVoiceEl = null;
  let activeBgmNodes = [];
  let firedSfxIds = new Set();

  function stopBgmNodes() {
    activeBgmNodes.forEach(({ src, gain }) => {
      try { src.stop(); } catch {}
      try { src.disconnect(); } catch {}
      try { gain.disconnect(); } catch {}
    });
    activeBgmNodes = [];
  }

  function stop() {
    playing = false;
    if (rafId) {
      cancelAnimationFrame(rafId);
      rafId = 0;
    }
    stopBgmNodes();
    if (activeVoiceEl) {
      try {
        activeVoiceEl.pause();
        activeVoiceEl.muted = false;
        activeVoiceEl.volume = 1;
      } catch {}
    }
    firedSfxIds.clear();
    if (onEnd) onEnd();
  }

  async function start({ timelineObj, mediaEl, startSec = 0, durationFallback = 1 }) {
    stop();
    if (!timelineObj) return false;
    timeline = timelineObj;
    activeVoiceEl = mediaEl || null;
    totalDur = Math.max(0.2, computeTimelineTotalDuration(timeline, durationFallback));
    timelineCursor = Math.max(0, Math.min(totalDur - 0.05, Number(startSec) || 0));
    firedSfxIds = new Set();

    // Mark SFX before startSec as already passed
    (timeline.sfxClips || []).forEach((s) => {
      if ((Number(s.timelineStartSec) || 0) < timelineCursor - 0.05) {
        firedSfxIds.add(s.id);
      }
    });

    const ac = liveDeck.ensureAudioCtx();
    // Preload BGM buffers & start synchronized looping nodes modulated frame-by-frame
    if (ac && (timeline.bgmClips || []).length) {
      const prepared = await Promise.all(
        (timeline.bgmClips || [])
          .filter((b) => !b.muted)
          .map(async (clip) => {
            const url = getMediaUrlByBgmClip(clip);
            const buf = await liveDeck.loadAudioBuffer(url);
            return buf ? { clip, buf } : null;
          }),
      );
      prepared.filter(Boolean).forEach(({ clip, buf }) => {
        const src = ac.createBufferSource();
        src.buffer = buf;
        src.loop = true;
        const gain = ac.createGain();
        gain.gain.setValueAtTime(0, ac.currentTime);
        src.connect(gain);
        gain.connect(ac.destination);
        const initialLocal = Math.max(0, timelineCursor - (Number(clip.timelineStartSec) || 0));
        const offset = ((Number(clip.sourceOffsetSec) || 0) + initialLocal) % Math.max(0.1, buf.duration);
        src.start(ac.currentTime, offset);
        activeBgmNodes.push({ clip, src, gain });
      });
    }

    playing = true;
    lastPerfMs = performance.now();

    const step = () => {
      if (!playing) return;
      const nowMs = performance.now();
      const dt = Math.min(0.1, Math.max(0.001, (nowMs - lastPerfMs) / 1000));
      lastPerfMs = nowMs;
      timelineCursor += dt;

      if (timelineCursor >= totalDur) {
        timelineCursor = totalDur;
        if (onTick) onTick(timelineCursor, false);
        stop();
        return;
      }

      // 1) Find active voice clip under playhead
      const voiceClips = (timeline.voiceClips || []).filter((c) => !c.muted);
      const activeVoiceClip = voiceClips.find((c) => {
        const st = Number(c.timelineStartSec) || 0;
        const dur = getClipDurationSec(c, "voice");
        return timelineCursor >= st && timelineCursor <= st + dur;
      });

      if (activeVoiceEl) {
        if (activeVoiceClip) {
          const targetSourceT = (Number(activeVoiceClip.sourceStartSec) || 0)
            + (timelineCursor - (Number(activeVoiceClip.timelineStartSec) || 0));
          const env = computeClipEnvelopeGain(activeVoiceClip, timelineCursor, "voice");
          try {
            activeVoiceEl.muted = false;
            activeVoiceEl.volume = Math.max(0, Math.min(1, env));
            if (activeVoiceEl.paused) void activeVoiceEl.play();
            if (Math.abs(activeVoiceEl.currentTime - targetSourceT) > 0.22) {
              activeVoiceEl.currentTime = Math.max(0, targetSourceT);
            }
          } catch {}
        } else {
          try {
            activeVoiceEl.muted = true;
            if (!activeVoiceEl.paused) activeVoiceEl.pause();
          } catch {}
        }
      }

      // 2) Modulate BGM gains with Fade-In, Fade-Out, and Voice Ducking
      if (ac) {
        activeBgmNodes.forEach(({ clip, gain }) => {
          let g = computeClipEnvelopeGain(clip, timelineCursor, "bgm");
          if (activeVoiceClip && (Number(clip.ducking) || 0) > 0.05) {
            g *= 1 - Math.min(0.85, Number(clip.ducking) * 0.85);
          }
          gain.gain.setTargetAtTime(Math.max(0, g), ac.currentTime, 0.035);
        });
      }

      // 3) Trigger SFX hits passing under playhead
      (timeline.sfxClips || []).forEach((s) => {
        if (s.muted || firedSfxIds.has(s.id)) return;
        const sStart = Number(s.timelineStartSec) || 0;
        if (timelineCursor >= sStart && timelineCursor <= sStart + 0.25) {
          firedSfxIds.add(s.id);
          const customUrl = getMediaUrlBySfxClip(s);
          void liveDeck.triggerSfx({
            sfxId: s.sfxId,
            assetId: s.assetId,
            mediaUrl: s.assetId ? customUrl : null,
            volume: s.volume,
            durationSec: s.durationSec,
          });
        }
      });

      if (onTick) onTick(timelineCursor, true);
      rafId = requestAnimationFrame(step);
    };

    if (onTick) onTick(timelineCursor, true);
    rafId = requestAnimationFrame(step);
    return true;
  }

  return {
    start,
    stop,
    isPlaying: () => playing,
  };
}
