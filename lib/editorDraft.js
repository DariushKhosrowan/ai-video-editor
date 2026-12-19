// Server side of the editor's autosave (khordegir-studio/khordegir/editor/autosave.js): the unsaved draft of a
// project lives in <project>/.khordegir-drafts/editor.json, written atomically (temp file + fsync + rename) with the
// previous copy kept as editor.json.bak, so a crash mid-write never loses the last good draft. Saving video.yaml
// clears it.
import fs from "node:fs";
import path from "node:path";

export const DRAFT_DIR = ".khordegir-drafts";
export const MAX_DRAFT_BYTES = 8 * 1024 * 1024;

export function draftPath(projDir) {
  return path.join(projDir, DRAFT_DIR, "editor.json");
}

function parse(file) {
  try {
    return JSON.parse(fs.readFileSync(file, "utf-8"));
  } catch {
    return null;
  }
}

export function validDraft(d) {
  return !!(d && typeof d === "object" && !Array.isArray(d) && d.data && typeof d.data === "object" && Array.isArray(d.data.slides));
}

/** The stored draft (or its .bak when the main file is unreadable), else null. */
export function readDraft(projDir) {
  const f = draftPath(projDir);
  for (const cand of [f, f + ".bak"]) {
    const d = parse(cand);
    if (validDraft(d)) return d;
  }
  return null;
}

/** Store a draft atomically. Returns the stored object (savedAt filled in). Throws on a malformed draft. */
export function writeDraft(projDir, draft, nowMs = Date.now()) {
  if (!validDraft(draft)) throw new Error("a draft needs data.slides");
  const d = Object.assign({}, draft, { savedAt: +draft.savedAt > 0 ? +draft.savedAt : nowMs / 1000, stored: nowMs / 1000 });
  const text = JSON.stringify(d);
  if (Buffer.byteLength(text) > MAX_DRAFT_BYTES) throw new Error("draft too large");
  const f = draftPath(projDir);
  fs.mkdirSync(path.dirname(f), { recursive: true });
  // never let an older draft (a late beacon) overwrite a newer one
  const cur = parse(f);
  if (validDraft(cur) && +cur.savedAt > +d.savedAt) return cur;
  const tmp = path.join(path.dirname(f), `.editor.${process.pid}.${nowMs}.${Math.random().toString(36).slice(2, 8)}.tmp`);
  const fd = fs.openSync(tmp, "w");
  try {
    fs.writeSync(fd, text);
    fs.fsyncSync(fd);
  } finally {
    fs.closeSync(fd);
  }
  if (validDraft(cur)) {
    try {
      fs.copyFileSync(f, f + ".bak");
    } catch {
      // ignore
    }
  }
  fs.renameSync(tmp, f);
  return d;
}

export function clearDraft(projDir) {
  const f = draftPath(projDir);
  for (const cand of [f, f + ".bak"]) {
    try {
      fs.unlinkSync(cand);
    } catch {
      // not there
    }
  }
}
