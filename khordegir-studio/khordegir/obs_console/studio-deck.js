/**
 * Khordegir Studio — Inline OBS Performance & Retake Studio Deck
 * Lives right beside/below the Teleprompter inside /obs/ so the speaker NEVER loses sight
 * of the teleprompter while recording, retaking, flagging mistakes, or running Pre-Roll Punch-In.
 */

import {
  toFa,
  formatClockTime,
  pickSupportedRecorderMime,
  computeSlideCoverage,
  clampPunchRange,
} from "../editor/recording-studio-ui.js";
import {
  formatSlideShortTitle,
  getTakesForSlide,
  resolveSelectedTake,
  buildSlideDeckItems,
  computePreRollWindow,
  resolveNextTargetSlide,
} from "./studio-deck-logic.js";
import { createLiveAudioDeck, createTimelineMultiTrackPlayer } from "./live-bgm-engine.js";
import { createKdenliveTimelinePanel } from "./kdenlive-timeline.js";

const QUICK_SFX_IDS = [
  "vine-boom",
  "rimshot",
  "vinyl-stop",
  "bell-notify",
  "cash-ding",
  "whoosh-whip",
  "dun-dun-dun",
  "sparkle-magic",
];

function encodeUtf8Base64(obj) {
  const bytes = new TextEncoder().encode(JSON.stringify(obj));
  let bin = "";
  bytes.forEach((b) => { bin += String.fromCharCode(b); });
  return btoa(bin);
}

export function createObsPerformanceDeck(opts = {}) {
  const getProjectName = opts.getProjectName || (() => "");
  const getSlides = opts.getSlides || (() => []);
  const getSteps = opts.getSteps || (() => []);
  const getCurrentSlideIndex = opts.getCurrentSlideIndex || (() => 0);
  const getActiveStepIndex = opts.getActiveStepIndex || (() => 0);
  const onJumpToSlide = opts.onJumpToSlide || (() => {});
  const onManifestUpdated = opts.onManifestUpdated || (() => {});
  const onOpenFullStudio = opts.onOpenFullStudio || (() => {});
  const onRecordingScrollControl = opts.onRecordingScrollControl || (() => {});

  const els = {
    deck: document.getElementById("obsPerformanceDeck"),
    deckBody: document.getElementById("perfDeckBody"),
    deckToggleBtn: document.getElementById("perfBtnToggleDeck"),
    deckSummary: document.getElementById("perfDeckSummary"),
    slideStrip: document.getElementById("perfSlideStrip"),
    captureMode: document.getElementById("perfCaptureMode"),
    countdownSel: document.getElementById("perfCountdownSel"),
    chkAutoScrollRec: document.getElementById("perfChkAutoScrollRec"),
    chkAutoAdvance: document.getElementById("perfChkAutoAdvance"),
    btnRecordTake: document.getElementById("perfBtnRecordTake"),
    btnQuickRetake: document.getElementById("perfBtnQuickRetake"),
    btnFlagMistake: document.getElementById("perfBtnFlagMistake"),
    uploadInput: document.getElementById("perfUploadInput"),
    liveTimer: document.getElementById("perfLiveTimer"),
    vuFill: document.getElementById("perfVuFill"),
    camPreview: document.getElementById("perfCamPreview"),
    statusText: document.getElementById("perfStatusText"),
    liveHud: document.getElementById("perfLiveHud"),
    btnPlayTake: document.getElementById("perfBtnPlayTake"),
    btnAuditionPre: document.getElementById("perfBtnAuditionPre"),
    cursorReadout: document.getElementById("perfCursorReadout"),
    waveCanvas: document.getElementById("perfWaveCanvas"),
    audioPlayer: document.getElementById("perfAudioPlayer"),
    videoPlayer: document.getElementById("perfVideoPlayer"),
    markersRow: document.getElementById("perfMarkersRow"),
    punchModeSel: document.getElementById("perfPunchModeSel"),
    punchStartInp: document.getElementById("perfPunchStartInp"),
    punchEndWrap: document.getElementById("perfPunchEndWrap"),
    punchEndInp: document.getElementById("perfPunchEndInp"),
    chkPreRoll: document.getElementById("perfChkPreRoll"),
    btnPunchIn: document.getElementById("perfBtnPunchIn"),
    takesRack: document.getElementById("perfTakesRack"),
    takesCountLabel: document.getElementById("perfTakesCountLabel"),
    btnOpenStitch: document.getElementById("perfBtnOpenStitch"),
    btnBgmToggle: document.getElementById("perfBtnBgmToggle"),
    bgmSelect: document.getElementById("perfBgmSelect"),
    bgmVolRange: document.getElementById("perfBgmVolRange"),
    bgmVolReadout: document.getElementById("perfBgmVolReadout"),
    bgmFadeInp: document.getElementById("perfBgmFadeInp"),
    audioLibUploadInput: document.getElementById("perfAudioLibUploadInput"),
    liveCuesReadout: document.getElementById("perfLiveCuesReadout"),
    liveSfxPads: document.getElementById("perfLiveSfxPads"),
  };

  const st = {
    collapsed: false,
    manifest: { version: 1, activeTakeBySlide: {}, stitchConfig: {}, takes: [], exports: [], audioLibrary: [] },
    builtinBgm: [],
    audioLibraryLoadedFor: "",
    selectedTakeId: null,
    cursorSec: 0,
    rangeEndSec: 2,
    punchMode: "from_cursor",
    playheadSec: 0,
    isRecording: false,
    isCountingDown: false,
    isPreRolling: false,
    abortCurrentRecording: false,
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
    preRollStopTimer: 0,
    auditionStopTimer: 0,
    timelineSaveTimer: 0,
    countdownAbortFn: null,
    activeSlideIdx: 0,
  };

  let nleTimeline = null;

  const liveAudioDeck = createLiveAudioDeck({
    onBgmStateChange({ playing }) {
      if (els.btnBgmToggle) {
        els.btnBgmToggle.classList.toggle("is-playing", Boolean(playing));
        els.btnBgmToggle.textContent = playing ? "🎵 توقف نرم موزیک [B]" : "🎵 موزیک پس‌زمینه [B]";
      }
    },
    onCuesChanged(cues) {
      if (!els.liveCuesReadout) return;
      const bCount = cues?.bgmSpans?.length || 0;
      const sCount = cues?.sfxCues?.length || 0;
      els.liveCuesReadout.textContent = (bCount || sCount)
        ? `ثبت زنده: ${toFa(bCount)} بازه موزیک · ${toFa(sCount)} افکت`
        : "";
    },
  });

  function resolveBgmMediaUrl(clip) {
    const assets = st.manifest.audioLibrary || [];
    if (clip?.assetId) {
      const a = assets.find((item) => item.id === clip.assetId);
      if (a?.mediaUrl) return a.mediaUrl;
    }
    const built = st.builtinBgm.find((b) => b.id === clip?.trackId);
    if (built?.mediaUrl) return built.mediaUrl;
    return `/api/audio-lib/builtin/bgm/${encodeURIComponent(clip?.trackId || "bgm-podcast-warm")}.wav`;
  }

  function resolveSfxMediaUrl(clip) {
    if (!clip?.assetId) return null;
    const a = (st.manifest.audioLibrary || []).find((item) => item.id === clip.assetId);
    return a?.mediaUrl || null;
  }

  const multiTrackPlayer = createTimelineMultiTrackPlayer({
    liveDeck: liveAudioDeck,
    getMediaUrlByBgmClip: resolveBgmMediaUrl,
    getMediaUrlBySfxClip: resolveSfxMediaUrl,
    onTick(tSec, active) {
      st.playheadSec = tSec;
      nleTimeline?.setPlayhead(tSec, active);
      drawWaveform();
    },
    onEnd() {
      nleTimeline?.setPlayhead(st.playheadSec, false);
    },
  });

  function setStatus(msg = "", kind = "info") {
    if (els.statusText) {
      els.statusText.textContent = msg;
      els.statusText.className = `perf-status-text ${kind === "err" ? "is-err" : kind === "ok" ? "is-ok" : ""}`;
      els.statusText.classList.toggle("hidden", !msg);
    }
    updateLiveHud(msg, kind);
  }

  function updateLiveHud(statusOverride = "", kind = "info") {
    if (!els.liveHud) return;
    if (st.isRecording) {
      const elapsed = Math.max(0, (Date.now() - st.recStartedAt) / 1000);
      const modeTag = st.punchTargetTakeId ? "اصلاح Punch-In" : `ضبط اسلاید ${toFa(st.activeSlideIdx + 1)}`;
      els.liveHud.textContent = `● ${modeTag} · ${formatClockTime(elapsed)}`;
      els.liveHud.className = "perf-live-hud is-rec mono-num";
      els.liveHud.classList.remove("hidden");
    } else if (st.isPreRolling) {
      els.liveHud.textContent = statusOverride || "🎧 پیش‌شنوایی نقطه اصلاح — آمادهٔ خواندن...";
      els.liveHud.className = "perf-live-hud is-preroll";
      els.liveHud.classList.remove("hidden");
    } else if (st.isCountingDown) {
      els.liveHud.textContent = statusOverride || "آماده باش...";
      els.liveHud.className = "perf-live-hud is-count";
      els.liveHud.classList.remove("hidden");
    } else if (kind === "err" && statusOverride) {
      els.liveHud.textContent = statusOverride;
      els.liveHud.className = "perf-live-hud is-err";
      els.liveHud.classList.remove("hidden");
    } else {
      els.liveHud.classList.add("hidden");
    }
  }

  function currentSlideIndex() {
    const slides = getSlides();
    const candidate = Number(getCurrentSlideIndex());
    if (Number.isFinite(candidate) && candidate >= 0 && candidate < slides.length) {
      st.activeSlideIdx = candidate;
    } else {
      st.activeSlideIdx = Math.max(0, Math.min(Math.max(0, slides.length - 1), st.activeSlideIdx));
    }
    return st.activeSlideIdx;
  }

  function getSelectedTake() {
    const sIdx = currentSlideIndex();
    return resolveSelectedTake(st.manifest, sIdx, st.selectedTakeId);
  }

  function getActivePlayer(take) {
    if (!take) return null;
    return take.hasVideo ? els.videoPlayer : els.audioPlayer;
  }

  function pausePlayers() {
    clearTimeout(st.auditionStopTimer);
    multiTrackPlayer.stop();
    if (els.audioPlayer) try { els.audioPlayer.pause(); } catch {}
    if (els.videoPlayer) try { els.videoPlayer.pause(); } catch {}
  }

  function getSelectedBgmMeta() {
    const val = String(els.bgmSelect?.value || "track:bgm-podcast-warm");
    const vol = Math.max(0.05, Math.min(1, (Number(els.bgmVolRange?.value) || 28) / 100));
    const fadeSec = Math.max(0, Math.min(6, Number(els.bgmFadeInp?.value) || 1.2));
    if (val.startsWith("asset:")) {
      const aId = val.slice(6);
      const asset = (st.manifest.audioLibrary || []).find((a) => a.id === aId);
      if (asset) {
        return {
          trackId: "custom",
          assetId: asset.id,
          label: asset.label || "موزیک آپلودی",
          mediaUrl: asset.mediaUrl,
          volume: vol,
          fadeInSec: fadeSec,
          fadeOutSec: fadeSec,
          ducking: 0.55,
        };
      }
    }
    const trackId = val.replace(/^track:/, "") || "bgm-podcast-warm";
    const built = st.builtinBgm.find((b) => b.id === trackId);
    return {
      trackId,
      assetId: null,
      label: built?.title || "موزیک استودیو",
      mediaUrl: built?.mediaUrl || `/api/audio-lib/builtin/bgm/${encodeURIComponent(trackId)}.wav`,
      volume: vol,
      fadeInSec: fadeSec,
      fadeOutSec: fadeSec,
      ducking: 0.55,
    };
  }

  function renderBgmSelectOptions() {
    if (!els.bgmSelect) return;
    const prev = els.bgmSelect.value;
    els.bgmSelect.innerHTML = "";
    const list = st.builtinBgm.length
      ? st.builtinBgm
      : [
          { id: "bgm-podcast-warm", title: "گرمای پادکست استودیو", mood: "آرام" },
          { id: "bgm-doc-pulse", title: "مستند و تحلیلی (Vox Style)", mood: "جدی" },
          { id: "bgm-tech-minimal", title: "مدرن و تکنولوژی", mood: "شفاف" },
          { id: "bgm-cinema-rise", title: "سینمایی و الهام‌بخش", mood: "حماسی" },
        ];
    list.forEach((b) => {
      const opt = document.createElement("option");
      opt.value = `track:${b.id}`;
      opt.textContent = `🎵 ${b.title}${b.mood ? ` (${b.mood})` : ""}`;
      els.bgmSelect.appendChild(opt);
    });
    const customBgms = (st.manifest.audioLibrary || []).filter((a) => a.kind !== "sfx");
    customBgms.forEach((a) => {
      const opt = document.createElement("option");
      opt.value = `asset:${a.id}`;
      opt.textContent = `📁 ${a.label}`;
      els.bgmSelect.appendChild(opt);
    });
    if (prev && [...els.bgmSelect.options].some((o) => o.value === prev)) {
      els.bgmSelect.value = prev;
    }
  }

  function buildQuickPadItems() {
    const cat = (typeof window !== "undefined" && window.StageSFX && window.StageSFX.CATALOG) || [];
    const items = QUICK_SFX_IDS.map((id) => cat.find((c) => c.id === id)).filter(Boolean);
    const customSfx = (st.manifest.audioLibrary || []).filter((a) => a.kind === "sfx");
    customSfx.slice(0, 4).forEach((a) => {
      items.push({ id: a.id, assetId: a.id, mediaUrl: a.mediaUrl, label: a.label, icon: "📁", durationSec: a.durationSec });
    });
    return items;
  }

  function renderSfxPads() {
    if (!els.liveSfxPads) return;
    const items = buildQuickPadItems();
    els.liveSfxPads.innerHTML = "";
    items.forEach((item, idx) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "perf-sfx-pad";
      btn.title = idx < 6 ? `کلید سریع [${idx + 1}] — کلیک حین ضبط = پخش + ثبت روی تایم‌لاین` : "کلیک حین ضبط = پخش + ثبت روی تایم‌لاین";
      const iconSpan = document.createElement("span");
      iconSpan.textContent = item.icon || "💥";
      const lblSpan = document.createElement("span");
      lblSpan.textContent = item.label;
      btn.append(iconSpan, lblSpan);
      if (idx < 6) {
        const keyBadge = document.createElement("span");
        keyBadge.className = "perf-sfx-key mono-num";
        keyBadge.textContent = String(idx + 1);
        btn.appendChild(keyBadge);
      }
      btn.addEventListener("click", () => {
        btn.classList.add("is-fired");
        setTimeout(() => btn.classList.remove("is-fired"), 220);
        const recElapsed = st.isRecording ? Math.max(0, (Date.now() - st.recStartedAt) / 1000) : 0;
        void liveAudioDeck.triggerSfx({
          sfxId: item.assetId ? "custom" : item.id,
          assetId: item.assetId || null,
          mediaUrl: item.mediaUrl || null,
          label: item.label,
          icon: item.icon || "💥",
          volume: 0.85,
          durationSec: item.durationSec || 0.75,
          recElapsedSec: recElapsed,
        });
      });
      els.liveSfxPads.appendChild(btn);
    });
  }

  async function loadAudioLibrary(force = false) {
    const proj = getProjectName();
    if (!proj) return;
    if (!force && st.audioLibraryLoadedFor === proj) return;
    try {
      const resp = await fetch(`/api/projects/${encodeURIComponent(proj)}/audio-lib`);
      const json = await resp.json();
      if (!resp.ok || !json.ok) return;
      st.builtinBgm = Array.isArray(json.builtinBgm) ? json.builtinBgm : [];
      if (Array.isArray(json.assets)) st.manifest.audioLibrary = json.assets;
      st.audioLibraryLoadedFor = proj;
      renderBgmSelectOptions();
      renderSfxPads();
      nleTimeline?.refresh();
    } catch {
      renderBgmSelectOptions();
      renderSfxPads();
    }
  }

  function setCursor(sec) {
    const take = getSelectedTake();
    const bounded = clampPunchRange(take?.durationSec || 10, sec, st.rangeEndSec, st.punchMode);
    st.cursorSec = bounded.startSec;
    st.playheadSec = bounded.startSec;
    if (st.punchMode === "replace_range" && st.rangeEndSec <= st.cursorSec + 0.15) {
      st.rangeEndSec = bounded.endSec;
    }
    if (els.punchStartInp) els.punchStartInp.value = String(st.cursorSec);
    if (els.punchEndInp) els.punchEndInp.value = String(st.rangeEndSec);
    if (els.cursorReadout) {
      els.cursorReadout.textContent = `مکان‌نما: ${formatClockTime(st.cursorSec)}`;
    }
    drawWaveform();
  }

  function drawWaveform() {
    const canvas = els.waveCanvas;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const w = canvas.width;
    const h = canvas.height;
    ctx.clearRect(0, 0, w, h);

    ctx.fillStyle = "#080b12";
    ctx.fillRect(0, 0, w, h);

    const take = getSelectedTake();
    if (!take) {
      ctx.fillStyle = "#64748b";
      ctx.font = "12.5px Vazirmatn, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText("برای این اسلاید هنوز برداشتی ضبط نشده — دکمه «ضبط برداشت جدید» یا کلید R را بزنید", w / 2, h / 2 + 4);
      return;
    }

    const dur = Math.max(0.1, Number(take.durationSec) || 0.1);
    const peaks = Array.isArray(take.peaks) && take.peaks.length ? take.peaks : new Array(120).fill(0.16);
    const barW = w / peaks.length;

    const trimInX = ((Number(take.trimIn) || 0) / dur) * w;
    const trimOutX = (((take.trimOut != null ? Number(take.trimOut) : dur)) / dur) * w;
    if (trimInX > 0) {
      ctx.fillStyle = "rgba(0,0,0,0.52)";
      ctx.fillRect(0, 0, trimInX, h);
    }
    if (trimOutX < w) {
      ctx.fillStyle = "rgba(0,0,0,0.52)";
      ctx.fillRect(trimOutX, 0, w - trimOutX, h);
    }

    const curX = (Math.min(dur, st.cursorSec) / dur) * w;
    if (st.punchMode === "replace_range") {
      const endX = (Math.min(dur, Math.max(st.cursorSec + 0.15, st.rangeEndSec)) / dur) * w;
      ctx.fillStyle = "rgba(239, 68, 68, 0.22)";
      ctx.fillRect(curX, 0, Math.max(4, endX - curX), h);
    } else if (curX > 0 && curX < w) {
      ctx.fillStyle = "rgba(245, 158, 11, 0.11)";
      ctx.fillRect(curX, 0, w - curX, h);
    }

    ctx.strokeStyle = "rgba(255,255,255,0.08)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(0, h / 2);
    ctx.lineTo(w, h / 2);
    ctx.stroke();

    for (let i = 0; i < peaks.length; i += 1) {
      const amp = Math.max(0.06, Math.min(1, Number(peaks[i]) || 0));
      const bh = amp * (h * 0.78);
      const x = i * barW;
      const inKeepZone = st.punchMode === "from_cursor"
        ? x <= curX
        : (x < curX || x > (st.rangeEndSec / dur) * w);
      ctx.fillStyle = inKeepZone ? "#10b981" : "#f59e0b";
      ctx.fillRect(x + 1, (h - bh) / 2, Math.max(1.5, barW - 2), bh);
    }

    (take.markers || []).forEach((m) => {
      const mx = (Math.max(0, Math.min(dur, Number(m.t) || 0)) / dur) * w;
      ctx.strokeStyle = "#ef4444";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(mx, 0);
      ctx.lineTo(mx, h);
      ctx.stroke();
      ctx.fillStyle = "#ef4444";
      ctx.beginPath();
      ctx.arc(mx, 7, 3.5, 0, Math.PI * 2);
      ctx.fill();
    });

    ctx.strokeStyle = "#fbbf24";
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.moveTo(curX, 0);
    ctx.lineTo(curX, h);
    ctx.stroke();

    const phX = (Math.max(0, Math.min(dur, st.playheadSec)) / dur) * w;
    if (Math.abs(phX - curX) > 2) {
      ctx.strokeStyle = "#38bdf8";
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(phX, 0);
      ctx.lineTo(phX, h);
      ctx.stroke();
    }
  }

  function renderSlideStrip() {
    if (!els.slideStrip) return;
    const slides = getSlides();
    const steps = getSteps();
    const activeIdx = currentSlideIndex();
    const items = buildSlideDeckItems(slides, st.manifest, steps);

    els.slideStrip.innerHTML = "";
    let activeBtn = null;
    items.forEach((item) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "perf-slide-tab"
        + (item.slideIndex === activeIdx ? " is-current" : "")
        + (item.hasRecording ? " has-rec" : "");
      btn.title = `${toFa(item.slideNumber)}. ${item.shortTitle}`;
      btn.innerHTML = `
        <span class="perf-slide-tab-top">
          <span class="perf-slide-num mono-num">${toFa(item.slideNumber)}</span>
          <span class="perf-slide-dot ${item.hasRecording ? "has" : ""}" aria-hidden="true"></span>
        </span>
        <span class="perf-slide-sub mono-num">${item.takeCount ? `${toFa(item.takeCount)}ت · ${item.durationLabel}` : "خالی"}</span>
      `;
      btn.addEventListener("click", () => {
        if (st.isRecording || st.isCountingDown || st.isPreRolling) return;
        st.activeSlideIdx = item.slideIndex;
        st.selectedTakeId = item.activeTake ? item.activeTake.id : null;
        st.cursorSec = 0;
        st.playheadSec = 0;
        pausePlayers();
        onJumpToSlide(item.slideIndex);
        render();
      });
      if (item.slideIndex === activeIdx) activeBtn = btn;
      els.slideStrip.appendChild(btn);
    });
    if (activeBtn && typeof activeBtn.scrollIntoView === "function") {
      activeBtn.scrollIntoView({ inline: "nearest", block: "nearest" });
    }
  }

  function render() {
    if (!els.deck) return;
    const slides = getSlides();
    const sIdx = currentSlideIndex();
    const cov = computeSlideCoverage(st.manifest, slides);
    const slideTakes = getTakesForSlide(st.manifest, sIdx);
    const take = getSelectedTake();
    const activeId = st.manifest.activeTakeBySlide?.[String(sIdx)];
    const slide = slides[sIdx] || null;
    const slideTitle = formatSlideShortTitle(slide, sIdx);

    if (els.deckSummary) {
      els.deckSummary.textContent = `اسلاید ${toFa(sIdx + 1)}: ${slideTitle} · ${toFa(slideTakes.length)} برداشت · کل پوشش ${toFa(cov.coveredSlides)}/${toFa(cov.totalSlides)} (${formatClockTime(cov.totalEffectiveSec)})`;
    }

    renderSlideStrip();

    const busy = st.isRecording || st.isCountingDown || st.isPreRolling;
    if (els.btnRecordTake) {
      els.btnRecordTake.textContent = busy ? "■ توقف و ذخیره ضبط [R]" : "● ضبط برداشت جدید [R]";
      els.btnRecordTake.classList.toggle("pulsing", st.isRecording);
    }
    if (els.btnQuickRetake) {
      els.btnQuickRetake.textContent = st.isRecording ? "↺ لغو و بازضبط از اول [Shift+R]" : "↺ بازضبط فوری [Shift+R]";
    }
    if (els.btnFlagMistake) {
      els.btnFlagMistake.disabled = !st.isRecording && !take;
      els.btnFlagMistake.textContent = st.isRecording ? "🚩 علامت خطا [X]" : "🚩 نشان روی محل پخش";
    }
    if (els.btnPlayTake) els.btnPlayTake.disabled = !take || busy;
    if (els.btnAuditionPre) els.btnAuditionPre.disabled = !take || busy || st.cursorSec < 0.2;
    if (els.btnPunchIn) els.btnPunchIn.disabled = !take || busy;

    if (els.cursorReadout) {
      els.cursorReadout.textContent = `مکان‌نما: ${formatClockTime(st.cursorSec)}`;
    }

    // Bind media player cleanly
    if (take && take.mediaUrl) {
      if (take.hasVideo && els.videoPlayer && els.audioPlayer) {
        els.videoPlayer.classList.remove("hidden");
        els.audioPlayer.classList.add("hidden");
        if (els.videoPlayer.dataset.takeId !== take.id || els.videoPlayer.dataset.mediaUrl !== take.mediaUrl) {
          els.videoPlayer.dataset.takeId = take.id;
          els.videoPlayer.dataset.mediaUrl = take.mediaUrl;
          els.videoPlayer.src = take.mediaUrl;
        }
      } else if (els.audioPlayer && els.videoPlayer) {
        els.audioPlayer.classList.remove("hidden");
        els.videoPlayer.classList.add("hidden");
        if (els.audioPlayer.dataset.takeId !== take.id || els.audioPlayer.dataset.mediaUrl !== take.mediaUrl) {
          els.audioPlayer.dataset.takeId = take.id;
          els.audioPlayer.dataset.mediaUrl = take.mediaUrl;
          els.audioPlayer.src = take.mediaUrl;
        }
      }
      if (els.punchStartInp) {
        els.punchStartInp.max = String(Math.max(0.1, (take.durationSec || 1) - 0.05).toFixed(2));
        els.punchStartInp.value = String(st.cursorSec);
      }
      if (els.punchEndInp) {
        els.punchEndInp.max = String((take.durationSec || 1).toFixed(2));
        els.punchEndInp.value = String(Math.min(take.durationSec || 1, Math.max(st.cursorSec + 0.2, st.rangeEndSec)));
      }
    } else {
      if (els.audioPlayer) { els.audioPlayer.classList.add("hidden"); els.audioPlayer.removeAttribute("src"); delete els.audioPlayer.dataset.takeId; }
      if (els.videoPlayer) { els.videoPlayer.classList.add("hidden"); els.videoPlayer.removeAttribute("src"); delete els.videoPlayer.dataset.takeId; }
    }

    // Mistake markers row
    if (els.markersRow) {
      els.markersRow.innerHTML = "";
      const markers = take && Array.isArray(take.markers) ? take.markers : [];
      if (markers.length) {
        const lbl = document.createElement("span");
        lbl.className = "perf-muted-label";
        lbl.textContent = "نشانگرهای خطا (کلیک = پرش به کمی قبل خطا):";
        els.markersRow.appendChild(lbl);
        markers.forEach((mk, mkIdx) => {
          const chip = document.createElement("button");
          chip.type = "button";
          chip.className = "perf-marker-btn mono-num";
          chip.textContent = `🚩 ${formatClockTime(mk.t)}${mk.label ? ` · ${mk.label}` : ""}`;
          chip.title = "پرش به ۰.۳ ثانیه قبل از این خطا برای ضبط اصلاحی";
          chip.addEventListener("click", () => {
            setCursor(Math.max(0, Number(mk.t) - 0.3));
            const p = getActivePlayer(take);
            if (p) try { p.currentTime = st.cursorSec; } catch {}
          });
          const rmBtn = document.createElement("button");
          rmBtn.type = "button";
          rmBtn.className = "perf-marker-rm";
          rmBtn.textContent = "×";
          rmBtn.title = "حذف این نشانگر";
          rmBtn.addEventListener("click", () => {
            const nextMarkers = markers.filter((_, i) => i !== mkIdx);
            void patchTake(take.id, { markers: nextMarkers });
          });
          els.markersRow.append(chip, rmBtn);
        });
      }
    }

    // Takes rack
    if (els.takesCountLabel) {
      els.takesCountLabel.textContent = slideTakes.length
        ? `${toFa(slideTakes.length)} برداشت برای اسلاید ${toFa(sIdx + 1)}`
        : `بدون برداشت برای اسلاید ${toFa(sIdx + 1)}`;
    }
    if (els.takesRack) {
      els.takesRack.innerHTML = "";
      if (!slideTakes.length) {
        const empty = document.createElement("div");
        empty.className = "perf-empty-takes";
        empty.textContent = "هنوز برداشتی برای این اسلاید ضبط نشده است. متن تله‌پرامپتر بالا را بخوانید و «ضبط برداشت جدید» را بزنید.";
        els.takesRack.appendChild(empty);
      } else {
        slideTakes.slice().reverse().forEach((t) => {
          const isActive = t.id === activeId;
          const isSelected = take && t.id === take.id;
          const row = document.createElement("div");
          row.className = "perf-take-row" + (isActive ? " is-active" : "") + (isSelected ? " is-editing" : "");

          const main = document.createElement("div");
          main.className = "perf-take-main";
          main.innerHTML = `
            <strong class="mono-num">برداشت ${toFa(t.takeNumber || 1)}</strong>
            <span class="sep">·</span>
            <span class="mono-num" dir="ltr">${formatClockTime(t.effectiveSec ?? t.durationSec)}</span>
            <span class="sep">·</span>
            <span>${t.hasVideo ? "📹 دوربین" : "🎙️ صدا"}</span>
            ${t.patchedFromTakeId ? '<span class="sep">·</span><span class="perf-tag-patched">اصلاح Punch-In ✓</span>' : ""}
            ${isActive ? '<span class="sep">·</span><span class="perf-tag-active">★ فعال در مونتاژ</span>' : ""}
          `;

          const noteInput = document.createElement("input");
          noteInput.type = "text";
          noteInput.className = "perf-take-note";
          noteInput.placeholder = "یادداشت کوتاه برداشت...";
          noteInput.value = t.note || "";
          noteInput.title = "یادداشت روی این برداشت (با Enter ذخیره می‌شود)";
          noteInput.addEventListener("change", () => {
            if (noteInput.value.trim() !== (t.note || "")) {
              void patchTake(t.id, { note: noteInput.value.trim() });
            }
          });

          const controls = document.createElement("div");
          controls.className = "perf-take-actions";

          const playBtn = document.createElement("button");
          playBtn.type = "button";
          playBtn.className = "btn btn-sm btn-ghost";
          playBtn.textContent = "▶ پخش";
          playBtn.addEventListener("click", () => {
            st.selectedTakeId = t.id;
            render();
            const player = getActivePlayer(t);
            if (player) {
              try {
                player.currentTime = Number(t.trimIn) || 0;
                void player.play();
              } catch {}
            }
          });

          const selBtn = document.createElement("button");
          selBtn.type = "button";
          selBtn.className = "btn btn-sm " + (isSelected ? "btn-active" : "btn-ghost");
          selBtn.textContent = isSelected ? "در حال ویرایش موج" : "ویرایش / Punch-In";
          selBtn.disabled = Boolean(isSelected);
          selBtn.addEventListener("click", () => {
            st.selectedTakeId = t.id;
            st.cursorSec = 0;
            st.playheadSec = 0;
            render();
          });

          const actBtn = document.createElement("button");
          actBtn.type = "button";
          actBtn.className = "btn btn-sm " + (isActive ? "btn-active" : "btn-secondary");
          actBtn.textContent = isActive ? "★ فعال" : "انتخاب بهترین";
          actBtn.disabled = isActive;
          actBtn.addEventListener("click", () => void patchTake(t.id, { setActive: true }));

          const tIn = document.createElement("input");
          tIn.type = "number";
          tIn.dir = "ltr";
          tIn.step = "0.1";
          tIn.min = "0";
          tIn.max = String(t.durationSec || 1);
          tIn.value = String(t.trimIn ?? 0);
          tIn.className = "perf-trim-inp mono-num";
          tIn.title = "برش شروع (ثانیه)";

          const tOut = document.createElement("input");
          tOut.type = "number";
          tOut.dir = "ltr";
          tOut.step = "0.1";
          tOut.min = "0.1";
          tOut.max = String(t.durationSec || 1);
          tOut.value = String(t.trimOut ?? t.durationSec ?? 0);
          tOut.className = "perf-trim-inp mono-num";
          tOut.title = "برش پایان (ثانیه)";

          const trimBtn = document.createElement("button");
          trimBtn.type = "button";
          trimBtn.className = "btn btn-sm btn-ghost";
          trimBtn.textContent = "✂ برش";
          trimBtn.addEventListener("click", () => void patchTake(t.id, {
            trimIn: Number(tIn.value) || 0,
            trimOut: Number(tOut.value) || t.durationSec,
          }));

          const delBtn = document.createElement("button");
          delBtn.type = "button";
          delBtn.className = "btn btn-sm btn-ghost";
          delBtn.textContent = "🗑";
          delBtn.title = "حذف برداشت";
          delBtn.addEventListener("click", () => void deleteTake(t.id));

          controls.append(playBtn, selBtn, actBtn, tIn, tOut, trimBtn, delBtn);
          row.append(main, noteInput, controls);
          els.takesRack.appendChild(row);
        });
      }
    }

    drawWaveform();
    nleTimeline?.refresh();
  }

  function cleanupCaptureHandles() {
    clearTimeout(st.preRollStopTimer);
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
    if (els.camPreview) {
      els.camPreview.srcObject = null;
      els.camPreview.classList.add("hidden");
    }
    if (els.vuFill) els.vuFill.style.width = "0%";
  }

  function dropMarker(label = "خطا") {
    if (st.isRecording) {
      const t = +Math.max(0, (Date.now() - st.recStartedAt) / 1000).toFixed(2);
      st.recMarkers.push({ t, label });
      setStatus(`🚩 علامت خطا در ${formatClockTime(t)} ثبت شد (ادامه بده یا توقف بزن)`, "info");
      return true;
    }
    // Also allow dropping a marker while reviewing an existing take!
    const take = getSelectedTake();
    if (!take) return false;
    const player = getActivePlayer(take);
    const t = +(Number(player?.currentTime || st.playheadSec || st.cursorSec) || 0).toFixed(2);
    const nextMarkers = [...(Array.isArray(take.markers) ? take.markers : []), { t, label }].sort((a, b) => a.t - b.t);
    setCursor(Math.max(0, t - 0.3));
    void patchTake(take.id, { markers: nextMarkers });
    return true;
  }

  async function runPreRollIfEnabled(take) {
    if (!take || !els.chkPreRoll || !els.chkPreRoll.checked) return true;
    const win = computePreRollWindow(st.cursorSec, 2.5, take.durationSec || 10);
    if (!win.hasPreRoll) return true;
    const player = getActivePlayer(take);
    if (!player) return true;

    st.isPreRolling = true;
    render();
    setStatus(`🎧 پیش‌شنوایی (${win.preRollActualSec.toFixed(1)}ث قبل از نقطه اصلاح)... گوش دهید و ادامه را بخوانید`, "info");

    return new Promise((resolve) => {
      try {
        player.currentTime = win.audioStartSec;
        void player.play();
      } catch {
        st.isPreRolling = false;
        resolve(true);
        return;
      }
      const ms = Math.max(250, Math.round(win.preRollActualSec * 1000));
      let settled = false;
      st.countdownAbortFn = () => {
        if (settled) return;
        settled = true;
        clearTimeout(st.preRollStopTimer);
        try { player.pause(); } catch {}
        st.isPreRolling = false;
        resolve(false);
      };
      st.preRollStopTimer = setTimeout(() => {
        if (settled) return;
        settled = true;
        try { player.pause(); } catch {}
        st.isPreRolling = false;
        st.countdownAbortFn = null;
        resolve(true);
      }, ms);
    });
  }

  async function startRecording({ punchTargetTakeId = null, abortPrevious = false } = {}) {
    if (st.isRecording) {
      if (abortPrevious) {
        st.abortCurrentRecording = true;
        stopRecording();
        await new Promise((r) => setTimeout(r, 140));
      } else {
        return;
      }
    }
    if (st.isCountingDown || st.isPreRolling) {
      if (typeof st.countdownAbortFn === "function") st.countdownAbortFn();
      st.isCountingDown = false;
      st.isPreRolling = false;
      if (!abortPrevious) return;
    }

    if (typeof navigator === "undefined" || !navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setStatus("مرورگر این محیط دسترسی به میکروفن ندارد؛ می‌توانید فایل صوتی/ویدیویی را مستقیماً آپلود کنید.", "err");
      return;
    }
    if (typeof MediaRecorder === "undefined") {
      setStatus("MediaRecorder در این مرورگر پشتیبانی نمی‌شود.", "err");
      return;
    }

    pausePlayers();
    st.abortCurrentRecording = false;
    // Presenter hidden ("hide me"): record voice only, never the camera.
    const presenterHidden = typeof document !== "undefined" && document.body && document.body.classList.contains("presenter-hidden");
    const withVideo = Boolean(els.captureMode && els.captureMode.value === "video") && !presenterHidden;
    const countdown = Math.max(0, Number(els.countdownSel?.value) || 0);
    st.punchTargetTakeId = punchTargetTakeId;
    st.recMarkers = [];
    st.chunks = [];

    if (!punchTargetTakeId && els.chkAutoScrollRec && els.chkAutoScrollRec.checked) {
      onRecordingScrollControl({ resetScroll: true, autoScroll: false });
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
        video: withVideo ? { width: { ideal: 1280 }, height: { ideal: 720 } } : false,
      });
      st.mediaStream = stream;

      if (withVideo && els.camPreview) {
        els.camPreview.srcObject = stream;
        els.camPreview.classList.remove("hidden");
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
          const pct = Math.min(100, Math.round(rms * 320));
          if (els.vuFill) els.vuFill.style.width = `${pct}%`;
          st.vuRaf = requestAnimationFrame(tickVu);
        };
        st.vuRaf = requestAnimationFrame(tickVu);
      }

      if (punchTargetTakeId) {
        const targetTake = getSelectedTake();
        const okPre = await runPreRollIfEnabled(targetTake);
        if (!okPre) {
          cleanupCaptureHandles();
          render();
          return;
        }
      } else if (countdown > 0) {
        st.isCountingDown = true;
        render();
        let aborted = false;
        st.countdownAbortFn = () => { aborted = true; };
        for (let c = countdown; c >= 1; c -= 1) {
          if (!st.isCountingDown || aborted) {
            st.isCountingDown = false;
            cleanupCaptureHandles();
            render();
            return;
          }
          setStatus(`شروع ضبط اسلاید ${toFa(currentSlideIndex() + 1)} تا ${toFa(c)} ثانیه دیگر...`, "info");
          await new Promise((r) => setTimeout(r, 1000));
        }
        st.isCountingDown = false;
        st.countdownAbortFn = null;
      }

      const mime = pickSupportedRecorderMime(withVideo);
      const mr = mime ? new MediaRecorder(stream, { mimeType: mime }) : new MediaRecorder(stream);
      st.mediaRecorder = mr;
      mr.ondataavailable = (ev) => {
        if (ev.data && ev.data.size > 0) st.chunks.push(ev.data);
      };
      mr.onstop = () => {
        const elapsed = Math.max(0.2, (Date.now() - st.recStartedAt) / 1000);
        const wasAborted = st.abortCurrentRecording;
        st.abortCurrentRecording = false;
        const liveCues = liveAudioDeck.finishRecordingSession(elapsed);
        const blob = wasAborted ? null : new Blob(st.chunks, { type: mime || (withVideo ? "video/webm" : "audio/webm") });
        cleanupCaptureHandles();
        if (els.chkAutoScrollRec && els.chkAutoScrollRec.checked) {
          onRecordingScrollControl({ autoScroll: false });
        }
        if (blob && blob.size > 0) {
          void uploadBlob(blob, elapsed, withVideo, wasAborted ? null : liveCues);
        } else {
          render();
        }
      };

      st.recStartedAt = Date.now();
      st.isRecording = true;
      if (!punchTargetTakeId) {
        liveAudioDeck.setLiveBgmParams(getSelectedBgmMeta());
        liveAudioDeck.beginRecordingSession();
      }
      if (els.chkAutoScrollRec && els.chkAutoScrollRec.checked) {
        onRecordingScrollControl({ autoScroll: true });
      }
      render();
      setStatus(
        punchTargetTakeId
          ? "● در حال ضبط اصلاحی (Punch-In)... تله‌پرامپتر را بخوانید و پس از پایان [R] یا توقف بزنید"
          : "● در حال ضبط زنده... موزیک [B] · افکت [1..6] · علامت خطا [X] · بازضبط [Shift+R]",
        "ok",
      );

      st.recTimer = setInterval(() => {
        const s = (Date.now() - st.recStartedAt) / 1000;
        if (els.liveTimer) els.liveTimer.textContent = formatClockTime(s);
        updateLiveHud();
      }, 100);

      mr.start(250);
    } catch (err) {
      st.isCountingDown = false;
      st.isPreRolling = false;
      st.isRecording = false;
      cleanupCaptureHandles();
      render();
      setStatus(`خطا در دسترسی به میکروفن/دوربین: ${err.message}`, "err");
    }
  }

  function stopRecording() {
    st.isCountingDown = false;
    st.isPreRolling = false;
    if (typeof st.countdownAbortFn === "function") {
      st.countdownAbortFn();
      st.countdownAbortFn = null;
    }
    if (!st.isRecording || !st.mediaRecorder) {
      cleanupCaptureHandles();
      render();
      return;
    }
    st.isRecording = false;
    try {
      if (st.mediaRecorder.state !== "inactive") st.mediaRecorder.stop();
    } catch {
      cleanupCaptureHandles();
    }
    render();
  }

  async function uploadBlob(blob, durationHintSec, withVideo, liveCues = null) {
    const proj = getProjectName();
    if (!proj || !blob || blob.size === 0) return;
    const sIdx = currentSlideIndex();
    const isPatch = Boolean(st.punchTargetTakeId);
    const slide = getSlides()[sIdx];
    const params = new URLSearchParams({
      slideIndex: String(sIdx),
      stepIndex: String(getActiveStepIndex() || 0),
      ext: ".webm",
      source: withVideo ? "cam+mic" : "mic",
      slideTitle: formatSlideShortTitle(slide, sIdx),
      durationHintSec: String(durationHintSec.toFixed(2)),
      kind: isPatch ? "patch" : "take",
      markers: JSON.stringify(st.recMarkers || []),
    });
    if (isPatch) {
      params.set("targetTakeId", st.punchTargetTakeId);
      params.set("punchStartSec", String(st.cursorSec));
      params.set("punchMode", st.punchMode);
      if (st.punchMode === "replace_range") {
        params.set("punchEndSec", String(st.rangeEndSec));
      }
    }

    const headers = {};
    if (!isPatch && liveCues && ((liveCues.bgmSpans && liveCues.bgmSpans.length) || (liveCues.sfxCues && liveCues.sfxCues.length))) {
      headers["x-live-cues"] = encodeUtf8Base64(liveCues);
    }

    setStatus(isPatch
      ? "در حال برش و وصله خودکار اصلاح با FFmpeg..."
      : "در حال ذخیره ضبط و چیدمان تایم‌لاین تدوین...", "info");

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
      st.punchTargetTakeId = null;
      st.recMarkers = [];
      onManifestUpdated(st.manifest);

      const autoAdvance = Boolean(els.chkAutoAdvance && els.chkAutoAdvance.checked);
      if (!isPatch && autoAdvance) {
        const nextSlide = resolveNextTargetSlide(getSlides(), st.manifest, sIdx, true);
        if (nextSlide !== sIdx) {
          st.activeSlideIdx = nextSlide;
          st.selectedTakeId = null;
          st.cursorSec = 0;
          onJumpToSlide(nextSlide);
          setStatus(`ضبط ذخیره شد ✓ — آمادهٔ ضبط اسلاید ${toFa(nextSlide + 1)}`, "ok");
          render();
          return;
        }
      }
      setStatus(isPatch
        ? "اصلاح با موفقیت روی فایل اصلی وصله شد و فعال گردید ✓"
        : `برداشت ${toFa(json.take.takeNumber || 1)} ذخیره و فعال شد ✓ (می‌توانید بشنوید، Punch-In بزنید یا دوباره بگیرید)`, "ok");
      render();
    } catch (err) {
      setStatus(err.message, "err");
    }
  }

  async function handleExternalUpload() {
    const file = els.uploadInput?.files?.[0];
    if (els.uploadInput) els.uploadInput.value = "";
    const proj = getProjectName();
    if (!file || !proj) return;
    const sIdx = currentSlideIndex();
    const slide = getSlides()[sIdx];
    const dot = file.name.lastIndexOf(".");
    const ext = dot >= 0 ? file.name.slice(dot).toLowerCase() : ".webm";
    const params = new URLSearchParams({
      slideIndex: String(sIdx),
      stepIndex: String(getActiveStepIndex() || 0),
      ext,
      source: "upload",
      slideTitle: formatSlideShortTitle(slide, sIdx),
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
      onManifestUpdated(st.manifest);
      setStatus("فایل برداشت با موفقیت بارگذاری و آمادهٔ اصلاح شد ✓", "ok");
      render();
    } catch (err) {
      setStatus(err.message, "err");
    }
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
      render();
    } catch (err) {
      setStatus(err.message, "err");
    }
  }

  async function deleteTake(takeId) {
    const proj = getProjectName();
    if (!proj) return;
    try {
      const resp = await fetch(`/api/projects/${encodeURIComponent(proj)}/recordings/${encodeURIComponent(takeId)}`, {
        method: "DELETE",
      });
      const json = await resp.json();
      if (!resp.ok || !json.ok) throw new Error(json.error || "خطا در حذف برداشت");
      st.manifest = json.manifest;
      if (st.selectedTakeId === takeId) st.selectedTakeId = null;
      onManifestUpdated(st.manifest);
      setStatus("برداشت حذف شد", "info");
      render();
    } catch (err) {
      setStatus(err.message, "err");
    }
  }

  async function handleAudioLibUpload() {
    const file = els.audioLibUploadInput?.files?.[0];
    if (els.audioLibUploadInput) els.audioLibUploadInput.value = "";
    const proj = getProjectName();
    if (!file || !proj) return;
    const dot = file.name.lastIndexOf(".");
    const ext = dot >= 0 ? file.name.slice(dot).toLowerCase() : ".mp3";
    const stem = (dot >= 0 ? file.name.slice(0, dot) : file.name).slice(0, 48) || "فایل صوتی";
    const isShortSfx = file.size < 450 * 1024;
    const params = new URLSearchParams({
      ext,
      kind: isShortSfx ? "sfx" : "bgm",
      label: stem,
    });
    setStatus(`در حال آپلود فایل صوتی «${stem}»...`, "info");
    try {
      const resp = await fetch(`/api/projects/${encodeURIComponent(proj)}/audio-lib/upload?${params.toString()}`, {
        method: "POST",
        body: file,
      });
      const json = await resp.json();
      if (!resp.ok || !json.ok) throw new Error(json.error || "خطا در آپلود فایل صوتی");
      st.manifest.audioLibrary = json.audioLibrary || [];
      renderBgmSelectOptions();
      renderSfxPads();
      if (json.asset && json.asset.kind !== "sfx" && els.bgmSelect) {
        els.bgmSelect.value = `asset:${json.asset.id}`;
      }
      nleTimeline?.refresh();
      setStatus(`فایل «${stem}» به کتابخانه استودیو اضافه شد ✓`, "ok");
    } catch (err) {
      setStatus(err.message, "err");
    }
  }

  async function renderTakeTimeline(take, voicePreset = "youtube-crisp") {
    const proj = getProjectName();
    if (!proj || !take) return;
    pausePlayers();
    setStatus("⏳ در حال رندر حرفه‌ای NLE با FFmpeg (بهینه‌سازی صدا + فید این/اوت + کاهش خودکار موزیک + افکت‌ها)...", "info");
    try {
      const resp = await fetch(
        `/api/projects/${encodeURIComponent(proj)}/recordings/${encodeURIComponent(take.id)}/render-timeline`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ timeline: take.timeline, voicePreset }),
        },
      );
      const json = await resp.json();
      if (!resp.ok || !json.ok) throw new Error(json.error || "خطا در اعمال تدوین نهایی");
      st.manifest = json.manifest;
      st.selectedTakeId = json.take.id;
      if (els.audioPlayer) delete els.audioPlayer.dataset.mediaUrl;
      if (els.videoPlayer) delete els.videoPlayer.dataset.mediaUrl;
      onManifestUpdated(st.manifest);
      setStatus("تدوین تایم‌لاین و بهینه‌سازی صدا با موفقیت رندر و روی برداشت اعمال شد ✓", "ok");
      render();
    } catch (err) {
      setStatus(err.message, "err");
    }
  }

  async function autoJumpCutTake(take) {
    const proj = getProjectName();
    if (!proj || !take) return;
    pausePlayers();
    setStatus("⚡ در حال تحلیل تطبیقی صدا (۲ مرحله‌ای EBU R128 + پاکت انرژی گفتار) و حذف هوشمند مکث‌ها...", "info");
    try {
      const resp = await fetch(
        `/api/projects/${encodeURIComponent(proj)}/recordings/${encodeURIComponent(take.id)}/auto-trim-silence`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            preset: "balanced",
            adaptive: true,
            applyNow: true,
          }),
        },
      );
      const json = await resp.json();
      if (!resp.ok || !json.ok) throw new Error(json.error || "خطا در حذف خودکار مکث‌ها");
      st.manifest = json.manifest;
      st.selectedTakeId = json.take.id;
      if (els.audioPlayer) delete els.audioPlayer.dataset.mediaUrl;
      if (els.videoPlayer) delete els.videoPlayer.dataset.mediaUrl;
      onManifestUpdated(st.manifest);
      const cuts = Number(json.cutsCount || 0);
      const rem = Number(json.removedSec || 0).toFixed(1);
      const kept = Number(json.keptSec || 0).toFixed(1);
      const thresh = json.adaptiveNoiseDb != null ? `${json.adaptiveNoiseDb}dB` : "تطبیقی";
      if (json.overTrimProtected) {
        setStatus(
          `🛡️ محافظ هوشمند فعال شد: کل فایل گفتار پیوسته تشخیص داده شد و هیچ بخشی از صدای شما حذف نشد (آستانه ${thresh}) ✓`,
          "ok",
        );
      } else if (cuts > 0) {
        setStatus(
          json.bakedNow
            ? `⚡ ${toFa(cuts)} مکث (${toFa(rem)} ثانیه سکوت) با آستانه تطبیقی ${thresh} حذف و فایل جدید (${toFa(kept)} ثانیه) آمادهٔ پخش شد ✓ (امکان بازگشت به فایل خام فعال است)`
            : `⚡ ${toFa(cuts)} مکث شناسایی و ${toFa(rem)} ثانیه سکوت روی V1 کات شد — «🎬 اعمال تدوین نهایی» را بزنید ✓`,
          "ok",
        );
      } else {
        setStatus(`مکث طولانی در این برداشت پیدا نشد (آستانه تطبیقی ${thresh}) ✓`, "ok");
      }
      render();
    } catch (err) {
      setStatus(err.message, "err");
    }
  }

  async function analyzeTakeTelemetry(take, onRecommendPreset = null) {
    const proj = getProjectName();
    if (!proj || !take) return;
    setStatus("📊 در حال آنالیز استاندارد بلندی صدا (LUFS)، پیک دیجیتال و نویز اتاق با FFmpeg EBU R128...", "info");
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
      const tm = json.telemetry;
      take.telemetry = tm;
      if (typeof onRecommendPreset === "function" && tm.recommendedPreset) {
        onRecommendPreset(tm.recommendedPreset);
      }
      setStatus(
        `📊 بلندی: ${tm.integratedLufs} LUFS · پیک: ${tm.peakDb} dB · نویز کف: ${tm.noiseFloorDb} dB — ${tm.qualitySummary} ✓`,
        "ok",
      );
      render();
    } catch (err) {
      setStatus(err.message, "err");
    }
  }

  async function revertTakeToRaw(take) {
    const proj = getProjectName();
    if (!proj || !take) return;
    pausePlayers();
    await patchTake(take.id, { revertRaw: true });
    if (els.audioPlayer) delete els.audioPlayer.dataset.mediaUrl;
    if (els.videoPlayer) delete els.videoPlayer.dataset.mediaUrl;
    setStatus("برداشت به فایل ضبط خام اولیه بازگردانده شد ✓", "ok");
    render();
  }

  function wireDom() {
    if (!els.deck) return;

    if (els.btnBgmToggle) {
      els.btnBgmToggle.addEventListener("click", () => {
        const elapsed = st.isRecording ? Math.max(0, (Date.now() - st.recStartedAt) / 1000) : 0;
        void liveAudioDeck.toggleBgm({ recElapsedSec: elapsed, trackMeta: getSelectedBgmMeta() });
      });
    }
    if (els.bgmSelect) {
      els.bgmSelect.addEventListener("change", () => {
        const meta = getSelectedBgmMeta();
        liveAudioDeck.setLiveBgmParams(meta);
        if (liveAudioDeck.isBgmPlaying()) {
          void liveAudioDeck.startBgmMonitor(meta);
        }
      });
    }
    if (els.bgmVolRange) {
      els.bgmVolRange.addEventListener("input", () => {
        const pct = Math.max(5, Math.min(100, Number(els.bgmVolRange.value) || 28));
        if (els.bgmVolReadout) els.bgmVolReadout.textContent = `${pct}%`;
        liveAudioDeck.setLiveBgmParams({ volume: pct / 100 });
      });
    }
    if (els.bgmFadeInp) {
      els.bgmFadeInp.addEventListener("change", () => {
        const f = Math.max(0, Math.min(6, Number(els.bgmFadeInp.value) || 1.2));
        liveAudioDeck.setLiveBgmParams({ fadeInSec: f, fadeOutSec: f });
      });
    }
    if (els.audioLibUploadInput) {
      els.audioLibUploadInput.addEventListener("change", () => void handleAudioLibUpload());
    }

    renderBgmSelectOptions();
    renderSfxPads();

    nleTimeline = createKdenliveTimelinePanel({
      getTake: getSelectedTake,
      getBuiltinBgm: () => st.builtinBgm,
      getAudioAssets: () => st.manifest.audioLibrary || [],
      getSelectedBgmTrack: getSelectedBgmMeta,
      getSfxCatalog: () => (window.StageSFX && window.StageSFX.CATALOG) || [],
      onTimelineMutated(take) {
        clearTimeout(st.timelineSaveTimer);
        st.timelineSaveTimer = setTimeout(() => {
          const proj = getProjectName();
          if (!proj || !take) return;
          void fetch(`/api/projects/${encodeURIComponent(proj)}/recordings/${encodeURIComponent(take.id)}`, {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ timeline: take.timeline }),
          }).catch(() => {});
        }, 350);
      },
      onRenderTimeline: renderTakeTimeline,
      onAutoJumpCut: autoJumpCutTake,
      onAnalyzeTelemetry: analyzeTakeTelemetry,
      onRevertToRaw: revertTakeToRaw,
      onPlayheadChange(sec) {
        setCursor(sec);
      },
      onToggleMultiTrackPlay(startSec) {
        const take = getSelectedTake();
        if (!take) return;
        if (multiTrackPlayer.isPlaying()) {
          multiTrackPlayer.stop();
        } else {
          const mediaEl = getActivePlayer(take);
          void multiTrackPlayer.start({
            timelineObj: take.timeline,
            mediaEl,
            startSec,
            durationFallback: take.durationSec || 1,
          });
        }
      },
    });

    if (els.deckToggleBtn && els.deckBody) {
      els.deckToggleBtn.addEventListener("click", () => {
        st.collapsed = !st.collapsed;
        els.deckBody.classList.toggle("hidden", st.collapsed);
        els.deckToggleBtn.setAttribute("aria-expanded", st.collapsed ? "false" : "true");
        els.deckToggleBtn.textContent = st.collapsed ? "باز کردن پنل ضبط اسلاید ▾" : "بستن پنل ▴";
        if (!st.collapsed) nleTimeline?.refresh();
      });
    }

    if (els.btnRecordTake) {
      els.btnRecordTake.addEventListener("click", () => {
        if (st.isRecording || st.isCountingDown || st.isPreRolling) stopRecording();
        else void startRecording({ punchTargetTakeId: null });
      });
    }

    if (els.btnQuickRetake) {
      els.btnQuickRetake.addEventListener("click", () => {
        void startRecording({ punchTargetTakeId: null, abortPrevious: true });
      });
    }

    if (els.btnFlagMistake) {
      els.btnFlagMistake.addEventListener("click", () => {
        dropMarker("نیاز به اصلاح");
      });
    }

    if (els.uploadInput) {
      els.uploadInput.addEventListener("change", () => void handleExternalUpload());
    }

    if (els.punchModeSel) {
      els.punchModeSel.addEventListener("change", () => {
        st.punchMode = els.punchModeSel.value === "replace_range" ? "replace_range" : "from_cursor";
        if (els.punchEndWrap) els.punchEndWrap.classList.toggle("hidden", st.punchMode !== "replace_range");
        drawWaveform();
      });
    }

    if (els.punchStartInp) {
      els.punchStartInp.addEventListener("change", () => {
        const take = getSelectedTake();
        const bounded = clampPunchRange(take?.durationSec || 10, els.punchStartInp.value, els.punchEndInp?.value, st.punchMode);
        st.cursorSec = bounded.startSec;
        els.punchStartInp.value = String(bounded.startSec);
        render();
      });
    }

    if (els.punchEndInp) {
      els.punchEndInp.addEventListener("change", () => {
        const take = getSelectedTake();
        const bounded = clampPunchRange(take?.durationSec || 10, els.punchStartInp?.value, els.punchEndInp.value, st.punchMode);
        st.rangeEndSec = bounded.endSec;
        els.punchEndInp.value = String(bounded.endSec);
        drawWaveform();
      });
    }

    if (els.btnPunchIn) {
      els.btnPunchIn.addEventListener("click", () => {
        const take = getSelectedTake();
        if (!take) return;
        if (st.isRecording || st.isCountingDown || st.isPreRolling) stopRecording();
        else void startRecording({ punchTargetTakeId: take.id });
      });
    }

    if (els.waveCanvas) {
      els.waveCanvas.addEventListener("pointerdown", (ev) => {
        const take = getSelectedTake();
        if (!take) return;
        const rect = els.waveCanvas.getBoundingClientRect();
        const ratio = Math.max(0, Math.min(1, (ev.clientX - rect.left) / Math.max(1, rect.width)));
        const sec = +((take.durationSec || 1) * ratio).toFixed(2);
        setCursor(sec);
        nleTimeline?.setPlayhead(sec);
        const p = getActivePlayer(take);
        if (p) try { p.currentTime = sec; } catch {}
        if (els.btnAuditionPre) els.btnAuditionPre.disabled = sec < 0.2;
      });
    }

    if (els.btnPlayTake) {
      els.btnPlayTake.addEventListener("click", () => {
        const take = getSelectedTake();
        const player = getActivePlayer(take);
        if (!player) return;
        clearTimeout(st.auditionStopTimer);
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
    }

    if (els.btnAuditionPre) {
      els.btnAuditionPre.addEventListener("click", () => {
        const take = getSelectedTake();
        const player = getActivePlayer(take);
        if (!take || !player) return;
        const win = computePreRollWindow(st.cursorSec, 2.5, take.durationSec || 10);
        if (!win.hasPreRoll) return;
        clearTimeout(st.auditionStopTimer);
        try {
          player.currentTime = win.audioStartSec;
          void player.play();
          st.auditionStopTimer = setTimeout(() => {
            try { player.pause(); } catch {}
          }, Math.round(win.preRollActualSec * 1000));
        } catch {}
      });
    }

    const syncPlayerTime = (player) => {
      if (multiTrackPlayer.isPlaying()) return;
      st.playheadSec = Number(player.currentTime) || 0;
      if (els.btnPlayTake) els.btnPlayTake.textContent = player.paused ? "▶ پخش از مکان‌نما" : "⏸ مکث پخش";
      drawWaveform();
      nleTimeline?.setPlayhead(st.playheadSec);
    };
    [els.audioPlayer, els.videoPlayer].forEach((p) => {
      if (!p) return;
      p.addEventListener("timeupdate", () => syncPlayerTime(p));
      p.addEventListener("play", () => syncPlayerTime(p));
      p.addEventListener("pause", () => syncPlayerTime(p));
      p.addEventListener("ended", () => syncPlayerTime(p));
    });

    if (els.btnOpenStitch) {
      els.btnOpenStitch.addEventListener("click", () => onOpenFullStudio(currentSlideIndex()));
    }
  }

  wireDom();

  return {
    setManifest(manifest) {
      if (manifest && typeof manifest === "object") {
        st.manifest = manifest;
        renderBgmSelectOptions();
        renderSfxPads();
        void loadAudioLibrary(false);
        render();
      }
    },
    refreshAudioLibrary() {
      void loadAudioLibrary(true);
    },
    syncSlideContext(slideIdx) {
      if (Number.isFinite(Number(slideIdx)) && Number(slideIdx) >= 0) {
        if (st.activeSlideIdx !== Number(slideIdx)) {
          st.activeSlideIdx = Number(slideIdx);
          st.selectedTakeId = null;
          st.cursorSec = 0;
          st.playheadSec = 0;
          pausePlayers();
        }
      }
      void loadAudioLibrary(false);
      render();
    },
    triggerRecordToggle() {
      if (st.isRecording || st.isCountingDown || st.isPreRolling) stopRecording();
      else void startRecording({ punchTargetTakeId: null });
    },
    triggerQuickRetake() {
      void startRecording({ punchTargetTakeId: null, abortPrevious: true });
    },
    triggerPunchInFromCursor() {
      const take = getSelectedTake();
      if (!take) return false;
      if (st.isRecording || st.isCountingDown || st.isPreRolling) stopRecording();
      else void startRecording({ punchTargetTakeId: take.id });
      return true;
    },
    triggerBgmToggle() {
      const elapsed = st.isRecording ? Math.max(0, (Date.now() - st.recStartedAt) / 1000) : 0;
      void liveAudioDeck.toggleBgm({ recElapsedSec: elapsed, trackMeta: getSelectedBgmMeta() });
    },
    triggerQuickSfxIndex(idx) {
      const items = buildQuickPadItems();
      const item = items[idx];
      if (!item) return false;
      const pads = els.liveSfxPads?.querySelectorAll(".perf-sfx-pad");
      const pad = pads?.[idx];
      if (pad) {
        pad.classList.add("is-fired");
        setTimeout(() => pad.classList.remove("is-fired"), 220);
      }
      const elapsed = st.isRecording ? Math.max(0, (Date.now() - st.recStartedAt) / 1000) : 0;
      void liveAudioDeck.triggerSfx({
        sfxId: item.assetId ? "custom" : item.id,
        assetId: item.assetId || null,
        mediaUrl: item.mediaUrl || null,
        label: item.label,
        icon: item.icon || "💥",
        volume: 0.85,
        durationSec: item.durationSec || 0.75,
        recElapsedSec: elapsed,
      });
      return true;
    },
    setNleTool(tool) {
      nleTimeline?.setTool(tool);
    },
    dropMarker,
    isRecordingActive: () => st.isRecording || st.isCountingDown || st.isPreRolling,
    getTimelineController: () => nleTimeline,
  };
}
