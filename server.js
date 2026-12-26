import express from "express";
import fs from "node:fs";
import http from "node:http";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import yaml from "js-yaml";
import {
  IMAGE_EXTS,
  Project,
  findProjectYaml,
  listThemeNames,
  loadTemplateRegistry,
} from "./lib/project.js";
import { browserReady, findImage } from "./lib/imageResolve.js";
import {
  buildProjectExportBundle,
  generateBaseProjectTemplate,
  validateAndNormalizeProjectImport,
} from "./lib/projectImporter.js";
import {
  VALID_OS,
  exportObsPackage,
  stepsForObs,
} from "./lib/obsExport.js";
import { attachLiveHub } from "./lib/liveHub.js";
import { convertDeckToPhotoBeats } from "./lib/beatSplitter.js";
import {
  AUDIO_LIB_EXTS,
  EXPORT_FORMATS,
  LOGO_EXTS,
  MAX_RECORDING_BYTES,
  RECORDING_EXTS,
  VIDEO_TRANSITION_TYPES,
  buildPunchInFfmpegArgs,
  buildPunchInSplitPlan,
  buildStitchExportFfmpegArgs,
  buildStitchPlan,
  computeEffectiveDuration,
  createTakeId,
  extractWaveformPeaks,
  getAudioLibDir,
  getExportsDir,
  getRecordingsDir,
  hydrateManifest,
  normalizeLogoWatermark,
  parseResolution,
  probeMediaFile,
  readRecordingManifest,
  runFfmpeg,
  sanitizeMediaFilename,
  sanitizeSegmentId,
  writeRecordingManifest,
} from "./lib/recordingStudio.js";
import {
  BUILTIN_BGM_TRACKS,
  ensureBuiltinAudioFile,
} from "./lib/audioSynth.js";
import {
  buildNleMixFfmpegArgs,
  normalizeTimelineForTake,
} from "./lib/nleTimeline.js";
import {
  analyzeAudioTelemetry,
  buildJumpCutVoiceClips,
  buildVoicePolishFilter,
  detectSpeechSegments,
} from "./lib/audioEnhance.js";
import {
  buildAssSubtitleFilter,
  buildProjectCaptions,
  formatAss,
  formatSrt,
} from "./lib/captionsBuilder.js";
import {
  createStageRenderSession,
  resolveSlideAspectFormat,
} from "./lib/stageRenderer.js";
import {
  analyzeProjectIntelligence,
  autoOptimizeProjectDeck,
  buildYouTubeChaptersAndMetadata,
  smartAutoDirectScript,
} from "./lib/smartStudioAlgorithms.js";
import {
  buildPdfFromJpegBuffers,
} from "./lib/pdfExporter.js";
import {
  expandDeckWithAiImages,
  extractVisualConcepts,
  generateSlideAiImages,
} from "./lib/aiImageGenerator.js";
import {
  VISUAL_STYLE_PRESETS,
  buildFullPhotoGuideMarkdown,
  buildMasterPrompt,
  buildTemplateCodeSpec,
  extractDeckPhotoItems,
  extractYamlFromAiResponse,
  groupPhotoPrompts,
  normalizeAiDeckData,
} from "./lib/aiMasterPrompt.js";

import { readDraft, writeDraft, clearDraft } from "./lib/editorDraft.js";
import { hashText } from "./khordegir-studio/khordegir/editor/autosave.js";

const BUILTIN_AUDIO_CACHE_DIR = path.join(os.tmpdir(), "khordegir-synth-audio");

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PORT = Number(process.env.PORT) || 3000;
const HOST = process.env.HOST || "0.0.0.0";
const PKG_ROOT = path.resolve(process.env.PKG_ROOT || path.join(__dirname, "khordegir-studio", "khordegir"));
const VIDEOS_ROOT = path.resolve(process.env.VIDEOS_ROOT || path.join(__dirname, "khordegir-studio", "videos"));

const STATIC_DIRS = ["editor", "stage", "templates", "themes", "vendor", "fonts", "assets"];
const STATIC_ALIASES = { obs: "obs_console", "obs-stage": "obs_stage" };
const MAX_IMAGE_BYTES = 50 * 1024 * 1024;

const STARTER_ASSETS_META = [
  { filename: "world-map-dark.jpg", label: "نقشهٔ جهان (تیره و ادیتوریال)", category: "نقشه‌ها" },
  { filename: "europe-map-topo.jpg", label: "نقشهٔ توپوگرافی اروپا و مدیترانه", category: "نقشه‌ها" },
  { filename: "vintage-globe.jpg", label: "کرهٔ جغرافیایی کلاسیک", category: "نقشه‌ها" },
  { filename: "archive-newspaper.jpg", label: "مقاله و روزنامهٔ آرشیوی", category: "مقاله و سند" },
  { filename: "psychology-lab.jpg", label: "میز آزمایشگاه روانشناسی", category: "علمی و پژوهشی" },
  { filename: "economic-lab.jpg", label: "محیط پژوهش اقتصاد رفتاری", category: "علمی و پژوهشی" },
  { filename: "podcast-studio-mic.jpg", label: "استودیو و میکروفون پادکست (بوکه)", category: "پادکست و استودیو" },
  { filename: "tea-ritual.jpg", label: "چای و فضای گفتگو", category: "پادکست و استودیو" },
  { filename: "aspromonte-hills.jpg", label: "مناظر طبیعی و مستند", category: "مستند" },
  { filename: "cafe-friends.jpg", label: "میز کافه و گفتگوی دوستانه (Café Table)", category: "پادکست و استودیو" },
  { filename: "columbia-campus.jpg", label: "محوطه دانشگاه و گفتگوی صمیمی (Campus Walk)", category: "علمی و پژوهشی" },
  { filename: "couple-dinner.jpg", label: "میز شام و دعوت روزمره (Dinner Invitation)", category: "مستند" },
  { filename: "theater-stage.jpg", label: "صحنه تئاتر و پشت‌صحنه (Front & Back Stage)", category: "مستند" },
  { filename: "asch-conformity.jpg", label: "آزمایش همرنگی گروهی (Conformity Table)", category: "علمی و پژوهشی" },
  { filename: "calm-coffee.jpg", label: "مرزبندی آرام با فنجان قهوه (Calm Coffee)", category: "پادکست و استودیو" },
  { filename: "phone-group-chat.jpg", label: "موبایل روی میز چوبی کافه (Evening Message)", category: "مستند" },
  { filename: "ice-cream-parlor.jpg", label: "بستنی وانیلی و شکلاتی روی مرمر (Taste Contrast)", category: "پادکست و استودیو" },
  { filename: "solo-voice-crowd.jpg", label: "تنها در میان جمعیت در نور طلایی (Standing Alone)", category: "مستند" },
  { filename: "journal-writing-desk.jpg", label: "دفترچه و خودنویس لوکس کنار اسپرسو (Value Journal)", category: "مقاله و سند" },
  { filename: "ai-glass-reflection.jpg", label: "منشور شیشه‌ای و دکمه استودیوی تیتانیومی (AI & Studio)", category: "پادکست و استودیو" },
  { filename: "documentary-film-desk.jpg", label: "میز اسناد مستند و ذره‌بین برنجی (Evidence Desk)", category: "مقاله و سند" },
  { filename: "podcast-duo-table.jpg", label: "میز دو نفره استودیو پادکست با میکروفون (Podcast Duo Table)", category: "پادکست و استودیو" },
  { filename: "coworker-office-pause.jpg", label: "درخواست همکار در دفتر کار و مکث آرام (Office Favor Pause)", category: "مستند" },
  { filename: "gym-campus-stranger.jpg", label: "پرسش در مسیر باشگاه دانشگاه کلمبیا (Campus Gym Walk)", category: "علمی و پژوهشی" },
  { filename: "suspect-lineup-dossier.jpg", label: "پرونده سه مظنون روی میز پژوهش (Three Suspects Dossier)", category: "مقاله و سند" },
  { filename: "asch-line-cards.jpg", label: "کارت‌های مقایسه خطوط آزمایش اش ۱۹۵۵ (Asch Line Cards)", category: "علمی و پژوهشی" },
  { filename: "calm-evening-walk.jpg", label: "قدم‌زدن آرام عصرگاهی کنار کافه (Calm Evening Boundary)", category: "پادکست و استودیو" },
];

function hasTraversalSyntax(rawPath) {
  if (!rawPath || rawPath.includes("\x00") || rawPath.includes("\\")) return true;
  return rawPath.split("/").some((part) => part === "." || part === "..");
}

function safeResolveInside(baseDir, relParts) {
  const baseResolved = path.resolve(baseDir);
  const candidate = path.resolve(baseResolved, ...relParts);
  if (candidate !== baseResolved && !candidate.startsWith(baseResolved + path.sep)) {
    return null;
  }
  return candidate;
}

function validateProjectName(name) {
  if (typeof name !== "string") {
    return { valid: null, status: 400, error: "Project name must be a string" };
  }
  const cleaned = name.trim();
  if (!cleaned || cleaned.length > 120) {
    return { valid: null, status: 400, error: "Invalid project name" };
  }
  if (cleaned === "." || cleaned === ".." || cleaned.startsWith(".")) {
    return {
      valid: null,
      status: cleaned === "." || cleaned === ".." ? 403 : 400,
      error: "Invalid project name",
    };
  }
  if (cleaned.includes("/") || cleaned.includes("\\") || cleaned.includes("\x00") || cleaned.includes("..")) {
    return { valid: null, status: 403, error: "Invalid characters in project name" };
  }
  for (let i = 0; i < cleaned.length; i += 1) {
    const code = cleaned.charCodeAt(i);
    if (code < 32 || code === 127) {
      return { valid: null, status: 400, error: "Invalid control characters in project name" };
    }
  }
  return { valid: cleaned, status: 200, error: "" };
}

function sanitiseImageFilename(rawName) {
  if (!rawName || rawName.includes("\x00") || rawName.includes("/") || rawName.includes("\\") || rawName.includes("..")) {
    return null;
  }
  const trimmed = rawName.trim();
  const ext = path.extname(trimmed).toLowerCase();
  if (!IMAGE_EXTS.has(ext)) return null;
  let stem = path.basename(trimmed, path.extname(trimmed));
  stem = stem.replace(/[^\p{L}\p{N}_.-]/gu, "_").replace(/^[._\-\s]+|[._\-\s]+$/g, "");
  if (!stem) stem = "image";
  stem = stem.slice(0, 80);
  return `${stem}${ext}`;
}

function atomicWriteText(target, content) {
  fs.mkdirSync(path.dirname(target), { recursive: true });
  const tmp = path.join(path.dirname(target), `.video.${process.pid}.${Date.now()}.tmp`);
  try {
    fs.writeFileSync(tmp, content, "utf-8");
    fs.renameSync(tmp, target);
  } catch (err) {
    try {
      if (fs.existsSync(tmp)) fs.unlinkSync(tmp);
    } catch {
      // ignore
    }
    throw err;
  }
}

function atomicWriteBytes(target, buffer) {
  fs.mkdirSync(path.dirname(target), { recursive: true });
  const tmp = path.join(path.dirname(target), `.img.${process.pid}.${Date.now()}.tmp`);
  try {
    fs.writeFileSync(tmp, buffer);
    fs.renameSync(tmp, target);
  } catch (err) {
    try {
      if (fs.existsSync(tmp)) fs.unlinkSync(tmp);
    } catch {
      // ignore
    }
    throw err;
  }
}

function resolveProjectDir(rawName, res) {
  const { valid, status, error } = validateProjectName(rawName);
  if (!valid) {
    res.status(status).json({ error });
    return null;
  }
  const projDir = safeResolveInside(VIDEOS_ROOT, [valid]);
  if (!projDir || path.dirname(projDir) !== VIDEOS_ROOT) {
    res.status(403).json({ error: "Invalid project path" });
    return null;
  }
  return projDir;
}

const app = express();
const httpServer = http.createServer(app);
const liveHub = attachLiveHub(httpServer, { videosRoot: VIDEOS_ROOT, pkgRoot: PKG_ROOT });
app.disable("x-powered-by");

// Traversal guard
app.use((req, res, next) => {
  let decodedPath = req.path;
  try {
    decodedPath = decodeURIComponent(req.path);
  } catch {
    return res.status(400).json({ error: "Malformed URL" });
  }
  if (hasTraversalSyntax(req.path) || hasTraversalSyntax(decodedPath)) {
    return res.status(403).json({ error: "Path traversal blocked" });
  }
  next();
});

// Root redirect
app.get("/", (req, res) => {
  res.redirect(302, "/editor/");
});

// Health
app.get("/api/health", (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  res.json({ ok: true });
});

// Curated starter media library (maps, archival articles, podcast studio backdrops)
app.get("/api/assets", (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const assetsDir = path.join(PKG_ROOT, "assets");
  const list = [];
  const metaByFile = new Map(STARTER_ASSETS_META.map((m) => [m.filename, m]));
  if (fs.existsSync(assetsDir) && fs.statSync(assetsDir).isDirectory()) {
    const files = fs.readdirSync(assetsDir).filter((f) => !f.startsWith(".") && IMAGE_EXTS.has(path.extname(f).toLowerCase()));
    const ordered = [
      ...STARTER_ASSETS_META.map((m) => m.filename).filter((f) => files.includes(f)),
      ...files.filter((f) => !metaByFile.has(f)).sort(),
    ];
    for (const filename of ordered) {
      const m = metaByFile.get(filename) || { filename, label: filename, category: "سایر" };
      list.push({
        filename,
        url: `/assets/${encodeURIComponent(filename)}`,
        label: m.label,
        category: m.category,
      });
    }
  }
  res.json({ ok: true, assets: list });
});

// List projects
app.get("/api/projects", (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const items = [];
  if (fs.existsSync(VIDEOS_ROOT) && fs.statSync(VIDEOS_ROOT).isDirectory()) {
    const entries = fs
      .readdirSync(VIDEOS_ROOT, { withFileTypes: true })
      .filter((e) => e.isDirectory() && !e.name.startsWith("."))
      .sort((a, b) => a.name.localeCompare(b.name));

    for (const entry of entries) {
      const entryDir = path.join(VIDEOS_ROOT, entry.name);
      const yamlPath = findProjectYaml(entryDir);
      if (!yamlPath) continue;

      let title = entry.name;
      let theme = null;
      let slidesCount = 0;
      try {
        const raw = fs.readFileSync(yamlPath, "utf-8");
        const data = (yamlPath.endsWith(".json") ? JSON.parse(raw) : yaml.load(raw)) || {};
        if (data && typeof data === "object") {
          title = data.title || entry.name;
          theme = data.theme ?? null;
          if (Array.isArray(data.slides)) {
            slidesCount = data.slides.length;
          }
        }
      } catch {
        // Keep defaults on malformed project YAML
      }
      const stat = fs.statSync(yamlPath);
      items.push({
        name: entry.name,
        title,
        theme,
        slides_count: slidesCount,
        updated_at: stat.mtimeMs / 1000,
      });
    }
  }
  res.json({ projects: items });
});

// Create project
app.post("/api/projects", express.json({ limit: "1mb" }), (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const payload = req.body;
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) {
    return res.status(400).json({ error: "JSON body must be an object" });
  }
  const { valid, status, error } = validateProjectName(payload.name);
  if (!valid) {
    return res.status(status).json({ error });
  }

  fs.mkdirSync(VIDEOS_ROOT, { recursive: true });
  const projDir = safeResolveInside(VIDEOS_ROOT, [valid]);
  if (!projDir || path.dirname(projDir) !== VIDEOS_ROOT) {
    return res.status(403).json({ error: "Invalid project path" });
  }
  if (findProjectYaml(projDir) || fs.existsSync(path.join(projDir, "video.yaml"))) {
    return res.status(409).json({ error: "Project already exists" });
  }

  const starterYaml = path.join(PKG_ROOT, "starter", "video.yaml");
  if (!fs.existsSync(starterYaml)) {
    return res.status(500).json({ error: "Starter video.yaml missing" });
  }

  fs.mkdirSync(path.join(projDir, "img"), { recursive: true });
  const dstYaml = path.join(projDir, "video.yaml");
  fs.copyFileSync(starterYaml, dstYaml);
  const yamlText = fs.readFileSync(dstYaml, "utf-8");
  const data = yaml.load(yamlText) || {};
  res.status(201).json({
    ok: true,
    name: valid,
    yaml: yamlText,
    data,
  });
});

// Download or fetch Khordegir Studio Base Project Template (video.yaml)
app.get("/api/project-template/base", (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const lang = String(req.query.lang || "en").toLowerCase() === "fa" ? "fa" : "en";
  const mode = String(req.query.mode || "").toLowerCase();
  const yamlText = mode === "viral_podcast" || mode === "photo_beat"
    ? buildTemplateCodeSpec({ language: lang, deckMode: mode })
    : generateBaseProjectTemplate({ lang });
  const filename = mode === "viral_podcast" || mode === "photo_beat"
    ? `khordegir-${mode}-template-${lang}.video.yaml`
    : (lang === "fa" ? "khordegir-base-template-fa.video.yaml" : "khordegir-base-template-en.video.yaml");
  if (String(req.query.download || "") === "1") {
    res.setHeader("Content-Type", "application/x-yaml; charset=utf-8");
    res.setHeader("Content-Disposition", `attachment; filename="${filename}"`);
    return res.send(yamlText);
  }
  res.json({
    ok: true,
    lang,
    filename,
    yaml: yamlText,
  });
});

// Import project from Base Template YAML, portable .khordegir.json bundle, folder upload, or prepared Markdown script
app.post("/api/projects/import", express.json({ limit: "30mb" }), (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const payload = req.body;
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) {
    return res.status(400).json({ error: "JSON body must be an object" });
  }

  const registry = loadTemplateRegistry(PKG_ROOT);
  const availableThemes = listThemeNames(PKG_ROOT);
  const parsed = validateAndNormalizeProjectImport(payload, { registry, availableThemes });
  if (!parsed.ok) {
    return res.status(parsed.status || 400).json({ error: parsed.error });
  }

  const targetRawName = payload.name && String(payload.name).trim()
    ? String(payload.name).trim()
    : parsed.suggestedName;
  const { valid, status, error } = validateProjectName(targetRawName);
  if (!valid) {
    return res.status(status).json({ error });
  }

  const projDir = safeResolveInside(VIDEOS_ROOT, [valid]);
  if (!projDir || path.dirname(projDir) !== VIDEOS_ROOT) {
    return res.status(403).json({ error: "Invalid project path" });
  }

  const exists = Boolean(findProjectYaml(projDir) || fs.existsSync(path.join(projDir, "video.yaml")));
  const overwrite = payload.overwrite === true;
  const dryRun = payload.dryRun === true;

  if (dryRun) {
    return res.json({
      ok: true,
      dryRun: true,
      name: valid,
      exists,
      report: parsed.report,
      yaml: parsed.yamlText,
    });
  }

  if (exists && !overwrite) {
    return res.status(409).json({
      error: `Project "${valid}" already exists. Enable overwrite or pick a new name.`,
      exists: true,
      name: valid,
      report: parsed.report,
    });
  }

  fs.mkdirSync(VIDEOS_ROOT, { recursive: true });
  const imgDir = path.join(projDir, "img");
  fs.mkdirSync(imgDir, { recursive: true });

  const dstYaml = path.join(projDir, "video.yaml");
  atomicWriteText(dstYaml, parsed.yamlText);

  const writtenImages = [];
  for (const asset of parsed.sanitizedAssets) {
    const targetImg = safeResolveInside(imgDir, [asset.filename]);
    if (!targetImg || path.dirname(targetImg) !== imgDir) {
      return res.status(403).json({ error: "Invalid asset path" });
    }
    atomicWriteBytes(targetImg, asset.buffer);
    writtenImages.push(asset.filename);
  }

  res.status(201).json({
    ok: true,
    name: valid,
    yaml: parsed.yamlText,
    data: parsed.data,
    images: writtenImages,
    report: parsed.report,
  });
});

// Export existing project as a portable .khordegir.json bundle (YAML + img/* assets)
app.get("/api/projects/:name/export-bundle", (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;
  const yamlPath = findProjectYaml(projDir);
  if (!yamlPath) {
    return res.status(404).json({ error: "Project not found" });
  }

  const yamlText = fs.readFileSync(yamlPath, "utf-8");
  let data = {};
  try {
    data = (yamlPath.endsWith(".json") ? JSON.parse(yamlText) : yaml.load(yamlText)) || {};
  } catch (err) {
    return res.status(400).json({ error: `Cannot export malformed YAML: ${err.message}` });
  }

  const imgDir = path.join(projDir, "img");
  const images = [];
  if (fs.existsSync(imgDir) && fs.statSync(imgDir).isDirectory()) {
    for (const file of fs.readdirSync(imgDir).sort()) {
      if (file.startsWith(".")) continue;
      const full = safeResolveInside(imgDir, [file]);
      if (!full || !fs.existsSync(full) || !fs.statSync(full).isFile()) continue;
      if (!IMAGE_EXTS.has(path.extname(file).toLowerCase())) continue;
      images.push({ filename: file, buffer: fs.readFileSync(full) });
    }
  }

  const projName = path.basename(projDir);
  const bundle = buildProjectExportBundle({
    name: projName,
    yamlText,
    data,
    images,
  });

  if (String(req.query.download || "") === "1") {
    res.setHeader("Content-Type", "application/json; charset=utf-8");
    res.setHeader("Content-Disposition", `attachment; filename="${projName}.khordegir.json"`);
    return res.send(JSON.stringify(bundle, null, 2));
  }
  res.json(bundle);
});

// Get project
app.get("/api/projects/:name", (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;
  const yamlPath = findProjectYaml(projDir);
  if (!yamlPath) {
    return res.status(404).json({ error: "Project not found" });
  }

  const yamlText = fs.readFileSync(yamlPath, "utf-8");
  let data = null;
  let yamlError = null;
  try {
    data = (yamlPath.endsWith(".json") ? JSON.parse(yamlText) : yaml.load(yamlText)) || {};
  } catch (err) {
    yamlError = err.message;
  }

  const imgDir = path.join(projDir, "img");
  const images = [];
  if (fs.existsSync(imgDir) && fs.statSync(imgDir).isDirectory()) {
    for (const file of fs.readdirSync(imgDir).sort()) {
      if (file.startsWith(".")) continue;
      const full = path.join(imgDir, file);
      if (fs.statSync(full).isFile() && IMAGE_EXTS.has(path.extname(file).toLowerCase())) {
        images.push(file);
      }
    }
  }

  const resp = {
    name: path.basename(projDir),
    yaml: yamlText,
    base: hashText(yamlText),
    data,
    images,
  };
  if (yamlError !== null) resp.yaml_error = yamlError;
  res.json(resp);
});

// Update project
app.put(
  "/api/projects/:name",
  express.text({ type: "*/*", limit: "5mb" }),
  (req, res) => {
    res.setHeader("Cache-Control", "no-store");
    const projDir = resolveProjectDir(req.params.name, res);
    if (!projDir) return;
    const yamlPath = findProjectYaml(projDir);
    if (!yamlPath) {
      return res.status(404).json({ error: "Project not found" });
    }

    const contentType = String(req.headers["content-type"] || "").split(";")[0].trim().toLowerCase();
    const rawBody = typeof req.body === "string" ? req.body : "";
    let rawYaml = "";

    if (contentType === "application/json") {
      let obj;
      try {
        obj = JSON.parse(rawBody);
      } catch {
        return res.status(400).json({ error: "Invalid JSON body" });
      }
      if (!obj || typeof obj !== "object" || Array.isArray(obj)) {
        return res.status(400).json({ error: "JSON body must be an object" });
      }
      if ("yaml" in obj) {
        if (typeof obj.yaml !== "string") {
          return res.status(400).json({ error: "'yaml' must be a string" });
        }
        rawYaml = obj.yaml;
      } else if ("slides" in obj) {
        if (!Array.isArray(obj.slides)) {
          return res.status(400).json({ error: "'slides' must be a list" });
        }
        rawYaml = yaml.dump(obj, { lineWidth: 120, noRefs: true });
      } else {
        return res.status(400).json({ error: "JSON body must contain 'yaml' or 'slides'" });
      }
    } else {
      rawYaml = rawBody;
    }

    let parsed;
    try {
      parsed = yaml.load(rawYaml);
    } catch (err) {
      return res.status(400).json({ error: `Invalid YAML: ${err.message}` });
    }

    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
      return res.status(400).json({ error: "YAML root must be a mapping" });
    }
    if (!Array.isArray(parsed.slides)) {
      return res.status(400).json({ error: "YAML must contain a 'slides' list" });
    }

    const targetYaml = yamlPath.endsWith(".json") ? path.join(projDir, "video.yaml") : yamlPath;
    atomicWriteText(targetYaml, rawYaml);
    clearDraft(projDir); // saved: the autosaved draft is no longer "unsaved changes"
    res.json({
      ok: true,
      name: path.basename(projDir),
      yaml: rawYaml,
      base: hashText(rawYaml),
      data: parsed,
    });
  }
);

// Editor autosave + crash recovery (editor/autosave.js): the unsaved draft of a project, kept on the server
// (<project>/.khordegir-drafts/editor.json, atomic) in addition to the browser's own copy.
app.get("/api/projects/:name/draft", (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;
  const yamlPath = findProjectYaml(projDir);
  if (!yamlPath) return res.status(404).json({ error: "Project not found" });
  res.json({ draft: readDraft(projDir), base: hashText(fs.readFileSync(yamlPath, "utf-8")) });
});
const handleDraftWrite = (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;
  if (!findProjectYaml(projDir)) return res.status(404).json({ error: "Project not found" });
  let body;
  try {
    body = typeof req.body === "string" ? JSON.parse(req.body || "{}") : req.body;
  } catch {
    return res.status(400).json({ error: "Invalid JSON body" });
  }
  try {
    const d = writeDraft(projDir, body);
    res.json({ ok: true, savedAt: d.savedAt });
  } catch (err) {
    res.status(400).json({ error: err.message });
  }
};
// PUT from the page; POST is navigator.sendBeacon's (text/plain) when the tab closes
app.put("/api/projects/:name/draft", express.text({ type: "*/*", limit: "8mb" }), handleDraftWrite);
app.post("/api/projects/:name/draft", express.text({ type: "*/*", limit: "8mb" }), handleDraftWrite);
app.delete("/api/projects/:name/draft", (req, res) => {
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;
  clearDraft(projDir);
  res.json({ ok: true });
});

// Shared pure math & NLE timeline engines for browser ESM imports
app.get("/shared/presenter.js", (req, res) => {
  res.type("application/javascript").sendFile(path.join(__dirname, "lib", "presenter.js"));
});

app.get("/shared/curveMath.js", (req, res) => {
  res.sendFile(path.join(__dirname, "lib", "curveMath.js"));
});

app.get("/shared/nleTimeline.js", (req, res) => {
  res.sendFile(path.join(__dirname, "lib", "nleTimeline.js"));
});

app.get("/shared/smartStudioAlgorithms.js", (req, res) => {
  res.sendFile(path.join(__dirname, "lib", "smartStudioAlgorithms.js"));
});

app.get("/shared/studioPlaybackRecording.js", (req, res) => {
  res.sendFile(path.join(__dirname, "lib", "studioPlaybackRecording.js"));
});

app.get("/shared/aliveStudioTools.js", (req, res) => {
  res.sendFile(path.join(__dirname, "lib", "aliveStudioTools.js"));
});

app.get("/shared/aiImageGenerator.js", (req, res) => {
  res.sendFile(path.join(__dirname, "lib", "aiImageGenerator.js"));
});

app.get("/shared/aiMasterPrompt.js", (req, res) => {
  res.sendFile(path.join(__dirname, "lib", "aiMasterPrompt.js"));
});

app.get("/shared/beatSplitter.js", (req, res) => {
  res.sendFile(path.join(__dirname, "lib", "beatSplitter.js"));
});

// Master Prompt Studio — generate customized Master Prompt for external AI models (ChatGPT / Gemini / Claude)
app.post("/api/ai-master-prompt/generate", express.json({ limit: "2mb" }), (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const body = (req.body && typeof req.body === "object") ? req.body : {};
  const promptOpts = {
    language: body.language,
    deckMode: body.deckMode,
    imageOutputMode: body.imageOutputMode,
    visualStyle: body.visualStyle,
    slideCount: body.slideCount,
    photosPerSlide: body.photosPerSlide,
    beatSeconds: body.beatSeconds,
    fontStyle: body.fontStyle,
    topicOrScript: body.topicOrScript,
    hostName: body.hostName,
    showName: body.showName,
  };
  const prompt = buildMasterPrompt(promptOpts);
  const templateCode = buildTemplateCodeSpec(promptOpts);
  res.json({
    ok: true,
    prompt,
    templateCode,
    styles: Object.values(VISUAL_STYLE_PRESETS).map((s) => ({
      id: s.id,
      label: s.label,
      labelFa: s.labelFa,
    })),
  });
});

// 1-Click Teleprompter 5-Second Beat Splitter — converts a project deck into 1-photo-per-slide photo_beat slides
app.post("/api/projects/:name/split-photo-beats", express.json({ limit: "5mb" }), (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;
  const yamlPath = findProjectYaml(projDir);
  if (!yamlPath) {
    return res.status(404).json({ error: "Project not found" });
  }

  const body = (req.body && typeof req.body === "object") ? req.body : {};
  let srcData = (body.deck && typeof body.deck === "object") ? body.deck : null;
  if (!srcData) {
    try {
      const raw = fs.readFileSync(yamlPath, "utf-8");
      srcData = yamlPath.endsWith(".json") ? JSON.parse(raw) : yaml.load(raw);
    } catch (err) {
      return res.status(400).json({ error: `Failed to read project YAML: ${err.message}` });
    }
  }

  const normalizedInput = srcData.video
    ? srcData
    : { video: Object.fromEntries(Object.entries(srcData).filter(([k]) => k !== "slides")), slides: srcData.slides || [] };

  const { deck, stats } = convertDeckToPhotoBeats(normalizedInput, {
    targetSec: Number(body.targetSec) || 5,
    wpm: Number(body.wpm) || 145,
    fontStyle: String(body.fontStyle || "viral-sans"),
    template: String(body.template || "viral_podcast"),
    keepEndSlide: body.keepEndSlide !== false,
  });

  // Flatten back into Khordegir top-level video.yaml format
  const flattened = {
    ...(deck.video || {}),
    slides: deck.slides,
  };

  const serializedYaml = yaml.dump(flattened, { lineWidth: 120, noRefs: true });
  if (body.save === true) {
    const targetYaml = yamlPath.endsWith(".json") ? path.join(projDir, "video.yaml") : yamlPath;
    atomicWriteText(targetYaml, serializedYaml);
  }

  res.json({
    ok: true,
    name: path.basename(projDir),
    data: flattened,
    yaml: serializedYaml,
    stats,
  });
});

function listProjectImageFiles(projDir) {
  const imgDir = path.join(projDir, "img");
  if (!fs.existsSync(imgDir) || !fs.statSync(imgDir).isDirectory()) return [];
  return fs
    .readdirSync(imgDir)
    .filter((f) => !f.startsWith(".") && IMAGE_EXTS.has(path.extname(f).toLowerCase()))
    .sort();
}

// Paste raw AI output -> extract YAML, normalize selective per-photo shots, save project, and return grouped photo prompts
app.post("/api/projects/:name/apply-ai-deck", express.json({ limit: "5mb" }), (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;
  const yamlPath = findProjectYaml(projDir);
  if (!yamlPath) {
    return res.status(404).json({ error: "Project not found" });
  }

  const body = (req.body && typeof req.body === "object") ? req.body : {};
  const rawText = String(body.rawText || body.yaml || "").trim();
  if (!rawText) {
    return res.status(400).json({ error: "AI deck code is empty." });
  }

  const cleanYaml = extractYamlFromAiResponse(rawText);
  let parsed;
  try {
    parsed = yaml.load(cleanYaml);
  } catch (err) {
    return res.status(400).json({ error: `Invalid YAML from AI output: ${err.message}` });
  }

  if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
    return res.status(400).json({ error: "AI output root must be a YAML object." });
  }
  if (!Array.isArray(parsed.slides) || parsed.slides.length === 0) {
    return res.status(400).json({ error: "AI output must contain a non-empty 'slides' list." });
  }

  const normalized = normalizeAiDeckData(parsed);
  const serializedYaml = yaml.dump(normalized, { lineWidth: 120, noRefs: true });
  const targetYaml = yamlPath.endsWith(".json") ? path.join(projDir, "video.yaml") : yamlPath;
  atomicWriteText(targetYaml, serializedYaml);

  const existingImages = listProjectImageFiles(projDir);
  const photoItems = extractDeckPhotoItems(normalized, existingImages);
  const groupMode = body.groupMode === "slide" ? "slide" : "batch";
  const batchSize = Number(body.batchSize) || 4;
  const groups = groupPhotoPrompts(photoItems, { mode: groupMode, batchSize });
  const markdownGuide = buildFullPhotoGuideMarkdown(normalized.title || path.basename(projDir), groups);

  const selectiveTextCount = photoItems.filter((it) => Boolean(it.text)).length;
  res.json({
    ok: true,
    name: path.basename(projDir),
    yaml: serializedYaml,
    data: normalized,
    images: existingImages,
    photoItems,
    groups,
    markdownGuide,
    summary: {
      slidesCount: normalized.slides.length,
      totalPhotos: photoItems.length,
      readyPhotos: photoItems.filter((it) => it.hasFile).length,
      missingPhotos: photoItems.filter((it) => !it.hasFile).length,
      selectiveTextCount,
      breathingPhotoCount: photoItems.length - selectiveTextCount,
    },
  });
});

// Get step-by-step grouped photo prompts and stock search queries for the current project
app.get("/api/projects/:name/photo-prompts", (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;
  const yamlPath = findProjectYaml(projDir);
  if (!yamlPath) {
    return res.status(404).json({ error: "Project not found" });
  }

  let data = {};
  try {
    const raw = fs.readFileSync(yamlPath, "utf-8");
    data = (yamlPath.endsWith(".json") ? JSON.parse(raw) : yaml.load(raw)) || {};
  } catch (err) {
    return res.status(400).json({ error: `Cannot parse project YAML: ${err.message}` });
  }

  const existingImages = listProjectImageFiles(projDir);
  const photoItems = extractDeckPhotoItems(data, existingImages);
  const groupMode = String(req.query.mode || "batch") === "slide" ? "slide" : "batch";
  const batchSize = Number(req.query.batchSize) || 4;
  const groups = groupPhotoPrompts(photoItems, { mode: groupMode, batchSize });
  const markdownGuide = buildFullPhotoGuideMarkdown(data.title || path.basename(projDir), groups);
  const selectiveTextCount = photoItems.filter((it) => Boolean(it.text)).length;

  res.json({
    ok: true,
    name: path.basename(projDir),
    title: data.title || path.basename(projDir),
    photoItems,
    groups,
    markdownGuide,
    summary: {
      slidesCount: Array.isArray(data.slides) ? data.slides.length : 0,
      totalPhotos: photoItems.length,
      readyPhotos: photoItems.filter((it) => it.hasFile).length,
      missingPhotos: photoItems.filter((it) => !it.hasFile).length,
      selectiveTextCount,
      breathingPhotoCount: photoItems.length - selectiveTextCount,
    },
  });
});

// AI Model Capabilities & Status
app.get("/api/ai/capabilities", (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const hasGemini = Boolean(process.env.GEMINI_API_KEY && process.env.GEMINI_API_KEY.trim());
  res.json({
    ok: true,
    geminiAvailable: hasGemini,
    localModelAvailable: true,
    defaultModel: hasGemini ? "gemini" : "local",
    models: [
      { id: "local", nameFa: "مدل محلی (Local AI Model · آفلاین و فوری)", nameEn: "Local Documentary AI Model (100% Offline & Instant)" },
      ...(hasGemini ? [{ id: "gemini", nameFa: "مدل ابری جمنای (Google Gemini Imagen 3)", nameEn: "Google Gemini Imagen 3.0" }] : []),
    ],
  });
});

// Generate AI B-Roll Images for a specific slide
app.post("/api/projects/:name/slides/:index/generate-ai-images", express.json({ limit: "2mb" }), async (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;

  const rawIdx = Number.parseInt(String(req.params.index), 10);
  if (!Number.isFinite(rawIdx) || rawIdx < 0) {
    return res.status(400).json({ error: "شماره اسلاید نامعتبر است" });
  }

  const body = req.body && typeof req.body === "object" ? req.body : {};
  const count = body.count || 3;
  const modelChoice = String(body.model || "local").toLowerCase();
  const customPrompt = String(body.customPrompt || "").trim();

  try {
    const result = await generateSlideAiImages({
      projectDir: projDir,
      slideIndex: rawIdx,
      count,
      modelChoice,
      customPrompt,
    });
    res.json(result);
  } catch (err) {
    res.status(500).json({ error: `خطا در تولید تصاویر هوش مصنوعی: ${err.message}` });
  }
});

// Generate AI B-Roll across all long slides in the project
app.post("/api/projects/:name/generate-deck-ai-images", express.json({ limit: "2mb" }), async (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;

  const body = req.body && typeof req.body === "object" ? req.body : {};
  const modelChoice = String(body.model || "local").toLowerCase();
  const minSpeechWords = Math.max(5, Number(body.minSpeechWords) || 16);
  const photosPerSlide = Math.max(1, Math.min(6, Number(body.photosPerSlide) || 3));

  try {
    const result = await expandDeckWithAiImages({
      projectDir: projDir,
      modelChoice,
      minSpeechWords,
      photosPerSlide,
    });
    res.json(result);
  } catch (err) {
    res.status(500).json({ error: `خطا در تولید زنجیره تصاویر پروژه: ${err.message}` });
  }
});

// Project Intelligence, Pacing & Retention Report + YouTube Chapters API
app.get("/api/projects/:name/intelligence", (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;
  const yamlPath = findProjectYaml(projDir);
  if (!yamlPath) {
    return res.status(404).json({ error: "Project not found" });
  }
  let parsed = {};
  try {
    const raw = fs.readFileSync(yamlPath, "utf-8");
    parsed = (yamlPath.endsWith(".json") ? JSON.parse(raw) : yaml.load(raw)) || {};
  } catch {
    parsed = {};
  }
  const slides = Array.isArray(parsed.slides) ? parsed.slides : [];
  const manifest = readRecordingManifest(projDir);
  const report = analyzeProjectIntelligence(slides, manifest);
  const yt = buildYouTubeChaptersAndMetadata({
    slides,
    manifest,
    title: parsed.title || path.basename(projDir),
  });
  res.json({
    ok: true,
    report,
    youtube: yt,
  });
});

// Smart NLP Auto-Director & 1-Click Deck Auto-Optimizer API
app.post("/api/projects/:name/smart-direct", express.json({ limit: "2mb" }), (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;
  const yamlPath = findProjectYaml(projDir);
  if (!yamlPath) {
    return res.status(404).json({ error: "Project not found" });
  }
  const body = req.body && typeof req.body === "object" ? req.body : {};
  const mode = String(body.mode || "direct"); // "direct" | "optimize"

  let parsed = {};
  try {
    const raw = fs.readFileSync(yamlPath, "utf-8");
    parsed = (yamlPath.endsWith(".json") ? JSON.parse(raw) : yaml.load(raw)) || {};
  } catch {
    parsed = { title: path.basename(projDir), theme: "khordegir-dark", slides: [] };
  }
  if (!Array.isArray(parsed.slides)) parsed.slides = [];

  if (mode === "optimize") {
    const incomingSlides = Array.isArray(body.slides) ? body.slides : parsed.slides;
    const optimized = autoOptimizeProjectDeck(incomingSlides);
    if (body.save === true) {
      parsed.slides = optimized.slides;
      const targetYaml = yamlPath.endsWith(".json") ? path.join(projDir, "video.yaml") : yamlPath;
      atomicWriteText(targetYaml, yaml.dump(parsed, { lineWidth: 120, noRefs: true }));
    }
    const manifest = readRecordingManifest(projDir);
    const report = analyzeProjectIntelligence(optimized.slides, manifest);
    return res.json({
      ok: true,
      mode: "optimize",
      slides: optimized.slides,
      changesCount: optimized.changesCount,
      report,
    });
  }

  const rawText = String(body.text || "").trim();
  if (!rawText) {
    return res.status(400).json({ error: "متنی برای کارگردانی هوشمند وارد نشده است" });
  }
  const directed = smartAutoDirectScript(rawText);
  if (!directed.slides.length) {
    return res.status(400).json({ error: "نتوانستیم اسلایدی از متن استخراج کنیم" });
  }

  if (body.save === true) {
    if (body.replace === true) {
      parsed.slides = directed.slides;
    } else {
      parsed.slides.push(...directed.slides);
    }
    const targetYaml = yamlPath.endsWith(".json") ? path.join(projDir, "video.yaml") : yamlPath;
    atomicWriteText(targetYaml, yaml.dump(parsed, { lineWidth: 120, noRefs: true }));
  }

  const manifest = readRecordingManifest(projDir);
  const report = analyzeProjectIntelligence(directed.slides, manifest);
  res.json({
    ok: true,
    mode: "direct",
    slides: directed.slides,
    summary: directed.summary,
    report,
  });
});

// Live broadcast room state & command endpoints
app.get("/api/live/:name", (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const { valid, status, error } = validateProjectName(req.params.name);
  if (!valid) return res.status(status).json({ error });
  res.json({ ok: true, state: liveHub.getState(valid) });
});

app.post("/api/live/:name/command", express.json({ limit: "2mb" }), (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const { valid, status, error } = validateProjectName(req.params.name);
  if (!valid) return res.status(status).json({ error });
  const result = liveHub.executeCommand(valid, req.body);
  if (!result.ok) return res.status(400).json({ error: result.error });
  res.json(result);
});

// Get project steps for OBS console (includes resolved slides & podcast defaults for live stage sync)
app.get("/api/projects/:name/steps", (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;
  if (!findProjectYaml(projDir)) {
    return res.status(404).json({ error: "Project not found" });
  }
  try {
    const pr = new Project(projDir, PKG_ROOT);
    const steps = stepsForObs(pr);
    res.json({
      ok: true,
      name: path.basename(projDir),
      title: pr.title,
      theme: pr.theme || "khordegir-dark",
      livingStage: pr.livingStage || null,
      podcast: pr.podcast || null,
      presenter: pr.presenter || "visible",
      slides: pr.slides || [],
      steps,
      warnings: pr.warnings,
    });
  } catch (err) {
    res.status(400).json({ error: err.message });
  }
});

// Export OBS package
app.post("/api/projects/:name/obs-export", express.json({ limit: "1mb" }), (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;
  if (!findProjectYaml(projDir)) {
    return res.status(404).json({ error: "Project not found" });
  }

  const opts = req.body && typeof req.body === "object" && !Array.isArray(req.body) ? req.body : {};
  const osTarget = String(opts.os || "linux").toLowerCase();
  if (!VALID_OS.has(osTarget)) {
    return res.status(400).json({ error: `Unsupported OS target: ${osTarget}` });
  }

  let outDir = null;
  if (opts.out_dir) {
    const rel = String(opts.out_dir);
    if (hasTraversalSyntax(rel) || path.isAbsolute(rel)) {
      return res.status(403).json({ error: "Invalid out_dir" });
    }
    outDir = safeResolveInside(projDir, rel.split("/").filter(Boolean));
    if (!outDir) {
      return res.status(403).json({ error: "Invalid out_dir" });
    }
  }

  try {
    const pr = new Project(projDir, PKG_ROOT);
    const result = exportObsPackage(pr, PKG_ROOT, {
      outDir,
      osTarget,
      wsUrl: String(opts.ws_url || "ws://127.0.0.1:4455"),
      wsPassword: String(opts.ws_password || ""),
      autoStudioPreviewSync: opts.auto_studio_preview_sync !== false,
    });
    res.json(result);
  } catch (err) {
    res.status(400).json({ error: err.message });
  }
});

// Upload image
app.post(
  "/api/projects/:name/images",
  express.raw({ type: "*/*", limit: MAX_IMAGE_BYTES }),
  (req, res) => {
    res.setHeader("Cache-Control", "no-store");
    const projDir = resolveProjectDir(req.params.name, res);
    if (!projDir) return;
    if (!fs.existsSync(projDir) || !fs.statSync(projDir).isDirectory()) {
      return res.status(404).json({ error: "Project not found" });
    }

    const rawFilename = req.query.filename ? String(req.query.filename) : "";
    if (!rawFilename) {
      return res.status(400).json({ error: "Missing filename query parameter" });
    }
    if (
      rawFilename.includes("\x00") ||
      rawFilename.includes("/") ||
      rawFilename.includes("\\") ||
      rawFilename.includes("..")
    ) {
      return res.status(403).json({ error: "Invalid filename" });
    }
    const safeName = sanitiseImageFilename(rawFilename);
    if (!safeName) {
      return res.status(400).json({ error: "Unsupported or invalid image filename" });
    }

    const body = Buffer.isBuffer(req.body) ? req.body : Buffer.alloc(0);
    if (body.length === 0) {
      return res.status(400).json({ error: "Empty image body" });
    }

    const imgDir = path.resolve(projDir, "img");
    fs.mkdirSync(imgDir, { recursive: true });
    const target = safeResolveInside(imgDir, [safeName]);
    if (!target || path.dirname(target) !== imgDir) {
      return res.status(403).json({ error: "Invalid image path" });
    }

    atomicWriteBytes(target, body);
    // formats a browser cannot draw (tiff, heic …) are converted to jpg on upload
    const ready = browserReady(target);
    const outName = path.basename(ready);
    res.status(201).json({
      ok: true,
      filename: outName,
      url: `/projects/${encodeURIComponent(path.basename(projDir))}/img/${encodeURIComponent(outName)}`,
      size: body.length,
    });
  }
);

// Serve project image assets
app.get("/projects/:name/img/*", (req, res) => {
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;
  const imgDir = path.resolve(projDir, "img");
  if (!fs.existsSync(imgDir) || !fs.statSync(imgDir).isDirectory()) {
    return res.status(404).json({ error: "Image not found" });
  }
  const relParts = String(req.params[0] || "").split("/").filter(Boolean);
  const target = safeResolveInside(imgDir, relParts);
  if (!target) {
    return res.status(403).json({ error: "Path traversal blocked" });
  }
  // tolerant: other letter case / other extension; tiff/heic/… are served as their converted jpg
  let file = fs.existsSync(target) && fs.statSync(target).isFile() ? target : findImage(relParts.join("/"), [imgDir]);
  if (file && !safeResolveInside(imgDir, [path.relative(imgDir, file)])) file = null;
  if (!file) {
    return res.status(404).json({ error: "Image not found" });
  }
  res.sendFile(browserReady(file));
});

/* ---------------------------------------------------------------- Studio Recording, Punch-In & Stitch Export API */
app.get("/api/projects/:name/recordings", (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;
  if (!findProjectYaml(projDir)) {
    return res.status(404).json({ error: "Project not found" });
  }
  const manifest = readRecordingManifest(projDir);
  res.json({ ok: true, manifest: hydrateManifest(manifest, path.basename(projDir), projDir) });
});

app.post(
  "/api/projects/:name/recordings/upload",
  express.raw({ type: "*/*", limit: MAX_RECORDING_BYTES }),
  async (req, res) => {
    res.setHeader("Cache-Control", "no-store");
    const projDir = resolveProjectDir(req.params.name, res);
    if (!projDir) return;
    if (!findProjectYaml(projDir)) {
      return res.status(404).json({ error: "Project not found" });
    }
    const body = Buffer.isBuffer(req.body) ? req.body : Buffer.alloc(0);
    if (body.length === 0) {
      return res.status(400).json({ error: "Empty recording body" });
    }

    const rawExt = String(req.query.ext || ".webm").trim().toLowerCase();
    const ext = RECORDING_EXTS.has(rawExt.startsWith(".") ? rawExt : `.${rawExt}`)
      ? (rawExt.startsWith(".") ? rawExt : `.${rawExt}`)
      : ".webm";
    const slideIndex = Math.max(0, Number.parseInt(String(req.query.slideIndex ?? 0), 10) || 0);
    const stepIndex = Math.max(0, Number.parseInt(String(req.query.stepIndex ?? 0), 10) || 0);
    const kind = String(req.query.kind || "take") === "patch" ? "patch" : "take";
    const source = String(req.query.source || "mic").slice(0, 24);
    const slideTitle = String(req.query.slideTitle || "").slice(0, 120);
    const durationHintSec = Math.max(0, Number(req.query.durationHintSec) || 0);
    let parsedMarkers = [];
    if (req.query.markers) {
      try {
        const arr = JSON.parse(String(req.query.markers));
        if (Array.isArray(arr)) parsedMarkers = arr.slice(0, 60);
      } catch {
        parsedMarkers = [];
      }
    }
    let parsedLiveCues = null;
    const rawLiveCues = req.headers["x-live-cues"]
      ? Buffer.from(String(req.headers["x-live-cues"]), "base64").toString("utf8")
      : (req.query.liveCues ? String(req.query.liveCues) : "");
    if (rawLiveCues) {
      try {
        const obj = JSON.parse(rawLiveCues);
        if (obj && typeof obj === "object") parsedLiveCues = obj;
      } catch {
        parsedLiveCues = null;
      }
    }

    const recDir = getRecordingsDir(projDir);
    fs.mkdirSync(recDir, { recursive: true });

    const takeId = createTakeId(kind === "patch" ? "patch" : `s${slideIndex + 1}`);
    const filename = sanitizeMediaFilename(`${takeId}${ext}`);
    const targetFile = filename ? safeResolveInside(recDir, [filename]) : null;
    if (!targetFile) {
      return res.status(400).json({ error: "Invalid recording filename" });
    }

    atomicWriteBytes(targetFile, body);
    const probe = await probeMediaFile(targetFile, durationHintSec);
    const peaks = await extractWaveformPeaks(targetFile, 120);

    const manifest = readRecordingManifest(projDir);
    const projSlug = encodeURIComponent(path.basename(projDir));

    // Punch-In Auto-Splice if kind === "patch" targeting an existing take
    if (kind === "patch" && req.query.targetTakeId) {
      const targetId = sanitizeSegmentId(req.query.targetTakeId);
      const origTake = targetId ? manifest.takes.find((t) => t.id === targetId) : null;
      const origSafe = origTake ? sanitizeMediaFilename(origTake.filename) : null;
      const origFile = origSafe ? safeResolveInside(recDir, [origSafe]) : null;

      if (origTake && origFile && fs.existsSync(origFile)) {
        const punchStartSec = Math.max(0, Number(req.query.punchStartSec) || 0);
        const punchEndSec = req.query.punchEndSec != null && req.query.punchEndSec !== ""
          ? Number(req.query.punchEndSec)
          : null;
        const rawPunchMode = String(req.query.punchMode || "from_cursor");
        const punchMode = rawPunchMode === "insert_at_playhead"
          ? "insert_at_playhead"
          : (rawPunchMode === "replace_range" ? "replace_range" : "from_cursor");
        const matchVoiceLevel = String(req.query.matchVoiceLevel ?? "true") !== "false";

        // Check if user made live timeline cuts/deletes before recording the new insert/patch
        let incomingTimeline = null;
        if (req.headers["x-timeline-json"]) {
          try {
            incomingTimeline = JSON.parse(Buffer.from(String(req.headers["x-timeline-json"]), "base64").toString("utf-8"));
          } catch {
            incomingTimeline = null;
          }
        }
        const activeTl = normalizeTimelineForTake({
          ...origTake,
          timeline: incomingTimeline || origTake.timeline,
        }, null);
        let sourceOrigFile = origFile;
        let sourceOrigDur = origTake.durationSec || probe.durationSec;
        let tempBakedVoiceFile = null;

        const hasUnbakedVoiceEdits = activeTl.voiceClips.length > 1 || (
          activeTl.voiceClips.length === 1 && (
            Math.abs((activeTl.voiceClips[0].sourceStartSec || 0) - 0) > 0.05 ||
            Math.abs((activeTl.voiceClips[0].sourceEndSec || sourceOrigDur) - sourceOrigDur) > 0.08
          )
        );

        const includeVideo = Boolean(origTake.hasVideo && probe.hasVideo);
        const hasAudio = Boolean((origTake.hasAudio !== false) && (probe.hasAudio !== false));
        const outExt = includeVideo ? ".mp4" : ".webm";

        if (hasUnbakedVoiceEdits) {
          const rawBaseSafe = sanitizeMediaFilename(origTake.rawFilename || origTake.filename);
          const rawBaseFile = rawBaseSafe ? safeResolveInside(recDir, [rawBaseSafe]) : origFile;
          const bakeSrcFile = (rawBaseFile && fs.existsSync(rawBaseFile)) ? rawBaseFile : origFile;
          tempBakedVoiceFile = safeResolveInside(recDir, [`tmp_prebake_${createTakeId("v1")}${outExt}`]);
          if (tempBakedVoiceFile) {
            try {
              const voiceOnlyTl = {
                ...activeTl,
                bgmClips: [],
                sfxClips: [],
              };
              const { args: bakeArgs, totalDurationSec: bakedDur } = buildNleMixFfmpegArgs({
                baseFile: bakeSrcFile,
                timeline: voiceOnlyTl,
                bgmSources: {},
                sfxSources: {},
                outputFile: tempBakedVoiceFile,
                includeVideo,
                hasBaseAudio: hasAudio,
                width: origTake.width || 1280,
                height: origTake.height || 720,
                normalizeAudio: false,
              });
              await runFfmpeg(bakeArgs);
              const bakedProbe = await probeMediaFile(tempBakedVoiceFile, bakedDur);
              sourceOrigFile = tempBakedVoiceFile;
              sourceOrigDur = bakedProbe.durationSec || bakedDur;
            } catch {
              if (tempBakedVoiceFile && fs.existsSync(tempBakedVoiceFile)) {
                try { fs.unlinkSync(tempBakedVoiceFile); } catch {}
              }
              tempBakedVoiceFile = null;
            }
          }
        }

        const replaceDurSec = Math.max(0.15, probe.durationSec || durationHintSec || 1);
        const splitPlan = buildPunchInSplitPlan({
          origDurationSec: sourceOrigDur,
          punchStartSec,
          punchEndSec,
          replaceDurationSec: replaceDurSec,
          mode: punchMode,
          crossfadeSec: 0.04,
        });

        const patchedId = createTakeId(`s${origTake.slideIndex + 1}_patch`);
        const patchedFilename = `${patchedId}${outExt}`;
        const patchedFile = safeResolveInside(recDir, [patchedFilename]);

        try {
          const args = buildPunchInFfmpegArgs({
            origFile: sourceOrigFile,
            replaceFile: targetFile,
            outputFile: patchedFile,
            plan: splitPlan,
            includeVideo,
            hasAudio,
            width: origTake.width || 1280,
            height: origTake.height || 720,
            matchVoiceLevel,
          });
          await runFfmpeg(args);
        } finally {
          if (tempBakedVoiceFile && fs.existsSync(tempBakedVoiceFile)) {
            try { fs.unlinkSync(tempBakedVoiceFile); } catch {}
          }
        }

        const patchedProbe = await probeMediaFile(patchedFile);
        const patchedPeaks = await extractWaveformPeaks(patchedFile, 120);
        const slideTakes = manifest.takes.filter((t) => Number(t.slideIndex) === Number(origTake.slideIndex));
        const finalDur = patchedProbe.durationSec || splitPlan.totalEstimatedSec;

        // Preserve BGM, SFX, and mixConfig from the active timeline (shifting clips after punchStartSec if inserting)
        const insertShiftSec = punchMode === "insert_at_playhead" ? replaceDurSec : 0;
        const preservedSfx = (activeTl.sfxClips || []).map((s) => ({
          ...s,
          timelineStartSec: Number(s.timelineStartSec || 0) >= punchStartSec
            ? Number((Number(s.timelineStartSec || 0) + insertShiftSec).toFixed(3))
            : Number(s.timelineStartSec || 0),
        }));
        const preservedBgm = (activeTl.bgmClips || []).map((b) => ({
          ...b,
          durationSec: Math.max(Number(b.durationSec || 1), finalDur),
        }));

        const patchedTake = {
          id: patchedId,
          slideIndex: origTake.slideIndex,
          stepIndex: origTake.stepIndex || 0,
          slideTitle: origTake.slideTitle || slideTitle,
          takeNumber: slideTakes.length + 1,
          filename: patchedFilename,
          rawFilename: patchedFilename,
          hasMix: false,
          source: origTake.source || source,
          durationSec: finalDur,
          trimIn: 0,
          trimOut: finalDur,
          hasVideo: patchedProbe.hasVideo,
          hasAudio: patchedProbe.hasAudio,
          width: patchedProbe.width,
          height: patchedProbe.height,
          peaks: patchedPeaks,
          markers: (origTake.markers || []).filter((m) => Number(m.t) < punchStartSec),
          timeline: normalizeTimelineForTake({
            durationSec: finalDur,
            trimIn: 0,
            trimOut: finalDur,
            timeline: {
              version: 1,
              voiceClips: [{
                id: "vc_1",
                label: "صدای اصلی (تلفیق‌شده)",
                timelineStartSec: 0,
                sourceStartSec: 0,
                sourceEndSec: finalDur,
                gain: 1,
                speed: 1,
                fadeInSec: 0.02,
                fadeOutSec: 0.03,
                muted: false,
              }],
              bgmClips: preservedBgm,
              sfxClips: preservedSfx,
              mixConfig: activeTl.mixConfig,
            },
          }, null),
          approved: true,
          patchedFromTakeId: origTake.id,
          patchInfo: { punchMode, punchStartSec, punchEndSec, patchFile: filename },
          createdAt: new Date().toISOString(),
        };
        manifest.takes.push(patchedTake);
        manifest.activeTakeBySlide[String(origTake.slideIndex)] = patchedTake.id;
        writeRecordingManifest(projDir, manifest);
        const hydrated = hydrateManifest(manifest, path.basename(projDir), projDir);

        return res.status(201).json({
          ok: true,
          take: {
            ...patchedTake,
            effectiveSec: computeEffectiveDuration(patchedTake),
            mediaUrl: `/api/projects/${projSlug}/recordings/media/${encodeURIComponent(patchedTake.filename)}`,
          },
          manifest: hydrated,
        });
      }
    }

    const slideTakes = manifest.takes.filter((t) => Number(t.slideIndex) === slideIndex);
    const newTake = {
      id: takeId,
      slideIndex,
      stepIndex,
      slideTitle,
      takeNumber: slideTakes.length + 1,
      filename,
      rawFilename: filename,
      hasMix: false,
      source,
      durationSec: probe.durationSec,
      trimIn: 0,
      trimOut: probe.durationSec,
      hasVideo: probe.hasVideo,
      hasAudio: probe.hasAudio,
      width: probe.width,
      height: probe.height,
      peaks,
      markers: parsedMarkers,
      timeline: normalizeTimelineForTake({
        durationSec: probe.durationSec,
        trimIn: 0,
        trimOut: probe.durationSec,
      }, parsedLiveCues),
      approved: req.query.setActive !== "0",
      createdAt: new Date().toISOString(),
    };
    manifest.takes.push(newTake);
    if (req.query.setActive !== "0" || !manifest.activeTakeBySlide[String(slideIndex)]) {
      manifest.activeTakeBySlide[String(slideIndex)] = newTake.id;
    }
    writeRecordingManifest(projDir, manifest);
    const hydrated = hydrateManifest(manifest, path.basename(projDir), projDir);

    res.status(201).json({
      ok: true,
      take: {
        ...newTake,
        effectiveSec: computeEffectiveDuration(newTake),
        mediaUrl: `/api/projects/${projSlug}/recordings/media/${encodeURIComponent(newTake.filename)}`,
      },
      manifest: hydrated,
    });
  }
);

app.patch("/api/projects/:name/recordings/:takeId", express.json({ limit: "2mb" }), async (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;
  const takeId = sanitizeSegmentId(req.params.takeId);
  if (!takeId) return res.status(400).json({ error: "Invalid take ID" });

  const manifest = readRecordingManifest(projDir);
  const take = manifest.takes.find((t) => t.id === takeId);
  if (!take) return res.status(404).json({ error: "Take not found" });

  const body = req.body && typeof req.body === "object" ? req.body : {};
  const recDir = getRecordingsDir(projDir);

  if (body.revertRaw === true && take.rawFilename) {
    const rawSafe = sanitizeMediaFilename(take.rawFilename);
    const rawFile = recDir && rawSafe ? safeResolveInside(recDir, [rawSafe]) : null;
    if (!rawFile || !fs.existsSync(rawFile)) {
      return res.status(404).json({ error: "فایل خام اصلی پیدا نشد" });
    }
    if (take.filename && take.filename !== take.rawFilename) {
      const oldSafe = sanitizeMediaFilename(take.filename);
      const oldFile = recDir && oldSafe ? safeResolveInside(recDir, [oldSafe]) : null;
      if (oldFile && fs.existsSync(oldFile)) {
        try { fs.unlinkSync(oldFile); } catch { /* ignore */ }
      }
    }
    const rawProbe = await probeMediaFile(rawFile, take.durationSec);
    const rawPeaks = await extractWaveformPeaks(rawFile, 120);
    take.filename = rawSafe;
    take.durationSec = rawProbe.durationSec || take.durationSec;
    take.trimIn = 0;
    take.trimOut = take.durationSec;
    take.peaks = rawPeaks;
    take.hasMix = false;
    delete take.timelineRenderedAt;
  }

  const maxDur = Math.max(0.05, Number(take.durationSec) || 0.05);
  if (body.trimIn != null && Number.isFinite(Number(body.trimIn))) {
    take.trimIn = +Math.max(0, Math.min(maxDur - 0.05, Number(body.trimIn))).toFixed(3);
  }
  if (body.trimOut != null && Number.isFinite(Number(body.trimOut))) {
    take.trimOut = +Math.max(take.trimIn + 0.05, Math.min(maxDur, Number(body.trimOut))).toFixed(3);
  }
  if (typeof body.approved === "boolean") take.approved = body.approved;
  if (body.rating != null && Number.isFinite(Number(body.rating))) {
    take.rating = Math.max(0, Math.min(3, Math.round(Number(body.rating))));
  }
  if (typeof body.note === "string") take.note = body.note.slice(0, 300);
  if (Array.isArray(body.markers)) take.markers = body.markers.slice(0, 80);
  if (body.timeline && typeof body.timeline === "object") {
    take.timeline = normalizeTimelineForTake({
      durationSec: take.durationSec,
      trimIn: take.trimIn,
      trimOut: take.trimOut,
      timeline: body.timeline,
    }, null);
  }
  if (body.setActive === true) {
    manifest.activeTakeBySlide[String(take.slideIndex)] = take.id;
    take.approved = true;
  }

  writeRecordingManifest(projDir, manifest);
  const projSlug = encodeURIComponent(path.basename(projDir));
  const hydrated = hydrateManifest(manifest, path.basename(projDir), projDir);
  res.json({
    ok: true,
    take: {
      ...take,
      effectiveSec: computeEffectiveDuration(take),
      mediaUrl: `/api/projects/${projSlug}/recordings/media/${encodeURIComponent(take.filename)}`,
      hasMix: Boolean(take.hasMix && take.rawFilename),
    },
    manifest: hydrated,
  });
});

app.post("/api/projects/:name/recordings/:takeId/render-timeline", express.json({ limit: "2mb" }), async (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;
  const takeId = sanitizeSegmentId(req.params.takeId);
  if (!takeId) return res.status(400).json({ error: "Invalid take ID" });

  const manifest = readRecordingManifest(projDir);
  const take = manifest.takes.find((t) => t.id === takeId);
  if (!take) return res.status(404).json({ error: "Take not found" });

  const recDir = getRecordingsDir(projDir);
  const audioLibDir = getAudioLibDir(projDir);
  const baseName = sanitizeMediaFilename(take.rawFilename || take.filename);
  const baseFile = recDir && baseName ? safeResolveInside(recDir, [baseName]) : null;
  if (!baseFile || !fs.existsSync(baseFile)) {
    return res.status(404).json({ error: "فایل خام پایه برای میکس پیدا نشد" });
  }
  if (!take.rawFilename) take.rawFilename = baseName;

  const baseProbe = await probeMediaFile(baseFile, take.durationSec);
  const incomingTl = req.body && typeof req.body.timeline === "object" ? req.body.timeline : take.timeline;
  const normTl = normalizeTimelineForTake({
    durationSec: baseProbe.durationSec || take.durationSec,
    trimIn: 0,
    trimOut: baseProbe.durationSec || take.durationSec,
    timeline: incomingTl,
  }, null);

  const assetById = new Map((manifest.audioLibrary || []).map((a) => [a.id, a]));
  const bgmSources = {};
  const sfxSources = {};

  for (const b of normTl.bgmClips) {
    if (b.muted) continue;
    if (b.assetId && assetById.has(b.assetId)) {
      const asset = assetById.get(b.assetId);
      const safeAsset = sanitizeMediaFilename(asset.filename, AUDIO_LIB_EXTS);
      const assetPath = audioLibDir && safeAsset ? safeResolveInside(audioLibDir, [safeAsset]) : null;
      if (assetPath && fs.existsSync(assetPath)) {
        bgmSources[`asset:${b.assetId}`] = assetPath;
      }
    } else if (b.trackId) {
      try {
        bgmSources[`track:${b.trackId}`] = ensureBuiltinAudioFile("bgm", b.trackId, BUILTIN_AUDIO_CACHE_DIR);
      } catch {
        // ignore invalid trackId
      }
    }
  }

  for (const s of normTl.sfxClips) {
    if (s.muted) continue;
    if (s.assetId && assetById.has(s.assetId)) {
      const asset = assetById.get(s.assetId);
      const safeAsset = sanitizeMediaFilename(asset.filename, AUDIO_LIB_EXTS);
      const assetPath = audioLibDir && safeAsset ? safeResolveInside(audioLibDir, [safeAsset]) : null;
      if (assetPath && fs.existsSync(assetPath)) {
        sfxSources[`asset:${s.assetId}`] = assetPath;
      }
    } else if (s.sfxId) {
      try {
        sfxSources[`sfx:${s.sfxId}`] = ensureBuiltinAudioFile("sfx", s.sfxId, BUILTIN_AUDIO_CACHE_DIR);
      } catch {
        // ignore invalid sfxId
      }
    }
  }

  const imageSources = {};
  const imgDir = path.resolve(projDir, "img");
  if (Array.isArray(normTl.imageClips)) {
    for (const img of normTl.imageClips) {
      if (img.muted) continue;
      const fName = img.filename || (img.url ? path.basename(img.url) : null);
      if (fName) {
        const safe = sanitizeMediaFilename(fName, IMAGE_EXTS);
        const resolved = safe ? safeResolveInside(imgDir, [safe]) : null;
        if (resolved && fs.existsSync(resolved)) {
          imageSources[img.filename] = resolved;
          if (img.url) imageSources[img.url] = resolved;
          if (img.assetId) imageSources[`asset:${img.assetId}`] = resolved;
        }
      }
    }
  }

  const includeVideo = Boolean(baseProbe.hasVideo);
  const outExt = includeVideo ? ".mp4" : ".webm";
  const outId = createTakeId(`mix_s${Number(take.slideIndex || 0) + 1}`);
  const outFilename = sanitizeMediaFilename(`${outId}${outExt}`);
  const outFile = recDir && outFilename ? safeResolveInside(recDir, [outFilename]) : null;
  if (!outFile) {
    return res.status(400).json({ error: "Invalid output filename" });
  }

  const voicePreset = String(req.body?.voicePreset || take.voicePreset || "raw");
  const voicePolishFilter = buildVoicePolishFilter(voicePreset);
  const mixConfig = req.body?.mixConfig
    ? { ...(normTl.mixConfig || {}), ...req.body.mixConfig }
    : normTl.mixConfig;
  normTl.mixConfig = mixConfig;

  try {
    const { args: ffArgs, totalDurationSec } = buildNleMixFfmpegArgs({
      baseFile,
      timeline: normTl,
      bgmSources,
      sfxSources,
      imageSources,
      outputFile: outFile,
      includeVideo,
      hasBaseAudio: baseProbe.hasAudio !== false,
      width: baseProbe.width || take.width || 1280,
      height: baseProbe.height || take.height || 720,
      normalizeAudio: true,
      voicePolishFilter,
      mixConfig,
    });
    await runFfmpeg(ffArgs, 240000);

    if (take.filename && take.filename !== take.rawFilename && take.filename !== outFilename) {
      const prevSafe = sanitizeMediaFilename(take.filename);
      const prevFile = recDir && prevSafe ? safeResolveInside(recDir, [prevSafe]) : null;
      if (prevFile && fs.existsSync(prevFile)) {
        try { fs.unlinkSync(prevFile); } catch { /* ignore */ }
      }
    }

    const outProbe = await probeMediaFile(outFile, totalDurationSec);
    const outPeaks = await extractWaveformPeaks(outFile, 120);
    take.filename = outFilename;
    take.durationSec = outProbe.durationSec || totalDurationSec;
    take.trimIn = 0;
    take.trimOut = take.durationSec;
    take.hasVideo = outProbe.hasVideo;
    take.hasAudio = outProbe.hasAudio;
    take.width = outProbe.width || take.width;
    take.height = outProbe.height || take.height;
    take.peaks = outPeaks;
    take.hasMix = true;
    take.voicePreset = voicePreset;
    take.timeline = normTl;
    take.timelineRenderedAt = new Date().toISOString();

    writeRecordingManifest(projDir, manifest);
    const projSlug = encodeURIComponent(path.basename(projDir));
    const hydrated = hydrateManifest(manifest, path.basename(projDir), projDir);
    res.json({
      ok: true,
      take: {
        ...take,
        effectiveSec: computeEffectiveDuration(take),
        mediaUrl: `/api/projects/${projSlug}/recordings/media/${encodeURIComponent(take.filename)}`,
        hasMix: true,
      },
      manifest: hydrated,
    });
  } catch (err) {
    res.status(500).json({ error: `خطای FFmpeg در اعمال تدوین تایم‌لاین: ${err.message}` });
  }
});

app.post("/api/projects/:name/recordings/:takeId/auto-trim-silence", express.json({ limit: "1mb" }), async (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;
  const takeId = sanitizeSegmentId(req.params.takeId);
  if (!takeId) return res.status(400).json({ error: "Invalid take ID" });

  const manifest = readRecordingManifest(projDir);
  const take = manifest.takes.find((t) => t.id === takeId);
  if (!take) return res.status(404).json({ error: "Take not found" });

  const recDir = getRecordingsDir(projDir);
  const baseName = sanitizeMediaFilename(take.rawFilename || take.filename);
  const baseFile = recDir && baseName ? safeResolveInside(recDir, [baseName]) : null;
  if (!baseFile || !fs.existsSync(baseFile)) {
    return res.status(404).json({ error: "فایل پایه برای تشخیص سکوت پیدا نشد" });
  }
  if (!take.rawFilename) take.rawFilename = baseName;

  try {
    const baseProbe = await probeMediaFile(baseFile, take.durationSec);
    const dur = Math.max(0.2, baseProbe.durationSec || take.durationSec || 1);
    const preset = String(req.body?.preset || "balanced");
    const result = await detectSpeechSegments(baseFile, dur, {
      preset,
      minSilenceDur: req.body?.minSilenceDur,
      noiseDb: req.body?.noiseDb,
      padBeforeSec: req.body?.padBeforeSec,
      padAfterSec: req.body?.padAfterSec,
      adaptive: req.body?.adaptive !== false,
    });

    take.silenceAnalysis = {
      preset,
      silences: result.silences || [],
      speechSegments: result.speechSegments || [],
      keptSec: result.keptSec,
      removedSec: result.removedSec,
      adaptiveNoiseDb: result.adaptiveNoiseDb,
      overTrimProtected: Boolean(result.overTrimProtected),
      analyzedAt: new Date().toISOString(),
    };
    if (result.telemetry) {
      take.telemetry = result.telemetry;
    }

    const voiceClips = buildJumpCutVoiceClips(result.speechSegments, { baseTitle: "گفتار" });
    const existingTl = take.timeline && typeof take.timeline === "object" ? take.timeline : {};
    const normTl = normalizeTimelineForTake({
      durationSec: dur,
      trimIn: 0,
      trimOut: dur,
      timeline: {
        voiceClips,
        bgmClips: Array.isArray(existingTl.bgmClips) ? existingTl.bgmClips : [],
        sfxClips: Array.isArray(existingTl.sfxClips) ? existingTl.sfxClips : [],
      },
    }, null);
    take.timeline = normTl;

    // Optional immediate render/bake (applyNow) so the main player & waveform immediately play the pause-free audio
    let bakedNow = false;
    const wantApplyNow = req.body?.applyNow === true;
    if (wantApplyNow && result.silences.length > 0 && !result.overTrimProtected && result.removedSec >= 0.15) {
      const includeVideo = Boolean(baseProbe.hasVideo);
      const outExt = includeVideo ? ".mp4" : ".webm";
      const outId = createTakeId(`autocut_s${Number(take.slideIndex || 0) + 1}`);
      const outFilename = sanitizeMediaFilename(`${outId}${outExt}`);
      const outFile = recDir && outFilename ? safeResolveInside(recDir, [outFilename]) : null;
      if (outFile) {
        const voicePreset = String(req.body?.voicePreset || take.voicePreset || "raw");
        const voicePolishFilter = buildVoicePolishFilter(voicePreset);
        const { args: ffArgs, totalDurationSec } = buildNleMixFfmpegArgs({
          baseFile,
          timeline: {
            voiceClips,
            bgmClips: [],
            sfxClips: [],
          },
          bgmSources: {},
          sfxSources: {},
          outputFile: outFile,
          includeVideo,
          hasBaseAudio: baseProbe.hasAudio !== false,
          width: baseProbe.width || take.width || 1280,
          height: baseProbe.height || take.height || 720,
          normalizeAudio: true,
          voicePolishFilter,
        });
        await runFfmpeg(ffArgs, 240000);

        if (take.filename && take.filename !== take.rawFilename && take.filename !== outFilename) {
          const prevSafe = sanitizeMediaFilename(take.filename);
          const prevFile = recDir && prevSafe ? safeResolveInside(recDir, [prevSafe]) : null;
          if (prevFile && fs.existsSync(prevFile)) {
            try { fs.unlinkSync(prevFile); } catch { /* ignore */ }
          }
        }

        const outProbe = await probeMediaFile(outFile, totalDurationSec);
        const outPeaks = await extractWaveformPeaks(outFile, 120);
        take.filename = outFilename;
        take.durationSec = outProbe.durationSec || totalDurationSec;
        take.trimIn = 0;
        take.trimOut = take.durationSec;
        take.hasVideo = outProbe.hasVideo;
        take.hasAudio = outProbe.hasAudio;
        take.width = outProbe.width || take.width;
        take.height = outProbe.height || take.height;
        take.peaks = outPeaks;
        take.hasMix = true;
        take.timelineRenderedAt = new Date().toISOString();
        bakedNow = true;
      }
    }

    writeRecordingManifest(projDir, manifest);
    const projSlug = encodeURIComponent(path.basename(projDir));
    const hydrated = hydrateManifest(manifest, path.basename(projDir), projDir);
    res.json({
      ok: true,
      bakedNow,
      cutsCount: result.silences.length,
      silences: result.silences,
      speechSegments: result.speechSegments,
      keptSec: result.keptSec,
      removedSec: result.removedSec,
      adaptiveNoiseDb: result.adaptiveNoiseDb,
      overTrimProtected: Boolean(result.overTrimProtected),
      telemetry: result.telemetry || take.telemetry || null,
      take: {
        ...take,
        effectiveSec: computeEffectiveDuration(take),
        mediaUrl: `/api/projects/${projSlug}/recordings/media/${encodeURIComponent(take.filename)}`,
        hasMix: Boolean(take.hasMix && take.rawFilename),
      },
      manifest: hydrated,
    });
  } catch (err) {
    res.status(500).json({ error: `خطا در تشخیص سکوت خودکار: ${err.message}` });
  }
});

app.post("/api/projects/:name/recordings/:takeId/telemetry", express.json({ limit: "512kb" }), async (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;
  const takeId = sanitizeSegmentId(req.params.takeId);
  if (!takeId) return res.status(400).json({ error: "Invalid take ID" });

  const manifest = readRecordingManifest(projDir);
  const take = manifest.takes.find((t) => t.id === takeId);
  if (!take) return res.status(404).json({ error: "Take not found" });

  const recDir = getRecordingsDir(projDir);
  const targetName = sanitizeMediaFilename(take.filename || take.rawFilename);
  const targetFile = recDir && targetName ? safeResolveInside(recDir, [targetName]) : null;
  if (!targetFile || !fs.existsSync(targetFile)) {
    return res.status(404).json({ error: "فایل صوتی برداشت برای آنالیز پیدا نشد" });
  }

  try {
    const telemetry = await analyzeAudioTelemetry(targetFile);
    take.telemetry = telemetry;
    writeRecordingManifest(projDir, manifest);
    res.json({
      ok: true,
      takeId: take.id,
      telemetry,
    });
  } catch (err) {
    res.status(500).json({ error: `خطا در آنالیز LUFS و کیفیت صدا: ${err.message}` });
  }
});

app.delete("/api/projects/:name/recordings/:takeId", (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;
  const takeId = sanitizeSegmentId(req.params.takeId);
  if (!takeId) return res.status(400).json({ error: "Invalid take ID" });

  const manifest = readRecordingManifest(projDir);
  const idx = manifest.takes.findIndex((t) => t.id === takeId);
  if (idx === -1) return res.status(404).json({ error: "Take not found" });

  const [removed] = manifest.takes.splice(idx, 1);
  const recDir = getRecordingsDir(projDir);
  for (const cand of [removed.filename, removed.rawFilename]) {
    if (!cand) continue;
    const safeFile = sanitizeMediaFilename(cand);
    const target = recDir && safeFile ? safeResolveInside(recDir, [safeFile]) : null;
    if (target && fs.existsSync(target)) {
      try { fs.unlinkSync(target); } catch { /* ignore */ }
    }
  }
  const slideKey = String(removed.slideIndex);
  if (manifest.activeTakeBySlide[slideKey] === removed.id) {
    const replacement = manifest.takes.filter((t) => Number(t.slideIndex) === removed.slideIndex).pop();
    if (replacement) manifest.activeTakeBySlide[slideKey] = replacement.id;
    else delete manifest.activeTakeBySlide[slideKey];
  }
  writeRecordingManifest(projDir, manifest);
  res.json({ ok: true, manifest: hydrateManifest(manifest, path.basename(projDir), projDir) });
});

app.get("/api/projects/:name/recordings/media/:filename", (req, res) => {
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;
  const recDir = getRecordingsDir(projDir);
  const safeFile = sanitizeMediaFilename(req.params.filename);
  const target = recDir && safeFile ? safeResolveInside(recDir, [safeFile]) : null;
  if (!target || !fs.existsSync(target) || !fs.statSync(target).isFile()) {
    return res.status(404).json({ error: "Recording file not found" });
  }
  res.sendFile(target);
});

/* ---------------------------------------------------------------- Built-in & Custom Audio Library API */
app.get("/api/audio-lib/builtin/:kind/:filename", (req, res) => {
  const kind = String(req.params.kind || "").toLowerCase();
  if (kind !== "bgm" && kind !== "sfx") {
    return res.status(400).json({ error: "Invalid audio kind" });
  }
  const rawName = String(req.params.filename || "");
  const rawId = rawName.endsWith(".wav") ? rawName.slice(0, -4) : rawName;
  const safeId = sanitizeSegmentId(rawId);
  if (!safeId) return res.status(400).json({ error: "Invalid audio ID" });
  try {
    const wavPath = ensureBuiltinAudioFile(kind, safeId, BUILTIN_AUDIO_CACHE_DIR);
    res.setHeader("Cache-Control", "public, max-age=3600");
    res.sendFile(wavPath);
  } catch (err) {
    res.status(400).json({ error: err.message });
  }
});

app.get("/api/projects/:name/audio-lib", (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;
  if (!findProjectYaml(projDir)) {
    return res.status(404).json({ error: "Project not found" });
  }
  const manifest = readRecordingManifest(projDir);
  const hydrated = hydrateManifest(manifest, path.basename(projDir), projDir);
  res.json({
    ok: true,
    builtinBgm: BUILTIN_BGM_TRACKS.map((t) => ({
      ...t,
      label: t.title || t.id,
      mediaUrl: `/api/audio-lib/builtin/bgm/${encodeURIComponent(t.id)}.wav`,
    })),
    assets: hydrated.audioLibrary || [],
  });
});

app.post(
  "/api/projects/:name/audio-lib/upload",
  express.raw({ type: "*/*", limit: MAX_RECORDING_BYTES }),
  async (req, res) => {
    res.setHeader("Cache-Control", "no-store");
    const projDir = resolveProjectDir(req.params.name, res);
    if (!projDir) return;
    if (!findProjectYaml(projDir)) {
      return res.status(404).json({ error: "Project not found" });
    }
    const body = Buffer.isBuffer(req.body) ? req.body : Buffer.alloc(0);
    if (body.length === 0) {
      return res.status(400).json({ error: "Empty audio file" });
    }
    const kind = String(req.query.kind || "bgm") === "sfx" ? "sfx" : "bgm";
    const rawExt = String(req.query.ext || ".mp3").trim().toLowerCase();
    const ext = rawExt.startsWith(".") ? rawExt : `.${rawExt}`;
    if (!AUDIO_LIB_EXTS.has(ext)) {
      return res.status(400).json({ error: `فرمت صوتی پشتیبانی نمی‌شود: ${ext}` });
    }
    const label = String(req.query.label || "فایل صوتی").slice(0, 64);
    const audioDir = getAudioLibDir(projDir);
    fs.mkdirSync(audioDir, { recursive: true });
    const assetId = createTakeId(kind === "sfx" ? "usfx" : "ubgm");
    const filename = sanitizeMediaFilename(`${assetId}${ext}`, AUDIO_LIB_EXTS);
    const targetFile = filename ? safeResolveInside(audioDir, [filename]) : null;
    if (!targetFile) {
      return res.status(400).json({ error: "Invalid audio filename" });
    }
    atomicWriteBytes(targetFile, body);
    const probe = await probeMediaFile(targetFile, 2);
    const manifest = readRecordingManifest(projDir);
    const asset = {
      id: assetId,
      kind,
      label,
      filename,
      durationSec: Math.max(0.2, probe.durationSec || 2),
      createdAt: new Date().toISOString(),
    };
    manifest.audioLibrary = Array.isArray(manifest.audioLibrary) ? manifest.audioLibrary : [];
    manifest.audioLibrary.unshift(asset);
    writeRecordingManifest(projDir, manifest);
    const hydrated = hydrateManifest(manifest, path.basename(projDir), projDir);
    const hydratedAsset = (hydrated.audioLibrary || []).find((a) => a.id === assetId) || asset;
    res.status(201).json({
      ok: true,
      asset: hydratedAsset,
      audioLibrary: hydrated.audioLibrary || [],
    });
  }
);

app.delete("/api/projects/:name/audio-lib/:assetId", (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;
  const assetId = sanitizeSegmentId(req.params.assetId);
  if (!assetId) return res.status(400).json({ error: "Invalid asset ID" });

  const manifest = readRecordingManifest(projDir);
  manifest.audioLibrary = Array.isArray(manifest.audioLibrary) ? manifest.audioLibrary : [];
  const idx = manifest.audioLibrary.findIndex((a) => a.id === assetId);
  if (idx === -1) return res.status(404).json({ error: "Audio asset not found" });

  const [removed] = manifest.audioLibrary.splice(idx, 1);
  const audioDir = getAudioLibDir(projDir);
  const safeFile = sanitizeMediaFilename(removed.filename, AUDIO_LIB_EXTS);
  const target = audioDir && safeFile ? safeResolveInside(audioDir, [safeFile]) : null;
  if (target && fs.existsSync(target)) {
    try { fs.unlinkSync(target); } catch { /* ignore */ }
  }
  writeRecordingManifest(projDir, manifest);
  const hydrated = hydrateManifest(manifest, path.basename(projDir), projDir);
  res.json({ ok: true, audioLibrary: hydrated.audioLibrary || [] });
});

app.get("/api/projects/:name/audio-lib/media/:filename", (req, res) => {
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;
  const audioDir = getAudioLibDir(projDir);
  const safeFile = sanitizeMediaFilename(req.params.filename, AUDIO_LIB_EXTS);
  const target = audioDir && safeFile ? safeResolveInside(audioDir, [safeFile]) : null;
  if (!target || !fs.existsSync(target) || !fs.statSync(target).isFile()) {
    return res.status(404).json({ error: "Audio asset not found" });
  }
  res.sendFile(target);
});

app.get("/api/projects/:name/captions.srt", (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;
  const yamlPath = findProjectYaml(projDir);
  if (!yamlPath) {
    return res.status(404).json({ error: "Project not found" });
  }
  const manifest = readRecordingManifest(projDir);
  let slides = [];
  try {
    const raw = fs.readFileSync(yamlPath, "utf-8");
    const parsed = (yamlPath.endsWith(".json") ? JSON.parse(raw) : yaml.load(raw)) || {};
    slides = Array.isArray(parsed.slides) ? parsed.slides : [];
  } catch {
    slides = [];
  }
  const plan = buildStitchPlan(manifest, slides, {});
  const cues = buildProjectCaptions({ slides, segments: plan.segments });
  const srtText = formatSrt(cues);
  res.setHeader("Content-Type", "text/plain; charset=utf-8");
  if (req.query.download === "1") {
    res.setHeader("Content-Disposition", `attachment; filename="${path.basename(projDir)}_captions.srt"`);
  }
  res.send(srtText);
});

app.post("/api/projects/:name/thumbnail", express.json({ limit: "1mb" }), async (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;
  const yamlPath = findProjectYaml(projDir);
  if (!yamlPath) {
    return res.status(404).json({ error: "Project not found" });
  }

  let parsed = {};
  try {
    const raw = fs.readFileSync(yamlPath, "utf-8");
    parsed = (yamlPath.endsWith(".json") ? JSON.parse(raw) : yaml.load(raw)) || {};
  } catch {
    parsed = {};
  }
  const slides = Array.isArray(parsed.slides) ? parsed.slides : [];
  if (!slides.length) {
    return res.status(400).json({ error: "هیچ اسلایدی در پروژه پیدا نشد" });
  }
  const slideIndex = Math.max(0, Math.min(slides.length - 1, Number(req.body?.slideIndex ?? 0) || 0));
  const slide = slides[slideIndex];
  const expDir = getExportsDir(projDir);
  fs.mkdirSync(expDir, { recursive: true });
  const thumbId = createTakeId("thumb");
  const filename = `${thumbId}.png`;
  const target = safeResolveInside(expDir, [filename]);
  if (!target) return res.status(400).json({ error: "Invalid thumbnail path" });

  let session = null;
  try {
    session = await createStageRenderSession({ baseUrl: `http://127.0.0.1:${PORT}` });
    await session.renderSlideThumbnail({
      slide,
      theme: parsed.theme || "khordegir-dark",
      format: "16:9",
      livingStage: parsed.living_stage || null,
      projectSlug: path.basename(projDir),
      width: 1280,
      height: 720,
      outputPath: target,
    });
    const projSlug = encodeURIComponent(path.basename(projDir));
    res.json({
      ok: true,
      filename,
      slideIndex,
      url: `/api/projects/${projSlug}/exports/${encodeURIComponent(filename)}`,
    });
  } catch (err) {
    res.status(500).json({ error: `خطا در ساخت تامبنیل یوتیوب: ${err.message}` });
  } finally {
    if (session) await session.close().catch(() => {});
  }
});

async function handleProjectPdfExport(req, res) {
  res.setHeader("Cache-Control", "no-store");
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;
  const yamlPath = findProjectYaml(projDir);
  if (!yamlPath) {
    return res.status(404).json({ error: "Project not found" });
  }

  let parsed = {};
  try {
    const raw = fs.readFileSync(yamlPath, "utf-8");
    parsed = (yamlPath.endsWith(".json") ? JSON.parse(raw) : yaml.load(raw)) || {};
  } catch {
    parsed = {};
  }

  // Allow live unsaved project payload from POST body
  const bodyProject = req.body && typeof req.body === "object" ? req.body : {};
  const slides = Array.isArray(bodyProject.slides) && bodyProject.slides.length > 0
    ? bodyProject.slides
    : (Array.isArray(parsed.slides) ? parsed.slides : []);
  if (!slides.length) {
    return res.status(400).json({ error: "هیچ اسلایدی در پروژه برای ساخت PDF پیدا نشد" });
  }

  const theme = String(bodyProject.theme || parsed.theme || "khordegir-dark").trim();
  const format = String(bodyProject.format || req.query.format || parsed.format || "16:9").trim();
  const livingStage = bodyProject.livingStage || bodyProject.living_stage || parsed.livingStage || parsed.living_stage || null;
  const deckTitle = String(bodyProject.title || parsed.title || path.basename(projDir)).trim();

  let width = 1280;
  let height = 720;
  if (format === "9:16") {
    width = 720;
    height = 1280;
  } else if (format === "1:1") {
    width = 1080;
    height = 1080;
  }

  const expDir = getExportsDir(projDir);
  fs.mkdirSync(expDir, { recursive: true });
  const projBase = path.basename(projDir).replace(/[^a-zA-Z0-9_-]/g, "_") || "slides";
  const filename = `${projBase}-slides.pdf`;
  const target = safeResolveInside(expDir, [filename]);
  if (!target) return res.status(400).json({ error: "Invalid PDF output path" });

  let session = null;
  try {
    session = await createStageRenderSession({ baseUrl: `http://127.0.0.1:${PORT}` });
    const jpegBuffers = [];
    for (let i = 0; i < slides.length; i += 1) {
      const s = slides[i];
      if (!s || typeof s !== "object") continue;
      const buf = await session.renderSlideThumbnail({
        slide: s,
        theme,
        format,
        livingStage,
        projectSlug: path.basename(projDir),
        width,
        height,
        timeSec: 2.2,
        formatExt: "jpeg",
      });
      jpegBuffers.push(buf);
    }

    const pdfBuf = buildPdfFromJpegBuffers(jpegBuffers, {
      widthPx: width,
      heightPx: height,
      title: deckTitle,
    });
    fs.writeFileSync(target, pdfBuf);

    if (req.method === "GET" || req.query.direct === "1") {
      res.setHeader("Content-Type", "application/pdf");
      res.setHeader("Content-Disposition", `attachment; filename="${filename}"`);
      return res.send(pdfBuf);
    }

    const projSlug = encodeURIComponent(path.basename(projDir));
    return res.json({
      ok: true,
      filename,
      pageCount: jpegBuffers.length,
      bytes: pdfBuf.length,
      url: `/api/projects/${projSlug}/exports/${encodeURIComponent(filename)}?download=1`,
    });
  } catch (err) {
    return res.status(500).json({ error: `خطا در خروجی PDF اسلایدها: ${err.message}` });
  } finally {
    if (session) await session.close().catch(() => {});
  }
}

app.post("/api/projects/:name/export-pdf", express.json({ limit: "10mb" }), handleProjectPdfExport);
app.get("/api/projects/:name/export-pdf", handleProjectPdfExport);

// Logo watermark for exports: the Studio's Preferences → Logo (<project>/studio-prefs.json) are the defaults,
// the export request may override them. Default logo: the bundled Mazda Podcast crest (transparent PNG; the channel was English Convey until 2026-12-17).
const DEFAULT_LOGO_FILE = path.join(PKG_ROOT, "assets", "logos", "mazda-media-512.png");

function resolveLogoWatermark(projDir, overrides = {}) {
  let prefs = {};
  try {
    prefs = JSON.parse(fs.readFileSync(path.join(projDir, "studio-prefs.json"), "utf-8")) || {};
  } catch {
    prefs = {};
  }
  const spec = normalizeLogoWatermark(prefs, overrides);
  let filePath = DEFAULT_LOGO_FILE;
  if (spec.logoFile && LOGO_EXTS.has(path.extname(spec.logoFile).toLowerCase())) {
    const own = safeResolveInside(projDir, [spec.logoFile]);
    if (own && fs.existsSync(own)) filePath = own;
  }
  if (!fs.existsSync(filePath)) spec.enabled = false;
  return { ...spec, filePath, custom: filePath !== DEFAULT_LOGO_FILE };
}

app.get("/api/projects/:name/logo-watermark", (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;
  const wm = resolveLogoWatermark(projDir);
  res.json({
    ok: true,
    enabled: wm.enabled,
    opacity: wm.opacity,
    sizePct: wm.sizePct,
    marginPct: wm.marginPct,
    logoName: wm.custom ? path.basename(wm.filePath) : "Mazda Podcast",
    imageUrl: `/api/projects/${encodeURIComponent(path.basename(projDir))}/logo-watermark/image`,
  });
});

app.get("/api/projects/:name/logo-watermark/image", (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;
  const wm = resolveLogoWatermark(projDir);
  if (!fs.existsSync(wm.filePath)) return res.status(404).json({ error: "logo not found" });
  res.sendFile(wm.filePath);
});

app.post("/api/projects/:name/recordings/stitch-export", express.json({ limit: "1mb" }), async (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;
  const yamlPath = findProjectYaml(projDir);
  if (!yamlPath) {
    return res.status(404).json({ error: "Project not found" });
  }

  const body = req.body && typeof req.body === "object" ? req.body : {};
  const fmt = EXPORT_FORMATS.has(String(body.format || "mp4").toLowerCase())
    ? String(body.format || "mp4").toLowerCase()
    : "mp4";
  const resolution = String(body.resolution || "1920x1080");
  const crossfadeSec = Math.max(0, Math.min(0.45, Number(body.crossfadeSec ?? 0.12)));
  const normalizeAudio = body.normalizeAudio !== false;
  const renderMode = ["animated", "fast", "solid"].includes(String(body.renderMode || "animated"))
    ? String(body.renderMode || "animated")
    : "animated";
  const cameraMode = ["auto", "pip", "cam_only", "slide_only"].includes(String(body.cameraMode || "auto"))
    ? String(body.cameraMode || "auto")
    : "auto";
  const voicePreset = String(body.voicePreset || "youtube-crisp");
  const captionStyle = ["none", "youtube-clean", "shorts-bold", "minimal"].includes(String(body.captionStyle || "youtube-clean"))
    ? String(body.captionStyle || "youtube-clean")
    : "youtube-clean";
  const rawTransition = String(body.videoTransition || "fade");
  const videoTransition = VIDEO_TRANSITION_TYPES.has(rawTransition) ? rawTransition : "fade";
  const colorGrade = String(body.colorGrade || "none");
  const pacingMultiplier = Math.max(0.75, Math.min(1.5, Number(body.pacingMultiplier) || 1.0));
  const logoWm = resolveLogoWatermark(projDir, body.logoWatermark);

  const manifest = readRecordingManifest(projDir);
  let parsedYaml = {};
  let slides = [];
  try {
    const raw = fs.readFileSync(yamlPath, "utf-8");
    parsedYaml = (yamlPath.endsWith(".json") ? JSON.parse(raw) : yaml.load(raw)) || {};
    slides = Array.isArray(parsedYaml.slides) ? parsedYaml.slides : [];
  } catch {
    slides = [];
  }

  const plan = buildStitchPlan(manifest, slides, {
    takeIds: Array.isArray(body.takeIds) ? body.takeIds : null,
    crossfadeSec,
  });
  if (!plan.segments.length) {
    return res.status(400).json({ error: "هیچ برداشت فعالی برای مونتاژ پیدا نشد. ابتدا حداقل یک اسلاید را ضبط کنید." });
  }

  const recDir = getRecordingsDir(projDir);
  const expDir = getExportsDir(projDir);
  const audioLibDir = getAudioLibDir(projDir);
  fs.mkdirSync(expDir, { recursive: true });

  const segmentFiles = [];
  for (const seg of plan.segments) {
    const safeFile = sanitizeMediaFilename(seg.filename);
    const full = recDir && safeFile ? safeResolveInside(recDir, [safeFile]) : null;
    if (!full || !fs.existsSync(full)) {
      return res.status(404).json({ error: `فایل برداشت ${seg.filename} پیدا نشد` });
    }
    segmentFiles.push({ ...seg, filePath: full, renderedSlidePath: null });
  }

  const exportId = createTakeId("studio_export");
  const outFilename = `${exportId}.${fmt}`;
  const outFile = safeResolveInside(expDir, [outFilename]);
  if (!outFile) {
    return res.status(400).json({ error: "Invalid export filename" });
  }

  // Optional Global Project BGM resolution with Full Timeline Range (Start, End, Source Offset, Fade-In, Fade-Out, Volume, Ducking)
  let globalBgm = null;
  const rawBgmSpec = String(body.globalBgmTrack || "").trim();
  const bgmVolume = Math.max(0.02, Math.min(1.0, Number(body.globalBgmVolume ?? 0.20)));
  const bgmDucking = Math.max(0, Math.min(0.95, Number(body.globalBgmDucking ?? 0.65)));
  const bgmStartSec = Math.max(0, Number(body.globalBgmStartSec ?? 0) || 0);
  const rawEndSec = Number(body.globalBgmEndSec);
  const bgmEndSec = Number.isFinite(rawEndSec) && rawEndSec > 0 ? rawEndSec : 0;
  const bgmOffsetSec = Math.max(0, Number(body.globalBgmOffsetSec ?? 0) || 0);
  const bgmFadeInSec = Math.max(0, Math.min(15, Number(body.globalBgmFadeInSec ?? 1.5)));
  const bgmFadeOutSec = Math.max(0, Math.min(15, Number(body.globalBgmFadeOutSec ?? 1.8)));

  if (rawBgmSpec) {
    let bgmPath = null;
    if (rawBgmSpec.startsWith("asset:")) {
      const aId = sanitizeSegmentId(rawBgmSpec.slice(6));
      const asset = (manifest.audioLibrary || []).find((a) => a.id === aId);
      const safeA = asset ? sanitizeMediaFilename(asset.filename, AUDIO_LIB_EXTS) : null;
      const p = audioLibDir && safeA ? safeResolveInside(audioLibDir, [safeA]) : null;
      if (p && fs.existsSync(p)) bgmPath = p;
    } else {
      const tId = sanitizeSegmentId(rawBgmSpec.startsWith("track:") ? rawBgmSpec.slice(6) : rawBgmSpec);
      if (tId) {
        try { bgmPath = ensureBuiltinAudioFile("bgm", tId, BUILTIN_AUDIO_CACHE_DIR); } catch {}
      }
    }
    if (bgmPath) {
      const bgmVocalCarveDb = Math.max(-12, Math.min(0, Number(body.globalBgmVocalCarveDb ?? -4.5)));
      const bgmDuckProfile = String(body.globalBgmDuckProfile || "smooth_podcast");
      globalBgm = {
        filePath: bgmPath,
        volume: bgmVolume,
        ducking: bgmDucking,
        vocalCarveDb: bgmVocalCarveDb,
        duckProfile: bgmDuckProfile,
        timelineStartSec: bgmStartSec,
        timelineEndSec: bgmEndSec > bgmStartSec + 0.1 ? bgmEndSec : undefined,
        sourceOffsetSec: bgmOffsetSec,
        fadeInSec: bgmFadeInSec,
        fadeOutSec: bgmFadeOutSec,
      };
    }
  }

  const workTmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "khordegir-stitch-"));
  let renderSession = null;

  try {
    const { width, height } = parseResolution(resolution);
    const aspectFmt = resolveSlideAspectFormat(width, height);

    // 1) Render real Khordegir animated slides for segments that display slide visuals
    if (fmt !== "wav" && renderMode !== "solid" && slides.length > 0) {
      const needsStage = segmentFiles.some((seg) => {
        if (cameraMode === "cam_only") return false;
        if (seg.hasVideo && cameraMode === "auto" && seg.layout === "CAM") return false;
        return Boolean(slides[seg.slideIndex]);
      });

      if (needsStage) {
        try {
          renderSession = await createStageRenderSession({ baseUrl: `http://127.0.0.1:${PORT}` });
          for (let i = 0; i < segmentFiles.length; i += 1) {
            const seg = segmentFiles[i];
            if (cameraMode === "cam_only") continue;
            if (seg.hasVideo && cameraMode === "auto" && seg.layout === "CAM") continue;
            const slideObj = slides[seg.slideIndex];
            if (!slideObj) continue;
            const slideMp4 = path.join(workTmpDir, `slide_${i}.mp4`);
            await renderSession.renderSlideVideo({
              slide: slideObj,
              theme: parsedYaml.theme || "khordegir-dark",
              format: aspectFmt,
              livingStage: parsedYaml.living_stage || null,
              projectSlug: path.basename(projDir),
              width,
              height,
              durationSec: seg.effectiveSec,
              outputPath: slideMp4,
              fastMode: renderMode === "fast",
              captureFps: 12,
            });
            seg.renderedSlidePath = slideMp4;
          }
        } catch (stageErr) {
          console.warn("Stage visual render warning (falling back cleanly):", stageErr.message);
        } finally {
          if (renderSession) {
            await renderSession.close().catch(() => {});
            renderSession = null;
          }
        }
      }
    }

    // 2) Auto-generate SRT & ASS Captions
    const cues = buildProjectCaptions({
      slides,
      segments: segmentFiles,
      maxWordsPerChunk: aspectFmt === "9:16" ? 5 : 7,
    });
    let subtitleFilter = "";
    let srtFilename = null;
    if (cues.length) {
      const srtText = formatSrt(cues);
      if (srtText) {
        srtFilename = `${exportId}.srt`;
        const srtExportFile = safeResolveInside(expDir, [srtFilename]);
        if (srtExportFile) fs.writeFileSync(srtExportFile, srtText, "utf-8");
      }
      if (fmt !== "wav" && captionStyle !== "none") {
        const assText = formatAss(cues, { width, height, stylePreset: captionStyle });
        const assTmpFile = path.join(workTmpDir, "captions.ass");
        fs.writeFileSync(assTmpFile, assText, "utf-8");
        subtitleFilter = buildAssSubtitleFilter(assTmpFile);
      }
    }

    const voicePolishFilter = buildVoicePolishFilter(voicePreset);
    const ffArgs = buildStitchExportFfmpegArgs({
      segmentFiles,
      outputFile: outFile,
      format: fmt,
      resolution,
      crossfadeSec,
      normalizeAudio,
      cameraMode,
      voicePolishFilter,
      globalBgm,
      subtitleFilter,
      videoTransition,
      colorGrade,
      pacingMultiplier,
      logoWatermark: logoWm.enabled && fmt !== "wav" ? logoWm : null,
    });
    await runFfmpeg(ffArgs, 300000);
    const outProbe = await probeMediaFile(outFile);
    const stats = fs.statSync(outFile);
    const projSlug = encodeURIComponent(path.basename(projDir));
    const exportItem = {
      id: exportId,
      filename: outFilename,
      format: fmt,
      resolution,
      renderMode,
      voicePreset,
      captionStyle,
      colorGrade,
      videoTransition,
      pacingMultiplier,
      logoWatermark: logoWm.enabled && fmt !== "wav" ? { opacity: logoWm.opacity, sizePct: logoWm.sizePct, marginPct: logoWm.marginPct } : null,
      globalBgmTrack: rawBgmSpec,
      durationSec: outProbe.durationSec || +(plan.totalEstimatedSec / pacingMultiplier).toFixed(2),
      sizeBytes: stats.size,
      segmentCount: segmentFiles.length,
      crossfadeSec,
      normalizeAudio,
      srtUrl: srtFilename ? `/api/projects/${projSlug}/exports/${encodeURIComponent(srtFilename)}` : null,
      createdAt: new Date().toISOString(),
      url: `/api/projects/${projSlug}/exports/${encodeURIComponent(outFilename)}`,
    };
    manifest.stitchConfig = {
      format: fmt,
      crossfadeSec,
      normalizeAudio,
      resolution,
      renderMode,
      cameraMode,
      voicePreset,
      captionStyle,
      videoTransition,
      colorGrade,
      pacingMultiplier,
      globalBgmTrack: rawBgmSpec,
      globalBgmVolume: bgmVolume,
      globalBgmDucking: bgmDucking,
      globalBgmStartSec: bgmStartSec,
      globalBgmEndSec: bgmEndSec,
      globalBgmOffsetSec: bgmOffsetSec,
      globalBgmFadeInSec: bgmFadeInSec,
      globalBgmFadeOutSec: bgmFadeOutSec,
    };
    manifest.exports.unshift(exportItem);
    manifest.exports = manifest.exports.slice(0, 25);
    writeRecordingManifest(projDir, manifest);

    res.json({
      ok: true,
      exportItem,
      plan,
      manifest: hydrateManifest(manifest, path.basename(projDir), projDir),
    });
  } catch (err) {
    res.status(500).json({ error: `خطای FFmpeg در مونتاژ نهایی: ${err.message}` });
  } finally {
    if (renderSession) await renderSession.close().catch(() => {});
    try { fs.rmSync(workTmpDir, { recursive: true, force: true }); } catch {}
  }
});

app.get("/api/projects/:name/exports/:filename", (req, res) => {
  const projDir = resolveProjectDir(req.params.name, res);
  if (!projDir) return;
  const expDir = getExportsDir(projDir);
  const safeFile = sanitizeMediaFilename(req.params.filename, new Set([".mp4", ".webm", ".wav", ".png", ".jpg", ".srt", ".pdf"]));
  const target = expDir && safeFile ? safeResolveInside(expDir, [safeFile]) : null;
  if (!target || !fs.existsSync(target) || !fs.statSync(target).isFile()) {
    return res.status(404).json({ error: "Export file not found" });
  }
  if (req.query.download === "1") {
    res.setHeader("Content-Disposition", `attachment; filename="${safeFile}"`);
  }
  res.sendFile(target);
});

// Static mounts with trailing-slash normalization and fresh script revalidation
const STATIC_MOUNT_OPTS = {
  fallthrough: false,
  etag: true,
  setHeaders(res, filePath) {
    if (/\.(js|css|html|json|yaml|yml)$/i.test(filePath)) {
      res.setHeader("Cache-Control", "no-cache, must-revalidate");
    }
  },
};

for (const dir of STATIC_DIRS) {
  app.use(`/${dir}`, (req, res, next) => {
    if (req.originalUrl === `/${dir}`) {
      return res.redirect(302, `/${dir}/`);
    }
    next();
  });
  app.use(`/${dir}`, express.static(path.join(PKG_ROOT, dir), STATIC_MOUNT_OPTS));
}

for (const [alias, targetDir] of Object.entries(STATIC_ALIASES)) {
  app.use(`/${alias}`, (req, res, next) => {
    if (req.originalUrl === `/${alias}`) {
      return res.redirect(302, `/${alias}/`);
    }
    next();
  });
  app.use(`/${alias}`, express.static(path.join(PKG_ROOT, targetDir), STATIC_MOUNT_OPTS));
}

app.use("/lib", express.static(path.join(__dirname, "lib"), STATIC_MOUNT_OPTS));

// Fallback 404 JSON
app.use((err, req, res, next) => {
  if (err && err.status === 404) {
    return res.status(404).json({ error: "Not found" });
  }
  if (err && err.type === "entity.too.large") {
    return res.status(413).json({ error: "Payload too large" });
  }
  console.error(err);
  res.status(500).json({ error: "Internal server error" });
});

app.use((req, res) => {
  res.status(404).json({ error: "Not found" });
});

httpServer.keepAliveTimeout = 65000;
httpServer.headersTimeout = 66000;

httpServer.listen(PORT, HOST, () => {
  console.log(`Khordegir Studio server listening on http://${HOST}:${PORT}/editor/`);
});
