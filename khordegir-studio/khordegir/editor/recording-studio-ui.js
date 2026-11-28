/**
 * Khordegir Studio — Shared Per-Slide Recording, Mistake Punch-In & FFmpeg Stitch Studio UI
 * Plain ES module (zero dependencies), used by both /editor/ and /obs/.
 * Backed by /api/projects/:name/recordings/* (real FFmpeg splice & stitch-export).
 */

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
      const eff = Number(chosen.effectiveSec ?? chosen.durationSec) || 0;
      totalEffectiveSec += Math.max(0, eff);
    }
  }

  return {
    totalSlides,
    coveredSlides,
    activeBySlide,
    totalEffectiveSec: +totalEffectiveSec.toFixed(2),
  };
}

export function clampPunchRange(durationSec, startSec, endSec, mode = "from_cursor") {
  const dur = Math.max(0.1, Number(durationSec) || 0.1);
  const start = +Math.max(0, Math.min(dur - 0.05, Number(startSec) || 0)).toFixed(2);
  const cleanMode = mode === "replace_range" ? "replace_range" : "from_cursor";
  let end = dur;
  if (cleanMode === "replace_range") {
    const rawEnd = endSec != null && Number.isFinite(Number(endSec)) ? Number(endSec) : Math.min(dur, start + 2.0);
    end = +Math.max(start + 0.15, Math.min(dur, rawEnd)).toFixed(2);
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

function ensureStudioStyles() {
  if (typeof document === "undefined" || document.getElementById("recStudioInjectedCss")) return;
  const st = document.createElement("style");
  st.id = "recStudioInjectedCss";
  st.textContent = `
    .rec-modal-backdrop { position: fixed; inset: 0; z-index: 1200; background: rgba(4, 7, 14, 0.78); backdrop-filter: blur(8px); display: flex; align-items: center; justify-content: center; padding: 18px; }
    .rec-modal-backdrop.hidden { display: none !important; }
    .rec-modal-card { width: min(1240px, 96vw); max-height: 92vh; background: #0f1522; color: #f8fafc; border: 1px solid rgba(255,255,255,0.14); border-radius: 16px; display: flex; flex-direction: column; overflow: hidden; box-shadow: 0 32px 80px rgba(0,0,0,0.65); direction: rtl; font-family: "Vazirmatn", system-ui, sans-serif; }
    .rec-modal-head { padding: 12px 18px; background: #141c2d; border-bottom: 1px solid rgba(255,255,255,0.09); display: flex; align-items: center; justify-content: space-between; gap: 12px; }
    .rec-modal-head h3 { margin: 0; font-size: 16px; font-weight: 800; display: flex; align-items: center; gap: 8px; }
    .rec-head-meta { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
    .rec-pill { background: rgba(245, 183, 0, 0.14); color: #fcd34d; border: 1px solid rgba(245, 183, 0, 0.35); border-radius: 999px; padding: 3px 10px; font-size: 11.5px; font-weight: 700; }
    .rec-pill.ok { background: rgba(16, 185, 129, 0.15); color: #6ee7b7; border-color: rgba(16, 185, 129, 0.4); }
    .rec-modal-body { display: grid; grid-template-columns: 270px minmax(0, 1fr); flex: 1; min-height: 0; overflow: hidden; }
    .rec-slides-rail { border-left: 1px solid rgba(255,255,255,0.09); background: #0b101b; overflow-y: auto; padding: 10px; display: flex; flex-direction: column; gap: 6px; }
    .rec-slide-btn { width: 100%; text-align: right; background: #131b2b; color: #e2e8f0; border: 1px solid rgba(255,255,255,0.08); border-radius: 10px; padding: 8px 10px; cursor: pointer; font-family: inherit; transition: border-color 0.15s, background 0.15s; display: flex; flex-direction: column; gap: 4px; }
    .rec-slide-btn:hover { background: #1a2438; }
    .rec-slide-btn.active { border-color: #f5b700; background: rgba(245, 183, 0, 0.12); }
    .rec-slide-btn-top { display: flex; justify-content: space-between; align-items: center; gap: 6px; font-size: 12px; font-weight: 700; }
    .rec-slide-btn-sub { display: flex; justify-content: space-between; font-size: 11px; color: #94a3b8; }
    .rec-dot { width: 8px; height: 8px; border-radius: 50%; background: #475569; flex-shrink: 0; }
    .rec-dot.has { background: #10b981; box-shadow: 0 0 8px rgba(16,185,129,0.7); }
    .rec-workspace { overflow-y: auto; padding: 14px 18px; display: flex; flex-direction: column; gap: 14px; }
    .rec-box { background: #131b2b; border: 1px solid rgba(255,255,255,0.09); border-radius: 12px; padding: 12px 14px; display: flex; flex-direction: column; gap: 10px; }
    .rec-box-head { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; }
    .rec-box-head h4 { margin: 0; font-size: 13.5px; font-weight: 800; color: #f8fafc; }
    .rec-toolbar { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
    .rec-btn { display: inline-flex; align-items: center; justify-content: center; gap: 6px; border-radius: 8px; border: 1px solid rgba(255,255,255,0.14); background: #1c263b; color: #f8fafc; padding: 6px 12px; font-family: inherit; font-size: 12px; font-weight: 700; cursor: pointer; text-decoration: none; }
    .rec-btn:hover:not(:disabled) { background: #26334e; }
    .rec-btn:disabled { opacity: 0.45; cursor: not-allowed; }
    .rec-btn-amber { background: #f5b700; color: #090d14; border-color: #f5b700; }
    .rec-btn-amber:hover:not(:disabled) { background: #fbbf24; }
    .rec-btn-danger { background: #b91c1c; color: #fff; border-color: #ef4444; }
    .rec-btn-danger.pulsing { animation: recPulse 1.1s infinite; }
    .rec-btn-good { background: rgba(16, 185, 129, 0.18); color: #6ee7b7; border-color: rgba(16, 185, 129, 0.45); }
    @keyframes recPulse { 0%,100%{ box-shadow: 0 0 0 0 rgba(239,68,68,0.55);} 50%{ box-shadow: 0 0 0 8px rgba(239,68,68,0);} }
    .rec-vu-track { height: 10px; border-radius: 999px; background: #090d16; border: 1px solid rgba(255,255,255,0.08); overflow: hidden; flex: 1; min-width: 120px; }
    .rec-vu-fill { height: 100%; width: 0%; background: linear-gradient(90deg, #10b981, #f5b700, #ef4444); transition: width 0.06s linear; }
    .rec-script-cue { background: #0c121e; border: 1px solid rgba(255,255,255,0.08); border-radius: 9px; padding: 8px 12px; font-size: 13px; line-height: 1.65; color: #cbd5e1; max-height: 82px; overflow-y: auto; }
    .rec-wave-wrap { position: relative; background: #090d16; border: 1px solid rgba(255,255,255,0.1); border-radius: 10px; padding: 8px; }
    .rec-wave-canvas { width: 100%; height: 92px; display: block; cursor: crosshair; }
    .rec-markers-row { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
    .rec-marker-chip { background: rgba(239, 68, 68, 0.16); border: 1px solid rgba(239, 68, 68, 0.45); color: #fca5a5; border-radius: 999px; padding: 3px 9px; font-size: 11px; cursor: pointer; font-family: inherit; }
    .rec-marker-chip:hover { background: rgba(239, 68, 68, 0.3); }
    .rec-punch-box { background: rgba(245, 183, 0, 0.06); border: 1px solid rgba(245, 183, 0, 0.25); border-radius: 10px; padding: 10px 12px; display: flex; flex-direction: column; gap: 8px; }
    .rec-takes-list { display: flex; flex-direction: column; gap: 8px; }
    .rec-take-row { background: #0e1422; border: 1px solid rgba(255,255,255,0.08); border-radius: 10px; padding: 9px 11px; display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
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

  const st = {
    open: false,
    manifest: { version: 1, activeTakeBySlide: {}, stitchConfig: {}, takes: [], exports: [] },
    selectedSlideIdx: 0,
    selectedTakeId: null,
    cursorSec: 0,
    rangeEndSec: 2,
    punchMode: "from_cursor",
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
    playheadSec: 0,
    builtinBgm: [],
    audioAssets: [],
    lastThumb: null,
  };

  let backdrop = null;
  let dom = {};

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
          <h3 id="recStudioTitle">🎬 استودیو ضبط اسلایدها، اصلاح خطا (Punch-In) و مونتاژ نهایی</h3>
          <div class="rec-head-meta">
            <span id="recCoveragePill" class="rec-pill">۰ از ۰ اسلاید</span>
            <span id="recDurationPill" class="rec-pill ok mono-num" dir="ltr">00:00.0</span>
            <button id="recBtnClose" type="button" class="rec-btn">بستن ✕</button>
          </div>
        </div>
        <div class="rec-modal-body">
          <aside id="recSlidesRail" class="rec-slides-rail" aria-label="اسلایدها"></aside>
          <section class="rec-workspace">
            <div id="recStatusBanner" class="rec-status-msg hidden"></div>

            <!-- 1. Live Per-Slide Recorder -->
            <div class="rec-box">
              <div class="rec-box-head">
                <h4 id="recSlideHeading">ضبط برای اسلاید ۱</h4>
                <div class="rec-toolbar">
                  <select id="recCaptureMode" class="rec-input" title="نوع ضبط">
                    <option value="audio">🎙️ فقط صدا (میکروفون)</option>
                    <option value="video">📹 تصویر دوربین + صدا</option>
                  </select>
                  <select id="recCountdownSel" class="rec-input" title="شمارش معکوس">
                    <option value="0">بدون مکث</option>
                    <option value="2" selected>۲ ثانیه شمارش</option>
                    <option value="3">۳ ثانیه شمارش</option>
                  </select>
                  <label class="rec-btn" style="cursor:pointer;">
                    📁 آپلود فایل
                    <input id="recUploadFile" type="file" accept="audio/*,video/*" style="display:none;">
                  </label>
                </div>
              </div>
              <div id="recSlideScriptCue" class="rec-script-cue"></div>
              <div class="rec-toolbar">
                <button id="recBtnStartStop" type="button" class="rec-btn rec-btn-danger">● شروع ضبط این اسلاید</button>
                <button id="recBtnFlagMistake" type="button" class="rec-btn" disabled title="در هنگام تپق یا خطا کلیک کنید تا زمانش علامت‌گذاری شود">🚩 علامت خطا (این لحظه)</button>
                <span id="recLiveTimer" class="rec-pill mono-num" dir="ltr">00:00.0</span>
                <div class="rec-vu-track"><div id="recVuFill" class="rec-vu-fill"></div></div>
                <video id="recCamLivePreview" class="rec-cam-preview hidden" muted playsinline autoplay></video>
              </div>
            </div>

            <!-- 2. Waveform, Playback & Mistake Punch-In Editor -->
            <div class="rec-box">
              <div class="rec-box-head">
                <h4>ویرایشگر موج صدا و اصلاح سریع خطا (Mistake Punch-In)</h4>
                <div class="rec-toolbar">
                  <button id="recBtnPlayTake" type="button" class="rec-btn" disabled>▶ پخش برداشت</button>
                  <span id="recCursorReadout" class="rec-pill mono-num" dir="ltr">مکان‌نما: 00:00.0</span>
                </div>
              </div>
              <div class="rec-wave-wrap">
                <canvas id="recWaveCanvas" class="rec-wave-canvas" width="840" height="92"></canvas>
              </div>
              <div id="recMediaPlayerWrap" class="hidden">
                <audio id="recAudioPlayer" controls style="width:100%;height:34px;"></audio>
                <video id="recVideoPlayer" controls class="hidden" style="width:100%;max-height:220px;border-radius:8px;background:#000;"></video>
              </div>
              <div id="recMarkersRow" class="rec-markers-row"></div>
              <div id="recPunchBox" class="rec-punch-box">
                <div class="rec-toolbar" style="justify-content:space-between;">
                  <strong style="font-size:12.5px;color:#fcd34d;">🔁 وسط ضبط اشتباه گفتید؟ دقیقاً از روی نمودار بالا جای خطا را بزنید و اصلاحش را ضبط کنید (FFmpeg خودکار وصله می‌زند):</strong>
                </div>
                <div class="rec-toolbar">
                  <label style="font-size:11.5px;display:flex;align-items:center;gap:5px;">
                    روش اصلاح:
                    <select id="recPunchModeSel" class="rec-input">
                      <option value="from_cursor">از این مکان‌نما تا آخر دوباره بخوان (From Cursor)</option>
                      <option value="replace_range">فقط همین بازه خطا را جایگزین کن (Replace Range)</option>
                    </select>
                  </label>
                  <label style="font-size:11.5px;display:flex;align-items:center;gap:4px;">
                    شروع خطا (ثانیه):
                    <input id="recPunchStartInp" type="number" dir="ltr" step="0.1" min="0" value="0" class="rec-input" style="width:76px;">
                  </label>
                  <label id="recPunchEndWrap" class="hidden" style="font-size:11.5px;display:flex;align-items:center;gap:4px;">
                    پایان خطا (ثانیه):
                    <input id="recPunchEndInp" type="number" dir="ltr" step="0.1" min="0.2" value="2" class="rec-input" style="width:76px;">
                  </label>
                  <button id="recBtnPunchIn" type="button" class="rec-btn rec-btn-amber" disabled>🔁 ضبط اصلاحی از این نقطه</button>
                </div>
              </div>
              <div id="recTakesList" class="rec-takes-list"></div>
            </div>

            <!-- 3. Multi-Slide FFmpeg + Chromium Zero-Editor Production Suite -->
            <div class="rec-box">
              <div class="rec-box-head">
                <h4>🎬 مونتاژ هوشمند و خروجی نهایی استودیو (بدون نیاز به ادیتور و نرم‌افزار جانبی)</h4>
                <span id="recStitchSummary" class="rec-pill">۰ بخش فعال آمادهٔ اتصال</span>
              </div>

              <div class="rec-recipes-row" aria-label="پریست‌های سریع یک‌کلیک">
                <span style="font-size:12px;color:#fcd34d;font-weight:700;">⚡ دستور پخت فوری:</span>
                <button id="recRecipeYoutube" type="button" class="rec-recipe-btn active">🎬 ویدیوی کامل یوتیوب (16:9)</button>
                <button id="recRecipeShorts" type="button" class="rec-recipe-btn">📱 شورتس / ریلز (9:16)</button>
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
                  <span>موزیک پس‌زمینه سراسری (با کاهش خودکار زیر صدا)</span>
                  <select id="recGlobalBgm" class="rec-input">
                    <option value="">بدون موزیک سراسری (فقط موزیک تایم‌لاین)</option>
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
                  <span>هم‌ترازی استاندارد بلندی صدا (Loudnorm EBU R128 · -16 LUFS)</span>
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
      </div>
    `;
    document.body.appendChild(backdrop);

    dom = {
      btnClose: backdrop.querySelector("#recBtnClose"),
      coveragePill: backdrop.querySelector("#recCoveragePill"),
      durationPill: backdrop.querySelector("#recDurationPill"),
      slidesRail: backdrop.querySelector("#recSlidesRail"),
      statusBanner: backdrop.querySelector("#recStatusBanner"),
      slideHeading: backdrop.querySelector("#recSlideHeading"),
      captureMode: backdrop.querySelector("#recCaptureMode"),
      countdownSel: backdrop.querySelector("#recCountdownSel"),
      uploadFile: backdrop.querySelector("#recUploadFile"),
      slideScriptCue: backdrop.querySelector("#recSlideScriptCue"),
      btnStartStop: backdrop.querySelector("#recBtnStartStop"),
      btnFlagMistake: backdrop.querySelector("#recBtnFlagMistake"),
      liveTimer: backdrop.querySelector("#recLiveTimer"),
      vuFill: backdrop.querySelector("#recVuFill"),
      camLivePreview: backdrop.querySelector("#recCamLivePreview"),
      btnPlayTake: backdrop.querySelector("#recBtnPlayTake"),
      cursorReadout: backdrop.querySelector("#recCursorReadout"),
      waveCanvas: backdrop.querySelector("#recWaveCanvas"),
      mediaPlayerWrap: backdrop.querySelector("#recMediaPlayerWrap"),
      audioPlayer: backdrop.querySelector("#recAudioPlayer"),
      videoPlayer: backdrop.querySelector("#recVideoPlayer"),
      markersRow: backdrop.querySelector("#recMarkersRow"),
      punchModeSel: backdrop.querySelector("#recPunchModeSel"),
      punchStartInp: backdrop.querySelector("#recPunchStartInp"),
      punchEndWrap: backdrop.querySelector("#recPunchEndWrap"),
      punchEndInp: backdrop.querySelector("#recPunchEndInp"),
      btnPunchIn: backdrop.querySelector("#recBtnPunchIn"),
      takesList: backdrop.querySelector("#recTakesList"),
      stitchSummary: backdrop.querySelector("#recStitchSummary"),
      recipeYoutube: backdrop.querySelector("#recRecipeYoutube"),
      recipeShorts: backdrop.querySelector("#recRecipeShorts"),
      recipePodcast: backdrop.querySelector("#recRecipePodcast"),
      renderMode: backdrop.querySelector("#recRenderMode"),
      cameraMode: backdrop.querySelector("#recCameraMode"),
      voicePreset: backdrop.querySelector("#recVoicePreset"),
      captionStyle: backdrop.querySelector("#recCaptionStyle"),
      globalBgm: backdrop.querySelector("#recGlobalBgm"),
      exportFormat: backdrop.querySelector("#recExportFormat"),
      videoTransition: backdrop.querySelector("#recVideoTransition"),
      colorGrade: backdrop.querySelector("#recColorGrade"),
      pacingSpeed: backdrop.querySelector("#recPacingSpeed"),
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

    dom.btnStartStop.addEventListener("click", () => {
      if (st.isRecording || st.isCountingDown) stopLiveRecording();
      else void startLiveRecording(null);
    });
    dom.btnFlagMistake.addEventListener("click", () => dropLiveMarker("نیاز به اصلاح"));
    dom.uploadFile.addEventListener("change", () => void handleExternalUpload());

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

    dom.punchModeSel.addEventListener("change", () => {
      st.punchMode = dom.punchModeSel.value === "replace_range" ? "replace_range" : "from_cursor";
      dom.punchEndWrap.classList.toggle("hidden", st.punchMode !== "replace_range");
      drawWaveform();
    });
    dom.punchStartInp.addEventListener("change", () => {
      const take = getSelectedTake();
      const bounded = clampPunchRange(take?.durationSec || 10, dom.punchStartInp.value, dom.punchEndInp.value, st.punchMode);
      st.cursorSec = bounded.startSec;
      dom.punchStartInp.value = String(bounded.startSec);
      drawWaveform();
      updateCursorUi();
    });
    dom.punchEndInp.addEventListener("change", () => {
      const take = getSelectedTake();
      const bounded = clampPunchRange(take?.durationSec || 10, dom.punchStartInp.value, dom.punchEndInp.value, st.punchMode);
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

    dom.waveCanvas.addEventListener("pointerdown", (ev) => {
      const take = getSelectedTake();
      if (!take) return;
      const rect = dom.waveCanvas.getBoundingClientRect();
      const ratio = Math.max(0, Math.min(1, (ev.clientX - rect.left) / Math.max(1, rect.width)));
      const sec = +((take.durationSec || 1) * ratio).toFixed(2);
      setCursor(sec);
      const player = getActivePlayer(take);
      if (player) {
        try { player.currentTime = sec; } catch {}
      }
    });

    dom.btnPlayTake.addEventListener("click", () => {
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
      st.playheadSec = Number(player.currentTime) || 0;
      dom.btnPlayTake.textContent = player.paused ? "▶ پخش برداشت" : "⏸ مکث پخش";
      drawWaveform();
    };
    [dom.audioPlayer, dom.videoPlayer].forEach((p) => {
      p.addEventListener("timeupdate", () => syncPlayerTime(p));
      p.addEventListener("play", () => syncPlayerTime(p));
      p.addEventListener("pause", () => syncPlayerTime(p));
      p.addEventListener("ended", () => syncPlayerTime(p));
    });

    dom.btnStitchExport.addEventListener("click", () => void runStitchExport());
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

  function setCursor(sec) {
    const take = getSelectedTake();
    const bounded = clampPunchRange(take?.durationSec || 10, sec, st.rangeEndSec, st.punchMode);
    st.cursorSec = bounded.startSec;
    st.playheadSec = bounded.startSec;
    if (st.punchMode === "replace_range" && st.rangeEndSec <= st.cursorSec + 0.15) {
      st.rangeEndSec = bounded.endSec;
    }
    if (dom.punchStartInp) dom.punchStartInp.value = String(st.cursorSec);
    if (dom.punchEndInp) dom.punchEndInp.value = String(st.rangeEndSec);
    updateCursorUi();
    drawWaveform();
  }

  function updateCursorUi() {
    if (dom.cursorReadout) {
      dom.cursorReadout.textContent = `مکان‌نما: ${formatClockTime(st.cursorSec)}`;
    }
  }

  function populateGlobalBgmSelect() {
    if (!dom.globalBgm) return;
    const prev = dom.globalBgm.value;
    dom.globalBgm.innerHTML = "";
    const noneOpt = document.createElement("option");
    noneOpt.value = "";
    noneOpt.textContent = "بدون موزیک سراسری (فقط موزیک تایم‌لاین)";
    dom.globalBgm.appendChild(noneOpt);

    (st.builtinBgm || []).forEach((trk) => {
      const opt = document.createElement("option");
      opt.value = `track:${trk.id}`;
      opt.textContent = `🎵 ${trk.label}`;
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
          st.audioAssets = libJson.assets || [];
          populateGlobalBgmSelect();
        }
      }
      if (recResp.ok && json.ok && json.manifest) {
        st.manifest = json.manifest;
        onManifestUpdated(st.manifest);
        renderAll();
      }
    } catch {
      // keep existing state cleanly
    }
  }

  function drawWaveform() {
    const canvas = dom.waveCanvas;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const w = canvas.width;
    const h = canvas.height;
    ctx.clearRect(0, 0, w, h);

    ctx.fillStyle = "#090d16";
    ctx.fillRect(0, 0, w, h);

    const take = getSelectedTake();
    if (!take) {
      ctx.fillStyle = "#64748b";
      ctx.font = "13px Vazirmatn, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText("هنوز برداشتی برای این اسلاید ثبت نشده است — دکمه ضبط را بزنید یا فایل آپلود کنید", w / 2, h / 2 + 5);
      return;
    }

    const dur = Math.max(0.1, Number(take.durationSec) || 0.1);
    const peaks = Array.isArray(take.peaks) && take.peaks.length ? take.peaks : new Array(100).fill(0.18);
    const barW = w / peaks.length;

    // Trim shading
    const trimInX = ((Number(take.trimIn) || 0) / dur) * w;
    const trimOutX = (((take.trimOut != null ? Number(take.trimOut) : dur)) / dur) * w;
    if (trimInX > 0) {
      ctx.fillStyle = "rgba(0,0,0,0.48)";
      ctx.fillRect(0, 0, trimInX, h);
    }
    if (trimOutX < w) {
      ctx.fillStyle = "rgba(0,0,0,0.48)";
      ctx.fillRect(trimOutX, 0, w - trimOutX, h);
    }

    // Punch-in range highlight
    const curX = (Math.min(dur, st.cursorSec) / dur) * w;
    if (st.punchMode === "replace_range") {
      const endX = (Math.min(dur, Math.max(st.cursorSec + 0.1, st.rangeEndSec)) / dur) * w;
      ctx.fillStyle = "rgba(239, 68, 68, 0.22)";
      ctx.fillRect(curX, 0, Math.max(4, endX - curX), h);
    } else if (curX > 0 && curX < w) {
      ctx.fillStyle = "rgba(245, 183, 0, 0.10)";
      ctx.fillRect(curX, 0, w - curX, h);
    }

    // Center line
    ctx.strokeStyle = "rgba(255,255,255,0.08)";
    ctx.beginPath();
    ctx.moveTo(0, h / 2);
    ctx.lineTo(w, h / 2);
    ctx.stroke();

    // Waveform bars
    for (let i = 0; i < peaks.length; i += 1) {
      const amp = Math.max(0.06, Math.min(1, Number(peaks[i]) || 0));
      const bh = amp * (h * 0.78);
      const x = i * barW;
      const inKeepZone = st.punchMode === "from_cursor" ? x <= curX : (x < curX || x > (st.rangeEndSec / dur) * w);
      ctx.fillStyle = inKeepZone ? "#34d399" : "#f59e0b";
      ctx.fillRect(x + 1, (h - bh) / 2, Math.max(1.5, barW - 2), bh);
    }

    // Mistake markers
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
      ctx.arc(mx, 8, 4, 0, Math.PI * 2);
      ctx.fill();
    });

    // Cursor line (amber) + playhead (cyan)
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
      btn.addEventListener("click", () => {
        st.selectedSlideIdx = i;
        st.selectedTakeId = activeTake ? activeTake.id : null;
        st.cursorSec = 0;
        st.playheadSec = 0;
        onSelectSlide(i);
        renderWorkspace();
        renderSlidesRail();
      });
      dom.slidesRail.appendChild(btn);
    }
  }

  function renderWorkspace() {
    const slides = getSlides();
    const slide = slides[st.selectedSlideIdx] || null;
    dom.slideHeading.textContent = `ضبط و ویرایش اسلاید ${toFa(st.selectedSlideIdx + 1)}`;
    const sayText = slide && (slide.say || (Array.isArray(slide.steps) ? slide.steps.map((x) => x?.say || x).filter(Boolean).join(" ") : ""));
    dom.slideScriptCue.textContent = sayText || "（متن گفتار (say) برای این اسلاید نوشته نشده — می‌توانید آزاد صحبت کنید）";

    const take = getSelectedTake();
    const slideTakes = getTakesForSlide(st.selectedSlideIdx);
    const activeId = st.manifest.activeTakeBySlide?.[String(st.selectedSlideIdx)];

    dom.btnPlayTake.disabled = !take;
    dom.btnPunchIn.disabled = !take || st.isRecording || st.isCountingDown;

    if (take) {
      dom.mediaPlayerWrap.classList.remove("hidden");
      if (take.hasVideo) {
        dom.videoPlayer.classList.remove("hidden");
        dom.audioPlayer.classList.add("hidden");
        if (dom.videoPlayer.dataset.takeId !== take.id) {
          dom.videoPlayer.dataset.takeId = take.id;
          dom.videoPlayer.src = take.mediaUrl;
        }
      } else {
        dom.audioPlayer.classList.remove("hidden");
        dom.videoPlayer.classList.add("hidden");
        if (dom.audioPlayer.dataset.takeId !== take.id) {
          dom.audioPlayer.dataset.takeId = take.id;
          dom.audioPlayer.src = take.mediaUrl;
        }
      }
      dom.punchStartInp.max = String(Math.max(0.1, (take.durationSec || 1) - 0.05).toFixed(2));
      dom.punchEndInp.max = String((take.durationSec || 1).toFixed(2));
      dom.punchStartInp.value = String(st.cursorSec);
      dom.punchEndInp.value = String(Math.min(take.durationSec || 1, Math.max(st.cursorSec + 0.2, st.rangeEndSec)));
    } else {
      dom.mediaPlayerWrap.classList.add("hidden");
    }

    // Markers chips
    dom.markersRow.innerHTML = "";
    const markers = take && Array.isArray(take.markers) ? take.markers : [];
    if (markers.length) {
      const lbl = document.createElement("span");
      lbl.style.cssText = "font-size:11.5px;color:#94a3b8;";
      lbl.textContent = "نقاط خطای علامت‌گذاری‌شده (کلیک = پرش و اصلاح):";
      dom.markersRow.appendChild(lbl);
      markers.forEach((mk) => {
        const chip = document.createElement("button");
        chip.type = "button";
        chip.className = "rec-marker-chip mono-num";
        chip.textContent = `🚩 ${formatClockTime(mk.t)} · ${mk.label || "خطا"}`;
        chip.addEventListener("click", () => {
          setCursor(Math.max(0, Number(mk.t) - 0.3));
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
        info.innerHTML = `
          <strong>برداشت ${toFa(t.takeNumber || 1)}</strong>
          <span class="mono-num" dir="ltr">${formatClockTime(t.effectiveSec ?? t.durationSec)}</span>
          <span style="color:#94a3b8;">${t.hasVideo ? "📹 ویدیو" : "🎙️ صدا"}</span>
          ${t.patchedFromTakeId ? '<span class="rec-pill">اصلاح‌شده Punch-In ✓</span>' : ""}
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
          st.selectedTakeId = t.id;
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
      onManifestUpdated(st.manifest);
      setStatus("فایل برداشت با موفقیت بارگذاری و آمادهٔ ویرایش شد ✓", "ok");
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
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
        video: withVideo ? { width: { ideal: 1280 }, height: { ideal: 720 } } : false,
      });
      st.mediaStream = stream;

      if (withVideo && dom.camLivePreview) {
        dom.camLivePreview.srcObject = stream;
        dom.camLivePreview.classList.remove("hidden");
      }

      // Live VU meter via Web Audio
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
          if (dom.vuFill) dom.vuFill.style.width = `${pct}%`;
          st.vuRaf = requestAnimationFrame(tickVu);
        };
        st.vuRaf = requestAnimationFrame(tickVu);
      }

      if (countdown > 0) {
        st.isCountingDown = true;
        for (let c = countdown; c >= 1; c -= 1) {
          if (!st.isCountingDown) {
            cleanupCaptureHandles();
            return;
          }
          setStatus(punchTargetTakeId
            ? `شروع ضبط اصلاحی تا ${toFa(c)} ثانیه دیگر...`
            : `شروع ضبط اسلاید تا ${toFa(c)} ثانیه دیگر...`, "info");
          await new Promise((r) => setTimeout(r, 1000));
        }
        st.isCountingDown = false;
      }

      const mime = pickSupportedRecorderMime(withVideo);
      const mr = mime ? new MediaRecorder(stream, { mimeType: mime }) : new MediaRecorder(stream);
      st.mediaRecorder = mr;
      mr.ondataavailable = (ev) => {
        if (ev.data && ev.data.size > 0) st.chunks.push(ev.data);
      };
      mr.onstop = () => {
        const elapsed = Math.max(0.2, (Date.now() - st.recStartedAt) / 1000);
        const blob = new Blob(st.chunks, { type: mime || (withVideo ? "video/webm" : "audio/webm") });
        cleanupCaptureHandles();
        void uploadRecordedBlob(blob, elapsed, withVideo);
      };

      st.recStartedAt = Date.now();
      st.isRecording = true;
      dom.btnStartStop.textContent = "■ توقف و ذخیره ضبط";
      dom.btnStartStop.classList.add("pulsing");
      dom.btnFlagMistake.disabled = false;
      dom.btnPunchIn.disabled = true;

      setStatus(punchTargetTakeId
        ? "در حال ضبط اصلاحی (Punch-In)... پس از پایان صحبت دکمه توقف را بزنید"
        : "در حال ضبط زنده... اگر اشتباه گفتید «🚩 علامت خطا» را بزنید", "ok");

      st.recTimer = setInterval(() => {
        const s = (Date.now() - st.recStartedAt) / 1000;
        dom.liveTimer.textContent = formatClockTime(s);
      }, 100);

      mr.start(250);
    } catch (err) {
      st.isCountingDown = false;
      st.isRecording = false;
      cleanupCaptureHandles();
      setStatus(`خطا در دسترسی به میکروفن/دوربین: ${err.message}`, "err");
    }
  }

  function stopLiveRecording() {
    st.isCountingDown = false;
    if (!st.isRecording || !st.mediaRecorder) return;
    st.isRecording = false;
    dom.btnStartStop.textContent = "● شروع ضبط این اسلاید";
    dom.btnStartStop.classList.remove("pulsing");
    dom.btnFlagMistake.disabled = true;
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
    if (isPatch) {
      params.set("targetTakeId", st.punchTargetTakeId);
      params.set("punchStartSec", String(st.cursorSec));
      params.set("punchMode", st.punchMode);
      if (st.punchMode === "replace_range") {
        params.set("punchEndSec", String(st.rangeEndSec));
      }
    }

    setStatus(isPatch
      ? "در حال برش و وصله خودکار اصلاح با FFmpeg..."
      : "در حال ذخیره ضبط و ساخت موج صدا با FFmpeg...", "info");

    try {
      const resp = await fetch(`/api/projects/${encodeURIComponent(proj)}/recordings/upload?${params.toString()}`, {
        method: "POST",
        body: blob,
      });
      const json = await resp.json();
      if (!resp.ok || !json.ok) throw new Error(json.error || "خطا در ذخیره ضبط");
      st.manifest = json.manifest;
      st.selectedTakeId = json.take.id;
      st.punchTargetTakeId = null;
      st.recMarkers = [];
      onManifestUpdated(st.manifest);
      setStatus(isPatch
        ? "اصلاح با موفقیت روی فایل اصلی وصله شد و فعال گردید ✓"
        : "ضبط با موفقیت ذخیره شد ✓", "ok");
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

  async function runStitchExport() {
    const proj = getProjectName();
    if (!proj || st.busyExport) return;
    st.busyExport = true;
    dom.btnStitchExport.disabled = true;
    setStatus("⏳ در حال رندر اسلایدهای متحرک، مسترینگ صدا، رنگ‌پردازی، زیرنویس و مونتاژ نهایی با FFmpeg...", "info");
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
          videoTransition: dom.videoTransition ? dom.videoTransition.value : "fade",
          colorGrade: dom.colorGrade ? dom.colorGrade.value : "none",
          pacingMultiplier: dom.pacingSpeed ? Number(dom.pacingSpeed.value) || 1 : 1,
        }),
      });
      const json = await resp.json();
      if (!resp.ok || !json.ok) throw new Error(json.error || "خطا در مونتاژ نهایی");
      st.manifest = json.manifest;
      onManifestUpdated(st.manifest);
      setStatus("🎉 ویدیوی نهایی با اسلایدهای متحرک، زیرنویس و صدای مسترشده آمادهٔ پخش و دانلود است ✓", "ok");
      renderAll();
    } catch (err) {
      setStatus(err.message, "err");
    } finally {
      st.busyExport = false;
      renderAll();
    }
  }

  async function open(slideIndexOverride = null) {
    buildDom();
    st.open = true;
    const slides = getSlides();
    const candidate = slideIndexOverride != null ? Number(slideIndexOverride) : Number(getActiveSlideIndex());
    st.selectedSlideIdx = Math.max(0, Math.min(Math.max(0, slides.length - 1), candidate || 0));
    st.selectedTakeId = null;
    st.cursorSec = 0;
    st.playheadSec = 0;
    setStatus("", "info");
    backdrop.classList.remove("hidden");
    renderAll();
    await refreshManifest();
  }

  function close() {
    if (st.isRecording || st.isCountingDown) stopLiveRecording();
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
