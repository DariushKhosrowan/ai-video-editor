import path from "node:path";
import yaml from "js-yaml";
import { IMAGE_EXTS } from "./project.js";

export const BASE_TEMPLATE_VERSION = "1.0";
export const BUNDLE_FORMAT_ID = "khordegir-project-bundle";
export const MAX_IMPORT_ASSETS = 60;
export const MAX_SINGLE_ASSET_BYTES = 10 * 1024 * 1024;
export const MAX_TOTAL_ASSETS_BYTES = 24 * 1024 * 1024;
export const MAX_IMPORT_TEXT_BYTES = 4 * 1024 * 1024;

/**
 * Generates Khordegir Studio's official Base Project Template (video.yaml).
 * Any user or external pipeline following this schema can import their project directly.
 */
export function generateBaseProjectTemplate(options = {}) {
  const lang = String(options.lang || "en").toLowerCase() === "fa" ? "fa" : "en";
  if (lang === "fa") {
    const title = String(options.title || "عنوان ویدیوی من — قالب پایه استودیو خرده‌گیر");
    const theme = String(options.theme || "khordegir-dark");
    return [
      `# قالب پایه پروژه خرده‌گیر استودیو (Khordegir Base Template v${BASE_TEMPLATE_VERSION})`,
      "# این فایل را ویرایش کنید و از دکمه «ایمپورت پروژه» در استودیو بارگذاری نمایید.",
      "# هر اسلاید دارای کلیدهای template، layout (SCAM | SLIDE | CAM)، act و say (متن تله‌پرامپتر) است.",
      `title: ${JSON.stringify(title)}`,
      `theme: ${theme}`,
      "preset: kinetic-hero",
      "transition: soft-fade",
      "duration: 6",
      "logo_text: خرده‌گیر",
      "logo_position: top-left",
      "livingStage:",
      "  background: editorial-blur",
      "  intensity: subtle",
      "podcast:",
      "  show: استودیو خرده‌گیر",
      "  host: نام مجری",
      "slides:",
      "  - template: title_card",
      "    eyebrow: قسمت اول · مقدمه",
      "    title: تیتر اصلی *جذاب* ویدیوی شما",
      "    subtitle: زیرتیتر کوتاه و شفاف برای قلاب ۵ ثانیه اول",
      "    layout: SCAM",
      "    act: 1",
      "    say: سلام! این متن دقیقاً در تله‌پرامپتر استودیو نمایش داده می‌شود تا بدون تپق و با ریتم دقیق ضبط کنید.",
      "  - template: kinetic_text",
      "    eyebrow: قلاب اصلی",
      "    text: 'یک جمله کوتاه و *تأثیرگذار* که مخاطب را نگه می‌دارد.'",
      "    align: center",
      "    layout: SCAM",
      "    act: 1",
      "    say: در این صحنه روی جمله کلیدی مکث کنید و اجازه دهید انیمیشن تایپوگرافی روی تصویر بنشیند.",
      "  - template: split_compare",
      "    eyebrow: مقایسه کلیدی",
      "    title: تفاوت *باور رایج* و واقعیت",
      "    a_icon: 🔴",
      "    a_title: تصور عموم",
      "    a_body: توضیح کوتاه ستون اول",
      "    a_tone: danger",
      "    b_icon: 💡",
      "    b_title: واقعیت پژوهشی",
      "    b_body: توضیح کوتاه ستون دوم",
      "    b_tone: accent",
      "    layout: SCAM",
      "    act: 2",
      "    say: وقتی این دو نگاه را کنار هم می‌گذاریم، دلیل اصلی مشکل خیلی سریع مشخص می‌شود.",
      "  - template: bullet_list",
      "    title: سه نکته عملی برای اجرا",
      "    items:",
      "      - text: نکته اول با *تأکید رنگی*",
      "        tone: accent",
      "      - text: نکته دوم کوتاه و کاربردی",
      "      - text: نکته سوم برای جمع‌بندی",
      "    layout: SCAM",
      "    act: 3",
      "    say: برای جمع‌بندی، این سه گام ساده را همین امروز امتحان کنید و نظرتان را در کامنت بنویسید.",
      "",
    ].join("\n");
  }

  const title = String(options.title || "My YouTube Video — Khordegir Base Project Template");
  const theme = String(options.theme || "english-convey");
  return [
    `# Khordegir Studio Base Project Template (v${BASE_TEMPLATE_VERSION})`,
    "# Prepare your video using this schema, then click 'Import Project' in Khordegir Studio.",
    "# Markup supported in titles/text: *accent*, ~danger~, _muted_, ==highlight==, __underline__, ~~strike~~",
    "# Layouts: SCAM (slide + speaker camera box), SLIDE (full-screen graphics), CAM (camera only)",
    `title: ${JSON.stringify(title)}`,
    `theme: ${theme}`,
    "preset: kinetic-hero",
    "transition: soft-fade",
    "duration: 6",
    "logo_text: MY CHANNEL",
    "logo_position: top-right",
    "livingStage:",
    "  background: editorial-blur",
    "  intensity: subtle",
    "podcast:",
    "  show: My Channel",
    "  host: Host Name",
    "slides:",
    "  - template: kinetic_text",
    "    eyebrow: COLD OPEN · HOOK",
    "    text: 'One crisp sentence that *stops the scroll*.'",
    "    align: center",
    "    layout: SCAM",
    "    act: 1",
    "    say: Open with a vivid scene or sharp question. Everything inside 'say' appears directly in the studio teleprompter so you can record cleanly.",
    "  - template: title_card",
    "    eyebrow: EPISODE 01 · DEEP DIVE",
    "    title: Your *Viral* Video Title Goes Here",
    "    subtitle: Clear promise of what the viewer will understand in the next 8 minutes",
    "    layout: SCAM",
    "    act: 1",
    "    say: Introduce the central question of the video and preview the three ideas you are about to unpack.",
    "  - template: chapter_card",
    "    prefix: 'PART '",
    "    number: '1'",
    "    title: The *First* Big Idea",
    "    subtitle: A short subtitle that frames this chapter",
    "    layout: SCAM",
    "    act: 2",
    "    say: Transition cleanly into Act 2. Pause half a beat while the chapter card lands on screen.",
    "  - template: study_card",
    "    eyebrow: RESEARCH · 2024",
    "    sample: 2,000+ participants",
    "    authors: Author & Co-Author (2024)",
    "    journal: Journal Name",
    "    finding: Summarize the *key finding* in one punchy, visual sentence.",
    "    stats: |",
    "      Baseline: 12% | muted",
    "      Key Result: 77% | accent",
    "    caveat: Briefly note the study's scope or limitation.",
    "    source: Author et al. (2024), Vol. 12, pp. 40-58",
    "    layout: SCAM",
    "    act: 2",
    "    say: Walk through the research evidence calmly, then highlight the caveat so your audience trusts your rigor.",
    "  - template: split_compare",
    "    eyebrow: CONTRAST",
    "    title: What people *expect* vs. what actually happens",
    "    a_icon: '🔴'",
    "    a_title: Common assumption",
    "    a_body: |",
    "      First assumption line",
    "      Second assumption line",
    "    a_tone: danger",
    "    b_icon: '💡'",
    "    b_title: Actual evidence",
    "    b_body: |",
    "      First evidence line",
    "      Second evidence line",
    "    b_tone: accent",
    "    verdict: Keep both sides concise for instant visual scanning",
    "    layout: SCAM",
    "    act: 2",
    "    say: Contrast the myth on the left with the evidence on the right.",
    "  - template: stat_bars",
    "    eyebrow: DATA BREAKDOWN",
    "    title: Key numbers side by *side*",
    "    items: |",
    "      Group A: 14.5",
    "      Group B: 28.0",
    "      *Group C*: 64.2",
    "    highlight: Group C",
    "    max: 80",
    "    suffix: '%'",
    "    decimals: 1",
    "    unit: Clear takeaway caption below the bars.",
    "    layout: SCAM",
    "    act: 3",
    "    say: Point out the jump in Group C and explain why that threshold matters.",
    "  - template: punch_in",
    "    eyebrow: THE TAKEAWAY",
    "    text: '*ONE* CLEAR IDEA'",
    "    caption: Supporting proof or memorable closing line",
    "    tone: accent",
    "    layout: SCAM",
    "    act: 3",
    "    say: Land your punchline slowly and let the viewer absorb it before moving to your closing question.",
    "  - template: bullet_list",
    "    title: Three practical steps to try",
    "    items:",
    "      - text: First concrete habit",
    "        tone: accent",
    "      - text: Second simple adjustment",
    "      - text: Third closing reminder",
    "    layout: SCAM",
    "    act: 3",
    "    say: Wrap up with three actionable steps and end with a question that invites comments.",
    "",
  ].join("\n");
}

/**
 * Generates a safe project directory slug from a freeform title or filename.
 */
export function slugifyProjectName(raw, fallback = "imported-project") {
  const base = String(raw || "")
    .replace(/\.(khordegir\.json|yaml|yml|json|md|markdown)$/i, "")
    .trim()
    .toLowerCase();
  const slug = base
    .replace(/[^\p{L}\p{N}_-]+/gu, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 64);
  if (!slug || slug === "." || slug === ".." || slug.startsWith(".")) {
    return fallback;
  }
  return slug;
}

/**
 * Strict sanitizer for asset filenames coming from bundles or folder uploads.
 * Allows optional single-level `img/` prefix; blocks traversal, nested directories, and non-image extensions.
 */
export function sanitizeBundleAssetName(rawName) {
  if (typeof rawName !== "string") return null;
  let cleaned = rawName.trim();
  if (!cleaned || cleaned.includes("\x00") || cleaned.includes("\\") || cleaned.includes("..")) {
    return null;
  }
  cleaned = cleaned.replace(/^\.\//, "");
  if (cleaned.startsWith("img/")) {
    cleaned = cleaned.slice(4);
  }
  if (!cleaned || cleaned.includes("/")) {
    return null;
  }
  const ext = path.extname(cleaned).toLowerCase();
  if (!IMAGE_EXTS.has(ext)) return null;
  let stem = path.basename(cleaned, path.extname(cleaned));
  stem = stem.replace(/[^\p{L}\p{N}_.-]/gu, "_").replace(/^[._\-\s]+|[._\-\s]+$/g, "");
  if (!stem) stem = "image";
  stem = stem.slice(0, 80);
  return `${stem}${ext}`;
}

/**
 * Detects import format from filename, explicit format hint, and raw content.
 */
export function detectImportFormat({ filename = "", format = "", content = "" } = {}) {
  const hint = String(format || "").trim().toLowerCase();
  if (["yaml", "yml"].includes(hint)) return "yaml";
  if (["bundle", "json", "khordegir"].includes(hint)) return "bundle";
  if (["md", "markdown", "script"].includes(hint)) return "markdown";

  const lowerFile = String(filename || "").trim().toLowerCase();
  if (lowerFile.endsWith(".json")) return "bundle";
  if (lowerFile.endsWith(".md") || lowerFile.endsWith(".markdown")) return "markdown";
  if (lowerFile.endsWith(".yaml") || lowerFile.endsWith(".yml")) return "yaml";

  const trimmed = String(content || "").trim();
  if (trimmed.startsWith("{")) return "bundle";
  if (/^\s*\[SLIDE\s+\d+\s*:/im.test(trimmed) || (/^#\s+/m.test(trimmed) && !/^\s*slides\s*:/m.test(trimmed))) {
    return "markdown";
  }
  return "yaml";
}

function stripMarkdownFormatting(text) {
  return String(text || "")
    .replace(/\[PAUSE\]/gi, "(pause)")
    .replace(/\*\*([^*]+)\*\*/g, "$1")
    .replace(/`([^`]+)`/g, "$1")
    .replace(/\s+/g, " ")
    .trim();
}

function chooseSlideFromCue(cueDesc, cueIndex, act, sayText) {
  const desc = String(cueDesc || "").trim();
  const cleanSay = stripMarkdownFormatting(sayText);
  const lower = desc.toLowerCase();

  // Explicit `template: content` prefix like `study_card | ...` or `title_card: ...`
  const explicitMatch = desc.match(/^([a-z][a-z0-9_-]{2,28})\s*(?:\||:)\s*(.+)$/i);
  if (explicitMatch) {
    const tpl = explicitMatch[1].toLowerCase().replace(/-/g, "_");
    const rest = explicitMatch[2].trim();
    if (tpl === "title_card") {
      return { template: "title_card", title: rest, layout: "SCAM", act, say: cleanSay };
    }
    if (tpl === "chapter_card") {
      return { template: "chapter_card", number: String(act), title: rest, layout: "SCAM", act, say: cleanSay };
    }
    if (tpl === "quote_card" || tpl === "quote") {
      return { template: "quote_card", quote: rest, layout: "SCAM", act, say: cleanSay };
    }
    if (tpl === "punch_in") {
      return { template: "punch_in", text: rest, tone: "accent", layout: "SCAM", act, say: cleanSay };
    }
    if (tpl === "bullet_list") {
      const items = rest.split(/[;•]/).map((x) => x.trim()).filter(Boolean);
      return { template: "bullet_list", title: items[0] || rest, items: items.length > 1 ? items : [rest], layout: "SCAM", act, say: cleanSay };
    }
    if (tpl === "kinetic_text") {
      return { template: "kinetic_text", text: rest, align: "center", layout: "SCAM", act, say: cleanSay };
    }
  }

  if (cueIndex === 0 || /\btitle\b|\bintro\b|\bthumbnail\b/.test(lower)) {
    return {
      template: "title_card",
      eyebrow: `SLIDE ${cueIndex + 1}`,
      title: desc || `Slide ${cueIndex + 1}`,
      layout: "SCAM",
      act,
      say: cleanSay,
    };
  }
  if (/\bforce\s*\d|\bpart\s*\d|\bchapter\b|\bact\s*\d/.test(lower)) {
    const numMatch = desc.match(/\b(\d+)\b/);
    return {
      template: "chapter_card",
      prefix: "PART ",
      number: numMatch ? numMatch[1] : String(act),
      title: desc,
      layout: "SCAM",
      act,
      say: cleanSay,
    };
  }
  if (/\bvs\.?\b|\bcompare\b|\bcontrast\b/.test(lower)) {
    const parts = desc.split(/\bvs\.?\b/i).map((x) => x.trim()).filter(Boolean);
    return {
      template: "split_compare",
      eyebrow: `SLIDE ${cueIndex + 1}`,
      title: desc,
      a_title: parts[0] || "Side A",
      a_body: parts[0] || desc,
      a_tone: "danger",
      b_title: parts[1] || "Side B",
      b_body: parts[1] || "",
      b_tone: "accent",
      layout: "SCAM",
      act,
      say: cleanSay,
    };
  }
  if (/\bquote\b|["“].+["”]/.test(desc)) {
    return {
      template: "quote_card",
      eyebrow: `SLIDE ${cueIndex + 1}`,
      quote: desc.replace(/^quote\s*[:—-]\s*/i, ""),
      tone: "accent",
      layout: "SCAM",
      act,
      say: cleanSay,
    };
  }
  return {
    template: "kinetic_text",
    eyebrow: `SLIDE ${cueIndex + 1}`,
    text: desc || `Slide ${cueIndex + 1}`,
    align: "center",
    layout: "SCAM",
    act,
    say: cleanSay,
  };
}

/**
 * Converts a prepared Markdown script (including YouTube `[SLIDE n: ...]` cue scripts
 * like `script-final.md` or standard heading-based Markdown) into a Khordegir project object.
 */
export function parsePreparedScriptMarkdown(mdText, options = {}) {
  const raw = String(mdText || "").replace(/\r\n/g, "\n").trim();
  if (!raw) {
    throw new Error("Markdown script content is empty");
  }

  const lines = raw.split("\n");
  let title = String(options.title || "").trim();
  const hasPersian = /[\u0600-\u06FF]/.test(raw);
  const theme = String(options.theme || (hasPersian ? "khordegir-dark" : "english-convey"));

  // Extract H1 title if present
  for (const line of lines) {
    const h1 = line.match(/^#\s+(.+)$/);
    if (h1) {
      if (!title) title = h1[1].trim().replace(/^["']|["']$/g, "");
      break;
    }
  }

  const hasSlideCues = /^\s*\[SLIDE\s+\d+\s*:/im.test(raw);
  const slides = [];

  if (hasSlideCues) {
    let act = 1;
    let currentCue = null;
    let buffer = [];

    const flush = () => {
      if (!currentCue) return;
      const sayText = buffer.join(" ").trim();
      slides.push(chooseSlideFromCue(currentCue.desc, slides.length, currentCue.act, sayText));
      currentCue = null;
      buffer = [];
    };

    for (const line of lines) {
      const trimmed = line.trim();
      if (!trimmed || trimmed.startsWith("<!--") || trimmed === "---") continue;

      const h2 = trimmed.match(/^##\s+(.+)$/);
      if (h2) {
        const partNum = h2[1].match(/\b(?:part|act|section|فصل|پرده)\s*(\d+)/i);
        if (partNum) {
          act = Math.max(1, Number.parseInt(partNum[1], 10) || act);
        } else if (slides.length > 0) {
          act += 1;
        }
        continue;
      }

      const cueMatch = trimmed.match(/^\[SLIDE\s+(\d+)\s*:\s*(.+?)\]$/i);
      if (cueMatch) {
        flush();
        currentCue = {
          num: Number.parseInt(cueMatch[1], 10) || slides.length + 1,
          desc: cueMatch[2].trim(),
          act,
        };
        continue;
      }

      if (trimmed.startsWith("# ") || trimmed.startsWith("**Word count") || trimmed.startsWith("> Metadata")) {
        continue;
      }

      if (currentCue) {
        buffer.push(trimmed);
      }
    }
    flush();
  } else {
    // Standard Markdown sections separated by `## Heading` or `---`
    const blocks = raw.split(/\n(?=##\s+|\s*---\s*\n)/g).map((b) => b.trim()).filter(Boolean);
    let act = 1;
    for (const block of blocks) {
      const cleanedBlock = block.replace(/^---\s*/, "").trim();
      if (!cleanedBlock) continue;
      const blines = cleanedBlock.split("\n").map((l) => l.trim()).filter(Boolean);
      if (!blines.length) continue;

      let heading = "";
      let bodyLines = blines;
      if (blines[0].startsWith("#")) {
        heading = blines[0].replace(/^#+\s*/, "").trim();
        bodyLines = blines.slice(1);
        if (blines[0].startsWith("## ")) act = slides.length === 0 ? 1 : act + 1;
      }

      const bullets = bodyLines.filter((l) => /^[-*•]\s+/.test(l)).map((l) => l.replace(/^[-*•]\s+/, "").trim());
      const quoteLines = bodyLines.filter((l) => /^>\s+/.test(l)).map((l) => l.replace(/^>\s+/, "").trim());
      const prose = bodyLines
        .filter((l) => !/^[-*•>]\s+/.test(l))
        .map(stripMarkdownFormatting)
        .join(" ")
        .trim();

      if (slides.length === 0 && heading) {
        slides.push({
          template: "title_card",
          title: heading,
          subtitle: prose.slice(0, 120),
          layout: "SCAM",
          act: 1,
          say: prose || heading,
        });
      } else if (bullets.length >= 2) {
        slides.push({
          template: "bullet_list",
          title: heading || `Key Points ${slides.length + 1}`,
          items: bullets.slice(0, 6),
          layout: "SCAM",
          act,
          say: prose || bullets.join(". "),
        });
      } else if (quoteLines.length > 0) {
        slides.push({
          template: "quote_card",
          eyebrow: heading || undefined,
          quote: quoteLines.join(" "),
          tone: "accent",
          layout: "SCAM",
          act,
          say: prose || quoteLines.join(" "),
        });
      } else {
        slides.push({
          template: "kinetic_text",
          eyebrow: heading || undefined,
          text: heading || prose.slice(0, 110) || `Slide ${slides.length + 1}`,
          align: "center",
          layout: "SCAM",
          act,
          say: prose || heading,
        });
      }
    }
  }

  if (slides.length === 0) {
    throw new Error("No slides could be extracted from the Markdown script");
  }

  return {
    title: title || "Imported Script Project",
    theme,
    preset: "kinetic-hero",
    transition: "soft-fade",
    duration: 6,
    livingStage: { background: "editorial-blur", intensity: "subtle" },
    slides,
  };
}

/**
 * Validates and normalizes an imported project (YAML, portable .khordegir.json bundle, or Markdown script).
 * Returns normalized project data, YAML text, sanitized binary assets, and a structured validation report.
 */
export function validateAndNormalizeProjectImport(payload = {}, options = {}) {
  const registry = options.registry || { names: [], aliasMap: {} };
  const availableThemes = new Set(options.availableThemes || []);
  const tplSet = new Set(registry.names || []);
  const aliasMap = registry.aliasMap || {};

  const filename = String(payload.filename || "").trim();
  const rawContent = payload.content;
  const contentStr = typeof rawContent === "string"
    ? rawContent
    : (rawContent && typeof rawContent === "object" ? JSON.stringify(rawContent) : "");

  if (!contentStr.trim()) {
    return { ok: false, status: 400, error: "Import content is empty" };
  }
  if (Buffer.byteLength(contentStr, "utf8") > MAX_IMPORT_TEXT_BYTES) {
    return { ok: false, status: 413, error: "Import text payload exceeds 4MB limit" };
  }

  const detectedFormat = detectImportFormat({
    filename,
    format: payload.format,
    content: contentStr,
  });

  let parsedData = null;
  let yamlText = "";
  let incomingAssets = Array.isArray(payload.assets) ? [...payload.assets] : [];
  let bundleName = "";

  if (detectedFormat === "bundle") {
    let obj;
    try {
      obj = typeof rawContent === "object" && rawContent !== null ? rawContent : JSON.parse(contentStr);
    } catch (err) {
      return { ok: false, status: 400, error: `Invalid JSON bundle: ${err.message}` };
    }
    if (!obj || typeof obj !== "object" || Array.isArray(obj)) {
      return { ok: false, status: 400, error: "Project bundle must be a JSON object" };
    }
    if (typeof obj.name === "string" && obj.name.trim()) {
      bundleName = obj.name.trim();
    }
    if (typeof obj.yaml === "string" && obj.yaml.trim()) {
      yamlText = obj.yaml;
      try {
        parsedData = yaml.load(yamlText);
      } catch (err) {
        return { ok: false, status: 400, error: `Invalid YAML inside project bundle: ${err.message}` };
      }
    } else if (obj.data && typeof obj.data === "object" && !Array.isArray(obj.data)) {
      parsedData = obj.data;
    } else if (Array.isArray(obj.slides)) {
      parsedData = obj;
    } else {
      return { ok: false, status: 400, error: "JSON bundle must contain 'yaml', 'data', or 'slides'" };
    }
    if (Array.isArray(obj.assets) && obj.assets.length > 0) {
      incomingAssets = [...incomingAssets, ...obj.assets];
    }
  } else if (detectedFormat === "markdown") {
    try {
      parsedData = parsePreparedScriptMarkdown(contentStr, {
        title: payload.title,
        theme: payload.theme,
      });
    } catch (err) {
      return { ok: false, status: 400, error: err.message };
    }
  } else {
    yamlText = contentStr;
    try {
      parsedData = yaml.load(contentStr);
    } catch (err) {
      return { ok: false, status: 400, error: `Invalid YAML: ${err.message}` };
    }
  }

  if (!parsedData || typeof parsedData !== "object" || Array.isArray(parsedData)) {
    return { ok: false, status: 400, error: "Project root must be a YAML/JSON mapping object" };
  }
  if (!Array.isArray(parsedData.slides) || parsedData.slides.length === 0) {
    return { ok: false, status: 400, error: "Project must contain a non-empty 'slides' array" };
  }

  const normalizedData = JSON.parse(JSON.stringify(parsedData));
  const warnings = [];
  const templatesUsed = new Set();
  const unknownTemplates = new Set();
  const acts = new Set();
  let slidesWithSay = 0;
  let totalWords = 0;

  normalizedData.slides = normalizedData.slides.map((rawSlide, idx) => {
    const slide = typeof rawSlide === "string"
      ? { template: "quote", text: rawSlide }
      : (rawSlide && typeof rawSlide === "object" && !Array.isArray(rawSlide) ? rawSlide : {});

    const rawTpl = String(slide.template || slide.type || ("elements" in slide ? "layers" : "quote")).trim();
    const mapped = aliasMap[rawTpl] || rawTpl;
    const canonical = mapped.replace(/-/g, "_");
    slide.template = canonical;
    templatesUsed.add(canonical);

    if (tplSet.size > 0 && !tplSet.has(canonical)) {
      unknownTemplates.add(canonical);
      warnings.push(`Slide ${idx + 1}: unknown template "${canonical}"`);
    }

    const say = typeof slide.say === "string" ? slide.say.trim() : "";
    if (say) {
      slidesWithSay += 1;
      totalWords += say.split(/\s+/).filter(Boolean).length;
    }
    if (slide.act !== undefined && slide.act !== null && slide.act !== "") {
      acts.add(Number.parseInt(slide.act, 10) || 1);
    }
    return slide;
  });

  if (normalizedData.theme && availableThemes.size > 0) {
    const tNorm = String(normalizedData.theme).trim();
    if (tNorm !== "random" && tNorm !== "تصادفی" && !availableThemes.has(tNorm)) {
      warnings.push(`Theme "${tNorm}" is not installed; studio will fall back to default theme.`);
    }
  }

  // Validate & sanitize bundled/uploaded image assets
  if (incomingAssets.length > MAX_IMPORT_ASSETS) {
    return { ok: false, status: 400, error: `Too many assets (max ${MAX_IMPORT_ASSETS})` };
  }
  const sanitizedAssets = [];
  const seenAssetNames = new Set();
  let totalAssetBytes = 0;

  for (const rawAsset of incomingAssets) {
    if (!rawAsset || typeof rawAsset !== "object") continue;
    const rawAssetName = String(rawAsset.filename || rawAsset.name || "");
    const safeName = sanitizeBundleAssetName(rawAssetName);
    if (!safeName) {
      return { ok: false, status: 400, error: `Unsafe or unsupported asset filename: "${rawAssetName}"` };
    }
    if (seenAssetNames.has(safeName)) continue;

    let rawData = String(rawAsset.data || rawAsset.base64 || "");
    const dataUrlMatch = rawData.match(/^data:[^;]+;base64,(.+)$/i);
    if (dataUrlMatch) rawData = dataUrlMatch[1];

    const buf = Buffer.from(rawData, "base64");
    if (buf.length === 0) {
      warnings.push(`Skipped empty image asset "${safeName}"`);
      continue;
    }
    if (buf.length > MAX_SINGLE_ASSET_BYTES) {
      return { ok: false, status: 413, error: `Asset "${safeName}" exceeds 10MB limit` };
    }
    totalAssetBytes += buf.length;
    if (totalAssetBytes > MAX_TOTAL_ASSETS_BYTES) {
      return { ok: false, status: 413, error: "Total bundled assets exceed 24MB limit" };
    }
    seenAssetNames.add(safeName);
    sanitizedAssets.push({
      filename: safeName,
      buffer: buf,
      bytes: buf.length,
    });
  }

  const finalYaml = detectedFormat === "yaml" && yamlText.trim()
    ? yamlText
    : yaml.dump(normalizedData, { lineWidth: 120, noRefs: true });

  const suggestedName = slugifyProjectName(
    payload.name || bundleName || normalizedData.title || filename,
    "imported-project"
  );

  const report = {
    format: detectedFormat,
    title: String(normalizedData.title || suggestedName),
    theme: String(normalizedData.theme || "khordegir-dark"),
    slidesCount: normalizedData.slides.length,
    actsCount: acts.size || 1,
    templatesUsed: [...templatesUsed].sort(),
    unknownTemplates: [...unknownTemplates].sort(),
    sayCoverage: {
      withSay: slidesWithSay,
      total: normalizedData.slides.length,
      percent: Math.round((slidesWithSay / normalizedData.slides.length) * 100),
      totalWords,
      estimatedMinutes: +(totalWords / 140).toFixed(1),
    },
    assetsCount: sanitizedAssets.length,
    warnings,
  };

  return {
    ok: true,
    format: detectedFormat,
    suggestedName,
    data: normalizedData,
    yamlText: finalYaml,
    sanitizedAssets,
    report,
  };
}

/**
 * Builds a deterministic portable `.khordegir.json` project bundle suitable for backup or sharing.
 */
export function buildProjectExportBundle({ name, yamlText, data, images = [] }) {
  const safeAssets = [];
  for (const img of images) {
    if (!img || !img.filename || !Buffer.isBuffer(img.buffer)) continue;
    const safeName = sanitizeBundleAssetName(img.filename);
    if (!safeName) continue;
    safeAssets.push({
      filename: safeName,
      encoding: "base64",
      bytes: img.buffer.length,
      data: img.buffer.toString("base64"),
    });
  }

  return {
    format: BUNDLE_FORMAT_ID,
    version: BASE_TEMPLATE_VERSION,
    name: String(name || "project"),
    title: String((data && data.title) || name || "project"),
    theme: (data && data.theme) || "khordegir-dark",
    yaml: String(yamlText || ""),
    data: data || {},
    assets: safeAssets,
  };
}
