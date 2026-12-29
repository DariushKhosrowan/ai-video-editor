/**
 * Khordegir Studio — Automatic Persian/English Captions Generator (SRT + ASS)
 * Syncs slide scripts (`say` & `steps[].say`) cleanly to recorded segment timings.
 */

const CAPTION_STYLE_PRESETS = {
  "youtube-clean": {
    label: "زیرنویس یوتیوب (کادر تیره شفاف)",
    fontSize1080: 46,
    primaryColour: "&H00FFFFFF",
    outlineColour: "&H00080B12",
    backColour: "&H96080B12",
    borderStyle: 3,
    outline: 3,
    shadow: 0,
    marginV1080: 54,
    bold: 1,
  },
  "shorts-bold": {
    label: "زیرنویس شورتس / ریلز (طلایی درشت)",
    fontSize1080: 60,
    primaryColour: "&H0000D4FF", // BGR for warm YouTube gold (#FFD400)
    outlineColour: "&H0005070B",
    backColour: "&H64000000",
    borderStyle: 1,
    outline: 5,
    shadow: 2,
    marginV1080: 150,
    bold: 1,
  },
  minimal: {
    label: "مینیمال و خوانا (بدون کادر)",
    fontSize1080: 42,
    primaryColour: "&H00F8FAFC",
    outlineColour: "&H00090D16",
    backColour: "&H00000000",
    borderStyle: 1,
    outline: 3,
    shadow: 1,
    marginV1080: 46,
    bold: 0,
  },
};

export function extractSlideSpeechText(slide) {
  if (!slide || typeof slide !== "object") return "";
  const parts = [];
  if (typeof slide.say === "string" && slide.say.trim()) parts.push(slide.say.trim());
  if (Array.isArray(slide.steps)) {
    for (const st of slide.steps) {
      if (typeof st === "string" && st.trim()) parts.push(st.trim());
      else if (st && typeof st.say === "string" && st.say.trim()) parts.push(st.say.trim());
    }
  }
  let raw = parts.join(" ").trim();
  if (!raw) {
    raw = String(slide.title || slide.article_title || slide.headline || slide.text || slide.quote || "").trim();
  }
  return raw
    .replace(/\[[^\]]+\]/g, " ")
    .replace(/==([^=]+)==/g, "$1")
    .replace(/__([^_]+)__/g, "$1")
    .replace(/~~([^~]+)~~/g, "$1")
    .replace(/[*~_]/g, "")
    .replace(/\s+/g, " ")
    .trim();
}

export function splitCaptionChunks(text, maxWordsPerChunk = 7) {
  const clean = String(text || "").replace(/\s+/g, " ").trim();
  if (!clean) return [];
  const cap = Math.max(3, Math.min(12, Math.round(Number(maxWordsPerChunk) || 7)));

  // Split first on sentence boundaries, then pack into readable chunks
  const sentences = clean.split(/(?<=[.!؟؛،])\s+/).filter(Boolean);
  const chunks = [];
  for (const sent of sentences) {
    const words = sent.split(/\s+/).filter(Boolean);
    if (words.length <= cap) {
      chunks.push(words.join(" "));
    } else {
      for (let i = 0; i < words.length; i += cap) {
        const piece = words.slice(i, i + cap).join(" ");
        if (piece) chunks.push(piece);
      }
    }
  }
  return chunks;
}

export function buildProjectCaptions({ slides = [], segments = [], maxWordsPerChunk = 7 } = {}) {
  const cues = [];
  let cursor = 0;

  for (const seg of segments) {
    const segDur = Math.max(0.2, Number(seg.effectiveSec ?? seg.durationSec) || 0.2);
    const slide = slides[Number(seg.slideIndex)] || null;
    const speech = extractSlideSpeechText(slide);
    const chunks = splitCaptionChunks(speech, maxWordsPerChunk);

    if (chunks.length) {
      const weights = chunks.map((c) => Math.max(4, c.length));
      const sumW = weights.reduce((a, b) => a + b, 0) || 1;
      let localPos = 0;
      chunks.forEach((chunk, idx) => {
        const chunkDur = (weights[idx] / sumW) * segDur;
        const start = +(cursor + localPos).toFixed(3);
        const end = +(cursor + Math.min(segDur, localPos + chunkDur)).toFixed(3);
        if (end - start >= 0.15) {
          cues.push({
            index: cues.length + 1,
            start,
            end,
            text: chunk,
            slideIndex: Number(seg.slideIndex) || 0,
            dir: /[\u0600-\u06FF]/.test(chunk) ? "rtl" : "ltr",
          });
        }
        localPos += chunkDur;
      });
    }
    cursor += segDur;
  }

  return cues;
}

function formatSrtTs(sec) {
  const msTotal = Math.max(0, Math.round(Number(sec || 0) * 1000));
  const ms = msTotal % 1000;
  const s = Math.floor(msTotal / 1000) % 60;
  const m = Math.floor(msTotal / 60000) % 60;
  const h = Math.floor(msTotal / 3600000);
  return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")},${String(ms).padStart(3, "0")}`;
}

export function formatSrt(cues = []) {
  const blocks = [];
  cues.forEach((c, idx) => {
    const start = Math.max(0, Number(c.start) || 0);
    const end = Math.max(start + 0.1, Number(c.end) || start + 1);
    const txt = String(c.text || "").trim();
    if (!txt) return;
    blocks.push(`${idx + 1}\n${formatSrtTs(start)} --> ${formatSrtTs(end)}\n${txt}`);
  });
  return blocks.length ? `${blocks.join("\n\n")}\n` : "";
}

function formatAssTs(sec) {
  const csTotal = Math.max(0, Math.round(Number(sec || 0) * 100));
  const cs = csTotal % 100;
  const s = Math.floor(csTotal / 100) % 60;
  const m = Math.floor(csTotal / 6000) % 60;
  const h = Math.floor(csTotal / 360000);
  return `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}.${String(cs).padStart(2, "0")}`;
}

function escapeAssText(str) {
  return String(str || "")
    .replace(/\\/g, "\\\\")
    .replace(/\{/g, "(")
    .replace(/\}/g, ")")
    .replace(/\r?\n/g, "\\N");
}

export function formatAss(cues = [], {
  width = 1920,
  height = 1080,
  stylePreset = "youtube-clean",
  fontName = "Noto Sans Arabic",
} = {}) {
  const w = Math.max(320, Number(width) || 1920);
  const h = Math.max(320, Number(height) || 1080);
  const preset = CAPTION_STYLE_PRESETS[stylePreset] || CAPTION_STYLE_PRESETS["youtube-clean"];
  const scale = Math.min(w / 1080, h / 1080);
  const fontSize = Math.max(20, Math.round(preset.fontSize1080 * Math.max(0.68, Math.min(1.15, scale))));
  const marginV = Math.max(24, Math.round(preset.marginV1080 * (h / 1080)));
  const boldFlag = preset.bold ? -1 : 0;

  const header = [
    "[Script Info]",
    "ScriptType: v4.00+",
    "WrapStyle: 0",
    "ScaledBorderAndShadow: yes",
    `PlayResX: ${w}`,
    `PlayResY: ${h}`,
    "",
    "[V4+ Styles]",
    "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
    `Style: Default,${fontName},${fontSize},${preset.primaryColour},&H000000FF,${preset.outlineColour},${preset.backColour},${boldFlag},0,0,0,100,100,0,0,${preset.borderStyle},${preset.outline},${preset.shadow},2,48,48,${marginV},1`,
    "",
    "[Events]",
    "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
  ];

  const events = cues.map((c) => {
    const start = formatAssTs(Math.max(0, Number(c.start) || 0));
    const end = formatAssTs(Math.max((Number(c.start) || 0) + 0.1, Number(c.end) || 1));
    return `Dialogue: 0,${start},${end},Default,,0,0,0,,${escapeAssText(c.text)}`;
  });

  return `${header.join("\n")}\n${events.join("\n")}\n`;
}

export function escapeFfmpegFilterPath(filePath) {
  return String(filePath || "")
    .replace(/\\/g, "/")
    .replace(/:/g, "\\:")
    .replace(/'/g, "\\'")
    .replace(/,/g, "\\,")
    .replace(/\[/g, "\\[")
    .replace(/\]/g, "\\]");
}

export function buildAssSubtitleFilter(assFilePath, fontsDir = null) {
  const escapedAss = escapeFfmpegFilterPath(assFilePath);
  if (fontsDir) {
    return `ass='${escapedAss}':fontsdir='${escapeFfmpegFilterPath(fontsDir)}'`;
  }
  return `ass='${escapedAss}'`;
}
