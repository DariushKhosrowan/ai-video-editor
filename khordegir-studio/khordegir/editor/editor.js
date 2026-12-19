/* Khordegir Studio — Offline RTL Editor Controller (ES Module)
   Single source of truth: reads & writes video.yaml via /api/projects/<name>.
   Preview == output: renders through /stage/stage.html iframe via postMessage.
   Includes: Dual Curve Studio, Annotations Callouts, Living Stage Controls,
   Template Gallery, Script Importer, Undo/Redo, SFX Mute, and Send Live to OBS. */
import { renderCurvesTab } from "./curve-studio.js";
import { renderAnnotationsTab } from "./annotations-ui.js";
import { analyzeAudioWithProsodyOffline, renderMascotControls, updateVoiceToneMeter } from "./mascot-ui.js";
import {
  renderPuppetInspector,
  updatePuppetMeter,
  setEditorLiveVoiceSink,
  toggleEditorLiveMic,
  isEditorLiveMicRunning,
} from "./puppet-inspector.js";
import { createStudioGuideModal } from "./guide-modal.js";
import { createAutosave, hashText, recoveryQuestion } from "./autosave.js";
import {
  createRecordingStudioModal,
  computeSlideCoverage,
  formatClockTime,
} from "./recording-studio-ui.js";
import {
  analyzeProjectIntelligence,
  autoOptimizeProjectDeck,
  buildYouTubeChaptersAndMetadata,
  smartAutoDirectScript,
} from "/shared/smartStudioAlgorithms.js";
import {
  DEFAULT_EDITORIAL_MEDIA_CATALOG,
  YOUTUBE_CHANNEL_LOOKS,
  applyHostLowerThirdsToDeck,
  applyLuxuryYouTuberPolish,
  applySlowCinemaUpgrade,
  applyYouTubeChannelLook,
  autoEnrichSlidesWithMultiPhotoSequences,
  autoIllustrateDeckWithBRoll,
  collectSlideStoryPhotosList,
  computeDeckAliveReport,
  convertDeckToViralPodcastVideo,
  countSpokenWords,
  createDocuEvidenceSlidePreset,
  createEndScreenCtaSlidePreset,
  createPodcastReelSlidePreset,
  createPodcastTopicSlidePreset,
  createPodcastVideoSlidePreset,
  createViralHookSlidePreset,
  generateYouTubeChapters,
  syncAllSlideDurationsToSpeech,
} from "/shared/aliveStudioTools.js";

const FORMAT_DIMS = {
  "16:9": { w: 1920, h: 1080 },
  "9:16": { w: 1080, h: 1920 },
  "1:1":  { w: 1080, h: 1080 },
};

const FA = "۰۱۲۳۴۵۶۷۸۹";
const fa = (v) => String(v ?? "").replace(/[0-9]/g, (d) => FA[+d]);
const FX_CAT = (window.Stage && window.Stage.fx && window.Stage.fx.CATALOG) || {
  presets: {},
  presetLabels: {},
  transitions: ["curtain-rtl", "accent-slash", "iris-rise", "soft-fade", "split-curtain", "diagonal-wipe", "zoom-iris", "shutter-bars", "editorial-push", "cinema-bars"],
  transitionLabels: {},
  logoMotions: ["pop-spin", "slide-rtl", "orbit-pulse", "flip-reveal", "stamp-drop", "glitch-snap", "float-fade"],
  logoMotionLabels: {},
  logoPositions: ["top-left", "top-right", "bottom-right", "bottom-left"],
};

const schemas = {};
(window.TEMPLATE_INDEX || []).forEach((item) => {
  schemas[item.name] = item.schema || { name: item.name, fields: [] };
});
const themes = Object.values((window.Stage && window.Stage.themes) || {});

const state = {
  projects: [],
  projectName: null,
  data: null,
  images: [],
  starterAssets: [],
  activeIndex: 0,
  activeTab: "content",
  format: "16:9",
  dirty: false,
  playing: false,
  livingLoop: true,
  sfxMuted: false,
  sfxVolume: 0.72,
  duration: 6,
  currentTime: 0,
  fx: {},
  camOverlap: [],
  playTimer: null,
  playStartedAt: 0,
  playFrom: 0,
  loadDebounce: null,
  stageLoadSeq: 0,
  stageLoadedOnce: false,
  pendingAutoPlay: false,
  pendingLoadAt: null,
  undoStack: [],
  redoStack: [],
  lastSnapshot: null,
  pickCallback: null,
  galleryCategory: "همه",
  lang: (typeof localStorage !== "undefined" && localStorage.getItem("khordegir_ui_lang")) || "fa",
  fps: 30,
  puppetDebug: false,
  previewAudio: typeof Audio !== "undefined" ? new Audio() : null,
  slideAudioMap: new WeakMap(),
  recManifest: null,
  pendingBrandKit: "",
};

const els = {
  statusText: document.getElementById("statusText"),
  projectSelect: document.getElementById("projectSelect"),
  themeSelect: document.getElementById("themeSelect"),
  presenterSelect: document.getElementById("presenterSelect"),
  btnNewProject: document.getElementById("btnNewProject"),
  btnImportProject: document.getElementById("btnImportProject"),
  btnProjectStyle: document.getElementById("btnProjectStyle"),
  btnOpenAliveTools: document.getElementById("btnOpenAliveTools"),
  btnOpenLivePresenter: document.getElementById("btnOpenLivePresenter"),
  btnOpenImporter: document.getElementById("btnOpenImporter"),
  btnRandomAll: document.getElementById("btnRandomAll"),
  btnLangToggle: document.getElementById("btnLangToggle"),
  btnUndo: document.getElementById("btnUndo"),
  btnRedo: document.getElementById("btnRedo"),
  btnSave: document.getElementById("btnSave"),
  btnExportPdf: document.getElementById("btnExportPdf"),
  btnOpenCodeSpec: document.getElementById("btnOpenCodeSpec"),
  codeSpecModal: document.getElementById("codeSpecModal"),
  btnCloseCodeSpecModal: document.getElementById("btnCloseCodeSpecModal"),
  btnCopyAiPromptSpec: document.getElementById("btnCopyAiPromptSpec"),
  btnLoadSampleSpec: document.getElementById("btnLoadSampleSpec"),
  btnApplyCodeSpec: document.getElementById("btnApplyCodeSpec"),
  codeSpecTextarea: document.getElementById("codeSpecTextarea"),
  codeSpecLineCount: document.getElementById("codeSpecLineCount"),
  codeSpecErr: document.getElementById("codeSpecErr"),
  codeSpecStatus: document.getElementById("codeSpecStatus"),
  btnOpenPrompterStudio: document.getElementById("btnOpenPrompterStudio"),
  btnOpenRecordingStudio: document.getElementById("btnOpenRecordingStudio"),
  btnSendLive: document.getElementById("btnSendLive"),
  btnOpenGuide: document.getElementById("btnOpenGuide"),
  dirtyBadge: document.getElementById("dirtyBadge"),
  linkObs: document.getElementById("linkObs"),
  slidesCount: document.getElementById("slidesCount"),
  btnOpenGallery: document.getElementById("btnOpenGallery"),
  addTemplateSelect: document.getElementById("addTemplateSelect"),
  btnAddSlide: document.getElementById("btnAddSlide"),
  slidesList: document.getElementById("slidesList"),
  stageViewport: document.getElementById("stageViewport"),
  stageFrameBox: document.getElementById("stageFrameBox"),
  stageFrame: document.getElementById("stageFrame"),
  stageCanvasPicker: document.getElementById("stageCanvasPicker"),
  camOnlyOverlay: document.getElementById("camOnlyOverlay"),
  btnToggleFloatingCam: document.getElementById("btnToggleFloatingCam"),
  btnFpsToggle: document.getElementById("btnFpsToggle"),
  chkPuppetDebug: document.getElementById("chkPuppetDebug"),
  chkLivingLoop: document.getElementById("chkLivingLoop"),
  chkCamGuide: document.getElementById("chkCamGuide"),
  camStatusChip: document.getElementById("camStatusChip"),
  btnReroll: document.getElementById("btnReroll"),
  btnPlayPause: document.getElementById("btnPlayPause"),
  btnReplay: document.getElementById("btnReplay"),
  btnSfxMute: document.getElementById("btnSfxMute"),
  timeScrubber: document.getElementById("timeScrubber"),
  timeReadout: document.getElementById("timeReadout"),
  presetChip: document.getElementById("presetChip"),
  transitionChip: document.getElementById("transitionChip"),
  sayDurChip: document.getElementById("sayDurChip"),
  activeSlideBadge: document.getElementById("activeSlideBadge"),
  inspectorBody: document.getElementById("inspectorBody"),
  galleryModal: document.getElementById("galleryModal"),
  btnCloseGallery: document.getElementById("btnCloseGallery"),
  gallerySearch: document.getElementById("gallerySearch"),
  galleryCats: document.getElementById("galleryCats"),
  galleryGrid: document.getElementById("galleryGrid"),
  importerModal: document.getElementById("importerModal"),
  btnCloseImporter: document.getElementById("btnCloseImporter"),
  importerText: document.getElementById("importerText"),
  btnSmartAutoDirectReplace: document.getElementById("btnSmartAutoDirectReplace"),
  btnSmartAutoDirectAppend: document.getElementById("btnSmartAutoDirectAppend"),
  btnAutoOptimizeDeck: document.getElementById("btnAutoOptimizeDeck"),
  btnAnalyzeDeckIntel: document.getElementById("btnAnalyzeDeckIntel"),
  importerIntelBox: document.getElementById("importerIntelBox"),
  importerIntelMetrics: document.getElementById("importerIntelMetrics"),
  importerIntelSuggestions: document.getElementById("importerIntelSuggestions"),
  importerChaptersOutput: document.getElementById("importerChaptersOutput"),
  btnCopyImporterChapters: document.getElementById("btnCopyImporterChapters"),
  btnStarterPodcastDeck: document.getElementById("btnStarterPodcastDeck"),
  btnAppendImported: document.getElementById("btnAppendImported"),
  btnReplaceImported: document.getElementById("btnReplaceImported"),
  newProjectModal: document.getElementById("newProjectModal"),
  newProjectName: document.getElementById("newProjectName"),
  newProjectErr: document.getElementById("newProjectErr"),
  btnCloseNewModal: document.getElementById("btnCloseNewModal"),
  btnCreateProject: document.getElementById("btnCreateProject"),
  importProjectModal: document.getElementById("importProjectModal"),
  btnCloseImportProjectModal: document.getElementById("btnCloseImportProjectModal"),
  btnLoadBaseEnIntoImport: document.getElementById("btnLoadBaseEnIntoImport"),
  btnExportCurrentBundle: document.getElementById("btnExportCurrentBundle"),
  importDropZone: document.getElementById("importDropZone"),
  importFileSummary: document.getElementById("importFileSummary"),
  importProjectFile: document.getElementById("importProjectFile"),
  importProjectFolder: document.getElementById("importProjectFolder"),
  importProjectName: document.getElementById("importProjectName"),
  importProjectOverwrite: document.getElementById("importProjectOverwrite"),
  importProjectText: document.getElementById("importProjectText"),
  importValidationReport: document.getElementById("importValidationReport"),
  importProjectErr: document.getElementById("importProjectErr"),
  btnValidateProjectImport: document.getElementById("btnValidateProjectImport"),
  btnConfirmProjectImport: document.getElementById("btnConfirmProjectImport"),
  styleModal: document.getElementById("styleModal"),
  btnCloseStyleModal: document.getElementById("btnCloseStyleModal"),
  projBrandKitSelect: document.getElementById("projBrandKitSelect"),
  projThemeSelect: document.getElementById("projThemeSelect"),
  projPresetSelect: document.getElementById("projPresetSelect"),
  projTransitionSelect: document.getElementById("projTransitionSelect"),
  projOutroSelect: document.getElementById("projOutroSelect"),
  projSurfaceSelect: document.getElementById("projSurfaceSelect"),
  projFrameSelect: document.getElementById("projFrameSelect"),
  projStaggerDirSelect: document.getElementById("projStaggerDirSelect"),
  projLogoMotionSelect: document.getElementById("projLogoMotionSelect"),
  projLogoPosSelect: document.getElementById("projLogoPosSelect"),
  projSeedInput: document.getElementById("projSeedInput"),
  projLivingBgSelect: document.getElementById("projLivingBgSelect"),
  projLivingIntensitySelect: document.getElementById("projLivingIntensitySelect"),
  projPodcastHost: document.getElementById("projPodcastHost"),
  projPodcastShow: document.getElementById("projPodcastShow"),
  projLogoImageSelect: document.getElementById("projLogoImageSelect"),
  projLogoTextInput: document.getElementById("projLogoTextInput"),
  projLogoUpload: document.getElementById("projLogoUpload"),
  btnStyleModalReroll: document.getElementById("btnStyleModalReroll"),
  btnApplyStyleModal: document.getElementById("btnApplyStyleModal"),
};

/* ---------------------------------------------------------------- helpers */
function setStatus(msg) {
  els.statusText.textContent = msg;
}

function updateUndoButtons() {
  els.btnUndo.disabled = state.undoStack.length === 0;
  els.btnRedo.disabled = state.redoStack.length === 0;
}

function commitSnapshot() {
  if (!state.data) return;
  const serialized = JSON.stringify({ data: state.data, activeIndex: state.activeIndex });
  if (state.lastSnapshot && state.lastSnapshot !== serialized) {
    state.undoStack.push(state.lastSnapshot);
    if (state.undoStack.length > 40) state.undoStack.shift();
    state.redoStack = [];
  }
  state.lastSnapshot = serialized;
  updateUndoButtons();
}

function applySerializedSnapshot(raw) {
  const parsed = JSON.parse(raw);
  state.data = parsed.data;
  state.activeIndex = Math.max(0, Math.min((state.data.slides || []).length - 1, parsed.activeIndex || 0));
  state.lastSnapshot = raw;
  setDirty(true, false);
  els.themeSelect.value = state.data.theme || "khordegir-dark";
  syncPresenterSelect();
  renderSlidesList();
  renderInspector();
  reloadStage(true);
  updateUndoButtons();
}

function undo() {
  if (!state.undoStack.length) return;
  if (state.lastSnapshot) state.redoStack.push(state.lastSnapshot);
  const prev = state.undoStack.pop();
  applySerializedSnapshot(prev);
  setStatus("تغییر قبلی بازگردانی شد (Undo)");
}

function redo() {
  if (!state.redoStack.length) return;
  if (state.lastSnapshot) state.undoStack.push(state.lastSnapshot);
  const next = state.redoStack.pop();
  applySerializedSnapshot(next);
  setStatus("تغییر مجدد اعمال شد (Redo)");
}

function setDirty(flag, recordHistory = true) {
  state.dirty = !!flag;
  els.btnSave.disabled = !state.dirty || !state.projectName;
  els.dirtyBadge.classList.toggle("hidden", !state.dirty);
  if (flag && recordHistory) {
    commitSnapshot();
  }
  // autosave: every unsaved edit is kept in this browser at once and on the server a moment later (crash recovery)
  if (flag && state.projectName && state.data && !state.restoring) autosave.changed(state.data, state.activeIndex);
}

/* ---------------------------------------------------------------- autosave + crash recovery (editor/autosave.js) */
const autosave = createAutosave({ delay: 1200, maxWait: 8000 });
window.addEventListener("pagehide", () => {
  if (state.dirty && navigator.sendBeacon) autosave.beacon((u, b) => navigator.sendBeacon(u, b));
});
window.addEventListener("beforeunload", (ev) => {
  if (state.dirty) autosave.beacon(navigator.sendBeacon ? (u, b) => navigator.sendBeacon(u, b) : null);
  if (state.dirty) { ev.preventDefault(); ev.returnValue = ""; } // the draft is kept either way; the browser asks
});
document.addEventListener("visibilitychange", () => { if (document.hidden && state.dirty) autosave.flush(); });

function recoveryBanner(d) {
  let bar = document.getElementById("draftRecovery");
  if (!bar) {
    bar = document.createElement("div");
    bar.id = "draftRecovery";
    bar.setAttribute("role", "alertdialog");
    bar.style.cssText = "position:fixed;left:50%;top:12px;transform:translateX(-50%);z-index:9999;background:#1d2230;color:#f4f1ea;" +
      "border:1px solid #ffcc4d;border-radius:10px;padding:10px 14px;display:flex;gap:10px;align-items:center;box-shadow:0 8px 28px #0008;font:14px system-ui";
    document.body.appendChild(bar);
  }
  const fa = state.lang === "fa";
  bar.innerHTML = "";
  const msg = document.createElement("span");
  msg.id = "draftRecoveryText";
  msg.textContent = recoveryQuestion(d, fa ? "fa" : "en") + (d.from === "browser" ? (fa ? " (نسخهٔ مرورگر)" : " (kept in this browser)") : "");
  const yes = document.createElement("button");
  yes.id = "draftRestore"; yes.type = "button"; yes.className = "primary";
  yes.textContent = fa ? "بازیابی" : "Restore";
  const no = document.createElement("button");
  no.id = "draftDiscard"; no.type = "button";
  no.textContent = fa ? "دور انداختن" : "Discard";
  bar.append(msg, yes, no);
  bar.hidden = false;
  yes.onclick = () => {
    bar.hidden = true;
    state.data = d.data;
    if (!Array.isArray(state.data.slides)) state.data.slides = [];
    state.activeIndex = Math.max(0, Math.min(state.data.slides.length - 1, +d.activeIndex || 0));
    els.themeSelect.value = state.data.theme || "khordegir-dark";
    syncPresenterSelect();
    setDirty(true); // undo goes back to the saved video.yaml; the draft is kept until you Save
    renderSlidesList();
    renderInspector();
    reloadStage(true);
    setStatus(fa ? "تغییرات ذخیره‌نشده بازیابی شد — برای نگه‌داشتن، ذخیره کنید" : "Unsaved changes restored — press Save to keep them in video.yaml");
  };
  no.onclick = async () => {
    bar.hidden = true;
    await autosave.clear();
    setStatus(fa ? "پیش‌نویس ذخیره‌نشده دور انداخته شد" : "Unsaved draft discarded");
  };
}
window.khordegirEditorAutosave = autosave; // tests + console

function activeSlide() {
  if (!state.data || !Array.isArray(state.data.slides)) return null;
  return state.data.slides[state.activeIndex] || null;
}

function fnv1aHash(str) {
  let h = 2166136261 >>> 0;
  for (let i = 0; i < str.length; i++) {
    h ^= str.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

function resolvedThemeName() {
  const raw = (state.data && state.data.theme) || "khordegir-dark";
  if (raw === "random" || raw === "تصادفی") {
    if (!themes.length) return "khordegir-dark";
    const seed = (state.data && state.data.seed) || 0;
    const title = (state.data && state.data.title) || "";
    const key = `${state.projectName || "demo"}:${seed}:${title}`;
    const sorted = [...themes].sort((a, b) => (a.name < b.name ? -1 : a.name > b.name ? 1 : 0));
    return sorted[fnv1aHash(key) % sorted.length].name;
  }
  return raw;
}

function estimateSay(slide) {
  if (!slide) return null;
  const parts = [];
  if (typeof slide.say === "string" && slide.say.trim()) parts.push(slide.say.trim());
  if (Array.isArray(slide.steps)) {
    slide.steps.forEach((st) => {
      if (typeof st === "string" && st.trim()) parts.push(st.trim());
      else if (st && typeof st.say === "string" && st.say.trim()) parts.push(st.say.trim());
    });
  }
  const text = parts.join(" ").trim();
  if (!text) return null;
  const words = text.split(/\s+/).filter(Boolean).length;
  return +(Math.max(4.5, Math.min(26, words / 2.25 + 1.15))).toFixed(2);
}

function resolveImageUrl(val) {
  if (!val) return "";
  const s = String(val).trim();
  if (/^(https?:|file:|data:|blob:|\/projects\/|\/assets\/)/.test(s)) return s;
  if (/^assets\//.test(s)) return "/" + s;
  const clean = s.replace(/^img\//, "");
  if (state.projectName) {
    return `/projects/${encodeURIComponent(state.projectName)}/img/${encodeURIComponent(clean)}`;
  }
  return s;
}

/* Deck chapter list for chapter_map / progress_chip (JS twin of project.py `_inject_chapters`):
   the project's `chapters:` list, else every distinct `chapter_title` in order. Without it the preview of a
   chapter_map beat had no board (fixed 2026-12-08). */
function editorDeckChapters(data) {
  const slides = (data && Array.isArray(data.slides)) ? data.slides.filter((s) => s && typeof s === "object") : [];
  const order = [];
  slides.forEach((s) => { const ct = String(s.chapter_title || "").trim(); if (ct && !order.includes(ct)) order.push(ct); });
  let chapters;
  if (data && Array.isArray(data.chapters) && data.chapters.length) {
    chapters = data.chapters.filter((c) => c != null).map((c) => (typeof c === "object" ? Object.assign({}, c) : { title: String(c) }));
  } else {
    chapters = order.map((ct) => {
      const src = slides.find((s) => String(s.chapter_title || "").trim() === ct && (s.template === "chapter_map" || s.template === "chapter_card") && (s.image || s.bg_image));
      const short = ct.includes("·") ? ct.split("·").pop().trim() : ct;
      return Object.assign({ title: ct, short: short.replace(/\w\S*/g, (w) => w[0].toUpperCase() + w.slice(1).toLowerCase()) }, src ? { image: src.image || src.bg_image } : {});
    });
  }
  return { chapters, order };
}

function buildStagePayload(slide, idx) {
  const copy = JSON.parse(JSON.stringify(slide || {}));
  if (state.data && (!Array.isArray(copy._chapters) || !copy._chapters.length)) {
    const deck = editorDeckChapters(state.data);
    if (deck.chapters.length) {
      copy._chapters = deck.chapters;
      const ct = String(copy.chapter_title || "").trim();
      if (copy._chapter_index == null && ct && deck.order.includes(ct)) copy._chapter_index = deck.order.indexOf(ct) + 1;
    }
  }
  const projSeed = (state.data && Number(state.data.seed)) || 0;
  copy._seed = `${state.projectName || "demo"}:${projSeed}:${idx + 1}`;
  copy._num = idx + 1;
  copy._totalSlides = (state.data && Array.isArray(state.data.slides)) ? state.data.slides.length : 0;
  if (state.projectName) copy._projectName = state.projectName;

  if (state.data) {
    [
      "preset", "transition", "transitionTiming", "transition_timing",
      "outro", "outroPreset", "staggerDirection", "stagger_direction",
      "surfaceStyle", "surface_style", "stageFrame", "stage_frame",
      "motionPersonality", "motion_personality",
      "motionPace", "motion_pace", "motionSpeed", "motion_speed",
      "stepDelay", "step_delay", "revealMode", "reveal_mode",
      "textMotion", "text_motion", "captionStyle", "caption_style", "brandKit",
      "camera", "cameraConfig", "ambience", "particles", "weather",
      "reading_bar", "bg_dim", "bg_blur", "broll_style",
      "film_grain", "luxury_sheen", "chapter_bar", "lower_third", "lowerThird", "podcast",
      "hide_captions", "hideCaptions", "presenter",
      "logo", "logo_motion", "logo_position", "logo_text", "livingStage", "motionCurve", "puppet",
    ].forEach((k) => {
      if (state.data[k] !== undefined && copy[k] === undefined) {
        copy[k] = JSON.parse(JSON.stringify(state.data[k]));
      }
    });
  }

  [
    "photo", "image", "src", "bg_image", "before_image", "after_image", "avatar",
    "cutaway_image", "evidence_photo", "secondary_photo",
    "a_image", "b_image",
    "photo1", "photo2", "photo3", "photo4", "photo5", "photo6",
  ].forEach((ik) => {
    if (copy[ik]) copy[ik] = resolveImageUrl(copy[ik]);
  });
  if (Array.isArray(copy.events)) {
    copy.events = copy.events.map((ev) => (ev && typeof ev === "object"
      ? {
          ...ev,
          ...(ev.image ? { image: resolveImageUrl(ev.image) } : {}),
          ...(ev.photo ? { photo: resolveImageUrl(ev.photo) } : {}),
        }
      : ev));
  }
  if (Array.isArray(copy.cards)) {
    copy.cards = copy.cards.map((c) => (c && typeof c === "object" && c.image
      ? { ...c, image: resolveImageUrl(c.image) }
      : c));
  }
  ["chapters", "_chapters"].forEach((lk) => {
    if (Array.isArray(copy[lk])) copy[lk] = copy[lk].map((c) => (c && typeof c === "object" && c.image ? { ...c, image: resolveImageUrl(c.image) } : c));
  });
  if (Array.isArray(copy.broll_images)) {
    copy.broll_images = copy.broll_images
      .map((item) => (typeof item === "string" ? resolveImageUrl(item) : (item && item.src ? { ...item, src: resolveImageUrl(item.src) } : item)))
      .filter(Boolean);
  } else if (typeof copy.broll_images === "string" && copy.broll_images.trim()) {
    copy.broll_images = copy.broll_images
      .split(/\r?\n|,/)
      .map((x) => resolveImageUrl(x.trim()))
      .filter(Boolean);
  }
  if (copy.livingStage && typeof copy.livingStage === "object" && copy.livingStage.bgImage) {
    copy.livingStage.bgImage = resolveImageUrl(copy.livingStage.bgImage);
  }
  if (typeof copy.logo === "string") copy.logo = resolveImageUrl(copy.logo);
  else if (copy.logo && typeof copy.logo === "object" && copy.logo.image) {
    copy.logo.image = resolveImageUrl(copy.logo.image);
  }
  const audInfo = state.slideAudioMap.get(slide);
  if (audInfo && audInfo.track) {
    copy.visemeTrack = audInfo.track;
    if (copy.mascot && typeof copy.mascot === "object") copy.mascot.visemeTrack = audInfo.track;
  }
  if (audInfo && audInfo.prosody) {
    copy.prosodyTrack = audInfo.prosody;
    if (copy.mascot && typeof copy.mascot === "object") copy.mascot.prosodyTrack = audInfo.prosody;
  }
  return copy;
}

function activeFormat() {
  const slide = activeSlide();
  const cand = (slide && slide.format && FORMAT_DIMS[slide.format])
    ? slide.format
    : (state.format && FORMAT_DIMS[state.format])
      ? state.format
      : (state.data && state.data.format && FORMAT_DIMS[state.data.format]) || "16:9";
  return cand;
}

/* ---------------------------------------------------------------- stage viewport scaling & bridge */
function resizeStage() {
  const fmt = activeFormat();
  const dims = FORMAT_DIMS[fmt] || FORMAT_DIMS["16:9"];
  const vp = els.stageViewport;
  const vw = Math.max(240, vp.clientWidth - 32);
  const vh = Math.max(160, vp.clientHeight - 32);
  const scale = Math.min(vw / dims.w, vh / dims.h);
  const w = Math.floor(dims.w * scale);
  const h = Math.floor(dims.h * scale);
  els.stageFrameBox.style.width = w + "px";
  els.stageFrameBox.style.height = h + "px";
  els.stageFrame.style.width = dims.w + "px";
  els.stageFrame.style.height = dims.h + "px";
  els.stageFrame.style.transform = `scale(${scale})`;
}

function stopClock(syncFrame = true) {
  state.playing = false;
  clearInterval(state.playTimer);
  state.playTimer = null;
  if (state.previewAudio) {
    try { state.previewAudio.pause(); } catch (_) {}
  }
  els.btnPlayPause.textContent = "▶ پخش";
  if (syncFrame && els.stageFrame.contentWindow) {
    els.stageFrame.contentWindow.postMessage({ cmd: "seek", t: state.currentTime, fireSfx: false }, "*");
  }
}

function startClock(fromSec, syncFrame = true) {
  clearInterval(state.playTimer);
  state.playing = true;
  state.playFrom = fromSec ?? state.currentTime;
  if (state.playFrom >= state.duration - 0.05) {
    state.playFrom = 0;
    state.currentTime = 0;
  }
  state.playStartedAt = performance.now();
  els.btnPlayPause.textContent = "⏸ توقف";

  const slide = activeSlide();
  const audInfo = slide ? state.slideAudioMap.get(slide) : null;
  const hasAudio = Boolean(audInfo && audInfo.url && state.previewAudio);

  if (hasAudio) {
    if (state.previewAudio.src !== audInfo.url) state.previewAudio.src = audInfo.url;
    state.previewAudio.currentTime = Math.min(state.playFrom, Math.max(0, state.previewAudio.duration || state.duration));
    state.previewAudio.muted = Boolean(state.sfxMuted);
    state.previewAudio.play().catch(() => {});
  } else if (state.previewAudio) {
    try { state.previewAudio.pause(); } catch (_) {}
  }

  if (!hasAudio && syncFrame && els.stageFrame.contentWindow) {
    els.stageFrame.contentWindow.postMessage({ cmd: "play", from: state.playFrom, liveLoop: state.livingLoop }, "*");
  }

  state.playTimer = setInterval(() => {
    const rawT = (hasAudio && !state.previewAudio.paused)
      ? state.previewAudio.currentTime
      : (state.playFrom + (performance.now() - state.playStartedAt) / 1000);

    if (hasAudio && els.stageFrame.contentWindow) {
      // Lock stage frame strictly to audio playback clock for dead-on lip-sync
      els.stageFrame.contentWindow.postMessage({ cmd: "seek", t: rawT, fireSfx: false }, "*");
    }

    if (!state.livingLoop && rawT >= state.duration) {
      state.currentTime = state.duration;
      updateTimeUI();
      stopClock();
      return;
    }
    if (hasAudio && state.previewAudio.ended) {
      state.currentTime = Math.min(state.duration, rawT);
      updateTimeUI();
      if (!state.livingLoop) stopClock();
      return;
    }
    if (state.livingLoop) {
      const loopDur = Math.max(1, state.duration);
      state.currentTime = rawT % loopDur;
    } else {
      state.currentTime = Math.min(state.duration, rawT);
    }
    updateTimeUI();
  }, hasAudio ? 30 : 60);
}

function postSeek(t) {
  if (state.previewAudio && state.previewAudio.src) {
    try { state.previewAudio.currentTime = Math.max(0, t); } catch (_) {}
  }
  if (!els.stageFrame.contentWindow) return;
  els.stageFrame.contentWindow.postMessage({ cmd: "seek", t, fireSfx: false }, "*");
}

function updateTimeUI() {
  els.timeScrubber.max = String(state.duration.toFixed(2));
  els.timeScrubber.value = String(Math.min(state.duration, state.currentTime).toFixed(2));
  els.timeReadout.textContent = `${state.currentTime.toFixed(2)}s / ${state.duration.toFixed(2)}s`;
}

function reloadStage(autoPlay = true, atSec = null) {
  const slide = activeSlide();
  if (!slide) return;
  const layout = String(slide.layout || "SLIDE").toUpperCase();
  const fmt = activeFormat();
  state.format = fmt;
  resizeStage();

  els.camOnlyOverlay.classList.toggle("hidden", layout !== "CAM");

  document.querySelectorAll(".seg-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.layout === layout);
  });
  document.querySelectorAll(".fmt-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.format === fmt);
  });

  const sayEst = estimateSay(slide);
  els.sayDurChip.textContent = sayEst ? `گفتار: ${fa(sayEst)}ث` : "گفتار: —";

  if (layout === "CAM" || !els.stageFrame.contentWindow) {
    stopClock(false);
    state.pendingAutoPlay = false;
    return;
  }
  stopClock(false);
  const seq = ++state.stageLoadSeq;
  state.pendingAutoPlay = Boolean(autoPlay);
  state.pendingLoadAt = autoPlay ? 0 : (atSec ?? state.currentTime);
  const payload = buildStagePayload(slide, state.activeIndex);
  const slideFps = (payload.puppet && payload.puppet.performance && payload.puppet.performance.fps) || state.fps || 30;
  const effectiveFps = slideFps === 60 ? 60 : state.fps;
  if (state.puppetDebug && payload.puppet) {
    payload.puppet = Object.assign({}, payload.puppet, {
      debug: Object.assign({ enabled: true, showPivots: true, showGraphs: true }, payload.puppet.debug || {}, { enabled: true }),
    });
  }
  els.stageFrame.contentWindow.postMessage({
    cmd: "load",
    loadSeq: seq,
    slide: payload,
    theme: resolvedThemeName(),
    format: fmt,
    fps: effectiveFps,
    camGuide: els.chkCamGuide.checked && !isPresenterHidden(),
    presenter: currentPresenter(),
    liveLoop: state.livingLoop,
    sfxMuted: state.sfxMuted,
    sfxVolume: state.sfxVolume,
    autoPlay: Boolean(autoPlay),
    at: autoPlay ? null : state.pendingLoadAt,
  }, "*");
}

function scheduleReload(autoPlay = false) {
  clearTimeout(state.loadDebounce);
  state.loadDebounce = setTimeout(() => {
    reloadStage(autoPlay, autoPlay ? 0 : state.currentTime);
  }, 110);
}

window.addEventListener("message", (ev) => {
  if (els.stageFrame && ev.source !== els.stageFrame.contentWindow) return;
  const d = ev.data || {};
  if (d.cmd === "loaded" && d.info) {
    state.stageLoadedOnce = true;
    if (d.loadSeq != null && d.loadSeq !== state.stageLoadSeq) return;
    state.duration = Number(d.info.duration || 6);
    state.fx = d.info.fx || {};
    state.camOverlap = Array.isArray(d.cam) ? d.cam : [];
    const pLbl = FX_CAT.presetLabels[state.fx.preset] || state.fx.preset || "خودکار";
    const tLbl = FX_CAT.transitionLabels[state.fx.transition] || state.fx.transition || "خودکار";
    els.presetChip.textContent = `سبک: ${pLbl}`;
    els.transitionChip.textContent = `ترنزیشن: ${tLbl}`;

    if (state.camOverlap.length) {
      els.camStatusChip.textContent = `هشدار تداخل دوربین (${fa(state.camOverlap.length)})`;
      els.camStatusChip.className = "status-chip warn";
    } else {
      els.camStatusChip.textContent = "ناحیه دوربین آزاد";
      els.camStatusChip.className = "status-chip ok";
    }

    if (state.pendingAutoPlay) {
      state.pendingAutoPlay = false;
      startClock(0, false);
    } else {
      const targetT = state.pendingLoadAt != null ? state.pendingLoadAt : state.currentTime;
      state.currentTime = Math.min(targetT, state.duration);
      updateTimeUI();
    }
  } else if (d.cmd === "mascotTelemetry" && d.state) {
    updateVoiceToneMeter(d.state);
    updatePuppetMeter(d.state);
  }
});

/* ---------------------------------------------------------------- Send Live to OBS */
async function sendActiveSlideToLiveObs() {
  const slide = activeSlide();
  if (!state.projectName || !slide) return;
  const payload = buildStagePayload(slide, state.activeIndex);
  try {
    const resp = await fetch(`/api/live/${encodeURIComponent(state.projectName)}/command`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        type: "stage:sync",
        payload: {
          currentSlideIndex: state.activeIndex,
          layout: isPresenterHidden() ? "SLIDE" : String(slide.layout || "SCAM").toUpperCase(),
          theme: resolvedThemeName(),
          activeSlide: payload,
          livingStage: slide.livingStage || state.data?.livingStage || undefined,
        },
      }),
    });
    const json = await resp.json();
    if (!resp.ok || !json.ok) throw new Error(json.error || "خطا");
    setStatus(`اسلاید ${fa(state.activeIndex + 1)} روی OBS زنده ارسال شد ✓`);
  } catch (err) {
    setStatus("خطا در ارسال زنده به OBS: " + err.message);
  }
}

/* ---------------------------------------------------------------- Canvas Coordinate Picker */
function startPickTarget(cb) {
  state.pickCallback = cb;
  els.stageCanvasPicker.classList.remove("hidden");
  setStatus("روی نقطهٔ دلخواه بوم کلیک کنید...");
}

function stopPickTarget() {
  state.pickCallback = null;
  els.stageCanvasPicker.classList.add("hidden");
}

els.stageCanvasPicker.addEventListener("click", (ev) => {
  if (!state.pickCallback) return;
  const dims = FORMAT_DIMS[activeFormat()] || FORMAT_DIMS["16:9"];
  const rect = els.stageCanvasPicker.getBoundingClientRect();
  const x = Math.round(((ev.clientX - rect.left) / rect.width) * dims.w);
  const y = Math.round(((ev.clientY - rect.top) / rect.height) * dims.h);
  const fn = state.pickCallback;
  stopPickTarget();
  fn(Math.max(0, Math.min(dims.w, x)), Math.max(0, Math.min(dims.h, y)));
  setDirty(true);
});

/* ---------------------------------------------------------------- rendering UI */
function fillThemeSelect(sel) {
  sel.innerHTML = "";
  const randOpt = document.createElement("option");
  randOpt.value = "random";
  randOpt.textContent = "🎲 تصادفی (با بذر قطعی)";
  sel.appendChild(randOpt);
  themes.forEach((t) => {
    const opt = document.createElement("option");
    opt.value = t.name;
    opt.textContent = t.label || t.name;
    sel.appendChild(opt);
  });
}

function initSelectors() {
  fillThemeSelect(els.themeSelect);
  fillThemeSelect(els.projThemeSelect);

  els.projPresetSelect.innerHTML = "";
  const pRand = document.createElement("option");
  pRand.value = "random";
  pRand.textContent = "🎲 تصادفی (با بذر هر اسلاید)";
  els.projPresetSelect.appendChild(pRand);
  const seenPresets = new Set();
  Object.values(FX_CAT.presets || {}).forEach((arr) => {
    arr.forEach((p) => {
      if (seenPresets.has(p)) return;
      seenPresets.add(p);
      const o = document.createElement("option");
      o.value = p;
      o.textContent = FX_CAT.presetLabels[p] ? `${FX_CAT.presetLabels[p]} (${p})` : p;
      els.projPresetSelect.appendChild(o);
    });
  });

  els.projTransitionSelect.innerHTML = "";
  const tRand = document.createElement("option");
  tRand.value = "random";
  tRand.textContent = "🎲 تصادفی (با بذر قطعی)";
  els.projTransitionSelect.appendChild(tRand);
  (FX_CAT.transitions || []).forEach((tr) => {
    const o = document.createElement("option");
    o.value = tr;
    o.textContent = FX_CAT.transitionLabels[tr] || tr;
    els.projTransitionSelect.appendChild(o);
  });

  els.projLogoMotionSelect.innerHTML = "";
  const lRand = document.createElement("option");
  lRand.value = "random";
  lRand.textContent = "🎲 تصادفی (با بذر قطعی)";
  els.projLogoMotionSelect.appendChild(lRand);
  (FX_CAT.logoMotions || []).forEach((lm) => {
    const o = document.createElement("option");
    o.value = lm;
    o.textContent = FX_CAT.logoMotionLabels[lm] || lm;
    els.projLogoMotionSelect.appendChild(o);
  });

  els.addTemplateSelect.innerHTML = "";
  (window.TEMPLATE_INDEX || []).forEach((item) => {
    const s = item.schema || {};
    const opt = document.createElement("option");
    opt.value = item.name;
    opt.textContent = s.label || item.name;
    els.addTemplateSelect.appendChild(opt);
  });

  const MT = window.StageMotionTokens || {};
  if (els.projBrandKitSelect) {
    els.projBrandKitSelect.innerHTML = "";
    const defKit = document.createElement("option");
    defKit.value = "";
    defKit.textContent = "— انتخاب کیت برند آماده (اختیاری) —";
    els.projBrandKitSelect.appendChild(defKit);
    Object.values(MT.BRAND_KITS || FX_CAT.brandKits || {}).forEach((kit) => {
      const o = document.createElement("option");
      o.value = kit.id;
      o.textContent = kit.label || kit.id;
      els.projBrandKitSelect.appendChild(o);
    });
  }
  const fillCatalogSelect = (sel, mapObj, emptyLabel) => {
    if (!sel) return;
    sel.innerHTML = "";
    if (emptyLabel) {
      const o0 = document.createElement("option");
      o0.value = "";
      o0.textContent = emptyLabel;
      sel.appendChild(o0);
    }
    Object.entries(mapObj || {}).forEach(([k, v]) => {
      const o = document.createElement("option");
      o.value = k;
      o.textContent = (v && v.label) || k;
      sel.appendChild(o);
    });
  };
  fillCatalogSelect(els.projOutroSelect, MT.OUTRO_PRESETS || FX_CAT.outroPresets);
  fillCatalogSelect(els.projSurfaceSelect, MT.SURFACE_STYLES || FX_CAT.surfaceStyles);
  fillCatalogSelect(els.projFrameSelect, MT.STAGE_FRAMES || FX_CAT.stageFrames);
  fillCatalogSelect(els.projStaggerDirSelect, MT.STAGGER_DIRECTIONS || FX_CAT.staggerDirections);
}

function insertTemplateSlide(tpl) {
  if (!state.data) return;
  const schema = schemas[tpl] || {};
  const example = JSON.parse(JSON.stringify(schema.example || {}));
  const newSlide = Object.assign({ template: tpl }, example);
  state.data.slides.splice(state.activeIndex + 1, 0, newSlide);
  state.activeIndex += 1;
  setDirty(true);
  renderSlidesList();
  renderInspector();
  reloadStage(true);
}

function renderSlidesList() {
  const slides = (state.data && state.data.slides) || [];
  els.slidesCount.textContent = fa(slides.length);
  els.slidesList.innerHTML = "";

  slides.forEach((s, idx) => {
    const tpl = String(s.template || "quote").replace(/-/g, "_");
    const schema = schemas[tpl] || {};
    const card = document.createElement("div");
    card.className = "slide-card" + (idx === state.activeIndex ? " active" : "");

    const isPhotoBeat = tpl === "photo_beat" || tpl === "viral_podcast";
    const titleStr = isPhotoBeat
      ? (s.text || s.stat_value || s.say || "تصویر خالص سینمایی")
      : (s.title || s.text || s.label || s.number || s.say || "اسلاید بدون عنوان");
    const cleanTitle = String(titleStr).replace(/[*~=_]/g, "").slice(0, 48);
    const cov = state.recManifest ? computeSlideCoverage(state.recManifest, slides) : null;
    const activeTake = cov && cov.activeBySlide ? cov.activeBySlide[idx] : null;
    const recBadgeHtml = activeTake
      ? `<span class="slide-rec-chip mono-num" dir="ltr" title="دارای ضبط فعال">● ${formatClockTime(activeTake.effectiveSec ?? activeTake.durationSec ?? 0)}</span>`
      : "";

    const storyPhotos = collectSlideStoryPhotosList(s);
    const thumbUrls = storyPhotos.slice(0, 4).map((raw) => resolveImageUrl(raw)).filter(Boolean);
    const slideDurSec = Math.round((Number(s.duration) || (isPhotoBeat ? 5 : 12)) * 10) / 10;
    const sceneChipHtml = isPhotoBeat
      ? `<span class="slide-scene-chip mono-num" dir="ltr" title="تک‌تصویر ۵ ثانیه‌ای با حرکت ${s.motion || "zoom-in"}">${s.motion || "zoom-in"} · ${slideDurSec}s</span>`
      : (storyPhotos.length > 0
        ? `<span class="slide-scene-chip mono-num" dir="ltr" title="${storyPhotos.length} تصویر مرتبط در این اسلاید">${storyPhotos.length} ${storyPhotos.length === 1 ? "PHOTO" : "SCENES"} · ${slideDurSec}s</span>`
        : `<span class="slide-scene-chip is-empty mono-num" dir="ltr">${slideDurSec}s</span>`);
    const filmstripHtml = thumbUrls.length > 0
      ? `<div class="slide-card-thumbs" data-photo-count="${storyPhotos.length}">
          ${thumbUrls.map((u, ti) => `<div class="slide-thumb-cell"><img src="${u}" alt="" loading="lazy" referrerpolicy="no-referrer"><span class="slide-thumb-idx mono-num">${ti + 1}</span></div>`).join("")}
        </div>`
      : "";

    card.innerHTML = `
      <div class="slide-card-top">
        <div class="slide-meta">
          <span class="slide-num">${fa(idx + 1)}</span>
          <span class="slide-tpl-badge">${schema.label || tpl}</span>
        </div>
        <div style="display:flex;align-items:center;gap:4px">
          ${recBadgeHtml}
          ${sceneChipHtml}
          <span class="slide-layout-pill">${String(s.layout || "SLIDE").toUpperCase()}</span>
        </div>
      </div>
      <div class="slide-title-preview">${cleanTitle}</div>
      ${filmstripHtml}
      <div class="slide-actions">
        <button type="button" class="icon-btn" data-act="up" ${idx === 0 ? "disabled" : ""} title="بالا">▲</button>
        <button type="button" class="icon-btn" data-act="down" ${idx === slides.length - 1 ? "disabled" : ""} title="پایین">▼</button>
        <button type="button" class="icon-btn" data-act="dup" title="تکثیر">کپی</button>
        <button type="button" class="icon-btn danger" data-act="del" ${slides.length <= 1 ? "disabled" : ""} title="حذف">حذف</button>
      </div>
    `;

    card.addEventListener("click", (e) => {
      const actBtn = e.target.closest("[data-act]");
      if (actBtn) {
        e.stopPropagation();
        handleSlideAction(idx, actBtn.dataset.act);
        return;
      }
      state.activeIndex = idx;
      state.currentTime = 0;
      renderSlidesList();
      renderInspector();
      reloadStage(true);
    });

    els.slidesList.appendChild(card);
  });
}

function handleSlideAction(idx, act) {
  const slides = state.data && state.data.slides;
  if (!slides) return;
  if (act === "up" && idx > 0) {
    [slides[idx - 1], slides[idx]] = [slides[idx], slides[idx - 1]];
    state.activeIndex = idx - 1;
  } else if (act === "down" && idx < slides.length - 1) {
    [slides[idx + 1], slides[idx]] = [slides[idx], slides[idx + 1]];
    state.activeIndex = idx + 1;
  } else if (act === "dup") {
    const clone = JSON.parse(JSON.stringify(slides[idx]));
    slides.splice(idx + 1, 0, clone);
    state.activeIndex = idx + 1;
  } else if (act === "del" && slides.length > 1) {
    slides.splice(idx, 1);
    if (state.activeIndex >= slides.length) state.activeIndex = slides.length - 1;
  } else {
    return;
  }
  setDirty(true);
  renderSlidesList();
  renderInspector();
  reloadStage(true);
}

function readOverride(slide, key) {
  const layoutKey = String(slide.layout || "SLIDE").toUpperCase() === "SCAM" ? "SCAM" : "SLIDE";
  const ovs = slide.overrides;
  if (!ovs || typeof ovs !== "object") return { x: 0, y: 0, scale: 1 };
  let entry = null;
  if (ovs[layoutKey] && ovs[layoutKey][key]) entry = ovs[layoutKey][key];
  else if (ovs[key]) entry = ovs[key];
  return {
    x: entry && Number.isFinite(+entry.x) ? +entry.x : 0,
    y: entry && Number.isFinite(+entry.y) ? +entry.y : 0,
    scale: entry && Number.isFinite(+entry.scale) ? +entry.scale : 1,
  };
}

function writeOverride(slide, key, nextVal) {
  if (!slide.overrides || typeof slide.overrides !== "object") slide.overrides = {};
  const isIdentity = nextVal.x === 0 && nextVal.y === 0 && nextVal.scale === 1;
  if (isIdentity) {
    delete slide.overrides[key];
    if (slide.overrides.SCAM) delete slide.overrides.SCAM[key];
    if (slide.overrides.SLIDE) delete slide.overrides.SLIDE[key];
    if (!Object.keys(slide.overrides).length) delete slide.overrides;
  } else {
    slide.overrides[key] = { x: nextVal.x, y: nextVal.y, scale: nextVal.scale };
  }
}

/* ---------------------------------------------------------------- Inspector Tabs */
function handleSubModuleChange(opts = {}) {
  setDirty(true);
  renderSlidesList();
  if (opts.reload) reloadStage(Boolean(opts.autoPlay), opts.autoPlay ? 0 : state.currentTime);
  else if (opts.debouncedReload) scheduleReload(Boolean(opts.autoPlay));
}

function renderLivingAndAudioTab(container, slide) {
  container.innerHTML = "";
  if (!slide) return;
  const projLs = (state.data && state.data.livingStage) || {};
  const ls = Object.assign({
    bgStyle: projLs.bgStyle || "studio-mix",
    intensity: projLs.intensity || "podcast",
    microMotion: projLs.microMotion !== false,
    floatMode: projLs.floatMode || "images-only",
    floatStyle: projLs.floatStyle || "silk-glide",
    floatAmplitude: projLs.floatAmplitude ?? 2,
    floatSpeed: projLs.floatSpeed ?? 0.45,
    floatRatio: projLs.floatRatio ?? 0.75,
    floatSeed: projLs.floatSeed ?? 0,
  }, slide.livingStage || {});

  const syncFloatLive = (patch) => {
    Object.assign(ls, patch);
    ls.microMotion = ls.floatMode !== "off" && Number(ls.floatAmplitude) > 0;
    slide.livingStage = Object.assign({}, ls);
    setDirty(true);
    if (els.stageFrame && els.stageFrame.contentWindow) {
      els.stageFrame.contentWindow.postMessage({ cmd: "livingConfig", livingStage: slide.livingStage }, "*");
    }
  };

  const secLive = document.createElement("div");
  secLive.className = "inspector-section";
  secLive.innerHTML = `
    <div class="section-title">
      <span>پس‌زمینهٔ زنده (Living Stage)</span>
      <span class="bilingual-sub">Always-On Ambient</span>
    </div>
    <p class="panel-hint">نور و موج ملایم در پس‌زمینه تا تصویر بدون لرزش متون همیشه زنده و عمیق بماند.</p>
  `;

  const bgGrp = document.createElement("label");
  bgGrp.className = "field-group";
  bgGrp.innerHTML = `<span>نوع پس‌زمینهٔ زنده این اسلاید</span>`;
  const bgSel = document.createElement("select");
  bgSel.className = "select-ctrl";
  [
    ["dreamy-bokeh", "بوکهٔ محو و رویایی یوتیوبری (پیشنهادی)"],
    ["editorial-blur", "پس‌زمینهٔ محو عمیق سافت (Editorial Blur)"],
    ["studio-mix", "ترکیبی استودیو (شفق + ذرات + موج)"],
    ["aurora", "شفق نوری ملایم (Aurora)"],
    ["particles", "ذرات نوری شناور (Particles)"],
    ["grid", "شبکه تحلیلی متحرک (Grid)"],
    ["wave", "موج صوتی پادکست (Wave)"],
  ].forEach(([v, l]) => {
    const o = document.createElement("option");
    o.value = v;
    o.textContent = l;
    bgSel.appendChild(o);
  });
  bgSel.value = ls.bgStyle || "dreamy-bokeh";
  bgSel.addEventListener("change", () => {
    Object.assign(ls, { bgStyle: bgSel.value });
    slide.livingStage = Object.assign({}, ls);
    setDirty(true);
    renderLivingAndAudioTab(container, slide);
    reloadStage(true);
  });
  bgGrp.appendChild(bgSel);
  secLive.appendChild(bgGrp);

  if (ls.bgStyle === "dreamy-bokeh" || ls.bgStyle === "editorial-blur") {
    const blurBgGrp = document.createElement("label");
    blurBgGrp.className = "field-group";
    blurBgGrp.innerHTML = `<span>تصویر پایه برای پس‌زمینهٔ محو (اختیاری)</span>`;
    const blurBgSel = document.createElement("select");
    blurBgSel.className = "select-ctrl";
    [
      { value: "", label: "خودکار (استفاده از عکس اسلاید یا استودیو)" },
      ...(state.starterAssets || []).map((a) => ({ value: a.url, label: `✨ ${a.label}` })),
      ...(state.images || []).map((im) => ({ value: im, label: `📁 ${im}` })),
    ].forEach((optItem) => {
      const o = document.createElement("option");
      o.value = optItem.value;
      o.textContent = optItem.label;
      blurBgSel.appendChild(o);
    });
    blurBgSel.value = ls.bgImage || "";
    blurBgSel.addEventListener("change", () => {
      if (blurBgSel.value) ls.bgImage = blurBgSel.value;
      else delete ls.bgImage;
      slide.livingStage = Object.assign({}, ls);
      setDirty(true);
      reloadStage(true);
    });
    blurBgGrp.appendChild(blurBgSel);
    secLive.appendChild(blurBgGrp);
  }

  const intGrp = document.createElement("label");
  intGrp.className = "field-group";
  intGrp.innerHTML = `<span>شدت پس‌زمینهٔ زنده</span>`;
  const intSel = document.createElement("select");
  intSel.className = "select-ctrl";
  [
    ["podcast", "پادکست استاندارد (متعادل و آرام)"],
    ["subtle", "ملایم (Subtle)"],
    ["dynamic", "پرانرژی (Dynamic)"],
    ["off", "خاموش (فقط برای این اسلاید)"],
  ].forEach(([v, l]) => {
    const o = document.createElement("option");
    o.value = v;
    o.textContent = l;
    intSel.appendChild(o);
  });
  intSel.value = ls.intensity || "podcast";
  intSel.addEventListener("change", () => {
    Object.assign(ls, { intensity: intSel.value });
    slide.livingStage = Object.assign({}, ls);
    setDirty(true);
    reloadStage(true);
  });
  intGrp.appendChild(intSel);
  secLive.appendChild(intGrp);

  // Imperceptible Silk-Glide subsection (foreground images & visual items on top of background ONLY)
  const floatSub = document.createElement("div");
  floatSub.className = "float-divider-group";
  floatSub.innerHTML = `
    <div class="override-head">
      <span>لغزش ابریشمی اجزای روی پس‌زمینه</span>
      <span class="bilingual-sub">Silk Glide</span>
    </div>
    <p class="panel-hint">لغزش بسیار نرم و تقریباً ثابت (نامحسوس) فقط برای عکس‌ها و قاب‌های روی پس‌زمینه — متن‌ها، کارت‌ها و نمودارها کاملاً ثابت می‌مانند.</p>
  `;

  const modeGrp = document.createElement("label");
  modeGrp.className = "field-group";
  modeGrp.innerHTML = `<span>محدودهٔ لغزش نرم</span>`;
  const modeSel = document.createElement("select");
  modeSel.className = "select-ctrl";
  modeSel.id = "livingFloatModeSelect";
  [
    ["images-only", "فقط عکس‌ها و اجزای روی پس‌زمینه (پیشنهادی · بسیار نرم)"],
    ["selective", "بعضی کارت‌ها و عکس‌ها (انتخابی)"],
    ["all-items", "همهٔ کارت‌ها و عکس‌ها"],
    ["off", "خاموش (کاملاً ثابت)"],
  ].forEach(([v, l]) => {
    const o = document.createElement("option");
    o.value = v;
    o.textContent = l;
    modeSel.appendChild(o);
  });
  modeSel.value = ls.microMotion === false ? "off" : (ls.floatMode || "images-only");
  modeGrp.appendChild(modeSel);
  floatSub.appendChild(modeGrp);

  const styleGrp = document.createElement("label");
  styleGrp.className = "field-group";
  styleGrp.innerHTML = `<span>سبک لغزش</span>`;
  const styleSel = document.createElement("select");
  styleSel.className = "select-ctrl";
  styleSel.id = "livingFloatStyleSelect";
  [
    ["silk-glide", "لغزش ابریشمی نامحسوس (تقریباً ثابت)"],
    ["optical-breathe", "تنفس اپتیکی بسیار ملایم"],
  ].forEach(([v, l]) => {
    const o = document.createElement("option");
    o.value = v;
    o.textContent = l;
    styleSel.appendChild(o);
  });
  styleSel.value = ls.floatStyle || "silk-glide";
  styleGrp.appendChild(styleSel);
  floatSub.appendChild(styleGrp);

  const ampRow = document.createElement("label");
  ampRow.className = "slider-row";
  const ampVal = Number(ls.floatAmplitude ?? 2);
  ampRow.innerHTML = `<span>دامنهٔ لغزش (بسیار ظریف): <strong class="mono-num">${ampVal} px</strong></span>`;
  const ampInp = document.createElement("input");
  ampInp.type = "range";
  ampInp.id = "livingFloatAmpSlider";
  ampInp.min = "0";
  ampInp.max = "8";
  ampInp.step = "0.25";
  ampInp.value = String(ampVal);
  ampRow.appendChild(ampInp);
  floatSub.appendChild(ampRow);

  const spdRow = document.createElement("label");
  spdRow.className = "slider-row";
  const spdVal = Number(ls.floatSpeed ?? 0.45);
  spdRow.innerHTML = `<span>نرمی و کندی حرکت: <strong class="mono-num">${spdVal.toFixed(2)}x</strong></span>`;
  const spdInp = document.createElement("input");
  spdInp.type = "range";
  spdInp.id = "livingFloatSpeedSlider";
  spdInp.min = "0.2";
  spdInp.max = "1.5";
  spdInp.step = "0.05";
  spdInp.value = String(spdVal);
  spdRow.appendChild(spdInp);
  floatSub.appendChild(spdRow);

  const ratioRow = document.createElement("label");
  ratioRow.className = "slider-row";
  const ratioVal = Number(ls.floatRatio ?? 0.75);
  ratioRow.innerHTML = `<span>سهم آیتم‌های لغزان: <strong class="mono-num">${Math.round(ratioVal * 100)}%</strong></span>`;
  const ratioInp = document.createElement("input");
  ratioInp.type = "range";
  ratioInp.id = "livingFloatRatioSlider";
  ratioInp.min = "0.25";
  ratioInp.max = "1";
  ratioInp.step = "0.05";
  ratioInp.value = String(ratioVal);
  ratioRow.appendChild(ratioInp);
  floatSub.appendChild(ratioRow);

  const seedRow = document.createElement("div");
  seedRow.className = "btn-row-wrap";
  const rerollFloatBtn = document.createElement("button");
  rerollFloatBtn.type = "button";
  rerollFloatBtn.id = "btnRerollFloatSeed";
  rerollFloatBtn.className = "btn btn-sm btn-ghost";
  rerollFloatBtn.textContent = "🎲 الگوی تصادفی جدید برای این اسلاید";
  seedRow.appendChild(rerollFloatBtn);
  floatSub.appendChild(seedRow);

  const updateFloatControlsState = () => {
    const isOff = modeSel.value === "off";
    const isSel = modeSel.value === "selective";
    styleSel.disabled = isOff;
    ampInp.disabled = isOff;
    spdInp.disabled = isOff;
    ratioInp.disabled = isOff || !isSel;
    ratioRow.style.display = isSel ? "" : "none";
    rerollFloatBtn.disabled = isOff || !isSel;
    rerollFloatBtn.style.display = isSel ? "" : "none";
  };
  updateFloatControlsState();

  modeSel.addEventListener("change", () => {
    updateFloatControlsState();
    syncFloatLive({ floatMode: modeSel.value });
  });
  styleSel.addEventListener("change", () => {
    syncFloatLive({ floatStyle: styleSel.value });
  });
  ampInp.addEventListener("input", () => {
    const v = parseFloat(ampInp.value);
    ampRow.querySelector("strong").textContent = `${v} px`;
    syncFloatLive({ floatAmplitude: v });
  });
  spdInp.addEventListener("input", () => {
    const v = parseFloat(spdInp.value);
    spdRow.querySelector("strong").textContent = `${v.toFixed(2)}x`;
    syncFloatLive({ floatSpeed: v });
  });
  ratioInp.addEventListener("input", () => {
    const v = parseFloat(ratioInp.value);
    ratioRow.querySelector("strong").textContent = `${Math.round(v * 100)}%`;
    syncFloatLive({ floatRatio: v });
  });
  rerollFloatBtn.addEventListener("click", () => {
    const nextSeed = (Number(ls.floatSeed) || 0) + 1;
    syncFloatLive({ floatSeed: nextSeed });
    setStatus("الگوی لغزش نرم تغییر کرد ✓");
  });

  secLive.appendChild(floatSub);

  const applyAllBtn = document.createElement("button");
  applyAllBtn.type = "button";
  applyAllBtn.className = "btn btn-sm btn-amber";
  applyAllBtn.textContent = "تنظیم به‌عنوان پیش‌فرض کل پروژه";
  applyAllBtn.addEventListener("click", () => {
    if (!state.data) return;
    state.data.livingStage = {
      bgStyle: bgSel.value,
      intensity: intSel.value,
      microMotion: modeSel.value !== "off" && parseFloat(ampInp.value) > 0,
      floatMode: modeSel.value,
      floatStyle: styleSel.value,
      floatAmplitude: parseFloat(ampInp.value),
      floatSpeed: parseFloat(spdInp.value),
      floatRatio: parseFloat(ratioInp.value),
      floatSeed: Number(ls.floatSeed) || 0,
    };
    (state.data.slides || []).forEach((s) => { delete s.livingStage; });
    setDirty(true);
    reloadStage(true);
    setStatus("تنظیمات پس‌زمینهٔ زنده و لغزش ابریشمی روی کل پروژه اعمال شد ✓");
  });
  secLive.appendChild(applyAllBtn);
  container.appendChild(secLive);

  // Cinematic Sliding B-Roll Backdrop & Progress Ribbon Section
  const secBroll = document.createElement("div");
  secBroll.className = "inspector-section";
  secBroll.innerHTML = `
    <div class="section-title">
      <span>پس‌زمینهٔ تصویری و B-Roll لغزنده</span>
      <span class="bilingual-sub">Sliding B-Roll &amp; Progress</span>
    </div>
    <p class="panel-hint">چند تصویر مستند اضافه کنید تا همزمان با صحبت شما در پس‌زمینهٔ این اسلاید به آرامی لغزش و محو شوند.</p>
  `;

  const currentBroll = Array.isArray(slide.broll_images)
    ? slide.broll_images.slice()
    : (typeof slide.broll_images === "string"
      ? slide.broll_images.split(/\r?\n|,/).map((x) => x.trim()).filter(Boolean)
      : (slide.bg_image ? [slide.bg_image] : []));

  const brollListEl = document.createElement("div");
  brollListEl.className = "broll-list";
  if (currentBroll.length === 0) {
    const emp = document.createElement("div");
    emp.className = "panel-hint";
    emp.textContent = "هنوز تصویری برای پس‌زمینهٔ این اسلاید انتخاب نشده است.";
    brollListEl.appendChild(emp);
  } else {
    currentBroll.forEach((srcVal, bIdx) => {
      const row = document.createElement("div");
      row.className = "broll-item-row";
      const thumb = document.createElement("img");
      thumb.src = resolveImageUrl(srcVal);
      thumb.alt = "";
      const lbl = document.createElement("span");
      lbl.className = "broll-item-name";
      lbl.textContent = String(srcVal);
      const rm = document.createElement("button");
      rm.type = "button";
      rm.className = "btn btn-sm btn-ghost";
      rm.textContent = "✕";
      rm.title = "حذف این تصویر";
      rm.addEventListener("click", () => {
        const nextList = currentBroll.filter((_, i) => i !== bIdx);
        if (nextList.length === 0) {
          delete slide.broll_images;
          delete slide.bg_image;
        } else if (nextList.length === 1) {
          delete slide.broll_images;
          slide.bg_image = nextList[0];
        } else {
          delete slide.bg_image;
          slide.broll_images = nextList;
        }
        setDirty(true);
        renderLivingAndAudioTab(container, slide);
        reloadStage(true);
      });
      row.appendChild(thumb);
      row.appendChild(lbl);
      row.appendChild(rm);
      brollListEl.appendChild(row);
    });
  }
  secBroll.appendChild(brollListEl);

  const addBrollRow = document.createElement("div");
  addBrollRow.style.display = "flex";
  addBrollRow.style.gap = "6px";
  const brollPickSel = document.createElement("select");
  brollPickSel.className = "select-ctrl";
  brollPickSel.style.flex = "1";
  [
    { value: "", label: "انتخاب تصویر برای افزودن به B-Roll..." },
    ...(state.images || []).map((im) => ({ value: im, label: `📁 ${im}` })),
    ...(state.starterAssets || []).map((a) => ({ value: a.url, label: `✨ ${a.label}` })),
  ].forEach((optItem) => {
    const o = document.createElement("option");
    o.value = optItem.value;
    o.textContent = optItem.label;
    brollPickSel.appendChild(o);
  });
  const addBrollBtn = document.createElement("button");
  addBrollBtn.type = "button";
  addBrollBtn.className = "btn btn-sm btn-amber";
  addBrollBtn.textContent = "+ افزودن";
  addBrollBtn.addEventListener("click", () => {
    const chosen = brollPickSel.value;
    if (!chosen) return;
    const nextList = [...currentBroll, chosen];
    if (nextList.length === 1) {
      slide.bg_image = nextList[0];
      delete slide.broll_images;
    } else {
      slide.broll_images = nextList;
      delete slide.bg_image;
    }
    setDirty(true);
    renderLivingAndAudioTab(container, slide);
    reloadStage(true);
  });
  addBrollRow.appendChild(brollPickSel);
  addBrollRow.appendChild(addBrollBtn);
  secBroll.appendChild(addBrollRow);

  const dimRow = document.createElement("label");
  dimRow.className = "slider-row";
  const dimCurrent = Number(slide.bg_dim ?? (state.data && state.data.bg_dim) ?? 0.66);
  dimRow.innerHTML = `<span>تیرگی پس‌زمینه برای خوانایی متن: <strong class="mono-num">${Math.round(dimCurrent * 100)}%</strong></span>`;
  const dimInp = document.createElement("input");
  dimInp.type = "range";
  dimInp.min = "0.2";
  dimInp.max = "0.9";
  dimInp.step = "0.02";
  dimInp.value = String(dimCurrent);
  dimInp.addEventListener("input", () => {
    slide.bg_dim = parseFloat(dimInp.value);
    dimRow.querySelector("strong").textContent = `${Math.round(slide.bg_dim * 100)}%`;
    setDirty(true);
    scheduleReload(false);
  });
  dimRow.appendChild(dimInp);
  secBroll.appendChild(dimRow);

  const blurRow = document.createElement("label");
  blurRow.className = "slider-row";
  const blurCurrent = Number(slide.bg_blur ?? (state.data && state.data.bg_blur) ?? 1.6);
  blurRow.innerHTML = `<span>عمق محو تصویر پس‌زمینه: <strong class="mono-num">${blurCurrent.toFixed(1)} px</strong></span>`;
  const blurInp = document.createElement("input");
  blurInp.type = "range";
  blurInp.min = "0";
  blurInp.max = "12";
  blurInp.step = "0.4";
  blurInp.value = String(blurCurrent);
  blurInp.addEventListener("input", () => {
    slide.bg_blur = parseFloat(blurInp.value);
    blurRow.querySelector("strong").textContent = `${slide.bg_blur.toFixed(1)} px`;
    setDirty(true);
    scheduleReload(false);
  });
  blurRow.appendChild(blurInp);
  secBroll.appendChild(blurRow);

  const rbToggle = document.createElement("label");
  rbToggle.className = "toggle-chip";
  const rbChk = document.createElement("input");
  rbChk.type = "checkbox";
  rbChk.checked = Boolean(slide.reading_bar ?? (state.data && state.data.reading_bar));
  rbChk.addEventListener("change", () => {
    slide.reading_bar = rbChk.checked;
    setDirty(true);
    reloadStage(true);
  });
  rbToggle.appendChild(rbChk);
  const rbSpan = document.createElement("span");
  rbSpan.textContent = "نمایش نوار پیشرفت سینمایی پایین صحنه (Reading Bar)";
  rbToggle.appendChild(rbSpan);
  secBroll.appendChild(rbToggle);

  // Luxury Cinema Switches (35mm Film Grain, Optical Gold Sheen, Top Chapter Rail)
  const makeCinemaSwitch = (propKey, labelText) => {
    const lbl = document.createElement("label");
    lbl.className = "toggle-chip";
    const chk = document.createElement("input");
    chk.type = "checkbox";
    chk.checked = Boolean(slide[propKey] ?? (state.data && state.data[propKey]));
    chk.addEventListener("change", () => {
      slide[propKey] = chk.checked;
      setDirty(true);
      reloadStage(true);
    });
    const sp = document.createElement("span");
    sp.textContent = labelText;
    lbl.append(chk, sp);
    return lbl;
  };
  secBroll.appendChild(makeCinemaSwitch("film_grain", "بافت فیلم ۳۵ میلی‌متری (35mm Film Grain)"));
  secBroll.appendChild(makeCinemaSwitch("luxury_sheen", "انعکاس نور طلایی روی کارت‌ها (Luxury Optical Sheen)"));
  secBroll.appendChild(makeCinemaSwitch("chapter_bar", "نوار سرفصل فصل/اسلاید در بالای صحنه (Chapter Rail)"));
  secBroll.appendChild(makeCinemaSwitch("lower_third", "کارت معرفی گوینده در پایین صحنه (Broadcast Lower-Third)"));
  secBroll.appendChild(makeCinemaSwitch("hide_captions", "مخفی کردن تمام زیرنویس‌ها و کپشن‌ها برای ظاهر مینیمال (Hide Captions)"));

  const brollStyleRow = document.createElement("div");
  brollStyleRow.className = "field-group";
  brollStyleRow.style.marginTop = "8px";
  brollStyleRow.innerHTML = `<div class="field-label-row"><strong>حرکت تصاویر چندگانه پس‌زمینه (B-Roll Motion)</strong></div>`;
  const brollStyleSel = document.createElement("select");
  brollStyleSel.className = "select-ctrl";
  [
    { value: "crossfade-slide", label: "محو و لغزش کن‌برنز (Crossfade Slide)" },
    { value: "crossfade", label: "محو نرم کلاسیک (Soft Crossfade)" },
  ].forEach((optItem) => {
    const o = document.createElement("option");
    o.value = optItem.value;
    o.textContent = optItem.label;
    brollStyleSel.appendChild(o);
  });
  brollStyleSel.value = slide.broll_style || (state.data && state.data.broll_style) || "crossfade-slide";
  brollStyleSel.addEventListener("change", () => {
    slide.broll_style = brollStyleSel.value;
    setDirty(true);
    reloadStage(true);
  });
  brollStyleRow.appendChild(brollStyleSel);
  secBroll.appendChild(brollStyleRow);

  // Floating B-Roll Cutaway Photo (SCAM-safe above camera box on 16:9)
  const cutGroup = document.createElement("div");
  cutGroup.className = "field-group";
  cutGroup.style.marginTop = "10px";
  cutGroup.innerHTML = `<div class="field-label-row"><strong>تصویر کات‌اوی شناور بالای دوربین (Floating B-Roll Cutaway)</strong></div>`;
  const cutSel = document.createElement("select");
  cutSel.className = "select-ctrl";
  [
    { value: "", label: "بدون کات‌اوی شناور (Off)" },
    ...(state.images || []).map((im) => ({ value: im, label: `📁 ${im}` })),
    ...(state.starterAssets || []).map((a) => ({ value: a.url, label: `✨ ${a.label}` })),
  ].forEach((optItem) => {
    const o = document.createElement("option");
    o.value = optItem.value;
    o.textContent = optItem.label;
    cutSel.appendChild(o);
  });
  cutSel.value = slide.cutaway_image || "";
  cutSel.addEventListener("change", () => {
    if (!cutSel.value) delete slide.cutaway_image;
    else slide.cutaway_image = cutSel.value;
    setDirty(true);
    reloadStage(true);
  });
  cutGroup.appendChild(cutSel);

  const cutCapInp = document.createElement("input");
  cutCapInp.type = "text";
  cutCapInp.className = "text-input";
  cutCapInp.placeholder = "توضیح کوتاه زیر عکس کات‌اوی (Cutaway Caption)...";
  cutCapInp.value = slide.cutaway_caption || "";
  cutCapInp.addEventListener("input", () => {
    if (!cutCapInp.value.trim()) delete slide.cutaway_caption;
    else slide.cutaway_caption = cutCapInp.value;
    setDirty(true);
    scheduleReload(false);
  });
  cutGroup.appendChild(cutCapInp);

  const calloutInp = document.createElement("input");
  calloutInp.type = "text";
  calloutInp.className = "text-input";
  calloutInp.placeholder = "یادداشت شواهد میان‌اسلاید (Mid-Slide Callout Note)...";
  calloutInp.value = typeof slide.callout === "string"
    ? slide.callout
    : (slide.callout && slide.callout.text ? slide.callout.text : "");
  calloutInp.addEventListener("input", () => {
    const v = calloutInp.value.trim();
    if (!v) delete slide.callout;
    else if (slide.callout && typeof slide.callout === "object") slide.callout.text = v;
    else slide.callout = { label: "NOTE", text: v };
    setDirty(true);
    scheduleReload(false);
  });
  cutGroup.appendChild(calloutInp);
  secBroll.appendChild(cutGroup);

  container.appendChild(secBroll);

  // Audio & SFX Section
  const secSfx = document.createElement("div");
  secSfx.className = "inspector-section";
  secSfx.innerHTML = `
    <div class="section-title">
      <span>افکت‌های صوتی داخلی (Sound FX)</span>
      <span class="bilingual-sub">Web Audio Synth</span>
    </div>
    <p class="panel-hint">در زمان پخش انیمیشن و همچنین از طریق کنسول OBS می‌توانید افکت‌های صوتی زیر را پخش کنید.</p>
  `;

  const volRow = document.createElement("label");
  volRow.className = "slider-row";
  volRow.innerHTML = `<span>بلندی صدای افکت‌ها: <strong class="mono-num">${Math.round(state.sfxVolume * 100)}%</strong></span>`;
  const volInp = document.createElement("input");
  volInp.type = "range";
  volInp.min = "0";
  volInp.max = "1";
  volInp.step = "0.05";
  volInp.value = String(state.sfxVolume);
  volInp.addEventListener("input", () => {
    state.sfxVolume = parseFloat(volInp.value);
    volRow.querySelector("strong").textContent = `${Math.round(state.sfxVolume * 100)}%`;
    if (window.StageSFX) window.StageSFX.setVolume(state.sfxVolume);
    if (els.stageFrame.contentWindow) {
      els.stageFrame.contentWindow.postMessage({ cmd: "sfxConfig", volume: state.sfxVolume, muted: state.sfxMuted }, "*");
    }
  });
  volRow.appendChild(volInp);
  secSfx.appendChild(volRow);

  const sfxGrid = document.createElement("div");
  sfxGrid.className = "btn-row-wrap";
  ((window.StageSFX && window.StageSFX.CATALOG) || []).forEach((item) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "btn btn-sm btn-ghost";
    b.textContent = `${item.icon} ${item.label}`;
    b.addEventListener("click", () => {
      if (window.StageSFX) {
        window.StageSFX.setMuted(false);
        window.StageSFX.setVolume(state.sfxVolume);
        window.StageSFX.play(item.id, state.sfxVolume);
      }
    });
    sfxGrid.appendChild(b);
  });
  secSfx.appendChild(sfxGrid);
  container.appendChild(secSfx);

  // Per-Slide Recording, Mistake Punch-In & Stitch Export Card
  const slides = (state.data && state.data.slides) || [];
  const cov = computeSlideCoverage(state.recManifest, slides);
  const activeTake = cov.activeBySlide[state.activeIndex] || null;
  const secRec = document.createElement("div");
  secRec.className = "inspector-section";
  secRec.innerHTML = `
    <div class="section-title">
      <span>ضبط هر اسلاید، اصلاح خطا و مونتاژ نهایی</span>
      <span class="bilingual-sub">FFmpeg Studio</span>
    </div>
    <div class="rec-studio-summary-card">
      <div class="rec-studio-summary-row">
        <strong>پوشش پروژه: ${fa(cov.coveredSlides)} از ${fa(cov.totalSlides)} اسلاید</strong>
        <span class="count-chip mono-num" dir="ltr">${formatClockTime(cov.totalEffectiveSec)}</span>
      </div>
      <div class="panel-hint" style="margin:0">
        ${activeTake
          ? `برداشت فعال این اسلاید: <strong>${activeTake.label || activeTake.id}</strong> (${formatClockTime(activeTake.effectiveSec ?? activeTake.durationSec ?? 0)})`
          : "برای این اسلاید هنوز ضبط فعالی ثبت نشده است. می‌توانید فقط این اسلاید را ضبط کرده و در پایان همه را با FFmpeg به هم بچسبانید."}
      </div>
      <button id="btnInspOpenRecStudio" type="button" class="btn btn-amber" style="width:100%">
        🎬 باز کردن استودیو ضبط و مونتاژ برای اسلاید ${fa(state.activeIndex + 1)}
      </button>
    </div>
  `;
  container.appendChild(secRec);
  const btnOpenFromInsp = secRec.querySelector("#btnInspOpenRecStudio");
  if (btnOpenFromInsp) {
    btnOpenFromInsp.addEventListener("click", () => recordingStudioModal.open(state.activeIndex));
  }
}

function renderContentTab(container, slide) {
  const tpl = String(slide.template || "quote").replace(/-/g, "_");
  const schema = schemas[tpl] || { label: tpl, fields: [] };

  // 1. Template switch + rich syntax tip
  const secMeta = document.createElement("div");
  secMeta.className = "inspector-section";
  secMeta.innerHTML = `<div class="section-title"><span>ساختار اسلاید</span></div>`;

  const tplGroup = document.createElement("label");
  tplGroup.className = "field-group";
  tplGroup.innerHTML = `<div class="field-label-row"><strong>نوع قالب</strong></div>`;
  const tplSel = document.createElement("select");
  tplSel.className = "select-ctrl";
  (window.TEMPLATE_INDEX || []).forEach((it) => {
    const o = document.createElement("option");
    o.value = it.name;
    o.textContent = (it.schema && it.schema.label) || it.name;
    tplSel.appendChild(o);
  });
  tplSel.value = schemas[tpl] ? tpl : "title_card";
  tplSel.addEventListener("change", () => {
    slide.template = tplSel.value;
    setDirty(true);
    renderSlidesList();
    renderInspector();
    reloadStage(true);
  });
  tplGroup.appendChild(tplSel);
  secMeta.appendChild(tplGroup);

  const tip = document.createElement("div");
  tip.className = "rich-syntax-tip";
  tip.innerHTML = `فرمت کلمات زنده: <code>*رنگ تاکیدی*</code> · <code>==هایلایت زرد==</code> · <code>__زیرخط انیمیشنی__</code>`;
  secMeta.appendChild(tip);
  container.appendChild(secMeta);

  // AI B-Roll Generator Quick Panel for this slide
  const secAiGen = document.createElement("div");
  secAiGen.className = "inspector-section ai-broll-card";
  secAiGen.innerHTML = `
    <div class="section-title">
      <span>🤖 تولید تصاویر مرتبط با هوش مصنوعی (AI B-Roll)</span>
      <span class="bilingual-sub">Local Picture Model AI</span>
    </div>
    <p class="panel-hint" style="margin-bottom:8px;">
      تصاویر مستند متناسب با متن پرامپتر این اسلاید تولید کنید تا نمایش تصویر هیچ‌گاه متوقف یا تکراری نشود.
    </p>
    <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin-bottom:6px;">
      <select id="inspAiModelSel" class="select-ctrl" style="flex:1;min-width:130px;font-size:11px;">
        <option value="local">مدل محلی (سریع و آفلاین)</option>
        <option value="gemini">مدل ابری جمنای</option>
      </select>
      <select id="inspAiCountSel" class="select-ctrl" style="width:110px;font-size:11px;">
        <option value="auto">تعداد خودکار</option>
        <option value="2">۲ تصویر</option>
        <option value="3" selected>۳ تصویر</option>
        <option value="4">۴ تصویر</option>
      </select>
      <button id="btnInspGenerateAiImages" type="button" class="btn btn-sm btn-amber" style="flex:1;min-width:140px;">
        ✨ تولید و الصاق تصاویر AI
      </button>
    </div>
    <div id="inspAiGenStatus" class="panel-hint" style="min-height:16px;color:#f59e0b;font-size:11px;"></div>
  `;

  const btnAi = secAiGen.querySelector("#btnInspGenerateAiImages");
  const modelSel = secAiGen.querySelector("#inspAiModelSel");
  const countSel = secAiGen.querySelector("#inspAiCountSel");
  const statDiv = secAiGen.querySelector("#inspAiGenStatus");
  if (state.lastAiGenMsg && state.lastAiGenSlideIdx === state.activeIndex) {
    statDiv.textContent = state.lastAiGenMsg;
  }

  btnAi?.addEventListener("click", async () => {
    if (!state.projectName || state.activeIndex < 0) return;
    btnAi.disabled = true;
    btnAi.textContent = "⏳ در حال تولید...";
    statDiv.textContent = "در حال پردازش و رندر تصاویر مستند با هوش مصنوعی...";

    try {
      const resp = await fetch(`/api/projects/${encodeURIComponent(state.projectName)}/slides/${state.activeIndex}/generate-ai-images`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          model: modelSel.value,
          count: countSel.value,
        }),
      });
      const res = await resp.json();
      if (!resp.ok) throw new Error(res.error || "خطا در تولید تصاویر");

      (res.generatedImages || []).forEach((g) => {
        if (!state.images.includes(g.filename)) state.images.push(g.filename);
      });

      state.data.slides[state.activeIndex] = res.slide;
      state.lastAiGenMsg = `✅ ${res.count} تصویر هوش مصنوعی با موفقیت تولید و الصاق شد.`;
      state.lastAiGenSlideIdx = state.activeIndex;
      setDirty(true);
      renderSlidesList();
      renderInspector();
      reloadStage(true);
      setStatus(`تصاویر هوش مصنوعی برای اسلاید ${state.activeIndex + 1} تولید و الصاق شد ✓`);
    } catch (err) {
      statDiv.textContent = `❌ خطا: ${err.message}`;
      setStatus(`خطا: ${err.message}`);
    } finally {
      btnAi.disabled = false;
      btnAi.textContent = "✨ تولید و الصاق تصاویر AI";
    }
  });

  container.appendChild(secAiGen);

  // 2. Schema-driven fields
  const secFields = document.createElement("div");
  secFields.className = "inspector-section";
  secFields.innerHTML = `<div class="section-title"><span>محتوای اسلاید</span><span>${schema.label || tpl}</span></div>`;

  const editableFields = [];
  (schema.fields || []).forEach((f) => {
    if (f.editable) editableFields.push(f);
    const group = document.createElement("div");
    group.className = "field-group";

    const labelRow = document.createElement("div");
    labelRow.className = "field-label-row";
    labelRow.innerHTML = `<strong>${f.label || f.key}</strong>` + (f.editable ? '<span class="editable-tag">قابل تنظیم روی بوم</span>' : "");
    group.appendChild(labelRow);

    if (f.type === "textarea") {
      const ta = document.createElement("textarea");
      ta.className = "textarea-input";
      ta.dir = "auto";
      ta.value = slide[f.key] ?? "";
      ta.addEventListener("input", () => {
        slide[f.key] = ta.value;
        setDirty(true);
        renderSlidesList();
        scheduleReload(false);
      });
      group.appendChild(ta);
    } else if (f.type === "list") {
      const ta = document.createElement("textarea");
      ta.className = "textarea-input";
      ta.dir = "auto";
      ta.value = Array.isArray(slide[f.key]) ? slide[f.key].join("\n") : (slide[f.key] || "");
      ta.addEventListener("input", () => {
        slide[f.key] = ta.value.split("\n").map((x) => x.trim()).filter(Boolean);
        setDirty(true);
        scheduleReload(false);
      });
      group.appendChild(ta);
    } else if (f.type === "select") {
      const sel = document.createElement("select");
      sel.className = "select-ctrl";
      (f.options || []).forEach((optItem) => {
        const val = Array.isArray(optItem) ? optItem[0] : optItem;
        const lbl = Array.isArray(optItem) ? optItem[1] : optItem;
        const opt = document.createElement("option");
        opt.value = val === "auto" ? "" : val;
        if (val === "auto") opt.textContent = "ارث‌بری / خودکار";
        else if (val === "random") opt.textContent = "🎲 تصادفی (با بذر قطعی)";
        else opt.textContent = (FX_CAT.presetLabels && FX_CAT.presetLabels[val]) || lbl || val;
        sel.appendChild(opt);
      });
      sel.value = slide[f.key] || "";
      sel.addEventListener("change", () => {
        if (!sel.value) delete slide[f.key];
        else slide[f.key] = sel.value;
        setDirty(true);
        reloadStage(true);
      });
      group.appendChild(sel);
    } else if (f.type === "table" || f.type === "series") {
      if (f.type === "series") {
        const ta = document.createElement("textarea");
        ta.className = "textarea-input";
        ta.value = Array.isArray(slide[f.key]) ? JSON.stringify(slide[f.key], null, 2) : String(slide[f.key] ?? "");
        ta.addEventListener("input", () => {
          slide[f.key] = ta.value;
          setDirty(true);
          scheduleReload(false);
        });
        group.appendChild(ta);
      } else {
        const rows = Array.isArray(slide[f.key]) ? slide[f.key] : [];
        const cols = f.columns || [];
        const tableBox = document.createElement("div");
        const renderRows = () => {
          tableBox.innerHTML = "";
          rows.forEach((rowObj, rIdx) => {
            const rowBox = document.createElement("div");
            Object.assign(rowBox.style, { display: "flex", gap: "6px", alignItems: "center", marginBottom: "8px" });
            cols.forEach(([cKey, cLbl]) => {
              const inp = document.createElement("input");
              inp.type = "text";
              inp.className = "text-input";
              inp.dir = "auto";
              inp.placeholder = cLbl;
              inp.value = (rowObj && rowObj[cKey]) ?? "";
              inp.style.flex = "1";
              inp.addEventListener("input", () => {
                if (!rows[rIdx] || typeof rows[rIdx] !== "object") rows[rIdx] = {};
                rows[rIdx][cKey] = inp.value;
                slide[f.key] = rows;
                setDirty(true);
                scheduleReload(false);
              });
              rowBox.appendChild(inp);
            });
            const delBtn = document.createElement("button");
            delBtn.type = "button";
            delBtn.className = "icon-btn danger";
            delBtn.textContent = "✕";
            delBtn.addEventListener("click", () => {
              rows.splice(rIdx, 1);
              slide[f.key] = rows;
              setDirty(true);
              renderRows();
              reloadStage(true);
            });
            rowBox.appendChild(delBtn);
            tableBox.appendChild(rowBox);
          });
          const addBtn = document.createElement("button");
          addBtn.type = "button";
          addBtn.className = "btn btn-sm btn-ghost";
          addBtn.textContent = "+ افزودن سطر";
          addBtn.addEventListener("click", () => {
            const newRow = {};
            cols.forEach(([cKey]) => { newRow[cKey] = ""; });
            rows.push(newRow);
            slide[f.key] = rows;
            setDirty(true);
            renderRows();
            reloadStage(true);
          });
          tableBox.appendChild(addBtn);
        };
        renderRows();
        group.appendChild(tableBox);
      }
    } else if (f.type === "boolean") {
      const chk = document.createElement("label");
      chk.className = "toggle-chip";
      const inp = document.createElement("input");
      inp.type = "checkbox";
      inp.checked = slide[f.key] !== false;
      inp.addEventListener("change", () => {
        slide[f.key] = inp.checked;
        setDirty(true);
        scheduleReload(false);
      });
      chk.append(inp, document.createTextNode(f.label || f.key));
      group.appendChild(chk);
    } else if (f.type === "image") {
      const imgSel = document.createElement("select");
      imgSel.className = "select-ctrl";
      const noneOpt = document.createElement("option");
      noneOpt.value = "";
      noneOpt.textContent = "— بدون تصویر —";
      imgSel.appendChild(noneOpt);

      if (state.images.length) {
        const projGrp = document.createElement("optgroup");
        projGrp.label = "تصاویر آپلودشده در پروژه";
        state.images.forEach((imgName) => {
          const o = document.createElement("option");
          o.value = imgName;
          o.textContent = imgName;
          projGrp.appendChild(o);
        });
        imgSel.appendChild(projGrp);
      }

      if (state.starterAssets.length) {
        const libGrp = document.createElement("optgroup");
        libGrp.label = "بانک تصاویر آماده (نقشه، مقاله، آزمایشگاه، استودیو)";
        state.starterAssets.forEach((asset) => {
          const o = document.createElement("option");
          o.value = asset.url;
          o.textContent = `${asset.category}: ${asset.label}`;
          libGrp.appendChild(o);
        });
        imgSel.appendChild(libGrp);
      }

      const rawImg = String(slide[f.key] || "");
      const curImg = rawImg.replace(/^img\//, "");
      const inProj = state.images.includes(curImg);
      const inStarter = state.starterAssets.some((a) => a.url === rawImg);
      if (rawImg && !inProj && !inStarter) {
        const custom = document.createElement("option");
        custom.value = rawImg;
        custom.textContent = rawImg;
        imgSel.appendChild(custom);
      }
      imgSel.value = inProj ? curImg : rawImg;

      const thumbButtons = [];
      const syncActiveThumb = (val) => {
        thumbButtons.forEach(({ btn, url }) => {
          btn.classList.toggle("active", Boolean(val) && (val === url || resolveImageUrl(val) === url));
        });
      };

      imgSel.addEventListener("change", () => {
        if (!imgSel.value) delete slide[f.key];
        else slide[f.key] = imgSel.value;
        syncActiveThumb(slide[f.key] || "");
        setDirty(true);
        scheduleReload(false);
      });
      group.appendChild(imgSel);

      if (state.starterAssets.length) {
        const pickerBox = document.createElement("div");
        pickerBox.className = "asset-picker-box";
        const pickerHead = document.createElement("div");
        pickerHead.className = "asset-picker-head";
        pickerHead.innerHTML = `<span>انتخاب سریع از بانک تصاویر آماده:</span>`;
        if (slide[f.key]) {
          const clrBtn = document.createElement("button");
          clrBtn.type = "button";
          clrBtn.className = "icon-btn";
          clrBtn.textContent = "حذف تصویر";
          clrBtn.addEventListener("click", () => {
            delete slide[f.key];
            imgSel.value = "";
            syncActiveThumb("");
            setDirty(true);
            reloadStage(false);
          });
          pickerHead.appendChild(clrBtn);
        }
        pickerBox.appendChild(pickerHead);

        const grid = document.createElement("div");
        grid.className = "asset-thumb-grid";
        state.starterAssets.forEach((asset) => {
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = "asset-thumb-btn" + (slide[f.key] === asset.url ? " active" : "");
          btn.title = `${asset.label} (${asset.category})`;
          btn.innerHTML = `<img src="${asset.url}" alt="${asset.label}" decoding="async"><span>${asset.label}</span>`;
          btn.addEventListener("click", () => {
            slide[f.key] = asset.url;
            imgSel.value = asset.url;
            syncActiveThumb(asset.url);
            setDirty(true);
            reloadStage(false);
            setStatus(`تصویر «${asset.label}» روی اسلاید قرار گرفت ✓`);
          });
          thumbButtons.push({ btn, url: asset.url });
          grid.appendChild(btn);
        });
        pickerBox.appendChild(grid);
        group.appendChild(pickerBox);
      }

      const upRow = document.createElement("div");
      upRow.className = "upload-row";
      const fileInp = document.createElement("input");
      fileInp.type = "file";
      fileInp.accept = "image/*";
      fileInp.style.fontSize = "11px";
      fileInp.addEventListener("change", async () => {
        const file = fileInp.files && fileInp.files[0];
        if (!file || !state.projectName) return;
        setStatus("در حال آپلود تصویر...");
        try {
          const resp = await fetch(`/api/projects/${encodeURIComponent(state.projectName)}/images?filename=${encodeURIComponent(file.name)}`, {
            method: "POST",
            body: file,
          });
          const res = await resp.json();
          if (!resp.ok) throw new Error(res.error || "خطا در آپلود");
          if (!state.images.includes(res.filename)) state.images.push(res.filename);
          slide[f.key] = res.filename;
          setDirty(true);
          renderInspector();
          reloadStage(false);
          setStatus("تصویر آپلود شد");
        } catch (err) {
          setStatus("خطا در آپلود تصویر: " + err.message);
        }
      });
      upRow.appendChild(fileInp);
      group.appendChild(upRow);
    } else if (f.type === "number") {
      const inp = document.createElement("input");
      inp.type = "number";
      inp.className = "text-input";
      inp.dir = "ltr";
      inp.step = (f.key === "zoom_scale" || f.key === "scale") ? "0.05" : "1";
      inp.value = slide[f.key] ?? f.default ?? "";
      inp.addEventListener("change", () => {
        if (inp.value === "" && f.default === undefined) {
          delete slide[f.key];
        } else {
          slide[f.key] = Number(inp.value) || 0;
        }
        setDirty(true);
        reloadStage(true);
      });
      group.appendChild(inp);

      if (tpl === "article_zoom" && f.key === "zoom_y") {
        const pickZoomBtn = document.createElement("button");
        pickZoomBtn.type = "button";
        pickZoomBtn.className = "btn btn-sm btn-amber";
        pickZoomBtn.textContent = "🎯 انتخاب نقطهٔ زوم روی بوم (برای حالت تصویر)";
        pickZoomBtn.addEventListener("click", () => {
          startPickTarget((px, py) => {
            const dims = FORMAT_DIMS[activeFormat()] || FORMAT_DIMS["16:9"];
            slide.zoom_mode = "image";
            slide.zoom_x = Math.max(8, Math.min(92, Math.round((px / dims.w) * 100)));
            slide.zoom_y = Math.max(8, Math.min(92, Math.round((py / dims.h) * 100)));
            renderInspector();
            reloadStage(true);
            setStatus(`نقطهٔ زوم تصویر روی (${fa(slide.zoom_x)}٪، ${fa(slide.zoom_y)}٪) تنظیم شد ✓`);
          });
        });
        group.appendChild(pickZoomBtn);
      }
    } else {
      const inp = document.createElement("input");
      inp.type = "text";
      inp.className = "text-input";
      inp.dir = "auto";
      inp.value = slide[f.key] ?? "";
      inp.addEventListener("input", () => {
        slide[f.key] = inp.value;
        setDirty(true);
        renderSlidesList();
        scheduleReload(false);
      });
      group.appendChild(inp);
    }

    secFields.appendChild(group);
  });
  container.appendChild(secFields);

  // 3. Narration (`say`), Transition & Logo
  const secNar = document.createElement("div");
  secNar.className = "inspector-section";
  secNar.innerHTML = `<div class="section-title"><span>گفتار، ترنزیشن و لوگو</span></div>`;

  const sayGroup = document.createElement("div");
  sayGroup.className = "field-group";
  sayGroup.innerHTML = `<div class="field-label-row"><strong>متن گفتار (say)</strong></div>`;
  const sayTa = document.createElement("textarea");
  sayTa.className = "textarea-input";
  sayTa.dir = "auto";
  sayTa.placeholder = "متنی که روی تله‌پرامپتر می‌خوانید...";
  sayTa.value = slide.say || "";
  sayTa.addEventListener("input", () => {
    slide.say = sayTa.value;
    setDirty(true);
    scheduleReload(false);
  });
  sayGroup.appendChild(sayTa);
  secNar.appendChild(sayGroup);

  // Beginner one-click Motion Personality (5 presets, A1)
  const mpGroup = document.createElement("div");
  mpGroup.className = "field-group";
  mpGroup.innerHTML = `<div class="field-label-row"><strong>شخصیت حرکتی (Motion Personality)</strong></div>`;
  const mpSel = document.createElement("select");
  mpSel.className = "select-ctrl";
  const mpMap = FX_CAT.motionPersonalities || {};
  [
    { value: "", label: "ارث‌بری از پروژه (پیش‌فرض تحریریه)" },
    ...Object.keys(mpMap).map((k) => ({ value: k, label: mpMap[k].label || k })),
  ].forEach((opt) => {
    const o = document.createElement("option");
    o.value = opt.value;
    o.textContent = opt.label;
    mpSel.appendChild(o);
  });
  mpSel.value = slide.motionPersonality || slide.motion_personality || "";
  mpSel.addEventListener("change", () => {
    delete slide.motion_personality;
    if (!mpSel.value) delete slide.motionPersonality;
    else slide.motionPersonality = mpSel.value;
    setDirty(true);
    reloadStage(true);
  });
  mpGroup.appendChild(mpSel);
  secNar.appendChild(mpGroup);

  // Beginner one-click Animation Pace & Step-by-Step Reveal (Slow Real-Edit Mode)
  const paceGroup = document.createElement("div");
  paceGroup.className = "field-group";
  paceGroup.innerHTML = `<div class="field-label-row"><strong>سرعت و ریتم انیمیشن (Animation Pace)</strong></div>`;
  const paceSel = document.createElement("select");
  paceSel.className = "select-ctrl";
  const paceMap = FX_CAT.motionPacePresets || {};
  [
    { value: "", label: "ارث‌بری از پروژه (Inherit)" },
    ...Object.keys(paceMap).map((k) => ({ value: k, label: paceMap[k].label || k })),
  ].forEach((opt) => {
    const o = document.createElement("option");
    o.value = opt.value;
    o.textContent = opt.label;
    paceSel.appendChild(o);
  });
  paceSel.value = slide.motionPace || slide.motion_pace || "";
  paceSel.addEventListener("change", () => {
    delete slide.motion_pace;
    if (!paceSel.value) delete slide.motionPace;
    else slide.motionPace = paceSel.value;
    setDirty(true);
    reloadStage(true);
  });
  paceGroup.appendChild(paceSel);

  // Beginner one-click Progressive Item Reveal Mode
  const revRow = document.createElement("div");
  revRow.style.marginTop = "8px";
  revRow.innerHTML = `<div class="field-label-row"><strong>نحوه نمایش آیتم‌ها (Item Reveal · Step-by-Step)</strong></div>`;
  const revSel = document.createElement("select");
  revSel.className = "select-ctrl";
  const revMap = FX_CAT.revealModes || {};
  [
    { value: "", label: "خودکار بر اساس ریتم (Auto)" },
    ...Object.keys(revMap).map((k) => ({ value: k, label: revMap[k].label || k })),
  ].forEach((opt) => {
    const o = document.createElement("option");
    o.value = opt.value;
    o.textContent = opt.label;
    revSel.appendChild(o);
  });
  revSel.value = slide.revealMode || slide.reveal_mode || "";
  revSel.addEventListener("change", () => {
    delete slide.reveal_mode;
    if (!revSel.value) delete slide.revealMode;
    else slide.revealMode = revSel.value;
    setDirty(true);
    reloadStage(true);
  });
  revRow.appendChild(revSel);
  paceGroup.appendChild(revRow);

  // Collapsible Advanced Fine-Tune: exact speed multiplier, step delay (seconds), and Apply to All Slides
  const paceAdv = document.createElement("details");
  paceAdv.className = "advanced-block";
  paceAdv.style.marginTop = "8px";
  const paceAdvSum = document.createElement("summary");
  paceAdvSum.textContent = "پیشرفته: سرعت دقیق و مکث گام‌به‌گام (Advanced Speed & Step Delay)";
  paceAdvSum.style.cursor = "pointer";
  paceAdvSum.style.fontSize = "12px";
  paceAdvSum.style.opacity = "0.85";
  paceAdv.appendChild(paceAdvSum);

  const paceAdvBody = document.createElement("div");
  paceAdvBody.style.display = "grid";
  paceAdvBody.style.gap = "8px";
  paceAdvBody.style.marginTop = "8px";

  const spdWrap = document.createElement("label");
  spdWrap.style.fontSize = "12px";
  const curSpd = slide.motionSpeed != null ? Number(slide.motionSpeed) : 1.0;
  spdWrap.innerHTML = `ضریب سرعت (۰.۳۵ خیلی آرام تا ۱.۸ سریع): <strong class="spd-val">${curSpd.toFixed(2)}×</strong>`;
  const spdInput = document.createElement("input");
  spdInput.type = "range";
  spdInput.min = "0.35";
  spdInput.max = "1.80";
  spdInput.step = "0.05";
  spdInput.value = String(curSpd);
  spdInput.style.width = "100%";
  spdInput.addEventListener("input", () => {
    const v = Number(spdInput.value);
    spdWrap.querySelector(".spd-val").textContent = v.toFixed(2) + "×";
    if (Math.abs(v - 1.0) < 0.01) delete slide.motionSpeed;
    else slide.motionSpeed = v;
    setDirty(true);
    reloadStage(true);
  });
  spdWrap.appendChild(spdInput);
  paceAdvBody.appendChild(spdWrap);

  const gapWrap = document.createElement("label");
  gapWrap.style.fontSize = "12px";
  const curGap = slide.stepDelay != null ? Number(slide.stepDelay) : 0;
  gapWrap.innerHTML = `مکث بین هر مورد گام‌به‌گام (Step Delay): <strong class="gap-val">${curGap.toFixed(2)}s</strong>`;
  const gapInput = document.createElement("input");
  gapInput.type = "range";
  gapInput.min = "0";
  gapInput.max = "3.0";
  gapInput.step = "0.1";
  gapInput.value = String(curGap);
  gapInput.style.width = "100%";
  gapInput.addEventListener("input", () => {
    const v = Number(gapInput.value);
    gapWrap.querySelector(".gap-val").textContent = v.toFixed(2) + "s";
    if (v <= 0.001) delete slide.stepDelay;
    else slide.stepDelay = v;
    setDirty(true);
    reloadStage(true);
  });
  gapWrap.appendChild(gapInput);
  paceAdvBody.appendChild(gapWrap);

  const applyAllBtn = document.createElement("button");
  applyAllBtn.type = "button";
  applyAllBtn.className = "btn btn-ghost btn-sm";
  applyAllBtn.textContent = "اعمال این ریتم روی کل ویدیو (Apply Pace to Project)";
  applyAllBtn.addEventListener("click", () => {
    if (!state.data) return;
    if (slide.motionPersonality) state.data.motionPersonality = slide.motionPersonality;
    else delete state.data.motionPersonality;
    if (slide.motionPace) state.data.motionPace = slide.motionPace;
    else delete state.data.motionPace;
    if (slide.revealMode) state.data.revealMode = slide.revealMode;
    else delete state.data.revealMode;
    if (slide.motionSpeed != null) state.data.motionSpeed = slide.motionSpeed;
    else delete state.data.motionSpeed;
    if (slide.stepDelay != null) state.data.stepDelay = slide.stepDelay;
    else delete state.data.stepDelay;
    setDirty(true);
    reloadStage(true);
    if (typeof showToast === "function") showToast("ریتم انیمیشن روی کل پروژه اعمال شد");
  });
  paceAdvBody.appendChild(applyAllBtn);
  paceAdv.appendChild(paceAdvBody);
  paceGroup.appendChild(paceAdv);
  secNar.appendChild(paceGroup);

  // Beginner one-click Text Animation Suite (14 RTL-safe presets, A2)
  const tmGroup = document.createElement("div");
  tmGroup.className = "field-group";
  tmGroup.innerHTML = `<div class="field-label-row"><strong>انیمیشن متن (Text Animation)</strong></div>`;
  const tmSel = document.createElement("select");
  tmSel.className = "select-ctrl";
  const tmMap = FX_CAT.textAnimations || {};
  [
    { value: "", label: "خودکار بر اساس قالب (Auto)" },
    ...Object.keys(tmMap).map((k) => ({ value: k, label: tmMap[k].label || k })),
  ].forEach((opt) => {
    const o = document.createElement("option");
    o.value = opt.value;
    o.textContent = opt.label;
    tmSel.appendChild(o);
  });
  tmSel.value = slide.textMotion || slide.text_motion || "";
  tmSel.addEventListener("change", () => {
    delete slide.text_motion;
    if (!tmSel.value) delete slide.textMotion;
    else slide.textMotion = tmSel.value;
    setDirty(true);
    reloadStage(true);
  });
  tmGroup.appendChild(tmSel);
  secNar.appendChild(tmGroup);

  // Transition Library 3.0 (40 categorized broadcast & YouTuber transitions)
  const trGroup = document.createElement("div");
  trGroup.className = "field-group";
  trGroup.innerHTML = `<div class="field-label-row"><strong>ترنزیشن ورود اسلاید (Transition · 40)</strong></div>`;
  const trSel = document.createElement("select");
  trSel.className = "select-ctrl";
  [
    { value: "", label: "ارث‌بری از سبک پروژه (Inherit)" },
    { value: "random", label: "🎲 تصادفی (با بذر قطعی)" },
  ].forEach((tr) => {
    const o = document.createElement("option");
    o.value = tr.value;
    o.textContent = tr.label;
    trSel.appendChild(o);
  });
  const trLib = FX_CAT.transitionLibrary || {};
  const trCats = FX_CAT.transitionCategories || {};
  const catOrder = Object.keys(trCats);
  if (catOrder.length && Object.keys(trLib).length) {
    catOrder.forEach((ck) => {
      const members = (FX_CAT.transitions || []).filter((k) => trLib[k] && trLib[k].cat === ck);
      if (!members.length) return;
      const og = document.createElement("optgroup");
      og.label = `${trCats[ck].label} (${trCats[ck].labelEn})`;
      members.forEach((v) => {
        const o = document.createElement("option");
        o.value = v;
        o.textContent = FX_CAT.transitionLabels[v] || v;
        og.appendChild(o);
      });
      trSel.appendChild(og);
    });
  } else {
    (FX_CAT.transitions || []).forEach((v) => {
      const o = document.createElement("option");
      o.value = v;
      o.textContent = FX_CAT.transitionLabels[v] || v;
      trSel.appendChild(o);
    });
  }
  trSel.value = slide.transition || "";
  trSel.addEventListener("change", () => {
    if (!trSel.value) delete slide.transition;
    else slide.transition = trSel.value;
    setDirty(true);
    reloadStage(true);
  });
  trGroup.appendChild(trSel);

  // Collapsible Advanced Transition Timing (duration, delay, ease, intensity)
  const trAdv = document.createElement("details");
  trAdv.className = "advanced-block";
  trAdv.style.marginTop = "8px";
  const trAdvSum = document.createElement("summary");
  trAdvSum.textContent = "پیشرفته: زمان‌بندی ترنزیشن (Advanced Timing)";
  trAdvSum.style.cursor = "pointer";
  trAdvSum.style.fontSize = "12px";
  trAdvSum.style.opacity = "0.85";
  trAdv.appendChild(trAdvSum);

  const curTT = slide.transitionTiming || slide.transition_timing || {};
  const ensureTT = () => {
    if (!slide.transitionTiming || typeof slide.transitionTiming !== "object") {
      slide.transitionTiming = Object.assign({}, slide.transition_timing || {});
      delete slide.transition_timing;
    }
    return slide.transitionTiming;
  };
  const ttGrid = document.createElement("div");
  ttGrid.style.cssText = "display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:8px;";

  const mkNumCtrl = (labelFa, key, placeholder, min, max, step) => {
    const wrap = document.createElement("label");
    wrap.style.cssText = "display:flex;flex-direction:column;gap:4px;font-size:11px;";
    const sp = document.createElement("span");
    sp.textContent = labelFa;
    const inp = document.createElement("input");
    inp.type = "number";
    inp.className = "text-input";
    inp.min = String(min);
    inp.max = String(max);
    inp.step = String(step);
    inp.placeholder = placeholder;
    if (curTT[key] != null) inp.value = String(curTT[key]);
    inp.addEventListener("change", () => {
      const tt = ensureTT();
      if (inp.value === "") delete tt[key];
      else tt[key] = Number(inp.value);
      if (!Object.keys(tt).length) delete slide.transitionTiming;
      setDirty(true);
      reloadStage(true);
    });
    wrap.append(sp, inp);
    return wrap;
  };

  ttGrid.appendChild(mkNumCtrl("مدت (Duration s)", "duration", "0.52", 0.14, 1.8, 0.04));
  ttGrid.appendChild(mkNumCtrl("تأخیر (Delay s)", "delay", "0.0", 0, 1.0, 0.05));
  ttGrid.appendChild(mkNumCtrl("شدت (Intensity)", "intensity", "1.0", 0.25, 1.6, 0.1));

  const easeWrap = document.createElement("label");
  easeWrap.style.cssText = "display:flex;flex-direction:column;gap:4px;font-size:11px;";
  const easeLbl = document.createElement("span");
  easeLbl.textContent = "منحنی شتاب (Ease)";
  const easeSel = document.createElement("select");
  easeSel.className = "select-ctrl";
  [
    { value: "", label: "پیش‌فرض (Auto)" },
    ...(FX_CAT.easingFamilies || ["vox", "fluid", "snappy", "silk", "sharp", "cinematic", "spring"]).map((k) => ({ value: k, label: k })),
  ].forEach((opt) => {
    const o = document.createElement("option");
    o.value = opt.value;
    o.textContent = opt.label;
    easeSel.appendChild(o);
  });
  easeSel.value = curTT.ease || "";
  easeSel.addEventListener("change", () => {
    const tt = ensureTT();
    if (!easeSel.value) delete tt.ease;
    else tt.ease = easeSel.value;
    if (!Object.keys(tt).length) delete slide.transitionTiming;
    setDirty(true);
    reloadStage(true);
  });
  easeWrap.append(easeLbl, easeSel);
  ttGrid.appendChild(easeWrap);

  trAdv.appendChild(ttGrid);
  trGroup.appendChild(trAdv);
  secNar.appendChild(trGroup);

  // Virtual Camera (A5) + Continuous Full-Slide Filming Camera Controls
  const camGroup = document.createElement("div");
  camGroup.className = "field-group";
  camGroup.innerHTML = `<div class="field-label-row"><strong>🎥 دوربین مجازی و فیلم‌برداری زنده از صحنه (Virtual Camera · A5)</strong></div>`;
  const camSel = document.createElement("select");
  camSel.className = "select-ctrl";
  const camMap = FX_CAT.cameraPresets || {};
  const curCamObj = (slide.camera && typeof slide.camera === "object") ? slide.camera : null;
  const curCamPreset = typeof slide.camera === "string" ? slide.camera : (curCamObj ? (curCamObj.preset || "none") : "");
  [
    { value: "", label: "ارث‌بری / ثابت (Inherit · Static)" },
    ...Object.keys(camMap).map((k) => ({ value: k, label: camMap[k].label || k })),
  ].forEach((opt) => {
    const o = document.createElement("option");
    o.value = opt.value;
    o.textContent = opt.label;
    camSel.appendChild(o);
  });
  camSel.value = curCamPreset;
  camSel.addEventListener("change", () => {
    if (!camSel.value || camSel.value === "none") delete slide.camera;
    else if (curCamObj) slide.camera = Object.assign({}, curCamObj, { preset: camSel.value });
    else slide.camera = camSel.value;
    setDirty(true);
    renderInspector();
    reloadStage(true);
  });
  camGroup.appendChild(camSel);

  const isContinuousPreset = curCamPreset === "cinema-floating-cam"
    || curCamPreset === "doc-handheld-cam"
    || Boolean(curCamObj && curCamObj.continuous);
  if (els.btnToggleFloatingCam) {
    els.btnToggleFloatingCam.classList.toggle("btn-amber", isContinuousPreset);
    els.btnToggleFloatingCam.classList.toggle("btn-ghost", !isContinuousPreset);
  }

  const camAdv = document.createElement("details");
  camAdv.className = "advanced-block";
  camAdv.style.marginTop = "6px";
  if (isContinuousPreset) camAdv.open = true;
  const camAdvSum = document.createElement("summary");
  camAdvSum.textContent = "تنظیمات زوم تنفسی داخل/خارج، لرزش آهسته تصادفی و قاب کل اسلاید (Live Filming Cam)";
  camAdvSum.style.cssText = "cursor:pointer;font-size:12px;opacity:0.9;color:#fcd34d;";
  camAdv.appendChild(camAdvSum);
  const camGrid = document.createElement("div");
  camGrid.style.cssText = "display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:8px;";
  const ensureCamObj = () => {
    if (!slide.camera || typeof slide.camera !== "object") {
      slide.camera = {
        preset: typeof slide.camera === "string" && slide.camera !== "none" ? slide.camera : "cinema-floating-cam",
        continuous: true,
        wholeStage: true,
      };
    }
    return slide.camera;
  };
  const mkCamNum = (lbl, key, ph, min, max, step) => {
    const w = document.createElement("label");
    w.style.cssText = "display:flex;flex-direction:column;gap:4px;font-size:11px;";
    const sp = document.createElement("span");
    sp.textContent = lbl;
    const inp = document.createElement("input");
    inp.type = "number";
    inp.dir = "ltr";
    inp.className = "text-input";
    inp.min = String(min); inp.max = String(max); inp.step = String(step); inp.placeholder = ph;
    if (curCamObj && curCamObj[key] != null) inp.value = String(curCamObj[key]);
    inp.addEventListener("change", () => {
      const c = ensureCamObj();
      if (inp.value === "") delete c[key];
      else c[key] = Number(inp.value);
      setDirty(true);
      reloadStage(true);
    });
    w.append(sp, inp);
    return w;
  };
  camGrid.appendChild(mkCamNum("دامنه زوم داخل/خارج (Zoom In/Out)", "zoomInOutAmp", "0.032", 0, 0.08, 0.004));
  camGrid.appendChild(mkCamNum("سرعت زوم تنفسی (Zoom Speed)", "zoomSpeed", "0.38", 0.08, 2.5, 0.05));
  camGrid.appendChild(mkCamNum("دامنه لرزش/شناوری آهسته (Drift px)", "wanderAmp", "11", 0, 36, 1));
  camGrid.appendChild(mkCamNum("سرعت لرزش آهسته (Drift Speed)", "wanderSpeed", "0.32", 0.08, 2.2, 0.05));
  camGrid.appendChild(mkCamNum("چرخش نامحسوس دوربین (Tilt deg)", "rotAmp", "0.38", 0, 2.0, 0.05));
  camGrid.appendChild(mkCamNum("شدت کلی حرکت (Intensity)", "intensity", "1.0", 0.2, 1.5, 0.1));
  camGrid.appendChild(mkCamNum("پارالاکس پس‌زمینه (Parallax px)", "parallax", "16", 0, 42, 2));
  camGrid.appendChild(mkCamNum("بذر تصادفی حرکت (Random Seed)", "camSeed", "0", 0, 99999, 1));
  camAdv.appendChild(camGrid);

  const camWholeRow = document.createElement("div");
  camWholeRow.style.cssText = "display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;margin-top:8px;";
  const wholeChkLbl = document.createElement("label");
  wholeChkLbl.className = "toggle-chip";
  wholeChkLbl.style.fontSize = "11.5px";
  const wholeChk = document.createElement("input");
  wholeChk.type = "checkbox";
  wholeChk.checked = curCamObj ? curCamObj.wholeStage !== false : true;
  wholeChk.addEventListener("change", () => {
    const c = ensureCamObj();
    c.wholeStage = wholeChk.checked;
    c.continuous = true;
    setDirty(true);
    reloadStage(true);
  });
  wholeChkLbl.append(wholeChk, document.createTextNode("فیلم‌برداری از کل قاب اسلاید (Whole Slide Frame)"));

  const rerollCamSeedBtn = document.createElement("button");
  rerollCamSeedBtn.type = "button";
  rerollCamSeedBtn.className = "btn btn-sm btn-ghost";
  rerollCamSeedBtn.textContent = "🎲 مسیر تصادفی جدید";
  rerollCamSeedBtn.addEventListener("click", () => {
    const c = ensureCamObj();
    c.camSeed = Math.floor(Math.random() * 9000) + 100;
    setDirty(true);
    renderInspector();
    reloadStage(true);
    setStatus(`🎥 مسیر تصادفی جدید دوربین زنده (Seed: ${fa(c.camSeed)}) اعمال شد ✓`);
  });

  const applyAllCamBtn = document.createElement("button");
  applyAllCamBtn.type = "button";
  applyAllCamBtn.className = "btn btn-sm btn-amber";
  applyAllCamBtn.textContent = "🎬 اعمال این دوربین روی کل اسلایدها";
  applyAllCamBtn.addEventListener("click", () => {
    const slides = (state.data && state.data.slides) || [];
    if (!slides.length) return;
    const baseCam = slide.camera
      ? JSON.parse(JSON.stringify(slide.camera))
      : { preset: "cinema-floating-cam", continuous: true, wholeStage: true, zoomInOutAmp: 0.032, zoomSpeed: 0.38, wanderAmp: 11, wanderSpeed: 0.32, rotAmp: 0.38 };
    slides.forEach((sl, idx) => {
      if (typeof baseCam === "object" && baseCam !== null) {
        sl.camera = Object.assign({}, baseCam, { camSeed: (Number(baseCam.camSeed) || 101) + idx * 37 });
      } else {
        sl.camera = baseCam;
      }
    });
    setDirty(true);
    renderInspector();
    reloadStage(true);
    setStatus(`🎥 حالت دوربین فیلم‌برداری زنده روی تمام ${fa(slides.length)} اسلاید پروژه اعمال شد ✓`);
  });

  camWholeRow.append(wholeChkLbl, rerollCamSeedBtn, applyAllCamBtn);
  camAdv.appendChild(camWholeRow);
  camGroup.appendChild(camAdv);
  secNar.appendChild(camGroup);

  // Beginner one-click Particles & Weather Ambience (8 presets, A6) + Collapsible Advanced
  const ambGroup = document.createElement("div");
  ambGroup.className = "field-group";
  ambGroup.innerHTML = `<div class="field-label-row"><strong>ذرات و اتمسفر قطعی (Particles & Weather · A6)</strong></div>`;
  const ambSel = document.createElement("select");
  ambSel.className = "select-ctrl";
  const ambMap = FX_CAT.ambiencePresets || {};
  const curAmbObj = (slide.ambience && typeof slide.ambience === "object") ? slide.ambience : null;
  const curAmbPreset = typeof slide.ambience === "string" ? slide.ambience : (curAmbObj ? (curAmbObj.preset || "none") : "");
  [
    { value: "", label: "ارث‌بری / خاموش (Inherit · Off)" },
    ...Object.keys(ambMap).map((k) => ({ value: k, label: ambMap[k].label || k })),
  ].forEach((opt) => {
    const o = document.createElement("option");
    o.value = opt.value;
    o.textContent = opt.label;
    ambSel.appendChild(o);
  });
  ambSel.value = curAmbPreset;
  ambSel.addEventListener("change", () => {
    if (!ambSel.value || ambSel.value === "none") delete slide.ambience;
    else if (curAmbObj) slide.ambience = Object.assign({}, curAmbObj, { preset: ambSel.value });
    else slide.ambience = ambSel.value;
    setDirty(true);
    reloadStage(true);
  });
  ambGroup.appendChild(ambSel);

  const ambAdv = document.createElement("details");
  ambAdv.className = "advanced-block";
  ambAdv.style.marginTop = "6px";
  const ambAdvSum = document.createElement("summary");
  ambAdvSum.textContent = "پیشرفته: تراکم، سرعت و شفافیت ذرات (Advanced Particles)";
  ambAdvSum.style.cssText = "cursor:pointer;font-size:12px;opacity:0.85;";
  ambAdv.appendChild(ambAdvSum);
  const ambGrid = document.createElement("div");
  ambGrid.style.cssText = "display:grid;grid-template-columns:1fr 1fr 1fr;gap:6px;margin-top:8px;";
  const ensureAmbObj = () => {
    if (!slide.ambience || typeof slide.ambience !== "object") {
      slide.ambience = { preset: typeof slide.ambience === "string" ? slide.ambience : "studio-dust" };
    }
    return slide.ambience;
  };
  const mkAmbNum = (lbl, key, ph, min, max, step) => {
    const w = document.createElement("label");
    w.style.cssText = "display:flex;flex-direction:column;gap:4px;font-size:11px;";
    const sp = document.createElement("span");
    sp.textContent = lbl;
    const inp = document.createElement("input");
    inp.type = "number";
    inp.className = "text-input";
    inp.min = String(min); inp.max = String(max); inp.step = String(step); inp.placeholder = ph;
    if (curAmbObj && curAmbObj[key] != null) inp.value = String(curAmbObj[key]);
    inp.addEventListener("change", () => {
      const a = ensureAmbObj();
      if (inp.value === "") delete a[key];
      else a[key] = Number(inp.value);
      setDirty(true);
      reloadStage(true);
    });
    w.append(sp, inp);
    return w;
  };
  ambGrid.appendChild(mkAmbNum("تراکم (Density)", "density", "1.0", 0.35, 1.8, 0.1));
  ambGrid.appendChild(mkAmbNum("سرعت (Speed)", "speed", "1.0", 0.2, 2.5, 0.1));
  ambGrid.appendChild(mkAmbNum("شفافیت (Opacity)", "opacity", "0.45", 0.05, 1.0, 0.05));
  ambAdv.appendChild(ambGrid);
  ambGroup.appendChild(ambAdv);
  secNar.appendChild(ambGroup);

  const lmGroup = document.createElement("div");
  lmGroup.className = "field-group";
  lmGroup.innerHTML = `<div class="field-label-row"><strong>حالت انیمیشن لوگو در این اسلاید</strong></div>`;
  const lmSel = document.createElement("select");
  lmSel.className = "select-ctrl";
  [
    { value: "", label: "ارث‌بری از سبک پروژه" },
    { value: "random", label: "🎲 تصادفی (با بذر قطعی)" },
    { value: "__off__", label: "مخفی در این اسلاید" },
    ...(FX_CAT.logoMotions || []).map((v) => ({ value: v, label: FX_CAT.logoMotionLabels[v] || v })),
  ].forEach((lm) => {
    const o = document.createElement("option");
    o.value = lm.value;
    o.textContent = lm.label;
    lmSel.appendChild(o);
  });
  lmSel.value = slide.logo === false ? "__off__" : (slide.logo_motion || "");
  lmSel.addEventListener("change", () => {
    if (lmSel.value === "__off__") {
      slide.logo = false;
      delete slide.logo_motion;
    } else {
      if (slide.logo === false) delete slide.logo;
      if (!lmSel.value) delete slide.logo_motion;
      else slide.logo_motion = lmSel.value;
    }
    setDirty(true);
    reloadStage(true);
  });
  lmGroup.appendChild(lmSel);
  secNar.appendChild(lmGroup);

  // Stage Motion Pro: Stagger Direction, Outro, Surface Style & Stage Frame
  const MT = window.StageMotionTokens || {};
  const proGrid = document.createElement("div");
  proGrid.style.cssText = "display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:8px;";
  const mkProSelect = (lbl, propKey, altKey, catalogMap, inheritLabel) => {
    const wrap = document.createElement("label");
    wrap.className = "field-group";
    wrap.style.margin = "0";
    wrap.innerHTML = `<span style="font-size:11.5px;font-weight:700">${lbl}</span>`;
    const sel = document.createElement("select");
    sel.className = "select-ctrl";
    const o0 = document.createElement("option");
    o0.value = "";
    o0.textContent = inheritLabel;
    sel.appendChild(o0);
    Object.entries(catalogMap || {}).forEach(([k, v]) => {
      const o = document.createElement("option");
      o.value = k;
      o.textContent = (v && v.label) || k;
      sel.appendChild(o);
    });
    sel.value = slide[propKey] || (altKey && slide[altKey]) || "";
    sel.addEventListener("change", () => {
      if (altKey) delete slide[altKey];
      if (!sel.value) delete slide[propKey];
      else slide[propKey] = sel.value;
      setDirty(true);
      reloadStage(true);
    });
    wrap.appendChild(sel);
    return wrap;
  };
  proGrid.appendChild(mkProSelect("ترتیب ورود آیتم‌ها (Stagger)", "staggerDirection", "stagger_direction", MT.STAGGER_DIRECTIONS || FX_CAT.staggerDirections, "ارث‌بری از پروژه"));
  proGrid.appendChild(mkProSelect("انیمیشن خروج (Outro)", "outro", "outroPreset", MT.OUTRO_PRESETS || FX_CAT.outroPresets, "ارث‌بری از پروژه"));
  proGrid.appendChild(mkProSelect("سبک کارت (Surface)", "surfaceStyle", "surface_style", MT.SURFACE_STYLES || FX_CAT.surfaceStyles, "ارث‌بری از پروژه"));
  proGrid.appendChild(mkProSelect("قاب سینمایی (Frame)", "stageFrame", "stage_frame", MT.STAGE_FRAMES || FX_CAT.stageFrames, "ارث‌بری از پروژه"));
  secNar.appendChild(proGrid);

  // Timed Captions (SRT) & Viral Karaoke Style
  const capAdv = document.createElement("details");
  capAdv.className = "advanced-block";
  capAdv.style.marginTop = "10px";
  if (slide.srtText || slide.captions) capAdv.open = true;
  const capSum = document.createElement("summary");
  capSum.textContent = "زیرنویس تایم‌دار و کارائوکه (Timed Captions / SRT)";
  capSum.style.cssText = "cursor:pointer;font-size:12px;";
  capAdv.appendChild(capSum);

  const capBody = document.createElement("div");
  capBody.style.cssText = "display:flex;flex-direction:column;gap:8px;margin-top:8px;";
  capBody.appendChild(mkProSelect("استایل زیرنویس صحنه (Caption Style)", "captionStyle", "caption_style", MT.CAPTION_STYLES || FX_CAT.captionStyles, "پیش‌فرض (Broadcast Box)"));

  const srtTa = document.createElement("textarea");
  srtTa.className = "textarea-input";
  srtTa.dir = "ltr";
  srtTa.style.minHeight = "92px";
  srtTa.style.fontFamily = "monospace";
  srtTa.style.fontSize = "11px";
  srtTa.placeholder = "1\n00:00:00,200 --> 00:00:03,000\nمتن زیرنویس...";
  srtTa.value = typeof slide.srtText === "string" ? slide.srtText : (typeof slide.captions === "string" ? slide.captions : "");
  srtTa.addEventListener("input", () => {
    const val = srtTa.value.trim();
    if (!val) {
      delete slide.srtText;
      if (typeof slide.captions === "string") delete slide.captions;
    } else {
      slide.srtText = srtTa.value;
    }
    setDirty(true);
    scheduleReload(false);
  });
  capBody.appendChild(srtTa);

  const genSrtBtn = document.createElement("button");
  genSrtBtn.type = "button";
  genSrtBtn.className = "btn btn-sm btn-ghost";
  genSrtBtn.textContent = "✨ ساخت خودکار زیرنویس از متن گفتار (say)";
  genSrtBtn.addEventListener("click", () => {
    const rawSay = String(slide.say || slide.title || slide.text || "").replace(/\[[^\]]+\]/g, " ").replace(/[*~=_]/g, "").trim();
    const words = rawSay.split(/\s+/).filter(Boolean);
    if (!words.length) {
      setStatus("ابتدا متن گفتار (say) یا عنوان اسلاید را بنویسید");
      return;
    }
    const dur = Math.max(3, estimateSay(slide) || 6);
    const chunkSize = 5;
    const chunks = [];
    for (let i = 0; i < words.length; i += chunkSize) chunks.push(words.slice(i, i + chunkSize).join(" "));
    const fmtSrtTs = (sec) => {
      const msTotal = Math.round(Math.max(0, sec) * 1000);
      const h = Math.floor(msTotal / 3600000);
      const m = Math.floor((msTotal % 3600000) / 60000);
      const s = Math.floor((msTotal % 60000) / 1000);
      const ms = msTotal % 1000;
      return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")},${String(ms).padStart(3, "0")}`;
    };
    const sliceDur = (dur - 0.3) / chunks.length;
    const srtOut = chunks.map((txt, idx) => {
      const t0 = 0.2 + idx * sliceDur;
      const t1 = Math.max(t0 + 0.5, 0.2 + (idx + 1) * sliceDur);
      return `${idx + 1}\n${fmtSrtTs(t0)} --> ${fmtSrtTs(t1)}\n${txt}`;
    }).join("\n\n");
    srtTa.value = srtOut;
    slide.srtText = srtOut;
    if (!slide.captionStyle) slide.captionStyle = "karaoke-gold";
    setDirty(true);
    renderInspector();
    reloadStage(true);
    setStatus("زیرنویس تایم‌دار خودکار ساخته شد ✓");
  });
  capBody.appendChild(genSrtBtn);
  capAdv.appendChild(capBody);
  secNar.appendChild(capAdv);

  container.appendChild(secNar);

  // 3b. Mascot Character & Offline Audio Lip-Sync Controls
  const audInfo = state.slideAudioMap.get(slide) || null;
  renderMascotControls({
    container,
    slide,
    audioState: audInfo,
    setStatus,
    onDirtyReload: (reRenderInsp, autoPlay) => {
      setDirty(true);
      if (reRenderInsp) renderInspector();
      reloadStage(autoPlay);
    },
    onToneChange: (toneCfg, markDirty) => {
      if (markDirty) setDirty(true, false);
      if (els.stageFrame && els.stageFrame.contentWindow) {
        els.stageFrame.contentWindow.postMessage({ cmd: "mascotTone", tone: toneCfg }, "*");
      }
    },
    onToggleLiveMic: async () => {
      const res = await toggleEditorLiveMic();
      if (res && !res.ok && res.error) setStatus(res.error.fa || "خطا در میکروفن");
      else setStatus(isEditorLiveMicRunning() ? "میکروفن زنده فعال شد 🎙️" : "میکروفن زنده متوقف شد");
    },
    isLiveMicRunning: isEditorLiveMicRunning,
    onLoadAudioFile: async (file) => {
      setStatus(`در حال تحلیل صدای «${file.name}» برای لیپ‌سینک و لحن صدا...`);
      try {
        const { visemes, prosody } = await analyzeAudioWithProsodyOffline(file, 30);
        const url = URL.createObjectURL(file);
        state.slideAudioMap.set(slide, { url, fileName: file.name, track: visemes, prosody });
        slide.audio = file.name;
        setDirty(true);
        renderInspector();
        reloadStage(true);
        setStatus(`صدا، ${visemes.frames.length} فریم لیپ‌سینک و پروزودی (F0≈${Math.round(prosody.median_f0_hz || 0)}Hz) آماده شد ✓`);
      } catch (err) {
        setStatus("خطا در تحلیل فایل صوتی: " + err.message);
      }
    },
    onClearAudio: () => {
      const prev = state.slideAudioMap.get(slide);
      if (prev && prev.url) {
        try { URL.revokeObjectURL(prev.url); } catch (_) {}
      }
      state.slideAudioMap.delete(slide);
      if (state.previewAudio) {
        try { state.previewAudio.pause(); state.previewAudio.removeAttribute("src"); } catch (_) {}
      }
      delete slide.visemeTrack;
      delete slide.prosodyTrack;
      if (slide.mascot && typeof slide.mascot === "object") {
        delete slide.mascot.visemeTrack;
        delete slide.mascot.prosodyTrack;
      }
      setDirty(true);
      renderInspector();
      reloadStage(true);
      setStatus("فایل صدای پیش‌نمایش حذف شد");
    },
  });

  // 4. Position/Scale Overrides
  const ovFields = [...editableFields];
  if (tpl === "mascot_talk" || (slide.mascot && slide.mascot.enabled !== false)) {
    ovFields.push({ key: "mascot", label: "شخصیت عقاب (Mascot)" });
  }
  const hasLogo = (slide.logo && slide.logo !== false) || slide.logo_text || (state.data && (state.data.logo || state.data.logo_text));
  if (hasLogo && slide.logo !== false) ovFields.push({ key: "logo", label: "لوگو" });

  if (ovFields.length) {
    const secOv = document.createElement("div");
    secOv.className = "inspector-section";
    secOv.innerHTML = `<div class="section-title"><span>تنظیم موقعیت و اندازه (Overrides)</span></div>`;

    ovFields.forEach((f) => {
      const cur = readOverride(slide, f.key);
      const card = document.createElement("div");
      card.className = "override-card";
      const head = document.createElement("div");
      head.className = "override-head";
      head.innerHTML = `<span>${f.label || f.key}</span>`;
      const resetBtn = document.createElement("button");
      resetBtn.type = "button";
      resetBtn.className = "icon-btn";
      resetBtn.textContent = "بازنشانی";
      resetBtn.addEventListener("click", () => {
        writeOverride(slide, f.key, { x: 0, y: 0, scale: 1 });
        setDirty(true);
        renderInspector();
        scheduleReload(false);
      });
      head.appendChild(resetBtn);
      card.appendChild(head);

      const grid = document.createElement("div");
      grid.className = "override-grid";
      const mkNum = (lbl, prop, step, min, max) => {
        const wrap = document.createElement("label");
        wrap.textContent = lbl;
        const inp = document.createElement("input");
        inp.type = "number";
        inp.dir = "ltr";
        inp.step = String(step);
        inp.min = String(min);
        inp.max = String(max);
        inp.value = String(cur[prop]);
        inp.addEventListener("input", () => {
          const next = readOverride(slide, f.key);
          next[prop] = Number(inp.value) || (prop === "scale" ? 1 : 0);
          writeOverride(slide, f.key, next);
          setDirty(true);
          scheduleReload(false);
        });
        wrap.appendChild(inp);
        return wrap;
      };
      grid.append(mkNum("افقی (X)", "x", 10, -800, 800), mkNum("عمودی (Y)", "y", 10, -500, 500), mkNum("مقیاس", "scale", 0.05, 0.4, 2.2));
      card.appendChild(grid);
      secOv.appendChild(card);
    });
    container.appendChild(secOv);
  }
}

function renderInspector() {
  const slide = activeSlide();
  document.querySelectorAll(".insp-tab").forEach((t) => {
    t.classList.toggle("active", t.dataset.tab === state.activeTab);
  });

  if (!slide) {
    els.activeSlideBadge.textContent = "—";
    els.inspectorBody.innerHTML = '<div class="empty-state">اسلایدی برای ویرایش وجود ندارد.</div>';
    return;
  }

  els.activeSlideBadge.textContent = `اسلاید ${fa(state.activeIndex + 1)}`;
  els.inspectorBody.innerHTML = "";

  if (state.activeTab === "curves") {
    renderCurvesTab({
      container: els.inspectorBody,
      slide,
      projectData: state.data,
      onChange: handleSubModuleChange,
      onApplyProjectCurve: (mc) => {
        if (!state.data) return;
        state.data.motionCurve = mc;
        (state.data.slides || []).forEach((s) => { delete s.motionCurve; });
        setDirty(true);
        reloadStage(true);
        setStatus("منحنی نرمی حرکت روی تمام اسلایدها اعمال شد ✓");
      },
    });
  } else if (state.activeTab === "callouts") {
    renderAnnotationsTab({
      container: els.inspectorBody,
      slide,
      onChange: handleSubModuleChange,
      startPickTarget,
    });
  } else if (state.activeTab === "puppet") {
    renderPuppetInspector({
      container: els.inspectorBody,
      slide,
      projectData: state.data,
      duration: state.duration,
      currentTime: state.currentTime,
      onPuppetChange: (nextPuppet, markDirty) => {
        if (markDirty) setDirty(true);
        if (els.stageFrame.contentWindow) {
          els.stageFrame.contentWindow.postMessage({ cmd: "puppetConfig", puppet: nextPuppet }, "*");
        }
      },
      onDirtyReload: (rerenderInsp, autoPlay) => {
        setDirty(true);
        if (rerenderInsp) renderInspector();
        reloadStage(Boolean(autoPlay), autoPlay ? 0 : state.currentTime);
      },
      onApplyProjectDefault: (puppetCfg) => {
        if (!state.data) return;
        state.data.puppet = puppetCfg;
        (state.data.slides || []).forEach((s) => { delete s.puppet; });
        setDirty(true);
        reloadStage(false, state.currentTime);
        setStatus("تنظیمات عروسک روی کل پروژه اعمال شد ✓");
      },
      setStatus,
    });
  } else if (state.activeTab === "living") {
    renderLivingAndAudioTab(els.inspectorBody, slide);
  } else {
    renderContentTab(els.inspectorBody, slide);
  }
}

/* ---------------------------------------------------------------- Gallery & Script Importer Modals */
function renderGalleryModal() {
  const items = window.TEMPLATE_INDEX || [];
  const cats = ["همه", ...new Set(items.map((it) => (it.schema && it.schema.category) || "عمومی"))];
  els.galleryCats.innerHTML = "";
  cats.forEach((cat) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "pill-tab" + (state.galleryCategory === cat ? " active" : "");
    b.textContent = cat;
    b.addEventListener("click", () => {
      state.galleryCategory = cat;
      renderGalleryModal();
    });
    els.galleryCats.appendChild(b);
  });

  const q = (els.gallerySearch.value || "").trim().toLowerCase();
  els.galleryGrid.innerHTML = "";
  items.forEach((it) => {
    const s = it.schema || {};
    const cat = s.category || "عمومی";
    if (state.galleryCategory !== "همه" && cat !== state.galleryCategory) return;
    const hay = `${it.name} ${s.label || ""} ${s.description || ""} ${cat}`.toLowerCase();
    if (q && !hay.includes(q)) return;

    const card = document.createElement("button");
    card.type = "button";
    card.className = "gallery-card";
    card.innerHTML = `
      <div class="gallery-card-head">
        <span class="gallery-cat-badge">${cat}</span>
        <span class="bilingual-sub" dir="ltr">${it.name}</span>
      </div>
      <strong>${s.label || it.name}</strong>
      <p>${s.description || ""}</p>
    `;
    card.addEventListener("click", () => {
      insertTemplateSlide(it.name);
      els.galleryModal.classList.add("hidden");
      setStatus(`قالب «${s.label || it.name}» اضافه شد`);
    });
    els.galleryGrid.appendChild(card);
  });
}

function buildStarterPodcastSlides() {
  return [
    {
      template: "title_card",
      layout: "SLIDE",
      eyebrow: "اپیزود ویژهٔ پادکست",
      title: "چرا بعضی گفتگوها ==میلیونی== دیده می‌شوند؟",
      subtitle: "تحلیل ساختار ریتم، تصویرسازی زنده و نگه‌داشتن توجه مخاطب",
      image: "/assets/podcast-studio-mic.jpg",
      say: "سلام به همهٔ همراهان! در این قسمت قرار است راز ریتم زنده در پادکست‌های ویدیویی را بررسی کنیم.",
    },
    {
      template: "article_zoom",
      layout: "SCAM",
      eyebrow: "اسناد و پژوهش",
      publication: "Journal of Behavioral Economics · 2024",
      article_title: "چرا ==پاداش غیرقابل‌پیش‌بینی== توجه مغز را قفل می‌کند؟",
      author: "تیم پژوهشی دانشگاه زوریخ · صفحهٔ ۱۴",
      article_body: "بررسی ویدیوهای بلند در یوتیوب نشان می‌دهد تغییر ناگهانی صحنه بدون پیوستگی باعث خستگی چشم می‌شود.\nاما پس‌زمینهٔ محو همراه با حرکت نرم و تمرکز ناگهانی روی یک جملهٔ سندی بیشترین درگیری ذهنی را می‌سازد.",
      focus_text: "زوم سینمایی روی جملهٔ کلیدی مقاله و هایلایت ماژیکی، نرخ ماندگاری مخاطب را تا ۲.۴ برابر بالا می‌برد.",
      image: "/assets/archive-newspaper.jpg",
      paper_theme: "warm-paper",
      zoom_scale: 1.38,
      say: "این پژوهش دانشگاه زوریخ دقیقاً روی همین نکته دست می‌گذارد: وقتی سند یا مقاله را جلوی مخاطب زوم و هایلایت می‌کنید، تمرکز او تا دو و نیم برابر بیشتر می‌شود.",
    },
    {
      template: "image_full",
      layout: "SLIDE",
      title: "*پراکندگی جغرافیایی* الگوی تعامل مخاطبان",
      text: "نقاط داغ در اروپا و خاورمیانه بیشترین نرخ اشتراک‌گذاری پادکست‌های تحلیلی را دارند.",
      image: "/assets/world-map-dark.jpg",
      dots: ["28,40", "48,32,danger", "54,36", "61,42,danger", "75,44"],
      say: "روی نقشه می‌بینید که شهرهای اصلی مخاطبان پادکست‌های تحلیلی کجا متمرکز شده‌اند.",
    },
    {
      template: "line_chart",
      layout: "SCAM",
      title: "نرخ ماندگاری مخاطب در طول ۶۰ دقیقه",
      series: "پادکست با استیج زنده: 1;100, 15;89, 30;82, 45;76, 60;72\nپادکست ایستا بدون گرافیک: 1;100, 15;68, 30;51, 45;38, 60;29",
      suffix: "٪",
      chartCurve: { mode: "smooth", tension: 0.55, markers: true },
      vlines: [{ x: 30, label: "نقطهٔ افت تصویر ایستا", color: "danger" }],
      say: "این منحنی به وضوح نشان می‌دهد که استیج زنده تا پایان ساعت اول بیش از دو برابر مخاطب را نگه می‌دارد.",
    },
    {
      template: "podcast_end",
      layout: "SLIDE",
      eyebrow: "ممنون از همراهی شما",
      title: "اگر این گفتگو برایتان جذاب بود، *سابسکرایب* یادتان نرود",
      subtitle: "اپیزود بعدی هر پنج‌شنبه ساعت ۲۰",
      cta: "عضویت در کانال + زنگوله 🔔",
      image: "/assets/podcast-studio-mic.jpg",
      say: "ممنون که تا اینجا کنار ما بودید. نظرتان را در کامنت بنویسید و تا قسمت بعدی خدانگهدار!",
    },
  ];
}

/* ---------------------------------------------------------------- Style & Logo Modal */
function refreshLogoImageOptions() {
  els.projLogoImageSelect.innerHTML = "";
  const none = document.createElement("option");
  none.value = "";
  none.textContent = "— بدون تصویر لوگو —";
  els.projLogoImageSelect.appendChild(none);
  state.images.forEach((imgName) => {
    const o = document.createElement("option");
    o.value = imgName;
    o.textContent = imgName;
    els.projLogoImageSelect.appendChild(o);
  });
  const rawLogo = state.data && state.data.logo;
  const clean = typeof rawLogo === "string" ? rawLogo.replace(/^img\//, "") : "";
  if (clean && !state.images.includes(clean)) {
    const extra = document.createElement("option");
    extra.value = rawLogo;
    extra.textContent = rawLogo;
    els.projLogoImageSelect.appendChild(extra);
  }
  els.projLogoImageSelect.value = state.images.includes(clean) ? clean : (typeof rawLogo === "string" ? rawLogo : "");
}

function openStyleModal() {
  if (!state.data) return;
  refreshLogoImageOptions();
  state.pendingBrandKit = state.data.brandKit || "";
  if (els.projBrandKitSelect) els.projBrandKitSelect.value = state.data.brandKit || "";
  els.projThemeSelect.value = state.data.theme || "khordegir-dark";
  els.projPresetSelect.value = state.data.preset || "random";
  els.projTransitionSelect.value = state.data.transition || "random";
  if (els.projOutroSelect) els.projOutroSelect.value = state.data.outro || "none";
  if (els.projSurfaceSelect) els.projSurfaceSelect.value = state.data.surfaceStyle || "default";
  if (els.projFrameSelect) els.projFrameSelect.value = state.data.stageFrame || "none";
  if (els.projStaggerDirSelect) els.projStaggerDirSelect.value = state.data.staggerDirection || "start";
  els.projLogoMotionSelect.value = state.data.logo_motion || "random";
  els.projLogoPosSelect.value = state.data.logo_position || "top-left";
  els.projSeedInput.value = String(Number(state.data.seed) || 0);
  const ls = state.data.livingStage || {};
  els.projLivingBgSelect.value = ls.bgStyle || "dreamy-bokeh";
  els.projLivingIntensitySelect.value = ls.intensity || "podcast";
  const pod = state.data.podcast || {};
  els.projPodcastHost.value = pod.host || "";
  els.projPodcastShow.value = pod.showTitle || pod.show || "";
  els.projLogoTextInput.value = state.data.logo_text || "";
  els.styleModal.classList.remove("hidden");
}

function applyStyleModal() {
  if (!state.data) return;
  const MT = window.StageMotionTokens || {};
  const kitId = els.projBrandKitSelect ? els.projBrandKitSelect.value : "";
  const kit = kitId && (MT.BRAND_KITS || FX_CAT.brandKits || {})[kitId];
  if (kit) {
    state.data.brandKit = kit.id;
    state.data.motionPersonality = kit.motionPersonality;
    state.data.captionStyle = kit.captionStyle;
    state.data.puppet = Object.assign({}, state.data.puppet || {}, {
      preset: kit.puppetPreset,
      outfit: kit.puppetOutfit,
      skin: kit.puppetSkin,
    });
  } else if (!kitId) {
    delete state.data.brandKit;
  }

  state.data.theme = els.projThemeSelect.value;
  state.data.preset = els.projPresetSelect.value;
  state.data.transition = els.projTransitionSelect.value;
  if (els.projOutroSelect) {
    if (els.projOutroSelect.value && els.projOutroSelect.value !== "none") state.data.outro = els.projOutroSelect.value;
    else delete state.data.outro;
  }
  if (els.projSurfaceSelect) {
    if (els.projSurfaceSelect.value && els.projSurfaceSelect.value !== "default") state.data.surfaceStyle = els.projSurfaceSelect.value;
    else delete state.data.surfaceStyle;
  }
  if (els.projFrameSelect) {
    if (els.projFrameSelect.value && els.projFrameSelect.value !== "none") state.data.stageFrame = els.projFrameSelect.value;
    else delete state.data.stageFrame;
  }
  if (els.projStaggerDirSelect) {
    if (els.projStaggerDirSelect.value && els.projStaggerDirSelect.value !== "start") state.data.staggerDirection = els.projStaggerDirSelect.value;
    else delete state.data.staggerDirection;
  }
  state.data.logo_motion = els.projLogoMotionSelect.value;
  state.data.logo_position = els.projLogoPosSelect.value;
  state.data.seed = Number(els.projSeedInput.value) || 0;
  const prevLs = state.data.livingStage || {};
  state.data.livingStage = Object.assign({}, prevLs, {
    bgStyle: els.projLivingBgSelect.value,
    intensity: els.projLivingIntensitySelect.value,
    microMotion: prevLs.microMotion !== false,
  });
  const host = els.projPodcastHost.value.trim();
  const showTitle = els.projPodcastShow.value.trim();
  if (host || showTitle) {
    state.data.podcast = { host, show: showTitle, showTitle };
  }

  const imgVal = els.projLogoImageSelect.value;
  if (imgVal) state.data.logo = imgVal;
  else delete state.data.logo;

  const txtVal = els.projLogoTextInput.value.trim();
  if (txtVal) state.data.logo_text = txtVal;
  else delete state.data.logo_text;

  els.themeSelect.value = state.data.theme;
  els.styleModal.classList.add("hidden");
  setDirty(true);
  renderInspector();
  reloadStage(true);
  if (kit) setStatus(`کیت برند «${kit.label}» روی پروژه اعمال شد ✓`);
}

function rerollAllRandom() {
  if (!state.data) return;
  state.data.theme = "random";
  state.data.preset = "random";
  state.data.transition = "random";
  state.data.logo_motion = "random";
  state.data.seed = (Number(state.data.seed) || 0) + 1;

  const slide = activeSlide();
  if (slide) {
    delete slide.preset;
    delete slide.transition;
    delete slide.logo_motion;
    slide.seed = (Number(slide.seed) || 0) + 1;
  }
  els.themeSelect.value = "random";
  setDirty(true);
  renderInspector();
  reloadStage(true);
  setStatus(`ترکیب تصادفی جدید با بذر ${fa(state.data.seed)} اعمال شد`);
}

/* ---------------------------------------------------------------- API calls */
let openProjectAbortCtrl = null;

async function fetchWithRetry(url, opts = {}, retries = 2) {
  let lastErr;
  for (let attempt = 0; attempt <= retries; attempt++) {
    try {
      return await fetch(url, { credentials: "same-origin", ...opts });
    } catch (err) {
      if (err && err.name === "AbortError") throw err;
      lastErr = err;
      if (attempt < retries) {
        const delayMs = 250 * (attempt + 1);
        await new Promise((r) => setTimeout(r, delayMs));
      }
    }
  }
  throw lastErr;
}

async function loadProjectsList(selectName = null) {
  let json;
  try {
    const resp = await fetchWithRetry("/api/projects");
    if (!resp.ok) {
      setStatus("خطا در دریافت فهرست پروژه‌ها");
      return;
    }
    json = await resp.json();
  } catch (err) {
    if (err && err.name === "AbortError") return;
    setStatus("خطا در ارتباط با سرور هنگام دریافت پروژه‌ها");
    return;
  }
  state.projects = json.projects || [];
  els.projectSelect.innerHTML = "";

  if (!state.projects.length) {
    const o = document.createElement("option");
    o.value = "";
    o.textContent = "پروژه‌ای نیست";
    els.projectSelect.appendChild(o);
    state.projectName = null;
    state.data = null;
    renderInspector();
    return;
  }

  state.projects.forEach((p) => {
    const o = document.createElement("option");
    o.value = p.name;
    o.textContent = p.title && p.title !== p.name ? `${p.title} (${p.name})` : p.name;
    els.projectSelect.appendChild(o);
  });

  const target = selectName && state.projects.some((p) => p.name === selectName)
    ? selectName
    : state.projects[0].name;
  els.projectSelect.value = target;
  await openProject(target);
}

async function openProject(name) {
  if (!name) return;
  if (openProjectAbortCtrl) {
    try {
      openProjectAbortCtrl.abort();
    } catch {
      // ignore
    }
  }
  const ctrl = new AbortController();
  openProjectAbortCtrl = ctrl;

  stopClock();
  setStatus(`در حال بارگذاری ${name}...`);

  let resp;
  let json;
  try {
    resp = await fetchWithRetry(`/api/projects/${encodeURIComponent(name)}`, {
      signal: ctrl.signal,
    });
    if (ctrl.signal.aborted) return;
    if (!resp.ok) {
      setStatus("خطا در خواندن پروژه");
      return;
    }
    json = await resp.json();
  } catch (err) {
    if ((err && err.name === "AbortError") || ctrl.signal.aborted) return;
    setStatus("خطا در ارتباط با سرور هنگام باز کردن پروژه — لطفاً دوباره تلاش کنید");
    return;
  } finally {
    if (openProjectAbortCtrl === ctrl) openProjectAbortCtrl = null;
  }

  if (state.dirty && state.projectName && state.projectName !== name) await autosave.flush(); // switching: keep the other draft
  state.projectName = name;
  state.base = json.base || hashText(json.yaml || "");
  autosave.start(name, state.base);
  { const hide = document.getElementById("draftRecovery"); if (hide) hide.hidden = true; }
  state.data = json.data || { title: name, theme: "khordegir-dark", slides: [] };
  if (!Array.isArray(state.data.slides)) state.data.slides = [];
  state.images = json.images || [];
  state.activeIndex = 0;
  state.currentTime = 0;
  state.undoStack = [];
  state.redoStack = [];
  state.lastSnapshot = JSON.stringify({ data: state.data, activeIndex: 0 });
  updateUndoButtons();

  els.themeSelect.value = state.data.theme || "khordegir-dark";
  syncPresenterSelect();
  els.linkObs.href = `/obs/?project=${encodeURIComponent(name)}`;
  state.recManifest = null;
  setDirty(false, false);
  renderSlidesList();
  renderInspector();
  reloadStage(true);
  setStatus(`پروژه «${state.data.title || name}» آماده است`);
  autosave.find(state.data, state.base).then((d) => { if (d && state.projectName === name) recoveryBanner(d); }).catch(() => {});
  fetch(`/api/projects/${encodeURIComponent(name)}/recordings`, { credentials: "same-origin" })
    .then((r) => (r.ok ? r.json() : null))
    .then((mj) => {
      if (mj && mj.ok && state.projectName === name) {
        state.recManifest = mj.manifest;
        renderSlidesList();
        if (state.activeTab === "living") renderInspector();
      }
    })
    .catch(() => {});
}

async function saveProject() {
  if (!state.projectName || !state.data) return;
  setStatus("در حال ذخیره...");
  // Keep video.yaml clean by stripping transient runtime-only cached tracks before PUT
  const cleanPayload = JSON.parse(JSON.stringify(state.data));
  (cleanPayload.slides || []).forEach((sl) => {
    if (sl && typeof sl === "object") {
      delete sl.visemeTrack;
      delete sl.prosodyTrack;
      if (sl.mascot && typeof sl.mascot === "object") {
        delete sl.mascot.visemeTrack;
        delete sl.mascot.prosodyTrack;
      }
    }
  });
  try {
    const resp = await fetchWithRetry(`/api/projects/${encodeURIComponent(state.projectName)}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json; charset=utf-8" },
      body: JSON.stringify(cleanPayload),
    }, 1);
    const json = await resp.json().catch(() => ({}));
    if (!resp.ok) {
      setStatus("خطا در ذخیره: " + (json.error || resp.status));
      return;
    }
    setDirty(false, false);
    if (json.base) state.base = json.base;
    autosave.start(state.projectName, state.base);
    await autosave.clear(); // saved: no unsaved draft any more (the server cleared its copy too)
    setStatus("در video.yaml ذخیره شد ✓");
  } catch (err) {
    setStatus("خطا در ارتباط با سرور هنگام ذخیره: " + (err?.message || "network error"));
  }
}

async function createNewProject() {
  const raw = els.newProjectName.value.trim();
  els.newProjectErr.classList.add("hidden");
  if (!raw) {
    els.newProjectErr.textContent = "لطفاً یک نام معتبر وارد کنید.";
    els.newProjectErr.classList.remove("hidden");
    return;
  }
  const resp = await fetch("/api/projects", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name: raw }),
  });
  const json = await resp.json();
  if (!resp.ok) {
    els.newProjectErr.textContent = json.error || "خطا در ساخت پروژه";
    els.newProjectErr.classList.remove("hidden");
    return;
  }
  els.newProjectModal.classList.add("hidden");
  els.newProjectName.value = "";
  await loadProjectsList(json.name);
}

/* ---------------------------------------------------------------- event wiring */
els.projectSelect.addEventListener("change", () => {
  openProject(els.projectSelect.value).catch(() => {});
});
els.themeSelect.addEventListener("change", () => {
  if (!state.data) return;
  state.data.theme = els.themeSelect.value;
  setDirty(true);
  reloadStage(true);
});

/* Presenter visibility ("hide me"): one project-wide switch saved as `presenter:` in video.yaml.
   hidden = no camera box / PiP / split-screen on any slide (SCAM and CAM render full-frame). */
function currentPresenter() {
  const PRESENTER_HIDDEN_WORDS = ["hidden", "hide", "hide-me", "hide_me", "off", "none", "no", "false", "0", "voice", "voice-only", "audio", "audio-only", "مخفی", "پنهان"];
  const v = state.data ? state.data.presenter : undefined;
  if (v === false) return "hidden";
  return PRESENTER_HIDDEN_WORDS.includes(String(v ?? "").trim().toLowerCase()) ? "hidden" : "visible";
}
function isPresenterHidden() { return currentPresenter() === "hidden"; }
function syncPresenterSelect() {
  if (!els.presenterSelect) return;
  els.presenterSelect.value = currentPresenter();
  document.body.classList.toggle("presenter-hidden", isPresenterHidden());
}
if (els.presenterSelect) {
  els.presenterSelect.addEventListener("change", () => {
    if (!state.data) return;
    if (els.presenterSelect.value === "hidden") state.data.presenter = "hidden";
    else delete state.data.presenter;
    syncPresenterSelect();
    setDirty(true);
    reloadStage(true);
  });
}

els.btnUndo.addEventListener("click", undo);
els.btnRedo.addEventListener("click", redo);
els.btnSendLive.addEventListener("click", sendActiveSlideToLiveObs);

const studioGuideModal = createStudioGuideModal({
  getLang: () => state.lang,
  getProjectName: () => state.projectName || "default",
});
window.__khordegirEditorGuide = studioGuideModal;
if (els.btnOpenGuide) {
  els.btnOpenGuide.addEventListener("click", () => studioGuideModal.open("quickstart"));
}

const recordingStudioModal = createRecordingStudioModal({
  getProjectName: () => state.projectName || "",
  getSlides: () => (state.data && state.data.slides) || [],
  getActiveSlideIndex: () => state.activeIndex,
  getActiveStepIndex: () => state.activeIndex,
  onSelectSlide: (idx) => {
    const slides = (state.data && state.data.slides) || [];
    if (idx < 0 || idx >= slides.length) return;
    state.activeIndex = idx;
    state.currentTime = 0;
    renderSlidesList();
    renderInspector();
    reloadStage(true);
  },
  onManifestUpdated: (manifest) => {
    state.recManifest = manifest;
    renderSlidesList();
    if (state.activeTab === "living") renderInspector();
  },
  onUpdateSlideScript: (slideIdx, nextSay) => {
    const slides = (state.data && state.data.slides) || [];
    if (slides[slideIdx]) {
      slides[slideIdx].say = nextSay;
      setDirty(true);
      renderSlidesList();
      renderInspector();
      reloadStage(false);
    }
  },
});
window.__khordegirRecordingStudio = recordingStudioModal;
if (els.btnOpenRecordingStudio) {
  els.btnOpenRecordingStudio.addEventListener("click", () => {
    recordingStudioModal.open(state.activeIndex, { prompterMode: false });
  });
}
if (els.btnOpenPrompterStudio) {
  els.btnOpenPrompterStudio.addEventListener("click", () => {
    recordingStudioModal.open(state.activeIndex, { prompterMode: true });
  });
}
if (els.btnToggleFloatingCam) {
  els.btnToggleFloatingCam.addEventListener("click", () => {
    const slide = activeSlide();
    if (!slide) return;
    const curCam = slide.camera;
    const isFloating = curCam === "cinema-floating-cam"
      || (curCam && typeof curCam === "object" && (curCam.preset === "cinema-floating-cam" || curCam.continuous));
    if (isFloating) {
      delete slide.camera;
      setStatus("🎥 حالت دوربین فیلم‌برداری زنده برای این اسلاید غیرفعال شد");
    } else {
      slide.camera = {
        preset: "cinema-floating-cam",
        continuous: true,
        wholeStage: true,
        zoomInOutAmp: 0.032,
        zoomSpeed: 0.38,
        wanderAmp: 11,
        wanderSpeed: 0.32,
        rotAmp: 0.38,
        parallax: 16,
      };
      state.livingLoop = true;
      if (els.chkLivingLoop) els.chkLivingLoop.checked = true;
      setStatus("🎥 حالت فیلم‌برداری زنده از کل صفحه اسلاید (زوم تنفسی + لرزش نرم تصادفی) فعال شد ✓");
    }
    setDirty(true);
    renderInspector();
    reloadStage(true);
  });
}

if (els.projBrandKitSelect) {
  els.projBrandKitSelect.addEventListener("change", () => {
    const MT = window.StageMotionTokens || {};
    const kit = (MT.BRAND_KITS || FX_CAT.brandKits || {})[els.projBrandKitSelect.value];
    if (!kit) return;
    els.projThemeSelect.value = kit.theme;
    els.projTransitionSelect.value = kit.transition;
    els.projLogoMotionSelect.value = kit.logoMotion;
    els.projLogoPosSelect.value = kit.logoPosition;
    els.projLogoTextInput.value = kit.logoText || "";
    els.projLivingBgSelect.value = kit.livingBg || "studio-mix";
  });
}

setEditorLiveVoiceSink((frame, dt) => {
  updateVoiceToneMeter(frame);
  if (els.stageFrame && els.stageFrame.contentWindow) {
    els.stageFrame.contentWindow.postMessage({ cmd: "liveVoice", sample: frame, dt }, "*");
  }
});

els.btnProjectStyle.addEventListener("click", openStyleModal);
els.btnCloseStyleModal.addEventListener("click", () => els.styleModal.classList.add("hidden"));
els.btnApplyStyleModal.addEventListener("click", applyStyleModal);
els.btnStyleModalReroll.addEventListener("click", rerollAllRandom);
els.btnRandomAll.addEventListener("click", rerollAllRandom);

els.btnOpenGallery.addEventListener("click", () => {
  renderGalleryModal();
  els.galleryModal.classList.remove("hidden");
});
els.btnCloseGallery.addEventListener("click", () => els.galleryModal.classList.add("hidden"));
els.gallerySearch.addEventListener("input", renderGalleryModal);

function renderImporterIntelligenceReport() {
  if (!state.data || !els.importerIntelBox) return;
  const slides = Array.isArray(state.data.slides) ? state.data.slides : [];
  const report = analyzeProjectIntelligence(slides, state.recManifest);
  const yt = buildYouTubeChaptersAndMetadata({
    slides,
    manifest: state.recManifest,
    title: state.data.title || state.projectName || "ویدیوی خرده‌گیر",
  });

  els.importerIntelBox.classList.remove("hidden");
  if (els.importerIntelMetrics) {
    els.importerIntelMetrics.innerHTML = "";
    const pills = [
      { label: `🎯 امتیاز کل نگهداشت: ${fa(report.overallScore)}/۱۰۰`, tone: report.overallScore >= 82 ? "#6ee7b7" : "#fcd34d" },
      { label: `🎨 تنوع بصری: ${fa(report.varietyScore)}٪ (${fa(report.uniqueTemplates)} قالب)`, tone: "#93c5fd" },
      { label: `⚡ قدرت قلاب شروع: ${fa(report.hookScore)}٪`, tone: "#fde68a" },
      { label: `🎙️ سرعت خوانش: ${fa(report.avgWpm)} کلمه/دقیقه`, tone: "#cbd5e1" },
      { label: `⏱️ زمان کل تخمینی: ${formatClockTime(report.totalEstimatedSec)}`, tone: "#cbd5e1" },
    ];
    pills.forEach((p) => {
      const sp = document.createElement("span");
      sp.style.cssText = `background:rgba(255,255,255,0.06);border:1px solid rgba(255,255,255,0.14);border-radius:999px;padding:3px 10px;font-weight:700;color:${p.tone};`;
      sp.textContent = p.label;
      els.importerIntelMetrics.appendChild(sp);
    });
  }

  if (els.importerIntelSuggestions) {
    els.importerIntelSuggestions.innerHTML = "";
    if (!report.suggestions.length) {
      const okEl = document.createElement("div");
      okEl.style.color = "#6ee7b7";
      okEl.textContent = "✅ ریتم اسلایدها، تنوع قالب‌ها، هایلایت کلمات کلیدی و چیدمان دوربین در وضعیت ایده‌آل قرار دارند.";
      els.importerIntelSuggestions.appendChild(okEl);
    } else {
      report.suggestions.forEach((s) => {
        const row = document.createElement("div");
        const titleStrong = document.createElement("strong");
        titleStrong.style.color = "#fcd34d";
        titleStrong.textContent = `• ${s.title}: `;
        const detailSpan = document.createElement("span");
        detailSpan.textContent = s.detail;
        row.append(titleStrong, detailSpan);
        els.importerIntelSuggestions.appendChild(row);
      });
    }
  }

  if (els.importerChaptersOutput) {
    els.importerChaptersOutput.value = yt.chaptersText;
  }
}

els.btnOpenImporter.addEventListener("click", () => {
  els.importerModal.classList.remove("hidden");
  renderImporterIntelligenceReport();
});
els.btnCloseImporter.addEventListener("click", () => els.importerModal.classList.add("hidden"));

els.btnAnalyzeDeckIntel?.addEventListener("click", () => {
  renderImporterIntelligenceReport();
  setStatus("گزارش هوشمندی پروژه و فصل‌بندی یوتیوب بروزرسانی شد ✓");
});

els.btnCopyImporterChapters?.addEventListener("click", async () => {
  const txt = els.importerChaptersOutput?.value || "";
  if (!txt) return;
  try {
    await navigator.clipboard.writeText(txt);
    setStatus("فصل‌بندی یوتیوب و تگ‌های سئو کپی شد ✓");
  } catch {
    els.importerChaptersOutput?.select();
    setStatus("فصل‌بندی آمادهٔ کپی است ✓");
  }
});

const runSmartAutoDirector = (replace = true) => {
  if (!state.data) return;
  const raw = (els.importerText?.value || "").trim();
  if (!raw) {
    setStatus("لطفاً ابتدا متن خام یا مقاله خود را در کادر وارد کنید");
    return;
  }
  const directed = smartAutoDirectScript(raw);
  if (!directed.slides.length) {
    setStatus("متنی برای کارگردانی هوشمند پیدا نشد");
    return;
  }
  if (replace) {
    state.data.slides = directed.slides;
    state.activeIndex = 0;
  } else {
    state.data.slides.push(...directed.slides);
    state.activeIndex = state.data.slides.length - directed.slides.length;
  }
  setDirty(true);
  renderSlidesList();
  renderInspector();
  reloadStage(true);
  renderImporterIntelligenceReport();
  els.importerModal.classList.add("hidden");
  setStatus(
    `🧠 کارگردان هوشمند ${fa(directed.slides.length)} اسلاید در ${fa(directed.summary.templatesUsed.length)} قالب متنوع به همراه هایلایت و چیدمان دوربین ساخت ✓`,
  );
};

els.btnSmartAutoDirectReplace?.addEventListener("click", () => runSmartAutoDirector(true));
els.btnSmartAutoDirectAppend?.addEventListener("click", () => runSmartAutoDirector(false));

els.btnAutoOptimizeDeck?.addEventListener("click", () => {
  if (!state.data || !Array.isArray(state.data.slides) || !state.data.slides.length) {
    setStatus("اسلایدی در پروژه برای بهینه‌سازی وجود ندارد");
    return;
  }
  const res = autoOptimizeProjectDeck(state.data.slides);
  state.data.slides = res.slides;
  setDirty(true);
  renderSlidesList();
  renderInspector();
  reloadStage(true);
  renderImporterIntelligenceReport();
  setStatus(`⚡ بهینه‌سازی هوشمند روی اسلایدها اعمال شد (${fa(res.changesCount)} بهبود در هایلایت، زمان‌بندی و چیدمان SCAM) ✓`);
});

els.btnStarterPodcastDeck.addEventListener("click", () => {
  if (!state.data) return;
  state.data.slides = buildStarterPodcastSlides();
  state.activeIndex = 0;
  els.importerModal.classList.add("hidden");
  setDirty(true);
  renderSlidesList();
  renderInspector();
  reloadStage(true);
  setStatus("بستهٔ آمادهٔ پادکست یوتیوب ساخته شد ✓");
});

const applyImportedSlides = (replace) => {
  if (!state.data || typeof window.importScript !== "function") return;
  const raw = (els.importerText.value || "").trim();
  let imported = window.importScript(raw);
  // If user pasted untagged text and clicked classic import, fall back to Smart Auto-Director when only 1 plain slide was produced from a multi-paragraph text
  if (imported.length <= 1 && raw.split(/\n\s*\n+/).filter(Boolean).length >= 2 && !/\[[^\]]+\]/.test(raw)) {
    imported = smartAutoDirectScript(raw).slides;
  }
  if (!imported.length) {
    setStatus("متنی برای تبدیل به اسلاید پیدا نشد");
    return;
  }
  if (replace) {
    state.data.slides = imported;
    state.activeIndex = 0;
  } else {
    state.data.slides.push(...imported);
    state.activeIndex = state.data.slides.length - imported.length;
  }
  els.importerModal.classList.add("hidden");
  setDirty(true);
  renderSlidesList();
  renderInspector();
  reloadStage(true);
  setStatus(`${fa(imported.length)} اسلاید از متن ساخته شد ✓`);
};
els.btnAppendImported.addEventListener("click", () => applyImportedSlides(false));
els.btnReplaceImported.addEventListener("click", () => applyImportedSlides(true));

document.querySelectorAll(".insp-tab").forEach((tabBtn) => {
  tabBtn.addEventListener("click", () => {
    state.activeTab = tabBtn.dataset.tab;
    renderInspector();
  });
});

els.projLogoUpload.addEventListener("change", async () => {
  const file = els.projLogoUpload.files && els.projLogoUpload.files[0];
  if (!file || !state.projectName) return;
  try {
    const resp = await fetch(`/api/projects/${encodeURIComponent(state.projectName)}/images?filename=${encodeURIComponent(file.name)}`, {
      method: "POST",
      body: file,
    });
    const res = await resp.json();
    if (!resp.ok) throw new Error(res.error || "خطا در آپلود");
    if (!state.images.includes(res.filename)) state.images.push(res.filename);
    if (state.data) state.data.logo = res.filename;
    refreshLogoImageOptions();
    els.projLogoImageSelect.value = res.filename;
    setDirty(true);
    setStatus("تصویر لوگو آپلود شد");
  } catch (err) {
    setStatus("خطا در آپلود لوگو: " + err.message);
  }
});

els.btnSave.addEventListener("click", saveProject);
window.addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") {
    e.preventDefault();
    if (!els.btnSave.disabled) saveProject();
  } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z") {
    const tag = (e.target && e.target.tagName) || "";
    if (tag === "INPUT" || tag === "TEXTAREA") return;
    e.preventDefault();
    if (e.shiftKey) redo();
    else undo();
  } else if (e.key === "Escape") {
    stopPickTarget();
  }
});

els.btnAddSlide.addEventListener("click", () => {
  insertTemplateSlide(els.addTemplateSelect.value || "title_card");
});

document.querySelectorAll(".seg-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    const slide = activeSlide();
    if (!slide) return;
    slide.layout = btn.dataset.layout;
    setDirty(true);
    renderSlidesList();
    renderInspector();
    reloadStage(true);
  });
});

document.querySelectorAll(".fmt-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    const fmt = btn.dataset.format || "16:9";
    state.format = fmt;
    const slide = activeSlide();
    if (slide) {
      slide.format = fmt;
      setDirty(true);
      renderInspector();
    }
    reloadStage(true);
  });
});

function applyLanguage(lang) {
  const dictMap = (window.StageMotionTokens && window.StageMotionTokens.EDITOR_I18N) || {};
  const next = lang === "en" ? "en" : "fa";
  const dict = dictMap[next];
  state.lang = next;
  try {
    localStorage.setItem("khordegir_ui_lang", next);
  } catch (_) {}
  document.documentElement.lang = next;
  document.documentElement.dir = next === "en" ? "ltr" : "rtl";
  if (dict) {
    document.querySelectorAll("[data-i18n]").forEach((node) => {
      const k = node.getAttribute("data-i18n");
      if (k && dict[k] != null) node.textContent = dict[k];
    });
  }
  if (els.btnLangToggle) {
    els.btnLangToggle.setAttribute("aria-pressed", String(next === "en"));
  }
}

if (els.btnLangToggle) {
  els.btnLangToggle.addEventListener("click", () => {
    applyLanguage(state.lang === "fa" ? "en" : "fa");
    setStatus(state.lang === "en" ? "Switched UI to English (LTR) ✓" : "زبان رابط به فارسی (RTL) تغییر کرد ✓");
  });
}

if (els.btnFpsToggle) {
  els.btnFpsToggle.addEventListener("click", () => {
    state.fps = state.fps === 60 ? 30 : 60;
    els.btnFpsToggle.textContent = `${state.fps}fps`;
    els.btnFpsToggle.classList.toggle("btn-amber", state.fps === 60);
    els.btnFpsToggle.classList.toggle("btn-ghost", state.fps !== 60);
    els.btnFpsToggle.setAttribute("aria-pressed", String(state.fps === 60));
    if (els.stageFrame.contentWindow) {
      els.stageFrame.contentWindow.postMessage({ cmd: "setFps", fps: state.fps }, "*");
    }
    setStatus(state.lang === "en" ? `Preview rate set to ${state.fps} fps ✓` : `نرخ فریم پیش‌نمایش روی ${fa(state.fps)} fps تنظیم شد ✓`);
  });
}

if (els.chkPuppetDebug) {
  els.chkPuppetDebug.addEventListener("change", () => {
    state.puppetDebug = Boolean(els.chkPuppetDebug.checked);
    if (els.stageFrame.contentWindow) {
      els.stageFrame.contentWindow.postMessage({
        cmd: "puppetDebug",
        enabled: state.puppetDebug,
        showPivots: true,
        showGraphs: true,
      }, "*");
    }
  });
}

els.chkCamGuide.addEventListener("change", () => reloadStage(false, state.currentTime));
els.chkLivingLoop.addEventListener("change", () => {
  state.livingLoop = els.chkLivingLoop.checked;
  if (state.playing && els.stageFrame.contentWindow) {
    els.stageFrame.contentWindow.postMessage({ cmd: "play", from: state.currentTime, liveLoop: state.livingLoop }, "*");
  }
});

els.btnSfxMute.addEventListener("click", () => {
  state.sfxMuted = !state.sfxMuted;
  els.btnSfxMute.textContent = state.sfxMuted ? "🔇 بی‌صدا" : "🔊 صدا";
  if (window.StageSFX) window.StageSFX.setMuted(state.sfxMuted);
  if (els.stageFrame.contentWindow) {
    els.stageFrame.contentWindow.postMessage({ cmd: "sfxConfig", muted: state.sfxMuted, volume: state.sfxVolume }, "*");
  }
});

els.btnReroll.addEventListener("click", () => {
  const slide = activeSlide();
  if (!slide) return;
  slide.seed = (Number(slide.seed) || 0) + 1;
  setDirty(true);
  renderInspector();
  reloadStage(true);
});

els.btnPlayPause.addEventListener("click", () => {
  if (state.playing) {
    stopClock();
  } else {
    if (state.currentTime >= state.duration - 0.05) {
      state.currentTime = 0;
    }
    startClock(state.currentTime, true);
  }
});

els.btnReplay.addEventListener("click", () => {
  state.currentTime = 0;
  postSeek(0);
  startClock(0, true);
});

els.timeScrubber.addEventListener("input", () => {
  stopClock();
  state.currentTime = parseFloat(els.timeScrubber.value) || 0;
  updateTimeUI();
  postSeek(state.currentTime);
});

els.btnNewProject.addEventListener("click", () => {
  els.newProjectErr.classList.add("hidden");
  els.newProjectModal.classList.remove("hidden");
  els.newProjectName.focus();
});
els.btnCloseNewModal.addEventListener("click", () => els.newProjectModal.classList.add("hidden"));
els.btnCreateProject.addEventListener("click", createNewProject);
els.newProjectName.addEventListener("keydown", (e) => {
  if (e.key === "Enter") createNewProject();
});

/* ---------------------------------------------------------------- Project Import / Export & Base Template */
const importState = {
  filename: "",
  assets: [],
};

function readFileAsBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const res = String(reader.result || "");
      const idx = res.indexOf(",");
      resolve(idx >= 0 ? res.slice(idx + 1) : res);
    };
    reader.onerror = () => reject(reader.error || new Error("Failed to read file"));
    reader.readAsDataURL(file);
  });
}

function showImportError(msg) {
  if (!els.importProjectErr) return;
  if (!msg) {
    els.importProjectErr.classList.add("hidden");
    els.importProjectErr.textContent = "";
    return;
  }
  els.importProjectErr.textContent = msg;
  els.importProjectErr.classList.remove("hidden");
}

function renderImportValidationReport(json) {
  if (!els.importValidationReport) return;
  const r = json && json.report;
  if (!r) {
    els.importValidationReport.classList.add("hidden");
    els.importValidationReport.innerHTML = "";
    return;
  }
  const hasUnknown = Array.isArray(r.unknownTemplates) && r.unknownTemplates.length > 0;
  const warnings = Array.isArray(r.warnings) ? r.warnings : [];
  const existsNote = json.exists
    ? `<span style="color:#fbbf24;font-weight:700;">⚠️ پروژه‌ای با نام «${escapeHtml(json.name)}» از قبل وجود دارد (نام دیگری انتخاب کنید یا گزینه بازنویسی را بزنید).</span>`
    : `<span style="color:#6ee7b7;font-weight:700;">✓ آماده ساخت پروژه با نام «${escapeHtml(json.name)}»</span>`;
  const sayInfo = r.sayCoverage
    ? `${r.sayCoverage.withSay}/${r.sayCoverage.total} اسلاید دارای متن تله‌پرامپتر (${r.sayCoverage.percent}% · ~${r.sayCoverage.estimatedMinutes} دقیقه)`
    : "—";
  els.importValidationReport.innerHTML = `
    <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between;">
      <strong>📊 نتیجه اعتبارسنجی پروژه (${escapeHtml(String(r.format || "yaml").toUpperCase())})</strong>
      ${existsNote}
    </div>
    <div style="display:flex;flex-wrap:wrap;gap:10px;color:#e2e8f0;">
      <span>عنوان: <strong>${escapeHtml(r.title || json.name)}</strong></span>
      <span>تم: <code>${escapeHtml(r.theme || "khordegir-dark")}</code></span>
      <span>تعداد اسلاید: <strong>${r.slidesCount}</strong> (${r.actsCount || 1} پرده)</span>
      <span>تله‌پرامپتر: <strong>${escapeHtml(sayInfo)}</strong></span>
      <span>تصاویر همراه: <strong>${r.assetsCount || 0}</strong></span>
    </div>
    <div style="color:#94a3b8;font-size:11.5px;">قالب‌های استفاده‌شده: ${(r.templatesUsed || []).map((t) => `<code>${escapeHtml(t)}</code>`).join(" · ")}</div>
    ${hasUnknown ? `<div style="color:#fca5a5;">قالب‌های ناشناخته: ${r.unknownTemplates.map((t) => `<code>${escapeHtml(t)}</code>`).join(", ")}</div>` : ""}
    ${warnings.length ? `<div style="color:#fcd34d;">هشدارها: ${warnings.map((w) => escapeHtml(w)).join(" | ")}</div>` : ""}
  `;
  els.importValidationReport.classList.remove("hidden");
}

function escapeHtml(s) {
  return String(s ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

async function runProjectImportRequest(dryRun = true) {
  showImportError("");
  const content = (els.importProjectText && els.importProjectText.value) || "";
  if (!content.trim()) {
    showImportError("ابتدا فایل پروژه (video.yaml / .khordegir.json / .md) را انتخاب یا در کادر وارد کنید.");
    return null;
  }
  const body = {
    name: (els.importProjectName && els.importProjectName.value.trim()) || "",
    filename: importState.filename || "",
    content,
    assets: importState.assets,
    overwrite: Boolean(els.importProjectOverwrite && els.importProjectOverwrite.checked),
    dryRun,
  };
  try {
    const resp = await fetch("/api/projects/import", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const json = await resp.json();
    if (!resp.ok) {
      if (json.report) renderImportValidationReport(json);
      showImportError(json.error || "خطا در ایمپورت پروژه");
      return null;
    }
    if (json.name && els.importProjectName && !els.importProjectName.value.trim()) {
      els.importProjectName.value = json.name;
    }
    renderImportValidationReport(json);
    if (!dryRun) {
      els.importProjectModal.classList.add("hidden");
      await loadProjectsList(json.name);
      setStatus(`پروژه «${json.name}» با ${fa(json.report?.slidesCount || 0)} اسلاید ایمپورت و باز شد ✓`);
    }
    return json;
  } catch (err) {
    showImportError(`خطای ارتباط با سرور: ${err.message}`);
    return null;
  }
}

async function handleImportedFilesList(fileList) {
  const files = Array.from(fileList || []);
  if (!files.length) return;
  showImportError("");
  importState.assets = [];

  const imgRe = /\.(png|jpe?g|webp|gif|svg|avif)$/i;
  const projectFile =
    files.find((f) => /(^|\/)(video\.ya?ml|project\.ya?ml|project\.json)$/i.test(f.webkitRelativePath || f.name))
    || files.find((f) => /\.(khordegir\.json|ya?ml|json|md|markdown)$/i.test(f.name))
    || files[0];

  if (!projectFile) {
    showImportError("فایل معتبری در پوشه انتخاب‌شده پیدا نشد.");
    return;
  }

  importState.filename = projectFile.name;
  const text = await projectFile.text();
  if (els.importProjectText) els.importProjectText.value = text;

  const relPath = String(projectFile.webkitRelativePath || "");
  if (relPath.includes("/") && els.importProjectName && !els.importProjectName.value.trim()) {
    els.importProjectName.value = relPath.split("/")[0].replace(/[^a-zA-Z0-9_-]/g, "-");
  }

  const imageFiles = files.filter((f) => f !== projectFile && imgRe.test(f.name));
  for (const imgFile of imageFiles.slice(0, 60)) {
    const b64 = await readFileAsBase64(imgFile);
    importState.assets.push({ filename: imgFile.name, data: b64 });
  }

  if (els.importFileSummary) {
    els.importFileSummary.textContent = imageFiles.length > 0
      ? `بارگذاری شد: ${projectFile.name} + ${imageFiles.length} تصویر از پوشه`
      : `بارگذاری شد: ${projectFile.name}`;
  }
  await runProjectImportRequest(true);
}

if (els.btnImportProject && els.importProjectModal) {
  els.btnImportProject.addEventListener("click", () => {
    showImportError("");
    if (els.importValidationReport) els.importValidationReport.classList.add("hidden");
    els.importProjectModal.classList.remove("hidden");
  });
}
if (els.btnCloseImportProjectModal && els.importProjectModal) {
  els.btnCloseImportProjectModal.addEventListener("click", () => {
    els.importProjectModal.classList.add("hidden");
  });
}
if (els.btnLoadBaseEnIntoImport) {
  els.btnLoadBaseEnIntoImport.addEventListener("click", async () => {
    showImportError("");
    const lang = state.lang === "en" ? "en" : "en";
    try {
      const resp = await fetch(`/api/project-template/base?lang=${lang}`);
      const json = await resp.json();
      if (!resp.ok) throw new Error(json.error || "Failed to load base template");
      importState.filename = json.filename || "video.yaml";
      importState.assets = [];
      if (els.importProjectText) els.importProjectText.value = json.yaml;
      if (els.importFileSummary) els.importFileSummary.textContent = `قالب پایه استودیو بارگذاری شد (${importState.filename})`;
      await runProjectImportRequest(true);
    } catch (err) {
      showImportError(err.message);
    }
  });
}
if (els.btnExportCurrentBundle) {
  els.btnExportCurrentBundle.addEventListener("click", () => {
    if (!state.projectName) return;
    const url = `/api/projects/${encodeURIComponent(state.projectName)}/export-bundle?download=1`;
    const a = document.createElement("a");
    a.href = url;
    a.download = `${state.projectName}.khordegir.json`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setStatus(`بسته قابل‌حمل پروژه «${state.projectName}» دانلود شد ✓`);
  });
}
if (els.importProjectFile) {
  els.importProjectFile.addEventListener("change", (ev) => {
    handleImportedFilesList(ev.target.files);
    ev.target.value = "";
  });
}
if (els.importProjectFolder) {
  els.importProjectFolder.addEventListener("change", (ev) => {
    handleImportedFilesList(ev.target.files);
    ev.target.value = "";
  });
}
if (els.importDropZone) {
  els.importDropZone.addEventListener("dragover", (ev) => {
    ev.preventDefault();
    els.importDropZone.style.borderColor = "#f5b700";
    els.importDropZone.style.background = "rgba(245,183,0,0.08)";
  });
  els.importDropZone.addEventListener("dragleave", () => {
    els.importDropZone.style.borderColor = "rgba(245,183,0,0.45)";
    els.importDropZone.style.background = "#0b101d";
  });
  els.importDropZone.addEventListener("drop", (ev) => {
    ev.preventDefault();
    els.importDropZone.style.borderColor = "rgba(245,183,0,0.45)";
    els.importDropZone.style.background = "#0b101d";
    if (ev.dataTransfer && ev.dataTransfer.files && ev.dataTransfer.files.length) {
      handleImportedFilesList(ev.dataTransfer.files);
    }
  });
}
if (els.btnValidateProjectImport) {
  els.btnValidateProjectImport.addEventListener("click", () => runProjectImportRequest(true));
}
if (els.btnConfirmProjectImport) {
  els.btnConfirmProjectImport.addEventListener("click", () => runProjectImportRequest(false));
}

els.stageFrame.addEventListener("load", () => {
  if (activeSlide() && !state.stageLoadedOnce) reloadStage(true);
});

window.addEventListener("resize", resizeStage);
if (typeof ResizeObserver === "function") {
  new ResizeObserver(resizeStage).observe(els.stageViewport);
}

/* ---------------------------------------------------------------- AI Code Spec & Deck YAML Editor */
const AI_DECK_SPEC_HEADER = `# ==============================================================================
# 🎬 راهنمای جامع هوش مصنوعی برای تولید و ویرایش اسلایدهای خرده‌گیر استودیو
# KHORDEGIR STUDIO — AI VIDEO SLIDES DECK SPECIFICATION & PROMPT GUIDE
# ==============================================================================
# این فایل video.yaml مشخصات ساختاری، بصری، متحرک‌سازی و گویندگی کل ویدیوی شماست.
# می‌توانید این متن راهنما و اسلایدها را کپی کرده و به هوش مصنوعی (مثل Gemini یا ChatGPT)
# بدهید تا بر اساس موضوع شما، ۱۰ الی ۲۰ اسلاید کامل، جذاب و حرفه‌ای تولید کند.
#
# ------------------------------------------------------------------------------
# ۱. مشخصات سطح ریشه (Root Deck Configuration)
# ------------------------------------------------------------------------------
# title: "عنوان ویدیو" (رشته فارسی)
# theme: "editorial_gold" (یکی از ۱۸ تم حرفه‌ای زیر)
#   - editorial_gold  : مشکی طلایی ژورنالیستی و تحلیلی (پیشنهادی پادکست‌های عمیق)
#   - tech_cyan       : نئون سایبرپانکی و تکنولوژی (آبی فیروزه‌ای تیره)
#   - crimson_bold    : قرمز تیره پرانرژی و خبری
#   - slate_minimal   : خاکستری مینیمال مدرن و شیک
#   - emerald_growth  : سبز زمردی تحلیلی مالی و رشد
#   - purple_deep     : بنفش فضایی و خلاقانه
#   - amber_warm      : کهربایی گرم و مستند
#   - midnight_blue   : سرمه‌ای تاریک شرکتی
#   - sepia_history   : تنالیته قدیمی سپیا و تاریخی
#   - sunset_coral    : مرجانی غروب آفتاب مدرن
#   - arctic_frost    : نقره‌ای یخ‌زده تکنولوژی
#   - forest_vintage  : سبز خزه و نوستالژی
#   - obsidian_luxury : کربن تیره مات لوکس
#   - terracotta_earth: گل اخرایی و معماری
#   - cyberpunk_pink  : صورتی ماژنتا های‌تک
#   - cobalt_news     : آبی خبری پویا
#   - espresso_dark   : قهوه‌ای اسپرسو گرم
#   - neon_lime       : سبز فسفری پرانرژی یوتیوب
#
# resolution: "1920x1080" (افقی برای یوتیوب/پادکست) یا "1080x1920" (عمودی برای ریلز/تیک‌تاک/شورتس)
# aspect: "16:9" یا "9:16"
#
# ------------------------------------------------------------------------------
# ۲. دوربین مجازی هوشمند استودیو (Virtual Camera & Organic Motion)
# ------------------------------------------------------------------------------
# cam_shake: 0.25      # لرزش دست فیلمبردار (0.0 تا 1.0 - تصادفی نرم و ارگانیک)
# cam_zoom: 0.35       # زوم به داخل و بیرون آهسته و ملایم تصادفی (0.0 تا 1.0)
# cam_speed: 0.65      # سرعت تغییرات تصادفی دوربین (0.1 کند و پیوسته تا 2.0 تند)
#
# ------------------------------------------------------------------------------
# ۳. صحنه زنده و ذرات پس‌زمینه (Living Stage & Dynamic Atmosphere)
# ------------------------------------------------------------------------------
# living_background: "particles"  # ذرات معلق (particles | matrix | network | dots | grid | wave)
# living_intensity: "podcast"    # شدت حرکت (podcast | subtle | dynamic | off)
#
# ------------------------------------------------------------------------------
# ۴. ساختار هر اسلاید در فهرست slides (Slide Object Properties)
# ------------------------------------------------------------------------------
# - template: "نام قالب" (یکی از قالب‌های تخصصی زیر)
#   layout: "SLIDE"      # چیدمان: SLIDE (تمام‌صفحه اسلاید) | SCAM (اسلاید + وبکم گوینده) | CAM (تمام‌صفحه گوینده)
#   say: "متن کلامی گوینده برای تله‌پرامپتر بزرگ و ضبط صدا به فارسی روان"
#   title: "تیتر اصلی اسلاید"
#   subtitle: "زیرتیتر یا توضیح کوتاه"
#   badge: "برچسب کوچک بالای تیتر"
#   bullets:             # فهرست نکات کلیدی (آرایه رشته‌ها)
#     - "نکته اول تحلیلی"
#     - "نکته دوم تحلیلی"
#   takeaway: "جمع‌بندی نهایی اسلاید در یک کادر متمایز"
#   source: "منبع یا ارجاع مقاله"
#
#   # پارامترهای حرکتی و ترنزیشن (Motion Tokens)
#   motion:
#     curve: "smooth_apple"  # منحنی شتاب: smooth_apple | elastic_pop | editorial_snappy | drift_cinematic
#     speed: 1.0            # ضریب سرعت انیمیشن (0.5 آرام تا 2.0 تند)
#     stagger_direction: "start_to_end" # ترتیب ورود اجزا: start_to_end | end_to_start | center_out
#     outro: "fade_zoom_out" # نحوه خروج: fade_zoom_out | slide_up_fade | blur_dissolve
#   transition: "fade"      # ترنزیشن ورود اسلاید: fade | slide_left | slide_right | zoom_in | whip_pan
#
#   # تصاویر و رسانه‌ها:
#   img: "img/example.jpg"  # نام فایل در پوشه img پروژه
#   image_position: "bottom_right" # center | bottom_right | bottom_left | top_right | fullscreen
#   image_scale: 0.45       # مقیاس تصویر (0.15 تا 1.0)
#
# ------------------------------------------------------------------------------
# ۵. قالب‌های پرکاربرد استودیو (Top Slide Templates)
# ------------------------------------------------------------------------------
# - title_hero        : اسلاید افتتاحیه با تیتر بولد، زیرتیتر و آمار کلیدی
# - split_scam        : چیدمان ایده‌آل دو تکه برای پادکستر (کلام + اسلاید)
# - article_zoom      : نمایش مقاله علمی / سند روزنامه با زوم سینمایی
# - quote_editorial   : نقل‌قول ژورنالیستی بزرگ با نام و عکس گوینده
# - data_bars         : نمودار میله‌ای مقایسه‌ای آماری با درصدها
# - comparison_cards  : مقایسه دوبه‌دو (مزایا/معایب، قبل/بعد، A vs B)
# - matrix_quad       : ماتریس چهارخانه‌ای ماتریس swot یا سناریوها
# - timeline_flow     : خط زمانی رخدادهای تاریخی یا مراحل یک فرآیند
# - code_terminal     : ترمینال برنامه‌نویسی با سینتکس هایلایت
# - photo_gallery     : گالری چند تصویری مستند
# - stat_highlight    : نمایش ۳ الی ۴ شاخص کلیدی عددی بزرگ
# - steps_process     : فرآیند چندمرحله‌ای گام‌به‌گام
# ==============================================================================`;

const SAMPLE_DECK_YAML = `title: "قدرت تفکر انتقادی و تصمیم‌گیری در عصر هوش مصنوعی"
theme: "editorial_gold"
aspect: "16:9"
resolution: "1920x1080"
cam_shake: 0.25
cam_zoom: 0.35
cam_speed: 0.65
living_background: "particles"
living_intensity: "podcast"

slides:
  - template: "title_hero"
    layout: "SLIDE"
    badge: "اپیزود ویژه پادکست خرده‌گیر"
    title: "مغز انسان در برابر الگوریتم‌ها"
    subtitle: "چگونه در دنیای پر از نویز اطلاعاتی، تفکر عمیق و اصیل خود را حفظ کنیم؟"
    say: "سلام به همه شنوندگان عزیز خرده‌گیر. امروز می‌خواهیم درباره یکی از مهم‌ترین چالش‌های عصر مدرن صحبت کنیم: حفظ قدرت تفکر مستقل و خلاق در دنیایی که تمام تصمیمات ما تحت تاثیر هوش مصنوعی قرار گرفته است."
    takeaway: "تفکر انتقادی آخرین سنگر تمایز انسان از ماشین است."
    motion:
      curve: "editorial_snappy"
      speed: 1.0

  - template: "split_scam"
    layout: "SCAM"
    badge: "تحلیل رفتارشناختی"
    title: "توهم تسلط بر اطلاعات"
    subtitle: "چرا دسترسی به پاسخ‌های فوری، عمق یادگیری ما را کاهش می‌دهد؟"
    say: "وقتی هر پاسخی با یک جستجو یا یک پرامپت در کسری از ثانیه در دسترس ماست، مغز احساس کاذب تسلط می‌کند. ما فکر می‌کنیم موضوع را فهمیده‌ایم، در حالی که فقط پیوند به اطلاعات را پیدا کرده‌ایم."
    bullets:
      - "کاهش بار پردازش شناختی در حافظه کاری"
      - "ضعیف شدن تفکر تداعی‌گر و اتصالات بین‌رشته‌ای"
      - "وابستگی بیش از حد به چارچوب‌های از پیش ساخته‌شده"
    takeaway: "دانستن با دسترسی داشتن تفاوت بنیادی دارد."
    motion:
      curve: "smooth_apple"
      speed: 1.0

  - template: "quote_editorial"
    layout: "SLIDE"
    quote: "خطر واقعی این نیست که کامپیوترها مانند انسان‌ها فکر کنند؛ خطر این است که انسان‌ها مانند کامپیوترها فکر کنند."
    author: "سیدنی هریس · روزنامه‌نگار و فیلسوف معاصر"
    say: "این جمله سیدنی هریس شاید امروز بیش از هر زمان دیگری در تاریخ معنا پیدا کرده باشد. اگر ما قدرت شهود، شکاکیت سازنده و همدلی را کنار بگذاریم، خودمان را به مجریان بی‌روح کد تبدیل کرده‌ایم."
    motion:
      curve: "drift_cinematic"
      speed: 0.85

  - template: "data_bars"
    layout: "SLIDE"
    badge: "آمار پژوهش دانشگاه کمبریج ۲۰۲۵"
    title: "تغییر نرخ تمرکز عمیق پس از ورود ابزارهای مولد"
    subtitle: "میانگین زمان پیوسته کار عمیق (Deep Work) بر حسب دقیقه"
    say: "نگاهی بیندازیم به این آمار خیره‌کننده. در سال‌های اخیر میانگین زمان فوکوس عمیق از ۴۵ دقیقه به کمتر از ۱۸ دقیقه کاهش پیدا کرده است. این زنگ خطری جدی برای کارهای خلاقانه است."
    bars:
      - label: "سال ۲۰۱۹ (پیش از ابزارهای مولد)"
        value: 45
        color: "#10b981"
      - label: "سال ۲۰۲۲ (موج اول چت‌بات‌ها)"
        value: 29
        color: "#f5b700"
      - label: "سال ۲۰۲۵ (اتوماسیون سراسری)"
        value: 17
        color: "#ef4444"
    takeaway: "تمرکز عمیق، نادرترین و گرانبهاترین مهارت قرن بیست و یکم است."

  - template: "timeline_flow"
    layout: "SLIDE"
    badge: "نقشه راه بقای شناختی"
    title: "چهار گام بازسازی تمرکز و خرد شخصی"
    subtitle: "از مصرف‌کننده منفعل به تولیدکننده خلاق"
    say: "برای مقابله با این بحران چه می‌توان کرد؟ چهار مرحله مشخص وجود دارد: اول، ایجاد اتاق‌های سکوت اطلاعاتی؛ دوم، یادداشت‌برداری فیزیکی با دست؛ سوم، زیر سوال بردن خروجی‌های هوش مصنوعی؛ و چهارم، خلق پروژه‌های بلندمدت اصیل."
    points:
      - title: "۱. فستینگ داده"
        desc: "حداقل دو ساعت در روز بدون هیچ نمایشگری"
      - title: "۲. دیالوگ انتقادی"
        desc: "فرضیات اولیه هوش مصنوعی را به چالش بکشید"
      - title: "۳. تولید پیوسته"
        desc: "نوشتن و استدلال به جای کپی کردن خلاصه دیگران"
      - title: "۴. بازخورد انسانی"
        desc: "بحث و گفتگوی زنده با افراد متخصص"
    takeaway: "خرد در تقاطع تامل، تجربه زیسته و اراده شکل می‌گیرد."
`;

const mpState = {
  step: "prompt",
  groupMode: "batch",
  batchSize: 4,
  missingOnly: false,
  groups: [],
  photoItems: [],
  summary: null,
  markdownGuide: "",
  uploadTargetFilename: null,
  promptDebounce: null,
};

const mpEls = {
  tabPrompt: document.getElementById("mpTabBtnPrompt"),
  tabPaste: document.getElementById("mpTabBtnPaste"),
  tabPhotos: document.getElementById("mpTabBtnPhotos"),
  panePrompt: document.getElementById("mpPanePrompt"),
  panePaste: document.getElementById("mpPanePaste"),
  panePhotos: document.getElementById("mpPanePhotos"),
  deckModeSelect: document.getElementById("mpDeckModeSelect"),
  imageModeSelect: document.getElementById("mpImageModeSelect"),
  fontStyleSelect: document.getElementById("mpFontStyleSelect"),
  langSelect: document.getElementById("mpLangSelect"),
  styleSelect: document.getElementById("mpStyleSelect"),
  slideCountLabel: document.getElementById("mpSlideCountLabel"),
  slideCount: document.getElementById("mpSlideCount"),
  photosPerSlideWrap: document.getElementById("mpPhotosPerSlideWrap"),
  photosPerSlide: document.getElementById("mpPhotosPerSlide"),
  topicInput: document.getElementById("mpTopicInput"),
  masterPromptOutput: document.getElementById("mpMasterPromptOutput"),
  btnCopyTemplateCode: document.getElementById("btnCopyTemplateCode"),
  btnCopyMasterPrompt: document.getElementById("btnCopyMasterPrompt"),
  btnGoPasteStep: document.getElementById("btnGoPasteStep"),
  btnLoadCurrentYaml: document.getElementById("btnLoadCurrentYaml"),
  photosSummary: document.getElementById("mpPhotosSummary"),
  groupModeBatch: document.getElementById("mpGroupModeBatch"),
  groupModeSlide: document.getElementById("mpGroupModeSlide"),
  batchSizeSelect: document.getElementById("mpBatchSizeSelect"),
  missingOnlyChk: document.getElementById("mpMissingOnlyChk"),
  btnCopyAllPhotoGuide: document.getElementById("btnCopyAllPhotoGuide"),
  btnDownloadPhotoGuide: document.getElementById("btnDownloadPhotoGuide"),
  groupsList: document.getElementById("mpPhotoGroupsList"),
  slotUploadInput: document.getElementById("mpSlotUploadInput"),
};

function syncMpDeckModeUi() {
  const modeVal = mpEls.deckModeSelect ? mpEls.deckModeSelect.value : "viral_podcast";
  const isBeat = modeVal === "viral_podcast" || modeVal === "photo_beat";
  if (mpEls.photosPerSlideWrap) mpEls.photosPerSlideWrap.style.display = isBeat ? "none" : "";
  if (mpEls.slideCountLabel) {
    mpEls.slideCountLabel.textContent = isBeat ? "تعداد اسلایدهای ۵ ثانیه‌ای (تقریبی)" : "تعداد اسلایدها";
  }
}

function mpDoneStorageKey() {
  return `khordegir_mp_done_${state.projectName || "default"}`;
}

function loadMpDoneGroups() {
  try {
    const raw = localStorage.getItem(mpDoneStorageKey());
    return new Set(JSON.parse(raw || "[]"));
  } catch {
    return new Set();
  }
}

function saveMpDoneGroups(doneSet) {
  try {
    localStorage.setItem(mpDoneStorageKey(), JSON.stringify(Array.from(doneSet)));
  } catch {
    // ignore storage errors
  }
}

async function copyTextSafe(text, okMsg) {
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    document.execCommand("copy");
    ta.remove();
  }
  if (okMsg) {
    setStatus(okMsg);
    if (els.codeSpecStatus) els.codeSpecStatus.textContent = okMsg;
  }
}

function setMasterPromptStep(step) {
  mpState.step = step;
  const map = [
    ["prompt", mpEls.tabPrompt, mpEls.panePrompt],
    ["paste", mpEls.tabPaste, mpEls.panePaste],
    ["photos", mpEls.tabPhotos, mpEls.panePhotos],
  ];
  map.forEach(([key, tabBtn, pane]) => {
    const active = key === step;
    if (tabBtn) {
      tabBtn.classList.toggle("active", active);
      tabBtn.setAttribute("aria-selected", active ? "true" : "false");
    }
    if (pane) pane.classList.toggle("hidden", !active);
  });
  if (step === "prompt") {
    refreshMasterPromptText();
  } else if (step === "photos") {
    refreshGroupedPhotoPrompts();
  }
}

async function refreshMasterPromptText() {
  if (!mpEls.masterPromptOutput) return;
  syncMpDeckModeUi();
  const payload = {
    deckMode: mpEls.deckModeSelect ? mpEls.deckModeSelect.value : "viral_podcast",
    imageOutputMode: mpEls.imageModeSelect ? mpEls.imageModeSelect.value : "both",
    fontStyle: mpEls.fontStyleSelect ? mpEls.fontStyleSelect.value : "viral-sans",
    language: mpEls.langSelect ? mpEls.langSelect.value : "en",
    visualStyle: mpEls.styleSelect ? mpEls.styleSelect.value : "documentary",
    slideCount: mpEls.slideCount ? Number(mpEls.slideCount.value) : 40,
    photosPerSlide: mpEls.photosPerSlide ? Number(mpEls.photosPerSlide.value) : 4,
    beatSeconds: 5,
    topicOrScript: mpEls.topicInput ? mpEls.topicInput.value : "",
    hostName: (state.data && state.data.podcast && state.data.podcast.host) || "Dariush Khosrowan",
    showName: (state.data && state.data.podcast && state.data.podcast.show) || "Mazda Media Podcast",
  };
  try {
    const resp = await fetch("/api/ai-master-prompt/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const json = await resp.json();
    if (resp.ok && json.prompt) {
      mpEls.masterPromptOutput.value = json.prompt;
      mpState.latestTemplateCode = json.templateCode || "";
    }
  } catch (err) {
    mpEls.masterPromptOutput.value = "# Error generating master prompt: " + err.message;
  }
}

async function loadCurrentProjectYamlIntoPaste() {
  if (!state.projectName || !els.codeSpecTextarea) return;
  els.codeSpecTextarea.value = "# در حال دریافت کد پروژه...";
  try {
    const resp = await fetch(`/api/projects/${encodeURIComponent(state.projectName)}`);
    const json = await resp.json();
    els.codeSpecTextarea.value = json.yaml || "";
    updateCodeSpecLineCount();
    if (els.codeSpecStatus) els.codeSpecStatus.textContent = "کد فعلی پروژه بارگذاری شد";
  } catch (err) {
    if (els.codeSpecErr) {
      els.codeSpecErr.textContent = "خطا در دریافت کد: " + err.message;
      els.codeSpecErr.classList.remove("hidden");
    }
  }
}

async function refreshGroupedPhotoPrompts() {
  if (!state.projectName || !mpEls.groupsList) return;
  if (mpEls.photosSummary) mpEls.photosSummary.textContent = "در حال استخراج پرامپت‌ها و جستجوی تصاویر...";
  try {
    const url = `/api/projects/${encodeURIComponent(state.projectName)}/photo-prompts?mode=${encodeURIComponent(mpState.groupMode)}&batchSize=${encodeURIComponent(mpState.batchSize)}`;
    const resp = await fetch(url);
    const json = await resp.json();
    if (!resp.ok) {
      if (els.codeSpecErr) {
        els.codeSpecErr.textContent = json.error || "خطا در دریافت پرامپت تصاویر";
        els.codeSpecErr.classList.remove("hidden");
      }
      return;
    }
    mpState.groups = Array.isArray(json.groups) ? json.groups : [];
    mpState.photoItems = Array.isArray(json.photoItems) ? json.photoItems : [];
    mpState.summary = json.summary || null;
    mpState.markdownGuide = json.markdownGuide || "";
    renderGroupedPhotoPrompts();
  } catch (err) {
    if (mpEls.photosSummary) mpEls.photosSummary.textContent = "خطا: " + err.message;
  }
}

function renderGroupedPhotoPrompts() {
  if (!mpEls.groupsList) return;
  const sum = mpState.summary;
  if (mpEls.photosSummary && sum) {
    mpEls.photosSummary.innerHTML = "";
    const parts = [
      `${sum.slidesCount} اسلاید`,
      `${sum.totalPhotos} تصویر`,
      `${sum.readyPhotos} آماده`,
      `${sum.missingPhotos} نیازمند ساخت/جستجو`,
      `${sum.selectiveTextCount} متن کوتاه انتخابی`,
      `${sum.breathingPhotoCount} تصویر تمیز بدون متن`,
    ];
    parts.forEach((txt, idx) => {
      if (idx > 0) {
        const sep = document.createElement("span");
        sep.setAttribute("aria-hidden", "true");
        sep.textContent = "·";
        mpEls.photosSummary.appendChild(sep);
      }
      const sp = document.createElement("span");
      sp.textContent = txt;
      mpEls.photosSummary.appendChild(sp);
    });
  }

  if (mpEls.groupModeBatch) mpEls.groupModeBatch.classList.toggle("active", mpState.groupMode === "batch");
  if (mpEls.groupModeSlide) mpEls.groupModeSlide.classList.toggle("active", mpState.groupMode === "slide");
  if (mpEls.batchSizeSelect) mpEls.batchSizeSelect.style.display = mpState.groupMode === "batch" ? "" : "none";

  const doneSet = loadMpDoneGroups();
  mpEls.groupsList.innerHTML = "";

  const visibleGroups = mpState.groups
    .map((g) => {
      const filteredItems = mpState.missingOnly ? g.items.filter((it) => !it.hasFile) : g.items;
      return { ...g, filteredItems };
    })
    .filter((g) => g.filteredItems.length > 0);

  if (!visibleGroups.length) {
    const empty = document.createElement("div");
    empty.className = "modal-hint";
    empty.style.padding = "24px";
    empty.style.textAlign = "center";
    empty.textContent = mpState.missingOnly
      ? "✅ تمام عکس‌های این پروژه آماده هستند!"
      : "هنوز تصویری در اسلایدهای پروژه ثبت نشده است.";
    mpEls.groupsList.appendChild(empty);
    return;
  }

  visibleGroups.forEach((group) => {
    const isDone = doneSet.has(group.id);
    const card = document.createElement("section");
    card.className = "mp-group" + (isDone ? " is-done" : "");

    const head = document.createElement("div");
    head.className = "mp-group-head";

    const titleWrap = document.createElement("div");
    titleWrap.className = "mp-group-title-wrap";

    const doneLabel = document.createElement("label");
    doneLabel.className = "mp-check-inline";
    const doneChk = document.createElement("input");
    doneChk.type = "checkbox";
    doneChk.checked = isDone;
    doneChk.addEventListener("change", () => {
      const cur = loadMpDoneGroups();
      if (doneChk.checked) cur.add(group.id);
      else cur.delete(group.id);
      saveMpDoneGroups(cur);
      card.classList.toggle("is-done", doneChk.checked);
    });
    const doneSpan = document.createElement("span");
    doneSpan.textContent = "انجام شد";
    doneLabel.append(doneChk, doneSpan);

    const titleEl = document.createElement("span");
    titleEl.className = "mp-group-title";
    titleEl.dir = "ltr";
    titleEl.textContent = group.title;

    const subEl = document.createElement("span");
    subEl.className = "mp-group-sub";
    subEl.textContent = `${group.readyCount}/${group.totalCount} آماده`;

    titleWrap.append(doneLabel, titleEl, subEl);

    const actions = document.createElement("div");
    actions.className = "mp-actions-row";

    const btnCopyPrompts = document.createElement("button");
    btnCopyPrompts.type = "button";
    btnCopyPrompts.className = "btn btn-amber btn-sm";
    btnCopyPrompts.textContent = "📋 کپی پرامپت‌های AI این گروه";
    btnCopyPrompts.addEventListener("click", () => {
      copyTextSafe(group.aiBatchPrompt, `📋 پرامپت‌های ${group.title} کپی شد ✓`);
    });

    const btnCopySearch = document.createElement("button");
    btnCopySearch.type = "button";
    btnCopySearch.className = "btn btn-ghost btn-sm";
    btnCopySearch.textContent = "🔍 کپی کلیدواژه‌های جستجوی گروه";
    btnCopySearch.addEventListener("click", () => {
      copyTextSafe(group.searchBatchText, `🔍 کلیدواژه‌های جستجوی ${group.title} کپی شد ✓`);
    });

    actions.append(btnCopyPrompts, btnCopySearch);
    head.append(titleWrap, actions);

    const body = document.createElement("div");
    body.className = "mp-group-body";

    group.filteredItems.forEach((it) => {
      const row = document.createElement("div");
      row.className = "mp-shot-row";

      const info = document.createElement("div");
      const meta = document.createElement("div");
      meta.className = "mp-shot-meta";

      const fileSpan = document.createElement("span");
      fileSpan.className = "mp-shot-file";
      fileSpan.dir = "ltr";
      fileSpan.textContent = it.filename;

      const slotSpan = document.createElement("span");
      slotSpan.textContent = `اسلاید ${fa(it.slideNumber)} · شات ${fa(it.slot)}`;

      const statusSpan = document.createElement("span");
      statusSpan.className = it.hasFile ? "mp-status-ready" : "mp-status-needed";
      statusSpan.textContent = it.hasFile ? "✓ موجود در پروژه" : "○ نیازمند ساخت/آپلود";

      const textSpan = document.createElement("span");
      if (it.text) {
        textSpan.className = "mp-shot-overlay-note";
        textSpan.textContent = `متن روی تصویر: «${it.text.replace(/[*~=]/g, "")}»`;
      } else {
        textSpan.className = "mp-shot-breathing-note";
        textSpan.textContent = "تصویر خالص بدون متن";
      }

      [fileSpan, slotSpan, statusSpan, textSpan].forEach((el, i) => {
        if (i > 0) {
          const sep = document.createElement("span");
          sep.setAttribute("aria-hidden", "true");
          sep.textContent = "·";
          meta.appendChild(sep);
        }
        meta.appendChild(el);
      });

      const promptP = document.createElement("p");
      promptP.className = "mp-shot-prompt";
      promptP.textContent = it.prompt;

      let sayDiv = null;
      if (it.slideSaySnippet) {
        sayDiv = document.createElement("div");
        sayDiv.className = "mp-shot-search";
        sayDiv.style.opacity = "0.9";
        const sayStrong = document.createElement("strong");
        sayStrong.textContent = "Teleprompter: ";
        sayDiv.append(sayStrong, document.createTextNode(`"${it.slideSaySnippet}"`));
      }

      const searchDiv = document.createElement("div");
      searchDiv.className = "mp-shot-search";
      const sStrong = document.createElement("strong");
      sStrong.textContent = "Stock Search: ";
      searchDiv.append(sStrong, document.createTextNode(it.search));

      if (sayDiv) info.append(meta, sayDiv, promptP, searchDiv);
      else info.append(meta, promptP, searchDiv);

      const rowActions = document.createElement("div");
      rowActions.className = "mp-shot-actions";

      const btnCopyOne = document.createElement("button");
      btnCopyOne.type = "button";
      btnCopyOne.className = "btn btn-ghost btn-sm";
      btnCopyOne.textContent = "📋 کپی پرامپت";
      btnCopyOne.addEventListener("click", () => {
        copyTextSafe(it.prompt, `پرامپت ${it.filename} کپی شد ✓`);
      });

      const btnCopyOneSearch = document.createElement("button");
      btnCopyOneSearch.type = "button";
      btnCopyOneSearch.className = "btn btn-ghost btn-sm";
      btnCopyOneSearch.textContent = "🔍 کپی جستجو";
      btnCopyOneSearch.addEventListener("click", () => {
        copyTextSafe(it.search, `کلیدواژه «${it.search}» کپی شد ✓`);
      });

      const btnUpload = document.createElement("button");
      btnUpload.type = "button";
      btnUpload.className = it.hasFile ? "btn btn-ghost btn-sm" : "btn btn-amber-outline btn-sm";
      btnUpload.textContent = it.hasFile ? "↺ جایگزینی عکس" : "⬆️ آپلود این عکس";
      btnUpload.addEventListener("click", () => {
        mpState.uploadTargetFilename = it.filename;
        if (mpEls.slotUploadInput) {
          mpEls.slotUploadInput.value = "";
          mpEls.slotUploadInput.click();
        }
      });

      rowActions.append(btnCopyOne, btnCopyOneSearch, btnUpload);
      row.append(info, rowActions);
      body.appendChild(row);
    });

    card.append(head, body);
    mpEls.groupsList.appendChild(card);
  });
}

async function openCodeSpecModal(initialStep = "prompt") {
  if (!state.projectName) return;
  if (els.codeSpecErr) els.codeSpecErr.classList.add("hidden");
  if (els.codeSpecStatus) els.codeSpecStatus.textContent = "";
  if (els.codeSpecModal) els.codeSpecModal.classList.remove("hidden");

  if (mpEls.langSelect && state.data) {
    const isLtr = state.data.dir === "ltr" || /^(english-convey|mazda-media)$/.test(state.data.theme || "");
    mpEls.langSelect.value = isLtr ? "en" : "fa";
  }

  setMasterPromptStep(initialStep);
  loadCurrentProjectYamlIntoPaste();
}

function updateCodeSpecLineCount() {
  if (!els.codeSpecTextarea || !els.codeSpecLineCount) return;
  const lines = (els.codeSpecTextarea.value || "").split("\n").length;
  els.codeSpecLineCount.textContent = `${lines} lines (YAML)`;
}

async function applyCodeSpec() {
  if (!els.codeSpecTextarea) return;
  const raw = els.codeSpecTextarea.value.trim();
  if (els.codeSpecErr) els.codeSpecErr.classList.add("hidden");
  if (!raw) {
    if (els.codeSpecErr) {
      els.codeSpecErr.textContent = "متن کد خالی است. خروجی ChatGPT / Gemini را اینجا Paste کنید.";
      els.codeSpecErr.classList.remove("hidden");
    }
    return;
  }
  if (!state.projectName) return;
  if (els.codeSpecStatus) els.codeSpecStatus.textContent = "در حال استخراج YAML، ساخت اسلایدها و گروه‌بندی پرامپت عکس‌ها...";
  try {
    const resp = await fetch(`/api/projects/${encodeURIComponent(state.projectName)}/apply-ai-deck`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        rawText: raw,
        groupMode: mpState.groupMode,
        batchSize: mpState.batchSize,
      }),
    });
    const json = await resp.json();
    if (!resp.ok) {
      if (els.codeSpecErr) {
        els.codeSpecErr.textContent = "خطا در ساختار کد: " + (json.error || resp.status);
        els.codeSpecErr.classList.remove("hidden");
      }
      if (els.codeSpecStatus) els.codeSpecStatus.textContent = "";
      return;
    }
    state.data = json.data;
    state.rawYaml = json.yaml || raw;
    if (Array.isArray(json.images)) state.images = json.images;
    if (state.activeIndex >= (state.data.slides || []).length) state.activeIndex = 0;
    setDirty(false, false);
    renderSlidesList();
    renderInspector();
    reloadStage(true);

    mpState.groups = Array.isArray(json.groups) ? json.groups : [];
    mpState.photoItems = Array.isArray(json.photoItems) ? json.photoItems : [];
    mpState.summary = json.summary || null;
    mpState.markdownGuide = json.markdownGuide || "";

    const msg = `✅ ${json.summary ? json.summary.slidesCount : 0} اسلاید ساخته شد و ${mpState.groups.length} گروه پرامپت عکس استخراج شد!`;
    setStatus(msg);
    if (els.codeSpecStatus) els.codeSpecStatus.textContent = msg;
    setMasterPromptStep("photos");
    renderGroupedPhotoPrompts();
  } catch (err) {
    if (els.codeSpecErr) {
      els.codeSpecErr.textContent = "خطا در ارتباط با سرور: " + err.message;
      els.codeSpecErr.classList.remove("hidden");
    }
  }
}

function loadSampleSpec() {
  if (!els.codeSpecTextarea) return;
  const sampleSelectiveYaml = `title: "Why Quietly Saying No Feels So Heavy"
theme: mazda-media
dir: ltr
preset: kinetic-hero
motionPersonality: cinema-podcast
motionPace: slow-step
transition: soft-fade
bg_blur: 0
hide_captions: true
shot_text_mode: selective
podcast:
  show: "Mazda Media Podcast"
  host: "Dariush Khosrowan"
slides:
  - template: podcast_reel
    eyebrow: "01 · FIVE SECONDS OF TENSION"
    title: '"I''m Good, *Thanks.*"'
    shot_text_mode: selective
    layout: SCAM
    duration: 18
    say: >-
      Picture four friends at a café table. Someone lifts a phone to film the table. Three lean in. The fourth smiles and quietly says, "I'm good, thanks." No explanation. No apology. For a moment, the whole room pauses.
    shots:
      - photo: s01-cafe-friends.jpg
        text: '"I''m good, *thanks.*"'
        subtext: "3 friends filming · 1 quiet refusal"
        prompt: "Four friends laughing around a warm sunlit wooden café table over coffee and pastries, one lifting a smartphone to film, 35mm editorial documentary photography, natural ambient light, 16:9 widescreen, zero text"
        search: "friends cafe table laughing phone"
      - photo: s01-phone-table.jpg
        text: ""
        prompt: "Close-up of a smartphone placed face down beside ceramic espresso cups on a warm wooden table, soft bokeh background, 35mm documentary photography, 16:9, zero text"
        search: "smartphone coffee table closeup"
      - photo: s01-calm-boundary.jpg
        text: "No apology. No anger."
        prompt: "One calm, poised friend smiling gently across a cozy coffee shop table, relaxed confident posture, warm window light, 35mm editorial portrait, 16:9, zero text"
        search: "calm smiling person coffee shop"
      - photo: s01-rainy-window.jpg
        text: ""
        prompt: "Reflective person looking out a rainy café window holding a warm mug while friends chat softly behind, cinematic film grain, 16:9, zero text"
        search: "person looking rainy cafe window"
`;
  els.codeSpecTextarea.value = sampleSelectiveYaml;
  updateCodeSpecLineCount();
  if (els.codeSpecStatus) els.codeSpecStatus.textContent = "نمونه کد با متن انتخابی و پرامپت عکس بارگذاری شد";
}

function downloadPhotoGuideMarkdown() {
  if (!mpState.markdownGuide) return;
  const blob = new Blob([mpState.markdownGuide], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `${state.projectName || "podcast"}-photo-prompts-guide.md`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  if (els.codeSpecStatus) els.codeSpecStatus.textContent = "⬇️ راهنمای گروه‌بندی عکس‌ها دانلود شد ✓";
}

window.openCodeSpecModal = openCodeSpecModal;
els.btnOpenCodeSpec?.addEventListener("click", () => openCodeSpecModal("prompt"));
els.btnCloseCodeSpecModal?.addEventListener("click", () => els.codeSpecModal.classList.add("hidden"));
els.btnLoadSampleSpec?.addEventListener("click", loadSampleSpec);
els.btnApplyCodeSpec?.addEventListener("click", applyCodeSpec);
els.codeSpecTextarea?.addEventListener("input", updateCodeSpecLineCount);

mpEls.tabPrompt?.addEventListener("click", () => setMasterPromptStep("prompt"));
mpEls.tabPaste?.addEventListener("click", () => setMasterPromptStep("paste"));
mpEls.tabPhotos?.addEventListener("click", () => setMasterPromptStep("photos"));
mpEls.btnGoPasteStep?.addEventListener("click", () => setMasterPromptStep("paste"));
mpEls.btnLoadCurrentYaml?.addEventListener("click", loadCurrentProjectYamlIntoPaste);
mpEls.btnCopyTemplateCode?.addEventListener("click", () => {
  const code = mpState.latestTemplateCode || "";
  if (code) copyTextSafe(code, "🧱 کد قالب آماده (Template Code) کپی شد ✓");
});
mpEls.btnCopyMasterPrompt?.addEventListener("click", () => {
  const txt = mpEls.masterPromptOutput ? mpEls.masterPromptOutput.value : "";
  if (txt) copyTextSafe(txt, "📋 پرامپت مستر (Master Prompt) کپی شد — حالا آن را در ChatGPT / Gemini پیست کنید ✓");
});
[mpEls.deckModeSelect, mpEls.imageModeSelect, mpEls.fontStyleSelect, mpEls.langSelect, mpEls.styleSelect, mpEls.slideCount, mpEls.photosPerSlide].forEach((el) => {
  el?.addEventListener("change", () => {
    if (el === mpEls.deckModeSelect && mpEls.slideCount) {
      const m = mpEls.deckModeSelect.value;
      mpEls.slideCount.value = (m === "viral_podcast" || m === "photo_beat") ? "40" : "14";
    }
    refreshMasterPromptText();
  });
});

// 1-Click Teleprompter 5-Second Beat Splitter (converts current deck into 1-photo-per-slide viral_podcast deck)
const btnSplitToPhotoBeats = document.getElementById("btnSplitToPhotoBeats");
btnSplitToPhotoBeats?.addEventListener("click", async () => {
  if (!state.projectName || !state.data) return;
  const prevLabel = btnSplitToPhotoBeats.textContent;
  btnSplitToPhotoBeats.disabled = true;
  btnSplitToPhotoBeats.textContent = "⏳ در حال تقسیم تله‌پرامپتر به اسلایدهای ۵ ثانیه‌ای...";
  try {
    const resp = await fetch(`/api/projects/${encodeURIComponent(state.projectName)}/split-photo-beats`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        deck: state.data,
        template: "viral_podcast",
        targetSec: 5,
        wpm: 145,
        fontStyle: mpEls.fontStyleSelect ? mpEls.fontStyleSelect.value : "viral-sans",
        save: false,
      }),
    });
    const json = await resp.json();
    if (!resp.ok || !json.ok || !json.data) {
      setStatus("خطا در تقسیم به اسلایدهای ۵ ثانیه‌ای: " + (json.error || resp.status));
      return;
    }
    state.data = json.data;
    state.activeIndex = 0;
    state.currentTime = 0;
    setDirty(true);
    renderSlidesList();
    renderInspector();
    reloadStage(true, 0);
    const st = json.stats || {};
    setStatus(
      `⚡ ${fa(st.photoBeatCount || (state.data.slides || []).length)} اسلاید ۵ ثانیه‌ای (۱ عکس/اسلاید · میانگین ${st.avgDurationSec || 5}s · ${fa(st.cleanPhotoCount || 0)} تصویر خالص) ساخته شد — با Ctrl+Z قابل بازگشت ✓`
    );
  } catch (err) {
    setStatus("خطا در تقسیم تله‌پرامپتر: " + err.message);
  } finally {
    btnSplitToPhotoBeats.disabled = false;
    btnSplitToPhotoBeats.textContent = prevLabel;
  }
});
mpEls.topicInput?.addEventListener("input", () => {
  clearTimeout(mpState.promptDebounce);
  mpState.promptDebounce = setTimeout(refreshMasterPromptText, 240);
});

mpEls.groupModeBatch?.addEventListener("click", () => {
  mpState.groupMode = "batch";
  refreshGroupedPhotoPrompts();
});
mpEls.groupModeSlide?.addEventListener("click", () => {
  mpState.groupMode = "slide";
  refreshGroupedPhotoPrompts();
});
mpEls.batchSizeSelect?.addEventListener("change", () => {
  mpState.batchSize = Number(mpEls.batchSizeSelect.value) || 4;
  refreshGroupedPhotoPrompts();
});
mpEls.missingOnlyChk?.addEventListener("change", () => {
  mpState.missingOnly = Boolean(mpEls.missingOnlyChk.checked);
  renderGroupedPhotoPrompts();
});
mpEls.btnCopyAllPhotoGuide?.addEventListener("click", () => {
  if (mpState.markdownGuide) copyTextSafe(mpState.markdownGuide, "📋 راهنمای کامل گروه‌های پرامپت و جستجوی عکس‌ها کپی شد ✓");
});
mpEls.btnDownloadPhotoGuide?.addEventListener("click", downloadPhotoGuideMarkdown);

mpEls.slotUploadInput?.addEventListener("change", async () => {
  const file = mpEls.slotUploadInput.files && mpEls.slotUploadInput.files[0];
  const targetName = mpState.uploadTargetFilename;
  if (!file || !targetName || !state.projectName) return;
  try {
    const resp = await fetch(
      `/api/projects/${encodeURIComponent(state.projectName)}/images?filename=${encodeURIComponent(targetName)}`,
      {
        method: "POST",
        headers: { "Content-Type": file.type || "application/octet-stream" },
        body: file,
      }
    );
    const json = await resp.json();
    if (!resp.ok) {
      if (els.codeSpecErr) {
        els.codeSpecErr.textContent = "خطا در آپلود تصویر: " + (json.error || resp.status);
        els.codeSpecErr.classList.remove("hidden");
      }
      return;
    }
    if (!state.images.includes(json.filename)) state.images.push(json.filename);
    if (els.codeSpecStatus) els.codeSpecStatus.textContent = `✅ تصویر ${json.filename} با موفقیت آپلود شد`;
    await refreshGroupedPhotoPrompts();
    renderSlidesList();
    reloadStage(true);
  } catch (err) {
    if (els.codeSpecErr) {
      els.codeSpecErr.textContent = "خطا در آپلود تصویر: " + err.message;
      els.codeSpecErr.classList.remove("hidden");
    }
  }
});

/* ---------------------------------------------------------------- Alive Podcast Tools Modal & Visual Storyboard Wall */
const aliveEls = {
  modal: document.getElementById("aliveToolsModal"),
  btnClose: document.getElementById("btnCloseAliveTools"),
  reportGrid: document.getElementById("aliveReportGrid"),
  btnLuxuryPolish: document.getElementById("btnAliveLuxuryPolish"),
  btnSlowUpgrade: document.getElementById("btnAliveSlowUpgrade"),
  chkOverwrite: document.getElementById("chkAliveOverwritePhotos"),
  btnEnrich4Photos: document.getElementById("btnAliveEnrich4Photos"),
  btnAutoIllustrate: document.getElementById("btnAliveAutoIllustrate"),
  btnConvertToViralVideo: document.getElementById("btnAliveConvertToViralVideo"),
  videoStyleSelect: document.getElementById("aliveVideoStyleSelect"),
  btnInsertPodcastVideo: document.getElementById("btnAliveInsertPodcastVideo"),
  reelStyleSelect: document.getElementById("aliveReelStyleSelect"),
  btnInsertReel: document.getElementById("btnAliveInsertReel"),
  topicStyleSelect: document.getElementById("aliveTopicStyleSelect"),
  btnInsertTopic: document.getElementById("btnAliveInsertTopic"),
  btnInsertDocu: document.getElementById("btnAliveInsertDocu"),
  wpmSelect: document.getElementById("aliveWpmSelect"),
  btnSyncSpeech: document.getElementById("btnAliveSyncSpeech"),
  chaptersBox: document.getElementById("aliveYoutubeChapters"),
  btnCopyChapters: document.getElementById("btnAliveCopyChapters"),
  btnInsertHook: document.getElementById("btnAliveInsertHook"),
  btnInsertEndScreen: document.getElementById("btnAliveInsertEndScreen"),
  btnToggleLowerThirds: document.getElementById("btnAliveToggleLowerThirds"),
  status: document.getElementById("aliveToolsStatus"),
  aiModelSelect: document.getElementById("aliveAiModelSelect"),
  aiPhotoCountSelect: document.getElementById("aliveAiPhotoCountSelect"),
  btnGenerateCurrentSlideAi: document.getElementById("btnAliveGenerateCurrentSlideAi"),
  btnGenerateDeckAi: document.getElementById("btnAliveGenerateDeckAi"),
  aiGenStatus: document.getElementById("aliveAiGenStatus"),
  btnExportPdf: document.getElementById("btnAliveExportPdf"),
  btnOpenStoryboard: document.getElementById("btnAliveOpenStoryboard"),
  btnLaunchPresenter: document.getElementById("btnAliveLaunchPresenter"),
};

function renderAliveReport() {
  if (!aliveEls.reportGrid || !state.data) return;
  const r = computeDeckAliveReport(state.data);
  const mins = Math.floor(r.totalDurationSec / 60);
  const secs = String(r.totalDurationSec % 60).padStart(2, "0");
  const luxBadges = [
    r.filmGrainEnabled ? "35mm" : null,
    r.luxurySheenEnabled ? "Sheen" : null,
    r.chapterBarEnabled ? "Chapters" : null,
  ].filter(Boolean).join(" · ");
  const hookCheckLabel = r.hasEarlyRealityHook
    ? `قلاب ${r.openingDurationSec}s متصل به مخاطب ✓`
    : `⚠️ قلاب ${r.openingDurationSec}s (نیاز به ربط سریع‌تر)`;
  aliveEls.reportGrid.innerHTML = `
    <div class="alive-metric-box">
      <span class="metric-val mono-num" dir="ltr">${mins}:${secs}</span>
      <span class="metric-lbl">مدت کل روایت (${r.totalSlides} اسلاید)</span>
    </div>
    <div class="alive-metric-box">
      <span class="metric-val mono-num" dir="ltr">${r.photoPct}%</span>
      <span class="metric-lbl">پوشش تصویری (${r.withPhotos} از ${r.totalSlides})</span>
    </div>
    <div class="alive-metric-box">
      <span class="metric-val mono-num" dir="ltr">${r.multiPhotoReels} / ${r.cutawayCount}</span>
      <span class="metric-lbl">چندتصویری لغزنده / کات‌اوی شناور</span>
    </div>
    <div class="alive-metric-box">
      <span class="metric-val">${r.slowActive ? "سینمایی آهسته ✓" : "استاندارد"}</span>
      <span class="metric-lbl">${hookCheckLabel}${luxBadges ? ` · ${luxBadges}` : ""}</span>
    </div>
  `;
  if (aliveEls.chaptersBox) {
    const yt = generateYouTubeChapters(state.data);
    aliveEls.chaptersBox.value = yt.text || "00:00 Intro";
  }
}

function openAliveToolsModal() {
  if (!aliveEls.modal) return;
  renderAliveReport();
  if (aliveEls.status) aliveEls.status.textContent = "";
  aliveEls.modal.classList.remove("hidden");
}

function buildActiveMediaCatalog() {
  const projItems = (state.images || []).map((fname) => ({
    url: fname,
    tags: fname.replace(/\.[^.]+$/, "").split(/[-_\s]+/).filter(Boolean),
    label: fname,
  }));
  return [...projItems, ...DEFAULT_EDITORIAL_MEDIA_CATALOG];
}

els.btnOpenAliveTools?.addEventListener("click", openAliveToolsModal);
aliveEls.btnClose?.addEventListener("click", () => aliveEls.modal?.classList.add("hidden"));
aliveEls.modal?.addEventListener("click", (ev) => {
  if (ev.target === aliveEls.modal) aliveEls.modal.classList.add("hidden");
});

aliveEls.btnLuxuryPolish?.addEventListener("click", () => {
  if (!state.data) return;
  const res = applyLuxuryYouTuberPolish(state.data, buildActiveMediaCatalog(), {
    wpm: Number(aliveEls.wpmSelect?.value) || 135,
    overwriteImages: Boolean(aliveEls.chkOverwrite?.checked),
  });
  state.data = res.data;
  setDirty(true);
  renderSlidesList();
  renderInspector();
  renderAliveReport();
  reloadStage(true);
  if (aliveEls.status) {
    aliveEls.status.textContent = `✅ پکیج لوکس یوتیوبر اعمال شد (${res.cutawayAdded} کات‌اوی شناور + فیلم ۳۵ میلی‌متری + سرفصل بالا).`;
  }
  setStatus("پکیج لوکس یوتیوبر روی کل پروژه اعمال شد ✓");
});

aliveEls.btnSlowUpgrade?.addEventListener("click", () => {
  if (!state.data) return;
  state.data = applySlowCinemaUpgrade(state.data, {
    motionPersonality: "cinema-podcast",
    motionPace: "slow-step",
    camera: "live-filming",
    particles: "studio-dust",
    reading_bar: true,
    syncSpeech: true,
    wpm: Number(aliveEls.wpmSelect?.value) || 135,
  });
  setDirty(true);
  renderSlidesList();
  renderInspector();
  renderAliveReport();
  reloadStage(true);
  if (aliveEls.status) aliveEls.status.textContent = "✅ کل پروژه به سبک سینمایی آهسته و زنده ارتقا یافت.";
  setStatus("پروژه به سبک سینمایی آهسته پادکستی ارتقا یافت ✓");
});

aliveEls.btnConvertToViralVideo?.addEventListener("click", () => {
  if (!state.data) return;
  const overwrite = Boolean(aliveEls.chkOverwrite?.checked);
  const res = convertDeckToViralPodcastVideo(state.data, buildActiveMediaCatalog(), {
    overwriteImages: overwrite,
  });
  state.data = res.data;
  setDirty(true);
  renderSlidesList();
  renderInspector();
  renderAliveReport();
  reloadStage(true);
  if (aliveEls.status) {
    aliveEls.status.textContent = `✅ ${res.convertedCount} اسلاید به ویدیوی تمام‌صفحه پادکست وایرال (podcast_video) با زیرنویس زنده کلمه‌به‌کلمه و ۴ شات دوربین تبدیل شد.`;
  }
  setStatus(`کل پروژه به ویدیوی تمام‌صفحه پادکست وایرال تبدیل شد ✓`);
});

aliveEls.btnInsertPodcastVideo?.addEventListener("click", () => {
  if (!state.data) return;
  if (!Array.isArray(state.data.slides)) state.data.slides = [];
  const isEnTheme = /^(english-convey|mazda-media)$/.test(state.data.theme || "") || state.lang === "en";
  const newSlide = createPodcastVideoSlidePreset({
    lang: isEnTheme ? "en" : "fa",
    videoStyle: aliveEls.videoStyleSelect?.value || "cinema-broll",
  });
  const insertAt = Math.min(state.data.slides.length, state.activeIndex + 1);
  state.data.slides.splice(insertAt, 0, newSlide);
  state.activeIndex = insertAt;
  setDirty(true);
  renderSlidesList();
  renderInspector();
  renderAliveReport();
  reloadStage(true);
  if (aliveEls.status) aliveEls.status.textContent = `✅ صحنه ویدیوی تمام‌صفحه پادکست (podcast_video) در جایگاه ${insertAt + 1} اضافه شد.`;
  setStatus("صحنه ویدیوی تمام‌صفحه پادکست اضافه شد ✓");
});

aliveEls.btnEnrich4Photos?.addEventListener("click", () => {
  if (!state.data) return;
  const overwrite = Boolean(aliveEls.chkOverwrite?.checked);
  const res = autoEnrichSlidesWithMultiPhotoSequences(state.data, buildActiveMediaCatalog(), { overwrite });
  state.data = res.data;
  setDirty(true);
  renderSlidesList();
  renderInspector();
  renderAliveReport();
  reloadStage(true);
  if (aliveEls.status) aliveEls.status.textContent = `✅ سکانس ۴ تصویری روایی روی ${res.enrichedCount} اسلاید تنظیم شد.`;
  setStatus(`سکانس ۴ تصویری روایی روی ${res.enrichedCount} اسلاید اعمال شد ✓`);
});

aliveEls.btnAutoIllustrate?.addEventListener("click", () => {
  if (!state.data) return;
  const overwrite = Boolean(aliveEls.chkOverwrite?.checked);
  const res = autoIllustrateDeckWithBRoll(state.data, buildActiveMediaCatalog(), { overwrite, multiPhoto: true });
  state.data = res.data;
  setDirty(true);
  renderSlidesList();
  renderInspector();
  renderAliveReport();
  reloadStage(true);
  if (aliveEls.status) aliveEls.status.textContent = `✅ تصاویر B-Roll به ${res.illustratedCount} اسلاید اضافه شد.`;
  setStatus(`تصاویر مستند B-Roll روی ${res.illustratedCount} اسلاید تنظیم شد ✓`);
});

aliveEls.btnGenerateCurrentSlideAi?.addEventListener("click", async () => {
  if (!state.projectName || !state.data || state.activeIndex < 0) return;
  const slide = activeSlide();
  if (!slide) return;

  const modelChoice = aliveEls.aiModelSelect?.value || "local";
  const countChoice = aliveEls.aiPhotoCountSelect?.value || "auto";

  if (aliveEls.aiGenStatus) aliveEls.aiGenStatus.textContent = "⏳ در حال استخراج مفاهیم و تولید تصاویر با هوش مصنوعی...";
  aliveEls.btnGenerateCurrentSlideAi.disabled = true;

  try {
    const resp = await fetch(`/api/projects/${encodeURIComponent(state.projectName)}/slides/${state.activeIndex}/generate-ai-images`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        model: modelChoice,
        count: countChoice,
      }),
    });
    const res = await resp.json();
    if (!resp.ok) throw new Error(res.error || "خطا در تولید تصاویر");

    (res.generatedImages || []).forEach((g) => {
      if (!state.images.includes(g.filename)) state.images.push(g.filename);
    });

    state.data.slides[state.activeIndex] = res.slide;
    setDirty(true);
    renderSlidesList();
    renderInspector();
    renderAliveReport();
    reloadStage(true);

    const msg = `✅ ${res.count} تصویر هوش مصنوعی با موفقیت تولید و به اسلاید ${state.activeIndex + 1} الصاق شد.`;
    if (aliveEls.aiGenStatus) aliveEls.aiGenStatus.textContent = msg;
    setStatus(msg);
  } catch (err) {
    const errText = `❌ خطا در تولید تصاویر: ${err.message}`;
    if (aliveEls.aiGenStatus) aliveEls.aiGenStatus.textContent = errText;
    setStatus(errText);
  } finally {
    aliveEls.btnGenerateCurrentSlideAi.disabled = false;
  }
});

aliveEls.btnGenerateDeckAi?.addEventListener("click", async () => {
  if (!state.projectName || !state.data) return;
  const modelChoice = aliveEls.aiModelSelect?.value || "local";
  const countChoice = aliveEls.aiPhotoCountSelect?.value || "3";
  const countNum = countChoice === "auto" ? 3 : Number(countChoice) || 3;

  if (aliveEls.aiGenStatus) aliveEls.aiGenStatus.textContent = "⏳ در حال تولید زنجیره تصاویر هوش مصنوعی برای تمام اسلایدهای پروژه...";
  aliveEls.btnGenerateDeckAi.disabled = true;

  try {
    const resp = await fetch(`/api/projects/${encodeURIComponent(state.projectName)}/generate-deck-ai-images`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        model: modelChoice,
        photosPerSlide: countNum,
        minSpeechWords: 12,
      }),
    });
    const res = await resp.json();
    if (!resp.ok) throw new Error(res.error || "خطا در تولید تصاویر پروژه");

    await loadProject(state.projectName);

    const msg = `✅ ${res.totalImagesGenerated} تصویر جدید هوش مصنوعی برای ${res.affectedSlides} اسلاید ساخته و الصاق شد.`;
    if (aliveEls.aiGenStatus) aliveEls.aiGenStatus.textContent = msg;
    setStatus(msg);
  } catch (err) {
    const errText = `❌ خطا در پردازش پروژه: ${err.message}`;
    if (aliveEls.aiGenStatus) aliveEls.aiGenStatus.textContent = errText;
    setStatus(errText);
  } finally {
    aliveEls.btnGenerateDeckAi.disabled = false;
  }
});

aliveEls.btnSyncSpeech?.addEventListener("click", () => {
  if (!state.data) return;
  const wpm = Number(aliveEls.wpmSelect?.value) || 135;
  const res = syncAllSlideDurationsToSpeech(state.data, wpm);
  state.data = res.data;
  setDirty(true);
  renderSlidesList();
  renderInspector();
  renderAliveReport();
  reloadStage(true);
  if (aliveEls.status) aliveEls.status.textContent = `✅ زمان‌بندی ${res.updatedCount} اسلاید با سرعت ${wpm} کلمه در دقیقه همگام شد.`;
  setStatus("مدت زمان تمام اسلایدها با متن گفتار همگام شد ✓");
});

aliveEls.btnInsertReel?.addEventListener("click", () => {
  if (!state.data) return;
  if (!Array.isArray(state.data.slides)) state.data.slides = [];
  const isEnTheme = /^(english-convey|mazda-media)$/.test(state.data.theme || "") || state.lang === "en";
  const projPhotos = (state.images || []).slice(0, 4);
  const presetPhotos = projPhotos.length >= 2
    ? projPhotos
    : ["/assets/cafe-friends.jpg", "/assets/couple-dinner.jpg", "/assets/theater-stage.jpg", "/assets/calm-coffee.jpg"];
  const newSlide = createPodcastReelSlidePreset({
    lang: isEnTheme ? "en" : "fa",
    reelStyle: aliveEls.reelStyleSelect?.value || "filmstrip-slide",
    photos: presetPhotos,
  });
  const insertAt = Math.min(state.data.slides.length, state.activeIndex + 1);
  state.data.slides.splice(insertAt, 0, newSlide);
  state.activeIndex = insertAt;
  setDirty(true);
  renderSlidesList();
  renderInspector();
  renderAliveReport();
  reloadStage(true);
  if (aliveEls.status) aliveEls.status.textContent = `✅ اسلاید ریل تصاویر لغزنده در جایگاه ${insertAt + 1} اضافه شد.`;
  setStatus("اسلاید تصاویر لغزنده پادکستی اضافه شد ✓");
});

aliveEls.btnInsertTopic?.addEventListener("click", () => {
  if (!state.data) return;
  if (!Array.isArray(state.data.slides)) state.data.slides = [];
  const isEnTheme = /^(english-convey|mazda-media)$/.test(state.data.theme || "") || state.lang === "en";
  const newSlide = createPodcastTopicSlidePreset({
    lang: isEnTheme ? "en" : "fa",
    podcastStyle: aliveEls.topicStyleSelect?.value || "split-frame",
  });
  const insertAt = Math.min(state.data.slides.length, state.activeIndex + 1);
  state.data.slides.splice(insertAt, 0, newSlide);
  state.activeIndex = insertAt;
  setDirty(true);
  renderSlidesList();
  renderInspector();
  renderAliveReport();
  reloadStage(true);
  if (aliveEls.status) aliveEls.status.textContent = `✅ اسلاید پادکست (podcast_topic) در جایگاه ${insertAt + 1} اضافه شد.`;
  setStatus("اسلاید پادکست یوتیوب اضافه شد ✓");
});

aliveEls.btnInsertDocu?.addEventListener("click", () => {
  if (!state.data) return;
  if (!Array.isArray(state.data.slides)) state.data.slides = [];
  const isEnTheme = /^(english-convey|mazda-media)$/.test(state.data.theme || "") || state.lang === "en";
  const newSlide = createDocuEvidenceSlidePreset({ lang: isEnTheme ? "en" : "fa" });
  const insertAt = Math.min(state.data.slides.length, state.activeIndex + 1);
  state.data.slides.splice(insertAt, 0, newSlide);
  state.activeIndex = insertAt;
  setDirty(true);
  renderSlidesList();
  renderInspector();
  renderAliveReport();
  reloadStage(true);
  if (aliveEls.status) aliveEls.status.textContent = `✅ اسلاید پرونده مستند (docu_evidence) در جایگاه ${insertAt + 1} اضافه شد.`;
  setStatus("اسلاید پرونده مستند اضافه شد ✓");
});

aliveEls.btnCopyChapters?.addEventListener("click", async () => {
  const txt = aliveEls.chaptersBox?.value || "";
  if (!txt) return;
  try {
    await navigator.clipboard.writeText(txt);
    if (aliveEls.status) aliveEls.status.textContent = "✅ چپترهای یوتیوب در کلیپ‌بورد کپی شد.";
  } catch {
    aliveEls.chaptersBox?.select();
    if (aliveEls.status) aliveEls.status.textContent = "چپترها انتخاب شدند — با Ctrl+C کپی کنید.";
  }
});

aliveEls.btnInsertHook?.addEventListener("click", () => {
  if (!state.data) return;
  if (!Array.isArray(state.data.slides)) state.data.slides = [];
  const isEnTheme = /^(english-convey|mazda-media)$/.test(state.data.theme || "") || state.lang === "en";
  const hookSlide = createViralHookSlidePreset({ lang: isEnTheme ? "en" : "fa" });
  state.data.slides.unshift(hookSlide);
  state.activeIndex = 0;
  setDirty(true);
  renderSlidesList();
  renderInspector();
  renderAliveReport();
  reloadStage(true);
  if (aliveEls.status) aliveEls.status.textContent = "✅ اسلاید قلاب آغازین (Viral Hook) به ابتدای ویدیو اضافه شد.";
  setStatus("قلاب آغازین وایرال در اسلاید اول درج شد ✓");
});

aliveEls.btnInsertEndScreen?.addEventListener("click", () => {
  if (!state.data) return;
  if (!Array.isArray(state.data.slides)) state.data.slides = [];
  const isEnTheme = /^(english-convey|mazda-media)$/.test(state.data.theme || "") || state.lang === "en";
  const pod = state.data.podcast || {};
  const endSlide = createEndScreenCtaSlidePreset({
    lang: isEnTheme ? "en" : "fa",
    host: pod.host || "",
    show: pod.show || pod.showTitle || "",
  });
  state.data.slides.push(endSlide);
  state.activeIndex = state.data.slides.length - 1;
  setDirty(true);
  renderSlidesList();
  renderInspector();
  renderAliveReport();
  reloadStage(true);
  if (aliveEls.status) aliveEls.status.textContent = "✅ اسلاید پایان و دعوت به سابسکرایب در انتهای پروژه درج شد.";
  setStatus("اسلاید پایان یوتیوب (End-Screen CTA) اضافه شد ✓");
});

aliveEls.btnToggleLowerThirds?.addEventListener("click", () => {
  if (!state.data) return;
  const hasAny = Array.isArray(state.data.slides)
    && state.data.slides.some((s) => s && (s.lower_third || s.lowerThird));
  const res = applyHostLowerThirdsToDeck(state.data, { enabled: !hasAny });
  state.data = res.data;
  setDirty(true);
  renderSlidesList();
  renderInspector();
  renderAliveReport();
  reloadStage(true);
  if (aliveEls.status) {
    aliveEls.status.textContent = res.enabled
      ? `✅ کارت معرفی گوینده روی ${res.count} اسلاید آغازین و فصل فعال شد.`
      : "ℹ️ کارت‌های معرفی گوینده از اسلایدها برداشته شد.";
  }
  setStatus(res.enabled ? "کارت معرفی گوینده روی فصل‌ها فعال شد ✓" : "کارت معرفی گوینده غیرفعال شد");
});

document.querySelectorAll(".alive-look-btn[data-look]").forEach((btn) => {
  btn.addEventListener("click", () => {
    if (!state.data) return;
    const lookId = btn.getAttribute("data-look");
    const res = applyYouTubeChannelLook(state.data, lookId);
    state.data = res.data;
    if (els.themeSelect && state.data.theme) els.themeSelect.value = state.data.theme;
    setDirty(true);
    renderSlidesList();
    renderInspector();
    renderAliveReport();
    reloadStage(true);
    const label = res.look ? res.look.labelFa : lookId;
    if (aliveEls.status) {
      aliveEls.status.textContent = `✅ ظاهر «${label}» روی کل پروژه اعمال شد.`;
    }
    setStatus(`ظاهر کانال «${label}» اعمال شد ✓`);
  });
});

/* ---------------------------------------------------------------- Whole Slide Deck PDF Export */
let pdfExportInFlight = false;
async function exportWholeDeckAsPdf() {
  if (pdfExportInFlight) return;
  if (!state.projectName || !state.data || !Array.isArray(state.data.slides) || !state.data.slides.length) {
    setStatus("پروژه‌ای برای خروجی PDF انتخاب نشده است.");
    return;
  }
  pdfExportInFlight = true;
  const origTopLabel = els.btnExportPdf ? els.btnExportPdf.textContent : "";
  const origAliveLabel = aliveEls.btnExportPdf ? aliveEls.btnExportPdf.textContent : "";
  const totalCount = state.data.slides.length;
  if (els.btnExportPdf) {
    els.btnExportPdf.disabled = true;
    els.btnExportPdf.textContent = `⏳ ساخت PDF (${totalCount} اسلاید)...`;
  }
  if (aliveEls.btnExportPdf) {
    aliveEls.btnExportPdf.disabled = true;
    aliveEls.btnExportPdf.textContent = `⏳ در حال رندر PDF (${totalCount} اسلاید)...`;
  }
  if (aliveEls.status) {
    aliveEls.status.textContent = `⏳ در حال رندر باکیفیت ${totalCount} اسلاید و ساخت فایل PDF...`;
  }
  setStatus(`در حال رندر تمام ${totalCount} اسلاید پروژه به فایل PDF...`);

  try {
    const resp = await fetch(`/api/projects/${encodeURIComponent(state.projectName)}/export-pdf`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        title: state.data.title || state.projectName,
        theme: resolvedThemeName(),
        format: activeFormat(),
        livingStage: state.data.livingStage,
        slides: state.data.slides,
      }),
    });
    const json = await resp.json();
    if (!resp.ok || !json || !json.ok || !json.url) {
      throw new Error((json && json.error) || `خطای سرور (${resp.status})`);
    }

    const dlUrl = `${json.url}?download=1&t=${Date.now()}`;
    const a = document.createElement("a");
    a.href = dlUrl;
    a.download = json.fileName || `${state.projectName}-slides.pdf`;
    document.body.appendChild(a);
    a.click();
    a.remove();

    const kb = Math.max(1, Math.round((Number(json.sizeBytes) || 0) / 1024));
    const msg = `✅ فایل PDF کامل (${json.pageCount} اسلاید · ${kb} KB) آماده و دانلود شد.`;
    setStatus(msg);
    if (aliveEls.status) aliveEls.status.textContent = msg;
  } catch (err) {
    const errMsg = `❌ خطا در ساخت PDF: ${err.message}`;
    setStatus(errMsg);
    if (aliveEls.status) aliveEls.status.textContent = errMsg;
  } finally {
    pdfExportInFlight = false;
    if (els.btnExportPdf) {
      els.btnExportPdf.disabled = false;
      els.btnExportPdf.textContent = origTopLabel || "📄 خروجی PDF اسلایدها";
    }
    if (aliveEls.btnExportPdf) {
      aliveEls.btnExportPdf.disabled = false;
      aliveEls.btnExportPdf.textContent = origAliveLabel || "📄 دانلود PDF کل اسلایدها";
    }
  }
}

els.btnExportPdf?.addEventListener("click", exportWholeDeckAsPdf);
aliveEls.btnExportPdf?.addEventListener("click", exportWholeDeckAsPdf);

/* ---------------------------------------------------------------- Visual Storyboard Wall */
const sbEls = {
  btnOpen: document.getElementById("btnOpenStoryboard"),
  modal: document.getElementById("storyboardModal"),
  btnClose: document.getElementById("btnCloseStoryboard"),
  summary: document.getElementById("storyboardSummary"),
  tabs: document.getElementById("storyboardActTabs"),
  grid: document.getElementById("storyboardGrid"),
};
let sbFilterAct = "all";

function pickStoryboardThumb(slide) {
  if (!slide || typeof slide !== "object") return "";
  const cand = slide.photo1
    || slide.evidence_photo
    || slide.cutaway_image
    || (Array.isArray(slide.broll_images) && slide.broll_images[0])
    || (typeof slide.broll_images === "string" && slide.broll_images.split(/\r?\n|,/)[0]?.trim())
    || slide.bg_image
    || slide.image
    || slide.src
    || "";
  return cand ? resolveImageUrl(cand) : "";
}

function renderStoryboardWall() {
  if (!sbEls.grid || !state.data) return;
  const slides = Array.isArray(state.data.slides) ? state.data.slides : [];
  const report = computeDeckAliveReport(state.data);
  const mins = Math.floor(report.totalDurationSec / 60);
  const secs = String(report.totalDurationSec % 60).padStart(2, "0");
  if (sbEls.summary) {
    sbEls.summary.textContent = `${slides.length} اسلاید · مدت کل ${mins}:${secs} · پوشش تصویری ${report.photoPct}% · ${report.cutawayCount} کات‌اوی شناور`;
  }

  const acts = [...new Set(slides.map((s) => s && s.act).filter((a) => a != null))];
  if (sbEls.tabs) {
    sbEls.tabs.innerHTML = "";
    [{ key: "all", label: `همه (${slides.length})` }, ...acts.map((a) => ({ key: String(a), label: `Act ${a}` }))].forEach((tab) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "storyboard-tab-btn" + (sbFilterAct === tab.key ? " active" : "");
      b.textContent = tab.label;
      b.addEventListener("click", () => {
        sbFilterAct = tab.key;
        renderStoryboardWall();
      });
      sbEls.tabs.appendChild(b);
    });
  }

  sbEls.grid.innerHTML = "";
  slides.forEach((slide, idx) => {
    if (sbFilterAct !== "all" && String(slide.act ?? "") !== sbFilterAct) return;
    const card = document.createElement("button");
    card.type = "button";
    card.className = "sb-card" + (idx === state.activeIndex ? " active" : "");

    const thumbUrl = pickStoryboardThumb(slide);
    const rawTitle = slide.title || slide.quote || slide.text || slide.eyebrow || slide.template || `Slide ${idx + 1}`;
    const cleanTitle = String(rawTitle).replace(/==|\*\*|\*|__|~~/g, "").replace(/\s+/g, " ").trim();
    const dur = Math.round(Number(slide.duration) || 12);
    const words = countSpokenWords(slide.say);
    const extraMark = slide.template === "podcast_video"
      ? "Viral Video"
      : (slide.template === "podcast_reel"
        ? "Reel"
        : (slide.template === "docu_evidence"
          ? "Docu"
          : (slide.cutaway_image ? "Cutaway" : (Array.isArray(slide.broll_images) && slide.broll_images.length > 1 ? `${slide.broll_images.length}× B-Roll` : ""))));

    card.innerHTML = `
      <div class="sb-thumb">
        ${thumbUrl ? `<img src="${thumbUrl}" alt="" referrerPolicy="no-referrer" loading="lazy">` : ""}
        <div class="sb-thumb-scrim"></div>
        <div class="sb-thumb-top">
          <span class="mono-num" dir="ltr">#${String(idx + 1).padStart(2, "0")}${slide.act ? ` · Act ${slide.act}` : ""}</span>
          <span class="mono-num" dir="ltr">${dur}s</span>
        </div>
        <div class="sb-thumb-bottom" dir="auto"></div>
      </div>
      <div class="sb-meta">
        <span>${slide.template || "slide"}</span>
        <span class="mono-num" dir="ltr">${extraMark ? `${extraMark} · ` : ""}${words}w</span>
      </div>
    `;
    card.querySelector(".sb-thumb-bottom").textContent = cleanTitle;
    card.addEventListener("click", () => {
      state.activeIndex = idx;
      state.currentTime = 0;
      sbEls.modal?.classList.add("hidden");
      renderSlidesList();
      renderInspector();
      reloadStage(true);
    });
    sbEls.grid.appendChild(card);
  });
}

function openStoryboardModal() {
  if (!sbEls.modal || !state.data) return;
  aliveEls.modal?.classList.add("hidden");
  sbFilterAct = "all";
  renderStoryboardWall();
  sbEls.modal.classList.remove("hidden");
}

sbEls.btnOpen?.addEventListener("click", openStoryboardModal);
aliveEls.btnOpenStoryboard?.addEventListener("click", openStoryboardModal);
sbEls.btnClose?.addEventListener("click", () => sbEls.modal?.classList.add("hidden"));
sbEls.modal?.addEventListener("click", (ev) => {
  if (ev.target === sbEls.modal) sbEls.modal.classList.add("hidden");
});

/* ---------------------------------------------------------------- Live Fullscreen Presenter Mode */
const presEls = {
  overlay: document.getElementById("livePresenterOverlay"),
  viewport: document.getElementById("presenterViewport"),
  frameBox: document.getElementById("presenterFrameBox"),
  frame: document.getElementById("presenterStageFrame"),
  blackout: document.getElementById("presenterBlackout"),
  laserDot: document.getElementById("presenterLaserDot"),
  prompter: document.getElementById("presenterPrompterDrawer"),
  prompterTitle: document.getElementById("presenterSlideTitle"),
  prompterAct: document.getElementById("presenterSlideAct"),
  prompterText: document.getElementById("presenterPrompterText"),
  counter: document.getElementById("presenterCounter"),
  btnPrev: document.getElementById("btnPresPrev"),
  btnPlay: document.getElementById("btnPresPlay"),
  btnNext: document.getElementById("btnPresNext"),
  btnPrompter: document.getElementById("btnPresPrompter"),
  btnLaser: document.getElementById("btnPresLaser"),
  btnBlackout: document.getElementById("btnPresBlackout"),
  btnExit: document.getElementById("btnPresExit"),
};

const presState = {
  open: false,
  index: 0,
  playing: true,
  prompterOpen: true,
  laserOn: false,
  blackoutOn: false,
  ready: false,
  duration: 12,
  currentTime: 0,
  timer: null,
  startedAt: 0,
  playFrom: 0,
};

function resizePresenterFrame() {
  if (!presState.open || !presEls.viewport || !presEls.frameBox || !presEls.frame) return;
  const fmt = activeFormat();
  const dims = FORMAT_DIMS[fmt] || FORMAT_DIMS["16:9"];
  const vw = Math.max(320, presEls.viewport.clientWidth - 48);
  const vh = Math.max(200, presEls.viewport.clientHeight - 98);
  const scale = Math.min(vw / dims.w, vh / dims.h);
  presEls.frameBox.style.width = Math.floor(dims.w * scale) + "px";
  presEls.frameBox.style.height = Math.floor(dims.h * scale) + "px";
  presEls.frame.style.width = dims.w + "px";
  presEls.frame.style.height = dims.h + "px";
  presEls.frame.style.transform = `scale(${scale})`;
}

function stopPresenterPlayback(syncPause = true) {
  if (presState.timer) {
    clearInterval(presState.timer);
    presState.timer = null;
  }
  presState.playing = false;
  if (presEls.btnPlay) presEls.btnPlay.textContent = "▶ پخش";
  if (syncPause && presEls.frame?.contentWindow && presState.ready) {
    presEls.frame.contentWindow.postMessage({ cmd: "seek", t: presState.currentTime, fireSfx: false }, "*");
  }
}

function startPresenterPlayback(fromSec, syncFrame = true) {
  if (!presState.open) return;
  stopPresenterPlayback(false);
  presState.playing = true;
  if (presEls.btnPlay) presEls.btnPlay.textContent = "⏸ توقف";
  presState.startedAt = performance.now();
  const startFrom = fromSec != null
    ? Number(fromSec)
    : (presState.currentTime >= presState.duration - 0.05 ? 0 : presState.currentTime);
  presState.playFrom = Math.max(0, startFrom);
  presState.currentTime = presState.playFrom;
  if (syncFrame && presEls.frame?.contentWindow && presState.ready) {
    presEls.frame.contentWindow.postMessage({ cmd: "play", from: presState.playFrom, liveLoop: true }, "*");
  }
  presState.timer = setInterval(() => {
    if (!presState.playing || !presState.open) return;
    const elapsed = (performance.now() - presState.startedAt) / 1000;
    presState.currentTime = Math.min(presState.duration, presState.playFrom + elapsed);
  }, 120);
}

function loadPresenterSlide(idx) {
  const slides = (state.data && state.data.slides) || [];
  if (!slides.length) return;
  stopPresenterPlayback(false);
  presState.index = Math.max(0, Math.min(slides.length - 1, idx));
  const slide = slides[presState.index];
  if (presEls.counter) presEls.counter.textContent = `${presState.index + 1} / ${slides.length}`;
  if (presEls.prompterTitle) {
    const rawTitle = slide.title || slide.eyebrow || slide.template || `Slide ${presState.index + 1}`;
    const cleanTitle = String(rawTitle).replace(/==|\*\*|\*|__/g, "").replace(/\s+/g, " ").trim();
    presEls.prompterTitle.textContent = cleanTitle;
    presEls.prompterTitle.setAttribute("dir", /[\u0600-\u06FF]/.test(cleanTitle) ? "rtl" : "ltr");
  }
  if (presEls.prompterAct) {
    presEls.prompterAct.textContent = slide.act ? `Act ${slide.act}` : "";
  }
  if (presEls.prompterText) {
    const say = String(slide.say || "").trim();
    presEls.prompterText.textContent = say || "(متن گفتاری برای این اسلاید ثبت نشده است)";
    const isFa = /[\u0600-\u06FF]/.test(say);
    presEls.prompterText.setAttribute("dir", isFa ? "rtl" : "ltr");
    presEls.prompterText.style.textAlign = isFa ? "right" : "left";
  }

  presState.currentTime = 0;
  presState.duration = Math.max(6, Number(slide.duration) || 12);
  presState.loadSeq = (presState.loadSeq || 0) + 1;

  if (presEls.frame?.contentWindow && presState.ready) {
    const payload = buildStagePayload(slide, presState.index);
    presEls.frame.contentWindow.postMessage({
      cmd: "load",
      loadSeq: presState.loadSeq,
      slide: payload,
      theme: resolvedThemeName(),
      format: activeFormat(),
      camGuide: false,
      presenter: currentPresenter(),
      liveLoop: true,
      sfxMuted: state.sfxMuted,
      sfxVolume: state.sfxVolume,
      fps: state.fps || 30,
      autoPlay: true,
      at: null,
    }, "*");
  }
}

function openLivePresenter() {
  if (!presEls.overlay || !state.data || !(state.data.slides || []).length) return;
  stopClock();
  if (els.stageFrame) els.stageFrame.style.visibility = "hidden";
  aliveEls.modal?.classList.add("hidden");
  presState.open = true;
  presState.index = state.activeIndex;
  presState.blackoutOn = false;
  presState.laserOn = false;
  presEls.blackout?.classList.add("hidden");
  presEls.laserDot?.classList.add("hidden");
  presEls.prompter?.classList.toggle("hidden", !presState.prompterOpen);
  presEls.overlay.classList.remove("hidden");
  resizePresenterFrame();

  if (!presEls.frame.getAttribute("src") || presEls.frame.getAttribute("src") === "about:blank") {
    presState.ready = false;
    presEls.frame.setAttribute("src", "../stage/stage.html?presenter=1");
  } else {
    presState.ready = true;
    loadPresenterSlide(presState.index);
  }
}

function closeLivePresenter() {
  if (!presState.open) return;
  stopPresenterPlayback();
  presState.open = false;
  presState.laserOn = false;
  presEls.laserDot?.classList.add("hidden");
  presEls.overlay?.classList.add("hidden");
  if (els.stageFrame) els.stageFrame.style.visibility = "";
  if (state.activeIndex !== presState.index) {
    state.activeIndex = presState.index;
    renderSlidesList();
    renderInspector();
    reloadStage(false, 0);
  }
}

presEls.frame?.addEventListener("load", () => {
  const src = presEls.frame.getAttribute("src") || "";
  if (!src || src === "about:blank") return;
  presState.ready = true;
  if (presState.open) loadPresenterSlide(presState.index);
});

window.addEventListener("message", (ev) => {
  if (!presEls.frame || ev.source !== presEls.frame.contentWindow) return;
  const msg = ev.data || {};
  if (msg.cmd === "loaded" && msg.info) {
    if (msg.loadSeq != null && msg.loadSeq !== presState.loadSeq) return;
    presState.duration = Math.max(4, Number(msg.info.duration) || presState.duration);
    if (presState.open) {
      // Stage iframe already started playing from 0 inside cmd:"load"; only sync presenter timer without re-triggering play(0)
      startPresenterPlayback(0, false);
    }
  }
});

window.addEventListener("resize", () => {
  if (presState.open) resizePresenterFrame();
});

presEls.overlay?.addEventListener("pointermove", (ev) => {
  if (!presState.laserOn || !presEls.laserDot) return;
  presEls.laserDot.style.transform = `translate3d(${ev.clientX}px, ${ev.clientY}px, 0)`;
});

window.addEventListener("keydown", (ev) => {
  if (!presState.open) return;
  if (ev.key === "Escape") {
    ev.preventDefault();
    closeLivePresenter();
  } else if (ev.key === "ArrowRight" || ev.key === "ArrowDown" || ev.key === "PageDown" || ev.key === "Enter") {
    ev.preventDefault();
    loadPresenterSlide(presState.index + 1);
  } else if (ev.key === "ArrowLeft" || ev.key === "ArrowUp" || ev.key === "PageUp") {
    ev.preventDefault();
    loadPresenterSlide(presState.index - 1);
  } else if (ev.key === " ") {
    ev.preventDefault();
    if (presState.playing) stopPresenterPlayback();
    else startPresenterPlayback();
  } else if (ev.key === "p" || ev.key === "P") {
    presState.prompterOpen = !presState.prompterOpen;
    presEls.prompter?.classList.toggle("hidden", !presState.prompterOpen);
  } else if (ev.key === "l" || ev.key === "L") {
    presState.laserOn = !presState.laserOn;
    presEls.laserDot?.classList.toggle("hidden", !presState.laserOn);
  } else if (ev.key === "b" || ev.key === "B") {
    presState.blackoutOn = !presState.blackoutOn;
    presEls.blackout?.classList.toggle("hidden", !presState.blackoutOn);
  }
});

els.btnOpenLivePresenter?.addEventListener("click", openLivePresenter);
aliveEls.btnLaunchPresenter?.addEventListener("click", openLivePresenter);
presEls.btnPrev?.addEventListener("click", () => loadPresenterSlide(presState.index - 1));
presEls.btnNext?.addEventListener("click", () => loadPresenterSlide(presState.index + 1));
presEls.btnPlay?.addEventListener("click", () => {
  if (presState.playing) stopPresenterPlayback();
  else startPresenterPlayback();
});
presEls.btnPrompter?.addEventListener("click", () => {
  presState.prompterOpen = !presState.prompterOpen;
  presEls.prompter?.classList.toggle("hidden", !presState.prompterOpen);
});
presEls.btnLaser?.addEventListener("click", () => {
  presState.laserOn = !presState.laserOn;
  presEls.laserDot?.classList.toggle("hidden", !presState.laserOn);
});
presEls.btnBlackout?.addEventListener("click", () => {
  presState.blackoutOn = !presState.blackoutOn;
  presEls.blackout?.classList.toggle("hidden", !presState.blackoutOn);
});
presEls.btnExit?.addEventListener("click", closeLivePresenter);

async function loadStarterAssets() {
  try {
    const resp = await fetch("/api/assets");
    const json = await resp.json();
    if (json && json.ok && Array.isArray(json.assets)) {
      state.starterAssets = json.assets;
    }
  } catch {
    state.starterAssets = [];
  }
}

applyLanguage(state.lang);
initSelectors();
resizeStage();
const initialProject = new URLSearchParams(window.location.search).get("project");
Promise.all([loadStarterAssets(), loadProjectsList(initialProject)])
  .then(() => {
    if (activeSlide()) renderInspector();
  })
  .catch((err) => setStatus("خطا در ارتباط با سرور محلی: " + err.message));
