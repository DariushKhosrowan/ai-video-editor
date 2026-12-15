import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { execFile } from "node:child_process";
import { promisify } from "node:util";

const execFileAsync = promisify(execFile);

export const RECORDING_EXTS = new Set([".webm", ".wav", ".mp4", ".mkv", ".ogg", ".m4a"]);
export const AUDIO_LIB_EXTS = new Set([".mp3", ".wav", ".m4a", ".ogg", ".flac", ".aac", ".webm"]);
export const EXPORT_FORMATS = new Set(["mp4", "webm", "wav"]);
export const MAX_RECORDING_BYTES = 250 * 1024 * 1024; // 250 MB

export const COLOR_GRADE_PRESETS = [
  { id: "none", label: "استاندارد (بدون فیلتر رنگ)", vf: "" },
  {
    id: "cinema-teal-orange",
    label: "🎬 سینمایی تیل و نارنجی (Teal & Orange)",
    vf: "colorbalance=rs=-0.06:gs=-0.02:bs=0.08:rm=0.05:gm=0.01:bm=-0.04:rh=0.06:gh=0.02:bh=-0.05,eq=contrast=1.08:saturation=1.14",
  },
  {
    id: "warm-studio",
    label: "🔥 استودیو گرم و طلایی (Warm Golden)",
    vf: "colorbalance=rs=0.05:gs=0.02:bs=-0.05:rm=0.06:gm=0.03:bm=-0.04,eq=contrast=1.04:saturation=1.10:gamma=1.02",
  },
  {
    id: "crisp-doc",
    label: "📽️ مستند شفاف و کنتراست بالا (Crisp Documentary)",
    vf: "unsharp=5:5:0.65:5:5:0.0,eq=contrast=1.12:saturation=0.94:brightness=-0.01",
  },
  {
    id: "vintage-film",
    label: "🎞️ فیلم کلاسیک نوستالژیک (Vintage Film)",
    vf: "colorbalance=rs=0.04:gs=0.03:bs=-0.06:rh=0.04:gh=0.04:bh=-0.05,eq=contrast=0.96:saturation=0.82:gamma=1.05",
  },
];

const COLOR_GRADE_MAP = new Map(COLOR_GRADE_PRESETS.map((p) => [p.id, p]));

export function buildColorGradeFilter(gradeId = "none") {
  const found = COLOR_GRADE_MAP.get(String(gradeId || "none"));
  return found ? found.vf : "";
}

/**
 * Logo watermark (bottom-right, semi-transparent). Same settings and maths as the Studio's
 * `khordegir finish --logo` (khordegir-studio/khordegir/watermark.py) and the same keys in <project>/studio-prefs.json:
 * logo (on/off), logoFile (inside the project), logoOpacity 0-1, logoSize = % of the video width, logoMargin = % of the width.
 */
export const LOGO_WATERMARK_DEFAULTS = Object.freeze({ enabled: true, opacity: 0.35, sizePct: 12, marginPct: 2.5 });
export const LOGO_EXTS = new Set([".png", ".webp", ".jpg", ".jpeg"]);

const clampNum = (v, def, lo, hi) => {
  const n = Number(v);
  return Number.isFinite(n) && v !== null && v !== "" ? Math.max(lo, Math.min(hi, n)) : def;
};

/** Merge studio-prefs.json logo keys with request overrides ({enabled, opacity, sizePct, marginPct}) into one spec. */
export function normalizeLogoWatermark(prefs = {}, overrides = {}) {
  const p = prefs && typeof prefs === "object" ? prefs : {};
  const o = overrides && typeof overrides === "object" ? overrides : {};
  const D = LOGO_WATERMARK_DEFAULTS;
  const pick = (ok, pk) => (o[ok] !== undefined ? o[ok] : p[pk]);
  const en = pick("enabled", "logo");
  return {
    enabled: en === undefined ? D.enabled : Boolean(en),
    opacity: +clampNum(pick("opacity", "logoOpacity"), D.opacity, 0, 1).toFixed(3),
    sizePct: +clampNum(pick("sizePct", "logoSize"), D.sizePct, 1, 50).toFixed(2),
    marginPct: +clampNum(pick("marginPct", "logoMargin"), D.marginPct, 0, 20).toFixed(2),
    logoFile: String(p.logoFile || "").trim(),
  };
}

/** filter_complex fragment: `inputLabel` + logo input `logoInputIdx` -> `outputLabel` (yuv420p), logo bottom-right. */
export function buildLogoWatermarkFilter({ inputLabel, logoInputIdx, outputLabel, width, opacity, sizePct, marginPct }) {
  const D = LOGO_WATERMARK_DEFAULTS;
  const W = Math.max(2, Number(width) || 1920);
  const op = clampNum(opacity, D.opacity, 0, 1);
  const lw = Math.max(2, Math.round((W * clampNum(sizePct, D.sizePct, 1, 50)) / 100 / 2) * 2);
  const m = Math.round((W * clampNum(marginPct, D.marginPct, 0, 20)) / 100);
  return `[${logoInputIdx}:v]format=rgba,scale=${lw}:-1:flags=lanczos,colorchannelmixer=aa=${op.toFixed(3)}[wmlogo];`
    + `${inputLabel}[wmlogo]overlay=W-w-${m}:H-h-${m}:format=auto,format=yuv420p${outputLabel}`;
}

export const VIDEO_TRANSITION_TYPES = new Set([
  "cut",
  "fade",
  "dissolve",
  "wipeleft",
  "wiperight",
  "slideup",
  "circleopen",
]);

export function safeResolveInside(baseDir, relParts) {
  const baseResolved = path.resolve(baseDir);
  const candidate = path.resolve(baseResolved, ...relParts);
  if (candidate !== baseResolved && !candidate.startsWith(baseResolved + path.sep)) {
    return null;
  }
  return candidate;
}

export function sanitizeSegmentId(raw) {
  const s = String(raw || "").trim().replace(/[^A-Za-z0-9_-]/g, "");
  return s.slice(0, 64) || null;
}

export function sanitizeMediaFilename(rawName, allowedExts = RECORDING_EXTS) {
  if (!rawName || rawName.includes("\x00") || rawName.includes("/") || rawName.includes("\\") || rawName.includes("..")) {
    return null;
  }
  const trimmed = String(rawName).trim();
  const ext = path.extname(trimmed).toLowerCase();
  if (!allowedExts.has(ext)) return null;
  let stem = path.basename(trimmed, path.extname(trimmed));
  stem = stem.replace(/[^A-Za-z0-9_.-]/g, "_").replace(/^[._-]+|[._-]+$/g, "");
  if (!stem) stem = "take";
  return `${stem.slice(0, 72)}${ext}`;
}

export function createTakeId(prefix = "take") {
  const rand = crypto.randomBytes(4).toString("hex");
  return `${prefix}_${Date.now().toString(36)}_${rand}`;
}

export function getRecordingsDir(projDir) {
  return safeResolveInside(projDir, ["recordings"]);
}

export function getExportsDir(projDir) {
  return safeResolveInside(projDir, ["exports"]);
}

export function getAudioLibDir(projDir) {
  return safeResolveInside(projDir, ["audio_lib"]);
}

export function getManifestPath(projDir) {
  const recDir = getRecordingsDir(projDir);
  return recDir ? safeResolveInside(recDir, ["manifest.json"]) : null;
}

export function defaultManifest() {
  return {
    version: 1,
    activeTakeBySlide: {},
    stitchConfig: {
      format: "mp4",
      crossfadeSec: 0.12,
      normalizeAudio: true,
      resolution: "1920x1080",
    },
    takes: [],
    exports: [],
    audioLibrary: [],
  };
}

function atomicWriteJson(target, data) {
  fs.mkdirSync(path.dirname(target), { recursive: true });
  const tmp = path.join(path.dirname(target), `.manifest.${process.pid}.${Date.now()}.tmp`);
  try {
    fs.writeFileSync(tmp, JSON.stringify(data, null, 2), "utf-8");
    fs.renameSync(tmp, target);
  } catch (err) {
    try {
      if (fs.existsSync(tmp)) fs.unlinkSync(tmp);
    } catch {
      // ignore cleanup errors
    }
    throw err;
  }
}

export function readRecordingManifest(projDir) {
  const manifestPath = getManifestPath(projDir);
  const base = defaultManifest();
  if (!manifestPath || !fs.existsSync(manifestPath)) return base;
  try {
    const raw = JSON.parse(fs.readFileSync(manifestPath, "utf-8"));
    if (!raw || typeof raw !== "object") return base;
    return {
      version: 1,
      activeTakeBySlide: raw.activeTakeBySlide && typeof raw.activeTakeBySlide === "object" ? raw.activeTakeBySlide : {},
      stitchConfig: { ...base.stitchConfig, ...(raw.stitchConfig && typeof raw.stitchConfig === "object" ? raw.stitchConfig : {}) },
      takes: Array.isArray(raw.takes) ? raw.takes : [],
      exports: Array.isArray(raw.exports) ? raw.exports : [],
      audioLibrary: Array.isArray(raw.audioLibrary) ? raw.audioLibrary : [],
    };
  } catch {
    return base;
  }
}

export function writeRecordingManifest(projDir, manifest) {
  const manifestPath = getManifestPath(projDir);
  if (!manifestPath) throw new Error("Invalid recordings directory");
  atomicWriteJson(manifestPath, manifest);
  return manifest;
}

export function computeEffectiveDuration(take) {
  if (!take) return 0;
  const rawDur = Math.max(0, Number(take.durationSec) || 0);
  const tIn = Math.max(0, Math.min(rawDur, Number(take.trimIn) || 0));
  const tOut = take.trimOut != null && Number(take.trimOut) > 0
    ? Math.max(tIn, Math.min(rawDur, Number(take.trimOut)))
    : rawDur;
  return +Math.max(0, tOut - tIn).toFixed(3);
}

export function hydrateManifest(manifest, projSlug, projDir = null) {
  const base = manifest && typeof manifest === "object" ? manifest : defaultManifest();
  const slug = encodeURIComponent(String(projSlug || ""));
  const recDir = projDir ? getRecordingsDir(projDir) : null;
  const expDir = projDir ? getExportsDir(projDir) : null;
  const audioLibDir = projDir ? getAudioLibDir(projDir) : null;

  const rawTakes = Array.isArray(base.takes) ? base.takes : [];
  const takes = rawTakes
    .filter((t) => {
      if (!recDir) return true;
      const safe = sanitizeMediaFilename(t?.filename);
      const p = safe ? safeResolveInside(recDir, [safe]) : null;
      return Boolean(p && fs.existsSync(p));
    })
    .map((t) => ({
      ...t,
      effectiveSec: computeEffectiveDuration(t),
      mediaUrl: `/api/projects/${slug}/recordings/media/${encodeURIComponent(t.filename)}`,
      hasMix: Boolean(t.hasMix && t.rawFilename),
    }));

  const rawExports = Array.isArray(base.exports) ? base.exports : [];
  const exportsList = rawExports
    .filter((ex) => {
      if (!expDir) return true;
      const safe = sanitizeMediaFilename(ex?.filename);
      const p = safe ? safeResolveInside(expDir, [safe]) : null;
      return Boolean(p && fs.existsSync(p));
    })
    .map((ex) => ({
      ...ex,
      url: `/api/projects/${slug}/exports/${encodeURIComponent(ex.filename)}`,
    }));

  const rawAudioLib = Array.isArray(base.audioLibrary) ? base.audioLibrary : [];
  const audioLibrary = rawAudioLib
    .filter((a) => {
      if (!audioLibDir) return true;
      const safe = sanitizeMediaFilename(a?.filename, AUDIO_LIB_EXTS);
      const p = safe ? safeResolveInside(audioLibDir, [safe]) : null;
      return Boolean(p && fs.existsSync(p));
    })
    .map((a) => ({
      ...a,
      mediaUrl: `/api/projects/${slug}/audio-lib/media/${encodeURIComponent(a.filename)}`,
    }));

  return {
    version: 1,
    activeTakeBySlide: base.activeTakeBySlide && typeof base.activeTakeBySlide === "object" ? base.activeTakeBySlide : {},
    stitchConfig: base.stitchConfig || defaultManifest().stitchConfig,
    takes,
    exports: exportsList,
    audioLibrary,
  };
}

/**
 * Downsamples PCM float32 mono samples into `bucketCount` peak amplitudes normalized in [0, 1].
 * Deterministic, fast, and safe for empty/short buffers.
 */
export function downsampleWaveformPeaks(samples, bucketCount = 120) {
  const count = Math.max(8, Math.min(480, Math.round(Number(bucketCount) || 120)));
  if (!samples || !samples.length) {
    return new Array(count).fill(0);
  }
  const len = samples.length;
  const rawPeaks = new Float64Array(count);
  let globalMax = 0;
  for (let b = 0; b < count; b += 1) {
    const start = Math.floor((b * len) / count);
    const end = Math.max(start + 1, Math.floor(((b + 1) * len) / count));
    let peak = 0;
    for (let i = start; i < end && i < len; i += 1) {
      const v = Math.abs(Number(samples[i]) || 0);
      if (v > peak) peak = v;
    }
    rawPeaks[b] = peak;
    if (peak > globalMax) globalMax = peak;
  }
  const norm = globalMax > 0.002 ? globalMax : 1;
  const out = new Array(count);
  for (let b = 0; b < count; b += 1) {
    out[b] = +Math.min(1, rawPeaks[b] / norm).toFixed(3);
  }
  return out;
}

/**
 * Plans the exact timeline segments for a Punch-In / Live Timeline Insert / Mistake Repair splice.
 * - mode === "insert_at_playhead": keeps [0 .. startSec] of original + [replacement] + [startSec .. origDur] (ideal for recording & inserting a new sentence right at the playhead without losing what comes after)
 * - mode === "replace_range": keeps [0 .. startSec] + [replacement] + [endSec .. origDur] (ideal when fixing a mid-sentence mistake in [In .. Out])
 * - mode === "from_cursor": keeps [0 .. startSec] of original + [replacement] (ideal when you misspoke near the end or want to continue cleanly)
 */
export function buildPunchInSplitPlan({
  origDurationSec,
  punchStartSec,
  punchEndSec = null,
  replaceDurationSec,
  mode = "from_cursor",
  crossfadeSec = 0.045,
}) {
  const origDur = Math.max(0.05, Number(origDurationSec) || 0.05);
  const repDur = Math.max(0.05, Number(replaceDurationSec) || 0.05);
  const start = Math.max(0, Math.min(origDur, Number(punchStartSec) || 0));
  const cleanMode = mode === "insert_at_playhead"
    ? "insert_at_playhead"
    : mode === "replace_range"
      ? "replace_range"
      : "from_cursor";
  const end = cleanMode === "insert_at_playhead"
    ? start
    : (punchEndSec != null && Number.isFinite(Number(punchEndSec))
      ? Math.max(start, Math.min(origDur, Number(punchEndSec)))
      : origDur);

  const segments = [];
  if (start >= 0.08) {
    segments.push({ source: "original", startSec: 0, endSec: +start.toFixed(3), durationSec: +start.toFixed(3) });
  }
  segments.push({ source: "replacement", startSec: 0, endSec: +repDur.toFixed(3), durationSec: +repDur.toFixed(3) });

  if ((cleanMode === "replace_range" || cleanMode === "insert_at_playhead") && origDur - end >= 0.08) {
    segments.push({
      source: "original",
      startSec: +end.toFixed(3),
      endSec: +origDur.toFixed(3),
      durationSec: +(origDur - end).toFixed(3),
    });
  }

  const minSegDur = Math.min(...segments.map((s) => s.durationSec));
  const safeXf = segments.length > 1
    ? +Math.max(0, Math.min(Number(crossfadeSec) || 0, minSegDur * 0.35, 0.25)).toFixed(3)
    : 0;
  const totalEstimatedSec = +Math.max(
    0.05,
    segments.reduce((acc, s) => acc + s.durationSec, 0) - safeXf * Math.max(0, segments.length - 1),
  ).toFixed(3);

  return {
    mode: cleanMode,
    segments,
    crossfadeSec: safeXf,
    totalEstimatedSec,
  };
}

/**
 * Selects ordered stitch segments from manifest takes + slide order.
 */
export function buildStitchPlan(manifest, slides = [], options = {}) {
  const slideIds = Array.isArray(options.takeIds) && options.takeIds.length
    ? options.takeIds
    : null;

  const takeById = new Map((manifest.takes || []).map((t) => [t.id, t]));
  const selectedTakes = [];

  if (slideIds) {
    for (const id of slideIds) {
      const t = takeById.get(id);
      if (t) selectedTakes.push(t);
    }
  } else {
    const totalSlides = Math.max(
      slides.length,
      ...((manifest.takes || []).map((t) => Number(t.slideIndex) + 1).concat([0])),
    );
    for (let sIdx = 0; sIdx < totalSlides; sIdx += 1) {
      const activeId = manifest.activeTakeBySlide ? manifest.activeTakeBySlide[String(sIdx)] : null;
      let chosen = activeId ? takeById.get(activeId) : null;
      if (!chosen) {
        const candidates = (manifest.takes || []).filter((t) => Number(t.slideIndex) === sIdx);
        chosen = candidates.find((t) => t.approved) || candidates[candidates.length - 1] || null;
      }
      if (chosen) selectedTakes.push(chosen);
    }
  }

  const slideArr = Array.isArray(slides) ? slides : [];
  const segments = selectedTakes.map((t) => {
    const rawDur = Math.max(0.05, Number(t.durationSec) || 0.05);
    const trimIn = Math.max(0, Math.min(rawDur - 0.05, Number(t.trimIn) || 0));
    const trimOut = t.trimOut != null && Number(t.trimOut) > trimIn
      ? Math.max(trimIn + 0.05, Math.min(rawDur, Number(t.trimOut)))
      : rawDur;
    const effectiveSec = +(trimOut - trimIn).toFixed(3);
    const sIdx = Number(t.slideIndex) || 0;
    const slideObj = slideArr[sIdx] || null;
    const layout = String(slideObj?.layout || (slideObj?.template === "cam" ? "CAM" : "SLIDE")).toUpperCase();
    return {
      takeId: t.id,
      slideIndex: sIdx,
      layout,
      filename: t.filename,
      hasAudio: t.hasAudio !== false,
      hasVideo: Boolean(t.hasVideo),
      trimIn: +trimIn.toFixed(3),
      trimOut: +trimOut.toFixed(3),
      effectiveSec,
    };
  });

  const requestedXf = Math.max(0, Math.min(0.5, Number(options.crossfadeSec ?? manifest.stitchConfig?.crossfadeSec ?? 0.12)));
  const totalSec = +segments.reduce((sum, s) => sum + s.effectiveSec, 0).toFixed(3);

  return {
    segments,
    crossfadeSec: requestedXf,
    totalEstimatedSec: totalSec,
  };
}

export function parseResolution(resStr = "1920x1080") {
  const m = String(resStr || "").match(/^(\d{3,4})x(\d{3,4})$/);
  if (!m) return { width: 1920, height: 1080 };
  const w = Math.max(320, Math.min(3840, Number(m[1])));
  const h = Math.max(320, Math.min(3840, Number(m[2])));
  return { width: w - (w % 2), height: h - (h % 2) };
}

/**
 * Pure builder for FFmpeg argument array to splice punch-in / live-insert segments together cleanly
 * with constant-power quarter-sine crossfades and optional automatic voice-level matching.
 */
export function buildPunchInFfmpegArgs({
  origFile,
  originalFile,
  replaceFile,
  patchFile,
  outputFile,
  plan,
  includeVideo = false,
  hasAudio = true,
  width = 1280,
  height = 720,
  matchVoiceLevel = true,
}) {
  const args = ["-y", "-i", origFile || originalFile, "-i", replaceFile || patchFile];
  const segs = plan.segments;
  const filterParts = [];
  const concatInputs = [];

  segs.forEach((seg, idx) => {
    const inIdx = seg.source === "original" ? 0 : 1;
    const dur = Math.max(0.04, seg.endSec - seg.startSec);
    if (includeVideo) {
      filterParts.push(
        `[${inIdx}:v]trim=start=${seg.startSec.toFixed(3)}:end=${seg.endSec.toFixed(3)},setpts=PTS-STARTPTS,scale=${width}:${height}:force_original_aspect_ratio=decrease,pad=${width}:${height}:(ow-iw)/2:(oh-ih)/2:color=#0B0E14,fps=30,format=yuv420p[v${idx}]`,
      );
      concatInputs.push(`[v${idx}]`);
    }
    if (hasAudio) {
      let aChain = `[${inIdx}:a]atrim=start=${seg.startSec.toFixed(3)}:end=${seg.endSec.toFixed(3)},asetpts=PTS-STARTPTS`;
      if (matchVoiceLevel && dur >= 0.25) {
        aChain += `,highpass=f=78,dynaudnorm=f=120:g=7:p=0.90:m=3.0`;
      }
      aChain += `,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[a${idx}]`;
      filterParts.push(aChain);
      concatInputs.push(`[a${idx}]`);
    }
  });

  if (includeVideo && hasAudio) {
    filterParts.push(`${concatInputs.join("")}concat=n=${segs.length}:v=1:a=1[outv][outa]`);
    args.push("-filter_complex", filterParts.join(";"), "-map", "[outv]", "-map", "[outa]");
    args.push("-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", outputFile);
  } else if (includeVideo) {
    filterParts.push(`${concatInputs.join("")}concat=n=${segs.length}:v=1:a=0[outv]`);
    args.push("-filter_complex", filterParts.join(";"), "-map", "[outv]");
    args.push("-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-movflags", "+faststart", outputFile);
  } else {
    if (segs.length === 1) {
      filterParts.push("[a0]acopy[outa]");
    } else if (plan.crossfadeSec > 0.005) {
      let curLabel = "[a0]";
      for (let i = 1; i < segs.length; i += 1) {
        const nextLabel = i === segs.length - 1 ? "[outa]" : `[ax${i}]`;
        filterParts.push(`${curLabel}[a${i}]acrossfade=d=${plan.crossfadeSec.toFixed(3)}:c1=qsin:c2=qsin${nextLabel}`);
        curLabel = nextLabel;
      }
    } else {
      filterParts.push(`${concatInputs.join("")}concat=n=${segs.length}:v=0:a=1[outa]`);
    }
    args.push("-filter_complex", filterParts.join(";"), "-map", "[outa]");
    if (outputFile.endsWith(".wav")) {
      args.push("-c:a", "pcm_s16le", outputFile);
    } else {
      args.push("-c:a", "libopus", "-b:a", "128k", outputFile);
    }
  }
  return args;
}

export const DUCKING_PROFILES = {
  smooth_podcast: { attack: 24, release: 820, knee: 4 },
  fast_youtube: { attack: 14, release: 520, knee: 3.5 },
  cinematic_slow: { attack: 45, release: 1150, knee: 5 },
};

/**
 * Pure builder for FFmpeg final multi-slide studio stitch & export.
 * Zero external editor needed:
 * - Animated Khordegir slides (renderedSlidePath) + optional SCAM Webcam Picture-in-Picture
 * - Video transitions (fade / cut)
 * - Studio Voice Polish filter preset (Voice-First EBU R128 normalization)
 * - Project-wide BGM track with Vocal-Pocket EQ Carving (1850Hz), Fade-In, Fade-Out & Fast-Attack/Smooth-Release Sidechain Voice Ducking
 * - Persian/English ASS subtitle burn-in
 * - Optional logo watermark, bottom-right (logoWatermark: { filePath, opacity, sizePct, marginPct })
 */
export function buildStitchExportFfmpegArgs({
  segmentFiles,
  outputFile,
  format = "mp4",
  resolution = "1920x1080",
  crossfadeSec = 0.12,
  normalizeAudio = true,
  cameraMode = "auto",
  voicePolishFilter = "",
  globalBgm = null,
  subtitleFilter = "",
  videoTransition = "cut",
  colorGrade = "none",
  pacingMultiplier = 1.0,
  logoWatermark = null,
}) {
  const { width, height } = parseResolution(resolution);
  const outFmt = EXPORT_FORMATS.has(format) ? format : "mp4";
  const wantVideo = outFmt !== "wav";
  const speedMul = Math.max(0.75, Math.min(1.5, Number(pacingMultiplier) || 1.0));
  const hasSpeedChange = Math.abs(speedMul - 1.0) >= 0.015;
  const args = ["-y"];

  // Base take media inputs (0 .. N-1)
  segmentFiles.forEach((seg) => {
    args.push("-i", seg.filePath);
  });

  let nextIdx = segmentFiles.length;
  const slideInputIndices = segmentFiles.map((seg) => {
    if (wantVideo && seg.renderedSlidePath) {
      args.push("-i", seg.renderedSlidePath);
      const idx = nextIdx;
      nextIdx += 1;
      return idx;
    }
    return -1;
  });

  let bgmInputIdx = -1;
  if (globalBgm && globalBgm.filePath) {
    args.push("-stream_loop", "-1", "-i", globalBgm.filePath);
    bgmInputIdx = nextIdx;
    nextIdx += 1;
  }

  let logoInputIdx = -1;
  if (wantVideo && logoWatermark && logoWatermark.filePath) {
    args.push("-i", logoWatermark.filePath); // a still image: overlay repeats it for the whole video
    logoInputIdx = nextIdx;
    nextIdx += 1;
  }

  const filterParts = [];
  const fade = Math.max(0, Math.min(0.45, Number(crossfadeSec) || 0));
  let totalDur = 0;

  segmentFiles.forEach((seg, i) => {
    const rawSegDur = Math.max(0.08, seg.effectiveSec);
    const dur = +(rawSegDur / speedMul).toFixed(3);
    totalDur += dur;
    const sIn = slideInputIndices[i];
    const hasSlide = sIn >= 0;
    const camMode = String(cameraMode || "auto");
    const layout = String(seg.layout || "SLIDE").toUpperCase();
    const vPtsExpr = hasSpeedChange ? `(PTS-STARTPTS)/${speedMul.toFixed(3)}` : "PTS-STARTPTS";

    if (wantVideo) {
      const useCamOnly = seg.hasVideo && (camMode === "cam_only" || (!hasSlide && camMode !== "slide_only") || (camMode === "auto" && layout === "CAM"));
      const usePip = seg.hasVideo && hasSlide && !useCamOnly && (camMode === "pip" || (camMode === "auto" && layout === "SCAM"));

      if (useCamOnly) {
        filterParts.push(
          `[${i}:v]trim=start=${seg.trimIn.toFixed(3)}:end=${seg.trimOut.toFixed(3)},setpts=${vPtsExpr},scale=${width}:${height}:force_original_aspect_ratio=decrease,pad=${width}:${height}:(ow-iw)/2:(oh-ih)/2:color=#0B0E14,fps=30,format=yuv420p,setsar=1[v${i}]`,
        );
      } else if (hasSlide && usePip) {
        const isPortraitOut = height > width + 40;
        const pipRatio = isPortraitOut ? 0.44 : 0.27;
        const pipW = Math.max(180, Math.round(width * pipRatio) - (Math.round(width * pipRatio) % 2));
        const pipMargin = Math.max(24, Math.round(width * 0.028));
        const overlayPos = isPortraitOut
          ? `(W-w)/2:H-h-${Math.max(36, Math.round(height * 0.025))}`
          : `${pipMargin}:H-h-${pipMargin}`;
        filterParts.push(
          `[${sIn}:v]trim=start=0:end=${rawSegDur.toFixed(3)},setpts=${vPtsExpr},scale=${width}:${height}:force_original_aspect_ratio=decrease,pad=${width}:${height}:(ow-iw)/2:(oh-ih)/2:color=#0B0E14,fps=30,format=yuv420p,setsar=1[vs${i}]`,
        );
        filterParts.push(
          `[${i}:v]trim=start=${seg.trimIn.toFixed(3)}:end=${seg.trimOut.toFixed(3)},setpts=${vPtsExpr},scale=${pipW}:-2,fps=30,format=yuv420p,setsar=1[vc${i}]`,
        );
        filterParts.push(
          `[vs${i}][vc${i}]overlay=${overlayPos}:shortest=1[v${i}]`,
        );
      } else if (hasSlide) {
        filterParts.push(
          `[${sIn}:v]trim=start=0:end=${rawSegDur.toFixed(3)},setpts=${vPtsExpr},scale=${width}:${height}:force_original_aspect_ratio=decrease,pad=${width}:${height}:(ow-iw)/2:(oh-ih)/2:color=#0B0E14,fps=30,format=yuv420p,setsar=1[v${i}]`,
        );
      } else if (seg.hasVideo) {
        filterParts.push(
          `[${i}:v]trim=start=${seg.trimIn.toFixed(3)}:end=${seg.trimOut.toFixed(3)},setpts=${vPtsExpr},scale=${width}:${height}:force_original_aspect_ratio=decrease,pad=${width}:${height}:(ow-iw)/2:(oh-ih)/2:color=#0B0E14,fps=30,format=yuv420p,setsar=1[v${i}]`,
        );
      } else {
        filterParts.push(
          `color=c=#0B0E14:s=${width}x${height}:r=30:d=${dur.toFixed(3)},format=yuv420p,setsar=1[v${i}]`,
        );
      }
    }

    if (seg.hasAudio) {
      let aChain = `[${i}:a]atrim=start=${seg.trimIn.toFixed(3)}:end=${seg.trimOut.toFixed(3)},asetpts=PTS-STARTPTS`;
      if (hasSpeedChange) {
        aChain += `,atempo=${speedMul.toFixed(3)}`;
      }
      aChain += `,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo`;
      if (fade > 0.01 && dur > fade * 2.5) {
        const fadeOutStart = Math.max(0, dur - fade).toFixed(3);
        aChain += `,afade=t=in:st=0:d=${fade.toFixed(3)},afade=t=out:st=${fadeOutStart}:d=${fade.toFixed(3)}`;
      }
      filterParts.push(`${aChain}[a${i}]`);
    } else {
      filterParts.push(`anullsrc=r=48000:cl=stereo:d=${dur.toFixed(3)}[a${i}]`);
    }
  });

  if (wantVideo) {
    const cleanTrans = VIDEO_TRANSITION_TYPES.has(String(videoTransition || "cut"))
      ? String(videoTransition || "cut")
      : "cut";
    const useVideoXfade = cleanTrans !== "cut"
      && segmentFiles.length > 1
      && segmentFiles.every((s) => (s.effectiveSec / speedMul) >= 0.9);
    if (useVideoXfade) {
      const xfDur = Math.min(0.35, fade > 0.05 ? fade : 0.28);
      let curV = "[v0]";
      let offset = (segmentFiles[0].effectiveSec / speedMul) - xfDur;
      for (let i = 1; i < segmentFiles.length; i += 1) {
        const outLbl = i === segmentFiles.length - 1 ? "[vcat]" : `[vxf${i}]`;
        filterParts.push(`${curV}[v${i}]xfade=transition=${cleanTrans}:duration=${xfDur.toFixed(3)}:offset=${Math.max(0, offset).toFixed(3)}${outLbl}`);
        curV = outLbl;
        offset += Math.max(0.2, (segmentFiles[i].effectiveSec / speedMul) - xfDur);
      }
    } else {
      const vOnly = segmentFiles.map((_, i) => `[v${i}]`).join("");
      filterParts.push(`${vOnly}concat=n=${segmentFiles.length}:v=1:a=0[vcat]`);
    }
  }

  const audioInputs = segmentFiles.map((_, i) => `[a${i}]`).join("");
  filterParts.push(`${audioInputs}concat=n=${segmentFiles.length}:v=0:a=1[acat]`);

  // Studio Voice Polish & Voice-First Loudness Normalization
  const cleanPolish = String(voicePolishFilter || "").trim().replace(/^,+|,+$/g, "");
  let voiceReadyLabel = "[acat]";
  let voiceAlreadyNormalized = false;
  if (cleanPolish) {
    let vChain = cleanPolish;
    if (normalizeAudio && !vChain.includes("loudnorm")) {
      vChain += ",alimiter=limit=0.95,loudnorm=I=-16:TP=-1.5:LRA=11";
    }
    voiceAlreadyNormalized = vChain.includes("loudnorm");
    filterParts.push(`[acat]${vChain},aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[apolish]`);
    voiceReadyLabel = "[apolish]";
  } else if (normalizeAudio && bgmInputIdx >= 0) {
    // Normalize speaker voice BEFORE mixing BGM so background music never pulls down speaker volume
    filterParts.push(`[acat]alimiter=limit=0.95,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[apolish]`);
    voiceReadyLabel = "[apolish]";
    voiceAlreadyNormalized = true;
  }

  // Optional Global Project BGM with Vocal-Pocket EQ Carving (1850Hz), Custom Timeline Range, Smooth Fade In/Out + Broadcast Sidechain Ducking
  let mixedAudioLabel = voiceReadyLabel;
  if (bgmInputIdx >= 0) {
    const safeTotal = Math.max(0.2, totalDur);
    const tlStart = Math.max(0, Math.min(safeTotal - 0.1, Number(globalBgm.timelineStartSec ?? 0) || 0));
    const rawTlEnd = Number(globalBgm.timelineEndSec);
    const tlEnd = Number.isFinite(rawTlEnd) && rawTlEnd > tlStart + 0.1
      ? Math.min(safeTotal, rawTlEnd)
      : safeTotal;
    const clipDur = Math.max(0.15, +(tlEnd - tlStart).toFixed(3));
    const srcOffset = Math.max(0, Number(globalBgm.sourceOffsetSec ?? 0) || 0);
    const bVol = Math.max(0.02, Math.min(1.2, Number(globalBgm.volume ?? 0.20)));
    const bFadeIn = Math.min(clipDur * 0.48, Math.max(0, Number(globalBgm.fadeInSec ?? 1.5)));
    const bFadeOut = Math.min(clipDur * 0.48, Math.max(0, Number(globalBgm.fadeOutSec ?? 1.8)));
    const duckAmt = Math.max(0, Math.min(0.95, Number(globalBgm.ducking ?? 0.65)));
    const vocalCarveDb = Math.max(-9, Math.min(0, Number(globalBgm.vocalCarveDb ?? -4.5)));
    const duckProfileKey = String(globalBgm.duckProfile || "smooth_podcast");
    const duckProf = DUCKING_PROFILES[duckProfileKey] || DUCKING_PROFILES.smooth_podcast;

    let bChain = `[${bgmInputIdx}:a]atrim=start=${srcOffset.toFixed(3)}:end=${(srcOffset + clipDur).toFixed(3)},asetpts=PTS-STARTPTS,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,highpass=f=65,lowpass=f=12500`;
    if (vocalCarveDb <= -0.5) {
      bChain += `,equalizer=f=1850:t=q:w=1.15:g=${vocalCarveDb.toFixed(1)}`;
    }
    bChain += `,volume=${bVol.toFixed(3)}`;
    if (bFadeIn > 0.02) bChain += `,afade=t=in:st=0:d=${bFadeIn.toFixed(3)}:curve=qsin`;
    if (bFadeOut > 0.02) bChain += `,afade=t=out:st=${Math.max(0, clipDur - bFadeOut).toFixed(3)}:d=${bFadeOut.toFixed(3)}:curve=qsin`;
    const delayMs = Math.round(tlStart * 1000);
    if (delayMs > 0) {
      bChain += `,adelay=${delayMs}|${delayMs}`;
    }
    bChain += `,apad=whole_dur=${safeTotal.toFixed(3)},atrim=0:${safeTotal.toFixed(3)}[gbgm_raw]`;
    filterParts.push(bChain);

    if (duckAmt >= 0.08) {
      const ratio = +(1.8 + duckAmt * 7.2).toFixed(2);
      const thresh = +(0.038 - duckAmt * 0.024).toFixed(4);
      filterParts.push(`${voiceReadyLabel}asplit=2[gvoice_mix][gvoice_sc]`);
      filterParts.push(`[gbgm_raw][gvoice_sc]sidechaincompress=threshold=${thresh}:ratio=${ratio}:attack=${duckProf.attack}:release=${duckProf.release}:knee=${duckProf.knee}:makeup=1[gbgm_duck]`);
      filterParts.push(`[gvoice_mix][gbgm_duck]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[amix_bgm]`);
    } else {
      filterParts.push(`${voiceReadyLabel}[gbgm_raw]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[amix_bgm]`);
    }
    mixedAudioLabel = "[amix_bgm]";
  }

  let finalAudioLabel = mixedAudioLabel;
  if (normalizeAudio && !voiceAlreadyNormalized) {
    filterParts.push(`${mixedAudioLabel}alimiter=limit=0.95,loudnorm=I=-16:TP=-1.5:LRA=11[anorm]`);
    finalAudioLabel = "[anorm]";
  } else if (bgmInputIdx >= 0 || voiceAlreadyNormalized) {
    filterParts.push(`${mixedAudioLabel}alimiter=limit=0.96:attack=5:release=60[anorm]`);
    finalAudioLabel = "[anorm]";
  }

  // Optional DaVinci-style Cinema Color Grading + ASS Subtitle burn-in on final video
  let finalVideoLabel = "[vcat]";
  if (wantVideo) {
    const gradeFilter = buildColorGradeFilter(colorGrade);
    const cleanSubFilter = String(subtitleFilter || "").trim();
    const postVideoFilters = [gradeFilter, cleanSubFilter].filter(Boolean);
    if (postVideoFilters.length) {
      filterParts.push(`[vcat]${postVideoFilters.join(",")},format=yuv420p[vpost]`);
      finalVideoLabel = "[vpost]";
    }
    if (logoInputIdx >= 0) {
      filterParts.push(buildLogoWatermarkFilter({ ...logoWatermark, inputLabel: finalVideoLabel, logoInputIdx, outputLabel: "[vlogo]", width }));
      finalVideoLabel = "[vlogo]";
    }
  }

  args.push("-filter_complex", filterParts.join(";"));
  if (wantVideo) args.push("-map", finalVideoLabel);
  args.push("-map", finalAudioLabel);

  if (outFmt === "wav") {
    args.push("-c:a", "pcm_s16le", outputFile);
  } else if (outFmt === "webm") {
    args.push("-c:v", "libvpx", "-b:v", "2800k", "-deadline", "realtime", "-cpu-used", "4", "-c:a", "libopus", "-b:a", "128k", outputFile);
  } else {
    args.push("-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", outputFile);
  }

  return args;
}

export async function probeMediaFile(filePath, durationHintSec = 0) {
  const args = [
    "-v", "error",
    "-show_entries", "format=duration:stream=codec_type,width,height",
    "-of", "json",
    filePath,
  ];
  let durationSec = 0;
  let hasVideo = false;
  let hasAudio = false;
  let width = 0;
  let height = 0;

  try {
    const { stdout } = await execFileAsync("ffprobe", args, { timeout: 20000, maxBuffer: 4 * 1024 * 1024 });
    const parsed = JSON.parse(stdout || "{}");
    const streams = Array.isArray(parsed.streams) ? parsed.streams : [];
    const videoStream = streams.find((s) => s.codec_type === "video");
    const audioStream = streams.find((s) => s.codec_type === "audio");
    durationSec = Math.max(0, Number(parsed.format?.duration) || 0);
    hasVideo = Boolean(videoStream);
    hasAudio = Boolean(audioStream);
    width = videoStream ? Number(videoStream.width) || 0 : 0;
    height = videoStream ? Number(videoStream.height) || 0 : 0;
  } catch {
    // fallback below
  }

  // Browser MediaRecorder .webm blobs often omit duration metadata in EBML header; measure real duration via ffmpeg
  if (durationSec <= 0.05) {
    try {
      const { stderr } = await execFileAsync("ffmpeg", ["-i", filePath, "-f", "null", "-"], {
        timeout: 20000,
        maxBuffer: 4 * 1024 * 1024,
      });
      const matches = [...String(stderr || "").matchAll(/time=(\d+):(\d+):(\d+(?:\.\d+)?)/g)];
      if (matches.length) {
        const last = matches[matches.length - 1];
        const parsedSec = Number(last[1]) * 3600 + Number(last[2]) * 60 + Number(last[3]);
        if (Number.isFinite(parsedSec) && parsedSec > 0) durationSec = parsedSec;
      }
    } catch {
      // fallback to hint
    }
  }
  if (durationSec <= 0 && Number(durationHintSec) > 0) {
    durationSec = Number(durationHintSec);
  }

  return {
    durationSec: +durationSec.toFixed(3),
    hasVideo,
    hasAudio,
    width,
    height,
  };
}

export async function extractWaveformPeaks(filePath, bucketCount = 120) {
  try {
    const args = [
      "-v", "error",
      "-i", filePath,
      "-vn",
      "-ac", "1",
      "-ar", "4000",
      "-f", "f32le",
      "pipe:1",
    ];
    const { stdout } = await execFileAsync("ffmpeg", args, {
      encoding: "buffer",
      timeout: 25000,
      maxBuffer: 32 * 1024 * 1024,
    });
    if (!stdout || stdout.length < 4) return new Array(bucketCount).fill(0);
    const floats = new Float32Array(stdout.buffer, stdout.byteOffset, Math.floor(stdout.byteLength / 4));
    return downsampleWaveformPeaks(floats, bucketCount);
  } catch {
    return new Array(bucketCount).fill(0);
  }
}

export async function runFfmpeg(args, timeoutMs = 180000) {
  await execFileAsync("ffmpeg", args, { timeout: timeoutMs, maxBuffer: 12 * 1024 * 1024 });
}
