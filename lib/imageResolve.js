/* Tolerant image references for the Node editor server (mirror of khordegir/imageref.py).
   Any picture format and any name: `photo: s02.png` finds img/s02.jpg, S02.PNG or s02.heic.
   Formats the browser cannot draw (tiff, heic/heif, jfif …) are converted once to <stem>.jpg beside the
   original (quality 88) with Python/Pillow, macOS `sips`, ImageMagick or ffmpeg — whichever exists. */
import fs from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";

export const BROWSER_IMAGE_EXTS = [".jpg", ".jpeg", ".png", ".webp", ".avif", ".gif", ".bmp", ".svg", ".ico"];
export const CONVERT_IMAGE_EXTS = [".tif", ".tiff", ".heic", ".heif", ".jfif", ".jpe", ".pjpeg", ".pjp", ".jp2", ".tga", ".psd", ".ppm", ".pcx"];
export const ALL_IMAGE_EXTS = new Set([...BROWSER_IMAGE_EXTS, ...CONVERT_IMAGE_EXTS]);
const PREF = new Map([...BROWSER_IMAGE_EXTS, ...CONVERT_IMAGE_EXTS].map((e, i) => [e, i]));

const isFile = (p) => { try { return fs.statSync(p).isFile(); } catch { return false; } };
const isDir = (p) => { try { return fs.statSync(p).isDirectory(); } catch { return false; } };

function candidateIn(base, rel) {
  const clean = String(rel).replace(/^\/+/, "");
  const name = path.basename(clean);
  for (const c of [path.join(base, clean), path.join(base, name)]) if (isFile(c)) return c;
  const folder = isDir(path.dirname(path.join(base, clean))) ? path.dirname(path.join(base, clean)) : base;
  if (!isDir(folder)) return null;
  let files = [];
  try { files = fs.readdirSync(folder).filter((f) => isFile(path.join(folder, f))); } catch { return null; }
  const lname = name.toLowerCase();
  const lstem = path.basename(name, path.extname(name)).toLowerCase();
  const sameName = files.find((f) => f.toLowerCase() === lname);
  if (sameName) return path.join(folder, sameName);
  const sameStem = files
    .filter((f) => path.basename(f, path.extname(f)).toLowerCase() === lstem && ALL_IMAGE_EXTS.has(path.extname(f).toLowerCase()))
    .sort((a, b) => (PREF.get(path.extname(a).toLowerCase()) ?? 99) - (PREF.get(path.extname(b).toLowerCase()) ?? 99) || a.localeCompare(b));
  return sameStem.length ? path.join(folder, sameStem[0]) : null;
}

/** The file an image reference means (exact, other case, other extension), or null. */
export function findImage(ref, searchDirs) {
  const s = String(ref || "").trim();
  if (!s || /^(https?:|file:|data:|blob:)/i.test(s)) return null;
  if (path.isAbsolute(s)) {
    if (isFile(s)) return s;
    const hit = candidateIn(path.dirname(s), path.basename(s));
    if (hit) return hit;
  }
  for (const base of searchDirs || []) {
    if (!base || !isDir(base)) continue;
    const hit = candidateIn(base, s);
    if (hit) return path.resolve(hit);
  }
  return null;
}

/** Convert any picture to <stem>.jpg beside it. Returns the jpg path or null. */
export function convertToJpg(src) {
  const dst = path.join(path.dirname(src), path.basename(src, path.extname(src)) + ".jpg");
  if (dst === src) return src;
  try {
    if (isFile(dst) && fs.statSync(dst).mtimeMs >= fs.statSync(src).mtimeMs) return dst;
  } catch { /* fall through */ }
  const py = [
    "import sys",
    "from PIL import Image, ImageOps",
    "try:\n    from pillow_heif import register_heif_opener; register_heif_opener()\nexcept Exception: pass",
    "im = ImageOps.exif_transpose(Image.open(sys.argv[1]))",
    "if im.mode in ('RGBA','LA','P'):\n    im = im.convert('RGBA'); bg = Image.new('RGB', im.size, (0,0,0)); bg.paste(im, mask=im.split()[-1]); im = bg",
    "elif im.mode != 'RGB': im = im.convert('RGB')",
    "im.save(sys.argv[2], 'JPEG', quality=88, optimize=True)",
  ].join("\n");
  const tries = [];
  for (const exe of [process.env.KHORDEGIR_PYTHON, "python3", "python"].filter(Boolean)) tries.push([exe, ["-c", py, src, dst]]);
  if (process.platform === "darwin") tries.push(["sips", ["-s", "format", "jpeg", "-s", "formatOptions", "88", src, "--out", dst]]);
  tries.push(["magick", [src + "[0]", "-quality", "88", dst]]);
  tries.push(["ffmpeg", ["-y", "-v", "error", "-i", src, "-frames:v", "1", "-q:v", "3", dst]]);
  for (const [cmd, args] of tries) {
    try {
      const r = spawnSync(cmd, args, { timeout: 120000, stdio: "ignore" });
      if (r.status === 0 && isFile(dst) && fs.statSync(dst).size > 0) return dst;
    } catch { /* next converter */ }
  }
  return null;
}

/** A file the browser can draw for this path (converted jpg for tiff/heic/…). */
export function browserReady(p) {
  if (!p) return p;
  return CONVERT_IMAGE_EXTS.includes(path.extname(p).toLowerCase()) ? (convertToJpg(p) || p) : p;
}

export function resolveImage(ref, searchDirs) {
  return browserReady(findImage(ref, searchDirs));
}
